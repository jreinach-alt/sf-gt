; =============================================================================
; tad_ready.inc — the title's sound bank, whole, before the first picture
; =============================================================================
; THE CONSOLE PLAYS THE CARTRIDGE'S SOUND THROUGH ITS OWN S-DSP, and that chip
; is muted (FLG bit 6) from power-on until the sound driver runs. TAD's loader
; also puts it back in reset and mute every time it starts, for as long as it
; loads: with the title's bank loaded a slice a frame, as the standard build
; does it, the first 1.5 s would be silent — and any load during the film would
; silence the film (an emulator plays the cartridge's sound regardless, so
; only the DSP's register shows it: tests/test_fgt_opening.py). So the bank is
; loaded here in one go, before the MSU-1 track starts, PAUSED: the driver
; runs, the DSP is off mute, and the song starts on the frame it is told to
; (UNPAUSE), with nothing left to load.
;
; CONTRACT tad_ready
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       A = the song
;   out:      the song loaded and paused; the driver running
;   clobbers: A, X, Y, N, Z, C
;   assumes:  main thread, after Tad_Init; blocks ~0.4 s (19 KB at ~0.32
;             scanline a byte)
;   tail:     rts
tad_ready:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "tad_ready"
    pha
    jsr Tad_SongsStartPaused
    pla
    jsr Tad_LoadSong
    ldx #FGT_BLOCK_SLICE
    jsr Tad_SetTransferSize
@load:
    .a8
    .i16
    jsl Tad_Process
    jsr Tad_IsSongLoaded
    bcc @load
    jmp Tad_SongsStartImmediately

; tad_up: wait until the driver RUNS — a loaded song is not a running driver.
; After the last byte the driver clears its echo buffer first (~15 frames for
; the title's song), with the DSP still muted. It answers commands only after
; that, so: a command that has been ACKNOWLEDGED is a DSP off mute. The API
; sends a command only when the one before is acknowledged and takes one into
; its queue only when the queue is empty, so once a third has been taken the
; first was acknowledged.
; CONTRACT tad_up
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      the driver has acknowledged a command; the song still paused
;   clobbers: A, X, Y, N, Z, C
;   assumes:  main thread, after tad_ready; blocks for what is left of ~0.25 s
;   tail:     rts
tad_up:
    .a8
    .i16
    SF_ASSERT_WIDTH 8, 16, "tad_up"
    ldy #3
@next:
    .a8
    .i16
    phy
@again:
    .a8
    .i16
    jsl Tad_Process
    lda #TadCommand::PAUSE              ; (it is paused: nothing changes)
    ldx #0
    ldy #0
    jsr Tad_QueueCommand
    bcc @again
    ply
    dey
    bne @next
    rts
