# SUPERFORGE GT — DX paper cuts: showroom turntable set (2026-11-12)

Scope: the dedicated showroom frames for the menu turntable
(`art/fgt/_incoming/showroom/`), their converter and test. Tags follow the
house rubric: feeling (**clunky** / **easy** / **surprise**) and cost
(**HIGH** / **MEDIUM** / **LOW**).

## Contract gaps

- **surprise / MEDIUM — the menu reused the race frames, and nothing said the
  showroom has its own camera.** Art bible section 2 gives the race tiers'
  depression angles and one "showroom still" (128 x 80), but the turntable —
  a car that turns on a backdrop rendered by another artist — had no stated
  view, so the menu shows tier 0 (31.8 degrees) at a ground point (68, 156)
  that is the deck's front edge, not its centre. The owner saw both faults in
  the build they played.
  *Fix for the bible:* a "Showroom turntable" paragraph in section 2: the view
  is DERIVED from the backdrop camera (`show_const.py`), with the angle, box,
  anchor and screen positions that `fgt_show_meta.inc` publishes.
- **surprise / MEDIUM — the backdrop's turntable is drawn for a car the sprite
  budget cannot show.** The deck is 4.5 m across at 26.4 px/m (119 px); a
  true-scale car is 90 px long; the box is 64 px and the list panel starts 42
  px right of the deck's centre. The best this set can do is a car at 0.59 of
  the room's scale. Neither artist's brief mentioned the other's scale.
  *Fix:* when a sprite stands in a rendered room, give both roles one number
  — px per metre at the spot where the sprite stands — before either renders.
- **clunky / LOW — the backdrop scene publishes nothing.** The turntable
  centre, deck height and camera exist only as literals inside
  `scene_backdrops.py`; `show_const.py` restates them and the test parses the
  script with a regular expression to notice a change. *Fix:* have the scene
  script write a small `home_view.json` (camera, centre, radius, px per metre)
  beside the render.
- **clunky / LOW — "anchor as stated" needs something to be stated against.**
  A converter cannot know from a strip alone where the ground point is. This
  one checks the pixels three ways (end-on frames symmetric about the seam;
  each frame's extent equal to the one recorded when it was made; each frame's
  lowest row where the stated row, scale and angle put a 2 x 3.79 unit
  footprint). The race converter has no equivalent: `anchors.json` there is
  taken on trust.

## Tooling

- **surprise / HIGH — the shared car library does not build the same mesh
  twice, and a passing determinism check hid it.** `carlib.ellipsoid` uses
  `bmesh.ops.create_uvsphere`, whose face order and first corners change from
  one Blender process to the next; the EXACT boolean on AEGIR LM's fender
  humps passes that on. Models 1 and 7 give a different mesh signature every
  build; rendered, AEGIR differs in a handful of raw samples per frame and,
  occasionally, in one sprite pixel. My first two-run byte comparison of the
  whole set PASSED (presumably no sample happened to tip a pixel — I had not
  compared the raw renders that time); the second, after an unrelated rig
  change, failed on one pixel of one strip. The last sprint's
  note "two renders of the same frame are pixel-identical (checked on 12
  frames across three tiers)" was true of the frames checked and wrong as a
  statement about the rig. Cost here: about 25 minutes from the red
  comparison to the cause (thread count ruled out first, then mesh
  signatures per object, which pointed straight at the three ellipsoid
  objects). Fixed for the showroom set by `det_mesh.py` (canonical vertex /
  face order after each ellipsoid); **the race pipeline still has it**.
  *Fix:* call the same canonicalisation at the end of `carlib.ellipsoid`, and
  make "two full runs, compared at the RAW render level, all models" the
  determinism gate — a byte comparison of the pixelated strips passes by luck
  most of the time.
- **surprise / LOW — the race rig rolls the wheels across the turntable.**
  `carlib.key_turntable` keys a quarter turn of wheel roll over frames 0..32.
  Right for the race (it only decorates), wrong for a parked car: drawn
  through the flipped half-circle the wheels would rock forward and back once
  a revolution. `render_show.py` clears those keys. Found by reading, not by
  looking — at 10 px a wheel it is hard to see in stills.
- **surprise / LOW — my first fit formula was a pixel too cautious.** I took
  the car's reach as box/2 - margin - outline - 0.5 and got 13.6 px/unit; the
  strips came out with a spare column each side. The outline occupies the
  pixel the half-coverage rule leaves empty, so the reach is box/2 - margin -
  0.5 and the scale 14.1. Caught because `pixelate_show.py` prints the
  measured extent of every strip; worth keeping that line.
- **surprise / LOW — a path fragment tripped a string assertion.** A test
  asserted `"margin" not in stderr`; pytest's temp directory is named after
  the test (`test_the_margin_is_...`), and the converter prints paths. Assert
  on a phrase the tool owns ("px margin"), not a word.
- **easy / LOW — the data-frame rig made a second camera cheap.** Because the
  race pipeline renders role ids and light, not colours, a second view of all
  eight cars is one new camera, one sun angle and two minutes of Blender; the
  palette cannot drift because no colour is ever matched.
- **easy / LOW — the wheels are a ruler.** Two same-size wheels on one flank
  give the camera's depression from any three-quarter frame, free of scale:
  sin(d) = (dy / dx) * tan(yaw). It recovers 31.8 degrees from the race
  strips and 9 from these, to within half a degree. Useful for any future
  "was this rendered from the right camera" check.
- **clunky / LOW — "write only in your folder" and Python's bytecode cache.**
  Importing `rig_const`, `carlib` and `car_models` from the hand-over folder
  made Python and Blender write `art/fgt/cars/__pycache__/` (git-ignored,
  four `.pyc` files) — a write outside the folder I was confined to, while the
  lead was working in the tree. I removed it at the end and ran the last
  checks with `PYTHONDONTWRITEBYTECODE=1`. *Fix:* put that variable in the
  dispatch brief for any agent told to stay inside one directory.
- **clunky / LOW — the worktree command guard rejects compound shell and
  `sleep`.** Same as the last sprint: every loop went into a script file.
  Waiting on a background job needs the harness's own notification.
- **clunky / LOW — the `superforge` and `fetch` MCP servers failed to
  connect** (connection closed / `uvx` missing). Nothing here needed them.
- **clunky / LOW — no ROM, so no look at the real screen.** By instruction
  (the lead was rebuilding the tree). The composites in `preview/` are built
  from the checked-in backdrops and the engine's placement arithmetic as read
  from `fgt_show.asm`; the first emulator screenshot after integration is the
  real check.
