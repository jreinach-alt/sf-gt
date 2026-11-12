#!/usr/bin/env python3
"""mockups.py — SUPERFORGE GT interface: full 256x224 mock-ups composited from
the CONVERTED data (build/assets/fgt/*.bin + *.inc), not from the sources —
what is on these pictures is what the engine has to work with.

It is a tiny model of the menu PPU set-up: BG1 = a full-screen image, BG2 =
panel tiles (BG palette 1), BG3 = the 2bpp font (four 3-colour sets in BG
palette 0, plus the red set in the panel palette), OBJ = icons / HUD sprites
addressed on their 16-tile-wide sheets. Everything is tile-aligned the way the
hardware would have it; panels are drawn opaque (no colour maths assumed).

Writes art/fgt/ui/mockups/<name>.png (1x) and <name>_x3.png.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import ui_convert as UC   # noqa: E402

BUILD = ROOT / "build" / "assets" / "fgt"
OUT = HERE / "mockups"
INPUTS = HERE / "mock_inputs"
CR = "\x7f"               # the credits sign


def equates(*names):
    eq = {}
    for n in names:
        for line in (BUILD / n).read_text().splitlines():
            m = re.match(r"^(\w+)\s*=\s*(\d+)", line)
            if m:
                eq[m.group(1)] = int(m.group(2))
    return eq


def words(name):
    return np.frombuffer((BUILD / name).read_bytes(), dtype="<u2")


class Mock:
    def __init__(self, screen=None, rgb=None):
        self.eq = equates("fgt_ui_panels.inc", "fgt_icons.inc", "fgt_hud_obj.inc", "fgt_digits.inc",
                          "fgt_fx.inc", "fgt_ui_pal.inc")
        self.font = UC.decode_tiles((BUILD / "fgt_font.bin").read_bytes(), 2)
        self.panels = UC.decode_tiles((BUILD / "fgt_ui_panels.bin").read_bytes(), 4)
        self.sheets = {
            "ICON": (UC.decode_tiles((BUILD / "fgt_icons.bin").read_bytes(), 4),
                     UC.bgr555_to_rgb(words("fgt_icons_pal.bin"))),
            "HUD": (UC.decode_tiles((BUILD / "fgt_hud_obj.bin").read_bytes(), 4),
                    UC.bgr555_to_rgb(words("fgt_hud_obj_pal.bin"))),
            "DIGIT": (UC.decode_tiles((BUILD / "fgt_digits.bin").read_bytes(), 4),
                      UC.bgr555_to_rgb(words("fgt_hud_obj_pal.bin"))),
            "FX": (UC.decode_tiles((BUILD / "fgt_fx.bin").read_bytes(), 4),
                   UC.bgr555_to_rgb(words("fgt_hud_obj_pal.bin"))),
        }
        self.cg = np.zeros((256, 3), dtype=np.uint8)
        if screen:
            pal = (BUILD / f"fgt_ui_{screen}_pal.bin").read_bytes()
            self.cg[:128] = UC.bgr555_to_rgb(np.frombuffer(pal, dtype="<u2"))
            self.img = UC.decode_screen((BUILD / f"fgt_ui_{screen}_chr.bin").read_bytes(),
                                        (BUILD / f"fgt_ui_{screen}_map.bin").read_bytes(), pal)
        else:
            self.img = np.array(rgb, dtype=np.uint8)
            self.cg[0:16] = UC.bgr555_to_rgb(words("fgt_font_pal.bin"))
            self.cg[16:32] = UC.bgr555_to_rgb(words("fgt_ui_panels_pal.bin"))

    # ---- BG2
    def ptile(self, name, tx, ty):
        t = self.panels[self.eq["FGT_PANEL_" + name]]
        reg = self.img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
        reg[t != 0] = self.cg[16 + t][t != 0]

    def frame(self, style, tx, ty, w, h):
        for j in range(h):
            for i in range(w):
                v = "T" if j == 0 else ("B" if j == h - 1 else "")
                hz = "L" if i == 0 else ("R" if i == w - 1 else "")
                self.ptile(f"{style}_{(v + hz) or 'C'}", tx + i, ty + j)

    def row(self, prefix, tx, ty, w):
        for i in range(w):
            self.ptile(prefix + ("_L" if i == 0 else ("_R" if i == w - 1 else "_M")), tx + i, ty)

    def stat(self, tx, ty, cells, filled, change=0):
        """a stat bar: `filled` half-steps lit, then `change` half-steps of
        gain (>0) or, eating into the lit part, loss (<0)."""
        halves = []
        lit = filled + min(change, 0)
        for i in range(cells * 2):
            if i < lit:
                halves.append("F")
            elif change > 0 and i < filled + change:
                halves.append("G")
            elif change < 0 and i < filled:
                halves.append("L")
            else:
                halves.append("E")
        for c in range(cells):
            self.ptile("STAT_" + halves[c * 2] + halves[c * 2 + 1], tx + c, ty)

    # ---- BG3
    def text(self, tx, ty, s, pset="WHITE"):
        base = self.eq["FGT_TEXT_" + pset] * 4
        for i, ch in enumerate(s):
            g = self.font[ord(ch) - 32]
            reg = self.img[ty * 8:ty * 8 + 8, (tx + i) * 8:(tx + i) * 8 + 8]
            if reg.shape[:2] != (8, 8):
                continue
            reg[g != 0] = self.cg[base + g][g != 0]

    def rtext(self, tx_right, ty, s, pset="WHITE"):
        self.text(tx_right - len(s) + 1, ty, s, pset)

    # ---- OBJ
    def sprite(self, sheet, name, x, y, hflip=False):
        tiles, pal = self.sheets[sheet]
        prefix = {"ICON": "FGT_ICON_", "HUD": "FGT_HUD_", "DIGIT": "FGT_DIGIT_", "FX": "FGT_FX_"}[sheet]
        n, w, h = self.eq[prefix + name], self.eq[prefix + name + "_W"], self.eq[prefix + name + "_H"]
        art = np.zeros((h, w), dtype=np.uint8)
        for j in range(h // 8):
            for i in range(w // 8):
                art[j * 8:j * 8 + 8, i * 8:i * 8 + 8] = tiles[n + i + 16 * j]
        if hflip:
            art = art[:, ::-1]
        y0, x0 = max(0, y), max(0, x)
        reg = self.img[y0:y + h, x0:x + w]
        a = art[y0 - y:y0 - y + reg.shape[0], x0 - x:x0 - x + reg.shape[1]]
        reg[a != 0] = pal[a][a != 0]

    def digits(self, x, y, s):
        names = {"/": "SLASH", ":": "COLON", "'": "MIN", '"': "SEC", ".": "DOT", "-": "DASH",
                 "k": "K", "m": "M", "h": "H"}
        for ch in s:
            if ch == " ":
                x += 8
                continue
            n = names.get(ch, ch)
            self.sprite("DIGIT", n, x, y)
            x += self.eq[f"FGT_DIGIT_{n}_ADV"]
        return x

    def rgba_paste(self, path, x, y):
        im = Image.open(path).convert("RGBA")
        a = np.asarray(im)
        reg = self.img[y:y + a.shape[0], x:x + a.shape[1]]
        m = a[:reg.shape[0], :reg.shape[1], 3] > 127
        reg[m] = a[:reg.shape[0], :reg.shape[1], :3][m]

    def save(self, name):
        OUT.mkdir(exist_ok=True)
        Image.fromarray(self.img).save(OUT / f"{name}.png")
        Image.fromarray(self.img).resize((768, 672), Image.NEAREST).save(OUT / f"{name}_x3.png")
        print(f"  wrote mockups/{name}.png")


def credits_box(m, tx, ty, amount):
    m.frame("GLASS", tx, ty, 12, 3)
    m.text(tx + 1, ty + 1, CR, "GOLD")
    m.rtext(tx + 10, ty + 1, amount, "GOLD")


def header(m, tx, ty, w, title):
    m.frame("HEAD", tx, ty, w, 3)
    m.text(tx + 2, ty + 1, title, "WHITE")


def show_car(m, x, y):
    p = INPUTS / "car_show.png"
    if p.exists():
        m.rgba_paste(p, x, y)


def title():
    m = Mock("title")
    m.text(10, 22, "PRESS START", "WHITE")
    m.save("title")


def home():
    m = Mock("home")
    header(m, 1, 1, 14, "HOME")
    credits_box(m, 19, 1, "12,500")
    m.frame("GLASS", 17, 5, 14, 17)
    items = [("FLAG", "RACE"), ("CAR", "GARAGE"), ("CREDITS", "DEALER"), ("TUNE", "TUNE SHOP"),
             ("TROPHY_GOLD", "RECORDS"), ("LOCK", "SAVE")]
    sel = 0
    for i, (icon, label) in enumerate(items):
        ty = 7 + i * 2
        if i == sel:
            m.row("SEL", 20, ty, 10)
        m.text(21, ty, label, "WHITE" if i == sel else "DIM")
    m.text(18, 20, "DAY 12", "DIM")
    m.frame("GLASS", 1, 21, 16, 6)
    m.text(2, 22, "PICO 13", "WHITE")
    m.text(2, 24, "FF 96ps 890kg", "DIM")
    m.text(2, 25, "RANK", "DIM")
    m.text(7, 25, "ROOKIE", "GOLD")
    m.text(19, 25, "A:OK B:BACK", "DIM")
    show_car(m, 8, 92)
    for i, (icon, label) in enumerate(items):
        m.sprite("ICON", icon, 18 * 8, (7 + i * 2) * 8 - 4)
    m.sprite("ICON", "CURSOR_0", 15 * 8 + 4, 7 * 8 - 4)
    m.save("home")


def shop():
    m = Mock("shop")
    header(m, 1, 1, 14, "TUNE SHOP")
    credits_box(m, 19, 1, "12,500")
    m.frame("GLASS", 17, 4, 14, 16)
    parts = [("ENGINE", "ENGINE", "Lv2", "4,500", "GOLD"),
             ("TURBO", "TURBO", "Lv1", "6,000", "GOLD"),
             ("EXHAUST", "EXHAUST", "Lv2", "1,200", "GOLD"),
             ("GEARBOX", "GEARBOX", "Lv1", "2,800", "GOLD"),
             ("TYRES", "TYRES", "Lv2", "FITTED", "GREEN"),
             ("BRAKES", "BRAKES", "Lv3", "18,000", "RED"),
             ("WEIGHT", "WEIGHT", "Lv1", "3,000", "GOLD")]
    sel = 2
    for i, (icon, name, grade, price, pset) in enumerate(parts):
        ty = 5 + i * 2
        if i == sel:
            m.row("SEL", 20, ty, 10)
        m.text(21, ty, name, "WHITE" if i == sel else "DIM")
        m.text(21, ty + 1, grade, "DIM")
        m.rtext(29, ty + 1, price, pset)
    m.ptile("ARROW_DOWN", 29, 19)
    m.ptile("ARROW_UP", 29, 4)
    # before / after
    m.frame("GLASS", 1, 20, 30, 7)
    m.row("HEAD1", 2, 21, 16)
    m.text(3, 21, "SPORTS EXHAUST", "WHITE")
    stats = [("POWER", 9, 3), ("TORQUE", 8, 2), ("WEIGHT", 11, -1), ("GRIP", 10, 0)]
    for i, (lab, filled, change) in enumerate(stats):
        ty = 22 + i
        m.text(2, ty, lab, "DIM")
        m.stat(9, ty, 9, filled, change)
        if change > 0:
            m.text(18, ty, f"+{change}", "GREEN")
        elif change < 0:
            m.text(18, ty, f"{change}", "RED")
    m.text(21, 22, "96", "DIM")
    m.ptile("ARROW_RIGHT", 23, 22)
    m.text(24, 22, "104ps", "GREEN")
    m.text(21, 24, "A:BUY", "WHITE")
    m.text(21, 25, "B:BACK", "DIM")
    show_car(m, 8, 70)
    for i, (icon, *_r) in enumerate(parts):
        m.sprite("ICON", icon, 18 * 8 + 2, (5 + i * 2) * 8)
    m.sprite("ICON", "CURSOR_1", 15 * 8, (5 + sel * 2) * 8 - 4)
    m.save("shop")


def event():
    m = Mock("event")
    header(m, 1, 1, 16, "EVENT SELECT")
    credits_box(m, 19, 1, "12,500")
    m.frame("GLASS", 1, 12, 18, 15)
    tracks = [("SUNSET BAY", "TROPHY_GOLD"), ("PINE RIDGE", "TROPHY_SILVER"), ("NEON HARBOR", "TROPHY_BRONZE"),
              ("RED MESA", None), ("SAKURA RING", "LOCK"), ("GRAND CIRCUIT", "LOCK")]
    sel = 3
    for i, (name, icon) in enumerate(tracks):
        ty = 14 + i * 2
        if i == sel:
            m.row("SEL", 2, ty, 14)
        m.text(3, ty, name, "DIM" if icon == "LOCK" else "WHITE")
    m.frame("GLASS", 19, 12, 12, 15)
    m.row("HEAD1", 20, 13, 10)
    m.text(21, 13, "RED MESA", "WHITE")
    m.text(20, 15, "LAPS", "DIM")
    m.rtext(29, 15, "3", "WHITE")
    m.text(20, 16, "DIST", "DIM")
    m.rtext(29, 16, "4.2km", "WHITE")
    m.text(20, 18, "PRIZE", "DIM")
    m.rtext(29, 19, CR + "3,000", "GOLD")
    m.text(20, 20, "BEST", "DIM")
    m.rtext(29, 21, "-'--\"--", "WHITE")
    for i in range(20, 30):
        m.ptile("DIV_H", i, 22)
    m.text(20, 23, "GRADE", "DIM")
    m.text(20, 25, "A:ENTER", "WHITE")
    for i, (name, icon) in enumerate(tracks):
        if icon:
            m.sprite("ICON", icon, 16 * 8 + 2, (14 + i * 2) * 8 - 4)
    for k in range(3):
        m.sprite("ICON", "STAR", 26 * 8 - 6 + k * 12, 23 * 8 - 4)
    m.sprite("ICON", "CURSOR_0", -1, (14 + sel * 2) * 8 - 4)
    m.save("event")


# --- the race HUD over a preview.py frame -----------------------------------
def test_floor():
    """a synthetic stretch of road in the Mode 7 format (512x512 tile ids, 256
    tiles, 80 colours) so the HUD can be judged over a real camera view even
    before a track is delivered."""
    pal = np.zeros(80, dtype="<u2")
    cols = [(52, 108, 60), (44, 96, 54), (60, 62, 70), (66, 68, 76), (200, 40, 40), (232, 232, 232),
            (210, 210, 200), (54, 56, 62), (120, 100, 70)]
    pal[:len(cols)] = UC.rgb_to_bgr555(np.array(cols, dtype=np.uint8))
    tiles = np.zeros((256, 8, 8), dtype=np.uint8)
    yy, xx = np.mgrid[0:8, 0:8]
    tiles[0] = 48 + np.where((xx * 3 + yy * 5) % 7 == 0, 1, 0)             # grass
    tiles[1] = 48 + np.where((xx * 5 + yy * 3) % 11 == 0, 3, 2)            # asphalt
    tiles[2] = 48 + np.where(yy < 4, 4, 5)                                 # kerb
    tiles[3] = np.where((xx >= 3) & (xx <= 4) & (yy < 5), 48 + 6, tiles[1])   # centre dashes
    tiles[4] = np.where(xx <= 1, 48 + 5, tiles[1])                         # left edge line
    tiles[5] = np.where(xx >= 6, 48 + 5, tiles[1])                         # right edge line
    tiles[6] = 48 + np.where((xx + yy) % 2 == 0, 8, 0)                     # verge
    m = np.zeros((512, 512), dtype=np.uint8)
    cx = (256 + 10 * np.sin(np.arange(512) / 512 * 2 * np.pi * 3)).astype(int)  # a gentle weave
    for row in range(512):
        c = cx[row]
        m[row, c - 5] = 6
        m[row, c - 4] = 2
        m[row, c - 3] = 4
        m[row, c - 2:c + 2] = 1
        m[row, c - 1 if row % 2 else c] = 3 if row % 3 == 0 else 1
        m[row, c + 2] = 5
        m[row, c + 3] = 2
        m[row, c + 4] = 6
    return m, tiles, pal, cx


def race_frame():
    import preview as PV
    m, tiles, pal, cx = test_floor()
    cg = np.zeros(256, dtype=np.uint16)
    cg[48:128] = pal
    sky = Image.open(INPUTS / "sky0.png") if (INPUTS / "sky0.png").exists() else None
    grad = (INPUTS / "fgt_sky0_grad.bin").read_bytes() if (INPUTS / "fgt_sky0_grad.bin").exists() else None
    backdrop = (16, 24, 72)
    if (INPUTS / "fgt_sky0_backdrop.bin").exists():
        w = np.frombuffer((INPUTS / "fgt_sky0_backdrop.bin").read_bytes(), dtype="<u2")
        backdrop = tuple(int(c) for c in UC.bgr555_to_rgb(w)[0])
    car = Image.open(INPUTS / "car_rear.png") if (INPUTS / "car_rear.png").exists() else None
    row = 300
    img = PV.render(m, tiles, cg, cx[row] * 8 + 2.0, row * 8.0, 0.0, sky=sky, grad=grad, car=car,
                    backdrop=backdrop)
    return np.array(img)


def hud_strip(m, pos, lap, time_s, speed, revs):
    """the HUD in lines 0..23: position badge, lap, time, speed, rev bar."""
    m.text(6, 1, "/6", "DIM")
    m.text(10, 0, "LAP", "DIM")
    m.text(10, 1, lap, "WHITE")
    m.text(15, 0, "TIME", "DIM")
    m.text(15, 1, time_s, "WHITE")
    m.text(28, 2, "km/h", "DIM")
    m.sprite("HUD", f"POS_{pos}", 8, 3)
    x = 256 - 8 - 3 * 14
    m.digits(x, 0, speed)
    for i in range(6):                         # 12 segments: 6 green, 4 yellow, 2 red
        colour = "G" if i < 3 else ("Y" if i < 5 else "R")
        lit = min(2, max(0, revs - i * 2))
        m.sprite("HUD", "REV_OFF" if lit == 0 else f"REV_{colour}{lit}", 80 + i * 16, 16)


def race():
    frame = race_frame()
    m = Mock(rgb=frame)
    hud_strip(m, 3, "1/3", "0'00\"00", "  0", 2)
    m.sprite("HUD", "LIGHTS_RED2", 112, 34)
    m.sprite("HUD", "DOT_PLAYER", 226, 150)
    m.sprite("HUD", "DOT_RIVAL", 220, 140)
    m.sprite("HUD", "DOT_RIVAL", 232, 132)
    m.save("race_start")
    m = Mock(rgb=frame)
    hud_strip(m, 1, "3/3", "2'41\"87", "214", 9)
    m.sprite("HUD", "BANNER_FINAL_LAP", 80, 44)
    m.sprite("HUD", "ARROW_R2", 196, 100)
    m.sprite("HUD", "ARROW_R2", 214, 100)
    m.save("race_final_lap")
    m = Mock(rgb=frame)
    hud_strip(m, 5, "2/3", "1'18\"40", " 86", 5)
    m.sprite("HUD", "BANNER_WRONG_WAY", 80, 44)
    m.sprite("HUD", "ARROW_L3", 40, 100)
    m.sprite("HUD", "LIGHTS_GREEN", 16, 34)
    m.sprite("HUD", "LIGHTS_OFF", 208, 34)
    m.sprite("HUD", "LIGHTS_RED1", 168, 34)
    m.sprite("HUD", "BANNER_FINISH", 88, 70)
    m.sprite("HUD", "BANNER_PAUSE", 96, 96)
    m.sprite("HUD", "BANNER_LAP", 20, 76)
    for f in range(4):                         # the effects, frame by frame, along the bottom
        m.sprite("FX", f"SMOKE_{f}", 8 + f * 16, 126)
        m.sprite("FX", f"DUST_{f}", 8 + f * 16, 146)
        m.sprite("FX", f"SPARKS_{f}", 184 + f * 16, 126)
        m.sprite("FX", f"FLAME_{f}", 184 + f * 16, 146)
    m.sprite("FX", "SMOKE_1", 96, 190)
    m.sprite("FX", "SMOKE_2", 146, 188)
    m.sprite("FX", "FLAME_1", 134, 194)
    m.save("race_all_sprites")


def main() -> int:
    which = sys.argv[1:] or ["title", "home", "shop", "event", "race"]
    for w in which:
        if w in ("title", "home", "shop", "event") and not (BUILD / f"fgt_ui_{w}_chr.bin").exists():
            print(f"  {w}: not converted yet, skipped")
            continue
        globals()[w]()
    names = [p for p in ["title", "home", "shop", "event", "race_start", "race_final_lap"]
             if (OUT / f"{p}.png").exists()]
    if names:
        sheet = np.concatenate([np.asarray(Image.open(OUT / f"{n}.png").convert("RGB")) for n in names], axis=1)
        Image.fromarray(sheet).resize((sheet.shape[1] * 2, sheet.shape[0] * 2), Image.NEAREST).save(
            OUT / "all_mockups_x2.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
