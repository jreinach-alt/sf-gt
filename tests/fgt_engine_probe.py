#!/usr/bin/env python3
"""fgt_engine_probe.py — a whole race's sound traffic under ONE console region.
A helper for tests/test_forge_gt_engine_audio.py, not a test module.

    SF_REGION=pal python3 tests/fgt_engine_probe.py race  DIR [EVENT [MODEL [PARTS]]]
    SF_REGION=pal python3 tests/fgt_engine_probe.py cost  DIR [EVENT]

DIR is a frozen copy of the build (forge_gt.sfc, assets/, symbol_map.json —
docs/fgt/HANDOFF.md §5), so the test can race the shipping ROM and a control
build of it (FGT_ENGINE_NOPITCH: the engine effect plays, its pitch is never
sent) side by side.

`race`: a new career in MODEL with the PARTS mask, EVENT raced with the
pursuit driver (tools/fgt/play.py Career.drive), PAUSED for 90 frames in the
middle of the first lap and resumed, to the flag, the sting, the results and
on into the menu's fade. After EVERY frame (parked at line 224, after the
frame's Tad_Process) it reads:

  * the audio driver's S-CPU side (TAD's 16 bytes of .bss and 2 of zero page
    at the allocator's tad_bss / tad_zp pins): the last command SENT (its
    i-bits flip on every send, so a change is one IO transaction), a command
    still WAITING in the queue, its parameters, the effect queue;
  * the game: the music's level and the volume last given to the driver
    (fgt_music_tick), the engine voice's mode / effect / wanted and sent
    pitch / channel;
  * the sound chip: all eight S-DSP voices' pitch, source, volumes,
    envelope settings and envelope level;
  * the S-SMP's RAM: the driver's song tick counter, its lag detector, and
    each music channel's bytecode pointer and countdown — the song's own
    position, tick by tick; which effect each effect channel plays and its
    remaining ticks (the driver's sfx_oneChannelSfxId / sfx_remainingTicks);
  * the emulator's write counter of each music channel's bytecode pointer in
    audio RAM: the driver writes it back once each time the channel's
    countdown runs out and it reads its next note (or rest) — so the count is
    the channel's NOTE COUNT, every note however short, not a frame sample.

`cost` (the engine-sound profiling build, FGT_ENGPROF): the race to the flag,
and per frame the beam's (line, dot) at the brackets of fgsn_pitch,
fgt_engine_send and fgsn_rival (and of two back-to-back stamps: the stamp's
own cost).

Prints one `FGTENG {json}` line.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
sys.path.insert(0, str(SUPERFORGE / "vendor"))
import play  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

W = MemoryType.SnesWorkRam
SR = MemoryType.SnesSaveRam
DSP = MemoryType.SpcDspRegisters
ARAM = MemoryType.SpcRam

# The forked driver's variables in audio RAM (tad-compiler's build of
# audio-driver.asm at 822164b + vendor/tad/patches/0001 + 0002: the
# symbols.rs it generates). Zero page: songTickCounter, lagDetector, each
# channel's countdown (low) and bytecode pointer (high). The last variable
# page: countdown (high) and bytecode pointer (low). Channels 0..7 are music.
DRV_SONG_TICK = 0x0003
DRV_LAG = 0x000A
DRV_COUNT_L = 0x0025
DRV_IPTR_H = 0x0089
DRV_COUNT_H = 0x0FA3
DRV_IPTR_L = 0x0FCB
LASTPAGE = DRV_COUNT_H & 0xFF00
N_MUSIC = 8
# ...and the sound-effect channels' state (zero page; read off the binary:
# the status-port writes `mov CPUIO2, sfx_oneChannelSfxId+0` and the tick's
# `decw sfx_remainingTicks`)
DRV_SFX_REMAIN = 0x0010          # u16 x 2 (bit 15: the interruptible flag)
DRV_SFX_IDS = 0x0014             # u8 x 2 ($ff: none, or not a one-channel effect)
# each channel's virtual voice (zero page, symbols.rs CHANNEL_VC_*): the pitch
# and source its notes set, at the tick they play (the S-DSP's own registers
# follow a tick later, so a frame sampled between shows the note before)
DRV_VC_PITCH_L, DRV_VC_PITCH_H, DRV_VC_SCRN = 0x004D, 0x0057, 0x0061


def setup(frozen: Path) -> None:
    play.ROM = frozen / "forge_gt.sfc"
    play.ASSETS = frozen / "assets"
    play.load_map = lambda: json.loads((frozen / "symbol_map.json").read_text())


def frame_row(m: Machine, g: play.Career, at: dict) -> list:
    bss = m.read_bytes(W, at["bss"], 16)
    zp = m.read_bytes(W, at["zp"], 2)
    eng = m.read_bytes(W, at["eng"], at["eng_n"])
    dsp = m.read_bytes(DSP, 0, 128)
    z = m.read_bytes(ARAM, 0, 256)
    lp = m.read_bytes(ARAM, LASTPAGE, 256)
    lo = DRV_COUNT_H - LASTPAGE
    li = DRV_IPTR_L - LASTPAGE
    song = [(z[DRV_IPTR_H + c] << 8 | lp[li + c], lp[lo + c] << 8 | z[DRV_COUNT_L + c])
            for c in range(N_MUSIC)]
    notes = [m.writes(ARAM, DRV_IPTR_L + c) for c in range(N_MUSIC)]
    vc = [(z[DRV_VC_PITCH_L + c] | z[DRV_VC_PITCH_H + c] << 8, z[DRV_VC_SCRN + c]) for c in range(N_MUSIC)]
    sfx = [z[DRV_SFX_IDS], z[DRV_SFX_IDS + 1],
           (z[DRV_SFX_REMAIN] | z[DRV_SFX_REMAIN + 1] << 8) & 0x7FFF,
           (z[DRV_SFX_REMAIN + 2] | z[DRV_SFX_REMAIN + 3] << 8) & 0x7FFF]
    voices = [[dsp[v * 16 + 2] | dsp[v * 16 + 3] << 8, dsp[v * 16 + 4], dsp[v * 16],
               dsp[v * 16 + 1], dsp[v * 16 + 5], dsp[v * 16 + 6], dsp[v * 16 + 7], dsp[v * 16 + 8]]
              for v in range(8)]
    scene = g.scene()
    return {
        "scene": scene,
        "phase": g.race("US_PHASE") if scene == 2 else -1,
        "pause": g.race("US_PAUSE") if scene == 2 else 0,
        "rev": g.race("US_REV") if scene == 2 else -1,
        "state": bss[2], "prev": bss[5], "next": bss[13], "p0": bss[14], "p1": bss[15],
        "sfxq": zp[0],
        "mlev": m.read_bytes(W, at["mlev"], 1)[0], "mvol": m.read_bytes(W, at["mvol"], 1)[0],
        "eng": list(eng),
        "voices": voices,
        "tick": z[DRV_SONG_TICK] | z[DRV_SONG_TICK + 1] << 8, "lag": z[DRV_LAG],
        "song": song,
        "notes": notes,
        "vc": vc,
        "sfx": sfx,
    }


def addresses(g: play.Career) -> dict:
    names = ("US_ENG_MODE", "US_ENG_SFX", "US_ENG_KICK", "US_ENG_WAIT", "US_ENG_CHAN",
             "US_ENG_WANT", "US_ENG_SENT", "US_ENG_CAR", "US_ENG_PAT",
             "US_RIV_MODE", "US_RIV_SFX", "US_RIV_VOL", "US_RIV_VSENT", "US_RIV_WANT",
             "US_RIV_PSENT", "US_RIV_NEAR", "US_RIV_WAIT")
    starts = {n: g.sym(n)["start"] for n in names}
    lo = min(starts.values())
    hi = max(starts[n] + g.sym(n)["size"] for n in names)
    return {"bss": g.sym("ES_TAD_BSS")["start"], "zp": g.sym("ES_TAD_ZP")["start"],
            "mlev": g.sym("US_MLEV")["start"], "mvol": g.sym("US_MVOL")["start"],
            "eng": lo, "eng_n": hi - lo, "eng_off": {n: starts[n] - lo for n in names}}


def race(frozen: Path, event: int, model: int, parts: int) -> dict:
    setup(frozen)
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=model, parts=parts, prog=11)
        at = addresses(g)
        rows = []
        state = {"paused": False}
        g.home_pick(0)
        for _ in range(event):
            g.tap("down")
        m.advance(2, pad1={"a": True})
        while g.scene() != 2:
            m.advance(1)
            rows.append(frame_row(m, g, at))

        def on_frame(f, car):
            rows.append(frame_row(m, g, at))
            # a pause in the middle of the first lap (after the green)
            if not state["paused"] and g.race("US_PHASE") == 1 and g.race("US_TICKS") > 200 + 1200:
                state["paused"] = True
                for pad, n in (({"start": True}, 2), ({}, 90), ({"start": True}, 2)):
                    for _ in range(n):
                        m.advance(1, pad1=pad)
                        rows.append(frame_row(m, g, at))

        place, frames, _laps = g.drive(max_frames=40000, on_frame=on_frame)
        for _ in range(240):                     # the race's exit and the menu's fade in
            m.advance(1)
            rows.append(frame_row(m, g, at))
        lines = 312 if m.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
    return {"lines": lines, "place": place, "eng_off": at["eng_off"], "rows": rows}


def cost(frozen: Path, event: int) -> dict:
    setup(frozen)
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=7, parts=0, prog=11)
        g.enter_event(event, settle=1)
        prof = g.sym("US_PROF")["start"]
        out = []

        def on_frame(f, car):
            b = m.read_bytes(W, prof, 32)
            out.append([b[i] | b[i + 1] << 8 for i in range(0, 32, 2)])
            m.write_bytes(W, prof, bytes(32))      # a stamp not reached this frame reads 0

        g.drive(max_frames=40000, on_frame=on_frame)
        lines = 312 if m.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
    return {"lines": lines, "stamps": out}


def main() -> int:
    mode, frozen = sys.argv[1], Path(sys.argv[2])
    a = [int(x, 0) for x in sys.argv[3:]]
    if mode == "race":
        r = race(frozen, *(a + [0, 3, 0][len(a):]))
    elif mode == "cost":
        r = cost(frozen, *(a + [0][len(a):]))
    else:
        raise SystemExit(__doc__)
    r["region"] = os.environ.get("SF_REGION", "")
    print("FGTENG " + json.dumps(r, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
