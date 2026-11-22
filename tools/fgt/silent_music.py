#!/usr/bin/env python3
"""SUPERFORGE GT's capture-only audio: every song silent, every effect real.

    python3 tools/fgt/silent_music.py plan
    python3 tools/fgt/silent_music.py build build/fgt_silent --compiler tad-compiler

For recording trailer footage with effects-only audio (`make forge_gt_silent`
-> build/forge_gt_silent.sfc). NEVER the shipping ROM.

The method is the owner's: split the samples so the effects keep theirs and
the songs' point at one silent sample. From the committed project
(assets/fgt_audio/fgt.terrificaudio -- never modified) this writes a copy
into the build tree that

* adds ONE silent sample (`samples/silent.wav`, 16 zero samples, looped at 0
  so a music voice keys on, runs its envelope and outputs zeros exactly as
  long as it would have sounded);
* points every instrument / sample the SONGS use at it;
* SPLITS an instrument used by a song AND a sound effect: the effects get a
  copy, `<name>_sfx`, on the real sample (sound-effects.txt is rewritten in
  the copy to name it), and only the songs' original goes silent.

Use is PARSED, not guessed: the songs' `@name instrument ...` definition lines
(the only place MML names a project instrument) and every `set_instrument*`
line in sound-effects.txt. A name that is not in the project, or a
sound-effect line that names an instrument any other way, is an error.

Song ids and sound-effect ids are untouched (the songs, the effects and their
export order are copied as they are), so the ROM's code is the same object as
`make forge_gt`'s; only the audio data differs. `build` checks that: the
generated `tad_audio_enums.inc` must equal the committed one byte for byte.
It also checks the compiler is the one the normal build uses: before the
silent export it re-exports the COMMITTED project and requires the result to
equal the committed export byte for byte (an unpatched compiler, or another
pin, fails there with the README pointer instead of deep in ld65).
"""
import argparse
import filecmp
import json
import os
import re
import subprocess
import sys
import tempfile
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUDIO = os.path.join(ROOT, "assets", "fgt_audio")
PROJECT = "fgt.terrificaudio"
COPY_NAME = PROJECT                  # same name: the enums header names it
SILENT_WAV = "samples/silent.wav"    # relative to the copy
SILENT_LEN = 16                      # one BRR block
SPLIT_SUFFIX = "_sfx"

_MML_INST = re.compile(r"^@(\S+)\s+(\S+)")
_SFX_HEAD = re.compile(r"^===\s*(\S+)\s*===")
_SFX_SET = re.compile(r"^(\s*)(set_instrument\w*)(\s+)(\S+)(.*)$")


def _strip(line):
    return line.split(";", 1)[0].rstrip()


def load(audio_dir=AUDIO):
    with open(os.path.join(audio_dir, PROJECT)) as f:
        return json.load(f)


def project_names(proj):
    """Every name an MML `@` line or a set_instrument may point at."""
    names = [i["name"] for i in proj["instruments"]] + [s["name"] for s in proj["samples"]]
    if len(set(names)) != len(names):
        raise SystemExit("silent_music: duplicate instrument/sample names in the project")
    return set(names)


def song_uses(proj, audio_dir=AUDIO):
    """{project instrument name: [songs]} from each song's @ definition lines."""
    known = project_names(proj)
    uses = {}
    for song in proj["songs"]:
        with open(os.path.join(audio_dir, song["source"])) as f:
            for n, raw in enumerate(f, 1):
                line = _strip(raw)
                m = _MML_INST.match(line)
                if not m:
                    if line.lstrip().startswith("@"):
                        raise SystemExit("silent_music: %s:%d: indented @ line" % (song["source"], n))
                    continue
                inst = m.group(2)
                if inst not in known:
                    raise SystemExit("silent_music: %s:%d: @%s names %r, not in the project"
                                     % (song["source"], n, m.group(1), inst))
                uses.setdefault(inst, [])
                if song["name"] not in uses[inst]:
                    uses[inst].append(song["name"])
    return uses


