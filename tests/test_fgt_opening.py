"""runtime: ~8 min a console - lockstep; the PAL half runs in child processes.

SUPERFORGE GT's opening, the enhanced (MSU-1) build: logo -> film -> title
(docs/fgt/opening_spec.md; O1-O8 are its acceptance items).

The film here is a short synthetic pack (tools/fgt/opening_pack.py: picture 0
the emblem, then lossless pictures; its last one holds until the title), so
the sequence and its clock are the shipped ones and only the film's length is
not. It never stands on the title's picture, so the title is cut to; the
arrival, which a whole film has, is test_fgt_opening_arrival.py's.
FGT_OPENING_PACK=<base> runs the same tests on <base>.msu / -1.pcm.

What is read: the screen (PNG), VRAM, CGRAM, OAM, the S-DSP's registers, and
the write counts of the PPU's and the MSU-1's ports. A capture spends the
frame it shows, so captures back to back see every display frame.
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(SUPERFORGE / p) for p in ("vendor", "tools", "tools/fgt")]

from machine import Machine, MemoryType as M  # noqa: E402
import numpy as np  # noqa: E402  (after the emulator core)
from PIL import Image  # noqa: E402
import msu1_video8 as V  # noqa: E402
import opening_pack as K  # noqa: E402
import open_fx  # noqa: E402
import arrival_fx  # noqa: E402
import title_night as TN  # noqa: E402

# opening_spec.md section 4's standard ROM, with the save fix merged beside this
# work (claude/fgt-best-places): cbd9b6ed... before it
STANDARD_MD5 = "30301c3ffba10d28f17b32e79c002153"
# FGT_OPENING_ROM=forge_gt_msu1_busysim: the slow-cartridge test build
ROM = SUPERFORGE / "build" / (os.environ.get("FGT_OPENING_ROM", "forge_gt_msu1") + ".sfc")
STD = SUPERFORGE / "build" / "forge_gt.sfc"
ASSETS = SUPERFORGE / "build" / "assets" / "fgt"
REGION = os.environ.get("SF_REGION") or "ntsc"
TITLE, OPENING = 0, 3
CLEAN_T = 125           # a settled-title frame with no sweep, glint or prompt
PICTURES = 90
BLACK_MAX = 2           # display frames of black between the film and the title
LAST = arrival_fx.last_of(REGION)       # the film picture that stays: later ones are the same
W, REG = M.SnesWorkRam, M.SnesRegister
# the machine's ports, which no build places: the DSP's FLG, the PPU's OAMADD
# and VMADD, the MSU-1's play control
DSP_FLG, OAMADD, VMADD, MSU_PLAY = 0x6C, 0x2102, 0x2116, 0x2007


def frame(beat):
    return K.frame_of(beat, REGION)


@pytest.fixture(scope="session", autouse=True)
def built():
    os.environ["SF_REGION"] = REGION
    if os.environ.get("FGT_OPENING_BUILT"):     # several of these side by side:
        return                                  # one build, made before them
    r = subprocess.run(["make", ROM.stem], cwd=SUPERFORGE, text=True, capture_output=True)
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]


@pytest.fixture(scope="session")
def pack(tmp_path_factory, built):
    d = tmp_path_factory.mktemp("opening")
    shutil.copy(ROM, d / "gt.sfc")
    base = os.environ.get("FGT_OPENING_PACK")
    if base:
        os.symlink(base + ".msu", d / "gt.msu")
        os.symlink(base + "-1.pcm", d / "gt-1.pcm")
    else:
        K.synthetic(d / "gt.sfc", PICTURES)
    return d / "gt.sfc"


class Run:
    """a ROM from power-on, read through its own build's symbol map."""

    def __init__(self, rom, tmp, build="fgt_msu1"):
        self.m, self.tmp = Machine(str(rom)), tmp
        j = json.loads((SUPERFORGE / "build" / build / "symbol_map.json").read_text())
        self.sym = {None: {p["sym"]: p["start"] for p in j["globals"]}}
        for s, v in j["scenes"].items():
            self.sym[s] = {p["sym"]: p["start"] for p in v["placements"]}
        self.t0 = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.m.close()

    def at(self, name, scene=None):
        return self.sym[scene][name]

    def u16(self, name, scene=None, off=0):
        return self.m.read_u16(W, (self.at(name, scene) & 0x1FFFF) + off)

    def scene(self):
        return self.m.read_byte(W, self.at("ES_SM_CTL"))

    def phase(self):
        return self.m.read_byte(W, self.at("ES_SM_CTL") + 2)

    def muted(self):
        """the DSP's FLG: reset or mute set."""
        return self.m.read_byte(M.SpcDspRegisters, DSP_FLG) & 0xC0 != 0

    def voices(self):
        """any of the eight voices with a non-zero envelope (ENVX)."""
        d = self.m.read_bytes(M.SpcDspRegisters, 0, 128)
        return any(d[v * 16 + 8] for v in range(8))

    def play_writes(self):
        return self.m.writes(REG, MSU_PLAY)

    def shot(self):
        p = self.tmp / "f.png"
        self.m.take_screenshot(str(p))
        return np.asarray(Image.open(p).convert("RGB"))[7:231]

    def beat0(self):
        """to the first frames after the track's start; t0 = the PPU frame
        count that display frame 0 has."""
        for _ in range(200):
            if self.scene() == OPENING and self.u16("US_OST", "opening") == 1:
                break
            self.m.advance(1)
        else:
            raise AssertionError("the opening never started")
        now = self.u16("ES_SM_FRAME") - self.u16("US_OT0", "opening")
        now = now - 65536 if now > 32767 else now
        self.t0 = self.m.ppu_frame_count() - now
        return self

    def now(self):
        return self.m.ppu_frame_count() - self.t0

    def to(self, f):
        assert self.now() <= f, (self.now(), f)
        if f > self.now():
            self.m.advance(f - self.now())
        return self


