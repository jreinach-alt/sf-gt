#!/usr/bin/env python3
"""lines_bake.py — SUPERFORGE GT: the rivals' racing lines, baked at build time.

    python3 tools/fgt/lines_bake.py OUTDIR INCDIR      # the blobs + the equates
    python3 tools/fgt/lines_bake.py --report [--png DIR]

The rivals do not steer: on every circuit the build works out a few complete
lines, each with its own speed profile, and the kernel FOLLOWS them
(engine/features/fgt_race/fgt_lines.asm). docs/fgt/baked_lines_spike.md is
the spike that proved it on one circuit; docs/fgt/design.md §1.2 the system.

STATIONS. A lap is cut into S = ceil(L / 16) stations (rounded up to even),
each L / S texels of the CENTRE line (15.8 .. 16.0). A rival's progress is a
station and a fraction of one (4096 = a station), so every line shares the
station index and changing line is a change of lateral offset.

THE CENTRE, COMPACTLY. One byte a station: H[i], the heading of the chord
from station i to i + 1 in 256ths of a turn. The kernel's centre point is a
CHECKPOINT every 16 stations (the true point, 12.4 texels) plus 16 texels
along each chord's heading after it — the chord IS the 8.8 forward unit
(fgt_sin), so the point costs two table reads and two adds a station. The
bake picks each H so the point stays on the true centre (the error a chord
leaves is carried into the next: within a quarter texel), and puts the line
offsets on the kernel's own points. The right of travel at a station is that
of the tangent between the chords either side (the half-way heading, which
fgt_sin's 1024 steps a turn hold exactly).

LINES. Three real lines (INSIDE, MIDDLE, WIDE), each an offset from the
centre in quarter texels at every station, set by its nearest bend — toward
the bend's inside (or outside) by `bend` texels through it, by `lane` on the
straights (int9: the same on a widened straight — its extra width is the
player's room) — smoothed and kept MARGIN inside the road's edge. Two LANES more:
constant offsets either side of the centre (the grid's two columns), which
the cars start on and leave for their own line one at a time once past the
start line (the start maneuver: nobody crosses the road at the green).
Every texel of every line and lane, and six either side of it, is checked on
the circuit's own floor as the kernel interpolates it, with any surface patch
counted as the grass it was drawn as.

SPEED. Each line's speed comes from ITS OWN curvature (tracks_convert's
reference car, a braking pass along its own length), converted to
centre-line units, stored per CELL of two stations as the minimum over the
cell and the next, in 32nds of a texel a tick. On the circuit's DIRT (int9:
track_defs `dirt`, centre-line distances) the reference car's grip is its
dirt grip (gen_game_data.REF_A_LAT_DIRT) and its brakes DIRT_BRAKE of
tarmac's; the dirt CELLS — every cell whose code's span (it and the next)
touches dirt — are one or (revisits) two runs per layout, FGT_LN_T<t>_DF ..
_DT and _DF2 .. _DT2 (exclusive; an empty run is 0, 0):
there the kernel scales the code by the car's dirt pace (CF_AISPDD) and the
car pulls DIRT_PULL of its tarmac pull (fgt_lines.asm fgtl_pace, fgtl_tick).

PASSING. Per PAIR of real lines and cell: how many cells ahead the two stay
at least PASS_SEP texels apart (a pass on the other line is safe while it
lasts). Every pair, so a car on any line can pass a car on any other.

WAYPOINTS. Per waypoint: the station where a follower reaches it (within
the layout's reach of it along the lap, as fgtr_track's box finds one).

MANEUVERS. One S-curve, 256 bytes ((1 + cos pi x) / 2) and its slope shape;
a move of M quarter texels runs over the shortest of 64 .. 512 texels whose
steepest slope pi M / (2 run) is within the kind's limit.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT / "art" / "fgt" / "tracks"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART))
import trackgeom as TG      # noqa: E402
import track_defs           # noqa: E402
import gen_game_data as GD  # noqa: E402
from gen_tables import sin_table   # noqa: E402

BAKED = tuple(range(len(track_defs.TRACKS)))   # every layout: (revisits) the six
                             # circuits' first visits, then their revisits
STATION = 16                 # texels of centre line a station (nominal)
SF_ONE = STATION * 256       # progress units a station (1/256 texel)
CELL = 2                     # stations a speed / passing cell
BLOCK = 16                   # stations between centre checkpoints
A_LAT = 0.06                 # tracks_convert.py's reference car
A_BRAKE = 0.07
V_TOP = 8.0
A_LAT_DIRT = A_LAT * GD.REF_A_LAT_DIRT / GD.REF_A_LAT   # (int9) the reference car on dirt
A_BRAKE_DIRT = A_BRAKE * GD.DIRT_BRAKE
SPEED_UNITS = 32
MARGIN = 11.0                # texels a line stays inside the road's edge
GAUSS = 48.0                 # texels: the smoothing of a line's shape
PASS_SEP = 15.0              # texels between two lines for two cars to run abreast
PASS_CAP = 255               # cells: a window byte
MAN_SLOPE = {"gentle": 0.075, "firm": 0.13}
MAN_FAST = 4 * 256
MAN_RUNS = (6, 7, 8, 9)      # log2 of the runs: 64 .. 512 texels
# (new tracks) the waypoint reach is the layout's: trackgeom CenterLine.reach
# (the kernel's US_WPREACH, from the same number through the layout's record)
CHECK_OFF = 6.0              # texels either side of a line the floor check reads
FLOOR_PAD = 2.0              # ...and texels more a line keeps off the floor's edge

# name, bend (texels toward the inside; - = out wide), lane (texels on a
# straight, toward the nearest bend's inside side), how a past bend counts
# against the next one when choosing the side
LINES = [
    ("INSIDE", 12.0, 8.0, 1.0),
    ("MIDDLE", 5.0, -8.0, 1.0),
    ("WIDE", -10.0, -8.0, 1.0),
]
NL = len(LINES)
PAIRS = [(0, 1), (0, 2), (1, 2)]          # pair (a, b) is index a + b - 1
# the two lanes: lines NL and NL + 1, a constant offset (texels, + right of
# travel) — a texel inside the grid's columns (trackgeom GRID_LAT, which is
# 12: the floor's edge on the tightest bends leaves 11 + CHECK_OFF): slot 0
# (pole) is left, and each car eases the texel onto its lane at the green
LANES = [("LEFT", -(TG.GRID_LAT - 1)), ("RIGHT", TG.GRID_LAT - 1)]
NLL = NL + len(LANES)
# grid place -> line: car 5 (pole, quickest) .. car 1 (slowest) — the owner's
# "the slower, less tuned cars take wider, unoptimized turns, while the faster
# cars hold the inside": the two quickest on INSIDE, the middle car on
# MIDDLE, the two slowest on WIDE
LINE_BY_CAR = [0, 2, 2, 1, 0, 0]
MAX_DIRT_RUNS = 2            # (revisits) runs of dirt cells a layout may have
MERGE = 4                    # stations past the start line before a car leaves
                             # its lane for its line (fgt_lines.asm FGT_LN_MERGE)

SIN = list(struct.unpack("<1024h", sin_table()))


class BakeError(Exception):
    pass


# ---- the kernel's arithmetic (fgt_lines.asm), in integers -------------------
def s16(v: int) -> int:
    v &= 0xFFFF
    return v - 65536 if v >= 32768 else v


def chord(h: int) -> tuple:
    """station i -> i + 1 in 12.4 texels: 16 texels along heading h (the 8.8
    forward unit, (sin, -cos), is numerically the 12.4 step of 16 texels)."""
    return SIN[(4 * h) & 1023], -SIN[(4 * h + 256) & 1023]


def tangent(h0: int, h1: int) -> int:
    """the heading half-way between two chords, 1024ths of a turn."""
    d = ((h1 - h0 + 128) & 255) - 128
    return (4 * h0 + 2 * d) & 1023


def normal(h0: int, h1: int) -> tuple:
    """the right of travel at the station between chords h0 and h1: (cos t,
    sin t), 8.8."""
    t = tangent(h0, h1)
    return SIN[(t + 256) & 1023], SIN[t]


def dn(d: int, n: int) -> int:
    """fgtl_dn: (|d| * |n|) >> 6, signed — d quarter texels, n 8.8 — 12.4."""
    d, n = s16(d), s16(n)
    neg = (d < 0) != (n < 0)
    md, mn = abs(d), abs(n)
    r = md << 2 if mn >= 256 else (md * mn) >> 6
    return -r if neg else r


def fmul(d: int, f: int) -> int:
    """fgtl_lerp: (d * f) >> 8 toward zero, |d| < 512, f 0..255."""
    d = s16(d)
    m = abs(d)
    r = (((m & 255) * f) >> 8) + (f if m & 256 else 0)
    return -r if d < 0 else r


def sample(cl, arr, s, angle=False):
    """a dense per-sample array at arcs s (texels from the start line),
    linearly between the samples either side (headings the short way)."""
    u = (np.asarray(s, dtype=float) % cl.length) / cl.ds
    j = np.floor(u).astype(int) % cl.n
    k = (j + 1) % cl.n
    f = u - np.floor(u)
    a, b_ = arr[j], arr[k]
    if angle:
        d = (b_ - a + math.pi) % (2 * math.pi) - math.pi
        return a + d * f
    return a + (b_ - a) * f


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bends(cl):
    """(start, end, sign) runs of the dense samples with curvature."""
    sgn = np.sign(cl.k).astype(int)
    out = []
    i, n = 0, cl.n
    while i < n:
        if sgn[i] == 0:
            i += 1
            continue
        j = i
        while j < n and sgn[j] == sgn[i]:
            j += 1
        out.append([i, j, int(sgn[i])])
        i = j
    if len(out) > 1 and out[0][0] == 0 and out[-1][1] == n and out[0][2] == out[-1][2]:
        out[0][0] = out[-1][0] - n
        out.pop()
    return out


def nearest_side(cl, bl, past_weight):
    n, ds = cl.n, cl.ds
    idx = np.arange(n)
    best = np.full(n, 1e9)
    side = np.zeros(n, dtype=int)
    dist = np.full(n, 1e9)
    for a, b, s in bl:
        for shift in (-n, 0, n):
            a2, b2 = a + shift, b + shift
            ahead = np.clip(a2 - idx, 0, None) * ds
            behind = np.clip(idx - (b2 - 1), 0, None) * ds
            d = np.maximum(ahead, behind)
            eff = np.where(behind > 0, behind * past_weight, ahead)
            m = eff < best
            best[m] = eff[m]
            side[m] = s
            dist[m] = d[m]
    return side, dist


def gauss_smooth(v, sigma):
    n = len(v)
    r = int(3 * sigma)
    x = np.arange(-r, r + 1)
    w = np.exp(-0.5 * (x / sigma) ** 2)
    w /= w.sum()
    ext = np.concatenate([v[-r:], v, v[:r]])
    return np.convolve(ext, w, mode="valid")[:n]


def floor_room(cl, t):
    """per dense sample: how far a line may go either side of the centre —
    the road's half width less MARGIN, and never nearer the floor's own
    edge (the first grass, sand or wall texel along the right of travel,
    read off the map) than CHECK_OFF + FLOOR_PAD: the painted edge sits on
    8-texel tiles and the kernel draws chords, so the floor, not the
    nominal width, is what a line is checked against. Smoothed, so a line
    held off a narrow place bends gently."""
    surf = floor_map(t)
    out = []
    for sgn in (-1.0, 1.0):
        r = np.full(cl.n, 40.0)
        for d in np.arange(0.0, 40.0, 0.5)[::-1]:
            x = cl.x + np.cos(cl.h) * d * sgn
            y = cl.y + np.sin(cl.h) * d * sgn
            s = surf[(np.floor(y).astype(int) % 4096) >> 3, (np.floor(x).astype(int) % 4096) >> 3]
            # (new tracks) ...or a cone: a rival drives through one, so its
            # line is kept off them (code 9; 10, the cells round one, is road)
            r = np.where(((s >= 2) & (s <= 4)) | (s == 9), d, r)
        r = np.minimum(r - CHECK_OFF - FLOOR_PAD, cl.hw - MARGIN)
        # (int9) through a split a line is an offset from its BRANCH's centre,
        # and the floor read from the centre line meets the island: the
        # branch's own half width less the margin (check_surface reads every
        # line on the floor as the kernel draws it)
        r = np.where(cl.br > 0, cl.hw - MARGIN, r)
        # smooth, and never over the raw room: the least over 3 sigma either
        # way, then the Gaussian (each sample an average of values that are
        # all at most the raw room there)
        w = int(3 * GAUSS / cl.ds)
        ext = np.concatenate([r[-w:], r, r[:w]])
        from numpy.lib.stride_tricks import sliding_window_view
        m = sliding_window_view(ext, 2 * w + 1).min(axis=1)
        out.append(gauss_smooth(m, GAUSS / cl.ds))
    return out[0], out[1]


def line_offsets(cl, bend, lane, past_weight, room):
    """a line's offset per dense sample, texels, + = right of travel."""
    side, dist = nearest_side(cl, bends(cl), past_weight)
    t = smoothstep(1.0 - dist / 160.0)
    # (int9) a widened straight (track_defs `widths`) keeps the lines where
    # they were: the rivals drive exactly as on int7 (the station blob
    # re-bakes byte-identical), so SUNSET BAY's two fields race as they were
    # designed, and the extra width is the player's room. (Spreading the
    # lanes by the extra half width was tried; it changed where every rival
    # drives on five straights for no measured gain — the record, §7 "int9".)
    g = side * (lane + (bend - lane) * t)
    left, right = room
    for _ in range(4):
        g = gauss_smooth(g, GAUSS / cl.ds)
        g = np.clip(g, -left, right)
    return g


