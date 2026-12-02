mod check;
mod cli;
mod contract;
mod http_api;
mod metrics;
mod osc;
mod presets;
mod preview;
mod scene;
mod syphon;

use check::{
    run_check_all, CheckHostBridge, CheckReport, PriorRowState, PriorSlotSnapshot,
};
use cli::{parse_args, CaptureMode, CliConfig, SlotSpec, WindowStateMode};
use contract::{find_repo_root, ContractCatalog, ControlSection, EnrichedRow, KitRowMeta};
use http_api::{
    start_slot_http_server, CheckStartRequest, FireTriggerRequest, HoldControlsRequest,
    HttpResponse, HttpServerHandle, PresetDeleteRequest, PresetRecallRequest, PresetSaveRequest,
    SceneSwitchRequest, SetControlsRequest, SimConfigRequest, SlotApiHandler,
};
use metrics::{IpcFrameStages, MetricsCollector};
use osc::{decode_osc_packet, OscDropLogger, OscEvent, OscQueue, PageCommand, SlotEvent};
use presets::{PresetStore, BUILTIN_DEFAULTS};
use preview::{encode_bmp_24, SlotPreview, PREVIEW_H, PREVIEW_W};
use scene::{slot_page_path, slot_page_url, validate_scene_dir, EmptyAssets, MultiSlotAssets, SlotAssetMap};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::{BTreeMap, HashMap, HashSet, VecDeque};
use std::ffi::{c_char, c_void, CStr};
use std::net::UdpSocket;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{mpsc, Arc, Condvar, Mutex, RwLock};
use std::time::{Duration, SystemTime, UNIX_EPOCH};
use syphon::{validate_frame_request, SyphonPublisher, VJWindowInfo};
use tauri::ipc::{InvokeBody, Request};
use tauri::{AppHandle, Manager, State, WebviewUrl, WebviewWindow, WebviewWindowBuilder};

static ATOMIC_TMP_SEQ: AtomicU64 = AtomicU64::new(0);
const MAX_SLOT_ERRORS: usize = 32;

const EMBEDDED_PAGE_HTML: &[u8] = include_bytes!("../../kit/page/index.html");
const EMBEDDED_PAGE_CSS: &[u8] = include_bytes!("../../kit/page/page.css");
const EMBEDDED_PAGE_JS: &[u8] = include_bytes!("../../kit/page/page.js");

#[derive(Debug, Clone, Deserialize, Serialize)]
struct KitRowValue {
    value: f64,
    source: String,
    held: bool,
    remaining_s: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    hits_total: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    last_peak: Option<f64>,
}

#[derive(Debug, Clone, Deserialize, Serialize)]
struct ReplayStatus {
    active: bool,
    #[serde(default)]
    url: Option<String>,
    #[serde(default)]
    from: f64,
    #[serde(default)]
    song_t: f64,
    #[serde(default)]
    end_t: f64,
    #[serde(default)]
    done: bool,
}

#[derive(Debug, Clone, Deserialize)]
struct KitStateReport {
    scene_name: String,
    #[serde(default)]
    rows: Option<Vec<KitRowMeta>>,
    values: HashMap<String, KitRowValue>,
    #[serde(default)]
    replay: Option<ReplayStatus>,
}

#[derive(Debug, Clone, Default)]
struct SlotKitState {
    connected: bool,
    scene_name: String,
    raw_rows: Vec<KitRowMeta>,
    enriched_rows: Vec<EnrichedRow>,
    sections: Vec<ControlSection>,
    values: HashMap<String, KitRowValue>,
    replay: Option<ReplayStatus>,
    last_report_ms: Option<f64>,
}

#[derive(Debug, Clone)]
struct SlotSimState {
    on: bool,
    paused_by_check: bool,
    bpm: f64,
    shock_every: u32,
    started_ms: f64,
    last_shock_beat: Option<u64>,
}

impl Default for SlotSimState {
    fn default() -> Self {
        Self {
            on: false,
            paused_by_check: false,
            bpm: 124.0,
            shock_every: 8,
            started_ms: 0.0,
            last_shock_beat: None,
        }
    }
}

#[derive(Serialize)]
struct PageConfig {
    slot: String,
    generation: u64,
    width: u32,
    height: u32,
    capture_mode: String,
    syphon_name: String,
    osc_port: u16,
    has_page_report: bool,
}

#[derive(Serialize)]
struct PublishFrameReply {
    frame_id: u64,
    ignored: bool,
    queue_wait_ms: f64,
    metal_submit_ms: f64,
    host_handler_ms: f64,
}

#[derive(Clone)]
struct SlotRuntimeConfig {
    scene_dir: Option<PathBuf>,
    capture_mode: CaptureMode,
    page_query: Option<String>,
    page_report: Option<PathBuf>,
    window_state: WindowStateMode,
    backend: Option<String>,
    errors: VecDeque<String>,
}

impl SlotRuntimeConfig {
    fn push_error(&mut self, msg: String) {
        if self.errors.len() >= MAX_SLOT_ERRORS {
            self.errors.pop_front();
        }
        self.errors.push_back(msg);
    }
}

struct SlotState {
    name: String,
    slot_index: i32,
    syphon_name: String,
    page_port: Option<u16>,
    width: u32,
    height: u32,
    generation: AtomicU64,
    runtime: Mutex<SlotRuntimeConfig>,
    syphon: Mutex<Option<Arc<SyphonPublisher>>>,
    syphon_uuid: Mutex<Option<String>>,
    publish_lock: Mutex<()>,
    metrics: Mutex<MetricsCollector>,
    osc_queue: Mutex<OscQueue>,
    kit: Mutex<SlotKitState>,
    preview: SlotPreview,
    sim: Mutex<SlotSimState>,
    check_running: AtomicBool,
    check_abort: Mutex<Arc<AtomicBool>>,
    check_report: Mutex<CheckReport>,
    window_info: Mutex<Option<VJWindowInfo>>,
    cb_ctx_ptr: Mutex<usize>,
}

impl SlotState {
    fn current_generation(&self) -> u64 {
        self.generation.load(Ordering::Acquire)
    }

    fn record_error(&self, msg: String) {
        if let Ok(mut rt) = self.runtime.lock() {
            rt.push_error(msg);
        }
    }

    fn abort_active_check(&self) {
        if let Ok(g) = self.check_abort.lock() {
            g.store(true, Ordering::SeqCst);
        }
    }

    fn reset_control_state_for_generation(&self, new_gen: u64) {
        self.abort_active_check();
        if let Ok(mut r) = self.check_report.lock() {
            *r = CheckReport::default();
        }
        if let Ok(mut s) = self.sim.lock() {
            s.on = false;
            s.paused_by_check = false;
            s.last_shock_beat = None;
        }
        if let Ok(mut q) = self.osc_queue.lock() {
            q.clear();
        }
        if let Ok(mut k) = self.kit.lock() {
            *k = SlotKitState::default();
        }
        self.preview.reset_for_generation(new_gen);
    }
}

struct HostState {
    pid: u32,
    binary_path: String,
    binary_mtime: f64,
    started_unix_s: f64,
    repo_root: Option<PathBuf>,
    contract: ContractCatalog,
    presets: PresetStore,
    config: CliConfig,
    slots: HashMap<String, Arc<SlotState>>,
    slot_order: Vec<String>,
    slot_roots: SlotAssetMap,
    shutdown: Arc<AtomicBool>,
    sim_wake: (Mutex<bool>, Condvar),
    app_handle: Mutex<Option<AppHandle>>,
}

impl HostState {
    fn slot(&self, label: &str) -> Result<Arc<SlotState>, String> {
        self.slots
            .get(label)
            .cloned()
            .ok_or_else(|| format!("unknown slot '{label}'"))
    }

    fn notify_sim(&self) {
        let (lock, cv) = &self.sim_wake;
        if let Ok(mut flag) = lock.lock() {
            *flag = true;
            cv.notify_all();
        }
    }
}

struct SlotCallbackContext {
    slot_name: String,
    slot: Arc<SlotState>,
    app_handle: AppHandle,
    fatal_triggered: AtomicBool,
}

/// Pure generation gate: accepts legacy callers that omit generation (None) and requires exact match when present.
pub fn is_generation_current(current: u64, incoming: Option<u64>) -> bool {
    match incoming {
        None => true,
        Some(g) => g == current,
    }
}

/// Pure multi-slot OSC fan-out: delivers arrival-ordered clones independently to every queue.
pub fn fan_out_osc_events(queues: &[&Mutex<OscQueue>], events: &[OscEvent]) -> Vec<u64> {
    let mut drops = Vec::with_capacity(queues.len());
    for q in queues {
        let dropped = if events.is_empty() {
            0
        } else {
            q.lock()
                .map(|mut guard| guard.push(events.iter().cloned()))
                .unwrap_or(0)
        };
        drops.push(dropped);
    }
    drops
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
    let ctx = unsafe { &*(user_data as *const SlotCallbackContext) };
    if let Ok(mut m) = ctx.slot.metrics.lock() {
        m.record_sck_frame(frame_id, timestamp_ms, publish_ms, non_complete_count);
    }
}

