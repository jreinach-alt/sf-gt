#!/usr/bin/env python3
"""rom0_check.py — forge_gt's first code bank: its headroom, and the far bank's rules.

`make rom0-check` (after `make forge_gt`). It reads what ld65 wrote beside the
ROM (the link map, the debug info) and the ROM image itself, never source
guesses:

1. HEADROOM. ROM0 ($80:8000, vendor/rom/exhirom_6m.cfg) holds every segment the
   config loads into it (CODE, RODATA). Fewer than --margin bytes left fails:
   the bank runs out here, in a gate, not as a link error in someone's merge.

2. THE FAR BANK'S RULES. FARCODE is a second code bank at $FE:8000 (the
   ExHiROM map's window 62, allocator/rom_maps.py). Code there runs with the
   program bank $FE and the data bank 0, and
   ld65 truncates a 24-bit label to the 16 bits an instruction holds without a
   word, so these silently do the wrong thing across the line:

   * `jsr` / `jmp` (absolute, and the indexed-indirect forms, whose table is
     read from the program bank) to code in the OTHER code bank — the call
     lands at the same offset in its own bank. Cross with `jsl` / `jml` only.
   * a return of the wrong width: a routine entered by `jsl` that leaves by
     `rts`, or one entered by `jsr` that leaves by `rtl` (a `jsl` into $80
     goes through a `name_l: jsr name / rtl` thunk).
   * a DB-relative read or write (`lda a:x`, `lda x, y`, `cmp x`, ...) of a
     label in FARCODE — DB is 0, so it reads bank $00 (ROM0, through its
     mirror) at that offset. Read far
     data with a long address (`lda f:x, x`), keep the table in CODE, or set
     DB for the loop and say so with an override.
   * a 16-bit pointer to a FARCODE label: an immediate (`lda #.loword(x)`,
     `pea x - 1`), a `.word` / `.addr` table, or a split `.lobytes` /
     `.hibytes` table — whoever uses it reads with DB = 0 or jumps with PB =
     $80; and a `.word` table in one code bank pointing at code in the other.

   HOW. Every instruction is taken from the image: the debug info gives each
   source line's byte spans (macro expansions included — a macro body's line
   has its own span inside the invocation's), the line's text says whether a
   span is an instruction or a directive's data, and the OPCODE BYTE at the
   span says what the instruction is. So a `jsr` inside a macro, or in an
   object with no symbols of its own, is a `jsr` all the same. Symbols are used
   for two things only: naming sites, and intent the bytes cannot show (which
   label a DB-relative operand or a pointer means — a reference ld65 records
   on the line, matched against the operand's value).

   Returns are matched to entries by walking the code from every `jsr` / `jsl`
   target: branches both ways (named or unnamed labels alike), `jmp` / `jml`
   followed, calls stepped over, until an `rts` / `rtl` / `rti` / `stp` or an
   indirect jump.

   Each finding names the source line (and, in a macro, the macro body's
   line). A site that is right by construction carries `; FAR-LINT: ok —
   <reason>` on its line or within the 3 lines above it, the same convention
   as width-lint / zp-lint; the reason is required.

   A finding in code nothing can reach is reported as DEAD and does not fail
   the gate. Reachable = from a label a data table names (the vectors, the
   scene tables, ...), or a label a reachable line names (`lda #.loword(x)`,
   `pea x - 1`), or a line no instruction spans (an equate, an `.assert`)
   names, through every branch, jump, call and fall-through. (A title scene's
   copy of a shared file has routines the title never calls.)

3. THE DEBUG INFO IS WHOLE. Every byte of CODE, RODATA and FARCODE must be
   spanned by a source line: an object assembled without `-g` (the game's, or
   the TAD wrapper's) would hide its instructions from every rule above, so
   uncovered bytes fail the gate rather than pass it.

What it does not see (documented gaps): a jump through a table read at run
time from RAM, or through `jmp (abs,x)` / `jsr (abs,x)` (the table's entries
are checked as pointers, not as entries of a kind); an instruction encoded
with `.byte` (it is data to this checker); a DB-relative operand in $80 code
that reaches a far label through an equate (in FARCODE that is still caught:
every DB-relative operand >= $8000 there must land on a table in ROM0).

--also ROM checks that another link of the same code objects (forge_gt_silent:
the same objects, another audio data object) holds byte-identical code banks,
so the rules proven here hold for it.

Usage:
    python3 tools/fgt/rom0_check.py --map build/fgt/forge_gt.map \\
        --dbg build/fgt/forge_gt.dbg --cfg vendor/rom/exhirom_6m.cfg --margin 512
"""
from __future__ import annotations

