"""forge_gt (SUPERFORGE GT) — what the sound chip is asked to play.

runtime: ~40 s.

Read from the S-DSP's own registers (the audio processor's output stage: key
on, per-voice pitch and envelope) — not from the game's queue variables:

  music     a song is sounding on the title, in the menu and in the race
            (several voices with a live envelope, over many frames)
  engine    the two sound-effect voices carry the engine note, and its pitch
            RISES with the rev step the HUD shows: the ladder's lowest and
            highest steps are heard about two octaves apart
  pause     the driver falls silent while the race is paused and resumes

Not tested here: WHICH song plays where, and the individual cues (start
signal, lap chime, impacts) — 39 of the 40 effects are heard only as "the
effect voices are sounding".

The driver plays effects on the voices of song channels G and H (voices 6
and 7): that is the audio driver's rule (assets/fgt_audio/README.md), and it
is what makes "the engine's voice" readable here.
"""
import statistics
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import gen_game_data as CAT  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
from machine import MemoryType  # noqa: E402

DSP = MemoryType.SpcDspRegisters
SFX_VOICES = (6, 7)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def voices(s: Session) -> list[dict]:
    r = s.m.read_bytes(DSP, 0, 128)
    return [dict(pitch=r[v * 16 + 2] | (r[v * 16 + 3] << 8), src=r[v * 16 + 4],
                 env=r[v * 16 + 8], out=r[v * 16 + 9], vol=max(r[v * 16], r[v * 16 + 1]))
            for v in range(8)]


def sounding(s: Session, frames: int, pad=None) -> list[int]:
    """Per frame: how many of the eight voices have a live envelope."""
    out = []
    for _ in range(frames):
        s.m.advance(1, pad1=pad or {})
        out.append(sum(1 for v in voices(s) if v["env"] > 0))
    return out


def test_music_plays_on_the_title_in_the_menu_and_in_the_race():
    with Session() as s:
        s.m.advance(200)                         # the title's song has loaded
        title = sounding(s, 240)
        assert statistics.mean(title) >= 2 and max(title) >= 4, \
            f"title: voices sounding per frame {sorted(set(title))}"
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        s.g.pick_driver(0)                       # a new career, through to HOME
        s.m.advance(120)
        menu = sounding(s, 240)
        # (the bar is set for a sparse arrangement: any song with a rest in it)
        assert statistics.mean(menu) >= 1 and max(menu) >= 3, \
            f"menu: voices sounding per frame {sorted(set(menu))}"
        s.g.poke_career(credits=50000, model=0, prog=11)
        s.g.enter_event(0)
        D.to_green(s)
        race = sounding(s, 240, pad={"b": True})
        assert statistics.mean(race) >= 4, \
            f"race: voices sounding per frame {sorted(set(race))}"


