"""forge_gt (SUPERFORGE GT) — the race's pause menu: RESUME, RESTART RACE,
EXIT TO MENU (engine/features/fgt_hud/fgt_pause.asm).

runtime: ~12 min (three whole races, a dozen part-races).

The owner: "The pause menu should have a 'restart race' and 'exit to menu'
option if you want to quit without saving progress." Driven through the pad
on the lockstep Machine, read from the output regions:

  panel     the menu as the PPU draws it, in the front end's glass panel
            (the owner: "identical to the main race/garage/dealer/etc.
            menu"): HOME's list panel read as the front end drew it (its
            BG2 map, panel CHR and CGRAM in VRAM, its picture) against the
            pause panel as the race draws it — every cell's OBJ tile in
            VRAM under the sprite OAM puts there, the OBJ palette's
            colours, and the corners' and edges' screenshot pixels; the
            panel where the start lights hang; its three labels and the
            cursor read from its OBJ tiles in VRAM and OBJ palette 7 against
            the font in the race's text colours, the cursor's row gold, one
            screenshot per highlighted option; (nt6v) the words centred in
            the panel's interior, measured on the screenshot; no sprite
            pixel dropped under it
  restored  after RESUME what the panel touched is as it was: the lights'
            cell it borrows, the HUD's tiles, the text CHR and surface,
            CGRAM; on the grid ALL of the OBJ tiles, CGRAM and the text
            surface byte-identical, the red lights' cell too (the PAUSE
            banner used to leave its letters on them), the countdown's
            fetched green fetched again; racing in the lights' first
            second, the green back in the very VBlank the gantries are
  restart   from the final lap: the grid again — the countdown's first
            frames, the clock at nought, LAP 1/n on the surface, the lights
            on OAM, no laps kept, the OBJ tiles, CGRAM, text CHR and
            surface as the first grid had them — with ALL of cartridge RAM
            byte-identical
            and not one battery write since the race began, the career in
            work RAM as it was; then the restarted race run to the flag
            pays its prize once and writes the battery slot once
  reset     a restarted race (HARD) runs EXACTLY as a fresh one: from the
            same countdown frame under the same pad, every car's position,
            heading, speed and lap and the badge agree on every frame
  exit      from a race: EVENTS (not HOME, not RESULTS), cartridge RAM
            byte-identical and unwritten, the career as it was before the
            race (credits, progress, garage, best laps), the menu's song,
            the CGRAM the panel's colours took as the front end left it;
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
import geometry as G  # noqa: E402
import mesen_runner as MR  # noqa: E402
import play  # noqa: E402
from fgt_drive import SR, Session, W  # noqa: E402
from machine import MemoryType  # noqa: E402

SHOTS = Path(os.environ.get("FGT_SHOTS", SUPERFORGE / "build" / "fgt" / "shots" / "pause_menu"))
DSP, ARAM = MemoryType.SpcDspRegisters, MemoryType.SpcRam
LABELS = ["RESUME", "RESTART RACE", "EXIT TO MENU"]
TEXT_WHITE, TEXT_GOLD = 0, 1                         # ui_convert.py's colour sets
TEXT_PRIO = 1 << 13                                  # a text cell's priority bit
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
assert (ENGINE_IDS, MENU_MOVE, MENU_SELECT) == (range(16, 36), 14, 11)   # (the music fold moved them)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()
    SHOTS.mkdir(parents=True, exist_ok=True)


# --- the panel's geometry, from the sources that place it ----------------------
_PAUSE_ASM = SUPERFORGE / "engine" / "features" / "fgt_hud" / "fgt_pause.asm"
_HUD_ASM = SUPERFORGE / "engine" / "features" / "fgt_hud" / "fgt_hud.asm"


def geo() -> dict:
    """fgt_pause.asm's FGPM_* and fgt_hud.asm's HD_* layout numbers, the
    generated OBJ layout (pack.py) and panel tile names (ui_convert.py) —
    read after the build, never retyped."""
    g = {}
    for path in (_PAUSE_ASM, _HUD_ASM, D.GEN / "fgt_tracks.inc",
                 D.ASSETS / "fgt_ui_panels.inc", D.ASSETS / "fgt_hud_obj.inc"):
        g.update(D.equates(path))
    # (nt6v: the worded rows' grid is left of the panel's — a negative number)
    for m in re.finditer(r"^(\w+)\s*=\s*-(\d+)\b", _PAUSE_ASM.read_text(), re.M):
        g[m.group(1)] = -int(m.group(2))
    return g


# --- reading the menu off the PPU ---------------------------------------------------
def text_sets(s: Session) -> dict:
    """The font's colours of each text set, from a source that is not the
    pause code's: the race's text palette in CGRAM (set k's colours 1..3 at
    4 k + 1..3)."""
    txt = s.cgram(0, 16)
    return {k: (None, txt[4 * k + 1], txt[4 * k + 2], txt[4 * k + 3]) for k in (TEXT_WHITE, TEXT_GOLD)}


def read_cell(s: Session, cell, glass, sets, font: bytes):
    """One text cell of the panel AS THE PPU WILL DRAW IT (its 8 x 8 colour
    indices off the panel's sprites, panel_pixels(); its colours from OBJ
    palette 7 in CGRAM) read back as (glyph, text set): the font glyph and
    set whose ink — the set's colour for each pixel the glyph sets, the
    glass's elsewhere (`glass`: the front end's panel under that cell, its
    indices) — is exactly those colours. (" ", None) for the bare glass;
    None if no glyph matches."""
    obj7 = s.cgram(s.sym("ES_C_FGT_PM_PAL", "race")["start"], 16)
    got = [[obj7[i] for i in row] for row in cell]
    glass = [[obj7[i] for i in row] for row in glass]
    if got == glass:
        return " ", None
    for gl in range(1, 96):
        f = font[gl * 16:gl * 16 + 16]
        v = [[((f[2 * r] >> (7 - x)) & 1) | (((f[2 * r + 1] >> (7 - x)) & 1) << 1) for x in range(8)]
             for r in range(8)]
        for k, cols in sets.items():
            if all(got[y][x] == (cols[v[y][x]] if v[y][x] else glass[y][x]) for y in range(8) for x in range(8)):
                return chr(gl + 32), k
    return None


def text_cells(g: dict) -> dict:
    """Where the words are, panel-relative: (item, k) -> the top-left pixel
    of its cell (k 0: the cursor's, 1..12 the label's). (nt6v) They are on
    the worded rows' grid (fgt_pause.asm FGPM_TXT_X, FGPM_TXT_Y), half a
    cell left of the panel's."""
    return {(i, k): (g["FGPM_TXT_X"] + 8 * (1 + k), g["FGPM_TXT_Y"] + 8 * i)
            for i in range(3) for k in range(g["FGPM_LEN"] + 1)}


