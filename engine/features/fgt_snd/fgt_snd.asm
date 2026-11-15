; =============================================================================
; fgt_snd.asm — SUPERFORGE GT: the race's sound
; =============================================================================
; Scene-scoped (included inside the race scope, after fgt_race.asm). Reads the
; frame's events (US_EV), the rev step (US_REV) and the player's car; talks to
; the audio driver through TAD's queue calls only.
;
; The engine is ONE voice: a sound effect that is a single sustained note on
; the car's looped engine sample (tools/fgt/engine_voices.py — five families,
; each stock / turbo / exhaust / both). fgsn_arm picks it from the player's car
; and its parts; fgsn_tick works out the pitch it should sound at this frame
; (US_ENG_WANT) from the rev step through the car's own curve, plus a small
; table-driven flourish when the throttle is let go; the main loop's
; fgt_engine_send (main.asm) keeps the effect playing and sends the pitch with
; the forked driver's SET_SFX_PITCH when nothing else wants the frame's IO slot.
; TICK: ok — a lift-off flourish counted in frames: an ornament on a sound, not a game rate
SN_LIFT = ES_FGT_SN + 0                 ; frames of the lift-off pattern still to run
SN_GAS  = ES_FGT_SN + 2                 ; the throttle bit last frame (CTL_GAS or 0)
SN_SURF = ES_FGT_SN + 4
SN_COOL = ES_FGT_SN + 6
.assert SN_COOL + 2 - ES_FGT_SN = ES_FGT_SN_SIZE, error, "fgt_snd: the state layout does not fill its DP claim"
.assert FGT_ENG_STEPS = FGT_REV_STEPS, error, "fgt_snd: the engine voices' curves are not FGT_REV_STEPS steps long"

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

