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
;
; The RIVALS: fgsn_rival finds the rivals near the player (the larger of
; |dx| and |dy| under FGSN_RIV_FAR texels) and says what the other effect
; channel should play — the nearest one's engine family (rival_<family>), or,
; with two or more near, rival_pack (two engines at once) — at what pitch (the
; nearest rival's own curve at the rev step its speed gives, the player's
; automatic box's map, and a doppler turn of 54 cents either way) and how loud
; (louder the nearer, quieter than the player's engine). main.asm
; fgt_rival_send plays it, after the engine, with what IO is left.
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
    ; ---- the model: its curve, its four effects and their lift patterns ---
    sty a:US_ENG_PAT                    ; (scratch: the variant)
    lda a:US_GRID + GR_MODEL            ; car 0: the player
    and #$00FF
    asl
    tax
    lda a:fgt_eng_curve, x              ; model * FGT_ENG_STEPS words
    sta a:US_ENG_CAR
    txa
    asl                                 ; model * 4
    clc
    adc a:US_ENG_PAT
    tax                                 ; model * 4 + variant
    lda a:fgt_eng_patv, x               ; the lift pattern of the VOICE this car
    and #$00FF                          ; and its parts play: a factory turbo
    sta a:US_ENG_PAT                    ; flutters stock (audit-1 A1-4)
    lda a:fgt_eng_sfx, x
    sep #$20
    .a8
    sta a:US_ENG_SFX
    rep #$20
    .a16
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
    sta a:US_RIV_MODE                   ; ...and the rivals' voice, when one is near
    lda #0
    sta a:US_ENG_HOLD
    sta a:US_RIV_VOL
    sta a:US_RIV_VSENT
    sta a:US_RIV_ON
    sta a:US_RIV_KICK
    sta a:US_RIV_WAIT
    sta a:US_RIV_NEAR
    sta a:US_RIV_DOP
    sta a:US_RIV_DCAR
    sta a:US_RIV_HOLD
    sta a:US_RIV_ALT
    lda #FGT_RIV_PACK
    sta a:US_RIV_SFX
    rep #$20
    .a16
    stz a:US_RIV_PSENT
    rts

; --- fgsn_exit: the voice must not outlive the race -----------------------------
; The flag released it already (fgsn_tick); this is the net under that.
; CONTRACT fgsn_exit
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      US_ENG_MODE / US_RIV_MODE 2 if a voice was still asked for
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
    lda a:US_RIV_MODE
    beq :+
    lda #2
    sta a:US_RIV_MODE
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
;             asked for after a pause, its release at the flag; the rivals'
;             voice (fgsn_rival: US_RIV_*) likewise; US_ENG_HOLD on a frame
;             that ran two race ticks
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
    lda #1                              ; ...on int24's linear fade, not the
    sta f:US_MSTING_LONG                ; transitions' curve (main.asm)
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
    sta a:US_RIV_KICK
    lda #TadCommand::UNPAUSE
@cmd:
    .a8
    .i16
    jsr ::Tad_QueueCommandOverride
@nopause:
    .a8
    .i16
    jsr fgsn_menu                       ; the pause menu's sounds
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
    lda a:US_ENG_MODE                   ; the engine is released (once)...
    cmp #1
    bne :+
    lda #2
    sta a:US_ENG_MODE
:   .a8
    .i16
    lda a:US_RIV_MODE                   ; ...and the rivals' voice
    cmp #1
    bne @out
    lda #2
    sta a:US_RIV_MODE
    bra @out
@racing:
    .a8
    .i16
    ; a frame that ran two race ticks (PAL, every fifth) is the dearest the
    ; game has: on it the engine's pitch, the rivals and their sends wait a
    ; frame (audit-1 A1-1: the engine had pushed PINE RIDGE's merge to 296 of
    ; 312 lines). The surface grain below still runs (its cadence is counted
    ; in frames, and it costs a compare).
    lda z:US_SUB
    and #FGT_SUB_CATCH
    beq :+
    lda #1
    sta a:US_ENG_HOLD                   ; (fgt_engine_send clears it)
    bra @surface
:   .a8
    .i16
    jsr fgsn_pitch
    lda z:US_PHASE                      ; the rivals: once the race is on
    beq @surface
    jsr fgsn_rival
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
    cpx a:US_PHYS + PF_SQUEAL           ; (FGSN_SQUEAL_SLIP on tarmac; new tracks:
                                        ; the road's own — never, on ice)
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

; --- fgsn_menu: the pause menu's sounds (fgt_hud/fgt_pause.asm) ----------------
; The pause keys every voice off AND stops the driver playing effects, so a
; menu sound would wait in the queue until the unpause. The menu's first sound
; therefore asks the driver, one command a frame, to STOP_SOUND_EFFECTS (the
; race's: the engine's held note, the rivals', any cue cut off by the pause —
; nothing is left to come back on its own) and then PAUSE_MUSIC_PLAY_SFX (the
; music still held, effects playing). From then until the menu is left the
; engine and the rivals' voice send nothing (US_ENG_HOLD each frame), or the
; engine's restart logic would start its note again under the menu; the
; unpause's EV_PAUSE restarts both as it always has (US_ENG_KICK /
; US_RIV_KICK). A pause left without a sound sends neither command: START,
; START is the driver's PAUSE / UNPAUSE alone, as before the menu.
; The menu's sound takes the queue from any race cue still waiting in it (a
; cue has a lower id, which Tad_QueueSoundEffect would keep: tad-audio.inc
; makes the queue's two bytes public for exactly this).
; WIDTH-RISK: entered and left A8 I16 (fgsn_tick's window). US_PMSFX /
; US_PMSND are words whose high byte is always nought (fgt_pause.asm writes
; them whole, with values under 256): here only their low bytes are touched.
; pha / pla are both A8 (a byte each).
; CONTRACT fgsn_menu
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       US_PAUSE, US_PMSFX, US_PMSND
;   out:      the menu's sound queued (US_PMSFX nought again); while paused,
;             the next command of the sequence queued if the queue is free
;             (US_PMSND stepped), and US_ENG_HOLD set once it has begun
;   clobbers: A, X, Y, N, Z, C
;   assumes:  after the pause's own command (fgsn_tick) in the same frame
;   tail:     rts
fgsn_menu:
    .a8
    .i16
    lda a:US_PMSFX
    beq @seq
    dec a
    pha
    lda #0
    sta a:US_PMSFX
    lda #FGSN_QUEUE_FREE
    sta z:::Tad_sfxQueue_sfx
    pla
    jsr ::Tad_QueueSoundEffect
    lda a:US_PMSND
    bne @seq
    inc a:US_PMSND                      ; the first sound: the sequence begins
@seq:
    .a8
    .i16
    lda z:US_PAUSE
    beq @off                            ; (A on RESUME: the unpause plays it)
    lda a:US_PMSND
    beq @out
    cmp #3
    bcs @hold
    ldx #0
    ldy #0
    cmp #1
    bne :+
    lda #TadCommand::STOP_SOUND_EFFECTS
    bra @cmd
:   .a8
    .i16
    lda #TadCommand::PAUSE_MUSIC_PLAY_SFX
@cmd:
    .a8
    .i16
    jsr ::Tad_QueueCommand
    bcc @hold                           ; the queue is busy: again next frame
    inc a:US_PMSND
@hold:
    .a8
    .i16
    lda #1
    sta a:US_ENG_HOLD                   ; (fgt_engine_send clears it)
@out:
    .a8
    .i16
    rts
@off:
    .a8
    .i16
    lda #0
    sta a:US_PMSND                      ; (resumed: the unpause has the driver)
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

; --- fgsn_rival: the rivals the player can hear --------------------------------
; Who is near: every rival whose distance from the player — the larger of |dx|
; and |dy| in world texels, a square around the car, no multiply — is under
; FGSN_RIV_FAR. The nearest of them gives the voice its pitch and loudness:
;   * the effect: one rival near, its model's family loop (fgt_riv_sfx); two
;     or more, rival_pack (two engines at once). A change waits until the new
;     count has held FGSN_RIV_SWITCH frames, unless the voice is silent;
;   * the volume: (FGSN_RIV_FAR - d) * 3 / 4, at most the effect's own loudest
;     (fgsn_riv_vmax) — full at FGSN_RIV_FAR - 4 / 3 of it texels and nearer
;     (90 .. 120), silent at
;     FGSN_RIV_FAR (2026-12 the owner's playtest: at / 2, at most 56, to 160
;     texels, the rival was 8-12 dB under the engine and silent for cars in
;     plain view up the screen);
;   * the pitch: the nearest rival's OWN curve (fgt_eng_curve, fgt_eng_pitch)
;     at the rev step its speed gives through a generic automatic box
;     (speed in 64ths of its top speed, then fgtr_rev_tab: only the player's
;     car keeps its own gear table at run time), four steps lower off the
;     throttle;
;   * the doppler: when the nearest rival's distance has fallen by
;     FGSN_RIV_DOP texels since the last turn it is closing (the pitch up by
;     1/32, 54 cents), when it has grown by as much it is going away (down
;     54 cents): passing the player it drops 108 cents.
; Nothing near: the volume wanted is 0 (fgt_rival_send fades it out and gives
; the channel back). The work is split over two frames — even frames who is
; near (the effect, the volume, the nearest car), odd frames that car's pitch
; and doppler — so no frame pays for both (each half ~60 % of the whole); the
; voice is updated 30 times a second (25 PAL).
; WIDTH-RISK: entered and left A8 I16 (fgsn_tick's window); the body is A16
; with two A8 windows (the u8 state), each closed before A16 code runs.
; TICK: ok — a hysteresis counted in frames: how long a new count of the field must hold, not a rate anything is heard at
FGSN_RIV_SWITCH = 30                    ; even frames (fgsn_rival's near half) a new count must hold: ~1 s
FGSN_RIV_FAR    = 256                   ; texels: a rival further than this is not heard
                                        ; (a car about a third of the way up the floor)
; its loudest, by effect (the channel volume; the player's engine plays at
; 110 .. 132): each measured on the S-DSP about 3 dB under the player's
; engine alongside, never above (tests/test_forge_gt_engine_audio.py, the
; audibility test). The V8's loop is the loudest, the pack the quietest.
FGSN_RIV_V_FOUR  = 90
FGSN_RIV_V_V8    = 67
FGSN_RIV_V_FLAT  = 77
FGSN_RIV_V_SIX   = 74
FGSN_RIV_V_PROTO = 87
FGSN_RIV_V_PACK  = 102
FGSN_RIV_VMAX   = 102                   ; the largest of them
FGSN_RIV_DOP    = 3                     ; texels the distance must move to turn the doppler
FGSN_RIV_DOPSH  = 5                     ; the doppler's turn: pitch >> 5, 1/32 (54 cents)
.assert FGSN_RIV_FAR - (FGSN_RIV_VMAX * 4 + 2) / 3 > FGT_CAR_RADIUS * 2, error, "fgsn_rival: full volume must start further out than two cars touching"
.assert FGSN_RIV_FAR <= 256, error, "fgsn_rival: (FAR - d) * 3 / 4 must fit a byte"
.assert FGSN_RIV_VMAX >= FGSN_RIV_V_FOUR && FGSN_RIV_VMAX >= FGSN_RIV_V_V8 && FGSN_RIV_VMAX >= FGSN_RIV_V_FLAT && FGSN_RIV_VMAX >= FGSN_RIV_V_SIX && FGSN_RIV_VMAX >= FGSN_RIV_V_PROTO && FGSN_RIV_VMAX >= FGSN_RIV_V_PACK, error, "fgsn_rival: FGSN_RIV_VMAX is the largest loudest"
.assert FGSN_RIV_VMAX < 110, error, "fgsn_rival: a rival's channel volume stays under the player's quietest engine (110)"
; CONTRACT fgsn_rival
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       CAR_X / CAR_Y / CAR_SPD / CAR_VMAX / CAR_MODEL / CAR_CTL of the six cars
;   out:      US_RIV_VOL, US_RIV_SFX, US_RIV_WANT, US_RIV_NEAR, US_RIV_DOP, US_RIV_DREF
;   clobbers: A, X, Y, N, Z, C
;   assumes:  racing (phase 1), after fgtr_tick moved the cars
;   tail:     rts
fgsn_rival:
    .a8
    .i16
    FGT_HPROF 6, 8                      ; (the engine-sound profiling build only)
    lda z:US_FRAMES                     ; the work in two halves, a frame each:
    lsr                                 ; even, who is near (the five rivals),
    bcc @near                           ; odd, the nearest one's pitch
    rep #$20
    .a16
    lda a:US_RIV_NEAR
    and #$00FF
    beq :+
    tay
    jmp @pitch
:   .a16
    .i16
    sep #$20
    .a8
    FGT_HPROF 7, 8
    rts
@near:
    .a8
    .i16
    rep #$20
    .a16
    lda #FGSN_RIV_FAR
    sta a:US_RIV_D                      ; the nearest so far: none in hearing
    stz a:US_RIV_N                      ; how many are
    ldy #0                              ; who (car * 2; 0: none)
    ldx #2
@car:
    .a16
    .i16
    lda a:CAR_X, x
    sec
    sbc a:CAR_X
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGSN_RIV_FAR
    bcs @next
    sta a:US_RIV_T                      ; |dx|
    lda a:CAR_Y, x
    sec
    sbc a:CAR_Y
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGSN_RIV_FAR
    bcs @next
    cmp a:US_RIV_T
    bcs :+
    lda a:US_RIV_T                      ; d = the larger of the two
:   .a16
    .i16
    inc a:US_RIV_N
    cmp a:US_RIV_D
    bcs @next
    sta a:US_RIV_D
    txy
@next:
    .a16
    .i16
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcc @car
    tya
    bne @heard
    sep #$20
    .a8
    lda #0                              ; nobody near: silence
    sta a:US_RIV_VOL
    sta a:US_RIV_NEAR
    FGT_HPROF 7, 8
    rts
@heard:
    .a16
    .i16
    ; ---- how loud -------------------------------------------------------------
    lda #FGSN_RIV_FAR                   ; t = FAR - d (1 .. FAR)
    sec
    sbc a:US_RIV_D
    sta a:US_RIV_T                      ; (|dx|'s scratch: spent)
    lsr
    lsr
    eor #$FFFF                          ; t - t / 4: 3/4 of a channel-volume
    sec                                 ; unit a texel
    adc a:US_RIV_T                      ; (at most FAR * 3 / 4: a byte; capped
    sep #$20                            ; by the effect's own loudest at @keep)
    .a8
    sta a:US_RIV_VOL
    ; ---- which effect: the pack, or the nearest one's family -------------------
    lda a:US_RIV_N
    cmp #2
    bcc :+
    lda #FGT_RIV_PACK
    bra @fx
:   .a8
    .i16
    rep #$20
    .a16
    lda a:CAR_MODEL, y
    and #$00FF
    tax
    sep #$20
    .a8
    lda a:fgt_riv_sfx, x
@fx:
    .a8
    .i16
    cmp a:US_RIV_SFX
    beq @same
    pha
    lda a:US_RIV_VSENT                  ; silent: change it at once
    beq @take
    lda a:US_RIV_HOLD
    inc a
    sta a:US_RIV_HOLD
    cmp #FGSN_RIV_SWITCH
    bcs @take
    pla                                 ; (not yet: the count must hold)
    bra @keep
@take:
    .a8
    .i16
    pla
    sta a:US_RIV_SFX
@same:
    .a8
    .i16
    lda #0
    sta a:US_RIV_HOLD
@keep:
    .a8
    .i16
    ; ---- at most the effect's own loudest (the one that plays) -----------------
    rep #$20
    .a16
    lda a:US_RIV_SFX
    and #$00FF
    sec
    sbc #SFX::rival_four
    and #$0007                          ; (a rival id: 0 .. 5)
    tax
    sep #$20
    .a8
    lda a:US_RIV_VOL
    cmp a:fgsn_riv_vmax, x
    bcc :+
    lda a:fgsn_riv_vmax, x
    sta a:US_RIV_VOL
:   .a8
    .i16
    tya
    sta a:US_RIV_NEAR                   ; (the odd frame's car)
    FGT_HPROF 7, 8
    rts
@pitch:
    .a16
    .i16
    ; ---- its pitch: its own curve at the rev step its speed gives -------------
    lda a:CAR_MODEL, y                  ; its curve's offset
    and #$00FF
    asl
    tax
    lda a:fgt_eng_curve, x
    sta a:US_RIV_T
    ; the speed in 64ths of its top speed (the generic map's input; the
    ; player's own divides on the ALU, and the ALU is the race's (fgt_alu), so here six
    ; steps of shift and subtract, ~120 cycles for the one car heard
    lda a:CAR_SPD, y
    bpl :+
    lda #0                              ; (going backwards: idle)
:   .a16
    .i16
    ldx #63
    cmp a:CAR_VMAX, y
    bcs @q                              ; (at or past its top speed)
    stz a:US_RIV_N                      ; (the count is spent: the quotient)
    .repeat 6
        asl                             ; the remainder * 2 (under $8000: no carry)
        cmp a:CAR_VMAX, y
        bcc :+
        sbc a:CAR_VMAX, y               ; (carry stays set: a 1 bit)
:       .a16
        .i16
        rol a:US_RIV_N
    .endrepeat
    ldx a:US_RIV_N
@q:
    .a16
    .i16
    lda a:fgtr_rev_tab, x
    and #$00FF
    tax                                 ; the rev step
    lda a:CAR_CTL, y
    and #CTL_GAS
    bne @onthrottle
    txa                                 ; off the throttle the note sags, as the
    sec                                 ; player's does
    sbc #4
    bcs @step
    lda #0
    bra @step
@onthrottle:
    .a16
    .i16
    txa
@step:
    .a16
    .i16
    asl
    clc
    adc a:US_RIV_T
    tax
    lda a:fgt_eng_pitch, x
    sta a:US_RIV_T                      ; the pitch, before the doppler
    ; ---- the doppler -------------------------------------------------------------
    tya
    sep #$20
    .a8
    cmp a:US_RIV_DCAR
    beq @samecar
    sta a:US_RIV_DCAR                   ; another car: no turn yet
    lda #0
    sta a:US_RIV_DOP
    rep #$20
    .a16
    lda a:US_RIV_D
    sta a:US_RIV_DREF
    bra @dop
@samecar:
    .a8
    .i16
    rep #$20
    .a16
    lda a:US_RIV_D
    clc
    adc #FGSN_RIV_DOP
    cmp a:US_RIV_DREF
    bcs :+
    ldx #1                              ; nearer by FGSN_RIV_DOP: closing
    bra @turn
:   .a16
    .i16
    lda a:US_RIV_D
    sec
    sbc #FGSN_RIV_DOP
    bcc @dop
    cmp a:US_RIV_DREF
    bcc @dop
    beq @dop
    ldx #2                              ; further by FGSN_RIV_DOP: going away
@turn:
    .a16
    .i16
    lda a:US_RIV_D
    sta a:US_RIV_DREF
    sep #$20
    .a8
    txa
    sta a:US_RIV_DOP
    rep #$20
    .a16
@dop:
    .a16
    .i16
    lda a:US_RIV_T
    .repeat FGSN_RIV_DOPSH
        lsr                             ; 1/32 of the pitch: 54 cents
    .endrepeat
    sta a:US_RIV_N                      ; (the count is not needed here)
    sep #$20
    .a8
    lda a:US_RIV_DOP
    rep #$20
    .a16
    beq @want                           ; (flags of the 8-bit load)
    lsr                                 ; carry: bit 0, 1 = closing
    lda a:US_RIV_N
    bcs :+
    eor #$FFFF                          ; going away: pitch - offset
    sec
    adc a:US_RIV_T
    bra @set
:   .a16
    .i16
    clc
    adc a:US_RIV_T
@set:
    .a16
    .i16
    sta a:US_RIV_T
@want:
    .a16
    .i16
    lda a:US_RIV_T
    sta a:US_RIV_WANT
    sep #$20
    .a8
    FGT_HPROF 7, 8
    rts

; fgsn_riv_vmax: each rival effect's loudest channel volume, by effect
; (SFX::rival_four ..): the families' loops are not equally loud, so each is
; set to sit about 3 dB under the player's engine alongside, measured on the
; S-DSP (OUTX x VOL, rival against engine, the rival 40 texels to the side,
; the mean over the five player cars: newtracks/rival_audio/after/STATUS.md);
; FGSN_RIV_VMAX is the largest.
fgsn_riv_vmax:
    .byte FGSN_RIV_V_FOUR, FGSN_RIV_V_V8, FGSN_RIV_V_FLAT, FGSN_RIV_V_SIX, FGSN_RIV_V_PROTO, FGSN_RIV_V_PACK
    .byte 0, 0                          ; (not rival ids)
.assert SFX::rival_v8 = SFX::rival_four + 1 && SFX::rival_flat = SFX::rival_four + 2 && SFX::rival_six = SFX::rival_four + 3 && SFX::rival_proto = SFX::rival_four + 4 && SFX::rival_pack = SFX::rival_four + 5, error, "fgsn_riv_vmax: the rival effects' order"

.include "fgt_engine.inc"               ; GENERATED (tools/fgt/engine_voices.py)
