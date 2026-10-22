"""3Blue1Brown-style 3D scenes for "The GitHub Repos Mandatory in the AI Era".

Every scene reads build/timings.json (made by tts.py) and syncs each
animation block to the start of its narration beat via Base.at(i).
Sound effects are logged with Base.sfx() into build/sfx/<Scene>.json so
audio.py can place them on the exact frame.
"""
import json
from pathlib import Path

import numpy as np
from manim import *  # noqa: F403

ROOT = Path(__file__).resolve().parent.parent
TIMINGS = json.loads((ROOT / "build" / "timings.json").read_text())

FONT = "Avenir Next"
MONO = "Menlo"
BG = "#0b0b12"
PANEL = "#15131f"
OBS = "#a882ff"      # Obsidian purple
VIOLET = "#6d3fe0"
SKY = "#60a5fa"      # layer 1 - structure
PINK = "#f472b6"     # layer 2 - visual thinking
GOLD = "#fbbf24"     # layer 3 - AI brain
TEAL = "#2dd4bf"     # layer 4 - automation
CLAW = "#f05a4a"
MUTED = "#8b88a6"

config.background_color = BG


# ---------------------------------------------------------------- helpers
def txt(s, scale=0.5, color=WHITE, bold=False, font=FONT):
    return Text(s, font=font, color=color, weight=BOLD if bold else NORMAL).scale(scale)


def galaxy(n=110, arms=3, seed=3, radius=4.2, color_a=OBS, color_b=SKY):
    rng = np.random.default_rng(seed)
    pts = []
    for i in range(n):
        arm = i % arms
        r = radius * np.sqrt(rng.random()) * 0.92 + 0.35
        ang = arm * TAU / arms + r * 0.85 + rng.normal() * 0.28
        z = rng.normal() * 0.35 * (1.25 - r / radius)
        pts.append(np.array([r * np.cos(ang), r * np.sin(ang), z]))
    dots = VGroup(*[
        Dot3D(p, radius=0.035 + 0.045 * rng.random(), resolution=(5, 5),
              color=interpolate_color(ManimColor(color_a), ManimColor(color_b), rng.random()))
        for p in pts])
    lines, seen = VGroup(), set()
    for i, p in enumerate(pts):
        for j in np.argsort([np.linalg.norm(p - q) for q in pts])[1:3]:
            key = (min(i, j), max(i, j))
            if key not in seen:
                seen.add(key)
                lines.add(Line(p, pts[j], stroke_width=1.2, stroke_opacity=0.45, color=color_a))
    return VGroup(lines, dots), pts


def crystal(size=1.0):
    gem = Octahedron(edge_length=1.5 * size)
    gem.graph.set_opacity(0)  # faces follow graph vertices via updaters: hide, never remove
    for k, f in enumerate(gem.faces):
        f.set_fill([VIOLET, OBS, "#8b5cf6", "#c4b5fd"][k % 4], opacity=0.92)
        f.set_stroke("#e9d5ff", width=1.2, opacity=0.9)
    gem.stretch(1.45, 2)
    return gem


def halo(color=OBS, r=1.2, n=4):
    return VGroup(*[Circle(radius=r * (1 + 0.35 * k), stroke_width=0, fill_color=color,
                           fill_opacity=0.07) for k in range(n)])


def note_card(color=OBS, w=0.55, h=0.7):
    card = Prism(dimensions=[w, h, 0.05])
    card.set_fill(PANEL, opacity=0.95).set_stroke(color, width=1.5)
    lines = VGroup(*[Line(LEFT * w * 0.32, RIGHT * w * (0.32 - 0.12 * (k % 2)),
                          stroke_width=2, color=color, stroke_opacity=0.8)
                     .shift(UP * (h * 0.25 - k * h * 0.17) + OUT * 0.03) for k in range(4)])
    return VGroup(card, lines)


def rough_curve(fn, t_max=TAU, seed=0, color=PINK, width=5):
    rng = np.random.default_rng(seed)
    ph = rng.random(3) * TAU
    def f(t):
        p = np.array(fn(t), dtype=float)
        return p + 0.035 * np.array([np.sin(7 * t + ph[0]), np.sin(5 * t + ph[1]), 0])
    return ParametricFunction(f, t_range=[0, t_max], color=color, stroke_width=width)


# ---------------------------------------------------------------- base
class Base(ThreeDScene):
    def setup(self):
        super().setup()
        t = TIMINGS[self.__class__.__name__]
        self.beats, self.total, self.sfx_log = t["beats"], t["total"], []

    # timing --------------------------------------------------------
    @property
    def now(self):
        return self.renderer.time

    def dur(self, i):
        return self.beats[i]["dur"]

    def at(self, i, offset=0.0):
        target = self.beats[i]["start"] + offset
        if i == 0 and offset == 0:
            target = min(target, 0.2)  # open each scene with motion: visuals lead the voice
        if target > self.now + 1e-3:
            self.wait(target - self.now)
        elif self.now - target > 0.08:
            print(f"[DRIFT] {self.__class__.__name__} beat {i}: +{self.now - target:.2f}s")

    def sfx(self, kind, delay=0.0, gain=1.0):
        self.sfx_log.append([round(self.now + delay, 3), kind, gain])

    # HUD -----------------------------------------------------------
    def hud(self, *mobs):
        self.add_fixed_in_frame_mobjects(*mobs)
        self.remove(*mobs)
        return mobs[0] if len(mobs) == 1 else mobs

    def fo(self, *mobs):
        self.add_fixed_orientation_mobjects(*mobs)
        self.remove(*mobs)
        return mobs[0] if len(mobs) == 1 else mobs

    def counter(self, tracker, fmt, scale=0.5, color=WHITE, place=None, mode="hud"):
        """LaTeX-free animated number. Text is rebuilt each frame, and its new glyphs are
        re-registered with the 3D camera so they stay fixed in frame / orientation."""
        cam = self.camera
        m = txt(fmt(tracker.get_value()), scale, color, True)
        def upd(mob):
            new = txt(fmt(tracker.get_value()), scale, color, True)
            new.move_to(place() if place else mob.get_center())
            mob.become(new)
            for sm in mob.get_family():
                if mode == "hud":
                    cam.fixed_in_frame_mobjects.add(sm)
                else:
                    cam.fixed_orientation_mobjects[sm] = mob.get_center
        m.add_updater(upd)
        return m

    def stars(self, n=220, seed=7):
        rng = np.random.default_rng(seed)
        st = VGroup()
        for _ in range(n):
            v = rng.normal(size=3)
            v = v / np.linalg.norm(v) * rng.uniform(9, 15)
            st.add(Dot(v, radius=rng.uniform(0.008, 0.028), color=WHITE,
                       fill_opacity=rng.uniform(0.25, 0.9)))
        self.add_fixed_orientation_mobjects(*st)
        return st

    def layer_tag(self, n, name, color):
        bar = Rectangle(width=0.07, height=0.78, fill_color=color, fill_opacity=1, stroke_width=0)
        g = VGroup(txt(f"LAYER {n}", 0.3, color, True), txt(name, 0.58, WHITE, True)) \
            .arrange(DOWN, aligned_edge=LEFT, buff=0.08)
        bar.next_to(g, LEFT, buff=0.16)
        return self.hud(VGroup(bar, g).to_corner(UL, buff=0.5))

    def badge(self, name, stat, color, corner=DR):
        box = VGroup(txt(name, 0.5, WHITE, True), txt(stat, 0.34, color)) \
            .arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        bg = RoundedRectangle(corner_radius=0.14, width=box.width + 0.55, height=box.height + 0.4,
                              fill_color=PANEL, fill_opacity=0.88, stroke_color=color, stroke_width=2)
        bg.move_to(box)
        return self.hud(VGroup(bg, box).to_corner(corner, buff=0.5))

    def finish(self, fade=0.6):
        rest = self.total - self.now - fade
        if rest > 0:
            self.wait(rest)
        mobs = [m for m in self.mobjects if isinstance(m, VMobject) and not isinstance(m, ValueTracker)]
        self.play(*[FadeOut(m) for m in mobs], run_time=fade)
        out = ROOT / "build" / "sfx"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{self.__class__.__name__}.json").write_text(json.dumps(self.sfx_log))


