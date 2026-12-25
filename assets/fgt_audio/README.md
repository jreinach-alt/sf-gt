# `assets/fgt_audio` — SUPERFORGE GT music and sound effects

> **Working notes.** We wrote this for ourselves while building the game. It's long,
> and parts of it are out of date. For the short version, read
> [How the sound was made](../../docs/sound.md).

One Terrific Audio Driver (TAD) project, `fgt.terrificaudio`: 52 synthesised
samples (31 instruments and effect sources, the 20 engine voices and the
rivals' two-engine pack), seventeen songs (the last six, `race_g` .. `race_k`
and `race_m`, one- or two-bar stand-ins that only give the music fold's
songs their ids: the songs play from `songs/<song>/`, "Sample banks"), 46
sound effects (the ending's
`firework` the 44th: a low-priority burst, before the rivals in their
class; the new tracks' `splash` — the water's fish-out — and `cone_bonk`,
race-only, made of the tom and the snare's noise the race banks already
hold), and its `ca65-export` (`export/`). Built and checked with
`tad-compiler` at the vendored pin (`822164b`) **with SuperForge's three
driver patches applied** — GT's driver is a marked fork of TAD, see
`vendor/tad/README.md`.

**Since the library swap (branch `claude/fgt-libswap`) the ROM plays its songs
from SAMPLE BANKS** ("Sample banks" below), every song on the instrument
library (`library/`):

- `songs/<song>/` holds the songs: `garage` and `results` as the owner's
  swap left them, but for their softer leads (2026-12-23, `library/README.md`); `title` as the recomposed title the owner chose (int24:
  six voices derived from the library, `library/README.md`); and the six
  race songs as the composer recomposed them to fit, each with its own `win`
  and `lose` (`race_f`: SAKURA RING's J-pop song, int24; `race_e`: PINE
  RIDGE's guitar-pop song with its own two stings, int27, the owner's choice,
  `songs/race_e/CHANGES.md`; `race_b`: NEON HARBOR's dark synth-pop song with
  its own two stings, int29, the owner's choice,
  `songs/race_b/CHANGES.md`); and, folded with the new circuits (the music
  fold, each in a NEW bank at the end of the list, each with its own two
  stings): `race_g`, RUNWAY 27's instrumental guitar rock over a funk rhythm
  section (`songs/race_g/CHANGES.md`); `race_h`, MAPLE KNOT's riff-driven
  hard rock (`songs/race_h/CHANGES.md`); `race_i`, GREYWALL DAM's mechanical
  electronic pop (`songs/race_i/CHANGES.md`); `race_j`, ICE MIRROR's
  atmospheric electronic dance-pop (`songs/race_j/CHANGES.md`); `race_k`,
  SEVEN ARCHES' cinematic jazz-funk (`songs/race_k/CHANGES.md`); and `race_m`,
  NEON HARBOR's early-1990s acid techno with its hook on an electric guitar,
  which replaces `race_b` there (`songs/race_m/CHANGES.md`; its voices are
  derived from the library, `library/README.md`). `race_b` stays in the ROM,
  in its own bank, played by no circuit.
- `banks.json` says which songs share a set of samples.
- `banks_export/` is what the ROM links.

**What stays here, and what does not.**

- This project (`fgt.terrificaudio`, `sound-effects.txt`, `samples/`) is still
  the source of the 46 effects and their samples.
- `export/tad_audio_enums.inc` is the game's song and effect ids.
- The old voices' songs (`mml/`) and `export/tad_audio_data.*` are no longer
  in the ROM.

## Provenance — everything is synthesised here

**No sampled, recorded, downloaded or ripped audio is used.** Every wav under
`samples/` is computed by [`tools/fgt/gen_audio_samples.py`](../../tools/fgt/gen_audio_samples.py)
(numpy + standard library, fixed seeds, byte-for-byte reproducible). Every
song in `mml/` and every effect in `sound-effects.txt` was written for this
game; no melody, bass line, progression-with-melody, drum signature or sample
is taken from any existing game or recording.

**The library voices** (`library/`, played by the songs under `songs/`) are
synthesised from numbers in the sibling dungeon-crawler project and copied
here with their checksums (`library/README.md`). The library's recipes are
computed from numbers alone: sizes and envelope figures measured from retail
titles' sample sets, kept as measurements only, never as sample data, and
cited acoustic facts. Each library sample passed a novelty gate against the
samples of that survey.

The generated `export/tad_audio_data.asm` carries tad-compiler's Unlicense
header; the loader and driver binaries inside `export/tad_audio_data.bin` are
Terrific Audio Driver code (Zlib, © Marcus Rowe) — the driver ALTERED by
`vendor/tad/patches/0001`, `0002` and `0003` (`SET_CHANNEL_DETUNE`,
`SET_SFX_PITCH` and the effect-channel status ports, `SET_SFX_VOLUME` and a
low-priority effect's giving way; `TAD_IO_VERSION` 23), and marked as such
there.

## Regenerating

```bash
# 1. samples (deterministic; the engine voices come from tools/fgt/engine_voices.py)
python3 tools/fgt/gen_audio_samples.py assets/fgt_audio/samples

# 2. the engine voices' effects in sound-effects.txt and their entries in
#    fgt.terrificaudio (samples list, export order) (deterministic)
python3 tools/fgt/engine_voices.py audio assets/fgt_audio

# 3. tad-compiler at the pin WITH THE FORK'S PATCHES (once, ~1 min). Built
#    from the bare pin, the export asserts TAD_IO_VERSION 20 against GT's API
#    at 23 and ld65 refuses the link by name.
git clone https://github.com/undisbeliever/terrific-audio-driver.git /tmp/tad
git -C /tmp/tad checkout 822164b
git -C /tmp/tad apply vendor/tad/patches/0001-set-channel-detune.patch
git -C /tmp/tad apply vendor/tad/patches/0002-set-sfx-pitch.patch
git -C /tmp/tad apply vendor/tad/patches/0003-set-sfx-volume.patch
cargo build --release --manifest-path /tmp/tad/Cargo.toml -p tad-compiler

# 4. the export, from assets/fgt_audio/
/tmp/tad/target/release/tad-compiler ca65-export --lorom \
    --segment AUDIO_DATA0 \
    -a export/tad_audio_data.asm \
    -b export/tad_audio_data.bin \
    -i export/tad_audio_enums.inc \
    fgt.terrificaudio
```

Commit the three export files together. `tad-compiler check fgt.terrificaudio`
re-runs the audio-RAM check for every song without writing anything. (Verified
on this tree: a fresh clone of the pin with the three patches builds a
compiler that reproduces the checked-in export byte for byte.)

The ROM's per-car engine tables (`fgt_engine.inc`: each car's pitch curve,
its four effect ids, the TURBO / EXHAUST part masks) are not checked in: the
ROM build makes them (`tools/fgt/engine_voices.py inc`) from the engine data
and the catalogue.

The review renders and measurements (not needed by the build):

```bash
bin=$(tools/fgt/audio_render/build.sh /tmp/tad /tmp/fgt_render)
python3 tools/fgt/audio_review.py     "$bin"     # songs  -> review/*.wav, metrics.txt
python3 tools/fgt/audio_review_sfx.py "$bin"     # effects -> review/sfx_*.wav, metrics_sfx.txt
python3 tools/fgt/engine_review.py "$bin" DIR    # every engine voice: sweeps, laps -> DIR
```

