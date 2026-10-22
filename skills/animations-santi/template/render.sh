#!/usr/bin/env bash
# Render scenes at full quality with a bounded job pool (longest scenes first).
# Scenes live in src/scenes.py or several files (src/scenes_*.py); the file is found by its "class <Scene>(" line.
# Usage: ./render.sh                (every scene in script.ORDER)
#        ./render.sh S06DoubleEntry  (only the listed scenes)
#        JOBS=4 ./render.sh          (parallel processes, default 6)
set -uo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
read -r W H FPS <<<"$($PY -c "import sys; sys.path.insert(0,'src'); from config import WIDTH,HEIGHT,FPS; print(WIDTH,HEIGHT,FPS)")"
SCENES="${*:-$($PY -c "
import json, sys; sys.path.insert(0,'src'); from script import ORDER
t = json.load(open('build/timings.json'))
print(' '.join(sorted(ORDER, key=lambda s: -t[s]['total'])))")}"
JOBS="${JOBS:-6}"
# pre-create dirs: parallel manim processes race on mkdir (FileExistsError)
mkdir -p build/logs build/media/texts build/media/images
for f in src/scenes*.py; do
  m=$(basename "$f" .py)
  mkdir -p "build/media/videos/$m/${H}p${FPS}/partial_movie_files" "build/media/images/$m"
done
render_one() {
  S="$1"
  F=$(grep -l "^class $S(" src/scenes*.py | head -1)
  [ -n "$F" ] || { echo "$S: no file defines it"; return 1; }
  sleep $(( RANDOM % 3 ))
  for try in 1 2; do
    .venv/bin/manim -r "$W,$H" --fps "$FPS" --disable_caching --media_dir build/media "$F" "$S" \
      > "build/logs/render_$S.log" 2>&1
    rc=$?
    [ $rc -eq 0 ] && break
    echo "$S failed (try $try), retrying"
  done
  echo "$S exit=$rc $(date +%H:%M:%S)"
}
export -f render_one
export W H FPS
echo "rendering ${W}x${H}@${FPS} with $JOBS jobs: $SCENES"
printf '%s\n' $SCENES | xargs -P "$JOBS" -I{} bash -c 'render_one {}'
grep -h DRIFT build/logs/render_*.log || echo "no drift"
