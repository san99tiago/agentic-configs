# AGENTS.md

Instructions for AI coding agents (Claude Code, Kiro CLI, OpenCode, Codex and any tool that reads `AGENTS.md`) working in this repository. Humans should start with [README.md](README.md).

## 🎯 What this repository is

This repository contains **Agentic AI configurations**: portable **Agent Skills** (`skills/<name>/SKILL.md` plus their scripts, references, templates and assets) and the tooling to validate them and replicate them into every agent tool. Everything here is shared **as inspiration**: adapt it to your context before using it.

Current skills (keep this list in sync with `skills/` and with the README):

| Skill | Purpose |
|---|---|
| `cdk-infrastructure` | AWS CDK (Python) project conventions, `cdk.json` app_config pattern, security guardrails, tested project template |
| `drawio-diagrams` | Draw.io architecture diagrams in one house style, with high resolution PNG export and an overlap review loop |
| `animations-santi` | 3Blue1Brown style 3D explainer videos: Manim CE, Kokoro voices, procedural music and SFX, automated QA |
| `ppts-slides-santi` | Single file, animated HTML slide decks (keyboard deck engine, design system, QA and PDF export) |
| `god-synchronizer` | Finds the agents and skills configured in Kiro CLI, Claude Code, OpenCode and Codex, and replicates skills between them as real copies |
| `obsidian-aws-refresh-credentials` | Refreshes the AWS credentials (key ID, secret and session token) of the Obsidian Sync Engine plugin (S3 module) from the session credentials, through the Obsidian Keychain and CLI, for a configurable list of vaults, with masked output |

## 🚨 MANDATORY rules

1. **"MANDATORY - All added skills must be agnostic and NOT REFERENCING any customer or personal info for santi".** A skill must work for anyone, anywhere. Never write into this repository:
   - customer, partner, employer-internal or event names, and names of real people (other than public authors of public tools);
   - emails, phone numbers, usernames, local absolute paths (`/Users/<name>/...`, `/home/<name>/...`), vault or drive paths;
   - AWS account IDs, profile names, real ARNs, internal hostnames or URLs, Slack or Teams channel IDs, ticket IDs;
   - credentials, tokens, keys or anything that looks like one.

   Use placeholders instead: `~/...`, `<your-aws-profile>`, `123456789012`, `example.com`, `acme`, `my-app`. The only allowed traces of the owner are the skill names the owner chose (`animations-santi`, `ppts-slides-santi`) and `metadata.author: san99tiago`.
2. **Agent Skills format.** Every skill follows the open Agent Skills format so it loads in Claude Code, Kiro CLI, OpenCode and Codex (see "Skill format" below).
3. **Author and version.** Every `SKILL.md` declares `metadata.author: san99tiago` and a semantic `metadata.version` (quoted string). New skills start at `"1.0.0"`. Bump PATCH on every change, MINOR for new capabilities, MAJOR for breaking changes.
4. **No symbolic links.** Never commit symlinks, and never install skills as symlinks: replicate real copies (the `god-synchronizer` skill does it safely, with backups).
5. **English only** for everything committed here: skills, docs, comments, templates.
6. **Writing style.** Never use em dashes or double hyphens as punctuation in prose (code, CLI flags, Markdown syntax and Mermaid arrows are fine). Rewrite the sentence with a comma, colon, period or parentheses.
7. **Security guardrails** in any infrastructure content: no public S3 buckets, no S3 static website hosting (use CloudFront + S3 with OAC), no Lambda Function URLs (use API Gateway + Lambda), and no `0.0.0.0/0` security groups for APIs or databases (start with a known CIDR; anything public needs an explicit human confirmation).
8. **Commits belong to the repository owner.** Do not commit or push unless the owner asks, and never add AI co-author trailers to commit messages.
9. **One instruction file.** `AGENTS.md` is the only instruction file of this repository. Do not add tool-specific ones (`CLAUDE.md`, `CLAUDE.local.md`, `.kiro/steering/`, `.cursorrules`, `GEMINI.md`...): put every rule here so all agents share it.

## 📁 Repository layout

