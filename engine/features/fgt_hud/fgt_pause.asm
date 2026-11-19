; =============================================================================
; fgt_pause.asm — SUPERFORGE GT: the pause menu
; =============================================================================
; Scene-scoped (included inside the race scope, after fgt_hud.asm). START
; pauses the race — on the grid or racing, never after the flag — and a small
; panel opens under the PAUSE banner, in the front end's colours (the list in
; white, the item under the cursor in gold behind a '>'):
;
;   row  8   (the panel's top: the banner's tab sits on it)
;   row  9    >RESUME
;   row 10     RESTART RACE
;   row 11     EXIT TO MENU      (the last text row of the sky band)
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
; The panel's glyphs are the font's capitals on a solid dark ground (the
; text palettes' colour 2, the same dark in all four): fgpm_arm_far makes them
; from the font into the slots of the lower-case letters, which nothing in the
; race draws, so a cell of the panel is one tile and the floor of the sky
; band does not show through a letter. Capital L's backed glyph is tile L
; (the ASCII code of 'l' minus 32), the backed space is '{', the backed
; cursor '|'.
;
; The sounds: the pause keys the whole driver off (fgt_snd.asm), which also
; stops it playing effects; the menu's first sound asks it to stop the race's
; effects and play effects again with the music still held (fgsn_menu).
FGPM_ROW   = 8                          ; the panel's first text row
FGPM_COL   = 8                          ; ...and column
FGPM_W     = 15                         ; cells across
FGPM_ITEMS = 3
FGPM_LEN   = 12                         ; an item's label, padded
FGPM_SOLID = '{' - 32                   ; the backed space's tile
FGPM_CUR   = '|' - 32                   ; the backed '>'
FGPM_LOWER = 'a' - 32                   ; the first backed letter's tile
FGPM_GOLD  = (FGT_TEXT_GOLD << 10) | ::FGTT_PRIO
FGPM_WHITE = (FGT_TEXT_WHITE << 10) | ::FGTT_PRIO
FGPM_RESTART = 1                        ; US_PMACT
FGPM_EXIT    = 2
.assert (FGPM_ROW + 1 + FGPM_ITEMS) * 8 <= FGT_SEAM, error, "fgt_pause: the panel runs into the Mode 7 floor (BG3 is not drawn there)"
.assert FGPM_COL + FGPM_W <= HD_MAP_COL && FGPM_ROW > (HD_BANNER_Y + 8) / 8, error, "fgt_pause: the panel is under the minimap or over the banner's text"
.assert FGPM_LEN + 3 = FGPM_W, error, "fgt_pause: a row is a margin, the cursor, the label and a margin"
.assert FGPM_SOLID = 91 && FGPM_CUR = 92 && FGPM_LOWER = 65, error, "fgt_pause: the backed glyphs are not the slots fgpm_arm_far fills"
.assert ES_V_FGT_TXT_CHR_WORDS >= (FGPM_CUR + 1) * 8, error, "fgt_pause: the backed glyphs are outside the text CHR"

.pushseg
.segment "FARCODE"
fgpm_s_items:
    .byte "RESUME      "
    .byte "RESTART RACE"
    .byte "EXIT TO MENU"
.assert * - fgpm_s_items = FGPM_ITEMS * FGPM_LEN, error, "fgt_pause: the labels are not padded to FGPM_LEN"

; --- fgpm_arm_far: the backed glyphs, and a closed menu (scene enter) --------
; Tiles 'a'..'z' get the capitals A..Z, '{' the space and '|' the '>', each
; with every clear pixel made colour 2: in a 2bpp row word (plane 0 low,
; plane 1 high) the clear pixels are NOT(p0 OR p1), and colour 2 is plane 1
; alone, so the row becomes w OR (NOT(p0 OR p1) << 8).
; CONTRACT fgpm_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      28 backed glyphs in the race's text CHR; US_PMCUR, US_PMACT,
;             US_PMSND, US_PMSFX nought
;   clobbers: A, X, Y, N, Z, C, HD_T
;   assumes:  forced blank and the NMI masked (VMAIN +1 word after the high
;             byte, as fgth_arm_far left it); fgtb_arm has uploaded the font
;   tail:     rtl (fgth_arm_far's tail, a jsl away from the scene's enter)
fgpm_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgpm_arm_far"
    stz a:US_PMCUR
    stz a:US_PMACT
    stz a:US_PMSND
    stz a:US_PMSFX
    lda #(ES_V_FGT_TXT_CHR + FGPM_LOWER * 8)
    sta a:$2116                         ; VMADD: tile 'a'
    ldx #(('A' - 32) * 16)              ; the capitals, one run
    ldy #(26 * 8)
    jsr fgpm_back
    ldx #0                              ; the space
    ldy #8
    jsr fgpm_back
    ldx #(('>' - 32) * 16)
    ldy #8
    jsr fgpm_back
    rtl

; fgpm_back: Y row words of the font from byte X, backed, to VMDATA. In/out
; A16 I16. Clobbers A, X, Y, HD_T.
fgpm_back:
    .a16
    .i16
    lda f:fgt_font_bin, x
    sta z:HD_T
    xba
    ora z:HD_T                          ; low byte: p0 OR p1
    eor #$FFFF
    and #$00FF                          ; the clear pixels
    xba                                 ; ...into plane 1
    ora z:HD_T
    sta a:$2118                         ; VMDATAL / VMDATAH
    inx
    inx
    dey
    bne fgpm_back
    rts

; --- fgpm_tick_far: the pad, while the race may be paused -------------------
; WIDTH-RISK: A16 I16 throughout; `bit #` tests the pad word in A16.
; CONTRACT fgpm_tick_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_PHASE 0 or 1 (fgtr_tick asks only then), US_SUB, the pad's
;             presses, US_PAUSE, US_PMCUR
;   out:      START opens the menu (US_PAUSE 1, EV_PAUSE, the panel drawn)
;             or leaves it (US_PAUSE 0, EV_PAUSE, the panel cleared); up /
;             down move the cursor; A chooses: RESUME leaves it, RESTART /
;             EXIT set US_PMACT (scenes/race.asm acts on it this frame) and
;             the hand-off (fgpm_leave); US_PMSFX the sound to play
;   clobbers: A, X, Y, N, Z, C, HD_T, HD_T1, HD_T2, HD_T3 (the HUD's scratch)
;   assumes:  called with jsl from fgtr_tick, once a race tick; a catch-up
;             tick (FGT_SUB_CATCH) takes no press — the frame's first did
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
    jsr fgpm_draw
@out:
    .a16
    .i16
    rtl
@menu:
    .a16
    .i16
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
    stz z:US_PAUSE                      ; (this tick runs: fgtr_tick goes on)
    lda #EV_PAUSE
    tsb z:US_EV
    stz a:US_PMSND                      ; (the unpause takes the driver back)
    jsr fgpm_clear
    rtl

; --- fgpm_leave: RESTART RACE / EXIT TO MENU chosen --------------------------
; What the scene's act needs, and nothing of the attempt kept: no engine or
; rivals' voice asked for while the screen fades (the song load that follows
; resets the driver), the lap splits dropped, and the song to come — the
; circuit's again from its top (a restart; the same id, so it must be loaded,
; not "loaded if changed"), or the menu's (an exit, to EVENTS). The music
; fades out as the screen does and the waiting song loads in the fade's
; frames (main.asm fgt_music_tick), as on the way from the menu to a race.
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

