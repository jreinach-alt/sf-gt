; =============================================================================
; fgt_show.asm — SUPERFORGE GT: the showroom turntable
; =============================================================================
; Scene-scoped (included inside the menu scope). The including ROM supplies
; the showroom frames (the fgt_show claim) and fgt_car_paints_bin at global
; scope.
;
; The frames are NOT the race's. The race draws a car from 32 degrees above;
; the showroom's backdrops are drawn from 9 degrees above, and a from-above
; car on a from-the-side turntable both looks wrong and hangs over the panel
; below it. This is a set of its own (art/fgt/cars/showroom): 33 angles a car
; from the backdrop's camera, 64 x 32, standing on the turntable's centre.
FGSH_NONE  = 255                        ; no car on the turntable
FGSH_X     = FGT_SHOW_SCREEN_X          ; the car's ground point on screen: the
FGSH_Y     = FGT_SHOW_SCREEN_Y          ; centre of the turntable in the backdrop
.assert FGT_SHOW_ROWS = 4 && FGT_SHOW_ANCHOR_X = 32, error, "fgt_show: the frame is not two 32x32 sprites about its anchor seam"
; TICK: ok — the turntable's turn rate is a look, not a game rate
FGSH_TURN  = 4                          ; frames per angle step (a power of two)

SH_MODEL = ES_FGT_SH + 0                ; the car shown (FGSH_NONE: nothing)
SH_PAINT = ES_FGT_SH + 2
SH_ANGLE = ES_FGT_SH + 4                ; 0..63
SH_HAVE  = ES_FGT_SH + 6                ; the frame in the slot (angle | flip)
SH_ROWS  = ES_FGT_SH + 8                ; tile rows staged for VBlank
SH_SRC   = ES_FGT_SH + 10
SH_BANK  = ES_FGT_SH + 12
SH_VADDR = ES_FGT_SH + 14
SH_PALP  = ES_FGT_SH + 16               ; non-zero: the palette is to be written
SH_T     = ES_FGT_SH + 18
SH_NCNT  = ES_FGT_SH + 20               ; the VBlank hook's row counter
SH_FLIP  = ES_FGT_SH + 22
.assert SH_FLIP + 2 - ES_FGT_SH = ES_FGT_SH_SIZE, error, "fgt_show: the state layout does not fill its DP claim"
.assert ES_O_FGT_SH_OAM = 0, error, "fgt_show: the OAM block must start at slot 0"
FGSH_REGS   = $4300 + ES_H_FGT_SHQ_CH * 16
FGSH_OAM    = ES_OAM_SHADOW
FGSH_OAM_HI = ES_OAM_SHADOW + 128 * 4
FGSH_ROWB   = 8 * 32                    ; bytes per tile row of a 64-px frame
FGSH_NOFRAME = (1 << 16) - 1

; --- fgsh_arm: an empty turntable (scene enter / reload) ---------------------
; CONTRACT fgsh_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      nothing shown, nothing pending, OBSEL written
;   clobbers: A, X, N, Z, C
;   assumes:  forced blank and the NMI masked
;   tail:     rts
fgsh_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsh_arm"
    lda #FGSH_NONE
    sta z:SH_MODEL
    stz z:SH_PAINT
    stz z:SH_ANGLE
    lda #FGSH_NOFRAME
    sta z:SH_HAVE
    stz z:SH_ROWS
    stz z:SH_PALP
    sep #$20
    .a8
    lda #((3 << 5) | ES_V_FGT_SH_CHR_OBSEL_BASE)
    sta a:$2101                         ; OBSEL: 16x16 + 32x32
    rep #$20
    .a16
    ; fall through
; --- fgsh_disarm: park this feature's sprites --------------------------------
; CONTRACT fgsh_disarm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the feature's OAM entries parked off screen, small
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgsh_disarm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsh_disarm"
    ldx #((ES_O_FGT_SH_OAM_SPRITES - 1) * 4)
