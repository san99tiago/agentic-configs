"""Write YouTube-style chapters (mm:ss title) from the real scene durations.

Titles come from script.CHAPTERS ({scene: title}); scenes without a title use their
humanized class name ("S03Origin" -> "Origin"). YouTube needs the first chapter at 00:00
and at least three chapters of 10 s or more.
Usage: python src/chapters.py <durations.json> <out.txt>
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import script  # noqa: E402
from script import ORDER  # noqa: E402

TITLES = getattr(script, "CHAPTERS", {})


def humanize(scene):
    name = re.sub(r"^S\d+", "", scene)
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name) or scene


def mmss(t):
    t = int(round(t))
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


def main(dur_json, out_txt):
    durs = json.loads(Path(dur_json).read_text())
    off, lines = 0.0, []
    for s in ORDER:
        lines.append(f"{mmss(off)} {TITLES.get(s, humanize(s))}")
        off += durs[s]
    Path(out_txt).write_text("\n".join(lines) + "\n")
    print(f"wrote {out_txt}: {len(lines)} chapters")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
