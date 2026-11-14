#!/usr/bin/env python3
"""lines_bake.py — SUPERFORGE GT: the rivals' racing lines, baked at build time.

    python3 tools/fgt/lines_bake.py OUTDIR INCDIR      # the blob + the equates
    python3 tools/fgt/lines_bake.py --report [--png FILE]

The spike (docs/fgt/baked_lines_spike.md): instead of steering every rival
live along the circuit's centre line, the build works out a few complete
lines per circuit, each with its own speed profile, and the kernel FOLLOWS
them (fgt_race.asm fgtl_*). Only the circuits in BAKED carry lines; every
other circuit keeps the steering AI.

STATIONS. A lap is cut into S stations of 16 texels of the CENTRE line from
the start line (exactly L / S each). A rival's progress is a station and a
fraction of one (4096 = a station: 1/256 texel units of centre-line
distance), so every line shares the station index and switching line is a
change of lateral offset, not a search.

LINES. Each line is an offset from the centre line, + = right of travel, in
quarter texels at every station; the kernel interpolates between stations.
A line's shape is set by its nearest bend: toward the bend's inside (or
outside, for WIDE) by `bend` texels through the bend, by `lane` on the
straights, the side switching where two bends turn opposite ways — then
smoothed (a Gaussian along the arc) and kept `MARGIN` inside the road's
edge. Every line is checked on the circuit's own surface map (the floor the
emulator reads), with any surface patch (art/fgt/tracks/surface_patches.py)
counted as the grass it was drawn as.

SPEED. Each line's speed comes from ITS OWN curvature: the cornering limit
sqrt(A_LAT * R) of the reference car (tracks_convert's model), a braking
pass at A_BRAKE along the line's own length, then converted to centre-line
units (a station a tick is the same on every line; an inside line covers
less road per station, so its number is higher). Stored per CELL of two
stations as the minimum over the cell and the next (a car never enters a
cell over its limit), in the path's units (1/32 texel a tick); the kernel
scales it by the car's AISPD exactly as it scaled the centre line's.

PASSING. Per line and cell: the line to pass on (the other line whose offset
is at least PASS_SEP texels away here) and how many cells ahead that stays
true (the window); 0 = no pass from here.

MANEUVERS. One S-curve, 256 bytes from 255 down to 0 ((1 + cos pi x) / 2),
and its slope shape (sin pi x): a rejoin of lateral offset M over a run of
2^k texels (k = 6..9) is M * curve[run done]. The run is the shortest whose
steepest slope pi M / (2 run) is under the maneuver's slope limit
(MAN_SLOPE[kind]); the kernel picks it by a table indexed by |M|.
"""
from __future__ import annotations

import argparse
import math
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

BAKED = (5,)                 # the circuits with baked lines (the spike: GRAND CIRCUIT)
STATION = 16                 # texels of centre line a station (a power of two)
SF_ONE = STATION * 256       # progress units a station (1/256 texel)
CELL = 2                     # stations a speed / passing cell
A_LAT = 0.06                 # tracks_convert.py's reference car
A_BRAKE = 0.07
V_TOP = 8.0
SPEED_UNITS = 32
MARGIN = 11.0                # texels a line stays inside the road's edge
GAUSS = 48.0                 # texels: the smoothing of a line's shape
PASS_SEP = 15.0              # texels between two lines for two cars to run abreast
PASS_MIN_CELLS = 12          # a pass starts only with this many cells of window
# kind -> the steepest lateral slope a maneuver may take (texels across per
# texel along): GENTLE above MAN_FAST (8.8 speed), FIRM below it
MAN_SLOPE = {"gentle": 0.075, "firm": 0.13}
MAN_FAST = 4 * 256
MAN_RUNS = (6, 7, 8, 9)      # log2 of the runs: 64 .. 512 texels
WP_REACH = 40                # forge_gt.inc FGT_WP_REACH

# name, bend (texels toward the inside; - = out wide), lane (texels on a
# straight, on the nearest bend's inside side), how a past bend counts against
# the next one when choosing the side (1 = the midpoint; >1 = the next bend's
# side is taken early)
LINES = [
    ("INSIDE",    12.0,  8.0, 1.0),
    ("DEFENSIVE", 13.0, 10.0, 3.0),
    ("MIDDLE",     4.0, -8.0, 1.0),
    ("WIDE",     -10.0, -8.0, 1.0),
]
# grid place -> line: car 5 (pole, quickest) .. car 1 (slowest) — the owner's
# "faster cars hold the inside", as the steering AI had it by grid place
LINE_BY_CAR = [0, 3, 3, 2, 1, 0]


