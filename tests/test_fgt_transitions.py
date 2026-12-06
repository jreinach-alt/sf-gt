"""SUPERFORGE GT — the music across the game's transitions (the owner's report:
"going from the title screen to the menus is a bit of a hard cut in the
music ... smooth all these out").

What the ROM must do (game/forge_gt/main.asm fgt_music_tick, fgt_fade;
scenes/menu.asm mn_card_*; engine/features/fgt_screen/fgt_screen_card.asm):

  * leaving a scene (or a menu page that changes the song) the music falls
    over ~45 frames (0.75 s) on a perceptual curve while the screen stays up;
    the screen's own fade-out overlaps the music's last ~15 frames;
  * the new song comes in over ~15 frames (0.25 s) on the same curve, from
    its first note;
  * the title's START: the confirm effect sounds first, then the music falls;
  * a sample bank's reload shows the LOADING card (the intro's lines, moving,
    and the word) instead of a black screen (test_fgt_audio_banks covers the
    card's frames and the menu's effects after each hold);
  * presses during the longer fade start nothing more.

Everything is read from the machine's output: the S-DSP's voice-volume
registers (the six music voices' VOLL / VOLR: the driver scales them by its
global music volume, so a fade moves exactly these), the effect voices'
envelopes on an effect's sample, the INIDISP the PPU is given, and the page
and scene the game shows. One journey (a module fixture) records every frame
of eight transitions; each test asserts on its own stretch.
"""
from __future__ import annotations

import statistics
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
from machine import MemoryType  # noqa: E402

DSP = MemoryType.SpcDspRegisters

FALL_MIN = 32           # frames from full to silent: the curve is 45, but the voices' VOL
                        # (the song's own times the driver's volume, rounded down) is 0
                        # from about its sixth step (int24: 14, and 8 into the race)
SCREEN_UP = 25          # frames into the fall the screen must still be at full brightness
RISE_MAX = 24           # frames from the new song's first sound to 90 % of its level: the
                        # curve's rise is 15, and a song loaded just before it may take the
                        # driver's first frames to accept the volume (the pause's RESTART: 21)
MID_MAX = 0.35          # the level half-way through the fall, of full (linear: 0.5)
SCREEN_OUT_MAX = 22     # the pause's way out: frames from the press to the switch (int24: 15 + 2 + 2)
TAIL_STEP = 0.06        # near silence (under a quarter of full), the most a frame may drop, of full


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def music_level(s: Session) -> int:
    r = s.m.read_bytes(DSP, 0, 128)
    return sum(max(r[v * 16], r[v * 16 + 1]) for v in range(6))


def frame(s: Session) -> dict:
    import test_fgt_audio_banks as AB
    ctl = s.m.read_bytes(W, s.at("ES_SM_CTL"), 4)
    ini = s.m.read_bytes(W, s.at("ES_SM_NMI") + 1, 1)[0]
    r = s.m.read_bytes(DSP, 0, 128)
    return dict(level=music_level(s), env=sum(r[v * 16 + 8] for v in range(6)),
                heard=sum(max(r[v * 16], r[v * 16 + 1]) for v in range(6) if r[v * 16 + 8]), fx=AB.fx_env(s),
                scene=ctl[0], phase=ctl[2], card=s.u8("US_MCARD"),
                bright=0 if ini & 0x80 else ini & 15, page=s.u8("US_PAGE"))


def settled(s: Session) -> bool:
    import test_fgt_audio_banks as AB
    if s.g.scene() == D.SCENE_MENU:
        return AB.screen_settled(s)
    return s.u8("ES_SM_CTL", None, 2) == 0 and s.u8("ES_FADE_CTL", None, 1) == 0 \
        and s.u8("ES_FADE_CTL", None, 0) == 15


def record(s: Session, press: dict | None, done, mash: dict | None = None, limit: int = 900,
           tail: int = 90) -> list:
    """Frames from a press (2 frames held; none for a transition the game
    starts) until `done(s)` — once the scene manager has left its running
    phase at least once, or a page reload has run — then `tail` frames more
    (the new song's rise).
    `mash`: a button pressed every 4th frame while the old scene is up or
    the LOADING card is (both must ignore it; the new page then reads its
    keys)."""
    rows = []
    page0 = s.u8("US_PAGE")
    if press:
        for _ in range(2):
            s.m.advance(1, pad1=press)
            rows.append(frame(s))
    scene0 = rows[0]["scene"] if rows else s.u8("ES_SM_CTL")
    for i in range(limit):
        on = rows and (rows[-1]["scene"] == scene0 or rows[-1]["card"])
        pad = mash if mash and on and i % 4 == 1 else None
        s.m.advance(1, pad1=pad)
        rows.append(frame(s))
        if any(r["phase"] or r["page"] != page0 for r in rows) and done(s):
            break
    else:
        raise AssertionError(f"the transition never ended: first {rows[0]}, last {rows[-1]}, "
                             f"pages {sorted({r['page'] for r in rows})}, music {s.u8('US_MLEV')} "
                             f"next {s.u8('US_SONG_NEXT')} reload {s.u16('US_MRELOAD', 'menu')}")
    for _ in range(tail):
        s.m.advance(1)
        rows.append(frame(s))
    return rows


