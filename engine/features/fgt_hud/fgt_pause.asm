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
;   row  5        the panel's top edge
;   row  6         >RESUME
;   row  7          RESTART RACE
;   row  8          EXIT TO MENU
;   row  9        (the panel's interior, as the front end's list leaves room
;                 under its last item)
;   row 10        the panel's bottom edge. Under camera d (the sky band is
;                 lines 0..71) rows 9 and 10 are over the far floor, so the
;                 panel's sprites are IN FRONT of the cars' in OAM (OAM 28..51,
;                 the cars 52..87): no car is drawn over it. The menu's text
;                 rows 6..8 end on line 71, the last line BG3 is drawn on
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
; the text on BG3 in front of it. The race's sky band has no BG layer to
; spare (BG2 is the scrolling panorama, BG1 the Mode 7 floor's), and the glass
; tiles' top edge holds seven colours, more than a 2bpp text tile can. So the
; panel is SPRITES — 16x16 OBJ in OBJ palette 7, drawn from the front end's
; own glass tiles (fgt_ui_panels.bin, FGT_PANEL_GLASS_*) in the front end's
; own colours (the HOME screen palette's panel slot) — and the menu's text
; is the ordinary font on the BG3 surface, in front of every sprite, exactly
; as the front end lays text over its panels.
;
;   tiles    the nine glass tiles as one 4x4 block (fgpm_glass: TL T T TR /
;            L C C R / L C C R / BL B B BR), whose 16x16 windows are the nine
;            pieces a panel is cut from. While the race is paused the start
;            lights' cell A of the HUD's dynamic strip is out of sight (the
;            PAUSE banner holds OAM 0..5), so the block borrows it: staged
;            through fgt_cars' one-upload-a-VBlank stage as the panel opens,
;            and the cell restored the same way as it closes (fgpm_restore).
;   colours  OBJ palette 7 (CGRAM 240..255, claimed here and used by nothing
;            else in the race), loaded at the scene's enter from the HOME
;            palette; what CGRAM held there is kept and written back at the
;            scene's exit
;   sprites  OAM 28..51 (claimed here): three rows of eight 16x16 — the top
;            edge and RESUME, RESTART and EXIT, the spare row and the bottom
;            edge — 15 cells across, the last sprite overlapping its
;            neighbour by a cell of interior. Sixteen slivers a line (with
;            five far cars at two each, 26 of the PPU's 34 on its floor rows); the
;            panel shares no line with the banner (see fgt_hud.asm)
;
; The sounds: the pause keys the whole driver off (fgt_snd.asm), which also
; stops it playing effects; the menu's first sound asks it to stop the race's
; effects and play effects again with the music still held (fgsn_menu).
FGPM_ROW   = 5                          ; the panel's top edge, a text row
FGPM_COL   = 8                          ; ...and its left edge, a column
FGPM_W     = 15                         ; cells across
FGPM_H     = 6                          ; cells down: three 16-line sprite rows
FGPM_ITEMS = 3
FGPM_LEN   = 12                         ; an item's label, padded
FGPM_CUR   = '>' - 32                   ; the cursor's glyph
FGPM_GOLD  = (FGT_TEXT_GOLD << 10) | ::FGTT_PRIO
FGPM_WHITE = (FGT_TEXT_WHITE << 10) | ::FGTT_PRIO
FGPM_RESTART = 1                        ; US_PMACT
FGPM_EXIT    = 2
FGPM_TILE  = FGT_ROBJ_LIGHTS_A          ; the block's first tile: the lights' cell A
FGPM_PAL   = (ES_C_FGT_PM_PAL - 128) / 16   ; its OBJ palette
FGPM_OAM   = HD_OAM + ES_O_FGT_PM_OAM * 4
FGPM_OAMHI = HD_OAM_HI + ES_O_FGT_PM_OAM / 4
FGPM_SPR   = 3 * 8                      ; three rows of eight
FGPM_GRID_CELLS = 12                    ; the strip's cells a grid pause restores
.assert ES_O_FGT_PM_OAM_SPRITES = FGPM_SPR && ES_O_FGT_PM_OAM .mod 4 = 0, error, "fgt_pause: the panel's OAM claim is not 24 sprites on a hi-table byte"
.assert ES_O_FGT_PM_OAM + FGPM_SPR <= ES_O_FGT_CAR_OAM, error, "fgt_pause: the panel's sprites are not in front of the cars' in OAM"
.assert ES_C_FGT_PM_PAL = 128 + 7 * 16 && ES_C_FGT_PM_PAL_WORDS = 16, error, "fgt_pause: the panel palette is not OBJ palette 7"
.assert FGPM_H * 8 = 3 * 16 && FGPM_W > 2 * 7 && FGPM_W <= 2 * 8, error, "fgt_pause: the panel is not three rows of eight 16x16 sprites"
.assert (FGPM_ROW + 1 + FGPM_ITEMS) * 8 <= FGT_SEAM, error, "fgt_pause: the menu's text rows are not in the sky band (BG3 is not drawn below the seam)"
.assert FGPM_COL + FGPM_W <= HD_MAP_COL, error, "fgt_pause: the panel is under the minimap"
.assert HD_PAUSE_Y + 16 = FGPM_ROW * 8, error, "fgt_pause: the PAUSE banner does not sit on the panel's top edge"
.assert FGPM_LEN + 3 = FGPM_W, error, "fgt_pause: a row is the edge, the cursor, the label and the edge"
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
; (four tiles, 128 B) after another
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

; the panel's sprites: row R of the panel is the block's window row R (the
; top edge, the interior, the bottom edge); across, the left edge, six of
; interior, and the right edge one cell back so the panel is FGPM_W wide.
; (A sprite's first line is its OAM Y on the picture, as a BG3 text row r's
; is 8 r: BG3VOFS is -1 — fgt_text_bg.)
fgpm_oam:
.repeat 3, R
    .repeat 8, K
        .byte (K < 7) * (FGPM_COL * 8 + K * 16) + (K = 7) * (FGPM_COL + FGPM_W - 2) * 8
        .byte (FGPM_ROW + R * 2) * 8
        .byte FGPM_TILE + R * 16 + (K > 0) + (K = 7)
        .byte (FGPM_PAL << 1) | (3 << 4)          ; palette 7, priority 3
    .endrepeat
.endrepeat

; --- fgpm_arm_far: a closed menu, and the panel's colours (scene enter) -----
; WIDTH-RISK: A8 windows for the CGRAM ports, each a balanced sep/rep.
; CONTRACT fgpm_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      US_PMCUR, US_PMACT, US_PMSND, US_PMSFX, US_PMTIL, US_PMCLS
;             nought; CGRAM 240..255 saved in US_PMCG, then the front end's
;             panel colours in them; the panel's sprites parked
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
;   out:      START opens the menu (US_PAUSE 1, EV_PAUSE, the text drawn,
;             the glass block staged and the panel's sprites shown — a frame
;             late if the upload stage was taken) or leaves it (the lights'
;             cell restored, then US_PAUSE 0, EV_PAUSE, the text and sprites
;             cleared — a frame late if the stage was taken: US_PMCLS); up /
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
    jsr fgpm_draw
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
    jsr fgpm_draw
    rtl
@resume:
    .a16
    .i16
    jsr fgpm_restore
    bcs :+
    lda #1                              ; the stage is taken: next frame
    sta a:US_PMCLS
    rtl
:   .a16
    .i16
    stz a:US_PMCLS
    stz z:US_PAUSE                      ; (this tick runs: fgtr_tick goes on)
    lda #EV_PAUSE
    tsb z:US_EV
    stz a:US_PMSND                      ; (the unpause takes the driver back)
    jsr fgpm_clear
    rtl

; --- fgpm_tiles: the glass block into the lights' cell A, and the panel up --
; Once a pause: when the upload stage is free (it is, at the top of a tick,
; but on a frame that ran late), the block is staged and the sprites drawn,
; so both land in the same VBlank. In/out A16 I16. Clobbers A, X.
fgpm_tiles:
    .a16
    .i16
    lda a:US_PMTIL
    bne @out
    lda z:UP_ROWS
    bne @out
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

; --- fgpm_draw: the list, the cursor's item in gold --------------------------
; The text rows only: the panel's edges and its spare row are the sprites'.
; In/out A16 I16. Clobbers A, X, Y, HD_T, HD_T1, HD_T2, HD_T3.
fgpm_draw:
    .a16
    .i16
    stz z:HD_T1                         ; the item
    ldy #0                              ; its label's first byte
@item:
    .a16
    .i16
    lda #FGPM_WHITE
    sta z:HD_T2                         ; the cursor's cell: a space
    ldx z:HD_T1
    cpx a:US_PMCUR
    bne :+
    lda #(FGPM_CUR | FGPM_GOLD)
    sta z:HD_T2
    lda #FGPM_GOLD
:   .a16
    .i16
    sta z:HD_T                          ; the row's colours
    tya
    clc
    adc #FGPM_LEN
    sta z:HD_T3                         ; the label's end
    lda z:HD_T1
    clc
    adc #(FGPM_ROW + 1)
    xba
    lsr
    lsr                                 ; row * 64: its first cell's byte
    clc
    adc #((FGPM_COL + 1) * 2)
    tax
    lda z:HD_T2
    sta f:ES_FGT_TXT_BUF_LONG, x        ; the cursor, or a space
    inx
    inx
@ch:
    .a16
    .i16
    phx
    tyx
    lda f:fgpm_s_items, x
    plx
    and #255
    sec
    sbc #' '                            ; the glyph: its ASCII code - 32 (a
    ora z:HD_T                          ; space is tile 0, clear)
    sta f:ES_FGT_TXT_BUF_LONG, x
    inx
    inx
    iny
    cpy z:HD_T3
    bcc @ch
    inc z:HD_T1
    lda z:HD_T1
    cmp #FGPM_ITEMS
    bcc @item
    bra fgpm_touch

; --- fgpm_clear: the list's cells blank again, the panel's sprites parked ----
; (the HUD draws nothing in these cells). In/out A16 I16. Clobbers A, X, Y.
fgpm_clear:
    .a16
    .i16
    jsr fgpm_hide
    ldx #(((FGPM_ROW + 1) * 32 + FGPM_COL + 1) * 2)
@row:
    .a16
    .i16
    ldy #(FGPM_LEN + 1)
    lda #::FGTT_PRIO                    ; a space, as fgtt_clear left it
:   sta f:ES_FGT_TXT_BUF_LONG, x
    inx
    inx
    dey
    bne :-
    txa
    clc
    adc #((32 - FGPM_LEN - 1) * 2)
    tax
    cpx #(((FGPM_ROW + 1 + FGPM_ITEMS) * 32 + FGPM_COL + 1) * 2)
    bcc @row
    ; fall through
; --- fgpm_touch: the list's rows marked for the VBlank upload ----------------
; fgt_text's own protocol (fgtt_touch_row): a row's flag set once, and the
; count of rows pending raised with it. In/out A16 I16. Clobbers A, X.
; WIDTH-RISK: the flags are bytes — one A8 window, a balanced sep/rep.
fgpm_touch:
    .a16
    .i16
    ldx #(FGPM_ROW + 1)
    sep #$20
    .a8
@flag:
    .a8
    .i16
    lda f:ES_FGT_TXT_DIRTY_LONG, x
    bne :+
    lda #1
    sta f:ES_FGT_TXT_DIRTY_LONG, x
    rep #$20
    .a16
    inc z:::FGTT_PEND
    sep #$20
    .a8
:   .a8
    .i16
    inx
    cpx #(FGPM_ROW + 1 + FGPM_ITEMS)
    bcc @flag
    rep #$20
    .a16
    rts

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