LAYER_COL = {1: CLAW, 2: SKY, 3: TEAL, 4: PINK}


def right_of(theta):
    """Screen-right unit vector for a ThreeDCamera theta."""
    return np.array([-np.sin(theta), np.cos(theta), 0])


# ================================================================ S1
class S1Intro(Base):
    def construct(self):
        self.set_camera_orientation(phi=74 * DEGREES, theta=-60 * DEGREES, zoom=0.95)
        stars = self.stars()
        gal, pts = galaxy()
        lines, dots = gal
        self.sfx("riser", gain=0.8)
        self.play(FadeIn(stars, lag_ratio=0.01), run_time=1.1)
        self.begin_ambient_camera_rotation(rate=0.08)

        # b0 - a galaxy of open source ignites
        self.at(0)
        self.sfx("shimmer")
        self.play(LaggedStart(*[FadeIn(d, scale=0.2) for d in dots], lag_ratio=0.02),
                  Create(lines, lag_ratio=0.01), run_time=self.dur(0))

        # b1 - OpenClaw: 0 -> 392K stars in < 11 months, drawn as a 3D star-history curve
        self.at(1)
        th = self.camera.get_theta() + 0.35
        r = right_of(th)
        cap = self.hud(txt("openclaw/openclaw  ·  GitHub stars", 0.42, MUTED).to_edge(UP, buff=0.45))
        f = lambda u: (np.exp(5.2 * u) - 1) / (np.exp(5.2) - 1)  # viral, convex growth
        def P(u):
            return (u - 0.5) * 6.4 * r + OUT * (-1.4 + 3.2 * f(u))
        prog = ValueTracker(0.001)
        curve = always_redraw(lambda: ParametricFunction(P, t_range=[0, prog.get_value()], color=CLAW,
                                                         stroke_width=6))
        base = Line(P(0) + IN * 0.05, P(1) + IN * 0.05 - OUT * (P(1)[2] - P(0)[2]), color=MUTED,
                    stroke_width=1.5)
        head = Dot3D(P(0.001), radius=0.11, color=WHITE, resolution=(8, 8))
        head.add_updater(lambda m: m.move_to(P(prog.get_value())))
        num = self.counter(prog, lambda v: f"{392_366 * f(v):,.0f} ★", 0.55, GOLD,
                           place=lambda: P(prog.get_value()) + OUT * 0.55 + r * -0.3, mode="fo")
        m0 = self.fo(txt("Nov 2025", 0.32, MUTED).move_to(P(0) + IN * 0.45))
        m1 = self.fo(txt("Oct 2026", 0.32, MUTED).move_to(P(1) - OUT * (P(1)[2] - P(0)[2]) + IN * 0.45))
        self.add(prog, curve, head)
        self.add(num)
        self.sfx("riser", gain=0.7)
        self.play(gal.animate.set_opacity(0.15), FadeIn(cap), Create(base), FadeIn(m0), FadeIn(m1),
                  run_time=1.0)
        self.play(prog.animate.set_value(1), run_time=min(6.0, self.dur(1) - 2.0), rate_func=linear)
        self.sfx("pop", gain=0.8)
        self.play(Flash(head.get_center(), color=GOLD, line_length=0.35), run_time=0.7)

        # b2 - every star is a developer
        self.at(2)
        for m in (curve, head, num):
            m.clear_updaters()
        self.play(FadeOut(VGroup(curve, head, base)), FadeOut(VGroup(num, m0, m1, cap)),
                  gal.animate.set_opacity(1), run_time=1.0)
        self.sfx("shimmer", gain=0.6)
        self.play(LaggedStart(*[d.animate.set_color(GOLD) for d in dots], lag_ratio=0.01),
                  run_time=min(2.4, self.dur(2) - 1.1))
        self.play(LaggedStart(*[d.animate.set_color(OBS) for d in dots], lag_ratio=0.01), run_time=0.9)

        # b3 - fly through it
        self.at(3)
        self.sfx("whoosh")
        self.move_camera(phi=58 * DEGREES, zoom=1.9, run_time=self.dur(3) + 0.3,
                         added_anims=[gal.animate.scale(1.3)])

        # b4 - title
        self.at(4)
        gem = crystal(0.9)
        glow = self.fo(halo(OBS, 0.8))
        title = self.hud(VGroup(txt("The GitHub Repos", 1.0, WHITE, True),
                                txt("mandatory in the AI era", 0.6, OBS))
                         .arrange(DOWN, buff=0.22).to_edge(UP, buff=0.6))
        self.sfx("boom")
        self.play(GrowFromCenter(gem), FadeIn(glow), FadeIn(title, shift=DOWN * 0.3), run_time=1.6)
        self.move_camera(phi=64 * DEGREES, zoom=1.1, run_time=max(0.5, min(3.5, self.dur(4) - 1.6)),
                         added_anims=[Rotate(gem, PI, axis=OUT)])
        self.finish()


# ================================================================ S2
TOP10 = [("OpenClaw", 392.4, 2025, 1, True), ("Hermes Agent", 254.9, 2025, 1, False),
         ("opencode", 216.3, 2025, 2, False), ("n8n", 207.9, 2019, 0, False),
         ("markitdown", 190.9, 2024, 0, False), ("Ollama", 183.7, 2023, 3, False),
         ("anthropics/skills", 182.0, 2025, 2, True), ("Dify", 158.8, 2023, 0, False),
         ("Open WebUI", 156.1, 2023, 3, False), ("Claude Code", 152.2, 2025, 2, False)]


