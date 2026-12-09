; =============================================================================
; fgt_sky.asm — SUPERFORGE GT: horizon panorama, parallax, gradient and haze
; =============================================================================
; Scene-scoped (included inside the race scope). The theme is the track
; (FGT_TRACK, fgt_floor); every blob address is base + theme * stride, the
; layout tools/fgt/pack.py writes (engine/features/fgt_tracks/feature.toml).
;
; The including ROM supplies at global scope: fgt_sky_map_bin, fgt_sky_pal_bin,
; fgt_sky_grad_bin, fgt_sky_bd_bin (their claims' blob labels) and asserts the
; sky CHR chunks consecutive beside their .incbins.
FGTK_FAR   = ES_FGT_SKY_SCR + 0         ; BG2HOFS for the far rows
FGTK_NEAR  = ES_FGT_SKY_SCR + 2         ; BG2HOFS for the near rows
FGTK_REGS  = $4300 + ES_D_FGT_SKY_UP_CH * 16
FGTK_HOFS_TAB = ES_FGT_SKY_TABS + 24    ; the 7-byte BG2HOFS table

FGTK_HALF_WORDS = 32 * 12               ; one 32-column half of the 12 rows
.assert FGTK_HALF_WORDS * 4 = FGT_SKY_MAP_SLOT, error, "fgt_sky: a theme's map is not two 32x12 halves"
.assert FGT_SKY_GRAD_SLOT = FGT_SKY_GRAD_PLANE * 4, error, "fgt_sky: a theme's gradient is not the CGADSUB + red pairs and two planes"
.assert FGT_SKY_GRAD_PLANE = 224, error, "fgt_sky: the gradient is not one byte per scanline"
.assert ES_R_FGT_SKY_CHR_CHUNKS * 4 = FGT_SKY_CHR_FIRST, error, "fgt_sky: fgt_sky_chr is not the first FGT_SKY_CHR_FIRST themes"
.assert FGT_SKY_CHR_FIRST + ES_R_FGT_SKY_CHR2_SIZE / FGT_SKY_CHR_SLOT >= FGT_N_CIRCUITS, error, "fgt_sky: the sky CHR blobs do not hold every theme"

; FGTK_CHAN: stage one HDMA channel in the scene_mgr shadow.
; WIDTH-RISK: entry and exit A16/I16; the one A8 window is a balanced sep/rep.
; Clobbers A, X. DASB (+7) is the indirect data bank — the gradient blob's —
; and is simply unused by the direct BG2HOFS channel.
.macro FGTK_CHAN ch, dmap, bbad, tab
    ldx #((ch) * 16)
    lda #(tab)
    sta f:ES_SM_HDMA_LONG+2, x
    sep #$20
    .a8
    ; CHANNEL-LINT: ok — `dmap` and `bbad` are macro parameters, and every
    ; expansion below passes the claim's own emitted ES_H_<CLAIM>_DMAP / _BBAD
    ; symbols; no encoding is narrated here.
    lda #(dmap)
    sta f:ES_SM_HDMA_LONG+0, x
    ; CHANNEL-LINT: ok — as above: the argument is the emitted _BBAD symbol.
    lda #(bbad)
    sta f:ES_SM_HDMA_LONG+1, x
    lda #ES_FGT_SKY_TABS_BANK
    sta f:ES_SM_HDMA_LONG+4, x
    lda #^::fgt_sky_grad_bin
    sta f:ES_SM_HDMA_LONG+7, x
    rep #$20
    .a16
.endmacro

; --- the near entry of fgtk_arm: run once, at the race's enter, so the body
; and its helper are in the far code bank (FARCODE, vendor/rom/exhirom_6m.cfg);
; the entry is the body behind a jsl, the same registers and widths in and out.
; CONTRACT fgtk_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK (the theme)
;   out:      as fgtk_arm_far (below)
;   clobbers: A, X, Y, N, Z, C, V, the fgt_fscr scratch
;   assumes:  forced blank and the NMI masked (scene enter). The caller ORs
;             the four enable bits into the HDMAEN shadow
;   tail:     rts
fgtk_arm:
    .a16
    .i16
    jsl fgtk_arm_far
    rts

.pushseg
.segment "FARCODE"
; --- fgtk_grad_off: theme -> its offset in the gradient blob -------------------
; In: A = theme (= FGT_TRACK). Out: A = theme * FGT_SKY_GRAD_SLOT
; (896 = 512 + 256 + 128: the red plane's CGADSUB + red pairs, then green and
; blue — tools/fgt/pack.py).
.assert FGT_SKY_GRAD_SLOT = 512 + 256 + 128, error, "fgt_sky: fgtk_grad_off multiplies by 896"
fgtk_grad_off:
    .a16
    .i16
    .repeat 7
        asl
    .endrepeat                          ; * 128
    sta z:FGTF_T
    asl                                 ; * 256
    clc
    adc z:FGTF_T
    sta z:FGTF_T
    lda z:FGT_TRACK
    xba
    asl                                 ; * 512
    clc
    adc z:FGTF_T
    rts

; --- fgtk_arm: everything the sky band needs, for the selected track --------
; CONTRACT fgtk_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK (the layout; its circuit is the theme)
;   out:      BG2 CHR / map / palette and the backdrop uploaded; BG2 and the
;             colour-math registers written; the three gradient channels and
;             the BG2HOFS channel staged in the scene_mgr shadow
;   clobbers: A, X, Y, N, Z, C, V, the fgt_fscr scratch
;   assumes:  forced blank and the NMI masked (scene enter). The caller ORs
;             the four enable bits into the HDMAEN shadow
;   tail:     rtl (behind fgtk_arm, a jsl away)
fgtk_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtk_arm"
    ; (new tracks) the sky is the CIRCUIT's: the layout's circuit from its
    ; parameter record (main.asm fgt_lparam_tab; layout 11 shows circuit 5's).
    ; FGT_TRACK holds the theme for the body's reads, then the layout again
    lda z:FGT_TRACK
    pha
    asl
    asl
    asl
    tax
    lda f:fgt_lparam_tab + LP_CIRCUIT, x
    and #255
    sta z:FGT_TRACK
    jsr fgtk_arm_body
    pla
    sta z:FGT_TRACK
    rtl

fgtk_arm_body:
    .a16
    .i16
    ; ---- CHR: 8 KB from chunk (theme >> 2), offset (theme & 3) * 8192 — the
    ; first FGT_SKY_CHR_FIRST themes in fgt_sky_chr's consecutive windows,
    ; (new tracks) the rest in the third window, fgt_sky_chr2 ---------------
    lda #ES_V_FGT_SKY_CHR
    sta a:$2116
    lda #FGT_SKY_CHR_SLOT
    sta a:FGTK_REGS + 5
    lda z:FGT_TRACK
    and #3
    xba
    asl
    asl
    asl
    asl
    asl                                 ; * 8192
    tax
    lda z:FGT_TRACK
    cmp #FGT_SKY_CHR_FIRST
    bcs @chr2
    txa
    clc
    adc #ES_R_FGT_SKY_CHR_T0_ADDR
    sta a:FGTK_REGS + 2
    lda z:FGT_TRACK
    lsr
    lsr
    clc
    adc #ES_R_FGT_SKY_CHR_T0_BANK
    bra @chr
@chr2:
    .a16
    .i16
    txa
    clc
    adc #ES_R_FGT_SKY_CHR2_ADDR
    sta a:FGTK_REGS + 2
    lda #ES_R_FGT_SKY_CHR2_BANK
@chr:
    .a16
    .i16
    sep #$20
    .a8
    sta a:FGTK_REGS + 4
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_D_FGT_SKY_UP_DMAP
    sta a:FGTK_REGS + 0
    lda #ES_D_FGT_SKY_UP_BBAD
    sta a:FGTK_REGS + 1
    lda #(1 << ES_D_FGT_SKY_UP_CH)
    sta a:$420B
    ; ---- map: the left 32x12 half, then the right ---------------------------
    lda #^fgt_sky_map_bin
    sta a:FGTK_REGS + 4
    rep #$20
    .a16
    ; theme * 1536 = theme * 1024 + theme * 512
    lda z:FGT_TRACK
    xba
    asl
    sta z:FGTF_T                        ; * 512
    asl
    clc
    adc z:FGTF_T
    clc
    adc #.loword(fgt_sky_map_bin)
    sta a:FGTK_REGS + 2                 ; A1T walks through both halves
    lda #ES_V_FGT_SKY_MAP
    sta a:$2116
    lda #(FGTK_HALF_WORDS * 2)
    sta a:FGTK_REGS + 5
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_SKY_UP_CH)
    sta a:$420B
    rep #$20
    .a16
    lda #(ES_V_FGT_SKY_MAP + (1 << 10)) ; the second 32-wide screen
    sta a:$2116
    lda #(FGTK_HALF_WORDS * 2)
    sta a:FGTK_REGS + 5                 ; DAS is single-shot: re-arm
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_SKY_UP_CH)
    sta a:$420B
    ; ---- palettes: 32 words at the claimed CGRAM base ----------------------
    lda #ES_C_FGT_SKY_PAL
    sta a:$2121
    rep #$20
    .a16
    lda z:FGT_TRACK
    xba
    lsr
    lsr                                 ; * 64
    tax
    ldy #64
    sep #$20
    .a8
