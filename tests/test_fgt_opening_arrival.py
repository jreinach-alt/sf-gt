"""runtime: ~6 min a console - lockstep. The film's end becomes the title.

SUPERFORGE GT's opening, beats 123 to 128 (docs/fgt/opening_spec.md §3, the
arrival): the film's last picture turns into the live title picture without a
pixel moving, the bars open, a beam uncovers the logo, the logo is whole and
the light hits on beat 126. EVERY display frame of it is captured, whole
screens, and judged by judge(); the controls run the same judge on a run with
one black frame, and on one that is a frame early.

The film is FGT_OPENING_PACK's, or one made here: the full length, any
pictures, its last ones the title's own picture without its logo
(art/fgt/ui/src/title_bare.png), as the real film's are.
"""
import os
import shutil
import subprocess
import sys

import pytest

from test_fgt_opening import (ASSETS, CLEAN_T, M, REGION, ROM, SUPERFORGE, TITLE, W, Image, K, Run, TN, V,  # noqa: F401
                              _title_frames, built, frame, letterboxed, lit, np, title_effects)
import arrival_fx as A

SRC = SUPERFORGE / "art/fgt/ui/src"
SHUT, WIDE, END, REC = A.schedule(REGION)       # the bars' first frame, the beam's, beat 126
STILL = {"ntsc": 21, "pal": 17}                 # pictures the film stands still for
# presses: the film's last picture, the title's tiles going up, the change, the bars, the beam, the last frame that is
# still the opening's; and from the one before beat 126 on, which the title reads: its own START
CUT = [frame(124), frame(124) + 2, frame(124) + 4, SHUT + 1, (SHUT + WIDE) // 2, WIDE + 1, (WIDE + END) // 2, END - 2]
AFTER = [END - 1, END, END + 1, END + 4, END + 14]


def still_record(seq):
    """title_bare.png's window, exact, as a film record."""
    w = A.words(np.asarray(Image.open(SRC / "title_bare.png").convert("RGB")))[40:184, 16:240]
    cols = np.unique(w[w != 0])
    assert len(cols) <= 255
    pal = np.zeros(256, "<u2")
    pal[0], pal[1:1 + len(cols)] = seq, cols
    idx = np.where(w == 0, 0, np.searchsorted(cols, w) + 1)     # (index 0 is black on the screen, whatever its word)
    return V.pack_tiles(idx.astype(np.uint8)) + pal.tobytes()


@pytest.fixture(scope="module")
def film(built, tmp_path_factory):
    d = tmp_path_factory.mktemp("arrival")
    shutil.copy(ROM, d / "gt.sfc")
    base = os.environ.get("FGT_OPENING_PACK")
    if base:
        os.symlink(base + ".msu", d / "gt.msu")
        os.symlink(base + "-1.pcm", d / "gt-1.pcm")
        return d / "gt.sfc"
    K.synthetic(d / "gt.sfc", 12)
    few, at, out = V.read_file(d / "gt.msu"), V.P1_BYTES + V.P2_BYTES, {}
    for g in ("ntsc", "pal"):
        n = V.frames_for(K.PICTURES * 2 / K.HZ["ntsc"], K.HZ[g]) if g == "pal" else K.PICTURES
        x = [few[g][0]] + [few[g][1 + k % (len(few[g]) - 1)] for k in range(n - 1 - STILL[g])]
        out[g] = [r[:at] + k.to_bytes(2, "little") + r[at + 2:] for k, r in enumerate(x)]
        out[g] += [still_record(k) for k in range(len(x), n)]
    V.write_file(d / "gt.msu", out["ntsc"], out["pal"])
    return d / "gt.sfc"


def watch(rom, tmp, plant=None):
    """{display frame: the whole screen, 5-bit colour}, beats 123 to 128, every
    one; and the title's effect frame and the evening's unit where it is on."""
    out, on = {}, {}
    with Run(rom, tmp) as r:
        r.beat0().to(frame(123))
        while r.now() <= frame(128):
            f = r.now()
            assert f not in out
            if plant:
                plant(r, f)
            if r.scene() == TITLE and f >= END:         # (its scene id is there a frame before its picture)
                on[f] = r.u16("ES_FGT_TI", "title"), r.u16("ES_FGT_TIE", "title", 2)
            out[f] = r.shot().astype(int) >> 3
        assert not r.muted()
    assert sorted(out) == list(range(frame(123), frame(128) + 1)), "a display frame was not captured"
    return out, on


def core_of(f):
    return REC[f - SHUT][2]


def judge(out, on, recs, title):
    """what is wrong with a run: [(display frame, what)]."""
    data, effects = title
    bad = []

    def say(f, what, wrong):
        ys, xs = np.nonzero(wrong)
        if len(ys):
            bad.append((f, f"{what}: {len(ys)} pixels, x {xs.min()}..{xs.max()} y {ys.min()}..{ys.max()}"))
    bare = out[WIDE]                                    # open, before the beam is on the screen
    art = np.asarray(Image.open(SRC / "title_bare.png").convert("RGB")).astype(int) >> 3
    say(WIDE, "not the title's picture", np.abs(bare - art).sum(2) > 8)
    say(WIDE, "not the title's picture, in the film's window",
        np.pad((bare != art).any(2)[40:184, 16:240], ((40, 40), (16, 16))))
    y, x = np.mgrid[0:224, 0:256]
    want = TN.screen(data, 0).astype(int)
    ink = np.asarray(Image.open(SRC / "title.png"))
    ink = (ink >= 4) & (ink < 10)                       # the six colours that cool with the flash
    logo = (art != want).any(2) & (y < A.LROWS * 8)
    assert logo.sum() > 3000
    sun = (x >= 212) & (y >= 76) & (y < 116)
    box = (40, 16)
    for f in sorted(out):
        a = out[f]
        if f < SHUT:                                    # the film, then the same picture as the title's
            k = min((f - frame(K.LOGO_BEATS)) // 2, len(recs) - 1)
            say(f, f"not film picture {k}", (a != letterboxed(recs[k]).astype(int) >> 3).any(2))
        elif f <= WIDE:                                 # the bars only ever open
            top, side = REC[f - SHUT][:2]
            if top > box[0] or side > box[1]:
                bad.append((f, "the bars close"))
            box = top, side
            seen = (y >= top) & (y < 224 - top) & (x >= side) & (x < 256 - side)
            say(f, "the bars' picture", (a != bare * seen[..., None]).any(2))
        elif f < END:                                   # how far left of the beam's core
            d = core_of(f) - (y >> 1) - x
            say(f, "changed ahead of the beam", (a != bare).any(2) & (d < -A.REACH))
            say(f, "changed behind the beam", (a != bare).any(2) & (d > A.REACH) & ~logo & ~sun)
            say(f, "no logo behind the beam", (a == bare).all(2) & (d > 0) & logo & (bare.sum(2) < 60))
            if f >= END - 1:
                say(f, "the logo is not all there", (a == bare).all(2) & logo)
        else:
            t, u = on.get(f, (None, None))
            k = f - END
            v = A.FLASH[k] if k < len(A.FLASH) else 0
            w = TN.screen(data, u or 0).astype(int)
            hot = w + np.round((A.HOT - w) * A.hot_of(v)) if v else w
            w = np.minimum(31, np.where(ink[..., None], hot, w) + v)
            # (colour math leaves sprites of OBJ palettes 0..3 alone, and the evening's sun is one)
            w = np.where(sun[..., None] & (a == TN.screen(data, u or 0)), a, w)
            mask = np.zeros(a.shape[:2], bool)
            mask[156:186, 56:200] = True                # PRESS START and its glow
            for e in (t, (t or 0) + 1):                 # the title's own effects, by its effect frame
                mask |= effects.get(e, mask)
            say(f, f"beat 126 + {k}: not the title's whole picture", (np.abs(a - w).max(2) > 1) & ~mask)
            if k < 38 and not (a[164:180, 80:172].max(2) > 24).sum() > 100:
                bad.append((f, "no PRESS START"))
    return bad


@pytest.fixture(scope="module")
def recs(film):
    return V.read_file(film.with_suffix(".msu"))[REGION]


def test_every_frame_from_the_film_to_the_title(film, recs, tmp_path, title_effects):
    out, on = watch(film, tmp_path)
    assert END in on, "the title is not the running scene on beat 126"
    bad = judge(out, on, recs, title_effects)
    assert not bad, bad[:8]


def test_a_black_frame_is_seen(film, recs, tmp_path, title_effects):
    """the control: one display frame's brightness 0."""
    at = SHUT - 2

    def plant(r, f):
        if f == at - 1:                                 # the shadow the next VBlank commits
            r.m.write_byte(W, (r.at("ES_SM_NMI") & 0x1FFFF) + 1, 0)
        if f == at:
            r.m.write_byte(W, (r.at("ES_SM_NMI") & 0x1FFFF) + 1, 15)
    bad = judge(*watch(film, tmp_path, plant), recs, title_effects)
    assert {f for f, _ in bad} == {at}, bad[:8]


def test_a_logo_a_frame_early_is_seen(film, recs, tmp_path, title_effects):
    """the control: the arrival's clock one frame fast from the beam on."""
    def plant(r, f):
        if f == WIDE + 2:
            t = r.u16("US_OT0", "opening") - 1 & 0xFFFF
            r.m.write_bytes(W, r.at("US_OT0", "opening") & 0x1FFFF, t.to_bytes(2, "little"))
    bad = judge(*watch(film, tmp_path, plant), recs, title_effects)
    early = [f for f, what in bad if "ahead of the beam" in what]
    assert len(early) >= 4 and any(f == END - 1 for f, _ in bad), bad[:8]


def settled(r):
    """what the title stands on, at its clean frame: VRAM but for what only the
    power-on intro and the arrival use, CGRAM but for OBJ palettes 4..7 (theirs),
    the screen."""
    while r.u16("ES_FGT_TI", "title") != CLEAN_T:
        r.m.advance(1)
    v = r.m.read_region(M.SnesVideoRam)
    c = r.m.read_region(M.SnesCgRam)
    use = [(0x0000, 0x1000), (0x2000, 0x5800), (0x6000, 0x6400), (0x6A00, 0x6B40), (0x7000, 0x7300), (0x7400, 0x8000)]
    return [v[a * 2:b * 2] for a, b in use], c[:384], r.u16("ES_FGT_TIE", "title", 2), r.shot()


def test_the_title_it_leaves_is_a_skips(film, tmp_path):
    """The same memory and the same screen as a press leaves."""
    got = []
    for skip in (False, True):
        with Run(film, tmp_path) as r:
            r.beat0().to(frame(12) if skip else END)
            if skip:
                r.m.advance(1, pad1={"start": True})
            while not (r.scene() == TITLE and r.phase() == 0):
                r.m.advance(1)
            got.append(settled(r))
    (va, ca, _, _), (vb, cb, _, _) = got
    for k, (a, b) in enumerate(zip(va, vb)):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        assert not d, f"VRAM region {k}: {len(d)} bytes differ, from {d[0]:#x}"
    assert ca == cb, "the colours differ"


def test_the_evening_after_it_is_a_skips(film, tmp_path):
    """The song's clock runs the evening on both paths, so at the same display
    frame the sky's colours and cells, the stars, the sun, the moon and the
    train (tiles, colours, sprites) are the same after the arrival as after a
    press on beat 122, all the way round the loop: every 97 frames of it."""
    got = []
    for skip in (False, True):
        with Run(film, tmp_path) as r:
            r.beat0().to(frame(122) if skip else END)
            if skip:
                r.m.advance(1, pad1={"start": True})
            r.to(END + 60)
            o = r.at("ES_O_FGT_TI_EOAM", "title")
            trace = []
            while r.now() < END + 60 + 97 * 34:
                r.m.advance(97)
                v, c = r.m.read_region(M.SnesVideoRam), r.m.read_region(M.SnesCgRam)
                oam = r.m.read_region(M.SnesSpriteRam)[o * 4:(o + 34) * 4]
                # (the tiles its sprites on the screen show, 16x16 each: a buffer nobody shows may hold anything)
                tiles = [oam[i + 2] + t for i in range(0, len(oam), 4) if oam[i + 1] < 224 for t in (0, 1, 16, 17)]
                shown = b"".join(v[0x2000 + t * 32:0x2020 + t * 32] for t in tiles)
                trace.append((r.u16("ES_FGT_TIE", "title", 2), shown, v[0x4000:0xB000], v[0xC000:0xC800],
                              v[0xD400:0xD680], v[0xE800:0xF700], c[:256], c[0x120:0x140], c[0x160:0x180],
                              oam))
            assert not r.muted()
            got.append(trace)
    assert len({t[0] for t in got[0]}) > 30, "the evening's clock stands still"
    assert len({t[9] for t in got[0]}) > 5, "nothing crossed the sky"
    for a, b in zip(*got):
        assert a[0] == b[0], ("the clocks differ", a[0], b[0])
        d = [k for k in range(1, len(a)) if a[k] != b[k]]
        assert not d, f"unit {a[0]}: parts {d} differ"


@pytest.mark.parametrize("at", CUT + AFTER, ids=lambda f: f"beat126{f - END:+d}")
def test_a_press_in_the_arrival_goes_to_the_settled_title(film, tmp_path, at):
    """At once, before beat 126; from it on a press is the title's own START."""
    with Run(film, tmp_path) as r:
        r.beat0().to(at)
        r.m.advance(1, pad1={"start": True})
        if at in AFTER:
            for _ in range(200):
                if r.scene() == 1:
                    return
                r.m.advance(1)
            raise AssertionError("START on the title did not leave it")
        for _ in range(12):
            if r.scene() == TITLE and r.phase() == 0:
                break
            r.m.advance(1)
        else:
            raise AssertionError("no title 12 frames after the press")
        _, _, u, a = settled(r)
        # (the clock is read a frame ahead of the picture: the sun may have been about to move)
        data = TN.build(ASSETS)
        bad = min(int(((a.astype(int) >> 3) != TN.screen(data, v)).any(2).sum()) for v in (u, u - 1))
        assert not bad, f"{bad} pixels differ from the title picture"
        assert r.scene() == TITLE and not r.muted()


def test_a_film_that_does_not_stand_is_cut_to_the_title(film, tmp_path):
    """The stream stopped short of its last picture (a cartridge that lost it):
    none of the arrival, the title on beat 126 all the same."""
    with Run(film, tmp_path) as r:
        r.beat0().to(frame(123))
        r.m.write_bytes(W, r.at("ES_FV2_STATE", "opening") & 0x1FFFF, (1).to_bytes(2, "little"))
        r.to(END - 4)
        a = r.shot()
        assert not lit(a)[:40].any() and lit(a)[60:180].any(), "the bars moved"
        r.to(END + 1)
        assert r.scene() == TITLE and lit(r.shot())[:40].any()


def test_an_arrival_that_loses_its_copies_is_cut_to_the_title(film, tmp_path):
    """The copying stopped just after the bars began to open: the picture stays,
    no beam and no half-made logo, and the settled title is up within three
    frames of beat 126."""
    with Run(film, tmp_path) as r:
        r.beat0().to(SHUT + 2)
        r.m.write_bytes(W, r.at("ES_FV2_STATE", "opening") & 0x1FFFF, (1).to_bytes(2, "little"))
        r.to(WIDE + 1)
        a = r.shot()
        assert lit(a)[:8].any() and lit(a)[216:].any(), "the bars did not open"
        r.to(END - 1)
        assert (r.shot() == a).all(), "the picture changed"
        r.to(END + 3)
        assert r.scene() == TITLE and lit(r.shot())[:40].any()
        _, _, u, b = settled(r)
        data = TN.build(ASSETS)
        bad = min(int(((b.astype(int) >> 3) != TN.screen(data, v)).any(2).sum()) for v in (u, u - 1))
        assert not bad, f"{bad} pixels differ from the title picture"


@pytest.mark.skipif(REGION == "pal", reason="this is the PAL half")
@pytest.mark.parametrize("test", [
    "test_every_frame_from_the_film_to_the_title", "test_a_black_frame_is_seen",
    "test_a_logo_a_frame_early_is_seen", "test_the_title_it_leaves_is_a_skips",
    "test_the_evening_after_it_is_a_skips",
    "test_a_press_in_the_arrival_goes_to_the_settled_title",
    "test_a_film_that_does_not_stand_is_cut_to_the_title",
    "test_an_arrival_that_loses_its_copies_is_cut_to_the_title"])
def test_pal(test):
    r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider",
                        f"{__file__}::{test}"], cwd=SUPERFORGE, text=True, capture_output=True,
                       env={**os.environ, "SF_REGION": "pal", "FGT_OPENING_BUILT": "1",
                            "SF_MESEN_HOME": os.environ.get("SF_MESEN_HOME", "/tmp/mesen") + "_pal"})
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
