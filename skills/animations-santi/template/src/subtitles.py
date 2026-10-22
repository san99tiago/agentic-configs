"""Write an .srt sidecar from the exact beat timings (no speech recognition needed).

Spoken spellings used for the voice ("C O P W") are mapped back to their written
form ("COPW") with script.DISPLAY, and long beats are split into two cues so no
subtitle stays on screen for more than ~7 s.
Usage: python src/subtitles.py <durations.json> <out.srt>
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from script import DISPLAY, ORDER  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def written(text):
    for spoken, shown in sorted(DISPLAY.items(), key=lambda kv: -len(kv[0])):
        text = text.replace(spoken, shown)
    return text


def split(text, start, dur, max_len=7.0):
    """Split a long beat at a sentence boundary near the middle, proportionally to characters."""
    if dur <= max_len:
        return [(start, dur, text)]
    parts = re.split(r"(?<=[.?!:])\s+", text)
    if len(parts) < 2:
        return [(start, dur, text)]
    half, acc, cut = len(text) / 2, 0, 1
    for i, p in enumerate(parts[:-1]):
        acc += len(p) + 1
        cut = i + 1
        if acc >= half:
            break
    a, b = " ".join(parts[:cut]), " ".join(parts[cut:])
    da = dur * len(a) / (len(a) + len(b))
    return split(a, start, da, max_len) + split(b, start + da, dur - da, max_len)


def main(dur_json, out_srt):
    durs = json.loads(Path(dur_json).read_text())
    timings = json.loads((ROOT / "build" / "timings.json").read_text())
    off, n, lines = 0.0, 1, []
    for s in ORDER:
        for b in timings[s]["beats"]:
            for st, d, t in split(written(b.get("text", "")), off + b["start"], b["dur"]):
                lines += [str(n), f"{ts(st)} --> {ts(st + d)}", t, ""]
                n += 1
        off += durs[s]
    Path(out_srt).write_text("\n".join(lines))
    print(f"wrote {out_srt}: {n - 1} cues")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
