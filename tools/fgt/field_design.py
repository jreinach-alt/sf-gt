#!/usr/bin/env python3
"""field_design.py — the events' fields, designed from the baked lines and
the measured laps of the cars a player brings (phase 2).

    python3 tools/fgt/field_design.py                 # every field as it stands, predicted
    python3 tools/fgt/field_design.py --design [--only 0,5]   # NORMAL fields
    python3 tools/fgt/field_design.py --design --hard         # HARD fields
    python3 tools/fgt/field_design.py --rules         # each event's targets and their inputs

A rival FOLLOWS a line baked by the build (tools/fgt/lines_bake.py) and its
lap alone is exact arithmetic (tools/fgt/lines_model.py, from the ROM's own
bytes), so a field is DESIGNED here, not estimated. What is not exact is the
player: its laps are MEASURED, solo, by each scripted driver of the bracket
(tools/fgt/solo_laps.py -> solo_laps.json, a lap a function of the car's
five levels), for the cars the owner's rules name — each made from the
catalogue by tools/fgt/builds.py, so a catalogue change changes them.

THE OWNER'S RULES (phase 2; docs/fgt/design.md §1.2 "The fields"), with the
best of the bracket (sweep, late, late3, brake) as "a good driver":

  NORMAL
  * the event's class car at its CEILING wins: the pole car laps at least
    CEIL_WIN (over the race) slower than its best lap;
  * a REACH car (any car of the class or below with its best two parts)
    wins only narrowly: the pole car no more than REACH_WIN (over the race)
    slower than the quickest of them;
  * the STOCK class car with the careful (sweep) driver makes the podium:
    the pole car at least LEAD_MIN a lap quicker than it (it does not win —
    the leader's pace margin, rule 5), and cars 1..4 all slower than it;
  * passes: cars 1..4 at TARGETS of the sweep's stock lap, so that car 1
    starts behind a car about 2.5 % slower than itself, and car 3 likewise
    (a rival passes another it is held up by and is 1.56 % quicker than:
    fgt_lines.asm fgtl_asks) — the grid is no longer the pace order;
  * NEON HARBOR (ALL_OUT_TRACKS): no REACH car wins: the pole car
    ALLOUT_WIN behind at the flag (its own start cost in); the class car at
    its ceiling still wins.

  HARD (no catch-up; designed against HARD's earnings model, builds.py)
  * the PLAUSIBLE build (what the credits a HARD career plausibly has buy)
    wins: the pole car HARD_WIN (over the race) slower than its best lap;
  * on the first three events the PURSE's build does not: the pole car
    HARD_PURSE_LEAD a lap quicker than it;
  * cars 1..4 at HARD_TARGETS: four of the five quicker than the stock
    car's sweep lap (the stock car is off the podium), with the same
    overlaps for passing.

Rivals are held to their car's ceilings, the player's (menu.asm): a rival's
levels are stock + its tune step, clamped there (rival_levels).

INT8 (the owner: "make them varied", a "long tail with gaps"): the pole car
is kept (LEADERS); cars 1..4 are searched for together (design: no two of
the five share a (model, tune), TUNE_SPREAD tunes and MODEL_SPREAD models,
models one class either side of the class car's; in pace order behind the
leader each TAIL_GAP a lap and TAIL_FINISH over the race behind the one
ahead, the gaps growing; on NORMAL the nearest STOCK_GAIN s over the race
slower than the stock car's sweep lap, every one at most PASSABLE_ALLOUT of
its top speed). `tail` / `tail_check` state and check it; KEPT names the
fields kept as int7 had them, and why.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import builds as B  # noqa: E402
import gen_game_data as C  # noqa: E402
import lines_model as LM  # noqa: E402

CLASS_CAR = B.CLASS_CAR
LINE_BY_CAR = [0, 2, 2, 1, 0, 0]       # lines_bake.py (asserted below)
BRACKET = ("sweep", "late", "late3", "brake")
LAPS_JSON = ROOT / "tools" / "fgt" / "solo_laps.json"

CEIL_WIN = 1.5           # s at the flag: the ceiling car ahead of the pole car by this at least
REACH_WIN = 2.5          # s at the flag: a reach car ahead of the pole car by no more
# What a race costs the player against its solo laps, s: from the back of
# the grid (a career's first race; field_sweep's races) through the five
# rivals, a standing lap against the pole car's own. MEASURED per event from
# whole races of the ceiling, plus-two and plausible builds (the record,
# §4): the pole car's lap times the laps, less the player's solo laps, less
# the margin at the flag. START_COST_DEFAULT where none was measured.
START_COST = {
    # NORMAL: the class car at its ceiling, by its quickest driver (int8: ROOKIE
    # CUP 3 re-measured on the Lantern Step floor — the SPARRA RS at its ceiling
    # 2nd by 0.27 s to a 46.87 pole car: 3 x (46.87 - 45.03) + 0.27; PRO TROPHY
    # 2, the MERIDIAN GT at its ceiling 2nd by 1.00 s to a 37.17 one: 4.7; HARD
    # PRO TROPHY 2, the plausible MERIDIAN GT 2nd by 0.3 s to the 39.72 AEGIR LM: 8.8;
    # (int14, the int13 audit-2's LOW: the margin 0.55 s against CEIL_WIN's 1.5)
    # GRAND FINAL re-measured on int12's floor and field: the AEGIR LM at its
    # ceiling (late) won by 0.55 s against a 59.73 pole car: 6 x (59.73 - 58.88) - 0.55)
    (0, False): 5.0, (1, False): 3.0, (2, False): 5.8, (3, False): 2.5, (4, False): 3.2,
    # (new tracks: PRO TROPHY 1's 4.2 was SUNSET BAY's revisit's. On RUNWAY 27
    # the field was designed at START_COST_DEFAULT and then raced: the MERIDIAN
    # GT at its ceiling (late) won by 4.58 s against the 48.03 pole car —
    # 5 x (48.03 - 46.97) - 4.58 = 0.7 s, the cheapest start of any event (the
    # corridor is 128 texels of open concrete: nobody is held up). The default
    # is kept: with 0.7 the window opens downward to 47.41 and the pole car in
    # it, 48.02, does not move — docs/fgt/design.md "new tracks, phase 1")
    (5, False): 2.5, (11, False): 4.55,
    # HARD: the earnings model's build, by its quickest driver
    # (int10, the gearing's rows: HARD ROOKIE CUP 1, the plausible SPARRA RS 2nd by 0.85 s
    # to a 50.20 pole car: 2 x (50.20 - 47.53) + 0.85; ROOKIE CUP 2, 2nd by 0.72 s to
    # 66.68: 2 x (66.68 - 64.80) + 0.72; (int21) WORLD GP 1 on RED MESA's revisit
    # floor, re-measured: the plausible NOVALUX S (late) won by 3.98 s against the
    # revisits' 36.28 pole car (5 x (36.28 - 34.78) - 3.98 = 3.5, not 5.4), and
    # the stock car was 2nd — only two rivals had room under its sweep lap.
    # Raced with the pole car quicker (the HARD rubber band eases a leader the
    # plausible build has not caught yet, so the cost falls with it): 3.5 ->
    # pole 35.88, won by 3.75, the stock car 3rd (car 4 at -0.7 % 0.18 s
    # behind it); 2.0 -> 35.48, won by 1.70, stock 3rd; 2.5 -> 35.65, won by
    # 2.90 (1.45 s of cost), the stock car 4th — the one that keeps both rows)
    (0, True): 6.2, (1, True): 4.5, (2, True): 2.2, (3, True): 2.8, (4, True): 6.5,
    (5, True): 2.6, (11, True): 2.6,
    # (new tracks, phase 2: events 6..10 race new circuits — the revisits'
    # measured costs went with them; START_COST_DEFAULT until theirs are measured)
}
# ...and a reach car's (the class car's two-part build, or NEON HARBOR's
# quickest reach car), by its quickest driver (int14: the GRAND FINAL's,
# the AEGIR LM with QUALI MAP and VENTURI FLOOR (late), 2nd by 0.25 s to the
# same 59.73 pole car: 6 x (59.73 - 59.05) + 0.25)
REACH_COST = {0: 0.4, 1: 0.0, 2: 1.0, 3: 1.4, 4: 1.2, 5: 0.2,
              11: 4.33}                # (new tracks: events 6..10 — not measured: the default)
START_COST_DEFAULT = 3.5


def start_cost(e: int, hard: bool = False) -> float:
    return START_COST.get((e, hard), START_COST.get((e, not hard), START_COST_DEFAULT))
LEAD_MIN = 0.008         # the pole car this much quicker a lap than the stock car's sweep lap, at least
# cars 1..4 (back of the grid -> second) against the stock car's sweep lap:
# + slower. Car 1 starts behind car 2, about 2.4 % slower than itself, and
# car 3 behind car 4 likewise: each is held up and passes (rule 5). All four
# slower than the stock car's careful lap, so that car is second at worst
# behind the pole car (rule 1's podium).
TARGETS = (0.040, 0.065, 0.010, 0.035)
SPACE = 0.012            # cars on the grid next to each other at least this far apart a lap
PASSABLE = 0.97          # of the stock car's top speed, at most (int8: cars 3 and 4 on FLAT_TRACKS)
FLAT_TRACKS = (3, 4)          # RED MESA, SAKURA RING: the pair rule's flat-out circuits (int6's measure; new tracks: their revisits, layouts 9 and 10, are gone)
PASSABLE_ALLOUT = 1.06   # ...on an ALL-OUT circuit, where every driver uses all of it (int8: everywhere)
ALLOUT_WIN = 0.5        # NEON HARBOR: every reach car behind the pole car at the flag by this

# (int6, the int5 audit-1 D2) ON A FLAT-OUT CIRCUIT the passes rule 5 designs
# for happen only where the two cars differ in TOP SPEED: where both are flat
# out on FLAT_OUT of the stations or more (SAKURA RING, RED MESA) a quicker
# car's lap lives in the few bends, where no window opens, and the kernel
# asks a car ahead to let it by only when it is 1.56 % quicker at the same
# places (fgt_lines.asm fgtl_asks). Measured on SAKURA RING (the record,
# int5): pairs at +1.8 % top speed or more pass, those at +1.2 % or less
# never do. So each held-up pair's passer (car 1 behind car 2, car 3 behind
# car 4) has at least PAIR_TOP of the held car's top speed (AITOP), on
# NORMAL and HARD, wherever both cars of the pair are flat out on FLAT_OUT
# of the stations.
PAIR_TOP = 1.02
FLAT_OUT = 0.80
PAIRS = ((1, 2), (3, 4))   # (passer, the car it starts behind)

HARD_WIN = 1.5           # s at the flag: the plausible build ahead of the pole car by this at least
HARD_PURSE_LEAD = 0.015  # the first three events: the pole car this much quicker a lap than the purse's build
# HARD cars 1..4 against the stock car's sweep lap: three of them quicker
# than it (with the pole car four), car 1 held up by car 2 and car 3 by car 4
HARD_TARGETS = (-0.005, 0.020, -0.030, -0.010)
HARD_TUNES = 6           # a HARD rival's tune step 0..5 (held at the car's ceilings)

# --- int8: varied fields with a long tail -------------------------------------
# The owner, after play-testing ROOKIE CUP 2/3 and STREET CUP 1: "Having that
# top car race out ahead ... is good, I can't catch up to that guy in the
# first car with the initial wallet. I'm concerned that the cars behind it
# all seem to be piled up and there isn't the long tail with gaps between the
# cars in conjunction with a variance in performance and tuning that I'd
# expect to see. Are they all the same car with the same features? If so,
# fix that, make them varied." (They were: NORMAL ROOKIE CUP 2 ran three
# stock PICO 13s and two SPARRA RSs; the cars behind the leader sat 0.2-0.6 s
# a lap apart in the middle of the order.)
#
# THE LEADER is kept exactly (LEADERS: car 5 of every field as int7 had it).
# THE OTHER FOUR, in pace order behind it — car 3, car 4, car 1, car 2 (car 1
# still starts behind car 2 and car 3 behind car 4, and passes: rule 5) —
#   * VARIETY: no two of the five share a (model, tune); at least TUNE_SPREAD
#     tune steps and MODEL_SPREAD models among the five; models of the event
#     class car's class or one either side (CLASS_SPAN: the cars "legal and
#     sensible" for the event);
#   * THE TAIL: each car at least TAIL_GAP a lap slower than the one ahead of
#     it in pace order, and each gap at least the one before it (the gaps
#     grow down the order) — at TAIL_TARGETS of the stock car's sweep lap on
#     NORMAL (all four slower than it: the stock car is 2nd) and
#     HARD_TAIL_TARGETS on HARD (two quicker than it, with the leader three:
#     the stock car off the podium);
#   * over a whole race, the same: each car's predicted finish (lines_model,
#     from rest, alone) at least TAIL_FINISH behind the one ahead, the gaps
#     growing (tail_check).
# The owner's targets come first (the class car at its ceiling wins, the
# stock car 2nd on NORMAL, no reach car wins NEON HARBOR, HARD's career and
# purse rules, the flat-out pair rule); the tail fits around them.
LEADERS = {
    (0, False): (4, 0, 15), (1, False): (1, 2, 14), (2, False): (2, 2, 14), (3, False): (6, 2, 25),
    (4, False): (6, 0, 15), (5, False): (5, 1, 21), (6, False): (3, 2, 30), (7, False): (6, 2, 29),
    (8, False): (7, 1, 29), (9, False): (7, 1, 10), (10, False): (7, 1, 0), (11, False): (6, 2, 29),
    (0, True): (2, 0, 10), (1, True): (1, 2, 10), (2, True): (4, 1, 10), (3, True): (4, 1, 28),
    (4, True): (3, 4, 3), (5, True): (5, 2, 20), (6, True): (2, 3, 28), (7, True): (7, 0, 12),
    (8, True): (7, 0, 30), (9, True): (6, 2, 23), (10, True): (7, 0, 21), (11, True): (6, 2, 28),
}
# (int10) Two leaders changed, by the owner's HARD rule (the career build
# wins): on the gearing's rows HARD ROOKIE CUP 1's HALCYON C t0 SHARP (50.20)
# beat the plausible SPARRA RS (late3) by 0.85 s and HARD ROOKIE CUP 2's
# SPARRA RS t2 BRAKER (66.68) beat its plausible build by 0.72 s. Each keeps
# its car and tune with a slower driver, VETERAN (51.17, 67.47 s): the purse
# (2nd by 2.9 s and 3rd by 7.8 s against the old leaders) still does not win.
# ...the int7 leader each replaced (the test holds every other leader to int7's)
# (int12) And a third: GRAND CIRCUIT without its surface patches (int12)
# put the plausible AEGIR LM at its ceiling at 58.88 a lap (late) against
# HARD GRAND FINAL's NOVALUX S t2 MANIAC 58.95 (KEPT, int7's field): raced,
# the plausible build 3rd, the leader +5.5 s. The same car and tune with a
# slower driver, DEMON (60.00, inside the window 59.56..60.34).
# (int13) ...and slower again, STORM (60.80, over the window: the test's
# RULE_EXCEPTIONS): with DEMON the ceiling car's late3 sat behind the pole car
# from lap 3 and finished 2nd (KEPT's (11, True) entry has the races).
# (revisits) And the GRAND FINAL's NORMAL leader on GRAND CIRCUIT reversed:
# the window's pole car (NOVALUX S t3 MANIAC, 58.83 in 58.73..58.91) held the
# ceiling car (late, 57.72 alone) off from the back and it was 2nd by 0.28 s
# — int14's finding on the first visit's floor again (rule 1 first). The
# owner's car and tune with DEMON (60.13 a lap): the reach car's narrow-win
# rule gives way to the ceiling car's win (LEADER_BY_RACE: the race decides,
# not the window). The record §7 "revisits" has the races.
# (int22, the int21 audit-1 L-3) And NORMAL WORLD GP 2's on PINE RIDGE's
# revisit: its AEGIR LM t1 STAR (51.97 a lap; the window empty, 51.84 ..
# 51.76) left the stock AEGIR LM (sweep) 2nd by only 0.20 s at the flag — a
# player 0.04 s a lap better than the script won it stock. The same car and
# tune with ACE (51.62), cars 1..4 the designer's around it: raced, the stock
# car 2nd by a sturdier margin and the ceiling car still 1st (the record §7
# "int22" 2; LEADER_BY_RACE: the race decides, not the empty window).
# (int22) ...and NORMAL ROOKIE CUP 2's: with the rivals going round a stopped
# player's car (the int21 audit-1 A1-1) the rubber band's recovery test —
# the PICO 13 at its ceiling (sweep), one 4.1 s mistake on lap 1 — lost by
# 0.35 s behind the SPARRA RS t2 BRAKER (66.68 a lap; won by 1.22 at int21,
# and clean only by 0.27): the race turned on how the scripted driver got
# by a rival that had gone round it, a knife's edge. The same car and tune
# with SMOOTH (67.07; the window empty, 66.92 .. 66.03), cars 1..4 the
# designer's unchanged: raced, the mistake race won by 1.40, clean by 2.38,
# the stock car 2nd with the leader +2.00 (the record §7 "int22" 5).
LEADER_CHANGES = {(0, True): (2, 0, 19), (1, True): (1, 2, 5), (11, True): (6, 2, 30),
                  (11, False): (6, 2, 30), (1, False): (1, 2, 5)}
# (new tracks, phase 2: (10, False) — WORLD GP 2 on PINE RIDGE's revisit — went with it)
LEADER_BY_RACE = {(11, False), (1, False)}
# (new tracks, phase 2) the layouts whose events pick their OWN pole car where
# LEADERS' entry does not fit the window: the four circuits wired in phase 2.
# (RUNWAY 27's two fields were designed in phase 1 under the kept-leader rule
# — the window's car of the old leader's model and tune — and raced; they
# stand as they are.)
OWN_POLE = (7, 8, 9, 10)
PACE_CARS = (3, 4, 1, 2)        # the grid's cars 1..4 in their designed pace order
# ...but where the designed passes do not happen the grid is the pace order
# (car 4, car 3, car 2, car 1) and nobody is designed to pass: on SAKURA RING
# (NO_PASS: the INSIDE and MIDDLE lines are never 15 texels apart for 20
# cells; parked, the first int8 ROOKIE CUP 3's car 3 — 2.0 % a lap and 2.6 %
# of top speed the quicker — sat behind car 4 all three laps, 0.1 s apart at
# the flag, and PRO TROPHY 2's car 1 — 3.0 % the quicker — behind car 2 all
# four, 0.2 s apart), and on NORMAL ROOKIE CUP 2 and STREET CUP 1
# (NO_PASS_EVENTS: parked, car 3, 2.1 % and 2.0 % a lap the quicker, sat
# behind car 4 to the flag, 0.5 s and 0.1 s apart); (int10) and NORMAL WORLD
# GP 1 (RED MESA, the dry wash on dirt: parked, car 1 — designed 40.85 a lap,
# 4.3 % the quicker — sat behind car 2 all five laps and finished 0.3 s behind
# it, its laps 42.80 against car 2's 42.53)
NO_PASS = (4, 9, 10)     # SAKURA RING (new tracks: its revisit, layout 10, is gone);
# (phase 3a) GREYWALL DAM (9) and SEVEN ARCHES (10): little room to pass (a
# causeway between water, a cobbled town between walls), so the grid is the
# pace order and nobody is DESIGNED to pass — the races are decided by pace
# and mistakes, not by a quicker rival stuck behind a slower one
# (new tracks: NORMAL PRO TROPHY 1 on RUNWAY 27 — raced whole twice with the
# pair field [(2, 3, 3, 27), (4, 2, 0, 11), (5, 1, 5, 24), (6, 0, 2, 17), (5, 2,
# 7, 29)], the player 2nd and 1st: car 3, 2.5 % a lap the quicker alone
# (53.70 against 55.03), crossed the line 0.25 s behind car 4 on every lap of
# both races, lapping 55.03; MIDDLE and INSIDE are 15 texels apart for 20
# cells on 12 % of this lap. Parked, it is past by the first line. HARD's
# pairs both passed)
# (phase 2: (9, False) was WORLD GP 1 on RED MESA's revisit — gone with it)
NO_PASS_EVENTS = ((1, False), (3, False), (6, False))


def no_pass(track: int, e=None, hard: bool = False) -> bool:
    return track in NO_PASS or (e, hard) in NO_PASS_EVENTS


def pace_cars(track: int, e=None, hard: bool = False) -> tuple:
    """the grid's cars 1..4 in their designed pace order."""
    return (4, 3, 2, 1) if no_pass(track, e, hard) else PACE_CARS