import argparse
import bisect
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
FAR_SEG = "FARCODE"
# the enhanced build's third code bank ($FF:0000, engine/features/fgt_msu1_rom):
# far like FARCODE — DB is 0 there too — and a region of its own (a jsr from
# one far bank to the other is as wrong as one to $80). Absent from the
# standard build.
OPEN_SEG = "BANK190"
NEAR_SEGS = ("CODE", "RODATA")
OVERRIDE = re.compile(r";\s*FAR-LINT:\s*ok\s*(?:—|--|:|\s-\s)\s*\S")
OVERRIDE_BARE = re.compile(r";\s*FAR-LINT:\s*ok\b")

MNEMONICS = set("""
adc and asl bcc bcs beq bge bit blt bmi bne bpl bra brk brl bvc bvs clc cld cli
clv cmp cop cpa cpx cpy dea dec dex dey eor ina inc inx iny jml jmp jsl jsr lda
ldx ldy lsr mvn mvp nop ora pea pei per pha phb phd phk php phx phy pla plb pld
plp plx ply rep rol ror rti rtl rts sbc sec sed sei sep sta stp stx sty stz swa
tad tas tax tay tcd tcs tda tdc trb tsa tsb tsc tsx txa txs txy tya tyx wai wdm
xba xce""".split())

# ---- the 65816 opcode map, as far as these rules need it -------------------
JSR, JMP, JSL, JML = 0x20, 0x4C, 0x22, 0x5C
JMP_IND, JMP_INDX, JSR_INDX, JML_IND = 0x6C, 0x7C, 0xFC, 0xDC
RTS, RTL, RTI, STP, BRK, COP = 0x60, 0x6B, 0x40, 0xDB, 0x00, 0x02
BRA, BRL, PEA = 0x80, 0x82, 0xF4
BRANCHES = {0x10, 0x30, 0x50, 0x70, 0x90, 0xB0, 0xD0, 0xF0}
IMM_MX = {0x09, 0x29, 0x49, 0x69, 0x89, 0xA9, 0xC9, 0xE9, 0xA0, 0xA2, 0xC0, 0xE0}
# DB-relative absolute data operands (abs, abs,x, abs,y) — not the jumps
ABS_DATA = ({op for op in range(256) if op & 0x0F in (0x0C, 0x0D, 0x0E)}
            | {op for op in range(256) if op & 0x0F == 0x09 and op & 0x10}) \
    - {JMP, 0x5C, JMP_IND, JMP_INDX, JML_IND, JSR_INDX}
MNEMONIC_OF = {JSR: "jsr", JMP: "jmp", JSR_INDX: "jsr", JMP_INDX: "jmp", JSL: "jsl",
               JML: "jml", JMP_IND: "jmp", JML_IND: "jml", RTS: "rts", RTL: "rtl"}


def op_lengths(op: int) -> set[int]:
    lo = op & 0x0F
    if op in IMM_MX:
        return {2, 3}
    if lo in (0x08, 0x0A, 0x0B) or op in (RTI, RTS):
        return {1}
    if lo == 0x0F or op in (JSL, JML):
        return {4}
    if lo in (0x0C, 0x0D, 0x0E) or (lo == 0x09 and op & 0x10):
        return {3}
    if op in (JSR, BRL, 0x62, PEA, 0x44, 0x54):
        return {3}
    return {2}


def op_name(op: int) -> str:
    if op in MNEMONIC_OF:
        return MNEMONIC_OF[op]
    return f"opcode ${op:02X}"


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


def window(bank: int) -> int:
    """$00 and $80 are the same window (and so are $01/$81 ...)."""
    return bank & 0x7F


def first_token(text: str) -> str:
    code = text.split(";", 1)[0].strip()
    code = re.sub(r"^(?:[A-Za-z_@][\w@]*:|:)\s*", "", code)   # a label on the line
    return code.split(None, 1)[0].lower() if code else ""


