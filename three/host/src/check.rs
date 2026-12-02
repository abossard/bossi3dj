use crate::contract::EnrichedRow;
use crate::osc::PageCommand;
use crate::preview::{
    compute_rgb_metrics_f32, compute_rgb_metrics_u8_vs_f32, RgbDeltaMetrics,
    BURST_PREVIEW_INTERVAL_MS, DEFAULT_PREVIEW_INTERVAL_MS, PREVIEW_BYTES, PREVIEW_H, PREVIEW_W,
};
use serde::Serialize;
use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::{Duration, Instant};

pub const IDLE_REPLICATES: usize = 3;
pub const BURST_WINDOW_MS: u64 = 420;
pub const AVG_FRAMES: usize = 4;
pub const MIN_QUIESCE_MS: u64 = 350;
pub const MAX_QUIESCE_MS: u64 = 6500;
pub const NOISE_FACTOR: f64 = 2.5;

// Absolute minimum floors (out of 255 for mad/tile/bias, 0..1 for changed_frac).
pub const MAD_MIN: f64 = 0.08;
pub const TILE_MIN: f64 = 0.60;
pub const CHANGED_FRAC_MIN: f64 = 0.0005;
pub const SIGNED_BIAS_MIN: f64 = 0.03;

const RATIO_EPS: (f64, f64, f64, f64) = (0.02, 0.15, 0.0002, 0.01);

#[derive(Debug, Clone, Serialize)]
pub struct CheckProgress {
    pub done: usize,
    pub total: usize,
    pub current: Option<String>,
}

#[derive(Debug, Clone, Default, Serialize)]
pub struct CheckCounts {
    pub effect: usize,
    pub no_effect: usize,
    pub kit_control: usize,
    pub error: usize,
}

#[derive(Debug, Clone, Serialize)]
pub struct CheckRowResult {
    pub address: String,
    pub name: String,
    pub label: String,
    pub kind: String,
    pub verdict: String,
    pub verified: bool,
    pub ratio: f64,
    pub winning_metric: Option<String>,
    pub winning_point: Option<String>,
    pub steady_peak: Option<RgbDeltaMetrics>,
    pub burst_peak: Option<RgbDeltaMetrics>,
    pub hits_delta: Option<u64>,
    pub quiesce_ms: u64,
    pub note: String,
}

#[derive(Debug, Clone, Serialize)]
pub struct CheckReport {
    pub state: String,
    pub scene: Option<String>,
    pub generation: u64,
    pub started_unix_s: Option<f64>,
    pub finished_unix_s: Option<f64>,
    pub duration_s: Option<f64>,
    pub idle_replicates: usize,
    pub idle_floor_steady: Option<RgbDeltaMetrics>,
    pub idle_floor_burst: Option<RgbDeltaMetrics>,
    pub progress: CheckProgress,
    pub counts: CheckCounts,
    pub rows: Vec<CheckRowResult>,
    pub restored: Option<bool>,
    pub error: Option<String>,
}

impl Default for CheckReport {
    fn default() -> Self {
        Self {
            state: "idle".to_string(),
            scene: None,
            generation: 0,
            started_unix_s: None,
            finished_unix_s: None,
            duration_s: None,
            idle_replicates: 0,
            idle_floor_steady: None,
            idle_floor_burst: None,
            progress: CheckProgress {
                done: 0,
                total: 0,
                current: None,
            },
            counts: CheckCounts::default(),
            rows: Vec::new(),
            restored: None,
            error: None,
        }
    }
}

#[derive(Debug, Clone, Serialize)]
pub struct CheckSummary {
    pub state: String,
    pub progress: CheckProgress,
    pub counts: CheckCounts,
}

impl CheckReport {
    pub fn summary(&self) -> CheckSummary {
        CheckSummary {
            state: self.state.clone(),
            progress: self.progress.clone(),
            counts: self.counts.clone(),
        }
    }
}

