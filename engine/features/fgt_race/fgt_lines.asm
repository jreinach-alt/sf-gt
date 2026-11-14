; =============================================================================
; fgt_lines.asm — SUPERFORGE GT: rivals that FOLLOW baked lines (the spike)
; =============================================================================
; Included in the race scope after fgt_race.asm. On a circuit with baked lines
; (FGT_LN_TRACK: tools/fgt/lines_bake.py) a rival does not steer, pedal and
; slide through the physics (fgtr_ai, fgtr_grip, fgtr_speed, fgtr_step, and
; the waypoint search fgtr_track): it FOLLOWS one of the circuit's lines at
; that line's own speed profile, scaled by its car and driver (CAR_AISPD,
; CAR_AITOP) exactly as the steering AI scaled the centre line's. Its state
; is a station (16 texels of centre line) and a fraction of one, the line it
; is on, and how far off that line it is (CAR_LAT). Every other circuit keeps
; the steering AI (US_BAKED = 0).
;
; THE COST is the point of it: per tick a follower on its line does two byte
; multiplies (its point between two stations) and a few adds; once a station
; (every two to four ticks) two more and some table reads; its pace, the
; catch-up and its waypoint are worked out then, not every tick. Off its line
; (a rejoin, a pass) six byte multiplies more. Measured: docs/fgt/
; baked_lines_spike.md.
;
; UNITS. Positions here are 12.4 texels (a world of 4096 texels is exactly
; 16 bits, so the torus wraps by itself); the right of travel is 8.8 (a
; station is 16 texels = 256 sixteenths, so the centre line's chord IS the
; unit forward vector in 8.8); offsets are 8.8 texels (CAR_LAT) or quarter
; texels (the baked lines, a maneuver's size).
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
LN_D0  = US_LS + 28                     ; the line's offset there (quarter texels)
LN_D1  = US_LS + 30
.assert US_LS_SIZE = 32, error, "fgt_lines: state.toml's ls is not sixteen words"
.assert US_LS + US_LS_SIZE <= (1 << 13), error, "fgt_lines: US_LS left the low-RAM mirror"
.assert US_BAKED < (1 << 13), error, "fgt_lines: US_BAKED left the low-RAM mirror"
.assert US_PASSN < (1 << 13), error, "fgt_lines: US_PASSN left the low-RAM mirror"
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
CAR_TGTE  = US_CARS + CF_TGTE * FGT_CAR_STRIDE
CAR_MFROM = US_CARS + CF_MFROM * FGT_CAR_STRIDE
CAR_DD0   = US_CARS + CF_DD0 * FGT_CAR_STRIDE
CAR_DDD   = US_CARS + CF_DDD * FGT_CAR_STRIDE
CAR_FOL   = US_CARS + CF_FOL * FGT_CAR_STRIDE
FGTL_CX = fgt_lines_bin + FGT_LN_OFF_CX
FGTL_CY = fgt_lines_bin + FGT_LN_OFF_CY
FGTL_CH = fgt_lines_bin + FGT_LN_OFF_CH
FGTL_STWP = fgt_lines_bin + FGT_LN_OFF_STWP
FGTL_CURVE = fgt_lines_bin + FGT_LN_OFF_CURVE
FGTL_SLOPE = fgt_lines_bin + FGT_LN_OFF_SLOPE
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
                                        ; either side; lines_bake.py checks
                                        ; GRAND CIRCUIT has no barrier that near)
FGT_LN_FAST = 4 * 256                   ; at this speed and over a rejoin is GENTLE,
                                        ; under it FIRM (lines_bake.py MAN_FAST)
FGT_LN_PASS_DV = 16                     ; 8.8: a follower passes a car on its line
                                        ; only when its own pace is at least this
                                        ; much over that car's speed
