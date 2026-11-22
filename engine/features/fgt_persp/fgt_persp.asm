; =============================================================================
; fgt_persp.asm — SUPERFORGE GT: per-scanline perspective, 512 headings
; =============================================================================
; Two INDIRECT HDMA channels stream ROM pose rows through M7A/B (the fgt_m7ab
; channel) and M7C/D (fgt_m7cd). The WRAM index tables (ES_FGT_PERSP_IDX: 2 x
; 16 B) shape the band:
;
;   [FGT_SEAM non-repeat, ptr]      one harmless unit at line 0, then the sky
;   [repeat 127, ptr]               floor rows 0..126
;   [repeat FGT_TAIL, ptr + 127*4]  floor rows 127..end
;   [0]
;
; A pose is FGT_POSE_STRIDE bytes and a window holds FGT_PER_WIN of them, so
; for pose p:  ptr = window base + (p mod FGT_PER_WIN) * stride,
;              bank = chunk 0's bank + p / FGT_PER_WIN.
; The M7C/M7D channel reads the row of pose p - FGT_POSES/4 (fgt_rom's header
; carries the identity). Camera origin is CPU shadow stores (ES_FGT_M7ORG,
; committed by the NMI hook).
.assert FGT_CAMERA_FORMAT = 1, error, "fgt_persp: fgt_camera.inc format changed"
.assert FGT_FLOOR_LINES * 4 = FGT_POSE_STRIDE, error, "fgt_persp: a pose is not FLOOR_LINES rows of four bytes"
.assert FGT_POSE_STRIDE = 512 && FGT_POSES = 512, error, "fgt_persp: the pointer shifts below assume 512 poses of 512 B (64 per window)"
.assert ES_R_FGT_POSES_CHUNKS * 64 = FGT_POSES, error, "fgt_persp: the pose blob does not hold FGT_POSES poses"

FGT_PER_WIN   = 64                      ; poses per 32 KB window
FGT_TAIL      = FGT_FLOOR_LINES - 127   ; rows left for the second span
FGT_QUARTER   = FGT_POSES / 4
FGT_POSE_WANT = ES_FGT_POSE + 0
FGT_POSE_HAVE = ES_FGT_POSE + 2

; --- the near entry of fgtp_arm: run once, at the race's enter, so
; the body is in the far code bank (FARCODE, vendor/rom/exhirom_6m.cfg),
; behind a jsl: the same registers and widths in and out, and the contract
; the body's.
; CONTRACT fgtp_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      both index tables built over a zeroed claim, both channels
;             staged in the scene_mgr shadow, and pose 0 selected
;   clobbers: A, X, N, Z, C, V
;   assumes:  forced blank (scene enter). The caller ORs the two enable bits
;             into the HDMAEN shadow
;   tail:     rts
fgtp_arm:
    .a16
    .i16
    jsl fgtp_arm_far
    rts

