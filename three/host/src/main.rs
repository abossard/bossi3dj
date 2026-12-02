mod cli;
mod metrics;
mod osc;
mod scene;
mod syphon;

use cli::{parse_args, CaptureMode, CliConfig};
use metrics::MetricsCollector;
use osc::{decode_osc_packet, OscDropLogger, OscEvent, OscQueue};
use serde::Serialize;
use std::ffi::{c_char, c_void, CStr};
use std::net::UdpSocket;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use syphon::SyphonPublisher;
use tauri::ipc::{InvokeBody, Request};
use tauri::{AppHandle, Manager, State, WebviewUrl, WebviewWindowBuilder};

#[derive(Serialize)]
struct PageConfig {
    width: u32,
    height: u32,
    capture_mode: String,
    syphon_name: String,
    osc_port: u16,
}

struct AppState {
    config: CliConfig,
    syphon: Arc<Mutex<Option<SyphonPublisher>>>,
    metrics: Arc<Mutex<MetricsCollector>>,
    osc_queue: Arc<Mutex<OscQueue>>,
    cb_ctx_ptr: Mutex<usize>,
}

struct HostCallbackContext {
    metrics: Arc<Mutex<MetricsCollector>>,
    app_handle: AppHandle,
    fatal_triggered: AtomicBool,
}

extern "C" fn on_sck_frame(
    user_data: *mut c_void,
    frame_id: u64,
    publish_ms: f64,
    timestamp_ms: f64,
    _width: u32,
    _height: u32,
    non_complete_count: u64,
) {
    if user_data.is_null() {
        return;
    }
    let ctx = unsafe { &*(user_data as *const HostCallbackContext) };
    if let Ok(mut m) = ctx.metrics.lock() {
        m.record_sck_frame(frame_id, timestamp_ms, publish_ms, non_complete_count);
    }
}

extern "C" fn on_gpu_complete(user_data: *mut c_void, frame_id: u64, gpu_ms: f64) {
    if user_data.is_null() {
        return;
    }
    let ctx = unsafe { &*(user_data as *const HostCallbackContext) };
    if let Ok(mut m) = ctx.metrics.lock() {
        m.record_gpu_complete(frame_id, gpu_ms);
    }
}

extern "C" fn on_sck_error(user_data: *mut c_void, fatal: bool, message: *const c_char) {
    if user_data.is_null() {
        return;
    }
    let msg = if message.is_null() {
        "unknown SCK error".to_string()
    } else {
        unsafe { CStr::from_ptr(message) }
            .to_string_lossy()
            .into_owned()
    };
    let ctx = unsafe { &*(user_data as *const HostCallbackContext) };
    if fatal {
        eprintln!("three-host: FATAL ScreenCaptureKit error: {msg}");
        if !ctx.fatal_triggered.swap(true, Ordering::SeqCst) {
            let handle = ctx.app_handle.clone();
            // Spawn off the capture/callback thread so shutdown never deadlocks re-entering captureQueue.
            std::thread::spawn(move || {
                handle.exit(1);
            });
        }
    } else {
        eprintln!("three-host: ScreenCaptureKit warning: {msg}");
    }
}

#[tauri::command]
fn get_config(state: State<'_, AppState>) -> PageConfig {
    PageConfig {
        width: state.config.width,
        height: state.config.height,
        capture_mode: state.config.capture_mode.as_str().to_string(),
        syphon_name: state.config.syphon_name.clone(),
        osc_port: state.config.osc_port,
    }
}

#[tauri::command]
fn osc_take(state: State<'_, AppState>) -> Vec<OscEvent> {
    let events = {
        let mut queue = state.osc_queue.lock().unwrap();
        queue.take()
    };
    if let Ok(mut m) = state.metrics.lock() {
        m.record_osc_take();
    }
    events
}

#[tauri::command]
fn report_raf(rendered: u64, state: State<'_, AppState>) {
    if let Ok(mut m) = state.metrics.lock() {
        m.record_raf(rendered);
    }
}

