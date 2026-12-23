; =============================================================================
; scenes/film.asm — the proof: the film on its track, then its pictures read back
; =============================================================================
;   1  beat 0: the MSU-1 track starts. The film's picture 0 is due on the
;      display frame beat 10 falls on (docs/fgt/opening_spec.md §2), by the
;      player's own clock.
;   2  the film, start to end; its last picture holds.
;   3  THE READ-BACK: the picture on screen is read out of VRAM and CGRAM by
;      the CPU (screen blank for a moment) and summed, and the sums compared
;      with the ones the build took from the .msu file (proof_sums.inc). The
;      stream's own checks see a byte that did not leave the port; this sees
;      one that landed wrong, or late by one, or not at all.
;   4  the same at PF_SPOTS places along the film: the stream is started a few
;      pictures before each, on its clock, and stopped on it.
;   5  the notes scene: the verdict.
; START starts it all again (from the notes screen).
.scope film
.include "engine_state_film.inc"        ; GENERATED
.segment "BANK190"
.include "film_bank.inc"
.include "blank_bands.asm"
.include "msu1_fmv2.asm"
.include "proof_sums.inc"               ; GENERATED (tools/fgt/opening_pack.py sums)

nmi_far:
    .a8
    .i16
    jsr mfv2_nmi
    rtl
probe_far:
    .a16
    .i16
    jsr mfv2_probe
    rtl

enter_far:
    .a16
    .i16
    stz z:US_STEP
    stz z:US_WAIT
    stz z:US_SPOT
    ldx #(PF_R_WORDS * 2 - 2)
    lda #0
:   sta f:US_RPT_LONG, x
    dex
    dex
    bpl :-
    jsr mfv2_arm
    rtl

exit_far:
    .a16
    .i16
    jsr msu1_stop
    jsr mfv2_disarm
    rtl

; --- the V-IRQ on (post-switch code: a switch restores NMI + joypad only) -----
arm_irq:
    .a16
    .i16
    lda #FV2_V_BOTTOM
    jsr irq_arm_v
    sep #$20
    .a8
    lda #((1 << 7) | (1 << 5) | 1)
    sta a:$4200                         ; NMITIMEN: NMI + V-IRQ + auto-joypad
    rep #$20
    .a16
    rts

tick_far:
    .a16
    .i16
    lda z:US_STEP
    asl
    tax
    jmp (.loword(steps), x)
steps:
    .word .loword(s_settle), .loword(s_film), .loword(s_hold), .loword(s_spot), .loword(s_leave)

s_settle:
    .a16
    .i16
    inc z:US_WAIT
    lda z:US_WAIT
    cmp #PF_SETTLE
    bcs :+
    rtl
:   .a16
    .i16
    jsr arm_irq
    ; ---- beat 0: the track, and the film's clock from it --------------------
    lda #PF_TRACK
    jsr msu1_cue                        ; (stops, loads, waits: ready)
    sep #$20
    .a8
    lda #MSU1_CTL_ONCE
    jsr msu1_go
    rep #$20
    .a16
    lda f:ES_SM_FRAME_LONG
    sta z:US_T0
    clc
    adc #PF_LEAD_NTSC
    tay
    lda z:ES_FV2_FLAGS
    and #FV2_F_PAL
    beq :+
    lda z:US_T0
    clc
    adc #PF_LEAD_PAL
    tay
:   .a16
    .i16
    tya
    sta f:ES_FV2_CTL_LONG + FV2_C_CLOCK0
    lda #0
    sta f:ES_FV2_CTL_LONG + FV2_C_FROM
    lda #MFV2_PLAY_AT
    jsr mfv2_play
    lda #PF_S_FILM
    sta z:US_STEP
    rtl

s_film:
    .a16
    .i16
    lda z:ES_FV2_STATE
    cmp #FV2_ST_DONE
    beq :+
    rtl
:   .a16
    .i16
    lda f:ES_FV2_DIAG_LONG + FV2_D_FLIPS
    sta f:US_RPT_LONG + PF_R_FLIPS
    stz z:US_WAIT
    lda #PF_S_HOLD
    sta z:US_STEP
    rtl

s_hold:
    .a16
    .i16
    inc z:US_WAIT
    lda z:US_WAIT
    cmp #PF_HOLD
    bcs :+
    rtl
:   .a16
    .i16
    jsr read_back                       ; the last picture, or this spot's
    ; ---- the next spot -------------------------------------------------------
    lda z:US_SPOT
    cmp #PF_SPOTS
    bcc :+
    lda #PF_S_LEAVE
    sta z:US_STEP
    rtl
:   .a16
    .i16
    inc z:US_SPOT
    jsr rec_ptr                         ; X = this spot's record
    lda f:pf_sums, x
    sec
    sbc #(PF_RUN - 1)                   ; start a few pictures before it
    sta f:ES_FV2_CTL_LONG + FV2_C_FROM
    asl                                 ; ...on a clock that puts that one up
    eor #$FFFF                          ; PF_LEAD display frames from now
    sec
    adc f:ES_SM_FRAME_LONG
    clc
    adc #PF_LEAD
    sta f:ES_FV2_CTL_LONG + FV2_C_CLOCK0
    phx
    lda #MFV2_PLAY_AT
    jsr mfv2_play
    plx
    lda f:pf_sums, x
    inc a
    sta z:ES_FV2_COUNT                  ; ...and stop on it
    lda #PF_S_SPOT
    sta z:US_STEP
    rtl

