#!/usr/bin/env python3
"""opening_sound.py - the opening's one track (docs/fgt/opening_spec.md): the logo, the film, the hand-over.

    opening_sound.py OUT.wav [--stems DIR]

LAST LIGHT's band, tune and effects (film_sound.py), arranged again for 126 beats at 172 BPM. Beat 0 is the roll's first
frame, beat 10 the film's picture 0, beat 126 the title. Bars start on 2, 6, 10 ... 126, where the film cuts.

    0-10    the logo      four soft ticks a turn; the stop; the hook's first three notes, slowly
    10-18   the rim       E minor, dark: a drone, the pulse gathers
    18-26   ignition      the riff, half the band, then the band
    26-34   the grid      held breath, five lights
    34-42   launch        the riff
    42-58   the fight     the hook, E minor: Em C G D
    58-62   the tunnel    bass and drums alone
    62-74   the old town  C G D, major, the lead singing
    74-86   the ice       half time: Em C D
    86-94   the dam       the riff; the shove stops the band dead; D7
    94-110  the sunset    the hook, up to G minor: Gm Eb Bb F (all chords of the title song)
    110-118 the stop      Ab Bb, then G: the title's own way home
    118-126 the title song's intro, on the console's sound chip; here a low C and G, going out
"""
import sys

import numpy as np

import film_sound as F
import opening_cut as C
from film_sound import (BEAT, HOOK, RX, SR, Mix, bass, bell, bp, chorus, crash, drums, engine, guitar, hat, hiss, kick, lead, lift,
                        lights, lp, pad, rails, riff, riser, scrape, seq, shift, snare, squeal, thump, tom, verse, whoosh)

BEATS = C.LOGO_BEATS + C.TOTAL                  # 126
SEC = BEATS * BEAT
MUSIC = .92                                     # the band against the effects, as in LAST LIGHT
SCALE = .445                                    # the track's level: the loudness the title song has on the console
DRIVE = .85                                     # into the soft ceiling (LAST LIGHT: 1.12): there is headroom, so more punch
SOFTEN = .38