fn parse_header_f64(req: &Request<'_>, key: &str, default: f64) -> f64 {
    req.headers()
        .get(key)
        .and_then(|v| v.to_str().ok())
        .and_then(|s| s.parse::<f64>().ok())
        .unwrap_or(default)
}

fn parse_header_u64(req: &Request<'_>, key: &str, default: u64) -> u64 {
    req.headers()
        .get(key)
        .and_then(|v| v.to_str().ok())
        .and_then(|s| s.parse::<u64>().ok())
        .unwrap_or(default)
}

#[tauri::command]
fn publish_frame(request: Request<'_>, state: State<'_, AppState>) -> Result<f64, String> {
    let InvokeBody::Raw(bytes) = request.body() else {
        return Err("expected raw binary frame body".to_string());
    };
    let read_ms = parse_header_f64(&request, "x-read-ms", 0.0);
    let prev_total_ms = parse_header_f64(&request, "x-prev-total-ms", -1.0);
    let rendered = parse_header_u64(&request, "x-rendered", 0);
    let dropped = parse_header_u64(&request, "x-dropped", 0);

    let (frame_id, metal_ms) = {
        let guard = state.syphon.lock().map_err(|_| "syphon mutex poisoned")?;
        let publisher = guard
            .as_ref()
            .ok_or_else(|| "syphon server not running".to_string())?;
        publisher.publish_rgba(bytes, state.config.width, state.config.height)?
    };
    let ts_ms = syphon::monotonic_ms();
    if let Ok(mut m) = state.metrics.lock() {
        m.record_ipc_frame(
            frame_id,
            ts_ms,
            read_ms,
            metal_ms,
            prev_total_ms,
            rendered,
            dropped,
        );
    }
    Ok(metal_ms)
}

fn start_osc_thread(
    port: u16,
    osc_queue: Arc<Mutex<OscQueue>>,
    metrics: Arc<Mutex<MetricsCollector>>,
    shutdown: Arc<AtomicBool>,
) -> Result<(), String> {
    let bind_addr = format!("127.0.0.1:{port}");
    let socket =
        UdpSocket::bind(&bind_addr).map_err(|e| format!("failed to bind UDP {bind_addr}: {e}"))?;
    socket
        .set_read_timeout(Some(Duration::from_millis(200)))
        .map_err(|e| format!("set_read_timeout: {e}"))?;

    eprintln!("three-host: OSC listening on udp://{bind_addr}");

    // UDP receiver thread: parses OSC 1.0, drops unknown type tags cleanly, appends to bounded FIFO queue.
    std::thread::spawn(move || {
        let mut buf = [0u8; 65536];
        let mut drop_logger = OscDropLogger::default();
        while !shutdown.load(Ordering::Relaxed) {
            match socket.recv_from(&mut buf) {
                Ok((n, _src)) => {
                    let rx_ms = syphon::monotonic_ms();
                    let decoded = decode_osc_packet(&buf[..n], rx_ms);
                    for dropped in &decoded.dropped {
                        if drop_logger.should_log(&dropped.addr) {
                            eprintln!(
                                "three-host: dropping OSC message for '{}': {} (further errors for this address suppressed)",
                                dropped.addr, dropped.reason
                            );
                        }
                    }
                    let msg_count = decoded.events.len();
                    let decode_dropped = decoded.dropped.len();
                    let queue_dropped = if msg_count > 0 {
                        let mut queue = osc_queue.lock().unwrap();
                        queue.push(decoded.events)
                    } else {
                        0
                    };
                    if let Ok(mut m) = metrics.lock() {
                        m.record_osc(msg_count, decode_dropped, queue_dropped);
                    }
                }
                Err(ref e)
                    if e.kind() == std::io::ErrorKind::WouldBlock
                        || e.kind() == std::io::ErrorKind::TimedOut => {}
                Err(err) => {
                    eprintln!("three-host: udp recv error: {err}");
                }
            }
        }
    });

    Ok(())
}

