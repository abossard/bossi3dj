use serde::Serialize;
use std::collections::HashMap;
use std::fs::{File, OpenOptions};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

const FRAME_LOG_LAG: usize = 8;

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
    pub frames_dropped_ipc: u64,
    pub raf_frames_rendered: u64,
    pub sck_non_complete: u64,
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

pub struct MetricsCollector {
    capture_mode: String,
    syphon_name: String,
    osc_port: u16,
    width: u32,
    height: u32,
    last_frame_ts_ms: Option<f64>,
    frames_published: u64,
    ipc_dropped_uploads: u64,
    raf_frames_rendered: u64,
    sck_non_complete: u64,
    osc_packets: u64,
    osc_messages: u64,
    osc_messages_dropped: u64,
    osc_queue_dropped: u64,
    osc_take_calls: u64,
    frames: Vec<FrameRecord>,
    frame_index: HashMap<u64, usize>,
    pending_gpu_ms: HashMap<u64, f64>,
    logged_cursor: usize,
    frame_intervals_ms: Vec<f64>,
    publish_costs_ms: Vec<f64>,
    ipc_read_ms: Vec<f64>,
    ipc_metal_ms: Vec<f64>,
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
            ipc_dropped_uploads: 0,
            raf_frames_rendered: 0,
            sck_non_complete: 0,
            osc_packets: 0,
            osc_messages: 0,
            osc_messages_dropped: 0,
            osc_queue_dropped: 0,
            osc_take_calls: 0,
            frames: Vec::with_capacity(8192),
            frame_index: HashMap::with_capacity(8192),
            pending_gpu_ms: HashMap::new(),
            logged_cursor: 0,
            frame_intervals_ms: Vec::with_capacity(8192),
            publish_costs_ms: Vec::with_capacity(8192),
            ipc_read_ms: Vec::with_capacity(8192),
            ipc_metal_ms: Vec::with_capacity(8192),
            frame_log_writer,
        })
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

    pub fn record_gpu_complete(&mut self, frame_id: u64, gpu_ms: f64) {
        if gpu_ms < 0.0 || !gpu_ms.is_finite() {
            return;
        }
        if let Some(&idx) = self.frame_index.get(&frame_id) {
            self.frames[idx].gpu_ms = Some(gpu_ms);
        } else {
            // Completion handler can race slightly ahead of record_sck_frame / record_ipc_frame.
            self.pending_gpu_ms.insert(frame_id, gpu_ms);
        }
        self.drain_ready_log_rows(false);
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
        self.frames_published += 1;
        self.sck_non_complete = non_complete;
        if let Some(dt) = interval {
            if dt >= 0.0 {
                self.frame_intervals_ms.push(dt);
            }
        }
        self.publish_costs_ms.push(publish_ms);
        let early_gpu = self.pending_gpu_ms.remove(&frame_id);
        let idx = self.frames.len();
        self.frames.push(FrameRecord {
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
        });
        self.frame_index.insert(frame_id, idx);
        self.drain_ready_log_rows(false);
    }

    pub fn record_ipc_frame(
        &mut self,
        frame_id: u64,
        timestamp_ms: f64,
        read_ms: f64,
        metal_ms: f64,
        prev_total_extract_ms: f64,
        rendered: u64,
        dropped_uploads: u64,
    ) {
        let interval = self.last_frame_ts_ms.map(|prev| timestamp_ms - prev);
        self.last_frame_ts_ms = Some(timestamp_ms);
        self.frames_published += 1;
        self.raf_frames_rendered = rendered;
        self.ipc_dropped_uploads = dropped_uploads;
        if let Some(dt) = interval {
            if dt >= 0.0 {
                self.frame_intervals_ms.push(dt);
            }
        }
        self.ipc_read_ms.push(read_ms);
        self.ipc_metal_ms.push(metal_ms);
        let recorded_total = if prev_total_extract_ms >= 0.0 {
            self.publish_costs_ms.push(prev_total_extract_ms);
            prev_total_extract_ms
        } else {
            read_ms + metal_ms
        };
        let early_gpu = self.pending_gpu_ms.remove(&frame_id);
        let idx = self.frames.len();
        self.frames.push(FrameRecord {
            frame_id,
            unix_ms: unix_ms(),
            mono_ms: timestamp_ms,
            interval_ms: interval.unwrap_or(0.0),
            publish_ms: recorded_total,
            gpu_ms: early_gpu,
            read_ms,
            metal_ms,
            raf_rendered: self.raf_frames_rendered,
            ipc_dropped: self.ipc_dropped_uploads,
        });
        self.frame_index.insert(frame_id, idx);
        self.drain_ready_log_rows(false);
    }

    fn drain_ready_log_rows(&mut self, flush_all: bool) {
        let Some(w) = self.frame_log_writer.as_mut() else {
            return;
        };
        while self.logged_cursor < self.frames.len() {
            let rec = &self.frames[self.logged_cursor];
            let ready = flush_all
                || rec.gpu_ms.is_some()
                || (self.frames.len() - self.logged_cursor > FRAME_LOG_LAG);
            if !ready {
                break;
            }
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
            self.logged_cursor += 1;
            if self.logged_cursor % 60 == 0 {
                let _ = w.flush();
            }
        }
        if flush_all {
            let _ = w.flush();
        }
    }

    pub fn flush_log(&mut self) {
        self.drain_ready_log_rows(true);
    }

    pub fn snapshot(&self) -> HostStatsSnapshot {
        let gpu_samples: Vec<f64> = self.frames.iter().filter_map(|f| f.gpu_ms).collect();
        HostStatsSnapshot {
            capture_mode: self.capture_mode.clone(),
            syphon_name: self.syphon_name.clone(),
            osc_port: self.osc_port,
            width: self.width,
            height: self.height,
            frames_published: self.frames_published,
            frames_dropped_ipc: self.ipc_dropped_uploads,
            raf_frames_rendered: self.raf_frames_rendered,
            sck_non_complete: self.sck_non_complete,
            osc_packets: self.osc_packets,
            osc_messages: self.osc_messages,
            osc_messages_dropped: self.osc_messages_dropped,
            osc_queue_dropped: self.osc_queue_dropped,
            osc_take_calls: self.osc_take_calls,
            frame_interval_ms: summarize(&self.frame_intervals_ms),
            publish_cost_ms: summarize(&self.publish_costs_ms),
            gpu_cost_ms: summarize(&gpu_samples),
            ipc_read_ms: summarize(&self.ipc_read_ms),
            ipc_metal_ms: summarize(&self.ipc_metal_ms),
        }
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
        // Frame 1 submitted, then frame 2 completes early before record_sck_frame(2).
        m.record_sck_frame(1, 100.0, 0.2, 0);
        m.record_gpu_complete(2, 0.44);
        m.record_sck_frame(2, 116.7, 0.25, 0);
        m.record_gpu_complete(1, 0.11);

        assert_eq!(m.frames.len(), 2);
        assert_eq!(m.frames[0].frame_id, 1);
        assert_eq!(m.frames[0].gpu_ms, Some(0.11));
        assert_eq!(m.frames[1].frame_id, 2);
        assert_eq!(m.frames[1].gpu_ms, Some(0.44));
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
