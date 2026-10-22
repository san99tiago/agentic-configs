#!/usr/bin/env bash
# Full pipeline: narration -> 3D render -> concat -> soundtrack -> final MP4 (+SRT, chapters, poster) -> validation.
# Usage: ./build.sh                               (everything)
#        SKIP_TTS=1 SKIP_RENDER=1 ./build.sh      (re-mix / re-mux only)
#        VIDEO_FORMAT=vertical OUT=output/short.mp4 ./build.sh
#        VIDEO_FORMAT=draft ./build.sh            (960x540 end-to-end check)
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
OUT="$($PY -c "import sys; sys.path.insert(0,'src'); from config import OUT; print(OUT)")"
FPS="$($PY -c "import sys; sys.path.insert(0,'src'); from config import FPS; print(FPS)")"
read -r W H <<<"$($PY -c "import sys; sys.path.insert(0,'src'); from config import WIDTH,HEIGHT; print(WIDTH,HEIGHT)")"

[ -n "${SKIP_TTS:-}" ] || $PY src/tts.py
[ -n "${SKIP_RENDER:-}" ] || ./render.sh

# 1) concat scene clips in narrative order and record their real durations
SCENES=$($PY -c "import sys; sys.path.insert(0,'src'); from script import ORDER; print(' '.join(ORDER))")
: > build/concat.txt
echo "{" > build/durations.json
first=1
for S in $SCENES; do
  CLIP=$(ls -t build/media/videos/*/"${H}p${FPS}/$S.mp4" 2>/dev/null | head -1)
  [ -n "$CLIP" ] || { echo "missing render for $S (see build/logs/render_$S.log)"; exit 1; }
  echo "file '$PWD/$CLIP'" >> build/concat.txt
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$CLIP")
  [ $first -eq 1 ] || echo "," >> build/durations.json
  printf '"%s": %s' "$S" "$d" >> build/durations.json
  first=0
done
echo "}" >> build/durations.json
ffmpeg -v error -y -f concat -safe 0 -i build/concat.txt -c copy build/video_only.mp4

# 2) soundtrack synced to the real durations
$PY src/audio.py build/durations.json build/mix.wav

# 3) mux + loudness normalization (-16 LUFS, -1.5 dBTP)
mkdir -p "$(dirname "$OUT")"
ffmpeg -v error -y -i build/video_only.mp4 -i build/mix.wav \
  -map 0:v:0 -map 1:a:0 -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r "$FPS" \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart -shortest "$OUT"
echo "Final video: $OUT"

# 4) sidecars: subtitles from exact beat timings + poster frame at 60% of the video
$PY src/subtitles.py build/durations.json "${OUT%.mp4}.srt"
$PY src/chapters.py build/durations.json "${OUT%.mp4}_chapters.txt"
T=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")
ffmpeg -v error -y -ss "$(echo "$T * 0.6" | bc -l)" -i "$OUT" -frames:v 1 "build/poster.png"

# 5) validation
$PY src/validate.py "$OUT"
