# Changelog

Download any version from the
[releases page](https://github.com/jreinach-alt/sf-gt/releases).

## v0.15.0 (2026-12-25)

- **An intro film.** The new enhanced version opens with a 40-second film that
  runs straight into the title screen. It needs a flashcart or emulator with
  MSU-1. The game itself is the same in both versions.
- Softer music in the garage, on the results screen and when you win.
- The EVENTS page no longer shows old results for circuits that 0.14 replaced.
- Building from source works on a fresh machine again.

**Saves** from 0.14 carry over. For the enhanced version, copy `forge_gt.srm` and
name the copy `forge_gt_msu1.srm`.

## v0.14.0 (2026-12-22)

- Five new circuits, each with its own song:
  - RUNWAY 27, an airport course with cones to knock over
  - ICE MIRROR, a frozen lake with very little grip
  - MAPLE KNOT, a twisting autumn road
  - GREYWALL DAM, a road over open water that you can fall into
  - SEVEN ARCHES, cobbled streets through an old town
- A new song for NEON HARBOR. The old one is still in the MUSIC TEST.
- A livelier title screen. Leave it running for a while.
- You can hear rivals as they go by.
- Haze where the track meets the sky, instead of a hard line.
- Your car follows the road after the flag instead of drifting into walls.
- Rivals pushed into walls or water now recover.
- B on the first menu takes you back to the title.

**Saves** from 0.13 carry over. Rename the save file to match the new ROM. The
five new circuits start with fresh records. Going back to 0.13 resets some
records, so keep a copy.

## v0.13.0 (2026-12-07)

- New race songs for SAKURA RING (J-pop), PINE RIDGE (1960s guitar pop) and NEON
  HARBOR (dark synth-pop), and a new title song.
- Music fades out between screens, with a LOADING card while the next song loads.
- Course records for every difficulty level. The records to beat are tougher, and
  yours carry over if they're faster.
- A MUSIC TEST in the debug menu plays every song.

## v0.12.0 (2026-12-03)

- New instruments for every song, and new arrangements of the six race songs.
- Menu sounds no longer lag when the music changes.
- RESTART RACE brings the race music back properly.

## v0.11.1 (2026-11-28)

- Rivals find a way round a stopped car instead of queueing behind it.
- Smoother racing in busy moments.

## v0.11.0 (2026-11-27)

- A new race camera: higher, with a wider view and the horizon farther
  away, so you see corners sooner.
- Distance fog: the far road fades into the sky instead of ending in a hard
  edge.
- When you cross the line, the camera swings once around your car before the
  results.
- A balance pass over the later events.

## v0.10.0 (2026-11-23)

- Every circuit now comes back later in the career as a harder layout:
  narrower straights at SUNSET BAY, a dirt logging road at PINE RIDGE, a
  walled chicane on NEON HARBOR's waterfront, a second dirt run at RED MESA,
  a second bus-stop at SAKURA RING, and GRAND CIRCUIT run in reverse for the
  Grand Final.
- Each revisit keeps its own records. Existing careers carry over.
- The SPARRA RS driver has arms and a steering wheel again.

## v0.9.0 (2026-11-23)

- The cartridge grows to 6 MB to make room for what comes next.
- Rubber-banding: a rival far ahead of you eases off, so one mistake no
  longer costs the whole race. It is milder on HARD and off on MAX.
- New careers use MPH on NTSC consoles and KM/H on PAL. The SPARRA RS
  driver sits on the left in MPH and on the right in KM/H.
- The title car's hood reads cleanly on a TV.
- Rivals steer round your car if you stop or crawl on the track.

## v0.8.0 (2026-11-21)

- The ending: win the Grand Final and you get a title card, your car on a
  podium under fireworks, and a credits roll. The career is marked CHAMPION.
- The MAX difficulty ladder, MAX to MAX 9X. Each level opens by winning the
  Grand Final on the one below and makes cars cost more, prizes smaller and
  rivals faster.
- The SPARRA RS, the one open-cockpit car, now has a driver in it.
- The pause menu sits in the same glass panel as the other menus.
- The tune shop's before-and-after numbers no longer run into each other.

## v0.7.0 (2026-11-20)

- Corners where cutting across the grass was faster than the road are now
  walled, especially around GRAND CIRCUIT.
- Rival fields re-balanced on NORMAL and HARD, including the Grand Final.

## v0.6.0 (2026-11-19)

- A pause menu: RESUME, RESTART RACE or EXIT TO MENU.
- Real gearing: each car has its own gear ratios, gearbox parts change them,
  and the tune shop sets the final drive (SHORT, STANDARD or LONG) for free.
- SAKURA RING gets a second chicane, and NEON HARBOR a split in the road
  through the warehouses.
- Wider straights at SUNSET BAY, and dirt sections at RED MESA.
- Rival fields are more varied: different cars and tunes, not just
  different drivers.

## v0.5.0 (2026-11-16)

- Lap times: the results show every lap, your personal best on the circuit
  and the course record, with banners when you beat them.
- SAKURA RING's bus-stop chicane is longer and tighter, and RED MESA's
  Narrows can no longer be cut.
- Rivals follow racing lines planned for every circuit, the quicker cars
  inside and the slower ones wide, and every event's field was re-designed
  around them.
- Each car has its own engine sound, rivals included.
- New tuning: cars sit in classes, each class has its own parts list, and
  every part pushes a stat up to the car's limit.

## v0.4.0 (2026-11-15)

- A power-on intro: the SuperForge emblem rolls in and becomes the front
  wheel of the car on the title screen.
- Rocket start: press the throttle between the last start beep and the green
  light for a boost.
- NORMAL and HARD difficulty.
- The grid order follows your last finish.
- Rivals stuck behind a slower one now ask to be let by.
- NEON HARBOR's rivals go all out, and its Dog-Leg is longer.
- Weights in pounds when the speed is in MPH.
- A debug code on the title screen opens a test session with every event
  unlocked. It never saves.

## v0.3.0 (2026-11-13)

- The first public build: six circuits, eight cars, twelve events, twenty
  parts, eleven songs and three careers on battery RAM.
