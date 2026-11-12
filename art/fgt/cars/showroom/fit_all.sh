#!/bin/bash
# fit_all.sh — print every model's extents through the showroom camera (no
# rendering) and the largest scale / the anchor row that follow from them.
#   fit_all.sh [WORKDIR]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BLENDER="${BLENDER:-$HOME/toolchains/blender/blender}"
PY="${PYTHON:-python3}"
WORK="${1:-${TMPDIR:-/tmp}/fgt_show_work}"
mkdir -p "$WORK"
: > "$WORK/fit.txt"
for m in 0 1 2 3 4 5 6 7; do
  "$BLENDER" -b --factory-startup -P "$HERE/render_show.py" -- --model "$m" --out "$WORK" --fit \
    2>&1 | grep "^FIT" | tee -a "$WORK/fit.txt"
done
"$PY" "$HERE/fit_scale.py" "$WORK/fit.txt"
