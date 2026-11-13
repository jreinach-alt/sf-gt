# SUPERFORGE GT — handoff (updated 2026-11-13, round 3)

For whoever picks this up next: the state, what is verified and what is not,
and the open items in the order I would take them. Round 2 (the gameplay
round) closed with this file; round 3 (the owner's second requests: the
initials screen, rivals' lanes and lines, rebalancing; and the remediation
of audit-5) updated it.

## 1. Where everything is

| | |
|---|---|
| Branch with the game | `claude/forge-gt` (worktree `.claude/worktrees/showcase-build`) and `claude/forge-gt-next` (worktree `.claude/worktrees/forge-gt-dev`) — the same commit; develop in `forge-gt-dev`, keep `showcase-build` frozen for long test runs and audits, fast-forward it when a verification starts |
| Nothing is pushed | no remote branch, no PR. Pushing was never asked for |
| The ROM | `make forge_gt` → `build/forge_gt.sfc`, 4 MB. `build/` is git-ignored; the build is deterministic. Round 3's game is md5 `f4ef65de9d3ccbedd1a1b49041290cf2` |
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

On `f4ef65de…` (round 3):

- Every game suite: frontend 31, race view 26, tuning 22, race rules 20,
  audio 6, region 9, `test_fgt_tools` 12, converters 170 (see the round-3
  commit for the run).
- `make width-check tick-check time-check cleanroom map-check register
  rail-registered`: clean.
- The sweep (`tools/fgt/field_sweep.py`, a scripted driver with the rivals'
  cut correction that passes on the free side of the road): the stock class
  car **2nd on all twelve events** (record §5).
- Frame cost (region probe): start NTSC 229/262, PAL 286/312; after a
  rescue 227/262, 278/312; none dropped.
- Audit-5 (on round 2's build, the restarted run): PARTIAL — one HIGH, five
  MEDIUM. All are remediated, accepted or deferred in round 3; see
  `docs/audit/forge_gt-round3-impl.md` §3.
- Audit-6 (validation of that remediation + audit of round 3's three
  requests): dispatched on round 3's commit; see its report
  `docs/audit/forge_gt-audit-6.md` if it has landed, or this file's next
  update.

**Not verified:**

- **`make gates`** (the kit's whole suite, ~1.6 h) has not been run on any
  commit after `c9785fd9` (there: 64 gates ok; 2743 passed / 15 skipped / 4
  failed — `tests/test_batch_union.py` needs PyYAML, not installed, the
  owner not asked). Outside `forge_gt` only `README.md` and one row of
  `docs/09_feature_register.md` changed; expected to pass, not shown.
- **Feel.** Nobody has judged by hand whether the steering is "normal",
  whether running wide with the d-pad held flat out (audit-5 A5-3, deferred
  to the owner) is fair, or whether the rivals' lines read on screen as the
  owner pictured. The tests pin the models.

## 4. Open items, in order

1. **Audit-6's findings**, when it reports: remediation, then a validation
   audit, per CLAUDE.md's protocol.
2. **The owner's play-test** of round 3: the initials screen, the lanes,
   passing an inside-holding rival, the balance.
3. **A5-3 (deferred):** a held d-pad flat out now runs wide instead of
   scrubbing speed (19–37 % off the road on PINE RIDGE and GRAND CIRCUIT). If
   the owner finds it punishing: a gentler grass edge, or a lift-off assist.
4. **Rivals do not pass one another.** Lane-swapping was tried and taken out
   (it moved four events and cost frame time); the fields are designed so it
   is rarely needed. A cheaper version would be a feature of its own, with a
   full re-sweep after it.
5. **The estimate is calibrated per event** (`EVENT_BIAS`, `PLAYER_BIAS` in
   `tools/fgt/field_estimate.py`), measured with round 3's driver on round
   3's kernel. Any change to the AI or the sweep's driver invalidates them:
   re-run `field_sweep.py --laps` on all twelve and re-derive (the method is
   in the file's header and the record §1.2).
6. **`make gates`** on the head commit.
7. Smaller, recorded (design record §8): no slipstream; manual gears are
   bare; initials A–Z only, and a first-release career shows `---` with no
   way to give it initials; one copy of each career; the showroom car is
   small for its turntable; the sprite sliver limit in dense packs; the badge
   trails by up to two seconds when cars are level.
8. Owner's choices never answered: PyYAML; the smoother alternates of the
   title and menu songs (offered in round 1, not in the tree).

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
  finishes last in a field it is 8 % quicker than; one that passes on the
  wrong side of the road, or cuts bends, takes to the grass. When the AI's
  driving changes, change the sweep driver's to match. Print the pack
  (`--trace 60`) before believing a finishing place, and use `--laps` (every
  car's flying laps) to design against, not places.
- Original game only: `make cleanroom` is a name tripwire over committed text;
  no retail names in the tree.
- Commit messages end with the attribution line(s) the session's system
  reminder gives (round 3: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`).