def dense_line(cl, g):
    return cl.x + np.cos(cl.h) * g, cl.y + np.sin(cl.h) * g


def line_speed(cl, g):
    """advised speed along a line, per dense sample, in CENTRE-line units."""
    x, y = dense_line(cl, g)
    dx = np.roll(x, -1) - np.roll(x, 1)
    dy = np.roll(y, -1) - np.roll(y, 1)
    seg = np.hypot(dx, dy) / 2.0
    h = np.arctan2(dx, -dy)
    dh = (np.roll(h, -1) - np.roll(h, 1) + math.pi) % (2 * math.pi) - math.pi
    dh = gauss_smooth(dh / 2.0, 4.0)
    kap = np.abs(dh) / np.maximum(seg, 1e-6)
    kg, kb = TG.ref_scale(cl)                              # (new tracks: the road's profile)
    a_lat = np.where(cl.dirt, A_LAT_DIRT, A_LAT * kg)      # (int9: the dirt's grip)
    a_brk = np.where(cl.dirt, A_BRAKE_DIRT, A_BRAKE * kb)
    v = np.where(kap > 1e-9, np.sqrt(a_lat / np.maximum(kap, 1e-9)), V_TOP)
    v = np.minimum(v, V_TOP)
    n = cl.n
    for _ in range(2):
        for i in range(n - 1, -1, -1):
            nxt = v[(i + 1) % n]
            lim = math.sqrt(nxt * nxt + 2 * a_brk[i] * seg[i])
            if v[i] > lim:
                v[i] = lim
    k = seg / cl.ds
    return v / k, v, k


