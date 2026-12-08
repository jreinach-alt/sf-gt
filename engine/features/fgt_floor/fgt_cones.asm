; =============================================================================
; fgt_cones.asm — SUPERFORGE GT: knock-down cones on the floor (new tracks)
; =============================================================================
; Scene-scoped (included inside the race scope, after fgt_fx.asm). A file of
; fgt_floor: the cones are cells of the floor's map, and the one write this
; file makes to a PPU port is a map cell of fgt_floor's Mode 7 claim (fgt_m7).
; docs/fgt/newtracks_spec.md D1; docs/fgt/design.md §3 "Cones".
;
; A CONE is one cell of the layout's world whose tile's surface is SURF_CONE.
; To every car's physics, sound and smoke it is road (fgtr_surface's fold);
; rivals drive through it. The PLAYER's car knocks it down:
;
;   the test   The surface code under the car's centre is read every tick
;              anyway (fgtr_surface leaves the floor's own code in US_SRAW).
;              Only when that is SURF_CONE or SURF_CNEAR — a road cell that
;              touches a cone: the converter's mark — are three points read:
;              the centre and 5 texels to the car's left and right (its
;              heading's nearest sixteenth). A point 5 texels from the centre
;              is in the centre's cell or one of its 8 neighbours, so a tick
;              on an unmarked cell cannot be touching a cone: that tick costs
;              three tests. (The centre's own cell is not read again: its
;              code is US_SRAW. A car under 3.25 texels a tick reads the
;              side points every other tick: they are then at most 6.5
;              texels apart along its path, as a car's at the top speed are
;              every tick — tools/fgt/cone_check.py holds the rule to that.)
;   a knock    A point on a cone cell that is not on the LIST: the cell goes
;              on it, its map cell in VRAM is rewritten to the layout's plain
;              tile (the slab the cone stands on), the car loses 3/16
;              of its speed, a cone tumbles away (the effects' fourth type)
;              and a knock sounds. Once per cone: a cell on the list is
;              skipped.
;   the list   FGTN_N cells. A cell stays on it while it is INSIDE the
;              stream window (64 tiles either way of its centre). On the
;              tick after the window has moved every entry is looked at,
;              and one whose cell has left it is dropped — with no poke:
;              its map word holds the cell the streamer brought in 128
;              tiles away, and the cone comes back from ROM, standing, with
;              its row or column. So the picture and the list do not
;              disagree: a cell is "plain in VRAM" while it is on the list,
;              and a cell that left the window and streams back in arrives
;              a cone, with no entry. (Phase 1 put a cone back while its
;              cell was still inside the window, 56 tiles off — a poke
;              queued from a race tick lands after that frame's stream
;              slices, and one for a cell on the trailing edge landed on
;              the map word the entering column had just taken: a cone 128
;              tiles on, where the floor has none. Audit-1 F1.) A full list
;              gives a new knock the oldest entry within FGTN_SAFE tiles of
;              the centre — sixteen inside the edge: more than the window
;              moves while a poke waits — and that cone stands again; if
;              every entry is nearer the edge than that, the new cone is
;              not knocked. For
;              those ticks its key names that other cell — which is 64 tiles
;              from the car, out of its reach. A list with no free entry
;              gives the next knock its oldest: that cone stands again,
;              behind the car.
;   the pokes  A map-cell write is (map word, tile id). The tick queues them
;              (FGTN_Q) and hands the VBlank at most FGTN_NMI a frame, in
;              order; fgtn_nmi writes them after the streamer's drains. A
;              knock that finds the queue full is not taken that tick: the
;              cone is still standing, in the picture and on the floor, and
;              is knocked on the next tick the car is on it.
;
; The streamer is not touched: its slices are the window's entering edges,
; 64 tiles from the centre, and no poke is ever made there (a knock is under
; the car; a cone put back is inside the window by the test above).
FGTN_N     = 16                         ; the list
FGTN_Q     = 8                          ; the pokes' queue
FGTN_NMI   = 2                          ; pokes a VBlank
FGTN_EMPTY = (1 << 16) - 1              ; a free entry's key
FGTN_SAFE  = 48                         ; tiles from the window's centre: an entry
                                        ; this near may be put back by a poke (the
                                        ; window is 64; a poke waits four frames at
                                        ; the most, the window moves three tiles a frame)
FGTN_SCRUB = 3                          ; a knock takes speed >> this off the car...
FGTN_SCRUB2 = 4                         ; ...and speed >> this more (0: nothing more):
                                        ; 3/16 in all. (The spec's draft: 1/16 — the
                                        ; engine gives that back in a tick or two at a
                                        ; corner's speed, and a line through five cones
                                        ; at Tower Corner beat every clean one. Phase 2:
                                        ; 1/4, too harsh for "cones you can run over".
                                        ; Phase 3a: the apex of every corner is two rows
                                        ; deep (art/fgt/tracks/airport_cones.py), and of
                                        ; 1/8, 3/16 and 1/4 this is the least at which no
                                        ; line through the cones beats the best that
                                        ; touches none, at every corner, for the class
                                        ; car and the fastest: tests/test_fgt_newtracks.py
                                        ; test_no_line_through_the_cones_beats…)
                                        ; quarter. (The spec's draft and phase 1: a
                                        ; sixteenth — at a corner's speed the engine
                                        ; gives that back in a tick or two, and with
                                        ; the event's class car a line 90 texels inside
                                        ; Tower Corner's apex, through five cones, was 16
                                        ; ticks QUICKER than the best line that touches
                                        ; none (221 against 237: tests/test_fgt_newtracks.py
                                        ; test_a_line_just_through_the_inside_cones_never_pays).
                                        ; At a quarter it is 12 slower, 249; at a half 44.)
FGTN_SIDE  = 5                          ; texels: the side points
FGTN_PX    = 22                         ; a knocked cone is born this many pixels
                                        ; to the side of the car's middle (clear
                                        ; of its body, which is 24 wide)
FGTN_FAST  = 13 << 6                    ; 3.25 texels a tick (8.8): under it the
                                        ; side points are read every other tick
FGTN_UP    = 22                         ; a knocked cone is born this many lines
                                        ; above the rear wheels' puffs
; the stream window's centre, in tiles (fgt_stream.asm ST_LAST_TX / _TY)
FGTN_WIN_TX = ES_FGT_ST_HOT + 4
FGTN_WIN_TY = ES_FGT_ST_HOT + 6
FGTN_WIN    = 64                        ; tiles either way of it in VRAM
.assert US_CNKEY_SIZE = FGTN_N * 2 && US_CNTX_SIZE = FGTN_N * 2 && US_CNTY_SIZE = FGTN_N * 2, error, "fgt_cones: the list is not FGTN_N entries"
.assert US_CNQA_SIZE = FGTN_Q * 2 && US_CNQT_SIZE = FGTN_Q * 2, error, "fgt_cones: the queue is not FGTN_Q entries"
.assert US_CNNA_SIZE = FGTN_NMI * 2 && US_CNNT_SIZE = FGTN_NMI * 2, error, "fgt_cones: the VBlank's pokes are not FGTN_NMI"
.assert (FGTN_N & (FGTN_N - 1)) = 0 && (FGTN_Q & (FGTN_Q - 1)) = 0, error, "fgt_cones: the list and the queue wrap by a mask"
.assert US_CNNN + 2 <= (1 << 13) && US_CNNA + 4 <= (1 << 13) && US_CNNT + 4 <= (1 << 13), error, "fgt_cones: the VBlank's pokes left low work RAM"
.assert US_CNKEY + FGTN_N * 2 <= (1 << 13) && US_CNQA + FGTN_Q * 2 <= (1 << 13) && US_SRAW + 2 <= (1 << 13), error, "fgt_cones: the list left low work RAM (it is addressed with DB=0)"
.assert FGTN_SAFE + (FGTN_Q / FGTN_NMI + 1) * 3 < FGTN_WIN, error, "fgt_cones: a put-back poke could meet the window's edge"
.assert FGTN_NMI = 2, error, "fgt_cones: fgtn_stage hands the VBlank two pokes"
.assert SURF_CNEAR = SURF_CONE + 1, error, "fgt_cones: the gate is one compare (>= SURF_CONE)"

; --- fgtn_nmi: the frame's map-cell pokes (VBlank) ----------------------------
; WIDTH-RISK: NMI code, A8 I16 throughout (the hook convention); the count is
; read and cleared as a 16-bit word through Y.
; CONTRACT fgtn_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       US_CNNN (pokes x 2), US_CNNA / US_CNNT
;   out:      each staged tile id written to its map word in VRAM, the older
;             first; US_CNNN cleared
;   clobbers: A, X, Y, N, Z
;   assumes:  VBlank, after fgts_nmi's drains. It programs its own VMAIN and
;             VMADD (the hooks after it program theirs)
;   tail:     rts
fgtn_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgtn_nmi"
    ldy a:US_CNNN
    beq @nmi_out
    stz a:$2115                         ; VMAIN: the low byte (the map), +1 word
@nmi_poke:
    .a8
    .i16
    ldx a:US_CNNA - 2, y
    stx a:$2116
    lda a:US_CNNT - 2, y
    sta a:$2118
    dey
    dey
    bne @nmi_poke
    sty a:US_CNNN
@nmi_out:
    .a8
    .i16
    ; ---- (phase 3a) the water's shimmer: its two colours, when the tick has
    ; swapped them (fgt_water.asm; a CGRAM write — nothing of the map). US_SHIMX
    ; is the pair's CGRAM index, a byte; 0: nothing to write
    lda a:US_SHIMX
    beq @nmi_done
    sta a:$2121                         ; CGADD
    ldx #0
@nmi_col:
    .a8
    .i16
    lda a:US_SHIMD, x
    sta a:$2122                         ; CGDATA: low, high, low, high
    inx
    cpx #4
    bne @nmi_col
    stz a:US_SHIMX
@nmi_done:
    .a8
    .i16
    rts

.pushseg
.segment "FARCODE"
; the car's right, FGTN_SIDE texels, by its heading's sixteenth (0 north,
; clockwise; x east, y south): round(5 cos), round(5 sin)
fgtn_side:
    .word 5, 0,   5, 2,   4, 4,   2, 5
    .word 0, 5,   .loword(-2), 5,   .loword(-4), 4,   .loword(-5), 2
    .word .loword(-5), 0,   .loword(-5), .loword(-2),   .loword(-4), .loword(-4),   .loword(-2), .loword(-5)
    .word 0, .loword(-5),   2, .loword(-5),   4, .loword(-4),   5, .loword(-2)

; --- fgtn_arm: no cone knocked, no poke waiting (the race's arm) --------------
; CONTRACT fgtn_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      the list empty, the queue and the VBlank's pokes empty,
;             US_RUMBLE 0,
;             US_CNPLAIN the layout's plain tile, US_SRAW road
;   clobbers: A, X, N, Z, C
;   assumes:  called with jsr from FARCODE (fgtr_lparam), under the scene's
;             enter (the NMI masked)
;   tail:     rts
fgtn_arm:
    .a16
    .i16
    stz a:US_RUMBLE                     ; (the road's rumble: due at once)
    lda z:FGT_TRACK
    asl
    asl
    asl
    tax
    lda f:fgt_lparam_tab + LP_PLAIN, x
    and #255
    sta a:US_CNPLAIN
    lda #FGTN_EMPTY
    ldx #(FGTN_N * 2 - 2)
:   sta a:US_CNKEY, x
    dex
    dex
    bpl :-
    stz a:US_CNNEXT
    lda #FGTN_EMPTY
    sta a:US_CNPOLL                     ; (no window looked at yet)
    sta a:US_CNPOLLY
    stz a:US_CNLIVE
    stz a:US_CNQH
    stz a:US_CNQN
    stz a:US_CNNN
    stz a:US_SRAW
    rts

; --- fgtn_tick: the cones, one race tick (the player's car) --------------------
; TICK: ok — a step of one race tick (fgtr_car), not of a frame
; Measured (tools/fgt/cone_cost.py, the FGT_CONEPROF build): docs/fgt/design.md
; §5 "Cones". The common tick — nothing listed, nothing queued, no cone near —
; is the three tests at the top.
; CONTRACT fgtn_tick_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = the player's car (0); US_SRAW from its step this tick; its
;             position and heading; the list, the queue; the stream window
;   out:      a cone under the car knocked (see the head of this file); one
;             list entry looked at; up to FGTN_NMI pokes handed to the
;             VBlank; EV_CONE in US_EV on a knock
;   clobbers: A, Y, N, Z, C, V, RC_D1, RC_D2, RC_T, RC_STEPX, RC_STEPY,
;             RC_SCL, RC_ACC, RC_MAG, RC_SGN, RC_PTR; X kept
;   assumes:  called by jsl from fgtr_car, after fgtr_step and before
;             fgtr_track (which writes every scratch word it reads)
;   tail:     rtl
fgtn_tick_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtn_tick"
    jsr fgtw_tick                       ; (phase 2) the fish-out and the
                                        ; reseeding rescue: fgt_water.asm
    ; ---- (new tracks, phase 2) the road's own rumble: on a cobbled layout
    ; (US_PHYS's PF_RUMBLE: ticks between them; 0 on every other road) the
    ; kerb's rumble, softly, while the player's car is moving on the road
    ; and nothing else is waiting to sound
    lda a:US_PHYS + PF_RUMBLE
    beq @norumble
    dec a:US_RUMBLE
    bpl @norumble
    sta a:US_RUMBLE
    lda a:CAR_SURF
    bne @norumble
    lda a:CAR_SPD
    cmp #FGSN_MOVING
    bcc @norumble
    ; WIDTH-RISK: an A8 window for the sound queue's byte and the effect's
    ; id, balanced sep/rep; X and Y stay 16-bit
    sep #$20
    .a8
    lda z:::Tad_sfxQueue_sfx
    cmp #FGSN_QUEUE_FREE
    bne :+
    lda #SFX::kerb_rumble
    jsl ::fgt_sfx_l
:   .a8
    .i16
    rep #$20
    .a16
@norumble:
    .a16
    .i16
    lda a:US_LFLAGS
    and #LPF_CONES
    bne :+
    rtl                                 ; (a layout with no cones: this is all)
:   .a16
    .i16
    lda a:US_CNLIVE
    ora a:US_CNQN
    bne @work
    lda a:US_SRAW
    cmp #SURF_CONE
    bcs @work
    rtl                                 ; nothing listed, queued or near
@work:
    .a16
    .i16
    phx
    lda #FGTN_EMPTY
    sta z:RC_SGN                        ; (fgtn_row: no row's base is in RC_PTR)
    lda a:US_CNLIVE
    beq :+
    jsr fgtn_poll
:   .a16
    .i16
    lda a:US_SRAW
    cmp #SURF_CONE
    bcs @near
    jmp @stage
@near:
    .a16
    .i16
    ; ---- on a cone, or beside one. The centre's cell is known (US_SRAW is
    ; its code); then the cells of the points either side, read only if they
    ; are not the centre's ------------------------------------------------------
    lda a:CAR_X
    lsr
    lsr
    lsr
    and #511
    sta z:RC_SCL                        ; the centre's column
    lda a:CAR_Y
    lsr
    lsr
    lsr
    and #511
    sta z:RC_ACC                        ; ...and row
    lda a:US_SRAW
    cmp #SURF_CONE
    bne @sides
    lda z:RC_SCL
    sta z:RC_STEPX
    lda z:RC_ACC
    sta z:RC_STEPY
    lda z:US_TICKS                      ; (where its cone is born on screen:
    lsr                                 ;  beside the car, either side — a cone
    lda #(128 - 8 - FGTN_PX)            ;  the nose took goes one way or the
    bcc :+                              ;  other, not over the roof)
    lda #(128 - 8 + FGTN_PX)
:   .a16
    .i16
    sta z:RC_MAG
    jsr fgtn_cone
@sides:
    .a16
    .i16
    ; a car under FGTN_FAST reads its side points every other tick: the
    ; points are then no farther apart along its path than a fast car's every
    ; tick (and of a PAL frame's two ticks one reads them)
    lda a:CAR_SPD
    cmp #FGTN_FAST
    bcs :+
    lda z:US_TICKS
    lsr
    bcc :+
    jmp @stage
:   .a16
    .i16
    lda a:CAR_H
    clc
    adc #(1 << 11)
    xba
    lsr
    lsr
    and #(15 << 2)                      ; the heading's sixteenth, four bytes each
    tax
    lda f:fgtn_side + 0, x
    sta z:RC_D1                         ; its right, x
    lda f:fgtn_side + 2, x
    sta z:RC_D2                         ; ...and y
    lda a:CAR_X
    clc
    adc z:RC_D1
    sta z:RC_STEPX
    lda a:CAR_Y
    clc
    adc z:RC_D2
    sta z:RC_STEPY
    lda #(128 - 8 + FGTN_PX)
    sta z:RC_MAG
    jsr fgtn_point
    lda a:CAR_X
    sec
    sbc z:RC_D1
    sta z:RC_STEPX
    lda a:CAR_Y
    sec
    sbc z:RC_D2
    sta z:RC_STEPY
    lda #(128 - 8 - FGTN_PX)
    sta z:RC_MAG
    jsr fgtn_point
@stage:
    .a16
    .i16
    ; ---- the frame's pokes, this tick's among them: written by the VBlank
    ; that ends this frame -------------------------------------------------------
    jsr fgtn_stage
    plx
    rtl

; fgtn_point: RC_STEPX / RC_STEPY = a side point (texels) -> its cell; if it
; is not the centre's (RC_SCL / RC_ACC) and is a cone that is not on the
; list, the cone is knocked. In/out A16 I16. Clobbers A, X, Y, RC_STEPX,
; RC_STEPY, RC_T, RC_SGN, RC_PTR.
fgtn_point:
    .a16
    .i16
    lda z:RC_STEPX
    lsr
    lsr
    lsr
    and #511
    sta z:RC_STEPX                      ; the cell's column
    lda z:RC_STEPY
    lsr
    lsr
    lsr
    and #511
    sta z:RC_STEPY                      ; ...and row
    cmp z:RC_ACC
    bne @read
    lda z:RC_STEPX
    cmp z:RC_SCL
    beq @same                           ; the centre's own cell: done already
@read:
    .a16
    .i16
    jsr fgtn_row
    ldy z:RC_STEPX
    lda [<RC_PTR], y                    ; (a word: masked to the cell's byte)
    and #255
    clc
    adc z:RC_SURFB
    tax
    lda f:fgt_surfaces_bin, x
    and #255                            ; its tile's surface as the floor has it
    cmp #SURF_CONE
    beq fgtn_cone
@same:
    .a16
    .i16
    rts

; fgtn_cone: the cell RC_STEPX / RC_STEPY (column, row) is a cone on the
; floor and a point of the car is on it: on the list already (knocked: road),
; or knocked now. RC_MAG = the screen x its cone is born at. In/out A16 I16.
; Clobbers A, X, Y, RC_T, and fgtn_knock's.
fgtn_cone:
    .a16
    .i16
    lda z:RC_STEPY
    and #127
    xba
    lsr                                 ; (row & 127) * 128
    sta z:RC_T
    lda z:RC_STEPX
    and #127
    ora z:RC_T
    sta z:RC_T                          ; its key: its map word in VRAM
    .repeat FGTN_N, I
        cmp a:US_CNKEY + I * 2
        beq @known
    .endrepeat
    jmp fgtn_knock
@known:
    .a16
    .i16
    rts

; fgtn_row: RC_STEPY = a row -> RC_PTR = its first cell in the layout's world
; (ROM: fgtr_surface's arithmetic), RC_SGN = the row RC_PTR is the base of (a
; second cell of the same row costs no more). fgtn_tile: RC_STEPX / RC_STEPY
; = a cell -> A = its tile id. In/out A16 I16. Clobbers A, Y, RC_PTR, RC_SGN.
; WIDTH-RISK: one A8 window for the bank byte, a balanced sep/rep; the tile
; is read as a word and masked to its byte in A16 before it becomes an index
; (the word's high byte is the next cell's, or the byte past a chunk's end).
fgtn_tile:
    .a16
    .i16
    jsr fgtn_row
    ldy z:RC_STEPX
    lda [<RC_PTR], y
    and #255
    rts
fgtn_row:
    .a16
    .i16
    lda z:RC_STEPY
    cmp z:RC_SGN
    beq @have
    sta z:RC_SGN
    and #63
    xba
    asl                                 ; * 512: its row inside the window
    clc
    adc z:FGT_WBASE
    sta z:RC_PTR
    lda z:RC_STEPY
    asl
    asl
    xba
    and #7                              ; row >> 6: its chunk
    clc
    adc z:FGT_WBANK
    sep #$20
    .a8
    sta z:RC_PTR + 2
    rep #$20
    .a16
@have:
    .a16
    .i16
    rts

; fgtn_knock: the cell RC_STEPX / RC_STEPY (column, row), key RC_T, is a cone
; the car has just touched. RC_MAG = the screen x its cone is born at. In/out
; A16 I16. Clobbers A, X, Y, RC_PTR, RC_SGN.
fgtn_knock:
    .a16
    .i16
    lda a:US_CNQN
    cmp #(FGTN_Q - 1)
    bcc :+
    rts                                 ; no room for its poke (and an old
                                        ; cone's): it stands this tick
:   .a16
    .i16
    ; ---- an entry: a free one, else the oldest's (its cone stands again) -----
    ldx #(FGTN_N * 2 - 2)
    lda #FGTN_EMPTY
@find:
    .a16
    .i16
    cmp a:US_CNKEY, x
    beq @take
    dex
    dex
    bpl @find
    ; none free: the oldest entry whose cell is well inside the window gives
    ; way (its cone is put back by a poke that cannot meet the window's edge)
    ldy #FGTN_N
    ldx a:US_CNNEXT
@old:
    .a16
    .i16
    lda a:US_CNTX, x
    sec
    sbc z:FGTN_WIN_TX
    clc
    adc #FGTN_SAFE
    and #511
    cmp #(2 * FGTN_SAFE)
    bcs @skip
    lda a:US_CNTY, x
    sec
    sbc z:FGTN_WIN_TY
    clc
    adc #FGTN_SAFE
    and #511
    cmp #(2 * FGTN_SAFE)
    bcc @evict
@skip:
    .a16
    .i16
    txa
    inc a
    inc a
    and #(FGTN_N * 2 - 2)
    tax
    dey
    bne @old
    rts                                 ; every listed cone is near the window's
                                        ; edge: this one stands
@evict:
    .a16
    .i16
    txa
    inc a
    inc a
    and #(FGTN_N * 2 - 2)
    sta a:US_CNNEXT
    lda z:RC_STEPX                      ; (fgtn_drop reads the old cone's cell
    pha                                 ;  through these)
    lda z:RC_STEPY
    pha
    phx
    jsr fgtn_drop
    plx
    pla
    sta z:RC_STEPY
    pla
    sta z:RC_STEPX
@take:
    .a16
    .i16
    lda z:RC_T
    sta a:US_CNKEY, x
    lda z:RC_STEPX
    sta a:US_CNTX, x
    lda z:RC_STEPY
    sta a:US_CNTY, x
    inc a:US_CNLIVE
    ; ---- the picture: the slab it stood on ------------------------------------
    lda z:RC_T
    ldy a:US_CNPLAIN
    jsr fgtn_push
    ; ---- 3/16 of the car's speed (FGTN_SCRUB, FGTN_SCRUB2) ---------------------
    lda a:CAR_SPD
    .repeat FGTN_SCRUB
        lsr
    .endrepeat
    .if FGTN_SCRUB2
        sta z:RC_ACC                    ; (the multiplier's scratch: free here)
        lda a:CAR_SPD
        .repeat FGTN_SCRUB2
            lsr
        .endrepeat
        clc
        adc z:RC_ACC
    .endif
    eor #$FFFF
    sec
    adc a:CAR_SPD
    sta a:CAR_SPD
    lda #EV_CONE
    tsb z:US_EV
    ; ---- the cone tumbles away: the effects' next slot (fgt_fx.asm fgtx_born's
    ; round robin), born at the car and carried down the screen like a puff ----
    ldx a:XD_NEXT
    lda #(FX_CONE << 8)
    sta a:FX_AGE, x                     ; age 0, the cone's pictures
    lda #(FX_BORN_Y - FGTN_UP)
    sta a:FX_Y, x
    lda z:RC_MAG
    sta a:FX_X, x
    txa
    inc a
    inc a
    and #((FX_N - 1) * 2)
    sta a:XD_NEXT
    ; ---- a knock (the impact sounds' own gap) ---------------------------------
    lda z:SN_COOL
    bne @quiet
    lda #FGSN_IMPACT_GAP
    sta z:SN_COOL
    sep #$20
    .a8
    lda #SFX::cone_bonk
    jsl ::fgt_sfx_l
    rep #$20
    .a16
@quiet:
    .a16
    .i16
    rts

; fgtn_poll: has the stream window moved since the list was last looked at?
; Then every entry is: one whose cell is no longer inside the window is
; dropped, with no poke (the streamer has its map word). Called on a tick
; with the list in use; the window moves once a frame at the most (fgts_tick,
; after the frame's ticks), so the list is exact again before any point of
; the car is tested against it. In/out A16 I16. Clobbers A, X.
fgtn_poll:
    .a16
    .i16
    lda z:FGTN_WIN_TX
    cmp a:US_CNPOLL
    bne @sweep
    lda z:FGTN_WIN_TY
    cmp a:US_CNPOLLY
    beq @out
@sweep:
    .a16
    .i16
    lda z:FGTN_WIN_TX
    sta a:US_CNPOLL
    lda z:FGTN_WIN_TY
    sta a:US_CNPOLLY
    ldx #(FGTN_N * 2 - 2)
@each:
    .a16
    .i16
    lda a:US_CNKEY, x
    cmp #FGTN_EMPTY
    beq @next
    lda a:US_CNTX, x
    sec
    sbc z:FGTN_WIN_TX
    clc
    adc #FGTN_WIN
    and #511
    cmp #(2 * FGTN_WIN)
    bcs @gone
    lda a:US_CNTY, x
    sec
    sbc z:FGTN_WIN_TY
    clc
    adc #FGTN_WIN
    and #511
    cmp #(2 * FGTN_WIN)
    bcc @next
@gone:
    .a16
    .i16
    lda #FGTN_EMPTY
    sta a:US_CNKEY, x
    dec a:US_CNLIVE
@next:
    .a16
    .i16
    dex
    dex
    bpl @each
@out:
    .a16
    .i16
    rts

; fgtn_drop: entry X (x 2) leaves the list. If its cell is still in the stream
; window, its map cell is rewritten to its OWN tile, from the world: the cone
; stands again. (Outside the window its map word holds another cell: nothing
; is written; the streamer brings the cone back from ROM.) Assumes room in the
; queue for one poke. In/out A16 I16. Clobbers A, X, Y, RC_STEPX, RC_STEPY,
; RC_PTR, RC_SGN.
; WIDTH-RISK: the phx / plx pair is I16 (two bytes) on every path.
fgtn_drop:
    .a16
    .i16
    phx
    lda a:US_CNTX, x
    sta z:RC_STEPX
    sec
    sbc z:FGTN_WIN_TX
    clc
    adc #FGTN_WIN
    and #511
    cmp #(2 * FGTN_WIN)
    bcs @gone
    lda a:US_CNTY, x
    sta z:RC_STEPY
    sec
    sbc z:FGTN_WIN_TY
    clc
    adc #FGTN_WIN
    and #511
    cmp #(2 * FGTN_WIN)
    bcs @gone
    jsr fgtn_tile
    tay
    lda 1, s
    tax
    lda a:US_CNKEY, x
    jsr fgtn_push
@gone:
    .a16
    .i16
    plx
    lda #FGTN_EMPTY
    sta a:US_CNKEY, x
    dec a:US_CNLIVE
    rts

; fgtn_push: queue a poke — A = the map word, Y = the tile id. Assumes room
; (US_CNQN < FGTN_Q). In/out A16 I16. Clobbers A, X.
fgtn_push:
    .a16
    .i16
    pha
    lda a:US_CNQN
    asl
    clc
    adc a:US_CNQH
    and #(FGTN_Q * 2 - 2)
    tax
    pla
    sta a:US_CNQA, x
    tya
    sta a:US_CNQT, x
    inc a:US_CNQN
    rts

; fgtn_stage: hand the VBlank the queue's oldest pokes, FGTN_NMI at most, once
; it has written the last ones. The count is stored last (the NMI may fall
; anywhere in this), and the NMI writes the higher slot first: the older poke
; goes there. In/out A16 I16. Clobbers A, X.
fgtn_stage:
    .a16
    .i16
    lda a:US_CNQN
    beq @out
    lda a:US_CNNN
    bne @out                            ; (the last ones are not written yet)
    ldx a:US_CNQH
    lda a:US_CNQN
    cmp #2
    bcc @one
    lda a:US_CNQA, x
    sta a:US_CNNA + 2
    lda a:US_CNQT, x
    sta a:US_CNNT + 2
    txa
    inc a
    inc a
    and #(FGTN_Q * 2 - 2)
    tax
    dec a:US_CNQN
    lda #4
    bra @last
@one:
    .a16
    .i16
    lda #2
@last:
    .a16
    .i16
    pha
    lda a:US_CNQA, x
    sta a:US_CNNA + 0
    lda a:US_CNQT, x
    sta a:US_CNNT + 0
    txa
    inc a
    inc a
    and #(FGTN_Q * 2 - 2)
    sta a:US_CNQH
    dec a:US_CNQN
    pla
    sta a:US_CNNN
@out:
    .a16
    .i16
    rts
.popseg
