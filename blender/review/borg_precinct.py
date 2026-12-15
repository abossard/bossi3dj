"""Check nearby infill and its scene addresses without Blender."""

import argparse
from collections import Counter
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scenes"))
from synth_borg.atlas import atlas
from synth_borg import globe, precinct, terraces


def _seams():
    edges = Counter()
    for patch in precinct.patches():
        assert precinct.address(patch.centre) == patch.address
        face, x, y = patch.address
        n = precinct.PATCH_CELLS
        grid = precinct._face(face)[y * n:(y + 1) * n + 1, x * n:(x + 1) * n + 1]
        for block in (grid[:2, :2], grid[-2:, -2:]):
            point = globe._unit(block.mean(axis=(0, 1))) * globe.RADIUS + globe.CENTRE
            assert precinct.address(point) == patch.address
        for edge in (grid[:, 0], grid[:, -1], grid[0], grid[-1]):
            first = tuple(map(tuple, edge.round(12)))
            edges[min(first, first[::-1])] += 1
    assert set(edges.values()) == {2}
    return len(edges)


def _shell(faces):
    edges = Counter((a, b) for polygon in faces for a, b in zip(polygon, np.roll(polygon, -1)))
    assert all(number == 1 and edges[b, a] == 1 for (a, b), number in edges.items())


def _check(raw, seed, every):
    seams = _seams()
    for shell in (*precinct.SHELL.values(), precinct.LAMP_FACES):
        _shell(shell)
    patches = precinct.patches()
    test = patches if every else tuple(p for p in patches if (p.address[2] * 3 + p.address[1]) % 7 == 0)
    highest, least, matched, parcels, fixtures, agreements, rooftop = 0, 600, 0, 0, 0, 0, 0
    times = []
    for patch in test:
        started = perf_counter()
        batch = precinct.build(raw, patch.address, seed)
        times.append(perf_counter() - started)
        if batch is None:
            assert patch.address[0] == 0
            continue
        matched += 1
        assert len(batch.f) == len(batch.m) < 16000 and batch.uv.shape == (4 * len(batch.f), 2)
        assert np.isfinite(batch.v).all() and np.isfinite(batch.uv).all()
        assert batch.f.min() == 0 and batch.f.max() < len(batch.v)
        assert (np.linalg.norm(batch.v - patch.centre, axis=1) <= patch.radius).all()
        radial = np.linalg.norm(batch.v.astype(np.float64) - globe.CENTRE, axis=1)
        assert not globe._near_local((batch.v - globe.CENTRE) / radial[:, None]).any()
        starts = np.array([start for start, _ in batch.districts.values()])
        rings = radial[batch.f[starts[:, None] + np.arange(4)]] - globe.RADIUS
        floors = np.r_[0., terraces.LEVELS] + precinct.FOUNDATION
        base = rings.max((1, 2))
        assert (np.abs(base[base < 1500, None] - floors).min(1) < .005).all()
        rooftop += np.count_nonzero(base >= 1500)
        face, _, _ = patch.address
        i, j, corners = precinct._patch_cells(patch.address)
        _, variations, occupied, a, b, rx, ry, _, _, _ = globe._plan(raw, face, i, j, corners, seed)
        low, high = precinct._slots(occupied, a, b, rx, ry, variations)
        span = high - low
        eligible = (span.min(axis=2) > .052) & (np.prod(span, axis=2) > .011)
        overlap = np.minimum(high, b[:, None]) - np.maximum(low, a[:, None])
        assert not (((overlap > 1e-8).all(axis=2) & occupied[:, None]) & eligible).any()
        for axis, route in enumerate((rx, ry)):
            licensed = np.isfinite(route)
            limits = route[licensed, None]
            left = high[licensed, :, axis] <= limits - .074 + 1e-8
            right = low[licensed, :, axis] >= limits + .074 - 1e-8
            assert ((left | right) | ~eligible[licensed]).all()
        if patch.address[1] in (0, 9) and patch.address[2] in (0, 9):
            again = precinct.build(raw, patch.address, seed)
            assert again.districts == batch.districts and again.m == batch.m
            assert all(np.array_equal(getattr(again, key), getattr(batch, key)) for key in ("v", "f", "uv"))
            agreements += 1
        highest = max(highest, len(batch.f))
        least = min(least, len(batch.districts))
        parcels += len(batch.districts)
        fixtures += batch.m.count("cabin")
    return dict(seam_edges=seams, sampled=len(test), built=matched, plots=parcels, rooftop=int(rooftop), lowest_plot_count=least,
                fixtures=fixtures, highest_patch_faces=highest, repeated_identically=agreements,
                median_cpu_ms=round(float(np.median(times) * 1000), 2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width", type=int, default=4096)
    p.add_argument("--seed", type=int, default=1979)
    p.add_argument("--all", action="store_true")
    args = p.parse_args()
    raw = atlas(args.seed, args.width)
    print(json.dumps(_check(raw, args.seed, args.all), indent=2))
