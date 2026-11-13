; =============================================================================
; fgt_lines.asm — SUPERFORGE GT: rivals that FOLLOW baked lines (the spike)
; =============================================================================
; Included in the race scope after fgt_race.asm. On a circuit with baked lines
; (FGT_LN_TRACK: tools/fgt/lines_bake.py) a rival does not steer, pedal and
; slide through the physics (fgtr_ai, fgtr_grip, fgtr_speed, fgtr_step): it
; FOLLOWS one of the circuit's lines at that line's own speed profile, scaled
; by its car and driver (CAR_AISPD, CAR_AITOP) exactly as the steering AI
; scaled the centre line's. Its state is a station (16 texels of centre line)
; and a fraction of one, the line it is on, and how far off that line it is
; (CAR_LAT). Every other circuit keeps the steering AI (US_BAKED = 0).
;
; Where it is: the line's point at its station (CAR_QX/QY, worked out once a
; station by fgtl_station), plus the way to the next station's times the
; fraction run, plus CAR_LAT along the right of travel there. Two byte
; multiplies a tick on its line; four more while it is off it.
;
; UNITS. Positions here are 12.4 texels (a world of 4096 texels is exactly
; 16 bits, so the torus wraps by itself); the right of travel is 8.8 (a
; station is 16 texels = 256 sixteenths, so the centre line's chord IS the
; unit forward vector in 8.8); offsets are 8.8 texels (CAR_LAT) or quarter
; texels (the baked lines).
LN_CAR = US_LS + 0                      ; the follower being worked on (car * 2)
LN_L   = US_LS + 2                      ; its line
LN_U0X = US_LS + 4                      ; the chords: station i -> i + 1 ...
LN_U0Y = US_LS + 6
LN_U1X = US_LS + 8                      ; ...and i + 1 -> i + 2
LN_U1Y = US_LS + 10
LN_T0  = US_LS + 12                     ; locals
LN_T1  = US_LS + 14
LN_CX0 = US_LS + 16                     ; the centre at i and i + 1 (12.4)
LN_CY0 = US_LS + 18
LN_CX1 = US_LS + 20
LN_CY1 = US_LS + 22
LN_H0  = US_LS + 24                     ; its heading there (256ths)
LN_H1  = US_LS + 26
LN_D0  = US_LS + 28                     ; the line's offset there (1/16 texel)
LN_D1  = US_LS + 30
.assert US_LS_SIZE = 32, error, "fgt_lines: state.toml's ls is not sixteen words"
.assert US_LS + US_LS_SIZE <= (1 << 13), error, "fgt_lines: US_LS left the low-RAM mirror"
.assert US_BAKED < (1 << 13), error, "fgt_lines: US_BAKED left the low-RAM mirror"
CAR_ST    = US_CARS + CF_ST * FGT_CAR_STRIDE
CAR_SF    = US_CARS + CF_SF * FGT_CAR_STRIDE
CAR_LN    = US_CARS + CF_LN * FGT_CAR_STRIDE
CAR_HOME  = US_CARS + CF_HOME * FGT_CAR_STRIDE
CAR_LAT   = US_CARS + CF_LAT * FGT_CAR_STRIDE
CAR_MP    = US_CARS + CF_MP * FGT_CAR_STRIDE
CAR_MK    = US_CARS + CF_MK * FGT_CAR_STRIDE
CAR_ML0   = US_CARS + CF_ML0 * FGT_CAR_STRIDE
CAR_MHA   = US_CARS + CF_MHA * FGT_CAR_STRIDE
CAR_TGT   = US_CARS + CF_TGT * FGT_CAR_STRIDE
CAR_CELL  = US_CARS + CF_CELL * FGT_CAR_STRIDE
CAR_QX    = US_CARS + CF_QX * FGT_CAR_STRIDE
CAR_QY    = US_CARS + CF_QY * FGT_CAR_STRIDE
CAR_QDX   = US_CARS + CF_QDX * FGT_CAR_STRIDE
CAR_QDY   = US_CARS + CF_QDY * FGT_CAR_STRIDE
CAR_NX    = US_CARS + CF_NX * FGT_CAR_STRIDE
CAR_NY    = US_CARS + CF_NY * FGT_CAR_STRIDE
CAR_NDX   = US_CARS + CF_NDX * FGT_CAR_STRIDE
CAR_NDY   = US_CARS + CF_NDY * FGT_CAR_STRIDE
CAR_HH    = US_CARS + CF_HH * FGT_CAR_STRIDE
CAR_HD    = US_CARS + CF_HD * FGT_CAR_STRIDE
CAR_PASS  = US_CARS + CF_PASS * FGT_CAR_STRIDE
CAR_HIT   = US_CARS + CF_HIT * FGT_CAR_STRIDE
CAR_D16   = US_CARS + CF_D16 * FGT_CAR_STRIDE
FGTL_CX = fgt_lines_bin + FGT_LN_OFF_CX
FGTL_CY = fgt_lines_bin + FGT_LN_OFF_CY
FGTL_CH = fgt_lines_bin + FGT_LN_OFF_CH
.assert FGT_LN_OFF_D1 - FGT_LN_OFF_D0 = FGT_LN_S + 2, error, "fgt_lines: the lines' offsets are not S + 2 bytes apart"
.assert FGT_LN_OFF_V1 - FGT_LN_OFF_V0 = FGT_LN_CELLS, error, "fgt_lines: the lines' speeds are not a cell apart"
.assert FGT_LN_S = FGT_LN_CELLS * 2, error, "fgt_lines: a cell is not two stations"
.assert FGT_LN_SF_ONE = 4096, error, "fgt_lines: a station is not 16 texels of 1/256"
.assert FGT_LN_SIZE <= ES_R_FGT_LINES_SIZE, error, "fgt_lines: the blob outgrew its rom claim"
FGT_LN_DECEL = 26                       ; 8.8 a tick: how fast a follower slows to
                                        ; its line's pace (the bake's braking
                                        ; ramp is 0.07; this is a margin over it)