def music():
    m = Mix(SEC)
    # --- the logo: the hook's head, in its own rhythm at half speed, over a low fifth. It is not finished here.
    kick(m, 4 * BEAT, .55)
    pad(m, ["e2", "b2"], 4 * BEAT, 6 * BEAT, .9, 420, .25)
    pad(m, ["e3", "g3", "b3"], 4.5 * BEAT, 4.5 * BEAT, .6, 800, .7)
    for q, k, v in ((4, "e4", .85), (5.5, "g4", .75), (6, "b4", .85)):
        bell(m, k, q * BEAT, v, .25)
        bell(m, shift(k, -12), q * BEAT, v * .6, .25)
    # --- the rim: the same fifth, and a pulse that gathers as the light does
    pad(m, ["e2", "b2"], 10 * BEAT, 8 * BEAT, 1.2, 420, .8)
    pad(m, ["g3"], 13 * BEAT, 5 * BEAT, .5, 800, 1.2)
    for i in range(24):
        bass(m, "e2", (12 + i * .25) * BEAT, .2 * BEAT, .12 + .5 * (i / 24) ** 1.4)
    for q in (14, 15, 16, 17):
        kick(m, q * BEAT, .5 + .1 * (q - 14))
    riser(m, 14 * BEAT, 4 * BEAT, .7)
    # --- ignition, burnout: the riff, bass first, then the guitars
    crash(m, 18 * BEAT, .7)
    riff(m, 18, RX, g=False)
    for q in range(4):
        kick(m, (18 + q) * BEAT, .85)
        hat(m, (18.5 + q) * BEAT, .8)
    snare(m, 21.5 * BEAT, .6)
    snare(m, 21.75 * BEAT, .7)
    riff(m, 22, RX)
    drums(m, 22)
    # --- the grid: held breath
    for b in range(26, 34):
        bass(m, "e2", b * BEAT, .3 * BEAT, .75)
        guitar(m, "e2", (b + .5) * BEAT, .2 * BEAT, .5, mute=True)
        hat(m, b * BEAT, .6)
        if b < 32:
            kick(m, b * BEAT, .6)
    pad(m, ["e3", "b3"], 26 * BEAT, 7.5 * BEAT, .5, 900, 1.5)
    for i in range(8):
        snare(m, (32 + i * .25) * BEAT, .22 + .07 * i)
    riser(m, 30 * BEAT, 4 * BEAT, 1.1)
    # --- green
    riff(m, 34, RX)
    drums(m, 34, top=True)
    riff(m, 38, RX)
    drums(m, 38, fill=True)
    # --- the fight: the hook
    for k in range(4):
        verse(m, 42 + 4 * k, k, top=k == 0, fill=k == 3)
    # --- the tunnel
    for n_, q, d in seq(RX):
        bass(m, n_, (58 + q) * BEAT, d * BEAT * .9, 1.1)
    drums(m, 58)
    pad(m, ["e3", "b3", "e4"], 58 * BEAT, 4 * BEAT, .8, 1700, 1.2)
    riser(m, 58 * BEAT, 4 * BEAT, 1.1)
    # --- the old town; the band hangs with the car in the air and lands with it
    for k in range(2):
        lift(m, 62 + 4 * k, k, top=k == 0)
    crash(m, 70 * BEAT, .5)
    organ_hang(m, 70)
    # --- the ice: the floor drops away
    crash(m, 74 * BEAT, .6)
    for b, ch in ((74, ("e3", "b3", "f+4")), (78, ("c3", "g3", "e4")), (82, ("d3", "a3", "f+4"))):
        pad(m, ch, b * BEAT, 4 * BEAT, 1.2, 1400, .4)
    for q, k in ((74, "b4"), (75.5, "g4"), (76, "e5"), (78, "g4"), (79.5, "e4"), (80, "b4"), (82, "a4"), (83.5, "f+4"), (84, "d5")):
        bell(m, k, q * BEAT, 1.0, -.35 if q % 2 else .35)
    for q in (74, 76.5, 78, 80.5, 82, 83, 84, 85):
        kick(m, q * BEAT, .9)
    for q in (76, 80, 84):
        snare(m, q * BEAT, .75)
    for i in range(32):
        bass(m, "c2" if i < 16 else "d2", (78 + i * .25) * BEAT, .2 * BEAT, .25 + .5 * i / 32)
    for i in range(4):
        snare(m, (85 + i * .25) * BEAT, .35 + .12 * i)
    riser(m, 82 * BEAT, 4 * BEAT, .9)
    # --- the dam: the riff; the shove on beat 90 stops the band dead; D7 brings it back
    riff(m, 86, RX)
    drums(m, 86, top=True)
    m.add(thump(), 90 * BEAT, .9)
    pad(m, ["d2", "a2", "c3", "f+3"], 90 * BEAT, 3.7 * BEAT, 1.3, 1900, .5)
    for q in (91, 91.4, 92, 92.4):                          # a heart
        kick(m, q * BEAT, .5)
    for i in range(8):
        snare(m, (92 + i * .25) * BEAT, .18 + .08 * i)
        bass(m, "d2", (92 + i * .25) * BEAT, .2 * BEAT, .4 + .07 * i)
    riser(m, 90 * BEAT, 4 * BEAT, 1.2)
    # --- the sunset: the hook in G minor
    for k in range(4):
        chorus(m, 94 + 4 * k, k, 3, top=k == 0, fill=k == 3)
    # --- the stop: Ab, Bb, and G held. No third in the guitar; the organ has it, and lets go before the title's C
    crash(m, 110 * BEAT, .7)
    for b, r, ch in ((110, "a-", ("a-3", "c4", "e-4")), (112, "b-", ("b-3", "d4", "f4"))):
        for i in range(4):
            bass(m, r + "1", (b + i * .5) * BEAT, .44 * BEAT)
        guitar(m, r + "2" if r == "a-" else "b-2", b * BEAT, 1.9 * BEAT, 1.0)
        F.organ(m, ch, b * BEAT, 1.9 * BEAT, .9)
        kick(m, b * BEAT)
        kick(m, (b + .75) * BEAT, .8)
        snare(m, (b + 1) * BEAT, .9)
        for i in range(4):
            hat(m, (b + i * .5) * BEAT, .7)
    for i, (f, p) in enumerate(((160, 0), (118, .4))):
        tom(m, (113.5 + i * .25) * BEAT, f, .8, p)
    for n_, q, d in seq("c6:1.5 a-5:.5 b-5:1 f5:1 g5:2.5"):
        lead(m, n_, (110 + q) * BEAT, d * BEAT * .96, 1.0)
        if d < 2:
            lead(m, shift(n_, -12), (110 + q) * BEAT, d * BEAT * .96, .4)
    crash(m, 114 * BEAT, .7)
    kick(m, 114 * BEAT)
    guitar(m, "g2", 114 * BEAT, 3.4 * BEAT, .95)
    bass(m, "g1", 114 * BEAT, 3.2 * BEAT, 1.0)
    pad(m, ["g2", "d3", "g3", "b3"], 114 * BEAT, 3.5 * BEAT, 1.0, 1500, .1)         # gone by 119, the title's first C
    # --- under the title song's own intro: home, and out
    pad(m, ["c3", "g3"], 118.4 * BEAT, 4 * BEAT, .6, 700, .4)
    return m


