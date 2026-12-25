# `vendor/tad` — Terrific Audio Driver ca65 API (vendored, **MODIFIED**)

Two files from https://github.com/undisbeliever/terrific-audio-driver
(`audio-driver/ca65-api/`), © Marcus Rowe, **Zlib licence** — SPDX headers
intact.

> **THIS IS AN ALTERED VERSION OF TERRIFIC AUDIO DRIVER, NOT THE ORIGINAL.**
> Zlib licence clause 2 requires an altered source to be plainly marked as
> such, so it is marked here, in the header of each patch under `patches/`,
> and inside the changed code itself (every altered region of `tad-audio.s`
> and `tad-audio.inc`, and every region patches 0001, 0002 and 0003 add to
> the driver, says `SUPERFORGE FORK`). Do not report behaviour of this build
> to upstream as if it were theirs.

**Based on upstream commit `822164b` = `v0.3.0-48-g822164b`**, fetched fresh
from upstream on 2026-07-30 — a copy of a copy is not a provenance source, so
the bytes came from the project that publishes them.

| file | sha256 AS VENDORED (upstream, before our changes) | sha256 NOW |
|---|---|---|
| `tad-audio.inc` | `63782062d67c735ca2baa2c75c06413f222e6b8dd420b73a59ba6225befff088` | `2d483ea2ec5ed3bab3d594766b98a1dd4120e96f7559265d873c6548cc0b8321` |
| `tad-audio.s` | `3ee69484c61f831201031721982ac91dacbbca3d72b634b63cea1a1844a1c822` | `0cbd0c93bf452f55db4edbad98b4b62aeb1350ffd1fa632eda78086a9eb126f0` |

Both columns are kept: the first is the provenance claim (these bytes came
from upstream), the second is what is on disk (and differs, deliberately).

## Two APIs from one pair of files

The fork is **opt-in per object**. `tad-audio.s` / `.inc` assembled WITHOUT
`TAD_SUPERFORGE_FORK` are upstream's API byte for byte: `TAD_IO_VERSION`
20, no new calls (the new enum members in `.inc` emit nothing). Every rail
except SUPERFORGE GT builds that way, against its own unpatched export
(`assets/audio/`), and its ROM is unchanged by the fork (`make microzero
racer`: md5 identical before and after). GT assembles both its objects with
`-D TAD_SUPERFORGE_FORK` (`Makefile` `FGT_TAD_DEFS`) against the export in
`assets/fgt_audio/`, which is built by the patched compiler.

## The fork, and why it exists

**`patches/0001-set-channel-detune.patch`** (ported from `origin/main`
`9c4a8d93`): IO command 22, `SET_CHANNEL_DETUNE` — a MUSIC channel's i16
detune, which the driver already stored and applied to every `play_note`
and portamento but could only reach from song bytecode. Three-bit channel
field: music channels only. Its driver procedure and its `io-commands.inc`
entry are now marked `SUPERFORGE FORK (patch 0001)` in the source, and a
stale comment ("the only command that writes per-channel state") is fixed
(audit-1 A1-9) — comments only, the assembled driver is unchanged, but the
patch is no longer byte-identical to `origin/main`'s.

**`patches/0002-set-sfx-pitch.patch`** (SUPERFORGE GT's engine voice):

* IO command 24, **`SET_SFX_PITCH`**: parameter 0 = VxPITCH bits 0..7,
  parameter 1 = `rcpppppp` (bits 8..13; `c` = sound-effect channel 8 / 9;
  `r` = release the effect). Ignored unless that channel is playing an
  effect. The pitch goes into the channel's voice shadow, marked dirty (the
  register follows at the next sfx tick, 8 ms at most), and is HELD: every
  later note of that effect takes it, until the channel starts another
  effect. The music channels' note path is untouched (the hold is tested in
  the sound-effect branch only).
