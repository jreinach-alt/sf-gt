# Changelog

Each release has its ROMs attached on the
[releases page](https://github.com/jreinach-alt/sf-gt/releases). Dates are
when that build was made.

## v0.15.0 (2026-12-25)

- **Two builds from now on.** The standard build is the game as before, for
  any SNES. The new enhanced build is the same game with an intro film, for
  cartridges and emulators with MSU-1.
- **The intro film** (enhanced build): the SuperForge emblem becomes the wheel
  of a car, a 40-second race follows with its own soundtrack, and the last
  shot opens up into the title screen as the title song starts. START, A or B
  skips it. The earliest SNES consoles (CPU version 1) get the standard intro
  instead, because the film's data transfers could freeze them.
- Softer music in the garage and on the results screen, and four softer
  victory tunes. The notes are the same; the lead instruments are rounder and
  quieter.
- The EVENTS page no longer shows a best finishing place from a circuit that
  0.14 replaced.
- `tools/setup.sh` now installs numpy, which the build needs. On a new machine
  `make forge_gt` failed without it.

**Saves.** Careers from 0.14 carry over to both builds. A save file must have
the same name as its ROM: to use yours with the enhanced build, copy
`forge_gt.srm` to `forge_gt_msu1.srm`.

## v0.14.0 (2026-12-22)

- Five new circuits replace the second visits to five of the old ones, each
  with its own song:
  - RUNWAY 27, an airport course with cones you can knock over
  - ICE MIRROR, a frozen lake with very little grip
  - MAPLE KNOT, a twisting autumn road
  - GREYWALL DAM, a road over open water that you can fall into
  - SEVEN ARCHES, cobbled streets through an old town
- GRAND CIRCUIT's second visit is still the circuit run backwards.
- A new song for NEON HARBOR. The old one stays in the MUSIC TEST.
- The title screen now goes through an evening in step with its song: the
  sun sets, stars come out, the moon rises, and dawn comes round to sunset
  again, while a high-speed train passes behind the car.
- You can hear rival cars as they come near and go by.
- The track and sky now meet in haze instead of a hard band.
- After the flag, your car follows the road instead of drifting into walls.
  Rivals pushed into walls or water recover.
- B on the first menu asks whether you want to go back to the title.

**Saves from 0.13.** Your whole career carries over: money, cars, parts and
events. Rename the save file to match the new ROM, or the game starts empty.
Records and best laps start fresh on the five new circuits and are kept on
the others. The EVENTS page still shows your best finishing place from the
old circuit for those five events. Keep a copy of your save if you may go
back to 0.13: it resets some records when it loads a newer save.

## v0.13.0 (2026-12-07)

- Three new race songs, each with its own win and lose sting: a J-pop song
  for SAKURA RING, 1960s-style guitar pop for PINE RIDGE, and dark
  synth-pop for NEON HARBOR.
- A new title song.
- Smoother music between screens: the music now fades out over about
  three-quarters of a second before the screen fades, and a LOADING card
  with the intro's purple lines covers the wait while new instruments load.
  START on the title plays its sound first, then the music fades.
- Course records are now kept for every difficulty level, from NORMAL to
  MAX 9X. The preset records are set just under the leading rival's real
  lap time at that level, so beating a rival no longer sets a record by
  accident. Records you set in earlier versions carry over wherever they
  beat the new preset for their level.
- A MUSIC TEST in the debug menu plays every song and sting.

## v0.12.0 (2026-12-03)

- Every song now plays on a new set of instruments, synthesised for the
  game, and the six race songs were re-arranged around them, each with its
  own win and lose sting.
- The screen stays dark for a moment longer when the menus change music, so
  menu sounds play straight away.
- RESTART RACE brings the race music back the way it did before.

## v0.11.1 (2026-11-28)

- Rivals no longer get stuck queueing behind a car that has stopped on the
  track; they find a way round.
- Cheaper decision-making for the rivals, so busy moments in a race leave
  more of each frame to spare.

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
- Each revisit keeps its own course record and personal best. Existing
  careers carry over.
- The SPARRA RS driver has his arms and steering wheel back.

## v0.9.0 (2026-11-23)

- The cartridge grows to 6 MB to make room for what comes next.
- Rubber-banding: a rival far ahead of you eases off, so one mistake no
  longer costs the whole race. It is milder on HARD and off on MAX.
- New careers use MPH on NTSC consoles and KM/H on PAL. The SPARRA RS
  driver sits on the left in MPH and on the right in KM/H (for now without
  his arms).
- The title car's bonnet reads cleanly on a TV.
- Rivals steer round your car if you stop or crawl on the track.

## v0.8.0 (2026-11-21)

- The ending: win the Grand Final and you get a title card, your car on a
  podium under fireworks, and a credits roll. The career is marked CHAMPION.
- The MAX difficulty ladder, MAX to MAX 9X. Each level opens by winning the
  Grand Final on the one below and makes cars dearer, prizes smaller and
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
- A rival held up behind a slower one now asks to be let by.
- NEON HARBOR's rivals go all out, and its Dog-Leg is longer.
- Weights in pounds when the speed is in MPH.
- A debug code on the title screen opens a test session with every event
  unlocked. It never saves.

## v0.3.0 (2026-11-13)

- The first public build: six circuits, eight cars, twelve events, twenty
  parts, eleven songs and three careers on battery RAM.
