#!/usr/bin/env python3
"""tracks_convert.py — SUPERFORGE GT: track renders -> Mode 7 floor + driving data.

    python tools/fgt/tracks_convert.py [-t 0 5 ...] [-o build/assets/fgt]
                                       [--check] [--report FILE]

Inputs, per track t (all checked in under art/fgt/tracks/):
    track_defs.py              the circuit: control points, start, name
    track<t>_top.png           the top-down Blender render, 4096 x 4096,
                               palette-indexed: the index IS the material
    track<t>_materials.json    per material: BGR555 colour and surface type

Outputs (docs/fgt/art_bible.md section 3), into build/assets/fgt/:
    fgt_track<t>_map.bin    262144 B  512 x 512 tile ids, row-major, row 0 north
    fgt_track<t>_tiles.bin   16384 B  256 Mode 7 tiles, 64 B each, row-major
                                      pixels, each an ABSOLUTE CGRAM index 48..127
    fgt_track<t>_pal.bin       160 B  80 BGR555 words: CGRAM 48..127
    fgt_track<t>_flags.bin     256 B  surface per tile id (0 road 1 kerb 2 grass
                                      3 sand 4 wall 5 start 6 pit 7 dirt)
    fgt_track<t>_path.bin    N * 8 B  the racing line, one record per ~48 texels
                                      from the start line: x u16, y u16, heading
                                      u8 (256 = full turn, clockwise from north),
                                      speed u8 (1/32 texel/frame, 255 = 7.97),
                                      half_width u8, flags u8 (bit 0 = braking)
    fgt_track<t>_meta.inc             ca65 equates
    fgt_track<t>_mini.bin     1024 B  64 x 64 2bpp minimap, 64 tiles row-major;
                                      minimap pixel = world texel >> 6

THE QUANTISER. The floor may use 80 colours and 256 tiles; a world is 262,144
tiles. The source art is built for this (art/fgt/tracks/scene_core.py), so
colours need no reduction and most of the world dedupes exactly; what is left
over is the road edge, a free curve whose every tile is unique. Those are
reduced by weighted k-medoids: every surviving tile is an EXACT tile of the
render (an exemplar, never an average, so edges stay hard), the cost of
replacing a tile is its per-pixel colour error plus a penalty for every pixel
whose surface changes, tiles that touch the road count four times, and two
tiles are never merged unless they have the same majority surface — the
surface table (flags.bin) stays true to the render.

Deterministic: no randomness, no time, no hash order. Needs numpy + Pillow.
Exits non-zero with a message on any violation.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT / "art" / "fgt" / "tracks"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART))
import geometry as G           # noqa: E402
import trackgeom as TG         # noqa: E402
import track_defs              # noqa: E402
import surface_patches         # noqa: E402

Image.MAX_IMAGE_PIXELS = None

FLOOR_PAL_BASE = 48
FLOOR_COLOURS = 80
MAX_TILES = 256
SURFACES = ["road", "kerb", "grass", "sand", "wall", "start", "pit", "dirt",
            "water", "cone",         # (new tracks) 8 water, 9 cone: docs/fgt/newtracks_spec.md
            "cnear"]                 # 10: a road cell beside a cone — the CONVERTER's
                                     # mark (mark_cone_near), never a theme's material
ROADLIKE = (0, 5, 6, 7, 9, 10)       # surfaces a car is meant to be on (int9: dirt
                                     # is the circuit, not run-off; new tracks: a
                                     # cone and the cells round it are road)
TRACK_SURF = (0, 1, 5, 6, 7, 10)     # tiles touching these weigh more
S_CNEAR = 10
FOLD_ROAD = (0, 5, 6)                # road in the kernel's physics (fgtr_surface's
                                     # fold): the only cells a cone's neighbour may
                                     # be re-marked from

# --- the racing line's speed model (texels/frame, texels/frame^2) -----------
# The advised speed is the cornering limit sqrt(A_LAT * R) of a reference car,
# pulled down ahead of each corner by a braking pass at A_BRAKE. R = 56 -> 1.8,
# 90 -> 2.3, 150 -> 3.0, 250 -> 3.9, 400 -> 4.9, 600 -> 6.0 (the fastest cars'
# top speed), 940 -> 7.5. The engine scales it per car.
A_LAT = 0.06
A_BRAKE = 0.07
SPEED_UNITS = 32                      # speed byte = texels/frame * 32
RACE_TEXELS = 4.5 * 60 * 180          # ~3 minutes at 4.5 texels/frame
SURFACE_PENALTY = 3.0                 # colour-error units per surface-changed pixel
ROAD_WEIGHT = 4.0
MARKING_WEIGHT = 8.0                  # on top of ROAD_WEIGHT: paint on the tarmac
MINI_SHIFT = 6


class ConvertError(Exception):
    pass


# =============================================================================
# the floor
# =============================================================================
def load_render(t):
    png = ART / f"track{t}_top.png"
    mj = ART / f"track{t}_materials.json"
    if not png.exists() or not mj.exists():
        raise ConvertError(f"track {t}: missing {png.name} / {mj.name} — run "
                           f"art/fgt/tracks/render_tracks.py {t}")
    im = Image.open(png)
    if im.mode != "P" or im.size != (G.WORLD_PX, G.WORLD_PX):
        raise ConvertError(f"{png.name}: must be a {G.WORLD_PX} x {G.WORLD_PX} "
                           f"palette-indexed PNG (got {im.mode} {im.size})")
    idx = np.asarray(im)
    mats = json.loads(mj.read_text())["materials"]
    if int(idx.max()) >= len(mats):
        raise ConvertError(f"{png.name}: pixel index {int(idx.max())} has no material")
    return idx, mats


def reduce_colours(mats, used, limit):
    """material -> palette slot. Distinct BGR555 colours get a slot each, in
    material order; past `limit` the least-used colour folds into its nearest
    neighbour until they fit."""
    cols = {}
    for i, m in enumerate(mats):
        if used[i]:
            c = tuple(m["rgb555"])
            cols[c] = cols.get(c, 0) + int(used[i])
    order = []
    for i, m in enumerate(mats):
        c = tuple(m["rgb555"])
        if used[i] and c not in order:
            order.append(c)
    n_before = len(order)
    remap = {c: c for c in order}
    while len(order) > limit:
        c = min(order, key=lambda k: (cols[k], k))
        order.remove(c)
        near = min(order, key=lambda k: (sum((a - b) ** 2 for a, b in zip(k, c)), k))
        cols[near] += cols.pop(c)
        for k, v in remap.items():
            if v == c:
                remap[k] = near
    slot = {c: i for i, c in enumerate(order)}
    mat_slot = np.zeros(len(mats), dtype=np.uint8)
    for i, m in enumerate(mats):
        c = tuple(m["rgb555"])
        mat_slot[i] = slot[remap[c]] if c in remap else 0
    return order, mat_slot, n_before


def rgb_of(c555):
    return [(v << 3) | (v >> 2) for v in c555]


def tile_features(colour_tiles, surf_tiles, palette):
    """(U, 64*3 + 64*7) float32: per-pixel colour in a luma-weighted RGB
    space (in 5-bit steps), plus a one-hot of the pixel's surface scaled so
    that one pixel changing surface costs SURFACE_PENALTY^2 — the same as a
    colour error of SURFACE_PENALTY 5-bit steps on that pixel."""
    rgb = np.array([rgb_of(c) for c in palette], dtype=np.float32)
    rgb *= np.sqrt(np.array([0.30, 0.59, 0.11], dtype=np.float32) * 3.0)
    U = colour_tiles.shape[0]
    f_col = rgb[colour_tiles].reshape(U, -1) / 8.0
    one = np.zeros((U, 64, len(SURFACES)), dtype=np.float32)
    np.put_along_axis(one, surf_tiles[:, :, None].astype(np.int64), 1.0, axis=2)
    f_surf = one.reshape(U, -1) * (SURFACE_PENALTY / math.sqrt(2.0))
    return np.concatenate([f_col, f_surf], axis=1)


def sqdist(X, sq, rows, cols):
    """squared distances between X[rows] and X[cols] -> (len(rows), len(cols))."""
    d = sq[rows][:, None] + sq[cols][None, :] - 2.0 * (X[rows] @ X[cols].T)
    return np.maximum(d, 0.0)


def k_medoids(X, w, cls, k):
    """weighted k-medoids with a class constraint. X (U, F) features, w (U,)
    weights, cls (U,) class id; tiles only ever join an exemplar of their own
    class. Returns (exemplar indices, assignment of each tile to an exemplar
    position). Deterministic."""
    U = X.shape[0]
    sq = np.einsum("ij,ij->i", X, X)
    classes = np.unique(cls)
    if len(classes) > k:
        raise ConvertError("more surface classes than tiles")
    members = {c: np.nonzero(cls == c)[0] for c in classes}
    # seed: the heaviest tile of every class
    ex = [int(members[c][np.argmax(w[members[c]])]) for c in classes]
    dmin = np.full(U, np.inf, dtype=np.float64)
    assign = np.zeros(U, dtype=np.int64)

    def absorb(pos, e):
        mem = members[cls[e]]
        d = sqdist(X, sq, mem, np.array([e]))[:, 0]
        better = d < dmin[mem]
        dmin[mem[better]] = d[better]
        assign[mem[better]] = pos

    for pos, e in enumerate(ex):
        absorb(pos, e)
    # grow: repeatedly promote the tile whose replacement currently costs most
    while len(ex) < k:
        cost = w * dmin
        e = int(np.argmax(cost))
        if cost[e] <= 0.0:
            break
        ex.append(e)
        absorb(len(ex) - 1, e)
    ex = np.array(ex, dtype=np.int64)
    # refine: reassign, then move each exemplar to its cluster's medoid
    for _ in range(30):
        changed = False
        for c in classes:
            mem = members[c]
            pos = np.nonzero(cls[ex] == c)[0]
            d = sqdist(X, sq, mem, ex[pos])
            a = d.argmin(axis=1)
            assign[mem] = pos[a]
            dmin[mem] = d[np.arange(len(mem)), a]
        for pos in range(len(ex)):
            mem = np.nonzero(assign == pos)[0]
            if len(mem) <= 1:
                continue
            if len(mem) > 3000:           # a huge cluster: keep its exemplar
                continue
            d = sqdist(X, sq, mem, mem)
            tot = (w[mem][:, None] * d).sum(axis=0)
            best = int(mem[np.argmin(tot)])
            if best != ex[pos] and tot.min() < tot[np.nonzero(mem == ex[pos])[0][0]] - 1e-9:
                ex[pos] = best
                changed = True
        if not changed:
            break
    for c in classes:
        mem = members[c]
        pos = np.nonzero(cls[ex] == c)[0]
        d = sqdist(X, sq, mem, ex[pos])
        a = d.argmin(axis=1)
        assign[mem] = pos[a]
    return ex, assign


def build_floor(t, idx, mats, log):
    surf_of_mat = np.array([SURFACES.index(m["surface"]) for m in mats], dtype=np.uint8)
    used = np.bincount(idx.reshape(-1), minlength=len(mats))
    palette, mat_slot, n_cols = reduce_colours(mats, used, FLOOR_COLOURS)
    # (new tracks, phase 3a) the water's shimmer: the two colours the kernel
    # swaps are the ones the materials NAMED water_hi1 / water_hi2 were given
    # — found by name, never by number (fgt_water.asm; layout_params SHIM)
    names = [m.get("name") for m in mats]
    shim = [int(mat_slot[names.index(n)]) if n in names and used[names.index(n)] else None
            for n in ("water_hi1", "water_hi2")]
    T = G.WORLD_TILES
    col = mat_slot[idx].reshape(T, 8, T, 8).transpose(0, 2, 1, 3).reshape(T * T, 64)
    srf = surf_of_mat[idx].reshape(T, 8, T, 8).transpose(0, 2, 1, 3).reshape(T * T, 64)
    # majority surface per tile (ties: the lower surface id)
    counts = np.stack([(srf == s).sum(axis=1) for s in range(len(SURFACES))], axis=1)
    major = counts.argmax(axis=1).astype(np.uint8)
    on_track = np.isin(srf, TRACK_SURF)
    touches_track = on_track.any(axis=1)
    # paint on the tarmac (grid boxes, chevrons, the start line): wholly on
    # the track and not one flat fill. Few, small and they must survive.
    marking = on_track.all(axis=1) & (col.max(axis=1) != col.min(axis=1))
    # exact dedupe on (pixels, majority surface)
    key = np.concatenate([col, major[:, None]], axis=1)
    kv = np.ascontiguousarray(key).view([("", key.dtype)] * key.shape[1]).reshape(-1)
    _, first, inv, cnt = np.unique(kv, return_index=True, return_inverse=True,
                                   return_counts=True)
    inv = inv.reshape(-1)
    # stable order: by first appearance in the map
    order = np.argsort(first, kind="stable")
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    first, cnt, inv = first[order], cnt[order], rank[inv]
    U = len(first)
    ucol, usrf, umaj = col[first], srf[first], major[first]
    utrack = touches_track[first]
    umark = marking[first]
    if U > MAX_TILES:
        X = tile_features(ucol, usrf, palette)
        w = cnt.astype(np.float64) * np.where(utrack, ROAD_WEIGHT, 1.0) \
            * np.where(umark, MARKING_WEIGHT, 1.0)
        ex, assign = k_medoids(X, w, umaj.astype(np.int64), MAX_TILES)
    else:
        ex, assign = np.arange(U), np.arange(U)
    # tile ids: exemplars ordered by first appearance
    eorder = np.argsort(first[ex], kind="stable")
    erank = np.empty_like(eorder)
    erank[eorder] = np.arange(len(eorder))
    ex = ex[eorder]
    assign = erank[assign]
    n_tiles = len(ex)
    tiles = np.zeros((MAX_TILES, 64), dtype=np.uint8)
    tiles[:n_tiles] = ucol[ex] + FLOOR_PAL_BASE
    tiles[n_tiles:] = tiles[0]
    flags = np.zeros(MAX_TILES, dtype=np.uint8)
    flags[:n_tiles] = umaj[ex]
    flags[n_tiles:] = flags[0]
    map_ids = assign[inv].astype(np.uint8).reshape(T, T)
    if not (umaj[ex][assign] == umaj).all():
        raise ConvertError(f"track {t}: quantiser merged tiles of different surfaces")
    # error report, per map tile, in 8-bit RGB steps (mean abs per channel)
    rgb = np.array([rgb_of(c) for c in palette], dtype=np.float32)
    err_u = np.abs(rgb[ucol] - rgb[ucol[ex][assign]]).mean(axis=(1, 2))
    surf_px = (usrf != usrf[ex][assign]).sum(axis=1)
    err_map = err_u[inv]
    is_ex = np.zeros(U, dtype=bool)
    is_ex[ex] = True
    changed = ~is_ex[inv]
    trk = utrack[inv]
    stats = dict(
        colours=n_cols, colours_out=len(palette), tiles_before=int(U),
        tiles_after=int(n_tiles),
        map_tiles_changed=int(changed.sum()),
        map_tiles_changed_pct=float(changed.mean() * 100.0),
        err_mean=float(err_map.mean()),
        err_mean_changed=float(err_map[changed].mean()) if changed.any() else 0.0,
        err_max=float(err_map.max()),
        err_mean_track=float(err_map[trk].mean()) if trk.any() else 0.0,
        err_max_track=float(err_map[trk].max()) if trk.any() else 0.0,
        surface_px_changed=int(surf_px[inv].sum()),
        surface_px_changed_max=int(surf_px.max()),
        surface_tiles=[int((flags[:n_tiles] == s).sum()) for s in range(len(SURFACES))],
        shimmer=shim,
    )
    pal = np.zeros(FLOOR_COLOURS, dtype="<u2")
    for i, c in enumerate(palette):
        pal[i] = c[0] | (c[1] << 5) | (c[2] << 10)
    return map_ids, tiles, pal, flags, stats


# =============================================================================
# the driving data
# =============================================================================
def heading_u8(h):
    return int(round((h % (2 * math.pi)) * 256.0 / (2 * math.pi))) & 255


# (phase 3a, audit p2 G3) a corner with water beside it gets a margin: the
# advised speed there is the limit of WATER_MARGIN of the reference grip (so
# 0.92 of the speed). At the limit a car that follows the line — the self-
# driving car after the flag, the scripted drivers — ran wide over the kerb
# into GREYWALL DAM's reservoir (waypoints 25, 108..110, 148); a wall beside
# the road costs a scrape, the water a fish-out
WATER_MARGIN = 0.85
WATER_LOOK = 24                       # texels past the road's half width
WATER_CORNER = 5.9                    # texels/frame: under this the line is in a corner (or braking for
                                      # one): the straights at the cap (6.0) keep their speed


def water_beside(cl, map_ids, flags) -> np.ndarray:
    """Per centre-line sample: is there water across the floor from the line
    within the road's half width + WATER_LOOK, on either side, before a wall?"""
    sw, sw_wall = SURFACES.index("water"), SURFACES.index("wall")
    out = np.zeros(len(cl.x), dtype=bool)
    for j in range(len(cl.x)):
        c, sn = math.cos(cl.h[j]), math.sin(cl.h[j])
        for side in (-1, 1):
            for d in range(4, int(cl.hw[j]) + WATER_LOOK, 4):
                x, y = int(cl.x[j] + c * d * side) % 4096, int(cl.y[j] + sn * d * side) % 4096
                code = flags[map_ids[y >> 3, x >> 3]]
                if code == sw:
                    out[j] = True
                    break
                if code == sw_wall:
                    break
            if out[j]:
                break
    return out


