; =============================================================================
; forge_gt — SUPERFORGE GT: ROM skeleton
; =============================================================================
; A 6 MB ExHiROM image (vendor/rom/exhirom_6m.cfg, generated from
; allocator/rom_maps.py; docs/fgt/design.md section 3.1). Engine feature runtimes are
; included at global scope when more than one scene runs them, or inside the
; scene's own .scope when they are that scene's alone (docs/09 section 4.1).
.p816
.smart

.define SF_HDR_TITLE "SUPERFORGE GT"
SF_HDR_TITLE_SET = 1
; $FFD5 from the link config that decides the map ($35: ExHiROM, FastROM)
.import SF_LD_MAP_MODE
SF_HDR_MAP_MODE = SF_LD_MAP_MODE

.include "engine_state_globals.inc"     ; GENERATED (allocator)
.assert SF_INC_FORMAT = 1, error, "forge_gt: engine_state include format changed"
.include "fgt_camera.inc"               ; GENERATED (tools/fgt/gen_tables.py)
.include "fgt_tracks.inc"               ; GENERATED (tools/fgt/pack.py)
.include "fgt_lines.inc"                ; GENERATED (tools/fgt/lines_bake.py)
.include "fgt_game.inc"                 ; GENERATED (tools/fgt/gen_game_data.py)
.include "fgt_game_strings.inc"
.include "fgt_records.inc"              ; GENERATED (tools/fgt/rec_seeds.py)
.include "forge_gt.inc"
.include "fgt_hud_obj.inc"              ; GENERATED (tools/fgt/ui_convert.py)
.include "fgt_fx.inc"                   ; GENERATED (tools/fgt/ui_convert.py)
.include "fgt_splash.inc"               ; GENERATED (tools/fgt/ui_convert.py; playtest 1)
.include "fgt_badges.inc"               ; GENERATED (tools/fgt/ui_convert.py)
.include "fgt_parts.inc"                ; GENERATED (tools/fgt/ui_convert.py)
.include "fgt_title_fx.inc"             ; GENERATED (tools/fgt/title_fx.py)
.include "fgt_intro.inc"                ; GENERATED (tools/fgt/intro_fx.py)
.include "fgt_title_night.inc"          ; GENERATED (tools/fgt/title_night.py)
.include "tad-audio.inc"                ; vendor/tad — the TAD API imports
.include "tad_audio_enums.inc"          ; GENERATED — Song:: / SFX:: ids
.import Tad_SongBank: far               ; the audio banks' export: each song's bank
.ifdef FGT_MSU1
; THE ENHANCED BUILD (make forge_gt_msu1; docs/fgt/opening_spec.md): the same
; game with one scene more, the opening, its code in a bank of its own
; (window 190). Every line of it in this file is under this symbol.
.include "fgt_open.inc"                 ; GENERATED (tools/fgt/open_fx.py)
SF_IRQ_VECTOR = fgt_irq
.endif
.include "header.inc"
.include "init.inc"
.include "sf_asm.inc"

.segment "CODE"
NMI_STUB:
    rti
; The NMI vector lands in bank $00 — on this ExHiROM image the ROM0 MIRROR,
; a copy of the code bank (tools/fgt/exhirom_post.py), so this stub is there
; too; one long jump takes the handler to the FastROM code bank, $80.
NMI:
    jml fgt_nmi
.ifdef FGT_MSU1
fgt_irq:
    jml opening::mfv2_irq               ; the letterbox bands' windows
.endif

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
.include "fgt_level.asm"                ; (max modes) the difficulty ladder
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
.segment .sprintf("BANK%d", .ident(.sprintf("ES_R_FGT_POSES_T%d_WIN", WI)))
.ident(.sprintf("fgt_poses_t%d", WI)):
    .incbin "fgt/fgt_poses.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_poses_t%d", WI)) = .ident(.sprintf("ES_R_FGT_POSES_T%d_BANK", WI)), error, "pose chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_poses_t%d", WI))) = .ident(.sprintf("ES_R_FGT_POSES_T%d_ADDR", WI)), error, "pose chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_POSES_T%d_BANK", WI)) = ES_R_FGT_POSES_T0_BANK + WI, error, "pose chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_POSES_T%d_ADDR", WI)) = ES_R_FGT_POSES_T0_ADDR, error, "pose chunks are not window-aligned alike"
.endrepeat

; --- ROM blobs: the six worlds -----------------------------------------------
.repeat ES_R_FGT_WORLD_CHUNKS, WI
.segment .sprintf("BANK%d", .ident(.sprintf("ES_R_FGT_WORLD_T%d_WIN", WI)))
.ident(.sprintf("fgt_world_t%d", WI)):
    .incbin "fgt/fgt_world.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_world_t%d", WI)) = .ident(.sprintf("ES_R_FGT_WORLD_T%d_BANK", WI)), error, "world chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_world_t%d", WI))) = .ident(.sprintf("ES_R_FGT_WORLD_T%d_ADDR", WI)), error, "world chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_WORLD_T%d_BANK", WI)) = ES_R_FGT_WORLD_T0_BANK + WI, error, "world chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_WORLD_T%d_ADDR", WI)) = ES_R_FGT_WORLD_T0_ADDR, error, "world chunks are not window-aligned alike"
.endrepeat

; (revisits) each revisit layout's world, a claim of its own (fgt_world6 ..
; fgt_world11: engine/features/fgt_tracks/feature.toml)
.repeat FGT_N_TRACKS - FGT_N_BASE_WORLDS, LI
.repeat 8, WI
.segment .sprintf("BANK%d", .ident(.sprintf("ES_R_FGT_WORLD%d_T%d_WIN", LI + FGT_N_BASE_WORLDS, WI)))
.ident(.sprintf("fgt_world%d_t%d", LI + FGT_N_BASE_WORLDS, WI)):
    .incbin .sprintf("fgt/fgt_world%d.bin", LI + FGT_N_BASE_WORLDS), WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_world%d_t%d", LI + FGT_N_BASE_WORLDS, WI)) = .ident(.sprintf("ES_R_FGT_WORLD%d_T%d_BANK", LI + FGT_N_BASE_WORLDS, WI)), error, "revisit world chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_world%d_t%d", LI + FGT_N_BASE_WORLDS, WI))) = .ident(.sprintf("ES_R_FGT_WORLD%d_T%d_ADDR", LI + FGT_N_BASE_WORLDS, WI)), error, "revisit world chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_WORLD%d_T%d_BANK", LI + FGT_N_BASE_WORLDS, WI)) = .ident(.sprintf("ES_R_FGT_WORLD%d_T0_BANK", LI + FGT_N_BASE_WORLDS)) + WI, error, "revisit world chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_WORLD%d_T%d_ADDR", LI + FGT_N_BASE_WORLDS, WI)) = .ident(.sprintf("ES_R_FGT_WORLD%d_T0_ADDR", LI + FGT_N_BASE_WORLDS)), error, "revisit world chunks are not window-aligned alike"
.endrepeat
.endrepeat

.repeat ES_R_FGT_TILES_CHUNKS, WI
.segment .sprintf("BANK%d", .ident(.sprintf("ES_R_FGT_TILES_T%d_WIN", WI)))
.ident(.sprintf("fgt_tiles_t%d", WI)):
    .incbin "fgt/fgt_tiles.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_tiles_t%d", WI)) = .ident(.sprintf("ES_R_FGT_TILES_T%d_BANK", WI)), error, "tile chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_tiles_t%d", WI))) = .ident(.sprintf("ES_R_FGT_TILES_T%d_ADDR", WI)), error, "tile chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_TILES_T%d_BANK", WI)) = ES_R_FGT_TILES_T0_BANK + WI, error, "tile chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_TILES_T%d_ADDR", WI)) = ES_R_FGT_TILES_T0_ADDR, error, "tile chunks are not window-aligned alike"
.endrepeat

.repeat ES_R_FGT_SKY_CHR_CHUNKS, WI
.segment .sprintf("BANK%d", .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_WIN", WI)))
.ident(.sprintf("fgt_sky_chr_t%d", WI)):
    .incbin "fgt/fgt_sky_chr.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_sky_chr_t%d", WI)) = .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_BANK", WI)), error, "sky chr chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_sky_chr_t%d", WI))) = .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_ADDR", WI)), error, "sky chr chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_BANK", WI)) = ES_R_FGT_SKY_CHR_T0_BANK + WI, error, "sky chr chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_SKY_CHR_T%d_ADDR", WI)) = ES_R_FGT_SKY_CHR_T0_ADDR, error, "sky chr chunks are not window-aligned alike"
.endrepeat

; --- ROM blobs: the car frames ------------------------------------------------
.repeat ES_R_FGT_CARS_CHUNKS, WI
.segment .sprintf("BANK%d", .ident(.sprintf("ES_R_FGT_CARS_T%d_WIN", WI)))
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
.segment .sprintf("BANK%d", .ident(.sprintf("ES_R_FGT_SHOW_T%d_WIN", WI)))
.ident(.sprintf("fgt_show_t%d", WI)):
    .incbin "fgt/fgt_show.bin", WI * 32768, 32768
.assert ^.ident(.sprintf("fgt_show_t%d", WI)) = .ident(.sprintf("ES_R_FGT_SHOW_T%d_BANK", WI)), error, "showroom chunk bank drifted"
.assert .loword(.ident(.sprintf("fgt_show_t%d", WI))) = .ident(.sprintf("ES_R_FGT_SHOW_T%d_ADDR", WI)), error, "showroom chunk addr drifted"
.assert .ident(.sprintf("ES_R_FGT_SHOW_T%d_BANK", WI)) = ES_R_FGT_SHOW_T0_BANK + WI, error, "showroom chunk banks are not consecutive"
.assert .ident(.sprintf("ES_R_FGT_SHOW_T%d_ADDR", WI)) = ES_R_FGT_SHOW_T0_ADDR, error, "showroom chunks are not window-aligned alike"
.endrepeat

