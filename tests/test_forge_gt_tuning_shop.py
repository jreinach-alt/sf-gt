"""forge_gt (SUPERFORGE GT) — tuning phase 1 on the console: parts by class,
ceilings, and the class badges and part pictures.

runtime: ~3 min.

The owner: "we should have a smaller list of available tuning options for a
particular car, but there should be a cap on upgrades you can slap in before
you have to go to the next class of car" — and: "show sprites for what that
component looks like, and add a class indicator to the display that shows
what class of car it works for ... the class display to the dealer window as
well ... a fancier font styling for the class letter".

Every assertion reads what the console holds or shows: the BG3 text layer
in VRAM (glyphs and each cell's palette field), the career block and the
race's orders in work RAM, the stat bars' panel tiles in VRAM, OAM as the PPU
holds it, the sprites' tiles in VRAM against the ROM image, their palettes
in CGRAM against the ROM image, and the screenshot's pixels against the
sprite art decoded from VRAM through CGRAM. The expectations come from the
catalogue source (tools/fgt/gen_game_data.py: the tiers, the fits, the
ceilings), never from the ROM.
"""
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session  # noqa: E402
import play  # noqa: E402
import gen_game_data as CAT  # noqa: E402

SV_CARS = 12
ML_ROW0, ML_COL, ML_VISIBLE = 6, 16, 7      # scenes/menu.asm: the list's geometry
MD_ROW = 22
HOME_GARAGE, HOME_DEALER, HOME_SHOP = 1, 2, 3
# fgt_show.asm: where the tags' art sits in OBJ VRAM, and their palettes
T_BADGE, T_PARTS = 64, 192
PAL_BADGE, PAL_BDIM, PAL_PART, PAL_PDIM = 1, 2, 3, 4
BADGE_XY, PART_XY, MINI_XY = (8, 36), (60, 36), (44, 70)
# one model of each class: PICO 13 (C), HALCYON C (B), MERIDIAN GT (A), AEGIR LM (S)
ONE_OF_EACH = {"C": 0, "B": 2, "A": 5, "S": 7}


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def text_set(name: str) -> int:
    return D.equates(D.ASSETS / "fgt_ui_pal.inc")[f"FGT_TEXT_{name}"]


def mask(parts) -> int:
    return sum(1 << p for p in parts)


def to_shop(s: Session, model: int, parts=(), credits=900000):
    s.g.boot_to_home()
    s.g.poke_career(credits=credits, model=model, parts=mask(parts), prog=11)
    s.g.home_pick(HOME_SHOP)
    s.m.advance(4)


def cursor_to(s: Session, item: int):
    cur = s.u16("US_MCUR", "menu")
    while cur != item:
        s.g.tap("down" if item > cur else "up", settle=4)
        cur = s.u16("US_MCUR", "menu")
    s.m.advance(3)


def item_cell(s: Session, item: int) -> tuple:
    """The (row, col) of list item `item`'s first character, from the list's
    visible window (US_MTOP)."""
    top = s.u16("US_MTOP", "menu")
    assert top <= item < top + ML_VISIBLE, (item, top)
    return ML_ROW0 + 2 * (item - top), ML_COL


def part_name(p: int) -> str:
    return CAT.PARTS[p][0]


# ---- sprites: tiles, palettes, pixels ---------------------------------------
def decode_tile(b: bytes) -> list:
    """One 4bpp SNES tile (32 bytes) -> 8 rows of 8 pixel values."""
    out = []
    for y in range(8):
        p0, p1, p2, p3 = b[2 * y], b[2 * y + 1], b[16 + 2 * y], b[17 + 2 * y]
        out.append([((p0 >> (7 - x)) & 1) | (((p1 >> (7 - x)) & 1) << 1)
                    | (((p2 >> (7 - x)) & 1) << 2) | (((p3 >> (7 - x)) & 1) << 3) for x in range(8)])
    return out


def sprite_pixels(s: Session, tile: int, size: int) -> list:
    """A size x size sprite whose first tile is `tile`, decoded from OBJ VRAM
    (the 16-tile-wide grid; a sprite stays inside its name table)."""
    base = s.at("ES_V_FGT_SH_CHR", "menu")
    n = size // 8
    rows = [[0] * size for _ in range(size)]
    for ty in range(n):
        for tx in range(n):
            t = (tile & 0x100) | ((tile + tx + 16 * ty) & 0xFF)
            px = decode_tile(s.vram(base + t * 16, 32))
            for y in range(8):
                for x in range(8):
                    rows[ty * 8 + y][tx * 8 + x] = px[y][x]
    return rows


