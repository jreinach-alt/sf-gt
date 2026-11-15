; =============================================================================
; forge_gt — SUPERFORGE GT: ROM skeleton
; =============================================================================
; A 4 MB LoROM image (vendor/rom/lorom_4m.cfg). Engine feature runtimes are
; included at global scope when more than one scene runs them, or inside the
; scene's own .scope when they are that scene's alone (docs/09 section 4.1).
.p816
.smart

.define SF_HDR_TITLE "SUPERFORGE GT"
SF_HDR_TITLE_SET = 1

.include "engine_state_globals.inc"     ; GENERATED (allocator)
.assert SF_INC_FORMAT = 1, error, "forge_gt: engine_state include format changed"
.include "fgt_camera.inc"               ; GENERATED (tools/fgt/gen_tables.py)
.include "fgt_tracks.inc"               ; GENERATED (tools/fgt/pack.py)
.include "fgt_lines.inc"                ; GENERATED (tools/fgt/lines_bake.py)
.include "fgt_game.inc"                 ; GENERATED (tools/fgt/gen_game_data.py)
.include "fgt_game_strings.inc"
.include "forge_gt.inc"
.include "fgt_hud_obj.inc"              ; GENERATED (tools/fgt/ui_convert.py)
.include "fgt_fx.inc"                   ; GENERATED (tools/fgt/ui_convert.py)
.include "fgt_title_fx.inc"             ; GENERATED (tools/fgt/title_fx.py)
.include "fgt_intro.inc"                ; GENERATED (tools/fgt/intro_fx.py)
.include "tad-audio.inc"                ; vendor/tad — the TAD API imports
.include "tad_audio_enums.inc"          ; GENERATED — Song:: / SFX:: ids
.include "header.inc"
.include "init.inc"
.include "sf_asm.inc"

.segment "CODE"
NMI_STUB:
    rti
; The NMI vector lands in bank $00; one long jump takes the handler to the
; FastROM mirror the rest of the program runs in (vendor/rom/lorom_4m.cfg).
NMI:
    jml fgt_nmi

; --- fgt_nmi: the NMI, with the direct page it needs -------------------------
; The kit's core (sm_nmi_core) reaches its flags through the direct page and
; saves D, but does not SET it — and this ROM's main thread does not always
; have D = 0: the audio driver's loader runs with the direct page on its I/O
; ports for whole frames while a song loads (vendor/tad/tad-audio.s). An NMI
; landing there read "armed" off a hardware register and wrote its flags onto
; PPU registers: START pressed during the title's song load left the menu's
; text layer scrolled four pixels (docs/audit/forge_gt-audit-1.md finding 3).
;
; So this stub gives the core D = 0 and takes it back afterwards. The core
; ends in RTI; it is "called" by pushing the frame an RTI pulls (bank, PC,
; status) so that its RTI lands on @back.
; WIDTH-RISK: interrupt entry at any width. Nothing here depends on A or the
; index width (phd / pea / pld / phk / php are width-free), and the status the
; core's RTI restores is the one pushed here, so @back runs at this width too.
fgt_nmi:
    phd                                 ; the interrupted code's direct page
    pea 0
    pld                                 ; D = 0 for the core and its hook
    phk
    pea .loword(@back)
    php
    jml sm_nmi_core
@back:
    ; REG-LINT: ok — this restores the direct page the interrupted code had (the phd at the stub's entry); nothing after it but the rti
    pld
    rti

; --- engine feature runtimes (shared code, global symbols only) -------------
.include "scene_mgr.asm"
.include "input.asm"
.include "fade.asm"
.include "oam_sprites.asm"
.include "fgt_text.asm"
.include "fgt_save.asm"
.include "region.asm"

; the sky band over the floor: Mode 1 above the seam, Mode 7 below it
SB_LINES    = FGT_SEAM
SB_MODE_TOP = $09
SB_MODE_BOT = $07
SB_TM_TOP   = $16
SB_TM_BOT   = $11
.include "split_band.asm"

; --- ROM blobs: camera tables ------------------------------------------------
.repeat ES_R_FGT_POSES_CHUNKS, WI
.segment .sprintf("BANK%d", ES_R_FGT_POSES_T0_BANK + WI)
.ident(.sprintf("fgt_poses_t%d", WI)):
    .incbin "fgt/fgt_poses.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_poses_t%d", WI)) = .ident(.sprintf("ES_R_FGT_POSES_T%d_BANK", WI)), error, "pose chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_poses_t%d", WI))) = .ident(.sprintf("ES_R_FGT_POSES_T%d_ADDR", WI)), error, "pose chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_POSES_T%d_BANK", WI)) = ES_R_FGT_POSES_T0_BANK + WI, error, "pose chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_POSES_T%d_ADDR", WI)) = ES_R_FGT_POSES_T0_ADDR, error, "pose chunks are not window-aligned alike"
.endrepeat

; --- ROM blobs: the six worlds -----------------------------------------------
.repeat ES_R_FGT_WORLD_CHUNKS, WI
.segment .sprintf("BANK%d", ES_R_FGT_WORLD_T0_BANK + WI)
.ident(.sprintf("fgt_world_t%d", WI)):
    .incbin "fgt/fgt_world.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_world_t%d", WI)) = .ident(.sprintf("ES_R_FGT_WORLD_T%d_BANK", WI)), error, "world chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_world_t%d", WI))) = .ident(.sprintf("ES_R_FGT_WORLD_T%d_ADDR", WI)), error, "world chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_WORLD_T%d_BANK", WI)) = ES_R_FGT_WORLD_T0_BANK + WI, error, "world chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_WORLD_T%d_ADDR", WI)) = ES_R_FGT_WORLD_T0_ADDR, error, "world chunks are not window-aligned alike"
.endrepeat

