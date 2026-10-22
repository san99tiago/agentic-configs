# Components (copy-paste snippets)

Every snippet goes inside a `<section class="slide">`. Larger compositions are live in `assets/deck-template.html` (slide numbers in brackets).

## Title block

```html
<div class="bg bg-glow"></div>
<div class="kicker c">Hands on</div>
<h2 data-a="up">Hello agent: <span class="c-c">a tool</span> and <span class="hl">a loop</span></h2>
<p class="lead" data-a="up">One or two lines that frame the slide, with <b>key words</b> in white.</p>
```

Kicker colors: default lavender, `.g` green, `.c` sky, `.o` orange, `.m` magenta.

## Cards [6, 2]

```html
<div class="grid3 mt3">
  <div class="card" style="--c:#41B3FF" data-a="up">
    <span class="tag">Step 1</span><h3>Title</h3><p>One sentence.</p>
  </div>
  <div class="card glow" style="--c:#00FF77" data-a="up"><span class="tag">Best</span><h3>Highlighted</h3><p>Glowing border.</p></div>
</div>
```

Card with icon: `<div class="row" style="align-items:center"><div class="ico" style="--c:#AD5CFF"><svg><use href="#i-robot"/></svg></div><div><h3>Title</h3><p>Text</p></div></div>`. Lists inside cards: `<ul><li>...</li></ul>` (colored square bullets).

## Pills, badges, demo tags

```html
<span class="pill" style="--c:#38EF7D"><span class="dot"></span>Python 3.13</span>
<span class="badge" style="--c:#0B9ADD">1</span>
<div class="demos"><span class="demo">demos/04_agent_loop.py</span></div>   <!-- top right corner -->
```

## Callout and source line

```html
<div class="callout g"><b>Rule of thumb:</b> one sentence the audience should remember.</div>
<div class="foot-src">Source: publisher, report name (month year).</div>
```

## Live numbers and bars [3, 4]

```html
<div style="font-size:52px;font-weight:900" class="c-m"><span data-count="94">94</span>%</div>
<div class="bar-h"><span style="--w:78%;--c:#41B3FF;--c2:#6876FF;--d:.6s"></span></div>
```

Keep big numbers short (4 to 5 characters) so they fit a third of a column.

## Agenda [4]

```html
<div class="row" style="align-items:center" data-a="left">
  <span style="font-size:34px;font-weight:900;color:var(--orange);width:70px">01</span>
  <div class="agenda-bar">Foundations <span>what an agent is</span></div>
</div>
```

## Section slide [5, 11]

```html
<section class="slide nofoot section" data-title="02 · Production">
  <div class="bg bg-aurora"></div>
  <div class="sec-num">02</div>
  <div class="sec">
    <div class="sec-ico" data-a="pop"><svg viewBox="0 0 24 24"><use href="#i-rocket"/></svg></div>
    <div><div class="kicker g" data-a="left">Section 02</div>
      <h1 data-a="left" style="font-weight:300">From demo to<br><b style="font-weight:800">production</b></h1></div>
  </div>
</section>
```

## Code window and terminal [8]

```html
<div class="code" data-a="left"><div class="win"><div class="bar"><i></i><i></i><i></i><span>agent.py</span></div>
<pre class="py">from agents import Agent
agent = Agent(tools=[search])
print(agent("Plan my trip"))</pre></div></div>

<div class="term type" data-a="right" style="--td:1.2s"><span class="p">$</span> python agent.py
<span class="g">› tool call  search("flights")</span>
<span class="y">Done in 3 steps.</span>
<span class="p">$</span> <span class="cur"></span></div>
```

- `pre.py` is highlighted automatically (Python). For other languages wrap tokens by hand: `.tk-k` keyword, `.tk-s` string, `.tk-c` comment, `.tk-n` number, `.tk-f` function, `.tk-t` type, `.tk-b` builtin, `.tk-d` decorator.
- `.code.sm` shrinks the font for 12 to 14 lines. The `.code` border is an animated conic gradient.
- `.term.type` reveals line by line after `--td` seconds; classes `.p` prompt, `.g` dim, `.y` yellow, `.c` sky, `.r` red, `.cur` blinking cursor.

