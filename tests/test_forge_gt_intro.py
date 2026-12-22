"""forge_gt (SUPERFORGE GT) — the power-on intro.

runtime: ~4 min (a dozen powered-on sessions of 5-10 emulated seconds each,
and two region probes in their own processes).

The owner's storyboard: black; the SuperForge logo rolls in from off screen
like a tyre and comes to rest; a background layer with the logo's diagonal
lines fades in behind it — the lines scrolling down and to the left along
their own angle (round 2); that fades out and, over black, the logo shrinks
onto the wheel in the centre of the title's key art; only when it is there
does the title start to appear, and on that frame the logo starts to become
the wheel (white, then dissolving into it as the picture fades in); then the
title's effects and PRESS START. START skips; the code works on the settled
title; only at power-on. tools/fgt/intro_fx.py is the timeline.

What each test READS (CLAUDE.md "a test name is a contract"):

  * the roll: OAM as the PPU draws it, every frame — the ring's centre from
    its four quadrant sprites and the angle of each disc about it; the claim
    is a physical one (angle = distance / radius, the discs a square at the
    ring's radius), not a replay of the tool's table; and the emblem's tiles
    in OBJ VRAM and its palettes in CGRAM against the tool's files;
  * the card: CGRAM every frame (the card's palette at exact levels, every
    other BG colour black), its tiles and two maps in VRAM against the files;
    the lines' scroll from the SCREENSHOT every frame — the line pixels
    against the ideal dashed pattern at one step, the step +1 a frame (one
    left, one down), no seam; at the hold every pixel outside the emblem is
    the words (where VRAM puts them) over the lines;
  * the move: CGRAM 0..127 zero and the screenshot black outside the emblem
    on every frame until the emblem's centre (OAM) and ring size (its tiles
    in VRAM) are the rim's, measured HERE from the converted title picture;
  * the arrival: on that frame CGRAM 0..127 is the picture's palette at a
    level above 0 and OAM shows all eight sprites white; then the level
    climbs to 16 while the ring's opaque pixels in VRAM fall step by step;
  * the settled title: OAM (parked), screenshot pixels against the
    converted picture, and settled frames of the whole intro against
    settled frames of a skipped one at the same effect frame;
  * the frame cost: US_LOAD_V every frame, and the frame counters (a missed
    frame shows as a counter that did not move by one).

State cycles: the whole intro; START at every stage of it; the code after a
skip, after the whole intro, and its presses made during the intro.
"""
import json
import math
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session  # noqa: E402
import play  # noqa: E402

sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import intro_fx as I  # noqa: E402  (the timeline's constants; the SVG's geometry)
import title_fx as TF  # noqa: E402
import title_night as TN  # noqa: E402  (nt8: the title's evening)
import ui_convert as U  # noqa: E402
import numpy as np  # noqa: E402  (after the emulator core: see fgt_drive)

CODE = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]
CLEAN_T = 125           # an effect frame with no sweep, no glint, the prompt off


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def five(img):
    return np.array(img).astype(int) >> 3


