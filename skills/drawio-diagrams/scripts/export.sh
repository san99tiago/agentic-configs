#!/usr/bin/env bash
# Export a .drawio file with the draw.io desktop CLI (macOS, Linux, Windows Git Bash / WSL).
# Usage: export.sh preview <file.drawio> [out.png]   fast review render (scale 2), default <dir>/_preview.png
#        export.sh final   <file.drawio> [out.png]   DPI-400 PNG (scale 4.17) with a 15 px border, default <file>.png
#        export.sh svg     <file.drawio> [out.svg]
#        export.sh pdf     <file.drawio> [out.pdf]
# Env:   DRAWIO=/path/to/draw.io  overrides the binary detection
#        EMBED=1                  embeds the diagram XML in the PNG/SVG so it can be reopened in draw.io
set -euo pipefail
MODE="${1:-}"
IN="${2:-}"
if [ -z "$MODE" ] || [ -z "$IN" ]; then
  sed -n '2,8p' "$0"
  exit 2
fi
[ -f "$IN" ] || { echo "error: file not found: $IN" >&2; exit 1; }

find_drawio() {
  if [ -n "${DRAWIO:-}" ]; then echo "$DRAWIO"; return; fi
  for c in "/Applications/draw.io.app/Contents/MacOS/draw.io" "$HOME/Applications/draw.io.app/Contents/MacOS/draw.io" \
           "/c/Program Files/draw.io/draw.io.exe" "/mnt/c/Program Files/draw.io/draw.io.exe"; do
    [ -x "$c" ] && { echo "$c"; return; }
  done
  for c in drawio draw.io; do
    command -v "$c" >/dev/null 2>&1 && { command -v "$c"; return; }
  done
  echo "error: draw.io desktop not found. Install it from https://github.com/jgraph/drawio-desktop/releases or set DRAWIO=/path/to/draw.io" >&2
  exit 1
}
BIN="$(find_drawio)"
RUN=("$BIN")
EXTRA=()
if [ "$(uname -s)" = "Linux" ]; then
  # headless Linux needs a virtual display; containers running as root need --no-sandbox
  if [ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null 2>&1; then RUN=(xvfb-run -a "$BIN"); fi
  [ "$(id -u)" = "0" ] && EXTRA=(--no-sandbox)
fi

base="${IN%.drawio}"
case "$MODE" in
  preview) OUT="${3:-$(dirname "$IN")/_preview.png}"; ARGS=(-x -f png -s 2) ;;
  final)   OUT="${3:-$base.png}";                      ARGS=(-x -f png -s 4.17 -b 15) ;;
  svg)     OUT="${3:-$base.svg}";                      ARGS=(-x -f svg -b 15) ;;
  pdf)     OUT="${3:-$base.pdf}";                      ARGS=(-x -f pdf --crop) ;;
  *) echo "error: unknown mode '$MODE' (use preview, final, svg or pdf)" >&2; exit 2 ;;
esac
[ "${EMBED:-0}" = "1" ] && [ "$MODE" != "pdf" ] && ARGS+=(-e)

mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"
"${RUN[@]}" "${EXTRA[@]+"${EXTRA[@]}"}" "${ARGS[@]}" -o "$OUT" "$IN" 2>&1 | grep -viE "gpu|electron|deprecat|libva| -> " || true
[ -s "$OUT" ] || { echo "error: export failed, $OUT was not written" >&2; exit 1; }
echo "$OUT"
