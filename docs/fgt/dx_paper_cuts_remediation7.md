# DX paper cuts — SUPERFORGE GT, remediation of audit-7 (2026-11-13)

Friction met fixing A7-1 (the frame after the flag) and A7-6 / A7-2 (the
fields). Tags: clunky / easy / surprise, and HIGH / MEDIUM / LOW by cost.

## A race's lap times are not the leader's pace — surprise, HIGH

`field_estimate.py --calibrate` took the leader's correction (`LEADER_BIAS`)
from race laps, and in a race the catch-up eases a leader that is well ahead
of the player. So the measured "leader correction" grew with how far the
leader got away, the next design picked a quicker leader to make up for it,
and that leader got further away: round 3 shipped leaders 5.6–9.4 % quicker than
the stock car (their true pace) that finished 12–15 s up the road (audit-7
A7-6). The tool's own note said "clean only where the leader finished behind
the stock car" — on the final build that was nowhere. Fix: `field_sweep.py
--parked LAPS` races each field with the player's car parked far off the
circuit and counted home (the catch-up applies only while the player races),
so every rival's laps are its own pace; `--calibrate` takes the rivals' laps
from parked logs given after the race logs. The parked laps of the non-leaders agree with the race laps within 0.08 %
for 40 of 42 cars (0.8 % for the other two), which is the check that the
method measures the same thing. Lesson: a correction measured under
a feedback loop (catch-up) is not a property of the car.

## Whole-race measurements are slow and the shell blocks waiting — clunky, MEDIUM

A sweep of all twelve events is ~15–18 min wall in four processes; a parked
measurement of all twelve ~15 min in three; a frame scan of one whole race
3–7 min. Every design iteration costs half an hour of wall time, and the
Bash tool refuses `sleep` and moves a long `until` wait to the background
after three minutes, so waiting on a batch means several background "waiter"
tasks. Batching `Machine.advance(n)` is 2.3x faster than `advance(1)` in a
loop (measured: 600 frames 4.3 s against 9.8 s) — `--parked` reads the lap
counters every fourth frame for that reason; the sweep's driver cannot.

## The scans' window ended at the flag — surprise, MEDIUM (the class of A7-1)

`frame_scan.py` stopped at `US_PHASE < 2`, the region probe looked at the
start, rescues and twenty seconds of one race: the run home, where the music
tick loads the podium sting, was never measured. The sting's load was a
whole song (276 bytes) through the audio CPU's handshake in one frame,
~85 lines; on a PAL two-tick frame that overran. The scan now runs until the
scene manager begins to leave the race. Two traps on the way: the scene's
fade-out frames do not step `US_FRAMES` (the race tick no longer runs), so a
scan that runs to the scene id change counts every fade frame as "dropped";
and whether the sting lands on a two-tick PAL frame depends on the frame
phase the player crosses on, so a natural PAL scan passes four races in five
— the test makes every frame after the flag a two-tick one instead.

## The sensitivity of the run-home test depends on the race — surprise, LOW

With the old (one-frame) load, the run home's dearest forced two-tick PAL
frame, each race cut to one lap: STREET CUP 2 294 of 312 and ROOKIE CUP 1
296 (both UNDER the 95 % bar of 296.4 — a test on either would not have
gone red), STREET CUP 1 298, WORLD GP 1 297, ROOKIE CUP 2 299, PRO TROPHY 1
301, ROOKIE CUP 3 307, and PRO TROPHY 2 an overrun (one dropped frame, the
frame counter not stepped — its cost then READS 247, cheap, which is why
the frame counter has to be read too). The test uses ROOKIE CUP 3; measure
the plant before picking a race.

## TAD's private state is not in the label file — easy, LOW

`TadPrivate_state` / `_dataToTransfer_size` are not exported, so `ld65 -Ln`
does not list them. They are at fixed offsets from `Tad_flags` (pinned at
`$1F00` by the audio feature's `tad_bss` claim) in `tad-audio.s`'s
declaration order: state `$1F02`, bytes left `$1F09`. Reading them per frame
showed the load frame directly (state `$7C` → `$7F` → `$82`).
