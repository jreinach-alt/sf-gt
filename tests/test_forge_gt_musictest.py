"""forge_gt — the music test: a DEBUG session's page (game/forge_gt/menu_music.asm).

The owner: "In our debug mode, I'd like to add a Music Test option to the
menu ... where you can just cycle through the music and play each song."
Every piece (TITLE, GARAGE, RESULTS, every race song and each race bank's own
win and lose sting, labelled with the circuit that plays the race song — 39
pieces since the music fold), LOADING / PLAYING from the driver's state, no
sound effects of its own, nothing saved.

runtime: ~70 s (four emulator sessions; one more with FGT_BASE_ROM).

What is read, and from where:

  HOME, outside   the same pad script (power-on, START, a new career, the
  a DEBUG session cursor walked to SAVE) on this ROM and on the reference:
                  the whole of VRAM, CGRAM, OAM and the screenshot's pixels
                  equal. The reference is FGT_BASE_ROM if given (int24's
                  image, 8bf6069d, for the sprint's own run); without it,
                  int24's screenshot pixels and BG3 text map, as md5s
                  recorded from that image (HOME_MD5 below).
  HOME, in one    the BG3 text map in VRAM: MUSIC TEST in the row under
                  DEBUG MODE (dim, never reached), the cursor reaching it.
  the page        the BG3 text map in VRAM: every piece's number, what it is
                  and its circuit, stepping right through all of them and round
                  at both ends; the expected list is built here from the
                  README's circuit -> song table and banks.json, not from
                  the ROM's tables.
  playing         a piece from every bank and a WIN and a LOSE
                  sting, each from another bank: per frame, the TAD
                  loader's state (its work RAM) against the status row in
                  VRAM (LOADING while it loads, PLAYING once it plays); then
                  the audio CPU's RAM: the bank's common data and the song's
                  data where the driver loads it (the committed export's,
                  read back from the tables and region images, as
                  tests/test_fgt_audio_banks.py reads them); the bank byte;
                  the S-DSP's six music voices' envelopes (ENVX) up.
  effects         every bank of the bank tool holds the samples of the
                  page's two effects (menu_move, menu_back); in a race bank
                  RIGHT keys an effect voice on with one of the bank's
                  effect samples (S-DSP ENVX + SRCN).
  B               the six music voices' envelopes at rest and STOPPED in
                  VRAM; B again: HOME, the menu's bank reloaded behind the
                  black screen (a screenshot of the hold), garage playing
                  over the menu bank's common data in audio RAM; and from
                  the menu's own bank, home with no reload.
  the battery     not one byte of cartridge RAM written (the memory
                  system's write counters) from HOME to the end.
  looping         a WIN and a LOSE sting, each in its own bank: the six
                  music voices' envelopes (ENVX) die away and key on again,
                  three times, each start the bank tool's count (and the
                  replay's few frames of loading) after the last (assets/fgt_audio/banks_export/fgt_sting_frames.inc,
                  whose clocks are checked against the song data's headers
                  in the committed export), the last sound of each pass
                  before the next; the status row PLAYING on every frame;
                  one Tad_LoadSong a replay (the memory system's write
                  counter on the loader's next-song byte). With the region
                  byte set to PAL, the PAL count. A full song (RESULTS, 20 s)
                  played for 25 s: no Tad_LoadSong after the press, its
                  voices sounding past its end (it went round by itself).
"""
import hashlib
import os
import re
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
import play  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import audio_banks as AB  # noqa: E402
import test_fgt_audio_banks as TB  # noqa: E402
import test_forge_gt_frontend as F  # noqa: E402

MP_MUSIC = 10                          # scenes/menu.asm
COL = 16                               # the list panel's text column (ML_COL)
ROW_NO, ROW_KIND, ROW_CIRC, ROW_STAT = 6, 9, 11, 15
ROW_DEBUG, ROW_MUSIC = 16, 18          # HOME in a DEBUG session
TAD_LOADING = range(0x7B, 0x80)        # tad-audio.s TadState: WAITING_* / LOADING_*
TAD_PLAYING = 0x82
LAG = 3                                # frames the text layer may trail the state
                                       # (drawn in the tick, uploaded in VBlank)

