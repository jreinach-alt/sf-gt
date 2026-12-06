# SUPERFORGE GT int25 — audit-1

Branch `claude/fgt-int25`, head `3a588678` (merge of `claude/fgt-transitions`
`19a8cbbd` and `claude/fgt-musictest` `ab0f9950`, both from int24 `4d0497c8`).
Research only: no code or test was changed. Every emulator run below drives the
game on the pad (`Machine.advance` with a pad state); the only RAM writes are the
harness's usual career set-up (`poke_career` in the lockstep driver, identical on
both builds) and the transitions module's own LAP write (its sting stretch).
Captures, recordings, probe logs and the audit's scripts are referred to as
`audit1/...`; they sit in the int25 resume folder, outside the repository.

**Verdict: FINDINGS** — no HIGH. Two MEDIUM (a red gate; a power-on-rule
regression the existing test cannot see), the rest LOW. The merge itself is
sound: the music test's own bank loads, its return HOME through the new LOADING
card, and the music curve all work together.

## Build

`make forge_gt` on a clean checkout of `3a588678`: md5
`0eff110372cae1d6a0153b792fe5ec04`, the orchestrator's ROM byte for byte.

## 1. Merge interaction (menu bank-reload path)

Read: `git diff 4d0497c8 19a8cbbd` and `git diff 4d0497c8 ab0f9950` on
`scenes/menu.asm`, `main.asm`, `state.toml`, `forge_gt.inc`, and the merged
`menu.asm` tick.

**Bank change from the music test (A on a piece in another bank).** The page
does not use the card machinery at all: `mt_issue`
(`game/forge_gt/menu_music.asm:306-352`) writes the bank byte and calls
`Tad_ReloadCommonAudioData` + `Tad_LoadSong` on the live page, and the main
loop's single `Tad_Process` per frame uploads it at the menu's
`FGT_SONG_SLICE` (the card's multi-call pump `fgt_card_frame_far` runs only
while `US_MCARD` is set, `main.asm:1803-1810`). The music test's tick only runs
with `US_MRELOAD = 0` (`menu.asm:584-597`), so the two never meet. Captured
(`audit1/cap/2b_play_other_bank`): NO. 08 RACE SAKURA RING from GARAGE —
LOADING for 95 frames, bank byte 1 -> 7, then PLAYING; `US_MLEV` 45 /
`US_MVOL` 255 / `US_MST` 0 on every frame. Works as on the musictest branch.