def test_the_engine_note_rises_with_the_revs_the_hud_shows():
    """Through a start and up the gears: on the frames an effect voice is
    sounding the engine sample, group its pitch by the rev step. Higher steps
    must be higher notes, and the ladder's ends about two octaves apart.

    (int11, the int10 audit-1 A1-4) The run is a measurement of the engine
    on the road: flat out and STEERED along the racing line from STREET CUP
    1's grid onto NEON HARBOR's long top straight, and it must stay on the
    tarmac (no grass, sand or wall surface, no painted run-off under it, no
    wall hit) for the whole run. It was 700 frames unsteered from ROOKIE CUP
    3's grid, and since int8 moved SAKURA RING's start that run spent 279 of
    them on the grass.

    (int14, the int13 audit-2 A2-4) A real gearbox runs the needle through
    the LOW steps in first gear in 2-6 frames each, so one start never gives
    a low step the 8 frames a step's median needs, and the test read the
    bin, not the note (steps heard 15..22). The car is a car, not a dyno:
    from the green it is launched LAUNCHES times down the start straight,
    each launch LAUNCH frames of throttle and then braked to rest on the
    road, before the full-throttle run up the gears; only throttle frames are
    heard (never a braking frame: the lift-off bends are a different note),
    so every step the needle passes is heard for 8 frames or more across the
    launches — the bin, the span and the monotone rule unchanged."""
    import play
    LAUNCHES, LAUNCH = 4, 70
    with Session() as s:
        D.on_grid(s, event=3, model=5)           # a quick car, NEON HARBOR
        D.rivals_away(s)
        D.to_green(s)
        path = s.g.load_path(s.g.g8("US_TRACK"))
        floor = D.Track(s.g.g8("US_TRACK"))
        by_rev, srcs, off = {}, {}, []
        # the plan: (frames, throttle) legs — LAUNCHES launches, each braked
        # to rest, then the full-throttle run, which ends where the road does
        legs = [(LAUNCH, True), (300, False)] * LAUNCHES + [(1500, True)]
        f, last = 0, 0
        for leg, (n, throttle) in enumerate(legs):
            for _ in range(n):
                rev = s.g.race("US_REV")
                c = s.g.cars()[0]
                if not throttle and c["SPD"] == 0:
                    break                        # (at rest: the next launch)
                pad = D.steer_to(c, *play.aim(path, c["WP"] + 3, c), dead=1.2)
                pad["b" if throttle else "y"] = True
                s.m.advance(1, pad1=pad)
                f += 1
                c = s.g.cars()[0]
                if 2 <= c["SURF"] <= 4 or floor.surface(c["X"], c["Y"]) not in (0, 1, 5) \
                        or s.g.race("US_EV") & (1 << 5):
                    off.append((leg, f))
                    break                        # (the run ends where the road does)
                if not throttle:
                    continue
                last += leg == len(legs) - 1
                for v in SFX_VOICES:
                    vv = voices(s)[v]
                    if vv["env"] > 0 and vv["pitch"]:
                        srcs[vv["src"]] = srcs.get(vv["src"], 0) + 1
                        by_rev.setdefault(rev, []).append((vv["src"], vv["pitch"]))
            if off:
                break
        print(f"on the tarmac for {f} frames ({LAUNCHES} launches, then {last} flat out); frames per "
              f"rev step { {r: len(v) for r, v in sorted(by_rev.items())} }")
        assert not off or off[0][0] == len(legs) - 1, f"a launch left the tarmac or hit a wall: {off}"
        assert last >= 420, f"the full-throttle run left the tarmac or hit a wall after {last} frames"
        assert srcs, "the effect voices never sounded"
        engine_src = max(srcs, key=srcs.get)     # what they played most: the engine
        assert srcs[engine_src] > 300, f"effect voices' samples: {srcs}"
        pitch = {r: statistics.median(p for src, p in v if src == engine_src)
                 for r, v in by_rev.items() if sum(1 for src, _p in v if src == engine_src) >= 8}
        revs = sorted(pitch)
        assert len(revs) >= 8 and revs[-1] - revs[0] >= 14, f"rev steps heard: {revs}"
        # monotone: a clearly higher step is never a lower note
        for a in revs:
            for b in revs:
                if b >= a + 3:
                    assert pitch[b] > pitch[a], \
                        f"rev {b} sounds at {pitch[b]}, rev {a} at {pitch[a]}"
        span = pitch[revs[-1]] / pitch[revs[0]]
        semis = revs[-1] - revs[0]
        # one equal-tempered semitone a step (the driver can lag a step or two)
        assert 2 ** ((semis - 3) / 12) < span < 2 ** ((semis + 3) / 12), \
            f"{semis} steps apart but a pitch ratio of {span:.2f}"


def test_pause_silences_the_driver_and_unpause_brings_it_back():
    with Session() as s:
        D.on_grid(s, event=0)
        D.to_green(s)
        s.m.advance(150, pad1={"b": True})
        before = sounding(s, 60, pad={"b": True})
        assert statistics.mean(before) >= 4
        s.m.advance(2, pad1={"start": True})
        assert s.g.race("US_PAUSE") == 1
        s.m.advance(30)
        paused = []
        for _ in range(60):
            s.m.advance(1, pad1={"b": True})
            paused.append(sum(v["env"] for v in voices(s)))
        assert max(paused) == 0, f"voices were still sounding while paused: {paused[:10]}"
        s.m.advance(2, pad1={"start": True})
        s.m.advance(30, pad1={"b": True})
        after = sounding(s, 60, pad={"b": True})
        assert statistics.mean(after) >= 4, "the sound did not come back"


def music_level(s: Session) -> int:
    """The six music voices' volume registers, summed: the audio driver scales
    them by its global music volume, so this is what a fade moves."""
    r = s.m.read_bytes(DSP, 0, 128)
    return sum(max(r[v * 16], r[v * 16 + 1]) for v in range(6))


