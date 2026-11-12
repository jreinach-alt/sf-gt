; =============================================================================
; fgt_text_pal.asm — SUPERFORGE GT: the text colours, for the race
; =============================================================================
; Scene-scoped. The font palette blob is CGRAM 0..15 as the interface artist
; laid it out; word 0 (the backdrop) is skipped — it has another owner.

; --- fgtp_load: CGRAM 1..15 from the font palette ---------------------------
; CONTRACT fgtp_load
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the fifteen text colour words written
;   clobbers: A, X, N, Z, C
;   assumes:  forced blank or VBlank: this writes the CGRAM port
;   tail:     rts
fgtp_load:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtp_load"
    sep #$20
    .a8
    lda #ES_C_FGT_TXT_PAL
    sta a:$2121
    ldx #2
:   lda f:fgt_font_pal_bin, x
    sta a:$2122
    inx
    cpx #(2 + ES_C_FGT_TXT_PAL_WORDS * 2)
    bcc :-
    rep #$20
    .a16
    rts
