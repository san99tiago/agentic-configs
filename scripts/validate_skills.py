#!/usr/bin/env python3
"""Validate the skills in this repository (structure, privacy and writing style).

Checks
  structure  SKILL.md starts with YAML frontmatter; portable top level keys only; name = folder name
             (lowercase, digits, single hyphens, <= 64 chars); description 1..1024 chars;
             metadata.author = san99tiago; metadata.version is semver (X.Y.Z); SKILL.md < 500 lines.
  privacy    no symlinks; no absolute home paths, emails, AWS account ids, access keys, private keys or
             tokens; no term from the private denylist (one term per line, "skills:" prefix = skills only).
  style      no em dashes, no spaced en dashes and no spaced double hyphens used as punctuation in
             Markdown prose (fenced code and inline code are ignored).

Usage
  python3 scripts/validate_skills.py                       # whole repository
  python3 scripts/validate_skills.py skills/my-skill       # only these skills (plus repo wide checks)
  python3 scripts/validate_skills.py --denylist FILE       # extra private terms (default: .private-denylist.txt if present)
Exit code 0 when there are no errors (warnings never fail the run).
"""
import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUTHOR = "san99tiago"
PORTABLE_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", "cdk.out", "build", "dist"}
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".mp4", ".mov", ".wav", ".mp3",
              ".zip", ".gz", ".tgz", ".woff", ".woff2", ".ttf", ".otf", ".pt", ".bin"}