def test_the_music_fades_out_with_the_screen_and_is_never_cut():
    """The owner's report: the title music stopped dead when the menu came up.
    A scene change now takes the music down with the picture. Asserted on the
    DSP's voice-volume registers, frame by frame, across both kinds of change:

    title -> menu   the music falls over its 45-frame curve (after the START
                    effect's FGT_CONFIRM frames): the level never rises on
                    the way down, it is silent before the scene changes, and
                    it takes at least twelve frames to get there (a fade, not
                    a cut; test_fgt_transitions holds the curve's shape);
    menu -> race    the circuit's song loads once the music is down — still
                    stepwise, and the load begins only after the level has
                    fallen to a quarter. In both, the next scene's music then
                    comes up. (transitions: the menu shows the LOADING card
                    while the race's bank reloads, so the menu lasts longer.)"""
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(240)                         # the title song is playing
        full = music_level(s)
        assert full > 100, "no music on the title screen"
        s.m.advance(1, pad1={"start": True})
        down = []
        while s.g.scene() == D.SCENE_TITLE:
            s.m.advance(1)
            down.append(music_level(s))
            assert len(down) < 90
        # (transitions) the START effect's FGT_CONFIRM frames come first, the
        # song's own phrasing still moving the level: the fall is from its top
        top = down.index(max(down[:16]))
        assert all(b <= a for a, b in zip(down[top:], down[top + 1:])), f"the level rose during the fade: {down}"
        assert down[-1] == 0, f"the scene changed with the music at {down[-1]} of {full}"
        steps = len({v for v in down if 0 < v < full})
        first_silent = down.index(0)
        assert first_silent >= 12 and steps >= 8, \
            f"silent after {first_silent} frames in {steps} steps — a cut, not a fade: {down}"
        s.m.advance(120)
        menu_full = music_level(s)
        assert menu_full > 100, "the menu's music never came up"
        s.g.pick_driver(0)                       # DRIVERS -> NEW DRIVER -> HOME: one
        assert music_level(s) == menu_full       # backdrop, and the music does not move

        # ---- a page that reloads its backdrop fades the SCREEN and is no scene
        # change: the music must not move (it used to dip to silence and back
        # on every such page — audit-2 N4) -------------------------------------
        for _ in range(3):
            s.g.tap("down")                      # TUNE SHOP: another backdrop
        s.m.advance(1, pad1={"a": True})
        dip = []
        for _ in range(80):
            s.m.advance(1)
            dip.append(music_level(s))
        assert "TUNE SHOP" in s.text_rows()[2]
        assert min(dip) == max(dip) == menu_full, \
            f"the music moved on a page change: {sorted(set(dip))} against {menu_full}"
        s.g.tap("b", settle=80)

        # ---- menu -> race: a song is waiting ------------------------------------
        s.g.poke_career(credits=0, model=2, prog=11)
        s.g.home_pick(0)
        s.m.advance(60)
        before = music_level(s)
        s.m.advance(1, pad1={"a": True})
        down, envs = [], []
        while s.g.scene() == D.SCENE_MENU:
            s.m.advance(1)
            down.append(music_level(s))
            envs.append(sum(1 for v in voices(s)[:6] if v["env"] > 0))
            # (libswap) the menu's exit finishes a sample-bank reload before
            # the race begins (about 51 frames for a 43-44 KB race bank, then
            # the driver's first report; the scene still the menu's) —
            # (transitions) under the LOADING card, after the music's 45-frame
            # fall, with the card's own fades: the bound is all of that
            assert len(down) < 60 + 200
        assert all(b <= a for a, b in zip(down, down[1:])), f"the level rose during the fade: {down}"
        # the driver goes quiet (every envelope at rest) when the load begins:
        # by then the level must be well down, in several steps
        stopped = next(i for i, e in enumerate(envs) if e == 0 and all(x == 0 for x in envs[i:i + 3]))
        assert stopped >= 5 and down[stopped - 1] <= before // 3, \
            f"the menu's song was stopped at frame {stopped} with the level at {down[stopped - 1]} of {before}"
        assert len({v for v in down[:stopped]}) >= 5, f"too few steps on the way down: {down[:stopped]}"
        s.m.advance(150)
        assert music_level(s) > 60 and sum(1 for v in voices(s)[:6] if v["env"] > 0) >= 2, \
            "the race's music never came up"


# --- which song is playing ---------------------------------------------------
AUDIO = SUPERFORGE / "assets" / "fgt_audio" / "export"
# the design's assignment (assets/fgt_audio/README.md, docs/fgt/art_bible.md):
# every circuit has its own song
# every circuit has its own song (the music fold: the five new circuits' own
# songs, written for them; NEON HARBOR's acid song race_m — race_b, its song
# before, stays in the ROM, played by no circuit). By CIRCUIT; a layout plays
# its circuit's (layout 11, GRAND CIRCUIT reversed, race_d).
CIRCUIT_SONG = {0: "race_a", 1: "race_e", 2: "race_m", 3: "race_c", 4: "race_f", 5: "race_d",
                6: "race_g", 7: "race_j", 8: "race_h", 9: "race_i", 10: "race_k"}