def arrives(pack):
    """does this film stand on the title's picture (the arrival), or is the title cut to?"""
    return len(V.read_file(pack.with_suffix(".msu"))[REGION]) > LAST


def lit(a):
    return a.sum(2) > 0


# --- O7, and what the two builds share -------------------------------------------
def test_the_standard_rom_is_the_one_before_this_work():
    assert hashlib.md5(STD.read_bytes()).hexdigest() == STANDARD_MD5


def test_both_builds_keep_the_battery_the_same():
    """every battery claim at the same place and size, and the same header:
    a save made by either build is the other's."""
    def sram(b):
        j = json.loads((SUPERFORGE / "build" / b / "symbol_map.json").read_text())
        return sorted((p["sym"], p["start"], p["size"]) for p in j["globals"] if p["class"] == "sram")
    assert sram("fgt") and sram("fgt") == sram("fgt_msu1")
    a, b = STD.read_bytes(), ROM.read_bytes()
    assert len(a) == len(b)
    for at in (0xFFC0, 0x40FFC0):
        assert a[at:at + 0x1C] == b[at:at + 0x1C], "the headers differ"


def test_no_general_dma_on_channel_5():
    r = subprocess.run([sys.executable, "tools/mdmaen_census.py", str(ROM)], cwd=SUPERFORGE,
                       text=True, capture_output=True)
    assert r.returncode == 0 and "UNRESOLVED" not in r.stdout, r.stdout


# --- nothing on the screen that should not be ------------------------------------------------
def test_only_the_emblem_is_lit_from_power_on_to_its_stop(pack, tmp_path):
    """EVERY display frame from power-on to beat 4, captured: black until beat
    0; from there the screen is, pixel for pixel, the emblem where it has
    rolled to (drawn from its shapes, not from the ROM's sprite records) and
    nothing else. Prints when it first shows."""
    t = open_fx.times(REGION)
    with Run(pack, tmp_path) as r:
        r.m.advance(1)
        shots, first = [], None
        while r.t0 is None or r.now() <= t["stop"]:
            if r.t0 is None and r.scene() == OPENING and r.u16("US_OST", "opening") == 1:
                r.beat0()
            at = r.m.ppu_frame_count()
            shots.append((at, r.shot()))
            assert len(shots) < 400
        for at, a in shots:
            f = at - r.t0
            want = K.emblem_at(*open_fx.pose(f, t)) if f >= 1 else np.zeros_like(a)
            bad = (a != want).any(2)
            ys, xs = np.nonzero(bad)
            assert not len(ys), (f"power-on frame {at} (beat 0 + {f}): {len(ys)} wrong pixels, "
                                 f"x {xs.min()}..{xs.max()} y {ys.min()}..{ys.max()}")
            if first is None and lit(a).any():
                first = at
        print("measured: the emblem's first pixel on power-on frame", first, "beat 0 on", r.t0)
        assert len(shots) == shots[-1][0] - shots[0][0] + 1, "a display frame was not captured"