**Return HOME from a race (or title) bank.** B (stopped) sets
`US_SONG_NEXT = garage + 1` and `US_MBG = $FF` and `menu_goto MP_HOME`
(`menu_music.asm:784-806`), which starts a blanked reload (`US_MRELOAD` 1).
After the merge the black state (`menu.asm:521-557`) first holds while
`US_SONG_NEXT` is pending, `fgt_music_far` then loads garage
(`main.asm:631-643`), `Tad_LoadSong`'s bank check reloads the menu bank
(`vendor/tad/tad-audio.s:1582-1626`), the tick sees
`Tad_IsLoadingCommonAudioData` and arms the card (`menu.asm:546-556`),
`mn_card_tick` waits for the song and the driver's answer
(`menu.asm:219-226`), and the page loads. Captured
(`audit1/cap/3_home_from_title_bank`, from NO. 01 TITLE, the title bank): card
up frames 48-130, HOME lit from 134, then bank 1, TAD PLAYING, garage at
`US_MLEV` 45 / `US_MVOL` 255. The musictest module's own return test
(`test_every_bank_plays_its_pieces_b_stops_and_home_gets_its_music_back`, via
`TB.through_bank_reload`, which requires the card's screenshots) passed too.

**Curve vs play / stop / replay.** On the page `US_SONG_NEXT` is 0 and the
scene is running, so `fgt_music_far` stays in its rise branch at full and sends
nothing (`main.asm:665-700`); TAD's global volume persists across song loads
(`TAD_DEFAULT_FLAGS` lacks `RESET_GLOBAL_VOLUMES_ON_SONG_START`,
`tad-audio.s:432`). Captured A, A again, B, A, and a title-bank piece
(`cap/2b`..`2f`): `US_MLEV` 45, `US_MVOL` 255, `US_MST` 0 on every frame;
the stings' loop is the musictest module's `test_the_stings_loop...`, which
passed. One cosmetic interaction (finding F3): STOP loads `Song::BLANK`, which
TAD reports as playing, so B-to-HOME afterwards runs the full 45-frame fall of
silence with the page up before the card or HOME (`cap/3` frames 0-43).

**`test_forge_gt_musictest.py` with `FGT_BASE_ROM` = int24:** `1 failed, 4
passed`. The failure is `test_home_outside_a_debug_session_is_int24s`: "HOME's
vram differs ... at 6209 byte(s), first [47104, ...]". This is the transitions
branch's VRAM re-placement (the allocator moved the menu's maps: pan_map $5C00
-> $7400, scr_map $6C00 -> $7800, txt_map $7400 -> $7C00, card_map $5800 ->
$6C00, new lines map at $5800), not a HOME change. Compared region by region
through each build's own symbol map (`audit1/tools/home_cmp.py`, the module's
own `PAD_HOME` script): CGRAM, OAM and the picture are EQUAL (picture md5
`407d73f1` on both, the module's recorded int24 value); text map, panel map,
panel chr, screen chr, show chr, text chr EQUAL; `scr_map` differs in 256
bytes and `card_map` in 1151 — leftover VRAM in regions HOME does not display
(the picture is identical). Finding F4.

## 2. Transitions against the spec

| # | Criterion | Result | Evidence |
|---|---|---|---|
| T1 | Every scene / bank change: music falls ~0.75 s (45 frames) on a perceptual curve **before** the screen fades, the screen's fade overlapping the end | ✓ (with the accepted pause exception; see F5 for the music test's own page loads) | curve `main.asm:279-282`; one step a frame `main.asm:612-624`; the screen held while `US_MLEV > FGT_SCREEN_OUT` `main.asm:904-930`; scene fade-out or `US_SONG_NEXT` starts it `main.asm:582-606`. Merged-ROM recording (`audit1/wav_int25`, trprobe): title->DRIVERS `US_MVOL` 255->0 over frames 12-54 (42), menu->race 1-42 (41); S-DSP VOL sum non-increasing on every frame of both falls; INIDISP 15 for the fall's first 29 / 28 frames. Captures: title->HOME, HOME-from-music-test and EXIT all show `US_MLEV` stepping 45..0 one a frame with brightness 15 until `US_MLEV` 15 |
| T2 | No step near silence big enough to sound like a cut | ✓ | WAV RMS per 1/60 s (`audit1/tools/wavfall.py`), merged ROM: title->DRIVERS -18.9 dBFS to under -60 over 34 frames, biggest one-window drop 7.2 dB at -45 -> -52 dBFS (~ -26 -> -33 dB re the music), the last step to silence from about -60 dBFS; menu->race: 28 frames, biggest drop 6.6 dB at -46 -> -53 dBFS. int24 for comparison: a 91 dB one-frame cut at -38 dBFS. Rises of 4-7 dB inside the fall are the music's own notes (the S-DSP VOL sum itself never rises) |
| T3 | New song rises over ~0.25 s | ✓ | `FGT_MUP` 3 steps a frame `main.asm:668-690`; `test_every_transition_falls...` / `test_the_pauses_way_out...` (4..24 frames from first sound to 90 %) passed; captures: `US_MLEV` 3 -> 45 with the first audible steps as the page lights |
| T4 | Win / lose sting at the flag unchanged | ✓ | `fgt_snd.asm:279-280` sets `US_MSTING`; `fgt_music_lin` `main.asm:732-800` is int24's linear path on its own level; `test_the_flags_sting_is_int24s` passed |
| T5 | Title START: confirm sound first, then the music falls | ✓ | `title.asm:138-139` (`US_MDLY = FGT_CONFIRM` 12), `main.asm:609-614`; merged-ROM recording: effect voice KON on the press frame (0), `US_MVOL` first drop on frame 12; `test_title_start_sounds_the_confirm...` passed |
| T6 | LOADING card on real bank reloads: the intro's purple diagonal lines, animating, the word LOADING | ✓ | `fgt_screen_card.asm:47-151`, `menu.asm:156-243`. Frames captured from the ROM built here (`audit1/cap/1_title_home`, `3_home_from_title_bank`, `4_exit_to_menu`), every frame: lines moved on every one of 68 / 67 / 65 consecutive full-bright card frames; the same 5 colours in every full-bright frame on all three (no garbage, and none of the race's colours after EXIT); LOADING's 199 white pixels identical frame to frame; mean luminance monotone through the 8-frame fade-in, the hold, the 8-frame fade-out, 3-5 black frames, the page's fade-in (no flash); no wordmark. Sheets: `audit1/sheet_title_home.png`, `audit1/sheet_mt_exit.png`, `audit1/strip_card_fades.png` |
| T7 | Races gameplay-identical to int24 | ✓ | §3 below |
| T8 | Countdown cues on the same frames | ✓ (engine voice one frame earlier on the first start, F8) | §3 table; `audit1/restart_int24.log` / `restart_int25.log` |
| A1 | (accepted) pause RESTART / EXIT skip the fall | ✓ as accepted | `main.asm:598-606`: no song playing -> level 0 at once, `FGT_SILENT_DLY` 8; captured EXIT: `US_MLEV` 0 from the press, screen fades at once, card 16-96 |
| A2 | (accepted) song-only RESULTS -> EVENTS has no card | ✓ as accepted | the card arms only on `Tad_IsLoadingCommonAudioData` (`menu.asm:129-135`, `546-547`); `test_every_transition...[events]` passed |
| A3 | (accepted) no wordmark on the card | ✓ as accepted | `fgcd_arm_far` sets TM = BG2 + BG3 only (`fgt_screen_card.asm:93-94`); captures show lines + LOADING only |

