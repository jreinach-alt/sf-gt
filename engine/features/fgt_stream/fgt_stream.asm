; TICK: ok — a capacity per frame: two rows and two columns cover two race ticks of travel at the top speed, which is the PAL frame that runs two
; =============================================================================
; fgt_stream.asm — SUPERFORGE GT: leading-edge tilemap streaming, any track
; =============================================================================
; mode7_stream's structure and kernels; see that file for the long-form
; argument. What differs is the blob: a layout's world is eight 32 KB chunks
; in consecutive banks, and the bank a row lives in is  FGT_WBANK + (row >> 6)
; — FGT_WBANK being fgt_floor's runtime "first chunk bank of the selected
; layout", FGT_WBASE the window address every chunk of it fills ($8000 in an
; upper-half lane, $0000 in a lower one: allocator/rom_maps.py).
;
; (revisits) The row kernel's MVN names its source bank in its operand. With
; twelve layouts in banks the allocator chose, a stub per chunk would be 96
; stubs of ROM0; instead the ONE stub lives in work RAM (US_MVN: MVN $7E,src;
; RTS — written at fgts_arm), its source bank byte patched per span. Low work
; RAM is mirrored at $80:0000-$1FFF, the code bank's own bank, so the stub is
; reached by the same `jmp (ST_K0)` a ROM stub was.
;
; The main-thread tick walks the camera's tile delta (wrap-aware, clamped to
; FGTS_SLOTS per axis per frame, NEVER snapping — a snap would leave VRAM
; holding tiles from 128 world columns ago) and stages position-wrapped 128-B
; slices; the NMI hook drains them (VMAIN $00 rows / $02 cols, DAS re-armed per
; slot because it is single-shot).
FGTS_SLOTS  = 3                         ; slices per axis a frame can stage (the buffers)
FGTS_PACE   = 2                         ; ...and the race's full pace (int21: the third is
                                        ; the finish orbit's hold's, scenes/race.asm)
FGTS_ONE    = $FF                       ; US_SMAX: a dear frame (fgts_tick):
FGTS_ONE_LAG = 2                        ; nothing under this many tiles
                                        ; behind, a slice an axis at it, the
                                        ; full pace past it
; the window's centre: FGT_STREAM_AHEAD texels ahead of the Mode 7 pivot
; along the view (camera d), which fgtr_camera writes beside the origin
FGT_STREAM_ORG = ES_FGT_M7ORG + 8
.assert ES_FGT_M7ORG_SIZE >= 12, error, "fgt_stream: fgt_m7org has no room for the window's centre"
FGTS_MVN    = US_MVN                    ; the work-RAM MVN stub (4 bytes)
.assert US_MVN + 4 <= $2000, error, "fgt_stream: the MVN stub is not in low work RAM (mirrored in bank $80)"
.assert US_MVN_SIZE = 4, error, "fgt_stream: state.toml's mvn is not four bytes"
FGTS_OP_MVN = $54                       ; the stub's two opcodes
FGTS_OP_RTS = $60
FGTS_RD     = 0                         ; the column kernel's read base: its Y
                                        ; source cursor carries the window
                                        ; address (FGT_WBASE) itself
FGTS_WRAM   = ES_FGT_ST_COLS_LONG - ES_FGT_ST_COLS  ; $7E0000, symbol-derived
FGTS_REGS   = $4300 + ES_H_FGT_MZS_CH * 16

.assert ES_H_FGT_MZS_DMAP = 0, error, "fgt_mzs DMAP is no longer 0 — the lda shared with VMAIN in fgts_nmi must become an explicit load"
.assert ES_FGT_ST_ROWS_SIZE = FGTS_SLOTS * 128, error, "fgt_stream: row buffer is not FGTS_SLOTS slices"
.assert ES_FGT_ST_COLS_SIZE = FGTS_SLOTS * 128, error, "fgt_stream: col buffer is not FGTS_SLOTS slices"
.assert ES_FGT_ST_META_SIZE = FGTS_SLOTS * 4, error, "fgt_stream: meta is not two words per slot pair"

ST_CAM_TX  = ES_FGT_ST_HOT + 0          ; camera tile x (0..511)
ST_CAM_TY  = ES_FGT_ST_HOT + 2
ST_LAST_TX = ES_FGT_ST_HOT + 4          ; last staged-through tile position
ST_LAST_TY = ES_FGT_ST_HOT + 6
ST_ROW_CNT = ES_FGT_ST_HOT + 8          ; pending row slots (u8)
ST_COL_CNT = ES_FGT_ST_HOT + 9          ; pending col slots (u8)
ST_K0      = ES_FGT_ST_HOT + 10         ; kernel locals (MVN owns A/X/Y)
ST_K1      = ES_FGT_ST_HOT + 12
ST_K2      = ES_FGT_ST_HOT + 14
ST_K3      = ES_FGT_ST_HOT + 16
ST_K4      = ES_FGT_ST_HOT + 18
ST_K5      = ES_FGT_ST_HOT + 20