def pairs_for(track: int, e=None, hard: bool = False) -> tuple:
    """the designed passing pairs (passer, the car it starts behind)."""
    return () if no_pass(track, e, hard) else PAIRS


TAIL_TARGETS = (0.010, 0.035, 0.065, 0.100)
HARD_TAIL_TARGETS = (-0.045, -0.020, 0.010, 0.045)
TAIL_GAP = 0.020                # a lap, at least, between neighbours in pace order behind the leader
# NORMAL: the stock car (sweep) passes the nearest of the four from the back
# of the grid: that car at least STOCK_GAIN s slower over the race (a short
# race moves the targets out: ROOKIE CUP 1, two laps, the stock car finished
# 0.12 s behind a car 3.0 % slower a lap in the first int8 design)
STOCK_GAIN = 2.5
# (int10) ...more where the race measured it: STREET CUP 2's first int10 field
# put car 3 2.0 % a lap over the stock car's sweep lap, just 2.5 s over the
# race, and the stock car (sweep) finished 3rd, 1.3 s behind it — its laps in
# the field 43.85 / 44.33 against 43.13 alone (traffic on RED MESA's dirt); at
# 4.0 s (car 3 +3.1 %) 3rd again, 0.77 s behind it: its laps from the back
# 48.30 / 44.83 / 44.08 against car 3's 47.33 / 44.83 / 44.67
# (phase 3a) PRO TROPHY 2 on SEVEN ARCHES, gridded in pace order (NO_PASS): with
# 2.5 s the stock MERIDIAN GT (the careful driver: passes only on a straight with
# room) finished 4th, 0.12 s behind 3rd and 1.03 s behind 2nd, held up in the
# town's walls (bal/q7b.log); the cobbles leave few places to pass
STOCK_GAIN_AT = {4: 6.0, 7: 6.0}


