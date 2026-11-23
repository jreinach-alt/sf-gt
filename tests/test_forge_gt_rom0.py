"""forge_gt (SUPERFORGE GT) — the first code bank's headroom, and the far bank's rules.

runtime: ~1 min (one `make forge_gt`, ten planted rebuilds of the real game,
and a few lines assembled for the synthetic programs). No console.

  the headroom   ROM0 ($80:8000) keeps at least FGT_ROM0_MARGIN bytes free, read
                 from the link map ld65 wrote beside the ROM (make rom0-check)
  the far bank   the title and the race's arm routines are in FARCODE ($FE), and
                 the build's own image and debug info show no jsr / jmp across
                 the bank line, no return of the wrong width, no DB-relative
                 read of a far label, and line info for every code byte
  the gate       the checker FIRES on a synthetic two-bank program with one of
                 each defect (a cross-bank jsr either way, one made inside a
                 macro, one to another object's code, rts in a jsl body, a jsl
                 to an rts routine, a DB-relative far read, a near pointer and
                 a split byte table of far code, a routine reached only by an
                 unnamed-label branch, a bare override; an object assembled
                 without -g), and stays quiet on a reasoned override and on an
                 unreachable routine
  the plants     audit-1's plants in the REAL game source (a cross-bank jsr, a
                 DB-relative far read, a .word / .addr / split-byte pointer to
                 far code, rts at the end of a far body, a direct TAD call, the
                 scene switch macro expanded in far code, a jsl to an rts
                 routine): each one rebuilt, each one red, each file restored
                 byte for byte and the ROM rebuilt to its md5
"""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import rom0_check as R  # noqa: E402

GEN = SUPERFORGE / "build" / "fgt"
ROM = SUPERFORGE / "build" / "forge_gt.sfc"
CFG = SUPERFORGE / "vendor" / "rom" / "exhirom_6m.cfg"
MARGIN = int(re.search(r"^FGT_ROM0_MARGIN \?= (\d+)", (SUPERFORGE / "Makefile").read_text(),
                       re.M).group(1))


def make(*targets):
    return subprocess.run(["make", *targets], cwd=SUPERFORGE, capture_output=True, text=True)


@pytest.fixture(scope="module")
def built():
    r = make("forge_gt")
    assert r.returncode == 0, f"make forge_gt failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}"
    return R.map_segment_sizes(GEN / "forge_gt.map")


def test_rom0_keeps_its_margin_free(built):
    size, in_rom0, far_size = R.rom0_segments(CFG)
    used = sum(built.get(s, 0) for s in in_rom0)
    assert size - used >= MARGIN, f"ROM0: {size - used} B free, under the {MARGIN} B margin"
    assert built.get(R.FAR_SEG, 0) > 0 and built[R.FAR_SEG] <= far_size


def test_the_title_and_the_race_arms_run_from_the_far_bank(built):
    d = R.Dbg(R.load_dbg(GEN / "forge_gt.dbg"))
    far = {d.name(s) for s in d.syms if d.seg_name(s["seg"]) == R.FAR_SEG}
    near = {d.name(s) for s in d.syms if d.seg_name(s["seg"]) == "CODE"}
    for body in ("title::enter_far", "title::tick_far", "title::fgin_tick", "title::fgti_tick",
                 "title::fgsc_load", "race::fgtk_arm_far", "race::fgth_arm_far",
                 "race::fgtr_arm_far", "race::fgtf_upload_seed_far"):
        assert body in far, body
    # what scene_mgr's tables and the NMI hook jsr stays in bank $80
    for entry in ("title::enter", "title::tick", "title::exit", "title::fgti_nmi",
                  "title::fgin_nmi", "title::fgsc_fade_nmi", "race::fgtk_arm", "race::fgtr_arm"):
        assert entry in near, entry


def test_the_build_breaks_no_far_rule(built):
    errors, dead, bare = R.far_findings(R.Dbg(R.load_dbg(GEN / "forge_gt.dbg")))
    assert not errors and not bare, "\n".join(errors + bare)