## Steps with a glow sequence [8, 12]

```html
<div class="step-n" style="--c:#41B3FF;--i:0" data-a="right"><span class="badge" style="--c:#0B9ADD">1</span>
  <div><b>Decorate a function</b><span>the docstring becomes the tool description</span></div></div>
```

`--i` is the order in the glow sequence (each step glows 1.5 s after the previous one, in a loop).

## Comparison table [9]

```html
<table class="t mt3" data-a="up">
  <tr><th>Pattern</th><th>Flow decided by</th><th>Best for</th></tr>
  <tr><td>Workflow</td><td>your code</td><td>known steps</td></tr>
</table>
```

## SVG diagram that draws itself [2]

```html
<svg viewBox="0 0 1440 470" style="position:absolute;left:80px;top:215px;width:1440px;height:470px">
  <path class="draw" d="M40 330 C 300 330, 420 300, 600 250 S 980 120, 1400 40" stroke="url(#gNeon)" stroke-width="5" fill="none" filter="url(#glow)"/>
  <path class="flow slow" d="M40 380 H1400" stroke="#41B3FF" stroke-width="2" fill="none"/>
  <circle r="9" fill="#00FF77" filter="url(#glow)"><animateMotion dur="6s" repeatCount="indefinite" path="M40 330 C 300 330, 420 300, 600 250 S 980 120, 1400 40"/></circle>
</svg>
```

Gradients `#gCore`, `#gNeon` and the `#glow` filter are defined in the sprite `<defs>`.

## Animated process (timeline) [7]

```html
<section class="slide" data-title="The agent loop" data-cycle="13">
  <div class="node" style="left:30px;top:40px;width:160px;height:70px;--c:#FFFFFF" data-t="0-1.3"><svg><use href="#i-chat"/></svg>Prompt</div>
  <div class="node" style="left:630px;top:40px;width:170px;height:70px;--c:#00FF77" data-t="2.6-3.9,7.8-9.1"><svg><use href="#i-brain"/></svg>Model</div>
  <div class="tok" data-kf="0:left=190px|top=75px|--tc=#FFFFFF;2.6:left=632px|top=75px|--tc=#00FF77"></div>
  <div class="lx-step" style="--c:#00FF77" data-t="2.6-5.2"><i>3</i><div><b>Model call</b><span>toolUse: search()</span></div></div>
</section>
```

Put the token on node edges, not centers, so it never hides a label.

## Chat [10]

```html
<div class="chat">
  <div class="msg h tl" data-t="0.3"><small>user</small>I prefer answers in euros.</div>
  <div class="msg a tl" data-t="1.8"><small>agent</small>Noted.</div>
  <div class="msg t tl" data-t="3.3">memory.save(user_pref="currency=EUR")</div>
</div>
```

`.h` human (left), `.a` agent (right, purple), `.t` tool call (mono, dashed green).

## Hot spots and floating labels

```html
<div class="hot" style="left:620px;top:435px;--c:#00FF77" data-a="pop"></div>
<span class="pill abs" style="left:90px;top:230px;--c:#00FF77;animation:floaty 5s ease-in-out infinite"><span class="dot"></span>Model</span>
```

## Images

```html
<div style="position:relative;height:330px;border-radius:20px;overflow:hidden;border:1px solid #2b2b40" data-a="up">
  <img src="images/photo.jpg" alt="What the image shows" style="width:100%;height:100%;object-fit:cover">
</div>
```

Then run `scripts/embed_assets.py` so the file stays self-contained. Fade images into the canvas with `mask-image:linear-gradient(90deg,transparent 0,#000 45%)` when they sit behind text.
