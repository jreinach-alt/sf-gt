"""forge_gt — the audio banks (assets/fgt_audio/banks.json, tools/fgt/audio_banks.py).

runtime: ~1 min (one emulator session) plus a few seconds of static checks;
the compiler checks are skipped without the patched tad-compiler
(FGT_TAD_COMPILER, ~/toolchains/tad-sf/tad-compiler or on PATH).

What is read, and from where:

  residency      for every song, once the driver plays it: the audio CPU's
                 RAM (SpcRam) from $10E8, the common audio data. A song of the
                 old bank: byte for byte the int23 export's common data (the
                 committed assets/fgt_audio/export/tad_audio_data.bin, which
                 this branch does not link). A library song: every library
                 BRR its project names is in audio RAM byte for byte (the
                 committed files under assets/fgt_audio/library), and, with
                 the compiler, the whole of its bank's common data is
                 tad-compiler's. Each song is asked for through US_SONG_NEXT,
                 the game's own path (fgt_music_tick -> Tad_LoadSong), from
                 the menu.
  first note     the title's: the first frame after power-on that a music
                 voice (0-5) has a live envelope in the S-DSP, pinned at 95
                 (int23's) so the hook (2.8 s in) lands on the intro's
                 choreography (the fade-up at frame 260).
  front end      no title or menu code path can queue an effect whose sample
                 a front-end bank leaves out: read from the source (below).
  export         the committed banks_export is what the tool makes (with the
                 compiler); the library files are the README's checksums.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import audio_banks as AB  # noqa: E402

AUDIO = SUPERFORGE / "assets" / "fgt_audio"
COMMON_AT = AB.DRIVER_END
TITLE_FIRST_NOTE = 95             # frames after power-on (int23's)
HOOK_AFTER = 168                  # the hook's downbeat: 2.8 s into the song (NTSC)


def have_compiler():
    import os
    import shutil
    c = AB.compiler()
    return bool(shutil.which(c) or os.path.exists(c))


def song_ids():
    txt = (AUDIO / "export" / "tad_audio_enums.inc").read_text()
    body = txt.split(".enum Song", 1)[1].split(".endenum", 1)[0]
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"^\s*(\w+)\s*=\s*(\d+)", body, re.M)}


def int23_common() -> bytes:
    """The int23 export's common audio data (item 0 of its data table)."""
    asm = (AUDIO / "export" / "tad_audio_data.asm").read_text()
    b = (AUDIO / "export" / "tad_audio_data.bin").read_bytes()
    table = int(re.search(r"Tad_DataTable := __Tad_AudioData_0 \+ (\d+)", asm).group(1))
    code = int(re.search(r"\.sizeof\(LoadAudioData\) = (\d+)", asm).group(1))
    off = [int.from_bytes(b[table + 3 * i:table + 3 * i + 3], "little") - code for i in range(2)]
    return b[off[0]:off[1]]


def home_bank(song: str) -> dict:
    for b in AB.layout()["banks"]:
        if song in b["songs"]:
            return b
    raise AssertionError(song)


def library_brrs(song: str) -> list[Path]:
    """The library files a song's project names for the instruments its MML uses."""
    lay = AB.layout()
    d = lay.get("song_dirs", {}).get(song)
    if d is None:
        return []
    mml, used = AB.song_source(song, str(AUDIO / d))
    return sorted({Path(e["_abs"]).resolve() for _k, e in used.values()})


def brr_body(p: Path) -> bytes:
    """A library file's BRR blocks (a looped one carries a 2-byte loop header)."""
    b = p.read_bytes()
    return b[2:] if len(b) % 9 == 2 else b


# --------------------------------------------------------------------------
# static
# --------------------------------------------------------------------------
def test_the_library_files_are_the_readmes():
    readme = (AUDIO / "library" / "README.md").read_text()
    rows = dict(re.findall(r"^\| `([a-z_0-9]+\.brr)` \| [\d,]+ \| `([0-9a-f]{32})` \|", readme, re.M))
    files = sorted(p.name for p in (AUDIO / "library").glob("*.brr"))
    assert files and sorted(rows) == files
    for f in files:
        assert hashlib.md5((AUDIO / "library" / f).read_bytes()).hexdigest() == rows[f], f


