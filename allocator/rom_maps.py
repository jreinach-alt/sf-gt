#!/usr/bin/env python3
"""rom_maps.py — where an allocator ROM window lives on the cartridge.

The allocator packs ROM claims into 32 KB WINDOWS and names each by its index.
A ROM MAP says, for every window index, the CPU bank and address the program
reads it at and the file offset it occupies in the image. Two maps exist:

  lorom        (the default; every rail but forge_gt) — window n is bank n,
               $8000-$FFFF, file offset n * $8000. Unbounded: the linker config
               owns the cartridge size. Byte-for-byte what the allocator did
               before this module existed.

  exhirom_6m   forge_gt — a 6 MB ExHiROM image (map mode $35). 192 windows in
               four LANES. Inside one lane, consecutive windows sit in
               consecutive banks at the same address, which is the one promise
               a bank-tiled blob's readers depend on (chunk i at bank T0 + i,
               one window base for all chunks); a tiled run never crosses a lane.

                 lane  windows   CPU                    file
                 U0    0..63     $80+w:8000-$FFFF       (2w+1) * $8000
                 L0    64..127   $C0+(w-64):0000-$7FFF  2(w-64) * $8000
                 U1    128..159  $00+(w-128):8000-$FFFF $400000 + (w-128) * $10000 + $8000
                 L1    160..191  $40+(w-160):0000-$7FFF $400000 + (w-160) * $10000

               The upper-half lanes are addressed in the banks whose
               $0000-$7FFF is the system area ($80-$BF, $00-$3F), so a window
               there reads exactly like a LoROM data bank (work RAM and I/O
               under DB, ROM at $8000+). The lower-half lanes only exist in
               $C0-$FF / $40-$7D, banks that are ROM from $0000. U0/L0 are the
               first 4 MB (FastROM banks), U1/L1 the extra 2 MB (slow banks).

               Linker-owned windows: 0 = ROM0 ($80:8000, CODE + RODATA +
               HEADER + VECTORS, file $8000); 62 = FARCODE ($FE:8000, file
               $3E8000); 128 = the ROM0 MIRROR (file $408000, which the CPU
               reads at $00:8000-$FFFF: the vectors, the header the emulator
               and the FXPak detect at $40FFC0, and every DB = 0 read of a ROM0
               label — tools/fgt/exhirom_post.py copies ROM0 there after the
               link). The audio export (TAD, HIROM mapping) is one 64 KB
               segment at $C1:0000: windows 65 (lower) and 1 (upper), which
               the tad claims pin.

`python3 allocator/rom_maps.py cfg exhirom_6m` prints the ld65 config; the
committed vendor/rom/exhirom_6m.cfg is that output (tests/test_fgt_exhirom.py
holds the two equal), so a change to the map is made here and regenerated.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field

WINDOW = 0x8000


@dataclass(frozen=True)
class RomWindow:
    index: int
    bank: int           # the CPU bank claims in this window are addressed at
    addr: int           # the CPU address of the window's first byte
    file: int           # the image offset of the window's first byte
    lane: str


@dataclass(frozen=True)
class RomMap:
    name: str
    count: int | None                  # None = unbounded (lorom)
    reserved: dict = field(default_factory=dict)     # window -> linker owner
    sram_bank: int = 0x70
    sram_addr: int = 0x0000
    sram_bytes: int | None = None      # None = the substrate's cap
    image_bytes: int | None = None
    map_mode: int = 0x30
    rom_size_byte: int | None = None
    header_file: int = 0x7FC0

    @property
    def finite(self) -> bool:
        return self.count is not None

    def window(self, w: int) -> RomWindow:
        if w < 0 or (self.count is not None and w >= self.count):
            raise IndexError(f"{self.name}: no ROM window {w}")
        if self.name == "lorom":
            return RomWindow(w, w, 0x8000, w * WINDOW, "lorom")
        return _exhirom_window(w)

    def lane(self, w: int) -> str:
        return self.window(w).lane

    def windows(self):
        return [self.window(w) for w in range(self.count)]


def _exhirom_window(w: int) -> RomWindow:
    if w < 64:
        return RomWindow(w, 0x80 + w, 0x8000, (2 * w + 1) * WINDOW, "U0")
    if w < 128:
        j = w - 64
        return RomWindow(w, 0xC0 + j, 0x0000, 2 * j * WINDOW, "L0")
    if w < 160:
        j = w - 128
        return RomWindow(w, 0x00 + j, 0x8000, 0x400000 + j * 0x10000 + WINDOW, "U1")
    if w < 192:
        j = w - 160
        return RomWindow(w, 0x40 + j, 0x0000, 0x400000 + j * 0x10000, "L1")
    raise IndexError(w)


LOROM = RomMap("lorom", None)

# the ExHiROM image's fixed facts, beside the map that implies them
EXHIROM_ROM0 = 0          # window of the code bank
EXHIROM_FAR = 62          # window of FARCODE ($FE:8000)
EXHIROM_MIRROR = 128      # window the ROM0 copy fills ($00:8000)
EXHIROM_AUDIO = (65, 1)   # the TAD export's 64 KB bank $C1: lower, upper
EXHIROM_6M = RomMap(
    "exhirom_6m", 192,
    reserved={EXHIROM_ROM0: "ROM0 (CODE, RODATA, HEADER, VECTORS)",
              EXHIROM_FAR: "FARCODE",
              EXHIROM_MIRROR: "the ROM0 mirror (bank $00)"},
    # SRAM: $A0-$BF:6000-$7FFF is where both the FXPak (A21 = 1, A22 = 0,
    # $6000-$7FFF) and Mesen2 (ExHiROM: $80-$BF:6000-$7FFF) decode it; an
    # 8 KB window per bank
    sram_bank=0xA0, sram_addr=0x6000, sram_bytes=0x2000,
    image_bytes=6 * 1024 * 1024, map_mode=0x35, rom_size_byte=0x0D,
    header_file=0x40FFC0)

MAPS = {m.name: m for m in (LOROM, EXHIROM_6M)}


def get(name: str | None) -> RomMap:
    if name is None:
        return LOROM
    try:
        return MAPS[name]
    except KeyError:
        raise ValueError(f"unknown rom_map {name!r} (maps: {sorted(MAPS)})") from None


# ---------------------------------------------------------------------------
# the ld65 config, generated
# ---------------------------------------------------------------------------
def exhirom_cfg(m: RomMap = EXHIROM_6M) -> str:
    lo_audio, hi_audio = EXHIROM_AUDIO
    audio = m.window(lo_audio)
    assert m.window(hi_audio).file == audio.file + WINDOW and \
        m.window(hi_audio).bank & 0x3F == audio.bank & 0x3F, "the audio windows are not one bank"
    head = f"""\