/// Pure threshold and ratio evaluation against a matched-interval idle floor.
pub fn evaluate_against_floor(
    delta: RgbDeltaMetrics,
    floor: RgbDeltaMetrics,
) -> (bool, f64, &'static str) {
    let entries = [
        ("mad", delta.mad, floor.mad, MAD_MIN, RATIO_EPS.0),
        (
            "max_tile_delta",
            delta.max_tile_delta,
            floor.max_tile_delta,
            TILE_MIN,
            RATIO_EPS.1,
        ),
        (
            "changed_frac",
            delta.changed_frac,
            floor.changed_frac,
            CHANGED_FRAC_MIN,
            RATIO_EPS.2,
        ),
        (
            "max_signed_bias",
            delta.max_signed_bias,
            floor.max_signed_bias,
            SIGNED_BIAS_MIN,
            RATIO_EPS.3,
        ),
    ];

    let mut clears = false;
    let mut best_ratio = 0.0f64;
    let mut best_metric = "mad";

    for (name, val, fl, min_abs, eps) in entries {
        let thresh = min_abs.max(NOISE_FACTOR * fl);
        if val >= thresh {
            clears = true;
        }
        let r = val / fl.max(eps);
        if r > best_ratio {
            best_ratio = r;
            best_metric = name;
        }
    }
    (clears, (best_ratio * 100.0).round() / 100.0, best_metric)
}

/// Quadrature points for float controls, ordered so:
/// 1) 0.0 -> 1.0 fires rising-edge impulsive controls (strobe) at full amplitude,
/// 2) 0.25 -> 0.75 hits opposing peaks of sin(hue * 2*pi) and crosses 0.58 collapse yield,
/// 3) 0.5 checks midpoint before returning to default.
pub fn float_quadrature_points(min: f64, max: f64) -> Vec<f64> {
    let span = max - min;
    [0.0, 1.0, 0.25, 0.75, 0.5]
        .iter()
        .map(|&u| ((min + u * span) * 10000.0).round() / 10000.0)
        .collect()
}

/// Discrete integer test points covering low indices (0..=4), midpoint, and max.
pub fn int_test_points(min: f64, max: f64) -> Vec<f64> {
    let lo = min.round() as i64;
    let hi = max.round() as i64;
    let mut pts: Vec<i64> = Vec::new();
    for v in lo..=hi.min(lo + 4) {
        pts.push(v);
    }
    let mid = (lo + hi) / 2;
    if !pts.contains(&mid) {
        pts.push(mid);
    }
    if !pts.contains(&hi) {
        pts.push(hi);
    }
    pts.into_iter().map(|v| v as f64).collect()
}

/// Snapshot of a row's prior state before Check all runs, used to restore cleanly afterwards.
#[derive(Debug, Clone)]
pub struct PriorRowState {
    pub value: f64,
    pub held: bool,
    pub kind: String,
    pub default_val: f64,
}

#[derive(Debug, Clone)]
pub struct PriorSlotSnapshot {
    pub rows: HashMap<String, PriorRowState>,
    pub sim_on: bool,
    pub sim_bpm: f64,
    pub sim_shock_every: u32,
}

/// Minimal host bridge trait so Check all stays decoupled from Tauri internals.
pub trait CheckHostBridge: Send + Sync + 'static {
    fn current_generation(&self) -> u64;
    fn monotonic_ms(&self) -> f64;
    fn unix_secs(&self) -> f64;
    fn renew_preview_lease(&self, now_ms: f64);
    fn set_preview_interval_ms(&self, interval_ms: u64);
    fn grab_preview(&self, expected_gen: u64) -> Option<(u64, Vec<u8>)>;
    fn push_page_cmd(&self, cmd: PageCommand);
    fn read_row_value(&self, addr: &str) -> Option<(f64, String, bool, Option<f64>, Option<u64>)>;
    fn set_sim_paused(&self, paused: bool, restore_cfg: Option<(bool, f64, u32)>);
    fn update_report(&self, report: CheckReport);
    fn mark_finished(&self);
}

