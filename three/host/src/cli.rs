use serde::Serialize;
use std::path::PathBuf;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum CaptureMode {
    Sck,
    Ipc,
}

impl CaptureMode {
    pub fn as_str(self) -> &'static str {
        match self {
            CaptureMode::Sck => "sck",
            CaptureMode::Ipc => "ipc",
        }
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct CliConfig {
    pub osc_port: u16,
    pub syphon_name: String,
    pub width: u32,
    pub height: u32,
    pub capture_mode: CaptureMode,
    pub scene_dir: Option<PathBuf>,
    pub stats_out: Option<PathBuf>,
    pub frame_log: Option<PathBuf>,
    pub duration_s: Option<f64>,
}

pub fn parse_size(raw: &str) -> Result<(u32, u32), String> {
    let (w_str, h_str) = raw
        .split_once('x')
        .or_else(|| raw.split_once('X'))
        .ok_or_else(|| format!("invalid --size '{raw}': expected WxH (e.g. 1920x1080)"))?;
    let w: u32 = w_str
        .parse()
        .map_err(|_| format!("invalid width in --size '{raw}'"))?;
    let h: u32 = h_str
        .parse()
        .map_err(|_| format!("invalid height in --size '{raw}'"))?;
    if w == 0 || h == 0 || w > 7680 || h > 4320 {
        return Err(format!("--size '{raw}' out of supported bounds"));
    }
    Ok((w, h))
}

pub fn parse_args<I, S>(args: I) -> Result<CliConfig, String>
where
    I: IntoIterator<Item = S>,
    S: AsRef<str>,
{
    let mut osc_port: u16 = 9201;
    let mut syphon_name: Option<String> = None;
    let mut width: u32 = 1920;
    let mut height: u32 = 1080;
    let mut capture_mode = CaptureMode::Ipc;
    let mut scene_dir: Option<PathBuf> = None;
    let mut stats_out: Option<PathBuf> = None;
    let mut frame_log: Option<PathBuf> = None;
    let mut duration_s: Option<f64> = None;

    let mut iter = args.into_iter().skip(1);
    while let Some(arg) = iter.next() {
        let s = arg.as_ref();
        match s {
            "-h" | "--help" => {
                return Err(usage());
            }
            "--osc-port" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--osc-port requires a value".to_string())?;
                osc_port = val
                    .as_ref()
                    .parse()
                    .map_err(|_| format!("invalid --osc-port '{}'", val.as_ref()))?;
            }
            "--syphon-name" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--syphon-name requires a value".to_string())?;
                let name = val.as_ref().trim().to_string();
                if name.is_empty() {
                    return Err("--syphon-name must not be empty".to_string());
                }
                syphon_name = Some(name);
            }
            "--size" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--size requires a value".to_string())?;
                let (w, h) = parse_size(val.as_ref())?;
                width = w;
                height = h;
            }
            "--capture-mode" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--capture-mode requires a value (sck|ipc)".to_string())?;
                capture_mode = match val.as_ref() {
                    "sck" => CaptureMode::Sck,
                    "ipc" => CaptureMode::Ipc,
                    other => {
                        return Err(format!(
                            "invalid --capture-mode '{other}': expected 'sck' or 'ipc'"
                        ))
                    }
                };
            }
            "--scene" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--scene requires a directory path".to_string())?;
                let p = PathBuf::from(val.as_ref());
                if p.as_os_str().is_empty() {
                    return Err("--scene must not be empty".to_string());
                }
                scene_dir = Some(p);
            }
            "--stats-out" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--stats-out requires a path".to_string())?;
                stats_out = Some(PathBuf::from(val.as_ref()));
            }
            "--frame-log" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--frame-log requires a path".to_string())?;
                frame_log = Some(PathBuf::from(val.as_ref()));
            }
            "--duration-s" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--duration-s requires a number".to_string())?;
                let d: f64 = val
                    .as_ref()
                    .parse()
                    .map_err(|_| format!("invalid --duration-s '{}'", val.as_ref()))?;
                if !d.is_finite() || d <= 0.0 {
                    return Err("--duration-s must be positive".to_string());
                }
                duration_s = Some(d);
            }
            other if other.starts_with("-psn_") => {
                // macOS LaunchServices process serial number arg, ignore cleanly.
            }
            other => {
                return Err(format!("unknown argument '{other}'\n\n{}", usage()));
            }
        }
    }

    let syphon_name = syphon_name
        .ok_or_else(|| format!("missing required --syphon-name argument\n\n{}", usage()))?;

    Ok(CliConfig {
        osc_port,
        syphon_name,
        width,
        height,
        capture_mode,
        scene_dir,
        stats_out,
        frame_log,
        duration_s,
    })
}

pub fn usage() -> String {
    "Usage: three-host --syphon-name NAME [--osc-port PORT] [--size WxH] [--capture-mode sck|ipc] [--scene PATH] [--stats-out FILE] [--frame-log FILE] [--duration-s SECS]".to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_required_and_defaults() {
        let cfg = parse_args(["three-host", "--syphon-name", "THREE_TEST"]).unwrap();
        assert_eq!(cfg.osc_port, 9201);
        assert_eq!(cfg.syphon_name, "THREE_TEST");
        assert_eq!((cfg.width, cfg.height), (1920, 1080));
        assert_eq!(cfg.capture_mode, CaptureMode::Ipc);
        assert_eq!(cfg.scene_dir, None);
    }

    #[test]
    fn rejects_missing_syphon_name() {
        let err = parse_args(["three-host", "--osc-port", "19201"]).unwrap_err();
        assert!(err.contains("--syphon-name"));
    }

    #[test]
    fn parses_all_options() {
        let cfg = parse_args([
            "three-host",
            "--osc-port",
            "19201",
            "--syphon-name",
            "THREE_TEST",
            "--size",
            "1280x720",
            "--capture-mode",
            "ipc",
            "--scene",
            "/tmp/custom-scene",
            "--duration-s",
            "12.5",
        ])
        .unwrap();
        assert_eq!(cfg.osc_port, 19201);
        assert_eq!((cfg.width, cfg.height), (1280, 720));
        assert_eq!(cfg.capture_mode, CaptureMode::Ipc);
        assert_eq!(cfg.scene_dir, Some(PathBuf::from("/tmp/custom-scene")));
        assert_eq!(cfg.duration_s, Some(12.5));
    }
}
