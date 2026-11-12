## SUPERFORGE GT front-end music rewrite — `title` / `garage` / `results` (2026-11-12)

Entries for `docs/dx_paper_cuts.md` (or `docs/fgt/dx_paper_cuts_audio.md`,
next to the first composer's). Written outside the tree because the
worktree was read-only for this sprint. Tags: clunky / easy / surprise, and
HIGH / MEDIUM / LOW by cost.

### A song's tick length decides whether the game's fade test passes — surprise, HIGH

The audio driver applies `SET_GLOBAL_MUSIC_VOLUME` to the voices only when it
next processes the song, i.e. once per **song tick**
(`audio-driver.asm`: `volShadowDirty_music` is consumed inside the music-tick
block). `fgt_music_tick` steps the volume once per video frame, and on
menu → race it stops the old song about six frames in. A song written at the
default `#ZenLen 96` and a moderate tempo has a tick longer than a frame
(132 BPM → 19 ms), so the voices lag the fade by a step or two.

What it cost: the first draft of the new `garage` compiled, passed
`tad-compiler check`, rendered, measured clean on every number in
`review/metrics.txt` — and failed
`tests/test_forge_gt_audio.py::test_the_music_fades_out_with_the_screen_and_is_never_cut`
("stopped at frame 6 with the level at 75 of 184", limit a third). Nothing in
the audio project's own tooling can see this; it only shows in the ROM. I
found it only because I chose to link a private copy of the tree, which the
brief did not ask for. Had I delivered "compiled and measured, not linked"
(what `assets/fgt_audio/README.md` described as the state of the art), the
failure would have surfaced at integration, as a red game test with a cause
that reads like a game bug.

Fix shipped: same notes with `#ZenLen 192` (9.5 ms tick); 27 % at the stop,
identical to the old song. Now documented in the README ("Tick length and
fades") and in both MML files.

Suggested follow-ups: (a) a cheap gate in the audio project's own check —
"every looping front-end song has a tick ≤ 16 ms" is one line over
`fgt-render info` (`timer * 0.125`); (b) look at the race songs' exits:
`race_b` has a 21.5 ms tick and `race_a` 16.9 ms, and only title → menu and
menu → race are tested.

### The brief said the game boots the driver in mono; the game selects STEREO — surprise, LOW

`game/forge_gt/main.asm` sets `Tad_audioMode = STEREO` before the first song
loads. `assets/fgt_audio/README.md` and `docs/fgt/dx_paper_cuts_audio.md`
describe the driver default (mono) and say stereo "needs the game to select
it"; neither says that it now does. I mixed for both, so nothing was lost,
but "check the mix in the mode the game uses" was pointed at the wrong mode.
README corrected in the deliverable.

### `audio_review.py` cannot be pointed at a copy of the project — clunky, LOW

`ROOT`, `PROJECT` and `REVIEW` are derived from the script's own location, and
it rewrites `review/metrics.txt` only when run with no song names. Working
in a private copy needed a wrapper that imports the module and overrides
three globals (`scripts/review.py`). A `--project` argument would do it.
Related: every review is nine sequential emulator runs per song; the whole
project takes about two minutes, fine, but a one-song iteration still
renders eight solo channels.

### The review metric "sounding N % of the time" does not measure what the README's target is about — clunky, MEDIUM

The README's craft rule is "the lead sounds 40–75 % of the time". The tool
counts every 20 ms window above −60 dBFS, which includes the echo and
release tails: it reads 84–88 % for every lead in the project, old or new,
and so cannot tell a lead that rests from one that does not. I wrote a
direct-sound measure (windows within 9 dB of the sustained level;
`scripts/duty.py`) and checked it against hand counts of note lengths
(75.1 vs 75.0, 72.1 vs 71.9, 74.4 vs 74.0 %). By that measure the three
existing race leads I tried play 88–97 % of their loops — the documented
target was never met by the songs that document it. Worth either promoting
the direct-sound measure into `audio_review.py` or rewording the README.

### No tool answers "is this a wrong note?" — clunky, MEDIUM

A composer who cannot listen has no way to catch a clash. I built a
transcriber (solo render → pitch per sixteenth by autocorrelation) and a
pairwise semitone-clash report (`scripts/transcribe.py`, `harmony.py`). It
caught one outright error (two different chords in one bar: an F♮ arpeggio
under an F♯ harmony) and three kinds of held dissonance, seven occurrences,
of exactly the "lounge" colour the owner had objected to (major sevenths and
ninths sitting on the beat). It also caught, via the project tool's own loop
correlation (0.9882, +0.11 dB), a channel that came round the loop on the
wrong instrument and volume. Roughly an hour to build, including one false
start: a Hann-windowed autocorrelation is biased against long lags and
reported every bass note below about 60 Hz as silence until I divided by the
window's own autocorrelation. If a second composer pass is ever briefed,
these two scripts are the thing to hand over.

### cc65 is not on the default PATH of an agent shell — clunky, LOW

`ca65` lives in `~/toolchains/src/cc65/bin`, which the sessions running the
game's tests have on their PATH and a fresh agent shell does not; `which`,
`dpkg` and a filesystem search all came back empty and I found it by reading
another session's environment. One line in AGENTS.md (or a `tools/env.sh`)
would have saved the search. Likewise `SF_MESEN_HOME`: the default
emulator home is shared (`/tmp/mesen_home`), so a second tree running
`forge_gt` tests would have shared the battery file with the sessions already
running — it is documented in `vendor/mesen_runner.py` but nowhere an agent
would look before running a test.

### Stale text the change leaves behind in the shared tree — easy, LOW

Could not be fixed from a read-only seat; listed so they are not lost:
`tests/test_forge_gt_audio.py:71` (comment: "the garage tune is the
sparsest: a rim-click groove with rests") and
`engine/features/fgt_tad_rom/feature.toml:6` ("export to 36 KB"; now
37,754 B).

### What was easy — easy

`tad-compiler` at the pin built first time from the README's three lines;
the baseline export reproduced byte-for-byte before I changed anything,
which made "the six other songs are untouched" a `cmp` instead of a claim;
`fgt-render --mask` made per-channel measurement trivial; MML compile errors
name the line and column.
