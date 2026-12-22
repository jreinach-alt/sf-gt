# SUPERFORGE GT — title screen effects: built and on the shelf

The owner (round 4): *"The title screen should be visually, a little flashier.
What can we do here to spice that up?"* The owner was away, so three effects
were chosen and built; this page lists everything considered, so more can be
picked later. Costs are what the title scene would pay; the title has the
whole machine to itself (no race kernel, no streaming), and its frame work
was 10–16 lines of 262 before any of this (US_LOAD_V, measured).

## Built (round 4, `engine/features/fgt_title`, data `tools/fgt/title_fx.py`)

| effect | what you see | how | cost |
|---|---|---|---|
| **Logo sweep** | every 4.3 s a slanted light — a 12-px band and a thin 4-px one after it — crosses SUPERFORGE GT in 1.75 s (NTSC; on PAL every 5.1 s, in 2.1 s); each letter brightens *in its own colour* (navy → pale blue, blue → ice, orange → pale gold, red → light orange), the black outline untouched | 48 16x16 sprites hold the letters already lit; the OBJ window hides them except inside the two bands; one indirect HDMA channel sets WH0..WH3 per line from a 2.7 KB ROM blob holding every band position, so a frame of the sweep is one pointer (double-buffered tables) | 192 OBJ tiles (6 KB VRAM), 1 OBJ palette, 48 OAM, 1 HDMA channel, 2.8 KB ROM, ~0 CPU a frame |
| **Glints** | a four-point star pops (small → medium → large → medium → small, 0.3 s) on the left headlight, the right headlight, the rear rim and the rear wing in turn, after each sweep | 3 star frames (32x32, 16x16, 16x16), 4 OAM entries, a schedule in the title tick | 24 OBJ tiles, 1 OBJ palette, 4 OAM |
| **Glowing PRESS START** | a two-pixel warm ring around the prompt, a gold → orange → red wave running through it; it blinks with the prompt | 6 16x16 sprites of the dilated glyphs, coloured in 4-px bands; their 8-colour palette turned one step every 4 frames in VBlank | 24 OBJ tiles, 1 OBJ palette, 6 OAM, 16 B of CGRAM writes every 4th VBlank |

The secret code's landing uses them too: a sweep at once and all four glints
together. Measured title frame work with all three running: 13–27 lines of
262 (was 10–16); the song's load frames 168 → 173 lines; no frame missed in
600 (`test_the_title_effects_fit_the_frame`).

Stills and a GIF of the real emulator frames were captured for review (not
committed: they are build outputs of the ROM, regenerate with
`tools/fgt/shot.py`).

## Built (round 4, second request): the power-on intro

The owner, on the title above: *"it's static, the game just loads to that
screen and you press start"* — and then the storyboard: the SuperForge logo
rolls in like a tyre, a background of the logo's diagonal lines fades in
behind it and out again, the logo shrinks onto the car's wheel while the
title fades in round it, and is swapped for the real wheel. Built:
`engine/features/fgt_title/fgt_intro.asm`, `tools/fgt/intro_fx.py`;
`docs/fgt/design.md` §3 "The power-on intro" has the frames, the layers and
the cost. The title's look once settled is unchanged (tested pixel for
pixel). A first plan for the original brief (a "PRESENTS" card, then the
title's logo flying in on its own layer) was replaced by the storyboard
before it was built.

## Built (nt8): the evening, and the train

The owner, on a film strip of stills along the title's foot (nt7s, never
merged: `claude/fgt-title-filmstrip`): *"It fell flat for me because the
images shown are static."* Of nine options they chose "sunset to night", with
stars, a moonrise and a way back to sunset, and asked for a high-speed train
where the grandstand's lit roof was. Design.md §3 "The title's evening".

| what | how | cost |
|---|---|---|
| **Sunset, dusk, night, dawn, sunset** in one loop of the song | two layers quantised at once against four renders; a script of palette words | 18 KB of script, CGRAM writes only |
| **Sun, moon, 44 stars** | sprites between the layers; stars as tiles of the sky | 8 OAM, 116 tiles |
| **A train every ten seconds**, out and back by turns | 26 still sprites, a 98-frame film in runs of shared tiles | 32 KB of tiles, 7 KB of runs, 1.7 KB of each VBlank while it passes |

It settles two ideas below: *sky colour cycling* (the sky has its own layer
and palettes now) and, half, *parallax clouds* (BG2 is the sky, so it could
drift only if the stars' cells moved with it).

## Considered, not built

| idea | cost | why not (yet) |
|---|---|---|
| **Logo flourish: SUPERFORGE GT slides in** (the power-on intro above is the owner's own storyboard and does not move the title's logo) — SUPERFORGE's lines in from alternate sides (per-line BG1HOFS by HDMA, easing out) with a white flash as they meet | 1 HDMA channel for ~1 s, a 64-line table rebuilt per frame (or a ROM table of frames), the flash by INIDISP or fixed-colour add | the picture is one BG1 layer: sliding the logo's lines slides the sky behind them too, so the flourish shows torn sky until it settles — it needs the logo moved to its own layer (BG2 is free on the title) first. The best next one. |
| **Car headlight beams** — two soft cones of light on the road ahead of the car, breathing | colour math (add) on a BG2 layer of cone shapes, or windows + fixed colour | additive light over the reflective road could look superb; needs BG2 art and a blend claim, and the title's TM is fgt_screen's raw claim (a screen/blend composition would refuse beside it until fgt_screen moves to the vocabulary) |
| **Sky colour cycling** — the dusk sky slowly shifting hue | palette rotation on the sky's palettes | the sky shares palettes with the logo and the car (eight palettes chosen per tile): a sky shift would tint the car. Needs a re-quantise that keeps the sky's colours to itself |
| **Parallax clouds / drifting sky** | BG2 strip + HDMA HOFS | no cloud layer in the art; a new art drop |
| **Road reflections shimmer** — the wet road's reflections waver | per-line BG1HOFS wave on the lower rows | moves the car's wheels and the kerb with them unless confined to rows below the car; reads as heat haze, not wet tarmac — worth a try on a crop |
| **Lens flare from the setting sun** — a chain of translucent discs across the picture | 6–8 OBJ discs, colour math on OBJ palettes 4..7 | tasteful only if additive; colour math needs the blend claim noted above |
| **Mosaic "power-on" reveal** | MOSAIC register stepping down over 20 frames | cheap and period-correct, but it competes with the fade-in and hides the art the owner wants seen |
| **Spinning wheels** — the rims rotate | palette animation needs the rims in their own colours | the rims share palette entries with the car body |
| **Scrolling ticker** — "INSERT COIN"-style credits / records line along the bottom | BG3 text and HOFS | busy against PRESS START; it suits an attract mode better |
| **Attract mode** — after 20 s the title runs a replay of a lap | a scripted race in demo mode | the largest of these: a race scene entered without a career, input from a recorded pad. A good round on its own |
