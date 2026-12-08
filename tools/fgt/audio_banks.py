#!/usr/bin/env python3
"""SUPERFORGE GT's audio banks: a sample set per song (or group of songs).

The audio CPU holds ONE set of samples and effects at a time (TAD's "common
audio data") and a song on top of it. The game used to have one set for all
eleven songs. With banks, each song names the bank it plays in; a song whose
bank differs from the one loaded reloads the common data first
(`Tad_ReloadCommonAudioData`), and only then.

A bank is a TAD project this script writes under build/:

* the songs' own instruments and samples -- for a song with a song directory
  (`assets/fgt_audio/banks.json` "song_dirs"), the instruments its MML's `@`
  lines name, taken from that directory's `fgt.terrificaudio`; for a song
  without one, the instruments of the committed project
  (`assets/fgt_audio/fgt.terrificaudio`, the old voices);
* ALL 44 sound effects, in the committed export order, from
  `assets/fgt_audio/sound-effects.txt`, each with its own committed sample
  (renamed `<name>_sfx` where a song's instrument of the same name differs).
  A FRONT-END bank (title, garage, results) holds no race-only sample: the
  engine voices, the rivals' pack, `squeal` and `rumble` are replaced by one
  silent block (`fx_absent`), so the effects that use them -- which no
  front-end scene can play (tests/test_fgt_audio_banks.py proves it from the
  code) -- keep their ids but cost 9 bytes.

    # how one song directory fits, as a bank of its own (the composer's tool)
    python3 tools/fgt/audio_banks.py check DIR [--song NAME] [--effects front|race]
    # every bank of banks.json, built and measured
    python3 tools/fgt/audio_banks.py report
    # the linked export (assets/fgt_audio/banks_export/)
    python3 tools/fgt/audio_banks.py export [--silent] [--out DIR]

`check` exits 0 when the song fits with at least MARGIN (512) bytes free.

The compiler is FGT_TAD_COMPILER (default ~/toolchains/tad-sf/tad-compiler, then
`tad-compiler` on PATH): the PATCHED one of assets/fgt_audio/README.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUDIO = os.path.join(ROOT, "assets", "fgt_audio")
LAYOUT = os.path.join(AUDIO, "banks.json")
BUILD = os.path.join(ROOT, "build", "fgt_banks")

ARAM = 65536
DRIVER_END = 0x10E8          # the driver and its variables (README "Numbers")
MARGIN = 512                 # the least a song may leave free
ECHO_STEP = 2048             # bytes of echo buffer per 16 ms (EDL)

FRONT_SONGS = ("title", "garage", "results")   # played only in the title and menu scenes
# the effects only the race scene can play (tests/test_fgt_audio_banks.py
# proves no title / menu code path queues one); their samples are left out of
# the front-end banks
RACE_ONLY_EFFECTS = tuple(
    ["rocket_squeal", "tyre_squeal", "offroad_rumble", "splash", "cone_bonk"]   # (new tracks: the fish-out, a knocked cone)
    + ["engine_%s%s" % (f, v) for f in ("four", "v8", "flat", "six", "proto")
       for v in ("", "_t", "_x", "_tx")]
    + ["rival_four", "rival_v8", "rival_flat", "rival_six", "rival_proto", "rival_pack"])
ABSENT = "fx_absent"
SILENT = "silent"
SFX_SUFFIX = "_sfx"
BOOT_PAD = "boot_pad"
INC = os.path.join(ROOT, "game", "forge_gt", "forge_gt.inc")

_MML_INST = re.compile(r"^@(\S+)\s+(\S+)")
_SFX_HEAD = re.compile(r"^===\s*(\S+)\s*===")
_SFX_SET = re.compile(r"^(\s*)(set_instrument\w*)(\s+)(\S+)(.*)$")
_ECHO = re.compile(r"^#EchoLength\s+(\d+)")


def compiler():
    c = os.environ.get("FGT_TAD_COMPILER")
    if c:
        return c
    d = os.path.expanduser("~/toolchains/tad-sf/tad-compiler")
    return d if os.path.exists(d) else "tad-compiler"


def _strip(line):
    return line.split(";", 1)[0].rstrip()


def _load(path):
    with open(path) as f:
        return json.load(f)


def base_project():
    return _load(os.path.join(AUDIO, "fgt.terrificaudio"))


def layout():
    return _load(LAYOUT)


def default_effects(song):
    return "front" if song in FRONT_SONGS else "race"


# ---------------------------------------------------------------------------
# what a song and the effects use
# ---------------------------------------------------------------------------
def _entries(proj):
    """{name: (kind, entry)} over a project's instruments and samples."""
    out = {}
    for kind in ("instruments", "samples"):
        for e in proj.get(kind, []):
            if e["name"] in out:
                raise SystemExit("audio_banks: duplicate name %r" % e["name"])
            out[e["name"]] = (kind, e)
    return out


