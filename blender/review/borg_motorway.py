"""Check outer motorway courses, surveyed joins and physical bed support."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scenes"))
from synth_borg.atlas import atlas
from synth_borg import globe, motorway, terraces


def _solid(faces):
    edges = Counter((a, b) for face in faces for a, b in zip(face, np.roll(face, -1)))
    assert all(count == 1 and edges[b, a] == 1 for (a, b), count in edges.items())


def _network(raw, seed):
    roads, links, colors = motorway._network(raw, seed)
    crossing = {road.id: road for road in roads}
    ends = {}
    plazas = 0
    side_count = Counter(road.face for road in roads)
    assert len(side_count) == 6
    for road in roads:
        branch = crossing.get((*road.id[:3], 1 - road.axis))
        spans = motorway._shape(road, branch)
        if branch is not None and road.axis == 0:
            world, faces, _keys = motorway._plaza(road, branch)
            assert np.allclose(np.linalg.norm(world[:4] - globe.CENTRE, axis=1) - globe.RADIUS, motorway.FOUNDATION)
            _solid(faces)
            plazas += 1
        pieces = []
        for span in spans:
            uv, h = motorway._sections(road, span)
            across = uv[:, :, 1] if road.axis == 0 else 1 - uv[:, :, 0]
            along = uv[:, 0, road.axis]
            centre = (along > motorway.EDGE_SETBACK + 1e-8) & (along < 1 - motorway.EDGE_SETBACK - 1e-8)
            assert (np.abs(across[centre] - road.lane) < .074 + 1e-8).all(), road.id
            assert ((uv >= -1e-8) & (uv <= 1 + 1e-8)).all(), road.id
            vertices, faces, _keys = motorway._bed(road.corners, uv, h)
            radial = np.linalg.norm(vertices - globe.CENTRE, axis=1)
            assert np.allclose(radial[np.arange(len(uv)) * 8] - globe.RADIUS, motorway.FOUNDATION), road.id
            assert not globe._near_local((vertices - globe.CENTRE) / radial[:, None]).any(), road.id
            _solid(faces)
            pieces.append(vertices)
        ends[road.id] = pieces[0][:8], pieces[-1][-10:-2]
    worst = 0
    for a, side_a, b, side_b in links:
        va = ends[roads[a].id][side_a]
        vb = ends[roads[b].id][side_b]
        difference = np.linalg.norm(va[:, None] - vb[None, :], axis=-1)
        worst = max(worst, float(difference.min(axis=1).max()), float(difference.min(axis=0).max()))
    assert worst < .005, worst
    assert len(links) > 50 and plazas > 0
    graph = [set() for _ in roads]
    indices = {road.id: i for i, road in enumerate(roads)}
    for a, _, b, _ in links:
        graph[a].add(b)
        graph[b].add(a)
    for i, road in enumerate(roads):
        other = indices.get((*road.id[:3], 1 - road.axis))
        if other is not None:
            graph[i].add(other)
    unseen = set(range(len(roads)))
    longest = 0
    while unseen:
        first = unseen.pop()
        group = [first]
        for member in group:
            assert colors[member] == colors[first]
            connected = graph[member] & unseen
            unseen.difference_update(connected)
            group.extend(connected)
        longest = max(longest, len(group))
    return dict(roads=len(roads), joins=len(links), junctions=plazas, maximum_join_error_m=worst,
                largest_connected_group=longest, roads_by_family=dict(Counter(colors)))


def _fingerprint(hasher, batch):
    for array in (batch.v, batch.f, batch.uv):
        hasher.update(array.tobytes())
    hasher.update("".join(batch.m).encode())
    hasher.update(str(batch.districts).encode())


def _geometry(raw, seed):
    t = perf_counter()
    names = set()
    optical_faces = Counter()
    faces = raised_faces = upper_faces = 0
    fingerprint = sha256()
    for batch in motorway.build(raw, seed):
        assert np.isfinite(batch.v).all() and np.isfinite(batch.uv).all()
        assert batch.f.min() == 0 and batch.f.max() < len(batch.v) and len(batch.m) == len(batch.f)
        assert batch.uv.shape == (4 * len(batch.f), 2)
        assert set(batch.m) <= {"express", "edge", "iron", "service", "amber", "cyan"}
        assert not (names & batch.districts.keys())
        names.update(batch.districts)
        radial = np.linalg.norm(batch.v.astype(float) - globe.CENTRE, axis=1) - globe.RADIUS
        for key, (first, last) in batch.districts.items():
            if key.endswith(":upper"):
                values = radial[batch.f[first:last]]
                assert values.min() > 1650 and values.max() < 2900
                upper_faces += last - first
                continue
            if ":deck" not in key:
                continue
            level = terraces.LEVELS[int(key.rsplit(":deck", 1)[1])]
            value = radial[batch.f[first:last]]
            assert level - 4.5 < value.min() < level - 3
            assert value.max() < level + 1
            raised_faces += last - first
        optical_faces.update(k for k in batch.m if k in ("service", "amber", "cyan"))
        faces += len(batch.f)
        _fingerprint(fingerprint, batch)
    elapsed = perf_counter() - t
    assert 10000 < faces - raised_faces - upper_faces < 180000
    assert raised_faces > 0 and upper_faces > 0
    assert len(optical_faces) >= 2
    repeated = sha256()
    for batch in motorway.build(raw, seed):
        _fingerprint(repeated, batch)
    assert fingerprint.hexdigest() == repeated.hexdigest()
    assert not list(motorway.build(np.zeros((32, 64, 4), dtype=np.float32), seed))
    return dict(faces=faces, elevated_faces=raised_faces, upper_faces=upper_faces, fixtures=dict(optical_faces),
                seconds=round(elapsed, 3), sha256=fingerprint.hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width", type=int, default=4096)
    p.add_argument("--seed", type=int, default=1979)
    args = p.parse_args()
    raw = atlas(args.seed, args.width)
    print(json.dumps(dict(**_network(raw, args.seed), **_geometry(raw, args.seed)), indent=2))
