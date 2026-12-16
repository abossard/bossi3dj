"""The view weight g of the far light (far.js), fit from the package geometry.

    .venv/bin/python three/scenes/synth_borg/tools/far_lights_view.py --json OUT.json --js three/scenes/synth_borg/far_view.js

The far image (PACKAGE.md 7) is the window and lamp flux of the levels planet, coarse and local, as the mean radiance
of the ground, the same in every direction. The geometry sends its light where its faces look: a wall is seen
edge-on from above and sends half its flux down. For a view at the angle θ from the vertical, the ground looks as
bright as the visible faces make it:

    g(θ) = Σ F_i <max(0, n_i · v(θ, φ))>_φ / (cos θ Σ F_i)

F_i is the flux of an emitting polygon (area x luminance of its key, the emission rule of PACKAGE.md 6.5), n_i its
normal, v the view direction, and <>_φ the mean over the azimuth of the view about the local vertical (the direction
from the Planet centre). The polygons go into 400 bins of the cosine of their tilt; the mean over 360 azimuths is
taken for each bin. Faces do not hide each other in this sum; at a grazing view only the facades show, so the ground
cannot look brighter than its faces: g is at most 1 / ρ, with ρ the emitting face area per lit ground area (the area of
the far pixels with light, `beacons.pixel_area`). The proof compares g with rendered frames (step at the switch).

Output: the table of g at 64 angles (JSON), and far_view.js with the same table for far.js. Also the flux that g sends
to the upper half space, against the flux of the geometry: 2π ∫ g cos θ sin θ dθ / π = the share of the flux that the
faces send upward.
"""
import argparse
import json
from pathlib import Path

import numpy as np

PACKAGE = Path(__file__).resolve().parents[1] / "project/city-package/artifacts/package"
CENTRE = np.array([0.0, 0.0, -16000.0])
DT = {"f32": np.float32, "u8": np.uint8, "u32": np.uint32, "i16": np.int16, "f64": np.float64}
LEVELS = ("planet", "coarse", "local")
LUMA = np.array([0.2126, 0.7152, 0.0722])
TILT_BINS = 400
AZIMUTHS = 360
ANGLES = 64


def arrays(entry):
    buf = (PACKAGE / entry["file"]).read_bytes()
    return {a["name"]: np.frombuffer(buf, DT[a["dtype"]], count=int(np.prod(a["shape"])), offset=a["offset"]).reshape(a["shape"])
            for a in entry["arrays"]}


def radiance(manifest):
    """Luminance of each emitting key: the radiance table of the emission file (PACKAGE.md 6.5)."""
    return {k: float(np.dot(v, LUMA)) for k, v in manifest["lights"]["emission"]["radiance"].items()}


def tilt_histogram(manifest):
    lum = radiance(manifest)
    hist = {level: np.zeros(TILT_BINS) for level in LEVELS}
    hist["area"] = 0.0
    for key in sorted(manifest["batches"]):
        e = manifest["batches"][key]
        if e["level"] not in LEVELS:
            continue
        weight = np.array([lum.get(name, 0.0) for name in e["materials"]])
        r = arrays(e)
        if "sides" not in r or not weight[r["material"]].any():
            continue
        sides = r["sides"].astype(np.int64)
        start = np.concatenate(([0], np.cumsum(sides)[:-1]))
        p = r["position"].astype(np.float64)[r["corners"]] + np.array(e["origin"])
        nxt = np.arange(len(p)) + 1
        nxt[start + sides - 1] = start
        n = np.add.reduceat(np.cross(p, p[nxt]), start, axis=0) * 0.5
        area = np.linalg.norm(n, axis=1)
        flux = area * weight[r["material"]]
        keep = flux > 0
        centre = np.add.reduceat(p, start, axis=0) / sides[:, None]
        up = centre - CENTRE
        up /= np.linalg.norm(up, axis=1)[:, None]
        c = np.einsum("ij,ij->i", n[keep] / area[keep, None], up[keep])
        b = np.clip(((c + 1) / 2 * TILT_BINS).astype(int), 0, TILT_BINS - 1)
        hist[e["level"]] += np.bincount(b, flux[keep], TILT_BINS)
        hist["area"] += float(area[keep].sum())
    return hist


