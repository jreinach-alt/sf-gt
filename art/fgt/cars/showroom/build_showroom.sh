#!/bin/bash
# build_showroom.sh — SUPERFORGE GT: regenerate the showroom turntable set
# from the car models.
#
#   build_showroom.sh                     everything, all eight models
#   build_showroom.sh --models "0 2"      re-render only these models
#   build_showroom.sh --no-render         reuse the work directory, redo the pixels
#   build_showroom.sh --jobs 2            Blender processes at once (default 4)
#   build_showroom.sh --work DIR          scratch for the raw renders
#                                         (default <repo>/build/fgt_show_work)
#   build_showroom.sh --assets DIR        where the converter writes
#                                         (default <repo>/build/assets/fgt)
#
# Stages:
#   1  render_show.py     (Blender) each model: 33 angles from the showroom
#                         camera -> WORK/show<m>_a<NN>.png (supersampled data
#                         frames; scratch, never checked in)
#   2  pixelate_show.py   WORK -> frames/show_car<m>.png, show_meta.json
#   3  sheets_show.py     preview/ (contact sheet, the cars on the real
#                         backdrops, before/after, the frame check)
#   4  show_convert.py    -> ASSETS/fgt_show<m>.bin, fgt_show_meta.inc; --check
#
# The models, materials and palette are art/fgt/cars' own (car_models.py,
# carlib.py, paints.json): this script never regenerates them.
#
# Environment: BLENDER (default ~/toolchains/blender/blender), PYTHON (default
# python3; needs numpy + Pillow).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
BLENDER="${BLENDER:-$HOME/toolchains/blender/blender}"
PY="${PYTHON:-python3}"
MODELS="0 1 2 3 4 5 6 7"
JOBS=4
RENDER=1
WORK="$REPO/build/fgt_show_work"
ASSETS="$REPO/build/assets/fgt"
while [ $# -gt 0 ]; do
  case "$1" in
    --models) MODELS="$2"; shift 2 ;;
    --jobs) JOBS="$2"; shift 2 ;;
    --work) WORK="$2"; shift 2 ;;
    --assets) ASSETS="$2"; shift 2 ;;
    --no-render) RENDER=0; shift ;;
    *) echo "build_showroom.sh: unknown option $1" >&2; exit 2 ;;
  esac
done
CONVERT="$HERE/show_convert.py"
[ -f "$CONVERT" ] || CONVERT="$REPO/tools/fgt/show_convert.py"
mkdir -p "$WORK"

if [ "$RENDER" = 1 ]; then
  echo "== 1 render (Blender, $JOBS at a time): models $MODELS"
  n=0
  rm -f "$WORK"/FAILED_*
  # the SPARRA RS (model 1) twice: its driver in the car's left seat and in
  # its right (show1_..., show1r_...); pixelate_show.py makes both strips
  for ms in $MODELS; do
    for seat in L $( [ "$ms" = 1 ] && echo R ); do
    m="$ms$( [ "$seat" = R ] && echo r )"
    (
      "$BLENDER" -b --factory-startup -P "$HERE/render_show.py" -- --model "$ms" --seat "$seat" \
        --out "$WORK" > "$WORK/render_$m.log" 2>&1 || touch "$WORK/FAILED_$m"
      if grep -q -E "Traceback|Error:" "$WORK/render_$m.log"; then touch "$WORK/FAILED_$m"; fi
      echo "   model $m rendered"
    ) &
    n=$((n + 1))
    if [ $((n % JOBS)) -eq 0 ]; then wait; fi
    done
  done
  wait
  if ls "$WORK"/FAILED_* > /dev/null 2>&1; then
    echo "build_showroom.sh: a render failed: $(ls "$WORK"/FAILED_*) — see $WORK/render_<m>.log" >&2
    exit 1
  fi
fi

echo "== 2 pixelate"
"$PY" "$HERE/pixelate_show.py" --work "$WORK" --models "$(echo $MODELS | tr ' ' ',')"

echo "== 3 previews"
"$PY" "$HERE/sheets_show.py"

echo "== 4 convert"
"$PY" "$CONVERT" --src "$HERE" --out "$ASSETS"
"$PY" "$CONVERT" --src "$HERE" --out "$ASSETS" --check
echo "build_showroom.sh: done"
