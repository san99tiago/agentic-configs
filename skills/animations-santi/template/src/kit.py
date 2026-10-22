"""animations-santi kit: palette, icons, code and UI panels, 3D primitives and the beat-synced Base scene.

Import it from the scene files with `from kit import *`. Every scene subclasses Base,
which reads build/timings.json (made by tts.py), locks animations to narration
beats with self.at(i), and logs sound-effect cues with self.sfx() into
build/sfx/<Scene>.json so audio.py can place them on the exact frame.

Conventions used across all scenes (keep them consistent):
- camera: theta ~ -90 deg (screen-x = world-x, screen-up ~ world-z), phi 60-72 deg.
- "standing" objects live in the XZ plane facing the camera: stand(mob).
- text next to 3D objects: self.label(...) / self.fo(...); titles, legends, code, UI: self.hud(...).
- color = meaning: pick one color per idea (chapter, layer, actor) and reuse it in the tag,
  the objects and the legend. Positive/healthy GREEN, risk RED, decisions GOLD.
- no LaTeX anywhere: txt(), mono(), code_card() and Base.counter() cover text and numbers.
"""
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).parent))
from config import FPS, HEIGHT, WIDTH  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TIMINGS_FILE = ROOT / "build" / "timings.json"

# output format: frame height stays 8 units. PREVIEW=1 keeps manim's -ql settings.
if not os.environ.get("PREVIEW"):
    config.pixel_width, config.pixel_height, config.frame_rate = WIDTH, HEIGHT, FPS
config.frame_height = 8.0
config.frame_width = 8.0 * WIDTH / HEIGHT
# parallel renders share media_dir/texts: one process can read another's half-written SVG
# ("ParseError: no element found"), so every process gets its own text cache
_TEXT_DIR = ROOT / "build" / "media" / "texts" / str(os.getpid())
_TEXT_DIR.mkdir(parents=True, exist_ok=True)
config.text_dir = str(_TEXT_DIR)
VERTICAL = HEIGHT > WIDTH

# ---------------------------------------------------------------- palette
_MAC = sys.platform == "darwin"
FONT = os.environ.get("KIT_FONT", "Avenir Next" if _MAC else "DejaVu Sans")
MONO = os.environ.get("KIT_MONO", "Menlo" if _MAC else "DejaVu Sans Mono")
BG = "#070b16"
PANEL = "#111a2b"
PANEL2 = "#0c1322"
INK = "#e6edf7"
MUTED = "#8a96ad"
DIM = "#3b4660"
VIOLET = "#6d3fe0"
PURPLE = "#a882ff"
SKY = "#60a5fa"
BLUE = "#4f7cff"
CYAN = "#22d3ee"
TEAL = "#2dd4bf"
GREEN = "#34d399"    # ok, healthy, success
LIME = "#a3e635"
GOLD = "#fbbf24"     # decisions, strategy, highlights
ORANGE = "#fb923c"
CORAL = "#f05a4a"
RED = "#ef4444"      # risk, failure, drift
PINK = "#f472b6"
MAGENTA = "#e94bd6"
# AWS service accents (optional, for cloud videos)
AWS = "#ff9900"
LAMBDA = AWS
DDB = "#4f7cff"      # DynamoDB
SQSC = "#ff4f9a"     # SQS
EVB = "#e94bd6"      # EventBridge
EKS = "#f59e0b"
config.background_color = BG

ACTS = ["INTRO", "PART 1", "PART 2", "PART 3", "OUTRO"]  # act pills (top-right); edit per video, scenes set ACT = index


# ---------------------------------------------------------------- text
def txt(s, scale=0.5, color=INK, bold=False, font=None):
    """LaTeX-free text (MathTex/Tex/DecimalNumber/Integer need LaTeX: never use them)."""
    return Text(s, font=font or FONT, color=color, weight=BOLD if bold else NORMAL).scale(scale)


def mono(s, scale=0.3, color=INK, bold=False):
    return txt(s, scale, color, bold, font=MONO)


def fit(mob, frac=0.9, hfrac=None):
    """Shrink a HUD group so it never crops (width, and optionally height)."""
    if mob.width > config.frame_width * frac:
        mob.scale_to_fit_width(config.frame_width * frac)
    if hfrac and mob.height > config.frame_height * hfrac:
        mob.scale_to_fit_height(config.frame_height * hfrac)
    return mob


def stand(mob):
    """Rotate a mobject built in the XY plane so it stands in the XZ plane, facing a theta=-90 camera."""
    return mob.rotate(PI / 2, axis=RIGHT)


def right_of(theta):
    """Screen-right unit vector for a ThreeDCamera theta (lay labels/charts facing camera)."""
    return np.array([-np.sin(theta), np.cos(theta), 0])


# ---------------------------------------------------------------- 2D cards and panels (HUD or standing)
def card(title, sub=None, color=SKY, w=None, h=None, ts=0.34, ss=0.22, fill=PANEL, op=0.94,
         stroke=2.2, mono_sub=False, title_color=INK, radius=0.12):
    """Rounded card with a bold title and an optional subtitle line(s)."""
    t = txt(title, ts, title_color, True)
    items = [t]
    if sub:
        for line in sub.split("\n"):
            items.append(mono(line, ss, color) if mono_sub else txt(line, ss, color))
    body = VGroup(*items).arrange(DOWN, buff=0.08)
    W = w or body.width + 0.45
    H = h or body.height + 0.32
    if body.width > W - 0.2:
        body.scale_to_fit_width(W - 0.2)
    bg = RoundedRectangle(corner_radius=radius, width=W, height=H, fill_color=fill, fill_opacity=op,
                          stroke_color=color, stroke_width=stroke)
    body.move_to(bg)
    return VGroup(bg, body)


def code_panel(lines, color=SKY, scale=0.28, title=None, w=None, fill=PANEL2, colors=None, lw=None):
    """Plain monospace panel; `colors` maps line index -> color. For real code prefer code_card()."""
    rows = [mono(l, scale, (colors or {}).get(i, INK)) for i, l in enumerate(lines)]
    body = VGroup(*rows).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
    parts = []
    if title:
        tt = txt(title, scale * 1.05, color, True)
        parts.append(tt)
    stack = VGroup(*parts, body).arrange(DOWN, aligned_edge=LEFT, buff=0.16)
    W = w or stack.width + 0.5
    bg = RoundedRectangle(corner_radius=0.12, width=W, height=stack.height + 0.4, fill_color=fill,
                          fill_opacity=0.95, stroke_color=color, stroke_width=1.8)
    stack.move_to(bg).align_to(bg, LEFT).shift(RIGHT * 0.25)
    return VGroup(bg, stack)


def table_panel(header, rows, color=SKY, scale=0.25, col_w=None, fill=PANEL2, row_colors=None):
    """Simple grid table (HUD). header: list[str], rows: list[list[str]]."""
    ncol = len(header)
    cells = [[txt(h, scale * 1.02, color, True) for h in header]]
    for r_i, r in enumerate(rows):
        c = (row_colors or {}).get(r_i, INK)
        cells.append([txt(v, scale, c) for v in r])
    widths = col_w or [max(cells[r][c].width for r in range(len(cells))) + 0.35 for c in range(ncol)]
    rh = max(m.height for row in cells for m in row) + 0.16
    g = VGroup()
    for r, row in enumerate(cells):
        x = 0
        for c, m in enumerate(row):
            m.move_to([x + 0.12, -r * rh, 0], aligned_edge=LEFT)
            x += widths[c]
            g.add(m)
    lines = VGroup(*[Line([0, -(r + 0.5) * rh, 0], [sum(widths), -(r + 0.5) * rh, 0], stroke_width=1,
                          color=color, stroke_opacity=0.35) for r in range(len(cells) - 1)])
    grid = VGroup(g, lines)
    bg = RoundedRectangle(corner_radius=0.12, width=sum(widths) + 0.3, height=len(cells) * rh + 0.3,
                          fill_color=fill, fill_opacity=0.95, stroke_color=color, stroke_width=1.6)
    grid.move_to(bg)
    return VGroup(bg, grid)


