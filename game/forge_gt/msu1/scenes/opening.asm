; =============================================================================
; scenes/opening.asm — SUPERFORGE GT, the enhanced build: logo -> film -> title
; =============================================================================
; docs/fgt/opening_spec.md is what the player sees; this is how. ONE scene
; holds the logo and the film, because the emblem may not leave the screen
; between them:
;
;   beat 0    the MSU-1 track starts and the emblem rolls in. Everything after
;             is counted in display frames from here (OP_I, off scene_mgr's own
;             VBlank count), so a late frame shifts nothing
;   beat 4    the emblem stops; the card comes up behind it, holds, goes
;   ~beat 9.6 the card is dark: BG off, the letterbox on (it blanks black
;             lines), the band IRQ armed. The emblem is eight sprites that
;             nothing touches any more
;   beat 10   picture 0 — the same emblem, on black — has streamed into buffer
;             B and the shared tiles, none of which the logo used. In the top
;             band, above the emblem, one window writes the film's 256 colours
;             over the logo's and shows BG1 instead of the sprites
;   beat 118  the title's song starts (loaded since power-on, paused)
;   beat 126  the title, cut to at full brightness: the switch starts
;             OP_ENTER frames earlier, over the film's last, still pictures
;
; START, A or B at any moment: the track stops, the song starts, and the title
; comes settled, as a skip of the standard intro leaves it.
;
; Without the chip, a usable film or the track, MAIN never comes here: the
; title scene plays the standard build's intro.
;
; THE BANK. All of it is in window 190 (engine/features/fgt_msu1_rom), DB = 0:
; far tables by long addresses, bank $80 through the thunks at the end.
.scope opening
.include "engine_state_opening.inc"     ; GENERATED
.segment "BANK190"
.include "film_bank.inc"
.include "blank_bands.asm"
FV2_GUEST = 1                           ; the film's windows, once it is over, are
                                        ; ar_window's (arrival.inc)
.include "msu1_fmv2.asm"

