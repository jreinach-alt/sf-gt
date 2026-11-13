# SUPERFORGE GT — gameplay round: implementer's report

What changed after the owner's first play-test of the audited build
(`c9785fd9`), where to look, and what each new test reads. This is the
implementing side's claim; the audit that follows checks it.

## 1. What was asked (the owner's words)

1. "It does seem like it's a little too punishing/sensitive to holding down
   right or left to steer before you start losing speed and the tires squeal.
   And if you find yourself rolling off the track edge, the other cars are
   gone. Should we dial down the sensitivity to what I'd consider normal
   steering?" — and: does the game rubber-band, and do rivals upgrade?
2. "I've also noticed the cars are really bunched up at almost all times
   during the race. Are they driving the same base model of cars with the
   same characteristics? We should add some variation there, as far as
   models, tuning, and how closely they adhere to top speed. This should
   allow for some room for a well executed racer to actually come in the top
   3 even if we haven't unlocked all the tuning upgrades yet."
3. "On the tuning side, it looks like the shopping list is all incremental
   upgrades, but I can't focus on, say, acceleration and top speed. It's a
   fixed order of upgrading. Better gameplay would allow us to pick out of
   order."
4. "Can we also add support for up to 3 save slots? Use initials to create
   them, so we'll need an input screen for this purpose."
5. "I also want an options menu that changes from km/h to mph, and, manual
   vs automatic shifting, with either r1/l1 or x/y, which ever is available.
   Switching from kph to mph should also change the spelling of tyres to
   tires."

A light catch-up for rivals far ahead was proposed in reply to (1) and
agreed ("I agree with this").

## 2. What was done

| # | change | where |
|---|---|---|
| 1a | **Steering.** On the road, off the handbrake, slip is held to 4° and scrubs nothing (`FGT_SLIP_HOLD`, `FGT_SLIP_FREE`); a slide closes at 1.5° a tick (`FGT_SLIP_BACK`). The squeal starts above the held angle. | `fgt_race.asm` `fgtr_grip`; `gen_game_data.py` `SLIP_*`; `fgt_snd.asm` `FGSN_SQUEAL_SLIP` |
| 1b | **Handbrake** on A: the one way to slide (slip to 28°, steer × 1.5, drag at half the brakes). | `fgtr_pad`, `fgtr_grip`, `fgtr_speed`; `CTL_HAND` |
| 1c | **Softer grass and sand**: caps 2.2 and 1.4 texels a tick, lighter drag. | `gen_game_data.py` `GRASS_*`, `SAND_*` |
| 1d | **Catch-up, one way**: a rival ≥ 8 waypoints ahead of the player runs 1/16 slower, ≥ 24 runs 1/8 slower; nobody is sped up. | `fgtr_ai`; `FGT_CATCH_*` |
| 2a | **Drivers**: nine (corner share, top-speed share); a rival is a car and a driver. `CAR_AITOP` caps a rival's speed at its driver's share. | `gen_game_data.py` `DRIVERS`, `fgt_driver_tab`; `fgtr_arm`, `fgtr_ai`; grid record `GR_DRV` |
| 2b | **Fields designed against the stock class car** with a lap-time estimate, then checked on the emulator. Rules: the leader 1.8–4.6 % quicker a lap; nobody else within 2 %, or above 97 % of the stock car's top speed; no two rivals the same car and driver. | `tools/fgt/field_estimate.py` (`--design`); `gen_game_data.py` `EVENTS` |
| 3 | **Parts in any order**: every `needs` is −1; parts of a kind stack; levels clamp. Some parts renamed to read as independent choices. | `gen_game_data.py` `PARTS`; `menu.asm` shop |
| 4 | **Three careers** on the battery (192 B), each with three initials; DRIVERS and NEW DRIVER pages; erase asked twice. | `fgt_save.asm` (`fgsv_read/new/save/erase`, `US_SLOT`); `menu.asm` `file_*`, `name_*`; `title.asm` |
| 5a | **OPTIONS**: SPEED km/h ↔ mph (HUD digits × 159/256, label, and the US part-name table); GEARS auto ↔ manual. Saved in the career (`SV_OPT`). | `menu.asm` `options_*`, `mn_part_tab`; `fgt_hud.asm` `fgth_speed`; `gen_game_data.py` `fgt_part_names_us` |
| 5b | **Manual gears** on R (up) / L (down): limiter above the gear's band, labouring below it. The gear's digit is on the HUD in both modes. | `fgtr_pad`, `fgtr_engine`, `fgtr_speed` (`US_MPULL`); `fgt_hud.asm` `fgth_gear` |
| — | **Rescue count leaks** instead of clearing (found by a test repaired in this round: a car held square to a flat barrier creeps a texel a second and was never "stuck"). | `fgtr_rescue` `@moved`; `FGT_STUCK_BACK` |

