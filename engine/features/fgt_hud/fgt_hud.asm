; =============================================================================
; fgt_hud.asm — SUPERFORGE GT: the race readout
; =============================================================================
; Scene-scoped (included inside the race scope, after fgt_race.asm and
; fgt_cars.asm). Text on the BG3 surface, sprites in OAM 0..23:
;
;   text row 1:        /6    LAP l/n   m'ss"cc
;   text row 2:                       g (the gear)  KM/H (or MPH)
;   text rows 4..11, cols 23..30: the minimap (64 tiles of the text CHR)
;
;   OAM  0..5   the start lights (three 32x32) OR a banner (up to six 16x16;
;               PAUSE's higher up, on the pause menu's panel: fgt_pause.asm)
;        6..7   the position badge
;        8..10  the speed, three digits
;       11..16  the rev bar, two segments a sprite
;       17      the corner arrow (hidden while paused: the PAUSE banner
;               hangs where it does)
;       18..23  the minimap dots: the player, then the rivals
;
; The including ROM supplies at global scope: fgt_race_obj_bin, fgt_hud_obj_bin,
; fgt_hud_obj_pal_bin, fgt_minis_bin, and the generated FGT_HUD_* / FGT_ROBJ_*
; equates.
HD_SPEED = ES_FGT_HD + 0                ; km/h last drawn
HD_T     = ES_FGT_HD + 2
HD_T1    = ES_FGT_HD + 4
HD_T2    = ES_FGT_HD + 6
HD_HAVE  = ES_FGT_HD + 8                ; per dynamic cell: the patch it holds
HD_WANT  = ES_FGT_HD + 16               ; ...and the one it should hold
; TICK: ok — how long a banner stays up: a display time, not a game rate
HD_FLT   = ES_FGT_HD + 24               ; FINAL LAP banner: frames left
HD_SEC   = ES_FGT_HD + 26               ; the seconds last drawn
HD_T3    = ES_FGT_HD + 28
HD_LAP   = ES_FGT_HD + 30               ; the lap digit last drawn
HD_REV   = ES_FGT_HD + 32               ; the rev step last drawn
HD_DOT   = ES_FGT_HD + 34               ; the rival whose dot moves next (car * 2)
.assert HD_DOT + 2 - ES_FGT_HD = ES_FGT_HD_SIZE, error, "fgt_hud: the state layout does not fill its DP claim"
.assert ES_O_FGT_HUD_OAM = 0 && ES_O_FGT_HUD_OAM_SPRITES = 24, error, "fgt_hud: the sprite map below is written for OAM 0..23"
.assert ES_O_FGT_CAR_OAM >= 24, error, "fgt_hud: the cars' OAM block overlaps the HUD's"
.assert ES_C_FGT_HUD_PAL = 128 + 6 * 16, error, "fgt_hud: the HUD palette is not OBJ palette 6"
.assert ES_V_FGT_TXT_CHR_WORDS >= (96 + FGT_MINI_TILES) * 8, error, "fgt_hud: the text CHR claim has no room for the minimap"
.assert FGT_MINI_SLOT = (1 << 9) + (1 << 6), error, "fgt_hud: fgth_arm multiplies the track by a 576-byte minimap slot"
.assert FGT_MINI_CELLS * FGT_MINI_CELLS <= 64 && FGT_MINI_CELLS * 8 = 48, error, "fgt_hud: fgth_dot draws a 48-px map (texel * 3 >> 8)"
.assert FGT_WORLD_MASK = 4095, error, "fgt_hud: fgth_dot_px's sum (a texel below 4096, times 6 at the most) must fit a word"
.assert HD_LIGHT_Y + 32 < FGT_SEAM, error, "fgt_hud: the start lights reach the floor"
.assert (HD_MAP_ROW + FGT_MINI_CELLS) * 8 <= FGT_SEAM && HD_MAP_ROW * 8 >= FGT_HUD_LINES, error, "fgt_hud: the minimap is not inside the sky band under the HUD"
.assert FGT_HUD_REV_OFF >= 224 && FGT_HUD_REV_R2 < 256, error, "fgt_hud: the rev bar left the HUD sheet's last two rows"

HD_ROW1  = 1 * 32
HD_ROW2  = 2 * 32
HD_GEAR_CELL = HD_ROW2 + 22             ; the gear's digit, at the rev bar's end
HD_UREGS = $4300 + ES_D_FGT_HUD_UP_CH * 16
HD_OAM   = ES_OAM_SHADOW
HD_OAM_HI = ES_OAM_SHADOW + 128 * 4
HD_NONE  = (1 << 16) - 1
HD_PARK  = 240 << 8                     ; x 0, y 240: off the picture
; a sprite's tile word: 9-bit tile | OBJ palette 6 | priority 3
HD_ATTR  = (6 << 9) | (3 << 12)

; dynamic cells (indices into HD_HAVE / HD_WANT, as byte offsets)
HD_C_LIGHTS = 0
HD_C_BADGE  = 2
HD_C_BANNER = 4
HD_C_ARROW  = 6
; patches (rows of fgth_patch_tab)
HD_P_GREEN  = 0
HD_P_POS    = 1                         ; + place - 1
HD_P_PAUSE  = 7
HD_P_FINAL  = 8
HD_P_WRONG  = 9
HD_P_FINISH = 10
HD_P_ARROW  = 11                        ; left 1..3, then right 1..3
HD_P_OFFC   = 17                        ; (new tracks) OFF COURSE

; the corner arrow: how far ahead the line is read, and how sharp is sharp
HD_ARROW_NEAR = 4                       ; waypoints ahead the corner is measured from
HD_ARROW_SPAN = 6                       ; ...and over (a waypoint is 48 texels)
HD_ARROW_1    = 8                       ; 256ths of a turn over the span: a bend,
HD_ARROW_2    = 18                      ; a corner,
HD_ARROW_3    = 32                      ; a hairpin
HD_ARROW_X    = 120
HD_ARROW_Y    = 26