def pill(s, color=GOLD, scale=0.26, fill=None, solid=False):
    t = txt(s, scale, BG if solid else color, True)
    bg = RoundedRectangle(corner_radius=0.16, width=t.width + 0.36, height=t.height + 0.2,
                          fill_color=color if solid else (fill or PANEL), fill_opacity=0.95 if solid else 0.85,
                          stroke_color=color, stroke_width=1.6)
    t.move_to(bg)
    return VGroup(bg, t)


def stamp(s, color=RED, scale=0.5, angle=-12):
    t = txt(s, scale, color, True)
    box = Rectangle(width=t.width + 0.4, height=t.height + 0.26, stroke_color=color, stroke_width=4,
                    fill_opacity=0)
    t.move_to(box)
    return VGroup(box, t).rotate(angle * DEGREES)


def arrow2d(a, b, color=INK, w=3, tip=0.16):
    return Arrow(a, b, buff=0.05, color=color, stroke_width=w, max_tip_length_to_length_ratio=0.2,
                 tip_length=tip)


# ---------------------------------------------------------------- code with syntax colors
CODE_KEY, CODE_STR, CODE_NUM, CODE_KW, CODE_FN, CODE_CMT, CODE_TYPE = SKY, "#fcd34d", ORANGE, PURPLE, TEAL, MUTED, CYAN
_TS_KW = {"import", "from", "const", "let", "var", "await", "async", "export", "default", "return", "new",
          "function", "if", "else", "for", "while", "type", "interface", "extends", "class", "true", "false", "null"}
_PY_KW = {"from", "import", "def", "class", "return", "if", "elif", "else", "for", "in", "while", "with", "as",
          "async", "await", "and", "or", "not", "lambda", "try", "except", "finally", "raise", "pass", "yield",
          "is", "None", "True", "False", "self"}


def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _span(t, c):
    return f'<span foreground="{c}">{_esc(t)}</span>' if t else ""


def _yaml_markup(line):
    if line.lstrip().startswith("#"):
        return _span(line, CODE_CMT)
    body, cmt = line, ""
    m = re.search(r"\s+#\s", line)
    if m:
        body, cmt = line[:m.start()], line[m.start():]
    lead = re.match(r"^(\s*)(- )?", body)
    out = _esc(lead.group(1)) + (_span("- ", MUTED) if lead.group(2) else "")
    rest = body[lead.end():]
    km = re.match(r"^([^\s:'\"][^:]*?):(\s|$)", rest)
    if km and "${{" not in km.group(1):
        out += _span(km.group(1) + ":", CODE_KEY)
        rest = rest[km.end(1) + 1:]
    vs = rest.strip()
    if vs:
        if "${{" in vs or vs.startswith(("'", '"')):
            col = CODE_STR
        elif re.fullmatch(r"-?\d+(\.\d+)?|true|false|null", vs):
            col = CODE_NUM
        elif vs in ("|", ">"):
            col = MUTED
        else:
            col = INK
        out += _span(rest, col)
    return out + _span(cmt, CODE_CMT)


def _token_markup(line, keywords, comment):
    """Shared tokenizer for TypeScript/JavaScript and Python lines."""
    if line.lstrip().startswith(comment):
        return _span(line, CODE_CMT)
    out, pos = "", 0
    rx = (r"('[^']*'|\"[^\"]*\"|`[^`]*`)|(" + re.escape(comment) + r".*$)|(@\w+(?:\.\w+)*)|(\b\d[\d_.]*\b)"
          r"|(\b[A-Za-z_]\w*\b)(\s*\()?")
    for m in re.finditer(rx, line):
        out += _esc(line[pos:m.start()])
        if m.group(1):
            out += _span(m.group(1), CODE_STR)
        elif m.group(2):
            out += _span(m.group(2), CODE_CMT)
        elif m.group(3):
            out += _span(m.group(3), CODE_TYPE)
        elif m.group(4):
            out += _span(m.group(4), CODE_NUM)
        else:
            w, call = m.group(5), m.group(6)
            if w in keywords:
                out += _span(w, CODE_KW)
            elif call:
                out += _span(w, CODE_FN)
            elif w[:1].isupper():
                out += _span(w, CODE_TYPE)
            else:
                out += _esc(w)
            out += _esc(call or "")
        pos = m.end()
    return out + _esc(line[pos:])


def _ts_markup(line):
    return _token_markup(line, _TS_KW, "//")


def _py_markup(line):
    return _token_markup(line, _PY_KW, "#")


def _json_markup(line):
    out, pos = "", 0
    for m in re.finditer(r'("(?:[^"\\]|\\.)*")(\s*:)?|(-?\b\d+(?:\.\d+)?\b|\btrue\b|\bfalse\b|\bnull\b)', line):
        out += _span(line[pos:m.start()], MUTED)
        if m.group(1):
            out += _span(m.group(1), CODE_KEY if m.group(2) else CODE_STR) + _span(m.group(2) or "", MUTED)
        else:
            out += _span(m.group(3), CODE_NUM)
        pos = m.end()
    return out + _span(line[pos:], MUTED)


def _sh_markup(line):
    if line.lstrip().startswith("#"):
        return _span(line, CODE_CMT)
    if line.startswith("$ "):
        return _span("$ ", GREEN) + _esc(line[2:])
    return _span(line, MUTED)


_MARKUP = {"yaml": _yaml_markup, "ts": _ts_markup, "js": _ts_markup, "py": _py_markup, "python": _py_markup,
           "json": _json_markup, "sh": _sh_markup, "bash": _sh_markup}


class NoWrapMarkupText(MarkupText):
    """MarkupText without Manim's hard-coded pango_width=500, which silently wraps lines longer than about
    62 monospace characters. Same glyphs, same indentation, one row per source line (Manim 0.19)."""

    def _text2svg(self, color):
        from manim.mobject.text.text_mobject import START_X, START_Y, TEXT2SVG_ADJUSTMENT_FACTOR
        from manimpango import MarkupUtils
        color = ManimColor(color)
        size = self._font_size / TEXT2SVG_ADJUSTMENT_FACTOR
        line_spacing = self.line_spacing / TEXT2SVG_ADJUSTMENT_FACTOR
        dir_name = config.get_dir("text_dir")
        dir_name.mkdir(parents=True, exist_ok=True)
        file_name = dir_name / (self._text2hash(color) + "_nowrap.svg")
        if file_name.exists():
            return str(file_name.resolve())
        final_text = f'<span foreground="{color.to_hex()}">{self.text}</span>' if color is not None else self.text
        return MarkupUtils.text2svg(final_text, self.font, self.slant, self.weight, size, line_spacing,
                                    self.disable_ligatures, str(file_name.resolve()), START_X, START_Y,
                                    6000, 4000, justify=self.justify, pango_width=None)