def organ_hang(m, b):
    """the jump: one D chord held over nothing, then a bar's worth of band from where the car lands (beat 71.6)."""
    guitar(m, "d2", b * BEAT, 1.5 * BEAT, .8)
    F.organ(m, ("d4", "f+4", "a4"), b * BEAT, 3.6 * BEAT, .8)
    bass(m, "d2", b * BEAT, 1.4 * BEAT, .8)
    for n, q, d in seq("f+5:1 g5:.5 a5:1.5 f+5:1"):
        lead(m, n, (b + q) * BEAT, d * BEAT * .96)
    for i in range(5):
        bass(m, "d2", (b + 1.5 + i * .5) * BEAT, .44 * BEAT)
    guitar(m, "d2", (b + 1.5) * BEAT, 2.3 * BEAT, .9)
    for q in (1.5, 2.25):
        kick(m, (b + q) * BEAT)
    snare(m, (b + 3) * BEAT, .9)
    for i, (f, p) in enumerate(((210, -.4), (160, 0), (118, .4))):
        tom(m, (b + 3.25 + i * .25) * BEAT, f, .8, p)


def effects():
    fx = Mix(SEC)
    B0 = {s: b + C.LOGO_BEATS for s, a, n, k, b in C.frames()}
    A0 = {s: a / C.FPS for s, a, n in C.CUT}
    D = {s: n * BEAT for s, a, n in C.CUT}

    def T(shot, s=0.0):
        """s: seconds from the shot's picture 0, as film_sound.py counts them (the cut may start later in the shot)."""
        return B0[shot] * BEAT + s - A0[shot]

    def eng(shot, dur, rpm, vol, pan=0.0, who=0, start=0.0, load=(.9, 1)):
        """start: seconds after the cut."""
        y = engine(dur + .04, rpm, load, 8, 1 + who, (1.15, .78, .95, 1.3)[who])
        k = int(.02 * SR)
        y[:k] *= np.linspace(0, 1, k)
        y[-k:] *= np.linspace(1, 0, k)
        v = np.interp(np.arange(len(y)), np.linspace(0, len(y), len(vol)), vol) if isinstance(vol, tuple) else vol
        fx.add(y * v, B0[shot] * BEAT + start, .165, pan, .04)

    # --- the logo: the emblem rolls in from the left, a soft tick for each disc that passes, slower and slower
    n = int(4 * BEAT * SR)
    u = np.arange(n) / n
    roll = lp(np.random.RandomState(21).normal(size=n), 260) * 3 * np.minimum(1, u / .1) * (1 - u) ** .8
    for lo, p in ((0, -.8), (.33, -.1), (.66, .4)):          # it crosses the picture
        w = np.clip(1 - np.abs(u - lo - .16) / .33, 0, 1)
        fx.add(roll * w, 0, .42, p)
    for i in range(1, 8):
        x = 1 - np.sqrt(1 - i / 8)                          # an even slowing: eight quarter turns
        y = np.sin(2 * np.pi * 330 * np.arange(2600) / SR) * np.exp(-np.arange(2600) / 420)
        fx.add(y, x * 4 * BEAT, .18 + .02 * i, -.7 + 1.2 * i / 8, .3)
    fx.add(thump(), 4 * BEAT, .34, .45, .3)
    # --- the rim: a light goes once round it (10.4-12.1), the camera draws back (14.1), the light dies (17-18)
    n = int(2.1 * BEAT * SR)
    u = np.arange(n) / n
    y = bp(np.random.RandomState(15).normal(size=n), 350, 1700, 1) * np.sin(np.pi * u ** 1.3) ** 2
    th = 2 * np.pi * u                                      # clockwise from the top; the rim is right of centre
    fx.add(np.stack([y * (.75 - .35 * np.sin(th)), y * (.95 + .35 * np.sin(th))], 1), 10.3 * BEAT, .13, 0, .3)
    lights(fx, 12.1 * BEAT, 220, .35, .3)
    fx.add(whoosh(3.6 * BEAT, 1.7 * BEAT, 16), 14 * BEAT, .11, 0, .2)
    n = int(1.1 * BEAT * SR)
    u = np.arange(n) / n
    fx.add(np.sin(2 * np.pi * np.cumsum(110 * (1 - .45 * u)) / SR) * np.sin(np.pi * u) ** 1.5, 17 * BEAT, .10, 0, .2)
    # --- in the dark the engine catches, then the lamps
    eng("s01_ignite", D["s01_ignite"], (300, 1500, 1100, 1050, 2700, 1400, 3300), (.4, .9, .6, .6, .9, .6, .8), 0, 0, 0, (.4, .7, .3, .3, .8, .3, .8))
    for f, v in ((22, .5), (30, .8)):
        fx.add(hiss(.05, 1500, 5000), T("s01_ignite", f / C.FPS), .35 * v, 0, .3)
        fx.add(thump(), T("s01_ignite", f / C.FPS), .35 * v)
    eng("s02_wheel", D["s02_wheel"], (1500, 4200, 6400, 7600), (.7, 1.1), -.1, 0)
    fx.add(squeal(1.1, 760), T("s02_wheel", .15), .12, -.2, .2)
    # --- the grid: five lights, the last one green
    for i in range(4):
        lights(fx, (26 + 2 * i) * BEAT, 440, .75)
    lights(fx, 34 * BEAT, 880, .8, .45)
    eng("s03_grid", D["s03_grid"], (1500, 3600, 1700, 1500, 4100, 1800), .55, -.4, 1)
    eng("s03_grid", D["s03_grid"], (1300, 1300, 3900, 1600, 1500, 3000), .5, .4, 0)
    eng("s20_rivals", D["s20_rivals"], (3200, 5600), .8, -.4, 0)
    eng("s20_rivals", D["s20_rivals"], (2800, 5000), .8, .4, 1)
    eng("s04_launch", D["s04_launch"], (4800, 5600, 7400), (.9, 1.25), -.2, 0)
    eng("s04_launch", D["s04_launch"], (4200, 5000, 6400), (.8, 1.1), .3, 1)
    fx.add(squeal(1.0, 820, 5), B0["s04_launch"] * BEAT + .03, .13, 0, .2)
    eng("s21_side", D["s21_side"], (5200, 7500, 5600, 6900), (.8, .9), -.2, 0)
    eng("s21_side", D["s21_side"], (4600, 6100), (.9, .7), .35, 1)
    # --- the fight: they touch 1.5 s in
    eng("s05a_fight", D["s05a_fight"], (6900, 7200, 6700, 7300), (.62, .72), -.25, 0)
    eng("s05a_fight", D["s05a_fight"], (5200, 5450, 5000), (.7, .85, .6), .35, 1)
    fx.add(thump(), T("s05a_fight", 1.50), .55, .05)
    fx.add(scrape(.55), T("s05a_fight", 1.50), .14, .1, .3)
    fx.add(scrape(.30, 8), T("s05a_fight", 1.60), .11, .5, .3)
    eng("s05c_fight", D["s05c_fight"], (7000, 7600), (.85, .65), -.3, 0)
    eng("s05c_fight", D["s05c_fight"], (5000, 5700), (.5, .85), .35, 1)
    eng("s06_crane", D["s06_crane"], (6800, 6300), (.35, .6, .45), .2, 0)
    # --- the tunnel rings; the hit; the light
    eng("s24_tunnel", D["s24_tunnel"], (6400, 7600), (.9, 1.05), -.25, 0)
    eng("s24_tunnel", D["s24_tunnel"], (5000, 5900), .95, .3, 1)
    fx.add(bp(engine(D["s24_tunnel"], (6400, 7600), (1, 1), 8, 9, 1.0), 240, 620, 1), T("s24_tunnel"), .13, 0, .9)
    fx.add(thump(), T("s24_tunnel", .84), .6, .1)
    fx.add(scrape(.4, 14), T("s24_tunnel", .84), .14, .2, .7)
    # --- the old town: cobbles under both; the jump and the two landings
    for sh, r in (("s07_arches", (5200, 6700, 4700, 6100)), ("s25_market", (5600, 6800, 5900, 6900))):
        eng(sh, D[sh], r, .7, -.2, 0)
        eng(sh, D[sh], tuple(q * .97 for q in r), .5, .3, 2)
        k = int(D[sh] * SR)
        fx.add(hiss(D[sh], 90, 420)[:k] * (.7 + .3 * np.sign(np.sin(2 * np.pi * 27 * np.arange(k) / SR))), B0[sh] * BEAT, .22)
    up, land = .18, .98                                     # the red car leaves the ground, passes over us, lands behind us
    eng("s26_jump", up, (6200, 6600), .9, 0, 0)
    eng("s26_jump", land - up, (8300, 8700, 8500), (.5, .65, .6), 0, 0, up, (.4, .4))
    for t, v, side in ((.90, .75, -.2), (1.20, .55, .3)):
        fx.add(whoosh(.6, .3, 17), T("s26_jump", t - .3), .24 * v, side)
        fx.add(thump(), T("s26_jump", t + .08), v)
        fx.add(scrape(.30, 6), T("s26_jump", t + .09), .15 * v, side, .2)
    eng("s26_jump", D["s26_jump"] - land, (5800, 6700), (1.0, .8), 0, 0, land)
    # --- the ice
    for sh in ("s27_moon", "s09_ice", "s28_fan"):
        far = sh == "s27_moon"
        eng(sh, D[sh], (4600, 6900, 5200, 6600), .32 if far else .5, -.1, 0)
        fx.add(hiss(D[sh], 1200, 3400, 6), B0[sh] * BEAT, .04 if far else .06, .2, .2)
        fx.add(lp(scrape(min(1.3, D[sh]), 12), 3200), B0[sh] * BEAT + .05, .04, -.3, .4)
    # --- the dam: wet road; the shove and the kerb
    eng("s10_dam", D["s10_dam"], (6500, 7100), .7, -.25, 0)
    eng("s10_dam", D["s10_dam"], (7400, 8000), .5, .35, 3)
    for sh in ("s10_dam", "s29_edge"):
        fx.add(hiss(D[sh], 500, 3000, 3), B0[sh] * BEAT, .11, 0, .1)
    eng("s29_edge", D["s29_edge"], (7000, 5200, 4300, 6400, 7000), (.75, .4, .35, .9), .1, 0)
    fx.add(scrape(.5, 4), T("s29_edge", .34), .16, -.2, .3)
    fx.add(scrape(.95, 5), T("s29_edge", .62), .17, .2, .3)
    fx.add(squeal(.7, 700, 7), T("s29_edge", .95), .12, 0, .3)
    # --- the sunset and the train
    eng("s14_sun", D["s14_sun"], (6600, 7300), .7, 0, 0)
    for sh, v in (("s12_train", .30), ("s31_duel", .17), ("s30_nose", .28)):
        fx.add(rails(D[sh]), B0[sh] * BEAT, v * .55, .45, .1)
    eng("s12_train", D["s12_train"], (6500, 7300, 5900, 6900), .7, -.3, 0)
    eng("s31_duel", D["s31_duel"], (6700, 7600), .7, .1, 0)
    eng("s31_duel", D["s31_duel"], (5400, 5800, 5200), (.9, .85, .6), -.4, 1)
    eng("s30_nose", D["s30_nose"], (7100, 7700), .8, -.2, 0)
    # --- the slide: the tyres go at 110.7; the car comes round, back-on to us at 116.4; it stops at 122.8, settles at 123.8.
    #     The tyres' note is over before the title's first hit (119); then only a scrub, as thin as the car is slow.
    eng("s15_stop", D["s15_stop"], (7000, 5600, 4600), (.55, .7), .1, 0, 0, (.6, .4))
    eng("o25_mark", 4.6 * BEAT, (4600, 3400, 2600, 1700, 1150), (.8, .6, .45, .16), 0, 0, 0, (.4, .2))
    eng("o25_mark", 6.2 * BEAT, (1150, 1000, 950, 900), (.15, .12, .10, .06, 0), 0, 0, 4.6 * BEAT, (.15, .1))

    def shaped(y, at, pts, vol, pan, rev):
        """pts: (beat, level) pairs."""
        b = at + np.arange(len(y)) / SR / BEAT
        fx.add(y * np.interp(b, [q for q, _ in pts], [v for _, v in pts]), at * BEAT, vol, pan, rev)
    shaped(squeal(4.0 * BEAT, 740, 9), 110.7, ((110.7, .5), (112.5, 1), (114.7, .7)), .13, .15, .35)
    shaped(squeal(4.8 * BEAT, 784, 10), 114, ((114, .3), (115, .9), (116.4, 1), (118, .35), (118.8, 0)), .15, -.05, .35)
    scrub = lp(bp(np.random.RandomState(18).normal(size=int(5.2 * BEAT * SR)), 350, 1600, 1), 1700)
    shaped(scrub, 117.8, ((117.8, 0), (118.4, .7), (119, .35), (121, .28), (122.5, .22), (122.8, .5), (122.95, 0)), .16, .05, .15)
    fx.add(lp(thump(), 500), 122.8 * BEAT, .12, 0, .1)
    fx.add(lp(thump(), 260), 123.8 * BEAT, .11, 0, .1)
    for b, p in ((54, .4), (62, -.4), (74, .4), (86, -.4), (94, .4), (106, -.4)):       # air on the cuts that jump
        fx.add(whoosh(.7, .10), b * BEAT - .07, .20, p)
    return fx


