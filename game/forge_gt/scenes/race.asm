; =============================================================================
; scenes/race.asm — SUPERFORGE GT: the race
; =============================================================================
; Lines 0..FGT_SEAM-1 are the Mode 1 sky band; the Mode 7 floor runs from the
; seam down (docs/fgt/art_bible.md section 1). All addresses come from the
; allocator (engine_state_race.inc inside this scope, engine_state_globals.inc
; from main.asm).
.scope race
    .include "engine_state_race.inc"
    .include "fgt_floor.asm"
    .include "fgt_persp.asm"
    .include "fgt_stream.asm"
    .include "fgt_sky.asm"
    .include "fgt_text_bg.asm"
    .include "fgt_text_pal.asm"
    .include "fgt_race.asm"
    .include "fgt_lines.asm"
    .include "fgt_maxlv.asm"            ; (max modes) the rivals on MAX
    .include "fgt_snd.asm"
    .include "fgt_cars.asm"
    .include "fgt_hud.asm"
    .include "fgt_pause.asm"
    .include "fgt_fx.asm"
    .include "fgt_cones.asm"            ; (new tracks) RUNWAY 27's cones
    .include "fgt_water.asm"            ; (new tracks) the fish-out; the rescue that reseeds

; fgts_arm_l: the streamer's arm for far code (fgt_water.asm, at black).
; In/out A16 I16; fgts_arm's contract.
fgts_arm_l:
    .a16
    .i16
    jsr fgts_arm
    rtl

; --- enter: forced blank, NMI masked ----------------------------------------
enter:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_TRACK_LONG
    rep #$20
    .a16
    and #255
    jsr fgtf_select
    stz z:US_FRAMES
    stz a:US_SHOLD
    stz a:US_SEASE
    lda #FGTS_PACE
    sta a:US_SMAX
    stz z:US_SUB
    stz z:US_PALF
    jsr fgtr_arm                        ; the cars on the grid; origin shadows
    jsr fgsn_arm
    jsr fgtc_arm                        ; slots, car palettes, OBSEL
    jsr fgtf_upload_pal
    jsr fgtf_upload_chr
    lda z:FGT_STREAM_ORG + 0            ; the seed: the streamed window's centre
    lsr
    lsr
    lsr
    and #511
    tax
    lda z:FGT_STREAM_ORG + 2
    lsr
    lsr
    lsr
    and #511
    tay
    jsr fgtf_upload_seed
    sep #$20
    .a8
    stz a:$211A                         ; M7SEL: wrap, no flip
    lda #7
    sta a:$2105                         ; BGMODE 7 base (HDMA overrides per line)
    lda #1
    sta a:$212C                         ; TM: BG1 base (HDMA overrides per line)
    ; ---- split-band HDMA channels: BGMODE (direct) + TM (indirect) --------
    ldx #(ES_H_BGM_CH * 16)
    lda #ES_H_BGM_DMAP
    sta f:ES_SM_HDMA_LONG+0, x
    lda #ES_H_BGM_BBAD
    sta f:ES_SM_HDMA_LONG+1, x
    lda #^sb_bgmode_tab
    sta f:ES_SM_HDMA_LONG+4, x
    rep #$20
    .a16
    lda #.loword(sb_bgmode_tab)
    sta f:ES_SM_HDMA_LONG+2, x
    sep #$20
    .a8
    ldx #(ES_H_TMI_CH * 16)
    lda #ES_H_TMI_DMAP
    sta f:ES_SM_HDMA_LONG+0, x
    lda #ES_H_TMI_BBAD
    sta f:ES_SM_HDMA_LONG+1, x
    lda #^sb_tm_tab
    sta f:ES_SM_HDMA_LONG+4, x
    sta f:ES_SM_HDMA_LONG+7, x          ; DASB: indirect data bank
    rep #$20
    .a16
    lda #.loword(sb_tm_tab)
    sta f:ES_SM_HDMA_LONG+2, x
    jsr fgtp_arm
    jsr fgtr_camera                     ; (fgtp_arm cleared the wanted pose:
    lda z:FGT_POSE_WANT                 ; ask again, or the race fades in
    sta z:FGT_POSE_HAVE                 ; facing north whatever the grid faces)
    jsr fgtp_set_pose
    jsr fgts_arm
    jsr fgtk_arm
    lda z:US_CAM_H
    jsr fgtk_scroll
    ; ---- the HUD text layer (BG3) ------------------------------------------
    jsr fgtb_arm
    jsr fgtp_load
    jsr fgth_arm
    jsr fgtx_arm
    ; ---- the picture the fade-in will show: the scene does not tick until
    ; the fade is over, so draw the grid NOW — every car's frame into its
    ; slot, the HUD's patches, the sprites, and the whole text surface — while
    ; the screen is blank and the uploads can be done directly ----------------
    ldx #8                              ; a HUD patch, six cars, one spare