def code_lines(src, lang="py", scale=0.26, color=INK, line_spacing=0.75):
    """Syntax-colored monospace block that keeps indentation. Returns (text, lines) where lines[i] is a
    VGroup of the glyphs of source line i (type it, highlight it or dim it). lang: py, ts, js, yaml, json, sh."""
    raw = src.strip("\n").split("\n")
    mk = _MARKUP.get(lang, _esc)
    # Pango lays out the whole block, so indentation survives: whitespace glyphs are dropped, positions kept.
    markup = "\n".join(mk(l) if l.strip() else " " for l in raw)
    t = NoWrapMarkupText(markup, font=MONO, color=color, line_spacing=line_spacing).scale(scale)
    counts = [sum(1 for ch in l if not ch.isspace()) for l in raw]
    lines, i = [], 0
    if len(t.submobjects) == sum(counts):
        for n in counts:
            lines.append(VGroup(*t.submobjects[i:i + n]))
            i += n
    else:  # glyph count mismatch: fall back to one group for the whole block
        lines = [VGroup(*t.submobjects)] + [VGroup() for _ in raw[1:]]
    return t, lines


def code_card(src, lang="py", scale=0.26, title=None, color=TEAL, w=None, fill=PANEL2, icon=None):
    """Editor panel: rounded background + optional title row (icon + file name) + colored code.
    Returns (panel VGroup(bg, header, text), lines). Register the panel with self.hud(panel) before animating."""
    t, lines = code_lines(src, lang, scale)
    parts = []
    if title:
        head = VGroup(*([icon] if icon is not None else []), mono(title, scale * 0.95, color, True))
        head.arrange(RIGHT, buff=0.12)
        parts.append(head)
    stack = VGroup(*parts, t).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
    W = w or stack.width + 0.55
    bg = RoundedRectangle(corner_radius=0.12, width=W, height=stack.height + 0.42, fill_color=fill,
                          fill_opacity=0.96, stroke_color=color, stroke_width=1.8)
    stack.move_to(bg).align_to(bg, LEFT).shift(RIGHT * 0.27)
    header = parts[0] if parts else VGroup()
    if title:
        sep = Line(bg.get_left() + RIGHT * 0.12, bg.get_right() + LEFT * 0.12, color=color, stroke_width=1,
                   stroke_opacity=0.35).next_to(header, DOWN, buff=0.1).set_x(bg.get_x())
        header = VGroup(header, sep)
    return VGroup(bg, header, t), lines


def terminal_card(src, scale=0.26, title="terminal", w=None, color=GREEN):
    """Terminal window: dots + title bar + shell-colored lines ($ commands in green). Returns (panel, lines)."""
    t, lines = code_lines(src, "sh", scale)
    W = w or t.width + 0.6
    bar_h = 0.3
    bg = RoundedRectangle(corner_radius=0.12, width=W, height=t.height + 0.5 + bar_h, fill_color="#05080f",
                          fill_opacity=0.97, stroke_color=color, stroke_width=1.6)
    bar = Rectangle(width=W - 0.04, height=bar_h, fill_color=PANEL, fill_opacity=1, stroke_width=0)
    bar.align_to(bg, UP).shift(DOWN * 0.02)
    dots = VGroup(*[Circle(radius=0.05, fill_color=c, fill_opacity=1, stroke_width=0)
                    for c in ("#ff5f57", "#febc2e", "#28c840")]).arrange(RIGHT, buff=0.07)
    dots.move_to(bar).align_to(bar, LEFT).shift(RIGHT * 0.16)
    tt = mono(title, 0.15, MUTED).move_to(bar)
    t.next_to(bar, DOWN, buff=0.18).align_to(bg, LEFT).shift(RIGHT * 0.28)
    return VGroup(bg, VGroup(bar, dots, tt), t), lines


def line_box(line, color=GOLD, pad=0.06, op=0.14):
    """Highlight box around one code line (register it like the panel: self.hud(...))."""
    return SurroundingRectangle(line, color=color, buff=pad, corner_radius=0.05, stroke_width=1.6,
                                fill_color=color, fill_opacity=op)


def code_bar(panel, lines, color=GOLD, op=0.16, pad=0.05):
    """Editor-style highlight bar across the full width of a code_card panel for one line or several lines."""
    g = VGroup(*lines) if isinstance(lines, (list, tuple)) else lines
    bg = panel[0]
    bar = RoundedRectangle(corner_radius=0.05, width=bg.width - 0.16, height=g.height + 2 * pad + 0.04,
                           fill_color=color, fill_opacity=op, stroke_color=color, stroke_width=1.2, stroke_opacity=0.7)
    return bar.move_to([bg.get_x(), g.get_y(), 0])


# ---------------------------------------------------------------- UI mockups
def ui_window(w=6.0, h=3.6, url="app.example.com", color=SKY, fill=PANEL2):
    """Stylized browser window. Returns VGroup(frame, bar, dots, url_pill); `.content` = (center, width, height)."""
    frame = RoundedRectangle(corner_radius=0.14, width=w, height=h, fill_color=fill, fill_opacity=0.97,
                             stroke_color=color, stroke_width=2)
    bar = Rectangle(width=w - 0.04, height=0.34, fill_color=PANEL, fill_opacity=1, stroke_width=0)
    bar.align_to(frame, UP).shift(DOWN * 0.02)
    dots = VGroup(*[Circle(radius=0.055, fill_color=c, fill_opacity=1, stroke_width=0)
                    for c in ("#ff5f57", "#febc2e", "#28c840")]).arrange(RIGHT, buff=0.08)
    dots.move_to(bar).align_to(bar, LEFT).shift(RIGHT * 0.18)
    up = mono(url, 0.15, MUTED)
    pill_ = RoundedRectangle(corner_radius=0.08, width=max(w * 0.42, up.width + 0.4), height=0.2, fill_color=BG,
                             fill_opacity=1, stroke_width=0).move_to(bar)
    up.move_to(pill_)
    g = VGroup(frame, bar, dots, VGroup(pill_, up))
    g.content = window_content(g)  # snapshot at creation: call window_content(g) again after moving the window
    return g


def window_content(win):
    """(center, width, height) of the page area of a ui_window, computed from its current position."""
    frame = win[0]
    return frame.get_center() + DOWN * 0.17, frame.width - 0.2, frame.height - 0.5


def app_shell(w=7.4, h=4.3, brand="my-app", active="Home", items=None, url="app.example.com", title=None, color=SKY):
    """Generic web app: browser window + left sidebar (active item lit) + optional page title.
    Returns (shell VGroup, content) where content = (center, width, height) of the page area."""
    win = ui_window(w, h, url, color)
    cx, cw, ch = window_content(win)
    sb_w = 1.45
    side = Rectangle(width=sb_w, height=ch, fill_color=BG, fill_opacity=0.9, stroke_width=0)
    side.move_to(cx).align_to(win[0], LEFT).shift(RIGHT * 0.1)
    logo = VGroup(RoundedRectangle(corner_radius=0.05, width=0.22, height=0.22, fill_color=color, fill_opacity=1,
                                   stroke_width=0), txt(brand, 0.2, INK, True)).arrange(RIGHT, buff=0.08)
    logo.move_to(side).align_to(side, UP).shift(DOWN * 0.22)
    rows = VGroup()
    its = items or ["Home", "Projects", "Docs", "Search", "Settings"]
    rh = min(0.26, (ch - 0.75) / len(its) - 0.04)  # rows always fit inside the window
    for it in its:
        on = it == active
        t = txt(it, min(0.17, rh * 0.62), color if on else MUTED, on)
        hl = RoundedRectangle(corner_radius=0.05, width=sb_w - 0.16, height=rh, fill_color=color,
                              fill_opacity=0.16 if on else 0, stroke_width=0)
        t.move_to(hl).align_to(hl, LEFT).shift(RIGHT * 0.14)
        rows.add(VGroup(hl, t))
    rows.arrange(DOWN, buff=0.04).next_to(logo, DOWN, buff=0.2).align_to(side, LEFT).shift(RIGHT * 0.08)
    shell = VGroup(win, side, logo, rows)
    pc = np.array([side.get_right()[0] + (win[0].get_right()[0] - side.get_right()[0]) / 2, cx[1], 0])
    pw = win[0].get_right()[0] - side.get_right()[0] - 0.2
    if title:
        tt = txt(title, 0.28, INK, True).move_to(pc).align_to(side, UP).shift(DOWN * 0.12)
        tt.align_to(side.get_right() + RIGHT * 0.2, LEFT)
        shell.add(tt)
    return shell, (pc, pw, ch)


