"""forge_gt (SUPERFORGE GT) — the race's pause menu: RESUME, RESTART RACE,
EXIT TO MENU (engine/features/fgt_hud/fgt_pause.asm).

runtime: ~12 min (three whole races, a dozen part-races).

The owner: "The pause menu should have a 'restart race' and 'exit to menu'
option if you want to quit without saving progress." Driven through the pad
on the lockstep Machine, read from the output regions:

  panel     the menu as the PPU draws it: its three labels and the cursor
            read from the BG3 map in VRAM, the cursor's row in the gold
            colour set and the rest in white, the backed glyphs in the
            text CHR against the font file, and screenshot pixels of the
            panel's ground and the gold cursor against CGRAM; one screenshot
            per highlighted option
  restart   from the final lap: the grid again — the countdown's first
            frames, the clock at nought, LAP 1/n on the surface, the lights
            on OAM, no laps kept — with ALL of cartridge RAM byte-identical
            and not one battery write since the race began, the career in
            work RAM as it was; then the restarted race run to the flag
            pays its prize once and writes the battery slot once
  reset     a restarted race (HARD) runs EXACTLY as a fresh one: from the
            same countdown frame under the same pad, every car's position,
            heading, speed and lap and the badge agree on every frame
  exit      from a race: EVENTS (not HOME, not RESULTS), cartridge RAM
            byte-identical and unwritten, the career as it was before the
            race (credits, progress, garage, best laps), the menu's song;
            the next race starts and finishes normally
  debug     a DEBUG session: exit lands on EVENTS with the DBG career
            intact, a restart keeps it too, and nothing is written
  ten       ten restarts in a row, paused on the grid: the CPU's stack
            pointer at the start lights the same every time, and the race's
            state, the audio globals and the driver's queue the same
  sound     the menu's move sound plays on an effect channel while the race
            is paused, the engine never sounds under the menu, and nothing
            the race played is left on an effect channel after a restart or
            an exit
  finish    paused on the very tick the player would cross the line:
            nothing finishes while paused; resumed, the flag falls once and
            the prize is paid once
"""
import ctypes
import os
import re
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
sys.path.insert(0, str(SUPERFORGE / "vendor"))

import fgt_drive as D  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import mesen_runner as MR  # noqa: E402
import play  # noqa: E402
from fgt_drive import SR, Session, W  # noqa: E402
from machine import MemoryType  # noqa: E402

SHOTS = Path(os.environ.get("FGT_SHOTS", SUPERFORGE / "build" / "fgt" / "shots" / "pause_menu"))
DSP, ARAM = MemoryType.SpcDspRegisters, MemoryType.SpcRam
LABELS = ["RESUME", "RESTART RACE", "EXIT TO MENU"]
PANEL_ROW, PANEL_COL, PANEL_W = 8, 8, 15            # fgt_pause.asm FGPM_*
SOLID, CURSOR = ord("{") - 32, ord("|") - 32         # the backed space and '>'
TEXT_WHITE, TEXT_GOLD = 0, 1                         # ui_convert.py's colour sets
MP_EVENTS, MP_RESULTS = 4, 5                         # scenes/menu.asm
COUNTDOWN = 200                                      # forge_gt.inc FGT_COUNTDOWN
SV_PB = 54                                           # forge_gt.inc: the best laps
EV_FINISH = 16
# the audio driver's effect channels in its RAM (tests/fgt_engine_probe.py)
DRV_SFX_IDS = 0x0014
# the effect ids, read from the export (the ending's `firework` moved the
# rivals' block up one; a hard-coded range went stale silently)
_SFX = {m.group(1): int(m.group(2)) for m in re.finditer(
    r"^\s*(\w+) = (\d+)$", re.search(r"\.enum SFX(.*?)\.endenum", (
        SUPERFORGE / "assets/fgt_audio/export/tad_audio_enums.inc").read_text(), re.S).group(1), re.M)}
ENGINE_IDS = range(_SFX["engine_four"], _SFX["engine_proto_tx"] + 1)
RIVAL_IDS = range(_SFX["rival_four"], _SFX["rival_pack"] + 1)
MENU_MOVE, MENU_SELECT = _SFX["menu_move"], _SFX["menu_select"]
assert (ENGINE_IDS, MENU_MOVE, MENU_SELECT) == (range(14, 34), 12, 9)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()
    SHOTS.mkdir(parents=True, exist_ok=True)


