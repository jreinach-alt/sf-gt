#!/usr/bin/env python3
"""publish.py — SUPERFORGE GT: a ROM leaves the tree only as a CLEAN build of a commit.

    python3 tools/fgt/publish.py LABEL [--film BASE] [--silent] [--dest DIR] [--keep]

What it does:

  1. refuses a dirty tree (the ROM must be a commit's);
  2. unpacks HEAD (`git archive`) into a scratch directory and runs
     `make forge_gt forge_gt_msu1` there — a clean build of both builds
     (docs/fgt/opening_spec.md section 4) by construction: nothing made
     earlier is in it;
  3. compares those images' md5s with the working tree's own
     build/forge_gt.sfc and build/forge_gt_msu1.sfc (the incremental builds
     every test ran on). If one differs it says which blobs differ and STOPS: the tree's build is stale
     somewhere (a Makefile rule that does not list something its script
     reads) and what was measured on it was not this commit;
  4. copies the CLEAN image to DEST/superforge_gt_<LABEL>_<md5[:8]>.sfc
     (default DEST: ~/gt_resume/builds), and the enhanced
     one to a folder of its own beside it, superforge_gt_<LABEL>_msu1_<md5[:8]>/
     forge_gt_msu1.sfc — with --film BASE its two files too (BASE.msu and
     BASE-1.pcm, checked: the player's format, a picture for each console, the
     track's header), named as the cartridge looks for them. With --silent the
     clean tree's `make forge_gt_silent` image as well.

The console test build (make forge_gt_msu1_check) is never published: an image
that holds its strings is refused.

Why (docs/fgt/dx_paper_cuts_newtracks.md, "Phase 3a"): the new tracks' phase-2
ROM was copied out of an incremental tree whose path speeds and baked rival
lines for two layouts had been built before a change of the grip tables in
gen_game_data.py — the Makefile's rules did not list that file — and a clean
build of the same commit was a different ROM. The rules list every tool now
(Makefile FGT_PY); this is the check that does not depend on the rules being
right.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = Path.home() / "gt_resume" / "builds"
ROMS = ("forge_gt", "forge_gt_msu1")
CHECK_MARK = b"FILM CHECK"              # game/forge_gt/msu1/film_check.inc's strings
SCRATCH = Path.home() / "gt_resume" / "newtracks" / "engine" / "publish"


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def sh(*cmd, cwd=ROOT, **kw):
    return subprocess.run(list(cmd), cwd=cwd, text=True, capture_output=True, **kw)


def check_film(base: Path) -> tuple[Path, Path]:
    """the film and the track: the format the player plays, or no publish."""
    msu, pcm = base.with_name(base.name + ".msu"), base.with_name(base.name + "-1.pcm")
    h = msu.open("rb").read(64)
    n, on, p, op = struct.unpack_from("<HIHI", h, 12)
    if h[:4] != b"SFMV" or struct.unpack_from("<H", h, 4)[0] != 2 or not n or not p:
        raise SystemExit(f"publish: {msu} is not a v2 film with pictures for both consoles")
    if msu.stat().st_size < max(on + n * 32768, op + p * 32768):
        raise SystemExit(f"publish: {msu} is shorter than its header says")
    if pcm.open("rb").read(4) != b"MSU1" or (pcm.stat().st_size - 8) % 4:
        raise SystemExit(f"publish: {pcm} is not an MSU-1 track")
    print(f"publish: the film {n} / {p} pictures (NTSC / PAL), the track "
          f"{(pcm.stat().st_size - 8) / 4 / 44100:.3f} s")
    return msu, pcm


def differing_blobs(a: Path, b: Path) -> list:
    out = []
    for f in sorted((a / "build" / "assets" / "fgt").glob("*.bin")):
        g = b / "build" / "assets" / "fgt" / f.name
        if not g.exists() or g.read_bytes() != f.read_bytes():
            out.append(f.name)
    for f in sorted((a / "build" / "fgt").glob("*.inc")):
        g = b / "build" / "fgt" / f.name
        if not g.exists() or g.read_bytes() != f.read_bytes():
            out.append(f.name)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("label")
    ap.add_argument("--silent", action="store_true", help="also the capture-only silent build")
    ap.add_argument("--film", type=Path, default=None, metavar="BASE",
                    help="the enhanced build's files, BASE.msu and BASE-1.pcm")
    ap.add_argument("--dest", type=Path, default=DEST)
    ap.add_argument("--keep", action="store_true", help="keep the scratch tree")
    a = ap.parse_args()
    dirty = sh("git", "status", "--porcelain").stdout.strip()
    if dirty:
        print("publish: the tree is not clean — commit first:\n" + dirty[:600])
        return 1
    head = sh("git", "rev-parse", "HEAD").stdout.strip()
    film = check_film(a.film) if a.film else None
    for name in ROMS:
        if not (ROOT / "build" / f"{name}.sfc").exists():
            print(f"publish: no build/{name}.sfc in the tree (make {name})")
            return 1
    SCRATCH.mkdir(parents=True, exist_ok=True)
    tree = Path(tempfile.mkdtemp(prefix=head[:8] + "_", dir=SCRATCH))
    try:
        tar = tree / "head.tar"
        subprocess.run(["git", "archive", "-o", str(tar), head], cwd=ROOT, check=True)
        with tarfile.open(tar) as t:
            t.extractall(tree / "t")
        tar.unlink()
        src = tree / "t"
        env = dict(os.environ)
        r = subprocess.run(["make", *ROMS], cwd=src, env=env, text=True, capture_output=True)
        if r.returncode:
            print("publish: the clean build failed:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        sums = {}
        for name in ROMS:
            clean = src / "build" / f"{name}.sfc"
            sums[name], m_mine = md5(clean), md5(ROOT / "build" / f"{name}.sfc")
            print(f"publish: commit {head[:8]}: {name}: clean build {sums[name]}, the tree's build {m_mine}")
            if CHECK_MARK in clean.read_bytes():
                print(f"publish: {name} holds the console test build's readout; nothing copied")
                return 1
            if sums[name] == m_mine:
                continue
            print("publish: THEY DIFFER — the tree's build is stale. Blobs that differ: "
                  + ", ".join(differing_blobs(src, ROOT)[:40]))
            print("publish: nothing copied. `make clean && make forge_gt forge_gt_msu1`, measure again, publish again.")
            return 2
        a.dest.mkdir(parents=True, exist_ok=True)
        out = a.dest / f"superforge_gt_{a.label}_{sums['forge_gt'][:8]}.sfc"
        shutil.copyfile(src / "build" / "forge_gt.sfc", out)
        print(f"publish: {out}")
        d = a.dest / f"superforge_gt_{a.label}_msu1_{sums['forge_gt_msu1'][:8]}"
        d.mkdir(exist_ok=True)
        shutil.copyfile(src / "build" / "forge_gt_msu1.sfc", d / "forge_gt_msu1.sfc")
        if film:
            shutil.copyfile(film[0], d / "forge_gt_msu1.msu")
            shutil.copyfile(film[1], d / "forge_gt_msu1-1.pcm")
        print(f"publish: {d}/ " + ("(the ROM, the film, the track)" if film else
                                   "(the ROM alone: --film BASE adds the film and the track)"))
        if a.silent:
            r = subprocess.run(["make", "forge_gt_silent"], cwd=src, env=env, text=True, capture_output=True)
            if r.returncode:
                print("publish: the clean SILENT build failed:\n" + (r.stdout + r.stderr)[-1500:])
                return 1
            sil = src / "build" / "forge_gt_silent.sfc"
            out = a.dest / f"superforge_gt_{a.label}_silent_{md5(sil)[:8]}.sfc"
            shutil.copyfile(sil, out)
            print(f"publish: {out}")
        return 0
    finally:
        if not a.keep:
            shutil.rmtree(tree, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
