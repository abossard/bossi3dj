#!/usr/bin/env python3
"""Gate 0 (b) acceptance measurement for the three.js Tauri host.

Runs all five checks and writes docs/port/gate0-host.json plus
docs/port/gate0-magic-{white,black}.png:
  1. Preconditions (`make status`, wait on docs/port/osc/record.log if active)
  2. Magic test project generation, validation, load (and restore show.magic at end)
  3. 50-step /vj/level latency on THREE_TEST and Magic Syphon output
  4. 60 s frame time at 1920x1080 on host and Magic Syphon output
  5. White (level=1) and black (level=0) Magic Syphon PNG captures and luma checks
"""
import argparse
import csv
import json
import math
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "three", "tests"))
sys.path.insert(0, os.path.join(ROOT, "magic"))
import magicproj  # noqa: E402
import make_magic_project  # noqa: E402

HOST_BIN = os.path.join(ROOT, "three", "host", "target", "release", "three-host")
PROOF_DIST_ENTRY = os.path.join(ROOT, "three", "scenes", "proof", "dist", "main.js")
PROBE_SRC = os.path.join(ROOT, "three", "tests", "syphon_probe.m")
PROBE_BIN = os.path.join(ROOT, "three", "tests", "dist", "syphon_probe")
FRAMEWORKS = os.path.join(ROOT, "three", "host", "frameworks")
MAGICPROJ = os.path.join(ROOT, "magic", "magicproj.py")
SHOW_MAGIC = os.path.join(ROOT, "magic", "projects", "show.magic")
TEST_MAGIC = os.path.join(ROOT, "three", "tests", "magic", "three_test.magic")
RECORD_LOG = os.path.join(ROOT, "docs", "port", "osc", "record.log")
OUT_JSON = os.path.join(ROOT, "docs", "port", "gate0-host.json")
OUT_WHITE = os.path.join(ROOT, "docs", "port", "gate0-magic-white.png")
OUT_BLACK = os.path.join(ROOT, "docs", "port", "gate0-magic-black.png")

TEST_PORT = 19201
TEST_SYPHON = "THREE_TEST"
SHOW_PORTS = {9201, 9202, 6454}
SHOW_SYPHON = {"CAM_OUT - Blender", "COLOSSUS_OUT", "ROBOT_LIVE"}
RECORD_LOG_TIMEOUT_S = 1200.0  # 20 minutes


def log(msg):
    print(f"[gate0b] {msg}", file=sys.stderr, flush=True)


def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    idx = p * (len(sorted_vals) - 1)
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def summarize(vals):
    if not vals:
        return {"count": 0, "p50": None, "p95": None, "p99": None, "max": None, "mean": None}
    s = sorted(vals)
    return {
        "count": len(s),
        "p50": round(percentile(s, 0.50), 4),
        "p95": round(percentile(s, 0.95), 4),
        "p99": round(percentile(s, 0.99), 4),
        "max": round(s[-1], 4),
        "mean": round(sum(s) / len(s), 4),
    }


def _newest_mtime(paths, skip_dirs=("dist", "target", "node_modules")):
    newest = 0.0
    for p in paths:
        if os.path.isfile(p):
            newest = max(newest, os.path.getmtime(p))
        elif os.path.isdir(p):
            for dirpath, dirnames, filenames in os.walk(p):
                dirnames[:] = [d for d in dirnames if d not in skip_dirs]
                for fn in filenames:
                    full = os.path.join(dirpath, fn)
                    try:
                        newest = max(newest, os.path.getmtime(full))
                    except OSError:
                        pass
    return newest