(`fgt-render` built against the PATCHED clone: its scripts take `frame cmd ID
P0 P1` lines, so the engine renders send the real `SET_SFX_PITCH` commands,
and the rivals' renders the real `SET_SFX_VOLUME` ones.)

`fgt-render` runs the real SPC700 driver binary on TAD's own S-SMP/S-DSP
emulator crate and models the CPU-side queue (one effect per frame, lowest id
wins), so the wavs are what the console would play.

## Sample banks

The audio CPU holds one set of samples and effects at a time (TAD's "common
audio data") with one song on top of it. One set for every song no longer
fits once songs use the instrument library: a library song's samples are
31-39 KB on their own. So the ROM holds several sets, **banks**, and the
driver reloads the common audio data when a song needs another bank.

- **`banks.json`** lists the banks in order. Each bank names its songs and
  its effects: `race` means every effect with its own sample; `front` means
  the title, garage and results banks, which leave out the samples that only
  race effects use (the engine voices, the rivals' pack, `squeal`,
  `rumble`). The front-end banks keep every effect's id, and the effects
  that would use a missing sample point at one silent block instead.
  `tests/test_fgt_audio_banks.py` checks from the source that no title or
  menu code path can queue any of those effects.
- **Songs in several banks.** A song may be listed in several banks. It plays
  in whichever bank is loaded if that bank holds it. Otherwise it reloads its
  *home* bank, the first one that lists it.
- **`song_dirs`** maps a song to its directory under `songs/`: its MML and
  a TAD project naming its instruments (sources relative to the directory;
  the library files under `library/`). A song with no entry would play its
  old voices from this project (`base_all` puts this whole project in a bank;
  no bank does today).
- **A bank's own version of a song:** a bank's song entry can be
  `{"name": "win", "dir": "songs/race_a", "mml": "win_race_a"}`. That bank
  plays its own `win`, written on its own voices, under the id the game
  queues. Every race bank holds its own `win` and `lose` this way, so the
  flag's sting never reloads.
- **Building a bank.** `tools/fgt/audio_banks.py` writes each bank's TAD
  project under `build/fgt_banks/`. The project holds the songs'
  instruments plus all 46 effects from `sound-effects.txt` with their own
  samples. An effect's sample that shares a name with a different song
  instrument is renamed `<name>_sfx`; two songs that tune one name
  differently get `<name>__<song>` on their `@` lines (no note changes).
  The tool then compiles each bank and measures every song's audio RAM:
  `free = 65536 - 4328 (driver) - common - song - echo`, at least 512 B.
- **The export.** `audio_banks.py export` writes `banks_export/`: the
  `LoadAudioData` callback, the tables and one `.bin` per ROM region.
  - **Chunks.** Each item (a bank's common data, a song's data as compiled in
    that bank) is stored as a list of chunks. A run of bytes two items share
    is in ROM once: today 135 KB of compiled data takes 96 KB of ROM.
  - **The loader.** The CPU-side loader walks the list within its byte
    budget per frame (`vendor/tad/tad-audio.s`, `TAD_SUPERFORGE_CHUNKS`).
  - **The checks.** The export reads every item back through its chunks and
    compares it with the compiler's bytes. It also checks the loader's seam
    rules: every chunk except an item's last is even-sized, and two
    consecutive words never carry the same spinlock value.
  - **The ROM windows.** It fills windows 1-2 first, then 121-124
    (claims of `engine/features/fgt_tad_rom`). (189, 126, 188 and 190 were
    claimed too and never filled: the new tracks' third sky window took the
    first, in nt8 the title's evening the next two, with the owner's leave,
    and the opening the last: 190 is the code bank of the enhanced, MSU-1
    build, `engine/features/fgt_msu1_rom`, and empty in the standard one.)
- **Load paces** (`game/forge_gt/forge_gt.inc`). From power-on the title's
  bank loads at `FGT_BOOT_SLICE` 304 bytes a frame, and the title's first
  note follows the load: `ceil(common / slice) + ceil(song / slice)` frames
  of it, which must be 72 for frame 95 (91 on PAL; the hook then lands at
  262 / 230, on the intro's choreography). int24's title bank is 19 KB, so
  no single slice gives exactly 72; `banks.json` pads it with 51 BRR blocks
  of silence nothing plays (`"boot_pad"`, appended as the bank's last
  sample, so no other source number moves): 64 + 8 frames. `report` prints
  the line. A title change that moves either part needs the slice or the
  pad re-tuned; `test_fgt_audio_banks.py` pins frame 95. Menus load at `FGT_SONG_SLICE` 512, and the sting
  at the flag at `FGT_STING_SLICE` 64.
- **Menu to race: the reload finishes before the race starts.** The menu's
  exit runs the loader flat out (`FGT_BLOCK_SLICE`) until the race's song
  plays. It then waits for the driver's first status report and for a
  vertical blank, so the race is entered on the same frame whatever
  sub-frame the loader's last handshake fell on. The screen is blank and
  NMI masked, and the whole wait is about 67 frames for a race bank. So
  the race scene starts with the driver running, as before. A reload run over the grid's frames instead lost the countdown's
  first beep and held the engine back 90 frames.
- **A load in the race scene before the green.** RESTART RACE's song (the
  same song, in the loaded bank) loads at `FGT_SONG_SLICE` 512, as in
  int23. Only a bank reload there (a race the menu's exit did not hand a
  load to) runs at `FGT_RACE_SLICE` 384, what the grid's frames can afford.
- **The flag's sting has to be in the race's own bank.** It loads at 64
  bytes a frame while the race runs on. A bank reload there would take
  about ten seconds, longer than the run home. So every race bank holds its
  own `win` and `lose`, and `tests/test_fgt_audio_banks.py` asserts that a
  sting asked for in its race's bank never reloads.
- **`FGT_FRONT_BLOCK`** (`game/forge_gt/forge_gt.inc`, **1** since round 3)
  is one switch for the front end's five bank reloads: title -> menu,
  race -> RESULTS, EXIT TO MENU, RESULTS -> the ending and the ending ->
  HOME. At 1 each finishes behind the black: the menu's enter for the
  first three, the blanked page reload for the ending's two (only when the
  loader is reloading common data: `Tad_IsLoadingCommonAudioData`, a
  SUPERFORGE FORK call). The new screen comes up about 47-52 frames later
  and its menu sounds play from its first frame; the music keeps int23's
  timing against the fade-in (within 2 frames). At 0 the menu comes up at
  once, its music about 80 frames late, and its effects silent until the
  reload is done: the driver plays no effect while its loader runs
  (audit-1 A1-1). `tests/test_fgt_audio_banks.py` holds 1.

```bash
python3 tools/fgt/audio_banks.py check DIR [DIR ...]   # song directories as one bank
python3 tools/fgt/audio_banks.py report                # every bank of banks.json
python3 tools/fgt/audio_banks.py export                # -> banks_export/ (commit it)
```

`check` also accepts `old:SONG`, the old-voice version of a song.

## Capture-only silent-music build

**For recording trailer footage with effects-only audio. Never the shipping
ROM.** `build/forge_gt_silent.sfc` is the game with every song silent and
every sound effect (the engine, the squeals, contacts, rumbles, the countdown,
the menu blips, the jingles that are effects) exactly as it ships:

```bash
make forge_gt_silent FGT_TAD_COMPILER=<the patched tad-compiler>
```

(`FGT_TAD_COMPILER` can be left off when the patched compiler is at
`~/toolchains/tad-sf/tad-compiler` or on `PATH`.)

- **What it builds.** `audio_banks.py export --silent` builds every bank of
  `banks.json` under `build/fgt_banks/silent/`. The committed files are never
  touched.
  - Every instrument the songs name (parsed from their `@` definition lines)
    points at ONE silent sample: 16 zero samples, looped at 0, with every
    pitch range and rate kept.
  - Every instrument an effect names (parsed from `sound-effects.txt`'s
    `set_instrument*` lines) stays on its real sample. Where an effect
    shares a name with a song instrument, the effect's copy is `<name>_sfx`.
- **The ids and the code are the shipping ones.** The banks, the songs, the
  effects and their export order are the shipping ones, so the ids match.
  The ROM is `make forge_gt`'s own code object linked with the capture
  banks' audio data (`build/fgt_silent_tad_data.o`), and `make forge_gt`'s
  output is unchanged by the target.
- **The compiler is checked first.** The build re-exports the committed
  banks and stops unless that reproduces `banks_export/` byte for byte.
- **What you hear.** The music voices still key on, run their envelopes and
  follow the song: the game's music commands, its fades and the effects'
  ducking of G and H all behave as shipped. They output zeros.
- **Timing differs.** The capture banks are smaller (37 KB of ROM against
  96 KB), so a bank loads sooner and footage does not line up frame for
  frame with the shipping ROM.
- **The test.** `tests/test_fgt_capture_silent.py` checks the mapping on
  every bank. With the compiler available, it builds the ROM and reads the
  S-DSP on the title (music voices live, every output 0) and in the menu
  (the blips sound).

## Numbers

The banks' audio RAM, per song (`python3 tools/fgt/audio_banks.py report`;
free = 65,536 - 4,328 - common - song - echo; measured on the music fold's
tree, with `splash` and `cone_bonk` in every race bank: each bank's common
data 48 B larger than its composer measured, every free figure 48 B
smaller). The figures after this table
are this project's own export (`export/`: the old voices), no longer in the
ROM.

| bank | effects | song | common | song data | echo | free |
|---|---|---|---|---|---|---|
| `title` | front | `title` | 19,347 (459 B of it `boot_pad`) | 2,398 | 10,240 | 29,223 |
| `menu` | front | `garage` | 38,696 | 2,394 | 14,336 | 5,782 |
| `menu` | front | `results` | 38,696 | 640 | 12,288 | 9,584 |
| `race_a` | race | `race_a` / `win` / `lose` | 43,886 | 1,614 / 276 / 164 | 10,240 / 12,288 / 16,384 | 5,468 / 4,758 / 774 |
| `race_b` | race | `race_b` / `win` / `lose` | 37,674 | 1,934 / 248 / 106 | 14,336 / 14,336 / 14,336 | 7,264 / 8,950 / 9,092 |
| `race_c` | race | `race_c` / `win` / `lose` | 43,143 | 1,384 / 276 / 130 | 10,240 / 12,288 / 16,384 | 6,441 / 5,501 / 1,551 |
| `race_d` | race | `race_d` / `win` / `lose` | 43,792 | 1,042 / 276 / 164 | 10,240 / 12,288 / 16,384 | 6,134 / 4,852 / 868 |
| `race_e` | race | `race_e` / `win` / `lose` | 41,831 | 2,154 / 288 / 202 | 12,288 / 12,288 / 12,288 | 4,935 / 6,801 / 6,887 |
| `race_f` | race | `race_f` / `win` / `lose` | 43,333 | 3,830 / 276 / 126 | 10,240 / 12,288 / 16,384 | 3,805 / 5,311 / 1,365 |
| `race_g` | race | `race_g` / `win` / `lose` | 38,188 | 6,502 / 686 / 206 | 12,288 / 12,288 / 12,288 | 4,230 / 10,046 / 10,526 |
| `race_h` | race | `race_h` / `win` / `lose` | 35,817 | 6,252 / 446 / 234 | 12,288 / 12,288 / 12,288 | 6,851 / 12,657 / 12,869 |
| `race_i` | race | `race_i` / `win` / `lose` | 27,419 | 3,142 / 400 / 172 | 28,672 / 28,672 / 28,672 | 1,975 / 4,717 / 4,945 |
| `race_j` | race | `race_j` / `win` / `lose` | 34,436 | 5,008 / 394 / 192 | 14,336 / 14,336 / 14,336 | 7,428 / 12,042 / 12,244 |
| `race_k` | race | `race_k` / `win` / `lose` | 42,284 | 5,318 / 500 / 230 | 12,288 / 12,288 / 12,288 | 1,318 / 6,136 / 6,406 |
| `race_m` | race | `race_m` / `win` / `lose` | 23,403 | 1,592 / 520 / 224 | 14,336 / 14,336 / 14,336 | 21,877 / 22,949 / 23,245 |