SF_ASSERT_DP ES_FGT_ST_HOT, "fgt_stream: the hot block is outside the direct page"
SF_ASSERT_NO_PAGE_CROSS ES_FGT_ST_HOT, ES_FGT_ST_HOT_SIZE, "fgt_stream: the hot block runs out of the direct page"
SF_ASSERT_NO_BANK_CROSS ES_FGT_ST_ROWS_LONG, ES_FGT_ST_ROWS_SIZE, "fgt_stream: the row staging buffer crosses a bank"
SF_ASSERT_NO_BANK_CROSS ES_FGT_ST_COLS_LONG, ES_FGT_ST_COLS_SIZE, "fgt_stream: the col staging buffer crosses a bank"

; --- fgts_arm: init contract + tile tracking from the camera origin ---------
; CONTRACT fgts_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_STREAM_ORG +0 / +2 — the window centre the seed upload used
;   out:      the hot block zeroed, then CAM and LAST seeded level with each
;             other from the origin, so the first tick's delta is zero
;   clobbers: A, X, N, Z, C
;   assumes:  fgtf_upload_seed already covered the 128x128 window around the
;             same origin tile; this routine does not verify it
;   tail:     rts
fgts_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgts_arm"
    ldx #(ES_FGT_ST_HOT_SIZE - 2)
:   stz z:ES_FGT_ST_HOT, x
    dex
    dex
    bpl :-
    stz z:ES_FGT_ST_NMI
    lda #(FGTS_OP_MVN | (^FGTS_WRAM << 8))  ; MVN, dst $7E (operands dst first)
    sta a:FGTS_MVN + 0
    lda #(FGTS_OP_RTS << 8)             ; src bank (patched per span), RTS
    ora z:FGT_WBANK
    sta a:FGTS_MVN + 2
    lda z:FGT_STREAM_ORG + 0
    lsr
    lsr
    lsr
    and #511
    sta z:ST_CAM_TX
    sta z:ST_LAST_TX
    lda z:FGT_STREAM_ORG + 2
    lsr
    lsr
    lsr
    and #511
    sta z:ST_CAM_TY
    sta z:ST_LAST_TY
    rts

