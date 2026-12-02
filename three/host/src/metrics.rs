use crate::syphon::SckDiag;
use serde::Serialize;
use std::collections::VecDeque;
use std::fs::{File, OpenOptions};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

pub const ROLLING_WINDOW: usize = 3600;
const RECENT_FRAME_CAP: usize = 128;
const PENDING_GPU_CAP: usize = 128;
const FRAME_LOG_LAG: usize = 8;

#[derive(Debug, Clone, Copy, Default)]
pub struct IpcFrameStages {
    pub read_ms: f64,
    pub encode_ms: Option<f64>,
    pub map_ms: Option<f64>,
    pub queue_wait_ms: f64,
    pub metal_ms: f64,
    pub host_handler_ms: f64,
    pub prev_total_ms: f64,
    pub prev_ipc_roundtrip_ms: Option<f64>,
    pub prev_ipc_overhead_ms: Option<f64>,
    pub rendered: u64,
    pub dropped_ipc: u64,
    pub dropped_readback: u64,
}

#[derive(Debug, Clone, Serialize)]
pub struct DistStats {
    pub count: usize,
    pub p50: f64,
    pub p95: f64,
    pub p99: f64,
    pub max: f64,
    pub mean: f64,
}

#[derive(Debug, Clone, Serialize)]
pub struct HostStatsSnapshot {
    pub capture_mode: String,
    pub syphon_name: String,
    pub osc_port: u16,
    pub width: u32,
    pub height: u32,
    pub frames_published: u64,
    pub total_frames_published: u64,
    pub rolling_fps: f64,
    pub frames_dropped_ipc: u64,
    pub frames_dropped_readback: u64,
    pub raf_frames_rendered: u64,
    pub sck_non_complete: u64,
    pub sck_diag: Option<SckDiag>,
    pub osc_packets: u64,
    pub osc_messages: u64,
    pub osc_messages_dropped: u64,
    pub osc_queue_dropped: u64,
    pub osc_take_calls: u64,
    pub frame_interval_ms: Option<DistStats>,
    pub publish_cost_ms: Option<DistStats>,
    pub gpu_cost_ms: Option<DistStats>,
    pub ipc_read_ms: Option<DistStats>,
    pub ipc_metal_ms: Option<DistStats>,
    pub ipc_encode_ms: Option<DistStats>,
    pub ipc_map_ms: Option<DistStats>,
    pub ipc_queue_wait_ms: Option<DistStats>,
    pub ipc_handler_ms: Option<DistStats>,
    pub ipc_roundtrip_ms: Option<DistStats>,
    pub ipc_overhead_ms: Option<DistStats>,
}

/// Fixed-capacity rolling ring buffer for constant memory and O(cap log cap) snapshot latency.
#[derive(Debug, Clone)]
pub struct RollingRing {
    buf: Vec<f64>,
    cap: usize,
    cursor: usize,
    total_pushed: u64,
}

impl RollingRing {
    pub fn new(cap: usize) -> Self {
        Self {
            buf: Vec::with_capacity(cap.min(256)),
            cap: cap.max(1),
            cursor: 0,
            total_pushed: 0,
        }
    }

    pub fn push(&mut self, value: f64) {
        if !value.is_finite() || value < 0.0 {
            return;
        }
        if self.buf.len() < self.cap {
            self.buf.push(value);
        } else {
            self.buf[self.cursor] = value;
            self.cursor = (self.cursor + 1) % self.cap;
        }
        self.total_pushed += 1;
    }

    pub fn clear(&mut self) {
        self.buf.clear();
        self.cursor = 0;
        self.total_pushed = 0;
    }

    #[cfg(test)]
    pub fn len(&self) -> usize {
        self.buf.len()
    }

    pub fn clone_samples(&self) -> Vec<f64> {
        self.buf.clone()
    }
}

#[derive(Debug, Clone)]
struct FrameRecord {
    frame_id: u64,
    unix_ms: f64,
    mono_ms: f64,
    interval_ms: f64,
    publish_ms: f64,
    gpu_ms: Option<f64>,
    read_ms: f64,
    metal_ms: f64,
    raf_rendered: u64,
    ipc_dropped: u64,
    logged: bool,
}