def cut(img: list, x: int, y: int) -> list:
    """The 8 x 8 cell at (x, y) of a panel-relative grid of indices."""
    return [row[x:x + 8] for row in img[y:y + 8]]


def panel(s: Session):
    """(labels, cursor row, gold rows) as the panel shows them: the panel
    crosses the sky band's seam, under which BG3 is not drawn, so its words
    are in its sprites' tiles — each text cell (the cursor's, then the
    label's twelve) read off the panel's sprites as the PPU draws them
    (OAM, the OBJ tiles in VRAM, OBJ palette 7), and matched against the
    font's glyphs in the race's own text colours over the front end's glass
    there. None when the panel is not up."""
    g = geo()
    if not any(o["y"] < 224 for o in panel_sprites(s)):
        return None
    got = panel_pixels(s, g)
    want = ideal_panel(s, g)
    sets = text_sets(s)
    font = s.rom_blob("ES_R_FGT_FONT")
    at = text_cells(g)
    labels, cursor, gold = [], None, []
    for i in range(3):
        row = [read_cell(s, cut(got, *at[(i, k)]), cut(want, *at[(i, k)]), sets, font)
               for k in range(g["FGPM_LEN"] + 1)]
        assert all(row), f"row {i}: a cell that is not a glyph of the font: {row}"
        ch, k0 = row[0]
        if ch == ">":
            cursor = i
            assert k0 == TEXT_GOLD, "the cursor is not gold"
        else:
            assert ch == " ", f"row {i}: cursor cell {ch!r}"
        text = "".join(c for c, _k in row[1:])
        assert all(c == " " or "A" <= c <= "Z" for c in text), text
        labels.append(text.rstrip())
        kinds = {k for c, k in row[1:] if c != " "}
        assert len(kinds) == 1, f"row {i} mixes colour sets {kinds}"
        if kinds == {TEXT_GOLD}:
            gold.append(i)
        else:
            assert kinds == {TEXT_WHITE}, kinds
    return labels, cursor, gold


