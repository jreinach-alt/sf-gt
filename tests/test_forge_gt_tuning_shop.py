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
sys.path.insert(0, str(SUPERFORGE / "vendor"))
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
FITS_ROW, FITS_COL = 9, 1                   # menu.asm MN_FITS_*: the fits row's caption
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
    """The list cursor to ROW `item` (the tune shop's rows are its class's
    list: CAT.shop_rows; part_row turns a part into its row)."""
    cur = s.u16("US_MCUR", "menu")
    while cur != item:
        s.g.tap("down" if item > cur else "up", settle=4)
        cur = s.u16("US_MCUR", "menu")
    s.m.advance(3)


def part_row(model: int, p: int) -> int:
    """The tune shop's row of part p for this car (its class's list)."""
    return CAT.shop_rows(CAT.CARS[model][1]).index(p)


def levels_now(s: Session) -> list:
    """The career's resolved car (US_LV): what the menus show and the race is
    handed."""
    return [s.u16("US_LV", off=2 * k) for k in range(5)]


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
# the shop offers its class's list, then the next class's
# =============================================================================
def picture_of(p: int) -> tuple:
    """Part p's picture: (its first OBJ tile, the claim and sheet tile its art
    comes from, the lit and the dimmed palette). Parts 0..19 are on the parts'
    sheet; class S's works parts on the badges' (fgt_show.asm)."""
    if CAT.PARTS[p][6] == "WORKS":
        t = D.equates(D.ASSETS / "fgt_badges.inc")[f"FGT_TAG_PART_{p}"]
        return T_BADGE + t, "ES_R_FGT_BADGES", t, PAL_BADGE, PAL_BDIM
    t = D.equates(D.ASSETS / "fgt_parts.inc")[f"FGT_TAG_PART_{p}"]
    return T_PARTS + t, "ES_R_FGT_PARTS", t, PAL_PART, PAL_PDIM


