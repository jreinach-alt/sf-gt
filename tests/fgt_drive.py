"""fgt_drive.py — shared helpers for the SUPERFORGE GT (forge_gt) test modules.

Not a test module. It wraps `tools/fgt/play.py`'s scripted career (the game
played through its pad on the lockstep Machine) and adds READERS for the
output regions the tests assert on: the BG3 text surface as it sits in VRAM,
OAM as the PPU will draw it, CGRAM, and the ROM image as the independent
source for every "was this uploaded" comparison.

Addresses come from the build's own symbol map (`build/fgt/symbol_map.json`),
read inside fixtures after `make forge_gt` — never at collection time and
never as a literal.
"""
from __future__ import annotations

import math
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "vendor"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

from machine import Machine, MemoryType  # noqa: E402
import geometry as G  # noqa: E402
import play  # noqa: E402

# FGT_BUILD=forge_gt_msu1 runs a module on the enhanced build (no .msu beside it:
# the standard intro), read through its own symbol map (play.load_map)
BUILD_NAME = os.environ.get("FGT_BUILD", "forge_gt")
ROM = SUPERFORGE / "build" / f"{BUILD_NAME}.sfc"
ASSETS = SUPERFORGE / "build" / "assets" / "fgt"
GEN = SUPERFORGE / "build" / "fgt"
W = MemoryType.SnesWorkRam
V = MemoryType.SnesVideoRam
O = MemoryType.SnesSpriteRam
C = MemoryType.SnesCgRam
SR = MemoryType.SnesSaveRam

SCENE_TITLE, SCENE_MENU, SCENE_RACE = 0, 1, 2


BUILT_MD5 = None          # (int21) the image the last build() left, as this process saw it


def build() -> None:
    """`make forge_gt`, asserted. Every module's session fixture calls this.
    (int21) Records the image's md5: a Session loading a different image
    (another process rebuilt the tree's ROM under this one — a variant build,
    or a rebuild after an edit) fails at once, naming it, instead of racing
    the wrong ROM; the Makefile renames a finished image into place, so a
    load never sees a half-written one."""
    global BUILT_MD5
    r = subprocess.run(["make", BUILD_NAME], cwd=SUPERFORGE,
                       capture_output=True, text=True)
    assert r.returncode == 0, f"make forge_gt failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}"
    import hashlib
    BUILT_MD5 = hashlib.md5(ROM.read_bytes()).hexdigest()


def event_id(event: int, layout: int | None = None, *extra) -> str:
    """(int21) A test id that names the event and the LAYOUT it is raced on
    (since the revisits an event number no longer names a floor: events
    6..11 race their circuits' revisit layouts) — "e9-world-gp-1-on-red-mesa-revisit";
    `layout` where a test puts the event on another floor than its own
    (lines_watch.LAYOUT); `extra` appended ("hard", a lap count, ...)."""
    import gen_game_data as CAT
    lay = CAT.EVENTS[event][1] if layout is None else layout
    slug = lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")  # noqa: E731
    return "-".join([f"e{event}", slug(CAT.EVENTS[event][0]), "on", slug(CAT.TRACK_NAMES[lay]),
                     *(str(x) for x in extra)])


def equates(path: Path) -> dict:
    """NAME = integer lines of a generated .inc (decimal or $hex)."""
    out = {}
    for m in re.finditer(r"^(\w+)\s*=\s*(\$[0-9A-Fa-f]+|\d+)\b", path.read_text(), re.M):
        v = m.group(2)
        out[m.group(1)] = int(v[1:], 16) if v.startswith("$") else int(v)
    return out


