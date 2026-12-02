"""Extract real OSC trace windows from docs/port/osc/show__drowning.jsonl.gz into traces.json.

Stdlib only. Run from repo root:
    python3 three/scenes/planet/concepts/swarm/extract_traces.py
"""
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SRC = REPO / "docs/port/osc/show__drowning.jsonl.gz"
OUT = HERE / "traces.json"

ADDRS = [
    "/vj/level",
    "/vj/bass",
    "/vj/beat",
    "/vj/hue",
    "/vj/intensity",
    "/vj/strobe",
    "/vj/shock",
    "/vj/height",
    "/vj/fog",
    "/vj/energy",
    "/vj/hit",
]
ADDR_IDX = {a: i for i, a in enumerate(ADDRS)}
DEFAULTS = {
    "/vj/level": 0.5,
    "/vj/bass": 0.0,
    "/vj/beat": 0.0,
    "/vj/hue": 0.0,
    "/vj/intensity": 0.5,
    "/vj/strobe": 0.0,
    "/vj/shock": 0.0,
    "/vj/height": 0.3,
    "/vj/fog": 0.35,
    "/vj/energy": 0.3,
    "/vj/hit": 0.0,
}

# Contiguous 8-10s windows from show__drowning.jsonl.gz:
# - calm:  158.0..166.6s (8.6s) -> quiet breakdown, low level/bass, high orbital height (0.331), zero recent shocks
# - build: 210.0..218.8s (8.8s) -> rising pre-drop tension, sustained mid level/bass, descending height (0.300->0.278)
# - drop:  213.0..222.1s (9.1s) -> mid-song drop with overlapping shocks (220.609 @ 0.60, 221.399 @ 1.298), peak intensity (0.564), low limb-skim height (0.250)
REAL_WINDOWS = {
    "calm": {"src_start": 158.0, "src_end": 166.6, "capture_t": 8.50},
    "build": {"src_start": 210.0, "src_end": 218.8, "capture_t": 8.70},
    "drop": {"src_start": 213.0, "src_end": 222.1, "capture_t": 8.52, "shock_t": 8.399},
}


def load_packets():
    packets = []
    with gzip.open(SRC, "rt") as f:
        header = json.loads(f.readline())
        for line in f:
            p = json.loads(line)
            t = p.get("t")
            a = p.get("a")
            v = p.get("v")
            if t is None or a not in ADDR_IDX or not v:
                continue
            packets.append((float(t), a, float(v[0])))
    return header, packets


def slice_window(packets, spec):
    t0 = spec["src_start"]
    t1 = spec["src_end"]
    init = dict(DEFAULTS)
    events = []
    for t, a, v in packets:
        if t < t0:
            init[a] = round(v, 5)
        elif t <= t1:
            events.append([round(t - t0, 4), ADDR_IDX[a], round(v, 5)])
        else:
            break
    # Clear any latched trigger value in init so pre-window pulses do not misfire at t=0.
    init["/vj/shock"] = 0.0
    init["/vj/hit"] = 0.0
    out = {
        "synthetic": False,
        "src_start": t0,
        "src_end": t1,
        "duration": round(t1 - t0, 4),
        "capture_t": spec["capture_t"],
        "init": init,
        "events": events,
    }
    if "shock_t" in spec:
        out["shock_t"] = spec["shock_t"]
    return out