s_spot:
    .a16
    .i16
    lda z:ES_FV2_STATE
    cmp #FV2_ST_DONE
    bne :+
    stz z:US_WAIT
    lda #PF_S_HOLD
    sta z:US_STEP
:   .a16
    .i16
    rtl

s_leave:
    .a16
    .i16
.macro PF_KEEP total, check
    lda f:ES_FV2_DIAG_LONG + check
    sta f:US_RPT_LONG + total
.endmacro
    PF_KEEP PF_R_FAILS, FV2_D_FAILS
    PF_KEEP PF_R_SEQBAD, FV2_D_SEQBAD
    PF_KEEP PF_R_LATEFL, FV2_D_LATEFL
    PF_KEEP PF_R_RESYNC, FV2_D_RESYNC
    PF_KEEP PF_R_LATE, FV2_D_LATE
    jsl to_notes_l
    rtl

; --- rec_ptr: X = the sums record of US_SPOT, for this console's stream --------
; a record: the picture, its VRAM sums s1 s2, its CGRAM sums s1 s2 (5 words)
rec_ptr:
    .a16
    .i16
    lda z:ES_FV2_FLAGS
    and #FV2_F_PAL
    beq :+
    lda #(PF_SPOTS + 1)
:   .a16
    .i16
    clc
    adc z:US_SPOT
    sta z:US_S1
    asl
    asl
    adc z:US_S1                         ; (C clear: small numbers)
    asl
    tax                                 ; * 10 bytes
    rts

; --- read_back: the picture on screen, out of VRAM and CGRAM, against the file --
; In/out A16 I16. The screen is blank while it reads (INIDISP through
; scene_mgr's own two halves), the band IRQ re-armed after.
read_back:
    .a16
    .i16
    jsl sm_dark_on_far
    jsr rec_ptr
    lda f:pf_sums, x
    cmp z:ES_FV2_SHOWN                  ; the picture the record is of?
    beq :+
    jmp @bad
:   .a16
    .i16
    phx
    lda z:ES_FV2_FRONT
    tax
    lda f:fv2_excl_tab, x
    ldy #(FV2_P1 / 2)
    jsr sum_start
    jsr sum_vram
    lda #ES_V_FV2_CHR_Z
    ldy #(FV2_P2 / 2)
    jsr sum_vram
    plx
    lda f:pf_sums + 2, x
    cmp z:US_S1
    bne @bad
    lda f:pf_sums + 4, x
    cmp z:US_S2
    bne @bad
    jsr sum_start
    jsr sum_cgram
    lda f:pf_sums + 6, x
    cmp z:US_S1
    bne @bad
    lda f:pf_sums + 8, x
    cmp z:US_S2
    beq @good
@bad:
    .a16
    .i16
    lda f:US_RPT_LONG + PF_R_BAD
    inc a
    sta f:US_RPT_LONG + PF_R_BAD
@good:
    .a16
    .i16
    lda f:US_RPT_LONG + PF_R_READ
    inc a
    sta f:US_RPT_LONG + PF_R_READ
    sep #$20
    .a8
    lda #15
    sta z:ES_SM_NMI + 1                 ; full brightness from the next NMI
    rep #$20
    .a16
    jsl sm_dark_off_far
    jmp arm_irq

sum_start:
    .a16
    .i16
    stz z:US_S1
    stz z:US_S2
    rts

; sum_vram: Y words from VRAM word A into the sums. s1 += w, s2 += s1: a word
; out of place changes s2. Clobbers A, X, Y.
sum_vram:
    .a16
    .i16
    ldx #$0080
    stx a:$2115                         ; VMAIN: +1 after the high byte
    sta a:$2116
    lda a:$2139                         ; (the port's one word of prefetch)
    clc
:   lda a:$2139
    adc z:US_S1
    sta z:US_S1
    clc
    adc z:US_S2
    sta z:US_S2
    clc
    dey
    bne :-
    rts

; sum_cgram: CGRAM's 256 words into the sums. X kept.
sum_cgram:
    .a16
    .i16
    phx
    sep #$20
    .a8
    stz a:$2121
    ldx #ES_C_FV2_PAL_WORDS
@c:
    .a8
    .i16
    lda a:$213B
    xba
    lda a:$213B
    and #$7F                            ; (bit 7 is open bus)
    xba
    rep #$20
    .a16
    clc
    adc z:US_S1
    sta z:US_S1
    clc
    adc z:US_S2
    sta z:US_S2
    sep #$20
    .a8
    dex
    bne @c
    rep #$20
    .a16
    plx
    rts

.segment "CODE"
enter:
    .a16
    .i16
    jsl enter_far
    rts
tick:
    .a16
    .i16
    jsl tick_far
    rts
exit:
    .a16
    .i16
    jsl exit_far
    rts
to_notes_l:
    .a16
    .i16
    sep #$20
    .a8
    SM_SWITCH "FILM", "NOTES"
    rep #$20
    .a16
    rtl
.endscope
