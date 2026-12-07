; forge_gt.inc — SUPERFORGE GT: the rail's assemble-time constants that are
; neither addresses (the allocator's) nor camera geometry (fgt_camera.inc).

; FGT_PROF n: stamp the PPU's scanline into US_PROF[n] — a profiling build's
; instrument (make forge_gt FGT_DEFS="-D FGT_PROFILE"); nothing in a normal
; build. Clobbers A.
; WIDTH-RISK: entry and exit A16/I16; one balanced A8 window.
.macro FGT_PROF n
  .ifdef FGT_PROFILE
    sep #$20
    .a8
    lda a:$2137
    lda a:$213F
    lda a:$213D
    xba
    lda a:$213D
    and #1
    xba
    rep #$20
    .a16
    sta f:::US_PROF_LONG + (n) * 2
  .endif
.endmacro

; FGT_HPROF n, aw: the ENGINE-SOUND profiling build's stamp (FGT_ENGPROF; not
; with FGT_PROFILE, whose stamps share US_PROF): the beam's line AND dot at
; point n, as US_PROF[2n] = V, US_PROF[2n+1] = H (a dot is 4 master clocks),
; so a bracket of a few dozen cycles is measurable (tools/fgt/engine_cost.py).
; Nothing in a normal build. Clobbers A; flags; aw = the caller's A width.
; WIDTH-RISK: php / plp around one A8 window; aw re-asserts the caller's A
; width for the assembler after the plp (I untouched).
.macro FGT_HPROF n, aw
  .ifdef FGT_ENGPROF
    php
    sep #$20
    .a8
    lda a:$2137
    lda a:$213F
    lda a:$213D
    sta f:::US_PROF_LONG + (n) * 4
    lda a:$213D
    and #1
    sta f:::US_PROF_LONG + (n) * 4 + 1
    lda a:$213C
    sta f:::US_PROF_LONG + (n) * 4 + 2
    lda a:$213C
    and #1
    sta f:::US_PROF_LONG + (n) * 4 + 3
    plp
    .if (aw) = 16
        .a16
    .else
        .a8
    .endif
  .endif
.endmacro

; FGT_CPROF n: the CONES' profiling build's stamp (FGT_CONEPROF, built beside
; the game: make forge_gt_coneprof; tools/fgt/cone_cost.py) — FGT_HPROF's line
; and dot, US_PROF[2n] = V, US_PROF[2n+1] = H, at an A16 site. Nothing in a
; normal build. Clobbers A.
; WIDTH-RISK: php / plp around one A8 window; entry and exit A16 (I untouched).
.macro FGT_CPROF n
  .ifdef FGT_CONEPROF
    php
    sep #$20
    .a8
    lda a:$2137
    lda a:$213F
    lda a:$213D
    sta f:::US_PROF_LONG + (n) * 4
    lda a:$213D
    and #1
    sta f:::US_PROF_LONG + (n) * 4 + 1
    lda a:$213C
    sta f:::US_PROF_LONG + (n) * 4 + 2
    lda a:$213C
    and #1
    sta f:::US_PROF_LONG + (n) * 4 + 3
    plp
    .a16
  .endif
.endmacro