; --- ROM blobs: small tables (one window, the allocator's packing) ----------
.macro FGT_BLOB label, file, claim_win, claim_bank, claim_addr, claim_size
    .segment .sprintf("BANK%d", claim_win)       ; the window's segment (vendor/rom/exhirom_6m.cfg)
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
FGT_BLOB fgt_lines_st_hi_bin, "fgt/fgt_lines_st_hi.bin", ES_R_FGT_LINES_ST_HI_WIN, ES_R_FGT_LINES_ST_HI_BANK, ES_R_FGT_LINES_ST_HI_ADDR, ES_R_FGT_LINES_ST_HI_SIZE
FGT_BLOB fgt_lines_cell_bin, "fgt/fgt_lines_cell.bin", ES_R_FGT_LINES_CELL_WIN, ES_R_FGT_LINES_CELL_BANK, ES_R_FGT_LINES_CELL_ADDR, ES_R_FGT_LINES_CELL_SIZE
FGT_BLOB fgt_sky_chr2_bin, "fgt/fgt_sky_chr2.bin", ES_R_FGT_SKY_CHR2_WIN, ES_R_FGT_SKY_CHR2_BANK, ES_R_FGT_SKY_CHR2_ADDR, ES_R_FGT_SKY_CHR2_SIZE
FGT_BLOB fgt_paths_bin, "fgt/fgt_paths.bin", ES_R_FGT_PATHS_WIN, ES_R_FGT_PATHS_BANK, ES_R_FGT_PATHS_ADDR, ES_R_FGT_PATHS_SIZE
FGT_BLOB fgt_sin_bin, "fgt/fgt_sin.bin", ES_R_FGT_SIN_WIN, ES_R_FGT_SIN_BANK, ES_R_FGT_SIN_ADDR, ES_R_FGT_SIN_SIZE
FGT_BLOB fgt_ui_title_chr_bin, "fgt/fgt_title_chr.bin", ES_R_FGT_UI_TITLE_CHR_WIN, ES_R_FGT_UI_TITLE_CHR_BANK, ES_R_FGT_UI_TITLE_CHR_ADDR, ES_R_FGT_UI_TITLE_CHR_SIZE
FGT_BLOB fgt_badges_bin, "fgt/fgt_badges.bin", ES_R_FGT_BADGES_WIN, ES_R_FGT_BADGES_BANK, ES_R_FGT_BADGES_ADDR, ES_R_FGT_BADGES_SIZE
FGT_BLOB fgt_ui_event_chr_bin, "fgt/fgt_ui_event_chr.bin", ES_R_FGT_UI_EVENT_CHR_WIN, ES_R_FGT_UI_EVENT_CHR_BANK, ES_R_FGT_UI_EVENT_CHR_ADDR, ES_R_FGT_UI_EVENT_CHR_SIZE
FGT_BLOB fgt_parts_bin, "fgt/fgt_parts.bin", ES_R_FGT_PARTS_WIN, ES_R_FGT_PARTS_BANK, ES_R_FGT_PARTS_ADDR, ES_R_FGT_PARTS_SIZE
FGT_BLOB fgt_ui_panels_bin, "fgt/fgt_ui_panels.bin", ES_R_FGT_UI_PANELS_WIN, ES_R_FGT_UI_PANELS_BANK, ES_R_FGT_UI_PANELS_ADDR, ES_R_FGT_UI_PANELS_SIZE
FGT_BLOB fgt_ui_home_chr_bin, "fgt/fgt_ui_home_chr.bin", ES_R_FGT_UI_HOME_CHR_WIN, ES_R_FGT_UI_HOME_CHR_BANK, ES_R_FGT_UI_HOME_CHR_ADDR, ES_R_FGT_UI_HOME_CHR_SIZE
FGT_BLOB fgt_sky_grad_bin, "fgt/fgt_sky_grad.bin", ES_R_FGT_SKY_GRAD_WIN, ES_R_FGT_SKY_GRAD_BANK, ES_R_FGT_SKY_GRAD_ADDR, ES_R_FGT_SKY_GRAD_SIZE
FGT_BLOB fgt_floor_pals_bin, "fgt/fgt_floor_pals.bin", ES_R_FGT_FLOOR_PALS_WIN, ES_R_FGT_FLOOR_PALS_BANK, ES_R_FGT_FLOOR_PALS_ADDR, ES_R_FGT_FLOOR_PALS_SIZE
FGT_BLOB fgt_car_paints_bin, "fgt/fgt_car_paints.bin", ES_R_FGT_CAR_PAINTS_WIN, ES_R_FGT_CAR_PAINTS_BANK, ES_R_FGT_CAR_PAINTS_ADDR, ES_R_FGT_CAR_PAINTS_SIZE
FGT_BLOB fgt_intro_pal_bin, "fgt/fgt_intro_pal.bin", ES_R_FGT_INTRO_PAL_WIN, ES_R_FGT_INTRO_PAL_BANK, ES_R_FGT_INTRO_PAL_ADDR, ES_R_FGT_INTRO_PAL_SIZE
FGT_BLOB fgt_ui_shop_chr_bin, "fgt/fgt_ui_shop_chr.bin", ES_R_FGT_UI_SHOP_CHR_WIN, ES_R_FGT_UI_SHOP_CHR_BANK, ES_R_FGT_UI_SHOP_CHR_ADDR, ES_R_FGT_UI_SHOP_CHR_SIZE
FGT_BLOB fgt_hud_obj_bin, "fgt/fgt_hud_obj.bin", ES_R_FGT_HUD_OBJ_WIN, ES_R_FGT_HUD_OBJ_BANK, ES_R_FGT_HUD_OBJ_ADDR, ES_R_FGT_HUD_OBJ_SIZE
FGT_BLOB fgt_icons_bin, "fgt/fgt_icons.bin", ES_R_FGT_ICONS_WIN, ES_R_FGT_ICONS_BANK, ES_R_FGT_ICONS_ADDR, ES_R_FGT_ICONS_SIZE
FGT_BLOB fgt_intro_obj_bin, "fgt/fgt_intro_obj.bin", ES_R_FGT_INTRO_OBJ_WIN, ES_R_FGT_INTRO_OBJ_BANK, ES_R_FGT_INTRO_OBJ_ADDR, ES_R_FGT_INTRO_OBJ_SIZE
FGT_BLOB fgt_car_dir_bin, "fgt/fgt_car_dir.bin", ES_R_FGT_CAR_DIR_WIN, ES_R_FGT_CAR_DIR_BANK, ES_R_FGT_CAR_DIR_ADDR, ES_R_FGT_CAR_DIR_SIZE
FGT_BLOB fgt_intro_tl_bin, "fgt/fgt_intro_tl.bin", ES_R_FGT_INTRO_TL_WIN, ES_R_FGT_INTRO_TL_BANK, ES_R_FGT_INTRO_TL_ADDR, ES_R_FGT_INTRO_TL_SIZE
FGT_BLOB fgt_tags_pal_bin, "fgt/fgt_tags_pal.bin", ES_R_FGT_TAGS_PAL_WIN, ES_R_FGT_TAGS_PAL_BANK, ES_R_FGT_TAGS_PAL_ADDR, ES_R_FGT_TAGS_PAL_SIZE
FGT_BLOB fgt_stats_bin, "fgt/fgt_stats.bin", ES_R_FGT_STATS_WIN, ES_R_FGT_STATS_BANK, ES_R_FGT_STATS_ADDR, ES_R_FGT_STATS_SIZE
FGT_BLOB fgt_title_fx_bin, "fgt/fgt_title_fx.bin", ES_R_FGT_TITLE_FX_WIN, ES_R_FGT_TITLE_FX_BANK, ES_R_FGT_TITLE_FX_ADDR, ES_R_FGT_TITLE_FX_SIZE
FGT_BLOB fgt_intro_card_chr_bin, "fgt/fgt_intro_card_chr.bin", ES_R_FGT_INTRO_CARD_CHR_WIN, ES_R_FGT_INTRO_CARD_CHR_BANK, ES_R_FGT_INTRO_CARD_CHR_ADDR, ES_R_FGT_INTRO_CARD_CHR_SIZE
FGT_BLOB fgt_proj_k_bin, "fgt/fgt_proj_k.bin", ES_R_FGT_PROJ_K_WIN, ES_R_FGT_PROJ_K_BANK, ES_R_FGT_PROJ_K_ADDR, ES_R_FGT_PROJ_K_SIZE
FGT_BLOB fgt_sky_pal_bin, "fgt/fgt_sky_pal.bin", ES_R_FGT_SKY_PAL_WIN, ES_R_FGT_SKY_PAL_BANK, ES_R_FGT_SKY_PAL_ADDR, ES_R_FGT_SKY_PAL_SIZE
FGT_BLOB fgt_font_pal_bin, "fgt/fgt_font_pal.bin", ES_R_FGT_FONT_PAL_WIN, ES_R_FGT_FONT_PAL_BANK, ES_R_FGT_FONT_PAL_ADDR, ES_R_FGT_FONT_PAL_SIZE
FGT_BLOB fgt_hud_obj_pal_bin, "fgt/fgt_hud_obj_pal.bin", ES_R_FGT_HUD_OBJ_PAL_WIN, ES_R_FGT_HUD_OBJ_PAL_BANK, ES_R_FGT_HUD_OBJ_PAL_ADDR, ES_R_FGT_HUD_OBJ_PAL_SIZE
FGT_BLOB fgt_lines_st_lo_bin, "fgt/fgt_lines_st_lo.bin", ES_R_FGT_LINES_ST_LO_WIN, ES_R_FGT_LINES_ST_LO_BANK, ES_R_FGT_LINES_ST_LO_ADDR, ES_R_FGT_LINES_ST_LO_SIZE
FGT_BLOB fgt_sky_map_bin, "fgt/fgt_sky_map.bin", ES_R_FGT_SKY_MAP_WIN, ES_R_FGT_SKY_MAP_BANK, ES_R_FGT_SKY_MAP_ADDR, ES_R_FGT_SKY_MAP_SIZE
FGT_BLOB fgt_race_obj_bin, "fgt/fgt_race_obj.bin", ES_R_FGT_RACE_OBJ_WIN, ES_R_FGT_RACE_OBJ_BANK, ES_R_FGT_RACE_OBJ_ADDR, ES_R_FGT_RACE_OBJ_SIZE
FGT_BLOB fgt_minis_bin, "fgt/fgt_minis.bin", ES_R_FGT_MINIS_WIN, ES_R_FGT_MINIS_BANK, ES_R_FGT_MINIS_ADDR, ES_R_FGT_MINIS_SIZE
FGT_BLOB fgt_ui_event_map_bin, "fgt/fgt_ui_event_map.bin", ES_R_FGT_UI_EVENT_MAP_WIN, ES_R_FGT_UI_EVENT_MAP_BANK, ES_R_FGT_UI_EVENT_MAP_ADDR, ES_R_FGT_UI_EVENT_MAP_SIZE
FGT_BLOB fgt_evening_bin, "fgt/fgt_evening.bin", ES_R_FGT_EVENING_WIN, ES_R_FGT_EVENING_BANK, ES_R_FGT_EVENING_ADDR, ES_R_FGT_EVENING_SIZE
FGT_BLOB fgt_title_film_bin, "fgt/fgt_title_film.bin", ES_R_FGT_TITLE_FILM_WIN, ES_R_FGT_TITLE_FILM_BANK, ES_R_FGT_TITLE_FILM_ADDR, ES_R_FGT_TITLE_FILM_SIZE
FGT_BLOB fgt_intro_card_map_bin, "fgt/fgt_intro_card_map.bin", ES_R_FGT_INTRO_CARD_MAP_WIN, ES_R_FGT_INTRO_CARD_MAP_BANK, ES_R_FGT_INTRO_CARD_MAP_ADDR, ES_R_FGT_INTRO_CARD_MAP_SIZE
FGT_BLOB fgt_surfaces_bin, "fgt/fgt_surfaces.bin", ES_R_FGT_SURFACES_WIN, ES_R_FGT_SURFACES_BANK, ES_R_FGT_SURFACES_ADDR, ES_R_FGT_SURFACES_SIZE
FGT_BLOB fgt_title_band_bin, "fgt/fgt_title_band.bin", ES_R_FGT_TITLE_BAND_WIN, ES_R_FGT_TITLE_BAND_BANK, ES_R_FGT_TITLE_BAND_ADDR, ES_R_FGT_TITLE_BAND_SIZE
FGT_BLOB fgt_ui_home_map_bin, "fgt/fgt_ui_home_map.bin", ES_R_FGT_UI_HOME_MAP_WIN, ES_R_FGT_UI_HOME_MAP_BANK, ES_R_FGT_UI_HOME_MAP_ADDR, ES_R_FGT_UI_HOME_MAP_SIZE
FGT_BLOB fgt_ui_shop_map_bin, "fgt/fgt_ui_shop_map.bin", ES_R_FGT_UI_SHOP_MAP_WIN, ES_R_FGT_UI_SHOP_MAP_BANK, ES_R_FGT_UI_SHOP_MAP_ADDR, ES_R_FGT_UI_SHOP_MAP_SIZE
FGT_BLOB fgt_ui_title_map_bin, "fgt/fgt_ui_title_map.bin", ES_R_FGT_UI_TITLE_MAP_WIN, ES_R_FGT_UI_TITLE_MAP_BANK, ES_R_FGT_UI_TITLE_MAP_ADDR, ES_R_FGT_UI_TITLE_MAP_SIZE
FGT_BLOB fgt_font_bin, "fgt/fgt_font.bin", ES_R_FGT_FONT_WIN, ES_R_FGT_FONT_BANK, ES_R_FGT_FONT_ADDR, ES_R_FGT_FONT_SIZE
FGT_BLOB fgt_proj_t_bin, "fgt/fgt_proj_t.bin", ES_R_FGT_PROJ_T_WIN, ES_R_FGT_PROJ_T_BANK, ES_R_FGT_PROJ_T_ADDR, ES_R_FGT_PROJ_T_SIZE
FGT_BLOB fgt_proj_y_bin, "fgt/fgt_proj_y.bin", ES_R_FGT_PROJ_Y_WIN, ES_R_FGT_PROJ_Y_BANK, ES_R_FGT_PROJ_Y_ADDR, ES_R_FGT_PROJ_Y_SIZE
FGT_BLOB fgt_bear_bin, "fgt/fgt_bear.bin", ES_R_FGT_BEAR_WIN, ES_R_FGT_BEAR_BANK, ES_R_FGT_BEAR_ADDR, ES_R_FGT_BEAR_SIZE
FGT_BLOB fgt_ui_event_pal_bin, "fgt/fgt_ui_event_pal.bin", ES_R_FGT_UI_EVENT_PAL_WIN, ES_R_FGT_UI_EVENT_PAL_BANK, ES_R_FGT_UI_EVENT_PAL_ADDR, ES_R_FGT_UI_EVENT_PAL_SIZE
FGT_BLOB fgt_ui_home_pal_bin, "fgt/fgt_ui_home_pal.bin", ES_R_FGT_UI_HOME_PAL_WIN, ES_R_FGT_UI_HOME_PAL_BANK, ES_R_FGT_UI_HOME_PAL_ADDR, ES_R_FGT_UI_HOME_PAL_SIZE
FGT_BLOB fgt_ui_shop_pal_bin, "fgt/fgt_ui_shop_pal.bin", ES_R_FGT_UI_SHOP_PAL_WIN, ES_R_FGT_UI_SHOP_PAL_BANK, ES_R_FGT_UI_SHOP_PAL_ADDR, ES_R_FGT_UI_SHOP_PAL_SIZE
FGT_BLOB fgt_ui_title_pal_bin, "fgt/fgt_ui_title_pal.bin", ES_R_FGT_UI_TITLE_PAL_WIN, ES_R_FGT_UI_TITLE_PAL_BANK, ES_R_FGT_UI_TITLE_PAL_ADDR, ES_R_FGT_UI_TITLE_PAL_SIZE
FGT_BLOB fgt_title_fx_pal_bin, "fgt/fgt_title_fx_pal.bin", ES_R_FGT_TITLE_FX_PAL_WIN, ES_R_FGT_TITLE_FX_PAL_BANK, ES_R_FGT_TITLE_FX_PAL_ADDR, ES_R_FGT_TITLE_FX_PAL_SIZE
FGT_BLOB fgt_icons_pal_bin, "fgt/fgt_icons_pal.bin", ES_R_FGT_ICONS_PAL_WIN, ES_R_FGT_ICONS_PAL_BANK, ES_R_FGT_ICONS_PAL_ADDR, ES_R_FGT_ICONS_PAL_SIZE
FGT_BLOB fgt_intro_card_pal_bin, "fgt/fgt_intro_card_pal.bin", ES_R_FGT_INTRO_CARD_PAL_WIN, ES_R_FGT_INTRO_CARD_PAL_BANK, ES_R_FGT_INTRO_CARD_PAL_ADDR, ES_R_FGT_INTRO_CARD_PAL_SIZE
FGT_BLOB fgt_sky_bd_bin, "fgt/fgt_sky_bd.bin", ES_R_FGT_SKY_BD_WIN, ES_R_FGT_SKY_BD_BANK, ES_R_FGT_SKY_BD_ADDR, ES_R_FGT_SKY_BD_SIZE
; BLOBS-END
.segment "CODE"

; (revisits) the per-layout tables: far data (read with `f:`) — twelve
; layouts' worth would not fit ROM0
.pushseg
.segment "FARCODE"
; per layout, six grid slots: x, y (texels), heading (65536ths of a turn)
fgt_grid_tab:
.repeat FGT_N_TRACKS, TI
  .repeat 6, GI
    .word .ident(.sprintf("FGT_TRACK%d_GRID%d_X", TI, GI))
    .word .ident(.sprintf("FGT_TRACK%d_GRID%d_Y", TI, GI))
    .word .ident(.sprintf("FGT_TRACK%d_GRID%d_HEADING", TI, GI)) * 256
  .endrepeat
.endrepeat

; (new tracks) per layout, its parameter record (LP_REC bytes; tools/fgt/
; tracks_convert.py layout_params -> pack.py -> fgt_tracks.inc): its circuit
; (name and sky), the waypoint reach, the flags (LPF_*), the road's physics
; profile, the plain tile under its cones. Read at the race's arm
; (fgt_race.asm fgtr_lparam) and by the sky (fgt_sky.asm fgtk_arm_far).
fgt_lparam_tab:
.repeat FGT_N_TRACKS, TI
    .byte .ident(.sprintf("FGT_TRACK%d_CIRCUIT", TI))
    .byte .ident(.sprintf("FGT_TRACK%d_REACH", TI))
    .byte .ident(.sprintf("FGT_TRACK%d_LFLAGS", TI))
    .byte .ident(.sprintf("FGT_TRACK%d_PHYS", TI))
    .byte .ident(.sprintf("FGT_TRACK%d_PLAIN", TI))
    .byte .ident(.sprintf("FGT_TRACK%d_MMUL", TI))          ; the minimap: its multiplier,
    .byte .ident(.sprintf("FGT_TRACK%d_MOX", TI)) / 16      ; and its origin, sixteen texels
    .byte .ident(.sprintf("FGT_TRACK%d_MOY", TI)) / 16      ; a unit (tracks_convert mini_params)
    .assert .ident(.sprintf("FGT_TRACK%d_MMUL", TI)) >= 3 && .ident(.sprintf("FGT_TRACK%d_MMUL", TI)) <= 6, error, "fgt_lparam_tab: a minimap multiplier outside 3..6 (fgth_dot adds it up)"
    .assert .ident(.sprintf("FGT_TRACK%d_MOX", TI)) .mod 16 = 0 && .ident(.sprintf("FGT_TRACK%d_MOY", TI)) .mod 16 = 0, error, "fgt_lparam_tab: a minimap origin off the 16-texel grid"
    .assert .ident(.sprintf("FGT_TRACK%d_CIRCUIT", TI)) < FGT_N_CIRCUITS, error, "fgt_lparam_tab: a layout's circuit has no sky"
    .assert .ident(.sprintf("FGT_TRACK%d_REACH", TI)) >= 40 && .ident(.sprintf("FGT_TRACK%d_REACH", TI)) < FGT_SEEK_REACH, error, "fgt_lparam_tab: a waypoint reach outside 40..95"
.endrepeat
.assert * - fgt_lparam_tab = FGT_N_TRACKS * LP_REC, error, "fgt_lparam_tab: LP_REC bytes a layout"

; per layout: 1 + the floor-palette slot of the first of the water's two
; shimmering colours (tracks_convert.py: the materials water_hi1 / water_hi2,
; by name; 0: the layout has none) — fgt_water.asm fgtw_arm
fgt_shim_tab:
.repeat FGT_N_TRACKS, TI
    .byte .ident(.sprintf("FGT_TRACK%d_SHIM", TI))
.endrepeat

; per layout: racing-line waypoint count
fgt_pathn_tab:
.repeat FGT_N_TRACKS, TI
    .word .ident(.sprintf("FGT_TRACK%d_PATH_N", TI))
.endrepeat

; per layout: its world's first chunk bank and window address (fgt_floor
; fgtf_select): the first visits' six share the fgt_world claim, eight
; chunks apiece; each revisit's is its own claim
fgt_world_bank:
.repeat FGT_N_BASE_WORLDS, TI
    .word ES_R_FGT_WORLD_T0_BANK + TI * 8