The export: 335,774 B compiled, 114,567 B in ROM (int24: the title's
derived voices are its own, shared with no other bank, so the ROM holds
13 KB more although the compiled total is smaller; PINE RIDGE's int27
bank is 1.6 KB smaller compiled and takes 1.2 KB more of ROM, sharing less
with the other race banks; NEON HARBOR's new bank is 4.6 KB smaller
compiled and takes 2.2 KB less of ROM: 340,359 and 116,788 B before it).
With the music fold's six banks (`race_g` .. `race_k`, `race_m`; fourteen
banks in all): 560,225 B compiled, 146,887 B in ROM. With the five extended
songs folded after it (`race_g` .. `race_k`; `race_i`'s bank also gives its
song a `rim` instrument on the resident rim sample, +8 B common): 569,714 B
compiled, 156,376 B in ROM. With the front end's softer leads (2026-12-23,
`docs/fgt/soft_leads.md`: `garage` and `results` on the title's saxophone
and a softly played clarinet, 1,062 B less of menu common data): 568,652 B
compiled, 155,859 B in ROM. Windows 1-2 hold 65,272 of 65,280 B, 121-124
90,587 of 131,072 B: 40,493 B of the audio windows left (138,024 B until nt8
gave 126 and 188 to the title's evening, then 73,261 B until the opening took
190, empty until then, for the enhanced build's code). The ROM's size and mapping are
unchanged.


| | |
|---|---|
| `export/tad_audio_data.bin` | **51,579 B** (the forked driver 3,366 B of it; 51,138 before the ending's `firework`, +47 B; 51,185 before `splash` and `cone_bonk`, +48 B; 51,233 before the music fold's six id stand-ins, +346 B) |
| common audio data (every sample + every effect) | 34,542 B, loaded at ARAM `$10E8` |
| … of which BRR samples | 32,976 B (52 samples; the 20 engine voices 5,760 B, the rivals' pack 2,304 B) |
| … the rest: sound effects, their tables, the directory, the pitch table | 1,566 B (43 effects; the ending's 44th added 47 B) |
| pitch table | 123 of 256 entries |

**The export needs two ROM banks.** The generated `.asm` puts the
`LoadAudioData` routine (51 B) and the first `$7FCD` bytes of the `.bin` in
segment `AUDIO_DATA0`, filling that bank exactly, and the remaining `$47F5`
(18,421) bytes in segment **`AUDIO_DATA1`**. It link-asserts that both
segments start at `$8000` and that `AUDIO_DATA1` is in the bank **immediately
after** `AUDIO_DATA0` (`LoadAudioData` computes the bank by adding to
`AUDIO_DATA_BANK`). So the linker config must map two adjacent LoROM banks,
and the `tad_rom` claim becomes two adjacent whole windows (65,536 B). The
second bank has 14,347 B free for growth.

Audio RAM is 65,536 B; the driver and its variables end at `$10E8` (4,328).
Per song (`tad-compiler` checks each; all fit):

| song | song data | echo buffer | ARAM end | free |
|---|---|---|---|---|
| `title` | 1,756 | 10,240 (80 ms) | 50,866 | 14,670 |
| `garage` | 2,376 | 14,336 (112 ms) | 55,582 | 9,954 |
| `race_a` | 1,478 | 10,240 (80 ms) | 50,588 | 14,948 |
| `race_b` | 1,186 | 16,384 (128 ms) | 56,440 | **9,096** |
| `race_c` | 1,364 | 10,240 (80 ms) | 50,474 | 15,062 |
| `race_d` | 1,022 | 10,240 (80 ms) | 50,132 | 15,404 |
| `win` | 276 | 12,288 (96 ms) | 51,434 | 14,102 |
| `lose` | 126 | 16,384 (128 ms) | 55,380 | 10,156 |
| `results` | 630 | 12,288 (96 ms) | 51,788 | 13,748 |
| `race_e` | 1,382 | 12,288 (96 ms) | 52,540 | 12,996 |
| `race_f` | 1,486 | 10,240 (80 ms) | 50,596 | 14,940 |

The tightest song (`race_b`) leaves 8.9 KiB (the engine voices took 5.5 KiB
of what the ladder's one sample left, the rivals' pack and effects 2.5 KiB
more). (The common data is 2,534 B larger than before the rivals; every
song's figures moved by exactly that — the songs are unchanged.)

## Integration notes

- **Stereo.** `tad-audio.s` boots in `TadAudioMode::MONO`, where every pan in
  the MML is ignored. The mixes are checked in both modes; the stereo image
  needs the game to select `STEREO` (it does, before the first song loads:
  `game/forge_gt/main.asm`).
- **Channels G and H belong to the sound effects.** The driver plays at most
  two effects, on the DSP voices of song channels H (first choice) and G, and
  mutes the song channel while it does. In a race the engine voice holds one
  of them (H, unless an event took it and it came back on G) the whole race,
  and every event and surface loop takes the other. Every race song is
  therefore a complete six-voice arrangement on A–F (lead, bass, two drum
  channels, harmony, counter-part); G and H carry only doublings, a harmony
  line under the lead and extra percussion. The front-end songs follow the
  same rule (the menu effects take the same two voices), and `results` uses
  only A–F. Measured loss with G and H removed: 0.0 to 0.5 dB of RMS
  (`review/metrics.txt`).
- **Levels.** Race songs peak between −3 and −6 dBFS on their own so the
  engine (peak about −15 dBFS) and an event (peak about −12 dBFS) fit on top;
  a 25 s race mix with all three measured −4 dBFS peak and no clipped sample
  (`review/metrics_sfx.txt`). With the round leads `race_a`–`race_d` peak at
  −6.0, −3.6, −4.3 and −4.3 dBFS alone and at −4.3, −3.2, −2.4 and −3.8 dBFS
  under the same engine sweep and events, none with a clipped sample. The front-end songs sit in the same window
  (`title` −4.4, `garage` −3.1, `results` −5.1 dBFS peak; −4.4 / −3.7 / −5.1
  in mono mode). `race_e` and `race_f` with the same engine sweep and events
  on top measured −3.9 and −3.2 dBFS peak, no clipped sample
  (`review/race_e_with_engine.wav`, `race_f_with_engine.wav`). Those figures
  are the ladder's; with the continuous engine voice (the BISON V8's, peak
  −15.5 dBFS alone) swept under the same events, `race_a`, `race_e` and
  `race_f` peak at −4.3, −3.0 and −3.0 dBFS, no clipped sample (the three
  `review/*_with_engine.wav`, re-rendered). `SET_GLOBAL_MUSIC_VOLUME` /
  `SET_GLOBAL_SFX_VOLUME` remain available to rebalance at run time.
- **Tick length and fades.** The driver applies `SET_GLOBAL_MUSIC_VOLUME` to
  the voices when it next processes the song, i.e. once per song tick, and
  the game fades the music with the screen, one volume step a video frame —
  in half the time when the next song is waiting to load (menu → race),
  after which the old song is stopped. A song whose tick is longer than a
  frame therefore lags the fade: the first
  draft of the new `garage` had a 19 ms tick and was stopped at 41 % of its
  level instead of 27 %, which fails `tests/test_forge_gt_audio.py`. `garage`
  and `results` are written with `#ZenLen 192` (9.5 and 8.6 ms ticks) for
  that reason; `title` (14.5 ms) only ever takes the sixteen-frame fade.
  `race_e` (8 ms; the first `race_e` 8.9 ms), `race_f` (14.25 ms), the
  new `race_b` (9.25 ms), `race_g` (8.5 ms), `race_h` (10.375 ms),
  `race_i` (9.125 ms), `race_j` (8.875 ms), `race_k` (8.125 ms) and
  `race_m` (8.375 ms) are written to the same rule.
  Any song that can be playing when a scene changes should keep its tick
  under 16 ms.

  A race song meets the same fade at the flag: the sting waits in
  `US_SONG_NEXT`, the game takes the level down two steps a frame and loads
  the sting at nought. Measured by writing the sting's id there during a
  race on each circuit and reading the six music voices' volume registers
  every frame: `race_b`, on its old 21.5 ms tick, was stopped at
  46 % of its level in four steps; rewritten with `#ZenLen 192` (10.75 ms,
  the same 116 BPM) it is stopped at 19 % in seven. `race_a` was a quarter of
  a millisecond over a frame (16.875 ms) and is now on `#ZenLen 144` with
  timer 90 (11.25 ms, the same 148 BPM): 19 % before, 19 % after. The
  songs between 14 and 16 ms (`race_c`, `race_d`, `race_f`) are under a
  frame and are stopped one step earlier in the ramp, at 32, 32 and
  32 %; the first `race_e` (8.9 ms) at 19 %. So "under a frame" keeps the fade
  stepwise; about 11 ms or less gets the whole ramp. Neither `race_c`'s nor
  `race_d`'s tick can be shortened without moving its tempo (their timer
  values, 125 and 119, are odd and not a multiple of three).

  **Those figures are the game's as it was when they were measured, and
  they are why it changed.** The game now holds the level at nought for two
  frames after the driver has been given it, and only then loads the waiting
  song: on the shipping ROM every one of the six race songs is at 0 % when
  the driver stops it, on either console
  (`tests/test_forge_gt_audio.py::test_every_circuits_song_fades_right_down_before_another_loads`
  asks for under a tenth; audit-4 measured nought, at the real flag and with
  the song change forced). The rule above still matters for how many STEPS a
  song's fade is heard in, not for where it ends.
- **One song per circuit.** `race_e` and `race_f` are at the END of the song
  list (ids 10 and 11), so every earlier id is unchanged. They were written
  for this assignment, which the game implements as a per-circuit table
  (`game/forge_gt/main.asm` `fgt_track_song`, by layout, from
  `tools/fgt/gen_game_data.py` `RACE_SONGS` / `CIRCUIT_SONG_OF`). The music
  fold (branch `claude/fgt-nt-music`) added the songs written for the five
  new circuits and NEON HARBOR's acid song, each at the end of the list
  (ids 12 on), each in a race bank of its own; a new circuit whose own song
  is not folded yet plays the song of the first circuit whose mood is
  nearest (`docs/fgt/newtracks_spec.md` §2):

  | circuit | | song |
  |---|---|---|
  | 0 | SUNSET BAY — coast road at sunset | `race_a` |
  | 1 | PINE RIDGE — mountain road, pine forest | `race_e` |
  | 2 | NEON HARBOR — night city docks | `race_m` |
  | 3 | RED MESA — desert canyon | `race_c` |
  | 4 | SAKURA RING — short fast ring, blossom park | `race_f` |
  | 5 | GRAND CIRCUIT — the final | `race_d` |
  | 6 | RUNWAY 27 — airfield, a cone course on open concrete | `race_g` |
  | 7 | ICE MIRROR — frozen lake | `race_j` |
  | 8 | MAPLE KNOT — autumn flatlands, hairpins and esses | `race_h` |
  | 9 | GREYWALL DAM — dam and reservoir | `race_i` |
  | 10 | SEVEN ARCHES — old town, cobbles | `race_k` |
  | — | NEON HIGHWAY — NEON HARBOR's song before `race_m`; no circuit plays it | `race_b` |

  Layout 11 (GRAND CIRCUIT reversed) plays GRAND CIRCUIT's. `race_b` (the
  row "—") is in the ROM, in its own bank, under its own id, and no circuit
  plays it: it is kept until the owner decides whether to reclaim its room.
  The debug MUSIC TEST lists every race song once, under the first circuit
  that plays it, in this order, then `race_b` as NEON HIGHWAY (the name the
  owner knew that take by; `gen_game_data.py` `EXTRA_SONG_NAMES`), each
  with its WIN and LOSE (`game/forge_gt/menu_music.asm`).
- **Stings.** `win` and `lose` have no loop point: they play once and the
  driver goes quiet. Load `results` afterwards.
- No effect uses the S-DSP noise generator or enables echo, so an effect
  never changes how a song sounds beyond taking a channel.

## Songs

All original. Tempo is in quarter-note beats per minute.

| song | tempo, key | length | what it is |
|---|---|---|---|
| `title` | 172, C minor → C major | 8-beat intro + 61.2 s loop | rock-fusion statement, a rock organ's lift and vamp |
| `garage` | 132, G minor | 4-bar intro + 73.0 s loop | front-end dance-rock loop |
| `race_a` | 148, A major | 4-bar intro + 51.8 s loop | coast / alpine |
| `race_b` | 135, F♯ minor | 4-bar intro + 72.8 s loop | night city (the dark synth-pop song) |
| `race_c` | 160, E minor | 4-bar intro + 48.0 s loop | desert / high speed |
| `race_d` | 168, D minor → F major | 4-bar intro + 45.7 s loop | finale |
| `win` | 150, A major | 5.6 s, no loop | victory sting |
| `lose` | 108, D minor → C major | 4 s, no loop | consolation sting |
| `results` | 145, C mixolydian | 19.9 s loop | rock tally loop |
| `race_e` | 156, D major | 4-bar intro + 79.9 s loop | forest and mountain road (the guitar-pop song) |
| `race_f` | 176, G major → A major | 4-bar intro + 82.1 s loop | short fast ring (the J-pop song) |
| `race_g` | 147, A minor (its last eight bars in B minor) | 4-bar intro + 133.8 s loop | runway straights and cone weaving (the guitar-rock-over-funk song) |
| `race_h` | 160.6, G mixolydian | 4-bar intro + 133.7 s loop | MAPLE KNOT, the flat autumn ring of hairpins (the riff-rock song) |
| `race_i` | 137, A minor (lifts to C minor and to D minor) | 4-bar intro + 196.2 s loop | GREYWALL DAM, a dam road beside a reservoir (the mechanical-pop song) |
| `race_j` | 141, A minor | 4-bar intro + 143.1 s loop | ICE MIRROR, the frozen lake (the atmospheric electronic song) |
| `race_k` | 154, A dorian → G major | 4-bar intro + 131.0 s loop | SEVEN ARCHES, the old town's cobbled street circuit (the cinematic jazz-funk song) |
| `race_m` | 138, A minor | 1-beat pick-up + 55.7 s loop | NEON HARBOR, the night street circuit (the acid-techno song) |

**`title`** (int24: the recomposed title the owner chose, "title_new"; its
form is in the head of `songs/title/mml/title.mml`: the hook on a
saxophone, an organ's lift onto C major, a blues vamp, a breakdown on the
slap bass, the climb; a 44-bar loop of 61.2 s after an eight-beat intro.
The rest of this paragraph is the title it replaced.) The statement of the
game, in the race songs' language and faster than any of them. Two bars of a sixteenth-note riff in unison (pick
bass, root-and-fifth guitar, the round saw lead two octaves up), then the hook at
2.8 s: three rising eighths to a held note, the same again a third higher,
and a falling answer, over Cm – E♭ – B♭ – F with a galloping bass, 3+3+2
guitar accents and a muted-guitar sixteenth engine. The hook comes twice;
the second time its last phrase climbs instead of falling and a harmony line
joins. The lift is eight broad bars on the round brass over A♭ – B♭ – Gm – Cm with
open hats on every off-beat, arriving the second time on C **major**. Then
the riff alone for two bars, the riff with the lead, and the hook's first
three notes climbing A♭ – B♭ – G into a snare roll and the top of the loop.

