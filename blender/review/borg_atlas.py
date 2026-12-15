"""Check and preview the city atlas with NumPy and the Python standard library."""

import argparse
import importlib
import json
from pathlib import Path
import struct
import sys
import time
import zlib

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender/scenes"))
MODULE = importlib.import_module("synth_borg.atlas")


def png(path, array):
    data = np.asarray(array, dtype=np.uint8)
    height, width = data.shape[:2]
    raw = b"".join(b"\x00" + row.tobytes() for row in data)

    def chunk(name, value):
        return struct.pack(">I", len(value)) + name + value + struct.pack(">I", zlib.crc32(name + value) & 0xFFFFFFFF)

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def reduce(image, width, height):
    xs = np.linspace(0, image.shape[1], width + 1).astype(int)
    ys = np.linspace(0, image.shape[0], height + 1).astype(int)
    reduced = np.add.reduceat(image, xs[:-1], axis=1) / np.diff(xs)[None, :, None]
    return np.add.reduceat(reduced, ys[:-1], axis=0) / np.diff(ys)[:, None, None]


def sample(data, u, v):
    x = u * data.shape[1] - 0.5
    y = np.clip(v * data.shape[0] - 0.5, 0, data.shape[0] - 1.001)
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - ix)[..., None], (y - iy)[..., None]
    c0 = data[iy, ix % data.shape[1]] * (1 - fx) + data[iy, (ix + 1) % data.shape[1]] * fx
    c1 = data[iy + 1, ix % data.shape[1]] * (1 - fx) + data[iy + 1, (ix + 1) % data.shape[1]] * fx
    return c0 * (1 - fy) + c1 * fy


def colour(data, shade=1.0):
    copper = np.array([1.0, 0.19, 0.045], dtype=np.float32)
    blue = np.array([0.025, 0.32, 1.0], dtype=np.float32)
    rgb = data[..., 0, None] * copper * 3 + data[..., 1, None] * blue * 3
    rgb += data[..., 2, None] * np.array([0.025, 0.046, 0.069]) * shade
    return rgb


def display(rgb):
    haze = rgb.copy()
    for _ in range(3):
        haze = (haze * 4 + np.roll(haze, 1, 0) + np.roll(haze, -1, 0) + np.roll(haze, 1, 1) + np.roll(haze, -1, 1)) / 8
    rgb = rgb + haze * 0.12
    rgb = rgb / (1 + rgb)
    rgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
    return np.clip(rgb * 255, 0, 255).astype(np.uint8)