extern "C" fn on_gpu_complete(user_data: *mut c_void, frame_id: u64, gpu_ms: f64) {
    if user_data.is_null() {
        return;
    }
    let ctx = unsafe { &*(user_data as *const SlotCallbackContext) };
    if let Ok(mut m) = ctx.slot.metrics.lock() {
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
    let ctx = unsafe { &*(user_data as *const SlotCallbackContext) };
    ctx.slot
        .record_error(format!("sck({}): {msg}", if fatal { "fatal" } else { "warn" }));
    if fatal {
        eprintln!(
            "three-host: slot '{}' FATAL ScreenCaptureKit error: {msg}",
            ctx.slot_name
        );
        // Only terminate single-slot non-API batch runs; multi-slot daemons stay alive and report the error.
        let is_daemon = ctx.slot.page_port.is_some();
        if !is_daemon && !ctx.fatal_triggered.swap(true, Ordering::SeqCst) {
            let handle = ctx.app_handle.clone();
            std::thread::spawn(move || {
                handle.exit(1);
            });
        }
    } else {
        eprintln!(
            "three-host: slot '{}' ScreenCaptureKit warning: {msg}",
            ctx.slot_name
        );
    }
}

fn unix_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

fn binary_identity() -> (String, f64) {
    match std::env::current_exe() {
        Ok(p) => {
            let mtime = std::fs::metadata(&p)
                .and_then(|m| m.modified())
                .ok()
                .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
                .map(|d| d.as_secs_f64())
                .unwrap_or(0.0);
            (p.display().to_string(), mtime)
        }
        Err(_) => (String::new(), 0.0),
    }
}

fn write_json_atomic<T: Serialize>(path: &Path, value: &T) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        if !parent.as_os_str().is_empty() {
            std::fs::create_dir_all(parent)
                .map_err(|e| format!("create dir {}: {e}", parent.display()))?;
        }
    }
    let json = serde_json::to_string_pretty(value)
        .map_err(|e| format!("serialize json for {}: {e}", path.display()))?;
    let seq = ATOMIC_TMP_SEQ.fetch_add(1, Ordering::Relaxed);
    let file_name = path
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("report.json");
    let tmp = path.with_file_name(format!(".{file_name}.{}.{}.tmp", std::process::id(), seq));
    std::fs::write(&tmp, format!("{json}\n"))
        .map_err(|e| format!("write tmp {}: {e}", tmp.display()))?;
    if let Err(e) = std::fs::rename(&tmp, path) {
        let _ = std::fs::remove_file(&tmp);
        return Err(format!("rename {} -> {}: {e}", tmp.display(), path.display()));
    }
    Ok(())
}

#[tauri::command]
fn get_config(window: WebviewWindow, state: State<'_, Arc<HostState>>) -> Result<PageConfig, String> {
    let slot = state.slot(window.label())?;
    let rt = slot.runtime.lock().map_err(|_| "runtime mutex poisoned")?;
    Ok(PageConfig {
        slot: slot.name.clone(),
        generation: slot.current_generation(),
        width: slot.width,
        height: slot.height,
        capture_mode: rt.capture_mode.as_str().to_string(),
        syphon_name: slot.syphon_name.clone(),
        osc_port: state.config.osc_port,
        has_page_report: rt.page_report.is_some(),
    })
}

#[tauri::command]
fn report_slot_info(
    window: WebviewWindow,
    backend: String,
    generation: Option<u64>,
    state: State<'_, Arc<HostState>>,
) -> Result<bool, String> {
    let slot = state.slot(window.label())?;
    if !is_generation_current(slot.current_generation(), generation) {
        return Ok(false);
    }
    let mut rt = slot.runtime.lock().map_err(|_| "runtime mutex poisoned")?;
    rt.backend = Some(backend);
    Ok(true)
}

#[tauri::command(async)]
fn write_page_report(
    window: WebviewWindow,
    report: serde_json::Value,
    generation: Option<u64>,
    state: State<'_, Arc<HostState>>,
) -> Result<bool, String> {
    let slot = state.slot(window.label())?;
    let gen_from_body = report.get("generation").and_then(|v| v.as_u64());
    let incoming_gen = generation.or(gen_from_body);
    if !is_generation_current(slot.current_generation(), incoming_gen) {
        return Ok(false);
    }
    let report_path = {
        let mut rt = slot.runtime.lock().map_err(|_| "runtime mutex poisoned")?;
        if let Some(is_gpu) = report
            .get("backend")
            .and_then(|b| b.get("isWebGPUBackend"))
            .and_then(|v| v.as_bool())
        {
            rt.backend = Some(if is_gpu { "webgpu" } else { "webgl2" }.to_string());
        }
        rt.page_report.clone()
    };
    let Some(path) = report_path else {
        return Ok(false);
    };
    // Re-check generation right before atomic write in case a switch raced the lock.
    if !is_generation_current(slot.current_generation(), incoming_gen) {
        return Ok(false);
    }
    write_json_atomic(&path, &report)?;
    Ok(true)
}

#[tauri::command]
fn report_kit_state(
    window: WebviewWindow,
    report: KitStateReport,
    generation: Option<u64>,
    state: State<'_, Arc<HostState>>,
) -> Result<bool, String> {
    let slot = state.slot(window.label())?;
    if !is_generation_current(slot.current_generation(), generation) {
        return Ok(false);
    }
    let now_ms = syphon::monotonic_ms();
    let enriched_opt = report
        .rows
        .as_ref()
        .map(|bare| state.contract.enrich(&report.scene_name, bare));

    let mut kit = slot.kit.lock().map_err(|_| "kit mutex poisoned")?;
    if !is_generation_current(slot.current_generation(), generation) {
        return Ok(false);
    }
    kit.connected = true;
    kit.scene_name = report.scene_name;
    if let (Some(raw_rows), Some((enriched, sections))) = (report.rows, enriched_opt) {
        kit.raw_rows = raw_rows;
        kit.enriched_rows = enriched;
        kit.sections = sections;
    }
    kit.values = report.values;
    kit.replay = report.replay;
    kit.last_report_ms = Some(now_ms);
    Ok(true)
}

#[tauri::command]
fn osc_take(
    window: WebviewWindow,
    generation: Option<u64>,
    state: State<'_, Arc<HostState>>,
) -> Result<Vec<SlotEvent>, String> {
    let slot = state.slot(window.label())?;
    if !is_generation_current(slot.current_generation(), generation) {
        return Ok(Vec::new());
    }
    let events = {
        let mut queue = slot.osc_queue.lock().map_err(|_| "osc queue poisoned")?;
        queue.take()
    };
    if let Ok(mut m) = slot.metrics.lock() {
        m.record_osc_take();
    }
    Ok(events)
}

#[tauri::command]
fn report_raf(
    window: WebviewWindow,
    rendered: u64,
    generation: Option<u64>,
    state: State<'_, Arc<HostState>>,
) -> Result<(), String> {
    let slot = state.slot(window.label())?;
    if !is_generation_current(slot.current_generation(), generation) {
        return Ok(());
    }
    if let Ok(mut m) = slot.metrics.lock() {
        m.record_raf(rendered);
    }
    Ok(())
}

fn header_str<'a>(req: &'a Request<'a>, key: &str) -> Option<&'a str> {
    req.headers().get(key).and_then(|v| v.to_str().ok())
}

fn parse_header_opt_f64(req: &Request<'_>, key: &str) -> Option<f64> {
    header_str(req, key).and_then(|s| s.parse::<f64>().ok())
}

fn parse_header_f64(req: &Request<'_>, key: &str, default: f64) -> f64 {
    parse_header_opt_f64(req, key).unwrap_or(default)
}

fn parse_header_u64(req: &Request<'_>, key: &str, default: u64) -> u64 {
    header_str(req, key)
        .and_then(|s| s.parse::<u64>().ok())
        .unwrap_or(default)
}

fn parse_header_opt_u64(req: &Request<'_>, key: &str) -> Option<u64> {
    header_str(req, key).and_then(|s| s.parse::<u64>().ok())
}

#[tauri::command(async)]
fn publish_frame(
    window: WebviewWindow,
    request: Request<'_>,
    state: State<'_, Arc<HostState>>,
) -> Result<PublishFrameReply, String> {
    let t_enter = syphon::monotonic_ms();
    let slot = state.slot(window.label())?;

    let incoming_gen = parse_header_opt_u64(&request, "x-generation");
    if !is_generation_current(slot.current_generation(), incoming_gen) {
        return Ok(PublishFrameReply {
            frame_id: 0,
            ignored: true,
            queue_wait_ms: 0.0,
            metal_submit_ms: 0.0,
            host_handler_ms: (syphon::monotonic_ms() - t_enter).max(0.0),
        });
    }

    let InvokeBody::Raw(bytes) = request.body() else {
        return Err("expected raw binary frame body".to_string());
    };
    let spec = validate_frame_request(
        header_str(&request, "x-pixel-format"),
        header_str(&request, "x-orientation"),
        header_str(&request, "x-width"),
        header_str(&request, "x-height"),
        header_str(&request, "x-bytes-per-row"),
        slot.width,
        slot.height,
        bytes.len(),
    )?;

    if header_str(&request, "x-pixel-format").is_none() {
        if let Ok(mut rt) = slot.runtime.lock() {
            if rt.backend.is_none() {
                rt.backend = Some("webgl2".to_string());
            }
        }
    } else if let Some(b) = header_str(&request, "x-backend") {
        if let Ok(mut rt) = slot.runtime.lock() {
            if rt.backend.as_deref() != Some(b) {
                rt.backend = Some(b.to_string());
            }
        }
    }

    let read_ms = parse_header_f64(&request, "x-read-ms", 0.0);
    let encode_ms = parse_header_opt_f64(&request, "x-encode-ms");
    let map_ms = parse_header_opt_f64(&request, "x-map-ms");
    let prev_total_ms = parse_header_f64(&request, "x-prev-total-ms", -1.0);
    let prev_ipc_roundtrip_ms = parse_header_opt_f64(&request, "x-prev-ipc-ms");
    let prev_ipc_overhead_ms = parse_header_opt_f64(&request, "x-prev-overhead-ms");
    let rendered = parse_header_u64(&request, "x-rendered", 0);
    let dropped_ipc = parse_header_u64(&request, "x-dropped", 0);
    let dropped_readback = parse_header_u64(&request, "x-dropped-readback", 0);

    // Serialize frame publication per-slot off the AppKit main thread while keeping strict FIFO order.
    let _publish_guard = slot
        .publish_lock
        .lock()
        .map_err(|_| "publish mutex poisoned".to_string())?;
    let t_after_lock = syphon::monotonic_ms();
    let queue_wait_ms = (t_after_lock - t_enter).max(0.0);

    // Re-check generation after acquiring publish lock so stale frames never touch Syphon or metrics.
    if !is_generation_current(slot.current_generation(), incoming_gen) {
        return Ok(PublishFrameReply {
            frame_id: 0,
            ignored: true,
            queue_wait_ms,
            metal_submit_ms: 0.0,
            host_handler_ms: (syphon::monotonic_ms() - t_enter).max(0.0),
        });
    }

    let publisher = {
        let guard = slot
            .syphon
            .lock()
            .map_err(|_| "syphon mutex poisoned".to_string())?;
        guard
            .as_ref()
            .cloned()
            .ok_or_else(|| "syphon server not running".to_string())?
    };

    let (frame_id, metal_submit_ms) = publisher.publish_frame(bytes, &spec)?;
    drop(_publish_guard);

    let t_done = syphon::monotonic_ms();
    let cur_gen = slot.current_generation();
    if is_generation_current(cur_gen, incoming_gen) {
        // Non-blocking, lease-gated preview copy: one relaxed atomic load when idle.
        slot.preview
            .maybe_capture_nonblocking(bytes, &spec, cur_gen, t_done);
    }

    let host_handler_ms = (syphon::monotonic_ms() - t_enter).max(0.0);

    if is_generation_current(slot.current_generation(), incoming_gen) {
        if let Ok(mut m) = slot.metrics.lock() {
            m.record_ipc_frame_stages(
                frame_id,
                t_done,
                IpcFrameStages {
                    read_ms,
                    encode_ms,
                    map_ms,
                    queue_wait_ms,
                    metal_ms: metal_submit_ms,
                    host_handler_ms,
                    prev_total_ms,
                    prev_ipc_roundtrip_ms,
                    prev_ipc_overhead_ms,
                    rendered,
                    dropped_ipc,
                    dropped_readback,
                },
            );
        }
    }

    Ok(PublishFrameReply {
        frame_id,
        ignored: false,
        queue_wait_ms,
        metal_submit_ms,
        host_handler_ms,
    })
}