HD_LIGHT_X  = 24                        ; the three gantries, clear of the
HD_LIGHT_DX = 56                        ; minimap on the right
HD_REV_Y    = 16                        ; the rev bar's sprites: lines 17..32
HD_LIGHT_Y  = HD_REV_Y + 16 + 1         ; 33: the gantries (lines 34..65) share
                                        ; no line with the rev bar — camera d's
                                        ; minimap (rows 3..8) puts the cars'
                                        ; dots on those lines, and lights,
                                        ; rev bar and six dots on one line
                                        ; were 36 slivers (race_rules' grid)
HD_BANNER_Y = 50
HD_PAUSE_Y  = 72                        ; ...the PAUSE banner's: lines 72..87,
                                        ; on the pause panel's top edge (line
                                        ; 88: nt6u, the panel at the picture's
                                        ; centre), under the minimap (to 71)
HD_MAP_COL  = 25                        ; the minimap's top-left text cell: a
HD_MAP_ROW  = 3                         ; 6 x 6-cell map on lines 24..71, the
                                        ; sky band under the HUD (camera d)
HD_MAP_X    = HD_MAP_COL * 8
HD_MAP_Y    = HD_MAP_ROW * 8
HD_MINI_TILE = 96                       ; its first tile in the text CHR
HD_DIGIT_Y  = 1
; TICK: ok — how long a banner stays up: a display time, not a game rate
HD_FINAL_SHOW = 150                     ; frames FINAL LAP stays up

; (the HUD's sprite n is at HD_OAM + n * 4)

; --- the near entry of fgth_arm: run once, at the race's enter, so
; the body is in the far code bank (FARCODE, vendor/rom/exhirom_6m.cfg),
; behind a jsl: the same registers and widths in and out, and the contract
; the body's.
; CONTRACT fgth_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      the HUD's fixed OBJ tiles and the dynamic strip's first image in
;             VRAM, OBJ palette 6 in CGRAM, the track's minimap in the text
;             CHR and on the surface, the fixed labels written, every HUD
;             sprite parked
;   clobbers: A, X, Y, N, Z, C
;   assumes:  forced blank and the NMI masked; fgtb_arm has cleared the
;             surface; fgtc_arm has run (it owns OBSEL and the OBJ CHR)
;   tail:     rts
fgth_arm:
    .a16
    .i16
    jsl fgth_arm_far
    rts

.pushseg
.segment "FARCODE"
; --- fgth_arm: tiles, palette, labels, minimap (scene enter) ----------------
; WIDTH-RISK: A8 windows for the byte ports, each a balanced sep/rep.
; CONTRACT fgth_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      the HUD's fixed OBJ tiles and the dynamic strip's first image in
;             VRAM, OBJ palette 6 in CGRAM, the track's minimap in the text
;             CHR and on the surface, the fixed labels written, every HUD
;             sprite parked
;   clobbers: A, X, Y, N, Z, C
;   assumes:  forced blank and the NMI masked; fgtb_arm has cleared the
;             surface; fgtc_arm has run (it owns OBSEL and the OBJ CHR)
;   tail:     jmp fgpm_arm_far (the pause menu's arm), which rtl's — behind
;             fgth_arm, a jsl away
fgth_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgth_arm"
    ; ---- OBJ palette 6 ------------------------------------------------------
    sep #$20
    .a8
    lda #ES_C_FGT_HUD_PAL
    sta a:$2121
    ldx #0
:   lda f:fgt_hud_obj_pal_bin, x
    sta a:$2122
    inx
    cpx #(ES_C_FGT_HUD_PAL_WORDS * 2)
    bcc :-
    ; ---- three uploads on the declared channel ------------------------------
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_D_FGT_HUD_UP_DMAP
    sta a:HD_UREGS + 0
    lda #ES_D_FGT_HUD_UP_BBAD
    sta a:HD_UREGS + 1
    lda #^fgt_race_obj_bin
    sta a:HD_UREGS + 4
    rep #$20
    .a16
    lda #(ES_V_FGT_OBJ_CHR + FGT_ROBJ_DYN_TILE * 16)
    sta a:$2116
    lda #.loword(fgt_race_obj_bin)
    sta a:HD_UREGS + 2
    lda #FGT_ROBJ_DYN_BYTES
    sta a:HD_UREGS + 5
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_HUD_UP_CH)
    sta a:$420B                         ; A1T runs on into the fixed part
    rep #$20
    .a16
    lda #(ES_V_FGT_OBJ_CHR + FGT_ROBJ_FIX_TILE * 16)
    sta a:$2116
    lda #FGT_ROBJ_FIX_BYTES
    sta a:HD_UREGS + 5                  ; DAS re-armed
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_HUD_UP_CH)
    sta a:$420B
    lda #^fgt_minis_bin
    sta a:HD_UREGS + 4
    rep #$20
    .a16
    lda #(ES_V_FGT_TXT_CHR + HD_MINI_TILE * 8)
    sta a:$2116
    lda z:FGT_TRACK                     ; track * FGT_MINI_SLOT (576 = 512 + 64)
    xba
    asl
    sta z:HD_T
    lda z:FGT_TRACK
    .repeat 6
        asl
    .endrepeat
    clc
    adc z:HD_T
    sta z:HD_T                          ; this track's slot in the blob
    clc
    adc #.loword(fgt_minis_bin)
    sta a:HD_UREGS + 2
    lda #(FGT_MINI_TILES * 16)
    sta a:HD_UREGS + 5
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_HUD_UP_CH)
    sta a:$420B
    rep #$20
    .a16
    ; ---- the minimap's FGT_MINI_CELLS x FGT_MINI_CELLS cells on the text
    ; surface: 0 = blank, n = the n-th of its tiles ----------------------------
    lda z:HD_T
    clc
    adc #(FGT_MINI_TILES * 16)
    tay                                 ; the cell map's offset in the blob
    ldx #((HD_MAP_ROW * 32 + HD_MAP_COL) * 2)
    lda #FGT_MINI_CELLS
    sta z:HD_T2