def sheet_tiles_rom(s: Session, claim: str, sheet_tile: int, size: int) -> bytes:
    """A sprite's tiles in the ROM blob (the converter's sheet, 16 tiles wide)."""
    blob = s.rom_blob(claim)
    n = size // 8
    return b"".join(blob[(sheet_tile + tx + 16 * ty) * 32:(sheet_tile + tx + 16 * ty) * 32 + 32]
                    for ty in range(n) for tx in range(n))


def sprite_tiles_vram(s: Session, tile: int, size: int) -> bytes:
    base = s.at("ES_V_FGT_SH_CHR", "menu")
    n = size // 8
    return b"".join(s.vram(base + ((tile & 0x100) | ((tile + tx + 16 * ty) & 0xFF)) * 16, 32)
                    for ty in range(n) for tx in range(n))


def check_on_screen(s: Session, img, spr: dict, size: int, what: str):
    """Every opaque pixel of the sprite (its tiles in VRAM, its palette in
    CGRAM) is that colour on the screenshot, at the sprite's place: OAM y is
    the crop's row (the PPU draws a sprite from the line after its Y, and
    the crop's row r is scanline r + 1: tests/frame_geometry.py)."""
    pal = s.cgram(128 + 16 * spr["pal"], 16)
    px = sprite_pixels(s, spr["tile"], size)
    opaque, wrong = 0, []
    for y in range(size):
        for x in range(size):
            v = px[y][x]
            if not v:
                continue
            opaque += 1
            sx, sy = spr["x"] + x, spr["y"] + y
            if 0 <= sx < 256 and 0 <= sy < 224:
                got = img.getpixel((sx, sy))
                if got != D.rgb555(pal[v]):
                    wrong.append((sx, sy, got, D.rgb555(pal[v])))
    assert opaque > size * size // 6, f"{what}: the sprite is nearly empty ({opaque} px)"
    assert not wrong, f"{what}: {len(wrong)} of {opaque} pixels differ, e.g. {wrong[:4]}"


def check_badge(s: Session, cls: str, what: str, tmp: Path):
    """The class badge: OAM 2, 32x32 at the badge's place, the class's tile
    and the badge palette; its tiles in VRAM the ROM's; the palettes in CGRAM
    the ROM's; and the screenshot showing it."""
    k = CAT.CLASSES.index(cls)
    spr = s.oam()[2]
    assert (spr["x"], spr["y"], spr["large"], spr["pal"], spr["prio"]) == (*BADGE_XY, True, PAL_BADGE, 3), \
        f"{what}: badge sprite {spr}"
    assert spr["tile"] == T_BADGE + 4 * k, f"{what}: the badge shows class {spr['tile']}, not {cls}"
    eq = D.equates(D.ASSETS / "fgt_badges.inc")
    assert sprite_tiles_vram(s, spr["tile"], 32) == sheet_tiles_rom(s, "ES_R_FGT_BADGES", eq[f"FGT_TAG_BADGE_{cls}"], 32)
    pal_rom = s.rom_blob("ES_R_FGT_TAGS_PAL")
    assert bytes(b for w in s.cgram(144, 64) for b in w.to_bytes(2, "little")) == pal_rom, \
        "the tags' palettes in CGRAM are not the ROM's"
    img = s.screenshot(tmp / f"badge_{what.replace(' ', '_')}.png")
    check_on_screen(s, img, spr, 32, what)