def interior_gaps(img, g: dict, cg: list) -> dict:
    """The words' place in the pause panel's frame, ON THE PICTURE: the
    interior is the run of the glass's interior colour (the commonest colour
    of a line just under the top edge) along that line, and down a column
    just inside the right edge — neither crosses a word; the ink is
    every pixel in the font's fill or highlight colour of either set (the
    race's text palette, cg). Gaps in pixels between them; the labels'
    alone (the ink right of the cursor's cell)."""
    from collections import Counter
    x0, y0 = g["FGPM_X"], g["FGPM_Y"]
    w, h = g["FGPM_W"] * 8, g["FGPM_H"] * 8
    px = [[img.getpixel((x0 + x, y0 + y)) for x in range(w)] for y in range(h)]
    inner = Counter(px[10][x] for x in range(w)).most_common(1)[0][0]
    xs = [x for x in range(w) if px[10][x] == inner]
    ys = [y for y in range(h) if px[y][w - 6] == inner]
    ix0, ix1, iy0, iy1 = min(xs), max(xs), min(ys), max(ys)
    assert xs == list(range(ix0, ix1 + 1)) and ys == list(range(iy0, iy1 + 1)), "the interior is not one run"
    inks = {D.rgb555(cg[4 * k + c]) for k in (TEXT_WHITE, TEXT_GOLD) for c in (1, 3)}
    ink = [(x, y) for y in range(iy0, iy1 + 1) for x in range(ix0, ix1 + 1) if px[y][x] in inks]
    assert ink, "no words in the frame"
    lab = g["FGPM_TXT_X"] + 16
    lx = [x for x, _y in ink if x >= lab]
    return dict(interior=(x0 + ix0, x0 + ix1, y0 + iy0, y0 + iy1),
                left=min(x for x, _y in ink) - ix0, right=ix1 - max(x for x, _y in ink),
                top=min(y for _x, y in ink) - iy0, bottom=iy1 - max(y for _x, y in ink),
                labels_left=min(lx) - ix0, labels_right=ix1 - max(lx),
                first_line=y0 + min(y for _x, y in ink))


def panel_sprites(s: Session) -> list:
    """The panel's OAM block (feature.toml fgt_pm_oam) as the PPU holds it."""
    p = s.sym("ES_O_FGT_PM_OAM", "race")
    return s.oam()[p["start"]:p["start"] + p["size"]]


def panel_cleared(s: Session) -> bool:
    return not any(o["y"] < 224 for o in panel_sprites(s))


def resume(s: Session, button="start", most=4):
    """START (or A on RESUME) and the frames the close takes: its uploads,
    one a VBlank (the FX sheet's rows back, then the lights' cell), then the
    race goes on — within `most` frames of the press."""
    s.m.advance(1, pad1={button: True})
    for k in range(most + 1):
        if s.g.race("US_PAUSE") == 0:
            return k
        s.m.advance(1, pad1={button: True} if k == 0 else None)
    raise AssertionError(f"the race did not go on within {most} frames of {button.upper()}")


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
HOME_BOX = (14, 5, 17, 16)                           # scenes/menu.asm: MENU_BOX 14, 5, 17, 16 (HOME's list)
PIECES = ("TL", "T", "TR", "L", "C", "R", "BL", "B", "BR")


def piece_at(cx: int, cy: int, w: int, h: int) -> str:
    """The 9-slice piece (fgt_screen fgsc_box) at cell (cx, cy) of a w x h box."""
    row = "T" if cy == 0 else ("B" if cy == h - 1 else "")
    col = "L" if cx == 0 else ("R" if cx == w - 1 else "")
    return (row + col) or "C"


def opaque(tile: bytes) -> list:
    """A 4bpp tile's 8 x 8 colour indices."""
    out = []
    for r in range(8):
        p = [tile[r * 2], tile[r * 2 + 1], tile[16 + r * 2], tile[17 + r * 2]]
        out.append([sum(((p[k] >> (7 - c)) & 1) << k for k in range(4)) for c in range(8)])
    return out


def home_panel(s: Session):
    """HOME's list panel AS THE FRONT END DREW IT: each piece's tile from the
    BG2 panel map in VRAM and its bytes from the panel CHR in VRAM, the BG
    palette the map names in CGRAM, and the picture."""
    bx, by, bw, bh = HOME_BOX
    mp, chr_ = s.at("ES_V_FGT_PAN_MAP", "menu"), s.at("ES_V_FGT_PAN_CHR", "menu")
    words = s.vram_words(mp, 32 * 32)
    tiles, pals = {}, set()
    for cy in range(bh):
        for cx in range(bw):
            w = words[(by + cy) * 32 + bx + cx]
            got = s.vram(chr_ + (w & 0x3FF) * 16, 32)
            pc = piece_at(cx, cy, bw, bh)
            assert tiles.setdefault(pc, got) == got, f"HOME's {pc} cells hold different tiles"
            pals.add((w >> 10) & 7)
    assert len(pals) == 1, pals
    pal = pals.pop()
    return tiles, s.cgram(pal * 16, 16), s.screenshot(SHOTS / "pause_home_panel.png")


