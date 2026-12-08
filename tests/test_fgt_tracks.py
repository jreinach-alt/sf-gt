"""SUPERFORGE GT tracks: the converter's contract, checked on the real inputs.

The six circuits' renders are checked in (art/fgt/tracks/track<t>_top.png);
tools/fgt/tracks_convert.py turns them into the floor and the driving data.
These tests run the converter in-process on every track and assert on the
BYTES it would write (docs/fgt/art_bible.md section 3) — sizes, the surface
table against the render's own surface mask, the racing line against the
map — not on its log line.

No emulator: this is a build-time data pipeline. What the console draws from
these bytes is the engine's test, against the engine's own screenshots.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "art" / "fgt" / "tracks"))

ART = ROOT / "art" / "fgt" / "tracks"
pytestmark = pytest.mark.skipif(
    not (ART / "track0_top.png").exists(), reason="track renders not checked in")

import tracks_convert as TC      # noqa: E402
import trackgeom as TG           # noqa: E402
import track_defs                # noqa: E402

Image.MAX_IMAGE_PIXELS = None
_cache = {}


def converted(t):
    if t not in _cache:
        _cache[t] = TC.convert_track(track_defs.TRACKS[t])
    return _cache[t]


TRACK_IDS = [t["id"] for t in track_defs.TRACKS]


def test_six_tracks_with_the_bible_names():
    # twelve layouts: the six first circuits, (new tracks) the five new ones,
    # and GRAND CIRCUIT reversed — the one revisit left
    names = ["SUNSET BAY", "PINE RIDGE", "NEON HARBOR", "RED MESA", "SAKURA RING",
             "GRAND CIRCUIT"]
    assert [t["name"] for t in track_defs.TRACKS] == names + [
        "RUNWAY 27", "ICE MIRROR", "MAPLE KNOT", "GREYWALL DAM", "SEVEN ARCHES", "GRAND CIRCUIT"]


@pytest.mark.parametrize("t", TRACK_IDS)
def test_rules_of_the_road(t):
    cl = TG.from_def(track_defs.TRACKS[t])
    cl.validate()                                   # raises on any violation
    # (new tracks: ICE MIRROR is a short lap by its definition's own `min_len`)
    assert (track_defs.TRACKS[t].get("min_len") or 9000) <= cl.length <= 14000
    assert min(p.radius for p in cl.pieces if p.kind == "A") >= 56
    assert cl.start_straight >= 600
    # the start straight is 64 wide at the line, the rest of the lap 48 — or
    # (new tracks) the layout's own constant corridor, twice its `half`
    half = track_defs.TRACKS[t].get("half")
    if half is None:
        assert round(cl.hw[0] * 2) == 64
        assert round(cl.hw.min() * 2) == 48
    else:
        assert round(cl.hw.min() * 2) == round(cl.hw.max() * 2) == round(2 * half)
    gap, _ = cl.min_spacing()
    assert gap >= 160 - 0.5


@pytest.mark.parametrize("t", TRACK_IDS)
def test_output_files_and_sizes(t):
    files, stats = converted(t)
    sizes = {k.split("_", 2)[2]: len(v) for k, v in files.items()}
    assert sizes["map.bin"] == 262144
    assert sizes["tiles.bin"] == 16384
    assert sizes["pal.bin"] == 160
    assert sizes["flags.bin"] == 256
    assert sizes["mini.bin"] == 1024
    assert sizes["path.bin"] == stats["path_n"] * 8
    assert stats["path_n"] <= 320
    assert stats["tiles_after"] <= 256
    assert stats["colours_out"] <= 80


@pytest.mark.parametrize("t", TRACK_IDS)
def test_floor_reproduces_the_render(t):
    """rebuild the 4096 x 4096 picture from map + tiles + palette and compare
    it to the render's own colours, pixel for pixel, and the tile surface
    table to the majority surface of the render's surface mask."""
    files, stats = converted(t)
    m = np.frombuffer(files[f"fgt_track{t}_map.bin"], np.uint8).reshape(512, 512)
    tiles = np.frombuffer(files[f"fgt_track{t}_tiles.bin"], np.uint8).reshape(256, 8, 8)
    pal = np.frombuffer(files[f"fgt_track{t}_pal.bin"], "<u2")
    flags = np.frombuffer(files[f"fgt_track{t}_flags.bin"], np.uint8)
    assert tiles.min() >= 48 and tiles.max() <= 127
    assert int(m.max()) < stats["tiles_after"]
    world = tiles[m].transpose(0, 2, 1, 3).reshape(4096, 4096)
    got = pal[world.astype(np.int64) - 48]
    idx = np.asarray(Image.open(ART / f"track{t}_top.png"))
    mats = json.loads((ART / f"track{t}_materials.json").read_text())["materials"]
    want_lut = np.array([c[0] | (c[1] << 5) | (c[2] << 10)
                         for c in (mm["rgb555"] for mm in mats)], dtype=np.uint16)
    want = want_lut[idx]
    wrong = int((got != want).sum())
    # the quantiser may approximate; on the delivered art it must not need to
    assert wrong == 0, f"{wrong} pixels differ from the render"
    surf_lut = np.array([TC.SURFACES.index(mm["surface"]) for mm in mats], dtype=np.uint8)
    srf = surf_lut[idx].reshape(512, 8, 512, 8).transpose(0, 2, 1, 3).reshape(512, 512, 64)
    counts = np.stack([(srf == s).sum(axis=2) for s in range(len(TC.SURFACES))], axis=2)
    # the one exception: art/fgt/tracks/surface_patches.py points grass cells
    # near the road at a road-surfaced copy of their tile (same pixels, checked
    # above). Those cells, and only those, are grass in the render and road
    # in the table, and lie in the listed areas.
    patched = np.isin(m, stats.get("surface_patch_ids", []))
    # (new tracks) ...and the converter's own mark on the road cells that
    # touch a cone (mark_cone_near: a copy of the cell's tile, surface 10):
    # drawn as road, start line or painted run-off, every one beside a cone
    near = np.isin(m, stats.get("cone_near_ids", []))
    assert (flags[m] == counts.argmax(axis=2))[~patched & ~near].all()
    assert (flags[m][near] == TC.S_CNEAR).all() and (flags[m] == TC.S_CNEAR)[~near].sum() == 0
    assert np.isin(counts.argmax(axis=2)[near], TC.FOLD_ROAD).all()
    cone = flags[m] == TC.S_CONE
    by_cone = np.zeros_like(cone)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            by_cone |= np.roll(np.roll(cone, dy, axis=0), dx, axis=1)
    assert by_cone[near].all() and int(near.sum()) == stats.get("cone_near_cells", 0)
    assert (flags[m][patched] == TC.SURFACES.index("road")).all()
    assert (counts.argmax(axis=2)[patched] == TC.SURFACES.index("grass")).all()
    area = np.zeros((512, 512), dtype=bool)
    for x0, y0, x1, y1, _ in TC.surface_patches.PATCHES.get(t, []):
        area[y0:y1, x0:x1] = True
    assert not (patched & ~area).any()
    assert int(patched.sum()) == stats.get("surface_patch_cells", 0)


