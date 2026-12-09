# 🤖 agentic-configs

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
![Agent Skills](https://img.shields.io/badge/format-Agent_Skills-8E48FF)
![Kiro](https://img.shields.io/badge/Kiro_CLI-ready-00D1B2)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-FF9900)
![OpenCode](https://img.shields.io/badge/OpenCode-ready-41B3FF)
![Codex](https://img.shields.io/badge/Codex-ready-38EF7D)

**Portable Agentic AI configurations**: a curated set of **Agent Skills** (instructions + scripts + templates) that any coding agent can load, plus the tooling to validate them and keep every agent tool on your machine in sync. Write a skill once, use it in **Kiro, Claude Code, OpenCode, Codex** or any other coding agent system. 🚀

> 💡 **Shared as inspiration.** These configurations encode one person's workflows and house styles. Read them, borrow the ideas, and adapt them to your context before relying on them. They come with no warranty (see the [license](#license)).

---

## 🧭 Why this repository exists

Every coding agent tool keeps its own folder of skills, agents and rules. Without a plan you end up with:

- 😵 the same skill copied by hand into three tools, each one slightly different;
- 🔗 fragile symlinks that break when a tool updates or a folder moves;
- 🙈 private details (customer names, local paths, profiles) leaking into skills you want to share.

This repository solves that with three ideas:

1. **One source of truth**: skills live here, versioned with Git, as plain folders.
2. **One open format**: every skill follows the [Agent Skills](https://agentskills.io) layout (`SKILL.md` with `name`, `description`, `license` and `metadata`), which Kiro, Claude Code, OpenCode and Codex all read.
3. **Real copies everywhere**: the `god-synchronizer` skill replicates skills into each tool as real files (no symlinks), with backups and a one-command undo.

## 🌐 Why "agentic" and generic

The skills are written **for agents, not for one product**:

- 🧩 **Tool agnostic**: no Claude-only or Kiro-only frontmatter, relative paths inside each skill, and instructions that use plain shell and Python. The same folder works wherever the Agent Skills format is supported.
- 🕵️ **Person and customer agnostic** (a MANDATORY rule in [AGENTS.md](AGENTS.md)): no customer names, emails, local paths, account IDs or credentials. Placeholders like `~/...`, `example.com`, `acme` and `<your-aws-profile>` instead. `scripts/validate_skills.py` enforces it, and accepts a private, git-ignored denylist for your own sensitive terms.
- 🧪 **Deterministic where it matters**: anything fragile (syncing folders, linting diagrams, rendering decks, validating videos) is a script the agent runs, not prose it has to reinterpret.
- 📜 **One instruction file for every agent**: [AGENTS.md](AGENTS.md) holds the contributor rules, and Kiro, Claude Code, OpenCode and Codex all read it natively. No tool-specific instruction files.

```mermaid
flowchart LR
    subgraph REPO["📦 agentic-configs (Git)"]
        A[AGENTS.md<br/>rules for every agent]
        S[skills/*<br/>Agent Skills format]
        V[scripts/validate_skills.py<br/>structure, privacy, style]
    end
    S --> G{{"🔄 god-synchronizer<br/>newest wins · real copies · backups"}}
    G --> K["Kiro CLI / IDE<br/>~/.kiro/skills"]
    G --> C["Claude Code<br/>~/.claude/skills"]
    G --> O["OpenCode<br/>~/.config/opencode/skills"]
    G --> X["Codex + Agent Skills readers<br/>~/.agents/skills"]
    G --> Y["Any other agent<br/>--target NAME=PATH"]
    V -. checks .-> S
    A -. guides .-> S
```

---

## 🧰 The skills

| Skill | What it gives your agent | Version |
|---|---|---|
| 🏗️ [`cdk-infrastructure`](skills/cdk-infrastructure/SKILL.md) | AWS CDK (Python) conventions, mandatory security guardrails and a tested project template | 1.0.0 |
| 🗺️ [`drawio-diagrams`](skills/drawio-diagrams/SKILL.md) | Architecture diagrams in one Draw.io house style, with an overlap linter and DPI-400 export | 1.0.0 |
| 🎬 [`animations-santi`](skills/animations-santi/SKILL.md) | 3Blue1Brown-style 3D explainer videos: Manim, Kokoro voices, procedural music and SFX, automated QA | 1.0.0 |
| 🎤 [`ppts-slides-santi`](skills/ppts-slides-santi/SKILL.md) | Single-file animated HTML decks with a keynote style, QA, screenshots and PDF export | 1.0.0 |
| 🔄 [`god-synchronizer`](skills/god-synchronizer/SKILL.md) | Finds the agents and skills of every tool and keeps skills in sync as real copies | 1.0.0 |
| 🔑 [`obsidian-aws-refresh-credentials`](skills/obsidian-aws-refresh-credentials/SKILL.md) | Refreshes the AWS credentials (session token included) of the Obsidian Sync Engine plugin (S3 module) from the session, with masked output | 2.0.0 |

### 🏗️ cdk-infrastructure

**What**: one convention for every AWS CDK project in Python. An `infrastructure/` folder, `cdk.json` with an `app_config` block per environment (selected with `DEPLOYMENT_ENVIRONMENT`), the `{main_resources_name}-{purpose}-{env}` naming rule, one stack per logical group, global tagging, Poetry with an in-project `.venv`, and CDK assertion tests. It ships `assets/project-template/` (API Gateway + Lambda + DynamoDB) that passes `pytest` and `cdk synth` out of the box.

**Why it matters**: infrastructure generated by agents drifts fast without rules. This skill makes every new project look the same, and bakes in guardrails agents tend to forget: no public buckets, no S3 website hosting (CloudFront + private S3 with OAC instead), no Lambda Function URLs (API Gateway + Lambda instead), no open security groups for APIs or databases without a human confirmation.

![cdk-infrastructure in action: template tests and synth](assets/cdk-infrastructure.jpg)

### 🗺️ drawio-diagrams

**What**: editable `.drawio` architecture diagrams in a single house style (current AWS icons at 78x78 with a white stroke, solid colored groups, sharp black orthogonal arrows, separate labels, red flow annotations). It includes `check_drawio.py`, a linter that finds icon and label overlaps (estimating real text width) and broken edges before rendering, `export.sh` for preview, DPI-400 PNG, SVG and PDF exports on macOS, Linux and Windows, and two reference diagrams.

**Why it matters**: diagrams are where agents fail visibly (overlapping labels, crossing arrows, blank icons). A fixed style plus a lint, render, look, iterate loop turns "a diagram" into one you can put in front of a customer or a review board.

![drawio-diagrams in action: serverless GenAI agent reference architecture](assets/drawio-diagrams.jpg)

### 🎬 animations-santi

**What**: research a topic and produce a narrated 3D explainer video (MP4 + SRT subtitles + YouTube chapters). Manim CE renders the 3D world, Kokoro-82M voices it locally (multilingual; Amazon Polly optional), NumPy/SciPy synthesize music that changes per act plus 18 sound effects, ffmpeg mixes to -16 LUFS, and Whisper validates the narration. The refined kit adds neutral icons, syntax-colored code cards, terminals, browser and app mockups, chat bubbles, captions and a beat-synced scene base, and the template renders a demo end to end with every check passing.

**Why it matters**: explainer videos usually need a designer, a voice actor and an editor. Here every frame, sound and word is code: reproducible, versioned, fact-checked against the research, and validated automatically (format, loudness, black gaps, transcript match) before anyone watches it.

![animations-santi in action: frames from a long explainer and from the template demo](assets/animations-santi.jpg)

### 🎤 ppts-slides-santi

**What**: presentation-grade decks as **one self-contained HTML file**. A 1600x900 stage that scales to any screen, cinematic transitions, staggered entrances, self-drawing SVG diagrams, live counters, a timeline engine for animated processes (agent loops, chats, pipelines), code windows with highlighting, typed terminals, speaker notes (N), an index (I), fullscreen (F), deep links and PDF export. It ships the engine with 13 sample slides, `deck_qa.py` (offline, style and density checks), `render_deck.sh` (per-slide screenshots, contact sheet, PDF) and `embed_assets.py` (inline images).

**Why it matters**: slide tools fight agents, HTML does not. The agent writes real code, real diagrams and real numbers, the engine makes them move, and the QA loop (screenshots the agent actually looks at) catches overflow and overlaps before the talk.

![ppts-slides-santi in action: sample slides from the template](assets/ppts-slides-santi.jpg)

### 🔄 god-synchronizer

**What**: discovers the agents and skills configured in Kiro CLI, Claude Code, OpenCode and Codex (`~/.agents`), plus any custom path, and replicates skills between them as **real copies**: the newest version wins, symlinked skills are materialized, missing skills are copied, installer-managed git checkouts are left alone, and every change is backed up with `restore <id>`. It also reports agents that exist in only one tool and Kiro agents that cannot see global skills.

**Why it matters**: a skill you improve in one tool should not stay stale in the others, and a symlink should not be the only thing holding your setup together. One dry run shows exactly what will change; one command applies it; one command undoes it.

![god-synchronizer in action: scan, apply and an idempotent second run](assets/god-synchronizer.jpg)

### 🔑 obsidian-aws-refresh-credentials

**What**: takes the AWS credentials of the current session (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN`, or an AWS CLI profile) and applies them to the S3 module of the Obsidian [Sync Engine](https://sync.consensia.cc/deep-dive/modules/s3) plugin, for every vault you registered. Sync Engine keeps the key ID in its `data.json` and the two secrets in the Obsidian Keychain, so `refresh_credentials.py` (standard library only) writes the secrets through the official Obsidian CLI (`obsidian eval`), updates `data.json` with a private backup, and calls the plugin's reload hook: no restart. It offers a dry run, an optional `head-bucket` check, an optional sync right after, and a one-time `--enable-cli` setup. The default vault list lives in `~/.config/obsidian-aws-refresh-credentials/vaults.txt`; add more with `--add-vault`, or target others once with `--vault`.

**Why it matters**: temporary credentials (assumed roles, IAM Identity Center) are the safe default, but they expire every few hours, and renewing them by hand means pasting three secrets into a settings screen, per vault, while agents that "help" tend to print them. Here no secret reaches the log or the process list (masked key ID, secrets shown as a length, values handed over in a `0600` temporary file that is deleted at once), and the dry run compares SHA-256 digests only.

```mermaid
flowchart LR
    E["AWS credentials<br/>key ID · secret · session token<br/>session env or profile"] --> S{{"refresh_credentials.py<br/>dry run · backup · masked log"}}
    V["vaults.txt · --vault · env list"] --> S
    S -->|"obsidian eval"| K["Obsidian Keychain<br/>secret key · session token"]
    S --> D["Sync Engine data.json<br/>key ID · Keychain names"]
    K --> R["plugin reload hook · sync"]
    D --> R
```

---

## 🚀 Quick start

```bash
git clone https://github.com/san99tiago/agentic-configs.git
cd agentic-configs

# 1. Validate the skills (structure, privacy, writing style)
python3 scripts/validate_skills.py

# 2. See what would change in your tools (read only)
python3 skills/god-synchronizer/scripts/sync_skills.py scan --from skills

# 3. Install or update the skills everywhere as real copies (dry run first, then apply)
python3 skills/god-synchronizer/scripts/sync_skills.py sync --from skills --prefer skills --only cdk-infrastructure,drawio-diagrams
python3 skills/god-synchronizer/scripts/sync_skills.py sync --from skills --prefer skills --only cdk-infrastructure,drawio-diagrams --apply

# Undo the last run if needed
python3 skills/god-synchronizer/scripts/sync_skills.py backups
python3 skills/god-synchronizer/scripts/sync_skills.py restore <backup-id> --apply
```

Prefer manual installs? Copy a folder (never symlink it): `cp -R skills/drawio-diagrams ~/.claude/skills/` (or `~/.kiro/skills/`, `~/.config/opencode/skills/`, `~/.agents/skills/`). Kiro custom agents also need `"skill://~/.kiro/skills/*/SKILL.md"` in their `resources`.

Then just ask your agent: *"draw the architecture of this repo"*, *"make a 3D explainer video about vector databases"*, *"build a 20 minute deck about our API"*, *"scaffold the CDK infrastructure for this service"*, *"sync my skills"* or *"refresh the AWS credentials of my Obsidian vault"*.

## 🧩 Compatibility

| Tool | Reads the repo rules | Loads skills from | Notes |
|---|---|---|---|
| Kiro CLI / IDE | `AGENTS.md` (always included) | `~/.kiro/skills`, `.kiro/skills` | custom agents need `skill://` resources, tool access and `file://AGENTS.md` |
| Claude Code | `AGENTS.md` (native since v2.1.277; no `CLAUDE.md` on purpose) | `~/.claude/skills`, `.claude/skills` | `metadata` fields are portable to claude.ai uploads too |
| OpenCode | `AGENTS.md` | `~/.config/opencode/skills` (also Claude and `~/.agents` paths) | |
| Codex | `AGENTS.md` | `~/.agents/skills`, `.agents/skills` | |
| Anything else | `AGENTS.md` is an open convention | any folder | `sync_skills.py --target NAME=PATH` |

## 🏛️ Anatomy of a skill

```mermaid
flowchart TB
    M["🏷️ Frontmatter (always in context)<br/>name · description · license · metadata.author · metadata.version"]
    B["📘 SKILL.md body (loaded when the skill triggers)<br/>workflow, rules, decision points, under 500 lines"]
    R["📚 references/*.md (read on demand)<br/>deep docs: cookbooks, specs, formats"]
    X["⚙️ scripts/ (executed, not read)<br/>validators, renderers, scaffolders, sync"]
    T["🎁 assets/ · template/ · examples/<br/>files the agent copies or imitates"]
    M --> B --> R
    B --> X
    B --> T
```

## 📁 Repository layout

```
.
├── AGENTS.md                      # the only instruction file, read by every coding agent (MANDATORY: agnostic skills)
├── README.md
├── LICENSE                        # Apache License 2.0
├── assets/                        # compressed screenshots used in this README
├── scripts/
│   └── validate_skills.py         # structure + privacy + style checks
└── skills/
    ├── cdk-infrastructure/        # SKILL.md, references/, assets/project-template/
    ├── drawio-diagrams/           # SKILL.md, references/, scripts/, examples/
    ├── animations-santi/          # SKILL.md, references/, scripts/, template/, examples/
    ├── ppts-slides-santi/         # SKILL.md, references/, scripts/, assets/deck-template.html
    ├── god-synchronizer/          # SKILL.md, references/, scripts/sync_skills.py
    └── obsidian-aws-refresh-credentials/   # SKILL.md, scripts/refresh_credentials.py
```

## ✅ Quality gates

- `python3 scripts/validate_skills.py`: portable frontmatter, `metadata.author: san99tiago`, semantic `metadata.version`, name equals folder, description under 1024 characters, `SKILL.md` under 500 lines, no symlinks, no home paths, emails, account IDs, keys or tokens, no em dashes in prose. Add `--denylist .private-denylist.txt` (git ignored) for your own private terms.
- Every script and template shipped by a skill was executed: CDK template (`pytest`, `cdk synth` for two environments), Draw.io examples (lint + PNG, SVG and PDF export), video template (full pipeline at 960x540 with all 8 checks passing), deck template (QA, 13 screenshots, PDF), synchronizer (scan, apply, idempotent rerun and exact restore in a sandbox HOME), Obsidian credentials refresh (against a real vault with Sync Engine 3.5.1: CLI setup, dry run, apply with temporary credentials, live plugin reload, `head-bucket` check, sync start, idempotent rerun and a vault without the plugin).

## 🤝 Contributing

Read [AGENTS.md](AGENTS.md) first (agents read it automatically). In short: keep skills agnostic, follow the Agent Skills format, bump `metadata.version`, run the validator, test what you ship, and update this README.

# LICENSE

Copyright 2026 Santiago Garcia Arango

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE) for the full text. The configurations are provided "as is", as inspiration, without warranties or conditions of any kind.