class BakeError(Exception):
    pass


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bends(cl):
    """(start, end, sign) runs of the dense samples with curvature, joined
    when consecutive arcs turn the same way."""
    k = cl.k
    sgn = np.sign(k).astype(int)
    out = []
    i = 0
    n = cl.n
    while i < n:
        if sgn[i] == 0:
            i += 1
            continue
        j = i
        while j < n and sgn[j] == sgn[i]:
            j += 1
        out.append([i, j, int(sgn[i])])
        i = j
    # a run that wraps the start of the dense array
    if len(out) > 1 and out[0][0] == 0 and out[-1][1] == n and out[0][2] == out[-1][2]:
        out[0][0] = out[-1][0] - n
        out.pop()
    return out


def nearest_side(cl, bl, past_weight):
    """per dense sample: (sign of the bend that owns it, distance to that
    bend in texels, 0 inside it). A past bend's distance is multiplied by
    past_weight, so a line with past_weight > 1 turns to the next bend early."""
    n = cl.n
    ds = cl.ds
    idx = np.arange(n)
    best = np.full(n, 1e9)
    side = np.zeros(n, dtype=int)
    dist = np.full(n, 1e9)
    for a, b, s in bl:
        for shift in (-n, 0, n):
            a2, b2 = a + shift, b + shift
            ahead = np.clip(a2 - idx, 0, None) * ds          # the bend is ahead
            behind = np.clip(idx - (b2 - 1), 0, None) * ds   # ...or behind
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


def line_offsets(cl, bend, lane, past_weight):
    """the line's offset per dense sample, texels, + = right of travel."""
    bl = bends(cl)
    side, dist = nearest_side(cl, bl, past_weight)
    ramp = 160.0
    t = smoothstep(1.0 - dist / ramp)
    # through a bend: bend texels toward the inside (a negative bend: out wide);
    # on a straight: lane texels toward the owning bend's inside
    g = side * (lane + (bend - lane) * t)
    room = cl.hw - MARGIN
    for _ in range(4):
        g = gauss_smooth(g, GAUSS / cl.ds)
        g = np.clip(g, -room, room)
    return g


def dense_line(cl, g):
    x = cl.x + np.cos(cl.h) * g
    y = cl.y + np.sin(cl.h) * g
    return x, y


def line_speed(cl, g):
    """advised speed along the line, per dense sample, in CENTRE-line units
    (texels of centre line a tick): the line's own cornering limit and
    braking, scaled by centre length / line length."""
    x, y = dense_line(cl, g)
    dx = np.roll(x, -1) - np.roll(x, 1)
    dy = np.roll(y, -1) - np.roll(y, 1)
    seg = np.hypot(dx, dy) / 2.0                 # line texels per dense sample
    h = np.arctan2(dx, -dy)
    dh = (np.roll(h, -1) - np.roll(h, 1) + math.pi) % (2 * math.pi) - math.pi
    dh /= 2.0                                    # (a closed loop: no seam)
    dh = gauss_smooth(dh, 4.0)
    kap = np.abs(dh) / np.maximum(seg, 1e-6)
    v = np.where(kap > 1e-9, np.sqrt(A_LAT / np.maximum(kap, 1e-9)), V_TOP)
    v = np.minimum(v, V_TOP)
    n = cl.n
    for _ in range(2):
        for i in range(n - 1, -1, -1):
            nxt = v[(i + 1) % n]
            lim = math.sqrt(nxt * nxt + 2 * A_BRAKE * seg[i])
            if v[i] > lim:
                v[i] = lim
    k = seg / cl.ds                              # line length per centre length
    return v / k, v, k


class Baked:
    pass