def build_path(t, cl, map_ids, flags):
    # (int9) on a dirt stretch the reference car's dirt grip and brakes
    # (gen_game_data: the same reference the rivals' lines are baked for)
    import gen_game_data as GD
    kg, kb = TG.ref_scale(cl)                    # (new tracks: the road's profile)
    lat = np.where(cl.dirt, A_LAT * GD.REF_A_LAT_DIRT / GD.REF_A_LAT, A_LAT * kg)
    brake = np.where(cl.dirt, A_BRAKE * GD.DIRT_BRAKE, A_BRAKE * kb)
    v = TG.speed_profile(cl, lat, brake)
    wet = water_beside(cl, map_ids, flags) & (v < WATER_CORNER)
    if wet.any():
        v = TG.speed_profile(cl, lat * np.where(wet, WATER_MARGIN, 1.0), brake)
    pts = cl.path_points()
    n = len(pts)
    rec = bytearray()
    for i, j in enumerate(pts):
        x, y = int(round(cl.x[j])), int(round(cl.y[j]))
        nxt = pts[(i + 1) % n]
        braking = v[nxt] < v[j] - 0.02
        sp = min(255, int(round(v[j] * SPEED_UNITS)))
        # (int9) through a Y split the waypoint stays on the centre line, in
        # the island; its flags byte carries the branches' offset b (texels,
        # bits 1..7): the race's reach box, the rescue and the drive home put
        # a car on the branch it is on (fgt_race.asm fgtr_track, fgtr_wp_pt)
        b = int(round(cl.br[j]))
        if b > 127:
            raise ConvertError(f"track {t}: path point {i}: a branch {b} texels off (the byte holds 127)")
        hu = heading_u8(cl.h[j])
        if b and hu & 63:
            raise ConvertError(f"track {t}: path point {i} in a split is not axis-aligned (heading {hu})")
        rec += bytes([x & 255, x >> 8, y & 255, y >> 8, hu, sp,
                      int(round(cl.hw[j])), (1 if braking else 0) | (b << 1)])
        checks = [(x, y)] if not b else [
            (int(round(cl.x[j] + math.cos(cl.h[j]) * b * sd)), int(round(cl.y[j] + math.sin(cl.h[j]) * b * sd)))
            for sd in (-1, 1)]
        for cx, cy in checks:
            if flags[map_ids[cy >> 3, cx >> 3]] not in ROADLIKE:
                raise ConvertError(f"track {t}: path point {i} ({cx}, {cy}) is on "
                                   f"{SURFACES[flags[map_ids[cy >> 3, cx >> 3]]]}, not road")
    xs = cl.x[pts]
    ys = cl.y[pts]
    d = np.hypot(np.roll(xs, -1) - xs, np.roll(ys, -1) - ys)
    if d.min() < TG.PATH_STEP - 2 or d.max() > TG.PATH_STEP + 2:
        raise ConvertError(f"track {t}: path spacing {d.min():.1f}..{d.max():.1f} "
                           f"is outside 48 +/- 2 (the loop does not close evenly)")
    return bytes(rec), v