struct RestoreGuard<B: CheckHostBridge> {
    bridge: Arc<B>,
    generation: u64,
    prior: PriorSlotSnapshot,
    restored: bool,
}

impl<B: CheckHostBridge> RestoreGuard<B> {
    fn restore_now(&mut self) -> bool {
        if self.restored {
            return true;
        }
        self.restored = true;
        self.bridge
            .set_preview_interval_ms(DEFAULT_PREVIEW_INTERVAL_MS);
        if self.bridge.current_generation() != self.generation {
            return false;
        }
        let now = self.bridge.monotonic_ms();
        // Reset all rows first, then re-apply prior held/custom values and sim config.
        self.bridge.push_page_cmd(PageCommand::Defaults { rx_ms: now });
        for (addr, st) in &self.prior.rows {
            if st.kind == "trigger" {
                continue;
            }
            if st.held {
                self.bridge.push_page_cmd(PageCommand::Set {
                    addr: addr.clone(),
                    value: st.value,
                    hold: Some(true),
                    rx_ms: now,
                });
            } else if (st.value - st.default_val).abs() > 1e-5 {
                self.bridge.push_page_cmd(PageCommand::Set {
                    addr: addr.clone(),
                    value: st.value,
                    hold: Some(false),
                    rx_ms: now,
                });
                self.bridge.push_page_cmd(PageCommand::Hold {
                    addr: Some(addr.clone()),
                    on: false,
                    rx_ms: now,
                });
            }
        }
        self.bridge.set_sim_paused(
            false,
            Some((self.prior.sim_on, self.prior.sim_bpm, self.prior.sim_shock_every)),
        );
        true
    }
}

impl<B: CheckHostBridge> Drop for RestoreGuard<B> {
    fn drop(&mut self) {
        let _ = self.restore_now();
        self.bridge.mark_finished();
    }
}

fn check_aborted<B: CheckHostBridge>(
    bridge: &B,
    generation: u64,
    abort: &AtomicBool,
) -> Result<(), &'static str> {
    if abort.load(Ordering::Relaxed) {
        return Err("aborted");
    }
    if bridge.current_generation() != generation {
        return Err("generation_changed");
    }
    Ok(())
}

fn sleep_checked<B: CheckHostBridge>(
    bridge: &B,
    generation: u64,
    abort: &AtomicBool,
    ms: u64,
) -> Result<(), &'static str> {
    let deadline = Instant::now() + Duration::from_millis(ms);
    while Instant::now() < deadline {
        check_aborted(bridge, generation, abort)?;
        bridge.renew_preview_lease(bridge.monotonic_ms());
        let rem = deadline.saturating_duration_since(Instant::now());
        std::thread::sleep(rem.min(Duration::from_millis(25)));
    }
    Ok(())
}

/// Captures `n` distinct frames and returns their f32 RGB average (0..255).
fn capture_average_frame<B: CheckHostBridge>(
    bridge: &B,
    generation: u64,
    abort: &AtomicBool,
    n: usize,
    timeout_ms: u64,
) -> Result<Vec<f32>, String> {
    let mut acc = vec![0.0f32; PREVIEW_BYTES];
    let mut got = 0usize;
    let mut last_seq = bridge
        .grab_preview(generation)
        .map(|(s, _)| s)
        .unwrap_or(0);
    let deadline = Instant::now() + Duration::from_millis(timeout_ms);

    while got < n {
        check_aborted(bridge, generation, abort).map_err(|s| s.to_string())?;
        bridge.renew_preview_lease(bridge.monotonic_ms());
        if Instant::now() >= deadline {
            if got > 0 {
                break;
            }
            return Err("timed out waiting for preview frames".to_string());
        }
        if let Some((seq, rgb)) = bridge.grab_preview(generation) {
            if seq != last_seq && rgb.len() == PREVIEW_BYTES {
                last_seq = seq;
                for i in 0..PREVIEW_BYTES {
                    acc[i] += rgb[i] as f32;
                }
                got += 1;
                continue;
            }
        }
        std::thread::sleep(Duration::from_millis(8));
    }

    let inv = 1.0f32 / (got.max(1) as f32);
    for v in &mut acc {
        *v *= inv;
    }
    Ok(acc)
}