pub fn summarize(samples: &[f64]) -> Option<DistStats> {
    if samples.is_empty() {
        return None;
    }
    let mut sorted = samples.to_vec();
    sorted.sort_by(|a, b| a.total_cmp(b));
    let n = sorted.len();
    let sum: f64 = sorted.iter().sum();
    Some(DistStats {
        count: n,
        p50: round4(percentile(&sorted, 0.50)),
        p95: round4(percentile(&sorted, 0.95)),
        p99: round4(percentile(&sorted, 0.99)),
        max: round4(sorted[n - 1]),
        mean: round4(sum / n as f64),
    })
}

fn percentile(sorted: &[f64], p: f64) -> f64 {
    if sorted.is_empty() {
        return 0.0;
    }
    if sorted.len() == 1 {
        return sorted[0];
    }
    let idx = p * (sorted.len() - 1) as f64;
    let lo = idx.floor() as usize;
    let hi = idx.ceil() as usize;
    let frac = idx - lo as f64;
    sorted[lo] * (1.0 - frac) + sorted[hi] * frac
}

fn round4(v: f64) -> f64 {
    (v * 10000.0).round() / 10000.0
}

fn unix_ms() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64() * 1000.0)
        .unwrap_or(0.0)
}

/// Raw ring copy captured quickly under the metrics mutex so percentile sorting happens lock-free.
pub struct RawMetricsSnapshot {
    capture_mode: String,
    syphon_name: String,
    osc_port: u16,
    width: u32,
    height: u32,
    frames_published: u64,
    total_frames_published: u64,
    rolling_fps: f64,
    frames_dropped_ipc: u64,
    frames_dropped_readback: u64,
    raf_frames_rendered: u64,
    sck_non_complete: u64,
    sck_diag: Option<SckDiag>,
    osc_packets: u64,
    osc_messages: u64,
    osc_messages_dropped: u64,
    osc_queue_dropped: u64,
    osc_take_calls: u64,
    frame_intervals_ms: Vec<f64>,
    publish_costs_ms: Vec<f64>,
    gpu_costs_ms: Vec<f64>,
    ipc_read_ms: Vec<f64>,
    ipc_metal_ms: Vec<f64>,
    ipc_encode_ms: Vec<f64>,
    ipc_map_ms: Vec<f64>,
    ipc_queue_wait_ms: Vec<f64>,
    ipc_handler_ms: Vec<f64>,
    ipc_roundtrip_ms: Vec<f64>,
    ipc_overhead_ms: Vec<f64>,
}

impl RawMetricsSnapshot {
    pub fn into_snapshot(self) -> HostStatsSnapshot {
        HostStatsSnapshot {
            capture_mode: self.capture_mode,
            syphon_name: self.syphon_name,
            osc_port: self.osc_port,
            width: self.width,
            height: self.height,
            frames_published: self.frames_published,
            total_frames_published: self.total_frames_published,
            rolling_fps: self.rolling_fps,
            frames_dropped_ipc: self.frames_dropped_ipc,
            frames_dropped_readback: self.frames_dropped_readback,
            raf_frames_rendered: self.raf_frames_rendered,
            sck_non_complete: self.sck_non_complete,
            sck_diag: self.sck_diag,
            osc_packets: self.osc_packets,
            osc_messages: self.osc_messages,
            osc_messages_dropped: self.osc_messages_dropped,
            osc_queue_dropped: self.osc_queue_dropped,
            osc_take_calls: self.osc_take_calls,
            frame_interval_ms: summarize(&self.frame_intervals_ms),
            publish_cost_ms: summarize(&self.publish_costs_ms),
            gpu_cost_ms: summarize(&self.gpu_costs_ms),
            ipc_read_ms: summarize(&self.ipc_read_ms),
            ipc_metal_ms: summarize(&self.ipc_metal_ms),
            ipc_encode_ms: summarize(&self.ipc_encode_ms),
            ipc_map_ms: summarize(&self.ipc_map_ms),
            ipc_queue_wait_ms: summarize(&self.ipc_queue_wait_ms),
            ipc_handler_ms: summarize(&self.ipc_handler_ms),
            ipc_roundtrip_ms: summarize(&self.ipc_roundtrip_ms),
            ipc_overhead_ms: summarize(&self.ipc_overhead_ms),
        }
    }
}

