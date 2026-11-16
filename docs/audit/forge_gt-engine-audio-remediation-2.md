# SUPERFORGE GT — engine audio: remediation-2 (audit-2's N1–N4)

Branch `claude/fgt-engine-audio`, on top of `df92e1cd` (ROM
`572b48a88105a5608058fcfc2f7ca76f`), answering the audit-2 report
(`docs/audit/forge_gt-engine-audio-audit-2.md`, committed on its own branch
at `708bee2d`) and nothing else. Not pushed. In scope: N1, N2, N3, N4. Out
of scope and untouched: the bank 0 overflow on a merge (M1, solved on the
common base by another round), any timbre, level or range (owner-approved),
and the A1-6 plant.

Every number here was measured in this round, on the Mesen2 lockstep core,
one emulator or pytest process at a time, each with its own
`SF_MESEN_HOME`. Plants were made in the worktree one at a time, each file
put back by copy and compared by sha256, the ROM rebuilt to the fixed md5
after each. The scratch instruments (an exploration script per finding, the
plant swapper) are not committed.

**ROM** (`make forge_gt`): **`2b987c974342291e0646efc8c2b23cfd`**.
**Bank 0 (`ROM0`, 32,704 B)**, from a relink with a map: CODE `$7EA3` =
32,419 B before and after, **285 B free before and after** — the N1 fix is
zero-size (one `inc a` and one `lda #0` out, one `sta` in, one `lda #0 / sta`
made an `stz`). RODATA in bank 0 is empty in both.

## N1 (MEDIUM) — the rivals' voice heard at its effect's literal pitch: FIXED

**The defect** (audit-2 §7): in `fgt_rival_send` `@steady`, with both the
volume and the pitch due, `lda US_RIV_ALT / inc a / lsr` sent the volume
again after a volume (ALT 0 → A 1 → carry set) and the pitch again after a
pitch. A start, and every fade back in after an event, has both due, so the
voice rose through its whole fade at its effect's own `play_pitch`.

**The fix** (`game/forge_gt/main.asm`):

- `:1069-1070` — the `inc a` is gone: A = ALT, so ALT 0 (a volume sent
  last) sends the pitch, ALT 1 (a pitch last) the volume.
- `:1121` — the volume path clears ALT with `stz a:US_RIV_ALT` (the same
  value, two bytes shorter than `lda #0 / sta`).
- `:1051` — `@started` sets ALT to 0 (A is 0 there): after a start, which is
  also the way back in after an event, the pitch always goes first, whatever
  was sent last before. The effect starts silent, so it is never heard until
  its pitch is the curve's.
- `assets/fgt_audio/README.md:708-712` say so.

**The test**: `test_the_rivals_voice_is_at_its_pitch_from_its_first_audible_frame`
(`tests/test_forge_gt_engine_audio.py:667-723`). AEGIR LM (proto loop,
literal 1212, curve 1856 at half its top speed) parked 40 texels to the side
of the standing BISON V8; then 70 and 90 texels (the doppler's turn and two
volume steps, so the last command before the event is a VOLUME, the case
the inverted turn got wrong); a car contact at frame 100. On every frame the
rival's loop is HEARD (the S-DSP voice: SRCN the proto loop, VOL_L + VOL_R
above 0) during its start and during its fade back in, VxPITCH must be its
curve's point at a speed of the last five frames (and, after the doppler's
turn, that point ±1/64); each window must have at least ten heard frames and
rise (a fade, so it cannot pass vacuously); the event must take the rival's
channel and leave the engine's.