def tab_row(names, active=None, color=SKY, scale=0.2, gap=0.34):
    """Page tabs (Overview, Logs, Docs ...). Returns VGroup of VGroup(label, underline)."""
    row = VGroup()
    for nm in names:
        on = nm == active
        t = txt(nm, scale, INK if on else MUTED, on)
        ul = Line(t.get_corner(DL) + DOWN * 0.08, t.get_corner(DR) + DOWN * 0.08, color=color,
                  stroke_width=3, stroke_opacity=1 if on else 0)
        row.add(VGroup(t, ul))
    return row.arrange(RIGHT, buff=gap, aligned_edge=DOWN)


def form_field(label, value="", w=3.2, color=PURPLE, scale=0.2, picker=None):
    """Form field: label + input box (+ optional tag on the right, for example a picker name)."""
    lab = txt(label, scale * 0.9, MUTED, True)
    box = RoundedRectangle(corner_radius=0.06, width=w, height=scale * 1.9, fill_color=BG, fill_opacity=0.9,
                           stroke_color=color, stroke_width=1.3)
    val = mono(value or "x", scale, INK).move_to(box).align_to(box, LEFT).shift(RIGHT * 0.14)
    if not value:  # empty field: keep a typed-later placeholder with real points (a bare space has none)
        val.set_opacity(0)
    g = VGroup(lab, VGroup(box, val)).arrange(DOWN, aligned_edge=LEFT, buff=0.06)
    if picker:
        g.add(pill(picker, color, scale * 0.72).next_to(box, RIGHT, buff=0.1))
    return g


def chat_bubble(s, color=SKY, scale=0.24, tail="left"):
    """Chat message bubble with a small tail (user questions, agent answers)."""
    t = txt(s, scale, INK, True)
    bg = RoundedRectangle(corner_radius=0.14, width=t.width + 0.4, height=t.height + 0.26, fill_color=PANEL,
                          fill_opacity=0.95, stroke_color=color, stroke_width=1.6)
    if tail == "left":
        p1 = bg.get_corner(DL) + RIGHT * 0.24 + UP * 0.03
        p2, p3 = p1 + RIGHT * 0.24, p1 + DOWN * 0.2 + LEFT * 0.1
    else:
        p1 = bg.get_corner(DR) + LEFT * 0.24 + UP * 0.03
        p2, p3 = p1 + LEFT * 0.24, p1 + DOWN * 0.2 + RIGHT * 0.1
    tl = Polygon(p1, p2, p3, fill_color=PANEL, fill_opacity=0.95, stroke_color=color, stroke_width=1.6)
    return VGroup(tl, bg, t.move_to(bg))


# ---------------------------------------------------------------- icons (2D, centered, about s units tall)
# Use them on the HUD, camera-facing next to 3D objects (self.fo), or standing in 3D (stand(icon)).
# Neutral shapes only: never reproduce real product logos.
def icon_user(color=PINK, s=1.0):
    head = Circle(radius=0.17 * s, fill_color=color, fill_opacity=1, stroke_width=0).shift(UP * 0.17 * s)
    body = Sector(radius=0.3 * s, start_angle=0, angle=PI, fill_color=color, fill_opacity=1,
                  stroke_width=0).shift(DOWN * 0.34 * s)
    return VGroup(head, body)


def icon_group(color=PINK, s=1.0):
    side = [icon_user(color, 0.75 * s).set_opacity(0.55).shift(v * s)
            for v in (LEFT * 0.3 + UP * 0.04, RIGHT * 0.3 + UP * 0.04)]
    return VGroup(*side, icon_user(color, s).shift(DOWN * 0.04 * s))


def icon_doc(color=SKY, s=1.0):
    w, h, f = 0.56 * s, 0.74 * s, 0.16 * s
    page = Polygon([-w / 2, h / 2, 0], [w / 2 - f, h / 2, 0], [w / 2, h / 2 - f, 0], [w / 2, -h / 2, 0],
                   [-w / 2, -h / 2, 0], fill_color=PANEL, fill_opacity=0.95, stroke_color=color, stroke_width=2.4)
    fold = Polygon([w / 2 - f, h / 2, 0], [w / 2 - f, h / 2 - f, 0], [w / 2, h / 2 - f, 0], fill_color=color,
                   fill_opacity=0.9, stroke_width=0)
    lines = VGroup(*[Line([-w / 2 + 0.1 * s, y, 0], [w / 2 - (0.24 if k == 0 else 0.1) * s, y, 0], color=color,
                          stroke_width=2.2) for k, y in enumerate(np.linspace(0.16, -0.24, 4) * s)])
    return VGroup(page, fold, lines)


def icon_search(color=MAGENTA, s=1.0):
    ring = Circle(radius=0.2 * s, stroke_color=color, stroke_width=5 * s ** 0.5, fill_color=PANEL, fill_opacity=0.6)
    ring.shift(UP * 0.07 * s + LEFT * 0.07 * s)
    handle = Line(ring.get_center() + np.array([0.15, -0.15, 0]) * s,
                  ring.get_center() + np.array([0.37, -0.37, 0]) * s, color=color, stroke_width=7 * s ** 0.5)
    return VGroup(ring, handle)


def icon_gear(color=MUTED, s=1.0, teeth=8):
    r1, r2, pts = 0.42 * s, 0.31 * s, []
    w = TAU / teeth
    for k in range(teeth):
        a = w * k
        for frac, r in ((0.0, r2), (0.14, r1), (0.36, r1), (0.5, r2)):
            pts.append([r * np.cos(a + frac * w), r * np.sin(a + frac * w), 0])
    gear = Polygon(*pts, fill_color=color, fill_opacity=0.95, stroke_color=WHITE, stroke_width=1, stroke_opacity=0.4)
    hole = Circle(radius=0.12 * s, fill_color=BG, fill_opacity=1, stroke_width=0)
    return VGroup(gear, hole)


def icon_git(color=CORAL, s=1.0):
    a, b, c = np.array([-0.16, -0.32, 0]) * s, np.array([-0.16, 0.32, 0]) * s, np.array([0.2, 0.12, 0]) * s
    trunk = Line(a, b, color=color, stroke_width=5 * s ** 0.5)
    branch = CubicBezier(np.array([-0.16, -0.1, 0]) * s, np.array([-0.16, 0.05, 0]) * s,
                         np.array([0.2, -0.05, 0]) * s, c, color=color, stroke_width=5 * s ** 0.5)
    dots = VGroup(*[Circle(radius=0.085 * s, fill_color=BG, fill_opacity=1, stroke_color=color,
                           stroke_width=4 * s ** 0.5).move_to(p) for p in (a, b, c)])
    return VGroup(trunk, branch, dots)


