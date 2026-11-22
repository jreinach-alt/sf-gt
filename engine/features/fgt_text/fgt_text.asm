; TICK: ok — an upload budget per VBlank, not a rate
; =============================================================================
; fgt_text.asm — SUPERFORGE GT: the BG3 text surface
; =============================================================================
; ES_FGT_TXT_BUF is a 32x32 shadow of the scene's BG3 tilemap. Scenes write
; glyphs into it (fgtt_puts / fgtt_putc / the number printers) and the VBlank
; hook copies the dirty rows out. A cell index is row * 32 + col; glyph tile =
; ASCII - 32 (the fgt_font claim is ASCII 32..127).
;
; Strings live in the code bank (bank 0) and are zero-terminated.
FGTT_ROWS_PER_FRAME = 8
FGTT_PRIO  = 1 << 13                    ; the tile word's priority bit: with
                                        ; BGMODE bit 3 set, a priority BG3
                                        ; tile is in front of every layer
FGTT_COLS  = 32
FGTT_ROWS  = 32
FGTT_VBASE = ES_FGT_TXT + 0             ; the scene's BG3 map, VRAM words
FGTT_CUR   = ES_FGT_TXT + 2             ; the row the next VBlank scan starts at
FGTT_PEND  = ES_FGT_TXT + 4             ; rows flagged dirty
FGTT_ATTR  = ES_FGT_TXT + 6             ; ORed into every glyph word
FGTT_T0    = ES_FGT_TXT + 8
FGTT_T1    = ES_FGT_TXT + 10
FGTT_NT    = ES_FGT_TXT + 12            ; VBlank-side scratch
FGTT_REGS  = $4300 + ES_H_FGT_TXQ_CH * 16
FGTT_FREGS = $4300 + ES_D_FGT_FONT_UP_CH * 16

.assert ES_FGT_TXT_BUF_SIZE = FGTT_COLS * FGTT_ROWS * 2, error, "fgt_text: the shadow is not a 32x32 word map"
SF_ASSERT_NO_BANK_CROSS ES_FGT_TXT_BUF_LONG, ES_FGT_TXT_BUF_SIZE, "fgt_text: the shadow crosses a bank — the VBlank DMA's A1T wraps within A1B"

; --- fgtt_arm: font + a cleared surface for the entering scene --------------
; CONTRACT fgtt_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = the scene's BG3 tilemap VRAM word base, Y = its BG3 CHR
;             VRAM word base
;   out:      the font uploaded, the shadow cleared to spaces, every row
;             marked dirty, the attribute reset to palette 0 + priority
;   clobbers: A, X, Y, N, Z, C
;   assumes:  forced blank and the NMI masked — the scene_mgr enter contract
;   tail:     rts
fgtt_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtt_arm"
    stx z:FGTT_VBASE
    lda #FGTT_PRIO                      ; text is drawn over the other layers
    sta z:FGTT_ATTR
    sty a:$2116                         ; VMADD = the CHR base
    lda #.loword(fgt_font_bin)
    sta a:FGTT_FREGS + 2                ; A1T
    lda #ES_R_FGT_FONT_SIZE
    sta a:FGTT_FREGS + 5                ; DAS
    sep #$20
    .a8
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #^fgt_font_bin
    sta a:FGTT_FREGS + 4                ; A1B
    lda #ES_D_FGT_FONT_UP_DMAP
    sta a:FGTT_FREGS + 0
    lda #ES_D_FGT_FONT_UP_BBAD
    sta a:FGTT_FREGS + 1
    lda #(1 << ES_D_FGT_FONT_UP_CH)
    sta a:$420B
    rep #$20
    .a16
    ; fall through
; --- fgtt_clear: the whole surface to spaces, all rows dirty ----------------
; CONTRACT fgtt_clear
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      every cell a space (tile 0) with the current attribute
;   clobbers: A, X, N, Z, C
;   assumes:  nothing — safe during display; the rows upload over the next
;             frames
;   tail:     rts
fgtt_clear:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtt_clear"
    lda z:FGTT_ATTR
    ldx #(ES_FGT_TXT_BUF_SIZE - 2)
:   sta f:ES_FGT_TXT_BUF_LONG, x
    dex
    dex
    bpl :-
    lda #(1 | (1 << 8))                 ; two flag bytes per store
    ldx #(FGTT_ROWS - 2)
