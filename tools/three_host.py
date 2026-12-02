#!/usr/bin/env python3
"""Start-or-attach controller for one long-lived multi-slot three-host daemon.

Usage:
    python3 tools/three_host.py start --slot a=three/kit/smoke/dist,THREE_TEST_A,19210 [--slot b=...]
    python3 tools/three_host.py scene SLOT DIR [--capture-mode ipc|sck] [--query Q] [--page-report PATH]
    python3 tools/three_host.py reload SLOT
    python3 tools/three_host.py status
    python3 tools/three_host.py stop
    python3 tools/three_host.py grab SLOT --out OUT.png

Standard library only. Uses fcntl.flock per port set so concurrent starts never launch two hosts,
and redirects three-host stdout/stderr to a log file (never an unread pipe).
"""
import argparse
import fcntl
import http.client
import json
import os
import signal
import socket
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST_BIN = os.path.join(ROOT, "three", "host", "target", "release", "three-host")
PROBE_BIN = os.path.join(ROOT, "three", "tests", "dist", "syphon_probe")
DEFAULT_OSC_PORT = 19201
DEFAULT_PAGE_PORTS = (19210, 19211)
CACHE_DIR = "/tmp/bossi3dj-three-host"


class HostError(RuntimeError):
    pass


def _canonical_dir(scene_dir):
    if scene_dir is None:
        return "embedded"
    s = str(scene_dir).strip()
    if not s or s == "embedded":
        return "embedded"
    return os.path.realpath(s)


def _normalize_query(q):
    if q is None:
        return None
    s = str(q).strip().lstrip("?")
    return s if s else None


def _normalize_report(p):
    if p is None:
        return None
    s = str(p).strip()
    return os.path.abspath(s) if s else None


def parse_slot_arg(raw):
    if "=" not in raw:
        raise HostError(f"invalid --slot '{raw}': expected NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT")
    name, rest = raw.split("=", 1)
    name = name.strip()
    parts = rest.split(",")
    if len(parts) != 3 or not name:
        raise HostError(f"invalid --slot '{raw}': expected NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT")
    scene_dir = _canonical_dir(parts[0])
    syphon_name = parts[1].strip()
    try:
        page_port = int(parts[2].strip())
    except ValueError as e:
        raise HostError(f"invalid PAGE_PORT in --slot '{raw}'") from e
    if not syphon_name or page_port <= 0 or page_port > 65535:
        raise HostError(f"invalid --slot '{raw}'")
    return {
        "name": name,
        "scene_dir": scene_dir,
        "syphon_name": syphon_name,
        "page_port": page_port,
    }


def _lock_path(osc_port, ports):
    os.makedirs(CACHE_DIR, exist_ok=True)
    port_tag = "-".join(str(p) for p in sorted(ports))
    return os.path.join(CACHE_DIR, f"host-{osc_port}-{port_tag}.lock")


def _state_file(osc_port):
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, f"host-{osc_port}.state.json")


def _log_file(osc_port):
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, f"host-{osc_port}.log")


def http_call(port, method, path, body=None, timeout=5.0, headers=None, host_header=None):
    conn = http.client.HTTPConnection("127.0.0.1", int(port), timeout=timeout)
    try:
        hdrs = dict(headers) if headers is not None else {}
        if method == "POST" and "Content-Type" not in hdrs and "content-type" not in {k.lower() for k in hdrs}:
            hdrs["Content-Type"] = "application/json"
        if host_header is not None:
            hdrs["Host"] = host_header
        payload = None
        if body is not None:
            payload = body if isinstance(body, (bytes, bytearray, str)) else json.dumps(body)
        conn.request(method, path, body=payload, headers=hdrs)
        resp = conn.getresponse()
        raw = resp.read()
        return resp.status, raw
    finally:
        conn.close()


def http_json(port, method, path, body=None, timeout=10.0):
    status, raw = http_call(port, method, path, body=body, timeout=timeout)
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise HostError(f"non-JSON HTTP {status} from 127.0.0.1:{port}{path}: {raw[:200]!r}") from e
    return status, data