**`garage`** — The tune the player hears most, so it is a notch under the
title (132 against 172, a kick on every beat instead of a gallop) but it
does not sit back: a synth bass bouncing root – octave, a back-beat snare,
an arpeggio in sixteenths and a muted-guitar chug. The hook is one dotted
3+3+2 figure on the round pulse lead, four bars over Gm – E♭ – B♭ – F, and then it
gets out of the way for four. A2 repeats it with a harmony line, off-beat
power-chord stabs, open hats and a second half that climbs; B is a
breakdown (a syncopated bass riff, a break-beat, a guitar scratch — no lead
for four bars, then a low saw phrase over the dorian C major chord); C is
the lift, long saw notes over E♭ – F – Gm and a snare build on D; A3 is the
hook with the full band and the arpeggio an octave up. The harmony is triads
and fifths throughout: none of the four-note chord samples is used.

**`race_a`** — Bright and driving: slap bass in octaves, a 3+3+2 chord stab,
a muted-guitar chug, and a round saw lead whose phrases start with a rest and rise
to a dotted long note. Second time through, a harmony line a third or sixth
under the lead; then eight broader bars on the round brass over a string pad; then a
call-and-answer build on a repeated-note figure.

**`race_b`** — NEON HARBOR, the tight city street circuit at night, in the
manner of 1990s-era dark synth-pop ("Halogen Quay"; int29: this replaced
the first `race_b`, the electro-funk riff in E dorian at 116, which every
older `race_b` figure in this file describes; `songs/race_b/CHANGES.md`).
135, straight sixteenths, F sharp natural minor, no major V anywhere. A
sixteenth-note synth bass with its octave on every off-beat and a kick on
every beat run the whole loop, dry; a snare on two and four, sixteenth hats.
The hook is a tubular-bell cell on stacked fifths (C sharp up to G sharp,
down to F sharp: no third in it) over an F sharp pedal; for two bars the
bass alone drops to D, the flat VI, and two of the hook's notes move a
semitone with it. Then a French horn chants inside a fifth, off the beat and
half the time silent, over B minor ↔ D, the bell answering in its rests. The
lift is nine bars (an eight stretched by a held bar): the horn an octave up
in long notes over D – E – F♯ – F♯ – D – E – A – C♯, strings in fifths, open
hats off the beat, the dominant a bare fifth. A breakdown strips it to bass,
kick, a held organ pad and a bell arpeggio in eighths, then two long horn
notes and a snare build; and the last eight bars trade the hook and the
horn two bars each over off-beat chords in fourths, ending on D so the loop
falls back to the pedal. The echo is the song's space: 112 ms, one sixteenth
at this tempo, fed back through a low-pass filter so each repeat returns on
the grid and darker, on everything but the bass, the kick and the hats. Its
`win` (the hook's two-note call, D – E on kick-and-snare hits, a held F sharp
chord whose second rises to the major third) and `lose` (no drums: the bass
falling an octave through G, the flat II, under bare fifths, one horn note
left to the echo) are written in the same key and tempo on the same voices.

**`race_c`** — Rock-fusion: an overdriven root-and-fifth guitar (one voice —
the sample holds both notes) chugging eighths, pick bass, organ, a minor-key
theme on the round saw. A half-time middle opens out over C – D – Em; then a
sixteenth-note break that climbs a dominant arpeggio back to the top.

**`race_d`** — The finale: an urgent minor theme on the round saw (two
repeated notes and a leap) over an eighth-note string ostinato and 3+3+2
chord hits, then the same tempo turns to the relative major for a broad
anthem on the round brass, twice.

**`win`** — Three rising calls (tonic, subdominant, dominant), leading tone to
tonic, a ringing last chord and a crash.

**`lose`** — A falling line over a minor ninth and a dominant ninth that
settles on a major ninth: disappointed, not defeated.

**`results`** — A twelve-bar rock loop in C mixolydian at 145: an eight-bar
tune on the round saw lead over C – C – B♭ – F with the title's guitar accents and
muted-guitar sixteenths, then a four-bar tag, three rising triads over
A♭ – B♭ – C (the cadence the title's anthem arrives on) and a drum fill, so
the loop keeps turning. Only six channels are used — the credit tick plays
constantly on this screen.

**`race_e`** — PINE RIDGE, in the manner of 1960s British guitar pop: "a
driving and English country roads vibe" (this replaced the first `race_e`,
the 12/8 shuffle in D mixolydian at 141; `songs/race_e/CHANGES.md`). 156,
straight eighths, D major. The verse is a riff, bass and riff guitar an
octave apart, whose flat seventh pushes on the "and" of two, over D – D – C –
D – D – D – C G – D; a soft trumpet chants above it, off the beat. The chorus
lifts without easing off: the trumpet up a register in long notes, on the
beat, over G(add9) – D(sus4→3) twice, then G – E (the major II) – A(sus4) – A,
the bass in a two-beat gallop, tambourine sixteenths, the same back-beat. Two
bars of the riff link it to the second verse, where a cornet answers in the
gaps. The bridge gives the tune to the French horn and holds D in the bass
under D – C – G – D with piano chords off the beat, then turns through F (the
flat III) – C – G – A; a guitar lead takes eight bars of the verse, one
two-bar idea three times; the chorus again; and two bars of stop-time hits on
C and A with a drum fill send it back to the verse, the loop left open on the
dominant. Its `win` (half a bar of the riff, C – G – D with the fourth held
and resolved, a tambourine roll, a cold stop) and `lose` (the bass falling by
semitones under a held D chord, through G minor, to D) are written in the
same key and tempo on the same voices.

**`race_f`** — SAKURA RING, as a pop song in the Japanese manner (this
replaced the first `race_f`, in B♭ at 175; `songs/race_f/CHANGES.md`). 176,
G major, verse – pre-chorus – chorus with the last chorus a whole tone up, in
A major. A trumpet riff in 3+3+2 over C – D – Bm – Em (IV – V – iii – vi)
opens every loop over a four-on-the-floor kick, an octave slap bass and
off-beat open hats. The verse is low and close to speech over a falling bass
line, with the first song's bell figure (three falling notes against the bar).
The pre-chorus climbs a ninth in long notes, through E9 (the dominant of the
ii chord), to a snare build, a noise riser and a three-eighth gap for the
pick-up. The chorus is sixteen bars over IV – V – iii – vi with G9 (the
dominant of IV) in bar 8 and B9 (the dominant of vi) in bar 11; strings hold
an inner line and the trumpet answers the singer's long notes with the riff.
Then four bars of the hook on the horn with the band dropped out, a four-bar
build to E9, the last chorus in A major, and one bar of G9 that turns the
song back to the riff's C.

**`race_g`** — RUNWAY 27 (written as the "AIRPORT TARMAC CIRCUIT": broad
runway straights, then tight weaving between cones), in the manner of
late-1980s–90s instrumental guitar rock over a 1970s–90s funk rhythm section
("Taxiway Slalom"; `songs/race_g/CHANGES.md`).
147, straight sixteenths, A minor. The runway sections are one hook on the
lead guitar, two-bar cells of three pick-up notes and a long note bent up
into, over an A pedal in eighths under Am – G – F – G, with a gallop chug on
a muted guitar and a clean-guitar arpeggio. The cones section keeps the
tempo and changes the groove: a syncopated two-bar riff, slap bass and muted
guitar an octave apart, over Am7 – D9 | Am7 – G, the lead in short cells
and electric-piano chords in its gaps, its eighth bar a stop. Then the hook
again with a second guitar under it; a six-bar lift, F – G – Am – F(♯11) –
G – E7 altered, in long notes with open hats off the beat; four bars of the
riff thinned to bass and drums under a few lead phrases; and the hook with
everything. That is the 42 bars the owner approved; the loop was then
extended to 82 bars (133.8 s) for races of four to six minutes, with new
material: a second theme, lower and on the beat, over Dm7 – G6 – C6 – Fmaj9
and a ii – V home, the bass in octaves and the hats open off the beat; the
riff again with the hook's own cells clipped short and the piano answering;
the second theme with a new second half; a breakdown to the slap bass alone
and a rebuild that ends on F♯7 altered; and the hook a tone up, in B minor,
whose last bar is E, a walk up under a one-bar fill onto the top of the loop
in A minor. Its `win` (the hook's first cell, a walk up, one hit on A major with
the ninth, left to ring) and `lose` (one bare hit, then open G and F chords
over a bass falling by semitones to A minor, the lead on one low line) are
written in the same key and tempo on the same voices.

