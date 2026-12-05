; =============================================================================
; fgt_screen_card.asm — SUPERFORGE GT: the LOADING card on fgt_screen's layers
; =============================================================================
; Scene-scoped, the menu only (scenes/menu.asm includes it after
; fgt_screen.asm). While an audio sample bank reloads (title -> menu, menu ->
; race, race -> RESULTS, EXIT TO MENU, RESULTS -> the ending, the ending ->
; HOME) the menu shows the power-on intro's card instead of a black screen:
; its lines (the panel and the dashed diagonals, tools/fgt/intro_fx.py) on
; BG2 — the same 64x32 map in fgt_lines_map, scrolled one pixel left and one
; down a frame as the intro scrolls it — and the word LOADING on the text
; layer (BG3, the menu's own; scenes/menu.asm writes it). Nothing else: BG1
; and the sprites are off the main screen (TM), the colour math off.
;
; The card's tiles go after the panel tiles, where the title's intro puts
; them (fgt_pan_chr has room for both; the menu's panels use the first 64);
; its palette is BG palette 1 (the panels' — the card is up while no panel
; is), the text sets are the home backdrop's BG palette 0, the backdrop
; black. The menu's next full load (menu_load: fgsc_load) puts every register
; and palette back.
;
; The including ROM supplies fgt_intro_card_chr_bin / _map_bin / _pal_bin and
; fgt_ui_home_pal_bin at global scope, and fgt_intro.inc.
FC_CARD  = ES_FGT_SCRV + 2              ; for VBlank: non-zero, the scroll is staged
FC_S     = ES_FGT_SCRV + 4              ; the lines' scroll step, 0..FGIN_LINE_PERIOD-1
.assert FC_S + 2 - ES_FGT_SCRV = ES_FGT_SCRV_SIZE, error, "fgt_screen_card: the state layout does not fill its DP claim"
.assert (FGIN_PANEL_TILES + FGIN_CARD_TILES) * 16 <= ES_V_FGT_PAN_CHR_WORDS, error, "fgt_screen_card: the card's tiles do not fit after the panels"
.assert ES_R_FGT_UI_PANELS_SIZE <= FGIN_PANEL_TILES * 32, error, "fgt_screen_card: the panel tiles run into the card's"
.assert FGIN_LINES_MAP_BYTES = ES_V_FGT_LINES_MAP_WORDS * 2, error, "fgt_screen_card: the lines' map is not the lines' claim"
.assert ES_V_FGT_LINES_MAP_SC_BASE & 3 = 1, error, "fgt_screen_card: the lines' map is not 64x32"
.assert ES_R_FGT_INTRO_CARD_PAL_SIZE >= 32, error, "fgt_screen_card: the card's palette is not a BG palette"

.pushseg
.segment "FARCODE"
; --- fgcd_arm_far: the card's layers, palettes and registers -----------------
; CONTRACT fgcd_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the card's tiles after the panel tiles; its lines' 64x32 map in
;             fgt_lines_map on BG2 (BG2SC; BG12NBA's BG2 half at the panel /
;             card tiles), at scroll step 0; CGRAM: the backdrop black, BG
;             palette 0's text sets the home backdrop's, BG palette 1 the
;             card's; BGMODE 1 with BG3 on top; TM BG2 + BG3; the scroll
;             staged for nothing
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  forced blank and the NMI masked
;   tail:     rtl
fgcd_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgcd_arm_far"
    ldx #.loword(fgt_intro_card_chr_bin)
    ldy #(ES_V_FGT_PAN_CHR + FGIN_PANEL_TILES * 16)
    lda #(FGIN_CARD_TILES * 32)
    FGSC_DMA #^fgt_intro_card_chr_bin
    ldx #.loword(fgt_intro_card_map_bin + FGIN_WORDS_MAP_BYTES)
    ldy #ES_V_FGT_LINES_MAP
    lda #FGIN_LINES_MAP_BYTES
    FGSC_DMA #^fgt_intro_card_map_bin
    stz z:FC_CARD
    stz z:FC_S
    sep #$20
    .a8
    stz a:$2121                         ; CGRAM 0..15: the text sets
    ldx #0
:   lda f:fgt_ui_home_pal_bin, x
    sta a:$2122
    inx
    cpx #32
    bcc :-
    ldx #0
:   lda f:fgt_intro_card_pal_bin, x     ; ...16..31: the card
    sta a:$2122
    inx
    cpx #32
    bcc :-
    stz a:$2121                         ; the backdrop black
    stz a:$2122
    stz a:$2122
    lda #(1 | (1 << 3))
    sta a:$2105                         ; BGMODE: mode 1, BG3 priority
    lda #ES_V_FGT_LINES_MAP_SC_BASE
    sta a:$2108                         ; BG2SC: the lines, 64x32
    lda #(ES_V_FGT_SCR_CHR_NBA | (ES_V_FGT_PAN_CHR_NBA << 4))
    sta a:$210B                         ; BG12NBA (as fgsc_load)
    stz a:$210F
    stz a:$210F                         ; BG2HOFS = 0 (step 0)
    lda #(FGIN_LINE_PERIOD - 1)
    sta a:$2110
    stz a:$2110                         ; BG2VOFS: map row 24 on the first line
    lda #((1 << 1) | (1 << 2))
    sta a:$212C                         ; TM: BG2 + BG3
    rep #$20
    .a16
    rtl

; --- fgcd_step: the lines a step down-left (in the next VBlank) ---------------
; One pixel left and one down a frame, along the lines' own 45 degrees, as the
; intro's fgsc_card_scroll: the step wraps at FGIN_LINE_PERIOD.
; TICK: ok — frames of the card's scroll, like the screen's own: a look, not a game rate
; CONTRACT fgcd_step
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      FC_S advanced (mod FGIN_LINE_PERIOD) and staged
;   clobbers: A, N, Z, C
;   assumes:  the card is armed (fgcd_arm_far)
;   tail:     rtl (far code: main.asm fgt_card_frame_far)
fgcd_step:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgcd_step"
    lda z:FC_S
    inc a
    cmp #FGIN_LINE_PERIOD
    bcc :+
    lda #0
:   .a16
    .i16
    sta z:FC_S
    sta z:FC_CARD                       ; (any non-zero: staged; 0 is staged
    inc z:FC_CARD                       ; as 1)
    rtl

.popseg

; --- fgcd_nmi: the staged scroll (VBlank) -------------------------------------
; WIDTH-RISK: entered and left A8 (the NMI hook's width). FC_CARD and FC_S are
; words whose high bytes are always 0 (read here by their low bytes).
; CONTRACT fgcd_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      a staged step written to BG2HOFS / BG2VOFS, and cleared
;   clobbers: A, N, Z, C
;   assumes:  VBlank
;   tail:     rts
fgcd_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgcd_nmi"
    lda z:FC_CARD
    beq @out
    stz z:FC_CARD
    lda z:FC_S
    sta a:$210F
    stz a:$210F                         ; BG2HOFS = s: the lines s px left...
    lda #(FGIN_LINE_PERIOD - 1)
    sec
    sbc z:FC_S
    sta a:$2110
    stz a:$2110                         ; ...and s px down (VOFS 23 - s)
@out:
    .a8
    .i16
    rts
