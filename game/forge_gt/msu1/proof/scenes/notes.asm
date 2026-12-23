; =============================================================================
; scenes/notes.asm — the proof's one text screen: the result, or what is missing
; =============================================================================
; Mode 1, BG3 text over black, drawn once at enter. The first line under the
; title is the answer (PLAYED OK / PROBLEM); the totals it was read from are
; below it. The title's song plays under it: the console's own sound, after
; the cartridge's. START runs the whole check again.
.scope notes
.include "engine_state_notes.inc"   ; GENERATED - this scene's map

TXT_ATTR = (7 << 10) | (1 << 13)    ; BG3 palette 7 (the text_pal claim), priority

; WIDTH-RISK: entry A16/I16, exit A16/I16 - the sep #$20 for the bank byte
; is undone before the macro ends; I width is never touched.
.macro PF_PRINT str, row
    lda #.loword(str)
    sta z:ES_TXT_PTR
    sep #$20
    .a8
    lda #^str
    sta z:ES_TXT_PTR+2
    rep #$20
    .a16
    ldx #(ES_V_TEXT_MAP + (row) * 32 + PF_COL)
    jsr text_puts
.endmacro

.macro PF_LINE str, total, row
    jsr ln_start
    ldy #(str - strs)
    jsr ln_str
    lda f:US_RPT_LONG + total
    jsr ln_dec
    ldx #(ES_V_TEXT_MAP + (row) * 32 + PF_COL)
    jsr ln_put
.endmacro

; --- enter ------------------------------------------------------------------
; In/out: A16/I16, DB=0, forced blank + NMI masked (scene_mgr enter contract).
enter:
    .a16
    .i16
    sep #$20
    .a8
    lda #ES_C_BACKDROP_COLOR
    sta a:$2121
    stz a:$2122
    stz a:$2122
    lda #ES_C_TEXT_PAL
    sta a:$2121
    ldx #0
:   lda f:pf_text_pal, x
    sta a:$2122
    inx
    cpx #8
    bcc :-
    lda #ES_V_TEXT_MAP_SC_BASE
    sta a:$2109                     ; BG3SC
    lda #ES_V_TEXT_CHR_NBA
    sta a:$210C                     ; BG34NBA
    stz a:$2111                     ; BG3HOFS
    stz a:$2111
    lda #<-1
    sta a:$2112                     ; BG3VOFS = -1: row r = lines 8r..8r+7
    sta a:$2112
    lda #$09                        ; BGMODE 1, BG3 priority high
    sta a:$2105
    lda #$04                        ; TM: BG3 (text)
    sta a:$212C
    rep #$20
    .a16
    ldx #ES_V_TEXT_CHR
    ldy #.loword(font_bin)
    lda #^font_bin
    jsr text_upload_font
    lda #TXT_ATTR
    ldx #ES_V_TEXT_MAP
    ldy #ES_V_TEXT_MAP_WORDS
    jsr text_clear_map
    lda #TXT_ATTR
    sta z:ES_TXT_TMP
    PF_PRINT s_title, 3
    lda z:US_WHY
    bne :+
    jmp @checks
:   .a16
    .i16
    PF_PRINT s_cannot, 6
    lda z:US_WHY
    cmp #PF_WHY_NO_CHIP
    bne :+
    PF_PRINT s_nochip, 8
:   .a16
    .i16
    lda z:US_WHY
    cmp #PF_WHY_NO_FILM
    bne :+
    PF_PRINT s_nofilm, 8
:   .a16
    .i16
    lda z:US_WHY
    cmp #PF_WHY_NO_TRACK
    bne :+
    PF_PRINT s_notrack, 8
:   .a16
    .i16
    jmp @song
@checks:
    .a16
    .i16
    ; ---- the verdict: any fault, or not every picture shown and read --------
    ldx #((PF_R_FAULTS - 1) * 2)
    lda #0
:   ora f:US_RPT_LONG, x
    dex
    dex
    bpl :-
    cmp #0
    bne @problem
    lda f:US_RPT_LONG + PF_R_READ
    cmp #(film::PF_SPOTS + 1)
    bne @problem
    PF_PRINT s_ok, 6
    bra @totals
@problem:
    .a16
    .i16
    PF_PRINT s_problem, 6
@totals:
    .a16
    .i16
    PF_LINE s_l0, PF_R_FLIPS, 11
    PF_LINE s_l1, PF_R_READ, 12
    PF_LINE s_l2, PF_R_BAD, 13
    PF_LINE s_l3, PF_R_FAILS, 15
    PF_LINE s_l4, PF_R_SEQBAD, 16
    PF_LINE s_l5, PF_R_LATEFL, 17
    PF_LINE s_l6, PF_R_RESYNC, 18
    PF_LINE s_l7, PF_R_LATE, 19
    PF_PRINT s_hear, 22
    PF_PRINT s_again, 24
@song:
    .a16
    .i16
    sep #$20
    .a8
    lda #TadCommand::UNPAUSE
    jsr Tad_QueueCommandOverride
    rep #$20
    .a16
    rts