# --- reading the menu off the PPU ---------------------------------------------------
def panel(s: Session):
    """(labels, cursor row, gold rows) as the BG3 map in VRAM holds them."""
    base = s.at("ES_V_FGT_TXT_MAP", "race")
    words = s.vram_words(base + PANEL_ROW * 32, 32 * 4)
    top = words[PANEL_COL:PANEL_COL + PANEL_W]
    if any(w & 0x3FF != SOLID for w in top):
        return None
    labels, cursor, gold = [], None, []
    for i in range(3):
        row = words[(i + 1) * 32 + PANEL_COL:(i + 1) * 32 + PANEL_COL + PANEL_W]
        tiles = [w & 0x3FF for w in row]
        assert tiles[0] == SOLID and tiles[-1] == SOLID, f"row {i}: no margins {tiles}"
        if tiles[1] == CURSOR:
            cursor = i
        else:
            assert tiles[1] == SOLID, f"row {i}: cursor cell {tiles[1]}"
        text = "".join(" " if t == SOLID else chr(t) for t in tiles[2:-1])
        assert all(t == SOLID or ord("A") <= t <= ord("Z") for t in tiles[2:-1]), tiles
        labels.append(text.rstrip())
        pals = {(w >> 10) & 7 for w in row}
        assert len(pals) == 1, f"row {i} mixes colour sets {pals}"
        if pals == {TEXT_GOLD}:
            gold.append(i)
        else:
            assert pals == {TEXT_WHITE}, pals
    return labels, cursor, gold


def panel_cleared(s: Session) -> bool:
    base = s.at("ES_V_FGT_TXT_MAP", "race")
    words = s.vram_words(base + PANEL_ROW * 32, 32 * 4)
    return all(words[r * 32 + c] & 0x3FF == 0
               for r in range(4) for c in range(PANEL_COL, PANEL_COL + PANEL_W))


def sram_writes(s: Session) -> list:
    """Every cartridge-RAM byte's write count since power-on."""
    return [s.m.writes(SR, a) for a in range(256)]


def drv_sfx(s: Session) -> tuple:
    """The two effect channels' effect ids in the audio driver ($ff none)."""
    z = s.m.read_bytes(ARAM, DRV_SFX_IDS, 2)
    return z[0], z[1]


def stack_pointer(s: Session) -> int:
    """The CPU's S register at the Machine's park (scanline 224, the frame's
    work done: the main loop waits in sm_frame_sync)."""
    lib = s.m._lib
    buf = (ctypes.c_uint8 * MR._SNES_STATE_BUF_BYTES)()
    lib.GetConsoleState(ctypes.cast(buf, ctypes.c_void_p), MR._CONSOLE_TYPE_SNES)
    raw = bytes(buf)
    MR._validate_snes_state_layout(raw)
    a = MR._OFF_SNES_CPU_A
    return raw[a + 6] | raw[a + 7] << 8               # A, X, Y, S: S is A + 6


def tap(s: Session, button: str, settle=8):
    s.m.advance(2, pad1={button: True})
    if settle:
        s.m.advance(settle)


def open_menu(s: Session):
    tap(s, "start")
    assert s.g.race("US_PAUSE") == 1, "START did not pause the race"
    p = panel(s)
    assert p and p[0] == LABELS and p[1] == 0 and p[2] == [0], f"the menu as drawn: {p}"


def choose(s: Session, item: int):
    """From an open menu with the cursor on RESUME."""
    for i in range(item):
        tap(s, "down")
        assert panel(s)[1] == i + 1
    tap(s, "a", settle=2)


def wait_grid(s: Session, max_frames=200):
    """Through the restart's fade: until the race scene is ticking its grid."""
    for _ in range(max_frames):
        s.m.advance(1)
        if s.g.scene() == D.SCENE_RACE and s.u8("ES_SM_CTL", None, 2) == 0 \
                and s.g.race("US_PHASE") == 0 and s.g.race("US_TIMER") < COUNTDOWN:
            return
    raise AssertionError("the restart never reached the grid")


def at_timer(s: Session, t: int):
    for _ in range(600):
        if s.g.scene() == D.SCENE_RACE and s.g.race("US_PHASE") == 0 and s.g.race("US_TIMER") == t:
            return
        s.m.advance(1)
    raise AssertionError(f"countdown {t} never came")


