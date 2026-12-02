"""Standard-library helpers for three/kit control-page and conformance tests.

Provides:
- Minimal RFC-6455 WebSocket + CDP client targeting tools/chrome_shared.py directly.
- OSC 1.0 message and #bundle UDP encoders (single, multi-message, 1->0 pulses).
- Machine load/trustworthiness reader via tools/vj_status.py.
- BMP reader and 4-metric RGB delta calculator (MAD, 16x9 max-tile, changed fraction, max signed bias).
"""
import base64
import hashlib
import json
import os
import socket
import struct
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IGN_DITHER_THRESH = 6.0


def vj_status():
    """Returns load_1m and fps_trustworthy from tools/vj_status.py (same as make status)."""
    r = subprocess.run(
        ["python3", os.path.join(ROOT, "tools", "vj_status.py")],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(r.stdout)
    return {
        "load_1m": data.get("load_1m"),
        "fps_trustworthy": bool(data.get("fps_trustworthy", False)),
        "blender_pids": data.get("blender_pids", []),
        "godot_pids": data.get("godot_pids", []),
    }


def _pad4(b):
    rem = len(b) % 4
    return b if rem == 0 else b + b"\x00" * (4 - rem)


def encode_osc_message(addr, args):
    """Encodes an OSC 1.0 message supporting float, int, and bool arguments."""
    out = bytearray(_pad4(addr.encode("utf-8") + b"\x00"))
    tags = [","]
    payload = bytearray()
    for a in args:
        if isinstance(a, bool):
            tags.append("T" if a else "F")
        elif isinstance(a, int):
            tags.append("i")
            payload += struct.pack(">i", a)
        else:
            tags.append("f")
            payload += struct.pack(">f", float(a))
    out += _pad4("".join(tags).encode("ascii") + b"\x00")
    out += payload
    return bytes(out)


def encode_osc_bundle(messages):
    """Encodes an OSC 1.0 #bundle with immediate timetag (0, 1) and ordered (addr, args) messages."""
    out = bytearray(b"#bundle\x00")
    out += struct.pack(">II", 0, 1)
    for addr, args in messages:
        raw = encode_osc_message(addr, args)
        out += struct.pack(">i", len(raw))
        out += raw
    return bytes(out)


def send_udp(port, payload):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.sendto(payload, ("127.0.0.1", int(port)))
    finally:
        s.close()


def send_osc_value(port, addr, value):
    send_udp(port, encode_osc_message(addr, [value]))


def parse_bmp_rgb(bmp_bytes):
    """Parses a 24-bit BGR or 32-bit BGRA uncompressed BMP into (width, height, top_down_rgb_bytes)."""
    if len(bmp_bytes) < 54 or bmp_bytes[:2] != b"BM":
        raise ValueError("not a valid BMP header")
    data_offset = struct.unpack_from("<I", bmp_bytes, 10)[0]
    w, h_signed = struct.unpack_from("<ii", bmp_bytes, 18)
    bpp = struct.unpack_from("<H", bmp_bytes, 28)[0]
    if bpp not in (24, 32) or w <= 0 or h_signed == 0:
        raise ValueError(f"unsupported BMP geometry {w}x{h_signed} bpp={bpp}")
    bottom_up = h_signed > 0
    h = abs(h_signed)
    bytes_pp = bpp // 8
    row_stride = ((w * bytes_pp) + 3) & ~3
    rgb = bytearray(w * h * 3)
    for y in range(h):
        src_y = (h - 1 - y) if bottom_up else y
        src_base = data_offset + src_y * row_stride
        dst_base = y * w * 3
        row = bmp_bytes[src_base : src_base + w * bytes_pp]
        # BGR(A) -> RGB
        rgb[dst_base : dst_base + w * 3 : 3] = row[2::bytes_pp]
        rgb[dst_base + 1 : dst_base + w * 3 : 3] = row[1::bytes_pp]
        rgb[dst_base + 2 : dst_base + w * 3 : 3] = row[0::bytes_pp]
    return w, h, bytes(rgb)


def png_to_small_rgb(png_path, width=320, height=180):
    """Converts a captured PNG to an area-downsampled top-down RGB buffer via macOS sips."""
    fd, tmp_bmp = tempfile.mkstemp(prefix="bossi3dj-rgb-", suffix=".bmp")
    os.close(fd)
    try:
        subprocess.run(
            ["sips", "-z", str(height), str(width), "-s", "format", "bmp", png_path, "--out", tmp_bmp],
            capture_output=True,
            check=True,
        )
        with open(tmp_bmp, "rb") as f:
            return parse_bmp_rgb(f.read())
    finally:
        try:
            os.remove(tmp_bmp)
        except OSError:
            pass


def compute_rgb_metrics(rgb_a, rgb_b, width, height):
    """Computes the 4 complementary RGB metrics between two equal-size top-down RGB byte buffers."""
    n_px = width * height
    if n_px == 0 or len(rgb_a) != n_px * 3 or len(rgb_b) != n_px * 3:
        return {"mad": 0.0, "max_tile_delta": 0.0, "changed_frac": 0.0, "max_signed_bias": 0.0}

    abs_r = abs_g = abs_b = 0
    sig_r = sig_g = sig_b = 0
    changed = 0
    cols, rows = 16, 9
    tile_sum = [0] * (cols * rows)
    tile_cnt = [0] * (cols * rows)
    thresh = int(IGN_DITHER_THRESH)

    mv_a = memoryview(rgb_a)
    mv_b = memoryview(rgb_b)

    for y in range(height):
        ty_off = ((y * rows) // height) * cols
        row_off = y * width * 3
        for x in range(width):
            p = row_off + x * 3
            dr = mv_b[p] - mv_a[p]
            dg = mv_b[p + 1] - mv_a[p + 1]
            db = mv_b[p + 2] - mv_a[p + 2]
            sig_r += dr
            sig_g += dg
            sig_b += db
            ar = -dr if dr < 0 else dr
            ag = -dg if dg < 0 else dg
            ab = -db if db < 0 else db
            abs_r += ar
            abs_g += ag
            abs_b += ab
            mc = ar if ar >= ag else ag
            if ab > mc:
                mc = ab
            if mc > thresh:
                changed += 1
            ti = ty_off + (x * cols) // width
            tile_sum[ti] += mc
            tile_cnt[ti] += 1

    inv = 1.0 / n_px
    mad = max(abs_r, abs_g, abs_b) * inv
    max_signed_bias = max(abs(sig_r), abs(sig_g), abs(sig_b)) * inv
    changed_frac = changed * inv
    max_tile = 0.0
    for i in range(cols * rows):
        if tile_cnt[i] > 0:
            v = tile_sum[i] / tile_cnt[i]
            if v > max_tile:
                max_tile = v

    return {
        "mad": round(mad, 4),
        "max_tile_delta": round(max_tile, 4),
        "changed_frac": round(changed_frac, 6),
        "max_signed_bias": round(max_signed_bias, 4),
    }


def metrics_max(a, b):
    return {
        "mad": max(a["mad"], b["mad"]),
        "max_tile_delta": max(a["max_tile_delta"], b["max_tile_delta"]),
        "changed_frac": max(a["changed_frac"], b["changed_frac"]),
        "max_signed_bias": max(a["max_signed_bias"], b["max_signed_bias"]),
    }


def evaluate_against_floor(delta, floor, noise_factor=2.0):
    specs = (
        ("mad", 0.08, 0.02),
        ("max_tile_delta", 0.60, 0.15),
        ("changed_frac", 0.0005, 0.0002),
        ("max_signed_bias", 0.03, 0.01),
    )
    clears = False
    best_ratio = 0.0
    best_metric = "mad"
    for key, min_abs, eps in specs:
        val = delta[key]
        fl = floor[key]
        if val >= max(min_abs, noise_factor * fl):
            clears = True
        r = val / max(fl, eps)
        if r > best_ratio:
            best_ratio = r
            best_metric = key
    return clears, round(best_ratio, 2), best_metric


class CdpSession:
    """Direct RFC-6455 WebSocket CDP client against tools/chrome_shared.py (no external deps)."""

    def __init__(self, port=19222):
        self.port = int(port)
        self.base = f"http://127.0.0.1:{self.port}"
        self.target = None
        self.sock = None
        self._buf = bytearray()
        self._next_id = 0
        self.console_errors = []
        self.page_exceptions = []
        self.http_errors = []
        self.loading_failures = []

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *exc):
        self.close()

    def open(self):
        # Ensure shared headless Chrome is running.
        subprocess.run(
            ["python3", os.path.join(ROOT, "tools", "chrome_shared.py"), "start"],
            capture_output=True,
            text=True,
            check=True,
        )
        req = urllib.request.Request(f"{self.base}/json/new?about:blank", method="PUT")
        with urllib.request.urlopen(req, timeout=5) as r:
            self.target = json.loads(r.read().decode("utf-8"))
        ws_url = self.target["webSocketDebuggerUrl"]
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or self.port
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")

        self.sock = socket.create_connection((host, port), timeout=15)
        self.sock.settimeout(15)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")
        self.sock.sendall(handshake)

        header_buf = bytearray()
        while b"\r\n\r\n" not in header_buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("CDP WebSocket handshake closed early")
            header_buf += chunk
        sep = header_buf.index(b"\r\n\r\n")
        head = header_buf[:sep].decode("utf-8", "replace")
        self._buf = bytearray(header_buf[sep + 4 :])
        if " 101 " not in head.splitlines()[0]:
            raise RuntimeError(f"CDP WebSocket upgrade failed: {head.splitlines()[0]}")
        expected_accept = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected_accept not in head:
            raise RuntimeError("CDP WebSocket Sec-WebSocket-Accept mismatch")

        self.send("Page.enable")
        self.send("Runtime.enable")
        self.send("Network.enable")

    def close(self):
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
        if self.target and self.target.get("id"):
            try:
                urllib.request.urlopen(f"{self.base}/json/close/{self.target['id']}", timeout=3).read()
            except Exception:
                pass
            self.target = None

    def _recv_exact(self, n):
        while len(self._buf) < n:
            chunk = self.sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise RuntimeError("CDP WebSocket closed while reading frame")
            self._buf += chunk
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_ws_frame(self, text, opcode=1):
        data = text.encode("utf-8") if isinstance(text, str) else text
        mask = os.urandom(4)
        header = bytearray([0x80 | opcode])
        length = len(data)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header += struct.pack("!H", length)
        else:
            header.append(0x80 | 127)
            header += struct.pack("!Q", length)
        header += mask
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.sock.sendall(bytes(header) + masked)

    def _read_ws_message(self):
        chunks = []
        while True:
            b0, b1 = self._recv_exact(2)
            fin = (b0 & 0x80) != 0
            opcode = b0 & 0x0F
            masked = (b1 & 0x80) != 0
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask = self._recv_exact(4) if masked else None
            payload = self._recv_exact(length)
            if mask:
                payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
            if opcode == 8:
                raise RuntimeError("CDP WebSocket closed by peer")
            if opcode == 9:
                self._send_ws_frame(payload, opcode=10)
                continue
            if opcode == 10:
                continue
            chunks.append(payload)
            if fin:
                return b"".join(chunks).decode("utf-8", "replace")

    def _record_event(self, msg):
        method = msg.get("method")
        params = msg.get("params") or {}
        if method == "Runtime.consoleAPICalled":
            if params.get("type") == "error":
                args = [a.get("value", a.get("description", "")) for a in params.get("args", [])]
                self.console_errors.append(" ".join(str(x) for x in args))
        elif method == "Runtime.exceptionThrown":
            details = params.get("exceptionDetails") or {}
            self.page_exceptions.append(details.get("text") or json.dumps(details))
        elif method == "Network.responseReceived":
            resp = params.get("response") or {}
            status = int(resp.get("status") or 0)
            if status >= 400:
                self.http_errors.append({"url": resp.get("url"), "status": status})
        elif method == "Network.loadingFailed":
            if not params.get("canceled"):
                self.loading_failures.append(params.get("errorText") or "loadingFailed")

    def send(self, method, params=None, timeout=15.0):
        self._next_id += 1
        req_id = self._next_id
        self.sock.settimeout(timeout)
        self._send_ws_frame(json.dumps({"id": req_id, "method": method, "params": params or {}}))
        while True:
            raw = self._read_ws_message()
            msg = json.loads(raw)
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result") or {}
            self._record_event(msg)

    def clear_errors(self):
        self.console_errors.clear()
        self.page_exceptions.clear()
        self.http_errors.clear()
        self.loading_failures.clear()

    def set_viewport(self, width, height, scale=1):
        self.send(
            "Emulation.setDeviceMetricsOverride",
            {"width": int(width), "height": int(height), "deviceScaleFactor": scale, "mobile": False},
        )

    def navigate(self, url, wait_s=1.0):
        self.send("Page.navigate", {"url": url})
        time.sleep(wait_s)

    def evaluate(self, expression, await_promise=True):
        res = self.send(
            "Runtime.evaluate",
            {"expression": expression, "awaitPromise": await_promise, "returnByValue": True},
        )
        if res.get("exceptionDetails"):
            raise RuntimeError(f"JS exception: {res['exceptionDetails']}")
        return (res.get("result") or {}).get("value")

    def dispatch_mouse(self, event_type, x, y, button="left", buttons=1, click_count=1):
        self.send(
            "Input.dispatchMouseEvent",
            {
                "type": event_type,
                "x": float(x),
                "y": float(y),
                "button": button,
                "buttons": int(buttons),
                "clickCount": int(click_count),
            },
        )

    def screenshot_png(self, out_path, full_page=False):
        params = {"format": "png"}
        if full_page:
            params["captureBeyondViewport"] = True
            metrics = self.send("Page.getLayoutMetrics")
            cs = metrics.get("contentSize") or {}
            if cs.get("width") and cs.get("height"):
                params["clip"] = {
                    "x": 0,
                    "y": 0,
                    "width": cs["width"],
                    "height": cs["height"],
                    "scale": 1,
                }
        res = self.send("Page.captureScreenshot", params)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(base64.b64decode(res["data"]))