# superforge — forge_gt's 6 MB ExHiROM image (map mode $35, FastROM).
#
# GENERATED by `python3 allocator/rom_maps.py cfg {m.name}` — do not edit;
# change allocator/rom_maps.py and regenerate (tests/test_fgt_exhirom.py holds
# this file equal to the generator's output). docs/fgt/design.md section 3.1
# has the map. The MEMORY areas are listed in FILE order, which is the order
# ld65 writes them: the first 4 MB interleave the lower and upper halves of
# banks $C0-$FF, the last 2 MB those of banks $40-$5F.
#
# Window w (the allocator's index) holds segment BANK<w>. ROM0 is the code
# bank at $80:8000 (file $8000); FARCODE the second code bank at $FE:8000
# (file $3E8000); ROMMIRROR (file $408000, CPU $00:8000) is filled after the
# link with a copy of ROM0's 32 KB by tools/fgt/exhirom_post.py, so the
# vectors, the header at $40FFC0 and every DB = 0 read of a ROM0 label see
# ROM0, as they did through LoROM's $00/$80 mirror. AUDIO is the TAD export's
# one 64 KB HiROM bank, $C1:0000 (windows {lo_audio} and {hi_audio}).
MEMORY {{
    ZP:     start = $00,      size = $0100, type = rw, define = yes;
    RAM:    start = $0100,    size = $1F00, type = rw, define = yes;
    TADZP:  start = $F0,      size = $0002, type = rw, define = yes;
    TADBSS: start = $1F00,    size = $0010, type = rw, define = yes;
"""
    areas, segs = [], []
    for w in sorted(m.windows(), key=lambda x: x.file):
        i = w.index
        cpu = (w.bank << 16) | w.addr
        if i == EXHIROM_ROM0:
            areas += [f"    ROM0:      start = ${cpu:06X},  size = $7FC0, type = ro, file = %O, fill = yes, fillval = $00;",
                      "    ROMH:      start = $00FFC0,  size = $0020, type = ro, file = %O, fill = yes;",
                      "    ROMV:      start = $00FFE0,  size = $0020, type = ro, file = %O, fill = yes;"]
        elif i == EXHIROM_FAR:
            areas.append(f"    ROMFAR:    start = $FE8000,  size = $8000, type = ro, file = %O, fill = yes, fillval = $00;")
        elif i == EXHIROM_MIRROR:
            areas.append(f"    ROMMIRROR: start = ${(0x40 << 16) | 0x8000:06X},  size = $8000, type = ro, file = %O, fill = yes, fillval = $00;")
        elif i == hi_audio:
            continue
        elif i == lo_audio:
            areas.append(f"    AUDIO:     start = ${cpu:06X},  size = $10000, type = ro, file = %O, fill = yes, fillval = $00;")
        else:
            areas.append(f"    {f'ROM{i}:':11}start = ${cpu:06X},  size = $8000, type = ro, file = %O, fill = yes, fillval = $00;")
            segs.append(f"    {f'BANK{i}:':11} load = {f'ROM{i},':7} type = ro,  optional = yes;")
    segs.sort(key=lambda s: int(s.split("BANK")[1].split(":")[0]))
    far_cpu = m.window(EXHIROM_FAR)
    assert far_cpu.file == ((0xFE - 0xC0) << 16) + 0x8000
    body = "\n".join(areas)
    seg_head = """\
}
SEGMENTS {
    ZEROPAGE:   load = TADZP,  type = zp,  optional = yes;
    BSS:        load = TADBSS, type = bss, optional = yes;
    CODE:       load = ROM0,   type = ro,  define = yes;
    RODATA:     load = ROM0,   type = ro;
    HEADER:     load = ROMH,   type = ro;
    VECTORS:    load = ROMV,   type = ro;
    AUDIO_DATA0: load = AUDIO, type = ro,  optional = yes;
    FARCODE:    load = ROMFAR, type = ro,  optional = yes;
"""
    tail = f"""\
}}

