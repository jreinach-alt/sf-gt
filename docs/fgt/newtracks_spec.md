# SUPERFORGE GT — five new circuits (sprint spec)

Branch `claude/fgt-newtracks`, from int29 (`2b5b650f`, v0.13.0). This file is
the source of record for the sprint: what ships, the decisions already made,
the interfaces between lanes, the budgets, and the acceptance criteria the
audits check. Recon fact sheets (file:line evidence) are outside the repo at
`~/gt_resume/newtracks/recon_kernel.md`,
`recon_pipeline.md` and `research_web.md` — read them before touching code.

## 1. The owner's request (the bar)

Replace the five revisit layouts with five brand-new circuits; keep the
reversed GRAND CIRCUIT as the GRAND FINAL. The career must feel like eleven
places to race plus one reverse. Each new circuit gets its own tile set, sky,
surface table, racing line, minimap, rival lines and career event; records and
balance are rebuilt. **The ROM stays 6,291,456 B.** Hand-authored feel: every
corner on purpose, one signature moment per track, each track a different
skill, nothing a reskin. Challenge from layout and surface, not rubber-banding.
60 fps (50 on PAL) on every track; rivals competent; parts matter on each
surface, tyres visibly so on cobble and ice. Original layouts and names only.

## 2. The five circuits and their slots

Layout id = circuit id for 0..10; layout 11 is circuit 5 driven in reverse.
The event table's track bytes do not change.

| layout | name | event (laps: tune in balance) | skill | physics | hook |
|---|---|---|---|---|---|
| 6 | RUNWAY 27 | PRO TROPHY 1 | open-field line choice | tarmac | cone-marked course on open concrete; cones knock down; strict gates |
| 10 | SEVEN ARCHES | PRO TROPHY 2 | braking discipline | cobble | low grip on the whole lap; walls close |
| 8 | MAPLE KNOT | PRO TROPHY 3 | rhythm | tarmac | dense ribbon of hairpins and esses under a viaduct's shadow |
| 9 | GREYWALL DAM | WORLD GP 1 | precision | tarmac | no run-off: water (a timed fish-out) or parapet wall |
| 7 | ICE MIRROR | WORLD GP 2 | momentum | ice | extreme low friction, long slides, snow shoulders |