class S2Skyline(Base):
    def construct(self):
        self.set_camera_orientation(phi=72 * DEGREES, theta=-100 * DEGREES, zoom=0.8,
                                    frame_center=[0, 0, 1.2])
        self.stars()
        self.begin_ambient_camera_rotation(rate=0.012)

        # b0 - the skyline of giants
        self.at(0)
        cap = self.hud(txt("GitHub stars  ·  Oct 18, 2026", 0.4, MUTED).to_edge(UP, buff=0.45))
        bars, labels, nums = VGroup(), [], []
        for n, (name, k, yr, layer, young) in enumerate(TOP10):
            x = -5.4 + n * 1.2
            h = k / 100 * 1.05
            col = LAYER_COL.get(layer, "#5b4f8a")
            bars.add(Prism(dimensions=[0.75, 0.75, h]).set_fill(col, 0.92).set_stroke(WHITE, 0.4, 0.4)
                     .move_to([x, 0, h / 2]))
            labels.append(txt(name, 0.26, WHITE, True).rotate(30 * DEGREES).move_to([x - 0.2, -1.0, 0]))
            nums.append(txt(f"{k:.0f}K", 0.28, GOLD, True).move_to([x, 0, h + 0.35]))
        self.fo(*labels, *nums)
        self.sfx("riser", gain=0.7)
        self.play(FadeIn(cap),
                  LaggedStart(*[GrowFromPoint(b, b.get_center() + IN * b.depth / 2) for b in bars], lag_ratio=0.1),
                  LaggedStart(*[FadeIn(l) for l in labels], lag_ratio=0.1), run_time=min(4.0, self.dur(0)))
        self.play(LaggedStart(*[FadeIn(m, shift=OUT * 0.2) for m in nums], lag_ratio=0.08), run_time=1.0)

        # b1 - highlights, in narration order
        self.at(1)
        groups = [([0, 1, 2], 0.0), ([3, 7], 0.38), ([5, 8], 0.68)]
        for idx, frac in groups:
            self.at(1, frac * self.dur(1))
            self.sfx("pop", gain=0.6)
            self.play(*[bars[i].animate.set_opacity(1.0 if i in idx else 0.28) for i in range(10)],
                      *[Indicate(bars[i], color=WHITE, scale_factor=1.08) for i in idx], run_time=1.1)
        self.play(*[b.animate.set_opacity(0.92) for b in bars], run_time=0.6)

        # b2 - the dates
        self.at(2)
        years = [txt(str(yr), 0.3, WHITE if yr >= 2024 else MUTED, yr >= 2024)
                 .move_to([-5.4 + n * 1.2, 0, TOP10[n][1] / 100 * 1.05 + 0.75])
                 for n, (_, _, yr, _, _) in enumerate(TOP10)]
        self.fo(*years)
        self.play(*[FadeOut(m) for m in nums], LaggedStart(*[FadeIn(y, shift=DOWN * 0.2) for y in years],
                                                            lag_ratio=0.08), run_time=1.6)
        old = [n for n, t in enumerate(TOP10) if t[2] < 2024]
        self.sfx("chime", gain=0.5)
        self.play(*[bars[n].animate.set_opacity(0.2) for n in old],
                  *[Indicate(bars[n], color=GOLD, scale_factor=1.06) for n, t in enumerate(TOP10) if t[2] >= 2024],
                  run_time=1.6)
        self.at(2, 0.62 * self.dur(2))
        young = [n for n, t in enumerate(TOP10) if t[4]]
        tags = [txt("< 1 year old", 0.28, GOLD, True).move_to([-5.4 + n * 1.2, 0, TOP10[n][1] / 100 * 1.05 + 1.15])
                for n in young]
        self.fo(*tags)
        self.sfx("pop", gain=0.7)
        self.play(*[FadeIn(t, scale=1.3) for t in tags], *[Flash(bars[n].get_top(), color=GOLD) for n in young],
                  run_time=1.0)

        # b3 - four layers
        self.at(3)
        self.stop_ambient_camera_rotation()
        core = Dot3D(ORIGIN, radius=0.2, color=OBS, resolution=(10, 10))
        self.move_camera(phi=64 * DEGREES, theta=-50 * DEGREES, zoom=1.0, frame_center=ORIGIN, run_time=1.0,
                         added_anims=[FadeOut(bars), FadeOut(VGroup(*labels, *years, *tags, cap)),
                                      FadeIn(core, scale=0.3)])
        self.begin_ambient_camera_rotation(rate=0.07)
        shells = VGroup()
        for k, (r, col) in enumerate(zip([1.1, 1.6, 2.1, 2.6], [CLAW, SKY, TEAL, PINK])):
            for a in range(3):
                c = Circle(radius=r, color=col, stroke_width=2.2, stroke_opacity=0.85)
                c.rotate(a * PI / 3 + k * 0.4, axis=UP).rotate(k * 0.5, axis=OUT)
                shells.add(c)
        names = ["Personal agents", "Coding agents", "Local models", "Voice & video"]
        legend = VGroup(*[VGroup(Dot(radius=0.09, color=c), txt(n, 0.42, WHITE, True)).arrange(RIGHT, buff=0.2)
                          for n, c in zip(names, [CLAW, SKY, TEAL, PINK])]).arrange(DOWN, aligned_edge=LEFT, buff=0.28)
        legend.to_edge(RIGHT, buff=0.7)
        self.hud(legend)
        anims = []
        for k, item in enumerate(legend):
            anims.append(AnimationGroup(FadeIn(item, shift=LEFT * 0.3), Create(VGroup(*shells[3 * k:3 * k + 3]))))
            self.sfx("chime", delay=k * 1.2, gain=0.45)
        self.play(LaggedStart(*anims, lag_ratio=0.55), run_time=min(5.5, self.dur(3) - 1.0))
        self.finish()


