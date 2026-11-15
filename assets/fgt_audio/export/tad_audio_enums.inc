;; Song and Sound Effect ca65 enums for fgt.terrificaudio.
;;
;; Automatically generated using `tad-compiler ca65-enums` or `tad-compiler ca65-export`.
;;
;; This file MUST BE recreated if song list or sound effect export order changes.
;;


LAST_SONG_ID = 11
N_SOUND_EFFECTS = 41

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
  rocket_squeal = 4
  wall_hit = 5
  car_contact = 6
  gear_shift = 7
  purchase = 8
  menu_select = 9
  menu_back = 10
  menu_deny = 11
  menu_move = 12
  credit_tick = 13
  engine_00 = 14
  engine_01 = 15
  engine_02 = 16
  engine_03 = 17
  engine_04 = 18
  engine_05 = 19
  engine_06 = 20
  engine_07 = 21
  engine_08 = 22
  engine_09 = 23
  engine_10 = 24
  engine_11 = 25
  engine_12 = 26
  engine_13 = 27
  engine_14 = 28
  engine_15 = 29
  engine_16 = 30
  engine_17 = 31
  engine_18 = 32
  engine_19 = 33
  engine_20 = 34
  engine_21 = 35
  engine_22 = 36
  engine_23 = 37
  ; low-priority sound effects
  tyre_squeal = 38
  kerb_rumble = 39
  offroad_rumble = 40
.endenum
