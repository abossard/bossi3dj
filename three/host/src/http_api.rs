use serde::Deserialize;
use serde_json::{json, Value};
use std::collections::{BTreeMap, HashMap};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{mpsc, Arc, Mutex};
use std::time::Duration;

pub const MAX_BODY_BYTES: usize = 65_536;
const MAX_HEADER_LINES: usize = 64;
const MAX_HEADER_LINE_BYTES: usize = 8192;
const HTTP_WORKERS_PER_SLOT: usize = 4;
const HTTP_QUEUE_BOUND: usize = 32;

#[derive(Debug, Clone)]
pub struct HttpRequest {
    pub method: String,
    pub path: String,
    pub headers: HashMap<String, String>,
    pub body: Vec<u8>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HttpResponse {
    pub status: u16,
    pub content_type: &'static str,
    pub extra_headers: Vec<(&'static str, String)>,
    pub body: Vec<u8>,
}

impl HttpResponse {
    pub fn json(status: u16, value: &Value) -> Self {
        let mut body = serde_json::to_vec(value).unwrap_or_else(|_| b"{}".to_vec());
        body.push(b'\n');
        Self {
            status,
            content_type: "application/json; charset=utf-8",
            extra_headers: Vec::new(),
            body,
        }
    }

    pub fn error(status: u16, message: impl Into<String>) -> Self {
        Self::json(status, &json!({ "error": message.into() }))
    }

    pub fn bytes(status: u16, content_type: &'static str, body: Vec<u8>) -> Self {
        Self {
            status,
            content_type,
            extra_headers: Vec::new(),
            body,
        }
    }

    pub fn with_header(mut self, name: &'static str, value: impl Into<String>) -> Self {
        self.extra_headers.push((name, value.into()));
        self
    }
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SceneSwitchRequest {
    #[serde(default)]
    pub dir: Option<Value>,
    #[serde(default)]
    pub capture_mode: Option<String>,
    #[serde(default)]
    pub page_query: Option<String>,
    #[serde(default)]
    pub page_report: Option<String>,
    #[serde(default)]
    pub window_state: Option<String>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EmptyRequest {}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SetControlsRequest {
    pub values: BTreeMap<String, f64>,
    #[serde(default)]
    pub hold: Option<bool>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct HoldControlsRequest {
    #[serde(default)]
    pub addresses: Option<Vec<String>>,
    pub on: bool,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct FireTriggerRequest {
    pub address: String,
    #[serde(default)]
    pub strength: Option<f64>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SimConfigRequest {
    pub on: bool,
    #[serde(default)]
    pub bpm: Option<f64>,
    #[serde(default)]
    pub shock_every: Option<u32>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PresetSaveRequest {
    pub name: String,
    #[serde(default)]
    pub values: Option<BTreeMap<String, f64>>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PresetRecallRequest {
    pub name: String,
    #[serde(default)]
    pub hold: Option<bool>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PresetDeleteRequest {
    pub name: String,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct CheckStartRequest {
    #[serde(default)]
    pub only: Option<Vec<String>>,
}

pub trait SlotApiHandler: Send + Sync + 'static {
    fn get_page_asset(&self, path: &str) -> HttpResponse;
    fn get_state(&self, slot: &str) -> HttpResponse;
    fn get_frame_bmp(&self, slot: &str) -> HttpResponse;
    fn get_presets(&self, slot: &str) -> HttpResponse;
    fn get_check(&self, slot: &str) -> HttpResponse;
    fn switch_scene(&self, slot: &str, req: SceneSwitchRequest) -> HttpResponse;
    fn reload_slot(&self, slot: &str) -> HttpResponse;
    fn set_controls(&self, slot: &str, req: SetControlsRequest) -> HttpResponse;
    fn hold_controls(&self, slot: &str, req: HoldControlsRequest) -> HttpResponse;
    fn fire_trigger(&self, slot: &str, req: FireTriggerRequest) -> HttpResponse;
    fn reset_defaults(&self, slot: &str) -> HttpResponse;
    fn set_sim(&self, slot: &str, req: SimConfigRequest) -> HttpResponse;
    fn save_preset(&self, slot: &str, req: PresetSaveRequest) -> HttpResponse;
    fn recall_preset(&self, slot: &str, req: PresetRecallRequest) -> HttpResponse;
    fn delete_preset(&self, slot: &str, req: PresetDeleteRequest) -> HttpResponse;
    fn start_check(&self, slot: &str, req: CheckStartRequest) -> HttpResponse;
    fn abort_check(&self, slot: &str) -> HttpResponse;
    fn quit_host(&self) -> HttpResponse;
}

/// Validates Host header against localhost / 127.0.0.1 / [::1] on this port (or port-less loopback).
pub fn is_allowed_host(host_header: Option<&str>, port: u16) -> bool {
    let Some(raw) = host_header else {
        return false;
    };
    let h = raw.trim().to_ascii_lowercase();
    if h.is_empty() {
        return false;
    }
    let with_port_ip = format!("127.0.0.1:{port}");
    let with_port_lh = format!("localhost:{port}");
    let with_port_v6 = format!("[::1]:{port}");
    h == with_port_ip
        || h == with_port_lh
        || h == with_port_v6
        || h == "127.0.0.1"
        || h == "localhost"
        || h == "[::1]"
}

/// Accepts `application/json` with optional parameters (e.g. `; charset=utf-8`).
pub fn is_json_content_type(ct_header: Option<&str>) -> bool {
    let Some(raw) = ct_header else {
        return false;
    };
    let media_type = raw.split(';').next().unwrap_or("").trim();
    media_type.eq_ignore_ascii_case("application/json")
}

fn status_reason(status: u16) -> &'static str {
    match status {
        200 => "OK",
        204 => "No Content",
        400 => "Bad Request",
        403 => "Forbidden",
        404 => "Not Found",
        405 => "Method Not Allowed",
        409 => "Conflict",
        413 => "Payload Too Large",
        415 => "Unsupported Media Type",
        500 => "Internal Server Error",
        503 => "Service Unavailable",
        _ => "Error",
    }
}

fn is_known_route(path: &str) -> bool {
    matches!(
        path,
        "/" | "/index.html"
            | "/page.css"
            | "/page.js"
            | "/api/state"
            | "/api/frame.bmp"
            | "/api/presets"
            | "/api/presets/recall"
            | "/api/presets/delete"
            | "/api/check"
            | "/api/check/abort"
            | "/api/scene"
            | "/api/reload"
            | "/api/quit"
            | "/api/set"
            | "/api/hold"
            | "/api/fire"
            | "/api/defaults"
            | "/api/sim"
    )
}

fn parse_empty_or_unit(body: &[u8]) -> Result<(), HttpResponse> {
    if !body.is_empty() {
        serde_json::from_slice::<EmptyRequest>(body)
            .map_err(|e| HttpResponse::error(400, format!("invalid JSON body: {e}")))?;
    }
    Ok(())
}

/// Pure route and HTTP guard dispatcher, independent of sockets so unit tests cover every guard.
pub fn dispatch_request(
    req: &HttpRequest,
    port: u16,
    slot: &str,
    handler: &dyn SlotApiHandler,
) -> HttpResponse {
    if !is_allowed_host(req.headers.get("host").map(String::as_str), port) {
        return HttpResponse::error(403, "forbidden Host header");
    }

    let path_only = req.path.split('?').next().unwrap_or(&req.path);

    if !is_known_route(path_only) {
        return HttpResponse::error(404, format!("unknown path '{path_only}'"));
    }

    if req.method.eq_ignore_ascii_case("POST") {
        let is_post_route = matches!(
            path_only,
            "/api/scene"
                | "/api/reload"
                | "/api/quit"
                | "/api/set"
                | "/api/hold"
                | "/api/fire"
                | "/api/defaults"
                | "/api/sim"
                | "/api/presets"
                | "/api/presets/recall"
                | "/api/presets/delete"
                | "/api/check"
                | "/api/check/abort"
        );
        if !is_post_route {
            return HttpResponse::error(
                405,
                format!("method '{}' not allowed for '{path_only}'", req.method),
            );
        }
        if !is_json_content_type(req.headers.get("content-type").map(String::as_str)) {
            return HttpResponse::error(415, "Content-Type must be application/json");
        }
    }

    match (req.method.as_str(), path_only) {
        ("GET", "/" | "/index.html" | "/page.css" | "/page.js") => {
            handler.get_page_asset(path_only)
        }
        ("GET", "/api/state") => handler.get_state(slot),
        ("GET", "/api/frame.bmp") => handler.get_frame_bmp(slot),
        ("GET", "/api/presets") => handler.get_presets(slot),
        ("GET", "/api/check") => handler.get_check(slot),
        ("POST", "/api/scene") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<SceneSwitchRequest>(&req.body) {
                Ok(parsed) => handler.switch_scene(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/reload") => match parse_empty_or_unit(&req.body) {
            Ok(()) => handler.reload_slot(slot),
            Err(r) => r,
        },
        ("POST", "/api/quit") => match parse_empty_or_unit(&req.body) {
            Ok(()) => handler.quit_host(),
            Err(r) => r,
        },
        ("POST", "/api/set") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<SetControlsRequest>(&req.body) {
                Ok(parsed) => handler.set_controls(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/hold") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<HoldControlsRequest>(&req.body) {
                Ok(parsed) => handler.hold_controls(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/fire") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<FireTriggerRequest>(&req.body) {
                Ok(parsed) => handler.fire_trigger(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/defaults") => match parse_empty_or_unit(&req.body) {
            Ok(()) => handler.reset_defaults(slot),
            Err(r) => r,
        },
        ("POST", "/api/sim") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<SimConfigRequest>(&req.body) {
                Ok(parsed) => handler.set_sim(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/presets") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<PresetSaveRequest>(&req.body) {
                Ok(parsed) => handler.save_preset(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/presets/recall") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<PresetRecallRequest>(&req.body) {
                Ok(parsed) => handler.recall_preset(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/presets/delete") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<PresetDeleteRequest>(&req.body) {
                Ok(parsed) => handler.delete_preset(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/check") => {
            let parsed = if req.body.is_empty() {
                CheckStartRequest { only: None }
            } else {
                match serde_json::from_slice::<CheckStartRequest>(&req.body) {
                    Ok(p) => p,
                    Err(e) => return HttpResponse::error(400, format!("invalid JSON body: {e}")),
                }
            };
            handler.start_check(slot, parsed)
        }
        ("POST", "/api/check/abort") => match parse_empty_or_unit(&req.body) {
            Ok(()) => handler.abort_check(slot),
            Err(r) => r,
        },
        _ => HttpResponse::error(
            405,
            format!("method '{}' not allowed for '{path_only}'", req.method),
        ),
    }
}

fn read_line_bounded<R: BufRead>(reader: &mut R, limit: usize) -> Result<Option<String>, u16> {
    let mut buf = Vec::new();
    let mut total = 0usize;
    loop {
        let avail = reader.fill_buf().map_err(|_| 400u16)?;
        if avail.is_empty() {
            if buf.is_empty() {
                return Ok(None);
            }
            break;
        }
        if let Some(nl) = avail.iter().position(|&b| b == b'\n') {
            let take = nl + 1;
            if total + take > limit {
                return Err(413);
            }
            buf.extend_from_slice(&avail[..take]);
            reader.consume(take);
            break;
        }
        let n = avail.len();
        if total + n > limit {
            return Err(413);
        }
        buf.extend_from_slice(avail);
        total += n;
        reader.consume(n);
    }
    let s = String::from_utf8(buf).map_err(|_| 400u16)?;
    Ok(Some(s.trim_end_matches(['\r', '\n']).to_string()))
}

fn parse_http_stream(stream: &mut TcpStream) -> Result<HttpRequest, HttpResponse> {
    let mut reader = BufReader::new(stream);
    let Some(req_line) = read_line_bounded(&mut reader, MAX_HEADER_LINE_BYTES)
        .map_err(|code| HttpResponse::error(code, "malformed request line"))?
    else {
        return Err(HttpResponse::error(400, "empty request"));
    };

    let mut parts = req_line.split_whitespace();
    let method = parts
        .next()
        .ok_or_else(|| HttpResponse::error(400, "missing HTTP method"))?
        .to_string();
    let path = parts
        .next()
        .ok_or_else(|| HttpResponse::error(400, "missing HTTP path"))?
        .to_string();
    let _version = parts
        .next()
        .ok_or_else(|| HttpResponse::error(400, "missing HTTP version"))?;

    let mut headers = HashMap::new();
    for _ in 0..MAX_HEADER_LINES {
        let line = read_line_bounded(&mut reader, MAX_HEADER_LINE_BYTES)
            .map_err(|code| HttpResponse::error(code, "header line too long or malformed"))?;
        let Some(line) = line else {
            break;
        };
        if line.is_empty() {
            break;
        }
        if let Some((k, v)) = line.split_once(':') {
            headers.insert(k.trim().to_ascii_lowercase(), v.trim().to_string());
        }
    }

    let content_len: usize = match headers.get("content-length") {
        Some(raw) => raw
            .parse::<usize>()
            .map_err(|_| HttpResponse::error(400, "invalid Content-Length"))?,
        None => 0,
    };
    if content_len > MAX_BODY_BYTES {
        return Err(HttpResponse::error(
            413,
            format!("request body exceeds limit ({MAX_BODY_BYTES} bytes)"),
        ));
    }

    let mut body = vec![0u8; content_len];
    if content_len > 0 {
        reader
            .read_exact(&mut body)
            .map_err(|_| HttpResponse::error(400, "incomplete request body"))?;
    }

    Ok(HttpRequest {
        method,
        path,
        headers,
        body,
    })
}

fn write_http_response(stream: &mut TcpStream, resp: &HttpResponse) {
    let mut header = format!(
        "HTTP/1.1 {} {}\r\nContent-Type: {}\r\nContent-Length: {}\r\nCache-Control: no-store\r\nConnection: close\r\n",
        resp.status,
        status_reason(resp.status),
        resp.content_type,
        resp.body.len()
    );
    for (k, v) in &resp.extra_headers {
        header.push_str(k);
        header.push_str(": ");
        header.push_str(v);
        header.push_str("\r\n");
    }
    header.push_str("\r\n");
    let _ = stream.write_all(header.as_bytes());
    if !resp.body.is_empty() {
        let _ = stream.write_all(&resp.body);
    }
    let _ = stream.flush();
}

pub struct HttpServerHandle {
    pub port: u16,
    pub accept_join: std::thread::JoinHandle<()>,
    pub worker_joins: Vec<std::thread::JoinHandle<()>>,
}

impl HttpServerHandle {
    pub fn shutdown_and_join(self) {
        // Wake blocking accept() immediately on loopback.
        let _ = TcpStream::connect_timeout(
            &std::net::SocketAddr::from(([127, 0, 0, 1], self.port)),
            Duration::from_millis(100),
        );
        let _ = self.accept_join.join();
        for w in self.worker_joins {
            let _ = w.join();
        }
    }
}

pub fn start_slot_http_server(
    slot: String,
    port: u16,
    handler: Arc<dyn SlotApiHandler>,
    shutdown: Arc<AtomicBool>,
) -> Result<HttpServerHandle, String> {
    let addr = format!("127.0.0.1:{port}");
    let listener = TcpListener::bind(&addr)
        .map_err(|e| format!("failed to bind HTTP {addr} for slot '{slot}': {e}"))?;

    eprintln!(
        "three-host: slot '{slot}' control API listening on http://{addr} ({HTTP_WORKERS_PER_SLOT} workers)"
    );

    let (tx, rx) = mpsc::sync_channel::<TcpStream>(HTTP_QUEUE_BOUND);
    let rx = Arc::new(Mutex::new(rx));

    let mut worker_joins = Vec::with_capacity(HTTP_WORKERS_PER_SLOT);
    for wid in 0..HTTP_WORKERS_PER_SLOT {
        let rx_w = Arc::clone(&rx);
        let handler_w = Arc::clone(&handler);
        let slot_w = slot.clone();
        let shutdown_w = Arc::clone(&shutdown);
        let join = std::thread::Builder::new()
            .name(format!("http-{slot}-{wid}"))
            .spawn(move || loop {
                let stream_opt = {
                    let guard = match rx_w.lock() {
                        Ok(g) => g,
                        Err(_) => break,
                    };
                    guard.recv().ok()
                };
                let Some(mut stream) = stream_opt else {
                    break;
                };
                if shutdown_w.load(Ordering::Relaxed) {
                    break;
                }
                let _ = stream.set_read_timeout(Some(Duration::from_secs(2)));
                let _ = stream.set_write_timeout(Some(Duration::from_secs(2)));
                let resp = match parse_http_stream(&mut stream) {
                    Ok(req) => dispatch_request(&req, port, &slot_w, &*handler_w),
                    Err(err_resp) => err_resp,
                };
                write_http_response(&mut stream, &resp);
            })
            .map_err(|e| format!("spawn HTTP worker {wid} for slot '{slot}': {e}"))?;
        worker_joins.push(join);
    }

    let slot_for_accept = slot.clone();
    let accept_join = std::thread::Builder::new()
        .name(format!("http-accept-{slot}"))
        .spawn(move || {
            for incoming in listener.incoming() {
                if shutdown.load(Ordering::Relaxed) {
                    break;
                }
                match incoming {
                    Ok(stream) => {
                        if let Err(mpsc::TrySendError::Full(mut rejected)) = tx.try_send(stream) {
                            let _ = rejected.set_write_timeout(Some(Duration::from_millis(200)));
                            write_http_response(
                                &mut rejected,
                                &HttpResponse::error(503, "server busy"),
                            );
                        }
                    }
                    Err(err) => {
                        if !shutdown.load(Ordering::Relaxed) {
                            eprintln!(
                                "three-host: HTTP accept error on slot '{slot_for_accept}': {err}"
                            );
                        }
                        std::thread::sleep(Duration::from_millis(25));
                    }
                }
            }
            drop(tx);
        })
        .map_err(|e| format!("spawn HTTP accept thread for slot '{slot}': {e}"))?;

    Ok(HttpServerHandle {
        port,
        accept_join,
        worker_joins,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    struct MockHandler;
    impl SlotApiHandler for MockHandler {
        fn get_page_asset(&self, path: &str) -> HttpResponse {
            match path {
                "/" | "/index.html" => HttpResponse::bytes(200, "text/html; charset=utf-8", b"<html></html>".to_vec()),
                "/page.css" => HttpResponse::bytes(200, "text/css; charset=utf-8", b"body{}".to_vec()),
                _ => HttpResponse::bytes(200, "application/javascript; charset=utf-8", b"".to_vec()),
            }
        }
        fn get_state(&self, slot: &str) -> HttpResponse {
            HttpResponse::json(200, &json!({ "slot": slot, "generation": 1 }))
        }
        fn get_frame_bmp(&self, _slot: &str) -> HttpResponse {
            HttpResponse::bytes(200, "image/bmp", b"BM".to_vec())
        }
        fn get_presets(&self, _slot: &str) -> HttpResponse {
            HttpResponse::json(200, &json!({ "builtin": ["defaults"], "presets": {} }))
        }
        fn get_check(&self, _slot: &str) -> HttpResponse {
            HttpResponse::json(200, &json!({ "state": "idle" }))
        }
        fn switch_scene(&self, slot: &str, _req: SceneSwitchRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "slot": slot, "generation": 2 }))
        }
        fn reload_slot(&self, slot: &str) -> HttpResponse {
            HttpResponse::json(200, &json!({ "slot": slot, "generation": 3 }))
        }
        fn set_controls(&self, _slot: &str, _req: SetControlsRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn hold_controls(&self, _slot: &str, _req: HoldControlsRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn fire_trigger(&self, _slot: &str, _req: FireTriggerRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn reset_defaults(&self, _slot: &str) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn set_sim(&self, _slot: &str, _req: SimConfigRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn save_preset(&self, _slot: &str, _req: PresetSaveRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn recall_preset(&self, _slot: &str, _req: PresetRecallRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn delete_preset(&self, _slot: &str, _req: PresetDeleteRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn start_check(&self, _slot: &str, _req: CheckStartRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn abort_check(&self, _slot: &str) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
        fn quit_host(&self) -> HttpResponse {
            HttpResponse::json(200, &json!({ "ok": true }))
        }
    }

    fn mk_req(method: &str, path: &str, host: Option<&str>, ct: Option<&str>, body: &str) -> HttpRequest {
        let mut headers = HashMap::new();
        if let Some(h) = host {
            headers.insert("host".to_string(), h.to_string());
        }
        if let Some(c) = ct {
            headers.insert("content-type".to_string(), c.to_string());
        }
        HttpRequest {
            method: method.to_string(),
            path: path.to_string(),
            headers,
            body: body.as_bytes().to_vec(),
        }
    }

    #[test]
    fn enforces_http_guards_and_content_types_across_routes() {
        let h = MockHandler;
        let port = 19210;

        let cases = [
            (
                "get_root_html",
                mk_req("GET", "/", Some("127.0.0.1:19210"), None, ""),
                200,
                "text/html; charset=utf-8",
            ),
            (
                "get_frame_bmp",
                mk_req("GET", "/api/frame.bmp", Some("127.0.0.1:19210"), None, ""),
                200,
                "image/bmp",
            ),
            (
                "valid_get_state",
                mk_req("GET", "/api/state", Some("127.0.0.1:19210"), None, ""),
                200,
                "application/json; charset=utf-8",
            ),
            (
                "valid_localhost_host",
                mk_req("GET", "/api/state", Some("localhost:19210"), None, ""),
                200,
                "application/json; charset=utf-8",
            ),
            (
                "foreign_host_403",
                mk_req("GET", "/api/state", Some("evil.example"), None, ""),
                403,
                "application/json; charset=utf-8",
            ),
            (
                "missing_host_403",
                mk_req("GET", "/api/state", None, None, ""),
                403,
                "application/json; charset=utf-8",
            ),
            (
                "wrong_port_host_403",
                mk_req("GET", "/api/state", Some("127.0.0.1:9999"), None, ""),
                403,
                "application/json; charset=utf-8",
            ),
            (
                "post_text_plain_415",
                mk_req("POST", "/api/reload", Some("127.0.0.1:19210"), Some("text/plain"), "{}"),
                415,
                "application/json; charset=utf-8",
            ),
            (
                "post_missing_ct_415",
                mk_req("POST", "/api/set", Some("127.0.0.1:19210"), None, r#"{"values":{"/vj/level":0.5}}"#),
                415,
                "application/json; charset=utf-8",
            ),
            (
                "post_json_with_charset_200",
                mk_req(
                    "POST",
                    "/api/scene",
                    Some("127.0.0.1:19210"),
                    Some("application/json; charset=utf-8"),
                    r#"{"dir":"embedded"}"#,
                ),
                200,
                "application/json; charset=utf-8",
            ),
            (
                "post_set_200",
                mk_req(
                    "POST",
                    "/api/set",
                    Some("127.0.0.1:19210"),
                    Some("application/json"),
                    r#"{"values":{"/vj/level":0.8},"hold":true}"#,
                ),
                200,
                "application/json; charset=utf-8",
            ),
            (
                "post_set_unknown_field_400",
                mk_req(
                    "POST",
                    "/api/set",
                    Some("127.0.0.1:19210"),
                    Some("application/json"),
                    r#"{"values":{"/vj/level":0.8},"extra":1}"#,
                ),
                400,
                "application/json; charset=utf-8",
            ),
            (
                "post_fire_200",
                mk_req(
                    "POST",
                    "/api/fire",
                    Some("127.0.0.1:19210"),
                    Some("application/json"),
                    r#"{"address":"/vj/shock","strength":1.0}"#,
                ),
                200,
                "application/json; charset=utf-8",
            ),
            (
                "post_check_empty_200",
                mk_req("POST", "/api/check", Some("127.0.0.1:19210"), Some("application/json"), "{}"),
                200,
                "application/json; charset=utf-8",
            ),
            (
                "post_unknown_field_400",
                mk_req(
                    "POST",
                    "/api/scene",
                    Some("127.0.0.1:19210"),
                    Some("application/json"),
                    r#"{"dir":"embedded","bogus":1}"#,
                ),
                400,
                "application/json; charset=utf-8",
            ),
            (
                "post_malformed_json_400",
                mk_req(
                    "POST",
                    "/api/scene",
                    Some("127.0.0.1:19210"),
                    Some("application/json"),
                    "{not json",
                ),
                400,
                "application/json; charset=utf-8",
            ),
            (
                "post_reload_unknown_field_400",
                mk_req(
                    "POST",
                    "/api/reload",
                    Some("127.0.0.1:19210"),
                    Some("application/json"),
                    r#"{"extra":true}"#,
                ),
                400,
                "application/json; charset=utf-8",
            ),
            (
                "unknown_get_path_404",
                mk_req("GET", "/nope", Some("127.0.0.1:19210"), None, ""),
                404,
                "application/json; charset=utf-8",
            ),
            (
                "unknown_post_path_404",
                mk_req("POST", "/api/nope", Some("127.0.0.1:19210"), Some("application/json"), "{}"),
                404,
                "application/json; charset=utf-8",
            ),
            (
                "wrong_method_delete_state_405",
                mk_req("DELETE", "/api/state", Some("127.0.0.1:19210"), None, ""),
                405,
                "application/json; charset=utf-8",
            ),
            (
                "wrong_method_post_root_405",
                mk_req("POST", "/", Some("127.0.0.1:19210"), Some("application/json"), "{}"),
                405,
                "application/json; charset=utf-8",
            ),
            (
                "wrong_method_get_set_405",
                mk_req("GET", "/api/set", Some("127.0.0.1:19210"), None, ""),
                405,
                "application/json; charset=utf-8",
            ),
        ];

        for (label, req, want_status, want_ct) in cases {
            let resp = dispatch_request(&req, port, "a", &h);
            assert_eq!(
                resp.status,
                want_status,
                "{label}: got {} ({})",
                resp.status,
                String::from_utf8_lossy(&resp.body)
            );
            assert_eq!(resp.content_type, want_ct, "{label}: content-type mismatch");
        }
    }
}
