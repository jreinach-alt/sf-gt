; =============================================================================
; scene_mgr.asm — frame heartbeat, NMI core, scene dispatch + transitions
; =============================================================================
; Global-feature runtime (symbols from engine_state_globals.inc):
;  ES_SM_CTL +0 cur scene id +1 next scene id +2 phase +3 spare
;  ES_SM_NMI +0 nmi_ready +1 INIDISP shadow (committed at VBlank)
;  ES_SM_FRAME u16 frame counter (WRAM)
;
; The including ROM provides (in bank 0):
;  sm_enter_tab / sm_tick_tab / sm_exit_tab:
;  .word per-scene routine addrs, indexed by scene id * 2 (manifest order)
;  sm_nmi_hook: VBlank work (DMAs, shadow commits). A8/I16, DB=0. May clobber
;  A/X/Y. Runs ONLY on frames the main loop armed (nmi_ready).
;
; Scene routine contracts (all jsr'd from A16/I16, DB=0, must return so):
;  enter: scene is under FORCED BLANK with NMI masked — upload VRAM/CGRAM,
;  init the scene's declared state (its .inc init contract), set PPU
;  regs. exit: tear down what enter armed (usually nothing — the next
;  enter re-declares everything it owns). tick: one game frame.
;
; Transition phase machine (ES_SM_CTL+2):
;  0 run · 1 fade-out (level -> 0) · 2 blank switch (exit/enter under forced
;  blank, NMI masked) · 3 fade-in (level -> 15) · 4 CUT switch — the SAME
;  phase-2 body, entered with no ramp and left with no ramp
;
; TWO TRANSITION STYLES, AND THE GAME DECLARES WHICH. A `[[edge]]` in game.toml
; carries `style = "fade" | "cut" | "mosaic"`; the allocator emits
; `ES_E_<SRC>_TO_<DST>_CUT` from it, and the SM_SWITCH macro below picks the
; entry point with a `.if` on that symbol at ASSEMBLY time — so an edge's
; declared style is the path its ROM takes, and there is no runtime dispatch to
; get wrong. `SF_SM_CUT` is emitted only where some edge declares "cut", and
; every line the cut adds sits inside `.if SF_SM_CUT`, so a composition of fade
; edges alone assembles byte-for-byte what it did before the cut existed. That
; opt-in shape is the irq `$FFEE` vector's (vendor/rom/header.inc's `.ifndef
; SF_IRQ_VECTOR`), taken for the same reason: a file that lands in every ROM
; grows a capability without moving one byte of the ROMs that do not ask.
;
; THE CUT PATH SHARES PHASE 2'S BODY rather than duplicating it — the
; dispatcher sends both to `@switch` and only the TAIL asks which phase
; arrived. One copy of the mask/exit/clear/enter/restore sequence means "cut"
; cannot drift from "fade" in anything but the ramp, and the alternative (a
; macro expanded twice) was measured and rejected: it is byte-identical but it
; makes width-check read the macro DEFINITION's closing A8 as a fall-through
; into the next label, and moving the definition to a `.inc` to escape that
; would take the NMITIMEN writes out of `no_literals`'s scene_writes
; validation, which scans `.asm` under the feature dir.
; =============================================================================

