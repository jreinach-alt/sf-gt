; =============================================================================
; menu_music.asm — SUPERFORGE GT: the music test (a DEBUG session's page)
; =============================================================================
; Scene-scoped: included at the end of the menu's scope (scenes/menu.asm), so
; the menu's page machine, its constants and its thunks are in reach.
;
; A DEBUG session's HOME (the title's code, scenes/title.asm) has one more
; item, MUSIC TEST, in the row under SAVE's (which reads DEBUG MODE, greyed,
; and the cursor steps over it). Outside a DEBUG session HOME is as it was:
; mt_home_item_far draws nothing and home_count is SAVE's. The page (MP_MUSIC)
; is on HOME's backdrop, in HOME's panels (a text repaint, no reload), and
; lists every piece of music in the game, one at a time:
;
;   row  2   MUSIC TEST                     (the page title; credits right)
;   row  6   NO. 05 /39                     (the piece's number, gold)
;   row  9   RACE                           (what it is ...)
;   row 11   GRAND CIRCUIT                  (... and its circuit, if a race's)
;   row 15   PLAYING                        (STOPPED dim / LOADING gold /
;                                            PLAYING green; when the music
;                                            sounding is another piece, its
;                                            number after the word)
;   rows 23-25  the controls
;
; The pieces (MT_N): TITLE, GARAGE, RESULTS; every race song; every race
; song's WIN sting; every race song's LOSE sting. The race songs are in the
; order of the circuits that play them (fgt_track_names), each shown under its
; circuit's name, then any race song no circuit plays under its own name
; (FGT_MT_EXTRA_NAME): the generated FGT_MT_RACE<i>_SONG / _LAYOUT rows
; (tools/fgt/gen_game_data.py MT_RACE). A race bank holds its own `win` and
; `lose` under the ids the game queues (assets/fgt_audio/README.md "Sample
; banks"), so a sting is played by loading its race song's bank and then the
; id.
;
; LEFT / RIGHT step through the pieces, round at each end. A plays the piece
; (again: restarts it). B stops the music; with nothing playing, B goes back
; to HOME and HOME's music (garage, in the menu's bank) is asked for as the
; game asks for it on the way home from a race: US_SONG_NEXT, and a blanked
; reload when the bank differs, so the bank reloads under the LOADING card
; (scenes/menu.asm tick, mn_card_arm / mn_card_tick). Nothing is written to the
; battery.
;
; PLAYING. The music is loaded by the game's own calls: the bank byte the
; loader reads (ES_TAD_BANKS, as the power-on sets it) and
; Tad_ReloadCommonAudioData when the piece's bank is not the one loaded, then
; Tad_LoadSong. A request waits while the loader is busy (US_MTPEND), so a
; load is never cut into. The status line is the driver's state, read each
; frame: LOADING while the loader runs (or a request waits), PLAYING while
; TAD says a song plays (Tad_IsSongPlaying, the song not the blank one),
; STOPPED otherwise.
;
; Every piece loops. The songs have their own loop points. The WIN and LOSE
; stings have none (at the race flag they play once, and their bank data is
; the race's), so the page plays a sting again once it is over: from the
; frame the driver plays it, its length plus half a second (the closing rest
; and echo die away), in frames of picture from the table the bank tool
; writes from the compiled songs (assets/fgt_audio/banks_export/
; fgt_sting_frames.inc: one count per console, sting and bank), then
; Tad_LoadSong again (US_MTARM, US_MTWAIT). TAD tells the S-CPU nothing of
; a song's end (the APU ports carry the command acknowledgement and the
; effect ids), so the count is the way. The replay's load reads PLAYING
; (US_MTLOOP): to the ear the piece never stopped. B stops it as any other.
;
; Effects: the menu's move and back sounds only (menu_move, menu_back: every
; bank holds them, front and race alike); none is queued while the loader
; runs (the driver would hold it until the song starts).
;
; Everything is in the far code bank (FARCODE, $FE), entered by jsl from the
; menu's hooks (menu_page_enter, tick, home_item); DB is 0: work RAM below
; $2000 is read with absolute addresses, this bank's tables with long ones.
; The bank-$80 routines it needs are behind the thunks at the end of this
; file.

MT_NR      = ::FGT_N_RACE_SONGS         ; the race songs (each with a WIN, a LOSE)
MT_N       = 3 + 3 * MT_NR              ; the pieces
MT_STOP    = $FF                        ; US_MTPEND: stop the music
MTS_STOPPED = 0                         ; the status line (mt_status)
MTS_LOADING = 1
MTS_PLAYING = 2
MTK_TITLE   = 0                         ; a piece's kind (mt_kind)
MTK_GARAGE  = 1
MTK_RESULTS = 2
MTK_RACE    = 3                         ; (from here on: a circuit's)
MTK_WIN     = 4
MTK_LOSE    = 5

MT_TITLE_CELL = 2 * 32 + 3              ; (menu_draw's page title cell)
MT_NO_CELL    = 6 * 32 + ML_COL         ; "NO."
MT_NUM_CELL   = MT_NO_CELL + 4          ; the number (two digits)
MT_OF_CELL    = MT_NO_CELL + 7          ; "/21"
MT_KIND_CELL  = 9 * 32 + ML_COL
MT_CIRC_CELL  = 11 * 32 + ML_COL
MT_STAT_CELL  = 15 * 32 + ML_COL
MT_STAT_W     = ML_RIGHT - ML_COL + 1   ; the status row's cells (cleared)
MT_HINT_CELL  = (MD_ROW + 1) * 32 + MD_COL
.assert MT_N <= 99, error, "menu_music: the number is two digits"
.assert US_MTPEND < (1 << 13) && US_MTPLAY < (1 << 13) && US_MTSTAT < (1 << 13), error, "menu_music: the state left the low-RAM mirror"
.assert US_MTARM < (1 << 13) && US_MTWAIT < (1 << 13) && US_MTLOOP < (1 << 13), error, "menu_music: the state left the low-RAM mirror"

; (new tracks, the music fold) the pieces are the SONGS: every race song in
; the ROM, each named by the circuit that plays it (mt_rlay: a layout of that
; circuit, whose fgt_track_names entry is its name), or by FGT_MT_EXTRA_NAME
; if no circuit plays it (mt_rlay $FF)
.assert MT_NR >= 1 && MT_NR <= 32, error, "menu_music: mt_circ's race slots"

.pushseg
.segment "FARCODE"

; --- the pieces: kind and circuit -----------------------------------------
mt_kind:  .byte MTK_TITLE, MTK_GARAGE, MTK_RESULTS
          .res MT_NR, MTK_RACE
          .res MT_NR, MTK_WIN
          .res MT_NR, MTK_LOSE
.assert * - mt_kind = MT_N, error, "menu_music: mt_kind is not one a piece"
; a race, WIN or LOSE piece's race slot (mt_rsong / mt_rlay)
mt_circ:  .byte 0, 0, 0
.repeat 3
    .repeat MT_NR, RI
          .byte RI
    .endrepeat
.endrepeat
.assert * - mt_circ = MT_N, error, "menu_music: mt_circ is not one a piece"
; per race slot: the race song (the TAD song, whose home bank is the bank its
; WIN and LOSE play in) and the layout whose name it is shown under ($FF: none)
mt_rsong:
.repeat MT_NR, RI
    .byte .ident(.sprintf("FGT_MT_RSONG%d", RI))   ; (main.asm)
.endrepeat
mt_rlay:
.repeat MT_NR, RI
    .byte .ident(.sprintf("FGT_MT_RACE%d_LAYOUT", RI))
.endrepeat
mt_fsong: .byte Song::title, Song::garage, Song::results   ; MTK_TITLE..RESULTS

; --- the stings' replay counts (the bank tool's, from the compiled songs) --
; TICK: ok — frames of picture, one table per console
mt_sting_frames:
    .include "fgt_sting_frames.inc"
.assert * - mt_sting_frames = 8 * FGT_STING_BANKS, error, "menu_music: fgt_sting_frames.inc is not a word a console, sting and bank"
MT_STING_LOSE = 2 * FGT_STING_BANKS     ; a byte offset: LOSE's words
MT_STING_PAL  = 4 * FGT_STING_BANKS     ; ...and the PAL console's
.assert FGT_STING_BANKS <= 16, error, "menu_music: one word a bank, as the loader's tables (16 banks at most)"

; --- strings (this bank; written a character at a time by mt_puts) --------
mt_strs:
mt_s_item:    .asciiz "MUSIC TEST"
mt_s_no:      .asciiz "NO."
mt_s_of:      .asciiz .sprintf("/%d", MT_N)
mt_s_title:   .asciiz "TITLE"
mt_s_garage:  .asciiz "GARAGE"
mt_s_results: .asciiz "RESULTS"
mt_s_race:    .asciiz "RACE"
mt_s_win:     .asciiz "WIN"
mt_s_lose:    .asciiz "LOSE"
mt_s_extra:   .asciiz FGT_MT_EXTRA_NAME     ; a race song no circuit plays ("": none)
mt_s_stopped: .asciiz "STOPPED"
mt_s_loading: .asciiz "LOADING"
mt_s_playing: .asciiz "PLAYING"
mt_s_h1:      .asciiz "LEFT / RIGHT: CHOOSE"
mt_s_h2:      .asciiz "A: PLAY   B: STOP"
mt_s_h3:      .asciiz "B WHEN STOPPED: BACK"
; each string's offset in mt_strs (mt_puts reads it there, long)
MTX_ITEM    = mt_s_item - mt_strs
MTX_NO      = mt_s_no - mt_strs
MTX_OF      = mt_s_of - mt_strs
MTX_TITLE   = mt_s_title - mt_strs
MTX_GARAGE  = mt_s_garage - mt_strs
MTX_RESULTS = mt_s_results - mt_strs
MTX_RACE    = mt_s_race - mt_strs
MTX_WIN     = mt_s_win - mt_strs
MTX_LOSE    = mt_s_lose - mt_strs
MTX_EXTRA   = mt_s_extra - mt_strs
MTX_STOPPED = mt_s_stopped - mt_strs
MTX_LOADING = mt_s_loading - mt_strs
MTX_PLAYING = mt_s_playing - mt_strs
MTX_H1      = mt_s_h1 - mt_strs
MTX_H2      = mt_s_h2 - mt_strs
MTX_H3      = mt_s_h3 - mt_strs
.assert MTX_H3 < 256, error, "menu_music: the strings outgrew the byte offsets"
mt_kind_s:    .byte MTX_TITLE, MTX_GARAGE, MTX_RESULTS, MTX_RACE, MTX_WIN, MTX_LOSE
mt_stat_s:    .byte MTX_STOPPED, MTX_LOADING, MTX_PLAYING
.assert MTS_STOPPED = 0 && MTS_LOADING = 1 && MTS_PLAYING = 2, error, "menu_music: mt_stat_s / mt_stat_a are indexed by the status"
mt_stat_a:    .word MT_DIM, MT_GOLD, MT_GREEN

; mt_puts: the string at mt_strs + X, from cell Y; Y = the cell after.
; In/out A16 I16. Clobbers A, X.
mt_puts:
    .a16
    .i16
    lda f:mt_strs, x
    and #255
    beq @done
    phx
    tyx
    jsl ::fgtt_putc_l
    txy
    plx
    inx
    bra mt_puts
@done:
    .a16
    .i16
    rts

; mt_two: A = 0..99 -> two digits at cell X; X = the cell after.
; In/out A16 I16. Clobbers A, Y.
; WIDTH-RISK: the pha / pla pair is in A16 (two bytes each).
mt_two:
    .a16
    .i16
    ldy #0
@tens:
    .a16
    .i16
    cmp #10
    bcc @units
    sbc #10
    iny
    bra @tens
@units:
    .a16
    .i16
    pha
    tya
    clc
    adc #'0'
    jsl ::fgtt_putc_l
    pla
    clc
    adc #'0'
    jsl ::fgtt_putc_l
    rts

; mt_ids: X = a piece (0..MT_N-1) -> A = its song id, Y = the song whose home
; bank (Tad_SongBank) is the bank the piece plays in: the song itself, or
; for a sting its race song. In/out A16 I16. Clobbers X.
; WIDTH-RISK: the pha / pla pair is in A16 (two bytes each).
mt_ids:
    .a16
    .i16
    lda f:mt_kind, x
    and #255
    cmp #MTK_RACE
    bcs @circ
    tax
    lda f:mt_fsong, x
    and #255
    tay
    rts
@circ:
    .a16
    .i16
    pha                                 ; the kind
    lda f:mt_circ, x
    and #255
    tax
    lda f:mt_rsong, x                   ; the race song
    and #255
    tay
    pla
    cmp #MTK_WIN
    bcs @sting
    tya                                 ; MTK_RACE: that song
    rts
@sting:
    .a16
    .i16
    bne @lose
    lda #Song::win                      ; (the bank's own: its circuit's)
    rts
@lose:
    .a16
    .i16
    lda #Song::lose
    rts

; mt_status: A = the status line's (MTS_*), from the driver. In/out A16 I16.
; Clobbers A (and N, Z, C).
mt_status:
    .a16
    .i16
    lda a:US_MTLOOP
    bne @playing                        ; a sting's replay loading
    lda a:US_MTPEND
    beq @drv
    cmp #MT_STOP
    bne @loading                        ; a piece waiting for the loader
@drv:
    .a16
    .i16
    sep #$20
    .a8
    jsl mt_getsong_l                    ; the song last asked for
    beq @stopped                        ; (the blank song: stopped)
    jsl mt_loaded_l
    bcc @loading8                       ; the loader is still at it
    jsl mt_playing_l
    bcc @stopped
    rep #$20
    .a16
@playing:
    .a16
    .i16
    lda #MTS_PLAYING
    rts
@stopped:
    .a8
    .i16
    rep #$20
    .a16
    lda #MTS_STOPPED
    rts
@loading8:
    .a8
    .i16
    rep #$20
    .a16
@loading:
    .a16
    .i16
    lda #MTS_LOADING
    rts

; mt_issue: A = a request (US_MTPEND: a piece + 1, or MT_STOP) given to the
; driver, which is not loading. A piece: its bank first, if not the one
; loaded (the bank byte, Tad_ReloadCommonAudioData), then Tad_LoadSong — a
; piece already playing starts again. MT_STOP: the blank song.
; In/out A16 I16. Clobbers A, X, Y.
; WIDTH-RISK: the pha / pla pair is in A16 (two bytes each), the A8 window
; between them balanced.
mt_issue:
    .a16
    .i16
    cmp #MT_STOP
    bne @piece
    stz a:US_MTPLAY
    stz a:US_MTARM
    stz a:US_MTWAIT
    stz a:US_MTLOOP
    sep #$20
    .a8
    lda #Song::BLANK
    jsl mt_load_l
    rep #$20
    .a16
    rts
@piece:
    .a16
    .i16
    sta a:US_MTPLAY
    dec a
    tax
    jsr mt_ids                          ; A = the song, Y = its bank's song
    pha
    tyx
    sep #$20
    .a8
    lda f:::Tad_SongBank, x             ; the piece's bank
    cmp f:ES_TAD_BANKS_LONG
    beq @same
    sta f:ES_TAD_BANKS_LONG             ; (what LoadAudioData reads)
    jsl mt_reload_l
@same:
    .a8
    .i16
    rep #$20
    .a16
    pla
    sep #$20
    .a8
    jsl mt_load_l
    rep #$20
    .a16
    jsr mt_arm
    sta a:US_MTARM
    stz a:US_MTWAIT
    rts

; mt_arm: A = the replay count of the piece asked for (US_MTPLAY, its bank
; the one ES_TAD_BANKS names): a sting's frames from fgt_sting_frames.inc
; for this console, else 0. In/out A16 I16. Clobbers A, X.
mt_arm:
    .a16
    .i16
    ldx a:US_MTPLAY
    lda f:mt_kind - 1, x                ; (the piece + 1)
    and #255
    cmp #MTK_WIN
    bcc @none
    beq :+
    lda #MT_STING_LOSE
    bra :++
:   .a16
    .i16
    lda #0
:   .a16
    .i16
    sta a:US_MT0
    lda z:ES_RGN_PAL
    and #255
    beq :+
    lda #MT_STING_PAL
    clc
    adc a:US_MT0
    sta a:US_MT0
:   .a16
    .i16
    lda f:ES_TAD_BANKS_LONG
    and #255
    asl a
    clc
    adc a:US_MT0                        ; (the bank's word: added, the bases
    tax                                 ; being 2 x FGT_STING_BANKS apart)
    lda f:mt_sting_frames, x
    rts
@none:
    .a16
    .i16
    lda #0
    rts

; mt_find: the piece the driver was last asked for, in the bank loaded.
; Carry set: A = the piece; clear: none. In/out A16 I16. Clobbers A, X, Y,
; US_MT0..US_MT2.
mt_find:
    .a16
    .i16
    sep #$20
    .a8
    jsl mt_getsong_l
    rep #$20
    .a16
    and #255
    sta z:US_MT0
    sep #$20
    .a8
    lda f:ES_TAD_BANKS_LONG
    rep #$20
    .a16
    and #255
    sta z:US_MT1
    lda #(MT_N - 1)
    sta z:US_MT2
@try:
    .a16
    .i16
    ldx z:US_MT2
    jsr mt_ids
    cmp z:US_MT0
    bne @next
    tyx
    lda f:::Tad_SongBank, x
    and #255
    cmp z:US_MT1
    bne @next
    lda z:US_MT2
    sec
    rts
@next:
    .a16
    .i16
    dec z:US_MT2
    bpl @try
    clc
    rts

; mt_blip: sound effect A (centred), unless the loader runs. In/out A16 I16.
; Clobbers A, X.
mt_blip:
    .a16
    .i16
    sta z:US_MT2
    jsr mt_status
    cmp #MTS_LOADING
    beq @no
    lda z:US_MT2
    jsl mt_sfx_l
@no:
    .a16
    .i16
    rts

; mt_credits: the credits line, as menu_draw draws it (the purse's eight BCD
; digits, leading zeros blank, the last at column 29). In/out A16 I16.
; Clobbers A, X, US_MT1, US_MBCD; FGTT_ATTR left white.
mt_credits:
    .a16
    .i16
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda #FGT_FONT_CREDITS
    ldx #(2 * 32 + 20)
    jsl ::fgtt_putc_l
    lda a:US_SAV + SV_CREDITS + 0
    sta z:US_MBCD + 0
    lda a:US_SAV + SV_CREDITS + 2
    sta z:US_MBCD + 2
    lda #8
    sta z:US_MT1                        ; digits left
    ldx #(2 * 32 + 29)
@d:
    .a16
    .i16
    lda z:US_MBCD + 0
    and #15
    clc
    adc #'0'
    jsl ::fgtt_putc_l
    dex
    dex                                 ; (putc stepped right; go one left)
    .repeat 4
        lsr z:US_MBCD + 2
        ror z:US_MBCD + 0
    .endrepeat
    dec z:US_MT1
    beq @out
    lda z:US_MBCD + 0
    ora z:US_MBCD + 2
    bne @d
@out:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    rts

; mt_draw: the whole page's text. In/out A16 I16. Clobbers A, X, Y, US_MT*.
mt_draw:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    jsl mt_clear_l
    ldx #MTX_ITEM
    ldy #MT_TITLE_CELL
    jsr mt_puts
    jsr mt_credits
    ; ---- the number --------------------------------------------------------
    lda #MT_DIM
    sta z:FGTT_ATTR
    ldx #MTX_NO
    ldy #MT_NO_CELL
    jsr mt_puts
    ldx #MTX_OF
    ldy #MT_OF_CELL
    jsr mt_puts
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda z:US_MCUR
    inc a
    ldx #MT_NUM_CELL
    jsr mt_two
    ; ---- the name: what it is, and its circuit -----------------------------
    lda #MT_WHITE
    sta z:FGTT_ATTR
    ldx z:US_MCUR
    lda f:mt_kind, x
    and #255
    tax
    lda f:mt_kind_s, x
    and #255
    tax
    ldy #MT_KIND_CELL
    jsr mt_puts
    ldx z:US_MCUR
    lda f:mt_kind, x
    and #255
    cmp #MTK_RACE
    bcc @hints
    lda f:mt_circ, x
    and #255
    tax
    lda f:mt_rlay, x
    and #255
    cmp #$FF
    beq @extra
    asl
    tax
    lda f:::fgt_track_names, x          ; (a bank-0 string: fgtt_puts reads it)
    tay
    ldx #MT_CIRC_CELL
    jsl ::fgtt_puts_l
    bra @hints
@extra:
    .a16
    .i16
    ldx #MTX_EXTRA                      ; a race song no circuit plays
    ldy #MT_CIRC_CELL
    jsr mt_puts
@hints:
    .a16
    .i16
    ldx #MTX_H1
    ldy #MT_HINT_CELL
    jsr mt_puts
    ldx #MTX_H2
    ldy #(MT_HINT_CELL + 32)
    jsr mt_puts
    ldx #MTX_H3
    ldy #(MT_HINT_CELL + 64)
    jsr mt_puts
    lda #$FFFF                          ; the status line: drawn now
    sta a:US_MTSTAT
    jmp mt_stat_draw

; mt_stat_draw: the status line, if it changed: the word (in its colour) and,
; when the music sounding is another piece than the cursor's, its number.
; In/out A16 I16. Clobbers A, X, Y, US_MT0, US_MT1.
mt_stat_draw:
    .a16
    .i16
    jsr mt_status
    sta z:US_MT0
    stz z:US_MT1
    cmp #MTS_STOPPED
    beq @key
    lda a:US_MTPLAY
    beq @key
    dec a
    cmp z:US_MCUR
    beq @key
    inc a
    sta z:US_MT1                        ; the piece sounding's number
@key:
    .a16
    .i16
    lda z:US_MT1
    xba
    ora z:US_MT0
    cmp a:US_MTSTAT
    bne :+
    rts
:   .a16
    .i16
    sta a:US_MTSTAT
    lda #MT_WHITE
    sta z:FGTT_ATTR
    ldx #MT_STAT_CELL
    ldy #MT_STAT_W
@blank:
    .a16
    .i16
    lda #' '
    jsl ::fgtt_putc_l
    dey
    bne @blank
    ldx z:US_MT0
    lda f:mt_stat_s, x
    and #255
    pha                                 ; WIDTH-RISK: pha / plx both
    txa                                 ; 16-bit (A16 I16): two bytes each
    asl
    tax
    lda f:mt_stat_a, x
    sta z:FGTT_ATTR
    plx
    ldy #MT_STAT_CELL
    jsr mt_puts
    lda z:US_MT1
    beq @out
    tyx
    inx                                 ; (a space)
    jsr mt_two
@out:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    rts

; CONTRACT mt_home_item_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_MI, US_MCELL, US_MCUR (menu_draw's list loop, HOME), US_CODE
;   out:      carry set: MUSIC TEST drawn (a DEBUG session, item HOME_SAVE) a
;             row lower, with the cursor's '>' if it is on it; clear: nothing
;             drawn (home_item draws the item)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  called by home_item, the item's FGTT_ATTR set by the loop
;   tail:     rtl
; mt_home_item_far: HOME's item HOME_SAVE in a DEBUG session is MUSIC TEST,
; in the row under SAVE's (home_page writes DEBUG MODE, greyed, in SAVE's).
; The loop put the cursor's '>' in SAVE's row: it moves down with the item.
mt_home_item_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "mt_home_item_far"
    sep #$20
    .a8
    lda f:US_CODE_LONG
    rep #$20                            ; (keeps Z: US_CODE is one byte)
    .a16
    beq @no
    lda z:US_MI
    cmp #HOME_SAVE
    bne @no
    ldx z:US_MCELL
    dex
    lda #' '                            ; (the loop's '>', if it put one)
    jsl ::fgtt_putc_l
    lda z:US_MI
    cmp z:US_MCUR
    bne @text
    lda z:US_MCELL
    clc
    adc #(2 * 32 - 1)
    tax
    lda #'>'
    jsl ::fgtt_putc_l
@text:
    .a16
    .i16
    lda z:US_MCELL
    clc
    adc #(2 * 32)
    tay
    ldx #MTX_ITEM
    jsr mt_puts
    sec
    rtl
@no:
    .a16
    .i16
    clc
    rtl

; CONTRACT mt_enter_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the driver's song and bank
;   out:      the page drawn; the cursor on the piece sounding (HOME's song),
;             else on the first; no car on the turntable, no bars
;   clobbers: A, X, Y, N, Z, C
;   assumes:  menu_page_enter on MP_MUSIC (US_MCUR nought)
;   tail:     rtl
mt_enter_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "mt_enter_far"
    stz a:US_MTPEND
    stz a:US_MTPLAY
    stz a:US_MTARM
    stz a:US_MTWAIT
    stz a:US_MTLOOP
    jsr mt_find
    bcc :+
    sta z:US_MCUR
    inc a
    sta a:US_MTPLAY
:   .a16
    .i16
    lda #FGSH_NONE                      ; the turntable empty, no badge
    tax
    jsl mt_show_l
    jsl mt_bars_l
    jsr mt_draw
    rtl

; CONTRACT mt_tick_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       ES_INP_PRESS, the page's state, the driver's
;   out:      a frame of the page: the cursor, a request given to the driver
;             once its loader is free, the status line; or the way home
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  the menu's tick on MP_MUSIC, not during a blanked reload
;   tail:     rtl
mt_tick_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "mt_tick_far"
    lda z:ES_INP_PRESS
    bit #JOY_LEFT
    bne @left
    bit #JOY_RIGHT
    bne @right
    bit #JOY_A
    bne @play
    bit #JOY_B
    bne @b
    bra @run
@left:
    .a16
    .i16
    lda z:US_MCUR
    bne :+
    lda #MT_N                           ; (round from the first to the last)
:   .a16
    .i16
    dec a
    bra @moved
@right:
    .a16
    .i16
    lda z:US_MCUR
    inc a
    cmp #MT_N
    bcc @moved
    lda #0                              ; (round from the last to the first)
@moved:
    .a16
    .i16
    sta z:US_MCUR
    lda #SFX::menu_move
    jsr mt_blip
    jsr mt_draw
    bra @run
@play:
    .a16
    .i16
    stz a:US_MTLOOP                     ; (a press is no replay: LOADING)
    lda z:US_MCUR
    inc a
    sta a:US_MTPEND
    bra @run
@b:
    .a16
    .i16
    jsr mt_status
    cmp #MTS_STOPPED
    bne @stop
    lda a:US_MTPEND
    bne @stop
    ; nothing playing and nothing asked for: HOME, and HOME's music — the
    ; menu's song asked for as RESULTS' CONTINUE asks for it, through the
    ; music's fade (main.asm fgt_music_tick), and, when another bank is in
    ; the audio CPU, a blanked reload: the menu's tick runs the bank's
    ; reload under the LOADING card (scenes/menu.asm mn_card_arm)
    lda #SFX::menu_back
    jsr mt_blip
    stz a:US_MTPLAY
    sep #$20
    .a8
    lda #(Song::garage + 1)
    sta f:US_SONG_NEXT_LONG
    lda f:::Tad_SongBank + Song::garage
    cmp f:ES_TAD_BANKS_LONG
    rep #$20                            ; (keeps Z)
    .a16
    beq :+
    lda #$FF                            ; another bank: a blanked reload,
    sta z:US_MBG                        ; though the backdrop is the same
:   .a16
    .i16
    lda #MP_HOME
    jsl mt_goto_l
    rtl
@stop:
    .a16
    .i16
    stz a:US_MTLOOP
    lda #MT_STOP
    sta a:US_MTPEND
@run:
    .a16
    .i16
    ; ---- a request, once the loader is free --------------------------------
    lda a:US_MTPEND
    beq @shown
    sep #$20
    .a8
    jsl mt_loaded_l
    rep #$20                            ; (keeps C)
    .a16
    bcc @shown
    lda a:US_MTPEND
    stz a:US_MTPEND
    jsr mt_issue
@shown:
    .a16
    .i16
    ; ---- a sting: its count from the frame the driver plays it, then the
    ; replay asked for (a request the player made first wins) ---------------
    ; TICK: ok — frames of picture, the count's table is per console
    lda a:US_MTARM
    beq @count
    sep #$20
    .a8
    jsl mt_loaded_l
    bcc @armed8
    jsl mt_playing_l
    bcc @armed8
    rep #$20
    .a16
    lda a:US_MTARM
    sta a:US_MTWAIT
    stz a:US_MTARM
    stz a:US_MTLOOP                     ; (the replay plays: the driver's word again)
    bra @drawn
@armed8:
    .a8
    .i16
    rep #$20
    .a16
    bra @drawn
@count:
    .a16
    .i16
    lda a:US_MTWAIT
    beq @drawn
    dec a
    sta a:US_MTWAIT
    bne @drawn
    lda a:US_MTPEND
    bne @drawn
    lda a:US_MTPLAY
    beq @drawn
    sta a:US_MTPEND                     ; issued next frame: the loader is free
    lda #1
    sta a:US_MTLOOP
@drawn:
    .a16
    .i16
    jsr mt_stat_draw
    rtl

.popseg

; --- thunks: bank $80 routines for the far code above, each behind a jsr — the
; same registers, widths and flags in and out; the contracts are the routines'.
; (NEW DRIVER's far code, scenes/menu.asm name_*_far, uses mt_show_l,
; mt_goto_l, mt_sfx_l and mt_bars_l too.)
mt_show_l:
    .a16
    .i16
    jsr fgsh_set
    rtl
mt_goto_l:
    .a16
    .i16
    jsr menu_goto
    rtl
mt_sfx_l:
    .a16
    .i16
    jsr menu_sfx
    rtl
mt_clear_l:
    .a16
    .i16
    jsr ::fgtt_clear
    rtl
mt_bars_l:
    .a16
    .i16
    jsr fgsc_bars_hide
    rtl
mt_getsong_l:
    .a8
    .i16
    jsr ::Tad_GetSong
    rtl
mt_loaded_l:
    .a8
    .i16
    jsr ::Tad_IsSongLoaded
    rtl
mt_playing_l:
    .a8
    .i16
    jsr ::Tad_IsSongPlaying
    rtl
mt_load_l:
    .a8
    .i16
    jsr ::Tad_LoadSong
    rtl
mt_reload_l:
    .a8
    .i16
    jsr ::Tad_ReloadCommonAudioData
    rtl
