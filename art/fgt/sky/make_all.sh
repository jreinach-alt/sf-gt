#!/usr/bin/env bash
# make_all.sh — regenerate every sky asset from nothing, in order:
#
#   1. Blender   models + renders each theme's elements   -> art/fgt/sky/render/
#   2. compose   reduces and assembles the panoramas       -> art/fgt/sky/sky<t>.png
#   3. convert   panorama + gradient to SNES data          -> build/assets/fgt/fgt_sky<t>_*
#   4. verify    --check and a pixel-exact --roundtrip
#   5. preview   the converted data in the race frame      -> art/fgt/sky/preview/
#
#   art/fgt/sky/make_all.sh              everything
#   art/fgt/sky/make_all.sh --no-render  skip Blender (steps 2..5 from the checked-in renders)
#   art/fgt/sky/make_all.sh 0 5          only these themes
#
# The BUILD only ever needs step 3 (python tools/fgt/sky_convert.py).
# BLENDER, PYTHON and FGT_TRACKS (a directory of converted tracks to preview
# over) can be overridden from the environment.
set -euo pipefail
cd "$(dirname "$0")/../../.."

BLENDER="${BLENDER:-$HOME/toolchains/blender/blender}"
if [ -z "${PYTHON:-}" ]; then
    PYTHON=python3
    [ -x ~/SuperForge/.venv/bin/python ] && PYTHON=~/SuperForge/.venv/bin/python
fi

render=1
themes=()
for a in "$@"; do
    case "$a" in
        --no-render) render=0 ;;
        [0-9]|10) themes+=("$a") ;;
        *) echo "usage: $0 [--no-render] [theme ...]" >&2; exit 2 ;;
    esac
done
targs=()
[ ${#themes[@]} -gt 0 ] && targs=(--themes "${themes[@]}")
bargs=()
[ ${#themes[@]} -gt 0 ] && bargs=(--theme "${themes[@]}")

if [ "$render" = 1 ]; then
    log=$("$BLENDER" -b --factory-startup --python-exit-code 1 -P art/fgt/sky/blender_sky.py \
            -- "${bargs[@]}" 2>&1) || { echo "$log" | tail -30 >&2; echo "blender render failed" >&2; exit 1; }
    echo "$log" | grep -E "^SKY rendered" | wc -l | sed 's/$/ elements rendered -> art\/fgt\/sky\/render/'
fi
"$PYTHON" art/fgt/sky/compose.py "${targs[@]}"
"$PYTHON" tools/fgt/sky_convert.py "${targs[@]}"
"$PYTHON" tools/fgt/sky_convert.py "${targs[@]}" --check --roundtrip build/assets/fgt/_roundtrip
pargs=()
[ -n "${FGT_TRACKS:-}" ] && pargs=(--tracks "$FGT_TRACKS")
"$PYTHON" tools/fgt/sky_preview.py "${targs[@]}" "${pargs[@]}"
# the same frame the way stock preview.py composites it (gradient added over
# the panorama too) — kept beside the real one as the reason BG2 must stay out
# of colour math; see docs/fgt/dx_paper_cuts_sky.md
if [ ${#themes[@]} -eq 0 ] || [[ " ${themes[*]} " == *" 0 "* ]]; then
    "$PYTHON" tools/fgt/sky_preview.py --themes 0 --stock --headings 0 90 "${pargs[@]}"
fi