fn main() {
    let config = match parse_args(std::env::args()) {
        Ok(c) => c,
        Err(msg) => {
            eprintln!("{msg}");
            std::process::exit(2);
        }
    };

    let scene_root = match config.scene_dir.as_deref() {
        Some(dir) => match scene::validate_scene_dir(dir) {
            Ok(canonical) => {
                eprintln!("three-host: serving external scene from {}", canonical.display());
                Some(canonical)
            }
            Err(err) => {
                eprintln!("three-host: {err}");
                std::process::exit(2);
            }
        },
        None => None,
    };

    syphon::begin_latency_critical_activity();

    let metrics = MetricsCollector::new(
        config.capture_mode.as_str(),
        &config.syphon_name,
        config.osc_port,
        config.width,
        config.height,
        config.frame_log.as_deref(),
    )
    .unwrap_or_else(|e| {
        eprintln!("three-host: {e}");
        std::process::exit(1);
    });

    let metrics = Arc::new(Mutex::new(metrics));
    let syphon_slot: Arc<Mutex<Option<SyphonPublisher>>> = Arc::new(Mutex::new(None));
    let osc_queue = Arc::new(Mutex::new(OscQueue::new()));
    let shutdown = Arc::new(AtomicBool::new(false));

    let app_state = AppState {
        config: config.clone(),
        syphon: Arc::clone(&syphon_slot),
        metrics: Arc::clone(&metrics),
        osc_queue: Arc::clone(&osc_queue),
        cb_ctx_ptr: Mutex::new(0),
    };

    let setup_cfg = config.clone();
    let setup_scene_root = scene_root.clone();
    let setup_shutdown = Arc::clone(&shutdown);
    let exit_metrics = Arc::clone(&metrics);
    let exit_syphon = Arc::clone(&syphon_slot);
    let exit_stats_path = config.stats_out.clone();
    let exit_shutdown = Arc::clone(&shutdown);

    let mut context = tauri::generate_context!();
    if let Some(ref dir) = scene_root {
        context.set_assets(Box::new(scene::DirAssets::new(dir.clone())));
    }

    let app = match tauri::Builder::default()
        .manage(app_state)
        .invoke_handler(tauri::generate_handler![
            get_config,
            osc_take,
            report_raf,
            publish_frame
        ])
        .setup(move |app| {
            let scale = syphon::best_screen_scale_factor(setup_cfg.width, setup_cfg.height);
            let logical_w = setup_cfg.width as f64 / scale;
            let logical_h = setup_cfg.height as f64 / scale;

            let window = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
                .title(format!("bossi3dj three-host ({})", setup_cfg.syphon_name))
                .inner_size(logical_w, logical_h)
                .decorations(false)
                .shadow(false)
                .resizable(false)
                .visible(true)
                .build()?;

            let ns_win = window.ns_window()?;
            let win_info = syphon::prepare_window(ns_win, setup_cfg.width, setup_cfg.height);
            eprintln!(
                "three-host: display=\"{}\" id={} res={}x{}@{:.1}Hz scale={:.2} window_pt={}x{} backing_px={}x{} capture_px={}x{} win_id={}",
                win_info.display_name_str(),
                win_info.display_id,
                win_info.display_px_w,
                win_info.display_px_h,
                win_info.display_hz,
                win_info.scale,
                win_info.logical_w,
                win_info.logical_h,
                win_info.backing_w,
                win_info.backing_h,
                setup_cfg.width,
                setup_cfg.height,
                win_info.window_id,
            );

            if !win_info.exact_backing {
                return Err(Box::new(std::io::Error::new(
                    std::io::ErrorKind::Other,
                    format!(
                        "window backing store {}x{} does not match requested --size {}x{} on display \"{}\" (scale {:.2}); refusing to silently upscale",
                        win_info.backing_w,
                        win_info.backing_h,
                        setup_cfg.width,
                        setup_cfg.height,
                        win_info.display_name_str(),
                        win_info.scale,
                    ),
                )));
            }

            let state = app.state::<AppState>();
            let ctx = Box::new(HostCallbackContext {
                metrics: Arc::clone(&state.metrics),
                app_handle: app.handle().clone(),
                fatal_triggered: AtomicBool::new(false),
            });
            let ctx_ptr = Box::into_raw(ctx);
            *state.cb_ctx_ptr.lock().unwrap() = ctx_ptr as usize;

            let publisher = SyphonPublisher::new(
                &setup_cfg.syphon_name,
                setup_cfg.width,
                setup_cfg.height,
                Some(on_gpu_complete),
                ctx_ptr as *mut c_void,
            )
            .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e))?;

            if setup_cfg.capture_mode == CaptureMode::Sck {
                publisher
                    .start_sck(
                        win_info.window_id,
                        setup_cfg.width,
                        setup_cfg.height,
                        on_sck_frame,
                        on_sck_error,
                        ctx_ptr as *mut c_void,
                    )
                    .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e))?;
            }
            *state.syphon.lock().unwrap() = Some(publisher);

            start_osc_thread(
                setup_cfg.osc_port,
                Arc::clone(&state.osc_queue),
                Arc::clone(&state.metrics),
                Arc::clone(&setup_shutdown),
            )
            .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e))?;

            eprintln!(
                "three-host: ready mode={} syphon={} size={}x{} scene={}",
                setup_cfg.capture_mode.as_str(),
                setup_cfg.syphon_name,
                setup_cfg.width,
                setup_cfg.height,
                setup_scene_root
                    .as_ref()
                    .map(|p| p.display().to_string())
                    .unwrap_or_else(|| "<embedded-proof>".to_string()),
            );

            // Periodic stats flush so even an external SIGTERM leaves complete JSON on disk.
            if let Some(stats_path) = setup_cfg.stats_out.clone() {
                let m_arc = Arc::clone(&state.metrics);
                let stop = Arc::clone(&setup_shutdown);
                std::thread::spawn(move || {
                    while !stop.load(Ordering::Relaxed) {
                        std::thread::sleep(Duration::from_secs(1));
                        if let Ok(mut m) = m_arc.lock() {
                            let _ = m.write_stats_json(&stats_path);
                        }
                    }
                });
            }

            if let Some(duration_s) = setup_cfg.duration_s {
                let handle = app.handle().clone();
                std::thread::spawn(move || {
                    std::thread::sleep(Duration::from_secs_f64(duration_s));
                    handle.exit(0);
                });
            }

            Ok(())
        })
        .build(context)
    {
        Ok(app) => app,
        Err(err) => {
            eprintln!("three-host: startup failed: {err}");
            std::process::exit(1);
        }
    };

    app.run(move |app_handle, event| {
        if let tauri::RunEvent::Exit = event {
            exit_shutdown.store(true, Ordering::Relaxed);

            // 1. Stop SCK capture, drain captureQueue, wait for in-flight Metal GPU callbacks,
            // clear all ObjC callback pointers, and stop SyphonMetalServer.
            if let Ok(mut guard) = exit_syphon.lock() {
                guard.take();
            }

            // 2. Only after native shutdown finishes and all queues are drained, free Rust context.
            let state = app_handle.state::<AppState>();
            let raw_ptr = {
                let mut p = state.cb_ctx_ptr.lock().unwrap();
                let v = *p;
                *p = 0;
                v
            };
            if raw_ptr != 0 {
                unsafe {
                    drop(Box::from_raw(raw_ptr as *mut HostCallbackContext));
                }
            }

            // 3. Flush final frame log and stats JSON.
            if let Ok(mut m) = exit_metrics.lock() {
                if let Some(ref stats_path) = exit_stats_path {
                    m.flush_log();
                    let _ = m.write_stats_json(stats_path);
                } else {
                    m.flush_log();
                }
            }
        }
    });
}