def stock_gain(e: int) -> float:
    return STOCK_GAIN_AT.get(e, STOCK_GAIN)
# HARD, the first three events: the purse's build on the podium (round 4's
# test: it does not win, but the career goes on) — the second of the four at
# least PURSE_PODIUM s slower over the race than it (int8: HARD ROOKIE CUP
# 3's first tail field put the purse's SPARRA RS 4th, 0.53 s off 3rd)
PURSE_PODIUM = 2.5
# ...and on a FLAT_TRACKS circuit the second and those behind no quicker than
# the purse's top speed (HARD ROOKIE CUP 3: the purse's SPARRA RS sat 0.55 s
# behind a tune-4 SPARRA RS 0.85 s a lap slower but 8 % quicker on the straights).
# NOT ENOUGH on SAKURA RING: with this rule the purse still ran 4th, 0.80 s
# behind a SPARRA RS of its own top speed; only rivals under 97 % of it (and
# then the stock car is on the podium too: the purse and the stock SPARRA RS
# share their top speed) would let it by — the record, §7 "int8": open
TAIL_FINISH = 1.0               # s over the race, at least, between neighbours' predicted finishes
TUNE_SPREAD = 3
MODEL_SPREAD = 3
CLASS_SPAN = 1
BEAM = 60                       # candidates a pace slot the search tries (best first)
# Events whose int7 field is kept: the int8 rules cannot all hold there, and
# the owner's targets come first (the brief: keep the field, record why).
KEPT = {
    # (int21, the re-design asked for the fields that do not string out)
    # ROOKIE CUP 1 NORMAL has no varied field: design() finds none that meets
    # the rules (the reason below), and none with STOCK_GAIN eased to 1.5 s
    (0, False): (
        [(0, 0, 1, 16), (1, 0, 6, 8), (0, 0, 3, 18), (0, 0, 0, 3), (4, 0, 5, 15)],
        "ROOKIE CUP 1 (two laps, the stock PICO 13's 823 top speed): of the cars one class either "
        "side, only three (model, tune) pairs lap more than 2.5 s slower than the stock car over the "
        "race (PICO 13 tune 0, PICO 13 tune 1 and SPARRA RS tune 0, the last two only with LEARNER "
        "or NOVICE); a fourth different pair laps at most +2.7 % (the tune-2 PICO 13 with LEARNER), "
        "faster on the straights than the stock car. The varied field the rules allow put the stock "
        "PICO 13 (sweep) 3rd, 0.12 s behind that car: rule 1's podium first."),
    # (int21) WORLD GP 2 NORMAL is the designer's own again: on PINE RIDGE's
    # revisit floor, with the rubber band on, its varied tail field
    # [(6, 1, 7, 26), (7, 0, 4, 17), (5, 2, 1, 28), (6, 3, 6, 0), (7, 1, 3, 11)]
    # (the leader kept) raced both rows — the AEGIR LM at its ceiling (sweep)
    # 1st, the stock AEGIR LM (sweep) 2nd, the leader +0.20 — where int8's
    # varied field had left the ceiling car 2nd (int7's field was kept for
    # that: the record §7 "int21"). (int22) Its leader's driver ACE since
    # (LEADER_CHANGES), cars 1..4 the designer's round it: the record §7
    # "int22"
    # (new tracks) PRO TROPHY 1 is RUNWAY 27's now: the int7 HARD field kept
    # here for SUNSET BAY's revisit (the plausible build's race there) went
    # with that floor; both of the event's fields are the designer's own
    # (revisits) the GRAND FINAL's two int7/int14 fields were kept here for
    # GRAND CIRCUIT driven the first visit's way; the GRAND FINAL now races
    # it reversed (a different floor, ~1.1 s a lap quicker for the player),
    # so both are the designer's again (balance record §7 "revisits")
    (5, True): (
        [(3, 5, 0, 14), (2, 1, 5, 28), (6, 0, 2, 19), (4, 4, 7, 13), (5, 2, 4, 10)],
        "STREET CUP 3 HARD (int13): int11's field, which keeps the tail rules; the designer's on "
        "int12's GRAND CIRCUIT laps ([(4, 3, 0, 2), (3, 1, 5, 21), (2, 5, 2, 18), (0, 4, 7, 28), "
        "(5, 2, 4, 10)], cars 1..4 further back of the stock car's moved sweep lap) left HARD's "
        "plausible build (the BISON V8 with six parts, late) 2nd, 0.42 s behind the pole car; "
        "int11's field won by 2.6 s on int12's floor: HARD's career rule first."),
}
# Of those, the fields kept because the designer's own lost a target when it
# was raced, not because the int8 rules cannot hold: they keep the tail rules
# (test_every_field_strings_out_behind_its_leader holds them to it).
KEPT_BY_RACE = {(5, True)}