class Baked:
    pass


def centre(b):
    """H (a chord heading a station), the checkpoints C, the kernel's centre
    points P (12.4, wrapping 16 bits) — and the true points T."""
    S = b.S
    T = np.stack([sample(b.cl, b.cl.x, b.st_s), sample(b.cl, b.cl.y, b.st_s)], axis=1)   # texels
    H = np.zeros(S, dtype=int)
    C = []
    P = [None] * (S + 1)
    for i in range(S):
        if i % BLOCK == 0:
            cp = (int(round(T[i][0] * 16)) & 0xFFFF, int(round(T[i][1] * 16)) & 0xFFFF)
            C.append(cp)
            P[i] = cp
        # the chord whose end is nearest the true next point (the error a
        # chord leaves is carried: P[i] is where the kernel's point IS)
        tx, ty = T[(i + 1) % S] * 16
        px, py = s16(P[i][0]), s16(P[i][1])
        wx = ((tx - px + 32768) % 65536) - 32768
        wy = ((ty - py + 32768) % 65536) - 32768
        h0 = int(round(math.atan2(wx, -wy) / (2 * math.pi) * 256)) & 255
        best = None
        for h in (h0 - 1, h0, h0 + 1):
            cx, cy = chord(h & 255)
            e = (wx - cx) ** 2 + (wy - cy) ** 2
            if best is None or e < best[0]:
                best = (e, h & 255)
        H[i] = best[1]
        if i + 1 == S:
            P[S] = C[0]
        elif (i + 1) % BLOCK == 0:
            P[i + 1] = (int(round(T[i + 1][0] * 16)) & 0xFFFF, int(round(T[i + 1][1] * 16)) & 0xFFFF)
        else:
            cx, cy = chord(H[i])
            P[i + 1] = ((P[i][0] + cx) & 0xFFFF, (P[i][1] + cy) & 0xFFFF)
    b.H, b.C, b.P, b.T = H, C, P, T
    # the right of travel at each station (the tangent between its chords)
    b.N = [normal(H[(i - 1) % S], H[i]) for i in range(S)]
    b.N.append(b.N[0])
    # how far the kernel's centre is from the true one (texels), and the
    # largest change of chord a checkpoint makes (its last chord's length)
    err = [math.hypot(((s16(P[i][0]) - T[i][0] * 16 + 32768) % 65536 - 32768) / 16,
                      ((s16(P[i][1]) - T[i][1] * 16 + 32768) % 65536 - 32768) / 16) for i in range(S)]
    b.cerr = max(err)
    lens = [math.hypot(s16(P[i + 1][0] - P[i][0]), s16(P[i + 1][1] - P[i][1])) / 16 for i in range(S)]
    b.chord_range = (min(lens), max(lens))