@prime:
    .a16
    .i16
    phx
    jsr fgth_tick
    jsr fgth_stage
    jsr fgtc_tick
    sep #$20
    .a8
    jsr fgtc_nmi
    rep #$20
    .a16
    plx
    dex
    bne @prime
    jsr fgth_tick
    sep #$20
    .a8
    .repeat 4                           ; eight rows a call: all 32
        jsr ::fgtt_nmi
    .endrepeat
    rep #$20
    .a16
    sep #$20
    .a8
    lda #((1 << ES_H_BGM_CH) | (1 << ES_H_TMI_CH) | (1 << ES_H_FGT_M7AB_CH) | (1 << ES_H_FGT_M7CD_CH) | (1 << ES_H_FGT_GR_CH) | (1 << ES_H_FGT_GG_CH) | (1 << ES_H_FGT_GB_CH) | (1 << ES_H_FGT_SKY_HOFS_CH))
    sta z:ES_SM_NMI+2                   ; HDMAEN shadow
    ; ---- the track's music: each circuit's own (main.asm fgt_track_song).
    ; The menu's exit loaded it, bank and all, so this is a no-op unless the
    ; scene was entered some other way: RESTART RACE, whose song (the same,
    ; asked for in the fade-out) loads on at the menus' FGT_SONG_SLICE, as in
    ; int23 (at FGT_RACE_SLICE it took 11 frames, not 3, and the restarted
    ; race's music came 8 frames late: audit-1 A1-4). Only a bank's reload
    ; run on over the grid takes the slice its frames can afford ---------------
    rep #$20
    .a16
    lda f:US_TRACK_LONG
    and #255                            ; (a byte: its neighbour is masked off)
    tax
    sep #$20
    .a8
    lda a:::fgt_track_song, x
    jsr ::Tad_LoadSongIfChanged
    jsr ::Tad_IsLoadingCommonAudioData
    bcc :+
    ldx #FGT_RACE_SLICE
    jsr ::Tad_SetTransferSize
:   .a8
    .i16
    jsr ::fade_start_in
    rep #$20
    .a16
    rts

exit:
    .a16
    .i16
    jsr ::oam_park_all                  ; no sprite of the race outlives it
    jsr fgsn_exit                       ; ...nor its engine voice
    jsl fgpm_exit_far                   ; ...nor the pause panel's colours
    sep #$20                            ; the flag shrank the loader's slice
    .a8                                 ; for the sting (fgt_snd.asm): the
    ldx #FGT_SONG_SLICE                 ; menu's songs load in fade frames,
    jsr ::Tad_SetTransferSize           ; at the full one
    rep #$20
    .a16
    rts

tick:
    .a16
    .i16
    FGT_PROF 0
    inc z:US_FRAMES
    stz z:US_EV
    stz z:US_SUB
    ; ---- a race tick is 1/60 s on either console: a PAL machine shows 50
    ; frames a second, so every fifth frame runs TWO ticks. Its frame is a
    ; fifth longer than an NTSC one, which is what pays for the second — most
    ; of it: the first of the two is told that another follows
    ; (FGT_SUB_FIRST), and leaves what only the picture needs (the running
    ; order, the rev counter, the camera's pose) to the second. Every car is
    ; stepped, bumped and judged in both. ------------------------------------
    lda z:ES_RGN_PAL
    beq @one
    inc z:US_PALF
    lda z:US_PALF
    cmp #5
    bcc @one
    stz z:US_PALF
    lda #FGT_SUB_FIRST
    sta z:US_SUB
    jsr fgtr_tick
    lda #FGT_SUB_CATCH
    sta z:US_SUB
@one:
    .a16
    .i16
    jsr fgtr_tick
    jsr fgsn_tick
    FGT_PROF 1
    ; ---- a rescue moved the player's car, and with it the camera, by up to
    ; hundreds of texels: the streamer's first fetch after a jump is its
    ; dearest (52 scanlines, measured) and the cars' redraw is dear for the
    ; same two frames (83, then 75), and together on the frame of the rescue
    ; they came within ten lines of a dropped frame (audit-2 N2). The map
    ; waits FGT_STREAM_HOLD frames, until the cars have settled: the picture
    ; is behind the camera for a while after a rescue either way.
    ; ...and when it starts again it stages ONE row and one column a frame
    ; for FGT_STREAM_EASE frames instead of two: in a pack the cars' redraw
    ; has not settled two frames on, and the streamer's full first fetch on
    ; top of it was still within three lines of a dropped frame (audit-3 A2).
    ; The wait and the ease are armed only when neither is counting: SELECT
    ; pressed again and again on a car already back on the line used to
    ; re-arm them every time and the map never caught up (audit-4 B5).
    ; And on a frame that ran two race ticks (PAL) an easing streamer stands
    ; aside altogether: on PINE RIDGE that frame, in the pack, was still over
    ; 95 % of a PAL frame with the streamer at half pace (audit-4 B4).
    lda z:US_EV
    and #EV_RESCUE
    beq :+
    lda a:US_SHOLD
    ora a:US_SEASE
    bne :+
    lda #FGT_STREAM_HOLD
    sta a:US_SHOLD
    lda #FGT_STREAM_EASE
    sta a:US_SEASE
:   .a16
    .i16
    lda a:US_SHOLD
    beq :+
    dec a
    sta a:US_SHOLD
    bra @streamed
:   .a16
    .i16
    ldx #FGTS_PACE
    lda a:US_SEASE
    beq @pace
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne @streamed                       ; (easing, and a two-tick frame: next frame)
    lda a:US_SEASE
    dec a
    sta a:US_SEASE
    ldx #1
    bra @paced
    ; ...and on any frame that ran two race ticks (PAL, one in five) the
    ; streamer is asked for FGTS_ONE: nothing while the window is under two
    ; tiles behind, a slice an axis at two, the full pace past two. Those
    ; frames are the dearest the race has, and under camera d a 1 + 1 fetch
    ; (28 lines) took WORLD GP 1's pack, on a 181-line two-tick frame, to
    ; 307 of 312. The other frames' 2 + 2 catch up; the window reaches 25
    ; texels past the farthest one shown, so a lag of two tiles shows
    ; nothing stale (measured: HANDOFF §3 "camera d")
    ;
    ; ...and the same on a frame whose race tick ended LATE: the beam already
    ; on line FGT_STREAM_LATE or below of the picture it must finish before
    ; (the next NMI is line 225 on either console). The cars, the HUD and
    ; the effects still to come take up to ~120 lines, a full 2 + 2 fetch up
    ; to 47 more. Under camera d NTSC's launch frame (a 100-line race tick)
    ; met a row and a column there: 257 of 262 on STREET CUP 2.
@pace:
    .a16
    .i16
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne @late
    sep #$20
    .a8
    lda a:$2137                         ; SLHV: latch the H/V counters
    lda a:$213F                         ; STAT78: reset the read flip-flops
    lda a:$213D                         ; OPVCT low
    xba
    lda a:$213D                         ; OPVCT high (bit 0 is line bit 8)
    and #1
    xba
    rep #$20
    .a16
    cmp #FGT_STREAM_LATE
    bcc @paced                          ; early in the picture: the full pace
    cmp #225
    bcs @paced                          ; (still in VBlank: early)
@late:
    .a16
    .i16
    ldx #FGTS_ONE
@paced:
    .a16
    .i16
    ; ...but in the finish orbit's hold (int21) the streamer may stage up to
    ; FGTS_SLOTS (three) slices an axis on every frame, two-tick ones too:
    ; there the window's centre swings round the car as the camera turns, on
    ; top of the run home — two tiles a frame on one axis with every frame
    ; two ticks (frame_scan --two-ticks-home), the race's whole pace — and
    ; FGTS_ONE's two tiles of lag, or even the race's two slices, left the
    ; window behind at the view's far corner. The hold's frames have the
    ; time (HANDOFF §3 "orbit", "int21")
    lda a:CAR_PLACE
    beq @pace_set
    ldx #FGTS_SLOTS
@pace_set:
    .a16
    .i16
    stx a:US_SMAX
    jsr fgts_tick
@streamed:
    .a16
    .i16
    FGT_PROF 2
    jsr fgth_stage                      ; a HUD patch takes this frame's upload
    jsr fgtc_tick
    FGT_PROF 3
    lda z:US_CAM_H
    jsr fgtk_scroll
    jsr fgth_tick
    FGT_PROF 4
    ; (the particles hold still for the few frames the map is catching up
    ; with a rescue: those frames are the dearest the game has)
    lda a:US_SHOLD
    ora a:US_SEASE
    bne :+
    jsr fgtx_tick
:   .a16
    .i16
    FGT_PROF 5
    ; ---- the pause menu chose to leave (fgt_pause.asm, which has already
    ; dropped the attempt and named the song to come): EXIT TO MENU is the
    ; race -> menu edge, to EVENTS; RESTART RACE is this scene again, its
    ; exit and enter run by the fade's switch — sm_request refuses the scene
    ; that is running, so the request is the phase machine's own two bytes,
    ; exactly as it would write them (next scene, phase 1: fade out) ---------
    lda a:US_PMACT
    beq @stay
    cmp #FGPM_EXIT
    sep #$20
    .a8
    beq @to_menu                        ; (one SM_SWITCH an edge a scope: the
                                        ; macro's .defined reads a second as
                                        ; this scope's own, undefined, symbol)
    lda #::FGT_SCENE_RACE
    sta z:ES_SM_CTL + 1                 ; next: the race again
    lda #1
    sta z:ES_SM_CTL + 2                 ; phase: fade out
    jsr ::fade_start_out
    rep #$20
    .a16
    rts
@stay:
    .a16
    .i16
    ; ---- the race is over and its result shown: back to the front end ------
    lda z:US_PHASE
    cmp #3
    bne @on
    sep #$20
    .a8
    lda z:US_PLACE
    sta f:US_RES_PLACE_LONG
    lda #FGT_PAGE_RESULTS
    sta f:US_PAGE_LONG
    rep #$20
    .a16
    lda z:US_CLOCK + 0
    sta f:US_RES_TIME_LONG + 0
    lda z:US_CLOCK + 2
    sta f:US_RES_TIME_LONG + 2
    lda z:US_CLOCK + 4
    sta f:US_RES_TIME_LONG + 4
    sep #$20
    .a8
@to_menu:
    .a8
    .i16
    SM_SWITCH "RACE", "MENU"
    rep #$20
    .a16
    lda #4
    sta z:US_PHASE                      ; asked once
@on:
    .a16
    .i16
    rts
.endscope