# (int14, the int13 audit-2 A2-2) The lines suite races each event's field
# REVERSED (tests/fgt_lines_cases.py swap: the five paces ranked by a lap
# alone on INSIDE, the quickest dealt to car 1 at the back, each car on its
# grid place's line, the sweep's driver racing) and holds every let-by to
# 8 s and every pair to two passes given up. int12's NORMAL GRAND FINAL
# field put the MERIDIAN GT t3 behind the AEGIR LM t0 there, 2.1 % on the
# asker's line (MIDDLE), and the AEGIR LM lifted 8.8 s on the third ask.
# The kernel's passing is not in lines_model, so the gaps the swap deals
# (swap_gaps) cannot be designed to: raced on six fields, the let-by test
# turned down every gap pattern but one — car 1-2, 2-3, 3-4, 4-5 on the
# asker's line, % — [2.97, 1.44, 2.08, 1.12] (int12: a 527-tick lift),
# [3.01, 3.00, 0.39, 3.96] (a pass given up three times), [3.01, 3.00,
# 0.52, 3.85] and [3.01, 3.00, 1.01, 3.11] (627-tick lifts, cars 1-2),
# [5.08, 1.18, 1.86, 1.31] (499 ticks, 3-4), [5.13, 5.00, -0.02, 5.05]
# (671 ticks, 1-2, at the start) — and passed [5.13, 1.31, 1.98, 0.97] on
# both int14 floors with the window's pole car (DEMON, 60.00). On the
# walled floor that pole car held the ceiling car 2nd (rule 1 broken), so
# KEPT (11, False) gives it STORM (60.80); raced in reverse the field then
# lifts no car over 4.7 s and gives no pass up twice running, but car 3
# (64.77 alone) is still behind car 5 (65.92) at the flag — red, rule 1
# first (the record §7 "int14"). A field to race, not a rule to design to.


