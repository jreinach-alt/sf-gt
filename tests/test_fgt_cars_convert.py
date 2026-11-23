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
    for m in range(8):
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


SEAT_L, SEAT_R = 6, 8                        # the SPARRA RS's left / right seat's helmet


@pytest.mark.parametrize("rel,solid_to", [("frames/car1_t0.png", 21), ("showroom/frames/show_car1.png", 12)])
def test_the_sparra_rs_has_a_figure_in_each_seat(rel, solid_to):
    """The SPARRA RS's driver changes seats with the units (mph: the car's
    left, km/h: its right), and the engine mirrors half the angles, so the
    frames hold a figure in EACH seat, each helmet in an entry of its own —
    6 the car's left seat's, 8 its right's — which the engine paints lamp
    white (the driver) or trim grey (a headrest). From the art alone:

    - in every view from dead astern to the flank (race a = 0..21, the
      turntable's 0..12, where the low camera starts to hide the far seat
      behind the near one) each entry's largest patch holds a solid 3 x 3
      helmet shell, and in every view each entry has a patch of 4 px or more;
    - from behind (a = 0) the car's left seat is the picture's left: entry
      6's patch lies wholly left of the centre seam, entry 8's wholly right,
      and the two are mirror images; head-on (a = 32) the other way about;
    - no other entry-6 / 8 pixel is left in the frame but those two figures'
      helmets (the model's glass gave the two entries up)."""
    px = np.asarray(Image.open(ART / rel))
    for a in range(33):
        fr = px[:, a * 64:(a + 1) * 64]
        for seat in (SEAT_L, SEAT_R):
            blob = largest_blob(fr == seat)
            assert blob.sum() >= 4, f"{rel} angle {a}: seat {seat}'s helmet is {blob.sum()} px"
            if a <= solid_to:
                assert solid_square(blob, 3), f"{rel} angle {a}: no solid helmet in entry {seat}"
            rest = (fr == seat) & ~blob
            assert rest.sum() <= 5, f"{rel} angle {a}: {rest.sum()} stray entry-{seat} pixels"
        if a in (0, 32):
            xl = np.nonzero(largest_blob(fr == SEAT_L))[1]
            xr = np.nonzero(largest_blob(fr == SEAT_R))[1]
            if a == 0:
                assert xl.max() < 32 <= xr.min(), f"{rel} from behind: left x {xl}, right x {xr}"
            else:
                assert xr.max() < 32 <= xl.min(), f"{rel} head-on: left x {xl}, right x {xr}"
            assert np.array_equal(fr == SEAT_L, (fr == SEAT_R)[:, ::-1]), f"{rel} angle {a}: not mirrors"


def test_no_other_model_draws_a_seat_entry_of_its_own():
    """Only the SPARRA RS has colours of its own (paints.json "own": entries 6
    and 8); every other model keeps the shared glass colours there, so its
    glass still reads as glass."""
    doc = json.loads((ART / "paints.json").read_text())
    for m, e in enumerate(doc["models"]):
        if m == 1:
            assert sorted(e["own"]) == ["6", "8"]
            assert e["own"]["6"] == doc["shared"]["12"] and e["own"]["8"] == doc["shared"]["14"]
        else:
            assert "own" not in e, f"model {m} has colours of its own"
