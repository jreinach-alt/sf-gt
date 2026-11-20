"""surface_patches.py — grass that drives as road, with nothing redrawn.

`tools/fgt/tracks_convert.py` reads this after it builds a floor. For each
area it takes the grass tiles within DEPTH tiles of the road (roadlike or
kerb) and points them at a copy of the same tile whose surface is road: the
pixels on screen are identical, only the surface table differs. The player
drives those cells at road speed too. The copies take the ids from the
circuit's FGT_TRACKn_PATCH_FIRST (fgt_trackN_meta.inc) up to TILES_USED - 1;
a reader that wants the floor as drawn (tools/fgt/lines_bake.py floor_map,
tests/fgt_drive.py Track.drawn) reads those as grass.

    track id -> list of (x0, y0, x1, y1, depth) in 8-texel tiles, x1/y1
    exclusive.

History. GRAND CIRCUIT (track 5) had two (383 cells, ids 203..209), beside
the East Hairpin's exit (waypoints ~110-129) and the West Hairpin's
(~160-179), for rivals that ran a little wide there before the rivals
followed baked lines. Int12 removed them: grass that looks like grass drives
as grass. On the int11 build no rival line or lane came within CHECK_OFF of a
patch cell (lines_bake's check, every 1/16 station, centre and 6 texels
either side), the bake with the patches read as grass was byte-identical,
and no rival drove a tick on one in whole races of STREET CUP 3 and the
GRAND FINAL on NORMAL and HARD; but the player's lines did — the West
Hairpin's best "clean" line (224) ran 17 ticks over them, the East
Hairpin's grass cut 19, field_sweep's driver ~380 a race — and no probe that
reads the car's surface could see it (the record, docs/audit/
forge_gt-phase2-balance.md §7 "int12").
"""

PATCHES = {}
