# forge_gt — remediation of audit-3

Source: [`forge_gt-audit-3.md`](forge_gt-audit-3.md), the validation of the
second remediation: fifteen of sixteen findings verified, N2 incomplete, and
five new findings (A1..A5; A2 is what was left of N2). This file says what
was done about each, and what else went in at the same time.

| # | sev | status | what was done | where to look |
|---|---|---|---|---|
| A1 | MEDIUM | fixed | The badge follows the counted order through a LEAKY TALLY instead of a run of agreeing counts: a count that differs from the place shown adds its distance from it (two for two places), a count that agrees takes one off, and at twelve the badge takes the count. It cannot starve: an order that is right more often than not always gets there. Audit-3's own instrument (`badge_late.py`, no tolerance, 4,800 frames in and out of the pack): longest stretch the badge differs from the true place 1.7 s on NTSC and 2.3 s on PAL (was 4.3 and 5.3), and only with cars level within a car length — counting cars within 16 texels as level it is never wrong (was wrong for up to 1.5 s); two places out on 4 frames and 0 (was 151 and 227); a clean pass shows in 0.22 s median; 12 and 9 changes, at most 3 in a second. | `fgt_race.asm` `fgtr_rules`; design §3, §8; `test_the_badge_is_the_running_order_measured_along_the_circuit`: "clear" is back to 40 texels, and with NO tolerance it asserts the badge is never two places out for more than 45 frames nor wrong for more than 180 (the starving filter fails both) |
| N2 → A2 | MEDIUM | fixed, measured, tested | After a rescue the map streamer waits two frames (as before) and then comes back at HALF pace — one row and one column a frame — for eight frames, so its dearest fetch no longer lands whole on a cars' redraw that has not settled. Audit-3's sweep, re-run on the fix (`n2_explore.py start 0 100 420`): NTSC 80 presses, worst 240 of 262 lines, none over 95 % (was 259, 17 of 158 over); PAL 54 presses, worst 287 of 312, none over 95 % (was 301, 5 of 110 over); none dropped. The pinned-car case: 213 and 262. And it is in a test now: the region probe presses SELECT in the pack at eight moments after the green on each console and the forty frames after each must stay under 95 % with none dropped. | `scenes/race.asm` `tick` (`FGT_STREAM_EASE`), `fgt_stream.asm` (`US_SMAX`); `tests/fgt_region_probe.py`; `test_the_frames_after_a_rescue_fit_too`; design §5, §8 |
| A3 | LOW | fixed | The corner arrow stays up on its old tiles until the new patch lands; one that is off still comes on only with its own. | `fgt_hud.asm` `fgth_arrow`; `test_the_corner_arrow_stays_up_through_a_change_of_grade` |
| A4 | LOW | fixed (test) | `dropped_sprite_pixels` asserts the three things it does not model are absent: no vertically flipped sprite, none wrapping past the bottom of the frame, no more than 32 on a line. `Session.oam()` decodes the vertical flip. | `tests/fgt_drive.py` |
| A5 | LOW | fixed (docs) | (a) design §8 says which test waits the bound and which waits a fixed forty frames; (b) remediation-2's N2 row no longer points at a test that had no rescue in it; (c) the audio README's "built at the pin": audit-3 reproduced the export byte for byte with a neighbouring compiler build; the pin itself is unverified by any audit, and the composer's four passes all built it from the pinned commit. | — |

## Went in at the same time

1. **The older race songs take the new lead** (the owner: "go ahead and
   have the older songs apply the new lead"). `race_a`..`race_d`: the same
   notes, the lead and its harmony on the soft-front voices; `race_a` and
   `race_b` re-timed to a finer driver tick (same notes, same tempo). The four
   originals are in `assets/fgt_audio/mml/alt_v1/`. No id changes.
2. **A song is silent before the next one loads.** The composer found that
   the driver applies a volume only at its next song tick, so a song with a
   long tick was cut part-way down the fade: `race_b` at 46 % at the flag,
   three others at 32 %. The game now holds the level at nought for two
   frames before it loads the waiting song.
   `test_every_circuits_song_fades_right_down_before_another_loads` asks for
   a change of song mid-race on each circuit and requires the old one under
   a tenth of its level before the driver stops it.

## Not done

- Blanking or fading the picture across a long rescue (audit-2 N10's other
  option): the record states what is seen.
- A lateness assertion for a single clean pass in the badge test: the
  no-tolerance staleness bounds cover the failure that was found.
- Every car has one length on the turntable (the car library's footprint):
  for the owner.