def _port_listening(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.2)
    try:
        return s.connect_ex(("127.0.0.1", int(port))) == 0
    finally:
        s.close()


def probe_slot_state(port, timeout=2.0):
    """Returns (ok_three_host, state_dict_or_none, error_str_or_none)."""
    if not _port_listening(port):
        return False, None, None
    try:
        status, data = http_json(port, "GET", "/api/state", timeout=timeout)
    except Exception as e:
        return False, None, f"port {port} is open by an unrelated or unresponsive process: {e}"
    if status != 200 or not isinstance(data, dict) or not isinstance(data.get("host"), dict) or "pid" not in data["host"]:
        return False, None, f"port {port} responded HTTP {status} with non-three-host payload"
    return True, data, None


def _pid_alive(pid):
    try:
        os.kill(int(pid), 0)
    except OSError:
        return False
    # Guard against unreaped zombie processes on macOS (stat starts with 'Z').
    r = subprocess.run(["ps", "-o", "stat=", "-p", str(int(pid))], capture_output=True, text=True)
    stat = r.stdout.strip()
    if not stat or stat.startswith("Z"):
        return False
    return True


def _spawn_detached(cmd, log_path):
    """Double-fork launch so the daemon is reparented to PID 1 and never leaves a zombie in callers."""
    r_fd, w_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(r_fd)
        try:
            os.setsid()
            pid2 = os.fork()
            if pid2 == 0:
                os.close(w_fd)
                devnull = os.open(os.devnull, os.O_RDONLY)
                log_fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
                os.dup2(devnull, 0)
                os.dup2(log_fd, 1)
                os.dup2(log_fd, 2)
                if devnull > 2:
                    os.close(devnull)
                if log_fd > 2:
                    os.close(log_fd)
                os.execv(cmd[0], cmd)
                os._exit(127)
            else:
                os.write(w_fd, f"{pid2}\n".encode("ascii"))
                os.close(w_fd)
                os._exit(0)
        except Exception:
            os._exit(126)
    else:
        os.close(w_fd)
        try:
            data = b""
            while True:
                chunk = os.read(r_fd, 64)
                if not chunk:
                    break
                data += chunk
        finally:
            os.close(r_fd)
            os.waitpid(pid, 0)
        txt = data.decode("ascii", "replace").strip()
        if not txt.isdigit():
            raise HostError(f"failed to spawn detached three-host (pipe={txt!r})")
        return int(txt)


def _save_state_meta(osc_port, slots, pid, log_path):
    meta = {
        "osc_port": osc_port,
        "pid": pid,
        "log_path": log_path,
        "slots": {s["name"]: {"page_port": s["page_port"], "syphon_name": s["syphon_name"]} for s in slots},
    }
    p = _state_file(osc_port)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    os.replace(tmp, p)


def _load_state_meta(osc_port=DEFAULT_OSC_PORT):
    p = _state_file(osc_port)
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p))
    except Exception:
        return None


def _resolve_slot_port(slot_name, port=None, osc_port=DEFAULT_OSC_PORT):
    if port is not None:
        return int(port)
    meta = _load_state_meta(osc_port)
    if meta and slot_name in (meta.get("slots") or {}):
        return int(meta["slots"][slot_name]["page_port"])
    for p in DEFAULT_PAGE_PORTS:
        ok, st, _ = probe_slot_state(p)
        if ok and st:
            if st.get("slot") == slot_name:
                return p
            host_slots = (st.get("host") or {}).get("slots") or {}
            if slot_name in host_slots and host_slots[slot_name].get("page_port"):
                return int(host_slots[slot_name]["page_port"])
    raise HostError(f"cannot locate running port for slot '{slot_name}' (pass --port or run start first)")


