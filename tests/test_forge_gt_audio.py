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
from fgt_drive import Session  # noqa: E402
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
    must be higher notes, and the ladder's ends about two octaves apart."""
    with Session() as s:
        D.on_grid(s, event=2, model=5)           # a quick car on the oval
        D.rivals_away(s)
        D.to_green(s)
        by_rev, srcs = {}, {}
        for _ in range(700):
            rev = s.g.race("US_REV")
            s.m.advance(1, pad1={"b": True})
            for v in SFX_VOICES:
                vv = voices(s)[v]
                if vv["env"] > 0 and vv["pitch"]:
                    srcs[vv["src"]] = srcs.get(vv["src"], 0) + 1
                    by_rev.setdefault(rev, []).append((vv["src"], vv["pitch"]))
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

    title -> menu   nothing is waiting to load, so the music follows the whole
                    sixteen-frame fade: the level never rises on the way down,
                    it is silent before the scene changes, and it takes at
                    least twelve frames to get there (a fade, not a cut);
    menu -> race    the circuit's song has to load during the fade, so the
                    music is down in half the time — but still stepwise, and
                    the load begins only after the level has fallen to a
                    quarter. In both, the next scene's music then comes up."""
    with Session() as s:
        s.m.advance(240)                         # the title song is playing
        full = music_level(s)
        assert full > 100, "no music on the title screen"
        s.m.advance(1, pad1={"start": True})
        down = []
        while s.g.scene() == D.SCENE_TITLE:
            s.m.advance(1)
            down.append(music_level(s))
            assert len(down) < 60
        assert all(b <= a for a, b in zip(down, down[1:])), f"the level rose during the fade: {down}"
        assert down[-1] == 0, f"the scene changed with the music at {down[-1]} of {full}"
        steps = len({v for v in down if 0 < v < full})
        first_silent = down.index(0)
        assert first_silent >= 12 and steps >= 8, \
            f"silent after {first_silent} frames in {steps} steps — a cut, not a fade: {down}"
        s.m.advance(120)
        menu_full = music_level(s)
        assert menu_full > 100, "the menu's music never came up"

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
            assert len(down) < 60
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
