#!/usr/bin/env python3
"""compose.py — SUPERFORGE GT: reduce the Blender renders to pixel art and
assemble each theme's 512 x 96 horizon panorama.

    python art/fgt/sky/compose.py [--themes 0 5 ...] [--allow-over]

Reads   art/fgt/sky/render/sky<t>_<element>.png   (Blender, 4x oversampled,
                                                   class-coded — blender_sky.py)
        art/fgt/sky/grad<t>.json                  (backdrop, gradient, ground)
Writes  art/fgt/sky/sky<t>.png          the panorama the converter consumes
        art/fgt/sky/sky<t>_source.png   the same assembly at the render's 4x
                                        resolution with smooth ramps: the
                                        "source render" for review
        art/fgt/sky/sky<t>_onsky.png    the panorama over its gradient, 3x

The recipe for each theme — which element goes where, in which colour ramp —
is a function in themes.py. Deterministic: numpy + Pillow only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(HERE))
import geometry as G  # noqa: E402
import sky_convert as SC  # noqa: E402

SS = 4
W, H = SC.PANO_W, SC.PANO_H
HORIZON = int(G.Y_H)                 # 81: first line below the geometric horizon
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16 - 0.5


def ex(c):
    """5-bit colour -> 8-bit RGB as the SNES (and preview.py) expand it."""
    return tuple((v << 3) | (v >> 2) for v in c)


def pack(c):
    return c[0] | (c[1] << 5) | (c[2] << 10)


class Canvas:
    """The panorama under construction: a low-res indexed-by-colour plane and
    a 4x RGBA plane built from the same calls."""

    def __init__(self, theme: int, spec: dict):
        self.theme = theme
        self.spec = spec
        self.lo = np.full((H, W), -1, dtype=np.int32)
        self.hi = np.zeros((H * SS, W * SS, 4), dtype=np.float32)
        self.grad, self.backdrop = SC.build_gradient(spec, f"sky{theme}")
        self._cache = {}

    # --- colours the theme can ask for --------------------------------------
    def sky_at(self, y: int):
        """The sky colour (backdrop + gradient) on line y, 5-bit."""
        return tuple(min(31, int(self.backdrop[i]) + int(self.grad[y, i])) for i in range(3))

    def far_ground(self):
        """The floor's far edge as the engine shows it: the theme's ground
        colour plus the haze of line 96."""
        g = self.spec["ground"]
        return tuple(min(31, int(g[i]) + int(self.grad[G.SEAM, i])) for i in range(3))

    # --- primitives ---------------------------------------------------------
    def _put(self, x, y, col_lo, rgba_hi=None):
        """Blit a low-res block (int32, -1 = clear) at (x, y), wrapping in x."""
        h, w = col_lo.shape
        xs = (np.arange(w) + x) % W
        ys = np.arange(h) + y
        ok = (ys >= 0) & (ys < H)
        sub = col_lo[ok]
        tgt = self.lo[ys[ok][:, None], xs[None, :]]
        self.lo[ys[ok][:, None], xs[None, :]] = np.where(sub >= 0, sub, tgt)
        if rgba_hi is not None:
            xh = (np.arange(w * SS) + x * SS) % (W * SS)
            yh = np.arange(h * SS) + y * SS
            okh = (yh >= 0) & (yh < H * SS)
            src = rgba_hi[okh]
            dst = self.hi[yh[okh][:, None], xh[None, :]]
            a = src[..., 3:4]
            out = dst.copy()
            out[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a)
            out[..., 3:4] = a + dst[..., 3:4] * (1 - a)
            self.hi[yh[okh][:, None], xh[None, :]] = out

    def _solid(self, mask, col, x, y):
        lo = np.where(mask, pack(col), -1).astype(np.int32)
        hi = np.zeros((mask.shape[0] * SS, mask.shape[1] * SS, 4), dtype=np.float32)
        big = np.repeat(np.repeat(mask, SS, axis=0), SS, axis=1)
        hi[big] = (*[v / 255 for v in ex(col)], 1.0)
        self._put(x, y, lo, hi)

    def rows(self, y0, colours):
        """Full-width horizontal lines, one colour per line from y0 down."""
        for i, c in enumerate(colours):
            self._solid(np.ones((1, W), bool), c, 0, y0 + i)

    def rect(self, x0, y0, x1, y1, col):
        self._solid(np.ones((y1 - y0, x1 - x0), bool), col, x0, y0)

    def px(self, x, y, col):
        self._solid(np.ones((1, 1), bool), col, x, y)

    def mask(self, x, y, m, col):
        """Paint colour through a boolean mask whose top-left is (x, y)."""
        self._solid(np.asarray(m, bool), col, x, y)

    def disc(self, cx, cy, r, col, clip_below=None):
        """A filled disc. (cx, cy) is in continuous pixel coordinates — pixel
        (i, j) covers [i, i+1) x [j, j+1) — so cx = 128.0 centres it on the
        boundary between columns 127 and 128 (a mirror-symmetric disc)."""
        x0, x1 = int(np.floor(cx - r)), int(np.ceil(cx + r))
        y0, y1 = int(np.floor(cy - r)), int(np.ceil(cy + r))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        m = ((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2) <= r * r
        if clip_below is not None:
            m &= yy < clip_below
        self._solid(m, col, x0, y0)

    def clear(self, x, y, m):
        """Make the pixels of a boolean mask (top-left at (x, y)) CLEAR again:
        the backdrop shows there (the seam haze's strip, themes.ground_strip)."""
        m = np.asarray(m, bool)
        h, w = m.shape
        xs = (np.arange(w) + x) % W
        ys = np.arange(h) + y
        ok = (ys >= 0) & (ys < H)
        sub = self.lo[ys[ok][:, None], xs[None, :]]
        self.lo[ys[ok][:, None], xs[None, :]] = np.where(m[ok], -1, sub)
        big = np.repeat(np.repeat(m[ok], SS, axis=0), SS, axis=1)
        xh = (np.arange(w * SS) + x * SS) % (W * SS)
        yh = np.arange(int(ok.sum()) * SS) + int(ys[ok][0]) * SS
        hi = self.hi[yh[:, None], xh[None, :]]
        hi[big] = 0.0
        self.hi[yh[:, None], xh[None, :]] = hi

    def dither_row(self, y, col, phase=0, period=2, x0=0, x1=W):
        """Every `period`-th pixel of line y in colour col (a 1-line blend)."""
        m = ((np.arange(x0, x1) + phase) % period == 0)[None, :]
        self._solid(m, col, x0, y)

    # --- rendered elements --------------------------------------------------
    def reduce(self, name, ramps, alpha=0.5, dither=0.0, bias=None, despeckle=True,
               crop=None, clean=0):
        """A Blender render -> (low-res packed colours, 4x RGBA in ramp colours).

        ramps: {class: [(upper_shade, colour5), ...]} ascending; the last
        upper bound should be >= 1. bias(X, Y) -> shade offset in element px."""
        key = name
        if key not in self._cache:
            p = HERE / "render" / f"sky{self.theme}_{name}.png"
            if not p.exists():
                raise SC.SkyError(f"sky{self.theme}: missing render {p} — run blender_sky.py")
            self._cache[key] = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255
        im = self._cache[key]
        if crop:
            x0, y0, x1, y1 = crop
            im = im[y0 * SS:y1 * SS, x0 * SS:x1 * SS]
        hh, ww = im.shape[0] // SS, im.shape[1] // SS
        a = im[..., 3]
        rgb = im[..., :3]
        mx, mn = rgb.max(-1), rgb.min(-1)
        emit = (mn > 0.75 * mx) & (mx > 0.06)
        cls = np.where(emit, 3, rgb.argmax(-1))
        val = np.where(emit, rgb.mean(-1), mx)
        if bias is not None:
            yy, xx = np.mgrid[0:hh * SS, 0:ww * SS]
            val = val + bias((xx + 0.5) / SS, (yy + 0.5) / SS)

        def blk(v):
            return v.reshape(hh, SS, ww, SS).sum(axis=(1, 3))

        cov = blk(a) / (SS * SS)
        wk = np.stack([blk(a * (cls == k)) for k in range(4)])
        vk = np.stack([blk(a * val * (cls == k)) for k in range(4)])
        best = wk.argmax(0)
        shade = np.take_along_axis(vk, best[None], 0)[0] / np.maximum(
            np.take_along_axis(wk, best[None], 0)[0], 1e-6)
        if dither:
            yy, xx = np.mgrid[0:hh, 0:ww]
            shade = shade + dither * BAYER[yy % 4, xx % 4]
        lo = np.full((hh, ww), -1, dtype=np.int32)
        hi = np.zeros((hh * SS, ww * SS, 4), dtype=np.float32)
        hi[..., 3] = a
        for k, ramp in ramps.items():
            ups = np.array([u for u, _ in ramp])
            cols = np.array([pack(c) for _, c in ramp])
            idx = np.minimum(np.searchsorted(ups, shade, side="right"), len(ramp) - 1)
            sel = (best == k) & (cov >= alpha)
            lo[sel] = cols[idx][sel]
            # the 4x picture: the same ramp with soft steps
            rgb8 = np.array([ex(c) for _, c in ramp], dtype=np.float32) / 255
            mids = np.concatenate([[0.0], ups[:-1]])
            sm = np.zeros(val.shape + (3,), dtype=np.float32)
            for ch in range(3):
                sm[..., ch] = np.interp(val, mids + 0.5 * (np.minimum(ups, 1.0) - mids), rgb8[:, ch])
            selh = cls == k
            hi[selh, :3] = sm[selh]
        if despeckle:
            lo = _despeckle(lo)
        for _ in range(clean):
            lo = _mode_filter(lo)
        return lo, hi

    def el(self, name, x, y=None, base=None, flip=False, **kw):
        """Place a rendered element with its top-left at (x, y), or with its
        bottom edge resting on line `base`."""
        ramps = kw.pop("ramps")
        lo, hi = self.reduce(name, ramps, **kw)
        if flip:
            lo, hi = lo[:, ::-1], hi[:, ::-1]
        if y is None:
            y = base - lo.shape[0]
        rows = np.nonzero((lo >= 0).any(axis=1))[0]
        if rows.size:
            top, bot = y + int(rows[0]), y + int(rows[-1])
            if top < G.HUD_LINES or (top < G.SKY_SPLIT <= bot):
                raise SC.SkyError(f"sky{self.theme}: element '{name}' at y={y} covers lines "
                                  f"{top}..{bot}: it must stay inside the far layer "
                                  f"({G.HUD_LINES}..{G.SKY_SPLIT - 1}) or the near layer "
                                  f"({G.SKY_SPLIT}..{H - 1})")
        self._put(x, y, lo, hi)
        return lo.shape[1], lo.shape[0]

    def strip(self, name, x0, x1, period, **kw):
        """Repeat a periodic element from x0 to x1 (exclusive) every `period` px."""
        for x in range(x0, x1, period):
            self.el(name, x, **kw)


def _despeckle(lo):
    """Replace a pixel that matches none of its four neighbours by the
    commonest neighbour colour (opaque pixels only; the outline is kept)."""
    out = lo.copy()
    h, w = lo.shape
    for y in range(h):
        for x in range(w):
            c = lo[y, x]
            if c < 0:
                continue
            nb = [lo[yy, xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                  if 0 <= yy < h and 0 <= xx < w and lo[yy, xx] >= 0]
            if len(nb) >= 3 and c not in nb:
                out[y, x] = max(sorted(set(nb)), key=nb.count)
    return out


def _mode_filter(lo, keep=3):
    """Dissolve specks: a pixel whose colour holds fewer than `keep` of the
    3x3 cells around it takes the commonest opaque colour there. Shapes keep
    their outline (transparent stays transparent, opaque stays opaque)."""
    h, w = lo.shape
    pad = np.pad(lo, 1, constant_values=-1)
    cols = [c for c in np.unique(lo) if c >= 0]
    if not cols:
        return lo
    counts = np.zeros((len(cols), h, w), dtype=np.int32)
    for i, c in enumerate(cols):
        m = (pad == c).astype(np.int32)
        for dy in range(3):
            for dx in range(3):
                counts[i] += m[dy:dy + h, dx:dx + w]
    best = counts.argmax(0)
    bestn = counts.max(0)
    own = np.zeros((h, w), dtype=np.int32)
    for i, c in enumerate(cols):
        own[lo == c] = counts[i][lo == c]
    out = lo.copy()
    sel = (lo >= 0) & (own < keep) & (bestn > own)
    out[sel] = np.array(cols, dtype=np.int32)[best][sel]
    return out


def tile_debug(lo, comp, path):
    """Tint each cell: red where it introduces a new tile, green where it
    reuses one (possibly flipped). Where the budget goes, at a glance."""
    pals = SC.solve_palettes(lo, "debug")
    keep = SC.MAX_TILES
    SC.MAX_TILES = 10 ** 6
    try:
        _, tmap, _, _ = SC.build_tiles(lo, pals, "debug")
    finally:
        SC.MAX_TILES = keep
    seen, dbg = set(), comp.astype(np.float32)
    for ty in range(SC.MAP_H):
        for tx in range(SC.MAP_W):
            k = int(tmap[ty, tx]) & 0x3FF
            if k == 0:
                continue
            tint = np.array([40, 255, 40] if k in seen else [255, 30, 30], dtype=np.float32)
            seen.add(k)
            cell = dbg[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            cell[:] = cell * 0.55 + tint * 0.45
    Image.fromarray(dbg.astype(np.uint8), "RGB").resize((W * 3, H * 3), Image.NEAREST).save(path)


def to_rgba(lo):
    img = np.zeros((H, W, 4), dtype=np.uint8)
    op = lo >= 0
    for ch, sh in enumerate((0, 5, 10)):
        v = (lo >> sh) & 31
        img[..., ch] = np.where(op, (v << 3) | (v >> 2), 0)
    img[..., 3] = np.where(op, 255, 0)
    return img


def tile_report(lo):
    """Unique tiles (flips folded) first met per map row, the converter's way."""
    pals = SC.solve_palettes(lo, "compose")
    orig = SC.MAX_TILES
    SC.MAX_TILES = 10 ** 6
    try:
        chr_blob, tmap, new_per_row, pal_use = SC.build_tiles(lo, pals, "compose")
    finally:
        SC.MAX_TILES = orig
    return len(chr_blob) // 32, new_per_row, [len(p) for p in pals]


def compose(t: int, allow_over: bool, debug: bool = False):
    import themes
    spec = json.loads((HERE / f"grad{t}.json").read_text())
    c = Canvas(t, spec)
    themes.PAINT[t](c)
    lo = c.lo
    if (lo[:G.HUD_LINES] >= 0).any():
        raise SC.SkyError(f"sky{t}: the recipe painted into the HUD strip (lines 0..23)")
    Image.fromarray(to_rgba(lo), "RGBA").save(HERE / f"sky{t}.png")
    SC.load_panorama(HERE / f"sky{t}.png", f"sky{t}")        # the converter's format rules
    hi = (np.clip(c.hi, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(hi, "RGBA").save(HERE / f"sky{t}_source.png")
    # the panorama over its own sky, for a quick look (the frame is preview.py's job)
    sky = np.zeros((H, W, 3), dtype=np.uint8)
    for y in range(H):
        sky[y] = ex(c.sky_at(y))
    rgba = to_rgba(lo)
    comp = np.where(rgba[..., 3:4] > 0, rgba[..., :3], sky)
    Image.fromarray(comp, "RGB").resize((W * 3, H * 3), Image.NEAREST).save(HERE / f"sky{t}_onsky.png")
    n, per_row, pals = tile_report(lo)
    if debug:
        tile_debug(lo, comp, HERE / f"_tiles{t}.png")
    rows =" ".join(f"{v:3d}" for v in per_row[3:])
    print(f"sky{t} {spec.get('theme', ''):<14s} {n:3d}/{SC.MAX_TILES} tiles | new per row 3..11: {rows} "
          f"| palettes {pals[0]}+{pals[1]}")
    if n > SC.MAX_TILES and not allow_over:
        raise SC.SkyError(f"sky{t}: {n} tiles is over the budget of {SC.MAX_TILES}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--themes", type=int, nargs="*")
    ap.add_argument("--allow-over", action="store_true",
                    help="write the picture even when it is over the tile budget")
    ap.add_argument("--debug", action="store_true",
                    help="also write _tiles<t>.png: cells that add a tile red, reuse green")
    a = ap.parse_args()
    import themes
    rc = 0
    for t in (a.themes if a.themes else sorted(themes.PAINT)):
        try:
            compose(t, a.allow_over, a.debug)
        except SC.SkyError as e:
            print(f"compose: ERROR: {e}", file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
