; =============================================================================
; fgt_pause.asm — SUPERFORGE GT: the pause menu
; =============================================================================
; Scene-scoped (included inside the race scope, after fgt_hud.asm). START
; pauses the race — on the grid or racing, never after the flag — and the
; menu opens in a GLASS PANEL, the front end's own (the owner: "place that
; inside a blue/black panel that is identical to the main race/garage/dealer
; menu"), under the PAUSE banner, the list in white and the item under the
; cursor in gold behind a '>':
;
;   lines 24..39  the PAUSE banner (fgt_hud.asm HD_PAUSE_Y: it sits on the
;                 panel's top edge, where the start lights hang; its art is
;                 lines 25..38)
;   lines 40..87  the panel, x 64..183 (120 x 48): its top edge, the
;                 interior (x 66..181, lines 46..85), its bottom edge
;   the words     (nt6v) CENTRED IN THE INTERIOR. The owner: "It's the text
;                 inside the frame that isn't centered either horizontally
;                 or vertically" — the list had sat at the interior's top
;                 (2 lines over it, 15 under). Across: the labels' longest
;                 line (RESTART RACE, EXIT TO MENU: 12 cells) is centred, 10
;                 pixels of interior to either side of its cells, the cursor
;                 a cell to its left as ever. Down: the three items on lines
;                 56..79 (panel lines 16..39), as near the middle as the
;                 panel's 16-line sprite rows let them sit (asserted below)
;
; Under camera d the sky band is lines 0..71 and BG3 is not drawn below it:
; the panel crosses that seam, and its words reach under it, so they are
; drawn INTO its sprites' tiles (fgpm_compose), and its sprites are IN FRONT
; of the cars' in OAM (OAM 28..51, the cars 52..87): no car is drawn over it.
;
; Up / down move the cursor (round, as every list in the front end does) with
; the menu's move sound; A chooses, with its select sound; START resumes.
;
;   RESUME        the race goes on (the pause is left as START leaves it)
;   RESTART RACE  the race scene again, through the fade: its exit, then its
;                 enter, which arms every race variable from the orders the
;                 menu left (US_GRID, US_TRACK, US_LAPS, the career's
;                 options) — the same car, field, difficulty and start
;                 lights; the circuit's song from its top
;   EXIT TO MENU  back to the front end's EVENTS (where RESULTS' CONTINUE
;                 goes), the menu's song faded in
;
; Neither keeps anything of the attempt: the race writes the career nowhere
; (the prize, progress, best lap and battery write are all RESULTS', which
; only a finished race asks for), and its lap splits are dropped here.
;
; THE PANEL. In the front end a panel is BG2 (4bpp, fgt_screen fgsc_box) with
; the text on BG3 in front of it. The race has no BG layer to spare (BG2 is
; the sky's panorama, BG1 the Mode 7 floor's, BG3 the sky band's text only),
; and the glass tiles' top edge holds seven colours, more than a 2bpp text
; tile can. So the panel is SPRITES — 16x16 OBJ in OBJ palette 7, drawn from
; the front end's own glass tiles (fgt_ui_panels.bin, FGT_PANEL_GLASS_*) in
; the front end's own colours (the HOME screen palette's panel slot) — with
; the ordinary font's glyphs drawn into the tiles of its text rows.
;
;   tiles    the nine glass tiles as one 4x4 block (fgpm_glass: TL T T TR /
;            L C C R / L C C R / BL B B BR), whose 16x16 windows are the
;            pieces a panel is cut from: the top sprite row's (the top edge
;            and the interior under it). While the race is paused the start
;            lights' cell A of the HUD's dynamic strip is out of sight (the
;            PAUSE banner holds OAM 0..5), so the block borrows it. The
;            bottom two sprite rows (the three items, the bottom edge) are a
;            WORDED block of 4 x 16 tiles composed in work RAM (fgt_pm_buf)
;            on a grid half a cell left of the panel's (FGPM_TXT_X: the glass
;            under it shifted to match) and staged into the FX sheet's cells
;            (FGT_ROBJ_FX: the puffs are parked while paused). Both go
;            through fgt_cars' one-upload-a-VBlank stage as the panel opens
;            (fgpm_tiles: three VBlanks), and come back the same way as it
;            closes (fgpm_close: the FX sheet from the race's OBJ image in two,
;            then the lights' cell) before the race goes on
;   colours  OBJ palette 7 (CGRAM 240..255, claimed here; the splash's puff
;            uses 6..10 of it), loaded at the scene's enter from the HOME
;            palette, the words' inks — the font's white and gold fill and
;            highlight — in four slots nothing else uses; what CGRAM held
;            there is kept and written back at the scene's exit
;   sprites  OAM 28..51 (claimed here): three rows of eight 16x16 — the top
;            edge; RESUME and RESTART; EXIT and the bottom edge. The top row
;            is 15 cells across, its last sprite overlapping its neighbour
;            by a cell; the worded rows' eight abut, x 60..187, their outer
;            half cells clear. Sixteen slivers a line (with five far cars at
;            two each, 26 of the PPU's 34 on its floor rows); the panel
;            shares no line with the banner (see fgt_hud.asm)
;
; The sounds: the pause keys the whole driver off (fgt_snd.asm), which also
; stops it playing effects; the menu's first sound asks it to stop the race's
; effects and play effects again with the music still held (fgsn_menu).
FGPM_W     = 15                         ; cells across
FGPM_H     = 6                          ; cells down: three 16-line sprite rows
FGPM_X     = 64                         ; the panel: x 64..183, lines 40..87
FGPM_Y     = 40                         ; (where the start lights hang)
FGPM_EDGE  = 2                          ; the glass's frame at the sides and
                                        ; the bottom (6 lines at the top)
FGPM_TXT_X = -4                         ; (nt6v) the worded rows' grid on the
FGPM_TXT_Y = 16                         ; panel: the cursor's cell at x 4, the
                                        ; labels' at 12..107; the items on
                                        ; panel lines 16..39
FGPM_ITEMS = 3
FGPM_LEN   = 12                         ; an item's label, padded
FGPM_RESTART = 1                        ; US_PMACT
FGPM_EXIT    = 2
FGPM_TILE  = FGT_ROBJ_LIGHTS_A          ; the glass block: the lights' cell A
FGPM_BLK   = FGT_ROBJ_FX                ; the worded block: the FX sheet
FGPM_FXSRC = FGT_ROBJ_DYN_BYTES + (FGT_ROBJ_FX - FGT_ROBJ_FIX_TILE) * 32
                                        ; ...whose tiles' place in the race's
                                        ; OBJ image (fgth_arm's fixed part)
FGPM_ROWB  = 16 * 32                    ; one 16-tile row of either
FGPM_PAL   = (ES_C_FGT_PM_PAL - 128) / 16   ; its OBJ palette
FGPM_OAM   = HD_OAM + ES_O_FGT_PM_OAM * 4
FGPM_OAMHI = HD_OAM_HI + ES_O_FGT_PM_OAM / 4
FGPM_FXOAM = HD_OAM + ES_O_FGT_FX_OAM * 4   ; the FX's sprites (fgt_fx.asm)
FGPM_SPR   = 3 * 8                      ; three rows of eight
FGPM_GRID_CELLS = 12                    ; the strip's cells a grid pause restores
; the words' colours, in OBJ palette 7 slots neither the glass (0..3, 5..7,
; 14) nor the splash (6..10) uses: the font's 1 (fill), 2 (shadow), 3
; (highlight) of the white and gold sets. Its shadow IS the glass's 14
FGPM_INK_W1 = 12
FGPM_INK_W3 = 13
FGPM_INK_G1 = 4
FGPM_INK_G3 = 15
FGPM_INK_SH = 14
.assert ES_O_FGT_PM_OAM_SPRITES = FGPM_SPR && ES_O_FGT_PM_OAM .mod 4 = 0, error, "fgt_pause: the panel's OAM claim is not 24 sprites on a hi-table byte"
.assert ES_O_FGT_PM_OAM + FGPM_SPR <= ES_O_FGT_CAR_OAM, error, "fgt_pause: the panel's sprites are not in front of the cars' in OAM"
.assert ES_C_FGT_PM_PAL = 128 + 7 * 16 && ES_C_FGT_PM_PAL_WORDS = 16, error, "fgt_pause: the panel palette is not OBJ palette 7"
.assert FGPM_H * 8 = 3 * 16 && FGPM_W > 2 * 7 && FGPM_W <= 2 * 8, error, "fgt_pause: the panel is not three rows of eight 16x16 sprites"
.assert HD_PAUSE_Y + 16 = FGPM_Y, error, "fgt_pause: the PAUSE banner does not sit on the panel's top edge"
.assert FGPM_X + FGPM_TXT_X + 8 * 16 <= HD_MAP_COL * 8 && FGPM_X + FGPM_TXT_X >= 0, error, "fgt_pause: the worded rows reach the minimap or the picture's left edge"
; (nt6v) the words in the interior: the labels' cells as far from its left
; as from its right; the cursor's cell inside it; the items on the worded
; rows' first three tile rows (they start a sprite row down: the top row is
; the glass block's, which carries no words)
.assert (FGPM_TXT_X + 16) - FGPM_EDGE = (FGPM_W * 8 - FGPM_EDGE) - (FGPM_TXT_X + 16 + FGPM_LEN * 8), error, "fgt_pause: the labels are not centred across the interior"
.assert FGPM_TXT_X + 8 >= FGPM_EDGE && FGPM_TXT_X = -4, error, "fgt_pause: the cursor's cell is not in the interior, or the grid is not half a cell left (fgpm_compose shifts the glass by 4 pixels only)"
.assert FGPM_TXT_Y = 16 && FGPM_TXT_Y + FGPM_ITEMS * 8 <= FGPM_H * 8 - FGPM_EDGE, error, "fgt_pause: the items are not on the worded rows' first three tile rows"
.assert FGPM_BLK .mod 16 = 0 && FGPM_BLK + 4 * 16 = FGT_ROBJ_HUD14, error, "fgt_pause: the worded block is not the FX sheet's four rows"
.assert ES_O_FGT_FX_OAM_SPRITES = 4 && ES_O_FGT_FX_OAM + 4 <= ES_O_FGT_PM_OAM, error, "fgt_pause: fgpm_open parks four FX sprites"
.assert .loword(ES_FGT_PM_BUF_LONG) + 4 * FGPM_ROWB <= $10000, error, "fgt_pause: the worded block's buffer crosses a bank (the stage's source is one bank)"
.assert .loword(fgt_race_obj_bin) + FGPM_FXSRC + 4 * FGPM_ROWB <= $10000, error, "fgt_pause: the FX sheet's image crosses a bank"
.assert ES_R_FGT_FONT_SIZE = 96 * 16, error, "fgt_pause: the font is not 96 2bpp glyphs"
.assert FGPM_LEN + 3 = FGPM_W, error, "fgt_pause: a row is the edge, the cursor, the label and the edge"
.assert 3 * FGPM_ROWB <= 1536, error, "fgt_pause: an upload is larger than a car frame's (the stage's VBlank)"
.assert FGPM_TILE < 256 && (FGPM_TILE .mod 16) <= 12, error, "fgt_pause: the block does not fit the first name table's row"
.assert FGPM_TILE = FGT_ROBJ_DYN_TILE, error, "fgt_pause: the grid's restore copies the strip from its first cell"
.assert FGT_ROBJ_BANNER + 8 <= FGT_ROBJ_DYN_TILE + FGPM_GRID_CELLS, error, "fgt_pause: the grid's restore misses the PAUSE banner's tiles"
.assert (FGT_ROBJ_BADGE - FGT_ROBJ_DYN_TILE) .mod 16 >= FGPM_GRID_CELLS, error, "fgt_pause: the grid's restore reaches the badge's cell"

.pushseg
.segment "FARCODE"
fgpm_s_items:
    .byte "RESUME      "
    .byte "RESTART RACE"
    .byte "EXIT TO MENU"
.assert * - fgpm_s_items = FGPM_ITEMS * FGPM_LEN, error, "fgt_pause: the labels are not padded to FGPM_LEN"

; the glass block: the front end's own panel tiles, one row of the block
; (four tiles, 128 B) after another; then a clear tile (fgpm_compose's "no
; glass" past the panel's sides, in the worded rows' outer half cells)
.macro FGPM_GLASS t0, t1, t2, t3
    .incbin "fgt/fgt_ui_panels.bin", (t0) * 32, 32
    .incbin "fgt/fgt_ui_panels.bin", (t1) * 32, 32
    .incbin "fgt/fgt_ui_panels.bin", (t2) * 32, 32
    .incbin "fgt/fgt_ui_panels.bin", (t3) * 32, 32
.endmacro
fgpm_glass:
    FGPM_GLASS ::FGT_PANEL_GLASS_TL, ::FGT_PANEL_GLASS_T, ::FGT_PANEL_GLASS_T, ::FGT_PANEL_GLASS_TR
    FGPM_GLASS ::FGT_PANEL_GLASS_L, ::FGT_PANEL_GLASS_C, ::FGT_PANEL_GLASS_C, ::FGT_PANEL_GLASS_R
    FGPM_GLASS ::FGT_PANEL_GLASS_L, ::FGT_PANEL_GLASS_C, ::FGT_PANEL_GLASS_C, ::FGT_PANEL_GLASS_R
    FGPM_GLASS ::FGT_PANEL_GLASS_BL, ::FGT_PANEL_GLASS_B, ::FGT_PANEL_GLASS_B, ::FGT_PANEL_GLASS_BR
.assert * - fgpm_glass = 16 * 32, error, "fgt_pause: the glass block is not 4 x 4 tiles"
    .res 32, 0                          ; (piece 16: clear)
.assert ^(* - 1) = ^fgpm_glass, error, "fgt_pause: the glass pieces cross a bank (fgpm_compose reads them through DB)"
FGPM_P_L  = 4                           ; the pieces fgpm_compose shifts, by
FGPM_P_C  = 5                           ; their place in the block (x 32 B):
FGPM_P_R  = 7                           ; the side edges and the interior,
FGPM_P_BL = 12                          ; and the bottom row's
FGPM_P_B  = 13
FGPM_P_BR = 15
FGPM_P_NO = 16                          ; the clear tile

; the panel's sprites: the top row the glass block's top two rows (the top
; edge and the interior under it): across, the left edge, six of interior,
; and the right edge one cell back so the panel is FGPM_W wide. The two rows
; under it show the worded block (the FX sheet's cells while paused), eight
; sprites abutting on its grid, block tile (r, j) at panel x FGPM_TXT_X +
; 8 j, line FGPM_TXT_Y + 8 r. A sprite's first line is its OAM Y on the
; picture.
.macro FGPM_SPRITE SX, SY, TILE
        .byte SX
        .byte SY
        .byte (TILE) & 255
        .byte ((TILE) >> 8) | (FGPM_PAL << 1) | (3 << 4)  ; palette 7, priority 3
.endmacro
fgpm_oam:
.repeat 8, K
    FGPM_SPRITE (K < 7) * (FGPM_X + K * 16) + (K = 7) * (FGPM_X + (FGPM_W - 2) * 8), FGPM_Y, FGPM_TILE + (K > 0) + (K = 7)
.endrepeat
.repeat 2, R
    .repeat 8, K
        FGPM_SPRITE FGPM_X + FGPM_TXT_X + K * 16, FGPM_Y + FGPM_TXT_Y + R * 16, FGPM_BLK + R * 32 + K * 2
    .endrepeat
.endrepeat
.assert * - fgpm_oam = FGPM_SPR * 4, error, "fgt_pause: the sprite table is not 24 entries"

; the worded block, tile by tile (r = N / 16, j = N mod 16), four bytes: the
; glass under it, half a cell left of the panel's grid — the right half of
; the panel's cell j - 1 and the left half of its cell j (bytes 0, 1: their
; pieces; the clear tile past either side) — then its text cell (item * 16
; + 0 the cursor's, 1..12 the label's) or 255 (none: the outer cells, the
; bottom edge's row), and a pad byte
.macro FGPM_PIECE R, C
    .byte (((C) < 0) || ((C) >= FGPM_W)) * FGPM_P_NO + ((C) = 0) * ((R) < 3) * FGPM_P_L + ((C) = 0) * ((R) = 3) * FGPM_P_BL + (((C) >= 1) && ((C) <= FGPM_W - 2)) * ((R) < 3) * FGPM_P_C + (((C) >= 1) && ((C) <= FGPM_W - 2)) * ((R) = 3) * FGPM_P_B + ((C) = FGPM_W - 1) * ((R) < 3) * FGPM_P_R + ((C) = FGPM_W - 1) * ((R) = 3) * FGPM_P_BR
.endmacro
.macro FGPM_WORDED R, J
    .byte (((R) < 3) && ((J) >= 1) && ((J) <= FGPM_LEN + 1)) * ((R) * 16 + (J) - 1) + (1 - (((R) < 3) && ((J) >= 1) && ((J) <= FGPM_LEN + 1))) * 255
.endmacro
fgpm_map:
.repeat 64, N
    FGPM_PIECE {N / 16}, {N .mod 16 - 1}
    FGPM_PIECE {N / 16}, {N .mod 16}
    FGPM_WORDED {N / 16}, {N .mod 16}
    .byte 0
.endrepeat
.assert * - fgpm_map = 64 * 4, error, "fgt_pause: the block's map is not 64 entries of four bytes"

; --- fgpm_arm_far: a closed menu, and the panel's colours (scene enter) -----
; WIDTH-RISK: A8 windows for the CGRAM ports, each a balanced sep/rep.
; CONTRACT fgpm_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      US_PMCUR, US_PMACT, US_PMSND, US_PMSFX, US_PMTIL, US_PMCLS
;             nought; CGRAM 240..255 saved in US_PMCG, then the front end's
;             panel colours in them and the words' inks in 4, 12, 13, 15;
;             the panel's sprites parked
;   clobbers: A, X, N, Z, C
;   assumes:  forced blank and the NMI masked (CGRAM is read and written)
;   tail:     rtl (fgth_arm_far's tail, a jsl away from the scene's enter)
fgpm_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgpm_arm_far"
    stz a:US_PMCUR
    stz a:US_PMACT
    stz a:US_PMSND
    stz a:US_PMSFX
    stz a:US_PMTIL
    stz a:US_PMCLS
    sep #$20
    .a8
    lda #ES_C_FGT_PM_PAL
    sta a:$2121                         ; CGADD (resets the read latch too)
    ldx #0
:   lda a:$213B                         ; RDCGRAM: low byte, then high
    sta a:US_PMCG, x
    inx
    cpx #(ES_C_FGT_PM_PAL_WORDS * 2)
    bcc :-
    lda #ES_C_FGT_PM_PAL
    sta a:$2121
    ldx #0
:   lda f:fgt_ui_home_pal_bin + FGT_UI_PAL_PANEL * 2, x   ; the HOME screen's
    sta a:$2122                         ; panel slot: BG palette 1 there
    inx
    cpx #(ES_C_FGT_PM_PAL_WORDS * 2)
    bcc :-
    ; (nt6u) the words' inks: the font's fill and highlight of the white and
    ; gold sets into slots the glass leaves free (its shadow is the glass's 14)
.macro FGPM_INK slot, set, colour
    lda #(ES_C_FGT_PM_PAL + slot)
    sta a:$2121
    lda f:fgt_font_pal_bin + ((set) * 4 + (colour)) * 2
    sta a:$2122
    lda f:fgt_font_pal_bin + ((set) * 4 + (colour)) * 2 + 1
    sta a:$2122
.endmacro
    FGPM_INK FGPM_INK_W1, FGT_TEXT_WHITE, 1
    FGPM_INK FGPM_INK_W3, FGT_TEXT_WHITE, 3
    FGPM_INK FGPM_INK_G1, FGT_TEXT_GOLD, 1
    FGPM_INK FGPM_INK_G3, FGT_TEXT_GOLD, 3
    rep #$20
    .a16
    jsr fgpm_hide
    rtl

; --- fgpm_exit_far: CGRAM 240..255 as the scene found them (scene exit) -----
; WIDTH-RISK: one A8 window for the CGRAM port, a balanced sep/rep.
; CONTRACT fgpm_exit_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_PMCG (fgpm_arm_far)
;   out:      CGRAM 240..255 written back
;   clobbers: A, X, N, Z, C
;   assumes:  forced blank and the NMI masked (the scene manager's switch)
;   tail:     rtl
fgpm_exit_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgpm_exit_far"
    sep #$20
    .a8
    lda #ES_C_FGT_PM_PAL
    sta a:$2121
    ldx #0
:   lda a:US_PMCG, x
    sta a:$2122
    inx
    cpx #(ES_C_FGT_PM_PAL_WORDS * 2)
    bcc :-
    rep #$20
    .a16
    rtl

; --- fgpm_tick_far: the pad, while the race may be paused -------------------
; WIDTH-RISK: A16 I16 throughout; `bit #` tests the pad word in A16.
; CONTRACT fgpm_tick_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_PHASE 0 or 1 (fgtr_tick asks only then), US_SUB, the pad's
;             presses, US_PAUSE, US_PMCUR, US_PMTIL, US_PMCLS, UP_ROWS,
;             US_FISH (non-zero: the fade runs and START opens nothing)
;   out:      START opens the menu (US_PAUSE 1, EV_PAUSE, the FX parked, the
;             worded block composed; its uploads and then the panel's sprites
;             over the next frames: US_PMTIL) or leaves it (the panel parked,
;             the FX sheet and the lights' cell restored over three frames:
;             US_PMCLS; then US_PAUSE 0, EV_PAUSE); up /
;             down move the cursor; A chooses: RESUME leaves it, RESTART /
;             EXIT set US_PMACT (scenes/race.asm acts on it this frame) and
;             the hand-off (fgpm_leave); US_PMSFX the sound to play
;   clobbers: A, X, Y, N, Z, C, HD_T, HD_T1, HD_T2, HD_T3 (the HUD's scratch)
;   assumes:  called with jsl from fgtr_tick, once a race tick, BEFORE
;             fgth_stage and fgtc_tick: the upload stage is the menu's first;
;             a catch-up tick (FGT_SUB_CATCH) takes no press — the frame's
;             first did
;   tail:     rtl
fgpm_tick_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgpm_tick_far"
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne @out
    lda a:US_PMACT
    bne @out                            ; chosen: the fade is coming
    lda z:US_PAUSE
    bne @menu
    lda a:US_FISH                       ; a fish-out's or a reseeding rescue's
    bne @out                            ; fade (fgt_water.asm): START is not
                                        ; taken — the panel would stand dimmed,
                                        ; or on the black tick on nothing at all
    lda z:ES_INP_PRESS
    and #JOY_START
    beq @out
    ; ---- open: the race holds, the cursor on RESUME ------------------------
    lda #1
    sta z:US_PAUSE
    lda #EV_PAUSE
    tsb z:US_EV
    stz a:US_PMCUR
    stz a:US_PMSND                      ; (the pause holds the driver: fgt_snd)
    stz a:US_PMTIL
    stz a:US_PMCLS
    lda #HD_NONE                        ; the lights' cell A is the panel's
    sta z:HD_WANT + HD_C_LIGHTS         ; while paused: the HUD fetches nothing
                                        ; into it (fgth_stage)
    lda #HD_PARK                        ; the corner arrow down now, under the
    sta a:HD_OAM + 17 * 4               ; banner's place (fgth_arrow keeps it
                                        ; down; a dear frame does not call it)
    sta a:FGPM_FXOAM + 0 * 4            ; (nt6u) the puffs down too: their
    sta a:FGPM_FXOAM + 1 * 4            ; sheet holds the panel's words while
    sta a:FGPM_FXOAM + 2 * 4            ; paused (fgtx_tick draws them all
    sta a:FGPM_FXOAM + 3 * 4            ; again on the first tick after it)
    lda #0
    jsr fgpm_compose                    ; the whole worded block
    jsr fgpm_tiles
@out:
    .a16
    .i16
    rtl
@menu:
    .a16
    .i16
    lda a:US_PMCLS
    bne @resume                         ; a resume that waited for the stage
    jsr fgpm_tiles                      ; (the block, if it waited for it)
    lda z:ES_INP_PRESS
    bit #JOY_START
    bne @resume
    bit #JOY_DOWN
    bne @down
    bit #JOY_UP
    bne @up
    bit #JOY_A
    beq @out
    lda #(SFX::menu_select + 1)
    sta a:US_PMSFX
    lda a:US_PMCUR
    beq @resume
    cmp #FGPM_RESTART
    beq :+
    lda #FGPM_EXIT
:   .a16
    .i16
    sta a:US_PMACT
    jsr fgpm_leave
    rtl
@down:
    .a16
    .i16
    lda a:US_PMCUR
    inc a
    cmp #FGPM_ITEMS
    bcc @moved
    lda #0
    bra @moved
@up:
    .a16
    .i16
    lda a:US_PMCUR
    bne :+
    lda #FGPM_ITEMS
:   .a16
    .i16
    dec a
@moved:
    .a16
    .i16
    sta a:US_PMCUR
    lda #(SFX::menu_move + 1)
    sta a:US_PMSFX
    lda #0
    jsr fgpm_compose                    ; the block again (the list's rows
                                        ; are its first three)
    lda a:US_PMTIL
    cmp #3
    bcc :+                              ; (not all up yet: they go as staged)
    lda #2                              ; up: the list's rows staged again,
    sta a:US_PMTIL                      ; this frame if the stage is free
    jsr fgpm_tiles
:   .a16
    .i16
    rtl
@resume:
    .a16
    .i16
    jsr fgpm_close
    bcs :+
    rtl                                 ; (US_PMCLS: the next step, next frame)
:   .a16
    .i16
    stz a:US_PMCLS
    stz z:US_PAUSE                      ; (this tick runs: fgtr_tick goes on)
    lda #EV_PAUSE
    tsb z:US_EV
    stz a:US_PMSND                      ; (the unpause takes the driver back)
    jsr fgpm_clear
    rtl

; --- fgpm_tiles: the panel's uploads as it opens, one a frame (US_PMTIL) ---
; When the upload stage is free (it is, at the top of a tick, but on a frame
; that ran late): 0 -> the glass block into the lights' cell A; 1 -> the
; worded block's last row (the bottom edge) into the FX sheet's; 2 -> its
; three list rows, and the panel's sprites drawn, so they land in the same
; VBlank as the last of its tiles (a cursor move: back to 2).
; In/out A16 I16. Clobbers A, X.
fgpm_tiles:
    .a16
    .i16
    lda a:US_PMTIL
    cmp #3
    bcs @out
    lda z:UP_ROWS
    bne @out
    lda #FGPM_ROWB
    sta z:UP_ROWB                       ; (the worded block's rows)
    sta z:UP_STEP
    lda #(^ES_FGT_PM_BUF_LONG)
    sta z:UP_BANK
    lda a:US_PMTIL
    beq @glass
    cmp #1
    bne @list
    lda #(.loword(ES_FGT_PM_BUF_LONG) + FGPM_ITEMS * FGPM_ROWB)
    sta z:UP_SRC
    lda #(ES_V_FGT_OBJ_CHR + (FGPM_BLK + FGPM_ITEMS * 16) * 16)
    sta z:UP_VADDR
    lda #1
    sta z:UP_ROWS
    lda #2
    sta a:US_PMTIL
    rts
@list:
    .a16
    .i16
    lda #.loword(ES_FGT_PM_BUF_LONG)
    sta z:UP_SRC
    lda #(ES_V_FGT_OBJ_CHR + FGPM_BLK * 16)
    sta z:UP_VADDR
    lda #3
    sta z:UP_ROWS
    sta a:US_PMTIL
    ldx #(FGPM_SPR * 4 - 2)
:   lda f:fgpm_oam, x
    sta a:FGPM_OAM, x
    dex
    dex
    bpl :-
    stz a:FGPM_OAMHI + 0                ; small, x bit 8 clear: six bytes of
    stz a:FGPM_OAMHI + 2                ; the hi table, four sprites a byte
    stz a:FGPM_OAMHI + 4
@out:
    .a16
    .i16
    rts
@glass:
    .a16
    .i16
    ; FAR-LINT: ok — a DMA source address, read by the stage with the bank
    ; byte beside it (UP_BANK = ^fgpm_glass), never through DB
    lda #.loword(fgpm_glass)
    sta z:UP_SRC
    lda #(^fgpm_glass)
    sta z:UP_BANK
    lda #(ES_V_FGT_OBJ_CHR + FGPM_TILE * 16)
    sta z:UP_VADDR
    lda #(4 * 32)
    sta z:UP_ROWB
    sta z:UP_STEP                       ; (the block's rows are contiguous)
    lda #4
    sta z:UP_ROWS
    lda #1
    sta a:US_PMTIL
    rts

; --- fgpm_close: the panel's uploads as it closes, one a frame (US_PMCLS) ---
; When the upload stage is free: 1 -> the panel's sprites parked and the FX
; sheet's first three rows back from the race's OBJ image (fgth_arm's fixed
; part), in the same VBlank; 2 -> its last row; 3 -> the lights' cell
; (fgpm_restore). The FX sheet only if the worded block went into it.
; Out: C set = done, the race may go on; C clear = a step to come (or the
; stage was taken). In/out A16 I16. Clobbers A, X.
fgpm_close:
    .a16
    .i16
    lda a:US_PMCLS
    bne :+
    lda #1
    sta a:US_PMCLS
:   .a16
    .i16
    lda z:UP_ROWS
    bne @wait
    lda a:US_PMCLS
    cmp #3
    bcs @lights
    lda #FGPM_ROWB
    sta z:UP_ROWB
    sta z:UP_STEP
    lda #(^fgt_race_obj_bin)
    sta z:UP_BANK
    lda a:US_PMCLS
    cmp #2
    beq @last
    jsr fgpm_hide                       ; step 1: the panel gone...
    lda #3
    sta a:US_PMCLS
    lda a:US_PMTIL
    cmp #2
    bcc @lights                         ; (the FX sheet never touched)
    lda #(.loword(fgt_race_obj_bin) + FGPM_FXSRC)
    sta z:UP_SRC                        ; ...and the sheet's first rows back
    lda #(ES_V_FGT_OBJ_CHR + FGPM_BLK * 16)
    sta z:UP_VADDR
    lda #3
    sta z:UP_ROWS
    lda #2
    sta a:US_PMCLS
@wait:
    .a16
    .i16
    clc
    rts
@last:
    .a16
    .i16
    lda #(.loword(fgt_race_obj_bin) + FGPM_FXSRC + 3 * FGPM_ROWB)
    sta z:UP_SRC
    lda #(ES_V_FGT_OBJ_CHR + (FGPM_BLK + 3 * 16) * 16)
    sta z:UP_VADDR
    lda #1
    sta z:UP_ROWS
    lda #3
    sta a:US_PMCLS
    clc
    rts
@lights:
    .a16
    .i16
    jmp fgpm_restore                    ; (C as it says)

; --- fgpm_restore: the lights' cell as it was, on the way out ---------------
; On the GRID the strip's first twelve cells go back to the image fgth_arm
; uploaded (fgt_race_obj_bin: cell A's lights off, cell B's reds, the
; banner's tiles blank) and the HUD is told its lights and banner cells hold
; nothing and that no banner is wanted: the PAUSE banner, which shares cell
; B's top rows, no longer leaves its letters on the red lights (it did: the
; HUD's want stayed PAUSE on the grid), and a green fetched in the countdown's
; last second (out of sight there: every gantry is red) is fetched again. RACING,
; cell A goes back to the green it held since the grid. One upload, through
; the stage, in the VBlank that takes the panel's sprites away.
; Out: C set = staged; C clear = the stage was taken (nothing changed).
; In/out A16 I16. Clobbers A.
fgpm_restore:
    .a16
    .i16
    lda z:UP_ROWS
    beq :+
    clc
    rts
:   .a16
    .i16
    lda z:US_PHASE
    bne @race
    lda #.loword(fgt_race_obj_bin)
    sta z:UP_SRC
    lda #(^fgt_race_obj_bin)
    sta z:UP_BANK
    lda #(ES_V_FGT_OBJ_CHR + FGT_ROBJ_DYN_TILE * 16)
    sta z:UP_VADDR
    lda #(FGPM_GRID_CELLS * 32)
    sta z:UP_ROWB
    lda #(16 * 32)                      ; the strip image is 16 tiles wide
    sta z:UP_STEP
    lda #4
    sta z:UP_ROWS
    lda #HD_NONE
    sta z:HD_HAVE + HD_C_LIGHTS
    sta z:HD_HAVE + HD_C_BANNER
    sta z:HD_WANT + HD_C_BANNER         ; (the grid asks for no banner: the
    sec                                 ; PAUSE one must not be fetched again)
    rts
@race:
    .a16
    .i16
    lda #HD_P_GREEN                     ; what the cell held: the lights'
    sta z:HD_WANT + HD_C_LIGHTS         ; first second was green
    lda a:US_PMTIL
    beq @done                           ; (the block never went in)
    lda #HD_P_GREEN
    sta z:HD_HAVE + HD_C_LIGHTS
    lda #(.loword(fgt_hud_obj_bin) + FGT_HUD_LIGHTS_GREEN * 32)
    sta z:UP_SRC
    lda #(^fgt_hud_obj_bin)
    sta z:UP_BANK
    lda #(ES_V_FGT_OBJ_CHR + FGPM_TILE * 16)
    sta z:UP_VADDR
    lda #(4 * 32)
    sta z:UP_ROWB
    lda #(16 * 32)                      ; the HUD sheet is 16 tiles wide
    sta z:UP_STEP
    lda #4
    sta z:UP_ROWS
@done:
    .a16
    .i16
    sec
    rts

; --- fgpm_leave: RESTART RACE / EXIT TO MENU chosen --------------------------
; What the scene's act needs, and nothing of the attempt kept: no engine or
; rivals' voice asked for while the screen fades (the song load that follows
; resets the driver), the lap splits dropped, and the song to come — the
; circuit's again from its top (a restart; the same id, so it must be loaded,
; not "loaded if changed"), or the menu's (an exit, to EVENTS). The music
; fades out as the screen does and the waiting song loads in the fade's
; frames (main.asm fgt_music_tick), as on the way from the menu to a race.
; The panel stays up through the fade; the scene's exit parks every sprite
; and its enter uploads the lights' cell afresh (fgth_arm_far).
; In/out A16 I16. Clobbers A, X.
fgpm_leave:
    .a16
    .i16
    sep #$20
    .a8
    lda #0
    sta a:US_ENG_MODE
    sta a:US_RIV_MODE
    sta f:US_LAPN_LONG
    lda a:US_PMACT
    cmp #FGPM_RESTART
    bne @exit
    rep #$20
    .a16
    lda f:US_TRACK_LONG
    and #255                            ; (a byte: its neighbour is masked off)
    tax
    sep #$20
    .a8
    lda a:::fgt_track_song, x           ; (bank 0, DB 0)
    bra @song
@exit:
    .a8
    .i16
    lda #FGT_PAGE_EVENTS
    sta f:US_PAGE_LONG
    lda #Song::garage
@song:
    .a8
    .i16
    inc a                               ; US_SONG_NEXT holds the id + 1
    sta f:US_SONG_NEXT_LONG
    rep #$20
    .a16
    rts

; --- fgpm_compose: the worded block in US_PMBUF, from tile A on ------------
; The panel crosses the sky band's seam, under which BG3 is not drawn, so
; its words are drawn INTO its tiles: each of the block's 64 tiles is the
; glass under it (fgpm_map: nt6v, half a cell left of the panel's grid, so
; each byte of its planes is the right nibble of the panel's piece j - 1
; and the left nibble of its piece j — four pixels of each, the clear tile
; past the sides), and on a text cell the font's glyph over it — the
; cursor's '>' and its row in the gold set, the others in white, each in
; its own slots of OBJ palette 7 (fgpm_arm_far). Per 8-pixel row, the
; glyph's planes p0 p1 (1 fill, 2 shadow, 3 highlight) and its mask m =
; p0 | p1 over the glass's planes g0..g3:
;   g0 = g0 & ~m | p0 & p1               white: fill 12, highlight 13,
;   g1 = g1 & ~m | p1 & (~p0 | gold)     gold:  fill 4,  highlight 15,
;   g2 = g2 | m                          both:  shadow 14 (the glass's own)
;   g3 = g3 & ~m | m & (p1 | ~gold)
; A = the first tile (0: the whole block, as the panel opens and on a move).
; In/out A16 I16. Clobbers A, X, Y, HD_T, HD_T1, HD_T2, HD_T3: HD_T3 the
; tile; while the glass goes in, HD_T1 and HD_T its pieces' addresses (bank
; ^fgpm_glass, read through DB) and HD_T2 a byte; then HD_T the glyph's
; planes (low p0, high p1), HD_T1..HD_T1+2 a long pointer to the glyph,
; HD_T2+1 the gold mask.
; WIDTH-RISK: the glass bytes and the plane rows are A8 (a sep/rep pair round
; each); in the glass's window phb + pha (A8: 1 byte) + plb then plb is a
; balanced DB swap; the plane rows' pha / pla pairs are A8 bytes inside
; their window, the A16 pha / pla of the text cell outside both — each pair
; in one width.
fgpm_compose:
    .a16
    .i16
    sta z:HD_T3
@tile:
    .a16
    .i16
    lda z:HD_T3
    asl
    asl
    tax
    lda f:fgpm_map + 2, x               ; the text cell (255: none)
    pha                                 ; (A16: a word)
    lda f:fgpm_map, x                   ; low: the left piece; high: the right
    pha
    and #255
    asl
    asl
    asl
    asl
    asl
    clc
    ; FAR-LINT: ok — a piece's address in fgpm_glass's bank, read with
    ; (dp),y while DB = ^fgpm_glass (set just below, restored after)
    adc #.loword(fgpm_glass)
    sta z:HD_T1
    pla
    xba
    and #255
    asl
    asl
    asl
    asl
    asl
    clc
    ; FAR-LINT: ok — as above: the right piece, read through DB
    adc #.loword(fgpm_glass)
    sta z:HD_T
    jsr fgpm_dest
    ldy #0
    sep #$20
    .a8
    phb
    lda #(^fgpm_glass)
    pha
    plb                                 ; (DB: the pieces' bank)
@gbyte:
    .a8
    .i16
    lda (HD_T1), y                      ; the left piece's right four pixels
    asl
    asl
    asl
    asl
    sta z:HD_T2
    lda (HD_T), y                       ; ...the right piece's left four
    lsr
    lsr
    lsr
    lsr
    ora z:HD_T2
    sta f:ES_FGT_PM_BUF_LONG, x
    inx
    iny
    cpy #32
    bcc @gbyte
    plb                                 ; (DB as it was)
    rep #$20
    .a16
    pla
    and #255
    cmp #255
    bne :+
    jmp @next                           ; (no text)
:   .a16
    .i16
    sta z:HD_T                          ; the text cell: item * 16 + cell
    and #15
    bne @label
    lda z:HD_T                          ; the cursor's cell: '>' on its row
    jsr fgpm_gold
    bne :+
    jmp @next                           ; (not the cursor's row: a space)
:   .a16
    .i16
    lda #('>' - ' ')
    bra @glyph
@label:
    .a16
    .i16
    lda z:HD_T                          ; the label's character: item * 12
    lsr                                 ; + cell - 1
    lsr
    lsr
    lsr
    sta z:HD_T1
    asl
    clc
    adc z:HD_T1
    asl
    asl
    sta z:HD_T1
    lda z:HD_T
    and #15
    dec a
    clc
    adc z:HD_T1
    tax
    lda f:fgpm_s_items, x
    and #255
    sec
    sbc #' '
    bne @glyph
    jmp @next                           ; (a space: the glass as it is)
@glyph:
    .a16
    .i16
    asl                                 ; the glyph: 16 bytes
    asl
    asl
    asl
    clc
    adc #.loword(fgt_font_bin)
    sta z:HD_T1
    lda z:HD_T
    jsr fgpm_gold
    beq :+
    lda #$FF00                          ; the gold mask, in HD_T2's high byte
:   .a16
    .i16
    ora #(^fgt_font_bin)
    sta z:HD_T2
    jsr fgpm_dest
    ldy #0
    sep #$20
    .a8
@row:
    .a8
    .i16
    lda [HD_T1], y                      ; p0
    sta z:HD_T
    iny
    lda [HD_T1], y                      ; p1
    sta z:HD_T + 1
    iny
    ; g0
    lda z:HD_T
    and z:HD_T + 1
    pha                                 ; p0 & p1
    lda z:HD_T
    ora z:HD_T + 1
    eor #$FF                            ; ~m
    and f:ES_FGT_PM_BUF_LONG, x
    ora 1, s
    sta f:ES_FGT_PM_BUF_LONG, x
    pla
    ; g1
    lda z:HD_T
    eor #$FF
    ora z:HD_T2 + 1
    and z:HD_T + 1
    pha                                 ; p1 & (~p0 | gold)
    lda z:HD_T
    ora z:HD_T + 1
    eor #$FF
    and f:ES_FGT_PM_BUF_LONG + 1, x
    ora 1, s
    sta f:ES_FGT_PM_BUF_LONG + 1, x
    pla
    ; g2
    lda z:HD_T
    ora z:HD_T + 1
    ora f:ES_FGT_PM_BUF_LONG + 16, x
    sta f:ES_FGT_PM_BUF_LONG + 16, x
    ; g3
    lda z:HD_T2 + 1
    eor #$FF
    ora z:HD_T + 1
    pha
    lda z:HD_T
    ora z:HD_T + 1
    and 1, s
    sta 1, s                            ; m & (p1 | ~gold)
    lda z:HD_T
    ora z:HD_T + 1
    eor #$FF
    and f:ES_FGT_PM_BUF_LONG + 17, x
    ora 1, s
    sta f:ES_FGT_PM_BUF_LONG + 17, x
    pla
    inx
    inx
    cpy #16
    bcc @row
    rep #$20
    .a16
@next:
    .a16
    .i16
    inc z:HD_T3
    lda z:HD_T3
    cmp #64
    bcs :+
    jmp @tile
:   .a16
    .i16
    rts

; fgpm_dest: X = the tile HD_T3's first byte in US_PMBUF. A16 I16; clobbers A.
fgpm_dest:
    .a16
    .i16
    lda z:HD_T3
    asl
    asl
    asl
    asl
    asl
    tax
    rts

; fgpm_gold: Z clear = the text cell A (item * 16 + cell) is on the cursor's
; row. A16 I16; clobbers A.
fgpm_gold:
    .a16
    .i16
    lsr
    lsr
    lsr
    lsr
    cmp a:US_PMCUR
    beq :+
    lda #0                              ; (Z set: not the cursor's)
    rts
:   .a16
    .i16
    lda #1                              ; (Z clear)
    rts

; --- fgpm_clear: the panel's sprites parked (nt6u: the panel draws nothing
; on the text layer now). In/out A16 I16. Clobbers A, X.
fgpm_clear:
    .a16
    .i16
    ; fall through
; --- fgpm_hide: the panel's sprites parked. In/out A16 I16. Clobbers A, X. --
fgpm_hide:
    .a16
    .i16
    ldx #((FGPM_SPR - 1) * 4)
:   lda #HD_PARK
    sta a:FGPM_OAM, x
    dex
    dex
    dex
    dex
    bpl :-
    rts
.popseg
