; =============================================================================
; fgt_cars.asm — SUPERFORGE GT: six cars on the Mode 7 floor
; =============================================================================
; Scene-scoped (included inside the race scope, AFTER fgt_race.asm — it reads
; that file's CAR_* fields and uses its fgtr_unit / fgtr_scale kernels, and so
; shares its claim on the hardware multiplier).
;
; PER FRAME (fgtc_tick, main thread):
;   project   every car's ground point -> screen x, y, size tier and view
;             angle (the camera frame is the PLAYER's: relative position is
;             rotated, so a car alongside is exact to a sixteenth of a texel)
;   sort      nearest first — OAM index is sprite priority
;   pick      one car whose VRAM slot is out of date; stage its frame's rows
;   draw      rebuild this feature's 36 OAM entries from the frames the slots
;             HOLD (a car waiting for its upload keeps its old frame)
; PER VBLANK (fgtc_nmi): copy the staged frame rows into the car's slot.
;
; A FRAME ID is tier << 8 | flip << 7 | set << 6 | angle (angle 0..32; the
; other half circle is the same tiles H-flipped; set 1 only on the SPARRA RS:
; its frame set R, the driver in the car's right seat — fgtc_frame). $FFFF =
; nothing / not visible.
;
; The including ROM supplies at global scope: fgt_car_dir_bin,
; fgt_car_paints_bin, fgt_proj_y_bin, fgt_proj_k_bin, fgt_proj_t_bin,
; fgt_bear_bin, and asserts the car blob's chunk banks consecutive.
.assert FGT_N_TIERS = 7, error, "fgt_cars: the tier tables below are written for seven tiers"
.assert FGT_TIER0_W = 64 && FGT_TIER0_H = 48 && FGT_TIER1_W = 64 && FGT_TIER1_H = 48, error, "fgt_cars: tiers 0/1 are not 64x48"
.assert FGT_TIER2_W = 48 && FGT_TIER2_H = 32 && FGT_TIER3_W = 32 && FGT_TIER3_H = 32, error, "fgt_cars: tier 2 is not 48x32 or tier 3 not 32x32"
.assert FGT_TIER4_W = 32 && FGT_TIER4_H = 16 && FGT_TIER5_W = 16 && FGT_TIER6_W = 16, error, "fgt_cars: tier 4 is not 32x16 or tiers 5/6 not 16 wide"
.assert ES_R_FGT_CARS_CHUNKS = FGT_CAR_CHUNKS, error, "fgt_cars: the car blob claim and tools/fgt/pack.py disagree on its size"
.assert (ES_O_FGT_CAR_OAM & 3) = 0, error, "fgt_cars: the OAM block must start on a hi-table byte — its size / x9 arithmetic assumes it"
.assert ES_O_FGT_CAR_OAM_SPRITES = FGT_N_CARS * 6, error, "fgt_cars: the OAM claim is not six sprites per car"

; --- slot state: six words per array, indexed by car * 2 --------------------
FGTC_HAVE = ES_FGT_CS + 0 * FGT_CAR_STRIDE      ; the frame the slot holds
FGTC_WANT = ES_FGT_CS + 1 * FGT_CAR_STRIDE      ; the frame the car needs now
FGTC_SX   = ES_FGT_CS + 2 * FGT_CAR_STRIDE      ; ground point, screen x
FGTC_SY   = ES_FGT_CS + 3 * FGT_CAR_STRIDE      ; ground point, screen line
FGTC_VK   = ES_FGT_CS + 4 * FGT_CAR_STRIDE      ; depth key (12.4 texels)
FGTC_ORD  = ES_FGT_CS + 5 * FGT_CAR_STRIDE      ; draw order: car * 2, near first
.assert ES_FGT_CS_SIZE = 6 * FGT_CAR_STRIDE, error, "fgt_cars: the slot-state claim is not six arrays"
.assert ES_FGT_CS + ES_FGT_CS_SIZE <= (1 << 13), error, "fgt_cars: slot state left the low-RAM mirror — it is addressed with DB=0"
.assert ES_OAM_SHADOW + ES_OAM_SHADOW_SIZE <= (1 << 13), error, "fgt_cars: the OAM shadow left the low-RAM mirror"
FGTC_PALX = ES_FGT_CPX                          ; per car: model * 32
FGTC_PST  = ES_FGT_CPX + FGT_CAR_STRIDE         ; per car (a byte, at car * 2):
                                                ; the state its palette shows
.assert ES_FGT_CPX_SIZE = 2 * FGT_CAR_STRIDE, error, "fgt_cars: the palette claim is not a word and a state word a car"
.assert ES_FGT_CPX + ES_FGT_CPX_SIZE <= (1 << 13), error, "fgt_cars: the palette offsets left the low-RAM mirror"
FGTC_HIB  = ES_FGT_CHI                          ; per entry: size << 1 | x bit 8
.assert ES_FGT_CHI_SIZE = FGT_N_CARS * 6, error, "fgt_cars: the hi-bit scratch is not one byte per OAM entry"
.assert ES_FGT_CHI + ES_FGT_CHI_SIZE <= (1 << 13), error, "fgt_cars: the hi-bit scratch left the low-RAM mirror"

; --- DP scratch (ES_FGT_CD) --------------------------------------------------
UP_ROWS  = ES_FGT_CD + 0        ; tile rows staged for VBlank (0 = none)
UP_SRC   = ES_FGT_CD + 2        ; ROM address of the next row
UP_BANK  = ES_FGT_CD + 4
UP_VADDR = ES_FGT_CD + 6        ; VRAM word address of the next row
UP_ROWB  = ES_FGT_CD + 8        ; bytes per row
UP_STEP  = ES_FGT_CD + 10       ; bytes from one row's source to the next (a
                                ; car frame's rows are contiguous; a patch cut
                                ; from a 16-tile-wide sheet steps a sheet row)
