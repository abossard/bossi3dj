"""Check the streamed outer arcades against the actual deck faces and old streets."""

import argparse
from collections import Counter
from itertools import product
import json
from time import thread_time_ns

import numpy as np

from borg_coverage import dot, extrema, faces, norm
from borg_terraces import _solid
from synth_borg import globe, lower_links, precinct, streetside, substrate, terraces
from synth_borg.atlas import atlas


def _contacts(start, finish, quads, name):
    """Both diagonals of each support face must cut each load segment."""
    a, b, c = quads[:, ((0, 1, 2), (0, 2, 3), (1, 2, 3), (1, 3, 0))].transpose(2, 0, 1, 3)
    a, ab, ac = a[:, None], (b-a)[:, None], (c-a)[:, None]
    ray, offset = (finish-start)[:, :, None], start[:, :, None]-a
    p, q = np.cross(ray, ac), np.cross(offset, ab)
    with np.errstate(invalid="ignore", divide="ignore"):
        det = dot(ab, p)
        u, v, t = dot(offset, p)/det, dot(ray, q)/det, dot(ac, q)/det
    valid = (u >= 0) & (v >= 0) & (u+v <= 1) & (t > 0) & (t < 1)
    failed = ~valid.reshape(len(start), start.shape[1], 2, 2).any(-1)
    assert not failed.any(), (name, np.argwhere(failed)[:4])


def _bearings(v, face, i, j, tier, edge, ground):
    corners, count, use, age, neighbours = terraces._cells(face, i, j)
    rows = np.arange(len(v))
    assert (tier < count).all() and (tier >= neighbours[rows, np.choose(edge, (2, 1, 3, 0))]).all()
    low, high = terraces._plate(neighbours, tier[:, None]+1, age)
    top = terraces.LEVELS[tier]
    taper = np.where((neighbours <= tier[:, None]).all(1), .93, 1.)[:, None]
    deck = terraces._boxes(corners, low, high, top-terraces.SLAB+4*age, top, taper).astype(np.float32)
    rim = deck.reshape(-1, 8, 3)[rows[:, None], terraces.BOX[edge+1]].astype(float)
    # Two through bearings across the actual slab edge, half way up the collar.
    middle = .5*(v[:, 12:16]+v[:, 16:20])
    _contacts(middle[:, :2], middle[:, (3, 2)], rim, "deck edge")
    old = tier > 0
    if old.any():
        lo, hi = terraces._plate(neighbours[old], tier[old, None], age[old])
        grade = terraces.LEVELS[tier[old]-1]
        host = terraces._boxes(corners[old], lo, hi, grade-terraces.SLAB, grade)[:, 1]
        _contacts(v[old, :4], v[old, 4:8], host.astype(np.float32).astype(float), "pier")
    # The whole ground shell lies between these radial extrema.
    assert (norm(v[~old, :4]-globe.CENTRE) < ground).all()
    assert (norm(v[~old, 4:8]-globe.CENTRE) > globe.RADIUS).all()
    _contacts(v[:, (20, 21, 28, 29)], v[:, (27, 22, 35, 30)], v[:, 16:20], "hall")
    _contacts(v[:, 36:40], v[:, 40:44], v[:, 16:20], "shop")
    _contacts(v[:, (44, 48)], v[:, (47, 51)], v[:, (20, 21, 22, 27)], "canopy left")
    _contacts(v[:, (45, 49)], v[:, (46, 50)], v[:, (36, 37, 41, 40)], "canopy right")
    _contacts(v[:, (52, 53, 56, 57)], v[:, (55, 54, 59, 58)], v[:, (44, 45, 49, 48)], "lamp")
    _contacts(v[:, (60, 61, 64, 65)], v[:, (63, 62, 67, 66)], v[:, (8, 9, 13, 12)], "gallery")
    return use, norm(v[:, 20:36]-globe.CENTRE).max(1)-globe.RADIUS-top