@pytest.mark.parametrize("t", TRACK_IDS)
def test_racing_line(t):
    files, stats = converted(t)
    m = np.frombuffer(files[f"fgt_track{t}_map.bin"], np.uint8).reshape(512, 512)
    flags = np.frombuffer(files[f"fgt_track{t}_flags.bin"], np.uint8)
    rec = np.frombuffer(files[f"fgt_track{t}_path.bin"], np.uint8).reshape(-1, 8)
    x = rec[:, 0].astype(int) | (rec[:, 1].astype(int) << 8)
    y = rec[:, 2].astype(int) | (rec[:, 3].astype(int) << 8)
    # every point's tile is road-surfaced (int9: dirt is the road too) — or
    # (int9) through a Y split, where the point is on the centre line down the
    # island and its flags byte carries the branches' offset b (bits 1..7),
    # both branch points are
    b = rec[:, 7].astype(int) >> 1
    plain = b == 0
    assert np.isin(flags[m[y[plain] >> 3, x[plain] >> 3]], TC.ROADLIKE).all()
    hd0 = rec[:, 4].astype(float) * 2 * math.pi / 256
    for side in (-1, 1):
        bx = np.round(x + np.cos(hd0) * b * side).astype(int)[~plain]
        by = np.round(y + np.sin(hd0) * b * side).astype(int)[~plain]
        assert np.isin(flags[m[by >> 3, bx >> 3]], TC.ROADLIKE).all()
    # consecutive points 48 +/- 2 apart, and the loop closes
    d = np.hypot(np.roll(x, -1) - x, np.roll(y, -1) - y)
    assert d.min() >= 45.5 and d.max() <= 50.5
    # headings point at the next record
    hd = rec[:, 4].astype(float) * 2 * math.pi / 256
    want = np.arctan2(np.roll(x, -1) - x, -(np.roll(y, -1) - y))
    err = np.abs((hd - want + math.pi) % (2 * math.pi) - math.pi)
    assert err.max() < math.radians(28)            # half a 48-texel step of a 56 radius
    # speeds: never zero, never above the scale; braking is flagged where
    # the advised speed falls
    sp = rec[:, 5].astype(int)
    assert sp.min() >= 40 and sp.max() <= 255
    falls = np.roll(sp, -1) < sp - 1
    assert (rec[falls, 7] & 1).all()
    # half widths 24..32 (the start straight), to 34 on a widened straight
    # (int9; the waypoint box, reach 40, holds up to 36) — or (new tracks) a
    # layout's own constant corridor, its reach that half width + 12
    half = track_defs.TRACKS[t].get("half")
    if half is None:
        assert set(np.unique(rec[:, 6])) <= set(range(24, 37))
    else:
        assert set(np.unique(rec[:, 6])) == {int(half)} and TG.from_def(track_defs.TRACKS[t]).reach == int(half) + 12


