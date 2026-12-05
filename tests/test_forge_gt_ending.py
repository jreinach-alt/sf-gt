"""forge_gt (SUPERFORGE GT) — the ending: a GRAND FINAL won in first place.

runtime: ~15 min (eight powered-on sessions, thirteen forced finishes; the
ending's sections run frame by frame where they are measured).

The owner: "I think winning the race should be the requirement" (the GRAND
FINAL, first place); "The ending should have something, like fireworks, that
increase in quantity at each Max level." (docs/fgt/design.md §3 "The
ending".)

What each test READS (CLAUDE.md "a test name is a contract"):

  * the ending is the page the menu shows (US_PAGE) AND the card's words in
    the BG3 TILEMAP IN VRAM (never the menu's WRAM shadow);
  * the fireworks are counted in OAM AS THE PPU HOLDS IT (fgt_drive.oam),
    every frame of the podium, against the OAM claim read from the build's
    symbol map; the per-line limits are worked out from those same entries;
  * the firework palettes are read from CGRAM and held against the
    generator's own words (build/fgt/fgt_end_fx.inc), and the picture's
    pixels against CGRAM (a firework's star centre, the podium's "1", the
    card's gold);
  * the CHAMPION mark is read from CARTRIDGE RAM (the slot's SV_CHAMP, its
    checksum worked out here) across power cycles, and from the BG3 tilemap
    on DRIVERS and HOME;
  * the frame cost is the main loop's own stamp (US_LOAD_V) after every
    frame and the ending's tick counter against the frames emulated.

The races are not driven: each is forced home from the green by writing the
lap count of the cars that should finish (the race's own rules then rank
them, set the place, stop the clock and leave for RESULTS) — the ending
starts at RESULTS, and RESULTS is what a race hands over either way.
State cycles driven: card -> podium -> roll -> HOME by START, and by waiting;
a win, a power cycle, a lower win; a DEBUG session's win; 2nd place in the
GRAND FINAL and a win elsewhere; (int16) the level chosen on OPTIONS — the
difficulty ladder itself, the hook off — MAX 3X then MAX 2X, each won.
"""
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
import end_fx  # noqa: E402
import gen_game_data as CAT  # noqa: E402

INC = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
SV_CHAMP, SV_SIZE, SV_OPT = INC["SV_CHAMP"], INC["SV_SIZE"], INC["SV_OPT"]
SV_PROG, SV_MRUN = INC["SV_PROG"], INC["SV_MRUN"]
SAVE_VERSION = INC["FGT_SAVE_VERSION"]
MAGIC_WORD = ord("F") | SAVE_VERSION << 8
GF = len(CAT.EVENTS) - 1            # the GRAND FINAL: the last event
assert CAT.EVENTS[GF][0] == "GRAND FINAL", CAT.EVENTS[GF]
CODE = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]
SHOTS = SUPERFORGE / "build" / "fgt" / "ending_shots"
LEVEL_NAMES = ["NORMAL", "HARD", "MAX"] + [f"MAX {n}X" for n in range(2, 10)]


def _asm_equates(path: Path, pattern: str) -> dict:
    """NAME = BASE + n lines of an .asm file: {NAME: n} (derived from the
    source, never retyped here)."""
    out = {}
    for m in re.finditer(pattern, path.read_text(), re.M):
        out[m.group(1)] = int(m.group(2))
    return out


END_ASM = SUPERFORGE / "engine" / "features" / "fgt_end" / "fgt_end.asm"
EN = _asm_equates(END_ASM, r"^(EN_\w+)\s*=\s*ES_FGT_END_ST \+ (\d+)")
SEC = _asm_equates(END_ASM, r"^(SEC_\w+)\s*=\s*(\d+)")
CONST = _asm_equates(END_ASM, r"^(FGEN_\w+)\s*=\s*(\d+)\b")
MP = _asm_equates(SUPERFORGE / "game" / "forge_gt" / "scenes" / "menu.asm", r"^(MP_\w+)\s*=\s*(\d+)")
MP_END, MP_RESULTS, MP_EVENTS = MP["MP_END"], MP["MP_RESULTS"], MP["MP_EVENTS"]
FX = D.equates(D.GEN / "fgt_end_fx.inc") if (D.GEN / "fgt_end_fx.inc").exists() else {}


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()
    SHOTS.mkdir(parents=True, exist_ok=True)
    FX.update(D.equates(D.GEN / "fgt_end_fx.inc"))


# ---- helpers -----------------------------------------------------------------
def words(b: bytes) -> tuple:
    return struct.unpack(f"<{len(b) // 2}H", b)


def believed(block: bytes) -> bool:
    w = words(block)
    return block[:2] == bytes([ord("F"), SAVE_VERSION]) and (MAGIC_WORD + sum(w[2:])) & 0xFFFF == w[1]


def slot(s: Session, n: int = 0) -> bytes:
    at = s.at("ES_S_FGT_SAVE_RAM") + n * SV_SIZE
    return s.battery_bytes()[at:at + SV_SIZE]


def en(s: Session, name: str) -> int:
    return s.m.read_u16(W, s.at("ES_FGT_END_ST", "menu") + EN[name])


def oam_claim(s: Session) -> tuple:
    p = s.sym("ES_O_FGT_END_OAM", "menu")
    return p["start"], p["start"] + p["size"]


def car_field(s: Session, field: str, car: int) -> int:
    return s.at("US_CARS", "race") + play.FIELDS.index(field) * 12 + car * 2


def set_level(s: Session, level):
    """The ending's level through its accessor's test hook (US_ENDLV: level
    + 1; 0 = the career's own: the difficulty ladder's US_LEVEL)."""
    s.m.write_bytes(W, s.at("US_ENDLV"), bytes([0 if level is None else level + 1]))


def a_career(s: Session, name="JRX", model=7):
    """A new career in slot 0 with car `model` and every event open."""
    s.g.boot_to_home(name=name)
    s.g.poke_career(credits=500000, model=model, parts=0, prog=GF)


