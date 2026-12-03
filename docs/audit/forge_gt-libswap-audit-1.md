# SUPERFORGE GT: the library swap in the game, audit-1

This is an independent audit of `claude/fgt-libswap` at `1a71690a`, based on
`claude/fgt-int23` (`6c131123`). It checks the work against the goal, the
owner's rulings and the implementer's round-2 report. That report is the
`libswap/NOTES.md` in the resume folder, plus the branch's commits and
`docs/fgt/dx_paper_cuts_libswap.md`.

No code was changed. The audit measured every number here itself, in one of
three ways:
- on the Mesen2 lockstep core, with at most three emulator or pytest
  processes at once and one `SF_MESEN_HOME` per process;
- by compiling with the patched tad-compiler;
- from the checked-in data.

The comparison base is int23's ROM (`superforge_gt_int23_2b3a59a0.sfc`,
md5 `2b3a59a0…`). The audit's scratch tools are not committed. They are
named `<scratch>/…` below, and each one's method is described where it is
used.

**I cannot hear the game.** Every judgement about sound below is a
measurement. §7 says what the owner should listen for.

**Verdict: SHIP WITH ONE OWNER QUESTION (no HIGH findings).**
- **What holds:**
  - The two ROMs rebuild byte for byte.
  - Every claim I re-measured holds.
  - Races are frame-identical to int23 on two more races, one of them PAL,
    with the grid included.
  - No stored sample was edited.
  - All 44 effects resolve to int23's definitions in every bank.
  - The stings never reload.
- **A case the implementer never ran:** a race started while a front-end
  reload is still running. It is robust: the loader restarts cleanly, echo
  writes are off while it loads, and the song data is intact.