.repeat ES_R_FGT_TILES_CHUNKS, WI
.segment .sprintf("BANK%d", ES_R_FGT_TILES_T0_BANK + WI)
.ident(.sprintf("fgt_tiles_t%d", WI)):
    .incbin "fgt/fgt_tiles.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_tiles_t%d", WI)) = .ident(.sprintf("ES_R_FGT_TILES_T%d_BANK", WI)), error, "tile chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_tiles_t%d", WI))) = .ident(.sprintf("ES_R_FGT_TILES_T%d_ADDR", WI)), error, "tile chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_TILES_T%d_BANK", WI)) = ES_R_FGT_TILES_T0_BANK + WI, error, "tile chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_TILES_T%d_ADDR", WI)) = ES_R_FGT_TILES_T0_ADDR, error, "tile chunks are not window-aligned alike"
.endrepeat

.repeat ES_R_FGT_SKY_CHR_CHUNKS, WI
.segment .sprintf("BANK%d", ES_R_FGT_SKY_CHR_T0_BANK + WI)
.ident(.sprintf("fgt_sky_chr_t%d", WI)):
    .incbin "fgt/fgt_sky_chr.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_sky_chr_t%d", WI)) = .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_BANK", WI)), error, "sky chr chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_sky_chr_t%d", WI))) = .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_ADDR", WI)), error, "sky chr chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_BANK", WI)) = ES_R_FGT_SKY_CHR_T0_BANK + WI, error, "sky chr chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_ADDR", WI)) = ES_R_FGT_SKY_CHR_T0_ADDR, error, "sky chr chunks are not window-aligned alike"
.endrepeat

; --- ROM blobs: the car frames ------------------------------------------------
.repeat ES_R_FGT_CARS_CHUNKS, WI
.segment .sprintf("BANK%d", ES_R_FGT_CARS_T0_BANK + WI)
.ident(.sprintf("fgt_cars_t%d", WI)):
    .incbin "fgt/fgt_cars.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_cars_t%d", WI)) = .ident(.sprintf("ES_R_FGT_CARS_T%d_BANK", WI)), error, "car chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_cars_t%d", WI))) = .ident(.sprintf("ES_R_FGT_CARS_T%d_ADDR", WI)), error, "car chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_CARS_T%d_BANK", WI)) = ES_R_FGT_CARS_T0_BANK + WI, error, "car chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_CARS_T%d_ADDR", WI)) = ES_R_FGT_CARS_T0_ADDR, error, "car chunks are not window-aligned alike"
.endrepeat

; --- ROM blobs: the showroom turntable frames -----------------------------------
.assert ES_R_FGT_SHOW_CHUNKS = FGT_SHOW_CHUNKS, error, "the showroom claim is not the packed blob's size"
.repeat ES_R_FGT_SHOW_CHUNKS, WI
.segment .sprintf("BANK%d", ES_R_FGT_SHOW_T0_BANK + WI)
.ident(.sprintf("fgt_show_t%d", WI)):
    .incbin "fgt/fgt_show.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_show_t%d", WI)) = .ident(.sprintf("ES_R_FGT_SHOW_T%d_BANK", WI)), error, "showroom chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_show_t%d", WI))) = .ident(.sprintf("ES_R_FGT_SHOW_T%d_ADDR", WI)), error, "showroom chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_SHOW_T%d_BANK", WI)) = ES_R_FGT_SHOW_T0_BANK + WI, error, "showroom chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_SHOW_T%d_ADDR", WI)) = ES_R_FGT_SHOW_T0_ADDR, error, "showroom chunks are not window-aligned alike"
.endrepeat

