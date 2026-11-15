//! fgt-render: render a Terrific Audio Driver project to WAV for review.
//!
//! Uses TAD's own emulator crate (the real SPC700 driver binary running on an
//! S-SMP/S-DSP core), so what is rendered is what the console plays.
//!
//!   fgt-render info   <project>
//!   fgt-render render <project> <song|blank> <seconds> <out.wav>
//!                     [--mono] [--mask HEX] [--script FILE]
//!
//! A script is a text file of `frame sfx_name [pan]` lines.  Frames are NTSC
//! video frames (60.0988 Hz).  The script models the CPU-side queue: at most
//! one play_sound_effect per frame, the lowest sfx id winning a collision.
//! A `frame cmd ID P0 P1` line queues a raw IO command (e.g. the forked
//! driver's SET_SFX_PITCH, 24): as in `Tad_Process`, a waiting command is
//! sent before a waiting sound effect, one IO transaction a frame, and only
//! once the driver has acknowledged the last one.  `--pal` makes the frames
//! 50.007 Hz PAL frames.
//! Output is 32 kHz 16-bit stereo, the S-DSP's native rate.

use compiler::common_audio_data::{build_common_audio_data, CommonAudioData};
use compiler::driver_constants::{addresses, io_commands, AudioMode, AUDIO_RAM_SIZE};
use compiler::project::UniqueNamesProjectFile;
use compiler::samples::build_sample_and_instrument_data;
use compiler::sfx_file;
use compiler::songs::{blank_song, compile_mml_song, validate_song_size, SongData};
use compiler::sound_effects::{self, SfxExportOrder};
use compiler::textfile::load_text_file_with_limit;
use compiler::UnsignedValueNewType;
use tad_emu::TadEmulator;

use std::path::Path;

macro_rules! die {
    ($($arg:tt)*) => {{ eprintln!($($arg)*); std::process::exit(1) }};
}

const FRAME_HZ: f64 = 60.0988;
const RATE: f64 = 32000.0;

struct Project {
    pf: UniqueNamesProjectFile,
    cad: CommonAudioData,
    songs: Vec<SongData>,
}

fn load(path: &Path) -> Project {
    let pf = match compiler::project::load_project_file(path) {
        Err(e) => die!("Cannot load project file: {}", e),
        Ok(m) => match compiler::project::validate_project_file_names(m) {
            Ok(vm) => vm,
            Err(e) => die!("{}", e.multiline_display()),
        },
    };
    let samples = match build_sample_and_instrument_data(&pf) {
        Ok(s) => s,
        Err(e) => die!("{}", e.multiline_display()),
    };
    let sfx_src = match &pf.sound_effect_file {
        Some(s) => s,
        None => die!("project has no sound effect file"),
    };
    let sfxf = match sfx_file::load_sound_effects_file(sfx_src, &pf.parent_path) {
        Ok(f) => f,
        Err(e) => die!("{}", e),
    };
    let (sub, sfx) = match sound_effects::compile_sound_effects_file(
        &sfxf,
        &pf.instruments_and_samples,
        samples.pitch_table(),
    ) {
        Ok(v) => v,
        Err(e) => die!("{}", e.multiline_display()),
    };
    let combined =
        match sound_effects::combine_sound_effects(&sfx, &pf.sfx_export_order, pf.default_sfx_flags)
        {
            Ok(v) => v,
            Err(e) => die!("Error compiling sound effects: {}", e),
        };
    let cad = match build_common_audio_data(&samples, &sub, &combined) {
        Ok(d) => d,
        Err(e) => die!("{}", e.multiline_display()),
    };
    let mut songs = Vec::new();
    for song in pf.songs.list().iter() {
        let mml = match load_text_file_with_limit(&song.source, &pf.parent_path) {
            Ok(t) => t,
            Err(e) => die!("{}: {}", song.name, e),
        };
        let sd = match compile_mml_song(
            &mml.contents,
            &mml.file_name,
            Some(song.name.clone()),
            &pf.instruments_and_samples,
            samples.pitch_table(),
        ) {
            Ok(s) => s,
            Err(e) => die!("{}", e.multiline_display()),
        };
        if let Err(e) = validate_song_size(&sd, cad.data().len()) {
            die!("{}: {}", song.name, e.multiline_display());
        }
        songs.push(sd);
    }
    Project { pf, cad, songs }
}

