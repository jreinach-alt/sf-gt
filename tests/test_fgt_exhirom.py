"""forge_gt (SUPERFORGE GT) — the 6 MB ExHiROM map.

runtime: ~1 min (one `make forge_gt`, three small images assembled and run).

What each test reads:

  * the MAP (allocator/rom_maps.py) against the ExHiROM rule written out
    independently here (fullsnes "ExHiROM Files": banks $C0-$FF the first
    4 MB, $40-$7D the rest, $00-$3F / $80-$BF their upper halves), and the
    committed link config against the map's own generator;
  * the EMULATOR's mapping, as its CPU reads it: a probe image with a marker
    in every 32 KB of a 6 MB file reads `bank:$F000` for every bank, under
    the ExHiROM header and (the evidence that chose ExHiROM) under an ExLoROM
    one, whose extra 2 MB this core does not map;
  * the NEW 2 MB through the game's own link config and post-link steps: a
    blob at its first, middle and last address read back by the CPU and by
    GP-DMA into work RAM, and compared with the file;
  * the SHIPPING image: every ROM claim's bytes as the CPU reads them at the
    claim's emitted bank:address (the bus, on the emulator) against the file
    at the claim's emitted offset; bank $00 against ROM0; the battery RAM
    where the map puts it ($A0:6000);
  * the ALLOCATOR's lane rule: a bank-tiled run stays in one lane (consecutive
    banks at one address), and the linker's windows are never claimed;
  * the CHECKSUM rule for a 6 MB (and a 5 MB) image against sums written out
    here.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "allocator"))
sys.path.insert(0, str(SUPERFORGE / "tools"))

import fgt_drive as D  # noqa: E402
import rom_maps  # noqa: E402
import fix_checksum as FX  # noqa: E402
from mesen_runner import MesenRunner, MemoryType  # noqa: E402

FIX = SUPERFORGE / "tests" / "fixtures" / "exhirom"
CFG = SUPERFORGE / "vendor" / "rom" / "exhirom_6m.cfg"
M = rom_maps.EXHIROM_6M
# where the fixtures leave their results: bank $7F, set by the fixture ASM
# (tests/fixtures/exhirom/*.asm), not by the allocator — a scratch image has
# no symbol map
OUT = 0x10000                       # $7F:0000 in the 128 KB of work RAM
DONE = OUT + 0x800                  # bankmap.asm's "DONE"
MB = 1024 * 1024


def tool(name: str) -> str:
    return name                         # ca65 / ld65 from PATH, as the Makefile takes them


def exhirom_file(bank: int, addr: int) -> int | None:
    """The ExHiROM rule, written out apart from rom_maps: the file offset the
    cartridge puts at bank:addr, or None where there is no ROM."""
    if bank >= 0xC0:
        return ((bank - 0xC0) << 16) | addr
    if 0x80 <= bank < 0xC0 and addr >= 0x8000:
        return ((bank - 0x80) << 16) | addr
    if 0x40 <= bank < 0x7E:
        return 0x400000 + (((bank - 0x40) << 16) | addr)
    if bank < 0x40 and addr >= 0x8000:
        return 0x400000 + ((bank << 16) | addr)
    return None


# =============================================================================
# the map and its config
# =============================================================================
def test_the_map_is_the_exhirom_rule_and_covers_the_image_once():
    files = []
    for w in M.windows():
        assert exhirom_file(w.bank, w.addr) == w.file, w
        files.append(w.file)
        assert w.file + rom_maps.WINDOW <= M.image_bytes
    assert sorted(files) == list(range(0, M.image_bytes, rom_maps.WINDOW)), \
        "the 192 windows do not tile the 6 MB image exactly once"
    for a, b in zip(M.windows(), M.windows()[1:]):
        if a.lane == b.lane:
            assert (b.bank, b.addr) == (a.bank + 1, a.addr), (a, b)
    assert M.window(rom_maps.EXHIROM_ROM0).bank == 0x80 and \
        M.window(rom_maps.EXHIROM_ROM0).addr == 0x8000
    assert M.window(rom_maps.EXHIROM_FAR).file == exhirom_file(0xFE, 0x8000)
    assert M.window(rom_maps.EXHIROM_MIRROR).file == exhirom_file(0x00, 0x8000)
    # windows 1..31 are where the 4 MB LoROM image had them: bank w, $8000
    for w in range(1, 32):
        assert (M.window(w).bank, M.window(w).addr) == (w, 0x8000)
    assert rom_maps.EXHIROM_AUDIO == (1, 2)


def test_the_committed_link_config_is_the_maps_own():
    assert CFG.read_text() == rom_maps.exhirom_cfg(), \
        "vendor/rom/exhirom_6m.cfg drifted: python3 allocator/rom_maps.py cfg exhirom_6m > it"


def test_the_game_declares_the_map_and_its_tad_pins_are_the_audio_windows():
    man = (SUPERFORGE / "game" / "forge_gt" / "game.toml").read_text()
    assert re.search(r'^rom_map = "exhirom_6m"$', man, re.M)
    pins = {}
    for f in ("tad_rom", "fgt_tad_rom"):
        t = (SUPERFORGE / "engine" / "features" / f / "feature.toml").read_text()
        pins[f] = int(re.search(r"^window = (\d+)", t, re.M).group(1))
    assert (pins["tad_rom"], pins["fgt_tad_rom"]) == rom_maps.EXHIROM_AUDIO


# =============================================================================
# the emulator's mapping, as the CPU reads it
# =============================================================================
def _assemble(src: Path, cfg: Path, out: Path, *inc) -> None:
    obj = out.with_suffix(".o")
    r = subprocess.run([tool("ca65"), "--cpu", "65816", *sum((["-I", str(i)] for i in inc), []),
                        "-o", str(obj), str(src)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    r = subprocess.run([tool("ld65"), "-C", str(cfg), "-o", str(out), str(obj)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def _probe_image(code: bytes, kind: str) -> bytes:
    """6 MB with a 4-byte marker naming its own file page at every offset
    = $7000 mod $8000, the probe's code (and header) where the vectors of
    `kind` are fetched."""
    img = bytearray(6 * MB)
    for off in range(0x7000, len(img), 0x8000):
        page = off >> 12
        img[off:off + 4] = bytes([0xA5, page & 0xFF, page >> 8, 0x5A])

    def header(base, mapmode):
        img[base:base + 21] = b"BANKMAP PROBE".ljust(21)
        img[base + 0x15], img[base + 0x17], img[base + 0x1A] = mapmode, 0x0D, 0x33
        img[base + 0x3C:base + 0x3E] = (0x8000).to_bytes(2, "little")

    if kind == "exhirom":
        for at in (0x8000, 0x408000):           # $80:8000 and bank $00
            img[at:at + 0x7000] = code[:0x7000]
            header(at + 0x7FC0, 0x35)
    else:                                       # ExLoROM: $80 = file 0, $00 = file 4 MB
        for at in (0x0, 0x400000):
            img[at:at + 0x7000] = code[:0x7000]
            header(at + 0x7FC0, 0x32)
    return bytes(img)


def _bank_reads(path: Path) -> dict:
    r = MesenRunner()
    try:
        r.boot_rom(str(path), frames=30)
        assert bytes(r.read_bytes(MemoryType.SnesWorkRam, DONE, 4)) == b"DONE", "the probe did not finish"
        tab = bytes(r.read_bytes(MemoryType.SnesWorkRam, OUT, 1024))
    finally:
        r.stop()
    out = {}
    for b in range(256):
        t = tab[b * 4:b * 4 + 4]
        if 0x7E <= b <= 0x7F:
            continue
        out[b] = (t[1] | t[2] << 8) << 12 if t[0] == 0xA5 and t[3] == 0x5A else None
    return out


@pytest.fixture(scope="module")
def probe_code(tmp_path_factory):
    d = tmp_path_factory.mktemp("bankmap")
    cfg = d / "probe.cfg"
    cfg.write_text("MEMORY { ROM0: start=$808000, size=$8000, file=%O, fill=yes, fillval=$00; }\n"
                   "SEGMENTS { CODE: load=ROM0, type=ro; }\n")
    out = d / "probe.bin"
    _assemble(FIX / "bankmap.asm", cfg, out)
    return out.read_bytes()


def test_the_emulator_maps_every_exhirom_bank_where_the_map_says(probe_code, tmp_path):
    """Every bank $00-$7D, $80-$FF, read by the CPU at $F000: the file offset
    it reaches is the ExHiROM rule's (a bank past the 6 MB reads a mirror or
    nothing, and is not asked); in particular every window of the map."""
    img = tmp_path / "exhirom.sfc"
    img.write_bytes(_probe_image(probe_code, "exhirom"))
    got = _bank_reads(img)
    checked = 0
    for b, f in got.items():
        want = exhirom_file(b, 0xF000)
        if want is None or want >= 6 * MB:
            continue
        assert f == want, f"${b:02X}:F000 reads file ${f or 0:06X}, the rule says ${want:06X}"
        checked += 1
    # $00-$1F, $40-$5F, $80-$FF: every bank the map's windows use
    assert checked == 32 + 32 + 128, checked


def test_this_emulator_does_not_map_exlorom_s_extra_2mb(probe_code, tmp_path):
    """Why the image is ExHiROM (docs/fgt/design.md 3.1): under an ExLoROM
    header (map mode $32) this core maps the image as plain LoROM, so banks
    $00-$3F read the first 4 MB and the extra 2 MB is reachable from no bank
    at all. If a core update ever maps it, this fails, and the choice can be
    revisited."""
    img = tmp_path / "exlorom.sfc"
    img.write_bytes(_probe_image(probe_code, "exlorom"))
    got = _bank_reads(img)
    reached = {f for f in got.values() if f is not None}
    assert not [f for f in reached if f >= 0x400000], sorted(f for f in reached if f >= 0x400000)
    assert got[0x01] == 0x00F000, "bank $01 is not LoROM's window 1 here"


# =============================================================================
# the new 2 MB, through the game's link config and post-link steps
# =============================================================================
@pytest.fixture(scope="module")
def newspace(tmp_path_factory):
    d = tmp_path_factory.mktemp("newspace")
    rom = d / "newspace.sfc"
    _assemble(FIX / "newspace.asm", CFG, rom, SUPERFORGE / "vendor" / "rom")
    for t in ("tools/fgt/exhirom_post.py", "tools/fix_checksum.py"):
        r = subprocess.run([sys.executable, str(SUPERFORGE / t), str(rom)], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
    img = rom.read_bytes()
    r = MesenRunner()
    try:
        r.boot_rom(str(rom), frames=30)
        wram = bytes(r.read_bytes(MemoryType.SnesWorkRam, OUT, 0x110))
    finally:
        r.stop()
    return img, wram


def test_the_new_region_s_first_middle_and_last_bytes_read_back_by_cpu_and_dma(newspace):
    img, wram = newspace
    assert wram[0x100:0x104] == b"DONE", "the image did not boot through bank $00 or did not finish"
    first, mid, last = 0x400000, 0x500000, 6 * MB - 16
    assert img[first:first + 16] == b"XS FIRST $400000"
    assert img[mid:mid + 16] == b"XS MIDDL $500000"
    assert img[last:last + 16] == b"XS LAST! $5FFFF0"
    for k, off in enumerate((first, mid, last, last)):
        assert wram[16 * k:16 * k + 16] == img[off:off + 16], f"CPU read {k}"
        assert wram[0x40 + 16 * k:0x50 + 16 * k] == img[off:off + 16], f"DMA read {k}"


def test_a_db0_read_of_a_rom0_label_reads_the_mirror(newspace):
    img, wram = newspace
    assert wram[0x80:0x90] == b"ROM0 VIA BANK 00"
    assert img[0x8000:0x10000] == img[0x408000:0x410000]


# =============================================================================
# the shipping image
# =============================================================================
@pytest.fixture(scope="module")
def shipped():
    D.build()
    jmap = json.loads((D.GEN / "symbol_map.json").read_text())
    rom = D.ROM.read_bytes()
    claims = []
    for pool in [jmap["globals"]] + [v["placements"] for v in jmap["scenes"].values()]:
        claims += [p for p in pool if p["class"] == "rom"]
    r = MesenRunner()
    try:
        r.boot_rom(str(D.ROM), frames=30)
        bus = {}
        for p in claims:
            a = (p["bank"] << 16) | p["addr"]
            bus[p["sym"]] = bytes(r.read_bytes(MemoryType.SnesMemory, a, min(64, p["size"])))
        mirror = M.window(rom_maps.EXHIROM_MIRROR)
        bank00 = bytes(r.read_bytes(MemoryType.SnesMemory, (mirror.bank << 16) | mirror.addr,
                                    rom_maps.WINDOW))
        sram_bus = bytes(r.read_bytes(MemoryType.SnesMemory, (M.sram_bank << 16) | M.sram_addr, 64))
        sram = bytes(r.read_bytes(MemoryType.SnesSaveRam, 0, 64))
    finally:
        r.stop()
    return rom, jmap, claims, bus, bank00, sram_bus, sram


def test_every_rom_claim_reads_on_the_bus_where_the_allocator_says(shipped):
    rom, _jmap, claims, bus, *_ = shipped
    assert len(rom) == 6 * MB
    assert len(claims) > 120
    for p in claims:
        assert exhirom_file(p["bank"], p["addr"]) == p["start"], p
        n = len(bus[p["sym"]])
        assert bus[p["sym"]] == rom[p["start"]:p["start"] + n], \
            f"{p['sym']}: ${p['bank']:02X}:{p['addr']:04X} does not read file ${p['start']:06X}"
        assert p["win"] not in M.reserved, p


def test_bank_00_is_rom0_and_the_battery_is_at_a0_6000(shipped):
    rom, jmap, _c, _b, bank00, sram_bus, sram = shipped
    assert bank00 == rom[0x8000:0x10000]
    assert sram_bus == sram
    assert jmap["spaces"]["sram_base_addr"] == (M.sram_bank << 16) | M.sram_addr


# =============================================================================
# the allocator's lane rule
# =============================================================================
def _alloc(tmp_path, extra_toml: str):
    import dataclasses
    from allocate import allocate
    from schemas import load_feature, load_manifest, load_state, load_substrate
    sub = load_substrate(SUPERFORGE / "allocator" / "substrate.toml")
    game = SUPERFORGE / "game" / "forge_gt"
    man = load_manifest(game / "game.toml")
    feats = {}
    for fp in sorted((SUPERFORGE / "engine" / "features").glob("*/feature.toml")):
        f = load_feature(fp, sub)
        feats[f.name] = f
    d = tmp_path / "xlane"
    d.mkdir(parents=True)
    (d / "feature.toml").write_text('name = "xlane"\nrole = "feature"\n' + extra_toml)
    x = load_feature(d / "feature.toml", sub)
    return allocate(sub, {**feats, x.name: x}, load_state(game / "state.toml"),
                    dataclasses.replace(man, globals_=man.globals_ + (x.name,)))


def test_a_bank_tiled_run_stays_in_one_lane(tmp_path):
    """An 8-window tiled blob (a world's size) does not fit the first 4 MB's
    lanes after the game's own claims (revisits: the six revisit worlds took
    their room), so it goes to a lane of the extra 2 MB, whole: chunk i at
    bank T0 + i, every chunk at the same address."""
    from allocate import AllocationError
    a = _alloc(tmp_path, "[[claims.rom]]\nname = \"xl\"\nbytes = %d\nbank_tiled = true\n" % (8 * 32768))
    win = 32768
    ws = sorted(p.start // win for p in a.globals_map if p.cls == "rom" and p.name.startswith("xl_t"))
    assert len(ws) == 8 and ws == list(range(ws[0], ws[0] + 8))
    assert M.window(ws[0]).file >= 0x400000, "the run is not in the extra 2 MB"
    lanes = {M.lane(w) for w in ws}
    assert len(lanes) == 1, lanes
    banks = [M.window(w).bank for w in ws]
    assert banks == list(range(banks[0], banks[0] + 30))
    assert len({M.window(w).addr for w in ws}) == 1
    with pytest.raises(AllocationError, match="ROM asset space full"):
        _alloc(tmp_path / "b", "[[claims.rom]]\nname = \"xl\"\nbytes = %d\nbank_tiled = true\n" % (65 * 32768))


def test_a_pin_on_a_linker_window_is_refused(tmp_path):
    from allocate import AllocationError
    with pytest.raises(AllocationError, match="gives to the linker"):
        _alloc(tmp_path, "[[claims.rom]]\nname = \"xp\"\nbytes = 16\nwindow = %d\n"
               % rom_maps.EXHIROM_MIRROR)


# =============================================================================
# the checksum rule
# =============================================================================
def _exhirom_blank(n: int) -> bytearray:
    img = bytearray(n)
    for h in (FX.EXHIROM_HDR, FX.EXHIROM_COPY):
        img[h:h + 21] = b"CHECKSUM PROBE".ljust(21)
        img[h + 0x15], img[h + 0x17] = 0x35, 0x0D
        img[h + 0x1C:h + 0x20] = b"\xFF\xFF\x00\x00"
    for i in range(0, n, 4099):
        img[i] = (i * 7) & 0xFF
    for h in (FX.EXHIROM_HDR, FX.EXHIROM_COPY):     # keep the copies equal
        img[h:h + 0x40] = img[FX.EXHIROM_HDR:FX.EXHIROM_HDR + 0x40]
    return img


def test_the_checksum_of_a_6mb_and_a_5mb_image_is_the_mirrored_sum():
    six = _exhirom_blank(6 * MB)
    assert FX.compute(bytes(six)) == (sum(six[:4 * MB]) + 2 * sum(six[4 * MB:])) & 0xFFFF
    five = _exhirom_blank(5 * MB)
    five[FX.EXHIROM_HDR + 0x17] = five[FX.EXHIROM_COPY + 0x17] = 0x0D
    assert FX.compute(bytes(five)) == (sum(five[:4 * MB]) + 4 * sum(five[4 * MB:])) & 0xFFFF
    assert FX.size_matches(bytes(six)) and FX.size_matches(bytes(five))
    lie = bytearray(six)
    lie[FX.EXHIROM_HDR + 0x17] = 0x0C
    assert not FX.size_matches(bytes(lie))
