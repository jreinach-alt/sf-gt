; =============================================================================
; fgt_screen_fade.asm — SUPERFORGE GT: the title's intro on fgt_screen's layers
; =============================================================================
; Scene-scoped, the title only (scenes/title.asm includes it after
; fgt_screen.asm). fgt_screen owns BG1/BG2 and the BG palettes; the title's
; power-on intro (fgt_title's fgt_intro.asm drives it) needs three things of
; them, and they are here so the layers keep one owner:
;
;   the card     the SuperForge logo's card (tools/fgt/intro_fx.py) on two
;                layers, so that only its lines move: the lines (the panel and
;                the dashed diagonals) on BG2, a 64x32 map (fgt_screen's
;                fgt_lines_map) scrolled one pixel left and one down a
;                frame; the words on BG1, over transparent, in the card map.
;                Both layers' tiles are the card's, after the panel tiles
;                (BG12NBA points BG1 at them too). At enter BG1SC / BG2SC /
;                BG12NBA point at the card; when it has gone dark they go
;                back to the title's — the picture on BG1, its sky (in the
;                panel map: fgt_evening.asm) on BG2, unscrolled — in one VBlank
;   the levels   the BG palettes at a level 0..16 — the card's palette alone
;                (everything else black), or the title picture's — built in
;                the frame into fgt_scr_pbuf and copied to CGRAM 0..127 in
;                VBlank. Level 16 is the palette blob exactly.
;
; The including ROM supplies fgt_intro_card_chr_bin / _map_bin / _pal_bin and
; fgt_ui_title_pal_bin at global scope, and fgt_intro.inc.
FS_DIRTY = ES_FGT_SCRV + 0              ; non-zero: copy the buffer in VBlank
FS_CARD  = ES_FGT_SCRV + 2              ; for VBlank: bit 0 the lines' scroll,
FS_CARD_SCROLL  = 1                     ; bit 1 the title's layers back
FS_CARD_RESTORE = 2
FS_S     = ES_FGT_SCRV + 4              ; the lines' scroll step, 0..FGIN_LINE_PERIOD-1
FS_REGS  = $4300 + ES_H_FGT_SCRQ_CH * 16
FS_L     = SC_T                         ; scratch (fgt_scr's): the level * 32
FS_C     = SC_W                         ; scratch: the colour being scaled
FS_O     = SC_H                         ; scratch: the scaled colour
.assert (FGIN_PANEL_TILES + FGIN_CARD_TILES) * 16 <= ES_V_FGT_PAN_CHR_WORDS, error, "fgt_screen_fade: the card's tiles do not fit after the panels"
.assert ES_R_FGT_UI_PANELS_SIZE <= FGIN_PANEL_TILES * 32, error, "fgt_screen_fade: the panel tiles run into the card's"
.assert ES_FGT_SCR_PBUF_SIZE = ES_C_FGT_SCR_PAL_WORDS * 2, error, "fgt_screen_fade: the buffer is not the BG palettes"
.assert FS_S + 2 - ES_FGT_SCRV = ES_FGT_SCRV_SIZE, error, "fgt_screen_fade: the state layout does not fill its DP claim"
.assert FGIN_WORDS_MAP_BYTES + FGIN_LINES_MAP_BYTES <= ES_R_FGT_INTRO_CARD_MAP_SIZE && FGIN_LINES_MAP_BYTES = ES_V_FGT_LINES_MAP_WORDS * 2, error, "fgt_screen_fade: the card's two maps are not the blob and the lines' claim"
.assert .loword(fgt_intro_card_map_bin) + FGIN_WORDS_MAP_BYTES + FGIN_LINES_MAP_BYTES <= $10000, error, "fgt_screen_fade: the card's maps cross a bank"
.assert ES_V_FGT_LINES_MAP_SC_BASE & 3 = 1, error, "fgt_screen_fade: the lines' map is not 64x32"
.assert FGIN_LINE_PERIOD <= 32, error, "fgt_screen_fade: the lines' scroll would show a row past the map's 256"

; level * 32 + v -> round(v * level / 16), v a 5-bit channel, level 0..16
fgsc_lvl_tab:
.repeat 17, L
  .repeat 32, V
    .byte (V * L + 8) / 16
  .endrepeat
.endrepeat

; --- fgsc_card_arm: the card on BG1 (words) and BG2 (lines), BG palettes black
; CONTRACT fgsc_card_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the card's tiles after the panel tiles; the words' map in
;             fgt_card_map on BG1 (BG1SC, and BG12NBA's BG1 half at the
;             card's tiles), the lines' 64x32 map on BG2 (BG2SC) at scroll
;             step 0; CGRAM 0..127 and the buffer all black; no VBlank work
;             pending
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
    lda #FGIN_WORDS_MAP_BYTES
    FGSC_DMA #^fgt_intro_card_map_bin
    ldx #.loword(fgt_intro_card_map_bin + FGIN_WORDS_MAP_BYTES)
    ldy #ES_V_FGT_LINES_MAP
    lda #FGIN_LINES_MAP_BYTES
    FGSC_DMA #^fgt_intro_card_map_bin
    ldx #0
:   lda #0
    sta f:ES_FGT_SCR_PBUF_LONG, x
    inx
    inx
    cpx #ES_FGT_SCR_PBUF_SIZE
    bcc :-
    stz z:FS_DIRTY
    stz z:FS_CARD
    stz z:FS_S
    sep #$20
    .a8
    lda #ES_V_FGT_CARD_MAP_SC_BASE
    sta a:$2107                         ; BG1SC: the card's words
    lda #ES_V_FGT_LINES_MAP_SC_BASE
    sta a:$2108                         ; BG2SC: its lines, 64x32
    lda #(ES_V_FGT_PAN_CHR_NBA | (ES_V_FGT_PAN_CHR_NBA << 4))
    sta a:$210B                         ; BG12NBA: both on the card's tiles
    stz a:$210F
    stz a:$210F                         ; BG2HOFS = 0 (step 0)
    lda #(FGIN_LINE_PERIOD - 1)
    sta a:$2110
    stz a:$2110                         ; BG2VOFS: map row 24 on the first line
    stz a:$2121
    ldx #(ES_C_FGT_SCR_PAL_WORDS * 2)
:   stz a:$2122                         ; CGRAM 0..127: black
    dex
    bne :-
    rep #$20
    .a16
    rts

; --- fgsc_card_off: the title's layers back (in the next VBlank) --------------
; CONTRACT fgsc_card_off
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      staged: BG1 on the picture (BG1SC, BG12NBA), BG2 on the panel
;             map (fgsc_load cleared it) and unscrolled — the layers as
;             fgsc_load leaves them for the title
;   clobbers: A
;   assumes:  the card is dark (or the picture is staged at full level)
;   tail:     rts
fgsc_card_off:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_card_off"
    lda #FS_CARD_RESTORE
    tsb z:FS_CARD
    rts

; --- fgsc_card_scroll: the lines a step down-left (in the next VBlank) --------
; One pixel left and one down a frame, along the lines' own 45 degrees. The
; pattern repeats 24 px down-left (intro_fx.py line_pattern), so the step
; wraps at FGIN_LINE_PERIOD: HOFS 0..23 and the map row on the first line
; 24..1 stay inside the 64x32 map — no edge, no seam.
; CONTRACT fgsc_card_scroll
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      FS_S advanced (mod FGIN_LINE_PERIOD) and staged
;   clobbers: A, N, Z, C
;   assumes:  the card's layers are armed (fgsc_card_arm, not yet restored)
;   tail:     rts
fgsc_card_scroll:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_card_scroll"
    lda z:FS_S
    inc a
    cmp #FGIN_LINE_PERIOD
    bcc :+
    lda #0
:   .a16
    .i16
    sta z:FS_S
    lda #FS_CARD_SCROLL
    tsb z:FS_CARD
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
    phb
    SF_SET_DB ^fgsc_lvl_tab             ; fgsc_scale's table, DB-relative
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
    plb                                 ; DB = 0 again
    inc z:FS_DIRTY
    rts

; --- fgsc_fade_image: the BG palettes: the title picture's at level A ---------
; CONTRACT fgsc_fade_image
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the level, 0..16 (16: the palette blob exactly)
;   out:      the buffer: CGRAM 0..127 of the title picture, scaled; staged.
;             Level 16 is the blob copied, not scaled (~2 lines, not ~100:
;             a skip pressed while the title song loads, ~170 lines of the
;             frame already, fits — audit A-3)
;   clobbers: A, X, Y, N, Z, C, V, the fgt_scr scratch
;   assumes:  the main thread
;   tail:     rts
fgsc_fade_image:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_fade_image"
    jsr fgsc_level
    ldx #0
    lda z:FS_L
    cmp #(16 * 32)
    bcc @scaled
@copy:
    .a16
    .i16
    lda f:fgt_ui_title_pal_bin, x
    sta f:ES_FGT_SCR_PBUF_LONG, x
    inx
    inx
    cpx #ES_FGT_SCR_PBUF_SIZE
    bcc @copy
    inc z:FS_DIRTY
    rts
@scaled:
    .a16
    .i16
    phb
    SF_SET_DB ^fgsc_lvl_tab             ; fgsc_scale's table, DB-relative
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
    plb                                 ; DB = 0 again
    inc z:FS_DIRTY
    rts

; CONTRACT fgsc_level
;   entry:    A16 I16
;   exit:     A16 I16
;   in:       A = a level, 0..16 (more: 16)
;   out:      FS_L = level * 32, fgsc_scale's
;   clobbers: A, N, Z, C
;   assumes:  nothing
;   tail:     rts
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

; CONTRACT fgsc_scale
;   entry:    A16 I16 DB=^fgsc_lvl_tab
;   exit:     A16 I16
;   in:       A = a BGR555 colour; FS_L = the level * 32 (fgsc_level)
;   out:      A = each channel * level / 16, rounded; X kept
;   clobbers: Y, N, Z, C, FS_C, FS_O
;   assumes:  the table is in the scene's code bank, which may be the far
;             one: the callers set DB round their loops
;   tail:     rts
fgsc_scale:
    .a16
    .i16
    sta z:FS_C
    and #31                             ; red
    ora z:FS_L
    tay
    lda a:fgsc_lvl_tab, y               ; FAR-LINT: ok — DB = ^fgsc_lvl_tab (the callers' loops set it)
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
    lda a:fgsc_lvl_tab, y               ; FAR-LINT: ok — DB = ^fgsc_lvl_tab (the callers' loops set it)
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
    lda a:fgsc_lvl_tab, y               ; FAR-LINT: ok — DB = ^fgsc_lvl_tab (the callers' loops set it)
    and #31
    asl
    asl
    xba                                 ; << 10
    and #(31 << 10)                     ; (the blue channel)
    ora z:FS_O
    rts

; --- fgsc_fade_nmi: the staged palette and card layers (VBlank) --------------
; (in bank $80 whatever segment the scene puts this file in: sm_nmi_hook jsr's
; it — the rest of the title may be in FARCODE, vendor/rom/exhirom_6m.cfg)
.pushseg
.segment "CODE"
; WIDTH-RISK: entered and left A8 (the NMI hook's width); one balanced A16
; window for the DMA's word registers. FS_CARD and FS_S are words whose high
; bytes are always 0 (read and cleared here by their low bytes).
; CONTRACT fgsc_fade_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      a staged scroll step written to BG2HOFS/VOFS; a staged restore
;             (the title's BG1SC, BG2SC, BG12NBA, BG2 unscrolled) written
;             after it; a staged buffer copied to CGRAM 0..127 (one GP-DMA,
;             256 B); all cleared
;   clobbers: A, N, Z, C
;   assumes:  VBlank
;   tail:     rts
fgsc_fade_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgsc_fade_nmi"
    lda z:FS_CARD
    beq @pal
    and #FS_CARD_SCROLL
    beq @rest
    lda z:FS_S
    sta a:$210F
    stz a:$210F                         ; BG2HOFS = s: the lines s px left...
    lda #(FGIN_LINE_PERIOD - 1)
    sec
    sbc z:FS_S
    sta a:$2110
    stz a:$2110                         ; ...and s px down (VOFS 23 - s)
@rest:
    .a8
    .i16
    lda z:FS_CARD
    and #FS_CARD_RESTORE
    beq @clr
    lda #ES_V_FGT_SCR_MAP_SC_BASE
    sta a:$2107                         ; BG1SC: the picture (as fgsc_load)
    lda #ES_V_FGT_PAN_MAP_SC_BASE
    sta a:$2108                         ; BG2SC: the panel map, the title's sky in it
    lda #(ES_V_FGT_SCR_CHR_NBA | (EV_BG2_NBA << 4))
    sta a:$210B                         ; BG12NBA (BG2: the title's sky, fgt_evening.asm)
    stz a:$210F
    stz a:$210F                         ; BG2HOFS = 0
    lda #255
    sta a:$2110
    lda #3
    sta a:$2110                         ; BG2VOFS = -1 (fgsc_load's)
@clr:
    .a8
    .i16
    stz z:FS_CARD
@pal:
    .a8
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
.popseg