def mml_instruments(mml_path):
    """The project instrument names a song's `@` definition lines use, in order."""
    names = []
    with open(mml_path) as f:
        for n, raw in enumerate(f, 1):
            line = _strip(raw)
            m = _MML_INST.match(line)
            if not m:
                if line.lstrip().startswith("@"):
                    raise SystemExit("audio_banks: %s:%d: indented @ line" % (mml_path, n))
                continue
            if m.group(2) not in names:
                names.append(m.group(2))
    return names


def rename_mml_instruments(text, ren):
    """Rename the project instrument on `@` definition lines only."""
    out = []
    for raw in text.splitlines(True):
        m = _MML_INST.match(_strip(raw))
        if m and m.group(2) in ren:
            i = raw.index(m.group(2), len(m.group(1)) + 1)
            raw = raw[:i] + ren[m.group(2)] + raw[i + len(m.group(2)):]
        out.append(raw)
    return "".join(out)


def echo_bytes(mml_path):
    with open(mml_path) as f:
        for raw in f:
            m = _ECHO.match(_strip(raw))
            if m:
                return int(m.group(1)) // 16 * ECHO_STEP
    return 0


def effect_uses(sfx_text):
    """{instrument: [effects]} from a sound-effects.txt."""
    uses, cur = {}, None
    for raw in sfx_text.splitlines():
        line = _strip(raw)
        h = _SFX_HEAD.match(line)
        if h:
            cur = h.group(1)
            continue
        m = _SFX_SET.match(line)
        if m:
            uses.setdefault(m.group(4), [])
            if cur not in uses[m.group(4)]:
                uses[m.group(4)].append(cur)
    return uses


def race_only_samples(sfx_text):
    """The samples ONLY race-only effects use."""
    out = []
    for inst, effs in effect_uses(sfx_text).items():
        if all(e in RACE_ONLY_EFFECTS for e in effs):
            out.append(inst)
    return sorted(out)


def _rename_in_sfx(text, old, new):
    out = []
    for raw in text.splitlines(True):
        m = _SFX_SET.match(raw.rstrip("\n"))
        if m and m.group(4) == old:
            raw = "%s%s%s%s%s\n" % (m.group(1), m.group(2), m.group(3), new, m.group(5))
        out.append(raw)
    return "".join(out)


def _write_silent_wav(path, n=16):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(32000)
        w.writeframes(b"\0\0" * n)


def _same(a, b):
    """Two instrument entries alike but for where their source file lives."""
    ka, ea = a
    kb, eb = b
    if ka != kb:
        return False
    da = {k: v for k, v in ea.items() if k not in ("source", "comment")}
    db = {k: v for k, v in eb.items() if k not in ("source", "comment")}
    return da == db and _digest(ea["_abs"]) == _digest(eb["_abs"])