UP_NCNT  = ES_FGT_CD + 12       ; the VBlank hook's row counter
P_SIN    = ES_FGT_CD + 14       ; the camera's forward unit: (sin, -cos)
P_NCOS   = ES_FGT_CD + 16
P_RX     = ES_FGT_CD + 18       ; car position relative to the player, 12.4
P_RY     = ES_FGT_CD + 20
P_V      = ES_FGT_CD + 22       ; camera-frame forward / lateral, 12.4
P_U      = ES_FGT_CD + 24
P_T0     = ES_FGT_CD + 26
P_T1     = ES_FGT_CD + 28
P_CAR    = ES_FGT_CD + 30       ; the car being worked on (car * 2)
D_X      = ES_FGT_CD + 32       ; the frame box's top-left on screen
D_Y      = ES_FGT_CD + 34
D_ATTR   = ES_FGT_CD + 36
D_TILE   = ES_FGT_CD + 38
D_N      = ES_FGT_CD + 40       ; next free OAM entry of this feature's block
D_FLIP   = ES_FGT_CD + 42
.assert D_FLIP + 2 - ES_FGT_CD = ES_FGT_CD_SIZE, error, "fgt_cars: the scratch layout does not fill its DP claim"

FGTC_NONE   = (1 << 16) - 1
FGTC_FLIP   = 1 << 7
; The SPARRA RS's driver (docs/fgt/design.md §2.2 "The SPARRA RS's driver")
; sits on the car's LEFT with mph (US left-hand drive) and on its right with
; km/h. Its frames come in two sets: the model's own directory row, the
; driver in the car's left seat (set L), and row FGT_CAR_SEAT_ROW, in its
; right (set R). An H-flipped frame carries the driver into the other seat,
; so the frame drawn is from set L exactly when mph XOR flipped. FGTC_SETR in
; a frame id says set R: a different frame (an upload), never a flip-only
; change.
FGTC_SETR   = 1 << 6
.assert FGT_CAR_ANGLES <= FGTC_SETR, error, "fgt_cars: the angle overlaps the frame id's set bit"
.assert OPT_MPH = 1, error, "fgt_cars: the seat rule reads OPT_MPH as bit 0"
FGTC_OAM    = ES_OAM_SHADOW + ES_O_FGT_CAR_OAM * 4
FGTC_OAM_HI = ES_OAM_SHADOW + 128 * 4 + ES_O_FGT_CAR_OAM / 4
FGTC_REGS   = $4300 + ES_H_FGT_CQ_CH * 16
FGTC_CULL_R = 400                       ; texels: beyond this on either world
                                        ; axis a car cannot be in view
FGTC_V_MIN  = 36 * 16                   ; nearer than this is below the picture
FGTC_V_MAX  = FGT_FAR_FWD * 16
FGTC_X_MAX  = 160                       ; |screen x offset| a 64-px box can show
; the palette roles the hook animates (docs/fgt/art_bible.md section 2)
FGTC_PAL_WHEEL = 10                     ; wheel spokes A, then B
FGTC_PAL_LAMP  = 13                     ; tail lamps
FGTC_LAMP_LIT  = 31 | (9 << 5) | (6 << 10)      ; under braking
FGTC_SPIN_BIT  = 1 << 2                 ; the wheels step every fourth tick

; --- the near entry of fgtc_arm: run once, at the race's enter, so
; the body is in the far code bank (FARCODE, vendor/rom/exhirom_6m.cfg),
; behind a jsl: the same registers and widths in and out, and the contract
; the body's.
; CONTRACT fgtc_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the cars block (CAR_MODEL, CAR_PAINT) already set by fgtr_arm
;   out:      every slot marked empty, each car's palette in CGRAM (the
;             model's 16 colours with the body ramp replaced by its paint),
;             OBSEL written (16x16 + 32x32 sprites at the claimed CHR base)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  forced blank and the NMI masked — the scene_mgr enter contract
;   tail:     rts
fgtc_arm:
    .a16
    .i16
    jsl fgtc_arm_far
    rts

.pushseg
.segment "FARCODE"
; --- fgtc_arm: slots empty, palettes loaded, OBSEL set (scene enter) --------
; CONTRACT fgtc_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the cars block (CAR_MODEL, CAR_PAINT) already set by fgtr_arm
;   out:      every slot marked empty, each car's palette in CGRAM (the
;             model's 16 colours with the body ramp replaced by its paint),
;             OBSEL written (16x16 + 32x32 sprites at the claimed CHR base)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  forced blank and the NMI masked — the scene_mgr enter contract
;   tail:     rtl (behind fgtc_arm, a jsl away)
fgtc_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtc_arm"
    ldx #(FGT_CAR_STRIDE - 2)
:   lda #FGTC_NONE
    sta a:FGTC_HAVE, x
    sta a:FGTC_WANT, x
    sta a:FGTC_VK, x
    txa
    sta a:FGTC_ORD, x
    dex
    dex
    bpl :-
    stz z:UP_ROWS
    lda #(FGT_N_CARS * 6)
    sta z:D_N                           ; so the first draw parks the whole block
    ldx #0