# =============================================================================
# the shop offers only what the car's class takes
# =============================================================================
@pytest.mark.parametrize("cls", list(ONE_OF_EACH))
def test_the_shop_greys_what_the_class_cannot_take_and_shows_each_parts_picture(cls, tmp_path):
    """One car of each class, the cursor walked through all twenty parts. For
    each: its row on the text layer in the dim set exactly when the car's
    class cannot take it (the cursor's gold otherwise), the detail strip's
    last line NOT FOR CLASS <x> or the purchase line; OAM 3 its picture (the
    part's own tile, the dimmed palette for a part the car cannot take) at
    the picture's place, its tiles in VRAM the ROM's; OAM 4..7 the four small
    class badges C B A S, each in the badge palette where the part fits and
    the dimmed one where not; and on a few, the screenshot."""
    model = ONE_OF_EACH[cls]
    dim, gold = text_set("DIM"), text_set("GOLD")
    eq = D.equates(D.ASSETS / "fgt_parts.inc")
    with Session() as s:
        to_shop(s, model)
        for p in range(len(CAT.PARTS)):
            cursor_to(s, p)
            fits = cls in CAT.fits(p)
            r, c = item_cell(s, p)
            row = s.text_rows()[r]
            assert row[c:c + len(part_name(p))] == part_name(p), (p, row)
            assert s.text_attr(r, c) == (gold if fits else dim), \
                f"{CAT.CARS[model][0]}: {part_name(p)} in palette {s.text_attr(r, c)}"
            last = s.text_rows()[MD_ROW + 4][2:17].strip()
            if fits:
                assert last == "A: BUY", f"{part_name(p)}: {last!r}"
            else:
                assert last == f"NOT FOR CLASS {cls}", f"{part_name(p)}: {last!r}"
                assert s.text_attr(MD_ROW + 4, 2) == dim
            oam = s.oam()
            pic = oam[3]
            want_tile = T_PARTS + eq[f"FGT_TAG_PART_{p}"]
            assert (pic["x"], pic["y"], pic["large"], pic["tile"], pic["pal"]) == \
                (*PART_XY, True, want_tile, PAL_PART if fits else PAL_PDIM), f"{part_name(p)}: {pic}"
            assert sprite_tiles_vram(s, pic["tile"], 32) == \
                sheet_tiles_rom(s, "ES_R_FGT_PARTS", eq[f"FGT_TAG_PART_{p}"], 32), part_name(p)
            for k, c2 in enumerate(CAT.CLASSES):
                m = oam[4 + k]
                assert (m["x"], m["y"], m["large"]) == (MINI_XY[0] + 16 * k, MINI_XY[1], False), m
                assert m["tile"] == T_BADGE + 64 + 2 * k
                assert m["pal"] == (PAL_BADGE if c2 in CAT.fits(p) else PAL_BDIM), \
                    f"{part_name(p)}: class {c2} badge in palette {m['pal']}"
            if p in (0, 2, 13, 19):
                img = s.screenshot(tmp_path / f"shop_{cls}_{p}.png")
                check_on_screen(s, img, pic, 32, f"{part_name(p)}'s picture")
                for k in range(4):
                    check_on_screen(s, img, oam[4 + k], 16, f"{part_name(p)}'s class {CAT.CLASSES[k]}")
        check_badge(s, cls, f"tune shop {cls}", tmp_path)


def test_a_part_the_car_cannot_take_is_never_sold_for_it():
    """A PICO 13 (class C) with money for anything: A on each race part —
    RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL —
    takes no credits, sets no bit in the car's parts mask, and saves nothing;
    A on a sport part it can take does all three."""
    with Session() as s:
        to_shop(s, 0)
        before_sav, before_bat = s.g.sav(), s.battery_bytes()
        race = [p for p in range(len(CAT.PARTS)) if "C" not in CAT.fits(p)]
        assert sorted(race) == [2, 4, 8, 11, 18]
        for p in race:
            cursor_to(s, p)
            s.g.tap("a", settle=20)
            assert s.g.sav() == before_sav, f"{part_name(p)} was sold to a class-C car"
            assert s.battery_bytes() == before_bat
        cursor_to(s, 3)                              # TURBO KIT: a sport part, a C takes it
        c0 = s.g.credits()
        s.g.tap("a", settle=20)
        sav = s.g.sav()
        assert s.g.credits() == c0 - CAT.PARTS[3][2]
        assert int.from_bytes(sav[SV_CARS + 2:SV_CARS + 5], "little") == 1 << 3


# =============================================================================
# the ceilings
# =============================================================================
def stat_bars(s: Session) -> list:
    """Each bar as (lit or gained segments, the ceiling tick's segment,
    closed segments), read from the panel map in VRAM."""
    pan = D.equates(D.ASSETS / "fgt_ui_panels.inc")
    names = {v: k[len("FGT_PANEL_STAT_"):] for k, v in pan.items() if k.startswith("FGT_PANEL_STAT_")}
    base = s.at("ES_V_FGT_PAN_MAP", "menu")
    out = []
    for bar in range(5):
        segs = []
        for w in s.vram_words(base + (22 + bar) * 32 + 22, 8):
            t = names[w & 0x3FF]
            segs += t.split("_") if "_" in t else list(t)
        lit = sum(1 for p in segs if p[0] in "FG")
        tick = [i for i, p in enumerate(segs) if p.endswith("T")]
        out.append((lit, tick, segs.count("X"), sum(1 for p in segs if p[0] == "G")))
    return out


