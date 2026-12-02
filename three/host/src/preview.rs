use crate::syphon::{FrameSpec, Orientation, PixelFormat};
use serde::Serialize;
use std::collections::VecDeque;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Mutex;

/// Exact 16:9 preview resolution: 4x4 stride of 1920x1080, 16x9 tiles of 30x30 px,
/// and 480 * 3 = 1440 bytes/row (4-byte aligned for zero BMP row padding).
pub const PREVIEW_W: u32 = 480;
pub const PREVIEW_H: u32 = 270;
pub const PREVIEW_BYTES: usize = (PREVIEW_W as usize) * (PREVIEW_H as usize) * 3;
pub const TILE_COLS: usize = 16;
pub const TILE_ROWS: usize = 9;
pub const DEFAULT_PREVIEW_INTERVAL_MS: u64 = 100; // 10 Hz for live page preview
pub const BURST_PREVIEW_INTERVAL_MS: u64 = 14;    // ~60 Hz during Check all burst capture
pub const DEMAND_LEASE_MS: u64 = 2000;            // 2 s demand lease
pub const IGN_DITHER_THRESH: f32 = 6.0;           // above 1-2 LSB IGN dither (of 255)

#[derive(Debug, Clone)]
pub struct PreviewFrameSnapshot {
    pub width: u32,
    pub height: u32,
    pub seq: u64,
    pub generation: u64,
    pub rgb: Vec<u8>,
}

struct PreviewFrameBuf {
    width: u32,
    height: u32,
    seq: u64,
    generation: u64,
    captured_ms: f64,
    rgb: Vec<u8>,
}

/// Hot-path-isolated per-slot preview buffer.
/// `publish_frame` checks one atomic lease (zero work when idle) and uses `try_lock`
/// into a pre-allocated buffer so HTTP or Check all can never stall Syphon.
pub struct SlotPreview {
    lease_until_ms: AtomicU64,
    min_interval_ms: AtomicU64,
    last_copy_ms: AtomicU64,
    buf: Mutex<PreviewFrameBuf>,
    delivered_times: Mutex<VecDeque<f64>>,
}

impl Default for SlotPreview {
    fn default() -> Self {
        Self::new()
    }
}

impl SlotPreview {
    pub fn new() -> Self {
        Self {
            lease_until_ms: AtomicU64::new(0),
            min_interval_ms: AtomicU64::new(DEFAULT_PREVIEW_INTERVAL_MS),
            last_copy_ms: AtomicU64::new(0),
            buf: Mutex::new(PreviewFrameBuf {
                width: PREVIEW_W,
                height: PREVIEW_H,
                seq: 0,
                generation: 0,
                captured_ms: 0.0,
                rgb: vec![0u8; PREVIEW_BYTES],
            }),
            delivered_times: Mutex::new(VecDeque::with_capacity(64)),
        }
    }

    pub fn renew_lease(&self, now_ms: f64) {
        let until = (now_ms.max(0.0) as u64).saturating_add(DEMAND_LEASE_MS);
        self.lease_until_ms.fetch_max(until, Ordering::Relaxed);
    }

    pub fn set_min_interval_ms(&self, interval_ms: u64) {
        self.min_interval_ms
            .store(interval_ms.max(1), Ordering::Relaxed);
    }

    pub fn reset_for_generation(&self, generation: u64) {
        self.last_copy_ms.store(0, Ordering::Relaxed);
        if let Ok(mut g) = self.buf.lock() {
            g.seq = 0;
            g.generation = generation;
            g.captured_ms = 0.0;
        }
        if let Ok(mut d) = self.delivered_times.lock() {
            d.clear();
        }
    }

    /// Called on the hot path right after Metal submit. Zero work when idle; never blocks.
    pub fn maybe_capture_nonblocking(
        &self,
        bytes: &[u8],
        spec: &FrameSpec,
        generation: u64,
        now_ms: f64,
    ) -> bool {
        let now_u64 = now_ms.max(0.0) as u64;
        if now_u64 > self.lease_until_ms.load(Ordering::Relaxed) {
            return false;
        }
        let interval = self.min_interval_ms.load(Ordering::Relaxed);
        let last = self.last_copy_ms.load(Ordering::Relaxed);
        if last != 0 && now_u64.saturating_sub(last) < interval {
            return false;
        }
        let Ok(mut guard) = self.buf.try_lock() else {
            return false;
        };
        self.last_copy_ms.store(now_u64, Ordering::Relaxed);
        downscale_strided_rgb(bytes, spec, PREVIEW_W, PREVIEW_H, &mut guard.rgb);
        guard.width = PREVIEW_W;
        guard.height = PREVIEW_H;
        guard.seq = guard.seq.wrapping_add(1);
        guard.generation = generation;
        guard.captured_ms = now_ms;
        true
    }