fn start_osc_thread(
    port: u16,
    slots: Vec<Arc<SlotState>>,
    shutdown: Arc<AtomicBool>,
) -> Result<(), String> {
    let bind_addr = format!("127.0.0.1:{port}");
    let socket =
        UdpSocket::bind(&bind_addr).map_err(|e| format!("failed to bind UDP {bind_addr}: {e}"))?;
    socket
        .set_read_timeout(Some(Duration::from_millis(200)))
        .map_err(|e| format!("set_read_timeout: {e}"))?;

    eprintln!(
        "three-host: OSC listening on udp://{bind_addr} (fan-out to {} slot(s))",
        slots.len()
    );

    std::thread::Builder::new()
        .name("osc-udp-rx".to_string())
        .spawn(move || {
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
                        let queue_refs: Vec<&Mutex<OscQueue>> =
                            slots.iter().map(|s| &s.osc_queue).collect();
                        let queue_drops = fan_out_osc_events(&queue_refs, &decoded.events);
                        for (slot, q_dropped) in slots.iter().zip(queue_drops.into_iter()) {
                            if let Ok(mut m) = slot.metrics.lock() {
                                m.record_osc(msg_count, decode_dropped, q_dropped);
                            }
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
        })
        .map_err(|e| format!("spawn OSC thread: {e}"))?;

    Ok(())
}

fn parse_requested_scene_dir(val: &Value) -> Result<Option<PathBuf>, String> {
    match val {
        Value::Null => Ok(None),
        Value::String(s) => {
            let trimmed = s.trim();
            if trimmed.is_empty() {
                return Err("dir must not be empty (use \"embedded\" for embedded proof)".to_string());
            }
            if trimmed == "embedded" {
                return Ok(None);
            }
            validate_scene_dir(Path::new(trimmed)).map(Some)
        }
        _ => Err("dir must be a directory path string or \"embedded\"".to_string()),
    }
}

fn window_state_json(mode: WindowStateMode, info: Option<&VJWindowInfo>, diag: Option<&syphon::SckDiag>) -> Value {
    let Some(w) = info else {
        return json!({ "mode": mode.as_str() });
    };
    let live_visible = diag.map(|d| d.window_visible).unwrap_or(w.window_visible);
    let live_active_space = diag
        .map(|d| d.window_on_active_space)
        .unwrap_or(w.window_on_active_space);
    let live_miniaturized = diag
        .map(|d| d.window_miniaturized)
        .unwrap_or(w.window_miniaturized);
    let live_asleep = diag.map(|d| d.display_asleep).unwrap_or(w.display_asleep);
    let live_locked = diag.map(|d| d.screen_locked).unwrap_or(w.screen_locked);
    json!({
        "mode": mode.as_str(),
        "window_id": w.window_id,
        "display_id": w.display_id,
        "display_name": w.display_name_str(),
        "display_px_w": w.display_px_w,
        "display_px_h": w.display_px_h,
        "display_hz": w.display_hz,
        "scale": w.scale,
        "logical_w": w.logical_w,
        "logical_h": w.logical_h,
        "backing_w": w.backing_w,
        "backing_h": w.backing_h,
        "exact_backing": w.exact_backing,
        "frame_x": w.frame_x,
        "frame_y": w.frame_y,
        "frame_w": w.frame_w,
        "frame_h": w.frame_h,
        "occlusion_visible": live_visible,
        "occluded": !live_visible,
        "on_active_space": live_active_space,
        "miniaturized": live_miniaturized,
        "offscreen": w.window_offscreen,
        "is_visible": w.window_is_visible_flag,
        "display_asleep": live_asleep,
        "screen_locked": live_locked,
    })
}

fn apply_slot_navigation_on_main(
    app: &AppHandle,
    slot: &Arc<SlotState>,
    new_gen: u64,
    new_mode: CaptureMode,
    mode_changed: bool,
    new_window_state: WindowStateMode,
    window_state_changed: bool,
    new_query: Option<String>,
) -> Result<VJWindowInfo, String> {
    let label = slot.name.clone();
    let width = slot.width;
    let height = slot.height;
    let slot_index = slot.slot_index;
    let nav_url_str = slot_page_url(&label, new_gen, new_query.as_deref());
    let nav_url = tauri::Url::parse(&nav_url_str)
        .map_err(|e| format!("invalid slot URL '{nav_url_str}': {e}"))?;

    let app_c = app.clone();
    let slot_c = Arc::clone(slot);
    let (tx, rx) = mpsc::channel::<Result<VJWindowInfo, String>>();

    app.run_on_main_thread(move || {
        let res = (|| -> Result<VJWindowInfo, String> {
            let webview = app_c
                .get_webview_window(&label)
                .ok_or_else(|| format!("webview window '{label}' not found"))?;
            let ns_win = webview
                .ns_window()
                .map_err(|e| format!("ns_window failed for '{label}': {e}"))?;

            // Best-effort GPU buffer cleanup in the outgoing page before navigation.
            let _ = webview.eval("window.__kitCaptureDispose?.();");

            let publisher = slot_c
                .syphon
                .lock()
                .ok()
                .and_then(|g| g.as_ref().cloned());

            if mode_changed && new_mode == CaptureMode::Ipc {
                if let Some(ref pub_arc) = publisher {
                    pub_arc.stop_sck();
                }
            }

            let win_info = if mode_changed || window_state_changed {
                let require_exact = new_mode == CaptureMode::Sck;
                let info = syphon::apply_window_state(
                    ns_win,
                    width,
                    height,
                    require_exact,
                    new_window_state.as_i32(),
                    slot_index,
                );
                if require_exact && !info.exact_backing && new_window_state != WindowStateMode::Hidden && new_window_state != WindowStateMode::Minimized {
                    return Err(format!(
                        "window backing store {}x{} does not match requested {}x{} for SCK",
                        info.backing_w, info.backing_h, width, height
                    ));
                }
                if let Some(ref pub_arc) = publisher {
                    pub_arc.set_window(ns_win, info.display_id);
                }
                if let Ok(mut wi) = slot_c.window_info.lock() {
                    *wi = Some(info.clone());
                }
                info
            } else {
                let info = syphon::query_window_info(ns_win, width, height);
                if let Ok(mut wi) = slot_c.window_info.lock() {
                    *wi = Some(info.clone());
                }
                info
            };

            if mode_changed && new_mode == CaptureMode::Sck {
                let cb_ptr = slot_c.cb_ctx_ptr.lock().map(|g| *g).unwrap_or(0);
                if let Some(ref pub_arc) = publisher {
                    pub_arc.start_sck(
                        win_info.window_id,
                        width,
                        height,
                        on_sck_frame,
                        on_sck_error,
                        cb_ptr as *mut c_void,
                    )?;
                }
            }

            webview
                .navigate(nav_url)
                .map_err(|e| format!("navigate '{label}' failed: {e}"))?;

            Ok(win_info)
        })();
        let _ = tx.send(res);
    })
    .map_err(|e| format!("dispatch main-thread switch: {e}"))?;

    rx.recv_timeout(Duration::from_secs(10))
        .map_err(|_| "timed out waiting for main-thread scene switch".to_string())?
}

fn start_sim_thread(host: Arc<HostState>) -> Result<(), String> {
    std::thread::Builder::new()
        .name("beat-sim".to_string())
        .spawn(move || {
            let (lock, cv) = &host.sim_wake;
            while !host.shutdown.load(Ordering::Relaxed) {
                let mut any_active = false;
                let now_ms = syphon::monotonic_ms();
                for name in &host.slot_order {
                    let Some(slot) = host.slots.get(name) else {
                        continue;
                    };
                    let step_cfg = {
                        let Ok(mut s) = slot.sim.lock() else {
                            continue;
                        };
                        if !s.on || s.paused_by_check {
                            continue;
                        }
                        any_active = true;
                        let elapsed_s = ((now_ms - s.started_ms) / 1000.0).max(0.0);
                        let beats = elapsed_s * s.bpm / 60.0;
                        let beat_idx = beats.floor() as u64;
                        let phase = beats.fract();
                        let beat_val = (-6.0 * phase).exp();
                        let bass_val = (-4.0 * phase).exp() * 0.9;
                        let level_val = (0.55 + 0.25 * (beats * std::f64::consts::PI / 16.0).sin())
                            .clamp(0.0, 1.0);
                        let fire_shock = if s.shock_every > 0
                            && beat_idx % (s.shock_every as u64) == 0
                            && s.last_shock_beat != Some(beat_idx)
                        {
                            s.last_shock_beat = Some(beat_idx);
                            true
                        } else {
                            false
                        };
                        (beat_val, bass_val, level_val, fire_shock)
                    };

                    let avail: HashSet<String> = slot
                        .kit
                        .lock()
                        .ok()
                        .filter(|k| k.connected)
                        .map(|k| k.enriched_rows.iter().map(|r| r.address.clone()).collect())
                        .unwrap_or_default();
                    if avail.is_empty() {
                        continue;
                    }
                    let (beat_val, bass_val, level_val, fire_shock) = step_cfg;
                    if let Ok(mut q) = slot.osc_queue.lock() {
                        for (addr, val) in [
                            ("/vj/beat", beat_val),
                            ("/vj/bass", bass_val),
                            ("/vj/level", level_val),
                        ] {
                            if avail.contains(addr) {
                                q.push_page(PageCommand::Set {
                                    addr: addr.to_string(),
                                    value: val,
                                    hold: None,
                                    rx_ms: now_ms,
                                });
                            }
                        }
                        if fire_shock && avail.contains("/vj/shock") {
                            q.push_page(PageCommand::Fire {
                                addr: "/vj/shock".to_string(),
                                strength: 1.0,
                                rx_ms: now_ms,
                            });
                        }
                    }
                }

                if any_active {
                    let guard = lock.lock().unwrap_or_else(|e| e.into_inner());
                    let _ = cv.wait_timeout(guard, Duration::from_millis(20));
                } else {
                    let mut guard = lock.lock().unwrap_or_else(|e| e.into_inner());
                    while !*guard && !host.shutdown.load(Ordering::Relaxed) {
                        guard = cv.wait(guard).unwrap_or_else(|e| e.into_inner());
                    }
                    *guard = false;
                }
            }
        })
        .map_err(|e| format!("spawn beat-sim thread: {e}"))?;
    Ok(())
}

struct SlotCheckBridge {
    host: Arc<HostState>,
    slot: Arc<SlotState>,
}

impl CheckHostBridge for SlotCheckBridge {
    fn current_generation(&self) -> u64 {
        self.slot.current_generation()
    }

    fn monotonic_ms(&self) -> f64 {
        syphon::monotonic_ms()
    }

    fn unix_secs(&self) -> f64 {
        unix_secs()
    }

    fn renew_preview_lease(&self, now_ms: f64) {
        self.slot.preview.renew_lease(now_ms);
    }

    fn set_preview_interval_ms(&self, interval_ms: u64) {
        self.slot.preview.set_min_interval_ms(interval_ms);
    }

    fn grab_preview(&self, expected_gen: u64) -> Option<(u64, Vec<u8>)> {
        self.slot
            .preview
            .snapshot(expected_gen)
            .map(|s| (s.seq, s.rgb))
    }

    fn push_page_cmd(&self, cmd: PageCommand) {
        if let Ok(mut q) = self.slot.osc_queue.lock() {
            q.push_page(cmd);
        }
    }

    fn read_row_value(&self, addr: &str) -> Option<(f64, String, bool, Option<f64>, Option<u64>)> {
        let kit = self.slot.kit.lock().ok()?;
        let rv = kit.values.get(addr)?;
        Some((
            rv.value,
            rv.source.clone(),
            rv.held,
            rv.remaining_s,
            rv.hits_total,
        ))
    }

    fn set_sim_paused(&self, paused: bool, restore_cfg: Option<(bool, f64, u32)>) {
        if let Ok(mut s) = self.slot.sim.lock() {
            s.paused_by_check = paused;
            if let Some((on, bpm, shock_every)) = restore_cfg {
                s.on = on;
                s.bpm = bpm;
                s.shock_every = shock_every;
                if on {
                    s.started_ms = syphon::monotonic_ms();
                    s.last_shock_beat = None;
                }
            }
        }
        self.host.notify_sim();
    }

    fn update_report(&self, report: CheckReport) {
        if let Ok(mut r) = self.slot.check_report.lock() {
            *r = report;
        }
    }

    fn mark_finished(&self) {
        self.slot.check_running.store(false, Ordering::SeqCst);
    }
}

fn load_page_asset(repo_root: Option<&Path>, path: &str) -> HttpResponse {
    let (file_name, content_type, fallback): (&str, &'static str, &[u8]) = match path {
        "/" | "/index.html" => ("index.html", "text/html; charset=utf-8", EMBEDDED_PAGE_HTML),
        "/page.css" => ("page.css", "text/css; charset=utf-8", EMBEDDED_PAGE_CSS),
        "/page.js" => (
            "page.js",
            "application/javascript; charset=utf-8",
            EMBEDDED_PAGE_JS,
        ),
        _ => return HttpResponse::error(404, format!("unknown page asset '{path}'")),
    };
    if let Some(root) = repo_root {
        let disk = root.join("three/kit/page").join(file_name);
        if let Ok(bytes) = std::fs::read(&disk) {
            return HttpResponse::bytes(200, content_type, bytes);
        }
    }
    HttpResponse::bytes(200, content_type, fallback.to_vec())
}

struct DaemonApiHandler {
    host: Arc<HostState>,
}

impl SlotApiHandler for DaemonApiHandler {
    fn get_page_asset(&self, path: &str) -> HttpResponse {
        load_page_asset(self.host.repo_root.as_deref(), path)
    }

    fn get_state(&self, slot_name: &str) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };

        let mut slot_map = serde_json::Map::new();
        for name in &self.host.slot_order {
            if let Some(s) = self.host.slots.get(name) {
                slot_map.insert(
                    name.clone(),
                    json!({
                        "syphon_name": s.syphon_name,
                        "page_port": s.page_port,
                        "generation": s.current_generation(),
                    }),
                );
            }
        }

        let rt = match slot.runtime.lock() {
            Ok(g) => g.clone(),
            Err(_) => return HttpResponse::error(500, "runtime mutex poisoned"),
        };

        let syphon_uuid = slot.syphon_uuid.lock().ok().and_then(|g| g.clone());
        let live_diag = slot
            .syphon
            .lock()
            .ok()
            .and_then(|g| g.as_ref().map(|p| p.sck_diag()));

        let now_ms = syphon::monotonic_ms();
        let cur_gen = slot.current_generation();
        let (cached_opt, raw_opt) = match slot.metrics.lock() {
            Ok(mut m) => {
                if rt.capture_mode == CaptureMode::Sck {
                    if let Some(d) = live_diag {
                        m.set_sck_diag(d);
                    }
                }
                match m.try_cached_snapshot(now_ms) {
                    Some(snap) => (Some(snap), None),
                    None => (None, Some(m.copy_raw_snapshot())),
                }
            }
            Err(_) => return HttpResponse::error(500, "metrics mutex poisoned"),
        };
        let stats = match (cached_opt, raw_opt) {
            (Some(snap), _) => snap,
            (None, Some(raw)) => {
                let snap = raw.into_snapshot();
                if let Ok(mut m) = slot.metrics.lock() {
                    m.store_cached_dists(now_ms, &snap);
                }
                snap
            }
            _ => return HttpResponse::error(500, "unreachable metrics state"),
        };

        let win_info = slot.window_info.lock().ok().and_then(|g| g.clone());
        let win_json = window_state_json(rt.window_state, win_info.as_ref(), live_diag.as_ref());

        let scene_dir_str = rt
            .scene_dir
            .as_ref()
            .map(|p| p.display().to_string())
            .unwrap_or_else(|| "embedded".to_string());

        let kit_json = match slot.kit.lock() {
            Ok(k) => {
                let age_ms = k
                    .last_report_ms
                    .map(|t| ((now_ms - t).max(0.0) * 10.0).round() / 10.0);
                json!({
                    "connected": k.connected,
                    "scene_name": if k.connected { Value::String(k.scene_name.clone()) } else { Value::Null },
                    "last_report_age_ms": age_ms,
                    "controls": k.enriched_rows,
                    "sections": k.sections,
                    "values": k.values,
                    "replay": k.replay,
                })
            }
            Err(_) => json!({ "connected": false, "controls": [], "sections": [], "values": {} }),
        };

        let sim_json = match slot.sim.lock() {
            Ok(s) => json!({
                "on": s.on,
                "bpm": s.bpm,
                "shock_every": s.shock_every,
            }),
            Err(_) => json!({ "on": false, "bpm": 124.0, "shock_every": 8 }),
        };

        let preview_available = rt.capture_mode == CaptureMode::Ipc;
        let preview_json = json!({
            "available": preview_available,
            "width": PREVIEW_W,
            "height": PREVIEW_H,
            "reason": if preview_available { Value::Null } else { Value::String("sck_mode".to_string()) },
            "frame_seq": slot.preview.current_seq(cur_gen),
            "delivered_fps": slot.preview.delivered_fps(now_ms),
        });

        let check_summary = slot
            .check_report
            .lock()
            .ok()
            .map(|r| r.summary())
            .unwrap_or_else(|| CheckReport::default().summary());

        HttpResponse::json(
            200,
            &json!({
                "host": {
                    "pid": self.host.pid,
                    "binary_path": self.host.binary_path,
                    "binary_mtime": self.host.binary_mtime,
                    "started_unix_s": self.host.started_unix_s,
                    "osc_port": self.host.config.osc_port,
                    "width": self.host.config.width,
                    "height": self.host.config.height,
                    "slots": Value::Object(slot_map),
                },
                "slot": slot.name,
                "scene_dir": scene_dir_str,
                "generation": cur_gen,
                "capture_mode": rt.capture_mode.as_str(),
                "page_query": rt.page_query,
                "page_report": rt.page_report.as_ref().map(|p| p.display().to_string()),
                "syphon_name": slot.syphon_name,
                "syphon_uuid": syphon_uuid,
                "frames": stats.frames_published,
                "total_frames_published": stats.total_frames_published,
                "fps": stats.rolling_fps,
                "raf_frames_rendered": stats.raf_frames_rendered,
                "backend": rt.backend,
                "window_state": win_json,
                "capture": {
                    "frames_dropped_ipc": stats.frames_dropped_ipc,
                    "frames_dropped_readback": stats.frames_dropped_readback,
                    "sck_non_complete": stats.sck_non_complete,
                    "sck_diag": stats.sck_diag,
                    "frame_interval_ms": stats.frame_interval_ms,
                    "publish_cost_ms": stats.publish_cost_ms,
                    "gpu_cost_ms": stats.gpu_cost_ms,
                    "ipc_read_ms": stats.ipc_read_ms,
                    "ipc_metal_ms": stats.ipc_metal_ms,
                    "ipc_encode_ms": stats.ipc_encode_ms,
                    "ipc_map_ms": stats.ipc_map_ms,
                    "ipc_queue_wait_ms": stats.ipc_queue_wait_ms,
                    "ipc_handler_ms": stats.ipc_handler_ms,
                    "ipc_roundtrip_ms": stats.ipc_roundtrip_ms,
                    "ipc_overhead_ms": stats.ipc_overhead_ms,
                },
                "osc": {
                    "packets": stats.osc_packets,
                    "messages": stats.osc_messages,
                    "messages_dropped": stats.osc_messages_dropped,
                    "queue_dropped": stats.osc_queue_dropped,
                    "take_calls": stats.osc_take_calls,
                },
                "kit": kit_json,
                "sim": sim_json,
                "preview": preview_json,
                "check": check_summary,
                "errors": rt.errors.iter().cloned().collect::<Vec<String>>(),
            }),
        )
    }

    fn get_frame_bmp(&self, slot_name: &str) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let is_sck = slot
            .runtime
            .lock()
            .map(|rt| rt.capture_mode == CaptureMode::Sck)
            .unwrap_or(false);
        if is_sck {
            return HttpResponse::json(
                503,
                &json!({
                    "error": "preview unavailable in sck capture mode",
                    "available": false,
                    "reason": "sck_mode",
                }),
            );
        }
        let now_ms = syphon::monotonic_ms();
        slot.preview.renew_lease(now_ms);
        let cur_gen = slot.current_generation();
        let Some(snap) = slot.preview.snapshot(cur_gen) else {
            return HttpResponse::bytes(204, "image/bmp", Vec::new());
        };
        let bmp = encode_bmp_24(snap.width, snap.height, &snap.rgb);
        slot.preview.record_http_delivery(now_ms);
        HttpResponse::bytes(200, "image/bmp", bmp)
            .with_header("X-Frame-Seq", snap.seq.to_string())
            .with_header("X-Generation", snap.generation.to_string())
    }

    fn get_presets(&self, slot_name: &str) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let scene_name = slot
            .kit
            .lock()
            .ok()
            .filter(|k| k.connected)
            .map(|k| k.scene_name.clone())
            .unwrap_or_default();
        let presets = if scene_name.is_empty() {
            BTreeMap::new()
        } else {
            self.host.presets.list(&scene_name)
        };
        HttpResponse::json(
            200,
            &json!({
                "scene": if scene_name.is_empty() { Value::Null } else { Value::String(scene_name) },
                "builtin": [BUILTIN_DEFAULTS],
                "presets": presets,
            }),
        )
    }

    fn get_check(&self, slot_name: &str) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let rep = slot
            .check_report
            .lock()
            .map(|g| g.clone())
            .unwrap_or_default();
        HttpResponse::json(200, &serde_json::to_value(&rep).unwrap_or_else(|_| json!({})))
    }

    fn set_controls(&self, slot_name: &str, req: SetControlsRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        if req.values.is_empty() {
            return HttpResponse::error(400, "values must not be empty");
        }
        let known: HashMap<String, EnrichedRow> = {
            let Ok(kit) = slot.kit.lock() else {
                return HttpResponse::error(500, "kit mutex poisoned");
            };
            if !kit.connected {
                return HttpResponse::error(400, "slot has no active kit controls");
            }
            kit.enriched_rows
                .iter()
                .map(|r| (r.address.clone(), r.clone()))
                .collect()
        };

        for (addr, &val) in &req.values {
            let Some(row) = known.get(addr) else {
                return HttpResponse::error(400, format!("unknown control address '{addr}'"));
            };
            if !val.is_finite() {
                return HttpResponse::error(400, format!("non-finite value for '{addr}'"));
            }
            if row.kind == "trigger" {
                return HttpResponse::error(
                    400,
                    format!("'{addr}' is a trigger; use POST /api/fire"),
                );
            }
        }

        let now_ms = syphon::monotonic_ms();
        let gen = slot.current_generation();
        if let Ok(mut q) = slot.osc_queue.lock() {
            for (addr, val) in req.values {
                q.push_page(PageCommand::Set {
                    addr,
                    value: val,
                    hold: req.hold,
                    rx_ms: now_ms,
                });
            }
        }
        HttpResponse::json(200, &json!({ "ok": true, "generation": gen }))
    }

    fn hold_controls(&self, slot_name: &str, req: HoldControlsRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let known: HashMap<String, EnrichedRow> = {
            let Ok(kit) = slot.kit.lock() else {
                return HttpResponse::error(500, "kit mutex poisoned");
            };
            if !kit.connected {
                return HttpResponse::error(400, "slot has no active kit controls");
            }
            kit.enriched_rows
                .iter()
                .map(|r| (r.address.clone(), r.clone()))
                .collect()
        };

        if let Some(ref addrs) = req.addresses {
            for addr in addrs {
                let Some(row) = known.get(addr) else {
                    return HttpResponse::error(400, format!("unknown control address '{addr}'"));
                };
                if row.kind == "trigger" {
                    return HttpResponse::error(
                        400,
                        format!("trigger '{addr}' cannot be held"),
                    );
                }
            }
        }

        let now_ms = syphon::monotonic_ms();
        let gen = slot.current_generation();
        if let Ok(mut q) = slot.osc_queue.lock() {
            match req.addresses {
                Some(addrs) => {
                    for addr in addrs {
                        q.push_page(PageCommand::Hold {
                            addr: Some(addr),
                            on: req.on,
                            rx_ms: now_ms,
                        });
                    }
                }
                None => {
                    q.push_page(PageCommand::Hold {
                        addr: None,
                        on: req.on,
                        rx_ms: now_ms,
                    });
                }
            }
        }
        HttpResponse::json(200, &json!({ "ok": true, "generation": gen }))
    }

    fn fire_trigger(&self, slot_name: &str, req: FireTriggerRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let strength = req.strength.unwrap_or(1.0);
        if !strength.is_finite() || strength < 0.0 {
            return HttpResponse::error(400, "strength must be a finite non-negative number");
        }
        let row_opt = {
            let Ok(kit) = slot.kit.lock() else {
                return HttpResponse::error(500, "kit mutex poisoned");
            };
            if !kit.connected {
                return HttpResponse::error(400, "slot has no active kit controls");
            }
            kit.enriched_rows
                .iter()
                .find(|r| r.address == req.address)
                .cloned()
        };
        let Some(row) = row_opt else {
            return HttpResponse::error(400, format!("unknown control address '{}'", req.address));
        };
        if row.kind != "trigger" {
            return HttpResponse::error(400, format!("'{}' is not a trigger control", req.address));
        }

        let now_ms = syphon::monotonic_ms();
        let gen = slot.current_generation();
        if let Ok(mut q) = slot.osc_queue.lock() {
            q.push_page(PageCommand::Fire {
                addr: req.address,
                strength,
                rx_ms: now_ms,
            });
        }
        HttpResponse::json(200, &json!({ "ok": true, "generation": gen }))
    }

    fn reset_defaults(&self, slot_name: &str) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let now_ms = syphon::monotonic_ms();
        let gen = slot.current_generation();
        if let Ok(mut q) = slot.osc_queue.lock() {
            q.push_page(PageCommand::Defaults { rx_ms: now_ms });
        }
        HttpResponse::json(200, &json!({ "ok": true, "generation": gen }))
    }

    fn set_sim(&self, slot_name: &str, req: SimConfigRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        if let Some(bpm) = req.bpm {
            if !bpm.is_finite() || !(20.0..=300.0).contains(&bpm) {
                return HttpResponse::error(400, "bpm must be between 20 and 300");
            }
        }
        if let Some(ev) = req.shock_every {
            if ev > 64 {
                return HttpResponse::error(400, "shock_every must be between 0 and 64");
            }
        }

        let now_ms = syphon::monotonic_ms();
        let (was_on, sim_out) = {
            let Ok(mut s) = slot.sim.lock() else {
                return HttpResponse::error(500, "sim mutex poisoned");
            };
            let prev = s.on;
            if let Some(bpm) = req.bpm {
                s.bpm = bpm;
            }
            if let Some(ev) = req.shock_every {
                s.shock_every = ev;
            }
            if req.on && !s.on {
                s.started_ms = now_ms;
                s.last_shock_beat = None;
            }
            s.on = req.on;
            (
                prev,
                json!({ "on": s.on, "bpm": s.bpm, "shock_every": s.shock_every }),
            )
        };

        // Releasing simulator cleanly clears Takeover on beat/bass/level if not explicitly held.
        if was_on && !req.on {
            let to_release: Vec<String> = slot
                .kit
                .lock()
                .ok()
                .map(|k| {
                    ["/vj/beat", "/vj/bass", "/vj/level"]
                        .iter()
                        .filter(|&&a| {
                            k.enriched_rows.iter().any(|r| r.address == a)
                                && !k.values.get(a).map(|v| v.held).unwrap_or(false)
                        })
                        .map(|&a| a.to_string())
                        .collect()
                })
                .unwrap_or_default();
            if !to_release.is_empty() {
                if let Ok(mut q) = slot.osc_queue.lock() {
                    for addr in to_release {
                        q.push_page(PageCommand::Hold {
                            addr: Some(addr),
                            on: false,
                            rx_ms: now_ms,
                        });
                    }
                }
            }
        }

        self.host.notify_sim();
        HttpResponse::json(200, &json!({ "ok": true, "sim": sim_out }))
    }

    fn save_preset(&self, slot_name: &str, req: PresetSaveRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let (scene_name, allowed, current_vals) = {
            let Ok(kit) = slot.kit.lock() else {
                return HttpResponse::error(500, "kit mutex poisoned");
            };
            if !kit.connected || kit.scene_name.is_empty() {
                return HttpResponse::error(400, "no active kit scene for presets");
            }
            let mut allowed = HashSet::new();
            let mut current = BTreeMap::new();
            for row in &kit.enriched_rows {
                if row.kind == "trigger" {
                    continue;
                }
                allowed.insert(row.address.clone());
                let v = kit
                    .values
                    .get(&row.address)
                    .map(|rv| rv.value)
                    .unwrap_or(row.default);
                current.insert(row.address.clone(), v);
            }
            (kit.scene_name.clone(), allowed, current)
        };

        let values = req.values.unwrap_or(current_vals);
        match self
            .host
            .presets
            .save(&scene_name, &req.name, &values, &allowed)
        {
            Ok(presets) => HttpResponse::json(
                200,
                &json!({ "ok": true, "scene": scene_name, "presets": presets }),
            ),
            Err(err) => HttpResponse::error(400, err),
        }
    }

    fn recall_preset(&self, slot_name: &str, req: PresetRecallRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let name = req.name.trim();
        let now_ms = syphon::monotonic_ms();
        let gen = slot.current_generation();

        if name.eq_ignore_ascii_case(BUILTIN_DEFAULTS) {
            if let Ok(mut q) = slot.osc_queue.lock() {
                q.push_page(PageCommand::Defaults { rx_ms: now_ms });
                if req.hold == Some(true) {
                    q.push_page(PageCommand::Hold {
                        addr: None,
                        on: true,
                        rx_ms: now_ms,
                    });
                }
            }
            return HttpResponse::json(
                200,
                &json!({ "ok": true, "recalled": BUILTIN_DEFAULTS, "generation": gen }),
            );
        }

        let (scene_name, allowed): (String, HashSet<String>) = {
            let Ok(kit) = slot.kit.lock() else {
                return HttpResponse::error(500, "kit mutex poisoned");
            };
            if !kit.connected || kit.scene_name.is_empty() {
                return HttpResponse::error(400, "no active kit scene for presets");
            }
            let allowed = kit
                .enriched_rows
                .iter()
                .filter(|r| r.kind != "trigger")
                .map(|r| r.address.clone())
                .collect();
            (kit.scene_name.clone(), allowed)
        };

        let Some(preset) = self.host.presets.get(&scene_name, name) else {
            return HttpResponse::error(
                404,
                format!("no preset named '{name}' for scene '{scene_name}'"),
            );
        };

        if let Ok(mut q) = slot.osc_queue.lock() {
            for (addr, val) in preset.values {
                if allowed.contains(&addr) {
                    q.push_page(PageCommand::Set {
                        addr,
                        value: val,
                        hold: req.hold,
                        rx_ms: now_ms,
                    });
                }
            }
        }
        HttpResponse::json(
            200,
            &json!({ "ok": true, "recalled": name, "generation": gen }),
        )
    }

    fn delete_preset(&self, slot_name: &str, req: PresetDeleteRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let scene_name = {
            let Ok(kit) = slot.kit.lock() else {
                return HttpResponse::error(500, "kit mutex poisoned");
            };
            if !kit.connected || kit.scene_name.is_empty() {
                return HttpResponse::error(400, "no active kit scene for presets");
            }
            kit.scene_name.clone()
        };

        match self.host.presets.delete(&scene_name, &req.name) {
            Ok(presets) => HttpResponse::json(
                200,
                &json!({ "ok": true, "scene": scene_name, "presets": presets }),
            ),
            Err(err) => HttpResponse::error(400, err),
        }
    }

    fn start_check(&self, slot_name: &str, req: CheckStartRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let is_sck = slot
            .runtime
            .lock()
            .map(|rt| rt.capture_mode == CaptureMode::Sck)
            .unwrap_or(false);
        if is_sck {
            return HttpResponse::error(
                400,
                "Check all requires ipc capture mode (frame readback unavailable in sck mode)",
            );
        }

        let (scene_name, rows_to_check, prior_rows) = {
            let Ok(kit) = slot.kit.lock() else {
                return HttpResponse::error(500, "kit mutex poisoned");
            };
            if !kit.connected || kit.enriched_rows.is_empty() {
                return HttpResponse::error(400, "slot has no active kit controls to check");
            }
            let by_addr: HashMap<&str, &EnrichedRow> = kit
                .enriched_rows
                .iter()
                .map(|r| (r.address.as_str(), r))
                .collect();
            let selected: Vec<EnrichedRow> = match req.only {
                Some(ref list) => {
                    if list.is_empty() {
                        return HttpResponse::error(400, "only must not be empty");
                    }
                    let mut out = Vec::with_capacity(list.len());
                    for addr in list {
                        let Some(&row) = by_addr.get(addr.as_str()) else {
                            return HttpResponse::error(
                                400,
                                format!("unknown control address '{addr}' in only"),
                            );
                        };
                        out.push(row.clone());
                    }
                    out
                }
                None => kit.enriched_rows.clone(),
            };
            let mut prior_map = HashMap::new();
            for row in &kit.enriched_rows {
                let rv = kit.values.get(&row.address);
                prior_map.insert(
                    row.address.clone(),
                    PriorRowState {
                        value: rv.map(|v| v.value).unwrap_or(row.default),
                        held: rv.map(|v| v.held).unwrap_or(false),
                        kind: row.kind.clone(),
                        default_val: row.default,
                    },
                );
            }
            (kit.scene_name.clone(), selected, prior_map)
        };

        if slot
            .check_running
            .compare_exchange(false, true, Ordering::SeqCst, Ordering::SeqCst)
            .is_err()
        {
            return HttpResponse::error(409, "Check all is already running on this slot");
        }

        let (sim_on, sim_bpm, sim_shock_every) = slot
            .sim
            .lock()
            .map(|s| (s.on, s.bpm, s.shock_every))
            .unwrap_or((false, 124.0, 8));

        let prior = PriorSlotSnapshot {
            rows: prior_rows,
            sim_on,
            sim_bpm,
            sim_shock_every,
        };

        let abort = Arc::new(AtomicBool::new(false));
        if let Ok(mut g) = slot.check_abort.lock() {
            *g = Arc::clone(&abort);
        }

        let generation = slot.current_generation();
        let bridge = Arc::new(SlotCheckBridge {
            host: Arc::clone(&self.host),
            slot: Arc::clone(&slot),
        });

        let spawn_res = std::thread::Builder::new()
            .name(format!("check-all-{}", slot.name))
            .spawn(move || {
                run_check_all(bridge, scene_name, generation, rows_to_check, prior, abort);
            });
        if let Err(err) = spawn_res {
            slot.check_running.store(false, Ordering::SeqCst);
            return HttpResponse::error(500, format!("failed to start Check all thread: {err}"));
        }

        HttpResponse::json(
            200,
            &json!({ "ok": true, "state": "running", "generation": generation }),
        )
    }

    fn abort_check(&self, slot_name: &str) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        slot.abort_active_check();
        HttpResponse::json(200, &json!({ "ok": true }))
    }

    fn switch_scene(&self, slot_name: &str, req: SceneSwitchRequest) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };

        if req.dir.is_none()
            && req.capture_mode.is_none()
            && req.page_query.is_none()
            && req.page_report.is_none()
            && req.window_state.is_none()
        {
            return HttpResponse::error(400, "at least one of dir, capture_mode, page_query, page_report, window_state is required");
        }

        let parsed_dir = match req.dir.as_ref() {
            Some(v) => match parse_requested_scene_dir(v) {
                Ok(d) => Some(d),
                Err(e) => return HttpResponse::error(400, e),
            },
            None => None,
        };

        let parsed_mode = match req.capture_mode.as_deref() {
            Some(m) => match CaptureMode::parse(m) {
                Ok(cm) => Some(cm),
                Err(e) => return HttpResponse::error(400, e),
            },
            None => None,
        };

        let parsed_win_state = match req.window_state.as_deref() {
            Some(ws) => match WindowStateMode::parse(ws) {
                Ok(w) => Some(w),
                Err(e) => return HttpResponse::error(400, e),
            },
            None => None,
        };

        let Some(app_handle) = self.host.app_handle.lock().ok().and_then(|g| g.clone()) else {
            return HttpResponse::error(503, "host not ready");
        };

        let (prev_mode, prev_ws, next_dir, next_mode, next_query, next_report, next_ws) = {
            let rt = match slot.runtime.lock() {
                Ok(g) => g,
                Err(_) => return HttpResponse::error(500, "runtime mutex poisoned"),
            };
            let next_dir = match parsed_dir {
                Some(d) => d,
                None => rt.scene_dir.clone(),
            };
            let next_mode = parsed_mode.unwrap_or(rt.capture_mode);
            let next_ws = parsed_win_state.unwrap_or(rt.window_state);
            let next_query = match req.page_query {
                Some(q) => {
                    let clean = q.trim().trim_start_matches('?').to_string();
                    if clean.is_empty() { None } else { Some(clean) }
                }
                None => rt.page_query.clone(),
            };
            let next_report = match req.page_report {
                Some(r) => {
                    let clean = r.trim();
                    if clean.is_empty() { None } else { Some(PathBuf::from(clean)) }
                }
                None => rt.page_report.clone(),
            };
            (
                rt.capture_mode,
                rt.window_state,
                next_dir,
                next_mode,
                next_query,
                next_report,
                next_ws,
            )
        };

        // Atomically bump generation BEFORE updating assets or navigating so stale old-page IPC is rejected.
        let new_gen = slot.generation.fetch_add(1, Ordering::AcqRel) + 1;
        slot.reset_control_state_for_generation(new_gen);

        if let Ok(mut roots) = self.host.slot_roots.write() {
            roots.insert(slot.name.clone(), next_dir.clone());
        }

        if let Ok(mut rt) = slot.runtime.lock() {
            rt.scene_dir = next_dir.clone();
            rt.capture_mode = next_mode;
            rt.page_query = next_query.clone();
            rt.page_report = next_report.clone();
            rt.window_state = next_ws;
            rt.backend = None;
        }
        if let Ok(mut m) = slot.metrics.lock() {
            m.reset_for_generation(next_mode.as_str());
        }

        let mode_changed = next_mode != prev_mode;
        let ws_changed = next_ws != prev_ws;
        match apply_slot_navigation_on_main(
            &app_handle,
            &slot,
            new_gen,
            next_mode,
            mode_changed,
            next_ws,
            ws_changed,
            next_query.clone(),
        ) {
            Ok(win_info) => {
                let syphon_uuid = slot
                    .syphon
                    .lock()
                    .ok()
                    .and_then(|g| g.as_ref().and_then(|p| p.server_uuid()));
                HttpResponse::json(
                    200,
                    &json!({
                        "ok": true,
                        "slot": slot.name,
                        "generation": new_gen,
                        "scene_dir": next_dir.as_ref().map(|p| p.display().to_string()).unwrap_or_else(|| "embedded".to_string()),
                        "capture_mode": next_mode.as_str(),
                        "page_query": next_query,
                        "page_report": next_report.as_ref().map(|p| p.display().to_string()),
                        "syphon_uuid": syphon_uuid,
                        "window_state": window_state_json(next_ws, Some(&win_info), None),
                    }),
                )
            }
            Err(err) => {
                slot.record_error(format!("switch_scene failed: {err}"));
                HttpResponse::error(500, err)
            }
        }
    }

    fn reload_slot(&self, slot_name: &str) -> HttpResponse {
        let Ok(slot) = self.host.slot(slot_name) else {
            return HttpResponse::error(404, format!("unknown slot '{slot_name}'"));
        };
        let Some(app_handle) = self.host.app_handle.lock().ok().and_then(|g| g.clone()) else {
            return HttpResponse::error(503, "host not ready");
        };

        let (mode, ws, query) = {
            let mut rt = match slot.runtime.lock() {
                Ok(g) => g,
                Err(_) => return HttpResponse::error(500, "runtime mutex poisoned"),
            };
            rt.backend = None;
            (rt.capture_mode, rt.window_state, rt.page_query.clone())
        };

        let new_gen = slot.generation.fetch_add(1, Ordering::AcqRel) + 1;
        slot.reset_control_state_for_generation(new_gen);
        if let Ok(mut m) = slot.metrics.lock() {
            m.reset_for_generation(mode.as_str());
        }

        match apply_slot_navigation_on_main(
            &app_handle,
            &slot,
            new_gen,
            mode,
            false,
            ws,
            false,
            query,
        ) {
            Ok(_) => HttpResponse::json(
                200,
                &json!({
                    "ok": true,
                    "slot": slot.name,
                    "generation": new_gen,
                }),
            ),
            Err(err) => {
                slot.record_error(format!("reload failed: {err}"));
                HttpResponse::error(500, err)
            }
        }
    }

    fn quit_host(&self) -> HttpResponse {
        let handle_opt = self.host.app_handle.lock().ok().and_then(|g| g.clone());
        if let Some(handle) = handle_opt {
            std::thread::spawn(move || {
                std::thread::sleep(Duration::from_millis(40));
                handle.exit(0);
            });
        }
        HttpResponse::json(200, &json!({ "ok": true, "stopping": true }))
    }
}