def icon_repo(color=CORAL, s=1.0, name=None):
    """A Git repository: folder-like card with the branch mark (optional name under it)."""
    body = RoundedRectangle(corner_radius=0.07 * s, width=0.8 * s, height=0.62 * s, fill_color=PANEL,
                            fill_opacity=0.95, stroke_color=color, stroke_width=2.4)
    tab = RoundedRectangle(corner_radius=0.04 * s, width=0.32 * s, height=0.14 * s, fill_color=color,
                           fill_opacity=0.9, stroke_width=0).move_to(body.get_corner(UL) + np.array([0.2, 0.03, 0]) * s)
    g = VGroup(tab, body, icon_git(color, 0.62 * s).move_to(body))
    if name:
        g.add(mono(name, 0.16 * s, INK).next_to(body, DOWN, buff=0.08 * s))
    return g


def icon_cloud(color=AWS, s=1.0):
    parts = [Circle(radius=0.2 * s).shift(np.array([-0.24, -0.04, 0]) * s),
             Circle(radius=0.28 * s).shift(np.array([0.02, 0.08, 0]) * s),
             Circle(radius=0.19 * s).shift(np.array([0.3, -0.06, 0]) * s),
             RoundedRectangle(corner_radius=0.14 * s, width=0.95 * s, height=0.28 * s).shift(DOWN * 0.11 * s)]
    cl = Union(*parts)
    cl.set_fill(color, 0.9).set_stroke(WHITE, 1, 0.4)
    return VGroup(cl)


def icon_lock(color=CORAL, s=1.0, open_=False):
    body = RoundedRectangle(corner_radius=0.06 * s, width=0.56 * s, height=0.44 * s, fill_color=color,
                            fill_opacity=1, stroke_width=0).shift(DOWN * 0.12 * s)
    sh = Arc(radius=0.17 * s, start_angle=0, angle=PI, color=color, stroke_width=7 * s ** 0.5)
    sh.move_to(body.get_top() + UP * 0.13 * s + (RIGHT * 0.13 * s if open_ else ORIGIN))
    if open_:
        sh.shift(UP * 0.08 * s)
    hole = VGroup(Circle(radius=0.055 * s, fill_color=BG, fill_opacity=1, stroke_width=0).move_to(body).shift(UP * 0.03 * s),
                  Rectangle(width=0.04 * s, height=0.11 * s, fill_color=BG, fill_opacity=1, stroke_width=0)
                  .move_to(body).shift(DOWN * 0.05 * s))
    return VGroup(sh, body, hole)


def icon_plugin(color=CYAN, s=1.0):
    """Puzzle piece: extensions, plugins, integrations."""
    sq = Square(side_length=0.56 * s)
    knob_t = Circle(radius=0.11 * s).shift(UP * 0.3 * s)
    knob_r = Circle(radius=0.11 * s).shift(RIGHT * 0.3 * s)
    notch = Circle(radius=0.11 * s).shift(LEFT * 0.28 * s)
    pc = Difference(Union(sq, knob_t, knob_r), notch)
    pc.set_fill(color, 0.95).set_stroke(WHITE, 1.2, 0.5)
    return VGroup(pc)


def icon_api(color=LIME, s=1.0):
    hexa = RegularPolygon(n=6, fill_color=color, fill_opacity=0.18, stroke_color=color, stroke_width=3).scale(0.42 * s)
    return VGroup(hexa, mono("{ }", 0.3 * s, color, True))


def icon_db(color=BLUE, s=1.0):
    w, h = 0.56 * s, 0.6 * s
    side = Rectangle(width=w, height=h, fill_color=color, fill_opacity=0.85, stroke_width=0)
    bot = Ellipse(width=w, height=0.2 * s, fill_color=color, fill_opacity=0.85, stroke_width=0).shift(DOWN * h / 2)
    top = Ellipse(width=w, height=0.2 * s, fill_color=interpolate_color(ManimColor(color), ManimColor(WHITE), 0.35),
                  fill_opacity=1, stroke_color=WHITE, stroke_width=1, stroke_opacity=0.5).shift(UP * h / 2)
    rim = Arc(radius=1, start_angle=PI, angle=PI, color=WHITE, stroke_width=1.2, stroke_opacity=0.45)
    rim.stretch_to_fit_width(w).stretch_to_fit_height(0.1 * s).move_to(DOWN * 0.03 * s)
    return VGroup(bot, side, rim, top)


def icon_pin(color=MUTED, s=1.0):
    blob = Union(Circle(radius=0.22 * s).shift(UP * 0.12 * s),
                 Polygon([-0.19 * s, 0.02 * s, 0], [0.19 * s, 0.02 * s, 0], [0, -0.38 * s, 0]))
    blob.set_fill(color, 1).set_stroke(WHITE, 1, 0.4)
    return VGroup(blob, Circle(radius=0.08 * s, fill_color=BG, fill_opacity=1, stroke_width=0).shift(UP * 0.12 * s))


def icon_loop(color=ORANGE, s=1.0):
    """Two chasing arrows: reconciliation, sync, retries."""
    a1 = Arc(radius=0.32 * s, start_angle=0.25, angle=PI - 0.55, color=color, stroke_width=6 * s ** 0.5)
    a2 = Arc(radius=0.32 * s, start_angle=PI + 0.25, angle=PI - 0.55, color=color, stroke_width=6 * s ** 0.5)
    for a in (a1, a2):
        a.add_tip(tip_length=0.14 * s, tip_width=0.14 * s)
    return VGroup(a1, a2)


def icon_terminal(color=INK, s=1.0):
    w = RoundedRectangle(corner_radius=0.06 * s, width=0.86 * s, height=0.62 * s, fill_color=PANEL2, fill_opacity=1,
                         stroke_color=color, stroke_width=2.2)
    bar = Rectangle(width=0.86 * s, height=0.1 * s, fill_color=color, fill_opacity=0.35, stroke_width=0)
    bar.align_to(w, UP)
    return VGroup(w, bar, mono(">_", 0.3 * s, GREEN, True).move_to(w).shift(DOWN * 0.03 * s + LEFT * 0.14 * s))


def icon_pipeline(color=SKY, s=1.0):
    ch = VGroup(*[Polygon([-0.12, 0.2, 0], [0.04, 0.2, 0], [0.2, 0, 0], [0.04, -0.2, 0], [-0.12, -0.2, 0], [0.04, 0, 0],
                          fill_color=color, fill_opacity=0.5 + 0.25 * k, stroke_width=0).shift(RIGHT * 0.24 * (k - 1))
                  for k in range(3)])
    return ch.scale(s)


def icon_cluster(color=SKY, s=1.0):
    """Neutral compute cluster: hexagon frame with three node cubes (containers, nodes, workers)."""
    hexa = RegularPolygon(n=6, start_angle=PI / 2, fill_color=color, fill_opacity=0.16, stroke_color=color,
                          stroke_width=3).scale(0.44 * s)
    nodes = VGroup(*[RoundedRectangle(corner_radius=0.03 * s, width=0.18 * s, height=0.18 * s, fill_color=color,
                                      fill_opacity=0.95, stroke_width=0).move_to(np.array(p) * s)
                     for p in ([-0.13, -0.08, 0], [0.13, -0.08, 0], [0, 0.14, 0])])
    return VGroup(hexa, nodes)


