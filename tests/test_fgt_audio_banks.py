"""forge_gt — the audio banks (assets/fgt_audio/banks.json, tools/fgt/audio_banks.py).

runtime: ~2 min (two emulator sessions) plus a few seconds of static checks;
the compiler checks are skipped without the patched tad-compiler
(FGT_TAD_COMPILER, ~/toolchains/tad-sf/tad-compiler or on PATH).

What is read, and from where:

  residency      every song and every race bank's own win / lose sting
                 (banks.json: 3 front-end songs, 12 race songs, 24 stings
                 since the music fold), once the driver plays each: the audio CPU's RAM
                 (SpcRam) from $10E8: the bank's common data (the committed
                 export's, and with the compiler the compiler's), every
                 library BRR the bank's version of the song names (the
                 committed files under assets/fgt_audio/library), and the
                 song's data where the driver loads it. Asked for through
                 US_SONG_NEXT, the game's own path (fgt_music_tick ->
                 Tad_LoadSong), from the menu. A sting asked for in its race's
                 bank never reloads (the loader's states, the bank, the bytes).
  first note     the title's: the first frame after power-on that a music
                 voice (0-5) has a live envelope in the S-DSP, pinned at 95
                 (int23's) so the hook (2.8 s in) lands on the intro's
                 choreography (the fade-up at frame 260).
  front end      no title or menu code path can queue an effect whose sample
                 a front-end bank leaves out: read from the source (below).
  front-end      (audit-1 A1-1; transitions: the LOADING card) every
  reloads        front-end bank change (title -> DRIVERS, EXIT TO MENU,
                 race -> RESULTS, RESULTS -> the ending, the ending ->
                 HOME), one session: the loader's common-data states and
                 the bank byte (a bank reload, not a song's), SCREENSHOTS of
                 the hold (the card: its word, its lines, moving), and the
                 effect voices' envelopes in the
                 S-DSP (ENVX) after a menu key 5 and 25 frames past the
                 fade-in: they must key on (round 2 was silent ~80 frames).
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


def home_bank(song: str) -> dict:
    for b in AB.layout()["banks"]:
        if song in AB.bank_song_names(b):
            return b
    raise AssertionError(song)


def library_brrs(song: str) -> list[Path]:
    """The library BRR files a song's project names for the instruments its
    MML uses (its .wav voices are encoded by the compiler: wav_voices)."""
    lay = AB.layout()
    d = lay.get("song_dirs", {}).get(song)
    if d is None:
        return []
    mml, used = AB.song_source(song, str(AUDIO / d))
    return sorted({Path(e["_abs"]).resolve() for _k, e in used.values() if e["_abs"].endswith(".brr")})


def wav_voices(song: str) -> dict:
    """{instrument name: its .wav source} for the instruments a song's MML
    uses whose source is a wav (the title's derived library voices, int24,
    and the game's own samples it plays)."""
    lay = AB.layout()
    d = lay.get("song_dirs", {}).get(song)
    if d is None:
        return {}
    mml, used = AB.song_source(song, str(AUDIO / d))
    return {n: Path(e["_abs"]).resolve() for n, (_k, e) in used.items() if e["_abs"].endswith(".wav")}


def brr_body(p: Path) -> bytes:
    """A library file's BRR blocks (a looped one carries a 2-byte loop header)."""
    b = p.read_bytes()
    return b[2:] if len(b) % 9 == 2 else b


def brr_decode(ram: bytes, at: int, limit: int = 20000) -> list[int]:
    """The samples of the BRR at audio-RAM address `at`, to its end block
    (fullsnes "SNES APU DSP BRR Samples": shift, filters 0-3, 15-bit)."""
    out, p1, p2 = [], 0, 0
    for _ in range(limit):
        h = ram[at]
        shift, filt = h >> 4, (h >> 2) & 3
        for byte in ram[at + 1:at + 9]:
            for nib in (byte >> 4, byte & 15):
                n = nib - 16 if nib & 8 else nib
                v = (n << shift) >> 1 if shift <= 12 else (-2048 if n < 0 else 0)
                if filt == 1:
                    v += p1 + (-p1 >> 4)
                elif filt == 2:
                    v += (p1 << 1) + ((-(p1 * 3)) >> 5) - p2 + (p2 >> 4)
                elif filt == 3:
                    v += (p1 << 1) + ((-(p1 * 13)) >> 6) - p2 + ((p2 * 3) >> 4)
                v = max(-32768, min(32767, v))
                v = ((v & 0x7FFF) ^ 0x4000) - 0x4000        # (15-bit, as the DSP keeps it)
                out.append(v)
                p2, p1 = p1, v
        at += 9
        if h & 1:
            return out
    raise AssertionError("no end block")


def wav_pcm(p: Path) -> list[int]:
    import struct
    import wave
    with wave.open(str(p)) as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2, p
        raw = w.readframes(w.getnframes())
    return list(struct.unpack("<%dh" % (len(raw) // 2), raw))


def wav_voice_in_ram(ram_from_0: bytes, dsp: bytes, srcn: int, wav: Path) -> float:
    """The correlation of the BRR the S-DSP's source directory names for
    `srcn` (DIR = DSP $5D) with the wav it was encoded from, best over a few
    samples' offset. An encoding of that wav reads ~1.0; another sample, or
    another sample's bytes, far lower."""
    d = dsp[0x5D] << 8
    start = ram_from_0[d + srcn * 4] | ram_from_0[d + srcn * 4 + 1] << 8
    got = brr_decode(ram_from_0, start)
    want = wav_pcm(wav)
    best = 0.0
    for off in range(0, 33):
        a, b = got[off:], want
        n = min(len(a), len(b))
        if n < 64:
            continue
        a, b = a[:n], b[:n]
        ma, mb = sum(a) / n, sum(b) / n
        sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        saa = sum((x - ma) ** 2 for x in a)
        sbb = sum((y - mb) ** 2 for y in b)
        if saa and sbb:
            best = max(best, sab / (saa * sbb) ** 0.5)
    return best


WAV_CORR = 0.98                    # an encoded wav against its source (BRR is lossy)


# --------------------------------------------------------------------------
# static
# --------------------------------------------------------------------------
def test_the_library_files_are_the_readmes():
    """Every file under assets/fgt_audio/library -- the swap's BRRs, the
    title's library copies (src/) and the voices derived from them (lib_*.wav,
    int24) -- has its README row, and is held to its checksum."""
    lib = AUDIO / "library"
    readme = (lib / "README.md").read_text()
    rows = dict(re.findall(r"^\| `([a-z_0-9/]+\.(?:brr|wav))` \| [\d,]+ \| `([0-9a-f]{32})` \|", readme, re.M))
    files = sorted(str(p.relative_to(lib)) for p in lib.rglob("*") if p.suffix in (".brr", ".wav"))
    assert files and sorted(rows) == files
    for f in files:
        assert hashlib.md5((lib / f).read_bytes()).hexdigest() == rows[f], f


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
        ram0 = bytes(s.m.read_bytes(MemoryType.SpcRam, 0, 65536))
        dsp = bytes(s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128))
    ram = ram0[COMMON_AT:]
    assert first == TITLE_FIRST_NOTE, f"the title's first note on frame {first}"
    assert 257 <= first + HOOK_AFTER <= 263
    for p in library_brrs("title"):
        assert brr_body(p) in ram, f"{p.name} is not in audio RAM under the title"
    # (int24) the title's voices are wavs: each read back through the S-DSP's
    # source directory and held to its file
    srcn = AB.bank_srcn("title")
    voices = wav_voices("title")
    assert voices
    for name, p in voices.items():
        c = wav_voice_in_ram(ram0, dsp, srcn[name], p)
        assert c >= WAV_CORR, f"{name} ({p.name}): source {srcn[name]} reads {c:.3f} against its wav"


def bank_library_brrs(bank: dict, song: str) -> list[Path]:
    """The library files a bank's version of `song` names (its @ lines)."""
    lay = AB.layout()
    for e in bank["songs"]:
        name, d, m = AB.layout_song(lay, e)
        if name == song and d is not None:
            _mml, used = AB.song_source(name, d, m)
            return sorted({Path(e2["_abs"]).resolve() for _k, e2 in used.values()
                           if "/library/" in e2["_abs"] and e2["_abs"].endswith(".brr")})
    return []


def bank_library_wavs(bank: dict, song: str) -> dict:
    """{instrument: wav} for the library voices a bank's version of `song`
    names that are wavs (the title's derived voices, int24)."""
    lay = AB.layout()
    for e in bank["songs"]:
        name, d, m = AB.layout_song(lay, e)
        if name == song and d is not None:
            _mml, used = AB.song_source(name, d, m)
            return {n: Path(e2["_abs"]).resolve() for n, (_k, e2) in used.items()
                    if "/library/" in e2["_abs"] and e2["_abs"].endswith(".wav")}
    return {}


def test_each_song_plays_over_its_banks_samples_in_audio_ram(built):
    """Every song and every race bank's own `win` and `lose` (each race bank
    of banks.json: since the music fold twelve, race_a..race_f and the new
    circuits' race_g..race_k and race_m), each asked for through US_SONG_NEXT
    (the game's own path), read
    in the audio CPU's RAM once the driver plays it: the bank's common data
    (the compiler's, with the compiler; else the committed export's), every
    library BRR the bank's version of the song names, and the song's data
    where the driver loads it. A race song reloads its own bank; its stings,
    asked for after it, NEVER reload: the S-CPU's loader state never enters
    the common-data states, the bank does not change, and the common data in
    audio RAM is the same bytes before and after."""
    import fgt_drive as D
    from machine import MemoryType
    W, A = MemoryType.SnesWorkRam, MemoryType.SpcRam
    ids = song_ids()
    import audio_banks_export as X
    committed = X.load_committed()
    banks = committed["banks"]
    names = [b["name"] for b in banks]
    compiled = {}
    if have_compiler():
        for b, rows, out in AB.build_layout():
            compiled[b["name"]] = (Path(out) / "common.bin").read_bytes()
    plan = []                                     # (song, the bank it must play in, a sting?)
    race_banks = [b["name"] for b in banks if b["effects"] == "race"]
    assert race_banks[:6] == ["race_a", "race_b", "race_c", "race_d", "race_e", "race_f"], race_banks
    for r in race_banks:
        plan += [(r, r, False), ("win", r, True), ("lose", r, True)]
        if r == "race_c":
            plan += [("title", "title", False)]
        if r == "race_e":
            plan += [("garage", "menu", False), ("results", "menu", False)]
    seen = []
    with D.Session() as s:
        s.g.pass_intro()
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        s.g.pick_driver(0)
        s.m.advance(200)
        for song, bank, sting in plan:
            before = bytes(s.m.read_bytes(A, COMMON_AT, 65536 - COMMON_AT))
            bank0 = s.m.read_bytes(W, s.at("ES_TAD_BANKS"), 1)[0]
            s.m.write_bytes(W, s.at("US_SONG_NEXT"), bytes([ids[song] + 1]))
            states = set()
            for _ in range(600):
                s.m.advance(1)
                b = s.m.read_bytes(W, s.at("ES_TAD_BSS"), 16)
                states.add(b[2])
                if s.u8("US_SONG_NEXT") == 0 and b[2] in (0x81, 0x82) and b[12] == ids[song]:
                    break
            else:
                raise AssertionError(f"{song} in bank {bank} never played")
            ram0 = bytes(s.m.read_bytes(A, 0, 65536))
            ram = ram0[COMMON_AT:]
            dsp = bytes(s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128))
            bank1 = s.m.read_bytes(W, s.at("ES_TAD_BANKS"), 1)[0]
            seen.append((song, bank, sting, ram, before, bank0, bank1, states, ram0, dsp))
    assert len(seen) == 3 + 3 * len(race_banks)  # the front end's three + a race song and two stings a race bank
    srcns = {}
    for song, bank, sting, ram, before, bank0, bank1, states, ram0, dsp in seen:
        bi = names.index(bank)
        assert bank1 == bi, f"{song}: bank {bank1} loaded, not {bank} ({bi})"
        common = committed["commons"][bi]
        assert ram[:len(common)] == common, f"{song}: audio RAM is not bank {bank}'s common data"
        if bank in compiled:
            assert ram[:len(compiled[bank])] == compiled[bank], f"{song}: not the compiler's {bank}"
        data = committed["songs"][(ids[song], bi)]
        at = (COMMON_AT + len(common) + 1 & ~1) - COMMON_AT    # (the loader word-aligns it)
        assert ram[at:at + len(data)] == data, f"{song} in {bank}: its data is not where the driver loads it"
        brrs = bank_library_brrs(banks[bi], song)
        wavs = bank_library_wavs(banks[bi], song)
        assert brrs or wavs, f"{song} in {bank}: no library voice found"
        for p in brrs:
            assert brr_body(p) in ram, f"{song} in {bank}: {p.name} is not in audio RAM"
        if wavs:
            srcn = srcns.setdefault(bank, AB.bank_srcn(bank))
            for name, p in wavs.items():
                c = wav_voice_in_ram(ram0, dsp, srcn[name], p)
                assert c >= WAV_CORR, f"{song} in {bank}: {name} ({p.name}) reads {c:.3f} against its wav"
        if sting:
            # the race bank was loaded by the race song just before: no reload
            assert bank0 == bi, f"{song}: asked for from bank {bank0}, not {bank}"
            assert not states & {0x7B, 0x7D}, f"{song} in {bank}: the common data was reloaded ({states})"
            assert before[:len(common)] == ram[:len(common)], f"{song} in {bank}: the common data changed"


# --------------------------------------------------------------------------
# the front end's bank reloads: behind the black, and the menu's effects play
# --------------------------------------------------------------------------
TAD_COMMON = (0x7B, 0x7D)           # tad-audio.s TadState: WAITING_FOR_LOADER_COMMON, LOADING_COMMON_AUDIO_DATA
TAD_PLAYING = (0x81, 0x82)          # PLAYING_SFX, PLAYING
FX_VOICES = (6, 7)                  # the S-DSP voices of the driver's two effect channels
PROBE_AFTER = (5, 25)               # frames after the new screen's fade-in ends (audit-1 A1-1's probe)
PROBE_WINDOW = 12                   # frames from the press in which the effect must key on
HOLD_SHOT = 20                      # the screenshot of the hold: this many frames into the common data


_FX_SRCN = {}


def fx_srcns(bank_name: str) -> set:
    """The S-DSP source numbers of a bank's effect samples (an effect's
    renamed copy, `<name>_sfx`, under its bank name)."""
    if bank_name not in _FX_SRCN:
        srcn = AB.bank_srcn(bank_name)
        used = AB.effect_uses((AUDIO / "sound-effects.txt").read_text())
        out = set()
        for name in used:
            for n in (name + AB.SFX_SUFFIX, name):
                if n in srcn:
                    out.add(srcn[n])
                    break
        _FX_SRCN[bank_name] = out
    return _FX_SRCN[bank_name]


def fx_env(s) -> int:
    """The larger envelope (ENVX) of the effect voices that are playing an
    EFFECT's sample (their source number one of the loaded bank's effect
    samples). The song may sound on the same voices (channels G and H, which
    an effect ducks: int24's title writes on both), so a live envelope alone
    is not an effect."""
    from machine import MemoryType
    r = s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128)
    fx = fx_srcns(AB.layout()["banks"][s.u8("ES_TAD_BANKS")]["name"])
    return max((r[v * 16 + 8] for v in FX_VOICES if r[v * 16 + 4] in fx), default=0)


def tad_state(s) -> int:
    return s.u8("ES_TAD_BSS", None, 2)


def screen_settled(s) -> bool:
    """The scene manager running the scene (phase 0), no page reload pending,
    and the fade idle AT FULL BRIGHTNESS (level 15): the new screen's fade-in
    is over. (int24) The level matters: menu_load clears US_MRELOAD before
    its uploads and before the menu arms the fade-in, so on a frame that
    lands inside them the fade is idle at level 0, the screen still black.
    The title's smaller bank finishes its reload on such a frame, and the
    probe then ran during the fade-in, while the driver was still starting
    the song and held the effects back."""
    return (s.u8("ES_SM_CTL", None, 2) == 0 and s.u8("ES_FADE_CTL", None, 1) == 0
            and s.u8("ES_FADE_CTL", None, 0) == 15 and s.u16("US_MRELOAD", "menu") == 0)


CARD_TEXT = (80, 100, 180, 115)     # the picture's box round the word LOADING (text row 13, columns 12..18)


def card_shot(s, what: str, shots: Path):
    """Two screenshots of the hold, a frame apart: the LOADING card (scenes/
    menu.asm mn_card_arm). The word drawn (white pixels in CARD_TEXT); the
    lines there (outside the word's box, at least two colours, none of them
    the word's white: the panel and its dashes); and moving (the two frames
    differ outside the word's box, the word's white pixels the same)."""
    a = s.screenshot(shots / f"hold_{what}_a.png")
    b = s.screenshot(shots / f"hold_{what}_b.png")
    def white(img):
        return {i for i, p in enumerate(img.convert("L").crop(CARD_TEXT).tobytes()) if p > 200}
    word = white(a)
    assert len(word) >= 100, f"{what}: no LOADING on the hold ({len(word)} white pixels in its box)"
    top = (0, 0, 256, CARD_TEXT[1] - 4)
    cols = {c for _, c in a.crop(top).getcolors(65536)}
    assert len(cols) >= 2 and max(sum(c) for c in cols) < 600, \
        f"{what}: the hold's lines are not there (colours above the word: {sorted(cols)[:8]})"
    assert a.crop(top).tobytes() != b.crop(top).tobytes(), f"{what}: the hold's lines did not move"
    assert white(b) == word, f"{what}: the word moved"


def through_bank_reload(s, what: str, shots: Path):
    """From the frame a front-end transition was set off, frame by frame
    until its new screen's fade-in has ended. It must be a BANK reload (the
    loader in its common-data states, the bank byte changed); the LOADING
    card must be up while the common data loads (screenshots HOLD_SHOT
    frames into it: card_shot); and the song must be playing once the
    screen is up."""
    bank0 = s.u8("ES_TAD_BANKS")
    common, shot = 0, False
    for _ in range(1500):
        s.m.advance(1)
        st = tad_state(s)
        if st in TAD_COMMON:
            common += 1
            if common == HOLD_SHOT:
                card_shot(s, what, shots)
                shot = True
        if common and st in TAD_PLAYING and screen_settled(s):
            break
    else:
        raise AssertionError(f"{what}: the new screen never settled")
    assert common >= HOLD_SHOT and shot, f"{what}: no bank reload ({common} frames in the loader's common-data states)"
    assert s.u8("ES_TAD_BANKS") != bank0, f"{what}: the bank did not change"


def fx_state(s) -> list:
    """(voice, source number, ENVX) of the effect voices, for messages."""
    from machine import MemoryType
    r = s.m.read_bytes(MemoryType.SpcDspRegisters, 0, 128)
    return [(v, r[v * 16 + 4], r[v * 16 + 8]) for v in FX_VOICES]


def effects_play_at_once(s, what: str, key: str):
    """The probe: `key` (a menu sound) pressed PROBE_AFTER frames after the
    fade-in ended; an effect must key on (an effect voice's envelope up from
    rest in the S-DSP on one of the bank's effect samples: fx_env) within
    PROBE_WINDOW frames of each press."""
    t = 0
    for after in PROBE_AFTER:
        s.m.advance(after - t)
        assert fx_env(s) == 0, f"{what} +{after}: an effect was already sounding ({fx_state(s)})"
        s.m.advance(2, pad1={key: True})
        env = [fx_env(s)]
        for _ in range(PROBE_WINDOW - 2):
            s.m.advance(1)
            env.append(fx_env(s))
        t = after + PROBE_WINDOW
        assert max(env) > 0, f"{what}: {key.upper()} {after} frames after the fade-in played no effect ({env})"


def test_every_front_end_bank_reload_finishes_behind_the_black_and_the_menus_effects_play(built, tmp_path):
    """(audit-1 A1-1; transitions: the black is now the LOADING card) Every
    front-end transition that changes the audio bank: title -> DRIVERS, the
    pause's EXIT TO MENU -> EVENTS, race -> RESULTS, RESULTS -> the ending
    (the title's bank) and the ending -> HOME (the menu's). Each reload runs
    behind the card (screenshots of the hold show it, the bank changes, the
    song plays when the screen is up), and the new screen's menu sounds play from its first
    second: the effect voices key on in the S-DSP 5 and 25 frames after the
    fade-in (in round 2 a live menu was silent for ~80 frames there). The
    GRAND FINAL is forced home by its lap count (test_forge_gt_ending's
    way); the cars are not moved."""
    import fgt_drive as D
    import play
    import test_forge_gt_ending as E
    with D.Session() as s:
        g = s.g
        # ---- title -> DRIVERS (title bank -> menu bank) ---------------------
        g.pass_intro(at=60)
        s.m.advance(28)
        s.m.advance(2, pad1={"start": True})
        through_bank_reload(s, "title-drivers", tmp_path)
        assert s.u8("US_PAGE") == play.MP_FILE
        effects_play_at_once(s, "DRIVERS", "down")
        for _ in range(2):
            g.tap("up")
        g.pick_driver(0, "JRX")
        g.poke_career(credits=500000, model=7, parts=0, prog=E.GF)
        s.m.advance(240)
        # ---- the pause's EXIT TO MENU -> EVENTS (race bank -> menu bank) ----
        g.enter_event(0, settle=2)
        while g.race("US_PHASE") != 1:
            s.m.advance(1)
        s.m.advance(120)
        g.tap("start", settle=8)
        for _ in range(2):
            g.tap("down", settle=8)
        s.m.advance(2, pad1={"a": True})
        through_bank_reload(s, "exit-events", tmp_path)
        assert s.u8("US_PAGE") == E.MP_EVENTS
        effects_play_at_once(s, "EVENTS", "down")
        g.tap("b", settle=70)
        assert s.u8("US_PAGE") == play.MP_HOME
        # ---- race -> RESULTS (race bank -> menu bank): the GRAND FINAL won -
        g.enter_event(E.GF, settle=2)
        while g.race("US_PHASE") != 1:
            s.m.advance(1)
        s.m.advance(30)
        laps = s.u8("US_LAPS")
        s.m.write_bytes(D.W, E.car_field(s, "LAP", 0), bytes([laps + 1, 0]))
        through_bank_reload(s, "race-results", tmp_path)
        assert s.u8("US_PAGE") == E.MP_RESULTS
        effects_play_at_once(s, "RESULTS", "down")
        for _ in range(2):
            g.tap("up")
        # ---- RESULTS -> the ending (menu bank -> title bank) ----------------
        s.m.advance(2, pad1={"a": True})
        through_bank_reload(s, "results-ending", tmp_path)
        assert s.u8("US_PAGE") == E.MP_END
        effects_play_at_once(s, "the ending", "start")
        # ---- the ending -> HOME (title bank -> menu bank) -------------------
        for _ in range(1500):
            if s.u8("US_PAGE") != E.MP_END:
                break
            if screen_settled(s):
                s.m.advance(2, pad1={"start": True})
            else:
                s.m.advance(1)
        through_bank_reload(s, "ending-home", tmp_path)
        assert s.u8("US_PAGE") == play.MP_HOME
        effects_play_at_once(s, "HOME", "down")