### What `tests/test_fgt_transitions.py` actually asserts

- The fall (`check_fall`): the six music voices' VOLL/VOLR in the S-DSP — the
  driver's output gain, not a RAM variable. Sound. Its "near silence" rule is
  linear (no frame drops more than 6 % of full while under a quarter of full),
  which says little about dB steps at the bottom; the WAV check above covers
  that. LOW note, no change needed.
- "Screen up": reads `ES_SM_NMI + 1`, the INIDISP **shadow** in work RAM,
  not the PPU or the picture (proxy; F6, LOW). My captures read the pictures
  and agree, with the shadow one frame ahead of the picture.
- The rise (`check_rise`): VOL of voices whose ENVX is up — real output. Sound.
- The confirm: `fx_env` reads ENVX on an effect sample's voice — real output.
  The docstring says the effect "is not cut"; the assertion only checks the
  fall starts 8+ frames after key-on (F6).
- Presses during a fade: the scene byte and `US_PAGE` (game state, which is
  what "nothing more opened" means). Sound.
- The pause's way out: ENVX before the switch, the switch frame, the rise.
  Sound.
- The card itself is not in this module: `test_fgt_audio_banks`'s
  `card_shot` reads screenshot pixels (word present, lines present and
  moving). Sound, but two frames only; garbage / flash / leftover are not
  asserted (my frame-by-frame captures above cover them).

## 3. The lockstep claim (event 0, NTSC)