#[derive(Clone)]
struct CachedDists {
    at_ms: f64,
    frame_interval_ms: Option<DistStats>,
    publish_cost_ms: Option<DistStats>,
    gpu_cost_ms: Option<DistStats>,
    ipc_read_ms: Option<DistStats>,
    ipc_metal_ms: Option<DistStats>,
    ipc_encode_ms: Option<DistStats>,
    ipc_map_ms: Option<DistStats>,
    ipc_queue_wait_ms: Option<DistStats>,
    ipc_handler_ms: Option<DistStats>,
    ipc_roundtrip_ms: Option<DistStats>,
    ipc_overhead_ms: Option<DistStats>,
}

const DIST_CACHE_TTL_MS: f64 = 250.0;

pub struct MetricsCollector {
    capture_mode: String,
    syphon_name: String,
    osc_port: u16,
    width: u32,
    height: u32,
    last_frame_ts_ms: Option<f64>,
    frames_published: u64,
    total_frames_published: u64,
    ipc_dropped_uploads: u64,
    readback_dropped: u64,
    raf_frames_rendered: u64,
    sck_non_complete: u64,
    sck_diag: Option<SckDiag>,
    osc_packets: u64,
    osc_messages: u64,
    osc_messages_dropped: u64,
    osc_queue_dropped: u64,
    osc_take_calls: u64,
    recent_frames: VecDeque<FrameRecord>,
    pending_gpu_ms: VecDeque<(u64, f64)>,
    logged_lines: u64,
    frame_intervals_ms: RollingRing,
    publish_costs_ms: RollingRing,
    gpu_costs_ms: RollingRing,
    ipc_read_ms: RollingRing,
    ipc_metal_ms: RollingRing,
    ipc_encode_ms: RollingRing,
    ipc_map_ms: RollingRing,
    ipc_queue_wait_ms: RollingRing,
    ipc_handler_ms: RollingRing,
    ipc_roundtrip_ms: RollingRing,
    ipc_overhead_ms: RollingRing,
    recent_fps_ts_ms: VecDeque<f64>,
    cached_dists: Option<CachedDists>,
    frame_log_writer: Option<BufWriter<File>>,
}

impl MetricsCollector {
    pub fn new(
        capture_mode: &str,
        syphon_name: &str,
        osc_port: u16,
        width: u32,
        height: u32,
        frame_log_path: Option<&Path>,
    ) -> Result<Self, String> {
        let frame_log_writer = match frame_log_path {
            Some(p) => {
                if let Some(parent) = p.parent() {
                    if !parent.as_os_str().is_empty() {
                        std::fs::create_dir_all(parent)
                            .map_err(|e| format!("create frame log dir: {e}"))?;
                    }
                }
                let f = OpenOptions::new()
                    .create(true)
                    .write(true)
                    .truncate(true)
                    .open(p)
                    .map_err(|e| format!("open frame log {}: {e}", p.display()))?;
                let mut w = BufWriter::new(f);
                writeln!(
                    w,
                    "frame_id,unix_ms,mono_ms,interval_ms,publish_ms,gpu_ms,read_ms,metal_ms,raf_rendered,ipc_dropped"
                )
                .map_err(|e| format!("write frame log header: {e}"))?;
                let _ = w.flush();
                Some(w)
            }
            None => None,
        };

        Ok(Self {
            capture_mode: capture_mode.to_string(),
            syphon_name: syphon_name.to_string(),
            osc_port,
            width,
            height,
            last_frame_ts_ms: None,
            frames_published: 0,
            total_frames_published: 0,
            ipc_dropped_uploads: 0,
            readback_dropped: 0,
            raf_frames_rendered: 0,
            sck_non_complete: 0,
            sck_diag: None,
            osc_packets: 0,
            osc_messages: 0,
            osc_messages_dropped: 0,
            osc_queue_dropped: 0,
            osc_take_calls: 0,
            recent_frames: VecDeque::with_capacity(RECENT_FRAME_CAP),
            pending_gpu_ms: VecDeque::with_capacity(PENDING_GPU_CAP),
            logged_lines: 0,
            frame_intervals_ms: RollingRing::new(ROLLING_WINDOW),
            publish_costs_ms: RollingRing::new(ROLLING_WINDOW),
            gpu_costs_ms: RollingRing::new(ROLLING_WINDOW),
            ipc_read_ms: RollingRing::new(ROLLING_WINDOW),
            ipc_metal_ms: RollingRing::new(ROLLING_WINDOW),
            ipc_encode_ms: RollingRing::new(ROLLING_WINDOW),
            ipc_map_ms: RollingRing::new(ROLLING_WINDOW),
            ipc_queue_wait_ms: RollingRing::new(ROLLING_WINDOW),
            ipc_handler_ms: RollingRing::new(ROLLING_WINDOW),
            ipc_roundtrip_ms: RollingRing::new(ROLLING_WINDOW),
            ipc_overhead_ms: RollingRing::new(ROLLING_WINDOW),
            recent_fps_ts_ms: VecDeque::with_capacity(128),
            cached_dists: None,
            frame_log_writer,
        })
    }