def _digest(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


# ---------------------------------------------------------------------------
# a bank's project
# ---------------------------------------------------------------------------
def song_source(song, song_dir, mml_name=None):
    """(mml path, {instrument name: (kind, entry with _abs)}) for one song.
    `mml_name`: the MML file's name in the directory when it is not the
    song's (a per-bank variant: `win_race_a.mml` played as `win`)."""
    mml_name = mml_name or song
    if song_dir is None:
        proj, base = base_project(), AUDIO
        src = [s["source"] for s in proj["songs"] if s["name"] == song]
        if not src:
            raise SystemExit("audio_banks: no song %r in the committed project" % song)
        mml = os.path.join(base, src[0])
    else:
        base = os.path.abspath(song_dir)
        proj = _load(os.path.join(base, "fgt.terrificaudio"))
        mml = os.path.join(base, "mml", mml_name + ".mml")
        if not os.path.exists(mml):
            mml = os.path.join(base, mml_name + ".mml")
    ents = _entries(proj)
    used = {}
    for name in mml_instruments(mml):
        if name not in ents:
            raise SystemExit("audio_banks: %s names %r, not in %s's project" % (mml, name, song))
        kind, e = ents[name]
        e = dict(e)
        e["_abs"] = os.path.join(base, e["source"])
        used[name] = (kind, e)
    return mml, used


def make_bank(out, songs, effects, silent=False, base_all=False, boot_pad=0):
    """Write a TAD project for `songs` [(name, song_dir or None)] at `out`.

    effects: "race" (all effect samples) or "front" (race-only ones absent).
    silent: every song instrument on one silent block (the capture build).
    base_all: every instrument of the committed project, used or not, in its
    order (the old-voice bank: its common data is then the committed export's).
    boot_pad: BRR blocks of silence appended as the bank's LAST sample, which
    nothing plays (no other source number moves). The title's bank loads from
    power-on at FGT_BOOT_SLICE a frame, so its size sets the frame of the
    title's first note; the pad makes that load the frames it must take
    (banks.json "boot_pad"; `report` prints the frames).
    Returns {"songs": [...], "echo": {song: bytes}}.
    """
    base = base_project()
    sfx_text = open(os.path.join(AUDIO, base["sound_effect_file"])).read()
    base_ents = _entries(base)
    for name, (kind, e) in base_ents.items():
        e["_abs"] = os.path.join(AUDIO, e["source"])
    fx_used = effect_uses(sfx_text)
    absent = set(race_only_samples(sfx_text)) if effects == "front" else set()
    if effects not in ("race", "front"):
        raise SystemExit("audio_banks: effects must be race or front")

    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, "mml"))
    os.makedirs(os.path.join(out, "src"))

    # the songs' instruments, union by name (alike, or an error)
    song_ents, echo = {}, {}
    for song, sdir, *mname in songs:
        mml, used = song_source(song, sdir, mname[0] if mname else None)
        echo[song] = echo_bytes(mml)
        ren = {}
        for name, ke in used.items():
            if name in song_ents and not _same(song_ents[name], ke):
                # two songs of the bank tune the same name differently: this
                # song's gets a name of its own (its @ lines are renamed; no
                # note changes)
                ren[name] = "%s__%s" % (name, song)
                ke = (ke[0], dict(ke[1], name=ren[name]))
                name = ren[name]
            song_ents.setdefault(name, ke)
        with open(mml) as f:
            text = f.read()
        if ren:
            text = rename_mml_instruments(text, ren)
        with open(os.path.join(out, "mml", song + ".mml"), "w") as f:
            f.write(text)

    copied = {}

    def place(abs_path):
        """Copy a source into the bank once (by content); its project path."""
        d = _digest(abs_path)
        if d not in copied:
            stem, ext = os.path.splitext(os.path.basename(abs_path))
            rel = "src/%s_%s%s" % (stem, d[:8], ext)
            shutil.copy(abs_path, os.path.join(out, rel))
            copied[d] = rel
        return copied[d]

    insts, samps = [], []

    def emit(kind, e, name=None):
        e = {k: v for k, v in e.items() if k != "_abs"}
        if name:
            e["name"] = name
        (insts if kind == "instruments" else samps).append(e)

    # effects first, in the committed project's order (an all-race bank of
    # the committed songs is then the committed project itself)
    if silent:
        _write_silent_wav(os.path.join(out, "src", SILENT + ".wav"))
    if absent:
        _write_silent_wav(os.path.join(out, "src", ABSENT + ".wav"))
        emit("samples", {"name": ABSENT, "source": "src/%s.wav" % ABSENT, "loop": "loop_reset_filter",
                         "loop_setting": 0, "evaluator": "default", "ignore_gaussian_overflow": False,
                         "sample_rates": [32000], "envelope": "gain F0",
                         "comment": "front-end banks: the race-only effects' samples are not here"})
    renamed = {}
    for name, (kind, e) in base_ents.items():
        in_fx = name in fx_used
        in_song = name in song_ents
        if not in_fx and not in_song:
            if base_all and not silent:
                e2 = dict(e)
                e2["source"] = place(e["_abs"])
                emit(kind, e2)
            continue
        if not in_fx:
            if not silent and _same(song_ents[name], (kind, e)):
                # an old-voice song's instrument: in the committed order
                e2 = dict(e)
                e2["source"] = place(e["_abs"])
                emit(kind, e2)
                song_ents.pop(name)
            continue
        if in_fx:
            if name in absent:
                renamed[name] = ABSENT
                continue
            if in_song and (silent or not _same(song_ents[name], (kind, e))):
                renamed[name] = name + SFX_SUFFIX
                e2 = dict(e)
                e2["source"] = place(e["_abs"])
                emit(kind, e2, name + SFX_SUFFIX)
                continue
            e2 = dict(e)
            e2["source"] = place(e["_abs"])
            emit(kind, e2)
            if in_song:
                song_ents.pop(name)        # the same instrument serves both
    for name, (kind, e) in song_ents.items():
        e2 = dict(e)
        if silent:
            e2["source"] = "src/%s.wav" % SILENT    # (every rate and range kept)
            e2["loop"] = "loop_reset_filter"
            e2["evaluator"] = "default"
            e2["loop_setting"] = 0
            e2["comment"] = "silent (capture build)"
        else:
            e2["source"] = place(e["_abs"])
        emit(kind, e2)
    if boot_pad:
        _write_silent_wav(os.path.join(out, "src", BOOT_PAD + ".wav"), 16 * boot_pad)
        emit("samples", {"name": BOOT_PAD, "source": "src/%s.wav" % BOOT_PAD, "loop": "none",
                         "evaluator": "default", "ignore_gaussian_overflow": False,
                         "sample_rates": [32000], "envelope": "gain F0",
                         "comment": "silence nothing plays: the bank's load from power-on takes "
                                    "the frames banks.json asks (boot_pad)"})

    text = sfx_text
    for old, new in renamed.items():
        text = _rename_in_sfx(text, old, new)
    with open(os.path.join(out, "sound-effects.txt"), "w") as f:
        f.write(text)
    proj = {k: v for k, v in base.items() if k not in ("instruments", "samples", "songs")}
    proj["instruments"] = insts
    proj["samples"] = samps
    proj["songs"] = [{"name": e[0], "source": "mml/%s.mml" % e[0]} for e in songs]
    with open(os.path.join(out, "fgt.terrificaudio"), "w") as f:
        json.dump(proj, f, indent=1)
        f.write("\n")
    return {"songs": [e[0] for e in songs], "echo": echo}


