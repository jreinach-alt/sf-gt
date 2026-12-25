; =============================================================================
; fgt_title.asm — SUPERFORGE GT: the title screen's effects
; =============================================================================
; Scene-scoped (included inside the title's .scope). The including ROM
; supplies fgt_title_fx_bin / fgt_title_fx_pal_bin at global scope and the
; generated fgt_title_fx.inc (tools/fgt/title_fx.py), whose FGTI_TABLES macro
; this file expands once.
;
; Three effects, all sprites over fgt_screen's picture (feature.toml says
; what each is). OAM: 0..5 the glow, 6..9 the glints, 10..57 the sweep.
; TICK: ok — frames of a title-screen look, on either console; drives nothing
TI_T     = ES_FGT_TI + 0                ; frames since the scene began
TI_BUF   = ES_FGT_TI + 2                ; the back window table: 0 or FGTI_TAB
TI_ROT   = ES_FGT_TI + 4                ; the glow palette's turn, 0..7
TI_PALP  = ES_FGT_TI + 6                ; non-zero: write the glow palette
TI_S0    = ES_FGT_TI + 8                ; TI_T when the sweep's cycle began
; TICK: ok — frames of a title-screen look, on either console; drives nothing
TI_BURST = ES_FGT_TI + 10               ; frames left of every glint at once
TI_P     = ES_FGT_TI + 12               ; scratch: the band's position / a glint's frame
; TICK: ok — frames of a title-screen look, on either console; drives nothing
TI_I     = ES_FGT_TI + 14               ; scratch: frames from one glint to the next
TI_T0    = ES_FGT_TI + 16               ; scratch
TI_T1    = ES_FGT_TI + 18
TI_HI    = ES_FGT_TI + 20               ; the glints' size bits (OAM hi bytes 1..2)
TI_HOLD  = ES_FGT_TI + 22               ; non-zero: no sweep this cycle (the train)
TI_WANT  = ES_FGT_TI + 24               ; non-zero: the code's sweep is owed
TI_LIT   = ES_FGT_TI + 26               ; non-zero: a glint's sprite may be out
.assert TI_LIT + 2 - ES_FGT_TI = ES_FGT_TI_SIZE, error, "fgt_title: the state layout does not fill its DP claim"
.assert ES_O_FGT_TI_OAM = 0 && ES_O_FGT_TI_OAM_SPRITES = FGTI_GLOW_N + FGTI_GLINTS + FGTI_SHINE_N, error, "fgt_title: the OAM block is not glow + glints + sweep from slot 0"