@mrow:
    .a16
    .i16
    lda #FGT_MINI_CELLS
    sta z:HD_T1
@mcell:
    .a16
    .i16
    phx
    tyx
    lda f:fgt_minis_bin, x
    plx
    and #255
    beq :+
    clc
    adc #(HD_MINI_TILE - 1)
:   .a16
    .i16
    ora #::FGTT_PRIO
    sta f:ES_FGT_TXT_BUF_LONG, x
    iny
    inx
    inx
    dec z:HD_T1
    bne @mcell
    txa
    clc
    adc #((32 - FGT_MINI_CELLS) * 2)
    tax
    dec z:HD_T2
    bne @mrow
    ; ---- the fixed labels ---------------------------------------------------
    ldx #(HD_ROW1 + 5)
    ldy #.loword(::fgth_s_of6)
    jsl ::fgtt_puts_l
    ldx #(HD_ROW1 + 9)
    ldy #.loword(::fgth_s_lap)
    jsl ::fgtt_puts_l
    ldx #(HD_ROW2 + 26)
    ldy #.loword(::fgth_s_kmh)
    lda a:US_SAV + SV_OPT               ; the career's choice of unit
    and #OPT_MPH
    beq :+
    ldy #.loword(::fgth_s_mph)
:   .a16
    .i16
    jsl ::fgtt_puts_l
    sep #$20
    .a8
    lda f:US_LAPS_LONG
    rep #$20
    .a16
    and #255
    clc
    adc #'0'
    ldx #(HD_ROW1 + 15)
    jsl ::fgtt_putc_l
    ; ---- nothing drawn yet, nothing held ------------------------------------
    lda #HD_NONE
    sta a:US_HGEAR
    sta z:HD_SPEED
    sta z:HD_LAP
    sta z:HD_SEC
    sta z:HD_REV
    lda #2
    sta z:HD_DOT
    ldx #(HD_ROW1 + 17)
    ldy #.loword(::fgth_s_time)
    jsl ::fgtt_puts_l
    lda #HD_NONE                        ; (fgtt_puts used A)
    sta z:HD_HAVE + HD_C_LIGHTS
    sta z:HD_HAVE + HD_C_BADGE
    sta z:HD_HAVE + HD_C_BANNER
    sta z:HD_HAVE + HD_C_ARROW
    sta z:HD_WANT + HD_C_LIGHTS
    sta z:HD_WANT + HD_C_BADGE
    sta z:HD_WANT + HD_C_BANNER
    sta z:HD_WANT + HD_C_ARROW
    stz z:HD_FLT
    ldx #((ES_O_FGT_HUD_OAM_SPRITES - 1) * 4)
