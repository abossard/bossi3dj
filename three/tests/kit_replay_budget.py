"""Frame budget of a built scene over a whole recorded song, on the shared three-host.

Loads SCENE/dist into one slot (test ports, Syphon THREE_TEST_NIGHT), plays the recording inside the page (?replay=),
and reads Syphon with `syphon_probe monitor` in back-to-back windows for the song's length. Prints and writes JSON:
fps p50/p99 over the windows (p99 = the slowest 1 %), frame interval p50/p99 (ms), missed 60 Hz vsyncs, load before
and after, and the slot's state at the end.

    python3 tools/gpu_lock.py run --owner budget -- \
        python3 three/tests/kit_replay_budget.py --scene three/scenes/gravity_lattice \
        --recording docs/port/osc/three_show__synthetic_sim.jsonl.gz --out OUT.json
"""
import argparse
import gzip
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import three_host as th  # noqa: E402

PROBE = os.path.join(ROOT, "three", "tests", "dist", "syphon_probe")
OSC_PORT, PAGE_PORT, SLOT, SYPHON = 19201, 19210, "budget", "THREE_TEST_BUDGET"


def status():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "vj_status.py")], capture_output=True, text=True).stdout
    s = json.loads(out)
    return {"load_1m": s.get("load_1m"), "fps_trustworthy": s.get("fps_trustworthy")}


def song_seconds(recording):
    opener = gzip.open if recording.endswith(".gz") else open
    last = 0.0
    with opener(os.path.join(ROOT, recording), "rt") as f:
        for line in f:
            t = json.loads(line).get("t")
            if isinstance(t, (int, float)):
                last = t
    return last


def pct(values, q):
    v = sorted(x for x in values if x is not None)
    if not v:
        return None
    return v[min(len(v) - 1, int(round(q / 100 * (len(v) - 1))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, help="scene folder; its dist/ must be built (node three/kit/build.mjs)")
    ap.add_argument("--recording", default="docs/port/osc/three_show__synthetic_sim.jsonl.gz")
    ap.add_argument("--seconds", type=float, default=None, help="default: the recording's length")
    ap.add_argument("--window", type=float, default=10.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    dist = os.path.realpath(os.path.join(ROOT, a.scene, "dist"))
    seconds = a.seconds or song_seconds(a.recording)
    query = "replay=/%s&from=0" % a.recording.lstrip("/")
    before = status()
    res = th.start_or_attach(slots=[{"name": SLOT, "scene_dir": dist, "syphon_name": SYPHON, "page_port": PAGE_PORT}],
                             osc_port=OSC_PORT, capture_mode="ipc")
    started = bool(res["started"])
    try:
        th.switch_scene(SLOT, scene_dir=dist, port=PAGE_PORT, osc_port=OSC_PORT, capture_mode="ipc", page_query=query)
        windows = []
        t0 = time.time()
        while time.time() - t0 < seconds:
            span = min(a.window, seconds - (time.time() - t0))
            if span < 1.0:
                break
            r = subprocess.run([PROBE, "monitor", "--server", SYPHON, "--duration", "%.1f" % span, "--timeout", "10"],
                               capture_output=True, text=True)
            windows.append(json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr.strip()[-300:]})
        _, slot_state, _ = th.probe_slot_state(PAGE_PORT)
    finally:
        if started:
            th.stop_host(port=PAGE_PORT, osc_port=OSC_PORT)
    after = status()

    ok = [w for w in windows if "fps" in w]
    fps = [w["fps"] for w in ok]
    result = {
        "scene": a.scene, "recording": a.recording, "seconds": round(seconds, 1), "windows": len(windows),
        "failed_windows": len(windows) - len(ok),
        "fps_p50": pct(fps, 50), "fps_p99": pct(fps, 1),
        "frame_ms_p50": pct([w["frame_interval_ms"]["p50"] for w in ok], 50),
        "frame_ms_p99": max((w["frame_interval_ms"]["p99"] for w in ok if w["frame_interval_ms"]["p99"] is not None), default=None),
        "missed_vsyncs": sum(w["frames_dropped"] for w in ok),
        "frames_received": sum(w["frames_received"] for w in ok),
        "load_before": before, "load_after": after,
        "slot_state": {k: (slot_state or {}).get(k) for k in ("scene_dir", "generation", "backend", "capture_mode", "page_query")},
        "window_detail": windows,
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps({k: result[k] for k in ("scene", "fps_p50", "fps_p99", "frame_ms_p50", "frame_ms_p99", "missed_vsyncs", "failed_windows")}))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
