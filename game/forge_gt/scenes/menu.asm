; =============================================================================
; scenes/menu.asm — SUPERFORGE GT: the front end (the career)
; =============================================================================
; One scene, several PAGES (US_PAGE): home, garage, dealer, tune shop, events,
; results. A page is text on the BG3 surface over a backdrop image and one
; fixed panel layout; pages that share a backdrop change with a text repaint,
; pages that do not go through a blanked reload (fade out, reload, fade in).
; The scene opens on DRIVERS (whose career: one of the battery's three, or a
; new one, which asks for three initials first); OPTIONS hangs off HOME. In a
; DEBUG session (the title's code) it opens on HOME instead, on a debug career
; made in work RAM (mn_debug_enter): DRIVERS and NEW DRIVER are never shown.
;
; Every page is a LIST plus a DETAIL strip, described by four routines in the
; mp_* tables: how many items, draw item i, draw the detail for the selected
; item, act on A. The career's state is the save block (US_SAV, mirrored to
; battery RAM by fgt_save).
.scope menu
    .include "engine_state_menu.inc"
    .include "fgt_screen.asm"
    .include "fgt_screen_card.asm"      ; the LOADING card (a bank's reload)
FGTB_ROLL = 1                           ; (fgt_text_bg: the ending's roll in VBlank)
    .include "fgt_text_bg.asm"
    .include "fgt_show.asm"

MP_HOME    = 0
MP_GARAGE  = 1
MP_DEALER  = 2
MP_SHOP    = 3
MP_EVENTS  = 4
MP_RESULTS = 5
MP_FILE    = 6
MP_NAME    = 7
MP_OPTIONS = 8
MP_COUNT   = 9                          ; the pages of the lists (the tables below)
MP_END     = 9                          ; the ending (engine/features/fgt_end):
                                        ; a page of its own, past the tables but
                                        ; mp_bg's — every other hook hands it to
                                        ; the far code (fgen_*_far)
MP_MUSIC   = 10                         ; the music test (a DEBUG session's,
                                        ; from HOME: game/forge_gt/menu_music.asm):
                                        ; a page of its own like the ending, its
                                        ; hooks the far code's (mt_*_far)
.assert MP_MUSIC = MP_END + 1, error, "menu: the music test is the page after the ending"
.assert MP_RESULTS = ::FGT_PAGE_RESULTS && MP_FILE = ::FGT_PAGE_FILE && MP_EVENTS = ::FGT_PAGE_EVENTS, error, "menu: forge_gt.inc's page ids are stale"

; --- the list's geometry, in text cells --------------------------------------
ML_ROW0    = 6                          ; first item's row
ML_COL     = 16                         ; item text column (14 characters fit)
ML_VISIBLE = 7                          ; items shown (two rows apiece)
ML_RIGHT   = 29                         ; last column inside the list panel
MD_ROW     = 22                         ; the detail strip's first row
MD_COL     = 2
MN_FITS_ROW = 9                         ; the tune shop's "FITS" caption, left of
MN_FITS_COL = 1                         ; the four small class badges (fgt_show)
MD_BARS    = 18                         ; the stat labels' column (the bars
                                        ; follow at fgt_screen's FGSC_BAR_COL)
.assert MD_ROW = FGSC_BAR_ROW && MD_BARS + 4 = FGSC_BAR_COL, error, "menu: the stat labels and fgt_screen's bars are not on the same rows"
.assert US_MLV + 10 <= (1 << 13) && US_MKG < (1 << 13), error, "menu: the preview levels left the low-RAM mirror"
.assert US_MCAP + 10 <= (1 << 13) && US_MFIT < (1 << 13), error, "menu: the ceilings left the low-RAM mirror"
.assert US_MGB < (1 << 13) && US_LVGB < (1 << 13) && US_LVFIN < (1 << 13), error, "menu: the gearbox slots left the low-RAM mirror"

; text colour sets (the tile word's palette field) + priority
MT_WHITE = (FGT_TEXT_WHITE << 10) | (1 << 13)
MT_GOLD  = (FGT_TEXT_GOLD << 10) | (1 << 13)
MT_DIM   = (FGT_TEXT_DIM << 10) | (1 << 13)
MT_GREEN = (FGT_TEXT_GREEN << 10) | (1 << 13)
; the font's right arrow (art/fgt/ui/gen_font.py: glyph 126 is drawn as an
; arrow, not a tilde): the detail strip's "becomes" mark, one cell in front of
; the green figure a purchase would make (PWR / WT / 0-160)
MT_ARROW = '~'

; MENU_BOX x, y, w, h, style-tile: one panel. In/out A16 I16.
.macro MENU_BOX bx, by, bw, bh, btile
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
    jsr fgsc_box
.endmacro

; MENU_STR cell, string: a bank-0 string at a fixed cell. In/out A16 I16.
.macro MENU_STR cell, str
    ldx #(cell)
    ldy #.loword(str)
    jsr ::fgtt_puts
.endmacro

.assert US_SAV + US_SAV_SIZE <= (1 << 13), error, "menu: the save block left the low-RAM mirror"

; =============================================================================
; enter / exit / tick
; =============================================================================
enter:
    .a16
    .i16
    lda #0
    sta f:US_MXST_LONG                  ; (nt6u) the exit window shut
    jsr mn_debug_enter                  ; (a DEBUG session: HOME, not DRIVERS)
    sep #$20
    .a8
    lda f:US_PAGE_LONG                  ; back from a race: the tally tune
    cmp #MP_RESULTS
    bne :+
    lda #Song::results
    bra @song
:   .a8
    .i16
    lda #Song::garage
@song:
    .a8
    .i16
    ; (a song the race left waiting — EXIT TO MENU's — is this one: the
    ; music tick must not start it a second time)
    pha
    lda #0
    sta f:US_SONG_NEXT_LONG
    ldx #FGT_SONG_SLICE                 ; (the title's boot pace ends here)
    jsr ::Tad_SetTransferSize
    pla
    jsr ::Tad_LoadSongIfChanged
    ; A sample bank's reload (title -> menu, race -> RESULTS, EXIT TO MENU)
    ; runs under the LOADING card, a slice a frame (main.asm fgt_card_frame):
    ; the driver plays no effect while its loader runs, so the menu comes up
    ; once the new song is in and the driver is answering, and its effects
    ; play from its first lit frame (audit-1 A1-1). A song-only load runs on
    ; behind the fade-in, as it always did.
    jsr ::Tad_IsLoadingCommonAudioData
    rep #$20
    .a16
    bcc :+
    jmp mn_card_arm
:   .a16
    .i16
    jsr menu_load                       ; backdrop, panels, text layer, sprites
    jsr menu_page_enter
    sep #$20
    .a8
    .repeat 4                           ; the whole text surface, now, while
        jsr ::fgtt_nmi                  ; the screen is blank (eight rows a call)
    .endrepeat
    jsr ::fade_start_in
    rep #$20
    .a16
    rts

; mn_card_poll: the loader was asked for last frame (fgt_music_tick); poll it
; once before the card's long upload, so its answer is seen this frame, not a
; frame or two later behind the upload (where it fell then hung on the
; sub-frame the driver answered in: test_forge_gt_engine_audio's A/B builds
; saw it 2 frames apart). A slice at the card's size if it answered. In/out
; A8 I16. Clobbers A, X, Y.
mn_card_poll:
    .a8
    .i16
    ldx #FGT_CARD_SLICE
    jsr ::Tad_SetTransferSize
    jsl ::Tad_Process
    rts

; mn_card_arm: the LOADING card up, in place of the page, while a sample bank
; reloads — the intro's lines (fgt_screen_card.asm) and LOADING on the text
; layer, faded in in eight frames (US_FFAST); the tick's US_MRELOAD 3 takes
; it down again. Forced blank, the NMI masked (the enter's, or a blanked
; reload's, which this unmasks). In/out A16 I16.
; The card can be the menu's first screen (title -> DRIVERS at power-on), so it
; establishes what runs before the page is entered (int25 audit-1 F2): the
; tick's US_MTICK (counted from here; menu_page_enter zeroes it again), and
; the bars' dirty flag — once the card is down the NMI runs fgsc_bars_nmi,
; which reads it (and, when set, the buffer) before menu_load / the page draw
; the bars. Clear: nothing is copied, menu_load clears the panel map.
mn_card_arm:
    .a16
    .i16
    stz z:US_MTICK
    stz a:FGSC_BAR_DIRTY
    jsr fgsh_arm                        ; the show empty: nothing for its VBlank
    jsl fgcd_arm_far
    jsr fgtb_arm
    lda #MT_WHITE
    sta z:FGTT_ATTR
    jsr ::fgtt_clear
    MENU_STR (FGT_CARD_ROW * 32 + FGT_CARD_COL), ::str_loading
    sep #$20
    .a8
    .repeat 4
        jsr ::fgtt_nmi
    .endrepeat
    lda #1
    sta a:US_MCARD
    sta a:US_FFAST
    ldx #FGT_CARD_SLICE                 ; a slice a call: main.asm fgt_card_frame
    jsr ::Tad_SetTransferSize           ; calls as many as a frame affords
    jsr ::fade_start_in
    rep #$20
    .a16
    lda #3
    sta z:US_MRELOAD                    ; 3: the card is up
    rts

; mn_card_tick: the card's two states (US_MRELOAD). 3, up: it stays until the
; reload is done — for the race (US_MGO), the bank's common data (the menu's
; exit loads the song's own data, as it always has, so the race starts with
; its song); for a menu page, the song too and the driver answering (its
; effects then play from the page's first lit frame) — then fades out in
; eight frames; 4, dark: forced blank, and the blanked reload's black state
; (2) goes on to the page, or the race. In/out A16 I16.
; TICK: ok — a hold until the audio driver's load is done, and a fade: no game rate
mn_card_tick:
    .a16
    .i16
    sep #$20
    .a8
    lda z:ES_FADE_CTL + 1               ; a fade in progress
    bne @cwait
    lda z:US_MRELOAD
    cmp #4
    beq @cdark
    lda a:US_MGO
    beq @cpage
    jsr ::Tad_IsLoadingCommonAudioData
    bcs @cwait
    bra @cout
@cpage:
    .a8
    .i16
    jsr ::Tad_IsSongLoaded
    bcc @cwait
    jsr ::Tad_GetSfxIds                 ; (the driver answering)
    bcc @cwait
@cout:
    .a8
    .i16
    jsr ::fade_start_out
    lda #4
    sta z:US_MRELOAD
    bra @cwait
@cdark:
    .a8
    .i16
    lda #0
    sta a:US_MCARD
    sta a:US_FFAST
    lda #$80
    sta z:ES_SM_NMI + 1                 ; INIDISP shadow: forced blank
    lda #2
    sta z:US_MRELOAD
    ldx #FGT_SONG_SLICE
    jsr ::Tad_SetTransferSize
@cwait:
    .a8
    .i16
    rep #$20
    .a16
    rts

exit:
    .a16
    .i16
    jsr fgsh_disarm
    ; (libswap) the song the menu asked for as it left (the race's) is loaded
    ; HERE, the screen blank and NMI masked, as fast as the audio CPU takes
    ; it: a sample-bank reload run over the race's first frames lost the
    ; countdown's first beep and held the engine back. The race scene starts
    ; later by the upload; nothing in it moves. Nothing waiting and nothing
    ; loading: no time at all.
    sep #$20
    .a8
    lda f:US_SONG_NEXT_LONG             ; (its id + 1)
    beq :+
    dec a
    jsr ::Tad_LoadSongIfChanged
    lda #0
    sta f:US_SONG_NEXT_LONG
:   .a8
    .i16
    ldx #FGT_BLOCK_SLICE
    jsr ::Tad_SetTransferSize
@finish:
    .a8
    .i16
    jsl ::Tad_Process
    jsr ::Tad_IsSongLoaded
    bcc @finish
@ready:                                 ; ...and the driver up and reporting
    .a8                                 ; (its first acknowledgement): the race's
    .i16                                ; first engine handshake then takes the
    jsr ::Tad_GetSfxIds                 ; same frames whatever sub-frame the
    bcc @ready                          ; load ended on
    ; ...and the next scene entered at a frame's vertical blank, not wherever
    ; the loader's last handshake left the frame: the race's enter then ends,
    ; and its first tick runs, on the same frame every time
:   lda a:$4212                         ; HVBJOY: bit 7 in the vertical blank
    bmi :-
:   lda a:$4212
    bpl :-
    ldx #FGT_SONG_SLICE
    jsr ::Tad_SetTransferSize
    rep #$20
    .a16
    rts

; menu_load: everything a (re)load of the screen needs. Forced blank, NMI
; masked. In/out A16 I16.
menu_load:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    rep #$20
    .a16
    and #255
    tax
    lda a:mp_bg, x
    and #255
    sta z:US_MBG
    jsr fgsc_load
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    cmp #MP_END
    rep #$20
    .a16
    bne :+                                          ; (the music test: HOME's)
    jmp @arm                                        ; (the ending: its own panels)
:   .a16
    .i16
    MENU_BOX 1, 1, 13, 3, FGT_PANEL_HEAD_TL         ; the page title
    MENU_BOX 18, 1, 13, 3, FGT_PANEL_GLASS_TL       ; credits
    MENU_BOX 1, 21, 30, 7, FGT_PANEL_GLASS_TL       ; the detail strip
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    cmp #MP_RESULTS
    rep #$20
    .a16
    beq :+
    MENU_BOX 14, 5, 17, 16, FGT_PANEL_GLASS_TL      ; the list
    bra :++
:   .a16
    .i16
    MENU_BOX 1, 5, 30, 16, FGT_PANEL_GLASS_TL       ; RESULTS: the list across
:   .a16                                            ; the screen, with the laps
    .i16                                            ; (res_board_far; no car)
@arm:
    .a16
    .i16
    jsr fgtb_arm
    jsr fgsh_arm
    jsl fgen_arm_far                    ; the ending's panels and art, or its disarm
    stz z:US_MRELOAD
    rts

; menu_page_enter: a page becomes current. In/out A16 I16.
menu_page_enter:
    .a16
    .i16
    stz z:US_MCUR
    stz z:US_MARM
    stz z:US_MTOP
    stz z:US_MTICK
    stz z:US_MREP                       ; (read by the initials' key repeat: it
                                        ; was read before it was ever written
                                        ; when a key was held in — audit-5 A5-6)
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    cmp #MP_NAME
    rep #$20
    .a16
    bne :+
    lda #$FFFF                          ; NEW DRIVER: up / down held in from the
    sta z:US_MREP                       ; page before wait for a release (audit-6
:   .a16                                ; A6-4: the first letter turned at once)
    .i16
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    rep #$20
    .a16
    and #255
    cmp #MP_RESULTS
    bne :+
    jsr res_apply                       ; the race just run: prize, progress
:   .a16
    .i16
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    cmp #MP_END
    rep #$20
    .a16
    bcs :+
    jmp menu_draw
:   .a16
    .i16
    bne :+                              ; (Z: the cmp's, MP_MUSIC past MP_END)
    jsl fgen_enter_far                  ; the ending draws its own
    rts
:   .a16
    .i16
    jsl mt_enter_far                    ; ...and so does the music test
    rts

; mn_debug_enter: the menu is entered from the title in a DEBUG session (the
; title's code, scenes/title.asm, entered this power-on), which asks for HOME,
; not DRIVERS: no career is chosen or named. (HOME on entry is the title's
; DEBUG START and nothing else: the title asks for DRIVERS outside one, a
; race for RESULTS.) Instead a fresh career is begun in work RAM (fgsv_new),
; named DBG, opened (mn_open: every event, the debug purse) and given
; FGT_SLOT_DEBUG, a slot that is none of the battery's (fgt_save writes
; nothing to it, as it writes nothing in a DEBUG session at all); the scene
; opens on HOME. So every DEBUG
; session starts from an empty garage: the car to be tested is bought and
; upgraded each time (the owner's rule). Any other entry — outside a DEBUG
; session, or back from a race (RESULTS) — is left exactly as it was.
; US_PAGE is never DRIVERS or NEW DRIVER at any frame of a DEBUG session.
; In/out A16 I16.
mn_debug_enter:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_CODE_LONG
    beq @no
    lda f:US_PAGE_LONG
    .assert MP_HOME = 0 && ::FGT_PAGE_HOME = MP_HOME, error, "menu: mn_debug_enter tests HOME as zero"
    bne @no                             ; (not HOME: RESULTS, or not DEBUG)
    lda #FGT_SLOT_DEBUG
    sta f:US_SLOT_LONG
    rep #$20
    .a16
    jsr ::fgsv_new
    sep #$20
    .a8
    lda #'D'
    sta a:US_SAV + SV_NAME + 0
    lda #'B'
    sta a:US_SAV + SV_NAME + 1
    lda #'G'
    sta a:US_SAV + SV_NAME + 2
    rep #$20
    .a16
    jmp mn_open
@no:
    .a8
    .i16
    rep #$20
    .a16
    rts

; mn_open: in a DEBUG session (the title's code, scenes/title.asm, entered this
; power-on) the career in the block is opened in work RAM: every event
; unlocked and the purse at least FGT_OPEN_CREDITS (BCD compares as binary).
; Its caller is mn_debug_enter, with the session's fresh DBG career. (DRIVERS'
; A on a career and NEW DRIVER's finish call it too — no-ops there outside a
; DEBUG session, and those pages are never shown in one.) Nothing of it
; reaches the battery (fgt_save writes nothing in a DEBUG session, nor to
; FGT_SLOT_DEBUG). Outside a DEBUG session it does nothing. In/out A16 I16.
mn_open:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_CODE_LONG
    beq @no
    lda #(FGT_N_EVENTS - 1)
    sta a:US_SAV + SV_PROG
    rep #$20
    .a16
    lda a:US_SAV + SV_CREDITS + 2
    cmp #.hiword(FGT_OPEN_CREDITS)
    bcs :+
    lda #.loword(FGT_OPEN_CREDITS)
    sta a:US_SAV + SV_CREDITS
    lda #.hiword(FGT_OPEN_CREDITS)
    sta a:US_SAV + SV_CREDITS + 2
:   .a16
    .i16
    rts
@no:
    .a8
    .i16
    rep #$20
    .a16
    rts

tick:
    .a16
    .i16
    inc z:US_MTICK
    ; ---- a blanked reload in progress? -------------------------------------
    lda z:US_MRELOAD
    cmp #2
    bcs :+                              ; (black, or the card: no show)
    jsr fgsh_tick
:   .a16
    .i16
    lda z:US_MRELOAD
    beq @input
    cmp #2
    beq @blank
    bcc :+
    jmp mn_card_tick                    ; 3, 4: the LOADING card
:   .a16
    .i16
    sep #$20
    .a8
    lda z:ES_FADE_CTL + 1               ; still ramping out?
    rep #$20
    .a16
    and #255
    bne @wait
    sep #$20
    .a8
    lda #$80
    sta z:ES_SM_NMI + 1                 ; INIDISP shadow: forced blank
    rep #$20
    .a16
    inc z:US_MRELOAD                    ; one more VBlank commits it
@wait:
    .a16
    .i16
    rts
@blank:
    .a16
    .i16
    sep #$20
    .a8
    ; A song asked for with the page (RESULTS -> EVENTS, RESULTS -> the
    ; ending, the ending -> HOME, the race's) loads once the music's fade has
    ; silenced the one playing (main.asm fgt_music_tick): the screen waits,
    ; black, until it has been asked for. A sample bank's reload then runs
    ; under the LOADING card (mn_card_arm); a song-only load runs on behind
    ; the fade-in, as before.
    lda a:US_SONG_NEXT
    bne @hold
    jsr ::Tad_IsLoadingCommonAudioData
    bcs @card
    lda a:US_MGO                        ; the race's bank is in: the race
    beq @page
    lda #0
    sta a:US_MGO
    SM_SWITCH "MENU", "RACE"
@hold:
    .a8
    .i16
    rep #$20
    .a16
    rts
@card:
    .a8
    .i16
    jsr mn_card_poll
    stz a:$4200                         ; mask the NMI: long uploads follow
    lda a:$4210
    rep #$20
    .a16
    jsr mn_card_arm
    bra @nmi
@page:
    .a8
    .i16
    stz a:$4200                         ; mask the NMI: long uploads follow
    lda a:$4210
    rep #$20
    .a16
    jsr menu_load
    jsr menu_page_enter
    sep #$20
    .a8
    .repeat 4
        jsr ::fgtt_nmi
    .endrepeat
    jsr ::fade_start_in
    rep #$20
    .a16
@nmi:
    .a16
    .i16
    sep #$20
    .a8
    lda #$81
    sta a:$4200
    rep #$20
    .a16
    rts
@input:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    cmp #MP_END
    rep #$20
    .a16
    bcc :+
    bne @music                          ; (Z: the cmp's, MP_MUSIC past MP_END)
    jsl fgen_tick_far                   ; the ending has its own keys
    rts
@music:
    .a16
    .i16
    jsl mt_tick_far                     ; ...and so does the music test
    rts
:   .a16
    .i16
    lda f:US_MXST_LONG                  ; (nt6u) DRIVERS' exit window: its
    beq :+                              ; own keys while it is there
    jsl mx_tick_far
    rts
:   .a16
    .i16
    ; a sale waits for a SECOND press of Y: any other press takes it back
    lda z:ES_INP_PRESS
    and #(JOY_UP | JOY_DOWN | JOY_LEFT | JOY_RIGHT | JOY_A | JOY_B | JOY_X | JOY_START | JOY_SELECT | JOY_L | JOY_R)
    beq :+
    lda z:US_MARM
    beq :+
    stz z:US_MARM
    jsr menu_draw                       ; (the detail row goes back to "Y: SELL")
:   .a16
    .i16
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    cmp #MP_NAME
    rep #$20
    .a16
    bne :+
    jsl name_input_far                  ; the initials: a page of its own keys
    rts
:   .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_DOWN
    beq @up
    jsr ml_count
    sta z:US_MT0
    lda z:US_MCUR
    inc a
    cmp z:US_MT0
    bcc :+
    lda #0
:   .a16
    .i16
    jmp @moved
@up:
    .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_UP
    beq @ok
    jsr ml_count
    sta z:US_MT0
    lda z:US_MCUR
    bne :+
    lda z:US_MT0
:   .a16
    .i16
    dec a
@moved:
    .a16
    .i16
    sta z:US_MCUR
    ; keep the cursor inside the visible window
    cmp z:US_MTOP
    bcs :+
    sta z:US_MTOP
:   .a16
    .i16
    sec
    sbc #(ML_VISIBLE - 1)
    bmi :+
    cmp z:US_MTOP
    bcc :+
    sta z:US_MTOP
:   .a16
    .i16
    lda #SFX::menu_move
    jsr menu_sfx
    jmp menu_draw
@ok:
    .a16
    .i16
    lda z:ES_INP_PRESS
    and #(JOY_A | JOY_START)
    beq @back
    jsr ml_page_x
    jmp (mp_ok, x)
@back:
    .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_B
    beq @none
    jsr ml_page_x
    txa
    lsr
    tax                                 ; (a byte table: the page itself)
    lda a:mp_back, x
    and #255
    cmp #MP_COUNT
    bcc @way                            ; this page has no way back: DRIVERS
    cpx #MP_FILE                        ; asks "ARE YOU SURE YOU WANT TO EXIT?"
    bne @none                           ; (nt6u: back to the title, where the
    jsl mx_open_far                     ; code can be entered); RESULTS nothing
    rts
@way:
    .a16
    .i16
    pha
    cmp #MP_FILE                        ; back to DRIVERS (from HOME, or NEW
    bne @put                            ; DRIVER) in a DEBUG session: there is
    sep #$20                            ; no DRIVERS in one (mn_debug_enter):
    .a8                                 ; refused, and nothing saved
    lda f:US_CODE_LONG
    rep #$20                            ; (keeps Z: US_CODE is one byte)
    .a16
    beq @put
    pla
    lda #SFX::menu_deny
    jmp menu_sfx
@put:
    .a16
    .i16
    cpx #MP_HOME
    bne :+
    jsr ::fgsv_save                     ; HOME -> DRIVERS: the career is put
:   .a16                                ; away first (DRIVERS reads every slot
    .i16                                ; into the block to show it)
    lda #SFX::menu_back
    jsr menu_sfx
    pla
    jmp menu_goto
@none:
    .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_Y
    beq :+
    jsr ml_page_x
    jmp (mp_alt, x)                     ; the page's second action, if it has one
:   .a16
    .i16
    ; ---- left / right: the page's own, a press each (OPTIONS: held, it
    ; used to flip the option every fourth frame and save each time —
    ; audit-5 A5-10) ---------------------------------------------------------
    lda z:ES_INP_PRESS
    and #(JOY_LEFT | JOY_RIGHT)
    bne :+
    rts
:   .a16
    .i16
    jsr ml_page_x
    jmp (mp_lr, x)

; menu_sfx: A = SFX id. In/out A16 I16.
menu_sfx:
    .a16
    .i16
    sep #$20
    .a8
    jsr ::Tad_QueueSoundEffect
    rep #$20
    .a16
    rts

; ml_page_x: X = page * 2. In/out A16 I16.
ml_page_x:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_PAGE_LONG
    rep #$20
    .a16
    and #255
    asl
    tax
    rts

; ml_count: A = the current page's item count. In/out A16 I16.
ml_count:
    .a16
    .i16
    jsr ml_page_x
    jmp (mp_count, x)

; --- menu_goto: change page A (reloading the screen if its backdrop differs)
menu_goto:
    .a16
    .i16
    stz z:US_MARM
    sep #$20
    .a8
    sta f:US_PAGE_LONG
    rep #$20
    .a16
    and #255
    tax
    lda a:mp_bg, x
    and #255
    cmp z:US_MBG
    beq @same
    lda #1
    sta z:US_MRELOAD
    sep #$20
    .a8
    jsr ::fade_start_out
    rep #$20
    .a16
    rts
@same:
    .a16
    .i16
    jmp menu_page_enter

; =============================================================================
; drawing
; =============================================================================
; menu_draw: the whole page's text. In/out A16 I16.
menu_draw:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    jsr ::fgtt_clear
    ; ---- the page title ----------------------------------------------------
    jsr ml_page_x
    ldy a:mp_title, x
    ldx #(2 * 32 + 3)
    jsr ::fgtt_puts
    ; ---- credits (a career's: not before one is chosen) --------------------
    jsr ml_page_x
    cpx #(MP_FILE * 2)
    beq @list
    cpx #(MP_NAME * 2)
    beq @list
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda #FGT_FONT_CREDITS
    ldx #(2 * 32 + 20)
    jsr ::fgtt_putc
    ldy #SV_CREDITS
    ldx #(2 * 32 + 29)
    jsr mn_put_bcd
@list:
    .a16
    .i16
    ; ---- the list's visible window -----------------------------------------
    jsr ml_count
    sta z:US_MT0                        ; items
    lda z:US_MTOP
    sta z:US_MI
    lda #(ML_ROW0 * 32 + ML_COL)
    sta z:US_MCELL
@item:
    .a16
    .i16
    lda z:US_MI
    cmp z:US_MT0
    bcs @detail
    sec
    sbc z:US_MTOP
    cmp #ML_VISIBLE
    bcs @detail
    lda #MT_WHITE
    sta z:FGTT_ATTR
    lda z:US_MI
    cmp z:US_MCUR
    bne :+
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda #'>'
    ldx z:US_MCELL
    dex
    jsr ::fgtt_putc
:   .a16
    .i16
    jsr ml_page_x
    jsr (mp_item, x)
    lda z:US_MCELL
    clc
    adc #(2 * 32)
    sta z:US_MCELL
    inc z:US_MI
    bra @item
@detail:
    .a16
    .i16
    lda #FGSH_NONE                      ; no part's picture (the tune shop's
    ldy #0                              ; detail puts one up)
    jsr fgsh_part
    lda #MT_WHITE
    sta z:FGTT_ATTR
    jsr ml_page_x
    jmp (mp_detail, x)

; mn_put_bcd: eight BCD digits of the save block, leading zeros blank.
; In: Y = the offset in US_SAV of four BCD bytes (low byte first), X = the
; cell of the LAST digit. In/out A16 I16. Clobbers A, X, Y, US_MT1/US_MT2.
mn_put_bcd:
    .a16
    .i16
    lda a:US_SAV + 0, y
    sta z:US_MBCD + 0
    lda a:US_SAV + 2, y
    sta z:US_MBCD + 2
    ; fall through
; mn_put_bcd_tmp: the same, for the four BCD bytes already in US_MBCD.
mn_put_bcd_tmp:
    .a16
    .i16
    lda #8
    sta z:US_MT1                        ; digits left
@d:
    .a16
    .i16
    lda z:US_MBCD + 0
    and #15
    clc
    adc #'0'
    jsr ::fgtt_putc
    dex
    dex                                 ; (putc stepped right; go one left)
    ; shift the 32-bit value right one digit
    .repeat 4
        lsr z:US_MBCD + 2
        ror z:US_MBCD + 0
    .endrepeat
    dec z:US_MT1
    beq @out
    lda z:US_MBCD + 0
    ora z:US_MBCD + 2
    bne @d                              ; digits remain above this one
@out:
    .a16
    .i16
    rts

; mn_put_rom_bcd: Y = the address (code bank) of four BCD bytes, X = the cell
; of the last digit. In/out A16 I16.
mn_put_rom_bcd:
    .a16
    .i16
    lda a:0, y
    sta z:US_MBCD + 0
    lda a:2, y
    sta z:US_MBCD + 2
    jmp mn_put_bcd_tmp

; mn_name: print entry A of the name table at Y (a table of word pointers) at
; cell X. In/out A16 I16.
mn_name:
    .a16
    .i16
    asl
    sty z:US_MT1
    clc
    adc z:US_MT1
    tay
    lda a:0, y
    tay
    jmp ::fgtt_puts

; =============================================================================
; the save block's cars
; =============================================================================
; mn_slot_x: A = garage slot (0..3) -> X = its record's offset in US_SAV.
mn_slot_x:
    .a16
    .i16
    asl
    sta z:US_MT1
    asl
    clc
    adc z:US_MT1                        ; slot * 6
    clc
    adc #SV_CARS
    tax
    rts

; mn_cur_model: the current car's model in A, carry SET if the player has no
; car. In/out A16 I16. Clobbers X.
mn_cur_model:
    .a16
    .i16
    lda a:US_SAV + SV_CAR
    and #255
    cmp #FGT_GARAGE
    bcs @none
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcs @none
    clc
    rts
@none:
    .a16
    .i16
    sec
    rts

; mn_base_levels: model A's base stat levels, power and weight -> US_LV (five
; words), US_LVHP, US_LVKG. In/out A16 I16. Clobbers X, Y.
mn_base_levels:
    .a16
    .i16
    asl
    asl
    asl
    asl
    tay                                 ; FGT_CAR_REC bytes per model
    ldx #0
:   lda a:fgt_car_tab, y
    and #255
    sta a:US_LV, x
    iny
    inx
    inx
    cpx #10
    bcc :-
    lda a:fgt_car_tab + 3, y            ; (+5 already stepped: +8 = hp)
    sta a:US_LVHP
    lda a:fgt_car_tab + 5, y
    sta a:US_LVKG
    stz a:US_LVGB                       ; its own gearbox
    rts

; mn_slot_levels: garage slot A's levels WITH its fitted parts -> US_LV etc.
; Carry SET if the slot is empty. In/out A16 I16. Clobbers X, Y.
mn_slot_levels:
    .a16
    .i16
    pha
    jsr mn_final                        ; its final drive -> US_LVFIN
    sta a:US_LVFIN
    pla
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcc :+
    sec
    rts
:   .a16
    .i16
    pha
    lda a:US_SAV + SVC_PARTS, x
    sta z:US_MBCD + 0                   ; the 24-bit parts mask
    lda a:US_SAV + SVC_PARTS + 2, x
    and #255
    sta z:US_MBCD + 2
    pla
    ; fall through
; mn_mask_levels: model A with the parts in the 24-bit mask at US_MBCD (which
; it consumes) -> US_LV (five words), US_LVHP, US_LVKG, and the car's ceilings
; -> US_MCAP. A part the car's class cannot take counts for nothing (its
; fgt_part_tab byte 6 lacks the class's bit); the rest add up, and each level
; is then held between 0 and the car's ceiling (fgt_car_ceil): the rule of
; tools/fgt/gen_game_data.py tuned_levels. Carry CLEAR. In/out A16 I16.
; Clobbers X, Y, US_MT1.
mn_mask_levels:
    .a16
    .i16
    pha
    jsr mn_caps                         ; US_MCAP, and US_MFIT = the class bit
    pla
    jsr mn_base_levels
    ldy #0                              ; part record offset
@part:
    .a16
    .i16
    lsr z:US_MBCD + 2
    ror z:US_MBCD + 0
    bcc @next
    lda a:fgt_part_tab + 6, y           ; the classes it fits (+7, the tier,
    and a:US_MFIT                       ; is masked off: US_MFIT < 256)
    beq @next                           ; not this car's: nothing
    lda a:fgt_part_tab + 5, y           ; a gearbox part reshapes the car's
    and #255                            ; gearing (tools/fgt/gearing.py): its
    cmp #FGT_CAT_GEARBOX                ; gearbox slot
    bne :+
    lda #1
    sta a:US_LVGB
:   .a16
    .i16
    ldx #0
@lv:
    .a16
    .i16
    lda a:fgt_part_tab, y               ; a signed byte
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    clc
    adc a:US_LV, x
    sta a:US_LV, x
    iny
    inx
    inx
    cpx #10
    bcc @lv
    lda a:fgt_part_tab + 3, y           ; hp (signed word)
    clc
    adc a:US_LVHP
    sta a:US_LVHP
    lda a:fgt_part_tab + 5, y           ; kg
    clc
    adc a:US_LVKG
    sta a:US_LVKG
    tya
    sec
    sbc #5
    tay
@next:
    .a16
    .i16
    tya
    clc
    adc #FGT_PART_REC
    tay
    cpy #(FGT_N_PARTS * FGT_PART_REC)
    bcc @part
    ; ---- hold every level between 0 and the car's ceiling ------------------
    ldx #8
@clamp:
    .a16
    .i16
    lda a:US_LV, x
    bpl :+
    lda #0
:   cmp a:US_MCAP, x
    bcc :+
    lda a:US_MCAP, x
:   .a16
    .i16
    sta a:US_LV, x
    dex
    dex
    bpl @clamp
    clc
    rts

; mn_final: garage slot A's final drive (SV_FINAL, two bits a slot) -> A:
; 0 STANDARD, 1 SHORT, 2 LONG (3 reads as 0). In/out A16 I16. Clobbers X.
mn_final:
    .a16
    .i16
    and #3
    asl
    tax                                 ; the slot's shift
    lda a:US_SAV + SV_FINAL
    and #255
    cpx #0
    beq @got
:   lsr
    dex
    bne :-
@got:
    .a16
    .i16
    and #3
    cmp #3
    bcc :+
    lda #0
:   .a16
    .i16
    rts

; mn_final_set: garage slot X's final drive := A (0..2). In/out A16 I16.
; Clobbers A, X, US_MT0.
; WIDTH-RISK: the mask and value are built in A16 and only the low byte is
; written back, in a balanced A8 window (SV_FINAL is one byte).
mn_final_set:
    .a16
    .i16
    and #3
    sta z:US_MT0                        ; the value, shifted into place below
    txa
    and #3
    asl
    tax                                 ; the slot's shift
    lda #3                              ; its mask
    cpx #0
    beq @m
:   asl
    asl z:US_MT0
    dex
    bne :-
@m:
    .a16
    .i16
    eor #$FFFF
    and a:US_SAV + SV_FINAL
    ora z:US_MT0
    sep #$20
    .a8
    sta a:US_SAV + SV_FINAL
    rep #$20
    .a16
    rts

; mn_caps: model A's ceilings -> US_MCAP (five words, each <= 15), and its
; class's bit (1 << class index, fgt_car_tab byte 7) -> US_MFIT. In/out A16
; I16. Clobbers A, X, Y.
mn_caps:
    .a16
    .i16
    pha
    asl
    asl
    asl
    tay                                 ; 8 bytes a car in fgt_car_ceil
    ldx #0
:   lda a:fgt_car_ceil, y
    and #255
    sta a:US_MCAP, x
    iny
    inx
    inx
    cpx #10
    bcc :-
    pla
    jsr mn_class                        ; A = the class index
    tay
    lda #1
:   cpy #0
    beq :+
    asl
    dey
    bra :-
:   .a16
    .i16
    sta a:US_MFIT
    rts

; mn_class: model A -> A = its class index (0 C, 1 B, 2 A, 3 S). In/out A16
; I16. Clobbers X.
mn_class:
    .a16
    .i16
    asl
    asl
    asl
    asl
    tax                                 ; FGT_CAR_REC bytes a model
    lda a:fgt_car_tab + 7, x
    and #255
    rts

mn_class_ch: .byte "CBAS", 0           ; class index -> its letter (+ the
                                        ; A16 read's pad)

; mn_show: put model A (FGSH_NONE: none) in paint Y on the turntable, with its
; class badge beside it — every page that shows a car shows its class. In/out
; A16 I16. Clobbers X.
mn_show:
    .a16
    .i16
    ldx #FGSH_NONE
    cmp #FGSH_NONE
    beq :+
    pha
    jsr mn_class
    tax
    pla
:   .a16
    .i16
    jmp fgsh_set

; md_same: nothing on offer — the preview equals the car. In/out A16 I16.
md_same:
    .a16
    .i16
    ldx #8
:   lda a:US_LV, x
    sta a:US_MLV, x
    dex
    dex
    bpl :-
    lda a:US_LVHP
    sta a:US_MHP
    lda a:US_LVKG
    sta a:US_MKG
    lda a:US_LVGB
    sta a:US_MGB
    rts

; mn_wt: a weight in the career's units. In: A = kilograms (0..4095). Out:
; A = the same, or with OPT_MPH pounds: kg / 0.45359237 rounded to the nearest
; pound (a half up), computed as 2 kg + ((kg * 429125 + 2^20) >> 21) — exact
; for every kg below 4096 (tests/test_forge_gt_frontend.py checks the rule;
; the heaviest car with every heavy part is 1604 kg). Every weight on screen is
; a TOTAL converted this way, so a preview's "after" is the figure the garage
; shows once the part is on. A shift-and-add on the stack: the hardware
; multiplier belongs to whichever feature claims the ALU (fgt_text's note).
; In/out A16 I16. Clobbers A only (and N, Z, C, V).
MN_LB_MUL = 429125                      ; (2.20462262 - 2) * 2^21, rounded
mn_wt:
    .a16
    .i16
    pha                                 ; 1,s: kg
    lda a:US_SAV + SV_OPT
    and #OPT_MPH
    bne :+
    pla                                 ; km/h careers weigh in kilograms
    rts
:   .a16
    .i16
    lda 1,s
    pha                                 ; 9,s: kg, shifted out a bit a turn
    pea .hiword(MN_LB_MUL)              ; 7,s: the multiplier's high word
    pea .loword(MN_LB_MUL)              ; 5,s: ...and low
    pea 0                               ; 3,s: the sum's high word
    pea 0                               ; 1,s: ...and low
@bit:
    .a16
    .i16
    lda 9,s
    beq @done
    lsr
    sta 9,s
    bcc @shift
    lda 1,s
    clc
    adc 5,s
    sta 1,s
    lda 3,s
    adc 7,s
    sta 3,s
@shift:
    .a16
    .i16
    lda 5,s
    asl
    sta 5,s
    lda 7,s
    rol
    sta 7,s
    bra @bit
@done:
    .a16
    .i16
    lda 3,s                             ; + 2^20, the half: $10 in the high
    clc                                 ; word (its low word is nought)
    adc #(1 << 4)
    .repeat 5
        lsr                             ; >> 21: the high word >> 5
    .endrepeat
    sta 3,s
    lda 11,s                            ; kg
    asl                                 ; 2 kg
    clc
    adc 3,s
    sta 11,s                            ; the answer, where kg was
    tsc
    clc
    adc #10
    tcs                                 ; drop the five words above it
    pla
    rts

; md_stats: power, weight and the five stat bars — the car as it is (US_LV /
; US_LVHP / US_LVKG) and, where it differs, as it would be (US_MLV / US_MHP /
; US_MKG). In/out A16 I16.
md_stats:
    .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 1) * 32 + MD_COL), ::str_pwr
    lda a:US_LVHP
    ldx #((MD_ROW + 1) * 32 + MD_COL + 6)
    ldy #3
    jsr ::fgtt_put_dec
    ldy #.loword(::str_wt)              ; the weight in the career's units
    lda a:US_SAV + SV_OPT
    and #OPT_MPH
    beq :+
    ldy #.loword(::str_wt_lb)
:   .a16
    .i16
    ldx #((MD_ROW + 2) * 32 + MD_COL)
    jsr ::fgtt_puts
    lda a:US_LVKG
    jsr mn_wt
    ldx #((MD_ROW + 2) * 32 + MD_COL + 6)
    ldy #4
    jsr ::fgtt_put_dec
    ; ---- what a purchase would make them -----------------------------------
    lda a:US_MHP
    cmp a:US_LVHP
    beq :+
    lda #MT_GREEN
    sta z:FGTT_ATTR
    lda #MT_ARROW
    ldx #((MD_ROW + 1) * 32 + MD_COL + 10)
    jsr ::fgtt_putc
    lda a:US_MHP
    ldx #((MD_ROW + 1) * 32 + MD_COL + 13)
    ldy #3
    jsr ::fgtt_put_dec
:   .a16
    .i16
    lda a:US_MKG
    cmp a:US_LVKG
    beq :+
    lda #MT_GREEN
    sta z:FGTT_ATTR
    lda #MT_ARROW
    ldx #((MD_ROW + 2) * 32 + MD_COL + 10)
    jsr ::fgtt_putc
    lda a:US_MKG
    jsr mn_wt                           ; (the total converted, never the part:
                                        ; this is what the garage will show)
    ldx #((MD_ROW + 2) * 32 + MD_COL + 14)
    ldy #4
    jsr ::fgtt_put_dec
:   .a16
    .i16
    ; ---- the bars and their labels -------------------------------------------
    lda #MT_DIM
    sta z:FGTT_ATTR
    lda #0
    sta z:US_MI
@bar:
    .a16
    .i16
    lda z:US_MI
    .repeat 5
        asl
    .endrepeat
    clc
    adc #(MD_ROW * 32 + MD_BARS)
    tax
    lda z:US_MI
    ldy #.loword(::fgt_stat_names)
    jsr mn_name
    lda z:US_MI
    asl
    tax
    lda a:US_MCAP, x                    ; the ceiling: the bar's cap mark
    sta z:SC_CAP
    ldy a:US_MLV, x
    lda a:US_LV, x
    ldx z:US_MI
    jsr fgsc_bar
    inc z:US_MI
    lda z:US_MI
    cmp #5
    bcc @bar
    lda #MT_WHITE
    sta z:FGTT_ATTR
    rts

; =============================================================================
; BCD money
; =============================================================================
; mn_afford: carry SET when credits >= the price at Y (code bank, 4 BCD bytes
; low first). In/out A16 I16. Clobbers A.
mn_afford:
    .a16
    .i16
    lda a:US_SAV + SV_CREDITS + 2
    cmp a:2, y
    bne :+
    lda a:US_SAV + SV_CREDITS
    cmp a:0, y
:   .a16
    .i16
    rts

; mn_pay: credits -= the price at Y. In/out A16 I16. Clobbers A.
; WIDTH-RISK: decimal mode is set and cleared inside this routine; nothing is
; called while it is set.
mn_pay:
    .a16
    .i16
    sed
    lda a:US_SAV + SV_CREDITS
    sec
    sbc a:0, y
    sta a:US_SAV + SV_CREDITS
    lda a:US_SAV + SV_CREDITS + 2
    sbc a:2, y
    sta a:US_SAV + SV_CREDITS + 2
    cld
    rts

; mn_earn: credits += the amount at Y, capped at 99,999,999. In/out A16 I16.
mn_earn:
    .a16
    .i16
    sed
    lda a:US_SAV + SV_CREDITS
    clc
    adc a:0, y
    sta a:US_SAV + SV_CREDITS
    lda a:US_SAV + SV_CREDITS + 2
    adc a:2, y
    sta a:US_SAV + SV_CREDITS + 2
    cld
    bcc :+
    lda #$9999
    sta a:US_SAV + SV_CREDITS
    sta a:US_SAV + SV_CREDITS + 2
:   .a16
    .i16
    rts

; mn_cost / mn_prize: Y = the address of a catalogue price / prize -> Y = the
; address of it at the career's level (the same Y on NORMAL and HARD; on MAX
; a sum in US_MONEY: fgt_level.asm fgt_money_far). In/out A16 I16. Clobbers
; A; X kept.
mn_cost:
    .a16
    .i16
    lda #FGT_MONEY_COST
    bra :+
mn_prize:
    .a16
    .i16
    lda #FGT_MONEY_PRIZE
:   .a16
    .i16
    jsl ::fgt_money_far
    rts

; =============================================================================
; HOME
; =============================================================================
HOME_SAVE = 5                           ; SAVE's row in the HOME list

home_count:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_CODE_LONG
    rep #$20                            ; (keeps Z: US_CODE is one byte)
    .a16
    beq :+
    lda #(HOME_SAVE + 1)                ; DEBUG: SAVE's row is out of the
    rts                                 ; cursor's reach (home_page drew it
                                        ; grey); item HOME_SAVE is MUSIC TEST,
                                        ; drawn a row lower (mt_home_item_far)
:   .a16
    .i16
    lda #(HOME_SAVE + 1)
    rts

home_item:
    .a16
    .i16
    jsl mt_home_item_far                ; (a DEBUG session's MUSIC TEST: carry
    bcs :+                              ; set, drawn)
    lda z:US_MI
    ldy #.loword(::fgt_home_names)
    ldx z:US_MCELL
    jmp mn_name
:   .a16
    .i16
    rts

; home_page: HOME's detail — and, in a DEBUG session (the title's code: the
; battery is not written, fgt_save), its SAVE row greyed out, reading DEBUG
; MODE (the cursor steps over it, to MUSIC TEST in the row below: the
; DEBUG session's one extra item, mt_home_item_far). Nothing else on the
; menus announces it (the owner); the session's initials, DBG, stay in work
; RAM only.
; DRIVERS shares home_detail, not this.
home_page:
    .a16
    .i16
    jsl mn_lvline_far                   ; (max modes) LEVEL and its name
    sep #$20
    .a8
    lda f:US_CODE_LONG
    rep #$20                            ; (keeps Z: US_CODE is one byte)
    .a16
    beq home_detail
    lda #MT_DIM
    sta z:FGTT_ATTR
    MENU_STR ((ML_ROW0 + 2 * HOME_SAVE) * 32 + ML_COL), ::str_debug
    lda #MT_WHITE
    sta z:FGTT_ATTR
    ; (falls into home_detail)
home_detail:
    .a16
    .i16
    jsl fgen_mark_far                   ; the career's CHAMPION mark, if any
    jsr mn_cur_model
    bcc :+
    jsr fgsc_bars_hide
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_nocar
    lda #FGSH_NONE
    jmp mn_show
:   .a16
    .i16
    pha
    ldy #.loword(::fgt_car_names)
    ldx #(MD_ROW * 32 + MD_COL)
    jsr mn_name
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_slot_levels
    jsr md_same
    jsr md_stats
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_slot_x
    lda a:US_SAV + SVC_PAINT, x
    and #255
    tay
    pla
    jmp mn_show

home_ok:
    .a16
    .i16
    lda z:US_MCUR
    cmp #HOME_SAVE
    beq @save
    cmp #0
    bne @go
    ; RACE needs a car
    jsr mn_cur_model
    bcc :+
    lda #SFX::menu_deny
    jmp menu_sfx
:   .a16
    .i16
    lda #0
@go:
    .a16
    .i16
    tax
    lda a:home_pages, x
    and #255
    pha
    lda #SFX::menu_select
    jsr menu_sfx
    pla
    jmp menu_goto
@save:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_CODE_LONG                  ; (DEBUG: SAVE is out of reach, and
    rep #$20                            ; the cursor's last row is MUSIC TEST:
    .a16                                ; home_pages' last entry)
    beq :+
    lda #HOME_SAVE
    bra @go
:   .a16
    .i16
    jsr ::fgsv_save
    lda #SFX::purchase
    jsr menu_sfx
    lda #MT_GREEN
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_saved
    rts

home_pages: .byte MP_EVENTS, MP_GARAGE, MP_DEALER, MP_SHOP, MP_OPTIONS, MP_MUSIC

; =============================================================================
; GARAGE
; =============================================================================
garage_count:
    .a16
    .i16
    lda #FGT_GARAGE
    rts

garage_item:
    .a16
    .i16
    lda z:US_MI
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcc :+
    ldx z:US_MCELL
    ldy #.loword(::str_empty)
    jmp ::fgtt_puts
:   .a16
    .i16
    ldy #.loword(::fgt_car_names)
    ldx z:US_MCELL
    jmp mn_name

garage_detail:
    .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_levels
    bcc :+
    jsr fgsc_bars_hide
    lda #FGSH_NONE
    jmp mn_show
:   .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    pha
    ldy #.loword(::fgt_car_names)
    ldx #(MD_ROW * 32 + MD_COL)
    jsr mn_name
    jsr md_same
    jsr md_stats
    lda #MT_GOLD
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 3) * 32 + MD_COL), ::str_ause
    ; ---- the sale line: the only car is not for sale (a career with no car
    ; and too little money for one cannot go on); a sale asks twice ----------
    jsr mn_car_count
    cmp #2
    bcs :+
    lda #MT_DIM
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_onlycar
    bra @sold
:   .a16
    .i16
    lda z:US_MCUR
    inc a
    cmp z:US_MARM
    bne :+
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_sure
    bra :++
:   .a16
    .i16
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_ysell
:   .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_x
    jsl ::fgt_sale_far                  ; (60 % of what was paid: fgt_level.asm)
    ldx #((MD_ROW + 4) * 32 + MD_COL + 13)
    jsr mn_put_rom_bcd
@sold:
    .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_x
    lda a:US_SAV + SVC_PAINT, x
    and #255
    tay
    pla
    jmp mn_show

garage_ok:
    .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcc :+
    lda #SFX::menu_deny
    jmp menu_sfx
:   .a16
    .i16
    sep #$20
    .a8
    lda z:US_MCUR
    sta a:US_SAV + SV_CAR
    rep #$20
    .a16
    jsr ::fgsv_save                     ; the car in use is part of the career
    lda #SFX::menu_select
    jsr menu_sfx
    lda #MP_HOME
    jmp menu_goto

; mn_car_count: A = the cars in the garage (0..FGT_GARAGE). In/out A16 I16.
; Clobbers X, Y, US_MT1, US_MT2.
mn_car_count:
    .a16
    .i16
    stz z:US_MT2
    ldy #0
:   tya
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcs :+
    inc z:US_MT2
:   .a16
    .i16
    iny
    cpy #FGT_GARAGE
    bcc :--
    lda z:US_MT2
    rts

; garage_sell (Y): the dealer takes the selected car back for a share of its
; price. Its parts go with it — so the sale asks twice (the first Y arms it,
; the detail row asks, a second Y sells, anything else takes it back), and
; the ONLY car is never for sale: with no car and less than the cheapest
; car's price a career could not go on (audit-2 N1). In/out A16 I16.
garage_sell:
    .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcs @deny
    jsr mn_car_count
    cmp #2
    bcs :+
@deny:
    .a16
    .i16
    stz z:US_MARM
    lda #SFX::menu_deny
    jmp menu_sfx
:   .a16
    .i16
    lda z:US_MCUR
    inc a
    cmp z:US_MARM
    beq :+
    sta z:US_MARM                       ; the first press: ask
    lda #SFX::menu_move
    jsr menu_sfx
    jmp menu_draw
:   .a16
    .i16
    stz z:US_MARM
    lda z:US_MCUR
    jsr mn_slot_x
    jsl ::fgt_sale_far                  ; 60 % of what was paid (X kept)
    jsr mn_earn
    sep #$20
    .a8
    lda #255
    sta a:US_SAV + SVC_MODEL, x
    stz a:US_SAV + SVC_PARTS + 0, x
    stz a:US_SAV + SVC_PARTS + 1, x
    stz a:US_SAV + SVC_PARTS + 2, x
    rep #$20
    .a16
    ; the car in use was sold: use another, if there is one
    lda a:US_SAV + SV_CAR
    and #255
    cmp z:US_MCUR
    bne @keep
    ldy #0
@find:
    .a16
    .i16
    tya
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcc @use
    iny
    cpy #FGT_GARAGE
    bcc @find
    ldy #255                            ; the garage is empty
@use:
    .a16
    .i16
    sep #$20
    .a8
    tya
    sta a:US_SAV + SV_CAR
    rep #$20
    .a16
@keep:
    .a16
    .i16
    jsr ::fgsv_save
    lda #SFX::purchase
    jsr menu_sfx
    jmp menu_draw

; mn_none: a page with no second action. In/out A16 I16.
mn_none:
    .a16
    .i16
    rts

; =============================================================================
; DEALER
; =============================================================================
dealer_count:
    .a16
    .i16
    lda #FGT_N_CAR_MODELS
    rts

dealer_item:
    .a16
    .i16
    lda z:US_MI
    ldy #.loword(::fgt_car_names)
    ldx z:US_MCELL
    jmp mn_name

dealer_detail:
    .a16
    .i16
    lda z:US_MCUR
    jsr mn_caps                         ; (the bars' cap marks: how far it goes)
    lda z:US_MCUR
    jsr mn_base_levels
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_price
    lda z:US_MCUR
    asl
    asl
    asl
    asl
    clc
    adc #(.loword(::fgt_car_tab) + 12)
    tay
    jsr mn_cost                         ; (max modes: the level's price)
    ldx #(MD_ROW * 32 + MD_COL + 13)
    jsr mn_put_rom_bcd
    jsr md_same
    jsr md_stats
    ; ---- can it be bought? Say so, or say why not ----------------------------
    lda #MT_DIM
    sta z:FGTT_ATTR
    ldy #0
@slot:
    .a16
    .i16
    tya
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcs @room
    iny
    cpy #FGT_GARAGE
    bcc @slot
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_full
    bra @show
@room:
    .a16
    .i16
    lda z:US_MCUR
    asl
    asl
    asl
    asl
    clc
    adc #(.loword(::fgt_car_tab) + 12)
    tay
    jsr mn_cost                         ; (max modes: the level's price)
    jsr mn_afford
    bcs :+
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_short
    bra @show
:   .a16
    .i16
    lda #MT_GOLD
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_abuy
@show:
    .a16
    .i16
    ldy #FGT_PAINT_OWN                  ; the showroom shows its own colours
    lda z:US_MCUR
    jmp mn_show

dealer_ok:
    .a16
    .i16
    ; a free garage slot?
    ldy #0
@slot:
    .a16
    .i16
    tya
    jsr mn_slot_x
    lda a:US_SAV + SVC_MODEL, x
    and #255
    cmp #FGT_N_CAR_MODELS
    bcs @free
    iny
    cpy #FGT_GARAGE
    bcc @slot
@deny:
    .a16
    .i16
    lda #SFX::menu_deny
    jmp menu_sfx
@free:
    .a16
    .i16
    sty z:US_MT2                        ; the slot
    stx z:US_MI                         ; its record
    lda z:US_MCUR
    asl
    asl
    asl
    asl
    clc
    adc #(.loword(::fgt_car_tab) + 12)
    tay
    jsr mn_cost                         ; (max modes: the level's price)
    jsr mn_afford
    bcc @deny
    jsr mn_pay
    ldx z:US_MI
    sep #$20
    .a8
    lda z:US_MCUR
    sta a:US_SAV + SVC_MODEL, x
    lda #FGT_PAINT_OWN
    sta a:US_SAV + SVC_PAINT, x
    lda a:US_LEVEL                      ; (max modes: the level it was bought
    sta a:US_SAV + SVC_LEVEL, x         ;  at, for its resale; mn_cost set it)
    stz a:US_SAV + SVC_PARTS + 0, x
    stz a:US_SAV + SVC_PARTS + 1, x
    stz a:US_SAV + SVC_PARTS + 2, x
    lda z:US_MT2
    sta a:US_SAV + SV_CAR
    rep #$20
    .a16
    ldx z:US_MT2                        ; a new car: the standard final drive
    lda #0
    jsr mn_final_set
    jsr ::fgsv_save
    lda #SFX::purchase
    jsr menu_sfx
    lda #MP_HOME
    jmp menu_goto

; =============================================================================
; TUNE SHOP
; =============================================================================
; The list is the car's CLASS's (fgt_shop_rows, tools/fgt/gen_game_data.py
; shop_rows): the class's own parts first, then the next class's, greyed —
; what the next class opens, and nothing from the classes below (audit-1
; A1-7). US_MCUR / US_MI are ROWS; shop_part turns a row into the part on it.
.assert FGT_SHOP_ROWS = 24, error, "menu: shop_part multiplies by 24"

; shop_class: the class whose list the shop shows — the current car's, or C
; with no car. Out: A = 0..3. In/out A16 I16. Clobbers X.
shop_class:
    .a16
    .i16
    jsr mn_cur_model
    bcc :+
    lda #0
    rts
:   .a16
    .i16
    jmp mn_class

; shop_part: row A of the shop's list -> A = the part on it. In/out A16 I16.
; Clobbers X.
shop_part:
    .a16
    .i16
    pha                                 ; 3,s: the row (after the push below)
    jsr shop_class
    asl
    asl
    asl                                 ; class * 8
    pha                                 ; 1,s
    asl                                 ; class * 16
    clc
    adc 1,s                             ; class * 24
    adc 3,s                             ; + the row (no carry: < 96 + 24)
    tax
    pla
    pla
    lda a:fgt_shop_rows, x
    and #255
    rts

; shop_cur: the part under the cursor. In/out A16 I16. Clobbers X.
shop_cur:
    .a16
    .i16
    lda z:US_MCUR
    jmp shop_part

shop_count:
    .a16
    .i16
    jsr shop_class
    tax
    lda a:fgt_shop_n, x
    and #255
    rts

; shop_has: carry SET when the current car has part A fitted. In/out A16 I16.
; Clobbers X, Y, US_MT1.
shop_has:
    .a16
    .i16
    pha
    lda a:US_SAV + SV_CAR
    and #255
    cmp #FGT_GARAGE
    bcc :+
    pla                                 ; no car: nothing is fitted (and there
    clc                                 ; is no garage record to read)
    rts
:   .a16
    .i16
    jsr mn_slot_x
    pla
    ; byte = part / 8, bit = part & 7
    pha
    lsr
    lsr
    lsr
    sta z:US_MT1
    txa
    clc
    adc z:US_MT1
    tax
    pla
    and #7
    tay
    lda a:US_SAV + SVC_PARTS, x
    and #255
:   cpy #0
    beq :+
    lsr
    dey
    bra :-
:   .a16
    .i16
    lsr                                 ; the bit -> carry
    rts

; shop_fits: carry SET when part A fits the current car's class (or there is
; no car: then nothing is greyed, and nothing can be bought either). In/out
; A16 I16. Clobbers X, Y, US_MCAP, US_MFIT.
shop_fits:
    .a16
    .i16
    pha
    jsr mn_cur_model
    bcc :+
    pla
    sec
    rts
:   .a16
    .i16
    jsr mn_caps                         ; US_MFIT: the car's class bit
    pla
    asl
    asl
    asl
    asl
    tax
    lda a:fgt_part_tab + 6, x           ; the classes the part fits
    and a:US_MFIT
    cmp #1                              ; carry: any bit in common
    rts

; shop_mask: the current car's parts mask -> US_MBCD (24 bits) with part A's
; bit added. In/out A16 I16. Clobbers X, Y, US_MT1, US_MT2.
shop_mask:
    .a16
    .i16
    pha
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_slot_x
    lda a:US_SAV + SVC_PARTS, x
    sta z:US_MBCD + 0
    lda a:US_SAV + SVC_PARTS + 2, x
    and #255
    sta z:US_MBCD + 2
    ply                                 ; the part: its bit, 1 << part
    lda #1
    sta z:US_MT1
    stz z:US_MT2
:   cpy #0
    beq :+
    asl z:US_MT1
    rol z:US_MT2
    dey
    bra :-
:   .a16
    .i16
    lda z:US_MT1
    ora z:US_MBCD + 0
    sta z:US_MBCD + 0
    lda z:US_MT2
    ora z:US_MBCD + 2
    sta z:US_MBCD + 2
    rts

; shop_preview: the current car (there is one) worked out again with the
; selected part's bit in its mask -> US_MLV / US_MHP / US_MKG — exactly what
; the garage will show once it is fitted, the ceilings included — and as it
; is -> US_LV / US_LVHP / US_LVKG. In/out A16 I16. Clobbers X, Y, US_MT1,
; US_MT2.
shop_preview:
    .a16
    .i16
    jsr shop_cur
    jsr shop_mask
    jsr mn_cur_model
    jsr mn_mask_levels
    ldx #8
:   lda a:US_LV, x
    sta a:US_MLV, x
    dex
    dex
    bpl :-
    lda a:US_LVHP
    sta a:US_MHP
    lda a:US_LVKG
    sta a:US_MKG
    lda a:US_LVGB
    sta a:US_MGB
    lda a:US_SAV + SV_CAR               ; ...and the car as it is
    and #255
    jmp mn_slot_levels

; shop_gain: carry SET when the preview raises some level (US_MLV against
; US_LV) or changes the car's gearbox (US_MGB against US_LVGB: a gearbox
; part's reshape, tools/fgt/gearing.py). A part on a car's list always does — a car's ceilings are what its
; list adds, less a trim no part's whole line falls inside
; (gen_game_data.py ceilings) — so this is the shop's guard, never its rule:
; a part that would add nothing is not sold as if it did (audit-1 A1-1). In/out A16 I16. Clobbers A, X.
shop_gain:
    .a16
    .i16
    lda a:US_MGB                        ; a gearbox part: the car's gearing
    cmp a:US_LVGB
    bne @yes
    ldx #8
:   lda a:US_MLV, x
    cmp a:US_LV, x
    bne @yes
    dex
    dex
    bpl :-
    clc
    rts
@yes:
    .a16
    .i16
    sec
    rts

shop_item:
    .a16
    .i16
    lda z:US_MI
    jsr shop_part
    pha                                 ; 1,s: the part on this row
    ; a part the car cannot take is greyed — the next class's, so a player
    ; sees what it opens — and never bought (even under the cursor)
    jsr shop_fits
    bcs :+
    lda #MT_DIM
    sta z:FGTT_ATTR
    bra @name
:   .a16
    .i16
    ; a part already on the car is green
    lda 1,s
    jsr shop_has
    bcc @name
    lda z:US_MI
    cmp z:US_MCUR
    beq @name
    lda #MT_GREEN
    sta z:FGTT_ATTR
@name:
    .a16
    .i16
    jsr mn_part_tab                     ; Y: the names (A kept)
    pla
    ldx z:US_MCELL
    jmp mn_name

shop_detail:
    .a16
    .i16
    jsr mn_cur_model
    bcc :+
    jsr fgsc_bars_hide
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_nocar
    lda #FGSH_NONE
    jmp mn_show
:   .a16
    .i16
    pha                                 ; the model, for the turntable
    ; ---- the part on offer: its picture and the classes it fits ------------
    jsr shop_tag
    lda #MT_DIM                         ; the fits row's caption (A1-8)
    sta z:FGTT_ATTR
    MENU_STR (MN_FITS_ROW * 32 + MN_FITS_COL), ::str_fits
    ; ---- a part not yet on the car, that it can take: what fitting it would
    ; do (shop_preview: exactly what the garage will show)
    jsr shop_cur
    jsr shop_has
    bcs @same
    jsr shop_cur
    jsr shop_fits
    bcc @same
    jsr shop_preview
    jsr shop_gain                       ; a part that would add nothing shows
    bcs @bars                           ; no gain anywhere — not even power or
    jsr md_same                         ; weight (audit-1 A1-1: no "PWR >"
    bra @bars                           ; for a part that changes no bar)
@same:
    .a16
    .i16
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_slot_levels
    jsr md_same
@bars:
    .a16
    .i16
    jsr md_stats
    lda 1,s                             ; the model: the acceleration line
    jsl md_accel_far
    ; ---- line 1: FITTED, or the price ---------------------------------------
    jsr shop_cur
    jsr shop_has
    bcc :+
    lda #MT_GREEN
    sta z:FGTT_ATTR
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_fitted
    jmp @show
:   .a16
    .i16
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_price
    jsr shop_rec_y
    tya
    clc
    adc #(.loword(::fgt_part_tab) + 12)
    tay
    jsr mn_cost                         ; (max modes: the level's price)
    ldx #(MD_ROW * 32 + MD_COL + 13)
    jsr mn_put_rom_bcd
    ; does it fit this car's class? (the badges say which classes it does)
    jsr shop_cur
    jsr shop_fits
    bcs :+
    lda #MT_DIM
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_noclass
    lda 1,s                             ; the model: its class letter
    jsr mn_class
    tax
    lda a:mn_class_ch, x
    and #255
    ldx #((MD_ROW + 4) * 32 + MD_COL + 14)
    jsr ::fgtt_putc
    jmp @show
:   .a16
    .i16
    ; would it add anything? (the preview against the car: always, for a part
    ; on the car's list — the guard behind shop_ok's)
    jsr shop_gain
    bcs :+
    lda #MT_DIM
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_nogain
    jmp @show
:   .a16
    .i16
    ; can the player pay for it?
    jsr shop_rec_y
    tya
    clc
    adc #(.loword(::fgt_part_tab) + 12)
    tay
    jsr mn_cost                         ; (max modes: the level's price)
    jsr mn_afford
    bcs :+
    lda #MT_DIM
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_short
    jmp @show
:   .a16
    .i16
    lda #MT_GOLD
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_abuy
@show:
    .a16
    .i16
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_slot_x
    lda a:US_SAV + SVC_PAINT, x
    and #255
    tay
    pla
    jmp mn_show

; shop_lr: left / right on the tune shop choose the car's FINAL DRIVE (int9
; milestone 2; tools/fgt/gearing.py FINALS): left shorter, right longer —
; SHORT, STANDARD, LONG. Free, at once, kept per car (SV_FINAL); a press
; past either end is refused. In/out A16 I16. Clobbers A, X, Y, US_MT0.
shop_lr:
    .a16
    .i16
    jsr mn_cur_model
    bcs @deny
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_final
    tax
    lda a:mn_fin_pos, x                 ; its place, shortest first
    and #255
    tay
    lda z:ES_INP_PRESS
    and #JOY_RIGHT
    beq @left
    cpy #2
    bcs @deny
    iny
    bra @set
@left:
    .a16
    .i16
    cpy #0
    beq @deny
    dey
@set:
    .a16
    .i16
    lda a:US_SAV + SV_CAR
    and #255
    tax
    lda a:mn_pos_fin, y
    and #255
    jsr mn_final_set
    jsr ::fgsv_save
    lda #SFX::menu_select
    jsr menu_sfx
    jmp menu_draw
@deny:
    .a16
    .i16
    lda #SFX::menu_deny
    jmp menu_sfx
mn_fin_pos: .byte 1, 0, 2, 1            ; final drive -> place (SHORT 0, STANDARD 1, LONG 2)
mn_pos_fin: .byte 1, 0, 2, 0            ; place -> final drive (and the A16 read's pad)

; shop_rec_y: Y = the selected part's record offset. In/out A16 I16. Clobbers
; X.
shop_rec_y:
    .a16
    .i16
    jsr shop_cur
    asl
    asl
    asl
    asl
    tay
    rts

; (A part once needed the one before it in its kind — shop_needs, the
; NEEDS line. Every part stands alone; that byte of the record is now the
; classes the part fits, tools/fgt/gen_game_data.py fit_mask.)

; shop_tag: the tune shop's sprites for the selected part — its picture
; (dimmed when the car cannot take it) and the four class badges, lit for
; the classes it fits. In/out A16 I16. Clobbers X, Y.
shop_tag:
    .a16
    .i16
    jsr shop_cur
    jsr shop_fits
    lda #0
    bcs :+
    lda #FGSH_DIM
:   .a16
    .i16
    pha                                 ; (on the stack: shop_rec_y's row
    jsr shop_rec_y                      ; lookup uses US_MT1)
    lda a:fgt_part_tab + 6, y           ; the classes it fits (bits 0..3)
    and #15
    ora 1,s
    tay
    pla
    jsr shop_cur
    jmp fgsh_part

shop_ok:
    .a16
    .i16
    jsr mn_cur_model
    bcs @deny
    jsr shop_cur                        ; on the car already: not for sale
    jsr shop_has
    bcs @deny
    jsr shop_cur                        ; a part the car's class cannot take
    jsr shop_fits                       ; is never sold for it
    bcc @deny
    jsr shop_preview                    ; ...nor one that would add nothing
    jsr shop_gain
    bcc @deny
    jsr shop_rec_y
    tya
    clc
    adc #(.loword(::fgt_part_tab) + 12)
    tay
    jsr mn_cost                         ; (max modes: the level's price)
    jsr mn_afford
    bcc @deny
    jsr mn_pay
    ; ---- set the part's bit in the car's mask ------------------------------
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_slot_x
    stx z:US_MT2                        ; the car's record
    jsr shop_cur
    pha
    lsr
    lsr
    lsr
    clc
    adc z:US_MT2
    tax                                 ; ...and the mask's byte, part / 8
    pla
    and #7
    tay
    lda #1
:   cpy #0
    beq :+
    asl
    dey
    bra :-
:   .a16
    .i16
    sep #$20
    .a8
    ora a:US_SAV + SVC_PARTS, x
    sta a:US_SAV + SVC_PARTS, x
    rep #$20
    .a16
    jsr ::fgsv_save
    lda #SFX::purchase
    jsr menu_sfx
    jmp menu_draw
@deny:
    .a16
    .i16
    lda #SFX::menu_deny
    jmp menu_sfx

; =============================================================================
; EVENTS
; =============================================================================
events_count:
    .a16
    .i16
    lda #FGT_N_EVENTS
    rts

events_item:
    .a16
    .i16
    jsl ::fgt_prog_far                  ; (int17: on a MAX level, its own climb)
    cmp z:US_MI
    bcs :+
    lda #MT_DIM                         ; not yet unlocked
    sta z:FGTT_ATTR
:   .a16
    .i16
    lda z:US_MI
    ldy #.loword(::fgt_event_names)
    ldx z:US_MCELL
    jmp mn_name

; ev_rec_y: Y = the selected event's record offset (FGT_EVENT_REC = 48).
ev_rec_y:
    .a16
    .i16
    lda z:US_MCUR
    asl
    asl
    asl
    asl
    sta z:US_MT1
    asl
    clc
    adc z:US_MT1                        ; * 48
    tay
    rts

events_detail:
    .a16
    .i16
    jsr fgsc_bars_hide
    jsl mn_lvline_far                   ; (max modes) LEVEL and its name
    lda #FGSH_NONE
    jsr mn_show
    jsr ev_rec_y
    lda a:fgt_event_tab + 0, y          ; the track
    and #255
    ldy #.loword(::fgt_track_names)
    ldx #(MD_ROW * 32 + MD_COL)
    jsr mn_name
    MENU_STR ((MD_ROW + 1) * 32 + MD_COL), ::str_laps
    jsr ev_rec_y
    lda a:fgt_event_tab + 1, y
    and #255
    ldx #((MD_ROW + 1) * 32 + MD_COL + 6)
    ldy #1
    jsr ::fgtt_put_dec
    MENU_STR ((MD_ROW + 2) * 32 + MD_COL), ::str_best
    ldx z:US_MCUR
    lda a:US_SAV + SV_BEST, x
    and #255
    beq :+
    ldx #((MD_ROW + 2) * 32 + MD_COL + 6)
    ldy #1
    jsr ::fgtt_put_dec
:   .a16
    .i16
    ; ---- the purse: the podium's three prizes ------------------------------
    lda #MT_DIM
    sta z:FGTT_ATTR
    MENU_STR (MD_ROW * 32 + MD_BARS), ::str_purse
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda #0
    sta z:US_MI
@prize:
    .a16
    .i16
    lda z:US_MI
    .repeat 5
        asl
    .endrepeat
    clc
    adc #((MD_ROW + 1) * 32 + MD_BARS)
    sta z:US_MCELL
    tax
    lda z:US_MI
    ldy #.loword(::fgt_place_names)
    jsr mn_name
    jsr ev_rec_y
    lda z:US_MI
    asl
    asl
    sta z:US_MT1
    tya
    clc
    adc z:US_MT1
    clc
    adc #(.loword(::fgt_event_tab) + 4)
    tay
    jsr mn_prize                        ; (max modes: the level's prize)
    lda z:US_MCELL
    clc
    adc #11
    tax
    jsr mn_put_rom_bcd
    inc z:US_MI
    lda z:US_MI
    cmp #3
    bcc @prize
    jsl ::fgt_prog_far
    cmp z:US_MCUR
    bcs :+
    lda #MT_DIM
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_locked
    rts
:   .a16
    .i16
    lda #MT_GOLD
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_arace
    rts

events_ok:
    .a16
    .i16
    jsl ::fgt_prog_far
    cmp z:US_MCUR
    bcs :+
    lda #SFX::menu_deny
    jmp menu_sfx
:   .a16
    .i16
    jsr mn_cur_model
    bcc :+
    lda #SFX::menu_deny
    jmp menu_sfx
:   .a16
    .i16
    ; ---- hand the race its orders ------------------------------------------
    pha                                 ; the player's model
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_slot_levels                  ; US_LV = the player's tuned levels
    ldx #0
:   lda a:US_LV, x
    sta a:US_GRID + GR_LV, x            ; five words -> car 0's levels
    inx
    inx
    cpx #10
    bcc :-
    lda a:US_SAV + SV_CAR
    and #255
    jsr mn_slot_x
    lda a:US_SAV + SVC_PAINT, x
    and #255
    sta a:US_GRID + GR_PAINT
    pla
    sta a:US_GRID + GR_MODEL
    sep #$20
    .a8
    lda a:US_LVFIN                      ; its gearbox and final drive
    asl                                 ; (fgtr_stats: GR_GEAR)
    ora a:US_LVGB
    sta a:US_GRID + GR_GEAR
    rep #$20
    .a16
    stz a:US_GRID + GR_DRV
    jsr ev_rec_y
    sep #$20
    .a8
    lda a:fgt_event_tab + 0, y
    sta f:US_TRACK_LONG
    lda a:fgt_event_tab + 1, y
    sta f:US_LAPS_LONG
    lda z:US_MCUR
    sta f:US_EVENT_LONG
    rep #$20
    .a16
    ; ---- the five rivals: model, tune, paint -------------------------------
    lda a:US_SAV + SV_OPT
    and #OPT_HARD
    beq @normal
    lda z:US_MCUR                       ; HARD: the event's field from
    asl                                 ; fgt_event_hard (20 bytes an event),
    asl                                 ; read through the same fgt_event_tab
    sta z:US_MT1                        ; offsets: Y is its distance from it
    asl
    asl
    clc
    adc z:US_MT1                        ; event * 20
    clc
    adc #.loword(::fgt_event_hard - ::fgt_event_tab)
    tay
    bra @rivals
@normal:
    .a16
    .i16
    tya
    clc
    adc #28                             ; past track/laps and six prizes
    tay
@rivals:
    .a16
    .i16
    ldx #GR_REC                         ; car 1's grid record
@rival:
    .a16
    .i16
    lda a:fgt_event_tab + 0, y
    and #255
    sta a:US_GRID + GR_MODEL, x
    lda a:fgt_event_tab + 2, y
    and #255
    sta a:US_GRID + GR_PAINT, x
    lda a:fgt_event_tab + 3, y
    and #255
    sta a:US_GRID + GR_DRV, x           ; who drives it
    lda a:fgt_event_tab + 1, y
    and #255
    sta z:US_MT2                        ; the tune step
    phy
    phx
    lda a:US_GRID + GR_MODEL, x
    pha
    jsr mn_base_levels
    pla
    jsr mn_caps                         ; US_MCAP: the car's ceilings, the player's
    plx
    ldy #0
    ; a rival's level: stock + its tune step, held at its car's ceiling —
    ; the same ceilings the player's car is held to (phase 2; before it a
    ; rival stopped only at 15, and HARD's last fields outran a maxed
    ; AEGIR LM). Every ceiling is at least the stock level and at most 15.
:   lda a:US_LV, y
    clc
    adc z:US_MT2
    cmp a:US_MCAP, y
    bcc :+
    lda a:US_MCAP, y
:   .a16
    .i16
    sta a:US_GRID + GR_LV, x
    inx
    inx
    iny
    iny
    cpy #10
    bcc :--
    txa
    sec
    sbc #10
    clc
    adc #GR_REC
    tax
    ply
    iny
    iny
    iny
    iny
    cpx #(GR_REC * FGT_N_CARS)
    bcc @rival
    lda #SFX::menu_select
    jsr menu_sfx
    sep #$20
    .a8
    ; ---- the circuit's music loads while this screen fades (main.asm
    ; fgt_music_tick starts it once the menu's song has faded out): the audio
    ; driver takes its data a slice a frame, and the fade's frames have the
    ; time for it — the race's first frames do not ---------------------------
    rep #$20
    .a16
    lda f:US_TRACK_LONG
    and #255                            ; (the track is a byte: its neighbour is masked off)
    tax
    sep #$20
    .a8
    lda a:::fgt_track_song, x
    inc a                               ; US_SONG_NEXT holds the id + 1
    sta f:US_SONG_NEXT_LONG
    ; ...and the screen goes to black as the menu's song fades (main.asm
    ; fgt_music_tick holds it up), the race's bank loads under the LOADING
    ; card, and the race follows from the black (tick: US_MGO)
    lda #1
    sta a:US_MGO
    rep #$20
    .a16
    sta z:US_MRELOAD                    ; 1: fading out
    sep #$20
    .a8
    jsr ::fade_start_out
    rep #$20
    .a16
    rts

; =============================================================================
; RESULTS
; =============================================================================
results_count:
    .a16
    .i16
    lda #1
    rts

results_item:
    .a16
    .i16
    ldx z:US_MCELL
    ldy #.loword(::str_continue)
    jmp ::fgtt_puts

results_detail:
    .a16
    .i16
    jsr fgsc_bars_hide
    lda #FGSH_NONE
    jsr mn_show
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_finished
    lda z:US_MPLACE
    dec a
    ldy #.loword(::fgt_place_names)
    ldx #(MD_ROW * 32 + MD_COL + 13)
    jsr mn_name
    MENU_STR ((MD_ROW + 1) * 32 + MD_COL), ::str_prize
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda z:US_MPRIZE
    tay
    ldx #((MD_ROW + 1) * 32 + MD_COL + 13)
    jsr mn_put_rom_bcd
    lda #MT_WHITE
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 2) * 32 + MD_COL), ::str_time
    ; the race time: m'ss"cc from the frames / seconds / minutes handed over
    lda a:US_RES_TIME + 4
    clc
    adc #'0'
    ldx #((MD_ROW + 2) * 32 + MD_COL + 7)
    jsr ::fgtt_putc
    lda #39
    jsr ::fgtt_putc
    lda a:US_RES_TIME + 2
    jsr res_two
    lda #34
    jsr ::fgtt_putc
    lda a:US_RES_TIME + 0               ; frames -> hundredths: * 5 / 3
    asl
    asl
    clc
    adc a:US_RES_TIME + 0
    ldy #0
:   cmp #3
    bcc :+
    sbc #3
    iny
    bra :-
:   .a16
    .i16
    tya
    jsr res_two
    lda z:US_MUNLOCK
    beq :+
    lda #MT_GREEN
    sta z:FGTT_ATTR
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_unlocked
:   .a16
    .i16
    jsl res_board_far                   ; the laps, the bests, the banners
    rts

; res_two: A = 0..99 -> two digits at cell X; X = the cell after. In/out A16
; I16.
res_two:
    .a16
    .i16
    ldy #0
:   cmp #10
    bcc :+
    sbc #10
    iny
    bra :-
:   .a16
    .i16
    pha
    tya
    clc
    adc #'0'
    jsr ::fgtt_putc
    pla
    clc
    adc #'0'
    jmp ::fgtt_putc

results_ok:
    .a16
    .i16
    lda #SFX::menu_select
    jsr menu_sfx
    sep #$20
    .a8
    lda #(Song::garage + 1)             ; the tally tune fades out first
    sta f:US_SONG_NEXT_LONG             ; (main.asm fgt_music_tick)
    rep #$20
    .a16
    lda #$FF                            ; RESULTS' wide list is not EVENTS':
    sta z:US_MBG                        ; a blanked reload, though the backdrop
    jsl fgen_pick_far                   ; is the same. EVENTS — or, once after a
    jmp menu_goto                       ; GRAND FINAL won, the ending

; =============================================================================
; RESULTS' lap board (docs/fgt/design.md §3 "Lap times and records")
; =============================================================================
; Drawn once a page draw, so it is in the far code bank (FARCODE, $FE): jsl in,
; rtl out, the text routines through their long entries (fgtt_putc_l), DB 0
; and every table read long. Its own strings are here too (fgtt_puts reads
; bank 0), written a character at a time.
;
;   row  6   LAP TIMES                 >CONTINUE
;   row  8   LAP 1  0'54"21            PERSONAL BEST
;   row  9   LAP 2  0'51"03 (gold:           0'51"03
;   ...             the quickest)
;   row 11                             HARD RECORD  (int26: the race's level's)
;   row 12                             ACE   0'41"35
;   row 15   TOTAL  1'45"24
;   row 17        NEW PERSONAL BEST    (gold, one row a banner)
;   row 18        NEW COURSE RECORD
RB_LAPS   = 6 * 32 + 2                  ; "LAP TIMES"
RB_LAP0   = 8 * 32 + 2                  ; the first lap's row (one row a lap)
RB_TIME   = 6                           ; ...its time, this many cells on
RB_TOTAL  = 15 * 32 + 2
RB_PB     = 8 * 32 + 16                 ; (under CONTINUE)
RB_CR     = 11 * 32 + 16
RB_RTIME  = 6                           ; a best's time: a row down, this many on
RB_BANNER = 17 * 32 + 7
.assert (RB_LAP0 / 32) + FGT_MAX_LAPS < RB_TOTAL / 32, error, "menu: the laps run into TOTAL"

.pushseg
.segment "FARCODE"
rb_strs:
rb_s_laps:  .asciiz "LAP TIMES"
rb_s_lap:   .asciiz "LAP"
rb_s_total: .asciiz "TOTAL"
rb_s_pb:    .asciiz "PERSONAL BEST"
rb_s_cr:    .asciiz "RECORD"            ; (int26) after the level's name: "HARD RECORD"
rb_s_newpb: .asciiz "NEW PERSONAL BEST"
rb_s_newcr: .asciiz "NEW COURSE RECORD"
rb_s_t160:  .asciiz "0-160"             ; (the tune shop's acceleration line:
rb_s_t100:  .asciiz "0-100"             ;  km/h, or mph)
rb_s_final: .asciiz "FINAL"             ; (the tune shop's final drive row:
rb_s_fin0:  .asciiz " STD "             ;  each name five cells)
rb_s_fin1:  .asciiz "SHORT"
rb_s_fin2:  .asciiz "LONG "

; each string's offset in rb_strs (rb_puts reads it there, long)
RBS_LAPS  = rb_s_laps - rb_strs
RBS_LAP   = rb_s_lap - rb_strs
RBS_TOTAL = rb_s_total - rb_strs
RBS_PB    = rb_s_pb - rb_strs
RBS_CR    = rb_s_cr - rb_strs
RBS_NEWPB = rb_s_newpb - rb_strs
RBS_NEWCR = rb_s_newcr - rb_strs
RBS_T160  = rb_s_t160 - rb_strs
RBS_T100  = rb_s_t100 - rb_strs
RBS_FINAL = rb_s_final - rb_strs
RBS_FIN0  = rb_s_fin0 - rb_strs
RBS_FIN1  = rb_s_fin1 - rb_strs
RBS_FIN2  = rb_s_fin2 - rb_strs

; rb_puts: the string at rb_strs + X, from cell Y; Y = the cell after.
; In/out A16 I16. Clobbers A, X.
rb_puts:
    .a16
    .i16
    lda f:rb_strs, x
    and #255
    beq @done
    phx
    tyx
    jsl ::fgtt_putc_l
    txy
    plx
    inx
    bra rb_puts
@done:
    .a16
    .i16
    rts

; rb_two: A = 0..99 -> two digits at cell X; X = the cell after. In/out A16
; I16. Clobbers A, Y.
rb_two:
    .a16
    .i16
    ldy #0
:   cmp #10
    bcc :+
    sbc #10
    iny
    bra :-
:   .a16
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

; rb_time: A = race ticks (1/60 s, 0..35999) -> m'ss"cc at cell X, the race
; clock's own readout (hundredths = ticks * 5 / 3); X = the cell after.
; In/out A16 I16. Clobbers A, Y.
; WIDTH-RISK: every pha / pla / ply here is in A16 / I16 (two bytes each).
rb_time:
    .a16
    .i16
    ldy #0
:   cmp #(60 * 60)                      ; (a minute, in ticks)
    bcc :+
    sbc #(60 * 60)
    iny
    bra :-
:   .a16
    .i16
    pha                                 ; the ticks within the minute
    tya
    clc
    adc #'0'
    jsl ::fgtt_putc_l
    lda #39                             ; '
    jsl ::fgtt_putc_l
    pla
    ldy #0
:   cmp #60
    bcc :+
    sbc #60
    iny
    bra :-
:   .a16
    .i16
    pha                                 ; the ticks within the second
    tya
    jsr rb_two
    lda #34                             ; "
    jsl ::fgtt_putc_l
    pla
    pha
    asl
    asl
    clc
    adc 1, s                            ; * 5
    ply
    ldy #0
:   cmp #3
    bcc :+
    sbc #3
    iny
    bra :-
:   .a16
    .i16
    tya
    jmp rb_two

; --- res_board_far: RESULTS' lap board -----------------------------------------
; CONTRACT res_board_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_LAPT / US_LAPN (the race's splits), US_TRACK, US_LEVEL,
;             US_SAV (SV_PB), US_REC, US_RES_REC (what res_apply found)
;   out:      the board's text on the surface: every lap (the quickest in
;             gold), their total, the career's best lap here and the course
;             record at the race's level (int26: labelled with the level's
;             name, "HARD RECORD") with its holder, and a gold banner a row for a new
;             personal best and a new course record
;   clobbers: A, X, Y, N, Z, C, FGTT_ATTR, US_MI, US_MCELL, US_MT0, US_MT2
;   assumes:  called with jsl from results_detail (the list is drawn)
;   tail:     rtl
res_board_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "res_board_far"
    lda #MT_WHITE
    sta z:FGTT_ATTR
    ldy #RB_LAPS
    ldx #RBS_LAPS
    jsr rb_puts
    ldy #RB_TOTAL
    ldx #RBS_TOTAL
    jsr rb_puts
    ldy #RB_PB
    ldx #RBS_PB
    jsr rb_puts
    ; (int26) the record's label names the race's level: "MAX 9X RECORD"
    jsr ::fgsv_race_lv
    ldx #RB_CR
    jsl ::fgt_lvname_far                ; (X: the cell after the name)
    inx                                 ; (a blank cell)
    txy
    ldx #RBS_CR
    jsr rb_puts
    ; ---- the laps -----------------------------------------------------------
    lda f:US_LAPN_LONG
    and #255
    bne :+
    rtl                                 ; (no race's laps: nothing more)
:   .a16
    .i16
    asl
    sta z:US_MT0                        ; laps * 2
    jsr ::fgsv_best
    sty z:US_MT2                        ; the quickest's index * 2
    stz z:US_MI
    lda #RB_LAP0
    sta z:US_MCELL
@lap:
    .a16
    .i16
    ldx #MT_WHITE
    lda z:US_MI
    cmp z:US_MT2
    bne :+
    ldx #MT_GOLD
:   .a16
    .i16
    stx z:FGTT_ATTR
    ldy z:US_MCELL
    ldx #RBS_LAP
    jsr rb_puts
    tyx
    inx                                 ; LAP n
    lda z:US_MI
    lsr
    clc
    adc #'1'
    jsl ::fgtt_putc_l
    ldx z:US_MI
    lda f:::US_LAPT_LONG, x
    pha
    lda z:US_MCELL
    clc
    adc #RB_TIME
    tax
    pla
    jsr rb_time
    lda z:US_MCELL
    clc
    adc #32
    sta z:US_MCELL
    inc z:US_MI
    inc z:US_MI
    lda z:US_MI
    cmp z:US_MT0
    bcc @lap
    ; ---- their total: the race time ------------------------------------------
    lda #MT_WHITE
    sta z:FGTT_ATTR
    ldx z:US_MT0
    lda #0
:   dex
    dex
    bmi :+
    clc
    adc f:::US_LAPT_LONG, x
    bra :-
:   .a16
    .i16
    ldx #(RB_TOTAL + RB_TIME)
    jsr rb_time
    ; ---- the career's best lap here, and the course record -------------------
    jsr ::fgsv_pb_x                     ; (revisits: the layout's best-lap word)
    lda f:::FGSV_WRAM, x
    beq :+                              ; (none: nothing to show)
    ldx #(RB_PB + 32 + RB_RTIME)
    jsr rb_time
:   .a16
    .i16
    jsr ::fgsv_cr_x                     ; (int26) the race's level's table, its layout
    stx z:US_MT2                        ; the record, from LR_TAB
    lda f:US_REC_LONG + LR_TAB + CRR_TIME, x
    ldx #(RB_CR + 32 + RB_RTIME)
    jsr rb_time
    stz z:US_MI
@who:
    .a16
    .i16
    lda z:US_MT2
    clc
    adc z:US_MI
    tax
    lda f:US_REC_LONG + LR_TAB + CRR_NAME, x
    and #255
    pha
    lda #(RB_CR + 32)
    clc
    adc z:US_MI
    tax
    pla
    jsl ::fgtt_putc_l
    inc z:US_MI
    lda z:US_MI
    cmp #3
    bcc @who
    ; ---- the banners: one row each -------------------------------------------
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda #RB_BANNER
    sta z:US_MCELL
    lda f:US_RES_REC_LONG
    and #RES_NEW_PB
    beq :+
    ldy z:US_MCELL
    ldx #RBS_NEWPB
    jsr rb_puts
    lda z:US_MCELL
    clc
    adc #32
    sta z:US_MCELL
:   .a16
    .i16
    lda f:US_RES_REC_LONG
    and #RES_NEW_CR
    beq :+
    ldy z:US_MCELL
    ldx #RBS_NEWCR
    jsr rb_puts
:   .a16
    .i16
    lda #MT_WHITE
    sta z:FGTT_ATTR
    rtl

; =============================================================================
; the tune shop's acceleration line (row MD_ROW + 3; tools/fgt/gearing.py)
; =============================================================================
; "0-160 3.90~3.35" ('~' is the font's arrow, MT_ARROW): the race ticks from
; rest to 160 km/h (100 mph with OPT_MPH), on the throttle alone, as seconds
; — the car as it is (white), and, green after the arrow, as the part on
; offer would make it when that differs. Every part that changes the engine
; or the gearing shows here:
; the gearbox parts' reshape (which moves no stat bar), and an engine part's
; ACC or TOP. The times are the generator's (gen_game_data.sprint_ticks,
; per combo record and ACC level), the kernel's own arithmetic.
MDA_CELL = (MD_ROW + 3) * 32 + MD_COL
.assert MD_COL + 15 < MD_BARS, error, "menu: the 0-160 line's new time (+11..+14) runs into the BRK label"
MDA_FIN_ROW = 20                        ; the final drive's row (int9 M2): over the
                                        ; backdrop, under the turntable
; CONTRACT md_accel_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the car's model; US_LV / US_LVGB the car as it is, US_MLV /
;             US_MGB as the offer would make it (shop_preview or md_same)
;   out:      the line drawn; FGTT_ATTR white
;   clobbers: A, X, Y, N, Z, C, US_MT0..US_MT2, US_MBCD
;   assumes:  called with jsl
;   tail:     rtl
md_accel_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "md_accel_far"
    and #7
    sta z:US_MT2                        ; the model
    lda #MT_WHITE
    sta z:FGTT_ATTR
    ldx #RBS_T160
    lda a:US_SAV + SV_OPT
    and #OPT_MPH
    beq :+
    ldx #RBS_T100
:   .a16
    .i16
    ldy #MDA_CELL
    jsr rb_puts
    lda a:US_LVFIN
    asl
    ora a:US_LVGB
    ldx a:US_LV + 2
    ldy a:US_LV + 0
    jsr mda_ticks
    sta z:US_MT1                        ; (mda_ticks keeps US_MT1 and US_MT2)
    asl                                 ; (pairs of ticks)
    ldx #(MDA_CELL + 6)
    jsr mda_time
    jsr mda_final
    lda a:US_LVFIN
    asl
    ora a:US_MGB
    ldx a:US_MLV + 2
    ldy a:US_MLV + 0
    jsr mda_ticks
    cmp z:US_MT1
    beq @same
    pha
    lda #MT_GREEN
    sta z:FGTT_ATTR
    lda #MT_ARROW                       ; hard against the time before it: the
    ldx #(MDA_CELL + 10)                ; arrow is one cell, so the new time
    jsl ::fgtt_putc_l                   ; (+11..+14) leaves +15 blank before
    pla                                 ; the BRK label (MD_BARS)
    asl                                 ; (pairs of ticks)
    jsr mda_time
    lda #MT_WHITE
    sta z:FGTT_ATTR
@same:
    .a16
    .i16
    rtl

; mda_final: the final drive row (MDA_FIN_CELL): "FINAL < STD >", the arrows
; where left / right can still move it (shop_lr). In/out A16 I16. Clobbers
; A, X, Y.
MDA_FIN_CELL = MDA_FIN_ROW * 32 + MD_COL
mda_final:
    .a16
    .i16
    ldx #RBS_FINAL
    ldy #MDA_FIN_CELL
    jsr rb_puts
    lda a:US_LVFIN
    and #3
    tax
    lda #' '
    cpx #1
    beq :+                              ; (SHORT: nothing shorter)
    lda #'<'
:   .a16
    .i16
    phx
    ldx #(MDA_FIN_CELL + 6)
    jsl ::fgtt_putc_l
    plx
    lda f:mda_fin_s, x
    and #255
    phx
    tax
    ldy #(MDA_FIN_CELL + 7)
    jsr rb_puts
    plx
    lda #' '
    cpx #2
    beq :+                              ; (LONG: nothing longer)
    lda #'>'
:   .a16
    .i16
    ldx #(MDA_FIN_CELL + 12)
    jsl ::fgtt_putc_l
    rts
mda_fin_s: .byte RBS_FIN0, RBS_FIN1, RBS_FIN2, RBS_FIN0

; mda_ticks: the time to the line's speed (pairs of race ticks: the record's
; byte) for car US_MT2 with gearing byte
; A (GR_GEAR), TOP level X and ACC level Y (each 0..15): its combo record's
; (GPTR, as fgtr_stats finds it). In/out A16 I16. Clobbers A, X, US_MT0,
; US_MBCD; Y, US_MT1 and US_MT2 kept.
mda_ticks:
    .a16
    .i16
    phy                                 ; the ACC level
    phx                                 ; the TOP level
    and #7
    sta z:US_MT0
    lsr
    cmp #FGT_N_FINALS
    bcc :+
    lda #0
:   .a16
    .i16
    sta z:US_MBCD                       ; the final drive
    lda z:US_MT0
    lsr                                 ; C = the gearbox slot
    lda z:US_MT2
    rol                                 ; model * 2 + slot
    sta z:US_MT0
    asl
    adc z:US_MT0                        ; * 3 (C clear: small)
    adc z:US_MBCD                       ; + the final drive
    asl
    asl
    asl
    asl                                 ; * 16
    adc 1,s                             ; + TOP
    asl
    tax
    pla
    lda f:fgt_stats_bin + FGT_OFF_GPTR, x
    clc
    adc 1,s                             ; + ACC
    tax
    pla
    lda a:US_SAV + SV_OPT
    and #OPT_MPH
    bne :+
    lda f:fgt_stats_bin + FGT_GC_T160, x
    and #255
    rts
:   .a16
    .i16
    lda f:fgt_stats_bin + FGT_GC_T100M, x
    and #255
    rts

; mda_time: A race ticks (0..510) as "S.HH" seconds from cell X; X = the
; cell after. In/out A16 I16. Clobbers A, X, Y.
mda_time:
    .a16
    .i16
    ldy #0
:   cmp #60
    bcc :+
    sbc #60                             ; (C set)
    iny
    bra :-
:   .a16
    .i16
    pha                                 ; the ticks past the second
    tya
    clc
    adc #'0'
    jsl ::fgtt_putc_l
    lda #'.'
    jsl ::fgtt_putc_l
    pla
    phx
    tax
    lda f:mda_hund, x
    and #255
    plx
    ldy #0
:   cmp #10
    bcc :+
    sbc #10
    iny
    bra :-
:   .a16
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

; hundredths of a second in r race ticks (0..59): r * 100 / 60
mda_hund:
    .repeat 60, R
        .byte R * 100 / 60
    .endrepeat
    .byte 0                             ; (the A16 read of the last entry)
.popseg

; res_apply: bank the race just run — prize money, best place, the next
; event's unlock — and save. Runs once, when the results page is entered with
; a place waiting in US_RES_PLACE. In/out A16 I16.
res_apply:
    .a16
    .i16
    stz z:US_MUNLOCK
    sep #$20
    .a8
    lda f:US_RES_PLACE_LONG
    rep #$20
    .a16
    and #255
    bne :+
    rts                                 ; nothing waiting (the page was redrawn)
:   .a16
    .i16
    sta z:US_MPLACE
    sep #$20
    .a8
    lda #0
    sta f:US_RES_PLACE_LONG
    lda f:US_EVENT_LONG
    rep #$20
    .a16
    and #255
    sta z:US_MCUR                       ; the event raced (ev_rec_y reads it)
    ; ---- prize = the event's table entry for this place ---------------------
    jsr ev_rec_y
    lda z:US_MPLACE
    asl
    asl                                 ; place * 4 (place 1 -> +4)
    sta z:US_MT1
    tya
    clc
    adc z:US_MT1
    clc
    adc #.loword(::fgt_event_tab)
    tay
    lda #FGT_MONEY_RES                  ; (max modes: the level's prize, kept
    jsl ::fgt_money_far                 ;  for RESULTS in US_MONEY + 8)
    sty z:US_MPRIZE
    jsr mn_earn
    ; ---- the last place: where the next race's grid puts the player
    ; (fgt_race.asm fgtr_slot) ----------------------------------------------
    sep #$20
    .a8
    lda z:US_MPLACE
    sta a:US_SAV + SV_LAST
    rep #$20
    .a16
    ; ---- best place ---------------------------------------------------------
    ldx z:US_MCUR
    lda a:US_SAV + SV_BEST, x
    and #255
    beq @better
    cmp z:US_MPLACE
    bcc @prog
@better:
    .a16
    .i16
    sep #$20
    .a8
    lda z:US_MPLACE
    sta a:US_SAV + SV_BEST, x
    rep #$20
    .a16
@prog:
    .a16
    .i16
    ; ---- a podium in the newest event opens the next (max modes: on HARD
    ; the top two, on every MAX a win: fgt_level.asm fgt_unlock_far; int17:
    ; on a MAX level the newest event of its own climb, fgt_prog_far) -------
    lda z:US_MPLACE
    jsl ::fgt_unlock_far
    bcs @save
    jsl ::fgt_prog_far
    cmp z:US_MCUR
    bne @save
    cmp #(FGT_N_EVENTS - 1)
    bcs @save
    inc a
    jsl ::fgt_prog_set_far
    inc z:US_MUNLOCK
@save:
    .a16
    .i16
    inc a:US_SAV + SV_DAY
    stz z:US_MCUR
    jsl ::fgsv_laps_far                 ; the best lap: a personal best, a record?
    jsl fgen_win_far                    ; the GRAND FINAL won: the CHAMPION mark,
                                        ; and an ending owed
    jsl ::fgt_run_norm_far              ; (int17) a level it opened: its climb
    jmp ::fgsv_save                     ; starts at ROOKIE CUP 1

; =============================================================================
; DRIVERS (the battery's three careers)
; =============================================================================
; The page reads each slot INTO the live block to show it, so the block holds
; whichever slot was read last: the cursor's, once the detail strip is drawn.
; mn_slot_a: make A (0..2) the current battery slot. In/out A16 I16.
mn_slot_a:
    .a16
    .i16
    sep #$20
    .a8
    sta f:US_SLOT_LONG
    rep #$20
    .a16
    rts

file_count:
    .a16
    .i16
    lda #FGT_SLOTS
    rts

file_item:
    .a16
    .i16
    lda z:US_MI
    jsr mn_slot_a
    lda z:US_MI
    clc
    adc #'1'
    ldx z:US_MCELL
    jsr ::fgtt_putc
    inx
    inx
    phx
    jsr ::fgsv_read
    plx
    bcs @new
    ldy #0
@letter:
    .a16
    .i16
    lda a:US_SAV + SV_NAME, y
    and #255
    jsr ::fgtt_putc
    iny
    cpy #3
    bcc @letter
    rts
@new:
    .a16
    .i16
    ldy #.loword(::str_new)
    jmp ::fgtt_puts

file_detail:
    .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_a
    jsr ::fgsv_read
    bcc @have
    jsr fgsc_bars_hide
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_newcareer
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_astart
    lda #FGSH_NONE
    jmp mn_show
@have:
    .a16
    .i16
    lda #MT_GOLD
    sta z:FGTT_ATTR
    lda #FGT_FONT_CREDITS
    ldx #((MD_ROW + 3) * 32 + MD_COL)
    jsr ::fgtt_putc
    ldy #SV_CREDITS
    ldx #((MD_ROW + 3) * 32 + MD_COL + 9)
    jsr mn_put_bcd
    lda #MT_WHITE
    sta z:FGTT_ATTR
    lda z:US_MARM
    beq :+
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_fsure
    jmp home_detail
:   .a16
    .i16
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_fplay
    jmp home_detail                     ; ...and its car, as HOME shows it

file_ok:
    .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_a
    jsr ::fgsv_read
    bcs @new
    jsr mn_open                         ; (a no-op: DRIVERS is never shown in
                                        ; a DEBUG session, mn_debug_enter)
    lda #SFX::menu_select
    jsr menu_sfx
    lda #MP_HOME
    jmp menu_goto
@new:
    .a16
    .i16
    jsr ::fgsv_new                      ; (saved when the initials are in)
    lda #SFX::menu_select
    jsr menu_sfx
    lda #MP_NAME
    jmp menu_goto

; Y: erase the career under the cursor — asked twice, like a sale. Refused in
; a DEBUG session, which writes nothing to the battery.
file_erase:
    .a16
    .i16
    lda z:US_MCUR
    jsr mn_slot_a
    jsr ::fgsv_read
    bcs @refuse                         ; nothing there to erase
    sep #$20
    .a8
    lda f:US_CODE_LONG
    rep #$20                            ; (keeps Z: US_CODE is one byte)
    .a16
    beq :+                              ; (DEBUG: the battery is not written)
@refuse:
    .a16
    .i16
    stz z:US_MARM
    lda #SFX::menu_deny
    jmp menu_sfx
:   .a16
    .i16
    lda z:US_MCUR
    inc a
    cmp z:US_MARM
    beq :+
    sta z:US_MARM                       ; the first press: ask
    lda #SFX::menu_move
    jsr menu_sfx
    jmp menu_draw
:   .a16
    .i16
    stz z:US_MARM
    jsr ::fgsv_erase
    lda #SFX::menu_back
    jsr menu_sfx
    jmp menu_draw

; =============================================================================
; NEW DRIVER (three initials)
; =============================================================================
; The era's entry screen: the three letters in a row, the one being set
; between an up and a down chevron. Up / down turn it round the alphabet
; (held, they repeat), left / right move between the letters, A moves on to
; the next one (and on the last, finishes), START finishes from anywhere, B
; abandons the driver. US_MCUR is the letter being set (0..2); the page has
; no list, so the menu's own cursor and list keys never see it (tick hands
; every press to name_input_far first).
NM_ROW  = ML_ROW0 + 3                   ; the letters' row
NM_COL  = 18                            ; the first letter's column
NM_STEP = 4                             ; columns from one letter to the next

name_count:
    .a16
    .i16
    lda #0
    rts

name_item:
    .a16
    .i16
    rts

; name_detail: the page table's entry (a bank-$80 address) for the far body.
; In/out A16 I16.
name_detail:
    .a16
    .i16
    jsl name_detail_far
    rts

; The page's draw and its keys run on the menu's frames only, never in a race
; or the NMI, so they are in the far code bank (FARCODE, $FE; int25
; remediation F1: ROM0's headroom): jsl in, rtl out, DB 0 (US_SAV is low work
; RAM, read absolute), the bank-$80 routines through their long entries —
; fgtt_putc_l / fgtt_puts_l (fgt_text), the music test's mt_sfx_l / mt_goto_l /
; mt_bars_l / mt_show_l (menu_music.asm) and the three below. The strings stay
; in bank 0 (fgtt_puts reads bank 0).
.pushseg
.segment "FARCODE"
; NAME_STR cell, string: MENU_STR through the long entry. In/out A16 I16.
.macro NAME_STR cell, str
    ldx #(cell)
    ldy #.loword(str)
    jsl ::fgtt_puts_l
.endmacro

; name_detail_far: the three letters, the strip, no car. In/out A16 I16 (jsl).
name_detail_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "name_detail_far"
    jsl mt_bars_l
    ; ---- the three letters, the one being set in gold between chevrons -----
    ldy #0
@letter:
    .a16
    .i16
    tya
    asl
    asl                                 ; * NM_STEP
    clc
    adc #(NM_ROW * 32 + NM_COL)
    tax
    lda #MT_WHITE
    cpy z:US_MCUR
    bne :+
    lda #MT_GOLD
:   .a16
    .i16
    sta z:FGTT_ATTR
    lda a:US_SAV + SV_NAME, y
    and #255
    phx
    jsl ::fgtt_putc_l
    plx
    cpy z:US_MCUR
    bne @next
    phx
    txa
    sec
    sbc #32                             ; the row above
    tax
    lda #'^'
    jsl ::fgtt_putc_l
    pla
    clc
    adc #32                             ; the row below
    tax
    lda #'v'
    jsl ::fgtt_putc_l
@next:
    .a16
    .i16
    iny
    cpy #3
    bcc @letter
    .assert NM_STEP = 4, error, "menu: name_detail_far multiplies by NM_STEP with two shifts"
    ; ---- the strip: the initials, and the keys ------------------------------
    lda #MT_WHITE
    sta z:FGTT_ATTR
    NAME_STR (MD_ROW * 32 + MD_COL), ::str_initials
    lda #MT_GOLD
    sta z:FGTT_ATTR
    ldx #(MD_ROW * 32 + MD_COL + 15)
    ldy #0
:   lda a:US_SAV + SV_NAME, y
    and #255
    jsl ::fgtt_putc_l
    iny
    cpy #3
    bcc :-
    lda #MT_WHITE
    sta z:FGTT_ATTR
    NAME_STR ((MD_ROW + 2) * 32 + MD_COL), ::str_name_h1
    NAME_STR ((MD_ROW + 3) * 32 + MD_COL), ::str_name_h2
    NAME_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_name_h3
    lda #FGSH_NONE                      ; mn_show of FGSH_NONE: no car, no badge
    ldx #FGSH_NONE
    jsl mt_show_l
    rtl

; name_input_far: every press on this page (tick: jsl, then rts). In/out A16
; I16 (jsl).
name_input_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "name_input_far"
    ; ---- up / down: the letter, round the alphabet; held, it repeats ---------
    lda z:ES_INP_CUR
    and #(JOY_UP | JOY_DOWN)
    bne :+
    stz z:US_MREP
    bra @lr
:   .a16
    .i16
    lda z:US_MREP
    cmp #$FFFF
    beq @lr                             ; (held in from before: not until released)
    inc a
    cmp #24
    bcc :+
    lda #20                             ; (held: again every fourth frame)
:   .a16
    .i16
    sta z:US_MREP
    cmp #1
    beq @turn                           ; the press itself
    cmp #20
    bne @lr
@turn:
    .a16
    .i16
    ldy z:US_MCUR
    lda a:US_SAV + SV_NAME, y
    and #255
    sta z:US_MT0
    lda z:ES_INP_CUR
    and #JOY_UP
    beq @down
    lda z:US_MT0
    inc a
    cmp #('Z' + 1)
    bcc @set
    lda #'A'
    bra @set
@down:
    .a16
    .i16
    lda z:US_MT0
    dec a
    cmp #'A'
    bcs @set
    lda #'Z'
@set:
    .a16
    .i16
    sep #$20
    .a8
    sta a:US_SAV + SV_NAME, y
    rep #$20
    .a16
    lda #SFX::menu_move
    jsl mt_sfx_l
    jsl menu_draw_l                     ; ...and on: a press this same frame
    ; ---- left / right: the letter being set --------------------------------
@lr:
    .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_LEFT
    beq :+
    lda z:US_MCUR
    beq @deny                           ; already on the first
    dec z:US_MCUR
    bra @moved
:   .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_RIGHT
    beq @ok
    lda z:US_MCUR
    cmp #2
    bcs @deny                           ; already on the last
    inc z:US_MCUR
@moved:
    .a16
    .i16
    lda #SFX::menu_move
    jsl mt_sfx_l
    jsl menu_draw_l
    rtl
@deny:
    .a16
    .i16
    lda #SFX::menu_deny
    jsl mt_sfx_l
    rtl
    ; ---- A: the next letter (from the last: done); START: done --------------
@ok:
    .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_START
    bne @done
    lda z:ES_INP_PRESS
    and #JOY_A
    beq @back
    lda z:US_MCUR
    cmp #2
    bcc :+
@done:
    .a16
    .i16
    jsl fgsv_save_l                     ; the career begins: saved to its slot
    jsl mn_open_l                       ; (a no-op: NEW DRIVER is never shown
                                        ; in a DEBUG session, mn_debug_enter)
    lda #SFX::menu_select
    jsl mt_sfx_l
    lda #MP_HOME
    jsl mt_goto_l
    rtl
:   .a16
    .i16
    inc z:US_MCUR
    bra @moved
    ; ---- B: abandon the driver (nothing was written to the battery). Never
    ; in a DEBUG session: this page is reached only from DRIVERS' A, and
    ; DRIVERS is never shown in one (mn_debug_enter) -----------------------
@back:
    .a16
    .i16
    lda z:ES_INP_PRESS
    and #JOY_B
    bne :+
    rtl
:   .a16
    .i16
    lda #SFX::menu_back
    jsl mt_sfx_l
    lda #MP_FILE
    jsl mt_goto_l
    rtl
.popseg

; --- thunks for the page's far code: bank $80 routines behind a jsr, the same
; registers, widths and flags in and out; the contracts are the routines'.
menu_draw_l:
    .a16
    .i16
    jsr menu_draw
    rtl
fgsv_save_l:
    .a16
    .i16
    jsr ::fgsv_save
    rtl
mn_open_l:
    .a16
    .i16
    jsr mn_open
    rtl

; name_ok: (the page table's A action; name_input_far takes every press first, so
; this is never reached — it is here so the table has no hole)
name_ok:
    .a16
    .i16
    rts

; =============================================================================
; OPTIONS (kept with the career)
; =============================================================================
options_count:
    .a16
    .i16
    lda #3
    rts

options_item:
    .a16
    .i16
    lda z:US_MI
    ldy #.loword(::fgt_opt_names)
    ldx z:US_MCELL
    jsr mn_name
    lda z:US_MCELL
    clc
    adc #8
    tax
    lda z:US_MI
    bne @gears
    ldy #.loword(::str_o_kmh)
    lda a:US_SAV + SV_OPT
    and #OPT_MPH
    beq :+
    ldy #.loword(::str_o_mph)
:   .a16
    .i16
    jmp ::fgtt_puts
@gears:
    .a16
    .i16
    cmp #2
    bne @auto
    jsl ::fgt_level_far                 ; the difficulty: its level's name
    jsl ::fgt_lvname_far                ; (max modes; X is the cell)
    rts
@auto:
    .a16
    .i16
    ldy #.loword(::str_o_auto)
    lda a:US_SAV + SV_OPT
    and #OPT_MANUAL
    beq :+
    ldy #.loword(::str_o_manual)
:   .a16
    .i16
    jmp ::fgtt_puts

options_detail:
    .a16
    .i16
    jsr fgsc_bars_hide
    lda z:US_MCUR
    bne @gears
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_o_s1
    MENU_STR ((MD_ROW + 1) * 32 + MD_COL), ::str_o_s2
    MENU_STR ((MD_ROW + 2) * 32 + MD_COL), ::str_o_s3
    bra @help
@gears:
    .a16
    .i16
    cmp #2
    beq @help                           ; LEVEL: its name on its row and the
    MENU_STR (MD_ROW * 32 + MD_COL), ::str_o_g1   ; controls, no more (the
                                                  ; owner: what a level does
                                                  ; needs no telling)
    MENU_STR ((MD_ROW + 1) * 32 + MD_COL), ::str_o_g2
@help:
    .a16
    .i16
    MENU_STR ((MD_ROW + 3) * 32 + MD_COL), ::str_o_lr
    MENU_STR ((MD_ROW + 4) * 32 + MD_COL), ::str_o_h
    lda #FGSH_NONE
    jmp mn_show

; A: the option under the cursor changes over, and is saved.
options_ok:
    .a16
    .i16
    lda z:US_MCUR
    cmp #2
    beq options_lv                      ; LEVEL: one up, and round
    jsr options_bit
    eor a:US_SAV + SV_OPT               ; (a word: the byte above, SV_LEVEL, is its own again)
options_set:
    .a16
    .i16
    sta a:US_SAV + SV_OPT
    jsr ::fgsv_save
    lda #SFX::menu_select
    jsr menu_sfx
    jmp menu_draw

; left / right CHOOSE: left the first value (KM/H, AUTO, NORMAL), right the
; second (MPH, MANUAL, HARD); a press that changes nothing saves nothing.
options_lr:
    .a16
    .i16
    lda z:US_MCUR
    cmp #2
    beq options_lv
    jsr options_bit
    sta z:US_MT0
    lda z:ES_INP_PRESS
    and #JOY_RIGHT
    beq @left
    lda z:US_MT0
    and a:US_SAV + SV_OPT
    bne @same
    lda z:US_MT0
    ora a:US_SAV + SV_OPT
    bra options_set
@left:
    .a16
    .i16
    lda z:US_MT0
    and a:US_SAV + SV_OPT
    beq @same
    lda z:US_MT0
    eor a:US_SAV + SV_OPT
    bra options_set
@same:
    .a16
    .i16
    lda #SFX::menu_deny
    jmp menu_sfx

; options_lv: LEVEL (max modes): right one level up, left one down (refused
; past the top OPEN level and NORMAL), A one up and round to NORMAL after the
; top open level (int16: fgt_level_top_far) — the
; level byte and HARD's bit stored as the options word and saved
; (opt_lv_step_far). In/out A16 I16.
options_lv:
    .a16
    .i16
    jsl opt_lv_step_far
    bcc options_set
    lda #SFX::menu_deny
    jmp menu_sfx

; options_bit: A = the OPT_* bit of SPEED or GEARS under the cursor (LEVEL is
; options_lv's). In/out A16 I16.
options_bit:
    .a16
    .i16
    lda z:US_MCUR
    beq :+
    lda #OPT_MANUAL
    rts
:   .a16
    .i16
    lda #OPT_MPH
    rts

; =============================================================================
; the difficulty's line (max modes: docs/fgt/design.md §1.2 "Difficulty")
; =============================================================================
; Drawn once a page draw, so in the far code bank: jsl in, rtl out, DB 0, the
; string written a character at a time through rb_puts (read long from
; rb_strs + X: it is in the same bank). OPTIONS names the level on its row
; and says no more about it (the owner: "It's obvious to a human player that
; to progress you up the difficulty").
.pushseg
.segment "FARCODE"
lv_s_level: .asciiz "LEVEL"

; mn_lvline_far: HOME's and EVENTS' line: LEVEL (dim) and the career's level
; (gold) on the detail strip's fourth row. In/out A16 I16 (jsl). Clobbers A,
; X, Y; FGTT_ATTR left white.
mn_lvline_far:
    .a16
    .i16
    lda #MT_DIM
    sta z:FGTT_ATTR
    ldx #(lv_s_level - rb_strs)
    ldy #((MD_ROW + 3) * 32 + MD_COL)
    jsr rb_puts
    lda #MT_GOLD
    sta z:FGTT_ATTR
    jsl ::fgt_level_far
    ldx #((MD_ROW + 3) * 32 + MD_COL + 6)
    jsl ::fgt_lvname_far
    lda #MT_WHITE
    sta z:FGTT_ATTR
    rtl

; opt_lv_step_far: LEVEL's press — right one up, left one down, A one up
; and round, through the OPEN levels only (int16: NORMAL and HARD always,
; each MAX level once the GRAND FINAL is won on the one below it —
; fgt_level_top_far; a locked level is never offered). Carry SET: nothing
; changes (past an end); CLEAR: A = the options word to store
; (fgt_level_set_far: OPT_HARD from HARD up, the level in the high byte).
; In/out A16 I16 (jsl). Clobbers A, X.
opt_lv_step_far:
    .a16
    .i16
    jsl ::fgt_level_top_far
    inc a
    pha                                 ; the first level not open
    jsl ::fgt_level_far
    tax
    lda z:ES_INP_PRESS
    bit #JOY_RIGHT
    bne @lvup
    bit #JOY_LEFT
    bne @lvdown
    inx                                 ; A: one up, and round
    txa
    cmp 1, s
    bcc @lvset
    ldx #FGT_LV_NORMAL
    bra @lvset
@lvup:
    .a16
    .i16
    inx
    txa
    cmp 1, s
    bcs @lvno
    bra @lvset
@lvdown:
    .a16
    .i16
    dex
    bmi @lvno
@lvset:
    .a16
    .i16
    pla
    txa
    jsl ::fgt_level_set_far
    clc
    rtl
@lvno:
    .a16
    .i16
    pla
    sec
    rtl
.popseg

; mn_part_tab: Y = the parts' name table in the career's spelling. A, X kept.
; In/out A16 I16.
mn_part_tab:
    .a16
    .i16
    pha
    ldy #.loword(::fgt_part_names)
    lda a:US_SAV + SV_OPT
    and #OPT_MPH
    beq :+
    ldy #.loword(::fgt_part_names_us)
:   .a16
    .i16
    pla
    rts

; =============================================================================
; the page tables
; =============================================================================
mp_bg:    .byte FGSC_HOME, FGSC_HOME, FGSC_HOME, FGSC_SHOP, FGSC_EVENT, FGSC_EVENT
          .byte FGSC_HOME, FGSC_HOME, FGSC_HOME
          .byte FGSC_EVENT                      ; MP_END: the ending
          .byte FGSC_HOME                       ; MP_MUSIC: HOME's (a text repaint)
.assert * - mp_bg = MP_MUSIC + 1, error, "menu: mp_bg does not reach the music test's page"
mp_back:  .byte MP_FILE, MP_HOME, MP_HOME, MP_HOME, MP_HOME, 255
          .byte 255, MP_FILE, MP_HOME
mp_alt:
    .word .loword(mn_none), .loword(garage_sell), .loword(mn_none)
    .word .loword(mn_none), .loword(mn_none), .loword(mn_none)
    .word .loword(file_erase), .loword(mn_none), .loword(mn_none)
mp_lr:
    .word .loword(mn_none), .loword(mn_none), .loword(mn_none)
    .word .loword(shop_lr), .loword(mn_none), .loword(mn_none)
    .word .loword(mn_none), .loword(mn_none), .loword(options_lr)
mp_title:
    .word .loword(::str_p_home), .loword(::str_p_garage), .loword(::str_p_dealer)
    .word .loword(::str_p_shop), .loword(::str_p_events), .loword(::str_p_results)
    .word .loword(::str_p_file), .loword(::str_p_name), .loword(::str_p_options)
mp_count:
    .word .loword(home_count), .loword(garage_count), .loword(dealer_count)
    .word .loword(shop_count), .loword(events_count), .loword(results_count)
    .word .loword(file_count), .loword(name_count), .loword(options_count)
mp_item:
    .word .loword(home_item), .loword(garage_item), .loword(dealer_item)
    .word .loword(shop_item), .loword(events_item), .loword(results_item)
    .word .loword(file_item), .loword(name_item), .loword(options_item)
mp_detail:
    .word .loword(home_page), .loword(garage_detail), .loword(dealer_detail)
    .word .loword(shop_detail), .loword(events_detail), .loword(results_detail)
    .word .loword(file_detail), .loword(name_detail), .loword(options_detail)
mp_ok:
    .word .loword(home_ok), .loword(garage_ok), .loword(dealer_ok)
    .word .loword(shop_ok), .loword(events_ok), .loword(results_ok)
    .word .loword(file_ok), .loword(name_ok), .loword(options_ok)
.assert * - mp_ok = MP_COUNT * 2, error, "menu: a page table is short"

; =============================================================================
; (nt6u) DRIVERS' exit window
; =============================================================================
; The owner: "After you press start and get into the game, there's no way to
; back out to the start so you can enter our cheat code ... add the option to
; go back, then pop up a confirm window here? 'Are you sure you want to
; exit?', with pressing B again returning you to the menu." B on DRIVERS (the
; first page after the title's START; it had no way back) opens a glass panel
; at the screen's centre — the front end's own panel tiles on BG2, the words
; on BG3 over it as every page's are:
;
;   ARE YOU SURE YOU
;    WANT TO EXIT?
;
;    A:EXIT  B:BACK
;
; A (or START) goes back to the title: the confirm sound, the title's song
; asked for (it loads as the menu's fades, or at the menu's exit: blank), the
; fade, and the title settled as a skip of its intro leaves it (US_TBACK:
; PRESS START from the top of its blink, the code from its first press). B
; closes it, with the back sound: the cells it covered back as they were and
; the page's text redrawn, the cursor where it was. A DEBUG session never
; shows DRIVERS (its HOME's B stays refused: mn_debug_enter). Every other
; page's B is as it was.
;
; The panel map is written in VBlank (mx_nmi_far), the cells under it read
; back first so closing puts the page's own panels back exactly: open = save
; (one VBlank), then the panel (the next); close = the saved cells (one).
MX_COL = 5                              ; the panel: its first column and row
MX_ROW = 10                             ; (cells), its width and height
MX_W   = 22
MX_H   = 8
.assert 2 * MX_COL + MX_W = 32 && 2 * MX_ROW + MX_H = 28, error, "menu: the exit window is not at the centre of the 256 x 224 picture"
.assert MX_W * MX_H = 176, error, "menu: state.toml's mxmap / mxsav are 176 cells"
.assert ::FGT_PANEL_GLASS_T = ::FGT_PANEL_GLASS_TL + 1 && ::FGT_PANEL_GLASS_BR = ::FGT_PANEL_GLASS_TL + 8, error, "menu: the glass tiles are not TL T TR L C R BL B BR in order"
MX_SAVING = 1
MX_DRAWING = 2
MX_UP = 3
MX_CLOSING = 4
MX_LEAVING = 5

; the near side: the page's whole text (menu_draw) and the switch, for the
; far code. WIDTH-RISK: mx_switch_l is entered A8 I16 (SM_SWITCH's contract)
mx_draw_l:
    .a16
    .i16
    jsr menu_draw
    rtl
mx_switch_l:
    .a8
    .i16
    SM_SWITCH "MENU", "TITLE"
    rtl

.pushseg
.segment "FARCODE"
mx_strs:
mx_s_q1:   .asciiz "ARE YOU SURE YOU"
mx_s_q2:   .asciiz "WANT TO EXIT?"
mx_s_keys: .asciiz "A:EXIT  B:BACK"

; --- mx_open_far: the panel built, the words drawn, the save asked for ------
; In/out A16 I16 (jsl). Clobbers A, X, Y.
mx_open_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "mx_open_far"
    ; ---- the panel's cells: the glass, nine-sliced -------------------------
    ldx #0
    ldy #0                              ; the row
@row:
    .a16
    .i16
    lda #3                              ; a middle row: L C R
    cpy #0
    bne :+
    lda #0                              ; the top: TL T TR
:   .a16
    .i16
    cpy #(MX_H - 1)
    bne :+
    lda #6                              ; the bottom: BL B BR
:   .a16
    .i16
    clc
    adc #(::FGT_PANEL_GLASS_TL | FGSC_PANEL_ATTR)
    sta f:US_MXMAP_LONG, x              ; the left edge
    inx
    inx
    inc a
    phy
    ldy #(MX_W - 2)
:   sta f:US_MXMAP_LONG, x              ; the middle
    inx
    inx
    dey
    bne :-
    ply
    inc a
    sta f:US_MXMAP_LONG, x              ; the right edge
    inx
    inx
    iny
    cpy #MX_H
    bcc @row
    ; ---- the words: the page's text under the panel cleared first ----------
    lda #MT_WHITE
    sta z:FGTT_ATTR
    lda #(MX_ROW * 32 + MX_COL)
@crow:
    .a16
    .i16
    pha
    tax
    ldy #MX_W
:   phy
    lda #' '
    jsl ::fgtt_putc_l
    ply
    dey
    bne :-
    pla
    clc
    adc #32
    cmp #((MX_ROW + MX_H) * 32 + MX_COL)
    bcc @crow
    ldx #((MX_ROW + 2) * 32 + MX_COL + 3)
    ldy #(mx_s_q1 - mx_strs)
    jsr mx_puts
    ldx #((MX_ROW + 3) * 32 + MX_COL + 4)
    ldy #(mx_s_q2 - mx_strs)
    jsr mx_puts
    lda #MT_GOLD
    sta z:FGTT_ATTR
    ldx #((MX_ROW + 5) * 32 + MX_COL + 4)
    ldy #(mx_s_keys - mx_strs)
    jsr mx_puts
    lda #MT_WHITE
    sta z:FGTT_ATTR
    sep #$20
    .a8
    lda #SFX::menu_back
    jsl ::fgt_sfx_l
    rep #$20
    .a16
    lda #MX_SAVING                      ; last: the VBlank takes it from here
    sta f:US_MXST_LONG
    rtl

; mx_puts: the string at mx_strs + Y from cell X, in FGTT_ATTR. In/out A16
; I16. Clobbers A, X, Y.
mx_puts:
    .a16
    .i16
    phx
    tyx
    lda f:mx_strs, x                    ; (no long,Y mode: the index in X)
    plx
    and #255
    beq @done
    phy
    jsl ::fgtt_putc_l
    ply
    iny
    bra mx_puts
@done:
    .a16
    .i16
    rts

; --- mx_tick_far: the window's keys (US_MXST non-zero) ------------------------
; A or START: to the title; B: shut. Nothing while it opens, shuts or leaves.
; In/out A16 I16 (jsl). Clobbers A, X, Y.
mx_tick_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "mx_tick_far"
    lda f:US_MXST_LONG
    cmp #MX_UP
    bne @out
    lda z:ES_INP_PRESS
    bit #JOY_B
    bne @shut
    bit #(JOY_A | JOY_START)
    beq @out
    ; ---- the title: as its own START goes to the menu, the other way -------
    lda #MX_LEAVING
    sta f:US_MXST_LONG
    sep #$20
    .a8
    lda #SFX::menu_select
    jsl ::fgt_sfx_l
    lda #1
    sta f:US_TBACK_LONG                 ; (title.asm: settled, no intro)
    lda #(Song::title + 1)              ; US_SONG_NEXT holds the id + 1
    sta f:US_SONG_NEXT_LONG
    lda #FGT_CONFIRM                    ; the confirm plays out before the
    sta f:US_MDLY_LONG                  ; music's fade starts (main.asm)
    jsl mx_switch_l
    rep #$20
    .a16
    rtl
@shut:
    .a16
    .i16
    sep #$20
    .a8
    lda #SFX::menu_back
    jsl ::fgt_sfx_l
    rep #$20
    .a16
    lda #MX_CLOSING                     ; the cells back in the next VBlank...
    sta f:US_MXST_LONG
    jsl mx_draw_l                       ; ...and the page's text as it was
@out:
    .a16
    .i16
    rtl

; --- mx_nmi_far: the window's VBlank work (from sm_nmi_hook, the menu's) -----
; MX_SAVING: the panel map's cells under the window read into US_MXSAV;
; MX_DRAWING: the window's cells written; MX_CLOSING: the saved ones written
; back. One of them a VBlank: 176 words.
; WIDTH-RISK: entered and left A8 I16 (the NMI hook's width); one A16 window
; for the word ports, a balanced rep/sep on every path.
; CONTRACT mx_nmi_far
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       US_MXST, US_MXMAP, US_MXSAV
;   out:      as above; US_MXST stepped (SAVING -> DRAWING -> UP, CLOSING -> 0)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  VBlank. It programs its own VMAIN and VMADD
;   tail:     rtl
mx_nmi_far:
    .a8
    .i16
    lda f:US_MXST_LONG
    cmp #MX_SAVING
    beq @mxsave
    cmp #MX_DRAWING
    beq @mxdraw
    cmp #MX_CLOSING
    beq @mxput
    rtl
@mxsave:
    .a8
    .i16
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    rep #$20
    .a16
    ldx #0
    lda #(ES_V_FGT_PAN_MAP + MX_ROW * 32 + MX_COL)
@mxsrow:
    .a16
    .i16
    sta a:$2116                         ; (the read latch fills from here)
    ldy a:$2139                         ; a dummy read: the PPU refills its
                                        ; latch BEFORE the address steps, so
                                        ; the first word read comes twice
                                        ; (measured: every row one word late)
    ldy #MX_W
:   pha
    lda a:$2139                         ; VMDATALREAD, VMDATAHREAD
    sta f:US_MXSAV_LONG, x
    pla
    inx
    inx
    dey
    bne :-
    clc
    adc #32
    cpx #(MX_W * MX_H * 2)
    bcc @mxsrow
    lda #MX_DRAWING
    bra @mxstep
@mxdraw:
    .a8
    .i16
    lda #$80
    sta a:$2115
    rep #$20
    .a16
    ldx #0
    lda #(ES_V_FGT_PAN_MAP + MX_ROW * 32 + MX_COL)
@mxdrow:
    .a16
    .i16
    sta a:$2116
    pha
    ldy #MX_W
:   lda f:US_MXMAP_LONG, x
    sta a:$2118
    inx
    inx
    dey
    bne :-
    pla
    clc
    adc #32
    cpx #(MX_W * MX_H * 2)
    bcc @mxdrow
    lda #MX_UP
    bra @mxstep
@mxput:
    .a8
    .i16
    lda #$80
    sta a:$2115
    rep #$20
    .a16
    ldx #0
    lda #(ES_V_FGT_PAN_MAP + MX_ROW * 32 + MX_COL)
@mxprow:
    .a16
    .i16
    sta a:$2116
    pha
    ldy #MX_W
:   lda f:US_MXSAV_LONG, x
    sta a:$2118
    inx
    inx
    dey
    bne :-
    pla
    clc
    adc #32
    cpx #(MX_W * MX_H * 2)
    bcc @mxprow
    lda #0
@mxstep:
    .a16
    .i16
    sta f:US_MXST_LONG
    sep #$20
    .a8
    rtl
.popseg

    .include "fgt_end.asm"              ; the ending (MP_END): far code, its thunks
    .include "menu_music.asm"           ; the music test (MP_MUSIC): far code, its thunks
.endscope
