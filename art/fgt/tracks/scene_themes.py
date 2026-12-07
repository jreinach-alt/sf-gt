#!/usr/bin/env python3
"""scene_themes.py — SUPERFORGE GT tracks: the six themes.

`build_scene(tdef, cl)` returns the Scene for one circuit: the theme paints
the ground, the scenery and the road in stack order. Everything is seeded by
the track id, so a scene is the same every time it is built.

Light comes from the north-west in every theme: painted shadows fall to the
south-east.
"""
from __future__ import annotations

import math

import numpy as np

import scene_core as SC
from scene_core import (ROAD, KERB, GRASS, SAND, WALL, START, PIT, DIRT, Scene, Fields,
                        disc, leaf, box, dilate, erode, smooth_mask, coarse, noise,
                        place, draw_road)

CELLS = SC.CELLS


def up2(m):
    return np.repeat(np.repeat(m, 2, axis=0), 2, axis=1)


def down2(m):
    return m.reshape(256, 2, 256, 2).mean(axis=(1, 3)) >= 0.5


def blocks(sc, material, mask):
    """draw whole tiles, no chamfers: a boundary that costs no tiles."""
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return
    # merge horizontal runs
    pad = np.zeros((mask.shape[0], 1), dtype=bool)
    edge = np.diff(np.concatenate([pad, mask, pad], axis=1).astype(np.int8), axis=1)
    ys, x0 = np.nonzero(edge == 1)
    _, x1 = np.nonzero(edge == -1)
    cell = SC.WORLD // mask.shape[0]
    polys = np.stack([np.stack([x0 * cell, ys * cell], 1),
                      np.stack([x1 * cell, ys * cell], 1),
                      np.stack([x1 * cell, (ys + 1) * cell], 1),
                      np.stack([x0 * cell, (ys + 1) * cell], 1)], axis=1)
    sc.add_polys(material, list(polys))