def scaled(words, level):
    """BGR555 words at a level 0..16, each channel rounded as the ROM does."""
    out = []
    for w in words:
        c = [(w >> s) & 31 for s in (0, 5, 10)]
        c = [(v * level + 8) // 16 for v in c]
        out.append(c[0] | (c[1] << 5) | (c[2] << 10))
    return tuple(out)


def level_of(got, words):
    """the level 0..16 at which `words` scaled are `got`, or None."""
    for lv in range(17):
        if scaled(words, lv) == tuple(got):
            return lv
    return None


def title_pal():
    return struct.unpack("<128H", (D.ASSETS / "fgt_ui_title_pal.bin").read_bytes())


def card_pal():
    return struct.unpack("<16H", (D.ASSETS / "fgt_intro_card_pal.bin").read_bytes())


def picture():
    """The settled title's foreground (BG1), for measuring the wheel."""
    return TF.picture_from(D.ASSETS)


_EVENING = []


def evening(u):
    """(nt8) the settled title as it is at unit u of its evening, both layers
    and the sun: tools/fgt/title_night.py's reference picture."""
    if not _EVENING:
        _EVENING.append(TN.build(D.ASSETS))
    return TN.screen(_EVENING[0], u)


def unit(s):
    """(nt8) the evening's unit: 0 until the song reaches its loop."""
    return s.u16("ES_FGT_TIE", "title", 2)


def effects(s):
    """(nt8) the prompt's glow and the glints, as the PPU holds them (the
    sweep waits for the evening's train: test_forge_gt_title_night.py)."""
    return s.oam()[:10]


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def emblem(s):
    """the emblem as OAM holds it: (centre, [disc offsets], quadrants, discs)
    or None when it is parked."""
    base = s.at("ES_O_FGT_TI_IOAM", "title")
    o = s.oam()[base:base + 8]
    if all(e["y"] >= 224 for e in o):
        return None
    q = o[4:8]
    cx, cy = q[0]["x"] + 32, q[0]["y"] + 32
    offs = [(e["x"] + 8 - cx, e["y"] + 8 - cy) for e in o[0:4]]
    return dict(c=(cx, cy), offs=offs, quads=q, discs=o[0:4])


def obj_tiles(s, tile, rows, cols):
    """an OBJ sprite's pixels from VRAM: tile = its first tile number, a
    16-wide grid."""
    base = s.at("ES_V_FGT_TI_CHR", "title")
    data = b"".join(s.vram(base + (tile + r * 16) * 16, cols * 32) for r in range(rows))
    return U.join_tiles(U.decode_tiles(data, 4), cols)


def wait_title(s):
    while not (s.g.scene() == D.SCENE_TITLE and s.g.intro_frame() < 8):
        s.m.advance(1)


def wait_t(s, t):
    """advance to the settled title's effect frame t."""
    for _ in range(4000):
        if s.g.intro_frame() == s.g.intro_frames() and s.u16("ES_FGT_TI", "title") == t:
            return
        s.m.advance(1)
    raise AssertionError(f"effect frame {t} never came")


@pytest.fixture(scope="module")
def intro(tmp_path_factory):
    """The whole intro from power-on, every frame: the intro's frame, the
    emblem in OAM, the BG palettes, the emblem's tiles — and, from just
    before the card to the end, the screenshot of each frame (a capture
    shows the state read just before it, and spends the frame); a
    screenshot at rest and on the settled title."""
    tmp = tmp_path_factory.mktemp("intro")
    rec = []
    shots = {}
    with Session() as s:
        n = s.g.intro_frames()
        wait_title(s)
        shots["obj_pal"] = s.cgram(176, 80)
        nchr = len((D.ASSETS / "fgt_intro_card_chr.bin").read_bytes())
        shots["card_chr"] = s.vram(s.at("ES_V_FGT_PAN_CHR", "title") + I.PANEL_TILES * 16, nchr)
        shots["words_map"] = s.vram(s.at("ES_V_FGT_CARD_MAP", "title"), I.WORDS_MAP_BYTES)
        shots["lines_map"] = s.vram(s.at("ES_V_FGT_LINES_MAP", "title"), I.LINES_MAP_BYTES)
        while True:
            f = s.g.intro_frame()
            e = emblem(s)
            r = dict(f=f, e=e, cg=s.cgram(0, 128),
                     ring=obj_tiles(s, 256, 4, 4) if e else None,
                     disc=obj_tiles(s, 260, 2, 2) if e else None, img=None)
            if f == I.CARD0 - 3:
                shots["rest"] = (five(s.screenshot(tmp / "rest.png")), e)
            elif I.CARD0 - 2 <= f < n:
                r["img"] = five(s.screenshot(tmp / "f.png")).astype(np.uint8)
            else:
                s.m.advance(1)
            rec.append(r)
            if f >= n:
                break
        after = []
        for _ in range(100):                            # (CLEAN_T is still to come)
            s.m.advance(1)
            after.append(emblem(s))
        wait_t(s, CLEAN_T)
        shots["settled_u"] = unit(s)
        shots["settled"] = five(s.screenshot(tmp / "settled.png"))
        shots["scene_after"] = s.g.scene()
        shots["settled_ts"] = {}
        for t in (200, 260, 330, 400):
            wait_t(s, t)
            shots["settled_ts"][t] = effects(s)
    return dict(rec=rec, shots=shots, after=after)


# =============================================================================
# the roll
# =============================================================================
def test_the_emblem_rolls_in_from_off_screen_turning_by_the_distance_it_travels(intro):
    """Every frame of the roll, from OAM: the centre moves right along one
    line from wholly off screen to the emblem's slot and stops; the four
    discs stay a square at the SVG's radius about it; and the angle they have
    turned is the distance rolled over the ring's radius — clockwise, as a
    tyre rolling right turns — on every frame, adding up to the two whole
    turns the roll is made of. A slide, or a spin out of step, fails here."""
    rows = [r for r in intro["rec"] if I.ROLL0 < r["f"] <= I.ROLL0 + I.F_ROLL + 2 and r["e"]]
    assert len(rows) >= I.F_ROLL - 2, f"the emblem was shown on {len(rows)} frames of the roll"
    base0 = [math.atan2(oy, ox) for (ox, oy), _r, _c in I.E["dots"]]
    rad = math.hypot(*I.E["dots"][0][0])
    xs, ths = [], []
    for r in rows:
        e = r["e"]
        cx, cy = e["c"]
        q = e["quads"]
        assert [(o["x"], o["y"]) for o in q] == [(cx - 32, cy - 32), (cx, cy - 32), (cx - 32, cy), (cx, cy)]
        assert [(o["hflip"], o["vflip"], o["large"]) for o in q] == \
            [(False, False, True), (True, False, True), (False, True, True), (True, True, True)]
        assert cy == I.REST_Y
        angs = []
        for k, (ox, oy) in enumerate(e["offs"]):
            assert abs(math.hypot(ox, oy) - rad) <= 1.0, f"disc {k} at {(ox, oy)}: off the emblem's radius"
            angs.append(wrap(math.atan2(oy, ox) - base0[k]))
        th = angs[0]
        assert all(abs(wrap(a - th)) <= 0.12 for a in angs), f"the discs are not a square: {angs}"
        xs.append(cx)
        ths.append(th)
    assert xs[0] + 32 <= 0, f"the roll starts on screen (centre x {xs[0]})"
    assert all(b >= a for a, b in zip(xs, xs[1:])) and xs[-1] == I.REST_X, f"the centre: {xs}"
    assert xs.index(I.REST_X) >= len(xs) - 4, "the emblem stopped early"
    turned = 0.0
    for i, (x, th) in enumerate(zip(xs, ths)):
        want = (x - I.REST_X) / I.R0
        assert abs(wrap(th - want)) <= 0.15, \
            f"frame {i}: turned {th:.2f} rad at x {x}; rolling without slipping says {want:.2f}"
        if i:
            step = wrap(th - ths[i - 1])
            assert step >= -0.05, f"frame {i}: the emblem turned back ({step:.2f} rad)"
            turned += step
    assert abs(turned - (xs[-1] - xs[0]) / I.R0) <= 0.2 and turned >= 3.5 * math.pi, \
        f"turned {turned:.2f} rad over {xs[-1] - xs[0]} px (radius {I.R0:.1f})"


def test_the_emblem_is_the_svgs_ring_and_discs_in_vram_cgram_and_on_screen(intro):
    """The emblem's uploads at their destinations — OBJ palettes 3..7 in
    CGRAM, the roll's ring quadrant and disc in OBJ VRAM — against the tool's
    files; and at rest the screenshot shows each disc in its SVG colour at
    the place OAM puts it, the ring's colour on its circle."""
    pal = struct.unpack("<80H", (D.ASSETS / "fgt_intro_pal.bin").read_bytes())
    assert intro["shots"]["obj_pal"] == pal
    obj = (D.ASSETS / "fgt_intro_obj.bin").read_bytes()
    roll = [r for r in intro["rec"] if I.ROLL0 + 2 < r["f"] <= I.ROLL0 + I.F_ROLL and r["e"]]
    want_ring = U.join_tiles(U.decode_tiles(obj[:512], 4), 4)
    files, _inc, _fr, rings, _dots = I.build()
    dsrc = files["fgt_intro_obj.bin"][len(rings) * 512:len(rings) * 512 + 128]
    want_disc = U.join_tiles(U.decode_tiles(dsrc, 4), 2)
    assert files["fgt_intro_obj.bin"] == obj[:len(files["fgt_intro_obj.bin"])]
    for r in roll:
        assert np.array_equal(r["ring"], want_ring), f"frame {r['f']}: the ring's tiles in VRAM"
        assert np.array_equal(r["disc"], want_disc), f"frame {r['f']}: the disc's tiles in VRAM"
    img, e = intro["shots"]["rest"]
    cx, cy = e["c"]
    p5 = [(w & 31, (w >> 5) & 31, (w >> 10) & 31) for w in pal]
    for k, (ox, oy) in enumerate(e["offs"]):
        c = p5[k * 16 + 4]
        want = tuple((int(v) * 31 + 127) // 255 for v in I.E["dots"][k][2])   # (5-bit, rounded)
        assert c == want, f"disc {k}'s palette colour {c} is not the SVG's {want}"
        for dx, dy in ((0, 0), (-1, -1), (-1, 0), (0, -1)):
            assert tuple(img[cy + oy + dy, cx + ox + dx]) == c, f"disc {k} not drawn at its OAM place"
    # every opaque pixel of the four flipped quadrants, as VRAM holds them,
    # is on screen in its palette colour
    q = roll[-1]["ring"]
    full = np.zeros((64, 64), dtype=int)
    full[:32, :32], full[:32, 32:], full[32:, :32], full[32:, 32:] = q, q[:, ::-1], q[::-1, :], q[::-1, ::-1]
    ys, xs = np.nonzero(full)
    assert len(ys) > 200
    for y, x in zip(ys, xs):
        if any(abs(x - 32 - ox) < 8 and abs(y - 32 - oy) < 8 for ox, oy in e["offs"]):
            continue
        assert tuple(img[cy - 32 + y, cx - 32 + x]) == p5[full[y, x]], f"ring pixel {(x, y)} is not drawn"


# =============================================================================
# the card
# =============================================================================
def card_layers(intro):
    """the card's two layers as VRAM holds them: (the words' palette-index
    picture, 224x256, 0 = transparent; the lines' 256x512 picture)."""
    tiles = U.decode_tiles(intro["shots"]["card_chr"], 4)
    words_map = np.frombuffer(intro["shots"]["words_map"], dtype="<u2")
    lines_map = np.frombuffer(intro["shots"]["lines_map"], dtype="<u2")
    for w in list(words_map) + list(lines_map):
        assert (w >> 10) & 7 == I.CARD_PAL and w & (1 << 13), f"map word {w:04X}: not the card's palette, priority"
    words = U.join_tiles(tiles[(words_map.astype(int) & 0x3FF) - I.PANEL_TILES], 32)
    t = (lines_map.astype(int) & 0x3FF) - I.PANEL_TILES
    left, right = U.join_tiles(tiles[t[:1024]], 32), U.join_tiles(tiles[t[1024:]], 32)
    return words, np.concatenate([left, right], axis=1)


def test_the_logos_card_with_its_diagonal_lines_fades_in_behind_it_and_out(intro):
    """CGRAM every frame: while the emblem waits, the BG palettes are black
    but for the card's, at an exact level that climbs 0 -> 16, holds a second
    and falls back to 0 — and the emblem does not move. The card's tiles and
    its two maps (the words', the lines' 64x32) in VRAM are the tool's files;
    the words' layer is transparent but for the words, and the lines' layer
    is the panel and the dashed 45-degree lines every 24 px."""
    words_pal = card_pal()
    p = I.CARD_PAL
    # (CGRAM and OAM as read show the record two frames back: the frame's
    # data reaches the PPU in the next VBlank)
    phase = [r for r in intro["rec"] if I.CARD0 - 4 <= r["f"] <= I.MOVE0 + 1]
    lv = []
    for r in phase:
        cg = r["cg"]
        assert all(v == 0 for i, v in enumerate(cg) if not p * 16 <= i < p * 16 + 16), \
            f"frame {r['f']}: BG colours outside the card's palette are not black"
        l = level_of(cg[p * 16:p * 16 + 16], words_pal)
        assert l is not None, f"frame {r['f']}: the card's palette is not the card's at any level"
        lv.append(l)
        assert r["e"] and r["e"]["c"] == (I.REST_X, I.REST_Y), f"frame {r['f']}: the emblem moved"
    assert 16 in lv, f"the card never reached its full colours: levels {sorted(set(lv))}"
    top = lv.index(16)
    end = len(lv) - 1 - lv[::-1].index(16)
    assert lv[0] == 0 and lv[-1] == 0
    assert all(b >= a for a, b in zip(lv[:top], lv[1:top + 1])) and len(set(lv[:top])) >= 12, f"in: {lv[:top + 1]}"
    assert all(b <= a for a, b in zip(lv[end:], lv[end + 1:])) and len(set(lv[end:])) >= 12, f"out: {lv[end:]}"
    assert end - top >= 55 and set(lv[top:end + 1]) == {16}, "the card does not hold a second"
    files = I.build()[0]
    m = files["fgt_intro_card_map.bin"]
    assert intro["shots"]["card_chr"] == (D.ASSETS / "fgt_intro_card_chr.bin").read_bytes() == files["fgt_intro_card_chr.bin"]
    assert intro["shots"]["words_map"] + intro["shots"]["lines_map"] == m == \
        (D.ASSETS / "fgt_intro_card_map.bin").read_bytes()
    words, lines = card_layers(intro)
    assert 1500 < np.count_nonzero(words) < 4000, "the words' layer is not the words over transparent"
    yy, xx = np.mgrid[0:256, 0:512]
    assert np.array_equal(lines == 2, I.line_pattern(xx, yy)) and set(np.unique(lines)) == {1, 2}, \
        "the lines' layer is not the panel and the dashed lines"
    on = (xx + yy) % 24 == I.LINE_PHASE
    assert np.array_equal(on & (lines == 2), lines == 2) and 0.6 < (lines == 2).sum() / on.sum() < 0.9, \
        "the lines are not 45-degree lines every 24 px, in dashes"


def plain_colours(img, box):
    """the panel (the commonest colour outside `box`) and the line colour
    (the next, in the rows above the words), or None while they are one."""
    flat = img[~box]
    cols, counts = np.unique(flat.reshape(-1, 3), axis=0, return_counts=True)
    panel = tuple(cols[counts.argmax()])
    top = img[:80][~box[:80]].reshape(-1, 3)
    rest = [tuple(c) for c in np.unique(top, axis=0) if tuple(c) != panel]
    return panel, (rest[0] if len(rest) == 1 else None)


def test_the_cards_lines_scroll_down_left_along_their_angle_and_only_they_move(intro):
    """The owner: the diagonal lines, as they fade in, scroll down and to the
    left at the lines' own angle. Every frame of the card, from the
    screenshot: the line pixels (everywhere outside the words' cells and the
    emblem) are exactly the lines' pattern — 45-degree dashed lines every
    24 px — shifted by (-s, +s) for one step s, with no seam anywhere on
    screen; s goes up by one EVERY frame (one pixel left and one down: equal
    steps, down-left) from the card's first visible frame to its last,
    wrapping at 24 where the pattern repeats; and the picture really moves
    (no two consecutive frames' lines are the same). At the hold the whole
    frame outside the emblem is the words (fixed: their pixels where VRAM's
    words layer puts them, every frame) over the lines at that step."""
    words, _lines = card_layers(intro)
    wcell = np.zeros((224, 256), dtype=bool)
    for ty in range(28):
        for tx in range(32):
            if words[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].any():
                wcell[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = True
    yy, xx = np.mgrid[0:224, 0:256]
    ideal = [I.line_pattern(xx + s, yy + I.LINE_PERIOD - s) for s in range(I.LINE_PERIOD)]
    words_pal = card_pal()
    p5 = np.array([(w & 31, (w >> 5) & 31, (w >> 10) & 31) for w in words_pal])
    steps, moved, held = [], 0, 0
    prev_mask = None
    for r in intro["rec"]:
        if r["img"] is None or not (I.CARD0 - 2 <= r["f"] <= I.MOVE0 + 2) or not r["e"]:
            continue
        img = r["img"].astype(int)
        cx, cy = r["e"]["c"]
        box = np.zeros((224, 256), dtype=bool)
        box[cy - 32:cy + 32, cx - 32:cx + 32] = True
        panel, line = plain_colours(img, box | wcell)
        if line is None:
            continue                                    # (the lines and panel one colour)
        mask = np.all(img == line, axis=2)
        out = ~(box | wcell)
        hits = [s for s in range(I.LINE_PERIOD) if np.array_equal(mask[out], ideal[s][out])]
        assert len(hits) == 1, f"frame {r['f']}: the lines on screen are not the pattern at one step: {hits}"
        steps.append((r["f"], hits[0]))
        if prev_mask is not None:
            moved += not np.array_equal(prev_mask, mask[out])
        prev_mask = mask[out]
        if level_of(r["cg"][I.CARD_PAL * 16:I.CARD_PAL * 16 + 16], words_pal) == 16:
            # the hold: words over the lines, exactly, outside the emblem
            held += 1
            want = np.where(ideal[hits[0]][..., None], p5[2], p5[1])
            want = np.where((words > 0)[..., None], p5[words], want)
            bad = np.any(img != want, axis=2) & ~box
            assert not bad.any(), f"frame {r['f']}: {bad.sum()} pixels are not the words over the lines"
    assert len(steps) >= I.MOVE0 - I.CARD0 - 12, f"the lines were seen on {len(steps)} frames"
    assert held >= 55, f"{held} hold frames compared"
    fs = [f for f, _s in steps]
    assert fs == list(range(fs[0], fs[0] + len(fs))), f"frames with the lines: {fs}"
    for (f0, a), (f1, b) in zip(steps, steps[1:]):
        assert b == (a + 1) % I.LINE_PERIOD, f"frame {f1}: the lines stepped {a} -> {b}, not one left and one down"
    assert moved == len(steps) - 1, f"the lines moved on {moved} of {len(steps) - 1} frames"


# =============================================================================
# the move, the arrival, the swap, the settled title
# =============================================================================
def rim():
    """The front wheel's rim in the converted title picture: the bright
    ellipse under the car's flank, measured from the pixels. Returns its
    centre (a pixel corner) and outer radii."""
    pic = picture()[100:160, 120:170].sum(axis=2)
    ys, xs = np.nonzero(pic > 45)
    keep = (xs >= 10) & (xs <= 38)                      # (the flank's highlights right of it)
    ys, xs = ys[keep], xs[keep]
    x0, x1, y0, y1 = xs.min() + 120, xs.max() + 120, ys.min() + 100, ys.max() + 100
    return ((x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2), ((x1 - x0 + 1) / 2, (y1 - y0 + 1) / 2)


def ring_size(r):
    ys, xs = np.nonzero(r["ring"])
    return (32 - xs.min(), 32 - ys.min())


def same_shape(a, b):
    """two frames' emblems drawn alike: centre, discs' places, tiles."""
    return a["e"] and b["e"] and a["e"]["c"] == b["e"]["c"] and a["e"]["offs"] == b["e"]["offs"] and \
        np.array_equal(a["ring"], b["ring"]) and np.array_equal(a["disc"], b["disc"])


def arrival(intro):
    """the index in the record of the first frame the emblem is on the wheel
    — its centre on the rim's, its ring the rim's size — and done moving
    and shrinking (drawn the same on the next two frames)."""
    (rx0, ry0), (rrx, rry) = rim()
    rec = intro["rec"]
    for i, r in enumerate(rec[:-2]):
        if r["f"] > I.MOVE0 and r["e"] and abs(r["e"]["c"][0] - rx0) <= 0.5 and r["e"]["c"][1] == ry0 and \
                abs(ring_size(r)[0] - rrx) <= 0.5 and abs(ring_size(r)[1] - rry) <= 1 and \
                same_shape(r, rec[i + 1]) and same_shape(r, rec[i + 2]):
            return i
    raise AssertionError("the emblem never arrived on the wheel")


def test_the_emblem_moves_onto_the_wheel_over_black_and_the_title_waits_for_it(intro):
    """The owner: 'Dont bring in the car graphics until the logo has reached
    the position of the tire.' Every frame from the card gone to the emblem's
    arrival: CGRAM 0..127 all zero (the title's colours, and the card's,
    black) and the screenshot black everywhere outside the emblem; the
    emblem's centre (OAM) closes on the rim measured from the title picture
    and its ring's drawn size, decoded from its tiles in VRAM, shrinks from
    the emblem's to the rim's — all of it moving (40 frames and more) over
    black — and the frame it is first on the wheel is the first the title
    has any colour."""
    (rx0, ry0), (rrx, rry) = rim()
    assert abs(rx0 - 145) <= 1 and abs(ry0 - 132) <= 1, f"the rim is not where the tool says: {rx0, ry0}"
    a = arrival(intro)
    rows = [r for r in intro["rec"][:a] if r["f"] > I.MOVE0 + 1]
    assert len(rows) >= I.F_MOVE - 4, f"the move was shown on {len(rows)} frames"
    dist, size, moving, prev = [], [], 0, None
    for r in rows:
        assert all(v == 0 for v in r["cg"]), f"frame {r['f']}: BG colours before the emblem arrived"
        cx, cy = r["e"]["c"]
        box = np.zeros((224, 256), dtype=bool)
        box[max(0, cy - 32):cy + 32, max(0, cx - 32):cx + 32] = True
        lit = np.any(r["img"] > 0, axis=2) & ~box
        assert not lit.any(), f"frame {r['f']}: {lit.sum()} lit pixels outside the emblem before it arrived"
        dist.append(math.hypot(cx - rx0, cy - ry0))
        size.append(ring_size(r))
        moving += prev is not None and prev != (cx, cy)
        prev = (cx, cy)
    assert all(b <= a_ + 0.01 for a_, b in zip(dist, dist[1:])) and dist[0] > 50, f"the emblem did not close on the wheel: {dist}"
    assert all(b[0] <= a_[0] and b[1] <= a_[1] for a_, b in zip(size, size[1:])), f"the ring grew: {size}"
    assert size[0] == (27, 27), f"the ring began at {size[0]}"
    assert moving >= 40, f"the emblem moved on {moving} frames over black"


def test_the_title_appears_and_the_emblem_becomes_the_wheel_from_the_frame_it_arrives(intro, tmp_path):
    """The owner: the logo 'transitions into a wheel at the same time as when
    the car splash screen starts to appear'. On the frame the emblem is
    first on the wheel (and not before — the test above): CGRAM 0..127 is
    the title picture's palette at a level above 0 and all eight sprites turn
    white (OBJ palette 7); from there the picture's level climbs every few
    frames to 16 while the white emblem dissolves — its ring's opaque pixels
    in VRAM fewer at each step, at least five steps, inside the fade — until
    it is gone (OAM parked) and stays gone (100 frames). The settled title,
    at an effect frame with nothing over the picture, is the converted
    picture to the pixel (nt8: the evening's at that moment: its sky layer
    and the sun too) — the wheel is the art's own; and its glow and glints
    are, frame for frame, those of a title whose intro was skipped. (nt8: the
    whole picture is not compared between the two: the evening goes by the
    song, not by when the intro ended. test_forge_gt_title_night.py has it.)"""
    words = title_pal()
    a = arrival(intro)
    rec = intro["rec"]
    assert all(v == 0 for v in rec[a - 1]["cg"]), "the title had colour before the emblem arrived"
    l0 = level_of(rec[a]["cg"], words)
    assert l0 is not None and l0 > 0, f"the title did not start to appear on the arrival frame (level {l0})"
    assert all(o["pal"] == 7 for o in rec[a]["e"]["discs"] + rec[a]["e"]["quads"]), \
        "the emblem did not turn white on the arrival frame"
    assert not any(o["pal"] == 7 for o in rec[a - 1]["e"]["discs"]), "the emblem was white before it arrived"
    lv, counts = [], []
    for r in rec[a:]:
        l = level_of(r["cg"], words)
        assert l is not None, f"frame {r['f']}: CGRAM 0..127 is not the title's palette at any level"
        lv.append(l)
        if r["e"]:
            assert r["e"]["c"] == rec[a]["e"]["c"], f"frame {r['f']}: the emblem left the wheel"
            assert all(o["pal"] == 7 for o in r["e"]["discs"] + r["e"]["quads"]), f"frame {r['f']}: not white"
            counts.append((l, int(np.count_nonzero(r["ring"]))))
    assert all(b >= a_ for a_, b in zip(lv, lv[1:])) and lv[-1] == 16 and len(set(lv)) >= 14, f"the title's levels: {lv}"
    assert all(b[1] <= a_[1] for a_, b in zip(counts, counts[1:])), f"the dissolve went back: {counts}"
    steps = {c for l, c in counts if 0 < l < 16}
    assert len(steps) >= 6 and counts[-1][1] < counts[0][1] / 4, f"the emblem did not dissolve in the fade: {counts}"
    # the white emblem whole for exactly F_FLASH frames, then each dissolve
    # step for exactly F_DIS frames, as OAM and VRAM show them (audit A-1:
    # a last record parked in its own tick never reaches the PPU)
    whole = int(np.count_nonzero(I.ring_quadrant(*I.q_ring(I.WHEEL_RX, I.WHEEL_RY))))
    assert counts[0][1] == whole, f"the white emblem is not the whole ring: {counts[0][1]} of {whole} pixels"
    runs = []
    for _l, c in counts:
        if runs and runs[-1][0] == c:
            runs[-1][1] += 1
        else:
            runs.append([c, 1])
    assert [n for _c, n in runs] == [I.F_FLASH] + [I.F_DIS] * (I.DIS_STEPS - 1), \
        f"white then the dissolve's steps, frames each: {[n for _c, n in runs]}"
    assert rec[-1]["e"] is None, "the emblem was never parked"
    # (OAM as the PPU has it is the tick before's: the settle frame's
    # parking reaches it in the next VBlank)
    assert all(e is None for e in intro["after"]), "the emblem is still in OAM"
    assert intro["shots"]["scene_after"] == D.SCENE_TITLE
    pic = evening(intro["shots"]["settled_u"])
    bad = np.any(intro["shots"]["settled"] != pic, axis=2)
    assert not bad.any(), f"{bad.sum()} pixels of the settled title differ from the picture"
    with Session() as s:
        s.g.pass_intro(at=150)
        for t, oam in intro["shots"]["settled_ts"].items():
            wait_t(s, t)
            assert effects(s) == oam, f"effect frame {t}: the whole intro and a skipped one differ"


# =============================================================================
# START, the code, power-on only
# =============================================================================
@pytest.mark.parametrize("button,at", [("start", 2), ("start", 45), ("start", 95), ("start", 150),
                                       ("start", 230), ("start", 262), ("start", 280), ("a", 120),
                                       ("b", 200)])
def test_start_skips_the_intro_from_any_point_to_the_settled_title(button, at, tmp_path):
    """START (and the title's other keys) at any stage — black, the roll,
    the card (its lines scrolling, its words on BG1), the move over black,
    the arrival's white, the dissolve — goes straight to the settled title: the
    emblem out of OAM, CGRAM 0..127 the picture's palette exactly, the
    picture on screen to the pixel at a clean effect frame; the press does
    not also leave the title; a second START does."""
    with Session() as s:
        wait_title(s)
        while s.g.intro_frame() < at:
            s.m.advance(1)
        s.m.advance(2, pad1={button: True})
        s.m.advance(1)
        assert s.g.intro_frame() == s.g.intro_frames(), f"{button} at {at} did not skip"
        assert emblem(s) is None
        assert s.cgram(0, 128) == title_pal()
        s.m.advance(60)
        assert s.g.scene() == D.SCENE_TITLE, "the skip also left the title"
        wait_t(s, CLEAN_T)
        want = evening(unit(s))
        bad = np.any(five(s.screenshot(tmp_path / "t.png")) != want, axis=2)
        assert not bad.any(), f"{button} at {at}: {bad.sum()} pixels differ from the title picture"
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        assert s.u8("US_PAGE") == play.MP_FILE


def press(s, keys, settle=3):
    for k in keys:
        s.m.advance(2, pad1={k: True})
        s.m.advance(settle)


def test_the_code_works_after_a_skip_and_after_the_whole_intro_but_not_during_it():
    """The code on the settled title after START skipped the intro, and
    after the whole intro: US_CODE set and the gold line on screen (VRAM).
    The code's ten presses made DURING the intro neither skip it (none is
    START, A or B) nor count: the intro runs on, and the settled title has
    no code and no presses counted toward one."""
    with Session() as s:
        s.g.pass_intro(at=40)
        assert s.u16("US_CODEI", "title") == 0, "the skip press counted toward the code"
        s.m.advance(30)
        press(s, CODE)
        s.m.advance(10)
        assert s.u8("US_CODE") == 1 and "ALL CARS AND CIRCUITS OPEN" in s.text_rows()[24]
    with Session() as s:
        wait_title(s)
        while s.g.intro_frame() < 60:
            s.m.advance(1)
        press(s, CODE)
        f = s.g.intro_frame()
        assert 60 + 10 * 5 <= f < s.g.intro_frames(), f"the code's presses moved the intro to {f}"
        while s.g.intro_frame() < s.g.intro_frames():
            s.m.advance(1)
        s.m.advance(30)
        assert s.u8("US_CODE") == 0 and s.u16("US_CODEI", "title") == 0, "presses made during the intro counted"
        assert "OPEN" not in s.text()
        press(s, CODE)
        s.m.advance(10)
        assert s.u8("US_CODE") == 1 and "ALL CARS AND CIRCUITS OPEN" in s.text_rows()[24]


def test_the_intro_plays_only_at_power_on():
    """The title is the scene the console powers on into. (nt6u) One edge of
    the scene graph leads back to it (game.toml): DRIVERS' exit window, and
    that way in the intro is skipped (US_TBACK; tests/
    test_forge_gt_exit_window.py reads the intro's frame there) — the intro
    plays only at a power-on or reset."""
    import tomllib
    g = tomllib.loads((SUPERFORGE / "game" / "forge_gt" / "game.toml").read_text())
    assert g["scene"][0]["id"] == "title"
    back = [e["from"] for e in g["edge"] if e["to"] == "title"]
    assert back == ["menu"], f"edges back to the title: {back}"
    with Session() as s:
        wait_title(s)
        assert s.g.intro_frame() < 8, "the console does not power on into the intro"


@pytest.fixture(scope="module")
def probes(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("probe")
    out = {}
    for region in ("ntsc", "pal"):
        env = dict(os.environ, SF_REGION=region)
        dst = tmp / f"{region}.json"
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_intro_probe.py"), str(dst)],
                           cwd=SUPERFORGE, env=env, capture_output=True, text=True)
        assert r.returncode == 0 and dst.exists(), f"{region} probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
        out[region] = json.loads(dst.read_text())
    return out


@pytest.mark.parametrize("region", ["ntsc", "pal"])
def test_every_frame_of_the_intro_fits_the_frame(probes, region):
    """US_LOAD_V every frame from the title's first to 300 frames after the
    intro, on each console: the intro's frame counter moves exactly one a
    frame and then the effects' does (a missed frame would hold one), and
    the main loop writes its stamp exactly once in every frame; no frame's
    work ends later than 95% of the frame after VBlank begins; the settled
    title's frames stay within the 40 lines they took before the intro
    existed. And START pressed at ten points from the title song's load to
    the dissolve: the press frame and those after it all finish in their
    frame."""
    p = probes[region]
    lines = 312 if region == "pal" else 262
    assert p["pal_flag"] == (region == "pal")
    fs = [f for f, _v, _w in p["intro"]]
    assert fs == list(range(fs[0], fs[0] + len(fs))) and fs[-1] == I.FRAMES, f"intro frames: {fs[:5]}..{fs[-5:]}"
    ts = [t for t, _v, _w in p["settled"]]
    assert ts == list(range(ts[0], ts[0] + len(ts))), "a settled frame was missed"
    assert all(w == 1 for _f, _v, w in p["intro"] + p["settled"]), "the main loop ran over a frame"
    late = [(v - 225) % lines for _f, v, _w in p["intro"]]
    assert max(late) < 0.95 * lines, f"an intro frame ended {max(late)} lines after VBlank began"
    settled = [(v - 225) % lines for _t, v, _w in p["settled"]]
    assert max(settled) <= 40, f"a settled title frame took {max(settled)} lines"
    # START at every stage, the title song's load included (audit A-3): the
    # press frame and the frames after it each finish in their frame
    for at, rows in p["skips"].items():
        assert rows[-1][0] == I.FRAMES, f"START at {at} did not skip: {rows}"
        assert all(w == 1 for _f, _v, w in rows), f"START at {at}: the main loop ran over: {rows}"
