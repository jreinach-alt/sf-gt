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
SH_BADGE = ES_FGT_SH + 24               ; the class badge shown: 0 C .. 3 S (FGSH_NONE: none)
SH_PART  = ES_FGT_SH + 26               ; the part whose picture is shown (FGSH_NONE: none)
SH_PFIT  = ES_FGT_SH + 28               ; the classes it fits (bits 0..3), | FGSH_DIM
SH_SEAT  = ES_FGT_SH + 30               ; the SPARRA RS's seats as CGRAM shows them:
                                        ; 1 the left helmet white, 0 the right,
                                        ; FGSH_NOFRAME not written since the palette
.assert SH_SEAT + 2 - ES_FGT_SH = ES_FGT_SH_SIZE, error, "fgt_show: the state layout does not fill its DP claim"
.assert OPT_MPH = 1, error, "fgt_show: the seat state reads OPT_MPH as bit 0"

; --- the tags (tuning phase 1): where their art sits and where they are drawn
FGSH_DIM     = $100                     ; SH_PFIT: the car shown cannot take it
FGSH_T_BADGE = 64                       ; first OBJ tile of the badge sheet (rows 4..9)
FGSH_T_PARTS = 192                      ; ...of the parts' sheet (row 12 on)
.assert FGT_BADGES_SHEET_TILES = 128 && FGT_PARTS_SHEET_TILES = 320, error, "fgt_show: the tuning sheets changed size"
.assert FGSH_T_BADGE * 16 >= FGT_SHOW_ROWS * 256 && FGSH_T_BADGE + FGT_BADGES_SHEET_TILES <= FGSH_T_PARTS, error, "fgt_show: the badges overlap the car's slot or the parts"
.assert FGSH_T_PARTS + FGT_PARTS_SHEET_TILES <= ES_V_FGT_SH_CHR_WORDS / 16, error, "fgt_show: the parts' pictures run past the OBJ claim"
.assert (FGSH_T_PARTS & 255) + 64 = 256, error, "fgt_show: the first row of pictures must end the first name table (no 32x32 may straddle two)"
.assert FGT_TAG_BADGE_C = 0 && FGT_TAG_BADGE_B = 4 && FGT_TAG_BADGE_A = 8 && FGT_TAG_BADGE_S = 12, error, "fgt_show: the big badges are not at 4 * class"
; The badges' sheet's second band (OBJ 128..191, one name table) holds the
; four small badges in its first 32 x 32 slot (fgsh_mini_t) and class S's
; works parts' pictures in the other three — drawn in the badges' palette,
; the chrome and gold of the class (art/fgt/ui/gen_tuning.py). The parts'
; sheet is full at twenty (five bands of four, OBJ 192..511).
.assert FGT_TAG_MINI_C = 64 && FGT_TAG_MINI_B = 66 && FGT_TAG_MINI_A = 96 && FGT_TAG_MINI_S = 98, error, "fgt_show: the small badges are not the first slot of the second band"
.assert FGT_TAG_PART_5 = 68 && FGT_TAG_PART_19 = 268, error, "fgt_show: the pictures are not four to a 64-tile band"
; The car's slot is the first eight columns of rows 0..3; row 0's last eight
; (OBJ 8..15) hold the ending's sprites while it is shown (fgsh_fx_far,
; engine/features/fgt_end: the fireworks and the podium's "1").
FGSH_T_FX     = 8                       ; first OBJ tile of the ending's sprites
FGSH_FX_TILES = 8
.assert FGSH_T_FX >= 8 && FGSH_T_FX + FGSH_FX_TILES <= 16, error, "fgt_show: the ending's tiles are not in row 0's spare columns"
FGSH_N_SHEET_PARTS = 20                 ; the parts' sheet's pictures; the rest
.assert FGT_N_PARTS = FGSH_N_SHEET_PARTS + 3 && FGT_TAG_PART_20 = 68 && FGT_TAG_PART_21 = 72 && FGT_TAG_PART_22 = 76, error, "fgt_show: the works parts' pictures are not the badges' second band's slots 1..3"
FGSH_PAL_BADGE = 1 << 9                 ; (tile word: bits 9..11 are the OBJ palette)
FGSH_PAL_BDIM  = 2 << 9
FGSH_PAL_PART  = 3 << 9
FGSH_PAL_PDIM  = 4 << 9
FGSH_BADGE_XY  = 8 | (36 << 8)          ; the car's class badge, top left of the showroom
FGSH_PART_XY   = 60 | (36 << 8)         ; the part's picture, over its classes
FGSH_MINI_XY   = 44 | (70 << 8)         ; the four classes, C B A S, under the picture
FGSH_PARK      = 240 << 8               ; a parked sprite: small, past the picture
FGSH_UP = $4300 + ES_D_FGT_SH_UP_CH * 16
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
;   out:      nothing shown, nothing pending, OBSEL written; the tags' art
;             (badges, the parts' pictures) in VRAM and their four
;             palettes in CGRAM
;   clobbers: A, X, N, Z, C, the fgt_sh_up channel's $43xx file
;   assumes:  forced blank and the NMI masked
;   tail:     rts
fgsh_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsh_arm"
    jsr fgsh_upload
    lda #FGSH_NONE
    sta z:SH_MODEL
    sta z:SH_BADGE
    sta z:SH_PART
    stz z:SH_PFIT
    stz z:SH_PAINT
    stz z:SH_ANGLE
    lda #FGSH_NOFRAME
    sta z:SH_HAVE
    sta z:SH_SEAT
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

; --- fgsh_fx_far: the ending's sprites (far code) -----------------------------
.pushseg
.segment "FARCODE"
; CONTRACT fgsh_fx_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = the tiles' address in THIS bank (FARCODE), Y = their bytes
;             (at most FGSH_FX_TILES tiles)
;   out:      the tiles in OBJ FGSH_T_FX.. (row 0's columns 8..15, beside the
;             car's slot); OBSEL: 8x8 small sprites and 32x32 large (the car
;             is two 32x32 either way; the tags' 16x16 are not shown). The
;             next fgsh_arm puts 16x16 back
;   clobbers: A, N, Z, C, the fgt_sh_up channel's $43xx file
;   assumes:  forced blank and the NMI masked
;   tail:     rtl
fgsh_fx_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsh_fx_far"
    stx a:FGSH_UP + 2                   ; A1T
    sty a:FGSH_UP + 5                   ; DAS (single-shot: set every transfer)
    lda #(ES_V_FGT_SH_CHR + FGSH_T_FX * 16)
    sta a:$2116                         ; VMADD
    sep #$20
    .a8
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_D_FGT_SH_UP_DMAP
    sta a:FGSH_UP + 0
    lda #ES_D_FGT_SH_UP_BBAD
    sta a:FGSH_UP + 1
    lda #^fgsh_fx_far                   ; (the tiles are in this bank)
    sta a:FGSH_UP + 4                   ; A1B
    lda #(1 << ES_D_FGT_SH_UP_CH)
    sta a:$420B
    lda #((1 << 5) | ES_V_FGT_SH_CHR_OBSEL_BASE)
    sta a:$2101                         ; OBSEL: 8x8 + 32x32
    rep #$20
    .a16
    rtl
.popseg

; --- fgsh_set: put a car on the turntable ------------------------------------
; CONTRACT fgsh_set
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the model (FGSH_NONE: clear the turntable), Y = the paint,
;             X = the class badge beside it (0 C .. 3 S; FGSH_NONE: none)
;   out:      the car changed if it differs from the one shown; its palette
;             and first frame follow in the next VBlanks; the badge drawn
;             from the next tick
;   clobbers: A, N, Z, C
;   assumes:  nothing — safe during display
;   tail:     rts
fgsh_set:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsh_set"
    stx z:SH_BADGE
    cmp #FGSH_NONE
    bne :+
    sta z:SH_MODEL                      ; nothing on the turntable: the paint
    rts                                 ; is not read (a caller's Y is noise
:   .a16                                ; then, and a palette for model 255
    .i16                                ; read past the paint table — found by
    cmp z:SH_MODEL                      ; the walk's uninitialised-read check)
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

; --- fgsh_part: the tune shop's part on show ---------------------------------
; CONTRACT fgsh_part
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the part (0..FGT_N_PARTS - 1; FGSH_NONE: none), Y = the classes it fits
;             (bits 0..3: C B A S) | FGSH_DIM when the car shown cannot take it
;   out:      the picture and the four small badges drawn from the next tick
;   clobbers: nothing
;   assumes:  nothing — safe during display
;   tail:     rts
fgsh_part:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsh_part"
    sta z:SH_PART
    sty z:SH_PFIT
    rts

; fgsh_upload: the tags' art and palettes (fgsh_arm's). Forced blank, NMI
; masked. In/out A16 I16. Clobbers A, X.
; WIDTH-RISK: balanced A8 windows for the byte registers; exits A16 I16.
fgsh_upload:
    .a16
    .i16
    sep #$20
    .a8
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_D_FGT_SH_UP_DMAP
    sta a:FGSH_UP + 0
    lda #ES_D_FGT_SH_UP_BBAD
    sta a:FGSH_UP + 1
    lda #^fgt_badges_bin
    sta a:FGSH_UP + 4
    rep #$20
    .a16
    lda #(ES_V_FGT_SH_CHR + FGSH_T_BADGE * 16)
    sta a:$2116
    lda #.loword(fgt_badges_bin)
    sta a:FGSH_UP + 2
    lda #ES_R_FGT_BADGES_SIZE
    sta a:FGSH_UP + 5                   ; DAS (single-shot: set every transfer)
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_SH_UP_CH)
    sta a:$420B
    lda #^fgt_parts_bin
    sta a:FGSH_UP + 4
    rep #$20
    .a16
    lda #(ES_V_FGT_SH_CHR + FGSH_T_PARTS * 16)
    sta a:$2116
    lda #.loword(fgt_parts_bin)
    sta a:FGSH_UP + 2
    lda #ES_R_FGT_PARTS_SIZE
    sta a:FGSH_UP + 5
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_SH_UP_CH)
    sta a:$420B
    lda #ES_C_FGT_SH_TPAL               ; the four palettes, CPU-written
    sta a:$2121
    ldx #0
