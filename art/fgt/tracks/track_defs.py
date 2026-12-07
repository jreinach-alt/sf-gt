#!/usr/bin/env python3
"""track_defs.py — SUPERFORGE GT: the six circuits, as data.

Each circuit is a closed polygon of control points in DRIVING ORDER,
`(x, y, fillet_radius)` in world texels (+x east, +y south, 4096 x 4096).
tools/fgt/trackgeom.py rounds every control point with a circular arc of that
radius; the result is the centre line. `start` is `(edge, distance)`: the
start line sits `distance` texels along the straight that leaves control
point `edge` (nudged < 8 texels onto the tile grid). trackgeom.from_def turns
every edge to the nearest of 24 lattice directions before rounding, so the
coordinates here are the DRAWING; `plot_layouts.py` shows the result.
`fields` (optional) are scene_core.Fields arguments: how far the run-off
reaches before the barrier. `widths` (optional, int9) widens every straight
at least `min_len` long to a half width of `half` texels, the normal 24 kept
for `hold` texels at each end and a smoothstep over `taper` between
(trackgeom.CenterLine._half_width). `dirt` (optional, int9) lists the
stretches of the lap (centre-line distance from the start line, from..to)
surfaced as dirt: part of the circuit, slower than tarmac, where the tyres
matter more (docs/fgt/design.md; the art bible's surface code 7). All six are
original layouts — none traces a real circuit.

(revisits) Each circuit's second event races a harder LAYOUT of it, its own
full world (docs/fgt/design.md §3.1 "Layouts"): TRACKS[6 + c] is circuit c's
revisit, made by `revisit(c)` from the first visit's definition. A layout
carries `circuit` (the circuit it is: its name, sky, song and scenery seed)
and `revisit` (True on 6..11). Everything the race reads per track — the
world, tiles, palette, surfaces, path, lines, minimap, grid, records — is
per LAYOUT; the sky and the song are per circuit. N_CIRCUITS = 6.
"""
import copy as _copy
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import autumn_layout as _AL        # noqa: E402  MAPLE KNOT's control points are built, not typed

