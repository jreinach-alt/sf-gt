; =============================================================================
; fgt_level.asm — SUPERFORGE GT: the difficulty ladder (max modes)
; =============================================================================
; Global (top level). Eleven levels kept with the career (forge_gt.inc
; FGT_LV_*): NORMAL, HARD, then MAX, MAX 2X .. MAX 9X — MAX nX is level
; n + 1 and p = n * FGT_LV_STEP per cent (MAX is n = 1). Every MAX level is
; HARD (its fields, no catch-up, its run-off; the menu and the race read
; OPT_HARD, which stays set from HARD up) and on top of it: each prize
; x (1 - p) and each price x (1 + p), both rounded UP to the next 100 CR;
; the rivals' pace x (1 + p) (the race's fgt_maxlv.asm); and only a win
; opens the next event (HARD: a top-2 place; NORMAL: the podium).
; docs/fgt/design.md §1.2 "Difficulty".
;
; The level is SV_LEVEL in the save block, a byte that was spare (zero in
; every career saved before it): a career with 0 there is NORMAL or, with
; OPT_HARD set, HARD — so an old HARD career loads as HARD, and the format
; is not bumped. US_LEVEL holds it decoded (fgt_level_far).
;
; No hardware ALU here (it is the race's, fgt_race feature.toml): money is
; BCD, summed in decimal mode. Cold code (a menu page, a purchase, the
; results), so all of it is in the far code bank: jsl in, rtl out, DB 0.
.assert SV_LEVEL = SV_OPT + 1, error, "fgt_level: the options are stored as a word whose high byte is the level (menu.asm options_set)"
.assert FGT_LV_STEP = 10, error, "fgt_level: the money's rate is a whole tenth (one BCD digit of shift)"
.assert US_MONEY_SIZE = 12 && US_MONEY + 12 <= (1 << 13) && US_LEVEL < (1 << 13), error, "fgt_level: the level and the money left the low-RAM mirror (absolute addressing, DB 0)"
.assert FGT_CAR_REC = 16 && FGT_N_CAR_MODELS = 8, error, "fgt_level: fgt_sale_far reads a car's price at +12 of a 16-byte record, model & 7"
.assert FGT_SELL_PERCENT = 60, error, "fgt_level: the resale is six tenths of the price paid"
.assert FGT_N_EVENTS <= 16 && FGT_LV_N <= 16, error, "fgt_level: the MAX run (SV_MRUN) keeps an event and a level a nibble each"
FGT_LV_DEN = 100 / FGT_LV_STEP          ; (1 +- p) = (FGT_LV_DEN +- n) / FGT_LV_DEN
LV_BCD_LOW3 = (1 << 12) - 1             ; a BCD word's three low places
LV_BCD_HIGH2 = ((1 << 8) - 1) << 8      ; ...and its two high places
LV_BCD_100 = 1 << 8                     ; 100, in BCD

.pushseg
.segment "FARCODE"

; --- fgt_level_top_far: the highest level the career has open ----------------
; (int16; the owner: "Max and the next difficulties after that need to be
; unlocked by winning the last race on the previous difficulty".) NORMAL and
; HARD are always open; MAX nX opens with a GRAND FINAL won on the level
; below it. The ending's CHAMPION mark says it already (SV_CHAMP: the highest
; level the final was won at, + 1; 0 never; never lowered), so the top open
; level is max(1, SV_CHAMP), held at MAX 9X — no byte of its own. A DEBUG
; session (US_CODE) has every level open, in work RAM only as before.
; CONTRACT fgt_level_top_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SAV (SV_CHAMP), US_CODE
;   out:      A = the highest open level, FGT_LV_HARD..FGT_LV_N-1
;   clobbers: A, N, Z, C
;   assumes:  called with jsl
;   tail:     rtl
fgt_level_top_far:
    .a16
    .i16
    lda f:US_CODE_LONG
    and #255
    bne @lvall                          ; DEBUG: every level
    ; (int20) SV_CHAMP is the block's last byte: an A16 read AT it reads one
    ; byte past US_SAV (work RAM nothing wrote), so read the word ENDING at it
    lda f:US_SAV_LONG + SV_CHAMP - 1
    xba
    and #255
    cmp #FGT_LV_HARD
    bcs :+
    lda #FGT_LV_HARD                    ; (never won, or won on NORMAL)
:   .a16
    .i16
    cmp #FGT_LV_N
    bcc @lvtop
@lvall:
    .a16
    .i16
    lda #(FGT_LV_N - 1)
@lvtop:
    .a16
    .i16
    rtl

; --- fgt_level_clamp_far: a career read from the battery ----------------------
; CONTRACT fgt_level_clamp_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SAV (SV_LEVEL, SV_CHAMP), US_CODE
;   out:      SV_LEVEL in the block held to the top open level (a career
;             saved at a level it never opened, by a ROM before the unlock
;             rule), and (int17) the MAX run made the top open level's
;             (fgt_run_norm_far): written to work RAM only, saved with the
;             next change
;   clobbers: A, N, Z, C
;   assumes:  fgsv_read, a career just read
;   tail:     rtl
fgt_level_clamp_far:
    .a16
    .i16
    jsl fgt_level_top_far
    pha                                 ; the top open level
    lda f:US_SAV_LONG + SV_LEVEL
    and #255
    cmp 1, s
    pla                                 ; (A = the top; pla keeps C)
    bcc @lvok                           ; (under it: kept)
    ; WIDTH-RISK: one A8 store (SV_LEVEL is a byte), a balanced sep/rep
    sep #$20
    .a8
    sta f:US_SAV_LONG + SV_LEVEL        ; (OPT_HARD stays: the top is HARD up)
    rep #$20
    .a16
@lvok:
    .a16
    .i16
    jsl fgt_run_norm_far                ; (int17) the run, the top level's
    rtl

; --- fgt_level_far: the career's level ----------------------------------------
; CONTRACT fgt_level_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SAV (SV_LEVEL, SV_OPT, SV_CHAMP), US_CODE
;   out:      A = the level, 0..FGT_LV_N-1, and US_LEVEL = it. SV_LEVEL when
;             it is not 0 (held at MAX 9X); else HARD if OPT_HARD is set
;             (a career saved before the levels), else NORMAL — and never
;             above the top open level (fgt_level_top_far)
;   clobbers: A, N, Z, C
;   assumes:  called with jsl
;   tail:     rtl
fgt_level_far:
    .a16
    .i16
    lda f:US_SAV_LONG + SV_LEVEL
    and #255
    bne @lv
    lda f:US_SAV_LONG + SV_OPT
    and #OPT_HARD
    beq @put                            ; (A = 0: NORMAL)
    lda #FGT_LV_HARD
    bra @put
@lv:
    .a16
    .i16
    pha                                 ; the level byte
    jsl fgt_level_top_far
    cmp 1, s
    bcc :+                              ; the top open level is under it
    lda 1, s
:   .a16
    .i16
    sta 1, s
    pla                                 ; min(the byte, the top open level)
@put:
    .a16
    .i16
    ; WIDTH-RISK: one A8 store (US_LEVEL is a byte), a balanced sep/rep
    sep #$20
    .a8
    sta f:US_LEVEL_LONG
    rep #$20
    .a16
    rtl

; --- fgt_level_set_far: a new level for the career ----------------------------
; CONTRACT fgt_level_set_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the level, 0..FGT_LV_N-1
;   out:      US_LEVEL = it; A = the options WORD to store at SV_OPT (its
;             low byte the options with OPT_HARD set from HARD up, its high
;             byte the level: SV_LEVEL). The block itself is not written
;   clobbers: A, N, Z, C
;   assumes:  called with jsl
;   tail:     rtl
fgt_level_set_far:
    .a16
    .i16
    ; WIDTH-RISK: an A8 window over xba's byte swaps, a balanced sep/rep;
    ; the A16 entry's high byte is 0 (a level), so B starts 0
    sep #$20
    .a8
    sta f:US_LEVEL_LONG
    xba                                 ; B = the level, A = 0
    lda f:US_SAV_LONG + SV_OPT
    and #<(~OPT_HARD)
    xba                                 ; A = the level (Z: NORMAL), B = options
    beq @word
    xba
    ora #OPT_HARD                       ; HARD and every MAX: HARD's bit
    xba
@word:
    .a8
    .i16
    xba                                 ; A = options, B = the level
    rep #$20
    .a16
    rtl

; --- fgt_unlock_far: does a place open the next event? -----------------------
; CONTRACT fgt_unlock_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the place (1..6); the career's level
;   out:      carry CLEAR if it opens the next event at the level (NORMAL a
;             podium place, HARD the top two, every MAX a win), SET if not.
;             US_LEVEL set (fgt_level_far)
;   clobbers: A, N, Z, C
;   assumes:  called with jsl
;   tail:     rtl
fgt_unlock_far:
    .a16
    .i16
    phx
    pha                                 ; the place
    jsl fgt_level_far
    cmp #FGT_LV_MAX
    bcc :+
    lda #FGT_LV_MAX                     ; (every MAX level alike)
:   .a16
    .i16
    tax
    lda f:lv_open, x
    and #255
    inc a
    pha                                 ; the first place that does not
    lda 3, s
    cmp 1, s                            ; C: the place is that or worse
    pla
    pla
    plx
    rtl
lv_open:    .byte 3, 2, 1               ; NORMAL, HARD, MAX: the last place that opens it
            .byte 0                     ; (the A16 read of the last entry)

; --- (int17) the MAX run: each MAX level a fresh climb ------------------------
; The owner (int16 audit-1 A1-1, option B): each MAX level is climbed afresh
; from ROOKIE CUP 1, a win opening the next event. NORMAL and HARD share the
; career's progress (SV_PROG), as always. On a MAX level:
;   * won there already (SV_CHAMP above it: its GRAND FINAL won, which is
;     what opened the level above) — every event;
;   * the top open level, not yet won — the run's progress (SV_MRUN: the low
;     nibble the newest event open, the high nibble the level it belongs to;
;     a run of another level, or none, is 0: ROOKIE CUP 1 alone).
; Winning the top level's GRAND FINAL opens the next level (the mark) and
; its run starts at ROOKIE CUP 1 (fgt_run_norm_far, from RESULTS); at
; MAX 9X nothing opens and its run stays where it is. A DEBUG session has
; every event open at every level (work RAM only, as before).

