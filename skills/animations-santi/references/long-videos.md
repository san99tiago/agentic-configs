# Long videos (20 to 40 minutes)

Proven on 30-minute technical deep dives (about 30 scenes, 150 to 170 beats, 5,000 words, 6 to 8 parallel scene authors). What changes versus a 5-minute video:

## 1. Acts

- Group scenes into 4 to 6 **acts**. Edit `kit.ACTS` (pill labels) and set `ACT = index` in every scene: the kit lights the current act top-right.
- `script.ACT_START = {"S01ColdOpen": 0, "S05Catalog": 1, ...}` maps the first scene of each act to a music preset (`audio.ACT_MUSIC`), so the soundtrack changes progression and tempo per act with 3 s cross-fades and a soft sweep.
- `script.CHAPTERS = {scene: "Chapter title"}` feeds `chapters.py` (YouTube chapters file next to the MP4).

## 2. Research packs and storyboard

- Split research into packs (`research/R1_*.md` ... `R4_*.md`, each with sources and a date) and a short `research/RESEARCH.md` summary.
- Write `research/STORYBOARD.md` from `references/storyboard-template.md`: global rules (timing contract, safe zones, palette = meaning, performance budget, gotchas, SFX vocabulary, preview loop) plus per scene, per beat visual direction with exact strings and numbers. It is the brief for every scene author.

## 3. Voice first, then lock

- Write all beats in `src/script.py`, run `tts.py` (cached per beat) before any author starts, and fix the word count until the TOTAL is right.
- Later edits re-synthesize only changed beats (`tts.py <Scene>`); tell the owning author when a beat length changes.

## 4. Multiple scene files and parallel authors

- One file per author: `src/scenes_<letter>.py` (each starts with `from kit import *`). `render.sh`, `preview.sh` and `review.sh` find a scene by its `class <Scene>(` line.
- The director writes 1 or 2 reference scenes first (`scenes_a.py`) at the target quality.
- Launch fresh `general-purpose` subagents (not forks: the inherited context is huge) with `references/author-brief-template.md` filled in. Each author owns ONE file, never edits shared files (`kit.py`, `script.py`, `config.py`, `tts.py`, `audio.py`), previews ONE scene at a time, reads every contact sheet, reaches zero drift and reports.
- Observed cost: about 0.5 to 0.65 M tokens and 80 to 95 minutes per author for 3 to 4 scenes.
- As director: review contact sheets as they land, fix the kit when an author finds a framework bug and broadcast the fix, rebalance scenes if one author is the bottleneck.

## 5. Render farm

- `JOBS=5 ./render.sh` renders the longest scenes first with one retry per scene. Start renders of finished scenes while authors still iterate on others.
- `./finalize.sh` waits for running renders, re-renders anything missing or incomplete (2 rounds), then runs `build.sh` without TTS and render.
- Throughput on an 8 core laptop at 1080p30: about 4 to 11 frames/s per process depending on scene complexity; about 70 minutes of wall clock for 30 minutes of video with 5 to 6 jobs.
- Never edit `render.sh` while a batch that runs it is active (bash reads scripts lazily).

## 6. Validation

- Set `MIN_DUR` / `MAX_DUR` in `config.py` around the narration total (for example 1680 to 2040 s).
- The contact sheet has 48 tiles for videos longer than 10 minutes: read all of them.
- Spot check audio at the start of each act (music preset change) and at the loudest SFX.
