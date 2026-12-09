; =============================================================================
; fgt_fx.asm — SUPERFORGE GT: smoke, dust and sparks
; =============================================================================
; Scene-scoped (included inside the race scope, after fgt_race.asm,
; fgt_snd.asm, fgt_cars.asm and fgt_hud.asm).
FX_N    = 4
FX_X    = ES_FGT_FX_P + 0 * FX_N * 2
FX_Y    = ES_FGT_FX_P + 1 * FX_N * 2
FX_AGE  = ES_FGT_FX_P + 2 * FX_N * 2    ; age (low byte) | type (high byte)
.assert ES_FGT_FX_P_SIZE = 3 * FX_N * 2, error, "fgt_fx: the particle claim is not three arrays of FX_N words"
.assert ES_FGT_FX_P + ES_FGT_FX_P_SIZE <= (1 << 13), error, "fgt_fx: the particles left the low-RAM mirror — they are addressed with DB=0"
.assert ES_O_FGT_FX_OAM_SPRITES = FX_N, error, "fgt_fx: the OAM claim is not one sprite a particle"
.assert (ES_O_FGT_FX_OAM & 3) = 0, error, "fgt_fx: the OAM block must start on a hi-table byte"
XD_NEXT = ES_FGT_FXD + 0
XD_CAD  = ES_FGT_FXD + 2
XD_T    = ES_FGT_FXD + 4
XD_SIDE = ES_FGT_FXD + 6
.assert XD_SIDE + 2 - ES_FGT_FXD = ES_FGT_FXD_SIZE, error, "fgt_fx: the state layout does not fill its claim"
.assert ES_FGT_FXD + ES_FGT_FXD_SIZE <= (1 << 13), error, "fgt_fx: its state left the low-RAM mirror — it is addressed with DB=0"