# ================================================================ S3
class S3Agents(Base):
    def construct(self):
        self.set_camera_orientation(phi=66 * DEGREES, theta=-95 * DEGREES, zoom=0.95)
        self.stars()
        self.begin_ambient_camera_rotation(rate=0.012)

        # b0 - agents that act
        self.at(0)
        tag = self.layer_tag(1, "Personal agents", CLAW)
        agent = Dot3D(ORIGIN, radius=0.5, color=CLAW, resolution=(16, 16))
        glow = self.fo(halo(CLAW, 0.7))
        alab = self.fo(txt("OpenClaw", 0.46, CLAW, True).move_to(OUT * 1.0))
        self.sfx("boom", gain=0.7)
        self.play(FadeIn(tag, shift=RIGHT * 0.3), GrowFromCenter(agent), FadeIn(glow), FadeIn(alab), run_time=1.4)

        # b1 - chat apps -> agent -> tools on your machine
        self.at(1)
        b = self.badge("OpenClaw", "392K ★  ·  self-hosted, any OS", CLAW)
        apps = [("Telegram", "#38bdf8"), ("WhatsApp", "#22c55e"), ("Slack", "#e879f9"), ("Discord", "#818cf8")]
        tools = [("terminal", TEAL), ("browser", SKY), ("files", GOLD)]
        apos = [np.array([-4.3, 0, 1.6 - 1.05 * k]) for k in range(4)]
        tpos = [np.array([4.3, 0, 1.2 - 1.2 * k]) for k in range(3)]
        app_m = VGroup(*[Dot3D(p, radius=0.2, color=c, resolution=(10, 10)) for p, (_, c) in zip(apos, apps)])
        tool_m = VGroup(*[Cube(side_length=0.45, fill_opacity=0.9, fill_color=c, stroke_width=0.6).move_to(p)
                          for p, (_, c) in zip(tpos, tools)])
        app_l = [txt(n, 0.3, c, True).move_to(p + LEFT * 0.0 + OUT * 0.42) for p, (n, c) in zip(apos, apps)]
        tool_l = [txt(n, 0.3, c, True).move_to(p + OUT * 0.5) for p, (n, c) in zip(tpos, tools)]
        machine = Rectangle(width=2.4, height=4.0, fill_color="#14201f", fill_opacity=0.6, stroke_color=TEAL,
                            stroke_width=1.5).rotate(PI / 2, axis=RIGHT).move_to([4.3, 0, 0.0]).set_z_index(-1)
        mlab = self.fo(txt("your machine", 0.3, TEAL).move_to([4.3, 0, 2.35]))
        self.fo(*app_l, *tool_l)
        self.play(FadeIn(b, shift=UP * 0.3), LaggedStart(*[FadeIn(a, scale=0.3) for a in app_m], lag_ratio=0.15),
                  LaggedStart(*[FadeIn(l) for l in app_l], lag_ratio=0.15), run_time=1.4)
        self.play(FadeIn(machine), FadeIn(mlab), LaggedStart(*[FadeIn(t, shift=OUT * 0.3) for t in tool_m], lag_ratio=0.2),
                  LaggedStart(*[FadeIn(l) for l in tool_l], lag_ratio=0.2), run_time=1.3)
        anims = []
        for rep in range(4):
            a = apos[rep % 4]
            t = tpos[rep % 3]
            p1 = VMobject().set_points_smoothly([a, (a + ORIGIN) / 2 + OUT * 0.5, ORIGIN])
            p2 = VMobject().set_points_smoothly([ORIGIN, (t + ORIGIN) / 2 + OUT * 0.5, t])
            d1 = Dot3D(a, radius=0.08, color=apps[rep % 4][1], resolution=(4, 4))
            d2 = Dot3D(ORIGIN, radius=0.08, color=CLAW, resolution=(4, 4))
            anims.append(Succession(FadeIn(d1, run_time=0.1), MoveAlongPath(d1, p1, run_time=1.0),
                                    FadeOut(d1, run_time=0.1), FadeIn(d2, run_time=0.05),
                                    MoveAlongPath(d2, p2, run_time=1.0), FadeOut(d2, run_time=0.1)))
        self.sfx("shimmer", gain=0.6)
        self.play(LaggedStart(*anims, lag_ratio=0.25), Rotate(agent, TAU, axis=OUT),
                  run_time=max(2.5, min(5.5, self.dur(1) - 2.8)))

        # b2 - three names, one rocket
        self.at(2)
        n1 = self.hud(txt("Clawdbot", 0.7, WHITE, True).to_edge(DOWN, buff=0.65))
        n2 = self.hud(txt("Moltbot", 0.7, WHITE, True).to_edge(DOWN, buff=0.65))
        n3 = self.hud(txt("OpenClaw", 0.7, CLAW, True).to_edge(DOWN, buff=0.65))
        self.play(FadeOut(b), FadeIn(n1, shift=UP * 0.2), run_time=0.7)
        self.sfx("pop", gain=0.6)
        self.play(FadeTransform(n1, n2), agent.animate.set_color("#fb923c"), run_time=0.9)
        self.sfx("pop", gain=0.6)
        self.play(FadeTransform(n2, n3), agent.animate.set_color(CLAW), run_time=0.9)
        self.play(Flash(ORIGIN, color=CLAW, line_length=0.5, flash_radius=0.8), run_time=0.8)

        # b3 - Hermes: memory + self-written skills
        self.at(3)
        self.play(FadeOut(VGroup(app_m, tool_m, machine)), FadeOut(VGroup(*app_l, *tool_l, mlab, n3)), run_time=0.8)
        hb = self.badge("Hermes Agent", "Nous Research  ·  255K ★", GOLD)
        hlab = self.fo(txt("Hermes", 0.46, GOLD, True).move_to(OUT * 1.0))
        self.play(agent.animate.set_color(GOLD), FadeTransform(alab, hlab), FadeIn(hb, shift=UP * 0.3), run_time=1.0)
        hp = [np.array([1.5 * np.cos(0.95 * k), 1.5 * np.sin(0.95 * k), -1.4 + 0.42 * k]) for k in range(8)]
        spine = VMobject(color=GOLD, stroke_width=2.5, stroke_opacity=0.7).set_points_smoothly(hp)
        tasks = VGroup(*[Dot3D(p, radius=0.1, color=GOLD, resolution=(6, 6)) for p in hp])
        lib_base = np.array([3.6, 0, -1.4])
        lib_l = self.fo(txt("skills library", 0.3, GOLD, True).move_to(lib_base + OUT * 3.3))
        loop = self.hud(txt("task  →  skill  →  memory", 0.42, WHITE, True).to_edge(DOWN, buff=0.6))
        self.play(Create(spine), FadeIn(lib_l), FadeIn(loop), run_time=1.0)
        step = max(0.35, (self.dur(3) - 2.6) / 8)
        for k, p in enumerate(hp):
            card = note_card(GOLD, 0.6, 0.35).rotate(PI / 2, axis=RIGHT).move_to(p)
            self.sfx("pop", delay=step * 0.5, gain=0.35)
            self.play(FadeIn(tasks[k], scale=0.3), card.animate.move_to(lib_base + OUT * 0.38 * k),
                      run_time=step)
        self.finish()


