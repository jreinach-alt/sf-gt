; =============================================================================
; fgt_end.asm — SUPERFORGE GT: the ending
; =============================================================================
; Scene-scoped: included at the end of the menu's scope (scenes/menu.asm), so
; the menu's page machine, its constants and its far helpers (rb_time) are in
; reach. Played once after each GRAND FINAL won in first place: RESULTS'
; CONTINUE goes to page MP_END instead of EVENTS (docs/fgt/design.md §3 "The
; ending"). Four sections on the event backdrop, darkened to night:
;
;   CARD   the championship title card: CHAMPION, the driver's initials, the
;          car, the final race time, the difficulty level's name
;   POD    the player's car on a podium (fgt_show's turntable car, standing on
;          a panel with a gold "1") and fireworks over it
;   ROLL   the credits roll up the right of the screen (BG3 scrolled), the
;          fireworks going on
;   HOLD   the last line held in the middle; then HOME
;
; START or A skips to the next section (the roll and the hold straight to
; HOME). The ending writes nothing to the career: the win, its prize and the
; CHAMPION mark (SV_CHAMP) are saved by RESULTS before the ending is shown
; (res_apply -> fgen_win_far -> fgsv_save), so nothing it does — or a power
; cut in the middle of it — can leave the career half-written.
;
; Everything is in the far code bank (FARCODE, $FE), entered by jsl from the
; menu's hooks; the few bank-$80 routines it needs are behind thunks at the
; end of this file. DB is 0: work RAM below $2000 is read with absolute
; addresses, this bank's own tables with long ones.
;
; THE FIREWORKS. A firework is a shell (one 8x8 sprite) launched from below
; the picture on a lane's speed (end_fx.py fgen_lane_v0), slowing as it
; rises, that bursts into FGEN_P particles: they spread at one of six
; velocity sets, slow (drag every FGEN_DRAG_EVERY frames), fall
; (FGEN_GRAVITY a frame) and fade through five tiles over FGEN_BURST_T
; frames. Twelve slots, each with its own FGEN_P OAM entries; how many fly at
; once, and how often one is launched, is the LEVEL's (fgen_nf / fgen_gap):
;
;   fireworks at once  F(L) = 2 + L, capped at FGEN_SLOTS (12)
;   launch gap         about a firework's life (rise + burst, ~105 frames)
;                      divided by F(L): 53 frames on NORMAL ... 9 on MAX 9X
;
; so NORMAL (L 0) keeps two in the air, HARD three, MAX four and MAX 9X (L
; 10) twelve — every slot, 108 particles. A level past 10 (a longer ladder)
; is capped at the table's last row. Launches are never two in a frame, and
; a launch that finds its F(L) slots busy waits a frame.
;
; THE PER-LINE CAP. The PPU draws at most 32 sprites and 34 eight-pixel
; slivers on a line. Every firework sprite drawn is counted in the two 8-line
; bands its nine lines (OAM's y is the line before the first) can touch; one
; that would take either band past FGEN_BAND_MAX (22) is parked for that
; frame. With the car (two 32x32: 2 sprites, 8 slivers) and the "1" (one 8x8
; a line) a line holds at most 22 + 3 = 25 sprites and 22 + 8 + 1 = 31
; slivers. At MAX 9X this is what keeps a crowded burst height within the
; hardware's limits; the lanes' order (fgen_lane_ord) spreads the bursts so
; it seldom has to.
;
; THE LEVEL. fgen_level is the ONE place the difficulty level is read: 0
; NORMAL, 1 HARD, 2..10 MAX, MAX 2X .. MAX 9X — the difficulty ladder's
; US_LEVEL (fgt_level.asm fgt_level_far: set at the race's arm and again by
; RESULTS' res_apply before fgen_win_far, so it is the level the race was
; run at). US_ENDLV is a test hook: non-zero, the accessor returns
; US_ENDLV - 1 instead (zeroed at power-on, never written by the game).
.pushseg
.segment "FARCODE"

.include "fgt_end_fx.inc"               ; GENERATED (tools/fgt/end_fx.py)

FGEN_SLOTS    = 12                      ; fireworks (OAM: FGEN_P sprites each)
FGEN_OAM      = ES_O_FGT_END_OAM        ; the claim's first sprite: the "1"
FGEN_OAM_FX   = FGEN_OAM + 2            ; ...the fireworks' first
FGEN_BAND_MAX = 22                      ; firework sprites an 8-line band may hold
FGEN_BANDS    = 28
FGEN_LEVELS   = 11                      ; rows of the level tables (0..10)
; TICK: ok — the ending's sections are a presentation's lengths, in frames
FGEN_CARD_T   = 360                     ; the title card, unless skipped
FGEN_POD_T    = 480                     ; the podium before the roll begins
FGEN_HOLD_T   = 180                     ; the last line held, then HOME
; TICK: ok — a burst's look (star to ember), in frames of the menu, not a game rate
FGEN_BURST_T  = 72                      ; a burst's frames, star to ember
; TICK: ok — a spacing of sounds, in frames, not a game rate
FGEN_SND_GAP  = 10                      ; frames between two burst sounds
; TICK: ok — a presentation's delay, in frames
FGEN_FIRST    = 20                      ; frames before the first launch
FGEN_SFX      = SFX::firework           ; a burst (low priority: any race-free voice)
FGEN_NIGHT_R  = 9                       ; the fixed colour subtracted from the
FGEN_NIGHT_G  = 9                       ; backdrop (0..31 a plane): dusk to
FGEN_NIGHT_B  = 4                       ; night, the blue kept
FGEN_ONE_X    = FGSH_X - 4              ; the podium's "1" (8x16), centred under
FGEN_ONE_Y    = 151                     ; the car on the podium panel
FGEN_VOFS_MASK = (1 << 10) - 1          ; BGnVOFS is ten bits
FGEN_PRI      = 2 << 4                  ; OAM priority 2: behind the panels (a
                                        ; priority BG2 tile), in front of the
                                        ; backdrop; the car (3) is in front

; the sections
SEC_CARD = 0
SEC_POD  = 1
SEC_ROLL = 2
SEC_HOLD = 3
SEC_OUT  = 4

; US_ENDARM's bits (forge_gt.inc; global: zeroed at power-on, read by the NMI)
ENDARM_ON   = ::FGT_ENDARM_ON
ENDARM_ROLL = ::FGT_ENDARM_ROLL

; --- the page's state (fgt_end_st) ------------------------------------------
EN_SEC  = ES_FGT_END_ST + 0             ; the section (SEC_*)
; TICK: ok — the section's frame count: a presentation's clock, not a game rate
EN_T    = ES_FGT_END_ST + 2             ; frames in the section
EN_LV   = ES_FGT_END_ST + 4             ; the level (fgen_level at the start)
EN_NF2  = ES_FGT_END_ST + 6             ; fireworks at once, * 2 (a slot index bound)
; TICK: ok — the launch gap and its countdown: a presentation's cadence
EN_GAP  = ES_FGT_END_ST + 8             ; frames between launches
; TICK: ok — (the countdown to the next launch)
EN_LT   = ES_FGT_END_ST + 10            ; frames to the next launch
EN_RND  = ES_FGT_END_ST + 12            ; the random state (a 16-bit LFSR)
EN_LANE = ES_FGT_END_ST + 14            ; the next burst height (an index of fgen_lane_ord)
EN_ROLL = ES_FGT_END_ST + 16            ; pixels rolled
EN_CI   = ES_FGT_END_ST + 18            ; the credits table's next entry (byte offset)
EN_PEND = ES_FGT_END_ST + 20            ; non-zero: an ending is owed (a GRAND FINAL won)
; TICK: ok — frames between burst sounds: a spacing, not a rate
EN_SND  = ES_FGT_END_ST + 22            ; frames before another burst sound may play
EN_FR   = ES_FGT_END_ST + 24            ; ticks run on the page (the witness's counter)
EN_X    = ES_FGT_END_ST + 26            ; fgen_put: the sprite's centre, pixels
EN_Y    = ES_FGT_END_ST + 28
EN_TW   = ES_FGT_END_ST + 30            ; ...its tile word (tile | attribute << 8)
EN_TOP  = ES_FGT_END_ST + 32            ; scratch
EN_SI   = ES_FGT_END_ST + 34            ; the slot being run (* 2)
EN_PE   = ES_FGT_END_ST + 36            ; its particles' end (word index)
EN_DRAG = ES_FGT_END_ST + 38            ; non-zero: this frame drags its particles
EN_T0   = ES_FGT_END_ST + 40            ; scratch
EN_T1   = ES_FGT_END_ST + 42
EN_T2   = ES_FGT_END_ST + 44
EN_T3   = ES_FGT_END_ST + 46
EN_UNL  = ES_FGT_END_ST + 48            ; (int16) the level the win opened (0: none)
.assert EN_UNL + 2 - ES_FGT_END_ST <= ES_FGT_END_ST_SIZE, error, "fgt_end: the state outgrew its claim"

; --- the fireworks (fgt_end_sl: seven arrays of FGEN_SLOTS words) -----------
SL_ST   = ES_FGT_END_SL + 0 * FGEN_SLOTS * 2  ; 0 free, 1 rising, 2 burst
SL_X    = ES_FGT_END_SL + 1 * FGEN_SLOTS * 2  ; 8.8 pixels
SL_Y    = ES_FGT_END_SL + 2 * FGEN_SLOTS * 2
SL_VY   = ES_FGT_END_SL + 3 * FGEN_SLOTS * 2  ; the shell's speed (8.8, up < 0)
; TICK: ok — a burst's age picks its look (fgen_stage), in frames
SL_AGE  = ES_FGT_END_SL + 4 * FGEN_SLOTS * 2  ; frames since the burst
SL_ATTR = ES_FGT_END_SL + 5 * FGEN_SLOTS * 2  ; the first tile's word (tile | attr << 8)
SL_SET  = ES_FGT_END_SL + 6 * FGEN_SLOTS * 2  ; the burst's velocity set (byte offset)
.assert 7 * FGEN_SLOTS * 2 <= ES_FGT_END_SL_SIZE, error, "fgt_end: the slots outgrew their claim"
; --- the particles (fgt_end_pt: four arrays of FGEN_SLOTS * FGEN_P words) ---
FGEN_NP = FGEN_SLOTS * FGEN_P
PT_X  = ES_FGT_END_PT + 0 * FGEN_NP * 2
PT_Y  = ES_FGT_END_PT + 1 * FGEN_NP * 2
PT_VX = ES_FGT_END_PT + 2 * FGEN_NP * 2
PT_VY = ES_FGT_END_PT + 3 * FGEN_NP * 2
.assert 4 * FGEN_NP * 2 <= ES_FGT_END_PT_SIZE, error, "fgt_end: the particles outgrew their claim"
EN_BAND = ES_FGT_END_BAND
.assert FGEN_BANDS * 2 <= ES_FGT_END_BAND_SIZE, error, "fgt_end: the bands outgrew their claim"
; every claim read with absolute addresses (DB = 0): the low-RAM mirror
.assert ES_FGT_END_ST + ES_FGT_END_ST_SIZE <= (1 << 13) && ES_FGT_END_SL + ES_FGT_END_SL_SIZE <= (1 << 13), error, "fgt_end: the state left the low-RAM mirror"
.assert ES_FGT_END_PT + ES_FGT_END_PT_SIZE <= (1 << 13) && ES_FGT_END_BAND + ES_FGT_END_BAND_SIZE <= (1 << 13), error, "fgt_end: the particles left the low-RAM mirror"
.assert ES_OAM_SHADOW + ES_OAM_SHADOW_SIZE <= (1 << 13), error, "fgt_end: the OAM shadow left the low-RAM mirror"
.assert FGEN_OAM_FX + FGEN_SLOTS * FGEN_P <= ES_O_FGT_END_OAM + ES_O_FGT_END_OAM_SPRITES, error, "fgt_end: the fireworks run past the OAM claim"
.assert (ES_O_FGT_END_OAM & 3) = 0 && (ES_O_FGT_END_OAM_SPRITES & 3) = 0, error, "fgt_end: the OAM claim does not own whole high-table bytes"
.assert ES_O_FGT_END_OAM >= ES_O_FGT_SH_OAM + ES_O_FGT_SH_OAM_SPRITES, error, "fgt_end: the fireworks must come after the car in OAM (the car in front)"
.assert FGEN_FX_TILES <= FGSH_FX_TILES, error, "fgt_end: more tiles than fgt_show's spare columns hold"
.assert ^fgen_fx_chr = ^fgsh_fx_far, error, "fgt_end: the tiles must be in fgsh_fx_far's bank"
.assert ES_C_FGT_END_PAL = 128 + 5 * 16 && ES_C_FGT_END_PAL_WORDS = FGEN_PALS * 16, error, "fgt_end: the palettes are not OBJ palettes 5..7"
.assert MP_END = MP_COUNT, error, "fgt_end: MP_END is the page after the menu's own"

; --- the level tables (index: the level, capped at FGEN_LEVELS - 1) ----------
fgen_nf:  .byte 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12  ; F(L) = 2 + L
; TICK: ok — launch gaps: a presentation's cadence, in frames
fgen_gap: .byte 53, 35, 26, 21, 18, 15, 13, 12, 11, 10, 9
.assert * - fgen_gap = FGEN_LEVELS, error, "fgt_end: a level table is short"
.repeat FGEN_LEVELS, L
    .assert 2 + L <= FGEN_SLOTS, error, "fgt_end: F(L) past the slots"
.endrepeat
fgen_lane_ord: .byte 0, 3, 1, 4, 2, 5   ; the burst heights in turn (spread)
fgen_mod3: .byte 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0
fgen_mod6: .byte 0, 1, 2, 3, 4, 5, 0, 1, 2, 3, 4, 5, 0, 1, 2, 3
; a burst's tile by its age: star, plus, spark, dot, ember
fgen_stage:
    .res 10, FGEN_T_STAR
    .res 18, FGEN_T_PLUS
    .res 16, FGEN_T_SPARK
    .res 14, FGEN_T_DOT
    .res 14, FGEN_T_EMBER
    .byte 0                             ; (the A16 read of the last entry)
.assert * - fgen_stage = FGEN_BURST_T + 1, error, "fgt_end: the stage table is not a burst long"
; per slot: its first particle's word index and its first OAM byte
fgen_sl_pb:
.repeat FGEN_SLOTS, K
    .word K * FGEN_P * 2
.endrepeat
fgen_sl_ob:
.repeat FGEN_SLOTS, K
    .word (FGEN_OAM_FX + K * FGEN_P) * 4
.endrepeat

; =============================================================================
; the level, and the CHAMPION mark
; =============================================================================
; fgen_level: THE difficulty level — 0 NORMAL, 1 HARD, 2..10 MAX .. MAX 9X:
; the ladder's US_LEVEL (fgt_level_far's, already held to 0..FGT_LV_N-1),
; or the test hook's. Out: A16 = the level. In/out A16 I16.
; WIDTH-RISK: one A8 window; every path out of it reaches the rep #$20.
.assert FGEN_LEVELS = FGT_LV_N, error, "fgt_end: the ending's level names are not the ladder's"
fgen_level:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_ENDLV_LONG                 ; the test hook (0: none)
    beq @lv_lad
    dec a
    bra @lv_out
@lv_lad:
    .a8
    .i16
    lda f:US_LEVEL_LONG                 ; the ladder's level (fgt_level_far)
@lv_out:
    .a8
    .i16
    rep #$20
    .a16
    and #255
    rts

; CONTRACT fgen_win_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_MPLACE (the place), US_EVENT, the career in US_SAV
;   out:      EN_PEND, EN_UNL; US_SAV's SV_CHAMP raised on a GRAND FINAL win
;   clobbers: A, N, Z, C
;   assumes:  res_apply, before its fgsv_save
;   tail:     rtl
; fgen_win_far: RESULTS has banked a race (res_apply, before it saves). A
; GRAND FINAL won in first place owes an ending (EN_PEND, read by RESULTS'
; CONTINUE) and raises the career's CHAMPION mark (SV_CHAMP: the highest
; level + 1 the final has been won at; 0 never) to this level — never lowers
; it. The block is saved by res_apply right after (fgsv_save: nothing reaches
; the battery in a DEBUG session). Any other race clears EN_PEND. (int16) A
; win that opens a level (fgt_level_top_far: the mark is what opens them)
; leaves it in EN_UNL for the card's "... UNLOCKED!" line: the level above
; the one won, when it was not open before — never on NORMAL (HARD is always
; open), at MAX 9X (nothing is above it), on a level already won, or in a
; DEBUG session (every level open).
; In: US_MPLACE, US_EVENT. In/out A16 I16 (jsl, rtl). Clobbers A.
fgen_win_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgen_win_far"
    stz a:EN_PEND
    stz a:EN_UNL
    lda z:US_MPLACE
    cmp #1
    bne @out
    sep #$20
    .a8
    lda f:US_EVENT_LONG
    cmp #(FGT_N_EVENTS - 1)             ; the GRAND FINAL is the last event
    rep #$20
    .a16
    bne @out
    inc a:EN_PEND
    jsl ::fgt_level_top_far             ; what was open before this win
    sta a:EN_T0
    jsr fgen_level
    inc a                               ; the mark: level + 1 (and the level
    cmp #FGT_LV_N                       ; above the one won): past MAX 9X
    bcs @mark                           ; opens nothing
    cmp a:EN_T0
    beq @mark                           ; (open already)
    bcc @mark
    sta a:EN_UNL                        ; a new level open
@mark:
    .a16
    .i16
    sep #$20
    .a8
    cmp a:US_SAV + SV_CHAMP
    bcc :+                              ; (lower than the mark: kept)
    sta a:US_SAV + SV_CHAMP
:   .a8
    .i16
    rep #$20
    .a16
@out:
    .a16
    .i16
    rtl

; CONTRACT fgen_pick_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       EN_PEND (fgen_win_far's)
;   out:      A = MP_END (EN_PEND cleared, the section and level set, the title's theme asked for) or MP_EVENTS
;   clobbers: A, X, Y, N, Z, C
;   assumes:  results_ok, on RESULTS
;   tail:     rtl
; fgen_pick_far: RESULTS' CONTINUE — the page it goes to. MP_END, once, if
; the race just banked owes an ending (and the song: the title's theme, the
; results tune faded out first); MP_EVENTS otherwise.
; Out: A16 = the page. In/out A16 I16 (jsl, rtl).
fgen_pick_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgen_pick_far"
    lda a:EN_PEND
    bne :+
    lda #MP_EVENTS
    rtl
:   .a16
    .i16
    stz a:EN_PEND                       ; once per win
    stz a:EN_SEC                        ; SEC_CARD
    stz a:EN_T
    stz a:EN_FR
    jsr fgen_level
    sta a:EN_LV
    sep #$20
    .a8
    lda #(Song::title + 1)              ; the title's theme, after the tally
    sta f:US_SONG_NEXT_LONG             ; tune's fade (main.asm fgt_music_tick)
    rep #$20
    .a16
    lda #MP_END
    rtl

; (int17b) The mark sits on row 4 at the screen's right, under the credits
; box and above the list panel, right-aligned to the box's last digit: the
; backdrop there is clear between the box's bottom edge (picture line 31)
; and the panel's top border (line 40), and clear of the backdrop ring's
; arc (x 119..135) and of the title tab and the class badge on the left.
; "CHAMP MAX 9X", the longest, is 12 cells: columns 18..29.
FGEN_MARK_ROW = 4
FGEN_MARK_END_COL = 29                  ; the last cell (the credits' last digit)
FGEN_MARK_WIDE = 12                     ; "CHAMP " + the longest name, "MAX 9X"
FGEN_MARK_TAIL = FGEN_MARK_ROW * 32 + FGEN_MARK_END_COL + 1 - 6   ; the cell after it, less "CHAMP "
.assert FGEN_MARK_ROW < ML_ROW0 - 1, error, "fgt_end: the CHAMPION mark is not above the list panel (its top border is row ML_ROW0 - 1)"
.assert FGEN_MARK_END_COL + 1 - FGEN_MARK_WIDE >= 17, error, "fgt_end: the CHAMPION mark reaches the backdrop ring's arc (x < 136)"
; CONTRACT fgen_mark_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the career in US_SAV
;   out:      row 4, right-aligned to column 29: "CHAMP <level>" in green, if SV_CHAMP; FGTT_ATTR left white
;   clobbers: A, X, Y, N, Z, C
;   assumes:  home_detail (HOME, DRIVERS), after menu_draw cleared the surface
;   tail:     rtl
; fgen_mark_far: the CHAMPION mark of the career in the block, on HOME and on
; DRIVERS (both draw their detail through home_detail). A status, not a menu
; row (int17, audit A1-2): one line, "CHAMP MAX 3X", on clear backdrop under
; the credits box, out of the list's column, in the text set's green —
; neither the cursor's gold nor the items' white. The level is the highest
; the GRAND FINAL has been won at. Nothing when the career has none.
; In/out A16 I16 (jsl, rtl). Clobbers A, X, Y.
fgen_mark_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgen_mark_far"
    ; (int20) SV_CHAMP is the block's last byte: an A16 read AT it reads one
    ; byte past US_SAV (work RAM nothing wrote), so read the word ENDING at it
    lda a:US_SAV + SV_CHAMP - 1
    xba
    and #255
    beq @none
    dec a
    pha                                 ; the level
    jsr fgen_level_len                  ; A = its name's length
    eor #$FFFF
    sec
    adc #FGEN_MARK_TAIL                 ; the first cell: right-aligned
    tay
    lda #MT_GREEN
    sta z:FGTT_ATTR
    ldx #FGEN_S_CHAMP5
    jsr fgen_puts                       ; Y = the cell after
    iny                                 ; (a space)
    tyx
    pla
    jsr fgen_put_level
    lda #MT_WHITE
    sta z:FGTT_ATTR
@none:
    .a16
    .i16
    rtl

; --- strings (this bank; written a character at a time) ----------------------
fgen_strs:
fgen_s_champ:  .asciiz "CHAMPION"
fgen_s_champ5: .asciiz "CHAMP"
fgen_s_champw: .asciiz "C H A M P I O N"
fgen_s_final:  .asciiz "GRAND FINAL"
fgen_s_driver: .asciiz "DRIVER"
fgen_s_car:    .asciiz "CAR"
fgen_s_time:   .asciiz "TIME"
fgen_s_level:  .asciiz "LEVEL"
fgen_s_normal: .asciiz "NORMAL"
fgen_s_hard:   .asciiz "HARD"
fgen_s_max:    .asciiz "MAX"
fgen_s_unl:    .asciiz " UNLOCKED!"
; the credits (in the game's own voice)
fgen_c_0:  .asciiz "SUPERFORGE GT"
fgen_c_1:  .asciiz "AN ORIGINAL GAME"
fgen_c_2:  .asciiz "DESIGN AND CODE"
fgen_c_3:  .asciiz "THE FORGE CREW"
fgen_c_4:  .asciiz "CARS AND CIRCUITS"
fgen_c_5:  .asciiz "MODELLED IN 3D"
fgen_c_6:  .asciiz "AND RENDERED FLAT"
fgen_c_7:  .asciiz "MUSIC AND SOUND"
fgen_c_8:  .asciiz "ELEVEN SONGS"
fgen_c_9:  .asciiz "WRITTEN FOR THIS"
fgen_c_10: .asciiz "RIVALS"
fgen_c_11: .asciiz "NINE DRIVERS"
fgen_c_12: .asciiz "ALL OF THEM MADE UP"
fgen_c_13: .asciiz "TEST DRIVER"
fgen_c_14: .asciiz "THANKS FOR PLAYING"
FGEN_S_CHAMP  = fgen_s_champ - fgen_strs
FGEN_S_CHAMP5 = fgen_s_champ5 - fgen_strs
FGEN_S_CHAMPW = fgen_s_champw - fgen_strs
FGEN_S_FINAL  = fgen_s_final - fgen_strs
FGEN_S_DRIVER = fgen_s_driver - fgen_strs
FGEN_S_CAR    = fgen_s_car - fgen_strs
FGEN_S_TIME   = fgen_s_time - fgen_strs
FGEN_S_LEVEL  = fgen_s_level - fgen_strs
FGEN_S_NORMAL = fgen_s_normal - fgen_strs
FGEN_S_HARD   = fgen_s_hard - fgen_strs
FGEN_S_MAX    = fgen_s_max - fgen_strs
FGEN_S_UNL    = fgen_s_unl - fgen_strs
FGEN_UNL_LEN  = 10                      ; " UNLOCKED!"
FGEN_UNL_ROW  = 20                      ; the card's row for it
.repeat 15, I                           ; the credits' strings, as offsets
    .ident(.sprintf("FGEN_C%d", I)) = .ident(.sprintf("fgen_c_%d", I)) - fgen_strs
.endrepeat

; --- the roll: what is on each row (v: the row counted from the podium's
; screen, 0..27 on it; 28 on are drawn as the roll brings them up). Entries
; in order of v: .byte v, kind / .word the string (kinds below). The podium's
; own lines are its first rows; the credits follow off the screen's foot.
CK_WHITE  = 0                           ; a string, white
CK_GOLD   = 1                           ; a string, gold
CK_NAME   = 2                           ; the driver's initials (white)
CK_CAR    = 3                           ; the car's name (white)
CK_LEVEL  = 4                           ; the level's name (gold)
CK_TIME   = 5                           ; the final race time (white)
.macro CREDIT v, kind, str
    .byte v, kind
    .word str                           ; (an offset in fgen_strs)
.endmacro
FGEN_ROLL_COL0 = 13                     ; the roll's columns: 13..31 (19
FGEN_ROLL_COLS = 19                     ; cells), clear of the podium (4..12)
FGEN_LAST_V    = 66                     ; THANKS FOR PLAYING's row: the roll
FGEN_MID_ROW   = 13                     ; stops with it on this screen row
FGEN_ROLL_END  = (FGEN_LAST_V - FGEN_MID_ROW) * 8
fgen_credits:
    CREDIT  3, CK_GOLD, FGEN_S_CHAMP
    CREDIT  5, CK_NAME, 0
    CREDIT  7, CK_CAR, 0
    CREDIT  9, CK_TIME, 0
    CREDIT 11, CK_LEVEL, 0
    CREDIT 30, CK_GOLD, FGEN_C0
    CREDIT 32, CK_WHITE, FGEN_C1
    CREDIT 35, CK_GOLD, FGEN_C2
    CREDIT 37, CK_WHITE, FGEN_C3
    CREDIT 40, CK_GOLD, FGEN_C4
    CREDIT 42, CK_WHITE, FGEN_C5
    CREDIT 43, CK_WHITE, FGEN_C6
    CREDIT 46, CK_GOLD, FGEN_C7
    CREDIT 48, CK_WHITE, FGEN_C8
    CREDIT 49, CK_WHITE, FGEN_C9
    CREDIT 52, CK_GOLD, FGEN_C10
    CREDIT 54, CK_WHITE, FGEN_C11
    CREDIT 55, CK_WHITE, FGEN_C12
    CREDIT 58, CK_GOLD, FGEN_C13
    CREDIT 60, CK_NAME, 0
    CREDIT FGEN_LAST_V, CK_GOLD, FGEN_C14
    .byte 255, 0                        ; the end
    .word 0

; FGEN_BOX: one panel (fgt_screen's fgsc_box, through its thunk). Forced
; blank. In/out A16 I16.
.macro FGEN_BOX bx, by, bw, bh, btile
    lda #(bx)
    sta z:SC_X
    lda #(by)
    sta z:SC_Y
    lda #(bw)
    sta z:SC_W
    lda #(bh)
    sta z:SC_H
    lda #(btile)
    sta z:SC_TILE
    jsl fgsc_box_l
.endmacro

; =============================================================================
; the page machine's hooks
; =============================================================================
; CONTRACT fgen_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_PAGE, EN_SEC (MP_END), US_ENDARM
;   out:      MP_END: the section's panels, the tiles, palettes, 8x8 OBJ, night, US_ENDARM on; else, if armed, disarmed
;   clobbers: A, X, Y, N, Z, C, V, the fgt_sh_up channel's $43xx file
;   assumes:  forced blank and the NMI masked (menu_load), after fgsh_arm
;   tail:     rtl
; fgen_arm_far: menu_load's, after fgsh_arm — forced blank, the NMI masked.
; On MP_END: the section's panels, the ending's tiles and palettes, 8x8 small
; sprites, night. Leaving it (any other page, the ending armed): every one of
; its sprites parked, the colour math off, the roll's scroll stopped.
; In/out A16 I16 (jsl, rtl). Clobbers A, X, Y.
fgen_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgen_arm_far"
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    cmp #MP_END
    beq @on
    lda f:US_ENDARM_LONG
    rep #$20                            ; (keeps Z)
    .a16
    beq :+
    jsr fgen_disarm
:   .a16
    .i16
    rtl
@on:
    .a8
    .i16
    rep #$20
    .a16
    ; ---- the section's panels ----------------------------------------------
    lda a:EN_SEC
    bne @pod
    ; the title card: a heading, and the card
    FGEN_BOX 8, 2, 16, 3, FGT_PANEL_HEAD_TL
    FGEN_BOX 3, 7, 26, 15, FGT_PANEL_GLASS_TL
    bra @art
@pod:
    .a16
    .i16
    FGEN_BOX 4, 18, 9, 4, FGT_PANEL_HEAD_TL ; the podium, under the car
@art:
    .a16
    .i16
    jsr fgen_park
    ldx #.loword(fgen_fx_chr)           ; FAR-LINT: ok — a DMA source in this bank: fgsh_fx_far sets A1B to it
    ldy #(FGEN_FX_TILES * 32)
    jsl fgsh_fx_far                     ; the tiles, and 8x8 small sprites
    sep #$20
    .a8
    lda #ES_C_FGT_END_PAL
    sta a:$2121                         ; CGADD
    ldx #0
:   lda f:fgen_fx_pal, x
    sta a:$2122                         ; CGDATA
    inx
    cpx #(ES_C_FGT_END_PAL_WORDS * 2)
    bcc :-
    ; ---- night: the fixed colour subtracted from BG1 and the backdrop ------
    stz a:$2130                         ; CGWSEL: the fixed colour, never clipped
    lda #((1 << 7) | (1 << 5) | (1 << 0))
    sta a:$2131                         ; CGADSUB: subtract; BG1 + backdrop
    lda #((1 << 5) | FGEN_NIGHT_R)
    sta a:$2132                         ; COLDATA: red
    lda #((1 << 6) | FGEN_NIGHT_G)
    sta a:$2132                         ; ...green
    lda #((1 << 7) | FGEN_NIGHT_B)
    sta a:$2132                         ; ...blue
    lda #ENDARM_ON
    sta f:US_ENDARM_LONG
    rep #$20
    .a16
    rtl


; fgen_disarm: the ending off — its sprites parked, the colour math back to
; the boot state (prevented), the roll's scroll no longer written (fgtb_arm,
; in the same load, puts BG3 back). Forced blank. In/out A16 I16.
; WIDTH-RISK: one balanced A8 window.
fgen_disarm:
    .a16
    .i16
    jsr fgen_park
    sep #$20
    .a8
    lda #$30
    sta a:$2130                         ; CGWSEL: colour math prevented
    stz a:$2131                         ; CGADSUB: nothing
    lda #$E0
    sta a:$2132                         ; COLDATA: black, every plane
    lda #0
    sta f:US_ENDARM_LONG
    rep #$20
    .a16
    rts

; fgen_park: every sprite of the claim off the picture (small, line 240, x
; 0) and its high-table bytes clear. In/out A16 I16. Clobbers A, X.
fgen_park:
    .a16
    .i16
    ldx #((ES_O_FGT_END_OAM + ES_O_FGT_END_OAM_SPRITES - 1) * 4)
:   lda #(240 << 8)
    sta a:ES_OAM_SHADOW + 0, x
    stz a:ES_OAM_SHADOW + 2, x
    dex
    dex
    dex
    dex
    cpx #(ES_O_FGT_END_OAM * 4)
    bpl :-                              ; (X < 512: signed is safe)
    ldx #(ES_O_FGT_END_OAM_SPRITES / 4 - 2)
:   stz a:ES_OAM_SHADOW + 512 + ES_O_FGT_END_OAM / 4, x
    dex
    dex
    bpl :-
    rts

; CONTRACT fgen_enter_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       EN_SEC, EN_LV
;   out:      the section's text; on the podium the car, the "1", an empty sky and its schedule
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  menu_page_enter on MP_END, after menu_load
;   tail:     rtl
; fgen_enter_far: menu_page_enter's for MP_END, after the load (forced blank,
; NMI masked): the section's text, and on the podium the car, the "1" and an
; empty sky. In/out A16 I16 (jsl, rtl). Clobbers A, X, Y.
fgen_enter_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgen_enter_far"
    stz a:EN_T
    lda a:EN_SEC
    bne @pod
    jsr fgen_card
    rtl
@pod:
    .a16
    .i16
    ; ---- the car on the podium (fgt_show turns it), no class badge --------
    jsr fgen_car
    bcs :+
    ldx #FGSH_NONE
    jsl fgsh_set_l
:   .a16
    .i16
    ; ---- the podium's "1": two 8x8 in GOLD ----------------------------------
    lda #(FGEN_ONE_X | (FGEN_ONE_Y << 8))
    sta a:ES_OAM_SHADOW + FGEN_OAM * 4 + 0
    lda #(FGEN_ONE_X | ((FGEN_ONE_Y + 8) << 8))
    sta a:ES_OAM_SHADOW + FGEN_OAM * 4 + 4
    lda #(FGSH_T_FX + FGEN_T_ONE_TOP) | ((3 << 4 | 5 << 1) << 8)
    sta a:ES_OAM_SHADOW + FGEN_OAM * 4 + 2
    lda #(FGSH_T_FX + FGEN_T_ONE_BOT) | ((3 << 4 | 5 << 1) << 8)
    sta a:ES_OAM_SHADOW + FGEN_OAM * 4 + 6
    ; ---- the sky: every slot free, the schedule from the level -------------
    ldx #(FGEN_SLOTS * 2 - 2)
:   stz a:SL_ST, x
    dex
    dex
    bpl :-
    lda a:EN_LV
    cmp #FGEN_LEVELS
    bcc :+
    lda #(FGEN_LEVELS - 1)              ; a longer ladder: the last row
:   .a16
    .i16
    tax
    lda f:fgen_nf, x
    and #255
    asl
    sta a:EN_NF2
    lda f:fgen_gap, x
    and #255
    sta a:EN_GAP
    lda #FGEN_FIRST
    sta a:EN_LT
    lda #$ACE1                          ; the same sky every time (a test can
    sta a:EN_RND                        ; replay it)
    stz a:EN_LANE
    stz a:EN_SND
    stz a:EN_ROLL
    ; ---- the podium's lines: the roll's first rows -------------------------
    stz a:EN_CI
    lda #(FGEN_ROLL_END / 8 + 31)       ; (any row past the last: draw
    sta a:EN_T0                         ; nothing yet)
    jsr fgen_rows_to                    ; ...those with v < 28 only:
    rtl

; CONTRACT fgen_tick_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       ES_INP_PRESS, the page's state
;   out:      a frame of the ending: the section's clock, the fireworks, the roll, a skip or the way out
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  the menu's tick on MP_END, not during a blanked reload
;   tail:     rtl
; fgen_tick_far: the menu's tick on MP_END (not during a blanked reload).
; In/out A16 I16 (jsl, rtl). Clobbers A, X, Y.
fgen_tick_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgen_tick_far"
    inc a:EN_FR
    inc a:EN_T
    lda a:EN_SEC
    bne @sky
    ; ---- the title card ------------------------------------------------------
    jsr fgen_skip
    bcs @next
    lda a:EN_T
    cmp #FGEN_CARD_T
    bcs @next
    rtl
@next:
    .a16
    .i16
    lda #SEC_POD                        ; a blanked reload onto the podium
    sta a:EN_SEC
    lda #$FF
    sta z:US_MBG
    lda #MP_END
    jsl menu_goto_l
    rtl
@sky:
    .a16
    .i16
    cmp #SEC_OUT
    bcc :+
    rtl                                 ; (leaving: the fade's frames)
:   .a16
    .i16
    jsr fgen_fx                         ; the fireworks, every section on
    lda a:EN_SEC
    cmp #SEC_ROLL
    beq @roll
    bcs @hold
    ; ---- the podium ---------------------------------------------------------
    jsr fgen_skip
    bcs :+
    lda a:EN_T
    cmp #FGEN_POD_T
    bcs :+
    rtl
:   .a16
    .i16
    jsr fgen_roll_start
    rtl
@roll:
    .a16
    .i16
    jsr fgen_skip
    bcs @leave
    jsr fgen_roll
    rtl
@hold:
    .a16
    .i16
    jsr fgen_skip
    bcs @leave
    lda a:EN_T
    cmp #FGEN_HOLD_T
    bcs @leave
    rtl
@leave:
    .a16
    .i16
    lda #SEC_OUT
    sta a:EN_SEC
    sep #$20
    .a8
    lda #(Song::garage + 1)             ; the menu's song, the theme faded out
    sta f:US_SONG_NEXT_LONG
    rep #$20
    .a16
    lda #$FF                            ; a blanked reload: the disarm runs in it
    sta z:US_MBG
    lda #MP_HOME
    jsl menu_goto_l
    rtl

; fgen_skip: START or A pressed this frame? Carry set (and the menu's select
; sound) if so. In/out A16 I16.
fgen_skip:
    .a16
    .i16
    lda z:ES_INP_PRESS
    and #(JOY_A | JOY_START)
    bne :+
    clc
    rts
:   .a16
    .i16
    lda #SFX::menu_select
    ldx #$FF                            ; (past TAD_MAX_PAN: the centre)
    jsr fgen_sound
    sec
    rts

; fgen_sound: sound effect A at pan X (0..TAD_MAX_PAN; past it the centre).
; In/out A16 I16. Keeps X, Y.
; WIDTH-RISK: one balanced A8 window; the thunk's contract is A8 I16.
fgen_sound:
    .a16
    .i16
    sep #$20
    .a8
    jsl fgen_sfx_l
    rep #$20
    .a16
    rts

; =============================================================================
; the title card
; =============================================================================
;   row  3            GRAND FINAL            (the heading)
;   row  9          C H A M P I O N          (gold)
;   row 12      DRIVER    JRX
;   row 14      CAR       AEGIR LM
;   row 16      TIME      5'23"45
;   row 18      LEVEL     NORMAL
;   row 20        MAX 4X UNLOCKED!       (gold; int16: only when the win
;                                         opened a level, EN_UNL)
FGEN_CARD_L = 6                         ; the labels' column
FGEN_CARD_V = 15                        ; the values'
fgen_card:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    ldx #FGEN_S_FINAL
    ldy #(3 * 32 + 10)
    jsr fgen_puts
    ldx #FGEN_S_DRIVER
    ldy #(12 * 32 + FGEN_CARD_L)
    jsr fgen_puts
    ldx #FGEN_S_CAR
    ldy #(14 * 32 + FGEN_CARD_L)
    jsr fgen_puts
    ldx #FGEN_S_TIME
    ldy #(16 * 32 + FGEN_CARD_L)
    jsr fgen_puts
    ldx #FGEN_S_LEVEL
    ldy #(18 * 32 + FGEN_CARD_L)
    jsr fgen_puts
    lda #MT_GOLD
    sta z:FGTT_ATTR
    ldx #FGEN_S_CHAMPW
    ldy #(9 * 32 + 8)
    jsr fgen_puts
    ldx #(12 * 32 + FGEN_CARD_V)
    jsr fgen_put_name
    ldx #(14 * 32 + FGEN_CARD_V)
    jsr fgen_put_car
    ldx #(16 * 32 + FGEN_CARD_V)
    jsr fgen_put_time
    lda a:EN_LV
    ldx #(18 * 32 + FGEN_CARD_V)
    jsr fgen_put_level
    lda a:EN_UNL
    beq @card_out
    ; ---- "MAX nX UNLOCKED!", centred on row 20 (int16) ---------------------
    jsr fgen_level_len
    clc
    adc #FGEN_UNL_LEN
    eor #$FFFF
    sec
    adc #32                             ; 32 - the line's length
    lsr a
    clc
    adc #(FGEN_UNL_ROW * 32)
    sta a:EN_T0                         ; the line's first cell
    lda a:EN_UNL
    ldx a:EN_T0
    jsr fgen_put_level
    lda a:EN_UNL
    jsr fgen_level_len
    clc
    adc a:EN_T0
    tay
    ldx #FGEN_S_UNL
    jsr fgen_puts
@card_out:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    rts

; =============================================================================
; text helpers (every one writes through fgt_text's long entries)
; =============================================================================
; fgen_puts: the string at fgen_strs + X from cell Y; Y = the cell after.
; In/out A16 I16. Clobbers A, X.
fgen_puts:
    .a16
    .i16
    lda f:fgen_strs, x
    and #255
    beq @done
    phx
    tyx
    jsl ::fgtt_putc_l
    txy
    plx
    inx
    bra fgen_puts
@done:
    .a16
    .i16
    rts

; fgen_strlen: the length of the string at fgen_strs + X. Out: A. In/out A16
; I16. Clobbers X.
fgen_strlen:
    .a16
    .i16
    lda #0
@n:
    .a16
    .i16
    pha
    lda f:fgen_strs, x
    and #255
    beq @done
    pla
    inc a
    inx
    bra @n
@done:
    .a16
    .i16
    pla
    rts

; fgen_put_name: the career's three initials at cell X. In/out A16 I16.
; Clobbers A, X, Y.
fgen_put_name:
    .a16
    .i16
    ldy #0
:   lda a:US_SAV + SV_NAME, y
    and #255
    jsl ::fgtt_putc_l
    iny
    cpy #3
    bcc :-
    rts

; fgen_car: the car in use. Out: carry clear and A = its model, Y = its
; paint; carry set if there is none. In/out A16 I16. Clobbers X.
fgen_car:
    .a16
    .i16
    lda a:US_SAV + SV_CAR
    and #255
    cmp #FGT_GARAGE
    bcs @none
    asl
    sta a:EN_T3                         ; slot * 2
    asl
    adc a:EN_T3                         ; slot * 6 = SVC_REC (carry clear: slot < 4)
    tax
    lda a:US_SAV + SV_CARS + SVC_PAINT, x
    and #255
    tay
    lda a:US_SAV + SV_CARS + SVC_MODEL, x
    and #255
    cmp #FGT_N_MODELS
    rts                                 ; (carry: a model past the catalogue: none)
@none:
    .a16
    .i16
    sec
    rts
.assert SVC_REC = 6, error, "fgt_end: fgen_car steps the garage by 6"

; fgen_put_car: the car's name at cell X. In/out A16 I16. Clobbers A, X, Y.
fgen_put_car:
    .a16
    .i16
    phx
    jsr fgen_car
    plx
    bcs @none
    asl
    tay
    lda a:::fgt_car_names, y            ; (the code bank's name table, through
    tay                                 ; DB 0: bank $00 mirrors it)
    jsl ::fgtt_puts_l
@none:
    .a16
    .i16
    rts

; fgen_car_len: the length of the car's name. Out: A. In/out A16 I16.
; Clobbers X, Y.
fgen_car_len:
    .a16
    .i16
    jsr fgen_car
    bcs @none
    asl
    tax
    lda f:::fgt_car_names, x
    tay
    ldx #0
:   lda a:0, y                          ; (the code bank, through DB 0)
    and #255
    beq :+
    inx
    iny
    bra :-
:   .a16
    .i16
    txa
    rts
@none:
    .a16
    .i16
    lda #0
    rts

; fgen_put_time: the final race time (US_RES_TIME), m'ss"cc at cell X.
; In/out A16 I16. Clobbers A, X, Y.
fgen_put_time:
    .a16
    .i16
    phx
    lda a:US_RES_TIME + 4               ; minutes (0..9)
    tay
    lda a:US_RES_TIME + 2               ; seconds
    sta a:EN_T3
    asl
    asl
    asl
    asl
    sec
    sbc a:EN_T3                         ; * 15
    asl
    asl                                 ; * 60
    clc
    adc a:US_RES_TIME + 0               ; + frames: ticks under a minute
:   cpy #0
    beq :+
    clc
    adc #(60 * 60)                      ; + a minute, in ticks
    dey
    bra :-
:   .a16
    .i16
    plx
    jmp rb_time                         ; (menu.asm, this bank)
.assert US_RES_TIME + 6 <= (1 << 13), error, "fgt_end: the race time left the low-RAM mirror"

; fgen_level_str: the level A's name — X = its string (NORMAL, HARD, MAX) and,
; past MAX, A = the multiple's digit ('2'..'9'); A = 0 otherwise.
; In/out A16 I16.
fgen_level_str:
    .a16
    .i16
    cmp #1
    bcs :+
    ldx #FGEN_S_NORMAL                  ; level 0
    bra @plain
:   .a16
    .i16
    bne :+                              ; (Z from the cmp)
    ldx #FGEN_S_HARD                    ; level 1
    bra @plain
:   .a16
    .i16
    ldx #FGEN_S_MAX
    cmp #3
    bcc @plain                          ; level 2: MAX
    cmp #(FGEN_LEVELS - 1)
    bcc :+
    lda #(FGEN_LEVELS - 1)              ; (past MAX 9X: shown as MAX 9X)
:   .a16
    .i16
    clc
    adc #('0' - 1)                      ; level 3 -> '2'
    rts
@plain:
    .a16
    .i16
    lda #0
    rts

; fgen_put_level: level A's name at cell X: NORMAL, HARD, MAX, MAX 2X ..
; MAX 9X. In/out A16 I16. Clobbers A, X, Y.
fgen_put_level:
    .a16
    .i16
    txy
    jsr fgen_level_str
    pha
    jsr fgen_puts                       ; Y = the cell after
    pla
    beq @out
    pha
    tyx
    lda #' '
    jsl ::fgtt_putc_l
    pla
    jsl ::fgtt_putc_l
    lda #'X'
    jsl ::fgtt_putc_l
@out:
    .a16
    .i16
    rts

; fgen_level_len: the length of level A's name. Out: A. In/out A16 I16.
; Clobbers X.
fgen_level_len:
    .a16
    .i16
    jsr fgen_level_str
    pha
    jsr fgen_strlen
    tax
    pla
    beq :+
    inx
    inx
    inx                                 ; " nX"
:   .a16
    .i16
    txa
    rts

; =============================================================================
; the roll
; =============================================================================
; fgen_roll_start: the podium's lines begin to roll up and the credits come
; up behind them. The rows already off the screen's foot (28..31) are drawn
; now; then a row each 8 pixels rolled (fgen_roll).
fgen_roll_start:
    .a16
    .i16
    lda #SEC_ROLL
    sta a:EN_SEC
    stz a:EN_T
    stz a:EN_ROLL
    lda #FGEN_VOFS_MASK                 ; BG3VOFS -1: as fgtb_arm left it
    sta f:US_ENDVOFS_LONG
    sep #$20
    .a8
    lda #(ENDARM_ON | ENDARM_ROLL)
    sta f:US_ENDARM_LONG
    rep #$20
    .a16
    lda #31
    sta a:EN_T0
    jmp fgen_rows_to

; fgen_roll: a pixel a frame; on each eighth, the row gone off the top is
; cleared and the next row of the roll drawn into it (it comes up from the
; foot of the screen 28 pixels later). Stops with the last line on the
; screen's middle row (SEC_HOLD).
fgen_roll:
    .a16
    .i16
    lda a:EN_ROLL
    cmp #FGEN_ROLL_END
    bcc :+
    lda #SEC_HOLD
    sta a:EN_SEC
    stz a:EN_T
    rts
:   .a16
    .i16
    inc a
    sta a:EN_ROLL
    pha
    dec a
    and #FGEN_VOFS_MASK
    sta f:US_ENDVOFS_LONG               ; (the NMI writes it: fgtb_vofs_nmi)
    pla
    and #7
    beq :+
    rts
:   .a16
    .i16
    lda a:EN_ROLL
    lsr
    lsr
    lsr                                 ; K: rows rolled
    pha
    dec a                               ; row K - 1 is off the top: clear it
    jsr fgen_clear_row
    pla
    clc
    adc #31                             ; ...and draw row K + 31 into it
    sta a:EN_T0
    jmp fgen_rows_to

; fgen_clear_row: the roll's columns of map row A (any v: & 31) to spaces.
; In/out A16 I16. Clobbers A, X.
fgen_clear_row:
    .a16
    .i16
    and #31
    asl
    asl
    asl
    asl
    asl
    clc
    adc #FGEN_ROLL_COL0
    tax
    lda #FGEN_ROLL_COLS
    sta a:EN_T1
:   lda #' '
    jsl ::fgtt_putc_l
    dec a:EN_T1
    bne :-
    rts

; fgen_rows_to: every roll entry from EN_CI on whose row v <= EN_T0 (and < 28
; while EN_SEC is the podium's), each centred in the roll's columns of map row
; v & 31; EN_CI moves past them. In/out A16 I16. Clobbers A, X, Y.
fgen_rows_to:
    .a16
    .i16
    ldx a:EN_CI
    lda f:fgen_credits, x
    and #255
    cmp #255
    beq @done
    cmp a:EN_T0
    beq :+
    bcs @done                           ; (v > the limit)
:   .a16
    .i16
    ldy a:EN_SEC
    cpy #SEC_POD
    bne :+
    cmp #28                             ; the podium: its own screen's rows only
    bcs @done
:   .a16
    .i16
    jsr fgen_entry
    lda a:EN_CI
    clc
    adc #4
    sta a:EN_CI
    bra fgen_rows_to
@done:
    .a16
    .i16
    rts

; fgen_entry: draw the roll entry at fgen_credits + X, centred.
; In/out A16 I16. Clobbers A, X, Y.
fgen_entry:
    .a16
    .i16
    lda f:fgen_credits, x               ; v | kind << 8
    and #31
    asl
    asl
    asl
    asl
    asl
    sta a:EN_T1                         ; the map row's first cell
    lda f:fgen_credits + 2, x
    sta a:EN_T2                         ; the string (kinds 0, 1)
    lda f:fgen_credits, x
    xba
    and #255                            ; the kind
    beq fgen_k_white
    cmp #CK_NAME
    bcc fgen_k_gold
    beq fgen_k_name
    cmp #CK_LEVEL
    bcc fgen_k_car
    beq fgen_k_level
    bra fgen_k_time
.assert CK_WHITE = 0 && CK_GOLD = 1 && CK_NAME = 2 && CK_CAR = 3 && CK_LEVEL = 4 && CK_TIME = 5, error, "fgt_end: fgen_entry's kinds"

fgen_k_white:
    .a16
    .i16
    lda #MT_WHITE
    bra fgen_k_str
fgen_k_gold:
    .a16
    .i16
    lda #MT_GOLD
fgen_k_str:
    .a16
    .i16
    sta z:FGTT_ATTR
    ldx a:EN_T2
    jsr fgen_strlen
    jsr fgen_centre                     ; Y = the cell
    ldx a:EN_T2
    jsr fgen_puts
    bra fgen_k_done
fgen_k_name:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    lda #3
    jsr fgen_centre
    tyx
    jsr fgen_put_name
    bra fgen_k_done
fgen_k_car:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    jsr fgen_car_len
    jsr fgen_centre
    tyx
    jsr fgen_put_car
    bra fgen_k_done
fgen_k_level:
    .a16
    .i16
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda a:EN_LV
    jsr fgen_level_len
    jsr fgen_centre
    tyx
    lda a:EN_LV
    jsr fgen_put_level
    bra fgen_k_done
fgen_k_time:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    lda #7                              ; m'ss"cc
    jsr fgen_centre
    tyx
    jsr fgen_put_time
fgen_k_done:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    rts

; fgen_centre: Y = the cell that centres A characters in the roll's columns
; of the row at EN_T1. In/out A16 I16.
fgen_centre:
    .a16
    .i16
    eor #$FFFF
    sec
    adc #FGEN_ROLL_COLS                 ; COLS - len
    lsr                                 ; / 2
    clc
    adc #FGEN_ROLL_COL0
    adc a:EN_T1
    tay
    rts

; =============================================================================
; the fireworks
; =============================================================================
; fgen_rnd: the next random word (a 16-bit Galois LFSR, eight steps).
; Out: A. In/out A16 I16. Clobbers nothing else.
fgen_rnd:
    .a16
    .i16
    phx
    ldx #8
    lda a:EN_RND
:   lsr
    bcc :+
    eor #$B400
:   dex
    bne :--
    sta a:EN_RND
    plx
    rts

; fgen_fx: a frame of the fireworks — launch, rise, burst, draw (under the
; per-line cap). In/out A16 I16. Clobbers A, X, Y.
fgen_fx:
    .a16
    .i16
    ldx #(FGEN_BANDS * 2 - 2)           ; nothing drawn yet this frame
:   stz a:EN_BAND, x
    dex
    dex
    bpl :-
    lda a:EN_SND
    beq :+
    dec a:EN_SND
:   .a16
    .i16
    dec a:EN_LT
    bne :+
    jsr fgen_launch
:   .a16
    .i16
    ldx #0
@slot:
    .a16
    .i16
    stx a:EN_SI
    lda a:SL_ST, x
    beq @next
    cmp #1
    bne @burst
    jsr fgen_rise
    bra @next
@burst:
    .a16
    .i16
    jsr fgen_burst
@next:
    .a16
    .i16
    ldx a:EN_SI
    inx
    inx
    cpx #(FGEN_SLOTS * 2)
    bcc @slot
    rts

; fgen_launch: a shell into the first free slot of the level's F, from below
; the picture at a random column, on the next burst height's speed, in a
; random palette and burst set. Busy: try again next frame.
fgen_launch:
    .a16
    .i16
    ldx #0
:   lda a:SL_ST, x
    beq @free
    inx
    inx
    cpx a:EN_NF2
    bcc :-
    lda #1
    sta a:EN_LT
    rts
@free:
    .a16
    .i16
    lda a:EN_GAP
    sta a:EN_LT
    lda #1
    sta a:SL_ST, x
    jsr fgen_rnd
    sta a:EN_T0
    and #127
    sta a:EN_T1
    lda a:EN_T0
    xba
    and #31
    clc
    adc a:EN_T1
    adc #44                             ; columns 44..202: a burst stays on
    xba                                 ; the picture (end_fx.py's radii)
    sta a:SL_X, x
    lda #(FGEN_SHELL_Y0 << 8)
    sta a:SL_Y, x
    phx
    ldx a:EN_LANE
    lda f:fgen_lane_ord, x
    and #255
    asl
    tax
    lda f:fgen_lane_v0, x
    plx
    sta a:SL_VY, x
    lda a:EN_LANE
    inc a
    cmp #FGEN_LANES
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:EN_LANE
    ; ---- the palette (GOLD, ICE, ROSE) and the burst set --------------------
    jsr fgen_rnd
    sta a:EN_T0
    and #15
    phx
    tax
    lda f:fgen_mod3, x
    plx
    and #255
    clc
    adc #5                              ; OBJ palettes 5..7
    asl                                 ; the attribute's palette field
    ora #FGEN_PRI
    xba
    ora #FGSH_T_FX                      ; the tiles' first
    sta a:SL_ATTR, x
    lda a:EN_T0
    lsr
    lsr
    lsr
    lsr
    and #15
    phx
    tax
    lda f:fgen_mod6, x
    plx
    and #255
    sta a:EN_T1
    asl
    asl
    asl
    clc
    adc a:EN_T1                         ; set * 9
    asl
    asl                                 ; * 4: a set is FGEN_P (vx, vy) words
    sta a:SL_SET, x
    rts
.assert FGEN_P = 9, error, "fgt_end: fgen_launch multiplies by 9"

; fgen_rise: slot EN_SI's shell climbs and slows; when it has slowed to
; FGEN_SHELL_BURST it bursts. Drawn as one twinkling sprite (its first
; particle's OAM entry; the others stay parked).
fgen_rise:
    .a16
    .i16
    ldx a:EN_SI
    lda a:SL_Y, x
    clc
    adc a:SL_VY, x
    sta a:SL_Y, x
    lda a:SL_VY, x
    clc
    adc #FGEN_SHELL_DECEL
    sta a:SL_VY, x
    cmp #.loword(FGEN_SHELL_BURST)      ; (up: negative; it climbs to the
    bcs fgen_bang                       ; threshold before it could reach 0)
    lda a:SL_X, x
    xba
    and #255
    sta a:EN_X
    lda a:SL_Y, x
    xba
    and #255
    sta a:EN_Y
    lda a:EN_FR                         ; the trail twinkles
    and #2
    beq :+
    lda #(FGEN_T_EMBER - FGEN_T_SHELL)
:   .a16
    .i16
    clc
    adc a:SL_ATTR, x
    sta a:EN_TW
    lda f:fgen_sl_ob, x
    tay
    jmp fgen_put

; fgen_bang: slot EN_SI (X) bursts — FGEN_P particles at the shell, at its
; set's velocities; a burst sound (panned to its column) if none is too near.
fgen_bang:
    .a16
    .i16
    lda #2
    sta a:SL_ST, x
    stz a:SL_AGE, x
    lda a:SL_SET, x
    sta a:EN_T1
    lda f:fgen_sl_pb, x
    tay                                 ; the first particle
    clc
    adc #(FGEN_P * 2)
    sta a:EN_PE
    lda a:SL_X, x
    sta a:EN_T0
    lda a:SL_Y, x
    sta a:EN_T2
    ldx a:EN_T1                         ; the set's first (vx, vy)
@p:
    .a16
    .i16
    lda a:EN_T0
    sta a:PT_X, y
    lda a:EN_T2
    sta a:PT_Y, y
    lda f:fgen_dir, x
    sta a:PT_VX, y
    lda f:fgen_dir + 2, x
    sta a:PT_VY, y
    inx
    inx
    inx
    inx
    iny
    iny
    cpy a:EN_PE
    bcc @p
    lda a:EN_SND
    bne :+
    lda #FGEN_SND_GAP
    sta a:EN_SND
    lda a:EN_T0
    xba
    and #255
    lsr                                 ; the column / 2: TAD's pan 0..127
    tax
    lda #FGEN_SFX
    jsr fgen_sound
:   .a16
    .i16
    ldx a:EN_SI
    jmp fgen_draw                       ; this frame drawn at the burst

; fgen_burst: slot EN_SI's particles move, slow, fall; their tile by the age;
; the slot is freed (its sprites parked) when the burst is over.
fgen_burst:
    .a16
    .i16
    ldx a:EN_SI
    lda a:SL_AGE, x
    inc a
    cmp #FGEN_BURST_T
    bcc :+
    stz a:SL_ST, x                      ; over: free, parked
    lda f:fgen_sl_ob, x
    tay
    ldx #FGEN_P
@park:
    .a16
    .i16
    lda #(240 << 8)
    sta a:ES_OAM_SHADOW + 0, y
    iny
    iny
    iny
    iny
    dex
    bne @park
    rts
:   .a16
    .i16
    sta a:SL_AGE, x
    and #(FGEN_DRAG_EVERY - 1)
    sta a:EN_DRAG                       ; 0: drag this frame
    lda f:fgen_sl_pb, x
    tay
    clc
    adc #(FGEN_P * 2)
    sta a:EN_PE
@p:
    .a16
    .i16
    lda a:EN_DRAG
    bne @move
    lda a:PT_VX, y                      ; v -= v / 4 (arithmetic)
    cmp #$8000
    ror
    cmp #$8000
    ror
    eor #$FFFF
    sec
    adc a:PT_VX, y
    sta a:PT_VX, y
    lda a:PT_VY, y
    cmp #$8000
    ror
    cmp #$8000
    ror
    eor #$FFFF
    sec
    adc a:PT_VY, y
    sta a:PT_VY, y
@move:
    .a16
    .i16
    lda a:PT_VY, y
    clc
    adc #FGEN_GRAVITY
    sta a:PT_VY, y
    clc
    adc a:PT_Y, y
    sta a:PT_Y, y
    lda a:PT_X, y
    clc
    adc a:PT_VX, y
    sta a:PT_X, y
    iny
    iny
    cpy a:EN_PE
    bcc @p
    ; fall through: draw them
; fgen_draw: slot X's particles at their tile for the slot's age.
fgen_draw:
    .a16
    .i16
    lda a:SL_AGE, x
    phx
    tax
    lda f:fgen_stage, x
    and #255
    plx
    clc
    adc a:SL_ATTR, x
    sta a:EN_TW
    lda f:fgen_sl_pb, x
    sta a:EN_T2                         ; the particle
    clc
    adc #(FGEN_P * 2)
    sta a:EN_PE
    lda f:fgen_sl_ob, x
    tay                                 ; its OAM entry
@d:
    .a16
    .i16
    ldx a:EN_T2
    lda a:PT_X, x
    xba
    and #255
    sta a:EN_X
    lda a:PT_Y, x
    xba
    and #255
    sta a:EN_Y
    jsr fgen_put
    iny
    iny
    iny
    iny
    inx
    inx
    stx a:EN_T2
    cpx a:EN_PE
    bcc @d
    rts

; fgen_put: one 8x8 at OAM byte Y, centred on (EN_X, EN_Y) (pixel 3, 3 of the
; tile), tile word EN_TW — or parked if it would leave the picture, or take
; either 8-line band it touches past FGEN_BAND_MAX.
; In/out A16 I16. Keeps X, Y.
fgen_put:
    .a16
    .i16
    lda a:EN_Y
    sec
    sbc #3
    cmp #(224 - 8)                      ; its top on lines 0..215 (a wrapped
    bcs @park                           ; negative is large)
    sta a:EN_TOP
    lda a:EN_X
    sec
    sbc #3
    cmp #248                            ; ...its left edge on 0..247
    bcs @park
    sta a:EN_T1
    phx
    lda a:EN_TOP
    lsr
    lsr
    and #$FFFE                          ; band (top / 8) * 2
    tax
    lda a:EN_BAND, x
    cmp #FGEN_BAND_MAX
    bcs @full
    lda a:EN_BAND + 2, x
    cmp #FGEN_BAND_MAX
    bcs @full
    inc a:EN_BAND, x
    inc a:EN_BAND + 2, x
    plx
    lda a:EN_TOP
    xba
    ora a:EN_T1
    sta a:ES_OAM_SHADOW + 0, y
    lda a:EN_TW
    sta a:ES_OAM_SHADOW + 2, y
    rts
@full:
    .a16
    .i16
    plx
@park:
    .a16
    .i16
    lda #(240 << 8)
    sta a:ES_OAM_SHADOW + 0, y
    rts
.assert (224 - 8 - 1) / 8 + 1 < FGEN_BANDS, error, "fgt_end: a sprite's second band is past the table"

.popseg

; --- thunks: bank $80 routines for the far code above, each behind a jsr — the
; same registers, widths and flags in and out; the contracts are the routines'.
fgsc_box_l:
    .a16
    .i16
    jsr fgsc_box
    rtl
fgsh_set_l:
    .a16
    .i16
    jsr fgsh_set
    rtl
menu_goto_l:
    .a16
    .i16
    jsr menu_goto
    rtl
fgen_sfx_l:
    .a8
    .i16
    jsr ::Tad_QueuePannedSoundEffect
    rtl
