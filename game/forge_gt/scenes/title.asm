; =============================================================================
; scenes/title.asm — SUPERFORGE GT: the title screen
; =============================================================================
.scope title
    .include "engine_state_title.inc"
; THE TITLE RUNS IN THE FAR CODE BANK (FARCODE, $FE: vendor/rom/exhirom_6m.cfg),
; to leave bank $80 to the race and the menu. What stays in $80: the scene's
; three entry points (scene_mgr's tables hold 16-bit addresses, and jsr them),
; the VBlank routines sm_nmi_hook jsr's (each file keeps its own in CODE), the
; text layer's arm (fgt_text_bg, shared) and the thunks the far code calls
; bank $80 through. DB stays 0 throughout; far tables are read with long
; addresses. make rom0-check holds the rules (docs/fgt/design.md section 3).
.segment "FARCODE"
    .include "fgt_screen.asm"
.segment "CODE"
    .include "fgt_text_bg.asm"
.segment "FARCODE"
    .include "fgt_evening.asm"
    .include "fgt_title.asm"
    .include "fgt_screen_fade.asm"
    .include "fgt_intro.asm"

TITLE_PROMPT = 21 * 32 + 10             ; PRESS START's first cell
TITLE_OPEN   = 24 * 32 + 3              ; the code's message: first cell
TITLE_GOLD   = (FGT_TEXT_GOLD << 10) | FGTT_PRIO

enter_far:
    .a16
    .i16
    lda #FGSC_TITLE
    jsr fgsc_load
.ifdef FGT_MSU1
    ; settled from its first frame (from the opening, or from the menu): the
    ; intro's card would be loaded and never seen, and the black between the
    ; film and the title is as long as this routine
    sep #$20
    .a8
    lda f:US_TBACK_LONG
    rep #$20
    .a16
    beq :+
    stz z:FS_DIRTY
    stz z:FS_CARD
    stz z:FS_S
    bra :++
:   .a16
    .i16
.endif
    jsr fgsc_card_arm                   ; the intro's card on BG2, CGRAM black
.ifdef FGT_MSU1
:   .a16
    .i16
.endif
    jsl fgtb_arm_l
    jsr fgev_arm                        ; the evening's art, its clock waiting
    jsr fgti_arm
    jsr fgin_arm                        ; the intro from its first frame
    ; (nt6u) back from the menu's exit window (scenes/menu.asm mx_*): the
    ; title as a skip of the intro leaves it — settled, the code from its
    ; first press — not the intro again
    sep #$20
    .a8
    lda f:US_TBACK_LONG
    beq @boot
    lda #0
    sta f:US_TBACK_LONG
    rep #$20
    .a16
    jsr fgin_skip
    jsr title_settle
.ifdef FGT_MSU1
    jsr title_play                      ; its first frame whole: the prompt too
.endif
    sep #$20
@boot:
    .a8
    .i16
    .repeat 4                           ; the (blank) text surface, now, while
        jsl ::fgtt_nmi_l                ; the screen is: power-on VRAM is noise
    .endrepeat
    rep #$20
    .a16
.ifndef FGT_MSU1
    stz z:US_BLINK                      ; (the enhanced build's title_settle has,
.endif                                  ; and its first frame has counted one)
    stz z:US_CODEI
    sep #$20
    .a8
    lda #Song::title
    jsl tad_load_song_l
    jsl fade_start_in_l
    rep #$20
    .a16
    rtl

.ifdef FGT_MSU1
; live_far: the title takes over from the opening on a screen that stays lit
; (game/forge_gt/msu1/arrival.inc): enter_far as a skip leaves it, without its
; tiles, maps and registers. The arrival has put the tiles there; the
; registers and the maps are the next VBlank's (US_ALIVE, live_nmi_far).
; CONTRACT live_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      every state word of the settled title, its first frame staged
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  the main thread, inside one frame; the text's surface is blank in
;             the shadow and in VRAM; scene_mgr's HDMA shadow cleared
;   tail:     rtl
live_far:
    .a16
    .i16
    lda #ES_V_FGT_TXT_MAP
    sta z:FGTT_VBASE
    lda #FGTT_PRIO
    sta z:FGTT_ATTR
    lda #0                              ; (the surface is up: no row is due)
    ldx #(FGTT_ROWS - 2)
:   sta f:ES_FGT_TXT_DIRTY_LONG, x
    dex
    dex
    bpl :-
    stz z:FGTT_PEND
    stz z:FGTT_CUR
    stz z:FS_DIRTY
    stz z:FS_CARD
    stz z:FS_S
    stz z:IN_PR
    stz z:IN_PD
    stz z:IN_CL
    lda #$FFFF
    sta z:IN_LR
    sta z:IN_LD
    lda f:US_OPENT_LONG                 ; fgev_on_song counts the frames a cut
    clc                                 ; misses: this switch misses none
    adc #FGEV_BLIND_NTSC
    sta f:US_OPENT_LONG
    jsr fgev_state
    jsr fgti_tabs
    jsr fgti_chans
    jsr fgti_restart
    jsr fgti_park
    jsr fgin_skip
    jsr title_settle
    stz z:EV_CLR                        ; (live_nmi_far asks for it, later)
    jsr title_play
    lda #15
    sta z:ES_FADE_CTL                   ; full, idle: as a cut leaves it
    lda #1
    sta f:US_ALIVE_LONG
    rtl
.assert FGEV_BLIND_NTSC = FGEV_BLIND_PAL, error, "title: live_far counts one console's blind frame"
.endif

exit_far:
    .a16
    .i16
    jsr fgin_park
    jsr fgev_park
    jsr fgti_disarm
    rtl

; title_settle: the intro is over — the title from here is the title as it
; opened before the intro existed: PRESS START from the top of its blink, the
; code from its first press, the effects from their first frame. The picture,
; BG2 and the emblem are fgin_tick's (already staged). In/out A16 I16.
title_settle:
    .a16
    .i16
    stz z:US_BLINK
    stz z:US_CODEI
    jsr fgev_settle
    jmp fgti_restart

tick_far:
    .a16
    .i16
    jsr fgev_clock                      ; the evening goes by the song, not by
                                        ; when the intro ends or is skipped
    lda z:IN_F                          ; the power-on intro first (fgt_intro)
    cmp #FGIN_FRAMES
    bcs @title
    jsr fgin_tick
    bcc :+
    jsr title_settle                    ; over (or skipped): the title, settled
:   .a16
    .i16
    rtl
@title:
    .a16
    .i16
    jsr title_play
    jsr title_code_tick
.ifdef FGT_FILMCHECK
    jsr fc_tick                         ; (the console test build only)
.endif
    lda z:ES_INP_PRESS
    and #(JOY_START | JOY_A | JOY_B)
    beq @stay
    sep #$20
    .a8
    lda #SFX::menu_select
    jsl tad_sfx_l
    lda f:US_CODE_LONG                  ; a DEBUG session: straight to HOME,
    beq @file                           ; on a career the menu makes for it
    lda #FGT_PAGE_HOME                  ; (menu.asm mn_debug_enter): DRIVERS
    bra @page                           ; and NEW DRIVER are never shown
@file:
    .a8
    .i16
    lda #FGT_PAGE_FILE                  ; whose career? (the menu's FILE page)
@page:
    .a8
    .i16
    sta f:US_PAGE_LONG
    lda #FGT_CONFIRM                    ; the confirm plays out before the
    sta f:US_MDLY_LONG                  ; music's fade starts (main.asm)
    jsl title_switch_l                  ; SM_SWITCH "TITLE", "MENU"
    rep #$20
    .a16
@stay:
    .a16
    .i16
    rtl

; leaving_far: the settled title while START's sound and the music's fall play
; out and the screen fades (scene_mgr's phase 1: the scene's tick has stopped).
; The evening, the prompt and the effects go on: a train that stood still at
; full brightness for most of a second is seen. No key is read.
; CONTRACT leaving_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      if the title is fading out, a frame of it, but for its keys
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  once a frame from the music's tick, on a transition already going
;   tail:     rtl
leaving_far:
    .a16
    .i16
    lda z:ES_SM_CTL                     ; scene now, and (high byte) next
    and #$00FF
    cmp #::FGT_SCENE_TITLE
    bne :+
    lda z:ES_SM_CTL + 2
    and #$00FF
    cmp #1                              ; fading out
    bne :+
    lda f:US_MDLY_LONG                  ; START's own frame, with the music
    and #$00FF                          ; still coming up: the tick has run
    cmp #FGT_CONFIRM
    beq :+
    jsr fgev_clock
    jsr title_play
:   .a16
    .i16
    rtl

; title_play: a frame of the settled title, but for its keys. In/out A16 I16.
title_play:
    .a16
    .i16
    jsr fgev_tick
    lda z:US_BLINK                      ; the effects, with the prompt's state
    cmp #40                             ; this frame (on for blink 0..39)
    lda #0
    bcs :+
    inc a
:   .a16
    .i16
    jsr fgti_tick
    ; ---- PRESS START, on for 40 frames and off for 24 ----------------------
    lda z:US_BLINK
    bne :+
    ldx #TITLE_PROMPT
    ldy #.loword(::str_press_start)
    jsl ::fgtt_puts_l
:   .a16
    .i16
    lda z:US_BLINK
    cmp #40
    bne :+
    ldx #TITLE_PROMPT
    ldy #.loword(::str_press_blank)
    jsl ::fgtt_puts_l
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
    rts

; --- the code ---------------------------------------------------------------
; Ten presses on the title, each alone in its frame: the five gears of an H
; gate on the d-pad — left, up (first); down (second); right, up (third);
; down (fourth); right, up (fifth) — then the paddles, L and R. Any other
; press starts the count again (from one, if it is the code's first press).
; None of the ten is START, A or B, the title's only keys, and the title is
; the only page that listens: no menu can enter it, and nothing on the title
; is pressed but START / A / B in normal use. It starts a DEBUG session for
; the rest of the power-on: START goes straight to HOME on a fresh career
; named DBG, made in work RAM with every event open and at least
; FGT_OPEN_CREDITS (menu.asm mn_debug_enter, mn_open) — DRIVERS and NEW
; DRIVER are never shown — and nothing is written to the battery (fgt_save).
; docs/fgt/design.md section 3.
title_code:
    .word JOY_LEFT, JOY_UP, JOY_DOWN, JOY_RIGHT, JOY_UP
    .word JOY_DOWN, JOY_RIGHT, JOY_UP, JOY_L, JOY_R
TITLE_CODE_LEN = (* - title_code) / 2

; title_code_tick: this frame's presses against the code. In/out A16 I16.
; TICK: ok — reads this frame's presses (an edge is one press on either console); counts presses, not time
title_code_tick:
    .a16
    .i16
    lda z:ES_INP_PRESS
    beq @out
    lda z:US_CODEI
    cmp #TITLE_CODE_LEN
    bcs @out                            ; landed already: nothing more to match
    asl
    tax
    lda z:ES_INP_PRESS
    cmp f:title_code, x
    beq @match
    ldx #0                              ; a miss: start again — from one, if this
    cmp f:title_code                    ; press is itself the code's first
    bne :+
    inx
:   .a16
    .i16
    stx z:US_CODEI
    rts
@match:
    .a16
    .i16
    inc z:US_CODEI
    lda z:US_CODEI
    cmp #TITLE_CODE_LEN
    bne @out
    ; ---- it lands: a DEBUG session, a fanfare and a gold line -------------
    jsr fgti_burst                      ; ...a sweep and every glint at once
    sep #$20
    .a8
    lda #1
    sta f:US_CODE_LONG
    lda #SFX::final_lap
    jsl tad_sfx_l
    rep #$20
    .a16
    lda #TITLE_GOLD
    sta z:FGTT_ATTR
    ldx #TITLE_OPEN
    ldy #.loword(::str_code_open)
    jsl ::fgtt_puts_l
    lda #FGTT_PRIO                      ; (PRESS START stays white)
    sta z:FGTT_ATTR
@out:
    .a16
    .i16
    rts

.ifdef FGT_FILMCHECK
.include "film_check.inc"
.endif

; --- the near side (bank $80) -------------------------------------------------
.segment "CODE"
; the scene's entry points, as scene_mgr's tables name them (A16 I16 DB=0 in
; and out, as scene_mgr's contract): each the far routine behind a jsl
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

; thunks: bank $80 routines for the far code, each behind a jsr — the same
; registers, widths and flags in and out; the contracts are the routines'.
; The edge's switch stays a macro expansion here, in $80.
fgtb_arm_l:
    .a16
    .i16
    jsr fgtb_arm
    rtl
tad_load_song_l:
    .a8
    .i16
    jsr ::Tad_LoadSongIfChanged
    rtl
tad_playing_l:
    .a8
    .i16
    jsr ::Tad_IsSongPlaying
    rtl
tad_sfx_l:
    .a8
    .i16
    jsr ::Tad_QueueSoundEffect
    rtl
fade_start_in_l:
    .a8
    .i16
    jsr ::fade_start_in
    rtl
; WIDTH-RISK: entered A8 I16 (as the PRESS START path calls it); SM_SWITCH's
; own contract is A8 / I16 in and out.
title_switch_l:
    .a8
    .i16
    SM_SWITCH "TITLE", "MENU"
    rtl
.endscope
