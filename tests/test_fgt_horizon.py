"""forge_gt (SUPERFORGE GT) — the seam haze, on the screen (playtest 1).

runtime: ~4 min — twelve races entered, driven and stopped, one screenshot each.

The owner, after playing on a console: the horizon edge between the Mode 7
floor and the sky was "a flat single background color" where it should be
"a fog towards white" made with colour math. The sky band (Mode 1) and the
floor (Mode 7) never share a scanline, so the two cannot be mixed pixel for
pixel; what the race does instead (docs/fgt/design.md 2.1 "The seam haze")
is fog BOTH with the same per-line colour-math add: the panorama's lowest
lines (BG2 joins the math there, CGADSUB per line on the red plane's HDMA
channel) and the floor's far rows ramp into one haze, and the strip between
the scenery and the floor (clear in the panorama) IS that haze.

Each test reads the SCREENSHOT of a stopped race frame on every one of the
twelve layouts, with the HUD's minimap and every sprite masked out:

  model    the sky band's lower lines, pixel for pixel, against the panorama
           (the converter's own files, an independent decoder here) at the
           BG2 scroll the frame was drawn with: plus the line's add ONLY on
           the lines whose CGADSUB puts BG2 in the math (the ROM's packed
           table) — and NOT plus it above them, where a silhouette against
           the glowing sky keeps its colour. Either half being wrong (the
           haze lines unfogged, or the fog leaking up the scenery) fails it.
  no band  the player-visible invariant: from the first haze line down to
           line 100, no three lines in a row are one colour end to end
  solid    what stands IN the strip (a grandstand's foot, a hangar, a
           lantern) keeps its own colours: BG2 is out of the math on the
           strip's lines, so the haze is round it, never a band across it
           (the model's pixels; GRAND CIRCUIT fogs no scenery at all)
  ramp     the haze has no edge: the strip's clear pixels step by a few
           units a line, the scenery's foot meets the haze under it, and the
           floor's first line meets the strip's last
  detail   the floor's ten farthest rows are not flat: the floor's own
           detail shows through its fog (an add keeps it)
"""
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402  (the emulator core loads before numpy)
import fgt_newtracks as N  # noqa: E402
import numpy as np  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import geometry as G  # noqa: E402