def test_every_code_byte_has_line_info_and_decodes(built):
    """The TAD objects are assembled with -g too: nothing in CODE / FARCODE is
    invisible, and every jsl the code makes lands on an instruction."""
    d = R.Dbg(R.load_dbg(GEN / "forge_gt.dbg"))
    assert not d.uncovered, d.uncovered
    assert not d.undecodable, d.undecodable
    c = R.Checker(d)
    c.run()
    jsl = {d.label_at(t) for (t, k) in c.calls if k == "jsl"}
    for entry in ("title::tick_far", "race::fgtx_arm_far", "::fgtt_puts_l", "::LoadAudioData"):
        assert entry in jsl, sorted(jsl)


def test_a_debug_file_without_line_info_fails(built, tmp_path):
    """A1-7: `-g` dropped in a merge must fail the gate, not pass everything."""
    stripped = tmp_path / "noline.dbg"
    stripped.write_text("".join(ln + "\n" for ln in (GEN / "forge_gt.dbg").read_text().splitlines()
                                if not ln.startswith("line\t")))
    errors, _dead, _bare = R.far_findings(R.Dbg(R.load_dbg(stripped), ROM))
    assert any("CODE:" in e and "no line info" in e for e in errors), errors
    assert any("FARCODE:" in e and "no line info" in e for e in errors), errors


def test_make_rom0_check_checks_the_profile_build_too(built):
    """The FGT_PROFILE build (vblank_probe's) is ~400 B dearer in ROM0: the
    gate links it into its own directory and holds it to the same margin and
    rules."""
    r = make("rom0-check")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    assert "rom0-check: ok" in r.stdout and "rom0-check [FGT_PROFILE]: ok" in r.stdout, r.stdout
    prof = R.map_segment_sizes(SUPERFORGE / "build" / "fgt_profile" / "forge_gt.map")
    assert prof["CODE"] > built["CODE"]