    /// Clones the latest captured RGB buffer for `expected_gen`, returning None if not yet captured.
    pub fn snapshot(&self, expected_gen: u64) -> Option<PreviewFrameSnapshot> {
        let g = self.buf.lock().ok()?;
        if g.seq == 0 || g.generation != expected_gen {
            return None;
        }
        Some(PreviewFrameSnapshot {
            width: g.width,
            height: g.height,
            seq: g.seq,
            generation: g.generation,
            rgb: g.rgb.clone(),
        })
    }

    pub fn current_seq(&self, expected_gen: u64) -> u64 {
        self.buf
            .lock()
            .ok()
            .filter(|g| g.generation == expected_gen)
            .map(|g| g.seq)
            .unwrap_or(0)
    }

    pub fn record_http_delivery(&self, now_ms: f64) {
        if let Ok(mut q) = self.delivered_times.lock() {
            q.push_back(now_ms);
            while let Some(&front) = q.front() {
                if now_ms - front > 2000.0 || q.len() > 120 {
                    q.pop_front();
                } else {
                    break;
                }
            }
        }
    }

    pub fn delivered_fps(&self, now_ms: f64) -> f64 {
        let Ok(mut q) = self.delivered_times.lock() else {
            return 0.0;
        };
        while let Some(&front) = q.front() {
            if now_ms - front > 2000.0 {
                q.pop_front();
            } else {
                break;
            }
        }
        let n = q.len();
        if n < 2 {
            return 0.0;
        }
        let span_s = (q.back().unwrap() - q.front().unwrap()) / 1000.0;
        if span_s <= 0.05 {
            0.0
        } else {
            (((n - 1) as f64 / span_s) * 100.0).round() / 100.0
        }
    }
}

/// Pure strided nearest downscale into top-down 24-bit RGB buffer `dst` (size dst_w * dst_h * 3).
pub fn downscale_strided_rgb(
    src: &[u8],
    spec: &FrameSpec,
    dst_w: u32,
    dst_h: u32,
    dst: &mut [u8],
) {
    let dw = dst_w as usize;
    let dh = dst_h as usize;
    if dst.len() < dw * dh * 3 || spec.src_width == 0 || spec.src_height == 0 {
        return;
    }
    let sw = spec.src_width as usize;
    let sh = spec.src_height as usize;
    let bpr = spec.bytes_per_row as usize;
    let bgra = spec.pixel_format == PixelFormat::Bgra8;
    let bottom_up = spec.orientation == Orientation::BottomUp;

    // Fast path for exact 1920x1080 -> 480x270 (4x4 integer stride).
    if sw == dw * 4 && sh == dh * 4 {
        for y in 0..dh {
            let sy = if bottom_up { sh - 1 - (y * 4) } else { y * 4 };
            let row_off = sy * bpr;
            let dst_row = y * dw * 3;
            for x in 0..dw {
                let p = row_off + (x * 4) * 4;
                let d = dst_row + x * 3;
                if bgra {
                    dst[d] = src[p + 2];
                    dst[d + 1] = src[p + 1];
                    dst[d + 2] = src[p];
                } else {
                    dst[d] = src[p];
                    dst[d + 1] = src[p + 1];
                    dst[d + 2] = src[p + 2];
                }
            }
        }
        return;
    }

    for y in 0..dh {
        let mapped_y = (y * sh) / dh;
        let sy = if bottom_up { sh - 1 - mapped_y } else { mapped_y };
        let row_off = sy * bpr;
        let dst_row = y * dw * 3;
        for x in 0..dw {
            let sx = (x * sw) / dw;
            let p = row_off + sx * 4;
            let d = dst_row + x * 3;
            if bgra {
                dst[d] = src[p + 2];
                dst[d + 1] = src[p + 1];
                dst[d + 2] = src[p];
            } else {
                dst[d] = src[p];
                dst[d + 1] = src[p + 1];
                dst[d + 2] = src[p + 2];
            }
        }
    }
}

