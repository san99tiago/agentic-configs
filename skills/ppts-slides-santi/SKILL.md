---
name: ppts-slides-santi
description: >-
  Creates presentation-grade, single-file HTML slide decks in one dark neon keynote style: a 1600x900
  stage that scales to any screen, cinematic slide transitions, staggered entrance animations, SVG
  diagrams that draw themselves, live counters, timeline-driven micro animations (agent loops, chats,
  pipelines), syntax-highlighted code windows, typed terminals, tables, speaker notes, an index overlay,
  keyboard and touch navigation, and PDF export. Ships a tested template engine, a component library and
  QA plus render scripts (per-slide screenshots, contact sheet, PDF). Use when the user asks for slides,
  a deck, a presentation, a talk, a masterclass, workshop or keynote slides, a "PPT" or "PPTs" as HTML,
  or wants to turn notes, a repository, a document or a video script into slides, even if they never say
  HTML. Do not use when the user explicitly needs an editable .pptx file.
license: Apache-2.0
metadata:
  author: san99tiago
  version: "1.0.0"
---

# ppts-slides-santi

Build decks that feel like a polished tech keynote: black canvas, neon accents with meaning, one idea per slide, everything in motion but nothing distracting, real code and real diagrams instead of bullet walls. The style and the engine come from production masterclass decks of about 50 slides each; `assets/deck-template.html` is a generic, tested 13 slide version of that engine (QA clean, screenshots and PDF verified).

```mermaid
flowchart LR
    A[Brief<br/>audience, length, language] --> B[Outline<br/>titles + visuals]
    B --> C[Copy template<br/>DECK config]
    C --> D[Slides<br/>components + motion]
    D --> E[embed_assets.py<br/>images inline]
    E --> F[deck_qa.py<br/>0 errors]
    F --> G[render_deck.sh shots<br/>LOOK at every slide]
    G -- fix --> D
    G --> H[render_deck.sh pdf<br/>optional]
```

## House rules

### Format
- **One self-contained HTML file**: inline CSS and JS, images as base64 data URIs, Google Fonts as the only external resource (system fonts take over offline). It opens from a USB stick, an email or a static host.
- **1600x900 stage** scaled to the viewport by the engine: design every slide in those pixels, never for a specific screen.
- File name: `YYYY-MM-DD-<topic>-<presenter-or-event>.html` (kebab case), next to the material it presents.
- Use the template engine as is; change the look through the tokens in `:root` and the `DECK` config, not by rewriting the engine.

### Narrative
- Arc: **cover → context or hook → (numbers) → agenda → sections (section slide + 3 to 8 content slides each) → demo map or next steps → thank you**. Patterns per deck type are in `references/slide-patterns.md`.
- **One idea per slide.** The title is the takeaway as a sentence, with 1 to 3 key words highlighted (`.hl`, `.hl2`, `.hl3` or a `c-*` color). A mono **kicker** sits above every title.
- Lead paragraph at most 2 lines. At most 6 cards, steps or bullets. About 110 visible prose words per slide is the ceiling (`deck_qa.py` warns): move detail into speaker notes (`<aside class="notes">`).
- **Numbers are real and sourced** (`.foot-src` line), or explicitly labeled as sample data. Never invent metrics, customers or quotes.
- Code on slides is short (up to about 14 lines), runnable and matches the demos; mark live demos with `.demos` / `.demo` badges.
- Language: the audience's language. Keep product names and code identifiers in their original form.

### Visual
- Black canvas, glowing accents. **Color = meaning**: assign one accent per concept (for example model green, tools sky, memory orange, guardrails magenta) and keep it for the whole deck: kicker, icons, card top bars, SVG strokes.
- Type scale: `h1` 78 px (cover, sections), `h2` 46 px (content titles), `h3` 21 to 24 px, lead 22 px, body 15 to 19 px, mono labels 12 to 15 px. Nothing below 12 px.
- Safe zones: padding 64 / 80 / 70 px; the bottom 70 px belong to the footer, the bottom band above it to `.callout`, the top right corner to `.demos`.
- Icons come from the inline SVG sprite (`<svg><use href="#i-brain"/></svg>`); add new `<symbol>`s in the same 24x24 line style. No logos you are not allowed to use; no photos of real people unless the user provides them.
- Images (optional) are compressed first (max 1600 px wide, JPEG quality 75 to 82) and framed (`.imgframe`, masks, Ken Burns) so they blend into the dark canvas.

