#!/usr/bin/env bash
# Status of every scene: which file defines it, preview / full render present, duration vs narration total, drift.
# Usage: ./review.sh
cd "$(dirname "$0")"
.venv/bin/python - <<'PY'
import json, glob, os, re, subprocess, sys
sys.path.insert(0, "src")
from script import ORDER
from config import FPS, HEIGHT as H
t = json.load(open("build/timings.json"))
defs = {}
for f in sorted(glob.glob("src/scenes*.py")):
    for m in re.finditer(r"^class (S\w+)\(", open(f).read(), re.M):
        defs[m.group(1)] = os.path.basename(f)
def dur(p):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                    capture_output=True, text=True).stdout)
    except Exception:
        return None
print(f"{'scene':18s} {'file':13s} {'total':>7s} {'prev':>7s} {'full':>7s} drift")
for s in ORDER:
    pv = sorted(glob.glob(f"build/media_q/videos/*/*/{s}.mp4"), key=os.path.getmtime)
    fu = glob.glob(f"build/media/videos/*/{H}p{FPS}/{s}.mp4")
    log = f"build/logs/preview_{s}.log"
    dr = len(re.findall(r"\[DRIFT\]", open(log).read())) if os.path.exists(log) else "-"
    p = f"{dur(pv[-1]):7.1f}" if pv else "      -"
    q = f"{dur(fu[0]):7.1f}" if fu else "      -"
    print(f"{s:18s} {defs.get(s, 'MISSING'):13s} {t[s]['total']:7.1f} {p} {q} {dr}")
PY
