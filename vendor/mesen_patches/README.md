# Emulator patches for testing

Our tests play the game in [Mesen2](https://github.com/SourMesen/Mesen2), an SNES emulator by
SourMesen and contributors. These patches add what an automated test needs. You don't need
them to play the game or to build it.

- **Run an exact number of frames.** A test can say "run 60 frames, then stop" and land on
  the same spot every time.
- **Repeatable power-on memory.** A real SNES starts with random memory. The patch keeps it
  random but lets a test pick the seed, so a failure can be replayed.
- **Screenshots of the right frame**, even when the computer is busy.

`tools/setup.sh` applies them for you. To do it by hand:

```bash
bash vendor/mesen_patches/apply.sh
```

It works on its own copy, so your normal Mesen2 isn't touched. The patched emulator falls
under Mesen2's GPLv3 license.

Our own detailed notes are in [NOTES.md](NOTES.md).