:   lda #HD_PARK
    sta a:HD_OAM + 0, x
    stz a:HD_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
    stz a:HD_OAM_HI + 0
    stz a:HD_OAM_HI + 2
    stz a:HD_OAM_HI + 4
    jmp fgpm_arm_far                    ; the pause menu's state and colours
                                        ; (fgt_pause.asm; it rtl's for us)
.popseg

; --- fgth_stage: hand one changed dynamic cell to the VBlank upload ---------
; CONTRACT fgth_stage
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       HD_WANT / HD_HAVE; fgt_cars' upload stage (UP_ROWS = 0: free)
;   out:      at most one patch staged (it lands in the coming VBlank, with
;             this frame's OAM); the cell marked as holding it
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called BEFORE fgtc_tick in the scene tick, so a HUD patch takes
;             the frame's upload and the car frames wait one frame
;   tail:     rts
fgth_stage:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgth_stage"
    lda z:UP_ROWS
    bne @out
    ldx #0
@cell:
    .a16
    .i16
    lda z:HD_WANT, x
    cmp #HD_NONE
    beq @next
    cmp z:HD_HAVE, x
    bne @stage
@next:
    .a16
    .i16
    inx
    inx
    cpx #(HD_C_ARROW + 2)
    bcc @cell
@out:
    .a16
    .i16
    rts
@stage:
    .a16
    .i16
    sta z:HD_HAVE, x
    asl
    asl
    asl                                 ; eight bytes a patch record
    tay
    lda a:fgth_patch_tab + 0, y
    sta z:UP_SRC
    lda a:fgth_patch_tab + 2, y
    sta z:UP_VADDR
    lda a:fgth_patch_tab + 4, y
    sta z:UP_ROWB
    lda #(16 * 32)                      ; the sheet is 16 tiles wide
    sta z:UP_STEP
    lda #^fgt_hud_obj_bin
    and #255
    sta z:UP_BANK
    lda a:fgth_patch_tab + 6, y
    sta z:UP_ROWS
    rts

; --- fgth_tick: the text that changed, and every HUD sprite ------------------
; TICK: ok — it draws the frame from the state the race ticks left; the clock it prints is counted in race ticks
; CONTRACT fgth_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the race state (US_PHASE, US_TIMER, US_CLOCK, US_PLACE, US_REV,
;             US_EV, US_PAUSE, US_WRONG, the cars block)
;   out:      the changed HUD cells rewritten on the text surface; OAM 0..23
;             rewritten; the dynamic cells' wanted patches updated
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  once per frame from the scene tick, after fgtr_tick
;   tail:     rts
fgth_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgth_tick"
    ; ---- lap ----------------------------------------------------------------
    sep #$20
    .a8
    lda f:US_LAPS_LONG
    rep #$20
    .a16
    and #255
    sta z:HD_T
    lda a:CAR_LAP
    bne :+
    inc a                               ; on the grid it already reads lap 1
:   .a16
    .i16
    cmp z:HD_T
    bcc :+
    lda z:HD_T                          ; past the flag it stays on the last lap
:   .a16
    .i16
    cmp z:HD_LAP
    beq :+
    sta z:HD_LAP
    clc
    adc #'0'
    ldx #(HD_ROW1 + 13)
    jsr ::fgtt_putc
:   .a16
    .i16
    ; ---- race time: m'ss"cc — the minutes and seconds only when they turn ---
    lda z:US_PAUSE
    bne @notime
    lda z:US_CLOCK + 2
    cmp z:HD_SEC
    beq :+
    sta z:HD_SEC
    lda z:US_CLOCK + 4
    clc
    adc #'0'
    ldx #(HD_ROW1 + 17)
    jsr ::fgtt_putc
    inx                                 ; past the '
    lda z:US_CLOCK + 2
    jsr fgth_two
:   .a16
    .i16
    ldx #(HD_ROW1 + 22)
    lda z:US_CLOCK + 0                  ; frames -> hundredths: * 5 / 3
    asl
    asl
    clc
    adc z:US_CLOCK + 0
    ldy #0
:   cmp #3
    bcc :+
    sbc #3
    iny
    bra :-
:   .a16
    .i16
    tya
    jsr fgth_two
@notime:
    .a16
    .i16
    ; ---- after the flag the camera orbits the car, under the trimmed HUD:
    ; the badge and the banner only (fgth_orbit_far parks the rest). (The
    ; player's place: the flag fell — not a pause menu's leaving) -----------
    lda a:CAR_PLACE
    beq :+
    jsl fgth_orbit_far
    bcc :+
    jsr fgth_badge
    jmp fgth_call
:   .a16
    .i16
    ; ---- a frame that ran TWO race ticks (PAL, one frame in five) is the
    ; dearest the game has. The sprites that only follow the picture — the
    ; speed digits, the corner arrow, the rev bar, the minimap's dots — keep
    ; the state they were given last frame (their OAM entries and cells are
    ; left as they are); the badge and the lights and banners, which answer
    ; events, are done every frame.
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne :+
    lda a:US_SHOLD                      ; ...and so are the frames in which
    ora a:US_SEASE                      ; the map is catching up with a rescue
    beq :++
:   .a16
    .i16
    jsr fgth_badge
    jmp fgth_call
:   .a16
    .i16
    jsr fgth_speed
    jsr fgth_badge
    jsr fgth_call
    jsr fgth_arrow
    jsr fgth_rev
    jsr fgth_gear
    jmp fgth_dots

.pushseg
.segment "FARCODE"
; --- fgth_orbit_far: the HUD while the camera orbits --------------------------
; From the flag to the results the race readout is only the finish's: the
; position badge, LAP n/n, the final time and the FINISH banner (fgth_tick
; still draws the badge and the banner). The speed's digits, the rev bar, the
; corner arrow and the minimap's dots (OAM 8..23) are parked every frame,
; and the text that goes with them — the gear's digit and the unit on row 2,
; the minimap's cells on rows 3..8 — is blanked one row a frame (US_ORBT
; counts the rows; not on a two-tick frame), so the flag's own frame pays for
; none of it. The cells are written and their rows marked dirty as
; fgt_text.asm's fgtt_putc / fgtt_touch_row do: a space is tile 0 with the
; current attribute. Not with US_ORBX (a test's switch: camera d's HUD).
; WIDTH-RISK: one A8 window for the row's dirty byte, a balanced sep/rep on
; both of its paths; a pha / pla pair, both A16 (2 bytes each).
; CONTRACT fgth_orbit_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_ORBX, US_ORBT, US_SUB
;   out:      C set: the HUD is the orbit's (OAM 8..23 parked, a row of text
;             blanked); C clear (US_ORBX): nothing done
;   clobbers: A, X, N, Z, C, HD_T
;   assumes:  called with jsl from fgth_tick after the player's flag
;   tail:     rtl
fgth_orbit_far:
    .a16
    .i16
    lda a:US_ORBX
    beq :+
    clc
    rtl
:   .a16
    .i16
    lda #HD_PARK
    ldx #(8 * 4)
:   sta a:HD_OAM, x
    inx
    inx
    inx
    inx
    cpx #(24 * 4)
    bcc :-
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne @done                           ; (a two-tick frame: the next one)
    ldx a:US_ORBT
    cpx #(fgth_trim_end - fgth_trim_tab)
    bcs @done                           ; every row blanked
    lda f:fgth_trim_tab + 2, x
    sta z:HD_T                          ; cells in the run
    lda f:fgth_trim_tab, x              ; its first cell
    pha
    asl
    tax
    lda z:FGTT_ATTR                     ; a space: tile 0
@cell:
    .a16
    .i16
    sta f:ES_FGT_TXT_BUF_LONG, x
    inx
    inx
    dec z:HD_T
    bne @cell
    pla
    .repeat 5
        lsr                             ; the cell's row
    .endrepeat
    tax
    sep #$20
    .a8
    lda f:ES_FGT_TXT_DIRTY_LONG, x
    bne @dirty
    lda #1
    sta f:ES_FGT_TXT_DIRTY_LONG, x
    rep #$20
    .a16
    inc z:FGTT_PEND
    bra @next
@dirty:
    .a8
    .i16
    rep #$20
    .a16