def _wait_slot_live(port, expected_gen, capture_mode, timeout_s=20.0, pid=None, log_path=None, window_state=None):
    deadline = time.monotonic() + timeout_s
    last_state = None
    while time.monotonic() < deadline:
        if pid is not None and not _pid_alive(pid):
            tail = ""
            if log_path and os.path.exists(log_path):
                tail = open(log_path).read()[-1500:]
            raise HostError(f"three-host pid={pid} exited early: {tail}")
        ok, st, err = probe_slot_state(port, timeout=2.0)
        if ok and st:
            last_state = st
            gen_ok = int(st.get("generation", 0)) >= int(expected_gen)
            if gen_ok:
                eff_ws = window_state or (st.get("window_state") or {}).get("mode")
                # Non-visible window states may suspend rAF in WKWebView; API readiness is sufficient.
                if eff_ws in ("offscreen", "hidden", "minimized"):
                    return st
                if capture_mode == "ipc":
                    if int(st.get("frames", 0)) >= 2:
                        return st
                else:
                    if int(st.get("frames", 0)) >= 1 or int(st.get("raf_frames_rendered", 0)) >= 1 or st.get("backend") is not None:
                        return st
        time.sleep(0.1)
    raise HostError(
        f"timed out after {timeout_s}s waiting for slot on port {port} gen>={expected_gen} "
        f"(last_state={json.dumps(last_state) if last_state else None})"
    )


