# Music and sound

Every song, sound effect and engine in SUPERFORGE GT is in this folder. For how it all
came together, read [How the sound was made](../../docs/sound.md).

| | |
|---|---|
| [`songs/`](songs) | The songs, as text files you can read and edit. Each folder has one song and, for races, its victory and defeat tunes |
| [`library/`](library) | The instruments |
| [`sound-effects.txt`](sound-effects.txt) | Every sound effect |
| [`samples/`](samples) | The sounds behind the effects and engines |
| [`banks.json`](banks.json) | Which songs share a set of instruments |
| [`banks_export/`](banks_export) | The finished data that goes into the game |

`race_a` to `race_m` are the race songs:

| Song | Circuit |
|---|---|
| `race_a` | SUNSET BAY |
| `race_b` | None now. It was NEON HARBOR's first song, and it's still in the music test |
| `race_c` | RED MESA |
| `race_d` | GRAND CIRCUIT |
| `race_e` | PINE RIDGE |
| `race_f` | SAKURA RING |
| `race_g` | RUNWAY 27 |
| `race_h` | MAPLE KNOT |
| `race_i` | GREYWALL DAM |
| `race_j` | ICE MIRROR |
| `race_k` | SEVEN ARCHES |
| `race_m` | NEON HARBOR |

To change a song or a sound you'll need our
[modified sound compiler](../../vendor/tad/README.md#rebuilding-the-sound-data). Then run
this from the top of the repo and build the game as usual:

```bash
FGT_TAD_COMPILER=/tmp/tad/target/release/tad-compiler python3 tools/fgt/audio_banks.py export
```

Our own detailed notes are in [NOTES.md](NOTES.md).