def export_songs() -> dict:
    """name -> that song's data as its HOME bank holds it, read back out of
    the audio banks' committed export (assets/fgt_audio/banks_export: the
    tables and region images the ROM links; tools/fgt/audio_banks_export.py
    load_committed). Since the library swap a song is compiled per bank;
    every song here is in one bank."""
    sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
    import audio_banks_export as X
    c = X.load_committed()
    ids = {name: int(i) for name, i in song_ids().items()}
    home = {}
    for bi, b in enumerate(c["banks"]):
        for name in X.AB.bank_song_names(b):
            home.setdefault(name, bi)
    out = {name: c["songs"][(ids[name], bi)] for name, bi in home.items()}
    assert all(len(b) > 64 for b in out.values()) and len(set(out.values())) == len(out)
    return out


def song_ids() -> dict:
    import re
    return dict(re.findall(r"^\s+(\w+) = (\d+)$",
                           re.search(r"\.enum Song(.*?)\.endenum",
                                     (AUDIO / "tad_audio_enums.inc").read_text(), re.S).group(1), re.M))


def loaded_songs(s: Session, songs: dict) -> set:
    """The songs whose data is in the audio CPU's memory right now: where
    the driver loads a song, right after (word-aligned) the common audio data of the bank
    that is resident (since the library swap a bank change leaves an older,
    longer song's bytes further up, so "anywhere in memory" no longer says
    loaded)."""
    import audio_banks_export as X
    c = X.load_committed()
    ram = bytes(s.m.read_bytes(MemoryType.SpcRam, 0, 65536))
    at = X.AB.DRIVER_END
    names = {int(i): n for n, i in song_ids().items()}
    out = set()
    for bank, common in enumerate(c["commons"]):
        if ram[at:at + len(common)] != common:
            continue
        song_at = (at + len(common) + 1) & ~1         # (the loader word-aligns it)
        for (sid, b), data in c["songs"].items():
            if b == bank and ram[song_at:song_at + len(data)] == data:
                out.add(names[sid])
    return out


def test_every_screen_and_every_circuit_plays_its_own_song():
    """Read where the music lives: the audio CPU's memory holds exactly one
    song's data, and it is the one the screen is meant to have — the title's on
    the title, the menu's in the menu, and on each of the six circuits that
    circuit's own (the game used to pick by circuit number modulo four: two
    pairs of circuits shared a song, and the mountain road had the city's) —
    on both of its layouts, the first visit's and the revisit's; (the music
    fold) each new circuit its own song, NEON HARBOR its acid one."""
    songs = export_songs()
    assert set(CIRCUIT_SONG.values()) <= set(songs) and len(CIRCUIT_SONG) == CAT.N_CIRCUITS
    with Session() as s:
        s.m.advance(240)
        assert loaded_songs(s, songs) == {"title"}
        s.g.boot_to_home()
        s.m.advance(120)
        assert loaded_songs(s, songs) == {"garage"}
    seen = {}
    for event, (_name, track, *_rest) in enumerate(CAT.EVENTS):
        if track in seen:
            continue
        with Session() as s:
            s.g.boot_to_home()
            s.g.poke_career(credits=0, model=2, prog=11)
            s.g.enter_event(event, settle=120)
            assert s.u8("US_TRACK") == track
            seen[track] = loaded_songs(s, songs)
            assert max(sounding(s, 120)) >= 3, f"circuit {track}: its song is loaded and nothing is heard"
    # (int21) keyed by LAYOUT since the revisits (events 6..11 race layouts
    # 6..11): every layout plays its circuit's song (the music fold: each new
    # circuit its own; layout 11 GRAND CIRCUIT's)
    assert [CAT.circuit(t) for t in range(CAT.N_LAYOUTS)] == list(range(11)) + [5]
    assert seen == {t: {CIRCUIT_SONG[CAT.circuit(t)]} for t in range(CAT.N_LAYOUTS)}, \
        f"songs in memory by layout: {seen}"


