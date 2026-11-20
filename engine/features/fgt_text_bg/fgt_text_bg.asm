; =============================================================================
; fgt_text_bg.asm — SUPERFORGE GT: a scene's BG3 text layer, armed
; =============================================================================
; Scene-scoped (included inside each scene's .scope): the half of the text
; layer that names scene-scoped claims — the BG3 CHR and map regions and the
; BG3 registers. The shared surface and its VBlank upload are
; fgt_text's (global).

; --- fgtb_arm: font, cleared surface, palettes and BG3 registers ------------
; CONTRACT fgtb_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the font uploaded to this scene's BG3 CHR claim, the surface
;             cleared, and BG3SC / BG34NBA /
;             BG3 scroll written (scroll 0, -1: the PPU draws BG row
;             line + 1 + VOFS, so -1 puts map row 0 on line 0)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  forced blank and the NMI masked — the scene_mgr enter contract.
;             The scene still owns TM: it must put BG3 on the main screen
;   tail:     rts
fgtb_arm:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtb_arm"
    ldx #ES_V_FGT_TXT_MAP
    ldy #ES_V_FGT_TXT_CHR
    jsr ::fgtt_arm
    sep #$20
    .a8
    lda #ES_V_FGT_TXT_MAP_SC_BASE
    sta a:$2109                         ; BG3SC
    lda #ES_V_FGT_TXT_CHR_NBA
    sta a:$210C                         ; BG34NBA
    stz a:$2111
    stz a:$2111                         ; BG3HOFS = 0
    lda #255
    sta a:$2112
    lda #3
    sta a:$2112                         ; BG3VOFS = -1
    rep #$20
    .a16
    rts

; --- fgtb_vofs_nmi: the ending's credits roll (VBlank) -----------------------
; Only in a scene that asks for it (FGTB_ROLL, defined before the include:
; the menu's). While the ending rolls its credits (US_ENDARM's
; FGT_ENDARM_ROLL, engine/features/fgt_end) BG3VOFS is the roll's
; US_ENDVOFS, written here, in VBlank, so the text layer moves between
; frames and never inside one; otherwise nothing is written (fgtb_arm's -1
; stands). US_ENDARM is zeroed at power-on, so this reads nothing
; uninitialised on any frame of the menu.
.ifdef FGTB_ROLL
; CONTRACT fgtb_vofs_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      BG3VOFS written while the roll is on
;   clobbers: A, N, Z
;   assumes:  VBlank
;   tail:     rts
fgtb_vofs_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgtb_vofs_nmi"
    lda f:US_ENDARM_LONG
    and #::FGT_ENDARM_ROLL
    beq :+
    lda f:US_ENDVOFS_LONG
    sta a:$2112                         ; BG3VOFS, low byte
    lda f:US_ENDVOFS_LONG + 1
    sta a:$2112                         ; ...and high
:   .a8
    .i16
    rts
.endif
