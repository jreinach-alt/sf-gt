; =============================================================================
; fgt_evening.asm — SUPERFORGE GT: the title's evening
; =============================================================================
; Scene-scoped (scenes/title.asm includes it after fgt_screen.asm, before
; fgt_title.asm). The owner's idea: the title goes from sunset to night, with
; stars and a moonrise, and back to sunset as its song comes round; and the
; lit line behind the car is a railway, a high-speed train on it every ten
; seconds, one way and then the other. tools/fgt/title_night.py is the data
; and says how it is made; docs/fgt/design.md section 3 has it.
;
;   the picture  two layers: the car, road, line, hills and logo on BG1 (their
;                tiles have priority), the sky on BG2 (no priority). Sprites of
;                priority 2 pass between them: the sun and the moon set and
;                rise behind the line. The train is priority 3, in front of
;                everything, its film cut out where the car, the line and the
;                logo are in front of it
;   the clock    EV_U, 0 .. FGEV_UNITS-1: one a frame on NTSC; on PAL 3681
;                units in 3063 frames, exactly (EV_ACC). It starts where the
;                song's loop does, FGEV_LEAD_* frames after the song starts to
;                play, and both then go round together
;   the script   (where, what) entries due by EV_U, at most EV_CAP a frame:
;                staged here, written in VBlank (fgev_nmi_far)
;   the train    26 sprites that never move, and a film of 98 frames, one
;                every two frames of picture. A frame's tiles are written into
;                the buffer that is not on screen, half in each VBlank; then
;                the sprites are pointed at it. Every other pass runs the film
;                backwards. One colour is both ends' lamps, which are never on
;                screen together: white while the leading end crosses, red from
;                the middle of the film on, whichever way it runs
; TICK: ok — frames of a title-screen look, paced per region to the song's own clock; drives nothing
EV_WAIT = ES_FGT_TIE + 0                ; frames to unit 0 ($FFFF: the song is
                                        ; not playing yet; 0: the clock runs)
EV_U    = ES_FGT_TIE + 2                ; the unit of the loop
EV_ACC  = ES_FGT_TIE + 4                ; PAL: the clock's remainder
EV_DONE = ES_FGT_TIE + 6                ; the script's next entry (an offset in
                                        ; fgt_evening_bin, as every cursor here)
EV_WRAP = ES_FGT_TIE + 8                ; non-zero: the loop came round with the
                                        ; script's last entries still to write
