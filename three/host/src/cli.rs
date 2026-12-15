use serde::Serialize;
use std::collections::HashSet;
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

    pub fn parse(raw: &str) -> Result<Self, String> {
        match raw.trim() {
            "sck" => Ok(CaptureMode::Sck),
            "ipc" => Ok(CaptureMode::Ipc),
            other => Err(format!(
                "invalid capture_mode '{other}': expected 'sck' or 'ipc'"
            )),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum WindowStateMode {
    Offscreen = 0,
    Background = 1,
    Occluded = 2,
    Minimized = 3,
    Hidden = 4,
    Invisible = 5,
}

impl WindowStateMode {
    pub fn as_str(self) -> &'static str {
        match self {
            WindowStateMode::Offscreen => "offscreen",
            WindowStateMode::Background => "background",
            WindowStateMode::Occluded => "occluded",
            WindowStateMode::Minimized => "minimized",
            WindowStateMode::Hidden => "hidden",
            WindowStateMode::Invisible => "invisible",
        }
    }

    pub fn parse(raw: &str) -> Result<Self, String> {
        match raw.trim() {
            "offscreen" => Ok(WindowStateMode::Offscreen),
            "background" => Ok(WindowStateMode::Background),
            "occluded" => Ok(WindowStateMode::Occluded),
            "minimized" => Ok(WindowStateMode::Minimized),
            "hidden" => Ok(WindowStateMode::Hidden),
            "invisible" => Ok(WindowStateMode::Invisible),
            other => Err(format!(
                "invalid window_state '{other}': expected offscreen|background|occluded|minimized|hidden|invisible"
            )),
        }
    }

    pub fn as_i32(self) -> i32 {
        self as i32
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct SlotSpec {
    pub name: String,
    pub scene_dir: Option<PathBuf>,
    pub syphon_name: String,
    pub page_port: Option<u16>,
    pub capture_mode: CaptureMode,
    pub page_query: Option<String>,
    pub page_report: Option<PathBuf>,
    pub window_state: WindowStateMode,
}

#[derive(Debug, Clone, PartialEq)]
pub struct CliConfig {
    pub osc_port: u16,
    pub width: u32,
    pub height: u32,
    pub capture_mode: CaptureMode,
    pub window_state: WindowStateMode,
    pub slots: Vec<SlotSpec>,
    pub stats_out: Option<PathBuf>,
    pub frame_log: Option<PathBuf>,
    pub duration_s: Option<f64>,
    pub presets_file: Option<PathBuf>,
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

fn validate_slot_name(name: &str) -> Result<(), String> {
    if name.is_empty() || name.len() > 64 {
        return Err(format!("invalid slot name '{name}': must be 1..64 chars"));
    }
    if !name
        .bytes()
        .all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
    {
        return Err(format!(
            "invalid slot name '{name}': use only ASCII letters, digits, '_' or '-'"
        ));
    }
    Ok(())
}

/// Parses `--slot NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT`.
/// Empty `SCENE_DIR` or `"embedded"` selects the embedded proof scene.
pub fn parse_slot_spec(
    raw: &str,
    default_capture_mode: CaptureMode,
    default_window_state: WindowStateMode,
) -> Result<SlotSpec, String> {
    let (name_raw, rest) = raw.split_once('=').ok_or_else(|| {
        format!("invalid --slot '{raw}': expected NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT")
    })?;
    let name = name_raw.trim().to_string();
    validate_slot_name(&name)?;

    let parts: Vec<&str> = rest.split(',').collect();
    if parts.len() != 3 {
        return Err(format!(
            "invalid --slot '{raw}': expected NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT"
        ));
    }
    let dir_str = parts[0].trim();
    let scene_dir = if dir_str.is_empty() || dir_str == "embedded" {
        None
    } else {
        Some(PathBuf::from(dir_str))
    };
    let syphon_name = parts[1].trim().to_string();
    if syphon_name.is_empty() {
        return Err(format!("invalid --slot '{raw}': SYPHON_NAME must not be empty"));
    }
    let page_port: u16 = parts[2]
        .trim()
        .parse()
        .map_err(|_| format!("invalid --slot '{raw}': bad PAGE_PORT '{}'", parts[2]))?;
    if page_port == 0 {
        return Err(format!("invalid --slot '{raw}': PAGE_PORT must be > 0"));
    }

    Ok(SlotSpec {
        name,
        scene_dir,
        syphon_name,
        page_port: Some(page_port),
        capture_mode: default_capture_mode,
        page_query: None,
        page_report: None,
        window_state: default_window_state,
    })
}

pub fn parse_args<I, S>(args: I) -> Result<CliConfig, String>
where
    I: IntoIterator<Item = S>,
    S: AsRef<str>,
{
    let mut osc_port: u16 = 9201;
    let mut syphon_name: Option<String> = None;
    let mut page_port: Option<u16> = None;
    let mut width: u32 = 1920;
    let mut height: u32 = 1080;
    let mut capture_mode = CaptureMode::Ipc;
    let mut window_state = WindowStateMode::Invisible;
    let mut scene_dir: Option<PathBuf> = None;
    let mut raw_slots: Vec<String> = Vec::new();
    let mut stats_out: Option<PathBuf> = None;
    let mut frame_log: Option<PathBuf> = None;
    let mut page_report: Option<PathBuf> = None;
    let mut page_query: Option<String> = None;
    let mut duration_s: Option<f64> = None;
    let mut presets_file: Option<PathBuf> = None;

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
            "--page-port" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--page-port requires a value".to_string())?;
                let p: u16 = val
                    .as_ref()
                    .parse()
                    .map_err(|_| format!("invalid --page-port '{}'", val.as_ref()))?;
                if p == 0 {
                    return Err("--page-port must be > 0".to_string());
                }
                page_port = Some(p);
            }
            "--slot" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--slot requires NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT".to_string())?;
                raw_slots.push(val.as_ref().to_string());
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
                capture_mode = CaptureMode::parse(val.as_ref())?;
            }
            "--window-state" => {
                let val = iter.next().ok_or_else(|| {
                    "--window-state requires offscreen|background|occluded|minimized|hidden"
                        .to_string()
                })?;
                window_state = WindowStateMode::parse(val.as_ref())?;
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
            "--page-report" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--page-report requires a path".to_string())?;
                let p = PathBuf::from(val.as_ref());
                if p.as_os_str().is_empty() {
                    return Err("--page-report must not be empty".to_string());
                }
                page_report = Some(p);
            }
            "--page-query" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--page-query requires a query string".to_string())?;
                let q = val.as_ref().trim_start_matches('?').to_string();
                if !q.is_empty() {
                    page_query = Some(q);
                }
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
            "--presets-file" => {
                let val = iter
                    .next()
                    .ok_or_else(|| "--presets-file requires a path".to_string())?;
                let p = PathBuf::from(val.as_ref());
                if p.as_os_str().is_empty() {
                    return Err("--presets-file must not be empty".to_string());
                }
                presets_file = Some(p);
            }
            other if other.starts_with("-psn_") => {
                // macOS LaunchServices process serial number arg, ignore cleanly.
            }
            other => {
                return Err(format!("unknown argument '{other}'\n\n{}", usage()));
            }
        }
    }

    let slots = if !raw_slots.is_empty() {
        if syphon_name.is_some() || scene_dir.is_some() || page_port.is_some() {
            return Err(
                "cannot combine --slot with single-slot flags (--syphon-name, --scene, --page-port)"
                    .to_string(),
            );
        }
        let mut parsed = Vec::with_capacity(raw_slots.len());
        let mut seen_names = HashSet::new();
        let mut seen_syphon = HashSet::new();
        let mut seen_ports = HashSet::new();
        for raw in &raw_slots {
            let mut spec = parse_slot_spec(raw, capture_mode, window_state)?;
            if !seen_names.insert(spec.name.clone()) {
                return Err(format!("duplicate slot name '{}'", spec.name));
            }
            if !seen_syphon.insert(spec.syphon_name.clone()) {
                return Err(format!("duplicate Syphon name '{}'", spec.syphon_name));
            }
            if let Some(p) = spec.page_port {
                if !seen_ports.insert(p) {
                    return Err(format!("duplicate page port {p}"));
                }
            }
            if parsed.is_empty() {
                spec.page_query = page_query.clone();
                spec.page_report = page_report.clone();
            }
            parsed.push(spec);
        }
        parsed
    } else {
        let syphon = syphon_name.ok_or_else(|| {
            format!(
                "missing required --slot or --syphon-name argument\n\n{}",
                usage()
            )
        })?;
        vec![SlotSpec {
            name: "main".to_string(),
            scene_dir,
            syphon_name: syphon,
            page_port,
            capture_mode,
            page_query,
            page_report,
            window_state,
        }]
    };

    Ok(CliConfig {
        osc_port,
        width,
        height,
        capture_mode,
        window_state,
        slots,
        stats_out,
        frame_log,
        duration_s,
        presets_file,
    })
}

