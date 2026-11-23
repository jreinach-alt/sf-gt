#!/bin/bash
# build_all.sh — SUPERFORGE GT cars: regenerate every vehicle asset from the
# Blender scripts.
#
#   art/fgt/cars/build_all.sh                    everything, all eight models
#   art/fgt/cars/build_all.sh --models "0 2"     only these models' renders
#   art/fgt/cars/build_all.sh --no-render        reuse the work directory, redo the pixels
#   art/fgt/cars/build_all.sh --jobs 2           Blender processes at once (default 4)
#
# Stages:
#   1  gen_paints.py     paints.json
#   2  render_car.py     (Blender) each model: 7 tiers x 33 angles + showroom
#                        -> build/fgt_cars_work/  (supersampled data
#                        frames; scratch, never checked in)
#   3  pixelate.py       work dir -> frames/car<m>_t<t>.png, show/car<m>_show.png
#   4  fx_render.py      (Blender) the four effects -> work dir
#      fx_pixelate.py    -> frames/fx_<name>.png, fx_palette.json
#   5  sheets.py         anchors.json, contact sheets, lineup.png
#      make_previews.py  three race-frame composites
#   6  cars_convert.py   -> build/assets/fgt/, then --check
#
# Environment: BLENDER (default ~/toolchains/blender/blender), PYTHON (default
# python3; needs numpy + Pillow).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
BLENDER="${BLENDER:-$HOME/toolchains/blender/blender}"
PY="${PYTHON:-python3}"
MODELS="0 1 2 3 4 5 6 7"
JOBS=4
RENDER=1
while [ $# -gt 0 ]; do
  case "$1" in
    --models) MODELS="$2"; shift 2 ;;
    --jobs) JOBS="$2"; shift 2 ;;
    --no-render) RENDER=0; shift ;;
    *) echo "build_all.sh: unknown option $1" >&2; exit 2 ;;
  esac
done
WORK="$REPO/build/fgt_cars_work"
mkdir -p "$WORK"
cd "$REPO"

echo "== 1 paints"
"$PY" "$HERE/gen_paints.py"

if [ "$RENDER" = 1 ]; then
  echo "== 2 render (Blender, $JOBS at a time): models $MODELS"
  n=0
  rm -f "$WORK"/FAILED_*
  # the SPARRA RS (model 1) is rendered twice: its driver in the car's left
  # seat (set L, car1_...) and in its right (set R, car1r_...; rig_const.SEAT_MODEL)
  for ms in $MODELS; do
    for seat in L $( [ "$ms" = 1 ] && echo R ); do
    m="$ms$( [ "$seat" = R ] && echo r )"
    (
      "$BLENDER" -b --factory-startup -P "$HERE/render_car.py" -- --model "$ms" --seat "$seat" \
        --out "$WORK" --tiers 0,1,2,3,4,5,6 --show > "$WORK/render_$m.log" 2>&1 \
        || touch "$WORK/FAILED_$m"
      if grep -q -E "Traceback|Error:" "$WORK/render_$m.log"; then touch "$WORK/FAILED_$m"; fi
      echo "   model $m rendered"
    ) &
    n=$((n + 1))
    if [ $((n % JOBS)) -eq 0 ]; then wait; fi
    done
  done
  wait
  if ls "$WORK"/FAILED_* > /dev/null 2>&1; then
    echo "build_all.sh: a render failed: $(ls "$WORK"/FAILED_*) — see $WORK/render_<m>.log" >&2
    exit 1
  fi
  echo "== 4a render effects (Blender)"
  "$BLENDER" -b --factory-startup -P "$HERE/fx_render.py" -- --out "$WORK" > "$WORK/render_fx.log" 2>&1
fi

echo "== 3 pixelate"
for m in $MODELS; do
  "$PY" "$HERE/pixelate.py" --model "$m" --show --work "$WORK"
  if [ "$m" = 1 ]; then    # set R after set L: its end-on views are set L's mirrored
    "$PY" "$HERE/pixelate.py" --model 1 --seat R --show --work "$WORK"
  fi
done
echo "== 4b pixelate effects"
"$PY" "$HERE/fx_pixelate.py" "$WORK"

echo "== 5 sheets and previews"
"$PY" "$HERE/sheets.py"
"$PY" "$HERE/make_previews.py"

echo "== 6 convert"
"$PY" "$REPO/tools/fgt/cars_convert.py"
"$PY" "$REPO/tools/fgt/cars_convert.py" --check
echo "build_all.sh: done"
