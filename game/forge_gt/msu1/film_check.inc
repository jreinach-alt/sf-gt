; =============================================================================
; film_check.inc — THE CONSOLE TEST BUILD ONLY (make forge_gt_msu1_check)
; =============================================================================
; The film player's own checks, readable on the settled title while X, Y, L and
; R are all held (four buttons the title does not use together, so no one meets
; it by accident); let go and it is the title again. Assembled only with
; FGT_FILMCHECK, which no released build defines: publish.py builds without it
; and tests/test_fgt_opening.py holds the released ROM free of its strings.
; Included in the title's scope, after its routines.
FC_KEYS  = JOY_X | JOY_Y | JOY_L | JOY_R
FC_CELL  = 22 * 32 + 2                  ; its first cell
FC_SHOWN = US_FCHK_LONG + 16            ; non-zero: it is up
FC_PLAYED = US_FCHK_LONG + 14           ; ...and what the opening left on its way
FC_FLIPS = US_FCHK_LONG + 12            ; out (scenes/opening.asm exit_far):
FC_FLAG  = US_FCHK_LONG + 18            ; pictures put up, the seek-timeout flag,
FC_SKIP  = US_FCHK_LONG + 20            ; a press ended it,
FC_COUNT = US_FCHK_LONG + 22            ; the file's pictures, the one on screen
FC_AT    = US_FCHK_LONG + 24

.macro FC_PUTS str, cell
    ldx #(cell)
    ldy #.loword(::str)
    jsl ::fgtt_puts_l
.endmacro
.macro FC_DEC word, cell, width         ; cell: the last digit's
    lda f:US_FCHK_LONG + (word) * 2
    ldx #(cell)
    ldy #width
    jsl ::fc_dec_l
.endmacro

; TICK: ok — reads the pad and prints; counts nothing
; fc_tick: once a frame on the settled title. In/out A16 I16.
fc_tick:
    .a16
    .i16
    lda z:ES_INP_CUR
    and #FC_KEYS
    cmp #FC_KEYS
    beq @held
    lda f:FC_SHOWN
    beq @out
    lda #0
    sta f:FC_SHOWN
    FC_PUTS fc_s_blank, FC_CELL
    FC_PUTS fc_s_blank, FC_CELL + 32
    FC_PUTS fc_s_blank, FC_CELL + 64
    FC_PUTS fc_s_blank, FC_CELL + 96
    FC_PUTS fc_s_blank, FC_CELL + 128
@out:
    .a16
    .i16
    rts
@held:
    .a16
    .i16
    lda f:FC_SHOWN
    bne @out
    lda #1
    sta f:FC_SHOWN
    lda f:FC_PLAYED
    bne :+
    FC_PUTS fc_s_none, FC_CELL
    rts
:   .a16
    .i16
    ; ---- the verdict: the first of these that holds ------------------------------
    ;   skipped          SKIPPED, the picture, and PROBLEM too if a total is not 0
    ;   no picture       PROBLEM / NO PICTURE SHOWN
    ;   a total, a flag  PROBLEM / A TOTAL IS NOT 0
    ;   pictures short   PROBLEM / PICTURES MISSING (the title comes over the
    ;                    film's last picture, so one less than the file's is all)
    ;   else             NO FAULTS
    lda f:FC_SKIP
    beq @whole
    FC_PUTS fc_s_skip, FC_CELL
    FC_PUTS fc_s_at, FC_CELL + 32
    lda f:FC_AT
    ldx #(FC_CELL + 32 + 15)
    ldy #4
    jsl ::fc_dec_l
    jsr fc_any
    beq @totals
    FC_PUTS fc_s_also, FC_CELL + 32 + 18
    bra @totals
@whole:
    .a16
    .i16
    lda f:FC_FLIPS
    bne :+
    ldy #.loword(::fc_s_zero)
    bra @problem
:   .a16
    .i16
    jsr fc_any
    beq :+
    ldy #.loword(::fc_s_tot)
    bra @problem
:   .a16
    .i16
    lda f:FC_FLIPS
    inc a
    cmp f:FC_COUNT
    bcs :+
    ldy #.loword(::fc_s_miss)
    bra @problem
:   .a16
    .i16
    FC_PUTS fc_s_ok, FC_CELL
    bra @totals
@problem:
    .a16
    .i16
    ldx #(FC_CELL + 32)
    jsl ::fgtt_puts_l
    FC_PUTS fc_s_bad, FC_CELL
@totals:
    .a16
    .i16
    FC_PUTS fc_s_l1, FC_CELL + 64
    FC_PUTS fc_s_l2, FC_CELL + 96
    FC_PUTS fc_s_l3, FC_CELL + 128
    FC_DEC 6, FC_CELL + 64 + 20, 5
    FC_DEC 9, FC_CELL + 64 + 27, 2
    FC_DEC 0, FC_CELL + 96 + 9, 3
    FC_DEC 1, FC_CELL + 96 + 27, 3
    FC_DEC 2, FC_CELL + 128 + 9, 3
    FC_DEC 3, FC_CELL + 128 + 18, 3
    FC_DEC 4, FC_CELL + 128 + 27, 3
    rts

; fc_any: Z clear if any fault total, or the seek-timeout flag, is not 0.
; In/out A16 I16. Clobbers A.
fc_any:
    .a16
    .i16
    lda f:US_FCHK_LONG + 0
    ora f:US_FCHK_LONG + 2
    ora f:US_FCHK_LONG + 4
    ora f:US_FCHK_LONG + 6
    ora f:US_FCHK_LONG + 8
    ora f:US_FCHK_LONG + 10
    ora f:FC_FLAG
    rts