def sphere(data, longitude, latitude):
    size = 960
    axis = (np.arange(size, dtype=np.float32) + 0.5 - size / 2) / (size * 0.465)
    x, y = np.meshgrid(axis, -axis)
    radius = x * x + y * y
    z = np.sqrt(np.maximum(0, 1 - radius))
    front = np.array([np.cos(latitude) * np.sin(longitude), np.sin(latitude), np.cos(latitude) * np.cos(longitude)])
    east = np.array([np.cos(longitude), 0, -np.sin(longitude)])
    north = np.cross(front, east)
    xyz = x[..., None] * east + y[..., None] * north + z[..., None] * front
    u = np.arctan2(xyz[..., 0], xyz[..., 2]) / (2 * np.pi) + 0.5
    v = np.arcsin(np.clip(xyz[..., 1], -1, 1)) / np.pi + 0.5
    values = sample(data, u, v)
    shade = (0.25 + np.maximum(0, -x * 0.5 + y * 0.7 + z * 0.4))[..., None]
    rgb = colour(values, shade)
    rgb[radius > 1] = 0
    return display(reduce(rgb, 480, 480))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=1979)
    parser.add_argument("--width", type=int, default=4096)
    parser.add_argument("--out", type=Path, default=ROOT / "studio/local/synth-borg/area")
    parser.add_argument("--save-atlas", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    begin = time.perf_counter()
    data = MODULE.atlas(args.seed, args.width)
    elapsed = time.perf_counter() - begin
    first = MODULE.atlas(args.seed, 1024)
    second = MODULE.atlas(args.seed, 1024)
    changed = MODULE.atlas(args.seed + 1, 1024)
    height, width = data.shape[:2]
    seam = np.mean(np.abs(data[:, 0] - data[:, -1]), axis=0)
    adjacent = np.mean(np.abs(data[:, 1:32] - data[:, :31]), axis=(0, 1))
    network = []
    field = MODULE.guide_distance()
    offset_error = []
    trunk = []
    for edge,material,offset,base,length,beam,power in MODULE.guides():
        along=np.linspace(-length*.49,length*.49,31)
        x,y=MODULE.street_point(edge,along,offset)
        east,north=MODULE.plane(x,y)
        u=np.arctan2(east,MODULE.RADIUS)/(2*np.pi)+.5
        v=np.arctan2(north,np.hypot(east,MODULE.RADIUS))/np.pi+.5
        light=sample(data,u,v)[:,int(material=="route")]
        network.append(np.min(light))
        layer=0 if offset==0 else 1 if material=="amber" else 2
        offset_error.append(np.max(sample(field,x/4096+.5,y/4096+.5)[:,layer])*48)
        if offset==0:trunk.append(np.column_stack((x,y)))
    x,y=np.concatenate(trunk).T
    east, north = MODULE.plane(x, y)
    route_u = np.arctan(east / 16000) / (2 * np.pi) + 0.5
    route_v = np.arctan2(north, np.sqrt(east * east + 16000 ** 2)) / np.pi + 0.5
    route = sample(data, route_u, route_v)[:, 0]
    off_east, off_north = MODULE.plane(x, y+120)
    between = sample(data, np.arctan(off_east / 16000) / (2 * np.pi) + 0.5, np.arctan2(off_north, np.sqrt(off_east * off_east + 16000 ** 2)) / np.pi + 0.5)[:, 0]
    belt_lon = np.linspace(-np.pi, np.pi, 2048)
    belt_xyz = MODULE._trunk(belt_lon)
    belt = sample(data, np.arctan2(belt_xyz[:, 0], belt_xyz[:, 2]) / (2 * np.pi) + 0.5, np.arcsin(belt_xyz[:, 1]) / np.pi + 0.5)[:, 0]
    anchor = MODULE.plane(120.0, -26.0)
    checks = {
        "shape": list(data.shape),
        "dtype": str(data.dtype),
        "seed": args.seed,
        "build_seconds": round(elapsed, 4),
        "atlas_mib": round(data.nbytes / 1048576, 2),
        "finite": bool(np.isfinite(data).all()),
        "nonnegative": bool(np.min(data) >= 0),
        "reflectance_and_power_in_0_1": bool(np.max(data[:, :, 2:]) <= 1),
        "deterministic_1024": bool(np.array_equal(first, second)),
        "seed_change_mean_absolute": float(np.mean(np.abs(first - changed))),
        "channel_mean": np.mean(data, axis=(0, 1), dtype=np.float64).tolist(),
        "channel_max": np.max(data, axis=(0, 1)).tolist(),
        "emission_above_point_1_fraction": float(np.mean(np.max(data[:, :, :2], axis=2) > 0.1)),
        "emission_below_point_02_fraction": float(np.mean(np.max(data[:, :, :2], axis=2) < 0.02)),
        "surface_reflectance_above_point_03_fraction": float(np.mean(data[:, :, 2] > 0.03)),
        "power_reach_above_point_01_fraction": float(np.mean(data[:, :, 3] > 0.01)),
        "copper_to_blue_energy_ratio": float(np.sum(data[:, :, 0], dtype=np.float64) / max(1e-8, np.sum(data[:, :, 1], dtype=np.float64))),
        "seam_mean_absolute": seam.tolist(),
        "near_seam_adjacent_mean_absolute": adjacent.tolist(),
        "pole_rows_channel_span": np.ptp(data[[0, -1]], axis=1).tolist(),
        "main_route_sample_min": float(np.min(route)),
        "main_route_sample_mean": float(np.mean(route)),
        "physical_runs": len(network),
        "physical_samples": len(network)*31,
        "dimmest_run_sample": float(min(network)),
        "connected_edges": len(trunk),
        "max_middle_registration_m":float(max(offset_error)),
        "route_offset_120m_sample_mean": float(np.mean(between)),
        "route_uses_layout_plane": True,
        "layout_anchor_error_metres": float(np.hypot(anchor[0] - 120, anchor[1] + 26)),
        "planetary_trunk_sample_min": float(np.min(belt)),
        "planetary_trunk_sample_mean": float(np.mean(belt)),
        "night_exchange_uv": [float(np.arctan2(120, 16078) / (2 * np.pi) + 0.5), float(np.arcsin(-26 / 16000) / np.pi + 0.5)],
    }
    checks["numeric_checks_pass"] = all(checks[key] for key in ("finite", "nonnegative", "reflectance_and_power_in_0_1", "deterministic_1024")) and checks["seed_change_mean_absolute"] > 0.001 and checks["main_route_sample_min"] > 0.5 and checks["planetary_trunk_sample_min"] > 0.2
    checks["numeric_checks_pass"] &= bool(min(network)>.01 and max(offset_error)<1.5 and len(trunk)==len(MODULE.trunk())-1)
    (args.out / "metrics.json").write_text(json.dumps(checks, indent=2) + "\n")
    if args.save_atlas:
        np.save(args.out / "atlas.npy", data)
    overview = np.zeros((480, 480, 3), dtype=np.uint8)
    overview[120:360] = display(colour(reduce(data[::-1], 480, 240)))
    front = sphere(data, 0.03, 0.04)
    alternate = sphere(data, -1.05, 0.35)
    crop = data[height // 2 - 240:height // 2 + 240, width // 2 - 240:width // 2 + 240][::-1]
    if crop.shape[:2] == (480, 480):
        detail = display(colour(crop))
    else:
        u, v = np.meshgrid(np.linspace(0.44, 0.56, 480), np.linspace(0.62, 0.38, 480))
        detail = display(colour(sample(data, u, v)))
    seam_columns = np.r_[np.arange(width - 240, width), np.arange(240)]
    seam_view = display(colour(reduce(data[::-1, seam_columns], 480, 480)))
    power = reduce(data[::-1], 480, 240)[:, :, 3]
    power_view = np.zeros((480, 480, 3), dtype=np.uint8)
    power_view[120:360] = np.clip(power[:, :, None] * np.array([84, 180, 204]), 0, 255).astype(np.uint8)
    tiles = [overview, front, alternate, detail, seam_view, power_view]
    sheet = np.concatenate((np.concatenate(tiles[:3], axis=1), np.concatenate(tiles[3:], axis=1)), axis=0)
    png(args.out / "atlas-sheet.png", sheet)
    for name, tile in zip(("equirectangular", "front-sphere", "alternate-sphere", "exchange-detail", "longitude-seam", "power-reach"), tiles):
        png(args.out / (name + ".png"), tile)
    print(json.dumps(checks, indent=2))
    if not checks["numeric_checks_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
