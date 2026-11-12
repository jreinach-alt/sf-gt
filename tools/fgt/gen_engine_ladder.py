#!/usr/bin/env python3
"""Write the engine_00..engine_23 sound effects into sound-effects.txt.

    python3 tools/fgt/gen_engine_ladder.py assets/fgt_audio/sound-effects.txt

The 24 steps are one equal-tempered semitone apart.  Step k's firing rate is
IDLE_HZ * 2^(k/12); the engine sample (tools/fgt/gen_audio_samples.py,
`engine()`) has a firing period of 128 samples, i.e. 250 Hz when the S-DSP
pitch register is $1000, so the register value is round(4096 * f / 250).

Each step is one sustained grain of GRAIN_TICKS sound-effect ticks (8 ms
each) at a fixed GAIN, with no key-off inside it.  The game re-queues the
current step every 6 frames (99.8 ms = 12.5 ticks), so a grain is usually still
sounding, with a tick or two left, when its successor arrives.  The volume rises
a little with the revs.

Only the text between the `; >>> engine ladder` and `; <<< engine ladder`
markers is replaced; the rest of the file is hand-written.  Standard library
only; the output is deterministic.
"""
import sys
from pathlib import Path

STEPS = 24
IDLE_HZ = 55.0
SAMPLE_FIRING_HZ = 250.0        # 32000 / 128
GRAIN_TICKS = 14
VOL_IDLE, VOL_REDLINE = 96, 132

BEGIN, END = "; >>> engine ladder", "; <<< engine ladder"


def ladder() -> str:
    out = []
    for k in range(STEPS):
        hz = IDLE_HZ * 2.0 ** (k / 12.0)
        pitch = int(round(4096.0 * hz / SAMPLE_FIRING_HZ))
        vol = int(round(VOL_IDLE + (VOL_REDLINE - VOL_IDLE) * k / (STEPS - 1)))
        out.append(
            f"\n=== engine_{k:02d} === one interruptible\n"
            f"    ; {hz:6.2f} Hz\n"
            f"    set_instrument_and_gain engine F127\n"
            f"    set_volume {vol}\n"
            f"    play_pitch {pitch} no_keyoff {GRAIN_TICKS}\n"
        )
    return "".join(out)


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("assets/fgt_audio/sound-effects.txt")
    text = path.read_text()
    a, b = text.index(BEGIN), text.index(END)
    text = text[: a + len(BEGIN)] + "\n" + ladder() + "\n" + text[b:]
    path.write_text(text)
    print(f"gen_engine_ladder: wrote {STEPS} steps into {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