; FGT_PROF5 n: FGT_PROF n for car 5 alone (X = car * 2 = 10) — the profiling
; build's view inside one rival's tick (tools/fgt/rival_cost.py --parts).
; Nothing in a normal build. Clobbers A; flags.
; WIDTH-RISK: entry and exit A16/I16 (FGT_PROF's balanced A8 window).
.macro FGT_PROF5 n
  .ifdef FGT_PROFILE
    cpx #10
    bne :+
    FGT_PROF n
:
  .endif
.endmacro

; joypad bit masks ($4218 auto-read layout; shifts, not addresses)
JOY_B      = 1 << 15
JOY_Y      = 1 << 14
JOY_SELECT = 1 << 13
JOY_START  = 1 << 12
JOY_UP     = 1 << 11
JOY_DOWN   = 1 << 10
JOY_LEFT   = 1 << 9
JOY_RIGHT  = 1 << 8
JOY_A      = 1 << 7
JOY_X      = 1 << 6
JOY_L      = 1 << 5
JOY_R      = 1 << 4

; --- the cars block (state.toml `cars`): field f of car c at f * 12 + c * 2 ---
FGT_N_CARS     = 6
FGT_CAR_STRIDE = FGT_N_CARS * 2         ; bytes per field
FGT_CAR_FIELDS = 70
.enum
    CF_X                        ; world position, whole texels
    CF_Y                        ;   (CF_Y = CF_X + 1: the axis-pair rule)
    CF_FX                       ; sub-texel fraction, 0..255
    CF_FY
    CF_OX                       ; last frame's position (a wall puts it back)
    CF_OY
    CF_H                        ; heading, 65536 = a turn
    CF_VD                       ; direction of travel (same units)
    CF_SPD                      ; speed, 8.8 texels per frame
    CF_SPF                      ; ...and 8 more fraction bits below it
    CF_MODEL                    ; car model, 0..7
    CF_PAINT                    ; paint ramp, 0..7
    CF_CTL                      ; this frame's controls (CTL_* bits)
    CF_WP                       ; the last racing-line waypoint passed
    CF_LAP                      ; laps begun (0 = not yet over the line)
    CF_SURF                     ; surface under the car (art bible codes)
    CF_ACCROW                   ; the car's acceleration row (its offset
                                ;   in US_ACCROW, built by fgtr_stats from
                                ;   its engine and gearbox) and its rows in
    CF_GRIPROW                  ;   the stat tables (byte offsets into
    CF_STEERROW                 ;   fgt_stats.bin), fixed for the race
    CF_VMAX                     ; top speed, 8.8
    CF_BRAKE                    ; braking, 8.8 per frame
    CF_AISPD                    ; rival's pace: advised speed scale, 128 = 1.0
    CF_PLACE                    ; finishing place (0 = still racing)
    CF_TURN                     ; rival's heading change per frame (signed)
    CF_STUCK                    ; ticks spent on the throttle and going nowhere
    CF_LOST                     ; ticks spent moving without reaching a waypoint
    CF_PROG                     ; how far past its last waypoint, along the
                                ; line there (texels + FGT_PROG_BIAS)
    CF_AITOP                    ; the speed this car's DRIVER takes it to on a
                                ; straight: its top speed, less what it leaves
    ; ---- a FOLLOWER: a rival following the circuit's baked lines
    ; (fgt_lines.asm; tools/fgt/lines_bake.py). Unused for the player's car.
    CF_ST                       ; its station on the lap (about 16 texels of centre line)
    CF_SF                       ; ...and how far into it: 1/256 texel, 0..4095
    CF_LN                       ; the line it is on (0..FGT_LN_NL-1), or a lane
                                ; (FGT_LN_NL, FGT_LN_NL + 1) at the start
    CF_HOME                     ; the line it goes back to after a pass
    CF_LAT                      ; how far it is off that line: 8.8 texels, + right
    CF_MP                       ; a maneuver's run done, 1/16 texel
    CF_MK                       ; the maneuver's run, log2 texels (0: none)
    CF_ML0                      ; ...and its size (quarter texels, signed)
    CF_MHA                      ; ...and its steepest turn (65536ths / 8)
    CF_TGT                      ; the line's pace for this car at this cell (8.8)
    CF_CELL                     ; the cell and line CF_TGT is for (line * 512 + cell)
    CF_QX                       ; the line's point at this station (12.4 texels)
    CF_QY
    CF_QDX                      ; ...to the next station's (12.4)
    CF_QDY
    CF_NX                       ; the right of travel at this station (8.8)
    CF_NY
    CF_NDX                      ; ...to the next station's
    CF_NDY
    CF_HH                       ; the line's heading at this station (65536ths)
    CF_HD                       ; ...to the next station's
    CF_PASS                     ; passing: the car being passed * 2 + 1, + 128 if
                                ; yielding (0: on its own line)
    CF_HIT                      ; ticks since a contact still to run before it may rejoin
    CF_D16                      ; its line's offset at this station (1/16 texel)
    CF_TGTE                     ; ...its pace, eased by the catch-up (8.8)
    CF_MFROM                    ; changing line: the old line + 1 (0: a rejoin)
    CF_DD0                      ; ...the old line less the new at this station
    CF_DDD                      ;   (quarter texels), and its change to the next
    CF_FOL                      ; following a car it cannot pass: that car * 2 | 1
    CF_PX0                      ; the centre line's point at this station (12.4)
    CF_PY0
    CF_PX1                      ; ...and at the next (12.4)
    CF_PY1
    CF_TAN                      ; the tangent's heading at the next station
                                ; (fgt_sin byte offset: 2048 a turn)
    CF_HELD                     ; its turns spent held up behind a slower car
                                ; (fgt_lines.asm fgtl_pass: FGT_LN_PATIENCE)
    CF_LET                      ; ticks left lifting to let a held-up car by
    CF_PCAR                     ; the car directly ahead it measures its pace
                                ; against (car * 2 | 1; 0: none) ...
    CF_PACC                     ; ...and its pace over that car's at the same
                                ; places, a running sum (fgtl_meas: "genuinely
                                ; quicker" — only such a car asks to be let by)
    CF_ABRT                     ; a pass that gave up: the car * 2 | 1 (low
                                ; byte) and its window (high): not retried on
                                ; that car with a window no longer
    CF_PGAP                     ; passing: the gap at the last check (low byte,
                                ; signed: fgtl_pass — a pass that gains nothing in
                                ; FGT_LN_GAIN turns gives up) and the pass's
                                ; window (high byte: CF_ABRT's, should it give up)
    CF_AISPDD                   ; (int9) CF_AISPD on a dirt cell (fgtr_stats:
                                ; FGT_OFF_AISPDD, times the driver's share)
    CF_LSURF                    ; (int9) a follower's line's surface at its cell:
                                ; SURF_ROAD or SURF_DIRT (fgtl_pace, from the
                                ; circuit's dirt cells; fgtl_place writes it)
.endenum
.assert CF_LSURF + 1 = FGT_CAR_FIELDS, error, "forge_gt.inc: the car field list does not match FGT_CAR_FIELDS"

; this frame's controls
CTL_GAS   = 1 << 0
CTL_BRAKE = 1 << 1
CTL_HAND  = 1 << 2              ; the handbrake: the one way to ask for a slide

; this frame's race events (state.toml `ev`). The low byte is what the sound
; reads in an 8-bit window; EV_PAUSE is in the high byte.
EV_COUNT   = 1 << 0             ; a countdown light came on
EV_GO      = 1 << 1             ; the start
EV_LAP     = 1 << 2             ; the player began another lap
EV_FINAL   = 1 << 3             ; ...and it is the last one
EV_FINISH  = 1 << 4             ; the player took the flag
EV_WALL    = 1 << 5             ; the player touched a barrier
EV_CONTACT = 1 << 6             ; the player touched another car
EV_SHIFT   = 1 << 7             ; the player's car changed gear
EV_PAUSE   = 1 << 8             ; pause was switched on or off

EV_RESCUE  = 1 << 9             ; the player's car was put back on the line
EV_CONE    = 1 << 11            ; (new tracks) the player's car knocked a cone down
EV_BOOST   = 1 << 10            ; a rocket start's boost began (fgtr_rocket)

; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_HARD_HOLD   = 60            ; HARD: ticks a rescued player's car is held at
                                ; rest before the throttle works (a second)

; --- the rocket start (fgt_race.asm fgtr_rocket; design §1.1) ---------------
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_ROCKET_WIN  = 60            ; the window: US_TIMER below this, from the
                                ; last beep (59) to the green (0) — one second
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_BOOST_TICKS = 45            ; the boost lasts this long (three quarters of a second)...
; TICK: ok — a per-tick acceleration, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_BOOST_ACC   = 1311          ; ...pulling this much more: 1/65536 texel a
                                ; tick a tick (0.020; a HALCYON C pulls 0.022
                                ; off the line, so about twice its own pull).
                                ; Round-4 remediation (the owner: "it should
                                ; be pretty obvious when you nail the start
                                ; time"): from mid-grid a nailed start passes
                                ; the car beside within the first second (+21
                                ; to +31 texels on three circuits, a plain
                                ; start -3 to -12) and is 57-75 texels up on
                                ; a plain one at two seconds (it was 0.010 for
                                ; 30 ticks: +13 to +15 at one second, level
                                ; with that car). docs/audit/forge_gt-round4-
                                ; race-remediation-1.md

FGT_REV_STEPS  = 24             ; the engine ladder: rev steps (one sound each)
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_WRONG_HOLD = 90             ; frames against the lap before WRONG WAY shows

; surface codes (docs/fgt/art_bible.md section 3)
SURF_ROAD  = 0
SURF_KERB  = 1
SURF_GRASS = 2
SURF_SAND  = 3
SURF_WALL  = 4
SURF_START = 5                  ; the start / finish line: road
SURF_PAINT = 6                  ; painted run-off: road
SURF_DIRT  = 7                  ; (int9) dirt: the circuit, not run-off — its own
                                ; grip (FGT_OFF_GRIPD), 3/4 of the pull, 13/16 of
                                ; the brakes, a wider held slip; no cap, no drag
SURF_WATER = 8                  ; (new tracks, phase 2) water: a car on it is
                                ; fished out. Until then: road, like any code
                                ; the kernel does not name
SURF_CONE  = 9                  ; (new tracks) a knock-down cone, one cell: ROAD
                                ; to every car's physics, sound and smoke; the
                                ; PLAYER's car knocks it down (fgt_cones.asm)
SURF_CNEAR = 10                 ; ...and a road cell touching one (the
                                ; converter's mark, tools/fgt/tracks_convert.py
                                ; mark_cone_near): road; the cone test's gate
; (the kernel folds the start line and painted run-off into SURF_ROAD when it
; reads the surface, so a car's CF_SURF is only ever road, kerb, grass, sand,
; wall or dirt; "off the road" is SURF_GRASS..SURF_WALL, never dirt)

; --- the save block (state.toml `sav`, 64 bytes) -----------------------------
SV_MAGIC   = 0                  ; 'F', then the format's version (SV_VER)
SV_VER     = 1                  ; the save format's version: FGT_SAVE_VERSION.
                                ; A slot whose version is not this one is an
                                ; empty slot (NEW GAME): no migration. BUMP IT
                                ; whenever the layout or the meaning of any
                                ; byte changes (design.md §3 "The career")
FGT_SAVE_VERSION = 4            ; 4: lap times (a career's best lap on each
                                ; circuit, SV_PB, and the block 72 bytes; the
                                ; course-record block beside the careers).
                                ; 3: tuning phase 1's remediation (the
                                ; class lists re-tiered, the part lines changed,
                                ; the works parts: a parts mask means another
                                ; car; phase 2's new lines keep every part on
                                ; its list, so a mask still names the same
                                ; parts). 2: tuning phase 1 (parts by class,
                                ; ceilings). The first format had 'G' ($47)
SV_SUM     = 2                  ; u16: the sum of the words from SV_CREDITS on
SV_CREDITS = 4                  ; four BCD bytes, low byte first
SV_CAR     = 8                  ; the garage slot in use (>= FGT_GARAGE: none)
SV_PROG    = 9                  ; the newest event unlocked
SV_DAY     = 10                 ; u16: races run
SV_CARS    = 12                 ; FGT_GARAGE records of SVC_REC bytes
SV_BEST    = 36                 ; best place per event (0 = not yet run)
SV_NAME    = 48                 ; the driver's three initials (ASCII)
SV_OPT     = 51                 ; the options (OPT_* bits)
OPT_MPH    = 1 << 0             ; speeds in mph (and the parts in that spelling)
OPT_MANUAL = 1 << 1             ; the player changes gear: L down, R up
OPT_HARD   = 1 << 2             ; difficulty HARD (design §1.2 "Difficulty"):
                                ; (max modes) set whenever the level is HARD
                                ; or above, so a reader of the bit sees "not
                                ; NORMAL" — the level itself is SV_LEVEL
SV_LEVEL   = 52                 ; (max modes) the difficulty level, 0..10
                                ; (FGT_LV_*): 0 NORMAL, 1 HARD, 2..10 MAX,
                                ; MAX 2X .. MAX 9X. Was a spare byte (summed,
                                ; zero in every career saved before it), so a
                                ; career with 0 here reads its level from
                                ; OPT_HARD: an old HARD career is HARD. No
                                ; format bump (fgt_level.asm fgt_level_far)
SV_LAST    = 53                 ; the player's place in the last race run
                                ; (1..6; 0 = none yet): the grid slot of the
                                ; next race (fgtr_arm)
FGT_N_FIRST = 6                 ; (new tracks) the first-visit circuits, layouts
                                ; 0..5: the battery's six SV_PB words and its
                                ; six RV_PB words (layouts 6..11). FIXED — the
                                ; battery's layout; FGT_N_CIRCUITS (fgt_tracks
                                ; .inc: the circuits, a sky and a name each) is
                                ; eleven and sizes nothing in a save block
SV_PB      = 54                 ; u16 x FGT_N_FIRST (54..65): the career's
                                ; best lap on each circuit's FIRST visit (track
                                ; layouts 0..5), in race ticks (1/60 s; 0 = no
                                ; lap there yet); (revisits) a revisit's is in
                                ; the career's RV block (RV_*). Lap times and
                                ; records: design.md §3
SV_FINAL   = 66                 ; each garage car's final drive (int9 M2): two
                                ; bits a slot, slot k at bits 2k..2k+1 — 0
                                ; STANDARD, 1 SHORT, 2 LONG (3 reads as 0). A
                                ; zeroed byte is every car STANDARD, so a
                                ; career saved before it reads as it was: no
                                ; format bump
SV_CHAMP   = 71                 ; the CHAMPION mark (the ending): the highest
                                ; difficulty level the GRAND FINAL has been won
                                ; at, + 1 (1 NORMAL, 2 HARD, 3..11 MAX ..
                                ; MAX 9X); 0 never won. Raised by RESULTS
                                ; (fgt_end.asm fgen_win_far), never lowered. A
                                ; zeroed byte is "never", so a career saved
                                ; before it reads as it was: no format bump
SV_MRUN    = 67                 ; (int17) the MAX run: each MAX level is a
                                ; fresh climb from ROOKIE CUP 1 (the owner).
                                ; Low nibble: the newest event open on the
                                ; top open MAX level (0..11); high nibble: the
                                ; level the run belongs to (FGT_LV_MAX..). A
                                ; run that is not the top open level's reads
                                ; as 0 (only ROOKIE CUP 1), so a zeroed byte —
                                ; every career saved before it — is right: no
                                ; format bump (fgt_level.asm fgt_prog_far)
                                ; bytes 68..70: spare (summed)
FGT_OPEN_CREDITS = $05000000    ; a DEBUG session's purse, at least (BCD: 5,000,000
                                ; CR: the eight cars' prices ten times over)
FGT_SLOTS  = 3                  ; careers the battery holds
FGT_SLOT_DEBUG = $FF            ; US_SLOT in a DEBUG session: no slot of the
                                ; battery's (fgt_save writes nothing to a slot
                                ; past FGT_SLOTS, so it cannot alias one)
.assert FGT_SLOT_DEBUG >= FGT_SLOTS && FGT_SLOT_DEBUG < 256, error, "forge_gt: the DEBUG session's slot is a real slot"
SV_SIZE    = 72                 ; (64 until format 4)
; --- (revisits) a career's revisit best laps (state.toml `rvpb`; battery
; claim fgt_rvpb_ram, RV_SIZE a slot, beside the careers' fgt_save_ram) ------
; A block of its own, so the career block keeps its layout and format: a
; career saved before the revisits has no valid RV block (its magic or sum
; fails) and reads as no revisit best lap anywhere. Erased with the career.
RV_MAGIC   = 0                  ; 'P', then the save format's version
RV_SUM     = 2                  ; u16: the magic plus every word from RV_PB on
RV_PB      = 4                  ; u16 x FGT_N_FIRST: the best lap on each of
                                ; layouts 6..11 (word = layout - 6), race ticks
RV_SIZE    = RV_PB + FGT_N_FIRST * 2
SVC_MODEL  = 0                  ; a garage record: model (>= 8: empty)
SVC_PAINT  = 1
SVC_PARTS  = 2                  ; 24-bit mask of fitted parts
SVC_LEVEL  = 5                  ; (max modes) the level the car was bought at:
                                ; its resale is 60 % of what was paid then
                                ; (a spare byte until then: 0, NORMAL's price)
SVC_REC    = 6

; --- the difficulty ladder (max modes; design.md §1.2 "Difficulty") ----------
FGT_LV_NORMAL = 0
FGT_LV_HARD   = 1
FGT_LV_MAX    = 2               ; MAX; MAX nX is level n + 1 (n = 2..9)
FGT_LV_N      = 11              ; levels, NORMAL .. MAX 9X
FGT_LV_STEP   = 10              ; per cent a MAX step adds (MAX nX: n * 10 %)
FGT_MONEY_COST  = 0             ; fgt_money_far's kinds: a price, the result in
FGT_MONEY_PRIZE = 1             ; US_MONEY; a prize, the same; the race's
FGT_MONEY_RES   = 2             ; prize, in US_MONEY + 8 (RESULTS keeps it)
FGT_GARAGE = 4
FGT_N_PAINTS = 8                ; alternative body ramps; a paint value at or
FGT_PAINT_OWN = 255             ; above that keeps the model's own colours
.assert SV_CARS + FGT_GARAGE * SVC_REC = SV_BEST, error, "forge_gt.inc: the garage does not end where the best-place table starts"

; --- the course records (state.toml `rec`; battery claim fgt_lrec_ram) ------
; (int26) One block for the whole cartridge, shared by every career: a table
; for each difficulty level (NORMAL, HARD, MAX .. MAX 9X), each table every
; track layout's quickest lap at that level (revisits: twelve, a circuit's
; revisit its own) and the three initials of whoever holds it. Its own magic
; word ('L', then FGT_LREC_VERSION — NOT the careers' FGT_SAVE_VERSION, so the
; careers never move for it) and checksum; a block that fails either is built
; again from the seeds (fgt_rec_seed, GENERATED by tools/fgt/rec_seeds.py:
; each level's leading car), with any player's record from the int20..int25
; single table (below) moved in (fgt_save.asm fgsv_rec_boot_far). Erasing a
; career does not touch it.
LR_MAGIC   = 0                  ; 'L', then FGT_LREC_VERSION
LR_SUM     = 2                  ; u16: the magic plus every word from LR_TAB on
LR_TAB     = 4                  ; FGT_LV_N tables (a level each) of LR_LEVEL bytes,
LR_LEVEL   = FGT_N_TRACKS * 6   ;   each FGT_N_TRACKS records (CR_REC, below)
LR_SIZE    = LR_TAB + FGT_LV_N * LR_LEVEL
; The per-level block's own format, FGT_LREC_VERSION — GENERATED (fgt_game.inc,
; tools/fgt/gen_game_data.py LREC_VERSION), with:
;   FGT_LREC_V1  = 1    int26..int29's block: every layout's records as those
;                       builds had the layouts
;   FGT_LREC_NEW = $80  (new tracks) a block that has met the new circuits:
;                       its version is this | the mask of the layouts 6..10
;                       (bit 0 = layout 6) whose records it was RESEEDED for —
;                       they were another track's, the revisit that layout was
;   FGT_NEW_MASK        the layouts that are new circuits in this build
;                       (art/fgt/tracks/track_defs.py WIRED)
;   FGT_LREC_VERSION = FGT_LREC_NEW | FGT_NEW_MASK
; A block of an older version of either kind is MIGRATED at power-on
; (fgt_save.asm fgsv_rec_boot_far): the layouts new since it was written take
; this build's seeds at every level; every other record is kept.
.assert FGT_LREC_VERSION = FGT_LREC_NEW | FGT_NEW_MASK && FGT_NEW_MASK < 32 && FGT_LREC_V1 = 1, error, "forge_gt.inc: the per-level block's version is not the new circuits' mask"
; Each record, in either block:
CRR_TIME   = 0                  ;   u16: the record, race ticks
CRR_NAME   = 2                  ;   the holder's three initials (ASCII)
CR_REC     = 6                  ;   (and a zero byte)
.assert LR_LEVEL = FGT_N_TRACKS * CR_REC, error, "forge_gt.inc: a level's table is not a record a layout"
; The int20..int25 single table (battery claim fgt_rec_ram, at the same place
; as ever): one record a layout for every level, magic 'R' then
; FGT_SAVE_VERSION. Read once at power-on to move its records in; never
; written again.
CR_MAGIC   = 0                  ; 'R', then the save format's version
CR_SUM     = 2                  ; u16: the magic plus every word from CR_TAB on
CR_TAB     = 4                  ; FGT_N_TRACKS records (a layout each) of CR_REC bytes
CR_SIZE    = CR_TAB + FGT_N_TRACKS * CR_REC
; (int26) fgsv_rec_boot_far's scratch (state.toml `recm`, words)
RM_O       = 0                  ; the old record's offset from CR_TAB (6 a layout)
RM_TH      = 2                  ; its layout << 8
RM_W0      = 4                  ; its words: the time,
RM_W1      = 6                  ;   initials 0 and 1,
RM_W2      = 8                  ;   initial 2 | layout << 8 (as fgt_rec_past holds them)
RM_LV      = 10                 ; the level it goes to ($FFFF: no career yet)
RM_END     = 12                 ; a loop's end / the career's level byte
FGT_MAX_LAPS = 6                ; the most laps an event has (US_LAPT's size)
RES_NEW_PB = 1                  ; (bit 0) US_RES_REC: the race's best lap was a new personal best...
RES_NEW_CR = 2                  ; (bit 1) ...and a new course record

; --- the race's orders (state.toml `grid`): one record per car ---------------
GR_MODEL = 0
GR_GEAR  = 1                    ; (GR_MODEL's high byte) the car's gearing: bit
                                ; 0 its gearbox slot (1: its class's gearbox
                                ; part fitted), bits 1..2 its final drive
GR_PAINT = 2
GR_LV    = 4                    ; five words: acc, top, grip, brk, hnd
GR_DRV   = 14                   ; the rival's driver (fgt_driver_tab); 0 for the player
GR_REC   = 16

FGT_PAGE_HOME    = 0
; US_ENDARM (the ending, engine/features/fgt_end): what of it is armed
FGT_ENDARM_ON    = 1            ; its sprites, 8x8 OBJ size and colour math
FGT_ENDARM_ROLL  = 2            ; the credits roll: the NMI writes US_ENDVOFS
                                ; to BG3VOFS (fgt_text_bg.asm fgtb_vofs_nmi)
FGT_PAGE_EVENTS  = 4            ; where EXIT TO MENU lands (fgt_pause.asm)
FGT_PAGE_RESULTS = 5
FGT_PAGE_FILE    = 6

; --- (new tracks) a layout's parameter record (main.asm fgt_lparam_tab) --------
LP_CIRCUIT = 0                  ; its circuit: the name and the sky (0..10)
LP_REACH   = 1                  ; the waypoint box's reach, texels (Chebyshev)
LP_FLAGS   = 2                  ; LPF_*
LP_PHYS    = 3                  ; the road's physics profile (phase 2: 0 tarmac,
                                ; 1 cobble, 2 ice)
LP_PLAIN   = 4                  ; the tile a knocked cone's cell is redrawn as
LP_MMUL    = 5                  ; the minimap's multiplier (3: the whole world, as ever)
LP_MOX     = 6                  ; its origin, sixteen texels a unit
LP_MOY     = 7
LP_REC     = 8                  ; bytes a layout
LPF_STRICT = 1 << 0             ; strict gates: no lost-line seek; OFF COURSE,
                                ; then the rescue (FGT_STRICT_*)
LPF_CONES  = 1 << 1             ; cones on the floor (SURF_CONE): fgt_cones.asm
LPF_WATER  = 1 << 2             ; water on the floor (SURF_WATER): phase 2

; (new tracks) a road physics profile's record (fgt_race.asm fgt_prof_tab,
; from fgt_game.inc's FGT_PROF<p>_*), and the same words in low RAM (US_PHYS)
PF_GRIP = 0                     ; the grip table's offset in the stats blob
PF_AISPD = 2                    ; the rivals' pace row's
PF_PULL = 4                     ; eighths of the pull (accel0 and the launch cap)
PF_BRAKE = 6                    ; eighths of the brakes (and the followers' braking)
PF_CAP = 8                      ; the launch's traction cap
PF_HOLD = 10                    ; the nose's lead under steering alone
PF_HOLD1 = 12                   ; ...+ 1
PF_BACK = 14                    ; a tick: a lead past the hold coming back
PF_FREE = 16                    ; the slip that scrubs no speed
PF_MAX = 18                     ; a slide's most (handbrake, run-off)
PF_SQUEAL = 20                  ; the slip the tyres squeal at ($FFFF: never — ice)
PF_SMOKE = 22                   ; the slip that throws smoke (ice: its spray)
PF_RUMBLE = 24                  ; ticks between the road's own rumbles (0: none)
PF_OFFFX = 26                   ; the effect the run-off throws (fgt_fx.asm: dust; ice: the white spray)
PF_REC = 28
SF_SM_DARK = 1                  ; scene_mgr: the mid-scene forced blank (fgt_water.asm's reseed)
PHYS_TARMAC = 0
PHYS_COBBLE = 1
PHYS_ICE = 2

; --- the race's fixed rules -------------------------------------------------
FGT_SEEK_LOOK  = 24             ; a car that has lost the line looks this many
FGT_SEEK_REACH = 96             ; waypoints ahead, this far either side...
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LOST_SEEK  = 120            ; ...once it has moved this long without one,
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_LOST_TICKS = 600            ; and is put back on the line after this long
FGT_PROG_BIAS  = 1 << 14        ; CF_PROG's zero
FGT_STUCK_SPD  = 1 << 6         ; a quarter texel a tick: slower than this on
                                ; the throttle is going nowhere
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_STUCK_TICKS = 90            ; ...and this long of it is stuck: back to the line
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_STUCK_BACK  = 8             ; a tick that moved the car a texel takes this
                                ; much off the count (it leaks; it is not cleared)
; (new tracks) the waypoint reach is the LAYOUT's (US_WPREACH, from its
; parameter record: 40 texels Chebyshev, or a constant corridor's half width
; + 12 — tools/fgt/trackgeom.py CenterLine.reach)
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_STRICT_WARN  = 120          ; a strict layout (LPF_STRICT): this long moving
                                ; without a waypoint, OFF COURSE shows...
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_STRICT_TICKS = 240          ; ...and this long, the car is back at its last
                                ; waypoint, at rest (no lost-line seek there:
                                ; a cut through the cones never counts)
; TICK: ok — a debounce for the place badge, counted in measurements of the running order (one a frame)
FGT_PLACE_HOLD  = 12            ; the badge's tally (one for each count that differs
                                ; from the place shown, less one for each that
                                ; agrees) at which the badge takes the count
; TICK: ok — frames of picture work after a rescue, on either console; not a game rate
FGT_STREAM_EASE = 8             ; frames the map streamer runs at half pace once
                                ; it starts again after a rescue
; TICK: ok — frames of picture work the streamer stands aside for, on either console; not a game rate
FGT_STREAM_HOLD = 2             ; frames the map streamer waits after a rescue
FGT_STREAM_LATE = 75            ; camera d: a frame whose race tick ends with the
                                ; beam on this picture line or later streams only
                                ; once two tiles behind (race.asm, fgt_stream
                                ; FGTS_ONE)
FGT_SUB_CATCH   = 1 << 0        ; US_SUB: this is a frame's SECOND tick (PAL) — a
                                ; press was taken by the first
FGT_SUB_FIRST   = 1 << 1        ; US_SUB: a second tick follows this one in the
                                ; same frame — the picture's work can wait for it
; TICK: ok — frames of a fade, like the screen's own: a look, not a game rate
FGT_MUSIC_HOLD  = 2              ; frames the music is held silent before a waiting song loads
FGT_MUSIC_STEP  = 2              ; levels a frame the flag's sting path falls (int24's, linear)
; The transitions (main.asm fgt_music_tick, fgt_frame): the music falls one
; step of the curve a frame, FGT_MPOS steps from full to silent, while the
; screen stays up; the screen's own fade-out (15 frames) starts when the music
; is FGT_SCREEN_OUT steps from silence, so both reach black together. A new
; song comes in FGT_MUP steps a frame, on the same curve, once it is running.
; TICK: ok — frames of a fade, like the screen's own: a look, not a game rate
FGT_MPOS        = 45            ; the curve's steps: 45 frames (0.75 s) down
FGT_MUP         = 3             ; steps a frame up: 15 frames (0.25 s)
                                ; TICK: ok — frames of a fade or a card, like the screen's own: a look, not a game rate
FGT_SCREEN_OUT  = 15            ; the screen's fade-out, frames (fade.asm: a level a frame)
                                ; TICK: ok — frames of a fade or a card, like the screen's own: a look, not a game rate
FGT_CONFIRM     = 12            ; frames the title's START effect (menu_select:
                                ; a5 for 5 ticks, e6 for 16) sounds, measured on
                                ; the S-DSP from its key-on: the music's fade
                                ; starts after it
                                ; TICK: ok — an effect's length in frames of picture (the effect itself is driver-timed): a look, not a game rate