* **The status ports**: the driver writes the one-channel effect id that sfx
  channel 8 / 9 is playing (`$ff` none) to its CPUIO2 / CPUIO3 — read by the
  S-CPU at `$2142` / `$2143`, ports upstream's driver leaves unused while it
  runs — after every IO command (before its acknowledgement) and after every
  sfx tick. So a game can tell which channel its effect is on, and whether an
  event has taken it.
* Five bytes of driver state in the last variable page (which grows by five:
  the first page is full). The driver binary with 0001 + 0002 is 3,327 B
  (upstream 3,218; 0001 alone 3,244).

**`patches/0003-set-sfx-volume.patch`** (SUPERFORGE GT's rivals):

* IO command 26, **`SET_SFX_VOLUME`**: parameter 0 = the volume (0..255, as
  the `set_volume` instruction), parameter 1 = `0c000000` (`c` = sound-effect
  channel 8 / 9). Ignored unless that channel is playing an effect. It writes
  the channel's volume and marks it dirty: the voice's VOL_L / VOL_R follow
  (with the pan and the global sfx volume) at the next sfx tick. It shares
  `SET_SFX_PITCH`'s channel decode (the carry tells the two apart).
* **A low-priority effect gives way**: when both effect channels are busy, a
  channel playing a low-priority effect is given to the new effect, whatever
  its class. Upstream drops a new low-priority effect there and picks between
  two interruptible ones by their remaining ticks — which, with GT's
  256-second engine note on one channel and the rivals' on the other, would
  have given an event the ENGINE's channel (it started first). A channel
  whose effect is not a one-channel effect reports `$ff` and does not give
  way.
* No state. The driver binary is **3,366 B**; the driver's code bank,
  `CODE_ADDR` ($274) .. `CODE_END_ADDR` ($fa3), holds 3,375, so **9 bytes**
  are left. `tad-audio.s`'s sanity assert (upstream `< $d00`) is raised, in
  the fork build only, to that real bound (`<= 3375`); the driver's own
  `.codebank` refuses a larger one at its assembly.

With `TAD_SUPERFORGE_FORK`, the S-CPU API gains three calls (in
`tad-audio.s`, so the APU ports stay this file's alone):

* `Tad_QueueCommandIfIdle` — queue a command only if THIS frame's
  `Tad_Process` will send it: the command queue and the effect queue empty, a
  song loaded, the previous command acknowledged. Such a command never waits
  into the next frame, so it can never hold up a command queued after it.
* `Tad_GetSfxIds` — X = channel 8's effect id (low byte) and channel 9's
  (high), read twice for a stable value; carry clear while a song is not
  loaded or the last command is not yet acknowledged.
* `Tad_QueueSoundEffectIfIdle` (0003) — queue a sound effect only if THIS
  frame's `Tad_Process` will send it: both queues empty, a song playing (an
  effect is not sent while paused), the previous command acknowledged.

**`TAD_IO_VERSION`: 20 → 21 (0001) → 22 (0002) → 23 (0003).** `tad-audio.s` exports the
version and the generated `tad_audio_data.asm` link-asserts against it, and
the Rust compiler crate asserts it twice — three independent places, so a
driver and an API that disagree refuse to link (or the compiler refuses to
build) rather than producing a subtly wrong ROM.

The protocol had room: the command field is four bits, sixteen slots,
upstream uses eleven. 22, 24 and 26 are now taken; 28 and 30 remain.

### Sample banks (`TAD_SUPERFORGE_CHUNKS`, CPU side only)

SUPERFORGE GT plays its songs from several sets of common audio data
(`assets/fgt_audio/README.md` "Sample banks"). With `TAD_SUPERFORGE_CHUNKS`
defined (GT's objects only, `Makefile` `FGT_TAD_DEFS`) `tad-audio.s` changes
in four places, each marked `SUPERFORGE FORK (sample banks)`. The driver and
the loader on the audio CPU are not touched:

* **`Tad_LoadSong`** looks the song up in `Tad_SongMask` (the banks that
  hold it, from the game's export). When the loaded bank (`TadSF_bank`, four
  words of low RAM pinned by `engine/features/fgt_tad_rom`) does not hold
  the song, it sets `RELOAD_COMMON_AUDIO_DATA` and records the song's home
  bank (`Tad_SongBank`). The next load then re-sends the common data, as
  upstream's `Tad_ReloadCommonAudioData` would.
* **`TadPrivate_Loader_TransferData`** sends an item as a list of chunks.
  The game's `LoadAudioData` returns the first chunk and leaves the rest in
  `TadSF_chunkNext` / `TadSF_chunkCount`. Where the transfer would have
  ended, the loader waits for the last word's acknowledgement and continues
  with the next chunk, in the same frame, within the frame's byte budget
  (`TadSF_budget`). The audio CPU sees one unbroken stream.
* **`Tad_IsLoadingCommonAudioData`** (new, exported): carry set while the
  state is `WAITING_FOR_LOADER_COMMON` or `LOADING_COMMON_AUDIO_DATA`. A bank
  reload takes many frames, and the driver plays no sound effect while it
  runs; the game uses this to finish a menu page's reload behind the blank
  screen (`FGT_FRONT_BLOCK`) while leaving a song-only load alone.
* **Upstream's early-out** on an unacknowledged spinlock became a forward
  branch round a `clc / rts`: the routine outgrew the short branch.

The loader's own rule, that every word carries a spinlock value different
from the one before, is the export's job: `tools/fgt/audio_banks_export.py`
places chunks so that no seam repeats a value, and checks it.

## Rebuilding the patched driver

The export under `assets/fgt_audio/export/` is checked in, so this is only
needed when the driver or the audio project changes.

```bash
git clone https://github.com/undisbeliever/terrific-audio-driver.git /tmp/tad
git -C /tmp/tad checkout 822164b
git -C /tmp/tad apply vendor/tad/patches/0001-set-channel-detune.patch
git -C /tmp/tad apply vendor/tad/patches/0002-set-sfx-pitch.patch
git -C /tmp/tad apply vendor/tad/patches/0003-set-sfx-volume.patch
cargo build --release --manifest-path /tmp/tad/Cargo.toml -p tad-compiler
```

The SPC700 assembler is a crate inside that repository; the compiler's build
script assembles the driver and embeds it (`include_bytes!`), so the export
carries the patched driver. Verified: the three patches apply cleanly, in
order, to a pristine `822164b`, and the compiler built from them reproduces
the checked-in GT export byte for byte.

## What these are, and what is deliberately NOT here

`tad-audio.s` is the S-CPU side of the driver: the loader handshake,
`Tad_Init` / `Tad_Process` / `Tad_LoadSong` and the queue API. It places its
CPU-side state itself — **16 bytes via `.bss` and 2 bytes via `.zeropage`**
(the fork adds none) — which in this repo land in allocator-pinned claims
(the `audio` feature's `tad_bss` / `tad_zp`; see `engine/features/audio/`).
The lderror asserts in the audio feature's wrapper refuse the build if the
linker and the allocator ever disagree.

The SPC700 loader + driver **binaries** are not here — `tad-compiler
ca65-export` embeds them in the audio-data blob (loader at offset 0, driver
at offset 116, exported as `Tad_Loader_Bin` / `Tad_AudioDriver_Bin` by the
generated `.asm`). Regeneration instructions live in `assets/audio/README.md`
(the upstream driver, every rail but GT) and `assets/fgt_audio/README.md`
(the fork, GT).

## Rules

- **Change these files only as a marked fork change**, inside
  `.ifdef TAD_SUPERFORGE_FORK`, so the upstream build stays byte-identical;
  all other SuperForge adaptation (memory-map defines, segment names,
  integration asserts) lives in the wrapper under `engine/features/audio/`.
- These files are outside the `no_literals` scan scope by placement
  (`vendor/` is not in any game's ASM list) — deliberate.
- To upgrade TAD: pick the new upstream commit, re-copy both files, re-apply
  the fork's regions and the patches, update the pin + hashes here, and
  re-run the audio run-gates — compatibility is proven by the loader
  handshake + audible-playback tests, never assumed.