def wait_racing(s: Session, extra: int):
    for _ in range(3000):
        if s.g.scene() == D.SCENE_RACE and s.g.race("US_PHASE") == 1:
            break
        s.m.advance(1)
    s.m.advance(extra)


class Watch:
    """The power-on rule, watched through the whole session (int25 audit-1
    F2), with the stage then running named for every find. Two of Mesen's
    own detectors, read after EVERY frame:

      * its debugger log, which names a CPU read of a byte nothing has
        written yet at the moment of the read ("[CPU] Uninitialized memory
        read: $00006D") — exact even when the same instruction or frame then
        writes it (`inc` of an unset counter, a flag read then cleared);
      * its per-address access counters (armed from power-on): work RAM,
        VRAM, OAM or CGRAM read while its WriteCounter is 0 — the PPU's and
        DMA's side too, which the CPU log does not see.

    A find stays recorded when the byte is written later. The end-of-walk
    list (get_uninitialized_reads) is "as of now": a byte read before its
    first write and written afterwards drops out of it, which is how the
    card path's reads went unseen. Installed by wrapping the session's
    Machine.advance in one-frame steps (the same emulation: the pads are
    latched per frame either way)."""

    LOG_LINE = "Uninitialized memory read: $"

    def __init__(self, s: Session, stage: str):
        import ctypes
        import numpy as np                     # (after the core is loaded: fgt_drive)
        import machine
        self.np, self.mr, self.s, self.stage = np, machine._mr, s, stage
        self.frame = 0
        self.found = []                        # (stage, frame, memory, address)
        self.types = list(self.mr.UNINIT_DETECT_MEMORY_TYPES)
        m = s.m
        self.bufs = {mt: (self.mr._AddressCounters * m.get_memory_size(mt))() for mt in self.types}
        self.seen = {mt: np.zeros(m.get_memory_size(mt), bool) for mt in self.types}
        self.dt = np.dtype([("rs", "<u8"), ("ws", "<u8"), ("es", "<u8"),
                            ("r", "<u4"), ("w", "<u4"), ("e", "<u4")], align=True)
        assert self.dt.itemsize == ctypes.sizeof(self.mr._AddressCounters)
        m._lib.GetDebuggerLog.restype = None
        m._lib.GetDebuggerLog.argtypes = [ctypes.c_char_p, ctypes.c_uint32]
        self.logbuf = ctypes.create_string_buffer(1 << 20)
        self.log = self.log_lines()           # (an earlier session's lines: not this one's)
        step = m.advance

        def advance(frames: int = 1, pad1=None, pad2=None):
            for _ in range(frames):
                step(1, pad1=pad1, pad2=pad2)
                self.sample()
            return m
        m.advance = advance
        self.sample()

    def log_lines(self) -> list:
        self.s.m._lib.GetDebuggerLog(self.logbuf, len(self.logbuf))
        return [ln for ln in self.logbuf.value.decode(errors="replace").split("\n") if self.LOG_LINE in ln]

    def sample(self):
        np = self.np
        self.frame += 1
        cur = self.log_lines()
        if cur[:len(self.log)] == self.log:
            new = cur[len(self.log):]
        else:                                  # (the log was reset, or rolled over)
            new = [ln for ln in cur if ln not in set(self.log)]
        self.log = cur
        self.found += [(self.stage, self.frame, "CPU", int(ln.split("$")[-1], 16)) for ln in new]
        for mt in self.types:
            buf = self.bufs[mt]
            self.s.m._lib.GetMemoryAccessCounts(0, len(buf), int(mt), buf)
            a = np.frombuffer(buf, dtype=self.dt)
            new = (a["w"] == 0) & (a["r"] > 0) & ~self.seen[mt]
            if new.any():
                self.seen[mt] |= new
                self.found += [(self.stage, self.frame, mt.name, int(x)) for x in np.flatnonzero(new)]

    def report(self) -> list:
        """The finds, an entry per stage and detector, work-RAM addresses
        named through the build's symbol map."""
        import play
        sm = play.load_map()
        spans = [(e["start"], e["size"], e["sym"]) for e in sm["globals"] if e.get("class") in ("wram", "dp")]
        spans += [(e["start"], e["size"], e["sym"]) for sc in sm["scenes"].values()
                  for e in sc["placements"] if e.get("class") in ("wram", "dp")]

        def wram(a):
            hit = sorted({f"{sym}+{a - st}" for st, n, sym in spans if st <= a < st + n})
            return f"{a:#07x}" + (f" ({'/'.join(hit)})" if hit else "")

        def name(mem, a):
            if mem == "SnesWorkRam":
                return wram(a)
            bank, off = a >> 16, a & 0xFFFF
            if mem == "CPU" and bank in (0x7E, 0x7F):
                return f"${a:06X} " + wram(((bank - 0x7E) << 16) | off)
            if mem == "CPU" and not bank & 0x40 and off < 0x2000:
                return f"${a:06X} " + wram(off)
            return f"${a:06X}"
        out = {}
        for stage, fr, mem, a in self.found:
            out.setdefault((stage, mem), []).append((fr, a))
        return [f"{stage}: {mem} {len(v)} address(es) from frame {v[0][0]}: "
                f"{', '.join(name(mem, a) for _f, a in v[:8])}"
                for (stage, mem), v in out.items()]