FGT_SILENT_DLY  = 8             ; no song sounding at a transition's start (the
                                ; pause's way out): frames before the nought is
                                ; sent — int24's linear fall from full, so the
                                ; song loads on the frame it did
FGT_SONG_SLICE  = 1 << 9        ; bytes of a song sent to the audio CPU a frame
; TICK: ok — bytes a frame, a load's pace, not a game rate
FGT_BOOT_SLICE  = 304           ; ...from power-on to the title's song. The
                                ; title's bank (common data, then the song) must
                                ; take 72 frames at this pace, so that its first
                                ; note is on frame 95 (91 on PAL) and the hook
                                ; on the intro's choreography
                                ; (tests/test_fgt_audio_banks.py). int24's title
                                ; bank is 19 KB, so the pace is 304 (656 for
                                ; libswap's 44.6 KB bank) and banks.json pads it
                                ; to 64 + 8 frames ("boot_pad"; `audio_banks.py
                                ; report` prints the frames)
; TICK: ok — bytes a call, a load's pace, not a game rate
FGT_BLOCK_SLICE = 800           ; ...the menu's exit finishing a song's load in
                                ; one go behind the blank screen (TAD's most)
; TICK: ok — bytes a call, a load's pace, not a game rate
FGT_CARD_SLICE  = 64            ; ...a bank's reload under the LOADING card: a
                                ; slice a call (~21 lines), as many calls a
                                ; frame as fit before FGT_CARD_LINE (main.asm
                                ; fgt_card_frame), so the card animates and
                                ; the frame keeps inside its budget
FGT_CARD_LINE   = 176           ; the beam line the card's loading stops at
FGT_VBLANK_LINE = 225           ; the first line of the VBlank (224-line mode)
FGT_CARD_ROW    = 13            ; LOADING's cell on the text layer: row 13,
FGT_CARD_COL    = 12            ; columns 12..18 (the middle of the screen)
; The front end's bank reloads (title -> menu, menu -> race, race -> RESULTS,
; EXIT TO MENU, RESULTS -> the ending, the ending -> HOME) each run under the
; LOADING card (fgt_screen_card.asm, shown by the menu), a slice a frame, and
; the new screen comes up once the bank's common data is in: its effects play
; from its first frame (the driver plays none while its loader runs: audit-1
; A1-1). int24's FGT_FRONT_BLOCK (the reload finished in one go behind a black
; screen) is gone with it.
; TICK: ok — bytes a frame, a load's pace, not a game rate
FGT_RACE_SLICE  = 384           ; ...a bank's reload in the race scene before
                                ; the green (one the menu's exit did not finish:
                                ; the audio CPU takes ~0.32 line a byte, and 512
                                ; bytes ran the grid's frames past their end, a
                                ; skipped frame each). A song-only load there
                                ; (RESTART RACE) keeps FGT_SONG_SLICE, as int23