# --------------------------------------------------------------------------
# the program: every source line's spans, decoded from the image
# --------------------------------------------------------------------------
class Insn:
    __slots__ = ("addr", "size", "op", "arg", "far", "lids", "seg")

    def __init__(self, addr, size, op, arg, far, lids, seg):
        self.addr, self.size, self.op, self.arg, self.far, self.lids, self.seg = \
            addr, size, op, arg, far, lids, seg

    @property
    def w16(self) -> int:
        return self.arg[0] | (self.arg[1] << 8)

    @property
    def w24(self) -> int:
        return self.arg[0] | (self.arg[1] << 8) | (self.arg[2] << 16)


class Dbg:
    def __init__(self, recs, rom: Path | None = None):
        self.segs = {d["id"]: d for d in recs["seg"]}
        self.spans = {d["id"]: d for d in recs["span"]}
        self.lines = {d["id"]: d for d in recs["line"]}
        self.files = {d["id"]: d["name"] for d in recs["file"]}
        self.scopes = {d["id"]: d for d in recs["scope"]}
        self.allsyms = {d["id"]: d for d in recs["sym"]}
        self.syms = [d for d in recs["sym"] if d.get("type") == "lab" and "seg" in d]
        self._src: dict[str, list[str]] = {}
        self.far_ids = {sid for sid, s in self.segs.items() if s["name"] in (FAR_SEG, OPEN_SEG)}
        self.near_ids = {sid for sid, s in self.segs.items() if s["name"] in NEAR_SEGS}
        self.code_ids = self.far_ids | self.near_ids
        # every segment written to the image is decoded: code also lives in
        # data windows (the TAD data object's LoadAudioData, jsl'd from TAD)
        self.rom_ids = {sid for sid, s in self.segs.items() if "ooffs" in s}
        self.image = self._load_image(rom)
        # every line's spans, by segment, as intervals of absolute addresses
        self.ivals: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
        for lid, ln in self.lines.items():
            for sp in self.line_spans(lid):
                n = int(sp["size"], 0)
                if n:
                    a = self.addr(sp)
                    self.ivals[sp["seg"]].append((a, a + n, lid))
        for v in self.ivals.values():
            v.sort(key=lambda t: (t[0], -t[1]))
        self._starts = {sid: [t[0] for t in v] for sid, v in self.ivals.items()}
        self.insns: dict[int, Insn] = {}
        self.data: list[tuple[int, int]] = []          # ROM0 data leaves (a, b)
        self.undecodable: list[tuple[int, str]] = []
        self.uncovered: dict[str, tuple[int, int, int]] = {}
        self._decode()

    # -- the image --------------------------------------------------------
    def _load_image(self, rom: Path | None) -> bytes:
        if rom is None:
            on = next((s.get("oname") for s in self.segs.values() if s.get("oname")), None)
            if on is None:
                return b""
            rom = Path(on) if Path(on).is_absolute() else ROOT / on
            # (int21) the Makefile links the image as <name>.part and renames
            # it into place once post-processed: the debug info names the
            # .part, which is gone by now — the image is the renamed one
            if rom.suffix == ".part" and not rom.exists():
                rom = rom.with_suffix("")
        return rom.read_bytes()

    def seg_of(self, addr: int):
        for alias in (addr, addr ^ 0x800000):
            for sid, s in self.segs.items():
                st, n = int(s["start"], 0), int(s["size"], 0)
                if "ooffs" in s and st <= alias < st + n:
                    return sid, alias
        return None, addr

    def read(self, addr: int, n: int) -> bytes:
        sid, a = self.seg_of(addr)
        if sid is None:
            return b""
        s = self.segs[sid]
        off = int(s["ooffs"]) + a - int(s["start"], 0)
        return self.image[off:off + n]

    # -- spans and lines --------------------------------------------------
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

    def is_macro_line(self, lid) -> bool:
        return self.lines[lid].get("type") == "2"

    def _decode(self):
        """Leaves of the span tree in the code segments: instructions or data."""
        for sid in self.rom_ids:
            seg = self.segs[sid]
            st, n = int(seg["start"], 0), int(seg["size"], 0)
            v = self.ivals.get(sid, [])
            covered = bytearray(n)
            groups: dict[tuple[int, int], list[str]] = defaultdict(list)
            for a, b, lid in v:
                groups[(a, b)].append(lid)
                covered[a - st:b - st] = b"\x01" * (b - a)
            keys = sorted(groups, key=lambda t: (t[0], -t[1]))
            for i, (a, b) in enumerate(keys):
                nxt = keys[i + 1] if i + 1 < len(keys) else None
                if nxt is not None and nxt[0] < b:
                    continue                            # it holds a smaller span
                lids = groups[(a, b)]
                toks = [first_token(self.text(lid)) for lid in lids]
                raw = self.read(a, b - a)
                if any(t in MNEMONICS for t in toks):
                    kind = "insn"
                elif any(t.startswith(".") for t in toks):
                    kind = "data"
                else:                                   # a .define, an unreadable file
                    kind = "insn" if raw and (b - a) in op_lengths(raw[0]) else "data"
                if kind == "data":
                    if sid in self.near_ids:
                        self.data.append((a, b))
                    continue
                if not raw or (b - a) not in op_lengths(raw[0]):
                    self.undecodable.append((a, lids[0]))
                    continue
                self.insns[a] = Insn(a, b - a, raw[0], raw[1:], sid in self.far_ids, lids, sid)
            gap = n - sum(covered)
            if gap and sid in self.code_ids:
                first = covered.index(0)
                self.uncovered[seg["name"]] = (gap, st + first, n)
        self.data.sort()
        self._data_starts = [a for a, _ in self.data]

    def in_rom0_data(self, addr: int) -> bool:
        i = bisect.bisect_right(self._data_starts, addr) - 1
        return i >= 0 and self.data[i][0] <= addr < self.data[i][1]

    def lines_at(self, addr: int) -> list[str]:
        """Every line whose span holds `addr`, innermost first."""
        sid, a = self.seg_of(addr)
        if sid not in self.ivals:
            return []
        v, starts = self.ivals[sid], self._starts[sid]
        i = bisect.bisect_right(starts, a)
        out = []
        for j in range(i - 1, -1, -1):
            s, e, lid = v[j]
            if s <= a < e:
                out.append((e - s, lid))
            if a - s > 0x4000:
                break
        return [lid for _, lid in sorted(out)]

    def site(self, addr: int) -> tuple[str, list[str]]:
        """(the place to name, every line an override may sit on)."""
        ls = self.lines_at(addr)
        if not ls:
            return f"${addr:06X}", []
        outer = next((l for l in ls if not self.is_macro_line(l)), ls[0])
        inner = ls[0]
        where = self.where(outer)
        if self.is_macro_line(inner) and inner != outer:
            where += f" (in a macro, {self.where(inner)})"
        return where, [outer, inner]

    def overridden(self, lids) -> tuple[bool, bool]:
        """(a reasoned override covers one of these lines, a bare override does)."""
        ok = bare = False
        for lid in lids:
            f, n, src = self.source(lid)
            window_ = src[max(0, n - 4):n]
            ok |= any(OVERRIDE.search(t) for t in window_)
            bare |= any(OVERRIDE_BARE.search(t) and not OVERRIDE.search(t) for t in window_)
        return ok, bare and not ok

    def where(self, lid) -> str:
        f, n, _ = self.source(lid)
        return f"{f}:{n}"

    def name(self, sym) -> str:
        sc = self.scopes.get(sym.get("scope", ""), {}).get("name", "")
        if sym["name"].startswith("@") and "parent" in sym:
            par = self.allsyms.get(sym["parent"])
            if par is not None:
                return f"{self.name(par)}{sym['name']}"
        return f"{sc}::{sym['name']}" if sc else f"::{sym['name']}"

    def label_at(self, addr: int) -> str:
        for s in self.syms:
            if int(s["val"], 0) == addr and not s["name"].startswith("@"):
                return self.name(s)
        return ""

    def region(self, sid) -> str:
        """The code a jsr / jmp may reach: one program bank's segments."""
        if self.segs[sid]["name"] == OPEN_SEG:
            return OPEN_SEG
        return "far" if sid in self.far_ids else "near" if sid in self.near_ids else str(sid)

    def insns_in_line(self, lid):
        for sp in self.line_spans(lid):
            if sp["seg"] not in self.rom_ids:
                continue
            a = self.addr(sp)
            for x in range(a, a + int(sp["size"], 0)):
                if x in self.insns:
                    yield self.insns[x]

    def code_refs(self):
        """(the label, its value, the lines that name it) for every label in a
        code segment — through an import (another object's export) too."""
        for s in self.syms:
            if s["seg"] in self.code_ids:
                yield s, s, (s.get("ref") or "").split("+")
        for s in self.allsyms.values():
            if s.get("type") == "imp" and s.get("exp") in self.allsyms:
                e = self.allsyms[s["exp"]]
                if e.get("seg") in self.code_ids:
                    yield s, e, (s.get("ref") or "").split("+")


