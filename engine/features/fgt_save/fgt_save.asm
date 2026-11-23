; =============================================================================
; fgt_save.asm — SUPERFORGE GT: the career block and its battery copies
; =============================================================================
; Global (top level). The live block is US_SAV in work RAM (state.toml); the
; battery holds FGT_SLOTS copies of it, one a career, in the fgt_save_ram
; claim: slot s at s * SV_SIZE. US_SLOT says which one is being played.
; Layout: forge_gt.inc SV_*.
.assert US_SAV_SIZE = SV_SIZE && ES_S_FGT_SAVE_RAM_SIZE = SV_SIZE * FGT_SLOTS, error, "fgt_save: the block, its RAM and its battery claim are not one size"
.assert US_SAV + SV_SIZE <= (1 << 13), error, "fgt_save: the block left the low-RAM mirror (it is read with absolute addressing)"
.assert SV_SIZE = 72, error, "fgt_save: fgsv_base multiplies the slot by 72"
.assert ES_S_FGT_SAVE_RAM < ES_S_FGT_REC_RAM && ES_S_FGT_REC_RAM = ES_S_FGT_SAVE_RAM + ES_S_FGT_SAVE_RAM_SIZE && ES_S_FGT_RVPB_RAM >= ES_S_FGT_REC_RAM + ES_S_FGT_REC_RAM_SIZE, error, "fgt_save: the careers' block is not first, the records after it, the revisit bests last: an int19 battery's careers would not load"
.assert US_RVPB_SIZE = RV_SIZE && ES_S_FGT_RVPB_RAM_SIZE = RV_SIZE * FGT_SLOTS, error, "fgt_save: the revisit bests, their RAM and their battery claim are not one size"
.assert SV_PB >= SV_LAST + 1 && SV_PB + FGT_N_CIRCUITS * 2 <= SV_SIZE, error, "fgt_save: the best laps are not inside the block"
.assert US_REC_SIZE = CR_SIZE && ES_S_FGT_REC_RAM_SIZE = CR_SIZE, error, "fgt_save: the course records, their RAM and their battery claim are not one size"
.assert US_LAPT_SIZE = FGT_MAX_LAPS * 2 && FGT_REC_MAX_LAPS <= FGT_MAX_LAPS, error, "fgt_save: an event has more laps than US_LAPT holds"
.assert FGT_REC_SEEDS = FGT_N_TRACKS, error, "fgt_save: the seeds are not one a track layout"
; The magic word is 'F' and the format's version (SV_VER): a slot written by
; any other format fails it and reads as empty — no migration, no partial
; read. FGT_SAVE_VERSION is bumped whenever the layout or meaning changes.
.assert SV_VER = SV_MAGIC + 1 && FGT_SAVE_VERSION <> 'G' && FGT_SAVE_VERSION < 256, error, "fgt_save: the version is the magic word's high byte, and not the first format's 'G'"
FGSV_MAGIC = 'F' | (FGT_SAVE_VERSION << 8)
FGSV_RMAGIC = 'R' | (FGT_SAVE_VERSION << 8)   ; the course records' (same version)
FGSV_PMAGIC = 'P' | (FGT_SAVE_VERSION << 8)   ; (revisits) a career's revisit bests'
FGSV_WRAM   = US_SAV_LONG - US_SAV            ; the work-RAM bank's first byte, long

; fgsv_sum: A = the checksum of the block at US_SAV. In/out A16 I16.
fgsv_sum:
    .a16
    .i16
    lda #FGSV_MAGIC                     ; seeded, so an all-zero block fails
    ldx #SV_CREDITS
:   clc
    adc f:US_SAV_LONG, x
    inx
    inx
    cpx #SV_SIZE
    bcc :-
    rts

; fgsv_base: X = the current slot's offset in the battery claim. A slot number
; out of range (work RAM is noise before the first file is chosen) reads as
; slot 0. In/out A16 I16. Clobbers A, Y.
fgsv_base:
    .a16
    .i16
    lda f:US_SLOT_LONG
    and #255
    cmp #FGT_SLOTS
    bcc :+
    lda #0
