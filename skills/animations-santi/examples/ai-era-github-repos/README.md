# The GitHub Repos Mandatory in the AI Era: 3D Explainer Video

A 5-minute, 3Blue1Brown-style **3D animated explainer** (1080p30 MP4 with English narration, music and sound effects) about the open-source GitHub repositories that define the AI era. It is generated entirely from code with tools from that same list:

- **[Manim](https://github.com/ManimCommunity/manim)** (the engine behind 3Blue1Brown) renders the 3D world: orbiting camera, star field, galaxies, 3D bar skylines and particle systems.
- **[Kokoro-82M](https://github.com/hexgrad/kokoro)** (open TTS) voices the narration, using the `af_heart` voice.
- **NumPy/SciPy** synthesize the music bed (pads, arpeggios, sub-bass, reverb) and every sound effect, so no third-party audio assets are needed.
- **[Whisper](https://github.com/openai/whisper)** transcribes the final MP4 to validate the narration.

Output: `output/AI_Era_GitHub_Repos_3D.mp4`

## Storyline (4 layers)

| # | Scene | Repos covered | 3D visual |
|---|---|---|---|
| 1 | Intro | OpenClaw (392K stars) | Galaxy of repos, 3D star-history curve, camera fly-through |
| 2 | Skyline | Top 10 by stars | 3D bar skyline, creation-year overlay, 4 orbit shells |
| 3 | Personal agents | OpenClaw, Hermes Agent | Chat apps → agent → tools on your machine, skills helix |
| 4 | Coding agents | Claude Code, Codex, Gemini CLI, opencode, MCP, Skills | N×M bridges collapsing into an N+M MCP hub |
| 5 | Local models | llama.cpp, Ollama, Open WebUI, vLLM | 3D weight matrix quantized from 16 to 4 bits (140 GB → 35 GB) |
| 6 | Voice & video | Whisper, Kokoro, Chatterbox, VibeVoice, ComfyUI, Wan 2.2, LTX-Video | Live 3D waveforms, ComfyUI node graph, diffusion from noise |
| 7 | The map | All of the above | Four orbiting rings around a crystal core |
| 8 | Outro | Manim, Kokoro | Galaxy plus call to action |

Star counts come from the GitHub API on 2026-10-18 (see [`research/RESEARCH.md`](research/RESEARCH.md)).

## Architecture

```mermaid
flowchart LR
    R[research/RESEARCH.md<br/>verified facts] --> S[src/script.py<br/>narration beats]
    S --> T[src/tts.py<br/>Kokoro TTS]
    T --> V[(build/voice/*.wav)]
    T --> J[(build/timings.json<br/>beat start + duration)]
    J --> M[src/scenes.py<br/>Manim ThreeDScene x8]
    M --> C[(1080p30 scene clips)]
    M --> X[(build/sfx/*.json<br/>SFX cue log)]
    C --> K[ffmpeg concat]
    K --> D[(build/durations.json<br/>real clip lengths)]
    D --> A[src/audio.py<br/>music + SFX + voice + ducking]
    V --> A
    X --> A
    A --> W[(build/mix.wav)]
    K --> F[ffmpeg mux + loudnorm -16 LUFS]
    W --> F
    F --> O[[output/AI_Era_GitHub_Repos_3D.mp4]]
    O --> Q[src/validate.py<br/>ffprobe + EBU R128 + blackdetect + Whisper]
```

### How sync works

```mermaid
sequenceDiagram
    participant Script as script.py
    participant TTS as tts.py (Kokoro)
    participant Scene as scenes.py (Manim)
    participant Audio as audio.py
    Script->>TTS: beats per scene
    TTS->>TTS: synthesize each beat, measure duration
    TTS-->>Scene: timings.json (start, dur per beat)
    Scene->>Scene: self.at(i) waits until beat i starts
    Scene->>Scene: self.sfx("chime") logs cue time
    Scene-->>Audio: sfx/<Scene>.json + rendered clip lengths
    Audio->>Audio: place voice + SFX at exact offsets, duck music under voice
```

Every animation block is scheduled relative to its narration beat (`Base.at(i, offset)`). If an animation runs long, the render prints `[DRIFT]` so it can be tightened.

## Requirements

- macOS/Linux with `ffmpeg`, `cairo`, `pango`, `pkgconf`, `espeak-ng` (`brew install ffmpeg cairo pango pkgconf espeak-ng`)
- Python 3.12 and [Poetry](https://python-poetry.org/). The virtualenv lives in `.venv/` at the project root.

```bash
poetry config virtualenvs.in-project true --local
poetry env use python3.12
poetry install --no-root --with validate
```

## Usage

```bash
./build.sh                               # TTS -> render (parallel) -> mix -> mux -> validate
SKIP_TTS=1 SKIP_RENDER=1 ./build.sh      # re-mix and re-mux only
.venv/bin/manim -ql src/scenes.py S5Local  # quick low-quality preview of one scene
```

On an Apple M1 Pro, a full 1080p30 render takes about 25 to 35 minutes with 8 scenes running in parallel.

## Project layout

```
src/script.py     narration beats (single source of truth)
src/tts.py        Kokoro synthesis -> build/voice + build/timings.json
src/scenes.py     8 Manim ThreeDScenes + Base helpers (sync, HUD, counters, stars)
src/audio.py      procedural music, synthesized SFX, ducking, mix
src/validate.py   automated QA of the final MP4
render.sh         parallel 1080p30 render
build.sh          end-to-end pipeline
research/         deep-research report with sources
```

## Gotchas solved

- **No LaTeX**: `DecimalNumber`/`Integer` need LaTeX, so the project uses `Base.counter()`, a `Text` rebuilt each frame.
- **Fixed-in-frame glyphs**: `become()` creates new submobjects that the 3D camera does not know about. The counter re-registers them in `fixed_in_frame_mobjects` / `fixed_orientation_mobjects`.
- **Polyhedra snap back to the origin**: Manim's `Polyhedron` faces follow their graph's vertices through updaters. Hide the graph (`set_opacity(0)`). Never `remove()` it.

# LICENSE

Copyright 2026 Your Name
