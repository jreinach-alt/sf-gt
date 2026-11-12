#!/usr/bin/env python3
"""pix.py — tiny indexed-pixel drawing helpers shared by the UI generators.

Everything draws palette INDICES into numpy uint8 arrays (row, column); 0 is
transparent. No anti-aliasing anywhere — these are 1x pixel-art primitives.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image


def new(w, h):
    return np.zeros((h, w), dtype=np.uint8)


def rect(a, x0, y0, x1, y1, c):
    """filled rectangle, corners inclusive."""
    a[max(0, y0):y1 + 1, max(0, x0):x1 + 1] = c


def disc(a, cx, cy, r, c, mask_only=False):
    """filled disc; centre may be half-integer (pixel centres are integers)."""
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    m = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    if mask_only:
        return m
    a[m] = c
    return m


def ring(a, cx, cy, r0, r1, c):
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    d = (xx - cx) ** 2 + (yy - cy) ** 2
    m = (d <= r1 * r1) & (d > r0 * r0)
    a[m] = c
    return m


def line(a, x0, y0, x1, y1, c, pw=1, ph=1):
    """a line stamped with a pw x ph pen whose top-left follows the path."""
    n = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n + 1):
        t = i / n if n else 0
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        a[max(0, y):y + ph, max(0, x):x + pw] = c


def path(a, pts, c, pw=1, ph=1):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        line(a, x0, y0, x1, y1, c, pw, ph)


def poly(a, pts, c):
    """filled polygon (even-odd, pixel centres)."""
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    inside = np.zeros((h, w), dtype=bool)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if y0 == y1:
            continue
        cond = ((y0 <= yy) & (yy < y1)) | ((y1 <= yy) & (yy < y0))
        xi = x0 + (yy - y0) * (x1 - x0) / (y1 - y0)
        inside ^= cond & (xx < xi)
    a[inside] = c
    return inside


def grid(a, x, y, rows, legend):
    """paste rows of characters; '.' leaves the pixel alone."""
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != ".":
                a[y + j, x + i] = legend[ch]


def dilate4(m):
    o = m.copy()
    o[1:] |= m[:-1]
    o[:-1] |= m[1:]
    o[:, 1:] |= m[:, :-1]
    o[:, :-1] |= m[:, 1:]
    return o


def dilate8(m):
    o = dilate4(m)
    o[1:, 1:] |= m[:-1, :-1]
    o[1:, :-1] |= m[:-1, 1:]
    o[:-1, 1:] |= m[1:, :-1]
    o[:-1, :-1] |= m[1:, 1:]
    return o


def outline(a, c=1, eight=False):
    """paint colour c on every transparent pixel touching an opaque one."""
    m = a != 0
    d = dilate8(m) if eight else dilate4(m)
    a[d & ~m] = c
    return a


def shear(m, slope):
    """italic shear of a mask/array: row y moves right by round((h-1-y)*slope)."""
    h, w = m.shape
    extra = int(round((h - 1) * slope))
    o = np.zeros((h, w + extra), dtype=m.dtype)
    for y in range(h):
        s = int(round((h - 1 - y) * slope))
        o[y, s:s + w] = m[y]
    return o


def blit(dst, src, x, y):
    """paste src over dst where src != 0."""
    h, w = src.shape
    reg = dst[y:y + h, x:x + w]
    assert reg.shape == src.shape, (dst.shape, src.shape, x, y)
    reg[src != 0] = src[src != 0]


def save_indexed(a, pal_flat, path_):
    img = Image.fromarray(a, "P")
    img.putpalette(list(pal_flat) + [0] * (768 - len(pal_flat)))
    img.save(path_)


def save_json(obj, path_):
    Path(path_).write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n")


class Sheet:
    """A 16-tile-wide (128 px) sheet of 16x16 cells with named sprites, the
    way SNES OBJ tiles are addressed: a sprite whose first tile is N uses
    N + x + 16 * y."""

    def __init__(self, cell_rows):
        self.a = new(128, cell_rows * 16)
        self.used = np.zeros((cell_rows, 8), dtype=bool)
        self.names = {}

    def put(self, name, cx, cy, art, cw=None, ch=None, **extra):
        h, w = art.shape
        cw = cw or (w + 15) // 16
        ch = ch or (h + 15) // 16
        assert w <= cw * 16 and h <= ch * 16, (name, art.shape)
        assert cx + cw <= 8, name
        assert not self.used[cy:cy + ch, cx:cx + cw].any(), f"{name} overlaps"
        assert name not in self.names, name
        self.used[cy:cy + ch, cx:cx + cw] = True
        self.a[cy * 16:cy * 16 + h, cx * 16:cx * 16 + w] = art
        self.names[name] = dict(tile=cy * 32 + cx * 2, w=cw * 16, h=ch * 16, **extra)