:   .a16
    .i16
    .repeat 3
        asl
    .endrepeat
    pha                                 ; slot * 8
    .repeat 3
        asl
    .endrepeat                          ; slot * 64
    clc
    adc 1, s                            ; slot * 72
    tax
    ply
    rts

; --- fgsv_save: stamp the block and copy it to its battery slot --------------
; CONTRACT fgsv_save
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT = the slot; US_CODE (non-zero: a DEBUG session)
;   out:      the block's magic and checksum set; all of it copied to the slot,
;             and the course records (US_REC) to their block if they changed
;             (US_REC_DIRTY) — except in a DEBUG session (the title's code
;             was entered this power-on), when the battery is not written at
;             all, and when US_SLOT is past the battery's slots (>= FGT_SLOTS:
;             a DEBUG session's FGT_SLOT_DEBUG), when nothing is written either
;             (two gates: either alone keeps the battery as it was)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  nothing — SRAM is written through long addressing
;   tail:     rts
fgsv_save:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_save"
    lda #FGSV_MAGIC
    sta f:US_SAV_LONG + SV_MAGIC
    jsr fgsv_sum
    sta f:US_SAV_LONG + SV_SUM
    sep #$20
    .a8
    lda f:US_CODE_LONG                  ; a DEBUG session: the career lives in
    bne @out8                           ; work RAM only (docs/fgt/design.md 3)
    lda f:US_SLOT_LONG                  ; ...and a slot that is not one of the
    cmp #FGT_SLOTS                      ; battery's (a DEBUG session's own,
    rep #$20                            ; FGT_SLOT_DEBUG) is never written
    .a16                                ; (rep keeps C)
    bcs @out
    jsr fgsv_base
    ldy #0
:   lda a:US_SAV, y
    sta f:ES_S_FGT_SAVE_RAM_LONG, x
    inx
    inx
    iny
    iny
    cpy #SV_SIZE
    bcc :-
    jsl fgsv_rv_save_far                ; ...its revisit bests (their block)
    jsl fgsv_rec_save_far               ; ...and the course records, if changed
@out:
    .a16
    .i16
    rts
@out8:
    .a8
    .i16
    rep #$20
    .a16
    rts

; --- fgsv_read: a battery slot -> the block ----------------------------------
; CONTRACT fgsv_read
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT = the slot
;   out:      US_SAV holds the slot's bytes. Carry CLEAR if its magic and
;             checksum both hold (a career: its SV_LEVEL then held to its top
;             open level, fgt_level_clamp_far, in work RAM only); carry SET
;             if not (an empty slot: the block is then noise, and fgsv_new
;             is the way to make it one)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgsv_read:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_read"
    jsr fgsv_base
    ldy #0
:   lda f:ES_S_FGT_SAVE_RAM_LONG, x
    sta a:US_SAV, y
    inx
    inx
    iny
    iny
    cpy #SV_SIZE
    bcc :-
    lda f:US_SAV_LONG + SV_MAGIC
    cmp #FGSV_MAGIC
    bne @empty
    jsr fgsv_sum
    cmp f:US_SAV_LONG + SV_SUM
    bne @empty
    jsl ::fgt_level_clamp_far           ; (int16: a level it has not opened)
    jsl fgsv_rv_read_far                ; (revisits) its revisit bests
    clc
    rts
@empty:
    .a16
    .i16
    sec
    rts

; --- fgsv_erase: empty a battery slot ----------------------------------------
; CONTRACT fgsv_erase
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT = the slot; US_CODE (non-zero: a DEBUG session)
;   out:      the slot's bytes all cleared in the battery copy (its magic,
;             checksum, best laps and everything else): it reads as empty from
;             now on — except in a DEBUG session, or with US_SLOT past the
;             battery's slots, when nothing is written (the menu refuses the
;             erase first, and never shows DRIVERS in a DEBUG session). US_SAV is not touched, nor are
;             the course records (they belong to the cartridge, not a career).
;   clobbers: A, X, Y, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgsv_erase:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_erase"
    sep #$20
    .a8
    lda f:US_CODE_LONG
    bne @out8                           ; DEBUG: the battery is not written
    lda f:US_SLOT_LONG                  ; ...nor is a slot past the battery's
    cmp #FGT_SLOTS                      ; (FGT_SLOT_DEBUG)
    rep #$20                            ; (keeps C)
    .a16
    bcs @out
    jsr fgsv_base
    ldy #(SV_SIZE / 2)
    lda #0
