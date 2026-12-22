; =============================================================================
; fgt_screen.asm — SUPERFORGE GT: a front-end screen (image + panels)
; =============================================================================
; Scene-scoped (included inside the title's and the menu's .scope). Everything
; here runs under forced blank with the NMI masked: a scene enter, or the
; menu's own blanked reload between backdrops.
;
; The including ROM supplies the image blobs' labels at global scope
; (fgt_ui_<name>_chr_bin / _map_bin / _pal_bin, fgt_ui_panels_bin),
; fgsc_tab — one FGSC_REC per image, in image-id order — and fgsc_len, a word
; per image: its tile blob's length in bytes.
FGSC_TITLE = 0
FGSC_HOME  = 1
FGSC_SHOP  = 2
FGSC_EVENT = 3

; an image record (10 bytes): the three blobs' addresses and banks
FGSC_CHR   = 0                          ; .word address
FGSC_MAP   = 2                          ; .word address
FGSC_PAL   = 4                          ; .word address
FGSC_CHRB  = 6                          ; .byte bank
FGSC_MAPB  = 7                          ; .byte bank
FGSC_PALB  = 8                          ; .byte bank (+1 pad)
FGSC_REC   = 10

SC_X    = ES_FGT_SCR + 0                ; box: left column
SC_Y    = ES_FGT_SCR + 2                ;      top row
SC_W    = ES_FGT_SCR + 4                ;      width, cells (>= 2)
SC_H    = ES_FGT_SCR + 6                ;      height, cells (>= 2)
SC_TILE = ES_FGT_SCR + 8                ;      the style's top-left tile
SC_T    = ES_FGT_SCR + 10
SC_CAP  = ES_FGT_SCR + 12               ; fgsc_bar: the level the bar is capped at
FGSC_REGS = $4300 + ES_D_FGT_SCR_UP_CH * 16
FGSC_PANEL_ATTR = (1 << 10) | (1 << 13)   ; BG palette 1 (the panel palette), and
                                        ; priority: a priority BG2 tile is in
                                        ; front of the BG1 image
FGSC_MAP_BYTES  = 32 * 28 * 2
.assert ::ES_R_FGT_UI_TITLE_CHR_SIZE <= ES_V_FGT_SCR_CHR_WORDS * 2 && ::ES_R_FGT_UI_HOME_CHR_SIZE <= ES_V_FGT_SCR_CHR_WORDS * 2, error, "fgt_screen: an image's tile blob is larger than the scene's tile claim"

; FGSC_DMA: one enter-time GP-DMA to VRAM. In: A16 = byte count, X = source
; address, Y = VRAM word address; `bank` an immediate or a DP byte.
; WIDTH-RISK: entry and exit A16/I16; one balanced A8 window. Clobbers A.
.if .not .definedmacro(FGSC_DMA)       ; (two scenes include this file)
.macro FGSC_DMA bank
    sta a:FGSC_REGS + 5                 ; DAS (single-shot: set every transfer)
    stx a:FGSC_REGS + 2                 ; A1T
    sty a:$2116                         ; VMADD
    sep #$20
    .a8
    lda bank
    sta a:FGSC_REGS + 4                 ; A1B
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_D_FGT_SCR_UP_DMAP
    sta a:FGSC_REGS + 0
    lda #ES_D_FGT_SCR_UP_BBAD
    sta a:FGSC_REGS + 1
    lda #(1 << ES_D_FGT_SCR_UP_CH)
    sta a:$420B
    rep #$20
    .a16
.endmacro
.endif

