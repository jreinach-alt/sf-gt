; =============================================================================
; fgt_race.asm — SUPERFORGE GT: the race kernel
; =============================================================================
; Scene-scoped (included inside the race scope). The including ROM supplies,
; at global scope: fgt_sin_bin (the fgt_sin claim) and fgt_grid_tab (per track
; six grid slots of 6 B: x.w, y.w, heading.w in 65536ths of a turn).
;
; UNITS. Position: whole texels (CF_X / CF_Y) plus an 8-bit fraction (CF_FX /
; CF_FY). Speed: 8.8 texels per frame. Heading: 65536 = one turn, 0 = north
; (world -y), clockwise positive, so forward = (sin h, -cos h).
;
; THE CARS BLOCK. state.toml declares one `cars` array; field f of car c is at
; US_CARS + f * FGT_CAR_STRIDE + c * 2. Kernels take X = c * 2 and name a
; field as CAR_<FIELD>, x. The block must sit in the low-RAM mirror because it
; is reached with DB = 0 absolute addressing.
.assert US_CARS_SIZE = FGT_CAR_FIELDS * FGT_CAR_STRIDE, error, "fgt_race: state.toml's cars block is not FGT_CAR_FIELDS fields of six words"
.assert US_CARS + US_CARS_SIZE <= (1 << 13), error, "fgt_race: the cars block left the low-RAM mirror — it is addressed with DB=0"
CAR_X        = US_CARS + CF_X * FGT_CAR_STRIDE
CAR_Y        = US_CARS + CF_Y * FGT_CAR_STRIDE
CAR_FX       = US_CARS + CF_FX * FGT_CAR_STRIDE
CAR_FY       = US_CARS + CF_FY * FGT_CAR_STRIDE
CAR_OX       = US_CARS + CF_OX * FGT_CAR_STRIDE
CAR_OY       = US_CARS + CF_OY * FGT_CAR_STRIDE
CAR_H        = US_CARS + CF_H * FGT_CAR_STRIDE
CAR_VD       = US_CARS + CF_VD * FGT_CAR_STRIDE
CAR_SPD      = US_CARS + CF_SPD * FGT_CAR_STRIDE
CAR_SPF      = US_CARS + CF_SPF * FGT_CAR_STRIDE
CAR_MODEL    = US_CARS + CF_MODEL * FGT_CAR_STRIDE
CAR_PAINT    = US_CARS + CF_PAINT * FGT_CAR_STRIDE
CAR_CTL      = US_CARS + CF_CTL * FGT_CAR_STRIDE
CAR_WP       = US_CARS + CF_WP * FGT_CAR_STRIDE
CAR_LAP      = US_CARS + CF_LAP * FGT_CAR_STRIDE
CAR_SURF     = US_CARS + CF_SURF * FGT_CAR_STRIDE
CAR_ACCROW   = US_CARS + CF_ACCROW * FGT_CAR_STRIDE
CAR_GRIPROW  = US_CARS + CF_GRIPROW * FGT_CAR_STRIDE
CAR_STEERROW = US_CARS + CF_STEERROW * FGT_CAR_STRIDE
CAR_VMAX     = US_CARS + CF_VMAX * FGT_CAR_STRIDE
CAR_BRAKE    = US_CARS + CF_BRAKE * FGT_CAR_STRIDE
CAR_AISPD    = US_CARS + CF_AISPD * FGT_CAR_STRIDE
CAR_PLACE    = US_CARS + CF_PLACE * FGT_CAR_STRIDE
CAR_TURN     = US_CARS + CF_TURN * FGT_CAR_STRIDE
CAR_STUCK    = US_CARS + CF_STUCK * FGT_CAR_STRIDE
CAR_LOST     = US_CARS + CF_LOST * FGT_CAR_STRIDE
CAR_PROG     = US_CARS + CF_PROG * FGT_CAR_STRIDE
CAR_AITOP    = US_CARS + CF_AITOP * FGT_CAR_STRIDE
CAR_LANE     = US_CARS + CF_LANE * FGT_CAR_STRIDE
CAR_LINE     = US_CARS + CF_LINE * FGT_CAR_STRIDE
CAR_LWP      = US_CARS + CF_LWP * FGT_CAR_STRIDE
CAR_LDX      = US_CARS + CF_LDX * FGT_CAR_STRIDE
CAR_LDY      = US_CARS + CF_LDY * FGT_CAR_STRIDE
.assert US_PROGI < (1 << 13), error, "fgt_race: US_PROGI left the low-RAM mirror"
.assert US_LINEB < (1 << 13), error, "fgt_race: US_LINEB left the low-RAM mirror"
.assert CAR_Y = CAR_X + FGT_CAR_STRIDE && CAR_FY = CAR_FX + FGT_CAR_STRIDE && CAR_OY = CAR_OX + FGT_CAR_STRIDE, error, "fgt_race: the y-axis fields are not one stride after the x-axis fields"
RC_MAG   = ES_FGT_RC + 0                ; |unit component| (0..256)
RC_SGN   = ES_FGT_RC + 2                ; non-zero = negate the product
RC_ACC   = ES_FGT_RC + 4                ; magnitude product accumulator
RC_SCL   = ES_FGT_RC + 6                ; the unsigned 8.8 scale
RC_STEPX = ES_FGT_RC + 8                ; signed 8.8 step, this frame
RC_STEPY = ES_FGT_RC + 10
RC_T     = ES_FGT_RC + 12
RC_LV    = ES_FGT_RC + 14               ; five stat levels (fgtr_stats input)
RC_PTR   = ES_FGT_RC + 20               ; a 24-bit ROM pointer
RC_PATHB = ES_FGT_RC + 24               ; this track's offset in the path blob
RC_PATHN = ES_FGT_RC + 26               ; ...and its waypoint count
RC_SURFB = ES_FGT_RC + 28               ; this track's offset in the surfaces
RC_BAND  = ES_FGT_RC + 30               ; the car's speed band * 2
RC_CAR   = ES_FGT_RC + 32               ; the car being stepped (car * 2)
RC_D0    = ES_FGT_RC + 34
RC_D1    = ES_FGT_RC + 36
RC_D2    = ES_FGT_RC + 38
.assert RC_D2 + 2 - ES_FGT_RC = ES_FGT_RC_SIZE, error, "fgt_race: the scratch layout does not fill its DP claim"
.assert FGT_GAME_FORMAT = 1, error, "fgt_race: fgt_game.inc format changed"
.assert GR_REC = 16 && US_GRID_SIZE = GR_REC * FGT_N_CARS, error, "fgt_race: the grid block is not six 16-byte records"
.assert US_GRID + US_GRID_SIZE <= (1 << 13), error, "fgt_race: the grid block left the low-RAM mirror"
.assert ES_R_FGT_STATS_SIZE >= FGT_OFF_AISPD + FGT_LEVELS * 2, error, "fgt_race: the stats claim is smaller than the generated tables"

FGT_WORLD_MASK = (1 << 12) - 1          ; the world torus, texels
FGT_GRID_REC   = 6                      ; bytes per grid slot record
FGT_GRID_TRACK = 6 * FGT_GRID_REC       ; bytes per track in fgt_grid_tab

; --- fgtr_unit: heading -> the forward unit vector --------------------------
; CONTRACT fgtr_unit
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = a heading (65536 = a turn, 0 = north, clockwise)
;   out:      RC_STEPX = sin h, RC_STEPY = -cos h (signed 8.8, 256 = 1.0)
;   clobbers: A, X, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgtr_unit:
    .a16
    .i16
    .repeat 6
        lsr                             ; 1024 table steps per turn
    .endrepeat
    asl                                 ; word index
    tax
    lda f:fgt_sin_bin, x
    sta z:RC_STEPX
    txa
    clc
    adc #(1 << 9)                       ; + a quarter turn: cos
    and #((1 << 11) - 1)
    tax
    lda f:fgt_sin_bin, x
    eor #$FFFF
    inc a
    sta z:RC_STEPY
    rts

; --- fgtr_scale: (unit * scale) >> 8, signed by the unit --------------------
; In: A16 = unit component (signed 8.8, |u| <= 256); RC_SCL = unsigned 8.8
; scale. Out: A16 = signed 8.8 product. In/out A16 I16. Clobbers X and the
; RC_MAG / RC_SGN / RC_ACC scratch.
; WIDTH-RISK: the multiplier ports are 8-bit; every A8 load takes the LOW byte
; of a DP word on purpose. Each A8 window is a balanced sep/rep.
fgtr_scale:
    .a16
    .i16
    stz z:RC_SGN
    cmp #$8000
    bcc @mag
    eor #$FFFF
    inc a
    inc z:RC_SGN
@mag:
    .a16
    .i16
    sta z:RC_MAG
    sep #$20
    .a8
    lda z:RC_MAG
    sta a:$4202
    lda z:RC_SCL
    sta a:$4203                         ; |u|.lo * scale.lo
    xba                                 ; 3  — eight cycles before RDMPY is
    xba                                 ; 3    valid; A and flags are dead here
    nop                                 ; 2
    rep #$20
    .a16
    lda a:$4216
    xba
    and #255                            ; >> 8
    sta z:RC_ACC
    sep #$20
    .a8
    lda z:RC_SCL + 1                    ; (WRMPYA still holds |u|.lo: a write
    sta a:$4203                         ; to WRMPYB alone starts the next one)
                                        ; |u|.lo * scale.hi
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    clc
    adc z:RC_ACC
    sta z:RC_ACC
    lda z:RC_MAG
    cmp #256                            ; |u| = 1.0 exactly: + scale
    bcc @sign
    lda z:RC_SCL
    clc
    adc z:RC_ACC
    sta z:RC_ACC
@sign:
    .a16
    .i16
    lda z:RC_ACC
    ldx z:RC_SGN
    beq @out
    eor #$FFFF
    inc a
@out:
    .a16
    .i16
    rts

; --- fgtr_mul12: (a * b) >> 12, both unsigned -------------------------------
; (Here rather than in fgt_cars, which needs it: the multiplier has ONE owner
; per scene, and this feature holds the claim.)
; WIDTH-RISK: four 8x8 products; each A8 window is a balanced sep/rep and the
; RDMPY read waits the multiplier's eight cycles (xba xba nop).
.macro FGTR_MUL8 opa, opb
    sep #$20
    .a8
    lda opa
    sta a:$4202
    lda opb
    sta a:$4203
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
.endmacro
; CONTRACT fgtr_mul12
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       RC_STEPX = |u| (12.4, up to 13 bits), RC_STEPY = k (8.8, up to
;             11 bits)
;   out:      A = (RC_STEPX * RC_STEPY) >> 12
;   clobbers: A, N, Z, C, RC_ACC, RC_T
;   assumes:  nothing
;   tail:     rts
fgtr_mul12:
    .a16
    .i16
    FGTR_MUL8 z:RC_STEPX, z:RC_STEPY            ; ul * kl
    xba
    and #255
    lsr
    lsr
    lsr
    lsr                                 ; >> 12
    sta z:RC_ACC
    FGTR_MUL8 z:RC_STEPX, z:RC_STEPY + 1        ; ul * kh
    sta z:RC_T
    FGTR_MUL8 z:RC_STEPX + 1, z:RC_STEPY        ; uh * kl
    clc
    adc z:RC_T
    lsr
    lsr
    lsr
    lsr                                 ; >> 4
    clc
    adc z:RC_ACC
    sta z:RC_ACC
    FGTR_MUL8 z:RC_STEPX + 1, z:RC_STEPY + 1    ; uh * kh
    asl
    asl
    asl
    asl                                 ; << 4
    clc
    adc z:RC_ACC
    rts

