; =============================================================================
; fgt_screen_fade.asm — SUPERFORGE GT: the title's intro on fgt_screen's layers
; =============================================================================
; Scene-scoped, the title only (scenes/title.asm includes it after
; fgt_screen.asm). fgt_screen owns BG1/BG2 and the BG palettes; the title's
; power-on intro (fgt_title's fgt_intro.asm drives it) needs three things of
; them, and they are here so the layers keep one owner:
;
;   the card     the SuperForge logo's card (its panel, diagonal lines and
;                words — tools/fgt/intro_fx.py) on BG2: its tiles after the
;                panel tiles, its map in its own tilemap, BG2SC pointed at it
;                at enter and back at the (cleared) panel map when it is done
;   the levels   the BG palettes at a level 0..16 — the card's palette alone
;                (everything else black), or the title picture's — built in
;                the frame into fgt_scr_pbuf and copied to CGRAM 0..127 in
;                VBlank. Level 16 is the palette blob exactly.
;
; The including ROM supplies fgt_intro_card_chr_bin / _map_bin / _pal_bin and
; fgt_ui_title_pal_bin at global scope, and fgt_intro.inc.
FS_DIRTY = ES_FGT_SCRV + 0              ; non-zero: copy the buffer in VBlank
FS_BG2SC = ES_FGT_SCRV + 2              ; non-zero: write this to BG2SC in VBlank
FS_REGS  = $4300 + ES_H_FGT_SCRQ_CH * 16
FS_L     = SC_T                         ; scratch (fgt_scr's): the level * 32
FS_C     = SC_W                         ; scratch: the colour being scaled
FS_O     = SC_H                         ; scratch: the scaled colour
.assert (FGIN_PANEL_TILES + FGIN_CARD_TILES) * 16 <= ES_V_FGT_PAN_CHR_WORDS, error, "fgt_screen_fade: the card's tiles do not fit after the panels"
.assert ES_R_FGT_UI_PANELS_SIZE <= FGIN_PANEL_TILES * 32, error, "fgt_screen_fade: the panel tiles run into the card's"
.assert ES_FGT_SCR_PBUF_SIZE = ES_C_FGT_SCR_PAL_WORDS * 2, error, "fgt_screen_fade: the buffer is not the BG palettes"

; level * 32 + v -> round(v * level / 16), v a 5-bit channel, level 0..16
fgsc_lvl_tab:
.repeat 17, L
  .repeat 32, V
    .byte (V * L + 8) / 16
  .endrepeat
.endrepeat

; --- fgsc_card_arm: the card on BG2 and the BG palettes black (scene enter) ---
; CONTRACT fgsc_card_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the card's tiles after the panel tiles, its map in fgt_card_map,
;             BG2SC on that map; CGRAM 0..127 and the buffer all black; no
;             VBlank work pending
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  forced blank and the NMI masked; after fgsc_load
;   tail:     rts
fgsc_card_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_card_arm"
    ldx #.loword(fgt_intro_card_chr_bin)
    ldy #(ES_V_FGT_PAN_CHR + FGIN_PANEL_TILES * 16)
    lda #(FGIN_CARD_TILES * 32)
    FGSC_DMA #^fgt_intro_card_chr_bin
    ldx #.loword(fgt_intro_card_map_bin)
    ldy #ES_V_FGT_CARD_MAP
    lda #FGSC_MAP_BYTES
    FGSC_DMA #^fgt_intro_card_map_bin
    ldx #0
:   lda #0
    sta f:ES_FGT_SCR_PBUF_LONG, x
    inx
    inx
    cpx #ES_FGT_SCR_PBUF_SIZE
    bcc :-
    stz z:FS_DIRTY
    stz z:FS_BG2SC
    sep #$20
    .a8
    lda #ES_V_FGT_CARD_MAP_SC_BASE
    sta a:$2108                         ; BG2SC: the card
    stz a:$2121
    ldx #(ES_C_FGT_SCR_PAL_WORDS * 2)
:   stz a:$2122                         ; CGRAM 0..127: black
    dex
    bne :-
    rep #$20
    .a16
    rts

; --- fgsc_card_off: BG2 back on the panel map (in the next VBlank) ------------
; CONTRACT fgsc_card_off
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      BG2SC staged: the panel map (fgsc_load cleared it), so BG2 is
;             as fgt_screen leaves it for the title
;   clobbers: A
;   assumes:  nothing
;   tail:     rts
fgsc_card_off:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_card_off"
    lda #ES_V_FGT_PAN_MAP_SC_BASE
    sta z:FS_BG2SC
    rts

; --- fgsc_fade_card: the BG palettes: the card's at level A, the rest black ---
; CONTRACT fgsc_fade_card
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the level, 0..16
;   out:      the buffer: palette FGIN_CARD_PAL = the card's colours scaled,
;             every other word 0; staged for VBlank
;   clobbers: A, X, Y, N, Z, C, V, the fgt_scr scratch
;   assumes:  not in VBlank's copy (the main thread)
;   tail:     rts
fgsc_fade_card:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_fade_card"
    jsr fgsc_level
    ldx #0
:   lda #0
    sta f:ES_FGT_SCR_PBUF_LONG, x
    inx
    inx
    cpx #ES_FGT_SCR_PBUF_SIZE
    bcc :-
    ldx #0
@c:
    .a16
    .i16
    lda f:fgt_intro_card_pal_bin, x
    jsr fgsc_scale
    sta f:ES_FGT_SCR_PBUF_LONG + FGIN_CARD_PAL * 32, x
    inx
    inx
    cpx #32
    bcc @c
    inc z:FS_DIRTY
    rts

; --- fgsc_fade_image: the BG palettes: the title picture's at level A ---------
; CONTRACT fgsc_fade_image
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the level, 0..16 (16: the palette blob exactly)
;   out:      the buffer: CGRAM 0..127 of the title picture, scaled; staged
;   clobbers: A, X, Y, N, Z, C, V, the fgt_scr scratch
;   assumes:  the main thread
;   tail:     rts
fgsc_fade_image:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_fade_image"
    jsr fgsc_level
    ldx #0
@c:
    .a16
    .i16
    lda f:fgt_ui_title_pal_bin, x
    jsr fgsc_scale
    sta f:ES_FGT_SCR_PBUF_LONG, x
    inx
    inx
    cpx #ES_FGT_SCR_PBUF_SIZE
    bcc @c
    inc z:FS_DIRTY
    rts

; fgsc_level: A = level 0..16 -> FS_L = level * 32. In/out A16 I16.
fgsc_level:
    .a16
    .i16
    cmp #17
    bcc :+
    lda #16
:   .a16
    .i16
    asl
    asl
    asl
    asl
    asl
    sta z:FS_L
    rts

; fgsc_scale: A = a BGR555 colour -> A = each channel * level / 16, rounded
; (FS_L = level * 32). In/out A16 I16; X kept. Clobbers Y, FS_C, FS_O.
fgsc_scale:
    .a16
    .i16
    sta z:FS_C
    and #31                             ; red
    ora z:FS_L
    tay
    lda a:fgsc_lvl_tab, y
    and #31
    sta z:FS_O
    lda z:FS_C                          ; green
    lsr
    lsr
    lsr
    lsr
    lsr
    and #31
    ora z:FS_L
    tay
    lda a:fgsc_lvl_tab, y
    and #31
    asl
    asl
    asl
    asl
    asl
    tsb z:FS_O
    lda z:FS_C                          ; blue
    xba
    lsr
    lsr
    and #31
    ora z:FS_L
    tay
    lda a:fgsc_lvl_tab, y
    and #31
    asl
    asl
    xba                                 ; << 10
    and #(31 << 10)                     ; (the blue channel)
    ora z:FS_O
    rts

; --- fgsc_fade_nmi: the staged palette and BG2SC (VBlank) --------------------
; WIDTH-RISK: entered and left A8 (the NMI hook's width); one balanced A16
; window for the DMA's word registers.
; CONTRACT fgsc_fade_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      a staged buffer copied to CGRAM 0..127 (one GP-DMA, 256 B); a
;             staged BG2SC written; both cleared
;   clobbers: A, N, Z, C
;   assumes:  VBlank
;   tail:     rts
fgsc_fade_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgsc_fade_nmi"
    lda z:FS_BG2SC
    beq :+
    sta a:$2108                         ; BG2SC
    stz z:FS_BG2SC
:   .a8
    .i16
    lda z:FS_DIRTY
    beq @out
    stz z:FS_DIRTY
    stz a:$2121                         ; CGADD 0
    lda #ES_H_FGT_SCRQ_DMAP
    sta a:FS_REGS + 0
    lda #ES_H_FGT_SCRQ_BBAD
    sta a:FS_REGS + 1
    lda #ES_FGT_SCR_PBUF_BANK
    sta a:FS_REGS + 4
    rep #$20
    .a16
    lda #ES_FGT_SCR_PBUF
    sta a:FS_REGS + 2
    lda #ES_FGT_SCR_PBUF_SIZE
    sta a:FS_REGS + 5                   ; DAS: set for this transfer
    sep #$20
    .a8
    lda #(1 << ES_H_FGT_SCRQ_CH)
    sta a:$420B
@out:
    .a8
    .i16
    rts