/// Captures distinct frames across `window_ms` at high rate and returns the peak delta vs `baseline`.
fn capture_burst_peak<B: CheckHostBridge>(
    bridge: &B,
    generation: u64,
    abort: &AtomicBool,
    baseline: &[f32],
    window_ms: u64,
) -> Result<RgbDeltaMetrics, String> {
    let mut peak = RgbDeltaMetrics::default();
    let mut last_seq = bridge
        .grab_preview(generation)
        .map(|(s, _)| s)
        .unwrap_or(0);
    let deadline = Instant::now() + Duration::from_millis(window_ms);

    while Instant::now() < deadline {
        check_aborted(bridge, generation, abort).map_err(|s| s.to_string())?;
        bridge.renew_preview_lease(bridge.monotonic_ms());
        if let Some((seq, rgb)) = bridge.grab_preview(generation) {
            if seq != last_seq && rgb.len() == PREVIEW_BYTES {
                last_seq = seq;
                let m = compute_rgb_metrics_u8_vs_f32(baseline, &rgb, PREVIEW_W, PREVIEW_H);
                peak = peak.componentwise_max(m);
            }
        }
        std::thread::sleep(Duration::from_millis(6));
    }
    Ok(peak)
}

/// Adaptively waits until frame-to-frame motion calms back down to idle floor (handles 2-5 s calving tails).
fn quiesce_to_idle<B: CheckHostBridge>(
    bridge: &B,
    generation: u64,
    abort: &AtomicBool,
    idle_floor: RgbDeltaMetrics,
    min_ms: u64,
    max_ms: u64,
) -> Result<u64, String> {
    let t0 = Instant::now();
    sleep_checked(bridge, generation, abort, min_ms).map_err(|s| s.to_string())?;
    let mut prev = capture_average_frame(bridge, generation, abort, 2, 2000)?;
    while (t0.elapsed().as_millis() as u64) < max_ms {
        sleep_checked(bridge, generation, abort, 300).map_err(|s| s.to_string())?;
        let next = capture_average_frame(bridge, generation, abort, 2, 2000)?;
        let d = compute_rgb_metrics_f32(&prev, &next, PREVIEW_W, PREVIEW_H);
        let calm = d.mad <= (idle_floor.mad * 1.6).max(MAD_MIN * 1.2)
            && d.max_tile_delta <= (idle_floor.max_tile_delta * 1.6).max(TILE_MIN * 1.2)
            && d.changed_frac <= (idle_floor.changed_frac * 1.8).max(CHANGED_FRAC_MIN * 2.0);
        if calm {
            break;
        }
        prev = next;
    }
    Ok(t0.elapsed().as_millis() as u64)
}