/// Pure 24-bit bottom-up BMP encoder from top-down RGB bytes.
pub fn encode_bmp_24(width: u32, height: u32, rgb_top_down: &[u8]) -> Vec<u8> {
    let w = width as usize;
    let h = height as usize;
    let src_row_bytes = w * 3;
    let bmp_row_bytes = (src_row_bytes + 3) & !3;
    let pixel_bytes = bmp_row_bytes * h;
    let file_size = 54 + pixel_bytes;

    let mut out = Vec::with_capacity(file_size);
    // BITMAPFILEHEADER (14 bytes)
    out.extend_from_slice(b"BM");
    out.extend_from_slice(&(file_size as u32).to_le_bytes());
    out.extend_from_slice(&0u32.to_le_bytes());
    out.extend_from_slice(&54u32.to_le_bytes());
    // BITMAPINFOHEADER (40 bytes)
    out.extend_from_slice(&40u32.to_le_bytes());
    out.extend_from_slice(&(width as i32).to_le_bytes());
    out.extend_from_slice(&(height as i32).to_le_bytes()); // positive = bottom-up
    out.extend_from_slice(&1u16.to_le_bytes());            // planes
    out.extend_from_slice(&24u16.to_le_bytes());           // 24-bit BGR
    out.extend_from_slice(&0u32.to_le_bytes());            // BI_RGB
    out.extend_from_slice(&(pixel_bytes as u32).to_le_bytes());
    out.extend_from_slice(&2835i32.to_le_bytes());
    out.extend_from_slice(&2835i32.to_le_bytes());
    out.extend_from_slice(&0u32.to_le_bytes());
    out.extend_from_slice(&0u32.to_le_bytes());

    let pad = bmp_row_bytes - src_row_bytes;
    for row_idx in (0..h).rev() {
        let base = row_idx * src_row_bytes;
        for x in 0..w {
            let p = base + x * 3;
            out.push(rgb_top_down[p + 2]); // B
            out.push(rgb_top_down[p + 1]); // G
            out.push(rgb_top_down[p]);     // R
        }
        for _ in 0..pad {
            out.push(0);
        }
    }
    out
}

/// The 4 complementary RGB frame-delta metrics used by Check all.
#[derive(Debug, Clone, Copy, Default, Serialize, PartialEq)]
pub struct RgbDeltaMetrics {
    /// Max per-channel mean absolute difference across the frame (0..255).
    pub mad: f64,
    /// Max tile localized delta across a 16x9 tile grid (0..255).
    pub max_tile_delta: f64,
    /// Fraction of pixels where max(|dR|, |dG|, |dB|) > IGN_DITHER_THRESH (0..1).
    pub changed_frac: f64,
    /// Max absolute signed mean channel difference across R, G, B (0..255).
    pub max_signed_bias: f64,
}

impl RgbDeltaMetrics {
    pub fn componentwise_max(self, other: Self) -> Self {
        Self {
            mad: self.mad.max(other.mad),
            max_tile_delta: self.max_tile_delta.max(other.max_tile_delta),
            changed_frac: self.changed_frac.max(other.changed_frac),
            max_signed_bias: self.max_signed_bias.max(other.max_signed_bias),
        }
    }

    pub fn rounded(self) -> Self {
        let r4 = |v: f64| (v * 10_000.0).round() / 10_000.0;
        let r6 = |v: f64| (v * 1_000_000.0).round() / 1_000_000.0;
        Self {
            mad: r4(self.mad),
            max_tile_delta: r4(self.max_tile_delta),
            changed_frac: r6(self.changed_frac),
            max_signed_bias: r4(self.max_signed_bias),
        }
    }
}

