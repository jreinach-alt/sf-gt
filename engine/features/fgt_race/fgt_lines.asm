; =============================================================================
; fgt_lines.asm — SUPERFORGE GT: rivals that FOLLOW baked lines
; =============================================================================
; Included in the race scope after fgt_race.asm. On every circuit a rival does
; not steer, pedal and slide through the physics (fgtr_grip, fgtr_speed,
; fgtr_step, and the waypoint search fgtr_track): it FOLLOWS one of the
; circuit's lines (tools/fgt/lines_bake.py) at that line's own speed profile,
; scaled by its car and driver (CAR_AISPD, CAR_AITOP) as the old steering AI
; scaled the centre line's. Its state is a station (L / S texels of centre
; line, about 16) and a fraction of one, the line it is on, and how far off
; that line it is (CAR_LAT). Only the player's car steers (fgtr_ai drives it
; home after the flag).
;
; THE COST is the point of it: per tick a follower on its line does two byte
; multiplies (its point between two stations) and a few adds; once a station
; (every two to four ticks) two more and some table reads; its pace, the
; catch-up and its waypoint are worked out then, not every tick. Off its line
; (a rejoin, a pass) six byte multiplies more. Measured: docs/fgt/design.md
; §5 and docs/audit/forge_gt-lines-impl.md.
;
; THE DATA (fgt_lines.inc says where each circuit's section is):
;   fgt_lines_st_bin   per station: H, a chord's heading (256ths of a turn);
;                      the three lines' offsets D (quarter texels); per
;                      waypoint the station it is reached at (WS); a
;                      checkpoint every FGT_LN_BLOCK stations (the centre's
;                      true point, 12.4); the two lanes (constant offsets);
;                      the maneuver curves
;   fgt_lines_cell_bin per cell of two stations: each line's and lane's speed
;                      code (V), each PAIR of lines' passing window (P)
; THE CENTRE at station i is the checkpoint of i's block plus 16 texels along
; each chord's heading after it: the 8.8 forward unit (fgt_sin) is the 12.4
; step of 16 texels, so it costs two table reads and two adds a station.
;
; UNITS. Positions here are 12.4 texels (a world of 4096 texels is exactly
; 16 bits, so the torus wraps by itself); the right of travel is 8.8;
; offsets are 8.8 texels (CAR_LAT) or quarter texels (the baked lines, a
; maneuver's size).
LN_CAR = US_LS + 0                      ; the follower being worked on (car * 2)
LN_L   = US_LS + 2                      ; its line
LN_U0X = US_LS + 4                      ; locals of the pass rule
LN_U0Y = US_LS + 6
LN_U1X = US_LS + 8
LN_U1Y = US_LS + 10
LN_T0  = US_LS + 12                     ; locals
LN_T1  = US_LS + 14
LN_CX0 = US_LS + 16                     ; a point being worked out (12.4)
LN_CY0 = US_LS + 18
LN_CX1 = US_LS + 20
LN_CY1 = US_LS + 22
LN_H0  = US_LS + 24                     ; tangents (fgt_sin byte offsets)
LN_H1  = US_LS + 26
LN_D0  = US_LS + 28                     ; the line's offset there (quarter texels)
LN_D1  = US_LS + 30
.assert US_LS_SIZE = 32, error, "fgt_lines: state.toml's ls is not sixteen words"
.assert US_LS + US_LS_SIZE <= (1 << 13), error, "fgt_lines: US_LS left the low-RAM mirror"
.assert US_LNB + US_LNB_SIZE <= (1 << 13), error, "fgt_lines: US_LNB left the low-RAM mirror"
.assert US_PASSN < (1 << 13), error, "fgt_lines: US_PASSN left the low-RAM mirror"
; US_LNB: this circuit's sections, copied from fgtl_trk at race setup
LB_H   = US_LNB + 0                     ; H (fgt_lines_st_bin)
LB_D   = US_LNB + 2                     ; D, five words: the lines, then the lanes
LB_V   = US_LNB + 12                    ; V, five words (fgt_lines_cell_bin)
LB_P   = US_LNB + 22                    ; P, three words: pairs 0/1, 0/2, 1/2
LB_WS  = US_LNB + 28                    ; waypoint -> station
LB_C   = US_LNB + 30                    ; the checkpoints
LB_S   = US_LNB + 32                    ; stations a lap
LB_WORDS = 17
.assert US_LNB_SIZE = LB_WORDS * 2, error, "fgt_lines: state.toml's lnb is not seventeen words"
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
CAR_PX0   = US_CARS + CF_PX0 * FGT_CAR_STRIDE
CAR_PY0   = US_CARS + CF_PY0 * FGT_CAR_STRIDE
CAR_PX1   = US_CARS + CF_PX1 * FGT_CAR_STRIDE
CAR_PY1   = US_CARS + CF_PY1 * FGT_CAR_STRIDE
CAR_TAN   = US_CARS + CF_TAN * FGT_CAR_STRIDE
CAR_HELD  = US_CARS + CF_HELD * FGT_CAR_STRIDE
CAR_LET   = US_CARS + CF_LET * FGT_CAR_STRIDE
FGTL_ST   = fgt_lines_st_bin
FGTL_CELL = fgt_lines_cell_bin
FGTL_CURVE = fgt_lines_st_bin + FGT_LN_CURVE
FGTL_SLOPE = fgt_lines_st_bin + FGT_LN_SLOPE
.assert FGT_LN_FORMAT = 2, error, "fgt_lines: fgt_lines.inc format changed"
.assert FGT_LN_NL = 3 && FGT_LN_NLL = 5, error, "fgt_lines: the tables list three lines and two lanes"
.assert FGT_LN_SF_ONE = 4096, error, "fgt_lines: a station is not 16 texels of 1/256"
.assert FGT_LN_BLOCK = 16, error, "fgt_lines: fgtl_next / fgtl_cwalk take a block as 16 stations"
.assert FGT_LN_ST_SIZE <= ES_R_FGT_LINES_ST_SIZE, error, "fgt_lines: the station blob outgrew its rom claim"
.assert FGT_LN_CELL_SIZE <= ES_R_FGT_LINES_CELL_SIZE, error, "fgt_lines: the cell blob outgrew its rom claim"
.repeat ::FGT_N_TRACKS, TI
    .assert .ident(.sprintf("FGT_LN_T%d_NWP", TI)) = .ident(.sprintf("FGT_TRACK%d_PATH_N", TI)), error, "fgt_lines: a circuit's waypoints are not its path's"
.endrepeat
FGT_LN_DECEL = 26                       ; 8.8 a tick: how fast a follower slows to
                                        ; its line's pace (the bake's braking
                                        ; ramp is 0.07; this is a margin over it)
FGT_LN_HIT = 8                          ; ticks a follower is held where a contact
                                        ; put it before it may begin to rejoin
FGT_LN_ROOM = 28 * 256                  ; 8.8: how far from the centre line a push
                                        ; may put a follower (the road is 24
                                        ; either side)
FGT_LN_FAST = 4 * 256                   ; at this speed and over a rejoin is GENTLE,
                                        ; under it FIRM (lines_bake.py MAN_FAST)
FGT_LN_PASS_DV = 16                     ; 8.8: a follower passes a car only when its
                                        ; own pace is at least this much over
                                        ; that car's pace at the same place
FGT_LN_PASS_WIN = 12                    ; ...and the two lines stay apart for this
                                        ; many cells ahead (the bake's window) at
                                        ; least — and long enough to get by in at
                                        ; the pace it has over that car (fgtl_reach)
FGT_LN_ABORT = 8                        ; still not by with this few cells of
                                        ; window left: it drops back behind
FGT_LN_YIELD = 256                      ; ...at the passed car's PACE less this (its
                                        ; speed, scrubbed by contact, held the two
                                        ; side by side: audit-2 A2-3)
FGT_LN_CRAWL = 384                      ; ...but never slower than this (8.8)
FGT_LN_NEAR = 64                        ; texels: no pass or merge begins with the
                                        ; player this near
FGT_LN_SEP = 14 * 16                    ; 1/16 texel: two cars nearer than this
                                        ; across the road share a strip of it (a
                                        ; car is 18 texels; boxes of 9 either way)
FGT_LN_CLOSE = 64                       ; 8.8: following a car only a station
                                        ; ahead, this much under its speed
FGT_LN_HOLD = 32                        ; stations past FGT_LN_MERGE a quicker car
                                        ; holds its lane for a slower one level
                                        ; with it before giving way
FGT_LN_WSLOOK = 8                       ; stations: a waypoint is reached at its
                                        ; station or up to this many past it
FGT_LN_CONV = 6                         ; cells: two cars on lines that come within
                                        ; 15 texels of each other in fewer than
                                        ; this many (the bake's passing window),
                                        ; the one level or behind drops back
; TICK: ok — counted in a car's turns, one race tick in four, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LN_PATIENCE = 45                    ; turns (3 s) a quicker car follows a
                                        ; slower one before it asks to be let by:
                                        ; a pass may then begin on a window long
                                        ; enough at its pace over the other car
                                        ; PLUS the eighth that car lifts by, and
                                        ; that car lifts (CAR_LET) while it is
                                        ; passed (the owner: "pass each other when
                                        ; needed" — a 2-3 % quicker car never had
                                        ; a window long enough: audit-2 §7)
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LN_LET = 8                          ; ticks a passed car lifts for each turn of
                                        ; the car asking (refreshed while it asks)
FL_ON    = 1                           ; CAR_FOL: following (| that car * 2)
FL_CLOSE = 16                           ; ...a station behind it: a little under its speed
FL_BACK  = 32                           ; ...level with it, or a station behind on a
                                        ; line meeting this one's: three quarters
                                        ; of its speed, to be behind it where they meet
FL_CONV  = 64                           ; ...in another strip of road, on a line
                                        ; meeting this one's (follow only: no pass)
PS_ON    = 1                            ; CAR_PASS: a pass (| the passed car * 2)
PS_CAR   = 14                           ; ...the passed car's bits
PS_GOT   = 16                           ; ...got by it (counted in US_PASSN when home)
PS_MERGE = 32                           ; ...leaving its lane at the start (not a
                                        ; pass: not counted in US_PASSN)
PS_HOME  = 64                           ; ...on its way back to its own line
PS_YIELD = 128                          ; ...dropping back behind
PS_BACK  = 256                          ; ...dropped back: no longer under the passed
                                        ; car's speed, it follows whoever is ahead
                                        ; and goes home when its own strip is clear
PS_PUSH  = PS_BACK << 1                 ; ...a pass asked for (held up FGT_LN_PATIENCE):
                                        ; the passed car lifts while it lasts

; per circuit: its sections (LB_*), copied to US_LNB at race setup
fgtl_trk:
.repeat ::FGT_N_TRACKS, TI
    .word .ident(.sprintf("FGT_LN_T%d_H", TI))
    .word .ident(.sprintf("FGT_LN_T%d_D0", TI)), .ident(.sprintf("FGT_LN_T%d_D1", TI))
    .word .ident(.sprintf("FGT_LN_T%d_D2", TI)), FGT_LN_LANE0, FGT_LN_LANE1
    .word .ident(.sprintf("FGT_LN_T%d_V0", TI)), .ident(.sprintf("FGT_LN_T%d_V1", TI))
    .word .ident(.sprintf("FGT_LN_T%d_V2", TI)), .ident(.sprintf("FGT_LN_T%d_V3", TI))
    .word .ident(.sprintf("FGT_LN_T%d_V4", TI))
    .word .ident(.sprintf("FGT_LN_T%d_P0", TI)), .ident(.sprintf("FGT_LN_T%d_P1", TI))
    .word .ident(.sprintf("FGT_LN_T%d_P2", TI))
    .word .ident(.sprintf("FGT_LN_T%d_WS", TI)), .ident(.sprintf("FGT_LN_T%d_C", TI))
    .word .ident(.sprintf("FGT_LN_T%d_S", TI))
.endrepeat
; per circuit and grid slot (0 = pole; fgtr_slot says which car takes which):
; the slot's station, fraction, lane and offset from the lane (8.8)
fgtl_grid:
.repeat ::FGT_N_TRACKS, TI
  .repeat 6, GI
    .word .ident(.sprintf("FGT_LN_T%d_GRID%d_ST", TI, GI))
    .word .ident(.sprintf("FGT_LN_T%d_GRID%d_SF", TI, GI))
    .word .ident(.sprintf("FGT_LN_T%d_GRID%d_LANE", TI, GI))
    .word .loword(.ident(.sprintf("FGT_LN_T%d_GRID%d_LAT", TI, GI)))
  .endrepeat
.endrepeat
; per car: the line it races on (its home)
fgtl_car_line:
    .word 0
.repeat 5, CI
    .word .ident(.sprintf("FGT_LN_CAR%d_LINE", CI + 1))
.endrepeat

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
; (|d| * |n|) >> 6, signed: d in quarter texels (|d| < 256), n a right-of-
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

; --- fgtl_qmul: (q * c) >> s for a signed q (|q| < 256) and c 0..255 ---------
; The maneuver's two products: its offset (q quarter texels, c the curve, >>
; 2: 8.8 texels) and its heading (q its steepest turn / 8, c the slope, >> 8,
; then * 8). In: A = q, Y = c, X kept; the shift is the caller's (it gets the
; 16-bit product |q| * c, negated for a negative q: up to 65,025, so a
; caller wanting a signed result passes |q| and puts the sign on after its
; shift, as both callers do). Out: A. In/out A16 I16. Clobbers Y, RC_SGN.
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

