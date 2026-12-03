## SUPERFORGE GT: the instrument-library swap, folded into the game (2026-12-02)

Tags: clunky / easy / surprise, and HIGH / MEDIUM / LOW by cost.

### Per-song sample banks do not fit audio RAM once the effects are counted (surprise, MEDIUM)

The brief asked for per-song (or per-group) sample banks. Each bank would
hold one or more swapped songs plus all of the game's sound effects with their
own samples. The swap's projects each pass `tad-compiler check`, but only
because the swap removed the effects (its README says: "sound effects
dropped"). With the game's 44 effects added back, seven of the eleven songs
are 4,032 to 6,752 B too big for 64 KB, even with a bank of their own. Those
seven are title, garage, race_a, race_b, race_d and race_e.

The effects' samples are about 14.9 KB of BRR, 8 KB of it the engine voices
and the rival pack. Each swapped song's library samples are 31 to 38.6 KB,
and the echo buffers are 10 to 16 KB. The numbers that predict this were
already on record: the title dispatch's notes put the swapped title at
39,132 B of BRR against the game's whole 32,976 B, with 9,048 B free on
race_b. But no one added up "a song's own library set + the effects + echo"
before writing the dispatch.

About 20 minutes, and the sprint stopped at its gate. Next time, run the
one-command audio-RAM check (a project with the song's instruments plus the
effects file, then `tad-compiler check`) before writing a brief that assumes
the result. The evidence and the probe script are kept outside the repo, with
the owner's resume notes.

### The swap snapshot's base project is older than the game's (clunky, LOW)

The swap snapshot's top-level README and project come from an older audio
project: 32 samples and 40 effects. The game now has 52 samples and 44
effects (the engine voices, the rivals' pack, the firework). The brief also
said "40 sound effects". The swap's per-song MML matches the repo's current
MML note for note; only the `@` instrument lines and headers differ. So
nothing was lost. Still, a reader who takes the snapshot's top-level project
as the base would drop four effects and the 20 engine voices without
noticing. Take the effects from `assets/fgt_audio/`, never from the
snapshot.
