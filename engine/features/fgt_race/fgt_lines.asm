; =============================================================================
; fgt_lines.asm — SUPERFORGE GT: rivals that FOLLOW baked lines
; =============================================================================
; Included in the race scope after fgt_race.asm. On every circuit a rival does
; not steer, pedal and slide through the physics (fgtr_grip, fgtr_speed,
; fgtr_step, and the waypoint search fgtr_track): it FOLLOWS one of the
; circuit's lines (tools/fgt/lines_bake.py) at that line's own speed profile,
; scaled by its car and driver (CAR_AISPD, CAR_AITOP) as the old steering AI
; scaled the centre line's. Its state is a station (L / S texels of centre
; line, about 16) and a fraction of one, the line it is on, and how far off
; that line it is (CAR_LAT). Only the player's car steers (fgtr_ai drives it
; home after the flag).
;
; THE COST is the point of it: per tick a follower on its line does two byte
; multiplies (its point between two stations) and a few adds; once a station
; (every two to four ticks) two more and some table reads; its pace, the
; catch-up and its waypoint are worked out then, not every tick. Off its line
; (a rejoin, a pass) six byte multiplies more. Measured: docs/fgt/design.md
; §5 and docs/audit/forge_gt-lines-impl.md.
;
; THE DATA (fgt_lines.inc says where each circuit's section is):
;   fgt_lines_st_lo_bin per station (a 64 KB bank, two claims): H, a chord's heading (256ths of a turn);
;                      the three lines' offsets D (quarter texels); per
;                      waypoint the station it is reached at (WS); a
;                      checkpoint every FGT_LN_BLOCK stations (the centre's
;                      true point, 12.4); the two lanes (constant offsets);
;                      the maneuver curves
;   fgt_lines_cell_bin per cell of two stations: each line's and lane's speed
;                      code (V), each PAIR of lines' passing window (P)
; THE CENTRE at station i is the checkpoint of i's block plus 16 texels along
; each chord's heading after it: the 8.8 forward unit (fgt_sin) is the 12.4
; step of 16 texels, so it costs two table reads and two adds a station.
;
; UNITS. Positions here are 12.4 texels (a world of 4096 texels is exactly
; 16 bits, so the torus wraps by itself); the right of travel is 8.8;
; offsets are 8.8 texels (CAR_LAT) or quarter texels (the baked lines, a
; maneuver's size).
LN_CAR = US_LS + 0                      ; the follower being worked on (car * 2)
LN_L   = US_LS + 2                      ; its line
LN_U0X = US_LS + 4                      ; locals of the pass rule
LN_U0Y = US_LS + 6
LN_U1X = US_LS + 8
LN_U1Y = US_LS + 10
LN_T0  = US_LS + 12                     ; locals
LN_T1  = US_LS + 14
LN_CX0 = US_LS + 16                     ; a point being worked out (12.4)
LN_CY0 = US_LS + 18
LN_CX1 = US_LS + 20
LN_CY1 = US_LS + 22
LN_H0  = US_LS + 24                     ; tangents (fgt_sin byte offsets)
LN_H1  = US_LS + 26
LN_D0  = US_LS + 28                     ; the line's offset there (quarter texels)
LN_D1  = US_LS + 30
.assert US_LS_SIZE = 32, error, "fgt_lines: state.toml's ls is not sixteen words"
.assert US_LS + US_LS_SIZE <= (1 << 13), error, "fgt_lines: US_LS left the low-RAM mirror"
.assert US_LNB + US_LNB_SIZE <= (1 << 13), error, "fgt_lines: US_LNB left the low-RAM mirror"
.assert US_PASSN < (1 << 13), error, "fgt_lines: US_PASSN left the low-RAM mirror"
.assert US_RLAST < (1 << 13), error, "fgt_lines: US_RLAST left the low-RAM mirror"
.assert US_RNEXT + US_RNEXT_SIZE <= (1 << 13), error, "fgt_lines: US_RNEXT left the low-RAM mirror"
.assert US_RCLR + US_RCLR_SIZE <= (1 << 13), error, "fgt_lines: US_RCLR left the low-RAM mirror"
.assert US_RNEXT_SIZE = FGT_CAR_STRIDE, error, "fgt_lines: US_RNEXT is a word a car"
.assert US_RCLR_SIZE = 10, error, "fgt_lines: US_RCLR is a count and four words"
.assert US_RLQ + US_RLQ_SIZE <= (1 << 13) && US_RLD + US_RLD_SIZE <= (1 << 13), error, "fgt_lines: US_RLQ / US_RLD left the low-RAM mirror"
.assert US_RLQ_SIZE = 2 * FGT_LN_NLL && US_RLD_SIZE = 2 * FGT_LN_NLL, error, "fgt_lines: US_RLQ / US_RLD are a word a line"
.assert US_RCC < (1 << 13) && US_RCE + US_RCE_SIZE <= (1 << 13) && US_RCN + US_RCN_SIZE <= (1 << 13), error, "fgt_lines: US_RCC / US_RCE / US_RCN left the low-RAM mirror"
.assert US_RCE_SIZE = 4 * FGT_LN_NLL && US_RCN_SIZE = 4 * FGT_LN_NLL, error, "fgt_lines: US_RCE / US_RCN hold two ways a line"
; US_LNB: this circuit's sections, copied from fgtl_trk at race setup
LB_H   = US_LNB + 0                     ; H (fgt_lines_st_lo_bin)
LB_D   = US_LNB + 2                     ; D, five words: the lines, then the lanes
LB_V   = US_LNB + 12                    ; V, five words (fgt_lines_cell_bin)
LB_P   = US_LNB + 22                    ; P, three words: pairs 0/1, 0/2, 1/2
LB_WS  = US_LNB + 28                    ; waypoint -> station
LB_C   = US_LNB + 30                    ; the checkpoints
LB_S   = US_LNB + 32                    ; stations a lap
LB_BS  = US_LNB + 34                    ; (int9) the Y split: its first station,
LB_BN  = US_LNB + 36                    ; ...how many (0: no split),
LB_BT  = US_LNB + 38                    ; ...its B table (a word a station),
LB_BSIDE = US_LNB + 40                  ; ...each line's branch (bit k: line k right)
LB_DF  = US_LNB + 42                    ; (int9) the dirt cells: from ...
LB_DT  = US_LNB + 44                    ; ...to (exclusive; DF = DT: none)
LB_DF2 = US_LNB + 46                    ; (revisits) a second run of dirt cells:
LB_DT2 = US_LNB + 48                    ; ...from, to (exclusive; equal: none)
LB_WORDS = 25
.assert US_LNB_SIZE = LB_WORDS * 2, error, "fgt_lines: state.toml's lnb is not twenty-five words"
CAR_ST    = US_CARS + CF_ST * FGT_CAR_STRIDE
CAR_SF    = US_CARS + CF_SF * FGT_CAR_STRIDE
CAR_LN    = US_CARS + CF_LN * FGT_CAR_STRIDE
CAR_HOME  = US_CARS + CF_HOME * FGT_CAR_STRIDE
CAR_LAT   = US_CARS + CF_LAT * FGT_CAR_STRIDE
CAR_MP    = US_CARS + CF_MP * FGT_CAR_STRIDE
CAR_MK    = US_CARS + CF_MK * FGT_CAR_STRIDE
CAR_ML0   = US_CARS + CF_ML0 * FGT_CAR_STRIDE
CAR_MHA   = US_CARS + CF_MHA * FGT_CAR_STRIDE
CAR_TGT   = US_CARS + CF_TGT * FGT_CAR_STRIDE
CAR_CELL  = US_CARS + CF_CELL * FGT_CAR_STRIDE
CAR_QX    = US_CARS + CF_QX * FGT_CAR_STRIDE
CAR_QY    = US_CARS + CF_QY * FGT_CAR_STRIDE
CAR_QDX   = US_CARS + CF_QDX * FGT_CAR_STRIDE
CAR_QDY   = US_CARS + CF_QDY * FGT_CAR_STRIDE
CAR_NX    = US_CARS + CF_NX * FGT_CAR_STRIDE
CAR_NY    = US_CARS + CF_NY * FGT_CAR_STRIDE
CAR_NDX   = US_CARS + CF_NDX * FGT_CAR_STRIDE
CAR_NDY   = US_CARS + CF_NDY * FGT_CAR_STRIDE
CAR_HH    = US_CARS + CF_HH * FGT_CAR_STRIDE
CAR_HD    = US_CARS + CF_HD * FGT_CAR_STRIDE
CAR_PASS  = US_CARS + CF_PASS * FGT_CAR_STRIDE
CAR_HIT   = US_CARS + CF_HIT * FGT_CAR_STRIDE
CAR_D16   = US_CARS + CF_D16 * FGT_CAR_STRIDE
CAR_TGTE  = US_CARS + CF_TGTE * FGT_CAR_STRIDE
CAR_MFROM = US_CARS + CF_MFROM * FGT_CAR_STRIDE
CAR_DD0   = US_CARS + CF_DD0 * FGT_CAR_STRIDE
CAR_DDD   = US_CARS + CF_DDD * FGT_CAR_STRIDE
CAR_FOL   = US_CARS + CF_FOL * FGT_CAR_STRIDE
CAR_PX0   = US_CARS + CF_PX0 * FGT_CAR_STRIDE
CAR_PY0   = US_CARS + CF_PY0 * FGT_CAR_STRIDE
CAR_PX1   = US_CARS + CF_PX1 * FGT_CAR_STRIDE
CAR_PY1   = US_CARS + CF_PY1 * FGT_CAR_STRIDE
CAR_TAN   = US_CARS + CF_TAN * FGT_CAR_STRIDE
CAR_HELD  = US_CARS + CF_HELD * FGT_CAR_STRIDE
CAR_LET   = US_CARS + CF_LET * FGT_CAR_STRIDE
CAR_PCAR  = US_CARS + CF_PCAR * FGT_CAR_STRIDE
CAR_PACC  = US_CARS + CF_PACC * FGT_CAR_STRIDE
CAR_ABRT  = US_CARS + CF_ABRT * FGT_CAR_STRIDE
CAR_PGAP  = US_CARS + CF_PGAP * FGT_CAR_STRIDE
.assert LB_WORDS * 2 = 50, error, "fgt_lines: fgtl_arm indexes fgtl_trk at track * 50"
FGTL_ST   = fgt_lines_st_lo_bin          ; (revisits) a whole 64 KB bank: the
                                        ; long index runs on into its upper
                                        ; half, fgt_lines_st_hi (main.asm)
FGTL_CELL = fgt_lines_cell_bin
FGTL_CURVE = FGTL_ST + FGT_LN_CURVE
FGTL_SLOPE = FGTL_ST + FGT_LN_SLOPE
.assert FGT_LN_FORMAT = 2, error, "fgt_lines: fgt_lines.inc format changed"
.assert FGT_LN_NL = 3 && FGT_LN_NLL = 5, error, "fgt_lines: the tables list three lines and two lanes"
.assert FGT_LN_SF_ONE = 4096, error, "fgt_lines: a station is not 16 texels of 1/256"
.assert FGT_LN_BLOCK = 16, error, "fgt_lines: fgtl_next / fgtl_cwalk take a block as 16 stations"
.assert FGT_LN_ST_SIZE <= ES_R_FGT_LINES_ST_LO_SIZE + ES_R_FGT_LINES_ST_HI_SIZE, error, "fgt_lines: the station blob outgrew its rom claims"
.assert ES_R_FGT_LINES_ST_LO_ADDR = 0 && ES_R_FGT_LINES_ST_HI_ADDR = $8000 && ES_R_FGT_LINES_ST_LO_BANK >= $40 && ES_R_FGT_LINES_ST_LO_BANK < $7E && (ES_R_FGT_LINES_ST_LO_BANK & $3F) = (ES_R_FGT_LINES_ST_HI_BANK & $3F) && ES_R_FGT_LINES_ST_LO_SIZE = $8000, error, "fgt_lines: the station blob's two halves are not one 64 KB bank (long-indexed reads run from one into the other)"
.assert FGT_LN_CELL_SIZE <= ES_R_FGT_LINES_CELL_SIZE, error, "fgt_lines: the cell blob outgrew its rom claim"
.repeat ::FGT_N_TRACKS, TI
    .assert .ident(.sprintf("FGT_LN_T%d_NWP", TI)) = .ident(.sprintf("FGT_TRACK%d_PATH_N", TI)), error, "fgt_lines: a circuit's waypoints are not its path's"
.endrepeat
FGT_LN_DECEL = 26                       ; 8.8 a tick: how fast a follower slows to
                                        ; its line's pace (the bake's braking
                                        ; ramp is 0.07; this is a margin over it)
FGT_LN_HIT = 8                          ; ticks a follower is held where a contact
                                        ; put it before it may begin to rejoin
FGT_LN_ROOM = 28 * 256                  ; 8.8: how far from the centre line a push
                                        ; may put a follower (the road is 24
                                        ; either side)
FGT_LN_FAST = 4 * 256                   ; at this speed and over a rejoin is GENTLE,
                                        ; under it FIRM (lines_bake.py MAN_FAST)
FGT_LN_PASS_DV = 16                     ; 8.8: a follower passes a car only when its
                                        ; own pace is at least this much over
                                        ; that car's pace at the same place
FGT_LN_PASS_WIN = 12                    ; ...and the two lines stay apart for this
                                        ; many cells ahead (the bake's window) at
                                        ; least — and long enough to get by in at
                                        ; the pace it has over that car (fgtl_reach)
FGT_LN_ABORT = 8                        ; still not by with this few cells of
                                        ; window left: it drops back behind
FGT_LN_YIELD = 256                      ; ...at the passed car's PACE less this (its
                                        ; speed, scrubbed by contact, held the two
                                        ; side by side: audit-2 A2-3)
FGT_LN_CRAWL = 384                      ; ...but never slower than this (8.8)
FGT_LN_SEP = 14 * 16                    ; 1/16 texel: two cars nearer than this
                                        ; across the road share a strip of it (a
                                        ; car is 18 texels; boxes of 9 either way)
FGT_LN_CLOSE = 64                       ; 8.8: following a car only a station
                                        ; ahead, this much under its speed
FGT_LN_HOLD = 32                        ; stations past FGT_LN_MERGE a quicker car
                                        ; holds its lane for a slower one level
                                        ; with it before giving way
FGT_LN_WSLOOK = 8                       ; stations: a waypoint is reached at its
                                        ; station or up to this many past it
FGT_LN_CONV = 6                         ; cells: two cars on lines that come within
                                        ; 15 texels of each other in fewer than
                                        ; this many (the bake's passing window),
                                        ; the one level or behind drops back
; TICK: ok — counted in a car's turns, one race tick in four, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LN_PATIENCE = 45                    ; turns (3 s) a GENUINELY quicker car
                                        ; (fgtl_meas, fgtl_asks: the round-4 race
                                        ; remediation-2) follows a
                                        ; slower one before it asks to be let by:
                                        ; a pass may then begin on a window long
                                        ; enough at its pace over the other car
                                        ; PLUS the eighth that car lifts by, and
                                        ; that car lifts (CAR_LET) while it is
                                        ; passed (the owner: "pass each other when
                                        ; needed" — a 2-3 % quicker car never had
                                        ; a window long enough: audit-2 §7)
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LN_LET = 8                          ; ticks a passed car lifts for each turn of
                                        ; the car asking (refreshed while it asks)
FGT_LN_MEAS = 24                        ; stations: the car directly ahead within this
                                        ; is the one a car measures its pace against
                                        ; (fgtl_meas: CF_PCAR, CF_PACC)
; TICK: ok — counted in a car's turns, one race tick in four, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LN_GAIN = 64                        ; turns (4.3 s) a pass may run without gaining
                                        ; a station on the passed car before it gives
                                        ; up (a passer caught behind a third car ran
                                        ; level with the passed one for 20 s: the
                                        ; round-4 race audit-2 N2)
FGT_LN_PLEVEL = 12 * 256                ; 1/4096 station (12 texels): the player this
                                        ; far behind a follower or less is level with it
FGT_LN_PLEN = 18 * 256                  ; 1/4096 station (18 texels, a car's length): the
                                        ; player's car nearer ahead than this is beside
FGT_LN_TARMAC = 6 * 256                 ; 8.8: a follower nearer its line than this is on
                                        ; the tarmac (the bake's margin: fgtl_place)
FGT_LN_PSEE = 7                         ; stations: the player's car is followed from up to
                                        ; this far ahead, closing in (a rival brakes in time
                                        ; for it slowed or stopped, fgtl_tick)
FGT_LN_PNOSE = 9 * 16                   ; 1/16 texel: overlapping along, the player's car
                                        ; nearer across than this is straight in front
FGT_LN_POFF = 2 * 256                   ; 8.8: a follower this far off its line or more
                                        ; (pushed, or rejoining) looks for the player
                                        ; in the strip it will cross (not a car on its
                                        ; grid slot's few sixteenths off its lane)
FL_ON    = 1                           ; CAR_FOL: following (| that car * 2)
FL_CLOSE = 16                           ; ...a station behind it: a little under its speed
FL_BACK  = 32                           ; ...level with it, or a station behind on a
                                        ; line meeting this one's: three quarters
                                        ; of its speed, to be behind it where they meet
FL_CONV  = 64                           ; ...in another strip of road, on a line
                                        ; meeting this one's (follow only: no pass)
PS_ON    = 1                            ; CAR_PASS: a pass (| the passed car * 2)
PS_CAR   = 14                           ; ...the passed car's bits
PS_GOT   = 16                           ; ...got by it (counted in US_PASSN when home)
PS_MERGE = 32                           ; ...leaving its lane at the start (not a
                                        ; pass: not counted in US_PASSN)
PS_HOME  = 64                           ; ...on its way back to its own line
PS_YIELD = 128                          ; ...dropping back behind
PS_BACK  = 256                          ; ...dropped back: no longer under the passed
                                        ; car's speed, it follows whoever is ahead
                                        ; and goes home when its own strip is clear
ABRT_PUSH = 16                          ; CAR_ABRT: the pass given up on was asked for
FL_PWAIT = 128                          ; ...the player's car (car 0) level in the strip this
                                        ; car's rejoin crosses: it holds its rejoin (no cap
                                        ; on its speed: a car knocked off its line keeps
                                        ; accelerating, the owner's rule)
FL_FAR   = 256                          ; CAR_FOL bits 8..10: following the player's car this
                                        ; many stations further than two (its speed plus a
                                        ; quarter texel a tick for each: it closes in)
PS_PUSH  = PS_BACK << 1                 ; ...a pass asked for (held up FGT_LN_PATIENCE):
                                        ; the passed car lifts while it lasts
PS_ROUND = PS_PUSH << 1                 ; ...(stopped player) going round the player's
                                        ; car, stopped or crawling (fgtl_round): onto a
                                        ; line or lane and an offset off it (CF_PGAP's
                                        ; high byte, quarter texels) it holds beside
                                        ; that car until it is four stations by
PS_RSHORT = PS_ROUND << 1               ; ...from near behind it: the 32-texel swerve
                                        ; (else the 64-texel one)
PS_RTINY = PS_RSHORT << 1               ; (int22) ...from nearer still: the 16-texel one
PS_RSNAP = PS_RSHORT | PS_RTINY         ; (int23) ...from AT REST and nearer still: the
                                        ;  8-texel one (both bits: the run 64 >> 3)
PS_PHELD = PS_RTINY << 1                ; (int22) a pass asked for whose lift was held
                                        ; for the player's car just behind the passed
                                        ; car (fgtl_pfront, N8): given up, it is not
                                        ; recorded as asked (ABRT_PUSH) — it may ask
                                        ; again (fgtl_pass @yield)
; (stopped player) the player's car SLOW — under a quarter of a rival's pace
; there (fgtl_pslow): stopped, spun or crawling — is gone round, not queued
; behind (the owner: "Regarding stopped players, that's a bug. We have
; passing patterns, use them.")
FGT_LN_RSTOP = 4                        ; stations: a rival closes on it to this far behind
FGT_LN_RLONG = 56 * 256                 ; 1/4096 station: this far behind it or more, the
                                        ; 64-texel swerve clears its box (14 texels
                                        ; across before the boxes could meet along)
FGT_LN_RNEAR = 36 * 256                 ; ...this far, the 32-texel one; nearer,
FGT_LN_RTINY = 39 * 128                 ; (int22) this far, the 16-texel one — less half
                                        ; of how far across of it the car is already
                                        ; when that is FGT_LN_RSIDE or more (it pulls
                                        ; away from it: from 5 texels across, 17 — the
                                        ; boxes on every heading of the road clear by
                                        ; 3/4 texel, test_forge_gt_stopped's geometry);
FGT_LN_RTINYS = 21 * 256                ; ...straight behind it (either side), this;
                                        ; nearer, none
FGT_LN_RCROSS = 60 * 256                ; (int22) 1/4096 station: a car with no way
                                        ; round on its own side may cross to the other
                                        ; behind it — from this far on the 64-texel
                                        ; swerve, from FGT_LN_RNEAR on the 32 (from up
                                        ; to 13 texels the wrong side, the boxes clear
                                        ; on every heading)
FGT_LN_RCROSST = 24 * 256               ; (int22) ...and from this far on the 16
FGT_LN_RTA = 13 * 16                    ; ...(the across counted up to this, 1/16 texel)
FGT_LN_RSNAP = 18 * 256                 ; (int23, the int22 audit-2 N-2) 1/4096 station:
                                        ; a car AT REST this far behind it or more,
                                        ; nearer than the 16-texel swerve may begin,
                                        ; takes the 8-texel one — on its own side or
                                        ; crossing behind it, from up to 13 texels the
                                        ; wrong side (the boxes clear from 17 on every
                                        ; heading: test_forge_gt_stopped's geometry).
                                        ; A rival tailgating the player's car on
                                        ; SUNSET BAY's WIDE, the car stopped dead in
                                        ; front of it, stopped 19 texels straight
                                        ; behind it and waited for the race
FGT_LN_RREST = 64                       ; ...at rest: under this speed (8.8: a quarter
                                        ; texel a tick — pulling out from rest)
FGT_LN_RSLOW = 2 * 256                  ; 8.8: a car going round sees a car under this
                                        ; speed a station or more behind it as no car
                                        ; in the strip it goes to (a queue behind the
                                        ; stopped car: two rivals at rest behind it,
                                        ; each the other's strip — ROOKIE CUP 1)
FGT_LN_RMAX = 6 * 16                    ; 1/16 texel: the most a car going round sits off
                                        ; the line or lane it is on (the bake's six texels
                                        ; of road either side of every line and lane)
FGT_LN_RFAR = 24 * 16                   ; ...or this much where the floor is road there
                                        ; (fgtl_froad: through NEON HARBOR's split a
                                        ; branch is one line and a lane at its edge)
FGT_LN_RMARG = 4 * 16                   ; 1/16 texel: ...and this much further from it
FGT_LN_RROLL = 32                       ; ...when it is rolling, this fast or over (8.8)
FGT_LN_RSIDE = 2 * 16                   ; 1/16 texel: a car this nearly straight behind it
                                        ; may go round either side; else on its own side
; (int23, the int22 audit-2 N-1) the way round's cost: its search of the lines
; and lanes, both sides, with the floor read at each candidate (fgtl_froad),
; cost 33..130 scanlines (int22, measured in scripted spins on NTSC and PAL)
; on the ticks a rival met a slow player's car, two cars could search in one
; tick, and a car whose search failed searched again every turn: a PAL frame
; of 307 lines (the laptimes test) and a dropped NTSC frame in a spin. int23:
; the same way found, tick for tick (the three spins' races identical), at
; 36..69 lines a search — each line's offsets read once a search (fgtl_rln0,
; fgtl_rdat), the cars in the way gathered once (fgtl_rclr0), the second look
; only the side the first did not try, the ways tried nearest first and the
; floor read only until one is taken (@pick) — and at most one search a
; frame, none again soon after one found nothing (below).
FGT_LN_RGATE = 2                        ; race ticks: one search in any two (a PAL
                                        ; frame runs at most two ticks: one search a
                                        ; frame on either console, by the tick alone)
FGT_LN_RCOOL = 16                       ; race ticks: a car whose search found no way
                                        ; round does not search again for this long
                                        ; (four of its turns; it follows as it did)
FGT_LN_RNONE = $8000                    ; (a search's per-line words: none / not read —
                                        ;  never an offset)
FGT_LN_RX2R = 200 * 16                  ; (LN_U1X on the second look: the right side
FGT_LN_RX2L = .loword(-FGT_LN_RX2R)     ;  only, the left only: 200 texels, never a
                                        ;  real across — no road is half that wide)

; per layout: its sections (LB_*), copied to US_LNB at race setup. (revisits)
; Far data: twelve layouts' tables would not fit ROM0 — read with `f:`.
.pushseg
.segment "FARCODE"
fgtl_trk:
.repeat ::FGT_N_TRACKS, TI
    .word .ident(.sprintf("FGT_LN_T%d_H", TI))
    .word .ident(.sprintf("FGT_LN_T%d_D0", TI)), .ident(.sprintf("FGT_LN_T%d_D1", TI))
    .word .ident(.sprintf("FGT_LN_T%d_D2", TI)), FGT_LN_LANE0, FGT_LN_LANE1
    .word .ident(.sprintf("FGT_LN_T%d_V0", TI)), .ident(.sprintf("FGT_LN_T%d_V1", TI))
    .word .ident(.sprintf("FGT_LN_T%d_V2", TI)), .ident(.sprintf("FGT_LN_T%d_V3", TI))
    .word .ident(.sprintf("FGT_LN_T%d_V4", TI))
    .word .ident(.sprintf("FGT_LN_T%d_P0", TI)), .ident(.sprintf("FGT_LN_T%d_P1", TI))
    .word .ident(.sprintf("FGT_LN_T%d_P2", TI))
    .word .ident(.sprintf("FGT_LN_T%d_WS", TI)), .ident(.sprintf("FGT_LN_T%d_C", TI))
    .word .ident(.sprintf("FGT_LN_T%d_S", TI))
    .word .ident(.sprintf("FGT_LN_T%d_BS", TI)), .ident(.sprintf("FGT_LN_T%d_BN", TI))
    .word .ident(.sprintf("FGT_LN_T%d_B", TI)), .ident(.sprintf("FGT_LN_T%d_BSIDE", TI))
    .word .ident(.sprintf("FGT_LN_T%d_DF", TI)), .ident(.sprintf("FGT_LN_T%d_DT", TI))
    .word .ident(.sprintf("FGT_LN_T%d_DF2", TI)), .ident(.sprintf("FGT_LN_T%d_DT2", TI))
.endrepeat
; per circuit and grid slot (0 = pole; fgtr_slot says which car takes which):
; the slot's station, fraction, lane and offset from the lane (8.8)
fgtl_grid:
.repeat ::FGT_N_TRACKS, TI
  .repeat 6, GI
    .word .ident(.sprintf("FGT_LN_T%d_GRID%d_ST", TI, GI))
    .word .ident(.sprintf("FGT_LN_T%d_GRID%d_SF", TI, GI))
    .word .ident(.sprintf("FGT_LN_T%d_GRID%d_LANE", TI, GI))
    .word .loword(.ident(.sprintf("FGT_LN_T%d_GRID%d_LAT", TI, GI)))
  .endrepeat
.endrepeat
.popseg
; per car: the line it races on (its home)
fgtl_car_line:
    .word 0
.repeat 5, CI
    .word .ident(.sprintf("FGT_LN_CAR%d_LINE", CI + 1))
.endrepeat

; --- fgtl_ufrac: (u * RC_T) >> 8 for an unsigned u < 512 --------------------
; RC_T is a fraction run, 0..255. In: A = u. Out: A. In/out A16 I16.
; Clobbers RC_ACC; X, Y kept.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep);
; the A8 read of RDMPYH is the product's high byte, masked in A16.
fgtl_ufrac:
    .a16
    .i16
    sta z:RC_ACC
    sep #$20
    .a8
    sta a:$4202                         ; u's low byte
    lda z:RC_T
    sta a:$4203                         ; * f
    lda z:RC_ACC + 1                    ; (u's bit 8, while the product forms)
    lsr
    nop
    lda a:$4217                         ; (lo * f) >> 8
    rep #$20
    .a16
    and #255
    bcc :+
    clc
    adc z:RC_T                          ; + 256 * f >> 8
:   .a16
    .i16
    rts

; --- fgtl_lerp: (d * RC_T) >> 8 for a signed d, |d| < 512 --------------------
; Rounds toward zero (fgtl_fmul's rule). In: A = d. Out: A. In/out A16 I16.
; Clobbers RC_ACC; X, Y kept.
fgtl_lerp:
    .a16
    .i16
    cmp #$8000
    bcc fgtl_ufrac
    eor #$FFFF
    inc a
    jsr fgtl_ufrac
    eor #$FFFF
    inc a
    rts

; --- fgtl_dn: an offset across the road as a world step ---------------------
; (|d| * |n|) >> 6, signed: d in quarter texels (|d| < 256), n a right-of-
; travel component (8.8, |n| <= 256); the step in sixteenths of a texel.
; One byte multiply. In: A = d, Y = n. Out: A. In/out A16 I16. Clobbers Y,
; RC_MAG, RC_SGN; X kept.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep).
fgtl_dn:
    .a16
    .i16
    stz z:RC_SGN
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    inc z:RC_SGN
:   .a16
    .i16
    sta z:RC_MAG                        ; |d|
    tya
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    dec z:RC_SGN                        ; (odd = negative either way)
:   .a16
    .i16
    cmp #256
    bcc :+
    lda z:RC_MAG                        ; |n| = 1.0: |d| quarter texels
    asl
    asl
    bra @sign
:   .a16
    .i16
    sep #$20
    .a8
    sta a:$4202                         ; |n|
    lda z:RC_MAG
    sta a:$4203                         ; * |d|
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    .repeat 6
        lsr
    .endrepeat
@sign:
    .a16
    .i16
    tay
    lda z:RC_SGN
    and #1
    beq :+
    tya
    eor #$FFFF
    inc a
    rts
:   .a16
    .i16
    tya
    rts

; --- fgtl_qmul: (q * c) >> s for a signed q (|q| < 256) and c 0..255 ---------
; The maneuver's two products: its offset (q quarter texels, c the curve, >>
; 2: 8.8 texels) and its heading (q its steepest turn / 8, c the slope, >> 8,
; then * 8). In: A = q, Y = c, X kept; the shift is the caller's (it gets the
; 16-bit product |q| * c, negated for a negative q: up to 65,025, so a
; caller wanting a signed result passes |q| and puts the sign on after its
; shift, as both callers do). Out: A. In/out A16 I16. Clobbers Y, RC_SGN.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep);
; `tya` in it moves c's low byte, which is all of it.
fgtl_qmul:
    .a16
    .i16
    stz z:RC_SGN
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    inc z:RC_SGN
:   .a16
    .i16
    sep #$20
    .a8
    sta a:$4202                         ; |q|
    tya
    sta a:$4203                         ; * c
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    ldy z:RC_SGN
    beq :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    rts

; --- fgtl_arm: this circuit's lines, and each follower on its grid slot ------
; Called by fgtr_arm once every car is on the grid: US_LNB from fgtl_trk, and
; each rival on its slot's station and fraction, on its column's LANE (a
; constant offset from the centre) the slot's few sixteenths off it, its own
; line its home (fgtl_pass takes it there, one car at a time, once past the
; start line: the start maneuver).
; In/out A16 I16. Clobbers A, X, Y and the scratch.
;
; CONTRACT fgtl_arm
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       FGT_TRACK; the cars on the grid (fgtr_arm)
;   out:      US_LNB, US_PASSN, US_RLAST, US_RNEXT, US_RCLR; every rival's follower fields
;   clobbers: A, X, Y, N, Z, C, V, US_LS, the RC multiply scratch
;   assumes:  fgtr_arm has set the track's tables (RC_PATHN)
;   tail:     rts
fgtl_arm:
    .a16
    .i16
    stz a:US_PASSN
    lda #.loword(-FGT_LN_RGATE)         ; (int23) the way round's search: none
    sta a:US_RLAST                      ;  yet (US_TICKS starts at 0 after this),
    ldx #(FGT_CAR_STRIDE - 2)           ;  no car waiting to search again
@rnx:
    .a16
    .i16
    stz a:US_RNEXT, x
    dex
    dex
    bpl @rnx
    stz a:US_RCLR
    .assert LB_WORDS * 2 = 50, error, "fgt_lines: fgtl_arm takes a layout's sections as 50 bytes"
    lda z:FGT_TRACK
    .repeat 4
        asl
    .endrepeat
    sta z:RC_T                          ; * 16
    asl                                 ; * 32
    clc
    adc z:RC_T                          ; * 48
    clc
    adc z:FGT_TRACK
    clc
    adc z:FGT_TRACK                     ; track * 50 (LB_WORDS * 2; FGT_TRACK < 12)
    tax
    ldy #0
@lnb:
    .a16
    .i16
    lda f:fgtl_trk, x
    sta a:US_LNB, y
    inx
    inx
    iny
    iny
    cpy #(LB_WORDS * 2)
    bcc @lnb
    ldx #0                              ; (car 0, the player's: its station only)
@car:
    .a16
    .i16
    ; this car's grid record: track * 48 + its slot * 8 (worked out each
    ; time: fgtl_station spends RC_T)
    jsr fgtr_slot                       ; (the slot fgtr_arm put it on)
    asl
    asl
    asl
    sta z:RC_D1                         ; slot * 8
    lda z:FGT_TRACK
    .repeat 4
        asl
    .endrepeat
    sta z:RC_T                          ; * 16
    asl
    clc
    adc z:RC_T                          ; * 48
    clc
    adc z:RC_D1
    tay
    cpx #0
    bne @rival
    tyx                                 ; (revisits: fgtl_grid is far data)
    lda f:fgtl_grid + 2, x              ; the player's car on its slot's
    pha                                 ;  station (fgtl_ptrack tracks it)
    lda f:fgtl_grid + 0, x
    ldx #0
    jsr fgtl_pseat
    pla
    sta a:CAR_SF
    ldx #0
    bra @next
@rival:
    .a16
    .i16
    phx                                 ; [the car]
    tyx                                 ; the grid record (far data)
    lda f:fgtl_grid + 6, x
    pha                                 ; [.., LAT]
    lda f:fgtl_grid + 4, x
    pha                                 ; [.., LAT, LANE]
    lda f:fgtl_grid + 2, x
    pha                                 ; [.., LAT, LANE, SF]
    lda f:fgtl_grid + 0, x
    tay                                 ; ST
    lda 7, s
    tax                                 ; the car again
    tya
    sta a:CAR_ST, x
    pla
    sta a:CAR_SF, x
    pla
    sta a:CAR_LN, x                     ; its column's lane
    pla
    sta a:CAR_LAT, x                    ; ...and the slot's offset from it
    pla                                 ; [] (X is the car)
    lda a:fgtl_car_line, x
    sta a:CAR_HOME, x
    stz a:CAR_MK, x                     ; (fgtr_arm clears the steering
    stz a:CAR_MP, x                     ;  fields only: these are a race's
    stz a:CAR_PASS, x                   ;  leftovers until set here)
    stz a:CAR_HIT, x
    stz a:CAR_MFROM, x
    stz a:CAR_FOL, x
    stz a:CAR_HELD, x
    stz a:CAR_LET, x
    stz a:CAR_PCAR, x
    stz a:CAR_PACC, x
    stz a:CAR_ABRT, x
    stz a:CAR_PGAP, x
    lda #$FFFF
    sta a:CAR_CELL, x                   ; (no pace worked out yet)
    jsr fgtl_station
@next:
    .a16
    .i16
    inx
    inx
    cpx #FGT_CAR_STRIDE
    bcs :+
    jmp @car
:   .a16
    .i16
    rts

; --- fgtl_hpair: the two chords' headings around station A ------------------
; In: A = a station i. Out: A = H[i - 1] (low byte) | H[i] (high byte). In/out
; A16 I16. Clobbers X; Y kept.
fgtl_hpair:
    .a16
    .i16
    clc
    adc a:LB_H
    tax
    lda f:FGTL_ST, x
    rts

; --- fgtl_tan: the right of travel between two chords ------------------------
; In: A = a heading pair (fgtl_hpair). Out: A = the tangent's byte offset into
; fgt_sin (1024 steps a turn, two bytes each: the heading half-way between
; the two chords, exactly). In/out A16 I16. Clobbers LN_T1; X, Y kept.
fgtl_tan:
    .a16
    .i16
    pha
    and #255
    sta a:LN_T1                         ; h0
    pla
    xba
    and #255
    sec
    sbc a:LN_T1                         ; h1 - h0, -255..255
    clc
    adc #128
    and #255
    sec
    sbc #128                            ; ...as a signed byte: the turn
    clc
    adc a:LN_T1
    clc
    adc a:LN_T1                         ; 2 h0 + turn: 512ths of a turn
    asl
    asl                                 ; fgt_sin bytes: 2048 a turn
    and #((1 << 11) - 1)                ; (a turn: 2048 bytes)
    rts

; --- fgtl_norm: the right of travel at a station ------------------------------
; In: A = the station. Out: LN_CX1 = cos t, LN_CY1 = sin t (8.8: (cos, sin)
; is the right of travel for a heading t, forward being (sin, -cos)), A =
; t's fgt_sin offset. In/out A16 I16. Clobbers X, LN_T1; Y kept.
fgtl_norm:
    .a16
    .i16
    jsr fgtl_hpair
    jsr fgtl_tan
    pha
    tax
    lda f:fgt_sin_bin, x
    sta a:LN_CY1                        ; sin
    txa
    clc
    adc #(1 << 9)                       ; + a quarter turn
    and #((1 << 11) - 1)                ; (a turn: 2048 bytes)
    tax
    lda f:fgt_sin_bin, x
    sta a:LN_CX1                        ; cos
    pla
    rts

; --- fgtl_chord: the centre's step from station A to the next ---------------
; Sixteen texels along H[A]: the 8.8 forward unit (sin h, -cos h) is the 12.4
; step. In: A = the station. Out: LN_CX1, LN_CY1. In/out A16 I16. Clobbers
; X; Y kept.
fgtl_chord:
    .a16
    .i16
    jsr fgtl_hpair
    xba
    and #255                            ; H[i]
    asl
    asl
    asl                                 ; * 4 steps * 2 bytes
    tax
    lda f:fgt_sin_bin, x
    sta a:LN_CX1                        ; sin
    txa
    clc
    adc #(1 << 9)                       ; (+ a quarter turn)
    and #((1 << 11) - 1)                ; (a turn: 2048 bytes)
    tax
    lda #0
    sec
    sbc f:fgt_sin_bin, x
    sta a:LN_CY1                        ; -cos
    rts

; --- fgtl_cp: checkpoint A's point ---------------------------------------------
; In: A = the checkpoint (station / 16). Out: LN_CX1, LN_CY1 (12.4). In/out
; A16 I16. Clobbers X; Y kept.
fgtl_cp:
    .a16
    .i16
    asl
    asl
    clc
    adc a:LB_C
    tax
    lda f:FGTL_ST + 0, x
    sta a:LN_CX1
    lda f:FGTL_ST + 2, x
    sta a:LN_CY1
    rts

; --- fgtl_next: the centre at the station after this car's -----------------
; P[i + 1]: the checkpoint when i + 1 begins a block (or the lap: station 0),
; else P[i] and the chord from it. In: X = car * 2, CAR_ST = i, CAR_PX0 /
; CAR_PY0 = P[i]. Out: CAR_PX1 / CAR_PY1. In/out A16 I16. Clobbers A, Y,
; LN_CX1, LN_CY1; X kept.
fgtl_next:
    .a16
    .i16
    txy
    lda a:CAR_ST, x
    inc a
    cmp a:LB_S
    bcc :+
    lda #0                              ; (the lap: station 0)
:   .a16
    .i16
    bit #(FGT_LN_BLOCK - 1)
    bne @chord
    lsr
    lsr
    lsr
    lsr
    jsr fgtl_cp
    tyx
    lda a:LN_CX1
    sta a:CAR_PX1, x
    lda a:LN_CY1
    sta a:CAR_PY1, x
    rts
@chord:
    .a16
    .i16
    lda a:CAR_ST, x
    jsr fgtl_chord
    tyx
    lda a:CAR_PX0, x
    clc
    adc a:LN_CX1
    sta a:CAR_PX1, x
    lda a:CAR_PY0, x
    clc
    adc a:LN_CY1
    sta a:CAR_PY1, x
    rts

; --- fgtl_station: a follower's line at its station, from scratch ------------
; (Race setup, a rescue.) The centre at station i is its block's checkpoint
; and the chords after it (up to fifteen: a walk, so not on the race's
; dearest ticks — a rescue is one car), then the right of travel there, and
; on as fgtl_reline. In: X = car * 2. In/out A16 I16. Clobbers A, Y, the
; scratch and the multiply scratch; X kept.
fgtl_station:
    .a16
    .i16
    stx a:LN_CAR
    lda a:CAR_ST, x
    lsr
    lsr
    lsr
    lsr
    pha                                 ; [the block]
    jsr fgtl_cp
    ldx a:LN_CAR
    lda a:LN_CX1
    sta a:CAR_PX0, x
    lda a:LN_CY1
    sta a:CAR_PY0, x
    pla
    asl
    asl
    asl
    asl                                 ; the block's first station
@walk:
    .a16
    .i16
    cmp a:CAR_ST, x
    beq @there
    pha                                 ; [the station walked]
    jsr fgtl_chord
    ldx a:LN_CAR
    lda a:CAR_PX0, x
    clc
    adc a:LN_CX1
    sta a:CAR_PX0, x
    lda a:CAR_PY0, x
    clc
    adc a:LN_CY1
    sta a:CAR_PY0, x
    pla
    inc a
    bra @walk
@there:
    .a16
    .i16
    jsr fgtl_next                       ; P[i + 1]
    lda a:CAR_ST, x
    jsr fgtl_norm                       ; the right of travel at i
    ldx a:LN_CAR
    lda a:LN_CX1
    sta a:CAR_NX, x
    lda a:LN_CY1
    sta a:CAR_NY, x
    ; (falls into fgtl_reline)

; --- fgtl_reline: the line's point at this station, then on as fgtl_step ----
; (A change of line: the centre and the right of travel at this station and
; the next are the car's already; the tangent here is worked out again.)
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, the scratch and the
; multiply scratch; X kept.
fgtl_reline:
    .a16
    .i16
    stx a:LN_CAR
    lda a:CAR_LN, x
    sta a:LN_L
    lda a:CAR_ST, x
    jsr fgtl_dread                      ; D[i] (LN_D0), X = car
    lda a:CAR_NX, x
    tay
    lda a:LN_D0
    jsr fgtl_dn
    clc
    adc a:CAR_PX0, x
    sta a:CAR_QX, x                     ; the line's point at i
    ldy a:CAR_NY, x
    lda a:LN_D0
    jsr fgtl_dn
    clc
    adc a:CAR_PY0, x
    sta a:CAR_QY, x
    lda a:CAR_ST, x                     ; the tangent at i (fgtl_step has it
    jsr fgtl_hpair                      ;  from the station before)
    jsr fgtl_tan
    sta a:LN_H0
    ldx a:LN_CAR
    bra fgtl_step1

; TICK: ok — a step from one station of the line to the next (16 texels of road), not a step of time
; --- fgtl_step: a follower has run into its next station ---------------------
; The point and right of travel it was heading for are now its own (exactly:
; they were worked out from this station's own bytes); the centre at the
; next station comes from this one and its chord (or a checkpoint), the right
; of travel there from the two chords either side, the line's point from its
; offset there (one byte multiply an axis). Then the heading, the pace and
; the waypoint. In: X = car * 2, CAR_ST the new station. In/out A16 I16.
; Clobbers A, Y, the scratch and the multiply scratch; X kept.
fgtl_step:
    .a16
    .i16
    stx a:LN_CAR
    lda a:CAR_QX, x
    clc
    adc a:CAR_QDX, x
    sta a:CAR_QX, x
    lda a:CAR_QY, x
    clc
    adc a:CAR_QDY, x
    sta a:CAR_QY, x
    lda a:CAR_NX, x
    clc
    adc a:CAR_NDX, x
    sta a:CAR_NX, x
    lda a:CAR_NY, x
    clc
    adc a:CAR_NDY, x
    sta a:CAR_NY, x
    lda a:CAR_PX1, x
    sta a:CAR_PX0, x
    lda a:CAR_PY1, x
    sta a:CAR_PY0, x
    jsr fgtl_next
    lda a:CAR_LN, x
    sta a:LN_L
    lda a:CAR_TAN, x
    sta a:LN_H0                         ; the tangent at i: the last station's next
fgtl_step1:
    .a16
    .i16
    ; ---- the tangent at i + 1 (the heading), the right of travel there and
    ; the change to it --------------------------------------------------------
    lda a:CAR_ST, x
    inc a
    jsr fgtl_norm
    sta a:LN_H1
    ldx a:LN_CAR
    sta a:CAR_TAN, x
    lda a:LN_CX1
    sec
    sbc a:CAR_NX, x
    sta a:CAR_NDX, x
    lda a:LN_CY1
    sec
    sbc a:CAR_NY, x
    sta a:CAR_NDY, x
    lda a:CAR_ST, x
    jsr fgtl_dread                      ; D[i], D[i + 1]; X = car
    ; ---- the line's point at i + 1, and the way to it -----------------------
    ldy a:LN_CX1
    lda a:LN_D1
    jsr fgtl_dn
    clc
    adc a:CAR_PX1, x
    sec
    sbc a:CAR_QX, x
    sta a:CAR_QDX, x
    ldy a:LN_CY1
    lda a:LN_D1
    jsr fgtl_dn
    clc
    adc a:CAR_PY1, x
    sec
    sbc a:CAR_QY, x
    sta a:CAR_QDY, x
    ; ---- the heading: the tangent's, turned by the line's drift across it
    ; (atan(dD / 16 texels) ~ dD quarter texels * 163 heading units), and the
    ; tangent's turn to the next station (fgt_sin bytes * 32 = 65536ths) ----
    lda a:LN_H1
    sec
    sbc a:LN_H0
    .repeat 5
        asl
    .endrepeat
    sta a:CAR_HD, x                     ; (the turn: 2048 a turn * 32, wraps)
    lda a:LN_D1
    sec
    sbc a:LN_D0
    sta a:LN_T0
    asl
    sta a:LN_T1                         ; * 2
    asl
    asl
    asl
    asl
    asl                                 ; * 64
    clc
    adc a:LN_T1
    sta a:LN_T1                         ; * 66
    asl                                 ; * 132 ... (+ * 31 below)
    clc
    adc a:LN_T0                         ; * 133
    sta a:LN_T1
    lda a:LN_T0
    asl
    asl
    asl
    asl
    asl                                 ; * 32
    sec
    sbc a:LN_T0                         ; * 31
    clc
    adc a:LN_T1                         ; * 164 (~ 163)
    sta a:LN_T1
    lda a:LN_H0
    .repeat 5
        asl
    .endrepeat
    clc
    adc a:LN_T1
    sta a:CAR_HH, x
    lda a:LN_D0
    asl
    asl
    sta a:CAR_D16, x                    ; (the line's offset here, sixteenths)
    ; ---- a change of line running: the old line's offset from the new ------
    lda a:CAR_MFROM, x
    beq :+
    jsr fgtl_ddiff
:   .a16
    .i16
    jsr fgtl_pace
    jmp fgtl_wp

; --- fgtl_br: a line's branch at a station (int9: a Y split) ------------------
; Through the circuit's split (stations LB_BS .. LB_BS + LB_BN - 1) a line's
; baked byte is its offset from its BRANCH's centre; the branch is B (the
; split's table at LB_BT, quarter texels) to the line's side of the centre
; line (LB_BSIDE: bit k set, line k's branch is to the right of travel).
; This is what to add to the byte; off the split, or a circuit with none
; (LB_BN 0), nothing. The bake keeps the right of travel exactly 0 or 1.0
; there (lines_bake.py split_sides), so fgtl_dn takes the sum whole.
; In: A = a station (0 .. S), Y = line * 2. Out: A = the offset (signed
; quarter texels). In/out A16 I16. Clobbers N, Z, C; X, Y kept.
fgtl_br:
    .a16
    .i16
    sec
    sbc a:LB_BS
    cmp a:LB_BN
    bcs @off                            ; (off the split, or none)
    phx
    asl
    clc
    adc a:LB_BT
    tax
    lda a:LB_BSIDE
    and a:fgtl_bit, y
    beq @left
    lda f:FGTL_ST, x
    plx
    rts
@left:
    .a16
    .i16
    lda #0
    sec
    sbc f:FGTL_ST, x
    plx
    rts
@off:
    .a16
    .i16
    lda #0
    rts
fgtl_bit:
    .word 1, 2, 4, 8, 16                ; line k's bit in LB_BSIDE
.assert FGT_LN_NLL = 5, error, "fgt_lines: fgtl_bit names five lines and lanes"

; --- fgtl_xok: may follower X change line to line A here? (int9) --------------
; Not across a Y split's island: between two lines on different branches
; (LB_BSIDE), from FGT_LN_XLEAD stations before the split to its end — a
; change begun there would carry the car through the island (a maneuver runs
; up to 512 texels: 32 stations). A pass looks at the other lines (fgtl_pass
; @cand) and a car goes home (@home) only where this says it may; elsewhere,
; and on any circuit without a split (every line on one side), always.
; In: A = the new line, X = car * 2. Out: C set = it may. In/out A16 I16.
; Clobbers A, Y, LN_T1; X kept.
fgtl_xok:
    .a16
    .i16
    asl
    tay
    lda a:fgtl_bit, y
    and a:LB_BSIDE
    sta a:LN_T1                         ; the new line's branch: 0 left, else right
    lda a:CAR_LN, x
    asl
    tay
    lda a:fgtl_bit, y
    and a:LB_BSIDE
    beq @l
    lda a:LN_T1                         ; (from the right: to the right?)
    bne @ok
    bra @zone
@l:
    .a16
    .i16
    lda a:LN_T1                         ; (from the left: to the left?)
    beq @ok
@zone:
    .a16
    .i16
    lda a:LB_BN
    clc
    adc #FGT_LN_XLEAD
    sta a:LN_T1
    lda a:CAR_ST, x
    clc
    adc #FGT_LN_XLEAD
    sec
    sbc a:LB_BS
    cmp a:LN_T1                         ; (C clear: inside the guard)
    rts
@ok:
    .a16
    .i16
    sec
    rts

; --- fgtl_dread: the line's offsets at a station and the next ---------------
; In: A = i, LN_L = the line, LN_CAR = car * 2. Out: LN_D0 = D[i], LN_D1 =
; D[i + 1] (signed quarter texels: through a split, from the centre line —
; fgtl_br); X = the car. In/out A16 I16. Clobbers A, Y, LN_T0.
fgtl_dread:
    .a16
    .i16
    sta a:LN_T0                         ; (i)
    tax
    lda a:LN_L
    asl
    tay
    txa
    clc
    adc a:LB_D, y
    tax
    lda f:FGTL_ST, x                    ; D[i], D[i + 1]
    pha
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sta a:LN_D0
    pla
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sta a:LN_D1
    ldx a:LN_CAR
    lda a:LN_L                          ; (int9) through a split: the branch
    asl                                 ;  on the line's side
    tay
    lda a:LN_T0
    jsr fgtl_br
    clc
    adc a:LN_D0
    sta a:LN_D0
    lda a:LN_T0
    inc a
    jsr fgtl_br
    clc
    adc a:LN_D1
    sta a:LN_D1
    rts

; --- fgtl_ddiff: the old line less the new, at this station and the next ----
; A follower changing line (CAR_MFROM = the old line + 1) is carried across
; between the two lines as they are here, not as they were where it began
; (lines can close up or cross: a fixed offset off the new line put a car on
; the grass where they did — the first build's two off-road ticks a race).
; In: X = car * 2, LN_D0 / LN_D1 the new line's offsets. Out: CAR_DD0 =
; old - new at i (quarter texels), CAR_DDD = its change to i + 1. In/out
; A16 I16. Clobbers A, Y, LN_T0; X kept.
fgtl_ddiff:
    .a16
    .i16
    lda a:CAR_MFROM, x
    dec a
    asl
    tay
    lda a:CAR_ST, x
    clc
    adc a:LB_D, y
    phx
    tax
    lda f:FGTL_ST, x                    ; the old line's D[i], D[i + 1]
    plx
    pha
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sec
    sbc a:LN_D0
    sta a:CAR_DD0, x
    pla
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sec
    sbc a:LN_D1
    sec
    sbc a:CAR_DD0, x
    sta a:CAR_DDD, x
    lda a:CAR_MFROM, x                  ; (int9) the old line's branch too (the
    dec a                               ;  new line's is in LN_D0 / LN_D1)
    asl
    tay
    lda a:CAR_ST, x
    jsr fgtl_br
    sta a:LN_T0
    clc
    adc a:CAR_DD0, x
    sta a:CAR_DD0, x
    lda a:CAR_ST, x
    inc a
    jsr fgtl_br
    sec
    sbc a:LN_T0
    clc
    adc a:CAR_DDD, x
    sta a:CAR_DDD, x
    rts

; --- fgtl_pace: the line's pace for this car here, and the rubber band ------
; CAR_TGT, when the cell or the line changed: the cell's speed code times the
; car's AISPD, never past its AITOP (fgtr_ai's arithmetic, on the line's own
; code). CAR_TGTE: that, eased by the rubber band for a rival ahead of the
; player (once a station: the waypoint gap moves no faster).
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, LN_T0, RC_T; X kept.
fgtl_pace:
    .a16
    .i16
    lda a:CAR_ST, x
    lsr
    sta a:LN_T0                         ; the cell
    lda a:CAR_LN, x
    xba
    asl                                 ; line * 512
    ora a:LN_T0
    cmp a:CAR_CELL, x
    beq @eased
    sta a:CAR_CELL, x
    ; (int9) the cell's surface: dirt from LB_DF to LB_DT (the bake's dirt
    ; cells: lines_bake.py), (revisits) or from LB_DF2 to LB_DT2, else the
    ; road. Once a cell or a line changes, not every tick
    ldy #SURF_DIRT
    lda a:LN_T0
    cmp a:LB_DF
    bcc :+
    cmp a:LB_DT
    bcc @dirt
:   .a16
    .i16
    cmp a:LB_DF2
    bcc :+
    cmp a:LB_DT2
    bcc @dirt
:   .a16
    .i16
    ldy #SURF_ROAD
@dirt:
    .a16
    .i16
    tya
    sta a:CAR_LSURF, x
    lda a:CAR_LN, x
    asl
    tay
    lda a:LB_V, y
    clc
    adc a:LN_T0
    phx
    tax
    lda f:FGTL_CELL, x
    plx
    ldy a:CAR_LSURF, x
    ; target = code * pace >> 4, as fgtr_ai's (code: 32nds of a texel a tick;
    ; the pace on a dirt cell CAR_AISPDD, the dirt code's own scale)
    ; WIDTH-RISK: one A8 window for the multiplier ports (a balanced
    ; sep/rep); X is the car throughout (I16), the A8 loads are bytes
    sep #$20
    .a8
    sta a:$4202
    lda a:CAR_AISPD, x
    cpy #SURF_DIRT
    bne :+
    lda a:CAR_AISPDD, x
:   .a8
    .i16
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    lsr
    lsr
    lsr
    lsr
    cmp a:CAR_AITOP, x                  ; ...never past what the driver takes
    bcc :+                              ; the car to on a straight
    lda a:CAR_AITOP, x
:   .a16
    .i16
    sta a:CAR_TGT, x
@eased:
    .a16
    .i16
    lda a:CAR_TGT, x
    sta z:RC_T
    ; ---- the rubber band: a rival AHEAD of the player eases off by its
    ; difficulty's table (gen_game_data.py RUBBER_BAND), by how far ahead it
    ; is — in bands of 2^FGT_RB_SHIFT waypoints of the line, laps included,
    ; the last band held (the cap). Nobody behind is sped up. Off on MAX and
    ; on an all-out circuit (US_NOCATCH), and once the player is home
    lda a:US_NOCATCH
    bne @paced                          ; MAX, or an all-out circuit: none
    lda a:CAR_PLACE
    bne @paced                          ; the player is home: race on
    lda a:CAR_LAP, x
    sec
    sbc a:CAR_LAP
    beq :+
    bmi @paced                          ; a lap behind
    cmp #2
    bcs @capped                         ; two laps ahead or more
    lda z:RC_PATHN                      ; a lap ahead: its waypoint + the lap's
    bra :++
:   .a16
    .i16
    lda #0
:   .a16
    .i16
    clc
    adc a:CAR_WP, x
    sec
    sbc a:CAR_WP
    bmi @paced
    .repeat ::FGT_RB_SHIFT
        lsr
    .endrepeat
    cmp #FGT_RB_N
    bcc :+
@capped:
    .a16
    .i16
    lda #(FGT_RB_N - 1)
:   .a16
    .i16
    clc
    adc a:US_RBTAB                      ; this difficulty's row
    phx
    tax
    lda f:fgt_stats_bin + FGT_OFF_RB, x
    plx
    and #$00FF                          ; e: 256ths of the pace off
    beq @paced
    ; ease = pace * e / 256 = hi(pace) * e + (lo(pace) * e >> 8)
    ; WIDTH-RISK: one A8 window for the multiplier's byte ports (a balanced
    ; sep/rep); X is the car throughout (I16); LN_T0's high byte zeroed
    ; before its low byte is used as a word
    sep #$20
    .a8
    sta a:$4202
    lda z:RC_T
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    lda a:$4217                         ; lo(pace) * e >> 8
    sta a:LN_T0
    stz a:LN_T0 + 1
    lda z:RC_T + 1
    sta a:$4203
    xba
    xba
    nop
    rep #$20
    .a16
    lda a:$4216                         ; hi(pace) * e
    clc
    adc a:LN_T0
    eor #$FFFF
    sec
    adc z:RC_T
    sta z:RC_T                          ; the pace, eased
@paced:
    .a16
    .i16
    lda z:RC_T
    sta a:CAR_TGTE, x
    rts

; --- fgtl_wp: the waypoints a follower's station has reached ----------------
; fgtr_track's job for a follower, from the bake's waypoint -> station table
; (the station within the layout's reach of the waypoint along the lap, as
; fgtr_track's box finds it): the next waypoint is reached at its station or
; up to FGT_LN_WSLOOK stations past it (a car on the grid starts just behind
; the line), and past the last one, a lap. Only ever forward.
; In: X = car * 2. In/out A16 I16. Clobbers A, Y, LN_T0; X kept.
fgtl_wp:
    .a16
    .i16
    lda a:CAR_WP, x
    inc a
    cmp z:RC_PATHN
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:LN_T0                         ; the next waypoint
    asl
    clc
    adc a:LB_WS
    phx
    tax
    lda f:FGTL_ST, x                    ; its station
    plx
    eor #$FFFF
    sec
    adc a:CAR_ST, x                     ; this station less it...
    bpl :+
    clc
    adc a:LB_S                          ; (...round the lap)
:   .a16
    .i16
    cmp #FGT_LN_WSLOOK
    bcs @same
    lda a:LN_T0
    sta a:CAR_WP, x
    bne :+
    inc a:CAR_LAP, x                    ; the first waypoint: over the line
:   .a16
    .i16
    stz a:CAR_LOST, x
    lda a:US_WPPROG                     ; (FGT_PROG_BIAS less the layout's reach)
    sta a:CAR_PROG, x                   ; (fgtr_track's: just arrived)
    bra fgtl_wp                         ; (the next may be due too)
@same:
    .a16
    .i16
    rts

; --- fgtl_car: a follower's tick, and the rescue's backstop ------------------
; (fgtr_car's rival on a baked circuit.) The rescue (fgtr_rescue: on the
; throttle and going nowhere) is kept as a backstop on the car's turn, one
; tick in four; a follower moves whenever its speed does, so it has never
; been needed. In: RC_CAR = X = car * 2, RC_BAND. In/out A16 I16. Clobbers
; A, Y, the scratch; X kept.
fgtl_car:
    .a16
    .i16
    FGT_PROF5 9
    jsr fgtl_tick
    ldx z:RC_CAR
    FGT_PROF5 10
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    cmp #2
    bne :+
    jsr fgtr_rescue
:   .a16
    .i16
    FGT_PROF5 12
    rts

; fgtl_tfish: (playtest 1) fgtl_tick's way out for a rival in the water (CF_HIT
; bit 15): its own clock until it is put back on its line (fgtl_rsplash_far).
fgtl_tfish:                             ; (playtest 1) a rival in the water (CF_HIT
    .a16                                ;  bit 15): its own clock until it is put
    .i16                                ;  back on its line — fgtl_rsplash_far
    jsl fgtl_rfish_far
    rts
; TICK: ok — one race tick is 1/60 s on either console: a PAL machine runs a sixth tick in every fifth frame (scenes/race.asm)
; --- fgtl_tick: a follower's tick --------------------------------------------
; Its speed toward its pace (CAR_TGTE, set once a station by fgtl_pace), the
; run along the line (a station step: fgtl_step), a maneuver, a rejoin or a
; pass to look at, and the car put where that says.
; In: RC_CAR = X = car * 2, RC_BAND set (fgtr_car). In/out A16 I16. Clobbers
; A, Y, the scratch; X kept.
;
; CONTRACT fgtl_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = RC_CAR = car * 2 (a rival), RC_BAND
;   out:      the car's speed, controls, run, offset, position, heading and surface
;   clobbers: A, Y, N, Z, C, V, US_LS, RC_T, RC_D2, the RC multiply scratch; X kept
;   assumes:  fgtl_arm has set the car up
;   tail:     jmp fgtl_place (in the water: fgtl_rfish_far's, then rts)
fgtl_tick:
    .a16
    .i16
    lda a:CAR_HIT, x
    beq :+
    bmi fgtl_tfish
    dec a
    sta a:CAR_HIT, x
:   .a16
    .i16
    ; ---- the speed: under the pace the car's own pull (fgtr_speed's
    ; throttle: its row for its speed band, halved off the road); over it,
    ; down at FGT_LN_DECEL to the pace and no further ------------------------
    lda a:CAR_TGTE, x
    sta z:RC_D1                         ; the pace, or the car followed's speed
    ; ---- letting a held-up car by (it asked: fgtl_pass, PS_PUSH): an eighth
    ; under its pace while that car's pass lasts -----------------------------
    lda a:CAR_LET, x
    beq @nolet
    dec a
    sta a:CAR_LET, x
    lda z:RC_D1
    lsr
    lsr
    lsr
    eor #$FFFF
    sec
    adc z:RC_D1                         ; its pace less an eighth
    sta z:RC_D1
@nolet:
    .a16
    .i16
    ; ---- dropping back from a pass: under the passed car (its speed or its
    ; pace: below), but never under FGT_LN_CRAWL (a car it yields to may be held by it in turn: two
    ; cars each matching the other's speed came to a stop, found in the
    ; spike's passing scenario) ----------------------------------------------
    lda a:CAR_PASS, x
    and #PS_YIELD
    beq @fol
    ; (a merge drops back gently, under the other car's PACE: under its
    ; speed, three cars each giving way to the next while one follows the
    ; first slowed one another to a crawl — found on PINE RIDGE's start)
    lda a:CAR_PASS, x
    and #PS_CAR
    tay
    lda a:CAR_PASS, x
    and #PS_MERGE
    beq :+
    lda a:CAR_TGTE, y
    sec
    sbc #FGT_LN_CLOSE
    bra :++
:   .a16
    .i16
    ; (a pass's give-way: under the passed car's SPEED while that car is
    ; ahead of it — the passed car does not look behind; level with it or
    ; ahead of it, under its PACE: the passed car now drops back behind a
    ; give-way there (fgtl_inway), and under its speed the two would hold
    ; each other down; its speed, scrubbed by contact, held the give-way
    ; beside it down to a crawl, audit-2 A2-3)
    jsr fgtl_gap                        ; + = the passed car ahead of this one
    beq @ylvl
    bmi @ylvl
    lda a:CAR_SPD, y
    bra @ysub
@ylvl:
    .a16
    .i16
    cpy #0                              ; (the player's car has no pace: its
    bne @ytgt                           ;  speed, level or ahead — named
    lda a:CAR_SPD, y                    ;  labels: an anonymous one here took
    bra @ysub                           ;  the merge's `bra :++` above, k1-k8)
@ytgt:
    .a16
    .i16
    lda a:CAR_TGTE, y
@ysub:
    .a16
    .i16
    sec
    sbc #FGT_LN_YIELD
:   .a16
    .i16
    bcc :+
    cmp #FGT_LN_CRAWL
    bcs :++
:   .a16
    .i16
    lda #FGT_LN_CRAWL
:   .a16
    .i16
    cmp z:RC_D1
    bcs @fol
    sta z:RC_D1
@fol:
    .a16
    .i16
    ; ---- following: that car's speed; a station behind it, a little under;
    ; level with it, or a station behind on a line that meets this one's,
    ; three quarters of it (fgtl_seek: to be behind it where they meet — two
    ; rivals level on converging lines ground together, audit-1 A1-1) ------
    lda a:CAR_FOL, x
    beq @tgt
    bit #FL_PWAIT                       ; (waiting to rejoin beside the player:
    bne @tgt                            ;  no cap — it keeps its speed)
    pha
    and #$0E
    tay
    pla
    and #(FL_CLOSE | FL_BACK)
    beq @fsame
    and #FL_BACK
    bne @fback
    lda a:CAR_SPD, y
    sec
    sbc #FGT_LN_CLOSE
    bcs @fcap
    lda #0
    bra @fcap
@fback:
    .a16
    .i16
    lda a:CAR_SPD, y
    lsr
    lsr
    eor #$FFFF
    sec
    adc a:CAR_SPD, y                    ; its speed less a quarter of it
    bra @fcap
@fsame:
    .a16
    .i16
    lda a:CAR_FOL, x                    ; (the player's car far ahead, FL_FAR:
    xba                                 ;  its speed and a quarter texel a tick
    and #7                              ;  for each station over two — it
    beq :+                              ;  closes in)
    .repeat 6
        asl
    .endrepeat
    clc
    adc a:CAR_SPD, y
    bra @fcap
:   .a16
    .i16
    lda a:CAR_SPD, y
@fcap:
    .a16
    .i16
    cmp z:RC_D1
    bcs @tgt
    sta z:RC_D1
@tgt:
    .a16
    .i16
    lda a:CAR_SPD, x
    cmp z:RC_D1
    bcs @over
    lda a:CAR_ACCROW, x
    clc
    adc z:RC_BAND
    phx
    tax
    lda a:US_ACCROW, x                  ; 1/65536 texel per tick, per tick
    plx
    ldy a:CAR_SURF, x
    jsr fgtr_pull                       ; (half off the road, 3/4 on dirt)
    clc
    adc a:CAR_SPF, x
    tay
    and #255
    sta a:CAR_SPF, x
    tya
    xba
    and #255
    clc
    adc a:CAR_SPD, x
    cmp z:RC_D1
    bcc :+
    lda z:RC_D1
:   .a16
    .i16
    sta a:CAR_SPD, x
    lda #CTL_GAS
    sta a:CAR_CTL, x
    bra @surf
@over:
    .a16
    .i16
    ; (the brake lamps when well over the UNEASED pace: easing alone coasts,
    ; as fgtr_ai's rule)
    ldy #0
    sec
    sbc a:CAR_TGT, x
    bcc :+
    cmp #40
    bcc :+
    ldy #CTL_BRAKE
:   .a16
    .i16
    tya
    sta a:CAR_CTL, x
    ; (a station or less behind the car it follows, or level with it, it
    ; brakes twice as hard: at the line's rate a quicker car three stations
    ; behind a slower one reached a hairpin with more speed than the car
    ; ahead could shed in front of it, and touched it from behind for five
    ; ticks — RED MESA's reversed field, the round-4 race remediation-2)
    ; (and following the player's car, whatever the distance: it may be far
    ; slower than a rival ever is — slowed, or stopped — and a rival closing
    ; on it at the line's rate ran into it, the round-4 race remediation-3)
    ldy a:US_LNDEC                      ; (FGT_LN_DECEL; on MAX x (1 + p)^2: fgt_maxlv.asm)
    lda a:CAR_FOL, x
    bit #(FL_CLOSE | FL_BACK)
    bne @hard
    and #$0F
    cmp #FL_ON                          ; (car 0, the player's)
    bne :+
@hard:
    .a16
    .i16
    ldy a:US_LNDEC2                     ; (2 * FGT_LN_DECEL; on MAX x (1 + p)^2)
:   .a16
    .i16
    sty a:LN_T1
    lda a:CAR_SPD, x
    sec
    sbc a:LN_T1
    bcc :+
    cmp z:RC_D1
    bcs :++
:   .a16
    .i16
    lda z:RC_D1
:   .a16
    .i16
    sta a:CAR_SPD, x
@surf:
    .a16
    .i16
    ; ---- grass and sand drag as they drag every car (fgtr_speed); only a
    ; follower knocked off its line can be on them --------------------------
    ldy a:CAR_SURF, x
    cpy #SURF_GRASS
    bcc @run
    lda a:CAR_SPD, x
    cpy #SURF_GRASS
    bne :+
    cmp #FGT_GRASS_CAP
    bcc @run
    sbc #FGT_GRASS_DRAG
    sta a:CAR_SPD, x
    bra @run
:   .a16
    .i16
    cpy #SURF_SAND
    bne @run
    cmp #FGT_SAND_CAP
    bcc @run
    sbc #FGT_SAND_DRAG
    sta a:CAR_SPD, x
@run:
    .a16
    .i16
    FGT_PROF5 13
    ; ---- the run: a station is 4096; a tick is under 2048 (8 texels) -------
    lda a:CAR_SF, x
    clc
    adc a:CAR_SPD, x
    cmp #FGT_LN_SF_ONE
    bcc @same
    sbc #FGT_LN_SF_ONE
    sta a:CAR_SF, x
    lda a:CAR_ST, x
    inc a
    cmp a:LB_S
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:CAR_ST, x
    jsr fgtl_step
    FGT_PROF5 14
    bra @moves
@same:
    .a16
    .i16
    sta a:CAR_SF, x
@moves:
    .a16
    .i16
    lda a:CAR_SF, x
    lsr
    lsr
    lsr
    lsr
    sta z:RC_T                          ; f, 0..255: this tick's fraction
    ; ---- a maneuver running; or off its line and free of contact, a rejoin;
    ; or on it, on this car's turn (one tick in four), a pass to begin or end
    stz z:RC_D2                         ; (the maneuver's heading: none)
    lda a:CAR_MK, x
    beq :+
    ; ---- a maneuver running: on its turn it still follows whoever is
    ; ahead on the strip it is in (a car merging or passing ran into the
    ; back of a slower one it did not know was there — NEON HARBOR's start)
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @man
    jsr fgtl_seek
    jsr fgtl_rbusy                      ; (int22: held by the slow player's car,
    jsr fgtl_form                       ;  it goes round it, the move dropped)
    bra @man
:   .a16
    .i16
    lda a:CAR_LAT, x
    beq @online
    lda a:CAR_HIT, x
    beq @free
    ; ---- held where a contact put it: on its turn it still sees the car in
    ; its way and follows it (blind for the hold, a car that ran into the
    ; back of a slower one drove into it again and again: 71 contact ticks
    ; on end, audit-2 A2-2) ---------------------------------------------------
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @put
    jsr fgtl_seek
    bra @put
@free:
    .a16
    .i16
    ; ---- (stopped player) going round the player's car, at the offset its
    ; change of line ended at (fgtl_maneuver): it holds it — on its turn
    ; the pass looks at whether it is by (fgtl_pass @passing: four stations
    ; clear, home) — and rejoins once home or giving up. Pushed off it
    ; (another offset): it rejoins as any car does
    jsr fgtl_rhold
    bcc @free1
    beq @put                            ; (held there)
    bra @rej                            ; (home, or giving up: to its line)
@free1:
    .a16
    .i16
    ; ---- free of the contact, off its line: it rejoins — unless the
    ; player's car is level with it in the strip the rejoin crosses
    ; (fgtl_seek: FL_PWAIT on car 0). Then it waits — at its own speed, it
    ; does not slow — and looks again on its turns (it rejoined into the player
    ; beside it, was pushed again and again and onto the grass: the round-4
    ; race audit-2 N4, 96 contact ticks)
    lda a:CAR_FOL, x
    and #FL_PWAIT
    beq @rej
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @put
    jsr fgtl_seek
    lda a:CAR_FOL, x
    and #FL_PWAIT
    bne @put
    bra @rej
@online:
    .a16
    .i16
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @put
    jsr fgtl_pass
    jsr fgtl_form
    lda a:CAR_LAT, x
    beq @put
@rej:
    .a16
    .i16
    jsr fgtl_rejoin
@man:
    .a16
    .i16
    jsr fgtl_f
    jsr fgtl_maneuver
@put:
    .a16
    .i16
    FGT_PROF5 15
    jsr fgtl_f
    jmp fgtl_place

; --- fgtl_f: RC_T = the fraction of its station a follower has run, 0..255 --
; In: X = car * 2. In/out A16 I16. Clobbers A; X, Y kept.
fgtl_f:
    .a16
    .i16
    lda a:CAR_SF, x
    lsr
    lsr
    lsr
    lsr
    sta z:RC_T
    rts

; --- fgtl_place: put a follower where its run along its line says -----------
; The line's point at the station plus the way to the next one times the
; fraction run (RC_T): a byte multiply an axis. Off the line, plus CAR_LAT
; (as quarter texels) along the right of travel there: four more. Writes the
; old position, the new one (whole texels and the fraction), the heading
; (the station's, a quarter of the way to the next's at a time, plus a
; maneuver's turn RC_D2) and the surface.
; In: X = car * 2, RC_T = f, RC_D2. In/out A16 I16. Clobbers A, Y, the
; scratch; X kept.
fgtl_place:
    .a16
    .i16
    lda a:CAR_QDX, x
    jsr fgtl_lerp
    clc
    adc a:CAR_QX, x
    sta a:LN_CX0                        ; x, 12.4
    lda a:CAR_QDY, x
    jsr fgtl_lerp
    clc
    adc a:CAR_QY, x
    sta a:LN_CY0                        ; y, 12.4
    lda a:CAR_LAT, x
    beq @put
    ; ---- off the line: the right of travel here, and the offset along it ---
    cmp #$8000                          ; LAT -> quarter texels, kept signed
    ror                                 ; (under 256 either way: fgtl_bump)
    cmp #$8000
    ror
    cmp #$8000
    ror
    cmp #$8000
    ror
    cmp #$8000
    ror
    cmp #$8000
    ror
    sta a:LN_T0
    lda a:CAR_NDX, x                    ; (the right of travel's change to the
    beq :+                              ;  next station: none on a straight,
    jsr fgtl_lerp                       ;  and nothing to work out)
:   .a16
    .i16
    clc
    adc a:CAR_NX, x
    tay
    lda a:LN_T0
    jsr fgtl_dn
    clc
    adc a:LN_CX0
    sta a:LN_CX0
    lda a:CAR_NDY, x
    beq :+
    jsr fgtl_lerp
:   .a16
    .i16
    clc
    adc a:CAR_NY, x
    tay
    lda a:LN_T0
    jsr fgtl_dn
    clc
    adc a:LN_CY0
    sta a:LN_CY0
@put:
    .a16
    .i16
    lda a:CAR_X, x
    sta a:CAR_OX, x
    lda a:CAR_Y, x
    sta a:CAR_OY, x
    lda a:LN_CX0
    and #15
    asl
    asl
    asl
    asl
    sta a:CAR_FX, x
    lda a:LN_CX0
    lsr
    lsr
    lsr
    lsr
    sta a:CAR_X, x
    lda a:LN_CY0
    and #15
    asl
    asl
    asl
    asl
    sta a:CAR_FY, x
    lda a:LN_CY0
    lsr
    lsr
    lsr
    lsr
    sta a:CAR_Y, x
    ; ---- the heading: the station's, and a quarter of the turn to the next
    ; station's for each quarter of the way run (the sprite has 64 views a
    ; turn: finer would not show) ---------------------------------------------
    lda a:CAR_HD, x
    cmp #$8000
    ror
    cmp #$8000
    ror                                 ; a quarter of the turn
    sta a:LN_T1
    lda z:RC_T
    and #$C0
    beq @h
    cmp #$80
    bcc @h1
    beq @h2
    lda a:LN_T1                         ; three quarters
    asl
    clc
    adc a:LN_T1
    bra @h
@h2:
    .a16
    .i16
    lda a:LN_T1
    asl
    bra @h
@h1:
    .a16
    .i16
    lda a:LN_T1
@h:
    .a16
    .i16
    clc
    adc a:CAR_HH, x
    clc
    adc z:RC_D2                         ; (a maneuver's turn across the road)
    sta a:CAR_H, x
    sta a:CAR_VD, x
    ; ---- the surface: within FGT_LN_TARMAC of its line a follower is on the
    ; road (the bake keeps every line and lane, and six texels either side of
    ; it, on the circuit's own tarmac: test_every_line_and_lane_is_on_the_
    ; tarmac_with_a_margin — and of a follower's surface only grass and sand
    ; count, fgtl_tick); further off, read it (the round-4 race remediation-3:
    ; a car on its lane's few sixteenths, or easing back onto a line, read
    ; the floor every tick, the dearest part of the start's frames) --------
    lda a:CAR_LAT, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_TARMAC
    bcs :+
    lda a:CAR_LSURF, x                  ; (the road, or int9's dirt)
    sta a:CAR_SURF, x
    rts
:   .a16
    .i16
    jsr fgtr_surface
    ; ---- (playtest 1, follow-up) pushed into a wall: back out of it toward
    ; its line (fgtl_rwall_far) — a car is never drawn inside a barrier ------
    cmp #SURF_WALL
    bne :+
    jsl fgtl_rwall_far
    rts
:   .a16
    .i16
    ; ---- (playtest 1) knocked onto the water: it goes in (fgtl_rsplash_far:
    ; the splash, then out of the race until it is put back on its line).
    ; Only off its line, where the floor is read: a rival on its line never
    ; is (the owner pushed one off the dam and it drove on over the water)
    lda a:US_SRAW
    cmp #SURF_WATER
    bne :+
    jsl fgtl_rsplash_far
:   .a16
    .i16
    rts

; --- fgtl_rejoin: begin the maneuver back onto the line ----------------------
; The library is one S-curve, (1 + cos pi x) / 2, run over 64, 128, 256 or
; 512 texels: the shortest whose steepest slope across the road (pi M / 2
; run, M the offset) is within the limit for the car's speed — GENTLE at
; FGT_LN_FAST and over, FIRM under, and FIRM for a pass's moves (lines_bake.py
; run_for: the two tables indexed by |M| in quarter texels). The car keeps its
; pace through it. In: X = car * 2, CAR_LAT non-zero. In/out A16 I16.
; Clobbers A, Y, LN_T0; X kept.
fgtl_rejoin:
    .a16
    .i16
    lda a:CAR_LAT, x
    .repeat 6
        cmp #$8000
        ror                             ; quarter texels, signed
    .endrepeat
    sta a:CAR_ML0, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #128
    bcc :+
    lda #127
:   .a16
    .i16
    sta a:LN_T0                         ; |M|
    ldy #FGT_LN_RUN_FIRM
    lda a:CAR_PASS, x                   ; (a pass's moves are FIRM)
    bne :+
    lda a:CAR_SPD, x
    cmp #FGT_LN_FAST
    bcc :+
    ldy #FGT_LN_RUN_GENTLE
:   .a16
    .i16
    tya
    clc
    adc a:LN_T0
    phx
    tax
    lda f:FGTL_ST, x
    plx
    and #255
    sta a:CAR_MK, x                     ; the run, log2 texels (6..9)
    jsr fgtl_rnow                       ; (stopped player: going round, the
    bne @rk                             ;  swerve — 64 texels, or 32 from near
    lda #6                              ;  behind it: fgtl_round; 16 from
    sta a:CAR_MK, x                     ;  nearer, int22; 8 from rest, int23:
                                        ;  PS_RSNAP is both bits)
    lda a:CAR_PASS, x
    and #PS_RSHORT
    beq :+
    dec a:CAR_MK, x
:   .a16
    .i16
    lda a:CAR_PASS, x
    and #PS_RTINY
    beq :+
    dec a:CAR_MK, x
    dec a:CAR_MK, x
:   .a16
    .i16
    jsr fgtl_roff                       ; (its steepest turn from the move to
    eor #$FFFF                          ;  its offset, not to the line)
    sec
    adc a:CAR_LAT, x
    .repeat 6
        cmp #$8000
        ror
    .endrepeat
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #128
    bcc :+
    lda #127
:   .a16
    .i16
    sta a:LN_T0
@rk:
    .a16
    .i16
    lda a:CAR_MK, x
    stz a:CAR_MP, x
    ; ---- its steepest turn, as an eighth of 65536ths: |M| * 4096 >> run >> 3
    ; (atan of pi M / 2 run in heading units) = |M| << (9 - run) --------------
    eor #$FFFF
    sec
    adc #9                              ; 9 - run (0..3)
    tay
    lda a:LN_T0
    cpy #0
    beq :++
:   .a16
    .i16
    asl
    dey
    bne :-
:   .a16
    .i16
    cmp #256                            ; (a byte for the multiplier: within
    bcc :+                              ;  the slope limits it is at most 170)
    lda #255
:   .a16
    .i16
    sta a:CAR_MHA, x
    rts

; --- fgtl_maneuver: a step of the running maneuver ---------------------------
; The run done advances by the car's speed; the offset is the size times the
; curve there (one byte multiply), and the heading turns by the steepest turn
; times the curve's slope there, toward the line (one more). A change of line
; takes its size from the two lines here (CAR_DD0 + CAR_DDD * f: they move);
; a rejoin from where it began (CAR_ML0). Done, the car is on its line.
; In: X = car * 2, CAR_MK non-zero, RC_T = f. Out: CAR_LAT; RC_D2 = the
; heading offset (65536ths). In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1, the
; multiply scratch; X kept.
fgtl_maneuver:
    .a16
    .i16
    lda a:CAR_SPD, x
    lsr
    lsr
    lsr
    lsr
    clc
    adc a:CAR_MP, x
    sta a:CAR_MP, x                     ; sixteenths of a texel
    sta a:LN_T0
    lda a:CAR_MK, x
    sec
    sbc #4
    bcc @mk3                            ; (int23: MK 3, the 8-texel swerve)
    tay                                 ; the run is 2^(MK + 4) sixteenths: the
    beq @mk4                            ; curve's 256 steps are MP >> (MK - 4)
:   .a16                                ; (MK 4: the 16-texel swerve, int22)
    .i16
    lsr a:LN_T0
    dey
    bne :-
    bra @mk4
@mk3:
    .a16
    .i16
    asl a:LN_T0                         ; (MP << 1)
@mk4:
    .a16
    .i16
    lda a:LN_T0
    cmp #256
    bcc :+
    stz a:CAR_MK, x                     ; done: on the line
    stz a:CAR_LAT, x
    jsr fgtl_roff                       ; (stopped player: going round, at its
    sta a:CAR_LAT, x                    ;  offset off it)
    stz a:CAR_MFROM, x
    lda a:CAR_PASS, x
    and #PS_HOME
    beq @done
    jmp fgtl_homed                      ; a pass (or a merge), done and home
@done:
    .a16
    .i16
    rts
:   .a16
    .i16
    ; ---- the size: the two lines' gap here, or where the rejoin began -------
    lda a:CAR_MFROM, x
    beq :+
    lda a:CAR_DDD, x
    jsr fgtl_lerp
    clc
    adc a:CAR_DD0, x
    sta a:CAR_ML0, x
    jsr fgtl_roff                       ; (stopped player: going round, the
    beq :+                              ;  move is to its offset off the new
    .repeat 6                           ;  line: the size less it, quarter
        cmp #$8000                      ;  texels)
        ror
    .endrepeat
    eor #$FFFF
    sec
    adc a:CAR_ML0, x
    sta a:CAR_ML0, x
:   .a16
    .i16
    ldy a:LN_T0
    phx
    tyx
    lda f:FGTL_SLOPE, x
    and #255
    sta a:LN_T1                         ; the slope's shape here
    lda f:FGTL_CURVE, x
    plx
    and #255
    tay
    ; |size| * curve, unsigned (quarter texels * 256), shifted >> 2 to 8.8
    ; texels BEFORE the sign goes on: the product of a size over 128 quarter
    ; texels and a curve over 255 * 128 / size is past 32,767, and taken as
    ; signed it flipped the offset to the other side of the road (audit-1
    ; A1-0: a rival pushed 36 texels off its line jumped 64 texels across).
    ; |size| <= FGT_LN_ROOM / 64 + FGT_LN_DMAX (asserted below fgtl_bump)
    ; < 256, so the product is under 65,536 and the shifted one under 16,384
    lda a:CAR_ML0, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    jsr fgtl_qmul                       ; (|size| in: no sign to put on)
    lsr
    lsr                                 ; >> 2: 8.8 texels
    ldy a:CAR_ML0, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sta a:CAR_LAT, x
    jsr fgtl_roff                       ; (stopped player: and its offset)
    clc
    adc a:CAR_LAT, x
    sta a:CAR_LAT, x
    ldy a:LN_T1
    lda a:CAR_MHA, x
    jsr fgtl_qmul                       ; the turn * the slope
    xba
    and #255
    asl
    asl
    asl                                 ; >> 8, * 8: 65536ths
    ldy a:CAR_ML0, x                    ; toward the line: against the offset
    bmi :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    sta z:RC_D2
    rts

; --- fgtl_homed: a pass, a give-way or a merge over, the car on its own line -
; CAR_PASS cleared; a pass that got by the car it passed (PS_GOT: four
; stations clear ahead of it) is counted in US_PASSN — not one dropped back
; from, nor a merge or a give-way (audit-1 A1-9). In: X = car * 2. In/out
; A16 I16. Clobbers A; X, Y kept.
fgtl_homed:
    .a16
    .i16
    stz a:CAR_MFROM, x
    stz a:CAR_HELD, x                   ; (it counted the pass's turns)
    lda a:CAR_PASS, x
    stz a:CAR_PASS, x
    bit #PS_GOT
    beq :+
    inc a:US_PASSN
    and #$0E                            ; (by the car a pass was given up on:
    ora #1                              ;  nothing given up on now; by another
    eor a:CAR_ABRT, x                   ;  — the player's car, say — the
    and #$0F                            ;  record of that one is kept)
    bne :+
    stz a:CAR_ABRT, x
:   .a16
    .i16
    rts

; --- fgtl_px / _mx / _py / _my: a contact pushed follower X a texel ----------
; (fgtr_collide: +x, -x, +y, -y.) Its offset from its line moves by the push
; across the road there (the right of travel's component: a texel's push is
; that much 8.8 of offset), never more than FGT_LN_ROOM from the centre line;
; a maneuver running is dropped (and a change of line becomes a rejoin onto
; the new one), and the car is held there FGT_LN_HIT ticks before it begins
; to rejoin. The push along the road is left to the speeds meeting
; (fgtr_collide). Not a follower (the player, or a circuit without baked
; lines): nothing. In: X = car * 2. In/out A16 I16. Clobbers A; X, Y kept.
;
; CONTRACT fgtl_px
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward +x by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_MFROM, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0, LN_T1; X, Y kept
;   assumes:  fgtl_arm has run this race
;   tail:     bra fgtl_bump
fgtl_px:
    .a16
    .i16
    lda #0                              ; (+x: the push's code; the right of
    bra fgtl_bump                       ;  travel is read only for a follower)
;
; CONTRACT fgtl_mx
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward -x by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_MFROM, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0, LN_T1; X, Y kept
;   assumes:  fgtl_arm has run this race
;   tail:     bra fgtl_bump
fgtl_mx:
    .a16
    .i16
    lda #2                              ; (-x)
    bra fgtl_bump
;
; CONTRACT fgtl_py
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward +y by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_MFROM, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0, LN_T1; X, Y kept
;   assumes:  fgtl_arm has run this race
;   tail:     bra fgtl_bump
fgtl_py:
    .a16
    .i16
    lda #4                              ; (+y)
    bra fgtl_bump
;
; CONTRACT fgtl_my
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, pushed a texel toward -y by fgtr_collide
;   out:      a follower's CAR_LAT, CAR_MK, CAR_MFROM, CAR_HIT
;   clobbers: A, N, Z, C, V, LN_T0, LN_T1; X, Y kept
;   assumes:  fgtl_arm has run this race
;   tail:     falls into fgtl_bump
fgtl_my:
    .a16
    .i16
    lda #6                              ; (-y)
fgtl_bump:
    .a16
    .i16
    cpx #0
    beq @no
    sta a:LN_T0                         ; the push: 0 +x, 2 -x, 4 +y, 6 -y
    cmp #4
    bcs :+
    lda a:CAR_NX, x
    bra :++
:   .a16
    .i16
    lda a:CAR_NY, x
:   .a16
    .i16
    sta a:LN_T1                         ; the push across the road, 8.8
    lda a:LN_T0
    and #2
    beq :+
    lda #0
    sec
    sbc a:LN_T1
    sta a:LN_T1
:   .a16
    .i16
    lda a:LN_T1
    clc
    adc a:CAR_LAT, x
    sta a:LN_T0                         ; the offset it would have
    phy                                 ; (int9) through a split: from its
    lda a:CAR_LN, x                     ;  branch's centre, not the centre
    asl                                 ;  line down the island
    tay
    lda a:CAR_ST, x
    jsr fgtl_br
    asl
    asl
    eor #$FFFF
    sec
    adc a:CAR_D16, x
    ply
    .repeat 4
        asl                             ; the line's, 8.8
    .endrepeat
    clc
    adc a:LN_T0                         ; ...from the centre line (the branch's)
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_ROOM
    bcs :+                              ; (no further: held at the edge)
    lda a:LN_T0
    sta a:CAR_LAT, x
:   .a16
    .i16
    stz a:CAR_MK, x
    stz a:CAR_MFROM, x
    ; (CAR_FOL kept: the car it was following is still ahead of it — cleared
    ; here, a car that touched the back of a slower one ran into it again
    ; for the hold, and re-armed it: audit-2 A2-2; fgtl_seek renews it on
    ; the car's turns through the hold)
    lda #FGT_LN_HIT
    sta a:CAR_HIT, x
@no:
    .a16
    .i16
    rts
; A push leaves a follower under FGT_LN_ROOM from the centre line, so under
; ROOM + FGT_LN_DMAX (the bake's largest line or lane offset) from its own
; line: the rejoin's size CAR_ML0 (CAR_LAT >> 6, quarter texels) and the
; offset fgtl_place moves it by are under that, and fgtl_maneuver's and
; fgtl_dn's byte multiplies take a size of up to 255 (audit-1 A1-0).
.assert FGT_LN_ROOM / 64 + FGT_LN_DMAX < 256, error, "fgt_lines: a push can leave a follower further off its line than the maneuver's byte multiply"

; --- fgtl_rescued: a follower the rescue put back at waypoint CAR_WP ----------
; Back on its own line at that waypoint's station (lines_bake.py's WS), at
; rest, with nothing running. The player's car: its station lost, to be
; found again from that waypoint (fgtl_ptrack, fgtl_pfind: not on the
; rescue's own tick, the dearest of frames). In: X = car * 2.
; In/out A16 I16. Clobbers A, Y, the scratch; X kept.
fgtl_rescued:
    .a16
    .i16
    cpx #0
    bne :+
    lda #1                              ; (the player's car: lost, and found
    sta a:CAR_HIT                       ;  again from its waypoint on a tick in
    rts                                 ;  16 — the rescue's frame is a dear one)
:   .a16
    .i16
    lda a:CAR_WP, x
    asl
    clc
    adc a:LB_WS
    phx
    tax
    lda f:FGTL_ST, x
    plx
    sta a:CAR_ST, x
    stz a:CAR_SF, x
    lda a:CAR_HOME, x
    sta a:CAR_LN, x
    stz a:CAR_LAT, x
    stz a:CAR_MK, x
    stz a:CAR_MFROM, x
    stz a:CAR_PASS, x
    stz a:CAR_HIT, x
    lda #$FFFF
    sta a:CAR_CELL, x
    jmp fgtl_station

; --- fgtl_dat: a line's offset where the car is ------------------------------
; In: A = the line, X = car * 2, RC_T = f. Out: A = the line's offset at the
; car's station and fraction, 1/16 texel. In/out A16 I16. Clobbers Y, LN_T0,
; LN_T1, RC_ACC; X kept.
fgtl_dat:
    .a16
    .i16
    asl
    tay
    lda a:LB_D, y
    clc
    adc a:CAR_ST, x
    phx
    tax
    lda f:FGTL_ST, x                    ; D[i], D[i + 1]
    plx
    sta a:LN_T0
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    asl
    asl
    sta a:LN_T1                         ; D[i], 1/16 texel
    lda a:LN_T0
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    asl
    asl
    sec
    sbc a:LN_T1                         ; D[i + 1] - D[i]
    ; (int9) through a split, each with the branch on the line's side
    ; WIDTH-RISK: two words pushed (A16) and two pulled (I16) on the one path
    pha                                 ; [the bytes' difference]
    lda a:CAR_ST, x
    jsr fgtl_br
    asl
    asl
    pha                                 ; [B at i, 1/16 texel]
    clc
    adc a:LN_T1
    sta a:LN_T1                         ; D[i], 1/16 texel
    lda a:CAR_ST, x
    inc a
    jsr fgtl_br
    asl
    asl
    sec
    sbc 1, s
    clc
    adc 3, s                            ; D[i + 1] - D[i]
    ply
    ply
    jsr fgtl_lerp
    clc
    adc a:LN_T1
    rts

; --- fgtl_switch: move follower X onto line A, where it is ------------------
; The car does not move: its offset from the new line becomes the old line's
; offset less the new one's (fgtl_dat, both where it is), CAR_MFROM remembers
; the old line, and fgtl_rejoin carries it across between the two
; (fgtl_maneuver). In: A = the new line, X = car * 2, RC_T = f. In/out A16
; I16. Clobbers A, Y, the scratch, RC_T, the multiply scratch; X kept.
; WIDTH-RISK: the stack holds the new line, a word (A16 throughout); the one
; push is pulled on the one path out.
fgtl_switch:
    .a16
    .i16
    pha                                 ; [new line]
    lda a:CAR_LN, x
    jsr fgtl_dat
    sta a:LN_CY1                        ; the old line here
    lda 1, s
    jsr fgtl_dat
    eor #$FFFF
    sec
    adc a:LN_CY1                        ; old - new, 1/16 texel
    .repeat 4
        asl
    .endrepeat
    clc
    adc a:CAR_LAT, x
    sta a:CAR_LAT, x
    lda a:CAR_LN, x
    inc a
    sta a:CAR_MFROM, x                  ; (the old line + 1)
    pla
    sta a:CAR_LN, x
    stz a:CAR_MK, x
    lda #$FFFF
    sta a:CAR_CELL, x
    jmp fgtl_reline

; --- fgtl_gap: Y's station less X's, the short way round the lap ------------
; In: X, Y = car * 2. Out: A = signed stations (+ = Y ahead), flags from it.
; In/out A16 I16. Clobbers nothing else.
fgtl_gap:
    .a16
    .i16
    lda a:CAR_ST, y
    sec
    sbc a:CAR_ST, x
    bmi @neg
    cmp #(FGT_LN_SMIN / 2)
    bcc @out
    sec
    sbc a:LB_S
    rts
@neg:
    .a16
    .i16
    cmp #.loword(-(FGT_LN_SMIN / 2))
    bcs @out
    clc
    adc a:LB_S
@out:
    .a16
    .i16
    ora #0                              ; (the flags from the result)
    rts

; --- fgtl_across: where follower Y is across the road -----------------------
; Its line's offset at its station plus its own offset from the line, in
; sixteenths of a texel (+ = right of travel). Coarse (the line's at the
; station, not between stations), enough to tell whether two cars share a
; strip of road. In: Y = car * 2. Out: A. In/out A16 I16. Clobbers nothing else.
fgtl_across:
    .a16
    .i16
    lda a:CAR_LAT, y
    .repeat 4
        cmp #$8000
        ror
    .endrepeat
    clc
    adc a:CAR_D16, y
    rts

; --- fgtl_clear: is the strip of road at offset A free beside follower X? ---
; No other follower within FGT_LN_SEP of that offset (fgtl_across) from three
; stations behind X to five ahead (a pass), or — fgtl_clearm, a car leaving
; its lane at the start — from two behind to two ahead (two stations is
; more than a car's length: a car that far ahead or behind on that strip is
; to be followed, or to follow, not alongside). In: A = the offset (1/16
; texel), X = car * 2. Out: C set = clear; else Y = the car there * 2.
; In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1, LN_CAR, LN_U1X, LN_U1Y; X kept.
fgtl_clear:
    .a16
    .i16
    ldy #3
    sty a:LN_U1Y                        ; stations behind
    ldy #(3 + 5 + 1)
    bra fgtl_clear0
fgtl_clearm:
    .a16
    .i16
    ldy #2
    sty a:LN_U1Y
    ldy #(2 + 2 + 1)
fgtl_clear0:
    .a16
    .i16
    sty a:LN_U1X                        ; ...and the window, behind to ahead
    sta a:LN_T0
    stx a:LN_CAR
    ldy #2
@k:
    .a16
    .i16
    cpy a:LN_CAR
    beq @nk
    jsr fgtl_gap
    clc
    adc a:LN_U1Y
    cmp a:LN_U1X
    bcs @nk
    jsr fgtl_across
    sec
    sbc a:LN_T0
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs @nk
    clc                                 ; (someone there)
    rts
@nk:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @k
    sec
    rts

; --- fgtl_clearx: the strip for a pass about to begin -----------------------
; fgtl_clear's, but for a car asking to be let by (fgtl_asks: genuinely
; quicker, held up behind the car in its way, LN_U0X) from one station
; behind, not three: in a train behind a slow car the cars behind on the
; passing line held every pass at the front of it (RED MESA's reversed
; field: the round-4 race audit-2 N2) — they follow it into their strip as
; they follow any car. In: A = the offset (1/16 texel), X = car * 2, LN_U0X.
; Out and clobbers: fgtl_clear's, and LN_T1.
fgtl_clearx:
    .a16
    .i16
    pha
    ldy a:LN_U0X
    jsr fgtl_asks
    pla
    bcs :+
    jmp fgtl_clear
:   .a16
    .i16
    ldy #1
    sty a:LN_U1Y
    ldy #(1 + 5 + 1)
    jmp fgtl_clear0

; --- fgtl_window: the passing window of two lines here ----------------------
; How many cells from follower X's cell on lines A and LN_U1X stay apart
; (the bake's byte for their pair). In: A, LN_U1X = two different real
; lines, X = car * 2. Out: A = cells. In/out A16 I16. Clobbers Y; X kept.
fgtl_window:
    .a16
    .i16
    clc
    adc a:LN_U1X
    dec a                               ; the pair: 0/1 -> 0, 0/2 -> 1, 1/2 -> 2
    asl
    tay
    lda a:CAR_ST, x
    lsr
    clc
    adc a:LB_P, y
    phx
    tax
    lda f:FGTL_CELL, x
    plx
    and #255
    rts

; --- fgtl_pfront: is follower Y just in front of the player's car? ---------
; (N8: no car lifts to let another by just in front of the player — it
; looked like a brake-check, and the player ran into it.) The player's car
; behind it (fgtl_prel from Y: along the road behind it, up to four
; stations) and within two strips across of it. In: Y = car * 2. Out: C
; set = it is. In/out A16 I16. Clobbers A, LN_D0, LN_D1; X, Y kept.
; WIDTH-RISK: Y and X pushed as words (I16) and pulled on each path out
; (the far / not-behind one and the across one)
fgtl_pfront:
    .a16
    .i16
    phy
    phx
    tyx
    jsr fgtl_prel
    bcc @pop                            ; (far)
    lda a:LN_D1
    bpl @pop                            ; (level with it or ahead: no)
    jsr fgtl_prelc
    plx
    ply
    jsr fgtl_across
    sec
    sbc a:LN_D0
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #(2 * FGT_LN_SEP)
    bcs @no
    sec
    rts
@pop:
    .a16
    .i16
    plx
    ply
@no:
    .a16
    .i16
    clc
    rts

; --- the player's car on the stations (round 4's race remediation-3) ---------
; The rivals pass the player's car as they pass each other (the owner: a
; leader caught behind it never got by — since the rivals followed it, the
; stock car with the sweep's driver won ROOKIE CUP 3 and STREET CUP 3). To be
; passed like a rival it is placed on the lap like a rival: it follows no
; line, so its station is TRACKED, in the follower fields the player's car
; never used (car 0's): CF_ST and CF_SF (how far into it along the road),
; CF_PX0 / CF_PY0 the centre line's point at that station, CF_NX / CF_NY the
; right of travel there, CF_QX / CF_QY its point less the centre's (half
; texels) when last measured, CF_LAT 0, CF_D16 across the road (1/16 texel,
; fgtl_across's unit: with CF_LAT 0, fgtl_across reads car 0 as any car),
; CF_LN the line it is nearest (fgtl_pline, asked by a pass on it), CF_HIT
; its station lost (nonzero). It replaces the four byte multiplies each rival
; spent placing the player's car against its own station on every look
; (fgtl_prel, before), and costs its own two once a tick in two (the frame
; cost: design §5).
FGT_LN_PLOST = 128 * 16                 ; 12.4: this far off on an axis, lost
FGT_LN_PBACK = 8 * 8                    ; eighths of a texel behind its station: the one before
; TICK: ok — a race tick's place in a cycle of four, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LN_PALONG = 1                       ; ticks (mod 4) the run along the road is measured...
; TICK: ok — a race tick's place in a cycle of four, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LN_PACROSS = 3                      ; ...and the place across it: a PAL frame's two
                                        ; ticks hold one of the two, never both

; --- fgtl_ptrack: the player's car's station, a tick --------------------------
; Measured, not every tick: on a tick FGT_LN_PALONG (mod 4) the run along the
; road — its point less the centre line's at its station on the tangent (two
; byte multiplies, eighths of a texel): a station's length or more, the next
; station; 8 texels or more behind it, the one before (8 of slack: on the
; inside of a hairpin two stations' slabs overlap, and a point there must
; not flip between them). On a tick FGT_LN_PACROSS the place across it (two
; more, CF_D16). On the others the run is carried on by its speed (CF_SF +=
; CF_SPD: a tick or two of its own travel, along the road near enough), into
; the next station when it runs past one. Every tick on either console, so
; the race is the same tick for tick on both. A point 128 texels or more off
; on an axis (off the circuit, or put back by a rescue: fgtl_rescued seats it
; again) is LOST — no rival sees it — and found again from its waypoint
; every 16 ticks (fgtl_pfind).
;
; CONTRACT fgtl_ptrack
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       the player's car moved this tick (fgtr_step, fgtr_track)
;   out:      car 0's CF_ST, CF_SF, CF_PX0, CF_PY0, CF_NX, CF_NY, CF_QX, CF_QY, CF_D16, CF_HIT
;   clobbers: A, X, Y, N, Z, C, V, LN_T0, LN_T1, LN_CX1, LN_CY1, RC_MAG, RC_SGN
;   assumes:  fgtl_arm has seated car 0 this race
;   tail:     rts
fgtl_ptrack:
    .a16
    .i16
    lda a:CAR_HIT
    beq @on
    lda z:US_TICKS                      ; (lost: looked for again, a tick in 16)
    and #15
    beq :+
    rts
:   .a16
    .i16
    jsr fgtl_pfind                      ; (seated on its waypoint's station —
    jsr @d                              ;  found only if its point is near it:
    bcc :+                              ;  a car parked off the circuit was
    jmp @lost                           ;  "found" there for the tick, a car on
:   .a16                                ;  the road's centre at rest, and rivals
    .i16                                ;  braked for it — and then across)
    jmp @acr
@on:
    .a16
    .i16
    lda z:US_TICKS
    and #3
    cmp #FGT_LN_PALONG
    beq @along
    cmp #FGT_LN_PACROSS
    beq @across
    ; ---- carried on by its speed --------------------------------------------
@reckon:
    .a16
    .i16
    lda a:CAR_SF
    clc
    adc a:CAR_SPD
    cmp #FGT_LN_SF_ONE
    bcs :+
    sta a:CAR_SF
    rts
:   .a16
    .i16
    sbc #FGT_LN_SF_ONE                  ; (C set)
    sta a:CAR_SF
    jmp @fwd
@across:
    .a16
    .i16
    jsr @reckon                         ; (carried on, and then across)
    jsr @d
    bcs @lost
@acr:
    .a16
    .i16
    ldy a:CAR_NX
    lda a:CAR_QX
    jsr fgtl_dn                         ; dx * nx (eighths of a texel)
    sta a:LN_T0
    ldy a:CAR_NY
    lda a:CAR_QY
    jsr fgtl_dn                         ; dy * ny
    clc
    adc a:LN_T0
    asl                                 ; sixteenths
    sta a:CAR_D16
    rts
@along:
    .a16
    .i16
    jsr @d
    bcs @lost
    ldy a:CAR_NY
    lda a:CAR_QX
    jsr fgtl_dn                         ; dx * ny (eighths of a texel)
    sta a:LN_T0
    ldy a:CAR_NX
    lda a:CAR_QY
    jsr fgtl_dn                         ; dy * nx
    eor #$FFFF
    sec
    adc a:LN_T0                         ; along: dx ny - dy nx
    bmi @behind
    cmp #(16 * 8)
    bcc @sf
    sbc #(16 * 8)                       ; (C set) into the next station: the
    pha                                 ;  run on from it, near enough (its
    jsr @fwd                            ;  tangent turns a little)
    pla
    cmp #(16 * 8)                       ; (a second station on: found again
    bcc @sf                             ;  from its waypoint's station, it is
    sbc #(16 * 8)                       ;  a few ahead of it — two a tick in
    pha                                 ;  four, at most)
    jsr @fwd
    pla
@sf:
    .a16
    .i16
    .repeat 5
        asl                             ; 1/256 texel (CF_SF's unit)
    .endrepeat
    cmp #FGT_LN_SF_ONE
    bcc :+
    lda #(FGT_LN_SF_ONE - 1)
:   .a16
    .i16
    sta a:CAR_SF
    rts
@lost:
    .a16
    .i16
    lda #1
    sta a:CAR_HIT
    rts
@behind:
    .a16
    .i16
    stz a:CAR_SF
    cmp #.loword(-FGT_LN_PBACK)
    bcc :+
    rts                                 ; (a little behind: the start of it)
:   .a16
    .i16
    lda a:CAR_ST                        ; the station before
    bne :+
    lda a:LB_S
:   .a16
    .i16
    dec a
    sta a:CAR_ST
    jsr fgtl_chord                      ; (clobbers X)
    lda a:CAR_PX0
    sec
    sbc a:LN_CX1
    sta a:CAR_PX0
    lda a:CAR_PY0
    sec
    sbc a:LN_CY1
    sta a:CAR_PY0
    bra @norm
@fwd:
    .a16
    .i16
    lda a:CAR_ST                        ; the next station
    inc a
    cmp a:LB_S
    bcc :+
    lda #0                              ; (the lap: station 0)
:   .a16
    .i16
    pha
    bit #(FGT_LN_BLOCK - 1)
    bne @chord
    lsr
    lsr
    lsr
    lsr
    jsr fgtl_cp                         ; (a block's first: its checkpoint)
    lda a:LN_CX1
    sta a:CAR_PX0
    lda a:LN_CY1
    sta a:CAR_PY0
    bra @fst
@chord:
    .a16
    .i16
    lda a:CAR_ST
    jsr fgtl_chord
    lda a:CAR_PX0
    clc
    adc a:LN_CX1
    sta a:CAR_PX0
    lda a:CAR_PY0
    clc
    adc a:LN_CY1
    sta a:CAR_PY0
@fst:
    .a16
    .i16
    pla
    sta a:CAR_ST
@norm:
    .a16
    .i16
    lda a:CAR_ST
    jsr fgtl_norm
    lda a:LN_CX1
    sta a:CAR_NX
    lda a:LN_CY1
    sta a:CAR_NY
    rts
; ---- its point less the centre's (CF_QX / CF_QY, half texels): C set = lost
@d:
    .a16
    .i16
    lda a:CAR_X                         ; texels -> 12.4
    .repeat 4
        asl
    .endrepeat
    sec
    sbc a:CAR_PX0                       ; (16 bits: the torus wraps itself)
    clc
    adc #FGT_LN_PLOST
    cmp #(2 * FGT_LN_PLOST)
    bcs @dout
    sbc #(FGT_LN_PLOST - 1)             ; (C clear: less FGT_LN_PLOST)
    .repeat 3
        cmp #$8000
        ror                             ; half texels, |q| < 256
    .endrepeat
    sta a:CAR_QX
    lda a:CAR_Y
    .repeat 4
        asl
    .endrepeat
    sec
    sbc a:CAR_PY0
    clc
    adc #FGT_LN_PLOST
    cmp #(2 * FGT_LN_PLOST)
    bcs @dout
    sbc #(FGT_LN_PLOST - 1)
    .repeat 3
        cmp #$8000
        ror
    .endrepeat
    sta a:CAR_QY
    clc
@dout:
    .a16
    .i16
    rts

; --- fgtl_pfind / fgtl_pseat: the player's car seated on a station -----------
; fgtl_pfind: on its waypoint's station (the bake's WS: lost, or put back by
; a rescue); fgtl_pseat: on station A (race setup: its grid slot's). The
; centre there from its block's checkpoint and the chords after it (a walk:
; not on a race's dear ticks), the right of travel there; found (CF_HIT 0),
; on the centre line until measured. In/out A16 I16. Clobbers A, X, LN_T1,
; LN_CX1, LN_CY1; Y kept.
fgtl_pfind:
    .a16
    .i16
    lda a:CAR_WP
    asl
    clc
    adc a:LB_WS
    tax
    lda f:FGTL_ST, x                    ; its waypoint's station
fgtl_pseat:
    .a16
    .i16
    sta a:CAR_ST
    lsr
    lsr
    lsr
    lsr
    pha                                 ; [the block]
    jsr fgtl_cp
    lda a:LN_CX1
    sta a:CAR_PX0
    lda a:LN_CY1
    sta a:CAR_PY0
    pla
    asl
    asl
    asl
    asl                                 ; the block's first station
@walk:
    .a16
    .i16
    cmp a:CAR_ST
    beq @there
    pha                                 ; [the station walked]
    jsr fgtl_chord
    lda a:CAR_PX0
    clc
    adc a:LN_CX1
    sta a:CAR_PX0
    lda a:CAR_PY0
    clc
    adc a:LN_CY1
    sta a:CAR_PY0
    pla
    inc a
    bra @walk
@there:
    .a16
    .i16
    jsr fgtl_norm
    lda a:LN_CX1
    sta a:CAR_NX
    lda a:LN_CY1
    sta a:CAR_NY
    stz a:CAR_HIT                       ; (found)
    stz a:CAR_SF
    stz a:CAR_LAT
    stz a:CAR_QX
    stz a:CAR_QY
    stz a:CAR_D16                       ; (on the centre line until measured)
    lda #1
    sta a:CAR_LN                        ; (MIDDLE until fgtl_pline says)
    rts

; --- fgtl_pacr: the player's car across the road ------------------------------
; As fgtl_ptrack last measured it (a tick in four). Out: A = CF_D16 of car 0
; (1/16 texel from the centre line, as fgtl_across). In/out A16 I16. Clobbers
; nothing else.
fgtl_pacr:
    .a16
    .i16
    lda a:CAR_D16
    rts

; --- fgtl_pline: the line the player's car is nearest (a pass on it) ---------
; Of the three lines, the one whose offset at its station is nearest the
; player's car across the road (fgtl_pacr): the line a rival passing it
; measures its window against, as it does a rival's own line. Out: A =
; CF_LN of car 0 = that line. In/out A16 I16. Clobbers Y, LN_T0, LN_T1,
; RC_MAG, RC_SGN; X kept.
fgtl_pline:
    .a16
    .i16
    jsr fgtl_pacr
    sta a:LN_T0                         ; across (1/16 texel)
    lda #$7FFF
    sta a:LN_T1                         ; the nearest so far
    phx
    ldy #((FGT_LN_NL - 1) * 2)
@l:
    .a16
    .i16
    lda a:CAR_ST
    clc
    adc a:LB_D, y
    tax
    lda f:FGTL_ST, x                    ; that line's D here (quarter texels)
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    pha                                 ; (int9) through a split: its branch
    lda a:CAR_ST
    jsr fgtl_br
    clc
    adc 1, s
    sta 1, s
    pla
    asl
    asl
    sec
    sbc a:LN_T0
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp a:LN_T1
    bcs @n
    sta a:LN_T1
    tya
    lsr
    sta a:CAR_LN
@n:
    .a16
    .i16
    dey
    dey
    bpl @l
    plx
    lda a:CAR_LN
    rts

; --- fgtl_prel: where the player's car is, seen from follower X -------------
; Its station (fgtl_ptrack) against X's: the run along the road from X to
; it, from four stations behind X to FGT_LN_PSEE ahead (else, or its station
; lost, far). In: X = car * 2. Out: C set = near, and then LN_D1 = how far it is
; along the road from this car (1/4096 station, + ahead: CAR_SF's unit).
; In/out A16 I16. Clobbers A, Y, LN_D1; X kept.
fgtl_prel:
    .a16
    .i16
    lda a:CAR_HIT                       ; (car 0's: its station lost)
    bne @far
    ldy #0
    jsr fgtl_gap                        ; its station less this car's
    clc
    adc #4
    cmp #(4 + FGT_LN_PSEE + 1)
    bcs @far
    sbc #3                              ; (C clear: less 4)
    xba
    and #$FF00
    .repeat 4
        asl                             ; stations * 4096 (signed: -4..7)
    .endrepeat
    clc
    adc a:CAR_SF
    sec
    sbc a:CAR_SF, x                     ; from where this car is in its station
    sta a:LN_D1
    sec
    rts
@far:
    .a16
    .i16
    clc
    rts

; --- fgtl_prelc: ...and across the road (after fgtl_prel, C set) ------------
; Out: LN_D0 = the player's car across the road (1/16 texel from the centre
; line, as fgtl_across: fgtl_pacr). In/out A16 I16. Clobbers A; X, Y kept.
fgtl_prelc:
    .a16
    .i16
    jsr fgtl_pacr
    sta a:LN_D0
    rts

; --- fgtl_pway: is the player's car in follower X's way? (fgtl_seek's) -----
; The rivals see the player's car as they see each other (the owner, round
; 4: they drove into it — the race audit-2 N4): in X's strip of road
; (within FGT_LN_SEP across) and up to FGT_LN_PSEE stations ahead, nearer
; than the nearest rival found (LN_T0) and a car's length ahead or more
; (FGT_LN_PLEN) — or less, straight in front (FGT_LN_PNOSE across) — it is
; followed as a rival would be (within two stations: FL_CLOSE, a little
; under its speed; at two, its speed; further, FL_FAR: a little over it, to
; close in — further than a rival is looked for, since it may be far
; slower than a rival ever is, and a rival brakes for it hard: fgtl_tick);
; and with X
; off its line (pushed, or rejoining), level with it (from FGT_LN_PLEVEL
; behind to two stations ahead) anywhere in the strip X's rejoin crosses —
; from where X is to its line here, FGT_LN_SEP either side — FL_PWAIT:
; fgtl_tick holds its rejoin, at its own speed (no cap: a cap of three
; quarters of the player's slowed a knocked car under its pace, against the
; owner's "continue to accelerate"), until the player is clear (off its
; line: FGT_LN_POFF or more, on a line, not a lane). On its
; line, a player beside it in another strip is not in its way (a rival does
; not lift for a car alongside on a straight). In: X = car * 2, LN_U0Y = X
; across the road, LN_T0 the nearest rival's gap (4: none). Out: C set = the
; player is in the way (CAR_FOL set: car 0); C clear = not (CAR_FOL
; untouched). In/out A16 I16. Clobbers A, Y, LN_T1, LN_H0, LN_H1, LN_D0,
; LN_D1; X kept.
fgtl_pway:
    .a16
    .i16
    lda a:LN_T0                         ; (a rival found a station ahead or
    cmp #2                              ;  nearer, and this car on its line or
    bcs @look                           ;  on a lane: the player's car, a car's
    lda a:CAR_LN, x                     ;  length ahead at least, could not be
    cmp #FGT_LN_NL                      ;  nearer, and the off-line rule is
    bcs @skip                           ;  not a lane's — fgtl_prel is the
    lda a:CAR_LAT, x                    ;  dear part)
    bne @look
@skip:
    .a16
    .i16
    clc
    rts
@look:
    .a16
    .i16
    jsr fgtl_prel
    bcs :+
    rts                                 ; (C clear: far)
:   .a16
    .i16
    lda a:LN_D1                         ; (12 texels behind to FGT_LN_PSEE
    clc                                 ;  stations ahead, or it matters
    adc #FGT_LN_PLEVEL                  ;  neither way)
    cmp #(FGT_LN_PLEVEL + FGT_LN_PSEE * FGT_LN_SF_ONE)
    bcc :+
    clc
    rts
:   .a16
    .i16
    jsr fgtl_prelc
    lda a:LN_D0
    sec
    sbc a:LN_U0Y
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs @off
    ; ---- in this car's strip: a car's length ahead or more, and nearer
    ; than any rival? (beside it — overlapping, a car's length or less ahead
    ; and not straight in front — is not ahead: this car holds its line and
    ; its speed, and the contact pushes them apart; one dropping back from a
    ; player beside it slowed under its pace, against the owner's "continue
    ; to accelerate", the knock test. Straight in front of it — within
    ; FGT_LN_PNOSE across — it is: a rival that held its speed there ran
    ; into a slow player's car from behind in a bend for 186 ticks, the
    ; round-4 race remediation-3's held-car construction)
    lda a:LN_D1
    bpl :+
    clc                                 ; (behind in this strip: the player's
    rts                                 ;  to look at — dropping back in front
:   .a16                                ;  of it held them both down: a jam)
    .i16
    cmp #FGT_LN_PLEN
    bcs @ahead
    lda a:LN_D0                         ; (overlapping: straight in front?)
    sec
    sbc a:LN_U0Y
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_PNOSE
    bcc :+
    jmp @off                            ; (beside it)
:   .a16
    .i16
    lda #(FL_ON | FL_CLOSE)
    jmp @set
@ahead:
    .a16
    .i16
    xba
    and #255
    lsr
    lsr
    lsr
    lsr                                 ; stations ahead (0..FGT_LN_PSEE - 1)
    ldy a:LN_T0                         ; (nearer than any rival: a rival is
    cpy #4                              ;  looked for three stations ahead, the
    bcc :+                              ;  player's car further — it may be far
    ldy #FGT_LN_PSEE                    ;  slower than a rival ever is, even
:   .a16                                ;  stopped, and a rival brakes for it
    .i16                                ;  in time: fgtl_tick)
    sty a:LN_T1
    cmp a:LN_T1
    bcc :+
    jmp @no
:   .a16
    .i16
    pha                                 ; (stopped player: SLOW, it is closed on
    jsr fgtl_pslow                      ;  to FGT_LN_RSTOP stations, not two —
    pla                                 ;  room to go round it: fgtl_round)
    bcc @p2
    cmp #FGT_LN_RSTOP
    bcs :+
    lda #(FL_ON | FL_CLOSE)
    jmp @set
:   .a16
    .i16
    sec
    sbc #FGT_LN_RSTOP
    xba
    ora #FL_ON
    jmp @set
@p2:
    .a16
    .i16
    cmp #2
    bcs :+
    lda #(FL_ON | FL_CLOSE)             ; within two stations: a little under its speed
    jmp @set
:   .a16
    .i16
    dec a                               ; two stations: its speed; further, a
    dec a                               ;  quarter texel a tick over it a
    xba                                 ;  station more (FL_FAR: it closes in
    ora #FL_ON                          ;  to two stations, where a pass on it
    jmp @set                            ;  begins)
@off:
    .a16
    .i16
    ; ---- off its line, the player level with it in the strip it crosses --
    lda a:CAR_LN, x
    cmp #FGT_LN_NL
    bcs @no                             ; (a lane: the start's own rules)
    lda a:CAR_LAT, x
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_POFF
    bcc @no
    lda a:LN_D1
    clc
    adc #FGT_LN_PLEVEL
    cmp #(FGT_LN_PLEVEL + 2 * FGT_LN_SF_ONE)
    bcs @no                             ; (not level)
    lda a:CAR_D16, x                    ; its line here
    sta a:LN_T1
    lda a:LN_U0Y                        ; where it is
    cmp a:LN_T1
    bmi :+                              ; (signed, small: no overflow)
    ldy a:LN_T1                         ; low end in Y, high in LN_T1
    sta a:LN_T1
    bra :++
:   .a16
    .i16
    tay
:   .a16
    .i16
    tya
    sec
    sbc #FGT_LN_SEP
    sta a:LN_H0                         ; the strip it crosses, low...
    lda a:LN_T1
    clc
    adc #FGT_LN_SEP
    sta a:LN_H1                         ; ...and high
    lda a:LN_D0
    sec
    sbc a:LN_H0
    bmi @no                             ; (under it)
    lda a:LN_H1
    sec
    sbc a:LN_D0
    bmi @no                             ; (over it)
    lda #(FL_ON | FL_PWAIT)             ; (it holds its rejoin: fgtl_tick)
@set:
    .a16
    .i16
    sta a:CAR_FOL, x
    sec
    rts
@no:
    .a16
    .i16
    clc
    rts

; --- fgtl_pstrip: is the player's car in the strip at offset A beside X? ----
; (fgtl_clear's test for the player: within FGT_LN_SEP of that offset, from
; three stations behind X to five ahead.) Asked before a car cuts back to its
; own line after a pass (it cut in on the player's car: N4). In: A = the
; offset (1/16 texel), X = car * 2. Out: C set = the player is there.
; In/out A16 I16. Clobbers A, Y, LN_T1, LN_D0, LN_D1; X kept.
fgtl_pstrip:
    .a16
    .i16
    sta a:LN_T1
    jsr fgtl_prel
    bcc @no
    lda a:LN_D1
    clc
    adc #(3 * FGT_LN_SF_ONE)
    cmp #(8 * FGT_LN_SF_ONE)
    bcs @no                             ; (not from 3 behind to 5 ahead)
    jsr fgtl_prelc
    lda a:LN_D0
    sec
    sbc a:LN_T1
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs @no
    sec
    rts
@no:
    .a16
    .i16
    clc
    rts

; =============================================================================
; (stopped player) going round the player's car when it is stopped or crawling
; =============================================================================
; The owner: "Regarding stopped players, that's a bug. We have passing
; patterns, use them." A rival caught behind the player's car stopped on the
; road (spun, parked, across it) followed it to two stations behind at its
; speed, 0, and the pass on it (fgtl_pass @pl) never ran: it asked for the
; let-by's patience and a passing window, then began a change of line on the
; FIRM curve (256 texels for 16 across) two stations behind it — the move
; runs on the car's own travel, the car followed the player's car still in
; the strip it was leaving at 0, and the move never moved. The cars behind
; followed it at 0 too (ROOKIE CUP 2: three rivals stopped behind it). Now a
; player's car SLOW beside this car's pace (fgtl_pslow) is closed on to
; FGT_LN_RSTOP stations, and gone round at once (fgtl_round): onto the line
; or lane — and up to FGT_LN_RMAX off it — that is FGT_LN_SEP or more across
; from it where it is, on this car's side of it, on a swerve short enough to
; be across before the boxes could meet; held there beside it (fgtl_tick,
; and looking at the strip it goes to: fgtl_rway); four stations by, home as
; any pass goes home. No other rule changes: a player's car at a quarter of
; a rival's pace or over is passed by the let-by's rule as before.

; --- fgtl_pslow: is the player's car slow beside follower X? ----------------
; Its speed under a quarter of X's pace (CAR_TGTE), X on a line (on a lane —
; the start — the start's own rules: the grid is at rest). In: X = car * 2.
; Out: C set = slow. In/out A16 I16. Clobbers A; X, Y kept.
fgtl_pslow:
    .a16
    .i16
    lda a:CAR_LN, x
    cmp #FGT_LN_NL
    bcs :+                              ; (a lane: not slow)
    lda a:CAR_SPD                       ; (8.8 under 8 texels a tick: x 4 fits)
    asl
    asl
    cmp a:CAR_TGTE, x
    bcs :+
    sec                                 ; (four times its speed under the pace)
    rts
:   .a16
    .i16
    clc
    rts

; --- fgtl_rnow: is follower X going round the player's car, not yet by? -----
; Out: Z set = it is (CAR_PASS's round, not home, dropping back or dropped
; back). In/out A16 I16. Clobbers A; X, Y kept.
fgtl_rnow:
    .a16
    .i16
    lda a:CAR_PASS, x
    and #(PS_ROUND | PS_HOME | PS_YIELD | PS_BACK)
    cmp #PS_ROUND
    rts

; --- fgtl_re: the offset a car going round holds off its line or lane -------
; (CF_PGAP's high byte, signed quarter texels.) In: X = car * 2. Out: A =
; it, 1/16 texel. In/out A16 I16. Clobbers nothing else.
fgtl_re:
    .a16
    .i16
    lda a:CAR_PGAP, x
    xba
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    asl
    asl
    rts

; --- fgtl_roff: the offset a change of line going round ends at -------------
; Going round (fgtl_rnow) on its change of line (CAR_MFROM): its offset off
; the new line, 8.8 (the move ends there, not on the line: fgtl_maneuver);
; else 0. In: X = car * 2. Out: A, Z from it. In/out A16 I16. Clobbers
; nothing else.
fgtl_roff:
    .a16
    .i16
    lda a:CAR_MFROM, x
    beq @z
    jsr fgtl_rnow
    bne @no
    jsr fgtl_re
    .repeat 4
        asl                             ; 1/16 texel -> 8.8
    .endrepeat
    rts
@no:
    .a16
    .i16
    lda #0
@z:
    .a16
    .i16
    rts

; --- fgtl_rhold: going round, held at its offset beside the player's car? ---
; (fgtl_tick, a follower off its line and free of contact.) Going round
; (fgtl_rnow) at the very offset its change of line ended at: it holds it,
; and on its turn the pass looks at whether it is by (fgtl_pass @passing:
; four stations clear, home). In: X = car * 2, RC_T = f. Out: C clear = not
; held (it rejoins as any car does); C set and Z set = held, Z clear = to
; rejoin (home, or giving up). In/out A16 I16. Clobbers fgtl_pass's; X kept.
fgtl_rhold:
    .a16
    .i16
    jsr fgtl_rnow
    bne @no
    jsr fgtl_re
    .repeat 4
        asl
    .endrepeat
    cmp a:CAR_LAT, x
    bne @no                             ; (pushed off it: a rejoin)
    txa
    lsr
    clc
    adc z:US_TICKS
    and #3
    bne @held                           ; (not its turn)
    jsr fgtl_pass
    jsr fgtl_rnow
    beq @held                           ; (not by yet)
    lda a:CAR_LAT, x
    beq @held                           ; (nothing to rejoin)
    lda #1
    sec
    rts
@held:
    .a16
    .i16
    lda #0
    sec
    rts
@no:
    .a16
    .i16
    clc
    rts

; --- fgtl_rway: going round, the strip it looks for the player's car in ----
; A car going round the player's car looks at the strip it is going to —
; its line and its offset where the player's car is (fgtl_dpl: the way round
; was chosen FGT_LN_SEP from it there; the line may move between) — not the
; one it is leaving: following the player's car there at its speed, 0, it
; never left it. In: X = car * 2, LN_U0Y = X across the road. Out: LN_U0Y,
; for fgtl_pway. In/out A16 I16. Clobbers A, Y; X kept.
fgtl_rway:
    .a16
    .i16
    jsr fgtl_rnow
    bne :+
    lda a:CAR_LN, x
    jsr fgtl_dpl
    sta a:LN_U0Y
    jsr fgtl_re
    clc
    adc a:LN_U0Y
    sta a:LN_U0Y
:   .a16
    .i16
    rts

; --- fgtl_dpl: line or lane A's offset at the player's car's station --------
; (The byte, through a split with the branch on its side: fgtl_dread's, at
; car 0's tracked station.) In: A = the line. Out: A = 1/16 texel. In/out
; A16 I16. Clobbers Y; X kept.
; WIDTH-RISK: one word pushed and pulled (A16 throughout).
fgtl_dpl:
    .a16
    .i16
    asl
    tay
    lda a:LB_D, y
    clc
    adc a:CAR_ST
    phx
    tax
    lda f:FGTL_ST, x
    plx
    and #255
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    pha
    lda a:CAR_ST
    jsr fgtl_br
    clc
    adc 1, s
    sta 1, s
    pla
    asl
    asl
    rts

; (stopped player) the way round is cold — a car meets a stopped player's
; car seldom — so it is far code (ROM0 has no room for it: design.md
; section 3), entered by jsl, back into $80 through the thunks below.
.pushseg
.segment "FARCODE"
; --- fgtl_froad: is the road there, across from car Y? ----------------------
; The floor (the world in ROM, through the circuit's surface table, as
; fgtr_surface reads it) at A and A -+ 5 texels across from car Y's point
; along its right of travel (CF_NX / CF_NY at its station): road, kerb,
; start or paint all three. Asked only when a way round sits further off a
; line or lane than the bake's own margin (fgtl_round). In: Y = car * 2, A =
; 1/16 texel (|A| under 40 texels). Out: C set = road. In/out A16 I16.
; Clobbers A, Y, RC_MAG, RC_SGN; X and RC_PTR kept.
; WIDTH-RISK: words pushed and pulled in A16 on every path (the offset, the
; car, RC_PTR's two words; @pt's own one), the A8 window in fgtl_fsurf.
fgtl_froad:
    .a16
    .i16
    phx
    pha                                 ; [the offset]
    lda z:RC_PTR
    pha
    lda z:RC_PTR + 1
    pha
    tyx                                 ; X = the car whose point
    lda #.loword(-5 * 16)
    jsr @pt
    bcc @out
    lda #0
    jsr @pt
    bcc @out
    lda #(5 * 16)
    jsr @pt
@out:
    .a16
    .i16
    pla                                 ; (C kept)
    sta z:RC_PTR + 1
    pla
    sta z:RC_PTR
    pla
    plx
    rts
@pt:                                    ; A + the offset ([7, s]): road?
    .a16
    .i16
    clc
    adc 7, s
    .repeat 2
        cmp #$8000
        ror                             ; quarter texels
    .endrepeat
    pha                                 ; [d]
    ldy a:CAR_NX, x
    jsr fgtl_dnf                        ; across, on x (1/16 texel)
    .repeat 4
        cmp #$8000
        ror
    .endrepeat
    clc
    adc a:CAR_X, x
    pha                                 ; [x]
    lda 3, s
    ldy a:CAR_NY, x
    jsr fgtl_dnf
    .repeat 4
        cmp #$8000
        ror
    .endrepeat
    clc
    adc a:CAR_Y, x
    tay
    pla                                 ; x
    jsr fgtl_fsurf
    ply                                 ; ([d])
    cmp #SURF_GRASS
    bcc @road                           ; (road, kerb)
    cmp #SURF_START
    bcc @off                            ; (grass, sand, wall)
    cmp #SURF_DIRT
    beq @off                            ; (dirt: not for a way round)
    cmp #SURF_WATER
    beq @off                            ; (new tracks: nor water — phase 2; a
                                        ;  cone and the cells round it are road
                                        ;  to a rival, as to its physics)
@road:
    .a16
    .i16
    sec
    rts
@off:
    .a16
    .i16
    clc
    rts

; --- fgtl_dnf: fgtl_dn, in the far bank (int23) ------------------------------
; The same code, called by jsr from fgtl_froad (six a floor read: the thunk's
; jsl / rtl on each was an eighth of the way round's floor cost). In / out /
; clobbers as fgtl_dn.
; WIDTH-RISK: one A8 window for the multiplier ports (a balanced sep/rep).
fgtl_dnf:
    .a16
    .i16
    stz z:RC_SGN
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    inc z:RC_SGN
:   .a16
    .i16
    sta z:RC_MAG                        ; |d|
    tya
    cmp #$8000
    bcc :+
    eor #$FFFF
    inc a
    dec z:RC_SGN                        ; (odd = negative either way)
:   .a16
    .i16
    cmp #256
    bcc :+
    lda z:RC_MAG                        ; |n| = 1.0: |d| quarter texels
    asl
    asl
    bra @sign
:   .a16
    .i16
    sep #$20
    .a8
    sta a:$4202                         ; |n|
    lda z:RC_MAG
    sta a:$4203                         ; * |d|
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    .repeat 6
        lsr
    .endrepeat
@sign:
    .a16
    .i16
    tay
    lda z:RC_SGN
    and #1
    beq :+
    tya
    eor #$FFFF
    inc a
    rts
:   .a16
    .i16
    tya
    rts

; --- fgtl_fsurf: the surface table's code at world texel (A, Y) ------------
; fgtr_surface's read (the world in ROM, the circuit's surface table), at a
; point rather than a car. In: A = x, Y = y (texels). Out: A = the code.
; In/out A16 I16. Clobbers Y, RC_PTR; X kept.
; WIDTH-RISK: one A8 window for the bank byte and the tile fetch, a balanced
; sep/rep; two words pushed and pulled (A16, I16), the tile masked to a byte
; in A16 before it is an index.
fgtl_fsurf:
    .a16
    .i16
    phy                                 ; [y]
    lsr
    lsr
    lsr
    and #((1 << 9) - 1)
    pha                                 ; [tile x]
    lda 3, s
    lsr
    lsr
    lsr
    and #((1 << 9) - 1)
    pha                                 ; [tile y]
    and #63
    xba
    asl                                 ; * 512: its row inside the window
    clc
    adc 3, s
    clc
    adc z:FGT_WBASE                     ; (revisits) the layout's window address
    sta z:RC_PTR
    pla
    .repeat 6
        lsr
    .endrepeat
    clc
    adc z:FGT_WBANK                     ; ...and its first chunk bank
    sep #$20
    .a8
    sta z:RC_PTR + 2
    lda [<RC_PTR]
    rep #$20
    .a16
    and #255
    clc
    adc z:RC_SURFB
    phx
    tax
    lda f:fgt_surfaces_bin, x
    plx
    and #255
    ply
    ply
    rts

; --- fgtl_round: go round the player's car, slow in X's strip ahead ---------
; (fgtl_pass @pl, the player's car slow: fgtl_pslow.) How far it is ahead
; (fgtl_prel): FGT_LN_RLONG or more, the 64-texel swerve; FGT_LN_RNEAR, the
; 32-texel one (a car that pulls 14 texels across in a swerve of R is across
; once it has run 0.64 R, and boxes meet 13 texels along at the most on a
; diagonal road); nearer, none (it waits: a car already that near is
; followed). Of the three lines and two lanes, not its own and not across a
; split's island (fgtl_xok): where the player's car is (fgtl_dpl, fgtl_pacr
; p), the offset q on the line's side of p that is FGT_LN_SEP from p (and
; FGT_LN_RMARG more if the player's car is rolling: FGT_LN_RROLL) —
; the line itself, or up to FGT_LN_RMAX off it toward that side — on this
; car's side of p (or either, straight behind it: FGT_LN_RSIDE), its strip
; clear beside this car (fgtl_clear); of those, the one nearest its line or
; lane. Then the pass (PS_ON | PS_ROUND, car 0; the offset in CF_PGAP's high
; byte, the gap low) onto that line (fgtl_switch; fgtl_rejoin's swerve,
; fgtl_maneuver ending at the offset). None: it follows, as it did.
; In: X = car * 2, on its line, the player's car in its strip ahead and slow.
; Out (int22): C set = it goes round (CAR_PASS, the switch, the swerve set);
; C clear = not (nothing changed).
; In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1, LN_H0, LN_H1, LN_CX0, LN_CX1,
; LN_CY0, LN_CY1, LN_CAR, LN_U1X, LN_U1Y, LN_D0, LN_D1, RC_MAG, RC_SGN, and (int23)
; the search's own words (US_RCLR, US_RLQ, US_RLD, US_RCC, US_RCE, US_RCN); sets
; US_RLAST when it searches and this car's US_RNEXT when it finds nothing; X
; kept.
; WIDTH-RISK: the line being looked at is pushed and pulled once a candidate
; (A16 throughout, I16: phy / ply, two bytes each).
fgtl_round_far:
    .a16
    .i16
    jsl fgtl_prel_l
    bcs :+
    rtl
:   .a16
    .i16
    lda a:CAR_D16
    sta a:LN_H0                         ; p: the player's car across
    txy
    jsl fgtl_across_l
    sec
    sbc a:LN_H0
    sta a:LN_H1                         ; this car less p
    stz a:LN_CY1                        ; the swerve: 64 texels (0), 32 or 16
    lda a:LN_D1
    cmp #FGT_LN_RLONG
    bcs @swv
    ldy #PS_RSHORT
    cmp #FGT_LN_RNEAR
    bcs @short
    ; ---- (int22) nearer: the 16-texel swerve, from FGT_LN_RTINY less half
    ; of how far across of it this car is (pulling away from it, on its own
    ; side: FGT_LN_RSIDE or more). A rival that stopped nearer than
    ; FGT_LN_RNEAR behind it (the player's car stopping in front of it from
    ; speed) waited there for the race, and the field queued behind it
    ; (ROOKIE CUP 1, 18 texels behind and 8 across: the int21 audit-1 A1-1)
    lda a:LN_H1
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_RSIDE
    bcs :+
    lda #FGT_LN_RTINYS                  ; (straight behind: either side)
    bra @tth
:   .a16
    .i16
    cmp #FGT_LN_RTA
    bcc :+
    lda #FGT_LN_RTA
:   .a16
    .i16
    .repeat 3
        asl                             ; |across| / 2, 1/4096 station
    .endrepeat
    eor #$FFFF
    sec
    adc #FGT_LN_RTINY
@tth:
    .a16
    .i16
    cmp a:LN_D1
    beq :+
    bcc :+
    lda a:CAR_SPD, x                    ; (int23) nearer: at rest, the 8-texel
    cmp #FGT_LN_RREST                   ;  swerve from FGT_LN_RSNAP (named
    bcs @near                           ;  labels here: between a `bcc :+`
    lda a:LN_D1                         ;  and its target)
    cmp #FGT_LN_RSNAP
    bcc @near
    ldy #PS_RSNAP
    bra @short
@near:
    .a16
    .i16
    clc
    rtl                                 ; (too near even for that: it waits)
:   .a16
    .i16
    ldy #PS_RTINY
@short:
    .a16
    .i16
    sty a:LN_CY1
@swv:
    .a16
    .i16
    ; ---- (int23) the search's cost bounded by the tick (the same on either
    ; console): none if any car searched this tick or the last, none for
    ; FGT_LN_RCOOL ticks after this car's own found nothing — it follows the
    ; player's car as it did, and asks again on a later turn
    lda z:US_TICKS
    sec
    sbc a:US_RLAST
    cmp #FGT_LN_RGATE
    bcs @gate
    clc
    rtl                                 ; (another search this tick or the last)
@gate:
    .a16
    .i16
    lda a:US_RNEXT, x                   ; (its next search, less now, less 1:
    sec                                 ;  0..FGT_LN_RCOOL - 1 while it waits;
    sbc z:US_TICKS                      ;  a stamp older than that, any other)
    dec a
    cmp #FGT_LN_RCOOL
    bcs @cool
    clc
    rtl                                 ; (its own found nothing a moment ago)
@cool:
    .a16
    .i16
    lda z:US_TICKS
    sta a:US_RLAST
    jsr fgtl_rclr0                      ; the cars whose strips it may not take
    jsr fgtl_rln0                       ; ...and each line's offset at the car
    lda a:LN_H1                         ; (int22) the side it looks on: its own
    sta a:LN_U1X                        ;  (0 below: either)
    lda #$7FFF
    sta a:LN_CY0                        ; the least offset so far
    lda #FGT_LN_SEP                     ; how far from p: FGT_LN_SEP, and
    ldy a:CAR_SPD                       ;  FGT_LN_RMARG more with it rolling
    cpy #FGT_LN_RROLL                   ;  (a crawling car drifts across while
    bcc :+                              ;  it is passed: on NEON HARBOR's S
    adc #(FGT_LN_RMARG - 1)             ;  from INSIDE a rival followed it 23 s)
:   .a16
    .i16
    sta a:LN_U0Y                        ; (C set: the - 1)
    ldy #0
@k:
    .a16
    .i16
    ; ---- (int23) this look's ways: each line and lane on each side it looks
    ; on (q0 - p: fgtl_rln0's), E off the line, those no further off it than
    ; the floor could allow kept (US_RCE / US_RCN) — then tried nearest their
    ; line first (@pick), the first whose strip and floor are clear taken.
    ; int22 tried them in the lines' order and kept the nearest, reading the
    ; floor at each (a PRO TROPHY 1 spin: eight floor reads for one way
    ; round); the way chosen is the same (two as near: the earlier, as before)
    stz a:US_RCC
@kl0:
    .a16
    .i16
    phy
    tya
    asl
    tay
    lda a:US_RLQ, y
    ply
    cmp #FGT_LN_RNONE
    beq @nk                             ; (across a split's island)
    sta a:LN_T0                         ; q0 - p
    ; ---- this line, to the right of the player's car: SEP right of p (the
    ; line itself if it is further) — not with this car well to its left
    lda a:LN_U1X
    cmp #.loword(-FGT_LN_RSIDE)
    bmi @kl
    lda a:LN_U0Y
    sec
    sbc a:LN_T0
    bpl @kr
    lda #0
@kr:
    .a16
    .i16
    jsr @add                            ; E (+)
@kl:
    .a16
    .i16
    ; ---- ...and to its left: SEP left of p
    lda a:LN_U1X
    cmp #FGT_LN_RSIDE
    bpl @nk
    lda #0
    sec
    sbc a:LN_U0Y
    sec
    sbc a:LN_T0
    bmi @kq
    lda #0
@kq:
    .a16
    .i16
    jsr @add                            ; E (-)
@nk:
    .a16
    .i16
    iny
    cpy #FGT_LN_NLL
    bcc @kl0
    ; ---- the ways in order, nearest their line first (US_RCN is kept in
    ; that order as they are found: @add) — the first taken
    stz a:LN_U1Y                        ; (the next to try, bytes)
@pick:
    .a16
    .i16
    lda a:LN_U1Y
    cmp a:US_RCC
    bcc :+
    jmp @look2                          ; (none left: this look found none)
:   .a16
    .i16
    phx
    tax
    inx
    inx
    stx a:LN_U1Y
    dex
    dex
    lda a:US_RCN, x                     ; |E| * 8 + the line
    pha
    and #7
    tay                                 ; the line
    pla
    lsr
    lsr
    lsr
    sta a:LN_CX0                        ; |E|
    lda a:US_RCE, x
    plx
    sta a:LN_T1                         ; E
    jsr @try
    bcc @pick                           ; (refused there: the next nearest)
    jmp @found
@add:
    .a16
    .i16
    ; ---- a way: line Y, E (A) off it — kept if no further off than the
    ; floor could allow (FGT_LN_RFAR), in its place in US_RCE / US_RCN by
    ; |E| * 8 + the line (no two the same: one line's two sides are never as
    ; near — E is 0 on one side only): the nearest first, of two as near the
    ; earlier line, as int22's look in the lines' order kept. X, Y kept
    sta a:LN_T1                         ; E
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #(FGT_LN_RFAR + 1)
    bcs @ax
    asl
    asl
    asl
    sta a:LN_CX0                        ; (|E| * 8)
    tya
    ora a:LN_CX0
    sta a:LN_CX0                        ; its key
    phx
    ldx a:US_RCC
@ai:
    .a16
    .i16
    cpx #0
    beq @ap
    lda a:US_RCN - 2, x                 ; (the one before it: nearer? then
    cmp a:LN_CX0                        ;  here)
    bcc @ap
    sta a:US_RCN, x                     ; (no: it moves up one)
    lda a:US_RCE - 2, x
    sta a:US_RCE, x
    dex
    dex
    bra @ai
@ap:
    .a16
    .i16
    lda a:LN_CX0
    sta a:US_RCN, x
    lda a:LN_T1
    sta a:US_RCE, x
    lda a:US_RCC
    inc a
    inc a
    sta a:US_RCC
    plx
@ax:
    .a16
    .i16
    rts
@try:
    .a16
    .i16
    ; ---- line Y, offset E (LN_T1; |E| LN_CX0) off it: its strip clear beside
    ; this car, and the floor road there where it is further off its line or
    ; lane than the bake's margin. Out: C set = taken (LN_D0 E, LN_CX1 the
    ; line, LN_CY0 |E|); C clear = refused
    phy
    tya
    asl
    tay
    lda a:US_RLQ, y                     ; q0 - p
    ply
    clc
    adc a:LN_T1
    pha                                 ; [q - p]
    lda a:LN_T1
    pha                                 ; [E]
    phy                                 ; [the line]
    jsr fgtl_rdat                       ; the line where this car is, and E
    clc
    adc 3, s
    pha                                 ; [q here]
    jsr fgtl_clearr                     ; its strip clear beside this car? (int23:
    bcc @fno                            ;  first — the gathered cars, a few compares)
    lda a:LN_CX0                        ; (further off its line or lane than
    cmp #(FGT_LN_RMAX + 1)              ;  the bake's six texels of road: the
    bcc @fok                            ;  floor itself, here and there)
    lda a:LN_H1
    clc
    adc a:LN_H0                         ; this car across
    eor #$FFFF
    sec
    adc 1, s                            ; q here less it
    txy
    jsr fgtl_froad
    bcc @fno
    lda 7, s                            ; q less p, at the player's car
    ldy #0
    jsr fgtl_froad
    bcc @fno
@fok:
    .a16
    .i16
    pla                                 ; ([q here])
    ply
    pla
    sta a:LN_D0                         ; the way: its E, line, |E|
    pla
    sty a:LN_CX1
    lda a:LN_CX0
    sta a:LN_CY0
    sec
    rts
@fno:
    .a16
    .i16
    pla
    ply
    pla
    pla
    clc
    rts
@look2:
    .a16
    .i16
    ; ---- (int22) nowhere on its own side: the other side too, crossing
    ; behind the player's car — from FGT_LN_RCROSS behind it on the 64-texel
    ; swerve, from FGT_LN_RNEAR on the 32, from FGT_LN_RCROSST on the 16. A rival
    ; on WIDE with the car stopped a few texels inside it, and the road beyond
    ; WIDE too narrow for the way round, waited for the race though INSIDE's
    ; side was free (ROOKIE CUP 1: the int21 audit-1 A1-1's "try the other
    ; side")
    ; (int23) ...the side the first look did not try, only: every way round
    ; on the side it did try was refused there, and is refused again (the
    ; same strips, the same floor), so the second look is the first's other
    ; half — the same way found, at a third of int22's cost when there is none
    lda a:LN_U1X
    cmp #FGT_LN_RX2R
    beq @none                           ; (the second look done)
    cmp #FGT_LN_RX2L
    beq @none
    ldy #FGT_LN_RX2L                    ; (only its right looked at: the left)
    cmp #FGT_LN_RSIDE
    bpl @x2
    ldy #FGT_LN_RX2R                    ; (only its left: the right)
    cmp #.loword(-FGT_LN_RSIDE)
    bmi @x2
    bra @none                           ; (both sides looked at already)
@x2:
    .a16
    .i16
    sty a:LN_U1X
    lda a:LN_D1
    ldy #0                              ; (the 64-texel swerve)
    cmp #FGT_LN_RCROSS
    bcs @xs
    ldy #PS_RSHORT                      ; (the 32)
    cmp #FGT_LN_RNEAR
    bcs @xs
    ldy #PS_RTINY                       ; (the 16)
    cmp #FGT_LN_RCROSST
    bcs @xs
    ldy #PS_RSNAP                       ; (int23: at rest, the 8)
    cmp #FGT_LN_RSNAP
    bcc @none
    lda a:CAR_SPD, x
    cmp #FGT_LN_RREST
    bcs @none
@xs:
    .a16
    .i16
    sty a:LN_CY1
    ldy #0
    jmp @k
@none:
    .a16
    .i16
    lda z:US_TICKS                      ; (int23) not again for FGT_LN_RCOOL
    clc
    adc #FGT_LN_RCOOL
    sta a:US_RNEXT, x
    clc
    rtl                                 ; (nowhere to go round: it follows)
@found:
    .a16
    .i16
    ldy #0
    jsl fgtl_gap_l                        ; (the gap, for the pass's gain check)
    and #255
    sta a:LN_T0
    lda a:LN_D0                         ; E in quarter texels, CF_PGAP's high
    bmi @eq                             ;  byte (arithmetic: 1/16 -> 1/4),
    clc                                 ;  rounded away from the player's car
    adc #3                              ;  (int22: to the right, down by up to
@eq:                                    ;  3/16 it sat inside its strip and
    .a16                                ;  followed it at 0 — ROOKIE CUP 1)
    .i16
    .repeat 2
        cmp #$8000
        ror
    .endrepeat
    xba
    and #$FF00
    ora a:LN_T0
    sta a:CAR_PGAP, x
    stz a:CAR_FOL, x
    stz a:CAR_HELD, x
    lda a:LN_CY1
    ora #(PS_ON | PS_ROUND)             ; (car 0: no PS_CAR bits)
    sta a:CAR_PASS, x
    lda a:LN_CX1
    jsl fgtl_switch_l
    jsl fgtl_rejoin_l                   ; (the swerve, though the line be its
    sec                                 ;  own: no offset to rejoin from yet)
    rtl                                 ; (C set: it goes round, int22)

; --- fgtl_rln0: each line and lane at the player's car, for one search -----
; (int23) What the way round's first look and its second both read of each of
; the three lines and two lanes, worked out once a search (int22 worked it out
; on each look, and each way's offset at this car for each side): US_RLQ[i] =
; line i at the player's car less p (LN_H0; fgtl_dpl), or FGT_LN_RNONE where
; this car may not go to it (across a split's island: fgtl_xok); US_RLD[i] =
; FGT_LN_RNONE, line i at this car not yet read (fgtl_rdat). In: X = car * 2,
; LN_H0. In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1; X kept.
; WIDTH-RISK: the line pushed and pulled once a pass (A16 / I16, a word).
fgtl_rln0:
    .a16
    .i16
    ldy #0
@k:
    .a16
    .i16
    phy                                 ; [the line]
    tya
    jsl fgtl_xok_l
    lda #FGT_LN_RNONE
    bcc @st                             ; (across the island: none)
    lda 1, s
    jsl fgtl_dpl_l
    sec
    sbc a:LN_H0
@st:
    .a16
    .i16
    sta a:LN_T0
    lda 1, s
    asl
    tay
    lda a:LN_T0
    sta a:US_RLQ, y
    lda #FGT_LN_RNONE
    sta a:US_RLD, y
    ply
    iny
    cpy #FGT_LN_NLL
    bcc @k
    rts

; --- fgtl_rdat: line Y where this car is (fgtl_dat), once a search ---------
; (int23) A way's offset at this car is its line's there plus E: the line's
; is the same for both sides of it and both looks — read once (US_RLD, set
; to FGT_LN_RNONE by fgtl_rln0). In: Y = the line, X = car * 2, RC_T. Out: A
; = fgtl_dat's. In/out A16 I16. Clobbers fgtl_dat's (LN_T0, LN_T1) the first
; time; X, Y kept. WIDTH-RISK: two words pushed and pulled (A16 / I16).
fgtl_rdat:
    .a16
    .i16
    phy                                 ; [the line]
    tya
    asl
    tay
    lda a:US_RLD, y
    cmp #FGT_LN_RNONE
    bne @have
    phy                                 ; [the line * 2]
    tya
    lsr
    jsl fgtl_dat_l
    ply
    sta a:US_RLD, y
@have:
    .a16
    .i16
    ply                                 ; (the line; A kept)
    rts

; --- fgtl_rclr0: the cars whose strip a way round may not take --------------
; (int22's fgtl_clearr, int23: gathered once a search into US_RCLR, not again
; for each of the up to ten ways it looks at — the search's strips cost four
; compares each.) Every other rival from three stations behind this car to
; five ahead, but not one a station or more behind it and under FGT_LN_RSLOW
; (the queue behind the stopped car: it can stop for a car pulling out in
; front of it), nor one a station or more ahead going round the player's car
; too (it leads the way, followed there as any car ahead: the second of two
; rivals at rest behind it waited 15 s for the first's strip to clear). Two
; rivals at rest behind the player's car on ROOKIE CUP 1, the one behind in
; the other's way round and following it, waited for each other for the race
; (the int21 audit-1 A1-1). In: X = car * 2. Out: US_RCLR = the bytes used
; (0..8), then each such car's offset across (fgtl_across, 1/16 texel).
; In/out A16 I16. Clobbers A, Y, LN_CAR; X kept.
fgtl_rclr0:
    .a16
    .i16
    stz a:US_RCLR
    stx a:LN_CAR
    ldy #2
@k:
    .a16
    .i16
    cpy a:LN_CAR
    beq @nk
    jsl fgtl_gap_l
    clc
    adc #3
    cmp #(3 + 5 + 1)
    bcs @nk                             ; (not from three behind to five ahead)
    cmp #3
    bcc @bh
    cmp #4
    bcc @in                             ; (level with it)
    lda a:CAR_PASS, y                   ; (ahead of it and going round the
    and #(PS_ROUND | PS_HOME | PS_YIELD | PS_BACK)  ; player's car too: it leads
    cmp #PS_ROUND                       ;  the way, and this car follows it
    beq @nk                             ;  there — fgtl_seek)
    bra @in
@bh:
    .a16
    .i16
    lda a:CAR_SPD, y
    cmp #FGT_LN_RSLOW
    bcc @nk                             ; (behind it and slow: the queue)
@in:
    .a16
    .i16
    jsl fgtl_across_l
    phx
    ldx a:US_RCLR
    inx
    inx
    stx a:US_RCLR
    sta a:US_RCLR, x                    ; (the words after the count)
    plx
@nk:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @k
    rts

; --- fgtl_clearr: is the strip at offset A free for a way round? ----------
; No car fgtl_rclr0 gathered for this search within FGT_LN_SEP of it. In: A =
; the offset (1/16 texel), US_RCLR (this search's). Out: C set = clear. In/out
; A16 I16. Clobbers A, LN_T0; X, Y kept.
fgtl_clearr:
    .a16
    .i16
    sta a:LN_T0
    phx
    ldx a:US_RCLR
    beq @clear
@k:
    .a16
    .i16
    lda a:US_RCLR, x
    sec
    sbc a:LN_T0
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcc @in
    dex
    dex
    bne @k
@clear:
    .a16
    .i16
    plx
    sec
    rts
@in:
    .a16
    .i16
    plx
    clc                                 ; (someone there)
    rts

; --- fgtl_rbusy_far: a car busy with a move, held by the slow player's car --
; (int22) A car in a change of line (home after a pass, a merge) or in a pass
; on another rival follows whoever is in its way on its turn (fgtl_seek) —
; the player's car, stopped, too: at its speed, 0, and the move, which runs
; on the car's travel, never ran (ROOKIE CUP 1: a rival on its way home from
; a pass stopped 75 texels behind it, and the field queued behind that one:
; the int21 audit-1 A1-1). Following the player's car slow (fgtl_pslow): it
; goes round it now (fgtl_round_far, from where it is: the switch takes its
; offset with it), the move it was making dropped. And a car going round it
; already that finds it in the strip it is going to — the player's car moved
; across since the way was chosen (pushed, or steered at a crawl) — follows
; it there at 0: it chooses the way round again from where both are now.
; In: X = car * 2, after fgtl_seek. Out: C set = it began to go round (a new
; way). In/out A16 I16. Clobbers fgtl_round_far's; X kept.
fgtl_rbusy_far:
    .a16
    .i16
    lda a:CAR_FOL, x
    and #(FL_PWAIT + 15)
    cmp #FL_ON
    bne @no                             ; (not the player's car it follows)
    jsl fgtl_pslow_l
    bcs @go
    lda a:CAR_PASS, x                   ; (pslow: not on a lane — the start's
    and #(PS_ROUND | PS_HOME | PS_YIELD | PS_BACK)  ; rules — but a car going
    cmp #PS_ROUND                       ;  round it on a lane is not starting:
    bne @no                             ;  slow by the same measure there)
    lda a:CAR_SPD
    asl
    asl
    cmp a:CAR_TGTE, x
    bcs @no
@go:
    .a16
    .i16
    jml fgtl_round_far                  ; (its C: a way round taken)
@no:
    .a16
    .i16
    clc
    rtl

.popseg

; --- the far code's thunks into $80 (fgtl_round_far and its own) -----------
; name_l: jsr name / rtl, the same registers and widths in and out.
; In/out A16 I16.
fgtl_prel_l:
    .a16
    .i16
    jsr fgtl_prel
    rtl
fgtl_across_l:
    .a16
    .i16
    jsr fgtl_across
    rtl
fgtl_xok_l:
    .a16
    .i16
    jsr fgtl_xok
    rtl
fgtl_dpl_l:
    .a16
    .i16
    jsr fgtl_dpl
    rtl
fgtl_dat_l:
    .a16
    .i16
    jsr fgtl_dat
    rtl
fgtl_pslow_l:
    .a16
    .i16
    jsr fgtl_pslow
    rtl
fgtl_gap_l:
    .a16
    .i16
    jsr fgtl_gap
    rtl
fgtl_switch_l:
    .a16
    .i16
    jsr fgtl_switch
    rtl
fgtl_rejoin_l:
    .a16
    .i16
    jsr fgtl_rejoin
    rtl


; --- fgtl_round: its entry in $80 (the body is far: fgtl_round_far) --------
; In/out as fgtl_round_far. A16 I16.
fgtl_round:
    .a16
    .i16
    jsl fgtl_round_far
    rts

; --- fgtl_rbusy: its entry in $80 (the body is far: fgtl_rbusy_far) --------
; In/out as fgtl_rbusy_far. A16 I16.
fgtl_rbusy:
    .a16
    .i16
    jsl fgtl_rbusy_far
    rts

; --- fgtl_meas: the car directly ahead, and this car's pace over it ---------
; The owner: rivals "pass each other when needed" — a car GENUINELY quicker
; than the one it is held behind. The pass rule's "quicker" is at one place
; (fgtl_here), and a car quicker in one bend and slower down the straight
; after it asked to be let by (the round-4 race audit-2 N3: 2.9 % slower a
; lap, it made the car ahead lift for 19 s). So every other turn a car measures its
; pace against the car directly ahead of it — the nearest car 0..
; FGT_LN_MEAS stations ahead on the lap, whatever its strip (CF_PCAR), the
; player's car too (on its station: fgtl_ptrack; CF_PCAR 1) — at the place
; it is (this car's pace less that car's pace here, fgtl_here; the player's
; car has no pace: its speed; held to +-127): CF_PACC += d - CF_PACC / 128,
; a running mean over the road
; it covers 128 measures (every other turn: 17 s) deep, 128 times d's mean. A new car ahead
; starts it again (and the turns held up, CF_HELD); nobody: 0. A pass given
; up on (CF_ABRT) is forgotten once that car is out of touch (not within two
; stations behind to FGT_LN_MEAS ahead): things have changed.
; In: X = car * 2, on its line. In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1,
; LN_CY0, the multiplier; X kept.
fgtl_meas:
    .a16
    .i16
    stx a:LN_T0
    stz a:LN_CY0                        ; the nearest ahead (0: none)
    lda #(FGT_LN_MEAS + 1)
    sta a:LN_T1                         ; ...its gap
    ldy #0                              ; (the player's car too, on its station:
    lda a:CAR_HIT                       ;  fgtl_ptrack — unless that is lost.
    beq @k                              ;  Car 0 found nearest is named by
    ldy #2                              ;  CF_PCAR = 1)
@k:
    .a16
    .i16
    cpy a:LN_T0
    beq @nk
    jsr fgtl_gap
    bmi @nk
    bne @g
    lda a:CAR_SF, y                     ; (level: ahead if further into it)
    cmp a:CAR_SF, x
    bcc @nk
    beq @nk
    lda #0
@g:
    .a16
    .i16
    cmp a:LN_T1
    bcs @nk
    sta a:LN_T1
    sty a:LN_CY0
    tya
    bne @nk
    inc a:LN_CY0                        ; (car 0: 1, not none)
@nk:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @k
    ; ---- a pass given up on: forgotten out of touch -------------------------
    lda a:CAR_ABRT, x
    and #$0F
    beq @ab
    and #$0E
    tay
    jsr fgtl_gap
    clc
    adc #2
    cmp #(FGT_LN_MEAS + 3)
    bcc @ab
    stz a:CAR_ABRT, x
@ab:
    .a16
    .i16
    lda a:LN_CY0
    bne @some
    stz a:CAR_PCAR, x
    stz a:CAR_PACC, x
    rts
@some:
    .a16
    .i16
    ora #1
    cmp a:CAR_PCAR, x
    beq @same
    sta a:CAR_PCAR, x                   ; another car ahead: start again
    stz a:CAR_PACC, x
    stz a:CAR_HELD, x
@same:
    .a16
    .i16
    and #$0E
    tay
    bne :+
    lda a:CAR_SPD                       ; (the player's car has no pace: what
    bra @dd                             ;  it does is its speed)
:   .a16
    .i16
    jsr fgtl_here                       ; that car's pace here (Y kept)
@dd:
    .a16
    .i16
    eor #$FFFF
    sec
    adc a:CAR_TGTE, x                   ; this car's less it
    bmi @neg
    cmp #128
    bcc @d
    lda #127
    bra @d
@neg:
    .a16
    .i16
    cmp #.loword(-127)
    bcs @d
    lda #.loword(-127)
@d:
    .a16
    .i16
    sta a:LN_T1                         ; d
    lda a:CAR_PACC, x                   ; PACC / 128 (arithmetic): bits 14..7
    asl                                 ;  to the low byte, the sign (C, the
    xba                                 ;  old bit 15) filled above them
    and #255
    bcc :+
    ora #$FF00
:   .a16
    .i16
    eor #$FFFF
    sec
    adc a:CAR_PACC, x
    clc
    adc a:LN_T1
    sta a:CAR_PACC, x
    rts

; --- fgtl_asks: may follower X ask the car in its way (Y) to let it by? -----
; Held up FGT_LN_PATIENCE turns behind it (CF_HELD), GENUINELY quicker than
; it (CF_PACC, fgtl_meas: over twice this car's pace — its mean pace over
; that car along the road over 1/64 of it, 1.56 %: the owner's "genuinely
; held up" is about 1.5 %; at 1.17 % a car 0.7 % quicker on its lap asked on
; the GRAND FINAL's reversed field), and that car not near the
; player's car (fgtl_pfront: no car lifts just in front of the player, N8).
; In: X, Y = car * 2. Out: C set = it may. In/out A16 I16. Clobbers A,
; LN_T1, fgtl_pfront's; X, Y kept.
fgtl_asks:
    .a16
    .i16
    lda a:CAR_HELD, x
    cmp #FGT_LN_PATIENCE
    bcc @no
    lda a:CAR_PCAR, x                   ; (measured against that car)
    beq @no
    and #$0E
    sta a:LN_T1
    cpy a:LN_T1
    bne @no
    lda a:CAR_PACC, x
    bmi @no
    lda a:CAR_TGTE, x
    asl                                 ; twice its pace: a mean of 1/64
    cmp a:CAR_PACC, x                   ;  of it (1.56 %) over that car
    bcs @no                             ; (PACC not over it)
    cpy #0
    beq :+                              ; (the player's car: it never lifts)
    jsr fgtl_pfront
    bcs @no
:   .a16
    .i16
    sec
    rts
@no:
    .a16
    .i16
    clc
    rts

; --- fgtl_seek: who is in this follower's way, and follow it ----------------
; The nearest follower level with it or one to three stations ahead in the
; same strip of road (fgtl_across: within FGT_LN_SEP, whatever its line); or,
; level or up to two stations ahead in another strip, on a line that comes
; within 15 texels of this car's in fewer than FGT_LN_CONV cells (the bake's
; passing window for the pair; the same line: one of the two is off it and
; going back) — not one passing this car (it is the one to give way). LEVEL is
; the same station: the other car further into it (or as far and further up
; the grid) is ahead. Sets CAR_FOL: that car, | FL_CONV in another strip;
; | FL_BACK level with it, or a station behind it in another strip (fgtl_tick
; holds this car to three quarters of its speed: behind it where they meet);
; | FL_CLOSE a station behind it in the same strip (a little under its
; speed); else its speed. Nobody: 0. (A car saw only cars one to three
; stations ahead in its own strip: two rivals level on converging lines
; ground together for 34 ticks, audit-1 A1-1.)
; And the player's car, as a rival is seen (fgtl_pway): in the way, it is
; followed (CAR_FOL names car 0) and Z is set (fgtl_pass then looks at a
; pass on it by its own rule: @pl).
; In: X = car * 2. Out: Y = the car in the way * 2 (Z clear), or 0 (Z set);
; LN_T0 its gap (0..3), LN_U0X it. In/out A16 I16. Clobbers A, LN_T0, LN_T1,
; LN_U0X, LN_U0Y, LN_U1X, LN_CX0, LN_CAR, LN_H0, LN_H1, LN_D0, LN_D1, RC_MAG,
; RC_SGN; X kept.
fgtl_seek:
    .a16
    .i16
    lda #4
    sta a:LN_T0                         ; the nearest gap so far (0..3)
    stz a:LN_U0X                        ; ...whose (0: nobody)
    stz a:LN_CX0                        ; ...and FL_CONV if in another strip
    stx a:LN_CAR
    ldy a:LN_CAR
    jsr fgtl_across
    sta a:LN_U0Y                        ; this car across the road
    ldy #2
@sj:
    .a16
    .i16
    cpy a:LN_CAR
    beq @snj
    jsr fgtl_inway
    bcc @snj
    sta a:LN_CX0
    lda a:LN_T1
    sta a:LN_T0
    sty a:LN_U0X
@snj:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @sj
    ; ---- the player's car, seen as a rival is (fgtl_pway): followed (Z
    ; set: fgtl_pass passes it by its own rule, @pl). On every turn: its
    ; station is tracked (fgtl_ptrack), so a look costs no multiply (it cost
    ; four, and was looked at on every other turn: a rival closing on the
    ; player's car slowed in a bend saw it too late and ran into it)
    jsr fgtl_rway                       ; (going round it: the strip it goes to)
    jsr fgtl_pway
    bcc :+
    ldy #0
    rts                                 ; (Z set)
:   .a16
    .i16
    ldy a:LN_U0X
    bne :+
    stz a:CAR_FOL, x                    ; nobody in the way
    rts                                 ; (Z set)
:   .a16
    .i16
    ; ---- somebody: follow it ------------------------------------------------
    tya
    ora #FL_ON
    ora a:LN_CX0
    ldy a:LN_T0
    beq @fb                             ; level: drop behind it
    cpy #1
    bne @fs
    bit #FL_CONV
    bne @fb                             ; a station behind, lines meeting
    ora #FL_CLOSE                       ; a station behind: under its speed
    bra @fs
@fb:
    .a16
    .i16
    ora #FL_BACK
@fs:
    .a16
    .i16
    sta a:CAR_FOL, x
    ldy a:LN_U0X                        ; (Z clear: Y the car)
    rts

; --- fgtl_inway: is follower Y in follower X's way (fgtl_seek's test)? ------
; In: X, Y = car * 2 (two different cars), LN_CAR = X, LN_U0Y = X across the
; road, LN_T0 the nearest gap found so far. Out: C set = in the way and
; nearer: LN_T1 its gap (0..3), A = 0 (the same strip) or FL_CONV (another
; strip, its line meeting this one's); C clear = not. In/out A16 I16.
; Clobbers A, LN_T1, LN_U1X; X, Y kept.
fgtl_inway:
    .a16
    .i16
    lda a:CAR_PASS, y                   ; (passing this car: not in its way —
    bit #(PS_YIELD | PS_BACK | PS_HOME) ;  it is the one to give way. But a car
    bne :+                              ;  GIVING way, dropped back or going home
    and #$0F                            ;  is in its way like any other: one level
    dec a                               ;  with this car, unseen, ground against
    cmp a:LN_CAR                        ;  it, audit-2 A2-3)
    beq @no
:   .a16
    .i16
    jsr fgtl_gap
    bmi @no
    bne @ahd
    ; ---- the same station: ahead only if further into it, or as far and
    ; further up the grid (behind or level: that car's to look at)
    lda a:CAR_SF, y
    cmp a:CAR_SF, x
    bcc @no
    bne @lvl
    cpy a:LN_CAR
    bcc @no
@lvl:
    .a16
    .i16
    lda #0
@ahd:
    .a16
    .i16
    cmp a:LN_T0
    bcs @no
    sta a:LN_T1                         ; its gap
    jsr fgtl_across
    sec
    sbc a:LN_U0Y
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs @conv
    lda #0                              ; the same strip
    sec
    rts
@no:
    .a16
    .i16
    clc
    rts
@conv:
    .a16
    .i16
    ; ---- another strip: level or up to two stations ahead, on a line that
    ; meets this car's soon (lanes: the start's own rules) -------------------
    lda a:LN_T1
    cmp #3
    bcs @no
    lda a:CAR_LN, x
    cmp #FGT_LN_NL
    bcs @no
    lda a:CAR_LN, y
    cmp #FGT_LN_NL
    bcs @no
    cmp a:CAR_LN, x
    beq @cm                             ; (one line: one of them is off it)
    sta a:LN_U1X
    lda a:CAR_LN, x
    phy
    jsr fgtl_window
    ply
    cmp #FGT_LN_CONV
    bcs @no
@cm:
    .a16
    .i16
    lda #FL_CONV
    sec
    rts

; --- fgtl_reach: can a pass be made in the window? ---------------------------
; A pass starts its gap g stations behind the slower car and is by four
; stations ahead of it; it is abandoned with FGT_LN_ABORT cells of window
; left. With this car's pace v over the other's by d (both 8.8 texels a
; tick) it gains d texels a tick for (W - ABORT) cells * 32 texels / v ticks:
; by when d * (W - ABORT) * 2 >= (g + 4) * v, i.e. (d / 4) * (W - ABORT) >=
; (g + 4) * v / 8. A quicker car takes a shorter window, a car barely quicker
; than the one ahead does not begin a pass it could not finish (each such
; pass ended in a drop back: four in a lap of GRAND CIRCUIT behind a slowed
; pole car, audit-1 A1-4). One byte multiply, on a car's turn, only when a
; quicker car has a line to pass on. In: X = car * 2, LN_U1Y = W (cells,
; > FGT_LN_ABORT), LN_CY0 = d / 4 (a byte), LN_CX0 = g. Out: C set = it can.
; In/out A16 I16. Clobbers A, Y, LN_T0, LN_T1; X kept.
fgtl_reach:
    .a16
    .i16
    lda a:LN_U1Y
    sec
    sbc #FGT_LN_ABORT                   ; cells to get by in (under 256)
    ; WIDTH-RISK: one A8 window for the multiplier ports (a balanced
    ; sep/rep); both factors are bytes, the product is read in A16
    sep #$20
    .a8
    sta a:$4202
    lda a:LN_CY0
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    sta a:LN_T1                         ; what it gains in the window
    lda a:CAR_TGTE, x
    lsr
    lsr
    lsr
    sta a:LN_T0                         ; v / 8
    lda a:LN_CX0
    clc
    adc #4
    tay                                 ; g + 4 (6 or 7)
    lda #0
:   .a16
    .i16
    clc
    adc a:LN_T0
    dey
    bne :-
    sta a:LN_T0                         ; what it needs
    lda a:LN_T1
    cmp a:LN_T0                         ; (C set: gains at least that)
    rts

; --- fgtl_here: that car's pace where this car is ---------------------------
; The pass rule's "quicker": this car's pace against the other car's at the
; SAME place — this car's line and cell (the cell's code times that car's
; AISPD, never past its AITOP), less what the catch-up takes off it now.
; Not its speed (a car slowed by a train it follows is no slower a car), and
; not its pace where IT is (a car a few stations ahead is braking for a bend
; this one has not reached): ROOKIE CUP 1's back car, 1 % quicker than the
; car ahead on the straights only, sat half a lap on the inside line beside
; it on either reading.
; In: X = this car * 2, Y = that car * 2. Out: A = the pace (8.8).
; In/out A16 I16. Clobbers A, LN_T0, the multiplier; X, Y kept.
fgtl_here:
    .a16
    .i16
    phy
    lda a:CAR_ST, x
    lsr
    sta a:LN_T0                         ; this car's cell
    lda a:CAR_LN, x
    asl
    tay
    lda a:LB_V, y
    clc
    adc a:LN_T0
    phx
    tax
    lda f:FGTL_CELL, x                  ; its line's code there
    plx
    ply
    ; WIDTH-RISK: one A8 window for the multiplier ports (a balanced
    ; sep/rep); Y is that car throughout (I16), the A8 loads are bytes
    sep #$20
    .a8
    sta a:$4202
    lda a:CAR_LSURF, x                  ; (int9: this car's cell dirt?)
    cmp #SURF_DIRT
    beq @hdirt
    lda a:CAR_AISPD, y                  ; ...times that car's share
    bra @hmul
@hdirt:
    .a8
    .i16
    lda a:CAR_AISPDD, y                 ; ...its share on dirt
@hmul:
    .a8
    .i16
    sta a:$4203
    xba                                 ; eight cycles before RDMPY is valid
    xba
    nop
    rep #$20
    .a16
    lda a:$4216
    .repeat 4
        lsr
    .endrepeat
    cmp a:CAR_AITOP, y
    bcc :+
    lda a:CAR_AITOP, y
:   .a16
    .i16
    clc
    adc a:CAR_TGTE, y                   ; less its easing now
    sec
    sbc a:CAR_TGT, y
    rts

; --- fgtl_form: the start keeps the grid's order -----------------------------
; From the grid to FGT_LN_FORM stations past the line, a car never gets level
; with the car one place up the grid (the next quicker: every grid is its
; field's pace order): with that car less than two stations ahead, it is
; held a little under its speed (CAR_FOL, FL_CLOSE). Rivals of a field's
; pace gaps seldom pass one another, and a car quicker off the line or on
; the first straight that got ahead of the car in front at the start held
; it up through the bends for the race (the parked runs: GRAND FINAL's car
; 4 behind car 3, ROOKIE CUP 2's likewise). Car 5 (pole) is not held.
; In: X = car * 2, on its turn, after fgtl_pass / fgtl_seek. In/out A16 I16.
; Clobbers A, Y; X kept.
FGT_LN_FORM = 48                        ; stations past the line
fgtl_form:
    .a16
    .i16
    txa
    clc
    adc #2
    cmp #FGT_CAR_STRIDE
    bcs @out                            ; (pole)
    tay
    lda a:CAR_LAP, x
    beq @on                             ; (still behind the line)
    cmp #2
    bcs @out
    lda a:CAR_ST, x
    cmp #FGT_LN_FORM
    bcs @out
@on:
    .a16
    .i16
    lda a:CAR_FOL, x                    ; (dropping behind a car level with it
    and #FL_BACK                        ;  already, fgtl_seek: that holds)
    bne @out
    jsr fgtl_gap                        ; + = the car up the grid ahead
    bmi @out                            ; (already behind this one: no)
    cmp #2
    bcs @out
    tya
    ora #(FL_ON | FL_CLOSE)
    sta a:CAR_FOL, x
@out:
    .a16
    .i16
    rts

; --- fgtl_pass: who is in the way, and a pass to begin or carry on with -----
; ON A LANE (the start: every car leaves the grid on its column's lane):
; once FGT_LN_MERGE stations past the line, onto its own line — at once if
; that is in the strip of road it is in already (a nudge), else as soon as
; that line's strip is clear (fgtl_clear) and of the player's car (fgtl_pstrip): one car
; at a time, so nobody crosses the road at the green. Until then it follows
; whoever is in its way.
; ON A LINE: the nearest follower one to three stations ahead in the same
; strip of road (fgtl_across: within FGT_LN_SEP, whatever its line). If
; this car's pace is not FGT_LN_PASS_DV over that car's pace here (fgtl_here)
; it FOLLOWS it
; (CAR_FOL: fgtl_tick holds it to that car's speed, and a little under when
; it is only a station behind). If it is quicker it passes — on whichever
; other line stays apart from the slower car's longest from here
; (lines_bake.py: a window for every pair of lines, per cell), when that is
; at least FGT_LN_PASS_WIN cells, that line's strip is clear and clear of the
; slower car, and of the player's car (fgtl_pstrip): it moves onto that
; line (fgtl_switch; the rejoin carries it across). Otherwise it follows.
; The player's car in the way (fgtl_pway: on its station, fgtl_ptrack) is
; passed the same way, but only by the let-by's rule (held up
; FGT_LN_PATIENCE turns and genuinely quicker: fgtl_asks), against the line
; it is nearest (fgtl_pline), and it never lifts (round 4's race
; remediation-3: @pl).
; PASSING: four stations clear ahead of the passed car and its own line's
; strip clear, back onto it (PS_HOME; done when the rejoin ends). Not by
; with fewer than FGT_LN_ABORT cells of window left, it drops back
; (PS_YIELD) and goes home behind.
; In: X = car * 2, on its line or lane (CAR_LAT 0, no maneuver), RC_T = f.
; In/out A16 I16. Clobbers A, Y, the scratch, RC_T, the multiply scratch;
; X kept.
fgtl_pass:
    .a16
    .i16
    lda a:CAR_PASS, x
    beq @look
    jmp @passing
@look:
    .a16
    .i16
    lda a:CAR_LN, x
    cmp #FGT_LN_NL
    bcc @seek
    ; ---- a lane: time to take its own line? -----------------------------------
    lda a:CAR_ST, x
    cmp #FGT_LN_MERGE
    bcc @seek
    cmp #(FGT_LN_SMIN / 2)
    bcs @seek                           ; (still behind the line, on the grid's
    lda a:CAR_HOME, x                   ;  stations)
    jsr fgtl_dat                        ; its line, here
    sta a:LN_CY1
    txy
    jsr fgtl_across                     ; ...in this car's own strip of road
    sec                                 ; already? Then it is a nudge, not a
    sbc a:LN_CY1                        ; crossing: on to it now
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcc @merge
    lda a:LN_CY1                        ; across the road: when that strip is
    jsr fgtl_clearm                     ; clear, and of the player's car
    bcs @mclear
    ; ---- a car on that strip level with it or ahead, and quicker (further
    ; up the grid: every grid is its field's pace order): give way to it —
    ; drop back behind it (the pass's yield, gentler), then take the line. A
    ; slower car there, or one behind: hold the lane until the strip is
    ; clear (a quicker car gets ahead of a slower one, and the order of the
    ; grid stays the order on the road) — for FGT_LN_HOLD stations. Not to a
    ; car giving way to this one (two cars each yielding to the other stop)
    sty a:LN_T1
    cpx a:LN_T1
    bcc @slower
    ; ---- the quicker car: near the line it holds its lane (it should get
    ; ahead); FGT_LN_HOLD stations on and still not ahead — a train it is
    ; in holds it level with the slower car — the SLOWER car gives way (a
    ; pass's yield: it drops back to three stations behind this car, then
    ; carries on), so the grid's order, the pace order, is the order on the
    ; road: a quicker car that gave way itself was stuck behind the slower
    ; one for the race (rival passes need a pace gap the fields do not
    ; have). Busy (passing, giving way, in a maneuver) or still on its own
    ; lane: this car gives way instead -------------------------------------
    lda a:CAR_ST, x
    cmp #(FGT_LN_MERGE + FGT_LN_HOLD)
    bcc @seek
    jsr fgtl_gap
    cmp #.loword(-1)
    bmi @seek                           ; (well behind: it is clear soon)
    jmp @letin
@slower:
    .a16
    .i16
    jsr fgtl_gap
    bmi @seek
@giveway:
    .a16
    .i16
    lda a:CAR_PASS, y
    and #(PS_YIELD | PS_CAR)
    sta a:LN_T0
    txa
    ora #PS_YIELD
    cmp a:LN_T0
    beq @seek
    tya
    ora #(PS_ON | PS_YIELD | PS_MERGE)
    sta a:CAR_PASS, x
    stz a:CAR_FOL, x
    rts
@mclear:
    .a16
    .i16
    lda a:LN_CY1                        ; (the player's car on that strip, as
    jsr fgtl_pstrip                     ;  a rival there would be: wait)
    bcs @seek
@merge:
    .a16
    .i16
    stz a:CAR_FOL, x
    lda a:CAR_HOME, x
    jmp fgtl_switch
@seek:
    .a16
    .i16
    lda a:CAR_LN, x                     ; (on a line: its pace over the car
    cmp #FGT_LN_NL                      ;  ahead, fgtl_meas — on every other
    bcs :+                              ;  turn: its cost and fgtl_prel's took
    lda z:US_TICKS                      ;  a PAL two-tick frame in the pack to
    and #4                              ;  298 of 312 lines, over 95 %)
    bne :+
    jsr fgtl_meas
:   .a16
    .i16
    jsr fgtl_seek
    bne @someone
    lda a:CAR_FOL, x                    ; (the player's car in the way, in this
    and #(FL_PWAIT + 15)                ;  car's strip: passed as a rival is —
    cmp #FL_ON                          ;  @pl)
    bne :+
    jmp @pl
:   .a16
    .i16
    ; ---- nobody in the way: the count of turns held up runs down, a turn
    ; in sixteen (a slower car on the same line pulls three to five
    ; stations clear on every straight and is caught in every bend: cleared
    ; there, the count never reached FGT_LN_PATIENCE behind a car 2 % slower
    ; for three laps — the reversed-pace grid; at a turn in four, a car
    ; 1.6 % quicker caught its car only in the bends, a few seconds a lap,
    ; and never asked: GRAND CIRCUIT, the round-4 race audit-2 N2). The
    ; count is of turns behind the car fgtl_meas measures against: another
    ; car ahead starts it again. Held up FGT_LN_PATIENCE turns once, it is
    ; not run down: behind that car it may ask at the next window (it ran
    ; down below the patience by the straight's end and passed, unasked, on
    ; a line too slow there to get by: RED MESA's reversed field)
    lda a:CAR_HELD, x
    beq :+
    cmp #FGT_LN_PATIENCE
    bcs :+
    lda z:US_TICKS
    and #60
    bne :+
    dec a:CAR_HELD, x
:   .a16
    .i16
    rts
@someone:
    .a16
    .i16
    lda a:CAR_FOL, x                    ; (in another strip, its line meeting
    and #FL_CONV                        ;  this one's: follow only)
    beq :+
    rts
:   .a16
    .i16
    lda a:LN_T0                         ; (level or only a station behind it:
    cmp #2                              ;  drop back first — a move across takes
    bcs :+                              ;  4..32 stations, and it would be in its back)
    rts
:   .a16
    .i16
    lda a:CAR_LN, x                     ; (on a lane: follow only)
    cmp #FGT_LN_NL
    bcc :+
    rts
:   .a16
    .i16
    ldy a:LN_U0X
    lda a:CAR_LN, y                     ; (a car on a lane: follow it)
    cmp #FGT_LN_NL
    bcc :+
    rts
:   .a16
    .i16
    sta a:LN_U1X                        ; the slower car's line
    lda a:LN_T0
    sta a:LN_CX0                        ; (its gap: fgtl_here spends LN_T0)
    jsr fgtl_here                       ; quicker than that car would be HERE?
    sta a:LN_CY0
    clc
    adc #FGT_LN_PASS_DV
    cmp a:CAR_TGTE, x
    bcc @held
    rts                                 ; (no quicker HERE — a bend both take
                                        ;  at the line's speed: still held up,
                                        ;  the count kept)
@pl:
    .a16
    .i16
    ; ---- the player's car in the way (fgtl_pway, in this car's strip): a
    ; pass on it as on a rival (round 4's race remediation-3: a leader held
    ; behind it never got by) — by the same rule, held up FGT_LN_PATIENCE
    ; turns, genuinely quicker (fgtl_meas: CF_PCAR names car 0, its pace
    ; less the player's speed), a window long enough on a line clear of
    ; everyone and of it; but it never lifts (no eighth: it is the player's)
    lda a:CAR_LN, x                     ; (on a lane: follow only)
    cmp #FGT_LN_NL
    bcs @plno
    jsr fgtl_pslow                      ; (stopped player: stopped or crawling,
    bcc :+                              ;  it is gone round at once)
    jmp fgtl_round
:   .a16
    .i16
    ldy #0
    jsr fgtl_gap                        ; (two or three stations behind it, as
    cmp #2                              ;  behind a rival: level or a station
    bcc @plno                           ;  behind, a move across would be in
    cmp #4                              ;  its back)
    bcs @plno
    sta a:LN_CX0                        ; its gap
    stz a:LN_U0X                        ; (the car in the way: car 0)
    lda a:CAR_SPD                       ; quicker here than the player's car
    sta a:LN_CY0                        ;  goes (it has no pace: its speed)?
    clc
    adc #FGT_LN_PASS_DV
    cmp a:CAR_TGTE, x
    bcs @plno
    jsr fgtl_pline                      ; the line it is nearest: a pass's
    sta a:LN_U1X                        ;  window is against that line
    bra @held
@plno:
    .a16
    .i16
    rts
@held:
    .a16
    .i16
    lda a:CAR_HELD, x                   ; held up behind it another turn
    cmp #255
    bcs :+
    inc a
    sta a:CAR_HELD, x
:   .a16
    .i16
    ; ---- held up FGT_LN_PATIENCE turns: it asks to be let by — the other car
    ; will lift by an eighth of its pace through the pass (CAR_LET), so the
    ; window needed is the one at its pace over that car PLUS that eighth
    lda a:LN_CY0
    lsr
    lsr
    lsr
    sta a:LN_T0                         ; the eighth the other car lifts by
    ldy a:LN_U0X
    bne @rl
    jsr fgtl_asks                       ; (the player's car: passed only when
    bcs @nl                             ;  this car is genuinely quicker and
    rts                                 ;  held up — the let-by's rule — and
@rl:                                    ;  it never lifts)
    .a16
    .i16
    jsr fgtl_asks                       ; (held up long enough, genuinely
    bcs @lifts                          ;  quicker, that car not just in
@nl:                                    ;  front of the player: else no lift)
    .a16
    .i16
    stz a:LN_T0
@lifts:
    .a16
    .i16
    lda a:CAR_TGTE, x                   ; by how much (64ths of a texel a tick,
    sec                                 ;  a byte: fgtl_reach)
    sbc a:LN_CY0
    clc
    adc a:LN_T0
    lsr
    lsr
    cmp #256
    bcc :+
    lda #255
:   .a16
    .i16
    sta a:LN_CY0
    ; ---- the line to pass on: of the other lines, the one that stays apart
    ; from the slower car's longest from here --------------------------------
    stz a:LN_U1Y                        ; the longest window so far
    ldy #0
@cand:
    .a16
    .i16
    cpy a:LN_U1X
    beq @nc                             ; (the slower car's own line)
    tya
    cmp a:CAR_LN, x
    beq @nc                             ; (this car's: it is in the way there)
    phy
    jsr fgtl_xok                        ; (int9: not across a split's island)
    ply
    bcc @nc
    tya
    phy
    jsr fgtl_window
    ply
    cmp a:LN_U1Y
    bcc @nc
    beq @nc
    ; ---- a longer window, taken only if that line's strip is clear here: a
    ; quicker car behind a slower one on INSIDE, the next car of the train
    ; on MIDDLE, looked only at MIDDLE (its longest) and never passed — WIDE
    ; was free (the reversed-pace grid, audit-2 §7). (fgtl_dat and
    ; fgtl_clear spend LN_U1X and LN_U1Y: kept on the stack, word for word;
    ; pla / ply leave C, fgtl_clear's answer)
    pha                                 ; its window
    phy                                 ; the line
    lda a:LN_U1X
    pha
    lda a:LN_U1Y
    pha
    tya
    jsr fgtl_dat
    jsr fgtl_clearx
    pla
    sta a:LN_U1Y
    pla
    sta a:LN_U1X
    ply
    pla
    bcc @nc                             ; (taken: the next line)
    sta a:LN_U1Y
    sty a:LN_CX1                        ; ...on this line
@nc:
    .a16
    .i16
    iny
    cpy #FGT_LN_NL
    bcc @cand
    lda a:LN_U1Y
    cmp #FGT_LN_PASS_WIN
    bcs :+
    rts
:   .a16
    .i16
    jsr fgtl_reach                      ; ...long enough to get by in, at this
    bcs :+                              ;  car's pace over the other's?
    rts
:   .a16
    .i16
    lda a:LN_CX1
    jsr fgtl_dat                        ; that line, here
    sta a:LN_CY1
    ldy a:LN_U0X
    jsr fgtl_across                     ; clear of the car in the way?
    sec
    sbc a:LN_CY1
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp #FGT_LN_SEP
    bcs :+
    rts
:   .a16
    .i16
    lda a:LN_CY1
    jsr fgtl_clearx                     ; ...and of everyone else
    bcs :+
    rts
:   .a16
    .i16
    lda a:LN_CY1                        ; ...and of the player's car, as of
    jsr fgtl_pstrip                     ;  any other (fgtl_pnear's box was
    bcc @go                             ;  never seen — it said 'far' always —
    rts                                 ;  and, seen, held every pass near it)
@go:
    .a16
    .i16
    ; ---- this window (fgtl_clear spent LN_U1X / LN_U1Y: worked out again)
    ldy a:LN_U0X
    lda a:CAR_LN, y
    sta a:LN_U1X
    lda a:LN_CX1
    jsr fgtl_window
    sta a:LN_U1Y
    ; ---- a pass this car gave up on that car (CF_ABRT): not again on a
    ; window no longer than that one's — at the same place a lap later it
    ; gave up again, every lap, and the passed car lifted for it every time
    ; (the round-4 race audit-2 N2, the GRAND FINAL's reversed field)
    lda a:CAR_ABRT, x
    and #$0F
    beq @new
    sta a:LN_T1
    lda a:LN_U0X
    ora #1
    cmp a:LN_T1
    bne @new
    lda a:CAR_ABRT, x
    xba
    and #255
    cmp a:LN_U1Y
    bcc @new                            ; (a longer window: try again)
    lda a:CAR_ABRT, x                   ; (given up on unasked, and asking
    and #ABRT_PUSH                      ;  now — the car will lift: try again)
    bne :+
    ldy a:LN_U0X
    jsr fgtl_asks
    bcs @new
:   .a16
    .i16
    rts
@new:
    .a16
    .i16
    stz a:CAR_FOL, x
    ldy a:LN_U0X
    jsr fgtl_asks
    lda #0
    bcc :+
    lda #PS_PUSH                        ; (asked for: the other car lifts)
:   .a16
    .i16
    ora a:LN_U0X
    ora #PS_ON
    sta a:CAR_PASS, x
    stz a:CAR_HELD, x                   ; (the pass's turns, from here)
    lda a:LN_U1Y                        ; (its window, kept should it give up,
    xba                                 ;  in CF_PGAP's high byte — not in
    and #$FF00                          ;  CF_ABRT: a pass on another car wiped
    ora a:LN_CX0                        ;  the record of the one given up on,
    sta a:CAR_PGAP, x                   ;  and the gap it begins at, low)
    lda a:LN_CX1
    jmp fgtl_switch
@letin:
    .a16
    .i16
    lda a:CAR_PASS, y                   ; (the slower car busy, in a maneuver
    bne @gw                             ;  or on its lane: this car gives way)
    lda a:CAR_LAT, y
    bne @gw
    lda a:CAR_LN, y
    cmp #FGT_LN_NL
    bcs @gw
    txa                                 ; it drops back behind this car
    ora #(PS_ON | PS_YIELD)
    sta a:CAR_PASS, y
    lda #0
    sta a:CAR_FOL, y
    jmp @seek
@gw:
    .a16
    .i16
    jmp @giveway
@passing:
    .a16
    .i16
    and #PS_HOME
    beq :+
    jmp fgtl_homed                      ; (home, and nothing running: there —
                                        ;  the move home was no move: done)
:   .a16
    .i16
    ; ---- passing, dropping back or waiting to go home: it follows whoever is
    ; in its way on the strip it is in, on its turn, as any car does ------
    jsr fgtl_seek
    jsr fgtl_rbusy                      ; (int22: held by the slow player's car,
    bcc :+                              ;  it goes round it, the pass dropped)
    rts
:   .a16
    .i16
    lda a:CAR_PASS, x
    and #$0E
    tay
    lda a:CAR_PASS, x                   ; a pass asked for, still on: the passed
    and #(PS_PUSH | PS_YIELD | PS_BACK) ;  car lifts another turn (it runs out
    cmp #PS_PUSH                        ;  FGT_LN_LET ticks after the pass ends
    bne @nolift                         ;  or gives way) — not just in front
    cpy #0                              ;  of the player's car (N8), and never
    beq @nolift                         ;  the player's car itself
    jsr fgtl_pfront
    bcc @lift
    lda a:CAR_PASS, x                   ; (int22: held for the player's car —
    ora #PS_PHELD                       ;  a give-up then is traffic: @yield)
    sta a:CAR_PASS, x
    bra @nolift
@lift:
    .a16
    .i16
    lda #FGT_LN_LET
    sta a:CAR_LET, y
@nolift:
    .a16
    .i16
    jsr fgtl_gap                        ; + = the passed car is ahead
    sta a:LN_T1
    ; ---- a pass that gains nothing: every FGT_LN_GAIN turns of it, not a
    ; station nearer by than the last time — it gives up (a passer caught
    ; behind a third car on the passing line ran level with the car it was
    ; passing for 20 s; a slower car let by lifted for 19 s: N2, N3)
    lda a:CAR_PASS, x
    bit #(PS_YIELD | PS_BACK | PS_MERGE | PS_HOME)
    bne @gained
    lda a:CAR_HELD, x
    inc a
    sta a:CAR_HELD, x
    cmp #FGT_LN_GAIN
    bcc @gained
    stz a:CAR_HELD, x
    lda a:CAR_PGAP, x                   ; (the gap at the last check: CF_PGAP's
    and #255                            ;  low byte, signed)
    cmp #128
    bcc :+
    ora #$FF00
:   .a16
    .i16
    sta a:LN_T0
    lda a:LN_T1
    sec
    sbc a:LN_T0                         ; (small and signed: no overflow)
    bmi :+
    jmp @yield                          ; (no nearer: it gives up)
:   .a16
    .i16
    lda a:CAR_PGAP, x                   ; (the window kept, the gap now)
    and #$FF00
    sta a:LN_T0
    lda a:LN_T1
    and #255
    ora a:LN_T0
    sta a:CAR_PGAP, x
@gained:
    .a16
    .i16
    lda a:CAR_PASS, x
    bit #PS_BACK
    beq :+
    jmp @back
:   .a16
    .i16
    and #PS_YIELD
    beq :+
    jmp @yielding
:   .a16
    .i16
    lda a:LN_T1
    cmp #.loword(-3)                    ; four stations clear (gap <= -4)?
    bpl :+
    lda #PS_GOT                         ; (by: counted when home)
    jmp @home
:   .a16
    .i16
    lda a:CAR_PASS, x                   ; (stopped player: going round, no
    and #PS_ROUND                       ;  window — it sits off the stopped car
    beq :+                              ;  until by, or gives up on the gain
    rts                                 ;  check above)
:   .a16
    .i16
    ; ---- the lines meet soon: drop back. The window of this car's line and
    ; the passed car's (none if they are the same line, or that one a lane)
    lda a:CAR_PASS, x
    and #$0E
    tay
    bne @lmr
    lda a:LN_T1                         ; (the player's car: a car already
    bpl :+                              ;  ahead of it carries on — it does
    rts                                 ;  not drop back in front of it — and
:   .a16                                ;  the line it is nearest is looked at
    .i16                                ;  now: it steers)
    jsr fgtl_pline
    ldy #0
@lmr:
    .a16
    .i16
    lda a:CAR_LN, y
    cmp #FGT_LN_NL
    bcs @yield
    cmp a:CAR_LN, x
    beq @yield
    sta a:LN_U1X
    lda a:CAR_LN, x
    jsr fgtl_window
    cmp #FGT_LN_ABORT
    bcs :+
@yield:
    .a16
    .i16
    ; WIDTH-RISK: the pass word is pushed once (A16) and pulled once on each
    ; path out (the traffic one and the record's)
    lda a:CAR_PASS, x
    ora #PS_YIELD
    sta a:CAR_PASS, x
    bit #(PS_MERGE | PS_ROUND)          ; (stopped player: no record of a way
    bne :+                              ;  round; a pass given up on: CF_ABRT names
    pha                                 ;  the car, its window kept since @go,
    lda a:CAR_FOL, x                    ;  and ABRT_PUSH if it was asked for —
    beq @rec                            ;  unless it gave up behind a third
    and #$0E                            ;  car on the passing line: traffic,
    sta a:LN_T1                         ;  not pace, and traffic moves on; a
    lda 1, s                            ;  2.9 %-quicker car that gave up
    and #$0E                            ;  behind one in a train was never
    cmp a:LN_T1                         ;  let try again, on RED MESA)
    beq @rec
    pla
    bra :+
@rec:
    .a16
    .i16
    lda a:CAR_PGAP, x                   ; (the window, kept since @go)
    and #$FF00
    sta a:LN_T1
    lda 1, s
    and #$0E
    ora #1
    ora a:LN_T1
    sta a:CAR_ABRT, x                   ; (replaces any record before it)
    pla
    and #(PS_PUSH | PS_PHELD)           ; (int22) asked, and its lift not held
    cmp #PS_PUSH                        ;  for the player's car: a lift for
    bne :+                              ;  nothing — no asking again on a window
    lda a:CAR_ABRT, x                   ;  no longer. Held for the player's car
    ora #ABRT_PUSH                      ;  (PS_PHELD), it may ask again: NORMAL
    sta a:CAR_ABRT, x                   ;  WORLD GP 2's designed pass was given
                                        ;  up so and never tried again (the
                                        ;  int21 audit-1 A1-5)
:   .a16
    .i16
    rts
@yielding:
    .a16
    .i16
    lda a:CAR_PASS, x                   ; three stations behind it (a merge:
    and #PS_MERGE                       ;  two — or three ahead of it: a car
    beq :+                              ;  slowed under its pace could not
    lda a:LN_T1                         ;  drop behind it, and it is clear)?
    cmp #.loword(-2)
    bmi @dropped
    inc a
    bra :++
:   .a16
    .i16
    lda a:LN_T1                         ; (a pass's: a station or more AHEAD of
    bmi @dropped                        ;  the passed car — under its pace there
                                        ;  it gets ahead — nothing to drop back
                                        ;  from: in a train it held the give-way
                                        ;  for 7 s, audit-2 A2-3's remedy)
:   .a16
    .i16
    cmp #3
    bpl @dropped
    rts
@dropped:
    .a16
    .i16
    ; ---- dropped back: no longer held under the passed car's speed (a car
    ; held there until its own line's strip was clear crawled for seconds at
    ; 1.5 texels a tick, audit-1 A1-2): it follows whoever is ahead of it
    ; (fgtl_seek, above, on every turn) and goes home when its strip is clear
    lda a:CAR_PASS, x
    and #.loword(~PS_YIELD)
    ora #PS_BACK
    sta a:CAR_PASS, x
@back:
    .a16
    .i16
    lda a:CAR_PASS, x                   ; (a merge is never a pass)
    and #PS_MERGE
    bne :+
    lda a:LN_T1                         ; (got four stations clear of it after
    cmp #.loword(-3)                    ;  all, on the line it is on: by)
    bpl :+
    lda #PS_GOT
    bra @home
:   .a16
    .i16
    lda #0
@home:
    .a16
    .i16
    sta a:LN_U0Y                        ; PS_GOT, or 0: home behind it
    lda a:CAR_LN, x
    cmp a:CAR_HOME, x
    bne :++
    lda a:CAR_PASS, x                   ; (stopped player: gone round off its
    bit #PS_ROUND                       ;  own line — by: counted, and it
    beq :+                              ;  rejoins it as any car off it does)
    ora a:LN_U0Y
    sta a:CAR_PASS, x
:   .a16
    .i16
    jmp fgtl_homed                      ; (on its own line already: a car that
                                        ;  let a quicker one by at the start)
:   .a16
    .i16
    lda a:CAR_HOME, x                   ; (int9) not across a split's island:
    jsr fgtl_xok                        ;  later
    bcs :+
    rts
:   .a16
    .i16
    lda a:CAR_HOME, x
    jsr fgtl_dat                        ; its own line, here
    sta a:LN_CY1
    lda a:LN_U0Y
    beq :+
    lda a:CAR_PASS, x                   ; (int22: by the player's car it went
    and #PS_ROUND                       ;  round, the merge's window — three
    bne :+                              ;  rivals round it in a line each held
    lda a:LN_CY1                        ;  the one behind off its home for up
    jsr fgtl_clear                      ;  to 36 s, ROOKIE CUP 1. By a rival:
    bra :++                             ;  clear from three behind to five
                                        ;  ahead — the passed car is behind)
:   .a16
    .i16
    lda a:LN_CY1                        ; (behind a car, or from a lane: the
    jsr fgtl_clearm                     ;  merge's window, two either way —
:   .a16                                ;  a car ahead of that is followed)
    .i16
    bcs :+
    rts                                 ; (taken: on, beside)
:   .a16
    .i16
    lda a:LN_CY1                        ; ...and not where the player's car is
    jsr fgtl_pstrip                     ;  (it cut back in on it: N4)
    bcc :+
    rts
:   .a16
    .i16
    lda a:CAR_PASS, x
    and #(PS_CAR | PS_MERGE)
    ora #(PS_ON | PS_HOME)
    ora a:LN_U0Y
    sta a:CAR_PASS, x
    lda a:CAR_HOME, x
    jmp fgtl_switch

; =============================================================================
; (playtest 1) the player's car home after its flag, on a baked line
; =============================================================================
; The owner: "the new tracks seem to lack proper navigation to keep your car
; on the road after you win and you drift into the walls instead" (SEVEN
; ARCHES, MAPLE KNOT). The car steered itself on the centre line (fgtr_ai:
; two waypoints ahead, its own grip and steering) — on a narrow walled street
; and through a tight hairpin it cut and ran wide into the walls, and on
; cobble and ice it slid. Now, once home, it FOLLOWS a baked line as a rival
; does (rivals never touch a wall: every line and six texels either side of
; it is the circuit's own tarmac): seated on the line nearest it, its offset
; from that line eased away by the rivals' own S-curve, at seven eighths of
; the line's pace for this car (a lap of honour, not a crawl), held behind a
; slower car in its way as a rival is. Its station, fraction, line and
; offset are the follower fields fgtl_ptrack kept for it (the rivals see it
; there as before); CF_D16 stays where it is across the road (fgtl_pacr).

; --- the far code's thunks into $80 (fgtl_home_far, fgtl_rfish_far) ---------
; name_l: jsr name / rtl, the same registers and widths in and out.
fgtl_pline_l:
    .a16
    .i16
    jsr fgtl_pline
    rtl
fgtl_pfind_l:
    .a16
    .i16
    jsr fgtl_pfind
    rtl
fgtl_station_l:
    .a16
    .i16
    jsr fgtl_station
    rtl
fgtl_step_l:
    .a16
    .i16
    jsr fgtl_step
    rtl
fgtl_maneuver_l:
    .a16
    .i16
    jsr fgtl_maneuver
    rtl
fgtl_place_l:
    .a16
    .i16
    jsr fgtl_place
    rtl
fgtl_inway_l:
    .a16
    .i16
    jsr fgtl_inway
    rtl
fgtr_pull_l:
    .a16
    .i16
    jsr fgtr_pull
    rtl
fgtl_rescued_l:
    .a16
    .i16
    jsr fgtl_rescued
    rtl

.pushseg
.segment "FARCODE"
; --- fgtl_home_far: the player's car home, a tick ----------------------------
; CONTRACT fgtl_home_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = RC_CAR = 0 (the player's car, its flag fallen), RC_BAND
;   out:      C set: the car followed its line this tick (speed, controls,
;             run, offset, position, heading, surface; CF_D16 across the
;             road). C clear: a fish-out is still under way — the pedals are
;             off and the caller runs the physics (fgt_water.asm finishes it)
;   clobbers: A, X, Y, N, Z, C, V, US_LS, RC_T, RC_D1, RC_D2, the multiply
;             scratch; X = 0 on exit
;   assumes:  fgtl_arm has seated car 0 and fgtl_ptrack has tracked it
;   tail:     rtl
fgtl_home_far:
    .a16
    .i16
    lda a:US_FISH
    beq :+
    stz a:CAR_CTL                       ; (in the water at the flag: it stands)
    clc
    rtl
:   .a16
    .i16
    stz z:US_SLIP                       ; (nothing slides: no smoke, no squeal)
    lda a:US_HOME
    bne :+
    jsr fgtl_hseat
:   .a16
    .i16
    ldx #0
    lda z:US_TICKS                      ; on its turn (a tick in four), who is
    and #3                              ; in its way
    bne :+
    jsr fgtl_hseek
:   .a16
    .i16
    ; ---- the speed (fgtl_tick's): toward its pace, under a car it follows --
    lda a:CAR_TGTE
    sta z:RC_D1
    lda a:CAR_FOL
    beq @tgt
    pha
    and #$0E
    tay
    pla
    and #(FL_CLOSE | FL_BACK)
    beq @fsame
    and #FL_BACK
    bne @fback
    lda a:CAR_SPD, y                    ; a station behind it: a little under
    sec
    sbc #FGT_LN_CLOSE
    bcs @fcap
    lda #0
    bra @fcap
@fback:
    .a16
    .i16
    lda a:CAR_SPD, y                    ; level with it: three quarters
    lsr
    lsr
    eor #$FFFF
    sec
    adc a:CAR_SPD, y
    bra @fcap
@fsame:
    .a16
    .i16
    lda a:CAR_SPD, y
@fcap:
    .a16
    .i16
    cmp z:RC_D1
    bcs @tgt
    sta z:RC_D1
@tgt:
    .a16
    .i16
    lda a:CAR_SPD
    cmp z:RC_D1
    bcs @over
    lda a:CAR_ACCROW
    clc
    adc z:RC_BAND
    tax
    lda a:US_ACCROW, x                  ; its own pull for its speed band
    ldx #0
    ldy a:CAR_SURF
    jsl fgtr_pull_l
    clc
    adc a:CAR_SPF
    tay
    and #255
    sta a:CAR_SPF
    tya
    xba
    and #255
    clc
    adc a:CAR_SPD
    cmp z:RC_D1
    bcc :+
    lda z:RC_D1
:   .a16
    .i16
    sta a:CAR_SPD
    lda #CTL_GAS
    sta a:CAR_CTL
    bra @run
@over:
    .a16
    .i16
    ldy #0                              ; (the brake lamps well over the pace)
    sec
    sbc a:CAR_TGT
    bcc :+
    cmp #40
    bcc :+
    ldy #CTL_BRAKE
:   .a16
    .i16
    sty a:CAR_CTL
    ldy a:US_LNDEC
    lda a:CAR_FOL
    beq :+
    ldy a:US_LNDEC2                     ; (behind a car: twice as hard)
:   .a16
    .i16
    sty a:LN_T1
    lda a:CAR_SPD
    sec
    sbc a:LN_T1
    bcc :+
    cmp z:RC_D1
    bcs :++
:   .a16
    .i16
    lda z:RC_D1
:   .a16
    .i16
    sta a:CAR_SPD
@run:
    .a16
    .i16
    ; ---- the run along its line ---------------------------------------------
    ldx #0
    lda a:CAR_SF
    clc
    adc a:CAR_SPD
    cmp #FGT_LN_SF_ONE
    bcc @same
    sbc #FGT_LN_SF_ONE
    sta a:CAR_SF
    lda a:CAR_ST
    inc a
    cmp a:LB_S
    bcc :+
    lda #0
:   .a16
    .i16
    sta a:CAR_ST
    jsl fgtl_step_l
    bra @moved
@same:
    .a16
    .i16
    sta a:CAR_SF
@moved:
    .a16
    .i16
    ; ---- back onto its line (the S-curve), and put where its run says ------
    ldx #0
    stz z:RC_D2
    lda a:CAR_MK
    bne @man
    lda a:CAR_LAT
    beq @put
    jsl fgtl_rejoin_l
@man:
    .a16
    .i16
    jsr fgtl_hf
    jsl fgtl_maneuver_l
@put:
    .a16
    .i16
    jsr fgtl_hf
    jsl fgtl_place_l
    jsr fgtl_hacross
    ldx #0
    sec
    rtl

; fgtl_hf: RC_T = car 0's fraction of its station (fgtl_f). In/out A16 I16.
; Clobbers A; X = 0.
fgtl_hf:
    .a16
    .i16
    ldx #0
    lda a:CAR_SF
    lsr
    lsr
    lsr
    lsr
    sta z:RC_T
    rts

; fgtl_hacross: CF_D16 of car 0 = its line's offset where it is plus its own
; off the line (1/16 texel): where the rivals see it across the road
; (fgtl_pacr), as fgtl_ptrack measured it before. In/out A16 I16. Clobbers
; A, Y, LN_T0, LN_T1, RC_ACC; X = 0.
fgtl_hacross:
    .a16
    .i16
    jsr fgtl_hf
    lda a:CAR_LN
    jsl fgtl_dat_l
    sta a:LN_T0
    lda a:CAR_LAT
    .repeat 4
        cmp #$8000
        ror
    .endrepeat
    clc
    adc a:LN_T0
    sta a:CAR_D16
    rts

; fgtl_hseat: car 0 onto the line it is nearest, where it is: its offset
; from that line the difference (the S-curve eases it away), its pace seven
; eighths of its own, nothing running. In/out A16 I16. Clobbers A, X, Y, the
; scratch; X = 0.
FGTL_HLAT = 28 * 16                     ; 1/16 texel: the most offset it starts at
fgtl_hseat:
    .a16
    .i16
    ldx #0
    lda a:CAR_HIT                       ; (its station lost: from its waypoint's)
    beq :+
    jsl fgtl_pfind_l
:   .a16
    .i16
    ldx #0
    jsl fgtl_pline_l                    ; A = CF_LN: the line it is nearest
    sta a:CAR_HOME
    lda a:CAR_D16
    sta a:LN_U1X                        ; where it is across (fgtl_ptrack's)
    jsr fgtl_hf
    lda a:CAR_LN
    jsl fgtl_dat_l                      ; the line's offset there
    eor #$FFFF
    sec
    adc a:LN_U1X                        ; across less the line's, 1/16 texel
    bmi @neg
    cmp #FGTL_HLAT
    bcc @lat
    lda #FGTL_HLAT
    bra @lat
@neg:
    .a16
    .i16
    cmp #.loword(-FGTL_HLAT)
    bcs @lat
    lda #.loword(-FGTL_HLAT)
@lat:
    .a16
    .i16
    .repeat 4
        asl                             ; -> 8.8
    .endrepeat
    sta a:CAR_LAT
    ; ---- seven eighths of its pace ------------------------------------------
    lda a:CAR_AISPD
    jsr fgtl_h78
    sta a:CAR_AISPD
    lda a:CAR_AISPDD
    jsr fgtl_h78
    sta a:CAR_AISPDD
    lda a:CAR_AITOP
    jsr fgtl_h78
    sta a:CAR_AITOP
    ldx #0
    stz a:CAR_MK
    stz a:CAR_MP
    stz a:CAR_MFROM
    stz a:CAR_PASS
    stz a:CAR_FOL
    stz a:CAR_HIT
    stz a:CAR_HELD
    stz a:CAR_LET
    stz a:CAR_PCAR
    stz a:CAR_PACC
    stz a:CAR_ABRT
    stz a:CAR_PGAP
    lda #$FFFF
    sta a:CAR_CELL
    jsl fgtl_station_l                  ; its line's point here, its heading,
    lda #1                              ; its pace, its waypoint
    sta a:US_HOME
    ldx #0
    rts
; fgtl_h78: A = A - A / 8. In/out A16 I16. Clobbers Y.
; WIDTH-RISK: stack balance — one PHA and one PLY, both A16/I16 (2 bytes)
fgtl_h78:
    .a16
    .i16
    pha
    lsr
    lsr
    lsr
    eor #$FFFF
    sec
    adc 1, s
    ply
    rts

; fgtl_hseek: who is in car 0's way — fgtl_seek's rivals' look, from car 0
; (the player's own test, fgtl_pway, is not its own). CAR_FOL as fgtl_seek
; sets it. In/out A16 I16. Clobbers A, Y, the scratch fgtl_inway takes; X = 0.
fgtl_hseek:
    .a16
    .i16
    ldx #0
    lda #4
    sta a:LN_T0                         ; the nearest gap so far (0..3)
    stz a:LN_U0X                        ; ...whose
    stz a:LN_CX0
    stz a:LN_CAR
    lda a:CAR_D16
    sta a:LN_U0Y                        ; car 0 across the road
    ldy #2
@sj:
    .a16
    .i16
    jsl fgtl_inway_l
    bcc @snj
    sta a:LN_CX0
    lda a:LN_T1
    sta a:LN_T0
    sty a:LN_U0X
@snj:
    .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @sj
    ldy a:LN_U0X
    bne :+
    stz a:CAR_FOL
    rts
:   .a16
    .i16
    tya
    ora #FL_ON
    ora a:LN_CX0
    ldy a:LN_T0
    beq @fb
    cpy #1
    bne @fs
    bit #FL_CONV
    bne @fb
    ora #FL_CLOSE
    bra @fs
@fb:
    .a16
    .i16
    ora #FL_BACK
@fs:
    .a16
    .i16
    sta a:CAR_FOL
    rts
.popseg

; =============================================================================
; (playtest 1) a rival knocked into the water goes in
; =============================================================================
; The owner: "we arent checking for when the player pushes a rival off the
; edge. They just keep driving along as if the surface is there." A rival on
; its line never reads the floor (fgtl_place: within FGT_LN_TARMAC of it, the
; bake's own tarmac); a push (fgtl_bump: up to FGT_LN_ROOM from the centre
; line) or the rejoin after it can carry its centre over the dam's edge. Then,
; as the player's car does (fgt_water.asm) but without a fade: the splash (the
; spray's sprites where it is on the screen, and the `splash` effect), and it
; is out of the race — not drawn (fgt_cars.asm fgtc_cull_far), out of every
; car's way (its station far behind all of them: fgtl_gap, so nobody follows,
; passes or measures against it), out of reach (a little further into the
; water) — until FGTL_RHIDE from the splash; then it is put back on its own
; line at its last waypoint's station (fgtl_rescued: never ahead of where it
; went in), at rest, and drives on. Its lap and waypoint stand meanwhile: the
; place order moves past it honestly. A car going round the player's car
; (CAR_PASS PS_ROUND, its own maneuver) is not taken unless a contact holds
; it (CF_HIT): a rival never goes in by its own driving.
; State: CF_HIT bit 15 (the clock in the low bits), US_RFANY, US_RFISHN.
; Cost: nothing on the line; a compare a tick off it (fgtl_place).
FGTL_GONE  = $C000                      ; a station no car is near: behind every
                                        ; one (fgtl_gap: -16384 the short way)
FGTL_RHIDE = 150                        ; TICK: ok — race ticks, 1/60 s on either console: how long a
                                        ; rival is out of the race after it went in. Tuned so going in
                                        ; costs it what it costs the player (spec A7: 3-4 s, measured as
                                        ; A7 measures the player's — race ticks to a waypoint 20 on,
                                        ; against the same race unshoved): GREYWALL DAM waypoint 23,
                                        ; 120 ticks 2.90 s NTSC / 3.02 PAL, 140 3.25, 160 3.57
FGTL_SINK  = 24 * 4                     ; quarter texels further into the water it
                                        ; is put while it is out (beyond any road
                                        ; car's reach: FGT_CAR_RADIUS)
.assert FGTL_SINK < 256, error, "fgt_lines: the sink is not a byte for fgtl_dnf"
.pushseg
.segment "FARCODE"
; --- fgtl_rsplash_far: rival X's centre is on water ---------------------------
; CONTRACT fgtl_rsplash_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2 (just placed by fgtl_place, the floor under it water)
;   out:      a knocked rival: the splash, CF_HIT $8001, hidden and out of the
;             race (see above); the player's car or a rival going round it on
;             its own: nothing
;   clobbers: A, Y, N, Z, C, V, RC_MAG, RC_SGN, LN_T0; X kept
;   assumes:  called with jsl from fgtl_place
;   tail:     rtl
fgtl_rsplash_far:
    .a16
    .i16
    cpx #0
    beq @out                            ; (the player's car home on its line)
    lda a:CAR_HIT, x
    bne @in                             ; (held where a contact put it)
    lda a:CAR_PASS, x
    and #PS_ROUND
    beq @in
@out:
    .a16
    .i16
    rtl
@in:
    .a16
    .i16
    jsr fgtl_rspray
    ; ---- a little further into the water: along its right of travel, the
    ; side it is off its line ---------------------------------------------------
    lda #FGTL_SINK
    ldy a:CAR_LAT, x
    bpl :+
    lda #.loword(-FGTL_SINK)
:   .a16
    .i16
    sta a:LN_T0
    ldy a:CAR_NX, x
    jsr fgtl_dnf                        ; 1/16 texel
    .repeat 4
        cmp #$8000
        ror
    .endrepeat
    clc
    adc a:CAR_X, x
    and #FGT_WORLD_MASK
    sta a:CAR_X, x
    sta a:CAR_OX, x
    lda a:LN_T0
    ldy a:CAR_NY, x
    jsr fgtl_dnf
    .repeat 4
        cmp #$8000
        ror
    .endrepeat
    clc
    adc a:CAR_Y, x
    and #FGT_WORLD_MASK
    sta a:CAR_Y, x
    sta a:CAR_OY, x
    ; ---- out of the race until it is put back ------------------------------
    lda #$8001
    sta a:CAR_HIT, x                    ; (fgtl_tick: fgtl_rfish_far's tick)
    lda a:CAR_ST, x                     ; (where it went in, kept while it is out:
    sta a:CAR_CELL, x                   ;  a test reads it; fgtl_rescued resets it)
    lda #FGTL_GONE
    sta a:CAR_ST, x
    stz a:CAR_SPD, x
    stz a:CAR_SPF, x
    stz a:CAR_CTL, x
    stz a:CAR_MK, x
    stz a:CAR_MFROM, x
    stz a:CAR_PASS, x
    stz a:CAR_FOL, x
    stz a:CAR_LET, x
    ; ---- nobody follows it any more (each looks again on its turn: until
    ; then it held to its speed, 0) -------------------------------------------
    txa
    ora #FL_ON
    sta a:LN_T0
    ldy #2
@fo:
    .a16
    .i16
    lda a:CAR_FOL, y
    and #$0F
    cmp a:LN_T0
    bne :+
    lda #0
    sta a:CAR_FOL, y
:   .a16
    .i16
    iny
    iny
    cpy #FGT_CAR_STRIDE
    bcc @fo
    inc a:US_RFANY
    inc a:US_RFISHN
    rtl

; --- fgtl_rfish_far: a rival in the water, a tick -------------------------------
; CONTRACT fgtl_rfish_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2, CF_HIT bit 15 (the ticks since its splash + 1 below)
;   out:      the clock on; at FGTL_RHIDE the car back on its own line at its
;             last waypoint's station, at rest, its position there
;   clobbers: A, Y, N, Z, C, V, the scratch, the multiply scratch; X kept
;   assumes:  called with jsl from fgtl_tick (fgtl_tfish)
;   tail:     rtl
fgtl_rfish_far:
    .a16
    .i16
    lda a:CAR_HIT, x
    inc a
    sta a:CAR_HIT, x
    and #$7FFF
    cmp #FGTL_RHIDE
    bcs @back
    stz a:CAR_SPD, x
    stz a:CAR_CTL, x
    rtl
@back:
    .a16
    .i16
    jsl fgtl_rescued_l                  ; its own line, its last waypoint's
    stz a:CAR_SPD, x                    ; station, nothing running (CF_HIT 0)
    stz a:CAR_SPF, x
    stz a:CAR_CTL, x
    stz a:CAR_STUCK, x
    stz a:CAR_LOST, x
    lda #FGT_PROG_BIAS                  ; (fgtr_rescue_go's: at its waypoint)
    sta a:CAR_PROG, x
    stz z:RC_D2
    lda a:CAR_SF, x
    lsr
    lsr
    lsr
    lsr
    sta z:RC_T
    jsl fgtl_place_l                    ; there now, and no move from the water
    lda a:CAR_X, x
    sta a:CAR_OX, x
    lda a:CAR_Y, x
    sta a:CAR_OY, x
    dec a:US_RFANY
    rtl

; fgtl_rspray: the splash where rival X is on the screen (fgtc_project's last
; ground point for it), two of the effect sprites (fgt_fx.asm's round robin)
; and the thump — unless it is not on the screen, or the player's own spray
; holds the sprites. In/out A16 I16. Clobbers A, Y; X kept.
fgtl_rspray:
    .a16
    .i16
    lda a:US_FSPRAY
    bne @out
    lda a:FGTC_WANT, x
    cmp #FGTC_NONE
    beq @out
    lda a:FGTC_SX, x
    sec
    sbc #16
    sta a:LN_T0                         ; the left one's x (the right's: + 16)
    phx
    ldy #2
@one:
    .a16
    .i16
    lda 1, s
    tax
    lda a:FGTC_SY, x
    sec
    sbc #14
    pha                                 ; [y]
    ldx a:XD_NEXT
    lda #(FX_SPLASH << 8)
    sta a:FX_AGE, x
    pla
    sta a:FX_Y, x
    lda a:LN_T0
    and #$01FF
    sta a:FX_X, x
    clc
    adc #16
    sta a:LN_T0
    txa
    inc a
    inc a
    and #((FX_N - 1) * 2)
    sta a:XD_NEXT
    dey
    bne @one
    plx
    ; WIDTH-RISK: an A8 window for the effect's id, balanced sep/rep
    sep #$20
    .a8
    lda #SFX::splash
    jsl ::fgt_sfx_l
    rep #$20
    .a16
@out:
    .a16
    .i16
    rts
; WIDTH-RISK: stack balance in fgtl_rspray — PHX once, PLX once (I16, 2 bytes);
; each slot's PHA / PLA (A16, 2 bytes) pair inside the loop nets zero
.popseg

; --- fgtl_rwall_far: rival X's centre is in a wall (playtest 1, follow-up) ----
; A push (fgtl_bump: up to FGT_LN_ROOM from the centre line) or the rejoin
; after it can carry a rival's centre into a barrier beside the road — the
; dam's parapet, a street's wall, a hedge — and it drove on inside it (as
; over the water: the owner's "as if the surface is there"). Here its offset
; from its line comes back a texel toward the line and it is put again, until
; its centre is off the wall (or within FGT_LN_TARMAC of the line, the bake's
; own tarmac: the floor is not read there). Its maneuver is dropped (a rejoin
; is begun again from where it now is, on its next free tick — fgtl_tick),
; so the curve cannot carry it back in. The player's car (home on its line)
; never is. Recursive through fgtl_place (a texel a level, at most 22 —
; FGT_LN_ROOM less FGT_LN_TARMAC; one or two in practice: a push is a texel).
.pushseg
.segment "FARCODE"
; CONTRACT fgtl_rwall_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       X = car * 2 (just placed by fgtl_place, the floor under it WALL)
;   out:      a rival: CAR_LAT nearer its line, CAR_MK / CAR_MFROM 0, put again
;             (fgtl_place: position, heading, surface); the player's car: nothing
;   clobbers: A, Y, N, Z, C, V, RC_T, the scratch; X kept
;   assumes:  called with jsl from fgtl_place
;   tail:     rtl
fgtl_rwall_far:
    .a16
    .i16
    cpx #0
    beq @out
    stz a:CAR_MK, x
    stz a:CAR_MFROM, x
    lda a:CAR_LAT, x
    bmi @neg
    sec
    sbc #256
    bcs @set
    lda #0
    bra @set
@neg:
    .a16
    .i16
    clc
    adc #256
    bcc @set
    lda #0
@set:
    .a16
    .i16
    sta a:CAR_LAT, x
    lda a:CAR_SF, x
    lsr
    lsr
    lsr
    lsr
    sta z:RC_T
    jsl fgtl_place_l
@out:
    .a16
    .i16
    rtl
.popseg
