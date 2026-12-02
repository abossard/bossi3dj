"""Deterministically extract 4 real 5-second OSC windows from show__drowning.jsonl.gz.

Usage:
    python3 three/scenes/gravity_lattice/concepts/extract_osc_slices.py
"""
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "docs/port/osc/show__drowning.jsonl.gz"
OUT = Path(__file__).resolve().parent / "osc_slices.json"

WINDOW_S = 5.0
KEEP_ADDRS = {
    "/vj/level",
    "/vj/bass",
    "/vj/beat",
    "/vj/shock",
    "/vj/strobe",
    "/vj/intensity",
    "/vj/fog",
    "/vj/fog_glow",
    "/vj/cam_speed",
    "/vj/height",
    "/vj/hue",
    "/vj/grid_speed",
    "/vj/energy",
    "/vj/hit",
}

# Real moments selected from drowning.mp3 raw OSC trace:
# - idle:  264.50s (quiet breakdown floor: level ~0.07, bass ~0.01, zero shock in 5s)
# - build: 220.45s (coiled riser 0.17s before climax: sustained bass ~0.43, rising fog 0.35->0.42, zero shock/beat)
# - drop:  220.76s (0.14s after track-max 1.50 shock + 0.37 strobe + 0.98 bass + 0.58 intensity peak)
# - hero:   70.18s (sustained full-energy peak: 4s avg level ~0.72, bass ~0.68, rhythmic 0.60 groove shock)
SLICE_SPECS = [
    ("idle", 264.50, "Quiet breakdown floor with minimal signal and zero shocks across the 5 s window"),
    ("build", 220.45, "Sustained rising tension and climbing fog 0.17 s before the 220.62 s climax impact"),
    ("drop", 220.76, "Hard transient impact 0.14 s after the track-maximum 1.50 /vj/shock and 0.98 /vj/bass peak"),
    ("hero", 70.18, "Sustained full-energy peak moment with high level, deep bass, and steady rhythmic groove"),
]


def extract():
    with gzip.open(SRC, "rt", encoding="utf-8") as fh:
        header = json.loads(fh.readline())
        raw = [json.loads(line) for line in fh]

    slices = {}
    for name, target_s, note in SLICE_SPECS:
        start_s = round(target_s - WINDOW_S, 4)
        initial = {}
        events = []
        for ev in raw:
            t = float(ev["t"])
            addr = ev["a"]
            vals = ev.get("v")
            if addr not in KEEP_ADDRS or not vals:
                continue
            val = round(float(vals[0]), 5)
            if t < start_s:
                initial[addr] = val
            elif t <= target_s + 2.0:
                events.append([round(t - start_s, 4), addr, val])

        in_win = [e for e in events if e[0] <= WINDOW_S]
        by_addr = {}
        for _, a, v in in_win:
            by_addr.setdefault(a, []).append(v)
        stats = {}
        for a in ("/vj/level", "/vj/bass", "/vj/beat", "/vj/shock", "/vj/strobe", "/vj/intensity", "/vj/fog", "/vj/hue"):
            xs = by_addr.get(a, [initial.get(a, 0.0)])
            stats[a] = {
                "mean": round(sum(xs) / len(xs), 4),
                "max": round(max(xs), 4),
                "last": round(xs[-1], 4),
            }

        slices[name] = {
            "target_s": target_s,
            "window_start_s": start_s,
            "window_s": WINDOW_S,
            "headroom_s": 2.0,
            "note": note,
            "event_count": len(in_win),
            "initial": initial,
            "stats_5s": stats,
            "events": events,
        }

    payload = {
        "source": {
            "file": "docs/port/osc/show__drowning.jsonl.gz",
            "song": header.get("song"),
            "song_sha256_16": header.get("song_sha256_16"),
            "song_s": header.get("song_s"),
        },
        "window_s": WINDOW_S,
        "slices": slices,
    }
    OUT.write_text(json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf-8")
    for name, s in slices.items():
        st = s["stats_5s"]
        print(
            f"{name:5s} t={s['target_s']:6.2f}s events={s['event_count']:4d} "
            f"lvl={st['/vj/level']['mean']:.2f}/{st['/vj/level']['last']:.2f} "
            f"bass={st['/vj/bass']['mean']:.2f}/{st['/vj/bass']['last']:.2f} "
            f"shk_max={st['/vj/shock']['max']:.2f} strb_max={st['/vj/strobe']['max']:.2f} "
            f"fog={st['/vj/fog']['last']:.2f} int={st['/vj/intensity']['last']:.2f} hue={st['/vj/hue']['last']:.2f}"
        )


if __name__ == "__main__":
    extract()