def ensure_binaries():
    proof_src_mtime = _newest_mtime([os.path.join(ROOT, "three", "scenes", "proof")])
    proof_needs_build = (
        not os.path.exists(PROOF_DIST_ENTRY)
        or proof_src_mtime > os.path.getmtime(PROOF_DIST_ENTRY)
    )
    if proof_needs_build:
        log("Rebuilding three.js proof scene (sources newer than dist)...")
        subprocess.run(["npm", "--prefix", os.path.join(ROOT, "three"), "run", "build:proof"], check=True)

    host_src_mtime = _newest_mtime([
        os.path.join(ROOT, "three", "host", "src"),
        os.path.join(ROOT, "three", "host", "native"),
        os.path.join(ROOT, "three", "host", "build.rs"),
        os.path.join(ROOT, "three", "host", "Cargo.toml"),
        os.path.join(ROOT, "three", "host", "tauri.conf.json"),
        os.path.join(ROOT, "three", "scenes", "proof"),
        PROOF_DIST_ENTRY,
    ])
    host_needs_build = (
        not os.path.exists(HOST_BIN)
        or host_src_mtime > os.path.getmtime(HOST_BIN)
    )
    if host_needs_build:
        log("Rebuilding three-host release binary (sources newer than binary)...")
        subprocess.run(
            ["cargo", "build", "--release", "--manifest-path", os.path.join(ROOT, "three", "host", "Cargo.toml")],
            check=True,
        )

    os.makedirs(os.path.dirname(PROBE_BIN), exist_ok=True)
    if not os.path.exists(PROBE_BIN) or os.path.getmtime(PROBE_SRC) > os.path.getmtime(PROBE_BIN):
        log("Compiling syphon_probe...")
        subprocess.run(
            [
                "clang", "-ObjC", "-fobjc-arc", "-O2", "-Wall", "-Wextra", "-Wno-unused-parameter",
                "-F", FRAMEWORKS,
                "-framework", "Syphon", "-framework", "Metal", "-framework", "Foundation",
                "-framework", "QuartzCore", "-framework", "CoreGraphics", "-framework", "ImageIO",
                "-framework", "UniformTypeIdentifiers",
                f"-Wl,-rpath,{FRAMEWORKS}",
                PROBE_SRC, "-o", PROBE_BIN,
            ],
            check=True,
        )


