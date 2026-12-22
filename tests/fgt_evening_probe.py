"""fgt_evening_probe.py — the title's evening, every frame of a loop and more, under ONE region.

A helper for tests/test_forge_gt_title_night.py, not a test module: the
emulator's region is fixed for the life of the process (`SF_REGION`).

    SF_REGION=pal python3 tests/fgt_evening_probe.py OUT.npz

Powers on, touches nothing, and sits on the title through the intro, a whole
loop of the evening and 600 frames of the next. Every frame, as the console
holds them: OAM, CGRAM, the sky's map and the second OBJ name table in VRAM,
the S-DSP's envelope levels; and the evening's unit, the frame-cost stamp
(US_LOAD_V, and whether the main loop wrote it in this frame), the effects'
count and the intro's frame. And real screenshots of the frames round the
moon's going ("shot", with their index "shot_at"). Written as arrays (the emulator owns stdout).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

from fgt_drive import C, MemoryType, O, Session, V, W  # noqa: E402
import numpy as np  # noqa: E402  (after the machine module)
from PIL import Image  # noqa: E402
import frame_geometry as FG  # noqa: E402
import title_night as TN  # noqa: E402


def main() -> int:
    pal = os.environ.get("SF_REGION", "ntsc").strip().lower() == "pal"
    n = 320 + (TN.PAL_FRAMES if pal else TN.UNITS) + 600
    keep = {k: [] for k in ("unit", "wait", "load", "stamped", "fx", "intro", "scene", "oam", "cgram", "map", "obj", "env")}
    with Session() as s:
        tie, ti = s.at("ES_FGT_TIE", "title"), s.at("ES_FGT_TI", "title")
        load, m_map = s.at("US_LOAD_V"), s.at("ES_V_FGT_PAN_MAP", "title") * 2
        m_obj = (s.at("ES_V_FGT_TI_CHR", "title") + 256 * 16) * 2
        w0 = s.m.writes(W, load)
        gone = round(TN.MOON_OFF * TN.UNITS / TN.LOOP_S)
        shots, shot_at, png = [], [], sys.argv[1] + ".png"
        for f in range(n):
            u = keep["unit"][-1] if f else 0
            if gone - 6 <= u <= gone + 6:       # (the capture is the frame's one advance: it holds the frame before)
                s.m.screenshot(png)
                shots.append(np.array(Image.open(png).convert("RGB"))[FG.PICTURE_TOP:FG.PICTURE_TOP + 224, :256])
                shot_at.append(f - 1)
            else:
                s.m.advance(1)
            r = s.m.read_bytes
            w = s.m.writes(W, load)
            row = dict(unit=s.m.read_u16(W, tie + 2), wait=s.m.read_u16(W, tie), load=s.m.read_u16(W, load), stamped=w - w0,
                       fx=s.m.read_u16(W, ti), intro=s.g.intro_frame() if s.g.scene() == 0 else -1, scene=s.g.scene(),
                       oam=bytes(r(O, 0, 544)), cgram=bytes(r(C, 0, 512)), map=bytes(r(V, m_map, 1792)),
                       obj=bytes(r(V, m_obj, 8192)), env=bytes(r(MemoryType.SpcDspRegisters, 0, 128)[8::16]))
            w0 = w
            for k, v in row.items():
                keep[k].append(v)
        flag = s.u16("ES_RGN_PAL")
    out = {}
    for k, v in keep.items():
        out[k] = np.frombuffer(b"".join(v), np.uint8).reshape(len(v), -1) if isinstance(v[0], bytes) else np.array(v)
    np.savez_compressed(sys.argv[1], pal=flag, shot=np.array(shots), shot_at=np.array(shot_at), **out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
