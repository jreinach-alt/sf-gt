#!/usr/bin/env python3
"""title_night.py - SUPERFORGE GT: the title's evening, as data.

The title's picture never changes its tiles: it goes from sunset through dusk
and night to dawn and back to sunset, once a pass of the title song's loop, by
its COLOURS. Over it a sun sinks and comes back, a moon rises, stars come out,
and a high-speed train passes six times. This tool turns art/fgt/ui/src/
title_sky.png, title_night.json and title_train.png (art/fgt/ui/
compose_night.py) into what engine/features/fgt_title/fgt_evening.asm plays.

TIME is counted in units, UNITS of them a loop: one a frame on NTSC, 6/5 of
one a frame on PAL (the loop is 3,681 NTSC frames and 3,063 PAL ones, measured
from the audio CPU's key-ons: tests/fgt_song_probe.py).

  the script   every colour and sky cell that changes, in order: (where,
               what), three bytes: where < 192 a CGRAM word, else star cell
               where - 192. The colours are the way from one time of day to
               the next in Oklab with its chroma kept (a straight line from
               night's blue to dawn's pink is grey half way), worked out here
               every 8th unit (an eighth of a second): no channel of the
               picture ever moves by more than one step of 31 at a time.
               Its head is the DUE table: how many entries are due by each
               8th unit. Applied to its end it brings every colour and cell
               back to exactly what it began with
  the movers   the sun's and the moon's places, one record a change
  the stars    a sky cell with a star out is another tile: the script writes
               the cell. fgt_title_star.bin: those tiles
  the train    a film. Its sprites stand still (26 16x16 blocks that together
               cover the line); a film frame is at most 87 tiles for them,
               stored as RUNS out of one bank of tiles: a car length of film
               (nine frames) serves every frame the body fills, and only the
               two noses have tiles of their own. Run backwards it is the same
               train going the other way

  python3 tools/fgt/title_night.py --out build/assets/fgt [--report]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "art" / "fgt" / "ui"))
import quantize as Q        # noqa: E402
import ui_convert as U      # noqa: E402

SRC = ROOT / "art" / "fgt" / "ui" / "src"
LOOP_S = 61.248                 # the song's loop, seconds (4224 driver ticks)
UNITS = 3681                    # a loop: NTSC frames
PAL_FRAMES = 3063               # ...and the frames it takes on PAL
DUE = 8                         # units a step of the script
SUNSET, DUSK, NIGHT, DAWN = 0, 1, 2, 3
KEYS = [(0, SUNSET), (5, SUNSET), (12, DUSK), (20, NIGHT), (46, NIGHT), (53, DAWN), (59.5, SUNSET), (LOOP_S, SUNSET)]
TRAIN_NIGHT = [0.0, 0.55, 1.0, 0.12]    # the train's paint, day to night, at each time

# where things live (fgt_evening.asm asserts them against the allocator)
FG_TILES = 640                  # the sky's tiles follow the picture's in its block
SKY_BASE = 128                  # ...as BG2 counts them (its tiles start 512 below)
STAR_BASE = 512                 # the panel block's first tile, as BG2 counts
STAR_AT = (0, 64, 160, 32)      # star tiles there: over the 64 panel tiles, then past the card's
CELL0 = 192                     # the script's first star cell
C_SUN, C_MOON = 128 + 16 + 10, 128 + 16 + 12        # OBJ palette 1 (the glints'), its spare end
C_TRAIN = 128 + 3 * 16          # OBJ palette 3: the intro's until it is over
SUN = [(248, 232, 176), (248, 248, 232)]
MOON_ON, MOON_FADE, MOON_OFF = 18.0, 46.0, 52.0   # it goes the moment it has faded into the sky
MOON_CX = 13                    # the moon's centre in its 32x32 (left of the middle: it ends at x 13)
# the second OBJ name table: a buffer of the train's in each half (128 tiles),
# and in each half's last two rows, past the train's, four 16x16 of a disc
BUF_B = 128
T_MOON, T_SUN = 100, 228
SPARE = 240                     # a sprite's y when it is not there

# the train
PASSES = 6
TRAIN_AT = 3.4                  # the first pass, seconds into the loop
FILM_STEP = 2                   # frames of picture a film frame
BLOCKS = 26
LAMP = 15                       # the lamps' colour in the train's palette: the end that leads
LAMP_LEAD, LAMP_TAIL = 0x6FFF, 0x18FF       # shows white, the end that trails red
LAMP_TURN = 47                  # ...from this film frame on, either way: no lamp is on screen
MAX_RUN = 32
RUN_COST, TILE_COST = 128, 32   # what the allocator charges a VBlank for a transfer and a tile, bytes
SHOW_COST = 640                 # the frame that sends the second half also turns the sprites over
MAX_TILES = 53                  # a VBlank's (fgt_title's vblank_bytes_per_frame)
MAX_RUNS = 20                   # ...and runs: a frame is written in two...
VB_COST = 4096                  # ...neither of them dearer than this...
NEW_TILE = (2.5, 1.5, 1.0, 0.98, 0.9, 0.8, 0.6, 0.4)    # ...and fits by paying in new tiles: their price in runs, lowered until it does
ROUNDS = 1                      # ...a second time over, with every frame's tiles to choose from
FILM_TILES = 1024               # the bank: a 32 KB window
FOLD = 0.007                    # paint this close (Oklab, mean square) is the same tile


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    u = min(max(u, 0.0), 1.0)
    return np.array([a[i] + (b[i] - a[i]) * u for i in range(3)])


def w555(rgb):
    v = (np.asarray(rgb, np.float64) * 31 / 255).round().astype(int)
    return v[..., 0] | (v[..., 1] << 5) | (v[..., 2] << 10)


def mix(t, f):
    for (a, x), (b, y) in zip(KEYS, KEYS[1:]):
        if a <= t <= b:
            u = (t - a) / (b - a)
            return f(x) * (1 - u) + f(y) * u
    raise ValueError(t)


def sun_y(t):
    return 96 + (ease((t - 1) / 11) * 20 if t < 30 else 20 - 20 * ease((t - 51) / 9.5))


def moon_at(t):
    u = (t - 18) / 27
    return 25 - 9 * u, 82 - 40 * ease(min(u, 1) * 0.75) / ease(0.75)


class Evening:
    def __init__(self):
        self.meta = json.loads((SRC / "title_night.json").read_text())
        times = [np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in self.meta["times"][k]], np.uint8)
                 for k in ("sunset", "dusk", "night", "dawn")]
        self.lab = [Q.to_lab(p) for p in times]
        self.words = [U.rgb_to_bgr555(p) for p in times]
        self.sky, _ = U.load_indexed(SRC / "title_sky.png", 256, 224)
        self.day = np.array(self.meta["train"]["lab_day"])
        self.night = np.array(self.meta["train"]["lab_night"])

    def bg(self, t):
        """CGRAM 0..127 at t, as RGB. A colour that no time of day changes is
        its own word throughout (the logo, the text, the stars)."""
        v = mix(t, lambda k: self.lab[k])
        want = mix(t, lambda k: np.hypot(self.lab[k][:, 1], self.lab[k][:, 2]))
        have = np.hypot(v[:, 1], v[:, 2])
        g = np.where(have > 0.004, np.clip(want / np.maximum(have, 1e-4), 1, 3), 1.0)
        v[:, 1:] *= g[:, None]
        w = w555(Q.from_lab(v))
        for (a, x), (b, y) in zip(KEYS, KEYS[1:]):
            if a <= t <= b:
                same = self.words[x] == self.words[y]
                w = np.where(same, self.words[x], w)
        return w

    def moon(self, t, bg):
        if not MOON_ON <= t <= MOON_OFF:            # (not there: as it will rise)
            t, bg = MOON_ON, self.bg(MOON_ON)
        u = (t - 18) / 10
        out = []
        x, y = moon_at(t)
        yy, xx = np.mgrid[0:224, 0:256]             # the sky it covers, on the whole: one pixel's
        behind = self.sky[(xx - x) ** 2 + (yy - y) ** 2 <= 121]         # colour left a blank disc there
        under = U.bgr555_to_rgb(np.array([bg[i] for i in behind.ravel()], "<u2")).mean(axis=0)
        for a, b in (((248, 152, 72), (248, 240, 208)), ((200, 104, 64), (200, 200, 184))):
            out.append(int(w555(lerp(lerp(a, b, u), under, (t - MOON_FADE) / (MOON_OFF - MOON_FADE)))))
        return out

    def train(self, t):
        n = float(mix(t, lambda k: np.array([TRAIN_NIGHT[k]]))[0])
        return [int(v) for v in w555(Q.from_lab(self.day * (1 - n) + self.night * n))]


def moon_first():
    """the moon's two colours as the evening starts (it is not up yet)."""
    ev = Evening()
    return ev.moon(0, ev.bg(0))


