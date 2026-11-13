# SUPERFORGE GT — remediation of audit-6

What was done about each finding of `docs/audit/forge_gt-audit-6.md`
(remediation of audit-5: VERIFIED; the three round-3 requests: PARTIAL; two
HIGH, three MEDIUM, three LOW). This is the implementing side's claim; the
validation audit that follows checks it. Numbers marked *measured* are from
the build this report ships with (see the commit message for its md5).

## Findings

| # | sev. | action | where |
|---|---|---|---|
| A6-1 | MED | **fixed.** A rival's line through a bend now goes by its GRID PLACE, which is its place in the field's pace (every field is laid out slowest on the row ahead of the player to quickest on pole): car 5 (pole) +12 inside, car 4 +9, car 3 +4, car 2 −7, car 1 −12 wide. Drivers keep their pace shares only. The estimator gives each slot its line when it designs a field. | `gen_game_data.py` `AI_LINE_BY_CAR`, `fgt_line_tab`; `fgtr_arm`; `field_estimate.py` |
| A6-2 | HIGH | **fixed** (the false claims). The implementer's report §4 and the record now say what was measured: wide lines OUTSIDE the centre line on the open circuits only; on the tight circuits the hairpins pull every car inward and the order (quick inside slow) is what holds; rivals' time off the road given per circuit, including the cases over 1 %. "Kept 11 texels inside the road's edge" now says it is the car's INTENDED offset that is kept within the room, not where it drives. | design record §1.2; `forge_gt-round3-impl.md` §4 (marked superseded where wrong) |
| A6-3 | HIGH | **fixed.** (1) Line work only on an EVEN race tick, one car — a PAL two-tick frame does at most one; the rule is the tick's, so both consoles stay identical. (2) The line's geometry per waypoint precomputed at race setup (`fgtr_geo`, `US_LGEO`). (3) An automatic gearbox waits for the second tick of a PAL frame (only a manual box feeds the physics). (4) Two exact speed-ups that change no result: the multiply helper no longer reloads the multiplicand for its second product, and the rivals' aim takes the one-multiply path when the target is under 256 texels off. Measured with `tools/fgt/frame_scan.py` (new), whole races, PAL: WORLD GP 1 worst 295/312 (94.6 %), STREET CUP 2 289/312, none dropped. The probe now scans WORLD GP 1's first 20 s on each console. | `fgt_race.asm`; `tools/fgt/frame_scan.py`; `tests/fgt_region_probe.py`; `test_the_dearest_mid_race_frames_fit_too` |
| A6-4 | LOW | **fixed.** Up / down held into NEW DRIVER wait for a release; a press in the same frame as a held letter's repeat is still taken. | `menu.asm` `menu_page_enter`, `name_input` |
| A6-5 | MED | **fixed.** `field_estimate.py --calibrate LOG…` computes `EVENT_BIAS`, `PLAYER_BIAS` and a new `LEADER_BIAS` from `field_sweep.py --laps` output (dropping the first, standing lap — the sweep's output and header now say it is one); the dicts in the file are its output for this build. The record says the shipped fields are data: `--design` reproduces a field only under the corrections it was designed with. STREET CUP 3 (a round-2 field breaking the 4 % rule) was redesigned. | `field_estimate.py`, `field_sweep.py`; record §1.2 |
| A6-6 | LOW | **addressed by A6-1 and the rebalance**: GRAND FINAL's field was redesigned; rivals' off-road time is re-measured in the record. | record §1.2 |
| A6-7 | LOW | **fixed.** The manual PAL/NTSC identity test has a third race that shifts (up early through the gears — labouring — and down once), presses landing on ticks that are never a PAL frame's second tick, and checks the gear changed on the same ticks on both consoles. The OPTIONS test seeds a spare battery byte before each refused press and requires it untouched. | `fgt_region_probe.py`, `test_forge_gt_region.py`, `test_forge_gt_frontend.py` |

## Found on the way (not in audit-6)

- **Odd-numbered rivals never worked out their line** — introduced by this
  remediation's first form of A6-3 and caught by measurement before it
  shipped: the line work was inside the rival's alternate-tick aim (odd cars
  aim on odd ticks) and the new rule allowed it only on even ticks, so cars
  1, 3 and 5 drove the centre line all race. The work now happens before the
  aim, where any car can take an even tick's turn. The lanes test fails on
  the faulty build (cars 1, 3, 5 within 1 texel of the centre on the
  straights).
- **The race scene armed over two frames.** The first form of the geometry
  precompute ran it all at race setup (about two frames of work): the
  harness reads race state one frame after the scene changes and pressed
  SELECT during the countdown (the region probe failed: "rescued nobody"),
  and the fade-in test missed the fade. The table is now filled at setup for
  the first 8 waypoints and 4 a tick through the 200-tick countdown (an
  assert proves it completes before the green). The fade-in test now waits
  for the fade to begin rather than a fixed four frames.
- With lines by grid place, the pole car always holds the inside; on fast
  bends (GRAND CIRCUIT, NEON HARBOR) an inside line at the centre line's
  advised speed runs wide, and those leaders lapped 9–11 % slower than the
  estimate. That is now measured (`LEADER_BIAS`) and designed for.

## Balance

Every event re-swept on the final kernel (`field_sweep.py --laps`): see the
record §5 for the result and the events redesigned in this remediation.

## Tests

Changed or added: the lanes test (lines by grid place; checks the field is
laid out by pace), the manual identity test (a shifting race), the OPTIONS
test (no write on a refused press), `test_the_dearest_mid_race_frames_fit_too`.
Results: see the commit message.