def race_to_results(s: Session, event=GF, ahead=0, clock=(3, 41, 27)):
    """From HOME: run `event`, forced home from the green — `ahead` rivals
    first (one a frame), then the player — to the RESULTS page. `clock`
    (minutes, seconds, frames) is written to the race clock first, a time a
    GRAND FINAL could take (the card prints whatever the race hands over)."""
    g = s.g
    g.enter_event(event, settle=2)
    for _ in range(3000):
        if g.race("US_PHASE") == 1:
            break
        s.m.advance(1)
    s.m.advance(30)
    if clock:
        mi, se, fr = clock
        s.m.write_bytes(W, s.at("US_CLOCK", "race"), bytes([fr, 0, se, 0, mi, 0]))
    laps = s.u8("US_LAPS")
    for c in range(1, 1 + ahead):
        s.m.write_bytes(W, car_field(s, "LAP", c), bytes([laps + 1, 0]))
        s.m.advance(1)
    s.m.write_bytes(W, car_field(s, "LAP", 0), bytes([laps + 1, 0]))
    g.wait_scene(D.SCENE_MENU, max_frames=3000)
    s.m.advance(40)
    assert s.u8("US_PAGE") == MP_RESULTS


def continue_(s: Session):
    """RESULTS' CONTINUE (A), then the blanked reload settled: its fade-in
    over, and as many frames after that as int23's 80-frame settle left
    (48: its fade-out, blank and fade-in took 32). (libswap round 3) The
    ending's page change finishes the title bank's reload behind the black
    (now the LOADING card, after the music's 45-frame fall), frames that a
    fixed 80 would end inside."""
    s.m.advance(2, pad1={"a": True})
    fade = s.at("ES_FADE_CTL") + 1
    for _ in range(600):
        s.m.advance(1)
        if s.u16("US_MRELOAD", "menu") == 0 and s.m.read_bytes(W, fade, 1)[0] == 0:
            break
    else:
        raise AssertionError("the blanked reload never settled")
    s.m.advance(48)


def wait_section(s: Session, sec: int, max_frames=2000):
    for _ in range(max_frames):
        if s.u8("US_PAGE") == MP_END and en(s, "EN_SEC") == sec and s.u16("US_MRELOAD", "menu") == 0:
            return
        s.m.advance(1)
    raise AssertionError(f"section {sec} never came (page {s.u8('US_PAGE')}, section {en(s, 'EN_SEC')})")


UNLOCK_ROW = 20                     # fgt_end.asm FGEN_UNL_ROW: the card's "... UNLOCKED!"


def unlock_line(s: Session) -> str:
    """The card's unlock row, as the BG3 map in VRAM holds it."""
    return s.text_rows()[UNLOCK_ROW].strip()


def card_values(rows: list) -> dict:
    return {lab: rows[r][15:].rstrip() for lab, r in (("DRIVER", 12), ("CAR", 14), ("TIME", 16), ("LEVEL", 18))}


def fmt_time(t3: tuple) -> str:
    fr, se, mi = t3
    return f"{mi}'{se:02d}\"{fr * 5 // 3:02d}"


def line_load(s: Session) -> tuple:
    """(sprites, slivers) on each of the 224 picture lines, from OAM as the
    PPU holds it: an 8x8 small or a 32x32 large (the ending's OBSEL). A
    sprite at OAM y is drawn from scanline y + 1, which is picture row y
    (tests/frame_geometry.py: REAL_Y_BIAS)."""
    spr = [0] * 224
    sl = [0] * 224
    for o in s.oam():
        size = 32 if o["large"] else 8
        if o["x"] <= -size or o["x"] >= 256:
            continue
        for k in range(size):
            line = (o["y"] + k) & 255
            if line < 224:
                spr[line] += 1
                sl[line] += size // 8
    return spr, sl


def rgb(word: int) -> tuple:
    return tuple((c << 3) | (c >> 2) for c in ((word & 31), (word >> 5) & 31, (word >> 10) & 31))


# ---- the trigger ---------------------------------------------------------------
def test_winning_the_grand_final_plays_the_ending_once_and_start_skips_to_home():
    """1st in the GRAND FINAL: RESULTS banks the win and the CHAMPION mark
    (cartridge RAM, believed), CONTINUE opens the ending's page — the card's
    words in the tilemap: C H A M P I O N, the initials, the car, the race
    time RESULTS was handed, the level — and START walks card -> podium ->
    roll -> HOME, the ending's display disarmed (US_ENDARM, its OAM parked)
    and the career exactly as RESULTS saved it. A second CONTINUE (another
    race) goes to EVENTS: once per win. No work RAM is read uninitialised on
    the way."""
    with Session(uninit=True) as s:
        g = s.g
        a_career(s)
        race_to_results(s)
        assert "YOU FINISHED 1ST" in s.text()
        saved = slot(s)
        assert believed(saved) and saved[SV_CHAMP] == 1, "the win's CHAMPION mark (NORMAL: 1) is not on the battery"
        time = words(s.m.read_bytes(W, s.at("US_RES_TIME"), 6))
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        rows = s.text_rows()
        assert "C H A M P I O N" in rows[9] and "GRAND FINAL" in rows[3], rows
        v = card_values(rows)
        assert v == {"DRIVER": "JRX", "CAR": CAT.CARS[7][0], "TIME": fmt_time(time), "LEVEL": "NORMAL"}, v
        shot = s.screenshot(SHOTS / "card.png")
        # the card's gold: the "C" of CHAMPION, a fill pixel of the gold text set
        gold = rgb(s.cgram(0, 16)[5])
        assert gold in {shot.getpixel((x, 9 * 8 + y)) for x in range(8 * 8, 8 * 8 + 8) for y in range(8)}, \
            "the card's CHAMPION is not drawn in the gold text colour"
        g.tap("start", settle=1)
        wait_section(s, SEC["SEC_POD"])
        assert s.u8("US_ENDARM") & 1
        s.m.advance(30)
        car = [o for o in s.oam()[:2] if o["y"] < 224]
        assert len(car) == 2 and all(o["large"] for o in car), "the car is not on the podium"
        g.tap("start", settle=1)
        assert en(s, "EN_SEC") == SEC["SEC_ROLL"]
        s.m.advance(60)
        assert s.u8("US_ENDARM") & 2, "the roll is not scrolling BG3"
        g.tap("start", settle=1)
        for _ in range(200):
            if s.u8("US_PAGE") == play.MP_HOME and s.u16("US_MRELOAD", "menu") == 0:
                break
            s.m.advance(1)
        s.m.advance(30)
        assert s.u8("US_PAGE") == play.MP_HOME and s.u8("US_ENDARM") == 0
        lo, hi = oam_claim(s)
        assert not [o for o in s.oam()[lo:hi] if o["y"] < 224], "the ending's sprites outlived it"
        assert slot(s) == saved, "the ending changed the career on the battery"
        assert bytes(g.sav()) == saved, "the ending changed the career in work RAM"
        rows = s.text_rows()
        champion_mark(s, 0)
        mine = [s.sym(n, "menu") for n in ("ES_FGT_END_ST", "ES_FGT_END_SL", "ES_FGT_END_PT", "ES_FGT_END_BAND")]
        mine += [s.sym(n) for n in ("US_ENDARM", "US_ENDVOFS", "US_ENDLV")]
        bad = sorted(a for a in s.m.get_uninitialized_reads().get(W, ())
                     if any(p["start"] <= a < p["start"] + p["size"] for p in mine))
        assert not bad, f"the ending read its own work RAM uninitialised: {[hex(a) for a in bad[:8]]}"
        # once per win: the next race's CONTINUE (a win elsewhere) goes to EVENTS
        race_to_results(s, event=0)
        continue_(s)
        assert s.u8("US_PAGE") == MP_EVENTS


