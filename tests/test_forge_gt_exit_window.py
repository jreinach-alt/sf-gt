"""forge_gt (SUPERFORGE GT) — (nt6u) DRIVERS' exit window: B on the first page
after the title asks "ARE YOU SURE YOU WANT TO EXIT?" (scenes/menu.asm mx_*).

runtime: ~1 min.

The owner: "After you press start and get into the game, there's no way to
back out to the start so you can enter our cheat code ... add the option to
go back, then pop up a confirm window here? 'Are you sure you want to exit?',
with pressing B again returning you to the menu." Driven through the pad on
the lockstep Machine and read from the output regions:

  window   B on DRIVERS: the glass panel in the panel map in VRAM (BG2, the
           nine glass tiles in the front end's panel palette, 22 x 8 cells at
           the centre), the question and the keys on the text layer in VRAM
           at their cells (the keys in gold), the page's text under the
           panel gone; on the picture, the panel's box exactly centred on the
           256 x 224 picture (its margins measured from the screenshot's
           pixels against the page's)
  back     B again: the panel map's cells byte-identical to before the
           window, the whole text layer as it was, DRIVERS with the cursor on
           the slot it was on
  title    B, then A: the title scene, settled (no intro: its frame is the
           intro's last), the title's song playing in its bank as at power-on,
           nothing of the window left; the code entered there opens the
           DEBUG session (US_CODE, its gold line on the text layer), and
           START goes to HOME on the DBG career
"""
import os
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
sys.path.insert(0, str(SUPERFORGE / "vendor"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session  # noqa: E402
import play  # noqa: E402
import test_forge_gt_frontend as F  # noqa: E402
import test_forge_gt_musictest as MT  # noqa: E402

SHOTS = Path(os.environ.get("FGT_SHOTS", SUPERFORGE / "build" / "fgt" / "shots" / "exit_window"))
_MENU_ASM = SUPERFORGE / "game" / "forge_gt" / "scenes" / "menu.asm"
MX_UP = 3


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()
    SHOTS.mkdir(parents=True, exist_ok=True)


def geo() -> dict:
    g = D.equates(_MENU_ASM)
    g.update(D.equates(D.ASSETS / "fgt_ui_panels.inc"))
    return g


def panel_cells(s: Session, g: dict) -> tuple:
    base = s.at("ES_V_FGT_PAN_MAP", "menu")
    out = []
    for r in range(g["MX_H"]):
        out += s.vram_words(base + (g["MX_ROW"] + r) * 32 + g["MX_COL"], g["MX_W"])
    return tuple(out)


def want_panel(g: dict) -> tuple:
    tl = g["FGT_PANEL_GLASS_TL"]
    attr = (1 << 10) | (1 << 13)                     # fgt_screen FGSC_PANEL_ATTR
    out = []
    for r in range(g["MX_H"]):
        k = 0 if r == 0 else 6 if r == g["MX_H"] - 1 else 3
        for c in range(g["MX_W"]):
            j = k if c == 0 else k + 2 if c == g["MX_W"] - 1 else k + 1
            out.append((tl + j) | attr)
    return tuple(out)


def settle_window(s: Session, want: int, frames=20):
    for _ in range(frames):
        s.m.advance(1)
        if s.u16("US_MXST", "menu") == want:
            s.m.advance(6)                           # the text layer's slices
            return
    raise AssertionError(f"the window never reached state {want} (at {s.u16('US_MXST', 'menu')})")


def box_margins(before, after) -> tuple:
    """The box the window changed on the 256 x 224 picture: (left, right,
    top, bottom) margins in pixels."""
    import numpy as np
    a = np.asarray(before).astype(int)
    b = np.asarray(after).astype(int)
    ys, xs = np.nonzero(np.abs(a - b).sum(2))
    return xs.min(), 255 - xs.max(), ys.min(), 223 - ys.max()


def test_b_on_drivers_asks_then_b_again_goes_back_as_it_was():
    g = geo()
    with Session() as s:
        F.to_drivers(s)
        s.g.tap("down")                              # the cursor on slot 2
        assert s.u16("US_MCUR", "menu") == 1
        cells0 = panel_cells(s, g)
        text0 = s.text_rows()
        pic0 = s.screenshot(SHOTS / "drivers.png")
        pic0.save(SHOTS / "drivers_224.png")
        # ---- B: the window -------------------------------------------------
        s.m.advance(2, pad1={"b": True})
        settle_window(s, MX_UP)
        assert s.u8("US_PAGE") == play.MP_FILE
        assert panel_cells(s, g) == want_panel(g), "the glass panel is not in the panel map"
        rows = s.text_rows()
        r0, c0 = g["MX_ROW"], g["MX_COL"]
        assert rows[r0 + 2][c0 + 3:c0 + 19] == "ARE YOU SURE YOU"
        assert rows[r0 + 3][c0 + 4:c0 + 17] == "WANT TO EXIT?"
        assert rows[r0 + 5][c0 + 4:c0 + 18] == "A:EXIT  B:BACK"
        assert s.text_attr(r0 + 5, c0 + 4) == 1 and s.text_attr(r0 + 2, c0 + 3) == 0
        inside = [rows[r][c0:c0 + g["MX_W"]] for r in range(r0, r0 + g["MX_H"])]
        assert "NEW GAME" not in "".join(inside), "the page's text shows through the window"
        assert "DRIVERS" in rows[2], "the page around the window went"
        pic1 = s.screenshot(SHOTS / "window.png")
        pic1.save(SHOTS / "window_224.png")
        left, right, top, bottom = box_margins(pic0, pic1)
        print(f"exit window box margins: left {left} right {right} top {top} bottom {bottom}")
        assert (left, right, top, bottom) == (40, 40, 80, 80), (left, right, top, bottom)
        # ---- B again: back as it was --------------------------------------
        s.m.advance(2, pad1={"b": True})
        settle_window(s, 0)
        s.m.advance(10)
        got = panel_cells(s, g)
        assert got == cells0, "the panel map under the window is not as it was"
        assert s.text_rows() == text0, "the page's text is not as it was"
        assert s.u8("US_PAGE") == play.MP_FILE and s.u16("US_MCUR", "menu") == 1
        pic2 = s.screenshot(SHOTS / "back.png")
        assert pic2.tobytes() == pic0.tobytes(), "the picture is not the page as it was"


def test_b_then_a_goes_to_the_title_where_the_code_works():
    with Session() as s:                             # the title at power-on, for reference
        s.g.pass_intro()
        s.m.advance(240)
        boot_tad = MT.tad(s)
    with Session() as s:
        F.to_drivers(s)
        s.m.advance(2, pad1={"b": True})
        settle_window(s, MX_UP)
        s.m.advance(2, pad1={"a": True})
        s.g.wait_scene(D.SCENE_TITLE, max_frames=900, settle=2)
        assert s.u8("US_TBACK") == 0
        assert s.g.intro_frame() == s.g.intro_frames(), "the intro played again"
        s.m.advance(240)
        assert MT.tad(s) == boot_tad, f"the title's song: {MT.tad(s)}, at power-on {boot_tad}"
        assert D.music_voices(s) >= 1, "no music on the title"
        rows = s.text_rows()
        assert "ARE YOU" not in s.text() and "NEW GAME" not in s.text()
        assert "PRESS START" in rows[21] or "PRESS START" in s.text() or rows[21].strip() == ""
        s.screenshot(SHOTS / "title_after_exit.png").save(SHOTS / "title_after_exit_224.png")
        assert s.u8("US_CODE") == 0
        F.enter(s, F.CODE)
        s.m.advance(10)
        assert s.u8("US_CODE") == 1 and "ALL CARS AND CIRCUITS OPEN" in s.text_rows()[24]
        assert s.text_attr(24, 3) == 1
        s.screenshot(SHOTS / "title_code.png").save(SHOTS / "title_code_224.png")
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        assert s.u8("US_PAGE") == play.MP_HOME, "START after the code did not open HOME"
        assert "DEBUG MODE" in s.text_rows()[16]
