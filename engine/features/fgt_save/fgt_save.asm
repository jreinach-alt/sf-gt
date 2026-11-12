; =============================================================================
; fgt_save.asm — SUPERFORGE GT: the career block and its battery copy
; =============================================================================
; Global (top level). The live block is US_SAV in work RAM (state.toml); the
; battery copy is the fgt_save_ram claim. Layout: forge_gt.inc SV_*.
.assert US_SAV_SIZE = SV_SIZE && ES_S_FGT_SAVE_RAM_SIZE = SV_SIZE, error, "fgt_save: the block, its RAM and its battery claim are not one size"
FGSV_MAGIC = 'F' | ('G' << 8)

; fgsv_sum: A = the checksum of the block at US_SAV. In/out A16 I16.
fgsv_sum:
    .a16
    .i16
    lda #FGSV_MAGIC                     ; seeded, so an all-zero block fails
    ldx #SV_CREDITS
:   clc
    adc f:US_SAV_LONG, x
    inx
    inx
    cpx #SV_SIZE
    bcc :-
    rts

; --- fgsv_save: stamp the block and copy it to battery RAM -------------------
; CONTRACT fgsv_save
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the block's magic and checksum set; all of it copied to SRAM
;   clobbers: A, X, N, Z, C
;   assumes:  nothing — SRAM is written through long addressing
;   tail:     rts
fgsv_save:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_save"
    lda #FGSV_MAGIC
    sta f:US_SAV_LONG + SV_MAGIC
    jsr fgsv_sum
    sta f:US_SAV_LONG + SV_SUM
    ldx #(SV_SIZE - 2)
:   lda f:US_SAV_LONG, x
    sta f:ES_S_FGT_SAVE_RAM_LONG, x
    dex
    dex
    bpl :-
    rts

; --- fgsv_load: battery RAM -> the block, or a new career --------------------
; CONTRACT fgsv_load
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      US_SAV holds the saved career if the battery copy's magic and
;             checksum both hold, otherwise a NEW career (and that is saved)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgsv_load:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_load"
    ldx #(SV_SIZE - 2)
:   lda f:ES_S_FGT_SAVE_RAM_LONG, x
    sta f:US_SAV_LONG, x
    dex
    dex
    bpl :-
    lda f:US_SAV_LONG + SV_MAGIC
    cmp #FGSV_MAGIC
    bne fgsv_new
    jsr fgsv_sum
    cmp f:US_SAV_LONG + SV_SUM
    bne fgsv_new
    rts

; --- fgsv_new: a new career ---------------------------------------------------
; CONTRACT fgsv_new
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the block reset: the starting credits, an empty garage, only
;             the first event open — and saved
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgsv_new:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_new"
    lda #0
    ldx #(SV_SIZE - 2)
:   sta f:US_SAV_LONG, x
    dex
    dex
    bpl :-
    lda a:fgt_start_credits + 0
    sta f:US_SAV_LONG + SV_CREDITS
    lda a:fgt_start_credits + 2
    sta f:US_SAV_LONG + SV_CREDITS + 2
    sep #$20
    .a8
    lda #255
    sta f:US_SAV_LONG + SV_CAR
    ldx #0
:   sta f:US_SAV_LONG + SV_CARS + SVC_MODEL, x
    .repeat SVC_REC
        inx
    .endrepeat
    cpx #(FGT_GARAGE * SVC_REC)
    bcc :-
    rep #$20
    .a16
    jmp fgsv_save