# ================================================================ S4
class S4Coding(Base):
    def construct(self):
        self.set_camera_orientation(phi=68 * DEGREES, theta=-90 * DEGREES, zoom=0.95)
        self.stars()
        self.begin_ambient_camera_rotation(rate=0.01)

        # b0 - agents in your terminal
        self.at(0)
        tag = self.layer_tag(2, "Coding agents", SKY)
        lines = [txt('$ claude "fix the failing tests"', 0.34, SKY, font=MONO),
                 txt("✓ 3 files changed, tests green", 0.34, WHITE, font=MONO)]
        body = VGroup(*lines).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
        term = RoundedRectangle(corner_radius=0.14, width=body.width + 0.7, height=body.height + 0.75,
                                fill_color="#0d1420", fill_opacity=0.95, stroke_color=SKY, stroke_width=1.8)
        dotsbar = VGroup(*[Dot(radius=0.05, color=c) for c in ["#ef4444", "#f59e0b", "#22c55e"]]).arrange(RIGHT, buff=0.1)
        panel = VGroup(term, body, dotsbar)
        body.move_to(term).shift(DOWN * 0.12)
        dotsbar.move_to(term.get_corner(UL) + RIGHT * 0.35 + DOWN * 0.2)
        panel.move_to(DOWN * 0.3)
        self.hud(panel)
        self.sfx("whoosh")
        self.play(FadeIn(tag, shift=RIGHT * 0.3), FadeIn(term), FadeIn(dotsbar), run_time=0.8)
        for l in lines:
            self.sfx("tick", gain=0.4)
            self.play(AddTextLetterByLetter(l), run_time=min(1.0, (self.dur(0) - 0.8) / 2))

        # b1 - the four agents
        self.at(1)
        self.play(FadeOut(panel), run_time=0.5)
        agents = [("Claude Code", "#e8875b", "152K"), ("Codex", "#10b981", "130K"),
                  ("Gemini CLI", "#4f8ff7", "107K"), ("opencode", "#e5e7eb", "216K")]
        apos = [np.array([-4.2, 0, 1.65 - 1.1 * k]) for k in range(4)]
        am = VGroup(*[Dot3D(p, radius=0.28, color=c, resolution=(12, 12)) for p, (_, c, _) in zip(apos, agents)])
        al = [txt(f"{n}  {s}★", 0.3, c, True).move_to(p + OUT * 0.5) for p, (n, c, s) in zip(apos, agents)]
        self.fo(*al)
        fr = [0.1, 0.34, 0.52, 0.7]
        for k in range(4):
            self.at(1, fr[k] * self.dur(1))
            self.sfx("pop", gain=0.55)
            self.play(FadeIn(am[k], scale=0.3), FadeIn(al[k], shift=RIGHT * 0.2), run_time=0.7)

        # b2 - N x M bridges collapse into one protocol
        self.at(2)
        tools = [("GitHub", "#a3a3a3"), ("Database", TEAL), ("Browser", SKY), ("Slack", "#e879f9")]
        tpos = [np.array([4.2, 0, 1.65 - 1.1 * k]) for k in range(4)]
        tm = VGroup(*[Cube(side_length=0.48, fill_opacity=0.9, fill_color=c, stroke_width=0.6).move_to(p)
                      for p, (_, c) in zip(tpos, tools)])
        tl = [txt(n, 0.3, c, True).move_to(p + OUT * 0.55) for p, (n, c) in zip(tpos, tools)]
        self.fo(*tl)
        self.play(LaggedStart(*[FadeIn(t, shift=LEFT * 0.3) for t in tm], lag_ratio=0.15),
                  LaggedStart(*[FadeIn(l) for l in tl], lag_ratio=0.15), run_time=1.0)
        tangle = VGroup(*[Line(a, t, color=CLAW, stroke_width=2, stroke_opacity=0.75) for a in apos for t in tpos])
        nxm = self.hud(txt("4 agents × 4 tools = 16 custom bridges", 0.44, CLAW, True).to_corner(DL, buff=0.6))
        self.sfx("scribble", gain=0.5)
        self.play(Create(tangle, lag_ratio=0.06), FadeIn(nxm), run_time=1.8)
        self.at(2, 0.48 * self.dur(2))
        hub = VGroup(Circle(radius=0.6, color=SKY, stroke_width=6),
                     Circle(radius=0.42, color=SKY, stroke_width=2, stroke_opacity=0.6)).rotate(PI / 2, axis=RIGHT)
        hcore = Dot3D(ORIGIN, radius=0.16, color=WHITE, resolution=(8, 8))
        hlab = self.fo(txt("MCP", 0.5, SKY, True).move_to(OUT * 0.95))
        clean = VGroup(*[Line(p, ORIGIN, color=SKY, stroke_width=3) for p in apos + tpos])
        npm = self.hud(txt("4 + 4 = 8 connections, through one standard", 0.44, SKY, True).to_corner(DL, buff=0.6))
        mb = self.badge("modelcontextprotocol/servers", "91K ★", SKY)
        self.sfx("boom", gain=0.6)
        self.play(ReplacementTransform(tangle, clean), FadeTransform(nxm, npm), Create(hub), FadeIn(hcore),
                  FadeIn(hlab), FadeIn(mb, shift=UP * 0.3), run_time=1.6)
        packets = []
        for k in range(6):
            a, t = apos[k % 4], tpos[(k * 3) % 4]
            path = VMobject().set_points_as_corners([a, ORIGIN, t])
            d = Dot3D(a, radius=0.08, color=GOLD, resolution=(4, 4))
            packets.append(Succession(FadeIn(d, run_time=0.05), MoveAlongPath(d, path, run_time=1.2),
                                      FadeOut(d, run_time=0.1)))
        self.play(LaggedStart(*packets, lag_ratio=0.2), Rotate(hub, PI, axis=UP),
                  run_time=max(1.0, min(3.2, self.dur(2) * 0.52 - 1.8)))

        # b3 - Agent Skills: markdown know-how for every agent
        self.at(3)
        self.play(FadeOut(mb), FadeOut(npm), run_time=0.4)
        sb = self.badge("anthropics/skills", "182K ★  ·  SKILL.md", GOLD)
        cards = VGroup(*[note_card(GOLD, 0.45, 0.55).rotate(PI / 2, axis=RIGHT).move_to([-1.2 + 0.8 * k, 0, 2.4])
                         for k in range(4)])
        slab = self.fo(txt("SKILL.md", 0.36, GOLD, True).move_to([0, 0, 3.05]))
        self.play(FadeIn(sb, shift=UP * 0.3), LaggedStart(*[FadeIn(c, shift=DOWN * 0.3) for c in cards], lag_ratio=0.1),
                  FadeIn(slab), run_time=1.2)
        self.sfx("whoosh", gain=0.5)
        self.play(LaggedStart(*[c.animate.move_to(apos[k]).scale(0.4) for k, c in enumerate(cards)], lag_ratio=0.15),
                  run_time=1.8)
        self.play(*[Indicate(m, color=GOLD, scale_factor=1.3) for m in am], FadeOut(cards), FadeOut(slab), run_time=1.0)
        self.finish()