:   sta f:ES_S_FGT_SAVE_RAM_LONG, x
    inx
    inx
    dey
    bne :-
    jsl fgsv_rv_erase_far               ; (revisits) and its revisit bests
@out:
    .a16
    .i16
    rts
@out8:
    .a8
    .i16
    rep #$20
    .a16
    rts

; --- fgsv_new: a new career ---------------------------------------------------
; CONTRACT fgsv_new
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the block reset: the starting credits, an empty garage, only
;             the first event open, the initials AAA, the options as shipped
;             but for the speed's unit, which follows the console's region
;             line: mph on an NTSC console (US, Japan: the hardware cannot
;             tell them apart), km/h on a PAL one (docs/fgt/design.md §3),
;             no best lap anywhere (SV_PB all 0, US_RVPB all 0).
;             NOT saved: the caller saves once the player has put a name to it
;   clobbers: A, X, N, Z, C
;   assumes:  region_init has run (MAIN's boot block)
;   tail:     rts
fgsv_new:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_new"
    lda #0
    ldx #(SV_SIZE - 2)
:   sta f:US_SAV_LONG, x
    dex
    dex
    bpl :-
    ldx #(RV_SIZE - 2)                  ; (revisits) no revisit best lap either
:   sta f:US_RVPB_LONG, x
    dex
    dex
    bpl :-
    lda a:fgt_start_credits + 0
    sta f:US_SAV_LONG + SV_CREDITS
    lda a:fgt_start_credits + 2
    sta f:US_SAV_LONG + SV_CREDITS + 2
    sep #$20
    .a8
    lda #'A'
    sta f:US_SAV_LONG + SV_NAME + 0
    sta f:US_SAV_LONG + SV_NAME + 1
    sta f:US_SAV_LONG + SV_NAME + 2
    lda z:ES_RGN_PAL                    ; (the region feature: 0 NTSC, 1 PAL)
    bne :+
    lda #OPT_MPH                        ; NTSC: mph (and lb)
    sta f:US_SAV_LONG + SV_OPT
:   .a8
    .i16
    lda #255
    sta f:US_SAV_LONG + SV_CAR
    ldx #0
:   sta f:US_SAV_LONG + SV_CARS + SVC_MODEL, x
    .repeat SVC_REC
        inx
    .endrepeat
    cpx #(FGT_GARAGE * SVC_REC)
    bcc :-
    rep #$20
    .a16
    rts

; =============================================================================
; Lap times and course records (docs/fgt/design.md §3 "Lap times and records")
; =============================================================================
; Cold code — the power-on, a save, the RESULTS page — so it is in the far
; code bank (FARCODE, $FE: design.md §3 "Two code banks"), entered with jsl
; and ending in rtl, DB 0: every work-RAM, battery and ROM-table access below
; is long (f:).
.pushseg
.segment "FARCODE"
    FGT_REC_SEED_DATA                   ; fgt_rec_seed (GENERATED, tools/fgt/rec_seeds.py)

; fgsv_rsum: A = the checksum of the course records at US_REC: the magic word
; plus every word from CR_TAB on. In/out A16 I16. Clobbers X.
fgsv_rsum:
    .a16
    .i16
    lda #FGSV_RMAGIC
    ldx #CR_TAB
:   clc
    adc f:US_REC_LONG, x
    inx
    inx
    cpx #CR_SIZE
    bcc :-
    rts

; --- fgsv_rec_boot_far: the course records, at power-on ----------------------
; CONTRACT fgsv_rec_boot_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the battery's course-record block (fgt_rec_ram)
;   out:      US_REC holds it if its magic and checksum both hold; if not (a
;             new battery, or one written by an earlier format) US_REC is
;             the seeds (fgt_rec_seed), stamped, and US_REC_DIRTY is set so
;             the next save writes them. Nothing is written to the battery
;             here (a DEBUG session may follow, and it writes nothing)
;   clobbers: A, X, N, Z, C
;   assumes:  called with jsl, once, from MAIN
;   tail:     rtl
fgsv_rec_boot_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_rec_boot_far"
    ldx #0
:   lda f:ES_S_FGT_REC_RAM_LONG, x
    sta f:US_REC_LONG, x
    inx
    inx
    cpx #CR_SIZE
    bcc :-
    sep #$20
    .a8
    lda #0
    sta f:US_REC_DIRTY_LONG
    rep #$20
    .a16
    lda f:US_REC_LONG + CR_MAGIC
    cmp #FGSV_RMAGIC
    bne @seed
    jsr fgsv_rsum
    cmp f:US_REC_LONG + CR_SUM
    beq @out
@seed:
    .a16
    .i16
    ldx #0
:   lda f:fgt_rec_seed, x
    sta f:US_REC_LONG + CR_TAB, x
    inx
    inx
    cpx #(FGT_N_TRACKS * CR_REC)
    bcc :-
    lda #FGSV_RMAGIC
    sta f:US_REC_LONG + CR_MAGIC
    jsr fgsv_rsum
    sta f:US_REC_LONG + CR_SUM
    sep #$20
    .a8
    lda #1
    sta f:US_REC_DIRTY_LONG
    rep #$20
    .a16
@out:
    .a16
    .i16
    rtl

; --- fgsv_rec_save_far: the course records -> their battery block ------------
; CONTRACT fgsv_rec_save_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_REC, US_REC_DIRTY
;   out:      if US_REC_DIRTY: the block stamped (magic, checksum), copied to
;             the battery, and US_REC_DIRTY cleared; else nothing
;   clobbers: A, X, N, Z, C
;   assumes:  called with jsl from fgsv_save, past its DEBUG gate (a DEBUG
;             session never reaches here)
;   tail:     rtl
fgsv_rec_save_far:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_REC_DIRTY_LONG
    rep #$20                            ; (keeps Z: the flag is one byte)
    .a16
    beq @out
    lda #FGSV_RMAGIC
    sta f:US_REC_LONG + CR_MAGIC
    jsr fgsv_rsum
    sta f:US_REC_LONG + CR_SUM
    ldx #0
:   lda f:US_REC_LONG, x
    sta f:ES_S_FGT_REC_RAM_LONG, x
    inx
    inx
    cpx #CR_SIZE
    bcc :-
    sep #$20
    .a8
    lda #0
    sta f:US_REC_DIRTY_LONG
    rep #$20
    .a16
@out:
    .a16
    .i16
    rtl

; =============================================================================
; (revisits) a career's revisit best laps: their own battery block
; =============================================================================
; fgsv_rv_base: X = the current slot's offset in fgt_rvpb_ram (slot *
; RV_SIZE; a slot out of range reads as 0, as fgsv_base). In/out A16 I16.
.assert RV_SIZE = 16, error, "fgt_save: fgsv_rv_base multiplies the slot by 16"
fgsv_rv_base:
    .a16
    .i16
    lda f:US_SLOT_LONG
    and #255
    cmp #FGT_SLOTS
    bcc :+
    lda #0
