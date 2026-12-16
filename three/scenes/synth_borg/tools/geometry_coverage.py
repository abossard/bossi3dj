"""Item geometry-coverage: every part of the city form is in the picture, with no hole. One command, the four stored poses.

    .venv/bin/python three/scenes/synth_borg/tools/geometry_coverage.py --out DIR

One GPU job: the command takes tools/gpu_lock.py once (owner borg-coverage) for all its page passes. The scene is copied to
.work/geometry-coverage/synth_borg/ and built there, so other panes that change dist/ do not touch a run. Each line
of the entry `geometry-coverage` in project/TODO.md has its numbers in DIR/geometry_coverage.json and in the printout:

  1 counts   for each pose and level (ground, planet, local, coarse, fine): the triangles that the renderer draws with
             one level on and frustum culling off, the triangles of the meshes that the page shows, and the triangles of
             the package batches that the streaming rule selects (geometry_coverage_select.mjs: stream.js and the
             horizon rule, on the package files). The three counts and the selected batch keys are equal.
  2 families each family of manifest report.families: pixels that change when the family is hidden (lit frame at
             the scene's own exposure), and pixels that only the family covers (flat white, other batches black).
  3 holes    ?flat=1 frames and flat coverage frames: pixels below the horizon (the ray hits the Planet sphere) with no
             geometry; for each black area of project/first-look-round1.md: unlit or missing, with its triangle count.
  4 rows     each row of project/FEATURES.md that names this item: triangles drawn, changed pixels, a frame crop.

Frames and the page state are in DIR/<pass>/<pose>/. Black is a luminance under 12 (docs/synth-borg.md).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
SCENE = ROOT / "three/scenes/synth_borg"
PACKAGE = SCENE / "project/city-package/artifacts/package"
FEATURES = SCENE / "project/FEATURES.md"
WORK = SCENE / ".work/geometry-coverage"
NOT_RUNTIME = {"dist", "node_modules", "out", "runs", "concepts", "briefs", "review", "tests", "tools", "project"}  # three/kit/build.mjs
LEVELS = ["ground", "planet", "local", "coarse", "fine"]
FAMILIES = ["ground", "globe", "terraces", "upper", "motorway", "landings", "rim", "static", "coarse", "fine"]
CENTRE, RADIUS = np.array([0.0, 0.0, -16000.0]), 16000.0
W, H = 1920, 1080
BLACK = 12            # luminance of a black pixel (docs/synth-borg.md)
MIN_PIXELS = 100      # a family or row shows when this many pixels change (start value, TODO.md "Assumptions")
MIN_DELTA = 8         # the change of one pixel, 0..255 (start value)
ERODE = 2             # px: the limb and the horizon are not judged within this distance (the ray test is exact, edges are not)
DARK_SHARE = 1e-4     # a flat frame may hold this share of dark pixels below the horizon (lamp polygons are black at a distance); start value
STORED = ["street", "roof", "high", "orbit"]

# Rows of project/FEATURES.md that name this item -> the package batches that carry them (key prefixes).
# A row that is not a batch of its own (roof compounds, supports) names the batches that carry it.
ROWS = {
    "Ground shell of the whole Planet, poles included": ["ground/"],
    "Planet blocks on the six faces, from one settlement history": ["planet/Globe."],
    "Terraces and the upper city on older walls": ["planet/Terraces.", "planet/Upper."],
    "Arterial motorway beds with their lamps": ["planet/Motorway."],
    "Landing avenues between the local wards and the outer terraces": ["planet/Landings."],
    "Rim: the seam between the local city and the sphere": ["local/Rim"],
    "Fine patches near the camera: parcels, arcades and canyon banks": ["fine/"],
    "Coarse patches: five-quad proxies of the parcels": ["coarse/"],
    "Local districts around Night Exchange on the bent street plan": ["local/District.", "local/Street"],
    "Covered streets: avenues, platforms, tunnels with ribs and pillars, the old quarter":
        ["local/Access", "local/Platforms", "local/Vaults", "local/Freight loop", "local/Arcade"],
    "Upper city surface: wards, crossings, forums, banks and civic halls on older roofs": ["local/Upper city", "local/Roof streets"],
    "Roof compounds and occupied street edges on the roofs": ["local/Upper city", "local/Rim", "local/District."],
    "High city: inhabited towers several kilometres high, with crossings": ["local/High city"],
    "Night Exchange: drum, decks, canopy, platform and liftways": ["local/Exchange"],
    "Promenade: the walk from the platform to the lifts and the market": ["local/Promenade"],
    "Supports: braces, piers and mounts, so that every fixed part reaches the ground": ["local/"],
}

# The black areas that project/first-look-round1.md names, in pixels of a 1920 x 1080 frame (x0, y0, x1, y1).
# An area that the text gives by position only (no pixels) is a ninth of the frame, named in `note`.
AREAS = {
    "orbit": [
        ("limb, right spike", (1500, 560, 1520, 600), "x 1500-1520, y 560-600"),
        ("limb, left spikes", (400, 290, 450, 600), "x 400-450, y 290-600"),
        ("cut-outs on the lit lower area", (600, 700, 1250, 1050), "x 600-1250, y 700-1050"),
    ],
    "high": [
        ("gap at the centre", (880, 380, 1010, 600), "x 880-1010, y 380-600"),
        ("form that ends in the air", (1480, 480, 1920, 620), "x 1480-1920, y 480-620"),
        ("mirrored forms", (540, 400, 720, 650), "x 540-720, y 400-650"),
    ],
    "roof": [
        ("black polygons, left", (0, 220, 880, 900), "x 0-880, y 220-900"),
        ("black polygons, right", (1250, 0, 1920, 1080), "x 1250-1920 (no y named: the full height)"),
    ],
    "street": [
        ("upper left", (0, 0, 640, 360), "named by position only: the upper left ninth"),
        ("upper right", (1280, 0, 1920, 360), "named by position only: the upper right ninth"),
        ("under the decks", (640, 360, 1280, 720), "named by position only: the centre ninth"),
    ],
}


def read_json(path):
    with open(path) as f:
        return json.load(f)


def write_json(path, data, indent=None):
    with open(path, "w") as f:
        json.dump(data, f, indent=indent)


def run(cmd, log, cwd=ROOT):
    with open(log, "w") as f:
        return subprocess.call(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT)


def family(key):
    level, name = key.split("/", 1)
    if level in ("ground", "coarse", "fine"):
        return level
    if level == "local":
        return "rim" if name == "Rim" else "static"
    return {"Globe": "globe", "Terraces": "terraces", "Upper": "upper", "Motorway": "motorway", "Landings": "landings"}[name.split(".")[0]]


# ---------------------------------------------------------------- package (numpy, no scene code)

class Package:
    DTYPES = {"f32": np.float32, "f64": np.float64, "i16": np.int16, "i8": np.int8, "u8": np.uint8, "u32": np.uint32, "i32": np.int32}

    def __init__(self, folder):
        self.folder = Path(folder)
        self.manifest = read_json(self.folder / "manifest.json")
        self.batches = self.manifest["batches"]
        self._triangles = {}

    def arrays(self, key, names):
        entry = self.batches[key]
        out = {}
        with open(self.folder / entry["file"], "rb") as f:
            for a in entry["arrays"]:
                if a["name"] in names:
                    dt = self.DTYPES[a["dtype"]]
                    f.seek(a["offset"])
                    out[a["name"]] = np.frombuffer(f.read(a["bytes"]), dtype=dt)
        return entry, out

    def triangles(self, key):
        """Triangles of one batch: the sum over polygons of (sides - 2), from the `sides` array of the file."""
        if key not in self._triangles:
            entry, a = self.arrays(key, {"sides"})
            sides = a["sides"].astype(np.int64)
            n = int((sides - 2).sum())
            assert len(sides) == entry["counts"]["polygons"] and n == entry["counts"]["corners"] - 2 * entry["counts"]["polygons"], key
            self._triangles[key] = n
        return self._triangles[key]


# ---------------------------------------------------------------- camera and projection

def rotation(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def rays(snap):
    """Unit view rays of the pixel centres, world frame, shape (H, W, 3)."""
    r = rotation(snap["quaternion"])
    ty = np.tan(np.radians(snap["fov"]) / 2)
    tx = ty * snap["aspect"]
    nx = ((np.arange(W) + 0.5) / W * 2 - 1) * tx
    ny = (1 - (np.arange(H) + 0.5) / H * 2) * ty
    cam = np.stack(np.broadcast_arrays(nx[None, :], ny[:, None], -np.ones((1, 1))), axis=-1)
    d = cam @ r.T
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def below_horizon(snap):
    """Pixels whose ray hits the Planet sphere (radius 16000) before the far plane, minus ERODE px at its edge."""
    d = rays(snap)
    p0 = np.array(snap["eye"]) - CENTRE
    b = d @ p0
    c = p0 @ p0 - RADIUS ** 2
    disc = b * b - c
    t = -b - np.sqrt(np.maximum(disc, 0))
    hit = (disc >= 0) & (t > 0) & (t < snap["far"])
    for _ in range(ERODE):
        e = hit.copy()
        e[1:] &= hit[:-1]; e[:-1] &= hit[1:]; e[:, 1:] &= hit[:, :-1]; e[:, :-1] &= hit[:, 1:]
        hit = e
    return hit


def seen_vertices(snap, eye, origin, position):
    """Vertices (V x 3 f32 relative to origin) that the camera sees: in front of the near plane, inside the frame, inside the
    far plane, and above the horizon (the segment from the eye to the vertex does not enter the Planet sphere)."""
    _, _, depth, px, py = project(snap, eye, origin, position)
    inside = (depth > snap["near"]) & (depth < snap["far"]) & (px >= 0) & (px <= W) & (py >= 0) & (py <= H)
    d = np.asarray(origin, dtype=np.float64) + position.reshape(-1, 3).astype(np.float64) - eye
    e = eye - CENTRE
    a, b, c = (d * d).sum(1), d @ e, e @ e - RADIUS ** 2
    disc = b * b - a * c
    with np.errstate(invalid="ignore", divide="ignore"):
        t = (-b - np.sqrt(np.maximum(disc, 0))) / a
    blocked = (disc > 0) & (t > 0) & (t < 1 - 1e-6)
    return inside & ~blocked


def rule_oracle(package, snap, shown):
    """The streaming rule, judged from the package alone: each coarse and planet batch with a seen vertex must be drawn
    (a coarse patch also counts as drawn when its fine form is). Returns, for both levels, the batches with a seen
    vertex, the batches drawn, and the keys that are seen but not drawn."""
    eye = np.array(snap["eye"])
    drawn = {lv: set(shown[lv]) for lv in LEVELS}
    fine_patches = {k.split("/", 1)[1] for k in shown["fine"]}
    out = {}
    for lv in ("planet", "coarse"):
        keys = sorted(k for k in package.batches if package.batches[k]["level"] == lv)
        needed, missing = [], []
        for key in keys:
            entry, a = package.arrays(key, {"position"})
            n = int(seen_vertices(snap, eye, entry["origin"], a["position"]).sum())
            if n == 0:
                continue
            needed.append(key)
            if key not in drawn[lv] and not (lv == "coarse" and key.split("/", 1)[1] in fine_patches):
                missing.append({"key": key, "seen_vertices": n})
        out[lv] = {"seen_batches": len(needed), "drawn": len(drawn[lv]), "missing": len(missing), "missing_keys": missing[:12]}
    return out


def pixels(snap, cx, cy, depth):
    """Pixel position of camera-space points (x right, y up, depth in front of the camera)."""
    ty = np.tan(np.radians(snap["fov"]) / 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (cx / depth / (ty * snap["aspect"]) * 0.5 + 0.5) * W, (0.5 - cy / depth / ty * 0.5) * H


def project(snap, eye, origin, position):
    """Camera-space x, y, depth and pixel positions of vertices (V x 3 f32 relative to origin): (cx, cy, depth, px, py)."""
    r = rotation(snap["quaternion"])
    p = (np.asarray(origin, dtype=np.float64) + position.reshape(-1, 3).astype(np.float64) - eye) @ r
    px, py = pixels(snap, p[:, 0], p[:, 1], -p[:, 2])
    return p[:, 0], p[:, 1], -p[:, 2], px, py


def fan(sides):
    """Triangle corners (first, k, k + 1 of each polygon) as indices into the corner array."""
    sides = sides.astype(np.int64)
    start = np.cumsum(sides) - sides
    count = sides - 2
    poly = np.repeat(np.arange(len(sides)), count)
    k = np.arange(int(count.sum())) - np.repeat(np.cumsum(count) - count, count) + 1
    first = start[poly]
    return np.stack([first, first + k, first + k + 1], axis=1)


def triangles_in_boxes(package, snap, keys, boxes):
    """For each pixel box (x0, y0, x1, y1): triangles of the batches `keys` whose projection meets the box, split into
    front-facing, back-facing and degenerate (area 0). A triangle that crosses the near plane is clipped to it first
    and counted by the bounding box of what is left (`near_crossing`)."""
    eye = np.array(snap["eye"])
    out = [{"front": 0, "back": 0, "degenerate": 0, "near_crossing": 0} for _ in boxes]
    for key in keys:
        entry, a = package.arrays(key, {"position", "corners", "sides"})
        tri = a["corners"][fan(a["sides"])]
        cxv, cyv, depth, px, py = project(snap, eye, entry["origin"], a["position"])
        d = depth[tri]; x = px[tri]; y = py[tri]; cx = cxv[tri]; cy = cyv[tri]
        ahead = (d > snap["near"]).all(axis=1)
        behind = (d <= snap["near"]).all(axis=1)
        cross = ~ahead & ~behind
        area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (y[:, 1] - y[:, 0]) * (x[:, 2] - x[:, 0])   # pixel space, y down
        for i, (x0, y0, x1, y1) in enumerate(boxes):
            sel = ahead.copy()
            sel &= (x.max(1) >= x0) & (x.min(1) <= x1) & (y.max(1) >= y0) & (y.min(1) <= y1)
            idx = np.flatnonzero(sel)
            if len(idx):
                s = np.sign(area[idx])
                keep = np.ones(len(idx), bool)
                for e in range(3):
                    ax, ay = x[idx, e], y[idx, e]
                    bx, by = x[idx, (e + 1) % 3], y[idx, (e + 1) % 3]
                    corner = np.stack([(bx - ax) * (qy - ay) - (by - ay) * (qx - ax)
                                       for qx, qy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))], axis=1)
                    keep &= ~((s[:, None] * corner).max(axis=1) < 0) | (s == 0)
                idx = idx[keep]
                s = np.sign(area[idx])
                out[i]["front"] += int((s < 0).sum()); out[i]["back"] += int((s > 0).sum()); out[i]["degenerate"] += int((s == 0).sum())
            ci = np.flatnonzero(cross)
            if len(ci):
                # The part of the triangle in front of the near plane: its corners in front, and where its edges meet the plane.
                lo = np.full((len(ci), 2), np.inf); hi = np.full((len(ci), 2), -np.inf)
                dd, xx, yy, qx, qy = d[ci], x[ci], y[ci], cx[ci], cy[ci]
                for e in range(3):
                    f = (e + 1) % 3
                    inside = dd[:, e] > snap["near"]
                    lo[inside] = np.minimum(lo[inside], np.stack([xx[inside, e], yy[inside, e]], 1))
                    hi[inside] = np.maximum(hi[inside], np.stack([xx[inside, e], yy[inside, e]], 1))
                    edge = (dd[:, e] > snap["near"]) != (dd[:, f] > snap["near"])
                    with np.errstate(divide="ignore", invalid="ignore"):
                        t = (snap["near"] - dd[:, e]) / (dd[:, f] - dd[:, e])
                    ex, ey = pixels(snap, qx[:, e] + t * (qx[:, f] - qx[:, e]), qy[:, e] + t * (qy[:, f] - qy[:, e]), snap["near"])
                    lo[edge] = np.minimum(lo[edge], np.stack([ex[edge], ey[edge]], 1)); hi[edge] = np.maximum(hi[edge], np.stack([ex[edge], ey[edge]], 1))
                meets = (hi[:, 0] >= x0) & (lo[:, 0] <= x1) & (hi[:, 1] >= y0) & (lo[:, 1] <= y1) & np.isfinite(lo[:, 0])
                out[i]["near_crossing"] += int(meets.sum())
    return out


# ---------------------------------------------------------------- frames

def rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def lum(a):
    return a.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def components(mask, step=8):
    """Connected black areas on a frame reduced by `step`: (pixels, bbox) of each, largest first. 4-neighbour."""
    small = mask[: H // step * step, : W // step * step].reshape(H // step, step, W // step, step).mean(axis=(1, 3)) >= 0.5
    label = -np.ones(small.shape, int)
    found = []
    for y, x in zip(*np.nonzero(small)):
        if label[y, x] >= 0:
            continue
        stack = [(y, x)]; label[y, x] = len(found); cells = []
        while stack:
            cy, cx = stack.pop(); cells.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < small.shape[0] and 0 <= nx < small.shape[1] and small[ny, nx] and label[ny, nx] < 0:
                    label[ny, nx] = len(found); stack.append((ny, nx))
        ys, xs = zip(*cells)
        found.append({"pixels": len(cells) * step * step, "bbox": [int(min(xs)) * step, int(min(ys)) * step, (int(max(xs)) + 1) * step, (int(max(ys)) + 1) * step]})
    return sorted(found, key=lambda c: -c["pixels"])


def verdict_area(black, cover_both, cover_front, horizon, box):
    """Share of the black pixels of a box that are unlit (a front face covers them), culled (only a back face), missing
    (no triangle, below the horizon: a hole) or sky (no triangle, above the horizon). The area is `not black` when under
    5 % of its pixels are black; else the verdict is the largest of unlit, culled and missing."""
    x0, y0, x1, y1 = box
    b = black[y0:y1, x0:x1]
    n = int(b.sum())
    share = n / b.size
    if share < 0.05:
        return {"black_share": round(share, 4), "verdict": "not black", "unlit": 0.0, "culled": 0.0, "missing": 0.0, "sky": 0.0}
    both, front, hz = cover_both[y0:y1, x0:x1], cover_front[y0:y1, x0:x1], horizon[y0:y1, x0:x1]
    unlit = float((b & front).sum()) / n
    culled = float((b & both & ~front).sum()) / n
    missing = float((b & ~both & hz).sum()) / n
    sky = float((b & ~both & ~hz).sum()) / n
    verdict = max((("unlit", unlit), ("culled", culled), ("missing", missing)), key=lambda kv: kv[1])[0]
    return {"black_share": round(share, 4), "verdict": verdict, "unlit": round(unlit, 4), "culled": round(culled, 4), "missing": round(missing, 4), "sky": round(sky, 4)}


# ---------------------------------------------------------------- plan

def feature_rows():
    rows = []
    for line in FEATURES.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and cells[-1].strip("`") == "geometry-coverage":
            rows.append(cells[0])
    return rows


def keyset(package, prefixes):
    return sorted(k for k in package.batches if package.batches[k]["level"] in LEVELS and any(k.startswith(p) for p in prefixes))


def sets_of(package, rows):
    """Named key sets: the 10 families and the rows of FEATURES.md, equal sets under one name."""
    named = {f"family:{f}": sorted(k for k in package.batches if package.batches[k]["level"] in LEVELS and family(k) == f) for f in FAMILIES}
    for r in rows:
        named[f"row:{r}"] = keyset(package, ROWS[r])
    unique = {}
    for name, keys in named.items():
        unique.setdefault(hashlib.sha1("\n".join(keys).encode()).hexdigest()[:10], keys)
    return named, unique


def plan_look(unique):
    steps = [{"name": "lit", "spec": {}, "shot": True},
             {"name": "lit_nocull", "spec": {"cull": False}, "shot": True},
             {"name": "cover_front", "spec": {"exposure": 1, "paint": {"white": "all"}}, "shot": True},
             {"name": "cover_both", "spec": {"exposure": 1, "side": "double", "paint": {"white": "all"}}, "shot": True},
             {"name": "drawn_none", "spec": {"levels": [], "cull": False}}]
    steps += [{"name": f"drawn_{level}", "spec": {"levels": [level], "cull": False}} for level in LEVELS]
    for h, keys in unique.items():
        steps.append({"name": f"only_{h}", "spec": {"exposure": 1, "paint": {"white": keys, "rest": "black"}}, "shot": True})
        steps.append({"name": f"off_{h}", "spec": {"hide": keys}, "shot": True})
    steps.append({"name": "lit_again", "spec": {}, "shot": True})
    return {"steps": steps}


# The look of project/first-look-round1.md: the moon only (?far=0), the default exposure 1. Its black areas are judged on this.
PLAN_FIRST = {"steps": [{"name": "lit1", "spec": {"exposure": 1}, "shot": True}]}
PLAN_FLAT = {"steps": [{"name": "flat1", "spec": {"exposure": 1}, "shot": True},
                       {"name": "cover_both", "spec": {"exposure": 1, "side": "double", "paint": {"white": "all"}}, "shot": True}]}


def prepare_scene(coarse_slots=None):
    """A private copy of the scene, built for the page: other panes change dist/ and their files while this runs.
    `coarse_slots` replaces COARSE_SLOTS of the copy (the memory of the slots before and after the change of scene.js)."""
    target = WORK / "synth_borg"
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    files = {}
    for entry in sorted(SCENE.iterdir()):
        if entry.name.startswith(".") or entry.name in NOT_RUNTIME:
            continue
        if entry.is_dir():
            shutil.copytree(entry, target / entry.name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(entry, target / entry.name)
            files[entry.name] = hashlib.sha256(entry.read_bytes()).hexdigest()
    if coarse_slots:
        text = (target / "scene.js").read_text()
        patched = re.sub(r"const COARSE_SLOTS = \d+;", f"const COARSE_SLOTS = {coarse_slots};", text, count=1)
        assert patched != text or f"COARSE_SLOTS = {coarse_slots};" in text
        (target / "scene.js").write_text(patched)
        files["scene.js"] += f" (COARSE_SLOTS {coarse_slots} in the copy)"
    code = run(["node", "three/kit/build.mjs", str(target.relative_to(ROOT))], WORK / "build.txt")
    if code:
        raise SystemExit(f"build failed, see {WORK}/build.txt")
    return target.relative_to(ROOT) / "dist", files, target


def digest(keys):
    return hashlib.sha1("\n".join(keys).encode()).hexdigest()[:10]


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


EXCHANGE = np.array([0.0, 0.0, 1.0])     # the direction of Night Exchange from the Planet centre (PACKAGE.md 1)
AIM_FROM_EXCHANGE = {"family:fine": 6500.0}   # m of arc: a fine patch beyond the local districts, not under them


def pose_of(eye, target):
    """The stored form of a pose (frame.js poseFrame, inverted): lon, lat, height, yaw, pitch of an eye that looks at `target`."""
    u = unit(eye - CENTRE)
    lon, lat = np.degrees(np.arctan2(u[0], u[2])), np.degrees(np.arcsin(u[1]))
    east = np.array([np.cos(np.radians(lon)), 0.0, -np.sin(np.radians(lon))])
    north = np.cross(u, east)
    d = unit(target - eye)
    ground = d - (d @ u) * u
    ground = unit(ground) if np.linalg.norm(ground) > 1e-9 else north
    return {"lon": round(float(lon), 6), "lat": round(float(lat), 6), "height": round(float(np.linalg.norm(eye - CENTRE) - RADIUS), 3),
            "yaw": round(float(np.degrees(np.arctan2(ground @ east, ground @ north)) % 360), 4),
            "pitch": round(float(np.degrees(np.arcsin(d @ u))), 4), "lens": 24}


def aimed_poses(package, absent, named):
    """Two poses for each set that no stored pose shows, both looking at the batch of the set that is nearest to Night
    Exchange (a fine patch: beyond AIM_FROM_EXCHANGE): `side`, from the side of the Exchange, a quarter of the batch size
    above it; `down`, straight down from 250 m (nothing stands between the eye and the top of the batch)."""
    poses, seen = [], {}
    for name in absent:
        keys = named[name]
        h = digest(keys)
        if h in seen:
            for pose in seen[h]:
                pose["for"].append(name)
            continue
        floor = AIM_FROM_EXCHANGE.get(name, 0.0)
        arc = {k: float(np.arccos(np.clip(unit(np.asarray(package.batches[k]["origin"]) - CENTRE) @ EXCHANGE, -1, 1))) * RADIUS for k in keys}
        key = min((k for k in keys if arc[k] >= floor), key=lambda k: arc[k])
        entry, a = package.arrays(key, {"position"})
        v = np.asarray(entry["origin"]) + a["position"].reshape(-1, 3).astype(np.float64)
        target = v[np.argmax(unit(v - CENTRE) @ EXCHANGE)] if name == "family:rim" else v.mean(axis=0)
        extent = min(float(np.linalg.norm(v - target, axis=1).max()), 4000.0)
        up = unit(target - CENTRE)
        side = EXCHANGE - (EXCHANGE @ up) * up
        side = unit(side) if np.linalg.norm(side) > 1e-6 else unit(np.cross(up, [1.0, 0.0, 0.0]))
        eyes = {"side": target + up * (0.25 * extent + 80.0) + side * min(0.8 * extent + 200.0, 3000.0), "down": target + up * 250.0}
        seen[h] = [{"name": f"aim-{h}-{way}", "batch": key, "for": [name], "pose": pose_of(eye, target)} for way, eye in eyes.items()]
        poses += seen[h]
    return poses


def passes(out, dist, unique, poses_args):
    """The three page passes (look, flat, first) for the poses of `poses_args` (the stored ones, or --aimed FILE)."""
    for name, plan in (("look", plan_look(unique)), ("flat", PLAN_FLAT), ("first", PLAN_FIRST)):
        write_json(out / f"plan-{name}.json", plan)
        query = {"flat": ["--query", "flat=1&air=0"], "first": ["--query", "far=0&air=0"]}.get(name, [])
        log = out / f"{name}{'-aimed' if '--aimed' in poses_args else ''}.txt"
        code = run(["node", str(SCENE / "tools/geometry_coverage_page.mjs"), "--out", str(out / name), "--plan", str(out / f"plan-{name}.json"),
                    "--dist", str(dist)] + poses_args + query, log)
        if code:
            raise SystemExit(f"page pass {name} exit {code}, see {log}")


def select(poses_args, copy):
    sel = subprocess.run(["node", str(SCENE / "tools/geometry_coverage_select.mjs"), "--scene", str(copy), "--package", str(PACKAGE)] + poses_args,
                         cwd=ROOT, capture_output=True, text=True)
    if sel.returncode:
        raise SystemExit(sel.stderr)
    return json.loads(sel.stdout)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--redo-analysis", action="store_true", help="keep the frames in --out, run the numbers again")
    ap.add_argument("--extra-poses", help="FILE: [{ name, pose: { lon, lat, height, yaw, pitch, lens } }] to check besides the stored and the aimed poses")
    ap.add_argument("--coarse-slots", type=int, help="COARSE_SLOTS in the private copy of the scene (a memory measure, not a proof run)")
    a = ap.parse_args()
    if not a.redo_analysis and not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):   # one GPU job: the page passes run under one lock
        sys.exit(subprocess.call(["python3", str(ROOT / "tools/gpu_lock.py"), "run", "--owner", "borg-coverage", "--", sys.executable] + sys.argv))
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    package = Package(PACKAGE)
    rows = feature_rows()
    missing = [r for r in rows if r not in ROWS]
    stale = [r for r in ROWS if r not in rows]
    named, unique = sets_of(package, rows)
    started = time.time()
    status = {"load_1m": os.getloadavg()[0]}
    redo = a.redo_analysis
    if not redo:
        dist, scene_files, copy = prepare_scene(a.coarse_slots)
        write_json(out / "scene_files.json", scene_files, indent=1)
        write_json(out / "selected.json", select([], copy))
        passes(out, dist, unique, [])
    selected = read_json(out / "selected.json")
    numbers = {p: pose_numbers(out, package, selected[p], p, named, unique) for p in selected}
    # A set that no stored pose shows gets a pose of its own that looks at it.
    absent = [n for n in named if not any(v["sets"][n]["shows"] for v in numbers.values())]
    if redo:
        aimed = read_json(out / "aimed.json") if (out / "aimed.json").exists() else []
    else:
        extra = [{"name": f"extra-{e['name']}", "batch": None, "for": ["requested"], "pose": e["pose"]} for e in read_json(a.extra_poses)] if a.extra_poses else []
        aimed = aimed_poses(package, absent, named) + extra
    if aimed:
        write_json(out / "aimed.json", aimed, indent=1)
        if not redo:
            write_json(out / "selected-aimed.json", select(["--aimed", str(out / "aimed.json")], copy))
            passes(out, dist, unique, ["--poses", "-", "--aimed", str(out / "aimed.json")])
        extra = read_json(out / "selected-aimed.json")
        for p, sel in extra.items():
            selected[p] = sel
            numbers[p] = pose_numbers(out, package, sel, p, named, unique)
    if not redo:
        status["after_load_1m"] = os.getloadavg()[0]
    report = verdicts(package, rows, missing, stale, numbers, aimed)
    report["machine"] = status
    report["seconds"] = round(time.time() - started, 1)
    report["scene_files"] = read_json(out / "scene_files.json") if (out / "scene_files.json").exists() else None
    previous = out / "geometry_coverage.round-1.json"
    if redo and previous.exists():   # the frames come from the runs of that file; this analysis runs on them
        old = read_json(previous)
        report["frames_made_with"] = {"git_head": old["git_head"], "tool_files": old["tool_files"]}
    report["tool_files"] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((SCENE / "tools").glob("geometry_coverage*"))}
    report["git_head"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    write_json(out / "geometry_coverage.json", report, indent=1)
    show(report)
    return 0 if report["met"] else 1


def flat_frames_ok(h):
    """No pixel below the horizon without a front face; no more dark flat pixels than DARK_SHARE of the pixels below the horizon."""
    return (h["flat1_holes"] == 0 and h["cover_holes"] == 0 and h["front_holes"] == 0
            and h["flat1_dark_px"] <= DARK_SHARE * h["below_horizon_px"])


def pick_crop(numbers, name):
    """The pose and the crop that show a set: a stored pose first (the one with the most changed pixels); an aimed pose only when
    no stored pose shows the set, and then not one where the set covers 90 % of the frame (a wall at point-blank range)."""
    def best(poses):
        shown = [(numbers[p]["sets"][name]["changed_px"], p) for p in poses if numbers[p]["sets"][name].get("crop")]
        return max(shown)[1] if shown else None
    pose = best([p for p in numbers if p in STORED]) or best([p for p in numbers if p not in STORED and numbers[p]["sets"][name]["cover_px"] < 0.9 * W * H])
    if pose is None:
        return None
    return {"pose": pose, "crop": numbers[pose]["sets"][name]["crop"], "changed_px": numbers[pose]["sets"][name]["changed_px"], "triangles": numbers[pose]["sets"][name]["triangles"]}


def verdicts(package, rows, missing, stale, numbers, aimed):
    poses = list(numbers)
    report = {"poses": numbers, "aimed": aimed, "rows_without_selector": missing, "selectors_without_row": stale,
              "family_batches": {f: sum(1 for k in package.batches if package.batches[k]["level"] in LEVELS and family(k) == f) for f in FAMILIES},
              "manifest_family_batches": {f: package.manifest["report"]["families"][f]["batches"] for f in FAMILIES}}
    # Line 1: three equal counts and equal batch keys, each level, each pose.
    line1 = all(c["equal"] for v in numbers.values() for c in v["counts"].values())
    # Line 2: each family shows in one pose or more.
    shown = {f: [p for p in poses if numbers[p]["sets"][f"family:{f}"]["shows"]] for f in FAMILIES}
    line2 = all(shown[f] for f in FAMILIES) and report["family_batches"] == report["manifest_family_batches"]
    # Line 3: no hole below the horizon in the flat frames, each named area judged with its triangles.
    line3 = all(flat_frames_ok(v["holes"]) and v["culling_changed_px"] == 0 for v in numbers.values()) and all(
        "verdict" in area for v in numbers.values() for area in v["areas"])
    # Line 3b: the rule leaves out no batch that the camera sees (coarse and planet levels).
    rule = all(o["missing"] == 0 for v in numbers.values() for o in v["rule_oracle"].values())
    # Line 4: every row has its numbers, and a crop.
    row_crops = {r: pick_crop(numbers, f"row:{r}") for r in rows}
    row_ok = {r: all(numbers[p]["sets"][f"row:{r}"]["triangles"] is not None for p in poses) and row_crops[r] is not None for r in rows}
    line4 = bool(rows) and all(row_ok.values()) and not missing and not stale
    report["lines"] = {"counts_equal": line1, "families_show": line2, "no_hole_below_horizon": line3, "rule_leaves_out_no_seen_batch": rule, "rows_shown": line4}
    report["families_shown_in"] = shown
    report["rows_ok"] = row_ok
    report["row_crops"] = row_crops
    report["met"] = line1 and line2 and line3 and rule and line4
    return report


def pose_numbers(out, package, selected, pose, named, unique):
    look = read_json(out / "look" / pose / "steps.json")
    snap = read_json(out / "look" / pose / "snapshot.json")["snapshot"]
    flat_snap = read_json(out / "flat" / pose / "snapshot.json")["snapshot"]
    steps = {s["name"]: s for s in look["steps"]}
    overhead = steps["drawn_none"]["triangles"]
    page_visible = {lv: sorted(m["key"] for m in snap["meshes"] if m["visible"] and m["level"] == lv) for lv in LEVELS}
    counts = {}
    for lv in LEVELS:
        want = selected[lv]
        package_tris = sum(package.triangles(k) for k in want)
        meshes = sum(m["shell"] + m["lamp"] for m in snap["meshes"] if m["visible"] and m["level"] == lv)
        drawn = steps[f"drawn_{lv}"]["triangles"] - overhead
        counts[lv] = {"batches": len(want), "package": package_tris, "drawn": int(drawn), "meshes": int(meshes), "same_keys": page_visible[lv] == sorted(want),
                      "equal": bool(drawn == package_tris == meshes and page_visible[lv] == sorted(want))}
    lit1, lit1b = rgb(out / "look" / pose / "lit.png"), rgb(out / "look" / pose / "lit_again.png")
    repeat = int((np.abs(lit1 - lit1b).max(axis=2) > 0).sum())
    culling = int((np.abs(lit1 - rgb(out / "look" / pose / "lit_nocull.png")).max(axis=2) > MIN_DELTA).sum())
    sets, frames = {}, {}
    for name, keys in named.items():
        h = hashlib.sha1("\n".join(keys).encode()).hexdigest()[:10]
        if h not in frames:
            off = rgb(out / "look" / pose / f"off_{h}.png")
            frames[h] = (np.abs(lit1 - off).max(axis=2) > MIN_DELTA, int((lum(rgb(out / "look" / pose / f"only_{h}.png")) > 64).sum()))
        changed, cover_px = frames[h]
        visible = [k for k in keys if k in set(page_visible[package.batches[k]["level"]])]
        tris = sum(package.triangles(k) for k in visible)
        entry = {"batches": len(keys), "visible_batches": len(visible), "triangles": int(tris), "changed_px": int(changed.sum()), "cover_px": cover_px,
                 "shows": bool(changed.sum() >= MIN_PIXELS)}
        if changed.sum() >= MIN_PIXELS:
            ys, xs = np.nonzero(changed)
            box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
            entry["bbox"] = box
            entry["crop"] = crop(out, pose, name, lit1, changed, box)
        sets[name] = entry
    oracle = rule_oracle(package, snap, page_visible)
    cover_both = lum(rgb(out / "look" / pose / "cover_both.png")) > 64
    cover_front = lum(rgb(out / "look" / pose / "cover_front.png")) > 64
    horizon = below_horizon(snap)
    flat = lum(rgb(out / "flat" / pose / "flat1.png"))
    flat_cover = lum(rgb(out / "flat" / pose / "cover_both.png")) > 64
    # A dark pixel of the flat frame is a hole when no front face covers it. A few dark pixels stay (a lamp polygon is dark at a
    # distance: the far image takes its light), never more than DARK_SHARE of the pixels below the horizon.
    holes = {"below_horizon_px": int(horizon.sum()), "flat1_dark_px": int(((flat < BLACK) & horizon).sum()),
             "flat1_holes": int(((flat < BLACK) & ~cover_front & horizon).sum()), "cover_holes": int((~flat_cover & horizon).sum()),
             "front_holes": int((~cover_front & horizon).sum()), "back_only_below_horizon_px": int((cover_both & ~cover_front & horizon).sum()),
             "flat1_min_luminance_below_horizon": round(float(flat[horizon].min()), 1) if horizon.any() else None,
             "back_face_only_px": int((cover_both & ~cover_front).sum()), "flat_exposure_forced": 1, "scene_exposure": snap["exposure"], "flat_scene_state_equal": flat_snap["eye"] == snap["eye"]}
    first = lum(rgb(out / "first" / pose / "lit1.png")) < BLACK
    lit_black = first
    boxes = [box for _, box, _ in AREAS.get(pose, [])]
    keys = [m["key"] for m in snap["meshes"] if m["visible"] and m["key"]]
    tri = triangles_in_boxes(package, snap, keys, boxes) if boxes else []
    areas = []
    for (label, box, note), t in zip(AREAS.get(pose, []), tri):
        areas.append({"area": label, "box": list(box), "named_as": note, **verdict_area(lit_black, cover_both, cover_front, horizon, box), "triangles": t})
    blobs = []
    for c in components(lit_black)[:5]:
        v = verdict_area(lit_black, cover_both, cover_front, horizon, tuple(c["bbox"]))
        blobs.append({**c, "unlit": v["unlit"], "culled": v["culled"], "missing": v["missing"], "sky": v["sky"], "verdict": v["verdict"]})
    return {"eye": snap["eye"], "memory": snap.get("memory"), "scene_exposure": snap["exposure"], "reversed_depth": snap["reversedDepth"], "counts": counts, "overhead_triangles": overhead,
            "lit_triangles_with_culling": steps["lit"]["triangles"], "repeat_changed_px": repeat, "culling_changed_px": culling, "sets": sets, "holes": holes,
            "black": {"first_look_share": round(float(first.mean()), 4), "lit_share": round(float((lum(lit1) < BLACK).mean()), 4), "cover_front_share": round(float(cover_front.mean()), 4),
                      "cover_both_share": round(float(cover_both.mean()), 4)},
            "areas": areas, "largest_black_areas": blobs, "rule_oracle": oracle}


def crop(out, pose, name, frame, changed, box):
    """The lit frame at the scene's own exposure (0.02: dark) around the changed pixels (a 640 px window at most), changed pixels marked red."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    w, h = min(max(x1 - x0, 160), 640), min(max(y1 - y0, 90), 360)
    x0, y0 = int(np.clip(cx - w // 2, 0, W - w)), int(np.clip(cy - h // 2, 0, H - h))
    img = np.clip(frame, 0, 255).astype(np.uint8).copy()
    img[changed] = (img[changed] // 2 + np.array([127, 0, 0], dtype=np.uint8))
    safe = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60]
    path = out / "crops" / pose / f"{safe}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img[y0:y0 + h, x0:x0 + w]).save(path)
    return str(path.relative_to(out))


def show(report):
    for pose, v in report["poses"].items():
        print(f"\n== {pose}: scene exposure {v['scene_exposure']}, reversed depth {v['reversed_depth']}, overhead {v['overhead_triangles']} triangles")
        print("level    batches   package triangles      drawn     meshes  keys  equal")
        for lv, c in v["counts"].items():
            print(f"{lv:8} {c['batches']:7} {c['package']:>19} {c['drawn']:>10} {c['meshes']:>10}  {str(c['same_keys']):5} {c['equal']}")
        print(f"lit frame with culling: {v['lit_triangles_with_culling']} triangles; frames with and without culling differ in {v['culling_changed_px']} px; "
              f"two identical frames differ in {v['repeat_changed_px']} px")
        h = v["holes"]
        print(f"holes: below horizon {h['below_horizon_px']} px, flat1 dark {h['flat1_dark_px']}, of them with no triangle {h['flat1_holes']} (darkest flat pixel {h['flat1_min_luminance_below_horizon']}), "
              f"no triangle {h['cover_holes']}, no front face {h['front_holes']}, back faces only {h['back_face_only_px']} px "
              f"(below the horizon {h['back_only_below_horizon_px']})")
        print(f"black share: first-look light {v['black']['first_look_share']}, current light at its own exposure {v['black']['lit_share']}, "
              f"no front face {1 - v['black']['cover_front_share']:.4f}, no face {1 - v['black']['cover_both_share']:.4f}")
        for lv, o in v["rule_oracle"].items():
            print(f"rule oracle {lv:7} seen batches {o['seen_batches']:4} drawn {o['drawn']:4} seen but not drawn {o['missing']}")
        for ar in v["areas"]:
            t = ar["triangles"]
            print(f"area {ar['area']:34} {ar['verdict']:10} black {ar['black_share']:.3f} unlit {ar['unlit']:.2f} culled {ar['culled']:.2f} missing {ar['missing']:.2f} sky {ar['sky']:.2f}"
                  f"  triangles front {t['front']} back {t['back']} near {t['near_crossing']}")
    print("\nlargest black areas (first-look light), pixels of the frame:")
    for pose, v in report["poses"].items():
        for c in v["largest_black_areas"][:3]:
            print(f"  {pose:16} {c['verdict']:8} {c['pixels']:8} px at {c['bbox']}: unlit {c['unlit']:.2f} culled {c['culled']:.2f} missing {c['missing']:.2f} sky {c['sky']:.2f}")
    print("\nfamilies:")
    for f in FAMILIES:
        cells = [f"{p} {report['poses'][p]['sets']['family:' + f]['changed_px']}" for p in report["poses"]]
        print(f"  {f:10} {'shows' if report['families_shown_in'][f] else 'ABSENT':6} changed px: " + ", ".join(cells))
    print("rows:")
    for r in report["rows_ok"]:
        cells = [f"{p} {report['poses'][p]['sets']['row:' + r]['triangles']}t/{report['poses'][p]['sets']['row:' + r]['changed_px']}px" for p in report["poses"]]
        print(f"  {'ok ' if report['rows_ok'][r] else 'NO '} {r[:60]:60} " + ", ".join(cells))
    print(json.dumps({"lines": report["lines"], "met": report["met"], "seconds": report["seconds"], "machine": report["machine"]}))


if __name__ == "__main__":
    sys.exit(main())