def _title_frames(r, k0=3, n=60):
    """captures of the title on its effect frames k0.. -> {effect frame:
    (screen in 5-bit colour, the evening's unit)}"""
    out = {}
    while len(out) < n:
        t, u = r.u16("ES_FGT_TI", "title"), r.u16("ES_FGT_TIE", "title", 2)
        a = r.shot().astype(int) >> 3
        if t >= k0:
            out[t] = (a, u)
    return out


@pytest.fixture(scope="session")
def title_effects(built, tmp_path_factory):
    """the standard ROM's settled title, its first frames: where its own
    effects (the prompt and its glow, the glints, the sweep) light it beyond
    the title picture. -> (the picture's data, {effect frame: mask})"""
    data = TN.build(ASSETS)
    with Run(STD, tmp_path_factory.mktemp("std"), "fgt") as r:
        r.m.advance(120)
        r.m.advance(1, pad1={"start": True})
        r.m.advance(3)
        fr = _title_frames(r, n=70)
    return data, {t: (a != TN.screen(data, u)).any(2) for t, (a, u) in fr.items()}


@pytest.mark.parametrize("how", ["the film's end", "skip in the roll", "skip in the card",
                                 "skip in the film", "no film, skipped", "from the menu"])
def test_nothing_but_the_title_is_lit_when_it_arrives(pack, tmp_path, title_effects, how):
    """60 display frames after each way of arriving at the title: every pixel
    is the title picture's at its moment of the evening, but where the
    standard title's own effects are on the same effect frame."""
    data, effects = title_effects
    rom = pack
    if how == "no film, skipped":
        rom = tmp_path / "alone.sfc"
        shutil.copy(ROM, rom)
    with Run(rom, tmp_path) as r:
        if how == "no film, skipped":
            r.m.advance(120)
        else:
            r.beat0().to(frame({"the film's end": K.TITLE_BEAT, "skip in the roll": 1.5,
                                "skip in the card": 7, "skip in the film": 12,
                                "from the menu": 12}[how]))
        if how != "the film's end":
            r.m.advance(1, pad1={"start": True})
        if how == "from the menu":
            r.m.advance(60)

            def to(scene):
                for _ in range(900):
                    if r.scene() == scene and r.phase() == 0:
                        return
                    r.m.advance(1)
                raise AssertionError(f"scene {scene} never came")
            r.m.advance(2, pad1={"start": True})
            to(1)
            r.m.advance(240)                # (the LOADING card first)
            r.m.advance(2, pad1={"b": True})
            r.m.advance(90)
            r.m.advance(2, pad1={"a": True})
            to(TITLE)
        else:
            while not (r.scene() == TITLE and r.phase() == 0):
                r.m.advance(1)
        # (after the arrival, from the end of its flash)
        got = _title_frames(r, k0=14 if how == "the film's end" and arrives(pack) else 3)
    seen = 0
    for t, (a, u) in sorted(got.items()):
        if t not in effects:
            continue
        seen += 1
        bad = (a != TN.screen(data, u)).any(2) & ~effects[t]
        ys, xs = np.nonzero(bad)
        assert not len(ys), f"title frame {t}: {len(ys)} pixels, x {xs.min()}..{xs.max()} y {ys.min()}..{ys.max()}"
    assert seen >= 55, seen


# --- O1: the emblem, on every display frame --------------------------------------------
def new_picture(recs):
    """the first picture of a stream that is not picture 0 again (a film may
    hold the emblem for a few pictures)."""
    first = V.render(recs[0])
    return next(k for k in range(1, len(recs)) if (V.render(recs[k]) != first).any())


def emblem_gives_way(r, f, last):
    """captures from display frame f on -> the frame the screen is first
    anything but the emblem on black (None: not by `last`)."""
    em = np.zeros((224, 256, 3), np.uint8)
    em[40:184, 16:240] = K.emblem_picture()
    for g in range(f, last + 1):
        assert r.now() == g
        if (r.shot() != em).any():
            return g
    return None