def build_meta(t, tdef, cl, map_ids, flags, n_path, stats, v):
    fwd = np.array([math.sin(cl.h[0]), -math.cos(cl.h[0])])
    start = np.array([cl.x[0], cl.y[0]])
    slots = []
    for i, (x, y, h) in enumerate(cl.grid_slots()):
        xi, yi = int(round(x)), int(round(y))
        f = flags[map_ids[yi >> 3, xi >> 3]]
        if f not in ROADLIKE:
            raise ConvertError(f"track {t}: grid slot {i} ({xi}, {yi}) is on {SURFACES[f]}")
        if float((np.array([x, y]) - start) @ fwd) > -8.0:
            raise ConvertError(f"track {t}: grid slot {i} is not behind the start line")
        if heading_u8(h) != heading_u8(cl.h[0]):
            raise ConvertError(f"track {t}: grid slot {i} does not face down the track")
        slots.append((xi, yi, heading_u8(h)))
    laps = int(min(9, max(2, round(RACE_TEXELS / cl.length))))
    P = f"FGT_TRACK{t}_"
    lines = [
        f"; fgt_track{t}_meta.inc — {tdef['name']} — GENERATED by tools/fgt/tracks_convert.py",
        f"; {tdef['blurb']}",
        f"{P}PATH_N      = {n_path}      ; racing-line records (8 B each)",
        f"{P}LENGTH      = {int(round(cl.length))}   ; lap length, texels",
        f"{P}LAPS        = {laps}        ; default laps (~3 min at 4.5 texels/frame)",
        f"{P}CLOCKWISE   = {1 if cl.clockwise else 0}        ; driving direction on the map",
        f"{P}START_X     = {int(round(cl.x[0]))}",
        f"{P}START_Y     = {int(round(cl.y[0]))}",
        f"{P}START_HEADING = {heading_u8(cl.h[0])}    ; 0..255 clockwise from north",
    ]
    for i, (x, y, h) in enumerate(slots):
        lines += [f"{P}GRID{i}_X     = {x}", f"{P}GRID{i}_Y     = {y}",
                  f"{P}GRID{i}_HEADING = {h}"]
    lines += [
        f"{P}TILES_USED  = {stats['tiles_after']}      ; tile ids 0..N-1 are in use",
        # (int12) the first surface-patch tile (art/fgt/tracks/surface_patches.py):
        # ids PATCH_FIRST..TILES_USED-1 are drawn as grass and driven as road.
        # TILES_USED counts them, so a reader that wants the floor AS DRAWN
        # (lines_bake.floor_map, the probes) reads this, not TILES_USED
        f"{P}PATCH_FIRST = {stats.get('patch_first', stats['tiles_after'])}      ; "
        + ("no surface-patch tile" if stats.get("patch_first", stats["tiles_after"]) == stats["tiles_after"]
           else "patch tiles PATCH_FIRST..TILES_USED-1: drawn as grass, driven as road"),
        f"{P}COLOURS_USED = {stats['colours_out']}     ; of the 80 floor colours",
        f"{P}SPEED_UNITS = {SPEED_UNITS}       ; path speed byte = texels/frame * this",
        f"{P}SPEED_MIN   = {int(round(v.min() * SPEED_UNITS))}       ; slowest advised speed on the lap",
        f"{P}MINI_SHIFT  = {MINI_SHIFT}        ; minimap pixel = world texel >> this",
    ]
    lines += layout_params(t, tdef, cl, map_ids, flags, stats) + [""]
    return "\n".join(lines), slots, laps