/// Computes all 4 complementary RGB metrics between two f32 RGB images (values in 0..255).
pub fn compute_rgb_metrics_f32(a: &[f32], b: &[f32], width: u32, height: u32) -> RgbDeltaMetrics {
    let w = width as usize;
    let h = height as usize;
    let n_px = w * h;
    if n_px == 0 || a.len() < n_px * 3 || b.len() < n_px * 3 {
        return RgbDeltaMetrics::default();
    }

    let mut abs_sum = [0.0f64; 3];
    let mut signed_sum = [0.0f64; 3];
    let mut changed_px = 0usize;
    let mut tile_sum = [0.0f64; TILE_COLS * TILE_ROWS];
    let mut tile_cnt = [0usize; TILE_COLS * TILE_ROWS];

    for y in 0..h {
        let ty = (y * TILE_ROWS) / h;
        let row_base = y * w * 3;
        for x in 0..w {
            let tx = (x * TILE_COLS) / w;
            let p = row_base + x * 3;
            let dr = (b[p] - a[p]) as f64;
            let dg = (b[p + 1] - a[p + 1]) as f64;
            let db = (b[p + 2] - a[p + 2]) as f64;
            let ar = dr.abs();
            let ag = dg.abs();
            let ab = db.abs();
            abs_sum[0] += ar;
            abs_sum[1] += ag;
            abs_sum[2] += ab;
            signed_sum[0] += dr;
            signed_sum[1] += dg;
            signed_sum[2] += db;
            let max_c = ar.max(ag).max(ab);
            if max_c > IGN_DITHER_THRESH as f64 {
                changed_px += 1;
            }
            let ti = ty * TILE_COLS + tx;
            tile_sum[ti] += max_c;
            tile_cnt[ti] += 1;
        }
    }

    let n_f = n_px as f64;
    let mad = (abs_sum[0] / n_f)
        .max(abs_sum[1] / n_f)
        .max(abs_sum[2] / n_f);
    let max_signed_bias = (signed_sum[0] / n_f)
        .abs()
        .max((signed_sum[1] / n_f).abs())
        .max((signed_sum[2] / n_f).abs());
    let changed_frac = changed_px as f64 / n_f;
    let mut max_tile_delta = 0.0f64;
    for i in 0..(TILE_COLS * TILE_ROWS) {
        if tile_cnt[i] > 0 {
            let td = tile_sum[i] / tile_cnt[i] as f64;
            if td > max_tile_delta {
                max_tile_delta = td;
            }
        }
    }

    RgbDeltaMetrics {
        mad,
        max_tile_delta,
        changed_frac,
        max_signed_bias,
    }
}

