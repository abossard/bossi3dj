"""Extract real OSC trace windows from docs/port/osc/show__drowning.jsonl.gz.

Run from repo root:
    python3 three/scenes/planet/concepts/aurora/extract_traces.py

Writes three/scenes/planet/concepts/aurora/traces.json containing:
- calm:   real 9.0 s breakdown window [255.0, 264.0] (low bass, real hue seam wrap)
- build:  real 9.0 s rising-tension window [211.0, 220.0] (pre-drop build)
- drop:   real 9.3 s heavy-kick window [4.0, 13.3] (three overlapping shocks; capture at +0.15 s after 3rd)
- stress: synthetic 9.0 s worst-case timeline (all active rows maxed, hue crosses 0.99->0.01 to 0.5,
          two overlapping 1.5 shocks with the second 0.1 s before capture)
- idle:   30.0 s OSC silence specification (contract defaults only)
"""
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SOURCE = REPO / "docs" / "port" / "osc" / "show__drowning.jsonl.gz"
CONTRACT = REPO / "osc" / "contract.json"
OUT = HERE / "traces.json"

ACTIVE_ADDRS = [
    "/vj/level",
    "/vj/bass",
    "/vj/beat",
    "/vj/hue",
    "/vj/intensity",
    "/vj/strobe",
    "/vj/energy",
    "/vj/hit",
    "/vj/shock",
    "/vj/cam",
    "/vj/takeover",
    "/vj/fog",
    "/vj/height",
    "/vj/cam_speed",
]

WINDOWS = {
    "calm": {"t0": 255.0, "t1": 264.0, "capture_s": 9.0},
    "build": {"t0": 211.0, "t1": 220.0, "capture_s": 9.0},
    "drop": {"t0": 4.0, "t1": 13.3, "capture_s": 8.755, "shock_ref_s": 8.605},
}


def load_defaults():
    data = json.loads(CONTRACT.read_text(encoding="utf-8"))
    by_addr = {r["address"]: r for r in data["controls"]}
    return {a: float(by_addr[a]["default"]) for a in ACTIVE_ADDRS}


def load_source_events():
    active = set(ACTIVE_ADDRS)
    events = []
    with gzip.open(SOURCE, "rt", encoding="utf-8") as f:
        header = json.loads(f.readline())
        for line in f:
            pkt = json.loads(line)
            a = pkt.get("a")
            v = pkt.get("v")
            if a in active and v:
                events.append((float(pkt["t"]), a, float(v[0])))
    return header, events


def slice_window(events, defaults, addr_idx, t0, t1, capture_s, shock_ref_s=None):
    initial = dict(defaults)
    sliced = []
    for t, a, v in events:
        if t < t0:
            initial[a] = v
        elif t <= t1:
            sliced.append([round(t - t0, 4), addr_idx[a], round(v, 5)])
    # Zero out stale pre-window trigger pulses so initial state is clean
    initial["/vj/shock"] = 0.0
    initial["/vj/hit"] = 0.0
    out = {
        "source_t0": t0,
        "source_t1": t1,
        "duration_s": round(t1 - t0, 4),
        "capture_s": capture_s,
        "initial": {a: round(initial[a], 5) for a in ACTIVE_ADDRS},
        "events": sliced,
    }
    if shock_ref_s is not None:
        out["shock_ref_s"] = shock_ref_s
    return out


