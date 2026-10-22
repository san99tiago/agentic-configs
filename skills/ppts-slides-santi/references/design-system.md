# Design system

All values live in `:root` of `assets/deck-template.html`. Change them there to re-brand a deck; never hardcode new colors in many places.

## Color tokens

| Token | Value | Use |
|---|---|---|
| `--bg` | `#000` | stage background |
| `--bg-navy`, `--bg-deep`, `--bg-deep2` | `#161D26`, `#0A0A12`, `#0D0D14` | section backgrounds, callouts |
| `--card`, `--card2`, `--pill` | `#12121A`, `#1A1A26`, `#1B1B26` | surfaces |
| `--border`, `--border2` | `#34344A`, `#262636` | 1 px borders |
| `--text`, `--body`, `--muted`, `--slate`, `--faint` | `#FFF`, `#C8C8D4`, `#A6A6B8`, `#94A3B8`, `#6C6C80` | text hierarchy |
| `--purple`, `--lavender`, `--violet`, `--indigo` | `#8E48FF`, `#B789F0`, `#AD5CFF`, `#6876FF` | brand core, agents, structure |
| `--neon`, `--green`, `--mint`, `--teal` | `#00FF77`, `#38EF7D`, `#9FFCEA`, `#00D1B2` | success, models, "go" |
| `--cyan`, `--sky` | `#0B9ADD`, `#41B3FF` | tools, integrations, data flow |
| `--magenta`, `--pink` | `#F242BB`, `#FF5C85` | guardrails, emphasis |
| `--orange`, `--coral`, `--yellow`, `--red` | `#FF9900`, `#FF693C`, `#FBD332`, `#FF4D6A` | results, warnings, risk |

Gradients: `--grad-core` (indigo to violet: hero blocks), `--grad-neon` (neon to cyan: `.hl`, agenda bars), `--grad-warm` (indigo to coral). Gradient text classes: `.hl` (neon), `.hl2` (indigo, lavender, magenta), `.hl3` (orange, coral). In print they fall back to solid colors.

**Color = meaning.** Pick the mapping once per deck and write it down in the outline, for example: model `--neon`, agent `--lavender`, tools `--sky`, memory `--orange`, guardrails `--magenta`, results `--orange`. Use it in kickers (`.kicker.g/.c/.o/.m`), card bars (`style="--c:#41B3FF"`), icons and SVG strokes.

## Typography

| Element | Size / weight | Notes |
|---|---|---|
| `h1` | 78 px / 800, tracking -0.02em | cover and section slides (sections use weight 300 + `<b>` 800) |
| `h2` | 46 px / 800 | content slide title, max width 1300 px, 1 to 2 lines |
| `h3` | 21 to 24 px / 700 | card titles |
| `.lead` | 22 px / 400, `--muted` | 1 to 2 lines under the title; `<b>` turns white |
| body | 15 to 19 px | cards 16 px, callouts 19 px, tables 17 px |
| `.kicker` | 15 px mono / 700, uppercase, tracking 0.14em | category above the title, with a glowing bar |
| labels | 12 to 14 px mono | tags, pills, footers; nothing below 12 px |

Fonts: `--sans` Inter, `--mono` JetBrains Mono (Google Fonts), with system fallbacks. To use a brand font, prepend it to the token (`--sans:"Brand Sans",Inter,...`) and embed it or rely on local installs.

## Spacing and layout

- Slide padding: 64 px top, 80 px sides, 70 px bottom. Footer at 22 px from the bottom; `.callout` sits at 78 px from the bottom.
- Grids: `.grid2` (26 px gap), `.grid3` (22), `.grid4` (20), `.grid6` (14); `.row` (24), `.col` (18). Margins `.mt1` 12, `.mt2` 24, `.mt3` 36, `.mt4` 52.
- Radius: cards 14 px, code windows 16 px, pills 999 px, nodes 16 px.
- Absolute layouts (diagrams) use `.abs` with pixel coordinates on the 1600x900 stage.

## Backgrounds

| Class | Look | Use |
|---|---|---|
| `.bg-glow` | drifting purple glow top right + green glow bottom left | default for content slides |
| `.bg-grid` | faint 64 px grid with a radial mask | cover, thank you |
| `.bg-cover` | purple to black diagonal | cover (mirrored with `transform:scaleX(-1)` on the last slide) |
| `.bg-aurora` | animated blue, green, purple band behind a dark veil | section slides |
| `canvas.fx` + `data-init="net"` / `"wave"` | particle network / particle wave | cover / thank you |

## Icons

Inline sprite at the top of the stage, 24x24, stroke based (`stroke:#fff;fill:none;stroke-width:1.8`). Available ids: `i-robot`, `i-brain`, `i-db`, `i-tool`, `i-mem`, `i-plan`, `i-shield`, `i-eye`, `i-loop`, `i-cloud`, `i-user`, `i-bolt`, `i-chat`, `i-code`, `i-lock`, `i-layers`, `i-graph`, `i-target`, `i-book`, `i-chart`, `i-box`, `i-check`, `i-rocket`. Use them inside `.ico`, `.node`, `.sec-ico` or plain inline `<svg>`. Add new symbols in the same style (simple paths, round caps and joins).