pub fn usage() -> String {
    "Usage: three-host (--slot NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT ... | --syphon-name NAME [--scene PATH] [--page-port PORT]) [--osc-port PORT] [--size WxH] [--capture-mode sck|ipc] [--window-state offscreen|background|occluded|minimized|hidden|invisible] [--stats-out FILE] [--frame-log FILE] [--page-report FILE] [--page-query QUERY] [--presets-file FILE] [--duration-s SECS]".to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_single_slot_shorthand_and_defaults() {
        let cfg = parse_args(["three-host", "--syphon-name", "THREE_TEST"]).unwrap();
        assert_eq!(cfg.osc_port, 9201);
        assert_eq!((cfg.width, cfg.height), (1920, 1080));
        assert_eq!(cfg.capture_mode, CaptureMode::Ipc);
        assert_eq!(cfg.window_state, WindowStateMode::Invisible);
        assert_eq!(cfg.slots.len(), 1);
        assert_eq!(cfg.slots[0].name, "main");
        assert_eq!(cfg.slots[0].syphon_name, "THREE_TEST");
        assert_eq!(cfg.slots[0].scene_dir, None);
        assert_eq!(cfg.slots[0].page_port, None);
    }

    #[test]
    fn parses_multi_slot_cli_and_embedded_shorthand() {
        let cfg = parse_args([
            "three-host",
            "--osc-port",
            "19201",
            "--capture-mode",
            "ipc",
            "--window-state",
            "background",
            "--slot",
            "a=/tmp/scene_a,THREE_TEST_A,19210",
            "--slot",
            "b=embedded,THREE_TEST_B,19211",
        ])
        .unwrap();
        assert_eq!(cfg.osc_port, 19201);
        assert_eq!(cfg.window_state, WindowStateMode::Background);
        assert_eq!(cfg.slots.len(), 2);
        assert_eq!(cfg.slots[0].name, "a");
        assert_eq!(cfg.slots[0].scene_dir, Some(PathBuf::from("/tmp/scene_a")));
        assert_eq!(cfg.slots[0].syphon_name, "THREE_TEST_A");
        assert_eq!(cfg.slots[0].page_port, Some(19210));
        assert_eq!(cfg.slots[1].name, "b");
        assert_eq!(cfg.slots[1].scene_dir, None);
        assert_eq!(cfg.slots[1].syphon_name, "THREE_TEST_B");
        assert_eq!(cfg.slots[1].page_port, Some(19211));
    }

    #[test]
    fn rejects_invalid_or_duplicate_slot_specs() {
        let cases = [
            (
                "missing_both",
                vec!["three-host", "--osc-port", "19201"],
                "--slot",
            ),
            (
                "mixed_flags",
                vec![
                    "three-host",
                    "--syphon-name",
                    "X",
                    "--slot",
                    "a=,THREE_TEST_A,19210",
                ],
                "cannot combine",
            ),
            (
                "dup_name",
                vec![
                    "three-host",
                    "--slot",
                    "a=,THREE_TEST_A,19210",
                    "--slot",
                    "a=,THREE_TEST_B,19211",
                ],
                "duplicate slot name",
            ),
            (
                "dup_syphon",
                vec![
                    "three-host",
                    "--slot",
                    "a=,THREE_TEST_A,19210",
                    "--slot",
                    "b=,THREE_TEST_A,19211",
                ],
                "duplicate Syphon",
            ),
            (
                "dup_port",
                vec![
                    "three-host",
                    "--slot",
                    "a=,THREE_TEST_A,19210",
                    "--slot",
                    "b=,THREE_TEST_B,19210",
                ],
                "duplicate page port",
            ),
            (
                "bad_window_state",
                vec![
                    "three-host",
                    "--syphon-name",
                    "X",
                    "--window-state",
                    "floating",
                ],
                "window_state",
            ),
        ];
        for (label, args, needle) in cases {
            let err = parse_args(args).expect_err(label);
            assert!(err.contains(needle), "{label}: got '{err}'");
        }
    }

    #[test]
    fn parses_all_single_slot_options() {
        let cfg = parse_args([
            "three-host",
            "--osc-port",
            "19201",
            "--syphon-name",
            "THREE_TEST",
            "--page-port",
            "19210",
            "--size",
            "1280x720",
            "--capture-mode",
            "ipc",
            "--scene",
            "/tmp/custom-scene",
            "--page-report",
            "/tmp/report.json",
            "--page-query",
            "?capture_ring=2&capture_inflight=1",
            "--duration-s",
            "12.5",
        ])
        .unwrap();
        assert_eq!(cfg.osc_port, 19201);
        assert_eq!((cfg.width, cfg.height), (1280, 720));
        assert_eq!(cfg.slots[0].page_port, Some(19210));
        assert_eq!(
            cfg.slots[0].scene_dir,
            Some(PathBuf::from("/tmp/custom-scene"))
        );
        assert_eq!(
            cfg.slots[0].page_report,
            Some(PathBuf::from("/tmp/report.json"))
        );
        assert_eq!(
            cfg.slots[0].page_query,
            Some("capture_ring=2&capture_inflight=1".to_string())
        );
        assert_eq!(cfg.duration_s, Some(12.5));
    }

    #[test]
    fn rejects_invalid_page_report_args() {
        for args in [
            vec!["three-host", "--syphon-name", "THREE_TEST", "--page-report"],
            vec![
                "three-host",
                "--syphon-name",
                "THREE_TEST",
                "--page-report",
                "",
            ],
        ] {
            let err = parse_args(args).unwrap_err();
            assert!(err.contains("--page-report"));
        }
    }
}
