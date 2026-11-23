"""forge_gt (SUPERFORGE GT) — the image, the title, and the career's front end.

runtime: ~1 min (a dozen short powered-on sessions; no race is driven here).

What each test READS (CLAUDE.md "a test name is a contract"):

  * uploads are compared at their DESTINATION against an independent source:
    BG1 tiles / map and CGRAM against the art converter's output files, the
    turntable's OBJ slot against the car frame in the ROM image, the battery
    against the block in work RAM;
  * text is read from the BG3 TILEMAP IN VRAM (what the PPU will draw), never
    from the WRAM shadow the menu writes;
  * stat bars are read from the BG2 PANEL MAP in VRAM and decoded tile by
    tile;
  * money and the garage are read from the save block — they are the career,
    and the text read above shows the same numbers on screen.

State cycles driven: the title's prompt through two whole blinks; a purchase
refused, made, and refused again (already fitted); a battery kept across a
power cycle and a battery corrupted before one.
"""
import os
import re
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
import play  # noqa: E402

sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import gen_game_data as CAT  # noqa: E402  (the catalogue's own source)

SV_CREDITS, SV_CAR, SV_PROG, SV_CARS, SV_BEST = 4, 8, 9, 12, 36
SV_NAME, SV_OPT = 48, 51
# the save format's version (forge_gt.inc FGT_SAVE_VERSION) is the magic
# word's high byte: 'F' then the version. The previous format is the version
# before it (2: tuning phase 1, before its remediation re-tiered the lists;
# the first format had 'G' there, "FG")
SAVE_VERSION = D.equates(D.SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["FGT_SAVE_VERSION"]
MAGIC = bytes([ord("F"), SAVE_VERSION])
MAGIC_WORD = ord("F") | SAVE_VERSION << 8
OLD_VERSION = SAVE_VERSION - 1
OLD_MAGIC_WORD = ord("F") | OLD_VERSION << 8
# the block's size (64 until format 4 added each circuit's best lap) and a
# byte past the bests that no field uses (summed, as every byte of the block)
SV_SIZE = D.equates(D.SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["SV_SIZE"]
SHOTS_DIR = D.SUPERFORGE / "build" / "fgt" / "frontend_shots"     # (int17b) the mark's screenshots
SV_SPARE = SV_SIZE - 2


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def levels(model: int, parts=()) -> list:
    """A car's five stat levels with parts fitted, from the catalogue source
    (not from the ROM): the expectation side of every bar and price check."""
    # (tuning phase 1: only the parts its class takes count, and each level
    # stops at the car's ceiling)
    cls = CAT.CARS[model][1]
    lv = list(CAT.CARS[model][6])
    for p in parts:
        if cls in CAT.fits(p):
            lv = [a + b for a, b in zip(lv, CAT.PARTS[p][3])]
    return [min(c, max(0, v)) for v, c in zip(lv, CAT.ceilings(model))]


def bar_tiles(s: Session, bar: int) -> list:
    """One stat bar as drawn: its eight panel tiles' names (STAT_FE, STAT_F_FT,
    ...) read from the panel map in VRAM."""
    pan = D.equates(D.ASSETS / "fgt_ui_panels.inc")
    names = {v: k[len("FGT_PANEL_STAT_"):] for k, v in pan.items() if k.startswith("FGT_PANEL_STAT_")}
    base = s.at("ES_V_FGT_PAN_MAP", "menu")
    words = s.vram_words(base + (22 + bar) * 32 + 22, 8)
    out = []
    for w in words:
        tile = w & 0x3FF
        assert tile in names, f"bar {bar}: panel tile {tile} is not a STAT tile"
        out.append(names[tile])
    return out


def bar_segments(s: Session, bar: int) -> list:
    """One stat bar as drawn: 16 segment states read from the panel map in
    VRAM. 'F' lit, 'G' gained, 'L' lost, 'E' empty, 'X' closed (past the
    car's ceiling). The tick that marks the ceiling is bar_cap's."""
    out = []
    for t in bar_tiles(s, bar):
        out += [p[0] for p in (t.split("_") if "_" in t else list(t))]
    return out


def bar_cap(s: Session, bar: int) -> list:
    """The segments of one bar that carry the ceiling's gold tick."""
    segs = []
    for t in bar_tiles(s, bar):
        segs += t.split("_") if "_" in t else list(t)
    return [i for i, p in enumerate(segs) if p.endswith("T")]


# =============================================================================
# the image and the title
# =============================================================================
def test_the_image_is_a_6mb_exhirom_fastrom_cartridge_with_battery_ram():
    """The header where ExHiROM keeps it — $40FFC0, the upper half of the
    first slow bank, which the CPU reads at $00:FFC0 — and its copy at $FFC0
    (the ROM0 mirror), the same bytes; the checksum over the image as the
    cartridge mirrors it to the 8 MB the size byte declares (fullsnes: 4 MB +
    2 x the last 2 MB), written out here rather than taken from the tool."""
    rom = D.ROM.read_bytes()
    assert len(rom) == 6 * 1024 * 1024
    h = 0x40FFC0
    assert rom[h:h + 13] == b"SUPERFORGE GT"
    assert rom[h + 0x15] == 0x35, "map mode: ExHiROM, FastROM"
    assert rom[h + 0x17] == 0x0D, "ROM size byte: 8 MB, the power of two 6 MB rounds up to"
    assert rom[h + 0x16] == 0x02 and rom[h + 0x18] >= 0x01, "cartridge type: ROM + RAM + battery"
    assert rom[0xFFC0:0x10000] == rom[h:h + 0x40], "the header's copy at $FFC0 differs"
    assert rom[0x8000:0x10000] == rom[0x408000:0x410000], "bank $00 is not ROM0"
    csum = struct.unpack_from("<H", rom, h + 0x1E)[0]
    comp = struct.unpack_from("<H", rom, h + 0x1C)[0]
    assert csum ^ comp == 0xFFFF
    # (a complement/checksum pair's four bytes always sum to $1FE, so the
    # image summed as it stands is the sum with both pairs neutralised)
    total = sum(rom[:4 << 20]) + 2 * sum(rom[4 << 20:])
    assert csum == total & 0xFFFF, "the header checksum is not the mirrored sum of the image"


def test_title_image_tiles_map_and_palette_reach_the_ppu(tmp_path):
    """Asset upload, destination against source: the title's BG1 CHR and map
    in VRAM and all eight BG palettes in CGRAM equal the interface converter's
    files; and the frame really shows the picture."""
    with Session() as s:
        # the whole power-on intro, not skipped: the picture it settles on
        s.m.advance(s.g.intro_frames() + 150)
        assert s.g.intro_frame() == s.g.intro_frames()
        assert s.g.scene() == D.SCENE_TITLE
        chr_src = (D.ASSETS / "fgt_ui_title_chr.bin").read_bytes()
        got = s.vram(s.at("ES_V_FGT_SCR_CHR", "title"), len(chr_src))
        assert got == chr_src, "title CHR in VRAM differs from fgt_ui_title_chr.bin"
        map_src = (D.ASSETS / "fgt_ui_title_map.bin").read_bytes()
        assert s.vram(s.at("ES_V_FGT_SCR_MAP", "title"), len(map_src)) == map_src
        pal_src = struct.unpack("<128H", (D.ASSETS / "fgt_ui_title_pal.bin").read_bytes())
        assert s.cgram(0, 128) == pal_src
        img = s.screenshot(tmp_path / "title.png")
        colours = img.getcolors(maxcolors=4096)
        assert colours is not None and len(colours) >= 32, \
            f"the title frame shows {len(colours or [])} colours — not a picture"
        # the logo is bright on a dark sky: both ends of the range are on screen
        lum = sorted(sum(c) for _n, c in colours)
        assert lum[0] < 120 and lum[-1] > 600


def flecks(rgb, mask):
    """pixels in `mask` that are a one-pixel horizontal fleck: both horizontal
    neighbours the same colour and this pixel different — the ordered dither's
    signature, the detail a composite TV smears first."""
    c = rgb[:, 1:-1]
    left, right = rgb[:, :-2], rgb[:, 2:]
    f = (left == right).all(2) & (c != left).any(2)
    out = np.zeros(mask.shape, dtype=bool)
    out[:, 1:-1] = f
    return out & mask


def test_title_car_nose_in_vram_is_the_composite_proof_art():
    """Destination against the ART SOURCE (art/fgt/ui/src/title.png, the
    checked-in quantised picture, not the build's blobs): the title car's nose
    as the PPU will draw it — BG1 CHR and map read back from VRAM, the
    palettes from CGRAM, decoded — is the source picture's pixels exactly.
    And what VRAM holds there is the composite-proof art (the 2026-11 hood
    fix): no ordered dither — almost no one-pixel flecks inside the nose's
    matte, where the picture outside it keeps its dither."""
    sys.path.insert(0, str(SUPERFORGE / "art" / "fgt" / "ui"))
    import compose  # noqa: E402  (the nose's matte, as the quantiser used it)
    import ui_convert as U  # noqa: E402
    from PIL import Image
    with Session() as s:
        s.m.advance(s.g.intro_frames() + 150)
        assert s.g.scene() == D.SCENE_TITLE
        chr_b = s.vram(s.at("ES_V_FGT_SCR_CHR", "title"), 896 * 32)
        map_b = s.vram(s.at("ES_V_FGT_SCR_MAP", "title"), 32 * 28 * 2)
        pal_b = struct.pack("<128H", *s.cgram(0, 128))
    got = U.decode_screen(chr_b, map_b, pal_b).astype(int) >> 3
    src = Image.open(SUPERFORGE / "art" / "fgt" / "ui" / "src" / "title.png")
    idx = np.asarray(src)
    pal = np.array(src.getpalette()[:128 * 3], dtype=int).reshape(128, 3)
    pal = (pal * 31 + 127) // 255                  # the converter's 8-bit -> 5-bit rule
    want = np.where((idx % 16 == 0)[..., None], pal[0], pal[idx])
    nose = compose.nose_mask()
    assert nose.sum() > 2000, f"the nose's matte covers {nose.sum()} pixels — not the car"
    ys, xs = np.nonzero(nose)
    box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    bad = (got[box] != want[box]).any(2)
    assert not bad.any(), f"{bad.sum()} pixels of the car's nose in VRAM differ from src/title.png"
    inside = flecks(got, nose).sum() / nose.sum()
    ring = np.zeros_like(nose)
    ring[box] = True
    ring &= ~nose
    ring[:100] = False                      # the logo is drawn, not dithered
    outside = flecks(got, ring).sum() / max(1, ring.sum())
    assert inside < 0.03, f"{inside:.1%} of the nose is one-pixel flecks (dither)"
    assert outside > inside, "the fleck count does not tell dither from no dither here"


def test_press_start_blinks_in_vram_and_start_opens_the_career():
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(70)
        seen = []
        for _ in range(140):                 # more than two whole blinks
            s.m.advance(1)
            seen.append("PRESS START" in s.text())
        flips = sum(1 for a, b in zip(seen, seen[1:]) if a != b)
        assert flips >= 4, f"the prompt changed state {flips} time(s) in 140 frames"
        assert 0.4 < sum(seen) / len(seen) < 0.8, "on for 40 frames in every 64"
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        # whose career? an unformatted battery holds none
        rows = s.text_rows()
        assert "DRIVERS" in rows[2]
        assert str(CAT.START_CREDITS) not in rows[2], "no career is open yet: no purse to show"
        assert [r for r in rows[5:21] if "NEW GAME" in r] and "\n".join(rows[5:21]).count("NEW GAME") == 3
        s.g.pick_driver(0)
        rows = s.text_rows()
        assert "HOME" in rows[2]
        assert str(CAT.START_CREDITS) in rows[2], "a new career starts with its purse"
        body = "\n".join(rows[5:21])
        for item in ("RACE", "GARAGE", "DEALER", "TUNE SHOP", "OPTIONS", "SAVE"):
            assert item in body
        assert "NO CAR" in "\n".join(rows[21:27])


def test_no_uninitialised_memory_is_read_on_this_walk_through_every_page():
    """The kit's power-on rule, along ONE path (it is a path test, not a
    proof): title; every menu page BEFORE a car is owned — the tune shop with
    no car read uninitialised work RAM (audit-1 finding 8) —; dealer, garage,
    tune shop and SAVE with one; the events page; race enter, the lights and
    seven seconds of racing with all six cars. The detector counts a byte as
    read-before-write only while nothing has written it, so it is asked at
    HOME too, before an event is entered (writing US_EVENT would hide a read
    of it on the way — the debug-session audit's A-1)."""
    with Session(uninit=True) as s:
        g = s.g
        g.boot_to_home()
        assert not uninit_reads(s), f"uninitialised reads on the way to HOME: {uninit_reads(s)}"
        for row in (3, 1, 2):                    # TUNE SHOP, GARAGE, DEALER: no car
            g.home_pick(row)
            g.tap("down")
            g.tap("b", settle=70)
        g.buy_car(0)
        g.buy_part(5)
        g.home_pick(1)                           # GARAGE, with a car
        g.tap("b", settle=70)
        g.home_pick(play.HOME_OPTIONS)           # OPTIONS: both of them, and back
        g.tap("a")
        g.tap("down")
        g.tap("a")
        g.tap("a")
        g.tap("up")
        g.tap("a")
        g.tap("b", settle=70)
        g.home_pick(play.HOME_SAVE)              # SAVE (the cursor stays on it)
        g.tap("down")                            # ...and wraps back to RACE
        g.enter_event(0)
        s.m.advance(600, pad1={"b": True})
        bad = uninit_reads(s)
        assert not bad, f"uninitialised reads: {bad}"


def uninit_reads(s: Session) -> dict:
    """Addresses read so far that nothing had written first (per memory type,
    the first eight) — as of now: a byte written later drops out."""
    return {k: sorted(v)[:8] for k, v in s.m.get_uninitialized_reads().items() if v}


def test_start_pressed_while_the_title_song_loads_gives_the_same_menu(tmp_path):
    """Audit-1 finding 3. For its first second and a half the title is still
    loading its song, and the audio loader runs with the direct page on its
    I/O ports. An NMI landing there wrote the frame flags onto PPU registers
    and the menu's text layer came up four pixels high. START at any moment
    must give the picture a late START gives — pixel for pixel."""
    def home_after_start_at(frame, name):
        with Session() as s:
            s.m.advance(frame)
            s.g.tap("start")                     # (the intro: skipped)
            assert s.g.intro_frame() == s.g.intro_frames()
            s.g.tap("start")
            s.g.wait_scene(D.SCENE_MENU)
            s.g.pick_driver(0)                   # a new career, through to HOME
            s.m.advance(30)
            # the turntable is empty and nothing animates on a new career's HOME
            return s.screenshot(tmp_path / f"{name}.png"), s.text_rows()
    ref_img, ref_text = home_after_start_at(200, "late")
    assert "HOME" in ref_text[2]
    for frame in (6, 20, 45, 70):
        img, text = home_after_start_at(frame, f"start_{frame}")
        assert text == ref_text, f"START at frame {frame}: the text surface differs"
        a, b = img.tobytes(), ref_img.tobytes()
        diff = sum(1 for i in range(0, len(a), 3) if a[i:i + 3] != b[i:i + 3])
        assert diff == 0, f"START at frame {frame}: {diff} pixels differ from a late START"


def test_the_tune_shop_without_a_car_shows_nothing_fitted():
    """Audit-1 finding 8: with no car the list drew parts in the fitted
    colour from whatever was in memory."""
    green = D.equates(D.ASSETS / "fgt_ui_pal.inc")["FGT_TEXT_GREEN"]
    with Session() as s:
        s.g.boot_to_home()
        s.g.home_pick(3)
        for _ in range(3):
            rows = s.text_rows()
            assert "TUNE SHOP" in rows[2] and "NO CAR" in "\n".join(rows[21:27])
            for r in range(6, 20):
                for c in range(15, 30):
                    if rows[r][c] != " ":
                        assert s.text_attr(r, c) != green, f"row {r} is drawn as fitted: {rows[r]!r}"
            before_sav = s.g.sav()
            s.g.tap("a", settle=20)              # buying needs a car
            assert s.g.sav() == before_sav
            for _ in range(7):
                s.g.tap("down")


# =============================================================================
# the dealer and the garage
# =============================================================================
def test_a_new_career_cannot_race_without_a_car():
    with Session() as s:
        s.g.boot_to_home()
        s.g.tap("a", settle=80)              # RACE, with an empty garage
        assert s.g.scene() == D.SCENE_MENU
        assert "HOME" in s.text_rows()[2], "RACE opened the events page without a car"


def test_buying_a_car_takes_its_price_and_puts_it_on_the_turntable():
    name, _cls, hp, kg, _drv, price, _st = CAT.CARS[0]
    with Session() as s:
        s.g.boot_to_home()
        s.g.set_options(mph=False)                 # km/h (a new career on this NTSC console starts at mph: units seat)
        s.g.buy_car(0)
        sav = s.g.sav()
        assert s.g.credits() == CAT.START_CREDITS - price
        assert sav[SV_CAR] == 0 and sav[SV_CARS] == 0, "garage slot 0 holds model 0"
        rows = s.text_rows()
        assert str(CAT.START_CREDITS - price) in rows[2]
        detail = "\n".join(rows[21:27])
        assert name in detail and f"{hp}HP" in detail.replace(" ", "") \
            and f"{kg}KG" in detail.replace(" ", "")
        # ---- the turntable: two sprites, one SHOWROOM frame, its own palette ---
        s.m.advance(12)
        car = s.shown(0, 2)
        assert len(car) == 2 and all(c["large"] for c in car), f"turntable sprites: {car}"
        meta = D.show_meta()
        gx, gy = meta["screen"]["home"]                  # the turntable's centre (the art's)
        assert sorted(c["x"] for c in car) == [gx - meta["anchor_x"], gx - meta["anchor_x"] + 32]
        assert {c["y"] + 1 for c in car} == {gy - (meta["anchor_y"] - D.SHOW_TOP)}, \
            "the car's ground point is not on the turntable's centre"
        have = s.u16("ES_FGT_SH", "menu", 6)             # the frame the slot holds
        angle = have & 0x7F
        vram = D.slot_tiles_vram(s, s.at("ES_V_FGT_SH_CHR", "menu"), 0, 8, 4)
        assert vram == D.show_frame_art(0, angle), \
            f"the OBJ slot does not hold model 0's showroom frame for angle {angle}"
        pal_src = struct.unpack("<16H", s.rom_blob("ES_R_FGT_CAR_PAINTS", 0, 32))
        assert s.cgram(128, 16)[1:] == pal_src[1:], "OBJ palette 0 is not the model's own"


@pytest.mark.parametrize("page,model", [("garage", 0), ("garage", 6), ("shop", 6), ("dealer", 3)])
def test_the_turntable_turns_through_every_stored_angle_inside_its_frame(page, model):
    """State cycle: a full turn, on each page that has a turntable (the
    garage's and the dealer's room, and the tune shop's — another backdrop).
    Every one of the 33 stored frames is seen in the slot, each compared
    against the artist's strip; the sprites are drawn both plain and mirrored
    — the other half of the circle; and at EVERY position the car's own pixels
    stay on the turntable's side of the picture: left of the list panel and
    above the detail panel. (The owner's report: the cars, drawn from the
    race's from-above frames, hung over the bottom of the frame as they
    turned.) A slot that does not hold its frame is excused only while that
    frame's upload is still staged."""
    panel_left, panel_top = 14 * 8, 21 * 8       # MENU_BOX 14,5,.. and MENU_BOX 1,21,..
    with Session() as s:
        s.g.boot_to_home()
        if page == "dealer":
            s.g.poke_career(credits=0, model=0, prog=0)
            s.g.home_pick(2)
            for _ in range(model):               # the dealer lists the models in order
                s.g.tap("down")
            assert str(CAT.CARS[model][5]) in "\n".join(s.text_rows()[21:27]), "not the model the cursor is on"
        else:
            s.g.poke_career(credits=0, model=model, prog=0)
            s.g.home_pick(1 if page == "garage" else 3)
        seen, flips = set(), set()
        box = [255, 255, 0, 0]
        for _ in range(64 * 4 + 16):
            s.m.advance(1)
            have = s.u16("ES_FGT_SH", "menu", 6)
            if have == 0xFFFF or not s.shown(0, 2):
                continue
            staged = s.u16("ES_FGT_SH", "menu", 8) or s.u16("ES_FGT_SH", "menu", 16)
            car = s.shown(0, 2)
            flips |= {c["hflip"] for c in car}
            vram = D.slot_tiles_vram(s, s.at("ES_V_FGT_SH_CHR", "menu"), 0, 8, 4)
            if vram != D.show_frame_art(model, have & 0x7F):
                assert staged, f"the slot does not hold model {model}'s frame {have & 0x7F} and nothing is staged"
                continue
            seen.add(have & 0x7F)
            x0, y0, x1, y1 = D.show_opaque_box(s)
            box = [min(box[0], x0), min(box[1], y0), max(box[2], x1), max(box[3], y1)]
        assert seen == set(range(33)), f"frames never shown intact: {sorted(set(range(33)) - seen)}"
        assert flips == {False, True}, "the car was never drawn mirrored"
        assert box[0] >= 8 and box[2] < panel_left - 4 and box[3] < panel_top - 4, \
            f"the car's pixels cover x {box[0]}..{box[2]}, y {box[1]}..{box[3]}: over a panel"


SEAT_L, SEAT_R, LAMP, TRIM = 6, 8, 12, 14         # the SPARRA RS's seats; lamp white, trim grey
# FGT_SHOTS=<dir>: also keep the screenshots the seat tests read (for the owner)
SHOTS = Path(os.environ.get("FGT_SHOTS", "/nonexistent"))


def show_helmet(angle: int, seat: int) -> list:
    """The SPARRA RS's helmet in seat `seat` (palette entry 6: the car's left
    seat, 8: its right) in showroom frame `angle`, as (column, row) pixels of
    the 64 x 48 art box: the largest 4-connected patch of that entry in the
    ARTIST'S strip (art/fgt/cars/showroom/frames)."""
    from PIL import Image
    px = Image.open(D.SHOW_ART / "frames" / "show_car1.png").load()
    pts = {(x, y) for y in range(48) for x in range(64) if px[angle * 64 + x, y] == seat}
    best, seen = [], set()
    for p0 in sorted(pts):
        if p0 in seen:
            continue
        cur, stack = [], [p0]
        seen.add(p0)
        while stack:
            x, y = stack.pop()
            cur.append((x, y))
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q in pts and q not in seen:
                    seen.add(q)
                    stack.append(q)
        if len(cur) > len(best):
            best = cur
    return best


def turntable_seats(s: Session, mph: bool, tmp_path: Path, tag: str, shots: dict) -> tuple:
    """One full turn of the SPARRA RS on the turntable now showing. At every
    frame whose slot holds its showroom frame intact (nothing staged): the
    car's two sprites carry one flip, and OBJ palette 0 in CGRAM has lamp
    white in the entry of the driver's seat (the car's left with mph, its
    right with km/h; the flip exchanges the two figures) and trim grey in the
    other. At the views named in `shots` (angle, flip) the SCREENSHOT is read
    where the artist's strip puts each helmet (mirrored with the sprites):
    the driver's all lamp white, the other's all trim grey; from behind the
    white helmet lies wholly on the units' side of the car's centre line.
    Returns (frames checked, flips seen, views read)."""
    checked, flips, read = 0, set(), set()
    last, steady = None, 0
    for _ in range(64 * 4 * (2 if shots else 1) + 16):     # (two turns to read the views)
        s.m.advance(1)
        have = s.u16("ES_FGT_SH", "menu", 6)
        car = s.shown(0, 2)
        key = (have, tuple(c["hflip"] for c in car))
        steady = steady + 1 if key == last else 0
        last = key
        if have == 0xFFFF or len(car) != 2:
            continue
        if s.u16("ES_FGT_SH", "menu", 8) or s.u16("ES_FGT_SH", "menu", 16):
            continue                             # an upload or the palette in flight
        angle = have & 0x7F
        if D.slot_tiles_vram(s, s.at("ES_V_FGT_SH_CHR", "menu"), 0, 8, 4) != D.show_frame_art(1, angle):
            continue
        flip = car[0]["hflip"]
        assert car[1]["hflip"] == flip
        left, right = (SEAT_R, SEAT_L) if flip else (SEAT_L, SEAT_R)
        drv, empty = (left, right) if mph else (right, left)
        cg = s.cgram(128, 16)
        assert cg[drv] == cg[LAMP] and cg[empty] == cg[TRIM], \
            (f"{tag} angle {angle} flip {flip}: entries {SEAT_L}/{SEAT_R} are "
             f"{cg[SEAT_L]:04x}/{cg[SEAT_R]:04x}, white {cg[LAMP]:04x} grey {cg[TRIM]:04x}")
        checked += 1
        flips.add(flip)
        if (angle, flip) not in shots or (angle, flip) in read or steady < 1:
            continue                             # (the capture spends a frame: checked after)
        img = s.screenshot(tmp_path / f"{tag}_{angle}_{int(flip)}.png")
        if s.u16("ES_FGT_SH", "menu", 6) != have or s.shown(0, 2)[0]["hflip"] != flip:
            continue                             # it turned under the capture
        x0 = min(c["x"] for c in car)
        y0 = car[0]["y"]                         # drawn on line y + 1 = crop row y (as the race's)
        xs = []
        for seat, colour in ((drv, LAMP), (empty, TRIM)):
            want = D.rgb555(cg[colour])
            helmet = show_helmet(angle, seat)
            assert len(helmet) >= 8, f"the art's seat-{seat} helmet at angle {angle} is {len(helmet)} px"
            wrong = []
            for x, y in helmet:
                sx, sy = x0 + (63 - x if flip else x), y0 + y - D.SHOW_TOP
                got = img.getpixel((sx, sy))
                if got != want:
                    wrong.append((sx, sy, got))
                if seat == drv:
                    xs.append(sx)
            assert not wrong, (f"{tag} angle {angle} flip {flip}: {len(wrong)} of {len(helmet)} "
                               f"seat-{seat} helmet pixels are not {want}: {wrong[:4]}")
        if angle == 0:                           # from behind: the car's left is the picture's left
            assert (max(xs) < x0 + 32) if mph else (min(xs) >= x0 + 32), \
                f"{tag}: from behind the white helmet covers x {min(xs)}..{max(xs)}, centre {x0 + 32}"
        if SHOTS.is_dir():
            img.save(SHOTS / f"{tag}_a{angle}{'_flipped' if flip else ''}.png")
        read.add((angle, flip))
    return checked, flips, read


@pytest.mark.parametrize("mph", [True, False], ids=["mph", "kmh"])
def test_the_dealers_sparra_rs_seats_its_driver_on_the_units_side(mph, tmp_path):
    """The owner: the SPARRA RS's driver on the left with mph, on the right
    with km/h — on the DEALER's turntable too, all the way round: every intact
    frame of a full turn checked in OAM and CGRAM (both flips), and the
    screenshot read from behind (angle 0), from a quarter (8) and from the
    mirrored three-quarter view (angle 8 flipped: the turntable's angle 56)."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=0, model=0, prog=0)
        s.g.set_options(mph=mph)
        s.g.home_pick(2)                         # DEALER
        s.g.tap("down")                          # the SPARRA RS
        assert str(CAT.CARS[1][5]) in "\n".join(s.text_rows()[21:27]), "not the SPARRA RS (its price)"
        views = {(0, False), (8, False), (8, True)}
        checked, flips, read = turntable_seats(s, mph, tmp_path, f"dealer_{'mph' if mph else 'kmh'}", views)
        assert checked > 150 and flips == {False, True}, (checked, flips)
        assert read == views, f"views read: {sorted(read)}"


def test_changing_units_moves_the_driver_at_the_next_draw(tmp_path):
    """OPTIONS' SPEED changes the seat: a career whose SPARRA RS is on HOME's
    turntable with mph shows the driver on the car's left; SPEED changed to
    km/h on OPTIONS and back to HOME, the same turntable shows him on the
    right — CGRAM and OAM through a full turn each way — and back to mph,
    on the left again."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=0, model=1, prog=0)
        s.g.set_options(mph=True)
        s.g.tap("down")
        s.g.tap("up", settle=30)                 # (HOME redraws with the car)
        for mph in (True, False, True):
            assert bool(s.g.sav()[SV_OPT] & play.OPT_MPH) == mph
            checked, flips, _ = turntable_seats(s, mph, tmp_path, "home", set())
            assert checked > 150 and flips == {False, True}, (mph, checked, flips)
            s.g.home_pick(play.HOME_OPTIONS)
            s.g.tap("a")                         # SPEED: the other unit
            s.g.tap("b", settle=30)
            assert s.u8("US_PAGE") == play.MP_HOME


def test_a_car_the_player_cannot_afford_is_refused():
    with Session() as s:
        s.g.boot_to_home()
        s.g.home_pick(2)                     # DEALER
        for _ in range(7):
            s.g.tap("down")                  # AEGIR LM, 250,000
        assert CAT.CARS[7][0] in s.text() and "250000" in s.text()
        before = s.g.sav()
        s.g.tap("a", settle=40)
        assert s.g.sav() == before, "a refused purchase changed the career"
        assert "DEALER" in s.text_rows()[2]


def owned(s: Session) -> list:
    sav = s.g.sav()
    return [sav[SV_CARS + i * 6] for i in range(4)]


def test_the_garage_fills_says_so_sells_and_the_choice_is_saved():
    """Audit-1 findings 9 and 24. Four slots: a fifth car is refused WITH A
    REASON; the garage page picks the car in use (and that is written to the
    battery at once); Y sells a car for the dealer's share of its price, its
    slot is free again, and the dealer sells into it."""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=900000)
        for model in (0, 1, 2, 3):
            g.buy_car(model)
        assert owned(s) == [0, 1, 2, 3] and g.sav()[SV_CAR] == 3
        # ---- a fifth: refused, and the page says why -------------------------
        g.home_pick(2)
        for _ in range(5):
            g.tap("down")
        assert "GARAGE FULL" in s.text()
        full = g.sav()
        g.tap("a", settle=40)
        assert g.sav() == full and "DEALER" in s.text_rows()[2]
        g.tap("b", settle=70)
        # ---- the garage: use slot 1; the battery knows at once ----------------
        g.home_pick(1)
        rows = "\n".join(s.text_rows())
        for model in (0, 1, 2, 3):
            assert CAT.CARS[model][0] in rows
        g.tap("down")
        assert "A: USE" in s.text() and "Y: SELL" in s.text()
        g.tap("a", settle=30)
        assert g.sav()[SV_CAR] == 1
        at = s.at("ES_S_FGT_SAVE_RAM")
        assert s.battery_bytes()[at:at + SV_SIZE] == g.sav(), "the choice was not saved"
        assert CAT.CARS[1][0] in "\n".join(s.text_rows()[21:27])
        # ---- sell the car in use: money back, slot free, another car in use ---
        g.home_pick(1)
        g.tap("down")
        price = CAT.CARS[1][5] * CAT.SELL_PERCENT // 100 // 10 * 10
        assert str(price) in s.text()
        c0 = g.credits()
        before = g.sav()
        # a sale asks twice (audit-2 N14): the first Y only arms it, and any
        # other press takes it back
        g.tap("y", settle=20)
        assert g.sav() == before and "SURE? Y:" in s.text() and str(price) in s.text()
        g.tap("up", settle=20)
        assert "SURE?" not in s.text() and "Y: SELL" in s.text()
        g.tap("down", settle=20)
        g.tap("y", settle=20)                    # (armed again, for this slot)
        assert g.sav() == before and "SURE? Y:" in s.text()
        g.tap("y", settle=20)
        assert g.credits() == c0 + price
        assert owned(s) == [0, 255, 2, 3] and g.sav()[SV_CAR] == 0
        assert "- EMPTY -" in s.text_rows()[8]
        assert s.battery_bytes()[at:at + SV_SIZE] == g.sav()
        g.tap("y", settle=20)                    # an empty slot sells nothing,
        g.tap("y", settle=20)                    # however often it is asked
        assert g.credits() == c0 + price and owned(s) == [0, 255, 2, 3]
        g.tap("b", settle=70)
        # ---- and the dealer sells into the free slot ---------------------------
        g.home_pick(2)
        for _ in range(5):
            g.tap("down")
        assert "A: BUY" in s.text()
        g.tap("a", settle=30)
        assert owned(s) == [0, 5, 2, 3]


def test_the_only_car_is_not_for_sale():
    """Audit-2 N1, with the pad and nothing else: a new career buys the
    cheapest car and two cheap parts, and then tries to sell the car. Sixty
    per cent of its price would leave 6,100 credits, no car, and a cheapest car
    at 6,500 — nothing to race, nothing to buy, saved. The only car is not for
    sale: the garage says so, Y does nothing however often it is pressed, the
    battery is untouched, and the career races on."""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.buy_car(0)
        g.buy_part(9)
        g.buy_part(12)
        left = g.credits()
        cheapest = min(c[5] for c in CAT.CARS)
        would = left + CAT.CARS[0][5] * CAT.SELL_PERCENT // 100 // 10 * 10
        assert would < cheapest, "this is not the case the rule exists for any more"
        g.home_pick(1)
        before = g.sav()
        at = s.at("ES_S_FGT_SAVE_RAM")
        assert "YOUR ONLY CAR" in s.text() and "Y: SELL" not in s.text()
        for _ in range(3):
            g.tap("y", settle=20)
        assert g.sav() == before and owned(s)[0] == 0 and g.credits() == left
        assert s.battery_bytes()[at:at + SV_SIZE] == before
        assert "SURE?" not in s.text()
        g.tap("b", settle=70)
        g.enter_event(0)                         # and the career goes on
        assert g.scene() == D.SCENE_RACE
    # with a second car in the garage the first is for sale again
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=900000)
        g.buy_car(0)
        g.home_pick(1)
        assert "YOUR ONLY CAR" in s.text()
        g.tap("b", settle=70)
        g.buy_car(1)
        g.home_pick(1)
        assert "Y: SELL" in s.text() and "YOUR ONLY CAR" not in s.text()
        g.tap("y", settle=20)
        g.tap("y", settle=20)
        assert owned(s) == [255, 1, 255, 255] and g.sav()[SV_CAR] == 1
        g.tap("down", settle=20)
        assert "YOUR ONLY CAR" in s.text()


