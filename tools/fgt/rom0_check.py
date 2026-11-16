#!/usr/bin/env python3
"""rom0_check.py — forge_gt's first code bank: its headroom, and the far bank's rules.

`make rom0-check` (after `make forge_gt`). Two checks, both read from what ld65
wrote beside the ROM (the link map and the debug info), never from source
guesses:

1. HEADROOM. ROM0 ($80:8000, vendor/rom/lorom_4m.cfg) holds every segment the
   config loads into it (CODE, RODATA). Fewer than --margin bytes left fails:
   the bank runs out here, in a gate, not as a link error in someone's merge.

2. THE FAR BANK'S RULES. FARCODE is a second code bank at $FE:8000 (window
   126). Code there runs with the program bank $FE and the data bank 0, and two
   kinds of instruction silently do the wrong thing across the line, because
   ld65 truncates a 24-bit label to the 16 bits the instruction holds:

   * `jsr` / `jmp` (absolute, and the indexed-indirect forms, whose table is
     read from the program bank) to a label in the OTHER code bank — the call
     lands at the same offset in its own bank. Cross with `jsl` / `jml` only.
   * a DB-relative read or write (`lda a:x`, `lda x, y`, `cmp x`, ...) of a
     label in FARCODE — DB is 0, so it reads window 0's byte at that offset.
     Read far data with a long address (`lda f:x, x`), keep the table in CODE,
     or set DB for the loop and say so with an override.
   * likewise a 16-bit pointer (`.word` / `.addr` / an immediate) to a
     FARCODE label, which the code that uses it reads with DB = 0 or jumps
     through with PB = $80; and a `.word` table in one code bank pointing at
     code in the other.

   Each finding names the source line. A site that is right by construction
   (the code sets DB to the label's bank around the read) carries
   `; FAR-LINT: ok — <reason>` on its line or within the 3 lines above it, the
   same convention as width-lint / zp-lint; the reason is required.

   A finding inside a routine that nothing references and that nothing falls
   into (a scene's copy of a shared file whose other half that scene never
   calls) is reported as DEAD and does not fail the gate.

Usage:
    python3 tools/fgt/rom0_check.py --map build/fgt/forge_gt.map \\
        --dbg build/fgt/forge_gt.dbg --cfg vendor/rom/lorom_4m.cfg --margin 512
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
FAR_SEG = "FARCODE"
OVERRIDE = re.compile(r";\s*FAR-LINT:\s*ok\s*(?:—|--|:|\s-\s)\s*\S")
OVERRIDE_BARE = re.compile(r";\s*FAR-LINT:\s*ok\b")
# instructions that move control by a 16-bit operand inside the program bank
NEAR_FLOW = {"jsr", "jmp"}
LONG_FLOW = {"jsl", "jml"}
BRANCHES = {"bra", "brl", "beq", "bne", "bcc", "bcs", "bmi", "bpl", "bvc", "bvs"}
EXITS = {"rts", "rtl", "rti", "jmp", "jml", "bra", "brl", "stp"}
POINTER_DIRECTIVES = {".word", ".addr", ".dbyt"}


# --------------------------------------------------------------------------
# inputs
# --------------------------------------------------------------------------
def rom0_segments(cfg: Path) -> tuple[int, list[str], int]:
    """(ROM0 size, the segments loaded into it, FARCODE's area size)."""
    text = cfg.read_text()
    mem = dict(re.findall(r"^\s*(\w+):\s*start\s*=\s*\$[0-9A-Fa-f]+,\s*size\s*=\s*\$([0-9A-Fa-f]+)",
                          text, re.M))
    segs = re.findall(r"^\s*(\w+):\s*load\s*=\s*(\w+)", text, re.M)
    in_rom0 = [name for name, area in segs if area == "ROM0"]
    far_area = next((area for name, area in segs if name == FAR_SEG), None)
    far_size = int(mem[far_area], 16) if far_area else 0
    return int(mem["ROM0"], 16), in_rom0, far_size


def map_segment_sizes(mapfile: Path) -> dict[str, int]:
    out = {}
    text = mapfile.read_text()
    block = text.split("Segment list:", 1)[1]
    for m in re.finditer(r"^(\w+)\s+([0-9A-F]{6})\s+([0-9A-F]{6})\s+([0-9A-F]{6})", block, re.M):
        out[m.group(1)] = int(m.group(4), 16)
    return out


def load_dbg(path: Path) -> dict[str, list[dict]]:
    recs: dict[str, list[dict]] = defaultdict(list)
    for ln in path.read_text().splitlines():
        kind, _, rest = ln.partition("\t")
        recs[kind].append({m.group(1): m.group(2).strip('"')
                           for m in re.finditer(r'(\w+)=("[^"]*"|[^,]+)', rest)})
    return recs


# --------------------------------------------------------------------------
# the far bank's rules
# --------------------------------------------------------------------------
class Dbg:
    def __init__(self, recs):
        self.segs = {d["id"]: d for d in recs["seg"]}
        self.spans = {d["id"]: d for d in recs["span"]}
        self.lines = {d["id"]: d for d in recs["line"]}
        self.files = {d["id"]: d["name"] for d in recs["file"]}
        self.scopes = {d["id"]: d for d in recs["scope"]}
        self.syms = [d for d in recs["sym"] if d.get("type") == "lab" and "seg" in d]
        self._src: dict[str, list[str]] = {}
        # instruction spans (no data type) by start address, for "what precedes"
        self.ends: dict[int, str] = {}
        for lid, ln in self.lines.items():
            for sp in self.line_spans(lid):
                if "type" in sp:
                    continue
                a = self.addr(sp)
                self.ends[a + int(sp["size"], 0)] = lid

    def seg_name(self, seg_id):
        return self.segs[seg_id]["name"]

    def addr(self, span) -> int:
        return int(self.segs[span["seg"]]["start"], 0) + int(span["start"], 0)

    def line_spans(self, lid):
        sp = self.lines[lid].get("span")
        return [self.spans[s] for s in sp.split("+")] if sp else []

    def source(self, lid) -> tuple[str, int, list[str]]:
        ln = self.lines[lid]
        f = self.files[ln["file"]]
        if f not in self._src:
            p = Path(f) if Path(f).is_absolute() else ROOT / f
            try:
                self._src[f] = p.read_text().splitlines()
            except OSError:
                self._src[f] = []
        return f, int(ln["line"]), self._src[f]

    def text(self, lid) -> str:
        f, n, src = self.source(lid)
        return src[n - 1] if 0 < n <= len(src) else ""

    def overridden(self, lid) -> tuple[bool, bool]:
        """(a reasoned override covers this line, a bare override does)."""
        f, n, src = self.source(lid)
        window = src[max(0, n - 4):n]
        return (any(OVERRIDE.search(t) for t in window),
                any(OVERRIDE_BARE.search(t) and not OVERRIDE.search(t) for t in window))

    def where(self, lid) -> str:
        f, n, _ = self.source(lid)
        return f"{f}:{n}"

    def name(self, sym) -> str:
        sc = self.scopes.get(sym.get("scope", ""), {}).get("name", "")
        if sym["name"].startswith("@") and "parent" in sym:
            par = next((s for s in self.syms if s["id"] == sym["parent"]), None)
            if par is not None:
                return f"{self.name(par)}{sym['name']}"
        return f"{sc}::{sym['name']}" if sc else f"::{sym['name']}"


def window(bank: int) -> int:
    """$00 and $80 are the same window (and so are $01/$81 ...)."""
    return bank & 0x7F


def mnemonic(text: str) -> tuple[str, str]:
    code = text.split(";", 1)[0].strip()
    code = re.sub(r"^(?:[A-Za-z_@][\w@]*:|:)\s*", "", code)   # a label on the line
    if not code:
        return "", ""
    parts = code.split(None, 1)
    return parts[0].lower(), (parts[1] if len(parts) > 1 else "")


def far_findings(d: Dbg) -> tuple[list[str], list[str], list[str]]:
    errors, dead, bare = [], [], []
    far_ids = {sid for sid, s in d.segs.items() if s["name"] == FAR_SEG}
    code_ids = {sid for sid, s in d.segs.items() if s["name"] in ("CODE", "RODATA")} | far_ids
    if not far_ids:
        return errors, dead, bare
    # routine heads (non-cheap labels) per code segment, by address
    heads = sorted(((int(s["val"], 0), s) for s in d.syms
                    if s["seg"] in code_ids and not s["name"].startswith("@")),
                   key=lambda t: t[0])
    referenced = {s["id"] for s in d.syms if s.get("ref")}

    def is_dead(at: int) -> bool:
        """The routine holding `at` has no reference and nothing falls into it."""
        head = None
        for a, s in heads:
            if a > at:
                break
            head = (a, s)
        if head is None or head[1]["id"] in referenced:
            return False
        prev = d.ends.get(head[0])
        if prev is None:
            return False
        return mnemonic(d.text(prev))[0] in EXITS

    for sym in d.syms:
        if sym["seg"] not in code_ids:
            continue
        sbank = window(int(sym["val"], 0) >> 16)
        sym_far = sym["seg"] in far_ids
        for lid in (sym.get("ref") or "").split("+"):
            if not lid or lid not in d.lines:
                continue
            spans = [sp for sp in d.line_spans(lid) if sp["seg"] in code_ids]
            if not spans:
                continue                           # an .assert or an equate
            op, arg = mnemonic(d.text(lid))
            if not op:
                continue
            for sp in spans:
                at = d.addr(sp)
                cbank = window(at >> 16)
                code_far = sp["seg"] in far_ids
                problem = None
                if op in NEAR_FLOW and not re.match(r"\s*(?:f:|\[)", arg):
                    if cbank != sbank:
                        problem = (f"`{op}` to {d.name(sym)} crosses the bank line "
                                   f"(${at:06X} -> ${int(sym['val'], 0):06X}): use jsl through a "
                                   f"`jsr x / rtl` thunk")
                elif op in LONG_FLOW or op in BRANCHES:
                    pass
                elif op in POINTER_DIRECTIVES:
                    if sym_far or code_far:
                        if cbank != sbank:
                            problem = (f"`{op}` pointer to {d.name(sym)} in the other code bank")
                elif op.startswith("."):
                    pass                           # .byte ^x, .faraddr, ... : long or bank bytes
                elif sym_far:
                    if re.search(r"(?:^|[\s(])f:|^\s*>|\[", arg) or "^" in arg:
                        pass                       # long addressing, or the bank byte itself
                    elif arg.lstrip().startswith("#"):
                        problem = (f"a 16-bit pointer to far label {d.name(sym)}: its users "
                                   f"read with DB = 0 / jump with PB = $80")
                    else:
                        problem = (f"DB-relative `{op}` of far label {d.name(sym)}: DB is 0, so "
                                   f"this reads window 0 at ${int(sym['val'], 0) & 0xFFFF:04X}; use "
                                   f"`f:` or keep the label in CODE")
                if problem is None:
                    continue
                ok, bare_ok = d.overridden(lid)
                where = d.where(lid)
                if ok:
                    continue
                if bare_ok:
                    bare.append(f"{where}: FAR-LINT override without a reason (it does not "
                                f"cover: {problem})")
                elif is_dead(at) and not op.startswith("."):   # (code that never runs; a table is data)
                    dead.append(f"{where}: {problem}")
                else:
                    errors.append(f"{where}: {problem}")
    return sorted(set(errors)), sorted(set(dead)), sorted(set(bare))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--map", type=Path, default=ROOT / "build/fgt/forge_gt.map")
    ap.add_argument("--dbg", type=Path, default=ROOT / "build/fgt/forge_gt.dbg")
    ap.add_argument("--cfg", type=Path, default=ROOT / "vendor/rom/lorom_4m.cfg")
    ap.add_argument("--margin", type=int, default=512)
    a = ap.parse_args(argv)

    size, in_rom0, far_size = rom0_segments(a.cfg)
    sizes = map_segment_sizes(a.map)
    used = sum(sizes.get(s, 0) for s in in_rom0)
    free = size - used
    detail = ", ".join(f"{s} {sizes.get(s, 0)}" for s in in_rom0)
    print(f"rom0-check: ROM0 {used} of {size} B used ({detail}); {free} B free, "
          f"margin {a.margin}")
    far_used = sizes.get(FAR_SEG, 0)
    if far_size:
        print(f"rom0-check: {FAR_SEG} {far_used} of {far_size} B used; {far_size - far_used} B free")
    rc = 0
    if free < a.margin:
        print(f"rom0-check: FAIL — {free} B free in ROM0, under the {a.margin} B margin. Move "
              f"cold code to {FAR_SEG} (docs/fgt/design.md section 3) rather than lowering "
              f"the margin.")
        rc = 1

    errors, dead, bare = far_findings(Dbg(load_dbg(a.dbg)))
    for e in errors:
        print(f"  FAR  {e}")
    for e in dead:
        print(f"  DEAD {e}  (unreachable: reported, not failed)")
    for e in bare:
        print(f"  BARE {e}")
    if errors or bare:
        print(f"rom0-check: FAIL — {len(errors)} far-bank finding(s), {len(bare)} bare override(s)")
        rc = 1
    elif rc == 0:
        print(f"rom0-check: ok ({len(dead)} unreachable site(s) noted)")
    return rc


if __name__ == "__main__":
    sys.exit(main())
