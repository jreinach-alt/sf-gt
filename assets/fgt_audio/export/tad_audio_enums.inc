;; Song and Sound Effect ca65 enums for fgt.terrificaudio.
;;
;; Automatically generated using `tad-compiler ca65-enums` or `tad-compiler ca65-export`.
;;
;; This file MUST BE recreated if song list or sound effect export order changes.
;;


LAST_SONG_ID = 17
N_SOUND_EFFECTS = 46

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
  race_g = 12
  race_h = 13
  race_i = 14
  race_j = 15
  race_k = 16
  race_m = 17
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
  splash = 7
  cone_bonk = 8
  gear_shift = 9
  purchase = 10
  menu_select = 11
  menu_back = 12
  menu_deny = 13
  menu_move = 14
  credit_tick = 15
  engine_four = 16
  engine_four_t = 17
  engine_four_x = 18
  engine_four_tx = 19
  engine_v8 = 20
  engine_v8_t = 21
  engine_v8_x = 22
  engine_v8_tx = 23
  engine_flat = 24
  engine_flat_t = 25
  engine_flat_x = 26
  engine_flat_tx = 27
  engine_six = 28
  engine_six_t = 29
  engine_six_x = 30
  engine_six_tx = 31
  engine_proto = 32
  engine_proto_t = 33
  engine_proto_x = 34
  engine_proto_tx = 35
  ; low-priority sound effects
  tyre_squeal = 36
  kerb_rumble = 37
  offroad_rumble = 38
  firework = 39
  rival_four = 40
  rival_v8 = 41
  rival_flat = 42
  rival_six = 43
  rival_proto = 44
  rival_pack = 45
.endenum