def swap_gaps(track: int, five) -> list:
    """The swap's deal of five (model, tune, driver) paces: each car k (1..4)
    against the car it starts behind, k + 1 — how much slower that car is on
    car k's line (a fraction; + it is slower)."""
    order = sorted(five, key=lambda c: (flying(track, *c, 0), c))
    out = []
    for k in range(1, 5):
        ln = LINE_BY_CAR[k]
        a, b = flying(track, *order[k - 1], ln), flying(track, *order[k], ln)
        out.append(b / a - 1)
    return out


def rival_levels(model: int, tune: int) -> list:
    """the five stat levels of a rival: its car's, each tune step one more,
    held at the car's ceilings — the player's own (menu.asm, the event's
    grid; phase 2: before it a rival stopped only at 15)."""
    return [min(c, max(0, v + tune * d))
            for v, d, c in zip(C.CARS[model][6], C.RIVAL_TUNE, C.ceilings(model))]


class Tables:
    """fgt_stats.bin and fgt_game.inc's offsets: fgtr_stats and fgtr_arm's
    driver scaling, in integers."""

    def __init__(self, assets: Path = LM.ASSETS):
        self.stats = (assets / "fgt_stats.bin").read_bytes()
        inc = LM.equates(assets.parent / "fgt" / "fgt_game.inc"
                         if (assets.parent / "fgt" / "fgt_game.inc").exists()
                         else LM.ROOT / "build" / "fgt" / "fgt_game.inc")
        self.off = {k[8:]: v for k, v in inc.items() if k.startswith("FGT_OFF_")}

    def u16(self, at: int) -> int:
        return struct.unpack_from("<H", self.stats, at)[0]

    def car(self, model: int, tune: int, driver: int | None, track: int | None = None) -> dict:
        """a rival's pace: its acceleration row (the 32 words fgtr_stats
        builds from its engine and its own gearbox — a rival has no gearbox
        part — at its tuned levels: gen_game_data.accel_row), its top speed,
        its AISPD and its driver's AITOP."""
        # (new tracks) `track`: the layout it races on — its road's physics
        # profile picks the pace row and scales the pull (None: tarmac; the
        # top speed is no profile's)
        prof = C.track_profile(track)
        acc, top, grip, _brk, _hnd = rival_levels(model, tune)
        accrow, vmax = C.accel_row(model, acc, top, profile=prof)
        accrow = tuple(accrow)
        aispd = min(255, self.u16(self.off["AISPD" + C.profile_key(prof)] + 2 * grip) >> 1)
        aispdd = min(255, self.u16(self.off["AISPDD"] + 2 * grip) >> 1)     # (int9: dirt)
        if driver is None:
            return {"VMAX": vmax, "ACCROW": accrow, "AISPD": aispd, "AISPDD": aispdd, "AITOP": vmax}
        _n, corner, share = C.DRIVERS[driver]
        cb, tb = int(round(corner * 128)), min(255, int(round(share * 256)))
        aispd = min(255, (cb * aispd) >> 7)
        aispdd = min(255, (cb * aispdd) >> 7)
        aitop = ((tb * (vmax & 255)) >> 8) + tb * (vmax >> 8)
        return {"VMAX": vmax, "ACCROW": accrow, "AISPD": aispd, "AISPDD": aispdd, "AITOP": aitop}


_DATA = None
_TAB = None


def data() -> LM.Data:
    global _DATA
    if _DATA is None:
        _DATA = LM.Data()
    return _DATA


def tables() -> Tables:
    global _TAB
    if _TAB is None:
        _TAB = Tables()
    return _TAB


@lru_cache(maxsize=None)
def flying(track: int, model: int, tune: int, driver: int, line: int) -> float:
    """seconds: a rival's flying lap alone on `line` (lines_model)."""
    r = tables().car(model, tune, driver, track)
    laps = LM.predict(data().track(track), r["AISPD"], r["AITOP"], r["ACCROW"], line, laps=2,
                      aispdd=r["AISPDD"])
    return laps[1] / 60.0


@lru_cache(maxsize=None)
def flat_share(track: int, model: int, tune: int, driver: int, line: int) -> float:
    """the share of the lap's stations where a rival alone on `line` is held
    by its top speed (AITOP), not by the line's corner pace (lines_model's
    target)."""
    r = tables().car(model, tune, driver, track)
    tr = data().track(track)
    return sum(tr.target(line, st, r["AISPD"], r["AITOP"], r["AISPDD"]) >= r["AITOP"]
               for st in range(tr.S)) / tr.S


def pair_bound(track: int, passer: tuple, passer_line: int, held: tuple, held_line: int) -> bool:
    """True where PAIR_TOP binds the pair: both cars flat out on FLAT_OUT of
    the stations or more. passer / held: (model, tune, driver)."""
    return (flat_share(track, *passer, passer_line) >= FLAT_OUT
            and flat_share(track, *held, held_line) >= FLAT_OUT)


def pair_ok(track: int, passer: tuple, passer_line: int, held: tuple, held_line: int) -> bool:
    """the flat-out pair rule: the passer has PAIR_TOP of the held car's top
    speed, or the pair is not flat out."""
    if not pair_bound(track, passer, passer_line, held, held_line):
        return True
    return tables().car(*passer)["AITOP"] >= PAIR_TOP * tables().car(*held)["AITOP"]


def pair_breaks(track: int, field, e=None, hard: bool = False) -> list:
    """the field's designed pairs that break the flat-out pair rule:
    [(passer, held, passer AITOP, held AITOP)], cars numbered 1..4."""
    out = []
    for a, b in pairs_for(track, e, hard):
        pa, pb = tuple(field[a - 1][i] for i in (0, 1, 3)), tuple(field[b - 1][i] for i in (0, 1, 3))
        if not pair_ok(track, pa, LINE_BY_CAR[a], pb, LINE_BY_CAR[b]):
            out.append((a, b, tables().car(*pa)["AITOP"], tables().car(*pb)["AITOP"]))
    return out


def load_laps(path: Path = LAPS_JSON) -> dict:
    return json.loads(path.read_text())


