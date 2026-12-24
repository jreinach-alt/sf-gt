; =============================================================================
; arrival.inc — SUPERFORGE GT, the enhanced build: the film's end IS the title
; =============================================================================
; docs/fgt/opening_spec.md §3. Included by scenes/opening.asm (BANK190).
;
;   beat 124  the film's picture has just come to rest: every picture after it
;             is the same. The player stops on it (op_seek cut the count), in
;             buffer A, and buffer B's memory is free. The title's tiles go
;             there from ROM, through the player's own three windows a frame
;             (ar_window: the film's budget and deadlines, not the chip's data)
;   +2 or 3   THE CHANGE: in one VBlank BGMODE, the maps, the tile bases and
;             all colours become the title's. The picture is the same picture
;             (tools/fgt/arrival_fx.py proves it, tests/test_fgt_opening.py
;             looks); buffer A is free, the rest of the title follows
;   ..125.25  the bars open: the gate's table and window 1, a step a frame
;   ..126     the beam crosses: BG3 on the subscreen, added as light; the logo,
;             in sprites, stands left of its edge (window 1, a line at a time)
;
; If the film is not standing on that picture in time (a slow cartridge), none
; of this starts, and the title is cut to on beat 126 as a skip does.
.include "fgt_arrive.inc"               ; GENERATED (tools/fgt/arrival_fx.py)