; --- fgsc_load: image A on BG1, an empty panel layer on BG2 -----------------
; CONTRACT fgsc_load
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the image id (FGSC_TITLE / _HOME / _SHOP / _EVENT)
;   out:      the image's tiles, map and all eight BG palettes loaded; the
;             panel tiles loaded and the panel map cleared (not for the
;             title, whose own code fills them); BGMODE, TM and
;             the BG1 / BG2 registers written
;   clobbers: A, X, Y, N, Z, C, V, the fgt_scr scratch
;   assumes:  forced blank and the NMI masked
;   tail:     rts
fgsc_load:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_load"
    asl
    tay                                 ; id * 2: its entry in fgsc_len
    sta z:SC_T
    asl
    asl
    clc
    adc z:SC_T                          ; id * 10
    sta z:SC_T
    ; ---- image tiles: this image's own blob, all of it and no more ---------
    tax
    lda a:fgsc_len, y
    sta z:SC_Y                          ; (scratch: its length)
    lda a:fgsc_tab + FGSC_CHRB, x
    sta z:SC_X                          ; (bank in the low byte)
    lda a:fgsc_tab + FGSC_CHR, x
    tax
    ldy #ES_V_FGT_SCR_CHR
    lda z:SC_Y
    FGSC_DMA z:SC_X
    ; ---- image map: 28 rows ------------------------------------------------
    ldx z:SC_T
    lda a:fgsc_tab + FGSC_MAPB, x
    sta z:SC_X
    lda a:fgsc_tab + FGSC_MAP, x
    tax
    ldy #ES_V_FGT_SCR_MAP
    lda #FGSC_MAP_BYTES
    FGSC_DMA z:SC_X
    ; ---- (the title has no panels: its sky's map and the stars' tiles take
    ; their places, fgt_title's fgt_evening.asm fgev_arm) --------------------
    lda z:SC_T
    beq @pal
    ; ---- panel tiles -------------------------------------------------------
    ldx #.loword(fgt_ui_panels_bin)
    ldy #ES_V_FGT_PAN_CHR
    lda #ES_R_FGT_UI_PANELS_SIZE
    FGSC_DMA #^fgt_ui_panels_bin
    ; ---- the panel map: every cell the blank tile, panel palette ----------
    lda #ES_V_FGT_PAN_MAP
    sta a:$2116
    ldx #ES_V_FGT_PAN_MAP_WORDS
    lda #FGSC_PANEL_ATTR
:   sta a:$2118
    dex
    bne :-
@pal:
    .a16
    .i16
    ; ---- palettes: CGRAM 0..127 through a long pointer ---------------------
    ldx z:SC_T
    lda a:fgsc_tab + FGSC_PAL, x
    sta z:SC_X
    lda a:fgsc_tab + FGSC_PALB, x
    sta z:SC_X + 2
    sep #$20
    .a8
    stz a:$2121
    ldy #0
:   lda [<SC_X], y
    sta a:$2122
    iny
    cpy #(ES_C_FGT_SCR_PAL_WORDS * 2)
    bcc :-
    ; ---- registers ---------------------------------------------------------
    lda #(1 | (1 << 3))
    sta a:$2105                         ; BGMODE: mode 1, BG3 priority
    lda #ES_V_FGT_SCR_MAP_SC_BASE
    sta a:$2107                         ; BG1SC
    lda #ES_V_FGT_PAN_MAP_SC_BASE
    sta a:$2108                         ; BG2SC
    lda #(ES_V_FGT_SCR_CHR_NBA | (ES_V_FGT_PAN_CHR_NBA << 4))
    sta a:$210B                         ; BG12NBA
    stz a:$210D
    stz a:$210D                         ; BG1HOFS = 0
    stz a:$210F
    stz a:$210F                         ; BG2HOFS = 0
    lda #255                            ; VOFS = -1: the PPU draws BG row
    sta a:$210E                         ; (line + 1 + VOFS), so line 0 shows
    lda #3                              ; map row 0
    sta a:$210E
    lda #255
    sta a:$2110
    lda #3
    sta a:$2110
    lda #((1 << 0) | (1 << 1) | (1 << 2) | (1 << 4))
    sta a:$212C                         ; TM: BG1 + BG2 + BG3 + OBJ
    rep #$20
    .a16
    rts

; --- fgsc_box: a 9-slice panel on BG2 ---------------------------------------
; CONTRACT fgsc_box
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       SC_X / SC_Y / SC_W / SC_H in cells (W, H >= 2); SC_TILE = the
;             style's top-left tile (its nine tiles are TL T TR L C R BL B BR
;             in that order)
;   out:      the box written to the panel map
;   clobbers: A, X, Y, N, Z, C, V, SC_T
;   assumes:  forced blank and the NMI masked: this writes the VRAM port
;   tail:     rts
fgsc_box:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_box"
    sep #$20
    .a8
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    rep #$20
    .a16
    lda z:SC_Y
    asl
    asl
    asl
    asl
    asl
    clc
    adc z:SC_X
    clc
    adc #ES_V_FGT_PAN_MAP
    sta z:SC_T                          ; the row's VRAM address
    ldy z:SC_H                          ; rows left
    lda z:SC_TILE                       ; this row's left tile
@row:
    .a16
    .i16
    pha
    lda z:SC_T
    sta a:$2116
    clc
    adc #32
    sta z:SC_T
    pla
    pha
    ora #FGSC_PANEL_ATTR
    sta a:$2118                         ; left
    inc a
    ldx z:SC_W
    dex
    dex
    beq @right
:   sta a:$2118                         ; middle, W - 2 times
    dex
    bne :-
