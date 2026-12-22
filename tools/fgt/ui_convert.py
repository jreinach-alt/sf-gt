#!/usr/bin/env python3
"""ui_convert.py — SUPERFORGE GT: interface art to SNES data.

Reads the checked-in sources under art/fgt/ui/src/ and writes the blobs the
engine links, under build/assets/fgt/. It is a strict packer: all the craft
(rendering, palette-per-tile quantising, pixel art) happened upstream and is
checked in as indexed PNGs; this tool only validates and encodes, so the build
is fast, deterministic and needs numpy + Pillow only.

SOURCES (art/fgt/ui/src/)
  title.png home.png shop.png event.png
        256x224, 8-bit indexed. Pixel value = palette * 16 + colour, so the
        PNG palette's first 128 entries ARE the eight 16-colour palettes.
        Colour 0 of every palette is the shared backdrop (CGRAM 0).
  screens.json   per screen: tile budget and which palette slots are reserved
  font.png       128x48, 96 glyphs of 8x8, values 0..3; its first 16 palette
                 entries are the text palette (four 3-colour sets)
  panels.png     8x8 BG2 tiles, 16 per row   + panels.json (name -> index)
  icons.png      16-tile-wide OBJ sheet       + icons.json  (name -> tile, size)
  hud_obj.png    16-tile-wide OBJ sheet       + hud_obj.json
  digits.png     16-tile-wide OBJ sheet       + digits.json
  fx.png         16-tile-wide OBJ sheet       + fx.json
  splash.png     16-tile-wide OBJ sheet       + splash.json (the panels' palette)

OUTPUTS (build/assets/fgt/)
  fgt_ui_<screen>_chr.bin   4bpp tiles, 32 B each (H/V-flip duplicates removed)
  fgt_ui_<screen>_map.bin   32x28 words `vhopppcc cccccccc`, tile numbers
                            relative to the screen's own CHR start; the title's
                            tiles have priority (its sky is another layer:
                            tools/fgt/title_night.py)
  fgt_ui_<screen>_pal.bin   8 x 16 BGR555 words (256 B) — load at CGRAM 0
  fgt_ui_screens.inc        tile counts / byte sizes per screen
  fgt_font.bin              96 x 16 B, 2bpp
  fgt_font_pal.bin          16 words: BG palette 0 as four text colour sets
  fgt_ui_panels.bin/.inc    4bpp BG2 tiles + an equate per tile
  fgt_ui_panels_pal.bin     16 words: BG palette 1
  fgt_icons.bin/.inc        4bpp OBJ sheet + first tile / size per icon
  fgt_icons_pal.bin         16 words
  fgt_hud_obj.bin/.inc      4bpp OBJ sheet + first tile / size per sprite
  fgt_hud_obj_pal.bin       16 words: OBJ palette 6 (HUD + effects)
  fgt_digits.bin/.inc       4bpp OBJ sheet of the 16x16 HUD digits
  fgt_fx.bin/.inc           4bpp OBJ sheet of the effects (smoke, dust, sparks,
                            flame; 4 frames each) in the same OBJ palette 6
  fgt_splash.bin/.inc       (playtest 1) 4bpp OBJ sheet of the water splash, 4
                            frames, in the panels' palette (a race's OBJ palette 7)
  fgt_ui_pal.bin/.inc       text + panel + icon + HUD palettes, 64 words

OBJ sheets are 16 tiles wide and stored row-major, so tile N of the file is
sheet cell (N % 16, N / 16) and a 16x16 sprite at N uses N, N+1, N+16, N+17 —
load a sheet at an OBJ tile base that is a multiple of 16 and the equates hold.

  python3 tools/fgt/ui_convert.py              convert
  python3 tools/fgt/ui_convert.py --check      rebuild in memory; fail if the
                                               files on disk differ or are missing
  python3 tools/fgt/ui_convert.py --roundtrip DIR
                                               also decode the OUTPUT blobs back
                                               to PNGs in DIR and fail unless every
                                               one matches its source pixel for pixel
  --skip-missing    tolerate absent full-screen sources (staged delivery)
  --src DIR         read sources from DIR instead of art/fgt/ui/src

Any budget or format violation exits non-zero with the offending tile named.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art" / "fgt" / "ui" / "src"
OUT = ROOT / "build" / "assets" / "fgt"

SCREEN_W, SCREEN_H = 256, 224
MAP_W, MAP_H = 32, 28


class ConvertError(Exception):
    pass


# --- colour ------------------------------------------------------------------
def rgb_to_bgr555(rgb: np.ndarray) -> np.ndarray:
    """(N,3) uint8 -> N BGR555 words (nearest 5-bit level per channel)."""
    v = (rgb.astype(np.uint32) * 31 + 127) // 255
    return (v[:, 0] | (v[:, 1] << 5) | (v[:, 2] << 10)).astype("<u2")


def bgr555_to_rgb(words: np.ndarray) -> np.ndarray:
    w = words.astype(np.uint16)
    c = np.stack([w & 31, (w >> 5) & 31, (w >> 10) & 31], axis=-1)
    return ((c << 3) | (c >> 2)).astype(np.uint8)


# --- tiles -------------------------------------------------------------------
def encode_tiles(tiles: np.ndarray, bpp: int) -> bytes:
    """(N,8,8) pixel values -> SNES planar tiles (2bpp: 16 B, 4bpp: 32 B)."""
    n = tiles.shape[0]
    if tiles.max(initial=0) >= (1 << bpp):
        raise ConvertError(f"pixel value {int(tiles.max())} does not fit {bpp}bpp")
    w = (1 << np.arange(7, -1, -1)).astype(np.uint16)
    out = np.zeros((n, bpp * 8), dtype=np.uint8)
    for p in range(bpp):
        rows = (((tiles >> p) & 1) * w).sum(axis=2).astype(np.uint8)       # (N,8)
        out[:, (p // 2) * 16 + (p % 2)::2][:, :8] = rows
    return out.tobytes()


def decode_tiles(data: bytes, bpp: int) -> np.ndarray:
    size = bpp * 8
    if len(data) % size:
        raise ConvertError(f"tile data length {len(data)} is not a multiple of {size}")
    raw = np.frombuffer(data, dtype=np.uint8).reshape(-1, size)
    n = raw.shape[0]
    tiles = np.zeros((n, 8, 8), dtype=np.uint8)
    for p in range(bpp):
        rows = raw[:, (p // 2) * 16 + (p % 2)::2][:, :8]                    # (N,8)
        bits = (rows[:, :, None] >> np.arange(7, -1, -1)) & 1
        tiles |= (bits << p).astype(np.uint8)
    return tiles


def cut_tiles(a: np.ndarray) -> np.ndarray:
    """(H,W) -> (H/8 * W/8, 8, 8), row-major."""
    h, w = a.shape
    if h % 8 or w % 8:
        raise ConvertError(f"image {w}x{h} is not a multiple of 8")
    return a.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1, 8, 8)


def join_tiles(tiles: np.ndarray, cols: int) -> np.ndarray:
    n = tiles.shape[0]
    rows = n // cols
    return tiles[:rows * cols].reshape(rows, cols, 8, 8).swapaxes(1, 2).reshape(rows * 8, cols * 8)


# --- sources -----------------------------------------------------------------
def load_indexed(path: Path, w=None, h=None):
    if not path.exists():
        raise ConvertError(f"missing source {path}")
    img = Image.open(path)
    if img.mode != "P":
        raise ConvertError(f"{path.name}: must be an 8-bit indexed PNG, got mode {img.mode}")
    if w is not None and img.size != (w, h):
        raise ConvertError(f"{path.name}: must be {w}x{h}, got {img.size[0]}x{img.size[1]}")
    pal = np.array((img.getpalette() or []) + [0] * 768, dtype=np.uint8)[:768].reshape(256, 3)
    return np.array(img, dtype=np.uint8), pal


def load_json(path: Path):
    if not path.exists():
        raise ConvertError(f"missing source {path}")
    return json.loads(path.read_text())


# --- full-screen images ------------------------------------------------------
def convert_screen(name: str, spec: dict, shared: dict):
    a, pal = load_indexed(SRC / f"{name}.png", SCREEN_W, SCREEN_H)
    if a.max() >= 128:
        raise ConvertError(f"{name}: pixel value {int(a.max())} — only 8 palettes x 16 colours (0..127) exist")
    words = rgb_to_bgr555(pal[:128]).copy()
    colour = a & 15
    palno = a >> 4
    tiles_c = cut_tiles(colour)
    tiles_p = cut_tiles(palno)
    reserved = {int(k): v for k, v in spec.get("reserved", {}).items()}
    chr_list, index, map_words = [], {}, np.zeros(MAP_W * MAP_H, dtype="<u2")
    used_pal = set()
    for t in range(MAP_W * MAP_H):
        c, p = tiles_c[t], tiles_p[t]
        inked = c != 0
        pals = np.unique(p[inked])
        if len(pals) > 1:
            raise ConvertError(
                f"{name}: tile ({t % MAP_W},{t // MAP_W}) at pixel ({t % MAP_W * 8},{t // MAP_W * 8}) "
                f"uses palettes {pals.tolist()} — one palette per 8x8 tile")
        pn = int(pals[0]) if len(pals) else int(p[0, 0])
        if len(pals) and pn in reserved:
            raise ConvertError(
                f"{name}: tile ({t % MAP_W},{t // MAP_W}) uses palette {pn}, reserved for {reserved[pn]}")
        if len(pals):
            used_pal.add(pn)
        key = None
        for flip, v in ((0, c), (0x4000, c[:, ::-1]), (0x8000, c[::-1, :]), (0xC000, c[::-1, ::-1])):
            k = v.tobytes()
            if k in index:
                key = (index[k], flip)
                break
        if key is None:
            index[c.tobytes()] = len(chr_list)
            chr_list.append(c)
            key = (len(chr_list) - 1, 0)
        map_words[t] = key[0] | (pn << 10) | key[1] | (0x2000 if spec.get("priority") else 0)
    n = len(chr_list)
    budget = int(spec["max_tiles"])
    if n > budget:
        raise ConvertError(f"{name}: {n} unique tiles, budget {budget}")
    if n > 1024:
        raise ConvertError(f"{name}: {n} tiles do not fit a 10-bit tile number")
    # the backdrop slot: colour 0 of every palette shows CGRAM 0, so make the
    # file say so (the hardware ignores the other seven anyway)
    words[0::16] = words[0]
    # reserved palettes must BE the shared UI palettes, so that loading this
    # one file at CGRAM 0 sets up the text and the panels too
    for pn, what in reserved.items():
        want = shared[what].copy()
        want[0] = words[0]
        if not np.array_equal(words[pn * 16:pn * 16 + 16], want):
            raise ConvertError(f"{name}: palette {pn} must equal the shared {what} palette "
                               f"(regenerate with art/fgt/ui/quantize.py)")
    for pn, cols in {int(k): v for k, v in spec.get("pinned", {}).items()}.items():
        for ci, what in cols.items():
            src_pal, src_i = what.split(":")
            if words[pn * 16 + int(ci)] != shared[src_pal][int(src_i)]:
                raise ConvertError(f"{name}: palette {pn} colour {ci} must equal {what} "
                                   f"(the engine's text is drawn with it)")
    chr_bin = encode_tiles(np.array(chr_list, dtype=np.uint8), 4)
    info = dict(tiles=n, budget=budget, palettes=sorted(used_pal))
    return {f"fgt_ui_{name}_chr.bin": chr_bin,
            f"fgt_ui_{name}_map.bin": map_words.tobytes(),
            f"fgt_ui_{name}_pal.bin": words.tobytes()}, info


def decode_screen(chr_bin: bytes, map_bin: bytes, pal_bin: bytes) -> np.ndarray:
    """the picture the PPU would draw from the three blobs, as RGB."""
    tiles = decode_tiles(chr_bin, 4)
    mw = np.frombuffer(map_bin, dtype="<u2")
    rgb = bgr555_to_rgb(np.frombuffer(pal_bin, dtype="<u2"))
    out = np.zeros((MAP_H * 8, MAP_W * 8, 3), dtype=np.uint8)
    for t, w in enumerate(mw):
        c = tiles[w & 0x3FF]
        if w & 0x4000:
            c = c[:, ::-1]
        if w & 0x8000:
            c = c[::-1, :]
        pn = (w >> 10) & 7
        px = np.where(c == 0, 0, pn * 16 + c)
        y, x = (t // MAP_W) * 8, (t % MAP_W) * 8
        out[y:y + 8, x:x + 8] = rgb[px]
    return out


# --- sheets ------------------------------------------------------------------
def sheet_palette(pal: np.ndarray) -> np.ndarray:
    w = rgb_to_bgr555(pal[:16]).copy()
    w[0] = 0
    return w


def dim_palette(words: np.ndarray) -> np.ndarray:
    """A palette's 'not for this car' copy: every colour to its luminance at
    a little over a third, tinted toward the panels' blue — shapes still read,
    nothing looks on offer. Word 0 (transparent) stays 0."""
    rgb = bgr555_to_rgb(words).astype(np.float64)
    y = rgb @ np.array([0.299, 0.587, 0.114])
    out = np.stack([y * 0.42 + 14, y * 0.44 + 18, y * 0.48 + 34], axis=-1)
    w = rgb_to_bgr555(np.clip(np.round(out), 0, 255).astype(np.uint8)).copy()
    w[0] = 0
    return w


def convert_sheet(png: str, bpp: int, width_px=128):
    a, pal = load_indexed(SRC / png)
    if a.shape[1] != width_px:
        raise ConvertError(f"{png}: sheet must be {width_px} px wide, got {a.shape[1]}")
    if a.max() >= (1 << bpp):
        raise ConvertError(f"{png}: pixel value {int(a.max())} does not fit {bpp}bpp")
    tiles = cut_tiles(a)
    return tiles, pal, a


def ident(name: str) -> str:
    out = "".join(ch if ch.isalnum() else "_" for ch in name.upper())
    return out


def inc_header(title: str) -> list:
    return [f"; {title}", "; GENERATED by tools/fgt/ui_convert.py — do not edit.", ""]


def convert_all(skip_missing=False):
    files, report = {}, []

    # ---- the shared palettes come straight from the sheets' PNG palettes
    font_tiles, font_pal, _ = convert_sheet("font.png", 2)
    if font_tiles.shape[0] != 96:
        raise ConvertError(f"font.png: {font_tiles.shape[0]} glyphs, need 96 (ASCII 32..127)")
    if font_tiles[0].any():
        raise ConvertError("font.png: glyph 32 (space) must be empty — it is BG3's blank tile")
    text_pal = sheet_palette(font_pal)
    text_pal[4::4] = 0
    files["fgt_font.bin"] = encode_tiles(font_tiles, 2)
    files["fgt_font_pal.bin"] = text_pal.tobytes()
    report.append(f"font        96 glyphs 2bpp, {len(files['fgt_font.bin'])} B")

    ptiles, ppal, _ = convert_sheet("panels.png", 4)
    pj = load_json(SRC / "panels.json")
    n_pan = int(pj["count"])
    if ptiles[0].any():
        raise ConvertError("panels.png: tile 0 must be empty — it is BG2's blank tile")
    if n_pan > ptiles.shape[0]:
        raise ConvertError("panels.json: count exceeds the sheet")
    if ptiles[n_pan:].any():
        raise ConvertError("panels.png: art beyond panels.json's count")
    panel_pal = sheet_palette(ppal)
    files["fgt_ui_panels.bin"] = encode_tiles(ptiles[:n_pan], 4)
    files["fgt_ui_panels_pal.bin"] = panel_pal.tobytes()
    lines = inc_header("SUPERFORGE GT — BG2 panel tiles (indices into fgt_ui_panels.bin)")
    lines.append(f"FGT_PANEL_TILES = {n_pan}")
    for name, i in sorted(pj["tiles"].items(), key=lambda kv: kv[1]):
        if not 0 <= i < n_pan:
            raise ConvertError(f"panels.json: {name} = {i} out of range")
        lines.append(f"FGT_PANEL_{ident(name)} = {i}")
    files["fgt_ui_panels.inc"] = ("\n".join(lines) + "\n").encode()
    report.append(f"panels      {n_pan} tiles 4bpp, {len(files['fgt_ui_panels.bin'])} B")

    obj_pals = {}
    for png, js, stem, prefix, sheet_name, title in (
            ("icons.png", "icons.json", "fgt_icons", "FGT_ICON", "FGT_ICON", "menu icons (OBJ)"),
            ("hud_obj.png", "hud_obj.json", "fgt_hud_obj", "FGT_HUD", "FGT_HUD",
             "race HUD sprites (OBJ palette 6)"),
            ("digits.png", "digits.json", "fgt_digits", "FGT", "FGT_DIGIT",
             "16x16 HUD digits (OBJ palette 6)"),
            ("fx.png", "fx.json", "fgt_fx", "FGT_FX", "FGT_FX",
             "race effects, 4 frames each (OBJ palette 6)"),
            ("splash.png", "splash.json", "fgt_splash", "FGT_FX", "FGT_SPLASH",
             "(playtest 1) the water splash, 4 frames (OBJ palette 7: the race's panel palette)"),
            ("class_badges.png", "class_badges.json", "fgt_badges", "FGT_TAG", "FGT_BADGES",
             "class badges, 32x32 and 16x16, and the works parts' pictures (menu OBJ palettes 1 and 2)"),
            ("part_icons.png", "part_icons.json", "fgt_parts", "FGT_TAG", "FGT_PARTS",
             "parts 0..19's pictures, 32x32 (menu OBJ palettes 3 and 4)")):
        tiles, pal, a = convert_sheet(png, 4)
        meta = load_json(SRC / js)["sprites"]
        n = tiles.shape[0]
        if n % 16:
            raise ConvertError(f"{png}: {n} tiles is not whole 16-tile rows")
        used = np.zeros(n, dtype=bool)
        lines = inc_header(f"SUPERFORGE GT — {title}: first tile and size per sprite")
        lines.append("; The sheet is 16 tiles wide: a sprite at tile N uses N + x + 16 * y.")
        lines.append(f"{sheet_name}_SHEET_TILES = {n}")
        for name, m in sorted(meta.items(), key=lambda kv: (kv[1]["tile"], kv[0])):
            t, w, h = int(m["tile"]), int(m["w"]), int(m["h"])
            if w % 8 or h % 8 or (t % 16) * 8 + w > 128 or (t // 16) * 8 + h > a.shape[0]:
                raise ConvertError(f"{js}: {name} (tile {t}, {w}x{h}) does not sit on the sheet")
            if "alias" not in m:
                for yy in range(h // 8):
                    sl = slice(t + yy * 16, t + yy * 16 + w // 8)
                    if used[sl].any():
                        raise ConvertError(f"{js}: {name} overlaps another sprite")
                    used[sl] = True
                if not a[(t // 16) * 8:(t // 16) * 8 + h, (t % 16) * 8:(t % 16) * 8 + w].any():
                    raise ConvertError(f"{js}: {name} is empty")
            note = "   ; " + m["note"] if "note" in m else ("   ; " + m["alias"] if "alias" in m else "")
            lines.append(f"{prefix}_{ident(name)} = {t}{note}")
            lines.append(f"{prefix}_{ident(name)}_W = {w}")
            lines.append(f"{prefix}_{ident(name)}_H = {h}")
            if "adv" in m:
                lines.append(f"{prefix}_{ident(name)}_ADV = {int(m['adv'])}")
        stray = np.nonzero(tiles.reshape(n, -1).any(axis=1) & ~used)[0]
        if len(stray):
            raise ConvertError(f"{png}: tile {int(stray[0])} has art but belongs to no named sprite")
        files[f"{stem}.bin"] = encode_tiles(tiles, 4)
        files[f"{stem}.inc"] = ("\n".join(lines) + "\n").encode()
        obj_pals[stem] = sheet_palette(pal)
        report.append(f"{stem[4:]:11s} {len(meta)} sprites, {n} tiles 4bpp, {n * 32} B")
    for other in ("fgt_digits", "fgt_fx"):
        if not np.array_equal(obj_pals[other], obj_pals["fgt_hud_obj"]):
            raise ConvertError(f"{other[4:]}.png and hud_obj.png must share one palette (OBJ palette 6)")
    # (playtest 1) the splash is drawn in OBJ palette 7, which a race fills
    # with the panels' palette (fgt_pause.asm fgpm_arm_far) and never changes
    if not np.array_equal(obj_pals["fgt_splash"], panel_pal):
        raise ConvertError("splash.png must be drawn in the panels' palette (the race's OBJ palette 7)")
    files["fgt_icons_pal.bin"] = obj_pals["fgt_icons"].tobytes()
    files["fgt_hud_obj_pal.bin"] = obj_pals["fgt_hud_obj"].tobytes()
    # the tuning sprites' four OBJ palettes, in CGRAM order: the badges, the
    # badges dimmed (a class a part does not fit), the parts, the parts dimmed
    # (a part the car shown cannot take)
    files["fgt_tags_pal.bin"] = b"".join(
        p.tobytes() for p in (obj_pals["fgt_badges"], dim_palette(obj_pals["fgt_badges"]),
                              obj_pals["fgt_parts"], dim_palette(obj_pals["fgt_parts"])))

    files["fgt_ui_pal.bin"] = (text_pal.tobytes() + panel_pal.tobytes()
                               + obj_pals["fgt_icons"].tobytes() + obj_pals["fgt_hud_obj"].tobytes())
    lines = inc_header("SUPERFORGE GT — fgt_ui_pal.bin layout (word offsets) and text colour sets")
    lines += ["FGT_UI_PAL_TEXT = 0        ; BG palette 0: four 3-colour text sets",
              "FGT_UI_PAL_PANEL = 16      ; BG palette 1: BG2 panels (its 13..15 = text set 7)",
              "FGT_UI_PAL_ICON = 32       ; an OBJ palette: menu icons and cursor",
              "FGT_UI_PAL_HUD = 48        ; OBJ palette 6 in the race: HUD + effects",
              "FGT_UI_PAL_WORDS = 64", "",
              "; BG3 text: tilemap palette field per colour set (fill, shadow, highlight)",
              "FGT_TEXT_WHITE = 0", "FGT_TEXT_GOLD = 1", "FGT_TEXT_DIM = 2", "FGT_TEXT_GREEN = 3",
              "FGT_TEXT_RED = 7         ; lives in the panel palette (CGRAM 29..31)", "",
              "FGT_FONT_GLYPHS = 96      ; ASCII 32..127; glyph 127 is the credits sign",
              "FGT_FONT_FIRST = 32", "FGT_FONT_CREDITS = 127"]
    files["fgt_ui_pal.inc"] = ("\n".join(lines) + "\n").encode()

    # ---- the full-screen images
    shared = {"text": text_pal, "panel": panel_pal}
    screens = load_json(SRC / "screens.json")
    lines = inc_header("SUPERFORGE GT — full-screen BG1 images: tiles and byte sizes")
    for name in sorted(screens):
        if not (SRC / f"{name}.png").exists() and skip_missing:
            report.append(f"{name:11s} SKIPPED (source missing)")
            continue
        out, info = convert_screen(name, screens[name], shared)
        files.update(out)
        lines.append(f"FGT_UI_{ident(name)}_TILES = {info['tiles']}")
        lines.append(f"FGT_UI_{ident(name)}_CHR_BYTES = {info['tiles'] * 32}")
        report.append(f"{name:11s} {info['tiles']} / {info['budget']} tiles, "
                      f"palettes {info['palettes']}")
    lines += ["FGT_UI_MAP_BYTES = 1792", "FGT_UI_PAL_BYTES = 256"]
    files["fgt_ui_screens.inc"] = ("\n".join(lines) + "\n").encode()
    return files, report


# --- roundtrip ---------------------------------------------------------------
def source_rgb(path: Path, transparent_zero_mod=None) -> np.ndarray:
    """the source PNG as the SNES would show it (colours snapped to BGR555;
    transparent pixels shown as CGRAM 0 = black in a sheet)."""
    a, pal = load_indexed(path)
    words = rgb_to_bgr555(pal)
    if transparent_zero_mod:
        words = words.copy()
        if transparent_zero_mod == 16 and a.shape == (SCREEN_H, SCREEN_W):
            words[0:128:16] = words[0]
        else:
            words[0] = 0
    return bgr555_to_rgb(words)[a]


def roundtrip(files: dict, outdir: Path) -> list:
    outdir.mkdir(parents=True, exist_ok=True)
    bad = []

    def emit(name, rgb, src):
        Image.fromarray(rgb, "RGB").save(outdir / f"{name}_roundtrip.png")
        want = source_rgb(SRC / src, 16)
        if want.shape != rgb.shape:
            bad.append(f"{name}: decoded {rgb.shape[1]}x{rgb.shape[0]}, source {want.shape[1]}x{want.shape[0]}")
            return
        d = int((want != rgb).any(axis=-1).sum())
        if d:
            bad.append(f"{name}: {d} pixels differ from {src}")

    for key in sorted(files):
        if key.endswith("_chr.bin") and key.startswith("fgt_ui_"):
            name = key[len("fgt_ui_"):-len("_chr.bin")]
            rgb = decode_screen(files[key], files[f"fgt_ui_{name}_map.bin"], files[f"fgt_ui_{name}_pal.bin"])
            emit(name, rgb, f"{name}.png")
    for stem, bpp, palkey, src, cols in (("fgt_font", 2, "fgt_font_pal.bin", "font.png", 16),
                                         ("fgt_ui_panels", 4, "fgt_ui_panels_pal.bin", "panels.png", 16),
                                         ("fgt_icons", 4, "fgt_icons_pal.bin", "icons.png", 16),
                                         ("fgt_hud_obj", 4, "fgt_hud_obj_pal.bin", "hud_obj.png", 16),
                                         ("fgt_digits", 4, "fgt_hud_obj_pal.bin", "digits.png", 16),
                                         ("fgt_fx", 4, "fgt_hud_obj_pal.bin", "fx.png", 16),
                                         ("fgt_splash", 4, "fgt_ui_panels_pal.bin", "splash.png", 16)):
        tiles = decode_tiles(files[f"{stem}.bin"], bpp)
        pad = (-tiles.shape[0]) % cols
        if pad:
            tiles = np.concatenate([tiles, np.zeros((pad, 8, 8), np.uint8)])
        rgb = bgr555_to_rgb(np.frombuffer(files[palkey], dtype="<u2"))[join_tiles(tiles, cols)]
        emit(stem[4:], rgb, src)
    return bad


def main() -> int:
    global SRC
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="verify the files on disk are current")
    ap.add_argument("--roundtrip", type=Path, metavar="DIR", help="decode the output back to PNGs and compare")
    ap.add_argument("--skip-missing", action="store_true", help="tolerate absent full-screen sources")
    ap.add_argument("-o", "--out", type=Path, default=OUT)
    ap.add_argument("--src", type=Path, default=SRC, help="source directory (default art/fgt/ui/src)")
    a = ap.parse_args()
    SRC = a.src.resolve()
    try:
        files, report = convert_all(a.skip_missing)
        for line in report:
            print("  " + line)
        if a.roundtrip:
            bad = roundtrip(files, a.roundtrip)
            if bad:
                raise ConvertError("roundtrip mismatch:\n  " + "\n  ".join(bad))
            print(f"  roundtrip: every decoded blob matches its source ({a.roundtrip})")
        if a.check:
            stale = [n for n, d in sorted(files.items())
                     if not (a.out / n).exists() or (a.out / n).read_bytes() != d]
            if stale:
                raise ConvertError("out of date (run tools/fgt/ui_convert.py): " + ", ".join(stale))
            print(f"  check: {len(files)} files current in {a.out}")
            return 0
        a.out.mkdir(parents=True, exist_ok=True)
        for n, d in sorted(files.items()):
            (a.out / n).write_bytes(d)
        print(f"  wrote {len(files)} files to {a.out}")
    except ConvertError as e:
        print(f"ui_convert: ERROR: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
