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


## SUPERFORGE GT audio, second pass — round leads, `race_e`, `race_f` (2026-11-12)

### Nothing in the review tooling could have predicted "shrill" — clunky, MEDIUM

`audio_review.py` reports one spectral number per channel, the centroid. The
lead the owner called shrill had the SAME centroid and the same share of
energy above 3 kHz as the brass lead of the song it replaced, which nobody
had objected to (3.7 kHz / -10.3 dB against 4.0 kHz / -9.5 dB). What differed
was register: a single-cycle sample has no fixed filter, so its spectrum
climbs with the note, and the new hooks sit a fifth to an octave higher. The
figure that does move is the energy share above 3 kHz measured per held note
(-9.9 dB at G5, -7.3 dB at D6 for the old saw). `scripts/bright.py` (level,
A-weighted level, centroid, energy above 3 / 5 / 8 kHz, lead against rhythm
section and harmony) and `scripts/alias.py` (per-note harmonic against
inharmonic energy) now exist; the per-channel ">3 kHz" column would be a
five-line addition to `audio_review.py` and would have put a number on the
owner's note before he had to make it. The same measurement says the four
older race songs have the profile he objected to; he has not been asked.

### `finish()` normalises every sample to the same PEAK, so swapping an instrument moves its loudness — surprise, LOW

`gen_audio_samples.py` scales each wave to 0.72 of full scale. A rounder wave
has a lower crest factor, so at the same MML volume the round saw came out
2.8 dB LOUDER than the saw it replaced and the round brass 4 dB louder,
while the round pulse came out level in RMS and 0.5 dB quieter A-weighted. An instrument swap is
therefore never level-neutral; volumes have to be re-measured (lead V90 ->
V58 for a 2 dB cut). Cheap once known, but a "drop-in" replacement sample is
not a drop-in. A note next to `finish()` or an equal-RMS option would do.

### README numbers are hand-copied from tool output in four places — clunky, LOW

Adding three small samples moved the audio-RAM end and free bytes of all
eleven songs, the export size, the bank split and the common-data size:
twenty-odd numbers retyped from `fgt-render info` and `metrics.txt` into
README tables, in a file that also quotes them in prose. Both passes had to
do it and both needed a second sweep for stragglers. A generated numbers
block (or a test that compares the README table against `fgt-render info`)
would remove the class.

### The effects review hard-codes `race_a` for the "what a race sounds like" mix — clunky, LOW

`audio_review_sfx.py` builds its engine sweep, event list and queue protocol
inline in `main()` and renders them over `race_a` only. To give the owner the
same mix for the new songs I imported the module and replayed its recipe
from a wrapper (`scripts/review_sfx.py --race-ef`). With six race songs, a
loop over them (or a song argument) belongs in the tool.

### Review wavs sit 5 % under the 2 MiB committed-file tripwire — surprise, LOW

`audio_review.py` splits a render at 62 s, which is 1,984,044 B of 16 kHz
mono; the name tripwire fails any file over 2,097,152 B. `race_e.wav`
(61.9 s) is 1,982,460 B. It passes, but the two limits were clearly not
chosen together, and a 16-bit header change away from failing a gate that
reads like a licensing check.

### Stale text this pass leaves in the frozen tree — easy, LOW

