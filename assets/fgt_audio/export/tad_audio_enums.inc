;; Song and Sound Effect ca65 enums for fgt.terrificaudio.
;;
;; Automatically generated using `tad-compiler ca65-enums` or `tad-compiler ca65-export`.
;;
;; This file MUST BE recreated if song list or sound effect export order changes.
;;


LAST_SONG_ID = 12
N_SOUND_EFFECTS = 44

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
  race_m = 12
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
  engine_four = 14
  engine_four_t = 15
  engine_four_x = 16
  engine_four_tx = 17
  engine_v8 = 18
  engine_v8_t = 19
  engine_v8_x = 20
  engine_v8_tx = 21
  engine_flat = 22
  engine_flat_t = 23
  engine_flat_x = 24
  engine_flat_tx = 25
  engine_six = 26
  engine_six_t = 27
  engine_six_x = 28
  engine_six_tx = 29
  engine_proto = 30
  engine_proto_t = 31
  engine_proto_x = 32
  engine_proto_tx = 33
  ; low-priority sound effects
  tyre_squeal = 34
  kerb_rumble = 35
  offroad_rumble = 36
  firework = 37
  rival_four = 38
  rival_v8 = 39
  rival_flat = 40
  rival_six = 41
  rival_proto = 42
  rival_pack = 43
.endenum
