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

### A sting that loads under the running race cannot change bank (surprise, MEDIUM)

The bank plan assumed that a bank reload costs only the time of a load
screen. One reload does not. At the flag the game loads `win` or `lose`
while the race runs on; the run home can afford only 64 bytes a frame of
audio upload (`FGT_STING_SLICE`, audit-7 A7-1). A 35 to 48 KB common-data
reload at that rate takes about ten seconds, so the RESULTS screen's song
superseded the sting and the sting was never heard. The first banked build
lost both stings, and the load trace showed it (`win` never reached
PLAYING).

The rule that follows is that every bank holding a race song must also hold
the stings. The export now lets a song sit in several banks (it plays in
whichever is loaded). `race_c` and `race_f` fit on their own but have no
room for a sting, so they stay on the old voices with `win` and `lose`.
About 30 minutes. A dispatch that adds banks should list which loads happen
under gameplay, not only which screens change.

### The audio upload costs about 0.32 scanline a byte, so bank reloads have a floor (clunky, LOW)

The loader's 512 bytes a frame took about 164 lines. Run during the race
grid's frames, that pushed them past their end, which skipped a frame
each: the green came 50 frames late on the first race. A 34-48 KB bank
therefore needs 42 or more frames of the audio CPU even with the CPU doing
nothing else. The usable lever is the slice per context: 656 at boot (the
intro's frames have the room), 512 in menus, 384 on the grid, 64 after the
flag. Measure with `US_LOAD_V` before raising one. About 20 minutes.

### A reload under the grid ate the first countdown beep, and no test caught it (surprise, MEDIUM)

The menu-to-race bank reload ran on over the race scene's first 94 frames.
The driver accepts no effect while it is loading, so the countdown's first
beep (frame 41) was never played and the engine started at frame 111
instead of 19. The race itself was unchanged tick for tick (the lockstep
traces compare game state, not sound), and `test_forge_gt_engine_audio`'s
failures were the first sign; they look like timing flakes until you read
the window the test measures. A per-frame listing (music, engine, beeps,
green; `grid_engine.py` with the resume notes) showed it in one run. The fix
is to finish the load in the menu's exit, behind the blank screen. Any
change to load timing should get that listing, int23 against the new ROM,
before the suites. About 40 minutes.
