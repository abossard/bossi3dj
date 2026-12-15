"""Verify the planetary terraces, their piers and the local landing ties without Blender."""

import argparse
from collections import Counter
from hashlib import sha256
import json

import numpy as np

from borg_globe import cube_check
from synth_borg import globe, motorway, terraces
from synth_borg.atlas import atlas


def _solid(faces):
    edges = Counter((a, b) for polygon in faces for a, b in zip(polygon, np.roll(polygon, -1)))
    assert all(count == 1 and edges[b, a] == 1 for (a, b), count in edges.items())


def _contains(roof, points):
    ring = globe._unit(roof - globe.CENTRE)
    directions = globe._unit(points - globe.CENTRE)
    return np.all(np.einsum("njk,nlk->njl", np.cross(ring, np.roll(ring, -1, axis=1)), directions) > -1e-7)


def _check(raw, seed):
    _solid(terraces.BOX)
    seams = cube_check()
    _, count, _, _, neighbours = terraces._layout()
    assert (count == 0).mean() > .22
    assert all((side > 0).any() and (side == 0).any() for side in count)
    decks, piers, lamps = Counter(), Counter(), Counter()
    faces = 0
    ports = dict((key, (point, level)) for key, point, level in terraces.boundary(raw, seed))
    assert len(ports) >= 24
    landings = {}
    signature = sha256()
    for batch in terraces.build(raw, seed):
        if batch.name.startswith("Upper."):
            continue
        assert len(batch.f) == len(batch.m) and len(batch.uv) == 4 * len(batch.f)
        assert np.isfinite(batch.v).all() and np.isfinite(batch.uv).all()
        signature.update(batch.v.tobytes())
        faces += len(batch.f)
        world = batch.v.reshape(-1, 8, 3).astype(float)
        radial = np.linalg.norm(world - globe.CENTRE, axis=2) - globe.RADIUS
        assert not globe._near_local(globe._unit(world - globe.CENTRE)).any()
        finish = np.asarray(batch.m)[5::6]
        entries = {}
        for key, (a, b) in batch.districts.items():
            _, side, cell, level = key.split(":")
            i, j = map(int, cell.split(","))
            entries[(i, j, int(level))] = a // 6
            assert a + 6 == b and finish[a // 6] == "deck"
        for level, top in enumerate(terraces.LEVELS):
            cells = [(i, j, idx) for (i, j, tier), idx in entries.items() if tier == level]
            if not cells:
                continue
            label = batch.name.split(".")[1]
            face = next(f for f, row in enumerate(globe.FACES) if row[0] == label)
            i, j, ids = np.asarray(cells).T
            assert np.allclose(radial[ids, 4:], top, atol=.004)
            decks[level] += len(ids)
            l = (radial[:, 4:].mean(1) > top - 11) & (radial[:, 4:].mean(1) < top - 3) & (finish == "iron")
            piers[level] += int(l.sum())
            base = terraces.FOUNDATION if level == 0 else terraces.LEVELS[level - 1] - 8
            assert np.allclose(radial[l, :4], base, atol=.004)
            local_edges = np.column_stack((i > 0, i < globe.CELLS - 1, j > 0, j < globe.CELLS - 1))
            related = ((neighbours[face, j, i] > level) & local_edges)
            support = (level == 0) | ((i + j) % 2 == 0) | ~related.any(1)
            assert l.sum() == support.sum()
            assert _contains(world[ids[support], 4:], world[l, 4:])
            if level:
                old = np.asarray([entries[(x, y, level - 1)] for x, y in zip(i[support], j[support])])
                assert _contains(world[old, 4:], world[l, :4])
            for x, y, group in zip(i, j, ids):
                if face != 0:
                    continue
                ring = world[group, 4:]
                for edge in range(4):
                    key = f"terrace-port:{x},{y}:{level}:{edge}"
                    if key in ports:
                        midpoint = (ring[edge] + ring[(edge + 1) % 4]) / 2
                        point, actual_level = ports[key]
                        assert actual_level == level and np.linalg.norm(midpoint - point) < .003
                        landings[key] = level
        lamps.update(k for k in finish if k in ("amber", "cyan", "service"))
    assert ports.keys() == landings.keys()
    assert all(decks.values()) and all(piers.values()) and len(lamps) == 3
    again = sha256()
    for batch in terraces.build(raw, seed):
        if batch.name.startswith("Terraces."):
            again.update(batch.v.tobytes())
    assert signature.hexdigest() == again.hexdigest()
    overhead_roads = 0
    for batch in motorway.build(raw, seed):
        overhead_roads += sum(last - first for key, (first, last) in batch.districts.items() if ":deck" in key)
    assert faces + overhead_roads < 1_000_000
    return dict(seam_corners=seams, decks=dict(decks), piers=dict(piers), fixtures=dict(lamps), landings=len(ports),
                terrace_faces=faces, deck_road_faces=overhead_roads, permanent_added_faces=faces + overhead_roads,
                sha256=signature.hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width", type=int, default=4096)
    p.add_argument("--seed", type=int, default=1979)
    args = p.parse_args()
    raw = atlas(args.seed, args.width)
    print(json.dumps(_check(raw, args.seed), indent=2))
