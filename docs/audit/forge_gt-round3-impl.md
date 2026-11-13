# SUPERFORGE GT — round 3: implementer's report (and remediation of audit-5)

The owner's requests after the gameplay round, and the remediation of
audit-5's findings, in one round. This is the implementing side's claim; the
audit that follows checks it. Previous round: `docs/audit/forge_gt-gameplay-impl.md`
(implementation) and `docs/audit/forge_gt-audit-5.md` (its audit, PARTIAL).

## 1. What was asked (the owner's words)

1. "I noticed the initials entry screen is very non-standard for this era. A
   simple entry screen where up-down changes the letter and left-right
   changes your position with Start to continue is standard fare for this."
2. "It also sounds like the audit raised concerns about street cup 1 and the
   grand final needing rebalancing." (In fact the concern came from the
   implementer's own sweep — the stock car won both — and audit-5 then
   confirmed it, A5-11.)
3. "I'd also like to see the cars take different waypoints and lane
   positions so they dont hog the same positions on the road. Have the
   slower, less tuned cars take wider, unoptimized turns, while the faster
   cars hold the inside and make it harder for the player to pass."
4. Re-run the audit (done: audit-5, PARTIAL — its findings are remediated
   here, §3).

## 2. What was done for the requests

| # | change | where |
|---|---|---|
| 1 | NEW DRIVER is one row of three letters, the one being set in gold between `^` and `v` chevrons. Up / down turn the letter (held: repeats), left / right move between letters (stop at the ends), A moves on (on the last letter: finishes), START finishes, B abandons (writes nothing). | `menu.asm` `name_detail`, `name_input` (every press on the page goes there first, from `tick`); `main.asm` strings |
| 3 | Rivals drive their own lines. On a straight a rival keeps a LANE (7 texels to the side of the grid it started from); through a bend it takes its driver's LINE (new third number per driver, texels toward the inside: ACE/BRAKER 12, CHARGER 9 … LEARNER −12), blending by the turn across its target waypoint; kept 11 texels inside the road's edge. Its AIM is moved out by what aiming two waypoints ahead cuts off a bend (1.18 texels per 256th of turn, counted to 24). Worked out once a waypoint and cached (`CAR_LANE/LINE/LWP/LDX/LDY`, five new car fields); at most one car a tick (`US_LINEB`); all at race setup first. | `fgt_race.asm` `fgtr_line`, `fgtr_lmul`, `fgtr_ai`, `fgtr_arm`; `gen_game_data.py` `DRIVERS`, `AI_*`; `forge_gt.inc`; `state.toml` |
| 2 | Fields re-measured with every car's flying laps (`field_sweep.py --laps`) and the estimate made line-aware with per-event corrections (`EVENT_BIAS`, `PLAYER_BIAS`, measured with the round-3 driver); the passing rule raised to 4 % (and, on WORLD GP 1, rivals at most 92 % of the stock car's top speed). Redesigned: STREET CUP 1, PRO TROPHY 3 (audit-5's better driver won it), WORLD GP 1, WORLD GP 2, GRAND FINAL (its leader by hand: the brave drivers are 7–10 % slower than estimated on GRAND CIRCUIT). Result: the stock class car 2nd on all twelve. | `tools/fgt/field_estimate.py`; `gen_game_data.py` `EVENTS[3, 8, 9, 10, 11]` |
| — | Tried and removed: rivals passing one another by changing lane. It broke up trains but moved four events off their place and took the PAL frame to 297/312. | (design record §1.2) |
| — | `tools/fgt/field_sweep.py`: lap crossings recorded through the finish hold in race ticks (two-lap events had no flying lap); the driver passes on the side of the ROAD the other car is not on, never nearer the edge than 9 texels, and aims with the rivals' cut correction (it cut every bend, and its inside passes landed on the grass). | `field_sweep.py` |

## 3. Audit-5 findings

| # | sev. | action | where | test |
|---|---|---|---|---|
| A5-1 | HIGH | **fixed**: the gearbox (limiter / labour state) runs every tick; only the engine note waits for the second tick of a PAL frame | `fgtr_tick` (call), `fgtr_engine` `@note` | `test_a_manual_race_is_tick_for_tick_the_same_on_either_console` (every car's state but CF_PROG, plus the gearbox, at every common tick of two 15 s manual races) |
| A5-2 | MED | **fixed**: the slow-car rescue rule does not apply to the player's manual box while it is labouring; the texel rule still does | `fgtr_rescue` | `test_a_manual_box_labouring_on_open_grass_is_not_taken_for_a_stuck_car` |
| A5-3 | MED | **deferred to the owner**: a held d-pad flat out now runs wide (19–37 % off the road on two circuits) instead of scrubbing; that is the design, and only a play-test can say if it feels fair | — | — |
| A5-4 | LOW | **fixed**: a rival over only its EASED pace coasts; it brakes only when 40 over its uneased pace | `fgtr_ai` `@paced` | `test_the_catch_up_only_slows_a_rival_far_ahead_and_never_brakes_it` |
| A5-5 | MED | **mostly fixed**: tests now read the catch-up (pace by band, cap against the catalogue, no braking), the stock car's place in the first event, and PAL identity with a manual box. NOT added: the squeal from the sound state, the cost of an excursion | race rules, region | as named |
| A5-6 | LOW | **fixed** (`stz US_MREP` on every page entry). The harness's uninitialised-read blind spot is not changed | `menu_page_enter` | — |
| A5-7 | MED | **fixed**: five parts re-specified (no part is dominated) | `gen_game_data.py` `PARTS` | `test_no_part_is_dominated_and_no_kind_reads_as_stages` |
| A5-8 | LOW | **fixed**: LIGHT SEATS / CARBON PANELS / STRIPPED SHELL; `shop_needs`, the NEEDS string and their calls removed; the generator refuses a `needs` | `gen_game_data.py`, `menu.asm`, `main.asm` | same |
| A5-9 | LOW | **partly fixed**: B on HOME saves the career and goes to DRIVERS. Not done: the empty credits panel on DRIVERS / NEW DRIVER, initials for a first-release career | `mp_back`, `@back` | — |
| A5-10 | LOW | **fixed**: left / right on a page are a press each; on OPTIONS right chooses the second value and left the first; a press that changes nothing saves nothing | `tick`, `options_lr` | `test_holding_left_or_right_on_options_chooses_once` |
| A5-11 | MED | **fixed / accepted**: the fields re-measured and three redesigned (§2); §8's wrong claim corrected; a better driver than the sweep's winning some events is recorded as accepted | design record §1.2, §8 | `test_the_first_event_is_a_podium_for_its_own_stock_car` |

## 4. Measured on this round's build

See the design record §1.2 (lines), §5 (frame cost, the sweep). Summary:

- Lines (CORRECTED after audit-6 A6-2 — the first version of this bullet
  said "wide drivers outside the centre line through the bends on every
  circuit measured; off the road 0.1–0.2 %", which was true of SUNSET BAY and
  RED MESA only): the order quick-inside-slow holds on every circuit, the wide
  cars are outside the centre line on the open circuits only, and on GRAND
  CIRCUIT the inside cars run wide onto the grass 5–6 % of a race. Since
  audit-6 the line goes by grid place, not driver: see
  `docs/audit/forge_gt-remediation-6.md` and the record §1.2.
- Frame cost (region probe): start NTSC 229/262, PAL 286/312; after a
  rescue 227/262, 278/312; none dropped. (Audit-6 A6-3: mid-race PAL frames
  were dearer — 297/312 and one overrun; remediated, remediation-6.)
- Sweep (stock class car, scripted driver): 2nd on all twelve events (record §5).

## 5. Tests added or changed, and what each reads

| test | feature | output region read | state cycle |
|---|---|---|---|
| `test_initials_are_set_the_eras_way_up_down_letter_left_right_position` | 1 | text layer (letters, chevron positions), the block's initials, cartridge RAM | every key, both alphabet ends, both row ends, held repeat, abandon, START from any letter, A on the last |
| `test_rivals_keep_their_lanes_and_take_their_drivers_lines_through_bends` | 3 | every rival's position each tick against the converter's centre line, headings and surfaces | a 70 s race with the scripted player |
| `test_the_catch_up_only_slows_a_rival_far_ahead_and_never_brakes_it` | A5-4/5 | rivals' speed, cap and controls each tick against the path's advised speeds and the catalogue | 60 s, player parked |
| `test_the_first_event_is_a_podium_for_its_own_stock_car` | 2, A5-5 | the banked result (US_RES_PLACE) | a whole race |
| `test_a_manual_race_is_tick_for_tick_the_same_on_either_console` | A5-1 | the whole cars block (less CF_PROG) and the gearbox, per tick, both consoles | two 15 s races |
| `test_a_manual_box_labouring_on_open_grass_is_not_taken_for_a_stuck_car` | A5-2 | gearbox state, race events, position | 4 s from rest in third on open grass |
| `test_holding_left_or_right_on_options_chooses_once` | A5-10 | the options byte in work RAM and cartridge RAM, the page's text | held right / left, twice each |
| `test_no_part_is_dominated_and_no_kind_reads_as_stages` | A5-7/8 | the catalogue | — |

## 6. Known limits

- Rivals do not pass one another; a field relies on its design to avoid trains.
- The lines are approximate in hairpins (radius under the look-ahead): everyone is pulled inward there, though the order (quick inside slow) holds.
- The sweep's driver is a floor, not a player (record §8); a better driver wins some events in the stock car.
- A5-3 (running wide when the d-pad is held flat out) waits for the owner's hands.
