# Engine reference

The engine is the `<style>` and `<script>` of `assets/deck-template.html`. Decks only edit `:root` tokens, the `DECK` object and the slides.

## DECK config

```js
const DECK = {
  title: "AI Agents: From Prototype to Production",  // footer + index overlay header
  author: "Your Name",                               // footer ("title · author")
  footer: "",            // legal or event line on content slides (empty hides it)
  logo: "",              // small logo as a data URI, shown at the left of the footer
  locale: "en-US",       // number format of [data-count] ("es-CO", "de-DE", ...)
  ui: { index: "Index", notes: "Speaker notes" },   // overlay labels (translate them)
  init: {}               // per-slide hooks, see below
};
```

## Slides

- `<section class="slide" data-title="...">`: one slide. `data-title` feeds the index overlay (I).
- `nofoot`: no footer (cover, sections, thank you). `section`: section layout (`.sec`, `.sec-num`).
- `.bg ...` and `canvas.fx` children are full-bleed layers behind the content.
- `<aside class="notes">`: speaker notes (hidden on the slide, shown with N).

## Entrance animations

`data-a` = `up`, `down`, `left`, `right`, `zoom`, `pop`, `blur`, `flip`. Elements animate when their slide becomes active; the engine sets `--d` (0.12 s + 0.09 s per element) unless the element already has a `--d`. Leaving a slide resets them quickly so they replay on return.

## Live counters

`<span data-count="1.8">1.8</span>` counts from 0 with an ease-out over 1.4 s every time the slide opens. Decimals come from the attribute; the format follows `DECK.locale`. Keep the final value as the element text so the slide reads correctly without JavaScript.

## Timeline engine

| Attribute | Meaning |
|---|---|
| `data-t="a-b,c-d"` | add `.on` at second `a`, remove it at `b` (several windows allowed; no `-b` keeps it on) |
| `data-kf="0:left=110px\|top=75px;1.3:left=415px"` | at each second set the listed CSS properties (custom properties too, for example `--tc`) |
| `<section data-cycle="13">` | restart the whole timeline every 13 s |
| `<section data-t0="1">` | delay the timeline start (default 0.6 s) |

Elements styled by `.on`: `.tl` (fade in), `.node`, `.lx-step`, and any custom class you add (`.mine.on{...}`). Timers stop when you leave the slide.

## URL parameters

| Parameter | Effect |
|---|---|
| `#7` | open slide 7 (the hash follows navigation, so links and reloads keep the position) |
| `?static` | no transitions or animation movement, HUD hidden: deterministic screenshots |
| `?t=9` | apply each opened slide's timeline up to second 9 at once (with `static`) |
| `?all` | with `static&t=`, every slide gets its timeline state and counters (used for PDF) |

`scripts/render_deck.sh` uses `?static&t=${SHOT_T:-9}#N` for screenshots and `?static&all&t=9` for the PDF.

## Print and PDF

`@page` is 1600x900 and `@media print` stacks every slide as one page with entrances, drawings, bars and terminals in their final state, timelines frozen, chrome hidden and gradient text printed as solid colors (Chrome's PDF backend draws a hairline at `background-clip:text` edges). Export with `scripts/render_deck.sh pdf deck.html`, or from the browser print dialog (enable background graphics).

## Custom per-slide JavaScript

```html
<section class="slide" data-title="Live chart" data-init="chart"> ... <canvas class="fx" width="1600" height="900"></canvas></section>
<script>
  DECK.init.chart = slide => { const c = slide.querySelector("canvas.fx").getContext("2d"); /* draw */ };
</script>
```

Hooks run once, the first time their slide opens. Define them in the `DECK` object (or right after it, before the engine runs). Built in: `net` (particle network) and `wave` (particle wave); both stop animating in `?static` mode.

## Code highlighting

`<pre class="py">` is tokenized at load (keywords, builtins, strings, comments, numbers, decorators, calls, types). For other languages, add spans by hand with the `.tk-*` classes listed in `references/components.md`.

## Keyboard and pointer

Arrows, Space, Enter, PageUp/PageDown, Backspace, Home, End, I/O (index), N (notes), F (fullscreen), Esc (close overlays); swipe on touch screens; click the right 65 percent of the stage for next and the left 35 percent for previous (links, buttons, code and terminals are excluded). Cards get a subtle spotlight that follows the mouse.
