# The film player in GT: what differs from `claude/last-light`, and why

For the reconciliation of the two lineages. Ported: `msu1`, `msu1_fmv2`,
`blank_bands`, `irq_disarm`, the allocator's MSU-1 class, blank bands, INIDISP
gate, `own_channel`, declared NMI CPU time and the GP-DMA errata, the census
tool, the encoder. Not ported: `apu_unmute` (GT's sound driver owns the audio
CPU), the SuperFX / SA-1 rules, `[channels]` in game.toml, pre-armed GP-DMA on
an unarmed NMI (asserted absent), the seamless cut's tail.

| where | deviation | reason |
|---|---|---|
| `scene_mgr` NMI | the short HDMA re-arm runs in the scene with the letterbox only (`ES_SM_GATED_SCENE`); every other scene keeps the 128-B block copy | the standard ROM must be byte-identical, and the enhanced build's title, menu and race keep the standard build's NMI timing |
| allocator | the rules that rest on the re-arm (span, scene_mgr's budget charge, unshared channel pass) apply to that scene only | same; no other composition's map moves |
| allocator | `_avoid_time_shares` is kept but not called | it may move a global channel, so every scene's |
| allocator | `[[scene]] vblank_alone = [...]`: named features never share a VBlank with the rest; the budget is the dearer group | the emblem's OAM upload and the film's window are both the opening's, never in one frame |
| allocator | a shared VBlank claim beside a letterbox is refused as before, except in a scene that declares `vblank_alone`, and even there never on the letterbox's channel | GT's OAM and text queues are global and not `own_channel`. Measured on every film frame: top band IRQ on line 1, no other VRAM or OAM upload (`test_every_picture_goes_up_whole...`; audit-1: that test is the only guard behind the declaration); the undeclared case is refused (`test_gts_opening_is_refused_without_its_vblank_alone`) |
| allocator, `scene_mgr` | `ES_SM_GATE_PAIR` is in low work RAM ($1EF8), not direct page | the race has 1 B of direct page left; banks $00 and $80 both show it |
| `scene_mgr` | a cut asserts forced blank in `@switch` instead of a frame ahead, only when a letterbox scene is composed; the rest of the seamless cut is not here | one black frame less before the title; the title's load is longer than a VBlank, so lifting the blank mid-frame would tear |
| `msu1` | composed by the scene, not a global | direct page again; only the opening uses the chip |
| `msu1_fmv2` | `MFV2_PLAY_AT`: play from a given picture on a preset clock (`FV2_C_FROM`, `FV2_C_CLOCK0`; `fv2_ctl` is 24 B) | picture 0 has to land on beat 10; the console proof starts mid-film |
| `msu1_fmv2` | the "hidden" TM write is skipped until the first picture is up | until then the screen is the emblem, which may not blink; nothing of it is in the shared tiles |
| `msu1_fmv2` feature | `fv2_layer` consents to scene writes of BGMODE, TM, BG1SC, BG12NBA | the logo is shown on them before the film |
| `blank_bands` | `bb_blank` is always emitted in CODE; its bank may be $00 or $80 | the player is in bank $FF, the indirect HDMA's bank is the pair's |
| `msu1` | `MSU1_STATUS` names its test switch `::MSU1_BUSY_SIM` | the driver is included inside a scene's scope here, where the bare name is a new symbol from its second use on (audit-1 F5) |
| code placement | driver, player and opening in window 190 ($FF:0000), a third code bank | ROM0 and FARCODE have no room; inside the bank the ported code calls itself unchanged |
| tests | `test_blank_bands_claim.py`: the pair's class, and the shared-claim test's cross-scene half | the two rows above |