def dfull(b, li, i) -> int:
    """line li's offset from the centre at station i as the kernel works it
    out (fgtl_br): the baked byte, plus through a split the branch's offset
    on that line's side (quarter texels)."""
    return b.D[li][i] + b.side[li] * b.B[i % b.S]


def kernel_point(b, li, i, f, lat_q=0):
    """where the kernel puts a car on line li at station i, fraction f
    (0..255), lat_q quarter texels off it: 12.4 (x, y) — fgtl_station /
    fgtl_step / fgtl_place repeated."""
    S = b.S
    d0, d1 = dfull(b, li, i), dfull(b, li, i + 1)
    n0, n1 = b.N[i], b.N[i + 1]
    p0, p1 = b.P[i], b.P[i + 1]
    qx, qy = (p0[0] + dn(d0, n0[0])) & 0xFFFF, (p0[1] + dn(d0, n0[1])) & 0xFFFF
    qdx = (p1[0] + dn(d1, n1[0]) - qx) & 0xFFFF
    qdy = (p1[1] + dn(d1, n1[1]) - qy) & 0xFFFF
    x = (qx + fmul(qdx, f)) & 0xFFFF
    y = (qy + fmul(qdy, f)) & 0xFFFF
    if lat_q:
        nfx = (n0[0] + fmul((n1[0] - n0[0]) & 0xFFFF, f)) & 0xFFFF
        nfy = (n0[1] + fmul((n1[1] - n0[1]) & 0xFFFF, f)) & 0xFFFF
        x = (x + dn(lat_q, nfx)) & 0xFFFF
        y = (y + dn(lat_q, nfy)) & 0xFFFF
    return x, y