:   .a16
    .i16
    .repeat 4
        asl
    .endrepeat
    tax
    rts

; fgsv_rv_sum: A = the checksum of US_RVPB: its magic word plus every word
; from RV_PB on. In/out A16 I16. Clobbers X.
fgsv_rv_sum:
    .a16
    .i16
    lda #FGSV_PMAGIC
    ldx #RV_PB
:   clc
    adc f:US_RVPB_LONG, x
    inx
    inx
    cpx #RV_SIZE
    bcc :-
    rts

; --- fgsv_rv_read_far: the slot's revisit bests -> US_RVPB -------------------
; CONTRACT fgsv_rv_read_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT; the battery's fgt_rvpb_ram
;   out:      US_RVPB holds the slot's block if its magic and checksum hold;
;             otherwise (a career saved before the revisits, or an erased
;             slot) every revisit best is 0, "no lap yet". Nothing written to
;             the battery
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsl from fgsv_read, once the career itself held
;   tail:     rtl
fgsv_rv_read_far:
    .a16
    .i16
    jsr fgsv_rv_base
    ldy #0
:   lda f:ES_S_FGT_RVPB_RAM_LONG, x
    phx
    tyx
    sta f:US_RVPB_LONG, x
    plx
    inx
    inx
    iny
    iny
    cpy #RV_SIZE
    bcc :-
    lda f:US_RVPB_LONG + RV_MAGIC
    cmp #FGSV_PMAGIC
    bne @none
    jsr fgsv_rv_sum
    cmp f:US_RVPB_LONG + RV_SUM
    beq @out