TRACKS = [
    dict(
        id=0, name="SUNSET BAY", theme="coast",
        blurb="coast road, palms, evening sea — fast, flowing, forgiving",
        # (int9) the owner: "wider in certain straightaways on the first race
        # where you're just getting used to the car, but narrow into the
        # curve" — the five straights of 560 texels and more 68 wide (the
        # waypoint box, FGT_WP_REACH 40, holds a half width up to 36), back
        # to 48 for 160 texels before each bend; the start straight as it was
        widths=dict(half=34.0, min_len=560.0, hold=160.0, taper=200.0),
        # (int10) Shell Corner is walled right behind its kerb (strip "kerb",
        # RED MESA's and SAKURA RING's construction) from 200 texels before it
        # to 200 after (RED MESA's lead; at 120 a held wall slide ran onto the
        # exit's outside grass just past the wall's end): int9 found a held
        # line cutting its inside grass 6 ticks quicker than the best clean
        # line; with no grass between road and wall a cut is a wall slide,
        # which the owner accepts. (int11) Harbour Gate walled behind its
        # kerb the same way, 180 texels either side, on its INSIDE only (the
        # kerb's side and the cut's; the outside keeps its sand run-off): the
        # int10 audit-1 (A1-2) found a braked line clipping its inside grass
        # at the entry 3 ticks quicker than the best clean line. Both sides
        # at 200 took the floor to 277 tiles, the inside at 200 to 258; the
        # inside at 180 fits the 256 with nothing approximated
        fields=dict(pockets=((0, 0, "kerb", 180.0, "inside"), (4, 4, "kerb", 200.0))),
        pts=[
            (520, 600, 260),      # 0 Harbour Gate: the last corner, onto the straight
            (2560, 600, 560),     # 1 Breakwater: flat-out right kink
            (3440, 1240, 420),    # 2 Cliff Sweep
            (3560, 2280, 640),    # 3 the long right over the bluff
            (3160, 3160, 300),    # 4 Shell Corner, onto the beach front
            (2480, 3240, 360),    # 5 beach esses, left
            (1960, 2800, 300),    # 6 beach esses, right
            (1320, 3400, 300),    # 7 beach esses, left again
            (760, 3440, 210),     # 8 Lighthouse hook, part one
            (480, 2840, 210),     # 9 Lighthouse hook, part two
            (800, 1800, 520),     # 10 Palm Row kink
        ],
        start=(0, 640),
    ),
    dict(
        id=1, name="PINE RIDGE", theme="alpine",
        blurb="alpine forest — medium speed, linked esses, one hairpin",
        pts=[
            (640, 3500, 190),     # 0 Sawmill: last corner, onto the straight
            (2800, 3500, 230),    # 1 Lakeside
            (3440, 2960, 180),    # 2 the Ladder: five linked esses up the hill
            (3040, 2480, 170),    # 3
            (3480, 2040, 170),    # 4
            (3040, 1600, 170),    # 5
            (3480, 1120, 190),    # 6
            (3200, 720, 190),     # 7 Summit
            (1920, 400, 420),     # 8 ridge kink
            (640, 720, 90),       # 9 Switchback hairpin, in
            (640, 900, 90),       # 10 Switchback hairpin, out
            (1480, 900, 150),     # 11 the return loop, in
            (1480, 1200, 150),    # 12 the return loop, out
            (560, 1200, 210),     # 13 Timber Drop
            (800, 2200, 380),     # 14 valley kink
        ],
        start=(0, 560),
    ),
    dict(
        id=2, name="NEON HARBOR", theme="city",
        # (int9) the Warehouse split, the owner's "Y splits and merges ...
        # Definitely 1 in the neon harbor tracks": on the top straight (Signal
        # Tower to the Dog-Leg) the road forks round a walled warehouse block
        # and joins again — two mirror-image branches 80 texels either side of
        # the centre line (trackgeom.split_profile: arcs of R 600 to the
        # lattice slope 1/3 and back, 130 texels parallel), 100 texels after
        # Signal Tower to 230 before the Dog-Leg (its chevrons stay plain
        # straight). Symmetric, so neither branch is a shortcut for any car.
        splits=(dict(edge=6, at=100.0, R=600.0, B=80.0, run=130.0),),
        blurb="night city docks — 90-degree street corners between walls",
        pts=[
            (3400, 3440, 90),     # 0 Pier Head: last corner, onto the waterfront
            (760, 3440, 100),     # 1 Customs House
            (760, 2560, 80),      # 2
            (1360, 2560, 80),     # 3 Fish Market
            (1360, 1840, 80),     # 4
            (680, 1840, 80),      # 5
            (680, 720, 100),      # 6 Signal Tower
            (2200, 720, 90),      # 7 the Dog-Leg chicane, in
            (2200, 1200, 72),     # 8 the Dog-Leg chicane, out
            (3400, 1200, 100),    # 9 Crane Row
            (3400, 2000, 80),     # 10
            (2720, 2000, 80),     # 11 Container Square
            (2720, 2640, 80),     # 12
            (3400, 2640, 80),     # 13
        ],
        start=(0, 800),
    ),
    dict(
        id=3, name="RED MESA", theme="desert",
        # (int6) the Narrows chicane is walled right behind its kerb on both
        # sides (at the road edge where no kerb is painted), from 200 texels
        # before its first corner to 200 after its last, so no flat line cuts
        # its run-off (the owner: no line off the tarmac beats the tarmac)
        fields=dict(pockets=((4, 5, "kerb", 200.0),)),
        blurb="desert canyon — long sweepers, sand run-off, one tight chicane",
        # (int9) the owner: "Dirt surface ... at least one straight section and
        # portions of one or two curves" — a dry wash through the canyon
        # floor: the braking zone into the Narrows, the chicane, the straight
        # after it and the Dry Wash bend
        dirt=((4300.0, 6400.0),),
        pts=[
            (3520, 3400, 440),    # 0 Rattlesnake: the last sweeper, onto the straight
            (3520, 880, 600),     # 1 Sun Bowl
            (2200, 480, 760),     # 2 the Rim
            (880, 1160, 520),     # 3 Coyote
            (640, 2000, 70),      # 4 the Narrows chicane, in
            (800, 2200, 70),      # 5 the Narrows chicane, out
            (560, 3200, 460),     # 6 Dry Wash
            (1800, 3640, 700),    # 7 Mesa esses, right
            (2640, 3080, 560),    # 8 Mesa esses, left
        ],
        start=(0, 900),
    ),
    dict(
        id=4, name="SAKURA RING", theme="park",
        # a speedway: the wall is close; (phase 2) the bus-stop's pocket and the
        # outside of its bends are walled off, so it cannot be cut across;
        # (int8) the Lantern Step, on the front straight opposite it, and the
        # bus-stop are both walled right behind the kerb (strip "kerb", int6's
        # construction) from 120 texels before to 120 after: no grass between
        # road and wall, so a cut is a wall slide — which the owner accepts
        # ("No change needed to hitting the wall behavior.")
        fields=dict(runoff_in=28.0, runoff_out=(28.0, 64.0),
                    pockets=((1, 4, "kerb", 120.0), (7, 10, "kerb", 120.0))),
        blurb="blossom park speedway — very fast: two long arcs, a bus-stop and the Lantern Step",
        pts=[
            (3776, 2980, 940),    # 0 East Arc, out (onto the front straight)
            # (int8) the Lantern Step: the owner's second chicane, opposite the
            # bus-stop — a step into the infield (a curve), a short straight,
            # a step back out (a curve): the bus-stop's depth and sides (126,
            # 56°, R 60) with 320 texels of straight between its two halves,
            # so it brakes twice; the start line moves to the straight after it
            (2600, 2980, 60),     # 1 Lantern Step, in
            (2516, 2854, 60),     # 2
            (2132, 2854, 60),     # 3
            (2048, 2980, 60),     # 4 Lantern Step, out (onto the start straight)
            (316, 2980, 940),     # 5 West Arc, in
            (316, 1100, 940),     # 6 West Arc, out
            (1500, 1100, 60),     # 7 bus-stop, in (phase 2: 126 deep, was 64)
            (1584, 1226, 60),     # 8
            (1720, 1226, 60),     # 9
            (1804, 1100, 60),     # 10 bus-stop, out
            (3776, 1100, 940),    # 11 East Arc, in
        ],
        start=(4, 280),
    ),
    dict(
        id=5, name="GRAND CIRCUIT", theme="gp",
        blurb="purpose-built grand prix track — technical: hairpins, chicane, gravel",
        pts=[
            (560, 2920, 150),     # 0 Paddock Bend: last corner, onto the straight
            (560, 600, 110),      # 1 Turn One: heavy braking
            (1160, 600, 130),     # 2 the Esses, right
            (1560, 1000, 130),    # 3 the Esses, left
            (1960, 600, 140),     # 4 the Esses, right
            (3240, 600, 200),     # 5 Flat Right
            (3240, 1880, 88),     # 6 East Hairpin, in
            (3064, 1880, 88),     # 7 East Hairpin, out
            (3064, 1320, 120),    # 8 Stadium left
            (1240, 1320, 88),     # 9 West Hairpin, in
            (1240, 1496, 88),     # 10 West Hairpin, out
            (1800, 1496, 110),    # 11 Infield right
            (1800, 1960, 64),     # 12 chicane, in
            (1896, 2056, 64),     # 13 chicane, out
            (1896, 2440, 110),    # 14 Clubhouse left
            (2600, 2440, 130),    # 15 Lake right
            (2600, 2920, 140),    # 16 Back Stretch right
        ],
        start=(0, 900),
        # (int12) the East Hairpin walled right behind its inside kerb, the
        # West behind both. (int14, the int13 audit-2 A2-0 and the sweep of
        # every corner: a converged probe from the straight before each
        # complex at the line's advised speed) walled right behind the kerb
        # on both sides where a line over the grass beat the best clean one
        # through a run of corners — the Esses (2-4), the Infield right, the
        # chicane and the Clubhouse (11-14), the Lake and the Back Stretch
        # (15-16) — and on the inside of a single corner — Paddock Bend (0),
        # Flat Right (5); 180 texels either side; 252 floor tiles. Turn One
        # (1) and the Stadium left (8) tie (a grass line no quicker than the
        # best clean one): the record §7 "int14"
        fields=dict(pockets=((6, 7, "kerb", 180.0, "inside"), (9, 10, "kerb", 180.0),
                             (2, 4, "kerb", 180.0), (11, 14, "kerb", 180.0), (15, 16, "kerb", 180.0),
                             (0, 0, "kerb", 180.0, "inside"), (5, 5, "kerb", 180.0, "inside"))),
    ),
]