def start_or_attach(
    slots,
    osc_port=DEFAULT_OSC_PORT,
    capture_mode="ipc",
    window_state="invisible",
    size="1920x1080",
    page_query=None,
    page_report=None,
    presets_file=None,
    wait_timeout=25.0,
    restart_if_stale=False,
):
    if not slots:
        raise HostError("at least one --slot is required")
    if not os.path.exists(HOST_BIN):
        raise HostError(f"three-host binary not found at {HOST_BIN}")

    disk_mtime = os.path.getmtime(HOST_BIN)
    ports = [int(s["page_port"]) for s in slots]
    norm_query = _normalize_query(page_query)
    norm_report = _normalize_report(page_report)

    lock_f = open(_lock_path(osc_port, ports), "w")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)

        # Probe all requested ports to see if a compatible host is already running.
        probed = {}
        for s in slots:
            ok, st, err = probe_slot_state(s["page_port"])
            if err:
                raise HostError(err)
            probed[s["name"]] = (ok, st)

        any_running = any(ok for ok, _ in probed.values())
        all_running = all(ok for ok, _ in probed.values())

        if any_running and not all_running:
            raise HostError(
                f"partial slot topology already bound on ports {ports}: "
                f"{ {k: v[0] for k, v in probed.items()} }"
            )

        if all_running:
            pids = {int(st["host"]["pid"]) for _, st in probed.values()}
            if len(pids) != 1:
                raise HostError(f"requested slot ports belong to different processes: {sorted(pids)}")
            host_pid = next(iter(pids))
            first_state = next(iter(probed.values()))[1]
            running_osc = int(first_state["host"]["osc_port"])
            if running_osc != int(osc_port):
                raise HostError(
                    f"running three-host pid={host_pid} uses osc_port={running_osc}, requested {osc_port}"
                )
            running_slots = first_state["host"].get("slots") or {}
            if len(running_slots) != len(slots):
                raise HostError(
                    f"incompatible slot topology on pid={host_pid}: running={sorted(running_slots.keys())}, requested={[s['name'] for s in slots]}"
                )
            for s in slots:
                _, st = probed[s["name"]]
                if st.get("slot") != s["name"] or st.get("syphon_name") != s["syphon_name"]:
                    raise HostError(
                        f"slot mismatch on port {s['page_port']}: running=({st.get('slot')}, {st.get('syphon_name')}), "
                        f"requested=({s['name']}, {s['syphon_name']})"
                    )

            running_mtime = float(first_state["host"].get("binary_mtime") or 0.0)
            binary_stale = bool(disk_mtime > running_mtime + 0.5)
            if binary_stale:
                print(
                    f"three_host: WARNING running pid={host_pid} has older binary (disk={disk_mtime:.1f} > running={running_mtime:.1f})",
                    file=sys.stderr,
                )
                if restart_if_stale:
                    stop_host(port=ports[0], osc_port=osc_port)
                    all_running = False

        started = False
        log_path = _log_file(osc_port)
        if not all_running:
            cmd = [
                HOST_BIN,
                "--osc-port", str(osc_port),
                "--size", str(size),
                "--capture-mode", str(capture_mode),
                "--window-state", str(window_state),
            ]
            for s in slots:
                dir_arg = "" if s["scene_dir"] == "embedded" else s["scene_dir"]
                cmd += ["--slot", f"{s['name']}={dir_arg},{s['syphon_name']},{s['page_port']}"]
            if norm_query:
                cmd += ["--page-query", norm_query]
            if norm_report:
                cmd += ["--page-report", norm_report]
            if presets_file:
                cmd += ["--presets-file", os.path.abspath(str(presets_file))]

            host_pid = _spawn_detached(cmd, log_path)

            slot_states = {}
            for s in slots:
                st = _wait_slot_live(
                    s["page_port"],
                    expected_gen=1,
                    capture_mode=capture_mode,
                    timeout_s=wait_timeout,
                    pid=host_pid,
                    log_path=log_path,
                    window_state=window_state,
                )
                slot_states[s["name"]] = st

            started = True
            binary_stale = False
            _save_state_meta(osc_port, slots, host_pid, log_path)
            return {
                "started": started,
                "attached": False,
                "pid": host_pid,
                "osc_port": int(osc_port),
                "binary_stale": binary_stale,
                "log_path": log_path,
                "slots": slot_states,
            }

        # Attached to existing host: reconcile any slot whose scene/mode/query/report/window_state differs.
        slot_states = {}
        for idx, s in enumerate(slots):
            _, st = probed[s["name"]]
            want_query = norm_query if idx == 0 else None
            want_report = norm_report if idx == 0 else None
            cur_dir = _canonical_dir(st.get("scene_dir"))
            cur_mode = st.get("capture_mode")
            cur_query = _normalize_query(st.get("page_query"))
            cur_report = _normalize_report(st.get("page_report"))
            cur_ws = (st.get("window_state") or {}).get("mode")

            payload = {}
            if cur_dir != s["scene_dir"]:
                payload["dir"] = s["scene_dir"]
            if cur_mode != capture_mode:
                payload["capture_mode"] = capture_mode
            if want_query is not None and cur_query != want_query:
                payload["page_query"] = want_query
            if want_report is not None and cur_report != want_report:
                payload["page_report"] = want_report
            if window_state is not None and cur_ws != window_state:
                payload["window_state"] = window_state

            if payload:
                if "dir" not in payload:
                    payload["dir"] = s["scene_dir"]
                code, resp = http_json(s["page_port"], "POST", "/api/scene", body=payload, timeout=15.0)
                if code != 200:
                    raise HostError(f"POST /api/scene failed on slot '{s['name']}' ({code}): {resp}")
                st = _wait_slot_live(
                    s["page_port"],
                    expected_gen=int(resp["generation"]),
                    capture_mode=capture_mode,
                    timeout_s=wait_timeout,
                )
            slot_states[s["name"]] = st

        _save_state_meta(osc_port, slots, host_pid, log_path)
        return {
            "started": False,
            "attached": True,
            "pid": host_pid,
            "osc_port": int(osc_port),
            "binary_stale": binary_stale,
            "log_path": log_path,
            "slots": slot_states,
        }
    finally:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
        lock_f.close()


def switch_scene(
    slot_name,
    scene_dir=None,
    port=None,
    osc_port=DEFAULT_OSC_PORT,
    capture_mode=None,
    page_query=None,
    page_report=None,
    window_state=None,
    wait_timeout=20.0,
    wait_live=True,
):
    p = _resolve_slot_port(slot_name, port=port, osc_port=osc_port)
    payload = {}
    if scene_dir is not None:
        payload["dir"] = _canonical_dir(scene_dir)
    if capture_mode is not None:
        payload["capture_mode"] = capture_mode
    if page_query is not None:
        payload["page_query"] = page_query
    if page_report is not None:
        payload["page_report"] = page_report
    if window_state is not None:
        payload["window_state"] = window_state

    code, resp = http_json(p, "POST", "/api/scene", body=payload, timeout=15.0)
    if code != 200:
        raise HostError(f"POST /api/scene failed ({code}): {resp}")
    if not wait_live:
        return resp
    eff_mode = resp.get("capture_mode", capture_mode or "ipc")
    eff_ws = (resp.get("window_state") or {}).get("mode", window_state)
    return _wait_slot_live(
        p,
        expected_gen=int(resp["generation"]),
        capture_mode=eff_mode,
        timeout_s=wait_timeout,
        window_state=eff_ws,
    )