FX_FREE   = (1 << 16) - 1
; TICK: ok — a puff's life on screen: a look, timed in frames on purpose
FX_LIFE   = 16                          ; frames: four pictures, four frames each
; TICK: ok — how thick the smoke is: a look, timed in frames on purpose
FX_EVERY  = 4                           ; frames between two puffs
FX_SMOKE  = 0
FX_DUST   = 1
FX_SPARK  = 2
FX_CONE   = 3                           ; (new tracks) a knocked cone, tumbling
FX_SPLASH = 4                           ; (playtest 1) water thrown up round a car
                                        ; that went in (fgt_water.asm), in OBJ
                                        ; palette 7 (fgtx_base's palette bit)
FX_WHEEL  = 11                          ; the rear wheels, pixels off the centre line
FX_BORN_Y = FGT_CAR_LINE - 6
FX_SLOW   = 1 << 7                      ; half a texel a frame: slower makes nothing
FX_LAUNCH = 3 << 7                      ; wheelspin off the line lasts to here
FX_OAM    = ES_OAM_SHADOW + ES_O_FGT_FX_OAM * 4
FX_OAM_HI = ES_OAM_SHADOW + 128 * 4 + ES_O_FGT_FX_OAM / 4
FX_PARK   = 240 << 8
FX_ATTR   = (6 << 9) | (2 << 12)        ; OBJ palette 6, priority 2

; --- the near entry of fgtx_arm: run once, at the race's enter, so
; the body is in the far code bank (FARCODE, vendor/rom/exhirom_6m.cfg),
; behind a jsl: the same registers and widths in and out, and the contract
; the body's.
; CONTRACT fgtx_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      every particle free, its sprite parked and small
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgtx_arm:
    .a16
    .i16
    jsl fgtx_arm_far
    rts

.pushseg
.segment "FARCODE"
; --- fgtx_arm: no particles (scene enter) ------------------------------------
; CONTRACT fgtx_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      every particle free, its sprite parked and small
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rtl (behind fgtx_arm, a jsl away)
fgtx_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtx_arm"
    ldx #((FX_N - 1) * 2)
:   lda #FX_FREE
    sta a:FX_AGE, x
    stz a:FX_X, x
    stz a:FX_Y, x
    dex
    dex
    bpl :-
    ldx #((FX_N - 1) * 4)
:   lda #FX_PARK
    sta a:FX_OAM + 0, x
    stz a:FX_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
    sep #$20
    .a8
    stz a:FX_OAM_HI                     ; four sprites: small, x bit 8 clear
    rep #$20
    .a16
    stz a:XD_NEXT
    stz a:XD_CAD
    stz a:XD_SIDE
    rtl
.popseg

; --- fgtx_tick: born, moved, drawn -------------------------------------------
; TICK: ok — cosmetic particles in screen space; nothing in the race reads them
; CONTRACT fgtx_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_EV, US_SLIP, US_PHASE, US_PAUSE, car 0
;   out:      the particles advanced one frame; their eight OAM entries
;             rewritten
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  once per frame from the scene tick, after fgtr_tick
;   tail:     rts
fgtx_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtx_tick"
    lda z:US_PAUSE
    beq :+
    rts                                 ; paused: the puffs hang where they are
:   .a16
    .i16
    ; ---- sparks: two at once, where the car is ------------------------------
    lda z:US_EV
    and #(EV_WALL | EV_CONTACT)
    beq @puff
    ldy #FX_SPARK
    jsr fgtx_born
    ldy #FX_SPARK
    jsr fgtx_born
@puff:
    .a16
    .i16
    ; ---- smoke or dust from the rear wheels, on a cadence -------------------
    inc a:XD_CAD
    lda a:XD_CAD
    cmp #FX_EVERY
    bcc @move
    lda z:US_PHASE
    cmp #1
    bne @move                           ; on the grid nothing turns; after the
                                        ; flag the camera orbits the car, and a
                                        ; puff is born at the rear wheels as
                                        ; seen from behind
    lda a:CAR_SPD
    cmp #FX_SLOW
    bcc @launch
    lda a:CAR_SURF
    cmp #SURF_GRASS
    bcc :+
    ldy a:US_PHYS + PF_OFFFX            ; (FX_DUST; new tracks: on ice the
    bra @born                           ; shoulder is snow — the white spray)
:   .a16
    .i16
    lda z:US_SLIP
    cmp a:US_PHYS + PF_SMOKE            ; (FGSN_SQUEAL_SLIP; ice: its spray)
    bcc @launch
    ldy #FX_SMOKE
    bra @born
@launch:
    .a16
    .i16
    ; wheelspin: full throttle and barely moving yet
    lda a:CAR_SPD
    cmp #FX_LAUNCH
    bcs @move
    lda a:CAR_CTL
    and #CTL_GAS
    beq @move
    lda a:CAR_SURF
    cmp #SURF_GRASS
    bcs @move
    ldy #FX_SMOKE
@born:
    .a16
    .i16
    stz a:XD_CAD
    jsr fgtx_born
@move:
    .a16
    .i16
    ; ---- the road carries them down the screen at the car's speed ----------
    lda a:CAR_SPD
    xba
    and #255
    clc
    adc #1
    sta a:XD_T                          ; pixels a frame
    ldx #((FX_N - 1) * 2)
    ldy #((FX_N - 1) * 4)
@p:
    .a16
    .i16
    lda a:FX_AGE, x
    cmp #FX_FREE
    beq @gone
    inc a
    sta a:FX_AGE, x
    and #255
    cmp #FX_LIFE
    bcs @free
    lda a:FX_Y, x
    clc
    adc a:XD_T
    cmp #224
    bcs @free
    sta a:FX_Y, x
    ; a slow sideways drift, outward: even slots left, odd slots right
    lda a:FX_AGE, x
    lsr
    bcc @draw                           ; every other frame
    txa
    and #2
    bne :+
    dec a:FX_X, x
    bra @draw
:   .a16
    .i16
    inc a:FX_X, x
@draw:
    .a16
    .i16
    lda a:FX_Y, x
    xba
    ora a:FX_X, x
    sta a:FX_OAM + 0, y
    lda a:FX_AGE, x
    lsr
    and #6                              ; the picture: (age / 4) * 2 tiles
    sta a:XD_SIDE + 0                   ; (scratch: restored below)
    lda a:FX_AGE, x
    xba
    and #7                              ; (the type: 0..FX_SPLASH)
    asl
    phx
    tax
    lda a:fgtx_base, x
    plx
    clc
    adc a:XD_SIDE
    ora #FX_ATTR
    sta a:FX_OAM + 2, y
    bra @next
@free:
    .a16
    .i16
    lda #FX_FREE
    sta a:FX_AGE, x
@gone:
    .a16
    .i16
    lda #FX_PARK
    sta a:FX_OAM + 0, y
@next:
    .a16
    .i16
    dey
    dey
    dey
    dey
    dex
    dex
    bpl @p
    rts

; fgtx_born: Y = the type. Takes the next slot round-robin (the oldest puff
; gives way), alternating rear wheels. In/out A16 I16. Clobbers A, X.
fgtx_born:
    .a16
    .i16
    ldx a:XD_NEXT
    tya
    xba
    sta a:FX_AGE, x                     ; age 0, this type
    lda #FX_BORN_Y
    sta a:FX_Y, x
    txa
    and #2
    bne :+
    lda #(128 - FX_WHEEL - 8)
    bra @x
:   .a16
    .i16
    lda #(128 + FX_WHEEL - 8)
@x:
    .a16
    .i16
    sta a:FX_X, x
    txa
    inc a
    inc a
    and #((FX_N - 1) * 2)
    sta a:XD_NEXT
    rts

; the first tile of each type's four pictures
fgtx_base:
    .word FGT_ROBJ_FX + FGT_FX_SMOKE_0, FGT_ROBJ_FX + FGT_FX_DUST_0
    ; (new tracks) the fourth type is the tumbling cone (fgt_cones.asm bears
    ; it): the sheet's CONE cells (the unused exhaust FLAME's, redrawn)
    .word FGT_ROBJ_FX + FGT_FX_SPARKS_0, FGT_ROBJ_FX + FGT_FX_CONE_0
    ; (playtest 1) the fifth, the water splash: its frames in the blank cells
    ; beside digits 8/9 (tools/fgt/pack.py ROBJ SPLASH), and bit 9 — the
    ; palette field's low bit — which FX_ATTR's palette 6 ORs up to 7
    .word FGT_ROBJ_SPLASH + FGT_FX_SPLASH_0 + (1 << 9)
.assert FGT_FX_SPLASH_1 = FGT_FX_SPLASH_0 + 2 && FGT_FX_SPLASH_3 = FGT_FX_SPLASH_0 + 6, error, "fgt_fx: the splash's four frames are not consecutive 16x16 cells"
.assert (FX_ATTR | (1 << 9)) = ((7 << 9) | (2 << 12)), error, "fgt_fx: the splash's palette is not OBJ palette 7"
.assert ES_C_FGT_PM_PAL = 128 + 7 * 16, error, "fgt_fx: OBJ palette 7 is not the panels' palette the splash is drawn in"
