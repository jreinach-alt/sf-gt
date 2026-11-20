; =============================================================================
; fgt_maxlv.asm — SUPERFORGE GT: the rivals on MAX (max modes)
; =============================================================================
; Scene-scoped (included inside the race scope, after fgt_race.asm and
; fgt_lines.asm). On MAX nX (forge_gt.inc FGT_LV_*: level n + 1) every rival
; is the same car and driver at (1 + p) times the speed everywhere on its line,
; p = n * FGT_LV_STEP per cent: its corner pace (CAR_AISPD, CAR_AISPDD) and
; its top speed (CAR_VMAX, so the driver's share of it, CAR_AITOP) x (1 + p);
; its pull (accel0) x (1 + p)^2 with its acceleration row stretched (band b
; takes the stock row's pull at speed / (1 + p): US_LVSRC), so it reaches
; (1 + p) times its top speed; and a follower's braking to its line's pace
; (US_LNDEC, FGT_LN_DECEL) x (1 + p)^2 — the braking the same line at
; (1 + p) times the speed needs. The lines, the pace codes and every rule of
; the rival kernel are unchanged: these are the numbers it reads. NORMAL and
; HARD: nothing here changes anything (x 1 everywhere, US_LNDEC =
; FGT_LN_DECEL). design.md §1.2 "Difficulty".
;
; The engine's limits, held (design.md §1.2): a follower runs under a station
; a tick and its speed band is under FGT_BANDS ("a tick is under 2048 (8
; texels)", fgtl_tick) — so a rival's top speed is held at FGT_LV_SPD_MAX;
; the corner paces are bytes (the 8x8 multiplier's operand), held at 255 as
; they always were.
;
; All of it runs at the race's arm (fgtr_arm_far, fgtr_stats: FARCODE); the
; race tick pays one absolute load for its braking constant (fgtl_tick).
; The hardware ALU is the race's own (fgt_race feature.toml fgt_alu).
FGT_LV_SPD_MAX = FGT_BANDS * 64 - 1     ; 8.8: just under 8 texels a tick
.assert FGT_LV_SPD_MAX < FGT_LN_SF_ONE / 2, error, "fgt_maxlv: a rival's top speed is not under half a station a tick"
.assert US_LVSRC_SIZE = FGT_BANDS && US_LVSRC + FGT_BANDS <= (1 << 13), error, "fgt_maxlv: the band table is not FGT_BANDS bytes in the low-RAM mirror"
.assert US_LNDEC2 < (1 << 13) && US_LEVEL < (1 << 13), error, "fgt_maxlv: the braking constants left the low-RAM mirror"

.pushseg
.segment "FARCODE"

; --- fgtr_lv_arm: the race's level, its braking, the band table --------------
; CONTRACT fgtr_lv_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the career (US_SAV)
;   out:      US_LEVEL (fgt_level_far); US_LNDEC = FGT_LN_DECEL x (1 + p)^2,
;             US_LNDEC2 twice it; on MAX, US_LVSRC: for each band b of a
;             rival's row, the stock row's band at speed / (1 + p)
;   clobbers: A, X, N, Z, C, V, RC_T, the ALU
;   assumes:  called before the cars' stats (fgtr_stats reads all three)
;   tail:     rts
fgtr_lv_arm:
    .a16
    .i16
    jsl ::fgt_level_far
    lda #FGT_LN_DECEL
    jsr fgtr_lv_mul
    jsr fgtr_lv_mul
    sta a:US_LNDEC
    asl
    sta a:US_LNDEC2
    lda a:US_LEVEL
    and #255
    cmp #FGT_LV_MAX
    bcc @out
    ; src(b) = floor((b + 1/2) / (1 + p)) = (20 b + 10) / (2 (10 + n))
    dec a                               ; n
    clc
    adc #FGT_LV_DEN
    asl
    sta z:RC_T                          ; 2 (10 + n), at most 38
    ldx #0
    lda #(FGT_LV_DEN)                   ; 20 b + 10, b = 0
@b:
    .a16
    .i16
    pha
    sta a:$4204                         ; the dividend (at most 630)
    ; WIDTH-RISK: A8 windows for the divider's byte port and the table's
    ; byte, balanced sep/rep; X is the band (I16) throughout
    sep #$20
    .a8
    lda z:RC_T
    sta a:$4206                         ; sixteen cycles to the quotient
    rep #$20
    .a16
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    lda a:$4214
    sep #$20
    .a8
    sta a:US_LVSRC, x
    rep #$20
    .a16
    pla
    clc
    adc #(2 * FGT_LV_DEN)
    inx
    cpx #FGT_BANDS
    bcc @b
@out:
    .a16
    .i16
    rts

; --- fgtr_lv_mul: x (1 + p) -----------------------------------------------------
; In: A = a value under 7282 (x * 9 fits a word). Out: A = A + A * n / 10
; (rounded down) on MAX nX, A itself on NORMAL and HARD (US_LEVEL). In/out
; A16 I16. Clobbers N, Z, C, V and the ALU; X, Y kept.
; WIDTH-RISK: two A8 windows for the multiplier's byte ports and one for the
; divisor, each a balanced sep/rep; every pha / pla here is A16 (two bytes)
fgtr_lv_mul:
    .a16
    .i16
    pha                                 ; [1,s] x
    lda a:US_LEVEL
    and #255
    cmp #FGT_LV_MAX
    bcc @same
    dec a                               ; n = 1..9
    sep #$20
    .a8
    sta a:$4202
    lda 2, s                            ; x's high byte (at most 28)
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216                         ; x_hi * n: under 256
    xba                                 ; * 256
    pha                                 ; [1,s] it, [3,s] x
    sep #$20
    .a8
    lda 3, s                            ; x's low byte
    sta a:$4203
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    clc
    adc 1, s                            ; x * n
    sta a:$4204
    sep #$20
    .a8
    lda #FGT_LV_DEN
    sta a:$4206                         ; / 10: sixteen cycles to the quotient
    rep #$20
    .a16
    pla                                 ; (x_hi * n * 256 dropped)
    nop
    nop
    nop
    nop
    nop
    nop
    lda a:$4214                         ; x * n / 10
    clc
    adc 1, s
    sta 1, s                            ; x + x * n / 10
@same:
    .a16
    .i16
    pla
    rts

; --- fgtr_lv_car: x (1 + p) for a rival -----------------------------------------
; CONTRACT fgtr_lv_car
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, A = one of its numbers (under 7282); US_LEVEL
;   out:      A x (1 + p) for a rival (fgtr_lv_mul), A itself for the
;             player's car (X = 0) and on NORMAL and HARD
;   clobbers: N, Z, C, V, the ALU; X, Y kept
;   assumes:  fgtr_lv_arm has run this race
;   tail:     rts
fgtr_lv_car:
    .a16
    .i16
    cpx #0
    beq :+
    jmp fgtr_lv_mul
:   .a16
    .i16
    rts

; --- fgtr_lv_spd: a rival's top speed on MAX -----------------------------------
; A stock top speed is far under the limit, so the hold only binds on MAX.
; CONTRACT fgtr_lv_spd
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, A = its top speed (8.8); US_LEVEL
;   out:      A as fgtr_lv_car, then held at FGT_LV_SPD_MAX (the engine's limit)
;   clobbers: N, Z, C, V, the ALU; X, Y kept
;   assumes:  fgtr_lv_arm has run this race
;   tail:     rts
fgtr_lv_spd:
    .a16
    .i16
    jsr fgtr_lv_car
    cmp #(FGT_LV_SPD_MAX + 1)
    bcc :+
    lda #FGT_LV_SPD_MAX
:   .a16
    .i16
    rts

; --- fgtr_lv_row: a rival's acceleration row, stretched ------------------------
; Band b takes the pull of band US_LVSRC[b], never above b, so a descending
; pass reads only bands not yet written.
; CONTRACT fgtr_lv_row
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, its row built (CAR_ACCROW; its pull already
;             x (1 + p)^2: fgtr_stats); US_LEVEL, US_LVSRC
;   out:      on MAX, a rival's row stretched in place; otherwise untouched
;   clobbers: A, N, Z, C, RC_D1; X, Y kept
;   assumes:  fgtr_lv_arm has run this race
;   tail:     rts
fgtr_lv_row:
    .a16
    .i16
    cpx #0
    beq @out
    lda a:US_LEVEL
    and #255
    cmp #FGT_LV_MAX
    bcc @out
    phx
    phy
    lda a:CAR_ACCROW, x
    sta z:RC_D1                         ; the row's offset in US_ACCROW
    ldy #((FGT_BANDS - 1) * 2)          ; band b * 2, the last first
@b:
    .a16
    .i16
    tya
    lsr
    tax
    lda a:US_LVSRC, x                   ; the band it takes its pull from
    and #255
    asl
    clc
    adc z:RC_D1
    tax
    lda a:US_ACCROW, x
    pha
    tya
    clc
    adc z:RC_D1
    tax
    pla
    sta a:US_ACCROW, x
    dey
    dey
    bpl @b
    ply
    plx
@out:
    .a16
    .i16
    rts
.popseg
