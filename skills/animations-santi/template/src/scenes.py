"""Scenes for this video. One Base (ThreeDScene) subclass per entry in script.ORDER.

Pattern per scene: anims = self.open(...) -> self.at(beat) -> animations sized with
self.dur(beat) -> self.sfx(cue) -> self.finish(). Keep the camera moving and land each
visual on its key word. These two demo scenes exercise most of the kit: replace them.
"""
from kit import *  # noqa: F403

DEMO_CODE = """from agents import Agent

agent = Agent(tools=[search])
# one call, many reasoning steps
answer = agent("Plan my trip")
print(answer)"""

DEMO_TERMINAL = """$ ./build.sh
voice    6 beats  21.4 s
render   2 scenes ok
mix      -16.0 LUFS
ALL CHECKS PASSED"""


class S1Hello(Base):
    ACT = 0
    TAG = ("INTRO", "Built from code", GOLD)

    def construct(self):
        anims = self.open(phi=68, theta=-90, zoom=1.0 if not VERTICAL else 0.8, rate=0.03)
        gal, _ = galaxy(n=90)
        lines, dots = gal
        self.sfx("riser", gain=0.6)

        # b0: the galaxy ignites, a crystal rises from its core
        self.at(0)
        self.sfx("shimmer", delay=0.2)
        self.play(*anims, LaggedStart(*[FadeIn(d, scale=0.2) for d in dots], lag_ratio=0.015),
                  Create(lines, lag_ratio=0.01), run_time=min(1.6, self.dur(0) * 0.35))
        gem = crystal(0.7)
        glow = self.fo(halo(PURPLE, 0.7))
        title = self.hud(fit(VGroup(txt("Built from code", 0.9, WHITE, True),
                                    txt("3D  ·  voice  ·  music  ·  SFX", 0.4, GOLD))
                             .arrange(DOWN, buff=0.2)).move_to(UP * 2.1))
        self.sfx("chime")
        self.play(gal.animate.set_opacity(0.35), GrowFromCenter(gem), FadeIn(glow),
                  FadeIn(title, shift=DOWN * 0.3), run_time=min(1.2, self.left(0) * 0.5))

        # b1: sync contract, shown as a caption while the gem turns
        self.at(1)
        self.play(*self.caption("visuals wait for their sentence", TEAL, sub="self.at(beat) locks every block"),
                  Rotate(gem, PI / 2, axis=OUT), run_time=min(1.2, self.dur(1) * 0.4))
        self.play(gal.animate.rotate(0.5, axis=OUT), run_time=self.left(1) * 0.8)

        # b2: a live counter (LaTeX-free) climbs while the camera drifts
        self.at(2)
        pct = ValueTracker(0)
        num = self.counter(pct, lambda v: f"{v:3.0f}% built from code", 0.42, TEAL)
        num.move_to(DOWN * 2.35)
        self.add(num)
        self.play(*self.drop_caption(), run_time=0.3)
        self.play(pct.animate.set_value(100), Rotate(gem, PI, axis=OUT), gal.animate.rotate(0.6, axis=OUT),
                  run_time=min(2.4, self.left(2) * 0.8), rate_func=smooth)
        num.clear_updaters()
        self.sfx("pop")
        self.play(Flash(gem.get_center(), color=GOLD, line_length=0.35), run_time=0.4)
        self.finish(fade=0.5)