class _Stop(Exception):
    pass


def drive_until(s: Session, pred, max_frames=20000):
    """The scripted driver (play.Career.drive) until `pred(s)` holds."""
    def hook(_f, _g):
        if pred(s):
            raise _Stop
    try:
        s.g.drive(max_frames=max_frames, on_frame=hook)
    except _Stop:
        return
    raise AssertionError("the race ended before the moment came")


def grid(s: Session):
    """Every car's kernel fields (position, heading, speed, model, paint,
    waypoint, lap, place, the stats resolved for it — play.FIELDS up to
    AITOP; the followers' words after them are the player's car's scratch)
    and the badge."""
    kern = play.FIELDS[:play.FIELDS.index("AITOP") + 1]
    return [{f: c[f] for f in kern} for c in s.g.cars()], s.g.race("US_PLACE")


def career_pb(sav: bytes) -> bytes:
    return bytes(sav[SV_PB:SV_PB + 12])


# =============================================================================
def test_the_panel_its_glyphs_and_each_option_highlighted():
    font = (D.ASSETS / "fgt_font.bin").read_bytes()

    def tile_px(b: bytes):
        return [[((b[r * 2] >> (7 - c)) & 1) | (((b[r * 2 + 1] >> (7 - c)) & 1) << 1)
                 for c in range(8)] for r in range(8)]
    with Session() as s:
        D.on_grid(s, event=0)
        D.to_green(s)
        s.m.advance(240, pad1={"b": True})
        open_menu(s)
        # ---- the backed glyphs in the race's text CHR: the font's capitals,
        # space and '>' with every clear pixel the dark colour 2 -------------
        chr_base = s.at("ES_V_FGT_TXT_CHR", "race")
        got = s.vram(chr_base + ord("A") * 8, 28 * 16)
        srcs = list(range(ord("A") - 32, ord("Z") - 32 + 1)) + [0, ord(">") - 32]
        for k, src in enumerate(srcs):
            want = [[c or 2 for c in row] for row in tile_px(font[src * 16:src * 16 + 16])]
            assert tile_px(got[k * 16:k * 16 + 16]) == want, f"backed glyph {k} (font tile {src})"
        cg = s.cgram(0, 16)
        dark, gold_ink = D.rgb555(cg[2]), {D.rgb555(cg[4 + 1]), D.rgb555(cg[4 + 3])}
        for item in range(3):
            if item:
                tap(s, "down")
            labels, cursor, gold = panel(s)
            assert labels == LABELS and cursor == item and gold == [item]
            img = s.screenshot(SHOTS / f"pause_menu_{item}_{LABELS[item].replace(' ', '_').lower()}.png")
            # the panel's top row: its ground, all dark
            for x in range(PANEL_COL * 8, (PANEL_COL + PANEL_W) * 8, 7):
                assert img.getpixel((x, PANEL_ROW * 8 + 6)) == dark, f"panel ground at x={x}"
            # the cursor's cell holds gold ink, the other rows' cursor cells none
            for i in range(3):
                y0, x0 = (PANEL_ROW + 1 + i) * 8, (PANEL_COL + 1) * 8
                px = {img.getpixel((x0 + dx, y0 + dy)) for dx in range(8) for dy in range(8)}
                assert bool(px & gold_ink) == (i == item), f"row {i}: cursor ink {px}"
                assert dark in px
        tap(s, "start")                          # START leaves it
        assert s.g.race("US_PAUSE") == 0
        s.m.advance(4)
        assert panel_cleared(s), "the panel stayed on the screen after the pause"
        # ---- paused on the grid: the PAUSE banner, the countdown frozen -----
        s.m.advance(1)
    with Session() as s:
        D.on_grid(s, event=0)
        at_timer(s, 150)
        open_menu(s)
        t = s.g.race("US_TIMER")
        s.m.advance(90)
        assert s.g.race("US_TIMER") == t, "the countdown ran while paused"
        assert not any(o["large"] and o["y"] < 224 for o in s.oam()[0:3]), "the lights hid the banner"
        s.screenshot(SHOTS / "pause_menu_on_the_grid.png")
        tap(s, "start", settle=0)
        s.m.advance(4)
        assert s.g.race("US_TIMER") < t and s.g.race("US_PAUSE") == 0
        assert any(o["large"] and o["y"] < 224 for o in s.oam()[0:3]), "the lights did not come back"


