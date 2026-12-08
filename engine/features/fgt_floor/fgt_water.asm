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
;   tick 0        the splash (two white puffs, the `splash` effect); the car stands
;   ticks 1..7    the picture goes dark, two brightness steps a tick
;   tick 8        black. The car goes to its last waypoint not ahead of it,
;                 at rest (fgtr_rescue_now's own rule and code); the camera is
;                 put behind it; the floor's 128 x 128 window is uploaded
;                 again round the new place, under forced blank with the NMI
;                 masked (scene_mgr's sm_dark_on_far / _off_far: it owns the
;                 screen's brightness and the NMI's enable), and the streamer
;                 is armed on it; the cones' list is emptied (the world's own
;                 tiles are back in the picture)
;   ticks 9..16   the picture comes back
;   ...to tick 120 the car is held at rest (US_RHOLD: no throttle), then
;                 released (FGTW_TICKS)
;
; The same sequence serves EVERY rescue of the player's car on a layout whose
; flags say strict or water (fgtw_gate_far, called at the head of
; fgtr_rescue_now): a rescue there can carry the car far across open ground,
; and the streamer, sliding its window slice by slice to the new place, left
; tiles of the old one in the picture (docs/fgt/HANDOFF.md §4, §6). On every
; other layout the gate says "now" and a rescue is what it always was.
;
; A rival is never on water: it runs along its baked line, a push moves it a
; bounded way across and it eases back (fgt_lines.asm), and a way round is
; refused where the floor across from it is water (fgtl_froad).
;
; State: US_FISH (state.toml, low RAM): 0 idle, else the tick of the
; sequence + 1. Cleared at the arm (fgtr_lparam).
; Cost: an idle tick pays one load and a compare more in fgtn_tick_far, and
; a rescue one far call. The black tick is a frame and more long, under
; forced blank.
; =============================================================================

FGTW_SHIM  = 16                         ; ticks between the water's swaps: TICK: ok — race ticks, 1/60 s on either console (scenes/race.asm)
FGTW_BLACK = 8                          ; the tick the picture is black on
FGTW_END   = 16                         ; the last tick of the fade back
FGTW_TICKS = 120                        ; the whole recovery: TICK: ok — race ticks, 1/60 s on either console (scenes/race.asm)
                                        ; (the spec's draft: 60. Measured against a clean
                                        ; pass at six places on GREYWALL DAM that cost
                                        ; 2.05 to 2.8 s; the owner's rule is 3 to 4:
                                        ; tools/fgt/fish_cost.py)
.assert FGTW_END = FGTW_BLACK * 2, error, "fgt_water: the two fades are not the same length"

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
    inc a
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
@out:
    .a16
    .i16
    rts
@run:
    .a16
    .i16
    cmp #FGTW_BLACK
    bcs @dark
    ; ---- going dark: the car stands where it is ------------------------------
    stz a:CAR_SPD
    stz a:CAR_SPF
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

; fgtw_splash: two puffs of spray where the car went in, and the thump.
; In/out A16 I16. Clobbers A, X, Y; X = 0 on exit.
fgtw_splash:
    .a16
    .i16
    ldy #2
@puff:
    .a16
    .i16
    ldx a:XD_NEXT
    lda #(FX_SMOKE << 8)
    sta a:FX_AGE, x                     ; age 0, the white puff
    lda #FX_BORN_Y
    sta a:FX_Y, x
    txa
    and #2
    bne :+
    lda #(128 - FX_WHEEL - 8)
    bra @x
:   .a16
    .i16
    lda #(128 + FX_WHEEL - 8)
@x:
    .a16
    .i16
    sta a:FX_X, x
    txa
    inc a
    inc a
    and #((FX_N - 1) * 2)
    sta a:XD_NEXT
    dey
    bne @puff
    ; WIDTH-RISK: an A8 window for the effect's id, balanced sep/rep
    sep #$20
    .a8
    lda #SFX::splash
    jsl ::fgt_sfx_l
    rep #$20
    .a16
    ldx #0
    rts
.popseg
