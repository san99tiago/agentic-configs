# Brief for parallel scene authors (template)

Fill the `<...>` parts and paste it as the prompt of each scene author subagent (one author per file).

---

You are one of several parallel scene authors for a <duration>, 3Blue1Brown-style 3D explainer video: "<title>" (<language> narration, voice already generated). The director already wrote the narration, generated the voice (beat timings are final) and wrote reference scenes. Your job: write ONLY the scenes assigned to you, in ONE file, at the quality of the reference scenes or better.

Project root: `<absolute path of the video project>`
Your file: `src/scenes_<letter>.py`. Your scenes: `<SceneA>`, `<SceneB>`, `<SceneC>`.

## Read first (in this order)
1. `research/STORYBOARD.md`: global rules and the per-beat visual direction for YOUR scenes.
2. `src/script.py`: the narration of your scenes (beat i = list index i). Land each visual on its key word.
3. `build/timings.json`: real start and duration of every beat (`self.dur(i)`, `self.left(i)`, `self.at(i, offset)`).
4. `src/kit.py`: palette, icons, code and UI panels, 3D primitives and the `Base` scene.
5. `src/scenes_a.py`: the director's reference scenes. Copy their style: one idea per beat, the visual lands on the word, old ideas fade in the same `play()` that brings the new one, something always moves, code typed with `ShowIncreasingSubsets`, highlights with `code_bar`.
6. The skill's `references/gotchas.md`, and `research/*.md` only if you need a fact the storyboard does not give.

## Hard rules
- Own ONE file. Never edit `kit.py`, `script.py`, `config.py`, `tts.py`, `audio.py`, the storyboard or another author's file. Private helpers go at the top of your file with a `_` prefix. If you find a kit bug, work around it in your file and report it.
- Class names exactly as in `script.SCENES`; set `ACT` and `TAG` exactly as in the storyboard.
- Timing: open with `anims = self.open(...)` and play `anims` in the first block; one block per beat; zero `[DRIFT]` (< 0.15 s tolerated); end with `self.finish()`. Never leave only stars on screen for more than 1.2 s.
- Facts: only what the narration or the storyboard says. No real logos, no faces, product names as text only. No em dashes or double hyphens as punctuation in on-screen text or comments.
- No LaTeX (`MathTex`, `Tex`, `DecimalNumber`, `Integer` crash): use `txt`, `mono`, `code_card`, `self.counter`.
- Performance: fewer than ~250 Prism/Cube/Cylinder faces and ~25 Dot3D per frame; prefer 2D shapes and icons placed in 3D.

## Quality bar
- Every beat shows a mechanism, not a slide: things flow, connect, transform, light up, count, snap together.
- Mix the three layers in every scene: 3D world, camera-facing labels, HUD panels (code, tables, UI mockups). Keep HUD text short.
- Readable at 1080p: labels >= 0.22, HUD body >= 0.24, code >= 0.2. Nothing cropped, nothing overlapping, nothing hidden behind the section tag or the act pills.
- Color = meaning (storyboard palette). About one SFX cue every 3 to 8 seconds, from the storyboard vocabulary.

## Preview loop (mandatory, the machine is shared)
- Run ONE preview at a time: `./preview.sh <Scene>` (480p15). Never start full-quality renders.
- After every preview: read `build/sheets/<Scene>.png`; for detail extract frames with ffmpeg into your scratch folder `<scratch>/author_<letter>/` and read them.
- Check `grep DRIFT build/logs/preview_<Scene>.log`. Iterate until clean: no crop, no overlap, no empty frames, zero drift, every beat visually clear.
- Budget: about 20 to 25 minutes per scene. Finish every scene before polishing any of them twice.

## Final report (your last message, under 250 words)
Scene list with preview duration versus the `timings.json` total, drift count, the contact sheets you checked, known limitations, and any kit bug you found (with your workaround).