:   lda #(240 << 8)
    sta a:FGSH_OAM + 0, x
    stz a:FGSH_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
    stz a:FGSH_OAM_HI + 0               ; sprites 0..7: small, x bit 8 clear
    rts

; --- fgsh_set: put a car on the turntable ------------------------------------
; CONTRACT fgsh_set
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the model (FGSH_NONE: clear the turntable), Y = the paint
;   out:      the car changed if it differs from the one shown; its palette
;             and first frame follow in the next VBlanks
;   clobbers: A, N, Z, C
;   assumes:  nothing — safe during display
;   tail:     rts
fgsh_set:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsh_set"
    cmp z:SH_MODEL
    bne @new
    cpy z:SH_PAINT
    beq @same
@new:
    .a16
    .i16
    sta z:SH_MODEL
    sty z:SH_PAINT
    lda #FGSH_NOFRAME
    sta z:SH_HAVE
    lda #1
    sta z:SH_PALP
@same:
    .a16
    .i16
    rts

; --- fgsh_tick: turn the car and rebuild its sprites -------------------------
; TICK: ok — the turntable's turn rate is a look, not a game rate
; CONTRACT fgsh_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the angle stepped on its cadence, at most one frame staged for
;             VBlank, the car's two OAM entries rewritten (or parked)
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  once per frame from the scene tick
;   tail:     rts
fgsh_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsh_tick"
    lda z:SH_MODEL
    cmp #FGSH_NONE
    bne :+
    jmp fgsh_disarm
:   .a16
    .i16
    ; ---- the angle steps every FGSH_TURN frames -----------------------------
    lda z:US_MTICK
    and #(FGSH_TURN - 1)
    bne :+
    lda z:SH_ANGLE
    inc a
    and #63
    sta z:SH_ANGLE
:   .a16
    .i16
    ; ---- angle 0..63 -> frame 0..32 + flip ---------------------------------
    stz z:SH_FLIP
    lda z:SH_ANGLE
    cmp #FGT_CAR_ANGLES
    bcc :+
    sta z:SH_T
    lda #64
    sec
    sbc z:SH_T
    inc z:SH_FLIP
:   .a16
    .i16
    sta z:SH_T                          ; the frame
    ; ---- stage it if the slot holds another (and nothing is in flight) -----
    cmp z:SH_HAVE
    beq @draw
    lda z:SH_ROWS
    ora z:SH_PALP                       ; (the palette goes first)
    bne @draw
    lda z:SH_T
    sta z:SH_HAVE
    lda z:SH_MODEL
    asl
    asl
    asl
    asl
    asl
    clc
    adc z:SH_MODEL                      ; model * 33 angles
    clc
    adc z:SH_T                          ; the frame's number in the blob
    pha
    and #31                             ; 32 frames of 1024 B fill a window
    xba
    asl
    asl
    clc
    adc #ES_R_FGT_SHOW_T0_ADDR
    sta z:SH_SRC
    pla
    lsr
    lsr
    lsr
    lsr
    lsr
    clc
    adc #ES_R_FGT_SHOW_T0_BANK
    sta z:SH_BANK
    lda #ES_V_FGT_SH_CHR
    sta z:SH_VADDR
    lda #FGT_SHOW_ROWS
    sta z:SH_ROWS
@draw:
    .a16
    .i16
    ; ---- two 32x32 sprites, side by side ------------------------------------
    lda z:SH_HAVE
    cmp #FGSH_NOFRAME
    bne :+
    jmp fgsh_disarm                     ; nothing in the slot yet
:   .a16
    .i16
    ldx #0                              ; record offset
    ldy #0                              ; OAM offset
@spr:
    .a16
    .i16
    lda z:SH_FLIP
    beq :+
    lda a:fgsh_spr + 1, x
    bra :++