fn info(p: &Project) {
    let base = usize::from(addresses::COMMON_DATA);
    let cad_len = p.cad.data().len() + (p.cad.data().len() % 2);
    println!("common_data_addr {}", base);
    println!("common_data_size {}", cad_len);
    println!("brr_bytes {}", p.cad.brr_addr_range().len());
    println!("sfx_bytes {}", p.cad.sfx_data_and_tables_range().len());
    println!("pitch_table_bytes {}", p.cad.pitch_table_addr_range().len());
    println!("n_sfx {}", p.pf.sfx_export_order.n_sound_effects());
    for (i, n) in p.pf.sfx_export_order.export_order().iter().enumerate() {
        println!("sfx {} {}", i, n.as_str());
    }
    for s in &p.songs {
        let a = s.song_aram_size();
        let used = base + cad_len + a.total_size();
        let dur = s.duration().map(|d| d.as_secs_f64()).unwrap_or(-1.0);
        let mut loops = String::new();
        for (ci, c) in s.channels().iter().enumerate() {
            if let Some(c) = c {
                let lp = c
                    .loop_point
                    .map(|l| l.tick_counter.value() as i64)
                    .unwrap_or(-1);
                loops += &format!(" {}:{}/{}", ci, lp, c.tick_counter.value());
            }
        }
        println!(
            "song {} data {} echo {} aram_end {} free {} duration_s {:.3} timer {} looping {} chan:loop/ticks{}",
            s.name(),
            a.data_size,
            a.echo_buffer_size,
            used,
            AUDIO_RAM_SIZE as i64 - used as i64,
            dur,
            s.metadata().tick_clock.value(),
            if s.is_looping() { 1 } else { 0 },
            loops
        );
    }
}

fn write_wav(path: &str, stereo: &[i16]) {
    let n = stereo.len() * 2;
    let mut b = Vec::with_capacity(44 + n);
    b.extend_from_slice(b"RIFF");
    b.extend_from_slice(&((36 + n) as u32).to_le_bytes());
    b.extend_from_slice(b"WAVEfmt ");
    b.extend_from_slice(&16u32.to_le_bytes());
    b.extend_from_slice(&1u16.to_le_bytes());
    b.extend_from_slice(&2u16.to_le_bytes());
    b.extend_from_slice(&32000u32.to_le_bytes());
    b.extend_from_slice(&(32000u32 * 4).to_le_bytes());
    b.extend_from_slice(&4u16.to_le_bytes());
    b.extend_from_slice(&16u16.to_le_bytes());
    b.extend_from_slice(b"data");
    b.extend_from_slice(&(n as u32).to_le_bytes());
    for s in stereo {
        b.extend_from_slice(&s.to_le_bytes());
    }
    if let Err(e) = std::fs::write(path, b) {
        die!("cannot write {}: {}", path, e);
    }
}