@pytest.mark.parametrize("cls", list(ONE_OF_EACH))
def test_the_shop_lists_the_class_then_the_next_class_and_shows_each_parts_picture(cls, tmp_path):
    """One car of each class, the cursor walked through every row of its
    list. The rows are the class's own parts, then the next class's — and
    nothing else: no class below's (audit-1 A1-7) — each row the part's name
    on the text layer; the list wraps from its last row to its first. For
    each: the row in the dim set exactly when the car's class cannot take it
    (the cursor's gold otherwise), the detail strip's last line NOT FOR CLASS
    <x> or the purchase line; OAM 3 its picture (the part's own tile, the
    dimmed palette for a part the car cannot take) at the picture's place,
    its tiles in VRAM the ROM's; OAM 4..7 the four small class badges C B A
    S, each lit where the part fits and dimmed where not, captioned FITS
    (A1-8); and on a few, the screenshot."""
    model = ONE_OF_EACH[cls]
    rows = CAT.shop_rows(cls)
    k = CAT.CLASSES.index(cls)
    nxt = CAT.CLASSES[k + 1] if k + 1 < 4 else None
    assert rows == CAT.class_parts(cls) + [p for p in (CAT.class_parts(nxt) if nxt else [])
                                           if p not in CAT.class_parts(cls)]
    dim, gold = text_set("DIM"), text_set("GOLD")
    emq = D.equates(D.ASSETS / "fgt_badges.inc")
    with Session() as s:
        to_shop(s, model)
        for r, p in enumerate(rows):
            cursor_to(s, r)
            fits = cls in CAT.fits(p)
            rr, c = item_cell(s, r)
            row = s.text_rows()[rr]
            # (int21) the name as the career's unit spells it: with mph (a new
            # career's NTSC default since the units seat) TYRES reads TIRES
            shown = part_name(p)
            if s.g.sav()[play.SV_OPT] & play.OPT_MPH:
                shown = shown.replace("TYRES", "TIRES")
            assert row[c:c + len(shown)] == shown, (r, p, row)
            assert s.text_attr(rr, c) == (gold if fits else dim), \
                f"{CAT.CARS[model][0]}: {part_name(p)} in palette {s.text_attr(rr, c)}"
            last = s.text_rows()[MD_ROW + 4][2:17].strip()
            if fits:
                assert last == "A: BUY", f"{part_name(p)}: {last!r}"
            else:
                assert last == f"NOT FOR CLASS {cls}", f"{part_name(p)}: {last!r}"
                assert s.text_attr(MD_ROW + 4, 2) == dim
            assert s.text_rows()[FITS_ROW][FITS_COL:FITS_COL + 4] == "FITS"
            oam = s.oam()
            pic = oam[3]
            tile, claim, sheet_tile, lit, dimmed = picture_of(p)
            assert (pic["x"], pic["y"], pic["large"], pic["tile"], pic["pal"]) == \
                (*PART_XY, True, tile, lit if fits else dimmed), f"{part_name(p)}: {pic}"
            assert sprite_tiles_vram(s, pic["tile"], 32) == \
                sheet_tiles_rom(s, claim, sheet_tile, 32), part_name(p)
            for kk, c2 in enumerate(CAT.CLASSES):
                m = oam[4 + kk]
                assert (m["x"], m["y"], m["large"]) == (MINI_XY[0] + 16 * kk, MINI_XY[1], False), m
                assert m["tile"] == T_BADGE + emq[f"FGT_TAG_MINI_{c2}"]
                assert m["pal"] == (PAL_BADGE if c2 in CAT.fits(p) else PAL_BDIM), \
                    f"{part_name(p)}: class {c2} badge in palette {m['pal']}"
            if r in (0, len(rows) - 1) or p in (2, 13, 19):
                img = s.screenshot(tmp_path / f"shop_{cls}_{p}.png")
                check_on_screen(s, img, pic, 32, f"{part_name(p)}'s picture")
                for kk in range(4):
                    check_on_screen(s, img, oam[4 + kk], 16, f"{part_name(p)}'s class {CAT.CLASSES[kk]}")
        s.g.tap("down", settle=4)                    # past the last row: the first again
        assert s.u16("US_MCUR", "menu") == 0, "the list runs past its class's rows"
        check_badge(s, cls, f"tune shop {cls}", tmp_path)


def test_a_part_the_car_cannot_take_is_never_sold_for_it():
    """A PICO 13 (class C) with money for anything: A on each of the next
    class's parts its list shows greyed — the chassis and race tiers — takes
    no credits, sets no bit in the car's parts mask, and saves nothing; A on
    a sport part it can take does all three."""
    with Session() as s:
        to_shop(s, 0)
        before_sav, before_bat = s.g.sav(), s.battery_bytes()
        rows = CAT.shop_rows("C")
        other = [p for p in rows if "C" not in CAT.fits(p)]
        assert sorted(other) == sorted(CAT.class_parts("B"))
        for p in other:
            cursor_to(s, rows.index(p))
            s.g.tap("a", settle=20)
            assert s.g.sav() == before_sav, f"{part_name(p)} was sold to a class-C car"
            assert s.battery_bytes() == before_bat
        cursor_to(s, rows.index(3))                  # TURBO KIT: a sport part, a C takes it
        c0 = s.g.credits()
        s.g.tap("a", settle=20)
        sav = s.g.sav()
        assert s.g.credits() == c0 - CAT.PARTS[3][2]
        assert int.from_bytes(sav[SV_CARS + 2:SV_CARS + 5], "little") == 1 << 3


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


# =============================================================================
# every part does what its line says, and the ceilings are what the list adds
# =============================================================================
def first_car_for(p: int) -> int:
    """The first car of a class part p fits."""
    return next(m for m, c in enumerate(CAT.CARS) if p in CAT.valid_parts(m))