def common_road_mats(sc, tarmac, speck, line, kred, kwhite, chevron,
                     tarmac_art=None):
    sc.mat("tarmac", tarmac, ROAD)
    sc.mat("tarmac_speck", speck, ROAD)
    sc.mat("line", line, ROAD)
    sc.mat("kerb_a", kred, KERB)
    sc.mat("kerb_b", kwhite, KERB)
    sc.mat("start_w", "#f8f8f8", START)
    sc.mat("start_k", "#181820", START)
    sc.mat("chevron", chevron, ROAD)
    sc.mat("board", kwhite, GRASS)
    sc.mat("board_bar", kred, GRASS)
    L = {".": "tarmac", "o": "tarmac_speck", "a": "kerb_a", "b": "kerb_b",
         "W": "start_w", "K": "start_k"}
    tar = sc.art("tarmac", L, tarmac_art or """
        ........
        ...o....
        ........
        ......o.
        ........
        .o......
        ........
        ....o...""")
    start = sc.art("start", L, "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    kerb = sc.art("kerb", L, "\n".join(["aaaabbbb"] * 4 + ["bbbbaaaa"] * 4))
    return dict(tarmac=tar, kerb=kerb, start=start,
                line=sc.m("line"), grid=sc.m("line"), chevron=sc.m("chevron"),
                boards=(sc.m("board"), sc.m("board_bar")))


# ============================================================================
# 0  SUNSET BAY — an island coast road at evening
# ============================================================================
def palm_stamp(sc, fronds, shadow):
    """a palm from above, 24 x 24: eight fronds, a crown, a shadow to the SE."""
    c = 11.0
    sh = [leaf(c + 3, c + 3, 9.5, 5.0, a) for a in np.arange(8) * math.pi / 4 + 0.2]
    dark = [leaf(c, c, 10.5, 5.6, a) for a in np.arange(8) * math.pi / 4 + 0.2]
    lite = [leaf(c - 0.6, c - 0.6, 7.0, 2.6, a) for a in np.arange(8) * math.pi / 4 + 0.2]
    return [(shadow, sh), (fronds[0], dark), (fronds[1], lite),
            (fronds[2], [disc(c - 0.5, c - 0.5, 1.6, 8)])]


def theme_coast(sc, cl, F, rng):
    st = common_road_mats(sc, "#5c5864", "#545060", "#f0ece0", "#d84030", "#f4f0e8",
                          "#f0c030")
    for name, col, surf in [
        ("grass", "#6aa040", GRASS), ("grass_l", "#84b850", GRASS),
        ("grass_d", "#548c34", GRASS), ("flower", "#f0d060", GRASS),
        ("sand", "#e8c888", SAND), ("sand_d", "#d4b070", SAND), ("sand_l", "#f4dca4", SAND),
        ("foam", "#f8f4e8", SAND), ("surf", "#58c8c0", SAND),
        ("shallow", "#38b0b8", SAND), ("shallow_l", "#70d8d0", SAND),
        ("deep", "#2070a8", WALL), ("deep_d", "#185890", WALL),
        ("glint", "#f8a868", WALL), ("glint2", "#f8d0a0", WALL),
        ("barrier_w", "#e8e4d8", WALL), ("barrier_r", "#b4b0a8", WALL),
        ("palm_d", "#246838", WALL), ("palm_m", "#389048", WALL), ("palm_l", "#60b858", WALL),
        ("shade_g", "#4c8030", GRASS), ("shade_s", "#c4a068", SAND),
        ("roof", "#c86040", WALL), ("roof_d", "#a04830", WALL), ("roof_l", "#e08460", WALL),
        ("wall_w", "#f0e8d8", WALL), ("brolly_r", "#e04858", SAND),
        ("brolly_y", "#f8d048", SAND), ("brolly_b", "#4878d8", SAND),
        ("plank", "#a87848", WALL), ("plank_d", "#886038", WALL),
        ("hull", "#f4f4f4", WALL), ("rock", "#807870", WALL), ("rock_l", "#a8a098", WALL),
    ]:
        sc.mat(name, col, surf)
    L = {"g": "grass", "l": "grass_l", "d": "grass_d", "f": "flower",
         "s": "sand", "t": "sand_d", "u": "sand_l", "F": "foam", "c": "surf",
         "h": "shallow", "H": "shallow_l", "D": "deep", "E": "deep_d",
         "G": "glint", "J": "glint2", "w": "barrier_w", "r": "barrier_r",
         "R": "roof", "S": "roof_d", "T": "roof_l", "p": "plank", "q": "plank_d"}
    grass = sc.art("grass", L, """
        gggggggg
        ggglgggg
        gggggggg
        gggggdgg
        gggggggg
        glgggggg
        gggggggg
        ggggdggg""")
    meadow = sc.art("meadow", L, """
        gggggggg
        ggfggggg
        gggggglg
        gggggggg
        gggdgggg
        ggggggfg
        glgggggg
        gggggggg""")
    sand = sc.art("sand", L, """
        ssssssss
        sssuusss
        ssssssss
        tsssssss
        ssssssst
        ssssssss
        ssuussss
        ssssssss""")
    surf = sc.art("surf", L, """
        cccccccc
        cFFFcccc
        FcccFFcc
        cccccccF
        hhhhhhhh
        hhhFFFhh
        FFhhhhFF
        hhhhhhhh""")
    shallow = sc.art("shallow", L, """
        hhhhhhhh
        hhhhHHhh
        hhhhhhhh
        hhhhhhhh
        HHhhhhhh
        hhhhhhhh
        hhhhhhhh
        hhhhhhhh""")
    deep = sc.art("deep", L, """
        DDDDDDDD
        DDEEDDDD
        DDDDDDDD
        DDDDDDEE
        DDDDDDDD
        EEDDDDDD
        DDDDDDDD
        DDDDEEDD""")
    glint = sc.art("glint", L, """
        DDDDDDDD
        DGGGDDDD
        DDDDDDDD
        DDDDJJGD
        DDDDDDDD
        GGDDDDDD
        DDDDDDDD
        DDDGGJDD""")
    barrier = sc.art("barrier", L, "\n".join(["wwwwwwwwrrrrrrrr"] * 8 + ["rrrrrrrrwwwwwwww"] * 8))
    roof = sc.art("roof", L, """
        RRRRRRRR
        SSSSSSSS
        RRRRRRRR
        RRRRRRRR
        TTTTTTTT
        RRRRRRRR
        SSSSSSSS
        RRRRRRRR""")
    plank = sc.art("plank", L, """
        pppppppq
        pppppppq
        pppppppq
        qqqqqqqq
        pppqpppp
        pppqpppp
        pppqpppp
        qqqqqqqq""")

    # --- the island: land hugs the circuit, the sea is everything else ------
    n1 = noise(rng, period=6)
    n2 = noise(rng, period=5)
    land = np.where(F.inside, F.edge < 260 + 420 * n2,
                    F.edge < 76 + 300 * np.clip(n1 - 0.25, 0, 1) * F.soft)
    land |= dilate(F.zone, 4)
    land &= ~F.border
    land = up2(smooth_mask(down2(land), 2))
    sea = ~land
    beach = land & dilate(sea, 6) & ~dilate(F.zone, 1)
    wash = dilate(sea, 2)                          # 16 texels of surf on the shore
    shallow_m = dilate(sea, 2)
    deep_m = erode(sea, 6)
    sc.z = 0
    sc.add_rect(grass, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 2
    sc.add_mask(sand, down2(beach | wash), 16)
    sc.add_mask(sand, F.runoff, 8)
    sc.add_mask(surf, down2(wash), 16)
    sc.add_mask(shallow, down2(sea), 16)
    sc.add_mask(deep, down2(deep_m), 16)
    blocks(sc, barrier, F.barrier)

    # --- things -------------------------------------------------------------
    sc.z = 4
    occ = dilate(F.zone, 2) | F.border
    grass_ok = land & ~dilate(beach | sea, 1)
    sand_ok = erode(beach & land & ~wash, 1)
    # the harbour village: roofs behind the start straight's outside
    start_side = (~F.inside) & ((F.s < cl.start_straight - cl.start_at + 200)
                                | (F.s > cl.length - cl.start_at - 100))
    hut = [(sc.m("shade_g"), [box(3, 3, 26, 18)]), (sc.m("wall_w"), [box(0, 0, 24, 16)]),
           (roof, [box(1, 1, 23, 15)])]
    sc.add_stamps(hut, place(rng, grass_ok & start_side & (F.edge < 150), 4, 3, 0.55,
                             occ, lattice=(5, 4)))
    palm_g = palm_stamp(sc, [sc.m("palm_d"), sc.m("palm_m"), sc.m("palm_l")], sc.m("shade_g"))
    palm_s = palm_stamp(sc, [sc.m("palm_d"), sc.m("palm_m"), sc.m("palm_l")], sc.m("shade_s"))
    near = np.clip(1.0 - (F.edge - 50) / 160.0, 0.12, 1.0)
    sc.add_stamps(palm_g, place(rng, grass_ok, 3, 3, 0.55 * near, occ))
    sc.add_stamps(palm_s, place(rng, sand_ok, 3, 3, 0.10, occ))
    for col in ("brolly_r", "brolly_y"):
        brolly = [(sc.m("shade_s"), [disc(5.2, 5.2, 2.6, 10)]),
                  (sc.m(col), [disc(4, 4, 3.4, 10)]),
                  (sc.m("foam"), [disc(4, 4, 1.2, 6)])]
        sc.add_stamps(brolly, place(rng, sand_ok, 1, 1, 0.07, occ, lattice=(2, 2)))
    rock = [(sc.m("rock"), [disc(8, 8, 6, 9)]), (sc.m("rock_l"), [disc(6.8, 6.8, 3, 7)])]
    sc.add_stamps(rock, place(rng, erode(shallow_m & ~deep_m & sea, 1), 2, 2, 0.03, occ))
    boat = [(sc.m("deep_d"), [np.array([(3, 4), (9, 1), (15, 4), (15, 22), (3, 22)])]),
            (sc.m("hull"), [np.array([(2, 3), (8, 0), (14, 3), (14, 21), (2, 21)])]),
            (plank, [box(4, 6, 12, 18)])]
    sc.add_stamps(boat, place(rng, erode(deep_m, 3) & (F.edge < 520), 2, 3, 0.02, occ,
                              lattice=(6, 6)))
    # ground variety goes where nothing stands, in whole tiles: free
    sc.z = 1
    free = ~occ & ~dilate(F.zone, 2)
    blocks(sc, meadow, land & free & (noise(rng, period=12) > 0.6) & ~dilate(beach, 2))
    sc.z = 3
    blocks(sc, glint, erode(deep_m, 2) & free & (noise(rng, period=24, octaves=2) > 0.62))

    sc.z = 5
    st.update(kerb_rmax=600.0, chevron_rmax=320.0)
    draw_road(sc, cl, F, st)


def mats(sc, table):
    for name, col, surf in table:
        sc.mat(name, col, surf)


def s_between(F, cl, a, b):
    """tiles whose nearest centre-line point is between distances a and b
    from the start line (a may be negative: before the line)."""
    L = cl.length
    d = (F.s - a) % L
    return d < (b - a)


def on_start_straight(F, cl, trim=0.0):
    return s_between(F, cl, -cl.start_at + trim, cl.start_straight - cl.start_at - trim)


def shift(mask, dx, dy):
    return np.roll(np.roll(mask, dy, axis=0), dx, axis=1)


def round_tree(d, m, l, shadow, size=24):
    """a round canopy from above: three flat tones and a shadow to the SE."""
    c = size / 2 - 1.5
    r = size / 2 - 3.6
    return [(shadow, [disc(c + 3, c + 3, r, 14)]), (d, [disc(c, c, r + 0.5, 14)]),
            (m, [disc(c - 1, c - 1, r - 1.8, 12)]), (l, [disc(c - 2.4, c - 2.4, r - 4.8, 9)])]


def blossom_tree(d, m, l, shadow):
    """a cherry in bloom, 24 x 24: five lobes around a crown."""
    c = 10.5
    lob = [(c + 5.2 * math.cos(a), c + 5.2 * math.sin(a))
           for a in np.arange(5) * 2 * math.pi / 5 + 0.4]
    return [(shadow, [disc(c + 3, c + 3, 8.4, 14)]),
            (d, [disc(x, y, 4.9, 10) for x, y in lob] + [disc(c, c, 5, 10)]),
            (m, [disc(x - 0.8, y - 0.8, 3.5, 9) for x, y in lob] + [disc(c - 0.8, c - 0.8, 4, 9)]),
            (l, [disc(x - 1.6, y - 1.6, 1.7, 7) for x, y in lob[:4]])]


def star(cx, cy, r, n=8, rot=0.3, inner=0.5):
    out = [disc(cx, cy, r * inner, 8)]
    for k in range(n):
        a = rot + k * 2 * math.pi / n
        h = math.pi / n
        out.append(np.array([
            (cx + r * math.cos(a), cy + r * math.sin(a)),
            (cx + r * inner * math.cos(a + h), cy + r * inner * math.sin(a + h)),
            (cx + r * inner * math.cos(a - h), cy + r * inner * math.sin(a - h))]))
    return out


def pine_stamp(d, m, l, shadow):
    """a conifer from above, 24 x 24: tiers of pointed boughs."""
    c = 10.5
    return [(shadow, star(c + 3, c + 3, 9.5)), (d, star(c, c, 10.4)),
            (m, star(c - 0.5, c - 0.5, 6.8, rot=0.7)), (l, star(c - 1, c - 1, 3.4))]


# ============================================================================
# 1  PINE RIDGE — an alpine forest road
# ============================================================================
def theme_alpine(sc, cl, F, rng):
    st = common_road_mats(sc, "#50545c", "#484c54", "#f0f0e8", "#d83c30", "#f4f4ec",
                          "#f0c030")
    mats(sc, [
        ("grass", "#4c9840", GRASS), ("grass_l", "#68b050", GRASS), ("grass_d", "#3c8038", GRASS),
        ("bloom_y", "#f0e060", GRASS), ("bloom_p", "#e890b0", GRASS),
        ("gravel", "#b8a890", SAND), ("gravel_d", "#9c8c78", SAND), ("gravel_l", "#ccc0a8", SAND),
        ("pine_d", "#184830", WALL), ("pine_m", "#28683c", WALL), ("pine_l", "#40884c", WALL),
        ("pine_k", "#103424", WALL), ("shade", "#347034", GRASS),
        ("fence", "#8c6038", WALL), ("fence_l", "#b08050", WALL),
        ("rock", "#84848c", WALL), ("rock_l", "#a8a8b0", WALL), ("rock_d", "#5c5c68", WALL),
        ("lake", "#3878b8", WALL), ("lake_l", "#5c9cd4", WALL),
        ("shore", "#c8b890", SAND),
        ("snow", "#e8f0f8", GRASS), ("snow_d", "#c4d4e8", GRASS),
        ("roof", "#a04838", WALL), ("roof_d", "#803828", WALL), ("log", "#c89858", WALL),
    ])
    if cl.dirt_ranges:
        # (revisits) PINE RIDGE's logging road: packed forest earth, part of
        # the circuit (surface DIRT) — a warm mid brown, darker than the
        # gravel run-off and lighter than the tarmac, rutted lighter and
        # darker; its edge a dark berm where the tarmac has a line; the
        # corner chevrons on it the tarmac's paint, a step off in blue so the
        # render keeps them apart. Only on a layout with dirt: the first
        # visit's materials, and so its render, are untouched
        mats(sc, [
            ("dirt", "#76583c", DIRT), ("dirt_d", "#5a4230", DIRT), ("dirt_l", "#947456", DIRT),
            ("dirt_e", "#3a2a1e", DIRT),
            ("chevron_d", "#f0c038", DIRT),
        ])
    L = {"g": "grass", "l": "grass_l", "d": "grass_d", "y": "bloom_y", "p": "bloom_p",
         "v": "gravel", "w": "gravel_d", "u": "gravel_l", "D": "pine_d", "M": "pine_m",
         "L": "pine_l", "K": "pine_k", "f": "fence", "F": "fence_l", "a": "lake",
         "A": "lake_l", "s": "snow", "S": "snow_d", "R": "roof", "T": "roof_d",
         "h": "shore"}
    grass = sc.art("grass", L, """
        gggggggg
        gggggdgg
        gglggggg
        gggggggg
        gggggggl
        gdgggggg
        gggggggg
        gggglggg""")
    meadow = sc.art("meadow", L, """
        gggggggg
        ggyggggg
        ggggggdg
        gggggggg
        gggggpgg
        glgggggg
        ggggggyg
        gggggggg""")
    gravel = sc.art("gravel", L, """
        vvvvvvvv
        vvwvvvuv
        vvvvvvvv
        uvvvvwvv
        vvvvvvvv
        vvvuvvvv
        vwvvvvvw
        vvvvvvvv""")
    forest = sc.art("forest", L, """
        MMDMMLMM
        MDDDMMML
        DDKDMMMM
        MDDMMLMD
        MMMLLMDD
        LMMMLMDK
        MMDMMMMD
        MDDDMMMM""")
    forest2 = sc.art("forest2", L, """
        DDKDDMDD
        DKKKDDDM
        KKKKDDDD
        DKKDDMDK
        DDDMMDKK
        MDDDMDKK
        DDKDDDDK
        DKKKDDDD""")
    lake = sc.art("lake", L, """
        aaaaaaaa
        aaaaAAaa
        aaaaaaaa
        aaaaaaaa
        AAaaaaaa
        aaaaaaaa
        aaaaaAAa
        aaaaaaaa""")
    snow = sc.art("snow", L, """
        ssssssss
        sssSSsss
        ssssssss
        ssssssss
        Ssssssss
        ssssssSS
        ssssssss
        ssSsssss""")
    fence = sc.art("fence", L, "\n".join(["ffffFFFF"] * 4 + ["FFFFffff"] * 4))
    roof = sc.art("roof", L, """
        RRRRRRRR
        RRRRRRRR
        TTTTTTTT
        RRRRRRRR
        RRRRRRRR
        TTTTTTTT
        RRRRRRRR
        RRRRRRRR""")

    n1 = noise(rng, period=7)
    n2 = noise(rng, period=4)
    zone3 = dilate(F.zone, 3)
    # the tarn: the widest part of the infield
    far = np.where(F.inside & ~F.border, F.edge, 0.0)
    cy, cx = np.unravel_index(np.argmax(far), far.shape)
    dist = np.hypot(F.gx - (cx * 8 + 4), F.gy - (cy * 8 + 4))
    tarn = F.inside & (F.edge > 150) & (dist < 250 + 260 * (n2 - 0.5))
    tarn = up2(smooth_mask(down2(tarn), 1))
    wet = dilate(tarn, 4)
    woods = (~zone3) & ((n1 > 0.40) | (F.edge > 560)) & ~dilate(wet, 4)
    woods |= F.border
    woods = up2(smooth_mask(down2(woods), 1)) & ~dilate(F.zone, 2)
    woods16 = down2(woods)
    shade16 = (shift(woods16, 1, 1) | shift(woods16, 1, 0) | shift(woods16, 0, 1)) & ~woods16
    high = np.clip((1700.0 - F.gy) / 700.0, 0.0, 1.25)          # the north is the summit
    snowfield = (n2 * high > 0.50) & ~dilate(woods, 2) & ~zone3 & ~dilate(wet, 2)
    snowfield = up2(smooth_mask(down2(snowfield), 1))

    sc.z = 0
    sc.add_rect(grass, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 2
    sc.add_mask(gravel, F.runoff, 8)
    sc.add_mask(sc.m("shore"), down2(wet), 16)
    sc.add_mask(lake, down2(tarn), 16)
    sc.add_mask(snow, down2(snowfield), 16)
    sc.add_mask(sc.m("shade"), shade16 & ~down2(dilate(F.zone, 3) | wet | snowfield), 16)
    sc.add_mask(forest, woods16, 16)
    blocks(sc, fence, F.barrier)
    sc.z = 4
    occ = dilate(F.zone, 2) | F.border | woods | up2(shade16) | wet | dilate(snowfield, 1)
    cabin = [(sc.m("shade"), [box(3, 3, 26, 18)]), (sc.m("log"), [box(0, 0, 24, 16)]),
             (roof, [box(1, 1, 23, 15)])]
    sc.add_stamps(cabin, place(rng, on_start_straight(F, cl, 100) & (F.edge < 170), 4, 3,
                               0.5, occ, lattice=(6, 4)))
    pine = pine_stamp(sc.m("pine_d"), sc.m("pine_m"), sc.m("pine_l"), sc.m("shade"))
    near = np.clip(1.0 - (F.edge - 50) / 200.0, 0.10, 1.0)
    sc.add_stamps(pine, place(rng, ~occ, 3, 3, 0.6 * near, occ))
    rock = [(sc.m("shade"), [disc(9, 9, 6, 9)]), (sc.m("rock_d"), [disc(7.5, 7.5, 6.2, 9)]),
            (sc.m("rock"), [disc(7, 7, 4.8, 8)]), (sc.m("rock_l"), [disc(6, 6, 2.4, 6)])]
    sc.add_stamps(rock, place(rng, ~occ, 2, 2, 0.04, occ))
    sc.z = 1
    blocks(sc, meadow, ~dilate(occ, 1) & ~dilate(F.zone, 2) & (noise(rng, period=14) > 0.55))
    sc.z = 3
    blocks(sc, forest2, erode(woods, 2) & (noise(rng, period=20, octaves=2) > 0.55))
    sc.z = 5
    st.update(kerb_rmax=460.0, chevron_rmax=200.0)
    if cl.dirt_ranges:
        dirt = sc.art("dirt", {"D": "dirt", "k": "dirt_d", "L": "dirt_l"}, """
            DDDDkDDD
            DLDDDDDk
            DDDkDDDD
            DDDDDDLD
            kDDDDDDD
            DDDLDkDD
            DDDDDDDD
            DkDDDLDD""")
        st["dirt"] = (dirt, sc.m("dirt_e"))
        st["chevron_dirt"] = sc.m("chevron_d")
    draw_road(sc, cl, F, st)


# ============================================================================
# 2  NEON HARBOR — night streets between the docks
# ============================================================================
def theme_city(sc, cl, F, rng):
    st = common_road_mats(sc, "#2c3040", "#343848", "#c8d0e0", "#e83878", "#f0f0f8",
                          "#40e0f0")
    # (int11, the int10 audit-1 A1-6) the pavement — NEON HARBOR's painted
    # run-off, the one-tile strip between the road's edge and the walls —
    # is WALL: the owner's rule names run-off ("no grass, sand or run-off
    # line may beat the best clean line"), and as surface 6 (pit) the kernel
    # drove it as road, so a line over it was the quickest through the
    # corners. Given grass's surface it still paid (grass drags 5/256 a
    # tick: a few ticks' clip is cheap) — the walls stand right behind the
    # kerb instead, as at every other walled corner, so a line onto the
    # pavement is a wall slide (accepted: "No change needed to hitting the
    # wall behavior."). Its look is unchanged; no rival line or lane comes
    # within six texels of it, and the lines bake byte-identical
    mats(sc, [
        ("pave", "#586078", WALL), ("pave_l", "#707890", WALL),
        ("wall_k", "#141824", WALL), ("wall_m", "#38425c", WALL),
        ("lamp_c", "#40e8f0", WALL), ("lamp_m", "#f850b0", WALL),
        ("ground", "#1c2030", WALL), ("ground_l", "#262c40", WALL),
        ("lane", "#d8c060", ROAD),
        ("roofa", "#283048", WALL), ("roofa_l", "#38425c", WALL), ("win", "#f8e088", WALL),
        ("roofb", "#3a2c48", WALL), ("roofb_l", "#503c60", WALL), ("vent", "#8088a0", WALL),
        ("para", "#5a6480", WALL),
        ("neon_p", "#f850b0", WALL), ("neon_c", "#40e8f0", WALL), ("neon_y", "#f8e050", WALL),
        ("water", "#101830", WALL), ("water_l", "#20305c", WALL),
        ("refl_p", "#a03880", WALL), ("refl_c", "#2890a8", WALL),
        ("dock", "#404858", WALL), ("dock_l", "#586078", WALL), ("dock_y", "#c8a838", WALL),
        ("cont_r", "#c84838", WALL), ("cont_b", "#3868c0", WALL), ("cont_g", "#38a068", WALL),
        ("cont_o", "#e08830", WALL), ("cont_k", "#141824", WALL),
        ("crane", "#f0c838", WALL), ("crane_d", "#a88820", WALL),
    ])
    L = {"p": "pave", "P": "pave_l", "k": "wall_k", "m": "wall_m", "c": "lamp_c",
         "M": "lamp_m", "g": "ground", "G": "ground_l", "a": "roofa", "A": "roofa_l",
         "w": "win", "b": "roofb", "B": "roofb_l", "v": "vent", "e": "para",
         "W": "water", "X": "water_l", "r": "refl_p", "R": "refl_c", "d": "dock",
         "D": "dock_l", "y": "dock_y", "1": "cont_r", "2": "cont_b", "3": "cont_g",
         "4": "cont_o", "K": "cont_k", "n": "neon_p", "N": "neon_c"}
    pave = sc.art("pave", L, """
        pppppppP
        pppppppP
        pppppppP
        pppppppP
        pppppppP
        pppppppP
        pppppppP
        PPPPPPPP""")
    wall = sc.art("wall", L, "\n".join([
        "kkkkkkkkkkkkkkkk", "kmmmmmmkkmmmmmmk", "kmmmmmmkkmmmmmmk", "kmmccmmkkmmmmmmk",
        "kmmccmmkkmmmmmmk", "kmmmmmmkkmmmmmmk", "kmmmmmmkkmmmmmmk", "kkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkk", "kmmmmmmkkmmmmmmk", "kmmmmmmkkmmmmmmk", "kmmmmmmkkmmMMmmk",
        "kmmmmmmkkmmMMmmk", "kmmmmmmkkmmmmmmk", "kmmmmmmkkmmmmmmk", "kkkkkkkkkkkkkkkk"]))
    ground = sc.art("ground", L, """
        gggggggg
        gggggggg
        ggggGggg
        gggggggg
        gggggggg
        gGgggggg
        gggggggg
        gggggggg""")
    roofa = sc.art("roofa", L, """
        aaaaaaaa
        awwaaaaa
        awwaaAAa
        aaaaaAAa
        aaaaaaaa
        aaAAaaaa
        aaAAawwa
        aaaaaaaa""")
    roofb = sc.art("roofb", L, """
        bbbbbbbb
        bBBBBBBb
        bBbbbbBb
        bBbvvbBb
        bBbvvbBb
        bBbbbbBb
        bBBBBBBb
        bbbbbbbb""")
    roofc = sc.art("roofc", L, """
        aaaaaaaa
        aAAAAAAa
        aAaaaaAa
        aAannaAa
        aAannaAa
        aAaaaaAa
        aAAAAAAa
        aaaaaaaa""")
    para = sc.art("para", L, """
        eeeeeeee
        eaaaaaae
        eaaaaaae
        eaaaaaae
        eaaaaaae
        eaaaaaae
        eaaaaaae
        eeeeeeee""")
    water = sc.art("water", L, """
        WWWWWWWW
        WWXXXWWW
        WWWWWWWW
        WWWWWWXX
        WWWWWWWW
        XXWWWWWW
        WWWWWWWW
        WWWWXXWW""")
    glow = sc.art("glow", L, """
        WWWWWWWW
        WrrrWWWW
        WWWWWWWW
        WWWWRRRW
        WWWWWWWW
        WWrrWWWW
        WWWWWWWW
        RRWWWWrr""")
    dock = sc.art("dock", L, """
        dddddddD
        dddddddD
        dddddddD
        dddddddD
        dddddddD
        dddddddD
        dddddddD
        DDDDDDDD""")
    dockline = sc.art("dockline", L, """
        dddddddD
        dddddddD
        dddddddD
        yyyyyyyy
        yyyyyyyy
        dddddddD
        dddddddD
        DDDDDDDD""")
    conts = [sc.art(f"cont{c}", L, "\n".join(
        ["KKKKKKKK"] + [f"K{c}{c}K{c}{c}{c}K"] * 6 + ["KKKKKKKK"])) for c in "1234"]

    sc.z = 5
    st.update(kerb_rmax=120.0, chevron_rmax=120.0, outside=pave, dashes=sc.m("lane"),
              boards=None)
    R = draw_road(sc, cl, F, st)
    track = R["road"] | R["edge"] | R["shoulder"]
    ring = dilate(track, 1) & ~track
    clear = dilate(track, 2)

    n1 = noise(rng, period=5)
    by, bx = np.mgrid[0:CELLS, 0:CELLS]
    land = (F.edge < (330 + 320 * n1) * (0.35 + 0.65 * F.soft)) | F.inside
    # the waterfront: open harbour beyond the start straight's quay
    fwd = np.array([math.sin(cl.h[0]), -math.cos(cl.h[0])])
    rgt = np.array([math.cos(cl.h[0]), math.sin(cl.h[0])])
    out = -1.0 if cl.clockwise else 1.0          # the outside of the loop
    off = ((F.gx - cl.x[0]) * rgt[0] + (F.gy - cl.y[0]) * rgt[1]) * out
    land &= ~(off > 150)
    land &= ~F.border
    land = coarse(smooth_mask(coarse(land, 4), 1), 4) | clear
    sea = ~land
    quay = land & dilate(sea, 8) & ~clear
    street = ((bx % 14) < 2) | ((by % 11) < 2)
    built = land & ~street & ~clear & ~quay
    # (int9) the Warehouse split: the island between the two branches is one
    # walled warehouse — the track's own wall ring round it, a yard of
    # hazard stripes at its two noses, and its roof one block (no street
    # through it); a neon sign on the roof faces the fork
    br = cl.br[F.near]
    isl = (br > 0) & (np.abs(F.lat) < br - F.hw) & ~track
    wh = isl & ~clear
    built |= wh
    edge_b = built & ~erode(built, 1)
    kind = ((bx // 14) * 7 + (by // 11) * 13) % 5
    kind = np.where(wh, 2, kind)

    sc.z = 0
    sc.add_rect(water, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 1
    blocks(sc, glow, sea & dilate(land, 14) & (noise(rng, period=40, octaves=1) > 0.5))
    blocks(sc, ground, land)
    blocks(sc, dock, quay)
    blocks(sc, dockline, quay & ~dilate(sea, 1) & dilate(sea, 2))
    sc.z = 2
    blocks(sc, roofa, built & (kind < 2))
    blocks(sc, roofb, built & (kind >= 2) & (kind < 4))
    blocks(sc, roofc, built & (kind == 4))
    blocks(sc, para, edge_b)
    stacks = erode(quay, 1) & ((bx % 7) < 5) & ((by % 5) < 3) & \
        (noise(rng, period=30, octaves=1) > 0.42)
    pick = (bx // 7 * 3 + by // 5 * 5 + bx % 7 // 2) % 4
    for c in range(4):
        blocks(sc, conts[c], stacks & (pick == c))
    blocks(sc, wall, ring)
    # the island's noses: its yard (inside the wall ring, off the roof) within
    # 120 texels of either tip, striped
    yard = isl & ~ring & ~wh
    hazard = sc.art("hazard", dict(L, Y="neon_y"), """
        YYYYkkkk
        kYYYYkkk
        kkYYYYkk
        kkkYYYYk
        kkkkYYYY
        YkkkkYYY
        YYkkkkYY
        YYYkkkkY""")
    signs = []
    for sa, sb, _sp in cl.splits:
        tips = (F.s - sa) % cl.length
        mine = isl & (tips < sb - sa)
        ta, tb = tips[mine].min(), tips[mine].max()          # the island's two tips
        near_tip = (tips < ta + 120) | (tips > tb - 120)
        blocks(sc, hazard, yard & mine & near_tip)
        # the sign: on the roof's first whole tiles, square across the centre line
        cols = np.nonzero((wh & (tips < sb - sa)).any(axis=0))[0]
        rows = np.nonzero((wh & (tips < sb - sa)).any(axis=1))[0]
        if len(cols):
            j = cl.at_s(sa)
            fwd_x = math.sin(cl.h[j]) > 0.5
            x0 = (cols.min() + 1) * 8.0 if fwd_x else (cols.max() - 2) * 8.0
            y0 = float(np.round((rows.min() + rows.max() + 1) / 2.0) * 8.0 - 8.0)
            signs.append((x0, y0))
    sc.z = 4
    occ = ~(erode(built, 1)) | F.border
    for x0, y0 in signs:
        occ[int(y0) // 8 - 1:int(y0) // 8 + 3, int(x0) // 8 - 1:int(x0) // 8 + 4] = True
        sc.add_stamps([(sc.m("wall_k"), [box(0, 0, 24, 16)]), (sc.m("neon_c"), [box(1, 1, 23, 15)]),
                       (sc.m("wall_k"), [box(2, 2, 22, 14)]),
                       (sc.m("neon_y"), [np.array([(12, 3), (18, 7), (6, 7)], dtype=np.float32),
                                         np.array([(6, 9), (18, 9), (12, 13)], dtype=np.float32)])],
                      [(x0, y0)])
    for col in ("neon_p", "neon_c", "neon_y"):
        sign = [(sc.m("wall_k"), [box(0, 0, 16, 8)]), (sc.m(col), [box(1, 1, 15, 7)]),
                (sc.m("wall_k"), [box(3, 3, 13, 5)])]
        sc.add_stamps(sign, place(rng, ~occ & (F.edge < 260), 2, 1, 0.05, occ, lattice=(3, 2)))
    occ2 = ~(erode(quay, 1) & ~stacks) | F.border
    crane = [(sc.m("crane_d"), [box(1, 0, 4, 48), box(20, 0, 23, 48)]),
             (sc.m("crane"), [box(0, 0, 3, 48), box(19, 0, 22, 48), box(0, 18, 22, 22),
                              box(8, 8, 14, 40)]),
             (sc.m("wall_k"), [box(9, 20, 13, 30)])]
    sc.add_stamps(crane, place(rng, ~occ2, 3, 6, 0.25, occ2, lattice=(9, 8)))


# ============================================================================
# 3  RED MESA — desert canyon
# ============================================================================
def theme_desert(sc, cl, F, rng):
    st = common_road_mats(sc, "#4c4850", "#444048", "#f0e8d0", "#d84030", "#f4ecd8",
                          "#f8d040")
    mats(sc, [
        ("pan", "#c87840", GRASS), ("pan_l", "#d88c50", GRASS), ("pan_d", "#b06834", GRASS),
        ("sand", "#ecc878", SAND), ("sand_d", "#d8b060", SAND), ("sand_l", "#f8dc98", SAND),
        ("mesa_s", "#7c3c24", WALL), ("cliff", "#a04828", WALL), ("cliff_d", "#883820", WALL),
        ("top", "#c86438", WALL), ("top_l", "#dc7c48", WALL), ("top_h", "#eca060", WALL),
        ("rockb", "#944c30", WALL), ("rockb_l", "#b86c44", WALL),
        ("cactus_d", "#2c6c3c", WALL), ("cactus", "#48984c", WALL), ("cactus_l", "#78c068", WALL),
        ("shade", "#985c30", GRASS), ("scrub", "#7c8848", GRASS), ("scrub_d", "#5c6c38", GRASS),
        ("bone", "#f0e8d8", GRASS),
        # (int9) the dry wash: packed earth, part of the circuit (surface
        # DIRT) — a cooler, darker brown than the pan beside it and lighter
        # than the tarmac, its edge a dark berm where the tarmac has a line.
        # (int10) a step darker and greyer (luma ~88 against the pan's ~137;
        # int9's ~98) and its berm darker: at a distance in Mode 7 the int9
        # brown ran into the pan and the cliff shade
        ("dirt", "#6c5044", DIRT), ("dirt_d", "#4c382e", DIRT), ("dirt_l", "#8a6c58", DIRT),
        ("dirt_e", "#34241c", DIRT),
        # (int10) the corner chevrons on the dirt: the tarmac's paint (one
        # step off it in blue, so the render keeps them apart) on surface DIRT
        ("chevron_d", "#f8d048", DIRT),
    ])
    L = {"p": "pan", "l": "pan_l", "d": "pan_d", "s": "sand", "t": "sand_d", "u": "sand_l",
         "c": "cliff", "C": "cliff_d", "T": "top", "U": "top_l", "H": "top_h",
         "r": "rockb", "R": "rockb_l", "b": "scrub", "B": "scrub_d", "m": "mesa_s",
         "D": "dirt", "k": "dirt_d", "L": "dirt_l"}
    dirt = sc.art("dirt", L, """
        DDDkDDDD
        DLDDDDkD
        DDDDLDDD
        kDDDDDDD
        DDDDDkDL
        DDLDDDDD
        DkDDDDLD
        DDDDkDDD""")
    pan = sc.art("pan", L, """
        pppppppp
        ppppdppp
        pplppppp
        pppppppp
        ppppppld
        pdpppppp
        pppppppp
        ppplpppp""")
    scrub = sc.art("scrub", L, """
        pppppppp
        ppbbpppp
        pbBbpppp
        ppbppppp
        pppppbbp
        ppppbBbp
        pdpppbpp
        pppppppp""")
    cracked = sc.art("cracked", L, """
        pppdpppp
        pppdpppp
        ddddpppp
        pppddddd
        pppdpppp
        lppdpppp
        pppdpplp
        pppdpppp""")
    sand = sc.art("sand", L, """
        ssssssss
        suussssu
        sssstsss
        ssssssss
        tsssssss
        sssuusss
        ssssssst
        ssssssss""")
    cliff = sc.art("cliff", L, """
        cccccccc
        CCCCCCCC
        cccccccc
        cccccccc
        CCCCCCCC
        CCCCCCCC
        cccccccc
        mmmmmmmm""")
    top = sc.art("top", L, """
        TTTTTTTT
        TTUTTTTT
        TTTTTTcT
        TTTTTTTT
        TcTTTUTT
        TTTTTTTT
        TTTTTTTT
        TTTUTTTT""")
    top2 = sc.art("top2", L, """
        UUUUUUUU
        UUUHHUUU
        UUUUUUUU
        UTUUUUUU
        UUUUUUHU
        UUUUUUUU
        UUHUUUUU
        UUUUUTUU""")
    rockb = sc.art("rockb", L, """
        mrrrrrrm
        rRRRrrrr
        rRRrrrrr
        rRrrrrrm
        rrrrrrmm
        rrrrrmmm
        rrrmmmmm
        mmmmmmmm""")

    n1 = noise(rng, period=6)
    n2 = noise(rng, period=12)
    zone4 = dilate(F.zone, 4)
    mesa = (~zone4) & (n1 * F.soft > 0.54)
    # the Narrows: canyon walls right up against the chicane
    for i, p in enumerate(cl.pieces):
        if p.kind == "A" and p.radius <= 90:
            a, b = cl.piece_range(i)
            mesa |= s_between(F, cl, a - 200, b + 200) & ~dilate(F.zone, 1) & (F.edge < 230)
    mesa &= ~F.border
    m16 = smooth_mask(down2(mesa), 1) & ~down2(dilate(F.zone, 1))
    sh16 = (shift(m16, 1, 1) | shift(m16, 1, 0) | shift(m16, 0, 1) | m16)
    t16 = erode(m16, 1)
    t2_16 = erode(m16, 3)

    sc.z = 0
    sc.add_rect(pan, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 2
    sc.add_mask(sand, F.runoff, 8)
    sc.add_mask(sc.m("mesa_s"), sh16, 16)
    sc.add_mask(cliff, m16, 16)
    sc.add_mask(top, t16, 16)
    sc.add_mask(top2, t2_16, 16)
    blocks(sc, rockb, F.barrier)
    sc.z = 4
    occ = dilate(F.zone, 2) | F.border | dilate(up2(sh16), 1)
    cact = [(sc.m("shade"), [disc(9.5, 9.5, 4.2, 9), box(8, 8, 15, 11)]),
            (sc.m("cactus_d"), [disc(7, 7, 4.2, 10), box(1, 5.5, 13, 8.5), box(5.5, 1, 8.5, 13)]),
            (sc.m("cactus"), [disc(6.6, 6.6, 3, 9), box(2, 6, 12, 7.6), box(6, 2, 7.6, 12)]),
            (sc.m("cactus_l"), [disc(6, 6, 1.3, 6)])]
    near = np.clip(1.0 - (F.edge - 50) / 220.0, 0.08, 1.0)
    sc.add_stamps(cact, place(rng, ~occ, 2, 2, 0.30 * near * F.soft, occ, lattice=(3, 3)))
    boulder = [(sc.m("shade"), [disc(9, 9, 6, 9)]), (sc.m("cliff_d"), [disc(7.5, 7.5, 6.2, 9)]),
               (sc.m("top"), [disc(7, 7, 4.8, 8)]), (sc.m("top_h"), [disc(6, 6, 2.2, 6)])]
    sc.add_stamps(boulder, place(rng, ~occ, 2, 2, 0.05, occ))
    sc.z = 1
    free = ~occ & ~dilate(F.zone, 2)
    blocks(sc, scrub, free & (n2 > 0.56))
    blocks(sc, cracked, free & (n2 < 0.36))
    sc.z = 5
    st.update(kerb_rmax=300.0, chevron_rmax=200.0)
    if cl.dirt_ranges:
        st["dirt"] = (dirt, sc.m("dirt_e"))
        st["chevron_dirt"] = sc.m("chevron_d")
    draw_road(sc, cl, F, st)


# ============================================================================
# 4  SAKURA RING — a speedway in a blossom park
# ============================================================================
def theme_park(sc, cl, F, rng):
    st = common_road_mats(sc, "#585c68", "#505460", "#f4f4f0", "#e85888", "#f8f8f8",
                          "#f8e050")
    mats(sc, [
        ("grass", "#58b048", GRASS), ("grass_l", "#74c85c", GRASS), ("grass_d", "#489c3c", GRASS),
        ("petal", "#f8b8d0", GRASS), ("gravel", "#d8c8a0", SAND), ("gravel_d", "#c0ac84", SAND),
        ("saku_d", "#d06898", WALL), ("saku_m", "#f090b8", WALL), ("saku_l", "#f8c8dc", WALL),
        ("shade", "#3c8c38", GRASS),
        ("wall_w", "#f0f0f0", WALL), ("wall_g", "#b8bcc8", WALL),
        ("pond", "#4090c8", SAND), ("pond_l", "#70b4e4", SAND), ("koi", "#f08840", SAND),
        ("lily", "#58a850", SAND), ("stone", "#c8c0b0", GRASS), ("stone_d", "#a8a090", GRASS),
        ("path", "#dcc898", GRASS), ("path_d", "#c4ac7c", GRASS),
        ("roof_t", "#2c6468", WALL), ("roof_l", "#40888c", WALL), ("ridge", "#c83838", WALL),
        ("crowd_r", "#e04848", WALL), ("crowd_b", "#4878d8", WALL), ("crowd_y", "#f8e050", WALL),
        ("crowd_w", "#f0f0f0", WALL), ("stand", "#687080", WALL), ("stand_l", "#d8dce8", WALL),
    ])
    L = {"g": "grass", "l": "grass_l", "d": "grass_d", "p": "petal", "v": "gravel",
         "w": "gravel_d", "W": "wall_w", "G": "wall_g", "a": "pond", "A": "pond_l",
         "k": "koi", "y": "lily", "s": "stone", "S": "stone_d", "h": "path", "H": "path_d",
         "t": "roof_t", "T": "roof_l", "r": "ridge", "1": "crowd_r", "2": "crowd_b",
         "3": "crowd_y", "4": "crowd_w", "b": "stand", "B": "stand_l"}
    grass = sc.art("grass", L, """
        gggggggg
        gglggggg
        gggggggg
        ggggggdg
        gggggggg
        gggglggg
        gdgggggg
        gggggggg""")
    petals = sc.art("petals", L, """
        gggggggg
        ggpggggg
        ggggggpg
        gggggggg
        gpggpggg
        gggggggg
        ggggggpg
        gggpgggg""")
    lawn = sc.art("lawn", L, """
        llllllll
        llllllll
        llllglll
        llllllll
        llllllll
        lgllllll
        llllllll
        llllllll""".replace(" ", "l"))
    gravel = sc.art("gravel", L, """
        vvvvvvvv
        vvwvvvvv
        vvvvvvwv
        vvvvvvvv
        vvvvwvvv
        wvvvvvvv
        vvvvvvvv
        vvvwvvvv""")
    wall = sc.art("wall", L, """
        WWWWWWWW
        WWWWWWWW
        WWWWWWWW
        WWWWWWWW
        WWWWWWWW
        WWWWWWWW
        GGGGGGGG
        GGGGGGGG""")
    pond = sc.art("pond", L, """
        aaaaaaaa
        aaaaAAaa
        aaaaaaaa
        aaaaaaaa
        aAAaaaaa
        aaaaaaaa
        aaaaaaAa
        aaaaaaaa""")
    koi = sc.art("koi", L, """
        aaaaaaaa
        aakkaaaa
        aaaaaaaa
        aaaaayya
        aaaaayya
        akaaaaaa
        akaaaaaa
        aaaaaaaa""")
    path = sc.art("path", L, """
        hhhhhhhh
        hhhHhhhh
        hhhhhhhh
        hhhhhhHh
        hhhhhhhh
        hHhhhhhh
        hhhhhhhh
        hhhhHhhh""")
    crowd = sc.art("crowd", L, """
        b1b2b3b4
        bbbbbbbb
        3b4b1b2b
        bbbbbbbb
        b2b3b4b1
        bbbbbbbb
        4b1b2b3b
        bbbbbbbb""")
    standroof = sc.art("standroof", L, """
        BBBBBBBB
        BBBBBBBB
        bbbbbbbb
        BBBBBBBB
        BBBBBBBB
        BBBBBBBB
        bbbbbbbb
        BBBBBBBB""")
    teahouse = sc.art("teahouse", L, """
        tttttttt
        TTTTTTTT
        tttttttt
        tttttttt
        TTTTTTTT
        tttttttt
        tttttttt
        TTTTTTTT""")

    n1 = noise(rng, period=6)
    n2 = noise(rng, period=16)
    zone3 = dilate(F.zone, 3)
    # the garden pond in the middle of the infield
    pond_m = F.inside & (F.edge > 380 + 220 * n1)
    pond_m = up2(smooth_mask(down2(pond_m), 2))
    bank = dilate(pond_m, 2)
    # a promenade ring inside the circuit and one outside
    prom = ((F.inside & (F.edge >= 150) & (F.edge < 172))
            | (~F.inside & (F.edge >= 150) & (F.edge < 172))) & ~bank & ~F.border
    stand_zone = (~F.inside) & on_start_straight(F, cl, 160)
    stands = stand_zone & (F.edge >= 56) & (F.edge < 120)
    roofs = stand_zone & (F.edge >= 120) & (F.edge < 136)
    barrier = F.barrier & ~dilate(stands, 1)

    sc.z = 0
    sc.add_rect(grass, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 2
    sc.add_mask(gravel, F.runoff, 8)
    sc.add_mask(sc.m("stone"), down2(bank), 16)
    sc.add_mask(pond, down2(pond_m), 16)
    sc.add_mask(path, prom, 8)
    blocks(sc, wall, barrier)
    blocks(sc, crowd, stands)
    blocks(sc, standroof, roofs)
    blocks(sc, sc.m("stand"), stand_zone & (F.edge >= 48) & (F.edge < 56))
    sc.z = 4
    occ = dilate(F.zone, 2) | F.border | bank | dilate(prom, 1) | dilate(stands | roofs, 2)
    house = [(sc.m("shade"), [box(3, 3, 34, 26)]), (sc.m("stone_d"), [box(0, 0, 32, 24)]),
             (teahouse, [box(1, 1, 31, 23)]), (sc.m("ridge"), [box(1, 11, 31, 13)])]
    sc.add_stamps(house, place(rng, ~occ & dilate(bank, 8), 5, 4, 0.5, occ, lattice=(16, 12)))
    tree = blossom_tree(sc.m("saku_d"), sc.m("saku_m"), sc.m("saku_l"), sc.m("shade"))
    avenue = dilate(prom, 5) | (F.edge < 110)
    sc.add_stamps(tree, place(rng, ~occ & avenue, 3, 3, 0.8, occ, jitter=False))
    sc.add_stamps(tree, place(rng, ~occ, 3, 3, np.where(n2 > 0.5, 0.55, 0.04) * F.soft, occ))
    lantern = [(sc.m("shade"), [disc(5, 5, 2.4, 8)]), (sc.m("stone_d"), [disc(4, 4, 2.6, 8)]),
               (sc.m("stone"), [disc(3.7, 3.7, 1.4, 6)])]
    sc.add_stamps(lantern, place(rng, ~occ & dilate(prom, 3), 1, 1, 0.08, occ, lattice=(3, 3)))
    sc.z = 1
    free = ~occ & ~dilate(F.zone, 2)
    blocks(sc, petals, free & (noise(rng, period=18) > 0.45))
    blocks(sc, lawn, free & (noise(rng, period=9) < 0.30))
    sc.z = 3
    blocks(sc, koi, erode(pond_m, 2) & (noise(rng, period=40, octaves=1) > 0.62))
    sc.z = 5
    st.update(kerb_rmax=200.0, chevron_rmax=120.0)
    draw_road(sc, cl, F, st)


# ============================================================================
# 5  GRAND CIRCUIT — a purpose-built grand prix track
# ============================================================================
def theme_gp(sc, cl, F, rng):
    st = common_road_mats(sc, "#54565e", "#4c4e56", "#f4f4f4", "#d83030", "#f4f4f4",
                          "#f8d040")
    mats(sc, [
        ("grass", "#4ca844", GRASS), ("grass_l", "#64bc54", GRASS), ("grass_d", "#3c9038", GRASS),
        ("mow", "#5cb850", GRASS), ("mow_l", "#74c864", GRASS),
        ("gravel", "#d8c8a0", SAND), ("gravel_d", "#bca880", SAND), ("gravel_l", "#e8dcbc", SAND),
        ("tyre_r", "#c83030", WALL), ("tyre_w", "#e8e8e8", WALL), ("tyre_k", "#202028", WALL),
        ("crowd_r", "#e04848", WALL), ("crowd_b", "#4878d8", WALL), ("crowd_y", "#f8e050", WALL),
        ("crowd_w", "#f0f0f0", WALL), ("stand", "#687080", WALL), ("stand_l", "#d8dce8", WALL),
        ("pit_r", "#c8ccd8", WALL), ("pit_d", "#9ca0b0", WALL), ("pit_b", "#3060b8", WALL),
        ("apron", "#6c707c", PIT), ("apron_l", "#f0d040", PIT), ("apron_d", "#60646e", PIT),
        ("tree_d", "#246838", WALL), ("tree_m", "#389048", WALL), ("tree_l", "#60b858", WALL),
        ("shade", "#347c34", GRASS),
        ("park", "#5c606c", WALL), ("car_r", "#d04040", WALL), ("car_b", "#4070d0", WALL),
        ("car_w", "#e8e8e8", WALL), ("post", "#f08020", WALL),
    ])
    L = {"g": "grass", "l": "grass_l", "d": "grass_d", "m": "mow", "M": "mow_l",
         "v": "gravel", "w": "gravel_d", "u": "gravel_l", "r": "tyre_r", "W": "tyre_w",
         "k": "tyre_k", "1": "crowd_r", "2": "crowd_b", "3": "crowd_y", "4": "crowd_w",
         "b": "stand", "B": "stand_l", "p": "pit_r", "P": "pit_d", "q": "pit_b",
         "a": "apron", "y": "apron_l", "A": "apron_d", "c": "park", "R": "car_r",
         "U": "car_b", "V": "car_w"}
    grass = sc.art("grass", L, """
        gggggggg
        ggggglgg
        gggggggg
        ggdggggg
        gggggggg
        gggggggd
        glgggggg
        gggggggg""")
    mow = sc.art("mow", L, """
        mmmmmmmm
        mmmmmMmm
        mmmmmmmm
        mmgmmmmm
        mmmmmmmm
        mmmmmmmg
        mMmmmmmm
        mmmmmmmm""")
    gravel = sc.art("gravel", L, """
        vvvvvvvv
        vvwvvvuv
        vvvvvvvv
        uvvvvwvv
        vvvvvvvv
        vvvuvvvv
        vwvvvvvw
        vvvvvvvv""")
    tyres = sc.art("tyres", L, "\n".join([
        "kkkkkkkkkkkkkkkk", "krrkkrrkkWWkkWWk", "krrkkrrkkWWkkWWk", "kkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkk", "krrkkrrkkWWkkWWk", "krrkkrrkkWWkkWWk", "kkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkk", "kWWkkWWkkrrkkrrk", "kWWkkWWkkrrkkrrk", "kkkkkkkkkkkkkkkk",
        "kkkkkkkkkkkkkkkk", "kWWkkWWkkrrkkrrk", "kWWkkWWkkrrkkrrk", "kkkkkkkkkkkkkkkk"]))
    crowd = sc.art("crowd", L, """
        b1b2b3b4
        bbbbbbbb
        3b4b1b2b
        bbbbbbbb
        b2b3b4b1
        bbbbbbbb
        4b1b2b3b
        bbbbbbbb""")
    standroof = sc.art("standroof", L, """
        BBBBBBBB
        BBBBBBBB
        bbbbbbbb
        BBBBBBBB
        BBBBBBBB
        BBBBBBBB
        bbbbbbbb
        BBBBBBBB""")
    pitroof = sc.art("pitroof", L, """
        pppppppP
        pppppppP
        pppppppP
        pqqqqqpP
        pqqqqqpP
        pppppppP
        pppppppP
        PPPPPPPP""")
    pitwall = sc.art("pitwall", L, """
        WWWWqqqq
        WWWWqqqq
        WWWWqqqq
        WWWWqqqq
        qqqqWWWW
        qqqqWWWW
        qqqqWWWW
        qqqqWWWW""")
    apron = sc.art("apron", L, """
        aaaaaaaa
        aaaaAaaa
        aaaaaaaa
        aAaaaaaa
        aaaaaaaa
        aaaaaaAa
        aaaaaaaa
        aaAaaaaa""")
    apronline = sc.art("apronline", L, """
        aaayyaaa
        aaayyaaa
        aaayyaaa
        aaayyaaa
        aaayyaaa
        aaayyaaa
        aaayyaaa
        aaayyaaa""")
    carpark = sc.art("carpark", L, """
        cccccccc
        cRRRcUUc
        cRRRcUUc
        cccccUUc
        cccccccc
        cVVcRRRc
        cVVcRRRc
        cVVccccc""")

    n1 = noise(rng, period=8)
    by, bx = np.mgrid[0:CELLS, 0:CELLS]
    ss = on_start_straight(F, cl, 220)
    pit_zone = F.inside & ss
    pit_wall = pit_zone & (F.edge >= 8) & (F.edge < 16)
    pit_lane = pit_zone & (F.edge >= 16) & (F.edge < 48)
    pit_roof = pit_zone & (F.edge >= 48) & (F.edge < 96)
    stand_zone = (~F.inside) & on_start_straight(F, cl, 120)
    stands = stand_zone & (F.edge >= 56) & (F.edge < 112)
    roofs = stand_zone & (F.edge >= 112) & (F.edge < 128)
    # a bank of spectators outside every hairpin
    hair = np.zeros((CELLS, CELLS), dtype=bool)
    for i, p in enumerate(cl.pieces):
        if p.kind == "A" and p.radius <= 90:
            a, b = cl.piece_range(i)
            hair |= s_between(F, cl, a - 40, b + 40) & F.outside_corner
    zone1 = dilate(F.zone, 1)
    hair_st = hair & ~zone1 & dilate(F.zone, 7)
    hair_rf = hair & ~zone1 & ~dilate(F.zone, 7) & dilate(F.zone, 9)
    built = pit_wall | pit_lane | pit_roof | stands | roofs
    barrier = F.barrier & ~dilate(built, 1)

    sc.z = 0
    sc.add_rect(grass, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 2
    sc.add_mask(gravel, F.runoff, 8)
    blocks(sc, tyres, barrier)
    blocks(sc, pitwall, pit_wall)
    blocks(sc, apron, pit_lane)
    blocks(sc, apronline, pit_zone & (F.edge >= 40) & (F.edge < 48))
    blocks(sc, pitroof, pit_roof)
    blocks(sc, sc.m("stand"), stand_zone & (F.edge >= 48) & (F.edge < 56))
    blocks(sc, crowd, stands | hair_st)
    blocks(sc, standroof, roofs | hair_rf)
    sc.z = 4
    occ = dilate(F.zone, 2) | F.border | dilate(built | hair_st | hair_rf, 2)
    lot = (~F.inside) & s_between(F, cl, -cl.start_at, cl.start_straight - cl.start_at) \
        & (F.edge >= 150) & (F.edge < 260) & ~occ
    lot = coarse(lot, 4)
    occ |= dilate(lot, 1)
    tree = round_tree(sc.m("tree_d"), sc.m("tree_m"), sc.m("tree_l"), sc.m("shade"))
    sc.add_stamps(tree, place(rng, ~occ, 3, 3, np.where(n1 > 0.52, 0.65, 0.05) * F.soft, occ))
    post = [(sc.m("shade"), [box(2, 2, 8, 8)]), (sc.m("post"), [box(1, 1, 7, 7)]),
            (sc.m("tyre_w"), [box(3, 3, 5, 5)])]
    sc.add_stamps(post, place(rng, dilate(F.zone, 3) & ~dilate(F.zone, 2) & ~occ, 1, 1, 0.05,
                              occ, lattice=(2, 2)))
    sc.z = 1
    free = ~occ & ~dilate(F.zone, 2)
    blocks(sc, mow, free & (((bx + by) // 6) % 2 == 0))
    blocks(sc, carpark, lot)
    sc.z = 5
    st.update(kerb_rmax=300.0, chevron_rmax=160.0)
    draw_road(sc, cl, F, st)



# ============================================================================
# fallback: plain grass (themes not painted yet)
# ============================================================================
def theme_plain(sc, cl, F, rng):
    st = common_road_mats(sc, "#58585c", "#505054", "#f0f0f0", "#d83030", "#f4f4f4",
                          "#f0c030")
    sc.mat("grass", "#58a040", GRASS)
    sc.mat("grass_l", "#70b850", GRASS)
    sc.mat("sand", "#e0c080", SAND)
    sc.mat("barrier", "#d0d0d0", WALL)
    L = {"g": "grass", "l": "grass_l"}
    grass = sc.art("grass", L, """
        gggggggg
        ggglgggg
        gggggggg
        gggggggg
        gggggggg
        glgggggg
        gggggggg
        gggggggg""")
    sc.add_rect(grass, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 2
    sc.add_mask(sc.m("sand"), F.runoff, 8)
    blocks(sc, sc.m("barrier"), F.barrier)
    sc.z = 5
    draw_road(sc, cl, F, st)


THEMES = {"coast": theme_coast, "alpine": theme_alpine, "city": theme_city,
          "desert": theme_desert, "park": theme_park, "gp": theme_gp}

# (new tracks) one module per new theme — art/fgt/tracks/theme_<name>.py with a
# `theme(sc, cl, F, rng)` — so the five can be painted side by side; a theme
# whose module is not written yet falls back to theme_plain (build_scene)
import importlib as _importlib                                   # noqa: E402
for _n in ("airport", "oldtown", "autumn", "dam", "glacier"):
    try:
        THEMES[_n] = _importlib.import_module("theme_" + _n).theme
    except ModuleNotFoundError as _e:
        if _e.name != "theme_" + _n:
            raise


def build_scene(tdef, cl):
    sc = Scene()
    rng = np.random.default_rng(1000 + tdef.get("circuit", tdef["id"]))   # (revisits) a layout keeps its circuit's scenery
    F = Fields(cl, **tdef.get("fields", {}))
    THEMES.get(tdef["theme"], theme_plain)(sc, cl, F, rng)
    return sc