def test_the_emblem_stands_from_its_stop_through_picture_0(pack, tmp_path):
    """Every display frame from beat 4 to the second frame of film picture 0,
    captured: the emblem's own pixels are the emblem's; once the card has gone
    nothing else is lit; the card did come up between; and the first picture of
    the pack that is not the emblem again is on screen on exactly the frame it
    is due on, the emblem alone on every frame before it. The DSP is off mute when the MSU-1
    track starts and on every one of those frames."""
    em = K.emblem_picture()
    mask = lit(em)
    stop, film = frame(4), frame(K.LOGO_BEATS)
    with Run(pack, tmp_path) as r:
        r.beat0()
        assert not r.muted(), "the DSP is muted when the track starts"
        assert r.play_writes() >= 3, "nothing started the track"
        r.to(stop)
        card = 0
        for f in range(stop, film + 2):
            assert r.now() == f and not r.muted()
            a = r.shot()
            win = a[40:184, 16:240]
            assert (win[mask] == em[mask]).all(), f"display frame {f}: the emblem's pixels changed"
            extra = int(lit(a).sum() - mask.sum())
            card = max(card, extra)
            if f >= film - 6:
                assert extra == 0, f"display frame {f}: {extra} other pixels lit"
        assert card > 3000, "the card never came up"
        k = new_picture(V.read_file(pack.with_suffix(".msu"))[REGION])
        got = emblem_gives_way(r, film + 2, film + 2 * k + 6)
        assert got == film + 2 * k, f"picture {k}, the first new one, is due on {film + 2 * k}: {got}"


def test_a_late_first_picture_is_seen(pack, tmp_path):
    """The control for the last line above: a film that shows its first new
    picture one picture too late (the emblem once more in its place, every
    sequence word right) is caught at two display frames late."""
    recs = V.read_file(pack.with_suffix(".msu"))
    at = V.P1_BYTES + V.P2_BYTES
    out = {}
    for g in ("ntsc", "pal"):
        x = list(recs[g][:20])
        n = new_picture(x)
        x[n:] = [x[0], *x[n:-1]]
        out[g] = [y[:at] + i.to_bytes(2, "little") + y[at + 2:] for i, y in enumerate(x)]
    d = tmp_path / "late"
    d.mkdir()
    shutil.copy(pack, d / "gt.sfc")
    shutil.copy(pack.with_name("gt-1.pcm"), d / "gt-1.pcm")
    V.write_file(d / "gt.msu", out["ntsc"], out["pal"])
    film, due = frame(K.LOGO_BEATS), 2 * new_picture(recs[REGION])
    with Run(d / "gt.sfc", tmp_path) as r:
        r.beat0().to(film)
        assert emblem_gives_way(r, film, film + due + 6) == film + due + 2


# --- O2: the pictures ---------------------------------------------------------------------
def letterboxed(rec):
    a = np.zeros((224, 256, 3), np.uint8)
    a[40:184, 16:240] = V.render(rec)
    return a