def run_probe(*args):
    r = subprocess.run([PROBE_BIN, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"syphon_probe {' '.join(args)} failed ({r.returncode}): {r.stderr.strip()}")
    return json.loads(r.stdout)


def send_osc_float(port, addr, value):
    assert port not in SHOW_PORTS, f"Refusing to send to show port {port}"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    raw_addr = addr.encode("ascii") + b"\x00"
    raw_addr += b"\x00" * ((4 - len(raw_addr) % 4) % 4)
    pkt = raw_addr + b",f\x00\x00" + struct.pack(">f", float(value))
    sock.sendto(pkt, ("127.0.0.1", port))
    sock.close()


def grid_corr(a, b):
    """Pearson correlation of two 2D luma grids, matching tools/magic_show_proof.py."""
    fa = [v for row in a for v in row]
    fb = [v for row in b for v in row]
    if not fa or len(fa) != len(fb):
        return 0.0
    ma = sum(fa) / len(fa)
    mb = sum(fb) / len(fb)
    num = sum((x - ma) * (y - mb) for x, y in zip(fa, fb))
    den = math.sqrt(sum((x - ma) ** 2 for x in fa) * sum((y - mb) ** 2 for y in fb))
    return num / den if den > 1e-12 else 0.0


def luma_grid_match(host_grid, magic_grid):
    """Compare host and Magic 16x9 luma grids upright vs vertically flipped."""
    up = grid_corr(host_grid, magic_grid)
    flipped = grid_corr(host_grid, magic_grid[::-1])
    fa = [v for row in host_grid for v in row]
    fb = [v for row in magic_grid for v in row]
    mad = sum(abs(x - y) for x, y in zip(fa, fb)) / len(fa) if fa else 1.0
    return {
        "corr_upright": round(up, 4),
        "corr_flipped": round(flipped, 4),
        "mean_abs_diff": round(mad, 4),
        "matches_host_upright": bool(up > 0.9 and up > flipped),
    }


def wait_for_record_log(timeout_s=RECORD_LOG_TIMEOUT_S):
    start = time.monotonic()
    logged = False
    while os.path.exists(RECORD_LOG):
        try:
            lines = [ln.strip() for ln in open(RECORD_LOG).read().splitlines() if ln.strip()]
        except OSError:
            break
        if lines and lines[-1] == "DONE":
            break
        elapsed = time.monotonic() - start
        if elapsed >= timeout_s:
            raise TimeoutError(
                f"Timed out after {timeout_s / 60.0:.1f} minutes waiting for {RECORD_LOG} to end with DONE"
            )
        if not logged:
            log(f"Waiting for {RECORD_LOG} to end with DONE (timeout {timeout_s / 60.0:.0f}m)...")
            logged = True
        time.sleep(2.0)
    return round(time.monotonic() - start, 2)


def read_status():
    r = subprocess.run(["make", "-s", "status"], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def parse_frame_window(csv_path, t_start_unix_ms, t_end_unix_ms):
    rows = []
    if not os.path.exists(csv_path):
        return None
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                ux = float(row["unix_ms"])
                if t_start_unix_ms <= ux <= t_end_unix_ms:
                    rows.append({
                        "unix_ms": ux,
                        "mono_ms": float(row["mono_ms"]),
                        "publish_ms": float(row["publish_ms"]),
                        "gpu_ms": float(row["gpu_ms"]),
                    })
            except (KeyError, ValueError):
                continue
    if len(rows) < 2:
        return {
            "frames_published": len(rows),
            "publish_cost_ms": summarize([r["publish_ms"] for r in rows]),
            "gpu_cost_ms": summarize([r["gpu_ms"] for r in rows if r["gpu_ms"] > 0.0]),
            "in_process_interval_ms": summarize([]),
        }
    intervals = [rows[i]["mono_ms"] - rows[i - 1]["mono_ms"] for i in range(1, len(rows))]
    intervals = [dt for dt in intervals if dt >= 0.0]
    pub_costs = [r["publish_ms"] for r in rows]
    gpu_costs = [r["gpu_ms"] for r in rows if r["gpu_ms"] > 0.0]
    return {
        "frames_published": len(rows),
        "publish_cost_ms": summarize(pub_costs),
        "gpu_cost_ms": summarize(gpu_costs),
        "in_process_interval_ms": summarize(intervals),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--capture-mode", default="ipc", choices=["ipc", "sck"])
    ap.add_argument("--steps", type=int, default=50)
    ap.add_argument("--frame-seconds", type=float, default=60.0)
    ap.add_argument("--out", default=OUT_JSON)
    a = ap.parse_args()

    assert TEST_PORT not in SHOW_PORTS
    assert TEST_SYPHON not in SHOW_SYPHON

    ensure_binaries()

    # 1. Preconditions
    waited_s = wait_for_record_log()
    status = read_status()
    blender_pids = status.get("blender_pids") or []
    godot_pids = status.get("godot_pids") or []
    magic_pids = status.get("magic_pids") or []
    if blender_pids or godot_pids:
        sys.exit(f"Precondition failed: Blender ({blender_pids}) or Godot ({godot_pids}) is running")
    if not magic_pids:
        sys.exit("Precondition failed: Magic is not running")

    preconditions = {
        "blender_pids": blender_pids,
        "godot_pids": godot_pids,
        "magic_pids": magic_pids,
        "load_1m": status.get("load_1m"),
        "fps_trustworthy": status.get("fps_trustworthy"),
        "notes": status.get("notes") or [],
        "waited_for_record_log_s": waited_s,
    }
    log(f"Preconditions ok: load_1m={preconditions['load_1m']} fps_trustworthy={preconditions['fps_trustworthy']}")

    # 2. Generate and validate Magic test project, and read its Syphon output name from the file
    make_magic_project.build_three_test(TEST_MAGIC, input_server=f"{TEST_SYPHON} - three-host",
                                        output_server=make_magic_project.DEFAULT_OUTPUT_SERVER,
                                        size=(1920, 1080), fps=60)
    magic_root = magicproj.read(TEST_MAGIC)
    magic_output_server = magic_root.get("videoSharingName") or "Main Server"
    chk = subprocess.run([sys.executable, MAGICPROJ, "check", TEST_MAGIC], capture_output=True, text=True)
    magic_info = {
        "project": os.path.relpath(TEST_MAGIC, ROOT),
        "input_server": f"{TEST_SYPHON} - three-host",
        "output_server": magic_output_server,
        "check_ok": chk.returncode == 0,
        "check_output": (chk.stdout + chk.stderr).strip(),
        "load_ok": False,
        "load_output": "",
        "restore_ok": False,
        "restore_output": "",
    }
    if not magic_info["check_ok"]:
        sys.exit(f"magicproj check failed: {magic_info['check_output']}")
    log(f"Generated and checked {magic_info['project']} (output_server={magic_output_server!r}): {magic_info['check_output']}")

    with tempfile.TemporaryDirectory(prefix="gate0b_") as tmp:
        frame_log = os.path.join(tmp, "frames.csv")
        stats_out = os.path.join(tmp, "stats.json")
        stderr_path = os.path.join(tmp, "host.stderr.log")
        stderr_f = open(stderr_path, "w")
        proc = subprocess.Popen(
            [
                HOST_BIN,
                "--osc-port", str(TEST_PORT),
                "--syphon-name", TEST_SYPHON,
                "--size", "1920x1080",
                "--capture-mode", a.capture_mode,
                "--frame-log", frame_log,
                "--stats-out", stats_out,
            ],
            stdout=subprocess.DEVNULL,
            stderr=stderr_f,
        )

        magic_loaded_attempt = False
        try:
            # Wait for THREE_TEST Syphon server
            deadline = time.monotonic() + 15.0
            host_app = None
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    stderr_f.close()
                    raise RuntimeError(f"three-host exited early: {open(stderr_path).read()}")
                servers = run_probe("list", "--timeout", "0.25")
                match = next((s for s in servers if s["name"] == TEST_SYPHON), None)
                if match:
                    host_app = match["app_name"]
                    break
            if not host_app:
                stderr_f.close()
                raise RuntimeError(f"Syphon server {TEST_SYPHON} never appeared: {open(stderr_path).read()}")
            log(f"Host Syphon live: {TEST_SYPHON} - {host_app}")

            # Load three_test.magic in Magic (never touching Magic UI)
            magic_loaded_attempt = True
            ld = subprocess.run([sys.executable, MAGICPROJ, "load", TEST_MAGIC], capture_output=True, text=True)
            magic_info["load_ok"] = ld.returncode == 0
            magic_info["load_output"] = (ld.stdout + ld.stderr).strip()
            log(f"Magic load ok={magic_info['load_ok']}: {magic_info['load_output']}")
            time.sleep(1.5)

            # 3. Latency (50 steps alternating 0 and 1, 300-700 ms random gaps)
            log(f"Running {a.steps}-step latency test on {TEST_SYPHON} and Magic ({magic_output_server})...")
            latency_raw = run_probe(
                "latency",
                "--osc-port", str(TEST_PORT),
                "--steps", str(a.steps),
                "--server-a", TEST_SYPHON,
                "--app-a", host_app,
                "--server-b", magic_output_server,
                "--app-b", "Magic",
                "--timeout", "8",
            )
            log(
                f"Latency done: host p50={latency_raw['host']['p50_ms']}ms p99={latency_raw['host']['p99_ms']}ms "
                f"max={latency_raw['host']['max_ms']}ms (missed={latency_raw['host']['missed']}); "
                f"magic p50={latency_raw['magic']['p50_ms']}ms p99={latency_raw['magic']['p99_ms']}ms "
                f"max={latency_raw['magic']['max_ms']}ms (missed={latency_raw['magic']['missed']})"
            )

            # 4. Frame time (60 s at 1920x1080): probe both host and Magic concurrently
            log(f"Running {a.frame_seconds:.0f}s frame-time window at 1920x1080...")
            t_start_unix_ms = time.time() * 1000.0
            host_mon_proc = subprocess.Popen(
                [
                    PROBE_BIN, "monitor",
                    "--server", TEST_SYPHON, "--app", host_app,
                    "--duration", str(a.frame_seconds), "--refresh-hz", "60", "--timeout", "10",
                ],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            magic_mon_proc = subprocess.Popen(
                [
                    PROBE_BIN, "monitor",
                    "--server", magic_output_server, "--app", "Magic",
                    "--duration", str(a.frame_seconds), "--refresh-hz", "60", "--timeout", "10",
                ],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            host_mon_out, host_mon_err = host_mon_proc.communicate()
            magic_mon_out, magic_mon_err = magic_mon_proc.communicate()
            t_end_unix_ms = time.time() * 1000.0
            if host_mon_proc.returncode != 0:
                raise RuntimeError(f"host monitor failed: {host_mon_err.strip()}")
            if magic_mon_proc.returncode != 0:
                raise RuntimeError(f"magic monitor failed: {magic_mon_err.strip()}")
            host_mon = json.loads(host_mon_out)
            magic_mon = json.loads(magic_mon_out)

            time.sleep(1.1)  # ensure periodic flush of frame_log and stats_out
            host_inproc = parse_frame_window(frame_log, t_start_unix_ms, t_end_unix_ms) or {}
            log(
                f"Frame time done: host probe received={host_mon['frames_received']} dropped={host_mon['frames_dropped']} "
                f"interval p50={host_mon['frame_interval_ms']['p50']}ms p99={host_mon['frame_interval_ms']['p99']}ms "
                f"publish p50={(host_inproc.get('publish_cost_ms') or {}).get('p50')}ms "
                f"p99={(host_inproc.get('publish_cost_ms') or {}).get('p99')}ms; "
                f"magic interval p50={magic_mon['frame_interval_ms']['p50']}ms p99={magic_mon['frame_interval_ms']['p99']}ms"
            )

            # 5. Pixels: simultaneous host + Magic grabs at level=1 (white) and level=0 (black)
            os.makedirs(os.path.dirname(OUT_WHITE), exist_ok=True)
            send_osc_float(TEST_PORT, "/vj/level", 1.0)
            time.sleep(0.7)
            pair_white = run_probe(
                "grab_pair",
                "--server-a", TEST_SYPHON, "--app-a", host_app,
                "--server-b", magic_output_server, "--app-b", "Magic",
                "--out-b", OUT_WHITE, "--timeout", "5",
            )
            host_white, magic_white = pair_white["a"], pair_white["b"]
            match_white = luma_grid_match(host_white["luma_grid_16x9"], magic_white["luma_grid_16x9"])

            send_osc_float(TEST_PORT, "/vj/level", 0.0)
            time.sleep(0.7)
            pair_black = run_probe(
                "grab_pair",
                "--server-a", TEST_SYPHON, "--app-a", host_app,
                "--server-b", magic_output_server, "--app-b", "Magic",
                "--out-b", OUT_BLACK, "--timeout", "5",
            )
            host_black, magic_black = pair_black["a"], pair_black["b"]
            match_black = luma_grid_match(host_black["luma_grid_16x9"], magic_black["luma_grid_16x9"])
            log(
                f"Pixels: host bg white={host_white['background_mean_luma']} black={host_black['background_mean_luma']}; "
                f"magic bg white={magic_white['background_mean_luma']} black={magic_black['background_mean_luma']} "
                f"corr_upright white={match_white['corr_upright']} (flip={match_white['corr_flipped']}) "
                f"black={match_black['corr_upright']} (flip={match_black['corr_flipped']})"
            )
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
            if not stderr_f.closed:
                stderr_f.close()
            if magic_loaded_attempt:
                rest = subprocess.run([sys.executable, MAGICPROJ, "load", SHOW_MAGIC], capture_output=True, text=True)
                magic_info["restore_ok"] = rest.returncode == 0
                magic_info["restore_output"] = (rest.stdout + rest.stderr).strip()
                log(f"Restore show.magic ok={magic_info['restore_ok']}: {magic_info['restore_output']}")

        host_total_stats = json.loads(open(stats_out).read()) if os.path.exists(stats_out) else None

    checks = {
        "preconditions_ok": (not blender_pids) and (not godot_pids) and bool(magic_pids),
        "magic_check_ok": magic_info["check_ok"],
        "magic_load_ok": magic_info["load_ok"],
        "host_latency_ok": latency_raw["host"]["count"] == a.steps and latency_raw["host"]["missed"] == 0,
        "magic_latency_ok": latency_raw["magic"]["count"] == a.steps and latency_raw["magic"]["missed"] == 0,
        "host_frame_time_ok": host_mon["frames_received"] > 0,
        "magic_frame_time_ok": magic_mon["frames_received"] > 0,
        "host_pixels_ok": (
            host_white["background_mean_luma"] > 0.6
            and host_black["background_mean_luma"] < 0.2
            and host_white["cube_visible"]
            and host_black["cube_visible"]
            and host_white["upright"]
            and host_black["upright"]
        ),
        "magic_pixels_ok": (
            magic_white["background_mean_luma"] > 0.6
            and magic_black["background_mean_luma"] < 0.2
            and match_white["matches_host_upright"]
            and match_black["matches_host_upright"]
        ),
    }
    overall_pass = all(checks.values())

    report = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "pass": overall_pass,
        "checks": checks,
        "host_config": {
            "capture_mode": a.capture_mode,
            "osc_port": TEST_PORT,
            "syphon_name": TEST_SYPHON,
            "size": [1920, 1080],
        },
        "preconditions": preconditions,
        "magic": magic_info,
        "latency": {
            "steps": a.steps,
            "gap_ms_range": [300, 700],
            "host_syphon": latency_raw["host"],
            "magic_syphon": latency_raw["magic"],
        },
        "frame_time": {
            "window_s": a.frame_seconds,
            "host": {
                "server": host_mon["server"],
                "app_name": host_mon["app_name"],
                "width": host_mon["width"],
                "height": host_mon["height"],
                "duration_s": host_mon["duration_s"],
                "refresh_hz": host_mon["refresh_hz"],
                "refresh_interval_ms": host_mon["refresh_interval_ms"],
                "display_hz": host_mon["display_hz"],
                "expected_frames": host_mon["expected_frames"],
                "frames_received": host_mon["frames_received"],
                "frames_published": host_inproc.get("frames_published"),
                "frames_dropped": host_mon["frames_dropped"],
                "fps": host_mon["fps"],
                "frame_interval_ms": host_mon["frame_interval_ms"],
                "publish_cost_ms": host_inproc.get("publish_cost_ms"),
                "gpu_cost_ms": host_inproc.get("gpu_cost_ms"),
            },
            "magic": {
                "server": magic_mon["server"],
                "app_name": magic_mon["app_name"],
                "width": magic_mon["width"],
                "height": magic_mon["height"],
                "duration_s": magic_mon["duration_s"],
                "refresh_hz": magic_mon["refresh_hz"],
                "refresh_interval_ms": magic_mon["refresh_interval_ms"],
                "expected_frames": magic_mon["expected_frames"],
                "frames_received": magic_mon["frames_received"],
                "frames_dropped": magic_mon["frames_dropped"],
                "fps": magic_mon["fps"],
                "frame_interval_ms": magic_mon["frame_interval_ms"],
            },
            "host_full_run": host_total_stats,
        },
        "pixels": {
            "magic_white": {
                "png": os.path.relpath(OUT_WHITE, ROOT),
                "width": magic_white["width"],
                "height": magic_white["height"],
                "background_mean_luma": magic_white["background_mean_luma"],
                "full_mean_luma": magic_white["full_mean_luma"],
                "center_luma": magic_white["center_luma"],
                "host_match": match_white,
                "capture_skew_ms": pair_white["capture_skew_ms"],
            },
            "magic_black": {
                "png": os.path.relpath(OUT_BLACK, ROOT),
                "width": magic_black["width"],
                "height": magic_black["height"],
                "background_mean_luma": magic_black["background_mean_luma"],
                "full_mean_luma": magic_black["full_mean_luma"],
                "center_luma": magic_black["center_luma"],
                "host_match": match_black,
                "capture_skew_ms": pair_black["capture_skew_ms"],
            },
            "host_white": {
                "width": host_white["width"],
                "height": host_white["height"],
                "background_mean_luma": host_white["background_mean_luma"],
                "full_mean_luma": host_white["full_mean_luma"],
                "center_luma": host_white["center_luma"],
                "cube_visible": host_white["cube_visible"],
                "cube_centroid": [host_white["cube_centroid_x"], host_white["cube_centroid_y"]],
                "upright": host_white["upright"],
            },
            "host_black": {
                "width": host_black["width"],
                "height": host_black["height"],
                "background_mean_luma": host_black["background_mean_luma"],
                "full_mean_luma": host_black["full_mean_luma"],
                "center_luma": host_black["center_luma"],
                "cube_visible": host_black["cube_visible"],
                "cube_centroid": [host_black["cube_centroid_x"], host_black["cube_centroid_y"]],
                "upright": host_black["upright"],
            },
        },
    }

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    log(f"Wrote {os.path.relpath(a.out, ROOT)} (pass={overall_pass})")
    print(json.dumps(report, indent=2))
    return 0 if overall_pass else 1


if __name__ == "__main__":
    sys.exit(main())
