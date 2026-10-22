# <Video title>: storyboard and build rules

Copy this file to `research/STORYBOARD.md`, fill the `<...>` parts and keep the global rules. Narration lives in `src/script.py` (one list of beats per scene); real beat start and duration per scene are in `build/timings.json`. Every scene is a `Base` subclass (see `src/kit.py`). Reference implementation of the style: `src/scenes_a.py` (`<S01Scene>`, `<S0XScene>`). Facts and sources: `research/RESEARCH.md` and `research/R*.md` (as of <YYYY-MM-DD>).

## Global rules (all scene authors)

### Files and ownership
- Each author writes ONLY its own file `src/scenes_<letter>.py` (start with `from kit import *`).
- Never edit `kit.py`, `script.py`, `config.py`, `tts.py`, `audio.py` or another author's file. Private helpers go at the top of your file with a `_` prefix. If you find a real kit bug, work around it in your file and report it.
- Scene class names match the keys in `script.SCENES` exactly. Set `ACT` and `TAG` as written below.

### Timing contract
- Open every scene with `anims = self.open(...)` and play those anims in the first block (`self.at(0)`), so the first frame (t = 0.2 s) already moves.
- One block per beat: `self.at(i)` then animations whose total run time fits inside the beat (`self.dur(i)`, `self.left(i)`, `self.at(i, offset)` to land a visual on a key word).
- `[DRIFT]` lines in the preview log mean a block overran: shorten run times. Target: zero drift (< 0.15 s tolerated).
- End with `self.finish()`. Never leave only stars on screen for more than ~1.2 s (blackdetect fails at 1.5 s): fade the old idea while the new one appears, in the same `self.play`.

### Camera and layout
- Default `self.open(phi=62..70, theta=-90, zoom=0.85..1.05, rate=0.01..0.03)`.
- `self.move_camera(...)` for big moves, with the next idea's fades in `added_anims=[...]`.
- Safe zones (landscape, 14.2 x 8 units): the top band (y > 2.9) belongs to the section tag (top-left) and the act pills (top-right). Keep 3D content below z ~ 2.3 at phi 66 / zoom 1 and within x in [-6.2, 6.2]. The bottom band (y < -3.0) is for `self.caption(...)`.
- Text: `self.label(...)` for camera-facing 3D labels, `self.hud(...)` for panels, legends, code and tables. Minimum sizes at 1080p: labels >= 0.22, HUD body >= 0.24, code >= 0.2.
- If labels collide, move information into a HUD panel instead of nudging labels.
- `stand(mob)` makes a 2D card, icon or window stand up in the XZ plane (true 3D depth) for architecture shots.
- Captions: `self.play(*self.caption("key idea", color, sub="detail"))` for the ONE key idea of a beat (not the narration).

### Color = meaning
<List each concept and its kit color, for example: the product TEAL, data stores BLUE, agents PURPLE, users PINK, healthy GREEN, risk RED, decisions GOLD.>

### Performance budget (Cairo renders 3D on the CPU)
- Per frame fewer than ~250 Prism/Cube/Cylinder faces and ~25 Dot3D; prefer 2D shapes and icons placed in 3D.
- FadeOut groups you no longer need. Avoid `always_redraw` with heavy objects.
- No `MathTex`, `Tex`, `DecimalNumber`, `Integer`: use `txt()`, `mono()`, `code_card()` and `self.counter()`.

### Gotchas
Read `references/gotchas.md` of the skill (crossfade text swaps, never remove polyhedron graphs, rotate 3D objects but not their labels, `self.counter` re-registers glyphs, register HUD objects before FadeIn, `MoveAlongPath(arc_path(...))` for 3D hops, `clear_updaters()` before fading glows, `window_content(win)` after moving windows).

### SFX vocabulary (`self.sfx(kind, delay=0, gain=1)`, one cue every 3 to 8 s)
whoosh, riser, shimmer, chime, pop, tick, boom, scribble, rewind, alarm, lock, type, success, glitch, sweep, click, error, sync.

### Preview loop (mandatory)
1. `./preview.sh <Scene>` (480p15; run ONE scene at a time when the machine is shared).
2. Read `build/sheets/<Scene>.png` and extract frames for detail (`ffmpeg -v error -ss <t> -i build/media_q/videos/<file>/480p15/<Scene>.mp4 -frames:v 1 <scratch>/x.png`). Fix cropped text, overlaps, unreadable labels, objects behind the camera, empty frames.
3. Iterate until clean and zero drift.

### Facts
Only what the narration or this storyboard says (exact strings for code, keys, package names, numbers). No real logos, no faces: product names as text only.

---

## Scene list and owners

| Act (ACT, tag color) | Scenes (owner) |
|---|---|
| 0 <NAME> (0, GOLD) | <S01ColdOpen (a)> · <S02... (b)> |
| 1 <NAME> (1, TEAL) | ... |

Recurring visual language (keep it consistent across files):
- <the main metaphor, for example a floor grid "city" of bar3d buildings for a catalog>
- <how code, terminals and app mockups appear>
- <example names reused across the whole video: my-service, my-api, my-team, acme>

---

## <S01ColdOpen> (ACT 0, TAG ("<KICKER>", "<Title>", GOLD), owner a)

| Beat | Key words | Visual | Camera | SFX |
|---|---|---|---|---|
| b0 | "<words>" | <what appears and how it moves> | <move> | <cue> |
| b1 | ... | ... | ... | ... |