@pytest.mark.parametrize("t", TRACK_IDS)
def test_grid_and_meta(t):
    files, stats = converted(t)
    meta = files[f"fgt_track{t}_meta.inc"].decode()
    eq = {}
    for line in meta.splitlines():
        if "=" in line and not line.startswith(";"):
            k, v = line.split("=", 1)
            eq[k.strip()] = int(v.split(";")[0])
    P = f"FGT_TRACK{t}_"
    assert eq[P + "PATH_N"] == stats["path_n"]
    assert (track_defs.TRACKS[t].get("min_len") or 9000) <= eq[P + "LENGTH"] <= 14000
    assert 2 <= eq[P + "LAPS"] <= 9
    m = np.frombuffer(files[f"fgt_track{t}_map.bin"], np.uint8).reshape(512, 512)
    flags = np.frombuffer(files[f"fgt_track{t}_flags.bin"], np.uint8)
    h = eq[P + "START_HEADING"] * 2 * math.pi / 256
    fwd = (math.sin(h), -math.cos(h))
    seen = set()
    for i in range(6):
        gx, gy, gh = eq[P + f"GRID{i}_X"], eq[P + f"GRID{i}_Y"], eq[P + f"GRID{i}_HEADING"]
        assert gh == eq[P + "START_HEADING"]
        assert flags[m[gy >> 3, gx >> 3]] in (0, 5, 6)
        behind = (gx - eq[P + "START_X"]) * fwd[0] + (gy - eq[P + "START_Y"]) * fwd[1]
        assert behind < -8
        seen.add((gx, gy))
    assert len(seen) == 6
    # the start line is painted: start-surfaced tiles under the line
    sx, sy = eq[P + "START_X"], eq[P + "START_Y"]
    ahead = (int(sx + fwd[0] * 4), int(sy + fwd[1] * 4))
    assert flags[m[ahead[1] >> 3, ahead[0] >> 3]] == 5
    # (int12) PATCH_FIRST..TILES_USED-1 are the surface-patch tiles, and
    # exactly those: a reader that counts the floor as drawn (lines_bake
    # floor_map, the probes) marks `m >= PATCH_FIRST`, and that mask is the
    # patched cells — until int12 it read `m >= TILES_USED` and matched none
    first, used = eq[P + "PATCH_FIRST"], eq[P + "TILES_USED"]
    assert first <= used == stats["tiles_after"]
    assert list(range(first, used)) == stats.get("surface_patch_ids", [])
    assert int((m >= first).sum()) == stats.get("surface_patch_cells", 0)