**`race_h`** — MAPLE KNOT (written as "AUTUMN RING FLATLANDS": a flat ring
of hairpins), in the manner of 1970s riff-driven hard rock with late-1970s–80s
progressive accents ("Late Apex"; `songs/race_h/CHANGES.md`). 160.6, straight eighths, G mixolydian with E flat, F and B flat
borrowed and no dominant seventh. One two-bar riff in unison, bass, two
guitars and an overdriven organ: a G pedal in eighths with accents climbing
off the beat (the third, the fourth, the fifth), then the flat seventh and
the fifth ON the beat. The band stops at the end of a phrase — one stab, or
one held chord — the drums alone carry the pulse through the gap (toms, a
snare over them and the kick on the beat, on three voices the band has left
free), and the band is back on the next downbeat with a crash: eight times
a loop, and the eighth is the loop's seam. Between the stops, in the loop's
first half: the riff (its
third pass with the last accents an eighth early, the flat seventh tied over
the bar line); a tune on a French horn over the pedal, G – F/G – C/G, twice,
the second time over the riff's shifted accents and cut short by a 2/4 bar;
a hook on a guitar lead, fourths rising over E♭ – F – G, with the riff back
under its long note; a bridge in bars of four and three beats, the riff a
beat short each time and moved up by step, G – A – B♭ – C, the horn holding
the second over each root; and the riff again under two guitar leads in
thirds. The second half (the extension: a race here is four to six minutes,
and the loop was 68.7 s) is new: a second riff in G dorian (two pedal
eighths, a hole, a long note off the beat, two notes down), built up from
the bass alone; a second tune, on the horn and then on two guitar leads,
over a bass that walks down an octave a bar at a time, G – F – C/E – E♭ –
G/D – C – B♭ – F, the guitar in broken fifths; the second riff by the whole
band with a guitar lead and then the horn riding its accents; four bars of
half-time over a D pedal; and the hook once more, on two guitars, the organ
answering each leap, into the seam. Echo of one sixteenth (96 ms) on the leads, the organ and the stabs
only, so a little of each stab rings into its gap; bass, drums and rhythm
guitars are dry. Its `win` (the stab, a bar of drums, the hook's fourths over
E♭ – F to a held G chord with a crash) and `lose` (the stab, a fill that
stops a beat short, and a held E♭ chord in place of G, the bass sliding down
a fourth under it) are in the same key and tempo on the same voices.

**`race_i`** — GREYWALL DAM (written as "CONCRETE DAM & RESERVOIR": a road
over long concrete slabs along a dam wall, beside a huge reservoir), in the
manner of 1970s–80s mechanical electronic pop and
1990 dark synth-pop ("Slab Count"; `songs/race_i/CHANGES.md`). 137, straight
sixteenths, A natural minor, no major V anywhere. One low pulse (a synth
bass, sixteen sixteenths a bar on the chord's root, the off-beat eighth the
loud one) and one two-bar figure (the game's own pulse wave, plucked: root,
the fifth below, root, the second) run the whole loop, dry, and change only
by moving to each chord's root; a kick on every beat, a snare on two and
four, sixteenth hats. What changes is around them. The loop is 112 bars, the longest in the game, because a race on this
circuit takes four to six minutes; its first 40 bars are the song as first
written (70.1 s), the rest the extension the owner asked for. Eight bars of
the pulse, the figure and the drums, with two bars on G; then the first theme,
a French horn in notes of one to two bars over Am – F – G – Am, an organ pad
holding fifths. Then the lift: every pitched voice a minor third up, in
C minor, with no chord preparing it; four bars on a C pedal while the pad
moves above it, the horn falling by step in two-bar notes and then holding one
note for four bars, and a layer that changes every four bars (the figure an
octave up, a sine arpeggio in eighths, a second horn a fifth under the line).
A four-bar breakdown keeps the pulse and drops the figure and the snare, on A
with no third and then on B flat, the flat II; eight bars bring everything
back over Am – F – C – G, the horn climbing by step. From there the extension:
eight bars over Am – C – G with the organ in off-beat stabs; the second theme,
sixteen bars, a pickup on beat four into a long note, over F – G – Am and then
F – G – C – G, a rim click for the snare at first; sixteen bars with the home
root turned major, eight of them on an A pedal with the pad moving above it
and the snare on beat three only, then G – D – A; a twelve-bar breakdown that
rebuilds one thing at a time, the first theme's two notes an octave down over
it; the second lift, up a fourth, the second theme in D minor reaching the
line's top note, left through B flat as the first lift was; and the first
theme again with the stabs, turning through F and G into the top of the loop.
The echo is one EIGHTH note, 224 ms, the longest in the game, through a
low-pass filter, on the horn, the pad and the layer only. Its `win` (the
pulse and the figure on A, then both lifted a fourth onto D, then A held with
no third and its ninth on top) and `lose` (the figure once, then the bass
falling to B flat and to A under one held horn note) are written in the same
key and tempo on the same voices.

**`race_j`** — ICE MIRROR (written as "GLACIER ICE LAKE": the frozen lake
where the car slides sideways through long sweeping turns), in the manner of
late-1990s atmospheric electronic dance-pop and electronic instrumental film
music ("Sideslip Meridian"; `songs/race_j/CHANGES.md`). 140.8, straight sixteenths, A natural minor: a
fast surface over a floor that turns slowly. One sixteenth-note motion cell
on a plucked pulse wave runs in every bar with the same rhythm, its low note
coming round every third sixteenth against a kick on every beat; the bass
plays off the beat and lands on each bar's root an eighth early. The loop
is 84 bars (the owner liked the first, 40-bar loop and asked for one a race
hears about twice: its sections are all here, in their order, with 44 new
bars between the slide and the last section). First the bass holds A for eight bars while the chord above it changes every two (A
minor with a ninth, F, G, D minor) and one high string note, E, belongs to
all four. Then the bass moves, F – C – D minor – G, under a French horn's
main phrase. The long slide is twelve bars, twice six: the horn and the pad
hold one note for four bars while the bass steps down under it (D over F – E –
D – C, then, a minor third up with no preparation, F over A flat – G – F –
E flat), each time ending on G with the fourth held and resolved. The new
bars: a second phrase for the horn, starting on the beat with its long note,
over a two-chord vamp (D minor and A minor), then again with the tag's pulse
voice answering in its rests; eight bars of open water, the kick gone for
four of them and the bass holding F under F – G – A minor; the main phrase
note for note over other chords (A minor – E minor – F – G), answered; and a
twelve-bar climb, the bass stepping UP D – E – F – G under the held E while
the horn rises with it in notes of two bars, ending on the slide's G with its
fourth and a snare roll. The last twelve bars are the first loop's: the pedal
and the phrase over a snare, open hats and off-beat electric-piano chords in
fourths, four bars on E with no third under a repeated-note pulse, and the
bass pushing into bar 1. The echo is 112 ms, about one sixteenth, through a
low-pass filter, on the horn, the pads, the cell and the back-beat; wetter
through the slide and the open water. Its `win` (the cell over a bass rising
F – G to A, the horn holding E while the fourth falls to the MAJOR third) and
`lose` (the cell stops after a bar; a held E over a bass sinking A – G – F to
an unresolved D minor) are in the same key and tempo on the same voices.

**`race_k`** — SEVEN ARCHES (written as "OLD TOWN COBBLESTONE": the low-grip
street circuit that opens onto a marble plaza), in the manner of 1970s–80s
cinematic jazz-funk, with 1960s film-theme writing and medium-tempo bossa and
samba ("Setts and Marble"; `songs/race_k/CHANGES.md`). 153.8, straight sixteenths, A dorian. The groove
runs at the full tempo and never stops for the tune: a one-bar bass cell
(root, the push before two, fifth, seventh, an octave pop, two approach
notes), sixteenth shaker with the last of each beat accented, electric-piano
chords pushed ahead of the beat (one voice: the four-note chord samples,
played over the bass as ninth, sixth, suspended and altered chords), a muted
guitar in the gaps. The tune moves at half that speed on a soft trumpet: a
call up a fifth that lands early and is held, twice, over Am9 – Am6 on a
held A; then F – Em – Dm6 – E, a fourth held and resolved. The second time
the chords under it are F/A and A9sus with a half-step side-step, a
vibraphone answers in the held notes, and the last phrase climbs to D9. The
plaza is fourteen bars in G major on the French horn, one phrase of six bars
and eight: Gmaj9 – G6/9 – Cmaj9 with the raised fourth held – Bm7 – E9; then
Am7 – D9 and a chain of ii–V cells falling by whole steps (C♯m7♭5 F♯7 –
Bm7 E9 – Am7 D9 – Gm7 C9), one long note a bar over it, out onto Fmaj9 for
two bars and E9; the bass in a samba cell, hats in eighths, a string pad,
the echo turned up. Four bars of stop-time hits on the pushes follow, with
the bass cell and the shaker running on. Then forty bars that the first
version did not have (the owner asked for a loop of two minutes or more: a
race there is four to six): the break's dominant falls to F and a second
theme, a three-three-two figure on one note that steps down, is played by
the vibraphone over F – Em – F – Em – Dm9 – G13sus – Cmaj9 with only the
bass cell, the shaker, a kick and a cross-stick under it, then by the
trumpet with the whole band; eight bars of a two-trumpet riff in D dorian
(Dm9 – Dm6) and four on a held G lift into the first theme in C dorian on
the French horn, a trumpet answering, which A♭ – Gm – F – E turn towards
home; and four bars on a held E, the trumpet stepping up, bring the theme
back in A. Six bars of the theme and a four-bar turnaround (ii–V cells a
beat each sliding down by half steps, the trumpet falling by semitones
through them, B♭9, E7, a drum fill) send it round: 84 bars. On the bass,
chord and guitar channels a bar that is another bar's figure on a different
root calls that bar's subroutine under the driver's transpose, which is
what lets the longer song keep 1.3 KB of audio RAM free. Its
`win` (a rising unison pickup, the cell over Dmaj9 and E13sus, the tonic
turned major with its ninth) and `lose` (half-time: one bass note a bar, an
inner line falling by semitones under a held horn note, an A minor sixth
chord left unresolved) are written in the same key and tempo on the same
voices.