    /// Resets per-generation rolling windows and counters on scene switch/reload while keeping
    /// cumulative lifetime frame totals.
    pub fn reset_for_generation(&mut self, capture_mode: &str) {
        self.drain_ready_log_rows(true);
        self.capture_mode = capture_mode.to_string();
        self.last_frame_ts_ms = None;
        self.frames_published = 0;
        self.ipc_dropped_uploads = 0;
        self.readback_dropped = 0;
        self.raf_frames_rendered = 0;
        self.sck_non_complete = 0;
        self.sck_diag = None;
        self.recent_frames.clear();
        self.pending_gpu_ms.clear();
        self.recent_fps_ts_ms.clear();
        self.cached_dists = None;
        self.frame_intervals_ms.clear();
        self.publish_costs_ms.clear();
        self.gpu_costs_ms.clear();
        self.ipc_read_ms.clear();
        self.ipc_metal_ms.clear();
        self.ipc_encode_ms.clear();
        self.ipc_map_ms.clear();
        self.ipc_queue_wait_ms.clear();
        self.ipc_handler_ms.clear();
        self.ipc_roundtrip_ms.clear();
        self.ipc_overhead_ms.clear();
    }

    pub fn set_sck_diag(&mut self, diag: SckDiag) {
        self.sck_diag = Some(diag);
    }

    pub fn record_osc(&mut self, msg_count: usize, decode_dropped: usize, queue_dropped: u64) {
        self.osc_packets += 1;
        self.osc_messages += msg_count as u64;
        self.osc_messages_dropped += decode_dropped as u64;
        self.osc_queue_dropped += queue_dropped;
    }

    pub fn record_osc_take(&mut self) {
        self.osc_take_calls += 1;
    }

    pub fn record_raf(&mut self, rendered: u64) {
        if rendered > self.raf_frames_rendered {
            self.raf_frames_rendered = rendered;
        }
    }

    fn take_pending_gpu(&mut self, frame_id: u64) -> Option<f64> {
        if let Some(pos) = self.pending_gpu_ms.iter().position(|(id, _)| *id == frame_id) {
            return self.pending_gpu_ms.remove(pos).map(|(_, ms)| ms);
        }
        None
    }

    pub fn record_gpu_complete(&mut self, frame_id: u64, gpu_ms: f64) {
        if gpu_ms < 0.0 || !gpu_ms.is_finite() {
            return;
        }
        if let Some(rec) = self
            .recent_frames
            .iter_mut()
            .rev()
            .find(|r| r.frame_id == frame_id)
        {
            if rec.gpu_ms.is_none() {
                rec.gpu_ms = Some(gpu_ms);
                self.gpu_costs_ms.push(gpu_ms);
            }
        } else {
            // Completion handler can race slightly ahead of record_sck_frame / record_ipc_frame.
            if self.pending_gpu_ms.len() >= PENDING_GPU_CAP {
                self.pending_gpu_ms.pop_front();
            }
            self.pending_gpu_ms.push_back((frame_id, gpu_ms));
        }
        self.drain_ready_log_rows(false);
    }