FGT_LN_HIT = 8                          ; ticks a follower is held where a contact
                                        ; put it before it may begin to rejoin
FGT_LN_ROOM = 28 * 256                  ; 8.8: how far from the centre line a push
                                        ; may put a follower (the road is 24
                                        ; either side; GRAND CIRCUIT's barriers are
                                        ; further out — lines_bake.py checks)
FGT_LN_FAST = 4 * 256                   ; at this speed and over a rejoin is GENTLE,
                                        ; under it FIRM (lines_bake.py MAN_FAST)
FGTL_CURVE = fgt_lines_bin + FGT_LN_OFF_CURVE
FGTL_SLOPE = fgt_lines_bin + FGT_LN_OFF_SLOPE

; per car: its line, and its grid slot's station, fraction and offset from
; that line (car c takes slot 5 - c; the player's row is unused)
fgtl_car_line:
    .word 0
.repeat 5, CI
    .word .ident(.sprintf("FGT_LN_CAR%d_LINE", CI + 1))
.endrepeat
fgtl_grid_st:
    .word 0
.repeat 5, CI
    .word .ident(.sprintf("FGT_LN_GRID%d_ST", 4 - CI))
.endrepeat
fgtl_grid_sf:
    .word 0
.repeat 5, CI
    .word .ident(.sprintf("FGT_LN_GRID%d_SF", 4 - CI))
.endrepeat
fgtl_grid_lat:
    .word 0
.repeat 5, CI
    .word .loword(.ident(.sprintf("FGT_LN_CAR%d_LAT", CI + 1)))
.endrepeat
; per line: where its offsets and its speeds start in the blob
fgtl_doff:
    .word FGT_LN_OFF_D0, FGT_LN_OFF_D1, FGT_LN_OFF_D2, FGT_LN_OFF_D3
fgtl_voff:
    .word FGT_LN_OFF_V0, FGT_LN_OFF_V1, FGT_LN_OFF_V2, FGT_LN_OFF_V3
.assert FGT_LN_NL = 4, error, "fgt_lines: fgtl_doff / fgtl_voff list four lines"

; --- fgtl_fmul: (d * f) >> 8 for a signed d, |d| < 512, and f 0..255 ---------
; Rounds toward zero. In: A = d, Y = f. Out: A. In/out A16 I16. Clobbers Y,
; RC_MAG, RC_SGN, RC_ACC; X kept.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep);
; `tya` in it moves f's low byte, which is all of it.
fgtl_fmul:
    .a16
    .i16
    stz z:RC_SGN
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    inc z:RC_SGN
:   .a16
    .i16
    sta z:RC_MAG                        ; |d|
    sep #$20
    .a8
    sta a:$4202                         ; |d| low byte
    tya
    sta a:$4203                         ; * f
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    xba
    and #255                            ; (lo * f) >> 8
    sta z:RC_ACC
    lda z:RC_MAG
    and #$0100
    beq :+
    tya                                 ; + 256 * f >> 8
    and #255
    clc
    adc z:RC_ACC
    sta z:RC_ACC