FGT_LN_PASS_WIN = 20                    ; ...and the lines stay apart for this many
                                        ; cells ahead (lines_bake.py's window)
FGT_LN_ABORT = 8                        ; still not by with this few cells of
                                        ; window left: it drops back behind
FGT_LN_YIELD = 256                      ; ...at the passed car's speed less this
FGT_LN_CRAWL = 384                      ; ...but never slower than this (8.8)
FGT_LN_NEAR = 64                        ; texels: no pass begins with the player
                                        ; this near
FGT_LN_SEP = 14 * 16                    ; 1/16 texel: two cars nearer than this
                                        ; across the road share a strip of it (a
                                        ; car is 18 texels; boxes of 9 either way)
FGT_LN_CLOSE = 64                       ; 8.8: following a car only a station
                                        ; ahead, this much under its speed
FL_ON    = 1                            ; CAR_FOL: following (| that car * 2)
FL_CLOSE = 16                           ; ...a station behind it
PS_ON    = 1                            ; CAR_PASS: a pass (| the passed car * 2)
PS_HOME  = 64                           ; ...on its way back to its own line
PS_YIELD = 128                          ; ...dropping back behind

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
; per line: where its offsets, speeds and passing bytes start in the blob
fgtl_doff:
    .word FGT_LN_OFF_D0, FGT_LN_OFF_D1, FGT_LN_OFF_D2, FGT_LN_OFF_D3
fgtl_voff:
    .word FGT_LN_OFF_V0, FGT_LN_OFF_V1, FGT_LN_OFF_V2, FGT_LN_OFF_V3
fgtl_poff:
    .word FGT_LN_OFF_P0, FGT_LN_OFF_P1, FGT_LN_OFF_P2, FGT_LN_OFF_P3
.assert FGT_LN_NL = 4, error, "fgt_lines: fgtl_doff / fgtl_voff list four lines"

; --- fgtl_ufrac: (u * RC_T) >> 8 for an unsigned u < 512 --------------------
; RC_T is a fraction run, 0..255. In: A = u. Out: A. In/out A16 I16.
; Clobbers RC_ACC; X, Y kept.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep);
; the A8 read of RDMPYH is the product's high byte, masked in A16.
fgtl_ufrac:
    .a16
    .i16
    sta z:RC_ACC
    sep #$20
    .a8
    sta a:$4202                         ; u's low byte
    lda z:RC_T
    sta a:$4203                         ; * f
    lda z:RC_ACC + 1                    ; (u's bit 8, while the product forms)
    lsr
    nop
    lda a:$4217                         ; (lo * f) >> 8
    rep #$20
    .a16
    and #255
    bcc :+
    clc
    adc z:RC_T                          ; + 256 * f >> 8
:   .a16
    .i16
    rts

; --- fgtl_lerp: (d * RC_T) >> 8 for a signed d, |d| < 512 --------------------
; Rounds toward zero (fgtl_fmul's rule). In: A = d. Out: A. In/out A16 I16.
; Clobbers RC_ACC; X, Y kept.
fgtl_lerp:
    .a16
    .i16
    cmp #$8000
    bcc fgtl_ufrac
    eor #$FFFF
    inc a
    jsr fgtl_ufrac
    eor #$FFFF
    inc a
    rts

; --- fgtl_dn: an offset across the road as a world step ---------------------
; (|d| * |n|) >> 6, signed: d in quarter texels (|d| <= 127), n a right-of-
; travel component (8.8, |n| <= 256); the step in sixteenths of a texel.
; One byte multiply. In: A = d, Y = n. Out: A. In/out A16 I16. Clobbers Y,
; RC_MAG, RC_SGN; X kept.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep).
fgtl_dn:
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
    lda z:RC_MAG                        ; |n| = 1.0: |d| quarter texels
    asl
    asl
    bra @sign
:   .a16
    .i16
    sep #$20
    .a8
    sta a:$4202                         ; |n|
    lda z:RC_MAG
    sta a:$4203                         ; * |d|
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    .repeat 6
        lsr
    .endrepeat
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

; --- fgtl_qmul: (q * c) >> s for a signed q (|q| <= 127) and c 0..255 --------
; The maneuver's two products: its offset (q quarter texels, c the curve, >>
; 2: 8.8 texels) and its heading (q its steepest turn / 8, c the slope, >> 8,
; then * 8). In: A = q, Y = c, X kept; the shift is the caller's (it gets the
; 16-bit product |q| * c, signed). Out: A. In/out A16 I16. Clobbers Y,
; RC_SGN.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep);
; `tya` in it moves c's low byte, which is all of it.
fgtl_qmul:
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
    sep #$20
    .a8
    sta a:$4202                         ; |q|
    tya
    sta a:$4203                         ; * c
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    ldy z:RC_SGN
    beq :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    rts

; --- fgtl_m16: (a * c) >> 8 for a signed a (|a| < 32768) and c 0..255 --------
; Rounds toward zero. In: A = a, Y = c. Out: A. In/out A16 I16. Clobbers Y,
; RC_MAG, RC_SGN, RC_ACC; X kept. (Race setup and the pace: not per tick.)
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

; --- fgtl_arm: the per-circuit switch, and each follower on its grid slot ---
; Called by fgtr_arm once every car is on the grid. On a circuit without
; baked lines US_BAKED stays 0 and nothing else is touched (the follower
; fields are not read there: US_BAKED gates every use).
; In/out A16 I16. Clobbers A, X, Y and the scratch.
;
; CONTRACT fgtl_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK; the cars on the grid (fgtr_arm)
;   out:      US_BAKED, US_PASSN; on a baked circuit every rival's follower fields
;   clobbers: A, X, Y, N, Z, C, V, US_LS, the RC multiply scratch
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     rts
fgtl_arm:
    .a16
    .i16
    stz a:US_BAKED
    stz a:US_PASSN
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
    stz a:CAR_MK, x                     ; (fgtr_arm clears the steering
    stz a:CAR_MP, x                     ;  fields only: these are a race's
    stz a:CAR_PASS, x                   ;  leftovers until set here)
    stz a:CAR_HIT, x
    stz a:CAR_MFROM, x
    stz a:CAR_FOL, x
    lda #$FFFF
    sta a:CAR_CELL, x                   ; (no pace worked out yet)
    jsr fgtl_station
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcc @car
    rts

; --- fgtl_station: a follower's line at its station, from scratch ------------
; (Race setup, a rescue, a change of line.) The line's point at station i and
; the right of travel there, then on as fgtl_step: the way to station i + 1.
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
    lda f:FGTL_CX + 0, x
    sta a:LN_CX0
    lda f:FGTL_CY + 0, x
    sta a:LN_CY0
    txa
    lsr
    jsr fgtl_dread                      ; D[i] (LN_D0), X = car
    lda #0
    sec
    sbc a:LN_U0Y
    sta a:CAR_NX, x                     ; right of travel at i: (-fy, fx)
    lda a:LN_U0X
    sta a:CAR_NY, x
    lda a:CAR_NX, x
    tay
    lda a:LN_D0
    jsr fgtl_dn
    clc
    adc a:LN_CX0
    sta a:CAR_QX, x                     ; the line's point at i
    ldy a:LN_U0X
    lda a:LN_D0
    jsr fgtl_dn
    clc
    adc a:LN_CY0
    sta a:CAR_QY, x
    bra fgtl_step1