def test_restart_on_the_final_lap_keeps_nothing_and_the_next_finish_pays_once():
    event = 0
    laps, prizes = CAT.EVENTS[event][2], CAT.EVENTS[event][4]
    with Session() as s:
        D.on_grid(s, event=event, credits=1000, prog=0)
        sav0, bat0, w0 = s.g.sav(), s.battery_bytes(), sram_writes(s)
        at_timer(s, 150)
        grid0 = grid(s)
        drive_until(s, lambda s: s.g.cars()[0]["LAP"] == laps and s.g.race("US_PHASE") == 1)
        s.m.advance(30)
        assert s.g.race("US_PHASE") == 1 and s.u8("US_LAPN") == laps - 1, "not on the final lap"
        open_menu(s)
        choose(s, 1)                             # RESTART RACE
        wait_grid(s)
        s.m.advance(2)
        # ---- the grid again --------------------------------------------------
        assert s.g.scene() == D.SCENE_RACE and s.g.race("US_PHASE") == 0
        assert COUNTDOWN - 10 < s.g.race("US_TIMER") < COUNTDOWN
        assert s.g.race("US_PAUSE") == 0 and s.g.race("US_PLACE") >= 1
        assert struct.unpack("<3H", s.m.read_bytes(W, s.at("US_CLOCK", "race"), 6)) == (0, 0, 0)
        assert s.u8("US_LAPN") == 0, "the abandoned laps were kept"
        at_timer(s, 150)
        assert grid(s) == grid0, "not the grid the race began from"
        rows = s.text_rows()
        assert f"LAP 1/{laps}" in rows[1] and "0'00\"00" in rows[1], rows[1]
        assert sum(1 for o in s.oam()[0:3] if o["large"] and o["y"] < 224) == 3, "no start lights"
        assert panel_cleared(s)
        # ---- nothing of the attempt kept --------------------------------------
        assert s.g.sav() == sav0, "the career in work RAM changed"
        assert s.battery_bytes() == bat0, "cartridge RAM changed"
        assert sram_writes(s) == w0, "the battery was written"
        # ---- the restarted race, to the flag: paid once, saved once -----------
        place, _f, _l = s.g.drive()
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == MP_RESULTS
        assert s.g.credits() == 1000 + prizes[place - 1], "the prize was not paid exactly once"
        w1 = sram_writes(s)
        slot = s.u8("US_SLOT")
        for a in range(slot * 72, slot * 72 + 72):
            assert w1[a] == w0[a] + 1, f"battery byte {a} written {w1[a] - w0[a]} times"
        assert s.battery_bytes()[slot * 72:slot * 72 + 72] == s.g.sav()
        assert s.u8("US_LAPN") == laps


