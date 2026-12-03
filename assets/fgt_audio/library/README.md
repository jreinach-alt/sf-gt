# `assets/fgt_audio/library`: the library voices of the swapped songs

These BRR samples are the instruments of the owner's instrument swap: every
GT song was re-voiced from this project's synthesised samples onto the
instrument library of the sibling dungeon-crawler project. Each one is a
per-song TAD project in `../songs/<song>/`. `title`, `garage` and `results`
play the swap's projects as they were; the six race songs play the
composer's recomposition of the swap, each in a bank of its own with its own
`win` and `lose` (each folder's `CHANGES.md` says what changed and why: no
stored sample was edited). Sample banks: `../banks.json`,
`tools/fgt/audio_banks.py`.

## Provenance: synthesised, like everything else here

**No sampled, recorded, downloaded or ripped audio is used.**

- **The library.** The sibling project's script `tools/gen_library_audio.py`
  computes every sample in the library from numbers: a table of per-instrument
  sizes and envelope figures, plus published acoustic facts that the
  library's manifest cites for each instrument. Its engines never read audio.
- **The numbers.** The table of sizes and envelope figures was measured from
  retail titles' sample sets. Only the measurements were kept, never sample
  data.
- **The novelty gate.** Every library sample passed it: it is compared, by
  numbers only, with every sample of the survey those measurements came from,
  and must not resemble any of them. All 23 library instruments behind the
  files here pass (`pass` for each, at the library's thresholds). `clap`,
  the last added (libswap round 2), reads `pass` in the library's gate
  record (`novelty.json`): a head similarity of 0.212 against the 0.45
  threshold, and no cycle or long measure (a one-shot).
- **The swap.** `swap.py`, the swap's own script in the sibling project,
  turned library instruments into these files in one of three ways:
  - **copy**: byte for byte the library's file;
  - **rebuilt**: the library recipe's output, re-pitched by the swap so
    that every note the old voice played stays under the S-DSP's 4x pitch
    ceiling (band-limited, the loop kept whole cycles), and level-trimmed;
  - **chord**: a four-note voicing rebuilt from the library's
    `electric_piano` cycle (its partials, summed at the old chord sample's
    four ratios).

  A looped file starts with a 2-byte loop-point header (the loop block's byte
  offset).
- **Copied here.** The files are copies, kept here so this repository builds
  without the sibling one.

| file | bytes | md5 | from | how | library confidence |
|---|---|---|---|---|---|
| `brass_section.brr` | 6,779 | `8985f4cacef489d304ea9c4c7a40a9be` | brass_section | copy | low |
| `chord_m7.brr` | 1,442 | `5748d90bb3316bef50a68e404bbb71bf` | electric_piano | chord | low |
| `chord_m7b5.brr` | 722 | `b44304913df0db089d5a4fb9de223e79` | electric_piano | chord | low |
| `chord_maj7.brr` | 1,154 | `e6710e9d494d76e1ce54a323ad4ee5a3` | electric_piano | chord | low |
| `chord_quartal.brr` | 1,298 | `d9386f6cdd2cf194fc124f1c6a775917` | electric_piano | chord | low |
| `clap.brr` | 1,800 | `d8df73ea5c93a300239c6b5fa0986f4d` | clap | copy | medium |
| `clarinet.brr` | 1,154 | `d640bbf60fa1cd70e450e8dc6e4a5757` | clarinet | rebuilt | medium |
| `closed_hat.brr` | 1,530 | `a405d38173049a12ebd30baf5ae08ef8` | closed_hat | rebuilt | medium |
| `crash_cymbal.brr` | 4,466 | `4fa9bcc91b8de833908350aa36174c8d` | crash_cymbal | copy | medium |
| `distortion_guitar.brr` | 2,711 | `c36f7fe87f52f1081a24bb5e8b6b15b7` | distortion_guitar | rebuilt | medium |
| `electric_guitar.brr` | 2,054 | `1c55108bce335fd6b5788ba91cd10d03` | electric_guitar | rebuilt | low |
| `french_horn.brr` | 974 | `13af2f459cad7e19d33ddf2f48bfb289` | french_horn | rebuilt | medium |
| `kick.brr` | 2,880 | `e865e43fe5630541e7b492f6c558ce05` | kick | copy | medium |
| `open_hat.brr` | 5,400 | `2b07670e26ad9461501862f887b4a050` | open_hat | copy | medium |
| `rock_organ.brr` | 1,271 | `46fa6e414fc4538c4a5926a9bf84837e` | rock_organ | copy | high |
| `saxophone.brr` | 1,451 | `34139946bc6c682a712c64407d0ca24b` | saxophone | rebuilt | low |
| `shaker.brr` | 1,350 | `3e508cbce9c5cb25520ed39eefb6a2e9` | shaker | rebuilt | medium |
| `slap_bass.brr` | 1,001 | `6d3886dbf9ca0b29329585a467bae158` | slap_bass | rebuilt | low |
| `snare.brr` | 3,600 | `a7ca16fb67d9924d1a06387115884e65` | snare | copy | medium |
| `synth_bass.brr` | 731 | `e2213744fc0a3964237ae0ee717f9743` | synth_bass | rebuilt | high |
| `tom.brr` | 3,600 | `db6da5baff6435dedd954be0834a15ae` | tom | copy | medium |
| `trumpet.brr` | 2,171 | `888a629693b94512d598ba293c79b055` | trumpet | copy | medium |
| `tubular_bell.brr` | 3,107 | `11dff5d61a3aa56d1812b931e6451514` | tubular_bell | copy | medium |
| `upright_bass.brr` | 902 | `b5fc85d868bd12c4626aee980a17d8ab` | upright_bass | rebuilt | medium |
| `violin.brr` | 1,172 | `95b65dd94eb9a1af7651758558f8da23` | violin | rebuilt | medium |
| `wood_block.brr` | 1,260 | `668c2cdc0a25afa2efb7211b0b66e0de` | wood_block | copy | low |

"Library confidence" is the library's own grade of how well the recipe
pins down the instrument's defining character. `low` means that character is
itself estimated, or rests on few measurements. It is not a provenance grade.

`tests/test_fgt_audio_banks.py` holds these files to the checksums above.
