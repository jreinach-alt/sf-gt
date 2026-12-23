; =============================================================================
; film_bank.inc — the MSU-1 driver in the opening's code bank (window 190)
; =============================================================================
; Included ONCE, in the scope of the scene that plays the film (the opening;
; the console proof): the driver's state is that scene's, because the race has
; no direct page to spare for it and nothing else in the game uses the chip.
; The driver (msu1.asm, msu1_av.asm) and the scanline timer (irq.asm) are used
; by the film player alone, so they live in its bank and are called by jsr
; there; bank $80 reaches them through the _l entries (jsl). DB stays 0: the
; MSU-1's ports answer at $2000-$2007 in bank $00.
.pushseg
.segment "BANK190"
.include "msu1.asm"
.include "msu1_av.asm"
.include "irq.asm"
msu1_init_l:
    .a16
    .i16
    jsr msu1_init
    rtl
msu1_cue_l:
    .a16
    .i16
    jsr msu1_cue
    rtl
msu1_stop_l:
    .a16
    .i16
    jsr msu1_stop
    rtl
.popseg
