"""The view weight g of the far light (far.js), fit from rendered frames of the package geometry (lead, TODO.md
far-lights, 01:52: one g, a function of the view angle only, fit poses that are not poses of the proof).

    .venv/bin/python three/scenes/synth_borg/tools/far_lights_view_fit.py --out DIR [--js three/scenes/synth_borg/far_view.js]

At each fit pose the page renders four frames in linear radiance (tools/far_lights_page.mjs, `.lin.f32`): geometry
only (?far_w=0) and far only with g = 1 (?far_w=1&far_view=0), each at the control level 0 and 1. Moonlight and the
district light do not change with the level; the window, lamp and far light scale by the same emission factor. So the
difference of the two levels is the emitted light alone, and for each view angle bin

    g(θ) = Σ ΔE_geometry / Σ ΔE_far

over the pixels of all fit poses in the bin (θ from the vertical at the ground, from the Planet direction of each pixel).
A bin with fewer than MIN_PIXELS pixels takes the value of the nearest bin with enough. Output: DIR/view_fit.json (the
table, the pixels and the poses of each bin, the upward flux share of g against the geometry, as in
tools/far_lights_view.py) and, with --js, far_view.js.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import far_lights as f  # noqa: E402
import far_lights_view as v  # noqa: E402
from synth_borg import atlas  # noqa: E402

ANGLES = 64
MIN_PIXELS = 20000
FIT_LONS = (-15.0, -35.0)                      # on the amber trunk, 10 degrees (2.8 km) east and west of the proof place
FIT_HEIGHTS = (5500.0, 9000.0, 15000.0)        # over the upper street level; not the proof heights
FIT_VIEWS = ((0, -90), (90, -55))              # (yaw, pitch): straight down, and oblique for the large angles
FRAMES = (("geo0", "far_w=0", "level:0"), ("geo1", "far_w=0", "level:1"),
          ("far0", "far_w=1&far_view=0", "level:0"), ("far1", "far_w=1&far_view=0", "level:1"))


def poses():
    out = []
    for lon in FIT_LONS:
        d = atlas._trunk(np.radians(np.array([lon])))[0]
        la, lo = float(np.degrees(np.arcsin(d[1]))), float(np.degrees(np.arctan2(d[0], d[2])))
        base = float(f.surface(np.array([[np.sin(np.radians(lo)) * np.cos(np.radians(la)), np.sin(np.radians(la)),
                                           np.cos(np.radians(lo)) * np.cos(np.radians(la))]]))[0][0])
        for h in FIT_HEIGHTS:
            for yaw, pitch in FIT_VIEWS:
                out.append({"name": f"lon{int(-lon)}-h{int(h):05d}-p{-pitch}",
                            "pose": {"lon": lo, "lat": la, "height": base + h, "yaw": yaw, "pitch": pitch, "lens": f.LENS}})
    return out


def plan(out):
    pages = [{"name": tag, "live": True, "cam": 3, "query": f"far_probe=1&air=0&{q}", "controls": level,
              "shots": [{"name": f"{tag}-{p['name']}", "pose": p["pose"], "linear": True, "probe": tag == "geo1"} for p in poses()]}
             for tag, q, level in FRAMES]
    return {"out": str(out / "frames"), "pages": pages}


def linear(path):
    return np.fromfile(path, np.float32).reshape(f.H, f.W, 4)[..., :3].astype(np.float64) @ f.LUMA


def fit(frames):
    theta = np.linspace(0, 89, ANGLES)
    step = theta[1] - theta[0]
    geo, far, count = np.zeros(ANGLES), np.zeros(ANGLES), np.zeros(ANGLES, int)
    seen = [set() for _ in range(ANGLES)]
    for p in poses():
        n = p["name"]
        meta = json.loads((frames / f"geo1-{n}.json").read_text())
        eye = np.array(meta["expected"]) - np.array([0, 0, -16000.0])
        d = f.directions(frames / f"geo1-{n}.dir.f32")
        hit = d[..., 3] > 0.5
        u = d[..., :3][hit]
        ray = eye - u * f.RADIUS
        ray /= np.linalg.norm(ray, axis=1)[:, None]
        angle = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", ray, u), -1, 1)))
        k = np.clip(np.rint(angle / step).astype(int), 0, ANGLES - 1)
        dg = (linear(frames / f"geo1-{n}.lin.f32") - linear(frames / f"geo0-{n}.lin.f32"))[hit]
        df = (linear(frames / f"far1-{n}.lin.f32") - linear(frames / f"far0-{n}.lin.f32"))[hit]
        geo += np.bincount(k, dg, ANGLES)
        far += np.bincount(k, df, ANGLES)
        count += np.bincount(k, minlength=ANGLES)
        for i in np.unique(k):
            seen[i].add(n)
    ok = (count >= MIN_PIXELS) & (far > 0)
    g = np.where(ok, geo / np.where(far > 0, far, 1), np.nan)
    good = np.nonzero(ok)[0]
    filled = np.array([g[good[np.argmin(np.abs(good - i))]] for i in range(ANGLES)])
    return theta, filled, ok, count, [sorted(s) for s in seen]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--js", type=Path)
    ap.add_argument("--skip-frames", action="store_true")
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not a.skip_frames:
        (out / "plan.json").write_text(json.dumps(plan(out), indent=1))
        with open(out / "frames.txt", "w") as log:
            code = subprocess.run(["node", str(f.SCENE / "tools/far_lights_page.mjs"), str(out / "plan.json")], cwd=f.ROOT,
                                  stdout=log, stderr=subprocess.STDOUT).returncode
        if code:
            sys.exit(f"frames: exit {code}, see {out / 'frames.txt'}")
    theta, g, ok, count, seen = fit(out / "frames")
    manifest = json.loads((v.PACKAGE / "manifest.json").read_text())
    hist = v.tilt_histogram(manifest)
    hist.pop("area")
    up_g, up_geometry = v.upward_share(np.radians(theta), g, sum(hist.values()))
    src = manifest.get("sources")
    result = {"package": src.get("digest") if isinstance(src, dict) else None, "theta_deg": [round(float(t), 4) for t in theta],
              "g": [round(float(x), 6) for x in g], "fit_bins": [bool(x) for x in ok], "pixels": count.tolist(),
              "poses_by_bin": [len(s) for s in seen], "poses": poses(),
              "upward_flux_share": {"g": round(up_g, 6), "geometry": round(up_geometry, 6), "difference": round(up_g - up_geometry, 6)}}
    (out / "view_fit.json").write_text(json.dumps(result, indent=1) + "\n")
    if a.js:
        a.js.write_text(
            "// Written by tools/far_lights_view_fit.py from rendered frames of the package geometry: the view weight g of the\n"
            "// far light at the angle θ from the vertical, at 64 angles from 0 to 89 degrees (far.js). Run the tool again after\n"
            "// a package or a material change.\n"
            f"export const VIEW_DEGREES = {json.dumps(result['theta_deg'])};\n"
            f"export const VIEW_WEIGHT = {json.dumps(result['g'])};\n")
    print(json.dumps({k: result[k] for k in ("g", "fit_bins", "upward_flux_share")}))


if __name__ == "__main__":
    main()
