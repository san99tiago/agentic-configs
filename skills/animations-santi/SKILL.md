---
name: animations-santi
description: >-
  Researches a topic and turns it into a 3Blue1Brown-style 3D animated explainer video (MP4) with
  narration, procedural music, synthesized sound effects, subtitles, YouTube chapters and automated QA.
  Uses Manim CE for the 3D world, Kokoro-82M voices (local, multilingual; Amazon Polly optional),
  NumPy/SciPy for music per act and 18 SFX, ffmpeg for mixing at -16 LUFS and Whisper for validation.
  Ships a tested project template with a kit of neutral icons, syntax-colored code cards, terminals,
  app mockups, captions and a beat-synced scene base. Use whenever the user asks for an animated video,
  an explainer, a 3D animation, a "video like 3Blue1Brown", a YouTube video, a Short, Reel or TikTok,
  a square social video, or wants to turn research, a repository, docs, a list of tools or a concept into
  a narrated video with music, even if they never say "Manim". Do not use for editing existing footage
  or for React based (Remotion) videos.
license: Apache-2.0
metadata:
  author: san99tiago
  version: "1.0.0"
---

# animations-santi

Turn a topic into a **narrated 3D animated video** that looks and feels like a 3Blue1Brown explainer: dark space, a camera that always drifts, objects that build up step by step, code that types itself, numbers that count live, music that changes per act, and a voice in lockstep with every visual. Everything is generated from code, so the result is reproducible and every fact is traceable to the research.

The pipeline is proven on short (4 to 5 minute) and long (30 minute, 30 scenes, parallel scene authors) technical videos. The template in `template/` renders a 32 second demo end to end (TTS, render, music, mux, SRT, chapters, validation all PASS).

## Pipeline at a glance

```mermaid
flowchart LR
    A[1 Research<br/>RESEARCH.md] --> B[2 Storyline<br/>scenes + beats]
    B --> C[3 Script<br/>src/script.py]
    C --> D[4 Voice<br/>Kokoro, timings.json]
    D --> E[5 Scenes<br/>Manim 3D, self.at]
    E --> F[6 Render<br/>job pool]
    F --> G[7 Audio<br/>music per act + SFX + voice]
    G --> H[8 Mux<br/>-16 LUFS + SRT + chapters]
    H --> I[9 Validate<br/>ffprobe, R128, blackdetect, Whisper, LOOK]
    I -- fail --> E
```

| Step | Tool | Output |
|---|---|---|
| Research | web search, `gh api`, official docs, research subagent | `research/RESEARCH.md` with sources and a date stamp |
| Script | Python dict of beats | `src/script.py` |
| Voice | Kokoro-82M (`af_heart` default; voice prefix = language) or Amazon Polly | `build/voice/*.wav`, `build/timings.json` |
| 3D visuals | Manim CE 0.19 Cairo `ThreeDScene` + `src/kit.py` | one MP4 per scene |
| Music + SFX | NumPy/SciPy synthesis (`src/audio.py`) | `build/mix.wav` |
| Mux | ffmpeg libx264 crf 18 + AAC 192k + `loudnorm I=-16` | MP4 + `.srt` + `_chapters.txt` + poster |
| QA | ffprobe, ebur128, blackdetect, Whisper, contact sheet | PASS/FAIL table |

## Step 0. Clarify (only what changes the output)

Defaults when the user does not say: **English**, **landscape 1920x1080 at 30 fps**, **about 5 minutes**, Kokoro voice `af_heart`, output in `<project>/output/<Title>.mp4` (or wherever the user asks with `OUT=`). Ask only if the topic itself is ambiguous. If the user changes the topic mid-task, stop and re-plan from Step 1.

| Destination | `VIDEO_FORMAT` | Size | Notes |
|---|---|---|---|
| YouTube, decks, LinkedIn video | `landscape` | 1920x1080 | default |
| Shorts, Reels, TikTok | `vertical` | 1080x1920 | 60 to 90 s, bigger text, stack layouts (`VERTICAL` flag in the kit) |
| LinkedIn / X feed | `square` | 1080x1080 | up to 90 s |
| Big screens | `4k` | 3840x2160 | about 4x render time |
| Quick end-to-end check | `draft` | 960x540 | same layout as landscape, minutes instead of hours |

fps: 30 for most videos (half the render time of 60). Use 60 only for fast camera moves.

## Step 1. Research (deep, verified, dated)

Read `references/research-process.md`. Summary:

1. Write the one-sentence question the video answers, the audience and the promise.
2. Collect broadly with several parallel searches; for big topics delegate to a research subagent with a precise brief and an output file.
3. Verify every on-screen number at the source (`gh api repos/OWNER/REPO`, model cards, vendor docs). Date-stamp metrics and say the date once in the narration.
4. Write `research/RESEARCH.md` (tables with sources, story hooks, one visual mechanism per chapter).
5. Pick 3 to 5 big ideas with a *visual mechanism* (a curve, N x M collapsing to N + M, a quantization that makes something fit).

## Step 2. Storyline and storyboard

Structure that works:

