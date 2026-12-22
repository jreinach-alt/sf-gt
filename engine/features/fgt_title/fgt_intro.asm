; =============================================================================
; fgt_intro.asm — SUPERFORGE GT: the power-on intro (the title's first frames)
; =============================================================================
; Scene-scoped (scenes/title.asm includes it after fgt_title.asm and
; fgt_screen_fade.asm). The owner's storyboard, frame by frame, is
; tools/fgt/intro_fx.py's timeline: a 16-byte record a frame, read here.
;
;   black -> the SuperForge emblem rolls in from off screen (rotation =
;   distance / radius) and stops in its slot -> the rest of the SuperForge
;   card (its lines on BG2, scrolling down-left a pixel a frame; its words
;   on BG1) fades in behind it, holds, fades out -> over black, the emblem
;   shrinks and rolls onto the car's front wheel -> on the frame it arrives
;   the title picture starts to fade in and the emblem turns white, then
;   dissolves into the wheel beneath it: the title as it always was
;   (title.asm's settle).
;
; The emblem is eight sprites over everything: four discs (16x16, OAM
; +0..3, OBJ palette 3 + disc) and the ring's four 32x32 quadrants (OAM
; +4..7: one quadrant's tiles, flipped). Their tiles are in the second OBJ
; name table (tile 256 on): the ring's quadrant at 256 (a 4x4 block of the
; 16-wide grid), the disc at 260 (2x2). A record names the drawn size of
; each; when it changes, that frame is streamed in VBlank (fgin_nmi).
;
; A record (FGIN_REC bytes): +0 the centre's x (signed word, a pixel corner)
; +2 its y, +3 the ring frame (FGIN_HIDDEN: nothing shown), +4 the disc
; frame, +5 the card's level, +6 the picture's level, +7 flags (FL_FLASH the
; emblem white, FL_CLEAR the card's layers back to the title's, FL_SCROLL the
; lines a step down-left), +8 four discs' (x, y) offsets from the centre,
; signed bytes. A dissolve step is a ring / disc frame of its own.
; TICK: ok — frames of a title-screen look, on either console; drives nothing
IN_F    = ES_FGT_TIN + 0                ; the intro's frame (FGIN_FRAMES: done)
IN_LR   = ES_FGT_TIN + 2                ; the ring frame in VRAM ($FFFF: none)
IN_LD   = ES_FGT_TIN + 4                ; the disc frame in VRAM
IN_PR   = ES_FGT_TIN + 6                ; a ring frame to stream: frame + 1
IN_PD   = ES_FGT_TIN + 8                ; a disc frame to stream: frame + 1
IN_CL   = ES_FGT_TIN + 10               ; the card's level shown
IN_IL   = ES_FGT_TIN + 12               ; the picture's level shown
IN_X    = ES_FGT_TIN + 14               ; scratch: this frame's record
IN_CX   = ES_FGT_TIN + 16               ; scratch: the centre
IN_CY   = ES_FGT_TIN + 18
IN_W    = ES_FGT_TIN + 20               ; scratch: an entry's second word
IN_HI   = ES_FGT_TIN + 22               ; scratch: OAM high bytes for the eight
IN_T    = ES_FGT_TIN + 24               ; scratch
IN_FL   = ES_FGT_TIN + 26               ; scratch: the record's flash flag
.assert IN_FL + 2 - ES_FGT_TIN = ES_FGT_TIN_SIZE, error, "fgt_intro: the state layout does not fill its DP claim"
.assert ES_O_FGT_TI_IOAM .mod 4 = 0 && ES_O_FGT_TI_IOAM_SPRITES = 8, error, "fgt_intro: the emblem is two whole OAM high bytes"
.assert ES_C_FGT_TI_IPAL = 176 && ES_C_FGT_TI_IPAL_WORDS * 2 = ES_R_FGT_INTRO_PAL_SIZE, error, "fgt_intro: the emblem's palettes are OBJ 3..7"
.assert ES_V_FGT_TI_CHR_WORDS >= 512 * 16, error, "fgt_intro: the emblem's tiles are in the second OBJ name table"
.assert FGIN_FRAMES * FGIN_REC <= ES_R_FGT_INTRO_TL_SIZE, error, "fgt_intro: the timeline is longer than its claim"
.assert .loword(fgt_intro_obj_bin) + FGIN_DOT0 + FGIN_DOTS * FGIN_DOT_BYTES <= $10000 && FGIN_DOT0 + FGIN_DOTS * FGIN_DOT_BYTES <= ES_R_FGT_INTRO_OBJ_SIZE, error, "fgt_intro: the emblem's frames are not whole in one bank and their claim"
.assert FGIN_RINGS < 255 && FGIN_DOTS < 255, error, "fgt_intro: a frame number is a byte"

FGIN_OAM    = ES_OAM_SHADOW + ES_O_FGT_TI_IOAM * 4
FGIN_OAM_HI = ES_OAM_SHADOW + 128 * 4 + ES_O_FGT_TI_IOAM / 4
FGIN_REGS   = $4300 + ES_H_FGT_TIQ_CH * 16
FGIN_TL     = fgt_intro_tl_bin
FGIN_T_RING = 0                         ; tile numbers, in the second name table
FGIN_T_DOT  = 4
FGIN_V_RING = ES_V_FGT_TI_CHR + (256 + FGIN_T_RING) * 16
FGIN_V_DOT  = ES_V_FGT_TI_CHR + (256 + FGIN_T_DOT) * 16
FGIN_ATTR   = (3 << 4) | 1              ; priority 3, the second name table
FGIN_PAL0   = 3                         ; OBJ palette of disc 0 (and the ring)
FGIN_PAL_FL = 7                         ; all white
FGIN_LARGE  = $AA00                     ; the ring's four: large (32x32)
FGIN_PARK   = 240 << 8                  ; x 0, y 240

; --- fgin_arm: the intro from its first frame (scene enter) -------------------
; CONTRACT fgin_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      OBJ palettes 3..7; the emblem parked; TMW 0 (the sweep's OBJ
;             window would clip the emblem over the logo's lines: the title's
;             settle puts it back); the intro on frame 0, nothing streamed
;   clobbers: A, X, N, Z, C
;   assumes:  forced blank and the NMI masked; after fgti_arm
;   tail:     rts
fgin_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgin_arm"
    sep #$20
    .a8
    lda #ES_C_FGT_TI_IPAL
    sta a:$2121
    ldx #0
:   lda f:fgt_intro_pal_bin, x
    sta a:$2122
    inx
    cpx #(ES_C_FGT_TI_IPAL_WORDS * 2)
    bcc :-
    stz a:$212E                         ; TMW: no window on the emblem
    rep #$20
    .a16
    stz z:IN_F
    stz z:IN_PR
    stz z:IN_PD
    stz z:IN_CL
    stz z:IN_IL
    lda #$FFFF
    sta z:IN_LR
    sta z:IN_LD
    jmp fgin_park

; --- fgin_park: the emblem's eight sprites off screen ------------------------
; CONTRACT fgin_park
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the eight entries at x 0, y 240, small, x bit 8 clear
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgin_park:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgin_park"
    ldx #(7 * 4)
:   lda #FGIN_PARK
    sta a:FGIN_OAM + 0, x
    stz a:FGIN_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
    stz a:FGIN_OAM_HI
    rts

; --- fgin_tick: one frame of the intro ----------------------------------------
; TICK: ok — a title-screen look, counted in frames of picture (PAL plays it 1.2x as long); drives nothing
; CONTRACT fgin_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      C clear: the frame's record shown (the emblem placed, frames
;             staged for VBlank, the levels, the lines' scroll and the
;             layers staged by fgt_screen_fade).
;             C set: the intro is over — its last frame passed, or START / A
;             / B skipped it (the press is spent here) — and the emblem is
;             parked, the picture staged at full level and the title's
;             layers staged back; IN_F = FGIN_FRAMES. The caller settles the
;             title.
;   clobbers: A, X, Y, N, Z, C, V, the fgt_scr scratch
;   assumes:  once a frame from the title's tick, IN_F < FGIN_FRAMES
;   tail:     rts
fgin_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgin_tick"
    lda z:ES_INP_PRESS
    and #(JOY_START | JOY_A | JOY_B)
    beq :+
    jmp fgin_skip