# The image's declarations, DECIDED here (docs/94 R0): vendor/rom/header.inc
# imports the size byte, game/forge_gt/main.asm the map mode, and
# tools/fix_checksum.py refuses an image whose header does not match its
# length and layout. $FFD7 = $0D: 2^13 KB, the power of two the 6 MB image
# rounds up to (fullsnes: the size byte is rounded up).
SYMBOLS {{
    SF_LD_ROM_SIZE: type = export, value = ${m.rom_size_byte:02X};   # 6 MB, declared as 8 MB
    SF_LD_MAP_MODE: type = export, value = ${m.map_mode:02X};   # ExHiROM + FastROM
}}
"""
    return head + body + "\n" + seg_head + "\n".join(segs) + "\n" + tail


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == "cfg" and argv[1] == "exhirom_6m":
        sys.stdout.write(exhirom_cfg())
        return 0
    if len(argv) == 2 and argv[0] == "table":
        m = get(argv[1])
        for w in m.windows():
            own = m.reserved.get(w.index, "")
            print(f"window {w.index:3d}  {w.lane}  ${w.bank:02X}:{w.addr:04X}  file ${w.file:06X}  {own}")
        return 0
    print("usage: rom_maps.py cfg exhirom_6m | rom_maps.py table exhirom_6m", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