def test_every_picture_goes_up_whole_in_order_on_its_frame(pack, tmp_path):
    """On EVERY display frame of the film the screen, captured, is picture
    (f - beat 10) / 2 of this console's stream in its letterbox, pixel for
    pixel; the buffer it is shown from and CGRAM hold it byte for byte; and the
    player's fault totals are zero at the end.

    The two write counts are not decoration. The allocator lets the game's OAM
    and text queues into the film's scene on the scene's word that they never
    run in a VBlank of the film's (`vblank_alone`, game/forge_gt/msu1/
    game_add.toml), and nothing at build time can check that word: THIS IS THE
    ONLY GUARD BEHIND IT (audit-1). On every frame VMADD is written three times
    (the film's three windows, no other upload), OAMADD never, and the top
    band's IRQ enters on line 1 (nothing held it off)."""
    recs = V.read_file(pack.with_suffix(".msu"))[REGION]
    film, end = frame(K.LOGO_BEATS), frame(K.TITLE_BEAT) - BLACK_MAX - 2
    with Run(pack, tmp_path) as r:
        r.beat0().to(film)
        chr_ = [r.at("ES_V_FV2_CHR_" + c, "opening") * 2 for c in "XYZ"]
        diag = r.at("ES_FV2_DIAG", "opening") & 0x1FFFF
        n = min(len(recs), (end - film) // 2, LAST + 1)
        vm = oa = want = None
        for f in range(film, film + 2 * n):
            k = (f - film) // 2
            rec = recs[k]
            buf = chr_[1 - k % 2]               # picture 0 is in buffer B
            assert r.now() == f
            assert r.m.read_bytes(M.SnesVideoRam, buf, V.P1_BYTES) == rec[:V.P1_BYTES], (f, k)
            assert r.m.read_bytes(M.SnesVideoRam, chr_[2], V.P2_BYTES) == rec[V.P1_BYTES:-512], (f, k)
            assert r.m.read_bytes(M.SnesCgRam, 0, 512) == V.cgram_of(rec), (f, k)
            assert not r.muted(), f
            assert r.m.read_u16(W, diag + 14) == 1, f"display frame {f}: the top band's IRQ was held off"
            now = r.m.writes(REG, VMADD), r.m.writes(REG, OAMADD)
            if vm is not None and f < film + 2 * n - 4:
                got = now[0] - vm, now[1] - oa
                assert got == (3, 0), f"display frame {f}: VMADD, OAMADD written {got} times"
            vm, oa = now
            if (f - film) % 2 == 0:
                want = letterboxed(rec)
            a = r.shot()                        # (it spends the frame: f + 1 is next)
            assert (a == want).all(), f"display frame {f}: the screen is not picture {k}"
        d = struct.unpack("<18H", r.m.read_bytes(W, diag, 36))
        assert (d[3], d[8], d[12], d[13], d[14], d[16]) == (0,) * 6, d
        assert d[0] < 224 and 225 <= d[1] < 262 and d[2] <= 40, d


@pytest.mark.parametrize("plant", ["stale", "black"])
def test_one_wrong_picture_on_the_screen_is_seen(pack, tmp_path, plant):
    """The control for the test above: a film whose picture 9 is picture 8's
    again, or black, under picture 9's own sequence word (so the player counts
    nothing), against the right film: exactly its two display frames differ."""
    recs = V.read_file(pack.with_suffix(".msu"))
    at = V.P1_BYTES + V.P2_BYTES
    out = {}
    for g in ("ntsc", "pal"):
        x = list(recs[g][:20])
        seq = x[9][at:at + 2]
        x[9] = x[8][:at] + seq + x[8][at + 2:] if plant == "stale" else bytes(at) + seq + bytes(510)
        out[g] = x
    d = tmp_path / "planted"
    d.mkdir()
    shutil.copy(pack, d / "gt.sfc")
    shutil.copy(pack.with_name("gt-1.pcm"), d / "gt-1.pcm")
    V.write_file(d / "gt.msu", out["ntsc"], out["pal"])
    film = frame(K.LOGO_BEATS)
    with Run(d / "gt.sfc", tmp_path) as r:
        r.beat0().to(film)
        wrong = [f - film for f in range(film, film + 28)
                 if (r.shot() != letterboxed(recs[REGION][(f - film) // 2])).any()]
    assert wrong == [18, 19], wrong


# --- O3: the title on beat 126 ---------------------------------------------------------------
def test_the_title_and_its_hook_land_on_beat_126(pack, tmp_path):
    """Every display frame round beat 126, captured: (after the arrival never a
    black one; its frames are test_fgt_opening_arrival.py's) the film's last picture,
    at most BLACK_MAX black frames, then the title, whole on its first frame
    (the next frame changes nothing but the prompt's glow), on beat 126's
    display frame +-1. The song's first note (a voice's envelope) comes its
    lead-in before that, so the hook is on it; the evening's clock starts with
    the hook."""
    due = frame(K.TITLE_BEAT)
    with Run(pack, tmp_path) as r:
        r.beat0().to(K.song_frame(REGION) - 3)
        assert not r.voices(), "the title's song sounds before its time"
        while not r.voices():
            r.m.advance(1)
        note = r.now()
        hook = note + K.SONG_LEAD_S * K.HZ[REGION]
        assert abs(hook - due) <= 1.5, (note, hook, due)
        r.to(due - 12)
        seq = [(r.now(), r.shot()) for _ in range(24)]
        black = [f for f, a in seq if not lit(a).any()]
        if arrives(pack):
            assert not black, black
            first = due
        else:
            first = black[-1] + 1
            assert black == list(range(black[0], first)) and len(black) <= BLACK_MAX, black
        assert abs(first - due) <= 1, (first, due)
        t = {f: a for f, a in seq}
        ys, _ = np.nonzero((t[first] != t[first + 1]).any(2))
        assert arrives(pack) or len(ys) < 600 and (not len(ys) or (ys.min() >= 160 and ys.max() <= 182)), \
            "the title's first frame is not the whole title"
        # the evening's clock, read back to its unit 0 (a unit a frame on NTSC,
        # 3681 in 3063 frames on PAL: fgt_evening.asm)
        u = r.u16("ES_FGT_TIE", "title", 2)
        assert u > 0, "the evening's clock does not run"
        start = r.now() - u * (1 if REGION == "ntsc" else 3063 / 3681)
        print("measured: note", note, "hook", round(hook, 1), "title", first, "due", due,
              "black", len(black), "evening", round(start, 1))
        assert abs(start - hook) <= 3, ("the evening's clock", start, hook)
        assert not r.muted()


# --- O4: the last picture and the title line up ------------------------------------------------
@pytest.mark.skipif(not os.environ.get("FGT_OPENING_PACK"), reason="needs the film (FGT_OPENING_PACK)")
def test_the_films_last_picture_is_the_titles_own_framing(pack, tmp_path):
    """Two captures of one run: the film's last picture, and the title after
    its flash. Under the logo (screen lines 92..183, columns 16..239: the car, its
    wheels, the lit line, the road) the title fits the film best with no shift
    at all, over every shift of up to 4 px each way, and round the front wheel
    alone too."""
    due = frame(K.TITLE_BEAT)
    with Run(pack, tmp_path) as r:
        r.beat0().to(frame(K.TITLE_BEAT - 2) + 1)
        film = r.shot().astype(float).mean(2)
        r.to(due + 14)                      # (the flash is over)
        title = r.shot().astype(float).mean(2)
    assert film[92:184, 16:240].max() > 40 and not film[184:].any(), "no film picture"

    def best(y0, y1, x0, x1):
        t = title[y0:y1, x0:x1]
        t = t - t.mean()
        cost = {}
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                f = film[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
                f = f - f.mean()
                cost[dy, dx] = 1 - (f * t).sum() / ((f * f).sum() * (t * t).sum()) ** .5
        return min(cost, key=cost.get), cost[0, 0]
    whole, wheel = best(96, 180, 20, 236), best(112, 152, 128, 164)
    print("measured: the join: whole", whole, "wheel", wheel)
    assert whole[0] == (0, 0) and wheel[0] == (0, 0), (whole, wheel)


# --- O5: a press at any moment -------------------------------------------------------------------
SKIPS = [0.3, 2, 4.6, 6, 8.5, 9.75, 9.96, 10.03, 14, 30, 70, 110, 118.2, 125]


@pytest.mark.parametrize("beat", SKIPS, ids=lambda b: f"beat{b:.2f}")
def test_a_press_goes_straight_to_the_settled_title(pack, tmp_path, beat):
    """The title is up within 12 frames of the press, the track stopped ($2007
    written, never again), the song sounding, the DSP never muted; the press
    does not also leave the title; no frame is missed after; and at a clean
    frame the screen is the title picture to the pixel."""
    button = ("start", "a", "b")[SKIPS.index(beat) % 3]
    with Run(pack, tmp_path) as r:
        r.beat0().to(frame(beat))
        w = r.play_writes()
        r.m.advance(1, pad1={button: True})
        for _ in range(12):
            if r.scene() == TITLE and r.phase() == 0:
                break
            r.m.advance(1)
            assert not r.muted()
        else:
            raise AssertionError("no title 12 frames after the press")
        assert r.play_writes() > w, "the track was not stopped"
        w = r.play_writes()
        r.m.advance(2)
        t, f = r.u16("ES_FGT_TI", "title"), r.m.ppu_frame_count()
        heard = 0
        while r.u16("ES_FGT_TI", "title") != CLEAN_T:
            r.m.advance(1)
            heard += r.voices()
            assert r.m.ppu_frame_count() - f < 200
        assert r.m.ppu_frame_count() - f == CLEAN_T - t, "frames were missed on the title"
        assert heard > 60, "the title's song does not sound"
        assert r.scene() == TITLE and r.phase() == 0 and r.play_writes() == w and not r.muted()
        want = TN.screen(TN.build(ASSETS), r.u16("ES_FGT_TIE", "title", 2))
        bad = np.any((r.shot().astype(int) >> 3) != want, axis=2)
        assert not bad.any(), f"{bad.sum()} pixels differ from the title picture"


# --- O6: nothing to play ----------------------------------------------------------------------------
@pytest.mark.parametrize("case", ["no-files", "bad-header", "no-track", "empty-region", "old-cpu"])
def test_without_a_film_it_is_the_standard_intro_frame_for_frame(pack, tmp_path, case):
    """VRAM, CGRAM and OAM of the enhanced ROM and of the standard one, equal on
    every frame from the title scene's first to well past the intro's end, and
    the screens at a few; no track is started."""
    d = tmp_path / "e"
    d.mkdir()
    shutil.copy(ROM, d / "gt.sfc")
    if case == "old-cpu":
        # the whole film is there, but the processor is one version too old for it.
        # The emulator's is version 2 (the other tests see the film play on it), so
        # the ROM's minimum goes up by one: lda $4210 / and #$000F / cmp #2 / bcc
        rom, gate = (d / "gt.sfc").read_bytes(), bytes.fromhex("AD1042290F00C9020090")
        assert rom.count(gate) == 1
        (d / "gt.sfc").write_bytes(rom.replace(gate, gate[:7] + b"\x03" + gate[8:]))
        os.symlink(pack.with_suffix(".msu"), d / "gt.msu")
        shutil.copy(pack.with_name("gt-1.pcm"), d / "gt-1.pcm")
    elif case != "no-files":
        b = bytearray(pack.with_suffix(".msu").read_bytes()[:V.HDR_BYTES + 65536])
        if case == "bad-header":
            b[4] ^= 1
        if case == "empty-region":
            struct.pack_into("<H", b, 12 if REGION == "ntsc" else 18, 0)
        (d / "gt.msu").write_bytes(b)
        if case != "no-track":
            shutil.copy(pack.with_name("gt-1.pcm"), d / "gt-1.pcm")

    def trace(rom, build):
        out, shots = [], []
        with Run(rom, tmp_path, build) as r:
            while not (r.scene() == TITLE and r.u16("ES_SM_FRAME") == 1):
                r.m.advance(1)
                assert r.m.ppu_frame_count() < 400
            for k in range(330):
                if k % 55 == 50:
                    shots.append(r.shot())
                    continue
                out.append(tuple(hashlib.md5(r.m.read_region(x)).hexdigest()
                                 for x in (M.SnesVideoRam, M.SnesCgRam, M.SnesSpriteRam)))
                r.m.advance(1)
            return out, shots, r.play_writes()
    a, sa, _ = trace(STD, "fgt")
    b, sb, starts = trace(d / "gt.sfc", "fgt_msu1")
    diff = [k for k, (x, y) in enumerate(zip(a, b)) if x != y]
    assert not diff, f"{len(diff)} frames differ, first {diff[:5]}: {a[diff[0]]} / {b[diff[0]]}"
    assert all((x == y).all() for x, y in zip(sa, sb))
    assert starts <= 2, "a track was started"


# --- O8: PAL ---------------------------------------------------------------------------------------
@pytest.mark.skipif(REGION == "pal", reason="this is the PAL half")
@pytest.mark.parametrize("test", [
    "test_only_the_emblem_is_lit_from_power_on_to_its_stop",
    "test_nothing_but_the_title_is_lit_when_it_arrives",
    "test_the_emblem_stands_from_its_stop_through_picture_0",
    "test_a_late_first_picture_is_seen",
    "test_every_picture_goes_up_whole_in_order_on_its_frame",
    "test_one_wrong_picture_on_the_screen_is_seen",
    "test_the_title_and_its_hook_land_on_beat_126",
    "test_a_press_goes_straight_to_the_settled_title",
    "test_without_a_film_it_is_the_standard_intro_frame_for_frame"])
def test_pal(test):
    r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider",
                        f"{__file__}::{test}"], cwd=SUPERFORGE, text=True, capture_output=True,
                       env={**os.environ, "SF_REGION": "pal", "FGT_OPENING_BUILT": "1",
                            "SF_MESEN_HOME": os.environ.get("SF_MESEN_HOME", "/tmp/mesen") + "_pal"})
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