class Session:
    """One powered-on console.

        with Session() as s:
            s.g.boot_to_home()
            ...

    THE BATTERY. The emulator keeps cartridge RAM across an in-process reload
    of the same image (as a real battery does), and its home directory is
    fixed for the life of the process — so two sessions in one test run share
    one battery unless something empties it. `battery` says what this
    power-on finds in cartridge RAM:

        "virgin"  (default) noise, as an unformatted battery holds — the game
                  must start a new career
        "keep"    whatever the previous session left: a power cycle
        bytes     exactly these bytes (a save the test has tampered with)
    """

    def __init__(self, battery="virgin", uninit: bool = False):
        self.battery = battery
        self.uninit = uninit

    def __enter__(self):
        self.m = Machine(str(ROM), uninit_detection=self.uninit)
        if BUILT_MD5 is not None and self.m.rom_md5 != BUILT_MD5:
            got = self.m.rom_md5
            self.m.close()
            raise AssertionError(
                f"build/forge_gt.sfc changed under this test process (loaded {got}, built {BUILT_MD5}): "
                "another process rebuilt the tree's ROM — run ROM-rebuilding modules in their own "
                "tree copy (docs/fgt/HANDOFF.md §5)")
        size = self.m.get_memory_size(SR)
        if isinstance(self.battery, (bytes, bytearray)):
            self.m.write_bytes(SR, 0, bytes(self.battery) + bytes(size - len(self.battery)))
        elif self.battery == "virgin":
            self.m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(size)))
        else:
            assert self.battery == "keep", self.battery
        self.g = play.Career(self.m)
        self.rom = ROM.read_bytes()
        return self

    def __exit__(self, *exc):
        self.m.close()

    def battery_bytes(self) -> bytes:
        """All of cartridge RAM, as it is now."""
        return self.m.read_bytes(SR, 0, self.m.get_memory_size(SR))

    def battery_writes(self) -> tuple:
        """(int17) The memory system's write counter of every byte of
        cartridge RAM since power-on (Machine.writes): the output surface for
        "nothing was written" — unlike a byte compare, it also catches a write
        of the value already there."""
        return tuple(self.m.writes(SR, a) for a in range(self.m.get_memory_size(SR)))

    def events_open(self) -> list:
        """(int17) From HOME: EVENTS, the cursor walked down every event; each
        event's detail strip in VRAM says A: RACE (open) or LOCKED — what
        EVENTS' A obeys (both read fgt_prog_far). Back to HOME. One bool an
        event, ROOKIE CUP 1 first."""
        import gen_game_data as cat
        g = self.g
        g.home_pick(0)
        assert self.u8("US_PAGE") == 4, "not on EVENTS"         # menu.asm MP_EVENTS
        out = []
        for _ in range(len(cat.EVENTS)):
            row = self.text_rows()[26]
            assert ("LOCKED" in row) != ("A: RACE" in row), row
            out.append("A: RACE" in row)
            g.tap("down")
        g.tap("b", settle=70)
        assert self.u8("US_PAGE") == play.MP_HOME
        return out

    def assert_no_battery_writes(self, since: tuple, what: str):
        """No byte of cartridge RAM written since `since` (battery_writes)."""
        now = self.battery_writes()
        hit = [a for a, (b, c) in enumerate(zip(since, now)) if b != c]
        assert not hit, f"{what}: {len(hit)} cartridge-RAM byte(s) written, first {[hex(a) for a in hit[:8]]}"

    # ---- symbols -----------------------------------------------------------
    def sym(self, name, scene=None):
        return self.g.sym(name, scene)

    def at(self, name, scene=None) -> int:
        return self.sym(name, scene)["start"]

    def scene_name(self) -> str:
        return ("title", "menu", "race")[self.g.scene()]

    # ---- work RAM ----------------------------------------------------------
    def u8(self, name, scene=None, off=0) -> int:
        return self.m.read_bytes(W, self.at(name, scene) + off, 1)[0]

    def u16(self, name, scene=None, off=0) -> int:
        return self.m.read_u16(W, self.at(name, scene) + off)

    # ---- the ROM image: the independent source for upload comparisons -------
    def rom_blob(self, name, off=0, n=None) -> bytes:
        p = self.sym(name)
        assert p["class"] == "rom", name
        n = p["size"] - off if n is None else n
        return self.rom[p["start"] + off:p["start"] + off + n]

    # ---- VRAM --------------------------------------------------------------
    def vram(self, word_addr: int, nbytes: int) -> bytes:
        return self.m.read_bytes(V, word_addr * 2, nbytes)

    def vram_words(self, word_addr: int, nwords: int) -> tuple:
        return struct.unpack(f"<{nwords}H", self.vram(word_addr, nwords * 2))

    def text_rows(self) -> list[str]:
        """The BG3 text surface AS UPLOADED: 28 strings of 32 characters read
        from the scene's tilemap in VRAM ('#' = a tile that is not a glyph)."""
        base = self.at("ES_V_FGT_TXT_MAP", self.scene_name())
        words = self.vram_words(base, 32 * 28)
        rows = []
        for r in range(28):
            s = ""
            for w in words[r * 32:(r + 1) * 32]:
                t = w & 0x3FF
                s += chr(t + 32) if t < 95 else ("@" if t == 95 else "#")
            rows.append(s)
        return rows

    def text(self) -> str:
        return "\n".join(self.text_rows())

    def text_attr(self, row: int, col: int) -> int:
        """The palette field (0..7) of one text cell in VRAM."""
        base = self.at("ES_V_FGT_TXT_MAP", self.scene_name())
        return (self.vram_words(base + row * 32 + col, 1)[0] >> 10) & 7

    # ---- OAM, as the PPU holds it ------------------------------------------
    def oam(self) -> list[dict]:
        raw = self.m.read_bytes(O, 0, 544)
        out = []
        for i in range(128):
            x, y, t, a = raw[i * 4:i * 4 + 4]
            hi = (raw[512 + i // 4] >> ((i % 4) * 2)) & 3
            x |= (hi & 1) << 8
            if x >= 256:
                x -= 512
            out.append(dict(i=i, x=x, y=y, tile=t | ((a & 1) << 8),
                            pal=(a >> 1) & 7, prio=(a >> 4) & 3,
                            hflip=bool(a & 0x40), vflip=bool(a & 0x80), large=bool(hi & 2),
                            shown=y < 224 or y >= 240 + 16))
        return out

    def shown(self, lo=0, hi=128) -> list[dict]:
        """Sprites of OAM[lo:hi] that are on the picture (not parked)."""
        return [s for s in self.oam()[lo:hi] if s["y"] < 224]

    # ---- CGRAM --------------------------------------------------------------
    def cgram(self, first=0, n=256) -> tuple:
        return struct.unpack(f"<{n}H", self.m.read_bytes(C, first * 2, n * 2))

    # ---- the picture --------------------------------------------------------
    def screenshot(self, path: Path):
        """The frame as rendered -> a 256 x 224 PIL RGB image of the active
        picture (the uncropped PNG is left at `path`)."""
        from PIL import Image
        import frame_geometry as FG
        self.m.screenshot(str(path))
        img = Image.open(path).convert("RGB")
        # the emulator hands back 256 x 239; the 224 lines the PPU draws start
        # FG.PICTURE_TOP rows down (tests/frame_geometry.py)
        assert img.size == (256, FG.FRAME_H), img.size
        return img.crop((0, FG.PICTURE_TOP, 256, FG.PICTURE_TOP + 224))


def music_level(s: "Session") -> int:
    """The six music voices' volume registers in the audio DSP, summed: the
    driver scales them by its global music volume, so this is what a fade
    moves."""
    r = s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128)
    return sum(max(r[v * 16], r[v * 16 + 1]) for v in range(6))


def music_voices(s: "Session") -> int:
    """How many of the six music voices have a live envelope."""
    r = s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128)
    return sum(1 for v in range(6) if r[v * 16 + 8] > 0)


