#!/usr/bin/env python3
"""The scene GPU time that the kit's Syphon path carries at 60 fps and at 30 fps (item frame-budget).

    python3 three/scenes/synth_borg/tools/frame_budget.py [--seconds 60] [--tiers 2:30:1] [--modes locked|free ...]
                                                          [--wait-quiet-minutes 90] [--label NAME]

The command takes the GPU lock itself (tools/gpu_lock.py, owner borg-budget). It starts or attaches to the one
shared three-host through tools/three_host.py on a test slot (udp 19201, page 19210, Syphon THREE_TEST_BUDGET) with
the calibrated load scene three/tests/webgpu_probe. It finds for each tier the load (`iters`) whose scene GPU time
at full resolution is nearest to the tier. For each mode it bisects the tiers, first for 60 Hz, then for 30 Hz
(a tier with no missed frame at 60 Hz has none at 30 Hz), and records each tier it tries for `--seconds` on the
Syphon path:
frames per second, missed frames against 60 Hz and against 30 Hz, the interval median, 95th and 99th percentile,
and the measured scene GPU time. Mode `locked` holds the internal resolution at 1.0, mode `free` lets the kit's
scaler work (default GPU budget). `load_1m` and `fps_trustworthy` (tools/vj_status.py) are recorded before and
after each tier.

A missed frame against a rate with period P: each interval dt between two Syphon frames counts round(dt / P) - 1.
The window edges count as frames, so a stall at the start or the end counts too.

Output: <item>/traces/<label>/ with calibration.json, one JSON per tier (with every arrival time) and result.json,
and the result table on stdout.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import three_host as th  # noqa: E402

ITEM = os.path.join(ROOT, "three", "scenes", "synth_borg", "project", "frame-budget")
PROBE_SCENE = os.path.join(ROOT, "three", "tests", "webgpu_probe")
PROBE_DIST = os.path.realpath(os.path.join(PROBE_SCENE, "dist"))
FRAMEWORKS = os.path.join(ROOT, "three", "host", "frameworks")
ARRIVALS_SRC = os.path.join(HERE, "syphon_arrivals.m")
ARRIVALS_BIN = os.path.join(ITEM, "artifacts", "bin", "syphon_arrivals")

OWNER = "borg-budget"
SLOT, SYPHON, OSC_PORT, PAGE_PORT = "budget", "THREE_TEST_BUDGET", 19201, 19210
PERIOD_60, PERIOD_30 = 1000.0 / 60.0, 1000.0 / 30.0
RECHECK_S = 300
NOT_QUIET = 4  # exit code: the machine was not quiet when the GPU lock came


def log(msg):
    print("[frame-budget %s] %s" % (time.strftime("%H:%M:%S"), msg), file=sys.stderr, flush=True)


# ---------------------------------------------------------------- calculations

def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    idx = p * (len(sorted_vals) - 1)
    lo, hi = int(idx), min(int(idx) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] * (1 - (idx - lo)) + sorted_vals[hi] * (idx - lo)


def missed(intervals, period):
    return sum(max(0, round(dt / period) - 1) for dt in intervals)


def interval_stats(arrivals_ms, duration_s):
    """Frame rate, missed frames and interval percentiles of one recording (arrival times in ms from its start)."""
    edges = [0.0] + list(arrivals_ms) + [duration_s * 1000.0]
    gaps = [b - a for a, b in zip(edges, edges[1:])]
    inner = sorted(b - a for a, b in zip(arrivals_ms, arrivals_ms[1:]))
    r = lambda v: None if v is None else round(v, 3)  # noqa: E731
    return {
        "frames": len(arrivals_ms),
        "fps": round(len(arrivals_ms) / duration_s, 2) if duration_s else None,
        "missed_60hz": missed(gaps, PERIOD_60),
        "missed_30hz": missed(gaps, PERIOD_30),
        "interval_ms": {"p50": r(percentile(inner, 0.5)), "p95": r(percentile(inner, 0.95)),
                        "p99": r(percentile(inner, 0.99)), "max": r(inner[-1] if inner else None)},
        "edge_gaps_ms": [r(gaps[0]), r(gaps[-1])],
    }


def pick_iters(points, target_ms):
    """The calibrated load whose scene GPU time is nearest to the target."""
    return min(points, key=lambda p: (abs(p["gpu_ms"] - target_ms), p["iters"]))


def largest_passing(targets, passes, lo=0):
    """Index of the largest target that passes, by bisection: passes(i) is true below a limit and false above it.
    lo is an index known to pass. None when even the first target fails."""
    hi = len(targets) - 1
    if passes(hi):
        return hi
    if lo == 0 and not passes(0):
        return None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if passes(mid):
            lo = mid
        else:
            hi = mid
    return lo


def budget(rows, rate_key, mode):
    """Largest tried scene GPU time with no missed frame, the smallest failing tier above it, and whether a
    passing tier lies above a failing one (then the bisection's assumption did not hold)."""
    mine = sorted((r for r in rows if r["mode"] == mode), key=lambda r: r["target_ms"])
    ok = [r for r in mine if r["syphon"][rate_key] == 0]
    best = ok[-1] if ok else None
    above = [r for r in mine if r["syphon"][rate_key] != 0 and (best is None or r["target_ms"] > best["target_ms"])]
    first_fail = min((r for r in mine if r["syphon"][rate_key] != 0), key=lambda r: r["target_ms"], default=None)
    pick = lambda r: None if not r else {  # noqa: E731
        "target_ms": r["target_ms"], "iters": r["iters"], "calibrated_gpu_ms": r["calibrated_gpu_ms"],
        "scene_gpu_ms_p50": r["scene_gpu_ms"]["p50"], "scene_gpu_ms_p95": r["scene_gpu_ms"]["p95"],
        "missed": r["syphon"][rate_key]}
    return {"largest_passing_tier": pick(best), "smallest_failing_tier_above": pick(above[0] if above else None),
            "pass_above_fail": bool(best and first_fail and first_fail["target_ms"] < best["target_ms"]),
            "tiers_tried": [r["target_ms"] for r in mine]}


def search(mode, targets, points, seconds, run_dir):
    tried = {}

    def passes(key):
        def at(i):
            if i not in tried:
                tried[i] = record_tier(mode, targets[i], pick_iters(points, targets[i]), seconds, run_dir)
            return tried[i]["syphon"][key] == 0
        return at

    found60 = largest_passing(targets, passes("missed_60hz"))
    largest_passing(targets, passes("missed_30hz"), lo=found60 or 0)
    return list(tried.values())


# ---------------------------------------------------------------- actions

def machine():
    s = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "vj_status.py")],
                                  capture_output=True, text=True, check=True).stdout)
    return {"at": datetime.datetime.now().isoformat(timespec="seconds"), "load_1m": s["load_1m"],
            "fps_trustworthy": s["fps_trustworthy"], "blender_pids": [p for p in s["blender_pids"] if is_blender(p)],
            "blender_pattern_pids": s["blender_pids"],
            "godot_pids": s["godot_pids"], "magic_pids": s["magic_pids"], "screen_locked": screen_locked()}