; --- fgsn_arm: a quiet scheduler, and the car's engine voice (scene enter) ---
; The voice: the player's model (grid car 0) picks a pitch curve and four
; effects (stock, turbo, exhaust, both); the parts fitted to the car in use
; (its garage record's SVC_PARTS) pick one of the four — any part of the
; TURBO kind, any of the EXHAUST kind (the masks are derived from the
; catalogue at build time). A car whose class comes with a turbo plays its
; turbo voice stock (engine_voices.py `factory_turbo`).
; CONTRACT fgsn_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      nothing owed, every cadence at its start; the engine voice
;             chosen (US_ENG_SFX / CAR / PAT) and asked for (US_ENG_MODE 1)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  the grid and the career are in place (the menu's hand-off)
;   tail:     rts
fgsn_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsn_arm"
    stz z:SN_LIFT
    stz z:SN_GAS
    stz z:SN_SURF
    stz z:SN_COOL
    ; ---- the variant: Y = 1 turbo + 2 exhaust ------------------------------
    lda a:US_SAV + SV_CAR
    and #$00FF
    asl
    sta a:US_ENG_CAR                    ; (scratch: slot * 2)
    asl
    clc
    adc a:US_ENG_CAR
    tax                                 ; X = slot * SVC_REC
    .assert SVC_REC = 6, error, "fgsn_arm: the garage record is not six bytes"
    ldy #0
    lda a:US_SAV + SV_CARS + SVC_PARTS, x
    and #.loword(FGT_ENG_TURBO_PARTS)
    bne @turbo
    lda a:US_SAV + SV_CARS + SVC_PARTS + 1, x
    and #(FGT_ENG_TURBO_PARTS >> 8)
    beq :+
@turbo:
    .a16
    .i16
    iny
:   .a16
    .i16
    lda a:US_SAV + SV_CARS + SVC_PARTS, x
    and #.loword(FGT_ENG_EXHAUST_PARTS)
    bne @exhaust
    lda a:US_SAV + SV_CARS + SVC_PARTS + 1, x
    and #(FGT_ENG_EXHAUST_PARTS >> 8)
    beq :+
@exhaust:
    .a16
    .i16
    iny
    iny
:   .a16
    .i16
    ; ---- the model: its curve (model * 48) and its four effects ------------
    lda a:US_GRID + GR_MODEL            ; car 0: the player
    and #$00FF
    asl
    asl
    sta a:US_ENG_PAT                    ; (scratch: model * 4)
    tya
    clc
    adc a:US_ENG_PAT
    tax
    lda a:fgt_eng_sfx, x
    sep #$20
    .a8
    sta a:US_ENG_SFX
    rep #$20
    .a16
    lda a:US_ENG_PAT                    ; model * 4
    asl
    asl                                 ; * 16
    sta a:US_ENG_CAR
    asl                                 ; * 32
    clc
    adc a:US_ENG_CAR
    sta a:US_ENG_CAR                    ; model * 48 = FGT_ENG_STEPS words
    .assert FGT_ENG_STEPS * 2 = 48, error, "fgsn_arm: the curve offset is model * 48"
    tya                                 ; the pattern: variant * FGT_ENG_LIFT
    .assert FGT_ENG_LIFT = 20, error, "fgsn_arm: the lift pattern offset is variant * 20"
    asl
    asl
    sta a:US_ENG_PAT                    ; * 4
    asl
    asl                                 ; * 16
    clc
    adc a:US_ENG_PAT
    sta a:US_ENG_PAT
    ldx a:US_ENG_CAR
    lda a:fgt_eng_pitch, x              ; idle, until the first tick says otherwise
    sta a:US_ENG_WANT
    stz a:US_ENG_SENT
    sep #$20
    .a8
    lda #$FF
    sta a:US_ENG_CHAN                   ; (no channel yet: the first send goes)
    lda #0
    sta a:US_ENG_KICK
    sta a:US_ENG_WAIT
    sta a:US_ENG_POLL                   ; (the first frame looks at the driver's report)
    lda #1
    sta a:US_ENG_MODE                   ; fgt_engine_send starts it
    rep #$20
    .a16
    rts

; --- fgsn_exit: the voice must not outlive the race -----------------------------
; The flag released it already (fgsn_tick); this is the net under that.
; CONTRACT fgsn_exit
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      US_ENG_MODE 2 if the voice was still asked for
;   clobbers: A, N, Z
;   assumes:  nothing
;   tail:     rts
fgsn_exit:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsn_exit"
    sep #$20
    .a8
    lda a:US_ENG_MODE
    beq :+
    lda #2
    sta a:US_ENG_MODE
:   .a8
    .i16
    rep #$20
    .a16
    rts

; --- fgsn_tick: this frame's cues, engine pitch and surface grain ------------
; WIDTH-RISK: the whole body runs in one A8 window (the driver's calls are
; A8); every exit goes through @out's rep. X stays 16-bit. fgsn_pitch is an
; A16 callee entered and left in A8 (its own balanced rep/sep).
; TICK: ok — a scheduler in frames by design; the engine's pitch is the rev step's, which the race moves on its own clock
; CONTRACT fgsn_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_EV, US_REV, US_SLIP, US_PAUSE, US_PHASE, US_PLACE, car 0
;   out:      at most one effect left in the driver's one-slot queue; a song
;             load begun at the flag; pause / unpause sent to the driver;
;             the engine's pitch for the frame (US_ENG_WANT), its restart
;             asked for after a pause, its release at the flag
;   clobbers: A, X, Y, N, Z, C
;   assumes:  once per frame, after fgtr_tick and before the main loop's
;             fgt_engine_send and Tad_Process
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
    ; ...and keys every voice off: the engine's note, still "playing" on its
    ; channel, is silent until restarted, so the unpause asks for that
    lda z:US_EV + 1
    and #>EV_PAUSE
    beq @nopause
    lda z:US_PAUSE
    beq :+
    lda #TadCommand::PAUSE
    bra @cmd
:   .a8
    .i16
    lda #1
    sta a:US_ENG_KICK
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
    ; engine's channel at once and holds it 0.38 s (fgt_engine_send starts
    ; the engine again when it is over) ------------------------------------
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
    bcc @racing                         ; past the flag the sting has the air:
    lda a:US_ENG_MODE                   ; the engine is released (once)
    cmp #1
    bne @out
    lda #2
    sta a:US_ENG_MODE
    bra @out
@racing:
    .a8
    .i16
    jsr fgsn_pitch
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

; --- fgsn_pitch: the pitch the engine should sound at this frame ---------------
; The car's curve at the rev step (fgt_eng_pitch, VxPITCH, built from the
; car's idle and redline by engine_voices.py), then — for FGT_ENG_LIFT frames
; after the throttle is let go at FGT_ENG_LIFT_REV or more — the variant's
; lift-off pattern: one entry a frame, an offset of the pitch by a power of
; two (a turbo's flutter, an exhaust's dip and crackle; nothing stock). No
; multiply: a shift count and a sign.
; TICK: ok — the lift-off flourish runs one entry a frame: 0.33 s NTSC, 0.40 s PAL, an ornament on a sound
; WIDTH-RISK: entered and left in A8 I16 (fgsn_tick's window); the body is
; one A16 island, closed by the rep/sep pair around it.
; CONTRACT fgsn_pitch
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       US_REV, US_PHASE, the pad (grid) or CAR_CTL (car 0), US_ENG_CAR, US_ENG_PAT
;   out:      US_ENG_WANT
;   clobbers: A, X, Y, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgsn_pitch:
    .a8
    .i16
    FGT_HPROF 0, 8                      ; (the engine-sound profiling build only)
    rep #$20
    .a16
    lda z:US_PHASE                      ; the throttle: on the grid it is the
    bne @ctl                            ; pad's B (fgtr_engine revs a standing
    lda z:ES_INP_CUR                    ; engine with it), racing the car's own
    and #JOY_B
    beq @gas
    lda #CTL_GAS
    bra @gas
@ctl:
    .a16
    .i16
    lda a:CAR_CTL
    and #CTL_GAS
@gas:
    .a16
    .i16
    cmp z:SN_GAS
    sta z:SN_GAS
    bcs @nolift                         ; not let go this frame
    lda z:US_REV
    cmp #FGT_ENG_LIFT_REV
    bcc @nolift
    lda #FGT_ENG_LIFT
    sta z:SN_LIFT
@nolift:
    .a16
    .i16
    lda z:US_REV
    asl
    clc
    adc a:US_ENG_CAR
    tax
    lda a:fgt_eng_pitch, x
    sta a:US_ENG_WANT
    lda z:SN_LIFT
    beq @done
    dec z:SN_LIFT
    eor #$FFFF                          ; entry FGT_ENG_LIFT - frames left
    sec
    adc #FGT_ENG_LIFT
    clc
    adc a:US_ENG_PAT
    tax
    lda a:fgt_eng_lift, x
    and #$00FF
    beq @done
    tay                                 ; bit 7: subtract
    and #$000F
    tax                                 ; the shift
    lda a:US_ENG_WANT
:   .a16
    .i16
    lsr
    dex
    bne :-
    cpy #$0080
    bcc :+
    eor #$FFFF                          ; want - offset = want + ~offset + 1
    sec
    adc a:US_ENG_WANT
    bra @set
:   .a16
    .i16
    clc
    adc a:US_ENG_WANT
@set:
    .a16
    .i16
    sta a:US_ENG_WANT
@done:
    .a16
    .i16
    sep #$20
    .a8
    FGT_HPROF 1, 8
    rts

.include "fgt_engine.inc"               ; GENERATED (tools/fgt/engine_voices.py)
