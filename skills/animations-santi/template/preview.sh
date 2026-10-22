#!/usr/bin/env bash
# Fast low-quality preview of one or more scenes + a contact sheet per scene (look at it!).
# Usage: ./preview.sh S06DoubleEntry [S07Balances ...]
#   QUALITY=l (480p15, default) | m (720p30); SHEET_EVERY=3 (seconds between tiles)
set -uo pipefail
cd "$(dirname "$0")"
Q="${QUALITY:-l}"
EVERY="${SHEET_EVERY:-3}"
mkdir -p build/media_q/videos build/media_q/images build/media_q/texts build/sheets build/logs
for S in "$@"; do
  F=$(grep -l "^class $S(" src/scenes*.py 2>/dev/null | head -1)
  [ -n "$F" ] || { echo "no file defines $S"; continue; }
  (PREVIEW=1 .venv/bin/manim -q"$Q" --disable_caching --media_dir build/media_q "$F" "$S" \
      > "build/logs/preview_$S.log" 2>&1; rc=$?
   V=$(ls -t build/media_q/videos/*/*/"$S".mp4 2>/dev/null | head -1)
   if [ $rc -eq 0 ] && [ -n "$V" ]; then
     D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
     N=$(python3 -c "import math;print(max(1,math.ceil($D/$EVERY)))")
     C=$(( N < 6 ? N : 6 )); R=$(( (N + C - 1) / C ))
     ffmpeg -v error -y -i "$V" -vf "fps=1/$EVERY,scale=480:-1,tile=${C}x${R}" -frames:v 1 "build/sheets/$S.png"
     echo "$S ok ${D}s -> build/sheets/$S.png $(grep -c DRIFT build/logs/preview_$S.log) drift"
     grep DRIFT "build/logs/preview_$S.log" | head -5
   else
     echo "$S FAILED (see build/logs/preview_$S.log)"; tail -15 "build/logs/preview_$S.log"
   fi) &
  sleep 1
done
wait