:   .a16
    .i16
    lda z:IN_F
    asl
    asl
    asl
    asl
    sta z:IN_X                          ; F * FGIN_REC
    tax
    lda f:FGIN_TL + 3, x
    and #$00FF
    cmp #FGIN_HIDDEN
    bne @shown
    jsr fgin_park
    bra @levels
@shown:
    .a16
    .i16
    cmp z:IN_LR                         ; a new ring size: stream it
    beq :+
    sta z:IN_LR
    inc a
    sta z:IN_PR
:   .a16
    .i16
    ldx z:IN_X
    lda f:FGIN_TL + 4, x
    and #$00FF
    cmp z:IN_LD                         ; ...and the discs'
    beq :+
    sta z:IN_LD
    inc a
    sta z:IN_PD
:   .a16
    .i16
    jsr fgin_place
@levels:
    .a16
    .i16
    ldx z:IN_X
    lda f:FGIN_TL + 5, x
    and #$00FF
    cmp z:IN_CL
    beq :+
    sta z:IN_CL
    jsr fgsc_fade_card
:   .a16
    .i16
    ldx z:IN_X
    lda f:FGIN_TL + 6, x
    and #$00FF
    cmp z:IN_IL
    beq :+
    sta z:IN_IL
    jsr fgsc_fade_image
    lda z:IN_IL
    jsr fgev_sun_level                  ; the sun, a sprite, with it