Independent run of the sweep driver (`field_sweep.race`, a whole race on the
pad) on int24 (`8bf6069d`, its symbol map regenerated here from `4d0497c8` by
the allocator and found identical to the implementer's frozen copy) and on the
merged ROM built here:

```
frames compared 7097 (base 7097, new 7097); green at frame 656 (base) / 725 (new), +69; pre-green frames 220 / 220
differing cells 185940 in fields ['car 0 ABRT', 'car 0 CELL', 'car 0 DD0', 'car 0 DDD', ... 'car 0 TGTE', 'car 1 DD0', 'car 1 DDD', ... 'car 5 DDD']
differing but CONSTANT in both (power-on fill): 26
differing AND changing: 10 cells differing in them: 1418
   car 1 DD0 first write 191 last difference 190 equal from the write on: True
   ... (cars 2-5: first writes 170, 145, 120, 83; equal from the write on)
```

185,940 = 26 constant car-0 fields x 7,097 frames + 1,418 pre-write cells of
cars 1-5 `DD0` / `DDD`. Every other field of every car, the race tick and the
place are identical on every frame.

**Are any of those cells read before written?** Measured with Mesen's
per-address read / write counters over the whole race scene (7,362 frames,
`audit1/tools/rwprobe.py`, merged ROM):

- car 0's 26 fields: **0 reads and 0 writes** from the frame before the race
  scene to its end;
- cars 1-5 `DD0` / `DDD`: **no read before the first write** (first writes at
  race-scene frames 304, 341, 366, 391, 412 = race frames 83-191, matching the
  compare).

And in the code: `CAR_DD0` / `CAR_DDD` are read only in `fgtl_maneuver` under
`CAR_MFROM != 0` (`fgt_lines.asm:2258-2263`); `CAR_MFROM` is set only by
`fgtl_switch` (`fgt_lines.asm:2626`), which jumps to `fgtl_reline` ->
`fgtl_step1` -> `jsr fgtl_ddiff` (`fgt_lines.asm:910`, `1039-1041`), which
writes both before any maneuver step. Car 0 never runs the follower code
(`fgt_race.asm:1440-1454`); `fgtl_arm` sets the rival-only fields for cars 1-5
only (`fgt_lines.asm:582-666`); every cross-car loop starts at car 1 (`ldy #2`,
`fgt_lines.asm:2706`, `4496`, `4904`); the one `CAR_TGTE, y` read that could see
car 0 is guarded `cpy #0` (`fgt_lines.asm:1586-1590`), and the merge branch's
`Y` comes from `fgtl_clearm` (cars 1-5 only). No read of these fields before
their first write was found. **Claim verified.**

Countdown (`restart.py` from the transitions branch, NTSC, pad from the
title; effect voices' key-ons on the S-DSP counted from the race's phase 0):

| | beeps, green, next cue | engine voice | press -> race phase 0 |
|---|---|---|---|
| int24, first start | 22, 82, 142, 201, 232 | frame 1 (timer 199) | 102 |
| int25, first start | 22, 82, 142, 201, 232 | frame 0 (timer 200) | 148 (+46: the fall) |
| int24, RESTART | 22, 82, 142, 201, 232 | frame 0 | 35 |
| int25, RESTART | 22, 82, 142, 201, 232 | frame 0 | 35 |

The countdown cues land on int24's frames and race timer values. The engine
voice's envelope on the first start shows one frame earlier (as on RESTART in
both builds); the implementer reported the same. F8, LOW, accept.

## 4. The `same_notes` test change (`19a8cbbd`)