1. **Cold open hook** (10 to 20 s): one striking number drawn as geometry.
2. **The map** (30 to 45 s): the whole landscape in one 3D picture, then the chapters.
3. **Chapters** (45 to 60 s each): one mechanism per chapter, shown, not told; one color and one section tag per chapter.
4. **Recap** (20 to 30 s): back to the map with everything placed.
5. **Outro + call to action** (10 to 15 s): one actionable line; let the music breathe (`TAIL_OVERRIDE`).

Storyboard each scene as a table: beat text, visual, camera move, SFX. For long videos write `research/STORYBOARD.md` from `references/storyboard-template.md`.

**Word budget**: about 130 words per final minute with Kokoro (about 170 with Polly generative). A beat is 1 to 3 sentences (3 to 12 s). Writing rules for the voice (numbers, acronyms, code, `DISPLAY` map) are in `references/voices.md`.

## Step 3. Scaffold the project

```bash
<this-skill-dir>/scripts/new_video.sh <project_dir> <title_snake_case>     # add --no-install to skip Poetry
```

It installs the system dependencies with Homebrew when available (ffmpeg, cairo, pango, pkgconf, espeak-ng; prints the apt packages on Linux), copies `template/`, fills title, author (from `git config user.name`) and year, and runs `poetry install --no-root --with validate` into `.venv/` at the project root (Python 3.12). It refuses non-empty folders, so each video gets its own folder.

```
src/config.py     format, fps, voice, language, output, validation targets (env overridable)
src/script.py     SCENES = {"S1Intro": [beat, ...]}, LEAD/GAP/TAIL, DISPLAY, ACT_START, CHAPTERS
src/tts.py        Kokoro or Polly -> build/voice/<Scene>_NN.wav + build/timings.json (cached per beat)
src/kit.py        palette, neutral icons, code cards (py/ts/js/yaml/json/sh), terminal, UI mockups,
                  3D primitives, Base scene (open, at, dur, left, sfx, hud, label, counter, caption, finish)
src/scenes.py     one Base subclass per script.ORDER entry (or src/scenes_<x>.py per author)
src/audio.py      music presets per act (pads, plucks, groove layer) + 18 SFX + ducking
src/subtitles.py  SRT from exact beat timings; src/chapters.py YouTube chapters
src/validate.py   automated QA
render.sh  preview.sh  review.sh  finalize.sh  build.sh
```

## Step 4. Script, voice and timings

Write `src/script.py` (scene names `S<n><Name>`), then run `.venv/bin/python src/tts.py`. It prints each scene length and the total: adjust the words until the total hits the target within 5 percent **before** animating, because the timings drive everything.

- Kokoro voices by language and grade, speed, pronunciation fixes: `references/voices.md` (`VOICE=am_michael`, `VOICE=ef_dora` for Spanish...).
- Amazon Polly (optional): `TTS_ENGINE=polly VOICE=Matthew POLLY_ENGINE=generative AWS_PROFILE=<your-aws-profile>`. Check credentials first; fall back to Kokoro and say so if they are expired.

## Step 5. Animate the scenes (the craft)

The sync contract (from `kit.Base`):

```python
class S3Agents(Base):
    ACT = 1                                              # act pill lit top-right
    TAG = ("PART 1 · AGENTS", "How an agent acts", TEAL)  # section tag top-left

    def construct(self):
        anims = self.open(phi=66, theta=-90, zoom=1.0, rate=0.015)   # camera, stars, sway, tag, pills
        self.at(0)                                       # beat 0 (opens at 0.2 s: visuals lead the voice)
        self.sfx("whoosh")                               # log an SFX cue at the current frame
        self.play(*anims, Create(thing), run_time=self.dur(0) * 0.6)
        self.at(1, offset=1.5)                           # 1.5 s into beat 1, on the key word
        ...
        self.finish()                                    # hold to the scene total, fade, write the SFX log
```

Rules of thumb that make it look like 3Blue1Brown:

- **Something moves at every moment**: bounded camera sway plus `move_camera(..., added_anims=[...])` for big transitions. Never leave only stars on screen for more than about 1.2 s (blackdetect fails at 1.5 s).
- **Show the mechanism**: the narration states a claim, the geometry proves it (bars grow, tangled lines collapse into a hub, packets flow through services, code types itself and a bar highlights the key line).
- **Build up, then clear**: one element per beat; old ideas fade in the same `play()` that brings the new one.
- **Three layers**: 3D world, camera-facing labels (`self.label`), HUD panels (`code_card`, `terminal_card`, `ui_window`, tables, `self.caption`).
- **Color = meaning**: one color per chapter or actor, reused in tag, objects and legend.
- **Readable**: labels >= 0.22, HUD text >= 0.24, code >= 0.2; nothing behind the section tag or the act pills.
- Size `run_time` from `self.dur(i)` / `self.left(i)` and keep each block inside its beat, or the logs print `[DRIFT]`.