def test_a_restarted_race_runs_exactly_as_a_fresh_one_on_hard():
    """Every race variable is armed by the scene's enter: abandoned well into
    the race and restarted, the race plays out frame for frame as it did
    fresh from the menu under the same pad (HARD: its own field and rules)."""
    def script(s):
        rec = []
        for f in range(600):
            pad = {"b": True}
            if (f // 40) % 3 == 1:
                pad["left"] = True
            elif (f // 40) % 3 == 2:
                pad["right"] = True
            s.m.advance(1, pad1=pad)
            rec.append((s.g.race("US_PHASE"), s.g.race("US_TIMER"), s.g.race("US_PLACE"),
                        s.m.read_bytes(W, s.at("US_CLOCK", "race"), 6),
                        tuple((c["X"], c["Y"], c["H"], c["SPD"], c["LAP"], c["WP"]) for c in s.g.cars())))
        return rec
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=50000, model=0, prog=11)
        s.g.set_options(hard=True)
        s.g.enter_event(1)
        at_timer(s, 150)
        nocatch = s.g.race("US_NOCATCH")
        fresh = script(s)
        s.m.advance(300, pad1={"b": True, "right": True})
        open_menu(s)
        choose(s, 1)
        wait_grid(s)
        at_timer(s, 150)
        assert s.g.race("US_NOCATCH") == nocatch and nocatch & play.OPT_HARD, "not HARD's rules"
        again = script(s)
    first = next((i for i in range(len(fresh)) if fresh[i] != again[i]), None)
    assert first is None, f"frame {first}: fresh {fresh[first]} / restarted {again[first]}"


def test_exit_to_menu_keeps_the_career_and_the_next_race_runs():
    event = 1
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=1000, model=0, prog=1)
        s.g.set_options(hard=True)
        sav0, bat0, w0 = s.g.sav(), s.battery_bytes(), sram_writes(s)
        s.g.enter_event(event)
        D.to_green(s)
        s.m.advance(400, pad1={"b": True})
        open_menu(s)
        choose(s, 2)                             # EXIT TO MENU
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == MP_EVENTS, f"landed on page {s.u8('US_PAGE')}"
        assert "EVENTS" in s.text_rows()[2] and "RESULTS" not in s.text()
        sav = s.g.sav()
        assert sav == sav0, "the career in work RAM changed"
        assert s.g.credits() == 1000 and sav[play.SV_PROG] == 1 and career_pb(sav) == career_pb(sav0)
        assert s.battery_bytes() == bat0 and sram_writes(s) == w0, "the battery was written"
        assert s.u8("US_LAPN") == 0
        # the menu's song sounding, and nothing of the race on an effect channel
        s.m.advance(60)
        assert D.music_voices(s) >= 1, "no music in the menu after the exit"
        assert not any(i in ENGINE_IDS or i in RIVAL_IDS for i in drv_sfx(s)), drv_sfx(s)
        # ---- the next race starts and finishes normally -------------------------
        tap(s, "a", settle=0)                    # EVENTS' cursor is on its first event
        s.g.wait_scene(D.SCENE_RACE)
        assert s.g.race("US_PHASE") == 0 and s.g.race("US_PAUSE") == 0
        place, _f, _l = s.g.drive()
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == MP_RESULTS
        assert s.g.credits() == 1000 + CAT.EVENTS[0][4][place - 1]


def test_a_debug_session_exits_and_restarts_without_touching_the_battery():
    code = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(90)
        for b in code:
            s.g.tap(b, settle=3)
        s.m.advance(20)
        assert s.u8("US_CODE") == 1
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        assert s.u8("US_PAGE") == play.MP_HOME
        s.g.buy_car(0)
        bat0, w0 = s.battery_bytes(), sram_writes(s)
        sav0 = s.g.sav()
        assert bytes(sav0[48:51]) == b"DBG"
        s.g.enter_event(5)
        D.to_green(s)
        s.m.advance(120, pad1={"b": True})
        open_menu(s)
        choose(s, 1)                             # restart: the DBG career's race again
        wait_grid(s)
        assert s.g.sav() == sav0
        s.m.advance(60)
        open_menu(s)                             # paused on the grid, then out
        choose(s, 2)
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == MP_EVENTS, "not EVENTS (HOME would begin a new DBG career)"
        assert s.g.sav() == sav0, "the DBG career changed"
        assert s.battery_bytes() == bat0 and sram_writes(s) == w0, "a DEBUG session wrote the battery"


def test_ten_restarts_in_a_row_leave_no_drift():
    def state(s):
        out = {}
        for p in s.g.map["scenes"]["race"]["placements"]:
            if p["class"] in ("wram", "dp") and p["sym"] not in SCRATCH:
                out[p["sym"]] = s.m.read_bytes(W, p["start"], p["size"])
        for name in AUDIO_GLOBALS:
            p = s.sym(name)
            out[name] = s.m.read_bytes(W, p["start"], p["size"])
        return out
    with Session() as s:
        D.on_grid(s, event=2)
        seen = []
        for k in range(11):
            at_timer(s, 120)
            sps = set()
            for _ in range(6):
                s.m.advance(1)
                sps.add(stack_pointer(s))
            seen.append((sps, state(s)))
            if k < 10:
                open_menu(s)                     # paused on the grid
                choose(s, 1)
                wait_grid(s)
    sp0, st0 = seen[0]
    assert len(sp0) == 1, f"the stack moved within a frame's park: {sp0}"
    for k, (sp, st) in enumerate(seen[1:], 1):
        assert sp == sp0, f"restart {k}: S at the lights {sorted(sp)} (fresh {sorted(sp0)})"
        diff = [n for n in st0 if st[n] != st0[n]]
        assert not diff, f"restart {k}: {diff}"