:   .a16
    .i16
    lda z:RC_ACC
    ldy z:RC_SGN
    beq :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    rts

; --- fgtl_smul: (a * u) >> 8, |a| < 1024, |u| <= 256, both signed -----------
; An offset (sixteenths of a texel) along a unit vector component (8.8).
; Rounds toward zero. In: A = a, Y = u. Out: A. In/out A16 I16. Clobbers Y,
; RC_MAG, RC_SGN, RC_ACC, RC_T; X kept.
; WIDTH-RISK: two A8 windows for the multiplier ports, each a balanced
; sep/rep.
fgtl_smul:
    .a16
    .i16
    stz z:RC_SGN
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    inc z:RC_SGN
:   .a16
    .i16
    sta z:RC_MAG                        ; |a|
    tya
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    dec z:RC_SGN                        ; (odd = negative either way)
:   .a16
    .i16
    cmp #256
    bcc :+
    lda z:RC_MAG                        ; |u| = 1.0
    bra @sign
:   .a16
    .i16
    sta z:RC_T                          ; |u| < 256
    sep #$20
    .a8
    sta a:$4202
    lda z:RC_MAG
    sta a:$4203                         ; |u| * (|a| & 255)
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    xba
    and #255
    sta z:RC_ACC
    sep #$20
    .a8
    lda z:RC_MAG + 1
    sta a:$4203                         ; |u| * (|a| >> 8): the whole of it
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    clc
    adc z:RC_ACC
@sign:
    .a16
    .i16
    tay
    lda z:RC_SGN
    and #1
    beq :+
    tya
    eor #$FFFF
    inc a
    rts
:   .a16
    .i16
    tya
    rts

; --- fgtl_arm: the per-circuit switch, and each follower on its grid slot ---
; Called by fgtr_arm once every car is on the grid. On a circuit without
; baked lines US_BAKED stays 0 and nothing else is touched (the follower
; fields are zero: fgtr_arm cleared the block).
; In/out A16 I16. Clobbers A, X, Y and the scratch.;
; CONTRACT fgtl_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK; the cars on the grid (fgtr_arm)
;   out:      US_BAKED; on a baked circuit every rival's follower fields
;   clobbers: A, X, Y, N, Z, C, V, US_LS, the RC multiply scratch
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     rts
fgtl_arm:
    .a16
    .i16
    stz a:US_BAKED
    lda z:FGT_TRACK
    cmp #FGT_LN_TRACK
    beq :+
    rts
:   .a16
    .i16
    inc a:US_BAKED
    ldx #2
@car:
    .a16
    .i16
    lda a:fgtl_car_line, x
    sta a:CAR_LN, x
    sta a:CAR_HOME, x
    lda a:fgtl_grid_st, x
    sta a:CAR_ST, x
    lda a:fgtl_grid_sf, x
    sta a:CAR_SF, x
    lda a:fgtl_grid_lat, x
    sta a:CAR_LAT, x
    lda #$FFFF
    sta a:CAR_CELL, x                   ; (no pace worked out yet)
    jsr fgtl_station
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcc @car
    rts

; --- fgtl_station: a follower's line at its station -------------------------
; From the centre line at stations i, i + 1, i + 2 and the follower's line
; there: the line's point (CAR_QX/QY) and the way to the next one
; (CAR_QDX/QDY), the right of travel and its change (CAR_NX.. CAR_NDY), the
; heading and its change (CAR_HH, CAR_HD); and the line's pace for this car
; (CAR_TGT) when the cell or the line changed.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, the scratch and the
; multiply scratch; X kept.
fgtl_station:
    .a16
    .i16
    stx a:LN_CAR
    lda a:CAR_LN, x
    sta a:LN_L
    lda a:CAR_ST, x
    asl
    tax                                 ; X = 2i
    lda f:FGTL_CX + 2, x
    sec
    sbc f:FGTL_CX + 0, x
    sta a:LN_U0X                        ; forward at i (8.8)
    lda f:FGTL_CY + 2, x
    sec
    sbc f:FGTL_CY + 0, x
    sta a:LN_U0Y
    lda f:FGTL_CX + 4, x
    sec
    sbc f:FGTL_CX + 2, x
    sta a:LN_U1X                        ; forward at i + 1
    lda f:FGTL_CY + 4, x
    sec
    sbc f:FGTL_CY + 2, x
    sta a:LN_U1Y
    jmp fgtl_station2