PRIVACY_PATTERNS = [
    ("absolute home path", re.compile(r"/Users/(?!<|Shared/)[A-Za-z0-9._-]+/|/home/(?!<)[a-z0-9._-]+/|[A-Z]:\\\\Users\\\\(?!<)")),
    ("email address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("AWS account id", re.compile(r"(?<![\w.-])\d{12}(?![\w-])")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("token", re.compile(r"\b(?:ghp|gho|ghu|ghs|github_pat)_[A-Za-z0-9_]{20,}|\bxox[abprs]-[A-Za-z0-9-]{10,}|\bsk-[A-Za-z0-9]{32,}")),
]
ALLOWED_EMAIL_DOMAINS = ("example.com", "example.org", "example.net", "users.noreply.github.com")
ALLOWED_EMAIL_LOCALS = ("git",)                 # git@github.com style remotes
ALLOWED_ACCOUNT_IDS = {"123456789012", "000000000000", "111111111111", "210987654321"}

STYLE_PATTERNS = [
    ("em dash used as punctuation", re.compile("\u2014")),
    ("spaced en dash used as punctuation", re.compile(" \u2013 ")),
    ("spaced double hyphen used as punctuation", re.compile(r"(?<=\w) -- (?=\w)")),
]


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")


def rel(p):
    try:
        return str(Path(p).relative_to(ROOT))
    except ValueError:
        return str(p)


def walk(base):
    """Yield every path under base (files, dirs and links) without following symlinks."""
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        keep = []
        for d in dirnames:
            full = Path(dirpath) / d
            if full.is_symlink():
                yield full
            elif d not in SKIP_DIRS:
                keep.append(d)
        dirnames[:] = keep
        for f in filenames:
            yield Path(dirpath) / f


# ---------------------------------------------------------------- minimal YAML frontmatter parser
def parse_frontmatter(text):
    """Return (dict, error). Supports scalars, quoted strings, block scalars (> >- | |-) and one nested map."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, "SKILL.md must start with '---' on its first line (YAML frontmatter)"
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, "frontmatter is not closed with '---'"
    data, i, body = {}, 0, lines[1:end]
    while i < len(body):
        line = body[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m or line.startswith((" ", "\t")):
            return None, f"cannot parse frontmatter line: {line!r}"
        key, val = m.group(1), m.group(2).strip()
        if val in (">", ">-", "|", "|-", ">+", "|+"):
            block = []
            i += 1
            while i < len(body) and (body[i].startswith((" ", "\t")) or not body[i].strip()):
                block.append(body[i].strip())
                i += 1
            joined = (" " if val.startswith(">") else "\n").join(x for x in block if x)
            data[key] = joined.strip()
            continue
        if val == "":
            nested = {}
            i += 1
            while i < len(body) and (body[i].startswith((" ", "\t")) or not body[i].strip()):
                sub = body[i].strip()
                if sub and not sub.startswith("#"):
                    sm = re.match(r"^([A-Za-z0-9_./-]+):\s*(.*)$", sub)
                    if sm:
                        nested[sm.group(1)] = unquote(sm.group(2).strip())
                    elif sub.startswith("- "):
                        nested.setdefault("_list", []).append(unquote(sub[2:].strip()))
                i += 1
            data[key] = nested.get("_list", nested) if list(nested) == ["_list"] else nested
            continue
        data[key] = unquote(val)
        i += 1
    return data, None


def unquote(v):
    v = v.split(" #")[0].strip() if not v.startswith(("'", '"')) else v
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        return v[1:-1]
    return v


# ---------------------------------------------------------------- checks
def check_skill(skill_dir, rep):
    where = rel(skill_dir)
    md = skill_dir / "SKILL.md"
    if not md.is_file():
        rep.err(where, "missing SKILL.md")
        return None
    text = md.read_text(encoding="utf-8")
    fm, problem = parse_frontmatter(text)
    if problem:
        rep.err(rel(md), problem)
        return None
    for k in fm:
        if k not in PORTABLE_KEYS:
            rep.err(rel(md), f"top level key '{k}' is not portable (allowed: {', '.join(sorted(PORTABLE_KEYS))})")
    name = fm.get("name", "")
    if not name:
        rep.err(rel(md), "missing 'name'")
    else:
        if not NAME_RE.match(name) or len(name) > 64:
            rep.err(rel(md), f"invalid name '{name}' (lowercase letters, digits, single hyphens, max 64)")
        if name != skill_dir.name:
            rep.err(rel(md), f"name '{name}' must match the folder name '{skill_dir.name}'")
    desc = fm.get("description", "")
    if not desc:
        rep.err(rel(md), "missing 'description'")
    elif len(desc) > 1024:
        rep.err(rel(md), f"description is {len(desc)} chars (max 1024)")
    elif len(desc) < 80:
        rep.warn(rel(md), "description is very short; say what the skill does and when to use it")
    meta = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
    if meta.get("author") != AUTHOR:
        rep.err(rel(md), f"metadata.author must be '{AUTHOR}' (found {meta.get('author')!r})")
    version = meta.get("version", "")
    if not SEMVER_RE.match(str(version)):
        rep.err(rel(md), f"metadata.version must be a semver string like \"1.0.0\" (found {version!r})")
    if not fm.get("license"):
        rep.warn(rel(md), "no 'license' field (this repository uses Apache-2.0)")
    n_lines = len(text.splitlines())
    if n_lines >= 500:
        rep.err(rel(md), f"SKILL.md has {n_lines} lines (keep it under 500, move detail to references/)")
    for p in walk(skill_dir):
        if p.is_file() and p.name.lower() in ("changelog.md", "installation.md") and p.parent == skill_dir:
            rep.warn(rel(p), "skills are for agents: avoid human-only docs inside the skill folder")
    return {"name": name or skill_dir.name, "version": version, "lines": n_lines}


def load_denylist(path):
    terms = []
    if path and Path(path).is_file():
        for raw in Path(path).read_text(encoding="utf-8").splitlines():
            t = raw.strip()
            if not t or t.startswith("#"):
                continue
            scope = "all"
            if t.lower().startswith("skills:"):
                scope, t = "skills", t.split(":", 1)[1].strip()
            if t:
                terms.append((re.compile(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", re.I), t, scope))
    return terms


def strip_code(md_text):
    """Blank out fenced code blocks and inline code so style checks only see prose."""
    out, fence = [], False
    for line in md_text.split("\n"):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            out.append("")
            continue
        out.append("" if fence else re.sub(r"`[^`]*`", "", line))
    return out


def check_file(path, rep, denylist, in_skills):
    where = rel(path)
    if path.suffix.lower() in BINARY_EXT:
        return
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return
    for n, line in enumerate(text.split("\n"), 1):
        for label, rx in PRIVACY_PATTERNS:
            for m in rx.finditer(line):
                hit = m.group(0)
                if label == "email address":
                    local, _, domain = hit.partition("@")
                    if domain.lower().endswith(ALLOWED_EMAIL_DOMAINS) or local.lower() in ALLOWED_EMAIL_LOCALS:
                        continue
                if label == "AWS account id" and hit in ALLOWED_ACCOUNT_IDS:
                    continue
                rep.err(f"{where}:{n}", f"{label}: {hit!r}")
        for rx, term, scope in denylist:
            if (scope == "all" or in_skills) and rx.search(line):
                rep.err(f"{where}:{n}", f"private denylist term: {term!r}")
    if path.suffix.lower() == ".md":
        for n, line in enumerate(strip_code(text), 1):
            for label, rx in STYLE_PATTERNS:
                if rx.search(line):
                    rep.err(f"{where}:{n}", label)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("skills", nargs="*", help="skill folders to validate (default: every folder in skills/)")
    ap.add_argument("--denylist", default=str(ROOT / ".private-denylist.txt"),
                    help="file with private terms, one per line (default: .private-denylist.txt if present)")
    args = ap.parse_args()

    rep = Report()
    skills_root = ROOT / "skills"
    targets = [Path(s).resolve() for s in args.skills] or sorted(
        p for p in skills_root.iterdir() if p.is_dir() and not p.name.startswith("."))
    denylist = load_denylist(args.denylist)

    summary = []
    for skill_dir in targets:
        info = check_skill(skill_dir, rep)
        if info:
            summary.append(info)

    # repository wide: symlinks, privacy, style (only the selected skills when a subset was given)
    scan_roots = targets if args.skills else [ROOT]
    for base in scan_roots:
        for p in walk(base):
            if p.is_symlink():
                rep.err(rel(p), f"symlink not allowed (points to {os.readlink(p)})")
                continue
            if p.is_file():
                check_file(p, rep, denylist, in_skills=skills_root in p.parents)

    print(f"{'skill':24s} {'version':9s} lines")
    for s in summary:
        print(f"{s['name']:24s} {str(s['version']):9s} {s['lines']}")
    for w in rep.warnings:
        print(f"[WARN]  {w}")
    for e in rep.errors:
        print(f"[ERROR] {e}")
    dl = f", denylist terms: {len(denylist)}" if denylist else ""
    print(f"\n{len(summary)} skills, {len(rep.errors)} errors, {len(rep.warnings)} warnings{dl}")
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