; WIDTH-RISK: every pha / pla here is A16 (two bytes); each path pops the one
; push it made.
; CONTRACT fgt_prog_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SAV (SV_PROG, SV_MRUN, SV_CHAMP, the level), US_CODE
;   out:      A = the newest event open at the career's level,
;             0..FGT_N_EVENTS-1. US_LEVEL set (fgt_level_far) unless DEBUG
;   clobbers: A, N, Z, C
;   assumes:  called with jsl
;   tail:     rtl
fgt_prog_far:
    .a16
    .i16
    lda f:US_CODE_LONG
    and #255
    bne @all                            ; DEBUG: every event
    jsl fgt_level_far
    cmp #FGT_LV_MAX
    bcs @max
    lda f:US_SAV_LONG + SV_PROG         ; NORMAL, HARD: the career's own
    and #255
    rtl
@max:
    .a16
    .i16
    pha                                 ; [1,s] the level, L
    ; (int20) SV_CHAMP is the block's last byte: an A16 read AT it reads one
    ; byte past US_SAV (work RAM nothing wrote), so read the word ENDING at it
    lda f:US_SAV_LONG + SV_CHAMP - 1
    xba
    and #255
    cmp 1, s
    beq @run                            ; the mark is L: not won here yet
    bcs @won                            ; above L: L's GRAND FINAL won