def _roads(raw, seed, address, i, j, points):
    # Prove separation from both curbs at the widest motorway calibre.
    x, y, corners = precinct._patch_cells(address)
    _, _, _, _, _, rx, ry, *_ = globe._plan(raw, address[0], x, y, corners, seed)
    index = (j-y[0])*precinct.PATCH_CELLS + i-x[0]
    minimum = np.inf
    for axis, lane in enumerate((rx[index], ry[index])):
        mask = np.isfinite(lane)
        if not mask.any():
            continue
        uv = np.zeros((int(mask.sum()), 2, 2, 2))
        uv[:, :, :, axis] = lane[mask, None, None] + np.array((-.061, .061))[None, :, None]
        uv[:, :, :, 1-axis] = (0, 1)
        strip = globe._interpolate(corners[index[mask]], uv)
        normal = globe._unit(np.cross(strip[:, :, 0], strip[:, :, 1]))
        distance = np.einsum("npi,nsi->nps", points[mask]-globe.CENTRE, normal)
        clear = np.maximum(distance.min((1, 2)), -distance.max((1, 2)))
        assert (clear > 0).all(), (axis, clear.min())
        minimum = min(minimum, float(clear.min()))
    return minimum


def _ceilings(v, face, i, j, tier):
    corners, count, _, age, neighbours = terraces._cells(face, i, j)
    assert (count > tier).all()
    low, high = terraces._plate(neighbours, tier[:, None]+1, age)
    top = terraces.LEVELS[tier]
    taper = np.where((neighbours <= tier[:, None]).all(1), .93, 1.)[:, None]
    deck = terraces._boxes(corners, low, high, top-terraces.SLAB+4*age, top, taper)
    _contacts(v[:, (0, 7, 10, 17)], v[:, (9, 8, 19, 18)], deck[:, 0].astype(np.float32).astype(float), "soffit")
    _contacts(v[:, 20:24], v[:, 24:28], v[:, (3, 4, 14, 13)], "duct mount")
    outward = np.cross(v[:, 22]-v[:, 23], v[:, 20]-v[:, 23])
    assert (dot(globe._unit(outward), globe._unit(v[:, 23]-globe.CENTRE)) < -.8).all()
    # Bound the underside of every triangle by its support plane normal to the local vertical.
    up = globe._unit(corners.mean(1))
    ceiling = dot(v-globe.CENTRE, up[:, None]).min(1) - globe.RADIUS
    above_road = ceiling - np.r_[0., terraces.LEVELS][tier] - .30
    assert (above_road > 135).all()
    return top + globe.RADIUS - norm(v-globe.CENTRE).min(1), float(above_road.min())


