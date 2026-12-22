"""forge_gt (SUPERFORGE GT) — the title's evening (nt8): sunset to night and back, and the train.

runtime: ~4 min (two probes in parallel, one a console region, each a loop of
the evening and more, every frame; a few title sessions).

THE PLAYER'S INVARIANTS (what each test holds, in plain words):
  the picture goes through the evening the art says, at the pace of the song;
  when the song comes round, the picture is exactly the one it began with;
  a train crosses six times a loop, one way and then the other, white lamps
  on the end in front and red on the end behind; its roof runs on to the edge
  of the picture; it passes in front of the
  sky, the sun and the moon and behind the car, and never covers the logo;
  nothing on screen flickers, tears or drops out, and no frame is missed;
  START leaves a moving picture, not a stopped one, and nothing of the title
  behind it; the code may land at any moment of a sweep.

What each test READS: CGRAM, the maps, tiles and OAM as the PPU holds them,
every frame (tests/fgt_evening_probe.py), the S-DSP for the song, and real
screenshots. The reference is tools/fgt/title_night.py's picture of the
evening, made from the art and the script, not from the ROM; and for the
occlusion tests the logo's own drawing and the car's rendered matte. What the
generator itself could have wrong (the roof's edge, the lamps' ends, the
moon's last frame) is tested on the screen without it.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "art" / "fgt" / "ui"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session  # noqa: E402
import frame_geometry as FG  # noqa: E402
import numpy as np  # noqa: E402  (after the machine module: fgt_drive imports it)
from PIL import Image  # noqa: E402
import logo  # noqa: E402
import title_night as TN  # noqa: E402

REGIONS = ("ntsc", "pal")
LINES = dict(ntsc=262, pal=312)
O_TRAIN, O_SUN, O_MOON = 68, 94, 98             # OAM (checked against the claim below)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


@pytest.fixture(scope="module")
def art():
    return TN.build(D.ASSETS)


@pytest.fixture(scope="module")
def loops(tmp_path_factory):
    """{region: the probe's arrays}: power-on, the intro, a loop, 600 frames."""
    tmp = tmp_path_factory.mktemp("evening")
    runs = {}
    for r in REGIONS:
        env = dict(os.environ, SF_REGION=r, SF_MESEN_HOME=str(tmp / f"home_{r}"))
        (tmp / f"home_{r}").mkdir()
        runs[r] = subprocess.Popen([sys.executable, str(SUPERFORGE / "tests" / "fgt_evening_probe.py"), str(tmp / f"{r}.npz")],
                                   env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = {}
    for r, p in runs.items():
        log = p.communicate()[0]
        assert p.returncode == 0, f"{r}: {log[-2000:]}"
        d = np.load(tmp / f"{r}.npz")
        out[r] = marks({k: d[k] for k in d.files})
        assert int(out[r]["pal"]) == (r == "pal")
    return out


def marks(d):
    """the probe's arrays with "settled", the frames from the settled title's
    fourth on, and "start", the frame unit 0 began on."""
    d["settled"] = np.arange(int(np.nonzero(d["intro"] != d["intro"][-1])[0].max()) + 5, len(d["intro"]))
    run = np.nonzero(d["wait"] == 0)[0]
    d["start"] = int(run[run > 60][0])
    return d


def words(a):
    return a.reshape(len(a), -1, 2).astype(int) @ np.array([1, 256])


def sprites(d, first, n):
    """(frames, n, 4): x, y, tile (name bit in), attribute."""
    o = d["oam"][:, first * 4:(first + n) * 4].reshape(-1, n, 4).astype(int)
    o[..., 2] |= (o[..., 3] & 1) << 8
    return o


def step_of(u):
    return u // TN.DUE


def picture(path, m):
    m.screenshot(str(path))
    im = np.array(Image.open(path).convert("RGB"))[FG.PICTURE_TOP:FG.PICTURE_TOP + 224, :256]
    return im.astype(int) >> 3


# --- the uploads ------------------------------------------------------------------------
def test_the_two_layers_and_the_stars_tiles_reach_vram(art):
    """Destination against source, byte for byte: the tile block (foreground,
    sky), BG1's map (priority on every cell: in front of the sun and moon),
    BG2's (none: behind them), the stars' tiles in their two places, the discs."""
    f = art["files"]
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(20)
        assert s.at("ES_O_FGT_TI_EOAM", "title") == O_TRAIN
        blob = f["fgt_title_chr.bin"]
        assert s.vram(s.at("ES_V_FGT_SCR_CHR", "title"), len(blob)) == blob
        bg1 = s.vram_words(s.at("ES_V_FGT_SCR_MAP", "title"), 896)
        assert bg1 == tuple(np.frombuffer((D.ASSETS / "fgt_ui_title_map.bin").read_bytes(), "<u2").tolist())
        assert all(w & 0x2000 for w in bg1)
        bg2 = s.vram_words(s.at("ES_V_FGT_PAN_MAP", "title"), 896)
        assert bg2 == tuple(int(w) for w in art["sky_map"]) and not any(w & 0x2000 for w in bg2)
        stars = TN.U.encode_tiles(art["stars"], 4)
        pan, (a0, n0, a1, _n1) = s.at("ES_V_FGT_PAN_CHR", "title"), TN.STAR_AT
        assert s.vram(pan + a0 * 16, n0 * 32) == stars[:n0 * 32]
        assert s.vram(pan + a1 * 16, len(stars) - n0 * 32) == stars[n0 * 32:]


# --- the colours and the cells, every frame ------------------------------------------------
@pytest.mark.parametrize("region", REGIONS)
def test_every_colour_and_star_is_what_the_evening_says_every_frame(loops, art, region):
    """From the settled title on, through the loop and into the next: CGRAM's
    evening words and the sky's 896 cells, read from the PPU, are at every
    frame exactly the state after some number of script entries, never ahead
    of what is due, only ever going forward, and never more than eight steps
    (a second) behind: while a train passes, its tiles have most of VBlank."""
    d = loops[region]
    cg, cells = words(d["cgram"]), words(d["map"])
    total = len(art["events"])
    where = sorted(art["start"])
    want_c = {i: w for i, w in art["start"].items()}
    want_m = [int(w) for w in art["sky_map"]]
    k, loop = 0, 0
    lag = 0
    first = int(d["settled"][0])
    for f in range(first, len(cg)):
        # (the probe reads the clock after this frame's tick: the entries that
        # tick staged go to the PPU in the next frame's VBlank)
        u = int(d["unit"][f])
        if f > first and u < int(d["unit"][f - 1]):
            loop += 1
        due = int(art["due"][step_of(u)]) + loop * total
        for _ in range(17):
            if all(cg[f][i] == want_c[i] for i in where) and all(cells[f][c] == want_m[c] for c in art["cells"]):
                break
            assert k < due, f"frame {f}, unit {u}: the picture is at no point of the script up to now (entry {k})"
            _s, w, v = art["events"][k % total]
            if w < TN.CELL0:
                want_c[w] = v
            else:
                want_m[art["cells"][w - TN.CELL0]] = v
            k += 1
        else:
            raise AssertionError(f"frame {f}: more than a VBlank's entries at once")
        back = int(art["due"][max(0, step_of(u) - 8)]) + loop * total if u >= 8 * TN.DUE else (loop - 1) * total
        assert k >= min(back, due), f"frame {f}, unit {u}: {due - k} entries behind"
        lag = max(lag, due - k)
        assert (cells[f] == np.array(want_m)).all(), f"frame {f}: a sky cell the stars do not own changed"
    assert loop == 1 and k > total, "the loop never came round"
    print(f"{region}: at most {lag} entries behind")


@pytest.mark.parametrize("t", [0.0, 5.0, 8.5, 12.0, 16.0, 20.0, 30.0, 46.0, 49.5, 53.0, 56.0, 61.0])
def test_the_script_is_the_way_between_the_four_times_of_day(art, t):
    """The script against the art itself (title_night.json's four palettes,
    mixed at t): every colour of the picture within one step of 31 of it at
    twelve moments, the four times of day exactly theirs, and no step of the
    script ever moves a channel of the picture by more than one."""
    ev = art["ev"]
    cg, _ = TN.state(art, int(t / TN.LOOP_S * TN.UNITS) // TN.DUE)
    want = ev.bg(t)
    for i in range(128):
        for sh in (0, 5, 10):
            assert abs(((cg[i] >> sh) & 31) - ((int(want[i]) >> sh) & 31)) <= 1, (t, i)
    now = dict(art["start"])
    for _s, w, v in art["events"]:
        if w < 128:
            assert all(abs(((v >> sh) & 31) - ((now[w] >> sh) & 31)) <= 1 for sh in (0, 5, 10)), (w, hex(now[w]), hex(v))
            now[w] = v
    # the logo's colours and the text's never move
    assert not any(1 <= w <= 9 for _s, w, _v in art["events"])


# --- the train ----------------------------------------------------------------------------
def film_seen(d, art):
    """per frame, the film frame on screen, read from OAM and the tiles in
    VRAM it points at (None: no train; -1: tiles that are no film frame)."""
    want = {}
    for i, r in enumerate(art["runs"]):
        t = TN.frame_tiles(art["bank"], r)
        want[TN.U.encode_tiles(np.array([t.get(at, np.zeros((8, 8), np.uint8)) for at in range(112 + 4)]), 4)] = i
    tr = sprites(d, O_TRAIN, TN.BLOCKS)
    used = [at for at in sorted(TN.places(art["blocks"]).values())]
    keep = np.zeros(116 * 32, bool)
    for at in used:
        keep[at * 32:at * 32 + 32] = True
    want = {bytes(np.frombuffer(k, np.uint8)[keep]): v for k, v in want.items()}
    out = []
    for f in range(len(tr)):
        if (tr[f, :, 1] == 240).all():
            out.append(None)
            continue
        assert [(int(x), int(y)) for x, y in tr[f, :, :2]] == art["blocks"], f"frame {f}: the train's sprites moved"
        buf = int(tr[f, 0, 2]) - 256
        assert buf in (0, TN.BUF_B)
        assert [int(t) - 256 - buf for t in tr[f, :, 2]] == [TN.block_tile(b) for b in range(TN.BLOCKS)]
        assert (tr[f, :, 3] & 0xFE == (3 << 4) | (3 << 1)).all()
        got = d["obj"][f][buf * 32:buf * 32 + 116 * 32][keep]
        out.append(want.get(bytes(got), -1))
    return out


@pytest.mark.parametrize("region", REGIONS)
def test_the_train_crosses_six_times_a_loop_one_way_and_then_the_other(loops, art, region):
    """Every frame of the loop, from OAM and OBJ VRAM: six passes and the next
    loop's first; each is the whole film, every film frame on screen for
    exactly two frames and whole (its tiles in VRAM are that film frame's, so
    no half-written buffer was ever shown); even passes run it forward (left
    to right, away), odd ones backward; each starts when its unit comes. The
    lamps' colour in CGRAM: only the leading end is on screen in a pass's
    first half and only the trailing end in its second, whichever way it
    runs, and wherever a lamp shows it is white in the first, red in the
    second; and a lamp does show at both ends."""
    d = loops[region]
    first = int(d["settled"][0])
    seen = film_seen(d, art)
    cg = words(d["cgram"])
    runs = []
    for f in range(first, len(seen)):
        v = seen[f]
        if v is None:
            continue
        assert v >= 0, f"frame {f}: the train's tiles are no frame of its film"
        if runs and runs[-1][-1][0] == f - 1:
            runs[-1].append((f, v))
        else:
            runs.append([(f, v)])
    assert len(runs) > TN.PASSES, [r[0][0] for r in runs]
    n = len(art["runs"])
    lit = {v for v in range(n) if (TN.train_picture(art, v) == 15).any()}
    assert set(range(2, 35)) <= lit and set(range(56, 88)) <= lit and not lit & set(range(46, 50)), sorted(lit)
    for k, r in enumerate(runs):
        order = list(range(n)) if k % TN.PASSES % 2 == 0 else list(range(n))[::-1]
        want = [v for v in order for _ in range(2)]
        got = [v for _f, v in r]
        assert got == want[:len(got)] and (len(got) == len(want) or k == len(runs) - 1), f"pass {k}: {got[:8]}..."
        u = int(d["unit"][r[0][0]])
        assert 0 <= u - TN.passes()[k % TN.PASSES] <= 6, f"pass {k} came on screen at unit {u}"
        for i, (f, v) in enumerate(r):
            if v in lit:
                w = int(cg[f][TN.C_TRAIN + 15])
                red, green, blue = w & 31, (w >> 5) & 31, w >> 10
                assert red >= 28 and (min(green, blue) >= 24 if i < n else max(green, blue) <= 10), (k, i, v, hex(w))


def go_to(s, unit):
    """advance to a unit of the evening (the settled title)."""
    tie = s.at("ES_FGT_TIE", "title")
    for _ in range(4000):
        if s.m.read_u16(D.W, tie) == 0 and s.m.read_u16(D.W, tie + 2) == unit:
            return
        s.m.advance(1)
    raise AssertionError(f"unit {unit} never came")


def test_the_roof_runs_on_to_the_edge_of_the_picture(tmp_path):
    """Screenshots alone, nothing of the generator's: the picture with a train
    that fills the line against the same place with none, both ways round. In
    columns 0..60 the highest line that changed is the roof, and it only ever
    falls from the left edge: never a flat run (a film cut off at the top was
    one 40 columns long, and nobody's test saw it)."""
    with Session() as s:
        s.g.pass_intro()
        for k in (0, 1):                        # one way, then the other
            at = TN.passes()[k]
            go_to(s, at - 6)
            bare = picture(tmp_path / f"bare{k}.png", s.m)
            go_to(s, at + 96 + 12 * k)          # (the middle of a pass: the body, end to end)
            full = picture(tmp_path / f"full{k}.png", s.m)
            new = np.abs(full - bare).sum(-1) > 7   # (in that time the sky moves by 4 at most, the train by 11 at least)
            top = [int(np.nonzero(new[30:112, x])[0][0]) + 30 for x in range(61)]
            assert all(b >= a for a, b in zip(top, top[1:])), f"pass {k}: {top}"
            flat = max(sum(t == v for t in top) for v in set(top))
            assert flat <= 9, f"pass {k}: the roof is flat for {flat} columns: {top}"
            assert top[0] <= top[20] - 3 and top[20] <= top[40] - 3 and top[40] <= top[60] - 3, (k, top)


def test_the_film_is_the_rendered_train_and_leaves_the_car_and_the_logo_alone(art):
    """The film (what the VRAM test above holds the ROM to) against its own
    source and its occluders: every frame's outline is the source strip's,
    pixel for pixel; and no opaque pixel of any frame is on a pixel of the
    logo (drawn here by logo.py) or of the car (its rendered matte, the pixels
    it wholly covers)."""
    m = art["ev"].meta["train"]
    src, _ = TN.U.load_indexed(TN.SRC / "title_train.png", 256, m["h"] * m["frames"])
    src = src.reshape(m["frames"], m["h"], 256)
    touched = logo.draw(np.zeros((224, 256, 3), np.uint8), top=7)
    matte = np.asarray(Image.open(SUPERFORGE / "art/fgt/ui/renders/title_render_carmask.png").convert("L")) > 250
    ever = np.zeros((224, 256), bool)
    for f in range(m["frames"]):
        t = TN.train_picture(art, f)
        assert ((t > 0)[m["y"]:m["y"] + m["h"]] == (src[f] > 0)).all(), f"film frame {f}: another outline"
        ever |= t > 0
    assert not (ever & touched).any(), "the train covers the logo"
    assert not (ever & matte).any(), "the train covers the car"
    # and it does pass behind both: its box spans them
    # and the logo test is not idle: the train runs behind the logo's bars
    # (pixels of it with train on either side of them on their line). The
    # line itself clears the car's roof.
    between = sum(int(touched[y, np.nonzero(ever[y])[0].min():np.nonzero(ever[y])[0].max()].sum())
                  for y in range(224) if ever[y].any())
    assert between >= 40, f"the train never passes behind the logo ({between})"


# --- the whole picture ---------------------------------------------------------------------
# (unit, what): the moments a player would remember
MOMENTS = [(120, "sunset"), (264, "the train away, over the sun"), (700, "dusk"), (880, "the train in, at dusk"),
           (1500, "night, the train under the stars"), (2110, "the moon and the train coming in"),
           (2600, "the moon high"), (2960, "dawn"), (3340, "the last train"), (3660, "the sun nearly home")]


def effects_mask(d_oam):
    """where fgt_title's own sprites (glow, glints, sweep) and the prompt are."""
    m = np.zeros((224, 256), bool)
    m[160:184, 72:184] = True                   # PRESS START and its glow
    for i in range(58):
        x, y, _t, _a = d_oam[i * 4:i * 4 + 4]
        if y < 224:
            m[y:y + 32, x:min(256, x + 32)] = True
    return m


def off_by(art, img, u, film, where):
    """pixels of `where` in a capture that are not the evening's at unit u.
    The capture shows what the PPU was given in the VBlank before: the sun and
    the moon where they were a unit earlier, or here; and the script may still
    owe its last step or two. Nothing else is allowed for."""
    return min(int((np.abs(TN.screen(art, v, film, step) - img).max(-1) > 0)[where].sum())
               for v in {u, max(0, u - 1)} for step in range(max(0, u // TN.DUE - 2), u // TN.DUE + 1))


def test_the_screen_is_the_evening_and_the_same_a_loop_later(art, tmp_path):
    """Real screenshots at ten moments of a loop, and at the first three again
    a loop later. Each is the reference picture of that moment (both layers,
    the sun and moon between them, the stars, the train's film frame that is
    on screen), pixel for pixel outside the prompt and the effects' sprites;
    and the picture a loop later is the same picture."""
    shots = {}
    with Session() as s:
        tie = s.at("ES_FGT_TIE", "title")

        def unit():
            return s.m.read_u16(D.W, tie + 2)
        s.g.pass_intro()
        while s.m.read_u16(D.W, tie):
            s.m.advance(1)
        for lap, moments in ((0, MOMENTS), (1, MOMENTS[:3])):
            for u, what in moments:
                for _ in range(4000):
                    if unit() == u:
                        break
                    s.m.advance(1)
                assert unit() == u
                oam = bytes(s.m.read_bytes(D.O, 0, 544))
                fr = s.m.read_bytes(D.V, (s.at("ES_V_FGT_TI_CHR", "title") + 256 * 16) * 2, 8192)
                d = dict(oam=np.frombuffer(oam, np.uint8)[None], obj=np.frombuffer(bytes(fr), np.uint8)[None])
                film = film_seen(d, art)[0]
                img = picture(tmp_path / f"u{u}_{lap}.png", s.m)
                shots[(lap, u)] = (img, effects_mask(oam))
                bad = off_by(art, img, u, film, ~effects_mask(oam))
                assert bad == 0, f"{what} (unit {u}, film {film}): {bad} pixels are not the evening's"
                assert film != -1
    for u, what in MOMENTS[:3]:
        a, b = shots[(0, u)], shots[(1, u)]
        ok = ~(a[1] | b[1])
        assert (a[0] == b[0])[ok].all(), f"{what}: the picture a loop later is another picture"


def test_a_sweep_leaves_the_moon_whole(art, tmp_path):
    """While the logo's light sweeps with the moon up, the sweep's windows
    hide every sprite outside its bands but not the moon: in screenshots all
    through such a sweep the moon's pixels are the reference's."""
    with Session() as s:
        tie = s.at("ES_FGT_TIE", "title")
        s.g.pass_intro()
        seen = 0
        for _ in range(4000):
            u = s.m.read_u16(D.W, tie + 2)
            up = s.m.read_u16(D.W, tie + 18) < (150 << 8) and s.m.read_u16(D.W, tie) == 0
            if up and u > 1700 and s.m.read_u16(D.W, tie + 40):            # EV_TMW: a sweep
                x, y = TN.mover_at(art, u, 1)
                img = picture(tmp_path / "m.png", s.m)
                box = np.zeros((224, 256), bool)
                box[y:y + 32, x:x + 32] = TN.discs()[0] > 0
                box &= np.roll(box, 1, axis=0)          # (its place, and a pixel higher)
                bad = off_by(art, img, u, None, box)
                assert bad == 0, f"unit {u}: {bad} of the moon's pixels are gone"
                seen += 1
                if seen > 40:
                    break
                s.m.advance(4)
            else:
                s.m.advance(1)
        assert seen > 40, "no sweep came with the moon up"


@pytest.mark.parametrize("region", REGIONS)
def test_the_moon_leaves_nothing_behind_when_it_goes(loops, region):
    """Real screenshots of the moon's last frame and of one without it: the
    disc had the colour of the sky it covers before it was taken away. (The
    sky there is dithered and the disc is not, so it is their colour that is
    compared, seen as a whole and in patches of 6x6, and not the pixels. It
    once ended as a blank disc of another shade, and stayed a second.)"""
    d = loops[region]
    up = d["oam"][:, O_MOON * 4 + 1] < 224
    shot = {int(f): im.astype(int) for f, im in zip(d["shot_at"], d["shot"])}
    last = [f for f in shot if f + 1 in shot and up[f] and not up[f + 1]]
    assert len(last) == 1, "the moon did not go while the probe watched"
    f = last[0]
    x, y = int(d["oam"][f, O_MOON * 4]), int(d["oam"][f, O_MOON * 4 + 1])
    a, b = shot[f][y:y + 32, x:x + 32], shot[f + 1][y:y + 32, x:x + 32]
    disc = TN.discs()[0] > 0
    assert (a != b).any(-1)[disc].mean() > 0.2 and not (a != b).any(-1)[~disc].any(), "that is not the moon going"
    whole = np.abs(a[disc].mean(0) - b[disc].mean(0)).max()
    patch = max(np.abs(a[j:j + 6, i:i + 6].mean((0, 1)) - b[j:j + 6, i:i + 6].mean((0, 1))).max()
                for j in range(4, 23, 6) for i in range(3, 20, 6) if disc[j:j + 6, i:i + 6].all())
    print(f"{region}: the moon goes {whole:.1f} of 255 off the sky, {patch:.1f} in its worst patch")
    assert whole <= 5 and patch <= 16, f"a disc {whole:.1f} of 255 off the sky was still there"


def test_the_code_at_any_moment_of_a_sweep_with_a_train_due(art, tmp_path):
    """The code landing in a running sweep, a train due: the sweep starts
    again later, and this one must END, or its light stands on the letters and
    its windows cut the train off. First once for real: the code by the pad
    in the middle of a sweep, and the train that follows whole on the screen.
    Then in every one of a sweep's frames: the sweep set to that frame, the
    code landed, and its sprites and windows gone (OAM; TMW as VBlank writes
    it) two frames later."""
    with Session() as s:
        tie, ti, codei = s.at("ES_FGT_TIE", "title"), s.at("ES_FGT_TI", "title"), s.at("US_CODEI", "title")
        put = lambda at, v: s.m.write_bytes(D.W, at, int(v).to_bytes(2, "little"))  # noqa: E731
        shine = lambda: any(o["y"] < 224 for o in s.oam()[10:58])                   # noqa: E731
        s.g.pass_intro()
        at = TN.passes()[0]
        go_to(s, at - 112)                      # (a sweep may start: no train for 108)
        put(ti + 8, s.m.read_u16(D.W, ti) + 1)
        s.m.advance(12)
        presses = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]
        assert shine() and s.m.read_u16(D.W, tie + 40)
        for p in presses:
            s.m.advance(1, pad1={p: True})
            s.m.advance(3)
        assert s.u8("US_CODE") == 1, "the code did not land"
        assert not shine() and not s.m.read_u16(D.W, tie + 40)
        for u in (at + 30, at + 96, at + 150):
            go_to(s, u)
            oam = bytes(s.m.read_bytes(D.O, 0, 544))
            fr = bytes(s.m.read_bytes(D.V, (s.at("ES_V_FGT_TI_CHR", "title") + 256 * 16) * 2, 8192))
            film = film_seen(dict(oam=np.frombuffer(oam, np.uint8)[None], obj=np.frombuffer(fr, np.uint8)[None]), art)[0]
            img = picture(tmp_path / f"code{u}.png", s.m)
            where = (TN.train_picture(art, film) > 0) & ~effects_mask(oam)
            assert where.sum() > 300
            bad = off_by(art, img, u, film, where)
            assert bad == 0, f"unit {u}: {bad} of the train's pixels are cut off"
        # the owed sweep comes once the train has gone
        for _ in range(150):
            if shine():
                break
            s.m.advance(1)
        assert shine(), "the code's sweep never came"
        # every frame of a sweep, a train due in 40 units
        n = int(re.search(r"^FGTI_SWEEP = (\d+)", (D.ASSETS / "fgt_title_fx.inc").read_text(), re.M)[1])
        for k in range(1, n + 2):               # (frame 0 is where a sweep is refused anyway)
            put(tie + 2, TN.passes()[1] - 40)
            put(ti + 22, 0)                     # TI_HOLD: this cycle's sweep is on...
            put(ti + 24, 0)
            put(ti + 8, s.m.read_u16(D.W, ti) + 1 - k)          # ...and at its frame k
            if k < n:
                put(tie + 40, 16)
                s.m.advance(1)
                assert s.m.read_u16(D.W, tie + 40), k
            put(codei, len(presses) - 1)
            s.m.advance(1, pad1={"r": True})
            s.m.advance(3)
            assert s.m.read_u16(D.W, ti + 24), f"frame {k}: the code did not land"
            assert not shine() and not s.m.read_u16(D.W, tie + 40), f"frame {k} of a sweep: it stands still"


# --- time -------------------------------------------------------------------------------------
@pytest.mark.parametrize("region", REGIONS)
def test_the_evening_keeps_the_songs_time(loops, region):
    """The S-DSP's key-ons, every frame: the notes of the 20 s from unit 0
    come again a loop of the EVENING later (within a frame), so picture and
    song go round together; and the two bars before unit 0 do not (they are
    the song's lead-in: unit 0 is the loop's first beat, not later)."""
    d = loops[region]
    fps = 50.0 if region == "pal" else 60.0988
    u = d["unit"].astype(int)
    start = d["start"]
    turn = int(np.nonzero(np.diff(u[start:]) < 0)[0][0]) + start + 1
    want = TN.PAL_FRAMES if region == "pal" else TN.UNITS
    assert abs((turn - start) - want) <= 1, f"a loop took {turn - start} frames"
    env = d["env"].astype(int)
    on = np.diff(env, axis=0, prepend=env[:1]) >= 24

    def again(a, n):
        hits = total = 0
        for f, v in zip(*np.nonzero(on[a:a + n])):
            total += 1
            g = a + f + (turn - start)
            hits += bool(on[g - 1:g + 2, v].any())
        return hits / max(total, 1), total
    n = len(on) - turn - 2
    share, count = again(start, min(n, int(9 * fps)))
    assert count > 40 and share > 0.9, f"{share:.2f} of {count} notes come again"
    lead, count = again(start - int(2.4 * fps), int(2.0 * fps))
    assert count > 5 and lead < 0.75, f"{lead:.2f} of the lead-in's {count} notes come again: unit 0 is late"


@pytest.mark.parametrize("region", REGIONS)
def test_no_title_frame_is_missed_or_dear_through_a_whole_loop(loops, region):
    """The frame-cost stamp: from the settled title through the loop and on,
    the main loop finished once in every frame, within 40 lines of VBlank's
    start (the title's guard since round 4)."""
    d = loops[region]
    late = (d["load"].astype(int) - 225) % LINES[region]
    k = d["settled"]
    assert (d["stamped"][k] == 1).all(), "a title frame was missed"
    assert late[k].max() <= 40, f"a settled title frame took {late[k].max()} lines (frame {k[late[k].argmax()]})"


@pytest.mark.parametrize("region", REGIONS)
def test_no_line_ever_holds_more_sprites_than_the_ppu_draws(loops, region):
    """OAM, every frame from power-on's title: no line has more than 32
    sprites or 34 slivers of 8 px, so the PPU drops nothing; and a sweep of
    the logo and the train are never on screen together."""
    d = loops[region]
    k = d["settled"]
    o = d["oam"][k].astype(int)
    e = o[:, :512].reshape(len(o), 128, 4)
    size = np.stack([(o[:, 512 + i // 4] >> ((i % 4) * 2 + 1)) & 1 for i in range(128)], 1)
    high = np.where(size == 1, 32, 16)
    slivers, count = np.zeros((len(o), 256), int), np.zeros((len(o), 256), int)
    rows = np.arange(len(o))
    for i in range(128):
        for dy in range(32):
            on = dy < high[:, i]
            y = (e[:, i, 1] + dy) % 256
            np.add.at(slivers, (rows[on], y[on]), high[on, i] // 8)
            np.add.at(count, (rows[on], y[on]), 1)
    assert slivers[:, :224].max() <= 34 and count[:, :224].max() <= 32, (slivers[:, :224].max(), count[:, :224].max())
    sweep, train = (e[:, 10:58, 1] != 240).any(1), (e[:, O_TRAIN:O_TRAIN + TN.BLOCKS, 1] != 240).any(1)
    assert sweep.any() and train.any() and not (sweep & train).any()


# --- the way back in -----------------------------------------------------------------------------
def test_back_from_the_menu_the_evening_starts_with_the_song(art, tmp_path):
    """DRIVERS' exit window back to the title: no intro; the settled sunset,
    the sun in its place, on the first lit frame; and the clock starts when
    the song, loaded again, reaches its loop."""
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(700)                        # into dusk
        s.g.tap("start", settle=1)
        for _ in range(600):
            if s.g.scene() == D.SCENE_MENU:
                break
            s.m.advance(1)
        s.m.advance(200)
        s.g.tap("b", settle=40)
        s.g.tap("a", settle=1)
        for _ in range(900):
            if s.g.scene() == D.SCENE_TITLE:
                break
            s.m.advance(1)
        assert s.g.scene() == D.SCENE_TITLE
        tie = s.at("ES_FGT_TIE", "title")
        s.m.advance(60)
        assert s.g.intro_frame() == s.g.intro_frames(), "the intro played again"
        assert s.m.read_u16(D.W, tie + 2) == 0
        oam = bytes(s.m.read_bytes(D.O, 0, 544))
        img = picture(tmp_path / "back.png", s.m)
        bad = (np.abs(TN.screen(art, 0) - img).max(-1) > 0)[~effects_mask(oam)]
        assert bad.sum() == 0, f"{bad.sum()} pixels are not the sunset's"
        for _ in range(500):
            if s.m.read_u16(D.W, tie + 2) > 0:
                break
            s.m.advance(1)
        assert s.m.read_u16(D.W, tie + 2) > 0, "the evening never started"


# --- the way out ----------------------------------------------------------------------------------
def test_start_while_a_train_passes_leaves_it_moving_and_nothing_behind(art, tmp_path):
    """START with a train in the middle of the picture. Every frame until the
    screen is black the film goes on, a film frame every two frames, whole,
    and no frame is missed or dear. Then DRIVERS: not one sprite of the
    evening's, and the page's picture is, pixel for pixel, the one START
    brings up with no train about."""
    pages = []
    with Session() as s:
        tie, load = s.at("ES_FGT_TIE", "title"), s.at("US_LOAD_V")
        ctl = s.at("ES_SM_CTL")
        s.g.pass_intro()
        for train in (True, False):
            if train:
                go_to(s, TN.passes()[0] + 40)
            seen, dear, w0 = [], [], s.m.writes(D.W, load)
            s.m.advance(1, pad1={"start": True})
            for f in range(200):
                if s.g.scene() != D.SCENE_TITLE or s.m.read_byte(D.W, ctl + 2) != 1:
                    break
                if train:
                    oam = np.frombuffer(bytes(s.m.read_bytes(D.O, 0, 544)), np.uint8)[None]
                    obj = np.frombuffer(bytes(s.m.read_bytes(D.V, (s.at("ES_V_FGT_TI_CHR", "title") + 256 * 16) * 2, 8192)), np.uint8)[None]
                    seen.append(film_seen(dict(oam=oam, obj=obj), art)[0])
                s.m.advance(1)
                dear.append((s.m.read_u16(D.W, load) - 225) % 262)
            assert len(dear) > 45, "the title went at once"
            assert s.m.writes(D.W, load) - w0 >= len(dear) and max(dear) <= 60, (max(dear), len(dear))
            print(f"{'train' if train else 'no train'}: {len(dear)} frames, at most {max(dear)} lines")
            if train:
                on = [v for v in seen if v is not None]
                assert len(on) > 45 and -1 not in on and None not in seen[:len(on)], seen
                assert all(b - a in (0, 1) for a, b in zip(on, on[1:])) and on[-1] - on[0] >= (len(on) - 2) // 2, on
            for _ in range(600):
                if s.g.scene() == D.SCENE_MENU:
                    break
                s.m.advance(1)
            s.m.advance(120)
            o = s.oam()
            assert not [i for i in range(O_TRAIN, O_MOON + 4) if o[i]["y"] < 224], "a sprite of the evening's is on the page"
            pages.append(picture(tmp_path / f"page{train}.png", s.m))
            if train:
                s.g.tap("b", settle=40)
                s.g.tap("a", settle=1)
                for _ in range(900):
                    if s.g.scene() == D.SCENE_TITLE and s.m.read_byte(D.W, ctl + 2) == 0:
                        break
                    s.m.advance(1)
                s.m.advance(20)
                assert s.m.read_u16(D.W, tie + 2) < 100
    assert (pages[0] == pages[1]).all(), f"{(pages[0] != pages[1]).any(-1).sum()} pixels of the page are not its own"