@pytest.fixture(scope="module")
def journey():
    import test_forge_gt_ending as E
    out = {}
    with Session(uninit=True) as s:
        g = s.g
        w = Watch(s, "power-on, the intro, the title")
        out["watch"] = w
        g.pass_intro(at=60)
        s.m.advance(300)                             # the title's song well in
        w.stage = "title -> DRIVERS (the card)"
        out["title"] = record(s, {"start": True},
                              lambda s: s.g.scene() == D.SCENE_MENU and settled(s),
                              mash={"start": True, "a": True})
        out["title_page"] = s.u8("US_PAGE")
        w.stage = "DRIVERS -> NEW DRIVER -> HOME"
        g.pick_driver(0, "JRX")
        g.poke_career(credits=500000, model=7, parts=0, prog=E.GF)
        s.m.advance(120)
        g.home_pick(0)                               # EVENTS
        s.m.advance(60)
        w.stage = "EVENTS -> race"
        out["race"] = record(s, {"a": True},
                             lambda s: s.g.scene() == D.SCENE_RACE and settled(s),
                             mash={"a": True})
        wait_racing(s, 120)
        g.tap("start", settle=8)                      # the pause: RESTART RACE
        g.tap("down", settle=8)
        w.stage = "pause: RESTART RACE"
        out["restart"] = record(s, {"a": True},
                                lambda s: s.g.scene() == D.SCENE_RACE and s.u8("ES_SM_CTL", None, 2) == 0
                                and settled(s))
        wait_racing(s, 120)
        g.tap("start", settle=8)                      # the pause: EXIT TO MENU
        for _ in range(2):
            g.tap("down", settle=8)
        w.stage = "pause: EXIT TO MENU (the card)"
        out["exit"] = record(s, {"a": True},
                             lambda s: s.g.scene() == D.SCENE_MENU and settled(s))
        out["exit_page"] = s.u8("US_PAGE")
        w.stage = "EVENTS -> race, to the flag"
        g.tap("a", settle=2)                           # event 0 again, home on its laps
        g.wait_scene(D.SCENE_RACE, settle=2)
        wait_racing(s, 30)
        s.m.write_bytes(W, E.car_field(s, "LAP", 0), bytes([s.u8("US_LAPS") + 1, 0]))
        for _ in range(3000):                          # the flag: the sting (not a transition)
            if s.g.race("US_PHASE") >= 2:
                break
            s.m.advance(1)
        out["sting"] = []
        while s.u8("ES_SM_CTL", None, 2) != 1:          # (the finish hold, then the switch)
            s.m.advance(1)
            out["sting"].append(frame(s))
            assert len(out["sting"]) < 3000
        w.stage = "race -> RESULTS (the card)"
        out["results"] = record(s, None, lambda s: s.g.scene() == D.SCENE_MENU and settled(s))
        out["results_page"] = s.u8("US_PAGE")
        s.m.advance(60)
        w.stage = "RESULTS -> EVENTS"
        out["events"] = record(s, {"a": True},                 # RESULTS -> EVENTS: a song only
                               lambda s: s.u8("US_PAGE") != E.MP_RESULTS and settled(s))
        out["events_page"] = s.u8("US_PAGE")
    return out


