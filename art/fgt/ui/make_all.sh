#!/bin/bash
# make_all.sh — SUPERFORGE GT interface art: regenerate everything.
#
#   art/fgt/ui/make_all.sh            pixel sources, quantised screens, converted
#                                     blobs, roundtrip, contact sheets, mock-ups
#   art/fgt/ui/make_all.sh --render   the same, but first re-render the four
#                                     Blender scenes (several minutes of CPU);
#                                     without it the checked-in renders/ are used
#
# The BUILD only ever runs step 4 (tools/fgt/ui_convert.py): everything before
# it is authoring, and its outputs (art/fgt/ui/src/, renders/) are checked in.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
PY="${PYTHON:-python3}"
[ -x "$ROOT/../../../.venv/bin/python" ] && PY="$ROOT/../../../.venv/bin/python"
[ -x "$ROOT/.venv/bin/python" ] && PY="$ROOT/.venv/bin/python"
BLENDER="${BLENDER:-$HOME/toolchains/blender/blender}"
cd "$ROOT"

if [ "${1:-}" = "--render" ]; then
    echo "== 0. Blender renders (Cycles, CPU)"
    mkdir -p "$HERE/renders"
    "$BLENDER" -b --factory-startup -P "$HERE/blender/scene_title.py" -- "$HERE/renders/title_render.png" 1024 896 128 \
        | grep -E "rendered|Error|Traceback" || true
    for w in home shop event; do
        "$BLENDER" -b --factory-startup -P "$HERE/blender/scene_backdrops.py" -- "$HERE/renders/${w}_render.png" 768 672 80 "$w" \
            | grep -E "rendered|Error|Traceback" || true
    done
fi

echo "== 1. pixel sources (font, panels, icons, HUD sprites, digits, effects)"
"$PY" "$HERE/gen_font.py"
"$PY" "$HERE/gen_panels.py"
"$PY" "$HERE/gen_icons.py"
"$PY" "$HERE/gen_tuning.py"
"$PY" "$HERE/gen_hud.py"
"$PY" "$HERE/gen_fx.py"

echo "== 2. full-screen images: grade, logo, palette-per-tile quantise"
"$PY" "$HERE/compose.py" all

echo "== 3. convert + roundtrip"
"$PY" "$ROOT/tools/fgt/ui_convert.py" --roundtrip "$HERE/roundtrip"
"$PY" "$ROOT/tools/fgt/ui_convert.py" --check

echo "== 4. contact sheets and mock-ups"
"$PY" "$HERE/contact.py"
"$PY" "$HERE/logo.py"
"$PY" "$HERE/mockups.py"
echo "done."
