use serde::Deserialize;
use serde_json::{json, Value};
use std::collections::HashMap;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::Duration;

pub const MAX_BODY_BYTES: usize = 65_536;
const MAX_HEADER_LINES: usize = 64;
const MAX_HEADER_LINE_BYTES: usize = 8192;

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
    pub body: Vec<u8>,
}

impl HttpResponse {
    pub fn json(status: u16, value: &Value) -> Self {
        let mut body = serde_json::to_vec(value).unwrap_or_else(|_| b"{}".to_vec());
        body.push(b'\n');
        Self { status, body }
    }

    pub fn error(status: u16, message: impl Into<String>) -> Self {
        Self::json(status, &json!({ "error": message.into() }))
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

pub trait SlotApiHandler: Send + Sync + 'static {
    fn get_state(&self, slot: &str) -> HttpResponse;
    fn switch_scene(&self, slot: &str, req: SceneSwitchRequest) -> HttpResponse;
    fn reload_slot(&self, slot: &str) -> HttpResponse;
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
        400 => "Bad Request",
        403 => "Forbidden",
        404 => "Not Found",
        405 => "Method Not Allowed",
        413 => "Payload Too Large",
        415 => "Unsupported Media Type",
        500 => "Internal Server Error",
        503 => "Service Unavailable",
        _ => "Error",
    }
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

    if req.method.eq_ignore_ascii_case("POST") {
        if !matches!(path_only, "/api/scene" | "/api/reload" | "/api/quit") {
            return HttpResponse::error(404, format!("unknown path '{path_only}'"));
        }
        if !is_json_content_type(req.headers.get("content-type").map(String::as_str)) {
            return HttpResponse::error(415, "Content-Type must be application/json");
        }
    }

    match (req.method.as_str(), path_only) {
        ("GET", "/api/state") => handler.get_state(slot),
        ("POST", "/api/scene") => {
            if req.body.is_empty() {
                return HttpResponse::error(400, "JSON body required");
            }
            match serde_json::from_slice::<SceneSwitchRequest>(&req.body) {
                Ok(parsed) => handler.switch_scene(slot, parsed),
                Err(e) => HttpResponse::error(400, format!("invalid JSON body: {e}")),
            }
        }
        ("POST", "/api/reload") => {
            if !req.body.is_empty() {
                if let Err(e) = serde_json::from_slice::<EmptyRequest>(&req.body) {
                    return HttpResponse::error(400, format!("invalid JSON body: {e}"));
                }
            }
            handler.reload_slot(slot)
        }
        ("POST", "/api/quit") => {
            if !req.body.is_empty() {
                if let Err(e) = serde_json::from_slice::<EmptyRequest>(&req.body) {
                    return HttpResponse::error(400, format!("invalid JSON body: {e}"));
                }
            }
            handler.quit_host()
        }
        (_, "/api/state" | "/api/scene" | "/api/reload" | "/api/quit") => {
            HttpResponse::error(405, format!("method '{}' not allowed for '{path_only}'", req.method))
        }
        _ => HttpResponse::error(404, format!("unknown path '{path_only}'")),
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
    let header = format!(
        "HTTP/1.1 {} {}\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: {}\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n",
        resp.status,
        status_reason(resp.status),
        resp.body.len()
    );
    let _ = stream.write_all(header.as_bytes());
    let _ = stream.write_all(&resp.body);
    let _ = stream.flush();
}

pub struct HttpServerHandle {
    pub port: u16,
    pub join: std::thread::JoinHandle<()>,
}

impl HttpServerHandle {
    pub fn shutdown_and_join(self) {
        // Wake blocking accept() immediately on loopback.
        let _ = TcpStream::connect_timeout(
            &std::net::SocketAddr::from(([127, 0, 0, 1], self.port)),
            Duration::from_millis(100),
        );
        let _ = self.join.join();
    }
}

pub fn start_slot_http_server(
    slot: String,
    port: u16,
    handler: Arc<dyn SlotApiHandler>,
    shutdown: Arc<AtomicBool>,
) -> Result<HttpServerHandle, String> {
    let addr = format!("127.0.0.1:{port}");
    let listener =
        TcpListener::bind(&addr).map_err(|e| format!("failed to bind HTTP {addr} for slot '{slot}': {e}"))?;

    eprintln!("three-host: slot '{slot}' control API listening on http://{addr}");

    let slot_for_thread = slot.clone();
    let handle = std::thread::Builder::new()
        .name(format!("http-slot-{slot}"))
        .spawn(move || {
            for incoming in listener.incoming() {
                if shutdown.load(Ordering::Relaxed) {
                    break;
                }
                match incoming {
                    Ok(mut stream) => {
                        let _ = stream.set_read_timeout(Some(Duration::from_secs(2)));
                        let _ = stream.set_write_timeout(Some(Duration::from_secs(2)));
                        let resp = match parse_http_stream(&mut stream) {
                            Ok(req) => dispatch_request(&req, port, &slot_for_thread, &*handler),
                            Err(err_resp) => err_resp,
                        };
                        write_http_response(&mut stream, &resp);
                    }
                    Err(err) => {
                        if !shutdown.load(Ordering::Relaxed) {
                            eprintln!("three-host: HTTP accept error on slot '{slot_for_thread}': {err}");
                        }
                        std::thread::sleep(Duration::from_millis(25));
                    }
                }
            }
        })
        .map_err(|e| format!("spawn HTTP listener for slot '{slot}': {e}"))?;

    Ok(HttpServerHandle { port, join: handle })
}

#[cfg(test)]
mod tests {
    use super::*;

