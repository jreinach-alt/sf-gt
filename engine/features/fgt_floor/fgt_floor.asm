; =============================================================================
; fgt_floor.asm — SUPERFORGE GT: the Mode 7 floor for a runtime-selected track
; =============================================================================
; Scene-scoped (included inside the race scope). Forced blank + NMI masked
; throughout (scene enter) — direct port writes. The track is a RUNTIME
; number: every blob address is base + track * stride (the layout is
; engine/features/fgt_tracks/feature.toml's, packed by tools/fgt/pack.py).
;
; The including ROM supplies the blob labels at global scope:
;   fgt_floor_pals_bin   (the fgt_floor_pals claim)
; and asserts beside the .incbins that the world and tile blobs' chunk banks
; are consecutive and window-aligned alike (the arithmetic below depends on
; both, and bank_tiled alone promises neither).
.assert FGT_TRACKS_FORMAT = 2, error, "fgt_floor: fgt_tracks.inc format changed"

FGT_TRACK    = ES_FGT_TRK + 0           ; the track LAYOUT, 0..FGT_N_TRACKS-1
FGT_WBANK    = ES_FGT_TRK + 2           ; its world's first chunk bank
FGT_WBASE    = ES_FGT_TRK + 4           ; its world's window address ($8000/$0000)
FGTF_WR      = ES_FGT_FSCR + 0          ; seed: world row
FGTF_COL0    = ES_FGT_FSCR + 2          ; seed: first world column
FGTF_C       = ES_FGT_FSCR + 4          ; seed: dest column of span A
FGTF_T       = ES_FGT_FSCR + 6          ; seed: dest row base / span B col

FGT_WORLD_T      = 1 << 9               ; world side, tiles
FGT_WORLD_ROWB   = 1 << 9               ; bytes per world row
FGT_PAL_BYTES    = 160                  ; one track's floor palette
FGT_TILES_BYTES  = 1 << 14              ; one track's tileset (16 KB)
FGT_SEED_ROWS    = 128

FGT_CHR_REGS = $4300 + ES_D_FGT_CHR_UP_CH * 16
FGT_MAP_REGS = $4300 + ES_D_FGT_MAP_UP_CH * 16

.assert ES_R_FGT_WORLD_CHUNKS = FGT_N_BASE_WORLDS * 8, error, "fgt_floor: the world blob is not eight windows per first-visit layout"
.repeat ::FGT_N_TRACKS - ::FGT_N_BASE_WORLDS, LI
    .assert .ident(.sprintf("ES_R_FGT_WORLD%d_CHUNKS", LI + ::FGT_N_BASE_WORLDS)) = 8, error, "fgt_floor: a revisit world is not eight windows"
.endrepeat
.assert ES_R_FGT_TILES_CHUNKS * 2 = FGT_N_TRACKS, error, "fgt_floor: the tile blob is not two tilesets per window"
.assert ES_C_FGT_FLOOR_PAL_WORDS * 2 = FGT_PAL_BYTES, error, "fgt_floor: the CGRAM claim is not one track palette"

; --- fgtf_select: choose the track layout everything below reads -----------
; (revisits) A layout's world is not at a fixed stride: the first visits' six
; are one claim (eight chunks each), every revisit's is a claim of its own,
; wherever the allocator put it (a fast lane when one had room). So its first
; chunk bank and window address come from fgt_world_bank / fgt_world_addr
; (main.asm, far data), indexed by the layout.
; CONTRACT fgtf_select
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the track layout, 0..FGT_N_TRACKS-1
;   out:      FGT_TRACK, FGT_WBANK and FGT_WBASE set
;   clobbers: A, X, N, Z, C
;   assumes:  the caller keeps the number in range — it indexes ROM
;   tail:     rts
fgtf_select:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtf_select"
    sta z:FGT_TRACK
    asl
    tax
    lda f:fgt_world_addr, x
    sta z:FGT_WBASE
    lda f:fgt_world_bank, x
    sta z:FGT_WBANK
    rts

; --- the near entries of fgtf_upload_pal, fgtf_upload_chr, fgtf_upload_seed:
; run once, at the race's enter, so the bodies are in the far code bank
; (FARCODE, vendor/rom/exhirom_6m.cfg),
; behind a jsl: the same registers and widths in and out, and the contract
; the body's.
; CONTRACT fgtf_upload_pal
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      CGRAM words ES_C_FGT_FLOOR_PAL.. hold the track's palette
;   clobbers: A, X, Y, N, Z, C
;   assumes:  forced blank: this writes the CGRAM port
;   tail:     rts
fgtf_upload_pal:
    .a16
    .i16
    jsl fgtf_upload_pal_far
    rts
; CONTRACT fgtf_upload_chr
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      16 KB written to the ODD VRAM bytes from word 0 (VMAIN $80 plus
;             a single-register DMA to $2119 walks the interleave)
;   clobbers: A, N, Z, C
;   assumes:  forced blank: this writes the VRAM port
;   tail:     rts
fgtf_upload_chr:
    .a16
    .i16
    jsl fgtf_upload_chr_far
    rts
; CONTRACT fgtf_upload_seed
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = centre tile x, Y = centre tile y (world tiles, 0..511);
;             FGT_WBANK, FGT_WBASE
;   out:      the window written at its wrapped tilemap positions
;   clobbers: A, X, Y, N, Z, C, V, and the fgt_fscr scratch
;   assumes:  forced blank: this writes the VRAM port
;   tail:     rts
fgtf_upload_seed:
    .a16
    .i16
    jsl fgtf_upload_seed_far
    rts

.pushseg
.segment "FARCODE"
; --- fgtf_upload_pal: the track's 80 floor colours to CGRAM -----------------
; CONTRACT fgtf_upload_pal_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      CGRAM words ES_C_FGT_FLOOR_PAL.. hold the track's palette
;   clobbers: A, X, Y, N, Z, C
;   assumes:  forced blank: this writes the CGRAM port
;   tail:     rtl (behind fgtf_upload_pal, a jsl away)
fgtf_upload_pal_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtf_upload_pal"
    ; X = track * 160 = track * 128 + track * 32
    lda z:FGT_TRACK
    xba
    lsr                                 ; * 128
    sta z:FGTF_T
    lda z:FGT_TRACK
    asl
    asl
    asl
    asl
    asl                                 ; * 32
    clc
    adc z:FGTF_T
    tax
    ldy #FGT_PAL_BYTES
    sep #$20
    .a8
    lda #ES_C_FGT_FLOOR_PAL
    sta a:$2121                         ; CGADD
@b: .a8
    lda f:fgt_floor_pals_bin, x
    sta a:$2122
    inx
    dey
    bne @b
    rep #$20
    .a16
    rtl

; --- fgtf_upload_chr: the track's 256 tiles into the Mode 7 CHR -------------
; CONTRACT fgtf_upload_chr_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK
;   out:      16 KB written to the ODD VRAM bytes from word 0 (VMAIN $80 plus
;             a single-register DMA to $2119 walks the interleave)
;   clobbers: A, N, Z, C
;   assumes:  forced blank: this writes the VRAM port
;   tail:     rtl (behind fgtf_upload_chr, a jsl away)
fgtf_upload_chr_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtf_upload_chr"
    stz a:$2116                         ; VMADD = 0 (Mode 7 base is fixed)
    lda z:FGT_TRACK
    and #1
    beq :+
    lda #FGT_TILES_BYTES                ; the odd track: second half-window
:   .a16
    .i16
    clc
    adc #ES_R_FGT_TILES_T0_ADDR
    sta a:FGT_CHR_REGS + 2              ; A1T
    lda #FGT_TILES_BYTES
    sta a:FGT_CHR_REGS + 5              ; DAS
    lda z:FGT_TRACK
    lsr                                 ; two tilesets per window
    clc
    adc #ES_R_FGT_TILES_T0_BANK
    sep #$20
    .a8
    sta a:FGT_CHR_REGS + 4              ; A1B
    lda #$80
    sta a:$2115                         ; VMAIN: step after $2119
    lda #ES_D_FGT_CHR_UP_DMAP
    sta a:FGT_CHR_REGS + 0
    lda #ES_D_FGT_CHR_UP_BBAD
    sta a:FGT_CHR_REGS + 1              ; BBAD: VMDATAH (odd bytes = CHR)
    lda #(1 << ES_D_FGT_CHR_UP_CH)
    sta a:$420B
    rep #$20
    .a16
    rtl

; =============================================================================
; fgtf_upload_seed — the 128x128 window of the track's world around a tile
; =============================================================================
; Rows [cy-64, cy+64) x cols [cx-64, cx+64), each byte at the tilemap's LOW
; byte at its WRAPPED position (row & 127, col & 127) — the PPU samples mod
; 128, so a sequentially built seed looks right on frame 0 and tears the first
; time the streamer rewrites a row. Per world row the strip splits into two
; spans at the destination wrap; the world edge (512) is a multiple of 128 so
; a source wrap always lands on the destination wrap. VMADD is re-set per span
; (auto-increment would walk into the next VRAM row) and DAS re-armed per span
; (it is single-shot). mode7_floor's kernel, with the chunk bank taken from
; the runtime layout (fgtf_select).
;
; CONTRACT fgtf_upload_seed_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = centre tile x, Y = centre tile y (world tiles, 0..511);
;             FGT_WBANK, FGT_WBASE
;   out:      the window written at its wrapped tilemap positions
;   clobbers: A, X, Y, N, Z, C, V, and the fgt_fscr scratch
;   assumes:  forced blank: this writes the VRAM port
;   tail:     rtl (behind fgtf_upload_seed, a jsl away)
fgtf_upload_seed_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtf_upload_seed"
    txa
    sec
    sbc #(FGT_SEED_ROWS / 2)
    and #(FGT_WORLD_T - 1)
    sta z:FGTF_COL0
    and #127
    sta z:FGTF_C
    tya
    sec
    sbc #(FGT_SEED_ROWS / 2)
    and #(FGT_WORLD_T - 1)
    sta z:FGTF_WR
    sep #$20
    .a8
    lda #$00
    sta a:$2115                         ; VMAIN: step after $2118 (low bytes)
    lda #ES_D_FGT_MAP_UP_DMAP
    sta a:FGT_MAP_REGS + 0
    lda #ES_D_FGT_MAP_UP_BBAD
    sta a:FGT_MAP_REGS + 1              ; BBAD: VMDATAL
    rep #$20
    .a16
    ldy #FGT_SEED_ROWS
@row:
    .a16
    .i16
    ; ---- chunk bank = the layout's first chunk bank + (wr >> 6) -----------
    lda z:FGTF_WR
    .repeat 6
        lsr
    .endrepeat
    clc
    adc z:FGT_WBANK
    sep #$20
    .a8
    sta a:FGT_MAP_REGS + 4              ; A1B (both spans of this row)
    rep #$20
    .a16
    ; ---- rowbase -> X: window base + (wr & 63) * 512 ----------------------
    lda z:FGTF_WR
    and #63
    xba
    asl
    clc
    adc z:FGT_WBASE
    tax
    ; ---- dest row base: (wr & 127) * 128 ----------------------------------
    lda z:FGTF_WR
    and #127
    xba
    lsr
    sta z:FGTF_T
    ; ---- span A: (128 - c) bytes at dest col c ----------------------------
    clc
    adc z:FGTF_C
    sta a:$2116                         ; VMADD = destrow + c
    txa
    clc
    adc z:FGTF_COL0
    sta a:FGT_MAP_REGS + 2              ; A1T = rowbase + col0
    lda #FGT_SEED_ROWS
    sec
    sbc z:FGTF_C
    sta a:FGT_MAP_REGS + 5              ; DAS = 128 - c
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_MAP_UP_CH)
    sta a:$420B
    rep #$20
    .a16
    ; ---- span B (only when c != 0): c bytes at dest col 0 -----------------
    lda z:FGTF_C
    beq @next
    lda z:FGTF_T
    sta a:$2116                         ; VMADD = destrow + 0
    lda #FGT_SEED_ROWS
    sec
    sbc z:FGTF_C
    clc
    adc z:FGTF_COL0
    and #(FGT_WORLD_T - 1)              ; src col of span B (world wrap)
    sta z:FGTF_T
    txa
    clc
    adc z:FGTF_T
    sta a:FGT_MAP_REGS + 2              ; A1T = rowbase + span B col
    lda z:FGTF_C
    sta a:FGT_MAP_REGS + 5              ; DAS = c
    sep #$20
    .a8
    lda #(1 << ES_D_FGT_MAP_UP_CH)
    sta a:$420B
    rep #$20
    .a16
@next:
    .a16
    .i16
    lda z:FGTF_WR
    inc
    and #(FGT_WORLD_T - 1)
    sta z:FGTF_WR
    dey
    beq @done
    jmp @row                            ; (bne is out of range)
@done:
    .a16
    .i16
    rtl
.popseg
