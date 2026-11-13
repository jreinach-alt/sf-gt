# Paper cuts — forge_gt audit-5 (the gameplay round, audit-1 of the round)

Friction met while auditing `88834d84` (game code `5c83c244`) against the owner's
requests. Tags: clunky / easy / surprise, and HIGH / MEDIUM / LOW cost. The report
is `docs/audit/forge_gt-audit-5.md`.

## The uninitialised-read query cannot see a byte that is written later — surprise, MEDIUM

`Machine.get_uninitialized_reads()` reports bytes whose write counter is still zero
when it is asked. A byte read before its first write and written afterwards (the
menu's key-repeat counter `US_MREP`, read on the first menu tick when LEFT or RIGHT
is held through the title) is not in the result — the query returned an empty dict
while the core printed `[CPU] Uninitialized memory read: $000057` / `$000058` on
stdout in the same run. Every test and audit that asserts "no uninitialised read"
through the query has this blind spot. Found only because a script's log happened
to capture the core's stdout. **Rule worth keeping:** capture the core's own
`[CPU] Uninitialized memory read` lines (they are the precise event) and fail on
them, or make the query report reads whose first access was a read.

## A machine shared with the implementer's probes makes every run 2–3× slower — clunky, MEDIUM

Six emulator test modules, four sweep processes, my experiment queues and the
implementer's own probes in the other worktree all ran on one eight-core machine;
the load average reached 25. Nothing broke (every run reads a frozen copy and has
its own emulator home), but a whole-race measurement that takes four minutes alone
took ten, and I re-ordered and trimmed the race queue twice. A round whose audit
needs forty whole races wants either the machine to itself or a budget written into
the brief.

## Scripts inherited from a stopped attempt: useful, but each had to be re-read — easy, LOW

The first attempt's scripts (`audit5/`) saved hours. Two of them carried guesses that
would have produced wrong evidence if run as they were: the steering script's
"squeal audible" detector assumed a DSP source number (30) the calibration did not
support, and the saves script's "START hammered" check ran long enough to start a
race, then called that a failure. A script inherited from an unfinished run is a
draft, not an instrument.

## The NEW DRIVER / OPTIONS hold-to-repeat strobes a two-state switch — easy, LOW

Holding RIGHT on OPTIONS flips km/h ↔ mph every fourth frame and saves each time
(26 flips, 27 battery writes in two seconds). The repeat was written for the letter
wheel and inherited by a page with a toggle. Worth a line in the menu's page-table
comment: a page's left/right action is called on the repeat too.

## A test aid that pokes the player's lap ends the race — surprise, LOW

To get a "no catch-up" reference I wrote the player's `CAR_LAP` to 9 every tick with the
car parked (so every rival would count as behind). The race ended on the first tick with the
player first: the lap machine takes a lap past the race's count as the flag. Two whole-race
runs wasted; the clean race with the player in the pack served as the reference instead.
A probe that wants a rival's pace without the catch-up needs a kernel hook, not a poke.

## The PAL identity check was not extended when a picture-side routine became a physics input — surprise, HIGH

`fgtr_engine` is skipped on the first tick of a PAL two-tick frame by design (§4: "the rev
model … once"). This round made it write `US_MPULL`, which `fgtr_speed` reads every tick, and
the region test was extended only for the edge-triggered shifter. The audit-2/3 per-tick
comparison, re-run with a manual pad, diverges from tick 264–414 on (finding A5-1). **Rule
worth keeping:** whenever a routine on the once-a-frame list gains an output, grep who reads
it; if the race kernel does, it is no longer picture-side.
