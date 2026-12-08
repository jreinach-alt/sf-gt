#!/usr/bin/env python3
"""publish.py — SUPERFORGE GT: a ROM leaves the tree only as a CLEAN build of a commit.

    python3 tools/fgt/publish.py LABEL [--silent] [--dest DIR] [--keep]

What it does:

  1. refuses a dirty tree (the ROM must be a commit's);
  2. unpacks HEAD (`git archive`) into a scratch directory and runs
     `make forge_gt` there — a clean build by construction: nothing made
     earlier is in it;
  3. compares that image's md5 with the working tree's own
     build/forge_gt.sfc (the incremental build every test ran on). If they
     differ it says which blobs differ and STOPS: the tree's build is stale
     somewhere (a Makefile rule that does not list something its script
     reads) and what was measured on it was not this commit;
  4. copies the CLEAN image to DEST/superforge_gt_<LABEL>_<md5[:8]>.sfc
     (default DEST: ~/gt_resume/builds), and with --silent
     the clean tree's `make forge_gt_silent` image beside it.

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
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = Path.home() / "gt_resume" / "builds"
SCRATCH = Path.home() / "gt_resume" / "newtracks" / "engine" / "publish"


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def sh(*cmd, cwd=ROOT, **kw):
    return subprocess.run(list(cmd), cwd=cwd, text=True, capture_output=True, **kw)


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
    ap.add_argument("--dest", type=Path, default=DEST)
    ap.add_argument("--keep", action="store_true", help="keep the scratch tree")
    a = ap.parse_args()
    dirty = sh("git", "status", "--porcelain").stdout.strip()
    if dirty:
        print("publish: the tree is not clean — commit first:\n" + dirty[:600])
        return 1
    head = sh("git", "rev-parse", "HEAD").stdout.strip()
    mine = ROOT / "build" / "forge_gt.sfc"
    if not mine.exists():
        print("publish: no build/forge_gt.sfc in the tree (make forge_gt)")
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
        r = subprocess.run(["make", "forge_gt"], cwd=src, env=env, text=True, capture_output=True)
        if r.returncode:
            print("publish: the clean build failed:\n" + (r.stdout + r.stderr)[-1500:])
            return 1
        clean = src / "build" / "forge_gt.sfc"
        m_clean, m_mine = md5(clean), md5(mine)
        print(f"publish: commit {head[:8]}: clean build {m_clean}, the tree's build {m_mine}")
        if m_clean != m_mine:
            print("publish: THEY DIFFER — the tree's build is stale. Blobs that differ: "
                  + ", ".join(differing_blobs(src, ROOT)[:40]))
            print("publish: nothing copied. `make clean && make forge_gt`, measure again, publish again.")
            return 2
        a.dest.mkdir(parents=True, exist_ok=True)
        out = a.dest / f"superforge_gt_{a.label}_{m_clean[:8]}.sfc"
        shutil.copyfile(clean, out)
        print(f"publish: {out}")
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