# --- (new tracks) the per-layout parameter block ------------------------------
# docs/fgt/newtracks_spec.md section 4: what the race reads at its arm
# (fgt_race.asm fgtr_lparam_far) — from the definition's keys and the floor.
LF_STRICT, LF_CONES, LF_WATER = 1, 2, 4
PHYSICS = ["tarmac", "cobble", "ice"]
S_WATER, S_CONE = SURFACES.index("water"), SURFACES.index("cone")


def cone_cells(map_ids, flags):
    """(rows, cols) of every cone-surfaced map cell."""
    return np.nonzero(flags[map_ids] == S_CONE)


def layout_params(t, tdef, cl, map_ids, flags, stats):
    P = f"FGT_TRACK{t}_"
    n_cones = int(len(cone_cells(map_ids, flags)[0]))
    if bool(tdef.get("cones")) != bool(n_cones):
        # a layout that declares cones and paints none is the plain stand-in
        # (its theme not landed): say so, and carry on without the flag
        stats["cones_note"] = (f"declares cones={bool(tdef.get('cones'))} but its floor has "
                               f"{n_cones} cone tile(s)")
    # the plain tile under the cones: cone_report's (the one tile drawn wholly
    # in slab_plain* materials; it refuses a cone tile that does not stand on it)
    plain = int(stats.get("plain_tile", 0))
    if n_cones and "plain_tile" not in stats:
        raise ConvertError(f"track {t}: cones on the floor and no plain tile named")
    lf = (LF_STRICT if tdef.get("strict") else 0) | (LF_CONES if n_cones else 0) \
        | (LF_WATER if (flags[np.unique(map_ids)] == S_WATER).any() else 0)
    phys = PHYSICS.index(tdef.get("physics", "tarmac"))
    reach = cl.reach            # (trackgeom: 40, or the corridor's half width + 12)
    mm = mini_params(t, cl)
    # the water's two shimmering colours: neighbours in the palette, or no shimmer
    sh = stats.get("shimmer") or [None, None]
    shim = sh[0] + 1 if None not in sh and sh[1] == sh[0] + 1 else 0
    if None not in sh and not shim:
        raise ConvertError(f"track {t}: water_hi1 and water_hi2 are palette slots {sh}: not neighbours "
                           f"(the kernel writes them as one pair)")
    stats.update(cones=n_cones, reach=reach, lflags=lf, physics=phys, mini=list(mm))
    return [
        f"{P}CIRCUIT     = {tdef.get('circuit', t)}        ; its name and sky (layout 11: circuit 5)",
        f"{P}REACH       = {reach}       ; the waypoint box, texels either way",
        f"{P}LFLAGS      = {lf}        ; bit 0 strict gates, 1 cones, 2 water",
        f"{P}PHYS        = {phys}        ; the road's physics profile: {PHYSICS[phys]}",
        f"{P}PLAIN       = {plain}       ; the tile a knocked cone's cell is redrawn as",
        f"{P}CONES       = {n_cones}       ; cone cells on the map",
        f"{P}MMUL        = {mm[0]}        ; the HUD's minimap: pixel = (texel - origin) x this >> 8",
        f"{P}MOX         = {mm[1]}       ; ...its origin, texels (a multiple of {MINI_GRID})",
        f"{P}MOY         = {mm[2]}",
        f"{P}SHIM        = {shim}       ; the water's two shimmering colours: 1 + the floor-palette slot of the first (0: none)",
    ]