def test_every_part_bought_alone_raises_every_level_its_line_names():
    """Audit-1 A1-3: with ceilings, a test of a GROUP of parts on a car at its
    caps cannot see one part's effect vanish. Here every part of the
    catalogue, one at a time, is bought through the shop (the pad: the
    cursor on its row, A) for a stock car of a class it fits: the price is
    taken, its bit set, and the career's resolved car (US_LV — what the
    garage, the preview and the race are given) is the stock car plus that
    part's line exactly, every stat of it; the bars on the page show the
    same. A part zeroed in the ROM's table turns this red."""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        for p in range(len(CAT.PARTS)):
            model = first_car_for(p)
            line = CAT.PARTS[p][3]
            assert any(line), f"{part_name(p)} has an empty line"
            g.poke_career(credits=900000, model=model, parts=0, prog=11)
            g.home_pick(HOME_SHOP)
            s.m.advance(4)
            stock = list(CAT.CARS[model][6])
            assert levels_now(s) == stock, f"{CAT.CARS[model][0]} is not stock"
            cursor_to(s, part_row(model, p))
            c0 = g.credits()
            g.tap("a", settle=20)
            sav = g.sav()
            assert int.from_bytes(sav[SV_CARS + 2:SV_CARS + 5], "little") == 1 << p, part_name(p)
            assert g.credits() == c0 - CAT.PARTS[p][2], f"{part_name(p)}: not its price"
            want = [a + d for a, d in zip(stock, line)]
            assert levels_now(s) == want, \
                f"{part_name(p)} on a stock {CAT.CARS[model][0]}: {levels_now(s)}, its line says {want}"
            assert [lit - 1 for lit, *_r in stat_bars(s)] == want, f"{part_name(p)}: the bars"
            g.tap("b", settle=70)


def test_a_car_full_of_parts_stops_at_its_ceilings_in_the_garage_and_the_race():
    """A PICO 13 with every part on its list: its levels in work RAM (US_LV,
    the career's resolved car) are its ceilings — stock plus everything the
    list adds, so each part counted in full; the garage's bars are lit to
    the ceiling with the gold tick on it and closed past it; in the tune
    shop, with the list one part short, the missing part's preview reaches
    the ceilings exactly — its whole line, nothing cut off; and the race is
    handed the ceilings (the grid's car 0 levels, US_GRID). With every other
    class's bits set as well (a mask the shop would never make), nothing
    changes."""
    cap = list(CAT.ceilings(0))
    valid = CAT.valid_parts(0)
    full = [a + sum(CAT.PARTS[p][3][k] for p in valid) for k, a in enumerate(CAT.CARS[0][6])]
    assert full == cap, (full, cap)
    with Session() as s:
        g = s.g
        g.boot_to_home()
        for parts in (valid, range(len(CAT.PARTS))):
            g.poke_career(credits=0, model=0, parts=mask(parts), prog=11)
            g.home_pick(HOME_GARAGE)
            s.m.advance(4)
            assert levels_now(s) == cap
            for k, (lit, tick, closed, gained) in enumerate(stat_bars(s)):
                assert (lit, tick, closed, gained) == (cap[k] + 1, [cap[k]], 15 - cap[k], 0), \
                    f"garage bar {k}: {(lit, tick, closed, gained)}, ceiling {cap[k]}"
            g.tap("b", settle=70)
        # one short: TURBO KIT — its preview is its whole line, up to the caps
        short = 3
        g.poke_career(credits=900000, model=0, parts=mask(p for p in valid if p != short), prog=11)
        g.home_pick(HOME_SHOP)
        cursor_to(s, part_row(0, short))
        line = CAT.PARTS[short][3]
        assert [lit - 1 for lit, *_r in stat_bars(s)] == cap, f"the preview: {stat_bars(s)}"
        assert [gn for *_r, gn in stat_bars(s)] == list(line), f"the preview's gain: {stat_bars(s)}"
        g.tap("b", settle=70)
        g.poke_career(credits=0, model=0, parts=mask(range(len(CAT.PARTS))), prog=11)
        g.enter_event(0)
        grid = [s.m.read_u16(D.W, s.at("US_GRID") + 4 + 2 * k) for k in range(5)]
        assert grid == cap, f"the race was handed {grid}, the ceilings are {cap}"
        gear = s.m.read_bytes(D.W, s.at("US_GRID") + 1, 1)[0]
        assert gear & 1 == 1, f"the race was handed gearing {gear}: the PICO 13's CLOSE RATIOS are on"


