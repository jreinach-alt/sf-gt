# Paper cuts — round 4 race side, audit-2 (2026-11-15)

Validation of `claude/fgt-round4-race2` at `76cb7582`
(`docs/audit/forge_gt-round4-race-audit-2.md`; it validates
`docs/audit/forge_gt-round4-race-audit-1.md`,
`docs/audit/forge_gt-lines-audit-2.md` and
`docs/audit/forge_gt-round4-race-remediation-1.md`).

- **surprise / HIGH — the balance bracket had a hole exactly where the owner
  drives.** The bracket's drivers jump from `late` (106 % of the advised
  corner speed, brakes for every corner) to `flat` (never lifts, hits the
  walls square, 7–9 s a lap slower). A driver at 110–115 % — arrive a little
  hot and let NEON HARBOR's walls take it — was never run, and it is the
  quickest driver on that circuit in every quick car (GLACIER X4 + two parts
  61.17 against the record's 62.57). The design, the laps file and both
  NEON HARBOR tests all read the bracket, so all of them agreed with each
  other and none could see it. HANDOFF §5 already says "a balance sweep is
  only as good as its driver"; the addition: when a circuit's walls are part
  of the design (an all-out circuit), sweep the corner share upward in steps
  (1.06, 1.10, 1.15, 1.20) before believing which driver is quickest. A
  four-line wrapper (`<scratch>/bin/fsx.py`) adding drivers to
  `field_sweep.DRIVERS` before `main()` was enough.
- **surprise / MEDIUM — a scripted driver that cannot pass hides a quicker
  car.** In ten NEON HARBOR races the quicker car finished 0.6 s behind the
  leader with flying laps equal to the leader's to the hundredth: it was
  sitting behind it. Only the solo laps (`--solo`) and one rocket start from
  pole that put it ahead showed it is 1.1 % quicker. When a "2nd by 0.6 s"
  car's flying laps match the car ahead's, run it solo.
- **clunky / MEDIUM — the last commit re-broke a gate the record says is
  green.** `make cleanroom` fails at HEAD because the remediation record
  quotes the retail-named test name that its first cleanroom run caught. The
  gates were run before the record was committed. Run the gates on the
  final commit, after the docs.
- **easy / LOW — car stats are level sums, so a purchase search is a Pareto
  frontier.** `tests/fgt_model.py levels()` is all the driving model reads,
  so every buy within a budget reduces to a five-number vector; 107 buys
  became 22 frontier candidates in a second, and whole races were needed only
  for those.
- **clunky / LOW — a worktree-isolated agent cannot pipe `git archive` into
  `tar`** (the isolation check refuses the compound git command); `git
  archive -o FILE REV` and a separate `tar -x` works.
- **clunky / LOW — a per-job completion Monitor floods the context.** With
  ~200 queued emulator jobs, one notification per job was too many; a
  background `until … done` wait on a count, plus a summary script per job
  family, was the workable pattern.
- **easy / LOW — older ROMs and newer readers.** `play.Career.cars()` slices
  `FIELDS` by the block's size, so an older ROM (the merge build, 62 fields)
  reads fine, but a script that indexes `c["HELD"]` fails on it; use
  `c.get("HELD", 0)` in tools meant to compare builds.
