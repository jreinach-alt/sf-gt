#!/usr/bin/env python3
"""trackgeom.py — SUPERFORGE GT: the centre line of a circuit, as geometry.

A circuit is defined (art/fgt/tracks/track_defs.py) as a closed polygon of
control points in DRIVING ORDER, each with a fillet radius. The centre line is
that polygon with every vertex rounded by a circular arc tangent to both
edges: straights and true arcs, G1-continuous, every radius exactly what the
definition says. Everything downstream is derived from this one line:

  * the Blender scene builder sweeps the road, kerbs and walls along it;
  * the converter emits the racing-line records, grid slots and minimap;
  * the validator checks the bible's rules of the road against it.

Conventions (docs/fgt/art_bible.md section 0): world is 4096 x 4096 texels,
+x east, +y south; heading 0 = north (-y), increasing CLOCKWISE. A heading h
(radians) travels along (sin h, -cos h); "right of travel" is (cos h, sin h).
Signed curvature is positive for a RIGHT turn (heading increasing).

Needs numpy only (the Blender bundled python and the build both import it).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry as G          # noqa: E402  the world scale lives there

WORLD = G.WORLD_PX

# --- the bible's rules of the road (section 3) ------------------------------
LEN_MIN, LEN_MAX = 9000, 14000
MIN_RADIUS = 56.0
ROAD_HALF = G.ROAD_W / 2.0  # nominal half width (48 texels)
START_HALF = 32.0           # on the start straight (64 texels)
START_STRAIGHT_MIN = 600.0
SPACING_MIN = 160.0         # centre line to centre line, non-consecutive road
SPACING_ARC = 260.0         # "non-consecutive": more than this far apart along
                            # the loop (just over half the circumference of an
                            # 80-texel hairpin, whose legs are exactly 160 apart)
KERB_W = 6.0
PATH_STEP = 48.0
WP_REACH = 40               # the waypoint box's reach, texels...
REACH_PAD = 12              # ...or a constant corridor's half width plus this
PATH_MAX = 320


class TrackError(Exception):
    """A circuit breaks one of the rules of the road."""


class Piece:
    """One straight or arc of the centre line."""
    __slots__ = ("kind", "s0", "length", "x0", "y0", "h0", "radius", "sign",
                 "cx", "cy", "vertex")

    def __init__(self, kind, x0, y0, h0, length, radius=0.0, sign=0,
                 cx=0.0, cy=0.0, vertex=-1):
        self.kind = kind          # "S" or "A"
        self.s0 = 0.0
        self.length = length
        self.x0, self.y0, self.h0 = x0, y0, h0
        self.radius = radius
        self.sign = sign          # +1 right turn, -1 left turn
        self.cx, self.cy = cx, cy
        self.vertex = vertex      # control point index (arcs) / edge start (straights)

    def at(self, d):
        """(x, y, heading, curvature) at distance d (array) into the piece."""
        d = np.asarray(d, dtype=np.float64)
        if self.kind == "S":
            x = self.x0 + math.sin(self.h0) * d
            y = self.y0 - math.cos(self.h0) * d
            return x, y, np.full_like(d, self.h0), np.zeros_like(d)
        h = self.h0 + self.sign * d / self.radius
        # centre is `radius` to the turn side of the start point
        x = self.cx - self.sign * self.radius * np.cos(h)
        y = self.cy - self.sign * self.radius * np.sin(h)
        return x, y, h, np.full_like(d, self.sign / self.radius)


def _heading(dx, dy):
    return math.atan2(dx, -dy)


def build_pieces(pts):
    """pts: [(x, y, r), ...] closed, driving order -> list of Piece."""
    n = len(pts)
    tang = []                     # per vertex: (T_in, T_out, turn, sign, t)
    for i in range(n):
        px, py, _ = pts[i - 1]
        vx, vy, r = pts[i]
        nx, ny, _ = pts[(i + 1) % n]
        h1 = _heading(vx - px, vy - py)
        h2 = _heading(nx - vx, ny - vy)
        turn = (h2 - h1 + math.pi) % (2 * math.pi) - math.pi   # + = right
        if abs(turn) < 1e-9:
            raise TrackError(f"control point {i} does not turn")
        t = r * math.tan(abs(turn) / 2)
        tin = (vx - math.sin(h1) * t, vy + math.cos(h1) * t)
        tout = (vx + math.sin(h2) * t, vy - math.cos(h2) * t)
        tang.append((tin, tout, turn, h1, h2, t))
    pieces = []
    for i in range(n):
        tin, tout, turn, h1, h2, t = tang[i]
        r = pts[i][2]
        sign = 1 if turn > 0 else -1
        # arc centre: radius to the turn side of the entry tangent point
        cx = tin[0] + sign * r * math.cos(h1)
        cy = tin[1] + sign * r * math.sin(h1)
        pieces.append(Piece("A", tin[0], tin[1], h1, r * abs(turn), r, sign,
                            cx, cy, i))
        nin = tang[(i + 1) % n][0]
        ex, ey = nin[0] - tout[0], nin[1] - tout[1]
        elen = math.hypot(ex, ey)
        along = ex * math.sin(h2) - ey * math.cos(h2)
        if along < -1e-6:
            raise TrackError(
                f"edge {i}->{(i + 1) % n}: fillets overlap by {-along:.1f} texels "
                f"(tangent lengths {t:.1f} + {tang[(i + 1) % n][5]:.1f})")
        if elen > 1e-6:
            pieces.append(Piece("S", tout[0], tout[1], h2, elen, vertex=i))
    return pieces


# Directions a straight may take so its edges repeat exactly on the 8/3-texel
# edge lattice (art/fgt/tracks/scene_core.py): slopes 0, 1/3, 2/3, 1 and their
# reciprocals — 24 directions, 11 to 18 degrees apart.
_LATTICE_DIRS = sorted({(sx * a, sy * b)
                        for a, b in ((1, 0), (3, 1), (3, 2), (1, 1), (2, 3), (1, 3), (0, 1))
                        for sx in (1, -1) for sy in (1, -1)})


def lattice_directions(pts):
    """turn every edge of the control polygon to the nearest lattice
    direction, then re-close the loop by changing the lengths of the edges
    that carry a straight as little as possible (weighted least squares;
    edges that are all fillet — a hairpin's 2R link — keep their length).
    Radii are kept. The polygon moves by a few degrees at most; octilinear
    polygons are returned unchanged."""
    n = len(pts)
    P = np.array([(x, y) for x, y, _ in pts], dtype=np.float64)
    E = np.roll(P, -1, axis=0) - P
    L0 = np.hypot(E[:, 0], E[:, 1])
    dirs = np.array(_LATTICE_DIRS, dtype=np.float64)
    dirs /= np.hypot(dirs[:, 0], dirs[:, 1])[:, None]
    U0 = E / L0[:, None]
    U = dirs[np.argmax(U0 @ dirs.T, axis=1)]
    if np.abs(U - U0).max() < 1e-12:
        return list(pts)
    # tangent lengths of the original fillets: an edge with no straight left
    # between its two fillets is rigid
    tang = np.zeros(n)
    for i in range(n):
        c = float(np.clip(U0[i - 1] @ U0[i], -1.0, 1.0))
        tang[i] = pts[i][2] * math.tan(math.acos(c) / 2)
    free = L0 - tang - np.roll(tang, -1)
    W = np.where(free > 8.0, free * free, 0.0)
    A = U.T                                   # 2 x n:  A @ L = 0 closes the loop
    L = L0 - W * (A.T @ np.linalg.solve((A * W) @ A.T, A @ L0))
    Q = np.zeros_like(P)
    Q[0] = P[0]
    for i in range(1, n):
        Q[i] = Q[i - 1] + U[i - 1] * L[i - 1]
    Q += (P - Q).mean(axis=0)                 # keep the circuit where it was drawn
    return [(float(Q[i, 0]), float(Q[i, 1]), pts[i][2]) for i in range(n)]


def from_def(tdef):
    """the centre line of a track definition (track_defs.TRACKS entry): its
    `splits` (int9, optional) fork the road round an island, its `widths`
    (int9, optional) widen its long straights, its `dirt` (int9, optional)
    marks the stretches surfaced as dirt."""
    cl = CenterLine(lattice_directions(tdef["pts"]), *tdef["start"], name=tdef["name"],
                    splits=tdef.get("splits", ()), widths=tdef.get("widths"),
                    dirt=tdef.get("dirt", ()), half=tdef.get("half"),
                    min_len=tdef.get("min_len"))
    # (new tracks) the road's physics profile: what the reference car of the
    # advised speeds holds and how it brakes there (ref_scale below)
    cl.physics = tdef.get("physics", "tarmac")
    return cl


def ref_scale(cl) -> tuple:
    """(grip, brakes): the shares of the reference car's lateral grip and of
    its braking that the layout's road profile leaves it (gen_game_data
    PROFILE: tarmac 1, 1) — the converter's path speeds and the rivals'
    baked lines are for THIS car on THIS road, the whole lap."""
    import gen_game_data as GD
    name = getattr(cl, "physics", "tarmac")
    return GD.ref_a_lat_p(name) / GD.REF_A_LAT, GD.PROFILE[name]["brake8"] / 8.0


# --- Y splits (int9): a symmetric fork round an island ------------------------
# A split sits on one AXIS-ALIGNED straight (the rivals' kernel takes a 16-bit
# offset only where the right of travel is exactly 0 or +-1.0: fgtl_dn). The
# centre line carries on straight through the middle of the island; the road
# is two mirror-image BRANCHES either side of it, each at a lateral offset b(u)
# (texels, u along the straight from the fork) from the centre: an S-bend out
# (an arc of radius R turning to the lattice slope 1/3, a straight diagonal,
# an arc back), a parallel run at b = B, and the same S-bend back in. Mirror
# images by construction: the same length and curvature on either side, so
# neither is quicker for any car (the owner's no-shortcut rule).
SPLIT_SLOPE = math.atan2(1.0, 3.0)      # the diagonal: a lattice direction


def split_profile(sp):
    """(u_len, b(u), db/du(u)) of one split definition: dict(edge, at, R, B,
    run). u from 0 (the fork) to u_len (the merge)."""
    R, B, run = float(sp["R"]), float(sp["B"]), float(sp["run"])
    th = SPLIT_SLOPE
    a1 = R * math.sin(th)                       # the first arc's run
    b1 = R * (1 - math.cos(th))
    diag = (B - 2 * b1) / math.sin(th)          # the diagonal's length
    if diag < 0:
        raise TrackError(f"split: B {B:.0f} is under the two arcs' {2 * b1:.0f} (R too large)")
    a2 = a1 + diag * math.cos(th)
    a3 = a2 + a1                                # the S-bend's run
    u_len = 2 * a3 + run

    def one(u):                                 # u in [0, a3]: the S-bend out
        u = np.asarray(u, dtype=np.float64)
        q = np.clip(u, 0.0, a1)
        b = np.where(u <= a1, R - np.sqrt(np.maximum(R * R - q * q, 0.0)), 0.0)
        d = np.where(u <= a1, q / np.sqrt(np.maximum(R * R - q * q, 1e-9)), 0.0)
        m = (u > a1) & (u <= a2)
        b = np.where(m, b1 + (u - a1) * math.tan(th), b)
        d = np.where(m, math.tan(th), d)
        w = np.clip(a3 - u, 0.0, a1)
        m = u > a2
        b = np.where(m, B - (R - np.sqrt(np.maximum(R * R - w * w, 0.0))), b)
        d = np.where(m, w / np.sqrt(np.maximum(R * R - w * w, 1e-9)), d)
        return b, d

    def prof(u):
        u = np.asarray(u, dtype=np.float64)
        bo, do = one(np.clip(u, 0.0, a3))
        bi, di = one(np.clip(u_len - u, 0.0, a3))
        par = (u > a3) & (u < u_len - a3)
        b = np.where(u <= a3, bo, np.where(par, B, bi))
        d = np.where(u <= a3, do, np.where(par, 0.0, -di))
        on = (u >= 0) & (u <= u_len)
        return np.where(on, b, 0.0), np.where(on, d, 0.0)
    return u_len, prof, dict(a1=a1, a3=a3, diag=diag, b1=b1)


class CenterLine:
    """The dense centre line: one sample per ~1 texel, s = 0 at the start line."""

    def __init__(self, pts, start_edge, start_at, name="?", splits=(), widths=None, dirt=(),
                 half=None, min_len=None):
        self.name = name
        self.widths = widths
        # (new tracks) `half`: a constant corridor half-width for the whole lap
        # (RUNWAY 27's cone corridor, ICE MIRROR's ploughed lane) — the
        # waypoint reach derives from it; `min_len`: a layout's own minimum
        # lap length (a slow surface's short lap is not a short race)
        self.half = None if half is None else float(half)
        # the waypoint box's reach (texels, Chebyshev: fgt_race.asm fgtr_track,
        # US_WPREACH; lines_bake's stations): 40, or the corridor's half
        # width + 12 — a car anywhere inside the corridor reaches every
        # waypoint, and one that leaves it by a car's length does not
        self.reach = WP_REACH if half is None else int(round(float(half))) + REACH_PAD
        self.min_len = LEN_MIN if min_len is None else float(min_len)
        pieces = build_pieces(pts)
        # rotate the piece list so the start straight is first
        k = next((i for i, p in enumerate(pieces)
                  if p.kind == "S" and p.vertex == start_edge), None)
        if k is None:
            raise TrackError(f"{name}: no straight leaves control point {start_edge}")
        pieces = pieces[k:] + pieces[:k]
        s = 0.0
        for p in pieces:
            p.s0 = s
            s += p.length
        self.length = s
        # the start line sits on the tile grid when the straight is axis
        # aligned: nudge it (< 8 texels) so the chequer and grid boxes are
        # whole tiles
        p0 = pieces[0]
        start_at = float(start_at)
        sx, cx = math.sin(p0.h0), -math.cos(p0.h0)
        if abs(sx) > 1 - 1e-9 or abs(cx) > 1 - 1e-9:
            base = p0.x0 if abs(sx) > 0.5 else p0.y0
            sign = sx if abs(sx) > 0.5 else cx
            c = base + sign * start_at
            start_at += sign * (round(c / 8.0) * 8.0 - c)
        self.start_at = start_at               # start line: distance into pieces[0]
        self.pieces = pieces
        self.start_straight = pieces[0].length
        n = int(round(self.length))
        self.n = n
        self.ds = self.length / n
        sraw = (np.arange(n) * self.ds + self.start_at) % self.length
        self.x = np.empty(n)
        self.y = np.empty(n)
        self.h = np.empty(n)
        self.k = np.empty(n)
        self.piece = np.empty(n, dtype=np.int32)
        for i, p in enumerate(pieces):
            m = (sraw >= p.s0) & (sraw < p.s0 + p.length)
            x, y, h, kk = p.at(sraw[m] - p.s0)
            self.x[m], self.y[m], self.h[m], self.k[m] = x, y, h, kk
            self.piece[m] = i
        self.s = np.arange(n) * self.ds        # distance from the start line
        self.hw = self._half_width(sraw)
        if self.half is not None:
            self.hw = np.full(n, self.half)
        # DIRT (int9): the stretches of the lap (centre-line distance from the
        # start line, from..to) surfaced as dirt — the circuit, not run-off
        self.dirt_ranges = tuple((float(a), float(b)) for a, b in dirt)
        self.dirt = np.zeros(n, dtype=bool)
        for a, b in self.dirt_ranges:
            self.dirt |= (self.s >= a) & (self.s < b)
        # signed area: + = clockwise on a y-down map
        self.clockwise = float(np.sum(self.x * np.roll(self.y, -1)
                                      - np.roll(self.x, -1) * self.y)) > 0
        # the Y splits: per sample, the branches' offset b either side of the
        # centre (0 off a split) and its slope db/ds
        self.br = np.zeros(n)
        self.brd = np.zeros(n)
        self.splits = []                       # (s_fork, s_merge, the definition)
        for sp in splits:
            k = next((i for i, p in enumerate(pieces)
                      if p.kind == "S" and p.vertex == sp["edge"]), None)
            if k is None:
                raise TrackError(f"{name}: no straight leaves control point {sp['edge']} for a split")
            p = pieces[k]
            if min(abs(math.sin(p.h0)), abs(math.cos(p.h0))) > 1e-9:
                raise TrackError(f"{name}: a split's straight is not axis-aligned")
            u_len, prof, _ = split_profile(sp)
            u0 = float(sp["at"])
            if u0 < 100.0 or u0 + u_len > p.length - 100.0:
                raise TrackError(f"{name}: the split leaves under 100 texels of its straight either end")
            m = self.piece == k
            b, d = prof(sraw[m] - p.s0 - u0)
            self.br[m], self.brd[m] = b, d
            a, _b = self.piece_range(k)
            self.splits.append((a + u0, a + u0 + u_len, dict(sp)))

    # -- the branches of a split -------------------------------------------------
    def branch(self, side, idx=None):
        """(x, y, heading) of the branch on `side` (-1 left of travel, +1
        right): the centre line moved b to that side, turned by atan(db/ds).
        Off a split, the centre line itself."""
        if idx is None:
            idx = slice(None)
        b, d, h = self.br[idx], self.brd[idx], self.h[idx]
        return (self.x[idx] + np.cos(h) * b * side, self.y[idx] + np.sin(h) * b * side,
                h + side * np.arctan(d))

    def branch_offset(self, side, lateral, idx=None):
        """world points `lateral` texels to the right of the branch on `side`,
        square to the branch."""
        x, y, hb = self.branch(side, idx)
        return x + np.cos(hb) * lateral, y + np.sin(hb) * lateral

    def in_split(self, s, pad=0.0):
        """is distance s (from the start line) inside a split (b > 0), widened
        by `pad` texels either end?"""
        s = np.asarray(s, dtype=np.float64) % self.length
        out = np.zeros(s.shape, dtype=bool)
        for a, b, _sp in self.splits:
            out |= ((s - (a - pad)) % self.length) < (b - a + 2 * pad)
        return out

    # -- derived profiles ----------------------------------------------------
    def _half_width(self, sraw, taper=96.0):
        """24 texels, widening smoothly to 32 along the start straight — and
        (int9, the definition's `widths`) to `half` along every other
        straight at least `min_len` long: the normal width for `hold` texels
        at each end of it, then a smoothstep over `taper` (the owner: "wider
        in certain straightaways on the first race ... but narrow into the
        curve")."""
        L0 = self.pieces[0].length
        d = np.minimum(sraw, L0 - sraw)            # distance inside piece 0
        t = np.clip(d / taper, 0.0, 1.0)
        t = np.where(sraw < L0, t * t * (3 - 2 * t), 0.0)
        hw = ROAD_HALF + (START_HALF - ROAD_HALF) * t
        w = self.widths
        if w:
            for p in self.pieces[1:]:
                if p.kind != "S" or p.length < w["min_len"]:
                    continue
                into = sraw - p.s0
                inside = (into >= 0) & (into < p.length)
                e = np.minimum(into, p.length - into) - w["hold"]
                u = np.clip(e / w["taper"], 0.0, 1.0)
                u = u * u * (3 - 2 * u)
                hw = np.where(inside, ROAD_HALF + (w["half"] - ROAD_HALF) * u, hw)
        return hw

    def piece_range(self, i):
        """(s_from, s_to) of piece i measured from the start line (s_to may
        exceed the loop length for the piece the start line sits in)."""
        p = self.pieces[i]
        a = (p.s0 - self.start_at) % self.length
        return a, a + p.length

    def at_s(self, s):
        """index of the dense sample at distance s from the start line."""
        return int(round((s % self.length) / self.ds)) % self.n

    def offset(self, lateral, idx=None):
        """world points `lateral` texels to the RIGHT of travel."""
        if idx is None:
            idx = slice(None)
        return (self.x[idx] + np.cos(self.h[idx]) * lateral,
                self.y[idx] + np.sin(self.h[idx]) * lateral)

    # -- the rules of the road -----------------------------------------------
    def validate(self):
        errs = []
        if not (self.min_len <= self.length <= LEN_MAX):
            errs.append(f"length {self.length:.0f} outside {self.min_len:.0f}..{LEN_MAX}")
        for i, p in enumerate(self.pieces):
            if p.kind == "A" and p.radius < MIN_RADIUS - 1e-6:
                errs.append(f"corner at control point {p.vertex}: radius "
                            f"{p.radius:.0f} < {MIN_RADIUS:.0f}")
        if self.start_straight < START_STRAIGHT_MIN:
            errs.append(f"start straight {self.start_straight:.0f} < "
                        f"{START_STRAIGHT_MIN:.0f}")
        if not (150 <= self.start_at <= self.start_straight - 250):
            errs.append("start line must leave 150 texels of straight behind "
                        "and 250 ahead")
        m = 200.0
        if (self.x.min() < m or self.y.min() < m or self.x.max() > WORLD - m
                or self.y.max() > WORLD - m):
            errs.append("centre line enters the 200-texel wrap border")
        gap, where = self.min_spacing()
        if gap < SPACING_MIN - 0.5:
            errs.append(f"non-consecutive road only {gap:.0f} texels apart near "
                        f"({where[0]:.0f}, {where[1]:.0f})")
        if errs:
            raise TrackError(f"{self.name}: " + "; ".join(errs))
        return gap

    def min_spacing(self, stride=8):
        """smallest centre-to-centre distance between two points more than
        SPACING_ARC apart along the loop (torus metric)."""
        idx = np.arange(0, self.n, stride)
        x, y, s = self.x[idx], self.y[idx], self.s[idx]
        best, where = 1e9, (0.0, 0.0)
        for a in range(0, len(idx), 256):
            dx = np.abs(x[a:a + 256, None] - x[None, :])
            dy = np.abs(y[a:a + 256, None] - y[None, :])
            dx = np.minimum(dx, WORLD - dx)
            dy = np.minimum(dy, WORLD - dy)
            d = np.hypot(dx, dy)
            ds = np.abs(s[a:a + 256, None] - s[None, :])
            ds = np.minimum(ds, self.length - ds)
            d[ds <= SPACING_ARC] = 1e9
            j = int(np.argmin(d))
            if d.flat[j] < best:
                best = float(d.flat[j])
                r = a + j // d.shape[1]
                where = (float(x[r]), float(y[r]))
        return best, where

    # -- driving data --------------------------------------------------------
    def path_points(self):
        """indices of the dense samples for the racing-line records: N points
        evenly spaced along the loop (48 texels nominal) from the start line."""
        n = int(round(self.length / PATH_STEP))
        if n > PATH_MAX:
            raise TrackError(f"{self.name}: {n} path records > {PATH_MAX}")
        return np.array([self.at_s(i * self.length / n) for i in range(n)])

    def grid_slots(self):
        """six (x, y, heading_rad) grid slots behind the line: 2 x 3 staggered.
        Slot 0 is pole: front, on the left of the road."""
        out = []
        for i in range(6):
            back = GRID_FIRST + GRID_ROW * i
            lat = -GRID_LAT if i % 2 == 0 else GRID_LAT
            j = self.at_s(-back)
            x, y = self.offset(lat, j)
            out.append((float(x), float(y), float(self.h[j])))
        return out


GRID_FIRST = 18.0     # the pole slot's centre, texels behind the start line
GRID_ROW = 20.0       # stagger: each slot this much further back than the last
GRID_LAT = 12.0       # lateral offset of the two columns from the centre line


def speed_profile(cl, a_lat, a_brake, v_top=8.0):
    """advised speed (texels/frame) per dense sample: the cornering limit
    sqrt(a_lat * R), pulled down ahead of each corner by a braking-distance
    backward pass  v[i] <= sqrt(v[i+1]^2 + 2 a_brake ds). a_lat and a_brake
    may be per dense sample (int9: a dirt stretch's own grip and brakes)."""
    k = np.abs(cl.k)
    v = np.where(k > 1e-9, np.sqrt(a_lat / np.maximum(k, 1e-9)), v_top)
    v = np.minimum(v, v_top)
    a_brake = np.broadcast_to(np.asarray(a_brake, dtype=np.float64), v.shape)
    for _ in range(2):                       # twice round the loop: it is closed
        for i in range(cl.n - 1, -1, -1):
            nxt = v[(i + 1) % cl.n]
            lim = math.sqrt(nxt * nxt + 2 * a_brake[i] * cl.ds)
            if v[i] > lim:
                v[i] = lim
    return v
