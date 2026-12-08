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
CAR_AISPDD   = US_CARS + CF_AISPDD * FGT_CAR_STRIDE
CAR_LSURF    = US_CARS + CF_LSURF * FGT_CAR_STRIDE
.assert US_PROGI < (1 << 13), error, "fgt_race: US_PROGI left the low-RAM mirror"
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
.assert ES_R_FGT_STATS_SIZE >= FGT_OFF_AISPDD + FGT_LEVELS * 2, error, "fgt_race: the stats claim is smaller than the generated tables"
.assert US_ACCROW_SIZE = FGT_BANDS * 2 * FGT_N_CARS && US_ACCROW + US_ACCROW_SIZE <= (1 << 13), error, "fgt_race: the acceleration rows are not six of FGT_BANDS words in the low-RAM mirror (they are read with DB=0)"
.assert US_PGEAR_SIZE = FGT_BANDS && US_PGEAR + US_PGEAR_SIZE <= (1 << 13) && US_PDIV + US_PDIV_SIZE <= (1 << 13), error, "fgt_race: the player's gearbox tables are not in the low-RAM mirror"

FGT_WORLD_MASK = (1 << 12) - 1          ; the world torus, texels
FGT_GRID_REC   = 6                      ; bytes per grid slot record
FGT_GRID_TRACK = 6 * FGT_GRID_REC       ; bytes per track in fgt_grid_tab
FGT_HEAD_EW    = 1 << 14                ; a heading (65536ths) with this bit is east or west
                                        ; of an axis-aligned four (fgtr_wp_pt_far)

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
; In: X = car * 2; CAR_MODEL, x; RC_LV + 0..4 = acc, top, grip, brk, hnd (a
; byte each; any value — each is clamped to 0..FGT_LEVELS-1); RC_LV + 5 = the
; car's gearing (GR_GEAR: bit 0 its gearbox slot, bits 1..2 its final drive).
; In/out A16 I16. Clobbers A, Y, RC_T, RC_D0..RC_D2, RC_MAG, RC_ACC and the
; multiplier.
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
; thunks: the bank $80 routines the far bodies call, each behind a jsr (the
; routines' contracts: same registers, widths and flags in and out)
fgtr_slot_l:
    .a16
    .i16
    jsr fgtr_slot
    rtl
fgtl_arm_l:
    .a16
    .i16
    jsr fgtl_arm
    rtl
; CONTRACT fgtr_camera_l
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       fgtr_camera's
;   out:      fgtr_camera's
;   clobbers: A, X, N, Z, C, RC_T, RC_SCL, RC_STEPX, RC_STEPY, RC_MAG, RC_SGN, RC_ACC
;   assumes:  fgtr_camera's
;   tail:     rtl
fgtr_camera_l:
    .a16
    .i16
    jsr fgtr_camera
    rtl

.pushseg
.segment "FARCODE"
; (far: fgtr_stats is called only from the far code below)
fgtr_stats:
    .a16
    .i16
    ; ---- the engine and gearbox (tools/fgt/gearing.py): the car's combo
    ; record, GPTR[((model * 2 + slot) * 3 + final) * 16 + top] ------------
    FGTR_LEVEL 1                        ; top
    sta z:RC_T
    lda z:RC_LV + 5                     ; the gearing byte (GR_GEAR)
    and #7
    sta z:RC_D2
    lsr
    cmp #FGT_N_FINALS
    bcc :+
    lda #0                              ; (no such final drive: the standard)
:   .a16
    .i16
    sta z:RC_D1                         ; the final drive
    lda z:RC_D2
    lsr                                 ; C = the gearbox slot
    lda a:CAR_MODEL, x                  ; (0..7: fgtr_arm masked it)
    rol                                 ; model * 2 + slot
    sta z:RC_D2
    asl
    adc z:RC_D2                         ; * 3 (C clear: the sum is < 64)
    adc z:RC_D1                         ; + the final drive
    asl
    asl
    asl
    asl                                 ; * 16
    adc z:RC_T                          ; + top
    asl                                 ; a word each
    phx
    tax
    lda f:fgt_stats_bin + FGT_OFF_GPTR, x
    sta z:RC_D0                         ; the record's offset in the blob
    tax
    lda f:fgt_stats_bin + FGT_GC_VMAX, x
    plx
    jsr fgtr_lv_spd                     ; (max modes: a rival's x (1 + p))
    sta a:CAR_VMAX, x                   ; the top speed: the record's (a
                                        ; close box runs out of revs first)
    FGTR_LEVEL 0                        ; acc
    asl
    phx
    tax
    lda f:fgt_stats_bin + FGT_OFF_A0, x
    plx
    jsr fgtr_lv_car                     ; (max modes: a rival's pull
    jsr fgtr_lv_car                     ;  x (1 + p)^2, fgt_maxlv.asm)
    ldy a:US_PHYS + PF_PULL             ; (new tracks) the road's share of
    cpy #8                              ; the pull: (accel0 >> 3) x eighths
    beq :+                              ; (tarmac: accel0 as it is)
    lsr
    lsr
    lsr
    jsr fgtr_pf_mul
:   .a16
    .i16
    sta z:RC_D1                         ; accel0 (1/65536 texel a tick²)
    ; ---- the acceleration row: accel0 * G >> 7, band by band, into the
    ; car's 64 bytes of US_ACCROW (CAR_ACCROW: their offset) -----------------
    txa
    .repeat 5
        asl                             ; car * 2 * 32
    .endrepeat
    sta a:CAR_ACCROW, x
    tay
    clc
    adc #(FGT_LAUNCH_BANDS * 2)
    sta z:RC_MAG                        ; the end of its launch bands
    tya
    clc
    adc #(FGT_BANDS * 2)
    sta z:RC_D2                         ; the row's end
    phx
    ldx z:RC_D0                         ; X: the record's G bytes
    ; WIDTH-RISK: the multiplier ports take bytes — one A8 window a band,
    ; balanced sep/rep; X and Y stay 16-bit throughout
@band:
    .a16
    .i16
    sep #$20
    .a8
    lda f:fgt_stats_bin, x              ; G: 128ths of accel0
    beq @none
    sta a:$4202
    lda z:RC_D1                         ; accel0's low byte
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    .repeat 7
        lsr                             ; (lo * G) >> 7
    .endrepeat
    sta z:RC_ACC
    sep #$20
    .a8
    lda z:RC_D1 + 1                     ; accel0's high byte ($4202 still G)
    sta a:$4203
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    asl                                 ; (hi * G) << 8 >> 7
    adc z:RC_ACC                        ; (C clear: hi * G < 32768)
    cpy z:RC_MAG
    bcs @put
    cmp a:US_PHYS + PF_CAP              ; the launch: traction-limited (the cap at the road's eighths)
    bcc @put
    lda a:US_PHYS + PF_CAP
    bra @put
@none:
    .a8
    .i16
    rep #$20
    .a16
    lda #0                              ; past the top speed
@put:
    .a16
    .i16
    sta a:US_ACCROW, y
    inx
    iny
    iny
    cpy z:RC_D2
    bcc @band
    plx
    jsr fgtr_lv_row                     ; (max modes: a rival's row stretched)
    cpx #0
    bne @rows
    ; ---- the player's gearbox: the gear in each band and each gear's
    ; redline (fgtr_engine's HUD gear, rev needle and manual limiter) -------
    ldy #0
    lda #1
    sta z:RC_T                          ; the gear
@gear:
    .a16
    .i16
    lda z:RC_T
    cmp #5
    bcs @gput
    clc
    adc z:RC_D0
    tax
    lda f:fgt_stats_bin + FGT_GC_SHIFT - 1, x   ; the band the next gear begins at
    and #255
    sta z:RC_ACC
    cpy z:RC_ACC
    bcc @gput
    inc z:RC_T
    bra @gear
@gput:
    .a16
    .i16
    lda z:RC_T
    sep #$20
    .a8
    sta a:US_PGEAR, y
    rep #$20
    .a16
    iny
    cpy #FGT_BANDS
    bcc @gear
    ldx z:RC_D0
    ldy #0
@div:
    .a16
    .i16
    lda f:fgt_stats_bin + FGT_GC_DIV, x
    and #255
    sta a:US_PDIV, y
    inx
    iny
    iny
    cpy #10
    bcc @div
    ldx #0
@rows:
    .a16
    .i16
    FGTR_LEVEL 2                        ; grip
    sta z:RC_T
    .repeat 6
        asl                             ; 64 bytes a row: 32 bands
    .endrepeat
    clc
    adc a:US_PHYS + PF_GRIP             ; (FGT_OFF_GRIP, or the road's table)
    sta a:CAR_GRIPROW, x
    lda z:RC_T
    asl
    clc
    adc a:US_PHYS + PF_AISPD            ; (FGT_OFF_AISPD, or the road's row)
    phx
    tax
    lda f:fgt_stats_bin, x
    plx
    lsr                                 ; 8.8 -> x/128, capped to a byte
    jsr fgtr_lv_car                     ; (max modes: a rival's x (1 + p))
    cmp #255
    bcc :+
    lda #255
:   .a16
    .i16
    sta a:CAR_AISPD, x
    lda z:RC_T                          ; (int9) ...and on a dirt cell
    asl
    phx
    tax
    lda f:fgt_stats_bin + FGT_OFF_AISPDD, x
    plx
    lsr
    jsr fgtr_lv_car                     ; (max modes: a rival's x (1 + p))
    cmp #255
    bcc :+
    lda #255
:   .a16
    .i16
    sta a:CAR_AISPDD, x
    FGTR_LEVEL 3                        ; brk
    asl
    phx
    tax
    lda f:fgt_stats_bin + FGT_OFF_BRAKE, x
    plx
    xba
    and #255                            ; 1/65536 units -> 8.8 per frame
    ldy a:US_PHYS + PF_BRAKE            ; (new tracks) the road's share of
    cpy #8                              ; the brakes: x eighths >> 3
    beq :+
    jsr fgtr_pf_mul
    lsr
    lsr
    lsr
:   .a16
    .i16
    sta a:CAR_BRAKE, x
    FGTR_LEVEL 4                        ; hnd
    .repeat 6
        asl                             ; 64 bytes a row
    .endrepeat
    clc
    adc #FGT_OFF_STEER
    sta a:CAR_STEERROW, x
    rts
.popseg

; --- fgtr_slot: the grid slot a car starts from ------------------------------
; The player starts on the slot of the place it finished the last race in
; (SV_LAST: place 1 = slot 0, pole); a career's first race — or a byte out of
; range — the back (slot 5), as every race did before round 4. The rivals fill
; the other five in pace order: car 5 (the quickest) the front-most free slot,
; car 1 the rearmost. With the player at the back that is car c on slot 5 - c.
; CONTRACT fgtr_slot
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2; US_SAV + SV_LAST
;   out:      A = the car's grid slot, 0 (pole) .. 5
;   clobbers: A, N, Z, C, RC_D0
;   assumes:  nothing
;   tail:     rts
fgtr_slot:
    .a16
    .i16
    lda a:US_SAV + SV_LAST
    and #255
    dec a                               ; place 1..6 -> slot 0..5 (0 -> $FFFF)
    cmp #FGT_N_CARS
    bcc :+
    lda #(FGT_N_CARS - 1)               ; none yet, or out of range: the back
:   .a16
    .i16
    sta z:RC_D0                         ; the player's slot
    cpx #0
    beq @out                            ; (car 0: A is its slot)
    txa
    lsr
    eor #$FFFF
    sec
    adc #(FGT_N_CARS - 1)               ; 5 - c: its place in the pace order
    cmp z:RC_D0
    bcc @out                            ; ahead of the player's slot
    inc a                               ; ...or one further back
@out:
    .a16
    .i16
    rts

; --- the near entry of fgtr_arm: run once, at the race's enter, so
; the body is in the far code bank (FARCODE, vendor/rom/exhirom_6m.cfg),
; behind a jsl: the same registers and widths in and out, and the contract
; the body's.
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
    jsl fgtr_arm_far
    rts

.pushseg
.segment "FARCODE"
; --- the road physics profiles (new tracks, docs/fgt/newtracks_spec.md D5) ----
; A layout's profile (its record's LP_PHYS: tarmac, cobble, ice) is a row of
; fourteen words — tools/fgt/gen_game_data.py PROFILE, fgt_game.inc FGT_PROF<p>_*
; — copied to US_PHYS at the arm. fgtr_stats takes each car's grip row and
; pace row from the tables it names and builds the pull's and the brakes'
; eighths into the car's acceleration row and brake word; fgtr_grip (ROM0)
; reads the slide model's angles from it where it read immediates. Nothing
; is decided per tick: a profile costs the tick one cycle a compare.
fgt_prof_tab:
    .repeat 3, pfi
        .word .ident(.sprintf("FGT_PROF%d_GRIP", pfi)), .ident(.sprintf("FGT_PROF%d_AISPD", pfi))
        .word .ident(.sprintf("FGT_PROF%d_PULL", pfi)), .ident(.sprintf("FGT_PROF%d_BRAKE", pfi))
        .word .ident(.sprintf("FGT_PROF%d_CAP", pfi)), .ident(.sprintf("FGT_PROF%d_HOLD", pfi))
        .word .ident(.sprintf("FGT_PROF%d_HOLD1", pfi)), .ident(.sprintf("FGT_PROF%d_BACK", pfi))
        .word .ident(.sprintf("FGT_PROF%d_FREE", pfi)), .ident(.sprintf("FGT_PROF%d_MAX", pfi))
        .word .ident(.sprintf("FGT_PROF%d_SQUEAL", pfi)), .ident(.sprintf("FGT_PROF%d_SMOKE", pfi))
        .word .ident(.sprintf("FGT_PROF%d_RUMBLE", pfi)), .ident(.sprintf("FGT_PROF%d_OFFFX", pfi))
    .endrepeat
.assert FGT_PROF0_GRIP = FGT_OFF_GRIP && FGT_PROF0_AISPD = FGT_OFF_AISPD && FGT_PROF0_PULL = 8 && FGT_PROF0_BRAKE = 8 && FGT_PROF0_CAP = FGT_LAUNCH_CAP, error, "fgt_prof_tab: tarmac is not the game as it was"
.assert FGT_PROF0_SQUEAL = FGSN_SQUEAL_SLIP && FGT_PROF0_SMOKE = FGSN_SQUEAL_SLIP && FGT_PROF0_RUMBLE = 0 && FGT_PROF0_OFFFX = FX_DUST, error, "fgt_prof_tab: tarmac's squeal moved"
.assert FGT_PROF0_HOLD = FGT_SLIP_HOLD && FGT_PROF0_BACK = FGT_SLIP_BACK && FGT_PROF0_FREE = FGT_SLIP_FREE && FGT_PROF0_MAX = FGT_SLIP_MAX, error, "fgt_prof_tab: tarmac's slide angles moved"
.assert US_PHYS_SIZE = PF_REC, error, "fgt_prof_tab: state.toml's phys is not a record"
.assert ::FGT_N_PROFILES = 3, error, "fgt_prof_tab: three profiles are written out above (.repeat takes no outer-scope constant here)"

; CONTRACT fgtr_prof
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = the layout's record in fgt_lparam_tab (track * LP_REC);
;             US_LNDEC as fgtr_lv_arm left it
;   out:      US_PHYS; US_LNDEC and US_LNDEC2 at the profile's eighths
;   clobbers: A, X, Y, N, Z, C, V, RC_T
;   assumes:  called with jsr from FARCODE (fgtr_lparam), after fgtr_lv_arm
;             and before the cars' fgtr_stats
;   tail:     rts
fgtr_prof:
    .a16
    .i16
    lda f:fgt_lparam_tab + LP_PHYS, x
    and #255
    cmp #FGT_N_PROFILES
    bcc :+
    lda #PHYS_TARMAC                    ; (no such profile: tarmac)
:   .a16
    .i16
    asl
    asl
    sta z:RC_T                          ; x 4
    asl
    asl
    asl                                 ; x 32
    sec
    sbc z:RC_T                          ; x 28
    .assert PF_REC = 28, error, "fgtr_prof: a record is not twenty-eight bytes"
    tax
    ldy #0
@copy:
    .a16
    .i16
    lda f:fgt_prof_tab, x
    sta a:US_PHYS, y
    inx
    inx
    iny
    iny
    cpy #PF_REC
    bcc @copy
    ldy a:US_PHYS + PF_BRAKE            ; the followers' braking: the same
    cpy #8                              ; eighths as the cars' brakes
    beq @out
    lda a:US_LNDEC
    jsr fgtr_pf_mul
    lsr
    lsr
    lsr
    sta a:US_LNDEC
    asl
    sta a:US_LNDEC2
@out:
    .a16
    .i16
    rts

; fgtr_pf_mul: A x Y, Y = 1..8 (a profile's eighths), by adding.
; WIDTH-RISK: stack balance — one PHA and one PLY, both A16/I16 (2 bytes)
; CONTRACT fgtr_pf_mul
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the value (the product must fit a word), Y = 1..8
;   out:      A = A x Y
;   clobbers: Y, N, Z, C, V
;   assumes:  Y is not 0
;   tail:     rts
fgtr_pf_mul:
    .a16
    .i16
    pha
    lda #0
@add:
    .a16
    .i16
    clc
    adc 1, s
    dey
    bne @add
    ply                                 ; (drops the pushed word)
    rts

; --- fgtr_incor_far: is a car that reached no waypoint still INSIDE the course? --
; (audit-1 F6) A strict layout counts the ticks a moving car reaches no
; waypoint: OFF COURSE at FGT_STRICT_WARN, the rescue at FGT_STRICT_TICKS.
; But a car inside the cones that is not getting on — turned round, backing
; out of a spin — is not off the course: it is within the reach of the
; waypoint it last reached, of the next, or of the two before (FGTR_INCOR_BACK:
; a hundred texels of the course behind it). Those ticks are not counted, so
; WRONG WAY keeps its banner and its meaning there, as on every other layout.
; A car beyond the reach of both is off the course, and counted.
; WIDTH-RISK: stack balance — PHX, two PHA; two PLA, PLX: all 16-bit (2 bytes
; each). @near reads the car through 7, s (its return address, the count and
; the waypoint under it)
;
FGTR_INCOR_BACK = 2                     ; waypoints behind the last reached that still count as "inside"

; CONTRACT fgtr_incor_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2; US_LFLAGS, US_WPREACH, the track's path
;   out:      C set: do not count this tick (a strict layout, and the car is
;             within the reach of its last waypoint or the next). C clear:
;             count it (every other layout: always)
;   clobbers: A, Y, N, Z, V; X kept
;   assumes:  called with jsl from fgtr_track
;   tail:     rtl
fgtr_incor_far:
    .a16
    .i16
    lda a:US_LFLAGS
    and #LPF_STRICT
    beq @count
    phx                                 ; [the car]
    lda a:CAR_WP, x
    clc
    adc z:RC_PATHN
    sec
    sbc #FGTR_INCOR_BACK
    pha                                 ; [the waypoint tried]
    lda #(FGTR_INCOR_BACK + 2)
    pha                                 ; [how many are left]
@each:
    .a16
    .i16
    lda 3, s
    jsr @near
    bcs @in
    lda 3, s
    inc a
    sta 3, s
    lda 1, s
    dec a
    sta 1, s
    bne @each
    clc
@in:
    .a16
    .i16
    pla                                 ; (C kept)
    pla
    plx
    rtl
@count:
    .a16
    .i16
    clc
    rtl
@near:                                  ; A = a waypoint (less than two laps of them)
    .a16
    .i16
    cmp z:RC_PATHN
    bcc :+
    sbc z:RC_PATHN
:   .a16
    .i16
    cmp z:RC_PATHN
    bcc :+
    sbc z:RC_PATHN
:   .a16
    .i16
    asl
    asl
    asl
    clc
    adc z:RC_PATHB
    tax
    lda 7, s
    tay                                 ; the car
    lda a:CAR_X, y
    sec
    sbc f:fgt_paths_bin + 0, x
    jsr @dist
    cmp a:US_WPREACH
    bcs @far
    lda a:CAR_Y, y
    sec
    sbc f:fgt_paths_bin + 2, x
    jsr @dist
    cmp a:US_WPREACH
    bcs @far
    sec
    rts
@far:
    .a16
    .i16
    clc
    rts
@dist:                                  ; A = a difference of texels -> its size round the world
    .a16
    .i16
    and #FGT_WORLD_MASK
    cmp #((FGT_WORLD_MASK + 1) / 2)
    bcc :+
    eor #FGT_WORLD_MASK
    inc a
:   .a16
    .i16
    rts

; --- fgtr_lparam: the layout's parameters -> the race's words (new tracks) ----
; From the layout's record in fgt_lparam_tab (main.asm; tools/fgt/
; tracks_convert.py layout_params): the waypoint reach, and what a strict
; layout does with a car that has lost the line — no seek (the look-ahead
; and the reach stay the ordinary ones), OFF COURSE after FGT_STRICT_WARN
; ticks, the rescue after FGT_STRICT_TICKS (docs/fgt/newtracks_spec.md D2).
; CONTRACT fgtr_lparam
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      US_WPREACH, US_WPPROG, US_WPOCT, US_SEEKN, US_SEEKR,
;             US_LOSTMAX, US_LOSTWARN, US_LFLAGS; the cones' state (fgtn_arm)
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  called with jsr from FARCODE (fgtr_arm_far)
;   tail:     fgtn_arm's rts (fgt_cones.asm: no cone knocked, no poke waiting)
fgtr_lparam:
    .a16
    .i16
    lda z:FGT_TRACK
    asl
    asl
    asl
    tax
    .assert LP_REC = 8, error, "fgtr_lparam: a record is not eight bytes"
    lda f:fgt_lparam_tab + LP_REACH, x
    and #255
    sta a:US_WPREACH
    eor #$FFFF
    sec
    adc #FGT_PROG_BIAS
    sta a:US_WPPROG                     ; FGT_PROG_BIAS - reach
    lda f:fgt_lparam_tab + LP_FLAGS, x
    and #255
    sta a:US_LFLAGS
    phx
    jsr fgtw_arm                        ; (no fish-out on its way; the water's
    plx                                 ;  shimmer: fgt_water.asm)
    lda f:fgt_lparam_tab + LP_MMUL, x   ; the HUD's minimap: its multiplier
    and #255
    sta a:US_MMUL
    lda f:fgt_lparam_tab + LP_MOX, x    ; ...and origin (a byte each, sixteen
    and #255                            ; texels a unit)
    asl
    asl
    asl
    asl
    sta a:US_MMOX
    lda f:fgt_lparam_tab + LP_MOY, x
    and #255
    asl
    asl
    asl
    asl
    sta a:US_MMOY
    jsr fgtr_prof                       ; (the road's physics profile)
    lda a:US_LFLAGS
    ldy #FGT_SEEK_LOOK
    sty a:US_SEEKN
    ldy #FGT_SEEK_REACH
    sty a:US_SEEKR
    ldy #FGT_LOST_TICKS
    sty a:US_LOSTMAX
    ldy #$FFFF
    sty a:US_LOSTWARN
    sty a:US_WPOCT
    bit #LPF_STRICT
    beq @loose
    ; the box's corners off (fgtr_track): |dx| + |dy| under 1 + reach * sqrt 2
    ; (the reach, in every direction of the eight)
    lda a:US_WPREACH
    sep #$20
    .a8
    sta a:$4202
    lda #106                            ; (sqrt 2 - 1) * 256
    sta a:$4203
    rep #$20
    .a16
    nop                                 ; (the product: eight cycles)
    nop
    nop
    lda a:$4216
    xba
    and #255
    sec
    adc a:US_WPREACH                    ; reach + reach * 106 / 256 + 1
    sta a:US_WPOCT
    ldy #FGT_WP_LOOK
    sty a:US_SEEKN
    ldy a:US_WPREACH
    sty a:US_SEEKR
    ldy #FGT_STRICT_TICKS
    sty a:US_LOSTMAX
    ldy #FGT_STRICT_WARN
    sty a:US_LOSTWARN
@loose:
    .a16
    .i16
    jmp fgtn_arm

; --- fgtr_arm: the track's tables and six cars on the grid (scene enter) ----
; CONTRACT fgtr_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      every car field written (the block is not zero-initialised),
;             the cars on their grid slots with their stat rows resolved, the
;             camera behind car 0 and its origin shadows set
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  forced blank — the scene_mgr enter contract
;   tail:     rtl (behind fgtr_arm, a jsl away)
fgtr_arm_far:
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
    jsr fgtr_lv_arm                     ; (max modes: the race's level, the
                                        ;  rivals' braking; fgt_maxlv.asm)
    jsr fgtr_lparam                     ; (new tracks: the layout's parameters)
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
    lda f:fgt_pathn_tab, x
    sta z:RC_PATHN
    ldx #0
@car:
    .a16
    .i16
    ; Y = track * 36 + slot * 6: this car's grid record (fgtr_slot: the
    ; player where the last race finished, the rivals round it in pace order)
    jsl fgtr_slot_l
    sta z:RC_T
    asl
    clc
    adc z:RC_T
    asl
    sta z:RC_T                          ; slot * 6
    lda z:FGT_TRACK
    asl
    asl
    sta z:RC_STEPX                      ; (scratch: set from the record below)
    asl
    asl
    asl
    clc
    adc z:RC_STEPX                      ; track * 36
    clc
    adc z:RC_T
    tay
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
    lda a:US_GRID + GR_GEAR, y          ; its gearbox and final drive
    sta z:RC_LV + 5
    rep #$20
    .a16
    lda a:US_GRID + GR_DRV, y
    and #255
    asl                                 ; two bytes a driver
    pha                                 ; (the driver's record, past fgtr_stats)
    jsr fgtr_stats
    ; ---- the driver: its share of the corner pace, and of the top speed -------
    ply
    cpx #0
    bne :+
    jmp @nodriver                       ; (the player's car has none)
:   .a16
    .i16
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
    ; (int9) the same share of its dirt pace
    ; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep)
    sep #$20
    .a8
    lda a:fgt_driver_tab + 0, y
    sta a:$4202
    lda a:CAR_AISPDD, x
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
    sta a:CAR_AISPDD, x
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
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcs :+
    jmp @car                            ; (bcc is out of range)
:   .a16
    .i16
    ; ---- the rubber band (fgtl_pace): NORMAL's row of the gap -> easing
    ; table, HARD's milder row, none on a MAX level (US_NOCATCH bit 1). On
    ; an ALL-OUT circuit (gen_game_data.py ALL_OUT_TRACKS) one level milder:
    ; HARD's row on NORMAL, the third (milder) row on HARD — int22; until
    ; then none (US_NOCATCH bit 0, now cleared on either). HARD's run-off
    ; holds the player's car to a lower speed (design §1.2 "Difficulty").
    ; Before fgtl_arm: its first pace (fgtl_station) reads US_NOCATCH and
    ; US_RBTAB ------------------------------------------------------------------
    lda z:FGT_TRACK
    and #15                             ; (revisits) twelve layouts, a bit each
    tax
    lda #FGT_ALLOUT_MASK
:   dex
    bmi :+
    lsr
    bra :-
:   .a16
    .i16
    and #1
    sta a:US_NOCATCH
    lda a:US_LEVEL                      ; (fgtr_lv_arm set it)
    and #255
    cmp #FGT_LV_MAX
    bcc :+
    lda #2
    tsb a:US_NOCATCH                    ; MAX and up: pure challenge
:   .a16
    .i16
    stz a:US_RBTAB                      ; NORMAL's row
    lda #FGT_GRASS_CAP
    sta a:US_GCAP
    lda #FGT_SAND_CAP
    sta a:US_SCAP
    lda a:US_SAV + SV_OPT
    and #OPT_HARD
    beq @rbnormal
    lda #FGT_GRASS_CAP_HARD
    sta a:US_GCAP
    lda #FGT_SAND_CAP_HARD
    sta a:US_SCAP
    lda #FGT_RB_N
    sta a:US_RBTAB                      ; HARD's row (MAX's: unread)
    lda #1                              ; (int22) HARD on an all-out circuit:
    trb a:US_NOCATCH                    ;  not off, but the milder row after
    beq @rbset                          ;  HARD's (Z: bit 0 was 0)
    lda #(2 * FGT_RB_N)
    sta a:US_RBTAB
    bra @rbset
@rbnormal:
    .a16
    .i16
    lda #1
    trb a:US_NOCATCH                    ; NORMAL on an all-out circuit: not
    beq @rbset                          ; off, but HARD's row (Z: bit 0 was 0)
    lda #FGT_RB_N
    sta a:US_RBTAB
@rbset:
    .a16
    .i16
    jsl fgtl_arm_l                      ; (the rivals on their lanes and lines:
                                        ;  fgt_lines.asm)
    lda a:CAR_H
    sta z:US_CAM_H
    stz z:US_TICKS
    stz z:US_PHASE
    lda #FGT_COUNTDOWN
    sta z:US_TIMER
    stz z:US_CLOCK + 0
    stz z:US_CLOCK + 2
    stz z:US_CLOCK + 4
    lda #0                              ; the lap splits (fgtr_split_far)
    sta f:US_LAPC_LONG
    ldx #(FGT_MAX_LAPS * 2 - 2)
:   sta f:US_LAPT_LONG, x
    dex
    dex
    bpl :-
    sep #$20
    .a8
    sta f:US_LAPN_LONG
    rep #$20
    .a16
    stz z:US_DONE
    stz z:US_EV
    stz z:US_SLIP
    stz z:US_PAUSE
    stz z:US_WRONG
    stz a:US_PROGI
    stz a:US_MPULL
    stz a:US_RKT                        ; (the rocket start: fgtr_rocket)
    stz a:US_RKTB
    stz a:US_BOOST
    stz a:US_RHOLD
    stz a:US_ORB                        ; (the finish orbit: fgtr_orbit_far)
    stz a:US_ORBX
    stz a:US_ORBT
    lda #1
    sta z:US_GEAR
    sta z:US_REV                        ; idling (what the first tick would
                                        ; make it: the fade-in shows the HUD)
    ldx #0
    jsl fgtr_slot_l                     ; the badge starts at the grid place
    inc a
    sta z:US_PLACE
    stz a:US_PLN                        ; (the badge's tally)
    jsl fgtr_camera_l
    rtl

; --- fgtr_lap_far: the player's car has crossed the line ---------------------
; Called from fgtr_track only on a tick the player's car crosses the line (it
; costs nothing on any other tick): the first crossing is the start; after
; it, the lap just finished is timed (fgtr_split_far) and the lap's event
; raised — a chime, or the final-lap call; the crossing past the last lap is
; the flag, which fgtr_rules raises.
; CONTRACT fgtr_lap_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       car 0's CF_LAP (just counted up), US_LAPS
;   out:      the split (fgtr_split_far); EV_LAP or EV_FINAL in US_EV
;   clobbers: A, N, Z, C, V (X and Y preserved)
;   assumes:  called with jsl from fgtr_track, car 0 only
;   tail:     rtl
fgtr_lap_far:
    .a16
    .i16
    lda a:CAR_LAP
    cmp #2
    bcc @out                            ; the first crossing is the start
    jsr fgtr_split_far                  ; the lap just finished, timed
    sep #$20
    .a8
    lda f:US_LAPS_LONG
    rep #$20
    .a16
    and #255
    cmp a:CAR_LAP
    bcc @out                            ; past the last lap: the flag (rules)
    beq :+
    lda #EV_LAP
    tsb z:US_EV
    rtl
:   .a16
    .i16
    lda #EV_FINAL
    tsb z:US_EV
@out:
    .a16
    .i16
    rtl

; --- fgtr_wp_pt_far: a waypoint's point, on the car's branch (int9) -----------
; Through a Y split the waypoint is on the centre line, in the island, and its
; record's flags byte carries the branches' offset b (bits 1..7); the
; converter keeps such waypoints on an axis-aligned straight (heading 0, 64,
; 128 or 192). The branch on the car's side of the centre is b along the
; right of travel's axis, toward the car: x for a heading 0 / 128, y for 64 /
; 192 (the sign of the right of travel cancels: toward the car is toward the
; car either way). A car exactly on the centre takes the + branch. Off a
; split (b = 0): the waypoint itself. The rescue puts a car there, the drive
; home after the flag aims at it.
; CONTRACT fgtr_wp_pt_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = a waypoint's record offset (fgtr_wp_rec), Y = car * 2
;   out:      RC_D0 / RC_D1 = the point (texels), RC_D2 = its heading
;             (65536ths: the record's 256ths in the high byte)
;   clobbers: A, N, Z, C, RC_ACC; X and Y kept
;   assumes:  fgtr_arm has set the track's tables
;   tail:     rtl
fgtr_wp_pt_far:
    .a16
    .i16
    lda f:fgt_paths_bin + 0, x
    sta z:RC_D0
    lda f:fgt_paths_bin + 2, x
    sta z:RC_D1
    lda f:fgt_paths_bin + 4, x
    and #255
    xba                                 ; 256ths of a turn -> heading units
    sta z:RC_D2
    lda f:fgt_paths_bin + 7, x
    and #$FE
    beq @out                            ; (not in a split)
    lsr
    sta z:RC_ACC                        ; b
    lda z:RC_D2
    and #FGT_HEAD_EW
    bne @y
    lda a:CAR_X, y                      ; (travel north / south: across is x)
    sec
    sbc z:RC_D0
    jsr @toward
    adc z:RC_D0                         ; (C clear)
    sta z:RC_D0
    rtl
@y:
    .a16
    .i16
    lda a:CAR_Y, y                      ; (travel east / west: across is y)
    sec
    sbc z:RC_D1
    jsr @toward
    adc z:RC_D1
    sta z:RC_D1
@out:
    .a16
    .i16
    rtl
; the car's side (A = car - waypoint on the axis, the 4096-texel torus) ->
; A = +b or -b, C clear
@toward:
    .a16
    .i16
    and #FGT_WORLD_MASK
    cmp #((FGT_WORLD_MASK + 1) / 2)
    lda z:RC_ACC
    bcc :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    clc
    rts

; --- fgtr_split_far: the lap the player has just finished, timed -------------
; (fgtr_lap_far's, on the crossing that is not the start.) The race time "now" is the clock's frames / seconds / minutes in
; race ticks PLUS ONE: fgtr_rules counts this tick into the clock after the
; cars have moved, so the last lap's end is exactly the race time the clock
; stops at, and the splits sum to it (docs/fgt/design.md §3 "Lap times and
; records"). Only while the race runs (US_PHASE 1): after the flag a car
; driven home that crossed again would not be a lap of the race.
; CONTRACT fgtr_split_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = car 0's CF_LAP (laps begun: 2 or more), US_PHASE, US_CLOCK,
;             US_LAPC
;   out:      US_LAPT[A - 2] = now - US_LAPC (the lap's time), US_LAPC = now,
;             US_LAPN = A - 1 — unless the race is not running or the lap is
;             past FGT_MAX_LAPS
;   clobbers: A, N, Z, C, V (X and Y preserved: fgtr_track goes on with them)
;   assumes:  called with jsr from fgtr_lap_far (both in FARCODE), car 0 only
;   tail:     rts
fgtr_split_far:
    .a16
    .i16
    phx
    phy
    dec a
    dec a                               ; the lap just finished, from 0
    cmp #FGT_MAX_LAPS
    bcs @out
    ldy z:US_PHASE
    cpy #1
    bne @out
    asl
    tax
    lda z:US_CLOCK + 4                  ; ((minutes * 60) + seconds) * 60
    jsr fgtr_x60
    clc
    adc z:US_CLOCK + 2
    jsr fgtr_x60
    sec                                 ; + frames + this tick
    adc z:US_CLOCK + 0
    pha
    sec
    sbc f:US_LAPC_LONG
    sta f:US_LAPT_LONG, x
    pla
    sta f:US_LAPC_LONG
    txa
    lsr
    inc a
    sep #$20
    .a8
    sta f:US_LAPN_LONG
    rep #$20
    .a16
@out:
    .a16
    .i16
    ply
    plx
    rts

; fgtr_x60: A = A * 60 (A * 64 - A * 4; A below 1093). In/out A16 I16.
; Clobbers Y. WIDTH-RISK: a pha / ply pair, both 16-bit (2 bytes each).
fgtr_x60:
    .a16
    .i16
    asl
    asl
    pha
    asl
    asl
    asl
    asl
    sec
    sbc 1, s
    ply
    rts

; --- fgtr_orbit_far: the camera after the flag -------------------------------
; The finish orbit (docs/fgt/design.md 2.1 "The finish orbit"): the camera's
; heading is the chase heading — eased onto the car's a quarter of the gap a
; tick, as while racing — plus US_ORB, the orbit's offset for this tick of
; the hold (fgtr_orbit_tab, from tools/fgt/geometry.py: nothing for a fifth
; of a second, then one turn whose speed rises and falls, behind the car
; again before the hold ends). Only the heading turns: the camera keeps its
; height and distance, so the car stays on the car line and the floor turns
; about it, and fgtc_tick's view angle (the car's heading less the camera's)
; walks the car's 64 frames round. START — a fresh press, not on a catch-up
; tick — ends the hold: phase 3, the results at the scene's next check, the
; offset held where it was. US_ORBX (a test's switch) keeps the offset at 0
; and leaves START unread: camera d's hold.
; START is not read for the hold's first FGTR_SKIP_FROM ticks: a START that
; resumes a pause on the very tick the car would cross the line lets that
; tick run (fgt_pause.asm), the flag falls in it, and the same press would
; have skipped the whole hold (test_forge_gt_pause_menu's finishing-tick
; test caught it).
; CONTRACT fgtr_orbit_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_PHASE, US_TIMER (the hold's ticks left), US_SUB,
;             ES_INP_PRESS, US_ORB, US_ORBX, US_CAM_H, car 0's CF_H
;   out:      US_CAM_H, US_ORB; US_PHASE 3 on a START press in phase 2
;   clobbers: A, X, N, Z, C, V
;   assumes:  called with jsl from fgtr_tick once a race tick after the
;             player's flag (CF_PLACE set), after fgtr_rules (which counts
;             US_TIMER down)
;   tail:     rtl
fgtr_orbit_far:
    .a16
    .i16
    ; ---- the chase heading: the camera less the last tick's offset ---------
    lda z:US_CAM_H
    sec
    sbc a:US_ORB
    sta z:US_CAM_H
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
    bra @offset
:   .a16
    .i16
    clc
    adc z:US_CAM_H
    sta z:US_CAM_H
@offset:
    .a16
    .i16
    lda #0
    ldx a:US_ORBX
    bne @set                            ; (a test's switch: no orbit)
    lda z:US_SUB
    and #FGT_SUB_CATCH
    bne @turn                           ; (a catch-up tick takes no press)
    lda z:ES_INP_PRESS
    and #JOY_START
    beq @turn
    lda z:US_PHASE
    cmp #2
    bne @turn
    lda #FGT_FINISH_HOLD
    sec
    sbc z:US_TIMER
    cmp #FGTR_SKIP_FROM
    bcc @turn                           ; (the hold's first ticks: see below)
    lda #3
    sta z:US_PHASE                      ; START: the results now
@turn:
    .a16
    .i16
    lda #FGT_FINISH_HOLD
    sec
    sbc z:US_TIMER                      ; ticks since the flag, 1..FGT_FINISH_HOLD
    asl
    tax
    lda f:fgtr_orbit_tab, x
@set:
    .a16
    .i16
    sta a:US_ORB
    clc
    adc z:US_CAM_H
    sta z:US_CAM_H
    rtl

FGTR_SKIP_FROM = 12                     ; race ticks into the hold before START skips it
.assert FGT_ORBIT_HOLD = FGT_FINISH_HOLD, error, "fgt_race: geometry.py's orbit is not timed to the finish hold"
; the orbit's offset for each tick of the hold (0 .. a turn, wrapped to a word)
fgtr_orbit_tab:
    .include "fgt_orbit.inc"
.assert * - fgtr_orbit_tab = (FGT_FINISH_HOLD + 1) * 2, error, "fgt_race: the orbit table is not one word a tick of the hold"
.popseg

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
    ; ---- START pauses the race, on the grid or racing (not after the flag:
    ; the result is the race's then), and the pause menu takes the pad until
    ; it is left (fgt_pause.asm: RESUME, RESTART RACE, EXIT TO MENU) ---------
    lda z:US_PHASE
    cmp #2
    bcs :+
    jsl fgpm_tick_far
    lda z:US_PAUSE
    beq :+
    dec z:US_TICKS                      ; paused: this was not a tick
    rts
:   .a16
    .i16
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
    jsr fgtr_rocket
    jsr fgtr_engine
    jmp fgtr_camera
@racing:
    .a16
    .i16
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
    ; ---- after the flag the camera orbits the car (fgtr_orbit_far: the same
    ; chase under a heading offset, and START skips to the results). The
    ; player's place says the flag fell: phase 4 is also a pause menu's
    ; RESTART or EXIT leaving (scenes/race.asm), which must not orbit ------
    lda a:CAR_PLACE
    beq @chase
    jsl fgtr_orbit_far
    bra @cam
@chase:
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

; --- fgtr_rocket: the rocket start --------------------------------------------
; The throttle FIRST PRESSED between the last start beep (US_TIMER 59: the
; third light) and the green (US_TIMER 0), and still held at the green, earns
; a short boost: FGT_BOOST_TICKS ticks of FGT_BOOST_ACC more pull (fgtr_speed).
; B held since before that beep earns nothing (no press in the window); a
; second press in the window spoils it (no reward for mashing). A level read
; a tick (ES_INP_CUR): a PAL frame's second tick sees the same pad and so no
; new press, and the window is 60 ticks — one second — on either console.
; Called on every grid tick, the green's included. In/out A16 I16. Clobbers
; A, RC_D0; X, Y kept.
fgtr_rocket:
    .a16
    .i16
    lda z:ES_INP_CUR
    and #JOY_B
    sta z:RC_D0                         ; the throttle this tick
    lda z:US_TIMER
    cmp #FGT_ROCKET_WIN
    bcs @was                            ; before the last beep: no press counts
    lda z:RC_D0
    beq @was
    lda a:US_RKTB
    bne @was                            ; held, not pressed
    lda a:US_RKT                        ; a press: the first (1), or one too
    beq :+                              ; many (2: spoiled)
    lda #1
:   .a16
    .i16
    inc a
    sta a:US_RKT
@was:
    .a16
    .i16
    lda z:RC_D0
    sta a:US_RKTB
    lda z:US_TIMER
    bne @out                            ; (the green is US_TIMER 0)
    lda a:US_RKT
    cmp #1
    bne @out
    lda z:RC_D0
    beq @out                            ; let go again before the green
    lda #(FGT_BOOST_TICKS + 1)          ; (fgtr_speed counts it down first)
    sta a:US_BOOST
@out:
    .a16
    .i16
    rts

; --- fgtr_car: one car, one frame -------------------------------------------
; In: RC_CAR = X = car * 2. In/out A16 I16.
fgtr_car:
    .a16
    .i16
    lda a:CAR_SPD, x
    .repeat 6
        lsr                             ; quarter-texel bands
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
    ; ---- a rival FOLLOWS a baked line (fgt_lines.asm): no steering, pedals
    ; or slide — its run along the line is its position. The player's car,
    ; driving itself home after the flag, steers (fgtr_ai).
    cpx #0
    beq @home
    jmp fgtl_car
@home:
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
    FGT_CPROF 0                         ; (a profiling build's stamps: nothing
    jsl fgtn_tick_far                   ; (new tracks) the cones: the player's
                                        ; car only (X kept; fgt_cones.asm)
    FGT_CPROF 1                         ;  in the game — tools/fgt/cone_cost.py;
    FGT_CPROF 2                         ;  2..3 bracket nothing: a stamp's own
    FGT_CPROF 3                         ;  cost)
    jsr fgtr_track
    jsr fgtl_ptrack                     ; (its station on the lap: the rivals
    ldx z:RC_CAR                        ;  pass it as one another, fgt_lines.asm)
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
    lda a:US_RHOLD                      ; HARD, just rescued: no throttle yet
    beq :+                              ; (fgtr_rescue_now)
    dec a:US_RHOLD
    tya
    and #(CTL_GAS ^ $FFFF)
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

; --- fgtr_ai: the player's car driving itself home after the flag ----------
; (The rivals follow baked lines: fgt_lines.asm.) Aim FGT_AI_LOOK waypoints
; ahead at the centre line: the cross product of the travel direction with
; the offset to that point is the lateral miss, and the heading turns toward
; it in proportion, capped at the car's own steering rate. Throttle and
; brake hold the racing line's advised speed, scaled to this car's grip.
; In: RC_CAR = car * 2. In/out A16 I16. Clobbers A, X, Y.
fgtr_ai:
    .a16
    .i16
    ldx z:RC_CAR
    ; it re-aims on alternate ticks; between them it keeps the turn and the
    ; pedals it last chose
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
    lda f:fgt_paths_bin + 5, x
    and #255
    pha                                 ; [the advised speed code]
    jsl fgtr_wp_pt_far                  ; the point (on the car's branch, in a
    lda z:RC_D0                         ;  split: int9)
    sec
    sbc a:CAR_X, y
    jsr fgtr_wrap
    sta z:RC_D0                         ; dx
    lda z:RC_D1
    sec
    sbc a:CAR_Y, y
    jsr fgtr_wrap
    sta z:RC_D1                         ; dy
    pla
    sta z:RC_D2                         ; the advised speed code
    tyx
    ; ---- lateral miss = sin * dy + cos * dx (forward = (sin, -cos)) --------
    lda a:CAR_VD, x
    jsr fgtr_unit                       ; RC_STEPX = sin, RC_STEPY = -cos
    lda z:RC_D1
    ldy z:RC_STEPX
    jsr fgtr_smul
    pha
    lda #0
    sec
    sbc z:RC_STEPY
    tay
    lda z:RC_D0
    jsr fgtr_smul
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
    ; (phase 3a, audit p2 G3) the victory run at 7/8 of it: at the line's own
    ; pace the car ran wide over GREYWALL DAM's kerb onto the water
    sta z:RC_T
    lsr
    lsr
    lsr
    eor #$FFFF
    sec
    adc z:RC_T                          ; t - t / 8
    ; ---- ...and never more than this driver takes the car to on a straight ----
    cmp a:CAR_AITOP, x
    bcc :+
    lda a:CAR_AITOP, x
:   .a16
    .i16
    sta z:RC_T
    sta z:RC_D1                         ; (the pace before any easing: the brake's)
    ; (no rubber band here: fgtr_ai drives only the player's own car, home
    ; after its flag — the rivals' is fgt_lines.asm fgtl_pace)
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
    ldy a:CAR_SURF, x
    cpy #SURF_DIRT
    bne :+
    clc
    adc #(FGT_OFF_GRIPD - FGT_OFF_GRIP) ; (int9) dirt: its own row
:   .a16
    .i16
    phx
    tax
    lda f:fgt_stats_bin, x
    plx
    cpy #SURF_GRASS
    bcc :+
    cpy #SURF_DIRT
    bcs :+
    lsr                                 ; grass and sand: half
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
    bcc @held
    cpy #SURF_DIRT
    bcc @loose
    ; (int9) on dirt the nose may lead by FGT_SLIP_HOLD_DIRT under steering
    ; alone: the car drifts on its own
    lda z:RC_D0
    cmp #(FGT_SLIP_HOLD_DIRT + 1)
    bcc @have
    sbc #FGT_SLIP_BACK                  ; (carry set) a slide coming back
    cmp #FGT_SLIP_HOLD_DIRT
    bcs :+
    lda #FGT_SLIP_HOLD_DIRT
:   .a16
    .i16
    sta z:RC_D0
    bra @have
@held:
    .a16
    .i16
    lda z:RC_D0
    cmp a:US_PHYS + PF_HOLD1            ; (new tracks: the road's own angles — the
    bcc @have
    sbc a:US_PHYS + PF_BACK             ; layout's profile; tarmac: FGT_SLIP_HOLD, _BACK)
    cmp a:US_PHYS + PF_HOLD
    bcs :+
    lda a:US_PHYS + PF_HOLD
:   .a16
    .i16
    sta z:RC_D0
    bra @have
@loose:
    .a16
    .i16
    lda z:RC_D0
    cmp a:US_PHYS + PF_MAX              ; (FGT_SLIP_MAX; ice: its hold)
    bcc @have
    lda a:US_PHYS + PF_MAX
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
    cpy #SURF_DIRT                      ; (Y: the surface)
    beq @freed
    sec
    sbc a:US_PHYS + PF_FREE             ; (FGT_SLIP_FREE; the road's own)
    bra @free
@freed:
    .a16
    .i16
    sec
    sbc #FGT_SLIP_FREE_DIRT             ; (int9) dirt: its wider hold, free
@free:
    .a16
    .i16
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

; --- fgtr_pull: the pull a surface leaves ------------------------------------
; In: A = the acceleration row's entry (1/65536 texel a tick, a tick), Y = the
; surface code. Out: A — halved on grass or sand, three quarters on dirt
; (int9: a - a/4, gen_game_data.DIRT_PULL), else as it was. In/out A16 I16.
; Clobbers Y on dirt; X kept.
; WIDTH-RISK: stack balance — one PHA and one PLY, both A16/I16 (2 bytes)
;
; CONTRACT fgtr_pull
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the pull, Y = the surface code (CF_SURF)
;   out:      A = the pull that surface leaves
;   clobbers: N, Z, C, V; Y on dirt
;   assumes:  nothing
;   tail:     rts
fgtr_pull:
    .a16
    .i16
    cpy #SURF_GRASS
    bcc @as
    cpy #SURF_DIRT
    bcs @dirt
    lsr
@as:
    .a16
    .i16
    rts
@dirt:
    .a16
    .i16
    pha
    lsr
    lsr
    eor #$FFFF
    sec
    adc 1, s
    ply                                 ; (drops the pushed word)
    rts

; --- fgtr_speed: throttle, brake, coast and the surface's drag ---------------
; In: X = car * 2. In/out A16 I16. Clobbers A, Y; X kept.
fgtr_speed:
    .a16
    .i16
    lda a:US_BOOST                      ; a rocket start's boost (fgtr_rocket)
    beq @boosted                        ; runs out whatever the pedals do
    cmp #(FGT_BOOST_TICKS + 1)
    bne :+
    lda #EV_BOOST                       ; its first tick: the cue (fgt_snd)
    tsb z:US_EV
:   .a16
    .i16
    dec a:US_BOOST
@boosted:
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
    lda a:US_ACCROW, x                  ; 1/65536 texel per frame, per frame
    plx
    ldy a:CAR_SURF, x
    jsr fgtr_pull                       ; (half off the road, 3/4 on dirt)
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
    ldy a:US_BOOST                      ; the rocket start: more pull for its
    beq :+                              ; first FGT_BOOST_TICKS ticks
    clc
    adc #FGT_BOOST_ACC
:   .a16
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
    lda a:CAR_BRAKE, x
    ldy a:CAR_SURF, x
    cpy #SURF_DIRT
    bne :+
    ; (int9) dirt: the brakes at 13/16 — b - (3b + 8) / 16, rounded (a car's
    ; brakes are 11..23 a tick: shifts alone would leave 0.87..0.93 of them)
    ; WIDTH-RISK: stack balance — one PHA and one PLY, both A16/I16 (2 bytes)
    pha
    asl
    clc
    adc 1, s                            ; 3b
    adc #8                              ; (no carry in: b < 256)
    lsr
    lsr
    lsr
    lsr
    eor #$FFFF
    sec
    adc 1, s
    ply
:   .a16
    .i16
    eor #$FFFF
    sec
    adc a:CAR_SPD, x                    ; the speed less the brakes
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
    cmp a:US_GCAP                       ; (FGT_GRASS_CAP; lower on HARD: fgtr_arm)
    bcc @done
    sbc #FGT_GRASS_DRAG
    sta a:CAR_SPD, x
    rts
:   .a16
    .i16
    cpy #SURF_SAND
    bne @done
    cmp a:US_SCAP                       ; (FGT_SAND_CAP; lower on HARD)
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
    adc z:FGT_WBASE                     ; (revisits) the layout's window address
    sta z:RC_PTR
    lda z:RC_D0
    .repeat 6
        lsr
    .endrepeat
    clc
    adc z:FGT_WBANK                     ; ...and its first chunk bank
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
    sta a:US_SRAW                       ; (new tracks) the floor's own code: the
                                        ; cone test's gate (fgt_cones.asm reads
                                        ; it right after the player's step)
    cmp #(SURF_WALL + 1)
    bcc :+
    cmp #SURF_DIRT
    beq :+                              ; (int9) dirt is its own surface
    lda #SURF_ROAD                      ; the start line and painted run-off;
                                        ; (new tracks) SURF_CONE and SURF_CNEAR
                                        ; — a cone is road to the physics of
                                        ; every car, knocked or standing — and
                                        ; SURF_WATER until phase 2 names it
:   .a16
    .i16
    sta a:CAR_SURF, x
    rts

; --- fgtr_track: has the car reached one of the next waypoints? --------------
; The racing line is the lap: a car has passed waypoint n when it comes within
; the layout's reach (US_WPREACH) of it, and the next FGT_WP_LOOK are tried each frame so a wide
; line through a corner cannot strand it. Wrapping past the last waypoint
; begins a lap. Through a Y split (int9) a waypoint stays on the centre line,
; in the island, and its record carries the branches' offset b (the flags
; byte's bits 1..7, tools/fgt/tracks_convert.py; the waypoint axis-aligned):
; its box is b wider ACROSS the road either way, so a car on either branch,
; on any lane of it, reaches it (no other road is that near a split) — and
; no wider along it, so a car is past a waypoint where it always was, on
; either branch (the running order: fgtr_rules, fgtl_wp's stations). In: X
; = car * 2. In/out A16 I16. Clobbers A, Y, RC_SCL, RC_MAG, RC_ACC, RC_SGN;
; X kept.
fgtr_track:
    .a16
    .i16
    lda a:CAR_WP, x
    sta z:RC_D0
    lda a:US_WPREACH                    ; (new tracks) the layout's reach
    sta z:RC_D2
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
    ldy a:US_SEEKN                      ; (new tracks: a strict layout's are
    lda a:US_SEEKR                      ;  FGT_WP_LOOK and its reach — no seek)
    sta z:RC_D2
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
    lda f:fgt_paths_bin + 7, x
    and #$FE
    lsr                                 ; b: 0 off a split
    clc
    adc z:RC_D2
    tay                                 ; across the road: the reach and b
    lda f:fgt_paths_bin + 4, x
    and #(FGT_HEAD_EW >> 8)
    beq :+
    lda z:RC_D2                         ; (east / west: across is y)
    sta z:RC_SCL
    sty z:RC_ACC
    bra :++
:   .a16
    .i16
    sty z:RC_SCL                        ; (north / south: across is x)
    lda z:RC_D2
    sta z:RC_ACC
:   .a16
    .i16
    plx
    lda z:RC_SCL                        ; the box: the reach either way of it
    asl
    inc a
    sta z:RC_MAG
    lda z:RC_ACC
    asl
    inc a
    sta z:RC_SGN
    lda z:RC_STEPX
    sec
    sbc a:CAR_X, x
    clc
    adc z:RC_SCL
    and #FGT_WORLD_MASK
    cmp z:RC_MAG
    bcs @next
    sta z:RC_T                          ; (dx + its reach)
    lda z:RC_STEPY
    sec
    sbc a:CAR_Y, x
    clc
    adc z:RC_ACC
    and #FGT_WORLD_MASK
    cmp z:RC_SGN
    bcs @next
    ; (new tracks) a strict layout's box has its corners off: |dx| + |dy|
    ; under US_WPOCT, so the reach is the same across a diagonal leg as
    ; across a straight one and a line through the cones' corner is outside
    ; it ($FFFF on any other layout: the square it always was)
    sec
    sbc z:RC_ACC
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sta z:RC_SGN                        ; |dy| (the box's size is done with)
    lda z:RC_T
    sec
    sbc z:RC_SCL
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    clc
    adc z:RC_SGN
    cmp a:US_WPOCT
    bcs @next
    lda z:RC_D0
    cmp a:CAR_WP, x
    bcs @keep
    inc a:CAR_LAP, x                    ; wrapped: over the line
    cpx #0
    bne @keep
    jsl fgtr_lap_far                    ; the player's lap: its time, a chime
                                        ; or the final-lap call (A clobbered)
@keep:
    .a16
    .i16
    lda z:RC_D0
    sta a:CAR_WP, x
    stz a:CAR_LOST, x
    ; just arrived at this waypoint: behind every car already past it, until
    ; this car's own turn to be measured (within six ticks)
    lda a:US_WPPROG                     ; (FGT_PROG_BIAS less the reach)
    sta a:CAR_PROG, x
    rts
@next:
    .a16
    .i16
    dec z:RC_D1
    beq :+
    jmp @try
:   .a16
    .i16
    ; ---- nothing reached: a MOVING car is using up its allowance ------------
    lda a:CAR_SPD, x
    cmp #(1 << 8)
    bcc @out
    jsl fgtr_incor_far                  ; (audit-1 F6: on a strict layout, not
    bcs @out                            ;  while it is still inside the course)
    lda a:CAR_LOST, x
    inc a
    sta a:CAR_LOST, x
    cmp a:US_LOSTMAX                    ; (FGT_LOST_TICKS; a strict layout's
    bcc @out                            ;  FGT_STRICT_TICKS)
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
; (new tracks: unless it is the player's car on a strict or water layout —
; then the picture fades first and fgt_water.asm does this at black, through
; fgtr_rescue_l: fgtw_gate_far says which. Every other car and layout: now.)
fgtr_rescue_now:
    jsl fgtw_gate_far
    bcc fgtr_rescue_go
    rts
; fgtr_rescue_l: the same for far code, past the gate.
; CONTRACT fgtr_rescue_l
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2
;   out:      the car on the line at its last waypoint not ahead of it, at rest
;   clobbers: A, Y, N, Z, C, V, the RC scratch and the multiplier; X kept
;   assumes:  fgtr_arm has set the track's tables
;   tail:     rtl
fgtr_rescue_l:
    .a16
    .i16
    jsr fgtr_rescue_go
    rtl
fgtr_rescue_go:
    .a16
    .i16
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
    lda 1, s
    tay                                 ; the car
    jsl fgtr_wp_pt_far                  ; the waypoint (on the car's branch, in
    plx                                 ;  a split: int9), its heading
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
    lda a:US_SAV + SV_OPT               ; HARD: the rescued car is held at rest
    and #OPT_HARD                       ; a while before it may pull away
    beq :+                              ; (fgtr_pad)
    lda #FGT_HARD_HOLD
    sta a:US_RHOLD
    lda a:CAR_CTL                       ; ...from this tick: a SELECT comes
    and #(CTL_GAS ^ $FFFF)              ; before the pedals act (fgtr_pad)
    sta a:CAR_CTL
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
; The car's own gearbox (fgtr_stats: US_PGEAR, the gear the automatic box is
; in at each speed band; US_PDIV, each gear's redline speed) picks the gear;
; the revs are the speed as 64ths of that gear's redline speed (rev step
; from fgtr_rev_n), so an upshift drops the needle as far as the car's own
; ratios say. US_REV chases that one step a frame, so a gear change is heard
; as the note falling. On the grid the throttle revs a standing engine.
; With MANUAL gears (the career's OPT_MANUAL, while racing) the gear is the
; player's (fgtr_pad) and the box's is only what the speed would like: past
; the held gear's redline the engine is on its limiter and pulls nothing; in
; a higher gear than the box's it labours — its pull halved for each gear too
; high, twice at most; a lower gear under its redline pulls as the box's
; gear does (never more: a manual box cannot beat the automatic, it can match
; it). US_MPULL carries that to fgtr_speed; it is 0 whenever the gearbox is
; the car's own.
; In/out A16 I16. Clobbers A, X, Y.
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
    .repeat 6
        lsr                             ; the speed band (fgtr_car's)
    .endrepeat
    cmp #FGT_BANDS
    bcc :+
    lda #(FGT_BANDS - 1)
:   .a16
    .i16
    tax
    lda a:US_PGEAR, x
    and #255
    tay                                 ; Y: the gear the box wants here
    stz a:US_MPULL
    lda z:US_PHASE
    cmp #1
    bne @auto                           ; (the run to the pits is the car's own)
    lda a:US_SAV + SV_OPT
    and #OPT_MANUAL
    beq @auto
    lda z:US_GEAR
    jsr fgtr_revs                       ; X: 64ths of the held gear's redline
    cpx #64
    bcc :+
    lda #$8000                          ; past the held gear's redline
    sta a:US_MPULL
    ldx #(FGT_REV_STEPS - 1)
    bra @note
:   .a16
    .i16
    tya
    eor #$FFFF
    sec
    adc z:US_GEAR                       ; held - wanted
    beq @tab
    bmi @tab                            ; a lower gear: the box's pull
    cmp #3
    bcc :+
    lda #2
:   .a16
    .i16
    sta a:US_MPULL                      ; too high: it labours
    bra @tab
@auto:
    .a16
    .i16
    tya
    cmp z:US_GEAR
    beq :+
    sta z:US_GEAR
    lda #EV_SHIFT
    tsb z:US_EV
:   .a16
    .i16
    tya
    jsr fgtr_revs
@tab:
    .a16
    .i16
    lda a:fgtr_rev_n, x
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

; fgtr_revs: the player's revs in gear A (1..5) as 64ths of its redline
; speed: (CAR_SPD * 4) / US_PDIV[A - 1] (8.8 / 16), capped at 64 -> X.
; In/out A16 I16. Clobbers A, X; Y kept.
; WIDTH-RISK: one A8 window for the divisor port, a balanced sep/rep.
fgtr_revs:
    .a16
    .i16
    dec a
    asl
    tax
    lda a:CAR_SPD
    asl
    asl                                 ; 64 / 16: the divisor is 16ths
    sta a:$4204
    lda a:US_PDIV, x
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
    lda #64
:   .a16
    .i16
    tax
    rts

; revs as 64ths of the gear's redline -> rev step: from tickover to the
; step below the limiter's (FGT_REV_STEPS - 1)
fgtr_rev_n:
    .repeat 64, Q
        .byte 2 + Q * (FGT_REV_STEPS - 3) / 64
    .endrepeat
    .byte FGT_REV_STEPS - 2, 0          ; (64: at the redline; the A16 read)

; A RIVAL's note (fgt_snd.asm fgsn_rival, the one rival heard): its speed as
; 64ths of its top speed through a generic five-speed map — the rivals' own
; gearboxes drive their pull (fgtr_stats), but only the player's car keeps a
; gear table at run time. Five gears; first pulls from idle, the others from
; the middle of the range to the top.
FGTR_G2 = 17
FGTR_G3 = 29
FGTR_G4 = 41
FGTR_G5 = 53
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
;   out:      the Mode 7 origin and scroll (ES_FGT_M7ORG +0..+6), the
;             streamed window's centre (+8 / +10) and the pose asked of the
;             perspective (FGT_POSE_WANT)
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
    ; ---- the streamed window's centre: FGT_STREAM_AHEAD texels ahead of the
    ; pivot along the view (camera d: the far corners of a 556-texel view stay
    ; inside the 1024-texel window; fgt_stream reads +8 / +10). 160 x the
    ; unit (8.8) is unit * 5 / 8 whole texels: unit / 2 + unit / 8, two
    ; arithmetic shifts (cmp #$8000 / ror) instead of two multiplies ------
    lda z:RC_STEPX
    jsr fgtr_ahead
    clc
    adc z:ES_FGT_M7ORG + 0
    and #FGT_WORLD_MASK
    sta z:ES_FGT_M7ORG + 8
    lda z:RC_STEPY
    jsr fgtr_ahead
    clc
    adc z:ES_FGT_M7ORG + 2
    and #FGT_WORLD_MASK
    sta z:ES_FGT_M7ORG + 10
    lda z:US_CAM_H
    .repeat 7
        lsr                             ; 512 poses per turn
    .endrepeat
    sta z:FGT_POSE_WANT
    rts

; fgtr_ahead: A = a unit component (signed 8.8) -> FGT_STREAM_AHEAD (160) x
; it in whole texels, as unit / 2 + unit / 8 (each shift rounds toward minus
; infinity: within a texel, the same on every call). In/out A16 I16.
; Clobbers RC_T.
.assert FGT_STREAM_AHEAD * 8 = 5 * 256, error, "fgt_race: fgtr_ahead computes 160 x the unit (5/8 of 256)"
fgtr_ahead:
    .a16
    .i16
    cmp #$8000
    ror                                 ; unit / 2
    sta z:RC_T
    cmp #$8000
    ror
    cmp #$8000
    ror                                 ; unit / 8
    clc
    adc z:RC_T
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