def floor_map(t):
    """the circuit's surface under every 8-texel tile, with patch tiles counted
    as the grass they were drawn as (ids from the meta's PATCH_FIRST up).

    The tile count is the converter's own for THIS build (fgt_trackN_meta.inc,
    written beside the map), not art/fgt/tracks/tracks_report.json: that file
    is rewritten only by a full build_all.py, so a circuit re-rendered on its
    own leaves it stale, and a stale (low) count reads the newest tiles —
    phase 2's SAKURA RING: the start line and the grid boxes — as grass."""
    adir = ROOT / "build" / "assets" / "fgt"
    mp = np.frombuffer((adir / f"fgt_track{t}_map.bin").read_bytes(), dtype=np.uint8).reshape(512, 512)
    fl = np.frombuffer((adir / f"fgt_track{t}_flags.bin").read_bytes(), dtype=np.uint8)
    meta = (adir / f"fgt_track{t}_meta.inc").read_text()
    # (int12) the patch tiles are PATCH_FIRST..TILES_USED-1: TILES_USED
    # counts them, so `mp >= TILES_USED` (int11 and before) marked none of
    # GRAND CIRCUIT's 383 patch cells — every line was checked with them as road
    first = int(re.search(rf"^FGT_TRACK{t}_PATCH_FIRST\s*=\s*(\d+)", meta, re.M).group(1))
    surf = fl[mp].astype(int)
    surf[mp >= first] = 2
    return surf


def check_surface(b, step=16):
    """every line and lane as the kernel draws it (every 1/16 of a station),
    and CHECK_OFF texels either side: samples off the tarmac (grass, sand,
    wall). Returns {name: (bad, total, first stations off)}."""
    surf = floor_map(b.t)
    out = {}
    for li, name in enumerate(b.names):
        bad = tot = 0
        where = []
        for i in range(b.S):
            for f in range(0, 256, step):
                for off in (-CHECK_OFF, 0.0, CHECK_OFF):
                    x, y = kernel_point(b, li, i, f, int(round(off * 4)))
                    s = surf[(y >> 7) & 511, (x >> 7) & 511]
                    tot += 1
                    if 2 <= s <= 4 or s == 9:       # (new tracks: or on a cone)
                        bad += 1
                        if len(where) < 5 and (not where or where[-1] != i):
                            where.append(i)
        out[name] = (bad, tot, where)
    return out


XLEAD = 32                   # stations before a split no change of line may
                             # cross between its branches (the longest
                             # maneuver's run, 512 texels: fgt_lines.asm
                             # FGT_LN_XLEAD)


def split_sides(b):
    """(int9) a Y split: B[i], the branches' offset at each station (quarter
    texels, 0 off it), the stations it spans (S0, N: B > 0 on S0 .. S0+N-1),
    and each line's and lane's branch (side -1 left of travel, +1 right) —
    INSIDE takes the branch on the inside of the first bend after the merge,
    MIDDLE and WIDE the other; the LEFT lane the left, RIGHT the right. The
    kernel needs the right of travel exactly 0 or +-1.0 at every station of
    it and the one either side (fgtl_dn's 16-bit path): asserted. No split:
    B all 0, every side +1, N 0."""
    cl, S = b.cl, b.S
    b.B = np.array([int(round(float(sample(cl, cl.br, s)) * 4)) for s in b.st_s], dtype=int)
    b.side = [1] * NLL
    b.S0, b.SN = 0, 0
    if not cl.splits:
        return
    if len(cl.splits) > 1:
        raise BakeError(f"track {b.t}: one split a circuit (fgt_lines.asm's LB_BS / LB_BN)")
    on = np.nonzero(b.B > 0)[0]
    b.S0, b.SN = int(on[0]), int(on[-1] - on[0] + 1)
    if b.SN != len(on):
        raise BakeError(f"track {b.t}: the split's stations are not one run")
    if b.S0 < XLEAD or b.S0 + b.SN >= S:
        raise BakeError(f"track {b.t}: a split must not cross the start line (stations {b.S0}..)")
    sb = b.cl.splits[0][1]
    nxt = min(((p.s0 - cl.start_at - sb) % cl.length, p.sign)
              for p in cl.pieces if p.kind == "A")
    inside = nxt[1]
    for li, (name, *_r) in enumerate(LINES):
        b.side[li] = inside if name == "INSIDE" else -inside
    for k, (name, off) in enumerate(LANES):
        b.side[NL + k] = -1 if off < 0 else 1
    for i in range(b.S0 - 1, b.S0 + b.SN + 1):
        n = b.N[i % S]
        if sorted(abs(v) for v in n) != [0, 256]:
            raise BakeError(f"track {b.t}: the right of travel at split station {i} is {n}, "
                            f"not axis-aligned (fgtl_dn takes a 16-bit offset only there)")


