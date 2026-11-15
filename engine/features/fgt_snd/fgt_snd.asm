; =============================================================================
; fgt_snd.asm — SUPERFORGE GT: the race's sound
; =============================================================================
; Scene-scoped (included inside the race scope, after fgt_race.asm). Reads the
; frame's events (US_EV), the rev step (US_REV) and the player's car; talks to
; the audio driver through TAD's queue calls only.
SN_ENG  = ES_FGT_SN + 0
SN_DUE  = ES_FGT_SN + 2
SN_SURF = ES_FGT_SN + 4
SN_COOL = ES_FGT_SN + 6
.assert SN_COOL + 2 - ES_FGT_SN = ES_FGT_SN_SIZE, error, "fgt_snd: the state layout does not fill its DP claim"
.assert SFX::engine_00 + FGT_REV_STEPS - 1 = SFX::engine_23, error, "fgt_snd: the engine ladder is not FGT_REV_STEPS consecutive effects"

; TICK: ok — compared after ES_RGN_PAL is added to the count: six NTSC frames or five PAL ones, a tenth of a second on both
FGSN_ENGINE_EVERY  = 6                  ; frames between engine grains (99.8 ms)
; TICK: ok — 167 ms on NTSC, 200 ms on PAL; the grain it repeats is 190 to 200 ms long, so neither leaves a gap
FGSN_SURFACE_EVERY = 10                 ; frames between surface grains
; TICK: ok — a debounce between two impact sounds, not a rate
FGSN_IMPACT_GAP    = 20                 ; frames between two impact sounds
FGSN_SQUEAL_SLIP   = FGT_SLIP_HOLD + 180 ; heading units of slip that squeal: a
                                        ; degree past what a held d-pad gives —
                                        ; a slide, not a car leaning on its tyres
FGSN_MOVING        = 1 << 8             ; a texel a frame: slower is silent
FGSN_QUEUE_FREE    = 255                ; Tad_sfxQueue_sfx when nothing is queued

; FGSN_CUE bit, effect: queue one cue if its event bit is set. In/out A8 I16.
.macro FGSN_CUE bit, effect
    lda z:US_EV
    and #(bit)
    beq :+
    lda #(effect)
    jsr ::Tad_QueueSoundEffect
:
.endmacro

; --- fgsn_arm: a quiet scheduler (scene enter) -------------------------------
; CONTRACT fgsn_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      nothing owed, every cadence at its start
;   clobbers: N, Z
;   assumes:  nothing
;   tail:     rts
fgsn_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsn_arm"
    stz z:SN_ENG
    stz z:SN_DUE
    stz z:SN_SURF
    stz z:SN_COOL
    rts

; --- fgsn_tick: this frame's cues, engine grain and surface grain -----------
; WIDTH-RISK: the whole body runs in one A8 window (the driver's calls are
; A8); every exit goes through @out's rep. X stays 16-bit.
; TICK: ok — a scheduler in frames by design; the one cadence that is heard as a pitch-rate (the engine grain) is region-corrected inside
; CONTRACT fgsn_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_EV, US_REV, US_SLIP, US_PAUSE, US_PHASE, US_PLACE, car 0
;   out:      at most one effect left in the driver's one-slot queue; a song
;             load begun at the flag; pause / unpause sent to the driver
;   clobbers: A, X, N, Z, C
;   assumes:  once per frame, after fgtr_tick and before the main loop's
;             Tad_Process
;   tail:     rts
fgsn_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsn_tick"
    lda z:SN_COOL
    beq :+
    dec z:SN_COOL
:   .a16
    .i16
    inc z:SN_ENG
    lda z:SN_SURF
    cmp #FGSN_SURFACE_EVERY
    bcs :+
    inc z:SN_SURF
:   .a16
    .i16
    sep #$20
    .a8
    ; ---- cues: the driver keeps the lowest id of whatever is queued --------
    FGSN_CUE EV_GO, SFX::count_go
    FGSN_CUE EV_FINAL, SFX::final_lap
    FGSN_CUE EV_LAP, SFX::lap_chime
    FGSN_CUE EV_COUNT, SFX::count_beep
    lda z:US_EV
    and #(EV_WALL | EV_CONTACT)
    beq @noimpact
    ldx z:SN_COOL
    bne @noimpact
    and #EV_WALL
    beq :+
    lda #SFX::wall_hit
    bra @impact