def reload_slot(slot_name, port=None, osc_port=DEFAULT_OSC_PORT, wait_timeout=20.0):
    p = _resolve_slot_port(slot_name, port=port, osc_port=osc_port)
    ok, before, err = probe_slot_state(p)
    if not ok or not before:
        raise HostError(err or f"slot '{slot_name}' not reachable on port {p}")
    code, resp = http_json(p, "POST", "/api/reload", body={}, timeout=15.0)
    if code != 200:
        raise HostError(f"POST /api/reload failed ({code}): {resp}")
    eff_mode = before.get("capture_mode", "ipc")
    return _wait_slot_live(p, expected_gen=int(resp["generation"]), capture_mode=eff_mode, timeout_s=wait_timeout)


def get_status(port=None, osc_port=DEFAULT_OSC_PORT):
    ports = []
    if port is not None:
        ports = [int(port)]
    else:
        meta = _load_state_meta(osc_port)
        if meta and meta.get("slots"):
            ports = [int(v["page_port"]) for v in meta["slots"].values()]
        else:
            ports = list(DEFAULT_PAGE_PORTS)

    slots = {}
    host_info = None
    for p in ports:
        ok, st, err = probe_slot_state(p)
        if ok and st:
            host_info = st["host"]
            slots[st["slot"]] = st
    return {
        "running": bool(slots),
        "host": host_info,
        "slots": slots,
    }


def stop_host(port=None, osc_port=DEFAULT_OSC_PORT, timeout_s=8.0):
    st = get_status(port=port, osc_port=osc_port)
    if not st["running"]:
        return {"stopped": False, "pid": None, "already_stopped": True}

    pid = int(st["host"]["pid"])
    any_port = next(iter(st["slots"].values()))["host"]["slots"]
    first_slot = next(iter(st["slots"].keys()))
    quit_port = int(any_port[first_slot]["page_port"])

    try:
        http_json(quit_port, "POST", "/api/quit", body={}, timeout=5.0)
    except Exception:
        pass

    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline and _pid_alive(pid):
        time.sleep(0.1)

    forced = False
    if _pid_alive(pid):
        forced = True
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        end2 = time.monotonic() + 4.0
        while time.monotonic() < end2 and _pid_alive(pid):
            time.sleep(0.1)
        if _pid_alive(pid):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
            time.sleep(0.2)

    state_p = _state_file(osc_port)
    if os.path.exists(state_p):
        try:
            os.remove(state_p)
        except OSError:
            pass
    return {"stopped": not _pid_alive(pid), "pid": pid, "forced": forced}