def _scene_files():
    """{scene: set of source files its code can run}: the scene's own .asm and
    its features' (game.toml), plus the global features and main.asm."""
    import tomllib
    game = tomllib.loads((SUPERFORGE / "game" / "forge_gt" / "game.toml").read_text())

    def feat_files(f):
        return {p for p in (SUPERFORGE / "engine" / "features" / f).glob("*.asm")} | \
               {p for p in (SUPERFORGE / "engine" / "features" / f).glob("*.inc")}
    glob_files = {SUPERFORGE / "game" / "forge_gt" / "main.asm"}
    for f in game["globals"]:
        glob_files |= feat_files(f)
    out = {}
    for sc in game["scene"]:
        files = {SUPERFORGE / "game" / "forge_gt" / "scenes" / (sc["id"] + ".asm")} | glob_files
        for f in sc["features"]:
            files |= feat_files(f)
        out[sc["id"]] = files
    return out


def test_no_title_or_menu_code_can_queue_an_effect_a_front_end_bank_leaves_out():
    """The front-end banks (title, garage, results) hold no sample that only
    the race-only effects use (the engine voices, the rivals' pack, squeal,
    rumble). Read from the source:

    * every SFX::<race-only effect> is named only in files the race scene
      alone runs;
    * the engine-voice table (fgt_engine.inc) is included only there;
    * the engine and rival voices are queued (main.asm fgt_engine_send) from
      US_ENG_SFX / US_RIV_SFX while US_ENG_MODE / US_RIV_MODE is 1: only
      race-only files store those effect ids, and outside them every store to
      the two modes stores 0."""
    sfx_text = (AUDIO / "sound-effects.txt").read_text()
    assert set(AB.race_only_samples(sfx_text)) == {
        "engine_%s%s" % (f, v) for f in ("four", "v8", "flat", "six", "proto")
        for v in ("", "_t", "_x", "_tx")} | {"engine_pack", "squeal", "rumble"}
    uses = AB.effect_uses(sfx_text)
    for s in AB.race_only_samples(sfx_text):
        assert set(uses[s]) <= set(AB.RACE_ONLY_EFFECTS), s
    scenes = _scene_files()
    front = scenes["title"] | scenes["menu"]
    race_only = scenes["race"] - front
    every = {p for p in (SUPERFORGE / "game" / "forge_gt").rglob("*.asm")} | \
            {p for p in (SUPERFORGE / "engine" / "features").rglob("*.asm")} | \
            {p for p in (SUPERFORGE / "engine" / "features").rglob("*.inc")}
    names = "|".join(AB.RACE_ONLY_EFFECTS)
    pat = re.compile(r"SFX::(%s)\b" % names)
    main = SUPERFORGE / "game" / "forge_gt" / "main.asm"
    for p in every:
        code = "\n".join(ln.split(";", 1)[0] for ln in p.read_text(errors="replace").splitlines())
        if p == main:
            # fgt_engine_send's two equates (the rivals' block of effects),
            # which it uses only while US_RIV_MODE is 1 (set by race code)
            refs = re.findall(r"^(\w+)\s*=\s*SFX::(%s)\b" % names, code, re.M)
            assert sorted(refs) == [("FGT_RIV_FIRST", "rival_four"), ("FGT_RIV_PACK", "rival_pack")], refs
            assert len(pat.findall(code)) == 2
            continue
        if pat.search(code) or re.search(r'\.include\s+"fgt_engine\.inc"', code) or \
                re.search(r"\bsta\b[^\n]*\b(US_ENG_SFX|US_RIV_SFX)", code):
            assert p in race_only, f"{p.relative_to(SUPERFORGE)} names a race-only effect"
    for p in front:
        lines = [ln.split(";", 1)[0].strip() for ln in p.read_text(errors="replace").splitlines()]
        lines = [ln for ln in lines if ln]
        for i, ln in enumerate(lines):
            if re.match(r"(sta|stz)\b.*\b(US_ENG_MODE|US_RIV_MODE)", ln):
                if ln.startswith("stz"):
                    continue
                j = i - 1
                while j >= 0 and re.match(r"sta\b", lines[j]):
                    j -= 1
                assert lines[j] in ("lda #0", "lda #$00"), \
                    f"{p.relative_to(SUPERFORGE)}: {ln!r} after {lines[j]!r}"