def player(laps: dict, track: int, model: int, parts=(), drivers=None):
    """(lap, driver): the quickest of `drivers` in that build on that circuit
    (solo_laps.json); raises KeyError naming what is not measured."""
    circ = C.TRACK_NAMES[track]
    lv = B.key(B.levels(model, parts))
    got = laps["laps"].get(circ, {}).get(lv, {})
    import solo_laps
    drivers = drivers or solo_laps.drivers(circ)
    miss = [d for d in drivers if d not in got]
    if miss:
        raise KeyError(f"{circ} {lv}: no lap by {miss} (tools/fgt/solo_laps.py measure)")
    return min((got[d], d) for d in drivers)


def drivers_for(track: int) -> list:
    """the drivers a field on this circuit may have: on an ALL-OUT circuit
    (gen_game_data.py ALL_OUT_TRACKS) only those who take every corner at
    the line's pace or more and use all of the car's top speed — the owner's
    "those cars should go ALL out there, full speed"; elsewhere any driver.
    (Phase 2: with the rivals held to their cars' ceilings, an AEGIR LM at
    its ceiling driven by the ACE laps no quicker than the player's stock
    AEGIR LM on SUNSET BAY, and 6 % slower than a MERIDIAN GT at its
    ceiling on SAKURA RING: the last events' pole cars need the quicker
    cornering drivers round 4 added for NEON HARBOR.)"""
    if track in C.ALL_OUT_TRACKS:
        return [d for d, (_n, corner, top) in enumerate(C.DRIVERS) if corner >= 1.0 and top >= 1.0]
    return list(range(len(C.DRIVERS)))


def rules(e: int, laps: dict, hard: bool = False) -> dict:
    """The event's inputs and the pole car's window (a lap, s): lo..hi."""
    name, track, nlaps, _cls, _prize, rivals = C.EVENTS[e]
    m = CLASS_CAR[e]
    import solo_laps
    s0 = player(laps, track, m, (), (solo_laps.careful(C.TRACK_NAMES[track]),))[0]
    sb = player(laps, track, m)
    cmax = player(laps, track, m, B.ceiling(m))
    out = {"name": name, "track": track, "laps": nlaps, "s0": s0, "stock_best": sb, "ceiling": cmax,
           "stock_vmax": tables().car(m, 0, None)["VMAX"], "rivals": rivals}
    if not hard:
        reach = []
        for rm, rp in B.reach(e):
            try:
                reach.append((player(laps, track, rm, rp), rm, rp))
            except KeyError:
                pass                              # (a build another one matches or beats: unmeasured)
        r2 = min(reach)
        out["reach"] = r2
        p, q = start_cost(e, False), REACH_COST.get(e, START_COST_DEFAULT)
        hi = min(r2[0][0] + (REACH_WIN + q) / nlaps, s0 * (1 - LEAD_MIN))
        lo = cmax[0] + (CEIL_WIN + p) / nlaps
        if track in C.ALL_OUT_TRACKS:
            # NEON HARBOR: no reach car wins — it is ALLOUT_WIN behind at the flag
            hi = min(hi, r2[0][0] + (q - ALLOUT_WIN) / nlaps)
        out["lo"], out["hi"] = lo, hi
        # the middle of the window; where it is empty (a reach car as quick
        # as the class car at its ceiling, or quicker from the back of the
        # grid) rule 1 first: the ceiling car wins, the reach car's margin
        # is what is left (the record's tables)
        out["aim"] = (lo + hi) / 2 if lo <= hi else lo
    else:
        pb = B.plausible(e)
        pl = player(laps, track, *pb)
        out["plausible"] = (pl, pb)
        lo = pl[0] + (HARD_WIN + start_cost(e, True)) / nlaps
        hi = sb[0] * (1 - LEAD_MIN)
        if e < 3:
            pu = B.purse()
            pp = player(laps, track, *pu)
            out["purse"] = (pp, pu)
            hi = min(hi, pp[0] * (1 - HARD_PURSE_LEAD))
        out["lo"], out["hi"] = lo, hi
        # the hardest pole car the plausible build still beats; where that is
        # slower than the stock class car (WORLD GP 2: HARD's money has no
        # AEGIR LM yet) the plausible build's win is the rule kept
        out["aim"] = lo
    out["conflict"] = out["lo"] > out["hi"]
    return out