@next:
    .a16
    .i16
    lda a:US_ORBT
    clc
    adc #4
    sta a:US_ORBT
@done:
    .a16
    .i16
    sec
    rtl
; the runs of text the orbit blanks: (first cell, cells), a row each
fgth_trim_tab:
    .word HD_GEAR_CELL, HD_ROW2 + 30 - HD_GEAR_CELL     ; the gear, the unit
    .repeat ::FGT_MINI_CELLS, r
        .word (HD_MAP_ROW + r) * 32 + HD_MAP_COL, ::FGT_MINI_CELLS
    .endrepeat
fgth_trim_end:
.assert HD_GEAR_CELL < HD_ROW2 + 26 && HD_ROW2 + 26 + 4 <= HD_ROW2 + 30, error, "fgt_hud: the orbit's trim misses the unit's label"
.popseg

; fgth_gear: the gear's digit, when it changes. In/out A16 I16.
fgth_gear:
    .a16
    .i16
    lda z:US_GEAR
    cmp a:US_HGEAR
    bne :+
    rts
:   .a16
    .i16
    sta a:US_HGEAR
    clc
    adc #'0'
    ldx #HD_GEAR_CELL
    jmp ::fgtt_putc

; fgth_two: A = 0..99 -> two digits at cell X; X = the cell after. In/out A16
; I16.
fgth_two:
    .a16
    .i16
    ldy #0
:   cmp #10
    bcc :+
    sbc #10
    iny
    bra :-
:   .a16
    .i16
    pha
    tya
    clc
    adc #'0'
    jsr ::fgtt_putc
    pla
    clc
    adc #'0'
    jmp ::fgtt_putc

