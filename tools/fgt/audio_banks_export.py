#!/usr/bin/env python3
"""The linked export of SUPERFORGE GT's audio banks (tools/fgt/audio_banks.py).

    python3 tools/fgt/audio_banks.py export            # -> assets/fgt_audio/banks_export/
    python3 tools/fgt/audio_banks.py export --silent --out build/fgt_silent_banks

Writes `tad_audio_banks.asm` (LoadAudioData, the tables' labels, the
`.incbin`s) and one `.bin` per ROM region, assembled as its own ca65 unit
like tad-compiler's own export.

What the audio CPU is sent is exactly what tad-compiler made: each bank's
common audio data and each song's data (`tad-compiler common` / `song` on the
bank's project). Only how the bytes sit in ROM differs: an item is a list of
CHUNKS, and a chunk may point at bytes another item already put in ROM (the
same sample in two banks is stored once). The CPU-side loader walks the list
(vendor/tad/tad-audio.s, TAD_SUPERFORGE_CHUNKS). The build re-reads every item
from the region images through its chunk list and compares it with the
compiler's bytes, and checks the loader's two rules at every chunk seam:
every chunk but an item's last is an even number of bytes, and two
consecutive words never carry the same spinlock value.

ROM: the regions are whole windows the allocator gives to this export
(engine/features/tad_rom + fgt_tad_rom): windows 1-2 ($01:8000-$02:FFFF, the
export's old home), 121-124 ($BA:8000-$BD:FFFF), 190 + 126 ($FF:0000-$FFFF,
the last 256 bytes left empty) and 188 ($FD:0000). (Window 189, $FE:0000,
was the last region until the new tracks took it — never filled — for the
third sky CHR window: engine/features/fgt_tracks fgt_sky_chr2.)
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile

import audio_banks as AB

OUT = os.path.join(AB.AUDIO, "banks_export")
CODE_AREA = 0x100          # LoadAudioData's room at $01:8000
TABLE_HEAD = 0x1000        # the tables' room after it (the loader follows)
MINMATCH = 64              # the shortest run worth a chunk of its own
KEY = 32                   # bytes hashed to find a run
LOROM = "lorom"            # bank-crossing: bank + 1, $8000
FLAT = "flat"              # one 64 KB bank addressed from $0000 (no crossing)


class Region:
    def __init__(self, name, segments, bank, addr, size, kind):
        self.name, self.segments, self.bank, self.addr = name, segments, bank, addr
        self.size, self.kind = size, kind
        self.data = bytearray()

    def cpu(self, off):
        """(bank, address) of byte `off` of the region."""
        if self.kind == LOROM:
            o = (self.addr - 0x8000) + off
            return self.bank + o // 0x8000, 0x8000 + o % 0x8000
        return self.bank, self.addr + off

    def free(self):
        return self.size - len(self.data)


def regions():
    return [
        # the code area first: LoadAudioData at $01:8000
        Region("a", [("AUDIO_DATA0", 0x8000 - CODE_AREA), ("AUDIO_DATA1", 0x8000)],
               0x01, 0x8000 + CODE_AREA, 0x10000 - CODE_AREA, LOROM),
        Region("b", [("BANK121", 0x8000), ("BANK122", 0x8000), ("BANK123", 0x8000), ("BANK124", 0x8000)],
               0xBA, 0x8000, 0x20000, LOROM),
        # window 126 is linked at $BF:8000 and read here as $FF:8000 (the same
        # bytes: ExHiROM's $FF upper half), so bank $FF is one 64 KB run
        Region("c", [("BANK190", 0x8000), ("BANK126", 0x8000 - 0x100, 0xBF8000)],
               0xFF, 0x0000, 0x10000 - 0x100, FLAT),
        Region("d", [("BANK188", 0x8000)], 0xFD, 0x0000, 0x8000, FLAT),
    ]


def spin(bank, addr):
    """The spinlock value the CPU-side loader sends with the word at (bank, addr)."""
    y = addr + 1
    if y == 0x10000:
        y = 0x8000
    return (y & 7) + 1


class Packer:
    def __init__(self, regs):
        self.regs = regs
        self.index = {}            # key bytes -> [(region, offset)]

    def _add_index(self, reg, start, end):
        for p in range(max(0, start - KEY + 1), end - KEY + 1):
            k = bytes(reg.data[p:p + KEY])
            lst = self.index.setdefault(k, [])
            if len(lst) < 8:
                lst.append((reg, p))

    def find(self, item, i):
        """Longest stored run equal to item[i:...] (>= MINMATCH): (reg, off, n)."""
        if i + KEY > len(item):
            return None
        best = None
        for reg, p in self.index.get(bytes(item[i:i + KEY]), ()):
            n = KEY
            lim = min(len(item) - i, len(reg.data) - p)
            while n < lim and reg.data[p + n] == item[i + n]:
                n += 1
            if best is None or n > best[2]:
                best = (reg, p, n)
        if best and best[2] >= MINMATCH:
            return best
        return None

    def place_literal(self, lit, prev_spin, next_spin, last_of_item):
        """Store `lit` and return its chunks [(bank, addr, size, region, off)]."""
        out = []
        while lit:
            for reg in self.regs:
                if reg.free() >= min(len(lit), 2) + 8:
                    break
            else:
                raise SystemExit("audio_banks: the audio regions are full")
            room = reg.free() - 8
            part = lit if len(lit) <= room else lit[:room & ~1]
            rest = lit[len(part):]
            is_last = not rest
            for pad in range(8):
                off = len(reg.data) + pad
                b, a = reg.cpu(off)
                first = spin(b, a)
                bl, al = reg.cpu(off + max(len(part), 2) - 2)
                last = spin(bl, al)
                if first == prev_spin:
                    continue
                if is_last and next_spin is not None and last == next_spin:
                    continue
                break
            reg.data.extend(b"\0" * pad)
            off = len(reg.data)
            reg.data.extend(part)
            self._add_index(reg, off, len(reg.data))
            b, a = reg.cpu(off)
            out.append((b, a, len(part), reg, off))
            prev_spin = spin(*reg.cpu(off + max(len(part), 2) - 2))
            lit = rest
        return out

    def pack(self, item, dedup=True):
        """The chunk list of `item` (bytes)."""
        chunks, lit, i = [], bytearray(), 0
        prev = 0
        pending = []                               # matches found, in order

        def last_spin():
            if not chunks:
                return 0
            b, a, n, reg, off = chunks[-1]
            return spin(*reg.cpu(off + max(n, 2) - 2))

        while i < len(item):
            m = self.find(item, i) if dedup else None
            if m:
                reg, p, n = m
                if i + n < len(item):
                    n &= ~1
                # the seam rule against what comes before the run
                first = spin(*reg.cpu(p))
                if lit:
                    chunks.extend(self.place_literal(bytes(lit), last_spin(), first, False))
                    lit = bytearray()
                elif chunks and first == last_spin():
                    # two runs back to back on the same spinlock: their
                    # first word goes to a literal of its own
                    lit.extend(item[i:i + 2])
                    i += 2
                    continue
                chunks.append((*reg.cpu(p), n, reg, p))
                i += n
            else:
                lit.extend(item[i:i + 2])
                i += 2
        if lit:
            chunks.extend(self.place_literal(bytes(lit), last_spin(), None, True))
        return chunks


def verify(item, chunks, label):
    got = bytearray()
    prev = 0
    for k, (b, a, n, reg, off) in enumerate(chunks):
        if k < len(chunks) - 1 and n & 1:
            raise SystemExit("audio_banks: %s chunk %d has an odd size" % (label, k))
        if spin(b, a) == prev:
            raise SystemExit("audio_banks: %s chunk %d repeats the spinlock" % (label, k))
        got.extend(reg.data[off:off + n])
        prev = spin(*reg.cpu(off + max(n, 2) - 2))
        if reg.kind == FLAT and a + n > 0x10000:
            raise SystemExit("audio_banks: %s chunk %d leaves its bank" % (label, k))
    if bytes(got[:len(item)]) != bytes(item) or len(got) != len(item):
        raise SystemExit("audio_banks: %s does not read back as compiled" % label)


def loader_and_driver(bank_dir, tc):
    """The loader and driver binaries, from a ca65-export of one bank."""
    tmp = tempfile.mkdtemp(prefix="fgt_tadx_")
    try:
        r = subprocess.run([tc, "ca65-export", "--lorom", "--segment", "AUDIO_DATA0",
                            "-a", os.path.join(tmp, "x.asm"), "-b", os.path.join(tmp, "x.bin"),
                            "-i", os.path.join(tmp, "x.inc"),
                            os.path.join(os.path.abspath(bank_dir), "fgt.terrificaudio")],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("audio_banks: ca65-export failed:\n" + r.stdout + r.stderr)
        asm = open(os.path.join(tmp, "x.asm")).read()
        ls = int(re.search(r"Tad_Loader_SIZE = (\d+)", asm).group(1))
        ds = int(re.search(r"Tad_AudioDriver_SIZE = (\d+)", asm).group(1))
        b = open(os.path.join(tmp, "x.bin"), "rb").read()
        return b[:ls], b[ls:ls + ds]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def enums_song_ids():
    """{song: id} from the committed enums (the ids the game's code uses)."""
    txt = open(os.path.join(AB.AUDIO, "export", "tad_audio_enums.inc")).read()
    body = txt.split(".enum Song", 1)[1].split(".endenum", 1)[0]
    ids = {}
    for m in re.finditer(r"^\s*(\w+)\s*=\s*(\d+)", body, re.M):
        ids[m.group(1)] = int(m.group(2))
    return ids


def build(silent=False, out=None, quiet=False):
    out = out or (os.path.join(AB.BUILD, "silent_export") if silent else OUT)
    tc = AB.compiler()
    banks = AB.build_layout(silent=silent)
    ids = enums_song_ids()
    last = max(ids.values())
    nb = len(banks)
    if nb > 16:
        raise SystemExit("audio_banks: more than 16 banks")
    # a song's HOME bank is the first that lists it; a song in several banks
    # plays in whichever is loaded (no reload) and from elsewhere reloads home
    song_bank = [0xFF] * 256
    song_mask = [0] * 256
    song_mask[0] = 0xFFFF                          # the blank song: any bank
    for bi, (b, rows, bdir) in enumerate(banks):
        for s in AB.bank_song_names(b):
            if song_bank[ids[s]] == 0xFF:
                song_bank[ids[s]] = bi
            song_mask[ids[s]] |= 1 << bi
    missing = [s for s, i in ids.items() if i and song_bank[i] == 0xFF]
    if missing:
        raise SystemExit("audio_banks: songs in no bank: %s" % missing)

    loader, driver = loader_and_driver(banks[0][2], tc)
    # a FIXED head: the loader and driver binaries sit right after it, and the
    # ROM's code (Tad_Init, in ROM0) holds their addresses, so the capture
    # build's export (smaller tables) must put them at the same place or its
    # code differs from the shipping build's (make rom0-check FGT_ROM0_ALSO)
    head = TABLE_HEAD
    packed = _pack_all(banks, ids, last, song_bank, song_mask, loader, driver, head)
    if packed is None:
        raise SystemExit("audio_banks: the tables outgrew TABLE_HEAD (%d B): raise it" % head)
    regs, items, lpos, dpos, t = packed

    # the export
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    seg_lines = []
    used = 0
    for reg in regs:
        if not reg.data:
            continue
        fn = "tad_audio_banks_%s.bin" % reg.name
        with open(os.path.join(out, fn), "wb") as f:
            f.write(reg.data)
        used += len(reg.data)
        pos = 0
        for sg in reg.segments:
            seg, size = sg[0], sg[1]
            n = min(size, len(reg.data) - pos)
            if n <= 0:
                break
            b, a = reg.cpu(pos)
            link = sg[2] if len(sg) > 2 else (b << 16) | a
            seg_lines.append((seg, fn, pos, n, link))
            pos += size
    base_a = (0x01 << 16) | (0x8000 + CODE_AREA)
    asm = render_asm(seg_lines, base_a, t, nb, last,
                     base_a + lpos, len(loader), base_a + dpos, len(driver))
    with open(os.path.join(out, "tad_audio_banks.asm"), "w") as f:
        f.write(asm)
    report = {"banks": [], "rom_bytes": used, "items": []}
    for bi, (b, rows, bdir) in enumerate(banks):
        report["banks"].append({"name": b["name"], "effects": b["effects"], "songs": AB.bank_song_names(b),
                                "rows": rows})
    for label, data, chunks in items:
        report["items"].append({"item": label, "bytes": len(data), "chunks": len(chunks)})
    for reg in regs:
        report.setdefault("regions", []).append({"region": reg.name, "bytes": len(reg.data),
                                                 "size": reg.size})
    import json
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(report, f, indent=1)
        f.write("\n")
    with open(os.path.join(out, STING_INC), "w") as f:
        f.write(sting_frames_inc(banks, tc))
    if not quiet:
        total = sum(len(d) for _, d, _ in items) + len(loader) + len(driver)
        print("audio banks export -> %s" % out)
        print("  %d banks, %d items, %d B compiled, %d B in ROM (regions: %s)"
              % (nb, len(items), total, used,
                 ", ".join("%s %d/%d" % (r.name, len(r.data), r.size) for r in regs)))
    return report


# ---- the stings' lengths, for the music test's loop ------------------------
# The win and lose stings play once (no loop point) and stop: at the race
# flag that is what they are for. The music test (game/forge_gt/menu_music.asm)
# plays every piece round and round, so it asks for a sting again once it is
# over: after the sting's own length, read here from what the compiler made,
# and STING_GAP_MS more, in frames of picture on each console.
#
# A song's length is its ticks times its tick clock. The ticks: the compiler's
# tick-count table (`tad-compiler song -t`, the longest channel). The clock:
# the timer value in the song data's header (byte 14, 0 meaning 256), the
# value the driver runs; one tick is clock x 125 us (the S-SMP's 8 kHz timer).
# A tempo change inside a song would make that product wrong; the compiler's
# own duration line (whole seconds, rounded up) must agree with it, and the
# export stops if it does not.
STING_INC = "fgt_sting_frames.inc"
STING_SONGS = ("win", "lose")
STING_GAP_MS = 500         # after the last tick: the stings end on a rest of
                           # a beat or two, so with this the echo (feedback
                           # 48-52 of 128 on a 96-128 ms delay) and the
                           # release are long gone before the sting starts again
FRAME_HZ = (("NTSC", 21477272.727272 / 4 / (341 * 262 - 0.5)),
            ("PAL", 21281370.0 / 4 / (341 * 312)))
SONG_HEADER_TICK_TIMER = 14


def sting_length_us(bdir, song, tc):
    """(ticks, tick clock, microseconds) of a song of the bank compiled in
    `bdir` (its <song>.bin, compile_bank's)."""
    proj = os.path.join(os.path.abspath(bdir), "fgt.terrificaudio")
    tmp = tempfile.mkdtemp(prefix="fgt_sting_")
    try:
        r = subprocess.run([tc, "song", "-t", "-o", os.path.join(tmp, "s.bin"), proj, song],
                           capture_output=True, text=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        raise SystemExit("audio_banks: tad-compiler song -t %s failed:\n%s%s" % (song, r.stdout, r.stderr))
    row = re.search(r"^MML\s*\|(.*)$", r.stdout, re.M)
    dur = re.search(r"^Duration: (\d+):(\d\d)$", r.stdout, re.M)
    if not row or not dur:
        raise SystemExit("audio_banks: no tick table for %s in %s:\n%s" % (song, bdir, r.stdout))
    ticks = max(int(x) for x in re.findall(r"\d+", row.group(1)))
    with open(os.path.join(bdir, song + ".bin"), "rb") as f:
        clock = f.read()[SONG_HEADER_TICK_TIMER] or 256
    us = ticks * clock * 125
    shown = int(dur.group(1)) * 60 + int(dur.group(2))
    if (us // 1000 + 999) // 1000 != shown:
        raise SystemExit("audio_banks: %s in %s: %d ticks x %d x 125 us = %d us, but the compiler "
                         "says %s:%s (a tempo change?)" % (song, bdir, ticks, clock, us,
                                                           dur.group(1), dur.group(2)))
    return ticks, clock, us


def sting_frames(banks, tc):
    """{(console, sting): [frames from the sting's first tick to its replay,
    per bank in banks.json's order (0: no such sting in the bank)]}, and the
    comment lines that say where each number comes from."""
    lengths = {}
    for b, rows, bdir in banks:
        for song in STING_SONGS:
            if song in AB.bank_song_names(b):
                lengths[(b["name"], song)] = sting_length_us(bdir, song, tc)
    out, notes = {}, []
    for region, hz in FRAME_HZ:
        for song in STING_SONGS:
            words = []
            for b, rows, bdir in banks:
                if (b["name"], song) not in lengths:
                    words.append(0)
                    continue
                ticks, clock, us = lengths[(b["name"], song)]
                n = int(-(-((us + STING_GAP_MS * 1000) * hz) // 1_000_000))
                words.append(n)
                notes.append(";; %-4s %-4s %-6s %d ticks x %d x 125 us = %d ms, + %d ms: %d frames"
                             % (region, song, b["name"], ticks, clock, us // 1000, STING_GAP_MS, n))
            out[(region, song)] = words
    return out, notes


def sting_frames_inc(banks, tc):
    """The music test's table: for each console (NTSC, PAL), each sting (win,
    lose) and each bank in banks.json's order, the frames from the sting's
    first tick to its replay (0: the bank has no such sting). Four words a bank."""
    table, notes = sting_frames(banks, tc)
    L = [";; GENERATED by tools/fgt/audio_banks.py export (audio_banks_export.py,",
         ";; sting_frames_inc) -- do not edit. The music test's sting loop",
         ";; (game/forge_gt/menu_music.asm): frames of picture from a sting's",
         ";; first tick to its replay = ceil((its length + %d ms) x frame rate)." % STING_GAP_MS,
         ";; TICK: ok -- frames of picture, one table per console",
         ";; Words: [NTSC, PAL] x [win, lose] x [bank 0..%d]." % (len(banks) - 1),
         "",
         "FGT_STING_BANKS = %d" % len(banks),
         ""] + notes + [""]
    for region, _hz in FRAME_HZ:
        for song in STING_SONGS:
            L.append("  .word " + ", ".join(str(w) for w in table[(region, song)]) + "  ; %s %s" % (region, song))
    return "\n".join(L) + "\n"


def _pack_all(banks, ids, last, song_bank, song_mask, loader, driver, head):
    """Pack every item behind a table head of `head` bytes; None if the
    tables do not fit it. Items: the banks' common data (0..nb-1), then each
    (song, bank) the layout lists, in bank order."""
    nb = len(banks)
    regs = regions()
    pk = Packer(regs)
    regs[0].data.extend(b"\0" * head)
    lpos = len(regs[0].data)
    regs[0].data.extend(loader)
    dpos = len(regs[0].data)
    regs[0].data.extend(driver)
    items = []                                     # (label, bytes, chunks)
    for bi, (b, rows, bdir) in enumerate(banks):
        common = open(os.path.join(bdir, "common.bin"), "rb").read()
        items.append(("bank %s common" % b["name"], common, pk.pack(common)))
    song_item = [0xFF] * ((last + 1) * 16)        # [song * 16 + bank] -> item
    for bi, (b, rows, bdir) in enumerate(banks):
        for s in AB.bank_song_names(b):
            data = open(os.path.join(bdir, s + ".bin"), "rb").read()
            song_item[ids[s] * 16 + bi] = len(items)
            items.append(("song %s in bank %s" % (s, b["name"]), data, pk.pack(data)))
    if len(items) > 255:
        raise SystemExit("audio_banks: more than 255 items")
    table = bytearray()
    entries = bytearray()
    for label, data, chunks in items:
        table += (len(entries)).to_bytes(2, "little") + len(chunks).to_bytes(2, "little")
        for b, a, n, reg, off in chunks:
            entries += a.to_bytes(2, "little") + bytes([b]) + n.to_bytes(2, "little")
    t = {"items": 0}
    t["songbank"] = len(table)
    table += bytes(song_bank)
    t["songmask"] = len(table)
    for m in song_mask:
        table += m.to_bytes(2, "little")
    t["bankbit"] = len(table)
    for i in range(16):
        table += (1 << i).to_bytes(2, "little")
    t["songitem"] = len(table)
    table += bytes(song_item)
    t["chunks"] = len(table)
    table += entries
    if len(table) > head:
        return None
    regs[0].data[0:len(table)] = table
    for label, data, chunks in items:
        verify(data, chunks, label)
    return regs, items, lpos, dpos, t

def render_asm(seg_lines, base_a, t, nb, last,
               loader_addr, loader_size, driver_addr, driver_size):
    L = []
    w = L.append
    w(";; SUPERFORGE GT audio banks: LoadAudioData and the .incbins.")
    w(";;")
    w(";; GENERATED by `python3 tools/fgt/audio_banks.py export` -- do not edit.")
    w(";; The bytes are tad-compiler's (each bank's common data and each song's")
    w(";; data), stored as chunk lists (tools/fgt/audio_banks_export.py); the")
    w(";; loader and driver binaries inside are Terrific Audio Driver code (Zlib,")
    w(";; (c) Marcus Rowe), the driver altered by vendor/tad/patches (SUPERFORGE FORK).")
    w("")
    w(".setcpu \"65816\"")
    w(".include \"engine_state_globals.inc\"")
    w("")
    w(".export LoadAudioData: far")
    w(".export Tad_Loader_Bin, Tad_AudioDriver_Bin    ; (absolute, as tad-audio.s imports them)")
    w(".export Tad_Loader_SIZE, Tad_AudioDriver_SIZE")
    w(".export Tad_SongBank: far, Tad_SongMask: far, Tad_BankBit: far, Tad_ChunkTable: far")
    w("")
    w("TADSF_BASE = $%06X" % base_a)
    w("Tad_Items = TADSF_BASE + %d          ; per item: u16 first entry, u16 chunks" % t["items"])
    w("Tad_SongBank = TADSF_BASE + %d     ; per song id: its home bank ($FF: none)" % t["songbank"])
    w("Tad_SongMask = TADSF_BASE + %d     ; per song id: u16, the banks that hold it" % t["songmask"])
    w("Tad_BankBit = TADSF_BASE + %d      ; per bank: u16, 1 << bank" % t["bankbit"])
    w("Tad_SongItem = TADSF_BASE + %d     ; [song * 16 + bank]: its item" % t["songitem"])
    w("Tad_ChunkTable = TADSF_BASE + %d   ; per chunk: u16 address, u8 bank, u16 size" % t["chunks"])
    w("Tad_Loader_Bin = $%06X" % loader_addr)
    w("Tad_Loader_SIZE = %d" % loader_size)
    w("Tad_AudioDriver_Bin = $%06X" % driver_addr)
    w("Tad_AudioDriver_SIZE = %d" % driver_size)
    w("TADSF_N_BANKS = %d" % nb)
    w("TADSF_LAST_SONG = %d" % last)
    w("")
    w(".import TAD_IO_VERSION")
    w(".assert TAD_IO_VERSION = 23, lderror, \"TAD_IO_VERSION in audio driver does not match TAD_IO_VERSION in tad-audio.s\"")
    w("")
    w(".segment \"AUDIO_DATA0\"")
    w("  .assert * = $018000, lderror, \"AUDIO_DATA0 is not at $01:8000\"")
    w("")
    w(";; LoadAudioData callback (JSL, RTL)")
    w(";; IN: A = 0 - the common audio data of bank TadSF_bank (ES_TAD_BANKS)")
    w(";;     A >= 1 - song A (its bank's compile)")
    w(";; OUT: carry set if A was valid; A:X = far address and Y = size of the item's")
    w(";;      FIRST chunk; ES_TAD_BANKS+2 / +4 = the next entry and the chunks left")
    w(";;      (tad-audio.s TAD_SUPERFORGE_CHUNKS walks them)")
    w(";; WIDTH-RISK: entry A8 I16, DB = $80 (TAD); exit A8 I16.")
    w(".a8")
    w(".i16")
    w(".proc LoadAudioData")
    w("    cmp     #TADSF_LAST_SONG + 1")
    w("    bcc     @Valid")
    w("        clc")
    w("        rtl")
    w("@Valid:")
    w("    rep     #$30")
    w(".a16")
    w("    and     #$00ff")
    w("    beq     @Common")
    w("        ; song: its item in the bank loaded (Tad_LoadSong saw to it)")
    w("        asl")
    w("        asl")
    w("        asl")
    w("        asl")
    w("        clc")
    w("        adc     f:ES_TAD_BANKS_LONG          ; + the bank (the next byte is 0)")
    w("        tax")
    w("        lda     f:Tad_SongItem,x")
    w("        and     #$00ff")
    w("        cmp     #$00ff")
    w("        bne     @Item")
    w("            sep     #$20")
    w(".a8")
    w("            clc")
    w("            rtl")
    w(".a16")
    w("@Common:")
    w("    lda     f:ES_TAD_BANKS_LONG")
    w("    and     #$00ff")
    w("@Item:")
    w("    asl")
    w("    asl")
    w("    tax")
    w("    lda     f:Tad_Items + 2,x")
    w("    dec     a")
    w("    sta     f:ES_TAD_BANKS_LONG + 4")
    w("    lda     f:Tad_Items,x")
    w("    tax")
    w("    clc")
    w("    adc     #5")
    w("    sta     f:ES_TAD_BANKS_LONG + 2")
    w("    lda     f:Tad_ChunkTable + 3,x")
    w("    tay")
    w("    lda     f:Tad_ChunkTable,x")
    w("    pha")
    w("    sep     #$20")
    w(".a8")
    w("    lda     f:Tad_ChunkTable + 2,x")
    w("    plx")
    w("    sec")
    w("    rtl")
    w(".endproc")
    w("  .res %d - (* - LoadAudioData), 0" % CODE_AREA)
    w("")
    for seg, fn, pos, n, link in seg_lines:
        b, a = link >> 16, link & 0xFFFF
        w(".segment \"%s\"" % seg)
        w("  .assert * = $%02X%04X, lderror, \"%s is not at $%02X:%04X\"" % (b, a, seg, b, a))
        w("  .incbin \"%s\", %d, %d" % (fn, pos, n))
        w("")
    return "\n".join(L) + "\n"


def verify_committed():
    """Re-export into a scratch directory and require the committed
    banks_export byte for byte (the compiler is the one the export was made
    with; the sources are the committed ones)."""
    tmp = tempfile.mkdtemp(prefix="fgt_banks_verify_")
    try:
        build(out=os.path.join(tmp, "x"), quiet=True)
        a = sorted(os.listdir(os.path.join(tmp, "x")))
        b = sorted(os.listdir(OUT))
        bad = [f for f in sorted(set(a) | set(b))
               if f not in a or f not in b
               or open(os.path.join(tmp, "x", f), "rb").read() != open(os.path.join(OUT, f), "rb").read()]
        return bad
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(a):
    if a.silent:
        bad = verify_committed()
        if bad:
            raise SystemExit("audio_banks: the compiler does not reproduce the committed %s (%s): "
                             "the patched tad-compiler of assets/fgt_audio/README.md, and a "
                             "re-export after any change to the songs or the layout"
                             % (os.path.relpath(OUT, AB.ROOT), ", ".join(bad)))
    build(silent=a.silent, out=a.out)
    return 0


def load_committed(out=None):
    """The committed export read back: {"commons": [each bank's common data],
    "songs": {(song id, bank): song data}, "banks": banks.json's list},
    rebuilt from the tables and the region images alone (what the ROM holds)."""
    out = out or OUT
    asm = open(os.path.join(out, "tad_audio_banks.asm")).read()

    def eq(name):
        return int(re.search(r"^%s = TADSF_BASE \+ (\d+)" % name, asm, re.M).group(1))
    nb = int(re.search(r"^TADSF_N_BANKS = (\d+)", asm, re.M).group(1))
    last = int(re.search(r"^TADSF_LAST_SONG = (\d+)", asm, re.M).group(1))
    regs = regions()
    for reg in regs:
        fn = os.path.join(out, "tad_audio_banks_%s.bin" % reg.name)
        if os.path.exists(fn):
            reg.data = bytearray(open(fn, "rb").read())
    head = regs[0].data

    def at(b, a, n):
        """n bytes from the region byte the CPU reads at (b, a)."""
        for reg in regs:
            if reg.kind == LOROM:
                o = (b - reg.bank) * 0x8000 + (a - 0x8000) - (reg.addr - 0x8000)
            else:
                o = a - reg.addr if b == reg.bank else -1
            if 0 <= o < len(reg.data) and reg.cpu(o) == (b, a):
                return bytes(reg.data[o:o + n])
        raise KeyError((b, a))

    def item(i):
        t = eq("Tad_Items") + 4 * i
        first = int.from_bytes(head[t:t + 2], "little")
        count = int.from_bytes(head[t + 2:t + 4], "little")
        data = bytearray()
        for k in range(count):
            e = eq("Tad_ChunkTable") + first + 5 * k
            data += at(head[e + 2], int.from_bytes(head[e:e + 2], "little"),
                       int.from_bytes(head[e + 3:e + 5], "little"))
        return bytes(data)
    commons = [item(i) for i in range(nb)]
    songs = {}
    for sid in range(1, last + 1):
        for bank in range(16):
            it = head[eq("Tad_SongItem") + sid * 16 + bank]
            if it != 0xFF:
                songs[(sid, bank)] = item(it)
    return {"commons": commons, "songs": songs, "banks": AB.layout()["banks"]}