; --- SM_SWITCH "SRC", "DST": request the transition the EDGE declares -------
; In/out: A8/I16 — the same contract `sm_request` has, because that is what it
; expands to on a fade edge. Loads the destination scene id and calls the entry
; point the declared style names, both from allocator-emitted symbols, both
; resolved at ASSEMBLY time:
;
;  ES_E_<SRC>_TO_<DST>_DST the manifest-order scene id (what sm_request
;  takes) — so a call site does not keep a second
;  copy of the manifest's ordering beside the edge
;  name, where the two can drift in silence.
;  ES_E_<SRC>_TO_<DST>_CUT PRESENT iff `style = "cut"`, absent otherwise.
;
; PRESENCE, not value, and that is forced rather than stylistic: this macro
; expands inside a scene's `.scope`, where ca65 defers an unqualified global
; symbol to end-of-assembly instead of resolving it — so `.if <symbol>` there
; fails with "Constant expression expected" (measured) while `.defined` answers
; immediately. It is the `.ifndef SF_IRQ_VECTOR` idiom, per edge.
;
; A transition the game.toml does not declare has no symbols and stops the
; build naming the edge; an edge declared "fade" expands to exactly `lda #<id>`
; + `jsr sm_request`, which is what every existing call site already assembles
; to. Scene ids are the game.toml ones UPPERCASED (ca65 identifiers are
; case-sensitive, so a lowercase argument simply does not
; resolve and the `.error` fires).
;
; Defined here, at the top, deliberately: a macro DEFINITION is stored tokens,
; never executed where it is written, but `make width-check` is a single-file
; TEXTUAL model and reads the body's last instruction as a fall-through into
; whatever label follows. Above the first label there is no label to fall into.
.macro SM_SWITCH sm_src, sm_dst
    .if .not .defined(.ident(.sprintf("ES_E_%s_TO_%s_DST", sm_src, sm_dst)))
        .error .sprintf("SM_SWITCH: game.toml declares no [[edge]] %s -> %s", sm_src, sm_dst)
    .elseif .defined(.ident(.sprintf("ES_E_%s_TO_%s_CUT", sm_src, sm_dst)))
        lda #.ident(.sprintf("ES_E_%s_TO_%s_DST", sm_src, sm_dst))
        jsr ::sm_request_cut        ; `::` — expanded inside a scene's .scope
    .else
        lda #.ident(.sprintf("ES_E_%s_TO_%s_DST", sm_src, sm_dst))
        jsr ::sm_request
    .endif
.endmacro

.ifndef SF_SM_DARK
; No feature of this game asks for a forced blank in the middle of a scene.
; A game that does sets SF_SM_DARK = 1 before this file (and has a FARCODE
; segment): see sm_dark_on_far at the end of this file.
SF_SM_DARK = 0
.endif

; --- SM_INIDISP_SHADOW: the brightness this feature commits, as an ADDRESS ---
; The one scene_mgr value that a per-scanline gate may read (sm_display's
; `gates = ["INIDISP"]`, docs/105): a forced-blank letterbox's indirect HDMA
; table points its picture band HERE, so every shown line carries the fade's
; live level and only the bands are forced blank. Bank $00 (DP = $0000
; template-wide, init.inc), so an indirect HDMA's DASB of $00 reaches it.
; An equate only — no byte of any ROM moves.
SM_INIDISP_SHADOW = ES_SM_NMI + 1
; ...and, for a gate that writes two bytes a transfer ($21FF, then INIDISP —
; the S-CPU-A erratum workaround, docs/105 §3), a PAIR of bytes BOTH equal to
; the committed value: the workaround asks for equal bytes because the PPU's
; early read of an INIDISP write latches the bus's previous byte (the $21FF
; one) for about a dot. The allocator places ES_SM_GATE_PAIR (2 B of DP,
; bank $00) only when a composition gates INIDISP; sm_nmi_core writes it
; [v, v] in the same breath as the commit to $2100, so the gate's picture
; lines carry exactly what this feature committed and it stays the one
; writer of brightness. Without a gate: neither equate nor write exists.
.ifdef ES_SM_GATE_PAIR
SM_INIDISP_PAIR = ES_SM_GATE_PAIR
.endif

.ifndef SF_SM_CUT
; No edge in this composition declares "cut" — the cut path is not assembled.
; The allocator emits `SF_SM_CUT = 1` into engine_state_globals.inc (included
; before this file in every main.asm) when one does.
SF_SM_CUT = 0
.endif

