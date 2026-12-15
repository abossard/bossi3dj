"""Detailed profiler for OSC recordings and Planet stills footprint.

Usage:
    .venv/bin/python three/scenes/gravity_lattice/tools/profile_recordings.py
"""
import glob
import gzip
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

try:
    import numpy as np
    from PIL import Image
except ImportError:
    _venv_py = Path(__file__).resolve().parents[4] / ".venv/bin/python"
    if _venv_py.exists() and Path(sys.executable).resolve() != _venv_py.resolve():
        os.execv(str(_venv_py), [str(_venv_py), *sys.argv])
    raise

ROOT = Path(__file__).resolve().parents[4]
RECORDINGS = [
    ROOT / "docs/port/osc/show__drowning.jsonl.gz",
    ROOT / "docs/port/osc/three_show__synthetic_sim.jsonl.gz",
]


def load_recording(path):
    with gzip.open(path, "rt") as f:
        head = json.loads(f.readline())
        rows = [json.loads(line) for line in f if line.strip()]
    return head, rows


def state_at(series, t_query):
    st = {}
    for addr, pts in series.items():
        lo, hi = 0, len(pts) - 1
        ans = 0.0
        while lo <= hi:
            mid = (lo + hi) // 2
            if pts[mid][0] <= t_query:
                ans = pts[mid][1]
                lo = mid + 1
            else:
                hi = mid - 1
        st[addr] = ans
    return st


def profile_recording(path):
    head, rows = load_recording(path)
    series = defaultdict(list)
    all_ts = []
    for r in rows:
        t = float(r.get("t", -1))
        if t >= 0 and r.get("v"):
            series[r["a"]].append((t, float(r["v"][0])))
            all_ts.append(t)
    all_ts.sort()
    song_s = float(head.get("song_s") or max(all_ts))
    global_gaps = np.diff(all_ts) if len(all_ts) > 1 else np.array([0.0])
    print(f"=== {path.relative_to(ROOT)} ===")
    print(f"song={head.get('song')} song_s={song_s:.3f} msgs={len(all_ts)} max_global_gap={global_gaps.max():.3f}s")

    for addr in sorted(series):
        pts = series[addr]
        ts = np.array([p[0] for p in pts], dtype=np.float64)
        vs = np.array([p[1] for p in pts], dtype=np.float64)
        dts = np.diff(ts)
        dvs = np.abs(np.diff(vs))
        valid = dts > 1e-6
        slews = dvs[valid] / dts[valid] if valid.any() else np.array([0.0])
        q = np.quantile(vs, [0.0, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0])
        edges = [i + 1 for i in range(len(vs) - 1) if vs[i] < 0.5 <= vs[i + 1]]
        if len(vs) > 0 and vs[0] >= 0.5 and addr in ("/vj/drop", "/vj/shock", "/vj/hit"):
            edges = [0] + edges
        max_gap = float(dts.max()) if len(dts) else 0.0
        gaps_gt_05 = int((dts > 0.5).sum()) if len(dts) else 0
        bursts = sum(1 for a, b in zip(edges, edges[1:]) if ts[b] - ts[a] < 0.5)
        min_edt = min((ts[b] - ts[a] for a, b in zip(edges, edges[1:])), default=0.0)
        print(
            f"  {addr:<16} n={len(pts):5d} ({len(pts)/song_s:5.1f}Hz) "
            f"q=[{q[0]:.3f},{q[1]:.3f},{q[3]:.3f},{q[5]:.3f},{q[6]:.3f}] "
            f"slew_p95={np.quantile(slews, 0.95):6.2f} slew_max={slews.max():7.2f} "
            f"max_gap={max_gap:5.2f}s (>0.5s:{gaps_gt_05:3d}) edges={len(edges):3d} bursts={bursts:2d} min_edt={min_edt:.3f}s"
        )

    if "/vj/drop" in series:
        drop_pts = series["/vj/drop"]
        drop_edges = [
            (drop_pts[i + 1][0], drop_pts[i + 1][1])
            for i in range(len(drop_pts) - 1)
            if drop_pts[i][1] < 0.5 <= drop_pts[i + 1][1]
        ]
        # Also check /vj/drop_env rising jumps (in case drop trigger wasn't logged on all 10)
        de_pts = series.get("/vj/drop_env", [])
        de_jumps = [
            (de_pts[i + 1][0], de_pts[i + 1][1])
            for i in range(len(de_pts) - 1)
            if de_pts[i][1] < 0.5 and de_pts[i + 1][1] >= 0.8
        ]
        print(f"\n  /vj/drop rising edges ({len(drop_edges)}):", [(round(t, 4), v) for t, v in drop_edges])
        print(f"  /vj/drop_env jumps ({len(de_jumps)}):", [(round(t, 4), round(v, 3)) for t, v in de_jumps])

        # Find exact silence/idle, peak breakdown, peak build, and drop moments
        grid = np.arange(0.5, song_s - 0.5, 0.5)
        keys = ["/vj/level", "/vj/bass", "/vj/build", "/vj/breakdown", "/vj/drop_env",
                "/vj/shear", "/vj/collapse", "/vj/datum", "/vj/glow", "/vj/key", "/vj/strobe", "/vj/cam_speed"]
        best_idle = None
        best_build = None
        best_breakdown = None
        for t in grid:
            st = state_at(series, t)
            # Idle: low build, low breakdown, low drop_env, low collapse, calm level
            idle_score = (
                st.get("/vj/build", 0) * 3.0
                + st.get("/vj/breakdown", 0) * 3.0
                + st.get("/vj/drop_env", 0) * 4.0
                + st.get("/vj/collapse", 0) * 4.0
                + st.get("/vj/shear", 0) * 1.5
                + st.get("/vj/strobe", 0) * 5.0
            )
            if best_idle is None or idle_score < best_idle[0]:
                best_idle = (idle_score, t, st)
            # Build: high build and high shear, zero drop_env
            build_score = st.get("/vj/build", 0) * 2.0 + st.get("/vj/shear", 0) - st.get("/vj/drop_env", 0) * 5.0
            if best_build is None or build_score > best_build[0]:
                best_build = (build_score, t, st)
            # Breakdown: high breakdown, low build, low drop_env
            bd_score = st.get("/vj/breakdown", 0) * 2.5 - st.get("/vj/build", 0) * 2.0 - st.get("/vj/drop_env", 0) * 3.0
            if best_breakdown is None or bd_score > best_breakdown[0]:
                best_breakdown = (bd_score, t, st)

        print("\n  Candidate timestamps:")
        for label, (_, t, st) in [("idle", best_idle), ("build", best_build), ("breakdown", best_breakdown)]:
            s = " ".join(f"{k[4:]}={st.get(k, 0):.3f}" for k in keys)
            print(f"    {label:<10} t={t:6.2f}s | {s}")

        print("\n  Detailed scan 0..50s (every 1.0s):")
        for t in np.arange(0.0, 50.0, 1.0):
            st = state_at(series, t)
            s = " ".join(f"{k[4:7]}={st.get(k, 0):.2f}" for k in keys)
            print(f"    t={t:5.1f}s | {s}")

        print("\n  Around each /vj/drop edge:")
        for idx, (dt0, _) in enumerate(drop_edges):
            print(f"    Drop #{idx+1} at t={dt0:.4f}s:")
            for off in [-3.0, -1.0, -0.2, 0.0, 0.2, 1.0, 2.0, 4.0]:
                t = max(0.0, dt0 + off)
                st = state_at(series, t)
                s = " ".join(f"{k[4:7]}={st.get(k, 0):.2f}" for k in keys)
                print(f"      t={t:7.3f}s ({off:+4.1f}s) | {s}")

    else:
        # Real song (drowning): find quiet/silence gaps, loudest drop, build
        lvl_pts = series.get("/vj/level", [])
        shk_pts = series.get("/vj/shock", [])
        shk_edges = [(shk_pts[i+1][0], shk_pts[i+1][1]) for i in range(len(shk_pts)-1) if shk_pts[i][1] < 0.5 <= shk_pts[i+1][1]]
        heavy_shk = [(round(t, 3), round(v, 2)) for t, v in shk_edges if v >= 1.2]
        print(f"  Heavy shocks (>=1.2) ({len(heavy_shk)}): {heavy_shk[:15]}")


