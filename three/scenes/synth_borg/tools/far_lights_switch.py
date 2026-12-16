"""Geometry light against far light at the same pose, in linear radiance before exposure and tone mapping: frames with
?far_w=0 (geometry only), ?far_w=1 (far only, with the view weight g) and ?far_w=1&far_view=0 (far only, g = 1: before
g). Mean linear luminance by view angle at the ground (tan of the angle from the vertical), the ratio geometry / far
before and after g, and the check that g acts: far with g / far with g = 1, median by bin, against the table of
far_view.js at the mean angle of the bin (the district light is not scaled by g, so the ratio is a little over g).

    .venv/bin/python three/scenes/synth_borg/tools/far_lights_switch.py DIR
DIR holds w0-hNNNNN.dir.f32 and {w0,w1,w1g1}-hNNNNN.lin.f32 (tools/far_lights_page.mjs).
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import far_lights as f  # noqa: E402

BINS = ((0, 0.3), (0.3, 0.6), (0.6, 1), (1, 2), (2, 50))
VIEW = Path(__file__).resolve().parents[1] / "far_view.js"


def table():
    text = VIEW.read_text()
    deg = json.loads(re.search(r"VIEW_DEGREES = (\[.*?\]);", text).group(1))
    g = json.loads(re.search(r"VIEW_WEIGHT = (\[.*?\]);", text).group(1))
    return np.array(deg), np.array(g)


def linear(path):
    return np.fromfile(path, np.float32).reshape(f.H, f.W, 4)[..., :3].astype(np.float64) @ f.LUMA


def main():
    d = Path(sys.argv[1])
    deg, g = table()
    out = []
    for p in sorted(d.glob("w0-h*.dir.f32")):
        h = p.name[3:9]
        meta = json.loads((d / f"w0-{h}.json").read_text())
        eye = np.array(meta["expected"]) - np.array([0, 0, -16000.0])
        geo, far, far1 = (linear(d / f"{t}-{h}.lin.f32") for t in ("w0", "w1", "w1g1"))
        dirs = f.directions(p)
        hit = dirs[..., 3] > 0.5
        u = dirs[..., :3][hit]
        v = eye - u * f.RADIUS
        v /= np.linalg.norm(v, axis=1)[:, None]
        cos = np.clip(np.einsum("ij,ij->i", v, u), -1, 1)
        tan = np.sqrt(np.clip(1 - cos ** 2, 0, 1)) / np.maximum(cos, 1e-3)
        a, b, c = geo[hit], far[hit], far1[hit]
        row = {"height": int(h[1:]), "hit_share": round(float(hit.mean()), 4), "bins": []}
        for lo, hi in BINS:
            m = (tan >= lo) & (tan < hi)
            if m.sum() < 1000:
                continue
            ga, fb, fc = float(a[m].mean()), float(b[m].mean()), float(c[m].mean())
            lit = m & (c > 0)
            angle = float(np.degrees(np.arctan(tan[m])).mean())
            row["bins"].append({"tan": [lo, hi], "pixels": int(m.sum()), "geometry": round(ga, 6), "far": round(fb, 6),
                                "far_before_g": round(fc, 6), "ratio": round(ga / fb, 4), "ratio_before_g": round(ga / fc, 4),
                                "g_measured": round(float(np.median(b[lit] / c[lit])), 4), "g_table": round(float(np.interp(angle, deg, g)), 4)})
        row["ratio_all"] = round(float(a.mean() / b.mean()), 4)
        row["ratio_all_before_g"] = round(float(a.mean() / c.mean()), 4)
        out.append(row)
    print(json.dumps(out, indent=1))
    if not out:
        sys.exit(1)


if __name__ == "__main__":
    main()
