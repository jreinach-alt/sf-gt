#!/usr/bin/env python3
"""opening_joins.py DIR - the film's two joins, measured in screen pixels on the raw renders in DIR.

In:  the rim in o01_rim's held pictures against the emblem's ring (centre and radius, a circle fitted to each).
Out: o25_mark's last rendered pictures, BEFORE the title's own pixels are laid in, against the shipped title art: the wheel,
     the car's outline, the line and the road, and the MARGIN outside the film's window on all four sides.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, optimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import opening_post as Q  # noqa: E402

M = Q.MARGIN


def lum(a):
    return np.asarray(a, float) @ [.299, .587, .114]


def ring(img, bright):
    """the bright ring near the emblem's: on 360 rays the middle of the stroke, then a circle through them."""
    k = img.shape[1] / 224
    pts = []
    for t in np.radians(np.arange(0, 360, 2)):
        r = np.arange(20, 31, .1)
        v = ndimage.map_coordinates(bright, [(Q.CY + r * np.sin(t)) * k - .5, (Q.CX + r * np.cos(t)) * k - .5], order=1)
        w = np.clip(v - (v.min() + v.max()) / 2, 0, None)
        if v.max() - v.min() < 12:
            continue
        # the outermost lit run is the ring (spokes meet it from inside)
        on = np.nonzero(w > 0)[0]
        hi = on[-1]
        lo = hi
        while lo - 1 in on:
            lo -= 1
        pts.append((r[hi], (Q.CX + r[hi] * np.cos(t)), (Q.CY + r[hi] * np.sin(t)), r[lo]))
    p = np.array(pts)
    f = optimize.least_squares(lambda c: np.hypot(p[:, 1] - c[0], p[:, 2] - c[1]) - c[2], [Q.CX, Q.CY, 27], loss="soft_l1")
    return f.x, np.median(p[:, 3]), len(p)


def shift(a, b, box, reach=3):
    """how far b's edges sit from a's in box (y0, y1, x0, x1): the sub-pixel shift that fits best."""
    g = lambda q: np.hypot(ndimage.sobel(q, 0), ndimage.sobel(q, 1))   # noqa: E731
    a, b = g(ndimage.gaussian_filter(a, .8)), g(ndimage.gaussian_filter(b, .8))
    y0, y1, x0, x1 = box
    A = a[y0:y1, x0:x1]
    A = (A - A.mean()) / A.std()

    def cost(s):
        B = ndimage.shift(b, s, order=1, mode="nearest")[y0:y1, x0:x1]
        return -(A * (B - B.mean()) / B.std()).mean()
    s = min(((y, x) for y in range(-reach, reach + 1) for x in range(-reach, reach + 1)), key=cost)
    r = optimize.minimize(cost, s, method="Nelder-Mead", options=dict(xatol=.01, fatol=1e-6, initial_simplex=[s, (s[0] + .6, s[1]), (s[0], s[1] + .6)]))
    return -r.x[1], -r.x[0], -r.fun


def main():
    d = Path(sys.argv[1])
    em, on = Q.emblem()
    big = np.asarray(Image.fromarray(em).resize((896, 576), 0), float)
    (cx, cy, r), inner, n = ring(big, big.max(-1))
    print(f"IN   the emblem's ring:  centre {cx:.2f}, {cy:.2f}  outer radius {r:.2f}  inner {inner:.2f}  ({n} rays)")
    for f in (0, 21, 41):
        p = d / f"o01_rim_{f:04d}.png"
        if not p.exists():
            p = min(d.glob("o01_rim_*.png"), key=lambda q: abs(int(q.stem[-4:]) - f))
        a = np.asarray(Image.open(p).convert("RGB"), float)
        (cx, cy, r), inner, n = ring(a, a.max(-1))
        print(f"     the rim, {p.stem[-4:]}:      centre {cx:.2f}, {cy:.2f}  outer radius {r:.2f}  inner {inner:.2f}  ({n} rays)")
    still, logo, full = Q.title_still()
    for p in sorted(q for q in d.glob("o25_mark_*.png") if int(q.stem[-4:]) >= 102)[-3:]:
        im = Image.open(p).convert("RGB")
        k = im.width // (224 + 2 * M)
        a = Q.title_grade(im.resize((im.width // k, im.height // k), Image.BOX))
        print(f"OUT  {p.stem}, as rendered, against the shipped title (dx, dy in pixels; + is right / down):")
        t = full[Q.WY - M:Q.WY + 144 + M, Q.WX - M:Q.WX + 224 + M]
        for name, (x0, y0, x1, y1) in dict(front_wheel=(131, 112, 160, 152), rear_wheel=(196, 108, 220, 146), car=(34, 88, 224, 152), overpass=(14, 66, 100, 100),
                                           horizon_right=(214, 92, 242, 128), headlamps=(44, 108, 122, 134)).items():
            b = (y0 - Q.WY + M, y1 - Q.WY + M, x0 - Q.WX + M, x1 - Q.WX + M)
            dx, dy, c = shift(lum(t), lum(a), b)
            print(f"     {name:14s} dx {dx:+.2f}  dy {dy:+.2f}  (fit {c:.2f})")
        diff = np.abs(ndimage.gaussian_filter(lum(t), 1.2) - ndimage.gaussian_filter(lum(a), 1.2))
        inside = np.zeros(diff.shape, bool)
        inside[M:-M, M:-M] = True
        lg = np.zeros(diff.shape, bool)
        lg[M:-M, M:-M] = logo
        lg = ndimage.binary_dilation(lg, iterations=4)
        lg[: M + 34, 80:] = True                                       # (the logo above the window, close to it)
        print(f"     brightness inside, dither smoothed: mean {diff[inside & ~lg].mean():.1f}, 99% under {np.percentile(diff[inside & ~lg], 99):.0f} of 255")
        H, W = diff.shape
        for e, s in dict(top=np.s_[:M], bottom=np.s_[H - M:], left=np.s_[:, :M], right=np.s_[:, W - M:]).items():
            q = ~lg[s]
            print(f"     just outside, {e:6s}: mean {diff[s][q].mean():.1f}, worst {diff[s][q].max():.0f}   title's mean {lum(t)[s][q].mean():.0f}, the render's {lum(a)[s][q].mean():.0f}")
    b = np.abs(Q.mark_picture(None, 125)[0].astype(int) - full[40:184, 16:240])[~logo]
    print("OUT  the last picture as filmed, away from the logo: largest difference", b.max(), " under the logo:", int(logo.sum()), "pixels filled")


if __name__ == "__main__":
    main()