Measured on the fixed ROM: first heard frame 3, at 1856 (level 4); back in
after the event, first heard frame 111, at 1827 (the doppler's −1/64).

**Plant** (the old inversion: `main.asm` as at `df92e1cd`, ROM
`572b48a8…`): **RED** —
`its start: heard off its curve (frame, want, got, level): [(3, [1856], 1212, 8), (4, [1856], 1212, 12), (5, [1856], 1212, 12), (6, [1856], 1212, 16), (7, [1856], 1212, 20), (8, [1856], 1212, 24)]`.
The fade-back-in half alone (the start check removed in a scratch copy of the
test), same plant: **RED** —
`its fade back in: heard off its curve (frame, want, got, level): [(110, [1827, 1856, 1885], 1212, 4), (111, [1827, 1856, 1885], 1212, 8), (112, [1827, 1856, 1885], 1212, 12)]`.
Restored: sha256 identical, ROM `2b987c97…`.

Cost: the change touches no loop and the dearest (PAL two-tick) frames skip
`fgt_rival_send` entirely (audit-2 §3); `@steady` is two cycles cheaper per
both-due frame, `@started` three dearer per start. Not re-scanned.

## N2 (MEDIUM) — the channel-9 give-way untested: TEST ADDED

**The test**: `test_an_event_takes_the_rivals_channel_9_and_never_the_engines_8`
(`tests/test_forge_gt_engine_audio.py:726-773`), audit-2's `reach9`
construction. Racing, the player standing, the field away: the engine on
channel 9 (asserted); `count_beep` takes the free 8; `final_lap`
(uninterruptible) the engine's 9; the beep ends first and the engine comes
back on 8; a rival (HALCYON C) parked 30 texels away from then on, and when
the cue ends the rivals' voice starts on 9 (asserted: the engine on 8, a
rival effect on 9). Thirty frames later a `car_contact`: from the driver's
own channel state every frame, channel 8 must keep the engine through it
all, the contact must land on 9 within two frames, and the rival must come
back on 9 after it.

Measured on the fixed ROM: the engine back on 8 at frame 15 of the
construction, the rival on 9 at 45; the contact on 9 for frames 0–6, the
rival back on 9 the frame after; channel 8 the engine throughout.

