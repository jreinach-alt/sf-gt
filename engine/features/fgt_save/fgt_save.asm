; =============================================================================
; fgt_save.asm — SUPERFORGE GT: the career block and its battery copies
; =============================================================================
; Global (top level). The live block is US_SAV in work RAM (state.toml); the
; battery holds FGT_SLOTS copies of it, one a career, in the fgt_save_ram
; claim: slot s at s * SV_SIZE. US_SLOT says which one is being played.
; Layout: forge_gt.inc SV_*.
.assert US_SAV_SIZE = SV_SIZE && ES_S_FGT_SAVE_RAM_SIZE = SV_SIZE * FGT_SLOTS, error, "fgt_save: the block, its RAM and its battery claim are not one size"
.assert US_SAV + SV_SIZE <= (1 << 13), error, "fgt_save: the block left the low-RAM mirror (it is read with absolute addressing)"
.assert SV_SIZE = 64, error, "fgt_save: fgsv_base multiplies the slot by 64"
; The magic word is 'F' and the format's version (SV_VER): a slot written by
; any other format fails it and reads as empty — no migration, no partial
; read. FGT_SAVE_VERSION is bumped whenever the layout or meaning changes.
.assert SV_VER = SV_MAGIC + 1 && FGT_SAVE_VERSION <> 'G' && FGT_SAVE_VERSION < 256, error, "fgt_save: the version is the magic word's high byte, and not the first format's 'G'"
FGSV_MAGIC = 'F' | (FGT_SAVE_VERSION << 8)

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

; fgsv_base: X = the current slot's offset in the battery claim. A slot number
; out of range (work RAM is noise before the first file is chosen) reads as
; slot 0. In/out A16 I16. Clobbers A.
fgsv_base:
    .a16
    .i16
    lda f:US_SLOT_LONG
    and #255
    cmp #FGT_SLOTS
    bcc :+
    lda #0
:   .a16
    .i16
    .repeat 6
        asl
    .endrepeat
    tax
    rts

; --- fgsv_save: stamp the block and copy it to its battery slot --------------
; CONTRACT fgsv_save
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT = the slot; US_CODE (non-zero: a DEBUG session)
;   out:      the block's magic and checksum set; all of it copied to the slot
;             — except in a DEBUG session (the title's code was entered this
;             power-on), when the battery is not written at all
;   clobbers: A, X, Y, N, Z, C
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
    sep #$20
    .a8
    lda f:US_CODE_LONG                  ; a DEBUG session: the career lives in
    rep #$20                            ; work RAM only (docs/fgt/design.md 3)
    .a16
    bne @out
    jsr fgsv_base
    ldy #0
:   lda a:US_SAV, y
    sta f:ES_S_FGT_SAVE_RAM_LONG, x
    inx
    inx
    iny
    iny
    cpy #SV_SIZE
    bcc :-
@out:
    .a16
    .i16
    rts

; --- fgsv_read: a battery slot -> the block ----------------------------------
; CONTRACT fgsv_read
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT = the slot
;   out:      US_SAV holds the slot's bytes. Carry CLEAR if its magic and
;             checksum both hold (a career); carry SET if not (an empty slot:
;             the block is then noise, and fgsv_new is the way to make it one)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgsv_read:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_read"
    jsr fgsv_base
    ldy #0
:   lda f:ES_S_FGT_SAVE_RAM_LONG, x
    sta a:US_SAV, y
    inx
    inx
    iny
    iny
    cpy #SV_SIZE
    bcc :-
    lda f:US_SAV_LONG + SV_MAGIC
    cmp #FGSV_MAGIC
    bne @empty
    jsr fgsv_sum
    cmp f:US_SAV_LONG + SV_SUM
    bne @empty
    clc
    rts
@empty:
    .a16
    .i16
    sec
    rts

; --- fgsv_erase: empty a battery slot ----------------------------------------
; CONTRACT fgsv_erase
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT = the slot; US_CODE (non-zero: a DEBUG session)
;   out:      the slot's magic and checksum cleared in the battery copy: it
;             reads as empty from now on — except in a DEBUG session, when
;             nothing is written (the menu refuses the erase first). US_SAV
;             is not touched.
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgsv_erase:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_erase"
    sep #$20
    .a8
    lda f:US_CODE_LONG
    rep #$20                            ; (keeps Z: US_CODE is one byte)
    .a16
    bne @out                            ; DEBUG: the battery is not written
    jsr fgsv_base
    lda #0
    sta f:ES_S_FGT_SAVE_RAM_LONG + SV_MAGIC, x
    sta f:ES_S_FGT_SAVE_RAM_LONG + SV_SUM, x
@out:
    .a16
    .i16
    rts

; --- fgsv_new: a new career ---------------------------------------------------
; CONTRACT fgsv_new
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the block reset: the starting credits, an empty garage, only
;             the first event open, the initials AAA, the options as shipped.
;             NOT saved: the caller saves once the player has put a name to it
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
    lda #'A'
    sta f:US_SAV_LONG + SV_NAME + 0
    sta f:US_SAV_LONG + SV_NAME + 1
    sta f:US_SAV_LONG + SV_NAME + 2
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
    rts
