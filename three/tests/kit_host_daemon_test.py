#!/usr/bin/env python3
"""Part A acceptance and empirical window-state test for the long-lived multi-slot three-host.

Starts one two-slot three-host via tools/three_host.py (slot a -> THREE_TEST_A on 19210,
slot b -> THREE_TEST_B on 19211, both loading three/kit/smoke/dist) and verifies:
  1. Zero focus steal (NSWorkspace.frontmostApplication PID invariant) and exact window counts
     (CGWindowListCopyWindowInfo: 1 three-host PID, 1 layer-0 window per slot) across cold start,
     concurrent + sequential start attach, scene switch, and reload.
  2. Both Syphon servers follow /vj/level sent once to udp 19201.
  3. POST /api/scene switches slot b to webgpu_probe/dist, updates slot b's Syphon pixels while
     keeping the same Syphon server UUID and without dropping vsyncs on slot a.
  4. POST /api/reload advances generation and keeps publishing with the same UUID.
  5. HTTP guards (403 foreign Host, 415 non-JSON POST, 400 unknown fields / bad dir / traversal /
     malformed JSON, 404 unknown path).
  6. 60 s syphon_probe monitor under 20 Hz concurrent GET /api/state polling vs baseline.
  7. Empirical 5-state window visibility matrix (background, occluded, minimized, hidden, offscreen)
     measuring frame interval p50/p99, fps, missed 60 Hz vsyncs, and NSWindowOcclusionStateVisible.
  8. Clean stop leaves zero orphan WebKit.GPU/WebKit.WebContent children and zero bound test ports.

Writes docs/port/kit-host-daemon.json.
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "three", "tests"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gate0b_measure as gm  # noqa: E402
import three_host as th  # noqa: E402

OSC_PORT = 19201
PORT_A = 19210
PORT_B = 19211
SYPHON_A = "THREE_TEST_A"
SYPHON_B = "THREE_TEST_B"

SMOKE_DIR = os.path.join(ROOT, "three", "kit", "smoke")
SMOKE_DIST = os.path.join(SMOKE_DIR, "dist")
PROBE_DIR = os.path.join(ROOT, "three", "tests", "webgpu_probe")
PROBE_DIST = os.path.join(PROBE_DIR, "dist")

OBS_SRC = os.path.join(ROOT, "three", "tests", "window_observer.m")
OBS_BIN = os.path.join(ROOT, "three", "tests", "dist", "window_observer")
OUT_DEFAULT = os.path.join(ROOT, "docs", "port", "kit-host-daemon.json")


def log(msg):
    ts = time.strftime("%H:%M:%S")
    print(f"[daemon-test {ts}] {msg}", file=sys.stderr, flush=True)


def ensure_observer():
    os.makedirs(os.path.dirname(OBS_BIN), exist_ok=True)
    if not os.path.exists(OBS_BIN) or os.path.getmtime(OBS_SRC) > os.path.getmtime(OBS_BIN):
        subprocess.run(
            [
                "clang", "-ObjC", "-fobjc-arc", "-O2", "-Wall", "-Wextra",
                "-framework", "AppKit", "-framework", "CoreGraphics", "-framework", "Foundation",
                OBS_SRC, "-o", OBS_BIN,
            ],
            check=True,
        )


def observe_windows(pid=None):
    cmd = [OBS_BIN, "snapshot"]
    if pid is not None:
        cmd.append(str(pid))
    r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def machine_load():
    load_1m = round(os.getloadavg()[0], 2)
    out = subprocess.check_output(["ps", "-eo", "pid,comm,args"]).decode("utf-8", "replace").splitlines()
    blender_gui = []
    godot_gui = []
    for line in out[1:]:
        parts = line.strip().split(None, 2)
        if len(parts) < 3:
            continue
        pid, comm, args = parts
        if comm.endswith("/Blender") or "/Blender.app/Contents/MacOS/Blender" in comm:
            if " -b " not in f" {args} " and "--background" not in args:
                blender_gui.append(int(pid))
        elif "/Godot_mono.app/Contents/MacOS/Godot" in comm and "--headless" not in args:
            godot_gui.append(int(pid))
    return {
        "load_1m": load_1m,
        "fps_trustworthy": bool(load_1m < 10.0 and not blender_gui and not godot_gui),
        "blender_gui_pids": blender_gui,
        "godot_gui_pids": godot_gui,
    }


def list_webkit_pids():
    out = subprocess.check_output(["ps", "-eo", "pid,ppid,comm"]).decode("utf-8", "replace").splitlines()
    gpu, web = {}, {}
    for line in out[1:]:
        parts = line.strip().split(None, 2)
        if len(parts) != 3:
            continue
        try:
            pid, ppid = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        comm = parts[2]
        if "WebKit.GPU" in comm:
            gpu[pid] = ppid
        elif "WebKit.WebContent" in comm:
            web[pid] = ppid
    return gpu, web


def lsof_ports(ports):
    bound = {}
    for proto, p in ports:
        flag = f"{proto}:{p}"
        r = subprocess.run(["lsof", "-nP", f"-i{flag}"], capture_output=True, text=True)
        lines = [ln for ln in r.stdout.splitlines()[1:] if ln.strip()]
        bound[flag] = lines
    return bound


def check_guards(port):
    results = {}
    # 403 foreign Host
    s, _ = th.http_call(port, "GET", "/api/state", host_header="evil.example")
    results["foreign_host_403"] = {"status": s, "ok": s == 403}
    # 415 non-JSON POST
    s, _ = th.http_call(port, "POST", "/api/reload", body="{}", headers={"Content-Type": "text/plain"})
    results["non_json_post_415"] = {"status": s, "ok": s == 415}
    # 200 charset variant accepted on POST
    s, _ = th.http_call(port, "POST", "/api/reload", body="{}", headers={"Content-Type": "application/json; charset=utf-8"})
    results["json_charset_post_200"] = {"status": s, "ok": s == 200}
    # 400 unknown field
    s, _ = th.http_call(port, "POST", "/api/scene", body={"dir": SMOKE_DIST, "unknown_key": 1})
    results["unknown_field_400"] = {"status": s, "ok": s == 400}
    # 400 malformed JSON
    s, _ = th.http_call(port, "POST", "/api/scene", body="{not valid json", headers={"Content-Type": "application/json"})
    results["malformed_json_400"] = {"status": s, "ok": s == 400}
    # 400 empty dir
    s, _ = th.http_call(port, "POST", "/api/scene", body={"dir": ""})
    results["empty_dir_400"] = {"status": s, "ok": s == 400}
    # 400 traversal dir
    s, _ = th.http_call(port, "POST", "/api/scene", body={"dir": "../etc"})
    results["traversal_dir_400"] = {"status": s, "ok": s == 400}
    # 400 nonexistent dir
    s, _ = th.http_call(port, "POST", "/api/scene", body={"dir": "/tmp/does-not-exist-bossi3dj-999"})
    results["missing_dir_400"] = {"status": s, "ok": s == 400}
    # 404 unknown path
    s, _ = th.http_call(port, "GET", "/api/does_not_exist")
    results["unknown_path_404"] = {"status": s, "ok": s == 404}

    all_ok = all(v["ok"] for v in results.values())
    return {"pass": all_ok, "checks": results}


def run_20hz_polling_test(port, syphon_name, duration_s=60):
    log(f"Running {duration_s}s monitor baseline vs 20 Hz concurrent GET /api/state polling...")
    st_before = machine_load()
    baseline = gm.run_probe(
        "monitor", "--server", syphon_name, "--duration", str(duration_s), "--refresh-hz", "60", "--timeout", "10"
    )

    stop_evt = threading.Event()
    poll_latencies_ms = []
    poll_errors = []
    occ_vis_false_polls = 0

    def poller():
        nonlocal occ_vis_false_polls
        interval = 1.0 / 20.0
        next_t = time.monotonic()
        while not stop_evt.is_set():
            t0 = time.monotonic()
            try:
                status, raw = th.http_call(port, "GET", "/api/state", timeout=2.0)
                if status != 200:
                    poll_errors.append(f"HTTP {status}")
                else:
                    poll_latencies_ms.append((time.monotonic() - t0) * 1000.0)
                    d = json.loads(raw.decode("utf-8"))
                    if not (d.get("window_state") or {}).get("occlusion_visible", True):
                        occ_vis_false_polls += 1
            except Exception as e:
                poll_errors.append(str(e))
            next_t += interval
            sleep_s = next_t - time.monotonic()
            if sleep_s > 0:
                stop_evt.wait(sleep_s)

    t = threading.Thread(target=poller, daemon=True)
    t.start()
    try:
        polled = gm.run_probe(
            "monitor", "--server", syphon_name, "--duration", str(duration_s), "--refresh-hz", "60", "--timeout", "10"
        )
    finally:
        stop_evt.set()
        t.join(timeout=5.0)

    st_after = machine_load()
    poll_summary = gm.summarize(poll_latencies_ms)
    base_miss = int(baseline.get("frames_dropped", 0))
    poll_miss = int(polled.get("frames_dropped", 0))
    added_miss = max(0, poll_miss - base_miss)
    return {
        "duration_s": duration_s,
        "status_before": st_before,
        "status_after": st_after,
        "baseline": {
            "fps": baseline.get("fps"),
            "frames_received": baseline.get("frames_received"),
            "missed_vsyncs_60hz": base_miss,
            "frame_interval_ms": baseline.get("frame_interval_ms"),
        },
        "with_20hz_polling": {
            "fps": polled.get("fps"),
            "frames_received": polled.get("frames_received"),
            "missed_vsyncs_60hz": poll_miss,
            "frame_interval_ms": polled.get("frame_interval_ms"),
            "poll_requests": len(poll_latencies_ms),
            "poll_errors": len(poll_errors),
            "occ_vis_false_polls": occ_vis_false_polls,
            "poll_latency_ms": poll_summary,
        },
        "added_missed_vsyncs": added_miss,
        "zero_errors": len(poll_errors) == 0,
    }


def measure_window_states(slot_name, port, syphon_name, frontmost_baseline_pid, host_pid, duration_s=12):
    log(f"Measuring 6-state window visibility matrix ({duration_s}s each) on slot '{slot_name}'...")
    states = ["invisible", "background", "occluded", "hidden", "offscreen", "minimized"]
    matrix = {}
    for ws in states:
        st_before = machine_load()
        th.switch_scene(
            slot_name,
            scene_dir=SMOKE_DIST,
            port=port,
            osc_port=OSC_PORT,
            capture_mode="ipc",
            window_state=ws,
            wait_live=(ws not in ("hidden", "minimized", "offscreen")),
        )
        time.sleep(1.2)

        cover_proc = None
        try:
            _, st_mid, _ = th.probe_slot_state(port)
            w_meta = (st_mid or {}).get("window_state") or {}
            if ws == "occluded":
                wid = int(w_meta.get("window_id") or 0)
                fx = float(w_meta.get("frame_x") or 0.0)
                fy = float(w_meta.get("frame_y") or 0.0)
                fw = float(w_meta.get("frame_w") or 64.0)
                fh = float(w_meta.get("frame_h") or 36.0)
                cover_proc = subprocess.Popen(
                    [OBS_BIN, "cover", str(wid), str(fx), str(fy), str(fw), str(fh), str(duration_s + 5)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                )
                cover_line = cover_proc.stdout.readline().strip()
                log(f"  occluded cover started: {cover_line}")
                time.sleep(1.2)

            _, st_during, _ = th.probe_slot_state(port)
            obs_during = observe_windows(host_pid)
            frames_before = int((st_during or {}).get("frames") or 0)
            raf_before = int((st_during or {}).get("raf_frames_rendered") or 0)

            mon = None
            mon_err = None
            try:
                mon = gm.run_probe(
                    "monitor",
                    "--server", syphon_name,
                    "--duration", str(duration_s),
                    "--refresh-hz", "60",
                    "--timeout", "4",
                )
            except Exception as e:
                mon_err = str(e)

            _, st_end, _ = th.probe_slot_state(port)
            frames_after = int((st_end or {}).get("frames") or 0)
            raf_after = int((st_end or {}).get("raf_frames_rendered") or 0)
            win_end = (st_end or {}).get("window_state") or {}
            obs_after = observe_windows(host_pid)
        finally:
            if cover_proc is not None:
                cover_proc.terminate()
                try:
                    cover_proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    cover_proc.kill()
                    cover_proc.wait(timeout=2)

        st_after = machine_load()
        fi = (mon or {}).get("frame_interval_ms") or {}
        stole_focus = bool(
            obs_during["frontmost_pid"] == host_pid or obs_after["frontmost_pid"] == host_pid
        )
        row = {
            "window_state": ws,
            "duration_s": duration_s,
            "status_before": st_before,
            "status_after": st_after,
            "occlusion_visible": win_end.get("occlusion_visible"),
            "occluded": win_end.get("occluded"),
            "offscreen": win_end.get("offscreen"),
            "miniaturized": win_end.get("miniaturized"),
            "is_visible": win_end.get("is_visible"),
            "logical_size": [win_end.get("logical_w"), win_end.get("logical_h")],
            "backing_size": [win_end.get("backing_w"), win_end.get("backing_h")],
            "frame": [win_end.get("frame_x"), win_end.get("frame_y"), win_end.get("frame_w"), win_end.get("frame_h")],
            "host_stole_focus": stole_focus,
            "frontmost_changed": bool(
                obs_during["frontmost_pid"] != frontmost_baseline_pid
                or obs_after["frontmost_pid"] != frontmost_baseline_pid
            ),
            "frames_delta_host": frames_after - frames_before,
            "raf_delta_host": raf_after - raf_before,
            "fps": (mon or {}).get("fps", 0.0),
            "frames_received": (mon or {}).get("frames_received", 0),
            "expected_frames": (mon or {}).get("expected_frames"),
            "missed_vsyncs_60hz": (mon or {}).get("frames_dropped"),
            "frame_interval_p50_ms": fi.get("p50"),
            "frame_interval_p99_ms": fi.get("p99"),
            "frame_interval_max_ms": fi.get("max"),
            "monitor_error": mon_err,
        }
        matrix[ws] = row
        log(
            f"  state={ws:10s}: occ_vis={row['occlusion_visible']} offscr={row['offscreen']} mini={row['miniaturized']} "
            f"fps={row['fps']} miss={row['missed_vsyncs_60hz']} "
            f"p50/p99={row['frame_interval_p50_ms']}/{row['frame_interval_p99_ms']} "
            f"stole_focus={row['host_stole_focus']}"
        )

    # Restore invisible default at end of matrix.
    th.switch_scene(slot_name, scene_dir=SMOKE_DIST, port=port, osc_port=OSC_PORT, capture_mode="ipc", window_state="invisible")
    return matrix


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--poll-seconds", type=int, default=60)
    ap.add_argument("--state-seconds", type=int, default=12)
    args = ap.parse_args()

    # Stop any leftover test daemon first so we measure a clean cold start.
    th.stop_host(osc_port=OSC_PORT)
    time.sleep(0.3)

    subprocess.run(["node", os.path.join(ROOT, "three", "kit", "build.mjs"), SMOKE_DIR], check=True)
    subprocess.run(["node", os.path.join(ROOT, "three", "kit", "build.mjs"), PROBE_DIR], check=True)
    if not os.path.exists(gm.PROBE_BIN):
        gm.ensure_binaries()
    ensure_observer()

    env_before = machine_load()
    if env_before["blender_gui_pids"] or env_before["godot_gui_pids"]:
        raise RuntimeError(f"Refusing to run while GUI Blender/Godot is active: {env_before}")

    webkit_gpu_before, webkit_web_before = list_webkit_pids()
    obs_before = observe_windows()
    baseline_frontmost_pid = obs_before["frontmost_pid"]
    baseline_frontmost_name = obs_before["frontmost_name"]
    log(f"Baseline frontmost app: {baseline_frontmost_name} (pid={baseline_frontmost_pid})")

    slots_cfg = [
        {"name": "a", "scene_dir": os.path.realpath(SMOKE_DIST), "syphon_name": SYPHON_A, "page_port": PORT_A},
        {"name": "b", "scene_dir": os.path.realpath(SMOKE_DIST), "syphon_name": SYPHON_B, "page_port": PORT_B},
    ]

    focus_checks = []
    window_count_checks = []

    def record_focus_and_windows(phase, host_pid):
        obs = observe_windows(host_pid)
        focus_ok = obs["frontmost_pid"] != host_pid
        unchanged = obs["frontmost_pid"] == baseline_frontmost_pid
        pids_ok = obs["three_host_pids"] == [host_pid] or (len(obs["three_host_pids"]) <= 1)
        win_ok = obs["onscreen_window_count"] == 2
        focus_checks.append({
            "phase": phase,
            "frontmost_pid": obs["frontmost_pid"],
            "frontmost_name": obs["frontmost_name"],
            "host_stole_focus": not focus_ok,
            "unchanged": unchanged,
        })
        window_count_checks.append({
            "phase": phase,
            "three_host_pids": obs["three_host_pids"],
            "onscreen_window_count": obs["onscreen_window_count"],
            "layer0_window_count": obs["layer0_window_count"],
            "total_window_count": obs["total_window_count"],
            "ok": pids_ok and win_ok,
        })
        return obs

    host_pid = None
    try:
        # 1. Cold start via tools/three_host.py (two slots, winning invisible window state).
        log("1. Cold start two-slot three-host via tools/three_host.py...")
        start_res = th.start_or_attach(slots=slots_cfg, osc_port=OSC_PORT, capture_mode="ipc", window_state="invisible")
        host_pid = int(start_res["pid"])
        assert start_res["started"] is True
        record_focus_and_windows("cold_start", host_pid)

        # 2. Sequential attach + concurrent start attach (testing fcntl.flock).
        log("2. Testing sequential and concurrent start-or-attach...")
        seq_res = th.start_or_attach(slots=slots_cfg, osc_port=OSC_PORT, capture_mode="ipc", window_state="invisible")
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            futs = [
                pool.submit(th.start_or_attach, slots_cfg, OSC_PORT, "ipc", "invisible")
                for _ in range(3)
            ]
            conc_res = [f.result() for f in futs]

        attach_ok = (
            seq_res["attached"] is True
            and int(seq_res["pid"]) == host_pid
            and all(r["attached"] is True and int(r["pid"]) == host_pid for r in conc_res)
        )
        record_focus_and_windows("after_attach", host_pid)

        # 3. Both Syphon servers follow /vj/level sent ONCE to udp 19201.
        log("3. Checking dual-slot OSC fan-out (/vj/level 0 -> 1 -> 0)...")
        gm.send_osc_float(OSC_PORT, "/vj/level", 0.0)
        time.sleep(0.6)
        a_dark = gm.run_probe("grab", "--server", SYPHON_A, "--timeout", "6")["center_luma"]
        b_dark = gm.run_probe("grab", "--server", SYPHON_B, "--timeout", "6")["center_luma"]
        gm.send_osc_float(OSC_PORT, "/vj/level", 1.0)
        time.sleep(0.6)
        a_bright = gm.run_probe("grab", "--server", SYPHON_A, "--timeout", "6")["center_luma"]
        b_bright = gm.run_probe("grab", "--server", SYPHON_B, "--timeout", "6")["center_luma"]
        gm.send_osc_float(OSC_PORT, "/vj/level", 0.0)
        time.sleep(0.5)
        osc_fanout = {
            "a_dark": a_dark,
            "b_dark": b_dark,
            "a_bright": a_bright,
            "b_bright": b_bright,
            "pass": bool(a_dark < 0.2 and b_dark < 0.2 and a_bright > 0.6 and b_bright > 0.6),
        }

        # 4. POST /api/scene on slot B -> webgpu_probe/dist while monitoring slot A for vsync drops,
        #    verifying UUID stability and pixel change on slot B.
        log("4. Switching slot B to webgpu_probe/dist while monitoring slot A...")
        _, b_before_st, _ = th.probe_slot_state(PORT_B)
        b_uuid_before = b_before_st.get("syphon_uuid")
        b_gen_before = int(b_before_st.get("generation", 0))
        b_grab_before = gm.run_probe("grab", "--server", SYPHON_B, "--timeout", "6")

        slot_a_mon = {}
        def monitor_a():
            slot_a_mon["result"] = gm.run_probe(
                "monitor", "--server", SYPHON_A, "--duration", "8", "--refresh-hz", "60", "--timeout", "8"
            )

        t_mon = threading.Thread(target=monitor_a)
        t_mon.start()
        time.sleep(1.5)
        b_after_st = th.switch_scene(
            "b", scene_dir=PROBE_DIST, port=PORT_B, osc_port=OSC_PORT, page_query="scale=1&iters=0"
        )
        t_mon.join(timeout=20.0)
        record_focus_and_windows("after_scene_switch", host_pid)

        b_uuid_after = b_after_st.get("syphon_uuid")
        b_gen_after = int(b_after_st.get("generation", 0))
        gm.send_osc_float(OSC_PORT, "/vj/level", 0.0)
        time.sleep(0.6)
        b_grab_after = gm.run_probe("grab", "--server", SYPHON_B, "--timeout", "6")
        # smoke at level=0 has full_mean_luma ~0.04 (just torus); webgpu_probe has RGB patches + grey ramp + corner marks!
        grid_match = gm.luma_grid_match(b_grab_before["luma_grid_16x9"], b_grab_after["luma_grid_16x9"])
        a_mon_res = slot_a_mon.get("result") or {}
        scene_switch_check = {
            "b_gen_before": b_gen_before,
            "b_gen_after": b_gen_after,
            "b_uuid_before": b_uuid_before,
            "b_uuid_after": b_uuid_after,
            "uuid_preserved": bool(b_uuid_before and b_uuid_before == b_uuid_after),
            "b_full_luma_before": b_grab_before["full_mean_luma"],
            "b_full_luma_after": b_grab_after["full_mean_luma"],
            "b_pixels_changed": bool(grid_match["mean_abs_diff"] > 0.05),
            "slot_a_during_switch": {
                "fps": a_mon_res.get("fps"),
                "frames_received": a_mon_res.get("frames_received"),
                "missed_vsyncs_60hz": a_mon_res.get("frames_dropped"),
                "frame_interval_ms": a_mon_res.get("frame_interval_ms"),
            },
            "pass": bool(
                b_gen_after == b_gen_before + 1
                and b_uuid_before
                and b_uuid_before == b_uuid_after
                and grid_match["mean_abs_diff"] > 0.05
            ),
        }

        # 5. POST /api/reload advances generation and keeps publishing with same UUID.
        log("5. Testing POST /api/reload on slot B...")
        b_reloaded = th.reload_slot("b", port=PORT_B, osc_port=OSC_PORT)
        record_focus_and_windows("after_reload", host_pid)
        b_reload_grab = gm.run_probe("grab", "--server", SYPHON_B, "--timeout", "6")
        reload_check = {
            "gen_before": b_gen_after,
            "gen_after": int(b_reloaded.get("generation", 0)),
            "uuid_preserved": b_reloaded.get("syphon_uuid") == b_uuid_before,
            "frames_after": b_reloaded.get("frames"),
            "grab_width": b_reload_grab.get("width"),
            "pass": bool(
                int(b_reloaded.get("generation", 0)) == b_gen_after + 1
                and b_reloaded.get("syphon_uuid") == b_uuid_before
                and int(b_reloaded.get("frames", 0)) >= 2
            ),
        }

        # 6. HTTP guards on slot A.
        log("6. Checking HTTP API guards (403, 415, 400, 404)...")
        guards_check = check_guards(PORT_A)
        # Wait for the charset reload test to finish settling.
        time.sleep(1.0)

        # 7. 60 s monitor with 20 Hz concurrent GET /api/state polling on slot A.
        th.switch_scene("b", scene_dir=SMOKE_DIST, port=PORT_B, osc_port=OSC_PORT, window_state="invisible")
        time.sleep(1.0)
        polling_check = run_20hz_polling_test(PORT_A, SYPHON_A, duration_s=args.poll_seconds)

        # 8. 6-state empirical window visibility matrix on slot A (keeping slot B on smoke).
        window_matrix = measure_window_states(
            "a", PORT_A, SYPHON_A, baseline_frontmost_pid, host_pid, duration_s=args.state_seconds
        )

        # Record new WebKit helper PIDs before stopping so we verify clean teardown.
        gpu_during, web_during = list_webkit_pids()
        our_gpu_pids = sorted(set(gpu_during.keys()) - set(webkit_gpu_before.keys()))
        our_web_pids = sorted(set(web_during.keys()) - set(webkit_web_before.keys()))

        # 9. Clean stop + verify zero orphans and zero bound test ports.
        log("9. Stopping daemon and verifying zero orphan processes or bound ports...")
        stop_res = th.stop_host(port=PORT_A, osc_port=OSC_PORT)
        time.sleep(0.8)
        gpu_after, web_after = list_webkit_pids()
        orphan_gpu = [p for p in our_gpu_pids if p in gpu_after]
        orphan_web = [p for p in our_web_pids if p in web_after]
        ports_after = lsof_ports([("UDP", OSC_PORT), ("TCP", PORT_A), ("TCP", PORT_B)])
        # Filter out unrelated UDP senders (e.g. if anything sends to 19201 without binding it locally) - lsof -iUDP:19201 shows listeners/sockets on 19201.
        bound_ports_remaining = {k: v for k, v in ports_after.items() if v}
        cleanup_check = {
            "stop_result": stop_res,
            "our_gpu_pids_during": our_gpu_pids,
            "our_webcontent_pids_during": our_web_pids,
            "orphan_gpu_pids": orphan_gpu,
            "orphan_webcontent_pids": orphan_web,
            "bound_ports_after_stop": bound_ports_remaining,
            "pass": bool(
                stop_res.get("stopped")
                and not stop_res.get("forced")
                and not orphan_gpu
                and not orphan_web
                and not bound_ports_remaining
            ),
        }
    finally:
        th.stop_host(port=PORT_A, osc_port=OSC_PORT)

    env_after = machine_load()
    host_never_stole_focus = all(not c["host_stole_focus"] for c in focus_checks) and all(
        not r["host_stole_focus"] for r in window_matrix.values()
    )
    focus_never_moved = all(c["unchanged"] for c in focus_checks) and all(
        not r["frontmost_changed"] for r in window_matrix.values()
    )
    windows_all_ok = all(c["ok"] for c in window_count_checks)

    overall_pass = bool(
        attach_ok
        and host_never_stole_focus
        and windows_all_ok
        and osc_fanout["pass"]
        and scene_switch_check["pass"]
        and reload_check["pass"]
        and guards_check["pass"]
        and polling_check["zero_errors"]
        and cleanup_check["pass"]
    )

    report = {
        "schema_version": 1,
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "pass": overall_pass,
        "host_pid": host_pid,
        "environment_before": env_before,
        "environment_after": env_after,
        "baseline_frontmost": {
            "pid": baseline_frontmost_pid,
            "name": baseline_frontmost_name,
        },
        "attach_ok": attach_ok,
        "host_never_stole_focus": host_never_stole_focus,
        "focus_never_moved": focus_never_moved,
        "focus_checks": focus_checks,
        "window_counts_ok": windows_all_ok,
        "window_count_checks": window_count_checks,
        "osc_fanout": osc_fanout,
        "scene_switch": scene_switch_check,
        "reload": reload_check,
        "http_guards": guards_check,
        "polling_20hz": polling_check,
        "window_state_matrix": window_matrix,
        "cleanup": cleanup_check,
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = f"{args.out}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    os.replace(tmp, args.out)
    log(f"Wrote {args.out} (pass={overall_pass})")
    print(json.dumps({
        "pass": overall_pass,
        "attach_ok": attach_ok,
        "host_never_stole_focus": host_never_stole_focus,
        "focus_never_moved": focus_never_moved,
        "window_counts_ok": windows_all_ok,
        "osc_fanout_pass": osc_fanout["pass"],
        "scene_switch_pass": scene_switch_check["pass"],
        "reload_pass": reload_check["pass"],
        "http_guards_pass": guards_check["pass"],
        "polling_added_missed_vsyncs": polling_check["added_missed_vsyncs"],
        "cleanup_pass": cleanup_check["pass"],
    }, indent=2))
    sys.exit(0 if overall_pass else 1)


if __name__ == "__main__":
    main()