:   lda f:fgt_tags_pal_bin, x
    sta a:$2122
    inx
    cpx #(ES_C_FGT_SH_TPAL_WORDS * 2)
    bcc :-
    rep #$20
    .a16
    rts
.assert ES_R_FGT_TAGS_PAL_SIZE = ES_C_FGT_SH_TPAL_WORDS * 2, error, "fgt_show: the tags' palettes are not the CGRAM claim's size"

; fgsh_tags: OAM 2..7 — the class badge, the part's picture and its four
; small badges — and the high table of OAM 0..7. In/out A16 I16. Clobbers A,
; X, Y.
fgsh_tags:
    .a16
    .i16
    ldy #(2 * 4)                        ; ---- OAM 2: the car's class badge
    lda z:SH_BADGE
    cmp #4
    bcs @nobadge
    asl
    asl
    adc #(FGSH_T_BADGE | FGSH_PAL_BADGE) ; (carry clear: A < 4)
    ldx #FGSH_BADGE_XY
    jsr fgsh_put
    bra @part
@nobadge:
    .a16
    .i16
    jsr fgsh_park
@part:
    .a16
    .i16
    ldy #(3 * 4)                        ; ---- OAM 3: the part's picture
    lda z:SH_PART
    cmp #FGT_N_PARTS
    bcc :+
    jsr fgsh_park                       ; no part: no picture, no badges
    .repeat 4, K
        ldy #((4 + K) * 4)
        jsr fgsh_park
    .endrepeat
    jmp @hi