; (fgtl_station, continued) X = 2i: the centre's points, headings and the
; line's offsets at i and i + 1, then the line's geometry for the car.
fgtl_station2:
    .a16
    .i16
    lda f:FGTL_CX + 0, x
    sta a:LN_CX0
    lda f:FGTL_CX + 2, x
    sta a:LN_CX1
    lda f:FGTL_CY + 0, x
    sta a:LN_CY0
    lda f:FGTL_CY + 2, x
    sta a:LN_CY1
    txa
    lsr
    tax                                 ; X = i
    lda f:FGTL_CH, x                    ; CH[i], CH[i + 1]
    pha
    and #255
    sta a:LN_H0
    pla
    xba
    and #255
    sta a:LN_H1
    lda a:LN_L
    asl
    tay
    txa
    clc
    adc a:fgtl_doff, y
    tax
    lda f:fgt_lines_bin, x              ; D[i], D[i + 1]: signed quarter texels
    pha
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    asl
    asl
    sta a:LN_D0                         ; (1/16 texel)
    ldy a:LN_CAR
    sta a:CAR_D16, y
    pla
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    asl
    asl
    sta a:LN_D1
    ldx a:LN_CAR
    ; ---- the right of travel, (-forward y, forward x), and its change -------
    lda #0
    sec
    sbc a:LN_U0Y
    sta a:CAR_NX, x
    lda a:LN_U0X
    sta a:CAR_NY, x
    lda a:LN_U0Y
    sec
    sbc a:LN_U1Y
    sta a:CAR_NDX, x
    lda a:LN_U1X
    sec
    sbc a:LN_U0X
    sta a:CAR_NDY, x
    ; ---- the line's points: the centre's, out along the right of travel ----
    lda a:CAR_NX, x
    tay
    lda a:LN_D0
    jsr fgtl_smul
    clc
    adc a:LN_CX0
    sta a:CAR_QX, x
    lda a:CAR_NY, x
    tay
    lda a:LN_D0
    jsr fgtl_smul
    clc
    adc a:LN_CY0
    sta a:CAR_QY, x
    lda #0
    sec
    sbc a:LN_U1Y
    tay
    lda a:LN_D1
    jsr fgtl_smul
    clc
    adc a:LN_CX1
    sec
    sbc a:CAR_QX, x
    sta a:CAR_QDX, x
    ldy a:LN_U1X
    lda a:LN_D1
    jsr fgtl_smul
    clc
    adc a:LN_CY1
    sec
    sbc a:CAR_QY, x
    sta a:CAR_QDY, x
    ; ---- the heading: the centre's, turned by the line's drift across it
    ; (atan(dD / 16 texels) ~ dD sixteenths * 41 heading units), and the
    ; centre's turn to the next station ------------------------------------
    lda a:LN_H1
    sec
    sbc a:LN_H0
    xba
    and #$FF00                          ; (the turn: a signed byte, * 256)
    sta a:CAR_HD, x
    lda a:LN_D1
    sec
    sbc a:LN_D0
    sta a:LN_T0
    asl
    asl
    asl
    sta a:LN_T1                         ; * 8
    asl
    asl                                 ; * 32
    clc
    adc a:LN_T1
    clc
    adc a:LN_T0                         ; * 41
    sta a:LN_T0
    lda a:LN_H0
    xba
    and #$FF00
    clc
    adc a:LN_T0
    sta a:CAR_HH, x
    ; ---- the pace, when the cell or the line changed -------------------------
    lda a:CAR_ST, x
    lsr
    sta a:LN_T0                         ; the cell
    lda a:LN_L
    xba
    asl                                 ; line * 512
    ora a:LN_T0
    cmp a:CAR_CELL, x
    beq @same
    sta a:CAR_CELL, x
    lda a:LN_L
    asl
    tay
    lda a:fgtl_voff, y
    clc
    adc a:LN_T0
    tax
    lda f:fgt_lines_bin, x
    ldx a:LN_CAR
    ; target = code * pace >> 4, as fgtr_ai's (code: 32nds of a texel a tick)
    sep #$20
    .a8
    sta a:$4202
    lda a:CAR_AISPD, x
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    lsr
    lsr
    lsr
    lsr
    cmp a:CAR_AITOP, x                  ; ...never past what the driver takes
    bcc :+                              ; the car to on a straight
    lda a:CAR_AITOP, x
