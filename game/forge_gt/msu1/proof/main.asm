; =============================================================================
; fgt_msu1_proof — does MSU-1 play from GT's 6 MB ExHiROM FastROM cartridge?
; =============================================================================
; The console proof (game.toml's header). What it shares with the game: the
; ROM map and header, FastROM, the NMI stub in bank $00 and the code in $80,
; the sound driver with GT's own banks and the title's song, and the film
; player in the bank the game keeps it in (film_bank.inc).
.p816
.smart

.define SF_HDR_TITLE "GT MSU1 PROOF"
SF_HDR_TITLE_SET = 1
.import SF_LD_MAP_MODE
SF_HDR_MAP_MODE = SF_LD_MAP_MODE
.include "engine_state_globals.inc"     ; GENERATED (allocator)
.include "proof.inc"
.include "tad-audio.inc"
.include "tad_audio_enums.inc"
.import Tad_SongBank: far
SF_IRQ_VECTOR = IRQ
.include "header.inc"
.include "init.inc"
.include "sf_asm.inc"

.segment "CODE"
NMI_STUB:
    rti
; (the vectors enter bank $00, ROM0's slow mirror: one long jump out of it)
NMI:
    jml proof_nmi
IRQ:
    jml film::mfv2_irq

; the game's own NMI stub (game/forge_gt/main.asm fgt_nmi): D = 0 for the core,
; whatever the sound driver's loader had it on
; WIDTH-RISK: interrupt entry at any width; nothing here depends on it
proof_nmi:
    phd
    pea 0
    pld
    phk
    pea .loword(@back)
    php
    jml sm_nmi_core
@back:
    ; REG-LINT: ok — this restores the direct page the interrupted code had (the phd at the stub's entry); nothing after it but the rti
    pld
    rti

SF_SM_DARK = 1                          ; sm_dark_on_far / _off_far, for the read-back
.include "scene_mgr.asm"
.include "input.asm"
.include "fade.asm"
.include "bg_text.asm"
.include "film_bank.inc"
.include "tad_ready.inc"

text_dp_init:
    .a16
    .i16
    stz z:ES_TXT_PTR
    stz z:ES_TXT_TMP
    sep #$20
    .a8
    stz z:ES_TXT_PTR+2
    rep #$20
    .a16
    stz z:ES_TXT_Q + 0
    stz z:ES_TXT_Q + 2
    stz z:ES_TXT_Q + 4
    stz z:ES_TXT_Q + 6
    stz z:ES_TXT_Q + 8
    stz z:ES_TXT_Q + 10
    rts

.segment .sprintf("BANK%d", ES_R_FONT_BIN_WIN)
font_bin:
    .incbin "font_2bpp.bin"
.assert ^font_bin = ES_R_FONT_BIN_BANK, error, "font_bin bank drifted from allocator claim"
.assert .loword(font_bin) = ES_R_FONT_BIN_ADDR, error, "font_bin addr drifted from allocator claim"
.segment "CODE"

.include "scenes/film.asm"
.include "scenes/notes.asm"

; CONTRACT main::sm_nmi_hook
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      the film's VBlank window, while its scene runs
;   clobbers: A, X, Y, N, Z, C
;   assumes:  the NMI
;   tail:     rts
sm_nmi_hook:
    .a8
    .i16
    lda z:ES_SM_CTL
    bne @none
    jsl film::nmi_far
@none:
    .a8
    .i16
    rts

sm_enter_tab:   .word .loword(film::enter), .loword(notes::enter)
sm_tick_tab:    .word .loword(film::tick), .loword(notes::tick)
sm_exit_tab:    .word .loword(film::exit), .loword(notes::exit)

MAIN:
    .a16
    .i16
    jml @fast                           ; into the FastROM mirror, as GT
@fast:
    .a16
    .i16
    jsr sm_init
    jsr input_init
    jsr fade_init
    jsr text_dp_init
    ; ---- the sound driver, as GT boots it, and the title's bank whole ------
    lda #0
    sta f:ES_TAD_BANKS_LONG
    sta f:ES_TAD_BANKS_LONG + 2
    sta f:ES_TAD_BANKS_LONG + 4
    sta f:ES_TAD_BANKS_LONG + 6
    sep #$20
    .a8
    lda f:Tad_SongBank + Song::title
    sta f:ES_TAD_BANKS_LONG
    jsl Tad_Init
    lda #TadAudioMode::STEREO
    sta a:Tad_audioMode
    lda #Song::title
    jsr tad_ready
    rep #$20
    .a16
    ; ---- the chip, the film, the track ---------------------------------------
    jsl msu1_init_l
    lda #PF_WHY_NO_CHIP
    sta z:US_WHY
    lda z:ES_MSU_ON
    beq @fallback
    lda #PF_WHY_NO_FILM
    sta z:US_WHY
    jsl film::probe_far
    bcs @fallback
    lda #PF_WHY_NO_TRACK
    sta z:US_WHY
    lda #PF_TRACK
    jsl msu1_cue_l
    bcs @fallback
    stz z:US_WHY
    ldx #(SCENE_FILM * 2)
    jsr (sm_enter_tab, x)
    sep #$20
    .a8
    jsr tad_up                          ; the DSP is off mute from here on
    rep #$20
    .a16
    bra @on
@fallback:
    .a16
    .i16
    sep #$20
    .a8
    lda #SCENE_NOTES
    sta z:ES_SM_CTL
    rep #$20
    .a16
    ldx #(SCENE_NOTES * 2)
    jsr (sm_enter_tab, x)
@on:
    .a16
    .i16
    sep #$20
    .a8
    lda #$81
    sta a:$4200                         ; NMI + auto-joypad
    jsr fade_start_in
    rep #$20
    .a16
    cli
@loop:
    .a16
    .i16
    jsr input_read
    jsr sm_tick
    jsr fade_tick
    sep #$20
    .a8
    jsl Tad_Process
    rep #$20
    .a16
    jsr sm_frame_sync
    bra @loop