; TICK: ok — bytes a frame, a load's pace, not a game rate
FGT_STING_SLICE = 1 << 6        ; ...while the race runs on after the flag: the
                                ; sting loads under a running race, and the
                                ; audio CPU takes ~0.3 scanline a byte, so the
                                ; menu's slice put a whole sting (276 bytes,
                                ; ~85 lines) on ONE frame — over a PAL two-tick
                                ; frame's 312 (audit-7 A7-1). 64 bytes a frame:
                                ; five frames, ~20 lines each
FGT_RESCUE_BACK = 6             ; a rescue steps back at most this many waypoints
                                ; to find one that is not ahead of the car
FGT_WP_LOOK    = 3              ; ...and the next three are tried each frame
FGT_AI_LOOK    = 2              ; the player's car home after the flag aims this
                                ; many waypoints ahead (fgtr_ai)
FGT_PATH_MAX   = 320            ; the longest racing line, in waypoints (tools/fgt/trackgeom.py PATH_MAX)
FGT_CAR_RADIUS = 9              ; texels: two cars closer than this collide
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_COUNTDOWN  = 200            ; frames on the grid before the start
; TICK: ok — counted in race ticks, and a race tick is 1/60 s on either console (scenes/race.asm)
FGT_FINISH_HOLD = 330           ; frames the finish is shown before the results
                                ; (the podium sting is 5.6 s long)