# int24's HOME (8bf6069d), by the pad script below: md5 of the screenshot's
# active picture (RGB) and of the BG3 text map (28 x 32 words).
HOME_MD5 = {"shot": "407d73f1", "text": "4ea2e55c"}
PAD_HOME = [(600, None), (2, "start"), (240, None), (2, "a"), (90, None),
            (2, "start"), (240, None)] + [(2, "down"), (10, None)] * 5


@pytest.fixture(scope="module")
def built():
    D.build()


def song_ids() -> dict:
    return TB.song_ids()


def circuit_songs() -> list:
    """[(circuit name, its race song)] in the game's circuit order, each race
    song once (a circuit whose song an earlier circuit plays adds none), then
    the race songs no circuit plays under their own names (the rows numbered
    "—"), from the README's table (assets/fgt_audio/README.md "One song per
    circuit")."""
    txt = (SUPERFORGE / "assets" / "fgt_audio" / "README.md").read_text()
    rows = re.findall(r"^\s*\|\s*(\d+|—)\s*\|\s*([A-Z0-9 ]+?)\s+—[^|]*\|\s*`(race_\w)`\s*\|", txt, re.M)
    circ = sorted((r for r in rows if r[0] != "—"), key=lambda r: int(r[0]))
    assert [name for _i, name, _s in circ] == CAT.CIRCUIT_NAMES, circ
    out = []
    for _i, name, song in circ + [r for r in rows if r[0] == "—"]:
        if song not in [s for _n, s in out]:
            out.append((name, song))
    assert len(out) == CAT.N_RACE_SONGS, out
    return out


def pieces() -> list:
    """The pieces as the page lists them: (kind, circuit or "", the song
    the driver loads, the bank it plays in)."""
    out = [(k, "", s, TB.home_bank(s)["name"]) for k, s in
           (("TITLE", "title"), ("GARAGE", "garage"), ("RESULTS", "results"))]
    cs = circuit_songs()
    for kind in ("RACE", "WIN", "LOSE"):
        for name, race in cs:
            out.append((kind, name, race if kind == "RACE" else kind.lower(), TB.home_bank(race)["name"]))
    assert len(out) == 3 + 3 * len(cs)
    return out


NP = 3 + 3 * CAT.N_RACE_SONGS          # the pieces (39 since the music fold)


def stat(s) -> str:
    return s.text_rows()[ROW_STAT][COL:].rstrip()


def tad(s) -> tuple:
    """(the loader's state, the song last asked for, the bank byte)."""
    b = s.m.read_bytes(W, s.at("ES_TAD_BSS"), 16)
    return b[2], b[12], s.u8("ES_TAD_BANKS")


def shown_piece(s) -> tuple:
    rows = s.text_rows()
    return (rows[ROW_NO][COL:].rstrip(), rows[ROW_KIND][COL:].rstrip(), rows[ROW_CIRC][COL:].rstrip())


def want_piece(i: int) -> tuple:
    kind, circ, _song, _bank = pieces()[i]
    return (f"NO. {i + 1:02d} /{NP}", kind, circ)


def open_music_test(s):
    """A DEBUG session's HOME (the title's code), then MUSIC TEST."""
    F.start_debug(s)
    s.m.advance(30)
    while s.u16("US_MCUR", "menu") != play.HOME_SAVE:
        s.g.tap("down")
    s.g.tap("a", settle=10)
    assert s.u8("US_PAGE") == MP_MUSIC


def go_to(s, i: int):
    """The cursor to piece i (RIGHT / LEFT, the shorter way round)."""
    cur = s.u16("US_MCUR", "menu")
    n = (i - cur) % NP
    key, steps = ("right", n) if n <= NP // 2 else ("left", NP - n)
    for _ in range(steps):
        s.g.tap(key, settle=4)
    s.m.advance(LAG)
    assert shown_piece(s) == want_piece(i)


def text_md5(s) -> str:
    base = s.at("ES_V_FGT_TXT_MAP", s.scene_name())
    return hashlib.md5(s.vram(base, 32 * 28 * 2)).hexdigest()[:8]


