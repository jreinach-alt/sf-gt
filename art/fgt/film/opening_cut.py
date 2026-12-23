"""opening_cut.py - the GT opening's cut (docs/fgt/opening_spec.md): every shot in order, first frame, beats.

film_cut.py's format, for the 40.5 s film between the SuperForge logo and the title. LOCKED: the film, the
score and the player all read it. Two shots are new (o01_rim, o25_mark); the rest are LAST LIGHT's pictures.
"""
from film_cut import BEAT, BPM, FPS  # noqa: F401

CUT = [                                   # shot, first frame, beats
    ("o01_rim", 0, 8), ("s01_ignite", 18, 4), ("s02_wheel", 0, 4), ("s03_grid", 0, 6), ("s20_rivals", 0, 2),
    ("s04_launch", 3, 4), ("s21_side", 0, 4), ("s05a_fight", 0, 8), ("s05c_fight", 30, 4), ("s06_crane", 4, 4),
    ("s24_tunnel", 0, 4), ("s07_arches", 0, 4), ("s25_market", 10, 4), ("s26_jump", 10, 4),
    ("s27_moon", 0, 4), ("s09_ice", 20, 4), ("s28_fan", 0, 4), ("s10_dam", 10, 4), ("s29_edge", 10, 4),
    ("s14_sun", 0, 4), ("s12_train", 30, 4), ("s31_duel", 10, 4), ("s30_nose", 0, 4), ("s15_stop", 0, 4),
    ("o25_mark", 0, 12),
]
FADE = {"s07_arches": (9, 255, 0)}        # the tunnel's white-out; no other fade: the rest are cuts
LOGO_BEATS = 10                           # the logo before picture 0: the roll 4, the card 6
TITLE_LEAD_BEATS = 8                      # the title song's own intro, under the last shot


def frames():
    """-> [(shot, first, count, film picture it starts on, beat it starts on)]"""
    out, b = [], 0
    for s, a, n in CUT:
        k0, k1 = round(b * BEAT * FPS), round((b + n) * BEAT * FPS)
        out.append((s, a, k1 - k0, k0, b))
        b += n
    return out


TOTAL = sum(n for _, _, n in CUT)
SECONDS = TOTAL * BEAT

if __name__ == "__main__":
    for s, a, n, k, b in frames():
        print(f"{s:11s} {a}:{a + n - 1}  picture {k}  beat {b}  {b * BEAT:.2f} s")
    print(TOTAL, "beats", round(SECONDS, 2), "s", sum(q[2] for q in frames()), "pictures")
