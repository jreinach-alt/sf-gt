# Paper cuts: forge_gt library swap, audit-1 (2026-12-03)

Each entry carries two tags, as the existing `docs/fgt/dx_paper_cuts_*.md`
files use them:
- the feeling: **clunky**, **easy** or **surprise**;
- the cost: **HIGH**, **MEDIUM** or **LOW**.

The audit record is `docs/audit/forge_gt-libswap-audit-1.md`.

- **surprise / MEDIUM: the engine-audio module rebuilds the tree's ROM in
  the middle of a run.**
  - **What happens.** `test_forge_gt_engine_audio.py`'s `freeze()` touches
    `main.asm` and runs `make forge_gt FGT_DEFS=…` in the tree it is run
    from. It then rebuilds the shipping ROM. Any other emulator module in
    the same tree that loads `build/forge_gt.sfc` in that window fails the
    Session md5 guard.
  - **Where it is written down.** HANDOFF §5 says to run such modules in
    their own tree copy. But no audit brief or module docstring says
    *which* modules rebuild.
  - **What it cost.** I started the module beside the intro, frontend and
    pause run, and had to stop it by PID before its fixture reached
    `freeze`. Running it in an rsync copy of the worktree was the fix,
    ~10 min.
  - **The fix.** Name "rebuilds the tree's ROM" in each such module's
    `runtime:` docstring line, or have `freeze` build in a temporary copy.
- **surprise / MEDIUM: a load's side effects were checked on music and
  game state, not on the screen's sound effects.**
  - **What was checked.** The implementer's transition tables measured music
    starts and screen frames, and the lockstep runs compare game state.
  - **What none of them check.** Whether the front end's own effects still
    play while a bank reloads. They do not: TAD drops them (A1-1).
  - **How it was found.** A 30-frame read of the effect voices' envelopes
    after one D-pad press, int23 against the new ROM.
  - **The fix.** Any change that lengthens a load should add "press a menu
    button inside the load window" to its A/B listing.
- **clunky / LOW: the CLAUDE.md paper-cut instruction names
  `docs/dx_paper_cuts.md`, which does not exist on this lineage.** The
  `forge_gt` cuts live in per-sprint files under `docs/fgt/`. This file
  follows that convention.
- **clunky / LOW: the worktree-isolation guard refuses compound shell
  commands.** It refuses anything with a heredoc, a `git` call inside a
  chain, or several `cd`s. Every probe launcher had to be split into plain
  single commands or written as a script file first. The guard costs a
  retry each time, ~10 min over the audit.