    fn push_fps_ts(&mut self, ts_ms: f64) {
        if self.recent_fps_ts_ms.len() >= 120 {
            self.recent_fps_ts_ms.pop_front();
        }
        self.recent_fps_ts_ms.push_back(ts_ms);
    }

    fn push_recent_frame(&mut self, rec: FrameRecord) {
        if self.recent_frames.len() >= RECENT_FRAME_CAP {
            self.drain_ready_log_rows(false);
            if let Some(evicted) = self.recent_frames.pop_front() {
                if !evicted.logged {
                    self.write_log_row(&evicted);
                }
            }
        }
        self.recent_frames.push_back(rec);
    }

    pub fn record_sck_frame(
        &mut self,
        frame_id: u64,
        timestamp_ms: f64,
        publish_ms: f64,
        non_complete: u64,
    ) {
        let interval = self.last_frame_ts_ms.map(|prev| timestamp_ms - prev);
        self.last_frame_ts_ms = Some(timestamp_ms);
        self.push_fps_ts(timestamp_ms);
        self.frames_published += 1;
        self.total_frames_published += 1;
        self.sck_non_complete = non_complete;
        if let Some(dt) = interval {
            self.frame_intervals_ms.push(dt);
        }
        self.publish_costs_ms.push(publish_ms);
        let early_gpu = self.take_pending_gpu(frame_id);
        if let Some(g) = early_gpu {
            self.gpu_costs_ms.push(g);
        }
        self.push_recent_frame(FrameRecord {
            frame_id,
            unix_ms: unix_ms(),
            mono_ms: timestamp_ms,
            interval_ms: interval.unwrap_or(0.0),
            publish_ms,
            gpu_ms: early_gpu,
            read_ms: 0.0,
            metal_ms: 0.0,
            raf_rendered: self.raf_frames_rendered,
            ipc_dropped: 0,
            logged: false,
        });
        self.drain_ready_log_rows(false);
    }

    pub fn record_ipc_frame_stages(
        &mut self,
        frame_id: u64,
        timestamp_ms: f64,
        stages: IpcFrameStages,
    ) {
        let interval = self.last_frame_ts_ms.map(|prev| timestamp_ms - prev);
        self.last_frame_ts_ms = Some(timestamp_ms);
        self.push_fps_ts(timestamp_ms);
        self.frames_published += 1;
        self.total_frames_published += 1;
        if stages.rendered > self.raf_frames_rendered {
            self.raf_frames_rendered = stages.rendered;
        }
        if stages.dropped_ipc > self.ipc_dropped_uploads {
            self.ipc_dropped_uploads = stages.dropped_ipc;
        }
        if stages.dropped_readback > self.readback_dropped {
            self.readback_dropped = stages.dropped_readback;
        }
        if let Some(dt) = interval {
            self.frame_intervals_ms.push(dt);
        }
        self.ipc_read_ms.push(stages.read_ms);
        self.ipc_metal_ms.push(stages.metal_ms);
        self.ipc_queue_wait_ms.push(stages.queue_wait_ms);
        self.ipc_handler_ms.push(stages.host_handler_ms);
        if let Some(v) = stages.encode_ms {
            self.ipc_encode_ms.push(v);
        }
        if let Some(v) = stages.map_ms {
            self.ipc_map_ms.push(v);
        }
        if let Some(v) = stages.prev_ipc_roundtrip_ms {
            self.ipc_roundtrip_ms.push(v);
        }
        if let Some(v) = stages.prev_ipc_overhead_ms {
            self.ipc_overhead_ms.push(v);
        }
        let recorded_total = if stages.prev_total_ms >= 0.0 {
            self.publish_costs_ms.push(stages.prev_total_ms);
            stages.prev_total_ms
        } else {
            stages.read_ms + stages.metal_ms
        };
        let early_gpu = self.take_pending_gpu(frame_id);
        if let Some(g) = early_gpu {
            self.gpu_costs_ms.push(g);
        }
        self.push_recent_frame(FrameRecord {
            frame_id,
            unix_ms: unix_ms(),
            mono_ms: timestamp_ms,
            interval_ms: interval.unwrap_or(0.0),
            publish_ms: recorded_total,
            gpu_ms: early_gpu,
            read_ms: stages.read_ms,
            metal_ms: stages.metal_ms,
            raf_rendered: self.raf_frames_rendered,
            ipc_dropped: self.ipc_dropped_uploads,
            logged: false,
        });
        self.drain_ready_log_rows(false);
    }

