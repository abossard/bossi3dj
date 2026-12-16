"""The one command of the item far-lights (project/TODO.md): frames, numbers and the verdict of each "Done when" line.

    .venv/bin/python three/scenes/synth_borg/tools/far_lights.py --out three/scenes/synth_borg/project/far-lights/artifacts/run-N
        [--skip-frames] [--skip-measure] [--floor OTHER_RUN]

--floor: the noise floor of the correlation and trunk lines: the largest difference of each number against the
far_lights.json of another run of the same files (the same poses rendered twice).

Steps, each with its raw output in OUT:
1. build.txt: node three/kit/build.mjs three/scenes/synth_borg. unit.txt: node --test tests/kit_scene.test.mjs.
2. frames/: tools/far_lights_page.mjs (one GPU job, owner borg-far) with the plan of `plan()`:
   - descent: 30 heights from 30 km to 2 km over one place of the amber trunk, live page, frozen inputs (?fixed=1,
     seed 7, no sway, default controls), each with the Planet direction of each pixel (`<shot>.dir.f32`) and its
     linear radiance before exposure and tone mapping (`<shot>.lin.f32`);
   - the same 30 poses with ?trunk=0 (the gain of channel A off), for the trunk line, also in linear radiance;
   - the stored orbit pose (18 992 m, frame.js) as a still, for the light spots;
   - night_blocks: the stored poses orbit, high, roof and three descent heights, with ?night=1 and without.
3. measure/: tools/borg_page.mjs --measure 600, with ?far=0 and without, for the scene GPU time.
4. far_lights.json: the numbers and one entry for each "Done when" line.

Channels: the correlation test uses RGB (the mean radiance of the ground, luminance); the trunk test uses A (the
network exposure): its line is the difference of the frames with and without the gain of A. Both lines are measured on
the linear light of the frame (lead, TODO.md far-lights 04:05 (a): far/orbital.bin is linear radiance); the same
numbers on the tone-mapped code values stay as a second table (`tone_mapped`).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
SCENE = ROOT / "three/scenes/synth_borg"
PACKAGE = SCENE / "project/city-package/artifacts/package"
sys.path.insert(0, str(ROOT / "blender/scenes"))
from synth_borg import atlas  # noqa: E402  (plain Python generator, the source of the trunk line)
from synth_borg.strata import surface  # noqa: E402  (the upper street level of the city)
from synth_borg.layout import survey  # noqa: E402  (the survey chart of the built streets)

RADIUS = 16000.0
W, H = 1920, 1080
LUMA = np.array([0.2126, 0.7152, 0.0722])

# The descent: over the trunk at longitude -25 degrees (atlas._trunk), looking straight down, north up. A height of the
# descent is over the upper street level of that place (strata.surface, 2252 m over the Planet radius), so that the
# 2 km frame is over the city, not inside it (towers there reach about 3 km over the radius).
TRUNK_LON = -25.0
# The second place, away from Night Exchange (lead, TODO.md far-lights 05:36): over the trunk at longitude +35 degrees.
EAST_LON = 35.0
EAST_HEIGHTS = (30000, 15000, 11000)
# The correlation line tests the place of the far light (lead, TODO.md far-lights 06:40): it is measured on the far
# light before the four look parts that change brightness and not place (gain of A, district light, night_blocks, view
# weight g), at the heights where w at the nadir is W_GATE or more. The full look is the second table.
PLAIN = "trunk=0&district=0&night=0&far_view=0"
W_GATE = 0.5
HEIGHTS = np.geomspace(30000, 2000, 30)
LENS = 16.73                                   # the lens of the stored orbit pose (frame.js)
NIGHT_HEIGHTS = (30000, 10000, 4000)
SWITCH_HEIGHTS = (48000, 30000, 19000, 12000, 7000, 4000)

# Bars of TODO.md, entry far-lights.
BAR_CORRELATION = 0.8
BAR_SPOTS = 200
BAR_TRUNK_M = 50.0
# Frozen measures (proposed in PROOF.md with their noise floor).
# A lit pixel holds light: linear luminance over 0 (lead, 05:36: the mask is defined in linear light).
# The Night Exchange cluster: the footprint of the built streets, max(|x|, |y|) of the survey chart <= 3950 m
# (atlas._exchange, atlas.py:139-150, the part of the far image round Night Exchange).
EXCHANGE_HALF = 3950.0
SPOT_FLOOR = 48                                # a spot pixel is at least this code value, ...
SPOT_RATIO = 2.0                               # ... this times the median of its 31 x 31 neighbourhood, and this times
                                               # the same pixel with ?far=0 (its light comes from the far lights)
TRUNK_BIN = 500.0                              # m along the trunk
TRUNK_HALF = 400.0                             # m across the trunk on each side


def trunk_pose(longitude=TRUNK_LON):
    d = atlas._trunk(np.radians(np.array([longitude])))[0]
    return float(np.degrees(np.arctan2(d[0], d[2]))), float(np.degrees(np.arcsin(d[1])))


def grade(longitude=TRUNK_LON):
    lon, lat = np.radians(trunk_pose(longitude))
    return float(surface(np.array([[np.sin(lon) * np.cos(lat), np.sin(lat), np.cos(lon) * np.cos(lat)]]))[0][0])


def far_constants():
    """W_RANGE and FAR_PIXEL of far.js, SENSOR of frame.js (read from the files, so that the gate follows the scene)."""
    text = (SCENE / "far.js").read_text()
    low, high = (float(v) for v in re.search(r"W_RANGE = \{ low: ([\d.]+), high: ([\d.]+) \}", text).groups())
    sensor = float(re.search(r"SENSOR = ([\d.]+);", (SCENE / "frame.js").read_text()).group(1))
    return low, high, sensor


def nadir_weight(height):
    """The far weight w of far.js at the nadir of a descent frame (the upper street level, view straight down): the
    ground size of one screen pixel in far pixels, smoothstep over W_RANGE. The nadir has the smallest footprint of the
    ground in the frame; a tower top nearer to the eye has a smaller one."""
    low, high, sensor = far_constants()
    pixel = 2 * np.arctan(sensor / 2 / LENS / (W / H)) / H
    footprint = height * pixel / (np.pi * RADIUS / 1024)
    t = np.clip((footprint - low) / (high - low), 0, 1)
    return float(t * t * (3 - 2 * t))


def outside_exchange(x, y, z):
    """True where a Planet direction lies outside the Night Exchange cluster (EXCHANGE_HALF, atlas._exchange)."""
    lon = np.arctan2(x, z)
    lat = np.arcsin(np.clip(y, -1, 1))
    near = np.abs(lon) < np.pi / 3
    east = RADIUS * np.tan(np.where(near, lon, 0))
    north = RADIUS * np.tan(lat) / np.cos(np.where(near, lon, 0))
    sx, sy = survey(east, north)
    return ~near | (np.maximum(np.abs(sx), np.abs(sy)) > EXCHANGE_HALF)


def plan(out):
    lon, lat = trunk_pose()
    base = grade()
    descent = [{"name": f"h{int(round(h)):05d}", "pose": {"lon": lon, "lat": lat, "height": base + float(h), "yaw": 0, "pitch": -90, "lens": LENS}}
               for h in HEIGHTS]
    elon, elat = trunk_pose(EAST_LON)
    ebase = grade(EAST_LON)
    pages = [
        {"name": "east", "live": True, "cam": 3, "query": "far_probe=1&air=0",
         "shots": [{"name": f"e{h:05d}", "probe": True, "linear": True,
                    "pose": {"lon": elon, "lat": elat, "height": ebase + float(h), "yaw": 0, "pitch": -90, "lens": LENS}} for h in EAST_HEIGHTS]},
        {"name": "east-plain", "live": True, "cam": 3, "query": f"far_probe=1&air=0&{PLAIN}",
         "shots": [{"name": f"e{h:05d}-plain", "linear": True,
                    "pose": {"lon": elon, "lat": elat, "height": ebase + float(h), "yaw": 0, "pitch": -90, "lens": LENS}} for h in EAST_HEIGHTS]},
        {"name": "descent-plain", "live": True, "cam": 3, "query": f"far_probe=1&air=0&{PLAIN}",
         "shots": [dict(s, name=s["name"] + "-plain", linear=True) for s in descent]},
        {"name": "descent", "live": True, "cam": 3, "query": "far_probe=1&air=0",
         "shots": [dict(s, probe=True, linear=True) for s in descent]},
        {"name": "descent-trunk-off", "live": True, "cam": 3, "query": "trunk=0&air=0&far_probe=1",
         "shots": [dict(s, name=s["name"] + "-trunk0", linear=True) for s in descent]},
        {"name": "orbit", "live": False, "cam": 3, "query": "", "shots": [{"name": "orbit"}]},
        {"name": "orbit-far-off", "live": False, "cam": 3, "query": "far=0", "shots": [{"name": "orbit-far0"}]},
    ]
    # The picture step at the switch (lead, mail 154): geometry only (?far_w=0) and far only (?far_w=1), with g and with
    # g = 1 (?far_view=0, before g), the same pose, the heights of traces/switch-1.json (over the Planet radius), default
    # controls; linear radiance before exposure and tone mapping (<shot>.lin.f32).
    for tag, q in (("w0", "far_w=0"), ("w1", "far_w=1"), ("w1g1", "far_w=1&far_view=0")):
        pages.append({"name": f"switch-{tag}", "live": True, "cam": 3, "query": f"far_probe=1&air=0&{q}",
                      "shots": [{"name": f"{tag}-h{h:05d}", "probe": tag == "w0", "linear": True,
                                 "pose": {"lon": lon, "lat": lat, "height": float(h), "yaw": 0, "pitch": -90, "lens": LENS}} for h in SWITCH_HEIGHTS]})
    for night in (0, 1):
        tag = f"night{night}"
        pages.append({"name": f"{tag}-stored", "live": False, "cam": 3, "query": f"night={night}", "shots": [{"name": f"{tag}-orbit"}]})
        pages += [{"name": f"{tag}-{p}", "live": False, "cam": c, "query": f"night={night}", "shots": [{"name": f"{tag}-{p}"}]}
                  for p, c in (("high", 2), ("roof", 1))]
        pages.append({"name": f"{tag}-descent", "live": True, "cam": 3, "query": f"night={night}",
                      "shots": [{"name": f"{tag}-h{h:05d}", "pose": {"lon": lon, "lat": lat, "height": base + float(h), "yaw": 0, "pitch": -90, "lens": LENS}}
                                for h in NIGHT_HEIGHTS]})
    # Frame pairs of the FEATURES rows: the district light and the street glow off (?district=0, ?glow=0) and on, at the
    # stored poses street, roof, high and orbit and at the descent height of 30 km (the honeycomb of
    # night-blocks-round1.md).
    h30 = {"lon": lon, "lat": lat, "height": base + 30000.0, "yaw": 0, "pitch": -90, "lens": LENS}
    for tag, q in (("base", ""), ("district0", "district=0"), ("glow0", "glow=0")):
        pages += [{"name": f"feature-{tag}-{p}", "live": False, "cam": c, "query": "&".join(filter(None, (q, "far_probe=1"))),
                   "shots": [{"name": f"{tag}-{p}", "linear": True}]}
                  for p, c in (("street", 0), ("roof", 1), ("high", 2)) + ((("orbit", 3),) if tag != "glow0" else ())]
        if tag != "glow0":
            pages.append({"name": f"feature-{tag}-h30000", "live": True, "cam": 3, "query": "&".join(filter(None, (q, "air=0"))),
                          "shots": [{"name": f"{tag}-h30000", "pose": h30}]})
    return {"out": str(out / "frames"), "pages": pages}


def run(cmd, log, env=None):
    with open(log, "w") as f:
        r = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, env=env)
    return r.returncode


# ---------------------------------------------------------------- numbers

def far_image():
    m = json.loads((PACKAGE / "manifest.json").read_text())
    e = m["far"]["orbital"]
    a = e["arrays"][0]
    img = np.fromfile(PACKAGE / e["file"], np.float32, count=int(np.prod(a["shape"])), offset=a["offset"]).reshape(a["shape"])
    return img


def frame_linear(path):
    """Linear luminance of a frame: sRGB decode of the code values (the kit post output), and the code luminance."""
    c = np.asarray(Image.open(path).convert("RGB"), np.float64) / 255
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin @ LUMA, (c * 255) @ LUMA


def directions(path):
    d = np.fromfile(path, np.float32).reshape(H, W, 4).copy()
    d[..., :3] = d[..., :3] * 2 - 1
    return d


def texel_of(x, y, z, shape):
    rows, cols = shape[:2]
    u = (0.5 + np.arctan2(x, z) / (2 * np.pi)) * cols
    v = (0.5 + np.arcsin(np.clip(y, -1, 1)) / np.pi) * rows
    return np.clip(v.astype(int), 0, rows - 1), u.astype(int) % cols


def rank(a):
    r = np.empty(len(a))
    r[np.argsort(a, kind="stable")] = np.arange(len(a))
    return r


def bilinear(channel, x, y, z):
    """A channel of the far image at directions, bilinear (as the GPU samples it, beacons._add)."""
    rows, cols = channel.shape
    u = (0.5 + np.arctan2(x, z) / (2 * np.pi)) * cols - 0.5
    v = np.clip((0.5 + np.arcsin(np.clip(y, -1, 1)) / np.pi) * rows - 0.5, 0, rows - 1.001)
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - i, v - j
    return ((1 - fu) * (1 - fv) * channel[j, i % cols] + fu * (1 - fv) * channel[j, (i + 1) % cols]
            + (1 - fu) * fv * channel[j + 1, i % cols] + fu * fv * channel[j + 1, (i + 1) % cols])


def radiance(lin_f32):
    """Linear luminance of a frame before exposure and tone mapping (<shot>.lin.f32, tools/far_lights_page.mjs)."""
    return np.fromfile(lin_f32, np.float32).reshape(H, W, 4)[..., :3].astype(np.float64) @ LUMA


def correlation(frame_png, lin_f32, dir_f32, img):
    """Frame against the far image (RGB, luminance). Each lit pixel of the frame (linear luminance over 0) gets the far
    image at its Planet direction (bilinear); both are averaged by far pixel; Spearman (rank) and Pearson of the
    logarithms over the far pixels with light, for the whole frame and for the frame without the Night Exchange
    cluster. The frame value is the linear radiance (`linear`) and, as a second table, the sRGB decoded code value
    (`tone_mapped`), on the same mask."""
    tone, _ = frame_linear(frame_png)
    lin = radiance(lin_f32)
    d = directions(dir_f32)
    use = (d[..., 3] > 0.5) & (lin > 0)
    x, y, z = d[..., 0][use], d[..., 1][use], d[..., 2][use]
    expected = bilinear(img[..., :3] @ LUMA, x, y, z)
    rows, cols = texel_of(x, y, z, img.shape)
    outside = outside_exchange(x, y, z)
    out = {"lit_pixels": int(use.sum()), "lit_pixels_outside_exchange": int(outside.sum())}
    for part, keep in (("", np.ones_like(outside)), ("_outside_exchange", outside)):
        _, inv, count = np.unique((rows * img.shape[1] + cols)[keep], return_inverse=True, return_counts=True)
        b_all = np.bincount(inv, expected[keep]) / count
        for tag, frame in (("linear", lin), ("tone_mapped", tone)):
            a = np.bincount(inv, frame[use][keep]) / count
            ok = (a > 0) & (b_all > 0)
            a, b = a[ok], b_all[ok]
            if len(a) < 10:
                out[tag + part] = {"texels": int(len(a)), "spearman": None, "pearson_log": None}
                continue
            sp = float(np.corrcoef(rank(a), rank(b))[0, 1])
            pl = float(np.corrcoef(np.log(a), np.log(b))[0, 1])
            out[tag + part] = {"texels": int(len(a)), "spearman": round(sp, 4), "pearson_log": round(pl, 4)}
    return out


def plain_correlation(frames, name, dir_name, img):
    """The linear correlation of the frame without the four look parts (PLAIN, <name>-plain.lin.f32), on the Planet
    directions of the same pose (<dir_name>.dir.f32): keys `plain` and `plain_outside_exchange`."""
    c = correlation(frames / f"{name}-plain.png", frames / f"{name}-plain.lin.f32", frames / f"{dir_name}.dir.f32", img)
    return {"plain": c["linear"], "plain_outside_exchange": c["linear_outside_exchange"]}


def trunk_frame(on, off, dir_f32):
    """Centre line of the trunk in one height: the difference of the frames with and without the gain of A (two arrays
    of luminance), projected to the Planet, in trunk coordinates (along: m of longitude on the Planet; across: m north
    of the A line)."""
    d = directions(dir_f32)
    hit = d[..., 3] > 0.5
    x, y, z = d[..., 0][hit], d[..., 1][hit], d[..., 2][hit]
    signal = np.clip(on - off, 0, None)[hit]
    lon = np.arctan2(x, z)
    lat = np.arcsin(np.clip(y, -1, 1))
    ref = trunk_lat(lon)
    across = (lat - ref) * RADIUS
    along = (lon - np.radians(TRUNK_LON)) * RADIUS * np.cos(ref)
    return along, across, signal


_TRUNK = {}


def trunk_lat(lon):
    """Latitude of the trunk line of atlas._trunk at each longitude (interpolated on a 0.0005 degree table)."""
    if "table" not in _TRUNK:
        grid = np.radians(np.arange(TRUNK_LON - 3, TRUNK_LON + 3, 0.0005))
        t = atlas._trunk(grid)
        _TRUNK["table"] = (np.arctan2(t[:, 0], t[:, 2]), np.arcsin(np.clip(t[:, 1], -1, 1)))
    g, la = _TRUNK["table"]
    return np.interp(lon, g, la)


def centre_line(along, across, signal, bins):
    """Signal-weighted mean across offset in each along bin (within TRUNK_HALF)."""
    out = []
    for lo in bins:
        m = (along >= lo) & (along < lo + TRUNK_BIN) & (np.abs(across) <= TRUNK_HALF)
        w = signal[m]
        out.append(float((across[m] * w).sum() / w.sum()) if w.sum() > 0 and m.sum() > 50 else None)
    return out


def a_line(img, bins):
    """The same centre line in channel A of the far image (A minus its floor, bilinear on a fine grid)."""
    out = []
    for lo in bins:
        along = np.linspace(lo, lo + TRUNK_BIN, 21)
        across = np.linspace(-TRUNK_HALF, TRUNK_HALF, 161)
        A, C = np.meshgrid(along, across)
        lon0 = np.radians(TRUNK_LON)
        ref = trunk_lat(lon0 + A / RADIUS / np.cos(trunk_lat(np.array([lon0]))[0]))
        lat = ref + C / RADIUS
        lon = lon0 + A / RADIUS / np.cos(ref)
        rows, cols = img.shape[:2]
        u = (0.5 + lon / (2 * np.pi)) * cols - 0.5
        v = (0.5 + lat / np.pi) * rows - 0.5
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - i, v - j
        a = img[..., 3]
        val = ((1 - fu) * (1 - fv) * a[j, i % cols] + fu * (1 - fv) * a[j, (i + 1) % cols]
               + (1 - fu) * fv * a[j + 1, i % cols] + fu * fv * a[j + 1, (i + 1) % cols])
        w = np.clip(val - 0.015, 0, None)
        out.append(float((C * w).sum() / w.sum()))
    return out


def spots(png, png_off=None):
    """Separate light spots: 8-connected groups of pixels of at least SPOT_FLOOR, at least SPOT_RATIO times the median
    of their 31 x 31 neighbourhood, and (with png_off) at least SPOT_RATIO times the same pixel of the frame with
    ?far=0 (code values): a moonlit glint is no spot. Without png_off: the first two rules only (the control)."""
    from PIL import ImageFilter
    _, code = frame_linear(png)
    grey = Image.fromarray(np.clip(np.rint(code), 0, 255).astype(np.uint8))
    background = np.asarray(grey.filter(ImageFilter.MedianFilter(31)), np.float64)
    lit = (code >= SPOT_FLOOR) & (code >= SPOT_RATIO * np.maximum(background, 1))
    if png_off is not None:
        lit &= code >= SPOT_RATIO * np.maximum(frame_linear(png_off)[1], 1)
    return {"spots": groups(lit), "spot_pixels": int(lit.sum())}


def groups(mask):
    """Count of 8-connected groups of True pixels."""
    left = set(zip(*np.nonzero(mask)))
    n = 0
    while left:
        n += 1
        stack = [left.pop()]
        while stack:
            r, c = stack.pop()
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    q = (r + dr, c + dc)
                    if q in left:
                        left.remove(q)
                        stack.append(q)
    return n


def night_pairs(frames):
    """night_blocks: each pose without (night0) and with (night1) the graph. The page queries differ only in `night`;
    mean code luminance, pixels that differ by more than 4 codes, and the mean absolute Laplacian (fine detail)."""
    out = {}
    for p in ("orbit", "high", "roof") + tuple(f"h{h:05d}" for h in NIGHT_HEIGHTS):
        a, b = (frame_linear(frames / f"night{n}-{p}.png")[1] for n in (0, 1))
        qa, qb = (json.loads((frames / f"night{n}-{p}.json").read_text())["query"].split("&") for n in (0, 1))
        lap = lambda x: float(np.abs(4 * x[1:-1, 1:-1] - x[:-2, 1:-1] - x[2:, 1:-1] - x[1:-1, :-2] - x[1:-1, 2:]).mean())
        out[p] = {"query_difference": sorted(set(qa) ^ set(qb)), "mean_code": [round(float(a.mean()), 2), round(float(b.mean()), 2)],
                  "pixels_over_4": int((np.abs(a - b) > 4).sum()), "laplacian": [round(lap(a), 3), round(lap(b), 3)]}
    out["orbit"]["spots"] = [spots(frames / f"night{n}-orbit.png", frames / "orbit-far0.png")["spots"] for n in (0, 1)]
    return out


def feature_pairs(frames):
    """The FEATURES rows: each part off against on at the same pose: pixels that differ by more than 4 codes, the mean
    code luminance off and on, and where the linear radiance is read (stored poses): the share of the linear light that
    the part gives and the pixels that it makes 5 % brighter or more."""
    out = {}
    for part, poses in (("district0", ("street", "roof", "high", "orbit", "h30000")), ("glow0", ("street", "roof", "high"))):
        for p in poses:
            on, off = (frame_linear(frames / f"{t}-{p}.png")[1] for t in ("base", part))
            out[f"{part}-{p}"] = {"pixels_over_4": int((np.abs(on - off) > 4).sum()),
                                  "mean_code_off_on": [round(float(off.mean()), 2), round(float(on.mean()), 2)]}
            if (frames / f"{part}-{p}.lin.f32").exists():
                a, b = (np.fromfile(frames / f"{t}-{p}.lin.f32", np.float32).reshape(H, W, 4)[..., :3] @ LUMA for t in ("base", part))
                out[f"{part}-{p}"].update({"linear_share": round(float((a.sum() - b.sum()) / a.sum()), 4),
                                           "pixels_5_percent": int((a > 1.05 * b + 1e-6).sum()),
                                           "pixels_added_over_0.01": int((a - b > 0.01).sum()),
                                           "largest_added": round(float((a - b).max()), 4), "median_on": round(float(np.median(a)), 4)})
    return out


def measure_table(path):
    m = json.loads(Path(path).read_text())
    s = np.array([r["scene"] for r in m["samples"] if r.get("scene") is not None], float)
    return {"frames": int(len(s)), "median_ms": round(float(np.median(s)), 3) if len(s) else None,
            "p95_ms": round(float(np.percentile(s, 95)), 3) if len(s) else None,
            "load_1m_before": m["statusBefore"]["load_1m"], "load_1m_after": m["statusAfter"]["load_1m"],
            "fps_trustworthy": m["statusBefore"]["fps_trustworthy"] and m["statusAfter"]["fps_trustworthy"]}


def trunk_table(lines, ref, bins, fine):
    """Spread of the trunk centre line over the heights, by bin; all heights, and without and with a fine patch in view
    (the step at the first fine patch)."""
    L = np.array([[np.nan if v is None else v for v in line] for line in lines])
    seen = ~np.isnan(L).any(axis=0)
    spread = np.nanmax(L, axis=0) - np.nanmin(L, axis=0)
    off_a = np.abs(L - np.array(ref)[None, :])
    t = {"bins_seen_at_all_heights": int(seen.sum()),
         "spread_m_by_bin": [None if not s else round(float(v), 2) for v, s in zip(spread, seen)],
         "largest_spread_m": round(float(spread[seen].max()), 2) if seen.any() else None,
         "largest_offset_from_a_m": round(float(np.nanmax(off_a[:, seen])), 2) if seen.any() else None}
    for band, m in (("without_fine", ~fine), ("with_fine", fine)):
        s = np.nanmax(L[m], axis=0) - np.nanmin(L[m], axis=0) if m.sum() > 1 else np.full(len(bins), np.nan)
        t[f"largest_spread_m_{band}"] = None if np.isnan(s[seen]).all() else round(float(np.nanmax(s[seen])), 2)
        t[f"heights_{band}"] = int(m.sum())
    return t


def numbers(out):
    frames = out / "frames"
    img = far_image()
    lon, lat = trunk_pose()
    result = {"pose": {"lon": lon, "lat": lat, "lens": LENS, "upper_street_m": round(grade(), 2)}, "heights": []}
    bins = np.arange(-2000, 2000, TRUNK_BIN)
    lines = {"linear": [], "tone_mapped": []}
    for h in HEIGHTS:
        name = f"h{int(round(h)):05d}"
        c = correlation(frames / f"{name}.png", frames / f"{name}.lin.f32", frames / f"{name}.dir.f32", img)
        c.update(plain_correlation(frames, name, name, img))
        row = {"height": round(float(h), 1), "fine_patches": json.loads((frames / f"{name}.json").read_text())["state"]["borg"]["shown"]["fine"],
               "w_nadir": round(nadir_weight(h), 4), "lit_pixels": c["lit_pixels"], "lit_pixels_outside_exchange": c["lit_pixels_outside_exchange"],
               "linear_outside_exchange": c["linear_outside_exchange"], "tone_mapped_outside_exchange": c["tone_mapped_outside_exchange"],
               "plain": c["plain"], "plain_outside_exchange": c["plain_outside_exchange"]}
        pairs = {"linear": (radiance(frames / f"{name}.lin.f32"), radiance(frames / f"{name}-trunk0.lin.f32")),
                 "tone_mapped": (frame_linear(frames / f"{name}.png")[0], frame_linear(frames / f"{name}-trunk0.png")[0])}
        for tag, (on, off) in pairs.items():
            along, across, signal = trunk_frame(on, off, frames / f"{name}.dir.f32")
            line = centre_line(along, across, signal, bins)
            lines[tag].append(line)
            row[tag] = {**c[tag], "trunk_line_m": [None if v is None else round(v, 2) for v in line], "trunk_signal": round(float(signal.sum()), 3)}
        result["heights"].append(row)
    ref = a_line(img, bins)
    fine = np.array([r["fine_patches"] > 0 for r in result["heights"]])
    result["trunk"] = {"bins_m": bins.tolist(), "a_line_m": [round(v, 2) for v in ref],
                       **{tag: trunk_table(lines[tag], ref, bins, fine) for tag in lines}}
    result["night"] = night_pairs(frames)
    result["features"] = feature_pairs(frames)
    result["spots"] = {"orbit": spots(frames / "orbit.png", frames / "orbit-far0.png"),
                       # Control (review-2 finding 3): the frame with ?far=0 under the rules without the far-off
                       # ratio, beside the frame with far on under the same rules; the far-off frame must stay
                       # under the spot bar.
                       "control_far_off": spots(frames / "orbit-far0.png"),
                       "control_far_on": spots(frames / "orbit.png")}
    # The lines hold from 30 km down to the first fine patch in view (lead, TODO.md far-lights, 01:52); the numbers of
    # all 30 heights stay in the file, and the step at the fine switch is a warning for approach.
    # The lines are read on the linear light (lead, 04:05 (a)); the tone-mapped numbers are the second table. The
    # correlation is measured without the four look parts (PLAIN) at each height with w at the nadir W_GATE or more,
    # for the whole frame and without the Night Exchange cluster, here and at the second place (lead, 05:36 and 06:40);
    # the lower heights show mostly geometry and go to the warning for approach and city-package.
    east = []
    for h in EAST_HEIGHTS:
        c = correlation(frames / f"e{h:05d}.png", frames / f"e{h:05d}.lin.f32", frames / f"e{h:05d}.dir.f32", img)
        c.update(plain_correlation(frames, f"e{h:05d}", f"e{h:05d}", img))
        east.append({"height": h, "w_nadir": round(nadir_weight(h), 4), **c})
    result["east"] = {"lon": trunk_pose(EAST_LON)[0], "lat": trunk_pose(EAST_LON)[1], "upper_street_m": round(grade(EAST_LON), 2), "heights": east}

    def correlation_line(tag, rows=None):
        rows = result["heights"] if rows is None else rows
        far_rows = [r for r in rows if r["w_nadir"] >= W_GATE]
        whole = [r[tag]["pearson_log"] for r in far_rows]
        outside = [r[tag + "_outside_exchange"]["pearson_log"] for r in far_rows]
        both = whole + outside
        return {"channel": "RGB (luminance)", "light": tag, "measure": "Pearson of the logarithms, by far pixel",
                "w_gate": W_GATE, "heights_gated": len(far_rows), "lowest_height_gated": min(r["height"] for r in far_rows) if far_rows else None,
                "smallest_whole": min(whole) if whole and None not in whole else None,
                "smallest_outside_exchange": min(outside) if outside and None not in outside else None,
                "heights_met_all": sum(r[tag]["pearson_log"] is not None and r[tag]["pearson_log"] >= BAR_CORRELATION
                                       and r[tag + "_outside_exchange"]["pearson_log"] is not None
                                       and r[tag + "_outside_exchange"]["pearson_log"] >= BAR_CORRELATION for r in rows),
                "met": bool(far_rows) and None not in both and min(both) >= BAR_CORRELATION}

    def trunk_line(tag):
        above = result["trunk"][tag]["largest_spread_m_without_fine"]
        return {"channel": "A (network exposure)", "light": tag, "largest_spread_m_without_fine": above,
                "largest_spread_m_all": result["trunk"][tag]["largest_spread_m"],
                "met": above is not None and above < BAR_TRUNK_M}

    result["lines"] = {
        "correlation": correlation_line("plain"),
        "correlation_east": correlation_line("plain", east),
        "spots_19km": {"count": result["spots"]["orbit"]["spots"], "met": result["spots"]["orbit"]["spots"] >= BAR_SPOTS},
        "trunk": trunk_line("linear"),
    }
    result["full_look"] = {"correlation": correlation_line("linear"), "correlation_east": correlation_line("linear", east)}
    result["tone_mapped"] = {"correlation": correlation_line("tone_mapped"), "correlation_east": correlation_line("tone_mapped", east),
                             "trunk": trunk_line("tone_mapped")}
    mdir = out / "measure"
    if (mdir / "on/orbit-measure.json").exists():
        result["gpu"] = {mode: {p: measure_table(mdir / mode / f"{p}-measure.json") for p in ("street", "roof", "high", "orbit")
                                if (mdir / mode / f"{p}-measure.json").exists()} for mode in ("off", "on")}
    return result


def gates(result):
    """The checks of the other lines in the exit status (review-1 finding 5): the switch step at the six heights is
    measured and g moves it toward 1 without passing it; each part of the FEATURES rows changes its frame (district
    light at the four stored poses, street glow at street and roof); the night_blocks pairs differ only in `night` and
    the graph changes the orbit frame; the control frame with ?far=0 holds no spot."""
    sw = result["switch"]
    switch_ok = sorted(r["height"] for r in sw) == sorted(SWITCH_HEIGHTS) and all(
        r["ratio_all_before_g"] < r["ratio_all"] <= 1 for r in sw)
    f = result["features"]
    district = {p: f[f"district0-{p}"].get("linear_share") for p in ("street", "roof", "high", "orbit")}
    glow = {p: f[f"glow0-{p}"].get("pixels_added_over_0.01") for p in ("street", "roof")}
    n = result["night"]
    night_ok = all(v["query_difference"] == ["night=0", "night=1"] for v in n.values()) and n["orbit"]["pixels_over_4"] > 0
    control = result["spots"]["control_far_off"]["spots"]
    control_on = result["spots"]["control_far_on"]["spots"]
    return {
        "switch": {"ratio_before_g_after_g": [[r["height"], r["ratio_all_before_g"], r["ratio_all"]] for r in sw], "met": switch_ok},
        "features": {"district_linear_share": district, "glow_pixels_added_over_0.01": glow,
                     "met": all(v is not None and v > 0 for v in district.values()) and all(v is not None and v > 0 for v in glow.values())},
        "night": {"orbit_pixels_over_4": n["orbit"]["pixels_over_4"], "met": night_ok},
        "control_far_off": {"spots_far_off": control, "spots_far_on_same_rules": control_on, "met": control < BAR_SPOTS},
    }


def floor(a, b, name):
    """Noise floor: the largest difference between two runs of the same poses, by light, for the correlation (by
    height) and the trunk centre line (by height and bin), over the heights without a fine patch and over all."""
    out = {"other_run": name}
    fine = [r["fine_patches"] > 0 for r in a["heights"]]
    out["plain"] = {"correlation_largest_difference": round(max(abs(x[k]["pearson_log"] - y[k]["pearson_log"])
                                                                for x, y in zip(a["heights"] + a["east"]["heights"], b["heights"] + b["east"]["heights"])
                                                                for k in ("plain", "plain_outside_exchange")), 5)}
    for tag in ("linear", "tone_mapped"):
        cor = [abs(x[tag]["pearson_log"] - y[tag]["pearson_log"]) for x, y in zip(a["heights"], b["heights"])]
        line = [max((abs(u - v) for u, v in zip(x[tag]["trunk_line_m"], y[tag]["trunk_line_m"]) if u is not None and v is not None), default=0)
                for x, y in zip(a["heights"], b["heights"])]
        out[tag] = {"correlation_largest_difference": round(max(cor), 5),
                    "correlation_largest_difference_without_fine": round(max(c for c, f in zip(cor, fine) if not f), 5),
                    "trunk_line_largest_difference_m": round(max(line), 3),
                    "trunk_line_largest_difference_m_without_fine": round(max(l for l, f in zip(line, fine) if not f), 3),
                    "trunk_spread_difference_m": round(abs(a["trunk"][tag]["largest_spread_m_without_fine"] - b["trunk"][tag]["largest_spread_m_without_fine"]), 3)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--skip-frames", action="store_true")
    ap.add_argument("--skip-measure", action="store_true")
    ap.add_argument("--floor", type=Path)
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    codes = {}
    codes["build"] = run(["node", "three/kit/build.mjs", "three/scenes/synth_borg"], out / "build.txt")
    codes["unit"] = run(["node", "--test", "three/scenes/synth_borg/tests/kit_scene.test.mjs"], out / "unit.txt")
    if not a.skip_frames:
        (out / "plan.json").write_text(json.dumps(plan(out), indent=1))
        t0 = time.time()
        codes["frames"] = run(["node", "three/scenes/synth_borg/tools/far_lights_page.mjs", str(out / "plan.json")], out / "frames.txt")
        print(f"frames: exit {codes['frames']}, {time.time() - t0:.0f} s", flush=True)
    if not a.skip_measure:
        for mode, query in (("off", "far=0"), ("on", "")):
            cmd = ["node", "three/scenes/synth_borg/tools/borg_page.mjs", "--out", str(out / "measure" / mode), "--measure", "600"]
            codes[f"measure_{mode}"] = run(cmd + (["--query", query] if query else []), out / f"measure-{mode}.txt")
    codes["switch"] = run([sys.executable, "three/scenes/synth_borg/tools/far_lights_switch.py", str(out / "frames")], out / "switch.json")
    result = numbers(out)
    result["switch"] = json.loads((out / "switch.json").read_text())
    result["lines"].update(gates(result))
    if a.floor:
        result["noise_floor"] = floor(result, json.loads((a.floor.resolve() / "far_lights.json").read_text()), a.floor.name)
    result["exit_codes"] = codes
    (out / "far_lights.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({"exit_codes": codes, "lines": result["lines"], "gpu": result.get("gpu")}, indent=1))
    ok = all(v == 0 for v in codes.values()) and all(v["met"] for v in result["lines"].values())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
