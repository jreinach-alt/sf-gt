#!/usr/bin/env python3
"""play.py — SUPERFORGE GT: a scripted career, driven on the lockstep Machine.

The game played through its pad: start a new career, buy a car, optionally
fit parts, enter an event and DRIVE it — an autopilot that reads the player
car's position and heading from work RAM and the track's racing line from the
build's own path file, and steers with left / right / B / Y like a person
would. It exists so a whole race can be run in a test (laps, places, prize
money, the save) and so screenshots can be taken from inside real play.

    play.py [--out DIR] [--car N] [--parts 9,12] [--event N]
            [--shots 300,900,...] [--max-frames N] [--no-drive]

Prints one line per lap and the result. Importable: Career(m) gives the same
steps to a test.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "vendor"))
from machine import Machine, MemoryType  # noqa: E402

BUILD_NAME = os.environ.get("FGT_BUILD", "forge_gt")     # or forge_gt_msu1 (tests/fgt_drive.py)
ROM = ROOT / "build" / f"{BUILD_NAME}.sfc"
ASSETS = ROOT / "build" / "assets" / "fgt"
W = MemoryType.SnesWorkRam
N_CARS = 6
STRIDE = N_CARS * 2
# forge_gt.inc's car field order
FIELDS = ["X", "Y", "FX", "FY", "OX", "OY", "H", "VD", "SPD", "SPF", "MODEL",
          "PAINT", "CTL", "WP", "LAP", "SURF", "ACCROW", "GRIPROW", "STEERROW",
          "VMAX", "BRAKE", "AISPD", "PLACE", "TURN", "STUCK", "LOST", "PROG", "AITOP",
          # a follower's (the rivals follow baked lines: fgt_lines.asm)
          "ST", "SF", "LN", "HOME", "LAT", "MP", "MK", "ML0", "MHA", "TGT", "CELL",
          "QX", "QY", "QDX", "QDY", "NX", "NY", "NDX", "NDY", "HH", "HD", "PASS", "HIT", "D16",
          "TGTE", "MFROM", "DD0", "DDD", "FOL", "PX0", "PY0", "PX1", "PY1", "TAN",
          "HELD", "LET", "PCAR", "PACC", "ABRT", "PGAP",
          # int9: a rival's pace scale on dirt, a follower's line's surface
          "AISPDD", "LSURF"]
SV_CREDITS, SV_CAR, SV_PROG, SV_CARS, SV_BEST = 4, 8, 9, 12, 36
SV_FINAL = 66            # each garage car's final drive, two bits a slot (forge_gt.inc)
SV_NAME, SV_OPT, SV_LAST, SV_SIZE = 48, 51, 53, 72
OPT_MPH, OPT_MANUAL, OPT_HARD = 1, 2, 4
MP_HOME, MP_FILE, MP_NAME, MP_OPTIONS = 0, 6, 7, 8
HOME_OPTIONS, HOME_SAVE = 4, 5          # rows of the HOME list


def load_map():
    return json.loads((ROOT / "build" / BUILD_NAME.replace("forge_gt", "fgt") / "symbol_map.json").read_text())


def branch_b(rec) -> int:
    """a path record's branch offset (int9): through a Y split the waypoint
    stays on the centre line, in the island, and its flags byte's bits 1..7
    say how far either side of it the branches run (0 off a split)."""
    return rec[5] >> 1


def aim(path, i, c, lat=0.0, side=None) -> tuple:
    """The point a driver steers at for waypoint i (wrapped) and car c (its
    X, Y), `lat` texels to the right of travel: the waypoint — or, through a
    Y split, the same point on a branch (`side` -1 left, +1 right; by default
    the side of the centre line the car is on, + when on it: the race's own
    rule for its rescue and its drive home, fgt_race.asm fgtr_wp_pt_far)."""
    x, y, h, _sp, _hw, fl = path[i % len(path)]
    th = h * 2 * math.pi / 256
    rx, ry = math.cos(th), math.sin(th)
    b = fl >> 1
    if b:
        if side is None:
            dx = ((c["X"] - x + 2048) % 4096) - 2048
            dy = ((c["Y"] - y + 2048) % 4096) - 2048
            side = 1 if dx * rx + dy * ry >= 0 else -1
        lat += side * b
    return x + rx * lat, y + ry * lat


class Career:
    """The game, driven through pad 1. Every wait is in emulated frames."""

    def __init__(self, m: Machine, verbose=False):
        self.m = m
        self.map = load_map()
        self.verbose = verbose

    # ---- reading state (addresses from the emitted map, never a literal) ---
    def sym(self, name, scene=None):
        pool = self.map["scenes"][scene]["placements"] if scene else self.map["globals"]
        return next(p for p in pool if p["sym"] == name)

    def g8(self, name):
        return self.m.read_bytes(W, self.sym(name)["start"], 1)[0]

    def sav(self):
        s = self.sym("US_SAV")
        return self.m.read_bytes(W, s["start"], s["size"])

    def credits(self):
        b = self.sav()[SV_CREDITS:SV_CREDITS + 4]
        return int("".join(f"{x:02x}" for x in reversed(b)))

    def cars(self):
        s = self.sym("US_CARS", "race")
        raw = self.m.read_bytes(W, s["start"], s["size"])
        words = struct.unpack(f"<{len(raw) // 2}H", raw)
        fields = FIELDS[:len(words) // N_CARS]      # (a ROM before the followers' fields)
        return [{f: words[i * N_CARS + c] for i, f in enumerate(fields)}
                for c in range(N_CARS)]

    def accrow(self, off: int) -> list:
        """The acceleration row at offset `off` of US_ACCROW (a car's
        CF_ACCROW: the 32 words the race's arm built for it, int9)."""
        return list(struct.unpack("<32H", self.m.read_bytes(W, self.sym("US_ACCROW", "race")["start"] + off, 64)))

    def race(self, name):
        return self.m.read_u16(W, self.sym(name, "race")["start"])

    def scene(self):
        return self.m.read_bytes(W, self.sym("ES_SM_CTL")["start"], 1)[0]

    # ---- a test aid: write the career, as a save file would ----------------
    def poke_career(self, credits=None, model=None, parts=0, prog=None, final=None):
        """Overwrite parts of the save block in work RAM (the menu must be
        showing): credits, the car in garage slot 0 with a parts mask (and
        its final drive: 0 STANDARD, 1 SHORT, 2 LONG — SV_FINAL), the newest
        event unlocked. Then nudge the cursor so the page redraws."""
        s = self.sym("US_SAV")
        b = bytearray(self.sav())
        if credits is not None:
            d = f"{credits:08d}"
            b[SV_CREDITS:SV_CREDITS + 4] = bytes(
                int(d[i:i + 2], 16) for i in (6, 4, 2, 0))
        if model is not None:
            b[SV_CARS:SV_CARS + 6] = bytes(
                [model, 255, parts & 255, (parts >> 8) & 255, (parts >> 16) & 255, 0])
            b[SV_CAR] = 0
            b[SV_FINAL] = (b[SV_FINAL] & ~3) | (final or 0)
        if prog is not None:
            b[SV_PROG] = prog
        self.m.write_bytes(W, s["start"], bytes(b))
        self.tap("down")
        self.tap("up")

    # ---- the pad -----------------------------------------------------------
    def tap(self, button, settle=10):
        self.m.advance(2, pad1={button: True})
        self.m.advance(settle)

    def wait_scene(self, sid, max_frames=600, settle=40):
        """Until scene `sid` is current, then `settle` frames (the fade in).
        The scene byte is the new scene's from the frame its enter starts.
        A menu entered while an audio bank reloads shows the LOADING card
        for ~60-90 frames (scenes/menu.asm mn_card_arm; the menu scene is
        running, phase 0, under it): if the transition (the switch, phase 2,
        or its fade-in, 3) or the card (US_MCARD, then the page's blanked
        load, US_MRELOAD) is still running after `settle`, wait for the
        page to be up and settle again. (A PAL hold is shorter in frames, so a `settle` of 40 can end
        inside the fade-in, where the menu reads no keys.) Only the menu
        (scene 1) is held so; every other wait (the race's enter takes ~6
        frames, past a short `settle`) keeps the timing it always had."""
        ph = self.sym("ES_SM_CTL")["start"] + 2

        try:
            card = self.sym("US_MCARD")["start"]
        except StopIteration:               # (a build before the card)
            card = None

        def held():
            if self.m.read_bytes(W, ph, 1)[0] != 0:
                return True
            return sid == 1 and card is not None and (
                self.m.read_bytes(W, card, 1)[0] != 0
                or self.m.read_bytes(W, self.sym("US_MRELOAD", "menu")["start"], 1)[0] != 0)
        for _ in range(max_frames):
            if self.scene() == sid:
                self.m.advance(settle)      # the fade in
                if sid == 1 and held():
                    for _ in range(max_frames):
                        self.m.advance(1)
                        if not held():
                            break
                    self.m.advance(settle)
                return
            self.m.advance(1)
        raise AssertionError(f"scene {sid} never arrived")

    # ---- the front end -----------------------------------------------------
    def intro_frame(self):
        """The power-on intro's frame (fgt_intro.asm IN_F); FGIN_FRAMES once
        the title has settled."""
        return int.from_bytes(self.m.read_bytes(W, self.sym("ES_FGT_TIN", "title")["start"], 2), "little")

    def intro_frames(self):
        """FGIN_FRAMES, from the generated include the ROM was built with."""
        for line in (ASSETS / "fgt_intro.inc").read_text().splitlines():
            if line.startswith("FGIN_FRAMES"):
                return int(line.split("=")[1].split(";")[0])
        raise AssertionError("FGIN_FRAMES not in fgt_intro.inc")

    def pass_intro(self, at=4):
        """Power-on, then START `at` frames in: the intro skipped, the title
        settled as it opened before the intro existed (PRESS START from the
        top of its blink, the effects from their first frame). Returns with
        the settle frame shown; if the intro is already over by then, only
        the `at` frames pass."""
        self.m.advance(at)
        if self.scene() == 0 and self.intro_frame() == self.intro_frames():
            return                          # (already over: nothing to skip)
        for _ in range(60):                 # the title's ticks running (before
            n = self.intro_frame()          # its enter, work RAM is noise)
            if self.scene() == 0 and 8 <= n < self.intro_frames():
                break
            self.m.advance(1)
        self.m.advance(2, pad1={"start": True})
        self.m.advance(1)
        assert self.scene() == 0 and self.intro_frame() == self.intro_frames(), \
            "START did not skip the intro"

    def boot_to_home(self, slot=0, name=None):
        """Title -> DRIVERS -> the career in `slot` (0..2) -> HOME. An empty
        slot starts a new career: `name` (three letters; AAA if not given)
        is entered on the NEW DRIVER page."""
        self.pass_intro(at=60)
        self.m.advance(28)
        self.tap("start")
        self.wait_scene(1)
        self.pick_driver(slot, name)

    def pick_driver(self, slot=0, name=None):
        """From DRIVERS with the cursor on the first slot."""
        assert self.g8("US_PAGE") == MP_FILE, "not on the DRIVERS page"
        for _ in range(slot):
            self.tap("down")
        self.tap("a", settle=20)
        if self.g8("US_PAGE") == MP_NAME:
            # the era's entry screen: up / down turn the letter, right moves on
            for i, ch in enumerate(name or ""):
                steps = (ord(ch) - ord("A")) % 26
                for _ in range(steps if steps <= 13 else 26 - steps):
                    self.tap("up" if steps <= 13 else "down", settle=4)
                if i < 2:
                    self.tap("right", settle=6)
            self.tap("start", settle=20)
        assert self.g8("US_PAGE") == MP_HOME, "the career did not open on HOME"

    def set_options(self, mph=None, manual=None, hard=None, last=None):
        """Write the career's options as the OPTIONS page would have (the
        block in work RAM; the menu must be showing); `last`: the place of
        the last race run (SV_LAST: the next grid's slot)."""
        s = self.sym("US_SAV")
        b = bytearray(self.sav())
        if last is not None:
            b[SV_LAST] = last
        for flag, want in ((OPT_MPH, mph), (OPT_MANUAL, manual), (OPT_HARD, hard)):
            if want is not None:
                b[SV_OPT] = (b[SV_OPT] & ~flag) | (flag if want else 0)
        self.m.write_bytes(W, s["start"], bytes(b))

    def home_pick(self, row):
        """From HOME with the cursor on RACE: choose a row and settle."""
        for _ in range(row):
            self.tap("down")
        self.tap("a", settle=70)            # a page on another backdrop reloads

    def buy_car(self, model):
        self.home_pick(2)                   # DEALER
        for _ in range(model):
            self.tap("down")
        self.tap("a", settle=30)            # back on HOME, cursor on RACE

    def shop_row(self, part):
        """The tune shop's row of `part` for the current car: its class's
        list (gen_game_data.shop_rows), class C's with no car."""
        import gen_game_data as cat
        b = self.sav()
        slot = b[SV_CAR]
        model = b[SV_CARS + 6 * slot] if slot < 4 else 255
        cls = cat.CARS[model][1] if model < len(cat.CARS) else cat.CLASSES[0]
        return cat.shop_rows(cls).index(part)

    def buy_part(self, part):
        self.home_pick(3)                   # TUNE SHOP
        row = self.shop_row(part)
        for _ in range(row):
            self.tap("down")
        self.tap("a", settle=20)
        self.tap("b", settle=70)            # HOME

    def enter_event(self, event, settle=40):
        self.home_pick(0)                   # RACE -> EVENTS
        for _ in range(event):
            self.tap("down")
        self.tap("a")
        self.wait_scene(2, settle=settle)

    # ---- the race ----------------------------------------------------------
    def load_path(self, track):
        raw = (ASSETS / f"fgt_track{track}_path.bin").read_bytes()
        return [struct.unpack_from("<HHBBBB", raw, i) for i in range(0, len(raw), 8)]

    def drive(self, max_frames=30000, shots=(), outdir=None, on_frame=None,
              pace=1.0, unstick=0):
        """Drive the player's car until the race leaves for the results.
        Returns (place, frames, lap_frames). `unstick`: after that many
        frames racing without reaching a new waypoint, aim at the next
        waypoint instead of three on until one is reached — aiming three on,
        this pure-pursuit driver drives head-on into a wall of RED MESA's
        walled Narrows (int6) at waypoint 94 and stays there (int9: on the
        pre-int9 ROM too, for ~50 s a lap; a SELECT rescue puts it back on
        waypoint 94, facing the same wall)."""
        track = self.g8("US_TRACK")
        path = self.load_path(track)
        n = len(path)
        laps_seen, lap_frames, last = 0, [], 0
        # the 60 fps witness: US_TICKS must advance once a frame, and
        # US_LOAD_V is the scanline the main loop finished the frame's work on
        t_ticks = self.sym("US_FRAMES", "race")["start"]
        t_load = self.sym("US_LOAD_V")["start"]
        self.dropped, self.worst_v, self.load_hist = 0, 0, {}
        pal = self.m.read_u16(W, self.sym("ES_RGN_PAL")["start"])
        lines = self.lines = 312 if pal else 262
        prev_ticks = None
        # (int9) the waypoints on dirt (surface 7), from the floor the ROM includes
        world = (ASSETS / f"fgt_track{track}_map.bin").read_bytes()
        surf = (ASSETS / "fgt_surfaces.bin").read_bytes()[track * 256:(track + 1) * 256]
        dirt = [surf[world[((r[1] % 4096) >> 3) * 512 + ((r[0] % 4096) >> 3)]] == 7 for r in path]
        shots = sorted(shots)
        pad = {}
        last_wp, since_wp = None, 0
        for f in range(max_frames):
            if self.scene() != 2:
                break
            phase = self.race("US_PHASE")
            c = self.cars()[0]
            if phase == 1:
                since_wp = since_wp + 1 if c["WP"] == last_wp else 0
                last_wp = c["WP"]
                # pure pursuit: aim two waypoints on, like the rivals do
                # (int9: two on dirt — three cut the Narrows' inside wall at
                # the dirt's pace, and the car was pinned there)
                ahead = 1 if unstick and since_wp >= unstick else (2 if c["SURF"] == 7 else 3)
                tx, ty = aim(path, c["WP"] + ahead, c)
                dx = ((tx - c["X"] + 2048) % 4096) - 2048
                dy = ((ty - c["Y"] + 2048) % 4096) - 2048
                want = math.degrees(math.atan2(dx, -dy)) % 360.0
                # (int9) on dirt the nose leads the tyres by up to 10 degrees
                # under steering alone: aim the direction of travel there, or
                # the pursuit drives the car into the Narrows' walls (a stock
                # BISON V8 was pinned there in its third lap, aiming the nose)
                have = (c["VD"] if c["SURF"] == 7 else c["H"]) / 65536.0 * 360.0
                err = ((want - have + 180.0) % 360.0) - 180.0
                pad = {}
                if err > 2.0:
                    pad["right"] = True
                elif err < -2.0:
                    pad["left"] = True
                # the line's advised speed is for the reference grip; a car
                # with more or less takes it in proportion, as the rivals do
                # (int9: on dirt by its dirt scale, CF_AISPDD)
                w = (c["WP"] + 1) % n
                scale = c.get("AISPDD", c["AISPD"]) if dirt[w] else c["AISPD"]
                advised = path[w][3] * 8 * pace * scale / 128.0     # 8.8
                if c["SPD"] > advised + 40:
                    pad["y"] = True
                elif c["SPD"] < advised:
                    pad["b"] = True
                if c["LAP"] > laps_seen:
                    if laps_seen:
                        lap_frames.append(f - last)
                        if self.verbose:
                            print(f"  lap {laps_seen}: {(f - last) / 60.0:.2f} s")
                    laps_seen, last = c["LAP"], f
            else:
                pad = {}
            if on_frame:
                on_frame(f, self)
            if shots and f == shots[0] and outdir:
                self.m.screenshot(str(Path(outdir) / f"race_{f:05d}.png"))
                shots.pop(0)
            self.m.advance(1, pad1=pad)
            if self.scene() == 2 and self.race("US_PHASE") <= 2 \
                    and not self.race("US_PAUSE"):
                now = self.m.read_u16(W, t_ticks)
                # (the counter stays 0 while the scene is still loading under
                # forced blank: those are not frames the race ran late)
                if prev_ticks and now != (prev_ticks + 1) & 0xFFFF:
                    self.dropped += 1
                prev_ticks = now
                v = self.m.read_u16(W, t_load)
                # the work starts at the NMI (line 225): lines 225..261 are
                # the frame's first 37, then 0.. follow
                cost = v - 225 if v >= 225 else v + (lines - 225)
                self.worst_v = max(self.worst_v, cost)
                self.load_hist[cost // 26] = self.load_hist.get(cost // 26, 0) + 1
        else:
            raise AssertionError("the race never ended")
        self.lap_frames = lap_frames
        return self.g8("US_RES_PLACE"), f, lap_frames


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--car", type=int, default=0)
    ap.add_argument("--parts", default="")
    ap.add_argument("--event", type=int, default=0)
    ap.add_argument("--shots", default="")
    ap.add_argument("--max-frames", type=int, default=30000)
    ap.add_argument("--pace", type=float, default=1.0)
    ap.add_argument("--credits", type=int, help="(test aid) not implemented: "
                    "the career's money is earned")
    a = ap.parse_args()
    home = Path(os.environ.get("SF_MESEN_HOME", "/tmp/mesen_home"))
    for srm in home.glob("**/forge_gt.srm"):
        srm.unlink()
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
    print("rom md5", hashlib.md5(ROM.read_bytes()).hexdigest())
    with Machine(str(ROM)) as m:
        g = Career(m, verbose=True)
        g.boot_to_home()
        g.buy_car(a.car)
        print("credits after the car:", g.credits())
        for p in [int(x) for x in a.parts.split(",") if x]:
            g.buy_part(p)
            print(f"credits after part {p}:", g.credits())
        if a.out:
            m.screenshot(str(a.out / "home.png"))
        g.enter_event(a.event)
        place, frames, laps = g.drive(
            max_frames=a.max_frames, outdir=a.out, pace=a.pace,
            shots=[int(x) for x in a.shots.split(",") if x])
        g.wait_scene(1)
        if a.out:
            m.screenshot(str(a.out / "results.png"))
        print(f"finished place {place} after {frames / 60.0:.1f} s; "
              f"credits now {g.credits()}; progress {g.sav()[SV_PROG]}")
        print(f"60 fps witness: {g.dropped} dropped tick(s); busiest frame "
              f"used {g.worst_v} of {g.lines} lines ({g.worst_v * 100 // g.lines} %)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