def sfx_uses(proj, audio_dir=AUDIO):
    """{project instrument name: [effects]} from sound-effects.txt."""
    known = project_names(proj)
    uses, cur = {}, None
    with open(os.path.join(audio_dir, proj["sound_effect_file"])) as f:
        for n, raw in enumerate(f, 1):
            line = _strip(raw)
            h = _SFX_HEAD.match(line)
            if h:
                cur = h.group(1)
                continue
            if not line.strip():
                continue
            m = _SFX_SET.match(line)
            if m:
                inst = m.group(4)
                if inst not in known:
                    raise SystemExit("silent_music: sound-effects.txt:%d: %r not in the project"
                                     % (n, inst))
                uses.setdefault(inst, [])
                if cur not in uses[inst]:
                    uses[inst].append(cur)
                continue
            # any other line that names an instrument would escape the split
            for tok in re.split(r"[\s,]+", line.strip()):
                if tok in known:
                    raise SystemExit("silent_music: sound-effects.txt:%d names instrument %r "
                                     "outside a set_instrument line" % (n, tok))
    return uses


def plan(proj, audio_dir=AUDIO):
    """(silenced, split, untouched): silenced = song-only names, split = names
    used by a song AND an effect (the effects get `<name>_sfx`)."""
    songs, sfx = song_uses(proj, audio_dir), sfx_uses(proj, audio_dir)
    known = project_names(proj)
    split = sorted(n for n in songs if n in sfx)
    silenced = sorted(n for n in songs if n not in sfx)
    for n in split:
        if n + SPLIT_SUFFIX in known:
            raise SystemExit("silent_music: split name %r already in the project" % (n + SPLIT_SUFFIX))
    untouched = sorted(known - set(songs))
    return {"songs": songs, "sfx": sfx, "silenced": silenced, "split": split,
            "untouched": untouched}


def _silent_entry(entry):
    """The same entry (name, pitch range / sample rates, envelope kept) on the
    silent sample, looped at 0."""
    e = dict(entry)
    e["source"] = SILENT_WAV
    e["loop"] = "loop_reset_filter"
    e["loop_setting"] = 0
    e["evaluator"] = "default"
    e["comment"] = "CAPTURE-ONLY: silenced for the songs (tools/fgt/silent_music.py)"
    return e


