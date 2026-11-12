;; Song and Sound Effect ca65 enums for fgt.terrificaudio.
;;
;; Automatically generated using `tad-compiler ca65-enums` or `tad-compiler ca65-export`.
;;
;; This file MUST BE recreated if song list or sound effect export order changes.
;;


LAST_SONG_ID = 11
N_SOUND_EFFECTS = 40

;; Song enum.
;; Input argument for `Tad_LoadSong`
.enum Song
  BLANK = 0 ; blank (silent) song
  title = 1
  garage = 2
  race_a = 3
  race_b = 4
  race_c = 5
  race_d = 6
  win = 7
  lose = 8
  results = 9
  race_e = 10
  race_f = 11
.endenum


;; Sound Effects enum.
;; Input argument for `Tad_QueueSoundEffect` and `Tad_QueuePannedSoundEffect`
.enum SFX
  ; high-priority sound effects
  count_go = 0
  final_lap = 1
  lap_chime = 2
  count_beep = 3
  ; normal-priority sound effects
  wall_hit = 4
  car_contact = 5
  gear_shift = 6
  purchase = 7
  menu_select = 8
  menu_back = 9
  menu_deny = 10
  menu_move = 11
  credit_tick = 12
  engine_00 = 13
  engine_01 = 14
  engine_02 = 15
  engine_03 = 16
  engine_04 = 17
  engine_05 = 18
  engine_06 = 19
  engine_07 = 20
  engine_08 = 21
  engine_09 = 22
  engine_10 = 23
  engine_11 = 24
  engine_12 = 25
  engine_13 = 26
  engine_14 = 27
  engine_15 = 28
  engine_16 = 29
  engine_17 = 30
  engine_18 = 31
  engine_19 = 32
  engine_20 = 33
  engine_21 = 34
  engine_22 = 35
  engine_23 = 36
  ; low-priority sound effects
  tyre_squeal = 37
  kerb_rumble = 38
  offroad_rumble = 39
.endenum