`engine/features/fgt_tad_rom/feature.toml:5-6` ("nine songs, forty effects
and twenty-eight samples export to 36 KB": now eleven, forty, thirty-one,
41,739 B), `docs/fgt/art_bible.md` section 6 ("four race themes ... one per
pair of tracks"), `tests/test_forge_gt_audio.py:71` (still), and the engine's
modulo-four song rule itself.

### What was easy — easy

Appending instruments and songs at the END of their lists changed no id and
not one sample of any untouched render: all twelve unedited review wavs and
`metrics_sfx.txt` came out byte-identical, so "the rest is untouched" was a
`cmp` again. An out-of-range brass note was a compile error with line and
column. `SF_MESEN_HOME` plus a tar snapshot made the private ROM check a
five-minute job the second time.


## SUPERFORGE GT audio, third pass — the front of the lead note, against a reference (2026-11-12)

### "Soft" did not mean what the brief assumed, and only a measurement could say so — surprise, HIGH

The request was to soften the front of the lead "in the way the reference's
is", and the working assumption (mine included) was a slower attack: a longer
ADSR ramp or a dull-then-opening sample. Measured, the reference lead does
the opposite at the very start: instant hardware attack, 90 % of its level
in 1.9 ms at C5 — faster than ours was (5.1 ms). Its softness is that the
level then falls to half and blooms back over sixteen cycles, that the pitch
does not move for 230 ms, and that it sits lower in pitch and in the mix.
Had I gone by the brief's vocabulary I would have delivered a 10–16 ms
attack and called it reference-informed. A large part of the pass went into
getting a measurement clean enough to trust; the lesson for the next brief
of this kind is to ask for the envelope first and name the remedy second.

### In-song onset measurement on our own leads was abandoned — clunky, MEDIUM

I wrote an onset analyser that finds notes starting from silence in a solo
render. It never produced usable numbers for our songs: the echo keeps the
solo channel above any sensible silence threshold between notes, and
`fgt-render` has no way to turn the echo off for a render. For the
reference the same tool mis-aligned on the tail of the previous note. Both
were replaced by single notes: the reference sample keyed directly on the
emulator with the driver parked, ours through a three-line probe song. The
analyser is not delivered. An `--no-echo` flag on `fgt-render` (one DSP
write per buffer) would have made the in-song version work.

### A numpy uint8 shift produced a round of wrong conclusions — surprise, MEDIUM

`regs[i, v*16+3] << 8` on a row of a `uint8` array is 0, silently. For a
while every pitch in my register view was its low byte only, which turned a
slow vibrato into what looked like a legato run of fast ornaments — and I
had started describing the reference lead as "slurred figures" before a raw
dump contradicted it. The fix is `int(...)` before the shift; the lesson is
the one in this repository's own notes about measurement harnesses: a
transcript that reads plausibly is not a verified one.

### Muting voices by zeroing their volume registers leaks — surprise, LOW

To solo a voice of a snapshot I first zeroed the other voices' VOL registers
before every 8 ms buffer; the driver rewrites them often enough that the
"muted" mix was only 15 dB down. Zeroing the BRR data of the unwanted
samples in the RAM image (headers kept) is exact and needs no register
writes. Worth knowing for anyone else soloing a snapshot.

### The emulator crate plays a snapshot in thirty lines — easy

`shvc-sound-emu` (inside the pinned terrific-audio-driver clone the review
tools already need) takes a 64 KiB RAM image, CPU and DSP registers and
returns audio 256 samples at a time; a snapshot player with register
logging, sample solo and a single-note mode was about 200 lines and built
in fifteen seconds. No second emulator, no shared home directory.

### In-place replacement of samples changes nothing else — easy

Replacing the three `_round` samples in place (same names, same positions,
longer data) and appending one instrument left the enums byte-identical and
all twelve untouched review renders and `metrics_sfx.txt` byte-identical
again. The README's numbers still had to be retyped by hand (see the second
pass).


## SUPERFORGE GT audio, fourth pass — the round lead on `race_a`–`race_d` (2026-11-12)

### A shipped race song was being cut at 46 % at the flag, and no test looks there — surprise, HIGH

`race_b` has had a 21.5 ms tick since the first composer wrote it. Since the
game began fading every change of song through the driver's volume command,
the flag's sting takes the race song down two steps a frame and stops it at
nought — but the driver applies a step only on a song tick, so `race_b` was
being stopped at 46 % of its level after four steps, where `race_e` (8.9 ms)
goes down to 19 % in seven. `tests/test_forge_gt_audio.py` measures this
fade for title -> menu and menu -> race only; nothing drives a race song
into a song change. I found it with a probe that writes the sting's id into
`US_SONG_NEXT` during a race on each circuit (`scripts/flag_fade_probe.py`,
in a private tree). Rewritten on `#ZenLen 192`, `race_b` now goes
to 19 % in seven steps. The probe is ten lines from being a sixth test.

### "Tick under one video frame" is the wrong bound — surprise, MEDIUM

The rule I wrote two passes ago, and the brief repeated, was "keep the song
tick under a frame". The probe says that is only enough to keep the fade
stepwise: songs at 14–16 ms (`race_c`, `race_d`, `race_f`, and by the same
arithmetic `title`) are stopped at 32 %, one step short of the ramp; songs
at 11.25 ms or less get all of it (19 %). The honest rule is "about 11 ms or
less", and three songs cannot meet it without a tempo change: the tick is
an integer number of eighths of a millisecond, the beat an integer number
of ticks, and 125 and 119 are divisible by neither 2 nor 3 (`race_f` could:
114 * 2/3 = 76). If the full ramp matters, the cheaper fix is on the game
side — hold the last volume step one frame longer before stopping the song
— and it would fix every song at once. README corrected.

### `#Tempo` cannot express every re-timing — easy, LOW

`race_a`'s tick was 16.875 ms (timer 135). Halving it needs timer 67.5.
`#ZenLen 144` with `#Timer 90` gives 11.25 ms and the identical tempo, with
every note length in the file still a whole number of ticks (it uses
nothing shorter than a sixteenth, and no dotted sixteenths). Worth a line
in the README's craft notes: check the timer's factors before choosing a
tempo, or the song cannot be re-timed later.

### Promoting an "alternate" is not a copy — clunky, LOW

The alternates rendered last pass carried an "ALTERNATE" header, the old
ticks and vibrato settings counted in those ticks. Promotion meant
re-deriving the four files from the originals with the same edits plus the
re-timing, re-measuring levels (they moved by up to 0.2 dB with the tick),
and re-rendering — the owner has heard the alternates, not exactly these.
Rendering alternates from the files that would ship, with a header that can
be dropped, would have made the promotion a rename.

### What was easy — easy

The project file, the samples and the generator did not change at all this
pass: four MML files, the export and the README. Thirteen untouched review
renders were byte-identical again, and the fifth audio test (which song is
in audio memory on each circuit, compared against the export) passed with
four of the six race songs replaced.
