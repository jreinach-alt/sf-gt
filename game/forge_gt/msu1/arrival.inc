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
AR_VSKY2 = $6000                        ; where the stars' tiles will be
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
AR_EASY   = 3200                        ; ...and once the bars are opening: there
                                        ; are twice the frames it needs before the
                                        ; beam, so no window ends near line 0
ar_room  .set AR_ROOM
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
ar_left  .set ar_room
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

.macro AR_SEND src, ofs, vram, bytes
    ldx #(vram)
    stx a:$2116
    ldx #.loword(src + ofs)             ; FAR-LINT: ok — a DMA source; its bank goes to A1B below
    stx a:AL_REGS + 2
    lda #^src
    sta a:AL_REGS + 4
    ldx #(bytes)
    stx a:AL_REGS + 5
    lda #(1 << ::title::ES_H_FGT_TIQ_CH)
    sta a:$420B
.endmacro
.macro AR_WHEN what                     ; A = FGA_<region>_<what>
    lda #.ident(.concat("FGA_NTSC_", what))
    ldx z:ES_RGN_PAL
    beq :+
    lda #.ident(.concat("FGA_PAL_", what))
:   .a16
    .i16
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
ar_room  .set AR_EASY
    AR_COPY ar_obj_bin, 0, AR_VOBJ2, 256 * 32
    AR_COPY ar_beam_bin, 0, AR_VBEAM, FGA_BEAM_BYTES
    AR_COPY ar_bmap_bin, 0, AR_VBMAP, 16 * 64
    AR_COPY ::fgt_title_fx_bin, 0, ::title::ES_V_FGT_TI_CHR, ::ES_R_FGT_TITLE_FX_SIZE
    AR_COPY ::title::fgev_sky_map, 0, AR_VSKY2, 28 * 64  ; (beat 126's: live_nmi_far)
    AR_COPY ::fgt_font_bin, 0, ::title::ES_V_FGT_TXT_CHR, ::ES_R_FGT_FONT_SIZE
    AR_COPY ::ES_FGT_TXT_BUF_LONG, 0, ::title::ES_V_FGT_TXT_MAP, ::ES_FGT_TXT_BUF_SIZE
    AR_MARK AR_F_END

; --- ar_begin: may it start? ------------------------------------------------------
; In/out A16 I16. The tick's, from beat 124 on, while the film's state is on.
ar_begin:
    .a16
    .i16
    lda z:ES_FV2_STATE
    cmp #FV2_ST_DONE
    bne @b_out
    ldx #6
    jsr op_when                         ; the picture to stand on
    cmp z:ES_FV2_SHOWN
    bne @b_out
    lda z:ES_FV2_FRONT
    bne @b_out
    ldx #8
    jsr op_when
    cmp z:US_OI                         ; the bars' first frame: too late?
    beq @b_out
    bcc @b_out
    lda #.loword(ar_list)               ; FAR-LINT: ok — ar_window reads it long, from AR_REC
    sta z:US_OAR
    stz z:US_OARM
    jsl fgtt_clear_l                    ; (the list sends the text's surface, blank)
    lda #FV2_ST_GUEST
    sta z:ES_FV2_STATE                  ; its windows are ar_window's
    lda #OP_S_ARRIVE
    sta z:US_OST
@b_out:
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
    bne @w_out
    lda z:ES_FV2_WIN
    cmp #1
    beq @go
    cmp #2
    bne :+
    FV2_VLINE                           ; the top band: time for a whole window?
    cmp #FV2_VLATE(AR_ROOM)
    bcs @w_out                            ; (no: the next one takes it)
:   .a8
    .i16
    lda z:US_OARM
    and #AR_M_VBL
    bne @w_out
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
    bne @w_out                            ; the change is VBlank's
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
@w_out:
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
    ldx #.loword(ar_cg_bin)             ; FAR-LINT: ok — a DMA source; its bank goes to A1B below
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

AR_FULL  = 400                          ; a core this far left: no beam yet

; --- ar_tick: the arrival's frame US_OI ----------------------------------------------
; TICK: ok — display frames, each region's own list (tools/fgt/arrival_fx.py schedule)
; In/out A16 I16. C set: the title is on (the scene has changed): the tick ends.
ar_tick:
    .a16
    .i16
    AR_WHEN "OPEN"
    pha                                 ; WIDTH-RISK: pushed A16 (2 B)
    lda z:US_OI
    sec
    sbc 1, s
    plx                                 ; WIDTH-RISK: pulled I16
    bcc @t_out
    cmp #(FGA_PAL_REC / 4)              ; (NTSC's records; PAL has fewer)
    bcs @last
    ldx z:ES_RGN_PAL
    beq :+
    cmp #((FGA_SCH - FGA_PAL_REC) / 4)
    bcs @last
    adc #(FGA_PAL_REC / 4)              ; (C clear)
:   .a16
    .i16
    asl
    asl
    tax
    lda z:US_OARM
    and #AR_M_VBL
    beq @t_out                            ; (not all there yet: the bars wait)
    lda f:ar_sch_bin, x
    sta z:US_OBAR
    lda f:ar_sch_bin + 2, x
    sta z:US_OCORE
    lda #OP_N_BARS
    ldy z:US_OCORE
    cpy #.loword(-AR_FULL)
    beq @stage
    lda z:US_OARM
    and #AR_M_END
    beq @t_out
    jsr ar_logo
    lda #(OP_N_BARS | OP_N_BEAM)
@stage:
    .a16
    .i16
    tsb z:US_ONMI
@t_out:
    .a16
    .i16
    clc
    rts
@last:
    .a16
    .i16
    ; ---- beat 126: this tick stages the title's own first frame ----------------
    lda z:US_OARM
    and #AR_M_END
    beq @cut
    lda z:US_OSONG
    beq @cut
    jsr msu1_stop
.ifdef FGT_FILMCHECK
    jsr op_keep
.endif
    jsl live_l
    sec
    rts
@cut:
    .a16
    .i16
    jsl op_leave                        ; (never seen: a cartridge that lost whole
    sec                                 ; frames of the arrival)
    rts

; ar_logo: the logo's sprites, and the sun's, each in the colours of its distance
; behind the beam. Its rows' distances: core - y / 2 - x. A16 I16. Clobbers all.
AR_PAL0  = (3 << 4) | 1                 ; priority 3, the second name table
ar_logo:
    .a16
    .i16
    ldy #0
@spr:
    .a16
    .i16
    tyx
    lda f:ar_spr_bin, x                 ; x | y << 8
    sta a:AR_OAM, y
    and #$00FF
    sta z:US_OT
    lda f:ar_spr_bin, x
    xba
    and #$00FF
    lsr
    clc
    adc z:US_OT
    eor #$FFFF
    sec
    adc z:US_OCORE                      ; core - (x + y / 2)
    bpl :+
    lda #0
:   .a16
    .i16
    lsr
    lsr
    lsr
    cmp #(ar_heat_end - ar_heat)
    bcc :+
    lda #(ar_heat_end - ar_heat - 1)
:   .a16
    .i16
    phx
    tax
    lda f:ar_heat, x
    plx                                 ; (N, Z only)
    and #$00FF
    xba
    ora f:ar_spr_bin + 2, x             ; the tile (its high byte is 0)
    sta a:AR_OAM + 2, y
    iny
    iny
    iny
    iny
    cpy #(FGA_SPR * 4)
    bcc @spr
    ; ---- the sun, the evening's own, behind the picture -------------------------
    ldx #(3 * 4)
:   lda f:ar_sun, x
    sta a:OP_OAM, x
    lda f:ar_sun + 2, x
    sta a:OP_OAM + 2, x
    dex
    dex
    dex
    dex
    bpl :-
    ldx #(3 * 4)                        ; the emblem's other four, and the two
:   lda #(240 << 8)                     ; between: off screen
    sta a:OP_OAM + 16, x
    dex
    dex
    dex
    dex
    bpl :-
    sta a:AR_OAM + FGA_SPR * 4
    sta a:AR_OAM + FGA_SPR * 4 + 4
    ldx #(68 / 4 - 1)                   ; all small, all x below 256
    sep #$20
    .a8
:   stz a:ES_OAM_SHADOW + 512, x
    dex
    bpl :-
    rep #$20
    .a16
    lda #1
    sta z:US_OLIVE
    rts
; the palette for each 8 pixels behind the core, hottest first (FGA_P_*: the
; order arrival_fx.py coloured them in)
ar_heat:
    .repeat 17, HI
        .byte AR_PAL0 | (((FGA_HEAT_PALS >> (((HI * 8) / 20) * 4)) & 15) << 1)
    .endrepeat
    .byte AR_PAL0 | (3 << 1)
ar_heat_end:
AR_OAM   = ES_OAM_SHADOW + ES_O_FGT_OP_LOGO * 4
AR_SUN_A = ((2 << 4) | (1 << 1) | 1) << 8       ; the evening's EV_ATTR_D
.assert ES_O_FGT_OP_LOGO = 0 && FGA_SPR + 2 <= ES_O_FGT_OP_LOGO_SPRITES && ES_O_FGT_OP_OAM = 60, error, "arrival: the logo's sprites"
ar_sun:
.repeat 4, SI
    .word (FGA_SUN_X + (SI & 1) * 16) | ((FGA_SUN_Y + (SI >> 1) * 16) << 8), AR_SUN_A | (::FGEV_T_SUN + SI * 2)
.endrepeat

; --- ar_nmi: the bars and the beam (VBlank, before the player's window) ------------
; WIDTH-RISK: entered and left A8 I16.
AR_BEAM_BITS = $33                      ; colour math: BG1, BG2, OBJ (palettes
                                        ; 4..7: the hot ones), the backdrop
AR_GATE  = ES_H_BB_GATE_CH * 16
ar_nmi:
    .a8
    .i16
    lda z:US_OBAR
    beq @open
    sta f:ES_BB_TABLE_LONG + 0          ; the gate's four counts (blank_bands)
    lda #112
    sec
    sbc z:US_OBAR
    sta f:ES_BB_TABLE_LONG + 3
    sta f:ES_BB_TABLE_LONG + 6
    lda z:US_OBAR + 1
    sta a:$2126
    eor #$FF
    sta a:$2127
    bra @beam
@open:
    .a8
    .i16
    lda z:US_OARM
    bit #AR_M_OPEN
    bne @beam
    ora #AR_M_OPEN                      ; once: no gate, no mask, no band IRQ
    sta z:US_OARM
    lda z:ES_SM_NMI + 2
    and #<~(1 << ES_H_BB_GATE_CH)
    sta z:ES_SM_NMI + 2
    stz a:$2123
    stz a:$212E
    lda #$81
    sta a:$4200                         ; NMITIMEN: NMI + auto-joypad
@beam:
    .a8
    .i16
    lda z:US_ONMI
    and #OP_N_BEAM
    bne :+
    rts
:   .a8
    .i16
    lda z:US_OARM
    bit #AR_M_BEAM
    beq :+
    jmp @move
:   .a8
    .i16
    ora #AR_M_BEAM
    sta z:US_OARM
    ; ---- its first frame: the layers. BG3 is the beam, below the screen; what is
    ; above it takes its light --------------------------------------------------
    lda #(1 | (1 << 3) | (1 << 6))
    sta a:$2105                         ; BGMODE 1, BG3 of 16x16 tiles
    lda #(AR_VBMAP >> 8)
    sta a:$2109                         ; BG3SC
    lda #6
    sta a:$210C                         ; BG34NBA: $6000
    lda #255
    sta a:$2112
    sta a:$2112                         ; BG3VOFS -1
    lda #4
    sta a:$212D                         ; TS: BG3
    lda #2
    sta a:$2130                         ; CGWSEL: add the subscreen
    lda #AR_BEAM_BITS
    sta a:$2131                         ; CGADSUB
    lda #$E0
    sta a:$2132                         ; COLDATA 0
    lda #((3 << 5) | ::title::ES_V_FGT_TI_CHR_OBSEL_BASE)
    sta a:$2101
    lda #1
    sta a:$2126                         ; WH0; WH1 is the edge's, a line at a time
    lda #$03
    sta a:$2125                         ; WOBJSEL: window 1, inverted
    stz a:$212B
    lda #$10
    sta a:$212E                         ; TMW: sprites
    lda #$13
    sta a:$212C                         ; TM: BG1, BG2, sprites
    ; the edge's HDMA, on the gate's channel (the gate is over): the shadow
    ; scene_mgr re-arms the channel from
    ldx #AR_GATE
    lda #$40                            ; CHANNEL-LINT: ok — the gate's own channel, its table over: indirect, one byte
    sta f:ES_SM_HDMA_LONG + 0, x
    lda #$27                            ; WH1
    sta f:ES_SM_HDMA_LONG + 1, x
    lda #<US_AWIN
    sta f:ES_SM_HDMA_LONG + 2, x
    lda #>US_AWIN
    sta f:ES_SM_HDMA_LONG + 3, x
    lda #^US_AWIN_LONG
    sta f:ES_SM_HDMA_LONG + 4, x
    lda #^ar_ramp_bin
    sta f:ES_SM_HDMA_LONG + 7, x
    lda #($80 | 112)
    sta f:US_AWIN_LONG + 0
    sta f:US_AWIN_LONG + 3
    lda #0
    sta f:US_AWIN_LONG + 6              ; (and the pointer fetched after it)
    sta f:US_AWIN_LONG + 7
    lda z:ES_SM_NMI + 2
    ora #(1 << ES_H_BB_GATE_CH)
    sta z:ES_SM_NMI + 2
@move:
    .a8
    .i16
    rep #$20
    .a16
    lda #FGA_BEAM_X0
    sec
    sbc z:US_OCORE
    sta z:US_OT + 0
    sep #$20
    .a8
    lda z:US_OT + 0
    sta a:$2111
    lda z:US_OT + 1
    sta a:$2111                         ; BG3HOFS: the core at US_OCORE on line 0
    rep #$20
    .a16
    lda #FGA_RAMP_C                     ; the edge: ramp[2 * (400 - core) + line]
    sec
    sbc z:US_OCORE
    asl
    adc #.loword(ar_ramp_bin)           ; (C clear)
    sta f:US_AWIN_LONG + 1
    adc #112
    sta f:US_AWIN_LONG + 4
    sep #$20
    .a8
    rts
AR_M_OPEN = 8                           ; US_OARM: the bars are gone
AR_M_BEAM = 16                          ; ...the beam's layers are on

; --- ar_off: the registers the title does not write, as it finds them (a skip) ------
; In/out A16 I16, forced blank.
ar_off:
    .a16
    .i16
    sep #$20
    .a8
    stz a:$2123                         ; W12SEL
    stz a:$2125                         ; WOBJSEL
    stz a:$212D                         ; TS
    stz a:$212E                         ; TMW
    stz a:$2130                         ; CGWSEL
    stz a:$2131                         ; CGADSUB
    lda #$E0
    sta a:$2132                         ; COLDATA
    rep #$20
    .a16
    rts

; --- live_nmi_far: beat 126 and the flash's frames (the title's VBlank) -------------
; US_ALIVE counts them from 1; 0: over. The first puts the logo in the picture
; and the title's registers on, in the VBlank that takes the sprites off. The
; next four send what the sprites, the beam and the first one's sky map stood
; on: the moon's tiles, the stars', two of the effects' palettes; then the
; train's places are blanked, as after the intro. WIDTH-RISK: entered and left A8 I16.
AL_REGS  = $4300 + ::title::ES_H_FGT_TIQ_CH * 16
AL_MOON  = AR_VOBJ2 + ::FGEV_T_MOON * 16
live_nmi_far:
    .a8
    .i16
    lda #$80
    sta a:$2115
    lda #::title::ES_H_FGT_TIQ_DMAP
    sta a:AL_REGS + 0
    lda #::title::ES_H_FGT_TIQ_BBAD
    sta a:AL_REGS + 1
    rep #$20
    .a16
    lda a:US_ALIVE
    and #$00FF
    cmp #((@steps_end - @steps) / 2 + 1)
    bcc :+
    lda #((@steps_end - @steps) / 2)
:   .a16
    .i16
    asl
    tax
    sep #$20                            ; (every step is entered A8)
    .a8
    jmp (@steps - 2, x)                 ; (the table is read from this bank)
@steps:
    .word .loword(@first), .loword(@moon), .loword(@stars), .loword(@more), .loword(@pal), .loword(@light)
@steps_end:
@first:
    .a8
    .i16
    AR_SEND ::fgt_ui_title_map_bin, 0, AR_VMAP, FGA_R1 * 64
    lda #(AR_VSKY2 >> 8)
    sta a:$2108                         ; BG2SC: the whole sky's map, waiting there
    lda #(1 | (1 << 3))
    sta a:$2105                         ; BGMODE 1
    lda #::title::ES_V_FGT_TXT_MAP_SC_BASE
    sta a:$2109
    lda #::title::ES_V_FGT_TXT_CHR_NBA
    sta a:$210C
    stz a:$2111
    stz a:$2111                         ; BG3HOFS 0
    stz a:$212D                         ; TS
    stz a:$2130                         ; CGWSEL: add COLDATA...
    lda #$3F
    sta a:$2131                         ; ...to everything
    lda #$0F
    sta a:$2125                         ; WOBJSEL and WOBJLOG as fgti_arm's
    lda #$01
    sta a:$212B
    lda #$17
    sta a:$212C                         ; TM
    jmp @light
@moon:
    .a8
    .i16
    AR_SEND ::fgt_evening_bin, ::FGEV_O_DISC, AL_MOON, 8 * 32
    AR_SEND ::fgt_evening_bin, (::FGEV_O_DISC + 8 * 32), (AL_MOON + 16 * 16), 8 * 32
    AR_SEND ::title::fgev_sky_map, 0, AR_VSKY, FGA_R2 * 64
    lda #::title::ES_V_FGT_PAN_MAP_SC_BASE
    sta a:$2108                         ; BG2SC: the same map, in its own place
    jmp @light
@stars:
    .a8
    .i16
    AR_SEND ::fgt_evening_bin, (::FGEV_O_STAR + ::FGEV_STAR_N0 * 32), (::title::ES_V_FGT_PAN_CHR + ::FGEV_STAR_AT1 * 16), (::FGEV_STARS - ::FGEV_STAR_N0) * 32
    jmp @light
@more:
    .a8
    .i16
    AR_SEND ::fgt_evening_bin, ::FGEV_O_STAR, ::title::ES_V_FGT_PAN_CHR, ::FGEV_STAR_N0 * 32
    jmp @light
@pal:
    .a8
    .i16
    lda #::title::ES_C_FGT_TI_PAL       ; the effects' palettes: the logo's
    sta a:$2121                         ; sprites had two of them
    ldx #0
:   lda f:::fgt_title_fx_pal_bin, x
    sta a:$2122
    inx
    cpx #(::title::ES_C_FGT_TI_PAL_WORDS * 2)
    bcc :-
    lda #2
    sta z:::title::EV_CLR
@light:
    .a8
    .i16
    ; ---- the flash's light, and the logo's colours cooling with it -------------
    rep #$20
    .a16
    lda a:US_ALIVE
    and #$00FF
    dec a
    tax
    sep #$20
    .a8
    lda f:ar_flash_bin, x
    sta a:$2132
    rep #$20
    .a16
    txa
    .assert FGA_HOT_N = 6, error, "arrival: a flash record is not 12 bytes"
    asl
    asl
    sta a:US_ALIVE + 2
    asl
    adc a:US_ALIVE + 2                  ; * 12 (C clear)
    tax
    sep #$20
    .a8
    lda #FGA_HOT_AT
    sta a:$2121
    ldy #(FGA_HOT_N * 2)
:   lda f:ar_flash_bin + FGA_FLASH, x
    sta a:$2122
    inx
    dey
    bne :-
    lda a:US_ALIVE
    inc a
    cmp #(FGA_FLASH + 1)
    bcc :+
    stz a:$2131                         ; over: no colour math on the title
    lda #0
:   .a8
    .i16
    sta a:US_ALIVE
    rtl
.assert US_ALIVE < $2000, error, "arrival: US_ALIVE is not in the low work RAM DB 0 reaches"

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
