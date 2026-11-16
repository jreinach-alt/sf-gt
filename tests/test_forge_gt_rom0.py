"""forge_gt (SUPERFORGE GT) — the first code bank's headroom, and the far bank's rules.

runtime: ~30 s (one `make forge_gt`; the rest assembles a few lines). No console.

  the headroom   ROM0 ($80:8000) keeps at least FGT_ROM0_MARGIN bytes free, read
                 from the link map ld65 wrote beside the ROM (make rom0-check)
  the far bank   the title and the race's arm routines are in FARCODE ($FE), and
                 the build's own debug info shows no jsr / jmp across the bank
                 line and no DB-relative read of a far label
  the gate       the checker FIRES: a planted cross-bank jsr, a planted DB-
                 relative read of a far table, a planted near pointer to far
                 code and a bare override each fail it; a reasoned override
                 and an unreachable routine do not
"""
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
CFG = SUPERFORGE / "vendor" / "rom" / "lorom_4m.cfg"
MARGIN = int(re.search(r"^FGT_ROM0_MARGIN \?= (\d+)", (SUPERFORGE / "Makefile").read_text(),
                       re.M).group(1))


@pytest.fixture(scope="module")
def built():
    r = subprocess.run(["make", "forge_gt"], cwd=SUPERFORGE, capture_output=True, text=True)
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
.segment "CODE"
near_sub:
    rts
near_tab:
    .word 1, 2
entry:
    jsl far_sub
    jsr far_sub                 ; PLANT-near-jsr
    lda #.loword(far_tab)       ; PLANT-near-pointer
    rts
near_jump:
    .word .loword(far_sub)      ; PLANT-near-table
.segment "FARCODE"
far_sub:
    jsr near_sub                ; PLANT-far-jsr
    lda a:near_tab              ; (near data with DB = 0: fine)
    lda f:far_tab, x            ; (a long read: fine)
    lda a:far_tab, x            ; PLANT-far-read
    lda a:far_tab, y            ; FAR-LINT: ok — the caller set DB to the table's bank
    jsr far_two                 ; (inside the far bank: fine)
    jsr bare_case
    rtl
far_two:
    rts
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


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    if not (shutil.which("ca65") and shutil.which("ld65")):
        pytest.skip("cc65 not on PATH")
    t = tmp_path_factory.mktemp("rom0")
    (t / "p.s").write_text(PROGRAM)
    (t / "p.cfg").write_text(CFG2)
    subprocess.run(["ca65", "--cpu", "65816", "-g", "-o", str(t / "p.o"), str(t / "p.s")], check=True)
    subprocess.run(["ld65", "-C", str(t / "p.cfg"), "-o", str(t / "p.bin"), "-m", str(t / "p.map"),
                    "--dbgfile", str(t / "p.dbg"), str(t / "p.o")], check=True)
    errors, dead, bare = R.far_findings(R.Dbg(R.load_dbg(t / "p.dbg")))
    lines = PROGRAM.splitlines()

    def tags(found):
        out = set()
        for f in found:
            n = int(re.match(r".*?:(\d+):", f).group(1))
            m = re.search(r"PLANT-([\w-]+)", lines[n - 1])
            out.add(m.group(1) if m else f"line {n}")
        return out
    return tags(errors), tags(dead), tags(bare)


def test_the_gate_fires_on_every_planted_crossing(planted):
    errors, _dead, _bare = planted
    assert errors == {"near-jsr", "near-pointer", "near-table", "far-jsr", "far-read"}, errors


def test_an_unreachable_read_is_noted_and_a_bare_override_refused(planted):
    _errors, dead, bare = planted
    assert dead == {"dead"}, dead
    assert len(bare) == 1, bare
