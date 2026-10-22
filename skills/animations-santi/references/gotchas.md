# Gotchas (each one hit for real, with the fix)

## Environment (macOS, Apple Silicon)

| Symptom | Cause | Fix |
|---|---|---|
| `pycairo` build fails: "pkg-config not found" | missing pkg-config | `brew install pkgconf cairo pango` |
| Kokoro crashes on phonemes | missing espeak-ng | `brew install espeak-ng` |
| First TTS run downloads `en_core_web_sm` | misaki needs a spaCy model | expected once per venv |
| `MathTex`/`Tex`/`DecimalNumber`/`Integer` raise LaTeX errors | no LaTeX installed (and you do not need it) | `txt()` + `Base.counter()` |
| `Warning: You are sending unauthenticated requests to the HF Hub` | Kokoro downloads voices from Hugging Face | harmless; set `HF_TOKEN` for higher rate limits |
| AWS Polly `InvalidClientTokenId` / expired SSO | stale credentials | test with `aws sts get-caller-identity`; fall back to Kokoro and say so |

## Manim 3D

| Symptom | Cause | Fix |
|---|---|---|
| Counter digits disappear / render in 3D | `become()` creates new submobjects the camera doesn't know | re-register each `sm in mob.get_family()` in `camera.fixed_in_frame_mobjects` (HUD) or `fixed_orientation_mobjects[sm] = mob.get_center` (fo). Built into `Base.counter` |
| Octahedron/Icosahedron collapses to the origin | `remove(poly.graph)` breaks the face updaters | `poly.graph.set_opacity(0)` |
| Label turns sideways after rotating a group | rotating a VGroup that contains a fixed-orientation label | rotate only the 3D object; the label follows with `add_updater(lambda m: m.next_to(obj, OUT))` |
| Labels overlap at most angles | theta far from -90° sends x into depth | use theta ≈ -90°, or `right_of(theta)` to lay rows facing the camera, or move labels to a HUD legend |
| Bars/curve off frame | world units vs camera zoom | scale data (e.g. stars/150k) and check with a `-ql` frame |
| HUD objects show before `FadeIn` | `add_fixed_in_frame_mobjects` also adds them | `Base.hud()`/`Base.fo()` remove them right after registering |
| Cue times wrong | caching skips animations | always render with `--disable_caching` |
| `FileExistsError` in parallel renders | manim processes race on mkdir | pre-create `build/media/{videos/scenes,images/scenes,texts}` and stagger starts by 1 s |
| Title cropped left/right in `vertical` but all checks PASS | frame is only 4.5 units wide; validators can't see cropping | wrap HUD groups in `fit()`; ALWAYS read the contact sheet |
| Render very slow | Cairo 3D is CPU-bound (~1-3 fps/process at 1080p) | parallel scenes, 30 fps, fewer Dot3D (resolution=(4,4)-(5,5)), `-ql` for previews |

## Timing and QA

| Symptom | Cause | Fix |
|---|---|---|
| `[DRIFT] S4 beat 3: +1.2s` | animations longer than the beat | shorten run_times, use `self.dur(i)` fractions, split the beat |
| blackdetect flags ~2 s gaps at every scene change | star-only frames count as "black"; voice LEAD + fades left the screen empty | open each scene with motion at t=0.2 (`at(0)` does it), fade 0.6 s, merge transitions into `move_camera(added_anims=...)` |
| Whisper score low on a short clip | one word mismatch weighs a lot in 10 words ("three D" vs "3D", plurals) | `validate.norm()` maps number words, joins "3 d", drops plural s. Write "3D" in the script |
| Video longer than planned | TTS engines pad clips with silence | `tts.py trim()` cuts it. Re-run tts.py and check the TOTAL before rendering |
| zsh `no matches found: build/.done_*` aborts a cleanup | zsh errors on unmatched globs | avoid globs in `rm`, or `setopt null_glob` |

## Workflow

- Put each video in its own project folder. A shared workspace holds other work: never overwrite its root README or .gitignore (`new_video.sh` refuses non-empty folders).
- The user may change the topic mid-task: stop, re-research and re-script. Keep the pipeline, rename the folder.
- No commits unless asked, and never with a Claude co-author line.

## Learned on 30-minute deep dives

### Manim 3D (fixed in the kit, keep the pattern)

