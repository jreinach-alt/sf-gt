; =============================================================================
; fgt_water.asm — SUPERFORGE GT: the fish-out, and the rescue that reseeds
; =============================================================================
; (new tracks, phase 2: docs/fgt/newtracks_spec.md D4 and §8)
;
; GREYWALL DAM has no run-off: the road's edge is a parapet or water
; (SURF_WATER, the floor's own code — fgtr_surface leaves it in US_SRAW and
; folds it to road for every car's physics). When the centre of the PLAYER's
; car is on water the car is taken away and put back:
;
;   tick 0        the splash (the `splash` effect, and water thrown up round
;                 the car: playtest 1 — the owner saw nothing go in); the car stands
;   ticks 1..12   the spray rises round it, the picture still lit (FGTW_PRE)
;   ticks 13..19  the picture goes dark, two brightness steps a tick, the spray
;                 held at its last picture (a mist round the car)
;   tick 20       black. The car goes to its last waypoint not ahead of it,
;                 at rest (fgtr_rescue_now's own rule and code); the camera is
;                 put behind it; the floor's 128 x 128 window is uploaded
;                 again round the new place, under forced blank with the NMI
;                 masked (scene_mgr's sm_dark_on_far / _off_far: it owns the
;                 screen's brightness and the NMI's enable), and the streamer
;                 is armed on it; the cones' list is emptied (the world's own
;                 tiles are back in the picture); the spray is gone
;   ticks 21..28  the picture comes back
;   ...to tick 120 the car is held at rest (US_RHOLD: no throttle), then
;                 released (FGTW_TICKS)
;
; The same sequence serves EVERY rescue of the player's car on a layout whose
; flags say strict or water (fgtw_gate_far, called at the head of
; fgtr_rescue_now): a rescue there can carry the car far across open ground,
; and the streamer, sliding its window slice by slice to the new place, left
; tiles of the old one in the picture (docs/fgt/HANDOFF.md §4, §6). On every
; other layout the gate says "now" and a rescue is what it always was.
; A rescue's fade has no spray and no pre-roll: it starts at FGTW_PRE + 1.
;
; A rival never drives into the water: it runs along its baked line, and a
; way round is refused where the floor across from it is water (fgtl_froad).
; But a rival KNOCKED off its line can be pushed onto it (playtest 1: the
; owner pushed one off the dam and it drove on over the water) — then it
; goes in too: fgt_lines.asm fgtl_rsplash_far / fgtl_rfish_far.
;
; State: US_FISH (state.toml, low RAM): 0 idle, else the tick of the
; sequence + 1. Cleared at the arm (fgtr_lparam).
; Cost: an idle tick pays one load and a compare more in fgtn_tick_far, and
; a rescue one far call. The black tick is a frame and more long, under
; forced blank.
; =============================================================================

FGTW_SHIM  = 16                         ; ticks between the water's swaps: TICK: ok — race ticks, 1/60 s on either console (scenes/race.asm)
FGTW_PRE   = 12                         ; (playtest 1) ticks of spray, lit, before
                                        ; the fade begins (a splash the eye can read)
FGTW_BLACK = 20                         ; the tick the picture is black on (the
                                        ; pre-roll and eight ticks of fade)
FGTW_END   = 28                         ; the last tick of the fade back
.assert FGTW_BLACK = FGTW_PRE + 8, error, "fgt_water: the fade out is not eight ticks after the spray's pre-roll"
FGTW_TICKS = 120                        ; the whole recovery: TICK: ok — race ticks, 1/60 s on either console (scenes/race.asm)
                                        ; (the spec's draft: 60. Measured against a clean
                                        ; pass at six places on GREYWALL DAM that cost
                                        ; 2.05 to 2.8 s; the owner's rule is 3 to 4:
                                        ; tools/fgt/fish_cost.py)
.assert FGTW_END - FGTW_BLACK = FGTW_BLACK - FGTW_PRE, error, "fgt_water: the two fades are not the same length"
.assert FGTW_PRE >= 12, error, "fgt_water: the spray's three rising pictures need 12 ticks lit"

.pushseg
.segment "FARCODE"

; --- fgtw_gate_far: may this rescue happen now? --------------------------------
; CONTRACT fgtw_gate_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2 (the car fgtr_rescue_now was asked to put back)
;   out:      C clear: rescue it now. C set: not now — it is the player's
;             car on a strict or water layout, and the fade is on its way
;             (started here if it was not): fgtw_tick does the rescue at black
;   clobbers: A, N, Z, C
;   assumes:  called with jsl from fgtr_rescue_now's head
;   tail:     rtl
fgtw_gate_far:
    .a16
    .i16
    cpx #0
    bne @now
    lda a:US_LFLAGS
    and #(LPF_STRICT | LPF_WATER)
    beq @now
    lda a:US_FISH
    bne @later
    lda #(FGTW_PRE + 1)                 ; (a rescue: no spray, straight to the fade)
    sta a:US_FISH
@later:
    .a16
    .i16
    sec
    rtl
@now:
    .a16
    .i16
    clc
    rtl

; --- fgtw_arm: no fish-out on its way; the water's two colours ------------------
; The shimmer (phase 3a): the layout's two water highlights (the materials
; water_hi1 / water_hi2: fgt_shim_tab, their palette slot by name from the
; converter) swap every FGTW_SHIM ticks. The tick swaps the pair in US_SHIMD
; and hands its index to the VBlank (US_SHIMX), which writes the four bytes
; to CGRAM (fgt_cones.asm fgtn_nmi's tail, 26 bytes of ROM0).
; WIDTH-RISK: stack balance — one PHA and one PLA, both A16 (2 bytes)
;
; CONTRACT fgtw_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      US_FISH 0; US_SHIMA (0: no water), US_SHIMD the two colours as
;             the palette has them, US_SHIMT, US_SHIMX 0
;   clobbers: A, X, N, Z, C, V, RC_T
;   assumes:  called with jsr from FARCODE (fgtr_lparam)
;   tail:     rts
fgtw_arm:
    .a16
    .i16
    stz a:US_FISH
    stz a:US_FSPRAY
    stz a:US_HOME                       ; (playtest 1) not yet driving home on a line
    stz a:US_RFANY                      ; ...no rival in the water
    stz a:US_RFISHN
    stz a:US_SHIMX
    ldx z:FGT_TRACK
    stz a:US_SHIMA
    lda f:fgt_shim_tab, x               ; 1 + the first colour's slot in the
    and #255                            ; layout's 80 (0: no water here)
    beq @out
    dec a
    pha
    clc
    adc #ES_C_FGT_FLOOR_PAL
    sta a:US_SHIMA                      ; its CGRAM index (never 0)
    pla
    asl
    sta z:RC_T                          ; two bytes a colour
    lda z:FGT_TRACK
    asl
    asl
    asl
    asl
    asl                                 ; x 32
    clc
    adc z:RC_T
    sta z:RC_T
    lda z:FGT_TRACK
    xba
    lsr                                 ; x 128
    clc
    adc z:RC_T                          ; track x 160 + the colour x 2
    .assert FGT_PAL_BYTES = 160, error, "fgtw_arm: a layout's palette is not 160 bytes"
    tax
    lda f:fgt_floor_pals_bin, x
    sta a:US_SHIMD
    lda f:fgt_floor_pals_bin + 2, x
    sta a:US_SHIMD + 2
    lda #FGTW_SHIM
    sta a:US_SHIMT
@out:
    .a16
    .i16
    rts

; --- fgtw_tick: the sequence, a race tick at a time ----------------------------
; TICK: ok — a step of one race tick (fgtn_tick_far, from fgtr_car), not of a frame
; CONTRACT fgtw_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_FISH, US_SRAW (the floor's code under the player's car,
;             this tick: fgtr_surface), US_PHASE (2 or more: the flag has
;             fallen — no new fish-out starts)
;   out:      US_FISH; the brightness shadow while the sequence runs; at
;             black the car, the camera, the floor's window and the streamer
;   clobbers: A, Y, N, Z, C, V, the RC scratch, the floor upload's scratch;
;             X = 0 on exit (the player's car)
;   assumes:  called with jsr from fgtn_tick_far (FARCODE), X = 0
;   tail:     rts
fgtw_tick:
    .a16
    .i16
    ; ---- the water's shimmer: swap the pair every FGTW_SHIM ticks -------------
    lda a:US_SHIMA
    beq @still
    dec a:US_SHIMT
    bne @still
    lda #FGTW_SHIM
    sta a:US_SHIMT
    lda a:US_SHIMD
    ldy a:US_SHIMD + 2
    sty a:US_SHIMD
    sta a:US_SHIMD + 2
    lda a:US_SHIMA
    sta a:US_SHIMX                      ; (last: the VBlank may fall anywhere)
@still:
    .a16
    .i16
    lda a:US_FISH
    bne @run
    lda z:US_PHASE                      ; (audit p2 G3) after the player's flag
    cmp #2                              ; no fish-out: the car driving itself
    bcs @out                            ; home must not fade the FINISH to black
    lda a:US_SRAW
    cmp #SURF_WATER
    bne @out
    jsr fgtw_splash
    lda #1
    sta a:US_FISH
    sta a:US_FSPRAY
@out:
    .a16
    .i16
    rts
@run:
    .a16
    .i16
    cmp #FGTW_BLACK
    bcs @dark
    ; ---- the spray, and going dark: the car stands where it is ---------------
    stz a:CAR_SPD
    stz a:CAR_SPF
    jsr fgtw_spray
    lda a:US_FISH
    cmp #(FGTW_PRE + 1)
    bcc @next                           ; (lit: the spray rises)
    sbc #FGTW_PRE                       ; (carry set) 1 .. 7
    asl
    eor #$FFFF
    sec
    adc #15                             ; 15 - 2 n: 13, 11 .. 1
    bra @bright
@dark:
    .a16
    .i16
    bne @back
    ; ---- black ------------------------------------------------------------------
    jsl ::sm_dark_on_far                ; NMI masked, HDMA off, forced blank
    ldx #0
    jsl fgtr_rescue_l                   ; (past the gate)
    lda a:CAR_H
    sta z:US_CAM_H                      ; the camera behind the car, at once
    jsl fgtr_camera_l
    lda z:FGT_STREAM_ORG + 0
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
    jsl fgtf_upload_seed_far
    jsl fgts_arm_l
    jsr fgtn_arm                        ; (no cone knocked: the world's tiles)
    jsr fgtw_dry                        ; (playtest 1: the spray gone with the place)
    jsl ::sm_dark_off_far
    lda #(FGTW_TICKS - FGTW_BLACK)
    cmp a:US_RHOLD                      ; (HARD's own hold, if it is longer)
    bcc :+
    sta a:US_RHOLD
:   .a16
    .i16
    bra @next
@back:
    .a16
    .i16
    sbc #FGTW_BLACK                     ; (carry set) 1 .. 8
    asl
    dec a                               ; 1, 3 .. 15
@bright:
    .a16
    .i16
    ; WIDTH-RISK: one A8 store to the brightness shadow, a balanced sep/rep
    sep #$20
    .a8
    sta z:ES_SM_NMI + 1                 ; INIDISP's shadow (the NMI commits it)
    rep #$20
    .a16
@next:
    .a16
    .i16
    ldx #0
    lda a:US_FISH
    inc a
    cmp #(FGTW_END + 1)
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:US_FISH
    rts

; fgtw_splash: the thump (the spray is fgtw_spray's, every tick from now).
; In/out A16 I16. Clobbers A; X = 0 on exit.
fgtw_splash:
    .a16
    .i16
    ; WIDTH-RISK: an A8 window for the effect's id, balanced sep/rep
    sep #$20
    .a8
    lda #SFX::splash
    jsl ::fgt_sfx_l
    rep #$20
    .a16
    ldx #0
    rts

; --- fgtw_spray: the water thrown up round the player's car (playtest 1) -----
; All four effect sprites (fgt_fx.asm, OAM 24..27), the splash's frames in
; OBJ palette 7, set every race tick of the splash and the fade out: two at
; the car's flanks on the waterline, two rising behind it a little wider —
; covering its sides, the owner's "wave/mist sprite covering the sides". The
; picture is the tick's (US_FISH - 1, held at the last — the mist — from
; tick 12): fgtx_tick ages each a frame and moves it a pixel before it draws
; it, so this puts it back. No smoke is born under it (XD_CAD held). Only
; after a splash (US_FSPRAY): a rescue's fade throws no water.
; In/out A16 I16. Clobbers A; X = 0 on exit.
; WIDTH-RISK: stack balance — one PHA and one PLA per slot, both A16 (2 bytes)
FGTW_SPRAY_Y  = FGT_CAR_LINE - 12       ; the flanks' top line (their foam on the
FGTW_SPRAY_YB = FGT_CAR_LINE - 22       ;  car's ground line); the rising pair's
fgtw_spray:
    .a16
    .i16
    lda a:US_FSPRAY
    beq @out
    stz a:XD_CAD                        ; (no smoke puff born under the spray)
    lda a:US_FISH
    dec a
    cmp #12
    bcc :+
    lda #12                             ; (the mist: held through the fade)
:   .a16
    .i16
    ora #(FX_SPLASH << 8)
    ldx #((FX_N - 1) * 2)
@p:
    .a16
    .i16
    sta a:FX_AGE, x
    pha
    lda f:fgtw_spray_x, x
    sta a:FX_X, x
    lda f:fgtw_spray_y, x
    sta a:FX_Y, x
    pla
    dex
    dex
    bpl @p
@out:
    .a16
    .i16
    ldx #0
    rts
fgtw_spray_x:                           ; slot 0 (even: fgtx_tick drifts it left)
    .word 128 - 23, 128 + 7             ; the left flank, 1 the right (over the
    .word 128 - 29, 128 + 13            ; car's sides); 2 and 3 the rising pair
fgtw_spray_y:
    .word FGTW_SPRAY_Y, FGTW_SPRAY_Y, FGTW_SPRAY_YB, FGTW_SPRAY_YB
.assert FX_N = 4, error, "fgtw_spray: the spray's table is four sprites"

; fgtw_dry: the spray's sprites freed and parked, at black.
; In/out A16 I16. Clobbers A; X = 0 on exit.
fgtw_dry:
    .a16
    .i16
    lda a:US_FSPRAY
    beq @out
    stz a:US_FSPRAY
    ldx #((FX_N - 1) * 2)
:   lda #FX_FREE
    sta a:FX_AGE, x
    dex
    dex
    bpl :-
    ; (and off the picture now: after a rescue the scene holds the effects
    ; still for its ease — scenes/race.asm — and the spray would come back
    ; with the picture at the old place)
    ldx #((FX_N - 1) * 4)
:   lda #FX_PARK
    sta a:FX_OAM + 0, x
    dex
    dex
    dex
    dex
    bpl :-
@out:
    .a16
    .i16
    ldx #0
    rts
.popseg
