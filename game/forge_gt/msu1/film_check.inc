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
FC_CELL  = 23 * 32 + 2                  ; its first cell
FC_SHOWN = US_FCHK_LONG + 16            ; non-zero: it is up
FC_PLAYED = US_FCHK_LONG + 14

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
    lda f:US_FCHK_LONG + 0
    ora f:US_FCHK_LONG + 2
    ora f:US_FCHK_LONG + 4
    ora f:US_FCHK_LONG + 6
    ora f:US_FCHK_LONG + 8
    ora f:US_FCHK_LONG + 10
    bne :+
    FC_PUTS fc_s_ok, FC_CELL
    bra :++
:   .a16
    .i16
    FC_PUTS fc_s_bad, FC_CELL
:   .a16
    .i16
    FC_PUTS fc_s_l1, FC_CELL + 32
    FC_PUTS fc_s_l2, FC_CELL + 64
    FC_PUTS fc_s_l3, FC_CELL + 96
    FC_DEC 6, FC_CELL + 32 + 20, 5
    FC_DEC 0, FC_CELL + 64 + 9, 3
    FC_DEC 1, FC_CELL + 64 + 27, 3
    FC_DEC 2, FC_CELL + 96 + 9, 3
    FC_DEC 3, FC_CELL + 96 + 18, 3
    FC_DEC 4, FC_CELL + 96 + 27, 3
    rts