fn render(p: &Project, args: &[String]) {
    if args.len() < 3 {
        die!("render <song|blank> <seconds> <out.wav> [--mono] [--mask HEX] [--script FILE]");
    }
    let song_name = &args[0];
    let seconds: f64 = args[1].parse().unwrap_or_else(|_| die!("bad seconds"));
    let out = &args[2];
    let mut mode = AudioMode::Stereo;
    let mut mask: u8 = 0xff;
    let mut frame_hz = FRAME_HZ;
    let mut script: Vec<(u64, u8, u8)> = Vec::new();
    let mut cmds: Vec<(u64, u8, u8, u8)> = Vec::new();
    let mut i = 3;
    while i < args.len() {
        match args[i].as_str() {
            "--mono" => mode = AudioMode::Mono,
            "--pal" => frame_hz = 50.007,
            "--mask" => {
                i += 1;
                mask = u8::from_str_radix(&args[i], 16).unwrap_or_else(|_| die!("bad mask"));
            }
            "--script" => {
                i += 1;
                let text = std::fs::read_to_string(&args[i])
                    .unwrap_or_else(|e| die!("cannot read script: {}", e));
                let order = p.pf.sfx_export_order.export_order();
                for line in text.lines() {
                    let line = line.split('#').next().unwrap().trim();
                    if line.is_empty() {
                        continue;
                    }
                    let f: Vec<&str> = line.split_whitespace().collect();
                    let frame: u64 = f[0]
                        .parse()
                        .unwrap_or_else(|_| die!("bad frame: {}", line));
                    if f[1] == "cmd" {
                        let b = |k: usize| -> u8 {
                            f.get(k)
                                .and_then(|v| v.parse().ok())
                                .unwrap_or_else(|| die!("bad cmd line: {}", line))
                        };
                        cmds.push((frame, b(2), b(3), b(4)));
                        continue;
                    }
                    let id = order
                        .iter()
                        .position(|n| n.as_str() == f[1])
                        .unwrap_or_else(|| die!("unknown sfx: {}", f[1]));
                    let pan: u8 = if f.len() > 2 {
                        f[2].parse().unwrap_or(64)
                    } else {
                        64
                    };
                    script.push((frame, id as u8, pan));
                }
                script.sort();
            }
            a => die!("unknown argument {}", a),
        }
        i += 1;
    }

    let blank = blank_song();
    let song: &SongData = if song_name == "blank" {
        &blank
    } else {
        p.songs
            .iter()
            .find(|s| s.name() == song_name)
            .unwrap_or_else(|| die!("unknown song {}", song_name))
    };

    let mut emu = TadEmulator::new();
    if let Err(e) = emu.load_song(&p.cad, song, None, mode) {
        die!("load_song: {:?}", e);
    }
    // TadCommand::SET_MUSIC_CHANNELS (12): sent as the first IO command, the
    // way a game would, because loading a song resets the mask.
    let mut mask_pending = mask != 0xff;

    let total = (seconds * RATE) as usize;
    let mut pcm: Vec<i16> = Vec::with_capacity(total * 2 + 1024);
    let mut si = 0usize;
    // the CPU-side queue: one pending (id, pan), lowest id wins
    let mut pending: Option<(u8, u8)> = None;
    let mut cmd_fifo: std::collections::VecDeque<(u8, u8, u8)> = std::collections::VecDeque::new();
    let mut ci = 0usize;
    cmds.sort_by_key(|c| c.0);
    let mut frame_done: i64 = -1;
    let mut lag = 0;
    while pcm.len() < total * 2 {
        let t = (pcm.len() / 2) as f64 / RATE;
        let frame = (t * frame_hz).floor() as i64;
        if frame > frame_done {
            frame_done = frame;
            while si < script.len() && (script[si].0 as i64) <= frame {
                let (_, id, pan) = script[si];
                pending = match pending {
                    Some((pid, ppan)) if pid <= id => Some((pid, ppan)),
                    _ => Some((id, pan)),
                };
                si += 1;
            }
            while ci < cmds.len() && (cmds[ci].0 as i64) <= frame {
                let (_, c, p0, p1) = cmds[ci];
                cmd_fifo.push_back((c, p0, p1));
                ci += 1;
            }
            // Tad_Process: one command per frame, if the last was acknowledged
            if mask_pending {
                if emu.try_send_io_command(12, mask, 0) {
                    mask_pending = false;
                }
            } else if let Some(&(c, p0, p1)) = cmd_fifo.front() {
                if emu.try_send_io_command(c, p0, p1) {
                    cmd_fifo.pop_front();
                }
            } else if let Some((id, pan)) = pending {
                if emu.try_send_io_command(io_commands::PLAY_SOUND_EFFECT, id, pan) {
                    pending = None;
                }
            }
        }
        let buf = emu.emulate();
        pcm.extend_from_slice(&buf[..]);
        let lc = emu.lag_counters();
        lag = lc.music + lc.sfx;
    }
    pcm.truncate(total * 2);
    write_wav(out, &pcm);
    println!("wrote {} ({} frames, driver lag ticks {})", out, total, lag);
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 3 {
        die!("usage: fgt-render info|render <project> ...");
    }
    let p = load(Path::new(&args[2]));
    match args[1].as_str() {
        "info" => info(&p),
        "render" => render(&p, &args[3..]),
        _ => die!("unknown command"),
    }
}
