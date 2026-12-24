#!/usr/bin/env python3
"""make_bare.py - SUPERFORGE GT: the title's picture without its logo, for the opening's arrival.

    python3 art/fgt/ui/make_bare.py

The film ends in the title's own picture with the logo taken off (art/fgt/film/opening_post.py title_still); the
title takes over from it on the screen, so it needs the same picture as tiles. Writes, under src/:

  title_bare.png   256x224: title_still's fill, over the whole screen and not the film's window alone
  title_bare.json  the colours that make every cell where the logo is drawable exactly in the title's two layers: 6 for
                   BG palette 0 (its entries 4..9, the logo's; 10..15 are the car's too and stay, 1..3 are the arrival's
                   beam) and 4 for each sky palette (the stars'); found by a seeded search for the fewest tiles
"""
import inspect
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/fgt"), str(ROOT / "art/fgt/ui"), str(ROOT / "art/fgt/film")]
import opening_post as O   # noqa: E402

SRC = ROOT / "art/fgt/ui/src"


def bare():
    """title_still(), its whole screen: the same function, asked for all of what it makes."""
    src = inspect.getsource(O.title_still.__wrapped__).replace("@lru_cache\n", "")
    a = "return bare[s], touched[s], full"
    assert src.count(a) == 1
    ns = dict(O.__dict__)
    exec(src.replace(a, "return bare, touched, full"), ns)
    return ns["title_still"]()


def words(a):
    b = a.astype(int) >> 3
    return b[..., 0] | b[..., 1] << 5 | b[..., 2] << 10


def main():
    pic, touched, full = bare()
    Image.fromarray(pic).save(SRC / "title_bare.png", optimize=True)
    w = words(pic)
    pal = json.loads((SRC / "title_night.json").read_text())["times"]["sunset"]
    pal = words(np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in pal])).reshape(8, 16)
    idx = np.asarray(Image.open(SRC / "title.png"))
    kept = set(pal[0, 10:].tolist())
    # (outside the film's window, its colours): out there the front layer's tiles are the scarce ones (arrival_fx.py, T1)
    cells = [(int(not (40 <= y < 184 and 16 <= x < 240)), frozenset(w[y:y + 8, x:x + 8].ravel().tolist()))
             for y in range(0, 224, 8) for x in range(0, 256, 8)
             if touched[y:y + 8, x:x + 8].any() or ((idx[y:y + 8, x:x + 8] > 0) & (idx[y:y + 8, x:x + 8] < 10)).any()]
    every = sorted(set().union(*(c for _, c in cells)))
    fg = [set(pal[p, 1:].tolist()) for p in range(1, 5)]
    sky = [set(pal[p, 1:12].tolist()) for p in (5, 6, 7)]

    def cost(own, ex):
        f, k, n = [own | kept, *fg], [a | b for a, b in zip(sky, ex)], 0
        for far, c in cells:
            if far:                     # (never seen beside the film: near is enough, arrival_fx.py)
                n += .1 * min(len(c - q) for q in k)
            else:
                n += (1 if any(c <= q for q in k) or any(c <= q for q in f)
                      else 2 if any(c <= a | b for a in f for b in k) else 20)
        return n
    best = None
    for seed in range(14):
        rnd = random.Random(seed)
        sets = [set(rnd.sample(every, 6))] + [set(rnd.sample(every, 4)) for _ in range(3)]
        cur, heat = cost(sets[0], sets[1:]), 6.0
        for _ in range(9000):
            heat = max(.05, heat * .9994)
            s = rnd.choice([sets[0], sets[0], *sets[1:]])
            a, b = rnd.choice(sorted(s)), rnd.choice(every)
            if b in s:
                continue
            s.remove(a)
            s.add(b)
            n = cost(sets[0], sets[1:])
            if n <= cur or rnd.random() < np.exp((cur - n) / heat):
                cur = n
            else:
                s.remove(b)
                s.add(a)
        if best is None or cur < best[0]:
            best = cur, [sorted(q) for q in sets]
    print(f"{len(cells)} cells, cost {best[0]:.1f}, {sum(1 for f, _ in cells if not f)} in the window")
    (SRC / "title_bare.json").write_text(json.dumps(dict(own=best[1][0], sky=best[1][1:])) + "\n")


if __name__ == "__main__":
    main()