@pytest.mark.parametrize("model", [m for m, c in enumerate(CAT.CARS) if c[0] in CAT.CEILING_TRIM])
def test_a_trimmed_car_bought_to_its_ceilings_part_by_part(model):
    """Tuning audit-2 A2-6: a trimmed car (CEILING_TRIM: its ceiling stops
    short of what its list adds on TOP or GRIP) driven to its ceilings
    through the shop's pad, one part at a time, the parts that carry the
    trimmed stat bought LAST (so the trim bites on them). After each
    purchase the career's resolved car (US_LV) is the catalogue's rule for
    the parts bought (gen_game_data.tuned_levels: stock + lines, held at the
    ceilings), the price was taken, and the part raised at least one stat
    its kind promises (gen_game_data.PROMISES — A2-2: on a trimmed car the
    last part on a trimmed stat used to add only BRK or HND); with the whole
    list on, US_LV is the ceilings, the garage's bars stop at their ticks,
    and the race is handed the ceilings (US_GRID's car 0)."""
    trim = CAT.CEILING_TRIM[CAT.CARS[model][0]]
    cap = list(CAT.ceilings(model))
    order = sorted(CAT.valid_parts(model),
                   key=lambda p: (sum(d for d, t in zip(CAT.PARTS[p][3], trim) if t), p))
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=900000, model=model, parts=0, prog=11)
        bought = []
        for p in order:
            g.home_pick(HOME_SHOP)
            s.m.advance(4)
            before = levels_now(s)
            cursor_to(s, part_row(model, p))
            c0 = g.credits()
            g.tap("a", settle=20)
            bought.append(p)
            assert g.credits() == c0 - CAT.PARTS[p][2], f"{part_name(p)}: not its price"
            after = levels_now(s)
            assert after == list(CAT.tuned_levels(model, bought)), \
                f"{CAT.CARS[model][0]} after {[part_name(q) for q in bought]}: {after}"
            promised = CAT.PROMISES[CAT.PARTS[p][1]]
            gained = any(after[k] > before[k] for k in promised)
            if CAT.PARTS[p][1] == "GEARBOX":        # (int9: its promise is the gearing too)
                assert s.u16("US_LVGB") == 1, f"{part_name(p)}: the car's gearbox slot did not change"
                gained = True
            assert gained, \
                f"{CAT.CARS[model][0]}: {part_name(p)} bought after {[part_name(q) for q in bought[:-1]]} " \
                f"raised {[a - b for a, b in zip(after, before)]}, nothing its kind promises ({promised})"
            g.tap("b", settle=70)
        assert levels_now(s) == cap
        g.home_pick(HOME_GARAGE)
        s.m.advance(4)
        for k, (lit, tick, closed, _gn) in enumerate(stat_bars(s)):
            assert (lit, tick, closed) == (cap[k] + 1, [cap[k]], 15 - cap[k]), \
                f"garage bar {k}: {(lit, tick, closed)}, ceiling {cap[k]}"
        g.tap("b", settle=70)
        g.enter_event(0)
        grid = [s.m.read_u16(D.W, s.at("US_GRID") + 4 + 2 * k) for k in range(5)]
        assert grid == cap, f"the race was handed {grid}, the ceilings are {cap}"
        gear = s.m.read_bytes(D.W, s.at("US_GRID") + 1, 1)[0]
        assert gear & 1 == CAT.gear_slot(model, CAT.valid_parts(model)), \
            f"the race was handed gearing {gear}: the car's gearbox part is on"


