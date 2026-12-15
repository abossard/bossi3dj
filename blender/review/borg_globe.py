"""Test the built whole Planet and its light field on the CPU."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender/scenes"))

from synth_borg import globe, terraces
from synth_borg.atlas import atlas


def cube_check():
    seams = Counter()
    for i in range(len(globe.FACES)):
        corners = globe._face_corners(i)
        origin = corners[:-1, :-1]
        a = corners[:-1, 1:] - origin
        b = corners[1:, :-1] - origin
        c = corners[1:, 1:] - origin
        for u, v in ((a, c), (c, b)):
            projected_area = np.einsum("ijk,ijk->ij", np.cross(u, v), origin)
            assert (projected_area > 0).all(), i
        rim = np.concatenate((corners[0], corners[-1], corners[1:-1, 0], corners[1:-1, -1]))
        seams.update(map(tuple, rim.round(12)))
    assert set(seams.values()) == {2, 3}
    assert sum(value == 3 for value in seams.values()) == 8
    return len(seams)


def plan_check(raw, seed):
    courses = 0
    gaps = 0
    locations = {}
    direction = np.array(((1e-9, 0, -1), (-1e-9, 0, -1)))
    assert np.allclose(*globe._light(raw, direction), atol=1e-4)
    spot = np.zeros((1, 7, 7))
    spot[0, 3, 3] = 1
    assert np.isnan(globe._route(spot, 0)[0])
    spot[0, 3] = .4
    assert globe._route(spot, 0)[0] == .5
    for face, (label, *_) in enumerate(globe.FACES):
        corners = globe._face_corners(face)
        x, y = np.meshgrid(np.arange(globe.CELLS), np.arange(globe.CELLS))
        x, y = x.ravel(), y.ravel()
        lot = corners[y[:, None] + globe.CORNERS[:, 1], x[:, None] + globe.CORNERS[:, 0]]
        ids, _, occupied, a, b, rx, ry, demand, height, spires = globe._plan(raw, face, x, y, lot, seed)
        assert occupied.sum() > 4000
        assert np.median(height[demand > np.quantile(demand, .85)]) > np.median(height[demand < np.quantile(demand, .15)])
        for axis, route in enumerate((rx, ry)):
            licensed = np.isfinite(route)
            courses += np.count_nonzero(licensed)
            kept = occupied & licensed
            gaps += np.count_nonzero(kept)
            assert ((a[kept, axis] >= route[kept] + .074 - 1e-7) |
                    (b[kept, axis] <= route[kept] - .074 + 1e-7)).all()
        locations[label] = dict(districts=int(occupied.sum()), spires=int(np.sum(spires & occupied)),
                                maximum_height_m=round(float(height[occupied].max()), 1))
        assert len(ids) == len(np.unique(ids))
    assert courses > 0 and gaps > 0
    return dict(courses=int(courses), built_lots_beside_courses=int(gaps), sides=locations)


def _fingerprint(hasher, batch):
    for data in (batch.v, batch.f, batch.uv):
        hasher.update(data.tobytes())
    for item in (*batch.m, *batch.districts.items()):
        hasher.update(str(item).encode())


def mesh_check(raw, seed):
    batches = faces = roofs = elevated = upper = 0
    seen = set()
    signatures = sha256()
    closest = float("inf")
    for shell in globe.SHELLS.values():
        directed = Counter((int(a), int(b)) for face in shell for a, b in zip(face, np.roll(face, -1)))
        assert all(count == 1 and directed[b, a] == 1 for (a, b), count in directed.items())
    for batch in globe.build(raw, seed):
        batches += 1
        faces += len(batch.f)
        assert np.isfinite(batch.v).all() and np.isfinite(batch.uv).all()
        assert batch.f.shape[1] == 4 and batch.f.max() < len(batch.v) and batch.f.min() == 0
        assert len(batch.m) == len(batch.f) and batch.uv.shape == (4 * len(batch.f), 2)
        assert set(batch.m) <= {"tower", "industrial", "roof", "panel", "iron", "hull", "deck", "brass", "edge"}
        assert not (seen & batch.districts.keys())
        seen.update(batch.districts)
        assert np.array_equal(np.array(list(batch.districts.values()))[:, 0],
                              np.r_[0, np.array(list(batch.districts.values()))[:-1, 1]])
        radius = np.linalg.norm(batch.v.astype(np.float64) - globe.CENTRE, axis=1)
        normals = (batch.v - globe.CENTRE) / radius[:, None]
        assert not globe._near_local(normals).any()
        cap = normals[:, 2] > .91
        if cap.any():
            projected = normals[cap]
            xy = globe.RADIUS * projected[:, :2] / projected[:, 2, None]
            survey = globe.survey(*xy.T)
            closest = min(closest, np.hypot(*survey).min())
        index = np.array(list(batch.districts.values()))
        ground = radius[batch.f[index[:, 0]]] - globe.RADIUS
        grades = np.r_[0., terraces.LEVELS]
        rooftop = ground.min(1) > 1500
        base = ground[~rooftop]
        error = np.abs(base[:, :, None] - globe.FOUNDATION - grades)
        assert (error.min(axis=2) < .005).all()
        upper += np.count_nonzero(rooftop)
        elevated += np.count_nonzero(ground[:, 0] > 0)
        assert (radius[batch.f[index[:, 1] - 1]] > globe.RADIUS + 15).all()
        roofs += np.count_nonzero(np.diff(index, axis=1) == 18)

        uv = batch.uv.reshape(-1, 4, 2)
        walls = np.ones(len(batch.f), dtype=bool)
        walls[np.r_[index[:, 0], index[:, 1] - 1]] = False
        sides = radius[batch.f[walls]] - globe.RADIUS
        assert np.allclose(uv[walls, :, 1], sides, atol=.006)
        xyz = batch.v[batch.f[walls]].astype(np.float64)
        for a, b in ((0, 1), (3, 2)):
            length = np.linalg.norm(xyz[:, b] - xyz[:, a], axis=1)
            assert np.allclose(uv[walls, b, 0] - uv[walls, a, 0], length, atol=.007)
        _fingerprint(signatures, batch)
    assert 350_000 <= faces <= 500_000
    assert 125 < batches <= len(globe.FACES) * 25
    assert roofs > 250
    assert 0 < upper < elevated < len(seen)
    again = sha256()
    for batch in globe.build(raw, seed):
        _fingerprint(again, batch)
    assert signatures.hexdigest() == again.hexdigest()
    return dict(batches=batches, districts=len(seen), faces=faces, raised_terraces=int(roofs), elevated=int(elevated), upper=int(upper),
                closest_to_centre_m=round(float(closest), 2), sha256=signatures.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=4096)
    parser.add_argument("--seed", type=int, default=1979)
    args = parser.parse_args()
    raw = atlas(args.seed, args.width)
    print(json.dumps(dict(seam_corners=cube_check(), **plan_check(raw, args.seed),
                          **mesh_check(raw, args.seed)), indent=2))