W = D.W
MAP_ROW0, MAP_COL0 = 3, 25          # fgt_hud.asm HD_MAP_ROW / HD_MAP_COL (the minimap)
MATH_BG2 = 0x02                     # CGADSUB's BG2 enable


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def panorama(theme: int) -> np.ndarray:
    """The theme's 512 x 72 panorama from the converter's files (CHR, map,
    palette) — an independent 4bpp reader: 5-bit (r, g, b), -1 where clear."""
    chr_blob = (D.ASSETS / f"fgt_sky{theme}_chr.bin").read_bytes()
    words = struct.unpack("<768H", (D.ASSETS / f"fgt_sky{theme}_map.bin").read_bytes())
    pal = struct.unpack("<32H", (D.ASSETS / f"fgt_sky{theme}_pal.bin").read_bytes())
    img = np.full((G.SEAM, 512, 3), -1, dtype=int)
    for cell in range(64 * (G.SEAM // 8)):
        w = words[cell]
        ty, tx = divmod(cell, 64)
        tile = chr_blob[(w & 0x3FF) * 32:(w & 0x3FF) * 32 + 32]
        for y in range(8):
            for x in range(8):
                b = 7 - x
                idx = (((tile[2 * y] >> b) & 1) | (((tile[2 * y + 1] >> b) & 1) << 1)
                       | (((tile[16 + 2 * y] >> b) & 1) << 2) | (((tile[17 + 2 * y] >> b) & 1) << 3))
                if not idx:
                    continue
                c = pal[(((w >> 10) & 7) - 1) * 16 + idx]
                px = 7 - x if w & 0x4000 else x
                py = 7 - y if w & 0x8000 else y
                img[ty * 8 + py, tx * 8 + px] = [(c >> s) & 31 for s in (0, 5, 10)]
    return img


def stopped_frame(event: int, tmp_path: Path):
    """Race `event` (its stock car, the rivals parked): drive the sweep's line
    for a while, brake to a standstill with the camera settled behind the
    car, and return what the frame shows and what drew it."""
    with N.Race(event=event) as r:
        r.green()
        r.drive(N.driver_state(), 140)
        for _ in range(600):
            r.m.advance(1, pad1={"y": True})
            c = r.car()
            if c["SPD"] == 0 and r.g.race("US_CAM_H") == c["H"]:
                break
        else:
            raise AssertionError("the car never came to rest")
        r.m.advance(4)
        tabs = r.s.at("ES_FGT_SKY_TABS", "race")
        hofs = r.m.read_u16(W, tabs + 28)            # the near rows' BG2HOFS (fgt_sky.asm)
        backdrop = r.s.cgram(0, 1)[0]
        boxes = [(o["x"], o["y"] + 1, 32 if o["large"] else 16) for o in r.s.shown()]
        img = np.asarray(r.s.screenshot(tmp_path / f"horizon_e{event}.png")).astype(int) >> 3
        layout = r.layout
    return img, hofs, backdrop, boxes, layout


def mask_of(boxes) -> np.ndarray:
    """True where the frame shows the backgrounds alone: no sprite, and not
    the minimap (BG3, text rows 3..8 from column 25: outside colour math)."""
    m = np.ones((224, 256), dtype=bool)
    for bx, by, n in boxes:
        m[max(0, by):max(0, by + n), max(0, bx):max(0, bx + n)] = False
    m[MAP_ROW0 * 8:G.SEAM, MAP_COL0 * 8:] = False
    return m


EVENTS = list(range(len(CAT.EVENTS)))
assert sorted(CAT.EVENTS[e][1] for e in EVENTS) == list(range(12)), "twelve events, twelve layouts"


@pytest.mark.parametrize("event", EVENTS, ids=[D.event_id(e) for e in EVENTS])
def test_the_seam_haze_fogs_both_layers_and_leaves_no_band(event, tmp_path):
    img, hofs, bd_word, boxes, layout = stopped_frame(event, tmp_path)
    theme = CAT.LAYOUT_CIRCUIT[layout]
    add, math = D.sky_lines(theme)
    pano = panorama(theme)
    bd = np.array([(bd_word >> s) & 31 for s in (0, 5, 10)])
    ok = mask_of(boxes)
    ys = next(y for y in range(G.SEAM) if (pano[y:, :, 0] < 0).any(axis=1).all())
    haze = [y for y in range(G.SEAM) if math[y] & MATH_BG2]
    assert haze == list(range(ys - len(haze), ys)), \
        f"BG2's haze lines {haze} are not one run ending over the strip (line {ys})"
    top = haze[0] if haze else ys

    # ---- model: the sky band's lower lines, pixel for pixel ---------------
    xs = (np.arange(256) + hofs) & 511
    hits = total = fogged = raw_hits = solid = standing = 0
    misses = []
    for y in range(top - 8, G.SEAM):
        p = pano[y, xs]
        clear = p[:, 0] < 0
        base = np.where(clear[:, None], bd[None, :], p)
        a = np.array(add[y])
        in_math = clear | bool(math[y] & MATH_BG2)
        want = np.where(in_math[:, None], np.minimum(31, base + a), base)
        got = img[y]
        for x in np.nonzero(ok[y])[0]:
            total += 1
            if (got[x] == want[x]).all():
                hits += 1
            elif len(misses) < 6:
                misses.append((int(x), y, got[x].tolist(), want[x].tolist()))
            if y >= top and not clear[x] and (want[x] != base[x]).any():
                # an opaque BG2 pixel on a haze line that the add moves: the
                # raw panorama colour must NOT be what the screen shows
                fogged += 1
                raw_hits += int((got[x] == base[x]).all())
            if y >= ys and not clear[x]:
                # standing IN the strip: its own colour, the haze round it
                standing += 1
                solid += int((got[x] == base[x]).all())
    assert total > 2000
    assert hits / total > 0.99, (f"only {hits}/{total} pixels of lines {top - 8}..{G.SEAM - 1} are the "
                                 f"panorama with its line's colour math; e.g. {misses}")
    assert fogged > 500 or not haze, f"only {fogged} scenery pixels on the haze lines take an add: the haze is not on BG2"
    assert raw_hits == 0, f"{raw_hits} of {fogged} fogged scenery pixels show the raw panorama"
    assert solid >= 0.99 * standing, \
        f"only {solid} of {standing} pixels standing in the strip show their own colour: a band across them"

    # ---- no band: no three lines in a row one colour, end to end ---------
    flat = []
    for y in range(top, 100):
        row = img[y][ok[y]]
        flat.append(tuple(row[0]) if len(row) and (row == row[0]).all() else None)
    for k in range(len(flat) - 2):
        assert not (flat[k] is not None and flat[k] == flat[k + 1] == flat[k + 2]), \
            f"lines {top + k}..{top + k + 2} are all {list(flat[k])} end to end: a flat band"

    # ---- ramp: the haze has no edge --------------------------------------

    # the strip's haze (its clear pixels: what is not scenery standing in
    # it) steps by at most 4 units a line; the scenery's foot (the line over
    # the strip) is within 6 of the haze under it; and the floor's first
    # line is within 8 of the strip's last — the floor's far edge averages
    # whatever lies 556 texels ahead, which varies by a few units around the
    # theme's ground that the strip is drawn to meet
    def haze_mean(y):
        clear = (pano[y, xs, 0] < 0) & ok[y]
        return img[y][clear].mean(axis=0)
    hz = [haze_mean(y) for y in range(ys, G.SEAM)]
    steps = [float(np.abs(b - a).max()) for a, b in zip(hz, hz[1:])]
    assert max(steps, default=0) <= 4, f"the strip's haze steps {steps} units line to line"
    if haze:
        # (a theme that fogs no scenery — GRAND CIRCUIT — shows its stand as
        # a solid thing over the haze: an edge by design)
        foot = img[ys - 1][ok[ys - 1]].mean(axis=0)
        assert float(np.abs(foot - hz[0]).max()) <= 6, \
            f"the scenery's foot {foot.round(1).tolist()} and the haze under it {hz[0].round(1).tolist()} are an edge"
    floor = img[G.SEAM][ok[G.SEAM]].mean(axis=0)
    assert float(np.abs(floor - hz[-1]).max()) <= 8, \
        f"the strip's last line {hz[-1].round(1).tolist()} and the floor's first {floor.round(1).tolist()} are an edge"

    # ---- detail: the far floor is not flat -------------------------------
    for y in range(G.SEAM, G.SEAM + 10):
        row = img[y][ok[y]]
        assert len({tuple(v) for v in row}) >= 3, f"floor line {y} is flat: its detail is fogged out"