; thunks: the bank $80 routines the far bodies call, each behind a jsr (the
; routines' contracts: same registers, widths and flags in and out)
fgtp_set_pose_l:
    .a16
    .i16
    jsr fgtp_set_pose
    rtl

.pushseg
.segment "FARCODE"
; --- fgtp_arm: build index tables + channel shadow (scene enter) ------------
; CONTRACT fgtp_arm_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      both index tables built over a zeroed claim, both channels
;             staged in the scene_mgr shadow, and pose 0 selected
;   clobbers: A, X, N, Z, C, V
;   assumes:  forced blank (scene enter). The caller ORs the two enable bits
;             into the HDMAEN shadow
;   tail:     rtl (behind fgtp_arm, a jsl away)
fgtp_arm_far:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtp_arm"
    lda #0
    ldx #(ES_FGT_PERSP_IDX_SIZE - 2)
:   sta f:ES_FGT_PERSP_IDX_LONG, x
    dex
    dex
    bpl :-
    stz z:FGT_POSE_WANT
    stz z:FGT_POSE_HAVE
    sep #$20
    .a8
    lda #FGT_SEAM
    sta f:ES_FGT_PERSP_IDX_LONG+0       ; AB head: non-repeat skip of the sky
    sta f:ES_FGT_PERSP_IDX_LONG+16      ; CD head
    lda #255                            ; repeat flag | 127 lines
    sta f:ES_FGT_PERSP_IDX_LONG+3
    sta f:ES_FGT_PERSP_IDX_LONG+19
    lda #(128 | FGT_TAIL)               ; repeat flag | tail lines
    sta f:ES_FGT_PERSP_IDX_LONG+6
    sta f:ES_FGT_PERSP_IDX_LONG+22
    ; (terminators at +9 / +25 are the zero-fill above)
    ; ---- channel shadow: m7ab ---------------------------------------------
    ldx #(ES_H_FGT_M7AB_CH * 16)
    lda #ES_H_FGT_M7AB_DMAP
    sta f:ES_SM_HDMA_LONG+0, x
    lda #ES_H_FGT_M7AB_BBAD
    sta f:ES_SM_HDMA_LONG+1, x
    lda #ES_FGT_PERSP_IDX_BANK
    sta f:ES_SM_HDMA_LONG+4, x
    rep #$20
    .a16
    lda #ES_FGT_PERSP_IDX
    sta f:ES_SM_HDMA_LONG+2, x
    sep #$20
    .a8
    ; ---- channel shadow: m7cd ---------------------------------------------
    ldx #(ES_H_FGT_M7CD_CH * 16)
    lda #ES_H_FGT_M7CD_DMAP
    sta f:ES_SM_HDMA_LONG+0, x
    lda #ES_H_FGT_M7CD_BBAD
    sta f:ES_SM_HDMA_LONG+1, x
    lda #ES_FGT_PERSP_IDX_BANK
    sta f:ES_SM_HDMA_LONG+4, x
    rep #$20
    .a16
    lda #(ES_FGT_PERSP_IDX + 16)
    sta f:ES_SM_HDMA_LONG+2, x
    lda #0
    jsl fgtp_set_pose_l
    rtl
.popseg

; --- fgtp_set_pose: point both channels at pose A (0..FGT_POSES-1) ----------
; CONTRACT fgtp_set_pose
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       A = the pose, 0..FGT_POSES-1
;   out:      both channels pointed at that heading's rows
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  VBlank OR forced blank — it rewrites index-table pointers and
;             the two DASB banks only
;   tail:     rts
fgtp_set_pose:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "fgtp_set_pose"
    pha
    ldx #0                              ; the AB table
    ldy #(ES_H_FGT_M7AB_CH * 16)
    jsr fgtp_point
    pla
    sec
    sbc #FGT_QUARTER                    ; the C/D row is a quarter turn back
    and #(FGT_POSES - 1)
    ldx #16                             ; the CD table
    ldy #(ES_H_FGT_M7CD_CH * 16)
    ; fall through
; fgtp_point: A = pose, X = index-table offset (0 / 16), Y = channel * 16.
; In/out A16 I16. Clobbers A, X.
fgtp_point:
    .a16
    .i16
    pha
    and #(FGT_PER_WIN - 1)
    xba                                 ; * 256
    asl                                 ; * 512 = the pose's offset in a window
    clc
    adc #ES_R_FGT_POSES_T0_ADDR
    sta f:ES_FGT_PERSP_IDX_LONG+1, x    ; head (line 0's harmless unit)
    sta f:ES_FGT_PERSP_IDX_LONG+4, x    ; span A: rows 0..126
    clc
    adc #(127 * 4)
    sta f:ES_FGT_PERSP_IDX_LONG+7, x    ; span B: rows 127..
    pla
    .repeat 6
        lsr                             ; pose / 64 = the chunk
    .endrepeat
    clc
    adc #ES_R_FGT_POSES_T0_BANK
    tyx
    sep #$20
    .a8
    sta f:ES_SM_HDMA_LONG+7, x          ; DASB: the indirect data bank
    rep #$20
    .a16
    rts

; --- fgtp_nmi: commit the origin and any pending pose (VBlank) --------------
; CONTRACT fgtp_nmi
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       ES_FGT_M7ORG: +0 M7X, +2 M7Y, +4 HOFS, +6 VOFS; FGT_POSE_WANT
;   out:      all four origin registers written; the pose retargeted when
;             the wanted one differs from the applied one
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  VBlank, from the rail's sm_nmi_hook, in that hook's A8/I16
;             convention
;   tail:     rts
fgtp_nmi:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "fgtp_nmi"
    lda z:ES_FGT_M7ORG+0
    sta a:$211F
    lda z:ES_FGT_M7ORG+1
    sta a:$211F                         ; M7X (13-bit, low then high)
    lda z:ES_FGT_M7ORG+2
    sta a:$2120
    lda z:ES_FGT_M7ORG+3
    sta a:$2120                         ; M7Y
    lda z:ES_FGT_M7ORG+4
    sta a:$210D
    lda z:ES_FGT_M7ORG+5
    sta a:$210D                         ; M7HOFS
    lda z:ES_FGT_M7ORG+6
    sta a:$210E
    lda z:ES_FGT_M7ORG+7
    sta a:$210E                         ; M7VOFS
    rep #$20
    .a16
    lda z:FGT_POSE_WANT
    cmp z:FGT_POSE_HAVE
    beq @same
    sta z:FGT_POSE_HAVE
    jsr fgtp_set_pose
@same:
    .a16
    .i16
    sep #$20
    .a8
    rts
