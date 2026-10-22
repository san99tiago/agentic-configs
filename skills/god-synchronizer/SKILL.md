---
name: god-synchronizer
description: >-
  Finds the agents and skills configured in every coding agent tool on the machine (Kiro CLI and IDE,
  Claude Code, OpenCode, Codex and the ~/.agents standard folder, plus any custom path) and keeps their
  skills in sync as real copies, never symbolic links: the newest version of each skill wins, symlinked
  skills are materialized, missing skills are replicated, installer-managed git checkouts are left alone,
  and every change is backed up with a one-command restore. Also reports agents per tool, agents missing
  in other tools and Kiro agents that cannot see global skills. Use whenever the user says "sync my
  skills", "sincroniza", "replicate my agents or skills", "update all my tools", "god sync", after
  creating, installing or editing a skill in one tool, or when a skill is missing or broken in another
  tool. Do not use for MCP server or general settings migration.
license: Apache-2.0
metadata:
  author: san99tiago
  version: "1.0.0"
---

# god-synchronizer

Every coding agent tool keeps its own skills folder. This skill makes them all hold **the same, newest skills as real files**, so an update made in one tool reaches the others and nothing depends on fragile symlinks. One deterministic script does the work (`scripts/sync_skills.py`, Python standard library only); the agent's job is to run it in the right order, explain the plan and get confirmation before changing global configuration.

```mermaid
flowchart LR
    S[scan<br/>tools, agents, skills] --> P[sync dry run<br/>plan per skill and tool]
    P --> C{user confirms?}
    C -- yes --> A[sync --apply<br/>backup + atomic copies]
    C -- adjust --> P
    A --> V[verify<br/>second dry run = nothing to do]
    V --> R[report<br/>backup id + undo command]
```

## What it finds

| Tool | Skills folder (global) | Project folder (`--project DIR`) | Agents (reported) |
|---|---|---|---|
| `kiro` | `~/.kiro/skills` | `DIR/.kiro/skills` | `~/.kiro/agents/*.json`, `*.md` |
| `claude` | `~/.claude/skills` | `DIR/.claude/skills` | `~/.claude/agents/*.md` |
| `opencode` | `~/.config/opencode/skills` | `DIR/.opencode/skills` | `~/.config/opencode/agents/*.md` |
| `agents` | `~/.agents/skills` (Codex and other readers of the open standard) | `DIR/.agents/skills` | |
| custom | `--target NAME=PATH` (any other agent system) | | |

A tool is included when its home folder exists or its CLI is on the PATH (`--tools` restricts the list). Details, instruction files and loading rules per tool: `references/tool-locations.md`.

## Sync rules

1. **Real copies only.** A skill folder that is a symlink, or contains symlinks, is replaced by a real copy (the link is unlinked, its target is never touched).
2. **Newest wins.** Highest `metadata.version` (or top level `version`) first, then the most recent file change. `--prefer TOOL` (or a `--from` folder name) forces a source. Same version with different content is reported as a CONFLICT.
3. **Union.** A skill present anywhere is copied everywhere. Deletions are never propagated: to remove a skill, delete it in every tool.
4. **Hands off what others manage.** Skills inside a git checkout, or symlinked into one (for example a skill suite installed with `git clone` plus a setup script), are reported as `managed` and skipped unless `--include-managed`. Folders over `--max-mb` (default 50) are skipped. Hidden folders, `synced` (reserved by Claude Code for claude.ai skills) and plugin skills are ignored.
5. **Reversible.** `--apply` writes each copy to a temporary folder and swaps it in atomically, moves replaced folders to `~/.god-synchronizer/backups/<id>/`, records removed links, and `restore <id> --apply` undoes the whole run (whatever the restore replaces is moved aside inside the backup, never deleted, so edits made after the sync survive).

## Workflow

1. **Scan** (read only):
   ```bash
   python3 <this-skill-dir>/scripts/sync_skills.py scan                 # add --verbose to list every skill
   python3 <this-skill-dir>/scripts/sync_skills.py scan --from <repo>/skills   # include a repository of skills as a source
   ```
   Explain the TOOLS table, the SKILLS matrix (`ok`, `+ copy`, `^ update`, `~ unlink`, `managed`, `too big`, `broken`) with the winner per skill, and the AGENTS section.
2. **Plan with the user**: `sync` (dry run) prints every action. Decide together:
   - exclusions for skills a tool already gets another way (for example from a plugin or marketplace): `--exclude name,glob*`, or persist them in `~/.config/god-synchronizer/config.json`;
   - `--prefer <tool>` when one tool is the source of truth, `--from <folder>` for a skills repository;
   - `--prune-broken` to remove dangling skill links, `--include-managed` only if the user wants managed suites copied too.
3. **Confirm before applying.** These are the user's global configurations: show the plan summary and the conflicts and wait for an explicit yes (unless the user already asked to apply).
4. **Apply**: `sync ... --apply`. Keep the printed backup id.
5. **Verify**: run the same `sync` again: it must print `PLAN: nothing to do`. Optionally check that each tool loads a synced skill, for example `claude -p "Reply YES or NO: do you have a skill named <name>?"`, `kiro-cli chat --no-interactive "..."`, `codex exec "..."`.
6. **Report**: actions per type, conflicts and how they were resolved, managed and skipped skills, Kiro agents without `skill://` resources (they cannot see global skills until `"skill://~/.kiro/skills/*/SKILL.md"` is added to their `resources`, and the agent must allow tool use), the backup id and the undo command `sync_skills.py restore <id> --apply`.

## Agents

The scan inventories agents per tool and lists the ones that exist only in one tool. Agent formats differ (Kiro JSON or Markdown with MCP servers and hooks, Claude Code subagent Markdown, OpenCode Markdown with `mode` and `permission`), so agents are **never converted automatically**. When the user asks to port an agent, follow `references/agent-formats.md`, show the converted file before writing it, and back up anything you overwrite.

## Options

| Option | Effect |
|---|---|
| `--tools kiro,claude` | limit the tools |
| `--target NAME=PATH` | add any other skills folder (repeatable) |
| `--from DIR` | read-only source of skills, for example this repository's `skills/` (repeatable) |
| `--prefer NAME` | this tool or source wins whenever it has the skill |
| `--only a,b` / `--exclude a,b*` | restrict or skip skills |
| `--project DIR` | sync project level folders instead of the global ones |
| `--include-managed` | also copy skills that live in git checkouts |
| `--prune-broken` | remove dangling skill symlinks |
| `--max-mb N` | skip larger skill folders (default 50) |
| `--json` / `--verbose` | machine readable output / list every skill |
| `backups`, `restore <id> [--apply]` | list backups, undo a run |

Optional config (`~/.config/god-synchronizer/config.json`): `{"exclude": ["name", "glob*"], "agents_exclude": ["glob*"], "targets": {"name": "~/path"}, "prefer": "kiro"}`.

## Safety rules

- Dry run first, always. Never pass `--apply` before the user has seen the plan.
- Never delete a skill that exists only in one tool, never edit skill content, never touch managed or reserved folders.
- Symlinks are unlinked, never followed for deletion; replaced folders go to the backup, not to the trash.
- If an action fails, the script continues, reports it and exits with code 1: report the failure, do not retry blindly.

## Files

- `scripts/sync_skills.py`: discovery, plan, apply, backups, restore (Python 3.9+, standard library only)
- `references/tool-locations.md`: skills, agents, instructions and MCP locations per tool, and how each tool loads skills
- `references/agent-formats.md`: field by field mapping between Kiro, Claude Code and OpenCode agents