def test_second_place_in_the_grand_final_or_a_win_elsewhere_plays_no_ending():
    """2nd in the GRAND FINAL (a podium, not a win), and 1st in ROOKIE CUP 1:
    CONTINUE goes to EVENTS (page 4, the events list in the tilemap), the
    ending's page never shown on any frame, and no CHAMPION mark."""
    with Session() as s:
        a_career(s)
        pages = []
        for event, ahead, place in ((GF, 1, "2ND"), (0, 0, "1ST")):
            race_to_results(s, event=event, ahead=ahead)
            assert f"YOU FINISHED {place}" in s.text(), s.text()
            for _ in range(2):
                s.m.advance(2, pad1={"a": True})
            for _ in range(100):
                s.m.advance(1)
                pages.append(s.u8("US_PAGE"))
            assert s.u8("US_PAGE") == MP_EVENTS and "ROOKIE CUP 1" in s.text(), s.text()
            assert slot(s)[SV_CHAMP] == 0 and s.g.sav()[SV_CHAMP] == 0
            s.g.tap("b", settle=70)                 # EVENTS -> HOME
        assert MP_END not in pages


# ---- the fireworks -------------------------------------------------------------
def podium_counts(s: Session, frames: int) -> list:
    """Firework sprites shown in OAM (the claim less the "1"'s two), every
    frame of `frames` on the podium; asserts on every frame that no sprite
    outside fgt_show's and the ending's claims is on the picture and that
    every line is within the PPU's 32 sprites / 34 slivers."""
    lo, hi = oam_claim(s)
    show = s.sym("ES_O_FGT_SH_OAM", "menu")
    counts = []
    for f in range(frames):
        s.m.advance(1)
        o = s.oam()
        stray = [e["i"] for e in o if e["y"] < 224 and not (lo <= e["i"] < hi)
                 and not (show["start"] <= e["i"] < show["start"] + show["size"])]
        assert not stray, f"frame {f}: sprites outside the claims on the picture: {stray}"
        counts.append(sum(1 for e in o[lo + 2:hi] if e["y"] < 224))
        spr, sl = line_load(s)
        assert max(spr) <= 32 and max(sl) <= 34, f"frame {f}: a line holds {max(spr)} sprites / {max(sl)} slivers"
    return counts


def to_podium(s: Session, level: int):
    set_level(s, level)
    race_to_results(s)
    continue_(s)
    wait_section(s, SEC["SEC_CARD"])
    s.g.tap("start", settle=1)
    wait_section(s, SEC["SEC_POD"])


TEXT = D.equates(D.ASSETS / "fgt_ui_pal.inc")
MARK_ROW, MARK_END = CONST["FGEN_MARK_ROW"], CONST["FGEN_MARK_END_COL"]
LIST_ROW0, LIST_COL = (_asm_equates(SUPERFORGE / "game" / "forge_gt" / "scenes" / "menu.asm",
                                    r"^(ML_\w+)\s*=\s*(\d+)")[k] for k in ("ML_ROW0", "ML_COL"))


def champion_mark(s: Session, level: int):
    """(int17, audit A1-2) The CHAMPION mark as the BG3 map in VRAM holds it
    on HOME or DRIVERS: ONE line, "CHAMP <level>", above the list panel
    (row FGEN_MARK_ROW, under the credits box, right-aligned to column
    FGEN_MARK_END_COL; nothing else on the row) — never in the list's
    column below its items — every glyph in the text set's GREEN, neither
    the cursor's gold nor the items' white. The list panel's rows under the
    items (where int16 drew it) hold no mark. (That its cells are clear of
    the panel and tab art is test_forge_gt_frontend.py's screenshot test.)"""
    rows = s.text_rows()
    want = f"CHAMP {LEVEL_NAMES[level]}"
    col = MARK_END + 1 - len(want)
    assert rows[MARK_ROW].strip() == want and rows[MARK_ROW][col:MARK_END + 1] == want, (want, rows[MARK_ROW])
    assert MARK_ROW < LIST_ROW0 - 1, "the mark is not above the list panel"
    attrs = {s.text_attr(MARK_ROW, col + k) for k, ch in enumerate(want) if ch != " "}
    assert attrs == {TEXT["FGT_TEXT_GREEN"]}, f"the mark's colour sets {attrs}, not green alone"
    assert TEXT["FGT_TEXT_GREEN"] != TEXT["FGT_TEXT_GOLD"]
    for r in range(LIST_ROW0 + 2 * 3, 21):
        assert "CHAMP" not in rows[r] and LEVEL_NAMES[level] not in rows[r][LIST_COL:], (r, rows[r])