:   lda a:fgsh_spr + 0, x
:   .a16
    .i16
    and #255
    clc
    adc #(FGSH_X - FGT_SHOW_ANCHOR_X)
    sta z:SH_NCNT                       ; (scratch here: the hook is not running)
    lda a:fgsh_spr + 2, x
    and #255
    clc
    adc #(FGSH_Y - (FGT_SHOW_ANCHOR_Y - FGT_SHOW_TOP) - 1)
    sep #$20
    .a8
    sta a:FGSH_OAM + 1, y
    lda z:SH_NCNT
    sta a:FGSH_OAM + 0, y
    lda a:fgsh_spr + 3, x
    sta a:FGSH_OAM + 2, y
    lda z:SH_FLIP
    beq :+
    lda #(1 << 6)                       ; H flip
:   .a8
    .i16
    ora #(3 << 4)                       ; priority 3, palette 0
    sta a:FGSH_OAM + 3, y
    rep #$20
    .a16
    iny
    iny
    iny
    iny
    inx
    inx
    inx
    inx
    cpx #(2 * 4)
    bcc @spr
    sep #$20
    .a8
    lda #((1 << 1) | (1 << 3))          ; sprites 0 and 1 are the large ones
    sta a:FGSH_OAM_HI + 0
    rep #$20
    .a16
    rts

; sprite records: dx, dx when H-flipped, dy, tile
fgsh_spr:
    .byte  0, 32,  0,  0
    .byte 32,  0,  0,  4

; --- fgsh_nmi: the staged palette and frame (VBlank) -------------------------
; CONTRACT fgsh_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      a pending palette written to CGRAM (the model's sixteen colours
;             with the body ramp replaced by the paint); a staged frame's rows
;             copied into the slot
;   clobbers: A, X, Y, N, Z, C, and the channel's $43xx file
;   assumes:  VBlank
;   tail:     rts
fgsh_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgsh_nmi"
    lda z:SH_PALP
    beq @frame
    stz z:SH_PALP
    lda #ES_C_FGT_SH_PAL
    sta a:$2121
    rep #$20
    .a16
    lda z:SH_MODEL
    asl
    asl
    asl
    asl
    asl
    tax
    sep #$20
    .a8
    ldy #32
:   lda f:fgt_car_paints_bin, x
    sta a:$2122
    inx
    dey
    bne :-
    lda z:SH_PAINT
    cmp #FGT_N_PAINTS                   ; no repaint: the model's own colours
    bcc :+
    rts
:   .a8
    .i16
    lda #(ES_C_FGT_SH_PAL + 1)
    sta a:$2121
    rep #$20
    .a16
    lda z:SH_PAINT
    asl
    sta z:SH_NCNT
    asl
    asl
    clc
    adc z:SH_NCNT                       ; paint * 10
    clc
    adc #(FGT_N_MODELS * 32)
    tax
    sep #$20
    .a8
    ldy #10
:   lda f:fgt_car_paints_bin, x
    sta a:$2122
    inx
    dey
    bne :-
    rts                                 ; the frame follows next VBlank
@frame:
    .a8
    .i16
    lda z:SH_ROWS
    beq @none
    sta z:SH_NCNT
    lda #$80
    sta a:$2115
    lda #ES_H_FGT_SHQ_DMAP
    sta a:FGSH_REGS + 0
    lda #ES_H_FGT_SHQ_BBAD
    sta a:FGSH_REGS + 1
    lda z:SH_BANK
    sta a:FGSH_REGS + 4
@row:
    .a8
    .i16
    rep #$20
    .a16
    lda z:SH_VADDR
    sta a:$2116
    clc
    adc #(1 << 8)                       ; the next tile row: 16 tiles on
    sta z:SH_VADDR
    lda z:SH_SRC
    sta a:FGSH_REGS + 2
    clc
    adc #FGSH_ROWB
    sta z:SH_SRC
    lda #FGSH_ROWB
    sta a:FGSH_REGS + 5                 ; DAS — re-armed EVERY row
    sep #$20
    .a8
    lda #(1 << ES_H_FGT_SHQ_CH)
    sta a:$420B
    dec z:SH_NCNT
    bne @row
    stz z:SH_ROWS
    stz z:SH_ROWS + 1
@none:
    .a8
    .i16
    rts
