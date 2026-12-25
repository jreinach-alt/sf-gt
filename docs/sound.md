# How the sound was made

The SNES has its own sound computer with eight voices and 64 KB of memory. Everything
you hear in a race has to fit in there at once: the song, its instruments, the
engines, the tires and the crashes.

## The instruments

There are no recordings in the game. Every guitar, sax, drum and engine is calculated
by a script, then packed into the SNES's own sample format. The melodies are all
original.

## The songs

Every circuit has its own song, with its own victory and defeat tunes to match.

| Circuit | Style |
|---|---|
| SUNSET BAY | Bright, slap-bass driving music |
| PINE RIDGE | 1960s guitar pop |
| NEON HARBOR | Early-90s acid techno |
| SAKURA RING | J-pop |
| RUNWAY 27 | Guitar rock over a funk beat |
| ICE MIRROR | Atmospheric dance-pop |
| MAPLE KNOT | Hard rock |
| GREYWALL DAM | Mechanical electro-pop |
| SEVEN ARCHES | Cinematic jazz-funk |

RED MESA and GRAND CIRCUIT have theirs too.

Songs are written for six voices. The last two only add extra touches, because in a race
they get borrowed for your engine and everything else that makes a noise.

## The engines

An engine is one long note that never stops. As the revs climb, the game bends its
pitch. There are five engine types: a buzzy four-cylinder, a burbling V8, a flat
engine, a smooth six and a race engine. Exhaust and turbo parts change the sound.

Rivals have engines too. When one gets close you'll hear its own engine. When two or more
are close, you'll hear a pack.

## Look around

- [`assets/fgt_audio/songs`](../assets/fgt_audio/songs): the songs, as text files
- [`assets/fgt_audio/sound-effects.txt`](../assets/fgt_audio/sound-effects.txt): the
  sound effects
- [`tools/fgt/engine_voices.py`](../tools/fgt/engine_voices.py): the engines

The game uses a modified copy of the excellent
[Terrific Audio Driver](https://github.com/undisbeliever/terrific-audio-driver) by
Marcus Rowe (undisbeliever). [Our changes are listed here](../vendor/tad/README.md).
