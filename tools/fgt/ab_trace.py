#!/usr/bin/env python3
"""ab_trace.py — two builds of forge_gt, the same input, every frame compared.

A behaviour-identity check for a change that must not change behaviour (the
ROM0 relief moved code to a second bank; its A/B and audit-1's were run this
way). One build is DRIVEN — the game played through `play.Career`'s helpers,
whose choices depend on the game's state — and every frame's input and every
memory poke is logged; the log is then REPLAYED on the other build, so both
see exactly the same pads on exactly the same frames. After every frame each
run stores work RAM, VRAM, CGRAM, OAM, the audio CPU's RAM and the DSP's
registers (as zlib(xor(previous, current))), and `compare` / `explain` read
the two traces frame by frame.

    python3 tools/fgt/ab_trace.py freeze DIR             # copy build/ outputs
    python3 tools/fgt/ab_trace.py record NEW script.json new.bin
    python3 tools/fgt/ab_trace.py record_race NEW EVENT script.json new.bin   # one whole race
    python3 tools/fgt/ab_trace.py replay BASE script.json base.bin
    python3 tools/fgt/ab_trace.py compare base.bin new.bin
    python3 tools/fgt/ab_trace.py explain base.bin new.bin NEW

A DIR / NEW / BASE is a frozen copy of one build (`freeze` makes it:
forge_gt.sfc, assets/, symbol_map.json, engine_state_globals.inc) — freeze
each build before running anything, so a rebuild cannot change it under the
run. One emulator process at a time.

The script (two power-ons; the emulator keeps a battery per ROM, so both runs
start from the same written pattern):
  boot 1: the intro 150 frames then START; three presses of the title code
          then a miss; DRIVERS, a new career "AUD" (the save block poked as
          frame_scan.py does); ROOKIE CUP 1 cut to one lap at the green, a
          pause held 40 frames and a SELECT rescue, driven to the flag;
          RESULTS; the same race again (the arms on dirty state) to the flag;
          RESULTS. The battery is captured.
  boot 2: a power-on with boot 1's battery: the whole intro, the title 150
          frames, START, DRIVERS -> the saved career -> ROOKIE CUP 1, 600
          frames.
  boot 3: the ending: a new career "END" with every event open, the GRAND
          FINAL forced home from the green in first place (the ending
          tests' way: the lap counts written), RESULTS, CONTINUE, and the
          ending played out (card, podium, roll) to HOME, then 120 frames.

What to expect when only code ADDRESSES changed: CGRAM and OAM equal on every
frame; VRAM equal but on forced-blank upload frames (an upload reached a few
bytes less far when the frame was parked), equal again the next frame; work
RAM differing in the stack page, in cells that hold code or table addresses,
and in scratch sampled mid-routine on frames that run under forced blank.
`explain` names each cell from the symbol map so that can be checked cell by
cell, not assumed.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import struct
import sys
import zlib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "vendor"))
import play  # noqa: E402
from field_design import CLASS_CAR  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402
import numpy as np  # noqa: E402  (after the core preload: numpy first segfaults it)

W, V, C, O, SR = (MemoryType.SnesWorkRam, MemoryType.SnesVideoRam, MemoryType.SnesCgRam,
                  MemoryType.SnesSpriteRam, MemoryType.SnesSaveRam)
A, DSP = MemoryType.SpcRam, MemoryType.SpcDspRegisters
REGIONS = (("wram", W), ("vram", V), ("cgram", C), ("oam", O), ("aram", A), ("dsp", DSP))
SIZES = (131072, 65536, 512, 544, 65536, 128)
NAMES = ("wram", "vram", "cgram", "oam", "aram", "dsp")
HDR = "<I%dI" % len(REGIONS)
SCENES = {0: "title", 1: "menu", 2: "race"}


# --------------------------------------------------------------------------
# the trace
# --------------------------------------------------------------------------
class Tracer:
    """The Machine surface play.Career uses, logging each op and each frame."""

    def __init__(self, m, out, ops, recording, max_frames=None):
        self.m, self.out, self.ops, self.rec = m, out, ops, recording
        self.prev = {k: np.zeros(m.get_memory_size(t), np.uint8) for k, t in REGIONS}
        self.frame = 0
        self.max_frames = max_frames

    def capture(self):
        parts = []
        for k, t in REGIONS:
            cur = np.frombuffer(self.m.read_region(t), np.uint8)
            parts.append(zlib.compress((cur ^ self.prev[k]).tobytes(), 1))
            self.prev[k] = cur.copy()
        self.out.write(struct.pack(HDR, self.frame, *(len(p) for p in parts)) + b"".join(parts))
        self.frame += 1

    def advance(self, frames=1, pad1=None, pad2=None):
        for _ in range(frames):
            if self.rec:
                self.ops.append(["adv", sorted(k for k, v in (pad1 or {}).items() if v)])
            self.m.advance(1, pad1=pad1, pad2=pad2)
            self.capture()
        return self

    def write_bytes(self, mt, addr, data):
        if self.rec:
            self.ops.append(["wr", int(mt), addr, bytes(data).hex()])
        self.m.write_bytes(mt, addr, data)

    def __getattr__(self, n):
        return getattr(self.m, n)


def frames(path):
    """(frame number, [wram, vram, cgram, oam]) for every frame of a trace."""
    with open(path, "rb") as f:
        prev = [np.zeros(s, np.uint8) for s in SIZES]
        while True:
            hdr = f.read(struct.calcsize(HDR))
            if not hdr:
                return
            fr, *lens = struct.unpack(HDR, hdr)
            if fr == 0:
                prev = [np.zeros(s, np.uint8) for s in SIZES]
            cur = [prev[i] ^ np.frombuffer(zlib.decompress(f.read(n)), np.uint8)
                   for i, n in enumerate(lens)]
            prev = cur
            yield fr, cur


# --------------------------------------------------------------------------
# the script
# --------------------------------------------------------------------------
def drive_to_flag(g, t, events):
    """play.Career.drive's pure pursuit, to the player's flag (race phase 2),
    with a pause or a rescue at set racing frames."""
    path = g.load_path(g.g8("US_TRACK"))
    n = len(path)
    racing = 0
    for _ in range(40000):
        if g.scene() != 2 or g.race("US_PHASE") >= 2:
            return
        pad = {}
        if g.race("US_PHASE") == 1:
            racing += 1
            c = g.cars()[0]
            tx, ty = play.aim(path, c["WP"] + 3, c)
            dx = ((tx - c["X"] + 2048) % 4096) - 2048
            dy = ((ty - c["Y"] + 2048) % 4096) - 2048
            want = math.degrees(math.atan2(dx, -dy)) % 360.0
            err = ((want - c["H"] / 65536.0 * 360.0 + 180.0) % 360.0) - 180.0
            if err > 2.0:
                pad["right"] = True
            elif err < -2.0:
                pad["left"] = True
            advised = path[(c["WP"] + 1) % n][3] * 8 * c["AISPD"] / 128.0
            if c["SPD"] > advised + 40:
                pad["y"] = True
            elif c["SPD"] < advised:
                pad["b"] = True
            if events.get(racing) == "pause":
                t.advance(2, pad1={"start": True})
                t.advance(40)
                t.advance(2, pad1={"start": True})
                continue
            if events.get(racing) == "select":
                t.advance(2, pad1={"select": True})
                continue
        t.advance(1, pad1=pad)
    raise AssertionError("no flag")


def leave_race(g, t):
    """From the flag: wait for the menu (RESULTS), then A through to HOME."""
    for _ in range(3000):
        if g.scene() == 1:
            break
        t.advance(1)
    t.advance(120)
    for _ in range(6):
        if g.g8("US_PAGE") == play.MP_HOME:
            break
        g.tap("a", settle=60)
    t.advance(30)


def one_lap_at_green(g, t):
    while g.scene() != 2:
        t.advance(1)
    while g.race("US_PHASE") == 0:
        t.advance(1)
    t.write_bytes(W, g.sym("US_LAPS")["start"], bytes((1,)))


def the_ending(g, t):
    """A GRAND FINAL won, as tests/test_forge_gt_ending.py forces it, and the
    ending played out to HOME."""
    import gen_game_data as CAT
    gf = len(CAT.EVENTS) - 1
    mp = dict(re.findall(r"^(MP_\w+)\s*=\s*(\d+)",
                         (ROOT / "game/forge_gt/scenes/menu.asm").read_text(), re.M))
    mp_end, mp_home = int(mp["MP_END"]), play.MP_HOME
    g.boot_to_home(name="END")
    g.poke_career(credits=500000, model=7, parts=0, prog=gf)
    g.enter_event(gf, settle=2)
    while g.race("US_PHASE") != 1:
        t.advance(1)
    t.advance(30)
    laps = g.g8("US_LAPS")
    lap0 = g.sym("US_CARS", "race")["start"] + play.FIELDS.index("LAP") * 12
    t.write_bytes(W, lap0, bytes([laps + 1, 0]))            # the player, first
    g.wait_scene(1, max_frames=3000)
    t.advance(40)
    g.tap("a", settle=80)                                   # RESULTS' CONTINUE
    seen = False
    for _ in range(9000):
        page = g.g8("US_PAGE")
        seen |= page == mp_end
        if seen and page == mp_home:
            break
        t.advance(1)
    assert seen and g.g8("US_PAGE") == mp_home, "the ending did not play to HOME"
    t.advance(120)


def use(frozen: Path):
    play.ROM = frozen / "forge_gt.sfc"
    play.ASSETS = frozen / "assets"
    play.load_map = lambda: json.loads((frozen / "symbol_map.json").read_text())


def record(frozen, script_p, trace_p):
    use(Path(frozen))
    ops = {"boot1": [], "boot2": [], "boot3": [], "sram1": None}
    with open(trace_p, "wb") as out:
        with Machine(str(play.ROM)) as m:
            t = Tracer(m, out, ops["boot1"], True)
            t.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
            g = play.Career(t)
            t.advance(150)
            t.advance(2, pad1={"start": True})
            t.advance(30)
            assert g.scene() == 0 and g.intro_frame() == g.intro_frames(), "START did not skip"
            for b in ("left", "up", "down", "x"):
                g.tap(b, settle=12)
            t.advance(60)
            g.tap("start")
            g.wait_scene(1)
            g.pick_driver(0, "AUD")
            g.poke_career(credits=500000, model=CLASS_CAR[0], prog=11)
            g.enter_event(0, settle=1)
            one_lap_at_green(g, t)
            drive_to_flag(g, t, {300: "pause", 700: "select"})
            leave_race(g, t)
            g.enter_event(0, settle=1)
            one_lap_at_green(g, t)
            drive_to_flag(g, t, {})
            leave_race(g, t)
            ops["sram1"] = m.read_region(SR).hex()
            print("boot1 frames", t.frame)
        with Machine(str(play.ROM)) as m:
            t = Tracer(m, out, ops["boot2"], True)
            t.write_bytes(SR, 0, bytes.fromhex(ops["sram1"]))
            g = play.Career(t)
            nf = g.intro_frames()
            for _ in range(nf + 400):
                if g.scene() == 0 and g.intro_frame() == nf:
                    break
                t.advance(1)
            t.advance(150)
            g.tap("start")
            g.wait_scene(1)
            g.pick_driver(0)
            g.enter_event(0, settle=1)
            t.advance(600)
            print("boot2 frames", t.frame)
        with Machine(str(play.ROM)) as m:
            t = Tracer(m, out, ops["boot3"], True)
            t.write_bytes(SR, 0, bytes((i * 89 + 7) & 255 for i in range(m.get_memory_size(SR))))
            g = play.Career(t)
            the_ending(g, t)
            print("boot3 frames", t.frame)
    Path(script_p).write_text(json.dumps(ops))


def record_race(frozen, event, script_p, trace_p):
    """(phase 3a, audit p2 T1) one boot: a new career in the event's class car
    and the WHOLE race of `event` (every lap), a pause and a SELECT rescue on
    the way, driven to the flag and home to the menu — the streamer's every
    frame on that layout, for a behaviour-identity check of a streamer change
    (`record_race NEW EVENT script.json new.bin`, then `replay BASE ...`)."""
    use(Path(frozen))
    event = int(event)
    ops = {"boot1": [], "sram1": None}
    with open(trace_p, "wb") as out:
        with Machine(str(play.ROM)) as m:
            t = Tracer(m, out, ops["boot1"], True)
            t.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
            g = play.Career(t)
            g.boot_to_home()
            g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
            g.enter_event(event, settle=1)
            try:
                drive_to_flag(g, t, {300: "pause", 1500: "select"})
                leave_race(g, t)
            except AssertionError as e:          # (a driver that never reaches the flag: the frames so far still compare)
                print("record_race:", e, "- the trace stops here")
            ops["sram1"] = m.read_region(SR).hex()
            print("boot1 frames", t.frame)
    Path(script_p).write_text(json.dumps(ops))


def replay(frozen, script_p, trace_p, max_frames=None):
    """The logged ops, exactly, on another build (`max_frames`: a smoke run)."""
    use(Path(frozen))
    ops = json.loads(Path(script_p).read_text())
    done = 0
    with open(trace_p, "wb") as out:
        for boot in [b for b in ("boot1", "boot2", "boot3") if b in ops]:
            with Machine(str(play.ROM)) as m:
                t = Tracer(m, out, None, False)
                for op in ops[boot]:
                    if max_frames is not None and done + t.frame >= max_frames:
                        break
                    if op[0] == "adv":
                        t.advance(1, pad1={k: True for k in op[1]})
                    else:
                        t.write_bytes(MemoryType(op[1]), op[2], bytes.fromhex(op[3]))
                if boot == "boot1" and max_frames is None:
                    print("boot1 battery equal to the recording's:",
                          m.read_region(SR).hex() == ops["sram1"])
                print(boot, "frames", t.frame)
                done += t.frame
            if max_frames is not None and done >= max_frames:
                return


# --------------------------------------------------------------------------
# reading two traces
# --------------------------------------------------------------------------
def compare(a, b):
    """Per boot: the frames VRAM / CGRAM / OAM differ on, and the work-RAM
    cells that ever differ, as runs with a first sample (frame, a, b)."""
    boot = -1
    diff_frames = defaultdict(list)
    cell_frames = defaultdict(lambda: defaultdict(int))
    samples = defaultdict(dict)
    counts = defaultdict(int)
    for (fa, sa), (fb, sb) in zip(frames(a), frames(b)):
        assert fa == fb, (fa, fb)
        if fa == 0:
            boot += 1
        counts[boot] += 1
        for i in range(1, len(NAMES)):
            if not np.array_equal(sa[i], sb[i]):
                diff_frames[(boot, NAMES[i])].append((fa, int(np.count_nonzero(sa[i] != sb[i]))))
        for ad in np.nonzero(sa[0] != sb[0])[0].tolist():
            cell_frames[boot][ad] += 1
            samples[boot].setdefault(ad, (fa, int(sa[0][ad]), int(sb[0][ad])))
    for bt in sorted(counts):
        print(f"== boot {bt + 1}: {counts[bt]} frames compared")
        for r in NAMES[1:]:
            d = diff_frames[(bt, r)]
            print(f"  {r}: differs on {len(d)} frames {d[:20]}")
        cells = sorted(cell_frames[bt])
        runs = []
        for ad in cells:
            if runs and ad == runs[-1][1] + 1:
                runs[-1][1] = ad
            else:
                runs.append([ad, ad])
        print(f"  wram: {len(cells)} cells ever differ, in {len(runs)} runs")
        for s, e in runs:
            nf = max(cell_frames[bt][x] for x in range(s, e + 1))
            sm = [samples[bt][x] for x in range(s, min(e + 1, s + 4))]
            print(f"    ${s:05X}-${e:05X} ({e - s + 1} B): up to {nf} frames; "
                  f"first (frame, a, b) {sm}")


def explain(a, b, frozen):
    """Name each differing work-RAM cell from the symbol map (and the stack
    page), and each differing VRAM frame with the scene and the INIDISP shadow."""
    frozen = Path(frozen)
    m = json.loads((frozen / "symbol_map.json").read_text())
    inc = (frozen / "engine_state_globals.inc").read_text()
    stack_top = int(re.search(r"^SYS_STACK_TOP\s*=\s*\$([0-9A-Fa-f]+)", inc, re.M).group(1), 16)
    pl = [(p["start"], p["size"], p["sym"], "G") for p in m["globals"]
          if p.get("class") in ("wram", "dp")]
    for sc, v in m["scenes"].items():
        pl += [(p["start"], p["size"], p["sym"], sc) for p in v["placements"]
               if p.get("class") in ("wram", "dp")]
    ctl = next(p["start"] for p in m["globals"] if p["sym"] == "ES_SM_CTL")
    nmi = next(p["start"] for p in m["globals"] if p["sym"] == "ES_SM_NMI")

    def names(ad, scene):
        return [f"{sym}+{ad - s}" for s, n, sym, sc in pl if s <= ad < s + n and sc in ("G", scene)]

    cells = defaultdict(lambda: {"frames": [], "vals": []})
    vram = []
    boot = -1
    for (fa, sa), (fb, sb) in zip(frames(a), frames(b)):
        if fa == 0:
            boot += 1
        scene = SCENES.get(int(sa[0][ctl]), "?")
        if not np.array_equal(sa[1], sb[1]):
            idx = np.nonzero(sa[1] != sb[1])[0]
            vram.append((boot + 1, fa, scene, f"${idx.min():04X}-${idx.max():04X}", len(idx),
                         f"INIDISP shadow ${int(sa[0][nmi + 1]):02X} / ${int(sb[0][nmi + 1]):02X}"))
        for ad in np.nonzero(sa[0] != sb[0])[0].tolist():
            r = cells[(boot + 1, ad)]
            r["frames"].append(fa)
            if len(r["vals"]) < 3:
                r["vals"].append((fa, scene, int(sa[0][ad]), int(sb[0][ad])))
    print("VRAM-differing frames (boot, frame, scene, range, bytes, INIDISP shadow a / b):")
    for v in vram:
        print("  ", v)
    print("work-RAM cells (boot, address, name, frames, first samples):")
    for (bt, ad), r in sorted(cells.items()):
        fr = r["frames"]
        tag = ("STACK" if stack_top - 0x100 < ad <= stack_top
               else ",".join(names(ad, r["vals"][0][1])) or "-")
        print(f"  boot{bt} ${ad:05X} {tag:28s} frames {len(fr):5d} ({fr[0]}..{fr[-1]}) "
              f"{r['vals']}")


def freeze(out):
    out = Path(out)
    b = ROOT / "build"
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(b / "forge_gt.sfc", out / "forge_gt.sfc")
    shutil.copy2(b / "fgt" / "symbol_map.json", out / "symbol_map.json")
    shutil.copy2(b / "fgt" / "engine_state_globals.inc", out / "engine_state_globals.inc")
    if (out / "assets").exists():
        shutil.rmtree(out / "assets")
    shutil.copytree(b / "assets" / "fgt", out / "assets")
    print("frozen", out)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    cmd, args = argv[0], argv[1:]
    if cmd == "replay" and "--max-frames" in args:
        i = args.index("--max-frames")
        n = int(args[i + 1])
        del args[i:i + 2]
        return replay(*args, max_frames=n)
    return {"freeze": freeze, "record": record, "record_race": record_race, "replay": replay,
            "compare": compare, "explain": explain}[cmd](*args)


if __name__ == "__main__":
    main()