def test_every_bank_fits_with_the_margin_and_the_export_is_the_tools():
    if not have_compiler():
        pytest.skip("no patched tad-compiler")
    import audio_banks_export as X
    for b, rows, out in AB.build_layout():
        for r in rows:
            assert r["free"] >= AB.MARGIN, (b["name"], r)
    assert X.verify_committed() == []


# --------------------------------------------------------------------------
# on the emulator
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def built():
    import fgt_drive as D
    D.build()


def test_the_titles_first_note_is_on_frame_95_and_the_hook_on_the_choreography(built):
    import fgt_drive as D
    from machine import MemoryType
    with D.Session() as s:
        first = None
        for f in range(1, 200):
            s.m.advance(1)
            r = s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128)
            if any(r[v * 16 + 8] > 0 for v in range(6)):
                first = f
                break
        ram = bytes(s.m.read_bytes(MemoryType.SpcRam, COMMON_AT, 65536 - COMMON_AT))
    assert first == TITLE_FIRST_NOTE, f"the title's first note on frame {first}"
    assert 257 <= first + HOOK_AFTER <= 263
    for p in library_brrs("title"):
        assert brr_body(p) in ram, f"{p.name} is not in audio RAM under the title"


def test_each_song_plays_over_its_banks_samples_in_audio_ram(built):
    import fgt_drive as D
    from machine import MemoryType
    W, A = MemoryType.SnesWorkRam, MemoryType.SpcRam
    ids = song_ids()
    old = int23_common()
    compiled = {}
    if have_compiler():
        for b, rows, out in AB.build_layout():
            compiled[b["name"]] = (Path(out) / "common.bin").read_bytes()
    order = ["race_a", "garage", "race_b", "results", "race_c", "title", "race_d", "win",
             "garage", "race_e", "lose", "race_f", "results"]
    seen = {}
    with D.Session() as s:
        s.g.pass_intro()
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        s.g.pick_driver(0)
        s.m.advance(200)
        for song in order:
            s.m.write_bytes(W, s.at("US_SONG_NEXT"), bytes([ids[song] + 1]))
            for _ in range(600):
                s.m.advance(1)
                b = s.m.read_bytes(W, s.at("ES_TAD_BSS"), 16)
                if s.u8("US_SONG_NEXT") == 0 and b[2] in (0x81, 0x82) and b[12] == ids[song]:
                    break
            else:
                raise AssertionError(f"{song} never played")
            seen[song] = bytes(s.m.read_bytes(A, COMMON_AT, 65536 - COMMON_AT))
    import audio_banks_export as X
    committed = X.load_committed()
    names = [b["name"] for b in committed["banks"]]
    for song, ram in seen.items():
        bank = home_bank(song)
        bi = names.index(bank["name"])
        common = committed["commons"][bi]
        data = committed["songs"][(ids[song], bi)]
        at = (COMMON_AT + len(common) + 1 & ~1) - COMMON_AT    # (the loader word-aligns it)
        assert ram[at:at + len(data)] == data, f"{song}: its data is not where the driver loads it"
        if bank.get("base_all"):
            assert ram[:len(old)] == old, f"{song}: audio RAM is not the old bank's common data"
            continue
        for p in library_brrs(song):
            assert brr_body(p) in ram, f"{song}: {p.name} is not in audio RAM"
        assert ram[:len(old)] != old, f"{song}: the old bank is loaded"
        if bank["name"] in compiled:
            c = compiled[bank["name"]]
            assert ram[:len(c)] == c, f"{song}: audio RAM is not bank {bank['name']}'s common data"
