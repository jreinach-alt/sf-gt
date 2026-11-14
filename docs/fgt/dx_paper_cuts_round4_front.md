# DX paper cuts — round 4, front end (units, title effects, the code)

Rubric: clunky / easy / surprise; HIGH (≥ 1 h or misled), MEDIUM (15–60
min), LOW (< 15 min). Sprint record: `docs/audit/forge_gt-round4-front-impl.md`.

- **surprise / MEDIUM — importing numpy before MesenCore segfaults.** A
  scratch script that imported `numpy` (via a tools module) before
  `tests/fgt_drive.py` died with SIGSEGV inside `vendor/mesen_runner.py`'s
  eager `ctypes` load of `MesenCore.so`, and because MesenCore swallows
  stdout the script printed nothing at all — it looked like a silent hang
  / empty result. `python -X faulthandler` showed it. Import `fgt_drive`
  (or `machine`) first; test modules already do. Worth a guard in
  `mesen_runner.py` that says so instead of crashing.
- **surprise / LOW — a sprite's OAM y is its picture row.** The first build
  put the sweep's sprites at `y - 1` ("OAM y is the line above"), and every
  lit pixel landed one row high; measured against the converted picture,
  OAM y = the picture row the sprite's first line is drawn on (the
  screenshot's picture starts at FG.PICTURE_TOP). Likewise an HDMA table's
  first entry count N starts the next entry on picture row N. Neither fact
  is written down where a front-end author would look (`docs/fgt/design.md`
  §3 now says the HDMA one).
- **clunky / MEDIUM — the title's screen/blend vocabulary is blocked by a raw
  TM claim.** An additive glint or headlight beam wants `[[claims.blend]]`
  (add OBJ to the sub screen) and a sub-screen designation; but
  `fgt_screen` writes TM through a raw `[[claims.reg]]`, and the allocator
  refuses a screen claim beside a raw TM claim in one scene. Every effect
  was therefore made opaque. Moving `fgt_screen` (title and menu) to
  `[[claims.screen]]` would open colour math to both scenes.
- **clunky / LOW — `.local` labels inside a ca65 macro end the caller's
  cheap-local scope.** A clamp macro with `.local empty, done` broke the
  `@pair` loop it was expanded in (`@pair` undefined). Made it a subroutine.
- **clunky / LOW — width_lint conflated two routines' `@out`.** It reported
  a `.a16` label as reached in A8 from another routine's `@out` in the same
  file; renaming one label cleared it. Cheap-local scoping in the linter
  seems to be per file, not per non-cheap label.
- **clunky / LOW — CLAUDE.md rule 6 points at `/tmp/Mesen2/Core/SNES/...`,
  which is not on this machine**, and `find /` for it ran past two minutes.
  The core here is the cached `MesenCore.so`; the source path should say
  where it actually is, or that it may be absent.
- **clunky / LOW — the shell guard refused a heredoc that appended Python
  test code** ("too complex to verify that it stays inside the worktree"),
  apparently on its content. Writing the block with the Write tool and
  `cat >>` worked.
- **easy — `tools/fgt/blob_order.py --write` + the FGT_BLOB asserts** made
  adding three ROM blobs a two-command job, and the allocator's
  `ES_H_*_DMAP` naming the mode and indirection settled the HDMA encoding
  without a lookup.

## Debug mode (the code's change, after audit-1)

- **clunky / LOW — width_lint conflated two routines' `@no` again** (the
  second time this round: a new `@no` in `file_erase` was reported as reached
  in A8 from `mn_open`'s `@no` 2,100 lines earlier). Renamed it `@refuse`.
  Cheap-local scope in the linter is per file, not per non-cheap label; it
  will keep biting `menu.asm`, which reuses `@no` / `@out` / `@save`.
- **surprise / LOW — a "falls into" comment is not checked by anything.**
  `home_page` was written to fall into `home_detail`, but inserted above
  `home_item`, so it fell into the wrong routine: the HOME list printed SAVE
  over the new row and the detail strip vanished. The build, width-check and
  the probe's text dump were the only signals; the dump caught it at once.
  Placing a fall-through routine directly above its target, with the target
  label on the next line, is the safe habit.
- **clunky / LOW — `play.Career.buy_car` does not say when the dealer refused.**
  A test that bought a car the career could not afford ran on and failed four
  steps later on a garage it never had (one 4-minute rerun). `buy_car` could
  assert the garage changed (or return whether it did).
