use serde::Serialize;
use std::ffi::{c_char, c_void, CStr, CString};
use std::ptr::NonNull;

#[repr(C)]
struct RawSyphonHost {
    _private: [u8; 0],
}

#[repr(C)]
#[derive(Clone)]
pub struct VJWindowInfo {
    pub window_id: u32,
    pub display_id: u32,
    pub scale: f64,
    pub logical_w: u32,
    pub logical_h: u32,
    pub backing_w: u32,
    pub backing_h: u32,
    pub display_px_w: u32,
    pub display_px_h: u32,
    pub display_hz: f64,
    pub frame_x: f64,
    pub frame_y: f64,
    pub frame_w: f64,
    pub frame_h: f64,
    pub display_name: [c_char; 128],
    pub exact_backing: bool,
    pub display_asleep: bool,
    pub screen_locked: bool,
    pub window_visible: bool,
    pub window_on_active_space: bool,
    pub window_miniaturized: bool,
    pub window_offscreen: bool,
    pub window_is_visible_flag: bool,
}

#[repr(C)]
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize)]
pub struct SckDiag {
    pub complete: u64,
    pub idle: u64,
    pub blank: u64,
    pub suspended: u64,
    pub started: u64,
    pub stopped: u64,
    pub unknown_status: u64,
    pub no_attachments: u64,
    pub nil_pixel_buffer: u64,
    pub nil_io_surface: u64,
    pub zero_surface_size: u64,
    pub nil_mtl_texture: u64,
    pub display_asleep: bool,
    pub screen_locked: bool,
    pub window_visible: bool,
    pub window_on_active_space: bool,
    pub window_miniaturized: bool,
    pub sck_started: bool,
    pub sck_target_on_screen: bool,
    pub sck_target_active: bool,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PixelFormat {
    Rgba8 = 0,
    Bgra8 = 1,
}

impl PixelFormat {
    pub fn parse(raw: Option<&str>) -> Result<Self, String> {
        match raw.map(str::trim) {
            None | Some("") | Some("rgba8") | Some("rgba8unorm") => Ok(Self::Rgba8),
            Some("bgra8") | Some("bgra8unorm") => Ok(Self::Bgra8),
            Some(other) => Err(format!(
                "unsupported x-pixel-format '{other}': expected 'rgba8' or 'bgra8'"
            )),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Orientation {
    BottomUp,
    TopDown,
}

impl Orientation {
    pub fn parse(raw: Option<&str>) -> Result<Self, String> {
        match raw.map(str::trim) {
            None | Some("") | Some("bottom-up") => Ok(Self::BottomUp),
            Some("top-down") => Ok(Self::TopDown),
            Some(other) => Err(format!(
                "unsupported x-orientation '{other}': expected 'bottom-up' or 'top-down'"
            )),
        }
    }

    pub fn flipped_for_syphon(self) -> bool {
        matches!(self, Self::TopDown)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct FrameSpec {
    pub src_width: u32,
    pub src_height: u32,
    pub bytes_per_row: u32,
    pub pixel_format: PixelFormat,
    pub orientation: Orientation,
}

fn parse_opt_u32(raw: Option<&str>, name: &str, default: u32) -> Result<u32, String> {
    match raw.map(str::trim) {
        None | Some("") => Ok(default),
        Some(s) => s
            .parse::<u32>()
            .map_err(|_| format!("invalid {name} '{s}': expected positive integer")),
    }
}

/// Pure validator for publish_frame format, orientation, source dimensions, row stride, and payload length.
pub fn validate_frame_request(
    pixel_format: Option<&str>,
    orientation: Option<&str>,
    src_width: Option<&str>,
    src_height: Option<&str>,
    bytes_per_row: Option<&str>,
    default_width: u32,
    default_height: u32,
    byte_len: usize,
) -> Result<FrameSpec, String> {
    let pixel_format = PixelFormat::parse(pixel_format)?;
    let orientation = Orientation::parse(orientation)?;
    let w = parse_opt_u32(src_width, "x-width", default_width)?;
    let h = parse_opt_u32(src_height, "x-height", default_height)?;
    if w == 0 || h == 0 || w > 7680 || h > 4320 {
        return Err(format!(
            "invalid source dimensions {w}x{h}: out of supported bounds (1..=7680 x 1..=4320)"
        ));
    }
    let min_bpr = w
        .checked_mul(4)
        .ok_or_else(|| format!("width {w} overflows bytes_per_row"))?;
    let bpr = parse_opt_u32(bytes_per_row, "x-bytes-per-row", min_bpr)?;
    if bpr < min_bpr {
        return Err(format!(
            "invalid x-bytes-per-row {bpr}: must be >= {min_bpr} ({w} * 4)"
        ));
    }
    if bpr % 4 != 0 {
        return Err(format!(
            "invalid x-bytes-per-row {bpr}: must be a multiple of 4"
        ));
    }
    let expected = (bpr as usize)
        .checked_mul(h as usize)
        .ok_or_else(|| format!("frame size {bpr}*{h} overflows usize"))?;
    if byte_len != expected {
        return Err(format!(
            "frame payload length mismatch: got {byte_len} bytes, expected {expected} ({bpr} * {h} for {w}x{h})"
        ));
    }
    Ok(FrameSpec {
        src_width: w,
        src_height: h,
        bytes_per_row: bpr,
        pixel_format,
        orientation,
    })
}

impl VJWindowInfo {
    pub fn display_name_str(&self) -> String {
        unsafe { CStr::from_ptr(self.display_name.as_ptr()) }
            .to_string_lossy()
            .into_owned()
    }
}

pub type SckFrameCallback = extern "C" fn(
    user_data: *mut c_void,
    frame_id: u64,
    publish_ms: f64,
    timestamp_ms: f64,
    width: u32,
    height: u32,
    non_complete_count: u64,
);

pub type GpuCompleteCallback = extern "C" fn(user_data: *mut c_void, frame_id: u64, gpu_ms: f64);

pub type SckErrorCallback =
    extern "C" fn(user_data: *mut c_void, fatal: bool, message: *const c_char);

extern "C" {
    fn vj_app_set_accessory_policy();
    fn vj_begin_latency_critical_activity();
    fn vj_monotonic_ms() -> f64;
    fn vj_best_screen_scale_factor(pixel_w: u32, pixel_h: u32) -> f64;
    fn vj_window_apply_state(
        ns_window_ptr: *mut c_void,
        pixel_w: u32,
        pixel_h: u32,
        require_exact_backing: bool,
        window_state: i32,
        slot_index: i32,
    ) -> VJWindowInfo;
    fn vj_window_query_info(
        ns_window_ptr: *mut c_void,
        pixel_w: u32,
        pixel_h: u32,
    ) -> VJWindowInfo;
    fn vj_syphon_create(
        server_name: *const c_char,
        width: u32,
        height: u32,
        gpu_cb: Option<GpuCompleteCallback>,
        user_data: *mut c_void,
    ) -> *mut RawSyphonHost;
    fn vj_syphon_get_uuid(host: *mut RawSyphonHost, buf: *mut c_char, buf_len: usize);
    fn vj_syphon_set_window(host: *mut RawSyphonHost, ns_window_ptr: *mut c_void, display_id: u32);
    fn vj_syphon_get_sck_diag(host: *mut RawSyphonHost) -> SckDiag;
    fn vj_syphon_publish_frame(
        host: *mut RawSyphonHost,
        bytes: *const u8,
        byte_len: usize,
        src_width: u32,
        src_height: u32,
        bytes_per_row: u32,
        pixel_format: i32,
        flipped: bool,
        out_frame_id: *mut u64,
    ) -> f64;
    fn vj_syphon_start_sck(
        host: *mut RawSyphonHost,
        target_window_id: u32,
        width: u32,
        height: u32,
        frame_cb: SckFrameCallback,
        error_cb: SckErrorCallback,
        user_data: *mut c_void,
    ) -> i32;
    fn vj_syphon_stop_sck(host: *mut RawSyphonHost);
    fn vj_syphon_destroy(host: *mut RawSyphonHost);
}

pub fn set_accessory_activation_policy() {
    unsafe { vj_app_set_accessory_policy() };
}

pub fn begin_latency_critical_activity() {
    unsafe { vj_begin_latency_critical_activity() };
}

pub fn monotonic_ms() -> f64 {
    unsafe { vj_monotonic_ms() }
}

pub fn best_screen_scale_factor(pixel_w: u32, pixel_h: u32) -> f64 {
    unsafe { vj_best_screen_scale_factor(pixel_w, pixel_h) }
}

pub fn apply_window_state(
    ns_window_ptr: *mut c_void,
    pixel_w: u32,
    pixel_h: u32,
    require_exact_backing: bool,
    window_state: i32,
    slot_index: i32,
) -> VJWindowInfo {
    unsafe {
        vj_window_apply_state(
            ns_window_ptr,
            pixel_w,
            pixel_h,
            require_exact_backing,
            window_state,
            slot_index,
        )
    }
}

pub fn query_window_info(
    ns_window_ptr: *mut c_void,
    pixel_w: u32,
    pixel_h: u32,
) -> VJWindowInfo {
    unsafe { vj_window_query_info(ns_window_ptr, pixel_w, pixel_h) }
}

pub struct SyphonPublisher {
    raw: NonNull<RawSyphonHost>,
}

// SyphonMetalServer and VJSyphonController synchronize internal state for cross-thread publishing.
unsafe impl Send for SyphonPublisher {}
unsafe impl Sync for SyphonPublisher {}

impl SyphonPublisher {
    pub fn new(
        server_name: &str,
        width: u32,
        height: u32,
        gpu_cb: Option<GpuCompleteCallback>,
        user_data: *mut c_void,
    ) -> Result<Self, String> {
        let c_name =
            CString::new(server_name).map_err(|_| "syphon server name contains NUL byte")?;
        let ptr = unsafe { vj_syphon_create(c_name.as_ptr(), width, height, gpu_cb, user_data) };
        let raw = NonNull::new(ptr)
            .ok_or_else(|| format!("failed to initialize SyphonMetalServer '{server_name}'"))?;
        Ok(Self { raw })
    }

    pub fn server_uuid(&self) -> Option<String> {
        let mut buf = [0 as c_char; 128];
        unsafe { vj_syphon_get_uuid(self.raw.as_ptr(), buf.as_mut_ptr(), buf.len()) };
        let s = unsafe { CStr::from_ptr(buf.as_ptr()) }
            .to_string_lossy()
            .into_owned();
        if s.is_empty() {
            None
        } else {
            Some(s)
        }
    }

    pub fn set_window(&self, ns_window_ptr: *mut c_void, display_id: u32) {
        unsafe { vj_syphon_set_window(self.raw.as_ptr(), ns_window_ptr, display_id) };
    }

    pub fn stop_sck(&self) {
        unsafe { vj_syphon_stop_sck(self.raw.as_ptr()) };
    }

    pub fn sck_diag(&self) -> SckDiag {
        unsafe { vj_syphon_get_sck_diag(self.raw.as_ptr()) }
    }

    pub fn publish_frame(&self, bytes: &[u8], spec: &FrameSpec) -> Result<(u64, f64), String> {
        let mut frame_id: u64 = 0;
        let elapsed = unsafe {
            vj_syphon_publish_frame(
                self.raw.as_ptr(),
                bytes.as_ptr(),
                bytes.len(),
                spec.src_width,
                spec.src_height,
                spec.bytes_per_row,
                spec.pixel_format as i32,
                spec.orientation.flipped_for_syphon(),
                &mut frame_id,
            )
        };
        if elapsed < 0.0 {
            Err("vj_syphon_publish_frame failed".to_string())
        } else {
            Ok((frame_id, elapsed))
        }
    }

    pub fn start_sck(
        &self,
        window_id: u32,
        width: u32,
        height: u32,
        frame_cb: SckFrameCallback,
        error_cb: SckErrorCallback,
        user_data: *mut c_void,
    ) -> Result<(), String> {
        let rc = unsafe {
            vj_syphon_start_sck(
                self.raw.as_ptr(),
                window_id,
                width,
                height,
                frame_cb,
                error_cb,
                user_data,
            )
        };
        match rc {
            0 => Ok(()),
            -2 => Err(
                "Screen Recording permission is not granted (grant access in System Settings -> Privacy & Security -> Screen & System Audio Recording)"
                    .to_string(),
            ),
            other => Err(format!("vj_syphon_start_sck failed with code {other}")),
        }
    }
}

impl Drop for SyphonPublisher {
    fn drop(&mut self) {
        unsafe { vj_syphon_destroy(self.raw.as_ptr()) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_legacy_and_webgpu_frame_specs() {
        let cases = [
            // Legacy WebGL2 proof scene: no format/orientation/dims/stride headers.
            (
                "legacy_defaults",
                None,
                None,
                None,
                None,
                None,
                1920,
                1080,
                1920 * 1080 * 4,
                FrameSpec {
                    src_width: 1920,
                    src_height: 1080,
                    bytes_per_row: 7680,
                    pixel_format: PixelFormat::Rgba8,
                    orientation: Orientation::BottomUp,
                },
                false,
            ),
            // WebGPU 1080p native BGRA8 top-down.
            (
                "webgpu_bgra8_1080p",
                Some("bgra8"),
                Some("top-down"),
                Some("1920"),
                Some("1080"),
                Some("7680"),
                1920,
                1080,
                7680 * 1080,
                FrameSpec {
                    src_width: 1920,
                    src_height: 1080,
                    bytes_per_row: 7680,
                    pixel_format: PixelFormat::Bgra8,
                    orientation: Orientation::TopDown,
                },
                true,
            ),
            // WebGPU scaled 1280x720 into 1920x1080 output.
            (
                "webgpu_scaled_720p",
                Some("bgra8unorm"),
                Some("top-down"),
                Some("1280"),
                Some("720"),
                Some("5120"),
                1920,
                1080,
                5120 * 720,
                FrameSpec {
                    src_width: 1280,
                    src_height: 720,
                    bytes_per_row: 5120,
                    pixel_format: PixelFormat::Bgra8,
                    orientation: Orientation::TopDown,
                },
                true,
            ),
            // Non-256-multiple width with 256-byte padded stride sent straight to Metal.
            (
                "webgpu_padded_stride",
                Some("rgba8"),
                Some("top-down"),
                Some("1000"),
                Some("500"),
                Some("4096"),
                1920,
                1080,
                4096 * 500,
                FrameSpec {
                    src_width: 1000,
                    src_height: 500,
                    bytes_per_row: 4096,
                    pixel_format: PixelFormat::Rgba8,
                    orientation: Orientation::TopDown,
                },
                true,
            ),
        ];

        for (label, fmt, orient, w, h, bpr, dw, dh, len, want, want_flip) in cases {
            let got = validate_frame_request(fmt, orient, w, h, bpr, dw, dh, len)
                .unwrap_or_else(|e| panic!("{label}: unexpected error: {e}"));
            assert_eq!(got, want, "{label}");
            assert_eq!(got.orientation.flipped_for_syphon(), want_flip, "{label}");
        }
    }

    #[test]
    fn rejects_invalid_frame_specs() {
        let cases = [
            (
                "bad_format",
                Some("rgb24"),
                Some("top-down"),
                Some("1920"),
                Some("1080"),
                Some("7680"),
                7680 * 1080,
                "x-pixel-format",
            ),
            (
                "bad_orientation",
                Some("bgra8"),
                Some("left-right"),
                Some("1920"),
                Some("1080"),
                Some("7680"),
                7680 * 1080,
                "x-orientation",
            ),
            (
                "zero_width",
                Some("bgra8"),
                Some("top-down"),
                Some("0"),
                Some("1080"),
                Some("256"),
                256 * 1080,
                "dimensions",
            ),
            (
                "stride_too_small",
                Some("bgra8"),
                Some("top-down"),
                Some("1000"),
                Some("500"),
                Some("3840"),
                3840 * 500,
                "x-bytes-per-row",
            ),
            (
                "stride_not_4_aligned",
                Some("bgra8"),
                Some("top-down"),
                Some("100"),
                Some("100"),
                Some("402"),
                402 * 100,
                "multiple of 4",
            ),
            (
                "payload_truncated",
                Some("bgra8"),
                Some("top-down"),
                Some("1920"),
                Some("1080"),
                Some("7680"),
                7680 * 1080 - 4,
                "length mismatch",
            ),
            (
                "payload_oversized",
                Some("bgra8"),
                Some("top-down"),
                Some("1280"),
                Some("720"),
                Some("5120"),
                5120 * 720 + 256,
                "length mismatch",
            ),
        ];

        for (label, fmt, orient, w, h, bpr, len, needle) in cases {
            let err = validate_frame_request(fmt, orient, w, h, bpr, 1920, 1080, len)
                .expect_err(&format!("{label}: expected error"));
            assert!(
                err.contains(needle),
                "{label}: expected error containing '{needle}', got '{err}'"
            );
        }
    }
}