; --- fgtl_arm: this circuit's lines, and each follower on its grid slot ------
; Called by fgtr_arm once every car is on the grid: US_LNB from fgtl_trk, and
; each rival on its slot's station and fraction, on its column's LANE (a
; constant offset from the centre) the slot's few sixteenths off it, its own
; line its home (fgtl_pass takes it there, one car at a time, once past the
; start line: the start maneuver).
; In/out A16 I16. Clobbers A, X, Y and the scratch.
;
; CONTRACT fgtl_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK; the cars on the grid (fgtr_arm)
;   out:      US_LNB, US_PASSN; every rival's follower fields
;   clobbers: A, X, Y, N, Z, C, V, US_LS, the RC multiply scratch
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     rts
fgtl_arm:
    .a16
    .i16
    stz a:US_PASSN
    lda z:FGT_TRACK
    asl
    sta z:RC_T
    .repeat 4
        asl
    .endrepeat
    clc
    adc z:RC_T                          ; track * 34
    tax
    ldy #0
@lnb:
    .a16
    .i16
    lda a:fgtl_trk, x
    sta a:US_LNB, y
    inx
    inx
    iny
    iny
    cpy #(LB_WORDS * 2)
    bcc @lnb
    ldx #2
@car:
    .a16
    .i16
    ; this car's grid record: track * 48 + its slot * 8 (worked out each
    ; time: fgtl_station spends RC_T)
    jsr fgtr_slot                       ; (the slot fgtr_arm put it on)
    asl
    asl
    asl
    sta z:RC_D1                         ; slot * 8
    lda z:FGT_TRACK
    .repeat 4
        asl
    .endrepeat
    sta z:RC_T                          ; * 16
    asl
    clc
    adc z:RC_T                          ; * 48
    clc
    adc z:RC_D1
    tay
    lda a:fgtl_grid + 0, y
    sta a:CAR_ST, x
    lda a:fgtl_grid + 2, y
    sta a:CAR_SF, x
    lda a:fgtl_grid + 4, y
    sta a:CAR_LN, x                     ; its column's lane
    lda a:fgtl_grid + 6, y
    sta a:CAR_LAT, x                    ; ...and the slot's offset from it
    lda a:fgtl_car_line, x
    sta a:CAR_HOME, x
    stz a:CAR_MK, x                     ; (fgtr_arm clears the steering
    stz a:CAR_MP, x                     ;  fields only: these are a race's
    stz a:CAR_PASS, x                   ;  leftovers until set here)
    stz a:CAR_HIT, x
    stz a:CAR_MFROM, x
    stz a:CAR_FOL, x
    stz a:CAR_HELD, x
    stz a:CAR_LET, x
    lda #$FFFF
    sta a:CAR_CELL, x                   ; (no pace worked out yet)
    jsr fgtl_station
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcc @car
    rts