# --- (revisits) the second visit of each circuit: a harder layout ------------
N_CIRCUITS = 6


def revisit(c: int) -> dict:
    """Circuit c's revisit layout (track id 6 + c): the first visit's
    definition with the owner's changes for the second event on it."""
    d = _copy.deepcopy(TRACKS[c])
    d["id"] = N_CIRCUITS + c
    d["revisit"] = True
    if c == 0:
        # SUNSET BAY, PRO TROPHY 1: the owner's "narrow the lanes" — every
        # straight back to the normal 48 texels (the circuit as it was through
        # int8); the first visit keeps its 68-wide straights. The walls at
        # Shell Corner and Harbour Gate stay
        d.pop("widths")
        d["blurb"] = "coast road, palms, evening sea — the straights narrowed to 48"
    elif c == 1:
        # PINE RIDGE, WORLD GP 2: a logging road (the alpine theme's own dirt
        # paint, scene_themes.theme_alpine: drawn only on a layout with dirt)
        # — the straight from the return loop down to Timber Drop, braked on
        # dirt into the corner, and the straight out of it down the valley,
        # driven out on dirt: two runs. The research's whole stretch, the
        # return loop's and Timber Drop's arcs on dirt too (8300..10400),
        # needs 316 floor tiles of the 256 (every kerbed arc's edge on dirt is
        # some thirty new tiles); the two straights take 246
        d["dirt"] = ((8769.0, 9217.0), (9654.0, 10287.0))
        d["blurb"] = "alpine forest — the return loop a dirt logging road"
    elif c == 3:
        # RED MESA, WORLD GP 1: the owner's "add more dirt to the Mesa track" —
        # a second dry wash, through the Sun Bowl sweeper (R 600) and the
        # climb to the Rim, besides the first visit's into the Narrows. Two
        # runs of dirt cells for the rivals (fgt_lines.asm LB_DF2/LB_DT2)
        d["dirt"] = ((4300.0, 6400.0), (600.0, 2600.0))
        d["blurb"] = "desert canyon — two dry washes: the Sun Bowl and the Narrows"
    elif c == 2:
        # NEON HARBOR, PRO TROPHY 3: a bus-stop chicane on the waterfront
        # straight (Pier Head to Customs House, driven west; the harbour is to
        # the south): a step north into the quay and back, SAKURA RING's
        # bus-stop's depth and sides (126 texels, R 60), walled right behind
        # its kerb from 120 texels before it to 120 after (strip "kerb": a cut
        # is a wall slide, which the owner accepts). The Warehouse split
        # keeps its place: its edge index moves by the four new points
        p = d["pts"]
        d["pts"] = [p[0], (1900, 3440, 60), (1816, 3314, 60), (1680, 3314, 60),
                    (1596, 3440, 60)] + p[1:]
        sp = dict(d["splits"][0])
        sp["edge"] += 4
        d["splits"] = (sp,)
        d["fields"] = dict(pockets=((1, 4, "kerb", 120.0),))
        d["blurb"] = "night city docks — and a walled bus-stop on the waterfront"
    elif c == 4:
        # SAKURA RING, PRO TROPHY 2: a second bus-stop, on the back straight
        # (the first's mirror image along the straight: control points 11..14,
        # driven east, the infield to the south), walled behind its kerb, 120
        # texels either side. Its x is 744 texels (31 x 24) past the first
        # stop's, so its kerb and edge cuts fall on the first's lattice phase
        # and repeat its tiles: at the research's 740 the floor needed 259
        # tiles; here 252. The speedway brakes three times a lap
        p = d["pts"]
        d["pts"] = p[:11] + [(2244, 1100, 60), (2328, 1226, 60), (2464, 1226, 60),
                             (2548, 1100, 60)] + p[11:]
        f = dict(d["fields"])
        f["pockets"] = f["pockets"] + ((11, 14, "kerb", 120.0),)
        d["fields"] = f
        d["blurb"] = "blossom park speedway — a bus-stop on each straight and the Lantern Step"
    elif c == 5:
        # GRAND CIRCUIT, the GRAND FINAL: driven the other way round (the
        # owner liked "the reversed track idea, that's a good compact
        # solution"). The same control points in reverse driving order; the
        # main straight is driven south, the start line and the grid 900
        # texels down it; the chevrons, kerbs and start chequer are drawn for
        # the new direction (scene_core draws them from the centre line); the
        # path, the lines, the waypoints' headings (laps, rescue, WRONG WAY)
        # are the reversed centre line's. In this direction every corner is
        # new, so EVERY complex is walled right behind its kerb on both sides,
        # 180 texels either side (no grass or run-off line may beat the clean
        # one; a wall slide is accepted): 219 floor tiles (the walls replace
        # the sand run-off's edges)
        p = d["pts"]
        order = [1, 0] + list(range(16, 1, -1))
        d["pts"] = [p[i] for i in order]
        d["start"] = (0, 900)
        d["fields"] = dict(pockets=tuple(
            (a, b, "kerb", 180.0) for a, b in REVERSED_GC_COMPLEXES))
        d["reversed"] = True
        d["blurb"] = "purpose-built grand prix track — the final, driven the other way round"
    return d


