# Scene cookbook: 3D patterns that read like 3Blue1Brown

All snippets assume `from kit import *` inside a `Base` subclass. Working references: `template/src/scenes.py` (two demo scenes that use most of the kit) and `examples/ai-era-github-repos/scenes.py` (8 scenes of real choreography; the scene that uses each pattern is in brackets).

## Scene skeleton

```python
class S3Agents(Base):
    ACT = 1                                   # index in kit.ACTS (act pills, top-right)
    TAG = ("PART 1 · AGENTS", "How an agent acts", TEAL)   # section tag (top-left)

    def construct(self):
        anims = self.open(phi=66, theta=-90, zoom=1.0, rate=0.015)  # camera + stars + sway + tag + pills
        thing = ...
        self.at(0)                            # beat 0 (opens at 0.2 s: visuals lead the voice)
        self.sfx("whoosh")
        self.play(*anims, Create(thing), run_time=self.dur(0) * 0.6)
        self.at(1, offset=1.5)                # 1.5 s into beat 1, on the key word
        ...
        self.finish()                         # hold to the scene total, fade, write the SFX log
```

Camera vocabulary:

- The kit's `begin_ambient_camera_rotation(rate)` is a bounded sinusoidal sway (`rate` 0.01 to 0.03 keeps text readable; up to 0.12 for title shots).
- `move_camera(phi=, theta=, zoom=, frame_center=, run_time=, added_anims=[...])` for big transitions. Put the fade-out of the old idea and the fade-in of the next one **inside** `added_anims` so the screen is never empty [S2].
- phi 55 to 75 degrees looks 3D but stays readable. theta -90 degrees makes screen-x = world-x and screen-up ~ world-z.

## Visual language rules

- **One idea per beat, shown as a mechanism**: things flow, connect, transform, light up, count, snap together. Never a static slide.
- **The visual lands on the word**: estimate the key word position inside the beat (proportional to characters) and use `self.at(i, offset)`.
- **Old ideas fade in the same `play()` that brings the new one.** Something always moves (sway, packets, a slow rotation).
- **Three layers in every scene**: the 3D world (depth, camera moves), camera-facing labels (`self.label`), HUD panels (code, tables, UI mockups, captions). Keep HUD text short: the narration carries the sentences.
- **Color = meaning**: the same color in the section tag, the objects, the labels and the legend.
- **Readable at 1080p**: labels >= 0.22, HUD body >= 0.24, code >= 0.2 (prefer 0.24 to 0.3). Nothing cropped, nothing behind the section tag (top-left) or the act pills (top-right). The bottom band (y < -3.0) belongs to `self.caption`.
- **Safe zone (landscape, 14.2 x 8 units)**: 3D content below z ~ 2.3 at phi 66 / zoom 1 and within x in [-6.2, 6.2]. In `vertical` the frame is only 4.5 units wide: wrap HUD groups in `fit(...)` and stack with `arrange(DOWN)`.
- **Performance budget (Cairo is CPU bound)**: fewer than ~250 Prism/Cube/Cylinder faces and ~25 Dot3D per frame; prefer 2D shapes and icons placed in 3D; FadeOut what you no longer need.

## Pattern catalog

| Idea to show | 3D metaphor | Key code | Example |
|---|---|---|---|
| A big community or ecosystem | spiral **galaxy** of nodes, camera flies through | `galaxy()`, `move_camera(zoom=1.9, added_anims=[gal.animate.scale(1.3)])` | S1 |
| Growth over time | 3D **curve drawn live** with a glowing head and a live counter | `ValueTracker` + `always_redraw(ParametricFunction(...))` + `self.counter(..., mode="fo")` | S1 |
| Ranking or comparison | **skyline** of 3D bars with labels | `bar3d(h, color, at=x*RIGHT)` + `self.label(...)` | S2 |
| Grouping into layers | concentric **orbit rings** + HUD legend | `orbit_ring(r, color)` | S2, S7 |
| A system that acts | central **agent sphere**, inputs in, actions out | `orb(...)` + packets app to agent to tool | S3 |
| Rename or evolution | text crossfade in place | `FadeOut(old), FadeIn(new)` + color change + `pop` | S3 |
| N x M becomes N + M | tangled **bridges collapse** into one hub | `Line`s between two rows, `Transform` into lines through a hub, `boom` | S4 |
| Plugins plugging in | cards **fly into** targets | `MoveAlongPath(card, arc_path(a, b, lift))` + `pop` | S4 |
| Compression or quantization | **heatmap** recolored and shrunk until it fits a box | grid of `slab` cells, `animate.set_fill` + `animate.scale` | S5 |
| A software stack | stacked **slabs** + HUD legend | `slab(w, d, 0.15, color, at=OUT*z)` | S5 |
| Voice or audio | live **waveform** lines | ValueTracker driven `Line`s | S6 |
| A request flowing through services | icons standing in 3D, **packets** along arcs | `stand(icon_api())`, `packets(arc_path(a, b), color)` | demo S2 |
| A control loop (reconcile, retry) | **loop ring** of chasing arrows over a cluster | `loop_ring(r, color)`, `cluster(n, r, color)` | demo S2 |
| Code walkthrough | **editor card** typed line by line, highlight bar moves | `code_card(src, "py")`, `ShowIncreasingSubsets(lines[i])`, `code_bar(panel, lines[i])`, `type` SFX | demo S2 |
| A command and its output | **terminal** typed line by line | `terminal_card(src)` | demo S2 |
| A product or portal | **browser window** / app shell with sidebar, tabs, forms | `ui_window`, `app_shell`, `tab_row`, `form_field`, `window_content(win)` | demo S2 |
| A conversation with an agent | **chat bubbles** inside a window | `chat_bubble(text, color, tail="left"/"right")` | demo S2 |
| Architecture diagram with depth | **standing cards and icons** at different y (depth) and z (height) | `stand(card(...))`, `stand(icon_db())` | |
| Recap | everything **orbiting** a crystal core | `crystal()` + tilted rings, labels follow by updater | S7 |