# ================================================================ S5
class S5Local(Base):
    def construct(self):
        self.set_camera_orientation(phi=62 * DEGREES, theta=-58 * DEGREES, zoom=1.0)
        self.stars()
        self.begin_ambient_camera_rotation(rate=0.03)
        rng = np.random.default_rng(8)

        # b0 - a weight matrix as a 3D heatmap
        self.at(0)
        tag = self.layer_tag(3, "Local models", TEAL)
        N, S = 6, 0.62
        cols, xy = VGroup(), []
        for i in range(N):
            for j in range(N):
                v = rng.uniform(0.15, 1)
                p = np.array([(i - (N - 1) / 2) * S, (j - (N - 1) / 2) * S, 0])
                xy.append(p)
                cols.add(Prism(dimensions=[0.48, 0.48, 0.2 + 0.9 * v])
                         .set_fill(interpolate_color(ManimColor(SKY), ManimColor(TEAL), v), 0.92)
                         .set_stroke(WHITE, 0.4, 0.35).move_to(p + OUT * (0.1 + 0.45 * v)))
        wlab = self.hud(txt("model weights", 0.38, MUTED).to_edge(DOWN, buff=0.55))
        self.sfx("whoosh")
        self.play(FadeIn(tag, shift=RIGHT * 0.3),
                  LaggedStart(*[GrowFromPoint(c, c.get_center() + IN * c.depth / 2) for c in cols], lag_ratio=0.02),
                  FadeIn(wlab), run_time=min(2.6, self.dur(0) + 0.3))

        # b1 - 70B x 16 bits = 140 GB (does not fit)
        self.at(1)
        box = Prism(dimensions=[4.2, 4.2, 0.9]).set_fill(opacity=0).set_stroke(TEAL, 2.5).move_to(OUT * 0.45)
        blab = self.fo(txt("one workstation GPU", 0.32, TEAL, True).move_to([2.6, -2.6, 0.2]))
        gb = ValueTracker(0)
        eq1 = txt("70B params  ×  16 bits", 0.48, WHITE, True)
        eq = self.hud(eq1.to_corner(UR, buff=0.6))
        gbt = self.counter(gb, lambda v: f"=  {v:,.0f} GB", 0.62, CLAW, place=lambda: eq1.get_bottom() + DOWN * 0.45)
        self.add_fixed_in_frame_mobjects(gbt)
        self.play(FadeOut(wlab), FadeIn(eq), run_time=0.6)
        self.add(gb)
        self.sfx("riser", gain=0.6)
        self.play(*[c.animate.stretch_to_fit_depth(1.6).move_to(xy[k] + OUT * 0.8).set_fill(CLAW, 0.9)
                    for k, c in enumerate(cols)],
                  gb.animate.set_value(140), run_time=min(3.0, self.dur(1) * 0.45))
        self.play(Create(box), FadeIn(blab), run_time=1.0)
        self.sfx("pop", gain=0.6)
        self.play(Wiggle(cols, scale_value=1.04), run_time=1.0)

        # b2 - quantize to 4 bits: about 35 GB, it fits
        self.at(2)
        eq2 = self.hud(txt("quantized to 4 bits", 0.48, TEAL, True).move_to(eq1))
        self.sfx("whoosh", gain=0.6)
        self.play(FadeTransform(eq1, eq2), run_time=0.6)
        self.play(*[c.animate.stretch_to_fit_depth(0.4).move_to(xy[k] + OUT * 0.2).set_fill(TEAL, 0.92)
                    for k, c in enumerate(cols)],
                  gb.animate.set_value(35), run_time=min(2.6, self.dur(2) * 0.4), rate_func=smooth)
        self.sfx("chime", gain=0.6)
        fits = self.hud(txt("✓ it fits", 0.5, TEAL, True).to_edge(DOWN, buff=0.6))
        self.play(box.animate.set_stroke(GOLD, 3.5), FadeIn(fits, shift=UP * 0.2), run_time=0.9)

        # b3 - the local AI stack
        self.at(3)
        gbt.clear_updaters()
        self.play(FadeOut(VGroup(cols, box)), FadeOut(VGroup(eq2, gbt, fits, blab)), run_time=0.8)
        stack = [("llama.cpp", "the engine  ·  132K ★", "#0f766e", 0.0),
                 ("Ollama", "one command  ·  184K ★", "#14b8a6", 0.26),
                 ("Open WebUI", "private chat UI  ·  156K ★", "#5eead4", 0.48),
                 ("vLLM", "production serving  ·  94K ★", SKY, 0.72)]
        for k, (name, sub, col, frac) in enumerate(stack):
            self.at(3, frac * self.dur(3) + 0.9)
            if name == "vLLM":
                slab = Prism(dimensions=[1.2, 1.2, 2.2]).set_fill(col, 0.85).set_stroke(WHITE, 0.6, 0.5) \
                    .move_to([3.1, 0, 0.3])
            else:
                slab = Prism(dimensions=[3.6 - 0.5 * k, 3.6 - 0.5 * k, 0.32]).set_fill(col, 0.88) \
                    .set_stroke(WHITE, 0.6, 0.5).move_to([-0.6, 0, -0.8 + 0.75 * k])
            lab = VGroup(Square(side_length=0.24, fill_color=col, fill_opacity=1, stroke_width=0),
                         VGroup(txt(name, 0.42, WHITE, True), txt(sub, 0.28, "#99f6e4"))
                         .arrange(DOWN, aligned_edge=LEFT, buff=0.05)).arrange(RIGHT, buff=0.2)
            lab.move_to([3.6, -2.9 + 0.95 * k, 0], aligned_edge=LEFT)
            self.hud(lab)
            self.sfx("pop", gain=0.6)
            self.play(FadeIn(slab, shift=IN * 0.6), FadeIn(lab, shift=RIGHT * 0.2), run_time=0.9)
        self.finish()