# (revisits) the reversed GRAND CIRCUIT's corner complexes, by its own control
# points: Turn One, Paddock Bend, the Back Stretch and the Lake, the Clubhouse /
# chicane / Infield right, the West Hairpin, the Stadium, the East Hairpin,
# the Flat Right, the Esses
REVERSED_GC_COMPLEXES = ((0, 0), (1, 1), (2, 3), (4, 7), (8, 9), (10, 10), (11, 12),
                         (13, 13), (14, 16))


for _t in TRACKS:
    _t["circuit"] = _t["id"]
    _t["revisit"] = False
TRACKS += [revisit(_c) for _c in range(N_CIRCUITS)]



# --- (new tracks) five new circuits take the revisit layouts 6..10 ------------
# docs/fgt/newtracks_spec.md. Layout id = circuit id for 0..10; layout 11 stays
# GRAND CIRCUIT reversed (circuit 5). All five are original layouts — none
# traces a real circuit. New keys: `half` (a constant corridor half-width),
# `strict` (laps count only inside the waypoint reach: no lost-line seek),
# `physics` ("tarmac" | "cobble" | "ice": the road's physics profile for the
# whole lap), `min_len` (the layout's own minimum lap length), `cones`.
# WIRED lists the layouts already swapped in; the rest are still the old
# revisits until their art and engine work lands (phase 2).
NEW_CIRCUITS = {
    6: dict(
        id=6, name="RUNWAY 27", theme="airport", circuit=6,
        blurb="airfield — a cone course on open concrete: the runway, the Turnpad, the Slalom",
        half=64.0, strict=True, cones=True, physics="tarmac",
        # (airport art) the three legs that ran on a tile edge moved 4 texels
        # onto a tile's middle, like the other axis-aligned legs (x 3000 ->
        # 3004, x 3400 -> 3404, y 800 -> 804; point 10 follows its diagonal):
        # the taxiway centre lines, the cone lines either side and the
        # runway's paint land on whole tiles, symmetric about the line. And
        # Bravo moved 8 texels east (x 2500 -> 2508) and the link into it 8
        # south (y 2700 -> 2708; the last slalom gate keeps its 3:2 legs: x
        # 2150 -> 2138): every cone stands on one 16-texel lattice (odd
        # columns, even rows: airport_cones.py), and 64 texels either side of
        # every axis-aligned leg is now a row or a column of it. The Turnpad
        # moved 8 east (x 700 -> 708) to give the lap back those 16 texels
        pts=[
            (3404, 3300, 240),    # 0 Threshold: the last corner, onto runway 27
            (708, 3300, 200),     # 1 the Turnpad, in: the widest 180 in the game
            (708, 2900, 200),     # 2 the Turnpad, out, onto taxiway Alpha
            (1250, 2900, 130),    # 3 the Slalom: four gates on the taxiway
            (1550, 2700, 130),    # 4
            (1850, 2900, 130),    # 5
            (2138, 2708, 130),    # 6
            (2508, 2708, 160),    # 7 Bravo: left, between the cargo stands
            (2508, 2100, 120),    # 8 left again, across the cargo apron
            (1500, 2100, 200),    # 9 Cargo Bend
            (1500, 1204, 280),    # 10 the Apron Sweep, in: round the parked airliners
            (1900, 804, 280),     # 11 the Apron Sweep, out
            (3004, 804, 170),     # 12 Tower Corner, under the control tower
            (3004, 1500, 110),    # 13 Hangar Row: the jog between the hangars
            (3404, 1900, 110),    # 14
        ],
        start=(0, 500),
    ),
    10: dict(
        id=10, name="SEVEN ARCHES", theme="oldtown", circuit=10,
        blurb="old town — cobbles on the whole lap: brake early, steer smoothly or slide wide",
        physics="cobble",
        # (old town art) every axis-aligned leg moved up to 6 texels onto a
        # tile's middle (coordinate = 4 mod 8), the diagonals kept exact (the
        # Via Sacra's 1:3, the Fountain's and the Scalinata's 45 degrees), so
        # the kerbstones either side of every straight are the same two
        # tiles. The south-west quarter redrawn: the draft ran 2,000 texels
        # down the west side through an 18-degree S (flat out, nothing to
        # do) and 1,960 along the colonnade. Now the west lane runs straight
        # at the aqueduct, which stands square across it: the AQUEDUCT BEND
        # is a 90-degree left (R 130) entered between two of its piers, out
        # along its sunny side where the shadows of seven piers bar the
        # road; then the Via Lata, two fast 45-degree rights down a diagonal
        # street, and a proper last corner (R 160) onto a colonnade straight
        # of 1,222. The lap is 10,319 (the draft 10,412; the ceiling 10,450)
        pts=[
            (1532, 3204, 160),    # 0 Porta Colonna: the last corner, onto the colonnade straight
            (3004, 3204, 90),     # 1 the Arch Gate: the braking zone of the lap
            (3004, 2700, 160),    # 2 Via Sacra kink: flat, between walls
            (2824, 2160, 160),    # 3
            (2824, 804, 340),     # 4 the Circus sweep: 180 degrees of patience
            (2144, 804, 340),     # 5
            (2144, 1700, 100),    # 6 the Fountain: a flick left ...
            (2228, 1784, 148),    # 7 ... then 225 degrees right round it
            (2228, 1908, 148),    # 8
            (2140, 1996, 148),    # 9
            (2012, 1996, 148),    # 10
            (1924, 1908, 148),    # 11
            (1924, 1404, 80),     # 12 out of the piazza
            (1604, 1404, 80),     # 13 the Scalinata: a sawtooth of alleys
            (1356, 1156, 80),     # 14
            (1108, 1404, 80),     # 15
            (860, 1156, 80),      # 16
            (644, 1156, 120),     # 17 Torre corner, onto the west lane
            (644, 2268, 130),     # 18 the Aqueduct bend: between the piers, left
            (1300, 2268, 200),    # 19 Via Lata: two fast rights down the diagonal street
            (1532, 2500, 200),    # 20
        ],
        start=(0, 600),
    ),
    8: dict(
        id=8, name="MAPLE KNOT", theme="autumn", circuit=8,
        blurb="autumn flatlands — a tight ribbon of hairpins and esses under the viaduct",
        physics="tarmac",
        # (autumn art) the draft was a stack of east-west legs inside a frame
        # (a ladder). Redrawn as a knot — a closed meander whose turns wrap
        # one another — by art/fgt/tracks/autumn_layout.py, which builds the
        # control points from the design numbers (a bulb's tangent points and
        # the esses' 2:3 diagonals are not round numbers): hairpin one, the
        # kink, hairpin two (a 214-degree bulb), the Orchard esses, the
        # Sickle (R 400 closing to R 88, round the outside of hairpin five),
        # hairpin four (a flick and a bulb), hairpin five, the long return
        pts=_AL.KNOT["pts"],
        start=(0, 420),
        # 48 texels of grass between the road and its hedge (72 outside the
        # tight corners), and EVERY corner's inside hedged right behind its
        # kerb (strip "kerb", the older circuits' construction): hairpin one,
        # hairpin two's bulb, the Sickle's close, hairpin four's flick and
        # bulb, hairpin five, the two last corners; the kink and the Orchard
        # esses on both sides (the esses run between the fruit trees) — no
        # line over the grass is left to beat the tarmac
        fields=dict(runoff_in=48.0, runoff_out=(48.0, 72.0),
                    pockets=((1, 2, "kerb", 110.0, "inside"), (3, 4, "kerb", 40.0),
                             (5, 7, "kerb", 60.0, "inside"), (8, 11, "kerb", 40.0),
                             (14, 15, "kerb", 60.0, "inside"), (16, 16, "kerb", 40.0, "inside"),
                             (17, 19, "kerb", 60.0, "inside"), (20, 21, "kerb", 110.0, "inside"),
                             (22, 22, "kerb", 60.0, "inside"), (0, 0, "kerb", 60.0, "inside"))),
    ),
    9: dict(
        id=9, name="GREYWALL DAM", theme="dam", circuit=9,
        blurb="dam and reservoir — no run-off: the water or the wall",
        physics="tarmac",
        # (dam art) the whole lap is octilinear and its road edges sit on the
        # COARSE edge lattice (4 texels: theme_dam.py), which holds an edge
        # exactly only on axis-aligned legs through a tile's middle (x 708 and
        # 3284, y 812, 868, 964 and 2900: all 4 mod 8) and on 45-degree legs
        # whose x+y or x-y is 2 mod 4 (the crest's wings, the Headland, the
        # chicane, the gate kink: hence the 2s in the coordinates). The run
        # to the last corner was a 3:1 slope, which that lattice cannot hold
        # straight: it is now due west and the last corner a full 90 degrees.
        # The Headland was a shallow wiggle AWAY from the water (three bends
        # of 18-37 degrees at R 200, each a stop from top speed): it now goes
        # OUT round a rocky point — 45 left, 90 right at R 260 with the
        # reservoir on the outside, 45 left — a second, slower Arch, taken at
        # two-thirds speed. The east abutment's bend opened from R 140 to
        # R 260 (fast, medium, slow down the dam's east end instead of fast,
        # slow, slow), the gate kink from R 160 to R 220 and from 200 deep to
        # 152. The top of the lap moved 48-68 texels south and the east shore
        # 16 west to pay for the Headland: 9,448 texels, 152 under the ceiling
        pts=[
            (708, 812, 200),      # 0 the last corner, onto the spillway bridge
            (708, 2902, 140),     # 1 west abutment: a hard left onto the crest
            (1708, 1902, 600),    # 2 the Arch: the dam's crest, the reservoir outside
            (2706, 2900, 260),    # 3 east abutment
            (3284, 2900, 150),    # 4 Quarry Corner, onto the east shore road
            (3284, 2302, 300),    # 5 the Headland: out round the point ...
            (2984, 2002, 260),    # 6 ... the reservoir on the outside ...
            (3284, 1702, 300),    # 7 ... and back to the shore
            (3284, 868, 180),     # 8 Silo Corner, onto the causeway
            (2502, 868, 70),      # 9 the intake-tower chicane
            (2406, 964, 70),      # 10
            (1510, 964, 220),     # 11 the Spillway Gate kink
            (1358, 812, 220),     # 12
        ],
        start=(0, 500),
    ),
    7: dict(
        id=7, name="ICE MIRROR", theme="glacier", circuit=7,
        blurb="frozen lake — the car goes where it was going: turn in early, slide wide",
        half=44.0, physics="ice", min_len=8000.0,
        # (glacier art) the draft, seen from the driver's seat and re-cut:
        # * every axis-aligned leg on a tile's middle (4 mod 8): the start
        #   straight y 1000 -> 1004, the back straight x 3000 -> 3004, the
        #   Carousel's exit x 2240 -> 2244, the Slalom's middle leg x 2010 ->
        #   2012; the 88-texel lane's edges then run along tile sides on
        #   every axis-aligned leg (no cut tiles) and transverse paint is
        #   whole tiles;
        # * the Slalom made even: its two diagonals 232 x 232 (exact 45
        #   degrees) and its middle leg 328, so the three links between its
        #   four bends are all 113 texels (they were 110, 65, 96: the 65 was
        #   a lock-to-lock flick on a surface that pays steering out late);
        # * the Carousel and the Slalom moved 104 north as one block (the
        #   back straight 1060 -> 952, still the second longest) and the
        #   left that ends the Slalom opened from R 180 to R 300: the lap
        #   had three slow corners in a row (R 180, R 180, R 200) and no
        #   braking zone; now the long left carries speed onto a 384-texel
        #   straight (it was 340, entered slow) and the Hook is the one
        #   place a driver must be properly slow, braked for in a straight
        #   line;
        # * the last corner opened from R 240 to R 340: after the Hook the
        #   lap builds again — a long slide onto the start straight (1304,
        #   was 1400), not a second heavy stop 860 texels after the first.
        # 8,242 texels (the draft 8,225; the ceiling 8,300)
        fields=dict(runoff_in=48.0, runoff_out=(48.0, 48.0)),
        pts=[
            (900, 1004, 340),     # 0 Jetty Corner: the long slide onto the start straight
            (3004, 1004, 460),    # 1 Glacier Bend: the first slide, entered fast
            (3004, 2796, 380),    # 2 the Carousel: 180 degrees round the island
            (2244, 2796, 380),    # 3
            (2244, 2228, 260),    # 4 the Slalom: left ...
            (2012, 1996, 260),    # 5 ... right ...
            (2012, 1668, 260),    # 6 ... left ...
            (1780, 1436, 260),    # 7 ... and left again, into
            (1300, 1436, 300),    # 8 the Long Left, onto the Hook's straight
            (1300, 2300, 180),    # 9 the Hook: brake early, in a straight line
            (900, 2300, 200),     # 10
        ],
        start=(0, 450),
    ),
}
WIRED = (6, 7, 8, 9, 10,)
for _i in WIRED:
    _d = dict(NEW_CIRCUITS[_i])
    _d["revisit"] = False
    TRACKS[_i] = _d