def icon_bolt(color=GOLD, s=1.0):
    """Lightning bolt: events, triggers, serverless."""
    pts = [[0.06, 0.4, 0], [-0.2, -0.04, 0], [-0.02, -0.04, 0], [-0.08, -0.4, 0], [0.2, 0.06, 0], [0.02, 0.06, 0]]
    return VGroup(Polygon(*[np.array(p) * s for p in pts], fill_color=color, fill_opacity=1, stroke_width=0))


def icon_spark(color=PURPLE, s=1.0):
    """Four-point sparkle: AI, models, generation."""
    big = Star(n=4, outer_radius=0.38 * s, inner_radius=0.1 * s, fill_color=color, fill_opacity=1, stroke_width=0)
    small = Star(n=4, outer_radius=0.14 * s, inner_radius=0.04 * s, fill_color=WHITE, fill_opacity=0.9,
                 stroke_width=0).move_to(np.array([0.3, 0.3, 0]) * s)
    return VGroup(big, small)


def icon_check(color=GREEN, s=1.0, w=7):
    return VMobject(stroke_color=color, stroke_width=w).set_points_as_corners(
        [np.array(p) * s for p in ([-0.26, 0.0, 0], [-0.08, -0.19, 0], [0.28, 0.22, 0])])


def icon_cross(color=RED, s=1.0, w=7):
    return VGroup(Line([-0.2 * s, -0.2 * s, 0], [0.2 * s, 0.2 * s, 0], color=color, stroke_width=w),
                  Line([-0.2 * s, 0.2 * s, 0], [0.2 * s, -0.2 * s, 0], color=color, stroke_width=w))


# ---------------------------------------------------------------- 3D primitives
def slab(w=1.0, d=1.0, h=0.12, color=SKY, op=0.9, stroke=WHITE, sw=0.6, so=0.45, at=ORIGIN):
    """Box with dimensions (x=w, y=d, z=h), centered at `at`."""
    b = Prism(dimensions=[w, d, max(h, 0.005)])
    b.set_fill(color, opacity=op).set_stroke(stroke, width=sw, opacity=so)
    return b.move_to(at)


def bar3d(height, color, w=0.5, d=None, at=ORIGIN, op=0.92):
    """A 3D bar standing on the XY plane (z from at.z upward)."""
    b = Prism(dimensions=[w, d or w, max(height, 0.01)])
    b.set_fill(color, opacity=op).set_stroke(WHITE, width=0.6, opacity=0.45)
    return b.move_to(np.array(at) + OUT * max(height, 0.01) / 2)


def cyl(r=0.5, h=1.0, color=DDB, op=0.85, axis=OUT, res=24, at=ORIGIN, ends=True):
    c = Cylinder(radius=r, height=h, direction=axis, resolution=(1, res), show_ends=ends,
                 fill_opacity=op, checkerboard_colors=False, fill_color=color, stroke_width=0)
    c.set_fill(color, opacity=op)
    return c.move_to(at)


def db_stack(color=DDB, r=0.45, h=0.75, at=ORIGIN):
    """Database: cylinder plus three rim rings."""
    c = cyl(r, h, color, 0.85, at=at)
    rings = VGroup(*[Circle(radius=r * 1.01, color=WHITE, stroke_width=1.6, stroke_opacity=0.55)
                     .move_to(np.array(at) + OUT * z) for z in (-h / 2 + 0.02, h / 6, h / 2 - 0.01)])
    return VGroup(c, rings)


def tube(length=6.0, r=0.42, color=SQSC, op=0.18, at=ORIGIN):
    """Horizontal translucent queue tube along x, with rim rings."""
    t = cyl(r, length, color, op, axis=RIGHT, res=28, at=at, ends=False)
    rims = VGroup(*[Circle(radius=r, color=color, stroke_width=2.4).rotate(PI / 2, axis=UP)
                    .move_to(np.array(at) + RIGHT * x) for x in (-length / 2, length / 2)])
    return VGroup(t, rims)


def msg(color=SQSC, s=0.22, at=ORIGIN, op=0.95):
    c = Cube(side_length=s, fill_opacity=op, fill_color=color, stroke_width=0.6, stroke_color=WHITE)
    return c.move_to(at)


def orb(color=TEAL, r=0.18, at=ORIGIN, res=(8, 8)):
    return Dot3D(at, radius=r, color=color, resolution=res)


