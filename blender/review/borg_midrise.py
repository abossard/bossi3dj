"""Check every mid-distance plot against its detailed precinct model."""

import argparse
import json
from pathlib import Path
import sys
from time import thread_time_ns

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scenes"))
from synth_borg import globe, midrise, precinct, terraces
from synth_borg.atlas import atlas


def overlap(patch, proxy, detailed):
    origin = np.asarray(patch.centre)
    up = globe._unit(origin - globe.CENTRE)
    along = globe._unit(np.cross(up, globe.FACES[patch.address[0]][2]))
    across = np.cross(up, along)
    projects = [(proxy.v - origin, proxy.f), (detailed.v - origin, detailed.f)]
    for angle in np.arange(8) * np.pi / 4:
        side = along * np.cos(angle) + across * np.sin(angle)
        vertical = np.cross(up, side)
        for pitch in (.14, .65, 1.3):
            axes = np.column_stack((side, np.cos(pitch)*up + np.sin(pitch)*vertical))
            masks = []
            for points, faces in projects:
                screen = np.rint(256 + points @ axes * (254 / patch.radius)).astype(int)
                image = Image.new("1", (512, 512))
                draw = ImageDraw.Draw(image)
                for polygon in screen[faces].reshape(-1, 8).tolist():
                    draw.polygon(polygon, 1)
                masks.append(np.asarray(image))
            a, b = masks
            yield (a & b).sum() / (a | b).sum()


def check(raw, seed):
    elapsed, overlaps, counts = [], [], []
    height_error = centre_error = 0.
    least, highest = float("inf"), 0
    patches = precinct.patches()
    for patch in patches:
        start = thread_time_ns()
        proxy = midrise.build(raw, patch.address, seed)
        elapsed.append((thread_time_ns() - start) / 1e6)
        high = precinct.build(raw, patch.address, seed)
        if proxy is None:
            assert high is None
            continue
        assert high is not None and tuple(proxy.districts) == tuple(high.districts)
        n = len(proxy.districts)
        counts.append(n)
        assert proxy.v.shape == (8*n, 3) and proxy.v.dtype == np.float32
        assert proxy.f.shape == (5*n, 4) and proxy.f.dtype == np.int32
        assert np.isfinite(proxy.v).all() and np.linalg.norm(proxy.v - patch.centre, axis=1).max() <= patch.radius
        assert np.array_equal(proxy.f.reshape(n, 5, 4) - (np.arange(n)*8)[:, None, None],
                              np.broadcast_to(midrise.SHELL, (n, 5, 4)))
        assert all(bounds == (i*5, i*5+5) for i, bounds in enumerate(proxy.districts.values()))
        world = proxy.v.reshape(n, 2, 4, 3).astype(float)
        radial = np.linalg.norm(world - globe.CENTRE, axis=3) - globe.RADIUS
        grades = np.r_[0., terraces.LEVELS] + precinct.FOUNDATION
        base = radial[:, 0]
        assert (np.abs(base[base.max(1) < 1500, :, None] - grades).min(2) < .005).all()
        assert (radial[:, 1].mean(1) > radial[:, 0].mean(1)).all()
        least = min(least, radial[:, 1].min())
        highest = max(highest, radial[:, 1].max())
        starts, ends = np.asarray(list(high.districts.values())).T
        base = high.f[starts, 3]
        top = high.f[ends-4, 1]
        rims = high.v[np.stack((base, top), axis=1)[:, :, None] + np.arange(8)].astype(float)
        actual = np.linalg.norm(rims - globe.CENTRE, axis=3) - globe.RADIUS
        height_error = max(height_error, abs(radial.mean(2) - actual.mean(2)).max())
        centre_error = max(centre_error, np.linalg.norm(world.mean(2) - rims.mean(2), axis=-1).max())
        vertices = proxy.v[proxy.f].reshape(n, 5, 4, 3).astype(float)
        relative = vertices.mean(2) - world.mean((1, 2))[:, None]
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            normal = np.cross(vertices[:, :, b] - vertices[:, :, a], vertices[:, :, c] - vertices[:, :, a])
            assert np.all((normal * relative).sum(2) > 0), patch.address
        if patch.address[1:] in ((0, 0), (5, 6)):
            again = midrise.build(raw, patch.address, seed)
            assert again.districts == proxy.districts and np.array_equal(again.v, proxy.v)
            overlaps.extend(overlap(patch, proxy, high))
    assert height_error < .005 and centre_error < .5
    assert min(overlaps) > .75 and np.median(overlaps) > .85
    return dict(patches=len(patches), occupied=len(counts), plots=sum(counts), quads=sum(counts)*5,
                peak_quads=max(counts)*5, median_quads=float(np.median(counts))*5,
                roof_height_m=[float(least), float(highest)], max_radius_error_m=float(height_error),
                max_centre_error_m=float(centre_error), views=len(overlaps),
                min_overlap=float(min(overlaps)), median_overlap=float(np.median(overlaps)),
                median_cpu_ms=float(np.median(elapsed)), total_cpu_s=sum(elapsed)/1000)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=4096)
    parser.add_argument("--seed", type=int, default=1979)
    args = parser.parse_args()
    print(json.dumps(check(atlas(args.seed, args.width), args.seed), indent=2))
