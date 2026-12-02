"""Per-row statistics of a recorded Magic OSC show (docs/port/osc/*.jsonl.gz).

python3 three/scenes/planet/tools/osc_stats.py docs/port/osc/show__drowning.jsonl.gz
Prints one JSON line per address: rate after pre-roll, distinct values, range,
percentiles, mean absolute step between packets (jitter), longest gap, and
rising edges for triggers. Rows that only change in the pre-roll show as static.
"""
import gzip, json, sys
from collections import defaultdict

path = sys.argv[1]
rows = defaultdict(list)
with gzip.open(path, "rt") as f:
    head = json.loads(f.readline())
    for line in f:
        p = json.loads(line)
        if p["t"] >= 0 and p["v"]:
            rows[p["a"]].append((p["t"], float(p["v"][0])))

song = head["song_s"]
def pct(xs, q):
    s = sorted(xs)
    return s[min(len(s) - 1, int(q * len(s)))]

for addr in sorted(rows):
    pts = rows[addr]
    ts = [t for t, _ in pts]
    vs = [v for _, v in pts]
    steps = [abs(b - a) for a, b in zip(vs, vs[1:])]
    gaps = [b - a for a, b in zip(ts, ts[1:])]
    rising = sum(1 for a, b in zip(vs, vs[1:]) if a < 0.5 <= b)
    print(json.dumps({
        "a": addr, "hz": round(len(pts) / song, 1), "distinct": len(set(round(v, 4) for v in vs)),
        "min": round(min(vs), 3), "p10": round(pct(vs, .1), 3), "p50": round(pct(vs, .5), 3),
        "p90": round(pct(vs, .9), 3), "max": round(max(vs), 3),
        "mean_step": round(sum(steps) / max(1, len(steps)), 4),
        "max_gap_s": round(max(gaps), 2) if gaps else None, "rising": rising,
    }))