AR_CHR   = ::ES_R_FGT_UI_TITLE_CHR_ADDR ; (constants, for the list's sums)
AR_VBG   = $2000                        ; the title's memory (engine_state_title
AR_VT1   = AR_VBG + 896 * 16            ; .inc's; checked against it below)
AR_VSKY  = $7400
AR_VMAP  = $7800
AR_VT2A  = $4000 + 608 * 16
AR_VT2B  = $4000 + 704 * 16
AR_VOBJ2 = $1000
AR_VBEAM = $6000 + 320 * 8
AR_VBMAP = $6400
.assert AR_VBG = ::title::ES_V_FGT_SCR_CHR && AR_VT1 = ::title::ES_V_FGT_LINES_MAP && AR_VSKY = ::title::ES_V_FGT_PAN_MAP && AR_VMAP = ::title::ES_V_FGT_SCR_MAP && AR_VOBJ2 = ::title::ES_V_FGT_TI_CHR + $1000 && ::title::ES_V_FGT_TXT_CHR = $7000, error, "arrival: the title's memory has moved"
.assert AR_VT1 + FGA_T1 * 16 <= ES_V_FV2_CHR_Z && AR_VBG + 256 * 16 >= ES_V_FV2_MAP_A + ES_V_FV2_MAP_A_WORDS, error, "arrival: something written before the change is on the screen"
.assert ES_V_FV2_CHR_Z + FV2_BLANK * 32 + 32 <= AR_VSKY + FGA_ROW0 * 32, error, "arrival: the film's blank tile is written before the change"

; --- the list: what goes where, in order ------------------------------------------
; 8 bytes a record: source (word), bank, flags, VRAM word, bytes. A window
; takes records up to the next AR_F_NEW.
AR_F_NEW  = 1                           ; a window starts here
AR_F_CHG  = 2                           ; no copy: the change
AR_F_VBL  = 4                           ; no copy: from here in VBlank alone (the
                                        ; bars are open: there are no bands)
AR_F_END  = 8                           ; no copy: all is there
AR_ROOM   = FV2_WV                      ; bytes a window; a record costs its
AR_OVER   = 128                         ; set-up's time, as bytes
ar_left  .set 0
.macro AR_WINDOW
ar_left  .set 0
.endmacro
.macro AR_COPY src, ofs, vram, bytes
ar_b     .set bytes
ar_o     .set 0
    .repeat 8
        .if ar_b > 0
            .if ar_left < 512 .and ar_left < ar_b + AR_OVER
ar_left  .set AR_ROOM
ar_f     .set AR_F_NEW
            .else
ar_f     .set 0
            .endif
ar_n     .set ar_b
            .if ar_n > ar_left - AR_OVER
ar_n     .set ar_left - AR_OVER
            .endif
    .word .loword(src + ofs) + ar_o
    .byte ^src, ar_f
    .word vram + ar_o / 2, ar_n
ar_left  .set ar_left - ar_n - AR_OVER
ar_b     .set ar_b - ar_n
ar_o     .set ar_o + ar_n
        .endif
    .endrepeat
    .assert ar_b = 0, error, "arrival: a copy of more pieces than AR_COPY makes"
.endmacro
.macro AR_MARK flag
    .word 0
    .byte 0, flag | AR_F_NEW
    .word 0, 0
AR_WINDOW
.endmacro
.macro AR_PIECE tile, n, at
    AR_COPY ::fgt_ui_title_chr_bin, (tile) * 32, AR_VBG + (at) * 16, (n) * 32
.endmacro

ar_list:
    ; ---- while the film's picture is up: all its buffer A does not hold -------
    AR_COPY ::fgt_ui_title_chr_bin, 256 * 32, AR_VBG + 256 * 16, (896 - 256) * 32
    FGA_PIECE_LIST AR_PIECE             ; (over tiles the bars hide)
    AR_COPY ar_t_bin, 0, AR_VT1, FGA_T1 * 32
    AR_COPY ar_m_bin, 0, AR_VMAP + FGA_ROW0 * 32, FGA_ROWS * 64
    AR_COPY ar_m_bin, (FGA_ROWS + FGA_R1 + FGA_ROW0) * 64, AR_VSKY + FGA_ROW0 * 32, (FGA_R2 - FGA_ROW0) * 64
    AR_COPY ::title::fgev_sky_map, FGA_R2 * 64, AR_VSKY + FGA_R2 * 32, (28 - FGA_R2) * 64
    AR_MARK AR_F_CHG
    ; ---- the picture is the title's: the rest of what the bars will show -------
    AR_COPY ::fgt_ui_title_chr_bin, 0, AR_VBG, 256 * 32
    AR_COPY ar_m_bin, (FGA_ROWS + FGA_R1) * 64, AR_VSKY, FGA_ROW0 * 64
    AR_COPY ar_t_bin, FGA_T1 * 32, AR_VT2A, FGA_T2A * 32
    AR_COPY ar_t_bin, (FGA_T1 + FGA_T2A) * 32, AR_VT2B, FGA_T2B * 32
    AR_WINDOW                           ; (the picture's map: whole, in one window)
    AR_COPY ar_m_bin, FGA_ROWS * 64, AR_VMAP, FGA_R1 * 64
    AR_COPY ::fgt_ui_title_map_bin, FGA_R1 * 64, AR_VMAP + FGA_R1 * 32, (28 - FGA_R1) * 64
.macro AR_BACK tile, n, at
    AR_COPY ::fgt_ui_title_chr_bin, (at) * 32, AR_VBG + (at) * 16, (n) * 32
.endmacro
    FGA_PIECE_LIST AR_BACK              ; (the tiles the bars hid, their own again)
    AR_MARK AR_F_VBL
    AR_COPY ar_obj_bin, 0, AR_VOBJ2, 256 * 32
    AR_COPY ar_beam_bin, 0, AR_VBEAM, FGA_BEAM_BYTES
    AR_COPY ar_bmap_bin, 0, AR_VBMAP, 16 * 64
    AR_MARK AR_F_END

; --- ar_begin: may it start? ------------------------------------------------------
; In/out A16 I16. The tick's, from beat 124 on, while the film's state is on.
ar_begin:
    .a16
    .i16
    lda z:ES_FV2_STATE
    cmp #FV2_ST_DONE
    bne @out
    ldx #6
    jsr op_when                         ; the picture to stand on
    cmp z:ES_FV2_SHOWN
    bne @out
    lda z:ES_FV2_FRONT
    bne @out
    ldx #8
    jsr op_when
    cmp z:US_OI                         ; the bars' first frame: too late?
    beq @out
    bcc @out
    lda #.loword(ar_list)
    sta z:US_OAR
    stz z:US_OARM
    lda #FV2_ST_GUEST
    sta z:ES_FV2_STATE                  ; its windows are ar_window's
    lda #OP_S_ARRIVE
    sta z:US_OST
@out:
    .a16
    .i16
    rts

; --- ar_window: a window of the player's (its IRQ's or the NMI's) -----------------
; WIDTH-RISK: entered and left A8 I16 DB=0 (fv2_window's). Clobbers A, X, Y.
; ES_FV2_WIN: 0 the bottom band, 1 VBlank, 2 the top band.
AR_REC   = ^ar_list * 65536              ; (a record is AR_REC + its word)
AR_M_VBL = 1                            ; US_OARM: VBlank alone
AR_M_CHG = 2                            ; the picture is the title's
AR_M_END = 4                            ; all is there
AR_REGS  = $4300 + ES_H_FV2_VQ_CH * 16
ar_window:
    .a8
    .i16
    lda z:US_OARM
    and #AR_M_END
    bne @out
    lda z:ES_FV2_WIN
    cmp #1
    beq @go
    cmp #2
    bne :+
    FV2_VLINE                           ; the top band: time for a whole window?
    cmp #FV2_VLATE(AR_ROOM)
    bcs @out                            ; (no: the next one takes it)
:   .a8
    .i16
    lda z:US_OARM
    and #AR_M_VBL
    bne @out
@go:
    .a8
    .i16
    ldx z:US_OAR
    lda f:AR_REC + 3, x
    bit #(AR_F_CHG | AR_F_VBL | AR_F_END)
    beq @copy
    bit #AR_F_CHG
    beq @mode
    lda z:ES_FV2_WIN
    cmp #1
    bne @out                            ; the change is VBlank's
    jsr ar_change
    lda #AR_M_CHG
    bra @mark
@mode:
    .a8
    .i16
    bit #AR_F_VBL
    beq :+
    lda #AR_M_VBL
    bra @mark
:   .a8
    .i16
    lda #AR_M_END
@mark:
    .a8
    .i16
    tsb z:US_OARM
    rep #$20
    .a16
    lda z:US_OAR
    clc
    adc #8
    sta z:US_OAR
    sep #$20
    .a8
@out:
    .a8
    .i16
    rts
@copy:
    .a8
    .i16
    lda #$80
    sta a:$2115                         ; VMAIN: +1 word after the high byte
    lda #(ES_H_FV2_VQ_DMAP & 7)         ; the claim's, its source counting up
    sta a:AR_REGS + 0
    lda #ES_H_FV2_VQ_BBAD
    sta a:AR_REGS + 1
@next:
    .a8
    .i16
    lda f:AR_REC + 2, x
    sta a:AR_REGS + 4
    rep #$20
    .a16
    lda f:AR_REC + 0, x
    sta a:AR_REGS + 2
    lda f:AR_REC + 4, x
    sta a:$2116
    lda f:AR_REC + 6, x
    sta a:AR_REGS + 5
    txa
    clc
    adc #8
    tax
    sep #$20
    .a8
    lda #(1 << ES_H_FV2_VQ_CH)
    sta a:$420B
    lda f:AR_REC + 3, x
    lsr                                 ; AR_F_NEW
    bcc @next
    stx z:US_OAR
    rts

; ar_change: the one VBlank. The whole of CGRAM, then the layers. A8 I16.
ar_change:
    .a8
    .i16
    stz a:$2121
    ldx #.loword(ar_cg_bin)
    stx a:FV2_BC_REGS + 2
    lda #^ar_cg_bin
    sta a:FV2_BC_REGS + 4
    ldx #FV2_PAL_BYTES
    stx a:FV2_BC_REGS + 5
    lda #(ES_H_FV2_BC_DMAP & 7)
    sta a:FV2_BC_REGS + 0
    lda #ES_H_FV2_BC_BBAD
    sta a:FV2_BC_REGS + 1
    lda #(1 << ES_H_FV2_BC_CH)
    sta a:$420B
    lda #(1 | (1 << 3))
    sta a:$2105                         ; BGMODE 1, BG3 in front
    lda #::title::ES_V_FGT_SCR_MAP_SC_BASE
    sta a:$2107
    lda #::title::ES_V_FGT_PAN_MAP_SC_BASE
    sta a:$2108
    lda #(::title::ES_V_FGT_SCR_CHR_NBA | (::title::EV_BG2_NBA << 4))
    sta a:$210B
    stz a:$210F
    stz a:$210F                         ; BG2HOFS 0
    lda #255
    sta a:$2110
    sta a:$2110                         ; BG2VOFS -1, as BG1's
    lda #16                             ; window 1: the film's width; the title's
    sta a:$2126                         ; layers are masked outside it
    lda #239
    sta a:$2127
    lda #$33
    sta a:$2123                         ; W12SEL: BG1, BG2, window 1 inverted
    lda #$03
    sta a:$212E                         ; TMW
    sta a:$212C                         ; TM: BG1, BG2
    rts

ar_t_bin:
    .incbin "fgt/fgt_arrive_t.bin"
ar_m_bin:
    .incbin "fgt/fgt_arrive_m.bin"
ar_cg_bin:
    .incbin "fgt/fgt_arrive_cg.bin"
ar_spr_bin:
    .incbin "fgt/fgt_arrive_spr.bin"
ar_sch_bin:
    .incbin "fgt/fgt_arrive_sch.bin"
ar_flash_bin:
    .incbin "fgt/fgt_arrive_flash.bin"
ar_bmap_bin:
    .incbin "fgt/fgt_arrive_bmap.bin"

; the rest of it stands after the allocator's blobs in window 189: only this
; build has it, ld65 refuses the window if a blob grows into it
.pushseg
.segment "BANK189"
ar_obj_bin:
    .incbin "fgt/fgt_arrive_obj.bin"
ar_beam_bin:
    .incbin "fgt/fgt_arrive_beam.bin"
ar_ramp_bin:
    .incbin "fgt/fgt_arrive_ramp.bin"
.popseg
