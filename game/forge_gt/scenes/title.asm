; =============================================================================
; scenes/title.asm — SUPERFORGE GT: the title screen
; =============================================================================
.scope title
    .include "engine_state_title.inc"
    .include "fgt_screen.asm"
    .include "fgt_text_bg.asm"

TITLE_PROMPT = 21 * 32 + 10             ; PRESS START's first cell

enter:
    .a16
    .i16
    lda #FGSC_TITLE
    jsr fgsc_load
    jsr fgtb_arm
    sep #$20
    .a8
    .repeat 4                           ; the (blank) text surface, now, while
        jsr ::fgtt_nmi                  ; the screen is: power-on VRAM is noise
    .endrepeat
    rep #$20
    .a16
    stz z:US_BLINK
    sep #$20
    .a8
    lda #Song::title
    jsr ::Tad_LoadSongIfChanged
    jsr ::fade_start_in
    rep #$20
    .a16
    rts

exit:
    .a16
    .i16
    rts

tick:
    .a16
    .i16
    ; ---- PRESS START, on for 40 frames and off for 24 ----------------------
    lda z:US_BLINK
    bne :+
    ldx #TITLE_PROMPT
    ldy #.loword(::str_press_start)
    jsr ::fgtt_puts
:   .a16
    .i16
    lda z:US_BLINK
    cmp #40
    bne :+
    ldx #TITLE_PROMPT
    ldy #.loword(::str_press_blank)
    jsr ::fgtt_puts
:   .a16
    .i16
    lda z:US_BLINK
    inc a
    cmp #64
    bcc :+
    lda #0
:   .a16
    .i16
    sta z:US_BLINK
    lda z:ES_INP_PRESS
    and #(JOY_START | JOY_A | JOY_B)
    beq @stay
    jsr ::fgsv_load                     ; the saved career, or a new one
    sep #$20
    .a8
    lda #SFX::menu_select
    jsr ::Tad_QueueSoundEffect
    lda #FGT_PAGE_HOME
    sta f:US_PAGE_LONG
    SM_SWITCH "TITLE", "MENU"
    rep #$20
    .a16
@stay:
    .a16
    .i16
    rts
.endscope