# --------------------------------------------------------------------------
# the rules
# --------------------------------------------------------------------------
class Checker:
    def __init__(self, d: Dbg):
        self.d = d
        self.findings: list[tuple] = []     # (at, lids, where, problem, weak)
        self.far_lo = self.far_hi = 0
        for sid in d.far_ids:
            s = d.segs[sid]
            if s["name"] != FAR_SEG:
                continue
            self.far_lo = int(s["start"], 0)
            self.far_hi = self.far_lo + int(s["size"], 0)
        self.calls: dict[tuple[int, str], int] = {}      # (callee, kind) -> a call site
        self.reach: set[int] = set()

    def is_far(self, addr: int) -> bool:
        return self.far_lo <= addr < self.far_hi

    def in_code(self, addr: int, i: Insn) -> bool:
        """`addr` is in the code region `i` runs in (its program bank's segments)."""
        sid, a = self.d.seg_of(addr)
        return sid is not None and self.d.region(sid) == self.d.region(i.seg)

    def region_name(self, i: Insn) -> str:
        return self.d.seg_name(i.seg) if i.far else "ROM0" if i.seg in self.d.near_ids else \
            self.d.seg_name(i.seg)

    def flag(self, at, problem, lids=None, weak=False):
        """`weak`: the byte-only form of a rule; dropped where a reference
        names the same instruction's label."""
        if lids is None:
            where, lids = self.d.site(at)
        else:
            where = self.d.where(lids[0])
        self.findings.append((at, lids, where, problem, weak))

    # -- control flow ----------------------------------------------------
    def successors(self, i: Insn):
        """(fall-through and jump targets, call targets with their kind)."""
        bank = i.addr & 0xFF0000
        nxt = i.addr + i.size
        op = i.op
        if op in (RTS, RTL, RTI, STP, BRK, COP, JMP_IND, JMP_INDX, JML_IND):
            return [], []
        if op == JMP:
            return [bank | i.w16], []
        if op == JML:
            return [i.w24], []
        if op == BRA:
            return [(nxt + (i.arg[0] ^ 0x80) - 0x80) & 0xFFFFFF], []
        if op == BRL:
            return [bank | ((nxt + i.w16) & 0xFFFF)], []
        if op in BRANCHES:
            return [nxt, (nxt + (i.arg[0] ^ 0x80) - 0x80) & 0xFFFFFF], []
        if op == JSR:
            return [nxt], [(bank | i.w16, "jsr")]
        if op == JSL:
            return [nxt], [(i.w24, "jsl")]
        return [nxt], []

    def canon(self, addr: int) -> int:
        return addr if addr in self.d.insns else self.d.seg_of(addr)[1]

    def walk_reach(self, roots):
        todo = [self.canon(r) for r in roots]
        while todo:
            a = todo.pop()
            if a in self.reach or a not in self.d.insns:
                continue
            self.reach.add(a)
            flow, calls = self.successors(self.d.insns[a])
            todo += [self.canon(t) for t in flow]
            for t, kind in calls:
                t = self.canon(t)
                self.calls.setdefault((t, kind), a)
                todo.append(t)

    def reachability(self):
        """From every label a data table names; then, to a fixed point, every
        label a reachable line (or a line with no instruction: an equate, an
        .assert) names. Then by ROUTINE: a routine (a named label to the next)
        any instruction of which is reached is live whole, and walked from
        every instruction — so code behind an instruction encoded with `.byte`
        (scene_mgr's MVN) or entered at a computed offset (fgt_stream's MVN
        stubs, `adc #.loword(fgts_mvn_stubs)`) is not called dead.
        Over-approximating keeps DEAD honest: only a whole routine no flow
        reaches is exempt."""
        d = self.d
        rooted: set[str] = set()
        rooted_at: set[int] = set()        # a named label is live even if data comes first
        refs = [(s, e, [l for l in lids if l in d.lines]) for s, e, lids in d.code_refs()]
        heads = sorted({int(s["val"], 0) for s in d.syms
                        if s["seg"] in d.rom_ids and not s["name"].startswith("@")})
        head_of = {a: heads[bisect.bisect_right(heads, a) - 1] if heads and heads[0] <= a else None
                   for a in d.insns}
        while True:
            roots = []
            for s, e, lids in refs:
                if e["id"] in rooted:
                    continue
                for lid in lids:
                    spans = d.line_spans(lid)
                    insns = list(d.insns_in_line(lid))
                    if not spans or any(i.addr in self.reach for i in insns) or not insns:
                        rooted.add(e["id"])
                        rooted_at.add(int(e["val"], 0))
                        roots.append(int(e["val"], 0))
                        break
            live = {head_of[a] for a in self.reach} | rooted_at
            roots += [a for a, h in head_of.items() if h in live and a not in self.reach]
            if not roots:
                return
            self.walk_reach(roots)

    def check_flow(self):
        d = self.d
        for a, i in d.insns.items():
            op = i.op
            bank = a & 0xFF0000
            if op in (JSR, JMP):
                t = self.canon(bank | i.w16)
                if not self.in_code(t, i):
                    other = d.label_at((0x800000 if i.far else 0xFE0000) | i.w16) or \
                        d.label_at(i.w16 | 0x800000) or f"${i.w16:04X}"
                    self.flag(a, f"`{op_name(op)}` ${i.w16:04X} leaves "
                                 f"{self.region_name(i)} (${a:06X} -> ${t:06X}; "
                                 f"meant {other}?): cross the bank line with jsl through a "
                                 f"`jsr x / rtl` thunk")
                elif t not in d.insns:
                    self.flag(a, f"`{op_name(op)}` to ${t:06X}, which is not an instruction "
                                 f"(a label in the other bank at the same offset?)")
            elif op in (JSR_INDX, JMP_INDX):
                if not self.in_code(bank | i.w16, i):
                    self.flag(a, f"`{op_name(op)} (${i.w16:04X}, x)` reads its table from "
                                 f"${bank | i.w16:06X}, outside {self.region_name(i)}")
            elif op == JMP_IND and i.far:
                self.flag(a, "`jmp ($xxxx)` in FARCODE reads a bank-0 pointer and jumps "
                             "within $FE: say why that pointer holds a far address")
            elif op in (JSL, JML):
                t = self.canon(i.w24)
                if t not in d.insns:
                    self.flag(a, f"`{op_name(op)}` to ${i.w24:06X}, which is not an "
                                 f"instruction")
            elif op in ABS_DATA and i.far and i.w16 >= 0x8000:
                if not d.in_rom0_data(0x800000 | i.w16):
                    far = d.label_at(0xFE0000 | i.w16)
                    self.flag(a, f"DB-relative `{first_token(d.text(i.lids[0])) or op_name(op)}` "
                                 f"${i.w16:04X} reads ${0x800000 | i.w16:06X} (DB = 0), which "
                                 f"is no table in ROM0"
                                 + (f" — the far label {far} is at ${0xFE0000 | i.w16:06X}: use "
                                    f"`f:` or keep the label in CODE" if far else ""),
                              weak=True)

    def check_returns(self):
        """A routine entered by jsl returns by rtl; one entered by jsr by rts."""
        d = self.d
        seen: set[tuple[int, str]] = set()
        reported: set[int] = set()
        for (entry, kind), caller in sorted(self.calls.items()):
            if entry not in d.insns:
                continue
            todo = [entry]
            while todo:
                a = todo.pop()
                if (a, kind) in seen or a not in d.insns:
                    continue
                seen.add((a, kind))
                i = d.insns[a]
                bad = (i.op == RTS and kind == "jsl") or (i.op == RTL and kind == "jsr")
                if bad and a not in reported:
                    reported.add(a)
                    cwhere, clids = d.site(caller)
                    rwhere, rlids = d.site(a)
                    self.flag(a, f"`{op_name(i.op)}` ends a routine entered by "
                                 f"`{kind}` (${entry:06X} {d.label_at(entry)}, from {cwhere}): "
                                 + ("a far body returns with rtl; a jsl into $80 goes through "
                                    "a `jsr x / rtl` thunk" if kind == "jsl" else
                                    "a routine called by jsr returns with rts"),
                              lids=rlids + clids)
                flow, _calls = self.successors(i)
                todo += [self.canon(t) for t in flow]

    def check_refs(self):
        """Intent the bytes cannot show: which label an operand or a pointer means."""
        d = self.d
        for s, e, lids in d.code_refs():
            val = int(e["val"], 0)
            lo = val & 0xFFFF
            sym_far = e["seg"] in d.far_ids
            sname = d.name(e)
            for lid in lids:
                if lid not in d.lines:
                    continue
                for sp in d.line_spans(lid):
                    if sp["seg"] in d.rom_ids and not self._is_data_span(sp):
                        for i in self._insns_in_span(sp):
                            self._ref_insn(i, lid, sname, val, lo, sym_far)
                    elif "ooffs" in d.segs[sp["seg"]]:
                        self._ref_data(sp, lid, sname, val, lo, sym_far)

    def _is_data_span(self, sp) -> bool:
        a = self.d.addr(sp)
        return not any(x in self.d.insns for x in range(a, a + int(sp["size"], 0)))

    def _insns_in_span(self, sp):
        a = self.d.addr(sp)
        for x in range(a, a + int(sp["size"], 0)):
            if x in self.d.insns:
                yield self.d.insns[x]

    def _ref_insn(self, i: Insn, lid, sname, val, lo, sym_far):
        op = i.op
        if i.size != 3:
            return
        w = i.w16
        if op in (JSR, JMP, JSR_INDX, JMP_INDX):
            if w == lo and window(val >> 16) != window(i.addr >> 16):
                self.flag(i.addr, f"`{op_name(op)}` to {sname} crosses the bank line "
                                  f"(${i.addr:06X} -> ${val:06X}): use jsl through a "
                                  f"`jsr x / rtl` thunk")
            return
        if not sym_far:
            return
        if op in ABS_DATA and lo - 8 <= w <= lo + 0x100:
            self.flag(i.addr, f"DB-relative `{first_token(self.d.text(i.lids[0]))}` of far label "
                              f"{sname}: DB is 0, so this reads window 0 at ${w:04X}; use "
                              f"`f:` or keep the label in CODE")
        elif (op in IMM_MX or op == PEA) and lo - 8 <= w <= lo + 8:
            self.flag(i.addr, f"a 16-bit pointer to far label {sname}: its users read with "
                              f"DB = 0 / jump with PB = $80")

    def _ref_data(self, sp, lid, sname, val, lo, sym_far):
        d = self.d
        a = d.addr(sp)
        raw = d.read(a, int(sp["size"], 0))
        if not raw:
            return
        near = [(val + k) & 0xFFFFFF for k in range(-2, 3)]
        if any(v.to_bytes(3, "little") in raw for v in near):
            return                                      # a long pointer: fine
        table_far = sp["seg"] in d.far_ids
        if any((v & 0xFFFF).to_bytes(2, "little") in raw for v in near):
            if window(a >> 16) != window(val >> 16) and (sym_far or table_far):
                self.flag(None, f"a 16-bit pointer (`{first_token(d.text(lid))}`) to "
                                f"{sname} in the other code bank", lids=[lid])
            return
        if sym_far and (val >> 16) not in raw:
            self.flag(None, f"a split byte table (`{first_token(d.text(lid))}`) of a far "
                            f"label's address, {sname}: a 16-bit address of far code "
                            f"jumps with PB = $80", lids=[lid])

    # -- the verdict -----------------------------------------------------
    def run(self):
        d = self.d
        errors, dead, bare = [], [], []
        for name, (gap, first, n) in sorted(d.uncovered.items()):
            errors.append(f"{name}: {gap} of {n} B have no line info (from ${first:06X}) — an "
                          f"object assembled without -g; its instructions are invisible to "
                          f"this checker")
        for a, lid in d.undecodable:
            errors.append(f"{d.where(lid)}: the span at ${a:06X} does not decode as one "
                          f"instruction")
        if not d.far_ids:
            return sorted(set(errors)), dead, bare
        self.reachability()
        self.check_flow()
        self.check_returns()
        self.check_refs()
        strong = {f[0] for f in self.findings if not f[4] and f[0] is not None}
        for at, lids, where, problem, weak in self.findings:
            if weak and at in strong:
                continue
            ok, bare_ok = d.overridden(lids)
            if ok:
                continue
            if bare_ok:
                bare.append(f"{where}: FAR-LINT override without a reason (it does not "
                            f"cover: {problem})")
            elif at is not None and at not in self.reach:
                dead.append(f"{where}: {problem}")
            else:
                errors.append(f"{where}: {problem}")
        return sorted(set(errors)), sorted(set(dead)), sorted(set(bare))

    def summary(self) -> str:
        d = self.d
        far = sum(1 for i in d.insns.values() if i.far)
        near = sum(1 for i in d.insns.values() if i.seg in d.near_ids)
        other = len(d.insns) - far - near
        jsl = sum(1 for (_t, k) in self.calls if k == "jsl")
        return (f"decoded {near} near / {far} far"
                f"{f' / {other} other' if other else ''} instructions from the image, "
                f"{len(self.reach)} reachable; {jsl} jsl entries checked for rtl")


