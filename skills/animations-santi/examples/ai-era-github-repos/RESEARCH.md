---
title: "Research - AI-era GitHub repos (video source) + Obsidian plugins (appendix)"
date: 2026-10-18
tags: [research, obsidian, github, ai, video]
---

# Research: AI-era GitHub repos + Obsidian plugins worth it in the AI era

> Research date: **2026-10-18**.
> Method: star counts pulled live from the GitHub REST API (`api.github.com/repos/{owner}/{repo}`) on 2026-10-18. Obsidian download counts pulled from the official `community-plugin-stats.json` in [obsidianmd/obsidian-releases](https://github.com/obsidianmd/obsidian-releases) on 2026-10-18 (latest entry timestamp: 2026-10-17). History, launch dates and context come from web sources cited inline.
> Confidence: **[V]** = verified against a primary source today. **[S]** = secondary source only, treat as approximate.

---

## Part A - The mandatory GitHub repos of the AI era

Every star count below is **[V]**, read from the GitHub API on 2026-10-18. "Created" is the repo creation date from the API.

### A1. Personal / autonomous agents

| Repo | Stars (2026-10-18) | Created | What it does | Why it matters |
|---|---|---|---|---|
| [openclaw/openclaw](https://github.com/openclaw/openclaw) (formerly Clawdbot, then Moltbot) | **392,366** | 2025-11-24 | Self-hosted personal AI agent that "really does things" on any OS, driven from chat apps. | Probably the fastest-growing repo in GitHub history: under 11 months to about 390k stars, more than most decade-old projects. Renamed Clawdbot -> Moltbot (2026-01-27, after Anthropic raised trademark concerns) -> OpenClaw (3 days later) **[S]**. Creator Peter Steinberger reportedly joined OpenAI in Feb 2026, and the project continues as open source under a foundation **[S]**. Sources: [morphllm.com/clawdbot](https://www.morphllm.com/clawdbot), [storyboard18](https://www.storyboard18.com/amp/digital/clawdbot-becomes-openclaw-after-trademark-checks-as-open-source-ai-project-evolves-88639.htm), [getclawkit](https://getclawkit.com/blog/openclaw-joins-openai) |
| [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) | **254,896** | 2025-07-22 (public launch about 2026-02-25 **[S]**) | "The agent that grows with you": a self-improving agent with persistent memory (FTS5 + LLM summaries), auto-written reusable skills, 70+ tools, and Telegram/Discord/Slack/WhatsApp gateways. MIT licensed. | It took the open "agent that learns" pattern mainstream. Nous is reportedly raising about $75M at a $1.5B valuation **[S]**. Sources: [hermes-agent.org](https://hermes-agent.org/), [agentic-ai docs](https://agentic-ai.readthedocs.io/en/latest/AgentPlatforms/hermes-agent/), [aiweekly](https://aiweekly.co/node/6459) |

### A2. Coding agents / CLIs

| Repo | Stars | Created | What it does | Why it matters |
|---|---|---|---|---|
| [anomalyco/opencode](https://github.com/anomalyco/opencode) (formerly sst/opencode, which now redirects) | **216,303** | 2025-04-30 | Open-source, provider-agnostic terminal coding agent. | The most-starred open coding agent. Works with any model. |
| [anthropics/claude-code](https://github.com/anthropics/claude-code) | **152,233** | 2025-02-22 | Agentic coding tool in the terminal (this repo holds issues, plugins and docs; the CLI itself is not fully OSS). | It defined the "agent in your terminal" category and is what most Obsidian AI plugins now embed. |
| [openai/codex](https://github.com/openai/codex) | **129,746** | 2025-04-13 | Lightweight coding agent for the terminal (Rust). | OpenAI's open-source answer to Claude Code. |
| [google-gemini/gemini-cli](https://github.com/google-gemini/gemini-cli) | **107,436** | 2025-04-17 | Open-source Gemini agent in the terminal. | Has a generous free tier, Apache-2.0 license. |
| [anthropics/skills](https://github.com/anthropics/skills) | **181,952** | 2025-09-22 | Public repository of Agent Skills (SKILL.md). | Skills became a cross-agent standard: Claude Code, Codex and OpenCode all read them. |
| [github/spec-kit](https://github.com/github/spec-kit) | **141,775** | 2025-08-21 | Toolkit for Spec-Driven Development with AI agents. | Brings "specs first, code second" to agentic coding. |
| [karpathy/nanochat](https://github.com/karpathy/nanochat) | **58,745** | 2025-10-13 | Full-stack ChatGPT clone you can train end to end for about $100. | The modern "learn LLMs from scratch" reference. |

### A3. Agent frameworks, automation, MCP

| Repo | Stars | Created | What it does | Why it matters |
|---|---|---|---|---|
| [n8n-io/n8n](https://github.com/n8n-io/n8n) | **207,904** | 2019-06-22 | Fair-code workflow automation with native AI agent nodes. | It reinvented itself as the low-code AI-agent automation platform. |
| [microsoft/markitdown](https://github.com/microsoft/markitdown) | **190,888** | 2024-11-13 | Converts PDF, Office files and more to Markdown for LLMs. | The default "docs -> LLM-ready Markdown" step, and very handy for Obsidian vaults. |
| [langgenius/dify](https://github.com/langgenius/dify) | **158,794** | 2023-04-12 | Platform for agentic workflows and RAG pipelines. | The leading OSS LLM-app builder. |
| [langchain-ai/langchain](https://github.com/langchain-ai/langchain) | **148,031** | 2022-10-17 | "The agent engineering platform." | The original LLM framework. |
| [browser-use/browser-use](https://github.com/browser-use/browser-use) | **118,396** | 2024-10-31 | Python library for AI browser agents. | Made web-browsing agents a commodity. |
| [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) | **91,351** | 2024-11-19 | Reference MCP servers. | MCP is the "USB-C for AI tools". This repo is the canon. |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | **43,451** | 2023-08-09 | Graph-based stateful agent orchestration. | Production-grade agent control flow. |
| [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) | **38,333** | 2025-03-21 | Playwright browser automation as an MCP server. | The most-used browser MCP for agents. |

### A4. Local inference and UIs

| Repo | Stars | Created | What it does | Why it matters |
|---|---|---|---|---|
| [ollama/ollama](https://github.com/ollama/ollama) | **183,722** | 2023-06-26 | One command to run open models (Qwen, DeepSeek, gpt-oss, Gemma, Kimi...) locally. | Local LLMs for everyone. Many Obsidian AI plugins use it as a backend. |
| [open-webui/open-webui](https://github.com/open-webui/open-webui) | **156,070** | 2023-10-06 | Self-hosted ChatGPT-like UI for Ollama and OpenAI APIs. | The default local AI front end. |
| [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | **131,607** | 2023-03-10 | LLM inference in C/C++ (GGUF). | The engine under most of local AI. |
| [vllm-project/vllm](https://github.com/vllm-project/vllm) | **94,068** | 2023-02-09 | High-throughput LLM serving (PagedAttention). | The industry-standard OSS serving engine. |

### A5. Voice (TTS / STT)

| Repo | Stars | Created | What it does | Why it matters |
|---|---|---|---|---|
| [openai/whisper](https://github.com/openai/whisper) | **110,814** | 2022-09-16 | Robust multilingual speech recognition. | The STT baseline everything compares to. |
| [microsoft/VibeVoice](https://github.com/microsoft/VibeVoice) | **54,867** | 2025-08-25 | "Open-source frontier voice AI": long-form, multi-speaker TTS (podcast-style). | It hit about 55k stars in about 14 months. |
| [ggml-org/whisper.cpp](https://github.com/ggml-org/whisper.cpp) | **54,467** | 2022-09-25 | Whisper in C/C++ (fast on CPU and Apple Silicon). | Offline transcription on laptops and phones. |
| [resemble-ai/chatterbox](https://github.com/resemble-ai/chatterbox) | **27,052** | 2025-04-23 | SoTA open-source TTS with emotion control and voice cloning. | Open TTS with the "ElevenLabs-quality" claim. |
| [nari-labs/dia](https://github.com/nari-labs/dia) | **19,406** | 2025-04-19 | 1.6B-parameter TTS that generates realistic dialogue in one pass. | Multi-speaker dialogue with non-verbal sounds (laughs, coughs). |
| [SWivid/F5-TTS](https://github.com/SWivid/F5-TTS) | **15,418** | 2024-10-08 | Flow-matching zero-shot voice cloning. | High-quality cloning from a few seconds of audio. |
| [SesameAILabs/csm](https://github.com/SesameAILabs/csm) | **14,727** | 2025-02-26 | Conversational Speech Model. | The "uncanny-valley-crossing" voice demo, now open. |
| [hexgrad/kokoro](https://github.com/hexgrad/kokoro) | **9,434** | 2025-01-10 | 82M-parameter TTS, tiny and fast, Apache-2.0. | It tops TTS leaderboards at a fraction of the size. The model itself lives on Hugging Face ([hexgrad/Kokoro-82M](https://hf.co/hexgrad/Kokoro-82M)), so GitHub stars undercount it. See also [remsky/Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI) (5,557). |
| [canopyai/Orpheus-TTS](https://github.com/canopyai/Orpheus-TTS) | **6,359** | 2025-03-08 | Llama-based, human-sounding, emotive TTS. | Streaming, empathetic voices for agents. |

### A6. Video / image generation

| Repo | Stars | Created | What it does | Why it matters |
|---|---|---|---|---|
| [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) (formerly comfyanonymous/ComfyUI, which redirects) | **138,449** | 2023-01-17 | Node-graph GUI, API and backend for diffusion models. | The "operating system" for open image and video generation. |
| [Wan-Video/Wan2.2](https://github.com/Wan-Video/Wan2.2) | **18,001** | 2025-07-28 | Alibaba's open MoE video generation model (T2V, I2V). | The top open video model family. |
| [Wan-Video/Wan2.1](https://github.com/Wan-Video/Wan2.1) | **17,237** | 2025-02-25 | Previous Wan generation. | Started the open video wave of 2025. |
| [lllyasviel/FramePack](https://github.com/lllyasviel/FramePack) | **17,299** | 2025-04-12 | Next-frame-prediction video diffusion that runs on a 6 GB laptop GPU. | Long videos on consumer hardware. |
| [Tencent-Hunyuan/HunyuanVideo](https://github.com/Tencent-Hunyuan/HunyuanVideo) | **12,632** | 2024-11-28 | 13B open video model. | First "Sora-class" open weights. Follow-up: [HunyuanVideo-1.5](https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5) (4,571, lightweight). |
| [Lightricks/LTX-Video](https://github.com/Lightricks/LTX-Video) | **11,129** | 2024-11-20 | Real-time-capable DiT video model. | Fast enough to iterate interactively. Follow-up: [Lightricks/LTX-2](https://github.com/Lightricks/LTX-2) (9,783, created 2026-01-03, audio + video). |

### A7. Programmatic animation (great for explainer videos)

| Repo | Stars | Created | What it does | Why it matters |
|---|---|---|---|---|
| [3b1b/manim](https://github.com/3b1b/manim) | **95,284** | 2015-03-22 | Grant Sanderson's animation engine for math videos. | The 3Blue1Brown look. LLMs now write Manim scripts well. |
| [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | **64,973** | 2020-06-23 | Make videos programmatically with React. | Lets agents write videos as code, with official agent skills. |
| [ManimCommunity/manim](https://github.com/ManimCommunity/manim) | **41,650** | 2020-05-19 | Community-maintained Manim fork (more stable API). | The version most tutorials and LLMs target. |
| [motion-canvas/motion-canvas](https://github.com/motion-canvas/motion-canvas) | **19,383** | 2022-08-03 | TypeScript library for code-driven animations, with an editor. | Good for technical explainer motion graphics. |

### A8. Bridge between both parts: Obsidian x agents (GitHub stars)

| Repo | Stars | Note |
|---|---|---|
| [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills) | **49,722** (created 2026-01-02) | Agent Skills by Obsidian CEO Steph Ango (kepano). They teach Claude Code, Codex and OpenCode the Obsidian CLI, Bases and JSON Canvas. |
| [khoj-ai/khoj](https://github.com/khoj-ai/khoj) | 37,733 | Self-hostable "AI second brain". It also ships an Obsidian plugin. |
| [YishenTu/claudian](https://github.com/YishenTu/claudian) | 15,720 (created 2025-12-05) | Claude Code / Codex inside the vault. |
| [blacksmithgu/obsidian-dataview](https://github.com/blacksmithgu/obsidian-dataview) | 9,399 | |
| [logancyang/obsidian-copilot](https://github.com/logancyang/obsidian-copilot) | 7,850 | |
| [zsviczian/obsidian-excalidraw-plugin](https://github.com/zsviczian/obsidian-excalidraw-plugin) | 7,746 | |
| [brianpetro/obsidian-smart-connections](https://github.com/brianpetro/obsidian-smart-connections) | 5,511 | |
| [coddingtonbear/obsidian-local-rest-api](https://github.com/coddingtonbear/obsidian-local-rest-api) | 3,037 | It now includes an MCP server. |

---

## Part B - Obsidian plugins worth it in the AI era

### B1. Ecosystem numbers (computed 2026-10-18 from official data)

- Plugins in the official community list (`community-plugins.json`): **9,106**. Entries with download stats: 9,063. A third-party tracker reported crossing the **5,000** milestone in 2026-07 ([moritzjung.dev milestones](https://www.moritzjung.dev/obsidian-stats/pluginstats/milestones)). The official JSON shows more, possibly because of a different counting method, so say "9,000+ in the official list" **[V]** or "5,000+" to be conservative.
- Sum of all plugin downloads: **160.8 million** **[V]**. The tracker milestones show 10M (2022-11), 50M (2024-07) and **100M (2026-01)**. Downloads went up 60% in about 9 months, during the agent boom.
- Users: the last company-attributed figure is **about 1 million users (Fast Company, Oct 2023)**, quoted by [MacStories](https://www.macstories.net/news/obsidians-popularity-explained/). No newer official number was found. If you use it, say "over a million users" and cite 2023.
- Core platform shifts in the AI era:
  - **Bases** (core plugin, database views over notes, `.base` files) arrived in **1.9.0 (2025-05-21)** in early access and became public in 1.9.10 ([changelog](https://obsidian.md/changelog/2025-05-21-desktop-v1.9.0/), [Neowin](https://www.neowin.net/news/obsidian-1910-lands-with-a-new-core-plugin-bug-fixes-and-more/), [heise](https://heise.de/-10590574)).
  - **Obsidian CLI** became public in **1.12 (2026-02-27)**: "control Obsidian from your terminal", with an explicit pitch to "give agentic tools the ability to interact with your vault" ([changelog 1.12.4](https://obsidian.md/changelog/2026-02-27-desktop-v1.12.4/), [obsidian.md/cli](https://obsidian.md/cli)).

### B2. Top 25 community plugins by downloads (official stats, 2026-10-18)

| # | Plugin | Downloads |
|---|---|---|
| 1 | Excalidraw | 8,578,184 |
| 2 | Templater | 5,946,353 |
| 3 | Dataview | 5,159,754 |
| 4 | Tasks | 4,441,490 |
| 5 | Git | 3,308,677 |
| 6 | Advanced Tables | 3,289,107 |
| 7 | Calendar | 3,198,967 |
| 8 | Style Settings | 2,778,120 |
| 9 | Kanban | 2,759,609 |
| 10 | **Copilot** (AI) | 2,683,545 |
| 11 | **Claudian** (AI, Claude Code in vault) | 2,445,207 |
| 12 | Remotely Save | 2,313,900 |
| 13 | Iconize | 2,270,744 |
| 14 | QuickAdd | 2,247,218 |
| 15 | TaskNotes | 2,201,668 |
| 16 | Editing Toolbar | 2,049,624 |
| 17 | Omnisearch | 2,011,038 |
| 18 | Minimal Theme Settings | 1,852,636 |
| 19 | Importer (official) | 1,812,744 |
| 20 | Outliner | 1,457,616 |
| 21 | Homepage | 1,388,832 |
| 22 | **Smart Connections** (AI) | 1,241,647 |
| 23 | Linter | 1,215,472 |
| 24 | Recent Files | 1,214,959 |
| 25 | Tag Wrangler | 1,130,225 |

Notable: **two AI plugins (Copilot and Claudian) are in the all-time top 11**. Claudian was created in Dec 2025 and passed 2.4M downloads in about 10 months. The community page shows "2.4M downloads" ([community.obsidian.md/plugins/realclaudian](https://community.obsidian.md/plugins/realclaudian)). Some older search snippets say 528k, which is stale.

### B3. Requested plugins: detail and killer use cases

Downloads come from the official stats JSON on 2026-10-18 **[V]**, unless noted otherwise.

#### Structure / Query

| Plugin | Downloads | What it does | Killer use case |
|---|---|---|---|
| [Dataview](https://github.com/blacksmithgu/obsidian-dataview) | 5.16M | Query language (DQL + JS) over note metadata. | "Every meeting note tagged #client-X from the last 30 days, with its open action items", as a live table. |
| **Bases** (core, 2025) | n/a (core, ships with the app) | Native database views (table, cards) over properties, with filters and formulas. Stored as `.base` files. | A no-code CRM or reading list that updates itself and that agents can edit, since the `.base` format is plain text and covered by kepano/obsidian-skills. |
| [Templater](https://github.com/SilentVoid13/Templater) | 5.95M | Templates with JS, dates, prompts and file operations. | A daily note that auto-inserts the date, the weather and yesterday's unfinished tasks. |
| [Tasks](https://github.com/obsidian-tasks-group/obsidian-tasks) | 4.44M | Vault-wide task management with due dates, recurrence and queries. | One "Today" dashboard that collects checkboxes from 500 notes. |
| [Advanced Tables](https://github.com/tgrosinger/advanced-tables-obsidian) | 3.29M | Markdown table editing (Tab navigation, formulas, sorting). | Edit Markdown tables like a spreadsheet. |
| [Linter](https://github.com/platers/obsidian-linter) | 1.22M | Auto-formats notes (YAML, headings, spacing). | Keeps AI-generated notes clean and consistent in their frontmatter. |
| [Periodic Notes](https://github.com/liamcain/obsidian-periodic-notes) | 781K | Daily, weekly, monthly, quarterly and yearly notes. | A weekly review that rolls up the daily notes. |

#### Visual thinking

| Plugin | Downloads | What it does | Killer use case |
|---|---|---|---|
| [Excalidraw](https://github.com/zsviczian/obsidian-excalidraw-plugin) | **8.58M (#1)** | Hand-drawn whiteboard inside the vault, with links to notes. | Sketch an architecture diagram where each box links to its note. |
| [Kanban](https://github.com/obsidian-community/obsidian-kanban) | 2.76M | Markdown-backed Kanban boards. | Content pipeline: Idea -> Script -> Recorded -> Published. |
| [Calendar](https://github.com/liamcain/obsidian-calendar-plugin) | 3.20M | Sidebar calendar for daily notes. | Click any date to jump to (or create) that day's note. |
| [Iconize](https://github.com/florianwoelki/obsidian-iconize) | 2.27M | Icons and emojis on folders and files. | A vault you can scan by icon. |
| [Style Settings](https://github.com/obsidian-community/obsidian-style-settings) | 2.78M | GUI for theme and CSS variables. | Change the theme without writing CSS. |
| Advanced Canvas | 923K | Extra features for core Canvas (JSON Canvas). | Flowcharts and presentations on Canvas. |

#### AI brain

| Plugin | Downloads | What it does | Killer use case |
|---|---|---|---|
| [Copilot for Obsidian](https://github.com/logancyang/obsidian-copilot) (logancyang) | **2.68M** | Chat with the vault (RAG). It now also "runs AI agents such as Claude Code, Codex and OpenCode inside your vault" (listing text). Supports many providers and local Ollama. | "What did I decide about X across all my notes?" with cited notes. |
| [Claudian](https://github.com/YishenTu/claudian) | **2.45M** | Embeds Claude Code / Codex (also Opencode, Grok, Pi) in a sidebar. The vault becomes the agent's working directory. Desktop only. | "Read my 20 meeting notes from this week and write a status report note, linked." The agent edits files directly. |
| [Smart Connections](https://github.com/brianpetro/obsidian-smart-connections) | 1.24M | Local embeddings that show semantically related notes while you write. Works offline. | Surfaces forgotten notes related to the one you are writing, so links appear without you making them. |
| [Text Generator](https://github.com/nhaouari/obsidian-textgenerator-plugin) | 589K | Prompt templates for generating text with LLMs. | Reusable prompt templates such as "summarize", "generate flashcards" or "outline". |
| [Agent Client](https://github.com/RAIT-09/obsidian-agent-client) | 304K | Chat with Claude Code, Codex and Gemini CLI via the Agent Client Protocol (ACP). | One sidebar for any ACP agent. |
| [Smart Composer](https://github.com/glowingjade/obsidian-smart-composer) | 177K | Cursor-style chat with @-mentioned note context and one-click apply edits. | "Rewrite this section using @note-A and @note-B" with a diff preview. |
| [ChatGPT MD](https://github.com/bramses/chatgpt-md) | 149K | Chat threads stored as notes (OpenAI, OpenRouter, Ollama). | Every AI conversation becomes a searchable note. |
| [Local GPT](https://github.com/pfrankov/obsidian-local-gpt) | 103K | Private, offline AI via Ollama. | AI on sensitive notes with no data leaving the laptop. |
| [Khoj](https://github.com/khoj-ai/khoj) | 54.8K (plugin); repo 37.7K stars | Self-hostable AI second brain with search, chat and scheduled agents. | Ask your vault from your phone or WhatsApp through the Khoj server. |

#### Automation / Sync / Agent bridges

| Plugin | Downloads | What it does | Killer use case |
|---|---|---|---|
| [Git](https://github.com/Vinzent03/obsidian-git) | 3.31M | Auto commit, pull and push of the vault. | Version history for everything, including undo of AI edits. |
| [Remotely Save](https://github.com/remotely-save/remotely-save) | 2.31M | Sync via S3, Dropbox, OneDrive or WebDAV. | Free sync to your own S3 bucket (keep it private). |
| [QuickAdd](https://github.com/chhoumann/quickadd) | 2.25M | Macros and capture commands. | A one-keystroke "capture idea to inbox". It also has AI macros. |
| [Omnisearch](https://github.com/scambier/obsidian-omnisearch) | 2.01M | Fuzzy full-text search, including PDFs and OCR on images. | Find text inside screenshots and PDFs. |
| [Local REST API with MCP](https://github.com/coddingtonbear/obsidian-local-rest-api) | **798K** | Secure HTTPS REST API plus a built-in **MCP server** for the vault. | Claude Desktop, Claude Code or any MCP client reads, searches and patches notes while Obsidian is running. |
| Advanced URI | 676K | `obsidian://` URIs for any command or file. | Shortcuts, Raycast and agents trigger vault actions. |
| Self-hosted LiveSync | 1.02M | CouchDB real-time sync. | Self-hosted real-time sync. |
| MCP Connector (istefox) | 48.6K | MCP for Claude Desktop, Claude Code and Cline, with semantic search and templates. | An alternative MCP bridge. |
| Semantic Notes Vault MCP (aaronsb) | 29.7K | Built-in MCP with semantic access. | |
| [Spaced Repetition](https://github.com/st3v3nmw/obsidian-spaced-repetition) | 617K | Flashcards and note review (SM-2 style). | Ask the AI to generate `Q::A` flashcards from a note, then review them daily. |
| **Obsidian CLI** (core, 1.12) | n/a | `obsidian search/read/create/eval` from the terminal. | Any terminal agent can drive the vault. Pair it with [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills) (49.7K stars). |

---

## B4. Recommended TOP 10 for a 5-minute video (4 themes)

```mermaid
mindmap
  root((Obsidian in the AI era))
    Structure and Query
      Bases core
      Dataview 5.2M
      Templater 5.9M
    Visual thinking
      Excalidraw 8.6M
      Kanban 2.8M
    AI brain
      Copilot 2.7M
      Claudian 2.4M
      Smart Connections 1.2M
    Automation and Sync
      Local REST API with MCP 0.8M
      Git 3.3M
```

| # | Theme | Pick | Downloads | One-line hook for narration |
|---|---|---|---|---|
| 1 | Structure / Query | **Bases** (core) | built in | "Notion-style databases, but they are just Markdown files." |
| 2 | Structure / Query | **Dataview** | 5.2M | "Your vault as a database you can query." |
| 3 | Structure / Query | **Templater** | 5.9M | "Every new note starts 80% written." |
| 4 | Visual thinking | **Excalidraw** | 8.6M (#1 plugin overall) | "The most downloaded plugin is a whiteboard." |
| 5 | Visual thinking | **Kanban** | 2.8M | "Boards made of plain Markdown." |
| 6 | AI brain | **Copilot** | 2.7M | "Chat with your second brain, or run agents in it." |
| 7 | AI brain | **Claudian** | 2.4M in about 10 months | "Claude Code living inside your vault." |
| 8 | AI brain | **Smart Connections** | 1.2M | "AI that finds the links you forgot to make, offline." |
| 9 | Automation / Sync | **Local REST API with MCP** (+ Obsidian CLI) | 0.8M | "The door that lets any AI agent into your notes." |
| 10 | Automation / Sync | **Git** | 3.3M | "Time travel and an undo button for AI edits." |

Honorable mentions: Tasks (4.4M), Omnisearch (2.0M), Smart Composer (177K), Spaced Repetition (617K), Remotely Save (2.3M).

## B5. Striking facts for narration

1. **160 million+ plugin downloads** in total (official stats, 2026-10-18). The total went from 100M (Jan 2026) to 160M in about 9 months.
2. **9,000+ community plugins** in the official list (9,106 on 2026-10-18). The list had **100** plugins in Feb 2021.
3. **The #1 plugin is a drawing tool**: Excalidraw, with 8.6M downloads, ahead of every AI plugin.
4. **Two AI plugins are already in the all-time top 11**. Claudian (Claude Code in the vault) reached about **2.4M downloads in roughly 10 months**, almost as many as Kanban got in years.
5. Obsidian itself went "agent-native": **Bases** (May 2025), **the CLI** (Feb 2026), and the CEO's **obsidian-skills** repo (about **50K GitHub stars** since Jan 2026).
6. User base: "over a million users" is the last public figure (Fast Company, 2023). Cite it with its date.

## Sources

- GitHub REST API (stars, created dates), queried 2026-10-18: `https://api.github.com/repos/{owner}/{repo}`
- Obsidian official stats: https://raw.githubusercontent.com/obsidianmd/obsidian-releases/master/community-plugin-stats.json and https://raw.githubusercontent.com/obsidianmd/obsidian-releases/master/community-plugins.json
- Plugin milestones: https://www.moritzjung.dev/obsidian-stats/pluginstats/milestones
- Claudian community page: https://community.obsidian.md/plugins/realclaudian
- Obsidian 1.9.0 changelog (Bases): https://obsidian.md/changelog/2025-05-21-desktop-v1.9.0/
- Bases public (1.9.10): https://www.neowin.net/news/obsidian-1910-lands-with-a-new-core-plugin-bug-fixes-and-more/
- heise on Bases: https://heise.de/-10590574
- Obsidian 1.12 (CLI): https://obsidian.md/changelog/2026-02-27-desktop-v1.12.4/
- Obsidian CLI page: https://obsidian.md/cli
- Obsidian users (about 1M, 2023): https://www.macstories.net/news/obsidians-popularity-explained/
- OpenClaw history: https://www.morphllm.com/clawdbot , https://www.storyboard18.com/amp/digital/clawdbot-becomes-openclaw-after-trademark-checks-as-open-source-ai-project-evolves-88639.htm , https://getclawkit.com/blog/openclaw-joins-openai
- Hermes Agent: https://hermes-agent.org/ , https://agentic-ai.readthedocs.io/en/latest/AgentPlatforms/hermes-agent/ , https://aiweekly.co/node/6459
- kepano/obsidian-skills: https://github.com/kepano/obsidian-skills

# LICENSE

Copyright 2026 Your Name