def test_save_reports_on_its_own_line():
    """Audit-1 finding 18: SAVED used to be printed over the detail line."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.home_pick(play.HOME_SAVE)
        rows = s.text_rows()
        assert "NO CAR - VISIT THE DEALER" in rows[22], rows[22]
        assert "SAVED" in rows[26] and "SAVED" not in rows[22]


def test_the_champion_mark_sits_on_clear_backdrop_on_home_and_drivers():
    """(int17b) The CHAMPION mark's cells, every pixel row of them, hold no
    panel, tab or backdrop-ring art: the mark is not drawn over anything.
    Read from screenshots of the same page with and without a mark (SV_CHAMP
    11: the longest, "CHAMP MAX 9X", fills every cell the mark can take):
      * without it, no pixel of the 12 x 8 cell block (row FGEN_MARK_ROW,
        columns FGEN_MARK_END_COL - 11 .. FGEN_MARK_END_COL) is brighter
        than BRIGHT — and the instrument is shown to see art: the credits
        box's bottom edge on the line above the block and the list panel's
        top border on the line below are, in those same columns;
      * with it, every pixel of the block is the page's own pixel there or
        one of the green text set's colours (CGRAM), and the green fill is
        drawn (no sprite or layer over the text).
    On HOME, and on DRIVERS after a power cycle (the slot's career)."""
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    end = D.SUPERFORGE / "engine" / "features" / "fgt_end" / "fgt_end.asm"
    mk = {m.group(1): int(m.group(2)) for m in re.finditer(r"^(FGEN_MARK_\w+)\s*=\s*(\d+)", end.read_text(), re.M)}
    row, last, wide = mk["FGEN_MARK_ROW"], mk["FGEN_MARK_END_COL"], mk["FGEN_MARK_WIDE"]
    x0, x1, y0 = (last + 1 - wide) * 8, (last + 1) * 8, row * 8
    inc = D.equates(D.SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
    green = D.equates(D.ASSETS / "fgt_ui_pal.inc")["FGT_TEXT_GREEN"]
    BRIGHT = 200                                   # R + G + B, 8-bit each

    def block(img):
        return {(x, y): img.getpixel((x, y)) for x in range(x0, x1) for y in range(y0, y0 + 8)}

    def clear_then_marked(s, page, bare, marked):
        dark = [p for p, c in bare.items() if sum(c) > BRIGHT]
        assert not dark, f"{page}: art inside the mark's cells: {dark[:6]}"
        edge = max(sum(bare_full.getpixel((x, y0 - 1))) for x in range(x0, x1))
        border = max(sum(bare_full.getpixel((x, y0 + 8))) for x in range(x0, x1))
        assert edge > BRIGHT and border > BRIGHT, f"{page}: the instrument does not see the box / panel edges ({edge}, {border})"
        pal = {D.rgb555(w) for w in s.cgram(4 * green + 1, 3)}
        odd = [p for p, c in marked.items() if c != bare[p] and c not in pal]
        assert not odd, f"{page}: pixels in the mark's cells that are neither the page nor its green: {odd[:6]}"
        fill = D.rgb555(s.cgram(4 * green + 1, 1)[0])
        assert sum(1 for c in marked.values() if c == fill) >= 40, f"{page}: the mark's green fill is not drawn"

    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=40000, model=4, prog=11)
        g.home_pick(play.HOME_OPTIONS)
        g.tap("b", settle=40)
        bare_full = s.screenshot(SHOTS_DIR / "home_nomark.png")
        bare = block(bare_full)
        b = bytearray(g.sav())
        b[inc["SV_CHAMP"]] = 11
        s.m.write_bytes(W, s.at("US_SAV"), bytes(b))
        g.home_pick(play.HOME_OPTIONS)
        g.tap("b", settle=40)
        assert "CHAMP MAX 9X" in s.text_rows()[row]
        clear_then_marked(s, "HOME", bare, block(s.screenshot(SHOTS_DIR / "home_mark.png")))
        g.home_pick(play.HOME_SAVE)
    with Session(battery="keep") as s:
        g = s.g
        g.pass_intro(at=60)
        s.m.advance(28)
        g.tap("start")
        g.wait_scene(1)
        s.m.advance(20)
        g.tap("down", settle=20)                       # slot 2: a new game, no mark
        assert "CHAMP" not in s.text_rows()[row]
        bare_full = s.screenshot(SHOTS_DIR / "drivers_nomark.png")
        bare = block(bare_full)
        g.tap("up", settle=20)                         # slot 1: the career, its mark
        assert "CHAMP MAX 9X" in s.text_rows()[row]
        clear_then_marked(s, "DRIVERS", bare, block(s.screenshot(SHOTS_DIR / "drivers_mark.png")))


def test_menu_text_stays_inside_its_panels():
    """Audit-1 finding 18. Every page, every item scrolled into view: no
    glyph outside the four panels' insides, and none run on into the next
    row (a 16-character part name used to wrap to the left edge). One
    stated cell outside them: the tune shop's FITS caption (row 9, cols
    1..4), the label of the class badges' row, which is itself a row of
    sprites on the showroom wall (tuning phase 1's audit, A1-8) — on the
    tune shop's page only (tuning audit-2 A2-5: the exemption applied on
    every page, so a stray glyph there on HOME, the DEALER or the GARAGE
    would have passed). And (int10) the tune shop's FINAL row, the final
    drive the gearing added under the car (row 20, cols 2..14). And (int17,
    audit A1-2) the CHAMPION mark, one line under the credits box (row 4,
    cols 18..29: fgt_end.asm FGEN_MARK_ROW / _END_COL / _WIDE, its longest
    form "CHAMP MAX 9X"), on HOME and DRIVERS only — the career is given the
    highest mark (SV_CHAMP 11) so it is drawn wherever it would be."""
    panels = [(2, 12, 2, 2), (19, 29, 2, 2), (15, 29, 6, 19), (2, 29, 22, 26)]
    end = D.SUPERFORGE / "engine" / "features" / "fgt_end" / "fgt_end.asm"
    mk = {m.group(1): int(m.group(2)) for m in re.finditer(r"^(FGEN_MARK_\w+)\s*=\s*(\d+)", end.read_text(), re.M)}
    mark = (mk["FGEN_MARK_END_COL"] + 1 - mk["FGEN_MARK_WIDE"], mk["FGEN_MARK_END_COL"],
            mk["FGEN_MARK_ROW"], mk["FGEN_MARK_ROW"])
    sv_champ = D.equates(D.SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["SV_CHAMP"]
    fits = (1, 4, 9, 9)                          # the tune shop's FITS caption
    # (int10) ...and its FINAL row (int9 gearing: the final drive, a setting
    # shown on the showroom floor under the car, row 20 — menu.asm
    # MDA_FIN_ROW — "FINAL < STD >", cols 2..14), on the tune shop's page only
    final = (2, 14, 20, 20)

    def check(s, what, shop=False, home=False):
        allowed = panels + [fits, final] if shop else panels
        allowed = allowed + [mark] if home else allowed
        for r, row in enumerate(s.text_rows()):
            for c, ch in enumerate(row):
                if ch != " ":
                    assert any(c0 <= c <= c1 and r0 <= r <= r1 for c0, c1, r0, r1 in allowed), \
                        f"{what}: {ch!r} at row {r} col {c} is outside every panel: {row!r}"
    with Session() as s:
        g = s.g
        g.boot_to_home()
        check(s, "HOME, no car")
        b = bytearray(g.sav())
        b[sv_champ] = 11                         # (int17) the mark, MAX 9X
        s.m.write_bytes(W, s.at("US_SAV"), bytes(b))
        g.poke_career(credits=40000, model=4, prog=11)
        assert "CHAMP MAX 9X" in s.text_rows()[mark[2]]
        check(s, "HOME", home=True)
        for page, items in ((1, 4), (2, len(CAT.CARS)), (3, len(CAT.shop_rows(CAT.CARS[4][1])))):
            g.home_pick(page)
            for i in range(items):
                check(s, f"page {page} item {i}", shop=page == 3)
                g.tap("down")
            g.tap("b", settle=70)
        g.home_pick(0)                           # EVENTS
        for i in range(len(CAT.EVENTS)):
            check(s, f"EVENTS item {i}")
            g.tap("down")
    longest = max(len(n) for n in [c[0] for c in CAT.CARS] + [p[0] for p in CAT.PARTS]
                  + [e[0] for e in CAT.EVENTS])
    assert longest <= 14, "a catalogue name is wider than the list panel"


# =============================================================================
# the tune shop
# =============================================================================
def test_a_part_costs_its_price_sets_its_bit_and_is_marked_fitted():
    part = 5                                  # SPORT EXHAUST, 900
    with Session() as s:
        s.g.boot_to_home()
        s.g.buy_car(0)
        c0 = s.g.credits()
        s.g.home_pick(3)                     # TUNE SHOP
        for _ in range(CAT.shop_rows("C").index(part)):
            s.g.tap("down")
        assert "PRICE" in s.text() and str(CAT.PARTS[part][2]) in s.text()
        s.g.tap("a", settle=20)
        assert s.g.credits() == c0 - CAT.PARTS[part][2]
        mask = int.from_bytes(s.g.sav()[SV_CARS + 2:SV_CARS + 5], "little")
        assert mask == 1 << part
        assert "FITTED" in s.text()
        # a second press buys nothing
        s.g.tap("a", settle=20)
        assert s.g.credits() == c0 - CAT.PARTS[part][2]


def test_stat_bars_show_the_car_and_preview_what_a_part_would_change():
    """The bars are the panel map in VRAM. Before buying: the car's levels
    lit, the part's gain as GAINED segments. After: the new levels lit and
    nothing pending; the power and weight readouts preview the same part."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.set_options(mph=False)               # km/h (a new career on this NTSC console starts at mph: units seat)
        s.g.buy_car(0)
        s.g.poke_career(credits=90000)
        s.g.home_pick(3)
        base = levels(0)
        # ---- cursor on SPORT ECU (part 0): +1 ACC, not yet bought ----------
        s.m.advance(6)
        want = levels(0, [0])
        cap = CAT.ceilings(0)
        for bar in range(5):
            seg = bar_segments(s, bar)
            assert seg.count("F") == base[bar] + 1, f"bar {bar}: {seg}"
            assert seg.count("G") == want[bar] - base[bar], f"bar {bar}: {seg}"
            assert "L" not in seg
            # the ceiling: its tick on the capped level, closed segments past it
            assert bar_cap(s, bar) == [cap[bar]] and seg.count("X") == 15 - cap[bar], f"bar {bar}: {seg}"
        # ---- bought: the gain is now simply lit ------------------------------
        s.g.tap("a", settle=20)
        for bar in range(5):
            seg = bar_segments(s, bar)
            assert seg.count("F") == want[bar] + 1 and "G" not in seg, f"bar {bar}: {seg}"
        # ---- SPORT EXHAUST (part 5): +1 ACC, +1 HND, -6 kg -------------------
        # (tuning phase 1's remediation: no part takes a level away any more,
        # so no preview shows LOST segments; phase 2, A2-2: an exhaust's
        # promise is power, so its +1 moved from TOP to ACC)
        for _ in range(CAT.shop_rows("C").index(5)):
            s.g.tap("down")
        s.m.advance(6)
        have, ex = levels(0, [0]), levels(0, [0, 5])
        assert [b - a for a, b in zip(have, ex)] == [1, 0, 0, 0, 1] == list(CAT.PARTS[5][3])
        for bar in range(5):
            seg = bar_segments(s, bar)
            assert seg.count("F") == have[bar] + 1 and seg.count("G") == ex[bar] - have[bar], f"bar {bar}: {seg}"
            assert "L" not in seg
        # power and weight preview in the text layer
        hp0 = CAT.CARS[0][2] + CAT.PARTS[0][4]
        kg0 = CAT.CARS[0][3] + CAT.PARTS[0][5]
        flat = s.text().replace(" ", "")
        # ("~": the font's glyph 126, drawn as the "becomes" arrow — menu.asm MT_ARROW)
        assert f"WT{kg0}KG~{kg0 + CAT.PARTS[5][5]}" in flat
        assert f"PWR{hp0}HP~{hp0 + CAT.PARTS[5][4]}" in flat


def test_parts_are_bought_in_any_order():
    """The owner's play-test: the shop was "a fixed order of upgrading" — each
    part needed the one before it in its kind. Every part now stands alone:
    the LAST part of a kind is fitted on a stock car without the ones listed
    before it, nothing on the page says NEEDS, the price taken is that part's
    alone, and the car's stat bars move by that part's own line."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=90000, model=2)      # a HALCYON C: class B takes race parts
        s.g.home_pick(3)
        fitted = []
        for part in (2, 4, 11):                  # the third engine part, the second turbo, the third tyre
            name, _cat, price, _st, _hp, _kg, _tier = CAT.PARTS[part]
            assert "B" in CAT.fits(part)
            c0 = s.g.credits()
            rows = CAT.shop_rows("B")
            cur = s.u16("US_MCUR", "menu")
            for _ in range((rows.index(part) - cur) % len(rows)):
                s.g.tap("down")
            assert s.u16("US_MCUR", "menu") == rows.index(part) and name in s.text()
            assert "NEEDS" not in s.text(), f"{name}: the page still asks for another part first"
            s.g.tap("a", settle=20)
            fitted.append(part)
            mask = int.from_bytes(s.g.sav()[SV_CARS + 2:SV_CARS + 5], "little")
            assert mask == sum(1 << p for p in fitted), f"{name}: the car's parts are {mask:06x}"
            assert s.g.credits() == c0 - price, f"{name}: the price taken was not its own"
            # the car's five levels: the stock car's plus each fitted part's own
            # line, up to the car's ceilings
            want = [max(0, min(cap, base + sum(CAT.PARTS[q][3][k] for q in fitted)))
                    for k, (base, cap) in enumerate(zip(CAT.CARS[2][6], CAT.ceilings(2)))]
            got = [s.u16("US_LV", off=2 * k) for k in range(5)]
            assert got == want, f"after {name}: levels {got}, the catalogue says {want}"


def test_an_unaffordable_part_is_refused_and_says_so():
    with Session() as s:
        s.g.boot_to_home()
        s.g.buy_car(0)                       # 3,500 left
        s.g.home_pick(3)
        for _ in range(CAT.shop_rows("C").index(3) + 1):
            s.g.tap("down")
        for _ in range(1):
            s.g.tap("up")                    # TURBO KIT, 6,400
        assert "NOT ENOUGH" in s.text()
        before = s.g.sav()
        s.g.tap("a", settle=20)
        assert s.g.sav() == before


# =============================================================================
# the battery
# =============================================================================
def test_the_career_survives_a_power_cycle():
    with Session() as s:
        s.g.boot_to_home()
        s.g.buy_car(1)
        block = s.g.sav()
        assert block[:2] == MAGIC
        battery = s.m.read_bytes(D.SR, s.at("ES_S_FGT_SAVE_RAM"), SV_SIZE)
        assert battery == block, "the battery copy is not the career block"
    with Session(battery="keep") as s:
        s.g.boot_to_home()
        assert s.g.sav() == block, "the career read back differs from the one saved"
        rows = s.text_rows()
        assert str(CAT.START_CREDITS - CAT.CARS[1][5]) in rows[2]
        assert CAT.CARS[1][0] in "\n".join(rows[21:27])


def test_a_tampered_battery_starts_a_new_career():
    """A save whose numbers were changed without its checksum is not believed
    — not even partly: the whole career is replaced."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.buy_car(0)
        raw = bytearray(s.battery_bytes())
        at = s.at("ES_S_FGT_SAVE_RAM")
    assert raw[at:at + 2] == MAGIC
    raw[at + SV_CREDITS + 1] ^= 0x40         # richer, and the sum no longer holds
    with Session(battery=bytes(raw)) as s:
        s.g.boot_to_home()
        assert s.g.credits() == CAT.START_CREDITS
        assert s.g.sav()[SV_CAR] == 255, "a tampered save kept its garage"
        assert "NO CAR" in s.text()


def test_a_virgin_battery_starts_a_new_career():
    with Session(battery="virgin") as s:
        s.g.boot_to_home()
        assert s.g.credits() == CAT.START_CREDITS and s.g.sav()[SV_CAR] == 255
        assert s.g.sav()[:2] == MAGIC, "the new career was not written to the block"
        at = s.at("ES_S_FGT_SAVE_RAM")
        assert s.battery_bytes()[at:at + SV_SIZE] == s.g.sav(), "...nor to the battery"


# ---------------------------------------------------------------------------
# drivers (the battery's three careers), initials, options
# ---------------------------------------------------------------------------
def slot_block(s: Session, slot: int) -> bytes:
    """One career's SV_SIZE bytes of cartridge RAM."""
    at = s.at("ES_S_FGT_SAVE_RAM") + slot * SV_SIZE
    return s.battery_bytes()[at:at + SV_SIZE]


def believed(block: bytes) -> bool:
    """The save's own rule, worked out here from its description (design
    record: the magic 'F' + the format's version, and a checksum that is
    the magic plus every word
    from the credits on): would the game take these bytes for a career?"""
    words = struct.unpack(f"<{SV_SIZE // 2}H", block)
    return block[:2] == MAGIC and (MAGIC_WORD + sum(words[2:])) & 0xFFFF == words[1]


def to_drivers(s: Session):
    s.g.pass_intro()
    s.m.advance(90)
    s.g.tap("start")
    s.g.wait_scene(D.SCENE_MENU)
    assert s.u8("US_PAGE") == play.MP_FILE


def list_rows(s: Session) -> list:
    return [r[15:30].strip() for r in s.text_rows()[5:21] if r.strip()]


def test_three_drivers_keep_three_careers():
    """Each slot is its own career, under the initials it was started with:
    read back from cartridge RAM (the three career slots) and from the
    DRIVERS page's text after a power cycle."""
    with Session() as s:
        g = s.g
        g.boot_to_home(slot=0, name="JRX")
        g.buy_car(1)
        first = g.sav()
        assert bytes(first[SV_NAME:SV_NAME + 3]) == b"JRX"
        assert slot_block(s, 0) == first and believed(first)
        assert not believed(slot_block(s, 1)) and not believed(slot_block(s, 2))
    with Session(battery="keep") as s:
        g = s.g
        to_drivers(s)
        assert list_rows(s) == [">1  JRX", "2  NEW GAME", "3  NEW GAME"]
        detail = "\n".join(s.text_rows()[21:27])
        assert CAT.CARS[1][0] in detail, "the slot's car is not shown"
        assert str(CAT.START_CREDITS - CAT.CARS[1][5]) in detail, "...nor its purse"
        g.pick_driver(2, name="ZED")
        assert g.credits() == CAT.START_CREDITS and g.sav()[SV_CAR] == 255
        assert bytes(g.sav()[SV_NAME:SV_NAME + 3]) == b"ZED"
        assert slot_block(s, 2) == g.sav()
        assert slot_block(s, 0) == first, "a new career in slot 3 changed slot 1"
        assert not believed(slot_block(s, 1))
        g.buy_car(0)
        third = g.sav()
        assert slot_block(s, 2) == third and slot_block(s, 0) == first
    with Session(battery="keep") as s:
        to_drivers(s)
        assert list_rows(s) == [">1  JRX", "2  NEW GAME", "3  ZED"]
        s.g.pick_driver(0)
        assert s.g.sav() == first, "slot 1 read back differs from the career saved in it"
    with Session(battery="keep") as s:
        s.g.boot_to_home(slot=2)
        assert s.g.sav() == third, "slot 3 read back differs from the career saved in it"
        assert CAT.CARS[0][0] in "\n".join(s.text_rows()[21:27])


def test_erasing_a_driver_is_asked_twice_and_takes_only_that_one():
    with Session() as s:
        s.g.boot_to_home(slot=0)
    with Session(battery="keep") as s:
        s.g.boot_to_home(slot=1, name="BOB")
    with Session(battery="keep") as s:
        g = s.g
        to_drivers(s)
        one, two = slot_block(s, 0), slot_block(s, 1)
        assert believed(one) and believed(two) and not believed(slot_block(s, 2))
        assert "A:PLAY  Y:ERASE" in s.text()
        g.tap("y", settle=20)
        assert "SURE? Y: ERASE" in s.text() and slot_block(s, 0) == one
        g.tap("down", settle=20)                 # any other press takes the question back
        assert "SURE?" not in s.text()
        g.tap("y", settle=20)                    # ...so this asks about slot 2
        assert "SURE?" in s.text()
        g.tap("up", settle=20)
        g.tap("y", settle=20)                    # and this, about slot 1 again
        assert slot_block(s, 0) == one and slot_block(s, 1) == two, "one press erased a career"
        g.tap("y", settle=20)
        assert not believed(slot_block(s, 0)), "the second press did not erase the career"
        assert slot_block(s, 1) == two, "erasing slot 1 touched slot 2"
        assert list_rows(s) == [">1  NEW GAME", "2  BOB", "3  NEW GAME"]
        assert "START A NEW CAREER" in s.text()
        g.tap("y", settle=20)                    # an empty slot: nothing to ask
        assert "SURE?" not in s.text()
    with Session(battery="keep") as s:
        to_drivers(s)
        assert list_rows(s) == [">1  NEW GAME", "2  BOB", "3  NEW GAME"], "the erasure did not last"


def initials_on_screen(s: Session):
    """The NEW DRIVER page's letters as the text layer shows them: the three
    letters (row NM_ROW, every fourth column from 18) and which one sits
    between the chevrons (^ on the row above, v on the row below)."""
    rows = s.text_rows()
    cols = (18, 22, 26)
    letters = "".join(rows[9][c] for c in cols)
    marked = [i for i, c in enumerate(cols) if rows[8][c] == "^" and rows[10][c] == "v"]
    stray = [(r, c) for r in (8, 10) for c, ch in enumerate(rows[r]) if ch in "^v" and c not in cols]
    assert not stray, f"a chevron where no letter is: {stray}"
    return letters, marked


def test_initials_are_set_the_eras_way_up_down_letter_left_right_position():
    """The owner: "a simple entry screen where up-down changes the letter and
    left-right changes your position with Start to continue". Read from the
    text layer (the letters and the chevrons round the one being set) and
    from the career block; the battery is written only on START."""
    with Session() as s:
        g = s.g
        to_drivers(s)
        g.tap("a", settle=20)
        assert s.u8("US_PAGE") == play.MP_NAME and "NEW DRIVER" in s.text_rows()[2]
        assert str(CAT.START_CREDITS) not in s.text_rows()[2]

        def name():
            return bytes(g.sav()[SV_NAME:SV_NAME + 3])
        assert name() == b"AAA" and initials_on_screen(s) == ("AAA", [0])
        # up / down turn the letter being set, round the alphabet both ways
        g.tap("down", settle=6)
        assert name() == b"ZAA" and initials_on_screen(s) == ("ZAA", [0]), "down from A is Z"
        g.tap("up", settle=6)
        g.tap("up", settle=6)
        assert name() == b"BAA", "up from Z is A"
        # left / right move between the letters, and stop at either end
        g.tap("left", settle=6)
        assert initials_on_screen(s) == ("BAA", [0]), "left of the first letter moved"
        g.tap("right", settle=6)
        assert initials_on_screen(s) == ("BAA", [1])
        g.tap("up", settle=6)
        assert name() == b"BBA"
        g.tap("right", settle=6)
        g.tap("right", settle=6)
        assert initials_on_screen(s) == ("BBA", [2]), "right of the last letter moved"
        g.tap("down", settle=6)
        assert name() == b"BBZ" and initials_on_screen(s) == ("BBZ", [2])
        g.tap("left", settle=6)
        g.tap("up", settle=6)
        assert name() == b"BCZ", "after moving back, up changed a different letter"
        assert "BCZ" in s.text_rows()[22], "the initials are not shown in the strip as they are set"
        # A moves on too
        g.tap("a", settle=6)
        assert initials_on_screen(s)[1] == [2]
        # held, the letter repeats: a press, a pause, then every fourth frame
        s.m.advance(60, pad1={"up": True})
        s.m.advance(6)
        moved = (name()[2] - ord("Z")) % 26
        assert 9 <= moved <= 13, f"a second of holding up moved the letter {moved} places"
        assert s.u8("US_PAGE") == play.MP_NAME and not believed(slot_block(s, 0)), \
            "the driver was saved before START"
        # B: back to DRIVERS — and nothing was written to the battery
        g.tap("b", settle=20)
        assert s.u8("US_PAGE") == play.MP_FILE
        assert not believed(slot_block(s, 0)), "an abandoned driver was saved"
        assert list_rows(s) == [">1  NEW GAME", "2  NEW GAME", "3  NEW GAME"]
        # again: START finishes from any letter
        g.tap("a", settle=20)
        assert name() == b"AAA", "a new driver did not start from AAA"
        g.tap("up", settle=6)
        g.tap("start", settle=20)
        assert s.u8("US_PAGE") == play.MP_HOME and believed(slot_block(s, 0))
        assert slot_block(s, 0) == g.sav() and name() == b"BAA"
    # A on the last letter finishes too
    with Session() as s:
        g = s.g
        to_drivers(s)
        g.tap("a", settle=20)
        g.tap("a", settle=6)
        g.tap("a", settle=6)
        assert s.u8("US_PAGE") == play.MP_NAME and initials_on_screen(s)[1] == [2]
        g.tap("a", settle=20)
        assert s.u8("US_PAGE") == play.MP_HOME and believed(slot_block(s, 0))


def test_options_are_kept_with_the_career_and_mph_respells_the_tyres():
    def part_names(g, s):
        g.home_pick(3)                           # TUNE SHOP
        names = []
        for _ in range(len(ROWS)):
            names.append(next(r[1:] for r in list_rows(s) if r.startswith(">")))
            g.tap("down")
        g.tap("b", settle=70)
        return names
    ROWS = CAT.shop_rows("C")                    # a PICO 13's list (and B's, greyed)
    uk = [CAT.PARTS[p][0] for p in ROWS]
    us = [n.replace("TYRE", "TIRE") for n in uk]
    assert uk != us, "the list has no part whose spelling differs"
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.set_options(mph=False)                 # km/h (a new career on this NTSC console starts at mph: units seat)
        g.poke_career(credits=90000, model=0)
        assert part_names(g, s) == uk
        g.home_pick(play.HOME_OPTIONS)
        assert "OPTIONS" in s.text_rows()[2]
        assert list_rows(s) == [">SPEED   KM/H", "GEARS   AUTO", "LEVEL   NORMAL"]
        g.tap("a")
        assert list_rows(s) == [">SPEED   MPH", "GEARS   AUTO", "LEVEL   NORMAL"]
        assert g.sav()[SV_OPT] == play.OPT_MPH
        assert slot_block(s, 0) == g.sav(), "the option was not saved with the career"
        g.tap("down")
        g.tap("right")                           # left / right change it too
        assert list_rows(s) == ["SPEED   MPH", ">GEARS   MANUAL", "LEVEL   NORMAL"]
        assert g.sav()[SV_OPT] == play.OPT_MPH | play.OPT_MANUAL and slot_block(s, 0) == g.sav()
        g.tap("down")
        g.tap("right")                           # round 4: the difficulty
        assert list_rows(s) == ["SPEED   MPH", "GEARS   MANUAL", ">LEVEL   HARD"]
        assert g.sav()[SV_OPT] == play.OPT_MPH | play.OPT_MANUAL | play.OPT_HARD and slot_block(s, 0) == g.sav()
        g.tap("b", settle=30)
        assert s.u8("US_PAGE") == play.MP_HOME
        assert part_names(g, s) == us
    with Session(battery="keep") as s:
        g = s.g
        g.boot_to_home()
        assert g.sav()[SV_OPT] == play.OPT_MPH | play.OPT_MANUAL | play.OPT_HARD, "the options did not survive a power cycle"
        g.home_pick(play.HOME_OPTIONS)
        assert list_rows(s) == [">SPEED   MPH", "GEARS   MANUAL", "LEVEL   HARD"]
        g.tap("left")
        assert g.sav()[SV_OPT] == play.OPT_MANUAL | play.OPT_HARD
        g.tap("b", settle=30)
        assert part_names(g, s) == uk


def test_the_new_pages_text_stays_inside_the_panels():
    panels = [(2, 12, 2, 2), (19, 29, 2, 2), (15, 29, 6, 19), (2, 29, 22, 26)]

    def check(s, what):
        for r, row in enumerate(s.text_rows()):
            for c, ch in enumerate(row):
                if ch != " ":
                    assert any(c0 <= c <= c1 and r0 <= r <= r1 for c0, c1, r0, r1 in panels), \
                        f"{what}: {ch!r} at row {r} col {c} is outside every panel: {row!r}"
    with Session() as s:
        g = s.g
        to_drivers(s)
        check(s, "DRIVERS, empty")
        g.tap("a", settle=20)
        for i in range(3):
            check(s, f"NEW DRIVER letter {i}")
            g.tap("down")
        g.tap("start", settle=20)
        g.poke_career(credits=99999999, model=7)
        g.home_pick(play.HOME_OPTIONS)
        for i in range(3):
            check(s, f"OPTIONS item {i}")
            g.tap("a")
            check(s, f"OPTIONS item {i}, changed")
            g.tap("down")
    with Session(battery="keep") as s:
        g = s.g
        to_drivers(s)
        check(s, "DRIVERS, a rich career with a car")
        g.tap("y", settle=20)
        check(s, "DRIVERS, asking")


def test_a_slot_saved_by_the_previous_format_reads_as_new_game_and_is_overwritten():
    """The owner (tuning phase 1): no backward compatibility — the save block
    carries its format's version (the magic word's high byte, forge_gt.inc
    FGT_SAVE_VERSION), and a slot of any other version is an ordinary empty
    slot. A career exactly as the previous format wrote it (magic "F" and the
    previous version, its checksum good by that format's rule, a car) in slot 1, a
    current one in slot 2: DRIVERS shows slot 1 as NEW GAME and slot 2 as its
    initials; A on slot 1 goes to NEW DRIVER (a new career, not the old one:
    the starting purse, no car); finishing it writes slot 1 in the current
    format, byte for byte the block in work RAM, and leaves slot 2 untouched."""
    with Session() as s:
        g = s.g
        g.boot_to_home(slot=0, name="OLD")
        g.buy_car(1)
        g.tap("b", settle=70)                         # HOME -> DRIVERS (a save)
        g.pick_driver(1, name="CUR")
        cur = slot_block(s, 1)
        old = bytearray(slot_block(s, 0))
        raw = bytearray(s.battery_bytes())
        at = s.at("ES_S_FGT_SAVE_RAM")
    assert believed(cur) and believed(bytes(old))
    old[1] = OLD_VERSION                              # the previous format, re-stamped by its rule
    struct.pack_into("<H", old, 2, (OLD_MAGIC_WORD + sum(struct.unpack(f"<{SV_SIZE // 2 - 2}H", old[4:]))) & 0xFFFF)
    assert old[:2] == bytes([ord("F"), OLD_VERSION]) and not believed(bytes(old))
    raw[at:at + SV_SIZE] = old
    with Session(battery=bytes(raw)) as s:
        g = s.g
        to_drivers(s)
        assert list_rows(s) == [">1  NEW GAME", "2  CUR", "3  NEW GAME"], list_rows(s)
        detail = "\n".join(s.text_rows()[21:27])
        assert "START A NEW CAREER" in detail and "A: START" in detail, detail
        assert slot_block(s, 0) == bytes(old), "reading the slot wrote it"
        g.pick_driver(0, name="NEW")                 # NEW DRIVER, then HOME
        sav = g.sav()
        assert bytes(sav[SV_NAME:SV_NAME + 3]) == b"NEW"
        assert g.credits() == CAT.START_CREDITS and sav[SV_CARS] >= len(CAT.CARS), \
            "the old career's purse or car came back"
        assert slot_block(s, 0) == sav and believed(slot_block(s, 0)), \
            "the first save did not write the slot in the current format"
        assert slot_block(s, 1) == cur, "the other career was touched"


def test_holding_left_or_right_on_options_chooses_once():
    """Audit-5 A5-10: held, left / right flipped the option every fourth frame
    and saved each time; and both flipped it rather than choosing. Now right
    chooses the second value (MPH, MANUAL), left the first, held or not, and
    the battery holds what the page shows — and a press that changes nothing
    writes nothing."""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.set_options(mph=False)                 # km/h (a new career on this NTSC console starts at mph: units seat)
        g.home_pick(play.HOME_OPTIONS)
        assert g.sav()[SV_OPT] == 0
        spare = s.at("ES_S_FGT_SAVE_RAM") + SV_SPARE    # a spare byte of slot 1's block
        for key, want, refused in (("right", play.OPT_MPH, False), ("right", play.OPT_MPH, True),
                                   ("left", 0, False), ("left", 0, True)):
            if refused:
                # a press that changes nothing must write nothing: seed the
                # battery's spare byte, which a save would overwrite with the
                # block's (audit-6 A6-7: the test could not see such a write)
                s.m.write_bytes(D.SR, spare, b"\xA5")
            s.m.advance(60, pad1={key: True})
            s.m.advance(10)
            assert g.sav()[SV_OPT] == want, f"a second of {key} held left the option {g.sav()[SV_OPT]}"
            if refused:
                assert s.m.read_bytes(D.SR, spare, 1) == b"\xA5", f"{key} changed nothing and still saved"
                s.m.write_bytes(D.SR, spare, bytes([g.sav()[SV_SPARE]]))
            assert slot_block(s, 0) == g.sav()
        g.tap("down")
        s.m.advance(60, pad1={"right": True})
        s.m.advance(10)
        assert g.sav()[SV_OPT] == play.OPT_MANUAL and list_rows(s) == ["SPEED   KM/H", ">GEARS   MANUAL", "LEVEL   NORMAL"]


# =============================================================================
# round 4: weights in the career's units
# =============================================================================
def lb(kg: int) -> int:
    """The rule the record states, worked out here from its definition: a
    pound is 0.45359237 kg exactly; round to the nearest pound, a half up."""
    from fractions import Fraction
    return int(Fraction(kg) / Fraction("0.45359237") + Fraction(1, 2))


def weight_line(s: Session):
    """(total, unit, preview total or None) off the detail strip's weight row
    as the PPU will draw it (BG3 in VRAM): `WT 1560KG ~1578` ("~" is the
    font's glyph 126, drawn as an arrow: menu.asm MT_ARROW)."""
    import re
    row = s.text_rows()[24][:18]
    m = re.fullmatch(r"\s*WT\s*(\d+)(KG|LB)\s*(?:~\s*(\d+))?\s*", row)
    assert m, f"no weight on the detail strip: {row!r}"
    return int(m.group(1)), m.group(2), (int(m.group(3)) if m.group(3) else None)


def test_every_weight_on_the_menus_is_in_the_careers_units():
    """The owner: "Switching to mph should also change from kg to lb on the
    weight menu." Every weight the menus show — the dealer's eight cars, the
    garage's car with parts on it, the tune shop's previews of its list — read off
    the text layer in both units, against weights summed from the catalogue
    source (tools/fgt/gen_game_data.py) and converted here by the stated rule.
    A preview's 'after' must be the very figure the garage shows once the
    part is on."""
    fitted = (4, 17)                                  # INTERCOOLER +12 kg, CARBON PANELS -90 kg
    mask = sum(1 << p for p in fitted)
    model = 3                                         # BISON V8, the heaviest car
    base = CAT.CARS[model][3] + sum(CAT.PARTS[p][5] for p in fitted)
    for mph in (False, True):
        unit, conv = ("LB", lb) if mph else ("KG", lambda k: k)
        with Session() as s:
            g = s.g
            g.boot_to_home()
            g.set_options(mph=mph)
            # ---- the dealer: each car's own weight ---------------------------
            g.home_pick(2)
            for car in CAT.CARS:
                s.m.advance(4)
                assert weight_line(s) == (conv(car[3]), unit, None), \
                    f"dealer, {car[0]} ({car[3]} kg), {unit}"
                g.tap("down")
            g.tap("b", settle=70)
            # ---- the tune shop: before, and the preview of each part ---------
            g.poke_career(credits=900000, model=model, parts=mask)
            g.home_pick(3)
            rows = CAT.shop_rows("B")                 # (its class's list)
            for p in rows:
                part = CAT.PARTS[p]
                s.m.advance(4)
                want_after = None if p in fitted or part[5] == 0 or "B" not in CAT.fits(p) \
                    else conv(base + part[5])         # (no preview for a part a B cannot take)
                assert weight_line(s) == (conv(base), unit, want_after), \
                    f"tune shop, {part[0]} ({part[5]:+d} kg) on a {base} kg car, {unit}"
                g.tap("down")
            # ---- buy the biggest saving; the garage shows what was previewed -
            for _ in range(rows.index(18)):           # (the list wrapped to its first row)
                g.tap("down")                         # STRIPPED SHELL, -120 kg
            s.m.advance(4)
            previewed = weight_line(s)[2]
            g.tap("a", settle=20)
            g.tap("b", settle=70)
            g.home_pick(1)
            s.m.advance(4)
            after = base + CAT.PARTS[18][5]
            assert weight_line(s) == (conv(after), unit, None) and previewed == conv(after), \
                f"garage after STRIPPED SHELL: {weight_line(s)}, previewed {previewed}"


# =============================================================================
# round 4: the title's code — a DEBUG session
# =============================================================================
CODE = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]
MP_RESULTS = 5                                       # scenes/menu.asm
SV_DAY, SVC_PARTS, SVC_REC, GARAGE = 10, 2, 6, 4


def enter(s: Session, presses, settle=3):
    for b in presses:
        s.g.tap(b, settle=settle)


def watch_pages(s: Session) -> list:
    """From now on, EVERY emulated frame of this session reads US_PAGE (work
    RAM) and fails the test the frame it is DRIVERS or NEW DRIVER: the
    session's advance is split into single frames (the pad is latched the
    same at every frame boundary either way, vendor/machine.py). Returns
    the list the pages are appended to, one per frame."""
    seen = []
    orig = s.m.advance
    at = s.at("US_PAGE")

    def advance(frames=1, pad1=None, pad2=None):
        for _ in range(frames):
            orig(1, pad1=pad1, pad2=pad2)
            page = s.m.read_bytes(W, at, 1)[0]
            assert page not in (play.MP_FILE, play.MP_NAME), \
                f"a DEBUG session showed page {page} (DRIVERS / NEW DRIVER) at frame {len(seen)}"
            seen.append(page)
        return s.m
    s.m.advance = advance
    return seen


def start_debug(s: Session) -> list:
    """Title: the code, then START, watched frame by frame (watch_pages) from
    the code's first press to HOME with the menu faded in. Returns the
    pages seen."""
    s.g.pass_intro()
    s.m.advance(90)
    seen = watch_pages(s)
    enter(s, CODE)
    s.m.advance(20)
    assert s.u8("US_CODE") == 1
    s.g.tap("start")
    s.g.wait_scene(D.SCENE_MENU)
    assert s.u8("US_PAGE") == play.MP_HOME, "the DEBUG session did not open on HOME"
    return seen


def debug_career(s: Session) -> bytes:
    """The career a DEBUG session opens on (work RAM): a fresh one, named
    DBG, every event open and the debug purse, its garage empty, and a slot
    (US_SLOT) that is none of the battery's three."""
    sav = s.g.sav()
    assert bytes(sav[SV_NAME:SV_NAME + 3]) == b"DBG", sav[SV_NAME:SV_NAME + 3]
    assert opened(sav) and purse(sav) == 5000000 and garage(sav) == []
    assert s.u8("US_SLOT") >= 3, f"the DEBUG career is in battery slot {s.u8('US_SLOT')}"
    return sav


def sfx_voices_live(s: Session) -> int:
    """How many of the two sound-effect voices have a live envelope (the audio
    DSP's own registers)."""
    r = s.m.read_bytes(D.MemoryType.SpcDspRegisters, 0, 128)
    return sum(1 for v in (6, 7) if r[v * 16 + 8] > 0)


def opened(sav: bytes) -> bool:
    """Every event open (the newest unlocked is the last) and the purse at
    least 5,000,000 CR."""
    return sav[SV_PROG] == len(CAT.EVENTS) - 1 and purse(sav) >= 5000000


def purse(sav: bytes) -> int:
    return int("".join(f"{x:02x}" for x in reversed(sav[SV_CREDITS:SV_CREDITS + 4])))


def garage(sav: bytes) -> list:
    """(model, parts mask) of each occupied garage record."""
    out = []
    for i in range(GARAGE):
        r = sav[SV_CARS + i * SVC_REC:SV_CARS + (i + 1) * SVC_REC]
        if r[0] < len(CAT.CARS):
            out.append((r[0], r[SVC_PARTS] | r[SVC_PARTS + 1] << 8 | r[SVC_PARTS + 2] << 16))
    return out


def debug_round(s: Session, before: bytes, model: int, part: int, what: str):
    """From HOME in a DEBUG session: buy a car, fit a part on it, race ROOKIE
    CUP 1 to the results, back to HOME, change an option. After every step
    ALL of cartridge RAM must still be `before`, byte for byte, while the
    career in work RAM shows each change."""
    g = s.g

    def kept(step):
        assert s.battery_bytes() == before, f"{what}: {step} wrote to the battery"
    sav = g.sav()
    assert opened(sav), f"{what}: the career was not opened"
    assert f"{purse(sav)}" in s.text_rows()[2], f"{what}: the purse on screen"
    kept("choosing the career")
    g.buy_car(model)
    assert model in [m for m, _p in garage(g.sav())], f"{what}: the car was not bought"
    kept("buying a car")
    g.buy_part(part)
    assert any(m == model and p & (1 << part) for m, p in garage(g.sav())), f"{what}: no part fitted"
    kept("fitting a part")
    day = struct.unpack_from("<H", g.sav(), SV_DAY)[0]
    cash = purse(g.sav())
    g.enter_event(0)
    place, _frames, _laps = g.drive()
    g.wait_scene(D.SCENE_MENU)
    assert s.u8("US_PAGE") == MP_RESULTS and "YOU FINISHED" in s.text(), f"{what}: no results"
    sav = g.sav()
    assert struct.unpack_from("<H", sav, SV_DAY)[0] == day + 1 and sav[SV_BEST] == place
    assert purse(sav) == cash + CAT.EVENTS[0][4][place - 1], f"{what}: the prize was not banked in RAM"
    kept("racing an event to the results")
    g.tap("a", settle=70)                            # RESULTS -> EVENTS
    g.tap("b", settle=70)                            # -> HOME
    assert s.u8("US_PAGE") == play.MP_HOME
    opt = g.sav()[SV_OPT]
    g.home_pick(play.HOME_OPTIONS)
    g.tap("a", settle=20)                            # SPEED changes over
    assert g.sav()[SV_OPT] == opt ^ play.OPT_MPH, f"{what}: the option did not change"
    kept("changing an option")
    g.tap("b", settle=70)
    assert s.u8("US_PAGE") == play.MP_HOME
    kept("leaving OPTIONS")
    rows = s.text_rows()
    g.tap("b", settle=70)                            # HOME: no DRIVERS to go back to
    assert s.u8("US_PAGE") == play.MP_HOME and s.u16("US_MRELOAD", "menu") == 0, \
        f"{what}: B on HOME left HOME"
    assert s.text_rows() == rows, f"{what}: B on HOME changed the screen"
    kept("B on HOME")


def test_the_code_starts_a_debug_session_that_never_writes_the_battery():
    """The owner: "Disable saving and don't save the career. That makes it
    play like a true debug mode where you have to buy the car you want to
    test out and upgrade it each time" — and: "Make sure these writes and
    prompts for profile setup are no-ops and get skipped when debug mode is
    active." With the code entered on the title (a fanfare on the DSP's
    effect voices, the gold line on the text layer) and a career already on
    the battery, START goes straight to HOME on a fresh career named DBG in
    work RAM (every event, 5,000,000 CR, an empty garage, no battery slot):
    DRIVERS and NEW DRIVER are never shown — US_PAGE is read at EVERY frame
    from the code's first press to the end of the session. That career is
    driven through a purchase, a part, a race to the results, an option and
    B on HOME (refused: nowhere to go back to): after every step
    all of cartridge RAM (2 KB) is byte-identical to before the code. After
    a power cycle the career on the battery loads exactly as it was and
    saving works again."""
    with Session() as s:                              # slot 1: an ordinary career with a car
        s.g.boot_to_home(slot=0, name="OWN")
        s.g.buy_car(1)
        raw = bytearray(s.battery_bytes())
        at = s.at("ES_S_FGT_SAVE_RAM")
    own = bytes(raw[at:at + SV_SIZE])
    assert believed(own) and not opened(own)
    with Session(battery=bytes(raw)) as s:
        g = s.g
        before = s.battery_bytes()
        g.pass_intro()
        s.m.advance(120)
        assert sfx_voices_live(s) == 0, "the title plays no effect before the code"
        assert "OPEN" not in s.text() and s.u8("US_CODE") == 0
        seen = watch_pages(s)
        enter(s, CODE)
        live = 0
        for _ in range(20):
            s.m.advance(1)
            live = max(live, sfx_voices_live(s))
        assert live >= 1, "the code landed in silence"
        assert "ALL CARS AND CIRCUITS OPEN" in s.text_rows()[24]
        assert s.text_attr(24, 3) == 1, "the line is not in the gold set"
        g.tap("start")
        g.wait_scene(D.SCENE_MENU)
        # ---- HOME at once, on the session's own career ---------------------
        assert s.u8("US_PAGE") == play.MP_HOME, "START in a DEBUG session did not open on HOME"
        rows = s.text_rows()
        assert "HOME" in rows[2] and "5000000" in rows[2], rows[2]
        assert "DBG" not in s.text(), "the session's initials are announced on HOME"
        assert "DEBUG MODE" in rows[16]
        assert "DRIVERS" not in s.text() and "NEW DRIVER" not in s.text()
        sav = debug_career(s)
        assert bytes(sav[SV_NAME:SV_NAME + 3]) != b"OWN", "the battery's career was opened"
        assert s.battery_bytes() == before
        debug_round(s, before, model=7, part=20, what="the DBG career")   # AEGIR LM + QUALI MAP (works)
        assert s.battery_bytes() == before
        assert len(seen) > 2000 and not {play.MP_FILE, play.MP_NAME} & set(seen)
    with Session(battery="keep") as s:                # power off and on
        g = s.g
        assert s.battery_bytes() == before, "cartridge RAM changed across the power cycle"
        to_drivers(s)
        assert s.u8("US_CODE") == 0
        assert list_rows(s) == [">1  OWN", "2  NEW GAME", "3  NEW GAME"]
        g.pick_driver(0)
        assert g.sav() == own, "the career does not load as it was before the code"
        assert "DEBUG MODE" not in s.text() and "SAVE" in s.text_rows()[16]
        g.home_pick(play.HOME_OPTIONS)                # an ordinary session saves again
        g.tap("a", settle=20)
        assert slot_block(s, 0) == g.sav() and believed(slot_block(s, 0))
        assert slot_block(s, 0)[SV_OPT] == own[SV_OPT] ^ play.OPT_MPH
        g.tap("b", settle=70)                         # ...and HOME's B is DRIVERS again
        g.tap("b", settle=70)
        assert s.u8("US_PAGE") == play.MP_FILE


def test_save_reads_debug_mode_greyed_and_out_of_reach_in_a_debug_session():
    """The owner: "Gray out the save option and have it say debug mode." The
    HOME list's last row, read from the text layer in VRAM (glyphs and each
    cell's palette field): in an ordinary session SAVE in white, reachable by
    the cursor, and A saves; in a DEBUG session DEBUG MODE in the dim set
    (the one locked events use), the cursor never lands on it, and nothing
    else on the menus says so."""
    dim = D.equates(D.ASSETS / "fgt_ui_pal.inc")["FGT_TEXT_DIM"]
    for debug in (False, True):
        with Session() as s:
            g = s.g
            if debug:
                start_debug(s)                     # (straight to HOME)
            else:
                g.pass_intro()
                s.m.advance(90)
                g.tap("start")
                g.wait_scene(D.SCENE_MENU)
                g.pick_driver(0)
            before = s.battery_bytes()
            row = s.text_rows()[16]
            attrs = [s.text_attr(16, c) for c in range(16, 26)]
            reached = set()
            for _ in range(13):
                g.tap("down")
                reached.add(s.u16("US_MCUR", "menu"))
                if debug:
                    assert s.text_rows()[16] == row, "the cursor reached the greyed row"
            if debug:
                assert row[15:].rstrip() == " DEBUG MODE", row
                assert attrs == [dim] * 10, f"DEBUG MODE is not greyed: {attrs}"
                assert reached == {0, 1, 2, 3, 4}, f"the cursor reached {sorted(reached)}"
                assert "SAVE" not in s.text()
                text = s.text()
                assert text.count("DEBUG") == 1, "a second notice"
                assert s.battery_bytes() == before
            else:
                assert row[15:].rstrip() == " SAVE", row
                assert attrs[:4] == [0] * 4 and "DEBUG" not in s.text()
                assert reached == {0, 1, 2, 3, 4, 5}
                while s.u16("US_MCUR", "menu") != 0:
                    g.tap("down")
                g.poke_career(credits=777777)          # (taps down, up: back on RACE)
                while s.u16("US_MCUR", "menu") != play.HOME_SAVE:
                    g.tap("down")
                assert s.text_rows()[16][15:20] == ">SAVE" and s.text_attr(16, 16) == 1
                g.tap("a", settle=20)
                assert "SAVED" in s.text_rows()[26]
                assert slot_block(s, 0) == g.sav() and purse(slot_block(s, 0)) == 777777


def test_no_uninitialised_memory_is_read_on_the_way_to_home_in_a_debug_session():
    """The kit's power-on rule in a DEBUG session (the walk test above holds
    it without the code): the code on the title with a career on the battery,
    START straight to HOME on the session's fresh DBG career (DRIVERS never
    shown), HOME drawn with DEBUG MODE, its cursor run round and B
    there (refused) — every place that asks whether this is a DEBUG session
    — and no byte of work RAM, cartridge RAM or video memory read that
    nothing had written. Asked at HOME, before an event is entered
    (US_EVENT, the byte after US_CODE, is first written there)."""
    with Session() as s:
        s.g.boot_to_home(slot=0, name="OWN")
        s.g.tap("b", settle=70)                       # HOME -> DRIVERS: saved
        bat = s.battery_bytes()
    with Session(battery=bat, uninit=True) as s:
        g = s.g
        start_debug(s)
        debug_career(s)
        assert "DEBUG MODE" in s.text_rows()[16] and "DBG" not in s.text()
        for _ in range(6):                            # home_count, round the list
            g.tap("down")
        g.tap("b", settle=20)                         # HOME's B: refused
        assert s.u8("US_PAGE") == play.MP_HOME
        bad = uninit_reads(s)
        assert not bad, f"uninitialised reads in a DEBUG session: {bad}"


def test_a_wrong_or_partial_code_opens_nothing():
    """Nine of the ten; the ten with one wrong press inside; the ten with the
    paddles swapped; the ten after two strays: none arms the code (work RAM),
    shows the line (VRAM) or opens the career begun after it (the save
    block) — and that career is saved to its slot as ever (cartridge RAM)."""
    for seq in (CODE[:9], CODE[:5] + ["left"] + CODE[5:], CODE[:8] + ["r", "l"],
                ["x"] + CODE[:3] + ["y"] + CODE[3:]):
        with Session() as s:
            s.g.pass_intro()
            s.m.advance(90)
            enter(s, seq)
            s.m.advance(10)
            assert s.u8("US_CODE") == 0 and "OPEN" not in s.text(), seq
            s.g.tap("start")
            s.g.wait_scene(D.SCENE_MENU)
            s.g.pick_driver(0)
            assert not opened(s.g.sav()) and s.g.credits() == CAT.START_CREDITS, seq
            assert slot_block(s, 0) == s.g.sav(), seq


def test_normal_title_and_menu_use_never_open_a_career():
    """START at once; 400 presses of every other button on the title, at
    random (a seeded script that does not contain the code); and the code's
    own presses made on DRIVERS, HOME and OPTIONS — the title is the only
    page that listens. Nothing arms, nothing opens, and the career is saved."""
    import random
    rnd = random.Random(4)
    keys = ["up", "down", "left", "right", "l", "r", "x", "y", "select"]
    junk = [rnd.choice(keys) for _ in range(400)]
    assert ",".join(CODE) not in ",".join(junk)
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(30)
        enter(s, junk, settle=1)
        assert s.u8("US_CODE") == 0 and "OPEN" not in s.text()
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        enter(s, CODE)                                 # on DRIVERS
        enter(s, ["up"] * s.u16("US_MCUR", "menu"))   # (back to the first slot)
        s.g.pick_driver(0)
        enter(s, ["l", "r"] * 3)                       # on HOME
        s.g.home_pick(play.HOME_OPTIONS)
        enter(s, ["l", "r", "up", "down"])
        assert s.u8("US_CODE") == 0 and not opened(s.g.sav())
        assert slot_block(s, 0) == s.g.sav() and believed(slot_block(s, 0))


# =============================================================================
# round 4: the title's effects
# =============================================================================
import title_fx as TF  # noqa: E402  (the effects' spec numbers and the art's logo)
import numpy as np  # noqa: E402


def title_picture():
    """The title as the converted art says the PPU draws it, 5-bit RGB."""
    return TF.picture_from(D.ASSETS)


def letters(pic5):
    """The logo's coloured letter pixels by the art's own logo module (what it
    painted, less its black outline) that the shine changes."""
    canvas = np.zeros((224, 256, 3), dtype=np.uint8)
    touched = TF.logo.draw(canvas, top=TF.LOGO_TOP)
    keys = np.zeros(touched.shape, dtype=bool)
    for c, lit in TF.SHINE_RAMP.items():
        if lit != c:                                   # (white stays white: no change to see)
            keys |= np.all(pic5 == np.array(c), axis=2)
    return touched & keys


def band(p0: int, top: int, lines: int):
    """The two bands' pixels, by the spec numbers: line top + i at position
    p0 - i // 2, a 12-px band, a 4-px gap, a 4-px band."""
    m = np.zeros((224, 256), dtype=bool)
    for i in range(lines):
        p = p0 - i // TF.BAND_SLOPE
        for a, w in ((p, TF.BAND_W1), (p + TF.BAND_W1 + TF.BAND_GAP, TF.BAND_W2)):
            lo, hi = max(a, 0), min(a + w, 256)
            if lo < hi:
                m[top + i, lo:hi] = True
    return m


def test_the_title_sweep_lights_the_letters_in_a_moving_slanted_band(tmp_path):
    """Screenshot pixels against the converted picture: through one sweep,
    every pixel of the logo's rows that differs is a letter pixel lit to its
    ramp colour, and the lit set is EXACTLY the letters inside the two bands
    at one position — a position that moves right 3 px a frame; after the
    sweep the rows are the picture's own. And the uploads: the OBJ tiles in
    VRAM and the OBJ palettes in CGRAM are the tool's files."""
    pic = title_picture()
    let = letters(pic)
    top, lines = 6, 64                                 # the letters' rows, 6..69
    assert let[:top].sum() == 0 and let[top + lines:].sum() == 0
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(40)
        assert s.vram(s.at("ES_V_FGT_TI_CHR", "title"), 8192) == (D.ASSETS / "fgt_title_fx.bin").read_bytes()
        pal = struct.unpack("<48H", (D.ASSETS / "fgt_title_fx_pal.bin").read_bytes())
        assert s.cgram(128, 32) == pal[:32]
        positions = []
        for k in range(14):
            img = np.array(s.screenshot(tmp_path / f"sw{k}.png")).astype(int) >> 3
            lit = np.zeros((224, 256), dtype=bool)
            lit[:90] = np.any(img[:90] != pic[:90], axis=2)
            if k == 13:
                assert not lit.any(), "the logo is not its own after the sweep"
                break
            s.m.advance(6)
            if not lit.any():
                positions.append(None)
                continue
            assert not (lit & ~let).any(), f"frame {k}: light off the letters"
            for y, x in zip(*np.nonzero(lit)):
                assert tuple(img[y, x]) == TF.SHINE_RAMP[tuple(pic[y, x])], \
                    f"frame {k}: ({x},{y}) is not its ramp colour"
            fits = [p for p in range(-80, 320) if np.array_equal(lit, let & band(p, top, lines))]
            assert fits, f"frame {k}: the lit pixels are not the letters inside two bands"
            positions.append(fits[0])
        seen = [p for p in positions if p is not None]
        assert len(seen) >= 8, f"the sweep was seen on {len(seen)} frames: {positions}"
        assert all(b - a == 7 * TF.SWEEP_STEP for a, b in zip(seen, seen[1:])), \
            f"the band does not move {TF.SWEEP_STEP} px a frame: {positions}"


def test_glints_pop_on_the_headlights_in_turn():
    """OAM over a whole cycle: four glints, each shown for one run of 18
    frames — small, medium, large (32x32), medium, small — 32 frames after the
    one before, centred where it belongs; the first two on the headlights,
    found here as the brightest clusters of the converted picture."""
    pic = title_picture()
    lum = pic.sum(axis=2)

    def centroid(x0, x1, y0, y1):
        reg = lum[y0:y1, x0:x1]
        ys, xs = np.nonzero(reg >= reg.max() - 7)
        return xs.mean() + x0, ys.mean() + y0
    lamps = [centroid(40, 75, 110, 140), centroid(90, 125, 110, 140)]
    runs = {k: [] for k in range(4)}
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(30)
        for f in range(256):
            s.m.advance(1)
            o = s.oam()
            for k in range(4):
                e = o[6 + k]
                if e["y"] < 224:
                    half = 15 if e["large"] else 7
                    runs[k].append((f, e["tile"], e["large"], e["x"] + half, e["y"] + half))
        seq = ([TF.T_STAR_S] * 3 + [TF.T_STAR_M] * 3 + [TF.T_STAR_L] * 6
               + [TF.T_STAR_M] * 3 + [TF.T_STAR_S] * 3)
        starts = []
        for k, r in runs.items():
            frames = [f for f, *_ in r]
            assert frames and frames == list(range(frames[0], frames[0] + 18)), f"glint {k} shown on {frames}"
            assert [t for _f, t, *_ in r] == seq
            assert all(lg == (t == TF.T_STAR_L) for _f, t, lg, *_ in r)
            assert {(cx, cy) for *_x, cx, cy in r} == {TF.GLINT_SPOTS[k]}, f"glint {k} not centred"
            starts.append(frames[0])
        assert [b - a for a, b in zip(starts, starts[1:])] == [32, 32, 32]
        for k in (0, 1):
            cx, cy = TF.GLINT_SPOTS[k]
            assert abs(cx - lamps[k][0]) <= 2 and abs(cy - lamps[k][1]) <= 2, \
                f"glint {k} at {(cx, cy)}, the headlight at {lamps[k]}"


def test_press_start_glows_with_the_prompt_and_its_glow_turns(tmp_path):
    """The glow's six sprites are in OAM exactly on the frames the prompt is
    in VRAM; its eight colours in CGRAM are the wave turned, through all
    eight turns; and on screen the ring around the letters is drawn in those
    colours, and gone with the prompt."""
    pal = struct.unpack("<48H", (D.ASSETS / "fgt_title_fx_pal.bin").read_bytes())
    wave = list(pal[33:41])
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(70)
        turns = set()
        for f in range(130):
            s.m.advance(1)
            on = "PRESS START" in s.text()
            glow = [e for e in s.oam()[0:6] if e["y"] < 224]
            assert len(glow) == (6 if on else 0), f"frame {f}: prompt {on}, glow sprites {len(glow)}"
            cg = list(s.cgram(161, 8))
            r = [k for k in range(8) if cg == wave[k:] + wave[:k]]
            assert r, f"frame {f}: the glow colours are not the wave turned"
            turns.add(r[0])
        assert turns == set(range(8)), f"the wave took only turns {sorted(turns)}"
        cols = {(w & 31, (w >> 5) & 31, w >> 10) for w in wave}
        seen, prev = {}, None
        for _ in range(70):
            on = "PRESS START" in s.text()
            img = np.array(s.screenshot(tmp_path / "g.png")).astype(int) >> 3
            box = img[164:180, 76:172].reshape(-1, 3)
            if on == prev:                             # (not the frame it changes on:
                seen.setdefault(on, []).append(        #  the picture lags VRAM by one)
                    sum(1 for c in box if tuple(c) in cols))
            prev = on
        assert min(seen[True]) >= 100 and max(seen[False]) == 0, seen


def test_the_title_effects_fit_the_frame():
    """The frame-cost instrument (US_LOAD_V, the line the main loop finished
    on): 600 frames of the title, the song's load included, every effect
    running. No frame is missed (the effects' own frame count advances one a
    frame), and the work ends under 95% of a frame after VBlank begins; once
    the song is in, within 40 lines (round 4 measured 27 at most; the title
    before the effects, 16)."""
    with Session() as s:
        s.m.advance(8)                                  # past the enter frame
        s.g.pass_intro()                                # (the intro's own: test_forge_gt_intro)
        t0 = s.u16("ES_FGT_TI", "title")
        late, loaded = [], None
        tad_state = s.at("ES_TAD_BSS") + 2          # TadPrivate_state: $80+ once a song is in
        for i in range(600):
            s.m.advance(1)
            late.append((s.u16("US_LOAD_V") - 225) % 262)
            if loaded is None and s.m.read_bytes(W, tad_state, 1)[0] >= 0x80:
                loaded = i
        assert s.u16("ES_FGT_TI", "title") - t0 == 600, "a title frame was missed"
        assert max(late) < 249, f"a title frame ended {max(late)} lines after VBlank began"
        # "settled": from two frames after the driver reports the song in (the
        # load's length is the audio data's: the engine-audio round's rivals
        # made it ~3 frames longer, past the fixed 60 this used to assume)
        assert loaded is not None and loaded < 120, f"the title's song was not in by frame {loaded}"
        assert max(late[loaded + 2:]) <= 40, \
            f"a settled title frame took {max(late[loaded + 2:])} lines (the song in at frame {loaded})"
