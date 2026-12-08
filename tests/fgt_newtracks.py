"""fgt_newtracks.py — helpers for tests/test_fgt_newtracks.py (the new tracks).

Not a test module. What the kernel READS of a layout — its world, surface
table, path, parameter record — from the build's converted files, as the
independent source the emulator's memory is compared with; the cone rule
restated (tools/fgt/cone_check.py); and a race session that can put the
player's car anywhere on the floor.

Addresses come from the build's own symbol map, read inside fixtures after
`make forge_gt` — never at collection time and never as a literal.
"""
from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402  (the emulator core loads here: BEFORE numpy —
from fgt_drive import W, V  # noqa: E402   loaded after it, the core's dlopen segfaults)
import numpy as np  # noqa: E402
import play  # noqa: E402
import cone_check as CC  # noqa: E402
import field_sweep as FS  # noqa: E402
import gen_game_data as CAT  # noqa: E402

S_CONE, S_CNEAR = CC.S_CONE, CC.S_CNEAR
STREAM_WIN = 64            # tiles either way of the stream window's centre in VRAM
                           # (fgt_stream.asm: rows ST_LAST_TY - 64 .. + 63)
CONE_KEEP = 56             # fgt_cones.asm FGTN_KEEP
CONE_LIST = 16             # ...FGTN_N
CORNERS = {(a & 511, b & 511) for a in (-STREAM_WIN, STREAM_WIN - 1) for b in (-STREAM_WIN, STREAM_WIN - 1)}
EV_CONE = 1 << 11          # forge_gt.inc


class Floor:
    """A layout's converted floor: the bytes the ROM is built from."""

    def __init__(self, track: int):
        self.track = track
        a = D.ASSETS
        self.map = np.frombuffer((a / f"fgt_track{track}_map.bin").read_bytes(), dtype=np.uint8).reshape(512, 512)
        self.flags = np.frombuffer((a / f"fgt_track{track}_flags.bin").read_bytes(), dtype=np.uint8)
        self.surf = self.flags[self.map]
        self.tiles = np.frombuffer((a / f"fgt_track{track}_tiles.bin").read_bytes(), dtype=np.uint8).reshape(256, 64)
        self.pal = struct.unpack("<80H", (a / f"fgt_track{track}_pal.bin").read_bytes())
        raw = (a / f"fgt_track{track}_path.bin").read_bytes()
        self.path = [struct.unpack_from("<HHBBBB", raw, i) for i in range(0, len(raw), 8)]
        self.eq = D.equates(a / f"fgt_track{track}_meta.inc")
        P = f"FGT_TRACK{track}_"
        self.plain = self.eq[P + "PLAIN"]
        self.reach = self.eq[P + "REACH"]
        self.lflags = self.eq[P + "LFLAGS"]
        self.circuit = self.eq[P + "CIRCUIT"]

    def cones(self) -> list:
        """(col, row) of every cone cell."""
        ys, xs = np.nonzero(self.surf == S_CONE)
        return [(int(x), int(y)) for x, y in zip(xs, ys)]

    def code(self, x, y) -> int:
        return int(self.surf[(int(y) % 4096) >> 3, (int(x) % 4096) >> 3])

    def waypoint(self, i: int) -> tuple:
        x, y, h, _sp, _hw, _fl = self.path[i % len(self.path)]
        return x, y, h

    def nearest_wp(self, x, y) -> int:
        d = [((px - x + 2048) % 4096 - 2048) ** 2 + ((py - y + 2048) % 4096 - 2048) ** 2
             for px, py, *_ in self.path]
        return int(np.argmin(d))

    def off_centre(self, x, y) -> float:
        """How far (x, y) is from the centre line (the path's chords), texels."""
        n = len(self.path)
        i = self.nearest_wp(x, y)
        best = 1e9
        for k in (i - 1, i):
            ax, ay, *_ = self.path[k % n]
            bx, by, *_ = self.path[(k + 1) % n]
            ux, uy = ((bx - ax + 2048) % 4096) - 2048, ((by - ay + 2048) % 4096) - 2048
            px, py = ((x - ax + 2048) % 4096) - 2048, ((y - ay + 2048) % 4096) - 2048
            t = max(0.0, min(1.0, (px * ux + py * uy) / float(ux * ux + uy * uy)))
            best = min(best, math.hypot(px - t * ux, py - t * uy))
        return best

    def cone_rgb(self) -> set:
        """The colours (8-bit RGB) a cone tile has that the plain tile has not."""
        cone_ids = [i for i in range(256) if self.flags[i] == S_CONE and (self.map == i).any()]
        plain_px = set(int(p) for p in self.tiles[self.plain])
        out = set()
        for i in cone_ids:
            for p in self.tiles[i]:
                if int(p) not in plain_px:
                    out.add(D.rgb555(self.pal[int(p) - 48]))
        return out


def map_word(col: int, row: int) -> int:
    """A map cell's word in VRAM: the Mode 7 map is 128 x 128, the world's
    cell (col, row) at ((row & 127) * 128 + (col & 127)) — fgt_stream.asm."""
    return (row & 127) * 128 + (col & 127)


class Race:
    """A race under way on an event, the player's car ours to place.

        with Race(event=6) as r:
            r.green()
            r.put(x, y, heading)
    """

    def __init__(self, event: int = 6, model: int | None = None, parts: int = 0,
                 park: bool = True, battery="virgin", hard: bool | None = None):
        self.event, self.model, self.parts, self.park = event, model, parts, park
        self.battery, self.hard = battery, hard
        self.layout = CAT.EVENTS[event][1]

    def __enter__(self):
        import builds
        self.s = D.Session(battery=self.battery).__enter__()
        self.m, self.g = self.s.m, self.s.g
        g = self.g
        g.boot_to_home()
        g.poke_career(model=builds.CLASS_CAR[self.event] if self.model is None else self.model,
                      parts=self.parts, prog=11)
        if self.hard is not None:
            g.set_options(hard=self.hard)
        g.enter_event(self.event)
        self.floor = Floor(self.layout)
        self.cars_at = g.sym("US_CARS", "race")["start"]
        self.hot = g.sym("ES_FGT_ST_HOT", "race")["start"]
        return self

    def __exit__(self, *exc):
        self.s.__exit__(*exc)

    # ---- state ---------------------------------------------------------------
    def car(self, c: int = 0) -> dict:
        return self.g.cars()[c]

    def words(self, name: str) -> list:
        s = self.g.sym(name, "race")
        raw = self.m.read_bytes(W, s["start"], s["size"])
        return list(struct.unpack(f"<{len(raw) // 2}H", raw))

    def word(self, name: str) -> int:
        return self.words(name)[0]

    def window(self) -> tuple:
        """The stream window's centre, in tiles (ST_LAST_TX, ST_LAST_TY)."""
        return self.m.read_u16(W, self.hot + 4), self.m.read_u16(W, self.hot + 6)

    def in_window(self, col: int, row: int, margin: int = 0) -> bool:
        # (the window the picture holds and the list was last looked at
        # against: map_errors)
        tx, ty = getattr(self, "prev_window", None) or self.window()
        n = STREAM_WIN - margin
        return ((col - tx + n) & 511) < 2 * n and ((row - ty + n) & 511) < 2 * n

    def cell(self, col: int, row: int) -> int:
        """The tile id the picture has at a map cell: the map word's byte in
        VRAM (meaningful while the cell is in the stream window)."""
        return self.m.read_bytes(V, map_word(col, row) * 2, 1)[0]

    def vram_map(self) -> np.ndarray:
        """The whole 128 x 128 Mode 7 map as VRAM holds it (the low bytes)."""
        raw = self.m.read_bytes(V, 0, 128 * 128 * 2)
        return np.frombuffer(raw, dtype=np.uint8)[0::2].reshape(128, 128)

    def knocked(self) -> list:
        """The list's cells, (col, row)."""
        key, tx, ty = self.words("US_CNKEY"), self.words("US_CNTX"), self.words("US_CNTY")
        return [(tx[i], ty[i]) for i in range(len(key)) if key[i] != 0xFFFF]

    def pending(self) -> set:
        """Map words with a poke still to be written (queued, or handed to the
        next VBlank)."""
        qa, qh, qn = self.words("US_CNQA"), self.word("US_CNQH") // 2, self.word("US_CNQN")
        out = {qa[(qh + i) % len(qa)] for i in range(qn)}
        na, nn = self.words("US_CNNA"), self.word("US_CNNN") // 2
        out |= {na[i] for i in range(nn)}
        return out

    def map_errors(self) -> list:
        """(audit-1 F1, F3) EVERY cell of the 128 x 128 stream window — no rim
        left out — whose map byte in VRAM is neither the world's tile (the
        layout's map in ROM) nor, for a cell on the cones' list, the plain
        tile; a cell with a poke still to be written is excused. [(col, row,
        got, want)]. The picture and the kernel agree exactly when this is
        empty."""
        f = self.floor
        # the window the PICTURE holds: a frame read after the scene's frame
        # (the race tick, then the streamer's own tick) and before its VBlank
        # has the slices staged for the window's new centre not yet in VRAM —
        # the map is still the window as it was before this frame (step()
        # keeps it); the list was looked at against that same window
        tx, ty = getattr(self, "prev_window", None) or self.window()
        n = STREAM_WIN
        cc = (tx + np.arange(-n, n)) & 511
        rr = (ty + np.arange(-n, n)) & 511
        want = f.map[np.ix_(rr, cc)].copy()
        got = self.vram_map()[np.ix_(rr & 127, cc & 127)]
        for (c, rw) in self.knocked():
            i, j = (rw - ty + n) & 511, (c - tx + n) & 511
            if i < 2 * n and j < 2 * n:
                want[i, j] = f.plain
        pend = self.pending()
        bad = [(int(cc[j]), int(rr[i]), int(got[i, j]), int(want[i, j])) for i, j in np.argwhere(want != got)
               if map_word(int(cc[j]), int(rr[i])) not in pend]
        # (audit p2 A2-1, measured in phase 3a) on the frame after a PAL frame
        # that ran two race ticks, the held window's outermost CORNER cell can
        # be the one the streamer has not written yet (fgt_stream.asm under
        # FGTS_ONE; its stated slack: the window reaches past the farthest
        # texel shown). Measured on RUNWAY 27, PAL: two such cells in 2,962
        # frames, each at a corner, (-64, +63) and (+63, -64), each gone from
        # the window the next frame. Excused ONLY there and then, and only if
        # the camera cannot see it (fgt_drive.visible_tiles, the projection of
        # every screen pixel of the floor): a stale tile the player could see
        # is still an error.
        if getattr(self, "dt_before", 1) == 2 and bad:
            corner = [e for e in bad if ((e[0] - tx) & 511, (e[1] - ty) & 511) in CORNERS]
            if corner:
                seen = D.visible_tiles(D.camera(self.s))
                shown = [e for e in corner if (e[0], e[1]) in seen]
                assert not shown, f"a stale corner cell of the stream window is in view: {shown}"
                self.corner_excused = getattr(self, "corner_excused", 0) + len(corner)
                bad = [e for e in bad if e not in corner]
        return bad

    # ---- the pad and the car ---------------------------------------------------
    def green(self):
        for _ in range(900):
            if self.g.race("US_PHASE") == 1:
                break
            self.m.advance(1)
        else:
            raise AssertionError("the race never went green")
        if self.park:
            FS.park_rivals(self.m, self.g)
        self.m.advance(150)                 # (the green lights leave the picture)

    def set(self, c: int = 0, **fields):
        for k, v in fields.items():
            f = play.FIELDS.index(k)
            self.m.write_bytes(W, self.cars_at + f * play.STRIDE + c * 2, struct.pack("<H", int(v) & 0xFFFF))

    def put(self, x, y, heading256, speed: int = 0, wp: int | None = None):
        """The player's car at (x, y) texels, facing `heading256` (0 north,
        clockwise, 256 a turn), at `speed` (8.8 texels a tick), its last
        waypoint the one before the nearest (so the next it must reach is at
        hand), nothing counted against it."""
        h = int(round(heading256 * 256)) & 0xFFFF
        if wp is None:
            wp = (self.floor.nearest_wp(x, y) - 1) % len(self.floor.path)
        self.set(0, X=x, Y=y, OX=x, OY=y, FX=0, FY=0, H=h, VD=h, SPD=speed, SPF=0,
                 TURN=0, WP=wp, LOST=0, STUCK=0, HIT=1)

    def _frame(self, pad: dict):
        """One frame; keeps the race ticks of this frame and the one before
        (map_errors: a PAL frame that ran two)."""
        t = self.g.race("US_TICKS")
        self.m.advance(1, pad1=pad)
        self.dt_before = getattr(self, "dt_last", 1)
        self.dt_last = (self.g.race("US_TICKS") - t) & 0xFFFF

    def step(self, n: int = 1, **pad):
        if n > 2:
            self.m.advance(n - 2, pad1=pad)
        if n > 1:
            self._frame(pad)
        self.prev_window = self.window()            # (map_errors: the window the picture still holds)
        self._frame(pad)

    def settle(self, max_frames: int = 400):
        """Stand still until the stream window has caught the camera up and
        nothing is left to poke."""
        cam = self.hot
        for _ in range(max_frames):
            self.m.advance(1)
            ctx, cty = self.m.read_u16(W, cam + 0), self.m.read_u16(W, cam + 2)
            if (ctx, cty) == self.window() and not self.pending() and self.car()["SPD"] == 0:
                self.m.advance(2)
                self.prev_window = self.window()    # (the picture holds it now: map_errors)
                return
        raise AssertionError("the stream window never settled")

    def sync(self) -> int:
        """Stand until the frame after one that ran two race ticks. A PAL
        console runs a sixth tick in every fifth frame (design.md §4), so two
        runs compared frame by frame must start on the same frame of the
        five; on NTSC no frame has two and this returns after six. Returns
        the ticks the last frame ran (2 on PAL, 1 on NTSC)."""
        t = self.g.race("US_TICKS")
        d = 0
        for _ in range(6):
            self.m.advance(1)
            t2 = self.g.race("US_TICKS")
            d, t = (t2 - t) & 0xFFFF, t2
            if d == 2:
                break
        return d

    def drive(self, state: dict, frames: int, on_frame=None, lat: float = 0.0):
        """The sweep's waypoint driver (tools/fgt/field_sweep.py pad_for) for
        `frames` frames; `on_frame(f, car)` after each. Returns the frames run."""
        path = self.floor.path
        for f in range(frames):
            cars = self.g.cars()
            pad, _ = FS.pad_for(self.g, cars, path, state)
            self.prev_window = self.window()
            self._frame(pad)
            if on_frame and on_frame(f, self.car()):
                return f + 1
        return frames


def heading_to(dx: float, dy: float) -> float:
    """The heading (0 north, clockwise, 256 a turn) that travels (dx, dy)."""
    return (math.degrees(math.atan2(dx, -dy)) % 360.0) * 256.0 / 360.0


def driver_state(driver: str = "late") -> dict:
    return {"driver": driver, "side": 0, "hold": 0, "flip": 0}


def toward(floor: Floor, car: dict, wp: int, speed: int = 400, lat: float = 0.0) -> dict:
    """The pad that steers `car` straight at waypoint `wp` (`lat` texels to
    the right of travel there) and holds it near `speed` (8.8 texels a tick):
    a careful driver finding the course again."""
    x, y, h, *_ = floor.path[wp % len(floor.path)]
    th = h * 2 * math.pi / 256
    x, y = x + math.cos(th) * lat, y + math.sin(th) * lat
    dx = ((x - car["X"] + 2048) % 4096) - 2048
    dy = ((y - car["Y"] + 2048) % 4096) - 2048
    want = math.degrees(math.atan2(dx, -dy)) % 360.0
    err = ((want - car["H"] / 65536.0 * 360.0 + 180.0) % 360.0) - 180.0
    pad = {}
    if err > 1.5:
        pad["right"] = True
    elif err < -1.5:
        pad["left"] = True
    if car["SPD"] > speed + 60:
        pad["y"] = True
    elif car["SPD"] < speed:
        pad["b"] = True
    return pad
