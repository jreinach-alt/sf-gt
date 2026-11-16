"""forge_gt_silent — SUPERFORGE GT's CAPTURE-ONLY build: every song silent,
every sound effect real (trailer footage; never the shipping ROM).

runtime: a second for the mapping; with the patched tad-compiler on PATH (or
FGT_TAD_COMPILER), `make forge_gt_silent` and one emulator session on the
title and the menu (~30 s).

The mapping is checked on the capture copy tools/fgt/silent_music.py writes,
read back and re-parsed: every instrument a song names is on the silent
sample, every instrument an effect names is on a real one (a shared
instrument split), the songs and the effects and their order are the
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

import silent_music as SM  # noqa: E402

AUDIO = SUPERFORGE / "assets" / "fgt_audio"
COMPILER = os.environ.get("FGT_TAD_COMPILER") or shutil.which("tad-compiler")
ROM = SUPERFORGE / "build" / "forge_gt_silent.sfc"


@pytest.fixture(scope="module")
def copy(tmp_path_factory):
    proj = SM.load()
    p = SM.plan(proj)
    out = tmp_path_factory.mktemp("fgt_silent")
    path = SM.make_copy(proj, p, str(out))
    return proj, p, json.loads(Path(path).read_text()), out


def test_every_song_instrument_is_silent_and_every_effect_instrument_real(copy):
    proj, p, cp, out = copy
    entries = {e["name"]: e for e in cp["instruments"] + cp["samples"]}
    songs = SM.song_uses(cp, str(out))           # re-parsed from the copy
    sfx = SM.sfx_uses(cp, str(out))
    assert songs and sfx
    for name in songs:
        assert entries[name]["source"] == SM.SILENT_WAV, name
    for name in sfx:
        src = entries[name]["source"]
        assert src != SM.SILENT_WAV, name
        assert (out / src).resolve().is_file(), (name, src)
    # a shared instrument is split: the songs keep the name (silent), the
    # effects name the copy (real), and nothing the songs use is left real
    for name in p["split"]:
        assert name not in sfx and name + SM.SPLIT_SUFFIX in sfx, name
    assert set(p["silenced"]) | set(p["split"]) == set(songs)
    assert not set(songs) & set(sfx)
    # the effects' instruments are the committed ones (or their split copies)
    orig_sfx = SM.sfx_uses(proj)
    assert {n[:-len(SM.SPLIT_SUFFIX)] if n.endswith(SM.SPLIT_SUFFIX) and
            n[:-len(SM.SPLIT_SUFFIX)] in p["split"] else n for n in sfx} == set(orig_sfx)


def test_the_songs_and_the_effects_are_the_committed_projects(copy):
    proj, p, cp, out = copy
    assert [s["name"] for s in cp["songs"]] == [s["name"] for s in proj["songs"]]
    for k in ("high_priority_sound_effects", "sound_effects", "low_priority_sound_effects",
              "default_sfx_flags"):
        assert cp[k] == proj[k], k
    # the copy's song sources ARE the committed MML (nothing rewritten there)
    for a, b in zip(cp["songs"], proj["songs"]):
        assert (out / a["source"]).resolve() == (AUDIO / b["source"]).resolve()
    with open(out / SM.SILENT_WAV, "rb") as f:
        import wave
        with wave.open(f) as w:
            assert w.readframes(w.getnframes()) == b"\0\0" * SM.SILENT_LEN


@pytest.fixture(scope="module")
def built():
    if not COMPILER:
        pytest.skip("no patched tad-compiler (assets/fgt_audio/README.md); set FGT_TAD_COMPILER")
    r = subprocess.run(["make", "forge_gt_silent", "FGT_TAD_COMPILER=" + COMPILER],
                       cwd=SUPERFORGE, capture_output=True, text=True)
    assert r.returncode == 0, f"make forge_gt_silent failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}"
    return SUPERFORGE / "build" / "fgt_silent"


def test_the_capture_export_keeps_the_ids_and_drops_the_song_samples(built):
    exp = built / "export"
    assert (exp / "tad_audio_enums.inc").read_bytes() == \
        (AUDIO / "export" / "tad_audio_enums.inc").read_bytes()
    assert (exp / "tad_audio_data.bin").stat().st_size < \
        (AUDIO / "export" / "tad_audio_data.bin").stat().st_size
    assert ROM.is_file() and ROM.stat().st_size == (SUPERFORGE / "build" / "forge_gt.sfc").stat().st_size


def test_on_the_title_the_music_is_silent_and_in_the_menu_the_blips_sound(built):
    import fgt_drive as D
    from machine import MemoryType
    cp = json.loads((built / "fgt.terrificaudio").read_text())
    entries = cp["instruments"] + cp["samples"]
    silent = {i for i, e in enumerate(entries) if e["source"] == SM.SILENT_WAV}
    menu = {i for i, e in enumerate(entries) if e["name"] in ("sine", "bell_sfx")}

    def voices(s):
        r = s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128)
        return [(r[v * 16 + 4], r[v * 16 + 8], r[v * 16 + 9]) for v in range(8)]

    old = D.ROM
    D.ROM = ROM
    try:
        with D.Session() as s:
            s.g.pass_intro(at=60)
            title = []
            for _ in range(240):
                s.m.advance(1)
                title.append(voices(s))
            s.g.tap("start")
            s.g.wait_scene(1)
            blips = []
            for i in range(8):
                s.m.advance(1, pad1={"down" if i % 2 == 0 else "up": True})
                for _ in range(15):
                    blips.append(voices(s))
                    s.m.advance(1)
    finally:
        D.ROM = old
    live = [(src, out) for f in title for (src, env, out) in f[:6] if env > 0]
    assert len(live) > 240, f"the title song's voices were live on {len(live)} voice-frames"
    assert all(src in silent for src, _ in live), "a music voice played a real sample"
    assert all(out == 0 for _, out in live), "a music voice output a sample"
    heard = sum(1 for f in blips for (src, env, out) in f if src in menu and env > 0 and out != 0)
    assert heard >= 8, f"the menu blips sounded on {heard} voice-frames"
