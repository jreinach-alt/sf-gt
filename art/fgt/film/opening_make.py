#!/usr/bin/env python3
"""opening_make.py - the opening film (docs/fgt/opening_spec.md) from its pictures to the .msu; the cut is opening_cut.py's.

    opening_make.py --frames DIR [--frames DIR ...] --out DIR       NAME.msu, NAME.mp4 (silent), joins.png, and the checks

    --only render,encode,movie,sheet     some of the steps (default: all)
    --name forge_gt_msu1                 the files' name
    --step N                             a draft: every Nth picture of the new shots, held

Pictures are looked for in each DIR in turn; `render` puts what is missing in the LAST one (BLENDER, as film_make.py).
Reused shots are graded as LAST LIGHT's were, with film_cut.BRIGHT. Any fault found is printed and the exit is 1.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "tools")]
import film_cut as OLD          # noqa: E402
import opening_cut as C         # noqa: E402
import opening_post as Q        # noqa: E402

P, V = Q.P, Q.V


def find(dirs, shot, f):
    return next((p for d in dirs if (p := d / f"{shot}_{f:04d}.png").exists()), None)


def render(dirs):
    for shot, first, n, _, _ in C.frames():
        last = first + n - 1 if shot != "o25_mark" else Q.STILL - 1
        gone = [f for f in range(first, last + 1) if not find(dirs, shot, f)]
        if not gone:
            continue
        new = shot in Q.SHOTS
        cmd = [os.environ.get("BLENDER", "blender"), "-b", "--factory-startup", "-P", str(HERE / ("opening_shots.py" if new else "film_shots.py")), "--",
               shot, str(dirs[-1]), "3" if shot == "o25_mark" else "448", "16", f"{gone[0]}:{gone[-1]}"]
        print("render", shot, len(gone), flush=True)
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=ROOT)
        if not all(find(dirs, shot, f) for f in gone):
            sys.exit(f"opening_make: {shot} did not render:\n" + r.stdout[-3000:])


def pictures(dirs, step=1):
    """-> (shot, [(picture, exact, palette key)]) in the cut's order."""
    for shot, first, n, _, _ in C.frames():
        up, grey, _ = C.FADE.get(shot, (0, 0, 0))
        out = []
        for i in range(n):
            if shot in Q.SHOTS:
                f = i // step * step
                if shot == "o25_mark" and i >= Q.STILL:
                    a, e = Q.mark_picture(None, i)
                else:
                    a, e = Q.SHOTS[shot][0](find(dirs, shot, first + f), i if shot == "o01_rim" else f)
                out.append((a, e, 0))
                continue
            p = find(dirs, shot, first + i)
            if p is None:
                sys.exit(f"opening_make: no picture {shot} {first + i}")
            a, key = P.grade(p, OLD.BRIGHT.get(shot, 1.0)).astype(float), 0
            if i < up:
                a, key = grey + (a - grey) * ((i + .5) / up) ** 1.4, 1 + i
            out.append((np.clip(a + .5, 0, 255).astype(np.uint8), None, key))
        yield shot, out