; --- fgts_tick: camera delta -> staged slots (after the frame's movement) ---
; TICK: ok — it follows the camera origin wherever the race ticks put it; it holds no rate of its own
; CONTRACT fgts_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_STREAM_ORG — the window centre, already stepped this
;             frame; US_SMAX — slices an axis (FGTS_PACE, FGTS_SLOTS in the
;             finish orbit's hold, or 1), or
;             FGTS_ONE: none while both axes are under FGTS_ONE_LAG tiles
;             behind, one an axis at that lag, FGTS_PACE past it (US_SMAX
;             is then set to the pace used)
;   out:      LAST walked toward CAM one tile at a time, each entering edge
;             staged into a slot; ST_ROW_CNT / ST_COL_CNT bumped per slot
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  called from the scene tick AFTER the frame's movement
;   tail:     rts
fgts_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgts_tick"
    lda z:FGT_STREAM_ORG + 0
    lsr
    lsr
    lsr
    and #511
    sta z:ST_CAM_TX
    lda z:FGT_STREAM_ORG + 2
    lsr
    lsr
    lsr
    and #511
    sta z:ST_CAM_TY
    ; ---- FGTS_ONE (the scene, on a dear frame: a PAL frame that ran two
    ; race ticks, or one whose race tick ended late): nothing while the
    ; window is under FGTS_ONE_LAG tiles behind on both axes; at that lag a
    ; slice an axis; past it the full pace. (One slice in all, whatever the
    ; lag, would let the lag grow without bound over a run of late frames;
    ; two tiles of lag show nothing stale: the window reaches 25 texels past
    ; the farthest texel shown.) Else up to US_SMAX rows then up to US_SMAX
    ; columns ----------------------------------------------------------------
    lda a:US_SMAX
    cmp #FGTS_ONE
    bne @both
    lda #FGTS_PACE
    sta a:US_SMAX
    lda z:ST_CAM_TY
    sec
    sbc z:ST_LAST_TY
    jsr fgts_absd
    sta z:ST_K1                         ; |rows behind|
    lda z:ST_CAM_TX
    sec
    sbc z:ST_LAST_TX
    jsr fgts_absd                       ; |columns behind|
    cmp z:ST_K1
    bcs :+
    lda z:ST_K1
:   .a16
    .i16
    cmp #FGTS_ONE_LAG                   ; the larger lag
    bcc @rest                           ; under it: nothing this frame
    bne @both                           ; past it: the full pace
    lda #1
    sta a:US_SMAX                       ; at it: a slice an axis
    bra @both
@rest:
    .a16
    .i16
    rts
@both:
    .a16
    .i16
    jsr fgts_rows
    bra fgts_cols

; fgts_absd: A = a wrapped tile delta (any 16-bit) -> its size, 0..256
; (mod 512, the nearer way round). In/out A16 I16.
fgts_absd:
    .a16
    .i16
    and #511
    cmp #256
    bcc :+
    eor #511
    inc a
:   .a16
    .i16
    rts

; fgts_rows / fgts_cols: walk LAST toward CAM down one axis, staging each
; entering edge, up to US_SMAX slices. In/out A16 I16. Clobbers A, X, Y.
fgts_rows:
    .a16
    .i16
@walk_ty:
    .a16
    .i16
    lda z:ST_CAM_TY
    sec
    sbc z:ST_LAST_TY
    and #511
    beq @ty_done
    tax                                 ; the wrapped delta
    lda z:ST_ROW_CNT
    and #255
    cmp a:US_SMAX                       ; (the scene's pace: FGTS_PACE, or one
    bcs @ty_done                        ; after a rescue) — rest next frame, no snap
    cpx #256
    bcs @ty_up
    lda z:ST_LAST_TY                    ; step +1: the entering edge is the
    inc                                 ; new bottom row, last + 64
    and #511
    sta z:ST_LAST_TY
    clc
    adc #63
    and #511
    bra @ty_stage
@ty_up:
    .a16
    .i16
    lda z:ST_LAST_TY                    ; step -1: the new top row, last - 65
    dec
    and #511
    sta z:ST_LAST_TY
    sec
    sbc #64
    and #511
@ty_stage:
    .a16
    .i16
    sta z:ST_K0
    jsr fgts_stage_row
    bra @walk_ty
@ty_done:
    .a16
    .i16
    rts

fgts_cols:
    .a16
    .i16
@walk_tx:
    .a16
    .i16
    lda z:ST_CAM_TX
    sec
    sbc z:ST_LAST_TX
    and #511
    beq @tx_done
    tax
    lda z:ST_COL_CNT
    and #255
    cmp a:US_SMAX
    bcs @tx_done
    cpx #256
    bcs @tx_left
    lda z:ST_LAST_TX
    inc
    and #511
    sta z:ST_LAST_TX
    clc
    adc #63
    and #511
    bra @tx_stage
@tx_left:
    .a16
    .i16
    lda z:ST_LAST_TX
    dec
    and #511
    sta z:ST_LAST_TX
    sec
    sbc #64
    and #511
@tx_stage:
    .a16
    .i16
    sta z:ST_K0
    jsr fgts_stage_col
    bra @walk_tx
@tx_done:
    .a16
    .i16
    rts

; --- fgts_stage_row: K0 = world row r -> row slot [ST_ROW_CNT] --------------
; world_row[r][last_tx-64 .. last_tx+64) at position-wrapped dest indices, in at
; most two MVN spans (the source 512-wrap and the dest 128-wrap always cut
; together). In/out A16/I16, DB=0. Locals: K0 stub addr (r consumed first),
; K1 wc, K2 remaining, K3 dst base, K4 src row base, K5 span.
fgts_stage_row:
    .a16
    .i16
    lda z:ST_ROW_CNT
    and #255
    asl
    tax
    lda z:ST_K0
    and #127
    xba
    lsr
    sta a:ES_FGT_ST_META, x             ; (r & 127) * 128: the row's VMADD
    lda z:ST_ROW_CNT
    and #255
    xba
    lsr
    clc
    adc #ES_FGT_ST_ROWS
    sta z:ST_K3                         ; dest slot base
    lda z:ST_K0
    and #63
    xba
    asl
    clc
    adc z:FGT_WBASE
    sta z:ST_K4                         ; source row base in its window
    lda z:ST_K0
    .repeat 6
        lsr                             ; r >> 6: the chunk within the layout
    .endrepeat
    clc
    adc z:FGT_WBANK                     ; + the layout's first chunk bank
    sep #$20
    .a8
    sta a:FGTS_MVN + 2                  ; the stub's source bank
    rep #$20
    .a16
    lda #.loword(FGTS_MVN)
    sta z:ST_K0
    lda z:ST_LAST_TX                    ; (phase 3a, audit p2 A2-1: the WINDOW's
    sec                                 ; columns, not the camera's — on a frame
    sbc #64                             ; that stages only some slices the camera
    and #511                            ; is ahead and its span wrote the window's
    sta z:ST_K1                         ; corner from 128 cells on) wc = window start world col
    lda #128
    sta z:ST_K2
@span:
    .a16
    .i16
    lda z:ST_K1
    and #127
    eor #127
    inc                                 ; 128 - (wc & 127)
    cmp z:ST_K2
    bcc :+
    lda z:ST_K2
:   sta z:ST_K5                         ; span = min(that, remaining)
    lda z:ST_K4
    clc
    adc z:ST_K1
    tax                                 ; src = row base + wc
    lda z:ST_K1
    and #127
    clc
    adc z:ST_K3
    tay                                 ; dst = slot base + (wc & 127)
    lda z:ST_K5
    dec                                 ; MVN moves A + 1 bytes
    phb
    jsr fgts_do_mvn
    plb                                 ; DB back to 0 (MVN left it at $7E)
    lda z:ST_K1
    clc
    adc z:ST_K5
    and #511
    sta z:ST_K1
    lda z:ST_K2
    sec
    sbc z:ST_K5
    sta z:ST_K2
    bne @span
    sep #$20
    .a8
    inc z:ST_ROW_CNT
    rep #$20
    .a16
    rts

; WIDTH-RISK: MVN uses the full 16-bit C register regardless of M width plus
; the I16 index registers; the stub (US_MVN, work RAM) is entered A16/I16
; from the stage routine and leaves DB = $7E (the caller wraps the jsr in
; phb/plb).
fgts_do_mvn:
    .a16
    .i16
    jmp (ST_K0)

; --- fgts_stage_col: K0 = world col c -> col slot [ST_COL_CNT] --------------
; world[last_ty-64 .. last_ty+64)[c] at dest indices (wr & 127); spans cut at
; 64-row chunk boundaries (which also cover every dest 128-wrap); the inner
; loop is 8x unrolled. In/out A16/I16, DB=0 (each span sets DB = chunk bank).
; Locals: K0 world col (kept), K1 wr, K2 rows remaining, K3 dst base, K4 span.
fgts_stage_col:
    .a16
    .i16
    lda z:ST_COL_CNT
    and #255
    asl
    tax
    lda z:ST_K0
    and #127
    sta a:ES_FGT_ST_META + FGTS_SLOTS * 2, x    ; the column's VMADD
    lda z:ST_COL_CNT
    and #255
    xba
    lsr
    clc
    adc #ES_FGT_ST_COLS
    sta z:ST_K3
    lda z:ST_LAST_TY                    ; (the window's rows, as the row above)
    sec
    sbc #64
    and #511
    sta z:ST_K1
    lda #128
    sta z:ST_K2
@span:
    .a16
    .i16
    lda z:ST_K1
    and #63
    eor #63
    inc
    cmp z:ST_K2
    bcc :+
    lda z:ST_K2
:   sta z:ST_K4                         ; span = min(64 - (wr & 63), remaining)
    lda z:ST_K1
    and #63
    xba
    asl
    clc
    adc z:ST_K0
    clc
    adc z:FGT_WBASE
    tay                                 ; source cursor: window base included
    lda z:ST_K1
    and #127
    clc
    adc z:ST_K3
    tax                                 ; dest cursor
    lda z:ST_K1
    .repeat 6
        lsr
    .endrepeat
    clc
    adc z:FGT_WBANK
    sep #$20
    .a8
    pha
    plb                                 ; DB = the span's chunk bank
    rep #$20
    .a16
@head:
    .a16
    .i16
    lda z:ST_K4
    bne :+
    jmp @span_end
:   lda z:ST_K1
    and #7
    beq @groups
    sep #$20
    .a8
    lda a:FGTS_RD, y
    sta f:FGTS_WRAM + 0, x
    rep #$20
    .a16
    tya
    clc
    adc #FGT_WORLD_ROWB
    tay
    inx
    inc z:ST_K1
    dec z:ST_K4
    dec z:ST_K2
    bra @head
@groups:
    .a16
    .i16
    lda z:ST_K4
    cmp #8
    bcc @tail
    sep #$20
    .a8
    .repeat 8, GI
        lda a:FGTS_RD + GI * FGT_WORLD_ROWB, y
        sta f:FGTS_WRAM + GI, x
    .endrepeat
    rep #$20
    .a16
    tya
    clc
    adc #(8 * FGT_WORLD_ROWB)
    tay
    txa
    clc
    adc #8
    tax
    lda z:ST_K1
    clc
    adc #8
    sta z:ST_K1
    lda z:ST_K4
    sec
    sbc #8
    sta z:ST_K4
    lda z:ST_K2
    sec
    sbc #8
    sta z:ST_K2
    bra @groups
@tail:
    .a16
    .i16
    lda z:ST_K4
    beq @span_end
    sep #$20
    .a8
    lda a:FGTS_RD, y
    sta f:FGTS_WRAM + 0, x
    rep #$20
    .a16
    tya
    clc
    adc #FGT_WORLD_ROWB
    tay
    inx
    inc z:ST_K1
    dec z:ST_K4
    dec z:ST_K2
    bra @tail
@span_end:
    .a16
    .i16
    SF_SET_DB SF_BANK_SYS
    lda z:ST_K1
    and #511
    sta z:ST_K1
    lda z:ST_K2
    beq @done
    jmp @span
@done:
    .a16
    .i16
    sep #$20
    .a8
    inc z:ST_COL_CNT
    rep #$20
    .a16
    rts

; --- fgts_nmi: drain staged slots as multi-queue GP-DMA ---------------------
; CONTRACT fgts_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       ST_ROW_CNT / ST_COL_CNT and the staged slot buffers
;   out:      every staged slot transferred to VRAM; both counters zeroed
;   clobbers: A, X, Y, N, Z, C, ES_FGT_ST_NMI, and the channel's $43xx file
;   assumes:  VBlank. It programs its own VMAIN and VMADD. The NMI core
;             re-arms every channel from the scene_mgr shadow after the hook
;   tail:     rts
fgts_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgts_nmi"
    lda z:ST_ROW_CNT
    beq @rows_done
    sta z:ES_FGT_ST_NMI
    lda #$00
    sta a:$2115                         ; VMAIN: +1 word after low-byte write
    ; CHANNEL-LINT: ok — the A above is deliberately shared with DMAP, and
    ; `.assert ES_H_FGT_MZS_DMAP = 0` at the top of this file fails the build
    ; if the declared encoding ever stops being $00.
    sta a:FGTS_REGS + 0
    lda #ES_H_FGT_MZS_BBAD
    sta a:FGTS_REGS + 1
    lda #ES_FGT_ST_ROWS_BANK
    sta a:FGTS_REGS + 4
    ldx #0
    ldy #ES_FGT_ST_ROWS
@row:
    .a8
    .i16
    rep #$20
    .a16
    lda a:ES_FGT_ST_META, x
    sta a:$2116                         ; VMADD
    tya
    sta a:FGTS_REGS + 2                 ; A1T
    clc
    adc #128
    tay
    lda #128
    sta a:FGTS_REGS + 5                 ; DAS — re-armed EVERY slot
    sep #$20
    .a8
    lda #(1 << ES_H_FGT_MZS_CH)
    sta a:$420B
    inx
    inx
    dec z:ES_FGT_ST_NMI
    bne @row
    stz z:ST_ROW_CNT
@rows_done:
    .a8
    .i16
    lda z:ST_COL_CNT
    beq @cols_done
    sta z:ES_FGT_ST_NMI
    lda #$02
    sta a:$2115                         ; VMAIN: +128 words (column walk)
    lda #ES_H_FGT_MZS_DMAP
    sta a:FGTS_REGS + 0
    lda #ES_H_FGT_MZS_BBAD
    sta a:FGTS_REGS + 1
    lda #ES_FGT_ST_COLS_BANK
    sta a:FGTS_REGS + 4
    ldx #(FGTS_SLOTS * 2)
    ldy #ES_FGT_ST_COLS
@col:
    .a8
    .i16
    rep #$20
    .a16
    lda a:ES_FGT_ST_META, x
    sta a:$2116
    tya
    sta a:FGTS_REGS + 2
    clc
    adc #128
    tay
    lda #128
    sta a:FGTS_REGS + 5
    sep #$20
    .a8
    lda #(1 << ES_H_FGT_MZS_CH)
    sta a:$420B
    inx
    inx
    dec z:ES_FGT_ST_NMI
    bne @col
    stz z:ST_COL_CNT
@cols_done:
    .a8
    .i16
    rts