def build_stress_window(drop_end_hue):
    """Synthetic worst-case 8.5s timeline:
    - All active core controls drive to maximum (1.0).
    - /vj/hue crosses the 0.99 -> 0.01 wrap seam cleanly and lands shifted +0.5 from drop.
    - Two overlapping shocks (1.5 each): first at t=7.90s, second at t=8.40s (0.10s before capture at 8.50s).
    """
    duration = 8.50
    capture_t = 8.50
    target_hue = round((drop_end_hue + 0.5) % 1.0, 4)  # ~0.356 (opposite drop's 0.856)
    init = dict(DEFAULTS)
    init.update({
        "/vj/level": 0.75,
        "/vj/bass": 0.65,
        "/vj/beat": 0.0,
        "/vj/hue": 0.92,
        "/vj/intensity": 0.80,
        "/vj/strobe": 0.0,
        "/vj/shock": 0.0,
        "/vj/height": 0.28,
        "/vj/fog": 0.45,
        "/vj/energy": 0.85,
        "/vj/hit": 0.0,
    })

    events = []
    steps = int(round(duration * 60))
    for i in range(steps + 1):
        t = round(i / 60.0, 4)
        u = t / duration
        # Ramp all active core rows smoothly to 1.0 by t=5.0s and hold at maximum through capture.
        ramp = min(1.0, u / 0.55)
        lvl = round(0.75 + 0.25 * ramp, 4)
        bass = round(0.65 + 0.35 * ramp, 4)
        inten = round(0.80 + 0.20 * ramp, 4)
        energy = round(0.85 + 0.15 * ramp, 4)
        # Beat and strobe drive to 1.0 across the final second.
        beat = 1.0 if t >= 7.5 else round(max(0.0, 1.0 - ((t * 2.5) % 1.0) * 2.2), 4)
        strobe = 1.0 if t >= 7.8 else (0.5 if ((i % 15) == 0 and t > 3.0) else 0.0)
        # Height pulls down to close oblique band edge (0.24) then holds.
        height = round(0.28 - 0.04 * ramp, 4)
        # Hue marches 0.92 -> 0.995 -> 0.005 -> target_hue (~0.356) cleanly across the wrap seam.
        # Unwrapped span from 0.92 across 1.0 to 1.0 + target_hue:
        span = (1.0 + target_hue) - 0.92
        hue_u = min(1.0, t / 7.5)
        hue = round((0.92 + span * hue_u) % 1.0, 4)

        events.append([t, ADDR_IDX["/vj/level"], lvl])
        events.append([t, ADDR_IDX["/vj/bass"], bass])
        events.append([t, ADDR_IDX["/vj/beat"], beat])
        events.append([t, ADDR_IDX["/vj/intensity"], inten])
        events.append([t, ADDR_IDX["/vj/energy"], energy])
        events.append([t, ADDR_IDX["/vj/strobe"], strobe])
        events.append([t, ADDR_IDX["/vj/height"], height])
        if i % 3 == 0 or t >= 7.5:
            events.append([t, ADDR_IDX["/vj/hue"], hue])

        # Overlapping 50ms shock pulses at t=7.90s and t=8.40s (0.10s before capture).
        in_s1 = 7.90 <= t < 7.95
        in_s2 = 8.40 <= t < 8.45
        prev_s1 = 7.90 <= ((i - 1) / 60.0) < 7.95
        prev_s2 = 8.40 <= ((i - 1) / 60.0) < 8.45
        if in_s1 and not prev_s1:
            events.append([t, ADDR_IDX["/vj/shock"], 1.5])
        elif prev_s1 and not in_s1:
            events.append([t, ADDR_IDX["/vj/shock"], 0.0])
        if in_s2 and not prev_s2:
            events.append([t, ADDR_IDX["/vj/shock"], 1.5])
        elif prev_s2 and not in_s2:
            events.append([t, ADDR_IDX["/vj/shock"], 0.0])

        # Hit pulse at t=8.30s
        if i == int(round(8.30 * 60)):
            events.append([t, ADDR_IDX["/vj/hit"], 1.0])
        elif i == int(round(8.35 * 60)):
            events.append([t, ADDR_IDX["/vj/hit"], 0.0])

    return {
        "synthetic": True,
        "duration": duration,
        "capture_t": capture_t,
        "shock_t": 8.40,
        "target_hue": target_hue,
        "init": init,
        "events": events,
    }


def main():
    header, packets = load_packets()
    windows = {}
    for name, spec in REAL_WINDOWS.items():
        windows[name] = slice_window(packets, spec)

    # Read drop hue at capture_t to anchor stress hue shift (+0.5).
    drop_hue = windows["drop"]["init"]["/vj/hue"]
    for t, idx, val in windows["drop"]["events"]:
        if t > windows["drop"]["capture_t"]:
            break
        if ADDRS[idx] == "/vj/hue":
            drop_hue = val

    windows["stress"] = build_stress_window(drop_hue)

    payload = {
        "source": str(SRC.relative_to(REPO)),
        "song": header.get("song"),
        "song_s": header.get("song_s"),
        "addrs": ADDRS,
        "defaults": DEFAULTS,
        "windows": windows,
    }
    OUT.write_text(json.dumps(payload, separators=(",", ":")))
    for k, w in windows.items():
        print(f"{k}: duration={w['duration']}s capture_t={w['capture_t']}s events={len(w['events'])}")


if __name__ == "__main__":
    main()