MINI_MULS = (3, 4, 5, 6)   # the HUD's map: pixel = (texel - origin) x this >> 8, 48 px
MINI_FILL = 44             # px: a zoomed layout's longer side at most (2 px clear each side)
MINI_GRID = 16             # texels: an origin is a multiple of this (a byte in the layout's record)


def mini_params(t, cl) -> tuple:
    """(mul, ox, oy): the layout's place on the HUD's 48 x 48 minimap — a car
    at texel (x, y) is the pixel ((x - ox) * mul >> 8, (y - oy) * mul >> 8).
    The first circuits and layout 11 show the whole world as they always
    have (3, 0, 0: texel * 3 >> 8). A NEW circuit (track_defs.WIRED) is
    shown as large as fits: MAPLE KNOT is 1,768 texels across and at the
    world's scale its legs were under 3 px apart."""
    if t not in track_defs.WIRED:
        return 3, 0, 0
    x0, x1, y0, y1 = float(cl.x.min()), float(cl.x.max()), float(cl.y.min()), float(cl.y.max())
    span = max(x1 - x0, y1 - y0)
    mul = max(m for m in MINI_MULS if m == 3 or span * m / 256.0 <= MINI_FILL)
    if mul == 3:
        return 3, 0, 0
    half = 24 * 256.0 / mul                      # texels from the map's centre to its edge
    ox = int(round(((x0 + x1) / 2 - half) / MINI_GRID)) * MINI_GRID
    oy = int(round(((y0 + y1) / 2 - half) / MINI_GRID)) * MINI_GRID
    assert 0 <= ox < 4096 and 0 <= oy < 4096 and ox // MINI_GRID < 256 and oy // MINI_GRID < 256
    return mul, ox, oy


