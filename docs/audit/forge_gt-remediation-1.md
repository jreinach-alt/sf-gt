# forge_gt — remediation of audit-1

Source of findings: [`forge_gt-audit-1.md`](forge_gt-audit-1.md) (29
findings). This file says what was done about each one, and what else changed
in the tree after the audit — the owner gave feedback while the remediation
was in progress, and that work is listed separately below so audit-2 can
tell the two apart.

Status words: **fixed** (code changed, with a test that fails without it),
**fixed (docs)**, **measured** (an unknown turned into a number),
**accepted** (stays as it is; the design record's §8 says so), **deferred**.

## Per finding

| # | sev | status | what was done | where to look |
|---|---|---|---|---|
| 1 | HIGH | fixed | `race::exit` parks every OAM entry. | `scenes/race.asm` `exit`; `test_a_podium_pays…` (`check_race`: no sprite on RESULTS) |
| 2 | HIGH | fixed | Each car starts with the line's LAST waypoint as the one behind it, so the first target of every grid slot is ahead. | `fgt_race.asm` `fgtr_arm`; `test_no_rival_turns_round_at_the_start` (all six circuits) |
| 3 | HIGH | fixed | The NMI stub sets the direct page to 0 round the kit's NMI core and restores the interrupted code's. Done in the game's own stub, not in the kit's core, so no other rail's image moves. | `main.asm` `fgt_nmi`; `test_start_pressed_while_the_title_song_loads_gives_the_same_menu` |
| 4 | HIGH | fixed | The pose is asked for again after the perspective is armed; the scene primes eight frames of cars, HUD and text uploads behind the blank before the fade-in. (22: the text map is flushed at every scene's enter.) | `scenes/race.asm` `enter`; `test_the_race_fades_in_on_the_grid_it_will_start_from` |
| 5 | HIGH | fixed (docs) | The note no longer quotes the word; `make cleanroom` is clean. | `docs/fgt/dx_paper_cuts_lead.md` |
| 6 | MEDIUM | fixed | Surface codes above WALL (5 start line, 6 painted run-off) are folded to ROAD in `fgtr_surface`; the test's expectation is the art bible's, not the mirror's. | `test_the_start_line_and_painted_run_off_drive_as_road` |
| 7 | MEDIUM | fixed | The badge ranks by lap, waypoint, then distance past the waypoint along the line (one car measured a tick); level counts as ahead. Residual: it can lag a pass by about six ticks (stated in the design record). | `fgtr_prog`, `fgtr_rules`; `test_the_badge_is_the_running_order_measured_along_the_circuit` |
| 8 | MEDIUM | fixed | The shop page guards the no-car case; the uninitialised-read walk now visits every page before a car is owned. The design record calls it a path test. | `menu.asm` `shop_has`; `test_the_tune_shop_without_a_car_shows_nothing_fitted`, `test_no_uninitialised_memory_is_read_on_this_walk_through_every_page` |
| 9 | MEDIUM | fixed | Y sells the car shown (60 % of its price); a refused purchase says why (GARAGE FULL / NOT ENOUGH CR). | `menu.asm` `garage_sell`; `test_the_garage_fills_says_so_sells_and_the_choice_is_saved`, `test_selling_the_only_car_leaves_a_career_that_still_works` |
| 10 | MEDIUM | fixed | A car moving for two seconds without reaching a waypoint searches 24 waypoints ahead, 96 texels wide, on its turn; after ten seconds it is rescued to the line. No banner was added (the WRONG WAY banner and the rescue cover the cases found). | `fgtr_track`; `test_a_car_that_cuts_the_line_is_found_again_and_one_that_skips_too_far_is_brought_back` |
| 11 | MEDIUM | fixed | Floor palette and tiles compared at their destination with the files. (Corrected after audit-2 N6: this row used to add that the composited floor test takes its palette from the file. It does not — it still reads CGRAM; the destination test is what pins CGRAM to the files.) | `test_floor_palette_and_tiles_reach_the_ppu` |
| 12 | MEDIUM | fixed | The floor texel under the player's car is asserted to be the car's world position. | `test_the_floor_under_the_players_car_is_the_ground_the_car_stands_on` |
| 13 | MEDIUM | fixed | Each rival's drawn frame angle is asserted against heading, camera heading and bearing. | `test_each_rival_is_drawn_from_the_angle_it_is_seen_at` |
| 14 | MEDIUM | fixed in part, limit stated | Effects cut from eight sprites to four and moved IN FRONT of the cars in OAM, so a crowded line loses a puff of smoke first (the drop order is shown on the emulator). The limit is still exceeded: 38 slivers on 9 of 6,794 frames of the scripted podium race (five cars on two scanlines). The design record now says so and the whole-race tests assert that bound, not "never". | `fgt_fx/feature.toml`; design §2.4, §8; `check_race`; `test_past_34_slivers_a_line_the_ppu_drops_the_lowest_numbered_sprite` |
| 15 | MEDIUM | fixed | The cups are ROOKIE CUP, STREET CUP, PRO TROPHY, WORLD GP, GRAND FINAL; the starting purse is 12,000. (The auditor's recollection of the coincidence was not checked against a source; the names were changed regardless.) | `tools/fgt/gen_game_data.py` |
| 16 | LOW | fixed | A car on the brake is not counted as stuck. Found while testing it: a rescue could still carry a car FORWARD (reach is a 40-texel box, and on the grid the seed waypoint is in front of the back rows) — the rescue now steps back along the line until the waypoint is not ahead of the car. And a car square against a flat barrier kept a speed and was never "stuck": a tick that ends on the texel it began on now counts. | `fgtr_rescue`, `fgtr_rescue_now`; `test_holding_the_brake_is_not_being_stuck`, `test_select_puts_the_car_back_on_the_line_and_never_gains_ground`, `test_a_car_pinned_against_a_barrier_is_put_back_on_the_racing_line` |
| 17 | LOW | fixed | The clock holds at its last readable time (9'59"). | `test_the_race_clock_holds_at_its_last_readable_time` |
| 18 | LOW | fixed | Names shortened or re-laid inside the panels; SAVED has its own row. Residual: the detail panel's text rows are on consecutive tile rows and touch (accepted). | `test_menu_text_stays_inside_its_panels`, `test_save_reports_on_its_own_line` |
| 19 | LOW | fixed | The spoke phase runs on the race's tick count, which a pause holds. | `test_pause_freezes_cars_and_clock_and_resumes` (corrected after audit-2 N7: the assertion is in the pause test) |
| 20 | LOW | fixed | B does not leave RESULTS; A makes the one music change. | `menu.asm` `mp_back`; `test_a_podium_pays…` |
| 21 | LOW | fixed | The image upload sends each blob's claimed size. | `fgt_screen.asm` `fgsc_load`, `main.asm` `fgsc_len` |
| 22 | LOW | fixed | With 4. | — |
| 23 | LOW | fixed (docs) | `capability_envelope.md` counts 41 games and names the one 4 MB image; the design record's §5, §6 and §8 were rewritten against the tests that exist. | `docs/fgt/design.md` |
| 24 | LOW | fixed / accepted | Choosing a car saves. One save copy: accepted (§8). | `test_the_garage_fills_says_so_sells_and_the_choice_is_saved` |
| 25 | LOW | measured | A profiling build stamps the beam at the NMI hook's exit: the race's VBlank work ends by line 254 of 225..261, over 2,400 frames each of three events with a rescue every 400. The palette animation now writes only on change. | `main.asm` (`FGT_PROFILE`), `tools/fgt/vblank_probe.py` (added after audit-2 N7: the measurement had no script in the tree), design §5 |
| 26 | LOW | deferred | Not reproduced. The rescue (which now also catches a car that is not moving at speed) is the backstop. | design §8 |
| 27 | LOW | fixed | The probe keeps the grid. That raised the measured PAL worst case to 303 of 312 lines, over the test's own 95 %; the first tick of a PAL two-tick frame now leaves picture-only work (running order, rev model, camera pose) to the second: 295 lines. | `scenes/race.asm` `tick`; `tests/fgt_region_probe.py` |
| 28 | LOW | deferred, in part | Added since the audit: sell / full garage / save pages, the fade, the arrow, rescue, clock cap, surfaces, music fade. Still absent: whole races beyond event 0, car contact, sand, which song plays where, most effects, the left edge. Listed in design §6. | — |
| 29 | LOW | accepted | Listed in design §8. | — |

## A test aid that was wrong

`rivals_away` moved the five rivals half a world away and left them driving.
The rescue put them back on the racing line beside the car under test within
seconds, where they bumped it — the cornering test had been measuring a car
that was being hit. The aid now parks them (no target speed, so never on the
throttle, so never rescued), and the tuning module uses it instead of its own
copy. The cornering test's tolerance was re-derived for the undisturbed car
(the grip table holds one turn rate per half-texel speed band).

## Changed after the audit for other reasons (owner feedback)

1. **Showroom turntable set.** The menus showed the race's from-above frames
   in rooms drawn from the side, and the cars overhung the bottom panel as
   they turned. New art (`art/fgt/cars/showroom`, a vehicle-artist agent),
   converter and 60 converter tests (`tools/fgt/show_convert.py`,
   `tests/test_fgt_show_convert.py`), a 9-window ROM claim, `fgt_show`
   rewritten for 64 × 32 frames, and the turntable tests re-pointed at the
   artist's strips with an in-frame check at every angle.
2. **Music fade.** The title song was cut when the menu came up. The music's
   volume now follows the screen fade (`main.asm` `fgt_music_tick`), and the
   race's song loads once the menu's is silent.
   `test_the_music_fades_out_with_the_screen_and_is_never_cut`.
3. **Front-end music.** The owner found the title and menu music cosy but
   wanted it harder-charging. A composer agent rewrote `title` (172 bpm, C
   minor), `garage` (132 bpm, G minor) and `results` (145 bpm, C mixolydian)
   in the race songs' sound world: three MML files, the regenerated export
   (36,251 → 37,754 B) and the audio README. No song or effect id changed
   (the enums file is byte-identical); the 28 samples, the six other songs
   and the effects are untouched. The first set is kept, out of the build, in
   `assets/fgt_audio/mml/alt_v1/`. Nobody has LISTENED to the new songs: the
   composer works by measurement, and the owner's ear is the test.
   One thing the composer found that binds any future song: the driver
   applies the game's volume fade once per song tick, so a song whose tick is
   longer than a video frame fades in coarse steps — the first draft of
   `garage` failed the music-fade test for that reason and was re-timed.

## Gates on the remediated tree

`make width-check`, `tick-check`, `time-check`, `cleanroom`, `register`,
`rail-registered`: all pass. Test results and the ROM's md5 are in the
audit-2 brief (they are re-run there, not taken from here).