:   sta f:ES_FGT_TXT_DIRTY_LONG, x
    dex
    dex
    bpl :-
    stz z:FGTT_CUR
    lda #FGTT_ROWS
    sta z:FGTT_PEND
    rts

; --- fgtt_touch: mark the row holding cell X dirty --------------------------
; In: X = cell index. In/out A16 I16. Clobbers A.
fgtt_touch:
    .a16
    .i16
    txa
    .repeat 5
        lsr
    .endrepeat
    ; fall through
; fgtt_touch_row: A = row. In/out A16 I16. Clobbers A; X is preserved.
; WIDTH-RISK: the flag is a byte; the one A8 window is a balanced sep/rep and
; both exits leave A16. `tax` is reached in A16 with a row number (0..31).
fgtt_touch_row:
    .a16
    .i16
    phx
    tax
    sep #$20
    .a8
    lda f:ES_FGT_TXT_DIRTY_LONG, x
    bne @already
    lda #1
    sta f:ES_FGT_TXT_DIRTY_LONG, x
    rep #$20
    .a16
    inc z:FGTT_PEND
    plx
    rts
@already:
    .a8
    .i16
    rep #$20
    .a16
    plx
    rts

; --- fgtt_puts: a zero-terminated bank-0 string at cell X -------------------
; CONTRACT fgtt_puts
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = the cell index (row * 32 + col), Y = the string's address
;             in the code bank
;   out:      the glyphs written with the current attribute; X = the cell
;             after the last glyph; the row marked dirty
;   clobbers: A, X, Y, N, Z, C
;   assumes:  the string does not run past its row (it is not wrapped)
;   tail:     rts
fgtt_puts:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtt_puts"
    jsr fgtt_touch
    txa
    asl
    tax
@ch:
    .a16
    .i16
    lda a:0, y                          ; (a word read; the low byte is the char)
    and #255
    beq @done
    sec
    sbc #32
    ora z:FGTT_ATTR
    sta f:ES_FGT_TXT_BUF_LONG, x
    inx
    inx
    iny
    bra @ch
@done:
    .a16
    .i16
    txa
    lsr
    tax
    rts

; --- fgtt_putc: one character at cell X -------------------------------------
; CONTRACT fgtt_putc
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the ASCII code, X = the cell index
;   out:      the glyph written; X = the next cell; the row marked dirty
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgtt_putc:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtt_putc"
    pha
    jsr fgtt_touch
    pla
    sec
    sbc #32
    ora z:FGTT_ATTR
    phx
    pha
    txa
    asl
    tax
    pla
    sta f:ES_FGT_TXT_BUF_LONG, x
    plx
    inx
    rts

; --- fgtt_put_dec: an unsigned number, right-aligned ------------------------
; CONTRACT fgtt_put_dec
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the value (0..65535), X = the cell of the LAST (units)
;             digit, Y = the field width in cells (1..5)
;   out:      the number written right-aligned in the field, leading cells
;             blanked; the row marked dirty
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  the value fits the field — higher digits are simply not drawn
;   tail:     rts
;
; Division by ten is a subtract loop per digit (at most nine turns each): the
; hardware divider belongs to whichever scene feature claims the ALU, and a
; global feature writing it would be a second owner.
fgtt_put_dec:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtt_put_dec"
    sta z:FGTT_T0
    sty z:FGTT_T1
    jsr fgtt_touch
@digit:
    .a16
    .i16
    ; T0 / 10 -> quotient in Y, remainder in A
    ldy #0
    lda z:FGTT_T0
@d1k:
    .a16
    .i16
    cmp #(10 * 100)
    bcc @d100
    sbc #(10 * 100)
    pha
    tya
    clc
    adc #100
    tay
    pla
    bra @d1k
@d100:
    .a16
    .i16
    cmp #100
    bcc @d10
    sbc #100
    pha
    tya
    clc
    adc #10
    tay
    pla
    bra @d100
@d10:
    .a16
    .i16
    cmp #10
    bcc @rem
    sbc #10
    iny
    bra @d10
@rem:
    .a16
    .i16
    sty z:FGTT_T0                       ; the quotient, for the next digit
    clc
    adc #('0' - 32)
    ora z:FGTT_ATTR
    phx
    pha
    txa
    asl
    tax
    pla
    sta f:ES_FGT_TXT_BUF_LONG, x
    plx
    dex
    dec z:FGTT_T1
    beq @out
    lda z:FGTT_T0
    bne @digit
    ; ---- the value is spent: blank the rest of the field -------------------