Why this order: the airport is the most forgiving (no walls, wide corridor)
and opens the second half; cobble then asks for braking; the knot for rhythm
with faster cars; the dam for precision in class-A cars where a mistake costs
seconds; ice last because it is the hardest to master and makes tyres the
last purchase decision before the final. Songs: each new circuit plays the
race song of the layout slot it replaces unless the mood is clearly wrong;
proposed `fgt_track_song` rows 6..10 = NEON HARBOR's, SAKURA RING's,
PINE RIDGE's, RED MESA's, SUNSET BAY's (airport, ice, autumn, dam, old town).
No new songs. **Superseded by the music fold (`claude/fgt-nt-music`,
2026-12-08):** every new circuit plays the song written for it (RUNWAY 27
`race_g`, ICE MIRROR `race_j`, MAPLE KNOT `race_h`, GREYWALL DAM `race_i`,
SEVEN ARCHES `race_k`) and NEON HARBOR its acid song `race_m`; `race_b`
stays in the ROM, played by no circuit (`assets/fgt_audio/README.md` "One
song per circuit", `tools/fgt/gen_game_data.py` `RACE_SONGS`).

### Draft centre lines (v1, all pass `trackgeom` except where noted)

Control points `(x, y, fillet radius)` in driving order; total lap length of
the five must stay ≤ 50,000 texels (the rival-line cell blob: §6).

```
RUNWAY 27 (cw, L 11,280, start (0, 500), corridor half-width 64)
 (3400,3300,240) (700,3300,200) (700,2900,200)                 # runway -> the Turnpad (180, R200)
 (1250,2900,130) (1550,2700,130) (1850,2900,130) (2150,2700,130)  # the Slalom on taxiway Alpha
 (2500,2700,160) (2500,2100,120) (1500,2100,200)               # Bravo, the cargo apron
 (1500,1200,280) (1900,800,280) (3000,800,170)                 # the Apron Sweep, Tower Corner
 (3000,1500,110) (3400,1900,110)                               # Hangar Row jog
SEVEN ARCHES (ccw, L 10,412, start (0, 600))
 (800,3200,150) (3000,3200,90)                                 # colonnade straight -> the Arch Gate
 (3000,2700,160) (2820,2160,160)                               # Via Sacra kink
 (2820,800,340) (2140,800,340)                                 # the Circus sweep (180, R340)
 (2140,1700,100) (2225,1785,148) (2225,1909,148) (2137,1997,148) (2013,1997,148) (1925,1909,148)  # the Fountain: flick left, 225 right round it
 (1925,1400,80) (1600,1400,80) (1350,1150,80) (1100,1400,80) (850,1150,80)   # the Scalinata sawtooth
 (640,1150,120) (640,1900,300) (800,2380,300)                  # the Aqueduct bend
MAPLE KNOT (cw, L 10,449, start (0, 400))
 (900,900,110) (2500,900,100) (2500,1100,100)                  # hairpin 1
 (2150,1100,120) (1790,1220,120) (1400,1220,90) (1400,1400,90) # kink, hairpin 2
 (1650,1400,110) (1950,1600,110) (2250,1400,110) (2550,1600,110)  # the Orchard esses
 (2750,1600,90) (2750,1790,90)                                 # hairpin 3
 (1250,1790,200) (1250,2075,85)                                # the Sickle (R200 then R85)
 (2500,2075,100) (2500,2275,100) (900,2275,110)                # hairpin 5, the return
 viaduct: a north-south shadow band near x = 1500..1540 crossing the east-west legs square-on
GREYWALL DAM (ccw, L 9,425, start (0, 500); water inside the loop)
 (700,800,200) (700,2900,140)                                  # spillway straight -> west abutment
 (1700,1900,600)                                               # the Arch (the crest, R600, 90 degrees)
 (2700,2900,140) (3400,2900,150)                               # east abutment
 (3400,2200,260) (3220,1660,260) (3220,800,180)                # cove kink, onto the causeway
 (2300,800,70) (2200,900,70)                                   # intake-tower chicane
ICE MIRROR (cw, L 8,225 — needs a per-layout minimum length, start (0, 450), ice half-width 44)
 (900,1000,240) (3000,1000,460)                                # Glacier Bend
 (3000,2900,380) (2240,2900,380)                               # the Carousel (180, R380)
 (2240,2330,260) (2010,2100,260) (2010,1820,260) (1790,1600,260)  # the Slalom
 (1300,1600,180) (1300,2300,180) (900,2300,200)                # the Hook complex
```

These are drafts. A lane may move a point to fit the tile budget, the lattice
or the play test, and records why; the skill, the hook and the signature
moments stay. The orchestrator reviews every changed layout in-game.

## 3. Design decisions (made; do not re-ask)

**D1 Cones (RUNWAY 27).** A cone is one Mode 7 floor tile (8x8 texels) with a
new surface code `SURF_CONE = 9`, placed on plain-slab cells along both edges
of the corridor (dense at corners so no gap passes a car, sparse on straights)
and as slalom/gate markers. Knock test, player only: the world tile under the
car's centre and under two points 5 texels left and right of it. A hit: the
cell goes on a 16-entry low-WRAM list (row, col), its VRAM map cell is
rewritten in VBlank to the layout's plain tile (a per-layout byte from the
converter), speed is scrubbed by 1/16, an effect sprite plays a four-frame
tumbling cone (the fx sheet's unused FLAME frames, redrawn), an existing
sound effect fires. A listed cell reads as road. One list entry a tick is
checked against the stream window and dropped when its cell has left it —
so a cone is back, in the picture and in the surface read together, when its
row or column next streams in ("the marshals reset the course"). No streamer
change. Rivals ignore cones.

**D2 Strict gates (RUNWAY 27).** Open concrete is as fast off the course as
on it, so the lost-line seek (24 waypoints, 96 texels) would make cuts pay.
Per-layout: waypoint reach = corridor half-width + 12 (76 here), and a strict
flag that disables the seek: after 2 s moving without a waypoint the WRONG WAY
banner's slot shows OFF COURSE; at 4 s the car is rescued to its last
waypoint, at rest. Hairpins on a strict layout have R ≥ 160 so the reach box
cannot bridge them. A cone line is the visible edge of the box; a cut through
it never counts.

**D3 Flat ribbon, no crossing (MAPLE KNOT).** The overpass is a viaduct that
is not part of the circuit; only its shadow (and its piers, as wall objects
beside the road) is painted, a tile-aligned band the ribbon passes under
square-on several times a lap. Shadowed variants of road, edge and grass
tiles; no collision, line or checkpoint special case. A true crossing was
rejected: rivals follow baked lines and cannot yield, so a flat crossing
makes random T-bones, and a layered one needs sprite occlusion and collision
layers the engine does not have.

**D4 Water (GREYWALL DAM).** New surface code `SURF_WATER = 8`. The player's
centre on water: throttle and steering are taken away, a splash plays, the
screen fades out over 8 frames, the car is put on the centre line at its last
waypoint not ahead of it (the rescue's rule), the floor window is reseeded
under forced blank (which also avoids the known stale-far-tiles defect), the
screen fades in over 8 frames and the car is held for the rest of a 60-tick
recovery, then released at rest. Cost: about one second plus the launch — a
measured 3.0–4.0 s against a clean pass (acceptance: §7). A rival on water is
reseated on its own line by the same clock. Water shimmer (two floor colours
cycling) is wanted if it costs no ROM0; otherwise still water.

**D5 Surface profiles (SEVEN ARCHES, ICE MIRROR).** A layout has a road
physics profile, applied at the race's arm in far code (`fgtr_stats`), not by
a surface code: the grip table base, the pull scale built into the car's
acceleration row, the brake scale, the rivals' pace table and `US_LNDEC`, and
three RAM words that replace the ROM0 immediates for slip hold, slip free and
slip return. Profiles:

| | lateral grip a_lat(g) | pull | brakes | slip hold / free | slip return |
|---|---|---|---|---|---|
| tarmac | 0.030 + 0.0022 g | 1 | 1 | 4° / 4° | 1.5°/tick |
| cobble | 0.019 + 0.0026 g | 7/8 | 3/4 | 7° / 7° | 1.5°/tick |
| ice | 0.008 + 0.0012 g | 1/2 | 3/8 | 45° / 45° | 0.5°/tick |

Starting values; the play pass tunes them. Intent: on cobble a stock car
keeps ~63 % of its tarmac grip and a fully tyred one ~85 %; on ice a stock car
keeps ~27 % and each GRIP level is worth ~15 % of the base, so tyres are the
upgrade a tuner feels. On ice the nose swings far ahead of the direction of
travel, costs no speed, and comes back slowly: steering input is banked and
paid out late — turn in early, hold a long slide. The car never spins. Snow
shoulders are the existing SAND physics (white paint); snowbanks and pines are
WALL. Cobble rumbles (existing rumble effect, softer cadence if cheap); ice
does not squeal and its "smoke" is a white spray (palette only). The Python
mirrors (`tests/fgt_model.py`, `tools/fgt/lines_model.py`, `lines_bake.py`,
`gearing.py`, `field_design.py`) carry the same profiles; rivals' lines are
baked with the layout's profile for the whole lap.

**D6 Battery.** Careers are untouched. Course records for layouts 6..10 on an
existing battery are reseeded (a per-level record block migration that skips
6..10), and the revisit personal bests for 6..10 are cleared once (word 5,
layout 11, kept).

**D7 ROM.** Worlds, tiles, palettes, surfaces, paths and minimaps are
replaced in place (byte-neutral). Skies: one of the claimed-but-empty audio
windows becomes a third sky CHR window (slots 8..11); the small sky claims
grow into window 120's tail. `fgt_stats` grows by the two grip tables and
pace rows. Nothing else may claim a window.

## 4. Interfaces (the contract between lanes)

- **Surface codes**: `SURF_WATER = 8`, `SURF_CONE = 9` — `scene_core.py`
  `SURFACES`, `tracks_convert.py` (`SURFACES`, `ROADLIKE` gains cone,
  neither is `TRACK_SURF`), `forge_gt.inc`, the art bible. Converter: water
  and cone tiles never merge with other surfaces; a cone tile is the cone on
  the plain-slab texture and nothing else.
- **Track definition keys** (`track_defs.py`), all optional: `half` (constant
  corridor half-width, texels; waypoint reach derives from it), `strict`
  (bool), `physics` (`"tarmac" | "cobble" | "ice"`), `min_len` (overrides
  `LEN_MIN`), `cones` (theme places them; converter emits the plain tile id
  and a cone count), `circuit`.
- **Per-layout parameter block** emitted by the tools into far data, read at
  the arm: reach, flags (strict, cones, water), physics profile id, plain
  tile id. `FGT_N_CIRCUITS` is split: the sky/name count (11) and the fixed
  six first-visit personal-best words.
- **Layout → circuit table** (12 bytes: 0..10, 5) for sky and name.
- **Themes**: one module per new theme (`art/fgt/tracks/theme_<name>.py`,
  registered in `THEMES`) so lanes do not collide in `scene_themes.py`.
  **Skies**: circuit ids 6..10, same per-theme-file rule where the pipeline
  allows.

## 5. Budgets (hard)

- ROM 6,291,456 B. ROM0: 1,176 B free today, the profiling build 786 B, the
  gate margin 512 — **new ROM0 code ≤ 200 B net** (reclaim the 158 B of
  unused names/TAD entries if needed); everything else in FARCODE (11,688 B
  free). Direct page is full: new state is low WRAM (895 B free).
- Frame: PAL worst frame ≤ 95 % (296 of 312 lines) on every new event with
  the pack driver; NTSC no lag frame. New per-tick work is player-only except
  the rival water rule.
- Floor: 256 tiles, nothing approximated; 80 colours, nothing folded.
  Minimap ≤ 32 tiles. Sky ≤ 224 tiles, two 15-colour palettes.
- Rival lines: `fgt_lines_cell` 32,768 B (29,113 used at int29 with three
  shared sections) — total lap length of the five ≤ 50,000 texels; the bake
  fails loudly if over.
- Machine: ≤ 6 emulator/pytest processes in total across all lanes (each
  brief states its share); `~/bin/diskguard` before heavy work; one
  memory-heavy job at a time under `~/bin/heavyrun`; nothing durable in /tmp.

## 6. Phases

1. **Airport slice** — foundation (11 circuits, parameter block, reach,
   strict gates, cones) + RUNWAY 27 art and sky + its rival lines, event and
   records; layouts 7..10 still the old revisits. Verified on the emulator
   (NTSC + PAL frame scans, a full PRO TROPHY 1, cone and gate tests reading
   VRAM/OAM/screens), reviewed in-game by the orchestrator; lessons written
   to §8 before phase 2 starts.
2. **The other four** — four art lanes in parallel worktrees (theme + sky
   each) and one engine lane (profiles, water) in sequence with them;
   integration; fields, laps, records and balance for events 6..10.
3. **Three passes** — technical (builds clean, gates, no lag frames,
   streaming on every track), play (every event completable, rivals finish,
   records and balance sensible, parts matter per surface), fresh eyes (each
   track reviewed as a sceptical player). Audit-1 → remediation → audit-2 by
   independent agents for the engine, tool and track work.
4. **Delivery** — sf-gt, the ROM in the builds folder, a one-page brief per
   track, screenshots / lap clips, the engine-change cost note.

## 7. Acceptance criteria

- A1 `make forge_gt` builds a 6,291,456 B ROM; `make width-check cleanroom
  map-check register rom0-check time-check` clean; `make bare-check` green on
  the delivered tip.
- A2 Twelve events start, run and finish on NTSC and PAL; all five rivals
  finish every new event; a scripted clean driver completes each new event.
- A3 No frame over budget on any new event (frame scans, both regions);
  streaming holds (no stale tile inside the visible floor) on a full lap of
  each new layout at the event's fastest car.
- A4 Each new layout: own name on every screen that names a track, own sky,
  own minimap, own record rows on all eleven levels, own personal best.
- A5 Cones: a hit cone's map cell reads the plain tile in VRAM within two
  frames, the sprite plays, speed drops once, the cell is solid again after
  it has streamed out and back; a line of cones cannot be crossed without a
  hit at any heading.
- A6 Gates: on RUNWAY 27 no scripted cut that leaves the cone corridor
  completes a lap quicker than the clean line (probe each corner); OFF
  COURSE shows; the rescue returns the car.
- A7 Water: fish-out costs 3.0–4.0 s against a clean pass (measured, three
  places on the lap), never gains ground, leaves no stale tile. (Amended in
  phase 3a, the orchestrator after audit p2:) rivals are never fished out —
  a rival SHOVED toward the water eases back to its line without stopping,
  without being teleported and without the player gaining a place from it.
  Pinned by `test_a_rival_shoved_toward_the_water_eases_back_to_its_line`:
  the player's car put alongside a rival on the causeway and steered into it
  at its own speed for two seconds — 9 contacts; the rival's centre never on
  water, pushed at most 6.5 texels off its line and back on it (0) within four
  seconds, its least speed 614 (8.8; it never stopped), no move over 16 texels
  a frame, the player no waypoint ahead of it at the shove's end (NTSC; PAL:
  10 contacts, 7.2 texels, back on its line). No fish-out starts after the flag, and the water-side
  corners carry a margin in the advised speed (audit p2 G3).
  (Amended again after the owner's playtest 1, 2026-12-08: "we arent checking
  for when the player pushes a rival off the edge. They just keep driving
  along as if the surface is there.") A rival KNOCKED off its line until its
  centre is over water goes in: the splash (the item-2 spray where it is on
  the picture, the `splash` effect), it is not drawn and is out of every
  car's way and reach, and after FGTL_RHIDE (150 ticks from the splash) it
  is put back on its own line at its last waypoint's station — never ahead
  of where it went in — at rest, and drives on; no fade. Going in costs the
  rival 3.0-4.0 s, measured as the player's is (race ticks to a waypoint 20
  on, against the same race unshoved: 3.45 s NTSC, 3.40 s PAL; FGTL_RHIDE
  tuned to it — 120 ticks gave 2.90 / 3.02, 160 gave 3.57). Its loss at the
  flag is larger (4.9 s NTSC, 5.7 s PAL), not from the water: it rejoins
  behind slower rivals it had been ahead of and is held up behind them for
  the rest of the lap (the rivals' passing rules), and cutting the hidden
  time does not change that steadily (60 ticks: 4.98 s at the flag, 30
  ticks on PAL: 5.57). The places follow it honestly (its lap and waypoint stand while it is
  out), and no rival goes in by its own driving (only a contact's push and
  the rejoin after it put a rival's centre off its line far enough; a rival
  going round the player's car is not taken unless a contact holds it).
  Pinned by `test_a_rival_knocked_into_the_water_goes_in_and_loses_seconds`
  (the owner's case reproduced first on ROM d2faee8b: a rival leaned on at
  GREYWALL DAM waypoint 19 drove 72 frames of the shove and 33 after it with
  its centre over the water). A gentle shove that never reaches the water
  still eases back to its line (the test above, unchanged). The player's
  own fish-out now shows a splash (four effect sprites round the car, a
  12-tick pre-roll before the fade, the recovery's 120 ticks unchanged):
  `test_the_car_going_into_the_water_throws_up_spray_you_can_see`.
  (Playtest 1 follow-up.) A rival shoved into a WALL is never inside it: off
  its line with a wall under its centre, its offset comes back toward its
  line a texel at a time until it is off it (`fgtl_rwall_far`). Pinned by
  `test_a_rival_shoved_into_a_wall_is_never_inside_it` (the dam's parapet
  and SEVEN ARCHES' street wall: on ROM d2faee8b a rival's centre was on
  the wall 100 and 41 frames of the shove; now never two frames running).

- A8 Profiles: ROM and Python model agree tick for tick on cobble and ice
  (the tuning test's method); a tyre upgrade is worth at least twice the lap
  time on ICE MIRROR and 1.3 times on SEVEN ARCHES that it is on a tarmac
  circuit of similar lap time; the ice car is never unrecoverable (a
  scripted learner input set completes a lap without a wall stop).
- A9 Balance: on NORMAL a stock class car driven by the reference driver
  finishes each new event in the top three and not first by more than the
  existing events' margin band; record seeds are beatable only by a lap
  quicker than the level's leader.
- A10 Existing battery: careers load; records for 6..10 reseeded; revisit
  bests for 6..10 cleared; nothing else changes.
- A11 The user-visible invariants, in plain words: a knocked cone is gone
  and stays gone while you can see where it was; a cut through the cones
  never counts; falling in the water always costs seconds; on ice the car
  goes where it was going, not where it points, and comes round late; on
  cobble the same corner needs an earlier brake than on tarmac.

## 8. Lessons from the airport slice

**From the airport's art lane (2026-12-07; the floor took 119 of 256 tiles and
46 of 80 colours with nothing approximated; verified running in the ROM).**

- Draw every SHAPE as a polygon with corners on the 8-texel grid and edges
  along it or at 45 degrees: a colour then costs one full tile and four half
  tiles however much is drawn. Numbers, arrows, aircraft, towers cost almost
  nothing this way.
- Lay a UNIFORM ground under every painted shape. A ground pattern with a
  period over 8 texels (slab joints; cobbles, planks, ice cracks next) mints a
  new tile for each phase a shape meets.
- Everything that repeats is a whole-tile 8x8 texture (skid marks, lines,
  hazard stripes, roofs).
- Put every axis-aligned leg on a tile's middle (coordinate = 4 mod 8) so
  centre paint and symmetric edges land on whole tiles; keep lattice slopes
  exact when a point moves, or `lattice_directions` re-solves the polygon.
- The chase camera sees ~33 texels either side at the car and flattens the
  rest: scenery beside the course is a streak at the horizon. What reads is
  paint under the wheels and a landmark DEAD AHEAD at the end of a leg, just
  behind the edge. Budget scenery to the ends of straights.
- Paint along the direction of travel reads best; transverse paint needs at
  least 8 texels of depth. Value contrast beats hue at distance.
- Judge in the frame at named moments with the sky (`airport_moments.py`),
  not from the map; `make_review.py`'s rule-picked views miss this.
- Leave slack under the lap-length ceiling: lattice moves must be paid back.
- A one-tile gap between cones is uncrossable only along a row or column;
  write the checker before the generator.
- Turn-round is fast (render ~10 s, convert ~3 s): iterate freely.

**From the airport's engine lane (phase 1 tip `a9dce865`, ROM `7a416fcf`; all measured on the emulator).**

- Budgets after phase 1: ROM0 free 1,177 / 787 (profile) — 157 B of new code paid for by 158 B of reclaimed
  unused tables, so phase 2 starts with NO slack beyond the 512 margin's ~275; FARCODE 10,249 free; ROM 48,078
  free, largest claim that fits 15.3 KB; worst PAL frame 288 of 312 on HARD (a cone knock in both ticks adds
  up to 14 lines: 302 as a sum). Anything new per tick must be player-only and tiny.
- The rival-line cell blob is the tightest budget: with all five floors merged it is within ~350 B of
  32,768. No layout may grow; the bake fails loudly.
- A square waypoint box let a straight-line cut count on a strict layout; strict layouts use an octagonal
  box. A cut probe at every corner is the only proof (seven probed on RUNWAY 27, none pays).
- A rescue that jumps far (a strict-gate rescue on open ground) leaves stale tiles in the stream window.
  Decision for phase 2: the water fish-out's fade + forced-blank reseed (D4) also serves every rescue on a
  strict or water layout. Rescues on the six old circuits and layout 11 are unchanged.
- Cone deviations accepted: two map-cell pokes a VBlank; a converter mark `SURF_CNEAR` (10) on road cells
  touching a cone so the common tick stays ~54 cycles; the list is not cleared at a rescue (entries expire
  by the window rule).
- Fields are designed against centre-line scripted drivers; a human using a wide corridor laps quicker.
  Measure a corridor-using line on RUNWAY 27 and ICE MIRROR before fixing their fields.
- Test hygiene: whole-race tests on a cone layout need the cone-aware floor check; per-frame comparisons
  need `Race.sync()` on PAL; never edit build inputs while a test process in the tree has modules left to
  start; `solo_laps.py need` does not notice a changed floor.
- Console: the phase-1 ROM is staged on the owner's card (`H:\snes\superforge_gt_nt1_7a416fcf.sfc`, with a
  copy of the int26 save under its name). Nobody has run it on the console yet.