def grab_slot(slot_name, out_png, port=None, osc_port=DEFAULT_OSC_PORT, timeout_s=8.0):
    p = _resolve_slot_port(slot_name, port=port, osc_port=osc_port)
    ok, st, err = probe_slot_state(p)
    if not ok or not st:
        raise HostError(err or f"slot '{slot_name}' not reachable on port {p}")
    syphon_name = st["syphon_name"]
    cmd = [PROBE_BIN, "grab", "--server", syphon_name, "--timeout", str(timeout_s)]
    if out_png:
        os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
        cmd += ["--out", out_png]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise HostError(f"syphon_probe grab failed ({r.returncode}): {r.stderr.strip()}")
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--osc-port", type=int, default=DEFAULT_OSC_PORT)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_start = sub.add_parser("start", help="Start or attach to one long-lived three-host")
    p_start.add_argument("--slot", action="append", required=True, help="NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT")
    p_start.add_argument("--osc-port", dest="start_osc_port", type=int, default=None)
    p_start.add_argument("--capture-mode", default="ipc", choices=("ipc", "sck"))
    p_start.add_argument(
        "--window-state",
        default="invisible",
        choices=("offscreen", "background", "occluded", "minimized", "hidden", "invisible"),
    )
    p_start.add_argument("--size", default="1920x1080")
    p_start.add_argument("--query", default=None)
    p_start.add_argument("--page-report", default=None)
    p_start.add_argument("--presets-file", default=None)
    p_start.add_argument("--wait-timeout", type=float, default=25.0)
    p_start.add_argument("--restart-if-stale", action="store_true")

    p_scene = sub.add_parser("scene", help="Switch a slot's scene, capture mode, query, or report")
    p_scene.add_argument("slot")
    p_scene.add_argument("dir")
    p_scene.add_argument("--port", type=int, default=None)
    p_scene.add_argument("--capture-mode", default=None, choices=("ipc", "sck"))
    p_scene.add_argument("--query", default=None)
    p_scene.add_argument("--page-report", default=None)
    p_scene.add_argument(
        "--window-state",
        default=None,
        choices=("offscreen", "background", "occluded", "minimized", "hidden", "invisible"),
    )
    p_scene.add_argument("--wait-timeout", type=float, default=20.0)

    p_rel = sub.add_parser("reload", help="Reload a slot cleanly")
    p_rel.add_argument("slot")
    p_rel.add_argument("--port", type=int, default=None)
    p_rel.add_argument("--wait-timeout", type=float, default=20.0)

    p_st = sub.add_parser("status", help="Inspect running host and slot states")
    p_st.add_argument("--port", type=int, default=None)

    p_stop = sub.add_parser("stop", help="Cleanly stop the running host")
    p_stop.add_argument("--port", type=int, default=None)

    p_grab = sub.add_parser("grab", help="Grab a Syphon frame from a slot via syphon_probe")
    p_grab.add_argument("slot")
    p_grab.add_argument("--out", required=True)
    p_grab.add_argument("--port", type=int, default=None)
    p_grab.add_argument("--timeout", type=float, default=8.0)

    args = ap.parse_args()
    try:
        if args.cmd == "start":
            osc_port = args.start_osc_port if args.start_osc_port is not None else args.osc_port
            slots = [parse_slot_arg(s) for s in args.slot]
            res = start_or_attach(
                slots=slots,
                osc_port=osc_port,
                capture_mode=args.capture_mode,
                window_state=args.window_state,
                size=args.size,
                page_query=args.query,
                page_report=args.page_report,
                presets_file=args.presets_file,
                wait_timeout=args.wait_timeout,
                restart_if_stale=args.restart_if_stale,
            )
            print(json.dumps(res, indent=2))
        elif args.cmd == "scene":
            res = switch_scene(
                slot_name=args.slot,
                scene_dir=args.dir,
                port=args.port,
                osc_port=args.osc_port,
                capture_mode=args.capture_mode,
                page_query=args.query,
                page_report=args.page_report,
                window_state=args.window_state,
                wait_timeout=args.wait_timeout,
            )
            print(json.dumps(res, indent=2))
        elif args.cmd == "reload":
            res = reload_slot(
                slot_name=args.slot,
                port=args.port,
                osc_port=args.osc_port,
                wait_timeout=args.wait_timeout,
            )
            print(json.dumps(res, indent=2))
        elif args.cmd == "status":
            res = get_status(port=args.port, osc_port=args.osc_port)
            print(json.dumps(res, indent=2))
            if not res["running"]:
                sys.exit(1)
        elif args.cmd == "stop":
            res = stop_host(port=args.port, osc_port=args.osc_port)
            print(json.dumps(res, indent=2))
        elif args.cmd == "grab":
            res = grab_slot(
                slot_name=args.slot,
                out_png=args.out,
                port=args.port,
                osc_port=args.osc_port,
                timeout_s=args.timeout,
            )
            print(json.dumps(res, indent=2))
    except HostError as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
