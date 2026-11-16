# Paper cuts — SUPERFORGE GT phase 2 (balance, SAKURA's bus-stop, tuning calibration)

Tags: clunky / easy / surprise; HIGH (≥ 1 h or misled) / MEDIUM (15–60 min) / LOW.

- **clunky, HIGH — a solo lap costs two laps of wall time, and the machine
  is shared.** `field_sweep.py --solo` boots, waits through the countdown,
  runs a standing lap and then the flying lap; one advance a frame costs
  ~10 ms of core sync on top of the frame (`advance(600)` 5.6 ms a frame,
  600 × `advance(1)` 15 ms), so a lap is about real time — and with the
  other sessions' emulators on the box, 2–3.5 minutes a lap. The phase's
  first plan (every build × the bracket × six circuits) was ~550 laps.
  Fix shipped: `field_sweep.py --flying N` (the car put on the line before
  the circuit's slowest bend at its top speed, timed from just past it:
  the same lap to ±0.04 s in about half the time), and `solo_laps.py`
  measuring only what a rule reads.
- **surprise, MEDIUM — a probe that reads the circuit from the work tree
  measures the wrong window on a frozen ROM.** The bus-stop probe took its
  waypoints from `art/fgt/tracks/track_defs.py` while it raced a frozen
  build of another geometry (the tree had moved on to the next candidate):
  every time was 50 ticks off, and the before/after comparison was wrong
  for one run. Fix: the frozen copy carries its own `track_defs.py`.
- **clunky, MEDIUM — a corner-cutting steering aim cannot judge a tight
  chicane.** The Dog-Leg test's braked runs (aim at the waypoint k ahead,
  hold a speed to the end) ran into the gravel in a deep bus-stop and
  were slower than flat out for the wrong reason. The bracket drivers' own
  steering (`field_sweep.pad_for`, with its cut correction) is the fair
  comparison: each driver as it drives, and the same driver with the
  throttle held.
- **surprise, HIGH — a field designed on solo laps alone loses the race it
  was designed to be won.** The windows (the ceiling car quicker than the
  pole car by a second over the race, a reach car by no more than 2.5)
  were first set on flying laps; from the back of the grid in a two-lap
  ROOKIE CUP 1 the ceiling car lost by 0.7 s although 3 s quicker alone —
  the standing lap and five cars to pass cost it ~5 s, the two-part car
  ~0.4 s. Fix: `field_design.START_COST`, measured per event from whole
  races, in both windows. Any field rule stated in lap time needs the
  race's own cost beside it.
- **surprise, MEDIUM — holding the rivals to the player's ceilings caps
  the last events' pole cars below the player's best builds.** An AEGIR LM
  at its ceiling driven by the ACE laps SUNSET BAY no quicker than the
  player's STOCK AEGIR LM, and 6 % slower than a MERIDIAN GT at its
  ceiling on SAKURA RING's new bus-stop (the rivals' lines take its R 60
  corners at the line's own radius). The fields now use round 4's all-out
  drivers (corner shares to 1.20) everywhere; PRO TROPHY 2's window is
  still out of reach (recorded as an exception).
- **clunky, LOW — two `solo_laps.py measure` slots computed their own
  to-do lists at start**, so jobs measured by the other slot in between
  were partitioned differently and a handful were missed by both; a third
  pass picked them up. A shared queue (or recomputing before each job)
  would avoid it.
- **surprise, HIGH — the first SAKURA fix measured the scripted drivers'
  braking, not the shortcut the owner reported.** The owner's complaint was
  the cut across the grass between the bus-stop's bends; the first fix
  deepened the bus-stop and proved "late15 held flat loses 2 s" — true, and
  beside the point: the record's own table showed a flat cut across the
  grass (444 ticks) still beating late15's braking (533). The probe's
  comparator was a driver that brakes to the centre line's advisory, not
  the exploit. Second fix: the pocket the bus-stop encloses is walled off
  at its kerb (`scene_core.Fields` pockets), and the measure is the cut and
  the wall-ride themselves. Lesson: state the owner's complaint as the
  measurement before choosing the probe.
