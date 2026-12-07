#!/usr/bin/env python3
"""lines_model.py — the baked lines read back from the ROM's own bytes, and a
follower's lap worked out in Python.

A rival on a baked line (engine/features/fgt_race/fgt_lines.asm) has no
physics left to surprise anyone: its pace is the line's speed code for the
cell times its AISPD (int9: its AISPDD on the circuit's dirt cells), capped
at its AITOP; under it the car pulls by its own acceleration row for its
speed band (the 32 words fgtr_stats builds for the car at the race's arm:
gen_game_data.accel_row; three quarters of it on dirt), over it it slows at
FGT_LN_DECEL; it runs CAR_SPD / 256 texels of centre line a tick (4096 a
station). This module
repeats that integer arithmetic tick for tick, so a rival's lap ALONE (no
contact, no pass, no catch-up) is a number the build knows — what the field
design works from (tools/fgt/field_design.py), and what tests and
tools/fgt/lines_watch.py hold the emulator to.

It also repeats the kernel's GEOMETRY from the blobs' bytes alone (not from
the bake's own Python objects): the centre at a station (its block's
checkpoint and the chords after it), the right of travel (the tangent
between two chords), and a line's point there — `Track.point`.

    python3 tools/fgt/lines_model.py TRACK --car MODEL TUNE DRIVER LINE [...]
"""
from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "build" / "assets" / "fgt"
INC = ROOT / "build" / "fgt" / "fgt_lines.inc"

DECEL = 26          # fgt_lines.asm FGT_LN_DECEL
BANDS = 32          # forge_gt FGT_BANDS: quarter-texel bands (15 km/h)
SF_ONE = 4096
BLOCK = 16
NL = 3              # real lines; 3 and 4 are the lanes


def equates(path: Path) -> dict:
    out = {}
    for name, val in re.findall(r"^(\w+)\s*=\s*(-?\d+)", path.read_text(), re.M):
        out[name] = int(val)
    return out


def inc_for(assets: Path) -> Path:
    """fgt_lines.inc beside an asset directory: the tree's (build/assets/fgt
    -> build/fgt) or a frozen copy's (DIR/assets -> DIR/fgt)."""
    for c in (assets.parent / "fgt" / "fgt_lines.inc", assets.parent.parent / "fgt" / "fgt_lines.inc"):
        if c.exists():
            return c
    return INC


def s16(v: int) -> int:
    v &= 0xFFFF
    return v - 65536 if v >= 32768 else v


def s8(v: int) -> int:
    return v - 256 if v >= 128 else v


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


class Data:
    def __init__(self, assets: Path = ASSETS, inc: Path | None = None):
        self.eq = equates(inc or inc_for(assets))
        self.st = (assets / "fgt_lines_st.bin").read_bytes()
        self.cell = (assets / "fgt_lines_cell.bin").read_bytes()
        self.stats = (assets / "fgt_stats.bin").read_bytes()
        self.sin = struct.unpack("<1024h", (assets / "fgt_sin.bin").read_bytes())
        self._tracks = {}

    def track(self, t: int) -> "Track":
        if t not in self._tracks:
            self._tracks[t] = Track(self, t)
        return self._tracks[t]

    def accel(self, accrow, spd: int) -> int:
        """the pull at speed `spd` (8.8) from a car's acceleration row (its
        32 words, as the race's arm built them)."""
        return accrow[min(spd >> 6, BANDS - 1)]