def far_findings(d: Dbg) -> tuple[list[str], list[str], list[str]]:
    return Checker(d).run()


def same_code(d: Dbg, other: Path) -> tuple[bool, str]:
    """The code segments' bytes of `other` (another link of the same code
    objects) against the checked image."""
    img = other.read_bytes()
    total = 0
    for sid in sorted(d.code_ids):
        s = d.segs[sid]
        off, n = int(s["ooffs"]), int(s["size"], 0)
        if img[off:off + n] != d.image[off:off + n]:
            return False, f"{s['name']} differs"
        total += n
    return True, f"{total} B of code identical"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--map", type=Path, default=ROOT / "build/fgt/forge_gt.map")
    ap.add_argument("--dbg", type=Path, default=ROOT / "build/fgt/forge_gt.dbg")
    ap.add_argument("--rom", type=Path, default=None,
                    help="the image (default: the output file the debug info names)")
    ap.add_argument("--cfg", type=Path, default=ROOT / "vendor/rom/exhirom_6m.cfg")
    ap.add_argument("--margin", type=int, default=512)
    ap.add_argument("--label", default="", help="a name for this build in the output")
    ap.add_argument("--also", type=Path, action="append", default=[],
                    help="another link of the same code objects: its code banks must match")
    a = ap.parse_args(argv)
    tag = f"rom0-check{f' [{a.label}]' if a.label else ''}"

    size, in_rom0, far_size = rom0_segments(a.cfg)
    sizes = map_segment_sizes(a.map)
    used = sum(sizes.get(s, 0) for s in in_rom0)
    free = size - used
    detail = ", ".join(f"{s} {sizes.get(s, 0)}" for s in in_rom0)
    print(f"{tag}: ROM0 {used} of {size} B used ({detail}); {free} B free, margin {a.margin}")
    far_used = sizes.get(FAR_SEG, 0)
    if OPEN_SEG in sizes:
        print(f"{tag}: {OPEN_SEG} {sizes[OPEN_SEG]} of 32768 B used; {32768 - sizes[OPEN_SEG]} B free")
    if far_size:
        print(f"{tag}: {FAR_SEG} {far_used} of {far_size} B used; {far_size - far_used} B free")
    rc = 0
    if free < a.margin:
        print(f"{tag}: FAIL — {free} B free in ROM0, under the {a.margin} B margin. Move "
              f"cold code to {FAR_SEG} (docs/fgt/design.md section 3) rather than lowering "
              f"the margin.")
        rc = 1

    d = Dbg(load_dbg(a.dbg), a.rom)
    c = Checker(d)
    errors, dead, bare = c.run()
    print(f"{tag}: {c.summary()}")
    for e in errors:
        print(f"  FAR  {e}")
    for e in dead:
        print(f"  DEAD {e}  (unreachable: reported, not failed)")
    for e in bare:
        print(f"  BARE {e}")
    for other in a.also:
        same, why = same_code(d, other)
        print(f"{tag}: {other.name}: {why}")
        if not same:
            print(f"{tag}: FAIL — {other.name} links other code than the checked build; "
                  f"give it its own debug file and check it")
            rc = 1
    if errors or bare:
        print(f"{tag}: FAIL — {len(errors)} far-bank finding(s), {len(bare)} bare override(s)")
        rc = 1
    elif rc == 0:
        print(f"{tag}: ok ({len(dead)} unreachable site(s) noted)")
    return rc


if __name__ == "__main__":
    sys.exit(main())
