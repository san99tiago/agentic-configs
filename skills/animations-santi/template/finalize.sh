#!/usr/bin/env bash
# Wait for running renders, re-render any scene whose 1080p clip is missing or incomplete (2 rounds),
# then concat + soundtrack + mux + SRT + validation (build.sh with SKIP_TTS/SKIP_RENDER).
# Usage: ./finalize.sh
set -uo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
while pgrep -f "manim -r " >/dev/null; do sleep 15; done
check() {
  $PY - <<'PY'
import glob, json, subprocess, sys
sys.path.insert(0, "src")
from script import ORDER
from config import FPS, HEIGHT as H
t = json.load(open("build/timings.json"))
bad = []
for s in ORDER:
    f = glob.glob(f"build/media/videos/*/{H}p{FPS}/{s}.mp4")
    if not f:
        bad.append(s); continue
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f[0]],
                       capture_output=True, text=True).stdout.strip()
    if not d or abs(float(d) - t[s]["total"]) > 0.25:
        bad.append(s)
print(" ".join(bad))
PY
}
for round in 1 2; do
  BAD=$(check)
  [ -z "$BAD" ] && break
  echo "round $round: re-rendering $BAD"
  JOBS="${JOBS:-4}" ./render.sh $BAD
done
BAD=$(check)
if [ -n "$BAD" ]; then echo "STILL MISSING: $BAD"; exit 1; fi
echo "all scenes rendered · $(date +%H:%M)"
SKIP_TTS=1 SKIP_RENDER=1 ./build.sh