@none:
    .a16
    .i16
    lda #0
    ldx #(RV_SIZE - 2)
:   sta f:US_RVPB_LONG, x
    dex
    dex
    bpl :-
@out:
    .a16
    .i16
    rtl

; --- fgsv_rv_save_far: US_RVPB -> the slot's block ---------------------------
; CONTRACT fgsv_rv_save_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT (one of the battery's), US_RVPB
;   out:      the block stamped (magic, checksum) and copied to the slot's
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsl from fgsv_save, past its DEBUG and slot gates
;   tail:     rtl
fgsv_rv_save_far:
    .a16
    .i16
    lda #FGSV_PMAGIC
    sta f:US_RVPB_LONG + RV_MAGIC
    jsr fgsv_rv_sum
    sta f:US_RVPB_LONG + RV_SUM
    jsr fgsv_rv_base
    ldy #0
:   phx
    tyx
    lda f:US_RVPB_LONG, x
    plx
    sta f:ES_S_FGT_RVPB_RAM_LONG, x
    inx
    inx
    iny
    iny
    cpy #RV_SIZE
    bcc :-
    rtl

; --- fgsv_rv_erase_far: the slot's block cleared -------------------------------
; CONTRACT fgsv_rv_erase_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SLOT (one of the battery's)
;   out:      the slot's block all zero in the battery (it fails its magic)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsl from fgsv_erase, past its DEBUG and slot gates
;   tail:     rtl
fgsv_rv_erase_far:
    .a16
    .i16
    jsr fgsv_rv_base
    ldy #(RV_SIZE / 2)
    lda #0
:   sta f:ES_S_FGT_RVPB_RAM_LONG, x
    inx
    inx
    dey
    bne :-
    rtl

; --- fgsv_pb_x: X = the work-RAM address of the race layout's best-lap word --
; A first visit's (US_TRACK 0..5) is the career block's SV_PB word; a
; revisit's (6..11) the RV block's. Read and written as `f:FGSV_WRAM, x`.
; CONTRACT fgsv_pb_x
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_TRACK (the layout raced, 0..FGT_N_TRACKS-1)
;   out:      X = the work-RAM address of its best-lap word
;   clobbers: A, X, N, Z, C
;   assumes:  called with jsr from FARCODE (fgsv_laps_far, menu.asm
;             res_board_far): it is a far routine
;   tail:     rts
fgsv_pb_x:
    .a16
    .i16
    lda f:US_TRACK_LONG
    and #255
    cmp #FGT_N_CIRCUITS
    bcs @rv
    asl
    clc
    adc #(US_SAV + SV_PB)
    tax
    rts
@rv:
    .a16
    .i16
    sbc #FGT_N_CIRCUITS                 ; (carry set: the compare)
    asl
    clc
    adc #(US_RVPB + RV_PB)
    tax
    rts

; --- fgsv_best: the race's quickest lap -----------------------------------------
; CONTRACT fgsv_best
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_LAPT / US_LAPN (1 or more laps stored)
;   out:      A = the quickest stored lap (race ticks), Y = its lap index * 2
;             (the first of them, should two be equal)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsr from FARCODE (fgsv_laps_far, menu.asm
;             res_board_far): it is a far routine
;   tail:     rts
fgsv_best:
    .a16
    .i16
    lda f:US_LAPN_LONG
    and #255
    asl
    tax                                 ; past the last lap stored
    lda #$FFFF
    ldy #0
@lap:
    .a16
    .i16
    dex
    dex
    bmi @done
    cmp f:US_LAPT_LONG, x
    bcc @lap                            ; (an equal, earlier lap wins: it is
    lda f:US_LAPT_LONG, x               ;  reached later, going down)
    txy
    bra @lap
@done:
    .a16
    .i16
    rts

; --- fgsv_laps_far: the race's best lap against the career's and the course's
; WIDTH-RISK: entry/exit A16/I16; balanced A8 windows for the byte fields
; (US_RES_REC, US_CODE, the initials). The best lap rides on the stack across
; them (a word pushed and pulled in A16, one more pushed and pulled round the
; record's offset: every push and pull is A16, two bytes each).
; CONTRACT fgsv_laps_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_LAPT / US_LAPN (the race's splits), US_TRACK, US_SAV (the
;             career: SV_PB, SV_NAME), US_REC, US_CODE
;   out:      US_RES_REC = RES_NEW_PB if the race's best lap beats the career's
;             best on this circuit (or it had none), + RES_NEW_CR if it beats
;             the course record. A new best lap is written to the career's
;             block (SV_PB, or a revisit's in US_RVPB: saved with it — so in a DEBUG session it lives only
;             in that session's career, as everything else does). A new course
;             record is written to US_REC with the career's initials and
;             marked dirty — except in a DEBUG session, when the records are
;             only compared against, never changed (they are the cartridge's)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsl from the RESULTS page's res_apply, once a race,
;             before its fgsv_save
;   tail:     rtl
fgsv_laps_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_laps_far"
    sep #$20
    .a8
    lda #0
    sta f:US_RES_REC_LONG
    lda f:US_LAPN_LONG
    rep #$20                            ; (keeps Z)
    .a16
    bne :+
    rtl                                 ; no lap stored: nothing to compare
:   .a16
    .i16
    jsr fgsv_best
    pha                                 ; the best lap (a word on the stack)
    ; ---- the career's best lap on this layout (fgsv_pb_x: the career
    ; block's for a first visit, the RV block's for a revisit) --------------
    jsr fgsv_pb_x
    lda f:FGSV_WRAM, x
    beq :+                              ; none yet: this one is
    lda 1, s
    cmp f:FGSV_WRAM, x
    bcs @course                         ; not quicker
:   .a16
    .i16
    lda 1, s
    sta f:FGSV_WRAM, x
    sep #$20
    .a8
    lda #RES_NEW_PB
    sta f:US_RES_REC_LONG
    rep #$20
    .a16
@course:
    .a16
    .i16
    ; ---- the course record: layout * 6 = (layout * 2) * 3 ---------------------
    lda f:US_TRACK_LONG
    and #255
    asl
    pha                                 ; layout * 2 (the best lap at 3, s)
    asl
    clc
    adc 1, s
    tax                                 ; this layout's record, from CR_TAB
    pla                                 ; (the best lap back at 1, s)
    lda 1, s
    cmp f:US_REC_LONG + CR_TAB + CRR_TIME, x
    bcs @done                           ; not quicker
    sep #$20
    .a8
    lda f:US_RES_REC_LONG
    ora #RES_NEW_CR
    sta f:US_RES_REC_LONG
    lda f:US_CODE_LONG
    rep #$20                            ; (keeps Z: US_CODE is one byte)
    .a16
    bne @done                           ; DEBUG: compared, never changed
    lda 1, s
    sta f:US_REC_LONG + CR_TAB + CRR_TIME, x
    sep #$20
    .a8
    lda f:US_SAV_LONG + SV_NAME + 0
    sta f:US_REC_LONG + CR_TAB + CRR_NAME + 0, x
    lda f:US_SAV_LONG + SV_NAME + 1
    sta f:US_REC_LONG + CR_TAB + CRR_NAME + 1, x
    lda f:US_SAV_LONG + SV_NAME + 2
    sta f:US_REC_LONG + CR_TAB + CRR_NAME + 2, x
    lda #1
    sta f:US_REC_DIRTY_LONG
    rep #$20
    .a16
@done:
    .a16
    .i16
    pla
    rtl
.popseg