/// Behaviorally verifies kit-only /vj/takeover without expecting pixel movement.
fn verify_takeover_control<B: CheckHostBridge>(
    bridge: &B,
    generation: u64,
    abort: &AtomicBool,
    row: &EnrichedRow,
    probe: Option<(&str, f64)>,
) -> Result<CheckRowResult, String> {
    let now = bridge.monotonic_ms();
    bridge.push_page_cmd(PageCommand::Set {
        addr: row.address.clone(),
        value: 0.5,
        hold: Some(true),
        rx_ms: now,
    });
    sleep_checked(bridge, generation, abort, 220).map_err(|s| s.to_string())?;
    let val_mid = bridge.read_row_value(&row.address).map(|t| t.0);

    let mut rem_long_ok = true;
    let mut rem_short_ok = true;
    if let Some((p_addr, p_default)) = probe {
        // Touch probe row at its exact default value so visuals never shift while testing Takeover.
        let t1 = bridge.monotonic_ms();
        bridge.push_page_cmd(PageCommand::Hold {
            addr: Some(p_addr.to_string()),
            on: false,
            rx_ms: t1,
        });
        bridge.push_page_cmd(PageCommand::Set {
            addr: p_addr.to_string(),
            value: p_default,
            hold: Some(false),
            rx_ms: t1,
        });
        sleep_checked(bridge, generation, abort, 220).map_err(|s| s.to_string())?;
        if let Some((_, _, _, Some(rem1), _)) = bridge.read_row_value(p_addr) {
            rem_long_ok = rem1 > 20.0 && rem1 <= 30.5;
        }
        let t2 = bridge.monotonic_ms();
        bridge.push_page_cmd(PageCommand::Set {
            addr: row.address.clone(),
            value: 0.1,
            hold: Some(true),
            rx_ms: t2,
        });
        sleep_checked(bridge, generation, abort, 220).map_err(|s| s.to_string())?;
        if let Some((_, _, _, Some(rem2), _)) = bridge.read_row_value(p_addr) {
            rem_short_ok = rem2 <= 6.5;
        }
        let t3 = bridge.monotonic_ms();
        bridge.push_page_cmd(PageCommand::Set {
            addr: p_addr.to_string(),
            value: p_default,
            hold: Some(true),
            rx_ms: t3,
        });
    }

    // Restore takeover to default.
    bridge.push_page_cmd(PageCommand::Set {
        addr: row.address.clone(),
        value: row.default,
        hold: Some(true),
        rx_ms: bridge.monotonic_ms(),
    });
    sleep_checked(bridge, generation, abort, 220).map_err(|s| s.to_string())?;

    let applied_ok = val_mid.map(|v| (v - 0.5).abs() < 1e-3).unwrap_or(false);
    let verified = applied_ok && rem_long_ok && rem_short_ok;
    Ok(CheckRowResult {
        address: row.address.clone(),
        name: row.name.clone(),
        label: row.label.clone(),
        kind: row.kind.clone(),
        verdict: "kit_control".to_string(),
        verified,
        ratio: 0.0,
        winning_metric: None,
        winning_point: None,
        steady_peak: None,
        burst_peak: None,
        hits_delta: None,
        quiesce_ms: 0,
        note: if verified {
            "kit-only meta-control: takeover timer tracks /vj/takeover (verified behaviorally)".to_string()
        } else {
            format!(
                "kit-only meta-control behavioral check incomplete (applied={applied_ok}, long={rem_long_ok}, short={rem_short_ok})"
            )
        },
    })
}