- **easy — the owner's redirect replaced a design choice cleanly.** A mid-sprint
  message settled the on-screen notice ("gray out the save option and have it
  say debug mode"); the existing dim text set and the list's own count made it
  a few lines, with no new UI element.

## The power-on intro (round 4, second request)

- **surprise / MEDIUM — "ROM space is ample" was not what the allocator
  report said.** The brief put free ROM at ~70 KB; `allocation_report.txt`
  says `ROM ... 7588 free`. Both are true: the allocator only counts the
  windows it has opened (to 122), and windows 123..125 are linkable but
  unopened (~96 KB). Twenty minutes went into designing around 7.5 KB before
  reading `place_rom`. The report could print the unopened windows' bytes
  beside the opened windows' free bytes.
- **surprise / LOW — the brief's own trap bit the capture script.**
  `Machine.screenshot` advances a frame, so a "screenshot every frame" loop
  captured every second frame; the first contact sheet seemed to run the
  intro at double speed. The tests read state per frame and take
  screenshots only at chosen frames for that reason.
- **clunky / LOW — no rasteriser in the environment.** No cairosvg,
  rsvg-convert or inkscape; cairosvg 2.7.1 was pip-installed into a scratch
  directory (libcairo was present). The rasterised card is committed as the
  source; the build never rasterises.
- **clunky / LOW — `no_literals` reads a colour mask as an address.**
  `and #$7C00` (BGR555 blue) was refused as the text map's VRAM base in another
  scene; written `#(31 << 10)`.
- **easy — the allocator absorbed the layout change.** Growing the title's
  OBJ claim to two name tables, adding a BG2 map, a palette buffer and two
  VBlank channels moved every title VRAM base; nothing hand-written changed,
  and `tools/fgt/blob_order.py --write` re-sorted the claim sites.
- **easy — the owner's redirect arrived before any code was written**, so the
  first plan (PRESENTS card, logo fly-in) cost only reading time.
- **surprise / LOW — I ran the `pkill -f` the handoff warns about.** Stopping
  a stale test run with `pkill -f "pytest tests/..."` killed the command's own
  shell (exit 144) — the pattern was in its own command line, as HANDOFF §5
  says. Only the intended run died. Stop a background run by its task id,
  or by a pid read in one command and killed in the next.
- **clunky / LOW — `play.Career.pass_intro` had to learn when the title is
  listening.** A START two frames after power-on is before the title's enter
  (work RAM is noise; no tick reads the pad): five frontend tests failed on
  their first run. It now waits until the intro's own frame counter is
  running (8..288) before pressing.

## Debug-mode audit follow-ups (A-1, A-2, A-3)

- **surprise / MEDIUM — a `u8` read in A16 is invisible to every lint.**
  `state.toml` declares `code = "u8"`, and the generated
  `engine_state_globals.inc` carries the size, but nothing compares it with
  the width at the load: five `lda f:US_CODE_LONG` / `and #255` sites read
  US_EVENT, the next byte, before anything wrote it (audit A-1). The mask made
  it harmless and `width-check` cannot see it (it tracks the CPU's width, not
  the operand's size). A check "16-bit load or store of a symbol declared u8"
  over the state map's sizes would catch the whole class; until then the
  uninitialised-read detector catches it only when asked before the
  neighbour is first written — the frontend suite now asks at HOME, with and
  without the code.
- **easy — red-on-old in a `git archive` export with the new test file
  copied in.** Running the new tests against HEAD's assembly (and the A-2
  plant against the fixed one) in scratch exports kept the worktree free for
  the full suites in parallel; nothing to restore.

## The power-on intro, round 2 (scrolling lines, the re-timed move; audit A-1..A-5)

- **surprise / MEDIUM — "scroll at the same angle as the lines" is invisible
  as stated.** The card's lines run bottom-left to top-right, so "down and to
  the left, at the same angle" is motion ALONG the lines; an unbroken line
  moved along itself does not change a pixel (the aperture problem). The
  brief's "equal X and Y steps, down-left" would have passed a scroll-register
  test while the owner saw nothing move. The lines became long dashes so the
  motion shows; the test reads the screenshot, not the registers, and also
  requires consecutive frames' line pixels to differ. Worth a line in any
  brief that turns an owner's motion request into register steps: check the
  motion is visible in the art it moves.
- **surprise / LOW — a 24-px diagonal pattern does not tile a 256-px map.**
  A free-running scroll of the round-1 lines would show a seam (256 mod 24 =
  16). Kept the 24 px the owner liked: the step wraps at 24 along the
  diagonal (the same picture) and the layer is a 64x32 map, so the window
  never reaches the map's edge. The seam check is against the ideal pattern,
  not the map in VRAM (a seam baked into the map would match its own VRAM).
- **surprise / LOW — a smoothstep "arrives" before it ends.** The move's last
  frames are sub-pixel, so the emblem was drawn on the wheel two frames
  before u = 1 and the title (keyed to u = 1) would have waited on an emblem
  that had visibly arrived. The arrival is now the first frame drawn on the
  wheel (the rest of the move snaps), and the test finds it from OAM and
  VRAM, not from the timeline.
- **clunky / LOW — growing the intro's ROM claims re-packs bank 123 and the
  title's VRAM.** `tools/fgt/blob_order.py --write` rewrote main.asm's
  BLOBS block and the allocator moved five title VRAM bases (all through
  symbols, nothing hand-edited, the settled title still pixel-equal) — but
  the BLOBS block is a merge hazard for any parallel branch that adds or
  grows a blob: re-run the tool after merging rather than resolving it by
  hand.
- **clunky / LOW — the isolation guard refuses `rsync --exclude=.git` and
  long inline python.** Any command naming `.git` (even as an rsync exclude)
  or a heredoc it cannot parse is refused; scripts in the scratch directory
  run plainly. (Sibling of the audit's `git archive | tar` entry.)
- **surprise / LOW — a background plant lane without cc65 on PATH.** The
  first plant runs inherited a shell with no `ca65`, so their ROMs could not
  rebuild; caught before reading any result (each plant records its copy's
  ROM md5, and they were all the unplanted ROM's), stopped and re-run from a
  script that sets PATH. The md5 line is what made this visible — keep it.
- **easy — `Machine.writes` on US_LOAD_V, as the audit suggested**, made the
  skip-frame probe ten lines; it now runs in the committed frame-cost test.