@pytest.mark.parametrize("t", TRACK_IDS)
def test_world_edges_tile(t):
    """the outer 200 texels wrap: the north band matches the south band and
    the west band the east band, tile for tile at the seam."""
    files, _ = converted(t)
    m = np.frombuffer(files[f"fgt_track{t}_map.bin"], np.uint8).reshape(512, 512)
    # the border is the theme's repeating ground and nothing else: a few
    # whole-tile fills (each used thousands of times, each an 8 x 8 pattern
    # that tiles against itself and its siblings), so the seam cannot show
    b = 25
    ring = set(np.unique(m[:b, :])) | set(np.unique(m[-b:, :])) \
        | set(np.unique(m[:, :b])) | set(np.unique(m[:, -b:]))
    uses = np.bincount(m.reshape(-1), minlength=256)
    assert len(ring) <= 4
    assert all(uses[i] >= 1000 for i in ring)
    # and the ground runs on across each seam: every tile pair that meets
    # there (the last row over the first, the last column beside the first)
    # is a pair that meets somewhere inside the border too. (A ground of one
    # 8-texel tile shows the same tile either side; RUNWAY 27's mown grass is
    # a 16-texel pattern — two tiles in turn, and 512 is even.)
    inner_v = set(zip(m[1:b, :].ravel().tolist(), m[2:b + 1, :].ravel().tolist()))
    inner_h = set(zip(m[:, 1:b].ravel().tolist(), m[:, 2:b + 1].ravel().tolist()))
    assert set(zip(m[-1, :].tolist(), m[0, :].tolist())) <= inner_v
    assert set(zip(m[:, -1].tolist(), m[:, 0].tolist())) <= inner_h


def test_converter_is_deterministic():
    a, _ = TC.convert_track(track_defs.TRACKS[0])
    b, _ = converted(0)
    assert a == b


@pytest.mark.parametrize("t", TRACK_IDS)
def test_minimap_follows_the_centre_line(t):
    files, _ = converted(t)
    mini = np.frombuffer(files[f"fgt_track{t}_mini.bin"], np.uint8).reshape(8, 8, 8, 2)
    img = np.zeros((64, 64), dtype=np.uint8)
    for ty in range(8):
        for tx in range(8):
            for r in range(8):
                p0, p1 = int(mini[ty, tx, r, 0]), int(mini[ty, tx, r, 1])
                for c in range(8):
                    img[ty * 8 + r, tx * 8 + c] = ((p0 >> (7 - c)) & 1) | (((p1 >> (7 - c)) & 1) << 1)
    cl = TG.from_def(track_defs.TRACKS[t])
    # (int9) through a Y split the road is its two branches, not the centre
    # line down the island between them
    off = cl.br == 0
    # (new tracks, phase 2) the layout's own scale: a source pixel is 192 / mul
    # texels from its origin (tracks_convert.mini_params; 3, 0, 0 — the
    # world >> 6 — on the first circuits and layout 11)
    mul, ox, oy = TC.mini_params(t, cl)
    assert (mul, ox, oy) == (3, 0, 0) or t in track_defs.WIRED
    px = lambda v, o: (v.astype(int) - o) * mul // 192            # noqa: E731
    on = img[px(cl.y[off], oy), px(cl.x[off], ox)]
    assert np.isin(on, (1, 2)).all()
    for side in (-1, 1):
        bx, by, _h = cl.branch(side, np.nonzero(~off)[0])
        assert np.isin(img[px(by, oy), px(bx, ox)], (1, 2)).all()
    assert (img == 2).sum() >= 1