def test_a_part_that_would_add_nothing_is_flagged_and_refused():
    """The shop's guard (audit-1 A1-1: "the shop must not show a gain it
    can't deliver"). The catalogue never makes the case — a car's ceilings
    are exactly what its list adds — so the ROM's own ceiling table is
    patched in the console's memory: the PICO 13's ceilings of the stats
    SPORT EXHAUST raises held at their stock levels (phase 2, A2-2: +1 ACC,
    +1 HND; it was +1 TOP, +1 HND). SPORT EXHAUST then adds nothing: its row's detail
    says NO GAIN, the bars show no gain, power and weight no "after" figure
    (the shop must not show a gain it cannot deliver), and A takes nothing,
    sets nothing, saves nothing. A part of the class's list that raises only
    stats left unpatched (WIDE WHEELS, +1 GRP, +1 BRK) is still sold and counts."""
    from machine import MemoryType
    model, exhaust = 0, 5
    held = [k for k, v in enumerate(CAT.PARTS[exhaust][3]) if v]
    assert held == [0, 4], f"SPORT EXHAUST's promise changed: {CAT.PARTS[exhaust][3]}"
    ecu = next(p for p in CAT.shop_rows(CAT.CARS[model][1])
               if any(CAT.PARTS[p][3]) and not any(CAT.PARTS[p][3][k] for k in held))
    gain_k = next(k for k, v in enumerate(CAT.PARTS[ecu][3]) if v)
    table = b"".join(bytes(CAT.ceilings(m)) + bytes(3) for m in range(len(CAT.CARS)))
    with Session() as s:
        # once in ROM0, and once in its copy in bank $00 (the ExHiROM image's
        # ROM0 mirror, docs/fgt/design.md 3.1): both patched, whichever the
        # game reads through
        at = s.rom.find(table)
        mirror = s.rom.find(table, at + 1)
        assert at > 0 and mirror - at == 0x400000 and s.rom.find(table, mirror + 1) < 0, \
            "fgt_car_ceil is not once in ROM0 and once in its mirror"
        stock = list(CAT.CARS[model][6])
        for k in held:                               # ACC, HND
            for base in (at, mirror):
                s.m.write_bytes(MemoryType.SnesPrgRom, base + 8 * model + k, bytes([stock[k]]))
                assert s.m.read_bytes(MemoryType.SnesPrgRom, base + 8 * model + k, 1)[0] == stock[k]
        g = s.g
        to_shop(s, model)
        cursor_to(s, part_row(model, exhaust))
        assert s.text_rows()[MD_ROW + 4][2:17].strip() == "NO GAIN", s.text_rows()[MD_ROW + 4]
        assert all(gn == 0 for *_r, gn in stat_bars(s))
        strip = "".join(s.text_rows()[MD_ROW:MD_ROW + 3])      # ('~': the "becomes" arrow, MT_ARROW)
        assert ">" not in strip and "~" not in strip, \
            f"a power or weight gain shown for a part that adds nothing: {s.text_rows()[MD_ROW:MD_ROW + 3]}"
        before_sav, before_bat = g.sav(), s.battery_bytes()
        g.tap("a", settle=20)
        assert g.sav() == before_sav and s.battery_bytes() == before_bat, "a part that adds nothing was sold"
        cursor_to(s, part_row(model, ecu))
        assert s.text_rows()[MD_ROW + 4][2:17].strip() == "A: BUY"
        g.tap("a", settle=20)
        assert levels_now(s)[gain_k] == stock[gain_k] + CAT.PARTS[ecu][3][gain_k]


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


# =============================================================================
# the detail strip's "becomes" arrow (nit: the 0-160 line's new time ran into
# the BRK label)
# =============================================================================
# The owner: "the 0-160 new value bumps up against the BRK label. Can we
# replace the ' >' in between the two specs with a single arrow icon, that way
# we have one space in between the new stat and the BRK line?"
ARROW = ord("~") - 32       # the font's glyph 126, drawn as a right arrow
                            # (art/fgt/ui/gen_font.py; menu.asm MT_ARROW)