pub fn run_check_all<B: CheckHostBridge>(
    bridge: Arc<B>,
    scene_name: String,
    generation: u64,
    rows: Vec<EnrichedRow>,
    prior: PriorSlotSnapshot,
    abort: Arc<AtomicBool>,
) {
    let started = bridge.unix_secs();
    let t_wall = Instant::now();
    let mut report = CheckReport {
        state: "running".to_string(),
        scene: Some(scene_name),
        generation,
        started_unix_s: Some(started),
        progress: CheckProgress {
            done: 0,
            total: rows.len(),
            current: Some("calibrating idle noise floor".to_string()),
        },
        ..CheckReport::default()
    };
    bridge.update_report(report.clone());

    let mut guard = RestoreGuard {
        bridge: Arc::clone(&bridge),
        generation,
        prior,
        restored: false,
    };

    let outcome: Result<(), String> = (|| {
        bridge.set_sim_paused(true, None);
        bridge.set_preview_interval_ms(BURST_PREVIEW_INTERVAL_MS);
        bridge.renew_preview_lease(bridge.monotonic_ms());

        // Set all rows to defaults and hold them so ambient UDP OSC cannot interfere.
        let t0 = bridge.monotonic_ms();
        bridge.push_page_cmd(PageCommand::Defaults { rx_ms: t0 });
        bridge.push_page_cmd(PageCommand::Hold {
            addr: None,
            on: true,
            rx_ms: t0,
        });
        sleep_checked(&*bridge, generation, &abort, 500).map_err(|s| s.to_string())?;

        // Measure matched-interval idle noise across >= 3 paired gaps (steady + burst).
        let mut floor_steady = RgbDeltaMetrics::default();
        let mut floor_burst = RgbDeltaMetrics::default();
        for _ in 0..IDLE_REPLICATES {
            let a = capture_average_frame(&*bridge, generation, &abort, AVG_FRAMES, 4000)?;
            let burst =
                capture_burst_peak(&*bridge, generation, &abort, &a, BURST_WINDOW_MS)?;
            floor_burst = floor_burst.componentwise_max(burst);
            let b = capture_average_frame(&*bridge, generation, &abort, AVG_FRAMES, 4000)?;
            let steady = compute_rgb_metrics_f32(&a, &b, PREVIEW_W, PREVIEW_H);
            floor_steady = floor_steady.componentwise_max(steady);
        }
        report.idle_replicates = IDLE_REPLICATES;
        report.idle_floor_steady = Some(floor_steady.rounded());
        report.idle_floor_burst = Some(floor_burst.rounded());
        bridge.update_report(report.clone());

        let non_trigger_probe = rows
            .iter()
            .find(|r| !r.kit_only && r.kind != "trigger")
            .map(|r| (r.address.clone(), r.default));

        for (idx, row) in rows.iter().enumerate() {
            check_aborted(&*bridge, generation, &abort).map_err(|s| s.to_string())?;
            report.progress = CheckProgress {
                done: idx,
                total: rows.len(),
                current: Some(row.address.clone()),
            };
            bridge.update_report(report.clone());

            let row_res = if row.kit_only {
                verify_takeover_control(
                    &*bridge,
                    generation,
                    &abort,
                    row,
                    non_trigger_probe.as_ref().map(|(a, d)| (a.as_str(), *d)),
                )?
            } else if row.kind == "trigger" {
                sweep_trigger_row(
                    &*bridge,
                    generation,
                    &abort,
                    row,
                    floor_steady,
                    floor_burst,
                )?
            } else {
                sweep_continuous_or_int_row(
                    &*bridge,
                    generation,
                    &abort,
                    row,
                    floor_steady,
                    floor_burst,
                )?
            };

            match row_res.verdict.as_str() {
                "effect" => report.counts.effect += 1,
                "no_effect" => report.counts.no_effect += 1,
                "kit_control" => report.counts.kit_control += 1,
                _ => report.counts.error += 1,
            }
            report.rows.push(row_res);
            report.progress.done = idx + 1;
            bridge.update_report(report.clone());
        }
        Ok(())
    })();

    let restored = guard.restore_now();
    report.restored = Some(restored);
    report.progress.current = None;
    report.finished_unix_s = Some(bridge.unix_secs());
    report.duration_s = Some((t_wall.elapsed().as_secs_f64() * 100.0).round() / 100.0);

    match outcome {
        Ok(()) => {
            report.state = "done".to_string();
        }
        Err(ref msg) if msg == "aborted" || msg == "generation_changed" => {
            report.state = "aborted".to_string();
            report.error = Some(msg.clone());
        }
        Err(msg) => {
            report.state = "failed".to_string();
            report.error = Some(msg);
        }
    }
    bridge.update_report(report);
}