pub fn compute_rgb_metrics_u8_vs_f32(
    baseline_f32: &[f32],
    frame_u8: &[u8],
    width: u32,
    height: u32,
) -> RgbDeltaMetrics {
    let w = width as usize;
    let h = height as usize;
    let n_px = w * h;
    if n_px == 0 || baseline_f32.len() < n_px * 3 || frame_u8.len() < n_px * 3 {
        return RgbDeltaMetrics::default();
    }

    let mut abs_sum = [0.0f64; 3];
    let mut signed_sum = [0.0f64; 3];
    let mut changed_px = 0usize;
    let mut tile_sum = [0.0f64; TILE_COLS * TILE_ROWS];
    let mut tile_cnt = [0usize; TILE_COLS * TILE_ROWS];

    for y in 0..h {
        let ty = (y * TILE_ROWS) / h;
        let row_base = y * w * 3;
        for x in 0..w {
            let tx = (x * TILE_COLS) / w;
            let p = row_base + x * 3;
            let dr = (frame_u8[p] as f64) - (baseline_f32[p] as f64);
            let dg = (frame_u8[p + 1] as f64) - (baseline_f32[p + 1] as f64);
            let db = (frame_u8[p + 2] as f64) - (baseline_f32[p + 2] as f64);
            let ar = dr.abs();
            let ag = dg.abs();
            let ab = db.abs();
            abs_sum[0] += ar;
            abs_sum[1] += ag;
            abs_sum[2] += ab;
            signed_sum[0] += dr;
            signed_sum[1] += dg;
            signed_sum[2] += db;
            let max_c = ar.max(ag).max(ab);
            if max_c > IGN_DITHER_THRESH as f64 {
                changed_px += 1;
            }
            let ti = ty * TILE_COLS + tx;
            tile_sum[ti] += max_c;
            tile_cnt[ti] += 1;
        }
    }

    let n_f = n_px as f64;
    let mad = (abs_sum[0] / n_f)
        .max(abs_sum[1] / n_f)
        .max(abs_sum[2] / n_f);
    let max_signed_bias = (signed_sum[0] / n_f)
        .abs()
        .max((signed_sum[1] / n_f).abs())
        .max((signed_sum[2] / n_f).abs());
    let changed_frac = changed_px as f64 / n_f;
    let mut max_tile_delta = 0.0f64;
    for i in 0..(TILE_COLS * TILE_ROWS) {
        if tile_cnt[i] > 0 {
            let td = tile_sum[i] / tile_cnt[i] as f64;
            if td > max_tile_delta {
                max_tile_delta = td;
            }
        }
    }

    RgbDeltaMetrics {
        mad,
        max_tile_delta,
        changed_frac,
        max_signed_bias,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn idle_lease_skips_all_work_and_active_lease_captures_bgra_top_down() {
        let preview = SlotPreview::new();
        let w = 16u32;
        let h = 9u32;
        let spec = FrameSpec {
            src_width: w,
            src_height: h,
            bytes_per_row: w * 4,
            pixel_format: PixelFormat::Bgra8,
            orientation: Orientation::TopDown,
        };
        // Fill with BGRA = (10, 20, 200, 255) -> RGB = (200, 20, 10).
        let mut raw = vec![0u8; (w * h * 4) as usize];
        for px in raw.chunks_exact_mut(4) {
            px[0] = 10;
            px[1] = 20;
            px[2] = 200;
            px[3] = 255;
        }

        // Idle: no lease renewed -> returns false and captures nothing.
        assert!(!preview.maybe_capture_nonblocking(&raw, &spec, 1, 1000.0));
        assert!(preview.snapshot(1).is_none());

        // Renew lease at 1000 ms -> captures immediately.
        preview.renew_lease(1000.0);
        assert!(preview.maybe_capture_nonblocking(&raw, &spec, 1, 1000.0));
        // Rate limited within 100 ms.
        assert!(!preview.maybe_capture_nonblocking(&raw, &spec, 1, 1050.0));
        // Captures again after 100 ms.
        assert!(preview.maybe_capture_nonblocking(&raw, &spec, 1, 1110.0));
        // Lease expires after 2000 ms.
        assert!(!preview.maybe_capture_nonblocking(&raw, &spec, 1, 3500.0));

        let snap = preview.snapshot(1).unwrap();
        assert_eq!(snap.seq, 2);
        assert_eq!(&snap.rgb[0..3], &[200, 20, 10]);
        assert!(preview.snapshot(2).is_none());

        let bmp = encode_bmp_24(snap.width, snap.height, &snap.rgb);
        assert_eq!(&bmp[0..2], b"BM");
        assert_eq!(bmp.len(), 54 + PREVIEW_BYTES);
        // Bottom-left pixel in 24-bit BMP is BGR = (10, 20, 200).
        assert_eq!(&bmp[54..57], &[10, 20, 200]);
    }

    #[test]
    fn rgb_metrics_detect_localized_tile_spike_and_ignore_dither_in_changed_frac() {
        let w = 32u32;
        let h = 18u32;
        let n = (w * h * 3) as usize;
        let a = vec![20.0f32; n];
        let mut b_dither = a.clone();
        // +-2 LSB IGN dither everywhere: changed_frac stays 0, signed_bias cancels to 0.
        for px in 0..(w * h) as usize {
            let sign = if px % 2 == 0 { 2.0 } else { -2.0 };
            b_dither[px * 3] += sign;
            b_dither[px * 3 + 1] += sign;
            b_dither[px * 3 + 2] += sign;
        }
        let md = compute_rgb_metrics_f32(&a, &b_dither, w, h);
        assert_eq!(md.changed_frac, 0.0);
        assert!(md.max_signed_bias < 1e-6);

        // Localized spike in tile (0, 0): 2x2 pixels brighten by +100 on blue channel.
        let mut b_local = a.clone();
        for y in 0..2 {
            for x in 0..2 {
                let p = (y * w as usize + x) * 3;
                b_local[p + 2] += 100.0;
            }
        }
        let ml = compute_rgb_metrics_f32(&a, &b_local, w, h);
        assert!((ml.max_tile_delta - 100.0).abs() < 1e-3);
        assert!(ml.mad < 1.0);
        assert!(ml.changed_frac > 0.005);
    }
}