def fall(rows: list, what: str) -> dict:
    """The fall's frames: full (the median level before it), its start (the
    first frame under 97 % of full), its end (the first silent frame)."""
    lv = [r["level"] for r in rows]
    full = statistics.median(lv[:2]) if lv[0] else 0
    # (a transition the game starts has no press frames: full is the first frame's)
    full = max(full, lv[0])
    assert full > 60, f"{what}: no music before the transition ({lv[:4]})"
    t0 = next(i for i, v in enumerate(lv) if v < full * 0.97)
    t1 = next(i for i in range(t0, len(lv)) if lv[i] == 0)
    return dict(full=full, t0=t0, t1=t1, lv=lv)


def check_fall(rows: list, what: str, screen_up=SCREEN_UP) -> dict:
    f = fall(rows, what)
    full, t0, t1, lv = f["full"], f["t0"], f["t1"], f["lv"]
    seg = lv[t0:t1 + 1]
    assert t1 - t0 >= FALL_MIN, f"{what}: the music fell in {t1 - t0} frames — a cut, not a fade: {seg}"
    assert all(b <= a for a, b in zip(seg, seg[1:])), f"{what}: the level rose during the fall: {seg}"
    mid = lv[t0 + (t1 - t0) // 2]
    assert mid <= full * MID_MAX, \
        f"{what}: half-way through the fall the level is {mid} of {full} — a linear fade, not the curve: {seg}"
    tail = [(a - b) for a, b in zip(seg, seg[1:]) if a <= full / 4]
    assert max(tail, default=0) <= full * TAIL_STEP, \
        f"{what}: a step of {max(tail)} (of {full}) near silence: {seg}"
    up = [r["bright"] for r in rows[t0:t0 + screen_up]]
    assert min(up) == 15, f"{what}: the screen dimmed in the music's first {screen_up} frames: {up}"
    return f


def check_rise(rows: list, f: dict, what: str):
    """The new song's rise, on the voices that are SOUNDING (VOL of a voice
    whose envelope is up: a voice the old song left keyed off keeps its last
    VOL in the S-DSP until the new song writes it), as a 4-frame running
    maximum (a note's gaps): from its first sound after the black to 90 % of
    its level, in 4..RISE_MAX frames."""
    h = [r["heard"] for r in rows]
    z = next(i for i in range(f["t1"], len(h)) if h[i] == 0)        # the old song gone
    s0 = next(i for i in range(z, len(h)) if h[i] > 0)              # the new one's first sound
    w = [0] * s0 + [max(h[max(s0, i - 3):i + 1]) for i in range(s0, len(h))]
    u0 = s0
    new = statistics.median(w[-20:])
    assert new > 60, f"{what}: the new song never came up ({w[-20:]})"
    u1 = next(i for i in range(u0, len(w)) if w[i] >= 0.9 * new)
    assert u1 - u0 <= RISE_MAX, f"{what}: the new song took {u1 - u0} frames to come in: {w[u0:u1 + 1]}"
    assert u1 - u0 >= 4, f"{what}: the new song cut in ({u1 - u0} frames): {w[u0:u1 + 1]}"


def test_title_start_sounds_the_confirm_then_the_music_falls_then_the_screen(journey):
    """START on the title: the confirm effect keys on in the S-DSP before the
    music has started to fall; the music then falls over ~45 frames on the
    curve while the screen stays up; DRIVERS comes up with its song coming
    in over ~15 frames; and the presses mashed through the fade (START, A)
    opened nothing more (one transition, to DRIVERS)."""
    rows = journey["title"]
    f = check_fall(rows, "title -> DRIVERS")
    kon = next((i for i, r in enumerate(rows) if r["fx"] > 0), None)
    assert kon is not None and kon < f["t0"], \
        f"the confirm effect keyed on at {kon}, the music fell from {f['t0']}"
    # the effect is not cut: it is still sounding (or has ended by itself) while the music is up
    fx = [r["fx"] for r in rows[kon:f["t0"]]]
    assert len(fx) >= 8, f"the music started falling {len(fx)} frames after the confirm"
    check_rise(rows, f, "title -> DRIVERS")
    import play
    assert journey["title_page"] == play.MP_FILE


@pytest.mark.parametrize("what", ["race", "results", "events"])
def test_every_transition_falls_on_the_curve_with_the_screen_up_and_the_song_comes_in(journey, what):
    """menu -> race, race -> RESULTS and RESULTS -> EVENTS (a song-only
    load): the fall, the screen held up through its first SCREEN_UP frames,
    the new song's rise."""
    rows = journey[what]
    f = check_fall(rows, what)
    check_rise(rows, f, what)


@pytest.mark.parametrize("what", ["restart", "exit"])
def test_the_pauses_way_out_does_not_wait_on_silence_and_the_song_comes_in(journey, what):
    """RESTART RACE and EXIT TO MENU leave from the pause, where the driver
    holds the music (every music voice's envelope at rest): there is nothing
    to fall, so nothing is waited for — the screen's fade starts at once and
    the scene switches within int24's time (its fifteen-frame fade and a few
    frames), which keeps RESTART RACE's song loading in the fade as int24's
    did (its countdown and engine land on int24's frames). The
    next song then comes in over its rise, not cut in."""
    rows = journey[what]
    switch = next(i for i, r in enumerate(rows) if r["phase"] == 2)
    assert max(r["env"] for r in rows[:switch]) == 0, f"{what}: music sounded in the pause"
    assert switch <= SCREEN_OUT_MAX, f"{what}: the scene switched {switch} frames after the press"
    lv = [r["level"] for r in rows]
    t1 = next(i for i, r in enumerate(rows) if r["bright"] == 0)
    f = dict(lv=lv, t1=t1)
    check_rise(rows, f, what)


def test_the_flags_sting_is_int24s(journey):
    """The win / lose sting at the flag is untouched: the race song falls in
    about eight frames (two linear levels a frame), the screen never dims."""
    rows = journey["sting"]
    lv = [r["level"] for r in rows]
    t0 = next(i for i, v in enumerate(lv) if v < lv[0] * 0.97)
    t1 = next(i for i in range(t0, len(lv)) if lv[i] == 0)
    assert t1 - t0 <= 10, f"the sting's fall took {t1 - t0} frames: {lv[t0:t1 + 1]}"
    assert min(r["bright"] for r in rows) == 15


def test_presses_during_a_fade_start_nothing_more(journey):
    """The title's fade was mashed with START and A every fourth frame, and
    the menu's race start with A: one scene change each, and no menu page
    opened on the way (the title lands on DRIVERS; the race scene comes once)."""
    import play
    assert journey["title_page"] == play.MP_FILE
    scenes = [r["scene"] for r in journey["race"]]
    changes = sum(1 for a, b in zip(scenes, scenes[1:]) if a != b)
    assert changes == 1, f"menu -> race changed scene {changes} times"
    pages = {r["page"] for r in journey["title"] if r["scene"] == D.SCENE_MENU}
    assert pages == {play.MP_FILE}, f"pages shown after the title: {pages}"


def test_no_byte_is_read_before_it_is_written_through_the_transitions(journey):
    """The power-on rule across every transition, checked on EVERY frame
    (Watch), not only at the end: title -> DRIVERS through the LOADING card,
    NEW DRIVER -> HOME, EVENTS -> race, the pause's RESTART RACE and EXIT TO
    MENU (the card), race -> RESULTS (the card), RESULTS -> EVENTS (the
    journey); and, in a DEBUG session of its own, HOME -> MUSIC TEST, a piece
    in the title's bank played and stopped, and B back to HOME through the
    card. int25's card path read US_MTICK and the bars' buffer before the
    menu first wrote them (audit-1 F2), which the end-of-walk list cannot
    see: both were written later."""
    import play
    import test_forge_gt_musictest as MT
    import test_fgt_audio_banks as AB
    finds = journey["watch"].report()
    with Session(uninit=True) as s:
        w = Watch(s, "DEBUG: power-on, the title, HOME, MUSIC TEST")
        MT.open_music_test(s)
        w.stage = "MUSIC TEST: NO. 01 TITLE (the title's bank), played and stopped"
        MT.go_to(s, 0)
        MT.press_and_watch(s, "TITLE")
        s.m.advance(2, pad1={"b": True})
        for _ in range(120):
            s.m.advance(1)
            if MT.stat(s) == "STOPPED":
                break
        assert MT.stat(s) == "STOPPED"
        w.stage = "MUSIC TEST -> HOME (B: the card)"
        s.m.advance(2, pad1={"b": True})
        for _ in range(1500):
            s.m.advance(1)
            if s.u8("US_PAGE") == play.MP_HOME and AB.screen_settled(s):
                break
        else:
            raise AssertionError("B from the music test never came home")
        s.m.advance(60)
        finds += w.report()
    assert not finds, "read before written:\n  " + "\n  ".join(finds)
