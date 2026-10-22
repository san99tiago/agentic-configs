# Where each tool keeps its configuration

Verified against each tool's documentation in October 2026. Paths with `~` are global (per user); paths without it are per project (relative to the repository root).

## Skills

| Tool | Global | Project | Loading notes |
|---|---|---|---|
| Claude Code | `~/.claude/skills/<name>/SKILL.md` | `.claude/skills/<name>/SKILL.md` (also nested `<subdir>/.claude/skills`) | loaded automatically; plugins add `<plugin>/skills`; claude.ai account skills appear under `~/.claude/skills/synced/` (managed by Claude Code: never edit); a folder named `synced` is reserved |
| Kiro CLI / IDE | `~/.kiro/skills/<name>/SKILL.md` | `.kiro/skills/<name>/SKILL.md` | the default agent loads both; **custom agents only see skills listed in `resources`** with `skill://` URIs, for example `"skill://~/.kiro/skills/*/SKILL.md"` and `"skill://.kiro/skills/*/SKILL.md"`, and they need tool access (skills are exposed through a tool: with `"tools": []` no skill is visible, observed on Kiro CLI 2.32); workspace skills win on name clashes |
| OpenCode | `~/.config/opencode/skills/<name>/SKILL.md` | `.opencode/skills/<name>/SKILL.md` | also reads the Claude compatible (`~/.claude/skills`, `.claude/skills`) and agent compatible (`~/.agents/skills`, `.agents/skills`) folders |
| Codex | `~/.agents/skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md` (from the current folder up to the repository root) | admin `/etc/codex/skills`, bundled system skills; optional `agents/openai.yaml` per skill |

Common format (Agent Skills): frontmatter `name` (= folder name, lowercase, digits, single hyphens, max 64), `description` (max 1024 characters), optional `license`, `compatibility`, `metadata` (string map) and `allowed-tools`. Claude Code accepts more fields, but uploads to claude.ai reject unknown top level fields, so keep author and version under `metadata`.

## Agents

| Tool | Global | Project | Format |
|---|---|---|---|
| Kiro CLI | `~/.kiro/agents/<name>.json` or `<name>.md` | `.kiro/agents/` | JSON or Markdown with YAML frontmatter: `name`, `description`, `prompt` (or body), `model`, `tools`, `allowedTools`, `resources`, `mcpServers`, `includeMcpJson`, `hooks`, `permissions`, `welcomeMessage` |
| Claude Code | `~/.claude/agents/<name>.md` | `.claude/agents/` | Markdown subagent: `name`, `description` (required), `tools`, `disallowedTools`, `model`, `permissionMode`, `maxTurns`, `skills`, `mcpServers`, `hooks`, `memory`, `effort`, `color`...; body = system prompt |
| OpenCode | `~/.config/opencode/agents/<name>.md` | `.opencode/agents/` | Markdown: file name = agent name; `description` (required), `mode` (`primary`, `subagent`, `all`), `model` (`provider/model-id`), `temperature`, `permission`, `steps`...; body = prompt |

## Instructions and MCP (report only, the synchronizer never edits them)

| Tool | Instructions | MCP servers |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md`, `./CLAUDE.md` (imports with `@path`), reads `AGENTS.md` when no `CLAUDE.md` exists | `~/.claude.json` (user and local scopes), `.mcp.json` (project) |
| Kiro | `~/.kiro/steering/*.md`, `.kiro/steering/*.md`, `AGENTS.md` (always included at the workspace root) | `~/.kiro/settings/mcp.json`, `.kiro/settings/mcp.json`, per agent `mcpServers` |
| OpenCode | `AGENTS.md`, `~/.config/opencode/AGENTS.md` | `opencode.json` / `opencode.jsonc` (`mcp` key) |
| Codex | `AGENTS.md`, `~/.codex/AGENTS.md` | `~/.codex/config.toml` (`[mcp_servers.<name>]`) |

## Installer manifests

Some installers keep a hidden manifest in the skills folder (for example `~/.agents/.skill-lock.json` from the `skills` CLI, or other `.<name>.json` files with a `skills` map). The synchronizer reads them only to annotate skills in `--json` output; it never edits them. If an installer later updates its copy, the newer files win on the next sync.