def records(dirs, step=1):
    k = 0
    for shot, fr in pictures(dirs, step):
        pals = {}
        for key in dict.fromkeys(q for *_, q in fr):
            g = [a for a, _, q in fr if q == key]
            g = g[::max(1, len(g) // 12)]
            pals[key] = Q.Pal(g, Q.SHOTS[shot][1]()) if shot in Q.SHOTS else P.Pal(g)
        for a, e, q in fr:
            yield Q.encode(a, e, pals[q], k) if e is not None else V.encode(a, pals[q], k)
            k += 1
        print(f"encoded {shot}: {len(fr)} pictures, {len(pals)} palettes", flush=True)


def reseq(rec, k):
    at = V.P1_BYTES + V.P2_BYTES
    return rec[:at] + (k & V.SEQ_MASK).to_bytes(2, "little") + rec[at + 2:]


def pal_stream(ntsc):
    """25 a second on the same clock: the nearest of the 30 a second at each instant (film_make.py's)."""
    n = V.frames_for(len(ntsc) / C.FPS, V.PAL_HZ)
    return [reseq(ntsc[min(len(ntsc) - 1, round(t * C.FPS))], k) for k, t in enumerate(V.frame_times(V.PAL_HZ, n))]


def movie(recs, out, screen=False):
    """as a television shows it, silent. screen: the whole 256x224 with its bars."""
    w, h = (1024, 784) if screen else (1024, 576)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", f"{C.FPS:.6f}", "-i", "-",
                          "-threads", "3", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)],
                         stdin=subprocess.PIPE)
    for r in recs:
        a = P.shown(r) if screen else V.render(r)
        p.stdin.write(P.tv(a, 4).resize((w, h), Image.BILINEAR).tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit("opening_make: ffmpeg failed")


def sheet(recs, out):
    """every shot's first and last picture, side by side: each row's right is what the next row's left follows."""
    W, H, cols = 336, 192, 3
    fr = C.frames()
    rows = -(-len(fr) // cols)
    s = Image.new("RGB", (cols * (2 * W + 20), rows * (H + 24)), (16, 16, 22))
    d = ImageDraw.Draw(s)
    for j, (shot, first, n, k, b) in enumerate(fr):
        x, y = j // rows * (2 * W + 20), j % rows * (H + 24)
        for i, q in enumerate((k, k + n - 1)):
            s.paste(P.tv(V.render(recs[q]), 2).resize((W, H), Image.BILINEAR), (x + i * (W + 4), y + 20))
        d.text((x + 4, y + 3), f"{shot}  pictures {first}..{first + n - 1}  film {k}..{k + n - 1}  beat {b}", fill=(255, 220, 90), font_size=13)
    s.save(out)


def check(recs):
    """what the stream itself shows: read back from the records."""
    bad = []
    pix = [r[:V.P1_BYTES + V.P2_BYTES] for r in recs]
    words = [V.cgram_of(r) for r in recs]
    img = [V.render(r).astype(np.int16) for r in recs]
    fr = C.frames()
    want = sum(n for _, _, n, _, _ in fr)
    if len(recs) != want:
        bad.append(f"{len(recs)} records, the cut has {want}")
    if [V.seq_of(r) for r in recs] != list(range(len(recs))):
        bad.append("sequence words are not 0, 1, 2, ...")
    for shot, first, n, k, _ in fr:
        still = len(recs) - 21 if shot == "o25_mark" else 10 ** 9
        same = [j for j in range(k + 1, k + n) if pix[j] == pix[j - 1] and j <= still and not (shot == "o01_rim" and j < 4)]   # (the emblem alone, till its light starts)
        if same:
            bad.append(f"{shot}: picture repeated at film {same}")
        up = C.FADE.get(shot, (0,))[0]
        if len(set(words[k + up:k + n])) != 1:
            bad.append(f"{shot}: its palette changes within the shot")
        d = np.array([np.abs(img[j] - img[j - 1]).mean() for j in range(k + 1, k + n)])
        for j in range(1, len(d) - 1):                       # a jump (or a missing picture): one step far above both beside it
            if d[j] > 6 and d[j] > 2.2 * max(d[j - 1], d[j + 1]):
                bad.append(f"{shot}: a jump at film {k + 1 + j} ({d[j]:.1f} against {d[j - 1]:.1f} and {d[j + 1]:.1f})")
    if len({(a, b) for a, b in zip(pix[-21:], words[-21:])}) != 1:
        bad.append("the last 21 pictures are not one still picture")
    em, _ = Q.emblem()
    if not np.array_equal(img[0], em):
        bad.append("picture 0 is not the emblem")
    still, logo, _ = Q.title_still()
    off = (img[-1] != still).any(-1) & ~logo
    if off.any():
        bad.append(f"the last picture differs from the title in {off.sum()} pixels away from the logo")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", type=Path, action="append", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--name", default="forge_gt_msu1")
    ap.add_argument("--only", default="render,encode,movie,sheet")
    ap.add_argument("--step", type=int, default=1)
    a = ap.parse_args()
    steps = a.only.split(",")
    a.out.mkdir(parents=True, exist_ok=True)
    if "render" in steps:
        render(a.frames)
    if steps == ["render"]:
        return
    ntsc = list(records(a.frames, a.step))
    if "encode" in steps:
        pal = pal_stream(ntsc)
        V.write_file(a.out / f"{a.name}.msu", ntsc, pal)
        print(f"{a.name}.msu: {len(ntsc)} NTSC + {len(pal)} PAL pictures")
    if "movie" in steps:
        movie(ntsc, a.out / f"{a.name}.mp4")
    if "sheet" in steps:
        sheet(ntsc, a.out / "joins.png")
    bad = check(ntsc)
    print("\n".join(["FAULT " + b for b in bad]) or "checks: clean")
    sys.exit(bool(bad) and a.step == 1)


if __name__ == "__main__":
    main()