| Symptom | Cause | Fix |
|---|---|---|
| Standing text goes oblique late in long scenes | Manim's ambient rotation adds `rate*dt` forever (90 s at 0.02 rad/s ≈ 100°) | kit `Base.begin_ambient_camera_rotation` is a bounded sinusoidal sway (period 40 s, amplitude `rate*40/2π`), relative increments so `move_camera` still works |
| HUD (tag, pills, captions) shifted for the whole scene | `set_camera_orientation(frame_center=fc)` with fc ≠ 0: Manim 0.19 caches the first frame's center in the cairo matrix while `ThreeDCamera.project_points` already subtracts it | kit `Base._fix_cairo_frame_center` builds the matrix with a zero center (verified: a dot at fc lands dead center) |
| Text skewed in perspective during a swap | `FadeTransform` between HUD/`fo` mobjects animates an unregistered copy | crossfade: `FadeOut(old), FadeIn(new)` |
| Objects miss 3D targets | `mob.animate(path_arc=...)` never changes the coordinate along `path_arc_axis` (default OUT keeps z) | `MoveAlongPath(mob, arc_path(a, b, lift))` or an explicit 3D spiral |
| A glow stays lit through `FadeOut` | an updater keeps setting opacity | `clear_updaters()` before fading |
| 2D cards draw over 3D solids in front of them | Cairo draws 2D VMobjects on top | keep standing 2D cards clear of 3D content, or make them thin slabs |
| Growing HUD counter crops at the left edge | the counter re-centers on every rebuild | `self.counter(..., edge=LEFT)` keeps the left edge fixed |
| `ParseError: no element found` / missing `.svg` in parallel renders | processes share `media_dir/texts` and read each other's half-written SVGs | kit sets a per-process `config.text_dir`; `render.sh` retries a failed scene once |
| `-ql` preview renders at full size | the kit forces pixel size and fps from config.py | `PREVIEW=1` (preview.sh sets it) keeps manim's quality flags |

### Timing, audio and QA

| Symptom | Cause | Fix |
|---|---|---|
| Whisper match low on a technical script | Whisper writes digits ("1,000", "p99") while the script spells numbers and acronyms | `validate.norm` drops number tokens on both sides, maps `script.DISPLAY`, joins single letters ("c o p w" → "copw") |
| 30-minute mix takes forever / exhausts RAM | per-sample Python envelope loop, float64 buffers, one huge FFT reverb | envelope at 100 Hz then interpolated, float32, `oaconvolve`, music generated per act (a single 4-chord loop for 30 min also sounds monotonous) |
| Scene animations drift after re-voicing | hard-coded offsets | land visuals on word times measured from the beat WAVs (Whisper word timestamps or pauses) and rescale with `self.dur(i)` |

### Workflow (zsh, long jobs)

- zsh: `echo ======` triggers `=` expansion and `grep --include=*.md` fails with "no matches found": quote patterns.
- Never edit `render.sh` while a batch that runs it is active (bash reads scripts lazily and breaks mid-run).
- Wait loops that grep for a log line the script may never print hang forever: wait on `pgrep` or exit codes (`finalize.sh`).

### More traps found while building the kit (code cards, UI mockups, long videos)

| Symptom | Cause | Fix |
|---|---|---|
| Long code lines wrap silently in `MarkupText` | Manim hard-codes `pango_width=500` (about 62 monospace characters) | kit `NoWrapMarkupText` (used by `code_lines` / `code_card` / `terminal_card`) |
| Indentation disappears in code | `Text` strips leading spaces of single lines | build code with `code_card` (one Pango layout for the whole block) |
| Chat bubbles or page content land outside a browser window | `ui_window(...).content` is a snapshot taken before `move_to` | call `window_content(win)` after moving the window |
| A HUD panel flashes before its `FadeIn` | it was not registered | `self.hud(panel)` first, then animate parts of it |
| Product names mangled by the voice ("VS Code" read as "versus code") | TTS reads abbreviations as words | respell ("V S Code"), map it back in `script.DISPLAY`, re-voice only that beat (`tts.py <Scene>`) |
| Whisper `base.en` hears a product name wrong but the voice is right | small model | double check names with Whisper `small.en` on the beat WAVs before re-voicing |
| First Kokoro run prints a spaCy download | misaki needs `en_core_web_sm` | expected once per venv |