fn sweep_trigger_row<B: CheckHostBridge>(
    bridge: &B,
    generation: u64,
    abort: &AtomicBool,
    row: &EnrichedRow,
    floor_steady: RgbDeltaMetrics,
    floor_burst: RgbDeltaMetrics,
) -> Result<CheckRowResult, String> {
    let hits_before = bridge
        .read_row_value(&row.address)
        .and_then(|t| t.4)
        .unwrap_or(0);

    let baseline = capture_average_frame(bridge, generation, abort, AVG_FRAMES, 4000)?;
    let fire_strength = if row.max >= 1.0 { 1.0 } else { row.max.max(0.6) };
    bridge.push_page_cmd(PageCommand::Fire {
        addr: row.address.clone(),
        strength: fire_strength,
        rx_ms: bridge.monotonic_ms(),
    });

    let burst = capture_burst_peak(bridge, generation, abort, &baseline, BURST_WINDOW_MS)?;
    let steady_frame = capture_average_frame(bridge, generation, abort, AVG_FRAMES, 4000)?;
    let steady = compute_rgb_metrics_f32(&baseline, &steady_frame, PREVIEW_W, PREVIEW_H);

    // Wait briefly so 10 Hz kit report reflects hits_total.
    sleep_checked(bridge, generation, abort, 130).map_err(|s| s.to_string())?;
    let hits_after = bridge
        .read_row_value(&row.address)
        .and_then(|t| t.4)
        .unwrap_or(hits_before);
    let hits_delta = hits_after.saturating_sub(hits_before);

    let quiesce_ms = quiesce_to_idle(
        bridge,
        generation,
        abort,
        floor_steady,
        MIN_QUIESCE_MS,
        MAX_QUIESCE_MS,
    )?;

    let (cl_s, r_s, m_s) = evaluate_against_floor(steady, floor_steady);
    let (cl_b, r_b, m_b) = evaluate_against_floor(burst, floor_burst);
    let clears = cl_s || cl_b;
    let (best_ratio, best_metric, win_pt) = if r_b >= r_s {
        (r_b, m_b, format!("fire({fire_strength:.2}) burst"))
    } else {
        (r_s, m_s, format!("fire({fire_strength:.2}) steady"))
    };

    Ok(CheckRowResult {
        address: row.address.clone(),
        name: row.name.clone(),
        label: row.label.clone(),
        kind: row.kind.clone(),
        verdict: if clears { "effect" } else { "no_effect" }.to_string(),
        verified: clears && hits_delta >= 1,
        ratio: best_ratio,
        winning_metric: Some(best_metric.to_string()),
        winning_point: Some(win_pt),
        steady_peak: Some(steady.rounded()),
        burst_peak: Some(burst.rounded()),
        hits_delta: Some(hits_delta),
        quiesce_ms,
        note: if clears {
            format!("trigger fired (hits +{hits_delta}), {best_metric} {best_ratio:.2}x floor")
        } else {
            format!("trigger fired (hits +{hits_delta}), below noise floor (max {best_ratio:.2}x)")
        },
    })
}