; --- ROM blobs: small tables (one window, the allocator's packing) ----------
.macro FGT_BLOB label, file, claim_bank, claim_addr, claim_size
    .segment .sprintf("BANK%d", claim_bank)
label:
    .incbin file
    .assert ^label = claim_bank, error, .sprintf("%s: bank drifted from its rom claim", file)
    .assert .loword(label) = claim_addr, error, .sprintf("%s: address drifted from its rom claim — run tools/fgt/blob_order.py --write", file)
    .assert * - label <= claim_size, error, .sprintf("%s: the file is larger than its rom claim", file)
    .res claim_size - (* - label), 0    ; pad to the claim: the next blob's
                                        ; address is the allocator's, not
                                        ; this file's length
.endmacro

; (kept in the allocator's packed order — tools/fgt/blob_order.py prints it)
; BLOBS-BEGIN (generated by tools/fgt/blob_order.py --write)
FGT_BLOB fgt_ui_title_chr_bin, "fgt/fgt_ui_title_chr.bin", ES_R_FGT_UI_TITLE_CHR_BANK, ES_R_FGT_UI_TITLE_CHR_ADDR, ES_R_FGT_UI_TITLE_CHR_SIZE
FGT_BLOB fgt_sky_grad_bin, "fgt/fgt_sky_grad.bin", ES_R_FGT_SKY_GRAD_BANK, ES_R_FGT_SKY_GRAD_ADDR, ES_R_FGT_SKY_GRAD_SIZE
FGT_BLOB fgt_font_pal_bin, "fgt/fgt_font_pal.bin", ES_R_FGT_FONT_PAL_BANK, ES_R_FGT_FONT_PAL_ADDR, ES_R_FGT_FONT_PAL_SIZE
FGT_BLOB fgt_hud_obj_pal_bin, "fgt/fgt_hud_obj_pal.bin", ES_R_FGT_HUD_OBJ_PAL_BANK, ES_R_FGT_HUD_OBJ_PAL_ADDR, ES_R_FGT_HUD_OBJ_PAL_SIZE
FGT_BLOB fgt_lines_st_bin, "fgt/fgt_lines_st.bin", ES_R_FGT_LINES_ST_BANK, ES_R_FGT_LINES_ST_ADDR, ES_R_FGT_LINES_ST_SIZE
FGT_BLOB fgt_hud_obj_bin, "fgt/fgt_hud_obj.bin", ES_R_FGT_HUD_OBJ_BANK, ES_R_FGT_HUD_OBJ_ADDR, ES_R_FGT_HUD_OBJ_SIZE
FGT_BLOB fgt_ui_event_chr_bin, "fgt/fgt_ui_event_chr.bin", ES_R_FGT_UI_EVENT_CHR_BANK, ES_R_FGT_UI_EVENT_CHR_ADDR, ES_R_FGT_UI_EVENT_CHR_SIZE
FGT_BLOB fgt_stats_bin, "fgt/fgt_stats.bin", ES_R_FGT_STATS_BANK, ES_R_FGT_STATS_ADDR, ES_R_FGT_STATS_SIZE
FGT_BLOB fgt_title_band_bin, "fgt/fgt_title_band.bin", ES_R_FGT_TITLE_BAND_BANK, ES_R_FGT_TITLE_BAND_ADDR, ES_R_FGT_TITLE_BAND_SIZE
FGT_BLOB fgt_intro_pal_bin, "fgt/fgt_intro_pal.bin", ES_R_FGT_INTRO_PAL_BANK, ES_R_FGT_INTRO_PAL_ADDR, ES_R_FGT_INTRO_PAL_SIZE
FGT_BLOB fgt_ui_home_chr_bin, "fgt/fgt_ui_home_chr.bin", ES_R_FGT_UI_HOME_CHR_BANK, ES_R_FGT_UI_HOME_CHR_ADDR, ES_R_FGT_UI_HOME_CHR_SIZE
FGT_BLOB fgt_sky_map_bin, "fgt/fgt_sky_map.bin", ES_R_FGT_SKY_MAP_BANK, ES_R_FGT_SKY_MAP_ADDR, ES_R_FGT_SKY_MAP_SIZE
FGT_BLOB fgt_icons_bin, "fgt/fgt_icons.bin", ES_R_FGT_ICONS_BANK, ES_R_FGT_ICONS_ADDR, ES_R_FGT_ICONS_SIZE
FGT_BLOB fgt_ui_shop_chr_bin, "fgt/fgt_ui_shop_chr.bin", ES_R_FGT_UI_SHOP_CHR_BANK, ES_R_FGT_UI_SHOP_CHR_ADDR, ES_R_FGT_UI_SHOP_CHR_SIZE
FGT_BLOB fgt_title_fx_bin, "fgt/fgt_title_fx.bin", ES_R_FGT_TITLE_FX_BANK, ES_R_FGT_TITLE_FX_ADDR, ES_R_FGT_TITLE_FX_SIZE
FGT_BLOB fgt_minis_bin, "fgt/fgt_minis.bin", ES_R_FGT_MINIS_BANK, ES_R_FGT_MINIS_ADDR, ES_R_FGT_MINIS_SIZE
FGT_BLOB fgt_sky_pal_bin, "fgt/fgt_sky_pal.bin", ES_R_FGT_SKY_PAL_BANK, ES_R_FGT_SKY_PAL_ADDR, ES_R_FGT_SKY_PAL_SIZE
FGT_BLOB fgt_bear_bin, "fgt/fgt_bear.bin", ES_R_FGT_BEAR_BANK, ES_R_FGT_BEAR_ADDR, ES_R_FGT_BEAR_SIZE
FGT_BLOB fgt_intro_obj_bin, "fgt/fgt_intro_obj.bin", ES_R_FGT_INTRO_OBJ_BANK, ES_R_FGT_INTRO_OBJ_ADDR, ES_R_FGT_INTRO_OBJ_SIZE
FGT_BLOB fgt_car_dir_bin, "fgt/fgt_car_dir.bin", ES_R_FGT_CAR_DIR_BANK, ES_R_FGT_CAR_DIR_ADDR, ES_R_FGT_CAR_DIR_SIZE
FGT_BLOB fgt_intro_card_map_bin, "fgt/fgt_intro_card_map.bin", ES_R_FGT_INTRO_CARD_MAP_BANK, ES_R_FGT_INTRO_CARD_MAP_ADDR, ES_R_FGT_INTRO_CARD_MAP_SIZE
FGT_BLOB fgt_icons_pal_bin, "fgt/fgt_icons_pal.bin", ES_R_FGT_ICONS_PAL_BANK, ES_R_FGT_ICONS_PAL_ADDR, ES_R_FGT_ICONS_PAL_SIZE
FGT_BLOB fgt_lines_cell_bin, "fgt/fgt_lines_cell.bin", ES_R_FGT_LINES_CELL_BANK, ES_R_FGT_LINES_CELL_ADDR, ES_R_FGT_LINES_CELL_SIZE
FGT_BLOB fgt_paths_bin, "fgt/fgt_paths.bin", ES_R_FGT_PATHS_BANK, ES_R_FGT_PATHS_ADDR, ES_R_FGT_PATHS_SIZE
FGT_BLOB fgt_race_obj_bin, "fgt/fgt_race_obj.bin", ES_R_FGT_RACE_OBJ_BANK, ES_R_FGT_RACE_OBJ_ADDR, ES_R_FGT_RACE_OBJ_SIZE
FGT_BLOB fgt_intro_tl_bin, "fgt/fgt_intro_tl.bin", ES_R_FGT_INTRO_TL_BANK, ES_R_FGT_INTRO_TL_ADDR, ES_R_FGT_INTRO_TL_SIZE
FGT_BLOB fgt_intro_card_chr_bin, "fgt/fgt_intro_card_chr.bin", ES_R_FGT_INTRO_CARD_CHR_BANK, ES_R_FGT_INTRO_CARD_CHR_ADDR, ES_R_FGT_INTRO_CARD_CHR_SIZE
FGT_BLOB fgt_sin_bin, "fgt/fgt_sin.bin", ES_R_FGT_SIN_BANK, ES_R_FGT_SIN_ADDR, ES_R_FGT_SIN_SIZE
FGT_BLOB fgt_ui_panels_bin, "fgt/fgt_ui_panels.bin", ES_R_FGT_UI_PANELS_BANK, ES_R_FGT_UI_PANELS_ADDR, ES_R_FGT_UI_PANELS_SIZE
FGT_BLOB fgt_ui_event_map_bin, "fgt/fgt_ui_event_map.bin", ES_R_FGT_UI_EVENT_MAP_BANK, ES_R_FGT_UI_EVENT_MAP_ADDR, ES_R_FGT_UI_EVENT_MAP_SIZE
FGT_BLOB fgt_ui_home_map_bin, "fgt/fgt_ui_home_map.bin", ES_R_FGT_UI_HOME_MAP_BANK, ES_R_FGT_UI_HOME_MAP_ADDR, ES_R_FGT_UI_HOME_MAP_SIZE
FGT_BLOB fgt_ui_shop_map_bin, "fgt/fgt_ui_shop_map.bin", ES_R_FGT_UI_SHOP_MAP_BANK, ES_R_FGT_UI_SHOP_MAP_ADDR, ES_R_FGT_UI_SHOP_MAP_SIZE
FGT_BLOB fgt_ui_title_map_bin, "fgt/fgt_ui_title_map.bin", ES_R_FGT_UI_TITLE_MAP_BANK, ES_R_FGT_UI_TITLE_MAP_ADDR, ES_R_FGT_UI_TITLE_MAP_SIZE
FGT_BLOB fgt_proj_k_bin, "fgt/fgt_proj_k.bin", ES_R_FGT_PROJ_K_BANK, ES_R_FGT_PROJ_K_ADDR, ES_R_FGT_PROJ_K_SIZE
FGT_BLOB fgt_font_bin, "fgt/fgt_font.bin", ES_R_FGT_FONT_BANK, ES_R_FGT_FONT_ADDR, ES_R_FGT_FONT_SIZE
FGT_BLOB fgt_surfaces_bin, "fgt/fgt_surfaces.bin", ES_R_FGT_SURFACES_BANK, ES_R_FGT_SURFACES_ADDR, ES_R_FGT_SURFACES_SIZE
FGT_BLOB fgt_floor_pals_bin, "fgt/fgt_floor_pals.bin", ES_R_FGT_FLOOR_PALS_BANK, ES_R_FGT_FLOOR_PALS_ADDR, ES_R_FGT_FLOOR_PALS_SIZE
FGT_BLOB fgt_car_paints_bin, "fgt/fgt_car_paints.bin", ES_R_FGT_CAR_PAINTS_BANK, ES_R_FGT_CAR_PAINTS_ADDR, ES_R_FGT_CAR_PAINTS_SIZE
FGT_BLOB fgt_ui_event_pal_bin, "fgt/fgt_ui_event_pal.bin", ES_R_FGT_UI_EVENT_PAL_BANK, ES_R_FGT_UI_EVENT_PAL_ADDR, ES_R_FGT_UI_EVENT_PAL_SIZE
FGT_BLOB fgt_title_fx_pal_bin, "fgt/fgt_title_fx_pal.bin", ES_R_FGT_TITLE_FX_PAL_BANK, ES_R_FGT_TITLE_FX_PAL_ADDR, ES_R_FGT_TITLE_FX_PAL_SIZE
FGT_BLOB fgt_intro_card_pal_bin, "fgt/fgt_intro_card_pal.bin", ES_R_FGT_INTRO_CARD_PAL_BANK, ES_R_FGT_INTRO_CARD_PAL_ADDR, ES_R_FGT_INTRO_CARD_PAL_SIZE
FGT_BLOB fgt_sky_bd_bin, "fgt/fgt_sky_bd.bin", ES_R_FGT_SKY_BD_BANK, ES_R_FGT_SKY_BD_ADDR, ES_R_FGT_SKY_BD_SIZE
FGT_BLOB fgt_proj_t_bin, "fgt/fgt_proj_t.bin", ES_R_FGT_PROJ_T_BANK, ES_R_FGT_PROJ_T_ADDR, ES_R_FGT_PROJ_T_SIZE
FGT_BLOB fgt_proj_y_bin, "fgt/fgt_proj_y.bin", ES_R_FGT_PROJ_Y_BANK, ES_R_FGT_PROJ_Y_ADDR, ES_R_FGT_PROJ_Y_SIZE
FGT_BLOB fgt_ui_home_pal_bin, "fgt/fgt_ui_home_pal.bin", ES_R_FGT_UI_HOME_PAL_BANK, ES_R_FGT_UI_HOME_PAL_ADDR, ES_R_FGT_UI_HOME_PAL_SIZE
FGT_BLOB fgt_ui_shop_pal_bin, "fgt/fgt_ui_shop_pal.bin", ES_R_FGT_UI_SHOP_PAL_BANK, ES_R_FGT_UI_SHOP_PAL_ADDR, ES_R_FGT_UI_SHOP_PAL_SIZE
FGT_BLOB fgt_ui_title_pal_bin, "fgt/fgt_ui_title_pal.bin", ES_R_FGT_UI_TITLE_PAL_BANK, ES_R_FGT_UI_TITLE_PAL_ADDR, ES_R_FGT_UI_TITLE_PAL_SIZE
; BLOBS-END
.segment "CODE"

; per track, six grid slots: x, y (texels), heading (65536ths of a turn)
fgt_grid_tab:
.repeat FGT_N_TRACKS, TI
  .repeat 6, GI
    .word .ident(.sprintf("FGT_TRACK%d_GRID%d_X", TI, GI))
    .word .ident(.sprintf("FGT_TRACK%d_GRID%d_Y", TI, GI))
    .word .ident(.sprintf("FGT_TRACK%d_GRID%d_HEADING", TI, GI)) * 256
  .endrepeat
.endrepeat

; per track: racing-line waypoint count
fgt_pathn_tab:
.repeat FGT_N_TRACKS, TI
    .word .ident(.sprintf("FGT_TRACK%d_PATH_N", TI))
.endrepeat

; the catalogue: cars, parts, events — and their names
FGT_GAME_DATA
FGT_GAME_STRINGS

; the front-end images, in image-id order (fgt_screen's FGSC_REC layout)
.macro FGSC_ROW chr, map, pal
    .word .loword(chr), .loword(map), .loword(pal)
    .byte ^chr, ^map, ^pal, 0
.endmacro
fgsc_tab:
    FGSC_ROW fgt_ui_title_chr_bin, fgt_ui_title_map_bin, fgt_ui_title_pal_bin
    FGSC_ROW fgt_ui_home_chr_bin,  fgt_ui_home_map_bin,  fgt_ui_home_pal_bin
    FGSC_ROW fgt_ui_shop_chr_bin,  fgt_ui_shop_map_bin,  fgt_ui_shop_pal_bin
    FGSC_ROW fgt_ui_event_chr_bin, fgt_ui_event_map_bin, fgt_ui_event_pal_bin

fgsc_len:
    .word ES_R_FGT_UI_TITLE_CHR_SIZE, ES_R_FGT_UI_HOME_CHR_SIZE
    .word ES_R_FGT_UI_SHOP_CHR_SIZE, ES_R_FGT_UI_EVENT_CHR_SIZE

; --- scenes ------------------------------------------------------------------
.include "fgt_ui_panels.inc"            ; GENERATED (tools/fgt/ui_convert.py)
.include "fgt_ui_pal.inc"
.include "scenes/title.asm"
.include "scenes/menu.asm"
.include "scenes/race.asm"

; CONTRACT forge_gt::sm_nmi_hook
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      this frame's VBlank work for the running scene
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  the NMI, called from sm_nmi_core on a frame the loop armed
;   tail:     rts
sm_nmi_hook:
    .a8
    .i16
    jsr oam_nmi_dma
    jsr fgtt_nmi
    lda z:ES_SM_CTL                     ; the running scene
    cmp #FGT_SCENE_TITLE
    bne :+
    jsr title::fgsc_fade_nmi            ; the intro's palette and card layers
    jsr title::fgin_nmi                 ; ...and its emblem frames
    jmp title::fgti_nmi
:   .a8
    .i16
    cmp #FGT_SCENE_MENU
    bne :+
    jsr menu::fgsh_nmi
    jmp menu::fgsc_bars_nmi
:   .a8
    .i16
    cmp #FGT_SCENE_RACE
    bne @done
    jsr race::fgtp_nmi
    jsr race::fgts_nmi
    jsr race::fgtk_nmi
    jsr race::fgtc_nmi
  .ifdef FGT_PROFILE
    ; the profiling build's VBlank witness: the scanline the race's VBlank
    ; work ended on (US_PROF[6]). It must still be inside VBlank — 225..261 on
    ; NTSC — or the uploads above ran into the picture.
    lda a:$2137
    lda a:$213F
    lda a:$213D
    xba
    lda a:$213D
    and #1
    xba
    rep #$20
    .a16
    sta f:US_PROF_LONG + 6 * 2
    sep #$20
    .a8
  .endif
@done:
    .a8
    .i16
    rts

fgth_s_of6:      .asciiz "/6"
fgth_s_lap:      .asciiz "LAP  /"
fgth_s_kmh:      .asciiz "KM/H"
fgth_s_mph:      .asciiz " MPH"
fgth_s_time:     .byte "0'00", 34, "00", 0

str_press_start: .asciiz "PRESS START"
str_press_blank: .asciiz "           "
str_code_open:  .asciiz "ALL CARS AND CIRCUITS OPEN"
str_debug:     .asciiz "DEBUG MODE"
str_p_home:    .asciiz "HOME"
str_p_garage:  .asciiz "GARAGE"
str_p_dealer:  .asciiz "DEALER"
str_p_shop:    .asciiz "TUNE SHOP"
str_p_events:  .asciiz "EVENTS"
str_p_results: .asciiz "RESULTS"
str_p_file:    .asciiz "DRIVERS"
str_p_name:    .asciiz "NEW DRIVER"
str_p_options: .asciiz "OPTIONS"
str_new:       .asciiz "NEW GAME"
str_newcareer: .asciiz "START A NEW CAREER"
str_astart:    .asciiz "A: START"
str_fplay:     .asciiz "A:PLAY  Y:ERASE"
str_fsure:     .asciiz "SURE? Y: ERASE"
str_initials:  .asciiz "YOUR INITIALS"
str_name_h1:   .asciiz "UP / DOWN: LETTER"
str_name_h2:   .asciiz "LEFT / RIGHT: MOVE"
str_name_h3:   .asciiz "START: DONE   B: BACK"
fgt_opt_names:
    .word .loword(str_o_speed), .loword(str_o_gears), .loword(str_o_level)
str_o_speed:   .asciiz "SPEED"
str_o_gears:   .asciiz "GEARS"
str_o_level:   .asciiz "LEVEL"
str_o_normal:  .asciiz "NORMAL"
str_o_hard:    .asciiz "HARD"
str_o_d1:      .asciiz "HARD: QUICKER RIVALS,"
str_o_d2:      .asciiz "NO EASING, DEAR RESCUES"
str_o_kmh:     .asciiz "KM/H"
str_o_mph:     .asciiz "MPH"
str_o_auto:    .asciiz "AUTO"
str_o_manual:  .asciiz "MANUAL"
str_o_s1:      .asciiz "THE SPEED ON THE DASH"
str_o_s2:      .asciiz "MPH ALSO SPELLS IT TIRES"
str_o_s3:      .asciiz "AND WEIGHS CARS IN LB"
str_o_g1:      .asciiz "MANUAL: YOU CHANGE GEAR"
str_o_g2:      .asciiz "L: DOWN   R: UP"
str_o_h:       .asciiz "A: CHANGE   B: BACK"
str_o_lr:      .asciiz "LEFT / RIGHT: CHOOSE"
str_nocar:     .asciiz "NO CAR - VISIT THE DEALER"
str_pwr:       .asciiz "PWR    HP"
str_wt:        .asciiz "WT     KG"
str_wt_lb:     .asciiz "WT     LB"
str_short:     .asciiz "NOT ENOUGH CR"
str_abuy:      .asciiz "A: BUY"
str_ause:      .asciiz "A: USE"
str_ysell:     .asciiz "Y: SELL"
str_sure:      .asciiz "SURE? Y:"
str_onlycar:   .asciiz "YOUR ONLY CAR"
str_full:      .asciiz "GARAGE FULL"
str_arace:     .asciiz "A: RACE"
str_purse:     .asciiz "PURSE"
str_time:      .asciiz "TIME"
fgt_stat_names:
    .word .loword(str_st_acc), .loword(str_st_top), .loword(str_st_grp)
    .word .loword(str_st_brk), .loword(str_st_hnd)
str_st_acc:    .asciiz "ACC"
str_st_top:    .asciiz "TOP"
str_st_grp:    .asciiz "GRP"
str_st_brk:    .asciiz "BRK"
str_st_hnd:    .asciiz "HND"
fgt_place_names:
    .word .loword(str_pl_1), .loword(str_pl_2), .loword(str_pl_3)
    .word .loword(str_pl_4), .loword(str_pl_5), .loword(str_pl_6)
str_pl_1:      .asciiz "1ST"
str_pl_2:      .asciiz "2ND"
str_pl_3:      .asciiz "3RD"
str_pl_4:      .asciiz "4TH"
str_pl_5:      .asciiz "5TH"
str_pl_6:      .asciiz "6TH"
str_price:     .asciiz "PRICE"
str_fitted:    .asciiz "FITTED"
str_laps:      .asciiz "LAPS"
str_prize:     .asciiz "PRIZE"
str_best:      .asciiz "BEST"
str_locked:    .asciiz "LOCKED"
str_empty:     .asciiz "- EMPTY -"
str_saved:     .asciiz "SAVED"
str_continue:  .asciiz "CONTINUE"
str_finished:  .asciiz "YOU FINISHED"
str_unlocked:  .asciiz "NEXT EVENT UNLOCKED"

; scene ids are game.toml's order
FGT_SCENE_TITLE = 0
FGT_SCENE_MENU  = 1
FGT_SCENE_RACE  = 2
sm_enter_tab: .word .loword(title::enter), .loword(menu::enter), .loword(race::enter)
sm_tick_tab:  .word .loword(title::tick),  .loword(menu::tick),  .loword(race::tick)
sm_exit_tab:  .word .loword(title::exit),  .loword(menu::exit),  .loword(race::exit)

; --- fgt_music_tick: no song is cut ----------------------------------------------
; The music has a level of its own (US_MLEV, 0..15; the driver's global music
; volume is seventeen times it), and three rules move it:
;
;   a song is WAITING (US_SONG_NEXT)   the level falls two a frame; at nought
;                                      the waiting song is loaded. Every change
;                                      of song goes this way — the race's
;                                      (asked for by the menu as it leaves), the
;                                      flag's sting, the menu's after RESULTS —
;                                      except the one a new scene asks for as it
;                                      starts, which the next rule has silenced;
;   a scene change is in progress      the level IS the screen's brightness:
;                                      down with the fade-out, and silent
;                                      behind the blank frame;
;   otherwise                          the level rises one a frame to full.
;
; A menu page that reloads its backdrop fades the SCREEN without a scene
; change: the music is not touched (audit-2 N4).
; The driver takes ONE command a frame and may be busy (a load in progress):
; US_MVOL is the volume it was last given, and the send is retried until it
; takes.
; TICK: ok — a fade counted in frames of picture, like the screen's own: a look, not a game rate
; CONTRACT fgt_music_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the level stepped; at most one volume command queued; a waiting
;             song started once the old one is silent
;   clobbers: A, X, Y, N, Z, C
;   assumes:  once a frame from the main loop, after sm_tick and fade_tick
;   tail:     rts
fgt_music_tick:
    .a16
    .i16
    sep #$20
    .a8
    lda f:US_SONG_NEXT_LONG
    beq @nowait
    lda f:US_MLEV_LONG
    sec
    sbc #FGT_MUSIC_STEP
    bcs :+
    lda #0
:   .a8
    .i16
    sta f:US_MLEV_LONG
    beq :+
    lda #FGT_MUSIC_HOLD
    sta f:US_MWAIT_LONG
    bra @send
:   .a8
    .i16
    ; level nought. The driver applies a volume at its next song tick, which
    ; for some songs is longer than a frame: loading the moment nought was
    ; ASKED for cut those songs at a third of their level. So the load waits
    ; until the driver has been given the nought, and FGT_MUSIC_HOLD frames
    ; more.
    lda f:US_MVOL_LONG
    bne @send                           ; (not accepted yet: it is sent below)
    lda f:US_MWAIT_LONG
    beq :+
    dec a
    sta f:US_MWAIT_LONG
    bra @out
:   .a8
    .i16
    lda f:US_SONG_NEXT_LONG             ; silent: the waiting song
    dec a
    pha
    lda #0
    sta f:US_SONG_NEXT_LONG
    pla
    jsr Tad_LoadSong
    bra @out
@nowait:
    .a8
    .i16
    lda z:ES_SM_CTL + 2                 ; the scene manager's phase
    beq @rise
    lda z:ES_FADE_CTL                   ; a scene change: the screen's level
    and #15
    sta f:US_MLEV_LONG
    bra @send
@rise:
    .a8
    .i16
    lda f:US_MLEV_LONG
    cmp #15
    bcs @send
    inc a
    sta f:US_MLEV_LONG
@send:
    .a8
    .i16
    lda f:US_MLEV_LONG
    asl
    asl
    asl
    asl
    clc
    adc f:US_MLEV_LONG                  ; level * 17: 0..255
    cmp f:US_MVOL_LONG
    beq @out
    rep #$20
    .a16
    and #255
    tay                                 ; Y = the volume
    tax                                 ; ...and the command's first parameter
    sep #$20
    .a8
    lda #TadCommand::SET_GLOBAL_MUSIC_VOLUME
    phy
    jsr Tad_QueueCommand
    ply
    bcc @out                            ; the driver is busy: again next frame
    tya
    sta f:US_MVOL_LONG
@out:
    .a8
    .i16
    rep #$20
    .a16
    rts

; --- fgt_engine_send: the engine voice takes what the music leaves ---------------
; The race's engine is ONE sound effect, a sustained note on a looped sample,
; bent by the revs with the forked driver's SET_SFX_PITCH (vendor/tad/README.md;
; assets/fgt_audio/README.md "The engine voice"). The race says what it wants
; (fgt_snd.asm: US_ENG_MODE, US_ENG_SFX, US_ENG_WANT); this keeps the effect
; playing and its pitch current. It runs after every other queue call of the
; frame, immediately before Tad_Process, and it sends a command only through
; Tad_QueueCommandIfIdle — which refuses unless the command queue AND the
; sound-effect queue are empty and the driver has acknowledged the last
; command — so the music's volume, the pause and every effect always have the
; frame's one IO slot first, and an engine command is never left waiting into
; the next frame where it could hold one of theirs up.
;
;   mode 1: the effect must play. If neither effect channel reports it and
;           one of them is free (Tad_GetSfxIds), queue it again — at most every
;           FGT_ENG_RETRY frames once the queue has taken it; a lower id (an
;           event) queued the same frame wins the queue and it waits a frame.
;           US_ENG_KICK restarts it in place (after a pause). Otherwise send
;           the pitch if it moved by at least 1/256 of itself (6.8 cents) or
;           the effect changed channel.
;   mode 2: release it (SET_SFX_PITCH, release bit), then mode 0.
; A frame with no pitch due reads nothing from the driver (the report is
; looked at every FGT_ENG_POLL + 1 frames to notice a displaced engine), so
; it costs a few dozen cycles; a frame that sends costs a couple of hundred
; (docs/audit/forge_gt-engine-audio-impl.md has the measurement).
; TICK: ok — a retry back-off counted in frames: how soon to ask the driver again, not a rate anything is heard at
FGT_ENG_RETRY   = 8                     ; frames between two starts of the engine effect
FGT_ENG_POLL    = 7                     ; ...and between two looks at the driver's report with nothing to send
FGT_ENG_RELEASE = $80                   ; SET_SFX_PITCH parameter 1: release the effect
FGT_ENG_CHAN9   = $40                   ; ...: sfx channel 9 (clear: 8)
.assert N_SOUND_EFFECTS < $44, error, "forge_gt: 68+ effects would let the driver's sfx status ports alias the loader's ready word (vendor/tad/patches/0002)"
; TICK: ok — the routine runs once a frame by design: the IO slot it shares is the driver's one a frame
; WIDTH-RISK: entry and exit A16 I16; one A8 window (the driver's calls are
; A8, and Tad_GetSfxIds wants I16: X carries both channels' ids); every exit
; goes through @out's or @quit's rep. The pitch arithmetic is an A16 island inside it,
; closed again before any A8 code.
; CONTRACT fgt_engine_send
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_ENG_MODE, US_ENG_SFX, US_ENG_WANT, US_ENG_KICK
;   out:      at most one play-sound-effect queued or one SET_SFX_PITCH queued
;             (the latter only if this frame's Tad_Process will send it)
;   clobbers: A, X, Y, N, Z, C
;   assumes:  once a frame from the main loop, after fgt_music_tick and
;             immediately before Tad_Process
;   tail:     rts
fgt_engine_send:
    .a16
    .i16
    FGT_HPROF 4, 16                     ; (the engine-sound profiling build only:
    FGT_HPROF 5, 16                     ; two back to back are the stamp's own cost,
    FGT_HPROF 2, 16                     ; 2 .. 3 the routine's)
    sep #$20
    .a8
    lda a:US_ENG_MODE
    beq @none
    ; ---- most frames: nothing to send, nothing to look at. The driver's
    ; report is read only when a pitch is due, a restart or release is
    ; asked for, or every FGT_ENG_POLL frames (to see an engine an event
    ; has displaced): a few dozen cycles otherwise ---------------------------
    cmp #1
    bne @look
    lda a:US_ENG_KICK
    bne @look
    dec a:US_ENG_POLL
    bmi @repoll
    rep #$20
    .a16
    lda a:US_ENG_SENT
    beq @look16                         ; (never sent: send)
    xba
    and #$00FF                          ; the threshold: 1/256 of what was sent
    pha
    lda a:US_ENG_WANT
    sec
    sbc a:US_ENG_SENT
    bpl :+
    eor #$FFFF
    inc a                               ; |want - sent|
:   .a16
    .i16
    cmp 1, s
    pla                                 ; (the carry is the compare's)
    bcs @look16
    jmp @idle
@none:
    .a8
    .i16
    rep #$20
    .a16
    jmp @idle
@repoll:
    .a8
    .i16
    lda #FGT_ENG_POLL
    sta a:US_ENG_POLL
    bra @look
@look16:
    .a16
    .i16
    sep #$20
@look:
    .a8
    .i16
    jsr Tad_GetSfxIds                   ; X = channel 8's effect | channel 9's << 8
    bcc @quit                           ; (not current: the last command unacknowledged)
    rep #$20
    .a16
    txa
    sep #$20
    .a8
    ldy #0
    cmp a:US_ENG_SFX
    beq @playing
    iny
    xba
    cmp a:US_ENG_SFX
    beq @playing
    ; ---- neither channel plays it ------------------------------------------
    lda a:US_ENG_MODE
    cmp #1
    bne @off                            ; (released, or the song load ended it)
    lda a:US_ENG_WAIT
    bne @wait
    ; only into a FREE effect channel: with two effects playing the driver
    ; would put it in place of one of them (the interruptible one), cutting
    ; an event short; it comes back when one of them ends
    rep #$20
    .a16
    txa
    sep #$20
    .a8
    cmp #$FF
    beq @start
    xba
    cmp #$FF
    beq @start
    bra @quit
@wait:
    .a8
    .i16
    dec a
    sta a:US_ENG_WAIT
@quit:
    .a8
    .i16
    rep #$20                            ; (an exit within reach of the early branches)
    .a16
    FGT_HPROF 3, 16
    rts
@off:
    .a8
    .i16
    lda #0
    sta a:US_ENG_MODE
    bra @quit
@playing:
    .a8
    .i16
    lda a:US_ENG_MODE
    cmp #1
    bne @release
    lda a:US_ENG_KICK
    beq @pitch
@start:
    .a8
    .i16
    lda a:US_ENG_SFX                    ; (an event queued this frame keeps the
    jsr Tad_QueueSoundEffect            ; queue: a lower id wins)
    lda z:Tad_sfxQueue_sfx
    cmp a:US_ENG_SFX
    bne @out                            ; lost to an event: again next frame
    lda #FGT_ENG_RETRY
    sta a:US_ENG_WAIT
    lda #0
    sta a:US_ENG_KICK
    sta a:US_ENG_SENT                   ; the new note needs its pitch at once
    sta a:US_ENG_SENT + 1
    bra @out
@release:
    .a8
    .i16
    tya                                 ; 0 / 1: the channel
    beq :+
    lda #FGT_ENG_CHAN9
:   .a8
    .i16
    ora #FGT_ENG_RELEASE
    ; WIDTH-RISK: tay in A8/I16 copies B into Y's high byte; only the low
    ; byte is used (the driver's call stores parameter 1 as one byte)
    tay
    ldx #0
    lda #TadCommand::SET_SFX_PITCH
    jsr Tad_QueueCommandIfIdle
    bcc @out
    lda #0
    sta a:US_ENG_MODE
    bra @out
@pitch:
    .a8
    .i16
    tya
    cmp a:US_ENG_CHAN
    bne @send                           ; another channel: it has not had it yet
    rep #$20
    .a16
    lda a:US_ENG_SENT
    xba
    and #$00FF                          ; the threshold: 1/256 of what was sent
    pha
    lda a:US_ENG_WANT
    sec
    sbc a:US_ENG_SENT
    bpl :+
    eor #$FFFF
    inc a                               ; |want - sent|
:   .a16
    .i16
    cmp 1, s
    pla                                 ; (the carry is the compare's)
    sep #$20
    .a8
    bcc @out                            ; moved by less: not worth a command
@send:
    .a8
    .i16
    tya
    sta a:US_ENG_CHAN
    rep #$20
    .a16
    lda a:US_ENG_WANT
    and #$3FFF                          ; VxPITCH is 14 bits
    cpy #0
    beq :+
    ora #(FGT_ENG_CHAN9 << 8)
:   .a16
    .i16
    tax                                 ; X low byte = parameter 0
    xba
    and #$00FF
    tay                                 ; Y = parameter 1
    sep #$20
    .a8
    lda #TadCommand::SET_SFX_PITCH
.ifdef FGT_ENGINE_NOPITCH
    clc                                 ; the measurement's control build: the
.else                                   ; effect plays, its pitch is never sent
    jsr Tad_QueueCommandIfIdle
.endif
    bcc @out
    lda a:US_ENG_WANT
    sta a:US_ENG_SENT
    lda a:US_ENG_WANT + 1
    sta a:US_ENG_SENT + 1
@out:
    .a8
    .i16
    rep #$20
    .a16
@idle:
    .a16
    .i16
    FGT_HPROF 3, 16
    rts
; each circuit's own song (assets/fgt_audio/README.md has the reasons): the
; coast, the mountain road, the city at night, the desert, the short ring,
; and the big circuit that hosts the final. Read by the menu (which asks for
; the song before the race) and by the race (which makes sure of it).
fgt_track_song:
    .byte Song::race_a, Song::race_e, Song::race_b
    .byte Song::race_c, Song::race_f, Song::race_d
.assert FGT_N_TRACKS = 6, error, "fgt_track_song: one song a circuit"
; =============================================================================
; MAIN — entered from init.inc: native mode, A16/I16, DP=$0000, DB=$00, forced
; blank, NMI off.
; =============================================================================
MAIN:
    .a16
    .i16
    jml @fast                           ; out of bank $00 into the FastROM mirror
@fast:
    .a16
    .i16
    jsr sm_init
    jsr input_init
    jsr fade_init
    jsr region_init                     ; the console's region line, once
    jsr oam_park_all
    ; ---- audio boot (TAD contract, tad-audio.inc): interrupts are still off
    ; (init.inc leaves NMI masked), the audio CPU is in its boot loader, and
    ; the init work above is past the 40-scanline post-reset minimum.
    ; Tad_Init runs ONCE per power-on. Stereo is selected before the first
    ; song loads: the driver boots in mono, where every pan is ignored.
    sep #$20
    .a8
    jsl Tad_Init
    lda #TadAudioMode::STEREO
    sta a:Tad_audioMode
    lda #0
    sta f:US_SONG_NEXT_LONG
    sta f:US_MLEV_LONG
    sta f:US_MWAIT_LONG
    sta f:US_MVOL_LONG                  ; (the screen is dark: so is the music)
    sta f:US_ENG_MODE_LONG              ; no engine voice until a race arms one
    ldx #0
    lda #TadCommand::SET_GLOBAL_MUSIC_VOLUME
    jsr Tad_QueueCommandOverride
    ; a song is loaded in the frames of a fade, which have nothing else to do:
    ; twice the driver's default slice, so it is in before the next scene
    ldx #FGT_SONG_SLICE
    jsr Tad_SetTransferSize
    lda #0
    sta f:US_TRACK_LONG
    sta f:US_CODE_LONG                  ; the title's code: not entered
    sta f:US_RES_PLACE_LONG
    sta f:US_PAGE_LONG
    rep #$20
    .a16
    ldx #0
    jsr (sm_enter_tab, x)
    sep #$20
    .a8
    lda #$81
    sta a:$4200                         ; NMI + auto-joypad
    rep #$20
    .a16
@loop:
    .a16
    .i16
    jsr input_read
    jsr sm_tick
    jsr fade_tick
    jsr fgt_music_tick
    jsr fgt_engine_send                 ; last: the engine has what is left
    ; audio pump: once per frame, MAIN THREAD ONLY (the TAD ABI forbids calls
    ; from an interrupt)
    sep #$20
    .a8
    jsl Tad_Process
    rep #$20
    .a16
    ; ---- the frame-cost stamp: where the beam is now that the work is done -
    sep #$20
    .a8
    lda a:$2137                         ; SLHV: latch the H/V counters
    lda a:$213F                         ; STAT78: reset the read flip-flops
    lda a:$213D                         ; OPVCT low
    xba
    lda a:$213D                         ; OPVCT high (bit 0 is line bit 8)
    and #1
    xba
    rep #$20
    .a16
    sta f:US_LOAD_V_LONG
    jsr sm_frame_sync
    bra @loop