# ================================================================ S6
class S6VoiceVideo(Base):
    def construct(self):
        self.set_camera_orientation(phi=66 * DEGREES, theta=-92 * DEGREES, zoom=0.95)
        self.stars()
        self.begin_ambient_camera_rotation(rate=0.012)

        # b0 - a living sound wave
        self.at(0)
        tag = self.layer_tag(4, "Voice & video", PINK)
        ph = ValueTracker(0)
        ph.add_updater(lambda m, dt: m.increment_value(3.2 * dt))
        self.add(ph)
        def wave(x0, x1, col, amp=0.9, y=0.0, op=1.0):
            return always_redraw(lambda: ParametricFunction(
                lambda x: np.array([x, y, amp * np.exp(-((x - (x0 + x1) / 2) / ((x1 - x0) / 3.2)) ** 2)
                                    * np.sin(5 * x - ph.get_value()) * (0.6 + 0.4 * np.sin(1.3 * x + ph.get_value() * 0.4))]),
                t_range=[x0, x1], color=col, stroke_width=4, stroke_opacity=op))
        big = VGroup(*[wave(-5.5, 5.5, PINK, 1.1 - 0.25 * k, y=0.5 * k, op=1 - 0.3 * k) for k in range(3)])
        self.sfx("shimmer")
        self.play(FadeIn(tag, shift=RIGHT * 0.3), FadeIn(big), run_time=min(2.0, self.dur(0)))

        # b1 - speech -> text -> speech
        self.at(1)
        self.play(FadeOut(big), run_time=0.5)
        w1 = wave(-6.0, -2.0, SKY, 0.8)
        mid = self.fo(txt('"hello, world"', 0.55, WHITE, True).move_to(ORIGIN))
        b1 = self.badge("Whisper", "speech → text  ·  111K ★", SKY)
        self.play(FadeIn(w1), FadeIn(b1, shift=UP * 0.3), run_time=0.8)
        pk = VGroup(*[Dot3D([-2.0, 0, 0], radius=0.06, color=SKY, resolution=(4, 4)) for _ in range(5)])
        self.sfx("whoosh", gain=0.5)
        self.play(LaggedStart(*[p.animate.move_to([-0.9, 0, 0]).set_opacity(0) for p in pk], lag_ratio=0.15),
                  FadeIn(mid, scale=0.8), run_time=1.3)
        self.at(1, 0.42 * self.dur(1))
        w2 = wave(2.0, 6.0, PINK, 0.8)
        b2 = self.badge("Kokoro · Chatterbox · VibeVoice", "text → speech  ·  open models", PINK)
        self.sfx("chime", gain=0.5)
        self.play(FadeOut(b1), FadeIn(b2, shift=UP * 0.3), FadeIn(w2, shift=RIGHT * 0.4), run_time=1.0)

        # b2 - ComfyUI graph + diffusion: from pure noise to an image, then frames
        self.at(2)
        self.play(FadeOut(VGroup(w1, w2)), FadeOut(mid), FadeOut(b2), run_time=0.6)
        nodes = [("Prompt", -4.2), ("Model", -2.2), ("Sampler", -0.2), ("Video", 1.8)]
        nm = VGroup(*[Prism(dimensions=[1.3, 0.5, 0.5]).set_fill(PANEL, 0.95).set_stroke(PINK, 1.5).move_to([x + 1.2, 0, 2.6])
                      for _, x in nodes])
        nl = [txt(n, 0.28, PINK, True).move_to([x + 1.2, 0, 3.15]) for n, x in nodes]
        wires = VGroup(*[CubicBezier(nm[k].get_center() + RIGHT * 0.65, nm[k].get_center() + RIGHT * 1.0 + IN * 0.3,
                                     nm[k + 1].get_center() + LEFT * 1.0 + IN * 0.3, nm[k + 1].get_center() + LEFT * 0.65,
                                     color=GOLD, stroke_width=2.5) for k in range(3)])
        self.fo(*nl)
        cb = self.badge("ComfyUI", "node-based  ·  138K ★", PINK)
        self.play(FadeIn(cb, shift=UP * 0.3), LaggedStart(*[FadeIn(n, shift=DOWN * 0.2) for n in nm], lag_ratio=0.15),
                  LaggedStart(*[FadeIn(l) for l in nl], lag_ratio=0.15), run_time=1.0)
        self.play(Create(wires, lag_ratio=0.3), run_time=0.8)
        # diffusion
        rng = np.random.default_rng(3)
        M = 150
        tgt = []
        for k in range(M):
            if k < 100:
                u, v = rng.uniform(0, TAU), np.arccos(rng.uniform(-1, 1))
                tgt.append(np.array([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)]) * 0.95)
            else:
                a = rng.uniform(0, TAU)
                tgt.append(rotate_vector(np.array([1.6 * np.cos(a), 1.6 * np.sin(a), 0]), 0.45, RIGHT))
        tgt = [p + np.array([-0.6, 0, -0.6]) for p in tgt]
        noise = [np.array([rng.uniform(-3.2, 2.0), rng.uniform(-1.5, 1.5), rng.uniform(-2.0, 0.8)]) for _ in range(M)]
        s = ValueTracker(0)
        cols = [interpolate_color(ManimColor(PINK), ManimColor(GOLD), rng.random()) for _ in range(M)]
        cloud = VGroup(*[Dot3D(n, radius=0.05, color=c, resolution=(4, 4)) for n, c in zip(noise, cols)])
        for d, a, bpt in zip(cloud, noise, tgt):
            d.add_updater(lambda m, a=a, bpt=bpt: m.move_to(interpolate(a, bpt, s.get_value())))
        steps = self.hud(txt("denoising step by step", 0.4, WHITE, True).to_edge(DOWN, buff=0.6))
        self.add(s)
        self.sfx("riser", gain=0.6)
        self.play(FadeIn(cloud), FadeIn(steps), run_time=0.6)
        for frac in (0.35, 0.65, 0.88, 1.0):
            self.play(s.animate.set_value(frac), run_time=max(0.5, (self.dur(2) - 4.6) / 5), rate_func=smooth)
        for d in cloud:
            d.clear_updaters()
        frames = VGroup(*[Rectangle(width=3.8, height=2.8, stroke_color=PINK, stroke_width=1.5, fill_color=PINK,
                                    fill_opacity=0.04).rotate(PI / 2, axis=RIGHT).move_to([-0.6, 0.6 + 0.7 * k, -0.6])
                          for k in range(4)])
        vb = self.badge("Wan 2.2 · LTX-Video", "open video generation", PINK)
        self.sfx("chime", gain=0.5)
        self.play(FadeOut(cb), FadeIn(vb, shift=UP * 0.3), LaggedStart(*[FadeIn(f) for f in frames], lag_ratio=0.2),
                  Rotate(cloud, PI / 3, axis=OUT, about_point=np.array([-0.6, 0, -0.6])), run_time=1.2)

        # b3 - small GitHub stars, weights on Hugging Face
        self.at(3)
        self.play(FadeOut(VGroup(cloud, frames, nm, wires)), FadeOut(VGroup(*nl, steps)), FadeOut(vb), run_time=0.7)
        data = [("Kokoro", 9.4), ("LTX-Video", 11.1), ("Wan 2.2", 18.0), ("Chatterbox", 27.1)]
        bars, ghosts, labs = VGroup(), VGroup(), []
        for k, (n, v) in enumerate(data):
            x = -2.7 + k * 1.8
            h = v / 100 * 1.05
            bars.add(Prism(dimensions=[0.7, 0.7, h]).set_fill(PINK, 0.92).set_stroke(WHITE, 0.4, 0.4).move_to([x, 0, -1.2 + h / 2]))
            ghosts.add(Prism(dimensions=[0.7, 0.7, 3.0]).set_fill(opacity=0).set_stroke(GOLD, 1.6, 0.8)
                       .move_to([x, 0, -1.2 + 1.5]))
            labs.append(txt(f"{n}  {v:.1f}K★", 0.28, WHITE, True).move_to([x, 0, -1.75]))
        self.fo(*labs)
        hf = self.hud(txt("GitHub stars  +  Hugging Face downloads", 0.42, GOLD, True).to_edge(DOWN, buff=0.6))
        self.play(LaggedStart(*[GrowFromPoint(b, b.get_center() + IN * b.depth / 2) for b in bars], lag_ratio=0.15),
                  LaggedStart(*[FadeIn(l) for l in labs], lag_ratio=0.15), run_time=1.2)
        self.sfx("riser", gain=0.5)
        self.play(LaggedStart(*[Create(g) for g in ghosts], lag_ratio=0.15), FadeIn(hf, shift=UP * 0.2),
                  run_time=min(2.0, max(0.6, self.dur(3) - 1.4)))
        self.finish()