def build_stress_trace(defaults, addr_idx):
    initial = dict(defaults)
    initial["/vj/hue"] = 0.94
    ev = []

    def emit(t, addr, val):
        ev.append([round(t, 4), addr_idx[addr], round(val, 5)])

    # Ramp all active controls to worst-case max, cross hue 0.99 -> 0.01 -> 0.50,
    # include an out-of-range value early to exercise sanitization.
    steps = 180
    dur = 9.0
    for i in range(steps + 1):
        t = i * (dur / steps)
        u = min(1.0, t / 2.5)
        emit(t, "/vj/level", 1.0 if u >= 1.0 else 0.5 + 0.5 * u)
        emit(t, "/vj/bass", 1.0 if u >= 1.0 else u)
        emit(t, "/vj/intensity", 1.0 if u >= 1.0 else 0.5 + 0.5 * u)
        emit(t, "/vj/strobe", 1.0 if t >= 6.5 else 0.0)
        emit(t, "/vj/energy", 1.0)
        emit(t, "/vj/fog", 1.0 if u >= 1.0 else 0.35 + 0.65 * u)
        emit(t, "/vj/height", 1.0 if u >= 1.0 else 0.3 + 0.7 * u)
        emit(t, "/vj/cam_speed", 1.0)
        # Beat sawtooth pulses at 128 BPM finishing right on a beat at t = 9.0
        beat_phase = ((t - 9.0) * (128.0 / 60.0)) % 1.0
        beat_val = 1.0 if beat_phase < 0.06 else max(0.0, 1.0 - beat_phase * 2.2)
        emit(t, "/vj/beat", beat_val)

        # Hue starts at 0.94, crosses 0.99 -> 0.01 seam around t=2.0..2.8, reaches 0.50 by t=7.5
        if t < 1.8:
            h = 0.94 + (0.05 * (t / 1.8))
        elif t < 2.2:
            h = 0.99
        elif t < 2.6:
            h = 0.01
        elif t < 7.5:
            h = 0.01 + 0.49 * ((t - 2.6) / (7.5 - 2.6))
        else:
            h = 0.50
        emit(t, "/vj/hue", h % 1.0)

    # Out-of-range wire spikes early in window to verify sanitization
    emit(1.0, "/vj/level", 2.75)
    emit(1.05, "/vj/bass", -0.8)
    emit(1.1, "/vj/level", 1.0)
    emit(1.1, "/vj/bass", 1.0)

    # Two overlapping max shocks (50 ms pulses), second fired 0.1 s before capture (t=8.90)
    emit(8.55, "/vj/shock", 1.5)
    emit(8.60, "/vj/shock", 0.0)
    emit(8.90, "/vj/shock", 1.5)
    emit(8.95, "/vj/shock", 0.0)
    emit(8.80, "/vj/hit", 1.0)
    emit(8.85, "/vj/hit", 0.0)

    ev.sort(key=lambda item: item[0])
    return {
        "synthetic": True,
        "duration_s": dur,
        "capture_s": dur,
        "initial": {a: round(initial[a], 5) for a in ACTIVE_ADDRS},
        "events": ev,
    }


def main():
    defaults = load_defaults()
    header, events = load_source_events()
    addr_idx = {a: i for i, a in enumerate(ACTIVE_ADDRS)}

    traces = {
        "source": {
            "file": "docs/port/osc/show__drowning.jsonl.gz",
            "song": header.get("song"),
            "song_s": header.get("song_s"),
        },
        "addresses": ACTIVE_ADDRS,
        "defaults": defaults,
        "windows": {},
    }

    for name, cfg in WINDOWS.items():
        traces["windows"][name] = slice_window(
            events,
            defaults,
            addr_idx,
            cfg["t0"],
            cfg["t1"],
            cfg["capture_s"],
            cfg.get("shock_ref_s"),
        )

    traces["windows"]["stress"] = build_stress_trace(defaults, addr_idx)
    traces["windows"]["idle"] = {
        "synthetic": True,
        "duration_s": 30.0,
        "capture_s": 30.0,
        "initial": defaults,
        "events": [],
    }

    OUT.write_text(json.dumps(traces, separators=(",", ":")), encoding="utf-8")
    summary = {k: len(v["events"]) for k, v in traces["windows"].items()}
    print(f"wrote {OUT.relative_to(REPO)} ({OUT.stat().st_size} bytes) events={summary}")


if __name__ == "__main__":
    main()