:   .a16
    .i16
    ldx z:IN_X
    lda f:FGIN_TL + 7, x
    and #FGIN_FL_CLEAR
    beq :+
    jsr fgsc_card_off                   ; the card is dark: the title's layers back
:   .a16
    .i16
    ldx z:IN_X
    lda f:FGIN_TL + 7, x
    and #FGIN_FL_SCROLL
    beq :+
    jsr fgsc_card_scroll                ; the card's lines a step down-left
:   .a16
    .i16
    inc z:IN_F
    lda z:IN_F
    cmp #FGIN_FRAMES
    bcs @over
    clc
    rts
@over:
    .a16
    .i16
    jsr fgin_park                       ; (the record before was the flash)
    sec
    rts

; fgin_skip: straight to the settled title. In/out A16 I16; C set.
; CONTRACT fgin_skip
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the emblem parked, the picture staged at full level and the
;             title's layers staged back; IN_F = FGIN_FRAMES; C set
;   clobbers: A, X, Y, N, Z, C, the fgt_scr scratch
;   assumes:  the title's tick (a press skipped the intro), or (nt6u) the
;             title's enter, back from the menu's exit window (forced blank)
;   tail:     rts
fgin_skip:
    .a16
    .i16
    jsr fgin_park
    lda #16
    sta z:IN_IL
    jsr fgsc_fade_image
    lda #16
    jsr fgev_sun_level
    jsr fgsc_card_off
    lda #FGIN_FRAMES
    sta z:IN_F
    sec
    rts

; fgin_place: the eight sprites from the record at IN_X. In/out A16 I16.
; Clobbers A, X, Y.
fgin_place:
    .a16
    .i16
    ldx z:IN_X
    lda f:FGIN_TL + 0, x
    sta z:IN_CX
    lda f:FGIN_TL + 2, x
    and #$00FF
    sta z:IN_CY
    lda f:FGIN_TL + 7, x
    and #FGIN_FL_FLASH
    sta z:IN_FL
    stz z:IN_HI
    ; ---- the discs: OAM +0..3 -------------------------------------------------
    ldy #0
@dot:
    .a16
    .i16
    tya
    lsr                                 ; k * 2: the disc's offsets
    clc
    adc z:IN_X
    tax
    lda f:FGIN_TL + 8, x
    sta z:IN_T                          ; dx | dy << 8
    xba
    jsr fgin_sext
    clc
    adc z:IN_CY
    sec
    sbc #8
    pha                                 ; y
    tya
    lsr
    lsr
    clc
    adc #FGIN_PAL0                      ; disc k's palette...
    ldx z:IN_FL
    beq :+
    lda #FGIN_PAL_FL                    ; ...or the flash
:   .a16
    .i16
    asl
    ora #FGIN_ATTR
    xba
    ora #FGIN_T_DOT
    sta z:IN_W
    lda z:IN_T
    jsr fgin_sext
    clc
    adc z:IN_CX
    sec
    sbc #8                              ; x
    plx                                 ; (y)
    jsr fgin_put
    iny
    iny
    iny
    iny
    cpy #16
    bcc @dot
    ; ---- the ring's quadrants: OAM +4..7 --------------------------------------
@quad:
    .a16
    .i16
    tya
    sec
    sbc #16
    tax                                 ; q * 4 into fgin_quads
    lda f:fgin_quads + 2, x
    clc
    adc z:IN_CY
    pha                                 ; y
    lda z:IN_FL
    beq :+
    lda #(FGIN_PAL_FL - FGIN_PAL0)
:   .a16
    .i16
    clc
    adc #FGIN_PAL0
    asl
    ora #FGIN_ATTR
    xba
    ora f:fgin_flips, x                 ; (x = q * 4: the table is padded)
    ora #FGIN_T_RING
    sta z:IN_W
    lda f:fgin_quads + 0, x
    clc
    adc z:IN_CX                         ; x
    plx
    jsr fgin_put
    iny
    iny
    iny
    iny
    cpy #32
    bcc @quad
    lda z:IN_HI
    ora #FGIN_LARGE
    sta a:FGIN_OAM_HI                   ; the eight's two high bytes
    rts