ACC_ROW = MD_ROW + 3        # the acceleration line (menu.asm MDA_CELL)
ARROW_COL = 12              # MD_COL + 10: the arrow on PWR, WT and 0-160
MD_BARS = 18                # menu.asm MD_BARS: the stat labels' column


def glyph_tile(ch: str) -> int:
    return ord(ch) - 32


def row_words(s: Session, row: int) -> list:
    """One row of the BG3 text map as it sits in VRAM: 32 tile words."""
    return list(s.vram_words(s.at("ES_V_FGT_TXT_MAP", "menu") + row * 32, 32))


def time_tiles(words: list, col: int) -> bool:
    """Cells col..col+3 hold an S.HH time (digit, '.', digit, digit)."""
    t = [w & 0x3FF for w in words[col:col + 4]]
    digits = range(glyph_tile("0"), glyph_tile("9") + 1)
    return t[0] in digits and t[1] == glyph_tile(".") and t[2] in digits and t[3] in digits


def check_detail_arrows(s: Session, what: str, green: int) -> bool:
    """The three "becomes" lines of the detail strip, read as tile words from
    VRAM: no '>' on any of them; an arrow, where there is one, in ARROW_COL
    in the green set; on the acceleration line the new time right after it
    (cells 13..16), then exactly one blank cell, then the BRK label. True
    when the acceleration line shows a new time."""
    rows = {r: row_words(s, r) for r in (MD_ROW + 1, MD_ROW + 2, ACC_ROW)}
    for r, w in rows.items():
        tiles = [x & 0x3FF for x in w]
        assert glyph_tile(">") not in tiles[2:MD_BARS], f"{what}: a '>' on row {r}: {tiles}"
        assert ARROW not in tiles[:ARROW_COL] + tiles[ARROW_COL + 1:], f"{what}: an arrow off its column on row {r}"
        if tiles[ARROW_COL] == ARROW:
            assert (w[ARROW_COL] >> 10) & 7 == green, f"{what}: row {r}'s arrow is not in the green set"
        else:
            assert tiles[ARROW_COL] == 0, f"{what}: row {r} col {ARROW_COL} is tile {tiles[ARROW_COL]}"
    w = rows[ACC_ROW]
    tiles = [x & 0x3FF for x in w]
    assert tiles[MD_BARS:MD_BARS + 3] == [glyph_tile(c) for c in "BRK"], f"{what}: the BRK label moved: {tiles}"
    assert time_tiles(w, 8), f"{what}: the car's own time is not at cells 8..11: {tiles}"
    if tiles[ARROW_COL] != ARROW:
        assert tiles[ARROW_COL:MD_BARS] == [0] * (MD_BARS - ARROW_COL), \
            f"{what}: no new time, but cells {ARROW_COL}..{MD_BARS - 1} are {tiles[ARROW_COL:MD_BARS]}"
        return False
    assert time_tiles(w, ARROW_COL + 1), f"{what}: no new time after the arrow: {tiles}"
    assert all((x >> 10) & 7 == green for x in w[ARROW_COL:ARROW_COL + 5]), f"{what}: the new time is not green"
    assert tiles[MD_BARS - 1] == 0, f"{what}: the cell before BRK is tile {tiles[MD_BARS - 1]}, not blank"
    return True


