# forge_gt — remediation of audit-4

Source: [`forge_gt-audit-4.md`](forge_gt-audit-4.md), a narrow validation
of the third remediation: A3 and A5 verified; a contained regression in the
badge filter (B1); A2 and A4 each left a remainder (B4, B2); and B3, B5..B8.

| # | sev | status | what was done | where to look |
|---|---|---|---|---|
| A1 → B1 | MEDIUM | fixed | Every count that differs from the place shown adds ONE to the badge's tally, however far off it is (the round-3 tally added the distance, so a count flickering between places two apart beat the agreeing counts and the badge hopped 5-3-5-3). Audit-2's `badge_flicker.py`, unedited, the scripted podium race: at most 2 changes in a second, 0 reversals within twelve frames (round 3: 6 and 5). Audit-3's staleness instrument on the same build: longest stretch off the true order 1.75 s (NTSC) and 2.3 s (PAL), only with cars level within a length (0 and 5 frames outside what cars beyond one length allow); never two places out. Both failed shapes are written down in the code so they are not tried again. | `fgt_race.asm` `fgtr_rules`; design §3; `test_the_badge_is_the_running_order_measured_along_the_circuit` now drives audit-3's way — ten seconds of the scripted driver, ten at 55 % of its pace, over and over, so the player lives in the pack — and asserts no change-and-change-back within twelve frames, at most four changes a second, never outside the one-car-length band for more than half a second, never two places out for more than a second |
| A2 → B4 | LOW | fixed, measured, tested | While the streamer eases back in after a rescue: on a frame that ran two race ticks (PAL) it does not run at all; and the particles and the HUD sprites that only follow the picture hold still for those frames on either console. PINE RIDGE, audit-4's worst circuit, presses every tenth frame from 170 to 400 after the green: NTSC worst 235 of 262 lines (was 247), PAL 269 of 312 (was 298); none dropped. The first event's sweep on this build is in the design record's §5 row. The region probe now presses on both circuits, including the presses audit-4 found dearest. | `scenes/race.asm` `tick`; `fgt_hud.asm` `fgth_tick`; `tests/fgt_region_probe.py` `RESCUE_PRESSES`; design §5, §8 |
| B5 | LOW | fixed | The streamer's wait and ease are armed only when neither is already counting, so SELECT pressed again and again no longer keeps the floor stale. | `scenes/race.asm` `tick` |
| A4 → B2 | LOW | fixed (test) | The wrap assertion is asked of all of OAM (a sprite that wraps past line 255 with a column on the picture), not of the sprites already on the picture. | `tests/fgt_drive.py` `dropped_sprite_pixels` |
| B3 | MEDIUM | fixed | The CGRAM address in the PPU-rule test is derived from the turntable's palette claim instead of written as a literal; `make map-check` is clean. The gates run on this tree from here on are the ones the Makefile's `gates` target runs, read from the Makefile and not from the last brief. | `tests/test_forge_gt_race_rules.py`; the final `make gates` run |
| B6 | LOW | fixed (docs) | The audio README says the fade figures it quotes are from before the two-frame hold, and what the shipping ROM does (every race song at 0 % when the driver stops it). | `assets/fgt_audio/README.md` "Tick length and fades" |
| B7 | LOW | accepted, stated | Design §8 gives the sprite-limit figures for two cars, says the whole-race tests assert the property for the car they drive, and that the count is an upper bound. One captured frame of the MERIDIAN GT's race was looked at (the car looks whole); nobody has looked for the flicker in play. | design §8 |
| B8 | LOW | fixed | The region module's runtime note; `drive_leg`'s docstring (N / 2 + 8 given against N / 2 + 6 owed); the lateness tool no longer rounds gaps before its no-tolerance row, and the record quotes the exact figures; the PAL "median" is no longer quoted; the kernel's cost is given as the profiling stamps have it (66–75 lines a tick). | — |

## State

`make gates` (every gate the kit has, every rail's image, and the whole
test suite) is the last step on this tree; its summary is in the commit that
follows this file. Four independent audits have now each found something
real; this round's fixes have not been through a fifth. The findings were of
shrinking size (a soft-locked career; a starving badge; a hopping badge),
and what is open is in design §8.