@pal:
    .a8
    .i16
    lda f:fgt_sky_pal_bin, x
    sta a:$2122
    inx
    dey
    bne @pal
    ; ---- the backdrop colour ----------------------------------------------
    lda #ES_C_FGT_BACKDROP
    sta a:$2121
    rep #$20
    .a16
    lda z:FGT_TRACK
    asl
    tax
    sep #$20
    .a8
    lda f:fgt_sky_bd_bin, x
    sta a:$2122
    lda f:fgt_sky_bd_bin + 1, x
    sta a:$2122
    ; ---- BG2 registers ------------------------------------------------------
    lda #(ES_V_FGT_SKY_MAP_SC_BASE | 1) ; 64x32: two screens side by side
    sta a:$2108
    lda #(ES_V_FGT_SKY_CHR_NBA << 4)
    sta a:$210B                         ; BG12NBA: BG2 CHR base in bits 4-7
    lda #255
    sta a:$2110                         ; BG2VOFS = -1: the PPU draws BG row
    lda #3                              ; (line + 1 + VOFS), so line 0 shows
    sta a:$2110                         ; map row 0
    ; ---- colour math: add the fixed colour to BG1 and the backdrop --------
    lda #0
    sta a:$2130                         ; CGWSEL: fixed colour, never clipped
    lda #((1 << 0) | (1 << 5))
    sta a:$2131                         ; CGADSUB: add; BG1 + backdrop (a seed:
                                        ; fgt_gr rewrites it every line, BG2
                                        ; joining on the seam haze's lines)
    ; ---- gradient index tables: [repeat 127, p] [repeat 97, p + 127 units]
    ; [0] — a unit is one line's bytes: the red channel's a CGADSUB + red
    ; pair (mode 1, $2131 then $2132), the green and blue channels' one byte
    sep #$20
    .a8
    ldx #0
@hdr:
    .a8
    .i16
    lda #255                            ; repeat | 127
    sta f:ES_FGT_SKY_TABS_LONG + 0, x
    lda #(128 | (FGT_SKY_GRAD_PLANE - 127))
    sta f:ES_FGT_SKY_TABS_LONG + 3, x
    lda #0
    sta f:ES_FGT_SKY_TABS_LONG + 6, x
    sta f:ES_FGT_SKY_TABS_LONG + 7, x   ; (HDMA fetches one byte past the
                                        ; terminator before it stops)
    rep #$20
    .a16
    txa
    clc
    adc #8
    tax
    sep #$20
    .a8
    cpx #24
    bcc @hdr
    rep #$20
    .a16
    lda z:FGT_TRACK
    jsr fgtk_grad_off
    clc
    adc #.loword(fgt_sky_grad_bin)
    sta f:ES_FGT_SKY_TABS_LONG + 1      ; red: the CGADSUB + red pairs
    clc
    adc #(127 * 2)
    sta f:ES_FGT_SKY_TABS_LONG + 4
    clc
    adc #((FGT_SKY_GRAD_PLANE - 127) * 2)
    sta f:ES_FGT_SKY_TABS_LONG + 9      ; green
    clc
    adc #127
    sta f:ES_FGT_SKY_TABS_LONG + 12
    clc
    adc #(FGT_SKY_GRAD_PLANE - 127)
    sta f:ES_FGT_SKY_TABS_LONG + 17     ; blue
    clc
    adc #127
    sta f:ES_FGT_SKY_TABS_LONG + 20
    ; ---- the BG2HOFS table: [SKY_SPLIT, far] [1, near] [0] -----------------
    sep #$20
    .a8
    lda #FGT_SKY_SPLIT
    sta f:ES_FGT_SKY_TABS_LONG + 24
    lda #1
    sta f:ES_FGT_SKY_TABS_LONG + 27
    lda #0
    sta f:ES_FGT_SKY_TABS_LONG + 30
    rep #$20
    .a16
    lda #0
    sta f:ES_FGT_SKY_TABS_LONG + 25
    sta f:ES_FGT_SKY_TABS_LONG + 28
    ; ---- channel shadows ----------------------------------------------------
    FGTK_CHAN ES_H_FGT_GR_CH, ES_H_FGT_GR_DMAP, ES_H_FGT_GR_BBAD, ES_FGT_SKY_TABS + 0
    FGTK_CHAN ES_H_FGT_GG_CH, ES_H_FGT_GG_DMAP, ES_H_FGT_GG_BBAD, ES_FGT_SKY_TABS + 8
    FGTK_CHAN ES_H_FGT_GB_CH, ES_H_FGT_GB_DMAP, ES_H_FGT_GB_BBAD, ES_FGT_SKY_TABS + 16
    FGTK_CHAN ES_H_FGT_SKY_HOFS_CH, ES_H_FGT_SKY_HOFS_DMAP, ES_H_FGT_SKY_HOFS_BBAD, FGTK_HOFS_TAB
    rts
.popseg

; --- fgtk_scroll: the two parallax scrolls from the camera heading ----------
; CONTRACT fgtk_scroll
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the camera heading (65536 = one turn)
;   out:      FGTK_NEAR = heading / 64 (the panorama passes twice per turn),
;             FGTK_FAR = half that
;   clobbers: A, N, Z, C
;   assumes:  once per frame from the scene tick; the NMI hook copies the
;             pair into the HDMA table
;   tail:     rts
fgtk_scroll:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtk_scroll"
    .repeat 6
        lsr
    .endrepeat
    sta z:FGTK_NEAR
    lsr
    sta z:FGTK_FAR
    rts

; --- fgtk_nmi: the scrolls into the BG2HOFS table (VBlank) ------------------
; CONTRACT fgtk_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      the HDMA table's two scroll words rewritten
;   clobbers: A, N, Z
;   assumes:  VBlank — HDMA is not reading the table
;   tail:     rts
fgtk_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgtk_nmi"
    rep #$20
    .a16
    lda z:FGTK_FAR
    sta f:ES_FGT_SKY_TABS_LONG + 25
    lda z:FGTK_NEAR
    sta f:ES_FGT_SKY_TABS_LONG + 28
    sep #$20
    .a8
    rts