@run:
    .a16
    .i16
    lda f:US_SAV_LONG + SV_MRUN
    and #255
    lsr
    lsr
    lsr
    lsr
    cmp 1, s
    bne @zero                           ; another level's run: not begun
    lda f:US_SAV_LONG + SV_MRUN
    and #15
    cmp #FGT_N_EVENTS
    bcc @got
@won:
    .a16
    .i16
    lda #(FGT_N_EVENTS - 1)
    bra @got
@zero:
    .a16
    .i16
    lda #0
@got:
    .a16
    .i16
    sta 1, s
    pla
    rtl
@all:
    .a16
    .i16
    lda #(FGT_N_EVENTS - 1)
    rtl

; WIDTH-RISK: A16 pha / pla (two bytes each, balanced on both paths); one
; A8 store a path, a balanced sep/rep.
; CONTRACT fgt_prog_set_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the newest event now open at the career's level (one more
;             than fgt_prog_far said: RESULTS, a race that opened the next)
;   out:      on NORMAL and HARD SV_PROG = it; on a MAX level the run, SV_MRUN =
;             the level << 4 | it. Work RAM (the block); RESULTS saves it
;   clobbers: A, N, Z, C
;   assumes:  called with jsl; never on a MAX level already won (all open)
;   tail:     rtl
fgt_prog_set_far:
    .a16
    .i16
    pha                                 ; [1,s] the progress
    jsl fgt_level_far
    cmp #FGT_LV_MAX
    bcs @mx
    pla
    sep #$20
    .a8
    sta f:US_SAV_LONG + SV_PROG
    rep #$20
    .a16
    rtl
@mx:
    .a16
    .i16
    asl
    asl
    asl
    asl                                 ; the level, in the high nibble
    ora 1, s
    sta 1, s
    pla
    sep #$20
    .a8
    sta f:US_SAV_LONG + SV_MRUN
    rep #$20
    .a16
    rtl