# =============================================================================
# HOME outside a DEBUG session: as it was
# =============================================================================
def _pad_home(rom: Path, shot: Path) -> dict:
    from machine import Machine, MemoryType as T
    m = Machine(str(rom))
    try:
        size = m.get_memory_size(T.SnesSaveRam)
        m.write_bytes(T.SnesSaveRam, 0, bytes((i * 167 + 13) & 255 for i in range(size)))
        for n, b in PAD_HOME:
            m.advance(n, pad1={b: True} if b else None)
        out = dict(vram=m.read_bytes(T.SnesVideoRam, 0, 65536), cgram=m.read_bytes(T.SnesCgRam, 0, 512),
                   oam=m.read_bytes(T.SnesSpriteRam, 0, 544))
        m.screenshot(str(shot))
    finally:
        m.close()
    from PIL import Image
    import frame_geometry as FG
    img = Image.open(shot).convert("RGB")
    out["shot"] = img.crop((0, FG.PICTURE_TOP, 256, FG.PICTURE_TOP + 224)).tobytes()
    return out


# What HOME shows, by the menu's VRAM placements (each build's symbol map, so a
# build that re-places a region is compared where it put it): the image (BG1),
# the panels (BG2) and the text (BG3) — their characters whole and their maps'
# first 28 rows, the 224 lines on screen — and the turntable's sprite
# characters. The LOADING card's maps (card, lines) are not on HOME's layers
# (TM), nor are the maps' last four rows: leftovers there are no change to HOME.
HOME_REGIONS = {"ES_V_FGT_SCR_CHR": None, "ES_V_FGT_PAN_CHR": None, "ES_V_FGT_TXT_CHR": None,
                "ES_V_FGT_SH_CHR": None, "ES_V_FGT_SCR_MAP": 32 * 28, "ES_V_FGT_PAN_MAP": 32 * 28,
                "ES_V_FGT_TXT_MAP": 32 * 28}


def menu_vram(symmap: dict) -> dict:
    """{symbol: (first word, words)} of the menu scene's VRAM placements."""
    return {e["sym"]: (e["start"], e["size"]) for e in symmap["scenes"]["menu"]["placements"]
            if e.get("class") == "vram"}


def base_symbol_map(rom: Path) -> dict:
    """The base image's symbol map: FGT_BASE_MAP, else `<rom stem>.symbol_map.json`
    or `symbol_map.json` beside the image."""
    import json
    cands = [os.environ.get("FGT_BASE_MAP"), rom.with_suffix(".symbol_map.json"), rom.parent / "symbol_map.json"]
    for c in cands:
        if c and Path(c).is_file():
            return json.loads(Path(c).read_text())
    pytest.fail(f"no symbol map for {rom.name}: set FGT_BASE_MAP, or put it beside the image as "
                f"{rom.with_suffix('.symbol_map.json').name} (HOME's VRAM is compared region by region)")


def home_shows(pad: dict, symmap: dict) -> dict:
    """What HOME displays, from one _pad_home run: the picture, CGRAM, OAM, and
    each HOME_REGIONS region's displayed words, found through `symmap`."""
    out = {k: pad[k] for k in ("shot", "cgram", "oam")}
    where = menu_vram(symmap)
    for sym, words in HOME_REGIONS.items():
        start, size = where[sym]
        n = size if words is None else words
        out[sym] = pad["vram"][start * 2:(start + n) * 2]
    return out


def test_home_outside_a_debug_session_is_int24s(built, tmp_path):
    """The owner: nothing announces debug mode outside it. HOME of an
    ordinary session, the cursor on SAVE: the same pad script on this ROM
    and on int24's (FGT_BASE_ROM, its symbol map beside it or FGT_BASE_MAP)
    gives the same picture, CGRAM, OAM, and the same contents in every VRAM
    region HOME displays, each located through its own build's symbol map
    (int25 moved the menu's maps; HOME_REGIONS); always, the picture and the
    text map are int24's (HOME_MD5, recorded from that image)."""
    new = _pad_home(D.ROM, tmp_path / "home_new.png")
    with Session() as s:                     # (the same script, read through the symbol map)
        for n, b in PAD_HOME:
            s.m.advance(n, pad1={b: True} if b else None)
        assert s.u8("US_PAGE") == play.MP_HOME and s.u8("US_CODE") == 0
        rows = s.text_rows()
        assert rows[16][15:21] == ">SAVE " and "MUSIC" not in s.text() and "DEBUG" not in s.text()
        assert rows[ROW_MUSIC].strip() == ""
        tmd5 = text_md5(s)
    base = os.environ.get("FGT_BASE_ROM")
    if base:
        import json
        old = home_shows(_pad_home(Path(base), tmp_path / "home_base.png"), base_symbol_map(Path(base)))
        cur = home_shows(new, json.loads((D.GEN / "symbol_map.json").read_text()))
        for k in old:
            assert len(old[k]) == len(cur[k]), f"HOME's {k}: {len(old[k])} bytes on the base, {len(cur[k])} here"
            diff = [i for i, (x, y) in enumerate(zip(old[k], cur[k])) if x != y]
            assert not diff, f"HOME's {k} differs from {Path(base).name} at {len(diff)} byte(s), first {diff[:8]}"
        print(f"\nHOME compared byte for byte with {Path(base).name}: picture, CGRAM, OAM and "
              f"{', '.join(HOME_REGIONS)} equal")
    smd5 = hashlib.md5(new["shot"]).hexdigest()[:8]
    print(f"\nHOME: picture md5 {smd5}, text map md5 {tmd5}")
    assert smd5 == HOME_MD5["shot"], f"HOME's picture is not int24's ({smd5})"
    assert tmd5 == HOME_MD5["text"], f"HOME's text map is not int24's ({tmd5})"