; --- fgtl_hpair: the two chords' headings around station A ------------------
; In: A = a station i. Out: A = H[i - 1] (low byte) | H[i] (high byte). In/out
; A16 I16. Clobbers X; Y kept.
fgtl_hpair:
    .a16
    .i16
    clc
    adc a:LB_H
    tax
    lda f:FGTL_ST, x
    rts

; --- fgtl_tan: the right of travel between two chords ------------------------
; In: A = a heading pair (fgtl_hpair). Out: A = the tangent's byte offset into
; fgt_sin (1024 steps a turn, two bytes each: the heading half-way between
; the two chords, exactly). In/out A16 I16. Clobbers LN_T1; X, Y kept.
fgtl_tan:
    .a16
    .i16
    pha
    and #255
    sta a:LN_T1                         ; h0
    pla
    xba
    and #255
    sec
    sbc a:LN_T1                         ; h1 - h0, -255..255
    clc
    adc #128
    and #255
    sec
    sbc #128                            ; ...as a signed byte: the turn
    clc
    adc a:LN_T1
    clc
    adc a:LN_T1                         ; 2 h0 + turn: 512ths of a turn
    asl
    asl                                 ; fgt_sin bytes: 2048 a turn
    and #((1 << 11) - 1)                ; (a turn: 2048 bytes)
    rts

; --- fgtl_norm: the right of travel at a station ------------------------------
; In: A = the station. Out: LN_CX1 = cos t, LN_CY1 = sin t (8.8: (cos, sin)
; is the right of travel for a heading t, forward being (sin, -cos)), A =
; t's fgt_sin offset. In/out A16 I16. Clobbers X, LN_T1; Y kept.
fgtl_norm:
    .a16
    .i16
    jsr fgtl_hpair
    jsr fgtl_tan
    pha
    tax
    lda f:fgt_sin_bin, x
    sta a:LN_CY1                        ; sin
    txa
    clc
    adc #(1 << 9)                       ; + a quarter turn
    and #((1 << 11) - 1)                ; (a turn: 2048 bytes)
    tax
    lda f:fgt_sin_bin, x
    sta a:LN_CX1                        ; cos
    pla
    rts

; --- fgtl_chord: the centre's step from station A to the next ---------------
; Sixteen texels along H[A]: the 8.8 forward unit (sin h, -cos h) is the 12.4
; step. In: A = the station. Out: LN_CX1, LN_CY1. In/out A16 I16. Clobbers
; X; Y kept.
fgtl_chord:
    .a16
    .i16
    jsr fgtl_hpair
    xba
    and #255                            ; H[i]
    asl
    asl
    asl                                 ; * 4 steps * 2 bytes
    tax
    lda f:fgt_sin_bin, x
    sta a:LN_CX1                        ; sin
    txa
    clc
    adc #(1 << 9)                       ; (+ a quarter turn)
    and #((1 << 11) - 1)                ; (a turn: 2048 bytes)
    tax
    lda #0
    sec
    sbc f:fgt_sin_bin, x
    sta a:LN_CY1                        ; -cos
    rts

; --- fgtl_cp: checkpoint A's point ---------------------------------------------
; In: A = the checkpoint (station / 16). Out: LN_CX1, LN_CY1 (12.4). In/out
; A16 I16. Clobbers X; Y kept.
fgtl_cp:
    .a16
    .i16
    asl
    asl
    clc
    adc a:LB_C
    tax
    lda f:FGTL_ST + 0, x
    sta a:LN_CX1
    lda f:FGTL_ST + 2, x
    sta a:LN_CY1
    rts

; --- fgtl_next: the centre at the station after this car's -----------------
; P[i + 1]: the checkpoint when i + 1 begins a block (or the lap: station 0),
; else P[i] and the chord from it. In: X = car * 2, CAR_ST = i, CAR_PX0 /
; CAR_PY0 = P[i]. Out: CAR_PX1 / CAR_PY1. In/out A16 I16. Clobbers A, Y,
; LN_CX1, LN_CY1; X kept.
fgtl_next:
    .a16
    .i16
    txy
    lda a:CAR_ST, x
    inc a
    cmp a:LB_S
    bcc :+
    lda #0                              ; (the lap: station 0)
:   .a16
    .i16
    bit #(FGT_LN_BLOCK - 1)
    bne @chord
    lsr
    lsr
    lsr
    lsr
    jsr fgtl_cp
    tyx
    lda a:LN_CX1
    sta a:CAR_PX1, x
    lda a:LN_CY1
    sta a:CAR_PY1, x
    rts
@chord:
    .a16
    .i16
    lda a:CAR_ST, x
    jsr fgtl_chord
    tyx
    lda a:CAR_PX0, x
    clc
    adc a:LN_CX1
    sta a:CAR_PX1, x
    lda a:CAR_PY0, x
    clc
    adc a:LN_CY1
    sta a:CAR_PY1, x
    rts

; --- fgtl_station: a follower's line at its station, from scratch ------------
; (Race setup, a rescue.) The centre at station i is its block's checkpoint
; and the chords after it (up to fifteen: a walk, so not on the race's
; dearest ticks — a rescue is one car), then the right of travel there, and
; on as fgtl_reline. In: X = car * 2. In/out A16 I16. Clobbers A, Y, the
; scratch and the multiply scratch; X kept.
fgtl_station:
    .a16
    .i16
    stx a:LN_CAR
    lda a:CAR_ST, x
    lsr
    lsr
    lsr
    lsr
    pha                                 ; [the block]
    jsr fgtl_cp
    ldx a:LN_CAR
    lda a:LN_CX1
    sta a:CAR_PX0, x
    lda a:LN_CY1
    sta a:CAR_PY0, x
    pla
    asl
    asl
    asl
    asl                                 ; the block's first station
@walk:
    .a16
    .i16
    cmp a:CAR_ST, x
    beq @there
    pha                                 ; [the station walked]
    jsr fgtl_chord
    ldx a:LN_CAR
    lda a:CAR_PX0, x
    clc
    adc a:LN_CX1
    sta a:CAR_PX0, x
    lda a:CAR_PY0, x
    clc
    adc a:LN_CY1
    sta a:CAR_PY0, x
    pla
    inc a
    bra @walk
@there:
    .a16
    .i16
    jsr fgtl_next                       ; P[i + 1]
    lda a:CAR_ST, x
    jsr fgtl_norm                       ; the right of travel at i
    ldx a:LN_CAR
    lda a:LN_CX1
    sta a:CAR_NX, x
    lda a:LN_CY1
    sta a:CAR_NY, x
    ; (falls into fgtl_reline)

