# The opening: logo -> film -> title, and the two builds (2026-12-23)

Approved by the owner on 2026-12-23 from a silent preview and a storyboard
("This is perfect. Your choreography is approved"). Changes to what the
player sees go back to the owner; how it is built does not.

## 1. What the player sees (the invariant the tests enforce)

1. Black. The SuperForge emblem rolls in from the left and stops; the card
   (words, scrolling lines) comes up behind it and goes again. As today, on the beat.
2. **The emblem does not move, blink, shrink or change place.** Light comes up
   round it and it IS the rim of the red car's wheel, close up. The camera pulls back.
3. The race: ignition, burnout, grid, launch, city, tunnel, old town, ice, dam, sunset, train.
4. The car slides in and stops **in the title screen's own framing**. Nothing
   in that picture moves when the title replaces it: the bars go and the logo is there.
5. A blink of black at most, then the whole title, at full brightness, on the
   beat its song's hook starts. PRESS START and the evening run as they do today.
- START, A or B at any moment from the first frame goes straight to the
  settled title with its song. That press does nothing else.
- It plays at power-on and reset only (not on the way back from the menu).
- No chip, no `.msu`, a bad header, or no track 1: today's intro, exactly.

## 2. The clock

172 BPM; one beat = 0.34884 s = 10.482 film pictures (30.049 a second, two
display frames each) = 20.965 display frames NTSC, 17.444 PAL.

| beat | s after beat 0 | |
|---|---|---|
| (30 frames before) | | black, as today |
| 0 | 0.00 | the MSU-1 track starts; the roll starts |
| 4 | 1.40 | the emblem stops; the card fades in |
| 10 | 3.49 | the card has gone; **film picture 0** |
| 118 | 41.16 | the title song's 8-beat intro starts, on the SPC, under the last shot |
| 126 | 43.95 | the film is over; the title is on screen; the song's loop (the hook) starts |

The cut is `art/fgt/film/opening_cut.py`, LOCKED: 116 beats, 1,216 pictures.
Beats, not frame counts, are the contract: on PAL the logo's frames are
fewer, so the emblem still stops on beat 4 and the film starts on beat 10.
The black before the title comes out of the film's last pictures, never
after beat 126.

## 3. The two joins, in pixels

- The film is 224x144 at screen x 16..239, y 40..183; one film pixel is one screen pixel.
- **In:** the emblem rests centred on screen (206, 112), film (190, 72), ring
  radius 25.8 px mid-stroke (`tools/fgt/intro_fx.py`). Film picture 0 is the
  emblem on black, drawn from the game's own emblem tiles and colours, pixel for
  pixel. From there the picture turns it into the rim: ring to rim, four discs to
  five spokes. Rim and ring share centre and radius until the camera moves.
- **Out:** the last 21 pictures of `o25_mark` (2 beats) are still, and equal
  the title picture's crop at the same place without its logo: same camera, car,
  wheel at screen (145, 132), light. The title's art is
  `art/fgt/ui/blender/scene_title_night.py` + `compose_night.py` (sunset). Its logo
  overlaps the crop; the logo appearing is the title's arrival, everything else must
  line up to the pixel. Colours may differ by quantisation only.

## 4. The two builds

| | enhanced | standard |
|---|---|---|
| files | `forge_gt_msu1.sfc`, `.msu`, `-1.pcm`, one folder | `forge_gt.sfc` |
| start | §1 | today's 5 s intro |
| make | `make forge_gt_msu1` | `make forge_gt` |

- Same commit, same game, same save format and SRAM layout.
- **The standard ROM is byte-identical to the one before this work**: md5
  `cbd9b6edc0dac20b5f5507b5ed09081f`. That is the proof it holds no film code.
- `tools/fgt/publish.py` publishes both, each from a clean build.
- The `.msu` and `.pcm` are never committed.

## 5. Lanes

| lane | branch | owns |
|---|---|---|
| player | `claude/fgt-opening-player` | the engine pieces, the opening scene, both builds, tests |
| film | `claude/fgt-opening-film` | `art/fgt/film/` but the sound; the `.msu` |
| score | `claude/fgt-opening-score` | `art/fgt/film/opening_sound.py`; the `.pcm` |

They meet on `claude/fgt-opening`. Nothing is pushed.

## 6. Acceptance

- O1 The emblem's pixels are on screen, unmoved, on every display frame from its stop to film picture 0 and across the switch.
- O2 Every film picture goes up in order, two display frames each, screen = file; the player's fault totals are all zero.
- O3 The title's first frame falls on beat 126 +-1 display frame against the track and the song; the black before it is measured and stated.
- O4 The crop of the last film picture and of the title line up (wheel, car outline, line) to the pixel.
- O5 A press at any of at least 12 points, logo to last picture, gives the settled title, its song, no stray sound, no missed frame after.
- O6 No chip / no `.msu` / bad header / no track: today's intro, frame for frame.
- O7 The standard ROM's md5 is the one above.
- O8 NTSC and PAL, O1-O6.
- O9 On the owner's console: picture, sound, joins, a saved game.