PAD = 8                                             # panel_pixels' margin round the panel


def panel_pixels(s: Session, g: dict) -> list:
    """The pause panel's sprites AS THE PPU DRAWS THEM: a grid of OBJ colour
    indices, panel-relative, PAD pixels past each side — at each pixel the
    first sprite in OAM order (index is priority) with an opaque pixel
    there, its index read from its tile in VRAM (0: none). Every panel
    sprite is 16 x 16, unflipped, priority 3, in one palette."""
    obj = s.at("ES_V_FGT_OBJ_CHR", "race")
    spr = sorted((o for o in panel_sprites(s) if o["y"] < 224), key=lambda o: o["i"])
    assert spr, "the panel is not up"
    pals = {o["pal"] for o in spr}
    assert len(pals) == 1, pals
    w, h = g["FGPM_W"] * 8 + 2 * PAD, g["FGPM_H"] * 8 + 2 * PAD
    img = [[0] * w for _ in range(h)]
    seen = [[False] * w for _ in range(h)]
    for o in spr:
        assert not o["large"] and not o["hflip"] and not o["vflip"] and o["prio"] == 3, o
        t = o["tile"]
        for ty in range(2):
            for tx in range(2):
                tile = (t & 0x100) | ((t + ty * 16) & 0xF0) | ((t + tx) & 0x0F)
                ix = opaque(s.vram(obj + tile * 16, 32))
                for y in range(8):
                    for x in range(8):
                        px = o["x"] + tx * 8 + x - g["FGPM_X"] + PAD
                        py = o["y"] + ty * 8 + y - g["FGPM_Y"] + PAD
                        assert 0 <= px < w and 0 <= py < h, f"a panel sprite reaches past the panel: {o}"
                        if ix[y][x] and not seen[py][px]:
                            img[py][px], seen[py][px] = ix[y][x], True
    for row in img[:PAD] + img[-PAD:]:
        assert not any(row), "a panel sprite draws over or under the panel"
    for row in img:
        assert not any(row[:PAD]) and not any(row[-PAD:]), "a panel sprite draws beside the panel"
    return [row[PAD:-PAD] for row in img[PAD:-PAD]]


def ideal_panel(s: Session, g: dict) -> list:
    """The front end's glass panel FGPM_W x FGPM_H cells, from a source that
    is not the pause code's: each cell the 9-slice piece fgsc_box puts there
    (piece_at), its tile from the panel tiles in the ROM image — panel-
    relative colour indices."""
    pan = s.rom_blob("ES_R_FGT_UI_PANELS")
    img = [[0] * (g["FGPM_W"] * 8) for _ in range(g["FGPM_H"] * 8)]
    for cy in range(g["FGPM_H"]):
        for cx in range(g["FGPM_W"]):
            n = g["FGT_PANEL_GLASS_" + piece_at(cx, cy, g["FGPM_W"], g["FGPM_H"])]
            for y, row in enumerate(opaque(pan[n * 32:n * 32 + 32])):
                img[cy * 8 + y][cx * 8:cx * 8 + 8] = row
    return img


def snapshot(s: Session) -> dict:
    """The output regions a pause may touch, as they are now."""
    obj = s.at("ES_V_FGT_OBJ_CHR", "race")
    hd = s.at("ES_FGT_HD", "race")
    return dict(obj=s.vram(obj, 512 * 32), cg=s.cgram(),
                map=s.vram(s.at("ES_V_FGT_TXT_MAP", "race"), 32 * 32 * 2),
                txt=s.vram(s.at("ES_V_FGT_TXT_CHR", "race"), 128 * 16),
                have=struct.unpack("<4H", s.m.read_bytes(W, hd + 8, 8)))


def obj_tiles(blob: bytes, first: int, w: int, h: int) -> bytes:
    """A w x h block of OBJ tiles (16-tile-wide name table) from a CHR dump."""
    return b"".join(blob[(first + r * 16) * 32:(first + r * 16 + w) * 32] for r in range(h))


def sheet_tiles(s: Session, claim: str, first: int, w: int, h: int) -> bytes:
    """The same block cut from a 16-tile-wide sheet in the ROM image."""
    return obj_tiles(s.rom_blob(claim), first, w, h)