X / Y were not available for the shifter (Y is the brake), so it is L / R.
Manual gears give no speed advantage. Rivals do not upgrade with the career.

## 3. Measured

`tools/fgt/field_estimate.py` prints each event's field against the stock
class car. The emulator sweep (a scripted driver that follows the line,
brakes for the line's advised speeds and pulls out to pass; the stock class
car, no parts) is recorded in the design record §5 with its ROM.

On the round's build (`tools/fgt/field_sweep.py`, all twelve events): second
on ten, first on two (STREET CUP 1 and GRAND FINAL), never more than 8 % of a
race off the road. Winning two events in the stock car is more than the
design meant ("winning takes parts, or the next car"); it is recorded as a
known limit, not tuned away. Frame cost was re-measured with the region
probe and `rescue_load.py` on both consoles (design record §5): no frame
over 90 % in the cases run; the exhaustive scans of the first round were not
repeated.

Two things the sweep taught that the record keeps: a scripted driver that
cannot overtake finishes last in a field it is 8 % quicker than (it queues
behind the slowest car), and on a circuit taken flat out a rival within 2 %
of the player's top speed cannot be passed whatever its lap time.

## 4. Tests added or changed, and what each reads

| test | feature | output region read | state cycle |
|---|---|---|---|
| `test_holding_the_d_pad_is_an_arc_at_the_tyres_limit_not_a_slide` | 1a | the car's position, heading and speed each tick (work RAM), the path's curvature computed from positions | launch → held turn → release |
| `test_braking_into_a_corner_is_not_a_slide` | 1a | slip (work RAM) and positions | brake + steer → release |
| `test_the_handbrake_starts_a_slide_and_letting_it_go_ends_it` | 1b | slip, speed | grip → slide → recovery |
| tick-for-tick mirror (`test_every_tick_follows_the_rows…`) | 1a–1c | every field of the player's car against `tests/fgt_model.py` | the ten-part exercise incl. handbrake |
| `test_fgt_tools.py` field asserts | 2, 3 | the generated tables | — |
| `test_parts_are_bought_in_any_order` | 3 | the save block's parts mask, credits, text rows | buy last part first, then others |
| `test_three_drivers_keep_three_careers` | 4 | cartridge RAM (three 64-byte slots), the DRIVERS page's text (VRAM) | new → save → power cycle → second career → power cycle |
| `test_erasing_a_driver_is_asked_twice_and_takes_only_that_one` | 4 | cartridge RAM, text | ask → cancel → ask → confirm → power cycle |
| `test_initials_turn_round_the_alphabet_and_b_abandons_the_new_driver` | 4 | the block's initials, text, cartridge RAM | wrap both ways, held repeat, abandon, restart |
| `test_options_are_kept_with_the_career_and_mph_respells_the_tyres` | 5a | the options byte in work RAM and cartridge RAM; the shop's twenty names as text | on → power cycle → off |
| `test_the_new_pages_text_stays_inside_the_panels` | 4, 5a | every glyph cell of the text layer | each page and cursor row |
| `test_the_hud_speaks_the_careers_unit_and_shows_the_gear` | 5a, 5b | the digit sprites (OAM), text row 2 (VRAM) | km/h and mph, through four gears |
| `test_manual_gears_run_to_the_limiter_and_a_press_is_one_gear` | 5b | the car's speed and the gear each tick | first → fifth → first |
| `test_too_high_a_gear_labours_and_too_low_a_gear_holds_the_car_back` | 5b | speed after a fixed sprint in first, second, fifth; speed while over the limit | rest → sprint; fast → change down |
| `test_an_automatic_career_ignores_the_shoulder_buttons` | 5b | speed and gear each tick, two runs compared | — |
| `test_one_press_of_the_shifter_is_one_gear_on_either_console` | 5b (PAL) | the gear after a press at each of ten frame phases, both regions | — |
| `test_a_car_pinned_against_a_barrier…` (repaired) | rescue | positions each tick, `US_EV` | drive → pinned square → rescued → drives away |
| `test_the_minimap_is_the_circuit…` (repaired) | — | OAM dots; skips the ten frames after a rescue in which the HUD stands aside (and asserts it skipped few) | — |

Not tested, and said so: that a HUMAN finds the steering "normal" (the tests
pin the model, not the feel); that a human finishes on the podium (the sweep
is a scripted driver); the look of the new pages beyond their text staying
in the panels (screenshots were read by eye once).

## 5. Known limits introduced or left

- The sweep's driver is not a person: it passes clumsily and takes to the
  grass doing it. Its finishing place is a floor for a careful player, not
  a prediction.
- Manual gears: starting from rest in a high gear is slow by design; a rescue
  leaves the gear where it was.
- The initials are A–Z only.
- One copy of each career (a torn write loses that one).