def test_a_car_full_of_parts_stops_at_its_ceilings_in_the_garage_and_the_race():
    """A PICO 13 with every part it can take (fifteen; stock + their lines
    would be 10/5/11/11/14): its levels in work RAM (US_LV, the career's
    resolved car) are its ceilings, 4/2/5/5/9; the garage's bars are lit to
    the ceiling with the gold tick on it and closed past it; in the tune
    shop, one part short of the full list, the preview of the missing part
    gains nothing past a ceiling; and the race is handed the ceilings (the
    grid's car 0 levels, US_GRID). With the race parts' bits set as well
    (a mask the shop would never make), nothing changes."""
    cap = list(CAT.ceilings(0))
    valid = CAT.valid_parts(0)
    assert len(valid) == 15 and cap == [4, 2, 5, 5, 9]
    unclamped = [a + sum(CAT.PARTS[p][3][k] for p in valid) for k, a in enumerate(CAT.CARS[0][6])]
    assert all(u > c for u, c in zip(unclamped, cap)), unclamped
    with Session() as s:
        g = s.g
        g.boot_to_home()
        for parts in (valid, range(20)):
            g.poke_career(credits=0, model=0, parts=mask(parts), prog=11)
            g.home_pick(HOME_GARAGE)
            s.m.advance(4)
            assert [s.u16("US_LV", off=2 * k) for k in range(5)] == cap
            for k, (lit, tick, closed, gained) in enumerate(stat_bars(s)):
                assert (lit, tick, closed, gained) == (cap[k] + 1, [cap[k]], 15 - cap[k], 0), \
                    f"garage bar {k}: {(lit, tick, closed, gained)}, ceiling {cap[k]}"
            g.tap("b", settle=70)
        # one short: SPORT SPRINGS (+1 GRP, +2 HND) — both already at their ceiling
        g.poke_career(credits=900000, model=0, parts=mask(p for p in valid if p != 12), prog=11)
        g.home_pick(HOME_SHOP)
        cursor_to(s, 12)
        assert [lit - 1 for lit, *_r in stat_bars(s)] == cap and all(gn == 0 for *_r, gn in stat_bars(s)), \
            f"the preview passed a ceiling: {stat_bars(s)}"
        g.tap("b", settle=70)
        g.poke_career(credits=0, model=0, parts=mask(range(20)), prog=11)
        g.enter_event(0)
        grid = [s.m.read_u16(D.W, s.at("US_GRID") + 4 + 2 * k) for k in range(5)]
        assert grid == cap, f"the race was handed {grid}, the ceilings are {cap}"


# =============================================================================
# the badges on the dealer, the garage and the tune shop
# =============================================================================
def test_the_dealer_shows_each_cars_class_badge(tmp_path):
    """The dealer, each of the eight cars in turn: OAM 2 is its class's
    badge (C C B B B A A S), tiles from the ROM, the badge palette, and on
    the screenshot pixel for pixel; and its bars' ceiling ticks are the
    car's ceilings (how far it can be taken)."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.home_pick(HOME_DEALER)
        for m, car in enumerate(CAT.CARS):
            s.m.advance(6)
            check_badge(s, car[1], f"dealer {car[0]}", tmp_path)
            bars = stat_bars(s)
            assert [t for _l, t, _x, _g in bars] == [[c] for c in CAT.ceilings(m)], f"{car[0]}: {bars}"
            assert [lit - 1 for lit, *_r in bars] == list(car[6])
            s.g.tap("down", settle=4)


def test_the_garage_shows_the_class_of_the_car_shown(tmp_path):
    """The garage with an AEGIR LM in slot 1 and a BISON V8 in slot 2: the
    badge follows the car on the turntable — S, then B — and a page without
    a car (an empty slot) shows none."""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=0, model=7)
        sav = bytearray(g.sav())
        sav[SV_CARS + 6:SV_CARS + 12] = bytes([3, 255, 0, 0, 0, 0])
        s.m.write_bytes(D.W, s.at("US_SAV"), bytes(sav))
        g.home_pick(HOME_GARAGE)
        s.m.advance(4)
        check_badge(s, "S", "garage AEGIR LM", tmp_path)
        g.tap("down")
        s.m.advance(4)
        check_badge(s, "B", "garage BISON V8", tmp_path)
        g.tap("down")
        s.m.advance(4)
        assert s.oam()[2]["y"] >= 224 and not s.shown(2, 8), "an empty slot shows a badge"
        g.tap("b", settle=70)
        assert s.u8("US_PAGE") == play.MP_HOME