# the race's declared scratch: written before it is read on every call, so its
# bytes at any instant are the last call's leftovers (state.toml / feature.toml)
SCRATCH = {"ES_FGT_RC", "US_LS", "ES_FGT_ST_COLS", "ES_FGT_ST_ROWS", "ES_FGT_ST_META", "ES_FGT_HD"}
AUDIO_GLOBALS = ["US_ENG_MODE", "US_ENG_SFX", "US_ENG_KICK", "US_ENG_CAR", "US_ENG_PAT",
                 "US_RIV_MODE", "US_RIV_ON", "US_RIV_KICK", "US_SONG_NEXT", "US_MLEV", "US_MVOL"]


def test_the_menu_sounds_and_nothing_is_left_playing():
    with Session() as s:
        D.on_grid(s, event=0)
        at_timer(s, 3 * 60 - 1)                  # the first beep
        open_menu(s)                             # ...cut by the pause
        s.m.advance(2, pad1={"down": True})
        heard, env = set(drv_sfx(s)), []
        for _ in range(12):
            s.m.advance(1)
            heard |= set(drv_sfx(s))
            r = s.m.read_bytes(DSP, 0, 128)
            env.append(max(r[v * 16 + 8] for v in (6, 7)))
        assert MENU_MOVE in heard, f"the menu's move sound was not played ({heard})"
        assert max(env) > 0, f"no effect voice sounded for it (envelopes {env})"
        for _ in range(60):
            s.m.advance(1)
            assert not any(i in ENGINE_IDS or i in RIVAL_IDS for i in drv_sfx(s)), \
                f"the race's voice under the menu: {drv_sfx(s)}"
        tap(s, "a", settle=2)                    # RESTART RACE
        wait_grid(s)
        s.m.advance(40)
        ids = drv_sfx(s)
        assert all(i == 255 or i in ENGINE_IDS for i in ids), f"after the restart: {ids}"
        D.to_green(s)
        s.m.advance(200, pad1={"b": True})
        open_menu(s)
        choose(s, 2)                             # EXIT TO MENU
        s.g.wait_scene(D.SCENE_MENU, settle=90)
        for _ in range(60):
            s.m.advance(1)
            assert not any(i in ENGINE_IDS or i in RIVAL_IDS for i in drv_sfx(s)), drv_sfx(s)


def test_paused_on_the_finishing_tick_the_flag_falls_once_after_resume():
    """Found by a first run under the scripted driver: the frame whose race
    tick takes the player over the line. A second, identical run presses
    START on that frame instead: the race pauses before any car moves, and
    nothing finishes while it is paused; resumed, the line is crossed, the
    flag falls once, and the results pay once and save once."""
    event = 0
    prizes = CAT.EVENTS[event][4]
    flag = []
    with Session() as s:
        D.on_grid(s, event=event, credits=1000, prog=0)
        s.g.drive(on_frame=lambda f, g: flag.append(f) if g.race("US_EV") & EV_FINISH else None)
    assert len(flag) == 1, flag
    finishes, later = [], []
    with Session() as s:
        D.on_grid(s, event=event, credits=1000, prog=0)
        w0 = sram_writes(s)

        def hook(f, g):
            if g.race("US_EV") & EV_FINISH:
                later.append(f)
            if f != flag[0] - 1:
                return
            s.m.advance(1, pad1={"start": True})     # the crossing tick's frame
            assert s.g.race("US_PAUSE") == 1 and s.g.race("US_PHASE") == 1, "the flag fell"
            for _ in range(60):
                s.m.advance(1)
                assert s.g.race("US_PHASE") == 1 and not s.g.race("US_EV") & EV_FINISH
            s.m.advance(1, pad1={"start": True})     # resumed
            for _ in range(240):
                if s.g.race("US_EV") & EV_FINISH:
                    finishes.append(s.g.race("US_TICKS"))
                if s.g.race("US_PHASE") >= 2:
                    break
                s.m.advance(1)
        place, _f, _l = s.g.drive(on_frame=hook)
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == MP_RESULTS
        assert s.g.credits() == 1000 + prizes[place - 1]
        w1 = sram_writes(s)
        slot = s.u8("US_SLOT")
        assert all(w1[a] == w0[a] + 1 for a in range(slot * 72, slot * 72 + 72)), "not saved exactly once"
    assert len(finishes) == 1 and not later, f"the flag fell {len(finishes)} + {len(later)} times"