; --- fgtl_reline: the line's point at this station, then on as fgtl_step ----
; (A change of line: the centre and the right of travel at this station and
; the next are the car's already; the tangent here is worked out again.)
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, the scratch and the
; multiply scratch; X kept.
fgtl_reline:
    .a16
    .i16
    stx a:LN_CAR
    lda a:CAR_LN, x
    sta a:LN_L
    lda a:CAR_ST, x
    jsr fgtl_dread                      ; D[i] (LN_D0), X = car
    lda a:CAR_NX, x
    tay
    lda a:LN_D0
    jsr fgtl_dn
    clc
    adc a:CAR_PX0, x
    sta a:CAR_QX, x                     ; the line's point at i
    ldy a:CAR_NY, x
    lda a:LN_D0
    jsr fgtl_dn
    clc
    adc a:CAR_PY0, x
    sta a:CAR_QY, x
    lda a:CAR_ST, x                     ; the tangent at i (fgtl_step has it
    jsr fgtl_hpair                      ;  from the station before)
    jsr fgtl_tan
    sta a:LN_H0
    ldx a:LN_CAR
    bra fgtl_step1

; TICK: ok — a step from one station of the line to the next (16 texels of road), not a step of time
; --- fgtl_step: a follower has run into its next station ---------------------
; The point and right of travel it was heading for are now its own (exactly:
; they were worked out from this station's own bytes); the centre at the
; next station comes from this one and its chord (or a checkpoint), the right
; of travel there from the two chords either side, the line's point from its
; offset there (one byte multiply an axis). Then the heading, the pace and
; the waypoint. In: X = car * 2, CAR_ST the new station. In/out A16 I16.
; Clobbers A, Y, the scratch and the multiply scratch; X kept.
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
    lda a:CAR_PX1, x
    sta a:CAR_PX0, x
    lda a:CAR_PY1, x
    sta a:CAR_PY0, x
    jsr fgtl_next
    lda a:CAR_LN, x
    sta a:LN_L
    lda a:CAR_TAN, x
    sta a:LN_H0                         ; the tangent at i: the last station's next
fgtl_step1:
    .a16
    .i16
    ; ---- the tangent at i + 1 (the heading), the right of travel there and
    ; the change to it --------------------------------------------------------
    lda a:CAR_ST, x
    inc a
    jsr fgtl_norm
    sta a:LN_H1
    ldx a:LN_CAR
    sta a:CAR_TAN, x
    lda a:LN_CX1
    sec
    sbc a:CAR_NX, x
    sta a:CAR_NDX, x
    lda a:LN_CY1
    sec
    sbc a:CAR_NY, x
    sta a:CAR_NDY, x
    lda a:CAR_ST, x
    jsr fgtl_dread                      ; D[i], D[i + 1]; X = car
    ; ---- the line's point at i + 1, and the way to it -----------------------
    ldy a:LN_CX1
    lda a:LN_D1
    jsr fgtl_dn
    clc
    adc a:CAR_PX1, x
    sec
    sbc a:CAR_QX, x
    sta a:CAR_QDX, x
    ldy a:LN_CY1
    lda a:LN_D1
    jsr fgtl_dn
    clc
    adc a:CAR_PY1, x
    sec
    sbc a:CAR_QY, x
    sta a:CAR_QDY, x
    ; ---- the heading: the tangent's, turned by the line's drift across it
    ; (atan(dD / 16 texels) ~ dD quarter texels * 163 heading units), and the
    ; tangent's turn to the next station (fgt_sin bytes * 32 = 65536ths) ----
    lda a:LN_H1
    sec
    sbc a:LN_H0
    .repeat 5
        asl
    .endrepeat
    sta a:CAR_HD, x                     ; (the turn: 2048 a turn * 32, wraps)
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
    .repeat 5
        asl
    .endrepeat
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
    adc a:LB_D, y
    tax
    lda f:FGTL_ST, x                    ; D[i], D[i + 1]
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
    adc a:LB_D, y
    phx
    tax
    lda f:FGTL_ST, x                    ; the old line's D[i], D[i + 1]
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
    lda a:LB_V, y
    clc
    adc a:LN_T0
    phx
    tax
    lda f:FGTL_CELL, x
    plx
    ; target = code * pace >> 4, as fgtr_ai's (code: 32nds of a texel a tick)
    ; WIDTH-RISK: one A8 window for the multiplier ports (a balanced
    ; sep/rep); X is the car throughout (I16), the A8 loads are bytes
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
    lda a:US_NOCATCH
    bne @paced                          ; HARD, or an all-out circuit: no easing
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

; --- fgtl_wp: the waypoints a follower's station has reached ----------------
; fgtr_track's job for a follower, from the bake's waypoint -> station table
; (the station within FGT_WP_REACH of the waypoint along the lap, as
; fgtr_track's box finds it): the next waypoint is reached at its station or
; up to FGT_LN_WSLOOK stations past it (a car on the grid starts just behind
; the line), and past the last one, a lap. Only ever forward.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, LN_T0; X kept.
fgtl_wp:
    .a16
    .i16
    lda a:CAR_WP, x
    inc a
    cmp z:RC_PATHN
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:LN_T0                         ; the next waypoint
    asl
    clc
    adc a:LB_WS
    phx
    tax
    lda f:FGTL_ST, x                    ; its station
    plx
    eor #$FFFF
    sec
    adc a:CAR_ST, x                     ; this station less it...
    bpl :+
    clc
    adc a:LB_S                          ; (...round the lap)
:   .a16
    .i16
    cmp #FGT_LN_WSLOOK
    bcs @same
    lda a:LN_T0
    sta a:CAR_WP, x
    bne :+
    inc a:CAR_LAP, x                    ; the first waypoint: over the line
:   .a16
    .i16
    stz a:CAR_LOST, x
    lda #(FGT_PROG_BIAS - FGT_WP_REACH)
    sta a:CAR_PROG, x                   ; (fgtr_track's: just arrived)
    bra fgtl_wp                         ; (the next may be due too)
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
;   assumes:  fgtl_arm has set the car up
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
    ; ---- letting a held-up car by (it asked: fgtl_pass, PS_PUSH): an eighth
    ; under its pace while that car's pass lasts -----------------------------
    lda a:CAR_LET, x
    beq @nolet
    dec a
    sta a:CAR_LET, x
    lda z:RC_D1
    lsr
    lsr
    lsr
    eor #$FFFF
    sec
    adc z:RC_D1                         ; its pace less an eighth
    sta z:RC_D1
@nolet:
    .a16
    .i16
    ; ---- dropping back from a pass: under the passed car (its speed or its
    ; pace: below), but never under FGT_LN_CRAWL (a car it yields to may be held by it in turn: two
    ; cars each matching the other's speed came to a stop, found in the
    ; spike's passing scenario) ----------------------------------------------
    lda a:CAR_PASS, x
    and #PS_YIELD
    beq @fol
    ; (a merge drops back gently, under the other car's PACE: under its
    ; speed, three cars each giving way to the next while one follows the
    ; first slowed one another to a crawl — found on PINE RIDGE's start)
    lda a:CAR_PASS, x
    and #PS_CAR
    tay
    lda a:CAR_PASS, x
    and #PS_MERGE
    beq :+
    lda a:CAR_TGTE, y
    sec
    sbc #FGT_LN_CLOSE
    bra :++
:   .a16
    .i16
    ; (a pass's give-way: under the passed car's SPEED while that car is
    ; ahead of it — the passed car does not look behind; level with it or
    ; ahead of it, under its PACE: the passed car now drops back behind a
    ; give-way there (fgtl_inway), and under its speed the two would hold
    ; each other down; its speed, scrubbed by contact, held the give-way
    ; beside it down to a crawl, audit-2 A2-3)
    jsr fgtl_gap                        ; + = the passed car ahead of this one
    beq @ylvl
    bmi @ylvl
    lda a:CAR_SPD, y
    bra @ysub
@ylvl:
    .a16
    .i16
    lda a:CAR_TGTE, y
@ysub:
    .a16
    .i16
    sec
    sbc #FGT_LN_YIELD
:   .a16
    .i16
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
    ; ---- following: that car's speed; a station behind it, a little under;
    ; level with it, or a station behind on a line that meets this one's,
    ; three quarters of it (fgtl_seek: to be behind it where they meet — two
    ; rivals level on converging lines ground together, audit-1 A1-1) ------
    lda a:CAR_FOL, x
    beq @tgt
    pha
    and #$0E
    tay
    pla
    and #(FL_CLOSE | FL_BACK)
    beq @fsame
    and #FL_BACK
    bne @fback
    lda a:CAR_SPD, y
    sec
    sbc #FGT_LN_CLOSE
    bcs @fcap
    lda #0
    bra @fcap
@fback:
    .a16
    .i16
    lda a:CAR_SPD, y
    lsr
    lsr
    eor #$FFFF
    sec
    adc a:CAR_SPD, y                    ; its speed less a quarter of it
    bra @fcap
@fsame:
    .a16
    .i16
    lda a:CAR_SPD, y
@fcap:
    .a16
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
    cmp a:LB_S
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
    beq :+
    ; ---- a maneuver running: on its turn it still follows whoever is
    ; ahead on the strip it is in (a car merging or passing ran into the
    ; back of a slower one it did not know was there — NEON HARBOR's start)
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @man
    jsr fgtl_seek
    jsr fgtl_form
    bra @man
:   .a16
    .i16
    lda a:CAR_LAT, x
    beq @online
    lda a:CAR_HIT, x
    beq @rej
    ; ---- held where a contact put it: on its turn it still sees the car in
    ; its way and follows it (blind for the hold, a car that ran into the
    ; back of a slower one drove into it again and again: 71 contact ticks
    ; on end, audit-2 A2-2) ---------------------------------------------------
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @put
    jsr fgtl_seek
    bra @put
@online:
    .a16
    .i16
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @put
    jsr fgtl_pass
    jsr fgtl_form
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
    cmp #$8000                          ; LAT -> quarter texels, kept signed
    ror                                 ; (under 256 either way: fgtl_bump)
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
    ldy #FGT_LN_RUN_FIRM
    lda a:CAR_PASS, x                   ; (a pass's moves are FIRM)
    bne :+
    lda a:CAR_SPD, x
    cmp #FGT_LN_FAST
    bcc :+
    ldy #FGT_LN_RUN_GENTLE
:   .a16
    .i16
    tya
    clc
    adc a:LN_T0
    phx
    tax
    lda f:FGTL_ST, x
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
    jmp fgtl_homed                      ; a pass (or a merge), done and home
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
    ; |size| * curve, unsigned (quarter texels * 256), shifted >> 2 to 8.8
    ; texels BEFORE the sign goes on: the product of a size over 128 quarter
    ; texels and a curve over 255 * 128 / size is past 32,767, and taken as
    ; signed it flipped the offset to the other side of the road (audit-1
    ; A1-0: a rival pushed 36 texels off its line jumped 64 texels across).
    ; |size| <= FGT_LN_ROOM / 64 + FGT_LN_DMAX (asserted below fgtl_bump)
    ; < 256, so the product is under 65,536 and the shifted one under 16,384
    lda a:CAR_ML0, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    jsr fgtl_qmul                       ; (|size| in: no sign to put on)
    lsr
    lsr                                 ; >> 2: 8.8 texels
    ldy a:CAR_ML0, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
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

; --- fgtl_homed: a pass, a give-way or a merge over, the car on its own line -
; CAR_PASS cleared; a pass that got by the car it passed (PS_GOT: four
; stations clear ahead of it) is counted in US_PASSN — not one dropped back
; from, nor a merge or a give-way (audit-1 A1-9). In: X = car * 2. In/out
; A16 I16. Clobbers A; X, Y kept.
fgtl_homed:
    .a16
    .i16
    stz a:CAR_MFROM, x
    lda a:CAR_PASS, x
    stz a:CAR_PASS, x
    and #PS_GOT
    beq :+
    inc a:US_PASSN
:   .a16
    .i16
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
;   assumes:  fgtl_arm has run this race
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
;   assumes:  fgtl_arm has run this race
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
;   assumes:  fgtl_arm has run this race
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
;   assumes:  fgtl_arm has run this race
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
    cmp #4
    bcs :+
    lda a:CAR_NX, x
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
    ; (CAR_FOL kept: the car it was following is still ahead of it — cleared
    ; here, a car that touched the back of a slower one ran into it again
    ; for the hold, and re-armed it: audit-2 A2-2; fgtl_seek renews it on
    ; the car's turns through the hold)
    lda #FGT_LN_HIT
    sta a:CAR_HIT, x
@no:
    .a16
    .i16
    rts
; A push leaves a follower under FGT_LN_ROOM from the centre line, so under
; ROOM + FGT_LN_DMAX (the bake's largest line or lane offset) from its own
; line: the rejoin's size CAR_ML0 (CAR_LAT >> 6, quarter texels) and the
; offset fgtl_place moves it by are under that, and fgtl_maneuver's and
; fgtl_dn's byte multiplies take a size of up to 255 (audit-1 A1-0).
.assert FGT_LN_ROOM / 64 + FGT_LN_DMAX < 256, error, "fgt_lines: a push can leave a follower further off its line than the maneuver's byte multiply"

; --- fgtl_rescued: a follower the rescue put back at waypoint CAR_WP ----------
; Back on its own line at that waypoint's station (lines_bake.py's WS), at
; rest, with nothing running. Not a follower: nothing. In: X = car * 2.
; In/out A16 I16. Clobbers A, Y, the scratch; X kept.
fgtl_rescued:
    .a16
    .i16
    cpx #0
    beq @no
    lda a:CAR_WP, x
    asl
    clc
    adc a:LB_WS
    phx
    tax
    lda f:FGTL_ST, x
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
    lda a:LB_D, y
    clc
    adc a:CAR_ST, x
    phx
    tax
    lda f:FGTL_ST, x                    ; D[i], D[i + 1]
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
    jmp fgtl_reline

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
    cmp #(FGT_LN_SMIN / 2)
    bcc @out
    sec
    sbc a:LB_S
    rts
@neg:
    .a16
    .i16
    cmp #.loword(-(FGT_LN_SMIN / 2))
    bcs @out
    clc
    adc a:LB_S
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
; stations behind X to five ahead (a pass), or — fgtl_clearm, a car leaving
; its lane at the start — from two behind to two ahead (two stations is
; more than a car's length: a car that far ahead or behind on that strip is
; to be followed, or to follow, not alongside). In: A = the offset (1/16
; texel), X = car * 2. Out: C set = clear; else Y = the car there * 2.
; In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1, LN_CAR, LN_U1X, LN_U1Y; X kept.
fgtl_clear:
    .a16
    .i16
    ldy #3
    sty a:LN_U1Y                        ; stations behind
    ldy #(3 + 5 + 1)
    bra fgtl_clear0
fgtl_clearm:
    .a16
    .i16
    ldy #2
    sty a:LN_U1Y
    ldy #(2 + 2 + 1)
fgtl_clear0:
    .a16
    .i16
    sty a:LN_U1X                        ; ...and the window, behind to ahead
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
    adc a:LN_U1Y
    cmp a:LN_U1X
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

; --- fgtl_window: the passing window of two lines here ----------------------
; How many cells from follower X's cell on lines A and LN_U1X stay apart
; (the bake's byte for their pair). In: A, LN_U1X = two different real
; lines, X = car * 2. Out: A = cells. In/out A16 I16. Clobbers Y; X kept.
fgtl_window:
    .a16
    .i16
    clc
    adc a:LN_U1X
    dec a                               ; the pair: 0/1 -> 0, 0/2 -> 1, 1/2 -> 2
    asl
    tay
    lda a:CAR_ST, x
    lsr
    clc
    adc a:LB_P, y
    phx
    tax
    lda f:FGTL_CELL, x
    plx
    and #255
    rts

; --- fgtl_pnear: is the player's car within FGT_LN_NEAR of follower X? -------
; (A box, the torus's short way.) In: X = car * 2. Out: C set = near.
; In/out A16 I16. Clobbers A; X, Y kept.
fgtl_pnear:
    .a16
    .i16
    lda a:CAR_X
    sec
    sbc a:CAR_X, x
    clc
    adc #FGT_LN_NEAR
    and #FGT_WORLD_MASK
    cmp #(FGT_LN_NEAR * 2)
    bcs @far
    lda a:CAR_Y
    sec
    sbc a:CAR_Y, x
    clc
    adc #FGT_LN_NEAR
    and #FGT_WORLD_MASK
    cmp #(FGT_LN_NEAR * 2)
    bcs @far
    rts                                 ; (C set: near)
@far:
    .a16
    .i16
    clc
    rts

; --- fgtl_seek: who is in this follower's way, and follow it ----------------
; The nearest follower level with it or one to three stations ahead in the
; same strip of road (fgtl_across: within FGT_LN_SEP, whatever its line); or,
; level or up to two stations ahead in another strip, on a line that comes
; within 15 texels of this car's in fewer than FGT_LN_CONV cells (the bake's
; passing window for the pair; the same line: one of the two is off it and
; going back) — not one passing this car (it is the one to give way). LEVEL is
; the same station: the other car further into it (or as far and further up
; the grid) is ahead. Sets CAR_FOL: that car, | FL_CONV in another strip;
; | FL_BACK level with it, or a station behind it in another strip (fgtl_tick
; holds this car to three quarters of its speed: behind it where they meet);
; | FL_CLOSE a station behind it in the same strip (a little under its
; speed); else its speed. Nobody: 0. (A car saw only cars one to three
; stations ahead in its own strip: two rivals level on converging lines
; ground together for 34 ticks, audit-1 A1-1.)
; In: X = car * 2. Out: Y = the car in the way * 2 (Z clear), or 0 (Z set);
; LN_T0 its gap (0..3), LN_U0X it. In/out A16 I16. Clobbers A, LN_T0, LN_T1,
; LN_U0X, LN_U0Y, LN_U1X, LN_CX0, LN_CAR; X kept.
fgtl_seek:
    .a16
    .i16
    lda #4
    sta a:LN_T0                         ; the nearest gap so far (0..3)
    stz a:LN_U0X                        ; ...whose (0: nobody)
    stz a:LN_CX0                        ; ...and FL_CONV if in another strip
    stx a:LN_CAR
    ldy a:LN_CAR
    jsr fgtl_across
    sta a:LN_U0Y                        ; this car across the road
    ldy #2
@sj:
    .a16
    .i16
    cpy a:LN_CAR
    beq @snj
    jsr fgtl_inway
    bcc @snj
    sta a:LN_CX0
    lda a:LN_T1
    sta a:LN_T0
    sty a:LN_U0X
@snj:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @sj
    ldy a:LN_U0X
    bne :+
    stz a:CAR_FOL, x                    ; nobody in the way
    rts                                 ; (Z set)
:   .a16
    .i16
    ; ---- somebody: follow it ------------------------------------------------
    tya
    ora #FL_ON
    ora a:LN_CX0
    ldy a:LN_T0
    beq @fb                             ; level: drop behind it
    cpy #1
    bne @fs
    bit #FL_CONV
    bne @fb                             ; a station behind, lines meeting
    ora #FL_CLOSE                       ; a station behind: under its speed
    bra @fs
@fb:
    .a16
    .i16
    ora #FL_BACK
@fs:
    .a16
    .i16
    sta a:CAR_FOL, x
    ldy a:LN_U0X                        ; (Z clear: Y the car)
    rts

; --- fgtl_inway: is follower Y in follower X's way (fgtl_seek's test)? ------
; In: X, Y = car * 2 (two different cars), LN_CAR = X, LN_U0Y = X across the
; road, LN_T0 the nearest gap found so far. Out: C set = in the way and
; nearer: LN_T1 its gap (0..3), A = 0 (the same strip) or FL_CONV (another
; strip, its line meeting this one's); C clear = not. In/out A16 I16.
; Clobbers A, LN_T1, LN_U1X; X, Y kept.
fgtl_inway:
    .a16
    .i16
    lda a:CAR_PASS, y                   ; (passing this car: not in its way —
    bit #(PS_YIELD | PS_BACK | PS_HOME) ;  it is the one to give way. But a car
    bne :+                              ;  GIVING way, dropped back or going home
    and #$0F                            ;  is in its way like any other: one level
    dec a                               ;  with this car, unseen, ground against
    cmp a:LN_CAR                        ;  it, audit-2 A2-3)
    beq @no
:   .a16
    .i16
    jsr fgtl_gap
    bmi @no
    bne @ahd
    ; ---- the same station: ahead only if further into it, or as far and
    ; further up the grid (behind or level: that car's to look at)
    lda a:CAR_SF, y
    cmp a:CAR_SF, x
    bcc @no
    bne @lvl
    cpy a:LN_CAR
    bcc @no
@lvl:
    .a16
    .i16
    lda #0
@ahd:
    .a16
    .i16
    cmp a:LN_T0
    bcs @no
    sta a:LN_T1                         ; its gap
    jsr fgtl_across
    sec
    sbc a:LN_U0Y
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs @conv
    lda #0                              ; the same strip
    sec
    rts
@no:
    .a16
    .i16
    clc
    rts
@conv:
    .a16
    .i16
    ; ---- another strip: level or up to two stations ahead, on a line that
    ; meets this car's soon (lanes: the start's own rules) -------------------
    lda a:LN_T1
    cmp #3
    bcs @no
    lda a:CAR_LN, x
    cmp #FGT_LN_NL
    bcs @no
    lda a:CAR_LN, y
    cmp #FGT_LN_NL
    bcs @no
    cmp a:CAR_LN, x
    beq @cm                             ; (one line: one of them is off it)
    sta a:LN_U1X
    lda a:CAR_LN, x
    phy
    jsr fgtl_window
    ply
    cmp #FGT_LN_CONV
    bcs @no
@cm:
    .a16
    .i16
    lda #FL_CONV
    sec
    rts

; --- fgtl_reach: can a pass be made in the window? ---------------------------
; A pass starts its gap g stations behind the slower car and is by four
; stations ahead of it; it is abandoned with FGT_LN_ABORT cells of window
; left. With this car's pace v over the other's by d (both 8.8 texels a
; tick) it gains d texels a tick for (W - ABORT) cells * 32 texels / v ticks:
; by when d * (W - ABORT) * 2 >= (g + 4) * v, i.e. (d / 4) * (W - ABORT) >=
; (g + 4) * v / 8. A quicker car takes a shorter window, a car barely quicker
; than the one ahead does not begin a pass it could not finish (each such
; pass ended in a drop back: four in a lap of GRAND CIRCUIT behind a slowed
; pole car, audit-1 A1-4). One byte multiply, on a car's turn, only when a
; quicker car has a line to pass on. In: X = car * 2, LN_U1Y = W (cells,
; > FGT_LN_ABORT), LN_CY0 = d / 4 (a byte), LN_CX0 = g. Out: C set = it can.
; In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1; X kept.
fgtl_reach:
    .a16
    .i16
    lda a:LN_U1Y
    sec
    sbc #FGT_LN_ABORT                   ; cells to get by in (under 256)
    ; WIDTH-RISK: one A8 window for the multiplier ports (a balanced
    ; sep/rep); both factors are bytes, the product is read in A16
    sep #$20
    .a8
    sta a:$4202
    lda a:LN_CY0
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    sta a:LN_T1                         ; what it gains in the window
    lda a:CAR_TGTE, x
    lsr
    lsr
    lsr
    sta a:LN_T0                         ; v / 8
    lda a:LN_CX0
    clc
    adc #4
    tay                                 ; g + 4 (6 or 7)
    lda #0
:   .a16
    .i16
    clc
    adc a:LN_T0
    dey
    bne :-
    sta a:LN_T0                         ; what it needs
    lda a:LN_T1
    cmp a:LN_T0                         ; (C set: gains at least that)
    rts

; --- fgtl_here: that car's pace where this car is ---------------------------
; The pass rule's "quicker": this car's pace against the other car's at the
; SAME place — this car's line and cell (the cell's code times that car's
; AISPD, never past its AITOP), less what the catch-up takes off it now.
; Not its speed (a car slowed by a train it follows is no slower a car), and
; not its pace where IT is (a car a few stations ahead is braking for a bend
; this one has not reached): ROOKIE CUP 1's back car, 1 % quicker than the
; car ahead on the straights only, sat half a lap on the inside line beside
; it on either reading.
; In: X = this car * 2, Y = that car * 2. Out: A = the pace (8.8).
; In/out A16 I16. Clobbers A, LN_T0, the multiplier; X, Y kept.
fgtl_here:
    .a16
    .i16
    phy
    lda a:CAR_ST, x
    lsr
    sta a:LN_T0                         ; this car's cell
    lda a:CAR_LN, x
    asl
    tay
    lda a:LB_V, y
    clc
    adc a:LN_T0
    phx
    tax
    lda f:FGTL_CELL, x                  ; its line's code there
    plx
    ply
    ; WIDTH-RISK: one A8 window for the multiplier ports (a balanced
    ; sep/rep); Y is that car throughout (I16), the A8 loads are bytes
    sep #$20
    .a8
    sta a:$4202
    lda a:CAR_AISPD, y                  ; ...times that car's share
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    .repeat 4
        lsr
    .endrepeat
    cmp a:CAR_AITOP, y
    bcc :+
    lda a:CAR_AITOP, y
:   .a16
    .i16
    clc
    adc a:CAR_TGTE, y                   ; less its easing now
    sec
    sbc a:CAR_TGT, y
    rts

; --- fgtl_form: the start keeps the grid's order -----------------------------
; From the grid to FGT_LN_FORM stations past the line, a car never gets level
; with the car one place up the grid (the next quicker: every grid is its
; field's pace order): with that car less than two stations ahead, it is
; held a little under its speed (CAR_FOL, FL_CLOSE). Rivals of a field's
; pace gaps seldom pass one another, and a car quicker off the line or on
; the first straight that got ahead of the car in front at the start held
; it up through the bends for the race (the parked runs: GRAND FINAL's car
; 4 behind car 3, ROOKIE CUP 2's likewise). Car 5 (pole) is not held.
; In: X = car * 2, on its turn, after fgtl_pass / fgtl_seek. In/out A16 I16.
; Clobbers A, Y; X kept.
FGT_LN_FORM = 48                        ; stations past the line
fgtl_form:
    .a16
    .i16
    txa
    clc
    adc #2
    cmp #FGT_CAR_STRIDE
    bcs @out                            ; (pole)
    tay
    lda a:CAR_LAP, x
    beq @on                             ; (still behind the line)
    cmp #2
    bcs @out
    lda a:CAR_ST, x
    cmp #FGT_LN_FORM
    bcs @out
@on:
    .a16
    .i16
    lda a:CAR_FOL, x                    ; (dropping behind a car level with it
    and #FL_BACK                        ;  already, fgtl_seek: that holds)
    bne @out
    jsr fgtl_gap                        ; + = the car up the grid ahead
    bmi @out                            ; (already behind this one: no)
    cmp #2
    bcs @out
    tya
    ora #(FL_ON | FL_CLOSE)
    sta a:CAR_FOL, x
@out:
    .a16
    .i16
    rts

; --- fgtl_pass: who is in the way, and a pass to begin or carry on with -----
; ON A LANE (the start: every car leaves the grid on its column's lane):
; once FGT_LN_MERGE stations past the line, onto its own line — at once if
; that is in the strip of road it is in already (a nudge), else as soon as
; that line's strip is clear (fgtl_clear) and the player is not near: one car
; at a time, so nobody crosses the road at the green. Until then it follows
; whoever is in its way.
; ON A LINE: the nearest follower one to three stations ahead in the same
; strip of road (fgtl_across: within FGT_LN_SEP, whatever its line). If
; this car's pace is not FGT_LN_PASS_DV over that car's pace here (fgtl_here)
; it FOLLOWS it
; (CAR_FOL: fgtl_tick holds it to that car's speed, and a little under when
; it is only a station behind). If it is quicker it passes — on whichever
; other line stays apart from the slower car's longest from here
; (lines_bake.py: a window for every pair of lines, per cell), when that is
; at least FGT_LN_PASS_WIN cells, that line's strip is clear and clear of the
; slower car, and the player is not within FGT_LN_NEAR: it moves onto that
; line (fgtl_switch; the rejoin carries it across). Otherwise it follows.
; PASSING: four stations clear ahead of the passed car and its own line's
; strip clear, back onto it (PS_HOME; done when the rejoin ends). Not by
; with fewer than FGT_LN_ABORT cells of window left, it drops back
; (PS_YIELD) and goes home behind.
; In: X = car * 2, on its line or lane (CAR_LAT 0, no maneuver), RC_T = f.
; In/out A16 I16. Clobbers A, Y, the scratch, RC_T, the multiply scratch;
; X kept.
fgtl_pass:
    .a16
    .i16
    lda a:CAR_PASS, x
    beq @look
    jmp @passing
@look:
    .a16
    .i16
    lda a:CAR_LN, x
    cmp #FGT_LN_NL
    bcc @seek
    ; ---- a lane: time to take its own line? -----------------------------------
    lda a:CAR_ST, x
    cmp #FGT_LN_MERGE
    bcc @seek
    cmp #(FGT_LN_SMIN / 2)
    bcs @seek                           ; (still behind the line, on the grid's
    lda a:CAR_HOME, x                   ;  stations)
    jsr fgtl_dat                        ; its line, here
    sta a:LN_CY1
    txy
    jsr fgtl_across                     ; ...in this car's own strip of road
    sec                                 ; already? Then it is a nudge, not a
    sbc a:LN_CY1                        ; crossing: on to it now
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcc @merge
    lda a:LN_CY1                        ; across the road: when that strip is
    jsr fgtl_clearm                     ; clear and the player is not near
    bcs @mclear
    ; ---- a car on that strip level with it or ahead, and quicker (further
    ; up the grid: every grid is its field's pace order): give way to it —
    ; drop back behind it (the pass's yield, gentler), then take the line. A
    ; slower car there, or one behind: hold the lane until the strip is
    ; clear (a quicker car gets ahead of a slower one, and the order of the
    ; grid stays the order on the road) — for FGT_LN_HOLD stations. Not to a
    ; car giving way to this one (two cars each yielding to the other stop)
    sty a:LN_T1
    cpx a:LN_T1
    bcc @slower
    ; ---- the quicker car: near the line it holds its lane (it should get
    ; ahead); FGT_LN_HOLD stations on and still not ahead — a train it is
    ; in holds it level with the slower car — the SLOWER car gives way (a
    ; pass's yield: it drops back to three stations behind this car, then
    ; carries on), so the grid's order, the pace order, is the order on the
    ; road: a quicker car that gave way itself was stuck behind the slower
    ; one for the race (rival passes need a pace gap the fields do not
    ; have). Busy (passing, giving way, in a maneuver) or still on its own
    ; lane: this car gives way instead -------------------------------------
    lda a:CAR_ST, x
    cmp #(FGT_LN_MERGE + FGT_LN_HOLD)
    bcc @seek
    jsr fgtl_gap
    cmp #.loword(-1)
    bmi @seek                           ; (well behind: it is clear soon)
    jmp @letin
@slower:
    .a16
    .i16
    jsr fgtl_gap
    bmi @seek
@giveway:
    .a16
    .i16
    lda a:CAR_PASS, y
    and #(PS_YIELD | PS_CAR)
    sta a:LN_T0
    txa
    ora #PS_YIELD
    cmp a:LN_T0
    beq @seek
    tya
    ora #(PS_ON | PS_YIELD | PS_MERGE)
    sta a:CAR_PASS, x
    stz a:CAR_FOL, x
    rts
@mclear:
    .a16
    .i16
    jsr fgtl_pnear
    bcs @seek
@merge:
    .a16
    .i16
    stz a:CAR_FOL, x
    lda a:CAR_HOME, x
    jmp fgtl_switch
@seek:
    .a16
    .i16
    jsr fgtl_seek
    bne @someone
    ; ---- nobody in the way: the count of turns held up runs down, a turn
    ; in four (a slower car on the same line pulls three to five stations
    ; clear on every straight and is caught in every bend: cleared there,
    ; the count never reached FGT_LN_PATIENCE behind a car 2 % slower for
    ; three laps — the reversed-pace grid)
    lda a:CAR_HELD, x
    beq :+
    lda z:US_TICKS
    and #12
    bne :+
    dec a:CAR_HELD, x
:   .a16
    .i16
    rts
@someone:
    .a16
    .i16
    lda a:CAR_FOL, x                    ; (in another strip, its line meeting
    and #FL_CONV                        ;  this one's: follow only)
    beq :+
    rts
:   .a16
    .i16
    lda a:LN_T0                         ; (level or only a station behind it:
    cmp #2                              ;  drop back first — a move across takes
    bcs :+                              ;  4..32 stations, and it would be in its back)
    rts
:   .a16
    .i16
    lda a:CAR_LN, x                     ; (on a lane: follow only)
    cmp #FGT_LN_NL
    bcc :+
    rts
:   .a16
    .i16
    ldy a:LN_U0X
    lda a:CAR_LN, y                     ; (a car on a lane: follow it)
    cmp #FGT_LN_NL
    bcc :+
    rts
:   .a16
    .i16
    sta a:LN_U1X                        ; the slower car's line
    lda a:LN_T0
    sta a:LN_CX0                        ; (its gap: fgtl_here spends LN_T0)
    jsr fgtl_here                       ; quicker than that car would be HERE?
    sta a:LN_CY0
    clc
    adc #FGT_LN_PASS_DV
    cmp a:CAR_TGTE, x
    bcc :+
    rts                                 ; (no quicker HERE — a bend both take
                                        ;  at the line's speed: still held up,
                                        ;  the count kept)
:   .a16
    .i16
    lda a:CAR_HELD, x                   ; held up behind it another turn
    cmp #255
    bcs :+
    inc a
    sta a:CAR_HELD, x
:   .a16
    .i16
    ; ---- held up FGT_LN_PATIENCE turns: it asks to be let by — the other car
    ; will lift by an eighth of its pace through the pass (CAR_LET), so the
    ; window needed is the one at its pace over that car PLUS that eighth
    lda a:LN_CY0
    lsr
    lsr
    lsr
    sta a:LN_T0                         ; the eighth the other car lifts by
    lda a:CAR_HELD, x
    cmp #FGT_LN_PATIENCE
    bcs :+
    stz a:LN_T0                         ; (not yet: no lift)
:   .a16
    .i16
    lda a:CAR_TGTE, x                   ; by how much (64ths of a texel a tick,
    sec                                 ;  a byte: fgtl_reach)
    sbc a:LN_CY0
    clc
    adc a:LN_T0
    lsr
    lsr
    cmp #256
    bcc :+
    lda #255
:   .a16
    .i16
    sta a:LN_CY0
    ; ---- the line to pass on: of the other lines, the one that stays apart
    ; from the slower car's longest from here --------------------------------
    stz a:LN_U1Y                        ; the longest window so far
    ldy #0
@cand:
    .a16
    .i16
    cpy a:LN_U1X
    beq @nc                             ; (the slower car's own line)
    tya
    cmp a:CAR_LN, x
    beq @nc                             ; (this car's: it is in the way there)
    phy
    jsr fgtl_window
    ply
    cmp a:LN_U1Y
    bcc @nc
    beq @nc
    ; ---- a longer window, taken only if that line's strip is clear here: a
    ; quicker car behind a slower one on INSIDE, the next car of the train
    ; on MIDDLE, looked only at MIDDLE (its longest) and never passed — WIDE
    ; was free (the reversed-pace grid, audit-2 §7). (fgtl_dat and
    ; fgtl_clear spend LN_U1X and LN_U1Y: kept on the stack, word for word;
    ; pla / ply leave C, fgtl_clear's answer)
    pha                                 ; its window
    phy                                 ; the line
    lda a:LN_U1X
    pha
    lda a:LN_U1Y
    pha
    tya
    jsr fgtl_dat
    jsr fgtl_clear
    pla
    sta a:LN_U1Y
    pla
    sta a:LN_U1X
    ply
    pla
    bcc @nc                             ; (taken: the next line)
    sta a:LN_U1Y
    sty a:LN_CX1                        ; ...on this line
@nc:
    .a16
    .i16
    iny
    cpy #FGT_LN_NL
    bcc @cand
    lda a:LN_U1Y
    cmp #FGT_LN_PASS_WIN
    bcs :+
    rts
:   .a16
    .i16
    jsr fgtl_reach                      ; ...long enough to get by in, at this
    bcs :+                              ;  car's pace over the other's?
    rts
:   .a16
    .i16
    lda a:LN_CX1
    jsr fgtl_dat                        ; that line, here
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
    jsr fgtl_pnear                      ; ...and the player not near
    bcc @go
    rts
@go:
    .a16
    .i16
    stz a:CAR_FOL, x
    lda a:LN_U0X
    ora #PS_ON
    ldy a:CAR_HELD, x
    cpy #FGT_LN_PATIENCE
    bcc :+
    ora #PS_PUSH                        ; (asked for: the other car lifts)
:   .a16
    .i16
    sta a:CAR_PASS, x
    stz a:CAR_HELD, x
    lda a:LN_CX1
    jmp fgtl_switch
@letin:
    .a16
    .i16
    lda a:CAR_PASS, y                   ; (the slower car busy, in a maneuver
    bne @gw                             ;  or on its lane: this car gives way)
    lda a:CAR_LAT, y
    bne @gw
    lda a:CAR_LN, y
    cmp #FGT_LN_NL
    bcs @gw
    txa                                 ; it drops back behind this car
    ora #(PS_ON | PS_YIELD)
    sta a:CAR_PASS, y
    lda #0
    sta a:CAR_FOL, y
    jmp @seek
@gw:
    .a16
    .i16
    jmp @giveway
@passing:
    .a16
    .i16
    and #PS_HOME
    beq :+
    jmp fgtl_homed                      ; (home, and nothing running: there —
                                        ;  the move home was no move: done)
:   .a16
    .i16
    ; ---- passing, dropping back or waiting to go home: it follows whoever is
    ; in its way on the strip it is in, on its turn, as any car does ------
    jsr fgtl_seek
    lda a:CAR_PASS, x
    and #$0E
    tay
    lda a:CAR_PASS, x                   ; a pass asked for, still on: the passed
    and #(PS_PUSH | PS_YIELD | PS_BACK) ;  car lifts another turn (it runs out
    cmp #PS_PUSH                        ;  FGT_LN_LET ticks after the pass ends
    bne :+                              ;  or gives way)
    lda #FGT_LN_LET
    sta a:CAR_LET, y
:   .a16
    .i16
    jsr fgtl_gap                        ; + = the passed car is ahead
    sta a:LN_T1
    lda a:CAR_PASS, x
    bit #PS_BACK
    bne @back
    and #PS_YIELD
    bne @yielding
    lda a:LN_T1
    cmp #.loword(-3)                    ; four stations clear (gap <= -4)?
    bpl :+
    lda #PS_GOT                         ; (by: counted when home)
    jmp @home
:   .a16
    .i16
    ; ---- the lines meet soon: drop back. The window of this car's line and
    ; the passed car's (none if they are the same line, or that one a lane)
    lda a:CAR_PASS, x
    and #$0E
    tay
    lda a:CAR_LN, y
    cmp #FGT_LN_NL
    bcs @yield
    cmp a:CAR_LN, x
    beq @yield
    sta a:LN_U1X
    lda a:CAR_LN, x
    jsr fgtl_window
    cmp #FGT_LN_ABORT
    bcs :+
@yield:
    .a16
    .i16
    lda a:CAR_PASS, x
    ora #PS_YIELD
    sta a:CAR_PASS, x
:   .a16
    .i16
    rts
@yielding:
    .a16
    .i16
    lda a:CAR_PASS, x                   ; three stations behind it (a merge:
    and #PS_MERGE                       ;  two — or three ahead of it: a car
    beq :+                              ;  slowed under its pace could not
    lda a:LN_T1                         ;  drop behind it, and it is clear)?
    cmp #.loword(-2)
    bmi @dropped
    inc a
    bra :++
:   .a16
    .i16
    lda a:LN_T1                         ; (a pass's: a station or more AHEAD of
    bmi @dropped                        ;  the passed car — under its pace there
                                        ;  it gets ahead — nothing to drop back
                                        ;  from: in a train it held the give-way
                                        ;  for 7 s, audit-2 A2-3's remedy)
:   .a16
    .i16
    cmp #3
    bpl @dropped
    rts
@dropped:
    .a16
    .i16
    ; ---- dropped back: no longer held under the passed car's speed (a car
    ; held there until its own line's strip was clear crawled for seconds at
    ; 1.5 texels a tick, audit-1 A1-2): it follows whoever is ahead of it
    ; (fgtl_seek, above, on every turn) and goes home when its strip is clear
    lda a:CAR_PASS, x
    and #.loword(~PS_YIELD)
    ora #PS_BACK
    sta a:CAR_PASS, x
@back:
    .a16
    .i16
    lda a:CAR_PASS, x                   ; (a merge is never a pass)
    and #PS_MERGE
    bne :+
    lda a:LN_T1                         ; (got four stations clear of it after
    cmp #.loword(-3)                    ;  all, on the line it is on: by)
    bpl :+
    lda #PS_GOT
    bra @home
:   .a16
    .i16
    lda #0
@home:
    .a16
    .i16
    sta a:LN_U0Y                        ; PS_GOT, or 0: home behind it
    lda a:CAR_LN, x
    cmp a:CAR_HOME, x
    bne :+
    jmp fgtl_homed                      ; (on its own line already: a car that
                                        ;  let a quicker one by at the start)
:   .a16
    .i16
    lda a:CAR_HOME, x
    jsr fgtl_dat                        ; its own line, here
    sta a:LN_CY1
    lda a:LN_U0Y
    beq :+
    lda a:LN_CY1                        ; (by: clear from three behind to five
    jsr fgtl_clear                      ;  ahead — the passed car is behind)
    bra :++
:   .a16
    .i16
    lda a:LN_CY1                        ; (behind a car, or from a lane: the
    jsr fgtl_clearm                     ;  merge's window, two either way —
:   .a16                                ;  a car ahead of that is followed)
    .i16
    bcs :+
    rts                                 ; (taken: on, beside)
:   .a16
    .i16
    lda a:CAR_PASS, x
    and #(PS_CAR | PS_MERGE)
    ora #(PS_ON | PS_HOME)
    ora a:LN_U0Y
    sta a:CAR_PASS, x
    lda a:CAR_HOME, x
    jmp fgtl_switch