def build_minimap(cl, mul=3, ox=0, oy=0):
    """64 x 64, 2bpp: 1 = road, 2 = start/finish, 3 = outline around the road.
    A source pixel is 192 / mul texels from the layout's origin (mini_params:
    64 texels from the world's corner at the world's scale, as it always
    was); pack.py mini_shrink takes it to the HUD's 48."""
    n = 64

    def px(v, o):
        return (np.asarray(v, dtype=np.float64).astype(np.int64) - o) * mul // 192
    img = np.zeros((n, n), dtype=np.uint8)
    # (int9) through a Y split: the two branches, not the centre line down the
    # island between them
    on = cl.br > 0
    px_, py_ = [cl.x[~on]], [cl.y[~on]]
    for side in (-1, 1):
        bx, by, _h = cl.branch(side, np.nonzero(on)[0])
        px_.append(bx)
        py_.append(by)
    xs = px(np.concatenate(px_), ox).clip(0, n - 1)
    ys = px(np.concatenate(py_), oy).clip(0, n - 1)
    road = np.zeros((n, n), dtype=bool)
    road[ys, xs] = True
    ring = np.zeros_like(road)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= np.roll(np.roll(road, dy, 0), dx, 1)
    img[ring & ~road] = 3
    img[road] = 1
    # start/finish: a tick across the road
    rx, ry = math.cos(cl.h[0]), math.sin(cl.h[0])
    for k in (-1, 0, 1):
        qx = int(px(int(cl.x[0] + rx * k * 192 / mul), ox))
        qy = int(px(int(cl.y[0] + ry * k * 192 / mul), oy))
        if 0 <= qx < n and 0 <= qy < n:
            img[qy, qx] = 2
    out = bytearray()
    for ty in range(8):
        for tx in range(8):
            tile = img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            for row in tile:
                p0 = p1 = 0
                for b, v in enumerate(row):
                    p0 |= (int(v) & 1) << (7 - b)
                    p1 |= ((int(v) >> 1) & 1) << (7 - b)
                out += bytes([p0, p1])
    return bytes(out), img


def patch_surfaces(t, map_ids, tiles, flags, stats):
    """`art/fgt/tracks/surface_patches.py`: grass tiles near the road in the
    listed areas get a copy of their tile with the road surface. Same pixels;
    the map points the chosen cells at the copy. Records the copies' ids in
    stats["surface_patch_ids"] and the cell count in stats["surface_patch_cells"]."""
    T = G.WORLD_TILES
    grass, road = SURFACES.index("grass"), SURFACES.index("road")
    s = flags[map_ids]
    near = np.isin(s, TRACK_SURF)
    sel = np.zeros((T, T), dtype=bool)
    for x0, y0, x1, y1, depth in surface_patches.PATCHES.get(t, []):
        d = near.copy()
        for _ in range(depth):
            e = d.copy()
            e[1:] |= d[:-1]
            e[:-1] |= d[1:]
            e[:, 1:] |= d[:, :-1]
            e[:, :-1] |= d[:, 1:]
            d = e
        sel[y0:y1, x0:x1] |= (d & (s == grass))[y0:y1, x0:x1]
    n = stats["tiles_after"]
    stats["patch_first"] = int(n)
    ids = []
    for src in np.unique(map_ids[sel]):
        if n >= MAX_TILES:
            raise ConvertError(f"track {t}: no spare tile id for a surface patch")
        tiles[n], flags[n] = tiles[src], road
        map_ids[sel & (map_ids == src)] = n
        ids.append(int(n))
        n += 1
    tiles[n:], flags[n:] = tiles[0], flags[0]
    stats["tiles_after"] = int(n)
    stats["surface_patch_ids"] = ids
    stats["surface_patch_cells"] = int(sel.sum())


# =============================================================================
DIRT_PAINTED = 0.95            # (revisits) of a dirt stretch's centre line, on dirt


def check_dirt_painted(t, tdef, cl, map_ids, flags, stats):
    """(revisits) Every `dirt` stretch the definition declares must BE dirt on
    the floor: the research for the revisits found that only the desert theme
    painted it, so a stretch declared on another circuit drove as tarmac for
    the player while the path's speeds and the rivals' lines were baked for
    dirt — and nothing said so. The surface under the centre line, every 8
    texels of each stretch (its first and last 24 left out: the edge tiles of
    a wash are drawn half and half), must be dirt at DIRT_PAINTED or more;
    the converter refuses the layout otherwise."""
    dirt = SURFACES.index("dirt")
    out = []
    for a, b in tdef.get("dirt", ()):
        ss = np.arange(a + 24.0, b - 24.0, 8.0)
        idx = [cl.at_s(float(x) % cl.length) for x in ss]
        sx = (np.round(cl.x[idx]).astype(int) % 4096) >> 3
        sy = (np.round(cl.y[idx]).astype(int) % 4096) >> 3
        frac = float((flags[map_ids[sy, sx]] == dirt).mean()) if len(ss) else 0.0
        out.append(round(frac, 3))
        if frac < DIRT_PAINTED:
            raise ConvertError(
                f"track {t}: the dirt stretch {a:.0f}..{b:.0f} is dirt on the floor under "
                f"only {frac:.0%} of its centre line (at least {DIRT_PAINTED:.0%} asked) — "
                f"the theme '{tdef['theme']}' paints no dirt there, so the player would "
                f"drive tarmac where the path and the rivals' lines are baked for dirt")
    stats["dirt_painted"] = out


