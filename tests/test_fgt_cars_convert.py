"""tools/fgt/cars_convert.py — the car-sprite converter.

Pure host-side tests (no emulator): the converter's whole job is bytes in,
bytes out. The tile encoding is checked against bytes worked out by hand in
this file — not against the converter's own decoder — and every documented
rejection is driven with a deliberately broken input.

Surface: feature = PNG strip -> SNES 4bpp tile blob + BGR555 palettes;
output read = the bytes of the written .bin files; cycles = encode, the
--check verifier on fresh / stale / missing output, and each failure mode.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "fgt" / "cars_convert.py"
sys.path.insert(0, str(REPO / "tools" / "fgt"))
import cars_convert as CC  # noqa: E402
import geometry as G  # noqa: E402

RAMP = [[8, 16, 24], [41, 49, 57], [82, 90, 99], [123, 132, 140], [165, 173, 181]]
SHARED = {str(i): [i * 8, 255 - i * 8, (i * 8 + (i * 8 >> 5)) & 0xF8 | (i >> 2)] for i in range(6, 16)}


def snap(c):
    return [((v >> 3) << 3) | (v >> 5) for v in c]


def palette(ramp=RAMP):
    shared = {k: snap(v) for k, v in SHARED.items()}
    return [(0, 0, 0)] + [tuple(snap(c)) for c in ramp] + [tuple(shared[str(i)]) for i in range(6, 16)]


def save_p(path, arr, pal):
    im = Image.fromarray(arr.astype(np.uint8), "P")
    im.putpalette([v for c in pal for v in c])
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, transparency=0)


def make_src(root: Path, models=(0,)):
    """A minimal valid art tree: every frame holds one pixel pattern."""
    pal = palette()
    shared = {k: snap(v) for k, v in SHARED.items()}
    doc = {"models": [{"id": i, "name": f"M{i}", "paint": "p", "ramp": [snap(c) for c in RAMP]}
                      for i in range(8)],
           "alternates": [{"id": i, "paint": "a", "ramp": [snap(c) for c in RAMP]} for i in range(8)],
           "shared": shared}
    root.mkdir(parents=True, exist_ok=True)
    (root / "paints.json").write_text(json.dumps(doc))
    fxpal = [[0, 0, 0]] + [snap([i * 16, i * 8, 255 - i * 16]) for i in range(1, 16)]
    (root / "fx_palette.json").write_text(json.dumps({"colours": fxpal}))
    (root / "anchors.json").write_text(json.dumps({"tiers": [
        {"box_w": bw, "box_h": bh, "anchor_x": bw // 2, "anchor_y": bh - 4}
        for (bw, bh, _) in G.TIERS]}))
    for m in models:
        for t, (bw, bh, _) in enumerate(G.TIERS):
            a = np.zeros((bh, bw * 33), np.uint8)
            for f in range(33):
                a[0, f * bw:f * bw + 8] = [1, 2, 4, 8, 15, 0, 0, 0]
                a[0, f * bw + bw - 8:f * bw + bw] = [0, 0, 0, 15, 8, 4, 2, 1]
                a[bh - 1, f * bw + bw - 1] = (f % 15) + 1
                a[bh - 1, f * bw] = (f % 15) + 1
            save_p(root / "frames" / f"car{m}_t{t}.png", a, pal)
        s = np.zeros((80, 128), np.uint8)
        s[10:20, 10:20] = 3
        save_p(root / "show" / f"car{m}_show.png", s, pal)
    for n in CC.FX_NAMES:
        a = np.zeros((16, 64), np.uint8)
        for f in range(4):
            a[4, f * 16 + 4] = 5
        save_p(root / "frames" / f"fx_{n}.png", a, [tuple(c) for c in fxpal])
    return pal


def run(src, out, *extra):
    return subprocess.run([sys.executable, str(TOOL), "--src", str(src), "--out", str(out),
                           "--models", "0", *extra], capture_output=True, text=True)


def test_tile_bytes_match_hand_worked_planes(tmp_path):
    """Row 0 of every frame is the pixels 1,2,4,8,15,0,0,0. By hand: plane 0
    has bits for 1 and 15 -> 10001000 = $88; plane 1 for 2 and 15 -> $48;
    plane 2 for 4 and 15 -> $28; plane 3 for 8 and 15 -> $18."""
    make_src(tmp_path / "src")
    r = run(tmp_path / "src", tmp_path / "out")
    assert r.returncode == 0, r.stderr
    blob = (tmp_path / "out" / "fgt_car0_t0.bin").read_bytes()
    bw, bh, _ = G.TIERS[0]
    per_frame = (bw // 8) * (bh // 8) * 32
    assert len(blob) == per_frame * 33 == 50688
    for f in (0, 1, 32):
        tile0 = blob[f * per_frame:f * per_frame + 32]
        assert tile0[0:2] == bytes([0x88, 0x48])          # row 0: plane 0, plane 1
        assert tile0[16:18] == bytes([0x28, 0x18])        # row 0: plane 2, plane 3
        assert tile0[2:16] == bytes(14) and tile0[18:32] == bytes(14)
        # the frame's last pixel (bottom-right) has index (f % 15) + 1: it must be
        # bit 0 of row 7 of the LAST tile — row-major tile order, left pixel = bit 7
        last = blob[(f + 1) * per_frame - 32:(f + 1) * per_frame]
        v = (f % 15) + 1
        got = (last[14] & 1) | (last[15] & 1) << 1 | (last[30] & 1) << 2 | (last[31] & 1) << 3
        assert got == v


def test_blob_sizes_follow_the_tier_table(tmp_path):
    make_src(tmp_path / "src")
    assert run(tmp_path / "src", tmp_path / "out").returncode == 0
    for t, (bw, bh, _) in enumerate(G.TIERS):
        assert (tmp_path / "out" / f"fgt_car0_t{t}.bin").stat().st_size == (bw // 8) * (bh // 8) * 32 * 33
    assert (tmp_path / "out" / "fgt_car0_show.bin").stat().st_size == 160 * 32
    assert (tmp_path / "out" / "fgt_fx.bin").stat().st_size == 4 * 4 * 4 * 32
    assert (tmp_path / "out" / "fgt_fx_pal.bin").stat().st_size == 32


def test_paints_are_bgr555_in_the_documented_order(tmp_path):
    make_src(tmp_path / "src")
    assert run(tmp_path / "src", tmp_path / "out").returncode == 0
    w = np.frombuffer((tmp_path / "out" / "fgt_car_paints.bin").read_bytes(), "<u2")
    assert w.size == 8 * 16 + 8 * 5
    r, g, b = snap(RAMP[0])
    expect = (b >> 3) << 10 | (g >> 3) << 5 | (r >> 3)
    assert w[0] == 0 and w[1] == expect                   # model 0: word 0 clear, word 1 = ramp[0]
    assert w[16] == 0 and w[17] == expect                 # model 1 starts 16 words on
    assert w[128] == expect                               # first alternative ramp
    sr, sg, sb = snap(SHARED["15"])
    assert w[15] == (sb >> 3) << 10 | (sg >> 3) << 5 | (sr >> 3)


def test_meta_inc_carries_the_anchors(tmp_path):
    make_src(tmp_path / "src")
    assert run(tmp_path / "src", tmp_path / "out").returncode == 0
    inc = (tmp_path / "out" / "fgt_car_meta.inc").read_text()
    assert "FGT_CAR_T0_ANCHOR_X     = 32" in inc
    assert "FGT_CAR_T0_ANCHOR_Y     = 44" in inc
    assert "FGT_CAR_T5_TILES        = 4" in inc


def test_deterministic(tmp_path):
    make_src(tmp_path / "src")
    assert run(tmp_path / "src", tmp_path / "a").returncode == 0
    assert run(tmp_path / "src", tmp_path / "b").returncode == 0
    for p in sorted((tmp_path / "a").iterdir()):
        assert p.read_bytes() == (tmp_path / "b" / p.name).read_bytes(), p.name


def test_check_passes_fresh_and_catches_stale_and_missing(tmp_path):
    make_src(tmp_path / "src")
    out = tmp_path / "out"
    assert run(tmp_path / "src", out).returncode == 0
    assert run(tmp_path / "src", out, "--check").returncode == 0
    p = out / "fgt_car0_t3.bin"
    raw = bytearray(p.read_bytes())
    raw[5] ^= 1
    p.write_bytes(bytes(raw))
    r = run(tmp_path / "src", out, "--check")
    assert r.returncode == 1 and "fgt_car0_t3.bin" in r.stderr
    p.unlink()
    r = run(tmp_path / "src", out, "--check")
    assert r.returncode == 1 and "missing" in r.stderr


def break_and_run(tmp_path, breaker):
    pal = make_src(tmp_path / "src")
    breaker(tmp_path / "src", pal)
    return run(tmp_path / "src", tmp_path / "out")


def test_rejects_index_outside_the_palette(tmp_path):
    def br(src, pal):
        bw, bh, _ = G.TIERS[2]
        a = np.asarray(Image.open(src / "frames" / "car0_t2.png")).copy()
        a[3, 5] = 16
        save_p(src / "frames" / "car0_t2.png", a, pal + [(1, 2, 3)])
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "index 16" in r.stderr and "(5, 3)" in r.stderr


def test_rejects_empty_frame(tmp_path):
    def br(src, pal):
        bw, bh, _ = G.TIERS[1]
        a = np.asarray(Image.open(src / "frames" / "car0_t1.png")).copy()
        a[:, 7 * bw:8 * bw] = 0
        save_p(src / "frames" / "car0_t1.png", a, pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "frame 7 touches no pixel" in r.stderr


def test_rejects_lopsided_end_on_view(tmp_path):
    def br(src, pal):
        a = np.asarray(Image.open(src / "frames" / "car0_t3.png")).copy()
        a[10, 32 * 32 + 3] = 7                 # frame 32 (head-on), left side only
        save_p(src / "frames" / "car0_t3.png", a, pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "frame 32 is not left-right symmetric" in r.stderr


def test_accepts_lopsided_three_quarter_view(tmp_path):
    def br(src, pal):
        a = np.asarray(Image.open(src / "frames" / "car0_t3.png")).copy()
        a[10, 9 * 32 + 3] = 7                  # frame 9: no symmetry expected
        save_p(src / "frames" / "car0_t3.png", a, pal)
    assert break_and_run(tmp_path, br).returncode == 0


def test_rejects_wrong_size(tmp_path):
    def br(src, pal):
        save_p(src / "frames" / "car0_t0.png", np.ones((48, 64 * 32), np.uint8), pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "expected 2112x48" in r.stderr


def test_rejects_rgb_png(tmp_path):
    def br(src, pal):
        Image.new("RGB", (128, 80), (1, 2, 3)).save(src / "show" / "car0_show.png")
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "not an indexed" in r.stderr


def test_rejects_strip_drawn_in_another_palette(tmp_path):
    def br(src, pal):
        a = np.asarray(Image.open(src / "frames" / "car0_t4.png")).copy()
        other = list(pal)
        other[1] = (255, 0, 255)
        save_p(src / "frames" / "car0_t4.png", a, other)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "palette entry 1" in r.stderr


def test_rejects_colour_the_snes_cannot_show(tmp_path):
    def br(src, pal):
        doc = json.loads((src / "paints.json").read_text())
        doc["alternates"][2]["ramp"][0] = [10, 20, 30]
        (src / "paints.json").write_text(json.dumps(doc))
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "not an SNES colour" in r.stderr


def test_rejects_missing_strip(tmp_path):
    def br(src, pal):
        (src / "frames" / "car0_t6.png").unlink()
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "car0_t6.png" in r.stderr and "missing" in r.stderr


ART = REPO / "art" / "fgt" / "cars"


@pytest.mark.skipif(not (ART / "frames" / "car7_t6.png").is_file(), reason="car art not present")
def test_the_checked_in_art_converts_and_decodes_back(tmp_path):
    """The real strips: convert, then decode each blob with a decoder written
    here (not the tool's) and compare with the PNG pixels."""
    r = subprocess.run([sys.executable, str(TOOL), "--src", str(ART), "--out", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for m in [str(m) for m in range(8)] + ["1r"]:            # (1r: the SPARRA RS's set R)
        for t, (bw, bh, _) in enumerate(G.TIERS):
            px = np.asarray(Image.open(ART / "frames" / f"car{m}_t{t}.png"))
            blob = np.frombuffer((tmp_path / f"fgt_car{m}_t{t}.bin").read_bytes(), np.uint8)
            tw, th = bw // 8, bh // 8
            tiles = blob.reshape(33, th, tw, 32)
            lo = tiles[..., :16].reshape(33, th, tw, 8, 2)
            hi = tiles[..., 16:].reshape(33, th, tw, 8, 2)
            bits = np.arange(7, -1, -1)
            dec = sum((((pl[..., None] >> bits) & 1).astype(np.uint8) << k)
                      for k, pl in enumerate((lo[..., 0], lo[..., 1], hi[..., 0], hi[..., 1])))
            # dec: frame, ty, tx, y, x -> frame, ty*8+y, tx*8+x
            dec = dec.transpose(0, 1, 3, 2, 4).reshape(33, bh, bw)
            want = px.reshape(bh, 33, bw).transpose(1, 0, 2)
            assert np.array_equal(dec, want), f"car{m} t{t}"


# =============================================================================
# the SPARRA RS's driver (nits): model 1 re-rendered, the other seven untouched
# =============================================================================
PINS = REPO / "tests" / "fixtures" / "fgt" / "car_art_pins_pre_driver.json"
LAMP = 12                                    # palette role: lamp white — the helmet


def _sha(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def largest_blob(mask: np.ndarray) -> np.ndarray:
    """The largest 4-connected region of `mask` (a flood fill written here)."""
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    best = np.zeros_like(mask, bool)
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        cur = np.zeros_like(mask, bool)
        stack = [(y0, x0)]
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            cur[y, x] = True
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        if cur.sum() > best.sum():
            best = cur
    return best


def test_only_the_sparra_rs_strips_changed():
    """Re-rendering one model must not move a pixel of another: every other
    model's race strips, still and showroom strip are the exact bytes they
    were before the driver went in (the car library is rebuilt per Blender
    process, so this is checked, not assumed), and every one of model 1's
    differs."""
    pins = json.loads(PINS.read_text())["sha256"]
    assert len(pins) == 8 * 7 + 8 + 8
    for rel, want in sorted(pins.items()):
        have = _sha(ART / rel)
        if "car1_" in rel or "show_car1" in rel:
            assert have != want, f"{rel}: still the pre-driver art"
        else:
            assert have == want, f"{rel}: another model's strip changed"


def solid_square(mask: np.ndarray, k: int) -> bool:
    """Whether `mask` holds a solid k x k block anywhere."""
    h, w = mask.shape
    return any(mask[y:y + k, x:x + k].all() for y in range(h - k + 1) for x in range(w - k + 1))


def seat_parts(lf: np.ndarray, rf: np.ndarray):
    """The seats of one SPARRA RS frame in its two sets (set L: the driver in
    the car's left seat; set R: in its right): where the two differ, each
    set's helmet (its largest lamp-white patch there) and its other
    lamp-white pixels there (his gloves)."""
    d = lf != rf
    out = []
    for fr in (lf, rf):
        white = (fr == LAMP) & d
        helmet = largest_blob(white)
        out.append((helmet, white & ~helmet))
    return out


@pytest.mark.parametrize("stem,solid_to,min_px", [("frames/car1{}_t0.png", 21, 12),
                                                  ("showroom/frames/show_car1{}.png", 12, 7)])
def test_the_sparra_rs_has_two_frame_sets_its_driver_in_one_seat(stem, solid_to, min_px):
    """The SPARRA RS's driver changes seats with the units (mph: the car's
    left, km/h: its right), and the engine mirrors half the angles, so the
    model is rendered twice: set L (car1_...) with him in its left seat and
    set R (car1r_...) in its right, each with arms, white gloves and a wheel,
    the other seat empty. From the art alone (the race's tier 0 and the
    turntable):

    - the two sets differ at every angle (the seats), and there each set's
      largest lamp-white patch is the helmet: from dead astern to the flank
      (race a = 0..21, the turntable's 0..12) a shell of 12 px or more (7 on
      the turntable's smaller car) holding a solid 2 x 2 block;
    - from behind (a = 0) set L's helmet lies wholly left of the centre
      seam and set R's wholly right; head-on (a = 32) the other way about;
      and set R's two end-on views are set L's mirrored, pixel for pixel;
    - the empty seat shows no figure: where the other set has its helmet,
      this set has no lamp white at all;
    - his gloves are drawn: lamp-white pixels of the seats besides the
      helmet, near it, in at least eight views of each set."""
    lpx = np.asarray(Image.open(ART / stem.format("")))
    rpx = np.asarray(Image.open(ART / stem.format("r")))
    assert lpx.shape == rpx.shape == (lpx.shape[0], 33 * 64)
    gloved = [0, 0]
    for a in range(33):
        lf, rf = lpx[:, a * 64:(a + 1) * 64], rpx[:, a * 64:(a + 1) * 64]
        assert (lf != rf).any(), f"{stem} angle {a}: the two sets are the same"
        (lh, lg), (rh, rg) = seat_parts(lf, rf)
        for k, (fr, helmet, gloves, other) in enumerate(((lf, lh, lg, rh), (rf, rh, rg, lh))):
            what = f"{stem.format('r' if k else '')} angle {a}"
            assert helmet.sum() >= 4, f"{what}: the helmet is {helmet.sum()} px"
            if a <= solid_to:
                assert helmet.sum() >= min_px and solid_square(helmet, 2), \
                    f"{what}: the helmet is {helmet.sum()} px, not a solid shell"
            assert not ((fr == LAMP) & other).any(), f"{what}: lamp white in the empty seat"
            if gloves.any():
                ys, xs = np.nonzero(helmet)
                gy, gx = np.nonzero(gloves)
                assert gx.min() >= xs.min() - 8 and gx.max() <= xs.max() + 8 \
                    and gy.min() >= ys.min() - 4 and gy.max() <= ys.max() + 10, \
                    f"{what}: a glove pixel far from the driver"
                gloved[k] += 1
        if a in (0, 32):
            xl, xr = np.nonzero(lh)[1], np.nonzero(rh)[1]
            if a == 0:
                assert xl.max() < 32 <= xr.min(), f"{stem} from behind: left x {xl}, right x {xr}"
            else:
                assert xr.max() < 32 <= xl.min(), f"{stem} head-on: left x {xl}, right x {xr}"
            assert np.array_equal(rf, lf[:, ::-1]), f"{stem} angle {a}: set R is not set L mirrored"
    assert min(gloved) >= 8, f"{stem}: gloves seen in {gloved} views (set L, set R)"


def test_only_the_sparra_rs_has_a_second_set_and_no_model_has_colours_of_its_own():
    """Set R exists for the SPARRA RS's every race tier, its still and its
    turntable, and for no other model; and no model carries colours of its
    own any more (the palette swap is gone: the SPARRA RS's glass is glass
    again, entries 6..8 the shared ramp)."""
    for t in range(7):
        assert (ART / "frames" / f"car1r_t{t}.png").is_file()
    assert (ART / "show" / "car1r_show.png").is_file()
    assert (ART / "showroom" / "frames" / "show_car1r.png").is_file()
    extra = {p.name for p in ART.rglob("*r_t*.png")} | {p.name for p in ART.rglob("*r_show.png")} \
        | {p.name for p in ART.rglob("show_car*r.png")}
    assert all(n.startswith(("car1r", "show_car1r")) for n in extra), sorted(extra)
    doc = json.loads((ART / "paints.json").read_text())
    for m, e in enumerate(doc["models"]):
        assert "own" not in e, f"model {m} has colours of its own"


def test_the_seat_models_end_on_views_are_held_to_each_others_mirror(tmp_path):
    """The converter on a synthetic SPARRA RS: its end-on views are each
    lopsided (the driver sits in one seat), which it accepts; set R's are set
    L's mirrored, which it requires — one pixel off is refused, named."""
    pal = make_src(tmp_path / "src", models=(1,))
    src = tmp_path / "src"
    for t, (bw, bh, _) in enumerate(G.TIERS):
        a = np.asarray(Image.open(src / "frames" / f"car1_t{t}.png")).copy()
        for f in range(33):
            a[bh // 2, f * bw + 1] = 12               # a lopsided "driver"
        save_p(src / "frames" / f"car1_t{t}.png", a, pal)
        r = a.copy()
        for f in range(33):
            r[:, f * bw:(f + 1) * bw] = a[:, f * bw:(f + 1) * bw][:, ::-1]
        save_p(src / "frames" / f"car1r_t{t}.png", r, pal)
    save_p(src / "show" / "car1r_show.png", np.asarray(Image.open(src / "show" / "car1_show.png")), pal)
    one = lambda *x: subprocess.run([sys.executable, str(TOOL), "--src", str(src), "--out",  # noqa: E731
                                     str(tmp_path / "out"), "--models", "1", *x],
                                    capture_output=True, text=True)
    r = one()
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "out" / "fgt_car1r_t0.bin").is_file()
    b = np.asarray(Image.open(src / "frames" / "car1r_t3.png")).copy()
    b[20, 32 * 32 + 5] = 7                            # set R's head-on view, off by a pixel
    save_p(src / "frames" / "car1r_t3.png", b, pal)
    r = one()
    assert r.returncode == 1 and "car1r_t3.png: end-on frame 32 is not car1_t3.png's mirrored" in r.stderr
