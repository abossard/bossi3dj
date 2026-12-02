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
    pub display_name: [c_char; 128],
    pub exact_backing: bool,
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
    fn vj_begin_latency_critical_activity();
    fn vj_monotonic_ms() -> f64;
    fn vj_best_screen_scale_factor(pixel_w: u32, pixel_h: u32) -> f64;
    fn vj_window_prepare(ns_window_ptr: *mut c_void, pixel_w: u32, pixel_h: u32) -> VJWindowInfo;
    fn vj_syphon_create(
        server_name: *const c_char,
        width: u32,
        height: u32,
        gpu_cb: Option<GpuCompleteCallback>,
        user_data: *mut c_void,
    ) -> *mut RawSyphonHost;
    fn vj_syphon_publish_rgba(
        host: *mut RawSyphonHost,
        rgba_bytes: *const u8,
        byte_len: usize,
        width: u32,
        height: u32,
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
    fn vj_syphon_destroy(host: *mut RawSyphonHost);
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

pub fn prepare_window(ns_window_ptr: *mut c_void, pixel_w: u32, pixel_h: u32) -> VJWindowInfo {
    unsafe { vj_window_prepare(ns_window_ptr, pixel_w, pixel_h) }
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

    pub fn publish_rgba(
        &self,
        bytes: &[u8],
        width: u32,
        height: u32,
    ) -> Result<(u64, f64), String> {
        let mut frame_id: u64 = 0;
        let elapsed = unsafe {
            vj_syphon_publish_rgba(
                self.raw.as_ptr(),
                bytes.as_ptr(),
                bytes.len(),
                width,
                height,
                &mut frame_id,
            )
        };
        if elapsed < 0.0 {
            Err("vj_syphon_publish_rgba failed".to_string())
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