    struct MockHandler;
    impl SlotApiHandler for MockHandler {
        fn get_state(&self, slot: &str) -> HttpResponse {
            HttpResponse::json(200, &json!({ "slot": slot, "generation": 1 }))
        }
        fn switch_scene(&self, slot: &str, _req: SceneSwitchRequest) -> HttpResponse {
            HttpResponse::json(200, &json!({ "slot": slot, "generation": 2 }))
        }
        fn reload_slot(&self, slot: &str) -> HttpResponse {
            HttpResponse::json(200, &json!({ "slot": slot, "generation": 3 }))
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
    fn enforces_http_guards_across_routes() {
        let h = MockHandler;
        let port = 19210;

        let cases = [
            (
                "valid_get_state",
                mk_req("GET", "/api/state", Some("127.0.0.1:19210"), None, ""),
                200,
            ),
            (
                "valid_localhost_host",
                mk_req("GET", "/api/state", Some("localhost:19210"), None, ""),
                200,
            ),
            (
                "foreign_host_403",
                mk_req("GET", "/api/state", Some("evil.example"), None, ""),
                403,
            ),
            (
                "missing_host_403",
                mk_req("GET", "/api/state", None, None, ""),
                403,
            ),
            (
                "wrong_port_host_403",
                mk_req("GET", "/api/state", Some("127.0.0.1:9999"), None, ""),
                403,
            ),
            (
                "post_text_plain_415",
                mk_req("POST", "/api/reload", Some("127.0.0.1:19210"), Some("text/plain"), "{}"),
                415,
            ),
            (
                "post_missing_ct_415",
                mk_req("POST", "/api/scene", Some("127.0.0.1:19210"), None, r#"{"dir":"embedded"}"#),
                415,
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
            ),
            (
                "unknown_get_path_404",
                mk_req("GET", "/nope", Some("127.0.0.1:19210"), None, ""),
                404,
            ),
            (
                "unknown_post_path_404",
                mk_req("POST", "/api/nope", Some("127.0.0.1:19210"), Some("application/json"), "{}"),
                404,
            ),
            (
                "wrong_method_405",
                mk_req("DELETE", "/api/state", Some("127.0.0.1:19210"), None, ""),
                405,
            ),
        ];

        for (label, req, want) in cases {
            let resp = dispatch_request(&req, port, "a", &h);
            assert_eq!(
                resp.status,
                want,
                "{label}: got {} ({})",
                resp.status,
                String::from_utf8_lossy(&resp.body)
            );
        }
    }
}