# ================================================================ S7
class S7Stack(Base):
    def construct(self):
        self.set_camera_orientation(phi=68 * DEGREES, theta=-60 * DEGREES, zoom=0.9)
        self.stars()
        self.begin_ambient_camera_rotation(rate=0.08)

        # b0 - core and four orbits
        self.at(0)
        gem = crystal(0.85)
        glow = self.fo(halo(OBS, 0.8))
        specs = [(1.7, 0.35, 0.0, CLAW, ["OpenClaw", "Hermes"]),
                 (2.5, -0.45, 0.9, SKY, ["Claude Code", "Codex", "Gemini CLI", "opencode"]),
                 (3.3, 0.6, 2.0, TEAL, ["llama.cpp", "Ollama", "Open WebUI", "vLLM"]),
                 (4.1, -0.25, 3.0, PINK, ["Whisper", "Kokoro", "VibeVoice", "ComfyUI"])]
        rings, normals = VGroup(), []
        for r, a, bz, col, _ in specs:
            c = Circle(radius=r, color=col, stroke_width=2.2, stroke_opacity=0.8).rotate(a, axis=RIGHT).rotate(bz, axis=OUT)
            rings.add(c)
            normals.append(rotate_vector(rotate_vector(OUT, a, RIGHT), bz, OUT))
        self.sfx("boom", gain=0.6)
        self.play(GrowFromCenter(gem), FadeIn(glow), LaggedStart(*[Create(c) for c in rings], lag_ratio=0.2),
                  run_time=min(2.0, self.dur(0) + 0.4))
        gem.add_updater(lambda m, dt: m.rotate(0.35 * dt, axis=OUT))

        # b1..b4 - repos take their orbits
        legend = VGroup()
        titles = ["PERSONAL AGENTS", "CODING AGENTS  +  MCP · SKILLS", "LOCAL MODELS", "VOICE & VIDEO"]
        for k, (r, a, bz, col, repos) in enumerate(specs):
            self.at(k + 1)
            nodes, labs = VGroup(), []
            for m, name in enumerate(repos):
                p = rings[k].point_from_proportion((m / len(repos) + 0.13 * k) % 1)
                d = Dot3D(p, radius=0.14, color=col, resolution=(8, 8))
                w, nvec = 0.28 - 0.04 * k, normals[k]
                d.add_updater(lambda mob, dt, w=w, nvec=nvec: mob.rotate(w * dt, axis=nvec, about_point=ORIGIN))
                lab = txt(name, 0.28, WHITE, True)
                lab.add_updater(lambda mob, d=d: mob.move_to(d.get_center() + OUT * 0.4))
                nodes.add(d)
                labs.append(lab)
            self.add_fixed_orientation_mobjects(*labs)
            self.remove(*labs)
            line = VGroup(txt(titles[k], 0.27, col, True), txt("  ·  ".join(repos), 0.29, WHITE)) \
                .arrange(DOWN, aligned_edge=LEFT, buff=0.06)
            legend.add(line)
            legend.arrange(DOWN, aligned_edge=LEFT, buff=0.22).to_corner(UL, buff=0.45)
            self.hud(line)
            self.sfx("chime", gain=0.5)
            self.play(LaggedStart(*[FadeIn(d, scale=0.2) for d in nodes], lag_ratio=0.2),
                      LaggedStart(*[FadeIn(l) for l in labs], lag_ratio=0.2),
                      FadeIn(line, shift=RIGHT * 0.2),
                      rings[k].animate.set_stroke(width=3.5, opacity=1), run_time=min(1.6, self.dur(k + 1)))

        # b5 - four layers, all open
        self.at(5)
        big = self.hud(VGroup(txt("4 layers", 0.62, WHITE, True), txt("·", 0.62, MUTED),
                              txt("all open", 0.62, WHITE, True), txt("·", 0.62, MUTED),
                              txt("all on GitHub", 0.62, OBS, True))
                       .arrange(RIGHT, buff=0.25).to_edge(DOWN, buff=0.6))
        self.sfx("boom", gain=0.6)
        self.play(FadeIn(big, shift=UP * 0.2), *[Indicate(r, scale_factor=1.06) for r in rings], run_time=1.6)
        self.move_camera(phi=54 * DEGREES, zoom=1.0, run_time=min(4.0, max(0.5, self.dur(5) - 1.6)))
        self.finish()


# ================================================================ S8
class S8Outro(Base):
    def construct(self):
        self.set_camera_orientation(phi=70 * DEGREES, theta=-40 * DEGREES, zoom=1.0)
        self.stars()
        self.begin_ambient_camera_rotation(rate=0.1)

        # b0 - built with repos from the same galaxy
        self.at(0)
        gal, pts = galaxy(n=120, arms=3, seed=9, radius=4.6, color_a=OBS, color_b=GOLD)
        gem = crystal(0.7)
        self.sfx("shimmer")
        self.play(LaggedStart(*[FadeIn(d, scale=0.2) for d in gal[1]], lag_ratio=0.01),
                  Create(gal[0], lag_ratio=0.005), GrowFromCenter(gem), run_time=3.0)
        made = self.hud(VGroup(txt("This video was built with", 0.36, MUTED),
                               VGroup(txt("Manim", 0.6, WHITE, True), txt("3b1b/manim  ·  95K ★", 0.32, OBS))
                               .arrange(DOWN, buff=0.08),
                               VGroup(txt("Kokoro", 0.6, WHITE, True), txt("hexgrad  ·  82M-param open TTS", 0.32, GOLD))
                               .arrange(DOWN, buff=0.08))
                        .arrange(DOWN, buff=0.3).to_corner(UR, buff=0.6))
        self.sfx("pop", gain=0.6)
        self.play(FadeIn(made, shift=LEFT * 0.3), run_time=1.2)

        # b1 - call to action
        self.at(1)
        self.play(FadeOut(made), run_time=0.6)
        cta = self.hud(VGroup(txt("Pick one layer this week.", 0.7, WHITE, True),
                              txt("Star it  ·  Clone it  ·  Build something", 0.45, GOLD),
                              txt("Never stop learning.", 0.55, OBS)).arrange(DOWN, buff=0.22)
                       .to_edge(DOWN, buff=0.7))
        cta_bg = self.hud(RoundedRectangle(corner_radius=0.2, width=cta.width + 0.9, height=cta.height + 0.6,
                                           fill_color=BG, fill_opacity=0.72, stroke_color=OBS, stroke_width=1.2)
                          .move_to(cta))
        self.sfx("chime")
        self.play(FadeIn(cta_bg), FadeIn(cta, shift=UP * 0.3), gal.animate.scale(1.25).set_opacity(0.6), run_time=1.6)
        self.move_camera(phi=40 * DEGREES, zoom=0.75, run_time=max(0.5, self.dur(1) - 1.0))
        self.finish(fade=1.8)
