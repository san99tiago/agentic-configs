#!/usr/bin/env python3
"""god-synchronizer: find the agents and skills of every coding agent tool and replicate skills between them.

Tools (global scope):  kiro ~/.kiro/skills | claude ~/.claude/skills | opencode ~/.config/opencode/skills |
                       agents ~/.agents/skills (Codex and other Agent Skills readers) | custom: --target NAME=PATH
Project scope:         --project DIR uses DIR/.kiro/skills, DIR/.claude/skills, DIR/.opencode/skills, DIR/.agents/skills

Rules
  * Real copies only. Symlinked skills (whole folder or files inside) are replaced by real copies.
  * The newest copy of each skill wins: higher metadata.version first, then the most recent file change.
    --prefer TOOL (or a --from folder) makes that source win whenever it has the skill.
  * Union semantics: a skill present in one tool is copied to the others (deletions are never propagated).
  * Skills inside a git checkout (or symlinked into one) are managed by their own installer: skipped unless
    --include-managed. Folders over --max-mb are skipped. Hidden folders and tool-reserved names are ignored.
  * Dry run by default. --apply backs up everything it replaces under ~/.god-synchronizer/backups/<id>/
    and writes a manifest that `restore <id>` can undo.

Usage
  sync_skills.py scan                         inventory: tools, agents, skills matrix, drift
  sync_skills.py sync [--apply]               plan (or apply) the replication
  sync_skills.py backups                      list backups
  sync_skills.py restore <id> [--apply]       undo an applied sync
Common options: --tools kiro,claude  --only a,b  --exclude a,b  --from DIR  --prefer TOOL|DIR  --target NAME=PATH
                --project DIR  --include-managed  --prune-broken  --max-mb 50  --json  --verbose
Config (optional): ~/.config/god-synchronizer/config.json {"exclude": [...], "agents_exclude": [...],
                   "targets": {"name": "path"}, "prefer": "tool"}
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
STATE_DIR = Path(os.environ.get("GOD_SYNC_HOME", HOME / ".god-synchronizer"))
CONFIG_FILE = HOME / ".config" / "god-synchronizer" / "config.json"
IGNORE_NAMES = {".DS_Store", "__pycache__", ".git", "Thumbs.db"}
IGNORE_SUFFIXES = (".pyc", ".pyo")
RESERVED = {"synced"}  # Claude Code keeps claude.ai synced skills there: never touch it

TOOLS = {
    "kiro": {"label": "Kiro CLI / IDE", "home": "~/.kiro", "skills": "~/.kiro/skills", "bins": ["kiro-cli", "kiro"],
             "agents": ["~/.kiro/agents/*.json", "~/.kiro/agents/*.md"], "project": ".kiro"},
    "claude": {"label": "Claude Code", "home": "~/.claude", "skills": "~/.claude/skills", "bins": ["claude"],
               "agents": ["~/.claude/agents/*.md"], "project": ".claude"},
    "opencode": {"label": "OpenCode", "home": "~/.config/opencode", "skills": "~/.config/opencode/skills",
                 "bins": ["opencode"], "agents": ["~/.config/opencode/agents/*.md", "~/.config/opencode/agent/*.md"],
                 "project": ".opencode"},
    "agents": {"label": "Codex / Agent Skills (~/.agents)", "home": "~/.agents", "skills": "~/.agents/skills",
               "bins": ["codex"], "agents": [], "project": ".agents"},
}


# ---------------------------------------------------------------- small helpers
def tilde(p):
    s = str(p)
    h = str(HOME)
    return "~" + s[len(h):] if s == h or s.startswith(h + os.sep) else s


def expand(p):
    return Path(os.path.expanduser(str(p)))


def load_config():
    if CONFIG_FILE.is_file():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[WARN] ignoring {tilde(CONFIG_FILE)}: {exc}", file=sys.stderr)
    return {}


def split_csv(values):
    out = []
    for v in values or []:
        out += [x.strip() for x in v.split(",") if x.strip()]
    return out


def parse_frontmatter(text):
    """name, version, author from a SKILL.md frontmatter (top level or under metadata:)."""
    out = {}
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return out
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^(\s*)([A-Za-z0-9_-]+):\s*(.*?)\s*$", line)
        if not m:
            continue
        key, val = m.group(2), m.group(3).strip().strip("'\"")
        if key in ("name", "version", "author") and val and val not in (">", ">-", "|", "|-"):
            out.setdefault(key, val)
    return out


def semver(v):
    m = re.match(r"^\D*(\d+)(?:\.(\d+))?(?:\.(\d+))?", str(v or ""))
    return tuple(int(x or 0) for x in m.groups()) if m else None


def ignored(name):
    return name in IGNORE_NAMES or name.endswith(IGNORE_SUFFIXES)


def walk_files(root):
    """Every file under root following symlinks (loop safe), skipping ignored names. Yields (relpath, path)."""
    seen = set()
    for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
        try:
            key = os.stat(dirpath).st_ino, os.stat(dirpath).st_dev
        except OSError:
            continue
        if key in seen:
            dirnames[:] = []
            continue
        seen.add(key)
        dirnames[:] = sorted(d for d in dirnames if not ignored(d))
        for f in sorted(filenames):
            if not ignored(f):
                p = Path(dirpath) / f
                yield os.path.relpath(p, root), p


def has_inner_links(root):
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        if any(os.path.islink(os.path.join(dirpath, n)) and not ignored(n) for n in dirnames + filenames):
            return True
        dirnames[:] = [d for d in dirnames if not ignored(d)]
    return False


def tree_size(root):
    total = 0
    for _, p in walk_files(root):
        try:
            total += p.stat().st_size
        except OSError:
            pass
    return total


def content_hash(root):
    """(sha256 of relative paths + bytes, newest mtime) following symlinks."""
    h, newest = hashlib.sha256(), 0.0
    for rel, p in walk_files(root):
        try:
            st = p.stat()
            data = p.read_bytes()
        except OSError:
            continue
        h.update(rel.encode() + b"\0" + data + b"\0")
        newest = max(newest, st.st_mtime)
    return h.hexdigest(), newest


def find_git_root(path, stops):
    """Nearest ancestor (or the path itself) containing .git, stopping at known skills roots or HOME."""
    p = Path(path)
    while True:
        if p in stops or p == HOME or p.parent == p:
            return None
        if (p / ".git").exists():
            return p
        p = p.parent


def manifests(root):
    """Skill names listed in installer manifests (hidden *.json files with a "skills" map) in a skills root."""
    names = {}
    for f in root.glob(".*.json"):
        try:
            data = json.loads(f.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        skills = data.get("skills") if isinstance(data, dict) else None
        if isinstance(skills, dict):
            for n in skills:
                names[n] = f.name
    return names


# ---------------------------------------------------------------- discovery
class Copy:
    """One skill folder in one location."""

    def __init__(self, source, kind, root, name):
        self.source, self.kind, self.root, self.name = source, kind, root, name
        self.path = root / name
        self.is_link = self.path.is_symlink()
        self.link_target = os.readlink(self.path) if self.is_link else None
        self.broken = self.is_link and not self.path.exists()
        self.real = self.path.resolve() if not self.broken else None
        self.hash = self.size = self.mtime = None
        self.inner_links = False
        self.meta = {}
        self.managed = None
        self.manifest = None

    def load(self, stops, include_managed, max_bytes):
        """Cheap checks first (managed, size), the content hash only for skills that can be synced."""
        if self.broken:
            return
        try:
            self.meta = parse_frontmatter((self.path / "SKILL.md").read_text(encoding="utf-8", errors="replace"))
        except OSError:
            self.meta = {}
        self.inner_links = has_inner_links(self.path)
        if not include_managed:
            g = find_git_root(self.real, stops)
            if g is None and self.inner_links:
                for _, p in walk_files(self.path):
                    if p.is_symlink() or any(q.is_symlink() for q in p.parents if self.path in q.parents):
                        g = find_git_root(p.resolve().parent, stops)
                        if g:
                            break
            self.managed = tilde(g) if g else None
        if self.managed:
            return
        self.size = tree_size(self.path)
        if self.size <= max_bytes:
            self.hash, self.mtime = content_hash(self.path)

    @property
    def version(self):
        return self.meta.get("version")

    @property
    def symlinked(self):
        return self.is_link or self.inner_links

    def label(self):
        return f"{self.source}:{tilde(self.path)}"


def tool_present(spec):
    return expand(spec["home"]).exists() or any(shutil.which(b) for b in spec["bins"])


def build_targets(args, cfg):
    targets = {}
    wanted = split_csv(args.tools)
    for name, spec in TOOLS.items():
        root = (Path(args.project).resolve() / spec["project"] / "skills") if args.project else expand(spec["skills"])
        present = (Path(args.project).resolve() / spec["project"]).exists() if args.project else tool_present(spec)
        if wanted and name not in wanted:
            continue
        if not wanted and not present:
            continue
        targets[name] = {"label": spec["label"], "root": root, "present": present, "agents": spec["agents"]}
    custom = {k: v for k, v in cfg.get("targets", {}).items() if not wanted or k in wanted}
    for t in args.target or []:          # explicit --target entries are always included
        if "=" not in t:
            raise SystemExit(f"--target expects NAME=PATH, got {t!r}")
        k, v = t.split("=", 1)
        custom[k.strip()] = v.strip()
    for k, v in custom.items():
        targets[k] = {"label": f"custom ({k})", "root": expand(v), "present": True, "agents": []}
    # aliases: two tools that resolve to the same real folder are one target
    seen = {}
    for k in list(targets):
        real = targets[k]["root"].resolve() if targets[k]["root"].exists() else targets[k]["root"]
        if real in seen:
            targets[seen[real]]["aliases"] = targets[seen[real]].get("aliases", []) + [k]
            del targets[k]
        else:
            seen[real] = k
    return targets


def scan_root(source, kind, root, stops, include_managed, max_bytes):
    copies, skipped = {}, []
    if not root.exists():
        return copies, skipped
    listed = manifests(root)
    for entry in sorted(root.iterdir(), key=lambda p: p.name):
        n = entry.name
        if n.startswith(".") or n in RESERVED or n.startswith("anthropic-skills"):
            continue
        if not (entry.is_dir() or entry.is_symlink()):
            continue
        c = Copy(source, kind, root, n)
        if not c.broken and not (entry / "SKILL.md").is_file():
            continue
        c.load(stops, include_managed, max_bytes)
        c.manifest = listed.get(n)
        copies[n] = c
    return copies, skipped


def discover(args, cfg):
    targets = build_targets(args, cfg)
    sources = {}
    for i, d in enumerate(args.from_dirs or []):
        p = Path(d).expanduser().resolve()
        if not p.is_dir():
            raise SystemExit(f"--from folder not found: {d}")
        sources[f"from:{p.name}" if len(args.from_dirs) == 1 else f"from{i + 1}:{p.name}"] = p
    stops = {t["root"].resolve() for t in targets.values() if t["root"].exists()} | set(sources.values())
    stops |= {expand(s["skills"]).resolve() for s in TOOLS.values() if expand(s["skills"]).exists()}
    inventory, max_bytes = {}, int(args.max_mb * 1024 * 1024)
    for name, t in targets.items():
        t["copies"], _ = scan_root(name, "target", t["root"], stops, args.include_managed, max_bytes)
        for n, c in t["copies"].items():
            inventory.setdefault(n, []).append(c)
    for name, root in sources.items():
        copies, _ = scan_root(name, "source", root, stops, True, max_bytes)
        for n, c in copies.items():
            inventory.setdefault(n, []).append(c)
    return targets, sources, inventory


# ---------------------------------------------------------------- planning
def choose_winner(copies, prefer, max_bytes):
    usable = [c for c in copies if not c.broken and not c.managed and c.hash and (c.size or 0) <= max_bytes]
    if not usable:
        return None, None
    if prefer:
        pref = [c for c in usable if c.source == prefer or c.source.endswith(":" + prefer)]
        if pref:
            return sorted(pref, key=lambda c: (c.symlinked, -(c.mtime or 0)))[0], "winner forced by --prefer"
    ranked = sorted(usable, key=lambda c: (semver(c.version) or (-1,), c.mtime or 0, not c.symlinked), reverse=True)
    best = ranked[0]
    note = None
    rivals = [c for c in ranked[1:] if c.hash != best.hash]
    if rivals:
        r = rivals[0]
        if best.version and semver(best.version) == semver(r.version):
            note = f"CONFLICT: same version {best.version} but different content, newest wins ({best.source})"
        elif not best.version and not r.version:
            note = f"diverged without versions, newest wins ({best.source})"
    return best, note


def plan(targets, inventory, args, cfg):
    only = set(split_csv(args.only))
    exclude = set(split_csv(args.exclude)) | set(cfg.get("exclude", []))
    prefer = args.prefer or cfg.get("prefer")
    max_bytes = int(args.max_mb * 1024 * 1024)
    rows, actions = [], []
    for name in sorted(inventory):
        copies = inventory[name]
        if only and name not in only:
            continue
        if any(fnmatch.fnmatch(name, pat) for pat in exclude):
            rows.append({"skill": name, "status": "EXCLUDED", "cells": {}})
            continue
        winner, note = choose_winner(copies, prefer, max_bytes)
        cells = {}
        for tname, t in targets.items():
            c = t["copies"].get(name)
            if c and c.managed:
                cells[tname] = ("MANAGED", c)
                continue
            if c and (c.size or 0) > max_bytes:
                cells[tname] = ("TOO-BIG", c)
                continue
            if winner is None:
                if c and c.broken and args.prune_broken:
                    cells[tname] = ("PRUNE-BROKEN", c)
                    actions.append({"skill": name, "target": tname, "action": "PRUNE-BROKEN", "winner": None,
                                    "current": c, "root": t["root"]})
                else:
                    cells[tname] = ("BROKEN" if c and c.broken else ("-" if not c else "SKIP"), c)
                continue
            if c is None:
                act = "COPY"
            elif c.broken:
                act = "REPLACE-BROKEN"
            elif c.symlinked:
                act = "MATERIALIZE"
            elif c.hash == winner.hash:
                act = "OK"
            else:
                act = "UPDATE"
            cells[tname] = (act, c)
            if act != "OK":
                actions.append({"skill": name, "target": tname, "action": act, "winner": winner,
                                "current": c, "root": t["root"]})
        rows.append({"skill": name, "winner": winner, "note": note, "cells": cells})
    return rows, actions


# ---------------------------------------------------------------- applying
def assert_inside(path, root):
    path, root = Path(path), Path(root)
    if path.parent != root and path.parent.resolve() != root.resolve():
        raise RuntimeError(f"refusing to touch {path}: not directly inside {root}")


def copy_tree(src_real, dst):
    shutil.copytree(src_real, dst, symlinks=False, copy_function=shutil.copy2,
                    ignore=shutil.ignore_patterns(*IGNORE_NAMES, *("*" + s for s in IGNORE_SUFFIXES)))


def apply_actions(actions, backup_root):
    manifest = {"id": backup_root.name, "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "actions": [],
                "created_roots": []}
    backup_root.mkdir(parents=True, exist_ok=True)
    ok = failed = 0
    for a in actions:
        root, name, winner, cur = a["root"], a["skill"], a["winner"], a["current"]
        dest = root / name
        tmp = root / f".{name}.god-sync-tmp-{os.getpid()}"
        rec = {"target": a["target"], "skill": name, "action": a["action"], "path": str(dest)}
        try:
            if not root.exists():
                root.mkdir(parents=True)
                manifest["created_roots"].append(str(root))
            assert_inside(dest, root)
            if a["action"] == "PRUNE-BROKEN":                # dangling link: remove the link only
                rec["link_target"] = os.readlink(dest)
                dest.unlink()
                ok += 1
                print(f"  {a['action']:<15} {a['target']:<9} {name}")
                manifest["actions"].append(rec)
                continue
            if tmp.exists():
                shutil.rmtree(tmp)
            copy_tree(winner.real, tmp)                      # 1. full copy next to the destination
            if dest.is_symlink():                             # 2. move the old entry out of the way
                rec["link_target"] = os.readlink(dest)
                dest.unlink()                                 #    only the link itself, never its target
            elif dest.exists():
                bdir = backup_root / a["target"]
                bdir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dest), str(bdir / name))
                rec["backup"] = str(bdir / name)
            os.replace(tmp, dest)                             # 3. atomic swap into place
            rec["from"] = winner.label()
            ok += 1
            print(f"  {a['action']:<15} {a['target']:<9} {name}  <- {winner.source}")
        except Exception as exc:  # keep going, report at the end
            failed += 1
            rec["error"] = str(exc)
            print(f"  FAILED          {a['target']:<9} {name}: {exc}")
            if tmp.exists():
                shutil.rmtree(tmp, ignore_errors=True)
        manifest["actions"].append(rec)
    (backup_root / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return ok, failed


def restore(backup_id, do_apply):
    root = STATE_DIR / "backups" / backup_id
    mf = root / "manifest.json"
    if not mf.is_file():
        raise SystemExit(f"no manifest at {tilde(mf)} (see: sync_skills.py backups)")
    data = json.loads(mf.read_text())
    print(f"restore {backup_id}: {len(data['actions'])} actions ({'APPLY' if do_apply else 'dry run'})")
    # what restore replaces is moved aside too (never deleted), so edits made after the sync are not lost
    aside = root / f"replaced-by-restore-{time.strftime('%Y%m%d-%H%M%S')}"
    for rec in reversed(data["actions"]):
        if "error" in rec:
            continue
        dest = Path(rec["path"])
        how = ("relink -> " + tilde(rec["link_target"])) if "link_target" in rec else ("put back backup" if "backup" in rec else "remove copy")
        print(f"  {rec['action']:<15} {rec['target']:<9} {rec['skill']}: {how}")
        if not do_apply:
            continue
        if dest.is_symlink():
            dest.unlink()
        elif dest.exists():
            (aside / rec["target"]).mkdir(parents=True, exist_ok=True)
            shutil.move(str(dest), str(aside / rec["target"] / rec["skill"]))
        if "link_target" in rec:
            os.symlink(rec["link_target"], dest)
        elif "backup" in rec and Path(rec["backup"]).exists():
            shutil.move(rec["backup"], str(dest))
    for r in data.get("created_roots", []):
        rp = Path(r)
        print(f"  remove created folder {tilde(rp)} (only if empty)")
        if do_apply and rp.is_dir() and not any(rp.iterdir()):
            rp.rmdir()
    if not do_apply:
        print("dry run: add --apply to restore")
    elif aside.exists():
        print(f"replaced folders were moved to {tilde(aside)}")


# ---------------------------------------------------------------- agents inventory
def agent_name(path):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return path.stem, False
    loads_skills = "skill://" in text
    if path.suffix == ".json":
        try:
            return json.loads(text).get("name") or path.stem, loads_skills
        except json.JSONDecodeError:
            return path.stem, loads_skills
    m = re.search(r"^name:\s*['\"]?([^'\"\n]+)", text, re.M)
    return (m.group(1).strip() if m else path.stem), loads_skills


def agents_inventory(targets, args, cfg):
    excl = list(cfg.get("agents_exclude", [])) + split_csv(args.agents_exclude)
    out = {}
    for tname, t in targets.items():
        names, no_skills = set(), set()
        globs = t["agents"]
        if args.project and tname in TOOLS:
            base = Path(args.project).resolve() / TOOLS[tname]["project"] / "agents"
            globs = [str(base / "*.json"), str(base / "*.md")]
        for g in globs:
            for p in sorted(expand(g).parent.glob(expand(g).name)):
                if p.name.startswith("."):
                    continue
                n, loads = agent_name(p)
                if any(fnmatch.fnmatch(n, pat) for pat in excl):
                    continue
                names.add(n)
                if tname == "kiro" and not loads:
                    no_skills.add(n)
        out[tname] = {"names": sorted(names), "kiro_without_skills": sorted(no_skills)}
    return out


# ---------------------------------------------------------------- reporting
SYMBOL = {"OK": "ok", "COPY": "+ copy", "UPDATE": "^ update", "MATERIALIZE": "~ unlink", "REPLACE-BROKEN": "x broken",
          "PRUNE-BROKEN": "x prune",
          "MANAGED": "managed", "TOO-BIG": "too big", "-": "-", "SKIP": "skip", "BROKEN": "broken"}


def print_tools(targets, sources):
    print("TOOLS")
    for name, t in targets.items():
        alias = f" (also {', '.join(t['aliases'])})" if t.get("aliases") else ""
        state = "found" if t["root"].exists() else ("will be created" if t["present"] else "missing")
        links = sum(1 for c in t["copies"].values() if c.symlinked)
        print(f"  {name:<12} {t['label']:<34} {tilde(t['root']):<40} {len(t['copies']):>3} skills, {links} symlinked  [{state}]{alias}")
    for name, p in sources.items():
        print(f"  {name:<12} {'read-only source':<34} {tilde(p)}")


def print_matrix(rows, targets, verbose):
    names = list(targets)
    print("\nSKILLS (winner = newest version, then newest change)")
    print(f"  {'skill':<34} {'version':<9} {'winner':<12} " + " ".join(f"{n:<10}" for n in names))
    shown = 0
    for r in rows:
        if r.get("status") == "EXCLUDED":
            if verbose:
                print(f"  {r['skill']:<34} {'':<9} {'excluded':<12}")
            continue
        cells = r["cells"]
        interesting = any(v[0] in ("COPY", "UPDATE", "MATERIALIZE", "REPLACE-BROKEN", "BROKEN", "PRUNE-BROKEN")
                          for v in cells.values())
        if not verbose and not interesting and not r.get("note"):
            continue
        w = r.get("winner")
        print(f"  {r['skill'][:34]:<34} {(w.version or '-') if w else '-':<9} {(w.source if w else '-')[:12]:<12} "
              + " ".join(f"{SYMBOL.get(cells.get(n, ('-',))[0], '?'):<10}" for n in names))
        if r.get("note"):
            print(f"      ! {r['note']}")
        shown += 1
    if not shown:
        print("  every skill is already identical everywhere (use --verbose to list them)")


def print_agents(agents):
    print("\nAGENTS (formats differ per tool: reported, never auto-converted)")
    all_names = set()
    for a in agents.values():
        all_names |= set(a["names"])
    for tname, a in agents.items():
        print(f"  {tname:<9} {len(a['names']):>4} agents")
    if len(agents) > 1:
        for tname, a in agents.items():
            others = set().union(*[set(b["names"]) for k, b in agents.items() if k != tname])
            only = sorted(set(a["names"]) - others)
            if only:
                more = f" (+{len(only) - 12} more)" if len(only) > 12 else ""
                print(f"  only in {tname}: {', '.join(only[:12])}{more}")
    k = agents.get("kiro")
    if k and k["kiro_without_skills"]:
        more = f" (+{len(k['kiro_without_skills']) - 10} more)" if len(k["kiro_without_skills"]) > 10 else ""
        print(f"  kiro agents without skill:// resources (they will not see synced skills): "
              f"{', '.join(k['kiro_without_skills'][:10])}{more}")


def summary(actions):
    counts = {}
    for a in actions:
        counts[a["action"]] = counts.get(a["action"], 0) + 1
    return counts


def to_json(targets, sources, rows, actions, agents):
    def cdict(c):
        return None if c is None else {"source": c.source, "path": tilde(c.path), "version": c.version,
                                       "symlinked": c.symlinked, "broken": c.broken, "managed": c.managed,
                                       "hash": c.hash, "size": c.size, "manifest": c.manifest}
    return {
        "tools": {k: {"label": t["label"], "root": tilde(t["root"]), "skills": len(t["copies"])} for k, t in targets.items()},
        "sources": {k: tilde(v) for k, v in sources.items()},
        "skills": [{"skill": r["skill"], "status": r.get("status"), "note": r.get("note"),
                    "winner": cdict(r.get("winner")), "cells": {k: v[0] for k, v in r["cells"].items()}} for r in rows],
        "actions": [{"skill": a["skill"], "target": a["target"], "action": a["action"],
                     "from": a["winner"].source if a["winner"] else None} for a in actions],
        "agents": agents,
    }


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["scan", "sync", "backups", "restore"])
    ap.add_argument("backup_id", nargs="?")
    ap.add_argument("--apply", action="store_true", help="execute the plan (default: dry run)")
    ap.add_argument("--tools", action="append", help="limit targets, e.g. kiro,claude")
    ap.add_argument("--target", action="append", help="extra target NAME=PATH (any other agent system)")
    ap.add_argument("--from", dest="from_dirs", action="append", help="read-only source folder with skills (repeatable)")
    ap.add_argument("--prefer", help="tool name or --from folder name that wins whenever it has the skill")
    ap.add_argument("--only", action="append", help="only these skills (comma separated)")
    ap.add_argument("--exclude", action="append", help="skip these skills (comma separated, globs allowed)")
    ap.add_argument("--agents-exclude", action="append", help="hide agents matching these globs in the report")
    ap.add_argument("--project", help="sync project level folders of this directory instead of the global ones")
    ap.add_argument("--include-managed", action="store_true", help="also copy skills that live in git checkouts")
    ap.add_argument("--prune-broken", action="store_true", help="remove dangling skill symlinks that no tool can load")
    ap.add_argument("--max-mb", type=float, default=50.0, help="skip skill folders bigger than this (default 50)")
    ap.add_argument("--json", action="store_true", help="machine readable output")
    ap.add_argument("--verbose", action="store_true", help="list every skill, not only the ones with drift")
    args = ap.parse_args()
    cfg = load_config()

    if args.command == "backups":
        base = STATE_DIR / "backups"
        items = sorted(base.iterdir()) if base.exists() else []
        for b in items:
            mf = b / "manifest.json"
            n = len(json.loads(mf.read_text())["actions"]) if mf.is_file() else 0
            print(f"{b.name}  {n} actions  {tilde(b)}")
        if not items:
            print("no backups yet")
        return
    if args.command == "restore":
        if not args.backup_id:
            raise SystemExit("usage: sync_skills.py restore <backup-id> [--apply]")
        restore(args.backup_id, args.apply)
        return

    targets, sources, inventory = discover(args, cfg)
    if not targets:
        raise SystemExit("no agent tools found (use --tools or --target NAME=PATH)")
    rows, actions = plan(targets, inventory, args, cfg)
    agents = agents_inventory(targets, args, cfg)

    if args.json:
        print(json.dumps(to_json(targets, sources, rows, actions, agents), indent=2))
        if not (args.command == "sync" and args.apply):
            return
    else:
        print_tools(targets, sources)
        print_matrix(rows, targets, args.verbose)
        if args.command == "scan":
            print_agents(agents)
        counts = summary(actions)
        total = sum(counts.values())
        print("\nPLAN: " + (", ".join(f"{v} {k.lower()}" for k, v in sorted(counts.items())) if total else "nothing to do"))

    if args.command == "sync" and actions:
        if not args.apply:
            print("dry run: review the plan, then run again with --apply (backups are automatic)")
            return
        backup_root = STATE_DIR / "backups" / time.strftime("%Y%m%d-%H%M%S")
        print(f"\nAPPLY (backup id {backup_root.name})")
        ok, failed = apply_actions(actions, backup_root)
        print(f"\n{ok} applied, {failed} failed. Backup and manifest: {tilde(backup_root)}")
        print(f"undo with: sync_skills.py restore {backup_root.name} --apply")
        if failed:
            sys.exit(1)


if __name__ == "__main__":
    main()
