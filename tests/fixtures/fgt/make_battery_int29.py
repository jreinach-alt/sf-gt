#!/usr/bin/env python3
"""make_battery_int29.py — how tests/fixtures/fgt/battery_int29.srm was made.

    python3 tests/fixtures/fgt/make_battery_int29.py INT29_ROM INT29_SYMBOL_MAP [OUT.srm]

A battery written by the int29 ROM (v0.13.0, md5 86cff7d6...: the last build
before the new tracks) with something in every place the new tracks' battery
migration reads (tests/test_fgt_newtracks.py, docs/fgt/newtracks_spec.md D6):

  * two careers (slots 0 and 2), each with first-visit bests (SV_PB) and a
    revisit-bests block holding a lap on every layout 6..11;
  * the per-level course records ('L', version 1) with a PLAYER's record on
    layouts 2, 6, 8 and 11 at NORMAL, 6 and 9 at HARD and 10 at MAX 2X —
    every other record the int29 seeds.

The ROM itself writes the battery: the records and bests are put in its work
RAM (as a race's end would leave them) and its own SAVE stamps the magic
words and checksums. Needs the int29 image and the symbol map of its build
(build/fgt/symbol_map.json of a tree at 2b5b650f); the fixture and
battery_int29.json (what was put where) are checked in, this is the record.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "vendor"))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
from machine import Machine, MemoryType  # noqa: E402
import play  # noqa: E402

W, SR = MemoryType.SnesWorkRam, MemoryType.SnesSaveRam
INT29_MD5 = "86cff7d62b807dbcc8a528c82e1746b8"
SV_PB = 54
# (level, layout): (ticks, initials) — quicker than any int29 seed
RECORDS = {(0, 2): (1502, "NTK"), (0, 6): (1506, "NTK"), (0, 8): (1508, "NTK"), (0, 11): (1511, "NTK"),
           (1, 6): (1606, "QQQ"), (1, 9): (1609, "QQQ"), (3, 10): (1710, "NTK")}
CAREERS = {0: dict(name="NTK", pb=(3001, 3002, 0, 3004, 0, 3006), rv=(2106, 2107, 2108, 2109, 2110, 2111)),
           2: dict(name="QQQ", pb=(0, 4002, 4003, 0, 0, 0), rv=(2206, 0, 2208, 0, 2210, 2211))}


def main() -> int:
    rom, smap = Path(sys.argv[1]), Path(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).with_name("battery_int29.srm")
    assert hashlib.md5(rom.read_bytes()).hexdigest() == INT29_MD5, "not the int29 image"
    with Machine(str(rom)) as m:
        size = m.get_memory_size(SR)
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(size)))   # a virgin battery
        g = play.Career(m)
        g.map = json.loads(smap.read_text())
        at = lambda n, sc=None: g.sym(n, sc)["start"]                            # noqa: E731
        first = True
        for slot, c in CAREERS.items():
            if first:
                g.boot_to_home(slot=slot, name=c["name"])
            else:
                # HOME -> the title -> DRIVERS -> the other slot (a new career)
                m.advance(2, pad1={"b": True})
                m.advance(90)
                assert g.g8("US_PAGE") == play.MP_FILE, "B on HOME did not go back to DRIVERS"
                for _ in range(slot):                      # the cursor is on the slot left
                    g.tap("down")
                g.tap("a", settle=20)
                assert g.g8("US_PAGE") == play.MP_NAME
                for i, ch in enumerate(c["name"]):
                    steps = (ord(ch) - ord("A")) % 26
                    for _ in range(steps if steps <= 13 else 26 - steps):
                        g.tap("up" if steps <= 13 else "down", settle=4)
                    if i < 2:
                        g.tap("right", settle=6)
                g.tap("start", settle=20)
                assert g.g8("US_PAGE") == play.MP_HOME
            first = False
            sav = bytearray(g.sav())
            sav[SV_PB:SV_PB + 12] = struct.pack("<6H", *c["pb"])
            m.write_bytes(W, at("US_SAV"), bytes(sav))
            m.write_bytes(W, at("US_RVPB") + 4, struct.pack("<6H", *c["rv"]))
            rec = at("US_REC")
            for (lv, lay), (ticks, who) in RECORDS.items():
                if who != c["name"]:
                    continue
                m.write_bytes(W, rec + 4 + lv * 72 + lay * 6, struct.pack("<H", ticks) + who.encode() + b"\0")
            m.write_bytes(W, at("US_REC_DIRTY"), b"\x01")
            g.home_pick(5)                                  # SAVE: the ROM stamps and writes
            m.advance(60)
        data = m.read_bytes(SR, 0, size)
    out.write_bytes(data)
    out.with_suffix(".json").write_text(json.dumps(
        dict(rom_md5=INT29_MD5, records={f"{lv},{lay}": v for (lv, lay), v in RECORDS.items()},
             careers={str(k): v for k, v in CAREERS.items()}), indent=1) + "\n")
    print(f"{out}: {len(data)} B, md5 {hashlib.md5(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