FGTI_OAM     = ES_OAM_SHADOW
FGTI_OAM_HI  = ES_OAM_SHADOW + 128 * 4
FGTI_O_GLOW  = 0                        ; OAM byte offsets of the three groups
FGTI_O_GLINT = FGTI_GLOW_N * 4
FGTI_O_SHINE = (FGTI_GLOW_N + FGTI_GLINTS) * 4
FGTI_PARK    = 240 << 8                 ; an entry's first word: x 0, y 240
FGTI_ATTR_SHINE = $30                   ; priority 3 (over BG1, under the
FGTI_ATTR_STAR  = $32                   ; priority text), OBJ palettes 0 / 1 / 2
FGTI_ATTR_GLOW  = $34
FGTI_REGS    = $4300 + ES_D_FGT_TI_UP_CH * 16
; the window tables (two indirect HDMA channels, one a window; each entry a
; count and a pointer into fgt_title_band.bin, title_fx.py's):
;   window 1, the wide band   [top, -> all of the line] [$80 | lines, -> its run
;                             for this frame's position] [1, -> all] [0]
;   window 2, the thin band   [top, -> none] [$80 | lines, -> its run] [1, ->
;                             none] [0]; while the moon is up its run stops
;                             above the moon's first line and three entries hold
;                             a box over the moon to the bands' last line
; The run for top position p starts at record FGTI_QMAX - p (4 bytes: two
; lines). A frame of the sweep costs two pointers. Two buffers of both.
FGTI_TAB2    = 16                       ; window 2's table in a buffer
FGTI_TAB     = 40                       ; bytes a buffer
FGTI_T_RUN   = 4                        ; the run entry's pointer in a table
FGTI_REPEAT  = 1 << 7                   ; an HDMA entry's repeat bit
FGTI_ALL     = .loword(fgt_title_band_bin) + 0
FGTI_NONE    = .loword(fgt_title_band_bin) + 2
FGTI_BOX     = .loword(fgt_title_band_bin) + 4
FGTI_RUN0    = .loword(fgt_title_band_bin) + 10
FGTI_RUN2    = FGTI_RUN0 + FGTI_BAND_POS * 4
.assert FGTI_TAB * 2 <= ES_FGT_TI_TABS_SIZE, error, "fgt_title: the window tables do not fit their claim"
.assert ES_R_FGT_TITLE_BAND_SIZE >= FGTI_BAND_BYTES && .loword(fgt_title_band_bin) + FGTI_BAND_BYTES <= $10000 && FGTI_BAND_BYTES = 10 + FGTI_BAND_POS * 8, error, "fgt_title: the band blob is not whole in one bank"
.assert FGTI_MOON_L0 + FGTI_MOON_L1 + FGTI_MOON_L2 + FGTI_MOON_L3 = FGTI_BAND_LINES, error, "fgt_title: the moon's boxes do not end with the bands"
; the sweep: a cycle of FGTI_CYCLE frames, the bands crossing in the first
; FGTI_SWEEP of them (title_fx.py: FGTI_FROM, FGTI_STEP); the glow turns every
; FGTI_GLOW_TURN frames
; TICK: ok — a title-screen look, counted in frames of picture; drives nothing
FGTI_CYCLE   = 256
FGTI_INTRO   = 18                       ; the first sweep starts as the fade-in ends
; TICK: ok — the glow's colour wave, a look
FGTI_GLOW_TURN = 4
; the glints: spot k pops FGTI_GLINT_AT + k * FGTI_GLINT_GAP frames into the
; cycle, for FGTI_GLINT_LEN frames (fgti_glint_seq); the code's burst pops them
; all at once
; TICK: ok — a title-screen look
FGTI_GLINT_AT  = 120
FGTI_GLINT_GAP = 32
FGTI_GLINT_LEN = 18
.assert FGTI_GLINT_AT + (FGTI_GLINTS - 1) * FGTI_GLINT_GAP + FGTI_GLINT_LEN <= FGTI_CYCLE && FGTI_GLINT_AT >= FGTI_SWEEP, error, "fgt_title: the glints do not fit the cycle after the sweep"
.assert FGTI_GLOW_N = 6 && FGTI_GLINTS = 4, error, "fgt_title: the glints' size bits are OAM hi bytes 1..2 (sprites 6..9)"
.assert FGTI_GLOW_COLOURS = 8 && FGTI_STEP = 3 && FGTI_CYCLE = 256, error, "fgt_title: the glow turns through 8, the sweep steps 3, the cycle is a byte"
.assert FGTI_QMAX = FGTI_FROM + (FGTI_SWEEP - 1) * FGTI_STEP, error, "fgt_title: the band blob does not start at the sweep's last position"

    FGTI_TABLES                         ; (tools/fgt/title_fx.py's tables)

; --- fgti_arm: everything the effects need, at scene enter --------------------
; CONTRACT fgti_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the effect tiles in OBJ VRAM, OBJ palettes 0..2, OBSEL, the OBJ
;             window registers; the window tables built empty and the channels
;             staged in the scene_mgr shadow with its HDMAEN bit set; the
;             effects' sprites parked; the state zeroed
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  forced blank and the NMI masked (scene enter)
;   tail:     rts
fgti_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgti_arm"
    lda #ES_V_FGT_TI_CHR
    sta a:$2116
    lda #.loword(fgt_title_fx_bin)
    sta a:FGTI_REGS + 2                 ; A1T
    lda #ES_R_FGT_TITLE_FX_SIZE
    sta a:FGTI_REGS + 5                 ; DAS
    sep #$20
    .a8
    lda #^fgt_title_fx_bin
    sta a:FGTI_REGS + 4
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_D_FGT_TI_UP_DMAP
    sta a:FGTI_REGS + 0
    lda #ES_D_FGT_TI_UP_BBAD
    sta a:FGTI_REGS + 1
    lda #(1 << ES_D_FGT_TI_UP_CH)
    sta a:$420B
    ; ---- OBJ palettes 0..2 --------------------------------------------------
    lda #ES_C_FGT_TI_PAL
    sta a:$2121
    ldx #0
:   lda f:fgt_title_fx_pal_bin, x
    sta a:$2122
    inx
    cpx #(ES_C_FGT_TI_PAL_WORDS * 2)
    bcc :-
    ; ---- OBJ size and base; the OBJ window: hidden outside both bands ------
    lda #((3 << 5) | ES_V_FGT_TI_CHR_OBSEL_BASE)
    sta a:$2101                         ; OBSEL: 16x16 + 32x32
    lda #$0F
    sta a:$2125                         ; WOBJSEL: OBJ windows 1 and 2, both inverted
    lda #$01
    sta a:$212B                         ; WOBJLOG: OBJ = AND (outside 1 AND outside 2)
    rep #$20
    .a16
    jsr fgti_tabs
    jsr fgti_chans
    jsr fgti_restart
    jmp fgti_park

; --- fgti_restart: the effects' clock from its first frame --------------------
; The title enters with the power-on intro (fgt_intro.asm) and calls this
; again when the intro is over, so the settled title's effects run from their
; first frame exactly as they did when the title opened on them.
; CONTRACT fgti_restart
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the frame count, glow turn and burst zeroed, the glow palette
;             due, the first sweep FGTI_INTRO frames on, table 0 on screen
;             first; TMW staged off (a sweep turns it on)
;   clobbers: A, N, Z, C
;   assumes:  the window tables as fgti_tabs built them (nothing moves them
;             until fgti_tick runs)
;   tail:     rts
fgti_restart:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgti_restart"
    stz z:TI_T
    stz z:TI_ROT
    stz z:TI_BURST
    stz z:TI_LIT
    lda #1
    sta z:TI_PALP
    lda #FGTI_INTRO                     ; the first sweep begins on frame FGTI_INTRO
    sta z:TI_S0
    lda #FGTI_TAB
    sta z:TI_BUF                        ; table 0 is on screen first
    stz z:TI_WANT
    lda #1
    sta z:TI_HOLD                       ; (until a sweep's first frame says)
    stz z:EV_TMW                        ; no window but while a sweep runs: the
    rts                                 ; evening's sprites cross these lines

; fgti_tabs: both buffers of the window tables, their runs on the band blob's
; first record (position QMAX: both bands past the right edge on every line),
; window 2's in the form for the moon as it is now; the channels staged on
; buffer 0. In/out A16 I16. Clobbers A, X.
.assert FGTI_BAND_LINES <= 127, error, "fgt_title: the bands are one repeat run"
; one table entry: a count and a pointer (the count's store is a word: the
; pointer's then covers its high byte)
.macro FGTI_ENT at, count, ptr
    lda #(count)
    sta f:ES_FGT_TI_TABS_LONG + (at) + 0, x
    lda #(ptr)
    sta f:ES_FGT_TI_TABS_LONG + (at) + 1, x
.endmacro
; CONTRACT fgti_tabs
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      as above
;   clobbers: A, X, N, Z, C, V
;   assumes:  EV_MOON is set (fgev_state)
;   tail:     rts
fgti_tabs:
    .a16
    .i16
    ldx #0
@tab:
    .a16
    .i16
    FGTI_ENT 0, FGTI_BAND_TOP, FGTI_ALL
    FGTI_ENT 3, (FGTI_REPEAT | FGTI_BAND_LINES), FGTI_RUN0
    FGTI_ENT 6, 1, FGTI_ALL             ; (1 line, non-repeat: it holds to the
    lda #0                              ; frame's end)
    sta f:ES_FGT_TI_TABS_LONG + 9, x    ; the terminator, and the pointer an
    sta f:ES_FGT_TI_TABS_LONG + 10, x   ; indirect channel fetches after it
    FGTI_ENT FGTI_TAB2 + 0, FGTI_BAND_TOP, FGTI_NONE
    lda z:EV_MOON
    cmp #EV_PARK
    bcc @moon
    FGTI_ENT FGTI_TAB2 + 3, (FGTI_REPEAT | FGTI_BAND_LINES), FGTI_RUN2
    FGTI_ENT FGTI_TAB2 + 6, 1, FGTI_NONE
    lda #0
    sta f:ES_FGT_TI_TABS_LONG + FGTI_TAB2 + 9, x
    sta f:ES_FGT_TI_TABS_LONG + FGTI_TAB2 + 10, x
    bra @next
@moon:
    .a16
    .i16
    FGTI_ENT FGTI_TAB2 + 3, (FGTI_REPEAT | FGTI_MOON_L0), FGTI_RUN2
    FGTI_ENT FGTI_TAB2 + 6, FGTI_MOON_L1, FGTI_BOX + 0
    FGTI_ENT FGTI_TAB2 + 9, FGTI_MOON_L2, FGTI_BOX + 2
    FGTI_ENT FGTI_TAB2 + 12, FGTI_MOON_L3, FGTI_BOX + 4
    FGTI_ENT FGTI_TAB2 + 15, 1, FGTI_NONE
    lda #0
    sta f:ES_FGT_TI_TABS_LONG + FGTI_TAB2 + 18, x
    sta f:ES_FGT_TI_TABS_LONG + FGTI_TAB2 + 19, x
@next:
    .a16
    .i16
    txa
    clc
    adc #FGTI_TAB
    tax
    cpx #(FGTI_TAB * 2)
    bcs :+
    jmp @tab
:   .a16
    .i16
    lda #0
    ; (falls through: the channels on buffer 0)

; fgti_point: both channels on the buffer at offset A (0 or FGTI_TAB), from
; the next VBlank (the scene_mgr shadow's copy of each table's address goes to
; the PPU in the NMI). In/out A16 I16. Clobbers A, X.
fgti_point:
    .a16
    .i16
    clc
    adc #ES_FGT_TI_TABS
    ldx #(ES_H_FGT_TI_WIN_CH * 16)
    sta f:ES_SM_HDMA_LONG + 2, x
    adc #FGTI_TAB2                      ; (C clear)
    ldx #(ES_H_FGT_TI_WI2_CH * 16)
    sta f:ES_SM_HDMA_LONG + 2, x
    rts

; fgti_chans: the two channels' fixed bytes in the scene_mgr shadow, and their
; HDMAEN bits (scene enter). In/out A16 I16. Clobbers A, X.
; CONTRACT fgti_chans
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      as above; the channels run from the next VBlank
;   clobbers: A, X, N, Z
;   assumes:  the tables are built (fgti_tabs)
;   tail:     rts
fgti_chans:
    .a16
    .i16
    sep #$20
    .a8
    ldx #(ES_H_FGT_TI_WIN_CH * 16)
    ; CHANNEL-LINT: ok — the claim's own emitted DMAP / BBAD symbols
    lda #ES_H_FGT_TI_WIN_DMAP
    sta f:ES_SM_HDMA_LONG + 0, x
    lda #ES_H_FGT_TI_WIN_BBAD
    sta f:ES_SM_HDMA_LONG + 1, x
    lda #ES_FGT_TI_TABS_BANK
    sta f:ES_SM_HDMA_LONG + 4, x
    lda #^fgt_title_band_bin            ; the indirect data's bank
    sta f:ES_SM_HDMA_LONG + 7, x
    ldx #(ES_H_FGT_TI_WI2_CH * 16)
    ; CHANNEL-LINT: ok — the claim's own emitted DMAP / BBAD symbols
    lda #ES_H_FGT_TI_WI2_DMAP
    sta f:ES_SM_HDMA_LONG + 0, x
    lda #ES_H_FGT_TI_WI2_BBAD
    sta f:ES_SM_HDMA_LONG + 1, x
    lda #ES_FGT_TI_TABS_BANK
    sta f:ES_SM_HDMA_LONG + 4, x
    lda #^fgt_title_band_bin
    sta f:ES_SM_HDMA_LONG + 7, x
    lda z:ES_SM_NMI + 2
    ora #((1 << ES_H_FGT_TI_WIN_CH) | (1 << ES_H_FGT_TI_WI2_CH))
    sta z:ES_SM_NMI + 2                 ; HDMAEN shadow
    rep #$20
    .a16
    rts

; --- fgti_park: the effects' sprites off screen (scene exit, and arm) ---------
; CONTRACT fgti_park
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the feature's OAM entries parked off screen, small, x bit 8 clear
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgti_park:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgti_park"
    ldx #((ES_O_FGT_TI_OAM_SPRITES - 1) * 4)
:   lda #FGTI_PARK
    sta a:FGTI_OAM + 0, x
    stz a:FGTI_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
    ldx #((ES_O_FGT_TI_OAM_SPRITES + 3) / 4 - 1)
    sep #$20
    .a8
:   stz a:FGTI_OAM_HI, x
    dex
    bpl :-
    rep #$20
    .a16
    rts

; --- fgti_disarm: leave nothing for the next scene (scene exit) ---------------
; CONTRACT fgti_disarm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the sprites parked; the OBJ window registers back to off (the
;             menu does not write them, and a window left on would mask its
;             sprites)
;   clobbers: A, X, N, Z, C
;   assumes:  forced blank (scene exit); scene_mgr has turned HDMA off
;   tail:     rts
fgti_disarm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgti_disarm"
    sep #$20
    .a8
    stz a:$2125                         ; WOBJSEL
    stz a:$212B                         ; WOBJLOG
    stz a:$212E                         ; TMW
    rep #$20
    .a16
    jmp fgti_park

; --- fgti_nmi: the glow's palette, turned -------------------------------------
; (in bank $80 whatever segment the scene puts this file in: sm_nmi_hook jsr's
; it — the title's other code may be in FARCODE, vendor/rom/exhirom_6m.cfg)
.pushseg
.segment "CODE"
; CONTRACT fgti_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      OBJ palette 2's colours 1..8 written turned by TI_ROT, if due
;   clobbers: A, X, Y, N, Z, C
;   assumes:  VBlank
;   tail:     rts
fgti_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgti_nmi"
    lda z:TI_PALP
    beq @out
    stz z:TI_PALP
    lda #(ES_C_FGT_TI_PAL + 32 + 1)
    sta a:$2121
    rep #$20
    .a16
    lda z:TI_ROT
    asl
    tax                                 ; the turn, as an offset into the eight
    sep #$20
    .a8
    ldy #FGTI_GLOW_COLOURS
@c:
    .a8
    .i16
    lda f:fgt_title_fx_pal_bin + (32 + 1) * 2, x
    sta a:$2122
    lda f:fgt_title_fx_pal_bin + (32 + 1) * 2 + 1, x
    sta a:$2122
    inx
    inx
    cpx #(FGTI_GLOW_COLOURS * 2)
    bcc :+
    ldx #0
:   .a8
    .i16
    dey
    bne @c
@out:
    .a8
    .i16
    rts
.popseg

; --- fgti_tick: the frame's effects -------------------------------------------
; TICK: ok — a title-screen look, counted in frames of picture; drives nothing
; CONTRACT fgti_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = non-zero while PRESS START is on screen this frame
;   out:      the glow's sprites placed (or parked with the prompt) and its
;             palette turn staged; the glints' sprites; the sweep's sprites
;             and its window table for the next frame
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  once a frame from the title's tick
;   tail:     rts
fgti_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgti_tick"
    pha
    inc z:TI_T
    lda z:TI_T
    and #(FGTI_GLOW_TURN - 1)
    cmp #(FGTI_GLOW_TURN / 2)           ; (not on a frame the prompt's text goes)
    bne :+
    lda z:TI_ROT
    inc a
    and #(FGTI_GLOW_COLOURS - 1)
    sta z:TI_ROT
    lda #1
    sta z:TI_PALP
:   .a16
    .i16
    ; ---- the glow: with the prompt, or not at all ---------------------------
    pla
    beq @noglow
    .repeat ::FGTI_GLOW_N, GI
        lda #((::FGTI_GLOW_X + GI * 16) | (::FGTI_GLOW_Y << 8))
        sta a:FGTI_OAM + FGTI_O_GLOW + GI * 4
        lda f:fgti_glow_tiles + GI * 2
        ora #(FGTI_ATTR_GLOW << 8)
        sta a:FGTI_OAM + FGTI_O_GLOW + GI * 4 + 2
    .endrepeat
    bra @glints
@noglow:
    .a16
    .i16
    ldx #((FGTI_GLOW_N - 1) * 4)
:   lda #FGTI_PARK
    sta a:FGTI_OAM + FGTI_O_GLOW, x
    dex
    dex
    dex
    dex
    bpl :-
@glints:
    .a16
    .i16
    jsr fgti_glints
    jmp fgti_sweep

; the glint's frames: small, medium, large, medium, small (tile numbers)
fgti_glint_seq:
    .byte FGTI_STAR_S, FGTI_STAR_S, FGTI_STAR_S, FGTI_STAR_M, FGTI_STAR_M, FGTI_STAR_M
    .byte FGTI_STAR_L, FGTI_STAR_L, FGTI_STAR_L, FGTI_STAR_L, FGTI_STAR_L, FGTI_STAR_L
    .byte FGTI_STAR_M, FGTI_STAR_M, FGTI_STAR_M, FGTI_STAR_S, FGTI_STAR_S, FGTI_STAR_S
.assert * - fgti_glint_seq = FGTI_GLINT_LEN, error, "fgt_title: the glint's frames are not FGTI_GLINT_LEN"
; a glint's 32x32 size bit, as a word over OAM hi bytes 1..2 (sprites 6..9)
fgti_size_bit:
    .word 1 << 5, 1 << 7, 1 << 9, 1 << 11

; fgti_glints: the four glints' sprites. In/out A16 I16. Clobbers A, X, Y.
fgti_glints:
    .a16
    .i16
    stz z:TI_HI
    lda #FGTI_GLINT_GAP
    sta z:TI_I                          ; each spot this much later than the last
    lda z:TI_BURST
    beq @sched
    lda #FGTI_GLINT_LEN                 ; the code's burst: every spot, together
    sec
    sbc z:TI_BURST
    dec z:TI_BURST
    stz z:TI_I
    bra @first
@sched:
    .a16
    .i16
    lda z:TI_T
    sec
    sbc z:TI_S0
    and #(FGTI_CYCLE - 1)
    sec
    sbc #FGTI_GLINT_AT
@first:
    .a16
    .i16
    sta z:TI_P                          ; spot 0's frame of its glint
    ldx z:TI_BURST
    bne @lit
    cmp #((FGTI_GLINTS - 1) * FGTI_GLINT_GAP + FGTI_GLINT_LEN)
    bcc @lit
    lda z:TI_LIT                        ; no spot is due: park them, once
    bne :+
    rts
:   .a16
    .i16
    stz z:TI_LIT
    bra @go
@lit:
    .a16
    .i16
    sta z:TI_LIT                        ; (0 on the first spot's first frame:
    inc z:TI_LIT                        ; one more)
@go:
    .a16
    .i16
    ldy #0
@spot:
    .a16
    .i16
    tya
    asl
    asl
    sta z:TI_T0                         ; k * 4: its OAM entry, its positions
    lda z:TI_P
    cmp #FGTI_GLINT_LEN
    bcs @off
    tax
    lda f:fgti_glint_seq, x
    and #255
    sta z:TI_T1                         ; the frame's tile
    ldx z:TI_T0
    cmp #FGTI_STAR_L
    bne @small
    phx
    tya
    asl
    tax
    lda f:fgti_size_bit, x
    tsb z:TI_HI
    plx
    lda f:fgti_glint_pos + 2, x         ; the 32x32's first OAM word
    bra @put
@small:
    .a16
    .i16
    lda f:fgti_glint_pos + 0, x         ; ...a 16x16's
@put:
    .a16
    .i16
    sta a:FGTI_OAM + FGTI_O_GLINT + 0, x
    lda z:TI_T1
    ora #(FGTI_ATTR_STAR << 8)
    sta a:FGTI_OAM + FGTI_O_GLINT + 2, x
    bra @next
@off:
    .a16
    .i16
    ldx z:TI_T0
    lda #FGTI_PARK
    sta a:FGTI_OAM + FGTI_O_GLINT + 0, x
@next:
    .a16
    .i16
    lda z:TI_P
    sec
    sbc z:TI_I
    sta z:TI_P
    iny
    cpy #FGTI_GLINTS
    bcc @spot
    lda z:TI_HI                         ; sprites 4..11's size bits (only the
    sta a:FGTI_OAM_HI + 1               ; glints are ever large; X9 always clear)
    rts

; fgti_sweep: the sweep's sprites, and the window table for the next frame.
; (the band blob is the window per line; fgti_tabs says how it is read)
; In/out A16 I16. Clobbers A, X, Y.
fgti_sweep:
    .a16
    .i16
    lda z:TI_WANT                       ; the code's, held back by a train
    beq :+
    jsr fgev_clear
    bcc :+
    lda z:TI_T
    sta z:TI_S0
:   .a16
    .i16
    lda z:TI_T
    sec
    sbc z:TI_S0
    and #(FGTI_CYCLE - 1)
    bne @running
    ; ---- a cycle's first frame: a sweep, if no train is on or due -----------
    ; (the logo's lit sprites and the train's on one line are more than the
    ; PPU draws; and the sweep's windows would hide the train)
    jsr fgev_clear
    lda #0
    rol                                 ; C: clear
    eor #1
    sta z:TI_HOLD
    beq :+
    lda z:EV_TMW                        ; refused: the code may have restarted
    bne @stop                           ; the cycle in the middle of a sweep,
    rts                                 ; and that sweep ends here (tested, so
:   .a16                                ; that a refusal costs a train's frame
    .i16                                ; nothing)
    stz z:TI_WANT
    jsr fgti_tabs                       ; the tables, for the moon as it is
    lda #FGTI_TAB
    sta z:TI_BUF
    lda #(1 << 4)
    sta z:EV_TMW                        ; the window masks OBJ on the main screen
    lda #0
    bra @on
@running:
    .a16
    .i16
    ldx z:TI_HOLD
    bne @idle
    cmp #FGTI_SWEEP
    bcc @on
    bne @idle                           ; between sweeps nothing changes: the
@stop:
    .a16
    .i16
    stz z:EV_TMW                        ; windows went off and the sprites were
    ldx #((FGTI_SHINE_N - 1) * 4)       ; parked on the frame the sweep ended
:   lda #FGTI_PARK                      ; (this one)
    sta a:FGTI_OAM + FGTI_O_SHINE, x
    dex
    dex
    dex
    dex
    bpl :-
@idle:
    .a16
    .i16
    rts
@on:
    .a16
    .i16
    sta z:TI_T0
    asl
    clc
    adc z:TI_T0                         ; phase * FGTI_STEP (3)
    clc
    adc #.loword(FGTI_FROM)
    sta z:TI_P                          ; the top pair's band position
    lda z:TI_T0
    bne @bands                          ; placed on the sweep's first frame
    ; ---- the sprites, where the letters are ---------------------------------
    ; (X walks the table, read long — it may be in the far bank — and Y the
    ; OAM entries)
    ldy #0
    ldx #0
@spr:
    .a16
    .i16
    lda f:fgti_shine_tab + 2, x         ; y: the sprite's first line (as this
    xba                                 ; picture's lines are counted: measured)
    ora f:fgti_shine_tab + 0, x         ; x (0..255: title_fx.py)
    sta a:FGTI_OAM + FGTI_O_SHINE + 0, y
    lda f:fgti_shine_tab + 4, x
    ora #(FGTI_ATTR_SHINE << 8)
    sta a:FGTI_OAM + FGTI_O_SHINE + 2, y
    iny
    iny
    iny
    iny
    txa
    clc
    adc #6
    tax
    cpx #(FGTI_SHINE_N * 6)
    bcc @spr
    ; ---- the bands: the back table's run pointer, then that table on screen -
@bands:
    .a16
    .i16
    lda #FGTI_QMAX
    sec
    sbc z:TI_P                          ; the record for this position
    asl
    asl                                 ; * 4 bytes
    clc
    adc #FGTI_RUN0
    ldx z:TI_BUF
    sta f:ES_FGT_TI_TABS_LONG + FGTI_T_RUN, x
    adc #(FGTI_RUN2 - FGTI_RUN0)        ; (C clear)
    sta f:ES_FGT_TI_TABS_LONG + FGTI_TAB2 + FGTI_T_RUN, x
    txa
    jsr fgti_point                      ; on screen next frame
    lda z:TI_BUF
    eor #FGTI_TAB
    sta z:TI_BUF
    rts

; --- fgti_burst: the code landed — a sweep now and every glint at once --------
; CONTRACT fgti_burst
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the sweep's cycle restarted (its first frame is the next tick's),
;             or, with a train on screen or due, as soon as the logo is clear;
;             the glints all popping together over the next FGTI_GLINT_LEN ticks
;   clobbers: A, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgti_burst:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgti_burst"
    lda z:TI_T
    inc a
    sta z:TI_S0
    lda #FGTI_GLINT_LEN
    sta z:TI_WANT                       ; (with a train by: when it has gone)
    sta z:TI_BURST
    rts