def leave_ending(s: Session):
    """START, section by section, until the menu is back on HOME."""
    for _ in range(1500):
        if s.u8("US_PAGE") != MP_END and s.u16("US_MRELOAD", "menu") == 0:
            break
        if s.u8("US_PAGE") == MP_END and s.u16("US_MRELOAD", "menu") == 0:
            s.g.tap("start", settle=4)
        else:
            s.m.advance(1)
    s.m.advance(20)
    assert s.u8("US_PAGE") == play.MP_HOME


def test_the_fireworks_grow_with_the_level_capped_inside_their_oam_claim():
    """NORMAL, HARD, MAX and MAX 9X (levels 0, 1, 2, 10, through the level
    accessor's test hook): the firework sprites in OAM over the podium's
    frames 100..480 — the mean and the most at once rise with the level,
    never past the claim's FGEN_SLOTS x FGEN_P, never outside it, and no
    picture line is ever past 32 sprites or 34 slivers (the cap at work at
    MAX 9X). The level's name is on the card. The firework palettes in CGRAM
    are the generator's words."""
    stats = {}
    with Session() as s:
        a_career(s)
        for level in (0, 1, 2, 10):
            set_level(s, level)
            race_to_results(s)
            continue_(s)
            wait_section(s, SEC["SEC_CARD"])
            assert card_values(s.text_rows())["LEVEL"] == LEVEL_NAMES[level]
            s.g.tap("start", settle=1)
            wait_section(s, SEC["SEC_POD"])
            if level == 0:
                pal = s.cgram(s.sym("ES_C_FGT_END_PAL", "menu")["start"], 48)
                assert list(pal) == end_fx.palettes(), "the firework palettes in CGRAM are not the generator's"
            s.m.advance(100)                        # (the first shells' climb)
            c = podium_counts(s, 380)
            stats[level] = (sum(c) / len(c), max(c))
            s.screenshot(SHOTS / f"podium_level{level}.png")
            leave_ending(s)
    means = [stats[l][0] for l in (0, 1, 2, 10)]
    peaks = [stats[l][1] for l in (0, 1, 2, 10)]
    print("fireworks (mean, most) by level:", stats)
    assert means == sorted(means) and len(set(means)) == 4, stats
    assert peaks == sorted(peaks), stats
    cap = CONST["FGEN_SLOTS"] * FX["FGEN_P"]
    assert peaks[-1] <= cap, stats
    assert means[-1] >= 4 * means[0], f"MAX 9X's sky is not much fuller than NORMAL's: {stats}"