    fn write_log_row(&mut self, rec: &FrameRecord) {
        let Some(w) = self.frame_log_writer.as_mut() else {
            return;
        };
        let _ = writeln!(
            w,
            "{},{:.3},{:.4},{:.4},{:.4},{:.4},{:.4},{:.4},{},{}",
            rec.frame_id,
            rec.unix_ms,
            rec.mono_ms,
            rec.interval_ms,
            rec.publish_ms,
            rec.gpu_ms.unwrap_or(0.0),
            rec.read_ms,
            rec.metal_ms,
            rec.raf_rendered,
            rec.ipc_dropped
        );
        self.logged_lines += 1;
        if self.logged_lines % 60 == 0 {
            let _ = w.flush();
        }
    }

    fn drain_ready_log_rows(&mut self, flush_all: bool) {
        if self.frame_log_writer.is_none() {
            return;
        }
        let len = self.recent_frames.len();
        for i in 0..len {
            if self.recent_frames[i].logged {
                continue;
            }
            let ready = flush_all
                || self.recent_frames[i].gpu_ms.is_some()
                || (len - i > FRAME_LOG_LAG);
            if !ready {
                break;
            }
            let rec = self.recent_frames[i].clone();
            self.recent_frames[i].logged = true;
            self.write_log_row(&rec);
        }
        if flush_all {
            if let Some(w) = self.frame_log_writer.as_mut() {
                let _ = w.flush();
            }
        }
    }

    pub fn flush_log(&mut self) {
        self.drain_ready_log_rows(true);
    }

    pub fn rolling_fps(&self) -> f64 {
        if self.recent_fps_ts_ms.len() < 2 {
            return 0.0;
        }
        let first = *self.recent_fps_ts_ms.front().unwrap();
        let last = *self.recent_fps_ts_ms.back().unwrap();
        let span_s = (last - first) / 1000.0;
        if span_s <= 0.001 {
            return 0.0;
        }
        round4((self.recent_fps_ts_ms.len() - 1) as f64 / span_s)
    }

    pub fn copy_raw_snapshot(&self) -> RawMetricsSnapshot {
        RawMetricsSnapshot {
            capture_mode: self.capture_mode.clone(),
            syphon_name: self.syphon_name.clone(),
            osc_port: self.osc_port,
            width: self.width,
            height: self.height,
            frames_published: self.frames_published,
            total_frames_published: self.total_frames_published,
            rolling_fps: self.rolling_fps(),
            frames_dropped_ipc: self.ipc_dropped_uploads,
            frames_dropped_readback: self.readback_dropped,
            raf_frames_rendered: self.raf_frames_rendered,
            sck_non_complete: self.sck_non_complete,
            sck_diag: self.sck_diag,
            osc_packets: self.osc_packets,
            osc_messages: self.osc_messages,
            osc_messages_dropped: self.osc_messages_dropped,
            osc_queue_dropped: self.osc_queue_dropped,
            osc_take_calls: self.osc_take_calls,
            frame_intervals_ms: self.frame_intervals_ms.clone_samples(),
            publish_costs_ms: self.publish_costs_ms.clone_samples(),
            gpu_costs_ms: self.gpu_costs_ms.clone_samples(),
            ipc_read_ms: self.ipc_read_ms.clone_samples(),
            ipc_metal_ms: self.ipc_metal_ms.clone_samples(),
            ipc_encode_ms: self.ipc_encode_ms.clone_samples(),
            ipc_map_ms: self.ipc_map_ms.clone_samples(),
            ipc_queue_wait_ms: self.ipc_queue_wait_ms.clone_samples(),
            ipc_handler_ms: self.ipc_handler_ms.clone_samples(),
            ipc_roundtrip_ms: self.ipc_roundtrip_ms.clone_samples(),
            ipc_overhead_ms: self.ipc_overhead_ms.clone_samples(),
        }
    }