# =============================================================================
# HOME in a DEBUG session, and the page's names
# =============================================================================
def test_debug_home_offers_music_test_and_the_page_names_every_piece(built, tmp_path):
    """A DEBUG session's HOME: DEBUG MODE (dim) where SAVE was, never under
    the cursor, and MUSIC TEST in the row below, which the cursor reaches
    and A opens. The page: the numbers, what each piece is and its circuit,
    read from VRAM for every piece (RIGHT, round at the end), then LEFT round
    from the first to the last. Then TITLE played, stopped and home — and
    over the whole session no byte of work RAM, cartridge RAM or video
    memory read that nothing had written (the kit's power-on rule)."""
    dim = D.equates(D.ASSETS / "fgt_ui_pal.inc")["FGT_TEXT_DIM"]
    with Session(uninit=True) as s:
        g = s.g
        F.start_debug(s)
        s.m.advance(30)
        rows = s.text_rows()
        assert rows[ROW_DEBUG][15:].rstrip() == " DEBUG MODE"
        assert [s.text_attr(ROW_DEBUG, c) for c in range(16, 26)] == [dim] * 10
        assert rows[ROW_MUSIC][15:].rstrip() == " MUSIC TEST"
        s.screenshot(tmp_path / "home_debug.png")
        reached = set()
        for _ in range(13):
            g.tap("down")
            cur = s.u16("US_MCUR", "menu")
            reached.add(cur)
            rows = s.text_rows()
            assert rows[ROW_DEBUG][15] == " ", "the cursor reached DEBUG MODE"
            assert (rows[ROW_MUSIC][15] == ">") == (cur == play.HOME_SAVE), rows[ROW_MUSIC]
        assert reached == {0, 1, 2, 3, 4, 5}
        while s.u16("US_MCUR", "menu") != play.HOME_SAVE:
            g.tap("down")
        assert s.text_attr(ROW_MUSIC, 16) == 1, "MUSIC TEST under the cursor is not gold"
        g.tap("a", settle=10)
        assert s.u8("US_PAGE") == MP_MUSIC
        rows = s.text_rows()
        assert rows[2][3:13] == "MUSIC TEST" and "5000000" in rows[2]
        # HOME's song, garage, is playing: the cursor starts on it
        first = s.u16("US_MCUR", "menu")
        assert pieces()[first][2] == "garage" and stat(s) == "PLAYING"
        seen = []
        for k in range(NP + 1):
            seen.append(shown_piece(s))
            assert shown_piece(s) == want_piece((first + k) % NP)
            g.tap("right", settle=4)
            s.m.advance(LAG)
        assert {p for p in seen} == {want_piece(i) for i in range(NP)}
        go_to(s, 0)
        g.tap("left", settle=4)
        s.m.advance(LAG)
        assert shown_piece(s) == want_piece(NP - 1), "LEFT from the first is not the last"
        g.tap("right", settle=4)
        s.m.advance(LAG)
        assert shown_piece(s) == want_piece(0), "RIGHT from the last is not the first"
        # every name inside the list panel (columns 16..29)
        for i in range(NP):
            kind, circ = want_piece(i)[1:]
            assert len(kind) <= 14 and len(circ) <= 14, (kind, circ)
        # ---- TITLE played, stopped, and home --------------------------------
        press_and_watch(s, "TITLE")
        g.tap("b", settle=10)
        assert stat(s) == "STOPPED"
        s.m.advance(2, pad1={"b": True})
        for _ in range(900):
            s.m.advance(1)
            if s.u8("US_PAGE") == play.MP_HOME and TB.screen_settled(s) and tad(s)[0] == TAD_PLAYING:
                break
        else:
            raise AssertionError("B on a stopped page did not come home")
        bad = F.uninit_reads(s)
        assert not bad, f"uninitialised reads on the music test: {bad}"