def check_surface(t, cl, lines_g):
    """every texel of every line, and 6 texels either side of it, on the
    circuit's map: the share of samples off the tarmac (grass, sand, wall),
    with surface-patch tiles counted as the grass they were drawn as."""
    import json
    adir = ROOT / "build" / "assets" / "fgt"
    mp = np.frombuffer((adir / f"fgt_track{t}_map.bin").read_bytes(), dtype=np.uint8).reshape(512, 512)
    fl = np.frombuffer((adir / f"fgt_track{t}_flags.bin").read_bytes(), dtype=np.uint8)
    rep = json.loads((ART / "tracks_report.json").read_text())[str(t)]
    surf = fl[mp].astype(int)
    surf[mp >= rep["tiles_after"]] = 2          # a patched cell: grass, as drawn
    out = {}
    for name, g in lines_g.items():
        bad = 0
        tot = 0
        worst = []
        for off in (-6.0, 0.0, 6.0):
            x, y = dense_line(cl, g + off)
            tx = (np.round(x).astype(int) % 4096) >> 3
            ty = (np.round(y).astype(int) % 4096) >> 3
            s = surf[ty, tx]
            b = (s >= 2) & (s <= 4)
            bad += int(b.sum())
            tot += len(s)
            if off == 0.0 and b.any():
                worst = list(np.nonzero(b)[0][:5])
        out[name] = (bad, tot, worst)
    return out


