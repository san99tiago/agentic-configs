# Porting agents between tools (manual, on request)

Agents are never converted automatically: formats, tool names and capabilities differ. When the user asks to port one, convert it with these rules, show the result, back up any file you overwrite, and keep the system prompt verbatim.

## Field mapping

| Concept | Kiro (`.json` or `.md` frontmatter) | Claude Code (`~/.claude/agents/<name>.md`) | OpenCode (`~/.config/opencode/agents/<name>.md`) |
|---|---|---|---|
| Name | `name` | `name` | file name |
| When to use | `description` | `description` | `description` |
| System prompt | `prompt` (JSON) or Markdown body | Markdown body | Markdown body |
| Model | `model` (for example `claude-opus-5.5`) | `model`: `opus`, `sonnet`, `haiku`, `fable`, a full model ID, or `inherit` | `model`: `provider/model-id` |
| Tools | `tools`, `allowedTools` (`fs_read`, `fs_write`, `execute_bash`, `@server/tool`, `*`) | `tools`: `Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, `WebFetch`, `WebSearch`, `Agent`, `mcp__<server>` | `permission`: `read`, `edit`, `shell`, `webfetch`, `websearch`, `task`, `skill` = `allow` / `ask` / `deny` |
| Context files | `resources: ["file://..."]` | reference the files in the prompt (or `@path` in `CLAUDE.md`) | reference the files in the prompt |
| Skills | `resources: ["skill://~/.kiro/skills/*/SKILL.md"]` | available automatically; `skills:` preloads up to 32 | available automatically (`permission.skill`) |
| MCP servers | `mcpServers` (inline), `includeMcpJson` | `mcpServers` (names of configured servers or inline definitions) | `mcp` in `opencode.json` (not per agent file) |
| Hooks | `hooks` | `hooks` (different event names) | none per agent |
| Greeting | `welcomeMessage` | none (keep it as an HTML comment at the top of the body) | none |

## Tool mapping (Kiro to Claude Code)

| Kiro | Claude Code |
|---|---|
| `fs_read`, `knowledge` | `Read`, `Glob`, `Grep` |
| `fs_write` | `Write`, `Edit` |
| `execute_bash`, `use_aws` | `Bash` |
| `web_search` / `web_fetch` | `WebSearch` / `WebFetch` |
| `subagent` | `Agent` |
| `@<server>` | `mcp__<server>` (dots become underscores, for example `awslabs.cdk-mcp-server` -> `mcp__awslabs_cdk-mcp-server`) |
| `*` with no `allowedTools` | omit `tools` (inherit everything) |

## Model mapping

| Kiro | Claude Code | OpenCode |
|---|---|---|
| `claude-opus-*` | `opus` | `anthropic/<model-id>` or the provider the user configured |
| `claude-sonnet-*` | `sonnet` | same rule |
| `claude-haiku-*` | `haiku` | same rule |
| missing or unknown | omit (`inherit`) | omit |

## Procedure

1. Read the source agent completely (frontmatter or JSON plus prompt).
2. Build the target file with the mapping above. Keep `name`, `description` and the prompt verbatim; translate only structure.
3. MCP servers: make sure every server the agent needs exists in the target tool's MCP configuration (see `references/tool-locations.md`); never copy tokens or secrets into chat output.
4. Show the converted file to the user, then write it (backing up an existing file first).
5. Verify the target tool lists the agent (Claude Code: `/agents`; Kiro CLI: `kiro-cli agent list` and `kiro-cli agent validate --path <file>`; OpenCode: the agent picker).