def is_blender(pid):
    """vj_status matches the whole command line; Copilot reviewer panes hold the Blender path in theirs."""
    comm = subprocess.run(["ps", "-o", "comm=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return comm.endswith("/MacOS/Blender")


def screen_locked():
    """WebKit renders no frame while the screen is locked."""
    out = subprocess.run(["ioreg", "-n", "Root", "-d1"], capture_output=True, text=True).stdout
    return '"CGSSessionScreenIsLocked"=Yes' in out


def quiet(m):
    return m["fps_trustworthy"] and not m["blender_pids"] and not m["godot_pids"]


def ensure_built():
    if not os.path.exists(os.path.join(PROBE_DIST, "index.html")):
        subprocess.run(["node", os.path.join(ROOT, "three", "kit", "build.mjs"), PROBE_SCENE], check=True)
    if not os.path.exists(ARRIVALS_BIN) or os.path.getmtime(ARRIVALS_SRC) > os.path.getmtime(ARRIVALS_BIN):
        os.makedirs(os.path.dirname(ARRIVALS_BIN), exist_ok=True)
        subprocess.run(["clang", "-ObjC", "-fobjc-arc", "-O2", "-Wall", "-F", FRAMEWORKS,
                        "-framework", "Syphon", "-framework", "Metal", "-framework", "Foundation",
                        "-framework", "QuartzCore", "-Wl,-rpath," + FRAMEWORKS, ARRIVALS_SRC, "-o", ARRIVALS_BIN],
                       check=True)


def read_report(path, gen):
    try:
        d = json.load(open(path))
    except (OSError, ValueError):
        return None
    return d if int(d.get("generation") or 0) == gen else None


def load_scene(query, report):
    """Switches the slot to the load scene with a query and waits until the page has passed its warm-up."""
    if os.path.exists(report):
        os.remove(report)
    st = th.switch_scene(SLOT, scene_dir=PROBE_DIST, port=PAGE_PORT, osc_port=OSC_PORT, capture_mode="ipc",
                         window_state="invisible", page_query=query, page_report=report)
    gen = int(st["generation"])
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        d = read_report(report, gen)
        if d and d.get("frames", 0) >= 180 and ((d.get("load") or {}).get("measured_gpu_ms") or {}).get("count", 0) >= 30:
            return gen
        time.sleep(0.25)
    raise RuntimeError("load scene did not warm up: %s" % query)


def calibrate(max_ms, run_dir):
    """Scene GPU time at full resolution for iters 0, 1, 2, ... until it passes max_ms."""
    report = os.path.join(run_dir, "page-report.json")
    load_scene("scale=1&iters=6", report)  # GPU clock warm-up before the sweep
    time.sleep(3)
    points = []
    iters = 0
    while True:
        gen = load_scene("scale=1&iters=%d" % iters, report)
        time.sleep(1.5)
        g = read_report(report, gen)["load"]["measured_gpu_ms"]
        points.append({"iters": iters, "gpu_ms": g["p50"], "gpu_ms_p95": g["p95"], "samples": g["window_count"]})
        log("calibration iters=%d scene gpu p50=%.2f ms" % (iters, g["p50"]))
        if g["p50"] >= max_ms + 0.5 or iters >= 256:
            return points
        iters += 1


def record_tier(mode, target_ms, point, seconds, run_dir):
    tag = "%s_%02dms" % (mode, target_ms)
    report = os.path.join(run_dir, "page-report.json")
    before = machine()
    query = ("scale=1&" if mode == "locked" else "") + "iters=%d&tier_ms=%d" % (point["iters"], target_ms)
    gen = load_scene(query, report)
    _, host0, _ = th.probe_slot_state(PAGE_PORT)
    proc = subprocess.Popen([ARRIVALS_BIN, "--server", SYPHON, "--duration", str(seconds), "--timeout", "10"],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    scales, windows = [], []
    while proc.poll() is None:
        time.sleep(1.0)
        d = read_report(report, gen)
        if d:
            scales.append((d.get("load") or {}).get("post_scale"))
        _, hs, _ = th.probe_slot_state(PAGE_PORT)
        ws = (hs or {}).get("window_state") or {}
        windows.append([ws.get("occluded"), ws.get("display_asleep"), ws.get("screen_locked")])
    out, err = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError("syphon_arrivals failed (%d): %s" % (proc.returncode, err.strip()))
    rec = json.loads(out)
    _, host1, _ = th.probe_slot_state(PAGE_PORT)
    page = read_report(report, gen) or {}
    after = machine()
    load = page.get("load") or {}
    cap0, cap1 = (host0 or {}).get("capture") or {}, (host1 or {}).get("capture") or {}
    delta = lambda a, b, k: (b.get(k) or 0) - (a.get(k) or 0)  # noqa: E731
    row = {
        "mode": mode, "target_ms": target_ms, "iters": point["iters"], "calibrated_gpu_ms": point["gpu_ms"],
        "page_query": query, "seconds": seconds,
        "machine_before": before, "machine_after": after,
        "trustworthy": quiet(before) and quiet(after),
        "host_pid": ((host1 or {}).get("host") or {}).get("pid"),
        "syphon": interval_stats(rec["arrivals_ms"], rec["duration_s"]),
        "syphon_size": [rec["width"], rec["height"]],
        "host_frames_published": delta(host0 or {}, host1 or {}, "frames"),
        "dropped_readback": delta(cap0, cap1, "frames_dropped_readback"),
        "dropped_ipc": delta(cap0, cap1, "frames_dropped_ipc"),
        "scene_gpu_ms": load.get("measured_gpu_ms") or {},
        "total_gpu_ms": load.get("post_total_gpu_ms") or {},
        "gpu_timing_method": load.get("gpu_timing_method"),
        "post_scale_samples": scales,
        "window_not_rendering": any(any(w) for w in windows),
        "page_raf_dt_ms": (page.get("frame_pacing") or {}).get("raf_dt_ms"),
        "page_errors": {k: (page.get("errors") or {}).get(k) for k in ("uncaptured_count", "device_lost_count")},
    }
    with open(os.path.join(run_dir, tag + ".json"), "w") as f:
        json.dump(dict(row, arrivals_ms=rec["arrivals_ms"]), f)
    s = row["syphon"]
    log("%s iters=%d gpu p50=%s fps=%s miss60=%d miss30=%d int p50/p95/p99=%s/%s/%s scale=%s load %s->%s" % (
        tag, point["iters"], row["scene_gpu_ms"].get("p50"), s["fps"], s["missed_60hz"], s["missed_30hz"],
        s["interval_ms"]["p50"], s["interval_ms"]["p95"], s["interval_ms"]["p99"],
        sorted(set(x for x in scales if x is not None)), before["load_1m"], after["load_1m"]))
    return row


def table(result):
    lines = ["mode   tier  iters  gpu_p50  fps    miss60  miss30  int_p50  int_p95  int_p99  scale      load     trust"]
    for r in sorted(result["tiers"], key=lambda r: (r["mode"], r["target_ms"])):
        s, sc = r["syphon"], sorted(set(x for x in r["post_scale_samples"] if x is not None))
        lines.append("%-6s %4d  %5d  %7s  %5s  %6d  %6d  %7s  %7s  %7s  %-9s  %4s>%-4s %s" % (
            r["mode"], r["target_ms"], r["iters"], r["scene_gpu_ms"].get("p50"), s["fps"], s["missed_60hz"],
            s["missed_30hz"], s["interval_ms"]["p50"], s["interval_ms"]["p95"], s["interval_ms"]["p99"],
            ",".join("%g" % x for x in sc), r["machine_before"]["load_1m"], r["machine_after"]["load_1m"],
            "yes" if r["trustworthy"] else "no"))
    lines.append("")
    for mode, rates in result["budget"].items():
        for rate, b in rates.items():
            fmt = lambda x: "none" if not x else "%s ms (tier %d, iters %d, p95 %s, missed %d)" % (  # noqa: E731
                x["scene_gpu_ms_p50"], x["target_ms"], x["iters"], x["scene_gpu_ms_p95"], x["missed"])
            lines.append("%s %s: largest passing %s; smallest failing above %s%s" % (
                mode, rate, fmt(b["largest_passing_tier"]), fmt(b["smallest_failing_tier_above"]),
                "; WARNING a passing tier lies above a failing one" if b["pass_above_fail"] else ""))
    lines.append("verdict: %s" % result["kind"])
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--tiers", default="2:30:1", help="first:last:step in ms of scene GPU time")
    ap.add_argument("--modes", nargs="+", default=["locked"], choices=("locked", "free"))
    ap.add_argument("--wait-quiet-minutes", type=float, default=0.0,
                    help="recheck every 5 min this long for a quiet machine; after it, run anyway as a ranking")
    ap.add_argument("--require-quiet", action="store_true",
                    help="wait for a quiet machine with no deadline, also when the GPU lock comes; never a ranking run")
    ap.add_argument("--label", default=None, help="trace folder name (default: date and time)")
    a = ap.parse_args()

    if not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
        deadline = None if a.require_quiet else time.monotonic() + a.wait_quiet_minutes * 60
        while True:
            m = machine()
            if (quiet(m) and not m["screen_locked"]) or (deadline is not None and time.monotonic() >= deadline):
                if m["screen_locked"]:
                    log("the screen is locked: WebKit renders no frame, nothing to measure")
                    sys.exit(3)
                lock = [sys.executable, os.path.join(ROOT, "tools", "gpu_lock.py"), "run", "--owner", OWNER, "--"]
                rc = subprocess.call(lock + [sys.executable, os.path.abspath(__file__)] + sys.argv[1:])
                if rc != NOT_QUIET:
                    sys.exit(rc)
            log("machine not quiet (load %s, blender %s, screen locked %s), recheck in 5 min" % (
                m["load_1m"], m["blender_pids"], m["screen_locked"]))
            time.sleep(RECHECK_S)

    first, last, step = (int(x) for x in a.tiers.split(":"))
    targets = list(range(first, last + 1, step))
    label = a.label or datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    run_dir = os.path.join(ITEM, "traces", label)
    os.makedirs(run_dir, exist_ok=True)
    ensure_built()
    if a.require_quiet and not quiet(machine()):
        log("machine not quiet when the GPU lock came: lock given back")
        sys.exit(NOT_QUIET)
    if screen_locked():  # it can lock while the command waits for the GPU lock
        log("the screen is locked: WebKit renders no frame, nothing to measure")
        sys.exit(3)
    awake = subprocess.Popen(["/usr/bin/caffeinate", "-d", "-i", "-w", str(os.getpid())])
    try:
        start = th.start_or_attach(slots=[{"name": SLOT, "scene_dir": PROBE_DIST, "syphon_name": SYPHON,
                                           "page_port": PAGE_PORT}],
                                   osc_port=OSC_PORT, capture_mode="ipc", window_state="invisible",
                                   page_query="scale=1&iters=0")
    except th.HostError:
        if set(th.get_status(osc_port=OSC_PORT)["slots"]) == {SLOT}:  # a host this command started
            th.stop_host(port=PAGE_PORT, osc_port=OSC_PORT)
        raise
    log("three-host pid %s (%s)" % (start["pid"], "started" if start["started"] else "attached"))
    machine_start = machine()
    try:
        points = calibrate(targets[-1], run_dir)
        with open(os.path.join(run_dir, "calibration.json"), "w") as f:
            json.dump({"machine": machine_start, "points": points}, f, indent=1)
        rows = [r for mode in a.modes for r in search(mode, targets, points, a.seconds, run_dir)]
    finally:
        if start["started"]:
            th.stop_host(port=PAGE_PORT, osc_port=OSC_PORT)
        awake.terminate()

    rates = {"60fps": "missed_60hz", "30fps": "missed_30hz"}
    trusted = all(r["trustworthy"] and not r["window_not_rendering"] for r in rows)
    result = {
        "label": label, "seconds_per_tier": a.seconds, "targets_ms": targets, "modes": a.modes,
        "host_pid": start["pid"], "single_host_pid": all(r["host_pid"] == start["pid"] for r in rows),
        "kind": "frame times (every tier fps_trustworthy, no Blender or Godot, window rendering)" if trusted
                else "ranking (a tier ran on a machine that was not quiet, or with the window not rendering)",
        "budget": {mode: {rate: budget(rows, key, mode) for rate, key in rates.items()} for mode in a.modes},
        "calibration": points,
        "tiers": rows,
    }
    with open(os.path.join(run_dir, "result.json"), "w") as f:
        json.dump(result, f, indent=1)
    print(table(result))
    log("wrote %s" % os.path.relpath(run_dir, ROOT))


if __name__ == "__main__":
    main()