EV_QX   = ES_FGT_TIE + 10               ; for VBlank: the entries from here...
EV_QE   = ES_FGT_TIE + 12               ; ...to here (0: none)
EV_MV   = ES_FGT_TIE + 14               ; the movers' next record
EV_SUN  = ES_FGT_TIE + 16               ; the sun's place, x | y << 8, and the
EV_MOON = ES_FGT_TIE + 18               ; moon's: indexed by a record's `which`
EV_NP   = ES_FGT_TIE + 20               ; the next pass * 2
EV_ON   = ES_FGT_TIE + 22               ; non-zero while a pass runs
EV_FR   = ES_FGT_TIE + 24               ; the film frame being written
EV_DIR  = ES_FGT_TIE + 26               ; +1: left to right; -1: the film backwards
EV_HALF = ES_FGT_TIE + 28               ; which half goes next, 0 or 1
EV_FULL = ES_FGT_TIE + 30               ; non-zero: a whole frame waits in EV_BUF
EV_BUF  = ES_FGT_TIE + 32               ; the buffer off screen: 0 or FGEV_BUF_B
EV_RX   = ES_FGT_TIE + 34               ; for VBlank: the runs from here...
EV_RE   = ES_FGT_TIE + 36               ; ...to here (0: none)
EV_RV   = ES_FGT_TIE + 38               ; ...into the buffer at this VRAM word
EV_TMW  = ES_FGT_TIE + 40               ; TMW, written every VBlank (fgt_title.asm:
                                        ; the sweep's windows, only while it sweeps)
EV_PALN = ES_FGT_TIE + 42               ; for VBlank: 1 the sun's two colours,
                                        ; 2 the train's palette, 4 its lamps'
                                        ; colour (bits)
EV_SC   = ES_FGT_TIE + 44               ; the sun's two colours
EV_T    = ES_FGT_TIE + 48               ; scratch
EV_CLR  = ES_FGT_TIE + 50               ; the train's buffers still to be cleared
EV_LAMP = ES_FGT_TIE + 52               ; the lamps' colour
.assert EV_LAMP + 2 - ES_FGT_TIE = ES_FGT_TIE_SIZE, error, "fgt_evening: the state layout does not fill its DP claim"

EV_BLOB    = fgt_evening_bin
EV_REGS    = $4300 + ES_H_FGT_TIQ_CH * 16
EV_CAP     = 16                         ; script entries a VBlank...
EV_CAP_RUN = 4                          ; ...while the train's tiles go too
EV_OAM     = ES_OAM_SHADOW + ES_O_FGT_TI_EOAM * 4
EV_OAM_HI  = ES_OAM_SHADOW + 128 * 4 + ES_O_FGT_TI_EOAM / 4
EV_O_SUN   = FGEV_BLOCKS * 4            ; the sun's four sprites, then the moon's
EV_PARK    = 240 << 8                   ; an entry's first word: x 0, y 240
EV_TOBJ    = ES_V_FGT_TI_CHR + 256 * 16 ; the second OBJ name table
EV_ATTR_T  = ((3 << 4) | (3 << 1) | 1) << 8     ; the train: priority 3, OBJ
                                        ; palette 3, the second name table
EV_ATTR_D  = ((2 << 4) | (1 << 1) | 1) << 8     ; sun and moon: priority 2 (behind
                                        ; BG1's tiles, over the sky), palette 1
EV_SKY     = ES_V_FGT_SCR_CHR + FGEV_FG_TILES * 16
EV_BG2     = EV_SKY & $F000             ; the sky's tile base: BG2 counts from it
EV_BG2_NBA = EV_BG2 >> 12
.assert (EV_SKY - EV_BG2) / 16 = FGEV_SKY_BASE && (ES_V_FGT_PAN_CHR - EV_BG2) / 16 = FGEV_STAR_BASE, error, "fgt_evening: title_night.py's BG2 tile numbers are not where the allocator put the tiles"
.assert (FGEV_STAR_AT1 + FGEV_STARS - FGEV_STAR_N0) * 16 <= ES_V_FGT_PAN_CHR_WORDS && FGIN_PANEL_TILES = FGEV_STAR_N0 && FGIN_PANEL_TILES + FGIN_CARD_TILES <= FGEV_STAR_AT1, error, "fgt_evening: the stars' tiles do not fit round the intro card's"
.assert FGSC_TITLE = 0, error, "fgt_screen: fgsc_load tells the title by its id"
.assert ES_O_FGT_TI_EOAM_SPRITES = FGEV_BLOCKS + 8 && (ES_O_FGT_TI_EOAM & 3) = 0, error, "fgt_evening: the OAM block is not the train, the sun and the moon"
.assert .loword(fgt_title_film_bin) = 0, error, "fgt_evening: a run's tile is its address: the film must start its bank"
.assert .loword(fgt_evening_bin) + FGEV_O_END <= $10000 && FGEV_O_END <= ES_R_FGT_EVENING_SIZE, error, "fgt_evening: the blob is not whole in one bank and its claim"
.assert ES_C_FGT_TI_PAL + 26 = FGEV_C_SUN && ES_C_FGT_TI_IPAL + 1 = FGEV_C_TRAIN + 1, error, "fgt_evening: title_night.py's CGRAM words are not the claims'"
.assert FGEV_VB_RUNS <= 20 && FGEV_VB_TILES * 32 <= 1696, error, "fgt_evening: half a film frame is more than feature.toml declares for a VBlank"
; from the song starting to play to its loop's first beat: its two-bar lead-in
; (192 of the driver's ticks, 2.784 s), in frames
FGEV_LEAD_NTSC = 167
FGEV_LEAD_PAL  = 139
; a sweep of the logo needs this many units clear of the next train (it is 105
; frames: 126 units on PAL): the lit logo and the train on one line are more
; sprites than the PPU draws
FGEV_CLEAR_NTSC = 108
FGEV_CLEAR_PAL  = 130

; the sky's map (its tiles are the picture's block's last 256)
fgev_sky_map:
    .incbin "fgt/fgt_title_sky_map.bin"
.assert * - fgev_sky_map = 32 * 28 * 2, error, "fgt_evening: the sky's map is not 32x28 words"
.assert ^fgev_sky_map = ^(* - 1), error, "fgt_evening: the sky's map straddles a bank"

; --- fgev_arm: the evening's art and its first moment (scene enter) -----------
; CONTRACT fgev_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the sky's map in the panel map (the title has no panels), the
;             stars' tiles over the panels' and past the card's, the sun's
;             and the moon's in the second OBJ name table; the evening's
;             sprites parked; its clock waiting for the song
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  forced blank and the NMI masked; after fgsc_load
;   tail:     rts
fgev_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgev_arm"
    ldx #.loword(fgev_sky_map)          ; FAR-LINT: ok — a DMA source; its bank goes to A1B (FGSC_DMA #^fgev_sky_map)
    ldy #ES_V_FGT_PAN_MAP
    lda #(32 * 28 * 2)
    FGSC_DMA #^fgev_sky_map
    ldx #.loword(EV_BLOB + FGEV_O_STAR)
    ldy #ES_V_FGT_PAN_CHR
    lda #(FGEV_STAR_N0 * 32)
    FGSC_DMA #^fgt_evening_bin
    ldx #.loword(EV_BLOB + FGEV_O_STAR + FGEV_STAR_N0 * 32)
    ldy #(ES_V_FGT_PAN_CHR + FGEV_STAR_AT1 * 16)
    lda #((FGEV_STARS - FGEV_STAR_N0) * 32)
    FGSC_DMA #^fgt_evening_bin
    ldx #.loword(EV_BLOB + FGEV_O_DISC)
    ldy #(EV_TOBJ + FGEV_T_MOON * 16)
    jsr fgev_disc
    ldy #(EV_TOBJ + FGEV_T_SUN * 16)
    jsr fgev_disc
    ; ---- the state ----------------------------------------------------------
; --- fgev_state: fgev_arm's state alone, on a lit screen (the opening's hand-over)
; CONTRACT fgev_state
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the evening at its first moment, its clock waiting for the song
;             or, if the opening started it, for its hook; the sprites parked
;   clobbers: A, X, N, Z, C, V
;   assumes:  its tiles and maps are, or will be, where fgev_arm puts them
;   tail:     rts
fgev_state:
    .a16
    .i16
    ldx #(ES_FGT_TIE_SIZE - 2)
:   stz z:ES_FGT_TIE, x
    dex
    dex
    bpl :-
    dec z:EV_WAIT                       ; $FFFF: wait for the song
.ifdef FGT_MSU1
    jsr fgev_on_song                    ; (or it plays already: the opening's)
.endif
    lda #FGEV_O_SCRIPT
    sta z:EV_DONE
    lda #FGEV_O_MOVE
    sta z:EV_MV
    lda #(FGEV_SUN_X | (FGEV_SUN_Y << 8))
    sta z:EV_SUN
    lda #EV_PARK
    sta z:EV_MOON
    ldx #((ES_O_FGT_TI_EOAM_SPRITES + 3) / 4 - 2)
:   stz a:EV_OAM_HI, x                  ; all small, x bit 8 clear, always
    dex
    dex
    bpl :-
    stz a:EV_OAM_HI
    jmp fgev_park

.ifdef FGT_MSU1
; The frames the switch to the title costs that scene_mgr's count does not see:
; its NMI is masked while the scenes change (measured, per console:
; tests/test_fgt_opening.py)
FGEV_BLIND_NTSC = 1
FGEV_BLIND_PAL  = 1
; fgev_on_song: the opening started the song, US_OPENT its frame: what is left
; of the song's lead-in, for the clock to wait. In/out A16 I16. Clobbers A.
fgev_on_song:
    .a16
    .i16
    lda f:US_OPENT_LONG
    beq @out                            ; it did not: wait for the song
    lda f:ES_SM_FRAME_LONG
    sec
    sbc f:US_OPENT_LONG
    pha                                 ; WIDTH-RISK: pushed A16 (2 B)
    lda #(FGEV_LEAD_NTSC - FGEV_BLIND_NTSC)
    ldx z:ES_RGN_PAL
    beq :+
    lda #(FGEV_LEAD_PAL - FGEV_BLIND_PAL)
:   .a16
    .i16
    sec
    sbc 1, s
    bpl :+
    lda #0
:   .a16
    .i16
    sta z:EV_WAIT
    pla                                 ; WIDTH-RISK: pulled A16
    lda #0
    sta f:US_OPENT_LONG                 ; (the title again, from the menu: as ever)
@out:
    .a16
    .i16
    rts
.endif

; fgev_disc: a disc's 16 tiles, X the source in the blob, Y the VRAM word: two
; rows of eight. In/out A16 I16; X on to the next disc. Clobbers A, Y.
fgev_disc:
    .a16
    .i16
    lda #(8 * 32)
    FGSC_DMA #^fgt_evening_bin
    jsr fgev_disc_row
    tya
    clc
    adc #(16 * 16)
    tay
    lda #(8 * 32)
    FGSC_DMA #^fgt_evening_bin
fgev_disc_row:
    .a16
    .i16
    txa
    clc
    adc #(8 * 32)
    tax
    rts

; --- fgev_park: the evening's sprites off screen ------------------------------
; CONTRACT fgev_park
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the train's, the sun's and the moon's entries at y 240
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgev_park:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgev_park"
    ldx #((ES_O_FGT_TI_EOAM_SPRITES - 1) * 4)
    bra fgev_park_x
; fgev_park_train: the train's alone. In/out A16 I16. Clobbers A, X.
fgev_park_train:
    .a16
    .i16
    ldx #((FGEV_BLOCKS - 1) * 4)
fgev_park_x:
    .a16
    .i16
    lda #EV_PARK
:   sta a:EV_OAM, x
    dex
    dex
    dex
    dex
    bpl :-
    rts

; --- fgev_clock: a frame of the evening's time --------------------------------
; TICK: ok — a title-screen look, paced per region to the song's clock; drives nothing
; CONTRACT fgev_clock
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      EV_WAIT / EV_U / EV_ACC a frame on; when the loop comes round,
;             EV_U from 0 again, the movers and the passes from their first
;             and EV_WRAP set (the script goes back to its first entry when
;             its last are written)
;   clobbers: A, N, Z, C, V
;   assumes:  once a frame from the title's tick, the intro's frames included
;   tail:     rts
fgev_clock:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgev_clock"
    lda z:EV_WAIT
    beq @run
    bmi @song
    dec z:EV_WAIT
    rts
@song:
    .a16
    .i16
    sep #$20
    .a8
    jsl tad_playing_l                   ; C: the song is playing
    rep #$20
    .a16
    bcc @out
    lda #FGEV_LEAD_NTSC
    ldx z:ES_RGN_PAL
    beq :+
    lda #FGEV_LEAD_PAL
:   .a16
    .i16
    sta z:EV_WAIT
@out:
    .a16
    .i16
    rts
@run:
    .a16
    .i16
    inc z:EV_U
    lda z:ES_RGN_PAL
    beq @wrap
    lda z:EV_ACC                        ; PAL: FGEV_UNITS units in
    clc                                 ; FGEV_PAL_FRAMES frames
    adc #(FGEV_UNITS - FGEV_PAL_FRAMES)
    cmp #FGEV_PAL_FRAMES
    bcc :+
    sbc #FGEV_PAL_FRAMES
    inc z:EV_U
:   .a16
    .i16
    sta z:EV_ACC
@wrap:
    .a16
    .i16
    lda z:EV_U
    cmp #FGEV_UNITS
    bcc @out
    sbc #FGEV_UNITS
    sta z:EV_U
    stz z:EV_NP
    lda #FGEV_O_MOVE
    sta z:EV_MV
    inc z:EV_WRAP
    rts

; --- fgev_settle: the intro is over: the train's palette is free --------------
; CONTRACT fgev_settle
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      staged: OBJ palette 3 the train's; over the next two frames, a
;             blank tile in every place of the train's buffers its film never
;             fills (the intro's emblem, or power-on's noise, is there)
;   clobbers: A, N, Z
;   assumes:  the emblem is parked
;   tail:     rts
fgev_settle:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgev_settle"
    lda #2
    tsb z:EV_PALN
    sta z:EV_CLR
    rts

; --- fgev_sun_level: the sun as the picture fades in (the intro) --------------
; CONTRACT fgev_sun_level
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the picture's level, 0..16
;   out:      the sun placed (level 0: parked), its two colours at that level
;             staged
;   clobbers: A, X, Y, N, Z, C, V, the fgt_scr scratch
;   assumes:  before the first script entry is due
;   tail:     rts
fgev_sun_level:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgev_sun_level"
    cmp #0
    bne :+
    rts                                 ; (parked since fgev_arm)
:   .a16
    .i16
    jsr fgsc_level
    phb
    SF_SET_DB ^fgsc_lvl_tab             ; fgsc_scale's table, DB-relative
    lda #FGEV_SUN0
    jsr fgsc_scale
    sta z:EV_SC + 0
    lda #FGEV_SUN1
    jsr fgsc_scale
    sta z:EV_SC + 2
    plb                                 ; DB = 0 again
    lda #1
    tsb z:EV_PALN
    ldx #0
    jmp fgev_disc_put

; fgev_disc_put: the sun's (X = 0) or the moon's (X = 2) four sprites from its
; place. In/out A16 I16. Clobbers A, X, Y.
fgev_disc_put:
    .a16
    .i16
    lda z:EV_SUN, x
    ldy #EV_O_SUN
    cpx #0
    beq :+
    ldy #(EV_O_SUN + 16)
:   .a16
    .i16
    cmp #EV_PARK                        ; (y 240: all four stay there; + 16
    bcs @park                           ; would bring two round to the top)
    sta a:EV_OAM + 0, y
    adc #16                             ; (C clear; x + 16 never carries)
    sta a:EV_OAM + 4, y
    adc #(16 << 8)
    sta a:EV_OAM + 12, y
    sec
    sbc #16
    sta a:EV_OAM + 8, y
    lda #(EV_ATTR_D | FGEV_T_SUN)
    cpx #0
    beq :+
    lda #(EV_ATTR_D | FGEV_T_MOON)
:   .a16
    .i16
    sta a:EV_OAM + 2, y
    inc a
    inc a
    sta a:EV_OAM + 6, y
    inc a
    inc a
    sta a:EV_OAM + 10, y
    inc a
    inc a
    sta a:EV_OAM + 14, y
    rts
@park:
    .a16
    .i16
    lda #EV_PARK
    sta a:EV_OAM + 0, y
    sta a:EV_OAM + 4, y
    sta a:EV_OAM + 8, y
    sta a:EV_OAM + 12, y
    rts

; --- fgev_tick: a frame of the evening ----------------------------------------
; TICK: ok — a title-screen look; the evening's time is fgev_clock's, the film's a frame every two pictures; drives nothing
; CONTRACT fgev_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the script's due entries staged; the sun and the moon moved; the
;             train's film a frame on (every second call), its tiles staged,
;             its sprites on the buffer that is whole
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  once a frame from the settled title's tick, after fgev_clock
;   tail:     rts
fgev_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgev_tick"
    jsr fgev_train
    ; ---- the script -----------------------------------------------------------
    lda z:EV_QE
    bne @movers                         ; the last lot is still to be written
    lda z:EV_WRAP
    bne @end
    lda z:EV_U
    .assert FGEV_DUE = 8, error, "fgt_evening: a script step is eight units"
    lsr
    lsr
    and #$FFFE                          ; the step * 2
    tax
    lda f:EV_BLOB + FGEV_O_DUE, x
    bra @due
@end:
    .a16
    .i16
    lda #FGEV_O_END
    cmp z:EV_DONE
    bne @due
    stz z:EV_WRAP                       ; home: from its first entry
    lda #FGEV_O_SCRIPT
    sta z:EV_DONE
    bra @movers
@due:
    .a16
    .i16
    sta z:EV_T
    lda z:EV_DONE
    cmp z:EV_T
    bcs @movers                         ; nothing due
    sta z:EV_QX
    adc #(EV_CAP * 3)                   ; (C clear)
    ldx z:EV_RE
    beq :+
    sbc #((EV_CAP - EV_CAP_RUN) * 3 - 1)        ; (C clear: one less borrowed)
:   .a16
    .i16
    cmp z:EV_T
    bcc :+
    lda z:EV_T
:   .a16
    .i16
    sta z:EV_DONE
    sta z:EV_QE
@movers:
    .a16
    .i16
    ldx z:EV_MV
    lda z:EV_U
    cmp f:EV_BLOB + 0, x                ; the record's unit ($FFFF ends them)
    bcc @done
    lda f:EV_BLOB + 4, x
    and #$00FF
    asl
    tay                                 ; which: 0 the sun, 2 the moon
    lda f:EV_BLOB + 2, x
    pha
    txa
    clc
    adc #5
    sta z:EV_MV
    pla
    tyx
    cmp z:EV_SUN, x
    beq @movers
    sta z:EV_SUN, x
    jsr fgev_disc_put
    bra @movers
@done:
    .a16
    .i16
    rts

; fgev_train: the train's film. In/out A16 I16. Clobbers A, X, Y.
;   half 0 of a frame: the buffer last filled (if any) goes on screen, and the
;   next frame's first half is staged into the other; half 1: its second half.
;   Past the film's last frame nothing is staged: the last one has its two
;   frames of picture, then the sprites are parked.
fgev_train:
    .a16
    .i16
    lda z:EV_RE
    bne @wait                           ; (a VBlank was missed: wait for it)
    lda z:EV_CLR
    bne @clear
    lda z:EV_ON
    bne @on
    ldx z:EV_NP
    cpx #(FGEV_PASSES * 2)
    bcs @wait
    lda z:EV_U
    cmp f:EV_BLOB + FGEV_O_PASS, x
    bcs @start
@wait:
    .a16
    .i16
    rts
@clear:
    .a16
    .i16
    dec z:EV_CLR                        ; the film's last entry: blanks, for
    ldx #(FGEV_FRAMES * 4)              ; one buffer and then the other
    bra @stage
@start:
    .a16
    .i16
    ; ---- a pass: even ones left to right, odd ones the film backwards ------
    txa
    and #2
    beq :+
    lda #(FGEV_FRAMES - 1)
:   .a16
    .i16
    sta z:EV_FR
    txa
    and #2
    eor #$FFFF
    inc a                               ; 0 or -2...
    inc a                               ; ...: +1 or -1
    sta z:EV_DIR
    inc z:EV_NP
    inc z:EV_NP
    inc z:EV_ON
    stz z:EV_HALF
    stz z:EV_FULL
    lda #FGEV_LAMP_LEAD
    jsr fgev_lamp
@on:
    .a16
    .i16
    lda z:EV_HALF
    bne @half1
    lda z:EV_FULL
    beq :+
    jsr fgev_show
    stz z:EV_FULL
    lda z:EV_FR
    cmp #FGEV_FRAMES                    ; (-1 is past it too)
    bcc @half0
    inc z:EV_HALF                       ; the last frame: its second picture
    rts
:   .a16
    .i16
    lda z:EV_FR
    cmp #FGEV_FRAMES
    bcc @half0
    stz z:EV_ON                         ; over
    jmp fgev_park_train
@half0:
    .a16
    .i16
    inc z:EV_HALF
    cmp #FGEV_LAMP_TURN                 ; the body fills the line: no lamp on
    bne :+                              ; screen, and the next is the tail's
    lda #FGEV_LAMP_TAIL
    jsr fgev_lamp
    lda #FGEV_LAMP_TURN
:   .a16
    .i16
    asl
    asl
    tax                                 ; frame * 2 halves * 2 bytes
    bra @stage
@half1:
    .a16
    .i16
    stz z:EV_HALF
    lda z:EV_FR
    cmp #FGEV_FRAMES
    bcs @out                            ; (the last frame's second picture)
    asl
    asl
    inc a
    inc a
    tax
    lda z:EV_FR
    clc
    adc z:EV_DIR
    sta z:EV_FR
    inc z:EV_FULL                       ; whole after this VBlank
@stage:
    .a16
    .i16
    lda f:EV_BLOB + FGEV_O_FILM + 0, x
    sta z:EV_RX
    lda f:EV_BLOB + FGEV_O_FILM + 2, x
    sta z:EV_RE
    lda z:EV_BUF
    cpx #(FGEV_FRAMES * 4)
    bcc :+
    lda z:EV_CLR
    beq :+
    lda #FGEV_BUF_B
:   .a16
    .i16
    asl
    asl
    asl
    asl
    clc
    adc #EV_TOBJ
    sta z:EV_RV
@out:
    .a16
    .i16
    rts

; fgev_lamp: the lamps' colour, A, in the next VBlank. In/out A16 I16; X, Y kept.
fgev_lamp:
    .a16
    .i16
    sta z:EV_LAMP
    lda #4
    tsb z:EV_PALN
    rts

; fgev_show: the train's sprites on EV_BUF; the other buffer is the one to
; fill. A pass's first call places them; after that each has only to turn its
; tile's bit 7 over (the buffers are 128 tiles apart). In/out A16 I16.
; Clobbers A, X.
.assert FGEV_BUF_B = 128, error, "fgt_evening: the buffers are not a tile bit apart"
fgev_show:
    .a16
    .i16
    lda a:EV_OAM + 0
    cmp #EV_PARK
    bne :+
    jmp @first
:   .a16
    .i16
    .repeat ::FGEV_BLOCKS, BI
        lda a:EV_OAM + BI * 4 + 2
        eor #FGEV_BUF_B
        sta a:EV_OAM + BI * 4 + 2
    .endrepeat
    bra @turned
@first:
    .a16
    .i16
    ldx #((FGEV_BLOCKS - 1) * 4)
:   lda f:EV_BLOB + FGEV_O_BLOCK + 0, x
    sta a:EV_OAM + 0, x
    lda f:EV_BLOB + FGEV_O_BLOCK + 2, x
    clc
    adc z:EV_BUF
    ora #EV_ATTR_T
    sta a:EV_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
@turned:
    .a16
    .i16
    lda z:EV_BUF
    eor #FGEV_BUF_B
    sta z:EV_BUF
    rts

; --- fgev_clear: is the logo free for a sweep? ---------------------------------
; CONTRACT fgev_clear
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      C set: no train on screen, nor for as long as a sweep takes
;   clobbers: A, X, N, Z, V
;   assumes:  the title's tick
;   tail:     rts
fgev_clear:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgev_clear"
    lda z:EV_ON
    bne @no
    ldx z:EV_NP
    lda #0
    cpx #(FGEV_PASSES * 2)
    bcc :+
    ldx #0                              ; the next is the next loop's first
    lda #FGEV_UNITS
:   .a16
    .i16
    clc
    adc f:EV_BLOB + FGEV_O_PASS, x
    sec
    sbc z:EV_U
    ldx z:ES_RGN_PAL
    bne :+
    cmp #FGEV_CLEAR_NTSC
    rts
:   .a16
    .i16
    cmp #FGEV_CLEAR_PAL
    rts
@no:
    .a16
    .i16
    clc
    rts

; --- fgev_nmi_far: the evening's VBlank work ----------------------------------
; WIDTH-RISK: entered and left A8 (the NMI hook's width) I16; balanced A16
; windows for the word registers. DAS is re-armed for every run (single-shot).
; CONTRACT fgev_nmi_far
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      TMW; the sun's, the train's and the lamps' colours if staged; the
;             staged script entries written (CGRAM words, sky cells); the
;             staged runs copied into the train's buffer; all cleared
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  VBlank
;   tail:     rtl
fgev_nmi_far:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgev_nmi_far"
    lda z:EV_TMW
    sta a:$212E
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda z:EV_PALN
    beq @script
    lsr
    bcc @train_pal
    lda #FGEV_C_SUN
    sta a:$2121
    ldx #0
:   lda z:EV_SC, x
    sta a:$2122
    inx
    cpx #4
    bcc :-
@train_pal:
    .a8
    .i16
    lda z:EV_PALN
    and #2
    beq @pal_done
    lda #(FGEV_C_TRAIN + 1)
    sta a:$2121
    ldx #0
:   lda f:EV_BLOB + FGEV_O_PAL, x
    sta a:$2122
    inx
    cpx #30
    bcc :-
@pal_done:
    .a8
    .i16
    lda z:EV_PALN
    and #4
    beq :+
    lda #(FGEV_C_TRAIN + 15)
    sta a:$2121
    lda z:EV_LAMP
    sta a:$2122
    lda z:EV_LAMP + 1
    sta a:$2122
:   .a8
    .i16
    stz z:EV_PALN
@script:
    .a8
    .i16
    ldx z:EV_QE
    beq @runs
    ldx z:EV_QX
@entry:
    .a8
    .i16
    lda f:EV_BLOB + 0, x
    cmp #FGEV_CELL0
    bcs @cell
    sta a:$2121
    lda f:EV_BLOB + 1, x
    sta a:$2122
    lda f:EV_BLOB + 2, x
    sta a:$2122
@next:
    .a8
    .i16
    inx
    inx
    inx
    cpx z:EV_QE
    bcc @entry
    ldx #0
    stx z:EV_QE
@runs:
    .a8
    .i16
    ldx z:EV_RE
    beq @sent_all
    lda #ES_H_FGT_TIQ_DMAP
    sta a:EV_REGS + 0
    lda #ES_H_FGT_TIQ_BBAD
    sta a:EV_REGS + 1
    lda #^fgt_title_film_bin
    sta a:EV_REGS + 4
    rep #$20
    .a16
    ldx z:EV_RX
@run:
    .a16
    .i16
    lda f:EV_BLOB, x                    ; tile * 32 | count - 1, going on
    inx                                 ; where the last run ended...
    inx
    tay
    bmi @place
    and #$FFE0
    sta a:EV_REGS + 2                   ; A1T: the tile's address in its bank
    tya
    and #$001F
    asl
    asl
    asl
    asl
    asl
    adc #32                             ; (C clear)
    sta a:EV_REGS + 5                   ; DAS: re-armed every run
    sep #$20
    .a8
    lda #(1 << ES_H_FGT_TIQ_CH)
    sta a:$420B
    rep #$20
    .a16
    cpx z:EV_RE
    bcc @run
    bra @sent
@place:
    .a16
    .i16
    and #$7FFF                          ; ...or bit 15: the place the next run
    clc                                 ; goes, in words from the buffer's start
    adc z:EV_RV
    sta a:$2116
    bra @run
@sent:
    .a16
    .i16
    stz z:EV_RE
    sep #$20
    .a8
@sent_all:
    .a8
    .i16
    rtl
; a star's cell: the entry's byte names it, FGEV_O_CELL says where it is
@cell:
    .a8
    .i16
    rep #$20
    .a16
    and #$00FF
    sbc #FGEV_CELL0                     ; (C set)
    asl
    txy
    tax
    lda f:EV_BLOB + FGEV_O_CELL, x
    adc #ES_V_FGT_PAN_MAP               ; (C clear)
    sta a:$2116
    tyx
    lda f:EV_BLOB + 1, x
    sta a:$2118
    sep #$20
    .a8
    jmp @next
