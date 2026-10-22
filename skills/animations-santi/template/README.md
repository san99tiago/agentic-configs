# {{TITLE}}: 3D Animated Video

A 3Blue1Brown-style **3D animated video** with narration, procedural music and synthesized sound effects, generated entirely from code. Scaffolded with the `animations-santi` skill.

- **[Manim CE](https://github.com/ManimCommunity/manim)** renders the 3D world (ThreeDScene, drifting camera, star field, icons, code cards, UI mockups).
- **[Kokoro-82M](https://github.com/hexgrad/kokoro)** voices the narration locally (or Amazon Polly with `TTS_ENGINE=polly`).
- **NumPy/SciPy** synthesize the music (one preset per act) and every SFX (no third-party audio assets).
- **ffmpeg** concatenates, mixes and normalizes to -16 LUFS.
- **[Whisper](https://github.com/openai/whisper)** transcribes the final MP4 to validate the narration.

## Architecture

```mermaid
flowchart LR
    R[research/RESEARCH.md] --> S[src/script.py<br/>narration beats]
    C[src/config.py<br/>format, fps, voice] --> T & M & V
    S --> T[src/tts.py<br/>Kokoro / Polly]
    T --> J[(build/timings.json)]
    T --> W[(build/voice/*.wav)]
    J --> M[src/scenes*.py + src/kit.py<br/>Manim ThreeDScenes]
    M --> X[(build/sfx/*.json cue log)]
    M --> K[ffmpeg concat]
    K --> A[src/audio.py<br/>music per act + SFX + voice + ducking]
    W --> A
    X --> A
    A --> F[ffmpeg mux + loudnorm]
    K --> F
    F --> O[[MP4 + SRT + chapters]]
    O --> V[src/validate.py<br/>ffprobe, EBU R128, blackdetect, Whisper]
```

## Formats

| `VIDEO_FORMAT` | Size | Use |
|---|---|---|
| `landscape` (default) | 1920x1080 | YouTube, decks |
| `vertical` | 1080x1920 | Shorts, Reels, TikTok |
| `square` | 1080x1080 | LinkedIn / X feed |
| `4k` | 3840x2160 | UHD |
| `draft` | 960x540 | fast end-to-end check |

`VIDEO_FPS` (default 30), `OUT` (default `output/<title>.mp4`), `TTS_ENGINE` (`kokoro` / `polly`), `VOICE`, `TTS_SPEED`, `MIN_DUR` / `MAX_DUR` (validator range).

## Usage

```bash
poetry install --no-root --with validate     # .venv/ at the project root
./build.sh                                   # TTS -> render -> mix -> mux -> SRT + chapters -> validate
VIDEO_FORMAT=draft ./build.sh                # quick full-pipeline check at 960x540
.venv/bin/python src/tts.py S1Hello          # re-voice one scene (beats are cached by text)
./preview.sh S1Hello                         # 480p15 preview + build/sheets/S1Hello.png (look at it)
JOBS=5 ./render.sh                           # full render, job pool, longest scenes first, 1 retry
./review.sh                                  # per-scene table: file, narration total, preview, full, drift
./finalize.sh                                # re-render missing/incomplete clips, then build without TTS/render
SKIP_TTS=1 SKIP_RENDER=1 ./build.sh          # re-mix / re-mux only
VIDEO_FORMAT=vertical OUT=output/short.mp4 ./build.sh
```

## Layout

```
src/config.py     format, fps, voice, output, validation targets
src/script.py     narration beats (single source of truth), DISPLAY, ACT_START, CHAPTERS
src/tts.py        narration -> build/voice + build/timings.json
src/kit.py        palette, icons, code and UI panels, 3D primitives, Base scene (sync, HUD, counters, stars)
src/scenes.py     one ThreeDScene per script.ORDER entry (or several src/scenes_<x>.py files)
src/audio.py      procedural music per act, synthesized SFX, ducking, mix
src/subtitles.py  SRT from exact beat timings
src/chapters.py   YouTube chapters from the real scene durations
src/validate.py   automated QA of the final MP4
```

# LICENSE

Copyright {{YEAR}} {{AUTHOR}}