class S2Toolkit(Base):
    ACT = 1
    TAG = ("PART 1 · TOOLKIT", "The kit", TEAL)

    def construct(self):
        anims = self.open(phi=64, theta=-90, zoom=0.95, rate=0.015)

        # b0: a code card typed line by line, then one line highlighted
        panel, lines = code_card(DEMO_CODE, "py", 0.3, title="agent.py", color=TEAL, icon=icon_spark(PURPLE, 0.34))
        panel.move_to(LEFT * 3.1 + DOWN * 0.2)
        self.hud(panel)
        self.at(0)
        self.play(*anims, FadeIn(panel[0]), FadeIn(panel[1]), run_time=0.6)
        typed = [ln for ln in lines if len(ln)]
        self.sfx("type")
        per = max(0.12, self.dur(0) * 0.55 / max(1, len(typed)))
        for ln in typed:
            self.play(ShowIncreasingSubsets(ln), run_time=per, rate_func=linear)
        bar = self.hud(code_bar(panel, lines[4], GOLD))
        self.play(FadeIn(bar), run_time=0.3)

        # b1: terminal + browser window with a short chat
        term, tlines = terminal_card(DEMO_TERMINAL, 0.27, title="build")
        term.move_to(RIGHT * 3.3 + UP * 1.0)
        win = ui_window(5.2, 2.7, "agent.example.com", PURPLE)
        win.move_to(RIGHT * 3.3 + DOWN * 1.9)
        cx, cw, ch = window_content(win)  # after move_to: the page area follows the window
        q = chat_bubble("Plan my trip", SKY, 0.22, tail="right").move_to(cx + RIGHT * 1.1 + UP * 0.5)
        a = chat_bubble("Done: 3 steps, 2 tools", GREEN, 0.22, tail="left").move_to(cx + LEFT * 0.9 + DOWN * 0.45)
        self.hud(term, win, q, a)
        self.at(1)
        self.sfx("sweep")
        self.play(FadeIn(term[0]), FadeIn(term[1]), FadeIn(win, shift=UP * 0.2), run_time=0.6)
        self.play(LaggedStart(*[ShowIncreasingSubsets(t) for t in tlines if len(t)], lag_ratio=0.5),
                  run_time=min(1.8, self.dur(1) * 0.4), rate_func=linear)
        self.sfx("click")
        self.play(FadeIn(q, shift=LEFT * 0.2), run_time=0.4)
        self.sfx("success")
        self.play(FadeIn(a, shift=RIGHT * 0.2), run_time=0.4)

        # b2: the HUD clears into a 3D flow: user -> API -> cluster -> database with packets
        user = self.fo(icon_user(PINK, 0.9).move_to([-4.6, 0, 1.0]))
        api = self.fo(icon_api(LIME, 1.0).move_to([-1.6, 0, 1.0]))
        nodes = cluster(5, 0.9, SKY, at=[1.4, 0, 0.05])
        db = db_stack(DDB, 0.45, 0.8, at=[4.4, 0, 0.45])
        loop = loop_ring(0.75, ORANGE, 3, 4).move_to([1.4, 0, 1.7])
        p1, p2, p3 = arc_path([-4.2, 0, 1.0], [-2.0, 0, 1.0], 0.6), arc_path([-1.2, 0, 1.0], [1.0, 0, 0.5], 0.7), \
            arc_path([1.9, 0, 0.5], [4.0, 0, 0.7], 0.6)
        labels = [self.label(t, p, 0.26, c) for t, p, c in (("user", [-4.6, 0, 0.25], PINK), ("API", [-1.6, 0, 0.25], LIME),
                                                            ("cluster", [1.4, 0, -0.75], SKY), ("database", [4.4, 0, -0.25], DDB))]
        grid = floor_grid(12, 6, 1.0)
        self.at(2)
        self.sfx("whoosh")
        hud_out = [FadeOut(m) for m in (panel, bar, term, win, q, a)]
        self.play(*hud_out, FadeIn(grid), FadeIn(user), FadeIn(api), FadeIn(nodes), FadeIn(db), FadeIn(loop),
                  *[FadeIn(l) for l in labels], *self.caption("every mechanism becomes visible", GOLD),
                  run_time=0.9)
        self.sfx("sync", delay=0.6)
        self.play(packets(p1, PINK, n=2, rt=0.7), packets(p2, LIME, n=2, rt=0.7), packets(p3, DDB, n=2, rt=0.7),
                  Rotate(loop, TAU / 3, axis=OUT), run_time=min(2.2, self.left(2) * 0.7))
        self.finish(fade=0.6)