def seconds(u):
    return u * LOOP_S / UNITS


def passes():
    return [round((TRAIN_AT + k * LOOP_S / PASSES) * UNITS / LOOP_S) for k in range(PASSES)]


# --- the stars -------------------------------------------------------------------
CROSS = [(0, 1), (1, 0), (0, -1), (-1, 0)]


def star_cells(ev):
    """(tiles, cells, events): the sky cells a star touches, each content they ever
    have as a tile, and when: [(unit, cell, tile or -1)]."""
    look = []                   # per star: (on, off, phase, twinkles, pixels lit, pixels dim)
    for x, y, kind, on, off, ph in ev.meta["stars"]:
        lit = {(y, x): 12 + kind}
        dim = {(y, x): 14}
        if kind == 0 and ph % 3 == 0:
            for dy, dx in CROSS:
                lit[(y + dy, x + dx)] = 15
        look.append((on, off, ph, kind < 2, lit, dim))
    cells = sorted({(y // 8) * 32 + x // 8 for s in look for (y, x) in s[4] if 0 <= x < 256})
    state = {c: None for c in cells}
    tiles, index, events = [], {}, []
    for u in range(0, UNITS, DUE):
        t = seconds(u)
        px = {c: {} for c in cells}
        for on, off, ph, tw, lit, dim in look:
            if on <= t <= off:
                for (y, x), v in (dim if tw and (int(t * 8) + ph) % 32 < 2 else lit).items():
                    if 0 <= x < 256:
                        px[(y // 8) * 32 + x // 8][(y & 7, x & 7)] = v
        for c in cells:
            key = tuple(sorted(px[c].items()))
            if key == state[c] or (not key and state[c] is None):
                continue
            state[c] = key or None
            if not key:
                events.append((u, c, -1))
                continue
            if (c, key) not in index:
                cy, cx = divmod(c, 32)
                cell = ev.sky[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8]
                body = np.where(cell == 0, 0, cell & 15)
                for (y, x), v in key:
                    if cell[y, x]:
                        body[y, x] = v
                index[(c, key)] = len(tiles)
                tiles.append(body.astype(np.uint8))
            events.append((u, c, index[(c, key)]))
    assert all(v is None for v in state.values()), "a star is still out when the loop ends"
    return np.array(tiles), cells, events


# --- the train ---------------------------------------------------------------------
def train_blocks(film, y0):
    """26 blocks: 16 columns of 16 px, one or two 16-px blocks high, from the
    highest line the train ever reaches in the column."""
    ever = (film > 0).any(0)
    out = []
    for c in range(16):
        ys = np.nonzero(ever[:, c * 16:c * 16 + 16].any(1))[0]
        for k in range(-(-(ys.max() - ys.min() + 1) // 16)):
            out.append((c * 16, y0 + int(ys.min()) + 16 * k))
    assert len(out) == BLOCKS, len(out)
    return out


def places(blocks):
    """each block quarter's tile offset in a buffer: blocks 0..23 as three
    rows of eight 16x16, 24 and 25 under them."""
    return {(b, q): (b // 8) * 32 + (b % 8) * 2 + (q & 1) + (q >> 1) * 16 for b in range(len(blocks)) for q in range(4)}


def block_tile(b):
    return (b // 8) * 32 + (b % 8) * 2


def train_film(ev):
    """(blocks, dest, want): the blocks' places on screen; the tile offsets
    any frame ever fills; per frame, the 8x8 tile for each of them."""
    m = ev.meta["train"]
    a, _ = U.load_indexed(SRC / "title_train.png", 256, m["h"] * m["frames"])
    film = a.reshape(m["frames"], m["h"], 256)
    blocks = train_blocks(film, m["y"])
    pad = np.zeros((m["frames"], 224 + 32, 256), np.uint8)
    pad[:, m["y"]:m["y"] + m["h"]] = film
    dest, want = [], []
    for (b, q), at in sorted(places(blocks).items(), key=lambda kv: kv[1]):
        x, y = blocks[b][0] + 8 * (q & 1), blocks[b][1] + 8 * (q >> 1)
        t = pad[:, y:y + 8, x:x + 8]
        if t.any():
            dest.append(at)
            want.append(t)
    return blocks, dest, np.array(want).swapaxes(0, 1)


def train_runs(ev, dest, want):
    """(bank, runs): the tile bank and, per frame, its runs (dest, tile, count).

    Frame by frame from the middle of the pass (the body fills the line there)
    outward, the cheapest way to write the frame: runs of tiles the bank
    holds that are close enough to what is wanted (the outline exact, the
    paint within FOLD: the renders' noise), or runs of new ones. Then ROUNDS
    times over again, a frame at a time: what only that frame used is given
    back and the frame written anew out of all the others' tiles."""
    lut = np.concatenate([np.full((1, 6), 5.0), np.concatenate([ev.day, ev.night], 1), np.full((1, 6), 2.0)])
    N, F = len(dest), len(want)
    vec = np.round(lut[want].reshape(F, N, -1) * 1024).astype(np.int64)   # (integers: no BLAS, one answer)
    end = [0] * N
    for i in range(N - 1, -1, -1):
        end[i] = i + 1 if i == N - 1 or dest[i + 1] != dest[i] + 1 else end[i + 1]
    bank = np.zeros((MAX_RUN, 8, 8), np.uint8)
    bvec = np.round(np.tile(lut[0], 64) * 1024).astype(np.int64)[None].repeat(MAX_RUN, 0)
    users = np.zeros(MAX_RUN, int) + 1                      # (the blanks are the clearing's)
    runs = {}
    order = sorted(range(F), key=lambda f: (abs(f - F // 2), f))
    for f in order * (1 + ROUNDS):
        for _d, s, n in runs.get(f, ()):
            users[s:s + n] -= 1
        v = vec[f]
        ok = ((v ** 2).sum(1)[:, None] + (bvec ** 2).sum(1)[None] - 2 * v @ bvec.T) < FOLD * 64 * 1024 * 1024
        ok &= users > 0
        reach = np.zeros((N + 1, len(bank) + 1), int)
        for p in range(N - 1, -1, -1):
            reach[p, :-1] = np.where(ok[p], 1 + (reach[p + 1, 1:] if p + 1 < end[p] else 0), 0)
        for price in NEW_TILE:
            cost, how = [0.0] * (N + 1), [None] * N
            for p in range(N - 1, -1, -1):
                cost[p] = 1e9
                for n in range(1, min(int(reach[p].max()), MAX_RUN) + 1):
                    if 1 + cost[p + n] < cost[p] - 1e-9:
                        cost[p], how[p] = 1 + cost[p + n], (int(reach[p].argmax()), n)
                for n in range(1, min(end[p] - p, MAX_RUN) + 1):
                    if 1 + price * n + cost[p + n] < cost[p] - 1e-9:
                        cost[p], how[p] = 1 + price * n + cost[p + n], (-1, n)
            p, plan = 0, []
            while p < N:
                plan.append((p,) + how[p])
                p += how[p][1]
            if fits(halves([(dest[p], 0, n) for p, _s, n in plan])):
                break
        else:
            raise SystemExit(f"title_night: film frame {f} needs {len(plan)} runs")
        out = []
        for p, s, n in plan:
            if s < 0:
                s = len(bank)
                bank = np.concatenate([bank, want[f, p:p + n]])
                bvec = np.concatenate([bvec, v[p:p + n]])
                users = np.concatenate([users, np.zeros(n, int)])
            users[s:s + n] += 1
            out.append((dest[p], s, n))
        runs[f] = out
    at = np.cumsum(users > 0) - 1                           # close the gaps: no run spans one
    bank = bank[users > 0]
    if len(bank) > FILM_TILES:
        raise SystemExit(f"title_night: the train's bank is {len(bank)} tiles, {len(bank) - FILM_TILES} too many")
    return bank, [[(d, int(at[s]), n) for d, s, n in runs[f]] for f in range(F)]


def halves(runs):
    """a frame's runs in two VBlanks, as even as they come: some runs in a row,
    and the rest."""
    cuts = [(runs[i:j], runs[:i] + runs[j:]) for i in range(len(runs)) for j in range(i, len(runs) + 1)
            if i == 0 or abs(2 * (j - i) - len(runs)) <= 12]
    return min(cuts, key=lambda c: (not fits(c), dearer(c)))


def dearer(hs):
    a, b = (RUN_COST * len(h) + TILE_COST * sum(n for *_x, n in h) for h in hs)
    return max(a, b + SHOW_COST)


def fits(hs):
    return dearer(hs) <= VB_COST and all(len(h) <= MAX_RUNS and sum(n for *_x, n in h) <= MAX_TILES for h in hs)


def blanks(at):
    """runs of the bank's first tiles, which are blank, for these places."""
    out = []
    for d in at:
        if out and out[-1][0] + out[-1][2] == d:
            out[-1] = (out[-1][0], 0, out[-1][2] + 1)
        else:
            out.append((d, 0, 1))
    return out


def frame_tiles(bank, runs):
    """a frame as its buffer holds it: {tile offset: 8x8}."""
    return {d + i: bank[s + i] for d, s, n in runs for i in range(n)}


# --- sun and moon --------------------------------------------------------------------
def discs():
    yy, xx = np.mgrid[0:32, 0:32]

    def d(cx, cy, r):
        return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    moon, sun = np.zeros((32, 32), np.uint8), np.zeros((32, 32), np.uint8)
    moon[d(MOON_CX, 16, 11)] = 12
    for a, b, r in ((-4, -3, 3), (3, 2, 4), (-2, 5, 2), (4, -5, 2)):
        moon[d(MOON_CX, 16, 11) & d(MOON_CX + a, 16 + b, r)] = 13
    sun[d(16, 16, 9.5)] = 10
    sun[d(16, 16, 7.5)] = 11
    return moon, sun


def movers():
    """[(unit, which, x, y)]: the sprite block's top left, y SPARE = not there.
    0 the sun, 1 the moon."""
    out, last = [], {}
    for u in range(UNITS):
        t = seconds(u)
        y = round(sun_y(t))
        now = {0: (233 - 16, y - 16 if y < 115 else SPARE), 1: (0, SPARE)}
        if MOON_ON <= t <= MOON_OFF:
            mx, my = moon_at(t)
            now[1] = (round(mx) - MOON_CX, round(my) - 16)
        for k, v in now.items():
            if last.get(k) != v:
                out.append((u, k) + v)
                last[k] = v
    assert last == {0: out[0][2:], 1: out[1][2:]}, "the movers do not come home"
    return out


# --- the script ------------------------------------------------------------------------
def script(ev, cells, star_events, sky_map):
    """([(step, where, what)], the words the evening starts with)."""
    def look(u):
        t = seconds(u)
        bg = ev.bg(t)
        out = {i: int(w) for i, w in enumerate(bg)}
        out.update({C_MOON + i: w for i, w in enumerate(ev.moon(t, bg))})
        out.update({C_TRAIN + 1 + i: w for i, w in enumerate(ev.train(t))})
        return out
    steps = range(-(-UNITS // DUE))
    start = state = look(0)
    out = []
    for b in steps:
        now = look(b * DUE)
        out += [(b, i, w) for i, w in now.items() if w != state[i]]
        state = now
    out += [(steps[-1], i, w) for i, w in start.items() if state[i] != w]       # home, exactly
    for u, c, n in star_events:
        word = int(sky_map[c]) if n < 0 else (int(sky_map[c]) & 0x1C00) | star_tile(n)
        out.append((u // DUE, CELL0 + cells.index(c), word))
    out.sort(key=lambda e: e[0])
    return out, start


def star_tile(n):
    a0, n0, a1, n1 = STAR_AT
    assert n < n0 + n1, f"{n} star tiles"
    return STAR_BASE + (a0 + n if n < n0 else a1 + n - n0)


def convert_sky(ev):
    """the sky layer's tiles and map: ui_convert's packing, from tile
    FG_TILES of the picture's block (the map's numbers are BG2's own)."""
    a = ev.sky
    col, pal = U.cut_tiles(a & 15), U.cut_tiles(a >> 4)
    tiles, index, words = [], {}, []
    for c, p in zip(col, pal):
        used = np.unique(p[c != 0])
        assert len(used) <= 1, "a sky tile in two palettes"
        assert not ((c >= 12).any()), "a sky tile uses the stars' colours"
        key = None
        for flip, v in ((0, c), (0x4000, c[:, ::-1]), (0x8000, c[::-1]), (0xC000, c[::-1, ::-1])):
            if v.tobytes() in index:
                key = index[v.tobytes()] | flip
                break
        if key is None:
            key = index[c.tobytes()] = len(tiles)
            tiles.append(c)
        words.append(key | ((int(used[0]) if len(used) else 5) << 10))
    return np.array(tiles, np.uint8), np.array(words, "<u2")


def w16(v):
    return np.asarray(list(v), "<u2").tobytes()


def build(adir: Path):
    """adir: where ui_convert's title is, and where main() writes."""
    ev = Evening()
    sky_tiles, sky_map = convert_sky(ev)
    assert len(sky_tiles) <= 896 - FG_TILES, f"{len(sky_tiles)} sky tiles"
    sky_map = (sky_map & 0xFC00) | ((sky_map & 0x3FF) + SKY_BASE)
    stars, cells, star_ev = star_cells(ev)
    assert len(cells) <= 256 - CELL0
    events, start = script(ev, cells, star_ev, sky_map)
    steps = -(-UNITS // DUE)
    due = np.searchsorted([e[0] for e in events], np.arange(steps), side="right")
    blocks, dest, want = train_film(ev)
    bank, runs = train_runs(ev, dest, want)
    mv = movers()

    files, eq = {}, {}
    # the picture's tile block: the foreground as ui_convert packed it, the sky
    fg = (adir / "fgt_ui_title_chr.bin").read_bytes()
    assert len(fg) <= FG_TILES * 32, len(fg)
    files["fgt_title_chr.bin"] = fg.ljust(FG_TILES * 32, b"\0") + U.encode_tiles(sky_tiles, 4)
    files["fgt_title_sky_map.bin"] = sky_map.tobytes()
    files["fgt_title_film.bin"] = U.encode_tiles(bank, 4)
    # one blob for the rest, each part at an offset the ROM names
    blob = bytearray()

    def part(name, data):
        eq[name] = len(blob)
        blob.extend(data)
    moon, sun = discs()
    obj = np.zeros((32, 64), np.uint8)              # two strips, 64 x 16: moon, sun
    for k in range(4):
        y, x = (k >> 1) * 16, (k & 1) * 16
        obj[0:16, k * 16:k * 16 + 16] = moon[y:y + 16, x:x + 16]
        obj[16:32, k * 16:k * 16 + 16] = sun[y:y + 16, x:x + 16]
    part("FGEV_O_DISC", U.encode_tiles(U.cut_tiles(obj), 4))
    part("FGEV_O_STAR", U.encode_tiles(stars, 4))
    part("FGEV_O_PAL", w16([start[C_TRAIN + 1 + i] for i in range(14)] + [LAMP_LEAD]))
    part("FGEV_O_CELL", w16(cells))
    part("FGEV_O_BLOCK", b"".join(w16([x | (y << 8), block_tile(b)]) for b, (x, y) in enumerate(blocks)))
    part("FGEV_O_PASS", w16(passes()))
    part("FGEV_O_MOVE", b"".join(w16([u, x | y << 8]) + bytes([k]) for u, k, x, y in mv) + w16([0xFFFF]))
    # the runs: each half frame's offset (and the end), then words: a run,
    # tile * 32 | count - 1, going on where the last one ended; or, bit 15
    # set, the place the next one goes, tile offset * 16. The script: each
    # step's end, then three bytes an entry: where, what. Offsets are the blob's.
    offs, body = [], bytearray()

    def half(h):
        offs.append(len(body))
        at = None
        for d, t, n in h:
            if d != at:
                body.extend(w16([0x8000 | d * 16]))
            body.extend(w16([t * 32 | (n - 1)]))
            at = d + n
    for r in runs:
        for h in halves(r):
            half(h)
    half(blanks([d for d in sorted(places(blocks).values()) if d not in dest]))
    offs.append(len(body))
    at = len(blob) + len(offs) * 2
    part("FGEV_O_FILM", w16(o + at for o in offs) + bytes(body))
    at = len(blob) + steps * 2
    part("FGEV_O_DUE", w16(int(d) * 3 + at for d in due))
    part("FGEV_O_SCRIPT", b"".join(bytes([w]) + w16([v]) for _b, w, v in events))
    eq["FGEV_O_END"] = len(blob)
    files["fgt_evening.bin"] = bytes(blob)
    hv = [h for r in runs for h in halves(r)]
    eq.update(FGEV_UNITS=UNITS, FGEV_PAL_FRAMES=PAL_FRAMES, FGEV_DUE=DUE, FGEV_FG_TILES=FG_TILES,
              FGEV_SKY_BASE=SKY_BASE, FGEV_STAR_BASE=STAR_BASE, FGEV_STAR_N0=STAR_AT[1], FGEV_STAR_AT1=STAR_AT[2],
              FGEV_STARS=len(stars), FGEV_CELL0=CELL0, FGEV_C_SUN=C_SUN, FGEV_C_MOON=C_MOON, FGEV_C_TRAIN=C_TRAIN,
              FGEV_BUF_B=BUF_B, FGEV_T_MOON=T_MOON, FGEV_T_SUN=T_SUN, FGEV_BLOCKS=BLOCKS, FGEV_FRAMES=len(runs),
              FGEV_VB_RUNS=max(len(h) for h in hv), FGEV_VB_TILES=max(sum(n for *_x, n in h) for h in hv),
              FGEV_LAMP_LEAD=LAMP_LEAD, FGEV_LAMP_TAIL=LAMP_TAIL, FGEV_LAMP_TURN=LAMP_TURN,
              FGEV_PASSES=PASSES, FGEV_STEPS=steps, FGEV_SUN0=int(w555(SUN[0])), FGEV_SUN1=int(w555(SUN[1])),
              FGEV_SUN_X=mv[0][2], FGEV_SUN_Y=mv[0][3])
    return dict(files=files, eq=eq, ev=ev, sky_map=sky_map, sky_tiles=sky_tiles, stars=stars, cells=cells, events=events,
                due=due, start=start, blocks=blocks, dest=dest, want=want, bank=bank, runs=runs, movers=mv)


# --- the evening as a picture (the tests' and the previews' reference) --------------------
def state(b, step):
    """what the script has made of CGRAM and the sky's cells when every entry
    due by `step` is written: ({cgram index: word}, map words)."""
    cg = dict(b["start"])
    cells = b["sky_map"].copy()
    for _s, where, what in b["events"][:int(b["due"][step])]:
        if where < CELL0:
            cg[where] = what
        else:
            cells[b["cells"][where - CELL0]] = what
    return cg, cells


def mover_at(b, u, which):
    """(x, y) of the sun (0) or the moon (1) at unit u."""
    return [(x, y) for uu, k, x, y in b["movers"] if k == which and uu <= u][-1]


def screen(b, u, film=None, step=None):
    """the settled title at unit u as 5-bit RGB (224, 256, 3): the sky, the
    sun and the moon, the foreground, and film frame `film` of the train over
    it, its lamp the pass's that is due. Not the prompt, nor fgt_title's
    effects. From the art and this tool's own data, not from the ROM."""
    cg, cells = state(b, u // DUE if step is None else step)

    def rgb(i):
        w = cg.get(i, 0)
        return (w & 31, (w >> 5) & 31, w >> 10)
    lut = np.array([rgb(i) for i in range(192)])
    lut[C_SUN], lut[C_SUN + 1] = [np.array([w & 31, (w >> 5) & 31, w >> 10]) for w in (int(w555(c)) for c in SUN)]
    sky = lut[np.where(b["ev"].sky % 16 == 0, 0, b["ev"].sky)]
    for c in b["cells"]:
        w = int(cells[c])
        if (w & 0x3FF) >= STAR_BASE:
            n = (w & 0x3FF) - STAR_BASE
            n = n if n < STAR_AT[1] else n - STAR_AT[2] + STAR_AT[1]
            y, x = (c // 32) * 8, (c % 32) * 8
            t = b["stars"][n]
            sky[y:y + 8, x:x + 8] = lut[np.where(t == 0, 0, ((w >> 10) & 7) * 16 + t)]
    moon, sun = discs()
    for k, art in ((0, sun), (1, moon)):
        x0, y0 = mover_at(b, u, k)
        if y0 < 224:
            h, w = min(32, 224 - y0), min(32, 256 - x0)
            on = art[:h, :w] > 0
            sky[y0:y0 + h, x0:x0 + w][on] = lut[144 + art[:h, :w][on].astype(int)]
    fg, _ = U.load_indexed(SRC / "title.png", 256, 224)
    pic = np.where((fg % 16 == 0)[..., None], sky, lut[fg])
    if film is not None:
        over = train_picture(b, film)
        back = (sum(u >= p for p in passes()) - 1) % 2 == 1
        w = LAMP_LEAD if (film > LAMP_TURN if back else film < LAMP_TURN) else LAMP_TAIL
        lut[C_TRAIN + LAMP] = (w & 31, (w >> 5) & 31, w >> 10)
        pic = np.where((over > 0)[..., None], lut[C_TRAIN + over.astype(int)], pic)
    return pic


def train_picture(b, film):
    """film frame `film` as its sprites show it: (224, 256) of 0..15."""
    out = np.zeros((224 + 32, 256), np.uint8)
    got = frame_tiles(b["bank"], b["runs"][film])
    for (blk, q), at in places(b["blocks"]).items():
        if at in got:
            x, y = b["blocks"][blk][0] + 8 * (q & 1), b["blocks"][blk][1] + 8 * (q >> 1)
            out[y:y + 8, x:x + 8] = got[at]
    return out[:224]


def report(b):
    for k, v in b["files"].items():
        print(f"  {k:26s} {len(v):6d}")
    r = b["runs"]
    hv = [h for x in r for h in halves(x)]
    cost = [RUN_COST * len(h) + TILE_COST * sum(n for *_x, n in h) for h in hv]
    print(f"  sky {len(b['sky_tiles'])} tiles, stars {len(b['stars'])} in {len(b['cells'])} cells, "
          f"{len(b['events'])} entries, at most {int(np.diff(b['due'], prepend=0).max())} a step, {len(b['movers'])} moves")
    print(f"  train {len(r)} frames, {len(b['bank'])} tiles, {sum(map(len, r))} runs; a VBlank: at most "
          f"{max(map(len, hv))} runs, {max(sum(n for *_x, n in h) for h in hv)} tiles, {max(cost)} B charged")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    b = build(a.out or ROOT / "build" / "assets" / "fgt")
    if a.out:
        for k, v in b["files"].items():
            (a.out / k).write_bytes(v)
        L = ["; SUPERFORGE GT: the title's evening (tools/fgt/title_night.py)", "; GENERATED: do not edit.", ""]
        L += [f"{k} = {v}" for k, v in b["eq"].items()]
        (a.out / "fgt_title_night.inc").write_text("\n".join(L) + "\n")
    if a.report or not a.out:
        report(b)


if __name__ == "__main__":
    main()