@pal:
    .a16
    .i16
    stx z:P_CAR
    txa
    asl
    asl
    asl                                 ; car * 16 colours
    clc
    adc #ES_C_FGT_CAR_PALS
    sta z:P_T0                          ; this car's CGRAM base
    lda a:CAR_MODEL, x
    asl
    asl
    asl
    asl
    asl                                 ; model * 32 bytes
    sta a:FGTC_PALX, x                  ; (kept for the VBlank hook)
    stz a:FGTC_PST, x                   ; no state shown yet: the first VBlank
                                        ; writes every car's wheels and lamp
    tax
    ldy #32
    sep #$20
    .a8
    lda z:P_T0
    sta a:$2121
@m: .a8
    .i16
    lda f:fgt_car_paints_bin, x
    sta a:$2122
    inx
    dey
    bne @m
    ; ---- the body ramp: colours 1..5 from the car's paint (a paint of
    ; FGT_N_PAINTS or more keeps the model's own colours) -------------------
    ldx z:P_CAR
    lda a:CAR_PAINT, x
    cmp #FGT_N_PAINTS
    bcs @nopaint
    lda z:P_T0
    inc a
    sta a:$2121
    rep #$20
    .a16
    lda a:CAR_PAINT, x
    asl
    sta z:P_T1
    asl
    asl
    clc
    adc z:P_T1                          ; paint * 10 bytes
    clc
    adc #(FGT_N_MODELS * 32)            ; the ramps follow the model palettes
    tax
    ldy #10
    sep #$20
    .a8
@r: .a8
    .i16
    lda f:fgt_car_paints_bin, x
    sta a:$2122
    inx
    dey
    bne @r
@nopaint:
    .a8
    .i16
    rep #$20
    .a16
    ldx z:P_CAR
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcs :+
    jmp @pal
:   .a16
    .i16
    sep #$20
    .a8
    lda #((3 << 5) | ES_V_FGT_OBJ_CHR_OBSEL_BASE)
    sta a:$2101                         ; OBSEL: 16x16 + 32x32, the claimed base
    rep #$20
    .a16
    rtl

FGTC_ORB_R = FGT_ORBIT_CULL * 16        ; the cull box's half-size, 12.4 texels

