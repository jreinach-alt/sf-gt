# DX paper cuts — SUPERFORGE GT interface art sprint (2026-11-11)

Written by the interface-artist agent. This tree has no `docs/dx_paper_cuts.md`
yet, so the entries live here; fold them into the canonical file when it exists.
Tags: clunky / easy / surprise, and HIGH / MEDIUM / LOW cost.

## The art bible does not budget CGRAM for the menus — surprise, MEDIUM

Section 5 says the title and the three backdrops each take "eight 16-colour
palettes", and that panels are BG2 and text is BG3. In Mode 1 those three
claims collide: BG3 is 2bpp and reads CGRAM 0..31 (BG palettes 0 and 1), and
the BG2 panels need a 16-colour palette of their own. A backdrop that really
used all eight palettes would leave the text and the panels nothing.
Section 1 has a CGRAM table for the race; there is no such table for the
front end. I resolved it in the assets (palette 0 = text, palette 1 = panels,
backdrops use 2..7, the title pins its palette-0 colours 1..3 to the white
text set) and the converter enforces it, but it cost a design pass and is a
deviation the lead has to know about. **Fix:** add a "CGRAM budget in the
menus" table to section 5 of the bible.

## OBJ size pair and OBJ VRAM budget are only implied — surprise, LOW

That sprites are 16x16 / 32x32 only (so there is no 8x8 OBJ and every HUD
element sits in 16x16 cells) is stated in one comment in `geometry.py`
(`TIERS`), not in the bible. Likewise nothing says how many OBJ tiles the HUD
may keep resident during a race while six cars stream through the same 512
tiles. I assumed "as few as possible", grouped the sheet in whole rows per
function (lights / badges / banners / always-on) and reused the right half of
FINAL LAP as LAP. **Fix:** one line each in bible section 1.

## OBJ palette 6 is shared by two roles with no owner — surprise, MEDIUM

"HUD sprites and effects" share OBJ palette 6, and the effects are "shared
with the vehicle artist — whoever lands first". Nothing fixed the sixteen
colours, so two agents working in parallel would each invent a palette. I
published one (`art/fgt/ui/uipal.py: HUD`, exported as `fgt_hud_obj_pal.bin`)
with smoke / dust / flame ramps in it, but the vehicle artist may already
have drawn effects against another. **Fix:** put a palette that two roles
share into the bible before dispatch, the way the car palette roles are.

## Worktree shell guard rejects ordinary compound commands — clunky, MEDIUM

The isolation guard refuses any Bash call it cannot prove stays in the
worktree ("too complex to verify"): a heredoc after `&&`, two heredocs in one
call, `sleep N; cat file`. Each refusal costs a round trip, and the working
pattern (write the script with the Write tool, then run one plain command) is
not documented in AGENTS.md. Four refused calls this sprint.
**Fix:** a short "shell patterns that pass the guard" note in AGENTS.md.

## Five agents on eight cores: Blender renders 3-5x slower than measured alone — clunky, MEDIUM

Load average sat at 18-21 for the whole sprint. A title test render that took
17 s alone took 38 s, and the 1024x896 / 128-sample final took about ten
minutes. I rendered the backdrops at 3x / 80 samples (about seven minutes each) instead of the 4x / 128 the title got.
Not a tooling bug, but the brief's "8 cores, shared with four other agents"
undersells it: plan render-heavy roles to start their long renders first.

## `superforge` and `fetch` MCP servers did not connect — clunky, LOW

Both reported connection failures at session start (`fetch`: `uvx` not on
PATH; `superforge`: connection closed). Nothing in this sprint needed them —
the work is Blender + Pillow — but AGENTS.md steers agents to those tools, so
an engine-side agent in the same environment would have been blocked.

## Mock-ups depend on other roles' unfinished work — easy, LOW

The race-HUD mock-up needs a sky, a floor and a car; the menu mock-ups want
the showroom still. I added `art/fgt/ui/fetch_mock_inputs.py`, which snapshots
whatever the other roles have delivered into `art/fgt/ui/mock_inputs/` and
lets `mockups.py` skip what is missing (the floor is synthetic). Worked well;
recording it as a pattern worth keeping.