```
.
├── AGENTS.md                 # this file: the ONLY instruction file, read natively by every agent
├── README.md                 # human overview, diagrams, license
├── LICENSE                   # Apache License 2.0
├── assets/                   # README screenshots (compressed JPEG, keep each under ~300 KB)
├── scripts/
│   └── validate_skills.py    # structure + privacy + style checks for every skill
└── skills/
    └── <skill-name>/
        ├── SKILL.md          # required: frontmatter + instructions (< 500 lines)
        ├── references/       # optional: deep docs, loaded only when SKILL.md points to them
        ├── scripts/          # optional: small deterministic CLIs
        ├── assets/ | template/ | examples/   # optional: files the agent copies or imitates
        └── ...
```

## 🧩 Skill format

```yaml
---
name: my-skill                 # = folder name, lowercase letters, digits and single hyphens, max 64 chars
description: >-                # what it does + when to use it (+ when not), third person, max 1024 chars
  Does X for Y. Use when the user asks for A, B or C, even if they do not name the tool.
  Do not use for Z.
license: Apache-2.0
metadata:
  author: san99tiago
  version: "1.0.0"
---
```

- Only `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools` are portable across tools (claude.ai uploads reject unknown top level fields), so author and version live under `metadata`.
- Keep `SKILL.md` under 500 lines. Move detail to `references/*.md` (one level deep) and tell the agent exactly when to read each file.
- Scripts are small CLIs that print clear errors. Prefer the Python standard library; when a skill needs a real Python project (for example a video project), it uses Poetry with an in-project `.venv`.
- Paths inside a skill are relative to the skill folder, because each tool installs skills in a different place.
- Skills are written for agents: no README, CHANGELOG or install guide inside a skill folder (templates that a skill copies into a user project may include their own README).

## 🛠️ Workflow for adding or changing a skill

1. Create or edit `skills/<name>/` following the format above.
2. Bump `metadata.version`.
3. Run the validator and fix every error:
   ```bash
   python3 scripts/validate_skills.py                      # all skills
   python3 scripts/validate_skills.py skills/<name>        # one skill
   python3 scripts/validate_skills.py --denylist .private-denylist.txt   # plus your private terms (git ignored)
   ```
4. Test the scripts and templates the skill ships (render, synth, screenshot, dry run).
5. Update `README.md` (skills table, section with what, why and a compressed screenshot in `assets/`, diagrams) and the table at the top of this file.
6. Install or update the skill in your tools with the synchronizer, always as a dry run first:
   ```bash
   python3 skills/god-synchronizer/scripts/sync_skills.py sync --from skills --only <name>           # plan
   python3 skills/god-synchronizer/scripts/sync_skills.py sync --from skills --only <name> --apply   # copy
   ```

## 🤖 Tool compatibility

| Tool | How it reads these instructions | Where skills are installed |
|---|---|---|
| Claude Code | reads `AGENTS.md` natively (v2.1.277 or later) because the repository has no `CLAUDE.md`; a `CLAUDE.md` or `CLAUDE.local.md` here would replace it, so keep none | `~/.claude/skills/` or `.claude/skills/` |
| Kiro CLI / IDE | `AGENTS.md` at the workspace root is always included. Custom agents need `file://AGENTS.md` in `resources` | `~/.kiro/skills/` or `.kiro/skills/` (custom agents also need `skill://~/.kiro/skills/*/SKILL.md` in `resources` and tool access) |
| OpenCode | reads `AGENTS.md` | `~/.config/opencode/skills/` or `.opencode/skills/` |
| Codex | reads `AGENTS.md` | `~/.agents/skills/` or `.agents/skills/` |

The skills in `skills/` are sources: they are not active while you work inside this repository until you install them.

## ✅ Definition of done

- [ ] `python3 scripts/validate_skills.py` passes with zero errors.
- [ ] No customer or personal information (rule 1), no symlinks, no secrets.
- [ ] Scripts and templates of the changed skill were executed at least once.
- [ ] README and this file list the skill and describe it accurately.
- [ ] Nothing committed unless the owner asked.
