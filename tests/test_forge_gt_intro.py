"""forge_gt (SUPERFORGE GT) — the power-on intro.

runtime: ~4 min (a dozen powered-on sessions of 5-10 emulated seconds each,
and two region probes in their own processes).

The owner's storyboard: black; the SuperForge logo rolls in from off screen
like a tyre and comes to rest; a background layer with the logo's diagonal
lines fades in behind it; that fades out and the logo shrinks onto the
wheel in the centre of the title's key art while the title fades in round
it; in the last frames the logo is swapped for the real wheel; then the
title's effects and PRESS START. START skips; the code works on the settled
title; only at power-on. tools/fgt/intro_fx.py is the timeline.

What each test READS (CLAUDE.md "a test name is a contract"):

  * the roll: OAM as the PPU draws it, every frame — the ring's centre from
    its four quadrant sprites and the angle of each disc about it; the claim
    is a physical one (angle = distance / radius, the discs a square at the
    ring's radius), not a replay of the tool's table; and the emblem's tiles
    in OBJ VRAM and its palettes in CGRAM against the tool's files;
  * the card: CGRAM every frame (the card's palette at exact levels, every
    other BG colour black), its tiles and map in VRAM against the files, and
    a screenshot against the card decoded from those files — and the
    diagonal lines found in the screenshot's pixels;
  * the morph: OAM (the centre), the ring's drawn size decoded from its
    tiles in VRAM every frame, against the rim measured HERE from the
    converted title picture; CGRAM 0..127 against the picture's palette at
    exact levels;
  * the swap and the settled title: OAM (parked), screenshot pixels against
    the converted picture, and settled frames of the whole intro against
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
    return TF.picture_from(D.ASSETS)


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
    emblem in OAM, the BG palettes, the emblem's tiles; screenshots at rest,
    at the card's hold and on the settled title."""
    tmp = tmp_path_factory.mktemp("intro")
    rec = []
    shots = {}
    with Session() as s:
        n = s.g.intro_frames()
        wait_title(s)
        shots["obj_pal"] = s.cgram(176, 80)
        shots["card_chr"] = s.vram(s.at("ES_V_FGT_PAN_CHR", "title") + I.PANEL_TILES * 16,
                                   len((D.ASSETS / "fgt_intro_card_chr.bin").read_bytes()))
        shots["card_map"] = s.vram(s.at("ES_V_FGT_CARD_MAP", "title"), 32 * 28 * 2)
        while True:
            s.m.advance(1)
            f = s.g.intro_frame()
            e = emblem(s)
            rec.append(dict(f=f, e=e, cg=s.cgram(0, 128),
                            ring=obj_tiles(s, 256, 4, 4) if e else None,
                            disc=obj_tiles(s, 260, 2, 2) if e else None))
            if f == I.CARD0 - 3:
                shots["rest"] = (five(s.screenshot(tmp / "rest.png")), emblem(s))
            if f == I.HOLD0 + 30:
                shots["hold"] = (five(s.screenshot(tmp / "hold.png")), emblem(s))
            if f >= n:
                break
        after = []
        for _ in range(100):                            # (CLEAN_T is still to come)
            s.m.advance(1)
            after.append(emblem(s))
        wait_t(s, CLEAN_T)
        shots["settled"] = five(s.screenshot(tmp / "settled.png"))
        shots["scene_after"] = s.g.scene()
        shots["settled_ts"] = {}
        for t in (200, 260, 330, 400):
            wait_t(s, t)
            shots["settled_ts"][t] = five(s.screenshot(tmp / f"t{t}.png"))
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
def test_the_logos_card_with_its_diagonal_lines_fades_in_behind_it_and_out(intro):
    """CGRAM every frame: while the emblem waits, the BG palettes are black
    but for the card's, at an exact level that climbs 0 -> 16, holds a second
    and falls back to 0 — and the emblem does not move. The card's tiles and
    map in VRAM are the tool's files; at the hold the screenshot is the card
    as those files draw it everywhere outside the emblem, and its plain rows
    carry the diagonal lines: one-pixel 45-degree lines every 24 px."""
    words = card_pal()
    p = I.CARD_PAL
    # (CGRAM and OAM as read show the record two frames back: the frame's
    # data reaches the PPU in the next VBlank)
    phase = [r for r in intro["rec"] if I.CARD0 - 4 <= r["f"] <= I.MORPH0 + 1]
    lv = []
    for r in phase:
        cg = r["cg"]
        assert all(v == 0 for i, v in enumerate(cg) if not p * 16 <= i < p * 16 + 16), \
            f"frame {r['f']}: BG colours outside the card's palette are not black"
        l = level_of(cg[p * 16:p * 16 + 16], words)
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
    chr_b = (D.ASSETS / "fgt_intro_card_chr.bin").read_bytes()
    map_b = (D.ASSETS / "fgt_intro_card_map.bin").read_bytes()
    assert intro["shots"]["card_chr"] == chr_b and intro["shots"]["card_map"] == map_b
    tiles = U.decode_tiles(chr_b, 4)
    mw = np.frombuffer(map_b, dtype="<u2")
    p5 = np.array([(w & 31, (w >> 5) & 31, (w >> 10) & 31) for w in words])
    want = np.zeros((224, 256, 3), dtype=int)
    for t, w in enumerate(mw):
        assert (w >> 10) & 7 == p
        px = tiles[(w & 0x3FF) - I.PANEL_TILES]
        want[(t // 32) * 8:(t // 32) * 8 + 8, (t % 32) * 8:(t % 32) * 8 + 8] = p5[px]
    img, e = intro["shots"]["hold"]
    cx, cy = e["c"]
    box = np.zeros((224, 256), dtype=bool)
    box[cy - 32:cy + 32, cx - 32:cx + 32] = True
    bad = np.any(img != want, axis=2) & ~box
    assert not bad.any(), f"{bad.sum()} pixels differ from the card, e.g. {list(zip(*np.nonzero(bad)))[:4]}"
    bg = tuple(p5[1])                                   # the panel: the commonest
    plain = img[:56]                                    # rows above the words
    line = {tuple(v) for v in plain.reshape(-1, 3)} - {bg}
    assert len(line) == 1, f"the plain rows hold {len(line) + 1} colours"
    yy, xx = np.nonzero(np.any(plain != bg, axis=2))
    phases = {int((x + y) % 24) for x, y in zip(xx, yy)}
    assert len(yy) > 400 and len(phases) == 1, f"the lines are not 45-degree lines every 24 px: {phases}"
    assert all(np.any(plain[y] != bg) for y in range(56)), "a plain row with no line"


# =============================================================================
# the morph, the swap, the settled title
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


def test_the_emblem_shrinks_onto_the_front_wheel_while_the_title_fades_in(intro):
    """Every frame of the morph: the emblem's centre (OAM) closes on the rim
    measured from the title picture and ends on it; the ring's drawn size,
    decoded from its tiles in VRAM, shrinks from the emblem's to the rim's;
    and all through it the BG palettes are the title picture's at an exact
    level climbing 0 -> 16 — the title fading in round the moving emblem."""
    (rx0, ry0), (rrx, rry) = rim()
    assert abs(rx0 - 145) <= 1 and abs(ry0 - 132) <= 1, f"the rim is not where the tool says: {rx0, ry0}"
    words = title_pal()
    rows = [r for r in intro["rec"] if I.MORPH0 < r["f"] <= I.FRAMES - 1 and r["e"]]
    assert len(rows) >= I.F_MORPH, f"the morph was shown on {len(rows)} frames"
    dist, size, lv, moving = [], [], [], 0
    prev = None
    for r in rows:
        cx, cy = r["e"]["c"]
        dist.append(math.hypot(cx - rx0, cy - ry0))
        q = r["ring"]
        ys, xs = np.nonzero(q)
        size.append((32 - xs.min(), 32 - ys.min()))
        l = level_of(r["cg"], words)
        assert l is not None, f"frame {r['f']}: CGRAM 0..127 is not the title's palette at any level"
        lv.append(l)
        if prev and prev != (cx, cy) and 0 < l < 16:
            moving += 1
        prev = (cx, cy)
    assert all(b <= a + 0.01 for a, b in zip(dist, dist[1:])), f"the emblem did not close on the wheel: {dist}"
    assert dist[0] > 50 and dist[-1] <= 0.75, f"the emblem ended {dist[-1]:.1f} px from the rim"
    assert all(b[0] <= a[0] and b[1] <= a[1] for a, b in zip(size, size[1:])), f"the ring grew: {size}"
    assert size[0] == (27, 27), f"the ring began at {size[0]}"
    assert abs(size[-1][0] - rrx) <= 1 and abs(size[-1][1] - rry) <= 1, \
        f"the ring ended {size[-1]}, the rim is {(rrx, rry)}"
    assert lv[0] <= 1 and lv[-1] == 16 and all(b >= a for a, b in zip(lv, lv[1:])), f"the title's levels: {lv}"
    assert len(set(lv)) >= 15 and moving >= 40, f"{moving} frames of the emblem moving while the title fades in"


def test_the_emblem_is_swapped_for_the_wheel_and_the_title_is_todays(intro, tmp_path):
    """The last frames: the emblem flashes white (OBJ palette 7, all eight
    sprites), then it is gone (OAM parked) and stays gone (100 frames); the settled title,
    at an effect frame with nothing over the picture, is the converted
    picture to the pixel — the wheel is the art's own; and its later frames,
    with the sweep, glints and prompt running, are pixel for pixel the frames
    of a title whose intro was skipped (test_start_skips...: that one is
    compared with the picture too)."""
    tail = [r for r in intro["rec"] if r["f"] >= I.FLASH0 - 2]
    flash = [r for r in tail if r["e"] and all(o["pal"] == 7 for o in r["e"]["discs"] + r["e"]["quads"])]
    assert len(flash) >= 2, "no white flash before the swap"
    # (OAM as the PPU has it is the tick before's: the settle frame's
    # parking reaches it in the next VBlank)
    assert all(e is None for e in intro["after"]), "the emblem is still in OAM"
    assert intro["shots"]["scene_after"] == D.SCENE_TITLE
    pic = picture()
    bad = np.any(intro["shots"]["settled"] != pic, axis=2)
    assert not bad.any(), f"{bad.sum()} pixels of the settled title differ from the picture"
    with Session() as s:
        s.g.pass_intro(at=150)
        for t, img in intro["shots"]["settled_ts"].items():
            wait_t(s, t)
            got = five(s.screenshot(tmp_path / f"t{t}.png"))
            assert np.array_equal(got, img), f"effect frame {t}: the whole intro and a skipped one differ"


# =============================================================================
# START, the code, power-on only
# =============================================================================
@pytest.mark.parametrize("button,at", [("start", 2), ("start", 45), ("start", 95), ("start", 150),
                                       ("start", 230), ("start", 286), ("a", 120)])
def test_start_skips_the_intro_from_any_point_to_the_settled_title(button, at, tmp_path):
    """START (and the title's other keys) at any stage — black, the roll,
    the card, the morph, the flash — goes straight to the settled title: the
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
        bad = np.any(five(s.screenshot(tmp_path / "t.png")) != picture(), axis=2)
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
    """The title is the scene the console powers on into and no edge of the
    scene graph leads back to it (game.toml): the title — and the intro its
    enter arms — is never entered again until a power-on or reset."""
    import tomllib
    g = tomllib.loads((SUPERFORGE / "game" / "forge_gt" / "game.toml").read_text())
    assert g["scene"][0]["id"] == "title"
    assert not [e for e in g["edge"] if e["to"] == "title"], "an edge leads back to the title"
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
    frame and then the effects' does (a missed frame would hold one); no
    frame's work ends later than 95% of the frame after VBlank begins; the
    settled title's frames stay within the 40 lines they took before the
    intro existed."""
    p = probes[region]
    lines = 312 if region == "pal" else 262
    assert p["pal_flag"] == (region == "pal")
    fs = [f for f, _v in p["intro"]]
    assert fs == list(range(fs[0], fs[0] + len(fs))) and fs[-1] == I.FRAMES, f"intro frames: {fs[:5]}..{fs[-5:]}"
    ts = [t for t, _v in p["settled"]]
    assert ts == list(range(ts[0], ts[0] + len(ts))), "a settled frame was missed"
    late = [(v - 225) % lines for _f, v in p["intro"]]
    assert max(late) < 0.95 * lines, f"an intro frame ended {max(late)} lines after VBlank began"
    settled = [(v - 225) % lines for _t, v in p["settled"]]
    assert max(settled) <= 40, f"a settled title frame took {max(settled)} lines"