def compile_bank(out, info, tc=None):
    """common.bin and <song>.bin in `out`; {"common", song: size} and the
    per-song ARAM accounting; raises on a compile error."""
    tc = tc or compiler()
    proj = os.path.join(os.path.abspath(out), "fgt.terrificaudio")

    def run(*args):
        r = subprocess.run([tc] + list(args), capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("audio_banks: %s %s failed:\n%s%s" % (tc, " ".join(args), r.stdout, r.stderr))
        return r

    run("common", "-o", os.path.join(out, "common.bin"), proj)
    common = os.path.getsize(os.path.join(out, "common.bin"))
    rows = []
    for song in info["songs"]:
        run("song", "-o", os.path.join(out, song + ".bin"), proj, song)
        size = os.path.getsize(os.path.join(out, song + ".bin"))
        size += size & 1                     # (the driver's loader keeps it word-aligned:
                                             # tad-compiler check counts the even size)
        echo = info["echo"][song]
        free = ARAM - DRIVER_END - common - size - echo
        rows.append({"song": song, "common": common, "song_data": size, "echo": echo, "free": free})
    return rows


def check_bank(out, tc=None):
    """tad-compiler check's verdict and text."""
    tc = tc or compiler()
    r = subprocess.run([tc, "check", os.path.join(os.path.abspath(out), "fgt.terrificaudio")],
                       capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def print_rows(rows, verdict=None):
    print("%-10s %8s %9s %7s %8s" % ("song", "common", "song", "echo", "free"))
    for r in rows:
        print("%-10s %8d %9d %7d %8d%s" % (r["song"], r["common"], r["song_data"], r["echo"], r["free"],
                                           "" if r["free"] >= MARGIN else "   << under %d B" % MARGIN))
    print("(free = %d - driver %d - common - song - echo; the least allowed is %d)"
          % (ARAM, DRIVER_END, MARGIN))


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------
def effects_only_common(effects, tc=None):
    """Bytes of common data the effects alone take (no song instrument)."""
    out = os.path.join(BUILD, "effects_only_" + effects)
    make_bank(out, [], effects)
    tc = tc or compiler()
    r = subprocess.run([tc, "common", "-o", os.path.join(out, "common.bin"),
                        os.path.join(os.path.abspath(out), "fgt.terrificaudio")],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("audio_banks: effects-only common data failed:\n" + r.stdout + r.stderr)
    return os.path.getsize(os.path.join(out, "common.bin"))


def budget(effects, echo):
    """Room for a song's own samples (with their directory entries) plus its
    song data, keeping MARGIN free, given its echo buffer."""
    return ARAM - DRIVER_END - effects_only_common(effects) - echo - MARGIN


def _song_arg(tok, song=None):
    """`DIR` (a song directory; the song is its last path component, or
    `song`), `DIR:NAME`, or `old:NAME` (the committed old-voice version)."""
    if tok.startswith("old:"):
        return tok[4:], None
    if ":" in tok and not os.path.isdir(tok):
        d, n = tok.rsplit(":", 1)
        return n, d
    return song or os.path.basename(os.path.normpath(tok)), tok


def cmd_check(a):
    songs = [_song_arg(t, a.song if i == 0 else None) for i, t in enumerate(a.dirs)]
    first = songs[0][0]
    effects = a.effects or ("front" if all(default_effects(n) == "front" for n, *_ in songs) else "race")
    out = a.out or os.path.join(BUILD, "check_" + "_".join(n for n, *_ in songs))
    info = make_bank(out, songs, effects)
    print("bank project: %s  (effects: %s)" % (out, effects))
    rows = compile_bank(out, info)
    print_rows(rows)
    fx = effects_only_common(effects)
    own = rows[0]["common"] - fx
    worst = max(r["song_data"] + r["echo"] for r in rows)
    room = ARAM - DRIVER_END - fx - worst - MARGIN
    print("the effects take %d B of common data; the bank's songs' own samples (with their "
          "instrument entries) take %d B" % (fx, own))
    print("with the bank's largest song data + echo (%d B) and the %d B margin there is room for "
          "%d B of the songs' own samples; %+d B" % (worst, MARGIN, room, room - own))
    rc, text = check_bank(out)
    print("tad-compiler check: %s" % text)
    ok = rc == 0 and all(r["free"] >= MARGIN for r in rows)
    print("FITS" if ok else "DOES NOT FIT")
    return 0 if ok else 1


def layout_song(lay, e):
    """A bank's song entry: a name (its directory from `song_dirs`, or the
    committed project's old voices), or {"name", "dir", "mml"}: this bank's
    own version of the song (a sting written on the bank's voices: `win`
    from `songs/race_a/mml/win_race_a.mml`), the id the game asks for kept."""
    if isinstance(e, dict):
        return (e["name"], os.path.join(AUDIO, e["dir"]), e.get("mml"))
    d = lay.get("song_dirs", {}).get(e)
    return (e, os.path.join(AUDIO, d) if d else None, None)


def bank_song_names(b):
    return [e["name"] if isinstance(e, dict) else e for e in b["songs"]]


def build_layout(silent=False, root=None):
    """Every bank of banks.json under `root`; [(bank, rows)]."""
    lay = layout()
    root = root or os.path.join(BUILD, "silent" if silent else "banks")
    res = []
    for b in lay["banks"]:
        songs = [layout_song(lay, e) for e in b["songs"]]
        out = os.path.join(root, b["name"])
        info = make_bank(out, songs, b["effects"], silent=silent, base_all=b.get("base_all", False),
                         boot_pad=b.get("boot_pad", 0))
        rows = compile_bank(out, info)
        rc, text = check_bank(out)
        if rc:
            raise SystemExit("audio_banks: bank %s fails tad-compiler check:\n%s" % (b["name"], text))
        res.append((b, rows, out))
    return res


def boot_slice():
    """FGT_BOOT_SLICE, the bytes a frame the title's bank loads at from power-on."""
    with open(INC) as f:
        m = re.search(r"^FGT_BOOT_SLICE\s*=\s*(\d+)", f.read(), re.M)
    return int(m.group(1))


def boot_frames(row, slice_=None):
    """Frames the loader takes for a row's common data, then its song (each
    part rounded up to whole frames: tests/test_fgt_audio_banks.py pins the
    title's first note, which follows them)."""
    sl = slice_ or boot_slice()
    return -(-row["common"] // sl) + -(-row["song_data"] // sl)


def cmd_report(a):
    worst = None
    for b, rows, out in build_layout(silent=a.silent):
        print("== bank %s (effects: %s)  %s" % (b["name"], b["effects"], out))
        print_rows(rows)
        if "boot_pad" in b:
            sl = boot_slice()
            for r in rows:
                print("boot load of %s at FGT_BOOT_SLICE %d: %d + %d = %d frames (%d B of pad)"
                      % (r["song"], sl, -(-r["common"] // sl), -(-r["song_data"] // sl),
                         boot_frames(r, sl), 9 * b["boot_pad"]))
        for r in rows:
            worst = r["free"] if worst is None else min(worst, r["free"])
    return 0 if worst is not None and worst >= MARGIN else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="song directories as one bank")
    c.add_argument("dirs", nargs="+", metavar="DIR",
                   help="a song directory, DIR:SONG, or old:SONG (the committed old voices)")
    c.add_argument("--song")
    c.add_argument("--effects", choices=("front", "race"))
    c.add_argument("--out")
    r = sub.add_parser("report", help="every bank of banks.json")
    r.add_argument("--silent", action="store_true")
    e = sub.add_parser("export", help="the linked export")
    e.add_argument("--silent", action="store_true")
    e.add_argument("--out")
    a = p.parse_args(argv)
    if a.cmd == "check":
        return cmd_check(a)
    if a.cmd == "report":
        return cmd_report(a)
    import audio_banks_export
    return audio_banks_export.main(a)


if __name__ == "__main__":
    sys.exit(main())


def bank_srcn(bank_name, silent=False):
    """{instrument / sample name: its S-DSP source number (SRCN)} in a bank
    of banks.json, as tad-compiler numbers them: the instruments, then the
    samples, in the project's order, one number per entry (two entries on one
    file get two numbers; the BRR bytes are stored once). An effect's renamed
    copy is under its bank name (`<name>_sfx`). Measured: SAKURA RING's
    engine (`engine_four`) at 17 in race_f, as computed."""
    lay = layout()
    b = next(x for x in lay["banks"] if x["name"] == bank_name)
    out = os.path.join(BUILD, "srcn", bank_name)
    make_bank(out, [layout_song(lay, e) for e in b["songs"]], b["effects"], silent=silent,
              base_all=b.get("base_all", False), boot_pad=b.get("boot_pad", 0))
    proj = _load(os.path.join(out, "fgt.terrificaudio"))
    return {e["name"]: i for i, e in enumerate(proj["instruments"] + proj["samples"])}