fn validate_all_slots(specs: &[SlotSpec]) -> Result<Vec<Option<PathBuf>>, String> {
    let mut resolved = Vec::with_capacity(specs.len());
    for spec in specs {
        match spec.scene_dir.as_deref() {
            Some(dir) => {
                let canonical = validate_scene_dir(dir)
                    .map_err(|e| format!("slot '{}': {e}", spec.name))?;
                resolved.push(Some(canonical));
            }
            None => resolved.push(None),
        }
    }
    Ok(resolved)
}

fn main() {
    let config = match parse_args(std::env::args()) {
        Ok(c) => c,
        Err(msg) => {
            eprintln!("{msg}");
            std::process::exit(2);
        }
    };

    let canonical_dirs = match validate_all_slots(&config.slots) {
        Ok(v) => v,
        Err(err) => {
            eprintln!("three-host: {err}");
            std::process::exit(2);
        }
    };

    // Apply accessory activation policy BEFORE building any NSWindow so no Dock icon or focus steal occurs.
    syphon::set_accessory_activation_policy();
    syphon::begin_latency_critical_activity();

    let (binary_path, binary_mtime) = binary_identity();
    let started_unix_s = unix_secs();
    let repo_root = find_repo_root();
    let contract = ContractCatalog::load_repo_default(repo_root.as_deref());
    let presets_path = config
        .presets_file
        .clone()
        .unwrap_or_else(PresetStore::default_path);
    let presets = PresetStore::new(presets_path);
    let replay_root = repo_root.as_ref().map(|r| r.join("docs/port/osc"));

    let shutdown = Arc::new(AtomicBool::new(false));
    let slot_roots: SlotAssetMap = Arc::new(RwLock::new(HashMap::new()));
    let mut slots_map: HashMap<String, Arc<SlotState>> = HashMap::new();
    let mut slot_order: Vec<String> = Vec::with_capacity(config.slots.len());

    for (idx, (spec, canonical_dir)) in config
        .slots
        .iter()
        .zip(canonical_dirs.into_iter())
        .enumerate()
    {
        let frame_log = if idx == 0 {
            config.frame_log.as_deref()
        } else {
            None
        };
        let metrics = MetricsCollector::new(
            spec.capture_mode.as_str(),
            &spec.syphon_name,
            config.osc_port,
            config.width,
            config.height,
            frame_log,
        )
        .unwrap_or_else(|e| {
            eprintln!("three-host: slot '{}': {e}", spec.name);
            std::process::exit(1);
        });

        slot_roots
            .write()
            .unwrap()
            .insert(spec.name.clone(), canonical_dir.clone());

        let slot_state = Arc::new(SlotState {
            name: spec.name.clone(),
            slot_index: idx as i32,
            syphon_name: spec.syphon_name.clone(),
            page_port: spec.page_port,
            width: config.width,
            height: config.height,
            generation: AtomicU64::new(1),
            runtime: Mutex::new(SlotRuntimeConfig {
                scene_dir: canonical_dir,
                capture_mode: spec.capture_mode,
                page_query: spec.page_query.clone(),
                page_report: spec.page_report.clone(),
                window_state: spec.window_state,
                backend: None,
                errors: VecDeque::with_capacity(MAX_SLOT_ERRORS),
            }),
            syphon: Mutex::new(None),
            syphon_uuid: Mutex::new(None),
            publish_lock: Mutex::new(()),
            metrics: Mutex::new(metrics),
            osc_queue: Mutex::new(OscQueue::new()),
            kit: Mutex::new(SlotKitState::default()),
            preview: SlotPreview::new(),
            sim: Mutex::new(SlotSimState::default()),
            check_running: AtomicBool::new(false),
            check_abort: Mutex::new(Arc::new(AtomicBool::new(false))),
            check_report: Mutex::new(CheckReport::default()),
            window_info: Mutex::new(None),
            cb_ctx_ptr: Mutex::new(0),
        });

        slot_order.push(spec.name.clone());
        slots_map.insert(spec.name.clone(), slot_state);
    }

    let host_state = Arc::new(HostState {
        pid: std::process::id(),
        binary_path,
        binary_mtime,
        started_unix_s,
        repo_root,
        contract,
        presets,
        config: config.clone(),
        slots: slots_map,
        slot_order,
        slot_roots: Arc::clone(&slot_roots),
        shutdown: Arc::clone(&shutdown),
        sim_wake: (Mutex::new(false), Condvar::new()),
        app_handle: Mutex::new(None),
    });

    let http_handles: Arc<Mutex<Vec<HttpServerHandle>>> = Arc::new(Mutex::new(Vec::new()));

    let setup_host = Arc::clone(&host_state);
    let setup_http_handles = Arc::clone(&http_handles);
    let exit_host = Arc::clone(&host_state);
    let exit_http_handles = Arc::clone(&http_handles);

    let mut context = tauri::generate_context!();
    let embedded_assets = context.set_assets(Box::new(EmptyAssets));
    context.set_assets(Box::new(MultiSlotAssets::new(
        embedded_assets,
        Arc::clone(&slot_roots),
        replay_root,
    )));

    let mut app = match tauri::Builder::default()
        .activate_ignoring_other_apps(false)
        .manage(Arc::clone(&host_state))
        .invoke_handler(tauri::generate_handler![
            get_config,
            report_slot_info,
            report_kit_state,
            write_page_report,
            osc_take,
            report_raf,
            publish_frame
        ])
        .setup(move |app| {
            #[cfg(target_os = "macos")]
            {
                app.set_activation_policy(tauri::ActivationPolicy::Accessory);
                app.set_dock_visibility(false);
            }
            syphon::set_accessory_activation_policy();

            *setup_host.app_handle.lock().unwrap() = Some(app.handle().clone());

            let scale = syphon::best_screen_scale_factor(
                setup_host.config.width,
                setup_host.config.height,
            );

            for slot_name in &setup_host.slot_order {
                let slot = setup_host.slots.get(slot_name).unwrap();
                let rt = slot.runtime.lock().unwrap().clone();
                let require_exact = rt.capture_mode == CaptureMode::Sck;
                let logical_w = if require_exact {
                    slot.width as f64 / scale
                } else {
                    64.0
                };
                let logical_h = if require_exact {
                    slot.height as f64 / scale
                } else {
                    36.0
                };

                let initial_path = slot_page_path(
                    &slot.name,
                    slot.current_generation(),
                    rt.page_query.as_deref(),
                );
                let slot_for_headers = Arc::clone(slot);

                let window = WebviewWindowBuilder::new(
                    app,
                    &slot.name,
                    WebviewUrl::App(initial_path.into()),
                )
                .title(format!("bossi3dj three-host ({}:{})", slot.name, slot.syphon_name))
                .inner_size(logical_w, logical_h)
                .decorations(false)
                .shadow(false)
                .resizable(false)
                .visible(false)
                .focused(false)
                .focusable(false)
                .background_throttling(tauri::utils::config::BackgroundThrottlingPolicy::Disabled)
                .on_web_resource_request(move |req, resp| {
                    let headers = resp.headers_mut();
                    headers.insert(
                        tauri::http::header::CACHE_CONTROL,
                        tauri::http::HeaderValue::from_static("no-store"),
                    );
                    if req.uri().path().ends_with(".jsonl.gz") {
                        // Ensure WKWebView receives raw gzip bytes for replay.js DecompressionStream.
                        headers.remove(tauri::http::header::CONTENT_ENCODING);
                        headers.insert(
                            tauri::http::header::CONTENT_TYPE,
                            tauri::http::HeaderValue::from_static("application/octet-stream"),
                        );
                    }
                    let want_coi = slot_for_headers
                        .runtime
                        .lock()
                        .ok()
                        .and_then(|g| g.page_query.clone())
                        .map(|q| q.split('&').any(|kv| kv == "coi=1"))
                        .unwrap_or(false);
                    if want_coi {
                        headers.insert(
                            tauri::http::header::HeaderName::from_static("cross-origin-opener-policy"),
                            tauri::http::HeaderValue::from_static("same-origin"),
                        );
                        headers.insert(
                            tauri::http::header::HeaderName::from_static("cross-origin-embedder-policy"),
                            tauri::http::HeaderValue::from_static("require-corp"),
                        );
                        headers.insert(
                            tauri::http::header::HeaderName::from_static("cross-origin-resource-policy"),
                            tauri::http::HeaderValue::from_static("same-origin"),
                        );
                    }
                })
                .build()?;

                let ns_win = window.ns_window()?;
                let win_info = syphon::apply_window_state(
                    ns_win,
                    slot.width,
                    slot.height,
                    require_exact,
                    rt.window_state.as_i32(),
                    slot.slot_index,
                );
                *slot.window_info.lock().unwrap() = Some(win_info.clone());

                eprintln!(
                    "three-host: slot='{}' state={} display=\"{}\" id={} res={}x{}@{:.1}Hz scale={:.2} window_pt={}x{} backing_px={}x{} frame=({:.0},{:.0},{:.0}x{:.0}) offscreen={} occ_vis={} win_id={}",
                    slot.name,
                    rt.window_state.as_str(),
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
                    win_info.frame_x,
                    win_info.frame_y,
                    win_info.frame_w,
                    win_info.frame_h,
                    win_info.window_offscreen,
                    win_info.window_visible,
                    win_info.window_id,
                );

                if require_exact
                    && !win_info.exact_backing
                    && rt.window_state != WindowStateMode::Hidden
                    && rt.window_state != WindowStateMode::Minimized
                {
                    return Err(Box::new(std::io::Error::new(
                        std::io::ErrorKind::Other,
                        format!(
                            "slot '{}': window backing store {}x{} does not match requested --size {}x{} on display \"{}\" (scale {:.2}); refusing to silently upscale in sck mode",
                            slot.name,
                            win_info.backing_w,
                            win_info.backing_h,
                            slot.width,
                            slot.height,
                            win_info.display_name_str(),
                            win_info.scale,
                        ),
                    )));
                }

                let ctx = Box::new(SlotCallbackContext {
                    slot_name: slot.name.clone(),
                    slot: Arc::clone(slot),
                    app_handle: app.handle().clone(),
                    fatal_triggered: AtomicBool::new(false),
                });
                let ctx_ptr = Box::into_raw(ctx);
                *slot.cb_ctx_ptr.lock().unwrap() = ctx_ptr as usize;

                let publisher = Arc::new(
                    SyphonPublisher::new(
                        &slot.syphon_name,
                        slot.width,
                        slot.height,
                        Some(on_gpu_complete),
                        ctx_ptr as *mut c_void,
                    )
                    .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e))?,
                );
                publisher.set_window(ns_win, win_info.display_id);

                if rt.capture_mode == CaptureMode::Sck {
                    publisher
                        .start_sck(
                            win_info.window_id,
                            slot.width,
                            slot.height,
                            on_sck_frame,
                            on_sck_error,
                            ctx_ptr as *mut c_void,
                        )
                        .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e))?;
                }
                *slot.syphon_uuid.lock().unwrap() = publisher.server_uuid();
                *slot.syphon.lock().unwrap() = Some(publisher);

                if let Some(page_port) = slot.page_port {
                    let api_handler: Arc<dyn SlotApiHandler> = Arc::new(DaemonApiHandler {
                        host: Arc::clone(&setup_host),
                    });
                    let handle = start_slot_http_server(
                        slot.name.clone(),
                        page_port,
                        api_handler,
                        Arc::clone(&setup_host.shutdown),
                    )
                    .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e))?;
                    setup_http_handles.lock().unwrap().push(handle);
                }

                eprintln!(
                    "three-host: slot '{}' ready mode={} syphon={} page_port={:?} size={}x{} scene={}",
                    slot.name,
                    rt.capture_mode.as_str(),
                    slot.syphon_name,
                    slot.page_port,
                    slot.width,
                    slot.height,
                    rt.scene_dir
                        .as_ref()
                        .map(|p| p.display().to_string())
                        .unwrap_or_else(|| "<embedded-proof>".to_string()),
                );
            }

            let all_slots: Vec<Arc<SlotState>> = setup_host
                .slot_order
                .iter()
                .map(|n| Arc::clone(setup_host.slots.get(n).unwrap()))
                .collect();

            start_osc_thread(
                setup_host.config.osc_port,
                all_slots,
                Arc::clone(&setup_host.shutdown),
            )
            .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e))?;

            start_sim_thread(Arc::clone(&setup_host))
                .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e))?;

            if let Some(stats_path) = setup_host.config.stats_out.clone() {
                if let Some(first_name) = setup_host.slot_order.first() {
                    let slot = Arc::clone(setup_host.slots.get(first_name).unwrap());
                    let stop = Arc::clone(&setup_host.shutdown);
                    std::thread::spawn(move || {
                        while !stop.load(Ordering::Relaxed) {
                            std::thread::sleep(Duration::from_secs(1));
                            let is_sck = slot
                                .runtime
                                .lock()
                                .map(|g| g.capture_mode == CaptureMode::Sck)
                                .unwrap_or(false);
                            let diag = if is_sck {
                                slot.syphon
                                    .lock()
                                    .ok()
                                    .and_then(|g| g.as_ref().map(|p| p.sck_diag()))
                            } else {
                                None
                            };
                            if let Ok(mut m) = slot.metrics.lock() {
                                if let Some(d) = diag {
                                    m.set_sck_diag(d);
                                }
                                let _ = m.write_stats_json(&stats_path);
                            }
                        }
                    });
                }
            }

            if let Some(duration_s) = setup_host.config.duration_s {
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

    #[cfg(target_os = "macos")]
    {
        app.set_activation_policy(tauri::ActivationPolicy::Accessory);
        app.set_dock_visibility(false);
    }

    app.run(move |_app_handle, event| {
        if let tauri::RunEvent::Exit = event {
            exit_host.shutdown.store(true, Ordering::SeqCst);
            exit_host.notify_sim();
            for name in &exit_host.slot_order {
                if let Some(slot) = exit_host.slots.get(name) {
                    slot.abort_active_check();
                }
            }

            // 1. Wake and join HTTP listener threads cleanly.
            if let Ok(mut handles) = exit_http_handles.lock() {
                for h in handles.drain(..) {
                    h.shutdown_and_join();
                }
            }

            // 2. For every slot: detach Syphon publisher, drain in-flight publish_frame, stop SCK & Metal,
            // free callback context, and flush logs/stats.
            for (idx, name) in exit_host.slot_order.iter().enumerate() {
                let Some(slot) = exit_host.slots.get(name) else {
                    continue;
                };
                let publisher = slot.syphon.lock().ok().and_then(|mut g| g.take());
                let _drain_guard = slot.publish_lock.lock().ok();
                let final_sck_diag = publisher.as_ref().map(|p| p.sck_diag());
                drop(_drain_guard);
                drop(publisher);

                let raw_ptr = {
                    let mut p = slot.cb_ctx_ptr.lock().unwrap();
                    let v = *p;
                    *p = 0;
                    v
                };
                if raw_ptr != 0 {
                    unsafe {
                        drop(Box::from_raw(raw_ptr as *mut SlotCallbackContext));
                    }
                }

                let is_sck = slot
                    .runtime
                    .lock()
                    .map(|g| g.capture_mode == CaptureMode::Sck)
                    .unwrap_or(false);
                if let Ok(mut m) = slot.metrics.lock() {
                    if is_sck {
                        if let Some(d) = final_sck_diag {
                            m.set_sck_diag(d);
                        }
                    }
                    m.flush_log();
                    if idx == 0 {
                        if let Some(ref stats_path) = exit_host.config.stats_out {
                            let _ = m.write_stats_json(stats_path);
                        }
                    }
                }
            }
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;
    use osc::OscValue;

    #[test]
    fn generation_gating_rejects_stale_and_accepts_current_or_legacy() {
        assert!(is_generation_current(3, None));
        assert!(is_generation_current(3, Some(3)));
        assert!(!is_generation_current(3, Some(2)));
        assert!(!is_generation_current(3, Some(4)));
    }

    #[test]
    fn multi_slot_osc_fan_out_isolates_slow_slot_drops() {
        let q_fast = Mutex::new(OscQueue::with_limit(8));
        let q_slow = Mutex::new(OscQueue::with_limit(2));

        let events = vec![
            OscEvent {
                addr: "/vj/level".into(),
                args: vec![OscValue::Float(0.25)],
                rx_ms: 1.0,
            },
            OscEvent {
                addr: "/vj/level".into(),
                args: vec![OscValue::Float(0.5)],
                rx_ms: 2.0,
            },
            OscEvent {
                addr: "/vj/level".into(),
                args: vec![OscValue::Float(1.0)],
                rx_ms: 3.0,
            },
        ];

        let drops = fan_out_osc_events(&[&q_fast, &q_slow], &events);
        assert_eq!(drops, vec![0, 1]);
        assert_eq!(q_fast.lock().unwrap().take().len(), 3);
        let slow_taken = q_slow.lock().unwrap().take();
        assert_eq!(slow_taken.len(), 2);
        assert!(matches!(&slow_taken[0], SlotEvent::Osc(e) if e.args == vec![OscValue::Float(0.5)]));
        assert!(matches!(&slow_taken[1], SlotEvent::Osc(e) if e.args == vec![OscValue::Float(1.0)]));
    }

    #[test]
    fn write_json_atomic_creates_and_overwrites_cleanly() {
        let base = std::env::temp_dir().join(format!(
            "three_host_page_report_test_{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&base);
        let out = base.join("nested").join("page_report.json");

        write_json_atomic(&out, &serde_json::json!({ "backend": "webgpu", "step": 1 })).unwrap();
        let first: serde_json::Value =
            serde_json::from_str(&std::fs::read_to_string(&out).unwrap()).unwrap();
        assert_eq!(first["backend"], "webgpu");
        assert_eq!(first["step"], 1);

        write_json_atomic(&out, &serde_json::json!({ "backend": "webgpu", "step": 2 })).unwrap();
        let second: serde_json::Value =
            serde_json::from_str(&std::fs::read_to_string(&out).unwrap()).unwrap();
        assert_eq!(second["step"], 2);

        let leftover_tmps: Vec<_> = std::fs::read_dir(out.parent().unwrap())
            .unwrap()
            .filter_map(|e| e.ok())
            .filter(|e| e.file_name().to_string_lossy().ends_with(".tmp"))
            .collect();
        assert!(leftover_tmps.is_empty());

        let _ = std::fs::remove_dir_all(&base);
    }
}