Preview fast while iterating: `./preview.sh S3Agents` (480p15 plus `build/sheets/S3Agents.png`), then extract a few frames with ffmpeg and **look at them**. The full pattern catalog and kit reference are in `references/scene-cookbook.md`; the demo scenes in `template/src/scenes.py` use most of the kit, and `examples/ai-era-github-repos/scenes.py` is a self-contained earlier version (its own `Base`) whose choreography is worth copying.

## Step 6. Render

`./render.sh` renders every scene at full quality with a job pool (longest first, one retry, logs in `build/logs/`). `JOBS=4 ./render.sh` sets the pool size; `./render.sh S5Local` re-renders one scene. Cairo 3D is CPU bound: on an 8 core laptop at 1080p30 expect about 1 to 11 frames/s per process depending on the scene. Run long renders in the background and wait for the notification.

## Steps 7 and 8. Audio, mux, sidecars

`./build.sh` (or `SKIP_TTS=1 SKIP_RENDER=1 ./build.sh` after a render):

1. concatenates the clips in `ORDER` and measures the **real** durations (`build/durations.json`);
2. `audio.py` places each voice beat and each logged SFX, adds a whoosh between scenes and a sweep between acts, synthesizes the music per act for the exact total, ducks it under the voice and peak-limits;
3. muxes with libx264 crf 18, AAC 192k 48 kHz, `loudnorm I=-16:TP=-1.5:LRA=11`, `+faststart`;
4. writes `<out>.srt` (spoken spellings mapped back with `DISPLAY`), `<out>_chapters.txt` and `build/poster.png`.

Music presets, the SFX vocabulary and the mix levels are in `references/audio-design.md`.

## Step 9. Validate (never skip)

`build.sh` ends with `src/validate.py <mp4>`:

| Check | Target |
|---|---|
| codec / container | h264 in mp4, AAC audio |
| resolution / fps | from `config.py` |
| duration | `DURATION_RANGE` (set `MIN_DUR` / `MAX_DUR` per video) |
| loudness | -16 LUFS +/- 1.5 (EBU R128) |
| no empty gaps | `blackdetect d=1.5` finds nothing after the cold open |
| narration | Whisper transcript versus script, word match >= 0.85 (`base.en`, or multilingual `base` for other languages) |

Then do the human checks yourself:

1. **Read `build/final_contact_sheet.png`**: cropped text, overlaps, empty frames.
2. Spot check audio at a few timestamps (`ffmpeg -ss T -t 1 -i out.mp4 -af volumedetect -f null -`): music only, voice with ducked music, a loud SFX; all audible.
3. Read `build/transcript.txt` for mispronounced names and respell them in the script.

Only report success when every check passes. Report the table, the output path, duration, format, and anything skipped.

## Long videos (20 to 40 minutes)

Acts with their own music, `CHAPTERS`, research packs, a storyboard, voice first, several scene files written by parallel authors, a render job pool and `finalize.sh`. Read `references/long-videos.md`, then use `references/storyboard-template.md` and `references/author-brief-template.md`.

## Gotchas (all hit for real)

Read `references/gotchas.md` before animating. The top six:

1. **No LaTeX**: `MathTex`, `Tex`, `DecimalNumber`, `Integer` crash. Use `txt()`, `mono()`, `code_card()` and `Base.counter()`.
2. **`become()` glyphs vanish in 3D**: new submobjects must be re-registered with the camera (the kit counter does it); swap texts with a crossfade.
3. **Polyhedra snap to the origin** if you `remove(poly.graph)`: hide it (`crystal()` does).
4. **Rotating a group that contains a camera-facing label turns it sideways**: rotate only the 3D object, labels follow with an updater.
5. **Parallel renders race** on folders and text caches: `render.sh` pre-creates folders and the kit uses a per-process text cache; always `--disable_caching`.
6. **UI content placement**: compute `window_content(win)` after moving a window; long code lines need `code_card` (no silent wrapping, indentation kept).

## Deliverables checklist

- [ ] `<project>/output/<Title>.mp4` (or the user's `OUT`) plus `.srt` and `_chapters.txt`; validation all PASS; contact sheet reviewed
- [ ] project folder with `research/RESEARCH.md`, README (Mermaid diagrams, `# LICENSE` section at the bottom), `.gitignore`, Poetry `.venv`
- [ ] no commits unless the user asks
- [ ] final report: path, duration and format, scene list, validation table, how to rebuild

## Files in this skill

- `scripts/new_video.sh`: scaffolder and dependency installer
- `template/`: the project scaffold (demo scenes, kit, audio engine, QA, shell tools)
- `references/research-process.md`: deep research method and RESEARCH.md template
- `references/scene-cookbook.md`: visual language, pattern catalog, kit reference, preview loop
- `references/voices.md`: Kokoro voices per language, writing for TTS, word budget, Polly
- `references/audio-design.md`: music presets per act, SFX vocabulary, mix and loudness
- `references/long-videos.md`, `references/storyboard-template.md`, `references/author-brief-template.md`: long video production with parallel scene authors
- `references/gotchas.md`: every Manim, TTS and ffmpeg trap found so far, with the fix
- `examples/ai-era-github-repos/`: a full 5 minute reference video (research, script, 8 scenes, README)