; WIDTH-RISK: A16 pha / pla (two pushes, two pops on the MAX path); one A8
; store, a balanced sep/rep.
; CONTRACT fgt_run_norm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SAV (SV_MRUN, SV_CHAMP), US_CODE
;   out:      SV_MRUN in work RAM made the top open MAX level's run: kept
;             when it is that level's (its progress held to the events),
;             else that level at ROOKIE CUP 1; 0 while no MAX level is open
;   clobbers: A, N, Z, C
;   assumes:  called with jsl: the load (fgt_level_clamp_far) and RESULTS
;             after fgen_win_far (a GRAND FINAL won opens the next level)
;   tail:     rtl
fgt_run_norm_far:
    .a16
    .i16
    jsl fgt_level_top_far
    cmp #FGT_LV_MAX
    bcs :+
    lda #0                              ; no MAX level open: no run
    bra @st
:   .a16
    .i16
    pha                                 ; [1,s] the top open level
    lda f:US_SAV_LONG + SV_MRUN
    and #255
    lsr
    lsr
    lsr
    lsr
    cmp 1, s
    beq @mine
    lda #0                              ; another level's run: from ROOKIE CUP 1
    bra @n
@mine:
    .a16
    .i16
    lda f:US_SAV_LONG + SV_MRUN
    and #15
    cmp #FGT_N_EVENTS
    bcc @n
    lda #(FGT_N_EVENTS - 1)
@n:
    .a16
    .i16
    pha                                 ; [1,s] the progress, [3,s] the level
    lda 3, s
    asl
    asl
    asl
    asl
    ora 1, s
    sta 3, s
    pla
    pla                                 ; the level << 4 | the progress
@st:
    .a16
    .i16
    sep #$20
    .a8
    sta f:US_SAV_LONG + SV_MRUN
    rep #$20
    .a16
    rtl

; --- fgt_money_far: an amount at the career's level --------------------------
; CONTRACT fgt_money_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       Y = the bank-0 address of four BCD bytes (low byte first): a
;             catalogue price or prize; A = the kind (FGT_MONEY_COST, _PRIZE,
;             _RES); the career's level
;   out:      Y = the address of the amount at the level: on NORMAL and HARD
;             the same Y (the catalogue's own); on MAX nX a price x (1 + p),
;             a prize x (1 - p), rounded UP to the next 100, in US_MONEY (a
;             RES prize in US_MONEY + 8, which nothing else writes).
;             US_LEVEL set (fgt_level_far)
;   clobbers: A, N, Z, C, V
;   assumes:  called with jsl
;   tail:     rtl
fgt_money_far:
    .a16
    .i16
    phx
    pha                                 ; the kind
    jsl fgt_level_far
    tax                                 ; X = the level
    pla
    jsr fgt_money_lv
    plx
    rtl

; fgt_money_lv: as fgt_money_far, the level in X. In/out A16 I16. Clobbers
; A, X.
; WIDTH-RISK: decimal mode is set and cleared inside (between @add and
; @exact: adc only; dec and the shifts are binary whatever D says); nothing
; is called while it is set. Every pha / pla here is A16 (two bytes).
fgt_money_lv:
    .a16
    .i16
    cpx #FGT_LV_MAX
    bcs :+
    rts                                 ; NORMAL, HARD: the catalogue's own
:   .a16
    .i16
    pha                                 ; [1,s] the kind
    txa
    dec a                               ; n: MAX nX, 1..9
    tax
    lda 1, s
    cmp #FGT_MONEY_COST
    bne @prize
    txa
    clc
    adc #FGT_LV_DEN                     ; a price: (10 + n) tenths
    bra @m
@prize:
    .a16
    .i16
    txa
    eor #$FFFF
    sec
    adc #FGT_LV_DEN                     ; a prize: (10 - n) tenths
@m:
    .a16
    .i16
    pha                                 ; [1,s] tenths to add, [3,s] the kind
    ldx #0                              ; X: the result's offset in US_MONEY
    lda 3, s
    cmp #FGT_MONEY_RES
    bne :+
    ldx #8
:   .a16
    .i16
    stz a:US_MONEY + 0, x
    stz a:US_MONEY + 2, x
    sed
@add:
    .a16
    .i16
    lda a:US_MONEY + 0, x               ; W += the amount, m times: W = 10 (1 +- p) V
    clc
    adc a:0, y
    sta a:US_MONEY + 0, x
    lda a:US_MONEY + 2, x
    adc a:2, y
    sta a:US_MONEY + 2, x
    lda 1, s
    dec a
    sta 1, s
    bne @add
    ; ceil(W / 1000) * 100: one digit off (W / 10), the units and tens
    ; cleared, and a hundred more if any of W's three low digits was not 0
    lda a:US_MONEY + 0, x
    and #LV_BCD_LOW3
    sta 1, s                            ; non-zero: round up
    .repeat 4
        lsr a:US_MONEY + 2, x
        ror a:US_MONEY + 0, x
    .endrepeat
    lda a:US_MONEY + 0, x
    and #LV_BCD_HIGH2
    sta a:US_MONEY + 0, x
    lda 1, s
    beq @exact
    lda a:US_MONEY + 0, x
    clc
    adc #LV_BCD_100                     ; + 100 CR
    sta a:US_MONEY + 0, x
    lda a:US_MONEY + 2, x
    adc #0
    sta a:US_MONEY + 2, x
@exact:
    .a16
    .i16
    cld
    pla
    pla
    txa
    clc
    adc #US_MONEY
    tay
    rts

; --- fgt_sale_far: what the dealer pays for a garage car ---------------------
; WIDTH-RISK: decimal mode between sed and cld (adc only; dex is binary).
; CONTRACT fgt_sale_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = the car's garage record (US_SAV + SVC_MODEL, x: menu.asm
;             mn_slot_x), a car in it
;   out:      Y = US_MONEY: FGT_SELL_PERCENT of what was paid for it — its
;             model's price at the level it was bought at (SVC_LEVEL; 0, the
;             catalogue's price, for a car bought before the levels). On
;             NORMAL that is the catalogue's price * 6 / 10, as it always was
;   clobbers: A, Y, N, Z, C, V
;   assumes:  called with jsl
;   tail:     rtl
fgt_sale_far:
    .a16
    .i16
    phx
    lda a:US_SAV + SVC_LEVEL, x
    and #255
    cmp #FGT_LV_N
    bcc :+
    lda #(FGT_LV_N - 1)
