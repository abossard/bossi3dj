"""Extract contiguous real OSC windows from docs/port/osc/show__drowning.jsonl.gz
into traces.json for the Horizon concept vertical slice.

Usage:
    python3 three/scenes/planet/concepts/horizon/extract_traces.py
"""
import gzip
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT.parent / "docs" / "port" / "osc" / "show__drowning.jsonl.gz"
OUT = Path(__file__).resolve().parent / "traces.json"

# Addresses consumed by Horizon (shared core v0 + proposed scene rows).
ADDRS = [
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
    "/vj/height",
    "/vj/fog",
]
ADDR_INDEX = {a: i for i, a in enumerate(ADDRS)}

# Contract defaults for addresses absent in the recorded show (e.g. /vj/energy, /vj/hit).
DEFAULTS = {
    "/vj/level": 0.5,
    "/vj/bass": 0.0,
    "/vj/beat": 0.0,
    "/vj/hue": 0.0,
    "/vj/intensity": 0.5,
    "/vj/strobe": 0.0,
    "/vj/energy": 0.3,
    "/vj/hit": 0.0,
    "/vj/shock": 0.0,
    "/vj/cam": 0.0,
    "/vj/height": 0.3,
    "/vj/fog": 0.35,
}

# Contiguous real-song windows (8 to 10 s each) from show__drowning.jsonl.gz:
# - calm:  mid-song breakdown (low bass/level, elevated height & fog, quiet shocks)
# - build: rising pre-drop tension (sustained bass, sinking height, rising intensity)
# - drop:  peak drop impact (high level/bass/intensity, low height, dual overlapping shocks at 220.609 & 221.399)
WINDOWS = {
    "calm":  {"t0": 157.5, "t1": 166.5, "capture_at": 8.65, "motion_start": 8.50},
    "build": {"t0": 210.0, "t1": 219.2, "capture_at": 9.00},
    "drop":  {"t0": 213.0, "t1": 222.2, "capture_at": 8.48, "shock_anchor": 8.399},
}


def load_recording(path: Path):
    events = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        header = json.loads(f.readline())
        for line in f:
            pkt = json.loads(line)
            t = pkt["t"]
            a = pkt["a"]
            vals = pkt.get("v")
            if t < 0 or a not in ADDR_INDEX or not vals:
                continue
            events.append((float(t), ADDR_INDEX[a], float(vals[0])))
    return header, events


def slice_window(events, t0: float, t1: float):
    # Track latest known value right before t0 so replay starts without a step from zero.
    state = [DEFAULTS[a] for a in ADDRS]
    sliced = []
    for t, ai, v in events:
        if t < t0:
            state[ai] = v
        elif t <= t1:
            sliced.append([round(t - t0, 4), ai, round(v, 4)])
        else:
            break
    # Triggers should not start latched high from before the window.
    state[ADDR_INDEX["/vj/shock"]] = 0.0
    state[ADDR_INDEX["/vj/hit"]] = 0.0
    return {
        "duration": round(t1 - t0, 4),
        "source_range_s": [t0, t1],
        "initial": [round(x, 4) for x in state],
        "events": sliced,
    }