; --- fgtc_orbit_far: is this rival in the finish orbit's way? ---------------
; While the camera orbits the player's car after the flag (fgt_race.asm
; fgtr_orbit_far) it sweeps a circle CAR_FWD (57.5 texels) round the car, and
; the field still running home drives through it: a rival that near would
; fill the shot at tier 0 and pile its slivers onto the player's lines. So a
; rival within FGT_ORBIT_CULL texels of the player's car on both world axes
; (a box: 112 - 57.5 = 54.5, so no rival drawn is ever nearer the camera
; than the player's car) is not drawn. Only the picture: the race never
; reads it. Not with US_ORBX (a test's switch: camera d's hold).
; CONTRACT fgtc_orbit_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       P_RX, P_RY (the rival's position less the player's, 12.4),
;             US_ORBX
;   out:      C set: cull it; C clear: draw it as usual
;   clobbers: A, N, Z, C
;   assumes:  called with jsl from fgtc_project after the player's flag
;   tail:     rtl
fgtc_orbit_far:
    .a16
    .i16
    lda a:US_ORBX
    bne @draw
    lda z:P_RX
    clc
    adc #FGTC_ORB_R
    cmp #(FGTC_ORB_R * 2)
    bcs @draw                           ; (unsigned: outside -R..R-1)
    lda z:P_RY
    clc
    adc #FGTC_ORB_R
    cmp #(FGTC_ORB_R * 2)
    bcs @draw
    sec                                 ; inside on both axes: not drawn
    rtl
@draw:
    .a16
    .i16
    clc
    rtl

; --- fgtc_cull_far: a rival not to draw (playtest 1) --------------------------
; A rival in the water (CF_HIT bit 15: fgt_lines.asm fgtl_rsplash_far) is not
; drawn until it is put back on its line; after the flag, fgtc_orbit_far's
; rule. Only the picture.
; CONTRACT fgtc_cull_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       P_CAR (a rival), P_RX, P_RY, CAR_PLACE, US_ORBX
;   out:      C set: cull it; C clear: draw it as usual
;   clobbers: A, X, N, Z, C
;   assumes:  called with jsl from fgtc_project
;   tail:     rtl (or fgtc_orbit_far's)
fgtc_cull_far:
    .a16
    .i16
    ldx z:P_CAR
    lda a:CAR_HIT, x
    bmi @cull
    lda a:CAR_PLACE
    beq @draw
    jmp fgtc_orbit_far
@cull:
    .a16
    .i16
    sec
    rtl
@draw:
    .a16
    .i16
    clc
    rtl
.popseg

; --- fgtc_tick: project, sort, pick an upload, build the OAM block ----------
; TICK: ok — it draws the frame from the state the race ticks left; it holds no rate of its own
; CONTRACT fgtc_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the cars block and US_CAM_H, after this frame's movement
;   out:      this feature's 36 OAM shadow entries rewritten; at most one
;             frame upload staged for the next VBlank
;   clobbers: A, X, Y, N, Z, C, V, the fgt_cd and fgt_rc scratch
;   assumes:  once per frame from the scene tick
;   tail:     rts
fgtc_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtc_tick"
    lda z:US_CAM_H
    jsr fgtr_unit
    lda z:RC_STEPX
    sta z:P_SIN
    lda z:RC_STEPY
    sta z:P_NCOS
    ; ---- the player: fixed on screen, tier 0, angle = its slip -------------
    lda #128
    sta a:FGTC_SX
    lda #FGT_CAR_LINE
    sta a:FGTC_SY
    lda #FGT_CAR_FWD_124
    sta a:FGTC_VK
    lda a:CAR_H
    sec
    sbc z:US_CAM_H
    ldx #0
    ldy #0
    jsr fgtc_frame
    ldx #2
@car:
    .a16
    .i16
    stx z:P_CAR
    jsr fgtc_project
    ldx z:P_CAR
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcc @car
    jsr fgtc_sort
    jsr fgtc_pick
    jsr fgtc_draw
    rts

; --- fgtc_frame: view angle + tier -> the frame id car X wants --------------
; In: A = the car's heading relative to the view (65536 = a turn), Y = tier,
; X = car * 2. In/out A16 I16. Clobbers A, P_T0.
fgtc_frame:
    .a16
    .i16
    clc
    adc #(1 << 9)                       ; round to the nearest of 64 angles
    xba
    and #255
    lsr
    lsr                                 ; 0..63
    cmp #(FGT_CAR_ANGLES)
    bcc @keep
    sta z:P_T0
    lda #64
    sec
    sbc z:P_T0                          ; the mirrored angle...
    ora #FGTC_FLIP                      ; ...drawn H-flipped
@keep:
    .a16
    .i16
    sta z:P_T0
    ; ---- the SPARRA RS: the set that puts its driver on the units' side ----
    lda a:CAR_MODEL, x
    cmp #FGT_CAR_SEAT_MODEL
    bne @set
    lda a:US_SAV + SV_OPT
    and #OPT_MPH
    beq :+
    lda #FGTC_FLIP                      ; mph: compared with the flip
:   .a16
    .i16
    eor z:P_T0
    and #FGTC_FLIP                      ; mph XOR flipped: set L, the model's row
    bne @set
    lda z:P_T0
    ora #FGTC_SETR                      ; else set R
    sta z:P_T0
@set:
    .a16
    .i16
    tya
    xba
    ora z:P_T0
    sta a:FGTC_WANT, x
    rts

; --- fgtc_rel: one axis of a car's position relative to the player, 12.4 ----
; In: X = car * 2 for the x axis, + FGT_CAR_STRIDE for y; Y = 0 / FGT_CAR_STRIDE
; (the player's same field). Out: A = the signed 12.4 offset, carry SET when
; the car is beyond FGTC_CULL_R on this axis. In/out A16 I16. Clobbers P_T0.
fgtc_rel:
    .a16
    .i16
    lda a:CAR_X, x
    sec
    sbc a:CAR_X, y
    and #FGT_WORLD_MASK
    cmp #((FGT_WORLD_MASK + 1) / 2)
    bcc :+
    ora #(FGTC_NONE - FGT_WORLD_MASK)   ; the short way round the torus
:   .a16
    .i16
    clc
    adc #FGTC_CULL_R
    cmp #(FGTC_CULL_R * 2 + 1)
    bcs @far
    sec
    sbc #FGTC_CULL_R
    asl
    asl
    asl
    asl
    sta z:P_T0
    lda a:CAR_FX, x
    sec
    sbc a:CAR_FX, y                     ; -255..255
    clc
    adc #(1 << 8)
    lsr
    lsr
    lsr
    lsr                                 ; 0..31
    sec
    sbc #16                             ; the fraction difference, sixteenths
    clc
    adc z:P_T0
    clc
    rts
@far:
    .a16
    .i16
    sec
    rts

; --- fgtc_project: car P_CAR -> its screen position and wanted frame --------
; In: P_CAR = car * 2 (not the player). In/out A16 I16. Clobbers A, X, Y.
fgtc_project:
    .a16
    .i16
    ldx z:P_CAR
    ldy #0
    jsr fgtc_rel
    bcs @cull
    sta z:P_RX
    lda z:P_CAR
    clc
    adc #FGT_CAR_STRIDE
    tax
    ldy #FGT_CAR_STRIDE
    jsr fgtc_rel
    bcs @cull
    sta z:P_RY
    ; ---- after the flag the camera orbits the player's car: a rival near it
    ; is not drawn (fgtc_orbit_far); (playtest 1) nor a rival in the water
    ; (fgtc_cull_far). Either: the player's place (the flag fell), or a count
    ; of rivals in the water — a far call only then ---------------------------
    lda a:CAR_PLACE
    ora a:US_RFANY
    beq :+
    jsl fgtc_cull_far
    bcs @cull
:   .a16
    .i16
    ; ---- v = rel . forward + the player's own distance ---------------------
    lda z:P_RX
    ldy z:P_SIN
    jsr fgtr_smul
    sta z:P_V
    lda z:P_RY
    ldy z:P_NCOS
    jsr fgtr_smul
    clc
    adc z:P_V
    clc
    adc #FGT_CAR_FWD_124
    bmi @cull
    cmp #FGTC_V_MIN
    bcc @cull
    cmp #FGTC_V_MAX
    bcc @inview
@cull:
    .a16
    .i16
    ldx z:P_CAR
    lda #FGTC_NONE
    sta a:FGTC_WANT, x
    sta a:FGTC_VK, x
    rts
@inview:
    .a16
    .i16
    sta z:P_V
    ; ---- u = rel . right, right = (cos, sin) -------------------------------
    lda #0
    sec
    sbc z:P_NCOS
    tay
    lda z:P_RX
    jsr fgtr_smul
    sta z:P_U
    lda z:P_RY
    ldy z:P_SIN
    jsr fgtr_smul
    clc
    adc z:P_U
    sta z:P_U
    ; ---- the projection tables' two-range index ----------------------------
    lda z:P_V
    cmp #(FGT_PROJ_SPLIT * 16)
    bcs @whole
    lsr
    lsr                                 ; quarter texels
    bra @idx
@whole:
    .a16
    .i16
    lsr
    lsr
    lsr
    lsr
    clc
    adc #(FGT_PROJ_NEAR - FGT_PROJ_SPLIT)
@idx:
    .a16
    .i16
    tax
    lda f:fgt_proj_y_bin, x
    and #255
    beq @cull
    sta z:P_RY                          ; (rel is spent) the screen line
    lda f:fgt_proj_t_bin, x
    and #255
    sta z:P_RX                          ; the tier
    txa
    asl
    tax
    lda f:fgt_proj_k_bin, x             ; FOCAL / v, u8.8
    sta z:P_T1
    ; ---- |u| * k >> 12: the screen x offset --------------------------------
    lda z:P_U
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sta z:RC_STEPX
    lda z:P_T1
    sta z:RC_STEPY
    jsr fgtr_mul12
    cmp #FGTC_X_MAX
    bcs @cull
    sta z:P_T0                          ; |x offset|
    and #(FGTC_NONE - 1)                ; (offset / 2) * 2: a word index
    tax
    lda f:fgt_bear_bin, x               ; this column's bearing off the axis
    sta z:P_T1
    ldx z:P_CAR
    lda z:P_U
    bmi @left
    lda #128
    clc
    adc z:P_T0
    sta a:FGTC_SX, x
    lda a:CAR_H, x
    sec
    sbc z:US_CAM_H
    sec
    sbc z:P_T1
    bra @set
@left:
    .a16
    .i16
    lda #128
    sec
    sbc z:P_T0
    sta a:FGTC_SX, x
    lda a:CAR_H, x
    sec
    sbc z:US_CAM_H
    clc
    adc z:P_T1
@set:
    .a16
    .i16
    pha
    lda z:P_RY
    sta a:FGTC_SY, x
    lda z:P_V
    sta a:FGTC_VK, x
    ldy z:P_RX
    pla
    jmp fgtc_frame

; --- fgtc_sort: draw order, nearest first -----------------------------------
; Insertion sort of six car indices by depth key (an invisible car's key is
; $FFFF, so it sorts last). In/out A16 I16. Clobbers A, X, Y, P_T0, P_T1.
fgtc_sort:
    .a16
    .i16
    ldx #(FGT_CAR_STRIDE - 2)
:   txa
    sta a:FGTC_ORD, x
    dex
    dex
    bpl :-
    ldy #2
@outer:
    .a16
    .i16
    ldx a:FGTC_ORD, y
    stx z:P_T0                          ; the key car
    lda a:FGTC_VK, x
    sta z:P_T1                          ; its depth
    tyx
@inner:
    .a16
    .i16
    cpx #0
    beq @place
    phx
    lda a:FGTC_ORD - 2, x
    tax
    lda a:FGTC_VK, x
    plx
    cmp z:P_T1
    bcc @place
    beq @place
    lda a:FGTC_ORD - 2, x
    sta a:FGTC_ORD, x
    dex
    dex
    bra @inner
@place:
    .a16
    .i16
    lda z:P_T0
    sta a:FGTC_ORD, x
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @outer
    rts

; --- fgtc_pick: stage one out-of-date car's frame for the next VBlank -------
; The player's car first, then the others nearest-first. In/out A16 I16.
fgtc_pick:
    .a16
    .i16
    lda z:UP_ROWS
    bne @done                           ; the last one has not gone out yet
    ; the floor first: a frame with two or more stream slots to write has
    ; the VBlank to itself (this routine runs after fgts_tick)
    lda z:ST_ROW_CNT                    ; (two bytes: rows, then columns)
    and #255
    sta z:P_T0
    lda z:ST_COL_CNT
    and #255
    clc
    adc z:P_T0
    cmp #2
    bcs @done
    ldx #0
    jsr fgtc_try
    bcs @done
    ldy #0
@k:
    .a16
    .i16
    ldx a:FGTC_ORD, y
    phy
    jsr fgtc_try
    ply
    bcs @done
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @k
@done:
    .a16
    .i16
    rts

; fgtc_try: X = car * 2. Carry SET when an upload was staged. A flip-only
; change needs no tiles and is simply adopted (a SPARRA RS's flip changes its
; set too: an upload). In/out A16 I16. Clobbers A, Y,
; P_T0, P_T1; X kept.
fgtc_try:
    .a16
    .i16
    lda a:FGTC_WANT, x
    cmp #FGTC_NONE
    beq @no
    eor a:FGTC_HAVE, x
    beq @no
    and #(FGTC_NONE - FGTC_FLIP)
    bne @need
    lda a:FGTC_WANT, x
    sta a:FGTC_HAVE, x
@no:
    .a16
    .i16
    clc
    rts
@need:
    .a16
    .i16
    lda a:FGTC_WANT, x
    sta a:FGTC_HAVE, x
    xba
    and #255
    sta z:P_T0                          ; the tier
    lda a:FGTC_HAVE, x
    and #FGTC_SETR
    beq :+
    lda #FGT_CAR_SEAT_ROW               ; the SPARRA RS's set R: its own row
    bra :++
:   lda a:CAR_MODEL, x                  ; (a model's row is its number)
:   sta z:P_T1                          ; the directory row
    asl
    asl
    asl
    sec
    sbc z:P_T1                          ; row * 7
    clc
    adc z:P_T0
    sta z:P_T1
    asl
    asl
    asl
    asl
    asl
    clc
    adc z:P_T1                          ; * 33 angles
    sta z:P_T1
    lda a:FGTC_HAVE, x
    and #(FGTC_SETR - 1)                ; the angle
    clc
    adc z:P_T1
    asl
    asl                                 ; four bytes per directory row
    phx
    tax
    lda f:fgt_car_dir_bin, x
    clc
    adc #ES_R_FGT_CARS_T0_ADDR
    sta z:UP_SRC
    lda f:fgt_car_dir_bin + 2, x
    and #255
    clc
    adc #ES_R_FGT_CARS_T0_BANK
    sta z:UP_BANK
    plx
    lda a:fgtc_slot_tile, x
    asl
    asl
    asl
    asl                                 ; 16 VRAM words per tile
    clc
    adc #ES_V_FGT_OBJ_CHR
    sta z:UP_VADDR
    lda z:P_T0
    asl
    tay
    lda a:fgtc_tier_rowb, y
    sta z:UP_ROWB
    sta z:UP_STEP
    lda a:fgtc_tier_rows, y
    sta z:UP_ROWS
    sec
    rts

; --- fgtc_draw: this feature's OAM block, from the frames the slots hold ----
; In/out A16 I16. Clobbers A, X, Y and the draw scratch.
fgtc_draw:
    .a16
    .i16
    ; park all 36 entries (X = 0, Y = 240, tile 0) and clear their hi bits:
    ; a parked sprite must be SMALL — a 32x32 at Y = 240 wraps onto line 0
    ; (only the entries LAST frame filled: the rest are still parked)
    lda z:D_N
    beq @parked
    dec a
    asl
    asl
    tax
:   lda #(240 << 8)
    sta a:FGTC_OAM + 0, x
    stz a:FGTC_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
@parked:
    .a16
    .i16
    ldx #(FGT_N_CARS * 6 - 2)
:   stz a:FGTC_HIB, x                   ; every entry small, x bit 8 clear
    dex
    dex
    bpl :-
    stz z:D_N
    ldy #0
@car:
    .a16
    .i16
    ldx a:FGTC_ORD, y
    phy
    jsr fgtc_draw_car
    ply
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @car
    ; ---- pack the entries' two bits each into the hi table, four a byte ----
    ; WIDTH-RISK: one A8 window around the whole loop, a balanced sep/rep;
    ; the indices stay 16-bit.
    ldx #0
    ldy #0
    sep #$20
    .a8
@pack:
    .a8
    .i16
    lda a:FGTC_HIB + 3, x
    asl
    asl
    ora a:FGTC_HIB + 2, x
    asl
    asl
    ora a:FGTC_HIB + 1, x
    asl
    asl
    ora a:FGTC_HIB + 0, x
    sta a:FGTC_OAM_HI, y
    inx
    inx
    inx
    inx
    iny
    cpy #(FGT_N_CARS * 6 / 4)
    bcc @pack
    rep #$20
    .a16
    rts

; fgtc_draw_car: X = car * 2. In/out A16 I16.
; WIDTH-RISK: OAM bytes are written in A8 windows, each a balanced sep/rep;
; the index registers stay 16-bit throughout. The phx inside the sprite loop
; is pulled on BOTH arms (@skip pulls nothing because it is taken before the
; push).
fgtc_draw_car:
    .a16
    .i16
    lda a:FGTC_WANT, x
    cmp #FGTC_NONE
    bne :+
    rts
:   .a16
    .i16
    lda a:FGTC_HAVE, x
    cmp #FGTC_NONE
    bne :+
    rts
:   .a16
    .i16
    and #FGTC_FLIP
    sta z:D_FLIP
    lda a:FGTC_HAVE, x
    xba
    and #255
    asl
    tay                                 ; tier * 2
    lda a:FGTC_SX, x
    sec
    sbc a:fgtc_tier_ax, y
    sta z:D_X
    lda a:FGTC_SY, x
    sec
    sbc a:fgtc_tier_ay, y
    dec a                               ; OAM y is drawn one line later
    sta z:D_Y
    lda a:fgtc_slot_tile, x
    sta z:D_TILE
    txa                                 ; car * 2 = the palette field
    ora #(2 << 4)                       ; priority 2
    ldx z:D_FLIP
    beq :+
    ora #(1 << 6)                       ; H flip
:   .a16
    .i16
    sta z:D_ATTR
    lda a:fgtc_tier_cnt, y
    sta z:P_T1                          ; sprites in this tier's layout
    lda a:fgtc_tier_spr, y
    tax                                 ; this tier's first record
@spr:
    .a16
    .i16
    lda z:D_FLIP
    beq @nf
    lda a:fgtc_spr_tab + 1, x
    bra @hx
@nf:
    .a16
    .i16
    lda a:fgtc_spr_tab + 0, x
@hx:
    .a16
    .i16
    and #255
    clc
    adc z:D_X
    sta z:P_RX                          ; the sprite's x (signed)
    clc
    adc #32
    cmp #((1 << 8) + 32)
    bcs @skip                           ; wholly off the left or right edge
    lda a:fgtc_spr_tab + 2, x
    and #255
    clc
    adc z:D_Y
    sta z:P_RY
    cmp #224
    bcs @skip
    phx
    lda z:D_N
    asl
    asl
    tay                                 ; this entry's offset in the low table
    sep #$20
    .a8
    lda z:P_RX
    sta a:FGTC_OAM + 0, y
    lda z:P_RY
    sta a:FGTC_OAM + 1, y
    rep #$20
    .a16
    lda a:fgtc_spr_tab + 3, x
    and #255
    clc
    adc z:D_TILE                        ; 9-bit tile number
    sep #$20
    .a8
    sta a:FGTC_OAM + 2, y
    xba
    and #1                              ; the name-table bit
    ora z:D_ATTR
    sta a:FGTC_OAM + 3, y
    rep #$20
    .a16
    ; ---- this entry's hi bits: size << 1 | x bit 8 (packed by fgtc_draw) ---
    lda a:fgtc_spr_tab + 4, x
    and #1
    asl
    sta z:P_T0
    lda z:P_RX
    xba
    and #1
    ora z:P_T0
    ldy z:D_N
    sep #$20
    .a8
    sta a:FGTC_HIB, y
    rep #$20
    .a16
    inc z:D_N
    plx
@skip:
    .a16
    .i16
    txa
    clc
    adc #5
    tax
    dec z:P_T1
    beq @sdone
    jmp @spr                            ; (bne is out of range)
@sdone:
    .a16
    .i16
    rts

; --- fgtc_nmi: copy the staged frame into its slot (VBlank) -----------------
; CONTRACT fgtc_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       UP_ROWS / UP_SRC / UP_BANK / UP_VADDR / UP_ROWB / UP_STEP
;             (staged by fgtc_pick for a car frame, or by fgth_stage for a
;             HUD patch — one upload a VBlank, whoever staged it)
;   out:      every car's wheel and lamp colours written for this frame; the
;             staged tile rows written to the car's VRAM slot (one GP-DMA per
;             row: a slot's rows are 16 tiles apart in VRAM); UP_ROWS cleared
;   clobbers: A, X, Y, N, Z, C, and the channel's $43xx file
;   assumes:  VBlank. It programs its own VMAIN, VMADD and CGADD
;   tail:     rts
fgtc_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgtc_nmi"
    ; ---- the palettes: wheels turn, brake lamps light ------------------------
    ; Per car: the state its palette SHOULD show (bit 0 the wheels' phase,
    ; bit 1 the brake lamp, bit 2 "written once") against the state it shows;
    ; only a change is written. A car's wheel phase is the tick count plus its
    ; own number, so cars change on different ticks.
    ; WIDTH-RISK: A16 only to load the blob offset, a balanced rep/sep; every
    ; port store is A8. The state byte is held on the stack across the
    ; compare and pulled on both paths; the phx is pulled on every path
    ; before the loop steps.
    ldx #(FGT_CAR_STRIDE - 2)
@wheel:
    .a8
    .i16
    txa
    lsr                                 ; the car's number
    clc
    adc z:US_TICKS
    and #FGTC_SPIN_BIT
    beq :+
    lda #1
:   .a8
    .i16
    ldy a:CAR_SPD, x
    bne :+
    lda #0                              ; standing: the wheels are still
:   .a8
    .i16
    ora #(1 << 2)
    pha
    lda a:CAR_CTL, x
    and #CTL_BRAKE                      ; (bit 1)
    ora 1, s
    sta 1, s
    pla
    cmp a:FGTC_PST, x
    bne :+
    jmp @next                           ; its palette already shows this
:   .a8
    .i16
    sta a:FGTC_PST, x
    phx
    pha                                 ; the state, for the two tests below
    txa
    asl
    asl
    asl                                 ; car * 16 colours
    clc
    adc #(ES_C_FGT_CAR_PALS + FGTC_PAL_WHEEL)
    sta a:$2121
    rep #$20
    .a16
    lda a:FGTC_PALX, x
    tax                                 ; this model's colours in the blob
    sep #$20
    .a8
    lda 1, s
    lsr                                 ; the wheels' phase -> carry
    bcc @plain
    lda f:fgt_car_paints_bin + (FGTC_PAL_WHEEL + 1) * 2 + 0, x
    sta a:$2122
    lda f:fgt_car_paints_bin + (FGTC_PAL_WHEEL + 1) * 2 + 1, x
    sta a:$2122
    lda f:fgt_car_paints_bin + FGTC_PAL_WHEEL * 2 + 0, x
    sta a:$2122
    lda f:fgt_car_paints_bin + FGTC_PAL_WHEEL * 2 + 1, x
    sta a:$2122
    bra @lamp
@plain:
    .a8
    .i16
    lda f:fgt_car_paints_bin + FGTC_PAL_WHEEL * 2 + 0, x
    sta a:$2122
    lda f:fgt_car_paints_bin + FGTC_PAL_WHEEL * 2 + 1, x
    sta a:$2122
    lda f:fgt_car_paints_bin + (FGTC_PAL_WHEEL + 1) * 2 + 0, x
    sta a:$2122
    lda f:fgt_car_paints_bin + (FGTC_PAL_WHEEL + 1) * 2 + 1, x
    sta a:$2122
@lamp:
    .a8
    .i16
    txy                                 ; (the blob offset, for the unlit lamp)
    pla                                 ; the state
    plx
    phx
    pha
    txa
    asl
    asl
    asl
    clc
    adc #(ES_C_FGT_CAR_PALS + FGTC_PAL_LAMP)
    sta a:$2121
    pla
    and #CTL_BRAKE
    beq @unlit
    lda #<FGTC_LAMP_LIT
    sta a:$2122
    lda #>FGTC_LAMP_LIT
    sta a:$2122
    bra @wrote
@unlit:
    .a8
    .i16
    tyx
    lda f:fgt_car_paints_bin + FGTC_PAL_LAMP * 2 + 0, x
    sta a:$2122
    lda f:fgt_car_paints_bin + FGTC_PAL_LAMP * 2 + 1, x
    sta a:$2122
@wrote:
    .a8
    .i16
    plx
@next:
    .a8
    .i16
    dex
    dex
    bmi :+
    jmp @wheel                          ; (bpl is out of range)
:   .a8
    .i16
    ; ---- the staged frame ----------------------------------------------------
    lda z:UP_ROWS
    beq @none
    sta z:UP_NCNT
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #ES_H_FGT_CQ_DMAP
    sta a:FGTC_REGS + 0
    lda #ES_H_FGT_CQ_BBAD
    sta a:FGTC_REGS + 1
    lda z:UP_BANK
    sta a:FGTC_REGS + 4
@row:
    .a8
    .i16
    rep #$20
    .a16
    lda z:UP_VADDR
    sta a:$2116
    clc
    adc #(1 << 8)                       ; the next tile row: 16 tiles on
    sta z:UP_VADDR
    lda z:UP_SRC
    sta a:FGTC_REGS + 2
    clc
    adc z:UP_STEP
    sta z:UP_SRC
    lda z:UP_ROWB
    sta a:FGTC_REGS + 5                 ; DAS — re-armed EVERY row
    sep #$20
    .a8
    lda #(1 << ES_H_FGT_CQ_CH)
    sta a:$420B
    dec z:UP_NCNT
    bne @row
    stz z:UP_ROWS
    stz z:UP_ROWS + 1
@none:
    .a8
    .i16
    rts

; --- tables ------------------------------------------------------------------
; A slot is 8 x 6 tiles. Slots 0..3 tile the first OBJ name table two across;
; slots 4 and 5 open the second.
fgtc_slot_tile:
    .word 0 * 16 + 0, 0 * 16 + 8, 6 * 16 + 0, 6 * 16 + 8
    .word (1 << 8) + 0, (1 << 8) + 8
; per tier: bytes per tile row, tile rows, the ground point's pixel
fgtc_tier_rowb:
    .word 8 * 32, 8 * 32, 6 * 32, 4 * 32, 4 * 32, 2 * 32, 2 * 32
fgtc_tier_rows:
    .word 6, 6, 4, 4, 2, 2, 2
fgtc_tier_ax:
    .word FGT_CAR_T0_ANCHOR_X, FGT_CAR_T1_ANCHOR_X, FGT_CAR_T2_ANCHOR_X
    .word FGT_CAR_T3_ANCHOR_X, FGT_CAR_T4_ANCHOR_X, FGT_CAR_T5_ANCHOR_X
    .word FGT_CAR_T6_ANCHOR_X
fgtc_tier_ay:
    .word FGT_CAR_T0_ANCHOR_Y, FGT_CAR_T1_ANCHOR_Y, FGT_CAR_T2_ANCHOR_Y
    .word FGT_CAR_T3_ANCHOR_Y, FGT_CAR_T4_ANCHOR_Y, FGT_CAR_T5_ANCHOR_Y
    .word FGT_CAR_T6_ANCHOR_Y
; per tier: sprites in its layout, and where its records start below
fgtc_tier_cnt:
    .word 6, 6, 3, 1, 2, 1, 1
fgtc_tier_spr:
    .word fgtc_s64 - fgtc_spr_tab, fgtc_s64 - fgtc_spr_tab
    .word fgtc_s48 - fgtc_spr_tab, fgtc_s32 - fgtc_spr_tab
    .word fgtc_s3216 - fgtc_spr_tab, fgtc_s16 - fgtc_spr_tab
    .word fgtc_s16 - fgtc_spr_tab
; sprite records: dx, dx when H-flipped, dy, tile offset in the slot, large?
fgtc_spr_tab:
fgtc_s64:                               ; 64 x 48: two 32x32 over four 16x16
    .byte  0, 32,  0,  0, 1
    .byte 32,  0,  0,  4, 1
    .byte  0, 48, 32, 64, 0
    .byte 16, 32, 32, 66, 0
    .byte 32, 16, 32, 68, 0
    .byte 48,  0, 32, 70, 0
fgtc_s48:                               ; 48 x 32: a 32x32 and two 16x16
    .byte  0, 16,  0,  0, 1
    .byte 32,  0,  0,  4, 0
    .byte 32,  0, 16, 36, 0
fgtc_s32:                               ; 32 x 32
    .byte  0,  0,  0,  0, 1
fgtc_s3216:                             ; 32 x 16: two 16x16
    .byte  0, 16,  0,  0, 0
    .byte 16,  0,  0,  2, 0
fgtc_s16:                               ; 16 x 16
    .byte  0,  0,  0,  0, 0
