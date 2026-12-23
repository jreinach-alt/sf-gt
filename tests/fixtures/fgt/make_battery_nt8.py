#!/usr/bin/env python3
"""make_battery_nt8.py — how tests/fixtures/fgt/battery_nt8.srm was made.

    python3 tests/fixtures/fgt/make_battery_nt8.py NT8_ROM NT8_SYMBOL_MAP [OUT.srm]

An int29 (v0.13.0) career MIGRATED AND PLAYED ON by a build whose migration
left the old circuits' best places in the career (the released v0.14.0
image, nt8, md5 5dd1abb5...):

  * it powers on battery_int29.srm with a best place on all twelve events in
    career 0 (OLD_BEST; the block restamped) and opens that career;
  * PRO TROPHY 1 (RUNWAY 27, layout 6: a new circuit) is RACED to the flag,
    the car driven by tools/fgt/field_sweep.py's driver, and RESULTS banks the
    place and the best lap and saves: a real place, better than the old one;
  * a best lap is put on MAPLE KNOT (layout 8, PRO TROPHY 3) in work RAM and
    saved from HOME: what a race there that did not beat the old place leaves
    (the place and the lap cannot then be told from an honest pair).

So the career's places on events 7, 9 and 10 are certainly the old circuits'
(no lap on layouts 10, 9, 7), event 6's is real, event 8's cannot be known.
battery_nt8.json records it. Needs the build's assets (make forge_gt).
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in ("vendor", "tools/fgt", "tests"):
    sys.path.insert(0, str(ROOT / p))
from machine import Machine, MemoryType  # noqa: E402
import play  # noqa: E402
import field_sweep as FS  # noqa: E402
import builds as B  # noqa: E402

W, SR = MemoryType.SnesWorkRam, MemoryType.SnesSaveRam
NT8_MD5 = "5dd1abb51cd078ca8510eac52fef1b66"
OLD_BEST = (1, 2, 3, 1, 2, 3, 6, 1, 1, 2, 3, 4)
SV_BEST, SV_SIZE, RV_PB = 36, 72, 4
AEGIR = 7
MAPLE_LAP = 2408


def main() -> int:
    rom, smap = Path(sys.argv[1]), Path(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).with_name("battery_nt8.srm")
    assert hashlib.md5(rom.read_bytes()).hexdigest() == NT8_MD5, "not the nt8 image"
    bat = bytearray(Path(__file__).with_name("battery_int29.srm").read_bytes())
    bat[SV_BEST:SV_BEST + 12] = bytes(OLD_BEST)                 # career 0 is the battery's first bytes
    magic, = struct.unpack_from("<H", bat, 0)
    struct.pack_into("<H", bat, 2, (magic + sum(struct.unpack_from("<34H", bat, 4))) & 0xFFFF)
    with Machine(str(rom)) as m:
        m.write_bytes(SR, 0, bytes(bat))
        g = play.Career(m)
        g.map = json.loads(smap.read_text())
        g.boot_to_home(slot=0)
        assert tuple(g.sav()[SV_BEST:SV_BEST + 12]) == OLD_BEST
        g.poke_career(credits=500000, model=AEGIR, parts=sum(1 << p for p in B.ceiling(AEGIR)), prog=11)
        g.enter_event(6)
        assert g.g8("US_TRACK") == 6
        path = g.load_path(6)
        state = {"side": 0, "hold": 0, "flip": 0, "driver": "late"}
        for f in range(40000):
            if g.scene() != 2:
                break
            pad = FS.pad_for(g, g.cars(), path, state)[0] if g.race("US_PHASE") == 1 else {}
            m.advance(1, pad1=pad)
            if f % 2000 == 0:
                print(f, g.cars()[0]["LAP"], flush=True)
        g.wait_scene(1, max_frames=1500, settle=60)
        m.advance(60)
        place = g.sav()[53]                                     # SV_LAST: the race just run
        lap, = struct.unpack("<H", m.read_bytes(W, g.sym("US_RVPB")["start"] + RV_PB, 2))
        assert place < OLD_BEST[6] and lap, (place, lap)
        assert g.sav()[SV_BEST + 6] == place
        m.write_bytes(W, g.sym("US_RVPB")["start"] + RV_PB + 2 * 2, struct.pack("<H", MAPLE_LAP))
        for _ in range(4):                                      # RESULTS / EVENTS -> HOME
            if g.g8("US_PAGE") == play.MP_HOME:
                break
            g.tap("b" if g.g8("US_PAGE") != 5 else "a", settle=70)
        assert g.g8("US_PAGE") == play.MP_HOME, g.g8("US_PAGE")
        g.home_pick(5)                                          # SAVE
        m.advance(60)
        data = m.read_bytes(SR, 0, m.get_memory_size(SR))
    best, rv = list(data[SV_BEST:SV_BEST + 12]), g.sym("ES_S_FGT_RVPB_RAM")["start"]
    laps = list(struct.unpack_from("<6H", data, rv + RV_PB))
    assert laps[0] == lap and laps[2] == MAPLE_LAP, laps
    out.write_bytes(data)
    out.with_suffix(".json").write_text(json.dumps(
        dict(rom_md5=NT8_MD5, old_best=OLD_BEST, best=best, laps=laps, raced={"event": 6, "place": place, "lap": lap}), indent=1) + "\n")
    print(f"{out}: {len(data)} B, best {best}, laps {laps}, md5 {hashlib.md5(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