def design(e: int, laps: dict, hard: bool = False, keep_leader: bool = True, veto=None) -> list:
    """five rivals (model, tune, paint, driver), the back of the grid first.
    The pole car: LEADERS' (int8, the owner's: kept exactly), or with
    `keep_leader` False the one phase 2's window picks. Cars 1..4: the
    int8 rules (variety, the tail) and the flat-out pair rule (PAIR_TOP,
    int6), the cheapest field by the targets' cost the search finds. An
    event in KEPT keeps its int7 field (the int8 rules cannot all hold
    there: the reason beside it). `veto` (int14, a tool's hook: the
    designer's next best): a callable on the four picks {car: (model,
    tune, driver)} that turns a complete field down."""
    if keep_leader and (e, hard) in KEPT:
        return [tuple(x) for x in KEPT[(e, hard)][0]]
    r = rules(e, laps, hard)
    tr = r["track"]
    s0 = r["s0"]
    tunes = HARD_TUNES if hard else 4
    cands = [(m, tu, dr) for m in range(len(C.CARS)) for tu in range(tunes) for dr in drivers_for(tr)]
    # the pole car: the candidate nearest the aim inside the window
    inside = [c for c in cands if r["lo"] <= flying(tr, *c, 0) <= r["hi"]]
    lap = lambda c: flying(tr, *c, 0)  # noqa: E731
    if hard:
        # HARD's plausible build wins: the pole car no quicker than the low end
        pool = inside or [c for c in cands if lap(c) >= r["lo"]] or cands
    else:
        # an empty window (a reach car as quick as the class car at its
        # ceiling: the rules split the difference) or none inside it: the
        # ceiling car still wins by half a second at least, and on the
        # all-out circuit no reach car wins at all
        floor = r["ceiling"][0] + (0.5 + start_cost(e, False)) / r["laps"]
        pool = inside or [c for c in cands if lap(c) >= floor and
                          (tr not in C.ALL_OUT_TRACKS or lap(c) <= r["hi"])] \
            or [c for c in cands if lap(c) >= floor] or cands
    lead = min(pool, key=lambda c: (abs(flying(tr, *c, 0) - r["aim"]), c[1], c))
    if keep_leader:
        # int8: the owner's leader, kept exactly — unless the circuit
        # changed under it (SAKURA RING's Lantern Step) and its lap left a
        # window some rival fits: then the pole car the window picks,
        # preferring the leader's own car and tune (the owner's targets first)
        own = LEADERS[(e, hard)]
        if tr in OWN_POLE and not r["lo"] - 0.005 <= flying(tr, *own, 0) <= r["hi"] + 0.005:
            # (new tracks, phase 2) a NEW circuit's event: LEADERS' entry was
            # its pole car on the revisit that layout used to be — kept only
            # if it happens to fit this circuit's window; else the pole car
            # the rules above pick (an empty window: the pool's nearest the
            # aim that still lets the ceiling car win). SEVEN ARCHES showed
            # why: its window is empty by 0.43 s and the revisit's leader, a
            # NOVALUX S t2, lapped the cobbles 14.9 % quicker than the stock car
            own = lead
        lead = own
        if inside and not r["lo"] - 0.005 <= flying(tr, *own, 0) <= r["hi"] + 0.005 \
                and (e, hard) not in LEADER_BY_RACE:
            lead = min(inside, key=lambda c: ((c[0], c[1]) != (own[0], own[1]), c[0] != own[0],
                                              abs(flying(tr, *c, 0) - r["aim"]), c))
    t5 = flying(tr, *lead, 0)
    targets = HARD_TAIL_TARGETS if hard else TAIL_TARGETS
    # NORMAL: the stock car passes cars 1..4, each at most PASSABLE_ALLOUT of
    # its top speed (int8: under phase 2's PASSABLE, 0.97, a stock PICO 13's
    # 823 admits only a stock PICO 13 or a LEARNER in the next car up, so
    # ROOKIE CUP 1 and 2 could only be "all the same car" — the owner's
    # complaint. PASSABLE_ALLOUT is the all-out circuit's figure, where the
    # stock car has been 2nd past rivals that quick since round 4) — but on
    # a FLAT_TRACKS circuit the two nearest its pace (car 3, car 4) at most
    # PASSABLE: there the laps are won on the straights, and the first int8
    # ROOKIE CUP 3 (cars 3 and 4 at 104 % and 99.5 % of the stock SPARRA
    # RS's top speed) left the stock car 4th behind both (the record, §7)
    caps = {k: None for k in PACE_CARS}
    if not hard:
        for k in PACE_CARS:
            share = PASSABLE if tr in FLAT_TRACKS and k in (3, 4) else PASSABLE_ALLOUT
            caps[k] = share * r["stock_vmax"]
    cls = B.class_of(CLASS_CAR[e])
    cands = [c for c in cands if abs(B.class_of(c[0]) - cls) <= CLASS_SPAN]
    if not hard:
        # where every car the stock car can pass on a straight is slower than
        # the targets (a flat-out circuit: SAKURA RING), the targets move with
        # the quickest of them, so the overlaps for passing are kept
        quick = min(flying(tr, *c, LINE_BY_CAR[pace_cars(tr, e, hard)[0]]) for c in cands
                    if tables().car(*c)["AITOP"] <= caps[pace_cars(tr, e, hard)[0]])
        s0 = max(s0, quick / (1 + targets[0]) * (1 + 0.005))
    want = [s0 * (1 + t) for t in targets]
    if not hard and want[0] < s0 + stock_gain(e) / r["laps"]:
        shift = s0 + stock_gain(e) / r["laps"] - want[0]
        want = [w + shift for w in want]
    lap_of = {k: {c: flying(tr, *c, LINE_BY_CAR[k]) for c in cands
                  if caps[k] is None or tables().car(*c)["AITOP"] <= caps[k]} for k in PACE_CARS}
    best = [None]

    nl = r["laps"]
    pu_lv = B.levels(*B.purse())
    purse_vmax = tables().u16(tables().off["VMAX"] + 2 * pu_lv[1])

    def step(i, picks, times, fins, gap, fgap, cost):
        if best[0] is not None and cost >= best[0][0]:
            return
        if i == 4:
            five = [lead] + list(picks.values())
            if len({c[1] for c in five}) < TUNE_SPREAD or len({c[0] for c in five}) < MODEL_SPREAD \
                    or len({c[2] for c in five}) < 4:
                return
            if veto is not None and veto(dict(picks)):
                return
            best[0] = (cost, dict(picks))
            return
        k = pace_cars(tr, e, hard)[i]
        used = {(c[0], c[1]) for c in picks.values()} | {(lead[0], lead[1])}
        models = [c[0] for c in picks.values()] + [lead[0]]
        tunes = [c[1] for c in picks.values()] + [lead[1]]
        drvs = [c[2] for c in picks.values()] + [lead[2]]
        left = 4 - i                              # (cars still to pick: can they spread it?)
        if len(set(tunes)) + left < TUNE_SPREAD or len(set(models)) + left < MODEL_SPREAD \
                or len(set(drvs)) + left < 4:
            return
        opts = []
        for c, tt in lap_of[k].items():
            if (c[0], c[1]) in used:
                continue
            if i == 0:
                if tt < t5 * (1 + SPACE) or (not hard and tt < s0 + stock_gain(e) / nl):
                    continue
            else:
                g = tt / times[-1] - 1
                if g < max(TAIL_GAP, gap):
                    continue
                if i == 1 and "purse" in r and tt < r["purse"][0][0] + PURSE_PODIUM / nl:
                    continue                      # (HARD: the purse's car is on the podium)
                if "purse" in r and tr in FLAT_TRACKS and tables().car(*c)["AITOP"] > purse_vmax:
                    continue                      # (...and can pass them on a flat-out circuit)
            held = {b: a for a, b in pairs_for(tr, e, hard)}
            if k in held and not pair_ok(tr, picks[held[k]], LINE_BY_CAR[held[k]], c, LINE_BY_CAR[k]):
                continue                          # (the passer picked first: car 3, car 1)
            cc = abs(tt / want[i] - 1) + 0.004 * models.count(c[0]) + 0.004 * drvs.count(c[2]) \
                + 0.002 * tunes.count(c[1]) + 0.002 * abs(B.class_of(c[0]) - cls)
            opts.append((cc, c, tt))
        opts.sort()
        tried = 0
        for cc, c, tt in opts:
            if tried == BEAM:
                break
            fin = race_time(tr, *c, LINE_BY_CAR[k], nl)
            if i and (fin - fins[-1] < TAIL_FINISH or fin - fins[-1] < fgap - 0.05):
                continue                          # (the finishes string out too, growing)
            tried += 1
            picks[k] = c
            step(i + 1, picks, times + [tt], fins + [fin], tt / times[-1] - 1 if i else 0.0,
                 fin - fins[-1] if i else 0.0, cost + cc)
            del picks[k]

    step(0, {}, [t5], [race_time(tr, *lead, 0, nl)], 0.0, 0.0, 0.0)
    assert best[0] is not None, f"event {e} hard {hard}: no field meets the rules"
    picks = best[0][1]
    picks[5] = lead
    return [(picks[k][0], picks[k][1], r["rivals"][k - 1][2], picks[k][2]) for k in (1, 2, 3, 4, 5)]


def pace(track: int, field) -> list:
    """the field's flying laps alone (s), cars 1..5 on their grid places' lines."""
    return [flying(track, m, tu, d, LINE_BY_CAR[k + 1]) for k, (m, tu, _p, d) in enumerate(field)]


@lru_cache(maxsize=None)
def race_time(track: int, model: int, tune: int, driver: int, line: int, nlaps: int) -> float:
    """s: a rival's whole race alone on `line` from rest at the line
    (lines_model: the standing lap and nlaps - 1 flying ones)."""
    r = tables().car(model, tune, driver, track)
    t = LM.predict(data().track(track), r["AISPD"], r["AITOP"], r["ACCROW"], line,
                   laps=nlaps - 1, standing=True, aispdd=r["AISPDD"])
    return sum(t) / 60.0