; --- the line builder: ASCII into US_TXT, then text_puts ----------------------
; ln_start: empty the line. All A16/I16. The cursor is US_CUR (ln_str /
; ln_dec advance it); ln_put terminates the line and prints it at the VRAM
; word address X.
ln_start:
    .a16
    .i16
    lda #0
    sta f:US_TXT_LONG
    sta f:US_TXT_LONG + LL_TXT_SEEN
    sta z:US_CUR
    rts

; ln_str: append the bank-$00 ROM string at Y (0-terminated). Clobbers A, Y.
ln_str:
    .a16
    .i16
    phx
    lda z:US_CUR
    tax
    sep #$20
    .a8
@ch:
    .a8
    lda a:strs, y                   ; DB = 0: strs is in bank $00 (asserted)
    beq @end
    sta f:US_TXT_LONG, x
    inx
    iny
    bra @ch
@end:
    .a8
    rep #$20
    .a16
    txa
    sta z:US_CUR
    plx
    rts

; ln_dec: append A in decimal, no leading zeros (0..65535). Clobbers A, Y.
; By subtraction, a digit a power of ten: no hardware divider to claim.
ln_dec:
    .a16
    .i16
    phx
    sta f:US_TXT_LONG + LL_TXT_NUM  ; what is left of the number
    ldx #0                          ; the power
@digit:
    .a16
    ldy #0                          ; the digit
@sub:
    .a16
    lda f:US_TXT_LONG + LL_TXT_NUM
    cmp f:tens, x
    bcc @got
    sbc f:tens, x                   ; C = 1 from the compare
    sta f:US_TXT_LONG + LL_TXT_NUM
    iny
    bra @sub
@got:
    .a16
    tya
    bne @put
    cpx #(4 * 2)
    beq @put                        ; the last digit always shows
    lda f:US_TXT_LONG + LL_TXT_SEEN
    beq @next                       ; a leading zero
    tya
@put:
    .a16
    phx
    ora #'0'
    pha                             ; WIDTH-RISK: pushed A16 (2 B)
    lda z:US_CUR
    tax
    pla                             ; WIDTH-RISK: pulled A16 (the 2 B pushed)
    sep #$20
    .a8
    sta f:US_TXT_LONG, x
    rep #$20
    .a16
    inx
    stx z:US_CUR
    lda #1
    sta f:US_TXT_LONG + LL_TXT_SEEN
    plx
@next:
    .a16
    inx
    inx
    cpx #(5 * 2)
    bcc @digit
    plx
    rts

; ln_put: terminate the line and print it at VRAM word X. Clobbers A, Y.
ln_put:
    .a16
    .i16
    phx
    lda z:US_CUR
    tax
    sep #$20
    .a8
    lda #0
    sta f:US_TXT_LONG, x
    rep #$20
    .a16
    plx
    lda #.loword(US_TXT_LONG)
    sta z:ES_TXT_PTR
    sep #$20
    .a8
    lda #^US_TXT_LONG
    sta z:ES_TXT_PTR+2
    rep #$20
    .a16
    jmp text_puts

exit:
    .a16
    .i16
    sep #$20
    .a8
    lda #TadCommand::PAUSE
    jsr Tad_QueueCommandOverride
    rep #$20
    .a16
    rts

tick:
    .a16
    .i16
    lda z:US_WHY
    bne @rts                            ; nothing to run again
    lda z:ES_INP_PRESS
    and #JOY_START
    beq @rts
    sep #$20
    .a8
    SM_SWITCH "NOTES", "FILM"
    rep #$20
    .a16
@rts:
    .a16
    .i16
    rts

pf_text_pal:                            ; BG3 palette 7: transparent, -, -, white
    .word $0000, $2952, $56B5, $7FFF
tens:       .word 10000, 1000, 100, 10, 1
; (DB = 0 reads bank $00: ROM0's mirror on this map)
.assert (^strs & $7F) = 0, error, "notes: ln_str reads its strings through DB = 0"
strs:
s_title:    .byte "SUPERFORGE GT: MSU-1 CHECK", 0
s_cannot:   .byte "PROBLEM: IT CANNOT RUN", 0
s_nochip:   .byte "NO MSU-1 WAS FOUND", 0
s_nofilm:   .byte "THE .MSU FILE IS NOT USABLE", 0
s_notrack:  .byte "THE -1.PCM FILE IS MISSING", 0
s_ok:       .byte "PLAYED OK", 0
s_problem:  .byte "PROBLEM", 0
s_l0:       .byte "PICTURES SHOWN   ", 0
s_l1:       .byte "PICTURES READ    ", 0
s_l2:       .byte "  NOT THE SAME   ", 0
s_l3:       .byte "SHORT TRANSFERS  ", 0
s_l4:       .byte "OUT OF ORDER     ", 0
s_l5:       .byte "LATE PICTURES    ", 0
s_l6:       .byte "RE-SEEKS         ", 0
s_l7:       .byte "OVERRUNS         ", 0
s_hear:     .byte "THE TITLE SONG PLAYS NOW", 0
s_again:    .byte "PRESS START TO RUN IT AGAIN", 0

.endscope