def test_the_asset_windows_keep_out_of_the_linkers_and_end_at_the_map(tmp_path):
    """A1-6, on the ExHiROM map (allocator/rom_maps.py): no ROM claim lands in
    a window the link config owns (ROM0, FARCODE, the ROM0 mirror); the extra
    2 MB is claimable — an asset that needs it is placed there; and the asset
    that does not fit at all is refused by the allocator, naming the space."""
    sys.path.insert(0, str(SUPERFORGE / "allocator"))
    import dataclasses
    from allocate import AllocationError, allocate
    from schemas import load_feature, load_manifest, load_state, load_substrate
    sub = load_substrate(SUPERFORGE / "allocator" / "substrate.toml")
    game = SUPERFORGE / "game" / "forge_gt"
    man = load_manifest(game / "game.toml")
    assert man.rom_map == "exhirom_6m" and man.rom_windows is None
    st = load_state(game / "state.toml")
    feats = {}
    for fp in sorted((SUPERFORGE / "engine" / "features").glob("*/feature.toml")):
        f = load_feature(fp, sub)
        feats[f.name] = f

    def with_extra(nbytes):
        d = tmp_path / f"extra_{nbytes}"
        d.mkdir()
        (d / "feature.toml").write_text(
            f'name = "extra_{nbytes}"\nrole = "feature"\n[[claims.rom]]\nbytes = {nbytes}\n'
            'dma_source = false\n')
        extra = load_feature(d / "feature.toml", sub)
        return allocate(sub, {**feats, extra.name: extra}, st,
                        dataclasses.replace(man, globals_=man.globals_ + (extra.name,)))

    import rom_maps
    rmap = rom_maps.get(man.rom_map)
    win = sub.rom_window_bytes

    def windows(alloc):
        out = set()
        for p in alloc.globals_map + [p for sm in alloc.scenes.values() for p in sm.placements]:
            if p.cls == "rom":
                out |= set(range(p.start // win, (p.end - 1) // win + 1))
        return out

    used = windows(with_extra(32))
    assert not used & set(rmap.reserved), sorted(used & set(rmap.reserved))
    # (revisits: the six revisit worlds took 1.5 MB of the 2.1 MB that was
    # free; int20: the SPARRA RS's second frame set took the extra 2 MB's
    # last windows) the extra 2 MB (file $400000 up) is claimed by the game's
    # own assets, and 256 KB more still fits, outside the linker's windows
    assert any(rmap.window(w).file >= 0x400000 for w in used)
    big = windows(with_extra(256 * 1024))
    assert big - used
    assert not big & set(rmap.reserved)
    with pytest.raises(AllocationError, match=r"ROM asset space full: the exhirom_6m map's 192 windows"):
        with_extra(3 * 1024 * 1024)


def test_another_link_of_the_same_code_is_compared(built, tmp_path):
    """--also: forge_gt_silent links the same code objects with another audio
    data object; its code banks must be byte-identical to the checked build."""
    d = R.Dbg(R.load_dbg(GEN / "forge_gt.dbg"))
    same = tmp_path / "same.sfc"
    same.write_bytes(ROM.read_bytes())
    assert R.same_code(d, same)[0]
    img = bytearray(ROM.read_bytes())
    far = next(s for s in d.segs.values() if s["name"] == R.FAR_SEG)
    img[int(far["ooffs"]) + 5] ^= 0xFF
    other = tmp_path / "other.sfc"
    other.write_bytes(bytes(img))
    assert not R.same_code(d, other)[0]


# -----------------------------------------------------------------------------
# the gate fires: a two-bank program with one of each defect
# -----------------------------------------------------------------------------
CFG2 = """MEMORY {
    A: start = $808000, size = $1000, type = ro, file = %O, fill = yes;
    B: start = $FE8000, size = $1000, type = ro, file = %O, fill = yes;
}
SEGMENTS { CODE: load = A, type = ro; FARCODE: load = B, type = ro; }
"""
PROGRAM = """.p816
.smart
.a16
.i16
.import other_sub               ; code in another object (TAD's shape)
.macro CALL_NEAR
    jsr near_sub
.endmacro
.segment "CODE"
vectors:
    .addr .loword(entry)        ; (the reset vector: what makes `entry` live)
near_sub:
    rts                         ; PLANT-jsl-to-rts
near_tab:
    .word 1, 2
near_l:
    jsr near_sub                ; (a thunk: fine)
    rtl
entry:
    jsl far_sub
    jsl far_rts
    jsl near_sub
    jsr far_sub                 ; PLANT-near-jsr
    lda #.loword(far_tab)       ; PLANT-near-pointer
    rts
near_jump:
    .word .loword(far_sub)      ; PLANT-near-table
near_split:
    .lobytes far_sub - 1        ; PLANT-split-table
.segment "FARCODE"
far_sub:
    jsr near_sub                ; PLANT-far-jsr
    CALL_NEAR                   ; PLANT-macro-jsr
    jsr other_sub               ; PLANT-import-jsr
    jsl near_l                  ; (through the thunk: fine)
    lda a:near_tab              ; (near data with DB = 0: fine)
    lda f:far_tab, x            ; (a long read: fine)
    lda a:far_tab, x            ; PLANT-far-read
    lda a:far_tab, y            ; FAR-LINT: ok — the caller set DB to the table's bank
    jsr far_two                 ; (inside the far bank: fine)
    jsr bare_case
    bcc :+                      ; (an unnamed-label branch into `hidden`)
    rtl
far_rts:
    nop
    rts                         ; PLANT-rts-in-jsl
far_two:
    rts
hidden:                         ; (no reference, and after an rts)
:   lda a:far_tab, x            ; PLANT-unnamed-reach
    rtl
bare_case:
    lda a:far_tab, y            ; FAR-LINT: ok
    rts
    ; (three lines, so the
    ;  override above covers
    ;  nothing below)
unreached:
    lda a:far_tab, x            ; PLANT-dead
    rts
far_tab:
    .word 3, 4
"""
OTHER = """.p816
.smart
.export other_sub
.segment "CODE"
other_sub:
    rts
"""


def _link(t: Path, other_g: bool):
    (t / "p.s").write_text(PROGRAM)
    (t / "q.s").write_text(OTHER)
    (t / "p.cfg").write_text(CFG2)
    subprocess.run(["ca65", "--cpu", "65816", "-g", "-o", str(t / "p.o"), str(t / "p.s")],
                   check=True)
    subprocess.run(["ca65", "--cpu", "65816", *(["-g"] if other_g else []), "-o",
                    str(t / "q.o"), str(t / "q.s")], check=True)
    subprocess.run(["ld65", "-C", str(t / "p.cfg"), "-o", str(t / "p.bin"), "-m", str(t / "p.map"),
                    "--dbgfile", str(t / "p.dbg"), str(t / "p.o"), str(t / "q.o")], check=True)
    return R.far_findings(R.Dbg(R.load_dbg(t / "p.dbg")))


def _tags(found):
    lines = PROGRAM.splitlines()
    out = set()
    for f in found:
        m = re.match(r"(\S+?):(\d+)", f)
        if m and m.group(1).endswith("p.s"):
            n = int(m.group(2))
            t = re.search(r"PLANT-([\w-]+)", lines[n - 1])
            out.add(t.group(1) if t else f"line {n}")
        else:
            out.add(f.split(":", 1)[0])
    return out


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    if not (shutil.which("ca65") and shutil.which("ld65")):
        pytest.skip("cc65 not on PATH")
    errors, dead, bare = _link(tmp_path_factory.mktemp("rom0"), other_g=True)
    return _tags(errors), _tags(dead), _tags(bare), errors


def test_the_gate_fires_on_every_planted_defect(planted):
    errors, _dead, _bare, raw = planted
    assert errors == {"near-jsr", "near-pointer", "near-table", "split-table", "far-jsr",
                      "macro-jsr", "import-jsr", "far-read", "rts-in-jsl", "jsl-to-rts",
                      "unnamed-reach"}, "\n".join(raw)


def test_a_macro_crossing_names_the_macro_body(planted):
    _errors, _dead, _bare, raw = planted
    macro = [e for e in raw if "(in a macro" in e]
    assert macro and all("p.s:7)" in e for e in macro), raw


def test_an_unreachable_read_is_noted_and_a_bare_override_refused(planted):
    _errors, dead, bare, _raw = planted
    assert dead == {"dead"}, dead
    assert len(bare) == 1, bare


def test_an_object_without_line_info_fails(tmp_path):
    """A1-2 / A1-7: the other object assembled without -g is not a blind spot."""
    if not (shutil.which("ca65") and shutil.which("ld65")):
        pytest.skip("cc65 not on PATH")
    errors, _dead, _bare = _link(tmp_path, other_g=False)
    assert any(e.startswith("CODE:") and "no line info" in e for e in errors), errors
    assert "import-jsr" in _tags(errors), errors     # the bytes still show the jsr


# -----------------------------------------------------------------------------
# audit-1's plants, in the real game source
# -----------------------------------------------------------------------------
TICK = "tick:\n    .a16\n    .i16\n    jsl tick_far\n    rts\n"
# (name, file, old, new, what the gate's output must name; None = ld65 refuses)
PLANTS = [
    ("P1 cross-bank jsr in a far body", "engine/features/fgt_hud/fgt_hud.asm",
     "    ldy #.loword(::fgth_s_of6)\n    jsl ::fgtt_puts_l",
     "    ldy #.loword(::fgth_s_of6)\n    jsr ::fgtt_puts", ["fgt_hud.asm", "crosses the bank line"]),
    ("P2 DB-relative read of a far table", "game/forge_gt/scenes/title.asm",
     "    cmp f:title_code, x", "    cmp a:title_code, x", ["title.asm", "far label title::title_code"]),
    ("P3 .word pointer in CODE to far code", "game/forge_gt/scenes/title.asm",
     TICK, TICK + "plant_tab:\n    .word tick_far\n", None),
    ("P4 split .lobytes / .hibytes table of far code", "game/forge_gt/scenes/title.asm",
     TICK, TICK + "plant_lo: .lobytes tick_far - 1\nplant_hi: .hibytes tick_far - 1\n",
     ["title.asm", "split byte table", "title::tick_far"]),
    ("P5 rts left at the end of a far body", "engine/features/fgt_fx/fgt_fx.asm",
     "    stz a:XD_SIDE\n    rtl\n", "    stz a:XD_SIDE\n    rts\n",
     ["fgt_fx.asm", "`rts` ends a routine entered by `jsl`"]),
    ("P6 far code jsr's a TAD routine directly", "game/forge_gt/scenes/title.asm",
     "    lda #SFX::menu_select\n    jsl tad_sfx_l", "    lda #SFX::menu_select\n    jsr ::Tad_QueueSoundEffect",
     ["title.asm", "::Tad_QueueSoundEffect"]),
    ("PA SM_SWITCH expanded in far code", "game/forge_gt/scenes/title.asm",
     "    jsl title_switch_l                  ; SM_SWITCH \"TITLE\", \"MENU\"\n    rep #$20",
     "    SM_SWITCH \"TITLE\", \"MENU\"\n    rep #$20",
     ["title.asm", "(in a macro, engine/features/scene_mgr/scene_mgr.asm"]),
    ("P8 far code jsl's a near routine that ends in rts", "game/forge_gt/scenes/title.asm",
     "    ldy #.loword(::str_press_start)\n    jsl ::fgtt_puts_l",
     "    ldy #.loword(::str_press_start)\n    jsl ::fgtt_puts",
     ["fgt_text.asm", "`rts` ends a routine entered by `jsl`", "title.asm"]),
    ("P9 .addr .loword() pointer in CODE to far code", "game/forge_gt/scenes/title.asm",
     TICK, TICK + "plant_tab:\n    .addr .loword(tick_far)\n",
     ["title.asm", "16-bit pointer", "title::tick_far"]),
]
# PA empties the thunk too: two expansions of one edge in one scope do not
# assemble (a ca65 `.defined` quirk), so the plant moves the switch rather
# than copying it.
PA_THUNK = ("    .i16\n    SM_SWITCH \"TITLE\", \"MENU\"\n    rtl", "    .i16\n    rtl")


@pytest.fixture(scope="module")
def shipped(built):
    """The ROM's md5 before the plants; after them every file is restored and
    the ROM rebuilt to the same md5."""
    md5 = hashlib.md5(ROM.read_bytes()).hexdigest()
    yield md5
    r = make("forge_gt")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert hashlib.md5(ROM.read_bytes()).hexdigest() == md5


@pytest.mark.parametrize("plant", PLANTS, ids=[p[0].split()[0] for p in PLANTS])
def test_each_audit_plant_turns_the_gate_red(shipped, plant):
    name, rel, old, new, expect = plant
    f = SUPERFORGE / rel
    orig = f.read_bytes()
    text = orig.decode()
    assert text.count(old) == 1, f"{name}: the plant's anchor moved in {rel}; update the plant"
    text = text.replace(old, new)
    if name.startswith("PA"):
        assert text.count(PA_THUNK[0]) == 1, f"{name}: the thunk's anchor moved"
        text = text.replace(*PA_THUNK)
    try:
        f.write_text(text)
        b = make("forge_gt")
        if expect is None:
            assert b.returncode != 0 and "Range error" in (b.stdout + b.stderr), \
                f"{name}: ld65 should refuse it\n{b.stdout[-1500:]}{b.stderr[-1500:]}"
            return
        assert b.returncode == 0, f"{name}: build failed\n{b.stdout[-1500:]}{b.stderr[-1500:]}"
        c = make("rom0-check")
        found = [ln for ln in c.stdout.splitlines() if ln.startswith("  FAR ")]
        assert c.returncode != 0, f"{name}: the gate stayed green\n{c.stdout}"
        assert any(all(x in ln for x in expect) for ln in found), \
            f"{name}: no finding names {expect}\n{c.stdout}"
    finally:
        f.write_bytes(orig)
        assert f.read_bytes() == orig