; --- where the logo stands in the film's memory (feature.toml's header) ----------
OP_CHR    = ES_V_FV2_CHR_X              ; the card's tiles, as BG1 and BG2 count
OP_WMAP   = ES_V_FV2_CHR_X + (4 << 10)  ; its words' map (BG1)
OP_LMAP   = ES_V_FV2_CHR_X + (6 << 10)  ; its lines' map, 64x32 (BG2)
OP_CARD_T = OP_CHR + FGIN_PANEL_TILES * 16      ; (the maps number the tiles from
                                        ; after the panels', as on the title)
OP_SC_W   = (OP_WMAP >> 8)
OP_SC_L   = (OP_LMAP >> 8) | 1          ; 64x32
OP_NBA    = (OP_CHR >> 12) | ((OP_CHR >> 12) << 4)
.assert (OP_CHR & $0FFF) = 0, error, "opening: the card's tile base is not a BG tile base"
.assert OP_CARD_T + FGIN_CARD_TILES * 16 <= OP_WMAP && OP_WMAP + 1024 <= OP_LMAP && OP_LMAP + FGIN_LINES_MAP_BYTES / 2 <= ES_V_FV2_CHR_X + ES_V_FV2_CHR_X_WORDS, error, "opening: the card does not fit in buffer A's own tiles"
OP_OBSEL  = (3 << 5) | (ES_V_FGT_OP_OBJ >> 13)  ; 16x16 + 32x32
.assert (ES_V_FGT_OP_OBJ & $1FFF) = $1000 + FGO_T_ROW * 256, error, "opening: the emblem's tiles are not where open_fx.py numbers them"
.assert ES_V_FGT_OP_OBJ_WORDS * 2 = OP_OBJ_BYTES, error, "opening: the emblem's tiles and their claim"
OP_CPAL   = FGIN_CARD_PAL * 16          ; CGRAM: the card's palette...
OP_EPAL   = 176                         ; ...the emblem's, OBJ palettes 3..7
OP_OAM    = ES_OAM_SHADOW + ES_O_FGT_OP_OAM * 4
OP_OAM_HI = ES_OAM_SHADOW + 128 * 4 + ES_O_FGT_OP_OAM / 4
.assert ES_O_FGT_OP_OAM .mod 4 = 0 && ES_O_FGT_OP_OAM_SPRITES = 8, error, "opening: the emblem is two whole OAM high bytes"
OP_TM_LOGO = $13                        ; BG1, BG2, sprites
OP_TM_EMB  = $10                        ; sprites alone
OP_UP_REGS = $4300 + ES_D_FGT_OP_UP_CH * 16

OP_TRACK  = 1                           ; <rom>-1.pcm
OP_CPU_MIN = 2                          ; the oldest S-CPU version the film runs on
; TICK: ok — ticks for the boot's first joypad reads to settle: hardware frames
OP_SETTLE = 3
; TICK: ok — display frames of head start for a disc seek, not a rate
OP_SLACK  = 8                           ; display frames between the card's first
                                        ; and the seek for the film: any will do
; the switch to the title, display frames from the tick that asks for it to
; the first frame the title is on screen at full brightness (measured:
; tests/test_fgt_opening.py holds it): asked for that long before beat 126
OP_ENTER_NTSC = 2
OP_ENTER_PAL  = 2

; US_OST, what the scene is doing
OP_S_SETTLE = 0
OP_S_LOGO   = 1
OP_S_FILM   = 2
OP_S_LEAVE  = 3
OP_S_ARRIVE = 4                         ; (arrival.inc)
; US_ONMI, for VBlank (bits; written as a word, read by the NMI's A8)
OP_N_CARD   = 1                         ; a record's card palette and scroll
OP_N_BARS   = 4                         ; the arrival's bars (arrival.inc ar_nmi)
OP_N_BEAM   = 8                         ; ...and its beam
OP_N_DARK   = 2                         ; the card has gone: sprites alone, the
                                        ; film's layer behind them

; --- op_up: A bytes at X (bank Y's low byte... in US_OT) to VRAM word Y ----------
; In/out A16 I16. Clobbers A.
op_up:
    .a16
    .i16
    sta a:OP_UP_REGS + 5                ; DAS
    stx a:OP_UP_REGS + 2
    sty a:$2116
    sep #$20
    .a8
    lda z:US_OT
    sta a:OP_UP_REGS + 4
    lda #$80
    sta a:$2115
    lda #ES_D_FGT_OP_UP_DMAP
    sta a:OP_UP_REGS + 0
    lda #ES_D_FGT_OP_UP_BBAD
    sta a:OP_UP_REGS + 1
    lda #(1 << ES_D_FGT_OP_UP_CH)
    sta a:$420B
    rep #$20
    .a16
    rts

; --- enter -----------------------------------------------------------------------
; In/out: A16 I16 DB=0, forced blank and the NMI masked (MAIN's boot block: the
; opening is the power-on scene and no edge comes to it).
enter_far:
    .a16
    .i16
    jsr mfv2_arm                        ; the film's maps, its gate, its header
    lda z:ES_SM_NMI + 2                 ; ...but no letterbox yet: the card is
    and #.loword(~(1 << ES_H_BB_GATE_CH))       ; a whole screen
    sta z:ES_SM_NMI + 2
    ; ---- the logo's tiles and maps -------------------------------------------
    lda #^fgt_intro_card_chr_bin
    sta z:US_OT
    ldx #.loword(fgt_intro_card_chr_bin)        ; FAR-LINT: ok — a DMA source; its bank is US_OT
    ldy #OP_CARD_T
    lda #(FGIN_CARD_TILES * 32)
    jsr op_up
    lda #^fgt_intro_card_map_bin
    sta z:US_OT
    ldx #.loword(fgt_intro_card_map_bin)
    ldy #OP_WMAP
    lda #FGIN_WORDS_MAP_BYTES
    jsr op_up
    ldx #.loword(fgt_intro_card_map_bin + FGIN_WORDS_MAP_BYTES)
    ldy #OP_LMAP
    lda #FGIN_LINES_MAP_BYTES
    jsr op_up
    lda #^op_obj_bin
    sta z:US_OT
    ldx #.loword(op_obj_bin)            ; FAR-LINT: ok — a DMA source; its bank is US_OT
    ldy #ES_V_FGT_OP_OBJ
    lda #OP_OBJ_BYTES
    jsr op_up
    ; ---- the emblem's colours; the card's layers -----------------------------
    sep #$20
    .a8
    lda #OP_EPAL
    sta a:$2121
    ldx #0
:   lda f:fgt_intro_pal_bin, x
    sta a:$2122
    inx
    cpx #ES_R_FGT_INTRO_PAL_SIZE
    bcc :-
    lda #OP_OBSEL
    sta a:$2101
    lda #$01
    sta a:$2105                         ; BGMODE 1
    lda #OP_SC_W
    sta a:$2107
    lda #OP_SC_L
    sta a:$2108
    lda #OP_NBA
    sta a:$210B
    stz a:$210F
    stz a:$210F                         ; BG2HOFS 0
    lda #(FGIN_LINE_PERIOD - 1)
    sta a:$2110
    stz a:$2110                         ; BG2VOFS: map row 24 on the first line
    lda #OP_TM_LOGO
    sta a:$212C
    lda #15
    sta z:ES_SM_NMI + 1                 ; full brightness: it is black
    rep #$20
    .a16
    ; ---- the state -----------------------------------------------------------
    stz z:US_OST
    stz z:US_OI
    stz z:US_ONMI
    stz z:US_OS
    stz z:US_OSONG
    lda #1
    sta z:US_OLIVE                      ; the emblem's OAM goes up every frame
    jmp op_song_none

; op_song_none: US_OPENT, for the title's clock: the song has not started
op_song_none:
    .a16
    .i16
    lda #0
    sta f:US_OPENT_LONG
    rtl

exit_far:
    .a16
    .i16
.ifdef FGT_FILMCHECK
    jsr op_keep
    bra op_kept
op_keep:
    .a16
    .i16
.macro OP_KEEP word, check
    lda f:ES_FV2_DIAG_LONG + check
    sta f:US_FCHK_LONG + (word) * 2
.endmacro
    OP_KEEP 0, FV2_D_FAILS
    OP_KEEP 1, FV2_D_SEQBAD
    OP_KEEP 2, FV2_D_LATEFL
    OP_KEEP 3, FV2_D_RESYNC
    OP_KEEP 4, FV2_D_LATE
    OP_KEEP 5, FV2_D_GUARD
    OP_KEEP 6, FV2_D_FLIPS
    lda z:ES_FV2_COUNT
    sta f:US_FCHK_LONG + 22             ; the pictures the file says it has
    lda z:ES_MSU_FAIL
    and #$00FF
    sta f:US_FCHK_LONG + 18             ; the driver's own flag: a seek timed out
    lda z:ES_FV2_SHOWN
    inc a
    sta f:US_FCHK_LONG + 24             ; the picture on screen, from 1 (0: none)
    lda #1
    sta f:US_FCHK_LONG + 14
    rts
op_kept:
    .a16
    .i16
.endif
    jsr mfv2_disarm
    jsr ar_off
    ldx #(67 * 4)                       ; the emblem's sprites (and the logo's)
                                        ; are the title's
:   lda #(240 << 8)                     ; intro's: off screen
    sta a:AR_OAM, x
    stz a:AR_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
    stz a:OP_OAM_HI
    rtl

; --- tick --------------------------------------------------------------------------
tick_far:
    .a16
    .i16
    lda z:US_OST
    cmp #OP_S_LEAVE
    bne :+
    jmp op_leave
:   .a16
    .i16
    lda z:ES_INP_PRESS
    and #(JOY_START | JOY_A | JOY_B)
    beq :+
    jmp op_go                           ; skipped (the press is spent here)
:   .a16
    .i16
    lda z:US_OST
    bne @run
    ; ---- before beat 0 ---------------------------------------------------------
    inc z:US_OI
    lda z:US_OI
    cmp #OP_SETTLE
    bcs :+
    rtl
:   .a16
    .i16
    lda f:ES_SM_FRAME_LONG              ; beat 0 is the display frame this tick
    sta z:US_OT0                        ; runs before: what it starts is heard
                                        ; with it
    lda #MSU1_CTL_ONCE                  ; the track (cued at power-on)
    sep #$20
    .a8
    jsr msu1_go
    rep #$20
    .a16
    lda #OP_S_LOGO
    sta z:US_OST
@run:
    .a16
    .i16
    ; ---- this tick stages display frame US_OI after beat 0 ----------------------
    lda f:ES_SM_FRAME_LONG
    inc a
    sec
    sbc z:US_OT0
    sta z:US_OI
    lda z:US_OST
    cmp #OP_S_LOGO
    bne @film
    jsr op_logo
@film:
    .a16
    .i16
    ; ---- beat 118: the title's song ---------------------------------------------
    lda z:US_OSONG
    bne @title
    ldx #0
    jsr op_when                         ; A = beat 118's frame
    cmp z:US_OI
    bcc :+
    bne @title
:   .a16
    .i16
    jsr op_song
@title:
    .a16
    .i16
    lda z:US_OST
    cmp #OP_S_ARRIVE
    bne @wait
    jsr ar_tick
    rtl
@wait:
    .a16
    .i16
    cmp #OP_S_FILM
    bne :+
    jsr ar_begin                        ; beat 124: the film stands: the title's
:   .a16                                ; tiles behind it
    .i16
    ; ---- the title, OP_ENTER frames before beat 126 ------------------------------
    ldx #2
    jsr op_when
    cmp z:US_OI
    beq op_leave
    bcc op_leave
    rtl

; op_go: a press. Straight to the title, whatever is going on.
op_go:
    .a16
    .i16
.ifdef FGT_FILMCHECK
    lda #1
    sta f:US_FCHK_LONG + 20             ; the film was skipped
.endif
    lda #OP_S_LEAVE
    sta z:US_OST
op_leave:
    .a16
    .i16
    lda #OP_S_LEAVE
    sta z:US_OST
    jsr msu1_stop
    lda z:US_OSONG                      ; the song has its start (the driver
    bne :+                              ; takes one command at a time: it may
    jsr op_song                         ; be a frame)
    lda z:US_OSONG
    bne :+
    rtl
:   .a16
    .i16
    sep #$20
    .a8
    lda #1
    sta f:US_TBACK_LONG                 ; the title: settled, no intro
    rep #$20
    .a16
    jsl to_title_l
    rtl

; op_song: the title's song starts, if the driver has room for the command
; (then US_OSONG = 1, and US_OPENT the VBlank count of it). In/out A16 I16.
op_song:
    .a16
    .i16
    sep #$20
    .a8
    lda #TadCommand::UNPAUSE
    jsl ::fgt_queue_cmd_l
    rep #$20
    .a16
    bcc :+
    lda #1
    sta z:US_OSONG
    lda f:ES_SM_FRAME_LONG
    ora #1                              ; (0 says: not started)
    sta f:US_OPENT_LONG
:   .a16
    .i16
    rts

; op_when: A = the display frame X names, for this console: 0 beat 118, 2 the
; switch to the title, 4 beat 10, 6 the film's picture that stays, 8 the bars'
; first frame. In/out A16 I16; X clobbered.
op_when:
    .a16
    .i16
    lda z:ES_RGN_PAL
    beq :+
    txa
    clc
    adc #(op_when_pal - op_when_ntsc)
    tax
:   .a16
    .i16
    lda f:op_when_ntsc, x
    rts
; (a sound started by the tick that stages display frame n is heard with frame
; n - 1, the one that tick runs before)
op_when_ntsc: .word FGO_NTSC_SONG + 1, FGO_NTSC_TITLE - OP_ENTER_NTSC, FGO_NTSC_FILM, FGA_NTSC_LAST, FGA_NTSC_OPEN
op_when_pal:  .word FGO_PAL_SONG + 1, FGO_PAL_TITLE - OP_ENTER_PAL, FGO_PAL_FILM, FGA_PAL_LAST, FGA_PAL_OPEN

; --- op_logo: the logo's record for display frame US_OI --------------------------
; In/out A16 I16. Clobbers A, X, Y.
op_logo:
    .a16
    .i16
    lda z:US_OI
    ldx z:ES_RGN_PAL
    bne @pal
    cmp #FGO_NTSC_N
    bcs @dark
    cmp #(FGO_NTSC_CARD + OP_SLACK)
    ldy #FGO_NTSC_TL
    bra @rec
@pal:
    .a16
    .i16
    cmp #FGO_PAL_N
    bcs @dark
    cmp #(FGO_PAL_CARD + OP_SLACK)
    ldy #FGO_PAL_TL
@rec:
    .a16
    .i16
    bcc :+
    jsr op_seek                         ; the film's first record, on its clock
:   .a16
    .i16
    sty z:US_OT
    ; ---- a record is four bytes: its pose, the card's level, the flags -------
    lda z:US_OI
    asl
    asl
    adc z:US_OT                         ; (C clear)
    tax
    lda f:op_tl_bin + 2, x              ; the level, and (high byte) the flags
    pha                                 ; WIDTH-RISK: pushed A16 (2 B)
    lda f:op_tl_bin, x
    tax
    ldy #0
:   lda f:op_pose_bin, x
    sta a:OP_OAM, y
    inx
    inx
    iny
    iny
    cpy #32
    bcc :-
    lda f:op_pose_bin, x
    sta a:OP_OAM_HI
    lda 1, s
    and #$00FF
    asl
    asl
    asl
    asl
    asl                                 ; * 32: the level's palette
    sta z:US_OLV
    pla                                 ; WIDTH-RISK: pulled A16
    and #(FGO_FL_SCROLL << 8)
    beq :+
    lda z:US_OS                         ; the lines a step down-left
    inc a
    cmp #FGIN_LINE_PERIOD
    bcc :++
    lda #0
    bra :++
:   .a16
    .i16
    lda z:US_OS
:   .a16
    .i16
    sta z:US_OS
    lda #OP_N_CARD
    tsb z:US_ONMI
    rts
@dark:
    .a16
    .i16
    ; ---- the card has gone (its last record, dark, is on screen): the film's
    ; layer, the letterbox and the bands' IRQ. The emblem stands -----------------
    lda #OP_N_DARK
    sta z:US_ONMI
    lda z:ES_SM_NMI + 2
    ora #(1 << ES_H_BB_GATE_CH)
    sta z:ES_SM_NMI + 2
    lda #FV2_V_BOTTOM
    jsr irq_arm_v
    sep #$20
    .a8
    lda #((1 << 7) | (1 << 5) | 1)      ; NMITIMEN: NMI + V-IRQ + auto-joypad
    sta a:$4200
    rep #$20
    .a16
    lda #OP_S_FILM
    sta z:US_OST
    rts

; op_seek: once: the stream positioned at picture 0, due on beat 10. In/out A16
; I16, Y kept.
op_seek:
    .a16
    .i16
    lda z:ES_FV2_STATE
    cmp #FV2_ST_IDLE
    bne :+
    phy
    ldx #4
    jsr op_when
    clc
    adc z:US_OT0
    sta f:ES_FV2_CTL_LONG + FV2_C_CLOCK0
    lda #0
    sta f:ES_FV2_CTL_LONG + FV2_C_FROM
    lda #MFV2_PLAY_AT
    jsr mfv2_play
    ldx #6                              ; the film stops on the picture that stays
    jsr op_when
    inc a
    cmp z:ES_FV2_COUNT
    bcs @whole
    sta z:ES_FV2_COUNT
@whole:
    .a16
    .i16
    ply
:   .a16
    .i16
    rts

; --- nmi_far: the VBlank work (the hook has sent the emblem's OAM) -----------------
; WIDTH-RISK: entered and left A8 I16, the hook's.
nmi_far:
    .a8
    .i16
    lda z:US_ONMI
    beq @n_film
    and #OP_N_BARS
    beq :+
    jsr ar_nmi
    bra @n_done
:   .a8
    .i16
    lda z:US_ONMI
    and #OP_N_CARD
    beq @n_dark
    ; ---- the card: its palette at its level, its lines' scroll --------------------
    lda #OP_CPAL
    sta a:$2121
    ldx z:US_OLV
    ldy #16
:   lda f:op_cpal_bin, x
    sta a:$2122
    lda f:op_cpal_bin + 1, x
    sta a:$2122
    inx
    inx
    dey
    bne :-
    lda z:US_OS
    sta a:$210F
    stz a:$210F                         ; BG2HOFS = s: s px left...
    lda #(FGIN_LINE_PERIOD - 1)
    sec
    sbc z:US_OS
    sta a:$2110
    stz a:$2110                         ; ...and s down
    bra @n_done
@n_dark:
    .a8
    .i16
    lda #OP_TM_EMB
    sta a:$212C                         ; TM: the emblem alone
    lda #$03
    sta a:$2105                         ; BGMODE 3, the film's
    ldx #0
    jsr fv2_show
    stz z:US_OLIVE                      ; OAM is right and stays
@n_done:
    .a8
    .i16
    stz z:US_ONMI
@n_film:
    .a8
    .i16
    jsr mfv2_nmi
    rtl

; --- the power-on check: is there an opening to play? --------------------------------
; CONTRACT ready_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      C = 0: the chip, a film for this console and the track are there,
;             the processor can play it, the track cued. C = 1: not; nothing
;             plays, nothing is cued
;   clobbers: A, X, Y, N, Z, C
;   assumes:  the boot block (it blocks on the chip's seek and load, bounded)
;   tail:     rtl
ready_far:
    .a16
    .i16
    jsr msu1_init
    lda z:ES_MSU_ON
    beq @no
    ; ---- the first consoles' processor (S-CPU version 1) has no film: a general
    ; DMA that ends as HDMA starts can stop it (SNES Development Manual, Book I,
    ; 25.1), and the film's transfers run beside the letterbox's HDMA on every
    ; line. Version 2 repaired it. RDNMI's low four bits are the version.
    ; REG-LINT: ok — the NMI is masked in the boot block: no flag is lost here
    lda a:$4210
    and #$000F
    cmp #OP_CPU_MIN
    bcc @no
    jsr mfv2_probe
    bcs @no
    lda #OP_TRACK
    jsr msu1_cue
    bcs @no
    rtl
@no:
    .a16
    .i16
    sec
    rtl

.include "arrival.inc"
op_tl_bin:
    .incbin "fgt/fgt_open_tl.bin"
op_pose_bin:
    .incbin "fgt/fgt_open_pose.bin"
op_cpal_bin:
    .incbin "fgt/fgt_open_cpal.bin"
op_obj_bin:
    .incbin "fgt/fgt_open_obj.bin"
OP_OBJ_BYTES = * - op_obj_bin

; --- the near side (bank $80) ----------------------------------------------------------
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
fgtt_clear_l:
    .a16
    .i16
    lda #::FGTT_PRIO
    sta z:::FGTT_ATTR
    jsr ::fgtt_clear
    rtl
; live_l: the title is the running scene from the next VBlank on, and the screen
; never goes dark (scenes/title.asm live_far). No band IRQ is armed any more;
; every HDMA shadow is the title's from here.
live_l:
    .a16
    .i16
    ldx #(ES_SM_HDMA_SIZE - 2)          ; (the shadow alone: scene_mgr's own clear
    lda #0                              ; zeroes the channels too, and the beam's
:   sta f:ES_SM_HDMA_LONG, x            ; last frame is still to be drawn)
    dex
    dex
    bpl :-
    sep #$20
    .a8
    stz z:ES_SM_NMI + 2
    rep #$20
    .a16
    jsl ::title::live_far
    lda #::FGT_SCENE_TITLE              ; scene, and next: no transition on
    sta z:ES_SM_CTL
    rtl
to_title_l:
    .a16
    .i16
    sep #$20
    .a8
    SM_SWITCH "OPENING", "TITLE"
    rep #$20
    .a16
    rtl
.endscope