**Plant** (driver: patch 0003's channel-9 give-way `bcc NotLow9` →
`bra NotLow9`, audit-2's P2). Made in a copy of a TAD clone at the pin with
the three patches (`822164b`); that copy's UNPLANTED export was first
checked byte-identical to the checked-in `tad_audio_data.bin` /
`tad_audio_enums.inc` (`tad_audio_data.asm` identical but its `.incbin`
names). The planted export differs in exactly one byte (offset 869:
`$90` → `$2F`, BCC → BRA); it was swapped into `assets/fgt_audio/export/`,
ROM `4f04a80a5fe68023135eef218496b40e`. Run: the new test, the five
`event_takes_the_rivals_channel…` and the N1 test — **RED** (the new test
only; the other six green, as audit-2 found) —
`channel 8 lost the engine (frame, channels): [(0, [(6, 46), (38, 31967)]), (1, [(6, 44), (38, 31965)]), (2, [(6, 42), (38, 31963)])]`
(the contact, id 6, on the ENGINE's channel 8; the rival, 38, kept 9).
Restored: sha256 identical, ROM `2b987c97…`; the driver source restored and
its export re-checked byte-identical.

## N3 (LOW) — the song-load tolerance: STRENGTHENED

**The change** (`tests/test_forge_gt_engine_audio.py`):

- `song_loads` (`:995-1012`): each load as (request, ready) — the frame the
  S-CPU's `TadPrivate_state` left the PLAYING / PAUSED states (`$80` and
  up) for the loader's (`Tad_LoadSong` was called), and the frame it left
  `WAITING_FOR_LOADER_*` (`$7B` / `$7C`, tad-audio.s `TadState`).
- In `test_every_music_channel_plays_the_same_notes` (`:1082-1105`): every
  load's REQUEST frame must be equal in both builds; its READY may be a
  frame apart (the handshake); and each song's start must be exactly as far
  apart as its loader's ready — the one frame is allowed between the request
  and the ready only, not after it. The loads are printed with the song
  starts (`:1115`).

Measured on the fixed ROM, the whole-suite run (the module's own output),
loads as (request, ready), shipping / control:

| race | loads | song starts |
|---|---|---|
| NTSC ROOKIE CUP 1 | `(8, 9) (6097, 6098) (6432, 6432)` both | `12, 6103, 6434` both |
| PAL ROOKIE CUP 1 | `(8, 9) (5129, 5129) (5410, 5410)` / `(8, 9) (5129, 5130) (5410, 5410)` | `12, 5134, 5412` / `12, 5135, 5412` |
| NTSC STREET CUP 1 | `(8, 9) (15821, 15821) (16156, 16156)` both | `12, 15823, 16158` both |
| PAL STREET CUP 1 | `(8, 9) (13385, 13386) (13665, 13665)` both | `12, 13388, 13667` both |

The PAL ROOKIE sting is the handshake the tolerance exists for: requested on
the same frame, its loader ready a frame later in the control build, its
song started exactly that frame later — accepted. (The NTSC STREET straddle
audit-2 measured on `572b48a8` is gone on this ROM: the N1 fix moves the
rivals' sends, and with them the audio CPU's phase.)

**Plant** (a real one-frame request delay of the STING only, in the shipping
build only: in `fgt_music_tick`, under `.ifndef FGT_ENGINE_NOPITCH`, a
waiting `win` / `lose` song held `FGT_MUSIC_HOLD + 1` frames; ROM
`eb87f631ebdad19fee805b91f7dc61e0`), the music test on both NTSC races:

- with this round's test — **RED** on both:
  `ntsc rookie: the song loads were asked for on other frames (request, ready): [(8, 9), (6098, 6099), (6432, 6432)] / [(8, 9), (6097, 6098), (6432, 6432)]`;
  `ntsc street: … [(8, 9), (15822, 15823), (16156, 16156)] / [(8, 9), (15821, 15821), (16156, 16156)]`;
- with the test as at `df92e1cd` — **GREEN on ROOKIE CUP 1** (song starts
  `[12, 6104, 6434] / [12, 6103, 6434]`: the delayed sting within the old
  one-frame tolerance, notes all equal — audit-2's blind spot), red on
  STREET CUP 1 only because the handshake there added a frame
  (`[12, 15825, 16158] / [12, 15823, 16158]`).

Restored: sha256 identical, ROM `2b987c97…`.

## N4 (LOW) — low-priority events replace each other: DOCUMENTED

`assets/fgt_audio/README.md:528-541` ("Surface loops last…"): the old
sentence "with the engine and an event playing, a new squeal still waits"
now says "a normal-class event", and goes on: the surface loops are low
priority themselves, so with the engine on one channel and a surface loop
on the other, a new surface loop replaces the one playing (a squeal by a
rumble, a rumble by a squeal or the other rumble) where upstream would have
dropped the newcomer — with audit-2's measurement (the squeal replaced with
49 ticks left; six rumble-for-rumble replacements and none of a squeal in a
whole ROOKIE CUP 1 race). No code change.

## Gates and suite

`docs/fgt/design.md`'s test-table row now counts 48 tests and names the two
new constructed cases and the load requests.

```
make width-check: exit 0 — width_lint: 0 finding(s) across 291 file(s)
make tick-check: exit 0 — tick_lint: 0 NEW finding(s) across 933 file(s); 352 held by the baseline
make time-check: exit 0 — no_wallclock: 0 NEW finding(s) across 351 file(s); 0 grandfathered by the baseline
make cleanroom: exit 0 — cleanroom: swept 1431 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
make map-check: exit 0 — map_lint: 0 NEW finding(s) across 351 file(s); 1656 accessor call site(s) examined, 0 baselined
make register: exit 0 — register OK: census matches the tree (208 dirs); demand lint reached 18/25 demand rows and found no contradiction
make rail-registered: exit 0 — rail-registered OK: 43 rail(s) under game/ present at all 10 sites
```

`tests/test_forge_gt_engine_audio.py`, one process, on `2b987c97…`
(pytest's summary, verbatim):

```
48 passed in 1853.95s (0:30:53)
```

Paper cuts: `docs/fgt/dx_paper_cuts_engine_audio_rem2.md`.