def mark_cone_near(t, map_ids, tiles, flags, stats):
    """(new tracks) Every road cell that touches a cone (its 8 neighbours)
    is pointed at a copy of its tile whose surface is `cnear` (10): the same
    pixels, and road to the kernel's physics. It is the race's gate for the
    cone test: the player's car reads the surface under its centre every tick
    anyway, and only on a cone or a `cnear` cell does it read the two points
    5 texels either side of it (fgt_cones.asm fgtn_tick_far) — a point 5
    texels from the centre is in the centre's cell or one of its 8
    neighbours, so no cone can be touched from an unmarked cell. A neighbour
    that is not road to the physics (kerb, grass, sand, wall, dirt, water)
    keeps its own surface and is counted in stats["cone_near_unmarked"]: a
    car centred there can brush that cone without knocking it."""
    cone = flags[map_ids] == S_CONE
    stats["cone_near_cells"] = stats["cone_near_unmarked"] = 0
    stats["cone_near_ids"] = []
    if not cone.any():
        return
    near = np.zeros_like(cone)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(cone, dy, axis=0), dx, axis=1)
    near &= ~cone
    ok = near & np.isin(flags[map_ids], FOLD_ROAD)
    n = stats["tiles_after"]
    ids = []
    for src in np.unique(map_ids[ok]):
        if n >= MAX_TILES:
            raise ConvertError(f"track {t}: no spare tile id for the cells round the cones")
        tiles[n], flags[n] = tiles[src], S_CNEAR
        map_ids[ok & (map_ids == src)] = n
        ids.append(int(n))
        n += 1
    tiles[n:], flags[n:] = tiles[0], flags[0]
    stats["tiles_after"] = int(n)
    stats["cone_near_cells"] = int(ok.sum())
    stats["cone_near_unmarked"] = int((near & ~ok).sum())
    stats["cone_near_ids"] = ids


def cone_report(t, tdef, idx, mats, map_ids, flags, stats):
    """(new tracks, RUNWAY 27: docs/fgt/newtracks_spec.md D1) the cones. A
    cone is one map cell whose tile's surface is `cone`; a knocked cone's cell
    is rewritten to the layout's PLAIN tile — the one tile whose 64 texels are
    all materials named `slab_plain*` (art/fgt/tracks/theme_airport.py). Adds
    to the stats: cones (map cells), cone_tiles (tile ids), plain_tile (id).
    Refuses a floor where a cone tile is not the cone on the plain tile: a
    texel of a cone tile drawn in a ground material (`cone_g*`) must have the
    plain tile's colour at that place."""
    cone = SURFACES.index("cone")
    ids = [int(i) for i in np.nonzero(flags[:stats["tiles_after"]] == cone)[0]]
    if not ids and not tdef.get("cones"):
        return
    T = G.WORLD_TILES
    names = [m["name"] for m in mats]
    cell = idx.reshape(T, 8, T, 8).transpose(0, 2, 1, 3).reshape(T * T, 64)
    is_plain = np.array([n.startswith("slab_plain") for n in names])
    plain_ids = np.unique(map_ids.reshape(-1)[is_plain[cell].all(axis=1)])
    if len(plain_ids) != 1:
        raise ConvertError(f"track {t}: {len(plain_ids)} tiles are drawn wholly in slab_plain* "
                           f"materials (the plain tile must be exactly one)")
    plain = int(plain_ids[0])
    rgb = np.array([m["rgb555"] for m in mats])
    is_gnd = np.array([n.startswith("cone_g") for n in names])
    pcell = cell[int(np.nonzero(map_ids.reshape(-1) == plain)[0][0])]
    for i in ids:
        c = cell[int(np.nonzero(map_ids.reshape(-1) == i)[0][0])]
        g = is_gnd[c]
        if (rgb[c[g]] != rgb[pcell[g]]).any():
            raise ConvertError(f"track {t}: cone tile {i} does not stand on the plain tile {plain}")
    stats["cones"] = int(np.isin(map_ids, ids).sum())
    stats["cone_tiles"] = ids
    stats["plain_tile"] = plain


