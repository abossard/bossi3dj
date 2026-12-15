"""Verify upper headland supports and clear streets without Blender."""

import argparse
from collections import Counter
import json

import numpy as np

from borg_supports import _intersects
from synth_borg import globe, headland, motorway, precinct, terraces
from synth_borg.atlas import atlas


SAMPLES = ((5, 5, 5), (3, 4, 6), (0, 0, 2), (1, 1, 1), (2, 4, 3), (4, 3, 8))


def _positive(blocks):
    shape = blocks - blocks.mean(1, keepdims=True)
    faces = shape[:, headland.BOX]
    first = faces[:, :, 0]
    a = np.cross(faces[:, :, 1] - first, faces[:, :, 2] - first)
    b = np.cross(faces[:, :, 2] - first, faces[:, :, 3] - first)
    area = np.minimum(np.linalg.norm(a, axis=2), np.linalg.norm(b, axis=2))
    volumes = np.einsum("nfi,nfi->n", first, a+b) / 6
    assert (area > 1e-6).all()
    return volumes


def _parents(poly, use):
    position, faces, keys = terraces._piece(poly, use)
    top = position[faces[np.asarray(keys) == "deck"]]
    backing = [np.vstack((headland._offset(quad, -32), quad)) for quad in top]
    edges = list(headland._open_edges(poly))
    if edges:
        air = globe._unit(np.array([row[0] for row in poly]).mean(0))
        strips = position[-len(edges)*12:].reshape(-1, 6, 2, 3)
        for profile in strips:
            for a, b in zip(profile, profile[1:]):
                quad = np.array((a[0], a[1], b[1], b[0]))
                inward = globe._unit(air - globe._unit(quad.mean(0) - globe.CENTRE))
                backing.append(np.vstack((quad, quad + inward * 35)))
    return backing


def _connected(items, backing):
    roots = {i for i, part in enumerate(items) if any(_intersects(part, body) for body in backing)}
    pending = set(range(len(items))) - roots
    checked = list(roots)
    for root in checked:
        for i in sorted(pending):
            if not _intersects(items[i], items[root]):
                continue
            pending.remove(i)
            checked.append(i)
    return pending


def _supports(batch, address):
    face, _, _ = address
    grid, height, margin, _, local, land = terraces._roof_field(face)
    use = terraces._layout()[2][face]
    world = batch.v.astype(float).reshape(-1, 8, 3)
    # The cap and cliff hosts are reconstructed directly from the production cut pieces.
    for name, (start, stop) in batch.districts.items():
        k = name.split(":")
        x, y = map(int, k[1].split(","))
        index = (y + globe.CORNERS[:, 1], x + globe.CORNERS[:, 0])
        shapes = terraces._polygons(grid[index], height[index], land[index], local[index])
        if k[0] == "headland":
            shapes = [shapes[int(k[2])]]
        backing = [piece for poly in shapes for piece in _parents(poly, use[y, x])]
        loose = _connected(world[start//6:stop//6], backing)
        assert not loose, (address, name, loose)


def _arcade():
    # Four metres of clear width and a 3 m clear height, across the real opening.
    mesh = headland._Batch()
    point = np.zeros(3)
    outward = np.array((0., -1., 0.))
    tangent = np.array((1., 0., 0.))
    headland._arcade(mesh, point, outward, tangent, 29., 1, .5)
    rect = np.array(((-7, -14.8, .3), (7, -14.8, .3), (7, -10.8, .3), (-7, -10.8, .3)))
    volume = np.vstack((rect, rect + (0, 0, 3.)))
    assert all(not _intersects(volume, p) for p in mesh.points)


def _traffic(raw):
    result = {key: [] for key in SAMPLES}
    face = {label: i for i, (label, *_axes) in enumerate(globe.FACES)}
    for batch in motorway.build(raw):
        for name, (first, stop) in batch.districts.items():
            if not name.endswith(":upper"):
                continue
            _, label, cell, _, _ = name.split(":")
            x, y = map(int, cell.split(","))
            key = face[label], x // precinct.PATCH_CELLS, y // precinct.PATCH_CELLS
            if key in result:
                deck = batch.v[batch.f[first:stop][np.asarray(batch.m[first:stop]) == "express"]].astype(float)
                result[key].extend(np.concatenate((deck, headland._offset(deck, 6)), axis=1))
    return result


def _street_clearance(batch, vehicles):
    shape = batch.v.astype(float).reshape(-1, 8, 3)
    if not len(vehicles):
        return 0
    vehicles = np.asarray(vehicles)
    near = ((shape.max(1)[:, None] >= vehicles.min(1)) & (shape.min(1)[:, None] <= vehicles.max(1))).all(2)
    for building, avenue in zip(*np.nonzero(near)):
        assert not _intersects(shape[building], vehicles[avenue]), (batch.name, building, avenue)
    return len(vehicles)


def check(raw, seed, every):
    _arcade()
    selected = precinct.patches() if every else [p for p in precinct.patches()
                                                  if (5*p.address[1] + p.address[2]) % 13 == 0 or p.address in SAMPLES]
    checked, banks, plots = Counter(), 0, 0
    peak = 0
    total = 0
    traffic = _traffic(raw)
    lanes = 0
    for patch in selected:
        batch = headland.build(raw, patch.address, seed)
        if batch is None:
            continue
        face = patch.address[0]
        checked[face] += 1
        assert len(batch.f) == len(batch.m) and batch.uv.shape == (len(batch.f)*4, 2)
        assert np.isfinite(batch.v).all() and np.isfinite(batch.uv).all()
        assert len(batch.f) < 8500
        world = batch.v.astype(float).reshape(-1, 8, 3)
        volume = _positive(world)
        assert (volume > .01).all(), (patch.address, np.flatnonzero(volume <= .01)[:16])
        banks += sum(k.startswith("headland:") for k in batch.districts)
        plots += sum(k.startswith("headland-plot:") for k in batch.districts)
        if patch.address in SAMPLES:
            _supports(batch, patch.address)
            lanes += _street_clearance(batch, traffic[patch.address])
            again = headland.build(raw, patch.address, seed)
            assert batch.districts == again.districts and batch.m == again.m
            assert all(np.array_equal(getattr(batch, k), getattr(again, k)) for k in ("v", "f", "uv"))
        peak = max(peak, len(batch.f))
        total += len(batch.f)
    assert set(checked) == set(range(6))
    assert lanes > 0
    return dict(patches_by_face=dict(checked), banks=banks, vacant_plots_filled=plots, peak_quads=peak,
                quads=total, support_samples=len(SAMPLES), motorway_clearance_faces=lanes,
                arcade_clear_width_m=4, arcade_clear_height_m=3)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--all", action="store_true")
    args = p.parse_args()
    print(json.dumps(check(atlas(1979, 4096), 1979, args.all), indent=2))