def lit_ground(manifest):
    """Area of the far pixels with light, on the sphere of the Planet radius (beacons.pixel_area)."""
    e = manifest["far"]["orbital"]
    a = e["arrays"][0]
    img = np.fromfile(PACKAGE / e["file"], np.float32, count=int(np.prod(a["shape"])), offset=a["offset"]).reshape(a["shape"])
    rows, cols = img.shape[:2]
    radius = manifest["frames"]["world"]["radius"] if "world" in manifest.get("frames", {}) else 16000.0
    edge = np.linspace(-np.pi / 2, np.pi / 2, rows + 1)
    row_area = 2 * np.pi * radius ** 2 / cols * (np.sin(edge[1:]) - np.sin(edge[:-1]))
    lit = (img[..., :3] > 0).any(axis=2)
    return float((lit * row_area[:, None]).sum())


def view_table(hist):
    c = (np.arange(TILT_BINS) + 0.5) / TILT_BINS * 2 - 1
    s = np.sqrt(1 - c * c)
    theta = np.linspace(0, np.radians(89), ANGLES)
    phi = (np.arange(AZIMUTHS) + 0.5) / AZIMUTHS * 2 * np.pi
    total = hist.sum()
    g = []
    for t in theta:
        dot = c[:, None] * np.cos(t) + s[:, None] * np.sin(t) * np.cos(phi)[None, :]
        seen = np.maximum(dot, 0).mean(axis=1)
        g.append(float((hist * seen).sum() / (np.cos(t) * total)))
    return theta, np.array(g)


def upward_share(theta, g, hist):
    # 2π ∫ g cos θ sin θ dθ / π against the share of flux that the faces send upward: Σ F (1 + c) / 2 / Σ F for a
    # Lambertian face of tilt cosine c.
    fine = np.linspace(0, np.radians(89), 4000)
    gi = np.interp(fine, theta, g)
    up_g = 2 * np.trapezoid(gi * np.cos(fine) * np.sin(fine), fine)
    c = (np.arange(TILT_BINS) + 0.5) / TILT_BINS * 2 - 1
    up_geometry = float((hist * (1 + c) / 2).sum() / hist.sum())
    return float(up_g), up_geometry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", required=True, type=Path)
    ap.add_argument("--js", type=Path)
    a = ap.parse_args()
    manifest = json.loads((PACKAGE / "manifest.json").read_text())
    hist = tilt_histogram(manifest)
    face_area = hist.pop("area")
    ground = lit_ground(manifest)
    top = ground / face_area
    allh = sum(hist.values())
    theta, free = view_table(allh)
    g = np.minimum(free, top)
    up_g, up_geo = upward_share(theta, g, allh)
    c = (np.arange(TILT_BINS) + 0.5) / TILT_BINS * 2 - 1
    out = {
        "package": manifest["sources"]["digest"] if isinstance(manifest.get("sources"), dict) and "digest" in manifest["sources"] else None,
        "levels": {lv: {"flux": round(float(h.sum()), 1), "share_up": round(float(h[c > 0.7].sum() / h.sum()), 4),
                        "share_wall": round(float(h[np.abs(c) <= 0.7].sum() / h.sum()), 4),
                        "share_down": round(float(h[c < -0.7].sum() / h.sum()), 4)} for lv, h in hist.items()},
        "theta_deg": [round(float(np.degrees(t)), 4) for t in theta],
        "emitting_face_area_m2": round(face_area, 1), "lit_ground_area_m2": round(ground, 1), "top": round(float(top), 6),
        "g_free": [round(float(v), 6) for v in free],
        "g": [round(float(v), 6) for v in g],
        "upward_flux_share": {"g": round(up_g, 6), "geometry": round(up_geo, 6), "difference": round(up_g - up_geo, 6)},
    }
    a.json.write_text(json.dumps(out, indent=1) + "\n")
    if a.js:
        a.js.write_text(
            "// Written by tools/far_lights_view.py from the package geometry: the view weight g of the far light at the\n"
            "// angle θ from the vertical, at 64 angles from 0 to 89 degrees (far.js). Run the tool again after a package change.\n"
            f"export const VIEW_DEGREES = {json.dumps(out['theta_deg'])};\n"
            f"export const VIEW_WEIGHT = {json.dumps(out['g'])};\n")
    print(json.dumps({k: out[k] for k in ("levels", "emitting_face_area_m2", "lit_ground_area_m2", "top", "upward_flux_share")}, indent=1))
    print("g at 0, 30, 45, 60, 75, 89 deg:", [round(float(np.interp(np.radians(d), theta, g)), 4) for d in (0, 30, 45, 60, 75, 89)])


if __name__ == "__main__":
    main()