; --- fgtr_smul: signed value * signed 8.8 unit -> signed value --------------
; CONTRACT fgtr_smul
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the value (|value| under 32768), Y = the unit component
;             (signed 8.8, |u| <= 256)
;   out:      A = (value * unit) >> 8, signed
;   clobbers: A, X, Y, N, Z, C, RC_MAG, RC_SGN, RC_ACC, RC_SCL
;   assumes:  nothing
;   tail:     rts
fgtr_smul:
    .a16
    .i16
    cmp #$8000
    bcc @pos
    eor #$FFFF
    inc a
    sta z:RC_SCL
    tya
    jsr fgtr_scale
    eor #$FFFF
    inc a
    rts
@pos:
    .a16
    .i16
    sta z:RC_SCL
    tya
    jmp fgtr_scale

; --- fgtr_stats: five stat levels -> car X's rows in the stat tables --------
; In: X = car * 2; RC_LV + 0..4 = acc, top, grip, brk, hnd (a byte each; any
; value — each is clamped to 0..FGT_LEVELS-1). In/out A16 I16. Clobbers A, Y,
; RC_T.
; WIDTH-RISK: the level bytes are read with A16 loads and masked to the low
; byte; the neighbouring byte each load also fetches is discarded.
.macro FGTR_LEVEL slot
    lda z:RC_LV + slot
    and #255
    cmp #128                            ; a tuning part can take a level below 0
    bcc :+
    lda #0
:   cmp #FGT_LEVELS
    bcc :+
    lda #(FGT_LEVELS - 1)
:
.endmacro
fgtr_stats:
    .a16
    .i16
    FGTR_LEVEL 1                        ; top
    sta z:RC_T
    asl
    phx
    tax
    lda f:fgt_stats_bin + FGT_OFF_VMAX, x
    plx
    sta a:CAR_VMAX, x
    FGTR_LEVEL 0                        ; acc
    asl
    asl
    asl
    asl
    clc
    adc z:RC_T                          ; acc * 16 + top
    asl
    asl
    asl
    asl
    asl                                 ; 32 bytes per row
    clc
    adc #FGT_OFF_ACCTOP
    sta a:CAR_ACCROW, x
    FGTR_LEVEL 2                        ; grip
    sta z:RC_T
    asl
    asl
    asl
    asl
    asl
    clc
    adc #FGT_OFF_GRIP
    sta a:CAR_GRIPROW, x
    lda z:RC_T
    asl
    phx
    tax
    lda f:fgt_stats_bin + FGT_OFF_AISPD, x
    plx
    lsr                                 ; 8.8 -> x/128, capped to a byte
    cmp #255
    bcc :+
    lda #255
:   .a16
    .i16
    sta a:CAR_AISPD, x
    FGTR_LEVEL 3                        ; brk
    asl
    phx
    tax
    lda f:fgt_stats_bin + FGT_OFF_BRAKE, x
    plx
    xba
    and #255                            ; 1/65536 units -> 8.8 per frame
    sta a:CAR_BRAKE, x
    FGTR_LEVEL 4                        ; hnd
    asl
    asl
    asl
    asl
    asl
    clc
    adc #FGT_OFF_STEER
    sta a:CAR_STEERROW, x
    rts