def galaxy(n=110, arms=3, seed=3, radius=4.2, color_a=PURPLE, color_b=SKY):
    """Spiral galaxy of Dot3D nodes + nearest-neighbour edges. Returns (VGroup(lines, dots), points)."""
    rng = np.random.default_rng(seed)
    pts = []
    for i in range(n):
        arm = i % arms
        r = radius * np.sqrt(rng.random()) * 0.92 + 0.35
        ang = arm * TAU / arms + r * 0.85 + rng.normal() * 0.28
        z = rng.normal() * 0.35 * (1.25 - r / radius)
        pts.append(np.array([r * np.cos(ang), r * np.sin(ang), z]))
    dots = VGroup(*[
        Dot3D(p, radius=0.035 + 0.045 * rng.random(), resolution=(4, 4),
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


def crystal(size=1.0, colors=(VIOLET, PURPLE, "#8b5cf6", "#c4b5fd"), edge="#e9d5ff"):
    """Faceted 3D gem. Faces follow graph vertices via updaters: hide the graph, never remove it."""
    gem = Octahedron(edge_length=1.5 * size)
    gem.graph.set_opacity(0)
    for k, f in enumerate(gem.faces):
        f.set_fill(colors[k % len(colors)], opacity=0.92)
        f.set_stroke(edge, width=1.2, opacity=0.9)
    gem.stretch(1.45, 2)
    return gem


def halo(color=PURPLE, r=1.2, n=4, op=0.07):
    """Soft glow made of stacked translucent discs (use with Base.fo so it faces the camera)."""
    return VGroup(*[Circle(radius=r * (1 + 0.35 * k), stroke_width=0, fill_color=color,
                           fill_opacity=op) for k in range(n)])


def orbit_ring(r, color, tilt=0.0, width=2, op=0.7):
    return Circle(radius=r, color=color, stroke_width=width, stroke_opacity=op).rotate(tilt, RIGHT)


def floor_grid(w=12, d=8, step=1.0, color=DIM, op=0.35, z=0.0):
    g = VGroup()
    for x in np.arange(-w / 2, w / 2 + 1e-6, step):
        g.add(Line([x, -d / 2, z], [x, d / 2, z], stroke_width=1, color=color, stroke_opacity=op))
    for y in np.arange(-d / 2, d / 2 + 1e-6, step):
        g.add(Line([-w / 2, y, z], [w / 2, y, z], stroke_width=1, color=color, stroke_opacity=op))
    return g


def plane(w=10, d=6, color=SKY, op=0.10, z=0.0, stroke_op=0.6):
    p = Rectangle(width=w, height=d, fill_color=color, fill_opacity=op, stroke_color=color,
                  stroke_width=1.6, stroke_opacity=stroke_op)
    return p.move_to([0, 0, z])


def arc_path(a, b, lift=0.8, axis=OUT):
    """Smooth 3D path from a to b bulging along `axis` (default up)."""
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    mid = (a + b) / 2 + np.array(axis) * lift
    return VMobject().set_points_smoothly([a, (a + mid) / 2 + np.array(axis) * lift * 0.25, mid,
                                           (mid + b) / 2 + np.array(axis) * lift * 0.25, b])


def beam(a, b, color=TEAL, w=3, op=0.85, dashed=False):
    if dashed:
        return DashedLine(a, b, color=color, stroke_width=w, stroke_opacity=op, dash_length=0.12)
    return Line(a, b, color=color, stroke_width=w, stroke_opacity=op)


def packets(path, color=GOLD, n=3, rt=1.2, gap=0.25, kind="cube", s=0.13):
    """Animation: n small packets travel along `path` one after another (use inside self.play)."""
    anims = []
    for k in range(n):
        p = path.get_start()
        m = msg(color, s, at=p) if kind == "cube" else orb(color, s * 0.55, at=p, res=(4, 4))
        anims.append(Succession(Wait(k * gap), FadeIn(m, run_time=0.05), MoveAlongPath(m, path, run_time=rt),
                                FadeOut(m, run_time=0.08)))
    return AnimationGroup(*anims)


def gauge(value, cap, color=TEAL, h=2.6, r=0.32, at=ORIGIN, limit_color=RED):
    """Vertical quota gauge: glass cylinder of height h (= cap), filled to value, limit ring on top."""
    glass = cyl(r, h, color, 0.08, at=np.array(at) + OUT * h / 2, ends=False)
    fill_h = max(min(value / cap, 1.25), 0.01) * h
    fill = cyl(r * 0.9, fill_h, color, 0.85, at=np.array(at) + OUT * fill_h / 2)
    lim = Circle(radius=r * 1.25, color=limit_color, stroke_width=3).move_to(np.array(at) + OUT * h)
    return VGroup(glass, fill, lim)


def cluster(n=6, r=1.25, color=SKY, at=ORIGIN, node_color=GREEN):
    """Compute cluster lying on the floor: translucent hexagon platform + rim + n node cubes.
    Returns VGroup(platform, rim, nodes); nodes = group[2]. Name it with a camera-facing self.label(...)."""
    plat = RegularPolygon(n=6, start_angle=PI / 2, fill_color=color, fill_opacity=0.16, stroke_color=color,
                          stroke_width=2.4).scale(r)
    rim = RegularPolygon(n=6, start_angle=PI / 2, stroke_color=color, stroke_width=1.2, stroke_opacity=0.5)
    rim.scale(r * 1.12)
    cols = int(np.ceil(np.sqrt(n)))
    rows = int(np.ceil(n / cols))
    nodes = VGroup(*[msg(node_color, 0.26, at=[(k % cols - (cols - 1) / 2) * 0.42,
                                               (k // cols - (rows - 1) / 2) * 0.42, 0.14]) for k in range(n)])
    return VGroup(plat, rim, nodes).move_to(at)


def loop_ring(r=1.2, color=ORANGE, n=3, w=5, gap=0.35):
    """Circle of n arrows chasing each other (a control loop), in the XY plane."""
    arcs = VGroup()
    for k in range(n):
        a = Arc(radius=r, start_angle=TAU * k / n + gap / 2, angle=TAU / n - gap, color=color, stroke_width=w)
        a.add_tip(tip_length=0.22, tip_width=0.22)
        arcs.add(a)
    return arcs


# ---------------------------------------------------------------- base scene
class Base(ThreeDScene):
    ACT = 0          # index in ACTS (progress pills)
    TAG = ("", "", GOLD)  # (kicker, name, color) for the section tag

    def setup(self):
        super().setup()
        t = json.loads(TIMINGS_FILE.read_text())[self.__class__.__name__]
        self.beats, self.total, self.sfx_log = t["beats"], t["total"], []
        self._cap = None
        self._fix_cairo_frame_center()

    def _fix_cairo_frame_center(self):
        """Manim 0.19 bakes the FIRST frame's frame_center into the cached cairo matrix, while
        ThreeDCamera.project_points already subtracts frame_center. With open(fc=...) != ORIGIN that
        shifted the HUD (tag, pills, captions) and double-shifted 3D content for the whole scene.
        Build the matrix with a zero center: projection alone handles frame_center."""
        import cairo
        cam = self.renderer.camera

        def get_ctx(pixel_array):
            cached = cam.get_cached_cairo_context(pixel_array)
            if cached:
                return cached
            pw, ph, fw, fh = cam.pixel_width, cam.pixel_height, cam.frame_width, cam.frame_height
            surface = cairo.ImageSurface.create_for_data(pixel_array.data, cairo.FORMAT_ARGB32, pw, ph)
            ctx = cairo.Context(surface)
            ctx.scale(pw, ph)
            ctx.set_matrix(cairo.Matrix(pw / fw, 0, 0, -(ph / fh), pw / 2, ph / 2))
            cam.cache_cairo_context(pixel_array, ctx)
            return ctx
        cam.get_cairo_context = get_ctx

    # timing --------------------------------------------------------
    @property
    def now(self):
        return self.renderer.time

    def dur(self, i):
        return self.beats[i]["dur"]

    def end(self, i):
        """Time (s) when beat i finishes speaking."""
        return self.beats[i]["start"] + self.beats[i]["dur"]

    def left(self, i, offset=0.0):
        """Seconds left in beat i from now (never below 0.3)."""
        return max(0.3, self.end(i) - self.now - offset)

    def at(self, i, offset=0.0):
        """Wait until narration beat i (+offset s) starts. Prints [DRIFT] if animations ran long."""
        target = self.beats[i]["start"] + offset
        if i == 0 and offset == 0:
            target = min(target, 0.2)  # open each scene with motion: visuals lead the voice
        if target > self.now + 1e-3:
            self.wait(target - self.now)
        elif self.now - target > 0.08:
            print(f"[DRIFT] {self.__class__.__name__} beat {i}: +{self.now - target:.2f}s")

    def sfx(self, kind, delay=0.0, gain=1.0):
        """Log a cue (see audio.sfx): whoosh riser shimmer chime pop tick boom scribble rewind alarm lock
        type success glitch sweep click error sync."""
        self.sfx_log.append([round(self.now + delay, 3), kind, gain])

    # camera motion -------------------------------------------------
    SWAY_PERIOD = 40.0  # seconds per full left-right-left swing

    def begin_ambient_camera_rotation(self, rate=0.02, about="theta"):
        """Bounded 'breathing' camera instead of Manim's unbounded spin.

        Manim's version keeps adding rate*dt forever (a 90 s scene at 0.02 rad/s turns ~100 deg and
        standing text goes oblique). Here the camera sways sinusoidally around wherever it is: the
        initial angular speed equals `rate`, the amplitude is rate * period / 2pi (0.02 -> ~7 deg).
        Increments are relative, so move_camera(...) keeps working and the sway resumes from the new angle.
        """
        trackers = {"theta": self.camera.theta_tracker, "phi": self.camera.phi_tracker,
                    "gamma": self.camera.gamma_tracker}
        x = trackers[about.lower()]
        amp, period, clock = rate * self.SWAY_PERIOD / TAU, self.SWAY_PERIOD, [0.0]

        def upd(m, dt):
            t0 = clock[0]
            clock[0] = t0 + dt
            m.increment_value(amp * (np.sin(TAU * clock[0] / period) - np.sin(TAU * t0 / period)))
        x.add_updater(upd)
        self.add(x)

    # scene opening -------------------------------------------------
    def open(self, phi=66, theta=-90, zoom=1.0, rate=0.015, fc=ORIGIN, tag=True, progress=True):
        """Camera + stars + ambient rotation + section tag + act progress pills (call first)."""
        self.set_camera_orientation(phi=phi * DEGREES, theta=theta * DEGREES, zoom=zoom, frame_center=fc)
        self.star_field = self.stars()
        if rate:
            self.begin_ambient_camera_rotation(rate=rate)
        anims = []
        if tag and self.TAG[1]:
            self.tag_mob = self.section_tag(*self.TAG)
            anims.append(FadeIn(self.tag_mob, shift=RIGHT * 0.3))
        if progress:
            self.prog_mob = self.progress(self.ACT)
            anims.append(FadeIn(self.prog_mob))
        return anims

    # HUD -----------------------------------------------------------
    def hud(self, *mobs):
        """Pin to the screen (titles, legends, captions, code, UI). Added later by play(FadeIn(...))."""
        self.add_fixed_in_frame_mobjects(*mobs)
        self.remove(*mobs)
        return mobs[0] if len(mobs) == 1 else mobs

    def fo(self, *mobs):
        """Keep in 3D space but always facing the camera (labels next to 3D objects)."""
        self.add_fixed_orientation_mobjects(*mobs)
        self.remove(*mobs)
        return mobs[0] if len(mobs) == 1 else mobs

    def label(self, s, at, scale=0.3, color=INK, bold=True, font=None):
        """Camera-facing 3D label at a point (already registered with self.fo)."""
        return self.fo(txt(s, scale, color, bold, font).move_to(at))

    def counter(self, tracker, fmt, scale=0.5, color=INK, place=None, mode="hud", font=None, edge=None):
        """LaTeX-free animated number. Text is rebuilt each frame, and its new glyphs are
        re-registered with the 3D camera so they stay fixed in frame / orientation.
        place: callable returning the anchor point; edge=LEFT keeps the left edge fixed at the anchor
        (use it for HUD counters near the left border so growing numbers never crop)."""
        cam = self.camera
        m = txt(fmt(tracker.get_value()), scale, color, True, font)

        def upd(mob):
            new = txt(fmt(tracker.get_value()), scale, color, True, font)
            anchor = place() if place else (mob.get_edge_center(edge) if edge is not None else mob.get_center())
            new.move_to(anchor, aligned_edge=edge if edge is not None else ORIGIN)
            mob.become(new)
            for sm in mob.get_family():
                if mode == "hud":
                    cam.fixed_in_frame_mobjects.add(sm)
                else:
                    cam.fixed_orientation_mobjects[sm] = mob.get_center
        m.add_updater(upd)
        if mode == "hud":
            self.add_fixed_in_frame_mobjects(m)
        else:
            self.add_fixed_orientation_mobjects(m)
        self.remove(m)
        return m

    def stars(self, n=200, seed=7):
        """Distant star field shell (radius 9-15) so the camera always moves through space."""
        rng = np.random.default_rng(seed)
        st = VGroup()
        for _ in range(n):
            v = rng.normal(size=3)
            v = v / np.linalg.norm(v) * rng.uniform(9, 15)
            st.add(Dot(v, radius=rng.uniform(0.008, 0.026), color=WHITE,
                       fill_opacity=rng.uniform(0.25, 0.85)))
        self.add_fixed_orientation_mobjects(*st)
        return st

    def section_tag(self, kicker, name, color):
        """Upper-left chapter tag, e.g. section_tag('PART 1 · BASICS', 'How it works', TEAL)."""
        bar = Rectangle(width=0.07, height=0.74, fill_color=color, fill_opacity=1, stroke_width=0)
        g = VGroup(txt(kicker, 0.27, color, True), txt(name, 0.5, INK, True)) \
            .arrange(DOWN, aligned_edge=LEFT, buff=0.08)
        bar.next_to(g, LEFT, buff=0.16)
        return self.hud(VGroup(bar, g).to_corner(UL, buff=0.45))

    def progress(self, act):
        """Top-right act pills: the current act is lit, the rest dim."""
        items = VGroup()
        for k, name in enumerate(ACTS):
            on = k == act
            t = txt(name, 0.19, BG if on else MUTED, True)
            bg = RoundedRectangle(corner_radius=0.1, width=t.width + 0.26, height=0.27,
                                  fill_color=GOLD if on else PANEL, fill_opacity=0.95 if on else 0.6,
                                  stroke_color=GOLD if on else DIM, stroke_width=1)
            t.move_to(bg)
            items.add(VGroup(bg, t))
        items.arrange(RIGHT, buff=0.08).to_corner(UR, buff=0.42)
        return self.hud(fit(items, 0.55))

    def caption(self, s, color=INK, scale=0.36, sub=None, corner=DOWN, buff=0.55, run_time=0.6):
        """Lower-third caption for the key idea; replaces the previous caption. Returns the animation list."""
        parts = [txt(s, scale, color, True)]
        if sub:
            parts.append(txt(sub, scale * 0.72, MUTED))
        body = VGroup(*parts).arrange(DOWN, buff=0.08)
        bg = RoundedRectangle(corner_radius=0.12, width=body.width + 0.5, height=body.height + 0.28,
                              fill_color=PANEL2, fill_opacity=0.82, stroke_color=color, stroke_width=1.4)
        body.move_to(bg)
        cap = fit(VGroup(bg, body)).to_edge(corner, buff=buff)
        self.hud(cap)
        anims = [FadeIn(cap, shift=UP * 0.15)]
        if self._cap is not None:
            anims.append(FadeOut(self._cap))
        self._cap = cap
        return anims

    def drop_caption(self):
        if self._cap is None:
            return []
        c, self._cap = self._cap, None
        return [FadeOut(c)]

    def badge(self, name, stat, color, corner=DR):
        """Rounded HUD card: big name + small colored stat."""
        box = VGroup(txt(name, 0.42, INK, True), txt(stat, 0.3, color)) \
            .arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        bg = RoundedRectangle(corner_radius=0.14, width=box.width + 0.55, height=box.height + 0.4,
                              fill_color=PANEL, fill_opacity=0.9, stroke_color=color, stroke_width=2)
        bg.move_to(box)
        return self.hud(VGroup(bg, box).to_corner(corner, buff=0.5))

    def title_card(self, kicker, title, sub=None, color=GOLD):
        """Big centered chapter title (HUD). Returns the group; caller animates in/out."""
        parts = [txt(kicker, 0.34, color, True), txt(title, 0.95, INK, True)]
        if sub:
            parts.append(txt(sub, 0.36, MUTED))
        g = fit(VGroup(*parts).arrange(DOWN, buff=0.18))
        line = Line(LEFT * (g.width / 2 + 0.3), RIGHT * (g.width / 2 + 0.3), color=color, stroke_width=2)
        line.next_to(g, DOWN, buff=0.22)
        return self.hud(VGroup(g, line))

    def finish(self, fade=0.6):
        """Hold until the scene's narration total, fade everything, write the SFX cue log."""
        rest = self.total - self.now - fade
        if rest > 0:
            self.wait(rest)
        mobs = [m for m in self.mobjects if isinstance(m, VMobject) and not isinstance(m, ValueTracker)]
        self.play(*[FadeOut(m) for m in mobs], run_time=fade)
        out = ROOT / "build" / "sfx"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{self.__class__.__name__}.json").write_text(json.dumps(self.sfx_log))
