# SUPERFORGE GT — handoff (2026-11-12)

For whoever picks this up next. The owner closed the session here and called
the mission complete; what follows is the state, what is verified and what is
not, and the open items in the order I would take them.

## 1. Where everything is

| | |
|---|---|
| Branch with the game | `claude/forge-gt` (worktree `.claude/worktrees/showcase-build`) and `claude/forge-gt-next` (worktree `.claude/worktrees/forge-gt-dev`) — the same commit; develop in `forge-gt-dev`, keep `showcase-build` frozen for long test runs and audits, fast-forward it when a verification starts |
| Nothing is pushed | no remote branch, no PR. Pushing was never asked for |
| The ROM | `make forge_gt` → `build/forge_gt.sfc`, 4 MB. `build/` is git-ignored; the build is deterministic. The round's game code is at `5c83c244` (md5 `dcb6ac0faff8127a3f8a29a5461f0f6e`, the file the owner was sent); later commits change tools and documents only |
| Toolchain for every shell | `export PATH=$HOME/toolchains/src/cc65/bin:~/SuperForge/.venv/bin:$PATH`; give each emulator process its own `SF_MESEN_HOME` |
| The record | `docs/fgt/design.md` (what the game is and every measured number), `docs/audit/forge_gt-audit-{1..4}.md` + `-remediation-{1..4}.md` (the first round), `docs/audit/forge_gt-gameplay-impl.md` (this round: the owner's requests quoted, what changed, what each test reads), `docs/fgt/dx_paper_cuts_*.md` |
| Not mine, do not commit | the main checkout (`~/SuperForge`, branch `claude/motif-library-build-eH4xg`) has two modified `reports/audio_agent/copilot/spike_multivoice/*.v2.json` files and untracked audio spike files: the owner's own work |

## 2. What the game is now

The first round (through `c9785fd9`): eight Blender-modelled cars, six Mode 7
circuits, twelve events, twenty parts, eleven original songs, a career on
battery RAM; four independent audits, all findings fixed or recorded.

The gameplay round (three commits after it), from the owner's play-test:

- **Steering**: a held d-pad is an arc at the tyres' limit and scrubs nothing;
  a slide is asked for with the handbrake (A). Softer grass and sand.
- **Rivals**: a rival is a car and one of nine drivers (corner share, top-speed
  share); each event's field is designed against the class's stock car
  (`tools/fgt/field_estimate.py --design`) and checked on the emulator
  (`tools/fgt/field_sweep.py`). One-way catch-up: a rival well ahead eases;
  nobody is sped up.
- **Parts** in any order.
- **Three careers** on the battery under three initials (DRIVERS and NEW
  DRIVER pages; erase asked twice; a save from the first release opens as
  driver 1).
- **OPTIONS**, saved per career: km/h ↔ mph (HUD digits, label, and TYRES →
  TIRES in the tune shop); automatic ↔ manual gears on R / L. The gear is on
  the HUD in both modes.
- **Rescue**: the stuck count leaks instead of clearing (a car held square to
  a flat wall was never rescued).

Controls: B throttle, Y brake, A handbrake, d-pad, START pause, SELECT rescue,
R / L gears (manual). Menus: A / START accept, B back, Y sell / erase.

## 3. What is verified, on which bytes

On `dcb6ac0f…` (the game code of `5c83c244`):

- Every game suite, twice (the implementer's run and the stopped audit's own
  re-run, one module a process): frontend 30, race view 26, tuning 22, race
  rules 16, audio 6, region 8, `test_fgt_tools` 11, converters 170 — all pass.
- `make width-check tick-check time-check cleanroom map-check register
  rail-registered`: clean.
- The sweep, all twelve events, stock class car: 2nd on ten, 1st on two
  (STREET CUP 1, GRAND FINAL).
- Frame cost, re-measured in the region probe's cases and `rescue_load.py`:
  no frame over 90 % on either console (design record §5, fourth row).

**Not verified:**

- **`make gates` (65 gates + the kit's whole test suite, ~1.6 h) has not been
  run on any commit of the gameplay round.** The last full run was on
  `c9785fd9` (64 gates ok; 2743 passed / 15 skipped / 4 failed — the four are
  `tests/test_batch_union.py` needing PyYAML, which is not installed in the
  venv and which I did not install; the owner has not said to). Nothing
  outside `forge_gt` was touched except `README.md` and one row of
  `docs/09_feature_register.md`, so I expect it to pass — expected, not shown.
- **The independent audit of this round (audit-5) was stopped before it wrote
  a report**, at the owner's request. There is no verdict. Its brief is
  `…/scratchpad/audit5_brief.md` and what it had gathered — its test re-run,
  gate logs, steering / parts / saves / options / region experiments, a
  partial sweep — is under `…/scratchpad/audit5/logs/` (scratchpad =
  `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad`;
  it is session scratch and may be cleaned). It planted no faults: the tree
  was clean and the ROM's md5 unchanged when it stopped. The project's
  protocol (CLAUDE.md "Audit Protocol") calls for a full audit of an engine
  change like this one; it is owed if the round is to be called audited.
- Nobody has judged the feel. The tests pin the handling model, not whether a
  person finds it "normal"; the owner has the ROM.

## 4. Open items, in order

1. **Two events are too easy, and on technical circuits the fields spread too
   far.** Measured lap times (`field_sweep.py --laps`, a partial run: events
   2–7) against the estimate, as per cent slower than the scripted stock car:

   | event (circuit) | estimate, slowest → leader | measured |
   |---|---|---|
   | ROOKIE CUP 3 (SAKURA RING) | +11.6 +7.1 +4.8 +2.8 −2.9 | +13.2 +8.8 +6.6 +4.7 +0.0 |
   | STREET CUP 1 (NEON HARBOR) | +11.0 +7.2 +5.1 +2.7 −2.5 | **+27.6 +17.6 +13.6 +16.2 +3.9** |
   | STREET CUP 2 (RED MESA) | +9.9 +7.4 +4.8 +2.6 −3.5 | +12.5 +9.1 +5.5 +5.5 −0.1 |
   | STREET CUP 3 (GRAND CIRCUIT) | +9.0 +6.5 +4.4 +2.1 −3.0 | +6.7 +4.4 +8.5 +1.2 −0.9 |
   | PRO TROPHY 1 (SUNSET BAY) | +9.6 +7.9 +4.6 +2.6 −3.1 | +5.4 +2.9 +0.3 +0.0 −1.3 |
   | PRO TROPHY 2 (SAKURA RING) | +9.6 +7.2 +5.0 +2.7 −2.4 | +11.5 +9.4 +7.1 +4.7 −0.0 |

   Two things in it. The estimate is about 11 points optimistic for rivals on
   NEON HARBOR (the walled city: they lose far more in its corners than a
   point-mass model says), which is why the stock car wins there by a street.
   And every leader measures at about the player's pace, not 3 % quicker:
   the catch-up eases a leader by 1/16 once it is eight waypoints clear,
   which is more than its advantage. Suggested: a per-circuit correction in
   `field_estimate.py` taken from a full `--laps` sweep, a quicker leader
   where the sweep says 1st, and either a smaller catch-up step for the
   leader or leaders designed 5–6 % quicker. Then re-sweep. (GRAND FINAL was
   not in the partial data; its trace shows the stock car leading from 50 s
   and winning by about forty waypoints.)
2. **Run `make gates`** on the head commit; then the audit (§3).
3. **Design-record numbers that predate this round**: §5's exhaustive
   after-rescue scans and the VBlank row were measured on the first round's
   build and say so; re-measure or leave marked.
4. Smaller, known and recorded (design record §8): no slipstream; manual
   gears are bare and a rescue leaves the gear where it was; initials are
   A–Z only; one copy of each career; the showroom car is small for its
   turntable; the sprite sliver limit in dense packs; the place badge trails
   by up to two seconds when cars are level.
5. Owner's choices never answered: whether to install PyYAML; whether the
   smoother alternates of the title and menu songs offered earlier in the
   session should replace the ones in the build (they were not chosen and
   are not in the tree; the first-pass songs are kept in
   `assets/fgt_audio/mml/alt_v1/`).

## 5. How to work on it without losing an afternoon

- A whole race on the emulator takes about as long as it does to play. Run
  suites one module a process in parallel, and sweeps `--frozen DIR` (a copy
  of `build/forge_gt.sfc`, `build/assets/fgt` as `assets/`, and
  `build/fgt/symbol_map.json`) so the tree can change underneath.
- Every test module runs `make forge_gt` when it starts: do not edit a build
  input while any test process in that tree still has modules to start.
- `make forge_gt FGT_DEFS=…` needs `touch game/forge_gt/main.asm` first.
- `pytest a.py b.py` with a mistyped name collects 0 items and exits 0.
- Never `pkill -f` / `pgrep -f` — or `ps | grep "[x]name" | xargs kill` — in a
  command line that contains the name anywhere else: it kills its own shell
  (three times this session, the last one while writing this).
- Race state has no spare direct page: new race variables go in work RAM
  (`state.toml`, no `@dp`) and are read with `a:`.
- The save block's layout is `forge_gt.inc` `SV_*`; bytes 52..63 are still
  spare. The checksum covers them.
- A balance sweep is only as good as its driver: one that cannot overtake
  finishes last in a field it is 8 % quicker than, and one that passes 22
  texels wide instead of 18 takes to the grass on SUNSET BAY. Print the pack
  (`--trace 60`) before believing a finishing place.
- Original game only: `make cleanroom` is a name tripwire over committed text;
  no retail names in the tree.
- Commit messages end with the two attribution lines the earlier commits
  carry (use the new session's own link).