def check(raw, seed):
    vertices, quads, _ = substrate.skin()
    ground = globe.RADIUS + min(extrema(vertices.astype(float)-globe.CENTRE, faces(quads, d))[0] for d in (0, 1))
    _solid(streetside.FACES)
    _solid(streetside.SOFFIT)
    landings = list(terraces.boundary(raw, seed))
    if extra := lower_links._extension():
        landings.append(extra)
    reserved = {key.replace("terrace-port:", "streetside:zenith:") for key, _, _ in landings}
    reserved.update(key.replace("terrace-port:", "soffit:zenith:").rsplit(":", 1)[0] for key, _, _ in landings)
    times, cost, rises, widths = [], [], [], []
    drops, fittings, air = [], 0, np.inf
    banks = np.full((len(globe.FACES), len(terraces.LEVELS), globe.CELLS, globe.CELLS, 4), -1, np.int8)
    types, lamps, levels = Counter(), Counter(), Counter()
    clearance = np.inf
    replay = False
    for address in product(range(6), range(precinct.PATCHES_PER_FACE), range(precinct.PATCHES_PER_FACE)):
        start = thread_time_ns()
        b = streetside.build(raw, address, seed)
        elapsed = (thread_time_ns()-start)*1e-6
        if b is None:
            continue
        times.append(elapsed)
        cost.append(len(b.f))
        assert len(b.f) == len(b.m) and b.uv.shape == (4*len(b.f), 2)
        assert np.isfinite(b.uv).all() and np.isfinite(b.v).all()
        assert b.districts.keys().isdisjoint(reserved)
        if not replay:
            c = streetside.build(raw, address, seed)
            assert b.m == c.m and b.districts == c.districts
            assert all(np.array_equal(a, z) for a, z in ((b.v, c.v), (b.f, c.f), (b.uv, c.uv)))
            replay = True
        info, decks = [], []
        end = 0
        for key, (lo, hi) in b.districts.items():
            kind, label, cell, level, *edge = key.split(":")
            assert label == globe.FACES[address[0]][0] and lo == end
            end = hi
            if kind == "soffit":
                assert hi-lo == len(streetside.SOFFIT)
                decks.append((*map(int, cell.split(",")), int(level)))
            else:
                assert kind == "streetside" and hi-lo == len(streetside.FACES) and not decks
                info.append((*map(int, cell.split(",")), int(level), int(edge[0])))
        assert end == len(b.f) and len(info)*len(streetside.FACES) <= 9000
        q = b.v[b.f].astype(float)
        assert (norm(np.cross(q[:, 1]-q[:, 0], q[:, 3]-q[:, 0])) > .001).all()
        split = len(info)*68
        underside = b.v[split:].astype(float).reshape(len(decks), 28, 3)
        drop, gap = _ceilings(underside, address[0], *np.array(decks).T)
        drops.extend(drop)
        air = min(air, gap)
        first = len(info)*len(streetside.FACES)
        fittings += sum(k in ("cabin", "service", "amber") for k in b.m[first:])
        if not info:
            continue
        i, j, tier, edge = np.array(info).T
        levels.update(tier.tolist())
        v = b.v[:split].reshape(len(i), 68, 3).astype(float)
        use, rise = _bearings(v, address[0], i, j, tier, edge, ground)
        banks[address[0], tier, j, i, edge] = use
        clearance = min(clearance, _roads(raw, seed, address, i, j, v))
        rises.extend(rise)
        widths.extend(norm(v[:, 17]-v[:, 16]))
        types.update(use.tolist())
        lamps.update(k for k in b.m[:first] if k in ("cabin", "service", "amber"))
    assert len(types) == len(lamps) == len(levels) == 3 and max(cost) <= 13000
    assert len(drops) > len(rises) and .05 < fittings/len(drops) < .26
    assert min(rises) >= 12 and max(rises) <= 80 and np.std(rises) > 7
    assert .3 < sum(lamps.values())/len(rises) < .94
    # Compare neighbouring addresses on the same bank with uncorrelated land use.
    shared = pairs = 0
    for edge in range(4):
        line = np.moveaxis(banks[..., edge], -1-edge%2, -1)
        a, b = line[..., :-1], line[..., 1:]
        adjacent = (a >= 0) & (b >= 0)
        shared += int(((a == b) & adjacent).sum())
        pairs += int(adjacent.sum())
    chance = sum((n/len(rises))**2 for n in types.values())
    assert shared/pairs > chance + .2
    return dict(patches=len(times), arcades=len(rises), uses=dict(types), levels=dict(levels), lamps=dict(lamps),
                adjacent=pairs, same_use_fraction=round(shared/pairs, 3), uncorrelated=round(chance, 3),
                reserved_ports=len(landings), road_clearance_m=round(clearance, 3),
                soffits=len(drops), under_lamps=fittings, overhead_clearance_m=round(air, 3),
                soffit_drop_m=np.round(np.percentile(drops, (0, 50, 100)), 2).tolist(),
                rise_m=np.round(np.percentile(rises, (0, 50, 100)), 2).tolist(),
                frontage_m=np.round(np.percentile(widths, (0, 50, 100)), 2).tolist(),
                quads_p50_max=np.percentile(cost, (50, 100)).astype(int).tolist(),
                triangles_max_16=2*sum(sorted(cost)[-16:]), cpu_ms_p50_p95=np.round(np.percentile(times, (50, 95)), 3).tolist())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width", type=int, default=4096)
    p.add_argument("--seed", type=int, default=1979)
    args = p.parse_args()
    print(json.dumps(check(atlas(args.seed, args.width), args.seed), indent=2))