; --- sm_hdma_shadow_clear: unprogram every channel, shadow AND registers ----
; sm_nmi_core re-arms, every armed frame, the configuration of each channel
; that carries an active claim in some scene, from this block to $4300 (see
; the rule there). Two ways a slot ends up unprogrammed, and both are hostile:
;
;  * At power-on it holds random DRAM garbage (CLAUDE.md rule 5 — RAM is not
;  zero at boot on real hardware). An arbitrary DMAP/BBAD/A1T is HDMA
;  pointed at an arbitrary PPU port from an arbitrary address.
;  * After a scene it holds the PREVIOUS scene's live HDMA configuration. Any
;  later scene that arms a channel number the old scene used inherits that
;  scene's registers for it.
;
; WITH AN INIDISP GATE COMPOSED (ES_SM_GATED_SCENE) the REGISTERS are cleared
; too, all eight channels, bytes 0-15: that scene's per-frame re-arm does not
; copy the whole block (it never touches a channel no active claim uses, and
; never A2A/NLTR), so this is the one place
; a channel nothing claims is put back to zero — at power-on ($FF on the
; emulator, anything on hardware) and after a scene whose GP-DMAs programmed
; it. Writing working state here is safe: HDMAEN is 0 on both call sites
; (boot, and the forced-blank switch after `stz $420C`), and line 0's init
; reloads A2A/NLTR before any channel runs again. The register file then
; agrees with the declarations, which tests/test_decl_impl_channels.py reads.
;
; Either way the only thing standing between the stale slot and the PPU is one
; HDMAEN bit. Clearing the block at boot AND at every transition makes a stray
; arm inert instead of catastrophic. It is defence in depth, not the detector:
; tests/test_decl_impl_channels.py asserts the enablement invariant directly.
;
; Cost: 64 iterations of a straight-line 16-bit store loop, once per scene
; change, inside the forced-blank switch with NMI masked. MEASURED on the
; emulator over ALL 64 stores, not extrapolated — 6,334 mc for the block =
; 1.80% of one NTSC frame. Per-iteration is modally 98.0 mc (59 of 63 gaps),
; plus four gaps of exactly 138 mc: 138-98 = 40 = the DRAM-refresh stall, once
; per scanline, and the loop spans 4.64 scanlines. This is why an earlier
; 7-iteration window read 6,272 mc / 1.755% — a window shorter than a scanline
; cannot see the refresh term. Deliberately NOT converted to "CPU cycles": the
; loop runs at 8 mc/fetch from bank $00, not the 6 mc FastROM rate, which is
; also why per-iteration is 98 and not the 78 a datasheet count predicts. The
; frame it lands on is a forced-blank switch frame with no other work, and
; `make measure` confirms the steady-state per-frame pins are untouched. See
; tests/test_scene_mgr_shadow.py::test_measured_cost_of_the_transition_clear.
; (With an INIDISP gate composed the loop clears the registers too: ~146 mc an
; iteration, ~9,300 mc for the block, 2.6% of a frame.)
; WIDTH-RISK: entry AND exit A16/I16, DB=0 (the block lives in $7E and is
; reached long). Clobbers A and X.
.ifdef ES_SM_GATED_SCENE
SM_DMA_FILE = $4300 + ES_H_SM_REARM_CH * 16  ; the channel register file
.endif
sm_hdma_shadow_clear:
    .a16
    .i16
    .assert ES_SM_HDMA_SIZE = 128, error, "the clear covers all 8 channels"
    lda #0
    ldx #(ES_SM_HDMA_SIZE - 2)