fn sweep_continuous_or_int_row<B: CheckHostBridge>(
    bridge: &B,
    generation: u64,
    abort: &AtomicBool,
    row: &EnrichedRow,
    floor_steady: RgbDeltaMetrics,
    floor_burst: RgbDeltaMetrics,
) -> Result<CheckRowResult, String> {
    let points = if row.kind == "int" {
        int_test_points(row.min, row.max)
    } else {
        float_quadrature_points(row.min, row.max)
    };

    let mut prev_frame = capture_average_frame(bridge, generation, abort, AVG_FRAMES, 4000)?;
    let mut best_steady = RgbDeltaMetrics::default();
    let mut best_burst = RgbDeltaMetrics::default();
    let mut any_clears = false;
    let mut best_ratio = 0.0f64;
    let mut best_metric = "mad";
    let mut best_point = String::new();

    for &pt in &points {
        bridge.push_page_cmd(PageCommand::Set {
            addr: row.address.clone(),
            value: pt,
            hold: Some(true),
            rx_ms: bridge.monotonic_ms(),
        });
        let burst = capture_burst_peak(bridge, generation, abort, &prev_frame, BURST_WINDOW_MS)?;
        let next_frame = capture_average_frame(bridge, generation, abort, AVG_FRAMES, 4000)?;
        let steady = compute_rgb_metrics_f32(&prev_frame, &next_frame, PREVIEW_W, PREVIEW_H);

        best_steady = best_steady.componentwise_max(steady);
        best_burst = best_burst.componentwise_max(burst);

        let (cl_s, r_s, m_s) = evaluate_against_floor(steady, floor_steady);
        let (cl_b, r_b, m_b) = evaluate_against_floor(burst, floor_burst);
        if cl_s || cl_b {
            any_clears = true;
        }
        if r_s >= best_ratio {
            best_ratio = r_s;
            best_metric = m_s;
            best_point = format!("{pt:.2} (steady)");
        }
        if r_b >= best_ratio {
            best_ratio = r_b;
            best_metric = m_b;
            best_point = format!("{pt:.2} (burst)");
        }

        prev_frame = next_frame;
    }

    // Return row to default and adaptively quiesce back to idle motion.
    bridge.push_page_cmd(PageCommand::Set {
        addr: row.address.clone(),
        value: row.default,
        hold: Some(true),
        rx_ms: bridge.monotonic_ms(),
    });
    let quiesce_ms = quiesce_to_idle(
        bridge,
        generation,
        abort,
        floor_steady,
        MIN_QUIESCE_MS,
        MAX_QUIESCE_MS,
    )?;

    Ok(CheckRowResult {
        address: row.address.clone(),
        name: row.name.clone(),
        label: row.label.clone(),
        kind: row.kind.clone(),
        verdict: if any_clears { "effect" } else { "no_effect" }.to_string(),
        verified: any_clears,
        ratio: best_ratio,
        winning_metric: Some(best_metric.to_string()),
        winning_point: if best_point.is_empty() {
            None
        } else {
            Some(best_point.clone())
        },
        steady_peak: Some(best_steady.rounded()),
        burst_peak: Some(best_burst.rounded()),
        hits_delta: None,
        quiesce_ms,
        note: if any_clears {
            format!("{best_metric} {best_ratio:.2}x floor at {best_point}")
        } else {
            format!("below noise floor across {} points (max {best_ratio:.2}x)", points.len())
        },
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quadrature_points_hit_hue_sin_peaks_and_collapse_yield() {
        let pts = float_quadrature_points(0.0, 1.0);
        assert_eq!(pts, vec![0.0, 1.0, 0.25, 0.75, 0.5]);
        assert_eq!(int_test_points(0.0, 11.0), vec![0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 11.0]);
    }

    #[test]
    fn evaluate_against_floor_uses_all_four_metrics() {
        let floor = RgbDeltaMetrics {
            mad: 0.2,
            max_tile_delta: 2.0,
            changed_frac: 0.005,
            max_signed_bias: 0.05,
        };
        // Noise within floor fails.
        let noise = RgbDeltaMetrics {
            mad: 0.3,
            max_tile_delta: 3.0,
            changed_frac: 0.008,
            max_signed_bias: 0.08,
        };
        assert!(!evaluate_against_floor(noise, floor).0);

        // Localized tile spike clears even when whole-frame MAD is tiny.
        let tile_hit = RgbDeltaMetrics {
            mad: 0.25,
            max_tile_delta: 9.0,
            changed_frac: 0.006,
            max_signed_bias: 0.05,
        };
        let (ok, ratio, metric) = evaluate_against_floor(tile_hit, floor);
        assert!(ok);
        assert_eq!(metric, "max_tile_delta");
        assert!(ratio >= 4.0);

        // Subtle signed tint shift clears via max_signed_bias.
        let bias_hit = RgbDeltaMetrics {
            mad: 0.25,
            max_tile_delta: 2.2,
            changed_frac: 0.005,
            max_signed_bias: 0.30,
        };
        let (ok2, _, metric2) = evaluate_against_floor(bias_hit, floor);
        assert!(ok2);
        assert_eq!(metric2, "max_signed_bias");
    }
}
