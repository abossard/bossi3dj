#!/usr/bin/env python3
"""Like-for-like benchmark of WebGL2 binary-IPC readback vs ScreenCaptureKit IOSurface at 1920x1080.

Measures both paths from the probe side on THREE_TEST:
  - 50-step OSC-to-Syphon latency (p50, p99, max)
  - 60 s host Syphon frame interval (p50, p99, max, fps, probe-side missed vsyncs)
Keeps in-process publish cost and per-frame Metal GPU cost as secondary metrics.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "three", "tests"))
import gate0b_measure as gm  # noqa: E402

HOST_BIN = gm.HOST_BIN
TEST_PORT = gm.TEST_PORT
TEST_SYPHON = gm.TEST_SYPHON


def _compact_grab(g):
    return {k: v for k, v in g.items() if k != "luma_grid_16x9"}


def bench_mode(mode, steps, seconds):
    status_before = gm.read_status()
    with tempfile.TemporaryDirectory(prefix=f"three_bench_{mode}_") as tmp:
        stats_path = os.path.join(tmp, "stats.json")
        frame_log = os.path.join(tmp, "frames.csv")
        stderr_path = os.path.join(tmp, "host.stderr.log")
        stderr_f = open(stderr_path, "w")
        proc = subprocess.Popen(
            [
                HOST_BIN,
                "--osc-port", str(TEST_PORT),
                "--syphon-name", TEST_SYPHON,
                "--size", "1920x1080",
                "--capture-mode", mode,
                "--frame-log", frame_log,
                "--stats-out", stats_path,
            ],
            stdout=subprocess.DEVNULL,
            stderr=stderr_f,
        )
        try:
            deadline = time.monotonic() + 15.0
            app_name = None
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    stderr_f.close()
                    raise RuntimeError(f"host ({mode}) exited early: {open(stderr_path).read()}")
                servers = gm.run_probe("list", "--timeout", "0.25")
                match = next((s for s in servers if s["name"] == TEST_SYPHON), None)
                if match:
                    app_name = match["app_name"]
                    break
            if not app_name:
                stderr_f.close()
                raise RuntimeError(f"{TEST_SYPHON} never appeared ({mode}): {open(stderr_path).read()}")

            # Wait for first real frame so WebView is initialized.
            gm.run_probe("grab", "--server", TEST_SYPHON, "--app", app_name, "--timeout", "10")

            # Verify OSC level=1 and level=0 pixel output + uprightness.
            gm.send_osc_float(TEST_PORT, "/vj/level", 1.0)
            time.sleep(0.6)
            grab_white = _compact_grab(gm.run_probe("grab", "--server", TEST_SYPHON, "--app", app_name, "--timeout", "5"))
            gm.send_osc_float(TEST_PORT, "/vj/level", 0.0)
            time.sleep(0.6)
            grab_black = _compact_grab(gm.run_probe("grab", "--server", TEST_SYPHON, "--app", app_name, "--timeout", "5"))

            # 1. Probe-side OSC-to-Syphon latency (50 steps by default).
            latency = gm.run_probe(
                "latency",
                "--osc-port", str(TEST_PORT),
                "--steps", str(steps),
                "--server-a", TEST_SYPHON,
                "--app-a", app_name,
                "--timeout", "8",
            )

            # 2. Probe-side host Syphon frame interval & missed vsyncs (60 s by default).
            t_start_unix_ms = time.time() * 1000.0
            client_mon = gm.run_probe(
                "monitor",
                "--server", TEST_SYPHON,
                "--app", app_name,
                "--duration", str(seconds),
                "--refresh-hz", "60",
                "--timeout", "10",
            )
            t_end_unix_ms = time.time() * 1000.0

            time.sleep(1.1)
            inproc_window = gm.parse_frame_window(frame_log, t_start_unix_ms, t_end_unix_ms)
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
            stderr_f.close()

            status_after = gm.read_status()
            host_stats = json.loads(open(stats_path).read()) if os.path.exists(stats_path) else None
            host_log = open(stderr_path).read().strip()
            return {
                "mode": mode,
                "app_name": app_name,
                "status_before": {
                    "load_1m": status_before.get("load_1m"),
                    "fps_trustworthy": status_before.get("fps_trustworthy"),
                },
                "status_after": {
                    "load_1m": status_after.get("load_1m"),
                    "fps_trustworthy": status_after.get("fps_trustworthy"),
                },
                "grab_white": grab_white,
                "grab_black": grab_black,
                "latency_probe": latency["host"],
                "monitor_probe": client_mon,
                "inproc_window": inproc_window,
                "host_stats": host_stats,
                "host_log": host_log,
            }
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
            if not stderr_f.closed:
                stderr_f.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--steps", type=int, default=50)
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--modes", nargs="+", default=["ipc", "sck"])
    ap.add_argument("--out", help="Optional JSON output file")
    a = ap.parse_args()

    gm.ensure_binaries()
    results = {}
    for m in a.modes:
        print(f"Benchmarking {m} ({a.steps} latency steps + {a.seconds:.0f}s frame window)...", file=sys.stderr, flush=True)
        results[m] = bench_mode(m, a.steps, a.seconds)

    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w") as f:
            json.dump(results, f, indent=2)
            f.write("\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