## Kit reference (`template/src/kit.py`)

| Need | Call | Notes |
|---|---|---|
| Scene opening | `anims = self.open(phi, theta, zoom, rate, fc)` then play `anims` in beat 0 | camera, stars, bounded sway, section tag (`TAG`), act pills (`ACT`) |
| Beat math | `self.dur(i)`, `self.end(i)`, `self.left(i)`, `self.at(i, offset)` | `left` = seconds left in beat i; `[DRIFT]` when a block overruns |
| Text | `txt(s, scale, color, bold)`, `mono(...)`, `fit(mob)` | Pango text, never MathTex. Fonts: `KIT_FONT`, `KIT_MONO` env vars |
| Labels on 3D objects | `self.label(text, point, scale, color)` | camera-facing, already registered |
| Screen-anchored | `self.hud(mob)` then `FadeIn(mob)` | register BEFORE animating |
| Live numbers | `self.counter(tracker, fmt, edge=LEFT)` | LaTeX-free; `clear_updaters()` when done |
| Key idea of a beat | `self.play(*self.caption(text, color, sub=...))`, `self.drop_caption()` | replaces the previous caption |
| Chapter title | `self.title_card(kicker, title, sub, color)` | HUD; animate in and out yourself |
| Cards, chips, stamps, tables | `card`, `pill`, `stamp`, `table_panel`, `badge` | HUD or `stand()` in 3D |
| Code | `panel, lines = code_card(src, lang, scale, title, color, icon=...)` | langs: `py`, `ts`, `js`, `yaml`, `json`, `sh`; indentation kept, no wrapping |
| Code highlight | `code_bar(panel, lines[i] or [lines...], color)`, `line_box(lines[i])` | register with `self.hud(...)` |
| Terminal | `panel, lines = terminal_card(src, scale, title)` | `$ ` lines in green |
| UI | `ui_window(w, h, url)`, `window_content(win)`, `app_shell(w, h, brand, active)`, `tab_row`, `form_field`, `chat_bubble` | compute content AFTER moving the window |
| Icons (2D, neutral) | `icon_user`, `icon_group`, `icon_doc`, `icon_search`, `icon_gear`, `icon_git`, `icon_repo`, `icon_cloud`, `icon_lock`, `icon_plugin`, `icon_api`, `icon_db`, `icon_pin`, `icon_loop`, `icon_terminal`, `icon_pipeline`, `icon_cluster`, `icon_bolt`, `icon_spark`, `icon_check`, `icon_cross` | `(color, s)`; HUD, `self.fo`, or `stand()` |
| 3D solids | `slab`, `bar3d`, `cyl`, `db_stack`, `tube`, `msg`, `orb`, `gauge`, `cluster`, `crystal`, `halo`, `galaxy` | low-resolution surfaces (cheap in Cairo) |
| Paths and flows | `arc_path(a, b, lift)`, `beam(a, b)`, `packets(path, color, n)`, `loop_ring`, `orbit_ring`, `floor_grid`, `plane` | `packets` returns one AnimationGroup |
| Layout helpers | `stand(mob)`, `right_of(theta)` | XZ plane facing a theta = -90 camera |

## Timing inside a beat

```python
self.at(3)                                   # beat 3 starts
self.play(Create(a), run_time=self.dur(3) * 0.4)
self.at(3, offset=self.dur(3) * 0.5)         # half-way through the sentence
self.play(Transform(a, b), run_time=min(1.2, self.left(3)))
```

## Previewing

```bash
./preview.sh S4Coding                         # 480p15 + build/sheets/S4Coding.png (tiles every 3 s)
ffmpeg -v error -ss 12 -i build/media_q/videos/scenes/480p15/S4Coding.mp4 -frames:v 1 /tmp/x.png
grep DRIFT build/logs/preview_S4Coding.log
```

Read the sheet and the frames, fix cropped text, overlaps, unreadable labels, objects behind the camera, empty frames and clutter, then preview again. Only render full quality when a scene is clean.