:   .a16
    .i16
    cmp #FGSH_N_SHEET_PARTS
    bcc @sheet
    ; ---- a works part: its picture in the badges' sheet, the badges' palette
    sec
    sbc #FGSH_N_SHEET_PARTS
    asl
    asl                                 ; (part - 20) * 4
    clc
    adc #(FGSH_T_BADGE + FGT_TAG_PART_20)
    ora #FGSH_PAL_BADGE
    tax
    lda z:SH_PFIT
    and #FGSH_DIM                       ; dimmed: the other palette
    beq :+
    txa
    eor #(FGSH_PAL_BADGE ^ FGSH_PAL_BDIM)
    tax
:   .a16
    .i16
    txa
    bra @pic
@sheet:
    .a16
    .i16
    pha                                 ; the part
    lda z:SH_PFIT
    and #FGSH_DIM                       ; dimmed: the other palette
    beq :+
    lda #(FGSH_PAL_PDIM - FGSH_PAL_PART)
:   .a16
    .i16
    clc
    adc #(FGSH_T_PARTS | FGSH_PAL_PART)
    sta z:SH_T
    lda 1,s
    and #3
    asl
    asl                                 ; (part & 3) * 4
    clc
    adc z:SH_T
    sta z:SH_T
    pla
    and #$FC
    .repeat 4
        asl                             ; (part >> 2) * 64
    .endrepeat
    clc
    adc z:SH_T