    pub fn try_cached_snapshot(&self, now_ms: f64) -> Option<HostStatsSnapshot> {
        let c = self.cached_dists.as_ref()?;
        if (now_ms - c.at_ms) >= DIST_CACHE_TTL_MS {
            return None;
        }
        Some(HostStatsSnapshot {
            capture_mode: self.capture_mode.clone(),
            syphon_name: self.syphon_name.clone(),
            osc_port: self.osc_port,
            width: self.width,
            height: self.height,
            frames_published: self.frames_published,
            total_frames_published: self.total_frames_published,
            rolling_fps: self.rolling_fps(),
            frames_dropped_ipc: self.ipc_dropped_uploads,
            frames_dropped_readback: self.readback_dropped,
            raf_frames_rendered: self.raf_frames_rendered,
            sck_non_complete: self.sck_non_complete,
            sck_diag: self.sck_diag,
            osc_packets: self.osc_packets,
            osc_messages: self.osc_messages,
            osc_messages_dropped: self.osc_messages_dropped,
            osc_queue_dropped: self.osc_queue_dropped,
            osc_take_calls: self.osc_take_calls,
            frame_interval_ms: c.frame_interval_ms.clone(),
            publish_cost_ms: c.publish_cost_ms.clone(),
            gpu_cost_ms: c.gpu_cost_ms.clone(),
            ipc_read_ms: c.ipc_read_ms.clone(),
            ipc_metal_ms: c.ipc_metal_ms.clone(),
            ipc_encode_ms: c.ipc_encode_ms.clone(),
            ipc_map_ms: c.ipc_map_ms.clone(),
            ipc_queue_wait_ms: c.ipc_queue_wait_ms.clone(),
            ipc_handler_ms: c.ipc_handler_ms.clone(),
            ipc_roundtrip_ms: c.ipc_roundtrip_ms.clone(),
            ipc_overhead_ms: c.ipc_overhead_ms.clone(),
        })
    }

    pub fn store_cached_dists(&mut self, now_ms: f64, snap: &HostStatsSnapshot) {
        self.cached_dists = Some(CachedDists {
            at_ms: now_ms,
            frame_interval_ms: snap.frame_interval_ms.clone(),
            publish_cost_ms: snap.publish_cost_ms.clone(),
            gpu_cost_ms: snap.gpu_cost_ms.clone(),
            ipc_read_ms: snap.ipc_read_ms.clone(),
            ipc_metal_ms: snap.ipc_metal_ms.clone(),
            ipc_encode_ms: snap.ipc_encode_ms.clone(),
            ipc_map_ms: snap.ipc_map_ms.clone(),
            ipc_queue_wait_ms: snap.ipc_queue_wait_ms.clone(),
            ipc_handler_ms: snap.ipc_handler_ms.clone(),
            ipc_roundtrip_ms: snap.ipc_roundtrip_ms.clone(),
            ipc_overhead_ms: snap.ipc_overhead_ms.clone(),
        });
    }

    pub fn snapshot(&self) -> HostStatsSnapshot {
        self.copy_raw_snapshot().into_snapshot()
    }

