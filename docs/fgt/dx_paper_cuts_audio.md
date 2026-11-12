# DX paper cuts — SUPERFORGE GT audio sprint (composer / sound designer)

Friction met while building `assets/fgt_audio/`. Tags follow the house
rubric: clunky / easy / surprise, and HIGH / MEDIUM / LOW cost.

## The driver cannot replace one sound effect with another — surprise, HIGH

The brief (and the art bible) describe the engine note as a ladder of
sound effects that "the game re-queues continuously and replaces whenever the
rev step changes". The driver has no such operation. Reading
`audio-driver/src/audio-driver.asm` (`cmd__play_sound_effect`) at the pin:

- a new effect restarts a playing one **only when it has the same id** (and
  that id is one-channel + interruptible);
- otherwise it takes the free channel (the second one first), and if both are
  busy the victim is chosen by the *playing* effects' flags and remaining
  ticks — never by which effect is being requested;
- every start sends a key-off first, so even a same-id restart is a 7 ms
  fall to about 20 % and a restart of the sample from its first sample.

So "engine step 6 replaces engine step 5 on its channel" cannot be expressed,
and a re-queued drone is granular by construction. The whole sound-effect
design (short grains on a fixed cadence, surface loops in the low-priority
class, events interruptible) follows from those rules; it took reading the
SPC700 source and a measurement harness to get there. Worth a paragraph in
any future audio brief: **ask for a cadence and a grain, not for a
replace-in-place drone.**

## No way to hear or measure a TAD project in this tree — clunky, MEDIUM

`tad-compiler` writes `.spc` files for songs only, there is no SPC player in
the repository, and the ROM harness needs a ROM that does not exist yet. The
sound effects in particular cannot be rendered with game-like queueing by any
shipped tool. I wrote `tools/fgt/audio_render/` (a 300-line Rust program on
TAD's own `tad-emu` crate) plus `tools/fgt/audio_review.py` and
`audio_review_sfx.py`. About an hour, repaid many times. They are review
tools only; the build never needs them.

## `set_music_channels_mask` straight after `load_song` is silently undone — surprise, MEDIUM

In `tad-emu`, writing the channel mask before the driver has finished
initialising is overwritten by the init. The first version of the review tool
therefore reported eight identical "solo" channels, after a five-minute
render. The mask has to go in as the `SET_MUSIC_CHANNELS` IO command, the way
a game sends it.

## A long FFT of a re-queued effect measures the queue rate, not the pitch — surprise, MEDIUM

The first ladder check picked the strongest spectral line near the intended
firing rate and "found" errors of up to 73 cents, with neighbouring steps
landing on the same frequency. The effect restarts its sample every 99.8 ms,
so a long transform only has lines at multiples of 10 Hz. The check now takes
the period from the autocorrelation inside 70 ms windows. The harness was
wrong, not the ladder — and it would have been just as wrong had it said
"0 cents".

## The worktree guard refuses ordinary compound shell commands — clunky, MEDIUM

"Too complex to verify that it stays inside the worktree" fires on a heredoc
feeding Python, on `cd <scratch> && cargo build`, on a `git clone` whose
target is not a literal path, and on a line that mixes `sed` with a Python
heredoc. Each refusal costs a retry and the fix is always the same: write the
script with the file tool and run one plain command. A dozen retries over the
sprint.

## MML: `[!name]3` does not parse — easy, LOW

An alphanumeric subroutine id swallows the `]`. It needs a space:
`[!name ]3`. The syntax document says a space follows an alphanumeric id; the
compiler's message (`cannot find subroutine: !dk]3`) is what makes it click.

## The export is larger than one ROM bank — expected, LOW (integration)

`tad_audio_data.bin` is over 32 KiB, so the generated `.asm` emits a second
segment, `AUDIO_DATA1`, and link-asserts that it sits in the bank
immediately after `AUDIO_DATA0`. `engine/features/tad_rom/feature.toml`
predicted this (its 32,768 B claim pinned to window 1 has to become two
adjacent windows). Numbers are in `assets/fgt_audio/README.md`.

## The driver boots in mono — surprise, LOW (integration)

`tad-audio.s` defaults to `TadAudioMode::MONO`, in which every pan command in
the MML is ignored. The songs are balanced for both (the review tool renders
mono as well), but the stereo placement only exists if the game selects
`STEREO`.

## Two rules about synthesised samples — documentation gap, LOW

The older checkout carries a "no synthetic samples" rule for its own audio
work; this brief and `assets/audio/README.md` require the opposite (everything
synthesised, nothing sampled). This tree does not carry the older rule, so I
followed the brief. Flagged so the owner can confirm which one governs GT.

## Tool servers were down — clunky, LOW

The project's own tool server and the fetch server both failed to connect in
this session, so the ROM audio-record path was unavailable. Not needed in the
end, because the emulator crate covered it.
