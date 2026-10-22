#!/usr/bin/env bash
# Scaffold a new animations-santi video project from the skill template.
# Usage: new_video.sh <target_dir> [title_snake_case] [--no-install]
#   creates <target_dir> with src/, build.sh, render.sh, preview.sh, review.sh, finalize.sh,
#   a Poetry .venv (Python 3.12) and a README. The author comes from `git config user.name`.
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${1:?usage: new_video.sh <target_dir> [title] [--no-install]}"
TITLE="${2:-$(basename "$TARGET" | tr '-' '_')}"
case "$TITLE" in --*) TITLE="$(basename "$TARGET" | tr '-' '_')" ;; esac
if [ -e "$TARGET" ] && [ -n "$(ls -A "$TARGET" 2>/dev/null)" ]; then
  echo "refusing: $TARGET exists and is not empty (pick a new folder, never overwrite a shared workspace)" >&2
  exit 1
fi
AUTHOR="$(git config user.name 2>/dev/null || true)"
AUTHOR="${AUTHOR:-Your Name}"

# system deps: cairo/pango for Manim, pkg-config for pycairo, espeak-ng for Kokoro, ffmpeg for mux
if command -v brew >/dev/null 2>&1; then
  for p in ffmpeg cairo pango pkgconf espeak-ng; do brew list "$p" >/dev/null 2>&1 || brew install "$p"; done
elif command -v apt-get >/dev/null 2>&1; then
  echo "Linux: make sure these are installed: sudo apt-get install ffmpeg libcairo2-dev libpango1.0-dev pkg-config espeak-ng"
fi

mkdir -p "$TARGET"
cp -R "$SKILL_DIR/template/." "$TARGET/"
cd "$TARGET"
# portable in-place edits (GNU and BSD sed differ, python does not)
python3 - "$TITLE" "$AUTHOR" "$(date +%Y)" <<'PY'
import sys
from pathlib import Path
title, author, year = sys.argv[1:4]
edits = {
    "src/config.py": [('TITLE = "animation_video"', f'TITLE = "{title}"')],
    "pyproject.toml": [('name = "animation-video"', f'name = "{title.replace("_", "-").lower()}"'),
                       ('authors = ["{{AUTHOR}}"]', f'authors = ["{author}"]')],
    "README.md": [("{{TITLE}}", title), ("{{YEAR}}", year), ("{{AUTHOR}}", author)],
}
for f, pairs in edits.items():
    p = Path(f)
    t = p.read_text()
    for old, new in pairs:
        t = t.replace(old, new)
    p.write_text(t)
PY
chmod +x build.sh render.sh preview.sh review.sh finalize.sh
mkdir -p research output

if [[ " $* " != *" --no-install "* ]]; then
  poetry env use python3.12 >/dev/null
  poetry install --no-root --with validate
fi
echo "Scaffolded $TARGET (title=$TITLE, author=$AUTHOR). Next: research/RESEARCH.md, src/script.py, src/scenes.py, then ./build.sh"