def test_every_circuits_song_fades_right_down_before_another_loads():
    """The audio driver applies a volume at its next SONG tick, and songs differ
    in tick length: asked to fade and load in the same breath, one race song
    was cut at 46 % of its level and three at 32 % (the composer's finding,
    after audit-2). The game now holds the silence for two frames before it
    loads. On every circuit, mid-race, a change of song is asked for the way
    the flag asks for the sting, and the old song is followed down: stepwise,
    and to under a tenth of its level before the driver stops it."""
    songs = export_songs()
    seen = set()
    for event, (_name, track, *_rest) in enumerate(CAT.EVENTS):
        if track in seen:
            continue
        seen.add(track)
        with Session() as s:
            s.g.boot_to_home()
            s.g.poke_career(credits=0, model=2, prog=11)
            s.g.enter_event(event, settle=120)
            s.m.advance(240)
            start = music_level(s)
            assert start > 60, f"circuit {track}: no music to fade"
            nxt = s.at("US_SONG_NEXT")
            s.m.write_bytes(D.W, nxt, bytes([int(song_ids()["win"]) + 1]))
            s.m.write_bytes(D.W, s.at("US_MSTING"), bytes([1]))   # (fgt_snd.asm's sting: the linear path)
            levels = []
            for _ in range(30):
                s.m.advance(1)
                levels.append((music_level(s), sum(1 for v in voices(s)[:6] if v["env"] > 0)))
            stop = next((i for i, (_l, v) in enumerate(levels)
                         if v == 0 and all(x[1] == 0 for x in levels[i:i + 3])), None)
            assert stop is not None and stop >= 6, f"circuit {track}: the song was stopped at frame {stop}: {levels}"
            down = [l for l, _v in levels[:stop]]
            assert all(b <= a for a, b in zip(down, down[1:])), f"circuit {track}: the level rose: {down}"
            assert len(set(down)) >= 5, f"circuit {track}: too few steps: {down}"
            assert down[-1] * 10 <= start, \
                f"circuit {track}: stopped at {down[-1]} of {start} ({down})"
            s.m.advance(120)
            assert loaded_songs(s, songs) == {"win"}, "the song asked for did not load"


def tad_slice_at(s: Session) -> int:
    """Where the audio driver keeps the bytes of a song it sends a frame
    (TadPrivate_bytesToTransferPerFrame): TAD's .bss starts at the
    allocator's tad_bss pin (ES_TAD_BSS — engine/features/audio/
    tad_wrapper.asm asserts Tad_flags lands there), and the variable sits
    after the .res declarations ahead of it in vendor/tad/tad-audio.s."""
    import re
    src = (SUPERFORGE / "vendor" / "tad" / "tad-audio.s").read_text()
    bss = src[src.index("\n.bss\n"):]
    off = 0
    for m in re.finditer(r"^\s*(\w+):\s*\.res\s+(\d+)", bss, re.M):
        if m.group(1) == "TadPrivate_bytesToTransferPerFrame":
            return s.at("ES_TAD_BSS") + off
        off += int(m.group(2))
    raise AssertionError("tad-audio.s: no TadPrivate_bytesToTransferPerFrame in its .bss")


def test_the_race_hands_the_menu_its_song_slice_back():
    """Audit-8 A8-3 (a): at the flag the race shrinks the audio driver's
    loader to FGT_STING_SLICE bytes a frame (the podium sting over five
    frames: a PAL two-tick frame once overran loading it whole, audit-7
    A7-1), and the race scene's exit — its only way out — puts back
    FGT_SONG_SLICE for the menu's songs. A one-lap ROOKIE CUP 3, driven by
    the sweep's script: the slice in the driver's own variable before the
    green, a few frames after the flag, and on the menu's first frame."""
    import field_sweep as FS
    import re
    inc = (SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc").read_text()
    song, sting = (1 << int(re.search(rf"^{n}\s*=\s*1\s*<<\s*(\d+)", inc, re.M).group(1))
                   for n in ("FGT_SONG_SLICE", "FGT_STING_SLICE"))
    with Session() as s:
        at = tad_slice_at(s)
        D.on_grid(s, event=2, model=1, settle=1)
        before = s.m.read_u16(W, at)
        path = s.g.load_path(s.u8("US_TRACK"))
        state = {"side": 0, "hold": 0, "flip": 0}
        D.to_green(s)
        s.m.write_bytes(W, s.at("US_LAPS"), bytes((1,)))
        while s.g.race("US_PHASE") == 1:
            s.m.advance(1, pad1=FS.pad_for(s.g, s.g.cars(), path, state)[0])
        s.m.advance(8)
        after_flag = s.m.read_u16(W, at)
        for _ in range(60 * 30):
            if s.g.scene() != 2:
                break
            s.m.advance(1)
        assert s.g.scene() == 1, "the race never handed over to the menu"
        in_menu = s.m.read_u16(W, at)
    assert (before, after_flag, in_menu) == (song, sting, song), \
        f"the slice before the green, after the flag, in the menu: {before}, {after_flag}, {in_menu}"