; --- fgtr_arm: the track's tables and six cars on the grid (scene enter) ----
; CONTRACT fgtr_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      every car field written (the block is not zero-initialised),
;             the cars on their grid slots with their stat rows resolved, the
;             camera behind car 0 and its origin shadows set
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  forced blank — the scene_mgr enter contract
;   tail:     rts
fgtr_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtr_arm"
    ; (the steering fields only: the race's first frame is a dear one —
    ; clearing the followers' fields too took the setup frame of a race on
    ; SUNSET BAY to 255 of 262 lines. fgtl_arm sets a follower's own.)
    lda #0
    ldx #(CF_ST * FGT_CAR_STRIDE - 2)
:   sta a:US_CARS, x
    dex
    dex
    bpl :-
    ; ---- this track's slices of the path and surface blobs -----------------
    lda z:FGT_TRACK
    xba
    sta z:RC_SURFB                      ; track * 256
    asl
    sta z:RC_T                          ; track * 512
    asl
    asl
    clc
    adc z:RC_T                          ; track * 2560 = * 2048 + * 512
    sta z:RC_PATHB
    lda z:FGT_TRACK
    asl
    tax
    lda a:fgt_pathn_tab, x
    sta z:RC_PATHN
    ; Y = track * 36 = track * 32 + track * 4: this track's grid records
    lda z:FGT_TRACK
    asl
    asl
    sta z:RC_T
    asl
    asl
    asl
    clc
    adc z:RC_T
    clc
    adc #(5 * FGT_GRID_REC)             ; car 0 (the player) takes the LAST
    tay                                 ; slot; cars 1..5 take slots 4..0
    ldx #0
@car:
    .a16
    .i16
    phx
    tyx
    lda f:fgt_grid_tab + 0, x
    sta z:RC_STEPX
    lda f:fgt_grid_tab + 2, x
    sta z:RC_STEPY
    lda f:fgt_grid_tab + 4, x
    plx
    sta a:CAR_H, x
    sta a:CAR_VD, x
    lda z:RC_STEPX
    sta a:CAR_X, x
    sta a:CAR_OX, x
    lda z:RC_STEPY
    sta a:CAR_Y, x
    sta a:CAR_OY, x
    ; every car starts having passed the last waypoint before the line: the
    ; next one it must reach is the line itself. (Seeded further back, the
    ; front row stood BEYOND its next waypoints and turned round for them.)
    lda z:RC_PATHN
    dec a
    sta a:CAR_WP, x
    lda #FGT_PROG_BIAS
    sta a:CAR_PROG, x
    ; ---- this car's orders (state.toml `grid`, written by the menu): its
    ; model, its paint, and five stat levels -> its rows in the stat tables --
    phy
    txa
    asl
    asl
    asl                                 ; car * 2 * 8 = GR_REC bytes per car
    tay
    lda a:US_GRID + GR_MODEL, y
    and #7
    sta a:CAR_MODEL, x
    lda a:US_GRID + GR_PAINT, y
    and #255
    sta a:CAR_PAINT, x
    sep #$20
    .a8
    lda a:US_GRID + GR_LV + 0, y
    sta z:RC_LV + 0
    lda a:US_GRID + GR_LV + 2, y
    sta z:RC_LV + 1
    lda a:US_GRID + GR_LV + 4, y
    sta z:RC_LV + 2
    lda a:US_GRID + GR_LV + 6, y
    sta z:RC_LV + 3
    lda a:US_GRID + GR_LV + 8, y
    sta z:RC_LV + 4
    rep #$20
    .a16
    lda a:US_GRID + GR_DRV, y
    and #255
    asl                                 ; two bytes a driver
    pha                                 ; (the driver's record, past fgtr_stats)
    jsr fgtr_stats
    lda #$FFFF
    sta a:CAR_LWP, x                    ; (no line worked out yet)
    ; ---- the driver: its share of the corner pace, and of the top speed -------
    ply
    cpx #0
    beq @nodriver                       ; (the player's car has none)
    sep #$20
    .a8
    lda a:fgt_driver_tab + 0, y
    sta a:$4202
    lda a:CAR_AISPD, x
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    .repeat 7
        lsr                             ; / 128
    .endrepeat
    cmp #255
    bcc :+
    lda #255
:   .a16
    .i16
    sta a:CAR_AISPD, x
    ; top speed * share / 256: two byte products (the top speed is 8.8)
    sep #$20
    .a8
    lda a:fgt_driver_tab + 1, y
    sta a:$4202
    lda a:CAR_VMAX, x
    sta a:$4203
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    xba
    and #255
    sta z:RC_T                          ; (lo * share) >> 8
    sep #$20
    .a8
    lda a:CAR_VMAX + 1, x
    sta a:$4203                         ; ($4202 still holds the share)
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    clc
    adc z:RC_T
    sta a:CAR_AITOP, x
    ; ---- its line through a bend (+ the inside, - out wide): by its grid
    ; place, which is its place in the field's pace — the quick cars hold the
    ; inside, the slow ones go wide (tools/fgt/gen_game_data.py AI_LINE_BY_CAR)
    lda a:fgt_line_tab, x
    sta a:CAR_LINE, x
    ; ---- its lane on a straight: the side of the grid it started on. Cars
    ; 1, 3 and 5 take grid slots 4, 2 and 0, on the left; 2 and 4 the right
    ; (tools/fgt/trackgeom.py grid_slots) — so nobody crosses at the lights
    txa
    and #2
    beq :+
    lda #.loword(-FGT_AI_LANE)         ; an odd car: the left
    bra :++
:   .a16
    .i16
    lda #FGT_AI_LANE
:   .a16
    .i16
    sta a:CAR_LANE, x
    bra @drivered
@nodriver:
    .a16
    .i16
    lda a:CAR_VMAX, x                   ; (it drives itself home after the flag)
    sta a:CAR_AITOP, x
@drivered:
    .a16
    .i16
    ply
    tya
    sec
    sbc #FGT_GRID_REC
    tay
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcs :+
    jmp @car                            ; (bcc is out of range)
:   .a16
    .i16
    ; ---- every rival's line for its first target, now (the screen is dark):
    ; worked out on the first frames instead, all five landed on one PAL
    ; two-tick frame of a full grid — the start, already the dearest frame
    stz a:US_LGEOI
    lda #FGT_GEO_ARM
    jsr fgtr_geo                        ; (the line's geometry: the first waypoints)
    ldx #FGT_CAR_STRIDE - 2
@line:
    .a16
    .i16
    jsr fgtr_line
    dex
    dex
    bne @line
    jsr fgtl_arm                        ; (baked lines: the followers' setup)
    lda a:CAR_H
    sta z:US_CAM_H
    stz z:US_TICKS
    stz z:US_PHASE
    lda #FGT_COUNTDOWN
    sta z:US_TIMER
    stz z:US_CLOCK + 0
    stz z:US_CLOCK + 2
    stz z:US_CLOCK + 4
    stz z:US_DONE
    stz z:US_EV
    stz z:US_SLIP
    stz z:US_PAUSE
    stz z:US_WRONG
    stz a:US_PROGI
    stz a:US_MPULL
    lda #1
    sta z:US_GEAR
    sta z:US_REV                        ; idling (what the first tick would
                                        ; make it: the fade-in shows the HUD)
    lda #FGT_N_CARS
    sta z:US_PLACE
    stz a:US_PLN                        ; (the badge's tally)
    jsr fgtr_camera
    rts

; --- fgtr_tick: one frame of the race ---------------------------------------
; TICK: ok — one race tick is 1/60 s on either console: a PAL machine runs a sixth tick in every fifth frame (scenes/race.asm)
; CONTRACT fgtr_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SUB (FGT_SUB_CATCH: a frame's second tick — no
;             edge-triggered input; FGT_SUB_FIRST: a second tick follows —
;             the running order, the engine note and the camera pose are
;             left to it — the gearbox is not: a manual box's limiter state
;             feeds the physics, audit-5 A5-1);
;             US_EV as the scene left it (events are OR-ed in, so two ticks
;             in one frame lose none)
;   out:      every car steered, driven, moved and tracked along the racing
;             line; contacts resolved; the camera origin shadows and the
;             wanted pose updated; this tick's events added to US_EV
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  once per frame from the scene tick, pads already latched
;   tail:     rts
fgtr_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtr_tick"
    inc z:US_TICKS
    lda z:US_PHASE
    bne @racing
    ; ---- the grid: everything holds until the lights go out ----------------
    dec z:US_TIMER
    bne @lights
    inc z:US_PHASE
    lda #EV_GO
    tsb z:US_EV
    bra @grid
@lights:
    .a16
    .i16
    lda z:US_TIMER                      ; a light comes on as each of the last
    cmp #(3 * 60 - 1)                   ; three seconds begins
    beq @beep
    cmp #(2 * 60 - 1)
    beq @beep
    cmp #(1 * 60 - 1)
    bne @grid
@beep:
    .a16
    .i16
    lda #EV_COUNT
    tsb z:US_EV
@grid:
    .a16
    .i16
    lda #FGT_GEO_TICK                   ; (the rest of the line's geometry)
    jsr fgtr_geo
    jsr fgtr_engine
    jmp fgtr_camera
@racing:
    .a16
    .i16
    ; ---- START pauses a running race (not in its first second: the start
    ; lights still own the banner's tiles then) -----------------------------
    cmp #1
    bne @run
    lda z:US_CLOCK + 2
    ora z:US_CLOCK + 4
    beq @run
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne :+                              ; a catch-up tick: the press was taken
    lda z:ES_INP_PRESS
    and #JOY_START
    beq :+
    lda z:US_PAUSE
    eor #1
    sta z:US_PAUSE
    lda #EV_PAUSE
    tsb z:US_EV
:   .a16
    .i16
    lda z:US_PAUSE
    beq @run
    dec z:US_TICKS                      ; paused: this was not a tick
    rts
@run:
    .a16
    .i16
    ; one rival's line may be worked out on an EVEN tick, none on an odd one
    ; (fgtr_line): so a PAL two-tick frame does at most one. The rule is the
    ; tick's, not the frame's, so both consoles work out the same lines on the
    ; same ticks (audit-5 A5-1's identity). Two a frame took a PAL frame in
    ; the pack to 297/312 lines and once over (audit-6 A6-3).
    lda z:US_TICKS
    and #1
    sta a:US_LINEB
    ldx #0
@car:
    .a16
    .i16
    stx z:RC_CAR
    jsr fgtr_car
    ldx z:RC_CAR
    bne :+
    FGT_PROF 7                          ; (profiling: the player's car done)
:   .a16
    .i16
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcc @car
    FGT_PROF 8                          ; (profiling: the five rivals done)
    jsr fgtr_collide
    jsr fgtr_rules
    ; the gearbox every tick when it is the player's: a manual box's limiter
    ; / labour state (US_MPULL) is an input to the next tick's physics, so it
    ; may not wait for the second tick of a PAL frame (audit-5 A5-1: it did,
    ; and a manual career's race on PAL drifted from the NTSC race). An
    ; automatic box feeds nothing but the note, the HUD and the sound, so on
    ; the first of a PAL frame's two ticks it still waits (a line of the
    ; dearest frames — audit-6 A6-3). The engine NOTE always waits (fgtr_engine
    ; skips it on the first tick).
    lda z:US_SUB
    and #FGT_SUB_FIRST
    beq @gearbox
    lda a:US_SAV + SV_OPT
    and #OPT_MANUAL
    beq @geared
@gearbox:
    .a16
    .i16
    jsr fgtr_engine
@geared:
    .a16
    .i16
    ; ---- the camera eases onto the player's heading: a quarter of the gap --
    lda a:CAR_H
    sec
    sbc z:US_CAM_H
    cmp #$8000
    ror
    cmp #$8000
    ror                                 ; arithmetic >> 2
    bne :+
    lda a:CAR_H                         ; inside four units: land exactly
    sta z:US_CAM_H
    bra @cam
:   .a16
    .i16
    clc
    adc z:US_CAM_H
    sta z:US_CAM_H
@cam:
    .a16
    .i16
    lda z:US_SUB
    and #FGT_SUB_FIRST
    bne :+                              ; (the pose is asked for once a frame)
    jsr fgtr_camera
:   .a16
    .i16
    rts

; --- fgtr_car: one car, one frame -------------------------------------------
; In: RC_CAR = X = car * 2. In/out A16 I16.
fgtr_car:
    .a16
    .i16
    lda a:CAR_SPD, x
    .repeat 7
        lsr                             ; half-texel bands
    .endrepeat
    cmp #FGT_BANDS
    bcc :+
    lda #(FGT_BANDS - 1)
:   .a16
    .i16
    asl
    sta z:RC_BAND
    cpx #0
    bne @rival
    lda a:CAR_PLACE                     ; over the line: the car drives itself
    bne @rival
    jsr fgtr_pad
    bra @drive
@rival:
    .a16
    .i16
    ; ---- on a circuit with baked lines a rival FOLLOWS one (fgt_lines.asm):
    ; no steering, pedals or slide — its run along the line is its position.
    ; (The player's car, driving itself home after the flag, still steers.)
    cpx #0
    beq @steer
    lda a:US_BAKED
    beq @steer
    jmp fgtl_car
@steer:
    .a16
    .i16
    jsr fgtr_ai
@drive:
    .a16
    .i16
    ldx z:RC_CAR
    jsr fgtr_grip
    jsr fgtr_speed
    jsr fgtr_step
    jsr fgtr_track
    jmp fgtr_rescue

; --- fgtr_pad: the player's controls -----------------------------------------
; B accelerates, Y brakes, A is the handbrake, left / right steer at the car's
; own rate for its speed band; with manual gears chosen (the career's
; OPT_MANUAL) R changes up and L down. In/out A16 I16. Clobbers A, X, Y.
fgtr_pad:
    .a16
    .i16
    ldy #0
    lda z:ES_INP_CUR
    and #JOY_B
    beq :+
    ldy #CTL_GAS
:   .a16
    .i16
    lda z:ES_INP_CUR
    and #JOY_Y
    beq :+
    tya
    ora #CTL_BRAKE
    tay
:   .a16
    .i16
    lda z:ES_INP_CUR
    and #JOY_A
    beq :+
    tya
    ora #CTL_HAND
    tay
:   .a16
    .i16
    sty a:CAR_CTL
    ; manual gears: R up, L down — a press each (the second tick of a PAL
    ; two-tick frame takes none: a press is one press)
    lda a:US_SAV + SV_OPT
    and #OPT_MANUAL
    beq @noshift
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne @noshift
    lda z:ES_INP_PRESS
    and #JOY_R
    beq :+
    lda z:US_GEAR
    cmp #5
    bcs :+
    inc z:US_GEAR
    lda #EV_SHIFT
    tsb z:US_EV
:   .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_L
    beq @noshift
    lda z:US_GEAR
    cmp #2
    bcc @noshift
    dec z:US_GEAR
    lda #EV_SHIFT
    tsb z:US_EV
@noshift:
    .a16
    .i16
    ; SELECT: put the car back on the racing line (a way out of any corner a
    ; barrier can make; it costs all the car's speed and never gains ground)
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne :+
    lda z:ES_INP_PRESS
    and #JOY_SELECT
    beq :+
    ldx #0
    jsr fgtr_rescue_now
:   .a16
    .i16
    lda a:CAR_STEERROW
    clc
    adc z:RC_BAND
    tax
    lda f:fgt_stats_bin, x
    sta z:RC_T
    ; on the HANDBRAKE the nose comes round half as fast again, and the tyres
    ; let go (fgtr_grip): handbrake and steer together is how a car is turned
    ; in tighter than its tyres hold. (It was the foot brake at first — and
    ; then braking into any corner, which is ordinary driving, slid the car.)
    lda a:CAR_CTL
    and #CTL_HAND
    beq :+
    lda z:RC_T
    lsr
    clc
    adc z:RC_T
    sta z:RC_T
:   .a16
    .i16
    lda z:ES_INP_CUR
    and #JOY_LEFT
    beq :+
    lda a:CAR_H
    sec
    sbc z:RC_T
    sta a:CAR_H
:   .a16
    .i16
    lda z:ES_INP_CUR
    and #JOY_RIGHT
    beq :+
    lda a:CAR_H
    clc
    adc z:RC_T
    sta a:CAR_H
:   .a16
    .i16
    rts

; --- fgtr_wp_rec: waypoint A -> X = its record's offset in the path blob ----
; CONTRACT fgtr_wp_rec
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = a waypoint index (may run past the end by less than one lap)
;   out:      X = the byte offset of its 8-byte record in fgt_paths_bin,
;             A = the wrapped index
;   clobbers: A, X, N, Z, C
;   assumes:  fgtr_arm has set the track's path offset and count
;   tail:     rts
fgtr_wp_rec:
    .a16
    .i16
    cmp z:RC_PATHN
    bcc :+
    sbc z:RC_PATHN
:   .a16
    .i16
    pha
    asl
    asl
    asl
    clc
    adc z:RC_PATHB
    tax
    pla
    rts

; --- fgtr_ai: a rival's controls ---------------------------------------------
; Aim FGT_AI_LOOK waypoints ahead — at the point the car's own line puts
; beside the centre line there (fgtr_line): the cross product of the travel direction
; with the offset to that point is the lateral miss, and the heading turns
; toward it in proportion, capped at the car's own steering rate. Throttle
; and brake hold the racing line's advised speed, scaled to this car's grip.
; In: RC_CAR = car * 2. In/out A16 I16. Clobbers A, X, Y.
fgtr_ai:
    .a16
    .i16
    ldx z:RC_CAR
    ; ---- a waypoint passed since its line was worked out: work it out, if
    ; this tick may (US_LINEB: one, on an even tick). Here, before the
    ; alternate-tick aim below, so that ANY car may take an even tick's turn:
    ; inside the aim, the odd cars (which aim on odd ticks) never got one, and
    ; drove the centre line for the race (found in round 3's own remediation)
    lda a:CAR_WP, x
    cmp a:CAR_LWP, x
    beq :+
    lda a:US_LINEB
    bne :+
    inc a:US_LINEB
    jsr fgtr_line
:   .a16
    .i16
    ; a rival re-aims on alternate frames (odd cars on odd frames); between
    ; them it keeps the turn and the pedals it last chose
    txa
    lsr
    eor z:US_TICKS
    and #1
    beq @aim
    lda a:CAR_TURN, x
    clc
    adc a:CAR_H, x
    sta a:CAR_H, x
    rts
@aim:
    .a16
    .i16
    lda a:CAR_WP, x
    clc
    adc #FGT_AI_LOOK
    jsr fgtr_wp_rec
    ldy z:RC_CAR
    lda f:fgt_paths_bin + 0, x
    sec
    sbc a:CAR_X, y
    jsr fgtr_wrap
    sta z:RC_D0                         ; dx
    lda f:fgt_paths_bin + 2, x
    sec
    sbc a:CAR_Y, y
    jsr fgtr_wrap
    sta z:RC_D1                         ; dy
    lda f:fgt_paths_bin + 5, x
    and #255
    sta z:RC_D2                         ; the advised speed code
    ; ---- ...or rather beside it: this car's own line (fgtr_line works the
    ; offset out once a waypoint, above; here it is two additions) ---------
    tyx
    lda z:RC_D0
    clc
    adc a:CAR_LDX, x
    sta z:RC_D0
    lda z:RC_D1
    clc
    adc a:CAR_LDY, x
    sta z:RC_D1
    ; ---- lateral miss = sin * dy + cos * dx (forward = (sin, -cos)) --------
    lda a:CAR_VD, x
    jsr fgtr_unit                       ; RC_STEPX = sin, RC_STEPY = -cos
    lda z:RC_D1
    ldy z:RC_STEPX
    jsr fgtr_amul
    pha
    lda #0
    sec
    sbc z:RC_STEPY
    tay
    lda z:RC_D0
    jsr fgtr_amul
    sta z:RC_D0
    pla
    clc
    adc z:RC_D0                         ; + = the point is to the right
    ; ---- turn = miss * 32, capped at the steering rate ---------------------
    ldx z:RC_CAR
    pha
    lda a:CAR_STEERROW, x
    clc
    adc z:RC_BAND
    tax
    lda f:fgt_stats_bin, x
    sta z:RC_T                          ; the rate cap
    ldx z:RC_CAR
    pla
    bmi @left
    cmp #(1 << 10)
    bcs @rcap
    asl
    asl
    asl
    asl
    asl
    cmp z:RC_T
    bcc @radd
@rcap:
    .a16
    .i16
    lda z:RC_T
@radd:
    .a16
    .i16
    sta a:CAR_TURN, x
    clc
    adc a:CAR_H, x
    sta a:CAR_H, x
    bra @pace
@left:
    .a16
    .i16
    eor #$FFFF
    inc a
    cmp #(1 << 10)
    bcs @lcap
    asl
    asl
    asl
    asl
    asl
    cmp z:RC_T
    bcc @lsub
@lcap:
    .a16
    .i16
    lda z:RC_T
@lsub:
    .a16
    .i16
    eor #$FFFF
    inc a
    sta a:CAR_TURN, x
    clc
    adc a:CAR_H, x
    sta a:CAR_H, x
@pace:
    .a16
    .i16
    ; ---- target speed = code * pace >> 4 (code: 255 = 8 texels/frame) ------
    sep #$20
    .a8
    lda z:RC_D2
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
    ; ---- ...and never more than this driver takes the car to on a straight ----
    cmp a:CAR_AITOP, x
    bcc :+
    lda a:CAR_AITOP, x
:   .a16
    .i16
    sta z:RC_T
    sta z:RC_D1                         ; (the pace before any easing: the brake's)
    ; ---- catch-up: a rival well AHEAD of the player eases off (nobody behind
    ; ever speeds up). The gap is in waypoints of the line, laps included ------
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
    ldy #CTL_GAS
    lda a:CAR_SPD, x
    cmp z:RC_T
    bcc @set                            ; under the pace: throttle
    ldy #0
    sec
    sbc z:RC_D1                         ; well over the UNEASED pace: brake.
    bcc @set                            ; Over the eased one only, it coasts
    cmp #40                             ; down (the easing used to brake a
    bcc @set                            ; rival on a straight — audit-5 A5-4)
    ldy #CTL_BRAKE
@set:
    .a16
    .i16
    tya
    sta a:CAR_CTL, x
    rts

; fgtr_amul: fgtr_smul's product, by fgtr_lmul's one multiply when the value
; is under 256 either way (the same result: fgtr_smul's high-byte multiply is
; then zero) — the rivals' aims, where the target is a few waypoints off, in
; one PAL frame's dearest work (audit-6 A6-3). In/out as fgtr_smul.
fgtr_amul:
    .a16
    .i16
    cmp #256
    bcc @small
    cmp #.loword(-255)
    bcs @small
    jmp fgtr_smul
@small:
    .a16
    .i16
    jmp fgtr_lmul

; --- fgtr_lmul: (a * u) >> 8 for a SMALL signed a ----------------------------
; One hardware multiply where fgtr_smul takes two: a is a few texels (|a|
; under 256), u a unit component (signed 8.8, |u| <= 256; 1.0 exactly gives
; a). Rounds toward zero, like fgtr_smul.
; In: A = a, Y = u. Out: A. In/out A16 I16. Clobbers Y, RC_MAG, RC_SGN.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep).
fgtr_lmul:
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
    tay
    lda z:RC_SGN
    eor #1
    sta z:RC_SGN
    tya
:   .a16
    .i16
    cmp #256
    bcc @mul
    lda z:RC_MAG                        ; |u| = 1.0
    bra @sign
@mul:
    .a16
    .i16
    sep #$20
    .a8
    sta a:$4202                         ; |u|
    lda z:RC_MAG
    sta a:$4203                         ; * |a|
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    xba
    and #255                            ; >> 8
@sign:
    .a16
    .i16
    ldy z:RC_SGN
    beq :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    rts

; --- fgtr_geo: the racing line's geometry, per waypoint, for fgtr_line ------
; Worked out once a race into US_LGEO, A waypoints a call from US_LGEOI on:
; the first FGT_GEO_ARM at race setup (all the cars' first targets), then
; FGT_GEO_TICK a tick through the countdown — the whole line is done long
; before the green (FGT_PATH_MAX / FGT_GEO_TICK ticks of FGT_COUNTDOWN). All
; at setup took over two frames of a scene change, and the scene was still
; arming when its first frames ran. Eight bytes a waypoint:
;   +0  cos h   ) right of travel at the waypoint, signed 8.8 (heading h):
;   +2  sin h   ) a lateral offset of d texels is (d cos h, d sin h)
;   +4  t       the turn across it — heading one waypoint on less heading one
;               before, 256ths of a turn, + to the right — clamped to
;               +-FGT_AI_TURN (a signed byte)
;   +5  room    texels from the centre line a car's aim may go: the record's
;               half width less FGT_AI_MARGIN (a byte, never below 0)
;   +6  cut     what aiming FGT_AI_LOOK waypoints ahead cuts off a bend here,
;               signed texels toward the turn: t (clamped to +-FGT_AI_CUTMAX)
;               * FGT_AI_CUT / 16
; (Round 3 first worked all this out in fgtr_line, on the race's dearest
; frames; audit-6 A6-3.)
; In: A = how many; RC_PATHB / RC_PATHN set. In/out A16 I16. Clobbers A, X,
; Y, RC_D0..RC_D2, RC_T, RC_STEPX, RC_STEPY.
; WIDTH-RISK: one A8 window for the multiplier, one for the byte stores (each
; a balanced sep/rep); the stack holds the heading before, a word.
.assert US_LGEO_SIZE >= 8 * FGT_PATH_MAX, error, "fgt_race: US_LGEO is too small for the longest racing line"
.assert FGT_AI_TURN < 128 && FGT_AI_CUTMAX < 128, error, "fgt_race: fgtr_geo stores t as a signed byte"
.assert (FGT_PATH_MAX - FGT_GEO_ARM + FGT_GEO_TICK - 1) / FGT_GEO_TICK < FGT_COUNTDOWN - 2, error, "fgt_race: the countdown is too short to fill US_LGEO"
.assert FGT_GEO_ARM > FGT_AI_LOOK + 1, error, "fgt_race: the cars' first targets are not filled at setup"
fgtr_geo:
    .a16
    .i16
    pha                                 ; [how many]
@wp:
    .a16
    .i16
    lda a:US_LGEOI
    cmp z:RC_PATHN
    bcc :+
    jmp @done                           ; (every waypoint filled)
:   .a16
    .i16
    sta z:RC_D0                         ; i
    lda z:RC_D0
    clc
    adc z:RC_PATHN
    dec a                               ; i - 1, kept positive
    jsr fgtr_wp_rec
    lda f:fgt_paths_bin + 4, x
    and #255
    pha                                 ; [heading before]
    lda z:RC_D0
    inc a
    jsr fgtr_wp_rec
    lda f:fgt_paths_bin + 4, x
    sec
    sbc 1, s
    and #255
    cmp #128
    bcc :+
    ora #$FF00                          ; (a byte of turn, signed)
:   .a16
    .i16
    sta z:RC_D1                         ; t, unclamped
    pla
    ; ---- the cut: t clamped to the cut's range, * FGT_AI_CUT / 16 -----------
    lda z:RC_D1
    ldy #0
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    iny
:   .a16
    .i16
    cmp #FGT_AI_CUTMAX
    bcc :+
    lda #FGT_AI_CUTMAX
:   .a16
    .i16
    sep #$20
    .a8
    sta a:$4202
    lda #FGT_AI_CUT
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
    cpy #0
    beq :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sta z:RC_D2                         ; the cut, signed texels toward the turn
    ; ---- t for the blend: clamped to +-FGT_AI_TURN --------------------------
    lda z:RC_D1
    cmp #$8000
    bcs @tneg
    cmp #FGT_AI_TURN
    bcc @t
    lda #FGT_AI_TURN
    bra @t
@tneg:
    .a16
    .i16
    cmp #.loword(-FGT_AI_TURN)
    bcs @t
    lda #.loword(-FGT_AI_TURN)
@t:
    .a16
    .i16
    sta z:RC_D1
    ; ---- this waypoint: its room and its right of travel --------------------
    lda z:RC_D0
    jsr fgtr_wp_rec
    lda f:fgt_paths_bin + 6, x
    and #255
    sec
    sbc #FGT_AI_MARGIN
    bcs :+
    lda #0
:   .a16
    .i16
    sta z:RC_T                          ; the room
    lda f:fgt_paths_bin + 4, x
    xba
    and #$FF00                          ; the heading, 65536 a turn
    jsr fgtr_unit                       ; RC_STEPX = sin, RC_STEPY = -cos
    lda z:RC_D0
    asl
    asl
    asl
    tax
    lda #0
    sec
    sbc z:RC_STEPY
    sta f:US_LGEO_LONG + 0, x           ; cos
    lda z:RC_STEPX
    sta f:US_LGEO_LONG + 2, x           ; sin
    lda z:RC_D2
    sta f:US_LGEO_LONG + 6, x           ; the cut
    sep #$20
    .a8
    lda z:RC_D1
    sta f:US_LGEO_LONG + 4, x           ; t (the low byte: signed)
    lda z:RC_T
    sta f:US_LGEO_LONG + 5, x           ; the room
    rep #$20
    .a16
    inc a:US_LGEOI
    lda 1, s
    dec a
    sta 1, s
    beq @done
    jmp @wp
@done:
    .a16
    .i16
    pla
    rts

; --- fgtr_line: car X's aim, beside the centre line ---------------------------
; A rival does not drive ON the centre line. On a straight it keeps to its
; lane (CAR_LANE: the side of the grid it started from); through a corner it
; takes its line (CAR_LINE, by its grid place: + toward the inside, - out
; wide), and between the two it blends as the road turns harder: by
; t / FGT_AI_TURN, t the turn across its target waypoint (US_LGEO: fgtr_geo).
; The inside of a right turn is the right of the road, so the line is signed
; by the turn:
;     offset = lane + (line * sign(t) - lane) * |t| / FGT_AI_TURN
; kept within the waypoint's room (its half width less FGT_AI_MARGIN). That
; is where the car should DRIVE; the point it AIMS at is moved out by what
; aiming FGT_AI_LOOK waypoints ahead cuts off the bend (the waypoint's cut,
; fgtr_geo). Before that correction every rival, whatever its line, drove 8
; to 25 texels inside the centre line through the bends, and on the walled
; circuit 2 to 5 % of the race off the road. The aim is turned into a world
; vector beside the centre line's point — right of travel is (cos h, sin h)
; — once a waypoint (CAR_LWP says which); fgtr_ai adds CAR_LDX / CAR_LDY to
; its aim between.
; At most one car works its line out, and only on an even race tick (US_LINEB,
; fgtr_tick / fgtr_ai): in a pack the cars cross waypoints together, and
; several of these in one PAL two-tick frame took it over 95 % of the frame
; (297 of 312 lines, and once a dropped frame — audit-6 A6-3). A car that
; waits keeps its last offset for a few ticks.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, RC_T, RC_STEPX, RC_STEPY,
; RC_MAG and RC_SGN (NOT RC_D0..RC_D2: fgtr_ai holds its aim there); X kept.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep);
; the stack holds the car, the waypoint's geometry offset and the offset —
; every push is a word (A16 / I16 throughout), and every path out pulls
; what it pushed.
.assert FGT_AI_TURN = 16, error, "fgt_race: fgtr_line divides by FGT_AI_TURN with four shifts"
fgtr_line:
    .a16
    .i16
    lda a:CAR_WP, x
    sta a:CAR_LWP, x
    lda a:CAR_LANE, x
    ora a:CAR_LINE, x
    bne @work
    stz a:CAR_LDX, x                    ; (the player's car, driving itself
    stz a:CAR_LDY, x                    ; home after the flag: the centre line)
    rts
@work:
    .a16
    .i16
    phx                                 ; [car]
    lda a:CAR_WP, x
    clc
    adc #FGT_AI_LOOK
    jsr fgtr_wp_rec                     ; A = the target, wrapped
    asl
    asl
    asl
    tax
    phx                                 ; [car, geo]
    lda f:US_LGEO_LONG + 4, x
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sta z:RC_T                          ; t, -16..16
    ; ---- the line, signed by the turn; less the lane ------------------------
    lda 3, s
    tax
    lda a:CAR_LINE, x
    ldy z:RC_T
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sec
    sbc a:CAR_LANE, x                   ; diff = line * sign(t) - lane
    ldy #0                              ; Y: the product's sign
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    iny
:   .a16
    .i16
    sta z:RC_STEPX                      ; |diff| (under 64)
    lda z:RC_T
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sep #$20
    .a8
    sta a:$4202                         ; |t|
    lda z:RC_STEPX
    sta a:$4203                         ; * |diff|
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    .repeat 4
        lsr                             ; / FGT_AI_TURN
    .endrepeat
    cpy #0
    beq :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    clc
    adc a:CAR_LANE, x                   ; the offset, + = right of travel
    pha                                 ; [car, geo, offset]
    ; ---- inside the room -----------------------------------------------------
    lda 3, s
    tax
    lda f:US_LGEO_LONG + 5, x
    and #255
    sta z:RC_T                          ; the room either side
    lda 1, s
    cmp #$8000
    bcs @oneg
    cmp z:RC_T
    bcc @oset
    lda z:RC_T
    bra @oset
@oneg:
    .a16
    .i16
    eor #$FFFF
    inc a
    cmp z:RC_T
    bcc :+
    lda z:RC_T
:   .a16
    .i16
    eor #$FFFF
    inc a
@oset:
    .a16
    .i16
    sec
    sbc f:US_LGEO_LONG + 6, x           ; the aim: out by the cut
    sta 1, s
    ; ---- as a world vector: (cos h, sin h) * the aim -------------------------
    lda f:US_LGEO_LONG + 0, x
    tay                                 ; cos
    lda 1, s
    jsr fgtr_lmul
    sta z:RC_STEPY
    lda 3, s
    tax
    lda f:US_LGEO_LONG + 2, x
    tay                                 ; sin
    lda 1, s
    jsr fgtr_lmul
    sta z:RC_STEPX
    pla                                 ; [car, geo] (the aim: done)
    pla                                 ; [car] (the geometry: done)
    plx
    lda z:RC_STEPY
    sta a:CAR_LDX, x
    lda z:RC_STEPX
    sta a:CAR_LDY, x
    rts

; fgtr_wrap: a world-coordinate difference -> the short signed way round the
; torus. In/out A16 I16. Preserves X, Y.
fgtr_wrap:
    .a16
    .i16
    and #FGT_WORLD_MASK
    cmp #((FGT_WORLD_MASK + 1) / 2)
    bcc :+
    ora #$F000
:   .a16
    .i16
    rts

; --- fgtr_grip: the slide model ----------------------------------------------
; The direction of travel may turn toward the heading by at most the grip row's
; entry for this speed band (halved off the road). Any excess is slip — how far
; the nose leads the tyres.
;
; Steering alone cannot start a slide, and neither can braking. On the road
; and off the handbrake the slip is held to FGT_SLIP_HOLD: a HELD d-pad is an
; arc at the tyres' limit, with the nose a few degrees inside it (the first
; build offered the d-pad the whole slide, and every car slid whenever left
; or right was held above about 100 km/h — the owner's play-test). A slide is
; asked for: on the HANDBRAKE, or with grass or sand under the car, the slip
; may run to FGT_SLIP_MAX; and when the handbrake comes off, what is left of
; it comes back FGT_SLIP_BACK a tick.
; Slip beyond FGT_SLIP_FREE scrubs speed.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, RC_T, RC_D0, RC_D1; X kept.
fgtr_grip:
    .a16
    .i16
    cpx #0
    bne :+
    stz z:US_SLIP                       ; the player's slip, for sound and smoke
:   .a16
    .i16
    lda a:CAR_GRIPROW, x
    clc
    adc z:RC_BAND
    phx
    tax
    lda f:fgt_stats_bin, x
    plx
    ldy a:CAR_SURF, x
    cpy #SURF_GRASS
    bcc :+
    lsr
:   .a16
    .i16
    sta z:RC_T                          ; this frame's grip
    stz z:RC_D1                         ; the side the nose leads on: 0 clockwise
    lda a:CAR_H, x
    sec
    sbc a:CAR_VD, x
    bpl :+
    eor #$FFFF
    inc a
    inc z:RC_D1
:   .a16
    .i16
    cmp z:RC_T
    beq :+
    bcs :++
:   .a16
    .i16
    jmp @snap                           ; the tyres can follow: no slip
:   .a16
    .i16
    sbc z:RC_T
    sta z:RC_D0                         ; slip
    ; ---- how much of it stands ------------------------------------------------
    lda a:CAR_CTL, x
    and #CTL_HAND
    bne @loose
    cpy #SURF_GRASS
    bcs @loose
    lda z:RC_D0
    cmp #(FGT_SLIP_HOLD + 1)
    bcc @have
    sbc #FGT_SLIP_BACK                  ; (carry set) a slide coming back
    cmp #FGT_SLIP_HOLD
    bcs :+
    lda #FGT_SLIP_HOLD
:   .a16
    .i16
    sta z:RC_D0
    bra @have
@loose:
    .a16
    .i16
    lda z:RC_D0
    cmp #FGT_SLIP_MAX
    bcc @have
    lda #FGT_SLIP_MAX
    sta z:RC_D0
@have:
    .a16
    .i16
    ; ---- the travel direction follows by the grip; the nose leads it by the slip
    lda z:RC_D1
    bne @anti
    lda a:CAR_VD, x
    clc
    adc z:RC_T
    sta a:CAR_VD, x
    clc
    adc z:RC_D0
    sta a:CAR_H, x
    bra @scrub
@anti:
    .a16
    .i16
    lda a:CAR_VD, x
    sec
    sbc z:RC_T
    sta a:CAR_VD, x
    sec
    sbc z:RC_D0
    sta a:CAR_H, x
@scrub:
    .a16
    .i16
    cpx #0
    bne :+
    lda z:RC_D0
    sta z:US_SLIP
:   .a16
    .i16
    lda z:RC_D0
    sec
    sbc #FGT_SLIP_FREE
    bcs :+
    rts                                 ; inside what the tyres take for nothing
:   .a16
    .i16
    .repeat 7
        lsr
    .endrepeat
    sta z:RC_D0
    lda a:CAR_SPD, x
    sec
    sbc z:RC_D0
    bcs :+
    lda #0
:   .a16
    .i16
    sta a:CAR_SPD, x
    rts
@snap:
    .a16
    .i16
    lda a:CAR_H, x
    sta a:CAR_VD, x
    rts

; --- fgtr_speed: throttle, brake, coast and the surface's drag ---------------
; In: X = car * 2. In/out A16 I16. Clobbers A, Y; X kept.
fgtr_speed:
    .a16
    .i16
    lda a:CAR_CTL, x
    and #CTL_BRAKE
    bne @brake
    lda a:CAR_CTL, x
    and #CTL_GAS
    beq @coast
    cpx #0
    bne :+
    lda a:US_MPULL                      ; manual gears (fgtr_engine): on the
    bmi @coast                          ; limiter the engine pulls nothing
:   .a16
    .i16
    lda a:CAR_ACCROW, x
    clc
    adc z:RC_BAND
    phx
    tax
    lda f:fgt_stats_bin, x              ; 1/65536 texel per frame, per frame
    plx
    ldy a:CAR_SURF, x
    cpy #SURF_GRASS
    bcc :+
    lsr
:   .a16
    .i16
    cpx #0
    bne @pull
    ldy a:US_MPULL                      ; ...and in too high a gear it labours
    beq @pull
:   lsr
    dey
    bne :-
@pull:
    .a16
    .i16
    clc
    adc a:CAR_SPF, x                    ; + the fraction carried (0..255)
    tay
    and #255
    sta a:CAR_SPF, x
    tya
    xba
    and #255
    clc
    adc a:CAR_SPD, x
    cmp a:CAR_VMAX, x
    bcc @surf
    lda a:CAR_VMAX, x
    bra @surf
@brake:
    .a16
    .i16
    lda a:CAR_SPD, x
    sec
    sbc a:CAR_BRAKE, x
    bcs @surf
    lda #0
    bra @surf
@coast:
    .a16
    .i16
    lda a:CAR_SPD, x
    beq @surf
    dec a
@surf:
    .a16
    .i16
    sta a:CAR_SPD, x
    ; ---- the handbrake drags at half the brakes' rate, whatever the pedals do
    lda a:CAR_CTL, x
    and #CTL_HAND
    beq @nohand
    lda a:CAR_BRAKE, x
    lsr
    sta z:RC_D0
    lda a:CAR_SPD, x
    sec
    sbc z:RC_D0
    bcs :+
    lda #0
:   .a16
    .i16
    sta a:CAR_SPD, x
@nohand:
    .a16
    .i16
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

; --- fgtr_step: move, read the surface, and bounce off a wall ----------------
; TICK: ok — a step of one race tick, not of a frame (see fgtr_tick)
; In: X = car * 2. In/out A16 I16. Clobbers A, Y; X kept.
fgtr_step:
    .a16
    .i16
    lda a:CAR_X, x
    sta a:CAR_OX, x
    lda a:CAR_Y, x
    sta a:CAR_OY, x
    jsr fgtr_move
    jsr fgtr_surface
    cmp #SURF_WALL
    bne @free
    cpx #0
    bne :+
    lda #EV_WALL
    tsb z:US_EV
:   .a16
    .i16
    ; ---- a glancing touch slides: keep the half of the step that is free ---
    lda a:CAR_Y, x
    sta z:RC_D2                         ; the y it tried
    lda a:CAR_OY, x
    sta a:CAR_Y, x
    jsr fgtr_surface                    ; the x half alone
    cmp #SURF_WALL
    bne @slid
    lda z:RC_D2
    sta a:CAR_Y, x
    lda a:CAR_OX, x
    sta a:CAR_X, x
    jsr fgtr_surface                    ; the y half alone
    cmp #SURF_WALL
    bne @slid
    lda a:CAR_OY, x                     ; head on: back where it was...
    sta a:CAR_Y, x
    lda a:CAR_SPD, x
    lsr
    lsr                                 ; ...with a quarter of the speed
    sta a:CAR_SPD, x
    lda #SURF_ROAD
    sta a:CAR_SURF, x
    rts
@slid:
    .a16
    .i16
    lda a:CAR_SPD, x                    ; the barrier takes a sixteenth a frame
    lsr
    lsr
    lsr
    lsr
    eor #$FFFF
    sec
    adc a:CAR_SPD, x
    sta a:CAR_SPD, x
@free:
    .a16
    .i16
    rts

; --- fgtr_surface: the surface code under car X ------------------------------
; Reads the tile id straight from the track's world in ROM (the picture's own
; source, so collision can never disagree with it) and maps it through the
; track's surface table. In: X = car * 2. Out: A = CAR_SURF = the code.
; In/out A16 I16. Clobbers Y; X kept.
; WIDTH-RISK: one A8 window for the bank byte and the tile fetch, a balanced
; sep/rep; the tile id is masked to a byte in A16 before it becomes an index.
fgtr_surface:
    .a16
    .i16
    lda a:CAR_Y, x
    lsr
    lsr
    lsr
    and #((1 << 9) - 1)
    sta z:RC_D0                         ; tile y
    and #63
    xba
    asl                                 ; * 512: its row inside the window
    sta z:RC_D1
    lda a:CAR_X, x
    lsr
    lsr
    lsr
    and #((1 << 9) - 1)
    clc
    adc z:RC_D1
    clc
    adc #ES_R_FGT_WORLD_T0_ADDR
    sta z:RC_PTR
    lda z:RC_D0
    .repeat 6
        lsr
    .endrepeat
    clc
    adc z:FGT_WCHUNK
    clc
    adc #ES_R_FGT_WORLD_T0_BANK
    sep #$20
    .a8
    sta z:RC_PTR + 2
    lda [<RC_PTR]
    rep #$20
    .a16
    and #255
    clc
    adc z:RC_SURFB
    phx
    tax
    lda f:fgt_surfaces_bin, x
    plx
    and #255
    cmp #(SURF_WALL + 1)
    bcc :+
    lda #SURF_ROAD                      ; the start line and painted run-off
:   .a16
    .i16
    sta a:CAR_SURF, x
    rts

; --- fgtr_track: has the car reached one of the next waypoints? --------------
; The racing line is the lap: a car has passed waypoint n when it comes within
; FGT_WP_REACH of it, and the next FGT_WP_LOOK are tried each frame so a wide
; line through a corner cannot strand it. Wrapping past the last waypoint
; begins a lap. In: X = car * 2. In/out A16 I16. Clobbers A, Y; X kept.
fgtr_track:
    .a16
    .i16
    lda a:CAR_WP, x
    sta z:RC_D0
    lda #FGT_WP_REACH
    sta z:RC_D2
    lda #(FGT_WP_REACH * 2 + 1)
    sta z:RC_T
    ; the next waypoint every frame; the look-ahead ones on this car's turn,
    ; one frame in four (cars take turns: the frame count plus the car number)
    ldy #1
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @count
    ldy #FGT_WP_LOOK
    ; a car that has been moving for two seconds without reaching one has
    ; left the line (a cut corner, a pit lane): on its turn it looks much
    ; further along, and much wider
    lda a:CAR_LOST, x
    cmp #FGT_LOST_SEEK
    bcc @count
    ldy #FGT_SEEK_LOOK
    lda #FGT_SEEK_REACH
    sta z:RC_D2
    lda #(FGT_SEEK_REACH * 2 + 1)
    sta z:RC_T
@count:
    .a16
    .i16
    sty z:RC_D1
@try:
    .a16
    .i16
    lda z:RC_D0
    inc a
    phx
    jsr fgtr_wp_rec
    sta z:RC_D0                         ; the candidate, wrapped
    lda f:fgt_paths_bin + 0, x
    sta z:RC_STEPX
    lda f:fgt_paths_bin + 2, x
    sta z:RC_STEPY
    plx
    lda z:RC_STEPX
    sec
    sbc a:CAR_X, x
    clc
    adc z:RC_D2
    and #FGT_WORLD_MASK
    cmp z:RC_T
    bcs @next
    lda z:RC_STEPY
    sec
    sbc a:CAR_Y, x
    clc
    adc z:RC_D2
    and #FGT_WORLD_MASK
    cmp z:RC_T
    bcs @next
    lda z:RC_D0
    cmp a:CAR_WP, x
    bcs @keep
    inc a:CAR_LAP, x                    ; wrapped: over the line
    cpx #0
    bne @keep
    ; ---- the player's lap: a chime, or the final-lap call ------------------
    lda a:CAR_LAP
    cmp #2
    bcc @keep                           ; the first crossing is the start
    sep #$20
    .a8
    lda f:US_LAPS_LONG
    rep #$20
    .a16
    and #255
    cmp a:CAR_LAP
    bcc @keep                           ; past the last lap: the flag (rules)
    beq :+
    lda #EV_LAP
    tsb z:US_EV
    bra @keep
:   .a16
    .i16
    lda #EV_FINAL
    tsb z:US_EV
@keep:
    .a16
    .i16
    lda z:RC_D0
    sta a:CAR_WP, x
    stz a:CAR_LOST, x
    ; just arrived at this waypoint: behind every car already past it, until
    ; this car's own turn to be measured (within six ticks)
    lda #(FGT_PROG_BIAS - FGT_WP_REACH)
    sta a:CAR_PROG, x
    rts
@next:
    .a16
    .i16
    dec z:RC_D1
    bne @try
    ; ---- nothing reached: a MOVING car is using up its allowance ------------
    lda a:CAR_SPD, x
    cmp #(1 << 8)
    bcc @out
    lda a:CAR_LOST, x
    inc a
    sta a:CAR_LOST, x
    cmp #FGT_LOST_TICKS
    bcc @out
    jmp fgtr_rescue_now                 ; ten seconds off the line: back on it
@out:
    .a16
    .i16
    rts

; --- fgtr_rescue: a car on the throttle and going nowhere goes back to the line
; Barriers can make a pocket (the inside of a right-angle corner) that a car
; aiming at a waypoint beyond it will press into for ever. Any car — a rival
; or the player — that has been on the throttle for FGT_STUCK_TICKS and is
; going nowhere is put back on the racing line: at the last waypoint it
; reached that is not ahead of it, at rest, facing along the circuit. It can
; only lose ground. "Going nowhere" is a speed below FGT_STUCK_SPD — or a
; tick that left the car on the texel it began on: a car square against a
; flat barrier keeps a speed (the barrier only bleeds it, and the throttle
; puts it back) and does not move. The count LEAKS rather than clears on a
; tick that did move the car: square against a flat barrier a car creeps a
; texel along it every second or so (its heading is never exactly the
; barrier's normal), and with a count that cleared on each of those texels
; it sat there for ever (found when the pinned-car test was made to hold the
; car square). A car that is really driving moves a texel at least every
; fourth tick and its count stays at nothing.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, the RC_D* / RC_T / RC_STEP*
; scratch and the multiplier's; X kept.
;
; CONTRACT fgtr_rescue
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2; its controls, speed, position and last position
;   out:      CAR_STUCK; a stuck car back on the line (fgtr_rescue_now)
;   clobbers: A, Y, N, Z, C, V, the RC scratch and the multiplier; X kept
;   assumes:  fgtr_arm has set the track's tables
;   tail:     rts, or fgtr_rescue_now's
fgtr_rescue:
    .a16
    .i16
    lda a:CAR_SPD, x
    cmp #FGT_STUCK_SPD
    bcs @texel
    ; slow — but not if it is the player's manual box labouring in too high a
    ; gear: that is the driver's choice of gear, not a barrier, and a car
    ; crawling off the grass in third was being put back on the line (audit-5
    ; A5-2). Such a car is judged by the texel rule alone, like a fast one.
    cpx #0
    bne @slow
    lda a:US_MPULL
    and #$7FFF                          ; (bit 15 is the limiter: not slow)
    beq @slow
@texel:
    .a16
    .i16
    lda a:CAR_X, x
    cmp a:CAR_OX, x
    bne @moved
    lda a:CAR_Y, x
    cmp a:CAR_OY, x
    bne @moved
@slow:
    .a16
    .i16
    lda a:CAR_CTL, x
    and #(CTL_GAS | CTL_BRAKE | CTL_HAND)
    cmp #CTL_GAS
    bne @free                           ; off the throttle, or on a brake too
    lda a:CAR_STUCK, x
    inc a
    sta a:CAR_STUCK, x
    cmp #FGT_STUCK_TICKS
    bcs fgtr_rescue_now
    rts
@free:
    .a16
    .i16
    stz a:CAR_STUCK, x
    rts
@moved:
    .a16
    .i16
    lda a:CAR_STUCK, x
    sec
    sbc #FGT_STUCK_BACK
    bcs :+
    lda #0
:   .a16
    .i16
    sta a:CAR_STUCK, x
    rts
; fgtr_rescue_now: X = car * 2 -> on the line at its waypoint, now.
fgtr_rescue_now:
    .a16
    .i16
    stz a:CAR_STUCK, x
    stz a:CAR_LOST, x
    lda #FGT_PROG_BIAS
    sta a:CAR_PROG, x
    ; ---- the waypoint to go back to: the last one reached, unless it is still
    ; ahead of the car (reach is a box round the waypoint, and on the grid the
    ; first waypoint is in front of the back rows) — then the one before it,
    ; and so on. A rescue never carries a car forward.
    lda #FGT_RESCUE_BACK
    sta z:RC_D2
    lda a:CAR_WP, x
    sta z:RC_T
    phx
@back:
    .a16
    .i16
    lda z:RC_T
    jsr fgtr_wp_rec
    lda 1, s
    tay                                 ; the car
    lda a:CAR_X, y
    sec
    sbc f:fgt_paths_bin + 0, x
    jsr fgtr_wrap
    sta z:RC_D0                         ; car - waypoint
    lda a:CAR_Y, y
    sec
    sbc f:fgt_paths_bin + 2, x
    jsr fgtr_wrap
    sta z:RC_D1
    lda f:fgt_paths_bin + 4, x
    and #255
    xba
    jsr fgtr_unit                       ; the line's direction at the waypoint
    lda z:RC_D0
    ldy z:RC_STEPX
    jsr fgtr_smul
    sta z:RC_D0
    lda z:RC_D1
    ldy z:RC_STEPY
    jsr fgtr_smul
    clc
    adc z:RC_D0                         ; how far past the waypoint the car is
    bpl @here
    dec z:RC_D2
    beq @here                           ; (the furthest back a rescue goes)
    lda z:RC_T
    bne :+
    lda z:RC_PATHN
:   .a16
    .i16
    dec a
    sta z:RC_T
    bra @back
@here:
    .a16
    .i16
    lda z:RC_T
    jsr fgtr_wp_rec
    lda f:fgt_paths_bin + 0, x
    sta z:RC_D0
    lda f:fgt_paths_bin + 2, x
    sta z:RC_D1
    lda f:fgt_paths_bin + 4, x
    and #255
    xba                                 ; 256ths of a turn -> heading units
    sta z:RC_D2
    plx
    lda z:RC_D0
    sta a:CAR_X, x
    sta a:CAR_OX, x
    lda z:RC_D1
    sta a:CAR_Y, x
    sta a:CAR_OY, x
    lda z:RC_D2
    sta a:CAR_H, x
    sta a:CAR_VD, x
    stz a:CAR_FX, x
    stz a:CAR_FY, x
    stz a:CAR_SPD, x
    stz a:CAR_SPF, x
    stz a:CAR_TURN, x
    lda #SURF_ROAD
    sta a:CAR_SURF, x
    cpx #0
    bne :+
    lda #EV_RESCUE
    tsb z:US_EV
:   .a16
    .i16
    jmp fgtl_rescued                    ; (a follower: back on its own line)

; --- fgtr_collide: car-to-car contact ----------------------------------------
; Every pair closer than FGT_CAR_RADIUS on both axes is pushed one texel apart
; along the axis they overlap least on, and the two speeds meet in the middle.
; In/out A16 I16. Clobbers A, X, Y.
fgtr_collide:
    .a16
    .i16
    ldx #0
@i:
    .a16
    .i16
    txa
    clc
    adc #2
    tay
@j:
    .a16
    .i16
    lda a:CAR_X, x
    sec
    sbc a:CAR_X, y
    clc
    adc #FGT_CAR_RADIUS
    and #FGT_WORLD_MASK
    cmp #(FGT_CAR_RADIUS * 2 + 1)
    bcc :+
    jmp @nextj                          ; (out of branch range)
:   .a16
    .i16
    sta z:RC_D0                         ; dx + R (0..2R)
    lda a:CAR_Y, x
    sec
    sbc a:CAR_Y, y
    clc
    adc #FGT_CAR_RADIUS
    and #FGT_WORLD_MASK
    cmp #(FGT_CAR_RADIUS * 2 + 1)
    bcc :+
    jmp @nextj                          ; (out of branch range)
:   .a16
    .i16
    sta z:RC_D1                         ; dy + R
    cpx #0
    bne :+
    lda #EV_CONTACT
    tsb z:US_EV
:   .a16
    .i16
    ; ---- the speeds meet in the middle -------------------------------------
    lda a:CAR_SPD, x
    clc
    adc a:CAR_SPD, y
    lsr
    sta a:CAR_SPD, x
    sta a:CAR_SPD, y
    ; ---- push apart: one texel each, along the larger separation -----------
    lda z:RC_D0
    sec
    sbc #FGT_CAR_RADIUS
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sta z:RC_T                          ; |dx|
    lda z:RC_D1
    sec
    sbc #FGT_CAR_RADIUS
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp z:RC_T
    bcs @alongy
    lda z:RC_D0
    cmp #FGT_CAR_RADIUS
    bcc @xneg
    lda a:CAR_X, x
    inc a
    and #FGT_WORLD_MASK
    sta a:CAR_X, x
    lda a:CAR_X, y
    dec a
    and #FGT_WORLD_MASK
    sta a:CAR_X, y
    ; (a follower pushed moves across the road: fgt_lines.asm fgtl_bump)
    jsr fgtl_px
    phx
    tyx
    jsr fgtl_mx
    plx
    bra @nextj
@xneg:
    .a16
    .i16
    lda a:CAR_X, x
    dec a
    and #FGT_WORLD_MASK
    sta a:CAR_X, x
    lda a:CAR_X, y
    inc a
    and #FGT_WORLD_MASK
    sta a:CAR_X, y
    jsr fgtl_mx
    phx
    tyx
    jsr fgtl_px
    plx
    bra @nextj
@alongy:
    .a16
    .i16
    lda z:RC_D1
    cmp #FGT_CAR_RADIUS
    bcc @yneg
    lda a:CAR_Y, x
    inc a
    and #FGT_WORLD_MASK
    sta a:CAR_Y, x
    lda a:CAR_Y, y
    dec a
    and #FGT_WORLD_MASK
    sta a:CAR_Y, y
    jsr fgtl_py
    phx
    tyx
    jsr fgtl_my
    plx
    bra @nextj
@yneg:
    .a16
    .i16
    lda a:CAR_Y, x
    dec a
    and #FGT_WORLD_MASK
    sta a:CAR_Y, x
    lda a:CAR_Y, y
    inc a
    and #FGT_WORLD_MASK
    sta a:CAR_Y, y
    jsr fgtl_my
    phx
    tyx
    jsr fgtl_py
    plx
@nextj:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcs :+
    jmp @j
:   .a16
    .i16
    inx
    inx
    cpx #(FGT_CAR_STRIDE - 2)
    bcs :+
    jmp @i
:   .a16
    .i16
    rts

; --- fgtr_rules: the clock, the flag and the running order ------------------
; In/out A16 I16. Clobbers A, X, Y.
fgtr_rules:
    .a16
    .i16
    ; ---- race time runs until the player takes the flag --------------------
    lda z:US_PHASE
    cmp #1
    bne @flag
    inc z:US_CLOCK + 0
    lda z:US_CLOCK + 0
    cmp #60
    bcc @flag
    stz z:US_CLOCK + 0
    inc z:US_CLOCK + 2
    lda z:US_CLOCK + 2
    cmp #60
    bcc @flag
    stz z:US_CLOCK + 2
    lda z:US_CLOCK + 4
    cmp #9
    bcs :+
    inc z:US_CLOCK + 4
    bra @flag
:   .a16
    .i16
    lda #59                             ; the readout has one minutes digit:
    sta z:US_CLOCK + 0                  ; it holds at 9'59"98
    sta z:US_CLOCK + 2
@flag:
    .a16
    .i16
    ; ---- a car that has begun one lap more than the race has is home -------
    sep #$20
    .a8
    lda f:US_LAPS_LONG
    rep #$20
    .a16
    and #255
    sta z:RC_T
    ldx #0
@home:
    .a16
    .i16
    lda a:CAR_PLACE, x
    bne @nexth
    lda z:RC_T
    cmp a:CAR_LAP, x
    bcs @nexth
    inc z:US_DONE
    lda z:US_DONE
    sta a:CAR_PLACE, x
    cpx #0
    bne @nexth
    lda #2
    sta z:US_PHASE                      ; the player is home
    lda #FGT_FINISH_HOLD
    sta z:US_TIMER
    lda #EV_FINISH
    tsb z:US_EV
@nexth:
    .a16
    .i16
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcc @home
    ; ---- the running order is for the HUD: once a frame is enough ------------
    lda z:US_SUB
    and #FGT_SUB_FIRST
    beq :+
    jmp @hold
:   .a16
    .i16
    ; ---- one car a tick: how far past its last waypoint it is, measured
    ; along the line there (the waypoint's own heading) -------------------------
    ldx a:US_PROGI
    jsr fgtr_prog
    lda a:US_PROGI
    inc a
    inc a
    cmp #FGT_CAR_STRIDE
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:US_PROGI
    ; ---- the player's position: one more than the cars further round. The
    ; order is lap, then waypoint, then distance past it; level counts as
    ; ahead, so a place is only shown once it is really taken ------------------
    lda a:CAR_PLACE
    bne @placed
    lda a:CAR_LAP
    xba
    asl                                 ; lap * 512 + waypoint: one sort key
    clc
    adc a:CAR_WP
    sta z:RC_T
    ldy #1
    ldx #2
@rank:
    .a16
    .i16
    lda a:CAR_LAP, x
    xba
    asl
    clc
    adc a:CAR_WP, x
    cmp z:RC_T
    bcc :+                              ; behind on waypoints
    bne @ahead
    lda a:CAR_PROG, x                   ; the same stretch: who is further on
    cmp a:CAR_PROG
    bcc :+
@ahead:
    .a16
    .i16
    iny
:   .a16
    .i16
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcc @rank
    ; ---- the place on the badge follows the count through a leaky tally.
    ; Two cars level swap the count on every round of the one-car-a-tick
    ; measure, so the count itself cannot be shown (audit-2 N3: 34 changes in
    ; a second). A count that DIFFERS from the place shown adds one to the
    ; tally, a count that agrees takes one off, and at FGT_PLACE_HOLD the
    ; badge takes the count. A steady new order shows in FGT_PLACE_HOLD
    ; counts; one that is right three counts in four, in twice that; an even
    ; flicker never — and a count flickering between two places that are
    ; BOTH not the badge's moves it once, to one of them, and then is such a
    ; flicker. Every differing count adds ONE, however far off it is. (Two
    ; other shapes were tried and are here so nobody tries them again: a run
    ; of twelve agreeing counts starved in a pack and sat seconds out of date
    ; — audit-3 A1; a tally that added the DISTANCE of the count made the
    ; badge hop between places two apart for as long as two rivals ran level
    ; with the player — audit-4 B1.)
    cpy z:US_PLACE
    bne :+
    lda a:US_PLN
    beq @hold
    dec a
    sta a:US_PLN
    bra @hold
:   .a16
    .i16
    lda a:US_PLN
    inc a
    sta a:US_PLN
    cmp #FGT_PLACE_HOLD
    bcc @hold
    sty z:US_PLACE
    lda #0
    sta a:US_PLN
    bra @hold
@placed:
    .a16
    .i16
    sta z:US_PLACE
@hold:
    .a16
    .i16
    ; ---- facing against the lap? The racing line carries its own heading ---
    lda a:CAR_WP
    jsr fgtr_wp_rec
    lda f:fgt_paths_bin + 4, x
    and #255
    sta z:RC_T
    lda a:CAR_H
    xba
    and #255
    sec
    sbc z:RC_T
    and #255                            ; the difference, 256ths of a turn
    cmp #80
    bcc @right
    cmp #((1 << 8) - 80 + 1)
    bcs @right
    lda a:CAR_SPD
    cmp #64                             ; ...and actually moving that way
    bcc @right
    lda z:US_WRONG
    cmp #(2 * FGT_WRONG_HOLD)
    bcs @wdone
    inc z:US_WRONG
    bra @wdone
@right:
    .a16
    .i16
    stz z:US_WRONG
@wdone:
    .a16
    .i16
    ; ---- after the flag: a pause, then the results -------------------------
    lda z:US_PHASE
    cmp #2
    bne @out
    dec z:US_TIMER
    bne @out
    inc z:US_PHASE                      ; 3: the scene leaves on its next tick
@out:
    .a16
    .i16
    rts

; --- fgtr_engine: the player's gear and rev step ----------------------------
; The speed as 64ths of the car's own top speed picks a gear and a place in
; its rev range (fgtr_gear_tab / fgtr_rev_tab); US_REV chases that one step a
; frame, so a gear change is heard as the note falling. On the grid the
; throttle revs a standing engine.
; With MANUAL gears (the career's OPT_MANUAL, while racing) the gear is the
; player's (fgtr_pad) and the table's is only what the speed would like:
; faster than the gear held reaches, the engine is on its limiter and pulls
; nothing; slower than it wants, the engine labours — its pull halved for each
; gear too high, twice at most — and the note sits low. US_MPULL carries that
; to fgtr_speed; it is 0 whenever the gearbox is the car's own.
; In/out A16 I16. Clobbers A, X.
; WIDTH-RISK: one A8 window for the divisor port, a balanced sep/rep; the
; quotient is read in A16 after the divider's sixteen cycles.
fgtr_engine:
    .a16
    .i16
    lda z:US_PHASE
    bne @run
    lda z:ES_INP_CUR
    and #JOY_B
    beq :+
    lda #14                             ; a blip against the lights
    jmp @chase
:   .a16
    .i16
    lda #1
    jmp @chase
@run:
    .a16
    .i16
    lda a:CAR_SPD
    sta a:$4204                         ; dividend: the speed, 8.8
    lda a:CAR_VMAX
    .repeat 6
        lsr                             ; divisor: top speed / 64
    .endrepeat
    bne :+
    inc a
:   .a16
    .i16
    sep #$20
    .a8
    sta a:$4206
    rep #$20
    .a16
    .repeat 7
        nop                             ; sixteen cycles before RDDIV is valid
    .endrepeat
    lda a:$4214
    cmp #64
    bcc :+
    lda #63
:   .a16
    .i16
    tax
    stz a:US_MPULL
    lda z:US_PHASE
    cmp #1
    bne @auto                           ; (the run to the pits is the car's own)
    lda a:US_SAV + SV_OPT
    and #OPT_MANUAL
    beq @auto
    lda a:fgtr_gear_tab, x
    and #255
    cmp z:US_GEAR
    beq @tab                            ; the gear this speed wants
    bcc @lug
    lda #$8000                          ; past the top of the gear held
    sta a:US_MPULL
    ldx #(FGT_REV_STEPS - 1)
    bra @note
@lug:
    .a16
    .i16
    eor #$FFFF
    sec
    adc z:US_GEAR                       ; gears too high: 1..4
    cmp #3
    bcc :+
    lda #2
:   .a16
    .i16
    sta a:US_MPULL
    lda a:fgtr_rev_tab, x
    and #255
    lsr
    ldx a:US_MPULL
    dex
    beq :+
    lsr
:   .a16
    .i16
    cmp #2
    bcs :+
    lda #2
:   .a16
    .i16
    tax
    bra @note
@auto:
    .a16
    .i16
    lda a:fgtr_gear_tab, x
    and #255
    cmp z:US_GEAR
    beq @tab
    sta z:US_GEAR
    lda #EV_SHIFT
    tsb z:US_EV
@tab:
    .a16
    .i16
    lda a:fgtr_rev_tab, x
    and #255
    tax
@note:
    .a16
    .i16
    lda z:US_SUB                        ; the first of a PAL frame's two ticks:
    and #FGT_SUB_FIRST                  ; the note is the second's to move (the
    beq :+                              ; frame-counted cadence it is tuned to)
    rts
:   .a16
    .i16
    lda a:CAR_CTL
    and #CTL_GAS
    bne :+
    txa                                 ; off the throttle the note sags
    sec
    sbc #4
    bcs @chase
    lda #0
    bra @chase
:   .a16
    .i16
    txa
@chase:
    .a16
    .i16
    cmp z:US_REV
    beq @done
    bcc :+
    inc z:US_REV
    rts
:   .a16
    .i16
    dec z:US_REV
@done:
    .a16
    .i16
    rts

; Speed in 64ths of top speed -> gear, and -> rev step. Five gears; first
; pulls from idle, the others from the middle of the range to the top.
FGTR_G2 = 17
FGTR_G3 = 29
FGTR_G4 = 41
FGTR_G5 = 53
fgtr_gear_tab:
    .repeat 64, Q
        .byte 1 + (Q >= FGTR_G2) + (Q >= FGTR_G3) + (Q >= FGTR_G4) + (Q >= FGTR_G5)
    .endrepeat
fgtr_rev_tab:
    .repeat 64, Q
        .if Q < FGTR_G2
            .byte 2 + Q * 20 / FGTR_G2
        .elseif Q < FGTR_G3
            .byte 11 + (Q - FGTR_G2) * 11 / (FGTR_G3 - FGTR_G2)
        .elseif Q < FGTR_G4
            .byte 11 + (Q - FGTR_G3) * 11 / (FGTR_G4 - FGTR_G3)
        .elseif Q < FGTR_G5
            .byte 11 + (Q - FGTR_G4) * 11 / (FGTR_G5 - FGTR_G4)
        .else
            .byte 11 + (Q - FGTR_G5) * 12 / (64 - FGTR_G5)
        .endif
    .endrepeat
    .byte 0                             ; (the A16 read of the last entry)

; --- fgtr_prog: car X's distance past its last waypoint, along the line -----
; (car - waypoint) . (the line's direction at that waypoint), in texels, plus
; FGT_PROG_BIAS so that a car still short of it compares below one beyond.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, RC_D0..RC_D2 and the
; multiply scratch; X kept.
fgtr_prog:
    .a16
    .i16
    phx
    lda a:CAR_WP, x
    jsr fgtr_wp_rec
    lda f:fgt_paths_bin + 0, x
    sta z:RC_D0
    lda f:fgt_paths_bin + 2, x
    sta z:RC_D1
    lda f:fgt_paths_bin + 4, x
    and #255
    xba
    jsr fgtr_unit                       ; RC_STEPX = sin, RC_STEPY = -cos
    plx
    phx
    lda a:CAR_Y, x
    sec
    sbc z:RC_D1
    jsr fgtr_wrap
    sta z:RC_D1                         ; dy
    lda a:CAR_X, x
    sec
    sbc z:RC_D0
    jsr fgtr_wrap                       ; dx
    ldy z:RC_STEPX
    jsr fgtr_smul
    sta z:RC_D0
    lda z:RC_D1
    ldy z:RC_STEPY
    jsr fgtr_smul
    clc
    adc z:RC_D0
    clc
    adc #FGT_PROG_BIAS
    plx
    sta a:CAR_PROG, x
    rts

; --- fgtr_move: step car X along its direction of travel --------------------
; In: X = car * 2. In/out A16 I16. Clobbers A, Y and the RC scratch; X kept.
fgtr_move:
    .a16
    .i16
    lda a:CAR_SPD, x
    beq @still
    sta z:RC_SCL
    phx
    lda a:CAR_VD, x
    jsr fgtr_unit
    lda z:RC_STEPX
    jsr fgtr_scale
    plx
    jsr fgtr_integrate
    phx
    lda z:RC_STEPY
    jsr fgtr_scale
    sta z:RC_T
    pla
    pha
    clc
    adc #FGT_CAR_STRIDE                 ; the y-axis fields, one stride on
    tax
    lda z:RC_T
    jsr fgtr_integrate
    plx
@still:
    .a16
    .i16
    rts

; --- fgtr_integrate: add a signed 8.8 step to one axis of one car -----------
; In: A16 = step; X = car * 2 for the x axis, car * 2 + FGT_CAR_STRIDE for y.
; In/out A16 I16. Clobbers A, Y.
fgtr_integrate:
    .a16
    .i16
    clc
    adc a:CAR_FX, x
    tay
    and #255
    sta a:CAR_FX, x
    tya
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00                          ; sign-extend the whole-texel part
:   .a16
    .i16
    clc
    adc a:CAR_X, x
    and #FGT_WORLD_MASK
    sta a:CAR_X, x
    rts

; --- fgtr_camera: the camera origin from car 0 and the camera heading -------
; The Mode 7 pivot sits FGT_CAR_AHEAD behind the car along the camera's
; forward axis (tools/fgt/geometry.py).
; CONTRACT fgtr_camera
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       car 0's position and US_CAM_H
;   out:      the Mode 7 origin and scroll (ES_FGT_M7ORG) and the pose asked
;             of the perspective (FGT_POSE_WANT)
;   clobbers: A, X, N, Z, C, RC_T, RC_SCL, RC_STEPX, RC_STEPY and the
;             multiplier's scratch (RC_MAG, RC_SGN, RC_ACC)
;   assumes:  fgtr_arm has placed the cars; the perspective feature is armed
;             if the pose is to be shown (the scene asks again after arming it)
;   tail:     rts
fgtr_camera:
    .a16
    .i16
    lda #FGT_CAR_AHEAD_88
    sta z:RC_SCL
    lda z:US_CAM_H
    jsr fgtr_unit
    lda z:RC_STEPX
    jsr fgtr_scale
    jsr fgtr_round
    sta z:RC_T
    lda a:CAR_X
    sec
    sbc z:RC_T
    and #FGT_WORLD_MASK
    sta z:ES_FGT_M7ORG + 0              ; M7X
    sec
    sbc #128
    sta z:ES_FGT_M7ORG + 4              ; HOFS = x - 128
    lda z:RC_STEPY
    jsr fgtr_scale
    jsr fgtr_round
    sta z:RC_T
    lda a:CAR_Y
    sec
    sbc z:RC_T
    and #FGT_WORLD_MASK
    sta z:ES_FGT_M7ORG + 2              ; M7Y
    sec
    sbc #FGT_PIVOT_LINE
    sta z:ES_FGT_M7ORG + 6              ; VOFS = y - the pivot line
    lda z:US_CAM_H
    .repeat 7
        lsr                             ; 512 poses per turn
    .endrepeat
    sta z:FGT_POSE_WANT
    rts

; fgtr_round: signed 8.8 in A -> the nearest whole number. In/out A16 I16.
fgtr_round:
    .a16
    .i16
    clc
    adc #128
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    rts