### Motion
- Every visible block has an entrance (`data-a="up|down|left|right|zoom|pop|blur|flip"`); the engine staggers them. Aim for 3 to 10 animated elements per slide.
- Diagrams are inline SVG: `.draw` paths draw themselves, `.flow` strokes march, `<animateMotion>` dots travel along paths.
- Explain processes with the **timeline engine** (`data-t`, `data-kf`, `data-cycle`): 10 to 14 second loops where nodes light up, a token travels and steps highlight in sync.
- Ambient motion (floating pills, drifting glows, rotating rings) stays slow; `prefers-reduced-motion` is respected by the engine.

## Workflow

1. **Brief** (ask only what changes the deck): audience and level, language, duration (about 1 to 1.5 minutes per content slide), presenter name and role, event, branding (logo, legal footer), demos to show.
2. **Outline in Markdown**: slide title, one-line purpose, visual idea, demo. For decks over 15 slides, share the outline before building.
3. **Copy** `assets/deck-template.html` to the target path with the final name. Set `<title>`, the meta tags and `DECK` (`title`, `author`, `footer`, `logo`, `locale`, `ui` labels). Delete the sample slides you do not reuse.
4. **Build the slides** from the template's sample slides and `references/components.md`. Keep the sprite, the engine and the chrome untouched.
5. **Images**: compress, reference them relatively, then `python3 scripts/embed_assets.py <deck>.html` to inline them.
6. **QA**: `python3 scripts/deck_qa.py <deck>.html` must report 0 errors (no external resources, no em dashes in visible text, engine present). Review the warnings (word count, missing titles, animations).
7. **Look at every slide**: `scripts/render_deck.sh shots <deck>.html` writes `shots/slide-NN.png` and `shots/contact-sheet.png` (timeline captured at second 9, `SHOT_T=` to change). Read the contact sheet, then any suspicious slide at full size: overflow, overlaps, cropped text, empty regions, low contrast, unreadable code. Fix and repeat.
8. **PDF** (when asked, or for sharing): `scripts/render_deck.sh pdf <deck>.html` (one 1600x900 page per slide, every timeline frozen at second 9, gradient text printed as solid color).
9. **Deliver**: path, slide count, presenting keys, what the notes cover, anything left as a placeholder.

## Presenting

| Key | Action |
|---|---|
| Right, Space, Enter, PageDown / Left, Backspace, PageUp | next / previous (also swipe, or click the right or left part of the stage) |
| Home / End | first / last slide |
| I or O | index overlay with every slide title (Esc closes) |
| N | speaker notes panel for the current slide |
| F | fullscreen |
| `deck.html#7` | deep link to slide 7 |

## Engine cheatsheet

| Need | Markup |
|---|---|
| Slide | `<section class="slide" data-title="Index title">` (+ `nofoot`, + `section` for section slides) |
| Entrance | `data-a="up"` (stagger automatic; override with `style="--d:.8s"`) |
| Live counter | `<span data-count="94">94</span>`, decimals kept (`data-count="1.8"`) |
| Self-drawing SVG | `<path class="draw" .../>`; marching dashes `class="flow"` (`flow slow`) |
| Timeline | `data-t="1.3-2.6,6-7"` toggles `.on`; `data-kf="0:left=10px;2:left=200px"` sets styles; `<section data-cycle="12">` loops |
| Speaker notes | `<aside class="notes"><p>...</p></aside>` inside the slide |
| Custom JS per slide | `<section data-init="name">` + `DECK.init.name = slide => {...}` (built in: `net`, `wave` canvas effects) |
| Static capture | `deck.html?static&t=9#7` (no transitions, timeline at second 9) |

Full reference: `references/engine.md`. Tokens and type scale: `references/design-system.md`.

## Files

- `assets/deck-template.html`: the engine plus 13 sample slides (cover, context curve, metrics with counters and bars, agenda, section, concept cards, animated agent loop, code + terminal + steps, comparison table, chat timeline, section, checklist, thank you)
- `references/design-system.md`: tokens, colors by meaning, type scale, spacing, backgrounds, icon sprite
- `references/components.md`: copy-paste snippets for every component
- `references/engine.md`: config, data attributes, timeline syntax, URL parameters, print, custom hooks
- `references/slide-patterns.md`: deck arcs (talk, masterclass, workshop, executive pitch) and slide archetypes
- `scripts/deck_qa.py`: static QA (engine, external resources, style, density, titles, sizes)
- `scripts/render_deck.sh`: headless Chrome screenshots, contact sheet and PDF
- `scripts/embed_assets.py`: inline local images as data URIs
