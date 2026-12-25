# Terrific Audio Driver (modified)

SUPERFORGE GT's music and sound run on
[Terrific Audio Driver](https://github.com/undisbeliever/terrific-audio-driver) by
Marcus Rowe (undisbeliever), used under the zlib license.

> **This is a modified version, not the original.** Our changes are marked
> `SUPERFORGE FORK` in the code. If something breaks here, it's ours to fix, so please
> don't report it to the original project.

## What we changed

| Change | Why the game needs it |
|---|---|
| [Detune a music channel](patches/0001-set-channel-detune.patch) while it plays | Not used by GT. It comes from our wider SNES game kit |
| [Bend a sound effect's pitch](patches/0002-set-sfx-pitch.patch) while it plays | The engine is one long note that follows the revs |
| [Set a sound effect's volume](patches/0003-set-sfx-volume.patch) while it plays | Rivals get louder as they come closer |
| Low-priority effects give way to new ones (also in patch 3) | A crash can interrupt a rival's engine, but never yours |
| Sample banks | Each song can bring its own instruments |

The three patches change the driver that runs on the SNES's sound chip. The console-side
code in `tad-audio.s` and `tad-audio.inc` gains the calls to use them. Each patch file
explains its change in detail.

### Sample banks

Sound memory is only 64 KB, so one set of instruments can't cover every song. The game
keeps several sets in the cartridge. If a song needs a set that isn't loaded, the loader
fetches it first. This part is only in `tad-audio.s`.

## Using it

The changes are off by default. Build with `TAD_SUPERFORGE_FORK` for the new calls, and add
`TAD_SUPERFORGE_CHUNKS` for sample banks. Without them, `tad-audio.s` builds as the
original does.

## Rebuilding the sound data

You only need this if you change the driver, the songs or the sounds. The finished data is
already in the repo.

```bash
git clone https://github.com/undisbeliever/terrific-audio-driver.git /tmp/tad
git -C /tmp/tad checkout 822164b
for p in vendor/tad/patches/*.patch; do git -C /tmp/tad apply "$PWD/$p"; done
cargo build --release --manifest-path /tmp/tad/Cargo.toml -p tad-compiler
```

## Versions

Based on commit `822164b` (just after v0.3.0).

| File | Original (sha256) | Ours (sha256) |
|---|---|---|
| `tad-audio.inc` | `63782062d67c735ca2baa2c75c06413f222e6b8dd420b73a59ba6225befff088` | `2d483ea2ec5ed3bab3d594766b98a1dd4120e96f7559265d873c6548cc0b8321` |
| `tad-audio.s` | `3ee69484c61f831201031721982ac91dacbbca3d72b634b63cea1a1844a1c822` | `0cbd0c93bf452f55db4edbad98b4b62aeb1350ffd1fa632eda78086a9eb126f0` |

Our own detailed notes are in [NOTES.md](NOTES.md).