:   .a16
    .i16
    sta a:CAR_TGT, x
@same:
    .a16
    .i16
    rts

; --- fgtl_tick: a follower's tick --------------------------------------------
; The pace (the line's, eased by the catch-up as fgtr_ai's is), the speed
; toward it, the run along the line, and the car put where that says.
; In: RC_CAR = X = car * 2, RC_BAND set (fgtr_car). In/out A16 I16. Clobbers
; A, Y, the scratch; X kept.;
; CONTRACT fgtl_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = RC_CAR = car * 2 (a rival), RC_BAND
;   out:      the car's speed, controls, run, offset, position, heading and surface
;   clobbers: A, Y, N, Z, C, V, US_LS, RC_T, RC_D1, RC_D2, the RC multiply scratch; X kept
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     jmp fgtl_place
fgtl_tick:
    .a16
    .i16
    lda a:CAR_HIT, x
    beq :+
    dec a
    sta a:CAR_HIT, x
:   .a16
    .i16
    jsr fgtl_speed
    ; ---- the run: a station is 4096; a tick is under 2048 (8 texels) -------
    lda a:CAR_SF, x
    clc
    adc a:CAR_SPD, x
    cmp #FGT_LN_SF_ONE
    bcc @same
    sbc #FGT_LN_SF_ONE
    sta a:CAR_SF, x
    lda a:CAR_ST, x
    inc a
    cmp #FGT_LN_S
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:CAR_ST, x
    jsr fgtl_station
    bra @place
@same:
    .a16
    .i16
    sta a:CAR_SF, x