# =============================================================================
# playing: every bank, the stings, B, and home
# =============================================================================
def press_and_watch(s, what: str, max_frames=900) -> list:
    """A pressed (held two frames); then, frame by frame from the press until
    the driver plays and the text says so, (the loader's state, the status
    row). The loader must have run (a short song loads in a frame or two).
    The status row must read LOADING on every frame from LAG frames after
    the press was read until the state left the loading states, and PLAYING
    within LAG frames of the state becoming PLAYING."""
    log = []
    for k in range(max_frames):
        s.m.advance(1, pad1={"a": True} if k < 2 else None)
        log.append((tad(s)[0], stat(s)))
        if k > 2 + LAG and log[-1] == (TAD_PLAYING, "PLAYING"):
            break
    else:
        raise AssertionError(f"{what}: never PLAYING ({log[-5:]})")
    loading = [i for i, (st, _t) in enumerate(log) if st in TAD_LOADING]
    assert loading, f"{what}: the driver never loaded ({log[:8]})"
    for i in range(2 + LAG, loading[-1] + 1):
        assert log[i][1] == "LOADING", f"{what}: frame {i} reads {log[i][1]!r} with the loader at {log[i][0]:#x}"
    on = next(i for i, (st, _t) in enumerate(log) if i > loading[-1] and st == TAD_PLAYING)
    drawn = next(i for i in range(on, len(log)) if log[i][1] == "PLAYING")
    assert drawn - on <= LAG, f"{what}: PLAYING drawn {drawn - on} frames late"
    assert all(t == "PLAYING" for _st, t in log[drawn:]), f"{what}: {log[drawn:]}"
    return log


def assert_resident(s, song: str, bank: str, committed: dict, names: list, ids: dict):
    """The audio CPU's RAM holds the bank's common data and the song's data
    where the driver loads it; the bank byte is the bank."""
    from machine import MemoryType
    bi = names.index(bank)
    st, sid, b = tad(s)
    assert (st, sid, b) == (TAD_PLAYING, ids[song], bi), f"{song}: driver {st:#x}, song {sid}, bank {b}; want {bank} ({bi})"
    ram = bytes(s.m.read_bytes(MemoryType.SpcRam, TB.COMMON_AT, 65536 - TB.COMMON_AT))
    common = committed["commons"][bi]
    assert ram[:len(common)] == common, f"{song}: audio RAM is not bank {bank}'s common data"
    data = committed["songs"][(ids[song], bi)]
    at = (TB.COMMON_AT + len(common) + 1 & ~1) - TB.COMMON_AT
    assert ram[at:at + len(data)] == data, f"{song} in {bank}: its data is not where the driver loads it"


def voices_key_on(s, what: str, frames=240):
    for _ in range(frames):
        if D.music_voices(s) >= 1:
            return
        s.m.advance(1)
    raise AssertionError(f"{what}: no music voice keyed on in {frames} frames")