def test_the_podium_picture_shows_the_one_the_car_and_lit_firework_stars():
    """Pixels of the podium against CGRAM: the "1" on the podium in GOLD's
    fill colour where its tile has a fill pixel; the car's sprites over the
    podium; every firework star (its first stage) whose centre is clear of
    text and panels drawn there in its palette's white-hot colour; the
    backdrop darker than the same pixel on EVENTS (night)."""
    with Session() as s:
        a_career(s)
        s.g.home_pick(0)                            # EVENTS: the backdrop by day
        day = s.screenshot(SHOTS / "events_day.png")
        s.g.tap("b", settle=70)
        to_podium(s, 10)
        lo, hi = oam_claim(s)
        pal0 = s.sym("ES_C_FGT_END_PAL", "menu")["start"]
        checked = 0
        for f in range(240):
            s.m.advance(1)
            o = s.oam()
            stars = [e for e in o[lo + 2:hi] if e["y"] < 224 and e["tile"] == 8 + FX["FGEN_T_STAR"]]
            if not stars:
                continue
            img = s.screenshot(SHOTS / "podium_pixels.png")
            rows = s.text_rows()
            shown = [e for e in o if e["y"] < 224]
            for e in stars:
                cx, cy = e["x"] + 3, e["y"] + 3   # (OAM y = picture row y)
                # (a sprite earlier in OAM is in front: skip a covered centre)
                if any(f["i"] < e["i"] and f["x"] <= cx < f["x"] + (32 if f["large"] else 8)
                       and f["y"] <= cy < f["y"] + (32 if f["large"] else 8) for f in shown):
                    continue
                # (text rolls on BG3 over the right; the podium panel)
                if rows[cy // 8][cx // 8] != " " or (4 * 8 <= cx < 13 * 8 and 18 * 8 <= cy < 22 * 8):
                    continue
                want = rgb(s.cgram(pal0 + (e["pal"] - 5) * 16, 16)[1])
                assert img.getpixel((cx, cy)) == want, (f, e, img.getpixel((cx, cy)), want)
                checked += 1
            if checked >= 12:
                break
        assert checked >= 12, f"only {checked} firework stars checked"
        img = s.screenshot(SHOTS / "podium_one.png")
        one = s.oam()[lo:lo + 2]
        fill = rgb(s.cgram(pal0, 16)[6])
        tiles = end_fx.TILES["one_top"] + end_fx.TILES["one_bot"]
        for r, row in enumerate(tiles):
            for c, ch in enumerate(row):
                if ch == "6":
                    assert img.getpixel((one[0]["x"] + c, one[0]["y"] + r)) == fill, (r, c)
        # night: the backdrop (clear of EVENTS' panels and of the ending's)
        # darker than by day — at three spots of four at least (a firework
        # may be passing one)
        spots = ((4, 44), (40, 70), (90, 100), (20, 130))
        darker = [sum(img.getpixel(p)) < sum(day.getpixel(p)) for p in spots]
        assert sum(darker) >= 3, [(p, day.getpixel(p), img.getpixel(p)) for p in spots]


# ---- the CHAMPION mark -----------------------------------------------------------
def test_the_champion_mark_is_saved_once_survives_a_power_cycle_and_never_drops():
    """A win at MAX 3X (level 4) writes SV_CHAMP = 5 to the battery with the
    win (believed); after a power cycle DRIVERS shows CHAMPION MAX 3X above
    the slot list (tilemap) and HOME too; a later win at HARD leaves it at 5
    (and still plays the ending)."""
    with Session() as s:
        a_career(s)
        set_level(s, 4)
        race_to_results(s)
        blk = slot(s)
        assert believed(blk) and blk[SV_CHAMP] == 5, blk[SV_CHAMP]
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        leave_ending(s)
        assert slot(s) == blk
    with Session(battery="keep") as s:
        g = s.g
        g.pass_intro(at=60)
        s.m.advance(28)
        g.tap("start")
        g.wait_scene(1)
        s.m.advance(20)
        champion_mark(s, 4)
        s.screenshot(SHOTS / "drivers_mark.png")
        g.pick_driver(0)
        champion_mark(s, 4)
        s.screenshot(SHOTS / "home_mark.png")
        set_level(s, 1)
        race_to_results(s)
        blk = slot(s)
        assert believed(blk) and blk[SV_CHAMP] == 5, "a lower win lowered the mark"
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        assert card_values(s.text_rows())["LEVEL"] == "HARD"


def credits(sav) -> int:
    return int("".join(f"{x:02x}" for x in reversed(sav[4:8])))     # SV_CREDITS, BCD


def ladder_to(s: Session, steps: str, level: int, shot=None):
    """From HOME: OPTIONS' LEVEL row, `steps` taps ("r"/"l"), the row in the
    BG3 map in VRAM and the career's level byte read back, then B to HOME."""
    g = s.g
    g.home_pick(play.HOME_OPTIONS)
    g.tap("down")
    g.tap("down")
    for k in steps:
        g.tap({"r": "right", "l": "left"}[k])
    row = s.text_rows()[10].strip()
    assert row == f">LEVEL   {LEVEL_NAMES[level]}", row
    assert g.sav()[INC["SV_LEVEL"]] == level
    if shot:
        s.screenshot(shot)
    g.tap("b", settle=30)
    assert s.u8("US_PAGE") == play.MP_HOME
    assert f"LEVEL {LEVEL_NAMES[level]}" in s.text_rows()[25]


def open_to(s: Session, level: int):
    """(int16) The levels up to `level` open, as a career that has won the
    GRAND FINAL on the level below it has them: the CHAMPION mark (SV_CHAMP,
    what opens a MAX level) poked to `level` in work RAM — the menu showing.
    (int17) On a MAX level its climb has reached the GRAND FINAL (SV_MRUN,
    the level's run at the last event). A test aid of poke_career's kind;
    the unlock and the climb themselves are driven below."""
    b = bytearray(s.g.sav())
    b[SV_CHAMP] = level
    if level >= 2:
        b[SV_MRUN] = level << 4 | GF
    s.m.write_bytes(W, s.at("US_SAV"), bytes(b))


def ladder_win(s: Session, level: int, unlocked: str = "") -> tuple:
    """The GRAND FINAL won on the career's own level (the hook off): the
    prize banked (credits in the block, RESULTS' PRIZE line in VRAM) against
    the ladder's formula; CONTINUE plays the ending, its card naming the
    level; the podium's firework counts. Returns (mean, most, slot block)."""
    assert s.u8("US_ENDLV") == 0, "the test hook is on"
    g = s.g
    before = credits(g.sav())
    race_to_results(s)
    assert s.u8("US_LEVEL") == level, "the race was not run at the career's level"
    want = CAT.level_prize(CAT.EVENTS[GF][4][0], level)
    m = re.search(r"PRIZE\s+(\d+)", s.text_rows()[23])
    assert m and int(m.group(1)) == want, (s.text_rows()[23], want)
    assert credits(g.sav()) - before == want, f"paid {credits(g.sav()) - before}, the formula {want}"
    blk = slot(s)
    continue_(s)
    wait_section(s, SEC["SEC_CARD"])
    assert card_values(s.text_rows())["LEVEL"] == LEVEL_NAMES[level]
    assert unlock_line(s) == unlocked, (unlock_line(s), unlocked)
    s.screenshot(SHOTS / f"ladder_card_level{level}.png")
    s.g.tap("start", settle=1)
    wait_section(s, SEC["SEC_POD"])
    s.m.advance(100)                                # (the first shells' climb)
    c = podium_counts(s, 380)
    leave_ending(s)
    return sum(c) / len(c), max(c), blk


def test_a_grand_final_won_at_max_3x_through_the_ladder_pays_and_plays_the_ending():
    """(int16) The level chosen on OPTIONS — the ladder's own path, US_ENDLV
    never written: MAX 3X (level 4; open — the career has won at MAX 2X).
    The GRAND FINAL won there pays MAX 3X's prize (credits in the block and
    RESULTS' PRIZE line, against gen_game_data.level_prize) AND plays the
    ending: the card's LEVEL in the BG3 map is MAX 3X and it says MAX 4X
    UNLOCKED!, the battery's CHAMPION byte is level + 1 = 5, HOME's mark
    (tilemap) reads MAX 3X. Then MAX 2X (one step left), won again: its card
    says MAX 2X with no unlock line, the mark stays 5, and MAX 3X's fireworks
    (OAM, every podium frame) are at least MAX 2X's, mean and most."""
    with Session() as s:
        a_career(s)
        open_to(s, 4)
        ladder_to(s, "rrrr", 4, shot=SHOTS / "options_max3x.png")
        mean3, most3, blk = ladder_win(s, 4, "MAX 4X UNLOCKED!")
        assert believed(blk) and blk[SV_CHAMP] == 4 + 1, blk[SV_CHAMP]
        champion_mark(s, 4)
        s.screenshot(SHOTS / "home_mark_max3x.png")
        ladder_to(s, "l", 3)
        mean2, most2, blk = ladder_win(s, 3)
        assert believed(blk) and blk[SV_CHAMP] == 4 + 1, "a lower win lowered the mark"
    print(f"fireworks (mean, most): MAX 2X {mean2:.2f} / {most2}, MAX 3X {mean3:.2f} / {most3}")
    assert mean3 >= mean2 and most3 >= most2, ((mean2, most2), (mean3, most3))


def ending_unskipped(s: Session, climb: int = 100) -> dict:
    """From the card, no button pressed, to HOME, a frame at a time: the
    ending's tick counter steps once a frame (no frame dropped), the main
    loop's stamp (US_LOAD_V) is inside the frame, and on every podium frame
    from `climb` on (the first shells' climb) the fireworks are counted in
    OAM as the PPU holds it, no sprite on the picture outside fgt_show's and
    the ending's claims and no line past 32 sprites / 34 slivers. Returns the
    sections seen, the frames, the dearest frame and the podium counts."""
    lines = 312 if s.u16("ES_RGN_PAL") else 262
    lo, hi = oam_claim(s)
    show = s.sym("ES_O_FGT_SH_OAM", "menu")
    prev = en(s, "EN_FR")
    worst, frames, secs, counts = 0, 0, set(), []
    for f in range(4000):
        s.m.advance(1)
        if s.u8("US_PAGE") != MP_END:
            break
        if s.u16("US_MRELOAD", "menu"):
            prev = None                             # (a blanked reload: no tick)
            continue
        now = en(s, "EN_FR")
        if prev is not None:
            assert now == (prev + 1) & 0xFFFF, f"frame {f}: the ending's tick dropped a frame ({prev} -> {now})"
        prev = now
        sec = en(s, "EN_SEC")
        secs.add(sec)
        v = s.u16("US_LOAD_V")
        worst = max(worst, v - 225 if v >= 225 else v + (lines - 225))
        frames += 1
        if sec == SEC["SEC_POD"] and en(s, "EN_T") >= climb:
            o = s.oam()
            stray = [e["i"] for e in o if e["y"] < 224 and not (lo <= e["i"] < hi)
                     and not (show["start"] <= e["i"] < show["start"] + show["size"])]
            assert not stray, f"frame {f}: sprites outside the claims on the picture: {stray}"
            counts.append(sum(1 for e in o[lo + 2:hi] if e["y"] < 224))
            spr, sl = line_load(s)
            assert max(spr) <= 32 and max(sl) <= 34, f"frame {f}: a line holds {max(spr)} sprites / {max(sl)} slivers"
    else:
        raise AssertionError("the ending never left")
    for _ in range(200):
        if s.u8("US_PAGE") == play.MP_HOME and s.u16("US_MRELOAD", "menu") == 0:
            break
        s.m.advance(1)
    assert s.u8("US_PAGE") == play.MP_HOME
    s.m.advance(30)                                 # (HOME drawn: leave_ending's settle)
    return {"secs": secs, "frames": frames, "worst": worst, "lines": lines, "counts": counts}


def test_a_grand_final_won_at_max_9x_through_options_plays_the_whole_ending():
    """(int17, audit A1-4) MAX 9X reached the game's way — the career has won
    the GRAND FINAL at MAX 8X (the mark, SV_CHAMP 10, the only poke), the
    LEVEL row stepped ten times right on OPTIONS, US_ENDLV never written.
    The GRAND FINAL won there pays MAX 9X's prize (RESULTS' PRIZE line and
    the credits, against gen_game_data.level_prize), the battery's mark is
    11, and the card says MAX 9X with no unlock line (nothing is above it).
    Unskipped to HOME: every section runs, the tick steps once a frame, no
    frame overruns, and the podium's fireworks (OAM, every frame) stay inside
    their claim and the per-line limits. Then NORMAL (ten steps left), won:
    the mark stays 11, and MAX 9X's sky is far fuller than NORMAL's (mean at
    least four times, the most at once higher) — both reached on OPTIONS."""
    with Session() as s:
        a_career(s)
        open_to(s, 10)
        ladder_to(s, "r" * 10, 10, shot=SHOTS / "options_max9x.png")
        assert s.u8("US_ENDLV") == 0, "the test hook is on"
        g = s.g
        before = credits(g.sav())
        race_to_results(s)
        assert s.u8("US_LEVEL") == 10 and s.u8("US_ENDLV") == 0
        want = CAT.level_prize(CAT.EVENTS[GF][4][0], 10)
        m = re.search(r"PRIZE\s+(\d+)", s.text_rows()[23])
        assert m and int(m.group(1)) == want, (s.text_rows()[23], want)
        assert credits(g.sav()) - before == want, f"paid {credits(g.sav()) - before}, the formula {want}"
        blk = slot(s)
        assert believed(blk) and blk[SV_CHAMP] == 11, blk[SV_CHAMP]
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        assert card_values(s.text_rows())["LEVEL"] == "MAX 9X"
        assert unlock_line(s) == "", unlock_line(s)
        s.screenshot(SHOTS / "card_max9x_options.png")
        run = ending_unskipped(s)
        c9 = run["counts"]
        print(f"MAX 9X through OPTIONS: {run['frames']} frames, the dearest {run['worst']} of {run['lines']} "
              f"lines; fireworks mean {sum(c9) / len(c9):.2f}, most {max(c9)} over {len(c9)} podium frames")
        assert run["secs"] >= {SEC["SEC_CARD"], SEC["SEC_POD"], SEC["SEC_ROLL"], SEC["SEC_HOLD"]}, run["secs"]
        assert run["worst"] < run["lines"], run["worst"]
        assert max(c9) <= CONST["FGEN_SLOTS"] * FX["FGEN_P"]
        assert slot(s) == blk, "the ending changed the career on the battery"
        champion_mark(s, 10)
        ladder_to(s, "l" * 10, 0)
        mean0, most0, blk = ladder_win(s, 0)
        assert believed(blk) and blk[SV_CHAMP] == 11, "a lower win lowered the mark"
    mean9 = sum(c9) / len(c9)
    print(f"fireworks (mean, most): NORMAL {mean0:.2f} / {most0}, MAX 9X {mean9:.2f} / {max(c9)}")
    assert mean9 >= 4 * mean0 and max(c9) > most0, ((mean0, most0), (mean9, max(c9)))


# ---- (int16) the unlock: a MAX level opens with the GRAND FINAL won below it --
def options_levels(s: Session) -> list:
    """OPTIONS from HOME: the LEVEL row's name (in VRAM) stepped left until a
    press changes nothing, then right until one changes nothing — every
    level the selector offers — then back to the level it started on and
    B to HOME. Returns the names offered, in order."""
    g = s.g
    g.home_pick(play.HOME_OPTIONS)
    g.tap("down")
    g.tap("down")

    def name():
        row = s.text_rows()[10].strip()
        assert row.startswith(">LEVEL"), row
        return row[len(">LEVEL"):].strip()

    start = name()
    for _ in range(len(LEVEL_NAMES) + 1):
        was = name()
        g.tap("left")
        if name() == was:
            break
    seen = [name()]
    for _ in range(len(LEVEL_NAMES) + 1):
        g.tap("right")
        if name() == seen[-1]:
            break
        seen.append(name())
    while name() != start:
        g.tap("left")
    g.tap("b", settle=30)
    assert s.u8("US_PAGE") == play.MP_HOME
    return seen


def test_a_new_career_offers_normal_and_hard_and_a_normal_win_opens_nothing():
    """(int16) A new career: OPTIONS' LEVEL offers NORMAL and HARD only
    (right from HARD changes nothing; the row in VRAM). The GRAND FINAL won
    on NORMAL plays the ending with NO unlock line on the card (HARD is
    always open), SV_CHAMP 1 on the battery, and still NORMAL / HARD only."""
    with Session() as s:
        a_career(s)
        assert options_levels(s) == ["NORMAL", "HARD"]
        race_to_results(s)
        assert slot(s)[SV_CHAMP] == 1
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        assert card_values(s.text_rows())["LEVEL"] == "NORMAL"
        assert unlock_line(s) == "", unlock_line(s)
        leave_ending(s)
        assert options_levels(s) == ["NORMAL", "HARD"]


def test_a_hard_win_opens_max_says_so_on_the_card_and_keeps_it_after_a_power_cycle():
    """(int16) The GRAND FINAL won on HARD: the card says MAX UNLOCKED! (the
    BG3 map in VRAM, centred on row 20, in the card's gold), the battery's
    SV_CHAMP is 2, and OPTIONS now offers MAX — and no further. (int17) MAX's
    climb starts at ROOKIE CUP 1: the battery's run is MAX's at 0 ($20) and
    HARD's shared progress is still the whole calendar. After a power cycle
    (the battery kept) MAX is still offered and SV_CHAMP still 2; on MAX,
    EVENTS offers ROOKIE CUP 1 alone (each event's detail line in VRAM),
    back on HARD every event. The final won on HARD again: no second unlock
    line."""
    with Session() as s:
        a_career(s)
        ladder_to(s, "r", 1)
        race_to_results(s)
        assert slot(s)[SV_CHAMP] == 2
        assert (slot(s)[SV_MRUN], slot(s)[SV_PROG]) == (2 << 4, GF), (slot(s)[SV_MRUN], slot(s)[SV_PROG])
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        assert card_values(s.text_rows())["LEVEL"] == "HARD"
        row = s.text_rows()[UNLOCK_ROW]
        assert row.strip() == "MAX UNLOCKED!", row
        assert row.index("M") == (32 - len("MAX UNLOCKED!")) // 2, row
        shot = s.screenshot(SHOTS / "card_max_unlocked.png")
        gold = rgb(s.cgram(0, 16)[5])
        x0 = row.index("M") * 8
        assert gold in {shot.getpixel((x, UNLOCK_ROW * 8 + y)) for x in range(x0, x0 + 8) for y in range(8)}, \
            "the unlock line is not in the card's gold"
        leave_ending(s)
        assert options_levels(s) == ["NORMAL", "HARD", "MAX"]
    with Session(battery="keep") as s:
        g = s.g
        g.boot_to_home()
        assert slot(s)[SV_CHAMP] == 2 and g.sav()[SV_CHAMP] == 2
        assert options_levels(s) == ["NORMAL", "HARD", "MAX"]
        assert g.sav()[INC["SV_LEVEL"]] == 1, "the level moved off HARD"
        ladder_to(s, "r", 2)
        assert s.events_open() == [True] + [False] * GF, "MAX's climb does not start at ROOKIE CUP 1"
        ladder_to(s, "l", 1)
        assert s.events_open() == [True] * (GF + 1), "HARD lost its events"
        race_to_results(s)
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        assert card_values(s.text_rows())["LEVEL"] == "HARD"
        assert unlock_line(s) == "", f"a second unlock line: {unlock_line(s)!r}"
        assert slot(s)[SV_CHAMP] == 2


def test_winning_maxs_final_opens_max_2x_at_rookie_cup_1_and_max_keeps_every_event():
    """(int17) MAX's climb at the GRAND FINAL (the run $2B; the mark 2, HARD
    won), HARD's shared progress the whole calendar. The final won on MAX:
    the card says MAX 2X UNLOCKED!, the battery's mark is 3 and its run MAX
    2X's at ROOKIE CUP 1 ($30), the shared progress untouched. Then, after a
    power cycle, on OPTIONS: MAX 2X offers ROOKIE CUP 1 alone (EVENTS'
    detail lines in VRAM), MAX — won — every event, HARD every event."""
    with Session() as s:
        a_career(s)
        open_to(s, 2)
        ladder_to(s, "rr", 2)
        assert s.events_open() == [True] * (GF + 1)
        race_to_results(s)
        blk = slot(s)
        assert believed(blk) and blk[SV_CHAMP] == 3, blk[SV_CHAMP]
        assert (blk[SV_MRUN], blk[SV_PROG]) == (3 << 4, GF), (blk[SV_MRUN], blk[SV_PROG])
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        assert unlock_line(s) == "MAX 2X UNLOCKED!", unlock_line(s)
        leave_ending(s)
        assert slot(s) == blk
    with Session(battery="keep") as s:
        g = s.g
        g.boot_to_home()
        assert g.sav()[SV_MRUN] == 3 << 4 and g.sav()[INC["SV_LEVEL"]] == 2
        assert s.events_open() == [True] * (GF + 1), "MAX, won, lost events"
        ladder_to(s, "r", 3)
        assert s.events_open() == [True] + [False] * GF, "MAX 2X's climb does not start at ROOKIE CUP 1"
        ladder_to(s, "ll", 1)
        assert s.events_open() == [True] * (GF + 1), "HARD lost its events"
        assert g.sav()[SV_PROG] == GF and g.sav()[SV_MRUN] == 3 << 4


def test_a_career_saved_above_its_open_levels_is_held_down_on_load():
    """(int16) A career on the battery at MAX 9X that never won the final
    (as a preview ROM before the unlock rule could save it: SV_LEVEL 10,
    HARD's bit, SV_CHAMP 0, checksummed and saved by the game): after a power
    cycle it loads at HARD, its top open level — SV_LEVEL 1 in work RAM,
    US_LEVEL 1, HOME's LEVEL line and OPTIONS (VRAM) say HARD, and OPTIONS
    offers NORMAL and HARD only."""
    with Session() as s:
        g = s.g
        a_career(s)
        b = bytearray(g.sav())
        b[INC["SV_LEVEL"]] = 10
        b[SV_OPT] |= play.OPT_HARD
        s.m.write_bytes(W, s.at("US_SAV"), bytes(b))
        g.home_pick(play.HOME_SAVE)
        blk = slot(s)
        assert believed(blk) and blk[INC["SV_LEVEL"]] == 10 and blk[SV_CHAMP] == 0
    with Session(battery="keep") as s:
        g = s.g
        g.boot_to_home()
        assert g.sav()[INC["SV_LEVEL"]] == 1 and s.u8("US_LEVEL") == 1
        assert "LEVEL HARD" in s.text_rows()[25], s.text_rows()[25]
        assert options_levels(s) == ["NORMAL", "HARD"]


def test_a_debug_session_offers_every_level_and_writes_nothing():
    """(int16) The title's code: OPTIONS offers all eleven levels, NORMAL to
    MAX 9X (the row in VRAM), with no GRAND FINAL won — in work RAM only:
    all of cartridge RAM is byte for byte as before the code, and (int17,
    audit A1-4) no byte of it was WRITTEN at all — the memory system's write
    counters, so a write of the value already there fails too. The
    instrument is checked first: the career's own start does write."""
    with Session() as s:
        w0 = s.battery_writes()
        s.g.boot_to_home(name="OWN")
        assert s.battery_writes() != w0, "the write counters missed a new career's save"
    with Session(battery="keep") as s:
        g = s.g
        before = s.battery_bytes()
        w0 = s.battery_writes()
        g.pass_intro()
        s.m.advance(90)
        for b in CODE:
            g.tap(b, settle=3)
        s.m.advance(20)
        assert s.u8("US_CODE") != 0
        g.tap("start")
        g.wait_scene(D.SCENE_MENU)
        assert s.u8("US_PAGE") == play.MP_HOME
        assert g.sav()[SV_CHAMP] == 0
        assert options_levels(s) == LEVEL_NAMES
        ladder_to(s, "r" * 10, 10)
        g.buy_car(0)                                    # (RACE needs a car)
        assert s.events_open() == [True] * (GF + 1), "(int17) DEBUG: not every event open on MAX 9X"
        assert s.battery_bytes() == before, "a DEBUG session's levels wrote the battery"
        s.assert_no_battery_writes(w0, "a DEBUG session's levels")


def test_a_debug_session_plays_the_ending_and_writes_nothing():
    """The title's code (a DEBUG session): its GRAND FINAL win plays the
    ending — card, podium, roll, HOME — and all of cartridge RAM is byte for
    byte as before the code, and (int17, audit A1-4) not one byte of it was
    written (the write counters)."""
    with Session() as s:
        s.g.boot_to_home(name="OWN")
    with Session(battery="keep") as s:
        g = s.g
        before = s.battery_bytes()
        w0 = s.battery_writes()
        g.pass_intro()
        s.m.advance(90)
        for b in CODE:
            g.tap(b, settle=3)
        s.m.advance(20)
        assert s.u8("US_CODE") != 0
        g.tap("start")
        g.wait_scene(D.SCENE_MENU)
        assert s.u8("US_PAGE") == play.MP_HOME
        g.buy_car(7)
        race_to_results(s)
        assert g.sav()[SV_CHAMP] == 1, "the session's work-RAM career keeps its mark"
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        assert card_values(s.text_rows())["DRIVER"] == "DBG"
        g.tap("start", settle=1)
        wait_section(s, SEC["SEC_POD"])
        g.tap("start", settle=1)
        s.m.advance(30)
        leave_ending(s)
        assert s.battery_bytes() == before, "a DEBUG session's ending wrote to the battery"
        s.assert_no_battery_writes(w0, "a DEBUG session's race, win and ending")


# ---- waiting, and the frame budget ------------------------------------------------
def test_unskipped_the_ending_runs_to_home_and_no_frame_overruns_at_max_9x():
    """MAX 9X (level 10), no button pressed: the card, the podium, the roll
    and the hold each run their length and the menu reaches HOME; on every
    frame from the card to HOME the ending's tick counter steps once (no
    frame dropped) and the main loop's stamp (US_LOAD_V) is inside the
    frame. The roll's screenshots are kept."""
    with Session() as s:
        a_career(s)
        set_level(s, 10)
        race_to_results(s)
        continue_(s)
        wait_section(s, SEC["SEC_CARD"])
        lines = 312 if s.u16("ES_RGN_PAL") else 262
        prev = en(s, "EN_FR")
        worst, frames, secs = 0, 0, set()
        for f in range(4000):
            s.m.advance(1)
            if s.u8("US_PAGE") != MP_END:
                break
            if s.u16("US_MRELOAD", "menu"):
                prev = None                         # (a blanked reload: no tick)
                continue
            now = en(s, "EN_FR")
            if prev is not None:
                assert now == (prev + 1) & 0xFFFF, f"frame {f}: the ending's tick dropped a frame ({prev} -> {now})"
            prev = now
            sec = en(s, "EN_SEC")
            secs.add(sec)
            v = s.u16("US_LOAD_V")
            cost = v - 225 if v >= 225 else v + (lines - 225)
            worst = max(worst, cost)
            frames += 1
            if sec == SEC["SEC_ROLL"] and en(s, "EN_T") in (200, 400):
                s.screenshot(SHOTS / f"credits_{en(s, 'EN_T')}.png")
                prev = None                         # (a screenshot spends a frame)
        else:
            raise AssertionError("the ending never left")
        for _ in range(200):
            if s.u8("US_PAGE") == play.MP_HOME and s.u16("US_MRELOAD", "menu") == 0:
                break
            s.m.advance(1)
        assert s.u8("US_PAGE") == play.MP_HOME
        print(f"MAX 9X ending: {frames} frames, the dearest {worst} of {lines} lines")
        assert secs >= {SEC["SEC_CARD"], SEC["SEC_POD"], SEC["SEC_ROLL"], SEC["SEC_HOLD"]}, secs
        assert worst < lines, worst