; --- fgth_speed: the speed in three digit sprites, when it changes ----------
; km/h = speed * 60 / 256 (a texel is a quarter of a metre at 60 frames a
; second... near enough: the number is the game's, and it is consistent).
; In/out A16 I16.
fgth_speed:
    .a16
    .i16
    lda a:CAR_SPD
    asl
    asl
    asl
    asl
    sec
    sbc a:CAR_SPD                       ; * 15
    .repeat 6
        lsr                             ; / 64
    .endrepeat
    sta z:HD_T
    lda a:US_SAV + SV_OPT
    and #OPT_MPH
    beq :+
    lda z:HD_T                          ; mph = km/h * 159 / 256 (under 410 km/h
    .repeat 5                           ; the product fits a word)
        asl
    .endrepeat
    sta z:HD_T1                         ; * 32
    asl
    asl
    clc
    adc z:HD_T1                         ; * 160
    sec
    sbc z:HD_T                          ; * 159
    xba
    and #255
    sta z:HD_T
:   .a16
    .i16
    lda z:HD_T
    cmp z:HD_SPEED
    bne :+
    rts
:   .a16
    .i16
    sta z:HD_SPEED
    ldy #0
:   cmp #100
    bcc :+
    sbc #100
    iny
    bra :-
:   .a16
    .i16
    sty z:HD_T                          ; hundreds
    ldy #0
:   cmp #10
    bcc :+
    sbc #10
    iny
    bra :-
:   .a16
    .i16
    sty z:HD_T1                         ; tens
    ; ---- ones: always drawn -------------------------------------------------
    ldx #(10 * 4)
    ldy #228
    jsr fgth_digit
    ; ---- tens: blank when the number is under 10 ----------------------------
    lda z:HD_T
    ora z:HD_T1
    beq @notens
    lda z:HD_T1
    ldx #(9 * 4)
    ldy #215
    jsr fgth_digit
    bra @hund
@notens:
    .a16
    .i16
    lda #HD_PARK
    sta a:HD_OAM + 9 * 4
@hund:
    .a16
    .i16
    lda z:HD_T
    beq @nohund
    ldx #(8 * 4)
    ldy #202
    jmp fgth_digit
@nohund:
    .a16
    .i16
    lda #HD_PARK
    sta a:HD_OAM + 8 * 4
    rts

; fgth_digit: A = 0..9, X = the sprite's OAM offset, Y = its screen x.
; In/out A16 I16. Clobbers A.
fgth_digit:
    .a16
    .i16
    cmp #8
    bcc :+
    adc #(16 - 8 - 1)                   ; 8 and 9 sit two tile rows down
:   .a16
    .i16
    asl
    clc
    adc #(FGT_ROBJ_DIGITS | HD_ATTR)
    sta a:HD_OAM + 2, x
    tya
    ora #(HD_DIGIT_Y << 8)
    sta a:HD_OAM + 0, x
    rts

; --- fgth_badge: the position badge -----------------------------------------
; In/out A16 I16.
fgth_badge:
    .a16
    .i16
    lda z:US_PLACE
    clc
    adc #(HD_P_POS - 1)
    sta z:HD_WANT + HD_C_BADGE
    ; the cell holds the LAST place's tiles until the new patch has its turn
    ; at the upload stage, and the patch lands whole in one VBlank: the badge
    ; stays up through a change (it used to blank for the frames between —
    ; audit-2 N3). It hides only before its cell has ever been filled.
    lda z:HD_HAVE + HD_C_BADGE
    cmp #HD_NONE
    beq @hide
    lda #(8 | (4 << 8))
    sta a:HD_OAM + 6 * 4
    lda #((8 + 16) | (4 << 8))
    sta a:HD_OAM + 7 * 4
    lda #(FGT_ROBJ_BADGE | HD_ATTR)
    sta a:HD_OAM + 6 * 4 + 2
    lda #((FGT_ROBJ_BADGE + 2) | HD_ATTR)
    sta a:HD_OAM + 7 * 4 + 2
    rts
@hide:
    .a16
    .i16
    lda #HD_PARK
    sta a:HD_OAM + 6 * 4
    sta a:HD_OAM + 7 * 4
    rts

; --- fgth_call: the start lights, then the banners ---------------------------
; OAM 0..5 belong to whichever is showing; a pause shows its banner even on
; the grid (the lights come back with the race). In/out A16 I16.
; WIDTH-RISK: one A8 store for the hi-table byte on each path, a balanced
; sep/rep around it.
fgth_call:
    .a16
    .i16
    lda z:US_EV
    and #EV_FINAL
    beq :+
    lda #HD_FINAL_SHOW
    sta z:HD_FLT
:   .a16
    .i16
    lda z:HD_FLT
    beq :+
    dec z:HD_FLT
:   .a16
    .i16
    lda z:US_PAUSE                      ; paused (the grid too): the PAUSE
    bne @banner                         ; banner over the pause menu's panel
    lda z:US_PHASE
    beq @grid
    cmp #1
    bne @banner
    lda z:US_CLOCK + 2
    ora z:US_CLOCK + 4
    bne @banner
    ; ---- the first second of the race: every gantry green -------------------
    lda #(FGT_ROBJ_LIGHTS_A | HD_ATTR)
    sta z:HD_T
    sta z:HD_T1
    sta z:HD_T2
    bra @lights
@grid:
    .a16
    .i16
    ; ---- the grid: a gantry turns red as each of the last seconds begins ----
    lda #(FGT_ROBJ_LIGHTS_A | HD_ATTR)
    sta z:HD_T
    sta z:HD_T1
    sta z:HD_T2
    lda z:US_TIMER
    cmp #(3 * 60)
    bcs @lights
    ldx #(FGT_ROBJ_LIGHTS_B | HD_ATTR)
    stx z:HD_T
    cmp #(2 * 60)
    bcs @lights
    stx z:HD_T1
    cmp #(1 * 60)
    bcs @lights
    stx z:HD_T2
    lda #HD_P_GREEN                     ; cell A is out of sight: fetch green
    sta z:HD_WANT + HD_C_LIGHTS
@lights:
    .a16
    .i16
    lda z:HD_T
    sta a:HD_OAM + 0 * 4 + 2
    lda z:HD_T1
    sta a:HD_OAM + 1 * 4 + 2
    lda z:HD_T2
    sta a:HD_OAM + 2 * 4 + 2
    lda #(HD_LIGHT_X | (HD_LIGHT_Y << 8))
    sta a:HD_OAM + 0 * 4
    lda #((HD_LIGHT_X + HD_LIGHT_DX) | (HD_LIGHT_Y << 8))
    sta a:HD_OAM + 1 * 4
    lda #((HD_LIGHT_X + 2 * HD_LIGHT_DX) | (HD_LIGHT_Y << 8))
    sta a:HD_OAM + 2 * 4
    lda #HD_PARK
    sta a:HD_OAM + 3 * 4
    sta a:HD_OAM + 4 * 4
    sta a:HD_OAM + 5 * 4
    sep #$20
    .a8
    lda #((2 << 0) | (2 << 2) | (2 << 4))       ; sprites 0..2 are 32 x 32
    sta a:HD_OAM_HI + 0
    rep #$20
    .a16
    rts
@banner:
    .a16
    .i16
    sep #$20
    .a8
    stz a:HD_OAM_HI + 0                 ; sprites 0..3 small again
    rep #$20
    .a16
    ; ---- which banner, if any ------------------------------------------------
    ldx #HD_P_PAUSE
    lda z:US_PAUSE
    bne @want
    ldx #HD_P_FINISH
    lda z:US_PHASE
    cmp #2
    bcs @want
    ; (new tracks) OFF COURSE, on a strict layout: the player's car has been
    ; moving FGT_STRICT_WARN ticks without a waypoint (US_LOSTWARN is $FFFF
    ; on any other layout: never). It has the cell WRONG WAY has, and comes
    ; first — a car off the course is told so whichever way it faces
    ldx #HD_P_OFFC
    lda a:CAR_LOST
    cmp a:US_LOSTWARN
    bcs @blink
    ldx #HD_P_WRONG
    lda z:US_WRONG
    cmp #FGT_WRONG_HOLD
    bcc :+
@blink:
    .a16
    .i16
    lda z:US_TICKS
    and #16
    beq @want                           ; ...blinking
    bra @none
:   .a16
    .i16
    ldx #HD_P_FINAL
    lda z:HD_FLT
    bne @want
@none:
    .a16
    .i16
    ldx #HD_NONE
@want:
    .a16
    .i16
    cpx #HD_NONE
    beq @hide
    stx z:HD_WANT + HD_C_BANNER
    cpx z:HD_HAVE + HD_C_BANNER
    bne @hide                           ; its tiles land next VBlank
    ; ---- n sprites, centred ---------------------------------------------------
    txa
    asl
    asl
    asl
    tay
    lda a:fgth_patch_tab + 4, y         ; bytes per row = tiles * 32
    .repeat 6
        lsr                             ; sprites = tiles / 2
    .endrepeat
    sta z:HD_T                          ; n
    asl
    asl
    asl                                 ; n * 8
    eor #$FFFF
    sec
    adc #128                            ; x of the first: 128 - n * 8
    ora #(HD_BANNER_Y << 8)
    ldy z:US_PAUSE                      ; (Y is free: the record is read)
    beq :+
    eor #((HD_BANNER_Y ^ HD_PAUSE_Y) << 8)   ; PAUSE: on the menu's panel
:   .a16
    .i16
    sta z:HD_T1
    lda #(FGT_ROBJ_BANNER | HD_ATTR)
    sta z:HD_T2
    ldx #0
@bs:
    .a16
    .i16
    lda z:HD_T
    beq @bpark
    dec z:HD_T
    lda z:HD_T1
    sta a:HD_OAM + 0, x
    clc
    adc #16
    sta z:HD_T1
    lda z:HD_T2
    sta a:HD_OAM + 2, x
    inc a
    inc a
    sta z:HD_T2
    bra @bnext
@bpark:
    .a16
    .i16
    lda #HD_PARK
    sta a:HD_OAM + 0, x
@bnext:
    .a16
    .i16
    inx
    inx
    inx
    inx
    cpx #(6 * 4)
    bcc @bs
    rts
@hide:
    .a16
    .i16
    lda #HD_PARK
    sta a:HD_OAM + 0 * 4
    sta a:HD_OAM + 1 * 4
    sta a:HD_OAM + 2 * 4
    sta a:HD_OAM + 3 * 4
    sta a:HD_OAM + 4 * 4
    sta a:HD_OAM + 5 * 4
    rts

; --- fgth_arrow: the corner ahead, off the racing line ------------------------
; The line's own heading HD_ARROW_NEAR waypoints on, against its heading
; HD_ARROW_SPAN further: which way the road turns there and how hard. One
; 16x16 sprite, three strengths a side; nothing on a straight, on the grid,
; under the start lights, while paused or after the flag. In/out A16 I16.
fgth_arrow:
    .a16
    .i16
    lda z:US_PAUSE
    bne @hide                           ; (the PAUSE banner hangs there)
    lda z:US_PHASE
    cmp #1
    bne @hide
    lda z:US_CLOCK + 2
    ora z:US_CLOCK + 4
    beq @hide                           ; the lights still hang there
    lda a:CAR_WP
    clc
    adc #HD_ARROW_NEAR
    jsr fgtr_wp_rec
    lda f:fgt_paths_bin + 4, x
    and #255
    sta z:HD_T
    lda a:CAR_WP
    clc
    adc #(HD_ARROW_NEAR + HD_ARROW_SPAN)
    jsr fgtr_wp_rec
    lda f:fgt_paths_bin + 4, x
    and #255
    sec
    sbc z:HD_T
    and #255                            ; the turn, 256ths, clockwise
    ldy #3                              ; right-hand patches follow the left
    cmp #128
    bcc :+
    eor #255
    inc a                               ; anticlockwise: a left-hander
    ldy #0
:   .a16
    .i16
    cmp #HD_ARROW_1
    bcc @hide
    cmp #HD_ARROW_2
    bcc @set
    iny
    cmp #HD_ARROW_3
    bcc @set
    iny
@set:
    .a16
    .i16
    tya
    clc
    adc #HD_P_ARROW
    sta z:HD_WANT + HD_C_ARROW
    cmp z:HD_HAVE + HD_C_ARROW
    beq :+
    ; its new tiles land next VBlank. An arrow that is UP stays up on its old
    ; tiles until they do (it used to blink off for the frame between —
    ; audit-3 A3); one that is off comes on only with its own.
    lda a:HD_OAM + 17 * 4
    cmp #HD_PARK
    beq @hide
    rts
:   .a16
    .i16
    lda #(HD_ARROW_X | (HD_ARROW_Y << 8))
    sta a:HD_OAM + 17 * 4
    lda #(FGT_ROBJ_ARROW | HD_ATTR)
    sta a:HD_OAM + 17 * 4 + 2
    rts
@hide:
    .a16
    .i16
    lda #HD_PARK
    sta a:HD_OAM + 17 * 4
    rts

; --- fgth_rev: the rev bar — twelve segments, two a sprite ------------------
; In/out A16 I16.
fgth_rev:
    .a16
    .i16
    lda z:US_REV
    cmp z:HD_REV
    bne :+
    rts                                 ; the bar is already right
:   .a16
    .i16
    sta z:HD_REV
    inc a
    lsr
    sta z:HD_T                          ; segments lit, 0..12
    ldx #0
    ldy #0
@seg:
    .a16
    .i16
    lda z:HD_T
    beq @off
    cmp #2
    bcs @two
    stz z:HD_T
    lda a:fgth_rev_zone, y
    bra @put
@two:
    .a16
    .i16
    sbc #2
    sta z:HD_T
    lda a:fgth_rev_zone, y
    inc a
    inc a
    bra @put
@off:
    .a16
    .i16
    lda #(HD_REV_BASE + FGT_HUD_REV_OFF)
@put:
    .a16
    .i16
    ora #HD_ATTR
    sta a:HD_OAM + 11 * 4 + 2, x
    lda a:fgth_rev_x, y
    sta a:HD_OAM + 11 * 4 + 0, x
    inx
    inx
    inx
    inx
    iny
    iny
    cpy #(6 * 2)
    bcc @seg
    rts

; --- fgth_dots: a dot per car on the minimap --------------------------------
; The map's pixel is (the world texel - the layout's origin) x its multiplier
; >> 8 (US_MMUL / US_MMOX / US_MMOY: fgtr_lparam, from the layout's record;
; the first circuits' 3, 0, 0 is the 4096-texel world in 48 px, as it always
; was; a new circuit is shown as large as fits — tools/fgt/tracks_convert.py
; mini_params, and pack.py mini_shrink draws the line the same way). The
; player's dot (OAM 18, in front of the rivals') moves every frame; the rivals
; take turns, one a frame — a dot moves a pixel in about a second.
; (new tracks, phase 2: the body is far code — it was 77 bytes of ROM0.)
; In/out A16 I16.
fgth_dots:
    .a16
    .i16
    jsl fgth_dots_far
    rts