The note comparison now starts each segment at each build's own song start
(loader ready + the load's length) instead of the loader's ready. Judgement:
**a legitimate re-alignment, not a loosening.** A song starting late in one
build is still caught — by the separate start assertion, which is strict
relative to the ready (`abs(start diff) <= abs(ready diff)`, same sign,
`tests/test_forge_gt_engine_audio.py`, after `song_starts`), so a start one
frame late with the readies equal fails. Within a song every note is still
compared frame by frame (+-1) and by label from each start, so drift is
caught as before. The frames between ready and start are a load, when the
driver plays no notes, so nothing is dropped from the comparison. Run on the
merged ROM in a private tree copy: see §6 (still running at hand-back).

## 5. Frame budget and space

- PAL frame budget: `tests/test_forge_gt_region.py -k "overrun or fit"` (the
  four budget tests share the probes fixture; selecting one costs the same):
  see §6 (still running at hand-back).
- rom0-check with the silent build (`make rom0-check
  FGT_ROM0_ALSO=build/forge_gt_silent.sfc`): **rc 2, FAILS** on the
  FGT_PROFILE build (F1):

```
rom0-check: ROM0 31859 of 32704 B used (CODE 31859, RODATA 0); 845 B free, margin 512
rom0-check: FARCODE 19477 of 32768 B used; 13291 B free
rom0-check: forge_gt_silent.sfc: 51336 B of code identical
rom0-check: ok (1 unreachable site(s) noted)
rom0-check [FGT_PROFILE]: ROM0 32249 of 32704 B used (CODE 32249, RODATA 0); 455 B free, margin 512
rom0-check [FGT_PROFILE]: FAIL — 455 B free in ROM0, under the 512 B margin. Move cold code to FARCODE (docs/fgt/design.md section 3) rather than lowering the margin.
```

  The transitions branch left the profiling build at 516 B free; the music
  test's ROM0 thunks and hooks cost 61 B more.
- `make width-check`: rc 0, `width_lint: 0 finding(s) across 297 file(s)`.
- `make cleanroom`: rc 0, `cleanroom: clean (name tripwire only — NOT a
  completeness guarantee)`.

## 6. Test summary lines (verbatim, merged ROM `0eff1103`)

```
tests/test_fgt_transitions.py:        8 passed in 108.29s (0:01:48)
tests/test_fgt_audio_banks.py:        6 passed in 155.84s (0:02:35)
tests/test_forge_gt_musictest.py:     1 failed, 4 passed in 390.00s (0:06:29)   (FGT_BASE_ROM = int24; F4)
tests/test_forge_gt_frontend.py:      still running at hand-back (result in the audit log folder)
tests/test_forge_gt_region.py -k "overrun or fit":   still running at hand-back (result in the audit log folder)
tests/test_forge_gt_engine_audio.py -k "same_notes and ntsc and rookie" (tree copy):   still running at hand-back (result in the audit log folder)
```

## Deviations / findings

| # | Severity | Finding | Action |
|---|---|---|---|
| F1 | MEDIUM | **rom0-check is red after the merge.** The FGT_PROFILE build has 455 B free in ROM0, under the 512 B margin (§5). Neither parent branch alone fails: the transitions branch left 516 B, and the music test's ROM0 thunks / hooks add 61 B. The release and silent builds pass (845 B free). | **fix** — move cold ROM0 code to FARCODE (the gate's own advice; the music test's thunks are candidates), not lower the margin |
| F2 | MEDIUM | **New reads of RAM before it is written, on the card path.** Mesen's uninitialised-read log on the merged ROM, the title -> HOME card at power-on: 83 reads, `US_MTICK` (`$6D-$6E`) and the screen bars buffer `ES_FGT_SCR_BARS` `$1369-$13B9` including `FGSC_BAR_DIRTY` (`fgt_screen.asm:256`). int24 and the musictest branch's ROM log **0** on the same drives (`audit1/restart_int24.log`, `bprobe_musictest.log` vs `restart_int25.log`, `rwprobe_int25.log`, `identity/e0_ntsc_int25.txt`). Cause: in the card states the menu tick runs `inc z:US_MTICK` (`menu.asm:487`) before `menu_page_enter` zeroes it (`menu.asm:357`), and once the card is down the NMI's `fgsc_bars_nmi` reads `FGSC_BAR_DIRTY` (`fgt_screen.asm:415`) and the buffer before `menu_load` sets them. On a real console that RAM holds whatever power-on left, so a non-zero dirty byte copies garbage words into the panel map rows in that VBlank; my captures show the screen black then and the rows rewritten before the page lights, so nothing visible was seen — but the outcome depends on power-on RAM. The frontend module's uninitialised-read test cannot see it: `get_uninitialized_reads` is "as of now", and these bytes are written later, so they drop out of the list | **fix** — zero `US_MTICK` and `FGSC_BAR_DIRTY` (or the bars block) before the card first arms, e.g. in the menu scene's init; and sample the uninitialised-read list during the card, not only at the end |
| F3 | LOW | **The card path's black-screen hold after STOP.** STOP on the music test loads `Song::BLANK`, which TAD reports as playing, so B (back) to HOME runs the full 45-frame fall of a silent song with the page lit (0.75 s of nothing happening) before the screen falls (`cap/3_home_from_title_bank` frames 0-43). Only reachable from the debug page | **accept** (debug-only); or treat BLANK as no song in `fgt_song_playing_l` so it takes the silent path |
| F4 | LOW | **`test_home_outside_a_debug_session_is_int24s` fails for a reason that is not a HOME change.** It compares all of VRAM with int24's, and the transitions branch re-placed the menu's maps. Region by region through each build's symbol map, HOME's picture, CGRAM, OAM and every displayed region are equal (§1); only off-screen leftovers differ. The test was right on the musictest branch and became invalid at the merge | **fix the test** — compare the symbol-mapped regions HOME displays (and the picture md5, already equal), not raw VRAM |
| F5 | LOW | The music test's own piece changes on the page cut the playing piece rather than fall on the curve. The spec's "every scene or bank change" is about leaving a screen; the music test spec asks A to play the chosen piece at once | **accept** (owner's music-test spec) |
| F6 | LOW | Proxy / weak assertions in `tests/test_fgt_transitions.py`: "screen up" reads the INIDISP **shadow** in work RAM (`ES_SM_NMI + 1`), not the picture; the confirm test's docstring says the effect is not cut, but only the 8-frame gap from key-on is asserted; the near-silence rule is linear (6 % of full), weak in dB terms. My picture and WAV checks agree with what the tests assume, so nothing is hidden today | **defer** — tighten when the module is next touched |
| F7 | LOW | Stale comments citing the removed `FGT_FRONT_BLOCK`: `game/forge_gt/menu_music.asm:36` and `:789` (the music test was written against int24's blocking reload; after the merge the return HOME goes through the card) | **fix** (comments only) |
| F8 | LOW | Engine voice's envelope shows on race frame 0 instead of 1 on the first start from the menu (NTSC); beeps and green on int24's frames (§3). Reported by the implementer | **accept** |

### Accepted decisions and flagged ambiguities, as resolved

- **Pause RESTART / EXIT skip the fall** (accepted): implemented as "no song
  playing -> level 0 at once" (`main.asm:598-606`); the pause stops the
  music, so the rule follows from driver state rather than a pause flag.
  Captured EXIT: no fall, screen out in 14 frames, card, HOME. Matches.
- **RESULTS -> EVENTS has no card** (accepted): the card arms only when a
  real common-data reload is pending (`Tad_IsLoadingCommonAudioData`), so a
  same-bank song change can never show it. Matches.
- **No wordmark on the card** (accepted): TM = BG2 + BG3 only. Matches.
- **The music test's bank loads after the merge** (the main merge risk):
  resolved by design — the page loads on its own, not through the card;
  only leaving the page (B to HOME) uses the card, and that works (§1).
- **The music test's "HOME unchanged outside debug"** — holds for what a
  player sees; the test that checks it needs updating (F4).
- **Lockstep "all leftover RAM"** — verified by counters: car 0's fields are
  never touched, cars 1-5 `DD0` / `DDD` are written before any read (§3).
- **`same_notes` re-alignment** — legitimate (§4).

### Not run / not covered

- As instructed: ending, pause_menu, intro, the full engine-audio module, and
  region beyond the budget tests.
- PAL: only the region budget tests ran on PAL; the captures, recordings,
  lockstep and countdown are NTSC.
- The card after the ending (ENDING -> HOME) was not captured; the ending
  clears its colour math on exit (`fgt_end.asm:589-590`), so the card's
  untouched CGADSUB / TS are clean there.
- Real hardware: none.