def assert_restored(s: Session, g: dict, before: dict, after: dict, grid: bool):
    """What a pause touched, after it: the lights' cell A (the panel's tiles
    while paused) byte for byte as before; every other HUD tile too, but the
    cells the HUD itself patched since (its HAVE moved) — on the grid nothing
    moves, so ALL of the OBJ CHR; the text CHR and the text surface under the
    panel; CGRAM but the car palettes (wheels and lamps follow the cars)."""
    a, b = before["obj"], after["obj"]
    lights = g["FGT_ROBJ_LIGHTS_A"]
    assert obj_tiles(b, lights, 4, 4) == obj_tiles(a, lights, 4, 4), "the lights' cell A was not restored"
    if grid:
        assert b == a, "a pause on the grid changed the OBJ tiles"
    else:
        fixed = g["FGT_ROBJ_FIX_TILE"]
        assert b[fixed * 32:] == a[fixed * 32:], "the HUD's fixed tiles changed"
        for cell, first, w in ((1, g["FGT_ROBJ_BADGE"], 4), (3, g["FGT_ROBJ_ARROW"], 2)):
            if before["have"][cell] == after["have"][cell]:
                assert obj_tiles(b, first, w, 2) == obj_tiles(a, first, w, 2), f"HUD cell {cell} changed"
        # the banner cell holds the HUD's own PAUSE banner, as a race's
        # banners always leave it (the HUD re-uploads before showing another)
        assert obj_tiles(b, g["FGT_ROBJ_BANNER"], 8, 2) == \
            sheet_tiles(s, "ES_R_FGT_HUD_OBJ", g["FGT_HUD_BANNER_PAUSE"], 8, 2)
    assert after["txt"] == before["txt"], "the text CHR changed"
    # (nt6u) the panel writes nothing on the text surface now: on the grid
    # it is all as it was; racing, all but the HUD's rows over the minimap
    # (the race's clock runs again after the resume)
    rows = slice(g["HD_MAP_ROW"] * 64, None)
    assert after["map"][rows] == before["map"][rows], "a pause changed the text surface"
    if grid:
        assert after["map"] == before["map"], "a pause on the grid changed the text surface"
    cars = s.sym("ES_C_FGT_CAR_PALS", "race")
    keep = [i for i in range(256) if not cars["start"] <= i < cars["start"] + cars["size"]]
    assert [after["cg"][i] for i in keep] == [before["cg"][i] for i in keep], "CGRAM changed"
    if grid:
        assert after["cg"] == before["cg"]