@right:
    .a16
    .i16
    inc a
    sta a:$2118                         ; right
    pla
    ; the next row's tiles: the top row is used once, the bottom row last
    dey
    beq @done
    cpy #1
    beq @bottom
    lda z:SC_TILE
    clc
    adc #3                              ; a middle row
    bra @row
@bottom:
    .a16
    .i16
    lda z:SC_TILE
    clc
    adc #6
    bra @row
@done:
    .a16
    .i16
    rts

; =============================================================================
; the stat bars: five rows of eight panel tiles, two segments a tile
; =============================================================================
; A bar shows a level 0..15 as 1..16 lit segments, and optionally what the
; level WOULD be: segments gained are green, segments lost red (the panel
; sheet's STAT tiles). It also shows the CEILING (tuning phase 1): the
; segment of the capped level carries a gold tick in the gap after it, and
; the segments past it are closed (hatched): parts cannot reach them. The
; bars are built into a small buffer during the frame and written to the
; panel map in VBlank.
FGSC_BARS      = ES_FGT_SCR_BARS
FGSC_BAR_DIRTY = ES_FGT_SCR_BARS + 5 * 16
FGSC_BAR_ROW   = 22                     ; the first bar's row on the panel map
FGSC_BAR_COL   = 22                     ; ...and every bar's first column
.assert ES_FGT_SCR_BARS_SIZE = 5 * 16 + 2, error, "fgt_screen: the bar buffer is not five 8-word bars and a flag"
.assert ES_FGT_SCR_BARS + ES_FGT_SCR_BARS_SIZE <= (1 << 13), error, "fgt_screen: the bar buffer left the low-RAM mirror — it is addressed with DB=0"

; --- fgsc_bar: build one bar -------------------------------------------------
; CONTRACT fgsc_bar
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = the bar (0..4), A = the level it shows (0..15), Y = the
;             level it would become (the same value: no preview), SC_CAP =
;             the ceiling (0..15; both levels at or below it)
;   out:      the bar's eight tile words in the buffer; the buffer marked
;             dirty
;   clobbers: A, X, Y, N, Z, C, the SC_* scratch
;   assumes:  nothing — safe during display
;   tail:     rts
fgsc_bar:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_bar"
    sta z:SC_X
    sty z:SC_Y
    cpy z:SC_X
    bcc @loss
    inc a
    sta z:SC_W                          ; segments lit either way
    tya
    inc a
    sta z:SC_H                          ; ...lit after
    lda #2                              ; between them: gained
    bra @go
@loss:
    .a16
    .i16
    inc a
    sta z:SC_H
    tya
    inc a
    sta z:SC_W
    lda #3                              ; between them: lost
@go:
    .a16
    .i16
    sta z:SC_TILE
    txa
    asl
    asl
    asl
    asl
    tax                                 ; the bar's words in the buffer
    ldy #0                              ; the segment
@cell:
    .a16
    .i16
    jsr fgsc_segc
    sta z:SC_T
    asl
    asl
    asl
    clc
    adc z:SC_T
    sta z:SC_T                          ; first segment * 9
    iny
    jsr fgsc_segc
    iny
    clc
    adc z:SC_T                          ; + the second: the pair's entry
    phx
    tax
    lda a:fgsc_stat_tab, x
    plx
    and #255
    ora #FGSC_PANEL_ATTR
    sta a:FGSC_BARS, x
    inx
    inx
    cpy #16
    bcc @cell
    lda #1
    sta a:FGSC_BAR_DIRTY
    rts

; fgsc_segc: segment Y -> A = its look: 0..3 as fgsc_seg below the ceiling,
; the same + 5 AT it (5 empty, 6 lit, 7 gained, 8 lost: with the cap's tick),
; 4 past it (closed). In/out A16 I16.
fgsc_segc:
    .a16
    .i16
    cpy z:SC_CAP
    beq @at
    bcc fgsc_seg
    lda #4
    rts
@at:
    .a16
    .i16
    jsr fgsc_seg
    clc
    adc #5
    rts

; fgsc_seg: segment Y -> A = 0 empty, 1 lit, 2 gained, 3 lost. In/out A16 I16.
fgsc_seg:
    .a16
    .i16
    cpy z:SC_W
    bcs :+
    lda #1
    rts
:   .a16
    .i16
    cpy z:SC_H
    bcs :+
    lda z:SC_TILE
    rts
:   .a16
    .i16
    lda #0
    rts

; --- fgsc_bars_hide: no bars (plain panel) -----------------------------------
; CONTRACT fgsc_bars_hide
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      every bar cell the panel's own fill; the buffer marked dirty
;   clobbers: A, X, N, Z, C
;   assumes:  nothing — safe during display
;   tail:     rts
fgsc_bars_hide:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsc_bars_hide"
    lda #(::FGT_PANEL_GLASS_C | FGSC_PANEL_ATTR)
    ldx #(5 * 16 - 2)
:   sta a:FGSC_BARS, x
    dex
    dex
    bpl :-
    lda #1
    sta a:FGSC_BAR_DIRTY
    rts

; --- fgsc_bars_nmi: the buffer to the panel map (VBlank) ---------------------
; WIDTH-RISK: entered and left A8 (the NMI hook's width); one balanced A16
; window for the word writes.
; CONTRACT fgsc_bars_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      a dirty buffer written to its five rows of the panel map (40
;             word writes); the flag cleared
;   clobbers: A, X, Y, N, Z, C
;   assumes:  VBlank. It programs its own VMAIN and VMADD
;   tail:     rts
fgsc_bars_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgsc_bars_nmi"
    lda a:FGSC_BAR_DIRTY
    beq @none
    stz a:FGSC_BAR_DIRTY
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    rep #$20
    .a16
    ldx #0
    lda #(ES_V_FGT_PAN_MAP + FGSC_BAR_ROW * 32 + FGSC_BAR_COL)
@bar:
    .a16
    .i16
    sta a:$2116
    pha
    ldy #8
:   lda a:FGSC_BARS, x
    sta a:$2118
    inx
    inx
    dey
    bne :-
    pla
    clc
    adc #32
    cpx #(5 * 16)
    bcc @bar
    sep #$20
    .a8
@none:
    .a8
    .i16
    rts

; (first segment, second segment) -> the STAT tile, at first * 9 + second:
; 0 empty, 1 lit, 2 gained, 3 lost, 4 closed (past the ceiling), 5..8 empty /
; lit / gained / lost AT the ceiling (the tick). Pairs a bar cannot contain
; fall back to empty (EE).
FGSC_EE = ::FGT_PANEL_STAT_EE
fgsc_stat_tab:
    ;     E          F                  G                  L                  X                   ET                    FT                    GT                    LT
    .byte FGSC_EE,   FGSC_EE,           FGSC_EE,           FGSC_EE,           FGSC_EE,            ::FGT_PANEL_STAT_E_ET, FGSC_EE,              FGSC_EE,              FGSC_EE              ; E
    .byte ::FGT_PANEL_STAT_FE, ::FGT_PANEL_STAT_FF, ::FGT_PANEL_STAT_FG, ::FGT_PANEL_STAT_FL, FGSC_EE, ::FGT_PANEL_STAT_F_ET, ::FGT_PANEL_STAT_F_FT, ::FGT_PANEL_STAT_F_GT, ::FGT_PANEL_STAT_F_LT ; F
    .byte ::FGT_PANEL_STAT_GE, FGSC_EE, ::FGT_PANEL_STAT_GG, FGSC_EE,          FGSC_EE,            ::FGT_PANEL_STAT_G_ET, FGSC_EE,              ::FGT_PANEL_STAT_G_GT, FGSC_EE              ; G
    .byte ::FGT_PANEL_STAT_LE, FGSC_EE,          FGSC_EE,  ::FGT_PANEL_STAT_LL, FGSC_EE,            ::FGT_PANEL_STAT_L_ET, FGSC_EE,              FGSC_EE,              ::FGT_PANEL_STAT_L_LT  ; L
    .byte FGSC_EE,   FGSC_EE,           FGSC_EE,           FGSC_EE,           ::FGT_PANEL_STAT_X_X, FGSC_EE,              FGSC_EE,              FGSC_EE,              FGSC_EE              ; X
    .byte FGSC_EE,   FGSC_EE,           FGSC_EE,           FGSC_EE,           ::FGT_PANEL_STAT_ET_X, FGSC_EE,             FGSC_EE,              FGSC_EE,              FGSC_EE              ; ET
    .byte FGSC_EE,   FGSC_EE,           FGSC_EE,           FGSC_EE,           ::FGT_PANEL_STAT_FT_X, FGSC_EE,             FGSC_EE,              FGSC_EE,              FGSC_EE              ; FT
    .byte FGSC_EE,   FGSC_EE,           FGSC_EE,           FGSC_EE,           ::FGT_PANEL_STAT_GT_X, FGSC_EE,             FGSC_EE,              FGSC_EE,              FGSC_EE              ; GT
    .byte FGSC_EE,   FGSC_EE,           FGSC_EE,           FGSC_EE,           ::FGT_PANEL_STAT_LT_X, FGSC_EE,             FGSC_EE,              FGSC_EE,              FGSC_EE              ; LT
    .byte 0                             ; (the A16 read of the last entry)
