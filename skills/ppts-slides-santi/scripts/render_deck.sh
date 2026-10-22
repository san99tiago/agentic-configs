#!/usr/bin/env bash
# Screenshot the slides of a deck or export it to PDF with headless Chrome, Chromium, Edge or Brave.
# Usage: render_deck.sh shots <deck.html> [out_dir] [slide numbers...]   one 1600x900 PNG per slide + contact-sheet.png
#        render_deck.sh pdf   <deck.html> [out.pdf]                      one 1600x900 page per slide
# Env:   CHROME=/path/to/chrome   overrides the browser detection
#        SHOT_T=9                 timeline second captured on animated slides (default 9)
#        SCALE=1                  device scale factor (2 = retina screenshots)
set -euo pipefail
MODE="${1:-}"
DECK="${2:-}"
if [ -z "$MODE" ] || [ -z "$DECK" ]; then sed -n '2,8p' "$0"; exit 2; fi
[ -f "$DECK" ] || { echo "error: deck not found: $DECK" >&2; exit 1; }
ABS="$(cd "$(dirname "$DECK")" && pwd)/$(basename "$DECK")"

find_chrome() {
  if [ -n "${CHROME:-}" ]; then echo "$CHROME"; return; fi
  for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
           "/Applications/Chromium.app/Contents/MacOS/Chromium" \
           "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge" \
           "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"; do
    [ -x "$c" ] && { echo "$c"; return; }
  done
  for c in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge brave-browser; do
    command -v "$c" >/dev/null 2>&1 && { command -v "$c"; return; }
  done
  echo "error: no Chrome, Chromium, Edge or Brave found (set CHROME=/path/to/browser)" >&2
  exit 1
}
BIN="$(find_chrome)"
FLAGS=(--headless=new --disable-gpu --hide-scrollbars --no-first-run --no-default-browser-check --mute-audio)
[ "$(uname -s)" = "Linux" ] && [ "$(id -u)" = "0" ] && FLAGS+=(--no-sandbox)

case "$MODE" in
  shots)
    OUT="${3:-$(dirname "$ABS")/shots}"
    mkdir -p "$OUT"
    N=$(grep -o '<section class="slide' "$ABS" | wc -l | tr -d ' ')
    shift 3 2>/dev/null || shift $#
    LIST=("$@")
    [ ${#LIST[@]} -eq 0 ] && LIST=($(seq 1 "$N"))
    for n in "${LIST[@]}"; do
      f="$OUT/slide-$(printf '%02d' "$n").png"
      "$BIN" "${FLAGS[@]}" --force-device-scale-factor="${SCALE:-1}" --window-size=1600,900 \
        --virtual-time-budget=3000 --screenshot="$f" "file://$ABS?static&t=${SHOT_T:-9}#$n" >/dev/null 2>&1 || true
      [ -s "$f" ] && echo "$f" || echo "error: slide $n was not captured" >&2
    done
    if command -v ffmpeg >/dev/null 2>&1 && ls "$OUT"/slide-*.png >/dev/null 2>&1; then
      COUNT=$(ls "$OUT"/slide-*.png | wc -l | tr -d ' ')
      ROWS=$(( (COUNT + 3) / 4 ))
      ffmpeg -v error -y -pattern_type glob -i "$OUT/slide-*.png" \
        -vf "scale=400:-1,tile=4x${ROWS}:padding=8:margin=8:color=0x0b0b12" -frames:v 1 "$OUT/contact-sheet.png" \
        && echo "$OUT/contact-sheet.png"
    fi
    ;;
  pdf)
    OUT="${3:-${ABS%.html}.pdf}"
    rm -f "$OUT"
    "$BIN" "${FLAGS[@]}" --no-pdf-header-footer --print-to-pdf-no-header --virtual-time-budget=4000 \
      --print-to-pdf="$OUT" "file://$ABS?static&all&t=${SHOT_T:-9}" >/dev/null 2>&1 || true
    [ -s "$OUT" ] || { echo "error: PDF export failed ($OUT not written)" >&2; exit 1; }
    echo "$OUT"
    ;;
  *) echo "error: unknown mode '$MODE' (use shots or pdf)" >&2; exit 2 ;;
esac