@pytest.mark.parametrize("mph", [False, True], ids=["kmh", "mph"])
def test_the_new_time_ends_one_blank_cell_short_of_brk(mph, tmp_path):
    """Every row of the tune shop, one car of each class (PICO 13, HALCYON C,
    MERIDIAN GT, AEGIR LM), in km/h and in mph: the 0-160 (0-100) line's
    new time sits after ONE arrow cell, ends at cell 16 and leaves cell 17
    blank before the BRK label at 18 — read as tile words from the BG3 map in
    VRAM. A time is always S.HH (a record byte of tick pairs: at most 8.50 s),
    so every row is the line at its longest. A part the car cannot take (the
    next class's rows) or one it already has shows no arrow and no new time;
    PWR and WT mark their after-figures with the same arrow in the same
    column. Then the arrow's colour: its tile in BG3 CHR (VRAM) is the
    authored glyph (font.png), and on the screenshot every pixel of it is
    the green text set's colour from CGRAM, the green fill drawn, as the new
    time's digits are; and the cell before BRK shows none of the set."""
    green = text_set("GREEN")
    arrows = 0
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.set_options(mph=mph)
        for model in ONE_OF_EACH.values():
            cls = CAT.CARS[model][1]
            # (an engine part already on the car: its row shows FITTED, no arrow)
            fitted = next((p for p in CAT.shop_rows(cls) if cls in CAT.fits(p) and CAT.PARTS[p][1] == "ENGINE"), None)
            g.poke_career(credits=900000, model=model, parts=mask([fitted] if fitted is not None else []), prog=11)
            g.home_pick(HOME_SHOP)
            s.m.advance(4)
            for i, p in enumerate(CAT.shop_rows(cls)):
                cursor_to(s, i)
                what = f"{'mph' if mph else 'km/h'} {CAT.CARS[model][0]} {part_name(p)}"
                shown = check_detail_arrows(s, what, green)
                if cls not in CAT.fits(p) or p == fitted:
                    assert not shown, f"{what}: a new time for a part not on offer"
                arrows += shown
            g.tap("b", settle=70)
        assert arrows >= 2 * len(ONE_OF_EACH), f"only {arrows} rows showed a new time: the instrument did not see the case"
        # ---- the arrow's look: PICO 13, CLOSE RATIOS -----------------------
        g.poke_career(credits=900000, model=0, parts=0, prog=11)
        g.home_pick(HOME_SHOP)
        cursor_to(s, part_row(0, next(k for k, q in enumerate(CAT.PARTS) if q[0] == "CLOSE RATIOS")))
        assert check_detail_arrows(s, "PICO 13 CLOSE RATIOS", green)
        chr_base = s.at("ES_V_FGT_TXT_CHR", "menu")
        raw = s.vram(chr_base + ARROW * 8, 16)
        vram_px = [[((raw[2 * y] >> (7 - x)) & 1) | (((raw[2 * y + 1] >> (7 - x)) & 1) << 1)
                    for x in range(8)] for y in range(8)]
        from PIL import Image
        src = Image.open(D.SUPERFORGE / "art" / "fgt" / "ui" / "src" / "font.png")
        cx, cy = (ARROW % 16) * 8, (ARROW // 16) * 8
        src_px = [[src.getpixel((cx + x, cy + y)) for x in range(8)] for y in range(8)]
        assert vram_px == src_px, f"the arrow's tile in VRAM is not font.png's glyph 126:\n{vram_px}"
        assert sum(1 for v in vram_px[3] if v) == 6, f"glyph 126 is not the arrow (a six-pixel shaft row): {vram_px}"
        img = s.screenshot(tmp_path / "arrow.png")
        pal = s.cgram(4 * green, 4)
        set_rgb = {D.rgb555(pal[v]) for v in (1, 3)}
        x0, y0 = ARROW_COL * 8, ACC_ROW * 8
        wrong, lit = [], 0
        for y in range(8):
            for x in range(8):
                v = vram_px[y][x]
                if v:
                    got = img.getpixel((x0 + x, y0 + y))
                    if got != D.rgb555(pal[v]):
                        wrong.append((x0 + x, y0 + y, got, D.rgb555(pal[v])))
                    lit += got in set_rgb
        assert not wrong, f"the arrow's pixels are not the green set's colours: {wrong[:4]}"
        assert lit >= 12, f"the arrow's green fill / highlight is not drawn ({lit} px)"
        digit = {img.getpixel((x0 + 8 + x, y0 + y)) for x in range(8) for y in range(8)}
        assert set_rgb <= digit, "the new time's first digit is not in the same green as the arrow"
        gap = {img.getpixel(((MD_BARS - 1) * 8 + x, y0 + y)) for x in range(8) for y in range(8)}
        assert not gap & set_rgb, "the cell before BRK shows green text pixels"