:   .a16
    .i16
    pha                                 ; the level it was bought at
    lda a:US_SAV + SVC_MODEL, x
    and #7
    .repeat 4
        asl                             ; FGT_CAR_REC bytes a model
    .endrepeat
    clc
    adc #(.loword(fgt_car_tab) + 12)
    tay
    plx
    lda #FGT_MONEY_COST
    jsr fgt_money_lv                    ; Y = the price paid
    lda a:0, y
    sta a:US_MONEY + 4
    lda a:2, y
    sta a:US_MONEY + 6
    stz a:US_MONEY + 0
    stz a:US_MONEY + 2
    ldx #(FGT_SELL_PERCENT / 10)
    sed
:   lda a:US_MONEY + 0
    clc
    adc a:US_MONEY + 4
    sta a:US_MONEY + 0
    lda a:US_MONEY + 2
    adc a:US_MONEY + 6
    sta a:US_MONEY + 2
    dex
    bne :-
    cld
    .repeat 4                           ; / 10: exact, every price ends in 00
        lsr a:US_MONEY + 2
        ror a:US_MONEY + 0
    .endrepeat
    ldy #US_MONEY
    plx
    rtl

; --- fgt_lvname_far: a level's name -------------------------------------------
; CONTRACT fgt_lvname_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the level (0..FGT_LV_N-1), X = the cell
;   out:      NORMAL, HARD, MAX or MAX nX written from the cell, in FGTT_ATTR;
;             X = the cell after it
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsl
;   tail:     rtl
fgt_lvname_far:
    .a16
    .i16
    pha                                 ; the level
    txy                                 ; Y: the cell
    ldx #(lvs_normal - lvs)
    cmp #FGT_LV_HARD
    bcc @str
    beq @hard
    ldx #(lvs_max - lvs)
    bra @str
@hard:
    .a16
    .i16
    ldx #(lvs_hard - lvs)
@str:
    .a16
    .i16
    lda f:lvs, x
    and #255
    beq @num
    phx
    tyx
    jsl ::fgtt_putc_l
    txy
    plx
    inx
    bra @str
@num:
    .a16
    .i16
    tyx
    pla
    cmp #(FGT_LV_MAX + 1)
    bcc @out                            ; NORMAL, HARD, MAX: the name alone
    dec a                               ; MAX nX: n = the level - 1
    clc
    adc #'0'
    pha
    lda #' '
    jsl ::fgtt_putc_l
    pla
    jsl ::fgtt_putc_l
    lda #'X'
    jsl ::fgtt_putc_l
@out:
    .a16
    .i16
    rtl
lvs:
lvs_normal: .asciiz "NORMAL"
lvs_hard:   .asciiz "HARD"
lvs_max:    .asciiz "MAX"
.popseg
