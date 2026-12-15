"""Projection check of rendered package Clips: on every frame, each Clip Data point (head, hands, feet) lands on the
Android (beauty alpha above 0.5 within 3 px) and the Depth Pass there matches the point's depth (closest pixel within
3 px, metres; the point sits inside the shell, so a few cm is its thickness).

    .venv/bin/python robot/build/review/vork_projection.py --package robot/package/v1 mocap_uppercut_jab__front ...
"""
import argparse
import json
import os
import subprocess

import numpy as np

W, H, R, DEPTH_RANGE_M = 1920, 1080, 3, 20.0
POINTS = ("head", "hand_l", "hand_r", "foot_l", "foot_r")


def decode(path, pix_fmt, dtype, channels):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", pix_fmt, "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype).reshape(-1, H, W, channels)


def check(package, clip):
    c = next(c for c in json.load(open(os.path.join(package, "manifest.json")))["clips"] if c["id"] == clip)
    data = json.load(open(os.path.join(package, c["clip_data"])))["frames"]
    alpha = decode(os.path.join(package, c["passes"]["beauty"]), "rgba", np.uint8, 4)[..., 3]
    depth = decode(os.path.join(package, c["passes"]["depth"]), "gray16le", "<u2", 1)[..., 0] / 65535.0 * DEPTH_RANGE_M
    off, dz = [], []
    for e in data:
        f = e["f"]
        for p in POINTS:
            x, y, z = e[p][0] * W, e[p][1] * H, e[p][2]
            x0, y0 = int(round(x)), int(round(y))
            ys, xs = slice(max(0, y0 - R), y0 + R + 1), slice(max(0, x0 - R), x0 + R + 1)
            on = alpha[f, ys, xs] > 127
            off.append((not on.any(), f, p))
            if on.any():
                dz.append((float(np.abs(depth[f, ys, xs][on] - z).min()), f, p))
    misses = [(f, p) for miss, f, p in off if miss]
    worst = max(dz)
    return {"clip": clip, "frames": len(data), "points": len(off), "off_android": len(misses), "first_misses": misses[:5],
            "depth_err_max_m": round(worst[0], 4), "depth_err_worst": worst[1:],
            "depth_err_p95_m": round(float(np.percentile([d for d, *_ in dz], 95)), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--package", default="robot/package/v1")
    a = ap.parse_args()
    print(json.dumps([check(a.package, c) for c in a.clips], indent=1))


if __name__ == "__main__":
    main()
