# DX paper cuts — SUPERFORGE GT track artist sprint (2026-11-11)

> This tree has no `docs/dx_paper_cuts.md`; per the dispatch brief the track
> artist's entries live here. Tags: clunky / easy / surprise (the feeling) and
> HIGH / MEDIUM / LOW (the cost), as in AGENTS.md "Final report format" item 7.

## Track artist — tracks, Blender scene builder, converter

- **surprise / HIGH — "render it, then quantise it" does not work for the road
  edge; the brief's quantiser (k-medoids over tile vectors) is the wrong tool
  for the main problem.** The first end-to-end pass swept the road as smooth
  curves in Blender and rendered it faithfully. One circuit produced 1,933
  unique 8x8 tiles, ~1,800 of them road-edge tiles (every tile a free curve
  crosses is unique). Clustering those to 256 with exact exemplars, surface
  classes and road-weighted error did what was asked and looked bad in
  `preview.py`: ragged kerbs, grid boxes and chevrons merged into edge tiles,
  1-2 texel breaks between neighbouring tiles (a texel is ~4 screen px at the
  bottom of the frame). No weighting fixes that — 256 exemplars cannot tile a
  2-parameter family (angle x offset) per boundary type finely enough, and
  exemplars do not join up at tile borders. The fix was upstream, in the
  SOURCE ART: snap the road edge to a small lattice on the tile borders so
  each tile holds one of a finite set of straight cuts and the chain is
  continuous (art/fgt/tracks/scene_core.py "the road edge on the tile
  lattice"), paint the edge line and kerb per tile from that cut, and
  restrict straights to the directions that repeat exactly on the lattice.
  Result: 176..234 unique tiles per circuit and the quantiser has nothing to
  do (0 tiles approximated on all six). Cost: about a third of the sprint.
  Suggested bible change: section 3 should say the road edge must be authored
  on a tile lattice, and that "smooth curves" means smooth centre lines.

- **surprise / MEDIUM — the art bible's kerb ("6 texels wide, swept") is not
  affordable as a swept ribbon.** A kerb is two more free boundaries beside
  the road edge; each costs a full edge-tile family. Delivered kerbs are
  tile-local instead: the off-road part of each edge tile in a kerb zone,
  backed by a whole tile where that part is a sliver, in a world-locked
  red/white chequer. Width therefore varies between about 3 and 11 texels.
  It reads as a kerb in the frame; it is not the bible's 6.

- **clunky / MEDIUM — the agent sandbox refuses compound shell commands it
  "cannot verify stay inside the worktree"** (anything mixing `git` with
  `&&`, most heredocs, `cd` + command, `sleep N; cmd`). Each refusal costs a
  round trip and the rule is not written down anywhere an agent reads first.
  Workaround used all sprint: one plain command per call, helper scripts
  written to the scratchpad with the Write tool, and `until ...; do sleep;
  done` loops for waits. A two-line note in AGENTS.md would save every new
  sub-agent the same three failed calls.

- **clunky / LOW — the `superforge` and `fetch` MCP servers failed to connect
  for this session** (`CONNECTION_CLOSED`, `uvx` not on PATH). AGENTS.md
  steers agents to the MCP tools first. Nothing in this sprint needed them (no
  ROM, no emulator), but a sprint that did would have started blocked.

- **clunky / LOW — shared host.** Five agents on 8 cores: load average 20-30
  for most of the sprint. The same Blender render took 18 s unloaded and
  60-105 s loaded; a full six-track rebuild went from ~3 to ~12 minutes.
  Iteration on the art slowed accordingly. Background runs with unflushed
  stdout also look hung (the log stays empty until the process exits) —
  worth `flush=True` in long-running tools.

- **surprise / LOW — ambiguities in the art bible section 3, resolved here and
  written into the code:**
  - "pieces of road that are not consecutive stay 160 texels apart" — taken
    as centre line to centre line, for points more than 260 texels apart
    along the loop (so a hairpin of radius >= 80 is legal and one of radius
    56 would not be; `tools/fgt/trackgeom.py` SPACING_*).
  - path `speed` "0..255 = 0..8 texels/frame" — encoded as texels/frame * 32,
    saturating at 255 (a shift for the engine); `_SPEED_UNITS` is in the meta.
  - nothing says what surface water, trees or buildings are: deep water,
    trees and roofs are `wall`, shallows are `sand`.
  - the minimap's scale is not specified: minimap pixel = world texel >> 6
    (`_MINI_SHIFT` in the meta), so the engine places car dots with a shift.
  - "kerbs on the inside of corners" — also painted on the outside of the
    exit of tight corners.

- **easy / (win) — Cycles as a point sampler.** One sample through a 0.01 px
  Blackman-Harris filter with emission materials gives a render whose every
  pixel is within 1/255 of a material colour; the driver asserts it. The
  palette index of the checked-in PNG is the material, so the per-pixel
  surface mask is the same file. A 4096 x 4096 indexed render is 0.2-0.45 MB,
  far under the 2 MB tripwire. Offsetting the camera by (0.11, 0.04) texel
  breaks point-sample ties on 45-degree edges; without it repeated shapes
  rasterise differently at different places.

- **easy / LOW — Blender's bundled Python has numpy but not Pillow**, so the
  render is snapped and indexed by the driver (project venv), not inside
  Blender. Fine once known; the bible's Blender paragraph could say so.

- **clunky / LOW — `preview.py` takes no sky by default and marks no car.**
  Without the vehicle artist's sprite there is nothing to judge scale by; the
  review tool draws a car-sized box at the car line itself.