def bake(t: int) -> Baked:
    tdef = track_defs.TRACKS[t]
    cl = TG.from_def(tdef)
    L = cl.length
    S = int(round(L / STATION))
    if S % CELL:
        S += 1
    st_s = np.arange(S) * (L / S)                # arc of each station from the line
    st_i = np.array([cl.at_s(s) for s in st_s])  # its dense sample
    b = Baked()
    b.t, b.cl, b.S, b.L = t, cl, S, L
    b.st_i = st_i
    # ---- the centre: 12.4 world positions, and the heading at the station ----
    b.cx = np.round(cl.x[st_i] * 16).astype(int)
    b.cy = np.round(cl.y[st_i] * 16).astype(int)
    b.ch = np.round(cl.h[st_i] / (2 * math.pi) * 256).astype(int) & 255
    # chords: the right-of-travel normal the kernel derives from them must be
    # near unit (a station is 16 texels = 256 sixteenths: the delta IS the
    # forward unit vector in 8.8)
    dxc = np.roll(b.cx, -1) - b.cx
    dyc = np.roll(b.cy, -1) - b.cy
    dxc = (dxc + 32768) % 65536 - 32768
    dyc = (dyc + 32768) % 65536 - 32768
    if np.abs(dxc).max() > 256 or np.abs(dyc).max() > 256:
        raise BakeError(f"track {t}: a chord over 16 texels")
    b.chord = np.hypot(dxc, dyc)
    # ---- the lines ----------------------------------------------------------
    b.names = [n for n, *_ in LINES]
    b.g = {}
    b.d = []          # per line: quarter texels per station (int)
    b.v = []          # per line: speed code per cell
    b.vc_dense = {}
    b.vphys = {}
    for name, bend, lane, pw in LINES:
        g = line_offsets(cl, bend, lane, pw)
        b.g[name] = g
        d = np.round(g[st_i] * 4).astype(int)
        if np.abs(d).max() > 127:
            raise BakeError(f"track {t} {name}: an offset over 31.75 texels")
        b.d.append(d)
        vc, vp, k = line_speed(cl, g)
        b.vc_dense[name] = vc
        b.vphys[name] = vp
        # per cell: the minimum over the cell and the next
        code = np.zeros(S // CELL, dtype=int)
        for c in range(S // CELL):
            a = st_s[c * CELL]
            e = a + 2 * CELL * (L / S)
            ii = (np.arange(int(a), int(e) + 1)) % cl.n
            code[c] = min(255, int(math.floor(vc[ii].min() * SPEED_UNITS)))
        b.v.append(code)
    # ---- passing: per line and cell, the partner and the window -----------
    NL = len(LINES)
    nc = S // CELL
    gst = np.array([b.g[n][st_i] for n in b.names])          # texels, per station
    b.pass_to = np.zeros((NL, nc), dtype=int)
    b.pass_win = np.zeros((NL, nc), dtype=int)
    for a in range(NL):
        for c in range(nc):
            best = (0, a)
            for o in range(NL):
                if o == a:
                    continue
                w = 0
                while w < 63 and np.all(np.abs(gst[a, [((c + w) * CELL + k) % S for k in range(CELL)]]
                                               - gst[o, [((c + w) * CELL + k) % S for k in range(CELL)]]) >= PASS_SEP):
                    w += 1
                if w > best[0]:
                    best = (w, o)
            b.pass_win[a, c], b.pass_to[a, c] = best
    # ---- waypoints -> stations (a rescue puts a car back at one) ------------
    pts = cl.path_points()
    b.wp_st = np.array([int(round(cl.s[j] / (L / S))) % S for j in pts])
    # ...and stations -> the waypoint reached there: the last whose arc is
    # within WP_REACH ahead (fgtr_track's box finds a waypoint that near)
    swp = cl.s[pts]
    b.st_wp = np.zeros(S, dtype=int)
    for i in range(S):
        ahead = (st_s[i] + WP_REACH) % L
        cand = [w for w in range(len(pts)) if swp[w] <= ahead]
        b.st_wp[i] = cand[-1] if cand else len(pts) - 1
    # ---- the grid: each slot's station, fraction and lateral offset --------
    b.grid = []
    for (x, y, h) in cl.grid_slots():
        # the slot's arc position: its projection on the centre line
        j = int(np.argmin(np.hypot(cl.x - x, cl.y - y)))
        s = cl.s[j]
        p = int(round(s / (L / S) * SF_ONE))      # progress units
        st, sf = (p // SF_ONE) % S, p % SF_ONE
        lat = (x - cl.x[j]) * math.cos(cl.h[j]) + (y - cl.y[j]) * math.sin(cl.h[j])
        b.grid.append((st, sf, lat))
    return b


# ---- the maneuver library -------------------------------------------------
def curve_tables():
    x = (np.arange(256) + 0.5) / 256.0
    curve = np.round((1 + np.cos(math.pi * x)) / 2 * 255).astype(int)
    slope = np.round(np.sin(math.pi * x) * 255).astype(int)
    return curve, slope


def run_for(m_quarters: int, kind: str) -> int:
    """the shortest run (log2 texels) whose steepest slope for an offset of
    m quarter texels is within the kind's limit."""
    m = m_quarters / 4.0
    for k in MAN_RUNS:
        if math.pi * m / (2 * (1 << k)) <= MAN_SLOPE[kind]:
            return k
    return MAN_RUNS[-1]


def fmul(d: int, f: int) -> int:
    """fgtl_fmul: (d * f) >> 8, d signed, f 0..255, rounded toward zero."""
    m = (abs(d) * f) >> 8
    return -m if d < 0 else m


def emit(b: Baked, outdir: Path, incdir: Path):
    S = b.S
    NL = len(LINES)
    nc = S // CELL
    blob = bytearray()
    sec = {}

    def put(name, data):
        sec[name] = len(blob)
        blob.extend(data)
    # the per-station arrays run two stations past the lap (the first two
    # again), so the kernel reads station i + 2 without wrapping
    def ext(a):
        return list(a) + list(a[:2])
    put("CX", struct.pack(f"<{S + 2}H", *[int(v) & 0xFFFF for v in ext(b.cx)]))
    put("CY", struct.pack(f"<{S + 2}H", *[int(v) & 0xFFFF for v in ext(b.cy)]))
    put("CH", bytes(int(v) for v in ext(b.ch)))
    for li in range(NL):
        put(f"D{li}", bytes(int(v) & 255 for v in ext(b.d[li])))
    for li in range(NL):
        put(f"V{li}", bytes(int(v) for v in b.v[li]))
    for li in range(NL):
        put(f"P{li}", bytes(int(w) << 2 | int(o) for w, o in zip(b.pass_win[li], b.pass_to[li])))
    put("WPST", struct.pack(f"<{len(b.wp_st)}H", *[int(v) for v in b.wp_st]))
    put("STWP", struct.pack(f"<{S}H", *[int(v) for v in b.st_wp]))
    curve, slope = curve_tables()
    put("CURVE", bytes(int(v) for v in curve))
    put("SLOPE", bytes(int(v) for v in slope))
    for kind in ("gentle", "firm"):
        put("RUN_" + kind.upper(), bytes(run_for(m, kind) for m in range(128)))
    (outdir / "fgt_lines.bin").write_bytes(bytes(blob))
    L = [f"; fgt_lines.inc — GENERATED by tools/fgt/lines_bake.py: the baked lines of track {b.t}",
         f"FGT_LN_TRACK = {b.t}             ; the one circuit with baked lines (the spike)",
         f"FGT_LN_S = {S}                ; stations a lap",
         f"FGT_LN_NL = {NL}                ; lines",
         f"FGT_LN_CELLS = {nc}",
         f"FGT_LN_SF_ONE = {SF_ONE}         ; progress units a station",
         f"FGT_LN_SIZE = {len(blob)}"]
    for k, v in sec.items():
        L.append(f"FGT_LN_OFF_{k} = {v}")
    for g, (st, sf, lat) in enumerate(b.grid):
        L.append(f"FGT_LN_GRID{g}_ST = {st}")
        L.append(f"FGT_LN_GRID{g}_SF = {sf}")
        for li in range(NL):
            # the slot's offset from line li there, as the kernel interpolates
            # the line (fgtl_fmul: toward zero)
            d0, d1 = int(b.d[li][st]), int(b.d[li][(st + 1) % S])
            dq = d0 + fmul(d1 - d0, sf >> 4)
            L.append(f"FGT_LN_GRID{g}_LAT{li} = {int(round(lat * 256)) - dq * 64}")
    for c in range(6):
        L.append(f"FGT_LN_CAR{c}_LINE = {LINE_BY_CAR[c]}")
    for c in range(1, 6):
        # car c starts from grid slot 5 - c (fgt_race.asm fgtr_arm), off its line
        g = 5 - c
        L.append(f"FGT_LN_CAR{c}_LAT = FGT_LN_GRID{g}_LAT{LINE_BY_CAR[c]}")
    (incdir / "fgt_lines.inc").write_text("\n".join(L) + "\n")
    return len(blob)


def report(b: Baked, png: Path | None = None):
    cl = b.cl
    print(f"track {b.t} {cl.name}: {b.L:.0f} texels, {b.S} stations of {b.L / b.S:.3f}, "
          f"chords {b.chord.min() / 16:.2f}..{b.chord.max() / 16:.2f} texels")
    surf = check_surface(b.t, cl, b.g)
    for li, name in enumerate(b.names):
        g = b.g[name]
        slope = np.abs(np.diff(g)) / cl.ds
        vc = b.vc_dense[name]
        lap = float((cl.ds / np.minimum(vc, V_TOP)).sum() / 60.0)
        bad, tot, where = surf[name]
        print(f"  {name:9s} offset {g.min():+6.1f}..{g.max():+6.1f}  slope max {slope.max():.3f}  "
              f"lap at the profile {lap:6.2f} s  off tarmac {bad}/{tot} {where}")
    sep = {}
    gst = np.array([b.g[n][b.st_i] for n in b.names])
    for a in range(len(b.names)):
        for o in range(a + 1, len(b.names)):
            d = np.abs(gst[a] - gst[o])
            sep[(a, o)] = (d >= PASS_SEP).mean()
    print("  abreast (>= %.0f texels apart), share of the lap:" % PASS_SEP,
          ", ".join(f"{b.names[a][:3]}/{b.names[o][:3]} {100 * v:.0f} %" for (a, o), v in sep.items()))
    for li, name in enumerate(b.names):
        w = b.pass_win[li]
        print(f"  {name:9s} pass windows >= {PASS_MIN_CELLS} cells: {100 * (w >= PASS_MIN_CELLS).mean():.0f} % of cells")
    if png:
        draw(b, png)


def draw(b: Baked, png: Path):
    from PIL import Image, ImageDraw
    cl = b.cl
    src = ART / f"track{b.t}_top.png"
    im = Image.open(src).convert("RGB").resize((2048, 2048))
    dr = ImageDraw.Draw(im)
    cols = [(255, 0, 0), (255, 160, 0), (0, 200, 255), (255, 0, 255)]
    for li, name in enumerate(b.names):
        x, y = dense_line(cl, b.g[name])
        pts = list(zip((x / 2).tolist(), (y / 2).tolist()))
        dr.line(pts[::2], fill=cols[li], width=1)
    im.save(png)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("outdir", nargs="?", type=Path)
    ap.add_argument("incdir", nargs="?", type=Path)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--png", type=Path)
    a = ap.parse_args()
    for t in BAKED:
        b = bake(t)
        if a.report:
            report(b, a.png)
        if a.outdir:
            n = emit(b, a.outdir, a.incdir)
            print(f"lines: track {t}: {b.S} stations, {len(LINES)} lines, {n} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