@pic:
    .a16
    .i16
    ldx #FGSH_PART_XY
    jsr fgsh_put
    ; ---- OAM 4..7: C B A S, lit where it fits, dimmed where not ------------
    lda z:SH_PFIT
    sta z:SH_T                          ; shifted out a class a turn
    ldx #FGSH_MINI_XY
    ldy #(4 * 4)
@mini:
    .a16
    .i16
    phx
    tya
    sec
    sbc #(4 * 4)
    lsr                                 ; (OAM offset - 16) / 2 = 2 * class
    tax
    lda a:fgsh_mini_t, x                ; its tile
    plx
    lsr z:SH_T
    bcc :+
    ora #FGSH_PAL_BADGE
    bra :++
:   ora #FGSH_PAL_BDIM
:   .a16
    .i16
    jsr fgsh_put
    txa
    clc
    adc #16                             ; the next one 16 px on
    tax
    iny
    iny
    iny
    iny
    cpy #(8 * 4)
    bcc @mini
@hi:
    .a16
    .i16
    ; the high table of OAM 0..7: large only where a 32x32 is drawn (a parked
    ; sprite is small at line 240: a parked 32x32 would wrap onto the top
    ; lines); 4..7 small; x < 256. The car's bits go in after (fgsh_tick).
    lda #0
    ldx z:SH_BADGE
    cpx #4
    bcs :+
    ora #(1 << 5)                       ; OAM 2 large
:   ldx z:SH_PART
    cpx #FGT_N_PARTS
    bcs :+
    ora #(1 << 7)                       ; OAM 3 large
:   .a16
    .i16
    sta a:FGSH_OAM_HI + 0
    rts

; the four small badges' first tiles, C B A S (the badges' second band)
fgsh_mini_t:
    .word FGSH_T_BADGE + FGT_TAG_MINI_C, FGSH_T_BADGE + FGT_TAG_MINI_B
    .word FGSH_T_BADGE + FGT_TAG_MINI_A, FGSH_T_BADGE + FGT_TAG_MINI_S

; fgsh_put: OAM entry at Y = position X (x | y << 8), tile word A (tile in
; bits 0..8, the OBJ palette in 9..11), priority 3. In/out A16 I16.
fgsh_put:
    .a16
    .i16
    ora #(3 << 12)                      ; priority 3: in front of the panels
    sta a:FGSH_OAM + 2, y
    txa
    sta a:FGSH_OAM + 0, y
    rts

; fgsh_park: OAM entry at Y off the picture (small, at line 240: its sixteen
; lines are past the picture's last). In/out A16 I16.
fgsh_park:
    .a16
    .i16
    lda #FGSH_PARK
    sta a:FGSH_OAM + 0, y
    lda #0
    sta a:FGSH_OAM + 2, y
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
    jsr fgsh_tags                       ; OAM 2..7 and the high table
    lda z:SH_MODEL
    cmp #FGSH_NONE
    bne :+
    jmp fgsh_park_car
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
    jmp fgsh_park_car                   ; nothing in the slot yet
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
    lda a:FGSH_OAM_HI + 0               ; sprites 0 and 1 are the large ones
    ora #((1 << 1) | (1 << 3))          ; (fgsh_tags wrote the rest of the
    sta a:FGSH_OAM_HI + 0               ; byte, small for these two)
    rts

