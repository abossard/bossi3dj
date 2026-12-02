#!/usr/bin/env python3
"""Like-for-like benchmark of WebGL2 binary-IPC readback vs ScreenCaptureKit IOSurface at 1920x1080.

Drives one long-lived three-host through tools/three_host.py (never launching extra windows),
switching capture_mode via POST /api/scene:
  - 50-step OSC-to-Syphon latency (p50, p99, max)
  - 60 s host Syphon frame interval (p50, p99, max, fps, probe-side missed vsyncs)
Keeps in-process publish cost and per-frame Metal GPU cost from GET /api/state as secondary metrics.
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "three", "tests"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gate0b_measure as gm  # noqa: E402
import three_host as th  # noqa: E402

TEST_PORT = gm.TEST_PORT
TEST_SYPHON = gm.TEST_SYPHON
PAGE_PORT = 19210


def _compact_grab(g):
    return {k: v for k, v in g.items() if k != "luma_grid_16x9"}


def bench_mode(slot_name, slot_port, syphon_name, mode, steps, seconds, window_state):
    status_before = gm.read_status()
    th.switch_scene(
        slot_name,
        scene_dir="embedded",
        port=slot_port,
        osc_port=TEST_PORT,
        capture_mode=mode,
        window_state=window_state,
    )
    time.sleep(1.5)

    servers = gm.run_probe("list", "--timeout", "0.5")
    match = next((s for s in servers if s["name"] == syphon_name), None)
    if not match:
        raise RuntimeError(f"{syphon_name} not found in Syphon directory ({mode})")
    app_name = match["app_name"]

    gm.run_probe("grab", "--server", syphon_name, "--app", app_name, "--timeout", "10")

    gm.send_osc_float(TEST_PORT, "/vj/level", 1.0)
    time.sleep(0.6)
    grab_white = _compact_grab(gm.run_probe("grab", "--server", syphon_name, "--app", app_name, "--timeout", "5"))
    gm.send_osc_float(TEST_PORT, "/vj/level", 0.0)
    time.sleep(0.6)
    grab_black = _compact_grab(gm.run_probe("grab", "--server", syphon_name, "--app", app_name, "--timeout", "5"))

    latency = gm.run_probe(
        "latency",
        "--osc-port", str(TEST_PORT),
        "--steps", str(steps),
        "--server-a", syphon_name,
        "--app-a", app_name,
        "--timeout", "8",
    )

    client_mon = gm.run_probe(
        "monitor",
        "--server", syphon_name,
        "--app", app_name,
        "--duration", str(seconds),
        "--refresh-hz", "60",
        "--timeout", "10",
    )

    _, slot_state, _ = th.probe_slot_state(slot_port)
    status_after = gm.read_status()
    return {
        "mode": mode,
        "app_name": app_name,
        "host_pid": (slot_state or {}).get("host", {}).get("pid"),
        "generation": (slot_state or {}).get("generation"),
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
        "host_state": slot_state,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--steps", type=int, default=50)
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--modes", nargs="+", default=["ipc", "sck"])
    ap.add_argument("--window-state", default="offscreen")
    ap.add_argument("--keep-alive", action="store_true")
    ap.add_argument("--out", help="Optional JSON output file")
    a = ap.parse_args()

    if not os.path.exists(gm.PROBE_BIN):
        gm.ensure_binaries()

    existing = th.get_status(osc_port=TEST_PORT)
    started_here = False
    if existing["running"]:
        slot_name = next(iter(existing["slots"].keys()))
        st = existing["slots"][slot_name]
        slot_port = int(st["host"]["slots"][slot_name]["page_port"])
        syphon_name = st["syphon_name"]
    else:
        slot_name = "a"
        slot_port = PAGE_PORT
        syphon_name = TEST_SYPHON
        res = th.start_or_attach(
            slots=[{
                "name": slot_name,
                "scene_dir": "embedded",
                "syphon_name": syphon_name,
                "page_port": slot_port,
            }],
            osc_port=TEST_PORT,
            capture_mode=a.modes[0],
            window_state=a.window_state,
        )
        started_here = bool(res["started"])

    results = {}
    try:
        for m in a.modes:
            ws = "background" if m == "sck" and a.window_state == "offscreen" else a.window_state
            print(f"Benchmarking {m} ({a.steps} latency steps + {a.seconds:.0f}s frame window)...", file=sys.stderr, flush=True)
            results[m] = bench_mode(slot_name, slot_port, syphon_name, m, a.steps, a.seconds, ws)
    finally:
        if started_here and not a.keep_alive:
            th.stop_host(port=slot_port, osc_port=TEST_PORT)

    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w") as f:
            json.dump(results, f, indent=2)
            f.write("\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