- **The one user-visible change nobody named (A1-1, MEDIUM):** while a
  front-end bank reloads (about 80 frames after title → menu, race → RESULTS,
  EXIT TO MENU and the ending's two loads), the menu's own sound effects are
  silent. int23 plays them. This belongs with the owner's pending
  `FGT_FRONT_BLOCK` decision. Everything else is LOW.

## 1. Re-run claims

### 1.1 The ROMs

`make forge_gt forge_gt_silent` at `1a71690a`, with
`FGT_TAD_COMPILER=<the patched tad-compiler>`, gives:

| build | md5 | against the claimed file |
|---|---|---|
| `build/forge_gt.sfc` | `430a6728aa95de66f91c0362711a6fa8` | `cmp` identical to `builds/superforge_gt_libswap2_430a6728.sfc` |
| `build/forge_gt_silent.sfc` | `6c6cdbc8af94138218447eab26609486` | `cmp` identical to `builds/superforge_gt_libswap2_silent_6c6cdbc8.sfc` |

- **Size and header.** Both images are 6,291,456 B. The ExHiROM header at
  `$40FFC0` is int23's byte for byte up to the checksum: map mode `$35`, ROM
  size `$0D`.
- **ROM free.** The map gives 6,019,874 B used and **271,582 B free**, as
  claimed. The audio segments take 100,300 B.
- **`make rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`:**
  - ROM0: 31,571 of 32,704 B, so **1,133 B free**.
  - FARCODE: 15,365 B free.
  - `forge_gt_silent.sfc: 48974 B of code identical`; the verdict is `ok`.
- **The silent export.** Its `tad_audio_banks.asm` puts `TADSF_BASE`,
  `Tad_Loader_Bin` (`$019100`) and `Tad_AudioDriver_Bin` (`$019174`) at the
  shipping export's addresses. The fixed 4 KB table head works.
- **Head usage.** The tables use 2,168 of the head's 4,096 B: 1,108 B of
  fixed tables and 1,060 B of chunk entries for 29 items.

### 1.2 Suites (pytest's summary line, verbatim)

All runs use `pytest -c /dev/null --rootdir .` with the repository's venv
pytest.

| run | result |
|---|---|
| `tests/test_fgt_audio_banks.py tests/test_forge_gt_audio.py tests/test_fgt_capture_silent.py` | `16 passed in 499.34s (0:08:19)` |
| `tests/test_forge_gt_intro.py tests/test_forge_gt_frontend.py tests/test_forge_gt_pause_menu.py` | `75 passed in 1916.85s (0:31:56)` |
| `tests/test_forge_gt_engine_audio.py -k "countdown or gain_ramp or every_music_channel or sends_state"` (7 of 49, the four A/B `every_music_channel` cases included; run in a private copy of the tree, because the module's `freeze` rebuilds `build/forge_gt.sfc`) | `7 passed, 42 deselected in 2183.73s (0:36:23)` |
| `tests/test_forge_gt_ending.py` (not run by the implementer) | `14 passed in 900.06s (0:15:00)`: every ending frame fits and never drops while the title bank reloads |
| `tests/test_forge_gt_max_modes.py` (not run by the implementer) | `23 passed in 757.77s (0:12:37)` |

### 1.3 Lockstep race identity against int23

I wrote an audit copy of the race tracer (`<scratch>/race_trace.py`):
- It runs `field_sweep.race(event, 0)` on each frozen build.
- On every race-scene frame it logs the phase, tick, timer, place,
  scene-manager phase and every car's whole record.

The comparator (`<scratch>/ident_cmp.py`) differs from the implementer's:
- It aligns the two builds on the race scene's first run-phase frame and
  compares from there.
- So the **grid (phase 0) is compared too**, not only counted.

The races are chosen to cover banks the implementer's four did not
(`race_f`, `race_d`):

| race | bank | console | frames compared | differing cells | green after int23's |
|---|---|---|---|---|---|
| ROOKIE CUP 3 (event 2) | `race_f` | NTSC | 10,002 (grid 200) | **0** | +66 |
| STREET CUP 3 (event 5) | `race_d` | PAL | 11,797 (grid 167) | **0** | +55 |

### 1.4 Static checks

- **`make cleanroom width-check tick-check time-check register map-check`:**
  every one exits 0.
  - Cleanroom: `clean (name tripwire only — NOT a completeness guarantee)`.
  - Register: `census matches the tree (209 dirs)`.
- **`audio_banks.py report`**, rebuilt here:

| bank | least free (B) |
|---|---|
| title | 4,588 |
| menu | 4,768 |
| race_a | 822 |
| race_b | 751 |
| race_c | 1,599 |
| race_d | 916 |
| race_e | 646 |
| race_f | 1,108 |

  The least is **race_e `lose`, 646 B**, as claimed. `tad-compiler check`
  on each of the eight bank projects reports "Project is valid and will fit
  in audio-RAM".

## 2. Criteria

| # | Goal or ruling | Verdict | Evidence |
|---|---|---|---|
| G1 | Per-group sample banks, `Tad_ReloadCommonAudioData`-style reload, bank-aware `LoadAudioData` | ✓ | See below |
| G2 | Reload only when the bank changes | ✓ | See below |
| G3 | All 44 effects unchanged | **partial** | See below |
| G4 | Front-end banks omit race-only samples only with proof that no front-end scene can trigger them | ✓ | See below |
| G5 | Races frame-identical to int23 (lockstep), apart from audio sub-frame timing | ✓ | See below |
| G6 | Scene transitions change only by the audio upload | ✓ with notes | See below |
| G7 | Title: first note frame 95, hook about 263, fade-up 260 | ✓ | See below |
| G8 | 6 MB, ExHiROM, mapping unchanged | ✓ | See below |
| G9 | Silent ROM builds and plays no music | ✓ | See below |
| G10 | Provenance recorded; `make cleanroom` passes; no retail names | ✓ (one stale count) | See below |
| R1 | No stored sample trimmed, downsampled or edited | ✓ | See below |
| R2 | Each race bank carries its own `win`/`lose`; a sting never reloads | ✓ | See below |
| R3 | `FGT_FRONT_BLOCK` one-place switch, front end as shipped | ✓ (not a finding) | See below |

**G1: per-group sample banks.**
- `vendor/tad/tad-audio.s:1579-1624`: `Tad_LoadSong` tests `Tad_SongMask`
  against the loaded bank. Only then does it set `RELOAD_COMMON_AUDIO_DATA`
  and the home bank.
- `assets/fgt_audio/banks_export/tad_audio_banks.asm:46-100`:
  `LoadAudioData` serves item 0 as `ES_TAD_BANKS`' common data. A song is
  served as `Tad_SongItem[song*16+bank]`.
- `tad-audio.s:699-858`: the chunk walk.

**G2: reload only on a bank change.**
- The masks in the export are:

| song id | mask |
|---|---|
| BLANK | `$FFFF` (never reloads) |
| win, lose | 252 (all six race banks) |
| every other song | its one bank |

- My probes saw a reload only on a bank change. RESTART RACE stays in state
  `$7C` with the bank unchanged (§4.3).

**G3: all 44 effects unchanged.**
- **The data is unchanged (✓, §3.2).**
- **Playback while a front-end bank reloads is not (✗):** see A1-1.

**G4: the front-end omission proof.** The test is at
`tests/test_fgt_audio_banks.py:117-168`, and my own sweep of every queue
site is in §3.3. Both hold.

**G5: races frame-identical.**
- §1.3: 0 differing cells, grid included, NTSC and PAL.
- §4.2: the countdown cues are on the same game frames. One cue's key-on
  lands 1 frame later, which is sub-frame timing (A1-4).

**G6: transitions change only by the upload.**
- Menu → race: +66 black frames on NTSC and +55 on PAL, measured.
- Title → menu: the screen arrives on int23's frame (+15 on both).
- The other front-end transitions: I measured the reload length (81 frames
  for RESULTS and EXIT TO MENU). The unchanged screen frames are the
  implementer's frame logs.
- One frame is missed at the EXIT TO MENU switch, under black (A1-2).
- The menu's effects are mute during reloads (A1-1).

**G7: the title's first note and hook.**
- `<scratch>/probe_boot.py` measures the first music note:

| console | int23 | libswap |
|---|---|---|
| NTSC | frame 95 | frame 95 |
| PAL | frame 91 | frame 91 |

- The PAL row is new; the implementer did not run it.
- The title bank's common data is resident in audio RAM by frame 300, at the
  656 B boot pace.
- The title MML's notes are int23's: the only diff is two `@` instrument
  lines. So the hook stays 168 frames after the first note.

**G8: 6 MB, ExHiROM, mapping.** See §1.1: the size and the header are
int23's.

**G9: the silent ROM.**
- `test_fgt_capture_silent.py` passes (part of the 16 passed).
- The ROM0 code is identical to the shipping build's. The loader and driver
  addresses are equal.

**G10: provenance, cleanroom, retail names.**
- The cleanroom check is clean.
- The library README has a row and md5 for each of the 26 files, and the
  test enforces the md5s. The README says "22 library instruments" where 23
  are now behind the files (A1-7).
- No local paths or e-mail addresses appear in the new docs, tools or
  `CHANGES.md` copies.

**R1: no sample edited.**
- All 26 shipped `.brr` match a file in the snapshot's `lib/` dirs by md5
  (§3.1).
- Every `.wav` a song borrows has the same entry as the committed effect
  entry.
- The race songs' projects and MML are the composer's byte for byte.

**R2: per-bank stings, no reload.**
- `banks.json`: each race bank lists `win`/`lose` from its own folder.
- The test asserts no state `$7B`/`$7D` and the same common bytes.
- At the real flag (§4.1), the common data is unchanged. The sting plays
  within 1 frame of int23's.

**R3: `FGT_FRONT_BLOCK`.**
- `game/forge_gt/forge_gt.inc:450` holds `FGT_FRONT_BLOCK = 0`.
- `game/forge_gt/scenes/menu.asm:118-132` is the block it switches.
- A1-1 adds a fact to the owner's question. The value 1 has never been run
  (A1-8).

## 3. Rules checks

### 3.1 No sample edited

- **The library files.** Each of the 26 files in `assets/fgt_audio/library/`
  was md5-matched against every `.brr` under the snapshot's `lib/` dirs
  (`library_swap_snapshot/proj/**/lib/`). All 26 match. For example:
  - `brass_section.brr` is `proj/lib/brass_section.brr`;
  - `clap.brr` is `proj/lib/clap.brr`;
  - `chord_*.brr` are `proj/race_*/lib/`.
- **What the songs name.** Every song project's instruments and samples
  point either at `../../library/*.brr` or at the game's own
  `../../samples/*.wav`:
  - `bell`, `sine`, `rumble`, `snare` and `tom` are the effects' samples.
  - Each of those 21 borrowed entries has every field equal to the
    committed effect entry, so tad-compiler encodes the same sample.
- **The front-end songs.** `title`, `garage` and `results` were compared
  against the swap snapshot's projects (`<scratch>/proj_cmp.py`):
  - their MML is byte-identical;
  - every entry is equal except the source path;
  - the sources are byte-identical;
  - the snapshot's projects also list `rumble`, which no song uses.
- **The race songs.** `race_a`..`race_f` were compared against the
  composer's `recomposed/race_*`:
  - the race MML, the `win` MML and the `lose` MML are byte-identical;
  - every entry is equal and its source byte-identical.

### 3.2 The 44 effects in every bank

I wrote `<scratch>/fx_check.py` for this. It reads each bank project the
export compiles (`build/fgt_banks/banks/<b>/`; `verify_committed()` holds
the committed export to these). For each bank it checks:
- the effects come in the committed order, and there are 44;
- every non-`set_instrument` line is identical to the committed
  `sound-effects.txt`, which the branch has not changed from int23;
- every `set_instrument*` line differs only in the instrument's name;
- that name resolves in the bank to an entry equal to int23's: every field
  but name, source and comment, and a byte-identical source file.

The front-end banks have one exception. Their 29 references to the 23
race-only samples (the engine voices, `engine_pack`, `squeal`, `rumble`)
resolve to `fx_absent`, as designed.

| bank | effects | references equal to int23 | to `fx_absent` |
|---|---|---|---|
| title, menu | 44 | 25 | 29 |
| race_a .. race_f | 44 | 54 | 0 |

There are 0 mismatches. In compiled bytes, the effects differ from int23's
only in instrument numbers, because each bank numbers its own table.

### 3.3 The front-end omission proof

**The test** (`test_fgt_audio_banks.py:117-168`) checks three things:
- every `SFX::<race-only>` is named only in files that only the race scene
  runs;
- `fgt_engine.inc` is included only there;
- outside those files, every store to `US_ENG_MODE`/`US_RIV_MODE` stores 0.

It maps scenes to files with `game.toml`'s per-scene features. The
textual mapping is a reasonable proxy, because the menu reaches far code only
through named thunks.

**My own sweep** looked at every effect-queue site in `game/forge_gt` and
`engine/features`:

| sites | what they queue |
|---|---|
| `title.asm:125,201` | `SFX::menu_select`, `final_lap` |
| `menu_sfx`, 30+ call sites | constant `menu_*` and `purchase` ids only |
| the ending's `fgen_sfx_l` | non-race ids |
| `main.asm:783,1044,1087` | `US_ENG_SFX` / `US_RIV_SFX`, only while the mode is 1 |
| the mode stores outside `fgt_snd` | 0 (`main.asm:769,811,1023,1230,1397-1398`, `fgt_pause.asm:465-466`) |

The mode is set to 1 only by `fgt_snd.asm:147-148`, which is race-only.

**Each front-end path:**
- **Title, garage, dealer, tune shop, options and results** run menu code
  only.
- **Pause** is race-scene code, and the race bank holds all 44.
- **The ending** is a menu page.
- **Debug/HOME** goes through the same title → menu edge.

I found no path that queues a race-only effect while a front-end bank is
resident.

**The reverse case cannot happen either.** A front-end bank is never resident
during a race, because the menu's exit blocks until the race bank is in.
That includes a race started mid-reload (§4.4).

## 4. User-visible invariants, re-derived

### 4.1 "A sting never reloads"

This means the music does not stop or wait at the flag.

**Method** (`<scratch>/probe_sting.py`):
- Event 1, RED MESA, which uses `race_e`. That bank has the least free
  space and the largest `lose`.
- Green + 60 frames with B held.
- For `lose`, the five rivals' `LAP` is pushed past the race's laps first,
  so the player finishes 6th.
- Then the player's `LAP` is pushed past, which brings the flag.

Frames are counted from the flag:

| | sting asked | driver playing it | first music note | common data in audio RAM |
|---|---|---|---|---|
| int23 `win` | +11 | +16 | **+32** | (one bank) |
| libswap `win` | +11 | +16 | **+32** | unchanged (no reload) |
| int23 `lose` | +11 | +13 | **+30** | (one bank) |
| libswap `lose` | +11 | +14 | **+31** | unchanged |

`win` is identical. `lose` is 1 frame later, because race_e's `lose` is
166 B against int23's 126 B, sent at 64 B a frame (A1-4).

### 4.2 "Races unchanged": countdown cues and engine

Method (`<scratch>/probe_racein.py`, event 4, NTSC): from the EVENTS A press
to the green, log the key-on frames of the effect voices (6 and 7) relative
to the green:

| | voice key-ons before the green |
|---|---|
| int23 | -228 (menu), -200, -178, **-119**, -58 |
| libswap | -294 (menu), -200, -178, **-118**, -58 |

- **The engine and the countdown cues** key on, relative to the green, on
  the same frames, except the second cue's key-on, which is 1 frame later.
  The game queues it on the same frame (the implementer's command-level
  grid listing agrees). The difference is the driver's tick phase after a
  differently timed song start: audio sub-frame timing.
- **The race song** now starts before the race scene. The song plays from +67
  in libswap against +14 in int23, measured from the A press.
  - In int23 the first music note keys on 8 frames into the fade-in and is
    audible 2 frames later.
  - In libswap it keys on 5 frames *before* the fade-in begins, and is
    audible 1 frame into it.
  - So the race song's first ~6 frames are muted, and its first bar ramps
    with the fade (A1-3).

### 4.3 Transitions the implementer did not measure

**RESTART RACE** (`<scratch>/probe_front.py`, event 0, NTSC):
- The pause asks for the race's own song, which is in the loaded bank.
- The trace goes PLAYING → `$7C` (WAITING_FOR_LOADER_SONG) → `$7F` → PLAYING,
  and the bank stays at 2. **There is no common-data reload.**
- From the A press to the green is **235 frames on both ROMs.**
- The song's load takes 11 frames (`$7C` at +9, PLAYING at +20) against
  int23's 3 (+9 to +12). The race's slice is now 384 B against 512 B, and
  race_a's data is larger.
- At the fade-in's end (+35), int23 has 3 music voices sounding and
  libswap has 0. So the restarted race's music starts about 8 frames later
  than int23's (A1-4). The game frames are identical.

**EXIT TO MENU:** see §4.4 and A1-1/A1-2.

**Race → race via the next event:** this is RESULTS → EVENTS → race, the
same two reloads as the implementer's `loads_main` measured.

**PAL title:** see §2 G7. First note 91 on both ROMs.

**The ending:** its suite (§1.2) checks the following on every ending frame:
- the ending's tick never drops a frame;
- the main loop's stamp stays inside the frame.

  These checks now run with the menu → title-bank reload in progress. All
  14 pass, the unskipped MAX 9X ending included.

**MAX levels:** see the max-modes suite in §1.2. The race audio path does not
depend on the level.

**Debug mode:** `test_a_debug_session_exits_and_restarts_without_touching_the_battery`
is in the 75 passed.

### 4.4 A race started while a front-end bank still reloads (not measured by the implementer)

- **Why it is reachable.** EXIT TO MENU lands on EVENTS with the cursor on
  an event. Pressing A there within the ~80 frames of the race → menu reload
  starts a race while the loader is mid-transfer of the menu bank. The
  menu's exit then calls `Tad_LoadSongIfChanged(race)`. That sets a new bank
  and `RELOAD`, and sends SWITCH_TO_LOADER in the middle of a common-data
  transfer. Upstream TAD avoids sending SWITCH_TO_LOADER in that state for a
  song-only request.
- **Method** (`<scratch>/probe_midreload*.py`):
  - from event 0's race and from event 3's (race_b, whose 16 KB echo
    buffer sits at `$C000`), EXIT TO MENU;
  - then A pressed K frames after the menu scene arrives, for K = 0, 20, 40
    and 60.
  - K = 60 lands just as the menu bank's common data completes: state
    `$7C`.
- **Results:**
  - K = 0 falls in the fade-in, where the menu takes no input. That is
    int23's behaviour too.
  - **In every other case:**
    - the loader restarted;
    - the race scene arrived 83 frames after A;
    - the countdown ran to the green;
    - audio RAM held race_a's common data byte for byte.
  - With K = 40 from race_b, race_a's song data was intact at
    `$BC26..$C274`. That region overlaps race_b's old echo buffer from
    `$C000`, and it survived because the S-DSP's FLG read `$E0` on every
    loading frame: echo writes off. ESA stayed at the old `$C0` until the
    new song set `$D8`.

  **No hang, no wrong bank, no corruption.**

## 5. Audio-RAM edge cases

**Echo against the larger common data.**
- The echo buffer sits at `$10000 - EDL*2048`. Each bank's common data plus
  song plus echo leaves ≥ 646 B, according to both the tool's accounting and
  `tad-compiler check`.
- **The tightest case** is race_e `lose`:
  - its common data ends at `$BCD4`;
  - the song ends at `$BD7A`;
  - the echo starts at `$C000`.
- **The largest common data** is title's, ending at `$BF2E`. The title song
  ends at `$C5B4`, and the title's echo starts at `$C800`.
- **Old echo buffers during a reload.** FLG is `$E0` while loading (§4.4), so
  an older song's buffer cannot overwrite new data. Even so, no normal
  transition puts new data under the previous song's echo:
  - every race bank is entered from a menu-bank song;
  - the menu songs' echo starts at `$C800`/`$D000`.

**The silent build's loader address.** The silent export's head is the same
fixed 4 KB, so it equals the shipping build's (§1.1). rom0-check proves the
code identical.

**`<name>__<song>` renaming.**
- `audio_banks._same` compares the private `_abs` path, which is never
  normalised. So every same-named entry from two different directories is
  "different".
- That causes two kinds of duplicate:
  - the effect copies `<name>_sfx`, as in the paper cut;
  - **nine `__results` duplicates in `menu`** (garage against results:
    `kick`, `snare`, `tom`, `cymbal`, `shaker`, the hats, `lead_saw_round`,
    `gtr_power`, `guitar_mute`), which the paper cut does not name.
- In every case the renamed entry is byte-identical to the one it
  duplicates, so **no song picks a wrong entry.**
- `<scratch>/same_fix.py` rebuilt every bank with `_abs` ignored:

| bank | shipped | with the fix |
|---|---|---|
| menu | 39,710 B, 33 entries | 39,630 B, 23 entries |
| race banks | — | 16-24 B smaller |
| title | 44,614 B | 44,614 B (unchanged) |

  The implementer's measured cost is right. The BRR is stored once (A1-5).

**The fixed 4 KB table head.**
- 2,168 B of 4,096 B are used, so 1,928 B are left.
- The export refuses to build past the head
  (`audio_banks_export.py:262-265`).
- Item indices are bytes with `$FF` meaning "none", and the export refuses
  more than 255 items.

**`LoadAudioData` reads `ES_TAD_BANKS` as a word.** It relies on
`ES_TAD_BANKS+1` staying 0.
- `main.asm:1381-1384` zeroes all 8 bytes at boot.
- After that, every write to the bank is A8 (`main.asm:1388`,
  `tad-audio.s:1614`), so the byte stays 0.
- `@Common` masks it anyway.

**Where the bank state lives.** `ES_TAD_BANKS` is an allocator claim at
`$1EF0-$1EF7`, below TAD's `.bss` at `$1F00`. The stack top is `$01FF`.

## 6. Deviations and findings

| id | severity | finding | recommendation |
|---|---|---|---|
| **A1-1** | **MEDIUM** | **Silent menu effects during a front-end reload.** For the ~80 frames of every front-end bank reload, the menu's sound effects do not play: the cursor, select, back and deny sounds. The reloads come after title → menu, race → RESULTS, pause → EXIT TO MENU, RESULTS → the ending (title bank) and the ending → HOME. The driver is in its loader, and TAD drops the queued effect when the load ends (`tad-audio.s:1321`). **Measured:** DOWN on DRIVERS, 5 and 25 frames after the menu's fade-in, gives an effect-voice envelope peak of 121 and 58 on int23 and **0 and 0 on libswap**. 200 frames later both ROMs play it. In int23 the same window was a song-only load of a few frames. The NOTES describe the front-end choice as "music starts late, screen live" but do not mention this. | **Owner decision, folded into `FGT_FRONT_BLOCK`.** Value 1 (the screen waits for the reload) removes it. Value 0 keeps a live screen whose first second is mute. There is no fix inside TAD, because effects cannot play while the loader runs. Add this fact to the owner's question. |
| A1-2 | LOW | **One missed frame at the EXIT TO MENU switch.** The main loop misses one frame there: its stamp count is 0, 0, 2 over frames 0-2. The reload began in the race's fade-out, so the switch frame also carries a full 512 B slice, about 164 lines. The screen is black (fade level 1), so the delay is not visible. int23 has none. Title → menu and race → RESULTS fit every frame, with the latest line 175 against int23's 169-173. | Accept. If it matters, use a smaller slice on the switch frame. |
| A1-3 | LOW | **The race song starts before the fade-in.** It starts during the menu's exit, 13 frames earlier relative to the race than in int23. Its first note keys on 5 frames before the fade-in and is muted for ~6 frames, then ramps with the screen. In int23 it keyed on mid-fade. | Accept. Tell the owner, in case a race song's downbeat sounds clipped. |
| A1-4 | LOW | **Sub-frame and upload-timing differences.** `lose` plays 1 frame later than int23's (166 B against 126 B at 64 B a frame). The second countdown cue keys on 1 frame later, though it is queued on the same frame. After RESTART RACE the song's load takes 11 frames against 3, so its music starts about 8 frames later. Game state is identical in every case. | Accept. To restore RESTART's music timing, raise the slice back to 512 for the song-only load. |
| A1-5 | LOW | **`_same` compares the private `_abs` path,** so every cross-directory entry duplicates. The nine `__results` duplicates in `menu` are not in the paper cut, which names only the effect copies. The cost is as measured (80 B in `menu`, 16-24 B per race bank) and no wrong entry results. | Defer, as the implementer proposes: fix with the next re-export, and correct the paper cut's description then. |
| A1-6 | LOW | **Some test tolerances were widened.** In the engine-audio A/B tests, tick deltas are now `{-2..2}` after a per-song offset ≤ 2 with a span ≤ 3, and frames where either build loads are skipped. `test_forge_gt_audio`'s fade bound went from 60 to 150. Each change has a written reason. The fade test's comment still says "about 56 frames for the old bank", but the old bank is retired. | Accept. Fix the stale comment. |
| A1-7 | LOW | **A stale count in the library README.** It says "All 22 library instruments behind the files here pass", but 23 distinct instruments now stand behind the 26 files (`clap` was added this round). I did not independently re-check `clap`'s novelty-gate pass. | Fix the count. Cite the gate's output for `clap`. |
| A1-8 | LOW | **Not run by anyone.** `FGT_FRONT_BLOCK = 1` on the emulator; real hardware; a listening pass on the six recomposed race banks. The 21 recordings are compared with the composer's own renders on whole-song octave bands. That shows the ROM plays the composer's data, not that the recomposition is faithful to the swap. That question is the owner's ear. | Before offering the owner value 1, boot it through title → menu → race once. Send the owner the 21 recordings to listen to. |

There are no HIGH findings.

The implementer flagged the following, and I resolved each:
- **The duplicate entries:** confirmed and quantified (A1-5).
- **The far/absolute ld65 warnings** on `Tad_Loader_Bin` /
  `Tad_AudioDriver_Bin`: they are present on both links. The ROM boots, and
  the code-identity check passes. I accept them.
- **The PAL first note:** now measured (G7).
- **`FGT_FRONT_BLOCK`:** the owner's decision, with A1-1 added.

## 7. What the owner should listen for

1. **Any menu entered right after a race or the title.** Press a direction
   within the first second. libswap is silent where int23 clicks (A1-1).
2. **The first bar of each race song** as the grid fades in. Check whether
   the downbeat is clipped (A1-3).
3. **The six race banks against the swap.** These are the composer's
   re-arrangements, and nobody has listened to them yet.