; TICK: ok — a step from one station of the line to the next (16 texels of road), not a step of time
; --- fgtl_step: a follower has run into its next station ---------------------
; The point and right of travel it was heading for are now its own (exactly:
; the next station's were worked out the same way); the next ones come from
; the centre line at i + 1 and i + 2 and the line's offset at i + 1 (one
; byte multiply an axis). Then the heading, the pace and the waypoint.
; In: X = car * 2, CAR_ST the new station. In/out A16 I16. Clobbers A, Y, the
; scratch and the multiply scratch; X kept.
fgtl_step:
    .a16
    .i16
    stx a:LN_CAR
    lda a:CAR_QX, x
    clc
    adc a:CAR_QDX, x
    sta a:CAR_QX, x
    lda a:CAR_QY, x
    clc
    adc a:CAR_QDY, x
    sta a:CAR_QY, x
    lda a:CAR_NX, x
    clc
    adc a:CAR_NDX, x
    sta a:CAR_NX, x
    lda a:CAR_NY, x
    clc
    adc a:CAR_NDY, x
    sta a:CAR_NY, x
    lda a:CAR_LN, x
    sta a:LN_L
fgtl_step1:
    .a16
    .i16
    lda a:CAR_ST, x
    asl
    tax                                 ; X = 2i
    lda f:FGTL_CX + 2, x
    sta a:LN_CX1
    lda f:FGTL_CY + 2, x
    sta a:LN_CY1
    lda f:FGTL_CX + 4, x
    sec
    sbc a:LN_CX1
    sta a:LN_U1X                        ; forward at i + 1
    lda f:FGTL_CY + 4, x
    sec
    sbc a:LN_CY1
    sta a:LN_U1Y
    txa
    lsr
    tax
    lda f:FGTL_CH, x                    ; CH[i], CH[i + 1]
    pha
    and #255
    sta a:LN_H0
    pla
    xba
    and #255
    sta a:LN_H1
    txa
    jsr fgtl_dread                      ; D[i], D[i + 1]; X = car
    ; ---- the right of travel at i + 1, and the change to it -----------------
    lda #0
    sec
    sbc a:LN_U1Y
    sta a:LN_T0                         ; (its x)
    sec
    sbc a:CAR_NX, x
    sta a:CAR_NDX, x
    lda a:LN_U1X
    sec
    sbc a:CAR_NY, x
    sta a:CAR_NDY, x
    ; ---- the line's point at i + 1, and the way to it -----------------------
    ldy a:LN_T0
    lda a:LN_D1
    jsr fgtl_dn
    clc
    adc a:LN_CX1
    sec
    sbc a:CAR_QX, x
    sta a:CAR_QDX, x
    ldy a:LN_U1X
    lda a:LN_D1
    jsr fgtl_dn
    clc
    adc a:LN_CY1
    sec
    sbc a:CAR_QY, x
    sta a:CAR_QDY, x
    ; ---- the heading: the centre's, turned by the line's drift across it
    ; (atan(dD / 16 texels) ~ dD quarter texels * 163 heading units), and the
    ; centre's turn to the next station ---------------------------------------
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
    sta a:LN_T1                         ; * 2
    asl
    asl
    asl
    asl
    asl                                 ; * 64
    clc
    adc a:LN_T1
    sta a:LN_T1                         ; * 66
    asl                                 ; * 132 ... (+ * 31 below)
    clc
    adc a:LN_T0                         ; * 133
    sta a:LN_T1
    lda a:LN_T0
    asl
    asl
    asl
    asl
    asl                                 ; * 32
    sec
    sbc a:LN_T0                         ; * 31
    clc
    adc a:LN_T1                         ; * 164 (~ 163)
    sta a:LN_T1
    lda a:LN_H0
    xba
    and #$FF00
    clc
    adc a:LN_T1
    sta a:CAR_HH, x
    lda a:LN_D0
    asl
    asl
    sta a:CAR_D16, x                    ; (the line's offset here, sixteenths)
    ; ---- a change of line running: the old line's offset from the new ------
    lda a:CAR_MFROM, x
    beq :+
    jsr fgtl_ddiff
:   .a16
    .i16
    jsr fgtl_pace
    jmp fgtl_wp

; --- fgtl_dread: the line's offsets at a station and the next ---------------
; In: A = i, LN_L = the line, LN_CAR = car * 2. Out: LN_D0 = D[i], LN_D1 =
; D[i + 1] (signed quarter texels); X = the car. In/out A16 I16. Clobbers A, Y.
fgtl_dread:
    .a16
    .i16
    tax
    lda a:LN_L
    asl
    tay
    txa
    clc
    adc a:fgtl_doff, y
    tax
    lda f:fgt_lines_bin, x              ; D[i], D[i + 1]
    pha
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sta a:LN_D0
    pla
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sta a:LN_D1
    ldx a:LN_CAR
    rts

; --- fgtl_ddiff: the old line less the new, at this station and the next ----
; A follower changing line (CAR_MFROM = the old line + 1) is carried across
; between the two lines as they are here, not as they were where it began
; (lines can close up or cross: a fixed offset off the new line put a car on
; the grass where they did — the first build's two off-road ticks a race).
; In: X = car * 2, LN_D0 / LN_D1 the new line's offsets. Out: CAR_DD0 =
; old - new at i (quarter texels), CAR_DDD = its change to i + 1. In/out
; A16 I16. Clobbers A, Y, LN_T0; X kept.
fgtl_ddiff:
    .a16
    .i16
    lda a:CAR_MFROM, x
    dec a
    asl
    tay
    lda a:CAR_ST, x
    clc
    adc a:fgtl_doff, y
    phx
    tax
    lda f:fgt_lines_bin, x              ; the old line's D[i], D[i + 1]
    plx
    pha
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sec
    sbc a:LN_D0
    sta a:CAR_DD0, x
    pla
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sec
    sbc a:LN_D1
    sec
    sbc a:CAR_DD0, x
    sta a:CAR_DDD, x
    rts

; --- fgtl_pace: the line's pace for this car here, and the catch-up ---------
; CAR_TGT, when the cell or the line changed: the cell's speed code times the
; car's AISPD, never past its AITOP (fgtr_ai's arithmetic, on the line's own
; code). CAR_TGTE: that, eased as fgtr_ai eases a rival well ahead of the
; player (once a station: the waypoint gap moves no faster), and under the
; passed car's speed while dropping back from a pass.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, LN_T0, RC_T; X kept.
fgtl_pace:
    .a16
    .i16
    lda a:CAR_ST, x
    lsr
    sta a:LN_T0                         ; the cell
    lda a:CAR_LN, x
    xba
    asl                                 ; line * 512
    ora a:LN_T0
    cmp a:CAR_CELL, x
    beq @eased
    sta a:CAR_CELL, x
    lda a:CAR_LN, x
    asl
    tay
    lda a:fgtl_voff, y
    clc
    adc a:LN_T0
    phx
    tax
    lda f:fgt_lines_bin, x
    plx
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
@eased:
    .a16
    .i16
    lda a:CAR_TGT, x
    sta z:RC_T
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
    lda z:RC_T
    sta a:CAR_TGTE, x
    rts

; --- fgtl_wp: the waypoint a follower's station has reached ------------------
; fgtr_track's job for a follower, from the bake's station -> waypoint table
; (the last waypoint within FGT_WP_REACH of the station along the lap, as
; fgtr_track's box finds it): only ever forward; past the last one, a lap.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y; X kept.
fgtl_wp:
    .a16
    .i16
    lda a:CAR_ST, x
    asl
    phx
    tax
    lda f:FGTL_STWP, x
    plx
    tay                                 ; the station's waypoint
    sec
    sbc a:CAR_WP, x
    beq @same
    bpl :+
    clc
    adc z:RC_PATHN
:   .a16
    .i16
    cmp #FGT_SEEK_LOOK                  ; (forward, and not far: a rescue or
    bcs @same                           ;  the grid's start behind the line)
    tya
    cmp a:CAR_WP, x
    sta a:CAR_WP, x
    bcs :+
    inc a:CAR_LAP, x                    ; wrapped: over the line
:   .a16
    .i16
    stz a:CAR_LOST, x
    lda #(FGT_PROG_BIAS - FGT_WP_REACH)
    sta a:CAR_PROG, x                   ; (fgtr_track's: just arrived)
@same:
    .a16
    .i16
    rts

; --- fgtl_car: a follower's tick, and the rescue's backstop ------------------
; (fgtr_car's rival on a baked circuit.) The rescue (fgtr_rescue: on the
; throttle and going nowhere) is kept as a backstop on the car's turn, one
; tick in four; a follower moves whenever its speed does, so it has never
; been needed. In: RC_CAR = X = car * 2, RC_BAND. In/out A16 I16. Clobbers
; A, Y, the scratch; X kept.
fgtl_car:
    .a16
    .i16
    FGT_PROF5 9
    jsr fgtl_tick
    ldx z:RC_CAR
    FGT_PROF5 10
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    cmp #2
    bne :+
    jsr fgtr_rescue
:   .a16
    .i16
    FGT_PROF5 12
    rts

; TICK: ok — one race tick is 1/60 s on either console: a PAL machine runs a sixth tick in every fifth frame (scenes/race.asm)
; --- fgtl_tick: a follower's tick --------------------------------------------
; Its speed toward its pace (CAR_TGTE, set once a station by fgtl_pace), the
; run along the line (a station step: fgtl_step), a maneuver, a rejoin or a
; pass to look at, and the car put where that says.
; In: RC_CAR = X = car * 2, RC_BAND set (fgtr_car). In/out A16 I16. Clobbers
; A, Y, the scratch; X kept.
;
; CONTRACT fgtl_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = RC_CAR = car * 2 (a rival), RC_BAND
;   out:      the car's speed, controls, run, offset, position, heading and surface
;   clobbers: A, Y, N, Z, C, V, US_LS, RC_T, RC_D2, the RC multiply scratch; X kept
;   assumes:  fgtl_arm has set the car up (US_BAKED)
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
    ; ---- the speed: under the pace the car's own pull (fgtr_speed's
    ; throttle: its row for its speed band, halved off the road); over it,
    ; down at FGT_LN_DECEL to the pace and no further ------------------------
    lda a:CAR_TGTE, x
    sta z:RC_D1                         ; the pace, or the car followed's speed
    ; ---- dropping back from a pass: under the passed car's speed, but never
    ; under FGT_LN_CRAWL (a car it yields to may be held by it in turn: two
    ; cars each matching the other's speed came to a stop, found in the
    ; spike's passing scenario) ----------------------------------------------
    lda a:CAR_PASS, x
    and #PS_YIELD
    beq @fol
    lda a:CAR_PASS, x
    and #$0E
    tay
    lda a:CAR_SPD, y
    sec
    sbc #FGT_LN_YIELD
    bcc :+
    cmp #FGT_LN_CRAWL
    bcs :++
:   .a16
    .i16
    lda #FGT_LN_CRAWL
:   .a16
    .i16
    cmp z:RC_D1
    bcs @fol
    sta z:RC_D1
@fol:
    .a16
    .i16
    lda a:CAR_FOL, x
    beq @tgt
    pha
    and #$0E
    tay
    pla
    and #FL_CLOSE
    beq :+
    lda a:CAR_SPD, y
    sec
    sbc #FGT_LN_CLOSE
    bcs :++
    lda #0
    bra :++
:   .a16
    .i16
    lda a:CAR_SPD, y
:   .a16
    .i16
    cmp z:RC_D1
    bcs @tgt
    sta z:RC_D1
@tgt:
    .a16
    .i16
    lda a:CAR_SPD, x
    cmp z:RC_D1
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
    cmp z:RC_D1
    bcc :+
    lda z:RC_D1
:   .a16
    .i16
    sta a:CAR_SPD, x
    lda #CTL_GAS
    sta a:CAR_CTL, x
    bra @surf
@over:
    .a16
    .i16
    ; (the brake lamps when well over the UNEASED pace: easing alone coasts,
    ; as fgtr_ai's rule)
    ldy #0
    sec
    sbc a:CAR_TGT, x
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
    cmp z:RC_D1
    bcs :++
:   .a16
    .i16
    lda z:RC_D1
:   .a16
    .i16
    sta a:CAR_SPD, x
@surf:
    .a16
    .i16
    ; ---- grass and sand drag as they drag every car (fgtr_speed); only a
    ; follower knocked off its line can be on them --------------------------
    ldy a:CAR_SURF, x
    cpy #SURF_GRASS
    bcc @run
    lda a:CAR_SPD, x
    cpy #SURF_GRASS
    bne :+
    cmp #FGT_GRASS_CAP
    bcc @run
    sbc #FGT_GRASS_DRAG
    sta a:CAR_SPD, x
    bra @run
:   .a16
    .i16
    cpy #SURF_SAND
    bne @run
    cmp #FGT_SAND_CAP
    bcc @run
    sbc #FGT_SAND_DRAG
    sta a:CAR_SPD, x
@run:
    .a16
    .i16
    FGT_PROF5 13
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
    jsr fgtl_step
    FGT_PROF5 14
    bra @moves
@same:
    .a16
    .i16
    sta a:CAR_SF, x
@moves:
    .a16
    .i16
    lda a:CAR_SF, x
    lsr
    lsr
    lsr
    lsr
    sta z:RC_T                          ; f, 0..255: this tick's fraction
    ; ---- a maneuver running; or off its line and free of contact, a rejoin;
    ; or on it, on this car's turn (one tick in four), a pass to begin or end
    stz z:RC_D2                         ; (the maneuver's heading: none)
    lda a:CAR_MK, x
    bne @man
    lda a:CAR_HIT, x
    bne @put                            ; (held where a contact put it)
    lda a:CAR_LAT, x
    bne @rej
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @put
    jsr fgtl_pass
    lda a:CAR_LAT, x
    beq @put
@rej:
    .a16
    .i16
    jsr fgtl_rejoin
@man:
    .a16
    .i16
    jsr fgtl_f
    jsr fgtl_maneuver
@put:
    .a16
    .i16
    FGT_PROF5 15
    jsr fgtl_f
    jmp fgtl_place

; --- fgtl_f: RC_T = the fraction of its station a follower has run, 0..255 --
; In: X = car * 2. In/out A16 I16. Clobbers A; X, Y kept.
fgtl_f:
    .a16
    .i16
    lda a:CAR_SF, x
    lsr
    lsr
    lsr
    lsr
    sta z:RC_T
    rts

; --- fgtl_place: put a follower where its run along its line says -----------
; The line's point at the station plus the way to the next one times the
; fraction run (RC_T): a byte multiply an axis. Off the line, plus CAR_LAT
; (as quarter texels) along the right of travel there: four more. Writes the
; old position, the new one (whole texels and the fraction), the heading
; (the station's, a quarter of the way to the next's at a time, plus a
; maneuver's turn RC_D2) and the surface.
; In: X = car * 2, RC_T = f, RC_D2. In/out A16 I16. Clobbers A, Y, the
; scratch; X kept.
fgtl_place:
    .a16
    .i16
    lda a:CAR_QDX, x
    jsr fgtl_lerp
    clc
    adc a:CAR_QX, x
    sta a:LN_CX0                        ; x, 12.4
    lda a:CAR_QDY, x
    jsr fgtl_lerp
    clc
    adc a:CAR_QY, x
    sta a:LN_CY0                        ; y, 12.4
    lda a:CAR_LAT, x
    beq @put
    ; ---- off the line: the right of travel here, and the offset along it ---
    cmp #$8000                          ; LAT -> quarter texels, kept signed,
    ror                                 ; no more than 127 either way
    cmp #$8000
    ror
    cmp #$8000
    ror
    cmp #$8000
    ror
    cmp #$8000
    ror
    cmp #$8000
    ror
    sta a:LN_T0
    lda a:CAR_NDX, x
    jsr fgtl_lerp
    clc
    adc a:CAR_NX, x
    tay
    lda a:LN_T0
    jsr fgtl_dn
    clc
    adc a:LN_CX0
    sta a:LN_CX0
    lda a:CAR_NDY, x
    jsr fgtl_lerp
    clc
    adc a:CAR_NY, x
    tay
    lda a:LN_T0
    jsr fgtl_dn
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
    ; ---- the heading: the station's, and a quarter of the turn to the next
    ; station's for each quarter of the way run (the sprite has 64 views a
    ; turn: finer would not show) ---------------------------------------------
    lda a:CAR_HD, x
    cmp #$8000
    ror
    cmp #$8000
    ror                                 ; a quarter of the turn
    sta a:LN_T1
    lda z:RC_T
    and #$C0
    beq @h
    cmp #$80
    bcc @h1
    beq @h2
    lda a:LN_T1                         ; three quarters
    asl
    clc
    adc a:LN_T1
    bra @h
@h2:
    .a16
    .i16
    lda a:LN_T1
    asl
    bra @h
@h1:
    .a16
    .i16
    lda a:LN_T1
@h:
    .a16
    .i16
    clc
    adc a:CAR_HH, x
    clc
    adc z:RC_D2                         ; (a maneuver's turn across the road)
    sta a:CAR_H, x
    sta a:CAR_VD, x
    ; ---- the surface: on its line a follower is on the road (the bake checks
    ; every line on the circuit's own floor); off it, read it ---------------
    lda a:CAR_LAT, x
    bne :+
    lda #SURF_ROAD
    sta a:CAR_SURF, x
    rts
:   .a16
    .i16
    jmp fgtr_surface

; --- fgtl_rejoin: begin the maneuver back onto the line ----------------------
; The library is one S-curve, (1 + cos pi x) / 2, run over 64, 128, 256 or
; 512 texels: the shortest whose steepest slope across the road (pi M / 2
; run, M the offset) is within the limit for the car's speed — GENTLE at
; FGT_LN_FAST and over, FIRM under, and FIRM for a pass's moves (lines_bake.py
; run_for: the two tables indexed by |M| in quarter texels). The car keeps its
; pace through it. In: X = car * 2, CAR_LAT non-zero. In/out A16 I16.
; Clobbers A, Y, LN_T0; X kept.
fgtl_rejoin:
    .a16
    .i16
    lda a:CAR_LAT, x
    .repeat 6
        cmp #$8000
        ror                             ; quarter texels, signed
    .endrepeat
    sta a:CAR_ML0, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #128
    bcc :+
    lda #127
:   .a16
    .i16
    sta a:LN_T0                         ; |M|
    ldy #FGT_LN_OFF_RUN_FIRM
    lda a:CAR_PASS, x                   ; (a pass's moves are FIRM)
    bne :+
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
    ; ---- its steepest turn, as an eighth of 65536ths: |M| * 4096 >> run >> 3
    ; (atan of pi M / 2 run in heading units) = |M| << (9 - run) --------------
    eor #$FFFF
    sec
    adc #9                              ; 9 - run (0..3)
    tay
    lda a:LN_T0
    cpy #0
    beq :++
:   .a16
    .i16
    asl
    dey
    bne :-
:   .a16
    .i16
    cmp #256                            ; (a byte for the multiplier: within
    bcc :+                              ;  the slope limits it is at most 170)
    lda #255
:   .a16
    .i16
    sta a:CAR_MHA, x
    rts

; --- fgtl_maneuver: a step of the running maneuver ---------------------------
; The run done advances by the car's speed; the offset is the size times the
; curve there (one byte multiply), and the heading turns by the steepest turn
; times the curve's slope there, toward the line (one more). A change of line
; takes its size from the two lines here (CAR_DD0 + CAR_DDD * f: they move);
; a rejoin from where it began (CAR_ML0). Done, the car is on its line.
; In: X = car * 2, CAR_MK non-zero, RC_T = f. Out: CAR_LAT; RC_D2 = the
; heading offset (65536ths). In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1, the
; multiply scratch; X kept.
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
    stz a:CAR_MFROM, x
    lda a:CAR_PASS, x
    and #PS_HOME
    beq @done
    stz a:CAR_PASS, x                   ; a pass, done and home
    inc a:US_PASSN
@done:
    .a16
    .i16
    rts
:   .a16
    .i16
    ; ---- the size: the two lines' gap here, or where the rejoin began -------
    lda a:CAR_MFROM, x
    beq :+
    lda a:CAR_DDD, x
    jsr fgtl_lerp
    clc
    adc a:CAR_DD0, x
    sta a:CAR_ML0, x
:   .a16
    .i16
    ldy a:LN_T0
    phx
    tyx
    lda f:FGTL_SLOPE, x
    and #255
    sta a:LN_T1                         ; the slope's shape here
    lda f:FGTL_CURVE, x
    plx
    and #255
    tay
    lda a:CAR_ML0, x
    jsr fgtl_qmul                       ; size * curve (quarter texels * 256)
    cmp #$8000
    ror
    cmp #$8000
    ror                                 ; >> 2: 8.8 texels
    sta a:CAR_LAT, x
    ldy a:LN_T1
    lda a:CAR_MHA, x
    jsr fgtl_qmul                       ; the turn * the slope
    xba
    and #255
    asl
    asl
    asl                                 ; >> 8, * 8: 65536ths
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
; a maneuver running is dropped (and a change of line becomes a rejoin onto
; the new one), and the car is held there FGT_LN_HIT ticks before it begins
; to rejoin. The push along the road is left to the speeds meeting
; (fgtr_collide). Not a follower (the player, or a circuit without baked
; lines): nothing. In: X = car * 2. In/out A16 I16. Clobbers A; X, Y kept.
;
; CONTRACT fgtl_px
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward +x by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_MFROM, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0, LN_T1; X, Y kept
;   assumes:  fgtl_arm has run this race (US_BAKED)
;   tail:     bra fgtl_bump
fgtl_px:
    .a16
    .i16
    lda #0                              ; (+x: the push's code; the right of
    bra fgtl_bump                       ;  travel is read only for a follower)
;
; CONTRACT fgtl_mx
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward -x by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_MFROM, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0, LN_T1; X, Y kept
;   assumes:  fgtl_arm has run this race (US_BAKED)
;   tail:     bra fgtl_bump
fgtl_mx:
    .a16
    .i16
    lda #2                              ; (-x)
    bra fgtl_bump
;
; CONTRACT fgtl_py
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward +y by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_MFROM, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0, LN_T1; X, Y kept
;   assumes:  fgtl_arm has run this race (US_BAKED)
;   tail:     bra fgtl_bump
fgtl_py:
    .a16
    .i16
    lda #4                              ; (+y)
    bra fgtl_bump
;
; CONTRACT fgtl_my
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward -y by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_MFROM, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0, LN_T1; X, Y kept
;   assumes:  fgtl_arm has run this race (US_BAKED)
;   tail:     falls into fgtl_bump
fgtl_my:
    .a16
    .i16
    lda #6                              ; (-y)
fgtl_bump:
    .a16
    .i16
    cpx #0
    beq @no
    sta a:LN_T0                         ; the push: 0 +x, 2 -x, 4 +y, 6 -y
    lda a:US_BAKED
    beq @no                             ; (not a follower: its follower fields
    lda a:LN_T0                         ;  are a previous race's, never read —
    cmp #4                              ;  the frontend's uninitialised-read
    bcs :+                              ;  check caught the first build reading
    lda a:CAR_NX, x                     ;  them here on SUNSET BAY)
    bra :++
:   .a16
    .i16
    lda a:CAR_NY, x
:   .a16
    .i16
    sta a:LN_T1                         ; the push across the road, 8.8
    lda a:LN_T0
    and #2
    beq :+
    lda #0
    sec
    sbc a:LN_T1
    sta a:LN_T1
:   .a16
    .i16
    lda a:LN_T1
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
    stz a:CAR_MFROM, x
    stz a:CAR_FOL, x
    lda #FGT_LN_HIT
    sta a:CAR_HIT, x
@no:
    .a16
    .i16
    rts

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
    stz a:CAR_MFROM, x
    stz a:CAR_PASS, x
    stz a:CAR_HIT, x
    lda #$FFFF
    sta a:CAR_CELL, x
    jmp fgtl_station
@no:
    .a16
    .i16
    rts

; --- fgtl_dat: a line's offset where the car is ------------------------------
; In: A = the line, X = car * 2, RC_T = f. Out: A = the line's offset at the
; car's station and fraction, 1/16 texel. In/out A16 I16. Clobbers Y, LN_T0,
; LN_T1, RC_ACC; X kept.
fgtl_dat:
    .a16
    .i16
    asl
    tay
    lda a:fgtl_doff, y
    clc
    adc a:CAR_ST, x
    phx
    tax
    lda f:fgt_lines_bin, x              ; D[i], D[i + 1]
    plx
    sta a:LN_T0
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    asl
    asl
    sta a:LN_T1                         ; D[i], 1/16 texel
    lda a:LN_T0
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    asl
    asl
    sec
    sbc a:LN_T1                         ; D[i + 1] - D[i]
    jsr fgtl_lerp
    clc
    adc a:LN_T1
    rts

; --- fgtl_switch: move follower X onto line A, where it is ------------------
; The car does not move: its offset from the new line becomes the old line's
; offset less the new one's (fgtl_dat, both where it is), CAR_MFROM remembers
; the old line, and fgtl_rejoin carries it across between the two
; (fgtl_maneuver). In: A = the new line, X = car * 2, RC_T = f. In/out A16
; I16. Clobbers A, Y, the scratch, RC_T, the multiply scratch; X kept.
; WIDTH-RISK: the stack holds the new line, a word (A16 throughout); the one
; push is pulled on the one path out.
fgtl_switch:
    .a16
    .i16
    pha                                 ; [new line]
    lda a:CAR_LN, x
    jsr fgtl_dat
    sta a:LN_CY1                        ; the old line here
    lda 1, s
    jsr fgtl_dat
    eor #$FFFF
    sec
    adc a:LN_CY1                        ; old - new, 1/16 texel
    .repeat 4
        asl
    .endrepeat
    clc
    adc a:CAR_LAT, x
    sta a:CAR_LAT, x
    lda a:CAR_LN, x
    inc a
    sta a:CAR_MFROM, x                  ; (the old line + 1)
    pla
    sta a:CAR_LN, x
    stz a:CAR_MK, x
    lda #$FFFF
    sta a:CAR_CELL, x
    jmp fgtl_station

; --- fgtl_gap: Y's station less X's, the short way round the lap ------------
; In: X, Y = car * 2. Out: A = signed stations (+ = Y ahead), flags from it.
; In/out A16 I16. Clobbers nothing else.
fgtl_gap:
    .a16
    .i16
    lda a:CAR_ST, y
    sec
    sbc a:CAR_ST, x
    bmi @neg
    cmp #(FGT_LN_S / 2)
    bcc @out
    sec
    sbc #FGT_LN_S
    rts
@neg:
    .a16
    .i16
    cmp #.loword(-(FGT_LN_S / 2))
    bcs @out
    clc
    adc #FGT_LN_S
@out:
    .a16
    .i16
    ora #0                              ; (the flags from the result)
    rts

; --- fgtl_across: where follower Y is across the road -----------------------
; Its line's offset at its station plus its own offset from the line, in
; sixteenths of a texel (+ = right of travel). Coarse (the line's at the
; station, not between stations), enough to tell whether two cars share a
; strip of road. In: Y = car * 2. Out: A. In/out A16 I16. Clobbers nothing else.
fgtl_across:
    .a16
    .i16
    lda a:CAR_LAT, y
    .repeat 4
        cmp #$8000
        ror
    .endrepeat
    clc
    adc a:CAR_D16, y
    rts

; --- fgtl_clear: is the strip of road at offset A free beside follower X? ---
; No other follower within FGT_LN_SEP of that offset (fgtl_across) from three
; stations behind X to five ahead. In: A = the offset (1/16 texel), X = car *
; 2. Out: C set = clear. In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1,
; LN_CAR; X kept.
fgtl_clear:
    .a16
    .i16
    sta a:LN_T0
    stx a:LN_CAR
    ldy #2
@k:
    .a16
    .i16
    cpy a:LN_CAR
    beq @nk
    jsr fgtl_gap
    clc
    adc #3
    cmp #(3 + 5 + 1)
    bcs @nk
    jsr fgtl_across
    sec
    sbc a:LN_T0
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs @nk
    clc                                 ; (someone there)
    rts
@nk:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @k
    sec
    rts

; --- fgtl_window: the passing byte for follower X's line and cell -----------
; In: X = car * 2. Out: A = window cells * 4 + the line to pass on. In/out
; A16 I16. Clobbers Y; X kept.
fgtl_window:
    .a16
    .i16
    lda a:CAR_LN, x
    asl
    tay
    lda a:CAR_ST, x
    lsr
    clc
    adc a:fgtl_poff, y
    phx
    tax
    lda f:fgt_lines_bin, x
    plx
    and #255
    rts

; --- fgtl_pass: who is in the way, and a pass to begin or carry on with -----
; ON ITS OWN LINE: the nearest follower one to three stations ahead in the
; same strip of road (fgtl_across: within FGT_LN_SEP, whatever its line). If
; this car's pace is not FGT_LN_PASS_DV over that car's speed, it FOLLOWS it
; (CAR_FOL: fgtl_tick holds it to that car's speed, and a little under when
; it is only a station behind). If it is quicker it passes — when the lines
; stay apart for FGT_LN_PASS_WIN cells here (lines_bake.py: the line to pass
; on and the window, per cell), that line's strip is clear and clear of the
; slower car, and the player is not within FGT_LN_NEAR: it moves onto the
; other line (fgtl_switch; the rejoin carries it across). Otherwise it
; follows. PASSING: three stations clear ahead of the passed car and its own
; line's strip clear, back onto it (PS_HOME; done when the rejoin ends). Not
; by with fewer than FGT_LN_ABORT cells of window left, it drops back
; (PS_YIELD: fgtl_pace) and goes home behind.
; In: X = car * 2, on its line (CAR_LAT 0, no maneuver), RC_T = f. In/out
; A16 I16. Clobbers A, Y, the scratch, RC_T, the multiply scratch; X kept.
fgtl_pass:
    .a16
    .i16
    lda a:CAR_PASS, x
    beq @look
    jmp @passing
@look:
    .a16
    .i16
    lda #4
    sta a:LN_T0                         ; the nearest gap so far (1..3)
    stz a:LN_U0X                        ; ...and whose (0: nobody)
    stx a:LN_CAR
    ldy a:LN_CAR
    jsr fgtl_across
    sta a:LN_U0Y                        ; this car across the road
    ldy #2
@j:
    .a16
    .i16
    cpy a:LN_CAR
    beq @nj
    lda a:CAR_PASS, y                   ; (passing this car: not in its way —
    and #$0F                            ;  it is the one to give way)
    dec a
    cmp a:LN_CAR
    beq @nj
    jsr fgtl_gap
    beq @nj
    bmi @nj
    cmp a:LN_T0
    bcs @nj
    sta a:LN_T1
    jsr fgtl_across
    sec
    sbc a:LN_U0Y
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs @nj
    lda a:LN_T1
    sta a:LN_T0
    sty a:LN_U0X
@nj:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @j
    ldy a:LN_U0X
    bne :+
    stz a:CAR_FOL, x                    ; nobody in the way
    rts
:   .a16
    .i16
    ; ---- somebody: follow it, unless quicker and a pass is on ---------------
    tya
    ora #FL_ON
    ldy a:LN_T0
    cpy #1
    bne :+
    ora #FL_CLOSE                       ; (a station behind: under its speed)
:   .a16
    .i16
    sta a:CAR_FOL, x
    ldy a:LN_U0X
    lda a:CAR_SPD, y                    ; quicker than it is going?
    clc
    adc #FGT_LN_PASS_DV
    cmp a:CAR_TGTE, x
    bcc :+
    rts
:   .a16
    .i16
    jsr fgtl_window                     ; A = the window byte here
    cmp #(FGT_LN_PASS_WIN << 2)
    bcs :+
    rts
:   .a16
    .i16
    and #3
    sta a:LN_CX1                        ; the line to pass on
    jsr fgtl_dat                        ; ...where it is here
    sta a:LN_CY1
    ldy a:LN_U0X
    jsr fgtl_across                     ; clear of the car in the way?
    sec
    sbc a:LN_CY1
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs :+
    rts
:   .a16
    .i16
    lda a:LN_CY1
    jsr fgtl_clear                      ; ...and of everyone else
    bcs :+
    rts
:   .a16
    .i16
    ; ---- and the player not near (a box, the torus's short way) -----------
    lda a:CAR_X
    sec
    sbc a:CAR_X, x
    clc
    adc #FGT_LN_NEAR
    and #FGT_WORLD_MASK
    cmp #(FGT_LN_NEAR * 2)
    bcs @go
    lda a:CAR_Y
    sec
    sbc a:CAR_Y, x
    clc
    adc #FGT_LN_NEAR
    and #FGT_WORLD_MASK
    cmp #(FGT_LN_NEAR * 2)
    bcs @go
    rts
@go:
    .a16
    .i16
    stz a:CAR_FOL, x
    lda a:LN_U0X
    ora #PS_ON
    sta a:CAR_PASS, x
    lda a:LN_CX1
    jmp fgtl_switch
@passing:
    .a16
    .i16
    and #PS_HOME
    beq :+
    rts                                 ; (on its way home: the rejoin ends it)
:   .a16
    .i16
    lda a:CAR_PASS, x
    and #$0E
    tay
    jsr fgtl_gap                        ; + = the passed car is ahead
    sta a:LN_T1
    lda a:CAR_PASS, x
    and #PS_YIELD
    bne @yielding
    lda a:LN_T1
    cmp #.loword(-3)                    ; four stations clear (gap <= -4)?
    bmi @home
    jsr fgtl_window
    cmp #(FGT_LN_ABORT << 2)
    bcs :+
    lda a:CAR_PASS, x                   ; the lines meet soon: drop back
    ora #PS_YIELD
    sta a:CAR_PASS, x
:   .a16
    .i16
    rts
@yielding:
    .a16
    .i16
    lda a:LN_T1
    cmp #3                              ; three stations behind it?
    bmi :+
    bra @home
:   .a16
    .i16
    rts
@home:
    .a16
    .i16
    lda a:CAR_HOME, x
    jsr fgtl_dat                        ; its own line, here
    jsr fgtl_clear
    bcs :+
    rts                                 ; (taken: on, beside)
:   .a16
    .i16
    lda a:CAR_PASS, x
    and #$0E
    ora #(PS_ON | PS_HOME)
    sta a:CAR_PASS, x
    lda a:CAR_HOME, x
    jmp fgtl_switch