.pushseg
.segment "FARCODE"
fgth_dots_far:
    .a16
    .i16
    ldx #0
    ldy #0
    jsr fgth_dot
    ldx z:HD_DOT
    txa
    asl
    tay                                 ; car * 4: its OAM entry in the dots
    jsr fgth_dot
    lda z:HD_DOT
    inc a
    inc a
    cmp #FGT_CAR_STRIDE
    bcc :+
    lda #2
:   .a16
    .i16
    sta z:HD_DOT
    rtl

; fgth_dot: X = car * 2, Y = car * 4. In/out A16 I16. Clobbers A.
fgth_dot:
    .a16
    .i16
    lda a:CAR_Y, x
    sec
    sbc a:US_MMOY
    jsr fgth_dot_px
    clc
    adc #(HD_MAP_Y - 3 - 1)             ; the dot's centre; OAM y draws a line on
    xba
    sta z:HD_T
    lda a:CAR_X, x
    sec
    sbc a:US_MMOX
    jsr fgth_dot_px
    clc
    adc #(HD_MAP_X - 3)
    ora z:HD_T
    sta a:HD_OAM + 18 * 4 + 0, y
    lda #(FGT_ROBJ_DOT_RIVAL | HD_ATTR)
    cpx #0
    bne :+
    lda #(FGT_ROBJ_DOT_PLAYER | HD_ATTR)
