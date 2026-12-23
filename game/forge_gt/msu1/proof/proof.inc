; =============================================================================
; proof.inc — the console proof's vocabulary
; =============================================================================
JOY_START  = 1 << 12

FGT_BLOCK_SLICE = 800           ; TAD's most (forge_gt.inc's name)
PF_TRACK   = 1                  ; <rom>-1.pcm

PF_WHY_NO_CHIP  = 1
PF_WHY_NO_FILM  = 2
PF_WHY_NO_TRACK = 3

; what the film scene is doing (US_STEP)
PF_S_SETTLE = 0                 ; ticks after the switch; then beat 0
PF_S_FILM   = 1                 ; the film
PF_S_HOLD   = 2                 ; its last picture held, then read back
PF_S_SPOT   = 3                 ; a spot check's few pictures running
PF_S_LEAVE  = 4
; TICK: ok — frames for the boot's auto-joypad and first NMIs to settle
PF_SETTLE  = 3
; TICK: ok — a hold in frames, cosmetic
PF_HOLD    = 20
PF_RUN     = 6                  ; pictures a spot check plays before it stops
; TICK: ok — display frames given to a spot check's seek before its first picture is due
PF_LEAD    = 16

; US_RPT, words, this showing
PF_R_FAILS  = 0                 ; short transfers (DAS not 0)
PF_R_SEQBAD = 2                 ; pictures out of order (the sequence word)
PF_R_LATEFL = 4                 ; late pictures
PF_R_RESYNC = 6                 ; re-seeks
PF_R_LATE   = 8                 ; overruns
PF_R_BAD    = 10                ; read-backs that did not match
PF_R_FLIPS  = 12                ; pictures shown (the film)
PF_R_READ   = 14                ; read-backs made
PF_R_WORDS  = 8
PF_R_FAULTS = 6                 ; ...the first six are the faults

LL_TXT_NUM   = 32               ; US_TXT past its 32 B of line: ln_dec's number
LL_TXT_SEEN  = 34               ;   ...and whether a digit is out yet
PF_COL       = 3

SCENE_FILM  = 0
SCENE_NOTES = 1