def bake(t: int) -> Baked:
    tdef = track_defs.TRACKS[t]
    cl = TG.from_def(tdef)
    L = cl.length
    # S even, and L / S as near 16 as that allows (the chord is 16 texels: a
    # checkpoint takes up what the difference leaves over a block)
    S = min((2 * math.floor(L / STATION / 2), 2 * math.ceil(L / STATION / 2)),
            key=lambda n: abs(L / n - STATION))
    b = Baked()
    b.t, b.cl, b.S, b.L = t, cl, S, L
    b.st_s = np.arange(S) * (L / S)
    b.st_i = np.array([cl.at_s(s) for s in b.st_s])
    centre(b)
    b.names = [n for n, *_ in LINES] + [n for n, _ in LANES]
    b.g = {}
    b.room = floor_room(cl, t)
    for name, bend, lane, pw in LINES:
        b.g[name] = line_offsets(cl, bend, lane, pw, b.room)
    for name, off in LANES:
        b.g[name] = np.full(cl.n, off)
    split_sides(b)
    # ---- the offsets ON THE KERNEL'S CENTRE: the designed point's distance
    # from P along the kernel's right of travel, quarter texels (through a
    # split: from the centre, the branch's offset included — the byte baked
    # is that less side * B, fgtl_br adds it back) --------------------------
    b.D = []
    for li, name in enumerate(b.names):
        g = b.g[name] + b.side[li] * cl.br
        d = []
        gs = sample(cl, g, b.st_s)
        hs = sample(cl, cl.h, b.st_s, angle=True)
        for i in range(S):
            lx = (b.T[i][0] + math.cos(hs[i]) * gs[i]) * 16
            ly = (b.T[i][1] + math.sin(hs[i]) * gs[i]) * 16
            ex = ((lx - s16(b.P[i][0]) + 32768) % 65536) - 32768
            ey = ((ly - s16(b.P[i][1]) + 32768) % 65536) - 32768
            nx, ny = b.N[i]
            q = (ex * nx + ey * ny) / 256.0 / 16.0 * 4.0       # quarter texels
            q = int(round(q)) - b.side[li] * b.B[i]
            if abs(q) > 127:
                raise BakeError(f"track {t} {name}: an offset over 31.75 texels at station {i}")
            d.append(q)
        d += d[:2]
        b.D.append(d)
    # ---- speeds: per line, per cell ------------------------------------------
    b.v, b.vc_dense = [], {}
    for li, name in enumerate(b.names):
        vc, _vp, _k = line_speed(cl, b.g[name] + b.side[li] * cl.br)
        b.vc_dense[name] = vc
        code = np.zeros(S // CELL, dtype=int)
        for c in range(S // CELL):
            a = b.st_s[c * CELL]
            e = a + 2 * CELL * (L / S)
            ii = (np.arange(int(a), int(e) + 1)) % cl.n
            code[c] = min(255, int(math.floor(vc[ii].min() * SPEED_UNITS)))
        b.v.append(code)
    # ---- (int9) the dirt cells: those whose code's span touches dirt, one run
    dc = np.zeros(S // CELL, dtype=bool)
    for c in range(S // CELL):
        a = b.st_s[c * CELL]
        e = a + 2 * CELL * (L / S)
        ii = (np.arange(int(a), int(e) + 1)) % cl.n
        dc[c] = bool(cl.dirt[ii].any())
    # (revisits) up to TWO runs (RED MESA's revisit: a second dry wash); the
    # kernel compares the cell against both (fgtl_pace LB_DF..DT, LB_DF2..DT2)
    on = np.nonzero(dc)[0]
    runs = []
    for c in on:
        if runs and c == runs[-1][1]:
            runs[-1][1] = int(c) + 1
        else:
            runs.append([int(c), int(c) + 1])
    if len(runs) > MAX_DIRT_RUNS or any(a == 0 or e == S // CELL for a, e in runs):
        raise BakeError(f"track {t}: the dirt cells are not one or two runs inside the lap: {runs}")
    runs += [[0, 0]] * (MAX_DIRT_RUNS - len(runs))
    b.dirt = tuple(runs[0])
    b.dirt2 = tuple(runs[1])
    # ---- passing: per pair of real lines, per cell, the window ---------------
    nc = S // CELL
    apart = np.zeros((len(PAIRS), nc), dtype=bool)
    for p, (la, lb) in enumerate(PAIRS):
        for c in range(nc):
            apart[p, c] = all(abs(dfull(b, la, c * CELL + k) - dfull(b, lb, c * CELL + k)) >= PASS_SEP * 4
                              for k in range(CELL))
    b.win = np.zeros((len(PAIRS), nc), dtype=int)
    for p in range(len(PAIRS)):
        for c in range(nc):
            w = 0
            while w < PASS_CAP and apart[p, (c + w) % nc]:
                w += 1
            b.win[p, c] = w
    # ---- waypoints: the station each is reached at ---------------------------
    pts = cl.path_points()
    b.N_WP = len(pts)
    st_len = L / S
    b.ws = np.array([int(math.ceil((cl.s[j] - cl.reach) / st_len)) % S for j in pts])
    # ---- the grid: each slot's station and fraction, and its lane ------------
    b.grid = []
    for g_i, (x, y, h) in enumerate(cl.grid_slots()):
        j = int(np.argmin(np.hypot(cl.x - x, cl.y - y)))
        p = int(round(cl.s[j] / st_len * SF_ONE))
        st, sf = (p // SF_ONE) % S, p % SF_ONE
        lane = NL + (g_i & 1)
        # the slot's offset from its lane where the kernel puts the lane
        # (the right of travel there, at the slot's fraction): 8.8 texels
        lx, ly = kernel_point(b, lane, st, sf >> 4)
        ex = ((x * 16 - s16(lx) + 32768) % 65536) - 32768
        ey = ((y * 16 - s16(ly) + 32768) % 65536) - 32768
        nx, ny = b.N[st]
        lat = int(round((ex * nx + ey * ny) / 256.0 / 16.0 * 256.0))
        b.grid.append((st, sf, lane, lat))
    return b


# ---- the maneuver library -------------------------------------------------
def curve_tables():
    x = (np.arange(256) + 0.5) / 256.0
    curve = np.round((1 + np.cos(math.pi * x)) / 2 * 255).astype(int)
    slope = np.round(np.sin(math.pi * x) * 255).astype(int)
    return curve, slope


def run_for(m_quarters: int, kind: str) -> int:
    m = m_quarters / 4.0
    for k in MAN_RUNS:
        if math.pi * m / (2 * (1 << k)) <= MAN_SLOPE[kind]:
            return k
    return MAN_RUNS[-1]


def emit(bs: list, outdir: Path, incdir: Path) -> tuple:
    """Two blobs: fgt_lines_st.bin (per station: headings, offsets, lanes,
    waypoints, checkpoints, the maneuver curves) and fgt_lines_cell.bin (per
    cell: speeds, passing windows). Every track's section at its own offset,
    listed in fgt_lines.inc."""
    smax = max(b.S for b in bs)
    A, B = bytearray(), bytearray()
    eq = {}

    seen = ({}, {})

    def put(blob, key, data):
        # (revisits) a layout whose section is byte-identical to one already
        # emitted (SUNSET BAY's revisit: its lines do not widen with the road)
        # points at that one: the kernel reads only inside a section
        known = seen[0 if blob is A else 1]
        data = bytes(data)
        if data and data in known:
            eq[key] = known[data]
            return
        eq[key] = len(blob)
        if data:
            known[data] = len(blob)
        blob.extend(data)
    for b in bs:
        t, S = b.t, b.S
        # H: H[S - 1], H[0 .. S - 1], H[0], H[1] — the kernel reads the pair
        # (H[i - 1], H[i]) as a word at FGT_LN_T{t}_H + i
        put(A, f"T{t}_H", bytes([int(b.H[S - 1])] + [int(v) for v in b.H] + [int(b.H[0]), int(b.H[1])]))
        for li in range(NL):
            put(A, f"T{t}_D{li}", bytes(int(v) & 255 for v in b.D[li]))
        put(A, f"T{t}_WS", struct.pack(f"<{b.N_WP}H", *[int(v) for v in b.ws]))
        put(A, f"T{t}_C", b"".join(struct.pack("<HH", *cp) for cp in b.C))
        # (int9) the split's B, a word a station from its first (none: nothing)
        put(A, f"T{t}_B", struct.pack(f"<{b.SN}H", *[int(v) for v in b.B[b.S0:b.S0 + b.SN]]))
    for k, (name, off) in enumerate(LANES):
        put(A, f"LANE{k}", bytes([int(round(off * 4)) & 255] * (smax + 2)))
    curve, slope = curve_tables()
    put(A, "CURVE", bytes(int(v) for v in curve))
    put(A, "SLOPE", bytes(int(v) for v in slope))
    for kind in ("gentle", "firm"):
        put(A, "RUN_" + kind.upper(), bytes(run_for(m, kind) for m in range(128)))
    for b in bs:
        t = b.t
        for li in range(NLL):
            put(B, f"T{t}_V{li}", bytes(int(v) for v in b.v[li]))
        for p in range(len(PAIRS)):
            put(B, f"T{t}_P{p}", bytes(int(w) for w in b.win[p]))
    # (revisits) the station blob is a whole 64 KB bank (its two halves are
    # the claims fgt_lines_st_lo / _hi: engine/features/fgt_tracks), the cell
    # blob one window
    if len(A) > 65536 or len(B) > 32768:
        raise BakeError(f"a blob outgrew its ROM claim: {len(A)}, {len(B)}")
    (outdir / "fgt_lines_st.bin").write_bytes(bytes(A))
    (outdir / "fgt_lines_st_lo.bin").write_bytes(bytes(A[:32768]))
    (outdir / "fgt_lines_st_hi.bin").write_bytes(bytes(A[32768:]))
    (outdir / "fgt_lines_cell.bin").write_bytes(bytes(B))
    L = ["; fgt_lines.inc — GENERATED by tools/fgt/lines_bake.py: every circuit's baked lines",
         "FGT_LN_FORMAT = 2",
         f"FGT_LN_NL = {NL}                ; real lines (then the two lanes)",
         f"FGT_LN_NLL = {NLL}",
         f"FGT_LN_SF_ONE = {SF_ONE}         ; progress units a station",
         f"FGT_LN_BLOCK = {BLOCK}           ; stations between checkpoints",
         f"FGT_LN_MERGE = {MERGE}            ; stations past the line before a lane is left",
         f"FGT_LN_SMAX = {smax}",
         f"FGT_LN_SMIN = {min(b.S for b in bs)}",
         f"FGT_LN_ST_SIZE = {len(A)}",
         f"FGT_LN_CELL_SIZE = {len(B)}",
         # the largest |offset| of any line or lane on any circuit, quarter
         # texels: a push leaves a follower under FGT_LN_ROOM from the centre,
         # so under ROOM + this from its own line (fgt_lines.asm asserts the
         # sum fits the maneuver's byte multiply)
         f"FGT_LN_DMAX = {max([abs(int(v)) for b in bs for li in range(NL) for v in b.D[li]] + [abs(int(round(off * 4))) for _n, off in LANES])}"]
    for k, v in eq.items():
        L.append(f"FGT_LN_{k} = {v}")
    smin = min(b.S for b in bs)
    L.append(f"FGT_LN_XLEAD = {XLEAD}           ; stations before a split no change of line crosses it")
    for b in bs:
        t = b.t
        L.append(f"FGT_LN_T{t}_S = {b.S}")
        L.append(f"FGT_LN_T{t}_DF = {b.dirt[0]}           ; the dirt cells, from")
        L.append(f"FGT_LN_T{t}_DT = {b.dirt[1]}           ; ...to (exclusive)")
        L.append(f"FGT_LN_T{t}_DF2 = {b.dirt2[0]}          ; (revisits) a second run: from")
        L.append(f"FGT_LN_T{t}_DT2 = {b.dirt2[1]}          ; ...to (exclusive)")
        L.append(f"FGT_LN_T{t}_NWP = {b.N_WP}")
        # (int9) the split: its first station, how many, each line's branch
        # (bit k set: line k takes the right-hand one)
        if b.SN and b.S0 - XLEAD < smin // 2:
            raise BakeError(f"track {t}: the split's guard (from station {b.S0 - XLEAD}) reaches "
                            f"the first half-lap where the lanes merge (fgtl_pass)")
        L.append(f"FGT_LN_T{t}_BS = {b.S0}")
        L.append(f"FGT_LN_T{t}_BN = {b.SN}")
        L.append(f"FGT_LN_T{t}_BSIDE = {sum(1 << k for k in range(NLL) if b.side[k] > 0) if b.SN else 0}")
        for g, (st, sf, lane, lat) in enumerate(b.grid):
            L.append(f"FGT_LN_T{t}_GRID{g}_ST = {st}")
            L.append(f"FGT_LN_T{t}_GRID{g}_SF = {sf}")
            L.append(f"FGT_LN_T{t}_GRID{g}_LANE = {lane}")
            L.append(f"FGT_LN_T{t}_GRID{g}_LAT = {lat}")
    for c in range(6):
        L.append(f"FGT_LN_CAR{c}_LINE = {LINE_BY_CAR[c]}")
    (incdir / "fgt_lines.inc").write_text("\n".join(L) + "\n")
    return len(A), len(B)


def report(b: Baked, png: Path | None = None):
    cl = b.cl
    for run in (b.dirt, b.dirt2):
        if run[1]:
            print(f"track {b.t}: dirt cells {run[0]}..{run[1] - 1} (stations {2 * run[0]}..{2 * run[1] - 1})")
    print(f"track {b.t} {cl.name}: {b.L:.0f} texels, {b.S} stations of {b.L / b.S:.3f}; "
          f"the kernel's centre within {b.cerr:.2f} texels of the true one, chords "
          f"{b.chord_range[0]:.2f}..{b.chord_range[1]:.2f} texels")
    surf = check_surface(b)
    for li, name in enumerate(b.names):
        g = b.g[name]
        slope = np.abs(np.diff(g)) / cl.ds
        vc = b.vc_dense[name]
        lap = float((cl.ds / np.minimum(vc, V_TOP)).sum() / 60.0)
        bad, tot, where = surf[name]
        print(f"  {name:7s} offset {g.min():+6.1f}..{g.max():+6.1f}  drift max {slope.max():.3f}  "
              f"lap at its profile {lap:6.2f} s  off the tarmac {bad}/{tot} {where}")
    for p, (la, lb) in enumerate(PAIRS):
        w = b.win[p]
        print(f"  pair {b.names[la][:3]}/{b.names[lb][:3]}: apart {100 * (w > 0).mean():.0f} % of cells, "
              f"a window of 20+ cells at {100 * (w >= 20).mean():.0f} %")
    if png:
        draw(b, png / f"lines_track{b.t}.png")


def draw(b: Baked, png: Path):
    from PIL import Image, ImageDraw
    cl = b.cl
    im = Image.open(ART / f"track{b.t}_top.png").convert("RGB").resize((2048, 2048))
    dr = ImageDraw.Draw(im)
    cols = [(255, 0, 0), (0, 200, 255), (255, 0, 255), (255, 255, 0), (0, 255, 0)]
    for li in range(NLL):
        pts = []
        for i in range(b.S):
            x, y = kernel_point(b, li, i, 0)
            pts.append((x / 32.0, y / 32.0))
        dr.line(pts, fill=cols[li], width=1)
    im.save(png)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("outdir", nargs="?", type=Path)
    ap.add_argument("incdir", nargs="?", type=Path)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--png", type=Path)
    ap.add_argument("--tracks", default=",".join(str(t) for t in BAKED))
    a = ap.parse_args()
    bs = [bake(int(t)) for t in a.tracks.split(",")]
    if a.report:
        for b in bs:
            report(b, a.png)
    if a.outdir:
        na, nb = emit(bs, a.outdir, a.incdir)
        print(f"lines: {len(bs)} layouts, {sum(b.S for b in bs)} stations, "
              f"{na} + {nb} = {na + nb} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