:   .a8
    .i16
    lda #SFX::car_contact
@impact:
    .a8
    .i16
    jsr ::Tad_QueueSoundEffect
    ldx #FGSN_IMPACT_GAP
    stx z:SN_COOL
@noimpact:
    .a8
    .i16
    FGSN_CUE EV_SHIFT, SFX::gear_shift
    ; ---- the flag: a sting for the podium, another for the rest -----------
    lda z:US_EV
    and #EV_FINISH
    beq @nofinish
    lda z:US_PLACE
    cmp #4
    bcs :+
    lda #Song::win
    bra @sting
:   .a8
    .i16
    lda #Song::lose
@sting:
    .a8
    .i16
    inc a                               ; the race song fades out first: the
    sta f:US_SONG_NEXT_LONG             ; game's music tick loads the sting
    ldx #FGT_STING_SLICE                ; ...a slice a frame the running race
    jsr ::Tad_SetTransferSize           ; can afford (race exit restores the
                                        ; menu's FGT_SONG_SLICE: audit-7 A7-1)
@nofinish:
    .a8
    .i16
    ; ---- pause: the driver holds everything it is playing ------------------
    lda z:US_EV + 1
    and #>EV_PAUSE
    beq @nopause
    lda z:US_PAUSE
    beq :+
    lda #TadCommand::PAUSE
    bra @cmd
:   .a8
    .i16
    lda #TadCommand::UNPAUSE
@cmd:
    .a8
    .i16
    jsr ::Tad_QueueCommandOverride
@nopause:
    .a8
    .i16
    ; ---- a rocket start: the tyres spin up (its first tick, the one after
    ; the green — the green's own frame has the start's cue). rocket_squeal,
    ; not the low-priority tyre_squeal: that one waited for count_go to end
    ; and sounded after the boost (round-4 audit-1 A1-2); this one takes the
    ; engine's channel at once and holds it 0.38 s ------------------------
    lda z:US_EV + 1
    and #>EV_BOOST
    beq :+
    lda #SFX::rocket_squeal
    jsr ::Tad_QueueSoundEffect
:   .a8
    .i16
    lda z:US_PAUSE
    bne @out
    lda z:US_PHASE
    cmp #2
    bcs @out                            ; past the flag the sting has the air
    ; ---- the engine: one grain every sixth frame, if the slot is free ------
    lda z:SN_ENG                        ; six NTSC frames or five PAL ones:
    clc                                 ; a tenth of a second either way
    adc z:ES_RGN_PAL
    cmp #FGSN_ENGINE_EVERY
    bcc :+
    stz z:SN_ENG
    lda #1
    sta z:SN_DUE
:   .a8
    .i16
    lda z:SN_DUE
    beq @surface
    lda z:::Tad_sfxQueue_sfx
    cmp #FGSN_QUEUE_FREE
    bne @out                            ; taken: the engine stays owed
    lda z:US_REV
    clc
    adc #SFX::engine_00
    jsr ::Tad_QueueSoundEffect
    stz z:SN_DUE
    bra @out
@surface:
    .a8
    .i16
    ; ---- one surface loop at a time, every tenth frame ---------------------
    lda z:SN_SURF
    cmp #FGSN_SURFACE_EVERY
    bcc @out
    lda z:::Tad_sfxQueue_sfx
    cmp #FGSN_QUEUE_FREE
    bne @out
    ldx a:CAR_SPD
    cpx #FGSN_MOVING
    bcc @out
    ldx z:US_SLIP
    cpx #FGSN_SQUEAL_SLIP
    bcc :+
    lda #SFX::tyre_squeal
    bra @grain
:   .a8
    .i16
    lda a:CAR_SURF
    cmp #SURF_KERB
    bne :+
    lda #SFX::kerb_rumble
    bra @grain
:   .a8
    .i16
    cmp #SURF_GRASS
    bcc @out
    lda #SFX::offroad_rumble
@grain:
    .a8
    .i16
    jsr ::Tad_QueueSoundEffect
    stz z:SN_SURF
@out:
    .a8
    .i16
    rep #$20
    .a16
    rts