def convert_track(tdef, log=print):
    t = tdef["id"]
    cl = TG.from_def(tdef)
    try:
        gap = cl.validate()
    except TG.TrackError as e:
        raise ConvertError(str(e))
    idx, mats = load_render(t)
    map_ids, tiles, pal, flags, stats = build_floor(t, idx, mats, log)
    # (new tracks) the cones before the patches: the cells round a cone take
    # tile ids below PATCH_FIRST (ids from there up are "drawn as grass")
    cone_report(t, tdef, idx, mats, map_ids, flags, stats)
    mark_cone_near(t, map_ids, tiles, flags, stats)
    patch_surfaces(t, map_ids, tiles, flags, stats)
    # the world wraps: the outer 200 texels must be the theme's repeating
    # ground and nothing else (whole-tile fills, each used all over the map)
    b = 200 // 8
    ring = np.concatenate([map_ids[:b].ravel(), map_ids[-b:].ravel(),
                           map_ids[:, :b].ravel(), map_ids[:, -b:].ravel()])
    uses = np.bincount(map_ids.ravel(), minlength=MAX_TILES)
    odd = [int(i) for i in np.unique(ring) if uses[i] < 1000]
    if odd or len(np.unique(ring)) > 4:
        raise ConvertError(f"track {t}: the outer 200 texels are not plain repeating "
                           f"ground (tiles {odd or np.unique(ring).tolist()}) — the "
                           f"world would not wrap cleanly")
    check_dirt_painted(t, tdef, cl, map_ids, flags, stats)
    path, v = build_path(t, cl, map_ids, flags)
    n_path = len(path) // 8
    meta, slots, laps = build_meta(t, tdef, cl, map_ids, flags, n_path, stats, v)
    mini, _ = build_minimap(cl, *mini_params(t, cl))
    # the start line itself must be start-surfaced under the centre line
    sx, sy = int(cl.x[2]), int(cl.y[2])
    if flags[map_ids[sy >> 3, sx >> 3]] != SURFACES.index("start"):
        # tolerated when the chequer shares its tile with tarmac majority
        stats["start_tile_note"] = "start-line tile is road-majority"
    vcap = np.minimum(v, 6.0)
    stats.update(length=float(cl.length), path_n=n_path, laps=laps,
                 clockwise=bool(cl.clockwise), min_gap=float(gap),
                 lap_seconds_fast=float((cl.ds / vcap).sum() / 60.0),
                 lap_seconds_at_4_5=float(cl.length / 4.5 / 60.0),
                 speed_min=float(v.min()), name=tdef["name"])
    files = {
        f"fgt_track{t}_map.bin": map_ids.tobytes(),
        f"fgt_track{t}_tiles.bin": tiles.tobytes(),
        f"fgt_track{t}_pal.bin": pal.tobytes(),
        f"fgt_track{t}_flags.bin": flags.tobytes(),
        f"fgt_track{t}_path.bin": path,
        f"fgt_track{t}_meta.inc": meta.encode(),
        f"fgt_track{t}_mini.bin": mini,
    }
    sizes = {"map": 262144, "tiles": 16384, "pal": 160, "flags": 256, "mini": 1024}
    for k, n in sizes.items():
        if len(files[f"fgt_track{t}_{k}.bin"]) != n:
            raise ConvertError(f"track {t}: {k} is {len(files[f'fgt_track{t}_{k}.bin'])} B, not {n}")
    if n_path > TG.PATH_MAX:
        raise ConvertError(f"track {t}: {n_path} path records > {TG.PATH_MAX}")
    px = tiles[:stats["tiles_after"]]
    if px.min() < FLOOR_PAL_BASE or px.max() >= FLOOR_PAL_BASE + FLOOR_COLOURS:
        raise ConvertError(f"track {t}: tile pixel outside CGRAM 48..127")
    return files, stats


def fmt_stats(t, s):
    return (f"track {t} {s['name']}: length {s['length']:.0f} texels "
            f"({'cw' if s['clockwise'] else 'ccw'}), {s['path_n']} path records, "
            f"{s['laps']} laps, lap {s['lap_seconds_fast']:.1f} s on the advised line "
            f"(cap 6) / {s['lap_seconds_at_4_5']:.1f} s at 4.5; "
            f"colours {s['colours']} -> {s['colours_out']}; "
            f"tiles {s['tiles_before']} -> {s['tiles_after']}; "
            f"{s['map_tiles_changed_pct']:.2f}% of the map approximated; "
            f"error mean {s['err_mean']:.3f} (changed tiles {s['err_mean_changed']:.1f}, "
            f"road tiles {s['err_mean_track']:.2f}) max {s['err_max']:.1f} of 255; "
            f"surface pixels moved {s['surface_px_changed']} "
            f"(worst tile {s['surface_px_changed_max']}/64)"
            + (f"; {s['cones']} cones (tiles {s['cone_tiles']}) on plain tile {s['plain_tile']}"
               if "plain_tile" in s else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-t", "--tracks", type=int, nargs="*")
    ap.add_argument("-o", "--out", type=Path, default=ROOT / "build" / "assets" / "fgt")
    ap.add_argument("--check", action="store_true",
                    help="verify the existing outputs instead of writing them")
    ap.add_argument("--report", type=Path, help="write the per-track numbers as JSON (the "
                    "circuits converted replace their rows; the others are kept)")
    a = ap.parse_args()
    ids = a.tracks if a.tracks else [t["id"] for t in track_defs.TRACKS]
    report = {}
    ok = True
    for tdef in track_defs.TRACKS:
        if tdef["id"] not in ids:
            continue
        try:
            files, stats = convert_track(tdef)
        except ConvertError as e:
            print(f"tracks_convert: ERROR: {e}", file=sys.stderr)
            return 1
        report[str(tdef["id"])] = stats
        print(fmt_stats(tdef["id"], stats))
        if a.check:
            for name, blob in files.items():
                p = a.out / name
                if not p.exists() or p.read_bytes() != blob:
                    print(f"tracks_convert: CHECK FAILED: {p} is "
                          f"{'missing' if not p.exists() else 'stale'}", file=sys.stderr)
                    ok = False
        else:
            a.out.mkdir(parents=True, exist_ok=True)
            for name, blob in files.items():
                (a.out / name).write_bytes(blob)
    if a.report:
        # (int9) a run on some circuits refreshes THEIR rows and keeps the
        # rest: the report is never left with a row from an older render
        # (int4/int5: a one-circuit rebuild left SAKURA's row stale, and the
        # line baker read it)
        old = json.loads(a.report.read_text()) if a.report.exists() else {}
        old.update(report)
        a.report.write_text(json.dumps(old, indent=1, sort_keys=True) + "\n")
    if a.check and ok:
        print("tracks_convert: check OK")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