:   sta f:ES_SM_HDMA_LONG, x
.ifdef ES_SM_GATED_SCENE
    sta a:SM_DMA_FILE, x        ; and the registers themselves (DB=0)
    ; CHANNEL-LINT: ok — zero UNPROGRAMS every channel (no claim's encoding: HDMAEN is 0 here)
.endif
    dex
    dex
    bpl :-
    rts

; --- sm_init: boot-time init contract (zero exactly the declared claims) ----
; CONTRACT sm_init
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      exactly the declared claims zeroed — the scene id, the
;             phase, the frame counter and the NMI shadow block (and the
;             INIDISP gate's pair, when the allocator placed one). Nothing
;             wider: a zero-fill past the claim would hide a missing
;             establishment rather than expose it
;   clobbers: A, N, Z
;   assumes:  ONCE, from MAIN's boot block, before the first sm_frame_sync
;   tail:     rts
sm_init:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "sm_init"
    stz z:ES_SM_CTL
    stz z:ES_SM_CTL+2
    stz z:ES_SM_NMI
.ifdef ES_SM_GATE_PAIR
    stz a:ES_SM_GATE_PAIR       ; the gate's pair = the shadow just zeroed
.endif
    sep #$20
    .a8
    stz z:ES_SM_NMI+2           ; HDMAEN shadow (claim is 3 B)
    rep #$20
    .a16
    lda #0
    sta f:ES_SM_FRAME_LONG
    jsr sm_hdma_shadow_clear    ; channel-reg shadow (init contract)
    rts

; --- sm_request: ask for a scene switch (fade-out begins next tick) ---------
; CONTRACT sm_request
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       A = the target scene id
;   out:      the request latched; the fade-out begins on the next tick.
;             Asking for the scene already running is a no-op
;   clobbers: A, N, Z, C
;   assumes:  A8 is the caller's, and the id is a byte — an A16 arrival
;             would compare and store two
;   tail:     rts
sm_request:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "sm_request"
    sta z:ES_SM_CTL+1           ; next
    cmp z:ES_SM_CTL             ; already there?
    beq :+
    lda #1
    sta z:ES_SM_CTL+2           ; phase = fade-out
    jsr fade_start_out
:   rts

; --- sm_request_cut: ask for a CUT switch (no ramp, either direction) -------
; In: A8 = target scene id. A8/I16 in and out. ASSEMBLED ONLY where an edge
; declares `style = "cut"`, and reached only through SM_SWITCH — which picks it
; from the allocator's emitted per-edge symbol, so the declaration and the path
; cannot disagree.
;
; The fade path's phase 1 exists to WAIT for the ramp to reach black and only
; then arm the forced blank (@fading_out below). With no ramp there is nothing
; to wait for, so this does that tail directly and skips phase 1 entirely. The
; switch still runs one `sm_frame_sync` later, and that is not a frame this
; could shave: the NMI has to have COMMITTED $80 to $2100 before exit/enter
; touch VRAM, which is the same requirement the fade path meets by the same
; means.
.if SF_SM_CUT
sm_request_cut:
    .a8
    .i16
    sta z:ES_SM_CTL+1           ; next
    cmp z:ES_SM_CTL             ; already there?
    beq :+
    ; Cancel any ramp still in flight, or fade_tick — which runs AFTER sm_tick
    ; in every main loop — overwrites the forced blank below on this very
    ; frame, and the switch's VRAM uploads happen with the screen live. Not
    ; reachable on meteor_event (its trigger is ~120 frames of walking past the
    ; boot fade-in), and reachable in general: a scene tick runs in phase 0,
    ; and phase 0 is where the BOOT scene's own fade-in is still ramping. The
    ; mirror of @cut_done's cancel, on the way in.
    stz z:ES_FADE_CTL+1         ; dir = idle
.ifdef ES_SM_GATED_SCENE
    ; (GT's opening) no blank armed a frame ahead: @switch asserts it itself,
    ; in the VBlank its tick starts in, so the last picture stays up one frame
    ; more and the cut is one black frame shorter
.else
    lda #$80
    sta z:ES_SM_NMI+1           ; INIDISP shadow = forced blank (NMI commits)
.endif
    lda #4
    sta z:ES_SM_CTL+2           ; phase = CUT switch (after one more VBlank)
:   rts
.endif

; --- sm_tick: run one frame of the phase machine ----------------------------
; CONTRACT sm_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      one frame of the phase machine run: the scene's own tick, or
;             the transition step that is displacing it
;   clobbers: A, X, N, Z, C, and whatever the scene tick and transition
;             steps it dispatches to clobber
;   assumes:  ONCE per frame from the main loop, outside VBlank. It calls
;             into scene code, so it is not an ISR-safe routine
;   tail:     rts
sm_tick:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "sm_tick"
    sep #$20
    .a8
    lda z:ES_SM_CTL+2           ; phase
    bne @transition
    ; ---- phase 0: run the current scene -----------------------------------
    lda z:ES_SM_CTL             ; cur
    rep #$20
    .a16
    and #$00FF
    asl
    tax
    jsr (sm_tick_tab, x)
    rts

@transition:
    .a8
    cmp #1
    beq @fading_out
    cmp #2
    beq @switch
.if SF_SM_CUT
    cmp #4
    beq @switch                 ; phase 4: the SAME body; the tail differs
.endif
    ; ---- phase 3: fading in ----------------------------------------------
    lda z:ES_FADE_CTL+1         ; dir still running?
    bne @tr_done
    stz z:ES_SM_CTL+2           ; phase = 0 (run)
@tr_done:
    .a8                         ; every entry path is A8
    rep #$20
    .a16
    rts
@fading_out:
    .a8                         ; reached only via A8 beq (textual pred is A16!)
    ; ---- phase 1: wait for the ramp to hit black --------------------------
    lda z:ES_FADE_CTL+1         ; dir: 0 once the ramp finished
    bne @tr_done
    lda #$80
    sta z:ES_SM_NMI+1           ; INIDISP shadow = forced blank (NMI commits)
    lda #2
    sta z:ES_SM_CTL+2           ; phase = switch (runs after one more VBlank)
    bra @tr_done

@switch:
    .a8                         ; reached only via A8 beq
    ; ---- phase 2 (and phase 4, the cut): forced blank is on screen; swap
    ;  scenes safely. ONE body, two styles — only the tail differs ------
    ; Long uploads under NMI corrupt VRAM (VMADD clobber) — mask NMI first.
.ifdef ES_SM_GATED_SCENE
    lda #$80
    sta a:$2100                 ; INIDISP: forced blank, NOW (a cut's; a fade's
                                ;   NMI has committed the same already)
.endif
    stz a:$4200                 ; NMITIMEN: mask NMI + auto-joypad
    stz a:$420C                 ; HDMAEN off NOW (HDMA runs in forced blank)
    stz z:ES_SM_NMI+2           ; and the shadow (scenes re-arm in enter)
    lda a:$4210                 ; RDNMI: ack any pending edge
    rep #$20
    .a16
    lda z:ES_SM_CTL             ; cur (low byte)
    and #$00FF
    asl
    tax
    jsr (sm_exit_tab, x)
    ; The incoming scene must find an UNPROGRAMMED channel register file, not
    ; the outgoing scene's. Placed AFTER exit so it holds regardless of what a
    ; teardown routine touches, and BEFORE enter so the scene's own arm code is
    ; the only thing in the shadow. See sm_hdma_shadow_clear.
    jsr sm_hdma_shadow_clear
    sep #$20
    .a8
    lda z:ES_SM_CTL+1           ; cur = next
    sta z:ES_SM_CTL
    rep #$20
    .a16
    and #$00FF
    asl
    tax
    jsr (sm_enter_tab, x)
    sep #$20
    .a8
    lda #$81
    sta a:$4200                 ; NMI + auto-joypad back on
.if SF_SM_CUT
    ; Which phase asked for this switch? Nothing in the body writes the phase
    ; byte, so it still reads what the requesting routine put there. Still A8
    ; on both sides of this block, so the fade tail below is unaffected.
    lda z:ES_SM_CTL+2
    cmp #4
    beq @cut_done
.endif
    lda #3
    sta z:ES_SM_CTL+2           ; phase = fade-in
    jsr fade_start_in
    rep #$20
    .a16
    rts

.if SF_SM_CUT
@cut_done:
    .a8                         ; reached only via A8 beq
    ; ---- full brightness NOW, not through fade's ramp ---------------------
    ; The scene `enter` this switch just ran may have armed one: EVERY scene
    ; enter in this tree calls fade_start_in, because that is also how the BOOT
    ; scene lifts init.inc's forced blank when MAIN calls enter outside the
    ; phase machine. So a cut that only wrote the INIDISP shadow would be
    ; overwritten by fade_tick on this very frame. One 16-bit store cancels the
    ; ramp and re-seats the level: ES_FADE_CTL is +0 level, +1 dir, so #15 is
    ; "level = full, dir = idle". Re-seating matters beyond this frame — a
    ; later FADE edge on the same rail would otherwise ramp out from a stale
    ; level and skip most of its own ramp.
    rep #$20
    .a16
    lda #15
    sta z:ES_FADE_CTL           ; level = 15, dir = 0 (idle) — one store
    sep #$20
    .a8
    sta z:ES_SM_NMI+1           ; INIDISP shadow = full brightness (NMI commits)
    stz z:ES_SM_CTL+2           ; phase = 0 (run): the switch frame is the last
    rep #$20
    .a16
    rts
.endif

; --- sm_frame_sync: arm the NMI and block until it consumed the frame -------
; CONTRACT sm_frame_sync
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the NMI armed and the frame consumed: it returns after the
;             NMI has committed INIDISP and run sm_nmi_hook exactly once
;   clobbers: A, N, Z
;   assumes:  the NMI vector points at this feature's handler and
;             interrupts are enabled. It BLOCKS on `wai`, so it is the
;             loop's one waiting point and the tick's unit of time
;   tail:     rts
sm_frame_sync:
    .a16
    .i16
    SF_ASSERT_WIDTH 16, 16, "sm_frame_sync"
    sep #$20
    .a8
    lda #1
    sta z:ES_SM_NMI             ; nmi_ready
:   wai
    lda z:ES_SM_NMI
    bne :-                      ; cleared by the NMI when consumed
    rep #$20
    .a16
    rts


; the re-arm span's first channel (the allocator's: always channel 0) and its
; place in the register file and in the shadow
.ifdef ES_SM_GATED_SCENE
SM_REARM_REGS = $4300 + ES_H_SM_REARM_CH * 16
SM_REARM_OFS  = ES_H_SM_REARM_CH * 16
.endif

; --- sm_nmi_core: the NMI handler body (game ROM: NMI: jmp sm_nmi_core) -----
; WIDTH-RISK: interrupt entry — full push, explicit widths, full restore.
sm_nmi_core:
    rep #$30
    .a16
    .i16
    pha
    phx
    phy
    phb
    phd
    sep #$20
    .a8
    lda #$00
    pha
    plb                         ; DB = 0 for I/O
    lda z:ES_SM_NMI             ; armed this frame?
.ifdef ES_SM_GATED_SCENE
    bne :+                      ; the unrolled re-arm is out of beq's reach
    jmp @skip
:   .a8
.else
    beq @skip
.endif
    lda z:ES_SM_NMI+1
    sta a:$2100                 ; commit INIDISP shadow (fade / forced blank)
.ifdef ES_SM_GATE_PAIR
    sta a:ES_SM_GATE_PAIR       ; the INIDISP gate's picture pair, [v, v]:
    sta a:ES_SM_GATE_PAIR+1     ;   the committed value, twice (docs/105 §3)
.endif
    jsr sm_nmi_hook             ; game VBlank work (A8/I16, DB=0)
    .a8
    ; ---- the per-frame HDMA re-arm: the shadow -> $4300 ------------------
    ; (a GP-DMA above may have time-shared a channel's regs; HDMA re-inits from
    ; these at line 0.) Two paths:
    ;
    ;   every scene without an INIDISP gate: the whole 128-B block, by MVN.
    ;   The only path of a composition without a gate.
    ;
    ;   the scene that holds a gate (ES_SM_GATED_SCENE: blank_bands, docs/105
    ;   §4): the MVN's ~4.5 lines would run past line 0 and hold the top
    ;   band's IRQ off, so only that scene's own HDMA channels
    ;   (ES_SM_REARM_MASK) are written, unrolled: their CONFIGURATION (DMAP,
    ;   BBAD, A1T, A1B: bytes 0-4, and DASB: 7), DAS too unless the channel is
    ;   indirect (ES_SM_REARM_DAS_MASK: there DAS is HDMA's live data
    ;   address), and never A2A / NLTR (8-10), the channel's working state,
    ;   which line 0's init loads. Never a store that touches byte 8.
    ;
    ; (On the lineage msu1_fmv2 comes from, the second path is every scene's
    ; and the MVN is gone. Here it is the gated scene's alone, so the other
    ; scenes' NMI costs what it did in the build without the film.)
.ifdef ES_SM_GATED_SCENE
    lda z:ES_SM_CTL             ; the running scene
    cmp #ES_SM_GATED_SCENE
    bne @whole_block
    .assert ES_SM_HDMA_REARM_BYTES >= 0 && ES_SM_HDMA_REARM_BYTES <= ES_SM_HDMA_SIZE && (ES_SM_HDMA_REARM_BYTES .mod 16) = 0, error, "re-arm span outside the HDMA shadow"
    .assert ES_H_SM_REARM_CH = 0, error, "re-arm span must start at channel 0"
.if ES_SM_HDMA_REARM_BYTES > 0
    rep #$20
    .a16
    .assert (ES_SM_REARM_DAS_MASK & ~ES_SM_REARM_MASK) = 0, error, "a DAS re-arm on a channel that is not re-armed"
    .repeat ES_SM_HDMA_REARM_BYTES / 16, SMC
    .if ((ES_SM_REARM_MASK >> SMC) & 1) = 0
        ; (channel SMC: GP-DMA only in every scene — not re-armed)
    .elseif (ES_SM_REARM_DAS_MASK >> SMC) & 1
        .repeat 4, SMW
            lda f:ES_SM_HDMA_LONG + SM_REARM_OFS + SMC * 16 + SMW * 2
            sta a:SM_REARM_REGS + SMC * 16 + SMW * 2
        .endrepeat
    .else
        .repeat 3, SMW
            lda f:ES_SM_HDMA_LONG + SM_REARM_OFS + SMC * 16 + SMW * 2 - SMW / 2
            sta a:SM_REARM_REGS + SMC * 16 + SMW * 2 - SMW / 2
        .endrepeat
    .endif
    .endrepeat
    sep #$20
    .a8
    .repeat ES_SM_HDMA_REARM_BYTES / 16, SMC
    .if ((ES_SM_REARM_MASK >> SMC) & 1) && (((ES_SM_REARM_DAS_MASK >> SMC) & 1) = 0)
        lda f:ES_SM_HDMA_LONG + SM_REARM_OFS + SMC * 16 + 7
        sta a:SM_REARM_REGS + SMC * 16 + 7
    .endif
    .endrepeat
.endif
    ; (a span of 0: no scene has an HDMA channel — nothing to re-arm)
    ; <<< sm_rearm_span
    bra @rearmed
@whole_block:
    .a8
.endif
    rep #$30
    .a16
    .i16
    phb
    ldx #ES_SM_HDMA
    ldy #$4300
    lda #(ES_SM_HDMA_SIZE - 1)
    .byte $54, $00, $7E         ; MVN dst=$00, src=$7E (ca65 arg order quirk)
    plb
    sep #$20
    .a8
.ifdef ES_SM_GATED_SCENE
@rearmed:
    .a8
.endif
    lda z:ES_SM_NMI+2
    sta a:$420C                 ; HDMAEN from shadow
    stz z:ES_SM_NMI             ; frame consumed
.ifdef ES_SM_GATED_SCENE
    .assert ES_SM_PREARM_MASK = 0, error, "scene_mgr: a pre-armed GP-DMA in the gated scene needs the unarmed re-arm (not ported)"
.endif
@skip:
    .a8
    rep #$20
    .a16
    lda f:ES_SM_FRAME_LONG
    inc a
    sta f:ES_SM_FRAME_LONG
    sep #$20
    .a8
    lda a:$4210                 ; RDNMI: acknowledge
    rep #$30
    .a16
    .i16
    pld
    plb
    ply
    plx
    pla
    rti

.if SF_SM_DARK
; =============================================================================
; sm_dark_on_far / sm_dark_off_far — a forced blank in the middle of a scene
; =============================================================================
; A scene that must rewrite a large part of VRAM between two of its own
; frames (SUPERFORGE GT: the floor's window after a far rescue,
; engine/features/fgt_floor/fgt_water.asm) needs what the scene switch has:
; the NMI masked (its handlers set VMADD and would walk over a long upload),
; HDMA off (it runs in forced blank, and a channel starting as a
; general-purpose DMA ends is the S-CPU's oldest fault), and the screen
; blanked NOW. The brightness and the NMI's enable are this feature's to
; write (feature.toml sm_display), so the two halves live here. The caller
; fades the picture down itself first (ES_SM_NMI + 1 is the shadow the NMI
; commits) and up again after; this leaves the shadow at forced blank.
; Far code: only a game that sets SF_SM_DARK assembles it, at no ROM0 cost.
.pushseg
.segment "FARCODE"
; WIDTH-RISK (both halves): entry A16 I16; php / sep #$20 / plp — the
; caller's widths come back with P, and only A's low byte is used
;
; CONTRACT sm_dark_on_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       —
;   out:      NMITIMEN 0, HDMAEN 0 (its shadow untouched: the next NMI
;             re-arms the scene's channels), the pending NMI edge
;             acknowledged, INIDISP and its shadow $80
;   clobbers: A's low byte
;   assumes:  the caller will call sm_dark_off_far before its frame ends
;   tail:     rtl
sm_dark_on_far:
    .a16
    .i16
    php
    sep #$20
    .a8
    stz a:$4200                 ; NMITIMEN: mask NMI + auto-joypad
    stz a:$420C                 ; HDMAEN off NOW
    lda a:$4210                 ; RDNMI: ack any pending edge
    lda #$80
    sta a:$2100                 ; INIDISP: forced blank, on the screen now
    sta z:ES_SM_NMI+1           ; ...and in the shadow the NMI commits
    plp
    .a16
    rtl

; CONTRACT sm_dark_off_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       —
;   out:      NMITIMEN $81 (NMI + auto-joypad), as the scene switch leaves it
;   clobbers: A's low byte
;   assumes:  sm_dark_on_far came before; the shadow still says forced blank
;             (the caller raises it frame by frame)
;   tail:     rtl
sm_dark_off_far:
    .a16
    .i16
    php
    sep #$20
    .a8
    lda #$81
    sta a:$4200                 ; NMI + auto-joypad back on
    plp
    .a16
    rtl
.popseg
.endif