; --- fgpm_draw: the panel, the cursor's item in gold -------------------------
; In/out A16 I16. Clobbers A, X, Y, HD_T, HD_T1, HD_T2, HD_T3.
fgpm_draw:
    .a16
    .i16
    ldx #((FGPM_ROW * 32 + FGPM_COL) * 2)
    lda #(FGPM_SOLID | FGPM_WHITE)      ; the top row: the panel's ground
    ldy #FGPM_W
:   sta f:ES_FGT_TXT_BUF_LONG, x
    inx
    inx
    dey
    bne :-
    stz z:HD_T1                         ; the item
    ldy #0                              ; its label's first byte
@item:
    .a16
    .i16
    lda #(FGPM_SOLID | FGPM_WHITE)
    sta z:HD_T2                         ; the cursor's cell
    lda #FGPM_WHITE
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
    adc #(FGPM_COL * 2)
    tax
    lda #FGPM_SOLID
    ora z:HD_T
    sta f:ES_FGT_TXT_BUF_LONG, x        ; the margin
    lda z:HD_T2
    sta f:ES_FGT_TXT_BUF_LONG + 2, x    ; the cursor, or the ground
    inx
    inx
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
    cmp #' '
    bne :+
    lda #FGPM_SOLID
:   .a16                                ; (a capital's backed tile is its own
    .i16                                ; ASCII code: 'l' - 32)
    ora z:HD_T
    sta f:ES_FGT_TXT_BUF_LONG, x
    inx
    inx
    iny
    cpy z:HD_T3
    bcc @ch
    lda #FGPM_SOLID
    ora z:HD_T
    sta f:ES_FGT_TXT_BUF_LONG, x        ; the right margin
    inc z:HD_T1
    lda z:HD_T1
    cmp #FGPM_ITEMS
    bcc @item
    bra fgpm_touch

; --- fgpm_clear: the panel's cells blank again (the HUD draws nothing there) -
; In/out A16 I16. Clobbers A, X, Y.
fgpm_clear:
    .a16
    .i16
    ldx #((FGPM_ROW * 32 + FGPM_COL) * 2)
@row:
    .a16
    .i16
    ldy #FGPM_W
    lda #::FGTT_PRIO                    ; a space, as fgtt_clear left it
:   sta f:ES_FGT_TXT_BUF_LONG, x
    inx
    inx
    dey
    bne :-
    txa
    clc
    adc #((32 - FGPM_W) * 2)
    tax
    cpx #(((FGPM_ROW + 1 + FGPM_ITEMS) * 32 + FGPM_COL) * 2)
    bcc @row
    ; fall through
; --- fgpm_touch: the panel's rows marked for the VBlank upload ---------------
; fgt_text's own protocol (fgtt_touch_row): a row's flag set once, and the
; count of rows pending raised with it. In/out A16 I16. Clobbers A, X.
; WIDTH-RISK: the flags are bytes — one A8 window, a balanced sep/rep.
fgpm_touch:
    .a16
    .i16
    ldx #FGPM_ROW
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
.popseg