def dropped_sprite_pixels(s: "Session", chr_words: int) -> tuple:
    """(slivers on the fullest line, OPAQUE pixels the PPU drops this frame).

    The PPU draws at most 34 8-pixel sprite slivers a scanline. It takes the
    sprites on a line from the highest-numbered down and stops at 34, so what
    is dropped belongs to the LOWEST-numbered ones (shown on the emulator by
    test_past_34_slivers_a_line_the_ppu_drops_the_lowest_numbered_sprite).
    Here every sprite the budget does not wholly cover counts as dropped
    whole on that line, and its pixels there are read from the OBJ tiles in
    VRAM: a dropped sliver only matters if something was drawn in it."""
    spr = s.shown()
    # (asked of ALL of OAM, not of the sprites on the picture: one that wraps
    # past line 255 comes back in at the top — audit-4 B2)
    for o in s.oam():
        n = 32 if o["large"] else 16
        on_picture = any(-8 < o["x"] + k * 8 < 256 for k in range(n // 8))
        assert not (on_picture and o["y"] < 240 and o["y"] + 1 + n > 256), \
            f"sprite {o['i']} (y {o['y']}) wraps past the bottom of the frame onto its top"
    lines = {}
    for o in spr:
        n = 32 if o["large"] else 16
        # three things this model leaves out, so they must not be there (audit-3
        # A4): a vertically flipped sprite (its rows would be read unmirrored),
        # one that wraps from the bottom of the frame to its top (above)...
        assert not o["vflip"], f"sprite {o['i']} is flipped vertically: this model does not mirror its rows"
        cols = sum(1 for k in range(n // 8) if -8 < o["x"] + k * 8 < 256)
        for y in range(o["y"] + 1, min(o["y"] + 1 + n, 240)):
            lines.setdefault(y, []).append((o, n, cols))
    # ...and more than 32 sprites on a line (there the PPU drops from the
    # OTHER end, the highest-numbered)
    assert max((len(v) for v in lines.values()), default=0) <= 32, "over 32 sprites on a scanline"
    worst = max((sum(c for _o, _n, c in v) for v in lines.values()), default=0)
    if worst <= 34:
        return worst, 0
    chr_ = s.vram(chr_words, 512 * 32)
    lost = 0
    for y, objs in lines.items():
        if sum(c for _o, _n, c in objs) <= 34:
            continue
        budget = 34
        for o, n, cols in sorted(objs, key=lambda t: -t[0]["i"]):
            if budget >= cols:
                budget -= cols
                continue
            budget = 0
            ry = y - (o["y"] + 1)
            for cx in range(n // 8):
                t = o["tile"]
                tile = (t & 0x100) | ((t + (ry >> 3) * 16) & 0xF0) | ((t + cx) & 0x0F)
                row = chr_[tile * 32:(tile + 1) * 32]
                r = ry & 7
                bits = row[r * 2] | row[r * 2 + 1] | row[16 + r * 2] | row[17 + r * 2]
                lost += bin(bits).count("1")
    return worst, lost


def rgb555(word: int) -> tuple:
    """A CGRAM word -> 8-bit RGB the way the emulator's video filter shows it."""
    r, g, b = word & 31, (word >> 5) & 31, (word >> 10) & 31
    return tuple((c << 3) | (c >> 2) for c in (r, g, b))


# --- the SPARRA RS's two frame sets, read from the ARTIST'S strips ------------
CAR_ART = SUPERFORGE / "art" / "fgt" / "cars"
LAMP = 12                                   # palette role: lamp white (the helmet, the gloves)


def largest_patch(pts: set) -> set:
    """The largest 4-connected patch of a set of (x, y) pixels."""
    best, seen = set(), set()
    for p in sorted(pts):
        if p in seen:
            continue
        cur, stack = set(), [p]
        seen.add(p)
        while stack:
            x, y = stack.pop()
            cur.add((x, y))
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q in pts and q not in seen:
                    seen.add(q)
                    stack.append(q)
        if len(cur) > len(best):
            best = cur
    return best


def sparra_seats(strip_l: Path, strip_r: Path, bw: int, angle: int, right: bool) -> dict:
    """What the SPARRA RS's frame `angle` of one set shows in its seats, from
    the artist's two strips (set L: the driver in the car's left seat; set R:
    in its right — `right` names the set drawn). The seats are where the two
    sets differ; there, in the set drawn:

      helmet  the driver's helmet: the largest lamp-white patch;
      gloves  the other lamp-white pixels (his gloves on the wheel);
      empty   where the OTHER set has its helmet: the empty seat here, which
              must show no figure (no lamp white at all).

    Pixels are (column, row) of the frame box, unflipped."""
    from PIL import Image
    shown, other = (strip_r, strip_l) if right else (strip_l, strip_r)
    a, b = Image.open(shown).load(), Image.open(other).load()
    h = Image.open(shown).size[1]
    diff = {(x, y) for y in range(h) for x in range(bw)
            if a[angle * bw + x, y] != b[angle * bw + x, y]}
    white = {p for p in diff if a[angle * bw + p[0], p[1]] == LAMP}
    helmet = largest_patch(white)
    other_helmet = largest_patch({p for p in diff if b[angle * bw + p[0], p[1]] == LAMP})
    return {"helmet": helmet, "gloves": white - helmet, "empty": other_helmet,
            "index": {p: a[angle * bw + p[0], p[1]] for p in diff}}


def check_sparra_seats(img, seats: dict, x0: int, y0: int, bw: int, flip: bool,
                       white: tuple, what: str) -> list:
    """The SCREENSHOT where the art puts the SPARRA RS's seats (a frame box at
    picture (x0, y0), mirrored when `flip`): every helmet and glove pixel is
    lamp white; no pixel of the empty seat (where the other set's helmet is)
    is. Returns the helmet's picture columns."""
    def at(p):
        x, y = p
        return img.getpixel((x0 + (bw - 1 - x if flip else x), y0 + y))
    xs, wrong = [], []
    for part in ("helmet", "gloves"):
        for p in seats[part]:
            if at(p) != white:
                wrong.append((part, p, at(p)))
            if part == "helmet":
                xs.append(x0 + (bw - 1 - p[0] if flip else p[0]))
    hit = [p for p in seats["empty"] if at(p) == white]
    assert not wrong, f"{what}: {len(wrong)} helmet / glove pixels are not lamp white {white}: {wrong[:4]}"
    assert not hit, f"{what}: the empty seat shows lamp white (a figure) at {hit[:4]}"
    return xs


def bcd4(n: int) -> bytes:
    d = f"{n:08d}"
    return bytes(int(d[i:i + 2], 16) for i in (6, 4, 2, 0))


SEAT_MODEL, SEAT_ROW, SETR = 1, 8, 0x40   # the SPARRA RS; its set R's row; that bit of a frame id


def car_frame_rom(s: Session, model: int, tier: int, angle: int) -> bytes:
    """One car frame's tile bytes, straight from the ROM image through the
    directory blob — the source side of every car-upload comparison. `angle`
    may carry the frame id's set bit (SETR, the SPARRA RS's set R: its driver
    in the car's right seat), which reads the directory's row 8."""
    if angle & SETR:
        assert model == SEAT_MODEL, f"model {model} has no set R"
        model, angle = SEAT_ROW, angle & (SETR - 1)
    d = s.rom_blob("ES_R_FGT_CAR_DIR", ((model * 7 + tier) * 33 + angle) * 4, 4)
    off, chunk = struct.unpack("<HB", d[:3])
    tiles = (48, 48, 24, 16, 8, 4, 4)[tier]
    # the chunk's own placement: chunk i is bank T0 + i to the CPU, but on the
    # ExHiROM map a lane's consecutive windows are not adjacent in the file
    base = s.sym(f"ES_R_FGT_CARS_T{chunk}")["start"] + off
    return s.rom[base:base + tiles * 32]


SHOW_ART = SUPERFORGE / "art" / "fgt" / "cars" / "showroom"
SHOW_TOP = 16            # the art box's empty top rows, not stored (tools/fgt/pack.py)


def show_frame_art(model: int, angle: int) -> bytes:
    """The showroom frame for (model, angle) as the OBJ slot must hold it: 8 x 4
    4bpp tiles, row-major — encoded HERE from the artist's indexed strip
    (art/fgt/cars/showroom/frames), not read back from any converter output.
    `angle` may carry SH_HAVE's set bit (SETR: the SPARRA RS's set R,
    show_car1r.png)."""
    from PIL import Image
    stem = f"{model}"
    if angle & SETR:
        assert model == SEAT_MODEL, f"model {model} has no set R"
        stem, angle = f"{model}r", angle & (SETR - 1)
    im = Image.open(SHOW_ART / "frames" / f"show_car{stem}.png")
    assert im.mode == "P" and im.size == (33 * 64, 48), (im.mode, im.size)
    px = im.load()
    out = bytearray()
    for ty in range(4):
        for tx in range(8):
            rows = [[px[angle * 64 + tx * 8 + x, SHOW_TOP + ty * 8 + y] for x in range(8)]
                    for y in range(8)]
            for planes in ((0, 1), (2, 3)):
                for r in rows:
                    for p in planes:
                        out.append(sum(((v >> p) & 1) << (7 - x) for x, v in enumerate(r)))
    return bytes(out)


def show_meta() -> dict:
    import json
    return json.loads((SHOW_ART / "show_meta.json").read_text())


def show_opaque_box(s: Session) -> tuple:
    """(x0, y0, x1, y1), inclusive: the picture pixels the turntable's car
    really covers — the opaque pixels of the tiles in its OBJ slot, placed by
    its two sprites (and mirrored when they are)."""
    car = s.shown(0, 2)                    # (OAM 0..1: the car; 2..7 are its tags)
    assert len(car) == 2 and all(c["large"] for c in car), car
    chr_words = s.at("ES_V_FGT_SH_CHR", "menu")
    xs, ys = [], []
    for c in car:
        tiles = slot_tiles_vram(s, chr_words, c["tile"], 4, 4)
        for ty in range(4):
            for tx in range(4):
                t = tiles[(ty * 4 + tx) * 32:(ty * 4 + tx + 1) * 32]
                for y in range(8):
                    bits = t[y * 2] | t[y * 2 + 1] | t[16 + y * 2] | t[17 + y * 2]
                    for x in range(8):
                        if bits & (0x80 >> x):
                            col = tx * 8 + x
                            xs.append(c["x"] + (31 - col if c["hflip"] else col))
                            ys.append(c["y"] + 1 + ty * 8 + y)
    return min(xs), min(ys), max(xs), max(ys)


def slot_tiles_vram(s: Session, chr_words: int, first_tile: int, tw: int, th: int) -> bytes:
    """A tw x th tile block of a 16-tile-wide OBJ name table, row by row."""
    out = b""
    for r in range(th):
        out += s.vram(chr_words + (first_tile + r * 16) * 16, tw * 32)
    return out


# --- getting to a race -------------------------------------------------------
def on_grid(s: Session, event=0, model=0, parts=0, credits=50000, prog=11, settle=40):
    """New career -> this car (with this parts mask) in the garage -> on the
    grid of `event`."""
    s.g.boot_to_home()
    s.g.poke_career(credits=credits, model=model, parts=parts, prog=prog)
    s.g.enter_event(event, settle=settle)
    assert s.g.scene() == SCENE_RACE


def to_green(s: Session, pad=None):
    """Sit through the countdown."""
    while s.g.race("US_PHASE") == 0:
        s.m.advance(1, pad1=pad or {})


def rivals_away(s: Session):
    """A test aid: move the five rivals half a world away and park them, so
    nothing bumps the car under test. A rival follows a baked line
    (fgt_lines.asm): it is put where its line's point at its station (CF_QX /
    CF_QY) plus the way to the next (CF_QDX / CF_QDY) times its fraction say,
    every tick — so the POINT is moved half a world (the way zeroed, nothing
    off the line, no maneuver), and its pace and speed zeroed, so it never
    reaches its next station (where the point would be worked out again) and
    is never on the throttle (so the rescue never takes it back to the line)."""
    cars = s.at("US_CARS", "race")
    f = {name: i * 12 for i, name in enumerate(play.FIELDS)}
    for n in range(1, 6):
        x = (s.m.read_u16(W, cars + f["X"] + n * 2) + 2048) & 4095
        qx = (s.m.read_u16(W, cars + f["QX"] + n * 2) + 2048 * 16) & 0xFFFF
        for name, v in (("X", x), ("OX", x), ("QX", qx), ("QDX", 0), ("QDY", 0), ("LAT", 0),
                        ("MK", 0), ("HIT", 0), ("PASS", 0), ("FOL", 0), ("SPD", 0), ("SPF", 0),
                        ("AISPD", 0), ("AISPDD", 0), ("TGT", 0), ("TGTE", 0)):
            s.m.write_bytes(W, cars + f[name] + n * 2, struct.pack("<H", v))


def steer_to(c: dict, tx: float, ty: float, dead=2.0) -> dict:
    """The left / right press that turns car `c` toward world point (tx, ty)."""
    import math
    dx = ((tx - c["X"] + 2048) % 4096) - 2048
    dy = ((ty - c["Y"] + 2048) % 4096) - 2048
    err = ((math.degrees(math.atan2(dx, -dy)) - c["H"] / 65536.0 * 360.0 + 180) % 360) - 180
    return {"right": True} if err > dead else {"left": True} if err < -dead else {}


class Track:
    """A circuit's files, as the oracle for what is under a world point."""

    def __init__(self, track: int):
        self.world = (ASSETS / f"fgt_track{track}_map.bin").read_bytes()
        self.surf = (ASSETS / "fgt_surfaces.bin").read_bytes()[track * 256:(track + 1) * 256]

        # (int12) a surface-patch tile (art/fgt/tracks/surface_patches.py,
        # ids from the converter's PATCH_FIRST) is drawn as grass and driven
        # as road: surface() is what the kernel drives, drawn() what is drawn
        self.patch_first = equates(ASSETS / f"fgt_track{track}_meta.inc")[f"FGT_TRACK{track}_PATCH_FIRST"]

    def surface(self, x, y) -> int:
        return self.surf[self.world[((int(y) % 4096) >> 3) * 512 + ((int(x) % 4096) >> 3)]]

    def drawn(self, x, y) -> int:
        """the surface as drawn: a patch tile reads grass (2)"""
        tile = self.world[((int(y) % 4096) >> 3) * 512 + ((int(x) % 4096) >> 3)]
        return 2 if tile >= self.patch_first else self.surf[tile]

    def nearest(self, x, y, code: int, radius=700):
        """The nearest tile centre of surface `code` to (x, y), or None."""
        best = None
        tx0, ty0 = int(x) >> 3, int(y) >> 3
        r = radius >> 3
        for ty in range(ty0 - r, ty0 + r + 1):
            for tx in range(tx0 - r, tx0 + r + 1):
                if self.surf[self.world[(ty % 512) * 512 + tx % 512]] == code:
                    d = (tx - tx0) ** 2 + (ty - ty0) ** 2
                    if best is None or d < best[0]:
                        best = (d, tx * 8 + 4, ty * 8 + 4)
        return None if best is None else (best[1] % 4096, best[2] % 4096)


# --- the camera, from state --------------------------------------------------
def camera(s: Session):
    """(camera ground point x, y, forward unit, right unit) from the race's
    state: the Mode 7 origin shadows and the camera heading."""
    org = s.at("ES_FGT_M7ORG", "race")
    px, py = struct.unpack("<2H", s.m.read_bytes(W, org, 4))
    # the floor is drawn with one of POSES baked headings: the camera
    # heading rounded down to a pose (tools/fgt/gen_tables.py)
    pose = s.g.race("US_CAM_H") * G.POSES // 65536
    h = pose / G.POSES * 2 * math.pi
    f = (math.sin(h), -math.cos(h))
    r = (math.cos(h), math.sin(h))
    return px - G.PIVOT_FWD * f[0], py - G.PIVOT_FWD * f[1], f, r


def ground(cam, sx, sy):
    """The world texel shown at screen (sx, sy), sy below the seam."""
    cx, cy, f, r = cam
    # (camera d: the bottom lines share a pose row in pairs; the model draws
    # what the PPU draws, geometry.drawn_fwd / drawn_scale)
    v = G.drawn_fwd(sy + 0.5)
    u = (sx + 0.5 - 128) * G.drawn_scale(sy + 0.5)
    return cx + v * f[0] + u * r[0], cy + v * f[1] + u * r[1]


def sky_lines(theme: int) -> tuple[list, list]:
    """A theme's per-line colour maths as the ROM streams it: the packed
    gradient blob (tools/fgt/pack.py) — per line the COLDATA add (r, g, b)
    and the CGADSUB byte. The red plane is CGADSUB + red PAIRS (the seam
    haze: one mode-1 HDMA unit a line), then the green and blue planes."""
    slot = equates(GEN / "fgt_tracks.inc")["FGT_SKY_GRAD_SLOT"]
    blob = (ASSETS / "fgt_sky_grad.bin").read_bytes()[theme * slot:(theme + 1) * slot]
    assert len(blob) == 224 * 4, "the gradient slot is not 224 lines of CGADSUB + three planes"
    math = [blob[2 * y] for y in range(224)]
    add = [(blob[2 * y + 1] & 31, blob[448 + y] & 31, blob[672 + y] & 31) for y in range(224)]
    return add, math


def world_map(track: int) -> bytes:
    return (ASSETS / f"fgt_track{track}_map.bin").read_bytes()


def visible_tiles(cam) -> set:
    tiles = set()
    for sy in range(G.SEAM, 224, 2):
        for sx in range(0, 257, 4):
            wx, wy = ground(cam, min(sx, 255), sy)
            tx, ty = int(wx // 8) % 512, int(wy // 8) % 512
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    tiles.add(((tx + dx) % 512, (ty + dy) % 512))
    return tiles


def knocked_cones(s: Session, track: int) -> tuple:
    """(new tracks) A layout with cones: (the cells the kernel holds knocked
    down — its list, US_CNTX / US_CNTY where US_CNKEY is in use; the map words
    with a poke still to be written — the queue and the VBlank's two; the
    layout's plain tile). A layout without: (empty, empty, None). The rule
    is fgt_floor/fgt_cones.asm's: a listed cell is the plain tile in the
    picture, every other cell the world's."""
    eq = equates(ASSETS / f"fgt_track{track}_meta.inc")
    if not eq.get(f"FGT_TRACK{track}_LFLAGS", 0) & 2:          # forge_gt.inc LPF_CONES
        return set(), set(), None

    def words(name):
        y = s.sym(name, "race")
        raw = s.m.read_bytes(W, y["start"], y["size"])
        return struct.unpack(f"<{len(raw) // 2}H", raw)
    key, tx, ty = words("US_CNKEY"), words("US_CNTX"), words("US_CNTY")
    listed = {(tx[i], ty[i]) for i in range(len(key)) if key[i] != 0xFFFF}
    qa, qh, qn = words("US_CNQA"), words("US_CNQH")[0] // 2, words("US_CNQN")[0]
    pend = {qa[(qh + i) % len(qa)] for i in range(qn)}
    na, nn = words("US_CNNA"), words("US_CNNN")[0] // 2
    pend |= {na[i] for i in range(nn)}
    return listed, pend, eq[f"FGT_TRACK{track}_PLAIN"]


def assert_floor_matches_world(s: Session, track: int, where: str):
    world = world_map(track)
    m7 = s.vram(s.at("ES_V_FGT_M7", "race"), 128 * 128 * 2)
    tiles = visible_tiles(camera(s))
    listed, pend, plain = knocked_cones(s, track)

    def want(tx, ty):
        # (new tracks) a knocked cone's cell is the layout's plain tile; a
        # cell whose poke is not written yet may still be either
        w = world[ty * 512 + tx]
        if ((ty % 128) * 128 + tx % 128) in pend:
            return (w, plain)
        return (plain,) if (tx, ty) in listed else (w,)
    bad = [(tx, ty) for tx, ty in tiles
           if m7[((ty % 128) * 128 + tx % 128) * 2] not in want(tx, ty)]
    assert not bad, (f"{where}: {len(bad)} of {len(tiles)} visible tiles in the Mode 7 "
                     f"map are not the world's, e.g. {bad[:6]}")
    return len(tiles)