def make_copy(proj, p, out_dir, audio_dir=AUDIO):
    """Write the capture-only project into out_dir; return its path."""
    os.makedirs(os.path.join(out_dir, "samples"), exist_ok=True)
    rel = os.path.relpath(audio_dir, out_dir)

    def real(path):
        return os.path.join(rel, path).replace(os.sep, "/")

    song_set = set(p["songs"])
    split = set(p["split"])
    cp = json.loads(json.dumps(proj))
    for key in ("instruments", "samples"):
        out = []
        for e in proj[key]:
            if e["name"] in song_set:
                out.append(_silent_entry(e))
                if e["name"] in split:
                    s = dict(e)
                    s["name"] = e["name"] + SPLIT_SUFFIX
                    s["source"] = real(e["source"])
                    s["comment"] = "CAPTURE-ONLY: the effects' copy of %s, on the real sample" % e["name"]
                    out.append(s)
            else:
                s = dict(e)
                s["source"] = real(e["source"])
                out.append(s)
        cp[key] = out
    for s in cp["songs"]:
        s["source"] = real(s["source"])
    cp["sound_effect_file"] = "sound-effects.txt"

    # the one silent sample: no project entry of its own, only the source the
    # silenced entries share
    with wave.open(os.path.join(out_dir, SILENT_WAV), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(32000)
        w.writeframes(b"\0\0" * SILENT_LEN)

    lines = []
    with open(os.path.join(audio_dir, proj["sound_effect_file"])) as f:
        for raw in f:
            code, sep, comment = raw.partition(";")
            m = _SFX_SET.match(code.rstrip("\n"))
            if m and m.group(4) in split:
                code = "%s%s%s%s%s" % (m.group(1), m.group(2), m.group(3),
                                       m.group(4) + SPLIT_SUFFIX, m.group(5))
                raw = code + (sep + comment if sep else ("\n" if raw.endswith("\n") else ""))
            lines.append(raw)
    with open(os.path.join(out_dir, "sound-effects.txt"), "w") as f:
        f.writelines(lines)

    path = os.path.join(out_dir, COPY_NAME)
    with open(path, "w") as f:
        json.dump(cp, f, indent=2)
        f.write("\n")
    return path


def export(compiler, project_path, out_dir):
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    cmd = [compiler, "ca65-export", "--lorom", "--segment", "AUDIO_DATA0",
           "-a", os.path.join(out_dir, "tad_audio_data.asm"),
           "-b", os.path.join(out_dir, "tad_audio_data.bin"),
           "-i", os.path.join(out_dir, "tad_audio_enums.inc"),
           os.path.abspath(project_path)]
    try:
        subprocess.run(cmd, cwd=os.path.dirname(os.path.abspath(project_path)), check=True)
    except FileNotFoundError:
        raise SystemExit("silent_music: no tad-compiler at %r; build the patched one "
                         "(assets/fgt_audio/README.md, Regenerating step 3) and pass "
                         "FGT_TAD_COMPILER=<path>" % compiler)


def check_compiler(compiler, audio_dir=AUDIO):
    """The compiler must reproduce the committed export byte for byte."""
    with tempfile.TemporaryDirectory() as tmp:
        export(compiler, os.path.join(audio_dir, PROJECT), tmp)
        for f in ("tad_audio_data.asm", "tad_audio_data.bin", "tad_audio_enums.inc"):
            if not filecmp.cmp(os.path.join(tmp, f), os.path.join(audio_dir, "export", f),
                               shallow=False):
                raise SystemExit("silent_music: %s does not reproduce the committed %s -- "
                                 "not the patched compiler at the pin (assets/fgt_audio/"
                                 "README.md, Regenerating step 3)" % (compiler, f))


def check_copy(copy_path):
    """The mapping invariants, read back from the written copy."""
    out_dir = os.path.dirname(os.path.abspath(copy_path))
    with open(copy_path) as f:
        cp = json.load(f)
    entries = {e["name"]: e for e in cp["instruments"] + cp["samples"]}
    songs = song_uses(cp, out_dir)
    sfx = sfx_uses(cp, out_dir)
    bad = [n for n in songs if entries[n]["source"] != SILENT_WAV]
    bad += [n for n in sfx if entries[n]["source"] == SILENT_WAV]
    if bad:
        raise SystemExit("silent_music: invariant broken for %s" % ", ".join(sorted(bad)))
    return songs, sfx


def report(p):
    print("silent_music: songs silenced -- %d instruments / samples:" % (len(p["silenced"]) + len(p["split"])))
    for n in p["silenced"]:
        print("  silent  %-18s (songs: %s)" % (n, ", ".join(p["songs"][n])))
    for n in p["split"]:
        print("  split   %-18s -> %s%s real for: %s" % (n, n, SPLIT_SUFFIX, ", ".join(p["sfx"][n])))
    only = [n for n in p["untouched"] if n in p["sfx"]]
    unused = [n for n in p["untouched"] if n not in p["sfx"]]
    print("silent_music: effects only (real, untouched): %s" % ", ".join(only))
    print("silent_music: used by nothing (untouched): %s" % (", ".join(unused) or "-"))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    b = sub.add_parser("build")
    b.add_argument("out_dir")
    b.add_argument("--compiler", default="tad-compiler")
    b.add_argument("--no-compiler-check", action="store_true")
    a = ap.parse_args(argv)

    proj = load()
    p = plan(proj)
    report(p)
    if a.cmd == "plan":
        return 0
    if not a.no_compiler_check:
        check_compiler(a.compiler)
    copy = make_copy(proj, p, a.out_dir)
    check_copy(copy)
    exp = os.path.join(a.out_dir, "export")
    export(a.compiler, copy, exp)
    if not filecmp.cmp(os.path.join(exp, "tad_audio_enums.inc"),
                       os.path.join(AUDIO, "export", "tad_audio_enums.inc"), shallow=False):
        raise SystemExit("silent_music: the capture copy's song / effect ids differ from the "
                         "committed tad_audio_enums.inc")
    n_sil = os.path.getsize(os.path.join(exp, "tad_audio_data.bin"))
    n_real = os.path.getsize(os.path.join(AUDIO, "export", "tad_audio_data.bin"))
    print("silent_music: tad_audio_data.bin %d B (shipping %d B); ids identical" % (n_sil, n_real))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
