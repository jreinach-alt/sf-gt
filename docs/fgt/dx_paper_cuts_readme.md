# forge_gt — README / front-page paper cuts (2026-11-13)

Friction met while capturing the stills for the public `README.md` (the
review-page front page; the kit's README moved to `KIT.md`). Tags as
`docs/dx_paper_cuts.md`.

- **clunky / MEDIUM — `Machine.screenshot` lifts the throttle.** The capture
  spends one frame with both pads RELEASED (documented in `take_screenshot`).
  A race captured every N frames by a script driving through the pad loses
  throttle and steering on every capture frame, so a burst of consecutive
  captures (a GIF) coasts. The workaround used the private surface:
  `m.advance(1, pad1=pad)` then `m._lib.FlushVideoFrame` +
  `m._lib.TakeScreenshotToFile`. A public `screenshot(path, pad1=...)` (the
  pad held for the frame it spends) would make captures from real play a
  supported thing.

- **surprise / LOW — captures are 256 × 239, not 256 × 224.** The PNG carries
  7 blank lines above and 8 below the picture; every still has to be cropped
  `(0, 7, 256, 231)` before it is upscaled. Not stated in `take_screenshot`'s
  docstring. (The older `docs/img/fgt_*.png` are 512 × 448, so someone met
  this before and cropped too.)

- **surprise / LOW — `Career.enter_event(settle=0)` raises.** It ends in
  `wait_scene(..., settle)` → `advance(settle)`, and `advance` refuses 0
  frames. A caller who wants the race's very first frames has to pass 1.

- **surprise / LOW — the design record says the game has no options
  screen.** `docs/fgt/design.md` §8 "Content the game does not have" lists
  "an options screen", while §3 describes the OPTIONS page (km/h or mph,
  automatic or manual gears) and the tests drive it. The README follows §3;
  §8's line is stale.

- **clunky / MEDIUM — local scratch paths in the audit trail.** Every audit
  report (and remediation-7) names its scratch directory as an absolute
  temporary-directory path (anonymised, but still a local path). A public-release
  privacy grep for local paths hits nine committed files that this sprint
  did not write. They are history, so they were left alone; a repo-relative
  convention for scratch references (or none) would keep future audits clean.
