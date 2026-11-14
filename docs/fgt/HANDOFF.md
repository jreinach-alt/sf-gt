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
| The ROM | `make forge_gt` → `build/forge_gt.sfc`, 4 MB. `build/` is git-ignored; the build is deterministic. Round 3's final game: see the last commit message for its md5 |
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

Round 4, front end (branch `claude/fgt-round4-front`, record
`docs/audit/forge_gt-round4-front-impl.md`): weights in lb with mph; the
title's sweep, glints and glowing prompt (`engine/features/fgt_title`, ideas
not built in `docs/fgt/title_ideas.md`); the title's code `← ↑ ↓ → ↑ ↓ → ↑ L R`
starts a DEBUG session for the power-on: each career chosen opens with every
event and 5,000,000 CR in RAM only, and nothing is written to the battery;
HOME's SAVE reads DEBUG MODE, greyed (design.md §3). Then the owner's
power-on intro: the SuperForge emblem rolls in like a tyre, the logo's card
with its diagonal lines fades in and out behind it, the emblem shrinks onto
the car's front wheel as the title fades in, and is swapped for the wheel;
START skips (design.md §3 "The power-on intro", `tests/test_forge_gt_intro.py`;
every test that passes the title now skips it first: `play.Career.pass_intro`).
Its audit is owed.

Controls: B throttle, Y brake, A handbrake, d-pad, START pause, SELECT rescue,
R / L gears (manual). Menus: A / START accept, B back, Y sell / erase.

## 3. What is verified, on which bytes

On the build after audit-7's remediation (A7-1, A7-6, A7-2:
`docs/audit/forge_gt-remediation-7.md`; the last commit message has the md5
and the counts):

- Every game suite, one module a process (299 tests).
- `make width-check tick-check time-check cleanroom map-check register
  rail-registered`: clean; `make microzero racer` md5s unchanged.
- The sweep (`tools/fgt/field_sweep.py --laps`): the stock class car **2nd on
  all twelve events**; the leader 1.4–2.5 s ahead at its flag on ten, 4.1 s
  (WORLD GP 1) and 6.2 s (WORLD GP 2) on two. Audit-7 measured 12–15 s on the
  four fields round 3 redesigned.
- Every field's grid is its pace order as measured parked (`field_sweep.py
  --parked`: the player out of the race, so nobody eases), all twelve,
  asserted by `test_every_field_is_on_the_grid_in_its_measured_pace_order`.
  Tight pairs: PRO TROPHY 3 cars 2 / 3 0.2 %, STREET CUP 1 cars 2 / 3 0.4 %.
- The bracket: audit-7's `late` driver now WINS STREET CUP 1 and PRO TROPHY 3
  (by 2.0 and 3.0 s); on GRAND CIRCUIT it is slower than the sweep's driver
  (it corners too fast there), so it is second in STREET CUP 3 and the GRAND
  FINAL. `noline` (never pulls out): 3rd, 4th, 2nd, 2nd on the four.
- Frame cost: the run home after the flag is scanned now (`frame_scan.py`
  runs to the scene's end); the podium sting loads 64 bytes a frame over five
  frames instead of 276 in one (audit-7 A7-1: a PAL two-tick frame overran).
  After the flag, PAL with every frame forced to two ticks: 227–240 of 312;
  NTSC 156–182 of 262. Before the flag, on the A7-1-only build, WORLD GP 1 PAL
  295/312 and NTSC 236 exactly as audit-7 measured; on the final build WORLD
  GP 1's field changed and its worst fell to 275 / 213 — see the remediation
  report for the dearest pre-flag frame now. None dropped.
- Audit-7 (validation of remediation-6): PARTIAL, findings A7-1 … A7-6.
  A7-1, A7-2, A7-6 remediated (`docs/audit/forge_gt-remediation-7.md`);
  **the validation of that remediation (audit-8) is owed.** A7-3, A7-4, A7-5
  are open (A7-4's text errors partly superseded where this remediation
  rewrote §1.2).

**Not verified:**

- **`make gates`** (the kit's whole suite, ~1.6 h) on any commit after
  `c9785fd9`. Outside `forge_gt` only `README.md` and one row of
  `docs/09_feature_register.md` changed.
- **Feel.** Nobody has judged by hand: the steering, running wide with the
  d-pad held flat out (A5-3, deferred to the owner), the rivals' lines on
  screen, passing an inside-holding rival.

## 4. Open items, in order

1. **Audit-8** (validation of remediation-7), then A7-3, A7-4, A7-5 (open).
2. **The owner's play-test** of round 3.
3. **Inside lines on fast bends** (record §8): a rival holding the inside
   takes the centre line's advised speed through a tighter radius; on GRAND
   CIRCUIT the quick cars run wide onto the grass 5–6 % of the race. Fix:
   scale the target speed by the line's radius (≈ 1 − d·κ/2) — a multiply
   in every aim, on the frames that set the PAL budget (295/312), so it
   needs a saving elsewhere first.
4. **A5-3 (deferred):** a held d-pad flat out runs wide instead of scrubbing.
5. **Rivals do not pass one another** (lane-swapping tried, taken out).
6. **The estimate's corrections** (`EVENT_BIAS`, `PLAYER_BIAS`,
   `LEADER_BIAS`) belong to the kernel and driver they were measured with:
   after any AI or sweep-driver change, re-sweep all twelve with `--laps`
   AND `--parked 3` (a race eases its leader: only parked laps are a
   leader's pace), `--calibrate` with the race logs first and the parked
   logs after, and redesign what misses (record §1.2) — then check the
   order parked; `--design` alone bunched fields on NEON HARBOR and PINE
   RIDGE.
7. **`make gates`** on the head commit.
8. Smaller, recorded (record §8): no slipstream; manual gears bare;
   initials A–Z, and a first-release career has no way to get initials; one
   copy of each career; the showroom car small; the sprite sliver limit in
   packs; the badge trails by up to two seconds when cars are level.
9. Owner's open choices: PyYAML; the smoother title/menu song alternates.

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
- The save block's layout is `forge_gt.inc` `SV_*`; bytes 52..63 are spare
  (52 was round 4's first-build SV_OPEN; saves with it set load as any other).
  The checksum covers them.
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