:   .a16
    .i16
    sta a:HD_OAM + 18 * 4 + 2, y
    rts

; fgth_dot_px: A = texels from the map's origin -> the map's pixel, 0..47 (a
; car outside a zoomed map — off the course by more than its margin — is held
; at the map's last pixel). The multiplier is 3..6: added up.
; WIDTH-RISK: stack balance — PHY, PHA and two PLY, all A16/I16 (2 bytes each)
; In/out A16 I16. Clobbers A; X, Y kept.
fgth_dot_px:
    .a16
    .i16
    and #FGT_WORLD_MASK
    phy
    pha
    ldy a:US_MMUL
    lda #0
@add:
    .a16
    .i16
    clc
    adc 1, s
    dey
    bne @add
    ply                                 ; (drops the pushed texels)
    ply
    xba
    and #255
    cmp #(FGT_MINI_CELLS * 8)
    bcc :+
    lda #(FGT_MINI_CELLS * 8 - 1)
:   .a16
    .i16
    rts
.popseg

; --- tables ------------------------------------------------------------------
; A patch: its source in the HUD sheet, its VRAM word address, bytes per tile
; row, tile rows.
.macro HD_PATCH sheet_tile, vram_tile, tiles_w, tiles_h
    .word .loword(fgt_hud_obj_bin) + (sheet_tile) * 32
    .word ES_V_FGT_OBJ_CHR + (vram_tile) * 16
    .word (tiles_w) * 32
    .word tiles_h
.endmacro
fgth_patch_tab:
    HD_PATCH FGT_HUD_LIGHTS_GREEN, FGT_ROBJ_LIGHTS_A, 4, 4
    HD_PATCH FGT_HUD_POS_1, FGT_ROBJ_BADGE, 4, 2
    HD_PATCH FGT_HUD_POS_2, FGT_ROBJ_BADGE, 4, 2
    HD_PATCH FGT_HUD_POS_3, FGT_ROBJ_BADGE, 4, 2
    HD_PATCH FGT_HUD_POS_4, FGT_ROBJ_BADGE, 4, 2
    HD_PATCH FGT_HUD_POS_5, FGT_ROBJ_BADGE, 4, 2
    HD_PATCH FGT_HUD_POS_6, FGT_ROBJ_BADGE, 4, 2
    HD_PATCH FGT_HUD_BANNER_PAUSE, FGT_ROBJ_BANNER, 8, 2
    HD_PATCH FGT_HUD_BANNER_FINAL_LAP, FGT_ROBJ_BANNER, 12, 2
    HD_PATCH FGT_HUD_BANNER_WRONG_WAY, FGT_ROBJ_BANNER, 12, 2
    HD_PATCH FGT_HUD_BANNER_FINISH, FGT_ROBJ_BANNER, 10, 2
    HD_PATCH FGT_HUD_ARROW_L1, FGT_ROBJ_ARROW, 2, 2
    HD_PATCH FGT_HUD_ARROW_L2, FGT_ROBJ_ARROW, 2, 2
    HD_PATCH FGT_HUD_ARROW_L3, FGT_ROBJ_ARROW, 2, 2
    HD_PATCH FGT_HUD_ARROW_R1, FGT_ROBJ_ARROW, 2, 2
    HD_PATCH FGT_HUD_ARROW_R2, FGT_ROBJ_ARROW, 2, 2
    HD_PATCH FGT_HUD_ARROW_R3, FGT_ROBJ_ARROW, 2, 2
    HD_PATCH FGT_HUD_BANNER_OFF_COURSE, FGT_ROBJ_BANNER, 12, 2
.assert (* - fgth_patch_tab) / 8 = HD_P_OFFC + 1, error, "fgt_hud: OFF COURSE is not patch HD_P_OFFC"
; the rev bar: each sprite's one-segment tile (two segments = + 2), and its
; place on screen. The sheet's last two rows sit at FGT_ROBJ_HUD14.
HD_REV_BASE = FGT_ROBJ_HUD14 - 224
fgth_rev_zone:
    .word HD_REV_BASE + FGT_HUD_REV_G1, HD_REV_BASE + FGT_HUD_REV_G1
    .word HD_REV_BASE + FGT_HUD_REV_G1, HD_REV_BASE + FGT_HUD_REV_Y1
    .word HD_REV_BASE + FGT_HUD_REV_Y1, HD_REV_BASE + FGT_HUD_REV_R1
fgth_rev_x:
    .repeat 6, I
        .word (76 + I * 16) | (HD_REV_Y << 8)
    .endrepeat