**`race_m`** — NEON HARBOR since the music fold (the owner's choice,
2026-12-08; `race_b`, its song before, stays in the ROM), an early-1990s
acid-techno race loop (`songs/race_m/CHANGES.md`). 137.8, A minor: one beat of pick-up, then a
32-bar loop with the kick and the hook in its first bar. The hook is one
two-bar figure, the same notes all the way round: A . . C A . G .,
a rest where beat three should be, a high E pushed a sixteenth ahead of beat
four (the one accent), D C; then A . . C A . G . E . G E, which ends one of
two ways, turn about: clipped, leaving a beat of open space, or with a slide
from E up to A through that same beat. Both land on the same downbeat. It
was written for an acid synth whose bright accent the owner found too
sharp; it is played now on an electric guitar, chosen by measurement
against the engines and the effects (`songs/race_m/CHANGES.md`). The guitar
is one tone in two samples, damped or left to ring (`library/README.md`),
and the form is which notes ring: the accent only; the accent and the C;
then nearly every note for the lift over F and G (bars 13-16) and the
return to A (17-20); damped again; a climb over D - D - F - G; and
everything for the last four. Under it a four-on-the-floor kick (the
library's, overdriven), claps on two and four, off-beat hats with a
sixteenth after each, a bass on the muted acid tone that never lands on a
kick, and a short minor-seventh chord stab of that tone on the "and" of one
and the "a" of two. In bar 32 everything but the guitar figure stops for
two beats, and the kick lands on bar 1. The echo is 112 ms, a sixteenth at
this tempo, on the hook, the stabs and the claps. Its `win` (the hook's
first bar picked hard, a climb over F and G, the slide carried up to a held
high A, a cold stop) and `lose` (half-time, the guitar damped, the slide
turned downward twice, the bass settling through the flat second) are
written in the same key and tempo on the same voices.

### What the project's earlier audio research changed

That research measured how period soundtracks for this hardware are actually
built. It was used for technique only; no note of any analysed piece is used.

- **Envelope is a property of the instrument, set at key-on.** The leads of
  the nine looping songs are flat sustain behind a 6 ms attack
  (`adsr 14 7 7 0`) and the soft front baked into the sample (see "The front
  of the note"), and are shaped by note length; the `win` sting keeps the
  bare saw and brass with an instant attack; basses decay slowly through the
  sustain; drums play at fixed gain with the decay baked into the sample.
- **Echo: short, quiet, fed back a little.** The measured racing reference
  was an 80 ms delay, echo volume about a quarter of full scale, feedback
  about 30. Every looping song uses exactly that region (80–128 ms, volume
  26–28, feedback 32–40); only the two stings go slightly wetter. An earlier
  listening test found a 240 ms delay at high volume read as a repeated note
  rather than space — nothing here is longer than 128 ms or louder than 36.
  (The new `race_b` is the one exception to the feedback, on purpose: 112 ms,
  volume 36, feedback 60 through a low-pass filter, its repeats on the
  sixteenth-note grid; see its paragraph above. `race_i` (GREYWALL DAM) is
  the one exception to the length, on purpose: 224 ms, one eighth note,
  volume 34, feedback 50, through the same low-pass and only on its slow
  parts; its `CHANGES.md` says why and what the one-line way back is.
  `race_j` (ICE MIRROR) follows the rule: 112 ms, volume 30, 40 through its
  long slide and its open water, feedback 56, a low-pass filter.)
- **Vibrato is small, slow and late.** On every lead of the nine looping
  songs: 16 cents, starting 228–238 ms into the note, at 3.4–4.0 Hz (a whole
  number of driver ticks, so it follows the song) — after the reference lead
  (see "The front of the note"). Nothing moves in the pitch while the note
  is speaking, and an eighth note at any of these tempos has none. (It was
  16–18 cents from 70–170 ms at 4.7–8.6 Hz.)
- **Balance.** Lead roughly level with the rhythm section and about four
  times (12 dB) above the harmony; lead slightly off-centre, bass and kick
  centred, harmony parts spread. `review/metrics.txt` has the per-channel
  levels that were tuned against this (measured: harmony 9 to 16 dB under the
  lead, except in the songs built on the root-and-fifth guitar — `race_c`,
  `title`, `results` — where it is deliberately closer, 5 to 7 dB).
- **The round leads.** The owner's one note on the second front end was that
  the lead was "a touch too shrill". Measured on the lead channel alone, the
  saw, pulse and brass leads all had about a tenth of their energy above
  3 kHz (−9 to −12 dB), rising to a fifth (−7 dB) on the hooks' top notes —
  a single-cycle wave has no fixed filter, so its whole spectrum climbs with
  the note. `lead_saw_round`, `lead_pulse_round` and `brass_round` are the
  same three voices with every partial h scaled by a further h^-0.5 and cut
  at 12 partials (the brass: a lower filter and 16), and they sit 2 dB lower
  in the mix. Lead channel, one loop, before → after:

  | | A-weighted level | energy above 3 kHz | above 5 kHz | lead over rhythm section (A-weighted) |
  |---|---|---|---|---|
  | `title` | −25.5 → −27.6 dBFS | −10.3 → −16.9 dB | −14.6 → −22.6 dB | +6.7 → +4.6 dB |
  | `garage` | −25.5 → −27.4 | −10.9 → −17.6 | −14.9 → −22.2 | +4.5 → +2.6 |
  | `results` | −24.9 → −27.0 | −9.5 → −15.4 | −13.7 → −20.5 | +8.3 → +6.3 |

  The lead still carries 77–88 % of the 1–4 kHz energy of lead plus rhythm
  section (it was 88–94 %), and stays 6.6–6.7 dB above its harmony line.
  `race_e` and `race_f` use the round leads at the same level from the start
  (−27.5 and −26.7 dBFS A-weighted; −15.9 and −16.3 dB above 3 kHz).
  `race_a`–`race_d` measured like the front end had: −10.0 to −11.5 dB
  above 3 kHz, −24.4 to −25.7 dBFS A-weighted. On the owner's word they now
  take the same lead — round tone, soft front, late vibrato and level in one
  step — so all six race songs and the front end share it. Lead channel,
  one loop, before → after:

  | | A-weighted level | energy above 3 kHz | above 5 kHz | lead over rhythm section (A-weighted) | share of the 1–4 kHz energy |
  |---|---|---|---|---|---|
  | `race_a` | −25.4 → −27.1 dBFS | −11.5 → −18.6 dB | −16.2 → −24.2 dB | +8.6 → +6.8 dB | 94 → 84 % |
  | `race_b` | −25.7 → −27.2 | −10.5 → −17.4 | −14.6 → −21.6 | +6.4 → +4.7 | 90 → 80 % |
  | `race_c` | −24.7 → −25.9 | −10.7 → −17.1 | −14.8 → −21.8 | +4.6 → +3.4 | 77 → 60 % |
  | `race_d` | −24.4 → −26.6 | −10.0 → −17.2 | −14.1 → −22.8 | +6.1 → +4.0 | 89 → 75 % |

  `race_a` and `race_c` are taken down about 1 dB less than the others: the
  first has the quietest rhythm section and the second the loudest guitars,
  and at the full cut the lead of `race_c` held only 54 % of the 1–4 kHz
  energy. The bare `lead_saw` and `brass` are now heard only in the `win`
  sting, `lead_pulse` in the `garage` arpeggio and two effects, `lead_soft`
  in `lose`.
- **The front of the note** (what the reference taught us). The owner's note
  on the round leads was that the front of the note still wanted softening,
  and they pointed at the lead of a reference racing soundtrack of the period:
  reference track A (its title theme) and reference track B. Both use ONE
  lead sample, and it was measured — the sample statically, single notes of
  it on the S-DSP emulator, and both tracks played from their snapshots with
  the DSP registers logged. Nothing of it is reused: no note, no pattern, no
  sample data. What it does, against ours:

  | | reference lead | our round leads before | now |
  |---|---|---|---|
  | hardware attack | instant, flat sustain | 6 ms, flat sustain | 6 ms, flat sustain |
  | the sample | 18 cycles of evolving front + a 4-cycle loop | one bare cycle | 16 cycles of front + a 1-cycle loop (brass: 12 + 2) |
  | level at C5 | 90 % at 1.9 ms, then DOWN to 49 % at 16 ms, back over 90 % at 26 ms | 90 % at 5.1 ms and flat | 57–65 % from 5 to 16 ms, 90 % at 23.5 ms |
  | … settled at G5 | 17.4 ms | 5.4 ms | 15.7 ms |
  | brightness of the first 10 ms against the held note (energy above 3 kHz, C5) | −1.9 dB | +0.1 dB | −7.4 dB |
  | held tone: slope over h1–h8 | −10.2 dB/octave | −9.2 (saw), −11.2 (pulse), −9.1 (brass) | unchanged |
  | held tone: energy above 3 kHz at C5 / G5 | −22.0 / −15.7 dB | −19.5 / −15.1 dB (saw) | unchanged |
  | vibrato | track A: ±15–19 cents at 3.5 Hz, starting 232 ms in; track B: none | 16–18 cents at 4.7–8.6 Hz, 70–145 ms in | 16 cents at 3.4–3.8 Hz, 228–233 ms in |
  | register | C4–C6, median C5 (A); G4–A♭5, median D5 (B) | B♭4–E♭6 in the hooks | unchanged (the notes are) |
  | lead against everything else, A-weighted | 3.3 dB UNDER (A), 2.4 dB over (B) | 2.6–6.3 dB over | 2.5–6.2 dB over |
  | echo | 160 ms, no feedback, a filter that passes almost only the top: the return is 21–23 dB under the lead | 80–112 ms, volume 28, feedback 34–36 | unchanged |

  So the reference's softness is not a slow attack — its note is at full
  level sooner than ours was. It is that the level then falls to half and
  blooms back over the sample's first sixteen cycles, that there is never
  more top at the start than in the held note, that the pitch stands still
  for a quarter of a second before a slow, shallow vibrato, and that it sits
  lower, in pitch and in the mix. The round leads now do the first three:
  speak at about 70 % (60 % behind the 6 ms hardware ramp), sag, and bloom to
  full over 16 cycles, with the partials above the second coming in behind
  the first two. Making the very front softer than the reference's — no
  full-level first peak, and a dull start — is this project's judgement, not
  a measurement; so is leaving the held tone alone, which the table says is
  already within 1 dB of the reference's at equal pitch from G5 up. The lead's
  level in the songs moved by 0.2 dB or less.

  A bloom is counted in cycles, so it is long on low notes (47 ms at C4).
  The title's sixteenth-note riff doubling, in the octave below the hooks,
  therefore uses `lead_saw_quick` — the round saw as one bare cycle — where a
  72 ms note reaches full level and stays there for 65 ms; on the soft-front
  sample it would have spent 22 ms there, 2.2 dB down. Every other lead note
  in the five songs sounds for 136 ms or more: each reaches full level, with
  a mean level 0.3–0.6 dB under a held note. The same check on the four
  older race songs: the shortest lead notes are eighths in `race_a` (192 ms
  sounded, at E4) and `race_d` (160 ms, D5; C5 on the brass) and sixteenths
  in `race_b` (120 ms, D5) — all at full level with a mean 0.3–0.6 dB down —
  and the sixteenth-note break of `race_c`: 80 ms sounded, from A4 up, full
  level reached and held for 51–54 ms, mean level 0.9–1.0 dB down. That
  speaks (the title's riff, an octave lower, would have had 22 ms), so the
  break stays on the soft-front saw; on `lead_saw_quick` it would hold full
  level for 75 ms.

  The reference also runs a rapid arpeggio under its lead without a break
  (8.6 and 10.4 notes a second; in track A, with the chord voices on the
  same sample, as loud as the lead itself). Ours are quieter against the
  lead — the `garage` arpeggio is 8.8 notes a second and 8.5 dB under it,
  the `title` muted guitar 11.5 a second and 10 dB under.
- **Leads rest.** The research flagged a constant arpeggiated lead as the
  thing that made an earlier racing tune sound mechanical, and gave a target
  of the lead sounding 40–75 % of the time with a rest after most phrases.
  The arpeggios here are in the accompaniment; the leads are phrases with
  pickups, dotted rhythms and long notes. By note length the front-end leads
  play 75 % (`title`), 72 % (`garage`) and 74 % (`results`) of their loops,
  and the `race_e` and `race_f` leads 77 % and 68 % (the horn theme of
  `race_e` is just over the target); `metrics.txt` counts echo and release
  tails as sounding, so its figure reads about ten points higher.
- **The loop seam keeps moving** — every loop ends with a fill or a pickup,
  never a held final chord.
- **Counter-lines move when the lead holds** (the arpeggio and the guitar
  chug under the held notes of the `garage` hook, the muted-guitar sixteenths
  in `title`, the harmony lines in the race songs).
- **Bass must not be bright.** A bass with its energy in the kilohertz range
  had sounded like "static"; the basses here have spectral centroids of
  about 0.4 kHz (finger, as in `race_e`), 0.7–0.8 kHz (synth) and
  1.0–1.1 kHz (slap, with its octave pops).
- **Sample craft.** Periods of 128 / 64 / 32 samples so every loop is a whole
  number of BRR blocks and every instrument shares one tuning family; an
  evolving attack followed by a short frozen loop; peaks held under three
  quarters of full scale for the Gaussian interpolator; detune needs a long
  multi-cycle loop (the string pad is 64 and 65 cycles in 2,048 samples).
  A single-cycle lead's brightness is set by its slope and by the register it
  is played in, not by a filter: see "The round leads". A front baked into
  the sample is counted in cycles, so it shortens as the note rises: see
  "The front of the note".
- **Eight voices, two of them borrowed.** Hence the one-voice chord samples
  and the one-voice root-and-fifth guitar.

### Earlier versions (`mml/alt_v1/`)

The title, menu and results songs above are the SECOND set. The first —
a 112 bpm brass statement in G, a 96 bpm fusion groove in D on ninth-chord
voicings with vibes, and a vibes tally loop in F — was replaced after the
owner played the game: cosy, and liked, but not the hard-charging front end
a racing game wants. Those three MML files are kept in `mml/alt_v1/`.

Beside them are `race_a.mml` – `race_d.mml` as they were before they took
the round, soft-front lead: the same notes, rhythms, form and tempo, with
the bare saw, pulse and brass leads at their original level and the earlier
vibrato, and `race_a` and `race_b` on their original ticks (16.875 and
21.5 ms).

None of the seven is in the project file or in the export; to hear or
restore one, copy it over its namesake in `mml/` and re-export.

## Sound effects

Export order (the id is the index; **lower id wins** when the game queues two
in one frame) and class:

| id | name | class | flags | length | use |
|---|---|---|---|---|---|
| 0 | `count_go` | high | one, uninterruptible | 0.49 s | start signal |
| 1 | `final_lap` | high | one, uninterruptible | 0.70 s | final-lap fanfare |
| 2 | `lap_chime` | high | one, uninterruptible | 0.40 s | lap completed |
| 3 | `count_beep` | high | one, uninterruptible | 0.11 s | countdown 3-2-1 |
| 4 | `rocket_squeal` | normal | one, uninterruptible | 0.38 s | a rocket start's boost (round 4) |
| 5 | `wall_hit` | normal | one, interruptible | 0.23 s | barrier impact |
| 6 | `car_contact` | normal | one, interruptible | 0.12 s | car-to-car knock |
| 7 | `gear_shift` | normal | one, interruptible | 0.05 s | gear change clunk |
| 8 | `purchase` | normal | one, interruptible | 0.42 s | shop: bought |
| 9 | `menu_select` | normal | one, interruptible | 0.16 s | confirm |
| 10 | `menu_back` | normal | one, interruptible | 0.15 s | cancel |
| 11 | `menu_deny` | normal | one, interruptible | 0.16 s | not allowed |
| 12 | `menu_move` | normal | one, interruptible | 0.04 s | cursor |
| 13 | `credit_tick` | normal | one, interruptible | 0.02 s | prize-money count |
| 14–33 | `engine_four` … `engine_proto_tx` | normal | one, interruptible | 256 s (a 32 ms rise, then one note) | the engine voices: five families × stock / `_t` turbo / `_x` exhaust / `_tx` both |
| 34 | `tyre_squeal` | low | one, interruptible | 0.20 s grain | sliding |
| 35 | `kerb_rumble` | low | one, interruptible | 0.19 s grain | on a kerb |
| 36 | `offroad_rumble` | low | one, interruptible | 0.20 s grain | grass / sand |
| 37–41 | `rival_four` … `rival_proto` | low | one, interruptible | one note, 256 s, started silent | a rival near: its family's stock loop |
| 42 | `rival_pack` | low | one, interruptible | one note, 256 s, started silent | two or more rivals near: the two-engine loop |

Why this order:

- **Rare cues first.** A cue that happens once must not lose the frame's
  single queue slot to something that will be queued again anyway. The four
  race cues are also *high priority* and *uninterruptible*: the driver always
  finds them a channel and nothing cuts them short.
- **Events next**, interruptible, so a newer event can take over the event
  channel. First of them `rocket_squeal` (round 4's rocket start: queued
  once, on the boost's first tick), uninterruptible: it takes the engine's
  channel while `count_go` holds the other and keeps it its 0.38 s — the
  low-priority `tyre_squeal` it replaces as the boost's cue waited for
  `count_go` to end and sounded after the boost.
- **The engine voices after every event**: the engine is queued once a race
  (and again only after an event took its channel), so an event queued the
  same frame must win.
- **Surface loops last and in the low-priority class**: the driver drops a
  low-priority effect when both channels are busy, so a squeal waits politely
  while the engine and an event are sounding instead of displacing either.
  (Since patch 0003 the forked driver also gives a channel playing a
  low-priority effect to ANY new effect when both channels are busy; with
  the engine and a normal-class event playing, a new squeal still waits.
  But the surface loops are low priority themselves, so with the engine on
  one channel and a surface loop on the other, a new surface loop REPLACES
  the one playing: a squeal can be cut by a kerb or off-road rumble, and a
  rumble by a squeal or the other rumble — where upstream would have dropped
  the newcomer. Measured by the engine-audio audit-2: the engine on one
  channel, `tyre_squeal` on the other and `kerb_rumble` queued four frames
  later — the squeal is replaced with 49 ticks left; a whole ROOKIE CUP 1
  race had six rumble-for-rumble replacements and none of a squeal.)
- **The rivals' voices at the very end, low priority**: queued only into a
  frame nobody else wants, never ahead of anything, and — the driver giving a
  low-priority effect's channel away — displaced by every event, cue and
  surface loop the moment one finds both channels busy (see "The rivals").

`wall_hit` and `car_contact` are worth queuing with
`Tad_QueuePannedSoundEffect` (pan 0–128) for the side of the impact.

### The engine voice

The engine is **one sustained note**, bent by the revs. `engine_<family>`
`[_t|_x|_tx]` is a single `play_pitch` of 32,000 ticks (256 s; an effect's
limit is 32,735) on that family's looped sample, never re-keyed; the game
sets its pitch while it plays with the forked driver's **`SET_SFX_PITCH`**
(`vendor/tad/README.md`), which writes the voice's VxPITCH and holds it for
the effect. The samples, the effects and the per-car tables all come from
[`tools/fgt/engine_voices.py`](../../tools/fgt/engine_voices.py):

| family | cars (idle → redline firing rate) | character |
|---|---|---|
| `four` | PICO 13 (62 → 240 Hz), SPARRA RS (66 → 262) | small four: even and buzzy |
| `v8` | BISON V8 (42 → 168) | cross-plane V8: the uneven burble, low |
| `flat` | HALCYON C (52 → 212), GLACIER X4 (48 → 200) — both with a factory turbo | flat engine: pairs of firings, a half-rate rumble |
| `six` | MERIDIAN GT (56 → 236), NOVALUX S (60 → 252) | smooth six: even, tonal, mellow |
| `proto` | AEGIR LM (74 → 300) | prototype: even and hard, rounded on top |

Each sample is 512 samples — four firings of 128, so 250 Hz of firing at
VxPITCH `$1000` — synthesised (numpy, fixed seeds): damped formant rings
excited by four firings of family-specific level and timing (the unevenness
is what puts energy at a quarter, half and three quarters of the firing
rate), a fundamental and a half-rate sub under them, saturation, and a
one-pole roll-off over the loop's own spectrum so nothing shrill sits on top
(the owner's "driving, not shrill"): at a common 200 Hz firing rate the
stock voices hold −22.7 (four) to −31.5 dB (six) of their energy above
3 kHz, against the ladder's old sample at −20.4 — darker, every one of them,
and every variant too (−20.7 the brightest, the four with an exhaust). That
is the comparison at ONE firing rate. At each car's own redline the picture
is not uniform (audit-1 A1-3; re-measured by the same method, the loop's
exact harmonic spectrum, which reproduces this paragraph's 200 Hz figures for
all twenty voices): the old ladder at its top step (207.65 Hz) holds −18.9 dB
above 3 kHz; AEGIR LM at its 300 Hz redline is BRIGHTER — −18.3 stock,
−15.9 turbo, −18.3 exhaust, −16.9 turbo + exhaust — and so is SPARRA RS with
an exhaust (−18.5, −18.4 with the turbo too); PICO 13 with an exhaust is
level with it (−19.0, −19.1); the V8, the flat and the six are 5 to 12 dB
darker (−24.4 to −31.1). (Audit-1 measured the old ladder at 2.33 × and
−21.3 dB at 200 Hz and −19.8 at its top by its own method; the method here
gives 2.87 ×, −20.4 and −18.9, and gives the record's figure for every new
voice, so the record's old-ladder figure stands; either way the AEGIR LM's
and the modded fours' tops are the brightest the game's engine has been.)
The owner has heard and approved these voices as they are. The variants are
the same engine: **turbo**
adds a whine partial at 11.25× the firing rate (off the engine's harmonics,
so it reads as a second sound; 0.6 kHz at idle, about 2.4 kHz at the top)
with a little breath, kept low; **exhaust** has more drive, more grit and its
unevenness exaggerated, and plays 14 louder. A car's rev step k (0–23) sounds
at idle · (redline / idle)^(k/23) — the old ladder's equal steps in log
pitch, each car with its own range.

**The start** of the note (audit-1 A1-12): a linear GAIN rise (`I26`, about
12 ms to full) for its first four ticks, then the same fixed `F127` as ever
on a slurred second note of the same effect — no key-on, and the game's
pitch kept across it by `SET_SFX_PITCH`'s hold. The old instant full-level
key-on was a +24 … +35 dB burst of high frequency over the steady sound at
the green and at every unpause; the steady sound is unchanged.

**What the game does** (`engine/features/fgt_snd/fgt_snd.asm`,
`game/forge_gt/main.asm` `fgt_engine_send`):

1. At race arm, the player's model picks four effects and a pitch curve
   (build-time tables, `fgt_engine.inc`); the PART KINDS fitted to the car in
   use pick one of the four (any `TURBO` part, any `EXHAUST` part — the masks
   are derived from the catalogue at build time; a car with a factory turbo
   plays its turbo voice stock).
2. Every frame, the pitch the race wants: the curve at the rev step, and for
   20 frames after the throttle is let go at step 8 or more the variant's
   lift-off pattern — offsets of the pitch by a power of two (turbo: ±27
   cents at 15 Hz dying to ±14, the flutter; exhaust: a 54-cent dip and an
   irregular crackle; both: the dip, then the flutter; stock: nothing). The
   pattern is the VOICE's (`fgt_eng_patv`, per car and part state, from
   `engine_voices.py`): a car with a factory turbo (HALCYON C, GLACIER X4)
   flutters stock, as its sample whines, and dips then flutters with an
   exhaust part (audit-1 A1-4). The build refuses a pattern entry with a sign
   and no shift (audit-1 A1-8: `fgsn_pitch`'s shift loop would run 65,536
   times).
3. LAST in the frame, after the music's level and every event: the effect
   channels' status (which effect each plays, `Tad_GetSfxIds` — read at most
   once a frame, and only when a pitch is due, a restart or the release is
   asked for, or every eighth frame, so a frame with nothing to do costs a
   few dozen cycles). If neither plays the engine and one is free (or plays
   the rivals' low-priority voice, which the driver gives way), queue it (an
   event queued that frame wins: lower id). Otherwise, if the pitch moved by
   1/256 of itself (6.8 cents) or more, send it — through
   `Tad_QueueCommandIfIdle`, which queues only if nothing else is queued
   (command OR effect) and the driver has acknowledged the last command, so
   the engine never takes the frame's one IO transaction from anything and
   never leaves a command waiting. What the engine leaves, the rivals' voice
   may use (below). On a PAL frame that runs two race ticks — the game's
   dearest — neither sends anything: the pitch waits a frame (audit-1 A1-1).
4. A pause keys every voice off: the unpause restarts the engine in place.
   At the flag it is released (`SET_SFX_PITCH`'s release bit) in the first
   free frame; the race's exit releases it too if it is still asked for.

So in a race the engine voice holds one effect channel throughout, and the
events, surface loops and the rivals share the other. An event that takes the engine's
channel (only one that arrives while the other channel is held by an
uninterruptible cue, or the rocket start's squeal) holds it to its end, and
the engine comes back on the next free frame. Measured on the console,
whole races on both consoles, against a control build that never sends the
pitch: every music command sent in the frame it was queued and the sequence
of them identical, no command ever left waiting, the song's tick never
drifting — `docs/audit/forge_gt-engine-audio-impl.md`.

### The rivals

The owner: *"hear the audio of the other cars we're nearby or passing …
keep the other class of car's engine noise in our audio memory and play it
at a lower volume on the other sfx channel … If there's more than one car
present, lets just go with a generic 2 engine noise."* So:

* **Near** is a square around the player's car: a rival whose larger of
  |dx| and |dy| (world texels) is under **256** (`FGSN_RIV_FAR`; about
  fourteen car lengths — the cars collide inside 18; a car ahead that far is
  a third of the way up the floor) — ahead, behind, alongside, or across a
  hairpin, where a real car would be heard too. (Until 2026-12 it was 160:
  in the owner's playtest cars in plain view up the screen were silent.)
* **One rival near**: its model's family loop, stock (`rival_<family>`: the
  same sample the player's voice of that family plays, already in audio RAM;
  the effect is its own so the driver's report can tell it from the
  player's). **Two or more**: `rival_pack`, one looped sample of two engines
  at once (`engine_voices.synth_pack`: the V8's uneven loop eight times over
  under an even four 33 firings to its 32 — 53 cents above it — so the two
  beat slowly, about 5 Hz at mid revs, 6 dB deep: two cars a little apart in
  revs, not a cacophony). A change between the two waits until the new count
  has held about a second (30 of `fgsn_rival`'s even frames; at once if the
  voice is silent), fades the old one out and brings the new one in from
  silence.
* **Pitch**: the NEAREST rival's own curve (`fgt_eng_pitch` of its model) at
  the rev step its speed gives through the player's automatic gearbox
  (speed in 64ths of its top speed — six shift-and-subtract steps, the ALU
  being the race's — then `fgtr_rev_tab`, four steps lower off the
  throttle): so a rival shifts gear as it accelerates, as the player's
  engine does. **Doppler**: once the nearest rival's distance has fallen by
  3 texels since the last turn it is closing and sounds 1/32 (54 cents)
  high; once it has grown by 3 it is going away and sounds 54 cents low —
  passing the player it drops 108 cents (a semitone: until 2026-12 it was
  1/64, 54 cents, which nobody noticed).
* **Volume**: (256 − d) × 3/4 of channel volume, at most the effect's own
  loudest (`fgsn_riv_vmax`: four 90, V8 67, flat 77, six 74, proto 87, pack
  102 — the loops are not equally loud), so full at 120–166 texels and
  nearer; silent at 256. Each loudest is set so a rival alongside sits
  about **3 dB under the player's engine** (110 … 132), measured on the
  S-DSP — each voice's OUTX × VOL, rival against engine, every player car
  against every rival family: −1.7 to −5.0 dB, mean −3.2; never above it
  (`test_a_rival_alongside_is_heard_within_6_db_of_the_players_engine`).
  Until 2026-12 it was (160 − d) / 2, at most 56: 8–12 dB under the engine
  and 12–18 dB under the whole mix in a race, inaudible (the owner's
  playtest; `newtracks/rival_audio/STATUS.md`). Faded with the forked
  driver's `SET_SFX_VOLUME` (patch 0003): a step of at most 16 a command,
  sent only when the wanted volume differs from the sent one by 4 or more
  (or is 0), so a fade in from silence is up to seven commands (~0.12 s NTSC
  at one a frame).
* **Events keep priority.** The rivals' effects are LOW priority, and the
  forked driver gives a channel playing a low-priority effect to any new
  effect when both channels are busy — so every event (an impact, the
  countdown, the lap chime, the rocket squeal) and every surface loop (the
  squeal, the rumbles) takes the RIVALS' channel, never the player's engine,
  and plays to its end. The rivals' voice is started only into a FREE
  channel with the player's engine on the other, always from silence (its
  effect's `set_volume 0`), so when an event is over it fades back in: no
  click. With nobody near and the volume down to 0 the effect is released,
  giving song channel G/H its doublings back.
* **The command budget**: music first, then the player's engine, then the
  rivals — one IO transaction a frame for the whole game, and the rivals'
  only through `Tad_QueueCommandIfIdle` / `Tad_QueueSoundEffectIfIdle` (both
  queues empty, the driver's last command acknowledged), so a rival command
  never delays anything and is never left waiting. Per frame at most one of:
  a start, a volume step, a pitch (when it moved by 1/64 or more: a rev step
  or the doppler's turn), a release; volume and pitch both due go in turn,
  and after a start (or a fade back in) the pitch goes first — the effect
  starts silent at its own literal pitch, so it is never heard there
  (audit-2 N1: the turn was inverted and the voice rose for up to ~14
  frames at the literal pitch).
  `fgsn_rival` works out what is wanted on alternate frames — even frames
  who is near (effect, volume, the nearest car), odd frames that car's pitch
  and doppler — so the voice's wanted values move 30 times a second (25
  PAL), and no frame pays for both halves; on a PAL two-tick frame neither
  runs.
  Whole races (`tests/test_forge_gt_engine_audio.py`; two races on each
  console, the pursuit driver): the rivals' voice held a channel on 5–17 %
  of racing frames, and while it was heard took 15–27 IO transactions a
  second (at most 29 in any one second); every music command was sent in
  its frame and identical to the control build's, every music channel played
  the same notes, the engine's pitch never waited more than 3 frames, and no
  event was ended early (docs/audit/forge_gt-engine-audio-remediation-1.md
  has the counts).

Surface loops (`tyre_squeal`, `kerb_rumble`, `offroad_rumble`): **every 10
frames while the condition holds**, queued after the cues, only if the queue
is empty, otherwise next frame. Play one surface loop at a time.

```
events      -> Tad_QueueSoundEffect / Tad_QueuePannedSoundEffect, any frame
surface     -> if (on_surface && frames_since >= 10 && queue empty) queue it
music       -> fgt_music_tick: Tad_QueueCommand (its level)
engine      -> fgt_engine_send: not playing && a channel free -> queue its effect
               else if |want - sent| >= sent/256 -> Tad_QueueCommandIfIdle(SET_SFX_PITCH)
rivals      -> fgt_rival_send (only if the engine queued nothing):
               not playing && near && engine on one channel && the other free
                  -> Tad_QueueSoundEffectIfIdle(rival effect)   (it starts silent)
               else a volume step (Tad_QueueCommandIfIdle(SET_SFX_VOLUME)),
                    or the pitch (SET_SFX_PITCH), or the release
Tad_Process -> once, last
```

The renders for review (`tools/fgt/engine_review.py`): every family stock
and modded, a sweep up and down and a simulated lap, through the forked
driver; `metrics_engine.txt` beside them measures the firing rate at held
steps against the curve (within a few cents, stock) and the top-end energy.

## What was verified, and how

Compiled: `tad-compiler check` and `ca65-export` at the pin, all eleven
songs within audio RAM. Through four rounds of changes — the front-end
rewrite; the round leads and two new race songs; the soft-front leads; the
same lead on `race_a`–`race_d` — no existing song id and no effect id has
changed (`race_e = 10` and `race_f = 11` were added at the end; the last two
rounds left the enums byte-identical). After each round the review renders
of every song that round did not edit, and of every effect, were
byte-identical to the renders before it. In the last round that is `title`,
`garage`, `results`, `race_e`, `race_f`, `win`, `lose`, the three
`sfx_*.wav` and the two `race_*_with_engine.wav` of the new race songs;
`metrics_sfx.txt` changed in one line, the `race_a` race mix.

The export was linked into the GT ROM (`make forge_gt`: the generated link
asserts hold) and `tests/test_forge_gt_audio.py` passed against that ROM —
music sounding on the title, in the menu and in the race; the engine voice;
pause; both scene-change fades; the right song in audio memory on each
screen and circuit — in a private copy of the tree, not in the repository
tree itself.

Rendered and measured (`review/metrics.txt`, `review/metrics_sfx.txt`), not
listened to by their author. The owner has heard the front end and the two
new race songs with the soft-front lead and asked for the four older race
songs to take it. Nobody has yet heard those four as they now are in the
project (renders of them with this lead, on their old ticks and before the
last level settings, were made for comparison a round earlier).

- every song in stereo and in mono mode: peak, clipped-sample count (zero
  everywhere), RMS, quietest and loudest second, longest silence;
- every channel solo: RMS, peak, spectral centroid, share of time sounding —
  the balance was tuned against these;
- the six-channel mix without G and H;
- every looping song for one extra pass: correlation of the 50 ms RMS
  envelope of pass 2 against pass 1 (0.9988–1.0000) and the level difference
  (within 0.01 dB — the echo does not build up, and no channel comes round
  the loop on a different instrument or volume than it started with);
- all eight channels of every song are the same length in ticks, so nothing
  drifts across the loop;
- every effect alone (length, peak, RMS); the engine voice at every third
  rev step held (firing rate from the waveform period against the car's
  curve; level continuity); swept up and down; engine + squeal + events
  contending for two channels (the render has no restart: the game's
  fgt_engine_send brings the engine back, the render does not); a race song
  with the engine and events
  on top.

The numbers say the songs are in tune, in time, balanced to the stated
targets, loop without a level step and do not clip. They do not say the
music is good. That needs ears: `review/` has a 16 kHz mono wav of every song
(one pass and the seam), the effects, an engine sweep and a race mix for
`race_a`, `race_e` and `race_f`.
