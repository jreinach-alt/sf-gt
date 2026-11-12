# forge_gt — remediation of audit-2

Source of findings: [`forge_gt-audit-2.md`](forge_gt-audit-2.md): one audit-1
finding incomplete (7), one whose fix introduced a regression (9), and
fourteen new findings (N1..N14). This file says what was done about each.
The tree also changed for the owner's feedback while this was in progress;
that is listed separately at the end.

Status words as in remediation-1: **fixed** (code changed, with a test that
fails without it), **fixed (test)**, **fixed (docs)**, **accepted**.

## Per finding

| # | sev | status | what was done | where to look |
|---|---|---|---|---|
| 9 → N1 | HIGH | fixed | The only car is never for sale. With one car in the garage the detail row reads YOUR ONLY CAR and Y is refused. (The alternative — allow it when what is left buys the cheapest car — leaves a rule the player cannot see; "never" is one sentence.) | `menu.asm` `garage_sell`, `mn_car_count`, `garage_detail`; `test_the_only_car_is_not_for_sale` — the auditor's pad-only scenario (cheapest car, two parts, sell), then a second car makes the first saleable |
| N14 | LOW | fixed | A sale asks twice: the first Y arms it (the detail row reads SURE? Y: with the price), a second Y sells, any other press takes it back. The parts still go with the car; the design record says so. | `menu.asm` `US_MARM`; `test_the_garage_fills_says_so_sells_and_the_choice_is_saved` |
| 7 → N3 | MEDIUM | fixed | (a) A newly counted running order becomes the place on the badge only when twelve counts in a row agree (`FGT_PLACE_HOLD`): two cars level no longer swap it every round of the one-car-a-tick measure. (b) The badge stays on screen through a change — the cell holds the last place's tiles until the patch lands, whole, in one VBlank. | `fgt_race.asm` `fgtr_rules`; `fgt_hud.asm` `fgth_badge`; `test_the_badge_is_the_running_order_measured_along_the_circuit`: the order is now the test's own from positions alone (each car's nearest point of the line FOLLOWED from the grid — not the engine's lap and waypoint), and it asserts the badge is never off screen and never changes more than four times in a second |
| N2 | MEDIUM | fixed, and measured | The costliest frame was a rescue's: the map streamer's first fetch after the camera jumps (52 lines against 0 or 1) on top of the cars' dearest redraw (83 against 55). The streamer now waits two frames after a rescue (`FGT_STREAM_HOLD`). The auditor's scenario, the rescue moved onto every tick phase: worst frame in the forty after it 239 of 262 lines on NTSC (was 252), 289 of 312 on PAL (was 297); none dropped. Separately, keeping the full grid in the PAL probe had put the start at 299 of 312, over the test's own bar: on a two-tick frame the HUD sprites that only follow the picture now keep last frame's state — 295. | `scenes/race.asm` `tick`; `fgt_hud.asm` `fgth_tick`; `tools/fgt/rescue_load.py`; design §5, §8. (Corrected after audit-3 A5: this row named `test_forge_gt_region.py`, which at that commit had no rescue in it — the PAL start is what it measured. It has one now: see remediation-3.) |
| N4 | LOW | fixed | The music has a level of its own. It is the screen's brightness only while a scene change is in progress; a menu page that reloads its backdrop no longer moves it. | `main.asm` `fgt_music_tick`; `test_the_music_fades_out_with_the_screen_and_is_never_cut` (the level held through HOME → TUNE SHOP) |
| N5 | LOW | fixed | Every change of song fades the old one first: the menu's song after RESULTS and the flag's sting now go through the same "waiting song" path as the race's (eight frames down, then the load). | `menu.asm` `results_ok`; `fgt_snd.asm`; `test_a_podium_pays…` (the fade on CONTINUE) and `check_race` (the fade at the flag, both whole-race tests) |
| N6 | LOW | fixed (docs) | The composited floor test reads its colours from CGRAM; the two sentences that said "the palette file" are corrected (design §6; remediation-1 row 11). What pins CGRAM to the files is `test_floor_palette_and_tiles_reach_the_ppu`. | — |
| N7 | LOW | fixed | Remediation-1 row 19 points at the pause test; the VBlank measurement is a tool in the tree with its build steps in its docstring. | `tools/fgt/vblank_probe.py` |
| N8 | MEDIUM | fixed (test) | Each car's sliding grip is compared with ITS OWN grip level from the catalogue, to half a level, by a measure that does not depend on where in a speed band the car is (path turn × the band's centre speed). The docstring no longer says suspension leaves grip alone: the suspension parts carry a grip level each. | `test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose` |
| N9, N13 | LOW | fixed (test) | The whole-race tests assert, on every frame, that the effects' OAM block is in front of the cars' and that not one OPAQUE pixel lies in a sliver the PPU drops on an over-full line (the dropped sprites worked out by the PPU's rule, their rows read from VRAM). The count's frequency bar is gone; "never over 42" stays as a structural bound. | `fgt_drive.dropped_sprite_pixels`; `check_race` |
| N10 | LOW | fixed (docs) | §8 now says what a long rescue looks like (about half the floor wrong for most of a second) and gives the bound with the streamer's two-frame wait in it. No blanking was added. | design §8 |
| N11 | LOW | fixed (test) / for the owner | The turntable test walks GARAGE (two models), DEALER and TUNE SHOP, and a slot that does not hold its frame is excused only while that frame's upload is staged. That every car has one length on the turntable is the car library's footprint (all eight models share it); it is for the owner to look at. | `test_the_turntable_turns_through_every_stored_angle_inside_its_frame` |
| N12 | LOW | fixed | The retired cup name is out of the test file. | — |

## Changed in the same period for the owner's feedback

1. **A song for each circuit.** Two new race songs (`race_e`, `race_f`),
   appended so no id moves, and `fgt_track_song` replaces "circuit number
   modulo four". `test_every_screen_and_every_circuit_plays_its_own_song`
   reads the audio CPU's memory for the song data the export holds; it found
   a second place (the race scene's backstop) still using the old rule.
2. **The lead, twice.** First rounder and about 2 dB lower (three `_round`
   samples); then, after a measurement of how a reference soundtrack of the
   period shapes the front of its lead, a soft onset baked into those
   samples and a later, slower vibrato. Technique only: no note, pattern or
   sample data of the reference is in the tree, and its name is not either.
   Nobody but the owner has listened to any of it.
3. Alternates the owner has been sent and has NOT yet chosen between are
   not in the tree: two front-end songs with their busy accompaniment
   figure halved, and the four older race songs with the new lead.

## State

ROM md5, test counts and gate results are in the validation audit's brief;
they are re-run there. Known and accepted, as design §8 lists: the sliver
limit is exceeded in dense packs (with nothing visible lost in the races
measured), PAL's frame margin is 17 lines, the showroom car is small for its
room, the place badge follows a pass late, one save copy.