def test_every_bank_plays_its_pieces_b_stops_and_home_gets_its_music_back(built, tmp_path):
    """From the page: a piece from each bank the page reaches (TITLE, RESULTS,
    each circuit's race song) and two stings each in another bank than the
    one loaded (WIN SAKURA RING after GRAND CIRCUIT's race, LOSE SUNSET BAY
    after it): A shows LOADING while the loader runs and PLAYING once the
    driver plays; the bank's common data and the song's data are in audio
    RAM, and the music voices key on. A again restarts it (the song loads
    again). RIGHT in a race bank keys an effect on. B: the voices rest and
    STOPPED; B again: HOME, its bank reloaded behind the black and garage
    playing over the menu's common data. Not one byte of the battery is
    written from HOME on."""
    import audio_banks_export as X
    committed = X.load_committed()
    names = [b["name"] for b in committed["banks"]]
    ids = song_ids()
    ps = pieces()
    idx = {(k, c): i for i, (k, c, _s, _b) in enumerate(ps)}
    sak, sun, grand = "SAKURA RING", "SUNSET BAY", "GRAND CIRCUIT"
    plan = [idx[("TITLE", "")], idx[("RESULTS", "")]]
    plan += [idx[("RACE", c)] for c, _s in circuit_songs() if c != grand] + [idx[("RACE", grand)]]
    plan += [idx[("WIN", sak)], idx[("LOSE", sun)]]
    shots = tmp_path
    with Session() as s:
        open_music_test(s)
        writes = s.battery_writes()
        before = s.battery_bytes()
        s.screenshot(shots / "page_playing_garage.png")
        played_banks = set()
        for n, i in enumerate(plan):
            kind, circ, song, bank = ps[i]
            what = f"{kind} {circ}".strip()
            go_to(s, i)
            bank0 = tad(s)[2]
            log = press_and_watch(s, what)
            reload = any(st in (0x7B, 0x7D) for st, _t in log)
            assert reload == (names.index(bank) != bank0), f"{what}: a bank reload {reload}, from bank {bank0}"
            assert_resident(s, song, bank, committed, names, ids)
            voices_key_on(s, what)
            played_banks.add(bank)
            if n == 0:
                s.screenshot(shots / "page_playing_title.png")
        assert played_banks == set(names), f"banks not played: {set(names) - played_banks}"
        # ---- A again: the same piece loads again ---------------------------
        log = press_and_watch(s, "LOSE SUNSET BAY again")
        assert not any(st in (0x7B, 0x7D) for st, _t in log), "the restart reloaded the bank"
        assert_resident(s, "lose", "race_a", committed, names, ids)
        voices_key_on(s, "LOSE SUNSET BAY again")
        # ---- an effect in a race bank: RIGHT's move sound -------------------
        s.m.advance(2, pad1={"right": True})
        env = []
        for _ in range(14):
            s.m.advance(1)
            env.append(TB.fx_env(s))
        assert max(env) > 0, f"RIGHT in race_a played no effect ({TB.fx_state(s)})"
        s.g.tap("left", settle=4)
        # ---- the LOADING screenshot (a bank reload), then B -----------------
        go_to(s, idx[("RACE", sak)])
        s.m.advance(2, pad1={"a": True})
        s.m.advance(20)
        assert tad(s)[0] in TAD_LOADING and stat(s) == "LOADING"
        s.screenshot(shots / "page_loading.png")
        for _ in range(600):
            s.m.advance(1)
            if tad(s)[0] == TAD_PLAYING and stat(s) == "PLAYING":
                break
        voices_key_on(s, "RACE SAKURA RING")
        s.m.advance(2, pad1={"b": True})
        for _ in range(60):
            s.m.advance(1)
            if D.music_voices(s) == 0 and stat(s) == "STOPPED":
                break
        else:
            raise AssertionError(f"B: voices {D.music_voices(s)}, status {stat(s)!r}")
        s.m.advance(30)
        assert D.music_voices(s) == 0 and stat(s) == "STOPPED", "the music came back"
        assert s.u8("US_PAGE") == MP_MUSIC
        s.screenshot(shots / "page_stopped.png")
        # ---- B again: HOME, the menu's bank and garage ----------------------
        s.m.advance(2, pad1={"b": True})
        TB.through_bank_reload(s, "musictest-home", shots)
        assert s.u8("US_PAGE") == play.MP_HOME
        assert_resident(s, "garage", "menu", committed, names, ids)
        voices_key_on(s, "HOME's garage")
        assert s.text_rows()[ROW_MUSIC][15:].rstrip() == " MUSIC TEST"
        # ---- from the menu's own bank: home with no reload ------------------
        while s.u16("US_MCUR", "menu") != play.HOME_SAVE:
            s.g.tap("down")
        s.g.tap("a", settle=10)
        assert s.u8("US_PAGE") == MP_MUSIC and stat(s) == "PLAYING"
        go_to(s, idx[("RESULTS", "")])
        press_and_watch(s, "RESULTS")
        s.g.tap("b", settle=10)
        assert stat(s) == "STOPPED"
        s.m.advance(2, pad1={"b": True})
        states = set()
        for _ in range(240):
            s.m.advance(1)
            states.add(tad(s)[0])
            if s.u8("US_PAGE") == play.MP_HOME and tad(s)[:2] == (TAD_PLAYING, ids["garage"]):
                break
        assert not states & {0x7B, 0x7D}, f"home from the menu's bank reloaded it ({states})"
        assert_resident(s, "garage", "menu", committed, names, ids)
        voices_key_on(s, "HOME's garage, the second time")
        s.assert_no_battery_writes(writes, "the music test")
        assert s.battery_bytes() == before


