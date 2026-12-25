#!/usr/bin/env python3
"""arrival_fx.py — the opening's arrival, as data (docs/fgt/opening_spec.md §3).

From beat 124 the film's last picture stands still, and it IS the title's
picture without its logo. The arrival (game/forge_gt/msu1/arrival.inc) puts
the title's own tiles behind it, changes from one to the other in one VBlank,
opens the bars, and sends a beam across that uncovers the logo on beat 126.
What it needs beyond the title's own data:

THE LOGO-LESS PICTURE. art/fgt/ui/src/title_bare.png, exact, as tiles of the
title's two layers. Only the cells where the logo is differ from the title's.
Colours: title_bare.json's, in BG palette 0 (entries 4..9) and the sky
palettes' star entries, all of them off the screen until beat 126.

WHERE TILES STAND. The film's last picture (buffer A and the shared tiles) is
on screen while the title's are written, so three things are not in their
final places at the change:
  * the title's tiles 0..255 are under buffer A: the ones the picture's window
    uses stand a second time over tiles only the closed bars hide (a few runs
    of the title's own data: FGA_PIECE_LIST);
  * the logo-less tiles of the film's window are where the intro card's lines
    map is on the title (T1, tiles 896.. of BG1, 384.. of BG2);
  * the others (T2) where the card's own tiles and map are, under the film's
    shared tiles until the change.
The settled title uses none of T1 and T2.

THE LOGO, as at most 60 16x16 sprites holding exactly its pixels, uncovered
along a slanted window's edge; six palettes are the logo white-hot to nearly
cool, a seventh the logo's own colours. THE BEAM, 2bpp, on BG3 (16x16 tiles, so
its map is 512 pixels wide), three brightnesses added as light: CGRAM 1..3.

Everything is checked here against the pictures before it is written: the
window at the change equals the bare picture, the sprites over it the title's.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "fgt"), str(ROOT / "art" / "fgt" / "ui")]
import opening_pack as K     # noqa: E402
import title_night as TN     # noqa: E402
import ui_convert as U       # noqa: E402

SRC = ROOT / "art/fgt/ui/src"
ROW0, ROWS, COL0, COLS = 5, 18, 2, 28       # the film's window, in cells
SNAP = 99                                   # cells (see main)
LROWS = 10                                  # the logo is in map rows 0..9
T1_BG1, T1_BG2, T1_N = 896, 384, 128        # tile numbers of T1, and its size
T2_BG2 = (608, 704)                         # T2: BG2's tiles 608..671 and 704..767
T2_N = (64, 64)
SUN_BLOCK = {(7, 2), (7, 3), (7, 4), (7, 5)}        # title_night.T_SUN's, of the 8x8 blocks
SLOTS = [b for b in ((r, c) for r in range(8) for c in range(8)) if b not in SUN_BLOCK]
HEAT = {4: .95, 5: .78, 6: .60, 7: .43, 2: .27, 0: .13, 3: 0.0}      # OBJ palettes, in the order a letter cools
HOT = np.array([31, 30, 28])
REACH = 32                                  # pixels from the beam's core that it lights, at most
BEAM_X0 = 288                               # the beam's core on line 0, layer pixels
BEAM_RGB = [(5, 4, 5), (14, 12, 11), (31, 29, 26)]   # colours 1..3: glow, light, core
FLASH = [8, 8, 7, 6, 6, 5, 4, 3, 2, 2, 1]            # from beat 126, a level a frame


def words(rgb):
    b = np.asarray(rgb).astype(int) >> 3
    return b[..., 0] | b[..., 1] << 5 | b[..., 2] << 10


def unword(w):
    w = np.asarray(w)
    return np.stack([w & 31, w >> 5 & 31, w >> 10 & 31], -1)


def reword(c):
    c = np.clip(np.round(c), 0, 31).astype(int)
    return c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10


def hot_of(v):
    """how far to white-hot the logo is at flash level v."""
    return .5 * (v / FLASH[0]) ** 1.3


class Bank:
    """tiles, a flipped one shared."""

    def __init__(self):
        self.tiles, self.index = [], {}

    def put(self, t):
        for flip, v in ((0, t), (0x4000, t[:, ::-1]), (0x8000, t[::-1]), (0xC000, t[::-1, ::-1])):
            if v.tobytes() in self.index:
                return self.index[v.tobytes()], flip
        self.index[t.tobytes()] = len(self.tiles)
        self.tiles.append(t)
        return len(self.tiles) - 1, 0


def last_of(region):
    """the film picture the player stops on: the first that stands still and is in buffer A (an odd one)."""
    k = (K.frame_of(K.TITLE_BEAT - 2, region) - K.frame_of(K.LOGO_BEATS, region) + 1) // 2
    return k + 1 - k % 2


def schedule(region):
    """a record a display frame from FIRST to beat 126: the bars' top and side
    left (lines, pixels), the beam's core on line 0 (signed)."""
    hz, end = K.HZ[region], K.frame_of(K.TITLE_BEAT, region)
    still = K.frame_of(K.TITLE_BEAT - 2, region)
    # the title's tiles are behind the picture six frames after the film's last one goes up
    shut = K.frame_of(K.LOGO_BEATS, region) + 2 * last_of(region) + 7
    wide = still + round(1.25 * K.BEAT * hz)
    run = end - wide                                    # the beam's frames
    out = []
    for f in range(shut, end):
        u = min(1.0, (f - shut + 1) / (wide - shut))
        u = u * u * (3 - 2 * u)
        c = -72 + 410 * (f - wide + 1) / run if f >= wide else -400
        out.append((round(40 * (1 - u)), round(16 * (1 - u)), round(c)))
    return shut, wide, end, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("inc", type=Path)
    a = ap.parse_args()
    b = TN.build(a.out)
    pal = np.array([b["start"][i] for i in range(128)]).reshape(8, 16)
    fg, _ = U.load_indexed(SRC / "title.png", 256, 224)
    sky, _ = U.load_indexed(SRC / "title_sky.png", 256, 224)
    bare = words(Image.open(SRC / "title_bare.png").convert("RGB"))
    look = np.where(fg % 16 == 0, pal.ravel()[sky], pal.ravel()[fg])
    gone = bare != look                                 # the logo's pixels
    ys, xs = np.nonzero(gone)
    assert ys.max() < LROWS * 8, "the logo leaves its rows"
    extra = json.loads((SRC / "title_bare.json").read_text())
    tmp = pal.copy()
    tmp[0, 0] = 0                                       # the backdrop: the bars
    tmp[0, 1:4], tmp[0, 4:10] = [int(reword(np.array(c))) for c in BEAM_RGB], extra["own"]
    for p, c in zip((5, 6, 7), extra["sky"]):
        tmp[p, 12:16] = c

    # ---- the final maps, and the cells with the logo off --------------------------
    bg1 = np.frombuffer((a.out / "fgt_ui_title_map.bin").read_bytes(), "<u2")[:32 * 28].reshape(28, 32).astype(int)
    bg2 = b["sky_map"].reshape(28, 32).astype(int)
    chr1 = U.decode_tiles((a.out / "fgt_ui_title_chr.bin").read_bytes(), 4)
    empty = next(i for i, t in enumerate(chr1) if not t.any())
    PRIO = 1 << 13
    m1, m2 = bg1.copy(), bg2.copy()
    t1, t2, where = Bank(), Bank(), {}
    fgp, skp = {p: set(tmp[p, 1:].tolist()) for p in range(1, 5)}, {p: set(tmp[p, 1:].tolist()) for p in (5, 6, 7)}
    fgp[0] = set(tmp[0, 4:].tolist())

    def index(p, cell, on):
        lut = {}
        for i in range(15, 3 if p == 0 else 0, -1):
            lut[int(tmp[p, i])] = i
        return np.array([[lut[int(v)] if o else 0 for v, o in zip(r, q)] for r, q in zip(cell, on)], np.uint8)
    cells = [(r, c) for r in range(LROWS) for c in range(32) if gone[r * 8:r * 8 + 8, c * 8:c * 8 + 8].any()]
    # (the few others with a pixel of palette 0's first nine, which the arrival has other uses for)
    cells += [(r, c) for r in range(28) for c in range(32) if (r, c) not in cells
              and ((fg[r * 8:r * 8 + 8, c * 8:c * 8 + 8] > 0) & (fg[r * 8:r * 8 + 8, c * 8:c * 8 + 8] < 10)).any()]
    inside = lambda r, c: ROW0 <= r < ROW0 + ROWS and COL0 <= c < COL0 + COLS     # noqa: E731

    # outside the film's window no picture is on the screen to agree with, and front tiles are scarce: the cells that come
    # nearest to a sky palette's colours take them
    near = []
    for r, c in cells:
        cell = bare[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
        if inside(r, c) or any(set(cell.ravel().tolist()) <= skp[p] for p in skp):
            continue
        for p in skp:
            q = np.array(sorted(skp[p]))
            d = np.abs(unword(cell)[:, :, None] - unword(q)[None, None]).sum(-1)
            near.append((int(d.min(-1).max()), int(d.min(-1).sum()), r, c, p, q[d.argmin(-1)]))
    snapped = {}
    for worst, total, r, c, p, cell in sorted(near, key=lambda q: q[:5]):
        if (r, c) not in snapped and len(snapped) < SNAP:
            snapped[r, c] = worst
            bare[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = cell
    print(f"arrival_fx: {len(near) // 3} cells outside need the front layer; {len(snapped)} snapped to the sky's colours, "
          f"off by at most {max(snapped.values())} steps of 31 over the three channels")
    for r, c in sorted(cells, key=lambda q: not inside(*q)):
        cell = bare[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
        have, all_ = set(cell.ravel().tolist()), np.ones((8, 8), bool)
        k = next((p for p in skp if have <= skp[p]), None)
        f = None if k is not None else next((p for p in fgp if have <= fgp[p]), None)
        if k is None and f is None:
            f, k = next((f, k) for f in fgp for k in skp if have <= fgp[f] | skp[k])
            on = ~np.isin(cell, sorted(skp[k]))
        else:
            on = all_ if k is None else ~all_

        def put(t, layer):
            near = inside(r, c) or layer == 1 or len(t2.tiles) >= sum(T2_N)
            bank = t1 if near else t2
            n, flip = bank.put(t)
            if bank is t1:
                return (T1_BG1 if layer == 1 else T1_BG2) + n | flip
            return (T2_BG2[0] + n if n < T2_N[0] else T2_BG2[1] + n - T2_N[0]) | flip
        if f is None:
            m1[r, c] = empty | PRIO
        else:
            m1[r, c] = put(index(f, cell, on), 1) | f << 10 | PRIO
        if k is not None:
            m2[r, c] = put(index(k, cell, ~on), 2) | k << 10
    assert len(t1.tiles) <= T1_N and len(t2.tiles) <= sum(T2_N), (len(t1.tiles), len(t2.tiles))

    # the rows the title's own maps do not have right: 0..R1 - 1, 0..R2 - 1
    R1, R2 = (int(np.nonzero((x != y).any(1))[0].max()) + 1 for x, y in ((m1, bg1), (m2, bg2)))

    # ---- the change's own map: tiles under buffer A from their second copy ----------
    win = m1[ROW0:ROW0 + ROWS, COL0:COL0 + COLS] & 1023
    low = np.unique(win[win < 256])
    used = np.zeros(640, bool)
    used[win[(win >= 256) & (win < 640)]] = True
    free = np.nonzero(~used[256:])[0] + 256
    gap = max(np.split(free, np.nonzero(np.diff(free) > 1)[0] + 1), key=len)
    runs = [[int(q[0]), int(q[-1]) + 1] for q in np.split(low, np.nonzero(np.diff(low) > 1)[0] + 1)]
    while len(runs) > 1:                                # fewer, longer pieces, while they fit
        k = min(range(len(runs) - 1), key=lambda i: runs[i + 1][0] - runs[i][1])
        if sum(q[1] - q[0] for q in runs) + runs[k + 1][0] - runs[k][1] > len(gap):
            break
        runs[k:k + 2] = [[runs[k][0], runs[k + 1][1]]]
    assert sum(q[1] - q[0] for q in runs) <= len(gap)
    moved, at = {}, int(gap[0])
    pieces = []                                         # (title tile, tiles, where)
    for q in runs:
        pieces.append((q[0], q[1] - q[0], at))
        for t in range(*q):
            moved[t] = at
            at += 1
    first = m1.copy()
    for r in range(28):
        for c in range(32):
            t = int(first[r, c]) & 1023
            if t < 256:                                 # (only the bars hide the ones not moved)
                first[r, c] = first[r, c] - t + moved[t] if t in moved else empty | PRIO
    # nothing outside the window may show; and nothing in it be a tile not yet there
    w = first[ROW0:ROW0 + ROWS, COL0:COL0 + COLS] & 1023
    assert (w >= 256).all()

    # ---- proof: the window from these tiles is the bare picture ----------------------
    vram1 = np.zeros((1024, 8, 8), np.uint8)
    vram1[256:640] = np.array(chr1)[256:640]
    for t, q in moved.items():
        vram1[q] = chr1[t]
    vram1[T1_BG1:T1_BG1 + len(t1.tiles)] = t1.tiles
    vram2 = np.zeros((1024, 8, 8), np.uint8)
    vram2[TN.SKY_BASE:TN.SKY_BASE + len(b["sky_tiles"])] = b["sky_tiles"]
    vram2[T1_BG2:T1_BG2 + len(t1.tiles)] = t1.tiles

    def screen(m_1, m_2, v1, v2, p):
        def layer(m, v):
            o = np.zeros((224, 256), int)
            for r in range(28):
                for c in range(32):
                    e = int(m[r, c])
                    t = v[e & 1023]
                    t = t[:, ::-1] if e & 0x4000 else t
                    t = t[::-1] if e & 0x8000 else t
                    o[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = np.where(t > 0, t + (e >> 10 & 7) * 16, 0)
            return o
        x, y = layer(m_1, v1), layer(m_2, v2)
        return p.ravel()[np.where(x > 0, x, y)]
    s = screen(first, m2, vram1, vram2, tmp)
    box = np.s_[40:184, 16:240]
    assert (s[box] == bare[box]).all(), "the change is seen"
    full1, full2 = vram1.copy(), vram2.copy()
    full1[:640] = np.array(chr1)[:640]
    for i, t in enumerate(t2.tiles):
        full2[T2_BG2[0] + i if i < T2_N[0] else T2_BG2[1] + i - T2_N[0]] = t
    assert (screen(m1, m2, full1, full2, tmp) == bare).all(), "the open picture is not the bare title"

    # ---- the logo's sprites -------------------------------------------------------------
    cols = sorted({int(v) for v in look[gone]})
    assert len(cols) <= 9
    ink = np.where(gone, np.searchsorted(cols, look) + 1, 0).astype(np.uint8)
    ink = np.pad(ink, ((0, 32), (0, 32)))
    spr = []
    for y in range(0, LROWS * 8, 16):
        c = 0
        while c < 32:
            if ink[y:y + 16, c * 8:c * 8 + 8].any():
                spr.append((c * 8, y))
                c += 2
            else:
                c += 1
    assert len(spr) <= len(SLOTS) and max(x for x, _ in spr) <= 240, len(spr)
    obj = np.zeros((128, 128), np.uint8)
    lst = bytearray()
    for (x, y), (r, c) in zip(spr, SLOTS):
        obj[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = ink[y:y + 16, x:x + 16]
        lst += bytes([x, y, r * 32 + c * 2, 0])
    _, sun = TN.discs()
    for i, (r, c) in enumerate(sorted(SUN_BLOCK)):      # the evening's own sun, in its place
        obj[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = sun[(i >> 1) * 16:(i >> 1) * 16 + 16, (i & 1) * 16:(i & 1) * 16 + 16]
    cg = np.zeros(256, int)
    cg[:128] = tmp.ravel()
    cg[128:176] = np.frombuffer((a.out / "fgt_title_fx_pal.bin").read_bytes(), "<u2")[:48]
    base = unword(np.array(cols))
    suns = [int(TN.w555(c)) for c in TN.SUN]
    for p, h in HEAT.items():
        o = 128 + p * 16
        cg[o + 1:o + 1 + len(cols)] = reword(base + (HOT - base) * h)
        if p not in (0, 2):
            cg[o + 10:o + 12] = suns
    # after the hit: BG palette 0's logo entries, cooling (a row a frame)
    li = [i for i in range(1, 16) if int(pal[0, i]) in cols and i > 3]
    flash = [reword(unword(pal[0, li]) + (HOT - unword(pal[0, li])) * hot_of(v)) for v in FLASH] + [pal[0, li]]

    # ---- the beam ---------------------------------------------------------------------------
    yy, xx = np.mgrid[0:256, 0:512]
    d = np.abs(xx + (yy >> 1) - BEAM_X0).astype(float)
    bay = np.tile(np.array([[0, 2], [3, 1]]) / 4 + .125, (128, 256))
    lvl = np.interp(d, [0, 5, 9, 16, 30], [3, 3, 2, 1, 0])
    img = np.minimum(3, np.floor(lvl + bay)).astype(np.uint8)
    big, bmap = Bank(), np.zeros((16, 32), int)
    big.put(np.zeros((16, 16), np.uint8))
    for r in range(16):
        for c in range(32):
            t = img[r * 16:r * 16 + 16, c * 16:c * 16 + 16]
            key = t.tobytes()
            if key not in big.index:
                big.index[key] = len(big.tiles)
                big.tiles.append(t)
            bmap[r, c] = big.index[key]
    nb = len(big.tiles)
    sheet = np.zeros((-(-nb // 8) * 16, 128), np.uint8)
    for i, t in enumerate(big.tiles):
        sheet[i // 8 * 16:i // 8 * 16 + 16, i % 8 * 16:i % 8 * 16 + 16] = t
    beam_base = 320                                     # as BG3 counts from $6000: the stars' second lot
    bmap = np.where(bmap >= 0, beam_base + bmap // 8 * 32 + bmap % 8 * 2, 0) | PRIO
    beam = U.encode_tiles(U.cut_tiles(sheet), 2)
    assert beam_base % 16 == 0 and len(beam) <= 1024, len(beam)

    ramp = bytes(np.clip(np.floor(400 - np.arange(1200) / 2), 0, 255).astype(np.uint8).tolist())
    w16 = lambda v: np.asarray(v).astype("<u2").tobytes()          # noqa: E731
    inc = ["; GENERATED by tools/fgt/arrival_fx.py; do not edit",
           f"FGA_PIECES = {len(pieces)}", f"FGA_EMPTY = {empty}",
           f"FGA_T1 = {len(t1.tiles)}", f"FGA_T2A = {min(len(t2.tiles), T2_N[0])}", f"FGA_T2B = {max(0, len(t2.tiles) - T2_N[0])}",
           f"FGA_ROW0 = {ROW0}", f"FGA_ROWS = {ROWS}", f"FGA_R1 = {R1}", f"FGA_R2 = {R2}", f"FGA_SPR = {len(spr)}",
           f"FGA_SUN_X = {b['eq']['FGEV_SUN_X']}", f"FGA_SUN_Y = {b['eq']['FGEV_SUN_Y']}",
           f"FGA_BEAM_X0 = {BEAM_X0}", f"FGA_BEAM_BYTES = {len(beam)}", f"FGA_FLASH = {len(FLASH) + 1}",
           f"FGA_HOT_N = {len(li)}", f"FGA_HOT_AT = {li[0]}", "FGA_RAMP_C = 400",
           "FGA_HEAT_PALS = $" + "".join("%X" % p for p in reversed(HEAT))]
    assert li == list(range(li[0], li[0] + len(li))), li
    inc += [".macro FGA_PIECE_LIST each"] + [f"    each {t}, {k}, {q}" for t, k, q in pieces] + [".endmacro"]
    sch = b""
    for g in ("ntsc", "pal"):
        shut, wide, end, rec = schedule(g)
        last = last_of(g)
        R = g.upper()
        inc += [f"FGA_{R}_LAST = {last}       ; the film picture that stays",
                f"FGA_{R}_OPEN = {shut}       ; the bars' first frame", f"FGA_{R}_BEAM = {wide}      ; the beam's",
                f"FGA_{R}_REC = {len(sch)}"]
        for y, x, c in rec:
            sch += bytes([y, x]) + (c & 0xFFFF).to_bytes(2, "little")
    inc += [f"FGA_SCH = {len(sch)}"]
    files = {
        "fgt_arrive_t.bin": U.encode_tiles(np.array(t1.tiles + t2.tiles), 4),
        "fgt_arrive_m.bin": w16(first[ROW0:ROW0 + ROWS].ravel()) + w16(m1[:R1].ravel()) + w16(m2[:R2].ravel()),
        "fgt_arrive_cg.bin": w16(cg), "fgt_arrive_obj.bin": U.encode_tiles(U.cut_tiles(obj), 4),
        "fgt_arrive_spr.bin": bytes(lst), "fgt_arrive_beam.bin": beam, "fgt_arrive_bmap.bin": w16(bmap.ravel()),
        "fgt_arrive_ramp.bin": ramp, "fgt_arrive_sch.bin": sch, "fgt_arrive_flash.bin":
            b"".join(bytes([0xE0 | v]) for v in FLASH + [0]) + b"".join(w16(f) for f in flash)}
    for k, v in files.items():
        (a.out / k).write_bytes(v)
    a.inc.write_text("\n".join(inc) + "\n")
    print(f"arrival_fx: {len(cells)} logo cells, T1 {len(t1.tiles)}, T2 {len(t2.tiles)}; {len(moved)} tiles moved in {pieces}; "
          f"{len(spr)} sprites; beam {nb} big tiles; " + ", ".join(f"{k[11:-4]} {len(v)}" for k, v in files.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