def tail(track: int, field, nlaps: int) -> dict:
    """the tail behind the leader: the cars in pace order (grid numbers
    1..5, the leader first), their laps, the lap gaps between neighbours (a
    share of the quicker's lap) and their predicted finishes' gaps (s)."""
    t = pace(track, field)
    order = sorted(range(5), key=lambda k: t[k])
    fin = [race_time(track, field[k][0], field[k][1], field[k][3], LINE_BY_CAR[k + 1], nlaps) for k in order]
    return {"order": [k + 1 for k in order], "laps": [t[k] for k in order],
            "gaps": [t[order[i + 1]] / t[order[i]] - 1 for i in range(4)],
            "finish": fin, "finish_gaps": [fin[i + 1] - fin[i] for i in range(4)]}


def tail_check(track: int, field, nlaps: int) -> list:
    """the int8 rules a field breaks (empty: it keeps them): the leader
    first; behind it TAIL_GAP a lap between neighbours and TAIL_FINISH over
    the race, both growing down the order; the variety rules."""
    tl = tail(track, field, nlaps)
    out = []
    if tl["order"][0] != 5:
        out.append(f"car {tl['order'][0]} quicker than the leader")
    g, f = tl["gaps"][1:], tl["finish_gaps"][1:]
    if min(g) < TAIL_GAP - 1e-9 or any(b < a - 1e-9 for a, b in zip(g, g[1:])):
        out.append("lap gaps " + ", ".join(f"{100 * x:.2f} %" for x in g))
    if min(f) < TAIL_FINISH or any(b < a - 0.05 for a, b in zip(f, f[1:])):
        out.append("finish gaps " + ", ".join(f"{x:.2f}" for x in f))
    if len({(m, tu) for m, tu, _p, _d in field}) < 5:
        out.append("a (model, tune) twice")
    if len({tu for _m, tu, _p, _d in field}) < TUNE_SPREAD:
        out.append(f"fewer than {TUNE_SPREAD} tune steps")
    if len({m for m, _t, _p, _d in field}) < MODEL_SPREAD:
        out.append(f"fewer than {MODEL_SPREAD} models")
    return out


def show(e: int, laps: dict, field, hard=False) -> None:
    r = rules(e, laps, hard)
    tr, s0 = r["track"], r["s0"]
    t = [flying(tr, m, tu, dr, LINE_BY_CAR[k + 1]) for k, (m, tu, _p, dr) in enumerate(field)]
    print(f"{e:2d} {r['name']:13s} {'HARD ' if hard else ''}sweep {s0:6.2f} | "
          + " ".join(f"{x:6.2f}({100 * (x / s0 - 1):+5.1f}%)" for x in t)
          + f" | pole window {r['lo']:.2f}..{r['hi']:.2f}{' CONFLICT' if r['conflict'] else ''}")
    tl = tail(tr, field, r["laps"])
    print("     tail: cars " + " > ".join(str(k) for k in tl["order"]) + "; laps apart "
          + ", ".join(f"{100 * g:.1f} %" for g in tl["gaps"]) + "; finishes apart "
          + ", ".join(f"{g:.1f}" for g in tl["finish_gaps"]) + " s"
          + ("" if not tail_check(tr, field, r["laps"]) else f"; BREAKS {tail_check(tr, field, r['laps'])}"))


def describe_rules(e: int, laps: dict, hard: bool) -> str:
    r = rules(e, laps, hard)
    n = r["laps"]
    s = (f"{e:2d} {r['name']:13s} {'HARD' if hard else 'NORMAL'}: stock sweep {r['s0']:.2f}, "
         f"stock best {r['stock_best'][0]:.2f} ({r['stock_best'][1]}), ceiling {r['ceiling'][0]:.2f} "
         f"({r['ceiling'][1]})")
    if not hard:
        (t, d), rm, rp = r["reach"]
        s += f", reach {t:.2f} ({d}, {C.CARS[rm][0]} {B.key(B.levels(rm, rp))})"
    else:
        (t, d), pb = r["plausible"]
        s += f", plausible {t:.2f} ({d}, {B.describe(*pb)})"
        if "purse" in r:
            (t, d), pu = r["purse"]
            s += f", purse {t:.2f} ({d})"
    s += f"\n     pole window {r['lo']:.2f}..{r['hi']:.2f} a lap ({n} laps){' — CONFLICT' if r['conflict'] else ''}"
    return s


def write_fields(events, laps: dict, hard: bool) -> None:
    """The designed fields into tools/fgt/gen_game_data.py, in place: each
    event's rivals list in EVENTS (NORMAL) or its line in HARD_FIELDS."""
    import re
    p = ROOT / "tools" / "fgt" / "gen_game_data.py"
    src = p.read_text()
    for e in events:
        f = design(e, laps, hard)
        txt = "[" + ", ".join(f"({m}, {tu}, {pa}, {d})" for m, tu, pa, d in f) + "]"
        name = C.EVENTS[e][0]
        if hard:
            pat = re.compile(r"^(    )\[[^\n]*\],(\s*# " + re.escape(name) + r")$", re.M)
            src, n = pat.subn(lambda mo: f"{mo.group(1)}{txt},{mo.group(2)}", src)
        else:
            pat = re.compile(r"(\(\"" + re.escape(name) + r"\",[^\n]*\n     )\[[^\n]*\]\),")
            src, n = pat.subn(lambda mo: f"{mo.group(1)}{txt}),", src)
        assert n == 1, f"{name}: the field's line was not found once ({n})"
        print(f"{e:2d} {name}: {txt}")
    p.write_text(src)


def main() -> int:
    import lines_bake
    assert lines_bake.LINE_BY_CAR == LINE_BY_CAR, "field_design: LINE_BY_CAR differs from the bake's"
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--laps", type=Path, default=LAPS_JSON)
    ap.add_argument("--design", action="store_true")
    ap.add_argument("--rules", action="store_true")
    ap.add_argument("--hard", action="store_true", help="the HARD fields (gen_game_data.py HARD_FIELDS)")
    ap.add_argument("--only", default=",".join(str(e) for e in range(len(C.EVENTS))))
    ap.add_argument("--write", action="store_true",
                    help="with --design: write the fields into gen_game_data.py (EVENTS, HARD_FIELDS)")
    a = ap.parse_args()
    laps = load_laps(a.laps)
    if a.design and a.write:
        write_fields([int(x) for x in a.only.split(",")], laps, a.hard)
        return 0
    for e in (int(x) for x in a.only.split(",")):
        if a.rules:
            print(describe_rules(e, laps, a.hard))
            continue
        f = design(e, laps, a.hard) if a.design else (C.HARD_FIELDS[e] if a.hard else C.EVENTS[e][5])
        show(e, laps, f, a.hard)
        print("     [" + ", ".join(f"({m}, {tu}, {p}, {d})" for m, tu, p, d in f) + "]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