def test_every_bank_holds_the_effects_the_page_plays():
    """The page queues menu_move (LEFT / RIGHT) and menu_back (going home)
    and nothing else: each is one of the effects whose sample every bank
    keeps (the bank tool's lists: an effect's own sample, or its `_sfx`
    copy), front and race banks alike."""
    src = (SUPERFORGE / "game" / "forge_gt" / "menu_music.asm").read_text()
    code = "\n".join(ln.split(";", 1)[0] for ln in src.splitlines())
    assert sorted(set(re.findall(r"SFX::(\w+)", code))) == ["menu_back", "menu_move"]
    uses = AB.effect_uses((SUPERFORGE / "assets" / "fgt_audio" / "sound-effects.txt").read_text())
    samples = {n for n, effs in uses.items() if {"menu_move", "menu_back"} & set(effs)}
    assert samples
    for b in AB.layout()["banks"]:
        srcn = AB.bank_srcn(b["name"])
        for n in samples:
            assert n + AB.SFX_SUFFIX in srcn or n in srcn, f"bank {b['name']} has no {n} for the page's sounds"


# =============================================================================
# every piece loops: the stings replayed, the songs on their own
# =============================================================================
STING_INC = SUPERFORGE / "assets" / "fgt_audio" / "banks_export" / "fgt_sting_frames.inc"