.endrepeat
.repeat FGT_N_TRACKS - FGT_N_BASE_WORLDS, LI
    .word .ident(.sprintf("ES_R_FGT_WORLD%d_T0_BANK", LI + FGT_N_BASE_WORLDS))
.endrepeat
; the music's fade curve (main.asm fgt_music_tick): the driver's global music
; volume (TAD: (p + 1) / 256 of the song's own) at each of FGT_MPOS + 1 steps,
; 0 silent .. FGT_MPOS full. Equal ratios a step, offset to reach silence:
; g = (10^(-1.7 (1 - n / 45)) - 10^-1.7) / (1 - 10^-1.7), p = round(256 g) - 1
; — 0.76 dB a step at the top, so the fall's first half second is a smooth
; slope and its last quarter the quiet tail; every third step (the rise's,
; FGT_MUP) is a different volume, so a rise sends a command every frame
fgt_mcurve:
    .byte 0, 0, 0, 1, 1, 2, 3, 3, 4, 5, 6, 7, 9, 10, 11, 13, 15, 17, 19, 21, 23, 26, 29
    .byte 32, 36, 40, 44, 48, 53, 59, 65, 71, 78, 86, 94, 103, 113, 124, 136, 149, 163, 178, 195, 213, 233, 255
.assert * - fgt_mcurve = FGT_MPOS + 1, error, "fgt_mcurve: one volume a step"

fgt_world_addr:
.repeat FGT_N_BASE_WORLDS, TI
    .word ES_R_FGT_WORLD_T0_ADDR
.endrepeat
.repeat FGT_N_TRACKS - FGT_N_BASE_WORLDS, LI
    .word .ident(.sprintf("ES_R_FGT_WORLD%d_T0_ADDR", LI + FGT_N_BASE_WORLDS))
.endrepeat
.popseg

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
.ifdef FGT_MSU1
.include "tad_ready.inc"
.include "scenes/opening.asm"
.endif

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
.ifdef FGT_MSU1
    lda z:ES_SM_CTL
    cmp #FGT_SCENE_OPENING
    bne @game
    lda z:opening::US_OLIVE             ; the emblem moves: its OAM. (Never with
    beq :+                              ; the film's window: game_add.toml)
    jsr oam_nmi_dma
:   .a8
    .i16
    jsl opening::nmi_far
    rts
@game:
    .a8
    .i16
.endif
    jsr oam_nmi_dma
    jsr fgtt_nmi
    lda z:ES_SM_CTL                     ; the running scene
    cmp #FGT_SCENE_TITLE
    bne :+
    jsr title::fgsc_fade_nmi            ; the intro's palette and card layers
    jsr title::fgin_nmi                 ; ...and its emblem frames
    jsl title::fgev_nmi_far             ; the evening: colours, stars, the train
.ifdef FGT_MSU1
    lda a:US_ALIVE                      ; the opening's flash, over the title's
    beq @no_flash                       ; first frames
    jsl opening::live_nmi_far
@no_flash:
    .a8
    .i16
.endif
    jmp title::fgti_nmi
:   .a8
    .i16
    cmp #FGT_SCENE_MENU
    bne :+
    lda a:US_MCARD                      ; the LOADING card: its scroll only
    beq @menu
    jmp menu::fgcd_nmi
@menu:
    .a8
    .i16
    jsr menu::fgsh_nmi
    jsr menu::fgtb_vofs_nmi             ; (the ending's credits roll)
    jsl menu::mx_nmi_far                ; (nt6u) DRIVERS' exit window
    jmp menu::fgsc_bars_nmi
:   .a8
    .i16
    cmp #FGT_SCENE_RACE
    bne @done
    jsr race::fgtp_nmi
    jsr race::fgts_nmi
    jsr race::fgtn_nmi                  ; (new tracks) a knocked cone's map cell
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

str_loading:     .asciiz "LOADING"     ; the LOADING card (scenes/menu.asm)
.ifdef FGT_FILMCHECK
; (the console test build only: game/forge_gt/msu1/film_check.inc)
fc_dec_l:
    .a16
    .i16
    jsr fgtt_put_dec
    rtl
fc_s_none:  .asciiz "THE FILM DID NOT PLAY"
fc_s_ok:    .asciiz "FILM CHECK: NO FAULTS"
fc_s_bad:   .asciiz "FILM CHECK: PROBLEM"
fc_s_skip:  .asciiz "FILM CHECK: SKIPPED"
fc_s_at:    .asciiz "AT PICTURE"
fc_s_also:  .asciiz "PROBLEM"
fc_s_zero:  .asciiz "NO PICTURE SHOWN"
fc_s_miss:  .asciiz "PICTURES MISSING"
fc_s_tot:   .asciiz "A TOTAL IS NOT 0"
fc_s_l1:    .asciiz "PICTURES SHOWN        FLAG"
fc_s_l2:    .asciiz "SHORT       OUT OF ORDER"
fc_s_l3:    .asciiz "LATE       SEEK     OVER"
fc_s_blank: .asciiz "                            "
.endif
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
str_noclass:   .asciiz "NOT FOR CLASS"  ; + the car's class letter, a cell on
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
str_nogain:    .asciiz "NO GAIN"
str_fits:      .asciiz "FITS"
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
.ifdef FGT_MSU1
FGT_SCENE_OPENING = 3
sm_enter_tab: .word .loword(title::enter), .loword(menu::enter), .loword(race::enter), .loword(opening::enter)
sm_tick_tab:  .word .loword(title::tick),  .loword(menu::tick),  .loword(race::tick), .loword(opening::tick)
sm_exit_tab:  .word .loword(title::exit),  .loword(menu::exit),  .loword(race::exit), .loword(opening::exit)
.else
sm_enter_tab: .word .loword(title::enter), .loword(menu::enter), .loword(race::enter)
sm_tick_tab:  .word .loword(title::tick),  .loword(menu::tick),  .loword(race::tick)
sm_exit_tab:  .word .loword(title::exit),  .loword(menu::exit),  .loword(race::exit)
.endif

.assert US_MSTING < $2000 && US_MST < $2000 && US_MDLY < $2000 && US_MLIN < $2000 && US_MGO < $2000 && US_MCARD < $2000, error, "fgt_music_tick: its state is not in the low work RAM DB 0 reaches"
.assert US_MLEV < $2000 && US_MVOL < $2000 && US_MWAIT < $2000 && US_SONG_NEXT < $2000 && US_FFAST < $2000, error, "fgt_music_tick: its state is not in the low work RAM DB 0 reaches"
; --- fgt_music_tick: no song is cut ----------------------------------------------
; The music has a level of its own, US_MLEV: a step on the fade curve,
; 0..FGT_MPOS (fgt_mcurve: the driver's global music volume at each step, a
; perceptual curve — equal ratios a step, offset so that it reaches silence).
; The rules:
;
;   a transition starts                the scene manager's fade-out (a scene
;     (US_MST)                         change), or a song asked for with a
;                                      page (US_SONG_NEXT: RESULTS -> EVENTS,
;                                      RESULTS -> the ending, the ending ->
;                                      HOME; the pause's RESTART / EXIT, the
;                                      menu's race start): the level falls a
;                                      step a frame, 45 frames from full, while
;                                      the screen stays up (fgt_fade holds it
;                                      until the last FGT_SCREEN_OUT steps). A
;                                      waiting song loads once the music is
;                                      silent; then nothing rises until the
;                                      next scene is in (the switch has run)
;                                      and the driver has a song loaded — the
;                                      new one, or the old one if nothing
;                                      changed. US_MDLY frames first: the
;                                      title's START effect plays out. With
;                                      no song sounding (the pause's way out:
;                                      the driver holds the music) the level
;                                      is nought at once;
;   otherwise                          the level rises FGT_MUP steps a frame to
;                                      full (15 frames), a step only once the
;                                      last one's volume went to the driver: a
;                                      song loaded under silence starts at the
;                                      first step queued after its load and
;                                      climbs from its first note;
;   the flag's sting (US_MSTING)       int24's linear path, unchanged, on its
;                                      own level US_MLIN (0..15, volume 17
;                                      times it): two levels a frame down, the
;                                      sting loaded, one a frame up.
;
; A menu page that reloads its backdrop and keeps its song fades the SCREEN
; only: the music is not touched (audit-2 N4).
; The driver takes ONE command a frame and may be busy (a load in progress):
; US_MVOL is the volume it was last given, and the send is retried until it
; takes. On the way down, a volume waits for an effect queued the same frame
; (the effect goes first: Tad_Process sends a waiting command before an
; effect — the title's START sound), and so on the way up once the scene is
; running (a menu's sounds; the engine of a restarted race, whose song came
; in late); in a fade-in it does not (a command a frame, as int24's rise: the
; race's engine starts when the fade-in is done).
; TICK: ok — a fade counted in frames of picture, like the screen's own: a look, not a game rate
; CONTRACT fgt_music_tick
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the level stepped; at most one volume command queued; a waiting
;             song started once the old one is silent
;   clobbers: A, X, Y, N, Z, C
;   assumes:  once a frame from the main loop, after sm_tick, before fgt_fade
;   tail:     rts (the work is far code, fgt_music_far: jsl, rtl)
fgt_music_tick:
    .a16
    .i16
    jsl fgt_music_far
    rts
; thunks for the far code: the driver's API is in this bank, behind jsr — the
; same registers, widths and flags in and out
fgt_load_song_l:
    jsr Tad_LoadSong
    rtl
fgt_song_loaded_l:
    jsr Tad_IsSongLoaded
    rtl
fgt_queue_cmd_l:
    jsr Tad_QueueCommand
    rtl
fgt_song_playing_l:
    jsr Tad_IsSongPlaying
    rtl
fade_tick_l:
    jsr fade_tick
    rtl
; (new tracks) an effect queued from far code (fgt_cones.asm). A8 I16, A = the
; effect, as Tad_QueueSoundEffect takes it.
fgt_sfx_l:
    jsr Tad_QueueSoundEffect
    rtl
.pushseg
.segment "FARCODE"
fgt_music_far:
    .a16
    .i16
    sep #$20
    .a8
    lda a:US_MSTING
    beq @curve
    lda z:ES_SM_CTL + 2                 ; a scene change: the curve takes over
    cmp #1                              ; from the sting's level, and a sting
    bne @lin                            ; not yet loaded is dropped
    lda a:US_MLIN
    sta a:US_MLEV
    asl
    adc a:US_MLEV                       ; (C clear: MLIN <= 15)
    sta a:US_MLEV                       ; MLIN * 3: 0..45
    lda #0
    sta a:US_MSTING
    sta a:US_SONG_NEXT
    bra @curve
@lin:
    .a8
    .i16
    jmp fgt_music_lin
@curve:
    .a8
    .i16
    ; ---- a transition starts -------------------------------------------------
    lda z:ES_SM_CTL + 2
    cmp #1
    beq :+
    lda a:US_SONG_NEXT
    beq @going
:   .a8
    .i16
    lda a:US_MST
    beq :+
    rep #$20
    .a16
    jsl title::leaving_far              ; the title goes on while it leaves
    sep #$20
    .a8
    bra @going
:   .a8
    .i16
    lda #1
    sta a:US_MST
    jsl fgt_song_playing_l              ; no song sounding (the pause holds
    bcs @going                          ; the music; or none yet): nothing to
    lda #0                              ; fall — silent at once, the screen's
    sta a:US_MLEV                       ; fade not held, and the song loads
    lda #FGT_SILENT_DLY                 ; where int24's did (its eight-frame
    sta a:US_MDLY                       ; fall, then the hold): RESTART RACE's
    lda #FGT_MUSIC_HOLD                 ; race starts as int24's
    sta a:US_MWAIT
@going:
    .a8
    .i16
    lda a:US_MST
    beq @rise
    lda a:US_MDLY                       ; the title's START effect first
    beq :+
    dec a
    sta a:US_MDLY
    jmp @done
:   .a8
    .i16
    lda a:US_MLEV
    beq @silent
    dec a
    sta a:US_MLEV
    lda #FGT_MUSIC_HOLD
    sta a:US_MWAIT
    bra @send
@silent:
    .a8
    .i16
    ; Silent. The driver applies a volume at its next song tick, which for
    ; some songs is longer than a frame: loading the moment nought was ASKED
    ; for cut those songs at a third of their level. So a waiting song loads
    ; once the driver has been given the nought, and FGT_MUSIC_HOLD frames more.
    lda a:US_MVOL
    bne @send                           ; (not accepted yet: it is sent below)
    lda a:US_SONG_NEXT
    beq @arrive
    lda a:US_MWAIT
    beq :+
    dec a
    sta a:US_MWAIT
    bra @done
:   .a8
    .i16
    lda a:US_SONG_NEXT
    dec a
    pha
    lda #0
    sta a:US_SONG_NEXT
    pla
    jsl fgt_load_song_l
    bra @done
@arrive:
    .a8
    .i16
    ; ...and the music comes back once the transition has arrived: not while
    ; the screen is going (phase 1) or the switch is to run (phase 2: the next
    ; scene's enter, which asks for its song, has not), and with a song loaded
    lda z:ES_SM_CTL + 2
    dec a
    cmp #2
    bcc @done
    lda a:US_MGO                        ; (the menu, for the race: the race's
    bne @done                           ; song waits for the race)
    jsl fgt_song_loaded_l
    bcc @done
    lda #0
    sta a:US_MST
@rise:
    .a8
    .i16
    ; ---- up FGT_MUP steps, once the step before went to the driver -------
    lda a:US_MLEV
    cmp #FGT_MPOS
    bcs @full
    rep #$20
    .a16
    and #255
    tax
    sep #$20
    .a8
    lda f:fgt_mcurve, x
    cmp a:US_MVOL
    bne @send
    txa
    clc
    adc #FGT_MUP
    cmp #FGT_MPOS
    bcc :+
    lda #FGT_MPOS
:   .a8
    .i16
    sta a:US_MLEV
    bra @send
@full:
    .a8
    .i16
    lda a:US_MVOL                       ; full and sent (the race's frames:
    inc a                               ; nothing more)
    beq @done
    bra @send
@send:
    .a8
    .i16
    lda a:US_MST                        ; falling, or the scene running: an
    bne :+                              ; effect waiting goes first (rising in
    lda z:ES_SM_CTL + 2                 ; a fade-in, the volume does, as
    bne :++                             ; int24's: the race's engine waits for
:   .a8                                 ; the fade-in's last command)
    .i16
    lda z:Tad_sfxQueue_sfx
    cmp #$FF
    bne @done
:   .a8
    .i16
    rep #$20
    .a16
    lda a:US_MLEV
    and #255
    tax
    sep #$20
    .a8
    lda f:fgt_mcurve, x
    jmp fgt_music_send
@done:
    .a8
    .i16
    rep #$20
    .a16
    rtl

; fgt_music_lin: the flag's sting, int24's path on its own level (US_MLIN,
; 0..15). Entered A8 I16, left A16 I16 by rtl (fgt_music_send's tail).
fgt_music_lin:
    .a8
    .i16
    lda a:US_MSTING                     ; the sting's first frame: from full
    cmp #2
    beq :+
    lda #2
    sta a:US_MSTING
    lda #15
    sta a:US_MLIN
:   .a8
    .i16
    lda a:US_SONG_NEXT
    beq @nowait
    lda a:US_MLIN
    sec
    sbc #FGT_MUSIC_STEP
    bcs :+
    lda #0
:   .a8
    .i16
    sta a:US_MLIN
    beq :+
    lda #FGT_MUSIC_HOLD
    sta a:US_MWAIT
    bra @send
:   .a8
    .i16
    lda a:US_MVOL                       ; (as the curve's: nought accepted,
    bne @send                           ; and FGT_MUSIC_HOLD frames more)
    lda a:US_MWAIT
    beq :+
    dec a
    sta a:US_MWAIT
    bra @out
:   .a8
    .i16
    lda a:US_SONG_NEXT                  ; silent: the sting
    dec a
    pha
    lda #0
    sta a:US_SONG_NEXT
    pla
    jsl fgt_load_song_l
    bra @out
@nowait:
    .a8
    .i16
    lda a:US_MLIN
    cmp #15
    bcc :+
    lda #0                              ; full again: the sting is in, and
    sta a:US_MSTING                     ; the curve has the music from here
    lda #FGT_MPOS
    sta a:US_MLEV
    bra @send
:   .a8
    .i16
    inc a
    sta a:US_MLIN
@send:
    .a8
    .i16
    lda a:US_MLIN
    asl
    asl
    asl
    asl
    clc
    adc a:US_MLIN                       ; level * 17: 0..255
    bra fgt_music_send
@out:
    .a8
    .i16
    rep #$20
    .a16
    rtl

; fgt_music_send: A (A8) to the driver as its global music volume, unless it
; already has it. Entered A8 I16, left A16 I16 by rtl.
fgt_music_send:
    .a8
    .i16
    cmp a:US_MVOL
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
    jsl fgt_queue_cmd_l
    ply
    bcc @out                            ; the driver is busy: again next frame
    tya
    sta a:US_MVOL
@out:
    .a8
    .i16
    rep #$20
    .a16
    rtl

; fgt_card_frame: the LOADING card's frame (scenes/menu.asm mn_card_arm): its
; lines a step on, and the bank's reload a FGT_CARD_SLICE call at a time for
; as long as the frame has the lines for it — until the beam reaches
; FGT_CARD_LINE (or the load is done), so the frame's work (with the loop's
; own Tad_Process after it) ends inside the picture and the next VBlank's
; scroll is never missed. A call that starts in the VBlank (lines 225 on,
; where the frame's work begins after the NMI) belongs to this frame.
; CONTRACT fgt_card_frame_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      the card's scroll staged; the load advanced
;   clobbers: A, X, Y, N, Z, C, V
;   assumes:  the menu scene, the card up (US_MCARD); once a frame, before
;             the loop's Tad_Process
; (far code: the main loop's jsl; the driver's API through the thunks)
;   tail:     rtl
fgt_card_frame_far:
    .a16
    .i16
    jsl menu::fgcd_step
    sep #$20
    .a8
@pump:
    .a8
    .i16
    jsl fgt_song_loaded_l
    bcs @out
    lda a:$2137                         ; SLHV: latch the H/V counters
    lda a:$213F                         ; STAT78: reset the read flip-flops
    lda a:$213D                         ; OPVCT low
    xba
    lda a:$213D                         ; OPVCT high (bit 0 is line bit 8)
    and #1
    xba
    rep #$20
    .a16
    cmp #FGT_CARD_LINE
    bcc :+
    cmp #FGT_VBLANK_LINE
    bcc @out16
:   .a16
    .i16
    sep #$20
    .a8
    jsl Tad_Process
    bra @pump
@out:
    .a8
    .i16
    rep #$20
@out16:
    .a16
    .i16
    rtl

; fgt_fade: the screen's fade a frame, as the music's transition allows — held
; at its level while the music has more than FGT_SCREEN_OUT steps to fall (the
; screen goes dark with the music's last quarter second), two levels a frame
; for the LOADING card (US_FFAST: an eight-frame fade).
; CONTRACT fgt_fade_far
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   out:      fade_tick run none, once or twice
;   clobbers: A, N, Z, C
;   assumes:  once a frame from the main loop, after fgt_music_tick
;   tail:     rtl (far code: the main loop's jsl; fade_tick through fade_tick_l)
fgt_fade_far:
    .a16
    .i16
    sep #$20
    .a8
    lda a:US_MST
    beq @tick
    lda z:ES_FADE_CTL + 1
    cmp #2                              ; going out
    bne @tick
    lda a:US_MLEV
    cmp #(FGT_SCREEN_OUT + 1)
    bcs @hold
@tick:
    .a8
    .i16
    rep #$20
    .a16
    jsl fade_tick_l
    sep #$20
    .a8
    lda a:US_FFAST
    beq @hold
    rep #$20
    .a16
    jsl fade_tick_l
@hold:
    rep #$20
    .a16
    rtl

.popseg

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
; the next frame where it could hold one of theirs up. What the engine leaves,
; the rivals' voice may have (fgt_rival_send, below): music, then the
; player's engine, then the rivals.
;
;   mode 1: the effect must play. If neither effect channel reports it and
;           one of them is free (or plays the rivals' low-priority voice,
;           which the driver gives way: vendor/tad/patches/0003), queue it
;           again — at most every FGT_ENG_RETRY frames once the queue has
;           taken it; a lower id (an event) queued the same frame wins the
;           queue and it waits a frame. US_ENG_KICK restarts it in place
;           (after a pause). Otherwise send the pitch if it moved by at least
;           1/256 of itself (6.8 cents) or the effect changed channel.
;   mode 2: release it (SET_SFX_PITCH, release bit), then mode 0.
; A frame with no pitch due reads nothing from the driver (the report is
; looked at every FGT_ENG_POLL + 1 frames to notice a displaced engine), so
; it costs a few dozen cycles; a frame that sends costs a couple of hundred
; (docs/audit/forge_gt-engine-audio-impl.md has the measurement). A frame
; that ran two race ticks (US_ENG_HOLD, set by fgsn_tick) sends nothing: it
; is the dearest frame the game has (audit-1 A1-1).
; TICK: ok — a retry back-off counted in frames: how soon to ask the driver again, not a rate anything is heard at
FGT_ENG_RETRY   = 8                     ; frames between two starts of the engine effect
FGT_ENG_POLL    = 7                     ; ...and between two looks at the driver's report with nothing to send
FGT_ENG_RELEASE = $80                   ; SET_SFX_PITCH parameter 1: release the effect
FGT_ENG_CHAN9   = $40                   ; ...: sfx channel 9 (clear: 8); SET_SFX_VOLUME's likewise
FGT_DUE_PITCH   = $01                   ; US_ENG_DUE: the engine's pitch is due
FGT_DUE_LOOKED  = $40                   ; ...: the driver's report was read this frame (US_ENG_IDS)
FGT_DUE_QUEUED  = $80                   ; ...: the engine queued something this frame
FGT_RIV_FIRST   = SFX::rival_four       ; the rivals' effects (tools/fgt/engine_voices.py): the
FGT_RIV_PACK    = SFX::rival_pack       ; last ones, a block — rival_<family> x 5, then the pack
.assert N_SOUND_EFFECTS < $44, error, "forge_gt: 68+ effects would let the driver's sfx status ports alias the loader's ready word (vendor/tad/patches/0002)"
.assert FGT_RIV_PACK = N_SOUND_EFFECTS - 1, error, "forge_gt: the rivals' effects must be the last (an id from FGT_RIV_FIRST up is a rival, or $ff none)"
; TICK: ok — the routine runs once a frame by design: the IO slot it shares is the driver's one a frame
; WIDTH-RISK: entry and exit A16 I16; one A8 window (the driver's calls are
; A8, and Tad_GetSfxIds wants I16: X carries both channels' ids); every exit
; goes through @out's or @quit's rep. The pitch arithmetic is an A16 island inside it,
; closed again before any A8 code.
; CONTRACT fgt_engine_send
;   entry:    A16 I16 DB=0
;   exit:     A16 I16
;   in:       US_ENG_MODE, US_ENG_SFX, US_ENG_WANT, US_ENG_KICK, US_ENG_HOLD; US_RIV_*
;   out:      at most one play-sound-effect queued or one command queued
;             (either only if this frame's Tad_Process will send it, except
;             the engine's own start, which a lower id may take the place of)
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
    lda a:US_ENG_HOLD
    beq :+
    stz a:US_ENG_HOLD                   ; two race ticks ran: everything waits a frame
    jmp @quit
:   .a8
    .i16
    stz a:US_ENG_DUE
    lda a:US_ENG_WAIT                   ; the restart's back-off counts FRAMES (it
    beq :+                              ; counted looks at the report, which are
    dec a                               ; every eighth frame with nothing due: a
    sta a:US_ENG_WAIT                   ; displaced engine came back late)
:   .a8
    .i16
    lda a:US_ENG_MODE
    bne :+
    jmp @rival
:   .a8
    .i16
    cmp #1
    bne @look
    ; ---- is a pitch due? It moved by 1/256 of what was sent (computed once
    ; a frame: audit-1 A1-1) -----------------------------------------------------
    rep #$20
    .a16
    lda a:US_ENG_SENT
    beq @due                            ; (never sent: send)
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
    bcc @notdue
@due:
    .a16
    .i16
    sep #$20
    .a8
    lda #FGT_DUE_PITCH
    sta a:US_ENG_DUE
    bra @look
@notdue:
    .a16
    .i16
    sep #$20
    .a8
    ; ---- most frames: nothing to send, nothing to look at. The driver's
    ; report is read only when a pitch is due, a restart or release is
    ; asked for, or every FGT_ENG_POLL frames (to see an engine an event
    ; has displaced) ------------------------------------------------------------
    lda a:US_ENG_KICK
    bne @look
    dec a:US_ENG_POLL
    bpl @rivaljmp
    lda #FGT_ENG_POLL
    sta a:US_ENG_POLL
@look:
    .a8
    .i16
    jsr fgt_sfx_ids                     ; X = channel 8's effect | channel 9's << 8
    bcc @quit                           ; (not current: nothing can be sent this frame)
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
    ; only into a FREE effect channel, or one playing the rivals' voice (a
    ; low-priority effect: the driver gives that one way): with two events
    ; playing the driver would put it in place of one of them, cutting it
    ; short; it comes back when one of them ends. A free channel reports
    ; $ff, the rivals' effects are the ids from FGT_RIV_FIRST up.
    rep #$20
    .a16
    txa
    sep #$20
    .a8
    cmp #FGT_RIV_FIRST
    bcs @start
    xba
    cmp #FGT_RIV_FIRST
    bcs @start
@rivaljmp:
    .a8
    .i16
    jmp @rival
@wait:
    .a8
    .i16
    jmp @rival                          ; (a start not yet heard: wait for it)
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
    jmp @rival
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
    lda a:US_ENG_DUE
    and #FGT_DUE_PITCH
    beq @rival                          ; moved by less: not worth a command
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
    bcc @out                            ; (refused: the rivals would be too)
    lda a:US_ENG_WANT
    sta a:US_ENG_SENT
    lda a:US_ENG_WANT + 1
    sta a:US_ENG_SENT + 1
@out:
    .a8
    .i16
    lda #FGT_DUE_QUEUED                 ; (the frame's IO is spoken for, or an
    tsb a:US_ENG_DUE                    ; event has the queue: the rivals wait)
@rival:
    .a8
    .i16
    lda a:US_ENG_DUE
    bmi :+
.ifndef FGT_ENGINE_NOPITCH              ; (the control build: no rivals' voice)
    jsr fgt_rival_send
.endif
:   .a8
    .i16
    rep #$20
    .a16
@idle:
    .a16
    .i16
    FGT_HPROF 3, 16
    rts

; --- fgt_sfx_ids: the driver's report, read at most once a frame ----------------
; WIDTH-RISK: entered and left A8 I16 (fgt_engine_send's window).
; CONTRACT fgt_sfx_ids
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      carry set and X = channel 8's effect id | channel 9's << 8
;             ($ff none) if the report is current; carry clear if not
;   clobbers: A, X, N, Z, C
;   assumes:  fgt_engine_send cleared US_ENG_DUE this frame
;   tail:     rts
fgt_sfx_ids:
    .a8
    .i16
    lda a:US_ENG_DUE
    and #FGT_DUE_LOOKED
    bne @have
    jsr Tad_GetSfxIds
    bcc @no
    stx a:US_ENG_IDS
    lda #FGT_DUE_LOOKED
    tsb a:US_ENG_DUE
    sec
    rts
@have:
    .a8
    .i16
    ldx a:US_ENG_IDS
    sec
@no:
    .a8
    .i16
    rts

; --- fgt_rival_send: the rivals' voice, with what the engine leaves -------------
; The second effect channel plays the rivals near the player (fgt_snd.asm
; fgsn_rival says which effect, how loud, what pitch): a low-priority effect,
; started silent into a FREE channel only while the player's engine plays on
; the other, then faded with the forked driver's SET_SFX_VOLUME
; (vendor/tad/patches/0003) and bent with SET_SFX_PITCH. Every event that
; finds both channels busy takes the rivals' channel (the driver gives a
; low-priority effect way), and this starts it again, silent, when that
; channel is free once more: it fades back in.
;
; It runs only when the engine has queued nothing this frame, and queues only
; through Tad_QueueCommandIfIdle / Tad_QueueSoundEffectIfIdle — so music,
; then the player's engine, then the rivals: one IO transaction a frame,
; theirs only when nobody else wants it. Per frame at most ONE of:
;   * a start (US_RIV_SFX), or its restart in place after a pause;
;   * a volume: when the wanted volume differs from the sent one by
;     FGT_RIV_VSTEP or more (or is 0 and the sent one is not), a step of at
;     most FGT_RIV_VMOVE towards it;
;   * a pitch: when the wanted pitch moved by 1/64 of the sent one (27 cents)
;     or more — a rev step or the doppler's turn;
;     (both due: the one not sent last time);
;   * a release, once nothing is near and the volume sent is 0, or at the
;     flag / the race's exit (US_RIV_MODE 2).
; Another effect wanted (one rival / the pack): the playing one is faded to
; 0 first, then the new one started (the driver gives the old one's channel).
; The report is read when something is due, or every FGT_ENG_POLL + 1
; frames while the voice should sound (to see it come back after an event).
FGT_RIV_VSTEP = 4                       ; volume units worth a command
FGT_RIV_VMOVE = 16                      ; the most one command moves it (a fade in to
                                        ; FGSN_RIV_VMAX in about seven commands)
; WIDTH-RISK: entered and left A8 I16 (fgt_engine_send's window); two A16
; islands (the pitch arithmetic, the parameter words), each closed before
; the A8 code after it.
; CONTRACT fgt_rival_send
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   in:       US_RIV_MODE / SFX / VOL / VSENT / WANT / PSENT / KICK / WAIT, US_ENG_SFX
;   out:      at most one effect or command queued, only if this frame's
;             Tad_Process sends it
;   clobbers: A, X, Y, N, Z, C
;   assumes:  fgt_engine_send's tail: the engine queued nothing this frame
;   tail:     rts
fgt_rival_send:
    .a8
    .i16
    lda a:US_RIV_WAIT                   ; the retry back-off runs every frame
    beq :+
    dec a
    sta a:US_RIV_WAIT
:   .a8
    .i16
    lda a:US_RIV_MODE
    bne :+
    rts
:   .a8
    .i16
    cmp #1
    bne @look                           ; (mode 2: release)
    lda a:US_RIV_KICK
    bne @look
    lda a:US_RIV_VOL                    ; nothing wanted, nothing sent, nothing
    ora a:US_RIV_VSENT                  ; playing: idle
    ora a:US_RIV_ON
    bne :+
    rts
:   .a8
    .i16
    jsr fgt_riv_due                     ; something to send?
    sta a:US_RIV_DUE                    ; (kept for @steady: worked out once)
    bcs @look
    lda a:US_ENG_DUE                    ; ...or the report is in hand already
    and #FGT_DUE_LOOKED
    bne @look
    lda a:US_ENG_POLL                   ; ...or the engine's poll moment
    beq @look
    rts
@look:
    .a8
    .i16
    jsr fgt_sfx_ids
    bcs :+
    rts
:   .a8
    .i16
    ; ---- which channel plays a rival (an id FGT_RIV_FIRST .. FGT_RIV_PACK) ----
    rep #$20
    .a16
    txa
    sep #$20
    .a8
    ldy #0
    cmp #FGT_RIV_FIRST
    bcc :+
    cmp #FGT_RIV_PACK + 1
    bcc @found
:   .a8
    .i16
    iny
    xba
    cmp #FGT_RIV_FIRST
    bcc @none
    cmp #FGT_RIV_PACK + 1
    bcc @found
@none:
    .a8
    .i16
    ; ---- not playing ----------------------------------------------------------
    lda #0
    sta a:US_RIV_ON
    sta a:US_RIV_KICK                   ; (nothing to restart: it starts anew)
    sta a:US_RIV_VSENT                  ; (nothing sounds: its volume is due again)
    lda a:US_RIV_MODE
    cmp #1
    beq :+
    lda #0                              ; (released, or the song load ended it)
    sta a:US_RIV_MODE
    rts
:   .a8
    .i16
    lda a:US_RIV_VOL
    bne :+
    rts                                 ; nobody near: nothing to start
:   .a8
    .i16
    lda a:US_RIV_WAIT
    beq @free
    rts                                 ; (a start not yet heard: wait for it)
@free:
    .a8
    .i16
    jsr fgt_riv_other                   ; the engine on one channel, the other free?
    bcs :+
    rts
:   .a8
    .i16
    lda a:US_RIV_SFX
    jsr Tad_QueueSoundEffectIfIdle
    bcs @started
    rts
@found:
    .a8
    .i16
    ; ---- playing (A = its effect, Y = its channel) ----------------------------
    pha
    lda a:US_RIV_MODE
    cmp #1
    beq :+
    pla
    jmp @release
:   .a8
    .i16
    lda a:US_RIV_KICK                   ; the pause keyed it off: again, in place
    beq :+
    pla
    lda a:US_RIV_SFX
    bra @restart
:   .a8
    .i16
    pla
    cmp a:US_RIV_SFX
    beq @steady
    ; ---- another effect is wanted: this one faded out first ---------------------
    lda a:US_RIV_VSENT
    beq :+
    lda #0
    jmp @volto
:   .a8
    .i16
    lda a:US_RIV_SFX
@restart:
    .a8
    .i16
    pha
    jsr fgt_riv_other                   ; only with the engine on the other channel
    pla                                 ; (it takes this channel: the old one is
    bcs :+                              ; low priority, the driver gives it way)
    rts
:   .a8
    .i16
    jsr Tad_QueueSoundEffectIfIdle
    bcs @started
    rts
@started:
    .a8
    .i16
    lda #FGT_ENG_RETRY
    sta a:US_RIV_WAIT
    lda #1
    sta a:US_RIV_ON
    lda #0
    sta a:US_RIV_KICK
    sta a:US_RIV_VSENT                  ; it starts silent
    sta a:US_RIV_PSENT                  ; ...and needs its pitch
    sta a:US_RIV_PSENT + 1
    sta a:US_RIV_ALT                    ; ...first: heard only once it is right
    rts
@steady:
    .a8
    .i16
    lda a:US_RIV_VOL
    ora a:US_RIV_VSENT
    bne :+
    jmp @release                        ; silent and nobody near: give it back
:   .a8
    .i16
    lda a:US_RIV_DUE                    ; A bit 0 the volume, bit 1 the pitch
    bne :+
    rts
:   .a8
    .i16
    cmp #3
    bne :+
    lda a:US_RIV_ALT                    ; both: the one not sent last (ALT 0,
                                        ; a volume last or a start: the pitch)
:   .a8
    .i16
    lsr
    bcc @pitch
    lda a:US_RIV_VOL
@volto:
    .a8
    .i16
    ; ---- the volume: a step of at most FGT_RIV_VMOVE towards A ----------------
    sec
    sbc a:US_RIV_VSENT
    bcs @up
    cmp #<(-FGT_RIV_VMOVE)         ; (negative: down)
    bcs @move
    lda #<(-FGT_RIV_VMOVE)
    bra @move
@up:
    .a8
    .i16
    cmp #FGT_RIV_VMOVE
    bcc @move
    lda #FGT_RIV_VMOVE
@move:
    .a8
    .i16
    clc
    adc a:US_RIV_VSENT
    pha
    rep #$20
    .a16
    and #$00FF
    tax                                 ; parameter 0: the volume
    sep #$20
    .a8
    tya                                 ; 0 / 1: the channel
    beq :+
    lda #FGT_ENG_CHAN9
:   .a8
    .i16
    rep #$20
    .a16
    and #$00FF
    tay                                 ; parameter 1
    sep #$20
    .a8
    lda #TadCommand::SET_SFX_VOLUME
    jsr Tad_QueueCommandIfIdle
    pla
    bcc :+
    sta a:US_RIV_VSENT
    stz a:US_RIV_ALT                    ; (the volume went: the pitch is next)
:   .a8
    .i16
    rts
@pitch:
    .a8
    .i16
    rep #$20
    .a16
    lda a:US_RIV_WANT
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
    jsr Tad_QueueCommandIfIdle
    bcc :+
    rep #$20
    .a16
    lda a:US_RIV_WANT
    sta a:US_RIV_PSENT
    sep #$20
    .a8
    lda #1
    sta a:US_RIV_ALT
:   .a8
    .i16
    rts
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
    bcc :+
    lda #0
    sta a:US_RIV_ON
    lda a:US_RIV_MODE
    cmp #1
    beq :+
    lda #0                              ; (mode 2: done)
    sta a:US_RIV_MODE
:   .a8
    .i16
    rts

; --- fgt_riv_due: what the rivals' voice has to send -----------------------------
; WIDTH-RISK: entered and left A8 I16; one A16 island (the pitch threshold).
; CONTRACT fgt_riv_due
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      carry set if something is due; A bit 0 the volume, bit 1 the pitch
;   clobbers: A, N, Z, C
;   assumes:  nothing
;   tail:     rts
fgt_riv_due:
    .a8
    .i16
    phx
    ldx #0
    lda a:US_RIV_VOL
    cmp a:US_RIV_VSENT
    beq @pitch
    lda a:US_RIV_VOL
    beq @vol                            ; fading out: every step to 0
    sec
    sbc a:US_RIV_VSENT
    bcs :+
    eor #$FF
    inc a
:   .a8
    .i16
    cmp #FGT_RIV_VSTEP
    bcc @pitch
@vol:
    .a8
    .i16
    ldx #1
@pitch:
    .a8
    .i16
    rep #$20
    .a16
    lda a:US_RIV_PSENT
    beq @pdue                           ; (never sent: send)
    .repeat 6
        lsr                             ; the threshold: 1/64 of what was sent
    .endrepeat
    pha
    lda a:US_RIV_WANT
    sec
    sbc a:US_RIV_PSENT
    bpl :+
    eor #$FFFF
    inc a
:   .a16
    .i16
    cmp 1, s
    pla
    bcc @pend
@pdue:
    .a16
    .i16
    inx
    inx
@pend:
    .a16
    .i16
    sep #$20
    .a8
    txa
    plx
    cmp #1                              ; carry: something is due
    rts

; --- fgt_riv_other: may the rivals' voice start? ------------------------------
; Only into a FREE channel with the player's engine on the other one (US_ENG_IDS:
; read this frame) — never in place of an event, never with the engine away.
; WIDTH-RISK: entered and left A8 I16.
; CONTRACT fgt_riv_other
;   entry:    A8 I16 DB=0
;   exit:     A8 I16
;   out:      carry set if one channel plays the engine and the other is free
;             or plays the rivals' voice (Y = the rivals' channel, if found)
;   clobbers: A, N, Z, C
;   assumes:  fgt_sfx_ids succeeded this frame
;   tail:     rts
fgt_riv_other:
    .a8
    .i16
    lda a:US_ENG_IDS
    cmp a:US_ENG_SFX
    beq @eng8
    lda a:US_ENG_IDS + 1
    cmp a:US_ENG_SFX
    bne @no
    lda a:US_ENG_IDS                    ; the engine on 9: is 8 free (or the rivals')?
    bra @other
@eng8:
    .a8
    .i16
    lda a:US_ENG_IDS + 1
@other:
    .a8
    .i16
    cmp #FGT_RIV_FIRST                  ; $ff (free) or a rival's: from FGT_RIV_FIRST up
    rts
@no:
    .a8
    .i16
    clc
    rts
; each circuit's own song (assets/fgt_audio/README.md has the reasons): the
; coast, the mountain road, the city at night, the desert, the short ring,
; and the big circuit that hosts the final. Read by the menu (which asks for
; the song before the race) and by the race (which makes sure of it).
; (new tracks) The race songs by NUMBER (tools/fgt/gen_game_data.py
; RACE_SONGS; the music fold): 0..5 the songs written for the six first-visit
; circuits, from 6 on the new circuits' songs and NEON HARBOR's acid song, in
; the order they were folded. A layout plays race song FGT_LAYOUT<t>_SONGC
; (gen_game_data.py CIRCUIT_SONG_OF: every circuit its own; an old revisit
; still in place its circuit's; layout 11 GRAND CIRCUIT's). Indexed by layout.
FGT_SONG_C0 = Song::race_a
FGT_SONG_C1 = Song::race_e
FGT_SONG_C2 = Song::race_b
FGT_SONG_C3 = Song::race_c
FGT_SONG_C4 = Song::race_f
FGT_SONG_C5 = Song::race_d
FGT_SONG_C6 = Song::race_g
FGT_SONG_C7 = Song::race_h
FGT_SONG_C8 = Song::race_i
FGT_SONG_C9 = Song::race_j
FGT_SONG_C10 = Song::race_k
FGT_SONG_C11 = Song::race_m
; the music test's race songs (menu_music.asm mt_rsong; gen_game_data.py
; MT_RACE), as TAD songs: worked out here, in the global scope, where the
; generated rows are constants
.repeat FGT_N_RACE_SONGS, RI
    .ident(.sprintf("FGT_MT_RSONG%d", RI)) = .ident(.sprintf("FGT_SONG_C%d", .ident(.sprintf("FGT_MT_RACE%d_SONG", RI))))
.endrepeat
fgt_track_song:
.repeat FGT_N_TRACKS, TI
    .byte .ident(.sprintf("FGT_SONG_C%d", .ident(.sprintf("FGT_LAYOUT%d_SONGC", TI))))
.endrepeat
.assert FGT_N_TRACKS = 12 && FGT_N_LAYOUTS = 12 && FGT_N_RACE_SONGS = 12, error, "fgt_track_song: FGT_SONG_C<k> is one a race song (gen_game_data.py RACE_SONGS), indexed by layout"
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
    ; the sample banks (vendor/tad TAD_SUPERFORGE_CHUNKS): the common audio
    ; data the loader asks for first is the title's bank's, and no chunk
    ; list is pending while Tad_Init sends the driver
    rep #$20
    .a16
    lda #0
    sta f:ES_TAD_BANKS_LONG             ; (every byte written: LoadAudioData
    sta f:ES_TAD_BANKS_LONG + 2         ; reads the bank as a word)
    sta f:ES_TAD_BANKS_LONG + 4
    sta f:ES_TAD_BANKS_LONG + 6
    sep #$20
    .a8
    lda f:Tad_SongBank + Song::title
    sta f:ES_TAD_BANKS_LONG
    jsl Tad_Init
    lda #TadAudioMode::STEREO
    sta a:Tad_audioMode
    lda #0
    sta f:US_SONG_NEXT_LONG
    sta f:US_MLEV_LONG
    sta f:US_MLIN_LONG                  ; (also US_MLEV's high byte in an A16 read)
    sta f:US_MWAIT_LONG
    sta f:US_MST_LONG                   ; no transition, no sting, no card
    sta f:US_MDLY_LONG
    sta f:US_MSTING_LONG
    sta f:US_FFAST_LONG
    sta f:US_MCARD_LONG
    sta f:US_MGO_LONG
    sta f:US_MVOL_LONG                  ; (the screen is dark: so is the music)
    sta f:US_ENG_MODE_LONG              ; no engine voice until a race arms one
    sta f:US_RIV_MODE_LONG              ; ...nor the rivals' voice
    sta f:US_RIV_WAIT_LONG
    sta f:US_ENG_HOLD_LONG
    sta f:US_ENG_WAIT_LONG              ; fgt_engine_send counts it down every
                                        ; frame from this one, before any race
                                        ; arms (fgsn_arm) and sets it
    ldx #0
    lda #TadCommand::SET_GLOBAL_MUSIC_VOLUME
    jsr Tad_QueueCommandOverride
    ; a song is loaded in the frames of a fade, which have nothing else to do:
    ; twice the driver's default slice, so it is in before the next scene. The
    ; title's (its bank's common audio data first) at FGT_BOOT_SLICE; the
    ; menu's enter returns to FGT_SONG_SLICE.
    ldx #FGT_BOOT_SLICE
    jsr Tad_SetTransferSize
    lda #0
    sta f:US_TRACK_LONG
    sta f:US_CODE_LONG                  ; the title's code: not entered
    sta f:US_TBACK_LONG                 ; (nt6u) the title from power-on: the intro
    sta f:US_RES_PLACE_LONG
    sta f:US_PAGE_LONG
    sta f:US_LAPN_LONG                  ; (no race's laps yet)
    sta f:US_ENDARM_LONG                ; the ending: nothing of it armed
    sta f:US_ENDLV_LONG                 ; ...and its test hook off
    rep #$20
    .a16
    jsl fgsv_rec_boot_far               ; the course records, or their seeds
    ldx #0
.ifdef FGT_MSU1
    lda #0
    sta f:US_OPENT_LONG
    sta f:US_ALIVE_LONG
.ifdef FGT_FILMCHECK
    sta f:US_FCHK_LONG + 14             ; not played; not on screen; not
    sta f:US_FCHK_LONG + 16             ; skipped
    sta f:US_FCHK_LONG + 20
.endif
    jsl opening::ready_far              ; the chip, the film and the track?
    ldx #0
    bcs @scene                          ; no: the title and its own intro
    sep #$20
    .a8
    lda #FGT_SCENE_OPENING
    sta z:ES_SM_CTL
    lda #Song::title
    jsr tad_ready                       ; the title's bank, whole, now
    rep #$20
    .a16
    ldx #(FGT_SCENE_OPENING * 2)
    jsr (sm_enter_tab, x)
    sep #$20
    .a8
    jsr tad_up                          ; the DSP is off mute: the cartridge's
    rep #$20                            ; sound will be heard
    .a16
    cli                                 ; (the scene arms its IRQ itself)
    bra @entered
@scene:
    .a16
    .i16
.endif
    jsr (sm_enter_tab, x)
@entered:
    .a16
    .i16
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
    jsr fgt_music_tick                  ; (first: a transition's music holds
    jsl fgt_fade_far                    ; the screen up)
    jsr fgt_engine_send                 ; last: the engine has what is left
    ; audio pump: once per frame, MAIN THREAD ONLY (the TAD ABI forbids calls
    ; from an interrupt) — as many as the frame affords under the LOADING card
    sep #$20
    .a8
    lda a:US_MCARD
    beq :+
    rep #$20
    .a16
    jsl fgt_card_frame_far
    sep #$20
    .a8
:   .a8
    .i16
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