@place:
    .a16
    .i16
    ; ---- off its line and free of contact: a rejoin, or the one running ----
    stz z:RC_D2                         ; (the maneuver's heading: none)
    lda a:CAR_MK, x
    bne @man
    lda a:CAR_LAT, x
    beq @put
    lda a:CAR_HIT, x
    bne @put                            ; (held where a contact put it)
    jsr fgtl_rejoin
@man:
    .a16
    .i16
    jsr fgtl_maneuver
@put:
    .a16
    .i16
    jmp fgtl_place

; --- fgtl_m16: (a * c) >> 8 for a signed a (|a| < 32768) and c 0..255 --------
; Rounds toward zero. In: A = a, Y = c. Out: A. In/out A16 I16. Clobbers Y,
; RC_MAG, RC_SGN, RC_ACC; X kept.
; WIDTH-RISK: two A8 windows for the multiplier ports, each a balanced
; sep/rep; `tya` in the first moves c's low byte, which is all of it.
fgtl_m16:
    .a16
    .i16
    stz z:RC_SGN
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    inc z:RC_SGN
:   .a16
    .i16
    sta z:RC_MAG                        ; |a|
    sep #$20
    .a8
    tya
    sta a:$4202                         ; c
    lda z:RC_MAG
    sta a:$4203                         ; * (|a| & 255)
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    xba
    and #255
    sta z:RC_ACC
    sep #$20
    .a8
    lda z:RC_MAG + 1
    sta a:$4203                         ; c * (|a| >> 8): whole
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    clc
    adc z:RC_ACC
    ldy z:RC_SGN
    beq :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    rts

; --- fgtl_rejoin: begin the maneuver back onto the line ----------------------
; The library is one S-curve, (1 + cos pi x) / 2, run over 64, 128, 256 or
; 512 texels: the shortest whose steepest slope across the road (pi M / 2
; run, M the offset) is within the limit for the car's speed — GENTLE at
; FGT_LN_FAST and over, FIRM under (lines_bake.py run_for: the two tables
; indexed by M in quarter texels). The car keeps its pace through it.
; In: X = car * 2, CAR_LAT non-zero. In/out A16 I16. Clobbers A, Y; X kept.
fgtl_rejoin:
    .a16
    .i16
    lda a:CAR_LAT, x
    sta a:CAR_ML0, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    .repeat 6
        lsr                             ; |M|, quarter texels
    .endrepeat
    cmp #128
    bcc :+
    lda #127
:   .a16
    .i16
    sta a:LN_T0
    ldy #FGT_LN_OFF_RUN_FIRM
    lda a:CAR_SPD, x
    cmp #FGT_LN_FAST
    bcc :+
    ldy #FGT_LN_OFF_RUN_GENTLE
:   .a16
    .i16
    tya
    clc
    adc a:LN_T0
    phx
    tax
    lda f:fgt_lines_bin, x
    plx
    and #255
    sta a:CAR_MK, x                     ; the run, log2 texels (6..9)
    stz a:CAR_MP, x
    ; ---- its steepest heading change, 65536ths: M quarter texels * 4096 >>
    ; run (atan of pi M / 2 run, as heading units) --------------------------
    eor #$FFFF
    sec
    adc #12                             ; 12 - run (3..6)
    tay
    lda a:LN_T0
:   .a16
    .i16
    asl
    dey
    bne :-
    sta a:CAR_MHA, x
    rts

; --- fgtl_maneuver: a step of the running maneuver ---------------------------
; The run done advances by the car's speed; the offset is the start offset
; times the curve there, and the heading turns by the start's steepest change
; times the curve's slope there (toward the line). Done, the car is on its
; line. In: X = car * 2, CAR_MK non-zero. Out: CAR_LAT; RC_D2 = the heading
; offset (65536ths). In/out A16 I16. Clobbers A, Y, the multiply scratch; X kept.
fgtl_maneuver:
    .a16
    .i16
    lda a:CAR_SPD, x
    lsr
    lsr
    lsr
    lsr
    clc
    adc a:CAR_MP, x
    sta a:CAR_MP, x                     ; sixteenths of a texel
    sta a:LN_T0
    lda a:CAR_MK, x
    sec
    sbc #4
    tay                                 ; the run is 2^(MK + 4) sixteenths: the
:   .a16                                ; curve's 256 steps are MP >> (MK - 4)
    .i16
    lsr a:LN_T0
    dey
    bne :-
    lda a:LN_T0
    cmp #256
    bcc :+
    stz a:CAR_MK, x                     ; done: on the line
    stz a:CAR_LAT, x
    stz z:RC_D2
    rts
:   .a16
    .i16
    phx
    tax
    lda f:FGTL_SLOPE, x
    and #255
    sta a:LN_T1                         ; the slope's shape here
    lda f:FGTL_CURVE, x
    plx
    and #255
    tay
    lda a:CAR_ML0, x
    jsr fgtl_m16
    sta a:CAR_LAT, x
    ldy a:LN_T1
    lda a:CAR_MHA, x
    jsr fgtl_m16
    ldy a:CAR_ML0, x                    ; toward the line: against the offset
    bmi :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sta z:RC_D2
    rts

; --- fgtl_px / _mx / _py / _my: a contact pushed follower X a texel ----------
; (fgtr_collide: +x, -x, +y, -y.) Its offset from its line moves by the push
; across the road there (the right of travel's component: a texel's push is
; that much 8.8 of offset), never more than FGT_LN_ROOM from the centre line;
; a maneuver running is dropped, and the car is held there FGT_LN_HIT ticks
; before it begins to rejoin. The push along the road is left to the speeds
; meeting (fgtr_collide). Not a follower (the player, or a circuit without
; baked lines): nothing. In: X = car * 2. In/out A16 I16. Clobbers A; X, Y kept.
;
; CONTRACT fgtl_px
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward +x by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0; X, Y kept
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     bra fgtl_bump
fgtl_px:
    .a16
    .i16
    lda a:CAR_NX, x
    bra fgtl_bump
;
; CONTRACT fgtl_mx
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward -x by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0; X, Y kept
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     bra / falls into fgtl_bump
fgtl_mx:
    .a16
    .i16
    lda #0
    sec
    sbc a:CAR_NX, x
    bra fgtl_bump
;
; CONTRACT fgtl_py
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward +y by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0; X, Y kept
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     bra / falls into fgtl_bump
fgtl_py:
    .a16
    .i16
    lda a:CAR_NY, x
    bra fgtl_bump
;
; CONTRACT fgtl_my
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward -y by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0; X, Y kept
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     bra / falls into fgtl_bump
fgtl_my:
    .a16
    .i16
    lda #0
    sec
    sbc a:CAR_NY, x
fgtl_bump:
    .a16
    .i16
    cpx #0
    beq @no
    sta a:LN_T0
    lda a:US_BAKED
    beq @no
    lda a:LN_T0
    clc
    adc a:CAR_LAT, x
    sta a:LN_T0                         ; the offset it would have
    lda a:CAR_D16, x
    .repeat 4
        asl                             ; the line's, 8.8
    .endrepeat
    clc
    adc a:LN_T0                         ; ...from the centre line
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_ROOM
    bcs :+                              ; (no further: held at the edge)
    lda a:LN_T0
    sta a:CAR_LAT, x
:   .a16
    .i16
    stz a:CAR_MK, x
    lda #FGT_LN_HIT
    sta a:CAR_HIT, x
@no:
    .a16
    .i16
    rts

; --- fgtl_speed: a follower's pace, and its speed toward it ------------------
; The line's pace for this cell (CAR_TGT), eased by the catch-up exactly as
; fgtr_ai eases (a rival well ahead of the player). Under it the car pulls as
; its own engine does (fgtr_speed's throttle: its acceleration row for its
; speed band, halved off the road); over it, it slows at FGT_LN_DECEL to the
; pace and no further. The brake lamps light when it is well over the
; uneased pace (fgtr_ai's rule: easing alone coasts).
; In: X = car * 2, RC_BAND. In/out A16 I16. Clobbers A, Y, RC_T, RC_D1; X kept.
fgtl_speed:
    .a16
    .i16
    lda a:CAR_TGT, x
    sta z:RC_T
    sta z:RC_D1                         ; (the pace before any easing)
    lda a:CAR_PLACE
    bne @paced                          ; the player is home: race on
    lda a:CAR_LAP, x
    sec
    sbc a:CAR_LAP
    beq :+
    bmi @paced                          ; a lap behind
    lda z:RC_PATHN                      ; a lap ahead: its waypoint + the lap's
    bra :++
:   .a16
    .i16
    lda #0
:   .a16
    .i16
    clc
    adc a:CAR_WP, x
    sec
    sbc a:CAR_WP
    bmi @paced
    cmp #FGT_CATCH_NEAR
    bcc @paced
    cmp #FGT_CATCH_FAR
    lda z:RC_T
    bcs :+
    .repeat ::FGT_CATCH_NEAR_SHIFT
        lsr
    .endrepeat
    bra :++
:   .a16
    .i16
    .repeat ::FGT_CATCH_FAR_SHIFT
        lsr
    .endrepeat
:   .a16
    .i16
    eor #$FFFF
    sec
    adc z:RC_T
    sta z:RC_T                          ; the pace, less a sixteenth or an eighth
@paced:
    .a16
    .i16
    lda a:CAR_SPD, x
    cmp z:RC_T
    bcs @over
    lda a:CAR_ACCROW, x
    clc
    adc z:RC_BAND
    phx
    tax
    lda f:fgt_stats_bin, x              ; 1/65536 texel per tick, per tick
    plx
    ldy a:CAR_SURF, x
    cpy #SURF_GRASS
    bcc :+
    lsr
:   .a16
    .i16
    clc
    adc a:CAR_SPF, x
    tay
    and #255
    sta a:CAR_SPF, x
    tya
    xba
    and #255
    clc
    adc a:CAR_SPD, x
    cmp z:RC_T
    bcc :+
    lda z:RC_T
:   .a16
    .i16
    sta a:CAR_SPD, x
    lda #CTL_GAS
    sta a:CAR_CTL, x
    bra @surf
@over:
    .a16
    .i16
    ldy #0
    lda a:CAR_SPD, x
    sec
    sbc z:RC_D1
    bcc :+
    cmp #40
    bcc :+
    ldy #CTL_BRAKE
:   .a16
    .i16
    tya
    sta a:CAR_CTL, x
    lda a:CAR_SPD, x
    sec
    sbc #FGT_LN_DECEL
    bcc :+
    cmp z:RC_T
    bcs :++
:   .a16
    .i16
    lda z:RC_T
:   .a16
    .i16
    sta a:CAR_SPD, x
@surf:
    .a16
    .i16
    ; ---- grass and sand drag as they drag every car (fgtr_speed); only a
    ; follower knocked off its line can be on them --------------------------
    lda a:CAR_SPD, x
    ldy a:CAR_SURF, x
    cpy #SURF_GRASS
    bne :+
    cmp #FGT_GRASS_CAP
    bcc @done
    sbc #FGT_GRASS_DRAG
    sta a:CAR_SPD, x
    rts
:   .a16
    .i16
    cpy #SURF_SAND
    bne @done
    cmp #FGT_SAND_CAP
    bcc @done
    sbc #FGT_SAND_DRAG
    sta a:CAR_SPD, x
@done:
    .a16
    .i16
    rts

; --- fgtl_place: put a follower where its run along its line says -----------
; The line's point at the station, plus the way to the next one times the
; fraction run (two byte multiplies); off the line, plus CAR_LAT along the
; right of travel there (four more). Writes the old position, the new one
; (whole texels and the fraction), the heading and the surface.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, the scratch; X kept.
fgtl_place:
    .a16
    .i16
    lda a:CAR_SF, x
    lsr
    lsr
    lsr
    lsr
    sta a:LN_T1                         ; f, 0..255
    tay
    lda a:CAR_QDX, x
    jsr fgtl_fmul
    clc
    adc a:CAR_QX, x
    sta a:LN_CX0                        ; x, 12.4
    ldy a:LN_T1
    lda a:CAR_QDY, x
    jsr fgtl_fmul
    clc
    adc a:CAR_QY, x
    sta a:LN_CY0                        ; y, 12.4
    lda a:CAR_LAT, x
    beq @put
    ; ---- off the line: the right of travel here, and the offset along it ---
    ldy a:LN_T1
    lda a:CAR_NDX, x
    jsr fgtl_fmul
    clc
    adc a:CAR_NX, x
    sta a:LN_U0X
    ldy a:LN_T1
    lda a:CAR_NDY, x
    jsr fgtl_fmul
    clc
    adc a:CAR_NY, x
    sta a:LN_U0Y
    lda a:CAR_LAT, x
    .repeat 4
        cmp #$8000
        ror                             ; 8.8 -> sixteenths, keeping the sign
    .endrepeat
    sta a:LN_T0
    ldy a:LN_U0X
    jsr fgtl_smul
    clc
    adc a:LN_CX0
    sta a:LN_CX0
    ldy a:LN_U0Y
    lda a:LN_T0
    jsr fgtl_smul
    clc
    adc a:LN_CY0
    sta a:LN_CY0
@put:
    .a16
    .i16
    lda a:CAR_X, x
    sta a:CAR_OX, x
    lda a:CAR_Y, x
    sta a:CAR_OY, x
    lda a:LN_CX0
    and #15
    asl
    asl
    asl
    asl
    sta a:CAR_FX, x
    lda a:LN_CX0
    lsr
    lsr
    lsr
    lsr
    sta a:CAR_X, x
    lda a:LN_CY0
    and #15
    asl
    asl
    asl
    asl
    sta a:CAR_FY, x
    lda a:LN_CY0
    lsr
    lsr
    lsr
    lsr
    sta a:CAR_Y, x
    ; ---- the heading: the station's, turned toward the next one's ----------
    lda a:CAR_HD, x
    .repeat 4
        cmp #$8000
        ror
    .endrepeat
    ldy a:LN_T1
    jsr fgtl_fmul
    asl
    asl
    asl
    asl
    clc
    adc a:CAR_HH, x
    clc
    adc z:RC_D2                         ; (a maneuver's turn across the road)
    sta a:CAR_H, x
    sta a:CAR_VD, x
    ; ---- the surface: on its line a follower is on the road (the bake checks
    ; every line on the circuit's own map); off it, read it -----------------
    lda a:CAR_LAT, x
    bne :+
    lda #SURF_ROAD
    sta a:CAR_SURF, x
    rts
:   .a16
    .i16
    jmp fgtr_surface

; --- fgtl_rescued: a follower the rescue put back at waypoint CAR_WP ----------
; Back on its own line at that waypoint's station (lines_bake.py's WPST), at
; rest, with nothing running. Not a follower: nothing. In: X = car * 2.
; In/out A16 I16. Clobbers A, Y, the scratch; X kept.
fgtl_rescued:
    .a16
    .i16
    cpx #0
    beq @no
    lda a:US_BAKED
    beq @no
    lda a:CAR_WP, x
    asl
    phx
    tax
    lda f:fgt_lines_bin + FGT_LN_OFF_WPST, x
    plx
    sta a:CAR_ST, x
    stz a:CAR_SF, x
    lda a:CAR_HOME, x
    sta a:CAR_LN, x
    stz a:CAR_LAT, x
    stz a:CAR_MK, x
    stz a:CAR_PASS, x
    stz a:CAR_HIT, x
    lda #$FFFF
    sta a:CAR_CELL, x
    jmp fgtl_station
@no:
    .a16
    .i16
    rts