; fgsh_park_car: OAM 0 and 1 off the picture (no car, or its frame not in yet),
; small (fgsh_tags left their size bits clear). In/out A16 I16.
fgsh_park_car:
    .a16
    .i16
    lda #FGSH_PARK
    sta a:FGSH_OAM + 0
    sta a:FGSH_OAM + 4
    stz a:FGSH_OAM + 2
    stz a:FGSH_OAM + 6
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
    lda #<FGSH_NOFRAME                  ; the blob's colours overwrite the two
    sta z:SH_SEAT                       ; seats: the next VBlank paints them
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
    jsl fgsh_seat_far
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

.pushseg
.segment "FARCODE"
; fgsh_seat: the SPARRA RS's driver (docs/fgt/design.md §2.2 "The SPARRA RS's
; driver"). Its frames hold a figure in each seat, the car's left seat's helmet
; in entry FGT_CAR_PAL_SEAT_L, its right's in FGT_CAR_PAL_SEAT_R: the driver's
; is painted lamp white, the other trim grey (a headrest). With mph the driver
; sits on the car's left (US left-hand drive), with km/h on its right; an
; H-flipped frame carries each figure into the other seat, so the left entry
; is the white one exactly when mph XOR SH_FLIP — the flip the sprites drawn
; this frame carry (fgsh_tick). Written only when that changes (or after the
; palette was rewritten), so a change of units on OPTIONS shows at the next
; VBlank. Far code (jsl, rtl), DB 0: to spare ROM0. A8 I16 in and
; out. Clobbers A, X, Y.
; A8 I16 throughout (the blob offset is an I16 immediate).
fgsh_seat_far:
    .a8
    .i16
    lda z:SH_MODEL
    cmp #FGT_CAR_SEAT_MODEL
    bne @out                            ; (FGSH_NONE: nothing shown, too)
    lda z:SH_FLIP
    eor a:US_SAV + SV_OPT               ; flip XOR mph, bit 0
    and #OPT_MPH
    cmp z:SH_SEAT
    beq @out
    sta z:SH_SEAT                       ; 1: the left helmet white
    stz z:SH_SEAT + 1
    lda #(ES_C_FGT_SH_PAL + FGT_CAR_PAL_SEAT_L)
    sta a:$2121
    ldx #(FGT_CAR_SEAT_MODEL * 32)      ; the model's colours in the blob
    lda z:SH_SEAT
    beq @right
    jsr fgsh_seat_white
    lda #(ES_C_FGT_SH_PAL + FGT_CAR_PAL_SEAT_R)
    sta a:$2121
    jsr fgsh_seat_grey
    rtl
@right:
    .a8
    .i16
    jsr fgsh_seat_grey
    lda #(ES_C_FGT_SH_PAL + FGT_CAR_PAL_SEAT_R)
    sta a:$2121
    jsr fgsh_seat_white
    rtl
@out:
    .a8
    .i16
    rtl

; one colour word to CGRAM from the model's palette in the blob at X: lamp
; white, or trim grey. A8 I16. Clobbers A.
fgsh_seat_white:
    .a8
    .i16
    lda f:fgt_car_paints_bin + FGT_CAR_PAL_LAMP * 2 + 0, x
    sta a:$2122
    lda f:fgt_car_paints_bin + FGT_CAR_PAL_LAMP * 2 + 1, x
    sta a:$2122
    rts
fgsh_seat_grey:
    .a8
    .i16
    lda f:fgt_car_paints_bin + FGT_CAR_PAL_TRIM * 2 + 0, x
    sta a:$2122
    lda f:fgt_car_paints_bin + FGT_CAR_PAL_TRIM * 2 + 1, x
    sta a:$2122
    rts
.popseg