def profile_planet_shots():
    print("\n=== Planet Stills Footprint ===")
    shots = sorted(glob.glob(str(ROOT / "three/scenes/planet/concepts/*/shots/*.png")))
    for p in shots:
        im = Image.open(p).convert("RGB")
        arr = np.asarray(im, dtype=np.float32) / 255.0
        y = arr @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        lin = np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)
        r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
        l_ = np.cbrt(np.maximum(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.0))
        m_ = np.cbrt(np.maximum(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0))
        s_ = np.cbrt(np.maximum(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b, 0.0))
        a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
        b_ = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
        C = np.sqrt(a * a + b_ * b_)
        h = (np.degrees(np.arctan2(b_, a)) + 360.0) % 360.0
        chrom = (y >= 0.05) & (C > 0.04)
        h_med = float(np.median(h[chrom])) if chrom.any() else 0.0
        h_q = np.quantile(h[chrom], [0.1, 0.9]) if chrom.any() else [0.0, 0.0]
        print(
            f"  {Path(p).relative_to(ROOT / 'three/scenes/planet/concepts')!s:<30} "
            f"p50={np.percentile(y,50):.3f} p95={np.percentile(y,95):.3f} p99={np.percentile(y,99):.3f} "
            f"clip={float((y>=0.99).mean())*100:5.2f}% C95={np.percentile(C,95):.3f} "
            f"hue=[{h_q[0]:5.1f}..{h_med:5.1f}..{h_q[1]:5.1f}]deg"
        )


if __name__ == "__main__":
    for rec in RECORDINGS:
        profile_recording(rec)
        print()
    profile_planet_shots()
