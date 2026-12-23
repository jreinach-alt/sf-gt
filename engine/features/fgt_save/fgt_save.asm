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
.assert SV_PB >= SV_LAST + 1 && SV_PB + FGT_N_FIRST * 2 <= SV_SIZE, error, "fgt_save: the best laps are not inside the block"
.assert ES_S_FGT_REC_RAM_SIZE = CR_SIZE, error, "fgt_save: the int20..int25 course-record block is not its old size"
.assert US_REC_SIZE = LR_SIZE && ES_S_FGT_LREC_RAM_SIZE = LR_SIZE, error, "fgt_save: the per-level course records, their RAM and their battery claim are not one size"
.assert ES_S_FGT_RVPB_RAM = ES_S_FGT_REC_RAM + CR_SIZE && ES_S_FGT_LREC_RAM = ES_S_FGT_RVPB_RAM + ES_S_FGT_RVPB_RAM_SIZE, error, "fgt_save: the per-level records are not after every older block: an int25 battery's blocks would move"
.assert FGT_REC_LEVELS = FGT_LV_N && LR_LEVEL = 72, error, "fgt_save: the seeds are not a table a level, or fgsv_lv72 multiplies by the wrong size"
.assert US_RECM_SIZE = RM_END + 2 && US_RECM + US_RECM_SIZE <= (1 << 13), error, "fgt_save: the migration scratch is not RM_*'s size, or left the low-RAM mirror (absolute addressing)"
.assert FGT_LREC_VERSION < 256, error, "fgt_save: the per-level block's version is its magic word's high byte"
.assert US_LAPT_SIZE = FGT_MAX_LAPS * 2 && FGT_REC_MAX_LAPS <= FGT_MAX_LAPS, error, "fgt_save: an event has more laps than US_LAPT holds"
.assert FGT_REC_SEEDS = FGT_N_TRACKS, error, "fgt_save: the seeds are not one a track layout"
; The magic word is 'F' and the format's version (SV_VER): a slot written by
; any other format fails it and reads as empty — no migration, no partial
; read. FGT_SAVE_VERSION is bumped whenever the layout or meaning changes.
.assert SV_VER = SV_MAGIC + 1 && FGT_SAVE_VERSION <> 'G' && FGT_SAVE_VERSION < 256, error, "fgt_save: the version is the magic word's high byte, and not the first format's 'G'"
FGSV_MAGIC = 'F' | (FGT_SAVE_VERSION << 8)
FGSV_RMAGIC = 'R' | (FGT_SAVE_VERSION << 8)   ; the int20..int25 course records' (same version)
FGSV_LMAGIC = 'L' | (FGT_LREC_VERSION << 8)   ; (int26) the per-level course records' (their own)
; (new tracks) a career's revisit bests': the low byte was 'P' until the new
; circuits; it is FGT_RV_NEW | the mask of the layouts 6..10 whose best the
; block has been CLEARED for (they were another track's — fgsv_rv_read_far)
FGSV_PMAGIC0 = 'P' | (FGT_SAVE_VERSION << 8)
FGSV_PMAGIC = (FGT_RV_NEW | FGT_NEW_MASK) | (FGT_SAVE_VERSION << 8)
.assert (FGT_RV_NEW & $E0) = FGT_RV_NEW && FGT_RV_NEW <> ('P' & $E0) && (FGT_LREC_NEW & $E0) = FGT_LREC_NEW && FGT_LREC_V1 < 32, error, "fgt_save: an old block's version cannot be told from a new one's"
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
    FGT_REC_SEED_DATA                   ; fgt_rec_seed, fgt_rec_past (GENERATED, tools/fgt/rec_seeds.py)

; fgsv_lsum: A = the checksum of the course records at US_REC: the magic word
; plus every word from LR_TAB on. In/out A16 I16. Clobbers X.
fgsv_lsum:
    .a16
    .i16
    lda #FGSV_LMAGIC
; fgsv_lsum_a: the same, seeded with the magic word in A (an older block's own)
fgsv_lsum_a:
    .a16
    .i16
    ldx #LR_TAB
:   clc
    adc f:US_REC_LONG, x
    inx
    inx
    cpx #LR_SIZE
    bcc :-
    rts

; fgsv_lv72: A = A * LR_LEVEL (72): a level's table's offset from LR_TAB.
; In/out A16 I16. Clobbers Y.
; WIDTH-RISK: the pha / ply pair is A16 / I16 (two bytes each).
fgsv_lv72:
    .a16
    .i16
    .repeat 3
        asl
    .endrepeat
    pha                                 ; level * 8
    .repeat 3
        asl
    .endrepeat                          ; level * 64
    clc
    adc 1, s                            ; level * 72
    ply
    rts

; --- fgsv_race_lv: A = the race's level, for its course records -------------
; US_LEVEL (set at the race's arm: the race's level from the grid to
; RESULTS), held under FGT_LV_N (a value past it reads as NORMAL).
; CONTRACT fgsv_race_lv
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_LEVEL
;   out:      A = the level, 0..FGT_LV_N-1
;   clobbers: A, N, Z, C
;   assumes:  called with jsr from FARCODE (fgsv_cr_x, menu.asm res_board_far)
;   tail:     rts
fgsv_race_lv:
    .a16
    .i16
    lda f:US_LEVEL_LONG
    and #255
    cmp #FGT_LV_N
    bcc :+
    lda #FGT_LV_NORMAL
:   .a16
    .i16
    rts

; --- fgsv_cr_x: X = the race's course record, from LR_TAB ---------------------
; The race's level's table (US_LEVEL: set at the race's arm, the race's level
; from the grid to RESULTS; held under FGT_LV_N, a value past it read as
; NORMAL), the race's layout's record in it (US_TRACK).
; WIDTH-RISK: the pha / ply pairs are A16 / I16 (two bytes each).
; CONTRACT fgsv_cr_x
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_LEVEL, US_TRACK
;   out:      X = LR_LEVEL * level + CR_REC * layout
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsr from FARCODE (fgsv_laps_far, menu.asm
;             res_board_far): it is a far routine
;   tail:     rts
fgsv_cr_x:
    .a16
    .i16
    jsr fgsv_race_lv
    jsr fgsv_lv72
    pha                                 ; the level's table
    lda f:US_TRACK_LONG
    and #255
    asl
    pha                                 ; layout * 2
    asl
    clc
    adc 1, s                            ; layout * 6
    ply
    clc
    adc 1, s
    ply
    tax
    rts

; --- fgsv_rec_boot_far: the course records, at power-on ----------------------
; CONTRACT fgsv_rec_boot_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the battery's per-level course-record block (fgt_lrec_ram); if
;             it fails, the int20..int25 single table (fgt_rec_ram) and the
;             careers (fgt_save_ram), read only
;   out:      US_REC holds the per-level block if its magic and checksum both
;             hold. (new tracks) If it is an OLDER per-level block (an
;             earlier version, its own magic and checksum holding) the
;             records of the layouts that have become new circuits since it
;             was written take this build's seeds, at every level, and every
;             other record is kept (fgsv_rec_renew). If neither (a new
;             battery, or one from before int26) US_REC
;             is every level's seeds (fgt_rec_seed) with the old single
;             table's player records moved in (fgsv_rec_migrate: not the new
;             circuits' layouts). Either way it is stamped
;             and US_REC_DIRTY is set so the next save writes it. Nothing is
;             written to the battery here (a DEBUG session may follow, and it
;             writes nothing); the old table and the careers are only read
;   clobbers: A, X, Y, N, Z, C, US_RECM
;   assumes:  called with jsl, once, from MAIN
;   tail:     rtl
fgsv_rec_boot_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgsv_rec_boot_far"
    ldx #0
:   lda f:ES_S_FGT_LREC_RAM_LONG, x
    sta f:US_REC_LONG, x
    inx
    inx
    cpx #LR_SIZE
    bcc :-
    sep #$20
    .a8
    lda #0
    sta f:US_REC_DIRTY_LONG
    rep #$20
    .a16
    lda f:US_REC_LONG + LR_MAGIC
    cmp #FGSV_LMAGIC
    bne @older
    jsr fgsv_lsum
    cmp f:US_REC_LONG + LR_SUM
    beq @out
    bra @seed
@older:
    .a16
    .i16
    jsr fgsv_rec_older                  ; (new tracks) an earlier version's block?
    bcs @seed
    jsr fgsv_rec_renew                  ; ...the new circuits' layouts reseeded
    bra @stamp
@seed:
    .a16
    .i16
    ldx #0
:   lda f:fgt_rec_seed, x
    sta f:US_REC_LONG + LR_TAB, x
    inx
    inx
    cpx #(FGT_LV_N * LR_LEVEL)
    bcc :-
    jsr fgsv_rec_migrate                ; (int26) a player's records from the old table
@stamp:
    .a16
    .i16
    lda #FGSV_LMAGIC
    sta f:US_REC_LONG + LR_MAGIC
    jsr fgsv_lsum
    sta f:US_REC_LONG + LR_SUM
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

; (new tracks) a layout's bit in the mask of the layouts 6..10 (0: not one of
; them), a byte a layout (and one more: the table is read a word at a time)
.assert FGT_N_TRACKS = 12, error, "fgt_save: fgsv_newbit is twelve layouts"
fgsv_newbit:
    .byte 0, 0, 0, 0, 0, 0, 1, 2, 4, 8, 16, 0, 0

; --- fgsv_rec_older: is US_REC a per-level block of an EARLIER version? -------
; (new tracks) FGT_LREC_V1 (int26..int29: reseeded for none of the new
; circuits) or FGT_LREC_NEW | a mask (a build with fewer of them wired), with
; the checksum its own magic word seeds.
; CONTRACT fgsv_rec_older
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_REC (the battery's block, as read)
;   out:      carry CLEAR: it is one, and US_RECM + RM_LV = the mask of the
;             layouts 6..10 that are new circuits now and were not when it
;             was written; carry SET: it is not (noise, or another format)
;   clobbers: A, X, N, Z, C, US_RECM + RM_LV
;   assumes:  called with jsr from fgsv_rec_boot_far (FARCODE)
;   tail:     rts
fgsv_rec_older:
    .a16
    .i16
    lda f:US_REC_LONG + LR_MAGIC
    and #255
    cmp #'L'
    bne @no
    lda f:US_REC_LONG + LR_MAGIC
    xba
    and #255                            ; its version
    cmp #FGT_LREC_V1
    bne :+
    lda #0                              ; (reseeded for none)
    bra @mask
:   .a16
    .i16
    tax
    and #$E0
    cmp #FGT_LREC_NEW
    bne @no
    txa
    and #$1F
@mask:
    .a16
    .i16
    eor #$1F
    and #FGT_NEW_MASK
    sta a:US_RECM + RM_LV
    lda f:US_REC_LONG + LR_MAGIC
    jsr fgsv_lsum_a
    cmp f:US_REC_LONG + LR_SUM
    bne @no
    clc
    rts
@no:
    .a16
    .i16
    sec
    rts

; --- fgsv_rec_renew: the new circuits' layouts take this build's seeds --------
; (new tracks) Every level's record of each layout in the mask US_RECM +
; RM_LV (bit 0 = layout 6): the record there is another track's — the revisit
; that layout was — whoever holds it. Every other record is left as it is.
; CONTRACT fgsv_rec_renew
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_REC's tables; US_RECM + RM_LV = the layouts' mask
;   out:      those layouts' records, at every level, are fgt_rec_seed's
;   clobbers: A, X, N, Z, C, US_RECM + RM_O, RM_TH
;   assumes:  called with jsr from fgsv_rec_boot_far (FARCODE)
;   tail:     rts
fgsv_rec_renew:
    .a16
    .i16
    stz a:US_RECM + RM_O
    stz a:US_RECM + RM_TH               ; (here: the layout itself)
@rec:
    .a16
    .i16
    ldx a:US_RECM + RM_TH
    lda f:fgsv_newbit, x
    and a:US_RECM + RM_LV               ; (the mask is five bits: the word's
    beq @next                           ;  high byte, the next entry, is gone)
    ldx a:US_RECM + RM_O
    lda f:fgt_rec_seed + 0, x
    sta f:US_REC_LONG + LR_TAB + 0, x
    lda f:fgt_rec_seed + 2, x
    sta f:US_REC_LONG + LR_TAB + 2, x
    lda f:fgt_rec_seed + 4, x
    sta f:US_REC_LONG + LR_TAB + 4, x
@next:
    .a16
    .i16
    lda a:US_RECM + RM_TH
    inc a
    cmp #FGT_N_TRACKS
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:US_RECM + RM_TH
    lda a:US_RECM + RM_O
    clc
    adc #CR_REC
    sta a:US_RECM + RM_O
    cmp #(FGT_LV_N * LR_LEVEL)
    bcc @rec
    rts

; --- fgsv_rec_migrate: the int20..int25 single table into the level tables ---
; (int26) The old block held one record a layout for every level. A record in
; it that is one of the seeds a build shipped (fgt_rec_past: exact time and
; initials, on its layout) was never a player's and is left behind: the new
; seeds stand. Any other is a player's: it goes to the table of the level of
; the career whose initials hold it (fgsv_rm_level), if it is quicker than
; that level's seed (else a rival there is faster: dropped). (new tracks) A
; layout that is a new circuit now is skipped: its old record, a seed or a
; player's, is the revisit's that layout was.
; CONTRACT fgsv_rec_migrate
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       fgt_rec_ram, fgt_save_ram (read only); US_REC = the seeds
;   out:      US_REC's tables with the old player records moved in
;   clobbers: A, X, Y, N, Z, C, US_RECM
;   assumes:  called with jsr from fgsv_rec_boot_far (FARCODE)
;   tail:     rts
fgsv_rec_migrate:
    .a16
    .i16
    lda f:ES_S_FGT_REC_RAM_LONG + CR_MAGIC
    cmp #FGSV_RMAGIC
    beq :+
    rts                                 ; (no old table)
:   .a16
    .i16
    lda #FGSV_RMAGIC                    ; ...and its checksum (int20's rule)
    ldx #CR_TAB
:   clc
    adc f:ES_S_FGT_REC_RAM_LONG, x
    inx
    inx
    cpx #CR_SIZE
    bcc :-
    cmp f:ES_S_FGT_REC_RAM_LONG + CR_SUM
    beq :+
    rts
:   .a16
    .i16
    lda #0
    sta a:US_RECM + RM_O
    sta a:US_RECM + RM_TH
@rec:
    .a16
    .i16
    lda a:US_RECM + RM_TH
    xba
    and #255                            ; the layout
    tax
    lda f:fgsv_newbit, x
    and #FGT_NEW_MASK
    beq :+
    jmp @next                           ; (new tracks) a new circuit's layout
:   .a16
    .i16
    ldx a:US_RECM + RM_O
    lda f:ES_S_FGT_REC_RAM_LONG + CR_TAB + CRR_TIME, x
    beq @next                           ; (0 ticks: not a lap)
    sta a:US_RECM + RM_W0
    lda f:ES_S_FGT_REC_RAM_LONG + CR_TAB + CRR_NAME, x
    sta a:US_RECM + RM_W1
    lda f:ES_S_FGT_REC_RAM_LONG + CR_TAB + CRR_NAME + 2, x
    and #255
    ora a:US_RECM + RM_TH
    sta a:US_RECM + RM_W2
    jsr fgsv_rm_past
    bcs @next                           ; a shipped seed: the new seed stands
    jsr fgsv_rm_level                   ; A: the level of the career holding it
    jsr fgsv_lv72
    clc
    adc a:US_RECM + RM_O
    tax
    lda a:US_RECM + RM_W0
    cmp f:US_REC_LONG + LR_TAB + CRR_TIME, x
    bcs @next                           ; not quicker: a rival there is faster
    sta f:US_REC_LONG + LR_TAB + CRR_TIME, x
    lda a:US_RECM + RM_W1
    sta f:US_REC_LONG + LR_TAB + CRR_NAME, x
    lda a:US_RECM + RM_W2
    and #255                            ; (initial 2, and the record's zero byte)
    sta f:US_REC_LONG + LR_TAB + CRR_NAME + 2, x
@next:
    .a16
    .i16
    lda a:US_RECM + RM_TH
    clc
    adc #$0100
    sta a:US_RECM + RM_TH
    lda a:US_RECM + RM_O
    clc
    adc #CR_REC
    sta a:US_RECM + RM_O
    cmp #(FGT_N_TRACKS * CR_REC)
    bcc @rec
@out:
    .a16
    .i16
    rts

; fgsv_rm_past: carry SET if the old record in US_RECM (RM_W0..RM_W2: its
; time, initials and layout) is one of the seeds a build shipped
; (fgt_rec_past), CLEAR if not. In/out A16 I16. Clobbers A, X.
fgsv_rm_past:
    .a16
    .i16
    ldx #0
@past:
    .a16
    .i16
    cpx #(FGT_REC_PAST_N * CR_REC)
    bcs @no
    lda f:fgt_rec_past + 0, x
    cmp a:US_RECM + RM_W0
    bne @pnext
    lda f:fgt_rec_past + 2, x
    cmp a:US_RECM + RM_W1
    bne @pnext
    lda f:fgt_rec_past + 4, x
    cmp a:US_RECM + RM_W2
    beq @yes                            ; (equal: carry set)
@pnext:
    .a16
    .i16
    txa
    clc
    adc #CR_REC
    tax
    bra @past
@no:
    .a16
    .i16
    clc
    rts
@yes:
    .a16
    .i16
    sec
    rts

; fgsv_rm_level: A = the level an old record's holder (RM_W1, RM_W2's low
; byte: its initials) races at: the level of the battery's career with those
; initials — each slot that passes its magic and checksum (fgsv_sum's rule,
; on the battery's copy), its level as fgt_level_far reads it (SV_LEVEL held
; to its top open level, max(HARD, SV_CHAMP) up to MAX 9X; 0 with OPT_HARD:
; an old HARD career). No career with those initials, or several at
; different levels: NORMAL. In/out A16 I16. Clobbers A, X, Y, RM_LV, RM_END.
; WIDTH-RISK: the one phx / plx pair is I16 (two bytes).
fgsv_rm_level:
    .a16
    .i16
    lda #$FFFF
    sta a:US_RECM + RM_LV               ; (no career yet)
    ldx #0                              ; slot * SV_SIZE
@slot:
    .a16
    .i16
    lda f:ES_S_FGT_SAVE_RAM_LONG + SV_MAGIC, x
    cmp #FGSV_MAGIC
    bne @snext
    txa
    clc
    adc #SV_SIZE
    sta a:US_RECM + RM_END
    phx
    txa
    clc
    adc #SV_CREDITS
    tax
    lda #FGSV_MAGIC
:   clc
    adc f:ES_S_FGT_SAVE_RAM_LONG, x
    inx
    inx
    cpx a:US_RECM + RM_END
    bcc :-
    plx
    cmp f:ES_S_FGT_SAVE_RAM_LONG + SV_SUM, x
    bne @snext                          ; (an empty slot)
    lda f:ES_S_FGT_SAVE_RAM_LONG + SV_NAME, x
    cmp a:US_RECM + RM_W1
    bne @snext
    lda f:ES_S_FGT_SAVE_RAM_LONG + SV_NAME + 2, x
    eor a:US_RECM + RM_W2
    and #255
    bne @snext                          ; not these initials
    jsr fgsv_rm_lvof                    ; A: this career's level
    ldy a:US_RECM + RM_LV
    cpy #$FFFF
    beq @take                           ; the first career with these initials
    cmp a:US_RECM + RM_LV
    beq @snext                          ; another at the same level
    lda #FGT_LV_NORMAL                  ; careers at different levels: NORMAL
@take:
    .a16
    .i16
    sta a:US_RECM + RM_LV
@snext:
    .a16
    .i16
    txa
    clc
    adc #SV_SIZE
    tax
    cpx #(FGT_SLOTS * SV_SIZE)
    bcc @slot
    lda a:US_RECM + RM_LV
    cmp #FGT_LV_N
    bcc :+
    lda #FGT_LV_NORMAL                  ; no career has these initials
:   .a16
    .i16
    rts

; fgsv_rm_lvof: A = the level of the battery's career at X (slot * SV_SIZE),
; fgt_level_far's rule at power-on (no DEBUG session yet). In/out A16 I16.
; Clobbers A, RM_END.
fgsv_rm_lvof:
    .a16
    .i16
    lda f:ES_S_FGT_SAVE_RAM_LONG + SV_LEVEL, x
    and #255
    bne @byte
    lda f:ES_S_FGT_SAVE_RAM_LONG + SV_OPT, x
    and #OPT_HARD
    beq @out                            ; (A = 0: NORMAL)
    lda #FGT_LV_HARD
    rts
@byte:
    .a16
    .i16
    sta a:US_RECM + RM_END              ; the level byte
    ; (SV_CHAMP is the block's last byte: read the word ending at it)
    lda f:ES_S_FGT_SAVE_RAM_LONG + SV_CHAMP - 1, x
    xba
    and #255
    cmp #FGT_LV_HARD
    bcs :+
    lda #FGT_LV_HARD                    ; the top open level: max(HARD, SV_CHAMP)...
:   .a16
    .i16
    cmp #FGT_LV_N
    bcc :+
    lda #(FGT_LV_N - 1)                 ; ...held at MAX 9X
:   .a16
    .i16
    cmp a:US_RECM + RM_END
    bcc @out                            ; the top is under the byte: the top
    lda a:US_RECM + RM_END
@out:
    .a16
    .i16
    rts

; --- fgsv_rec_save_far: the course records -> their battery block ------------
; CONTRACT fgsv_rec_save_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_REC, US_REC_DIRTY
;   out:      if US_REC_DIRTY: the per-level block stamped (magic, checksum),
;             copied to the battery (fgt_lrec_ram), and US_REC_DIRTY cleared;
;             else nothing. The int20..int25 table (fgt_rec_ram) is never
;             written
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
    lda #FGSV_LMAGIC
    sta f:US_REC_LONG + LR_MAGIC
    jsr fgsv_lsum
    sta f:US_REC_LONG + LR_SUM
    ldx #0
:   lda f:US_REC_LONG, x
    sta f:ES_S_FGT_LREC_RAM_LONG, x
    inx
    inx
    cpx #LR_SIZE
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

; fgsv_rv_sum: A = the checksum of US_RVPB: its magic word (the block's own,
; as it stands in US_RVPB: stamped before a save, the battery's at a read)
; plus every word from RV_PB on. In/out A16 I16. Clobbers X.
fgsv_rv_sum:
    .a16
    .i16
    lda f:US_RVPB_LONG + RV_MAGIC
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
;             slot) every revisit best is 0, "no lap yet". (new tracks) A
;             block written before a layout became a new circuit ('P', or
;             FGT_RV_NEW | a mask without its bit) has that layout's best
;             CLEARED — it was the revisit's — and carries this build's
;             magic from here on: once, since the next save stamps it.
;             Layout 11's (word 5) is never touched. Then the career's
;             stale best PLACES go too (fgsv_best_new). Nothing written to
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
    beq @sum
    ; ---- (new tracks) an earlier block of this save format? -------------------
    xba
    and #255
    cmp #FGT_SAVE_VERSION
    bne @none
    lda f:US_RVPB_LONG + RV_MAGIC
    and #255
    cmp #'P'
    bne :+
    lda #0                              ; (cleared for none)
    bra @old
:   .a16
    .i16
    tax
    and #$E0
    cmp #FGT_RV_NEW
    bne @none
    txa
    and #$1F
@old:
    .a16
    .i16
    eor #$1F
    and #FGT_NEW_MASK                   ; the layouts new since it was written
    pha
    jsr fgsv_rv_sum
    cmp f:US_RVPB_LONG + RV_SUM
    beq :+
    pla
    bra @none
:   .a16
    .i16
    pla
    ldx #0
@clr:
    .a16
    .i16
    lsr                                 ; bit b: layout 6 + b, word b
    bcc :+
    pha
    lda #0
    sta f:US_RVPB_LONG + RV_PB, x
    pla
:   .a16
    .i16
    inx
    inx
    cpx #(5 * 2)                        ; (layouts 6..10; word 5 is layout 11's)
    bcc @clr
    lda #FGSV_PMAGIC
    sta f:US_RVPB_LONG + RV_MAGIC
    bra @out
@sum:
    .a16
    .i16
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
    jsr fgsv_best_new                   ; ...and the best places that went with them
    rtl

; --- fgsv_best_new: no best place from the circuits the new ones replaced ----
; SV_BEST is a place an EVENT, and an event on a new circuit's layout (6..10)
; was another track until the new circuits. Its place is certainly that
; track's when the career has no best lap on the layout: a race that banks a
; place has timed a lap, and RESULTS puts both in the career before one save
; (menu.asm res_apply, fgsv_laps_far). That covers a career being migrated now
; (fgsv_rv_read_far has just cleared those laps) and one a build without this
; routine already migrated. A place WITH a lap is kept: it may be the old
; track's still (the better of the two is what is stored), but nothing in the
; save says so.
; WIDTH-RISK: the phx / pla pair is I16 / A16 (two bytes each), every arm
; meeting at @keep in A16; one A8 window, for the byte store.
; CONTRACT fgsv_best_new
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_SAV, a career that held; US_RVPB as migrated
;   out:      SV_BEST is 0 (not yet run) for each event on a new circuit
;             that has no best lap in US_RVPB; every other byte as it was.
;             In work RAM: the next save stamps and writes it
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called with jsr from fgsv_rv_read_far (FARCODE)
;   tail:     rts
fgsv_best_new:
    .a16
    .i16
    ldx #0                              ; the event's record
    ldy #0                              ; the event
@ev:
    .a16
    .i16
    phx
    lda f:::fgt_event_tab, x            ; its layout
    and #255
    tax
    lda f:fgsv_newbit, x
    and #FGT_NEW_MASK
    beq @keep                           ; not a new circuit
    txa
    sec
    sbc #FGT_N_FIRST
    asl
    tax
    lda f:US_RVPB_LONG + RV_PB, x
    bne @keep                           ; a lap there: a place of its own
    tyx
    sep #$20
    .a8
    lda #0
    sta f:US_SAV_LONG + SV_BEST, x
    rep #$20
    .a16
@keep:
    .a16
    .i16
    pla
    clc
    adc #FGT_EVENT_REC
    tax
    iny
    cpy #FGT_N_EVENTS
    bcc @ev
    rts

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
    cmp #FGT_N_FIRST
    bcs @rv
    asl
    clc
    adc #(US_SAV + SV_PB)
    tax
    rts
@rv:
    .a16
    .i16
    sbc #FGT_N_FIRST                    ; (carry set: the compare)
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
;   in:       US_LAPT / US_LAPN (the race's splits), US_TRACK, US_LEVEL,
;             US_SAV (the career: SV_PB, SV_NAME), US_REC, US_CODE
;   out:      US_RES_REC = RES_NEW_PB if the race's best lap beats the career's
;             best on this circuit (or it had none), + RES_NEW_CR if it beats
;             the course record AT THE RACE'S LEVEL (int26: US_LEVEL's table,
;             fgsv_cr_x; an equal lap is not a record). A new best lap is
;             written to the career's
;             block (SV_PB, or a revisit's in US_RVPB: saved with it — so in a DEBUG session it lives only
;             in that session's career, as everything else does). A new course
;             record is written to that level's table in US_REC (no other
;             level's) with the career's initials and marked dirty — except in a DEBUG session, when the records are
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
    ; ---- the course record: (int26) the race's level's table, its layout ------
    jsr fgsv_cr_x                       ; X: the record, from LR_TAB (the best lap at 1, s)
    lda 1, s
    cmp f:US_REC_LONG + LR_TAB + CRR_TIME, x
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
    sta f:US_REC_LONG + LR_TAB + CRR_TIME, x
    sep #$20
    .a8
    lda f:US_SAV_LONG + SV_NAME + 0
    sta f:US_REC_LONG + LR_TAB + CRR_NAME + 0, x
    lda f:US_SAV_LONG + SV_NAME + 1
    sta f:US_REC_LONG + LR_TAB + CRR_NAME + 1, x
    lda f:US_SAV_LONG + SV_NAME + 2
    sta f:US_REC_LONG + LR_TAB + CRR_NAME + 2, x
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