    pub fn write_stats_json(&mut self, path: &PathBuf) -> Result<(), String> {
        self.drain_ready_log_rows(false);
        if let Some(w) = self.frame_log_writer.as_mut() {
            let _ = w.flush();
        }
        if let Some(parent) = path.parent() {
            if !parent.as_os_str().is_empty() {
                std::fs::create_dir_all(parent)
                    .map_err(|e| format!("create stats dir: {e}"))?;
            }
        }
        let json = serde_json::to_string_pretty(&self.snapshot())
            .map_err(|e| format!("serialize stats: {e}"))?;
        let tmp = path.with_extension("json.tmp");
        std::fs::write(&tmp, format!("{json}\n"))
            .map_err(|e| format!("write tmp stats: {e}"))?;
        std::fs::rename(&tmp, path).map_err(|e| format!("rename stats: {e}"))?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn summarizes_percentiles() {
        let s = summarize(&[1.0, 2.0, 3.0, 4.0, 5.0, 100.0]).unwrap();
        assert_eq!(s.count, 6);
        assert_eq!(s.p50, 3.5);
        assert_eq!(s.max, 100.0);
        assert!(s.p99 > 90.0);
    }

    #[test]
    fn attributes_gpu_ms_to_exact_frame_id_including_early_and_out_of_order() {
        let mut m = MetricsCollector::new("sck", "THREE_TEST", 19201, 1920, 1080, None).unwrap();
        m.record_sck_frame(1, 100.0, 0.2, 0);
        m.record_gpu_complete(2, 0.44);
        m.record_sck_frame(2, 116.7, 0.25, 0);
        m.record_gpu_complete(1, 0.11);

        assert_eq!(m.recent_frames.len(), 2);
        assert_eq!(m.recent_frames[0].frame_id, 1);
        assert_eq!(m.recent_frames[0].gpu_ms, Some(0.11));
        assert_eq!(m.recent_frames[1].frame_id, 2);
        assert_eq!(m.recent_frames[1].gpu_ms, Some(0.44));
        let snap = m.snapshot();
        assert_eq!(snap.gpu_cost_ms.unwrap().count, 2);
    }

    #[test]
    fn rolling_rings_stay_bounded_over_long_runs() {
        let mut m = MetricsCollector::new("ipc", "THREE_TEST", 19201, 1920, 1080, None).unwrap();
        let total = (ROLLING_WINDOW as u64) * 4 + 123;
        for i in 1..=total {
            let ts = i as f64 * 16.6667;
            m.record_ipc_frame_stages(
                i,
                ts,
                IpcFrameStages {
                    read_ms: 1.0,
                    encode_ms: Some(0.4),
                    map_ms: Some(0.6),
                    queue_wait_ms: 0.05,
                    metal_ms: 0.8,
                    host_handler_ms: 0.9,
                    prev_total_ms: 4.5,
                    prev_ipc_roundtrip_ms: Some(3.0),
                    prev_ipc_overhead_ms: Some(2.1),
                    rendered: i,
                    dropped_ipc: 0,
                    dropped_readback: 0,
                },
            );
            m.record_gpu_complete(i, 0.15);
        }
        assert_eq!(m.frame_intervals_ms.len(), ROLLING_WINDOW);
        assert_eq!(m.gpu_costs_ms.len(), ROLLING_WINDOW);
        assert!(m.recent_frames.len() <= RECENT_FRAME_CAP);
        assert!(m.pending_gpu_ms.len() <= PENDING_GPU_CAP);

        let snap = m.snapshot();
        assert_eq!(snap.frames_published, total);
        assert_eq!(snap.total_frames_published, total);
        assert_eq!(snap.frame_interval_ms.unwrap().count, ROLLING_WINDOW);
        assert!((snap.rolling_fps - 60.0).abs() < 0.2);

        m.reset_for_generation("sck");
        let after = m.snapshot();
        assert_eq!(after.frames_published, 0);
        assert_eq!(after.total_frames_published, total);
        assert!(after.frame_interval_ms.is_none());
    }

    #[test]
    fn snapshot_reports_osc_queue_drops_and_takes() {
        let mut m = MetricsCollector::new("ipc", "THREE_TEST", 19201, 1920, 1080, None).unwrap();
        m.record_osc(4100, 1, 4);
        m.record_osc_take();
        let snap = m.snapshot();
        assert_eq!(snap.osc_packets, 1);
        assert_eq!(snap.osc_messages, 4100);
        assert_eq!(snap.osc_messages_dropped, 1);
        assert_eq!(snap.osc_queue_dropped, 4);
        assert_eq!(snap.osc_take_calls, 1);
    }
}