class Track:
    """One circuit's section of the blobs, as the kernel reads it."""

    def __init__(self, d: Data, t: int):
        e = d.eq
        self.d, self.t = d, t
        self.S = e[f"FGT_LN_T{t}_S"]
        self.nwp = e[f"FGT_LN_T{t}_NWP"]
        self.h0 = e[f"FGT_LN_T{t}_H"]
        self.doff = [e[f"FGT_LN_T{t}_D{k}"] for k in range(NL)] + [e["FGT_LN_LANE0"], e["FGT_LN_LANE1"]]
        self.voff = [e[f"FGT_LN_T{t}_V{k}"] for k in range(NL + 2)]
        self.poff = [e[f"FGT_LN_T{t}_P{k}"] for k in range(3)]
        self.wsoff = e[f"FGT_LN_T{t}_WS"]
        self.coff = e[f"FGT_LN_T{t}_C"]
        # (int9) a Y split: its stations, B table and each line's branch
        self.bs, self.bn = e.get(f"FGT_LN_T{t}_BS", 0), e.get(f"FGT_LN_T{t}_BN", 0)
        self.boff, self.bside = e.get(f"FGT_LN_T{t}_B", 0), e.get(f"FGT_LN_T{t}_BSIDE", 0)
        # (int9) the dirt cells
        self.df, self.dt = e.get(f"FGT_LN_T{t}_DF", 0), e.get(f"FGT_LN_T{t}_DT", 0)
        # (revisits) a second run of dirt cells
        self.df2, self.dt2 = e.get(f"FGT_LN_T{t}_DF2", 0), e.get(f"FGT_LN_T{t}_DT2", 0)
        self._p = {}

    # ---- the bytes ---------------------------------------------------------
    def H(self, i: int) -> int:
        """the chord heading at station i (-1 .. S + 1)."""
        return self.d.st[self.h0 + 1 + i]

    def br(self, line: int, i: int) -> int:
        """fgtl_br: through the split, the branch on the line's side (quarter
        texels, signed), else 0."""
        k = i - self.bs
        if not 0 <= k < self.bn:
            return 0
        b = struct.unpack_from("<H", self.d.st, self.boff + 2 * k)[0]
        return b if self.bside >> line & 1 else -b

    def D(self, line: int, i: int) -> int:
        """the line's offset from the centre line at station i, as the kernel
        works it out: the byte, and through a split its branch (fgtl_dread)."""
        return s8(self.d.st[self.doff[line] + i]) + self.br(line, i)

    def dirt(self, cell: int) -> bool:
        """(int9) a dirt cell: fgtl_pace's LB_DF <= cell < LB_DT, (revisits)
        or LB_DF2 <= cell < LB_DT2."""
        return self.df <= cell < self.dt or self.df2 <= cell < self.dt2

    def code(self, line: int, cell: int) -> int:
        return self.d.cell[self.voff[line] + cell]

    def window(self, a: int, b: int, cell: int) -> int:
        return self.d.cell[self.poff[a + b - 1] + cell]

    def ws(self, w: int) -> int:
        return struct.unpack_from("<H", self.d.st, self.wsoff + 2 * w)[0]

    def checkpoint(self, k: int) -> tuple:
        return struct.unpack_from("<HH", self.d.st, self.coff + 4 * k)

    # ---- the kernel's geometry ----------------------------------------------
    def chord(self, i: int) -> tuple:
        h = self.H(i)
        return self.d.sin[(4 * h) & 1023], -self.d.sin[(4 * h + 256) & 1023]

    def tangent(self, i: int) -> int:
        """fgtl_tan for station i: the heading between chords i - 1 and i,
        as fgt_sin's 1024 steps a turn."""
        h0, h1 = self.H(i - 1), self.H(i)
        d = ((h1 - h0 + 128) & 255) - 128
        return (2 * h0 + d) * 2 & 1023

    def normal(self, i: int) -> tuple:
        t = self.tangent(i)
        return self.d.sin[(t + 256) & 1023], self.d.sin[t]

    def centre(self, i: int) -> tuple:
        """P[i], 12.4: its block's checkpoint and the chords after it (i == S
        is the lap: P[0])."""
        if i >= self.S:
            i -= self.S
        if i not in self._p:
            k = i // BLOCK
            x, y = self.checkpoint(k)
            for j in range(k * BLOCK, i):
                cx, cy = self.chord(j)
                x, y = (x + cx) & 0xFFFF, (y + cy) & 0xFFFF
            self._p[i] = (x, y)
        return self._p[i]

    def centre_next(self, i: int) -> tuple:
        """P[i + 1] as fgtl_next makes it: a checkpoint at a block's start
        (station 0 past the lap), else P[i] and the chord."""
        j = i + 1
        if j >= self.S:
            j = 0
        if j % BLOCK == 0:
            return self.checkpoint(j // BLOCK)
        x, y = self.centre(i)
        cx, cy = self.chord(i)
        return (x + cx) & 0xFFFF, (y + cy) & 0xFFFF

    def point(self, line: int, i: int, sf: int, lat: int = 0) -> tuple:
        """where fgtl_station / fgtl_step / fgtl_place put a follower on
        `line` at station i, fraction sf (0..4095), lat (8.8 texels) off the
        line: (x, fx, y, fy) as CAR_X / CAR_FX / CAR_Y / CAR_FY."""
        p0, p1 = self.centre(i), self.centre_next(i)
        n0, n1 = self.normal(i), self.normal(i + 1)
        d0, d1 = self.D(line, i), self.D(line, i + 1)
        qx, qy = (p0[0] + dn(d0, n0[0])) & 0xFFFF, (p0[1] + dn(d0, n0[1])) & 0xFFFF
        qdx = (p1[0] + dn(d1, n1[0]) - qx) & 0xFFFF
        qdy = (p1[1] + dn(d1, n1[1]) - qy) & 0xFFFF
        f = sf >> 4
        x = (qx + fmul(qdx, f)) & 0xFFFF
        y = (qy + fmul(qdy, f)) & 0xFFFF
        lat = s16(lat)
        if lat:
            nfx = (n0[0] + fmul((n1[0] - n0[0]) & 0xFFFF, f)) & 0xFFFF
            nfy = (n0[1] + fmul((n1[1] - n0[1]) & 0xFFFF, f)) & 0xFFFF
            lq = lat >> 6
            x = (x + dn(lq, nfx)) & 0xFFFF
            y = (y + dn(lq, nfy)) & 0xFFFF
        return x >> 4, (x & 15) << 4, y >> 4, (y & 15) << 4

    # ---- pace ------------------------------------------------------------------
    def target(self, line: int, st: int, aispd: int, aitop: int, aispdd: int | None = None) -> int:
        """the pace on `line` at station `st`: the cell's code times the
        car's AISPD — its AISPDD on a dirt cell (int9; None: the AISPD) —
        never past its AITOP."""
        c = st >> 1
        k = aispdd if (aispdd is not None and self.dirt(c)) else aispd
        return min((self.code(line, c) * k) >> 4, aitop)


def pull(a: int, dirt: bool) -> int:
    """fgtr_pull on a follower's own surface: a - a/4 on dirt (int9)."""
    return a - (a >> 2) if dirt else a


def decel(track) -> int:
    """US_LNDEC on this layout: DECEL (the level's: rec_seeds scales it) at
    the eighths of the brakes its road's profile leaves (fgt_race.asm
    fgtr_prof; tarmac: DECEL itself)."""
    import gen_game_data as C
    b8 = C.profile_words(C.track_profile(track))["BRAKE"]
    return DECEL if b8 == 8 else (DECEL * b8) >> 3


def predict(tr: Track, aispd: int, aitop: int, accrow, line: int,
            laps: int = 3, st: int = 0, sf: int = 0, spd: int = 0, standing: bool = False,
            aispdd: int | None = None) -> list:
    """Ticks for each lap a follower alone runs on `line`, starting at
    station `st` (fraction `sf`) at speed `spd`; the first lap counted is the
    one that begins at the first wrap of the station past 0. `standing`:
    the ticks to that first wrap come first (from rest at the line: the
    standing lap), then the `laps` laps. `aispdd` (int9): the car's pace
    scale on dirt cells (None: its AISPD there too — only right on a
    circuit with no dirt)."""
    if aispdd is None and tr.dt:
        raise ValueError(f"track {tr.t} has dirt: predict needs the car's AISPDD")
    spf = 0
    out = []
    t = 0
    start = None
    dec = decel(tr.t)
    while len(out) < laps and t < 60 * 60 * 20:
        tgt = tr.target(line, st, aispd, aitop, aispdd)
        if spd < tgt:
            a = pull(tr.d.accel(accrow, spd), tr.dirt(st >> 1)) + spf
            spf = a & 255
            spd = min(spd + (a >> 8), tgt)
        else:
            spd = max(spd - dec, tgt)
        sf += spd
        if sf >= SF_ONE:
            sf -= SF_ONE
            st += 1
            if st == tr.S:
                st = 0
                if start is not None:
                    out.append(t + 1 - start)
                elif standing:
                    out.append(t + 1)
                    laps += 1
                start = t + 1
        t += 1
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("track", type=int)
    ap.add_argument("--car", nargs=4, type=int, action="append", metavar=("MODEL", "TUNE", "DRIVER", "LINE"),
                    required=True)
    ap.add_argument("--laps", type=int, default=3)
    a = ap.parse_args()
    import field_design as FD
    tr = Data().track(a.track)
    for model, tune, driver, line in a.car:
        p = FD.tables().car(model, tune, driver, a.track)
        laps = predict(tr, p["AISPD"], p["AITOP"], p["ACCROW"], line, a.laps, aispdd=p.get("AISPDD"))
        print(f"model {model} tune {tune} driver {driver} line {line}: "
              + " ".join(f"{n / 60:.2f}" for n in laps) + " s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
