"""forge_gt_silent — SUPERFORGE GT's CAPTURE-ONLY build: every song silent,
every sound effect real (trailer footage; never the shipping ROM).

runtime: a few seconds for the mapping; with the patched tad-compiler
(FGT_TAD_COMPILER, ~/toolchains/tad-sf/tad-compiler or on PATH), `make
forge_gt_silent` and one emulator session on the title and the menu (~30 s).

The mapping is checked on the capture banks tools/fgt/audio_banks.py writes
(`export --silent`), read back and re-parsed: in every bank every instrument
a song's `@` lines name is on the silent sample, every instrument an effect
names is on a real one (a name both use split: the effects' copy
`<name>_sfx`), the songs are the layout's and the effects and their order the
committed project's. The emulator check reads the S-DSP: on the title the
music voices key on (live envelopes) and output nothing (OUTX 0 every
frame); in the menu, the menu blips do sound.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
sys.path.insert(0, str(SUPERFORGE / "tests"))

import audio_banks as AB  # noqa: E402

AUDIO = SUPERFORGE / "assets" / "fgt_audio"
COMPILER = AB.compiler()
HAVE_COMPILER = bool(shutil.which(COMPILER) or os.path.exists(COMPILER))
ROM = SUPERFORGE / "build" / "forge_gt_silent.sfc"
SILENT_SRC = "src/%s.wav" % AB.SILENT


@pytest.fixture(scope="module")
def banks():
    if not HAVE_COMPILER:
        pytest.skip("no patched tad-compiler (assets/fgt_audio/README.md); set FGT_TAD_COMPILER")
    return AB.build_layout(silent=True)


def test_every_song_instrument_is_silent_and_every_effect_instrument_real(banks):
    base = AB.base_project()
    sfx_committed = open(AUDIO / base["sound_effect_file"]).read()
    for b, rows, out in banks:
        proj = json.loads((Path(out) / "fgt.terrificaudio").read_text())
        entries = {e["name"]: e for e in proj["instruments"] + proj["samples"]}
        sfx = AB.effect_uses((Path(out) / "sound-effects.txt").read_text())
        songs = set()
        for s in proj["songs"]:
            songs |= set(AB.mml_instruments(str(Path(out) / s["source"])))
        assert songs and sfx, b["name"]
        for name in songs:
            assert entries[name]["source"] == SILENT_SRC, (b["name"], name)
        for name in sfx:
            src = entries[name]["source"]
            assert src != SILENT_SRC, (b["name"], name)
            assert (Path(out) / src).is_file(), (b["name"], name, src)
        assert not songs & set(sfx), b["name"]
        # the effects' instruments are the committed ones (or split copies /
        # the front-end banks' absent block)
        names = {n[:-len(AB.SFX_SUFFIX)] if n.endswith(AB.SFX_SUFFIX) else n for n in sfx}
        want = set(AB.effect_uses(sfx_committed))
        if b["effects"] == "front":
            want = (want - set(AB.race_only_samples(sfx_committed))) | {AB.ABSENT}
        assert names == want, b["name"]


def test_the_songs_and_the_effects_are_the_layouts_and_the_committed_projects(banks):
    base = AB.base_project()
    lay = AB.layout()
    for (b, rows, out), lb in zip(banks, lay["banks"]):
        proj = json.loads((Path(out) / "fgt.terrificaudio").read_text())
        assert [s["name"] for s in proj["songs"]] == AB.bank_song_names(lb)
        for k in ("high_priority_sound_effects", "sound_effects", "low_priority_sound_effects",
                  "default_sfx_flags"):
            assert proj[k] == base[k], (b["name"], k)
    import wave
    with wave.open(str(Path(banks[0][2]) / SILENT_SRC)) as w:
        assert w.readframes(w.getnframes()) == b"\0\0" * 16


@pytest.fixture(scope="module")
def built():
    if not HAVE_COMPILER:
        pytest.skip("no patched tad-compiler (assets/fgt_audio/README.md); set FGT_TAD_COMPILER")
    r = subprocess.run(["make", "forge_gt_silent", "FGT_TAD_COMPILER=" + COMPILER],
                       cwd=SUPERFORGE, capture_output=True, text=True)
    assert r.returncode == 0, f"make forge_gt_silent failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}"
    return SUPERFORGE / "build" / "fgt_silent"


def test_the_capture_export_keeps_the_ids_and_drops_the_song_samples(built):
    rep = json.loads((built / "report.json").read_text())
    ship = json.loads((AUDIO / "banks_export" / "report.json").read_text())
    assert [(b["name"], b["songs"]) for b in rep["banks"]] == [(b["name"], b["songs"]) for b in ship["banks"]]
    assert rep["rom_bytes"] < ship["rom_bytes"]
    assert ROM.is_file() and ROM.stat().st_size == (SUPERFORGE / "build" / "forge_gt.sfc").stat().st_size


def test_on_the_title_the_music_is_silent_and_in_the_menu_the_blips_sound(built):
    import fgt_drive as D
    from machine import MemoryType

    def voices(s):
        r = s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128)
        return [(r[v * 16 + 4], r[v * 16 + 8], r[v * 16 + 9]) for v in range(8)]

    old, old_md5 = D.ROM, D.BUILT_MD5
    D.ROM, D.BUILT_MD5 = ROM, None          # (another module's build check is the shipping ROM's)
    try:
        with D.Session() as s:
            s.g.pass_intro(at=60)
            title = []
            for _ in range(240):
                s.m.advance(1)
                title.append(voices(s))
            s.g.tap("start")
            s.g.wait_scene(1)
            s.m.advance(200)                  # the menu bank's reload
            blips = []
            for i in range(8):
                s.m.advance(1, pad1={"down" if i % 2 == 0 else "up": True})
                for _ in range(15):
                    blips.append(voices(s))
                    s.m.advance(1)
    finally:
        D.ROM, D.BUILT_MD5 = old, old_md5
    live = [out for f in title for (src, env, out) in f[:6] if env > 0]
    assert len(live) > 240, f"the title song's voices were live on {len(live)} voice-frames"
    assert all(out == 0 for out in live), "a music voice output a sample"
    heard = sum(1 for f in blips for (src, env, out) in f[6:] if env > 0 and out != 0)
    assert heard >= 8, f"the menu blips sounded on {heard} voice-frames"