@pad:
    .a16
    .i16
    phx
    txa
    asl
    tax
    lda z:FGTT_ATTR
    sta f:ES_FGT_TXT_BUF_LONG, x
    plx
    dex
    dec z:FGTT_T1
    bne @pad
@out:
    .a16
    .i16
    rts

; --- fgtt_nmi: copy pending dirty rows to VRAM ------------------------------
; CONTRACT fgtt_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       the per-row dirty flags and the shadow
;   out:      one run of up to FGTT_ROWS_PER_FRAME rows transferred, taken
;             from the first dirty row at or after the round-robin cursor
;   clobbers: A, X, Y, N, Z, C, and the channel's $43xx file
;   assumes:  VBlank. It programs its own VMAIN and VMADD
;   tail:     rts
fgtt_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgtt_nmi"
    rep #$20
    .a16
    lda z:FGTT_PEND
    beq @clean
    ; ---- the first dirty row at or after the cursor (PEND > 0: one exists) -
    ldx z:FGTT_CUR
    sep #$20
    .a8
@find:
    .a8
    .i16
    lda f:ES_FGT_TXT_DIRTY_LONG, x
    bne @found
    inx
    cpx #FGTT_ROWS
    bcc @find
    ldx #0
    bra @find
@found:
    .a8
    .i16
    stx z:FGTT_NT                       ; the run's first row
    ; ---- the run: up to ROWS_PER_FRAME rows, clean ones included ----------
    ldy #0
@run:
    .a8
    .i16
    lda f:ES_FGT_TXT_DIRTY_LONG, x
    beq :+
    lda #0
    sta f:ES_FGT_TXT_DIRTY_LONG, x
    rep #$20
    .a16
    dec z:FGTT_PEND
    sep #$20
    .a8
:   iny
    inx
    cpx #FGTT_ROWS
    bcs @run_done
    cpy #FGTT_ROWS_PER_FRAME
    bcc @run
@run_done:
    .a8
    .i16
    rep #$20
    .a16
    txa
    and #(FGTT_ROWS - 1)
    sta z:FGTT_CUR                      ; next scan resumes after this run
    tya
    xba
    lsr
    lsr                                 ; rows * 64 bytes
    sta a:FGTT_REGS + 5                 ; DAS
    lda z:FGTT_NT
    asl
    asl
    asl
    asl
    asl                                 ; row * 32 words
    tax
    clc
    adc z:FGTT_VBASE
    sta a:$2116                         ; VMADD
    txa
    asl                                 ; row * 64 bytes
    clc
    adc #ES_FGT_TXT_BUF
    sta a:FGTT_REGS + 2                 ; A1T
    sep #$20
    .a8
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_FGT_TXT_BUF_BANK
    sta a:FGTT_REGS + 4
    lda #ES_H_FGT_TXQ_DMAP
    sta a:FGTT_REGS + 0
    lda #ES_H_FGT_TXQ_BBAD
    sta a:FGTT_REGS + 1
    lda #(1 << ES_H_FGT_TXQ_CH)
    sta a:$420B
    rts
@clean:
    .a16
    .i16
    sep #$20
    .a8
    rts

; --- long entries, for code in the far bank (FARCODE) -------------------------
; A jsr cannot leave its bank, so code in FARCODE ($FE, vendor/rom/exhirom_6m.cfg)
; reaches these with jsl. Each is the routine itself behind a jsr: the same
; registers, widths and flags in and out (jsr / rts / rtl touch none of them),
; 4 bytes and 14 cycles more than the jsr.
; CONTRACT fgtt_puts_l
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       as fgtt_puts
;   out:      as fgtt_puts
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsl
;   tail:     rtl
fgtt_puts_l:
    .a16
    .i16
    jsr fgtt_puts
    rtl
; CONTRACT fgtt_putc_l
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       as fgtt_putc
;   out:      as fgtt_putc
;   clobbers: A, X, N, Z, C
;   assumes:  called with jsl
;   tail:     rtl
fgtt_putc_l:
    .a16
    .i16
    jsr fgtt_putc
    rtl
; CONTRACT fgtt_nmi_l
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       as fgtt_nmi
;   out:      as fgtt_nmi
;   clobbers: A, X, Y, N, Z, C, and the channel's $43xx file
;   assumes:  called with jsl, in VBlank or forced blank (as fgtt_nmi)
;   tail:     rtl
fgtt_nmi_l:
    .a8
    .i16
    jsr fgtt_nmi
    rtl
