"""Profile a recorded Magic OSC log: per-row rate, range, max step, and 10 s section means.

    python3 three/scenes/colossus/tools/osc_profile.py docs/port/osc/show__drowning.jsonl.gz > out.json
"""
import gzip
import json
import sys
from collections import defaultdict


def load(path):
    with gzip.open(path, "rt") as f:
        head = json.loads(f.readline())
        rows = [json.loads(line) for line in f]
    return head, rows


def profile(rows, song_s, section_s=10.0):
    series = defaultdict(list)
    for r in rows:
        if r["t"] >= 0 and r["v"]:
            series[r["a"]].append((r["t"], float(r["v"][0])))
    out = {}
    for addr, pts in sorted(series.items()):
        vals = [v for _, v in pts]
        steps = [abs(b[1] - a[1]) for a, b in zip(pts, pts[1:])]
        changes = sum(1 for s in steps if s > 1e-6)
        rising = sum(1 for a, b in zip(pts, pts[1:]) if a[1] < 0.5 <= b[1])
        sections = defaultdict(list)
        for t, v in pts:
            sections[int(t // section_s)].append(v)
        out[addr] = {
            "hz": round(len(pts) / song_s, 1),
            "changes": changes,
            "min": round(min(vals), 3),
            "max": round(max(vals), 3),
            "mean": round(sum(vals) / len(vals), 3),
            "max_step": round(max(steps), 3) if steps else 0.0,
            "rising_edges": rising,
            "section_means": [round(sum(v) / len(v), 2) for _, v in sorted(sections.items())],
        }
    return out


if __name__ == "__main__":
    head, rows = load(sys.argv[1])
    json.dump({"source": head, "section_s": 10.0, "rows": profile(rows, head["song_s"])}, sys.stdout, indent=1)