def build_stress_trace(drop_hue: float):
    """Synthetic worst-case timeline (8.0 s):
    - All active core rows driven to maximum.
    - /vj/hue crosses the 0.99 -> 0.01 wrap seam smoothly and lands shifted by 0.5 from drop.
    - Two overlapping /vj/shock 50 ms pulses (1.5): first at t=7.45 s, second at t=7.90 s (0.10 s before capture).
    """
    duration = 8.0
    capture_at = 8.0
    target_hue = (drop_hue + 0.5) % 1.0  # ~0.356 when drop_hue ~0.856

    initial = [DEFAULTS[a] for a in ADDRS]
    initial[ADDR_INDEX["/vj/hue"]] = round(drop_hue, 4)
    initial[ADDR_INDEX["/vj/height"]] = 0.24
    initial[ADDR_INDEX["/vj/fog"]] = 0.45

    events = []
    # Ramp core rows to max over the first 2 s, hold at maximum through capture.
    steps = int(duration * 60)
    for k in range(steps + 1):
        t = round(k / 60.0, 4)
        ramp = min(1.0, t / 1.5)
        smooth = ramp * ramp * (3.0 - 2.0 * ramp)

        # Core rows at max
        events.append([t, ADDR_INDEX["/vj/level"], round(0.5 + 0.5 * smooth, 4)])
        events.append([t, ADDR_INDEX["/vj/bass"], round(smooth, 4)])
        events.append([t, ADDR_INDEX["/vj/intensity"], round(0.5 + 0.5 * smooth, 4)])
        events.append([t, ADDR_INDEX["/vj/energy"], round(0.3 + 0.7 * smooth, 4)])
        # Beat and strobe sustain high pulses into capture
        beat_v = 1.0 if (t >= 7.0 or math.fmod(t, 0.46875) < 0.12) else 0.7
        strobe_v = 1.0 if t >= 7.2 else round(0.8 * smooth, 4)
        events.append([t, ADDR_INDEX["/vj/beat"], round(beat_v, 4)])
        events.append([t, ADDR_INDEX["/vj/strobe"], round(strobe_v, 4)])

        # Hue sweep crossing 0.99 -> 0.01 seam cleanly and landing at drop_hue + 0.5
        if k % 3 == 0:
            u = min(1.0, t / 6.5)
            h = (drop_hue + 0.5 * u) % 1.0
            events.append([t, ADDR_INDEX["/vj/hue"], round(h, 4)])

    # Hit trigger and two overlapping max shocks (50 ms pulses, second at capture - 0.10 s)
    def add_pulse(addr, t_start, amp, width=0.05):
        ai = ADDR_INDEX[addr]
        events.append([round(t_start, 4), ai, round(amp, 4)])
        events.append([round(t_start + width, 4), ai, 0.0])

    add_pulse("/vj/hit", 7.35, 1.0, 0.05)
    add_pulse("/vj/shock", 7.45, 1.5, 0.05)
    add_pulse("/vj/shock", 7.90, 1.5, 0.05)

    events.sort(key=lambda e: e[0])
    return {
        "duration": duration,
        "capture_at": capture_at,
        "synthetic": True,
        "hue_target": round(target_hue, 4),
        "initial": [round(x, 4) for x in initial],
        "events": events,
    }


def main():
    header, events = load_recording(SRC)
    traces = {}
    for name, cfg in WINDOWS.items():
        tr = slice_window(events, cfg["t0"], cfg["t1"])
        tr["capture_at"] = cfg["capture_at"]
        if "motion_start" in cfg:
            tr["motion_start"] = cfg["motion_start"]
        if "shock_anchor" in cfg:
            tr["shock_anchor"] = cfg["shock_anchor"]
        traces[name] = tr

    # Find drop's hue near capture_at for exact +0.5 hue shift in stress.
    drop_hue = traces["drop"]["initial"][ADDR_INDEX["/vj/hue"]]
    for t, ai, v in traces["drop"]["events"]:
        if t <= traces["drop"]["capture_at"] and ai == ADDR_INDEX["/vj/hue"]:
            drop_hue = v

    traces["stress"] = build_stress_trace(drop_hue)

    payload = {
        "source": {
            "recording": "docs/port/osc/show__drowning.jsonl.gz",
            "song": header.get("song", "drowning.mp3"),
            "song_s": round(float(header.get("song_s", 0.0)), 3),
        },
        "addrs": ADDRS,
        "defaults": [DEFAULTS[a] for a in ADDRS],
        "traces": traces,
    }
    OUT.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")

    # Compact summary for verification.
    for name, tr in traces.items():
        shocks = [e for e in tr["events"] if e[1] == ADDR_INDEX["/vj/shock"] and e[2] > 0.1]
        print(f"{name:6s}: duration={tr['duration']:.2f}s capture_at={tr['capture_at']:.3f}s events={len(tr['events']):5d} shock_pkts={len(shocks)}")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