def test_the_panel_is_the_front_ends_glass_and_each_option_highlighted():
    """The owner: "place that inside a blue/black panel that is identical to
    the main race/garage/dealer/etc. menu". HOME's list panel is read as the
    front end drew it (BG2 map, panel CHR and CGRAM in VRAM, its picture);
    the pause panel as the race draws it (OAM, the OBJ tiles in VRAM, its OBJ
    palette, its picture): every cell the same piece's tile, the same
    colours, the corners' and edges' pixels the same on the screen; and after
    START, what the panel touched as it was."""
    g = geo()
    with Session() as s:
        s.g.boot_to_home()
        home_tiles, home_pal, home_img = home_panel(s)
        s.g.poke_career(credits=50000, model=0, prog=11)
        s.g.enter_event(0)
        D.to_green(s)
        s.m.advance(240, pad1={"b": True})
        before = snapshot(s)
        open_menu(s)
        # ---- the text is the font's own glyphs: none borrowed or reworked --
        assert s.vram(s.at("ES_V_FGT_TXT_CHR", "race"), 96 * 16) == s.rom_blob("ES_R_FGT_FONT"), \
            "the race's text CHR is not the font"
        # ---- the pixels: the panel's sprites as the PPU draws them are the
        # front end's panel, piece for piece, but for the words' cells (read
        # by panel(): a glyph's ink over that same glass) — and nothing past
        # its sides (panel_pixels). The pieces in the ROM image are the ones
        # HOME's panel shows in VRAM.
        pan = s.rom_blob("ES_R_FGT_UI_PANELS")
        for pc in PIECES:
            n = g["FGT_PANEL_GLASS_" + pc]
            assert bytes(pan[n * 32:n * 32 + 32]) == home_tiles[pc], f"HOME's {pc} is not the ROM's"
        got, want = panel_pixels(s, g), ideal_panel(s, g)
        words = set()
        for (x0, y0) in text_cells(g).values():
            words |= {(x0 + x, y0 + y) for x in range(8) for y in range(8)}
        bad = [(x, y) for y, row in enumerate(want) for x, v in enumerate(row)
               if (x, y) not in words and got[y][x] != v]
        assert not bad, f"{len(bad)} panel pixels are not the front end's glass, first {bad[:6]}"
        # ---- where the start lights hang, as it always was (the owner: "The
        # window position at the top was fine"), crossing the sky band's
        # seam: its words are in its own tiles (BG3 is not drawn below it),
        # and no car may be drawn over it, so every panel sprite comes before
        # every car sprite in OAM (index is priority)
        assert (g["FGPM_X"], g["FGPM_Y"]) == (64, 40), "the panel moved"
        assert g["FGPM_Y"] < G.SEAM < g["FGPM_Y"] + g["FGPM_H"] * 8, "the panel does not cross the seam"
        pm, cars = s.sym("ES_O_FGT_PM_OAM", "race"), s.sym("ES_O_FGT_CAR_OAM", "race")
        assert pm["start"] + pm["size"] <= cars["start"], "the panel is behind the cars in OAM"
        # ---- the colours: its OBJ palette holds the front end's panel colours
        pals = {o["pal"] for o in panel_sprites(s) if o["y"] < 224}
        assert len(pals) == 1, pals
        pal = pals.pop()
        assert s.sym("ES_C_FGT_PM_PAL", "race")["start"] == 128 + 16 * pal
        # (nt6u: but the four slots the glass and the splash leave free, which
        # hold the words' inks — the race's own text colours, white and gold)
        obj7 = s.cgram(128 + pal * 16, 16)
        ink = {g["FGPM_INK_W1"]: (TEXT_WHITE, 1), g["FGPM_INK_W3"]: (TEXT_WHITE, 3),
               g["FGPM_INK_G1"]: (TEXT_GOLD, 1), g["FGPM_INK_G3"]: (TEXT_GOLD, 3)}
        assert [obj7[i] for i in range(1, 16) if i not in ink] == \
            [home_pal[i] for i in range(1, 16) if i not in ink], "the panel's colours are not the front end's"
        txt = s.cgram(0, 16)
        for i, (k, c) in ink.items():
            assert obj7[i] == txt[4 * k + c], f"ink slot {i} is not text set {k}'s colour {c}"
        assert obj7[g["FGPM_INK_SH"]] == txt[2] == txt[6], "the glass's 14 is not the font's shadow"
        # ---- one picture per highlighted option: the pieces' pixels against
        # HOME's, wherever the tile is not clear (its clear pixels show the sky
        # here and the backdrop there) ----------------------------------------
        bx, by, bw, bh = HOME_BOX
        w, h = g["FGPM_W"], g["FGPM_H"]

        def where(bw, bh):
            return {"TL": (0, 0), "T": (1, 0), "TR": (bw - 1, 0), "L": (0, bh - 2), "C": (bw // 2, bh - 2),
                    "R": (bw - 1, bh - 2), "BL": (0, bh - 1), "B": (1, bh - 1), "BR": (bw - 1, bh - 1)}
        home_at, race_at = where(bw, bh), where(w, h)
        # (the panel's L, C and R one row under its top edge: its rows under
        # that hold the words)
        race_at.update({"L": (0, 1), "C": (w // 2, 1), "R": (w - 1, 1)})
        cg = s.cgram(0, 16)
        gold_ink = {D.rgb555(cg[4 + 1]), D.rgb555(cg[4 + 3])}
        shots = []
        for item in range(3):
            if item:
                tap(s, "down")
            labels, cursor, gold = panel(s)
            assert labels == LABELS and cursor == item and gold == [item]
            img = s.screenshot(SHOTS / f"pause_menu_{item}_{LABELS[item].replace(' ', '_').lower()}.png")
            shots.append(img)
            for pc in PIECES:
                ix = opaque(home_tiles[pc])
                hx, hy = (bx + home_at[pc][0]) * 8, (by + home_at[pc][1]) * 8
                rx, ry = g["FGPM_X"] + race_at[pc][0] * 8, g["FGPM_Y"] + race_at[pc][1] * 8
                n = 0
                for y in range(8):
                    for x in range(8):
                        if ix[y][x]:
                            here, there = img.getpixel((rx + x, ry + y)), home_img.getpixel((hx + x, hy + y))
                            assert here == there, f"{pc} pixel ({x}, {y}): {here} here, {there} on HOME"
                            n += 1
                assert n >= 8, pc
            # the cursor's cell holds gold ink, the other rows' cursor cells none
            for i in range(3):
                x0, y0 = text_cells(g)[(i, 0)]
                x0, y0 = g["FGPM_X"] + x0, g["FGPM_Y"] + y0
                px = {img.getpixel((x0 + dx, y0 + dy)) for dx in range(8) for dy in range(8)}
                assert bool(px & gold_ink) == (i == item), f"row {i}: cursor ink {px}"
            # ---- (nt6v) the owner: "It's the text inside the frame that isn't
            # centered either horizontally or vertically." On the picture:
            # the frame's interior (the glass's interior colour, run along a
            # line under the top edge and down a column inside the right
            # edge, neither crossing a word) and the words' ink (the font's
            # fill and highlight of either set) inside it. The labels'
            # longest line is centred across it to the glyphs' own pixel (the
            # cursor a cell to its left); the block sits as near the middle
            # as the panel's 16-line sprite rows allow — its first line the
            # worded rows' first, so no more than 3 lines from the middle
            gaps = interior_gaps(img, g, cg)
            print(f"pause words in the frame ({LABELS[item]}): {gaps}")
            assert abs(gaps["labels_left"] - gaps["labels_right"]) <= 1, gaps
            assert abs(gaps["top"] - gaps["bottom"]) <= 3, gaps
            assert gaps["first_line"] == g["FGPM_Y"] + g["FGPM_TXT_Y"], gaps
        # ---- side by side for the owner: HOME's list panel and the pause's ----
        from PIL import Image
        side = Image.new("RGB", (2 * 152 + 8, 152), (0, 0, 0))
        side.paste(home_img.crop((bx * 8 - 8, by * 8 - 8, bx * 8 + 144, by * 8 + 144)), (0, 0))
        side.paste(shots[0].crop((g["FGPM_X"] - 8, g["FGPM_Y"] - 24,
                                  g["FGPM_X"] + 144, g["FGPM_Y"] + 128)), (160, 0))
        side.resize((side.width * 2, side.height * 2), Image.NEAREST).save(SHOTS / "pause_side_by_side.png")
        # ---- the sprite budget: the panel costs no other sprite a pixel ------
        _w, lost = D.dropped_sprite_pixels(s, s.at("ES_V_FGT_OBJ_CHR", "race"))
        assert lost == 0, f"{lost} opaque sprite pixels dropped under the panel"
        # ---- START leaves it: the panel gone, and what it touched as it was -
        resume(s)
        s.m.advance(2)
        assert panel_cleared(s), "the panel stayed on the screen after the pause"
        assert_restored(s, g, before, snapshot(s), grid=False)


def test_a_pause_on_the_grid_holds_the_countdown_and_leaves_every_tile_as_it_was():
    """The PAUSE banner on the panel's top edge (the lights hidden, the
    corner arrow down), the countdown frozen; resumed, the OBJ tiles, CGRAM
    and the text surface byte-identical to before it — the red lights too,
    whose cell the PAUSE banner's tiles share (they used to come back with
    the banner's letters on them) — and the green the countdown's last second
    fetches is fetched again."""
    g = geo()
    with Session() as s:
        D.on_grid(s, event=0)
        obj = s.at("ES_V_FGT_OBJ_CHR", "race")
        at_timer(s, 170)
        before = snapshot(s)
        open_menu(s)
        t = s.g.race("US_TIMER")
        s.m.advance(90)
        assert s.g.race("US_TIMER") == t, "the countdown ran while paused"
        oam = s.oam()
        assert not any(o["large"] and o["y"] < 224 for o in oam[0:3]), "the lights hid the banner"
        banner = [o for o in oam[0:6] if o["y"] < 224]
        assert len(banner) == 4 and {o["y"] for o in banner} == {g["HD_PAUSE_Y"]}, banner
        assert g["HD_PAUSE_Y"] + 16 == g["FGPM_Y"], "the banner is not on the panel's top edge"
        assert oam[17]["y"] >= 224, "the corner arrow is up under the banner"
        _w, lost = D.dropped_sprite_pixels(s, obj)
        assert lost == 0
        s.screenshot(SHOTS / "pause_menu_on_the_grid.png")
        resume(s)
        s.m.advance(4)
        assert s.g.race("US_TIMER") < t and s.g.race("US_PAUSE") == 0
        assert any(o["large"] and o["y"] < 224 for o in s.oam()[0:3]), "the lights did not come back"
        assert panel_cleared(s)
        assert_restored(s, g, before, snapshot(s), grid=True)
        # ---- the reds, when they light: the red image, not the banner's ----
        at_timer(s, 100)
        s.m.advance(1)
        red = [o for o in s.oam()[0:3] if o["tile"] == g["FGT_ROBJ_LIGHTS_B"]]
        assert red, "no gantry red at 1.6 s"
        assert obj_tiles(s.vram(obj, 512 * 32), g["FGT_ROBJ_LIGHTS_B"], 4, 4) == \
            sheet_tiles(s, "ES_R_FGT_RACE_OBJ", g["FGT_ROBJ_LIGHTS_B"] - g["FGT_ROBJ_DYN_TILE"], 4, 4), \
            "the red lights hold another image"
        s.screenshot(SHOTS / "pause_grid_reds_after.png")
        # ---- the countdown's last second: cell A holds the fetched green ----
        at_timer(s, 30)
        s.m.advance(2)
        before = snapshot(s)
        assert obj_tiles(before["obj"], g["FGT_ROBJ_LIGHTS_A"], 4, 4) == \
            sheet_tiles(s, "ES_R_FGT_HUD_OBJ", g["FGT_HUD_LIGHTS_GREEN"], 4, 4), "no green fetched"
        open_menu(s)
        s.m.advance(20)
        resume(s)
        s.m.advance(3)
        assert s.g.race("US_PHASE") == 0 and s.g.race("US_PAUSE") == 0
        assert_restored(s, g, before, snapshot(s), grid=True)


def test_paused_in_the_lights_first_second_the_green_is_back_with_the_race():
    """Racing, the lights hang green for a second: a pause there takes their
    cell for the panel, and the green is back in it in the very VBlank the
    gantries come back in."""
    g = geo()
    with Session() as s:
        D.on_grid(s, event=0)
        D.to_green(s)
        s.m.advance(10)
        green = sheet_tiles(s, "ES_R_FGT_HUD_OBJ", g["FGT_HUD_LIGHTS_GREEN"], 4, 4)
        obj = s.at("ES_V_FGT_OBJ_CHR", "race")
        assert obj_tiles(s.vram(obj, 512 * 32), g["FGT_ROBJ_LIGHTS_A"], 4, 4) == green
        open_menu(s)
        assert obj_tiles(s.vram(obj, 512 * 32), g["FGT_ROBJ_LIGHTS_A"], 4, 4) != green, \
            "the panel's tiles are not in the lights' cell"
        s.m.advance(10)
        s.m.advance(1, pad1={"start": True})
        lights = []
        for _ in range(4):
            lights = [o for o in s.oam()[0:3] if o["large"] and o["y"] < 224]
            if lights:
                break
            s.m.advance(1)
        assert len(lights) == 3 and {o["tile"] for o in lights} == {g["FGT_ROBJ_LIGHTS_A"]}, lights
        assert obj_tiles(s.vram(obj, 512 * 32), g["FGT_ROBJ_LIGHTS_A"], 4, 4) == green, \
            "the gantries came back before their green"
        s.screenshot(SHOTS / "pause_first_second_green_after.png")


def test_restart_on_the_final_lap_keeps_nothing_and_the_next_finish_pays_once():
    event = 0
    laps, prizes = CAT.EVENTS[event][2], CAT.EVENTS[event][4]
    with Session() as s:
        D.on_grid(s, event=event, credits=1000, prog=0)
        sav0, bat0, w0 = s.g.sav(), s.battery_bytes(), sram_writes(s)
        at_timer(s, 150)
        grid0, look0 = grid(s), snapshot(s)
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
        # the panel left nothing behind: the HUD's tiles (the dynamic strip and
        # the fixed ones: the car slots hold whatever frames the cars last
        # drew), CGRAM, the text CHR and surface as the race began with them
        look, g = snapshot(s), geo()
        for first, last in ((g["FGT_ROBJ_DYN_TILE"], 256), (g["FGT_ROBJ_FIX_TILE"], 512)):
            assert look["obj"][first * 32:last * 32] == look0["obj"][first * 32:last * 32], (first, last)
        for k in ("cg", "map", "txt"):
            assert look[k] == look0[k], k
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
        assert s.g.race("US_NOCATCH") == nocatch and s.g.race("US_RBTAB") == CAT.RB_N, "not HARD's rules"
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
        pm = s.sym("ES_C_FGT_PM_PAL", "race")
        cg0 = s.cgram(pm["start"], pm["size"])   # what the front end left there
        s.g.enter_event(event)
        assert s.cgram(pm["start"], pm["size"]) != cg0, "the race has not the panel's colours there"
        D.to_green(s)
        s.m.advance(400, pad1={"b": True})
        open_menu(s)
        choose(s, 2)                             # EXIT TO MENU
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == MP_EVENTS, f"landed on page {s.u8('US_PAGE')}"
        assert s.cgram(pm["start"], pm["size"]) == cg0, "the panel's colours outlived the race"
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
SCRATCH = {"ES_FGT_RC", "US_LS", "ES_FGT_ST_COLS", "ES_FGT_ST_ROWS", "ES_FGT_ST_META", "ES_FGT_HD",
           "ES_FGT_PM_BUF"}   # (nt6u: the pause panel's tiles, composed whole at each open)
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