; each quadrant's top-left from the centre (x, y), and its flips
fgin_quads:
    .word .loword(-32), .loword(-32)
    .word 0, .loword(-32)
    .word .loword(-32), 0
    .word 0, 0
fgin_flips:
    .word $0000, 0, $4000, 0, $8000, 0, $C000, 0
; X9 of OAM entry k (of the eight), as a bit of the high-byte word
fgin_x9:
    .word 1 << 0, 1 << 2, 1 << 4, 1 << 6, 1 << 8, 1 << 10, 1 << 12, 1 << 14

; fgin_sext: A's low byte, sign-extended to 16 bits. In/out A16.
fgin_sext:
    .a16
    and #$00FF
    eor #$0080
    sec
    sbc #$0080
    rts

; fgin_put: OAM entry Y/4 of the eight. In: A = x (signed), X = y (0..255),
; IN_W = the entry's second word, Y = its byte offset. In/out A16 I16; Y kept.
; Clobbers A, X, IN_T.
fgin_put:
    .a16
    .i16
    pha
    txa
    xba
    and #$FF00
    sta z:IN_T                          ; y in the high byte
    pla
    pha
    and #$00FF
    ora z:IN_T
    sta a:FGIN_OAM + 0, y
    lda z:IN_W
    sta a:FGIN_OAM + 2, y
    pla
    and #$0100                          ; x bit 8
    beq :+
    tya
    lsr
    tax                                 ; k * 2
    lda f:fgin_x9, x
    tsb z:IN_HI
:   .a16
    .i16
    rts

; --- fgin_nmi: the emblem's frames, streamed (VBlank) -------------------------
; (in bank $80 whatever segment the scene puts this file in: sm_nmi_hook jsr's
; it — the rest of the intro may be in FARCODE, vendor/rom/exhirom_6m.cfg)
.pushseg
.segment "CODE"
; WIDTH-RISK: entered and left A8 (the NMI hook's width); balanced A16 windows
; for the word registers. DAS is re-armed for every row (single-shot).
; CONTRACT fgin_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      a staged ring frame (4 rows of 128 B) and disc frame (2 rows of
;             64 B) copied into the second OBJ name table; both cleared
;   clobbers: A, X, N, Z, C
;   assumes:  VBlank
;   tail:     rts
fgin_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgin_nmi"
    lda z:IN_PR
    ora z:IN_PD
    bne :+
    rts                                 ; nothing staged
:   .a8
    .i16
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_H_FGT_TIQ_DMAP
    sta a:FGIN_REGS + 0
    lda #ES_H_FGT_TIQ_BBAD
    sta a:FGIN_REGS + 1
    lda #^fgt_intro_obj_bin
    sta a:FGIN_REGS + 4
    rep #$20
    .a16
    lda z:IN_PR
    beq @dots
    dec a
    xba
    asl                                 ; frame * 512
    clc
    adc #.loword(fgt_intro_obj_bin)
    tax                                 ; the frame's first row
    lda #FGIN_V_RING
@ring:
    .a16
    .i16
    sta a:$2116
    stx a:FGIN_REGS + 2
    pha
    lda #(FGIN_RING_BYTES / 4)
    sta a:FGIN_REGS + 5                 ; DAS: re-armed every row
    sep #$20
    .a8
    lda #(1 << ES_H_FGT_TIQ_CH)
    sta a:$420B
    rep #$20
    .a16
    txa
    clc
    adc #(FGIN_RING_BYTES / 4)          ; the frame's next row
    tax
    pla
    clc
    adc #(16 * 16)                      ; the next tile row of the grid
    cmp #(FGIN_V_RING + 4 * 16 * 16)
    bcc @ring
    stz z:IN_PR
@dots:
    .a16
    .i16
    lda z:IN_PD
    beq @done
    dec a
    asl
    asl
    asl
    asl
    asl
    asl
    asl                                 ; frame * 128
    clc
    adc #.loword(fgt_intro_obj_bin + FGIN_DOT0)
    tax
    lda #FGIN_V_DOT
@disc:
    .a16
    .i16
    sta a:$2116
    stx a:FGIN_REGS + 2
    pha
    lda #(FGIN_DOT_BYTES / 2)
    sta a:FGIN_REGS + 5
    sep #$20
    .a8
    lda #(1 << ES_H_FGT_TIQ_CH)
    sta a:$420B
    rep #$20
    .a16
    txa
    clc
    adc #(FGIN_DOT_BYTES / 2)
    tax
    pla
    clc
    adc #(16 * 16)
    cmp #(FGIN_V_DOT + 2 * 16 * 16)
    bcc @disc
    stz z:IN_PD
@done:
    .a16
    .i16
    sep #$20
    .a8
    rts
.popseg