def sting_table() -> dict:
    """{(console, sting, bank name): frames} from the bank tool's table, its
    comment lines checked against the committed export: each line's tick
    clock is the timer byte of that bank's song data header (byte 14), and
    the frames are ceil((ticks x clock x 125 us + gap) x the console's rate)."""
    import audio_banks_export as X
    committed = X.load_committed()
    names = [b["name"] for b in committed["banks"]]
    ids = song_ids()
    txt = STING_INC.read_text()
    words = [[int(w) for w in m.split(",")] for m in re.findall(r"^\s*\.word ([\d, ]+)", txt, re.M)]
    assert len(words) == 4 and all(len(w) == len(names) for w in words)
    gap = int(re.search(r"\+ (\d+) ms\)", txt).group(1))
    assert 200 <= gap <= 1000
    hz = dict(X.FRAME_HZ)
    out = {}
    for k, (console, sting) in enumerate((("NTSC", "win"), ("NTSC", "lose"), ("PAL", "win"), ("PAL", "lose"))):
        for bi, bank in enumerate(names):
            out[(console, sting, bank)] = words[k][bi]
    seen = set()
    for m in re.finditer(r"^;; (NTSC|PAL)\s+(win|lose)\s+(\w+) (\d+) ticks x (\d+) x 125 us = \d+ ms, \+ \d+ ms: (\d+) frames$",
                         txt, re.M):
        console, sting, bank, ticks, clock, frames = m.groups()
        data = committed["songs"][(ids[sting], names.index(bank))]
        assert (data[14] or 256) == int(clock), f"{bank} {sting}: the table's clock {clock}, the song data's {data[14]}"
        want = -(-((int(ticks) * int(clock) * 125 + gap * 1000) * hz[console]) // 1_000_000)
        assert int(frames) == want == out[(console, sting, bank)], (console, sting, bank)
        seen.add((console, sting, bank))
    holders = {b["name"] for b in committed["banks"] if "win" in AB.bank_song_names(b)}
    assert {(c, st, b) for c in ("NTSC", "PAL") for st in ("win", "lose") for b in holders} == seen
    assert all(v == 0 for k, v in out.items() if k[2] not in holders)
    return out


def onsets(s, frames: int, quiet=10, stat_from=0) -> tuple:
    """Run `frames` frames: (the frames the music voices key on after at
    least `quiet` frames of none, the last frame each pass sounded, the
    status rows read from frame `stat_from` on)."""
    starts, last_sound, stats = [], [], set()
    silent, prev_last = quiet, None
    for f in range(frames):
        s.m.advance(1)
        v = D.music_voices(s)
        if v:
            if silent >= quiet:
                starts.append(f)
                last_sound.append(prev_last)
            silent, prev_last = 0, f
        else:
            silent += 1
        if f >= stat_from:
            stats.add(stat(s))
    return starts, last_sound[1:], stats


def test_the_stings_loop_and_the_songs_loop_on_their_own(built):
    """The owner: "songs should just loop normally." WIN SAKURA RING and
    LOSE NEON HARBOR: over three passes the voices key on again a pass's
    count (the bank tool's, from the compiled song) after the last start,
    each pass's sound over first, PLAYING throughout, one Tad_LoadSong a
    replay. The PAL count with the region byte at PAL. RESULTS: 25 s with
    no Tad_LoadSong and its voices sounding after its 20 s."""
    table = sting_table()
    ps = pieces()
    idx = {(k, c): i for i, (k, c, _s, _b) in enumerate(ps)}
    with Session() as s:
        open_music_test(s)
        nxt = s.at("ES_TAD_BSS") + 12              # TadPrivate_nextSong
        pal = s.at("ES_RGN_PAL")
        # (the music fold) and both stings of the LAST bank, the table's last
        # column, which mt_arm reaches by adding the bank's word, not or-ing it
        last = next(c for k, c, _s, b in ps if k == "RACE" and b == AB.layout()["banks"][-1]["name"])
        for kind, circ, console in (("WIN", "SAKURA RING", "NTSC"), ("LOSE", "NEON HARBOR", "NTSC"),
                                    ("LOSE", "NEON HARBOR", "PAL"),
                                    ("WIN", last, "NTSC"), ("LOSE", last, "PAL")):
            what = f"{kind} {circ} ({console})"
            i = idx[(kind, circ)]
            bank = ps[i][3]
            period = table[(console, kind.lower(), bank)]
            s.m.write_bytes(W, pal, bytes([1 if console == "PAL" else 0]))
            go_to(s, i)
            press_and_watch(s, what)
            w0 = s.m.writes(W, nxt)
            starts, ends, stats = onsets(s, 3 * period + 60)
            assert stats == {"PLAYING"}, f"{what}: the status read {stats}"
            assert len(starts) >= 3, f"{what}: the voices keyed on at {starts} (a pass is {period} frames)"
            for a, b in zip(starts, starts[1:3]):
                # (the count runs from the frame the driver plays the pass;
                # the replay's song data then loads in a few frames)
                assert period <= b - a <= period + 10, f"{what}: passes {b - a} frames apart, the count {period}"
            for e, b in zip(ends, starts[1:]):
                assert e is not None and 10 <= b - e <= 120, f"{what}: last sound at {e}, the replay at {b}"
            print(f"\n{what}: voices on at {starts}, each pass's last sound {ends}, count {period}")
            replays = s.m.writes(W, nxt) - w0
            assert replays == len(starts) - 1, f"{what}: {replays} Tad_LoadSong for {len(starts)} passes"
            assert tad(s)[1:] == (song_ids()[kind.lower()], [b["name"] for b in AB.layout()["banks"]].index(bank))
        s.m.write_bytes(W, pal, bytes([0]))
        # ---- a full song loops by itself -------------------------------------
        go_to(s, idx[("RESULTS", "")])
        press_and_watch(s, "RESULTS")
        w0 = s.m.writes(W, nxt)
        late, stats = [], set()
        for f in range(25 * 60):
            s.m.advance(1)
            stats.add(stat(s))
            if f >= 21 * 60:
                late.append(D.music_voices(s))
        assert stats == {"PLAYING"}
        assert s.m.writes(W, nxt) == w0, "the music test asked for RESULTS again"
        assert sum(1 for v in late if v) > len(late) // 2, f"RESULTS is quiet past its 20 s: {late[::30]}"
        assert tad(s)[:2] == (TAD_PLAYING, song_ids()["results"])
        assert s.u16("US_MTWAIT", "menu") == 0 and s.u16("US_MTARM", "menu") == 0
