"""opening_post.py - the opening's two new shots, from raw renders to the film's 224x144 pictures.

rim_picture(i)   the emblem, drawn from the game's own tiles and colours, over the wheel: a light goes once round the
                 wheel and leaves rim and spokes where ring and discs were. Picture 0 is the emblem alone, exact.
mark_picture(i)  the title's grade; the last 21 are the title's own pixels, its logo taken off.
Each returns (picture, exact): exact is 1 where the pixel must reach the screen as it is, undithered.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "art/fgt/ui"), str(ROOT / "tools/fgt")]
import film_post as P     # noqa: E402
import intro_fx as I      # noqa: E402

V = P.V
WX, WY = 16, 40                                  # the film's window on the screen
MARGIN = 4                                       # opening_shots.MARGIN
STILL, SOFT = 105, 96                            # o25_mark: the title's pixels from here; they come in from there
CX, CY = I.REST_X - WX, I.REST_Y - WY


def ease(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- the emblem
@lru_cache
def emblem():
    """the emblem at rest as the PPU draws it: (144,224,3) uint8 and which pixels are its."""
    _, _, frames, _, _ = I.build()
    f = frames[I.MOVE0 - 1]                      # the card's last frame: at rest
    assert (f["cx"], f["cy"]) == (206, 112)
    pal = V.expand555(I.palettes().astype(np.int32)).reshape(5, 16, 3)
    scr, on = np.zeros((224, 256, 3), np.uint8), np.zeros((224, 256), bool)

    def put(px, x, y, p):
        h, w = px.shape
        m = px > 0
        scr[y:y + h, x:x + w][m] = pal[p][px[m]]
        on[y:y + h, x:x + w] |= m
    q = I.ring_quadrant(*f["ring_r"])
    n = I.QUAD
    for fx, fy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        put(q[::-1 if fy else 1, ::-1 if fx else 1], f["cx"] - n * (1 - fx), f["cy"] - n * (1 - fy), 0)
    d = I.disc(*f["dot_r"])
    for k, (ox, oy) in enumerate(f["offs"]):
        put(d, f["cx"] + ox - 8, f["cy"] + oy - 8, k)
    s = np.s_[WY:WY + V.HEIGHT, WX:WX + V.WIDTH]
    assert on.sum() == on[s].sum(), "the emblem leaves the film's window"
    return scr[s], on[s]


YY, XX = np.mgrid[0:V.HEIGHT, 0:V.WIDTH] + .5
RAD = np.hypot(XX - CX, YY - CY)
TURN = np.degrees(np.arctan2(XX - CX, CY - YY)) % 360   # clockwise from the top


def rim_picture(path, i):
    em, on = emblem()
    if i == 0:
        return em.copy(), np.ones(on.shape)
    up = ease((i - 3) / 24)
    car = P.grade(path, up).astype(float)
    floor = 1 - .5 * (1 - ease((i - 44) / 24)) * ease((YY - 106) / 10)[..., None]      # the wheel's own mirror image, only a hint
    top = 1 - (1 - ease((i - 45) / 9)) * ease((15 - YY) / 8)[..., None]                 # the roof's glint, on the very edge till the camera moves
    car = car * floor * top
    if i >= 30:
        return np.clip(car + .5, 0, 255).astype(np.uint8), np.zeros(on.shape)
    lit = P.grade(path, 1.0).astype(float)
    at = (i - 2) / 20 * 420 - 30                         # the light's place on its one turn
    past = ease((at - TURN) / 46)[..., None]             # 0 the emblem, 1 the wheel
    glint = np.exp(-((at - 22 - TURN) / 24) ** 2)[..., None]
    wheel = lit * (.35 + .65 * ease((i - 4) / 20)) * (1 + 1.1 * glint)
    inside = ease((29.5 - RAD) / 1.5)[..., None]         # ring and rim and all within; the tyre is the car's
    a = car * (1 - inside) + inside * (em * (1 - past) + wheel * past)
    return np.clip(a + .5, 0, 255).astype(np.uint8), (inside * (1 - past))[..., 0]


# ---------------------------------------------------------------- the title
def title_grade(im):
    import compose as C
    return C.grade(im, bright=1.04, contrast=1.10, sat=1.25, sharpen=70)       # compose_night.picture()'s


@lru_cache
def title_still():
    """-> (the title's window without its logo, where the logo was, the whole title screen). Under the logo: the title's own
    graded render, in the colours the shipped picture has round it."""
    import compose_night as N
    import logo
    ui = ROOT / "art/fgt/ui"
    fg, sky = Image.open(ui / "src/title.png"), Image.open(ui / "src/title_sky.png")
    hole = np.asarray(fg) % 16 == 0
    full = np.where(hole[..., None], np.asarray(sky.convert("RGB")), np.asarray(fg.convert("RGB")))
    full = V.expand555(V.to555(full))
    touched = logo.draw(np.zeros((224, 256, 3), np.uint8), top=7)
    both = Image.alpha_composite(Image.open(N.NIGHT / "sky_sunset.png").convert("RGBA"), Image.open(N.NIGHT / "fg_sunset.png").convert("RGBA"))
    smooth = title_grade(both.convert("RGB").resize((256, 224), Image.BOX))
    s = np.s_[WY:WY + V.HEIGHT, WX:WX + V.WIDTH]
    cols = np.unique(full[s][~touched[s]], axis=0).astype(float)
    t = np.tile(V._BAYER, (28, 32))[..., None] * 26
    want = (smooth + t)[touched]
    bare = full.copy()
    bare[touched] = cols[((want[:, None] - cols[None]) ** 2 @ np.array([3., 4, 2])).argmin(1)]
    return bare[s], touched[s], full


def mark_picture(path, i):
    still, _, _ = title_still()
    if i >= STILL:
        return still.copy(), np.ones(still.shape[:2])
    im = Image.open(path).convert("RGB")
    k = im.width // (V.WIDTH + 2 * MARGIN)
    a = title_grade(im.resize((im.width // k, im.height // k), Image.BOX))[MARGIN:-MARGIN, MARGIN:-MARGIN].astype(float)
    d = 1 - float(ease(i / 55))                        # it cuts from s15_stop's deep sky: the title's light comes up as the camera turns
    if d:
        q = a / 255
        w = d * ease((q @ [.299, .587, .114] - .16) / .22)[..., None]      # the sky and the glare, not the car or the road
        a = 255 * (q * (1 - w) + q ** np.array([1.75, 1.45, 1.2]) * w)
    u = float(ease((i - SOFT + 1) / (STILL - SOFT + 1)))
    return np.clip(a * (1 - u) + still * u + .5, 0, 255).astype(np.uint8), np.full(a.shape[:2], u)


# ---------------------------------------------------------------- the record
class Pal(V.Palette):
    """the converter's palette with some colours given: they are in it exactly, the rest are found as ever."""

    def __init__(self, frames, given):
        given = np.unique(V.to555(np.asarray(given).reshape(-1, 3)))
        given = given[given != 0]
        cnt = np.bincount(np.concatenate([V.to555(f).ravel() for f in frames]), minlength=32768)
        cnt[0] = 0
        cnt[given] = 0
        here = np.nonzero(cnt)[0]
        free = 255 - len(given)
        if len(here) > free:
            cen = V._kmeans_w(V._ALL_RGB[here], cnt[here].astype(float), free)
            here = np.unique(V.to555(np.clip(np.round(cen / V._SW), 0, 255)))
        cols = np.unique(np.concatenate([given, here]))
        cols = np.sort(cols[cols != 0])[:255]
        self.words = np.zeros(256, np.int32)
        self.words[1:1 + len(cols)] = cols
        cen = V.expand555(self.words[:1 + len(cols)]).astype(float) * V._SW
        self.lut = V._nearest(V._ALL_RGB, cen).astype(np.uint8)
        d = ((cen[:, None] - cen[None]) ** 2).sum(-1)
        np.fill_diagonal(d, np.inf)
        self.amp = .6 * float(np.clip(np.median(np.sqrt(d.min(1))) / np.sqrt(V._W.mean()), 0, 24))


def encode(a, exact, pal, seq):
    t = np.tile(V._BAYER, (V.HEIGHT // 8, V.WIDTH // 8)) * pal.amp * (1 - exact)
    idx = pal.lut[V.to555(np.clip(a + t[..., None], 0, 255))]
    w = pal.words.copy()
    w[0] = seq & V.SEQ_MASK
    return V.pack_tiles(idx) + w.astype("<u2").tobytes()


SHOTS = {"o01_rim": (rim_picture, lambda: emblem()[0]), "o25_mark": (mark_picture, lambda: title_still()[0])}