def finish(x, send):
    """film_sound.finish's room and bus, then one fixed level (no peak normalising) and a fade that ends on beat 126."""
    from scipy.signal import lfilter
    n = int(round(SEC * SR))
    out = x.copy()
    for c in range(2):
        w = np.zeros(len(x))
        s = lp(send[:, c], 5200, 1)
        for d, g in ((1557, .80), (1777, .79), (1999, .77), (2311, .76)):
            a = np.zeros(d + 24 * c + 1)
            a[0], a[-1] = 1, -g
            w += lfilter([1.0], a, s) * .22
        out[:, c] += F.hp(w, 220)
    out = out[:n]
    e = np.sqrt(lfilter([.0006], [1, -.9994], (out ** 2).sum(1) / 2))
    out = np.tanh(out / (1 + np.maximum(0, e - .14) * 1.9)[:, None] * DRIVE)
    out = out - SOFTEN * F.hp(out.T, 2300, 1).T             # a gentle shelf: the brightness targets are met here, once, for all
    t = np.arange(n) / SR / BEAT
    return out * np.interp(t, [0, 121, 125.6, 126], [1, 1, 0, 0])[:, None] * SCALE


def render():
    """-> the track, its music alone, its effects alone (each through the same bus: for measuring, not for adding up)."""
    F.R.seed(11)
    m, fx = music(), effects()
    return [finish(m.x * a + fx.x * b, m.send * a + fx.send * b) for a, b in ((MUSIC, 1), (MUSIC, 0), (0, 1))]


def save(path, x):
    from scipy.io import wavfile
    d = np.random.RandomState(1).uniform(-.5, .5, (2,) + x.shape).sum(0)          # dither
    d[np.abs(x).max(1) == 0] = 0
    wavfile.write(path, SR, np.clip(np.round(x * 32767 + d), -32768, 32767).astype(np.int16))


if __name__ == "__main__":
    out = render()
    save(sys.argv[1], out[0])
    if "--stems" in sys.argv:
        o = sys.argv[sys.argv.index("--stems") + 1]
        save(o + "/music.wav", out[1])
        save(o + "/fx.wav", out[2])
