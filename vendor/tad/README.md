# `vendor/tad` — Terrific Audio Driver ca65 API (vendored, **MODIFIED**)

Two files from https://github.com/undisbeliever/terrific-audio-driver
(`audio-driver/ca65-api/`), © Marcus Rowe, **Zlib licence** — SPDX headers
intact.

> **THIS IS AN ALTERED VERSION OF TERRIFIC AUDIO DRIVER, NOT THE ORIGINAL.**
> Zlib licence clause 2 requires an altered source to be plainly marked as
> such, so it is marked here, in the header of each patch under `patches/`,
> and inside the changed code itself (every altered region of `tad-audio.s`
> and `tad-audio.inc`, and every region patch 0002 adds to the driver, says
> `SUPERFORGE FORK`; patch 0001 marks its version line and compiler asserts
> "SuperForge fork"). Do not report behaviour of this build to upstream as
> if it were theirs.

**Based on upstream commit `822164b` = `v0.3.0-48-g822164b`**, fetched fresh
from upstream on 2026-07-30 — a copy of a copy is not a provenance source, so
the bytes came from the project that publishes them.

| file | sha256 AS VENDORED (upstream, before our changes) | sha256 NOW |
|---|---|---|
| `tad-audio.inc` | `63782062d67c735ca2baa2c75c06413f222e6b8dd420b73a59ba6225befff088` | `125a8622ddaafd3e9b7c33eb471cd4301a8f0b815139e0b8512c1e9f98c5aef0` |
| `tad-audio.s` | `3ee69484c61f831201031721982ac91dacbbca3d72b634b63cea1a1844a1c822` | `27d779c1da6c5cef5f4abab6d524480b5d08aff217ad1f635937f1f2950b9fa7` |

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
field: music channels only.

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
  the first page is full). The driver binary is **3,327 B** (upstream 3,218;
  0001 alone 3,244), one byte under `tad-audio.s`'s own link assert
  `Tad_AudioDriver_SIZE < $d00`; growing it further needs that assert
  revisited.

With `TAD_SUPERFORGE_FORK`, the S-CPU API gains two calls (in `tad-audio.s`,
so the APU ports stay this file's alone):

* `Tad_QueueCommandIfIdle` — queue a command only if THIS frame's
  `Tad_Process` will send it: the command queue and the effect queue empty, a
  song loaded, the previous command acknowledged. Such a command never waits
  into the next frame, so it can never hold up a command queued after it.
* `Tad_GetSfxIds` — X = channel 8's effect id (low byte) and channel 9's
  (high), read twice for a stable value; carry clear while a song is not
  loaded or the last command is not yet acknowledged.

**`TAD_IO_VERSION`: 20 → 21 (0001) → 22 (0002).** `tad-audio.s` exports the
version and the generated `tad_audio_data.asm` link-asserts against it, and
the Rust compiler crate asserts it twice — three independent places, so a
driver and an API that disagree refuse to link (or the compiler refuses to
build) rather than producing a subtly wrong ROM.

The protocol had room: the command field is four bits, sixteen slots,
upstream uses eleven. 22 and 24 are now taken; 26, 28 and 30 remain.

## Rebuilding the patched driver

The export under `assets/fgt_audio/export/` is checked in, so this is only
needed when the driver or the audio project changes.

```bash
git clone https://github.com/undisbeliever/terrific-audio-driver.git /tmp/tad
git -C /tmp/tad checkout 822164b
git -C /tmp/tad apply vendor/tad/patches/0001-set-channel-detune.patch
git -C /tmp/tad apply vendor/tad/patches/0002-set-sfx-pitch.patch
cargo build --release --manifest-path /tmp/tad/Cargo.toml -p tad-compiler
```

The SPC700 assembler is a crate inside that repository; the compiler's build
script assembles the driver and embeds it (`include_bytes!`), so the export
carries the patched driver. Verified: both patches apply cleanly to a
pristine `822164b`, and the compiler built from them reproduces the
checked-in GT export byte for byte.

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
