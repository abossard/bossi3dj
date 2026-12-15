"""Check the local and outer bearings of the lower connections without Blender."""

import argparse
from collections import Counter
import json
from math import dist

import numpy as np

from borg_wards import radial, surface
from borg_supports import _intersects
from synth_borg import globe, lower_links, relief, terraces, wards
from synth_borg.atlas import atlas


def _connected():
    graph = wards.neighbours()
    reached = {wards.EXCHANGE}
    stack = [wards.EXCHANGE]
    for key in stack:
        for new in graph[key]:
            if new not in reached:
                reached.add(new)
                stack.append(new)
    return reached


def _bearing(roof, prism, side):
    world = prism[4:]
    if side == 0:
        a = world[0]*.93 + world[1]*.07
        b = world[3]*.93 + world[2]*.07
    else:
        a = world[1]*.93 + world[0]*.07
        b = world[2]*.93 + world[3]*.07
    sample = radial(np.linspace(a, b, 13)[1:-1])
    host = surface(roof, sample)
    top = surface(world[None], sample)
    bottom = surface(prism[None, :4], sample, True)
    assert np.isfinite(host).all() and np.isfinite(top).all() and np.isfinite(bottom).all()
    difference = host-top
    assert (difference >= -.18).all()
    assert (host-bottom > .7).all()
    return float(np.abs(difference).max()), float((host-bottom).min()), dist(a, b)


def _supports(seed):
    rows = [(v.id, box.reshape(8, 3)) for v, box in lower_links._exterior_shapes(seed)]
    for v in relief.volumes():
        if v.bottom >= 1100 or not v.id.startswith(("wall:", "bank:")):
            continue
        a, b = map(np.asarray, v.bounds)
        ring = a[:2] + globe.CORNERS * (b[:2] - a[:2])
        world = lower_links._project(np.tile(ring, (2, 1)), np.repeat((a[2], b[2]), 4))
        rows.append((v.id, world))
    names, points = zip(*rows)
    points = np.asarray(points)
    return names, points, points.min(1), points.max(1)


def _cross(a, b):
    return a[..., 0]*b[..., 1] - a[..., 1]*b[..., 0]


def _clear_pavement(roads):
    closest = {"same": np.inf, "other": np.inf}
    pairs = 0
    for layer in roads.values():
        patches, names, stations = zip(*layer)
        quad, names, stations = np.concatenate(patches), np.concatenate(names), np.concatenate(stations)
        edge = np.roll(quad, -1, axis=1) - quad
        turns = _cross(edge, np.roll(edge, -1, axis=1))
        assert (turns > 0).all(), ("folded pavement", names[np.where(turns <= 0)[0][0]])
        low, high = quad.min(1), quad.max(1)
        a, b = np.triu_indices(len(quad), 1)
        same = names[a] == names[b]
        eligible = ~same | (stations[b] - stations[a] > 1)
        pairs += int(eligible.sum())
        near = eligible & ((high[a]+30 >= low[b]) & (high[b]+30 >= low[a])).all(1)
        a, b, same = a[near], b[near], same[near]
        if not len(a):
            continue
        p, q = quad[a, :, None], quad[b, None, :]
        u, v = edge[a, :, None], edge[b, None, :]
        delta = q - p
        s, t = _cross(u, delta), _cross(u, delta+v)
        f, g = _cross(v, -delta), _cross(v, u-delta)
        cut = ((s*t < 0) & (f*g < 0)).any((1, 2))
        contained = (s >= 0).all(1).any(1) | (f >= 0).all(2).any(1)

        def point_edge(offset, direction):
            fraction = np.clip((offset*direction).sum(-1)/(direction*direction).sum(-1), 0., 1.)
            return np.linalg.norm(offset - fraction[...,None]*direction, axis=-1).min((1, 2))

        gap = np.minimum(point_edge(delta, u), point_edge(-delta, v))
        blocked = np.flatnonzero(cut | contained | (gap < .001))
        assert not len(blocked), [(names[a[k]], stations[a[k]], names[b[k]], stations[b[k]]) for k in blocked[:8]]
        for group, mask in (("same", same), ("other", ~same)):
            closest[group] = min(closest[group], gap[mask].min(initial=np.inf))
    return pairs, closest


def check(raw, seed):
    source = {key: (np.asarray(point), level) for key, point, level in terraces.boundary(raw, seed)}
    links = lower_links._links(raw, seed)
    batch = list(lower_links.build(raw, seed))
    centres = dict((key, np.asarray(points)) for key, _, points in lower_links.centrelines(raw, seed))
    assert len(source) == 42 and len(links) == len(batch) == len(centres) == 43
    assert source.keys() <= centres.keys()
    graph = _connected()
    depths, lips, widths, lengths, slopes, posts = [], [], [], [], [], []
    lamps = 0
    pitches = Counter()
    verified = set()
    support_names, solids, low, high = _supports(seed)
    conflicts = []
    pavement = {}
    joints, interior, transverse = [], [], []
    for link, shape in zip(links, batch):
        assert link.ward in graph and link.ward[-1] == link.level
        assert np.array_equal(centres[link.key], link.centre)
        assert np.isfinite(shape.v).all() and np.isfinite(shape.uv).all()
        assert len(shape.f) == len(shape.m) and shape.uv.shape == (4*len(shape.f), 2)
        assert np.array_equal(np.arange(len(shape.f)//6)[:, None, None]*8 + lower_links.BOX[None],
                              shape.f.reshape(-1, 6, 4))
        world = shape.v.reshape(-1, 8, 3).astype(np.float64)
        near = ((world.max(1)[:, None] >= low) & (world.min(1)[:, None] <= high)).all(2)
        conflicts.extend((link.key, a, support_names[b]) for a, b in zip(*np.nonzero(near))
                         if _intersects(world[a], solids[b]))
        finish = np.asarray(shape.m)[5::6]
        road = world[finish == "express"]
        course = road[:, 4:]
        kerbs = world[finish == "edge"].reshape(len(road), 2, 8, 3)
        joins = np.linalg.norm(kerbs[:-1, :, (1,2,5,6)] - kerbs[1:, :, (0,3,4,7)], axis=-1)
        joints.append(joins.max())
        assert np.array_equal(course[:-1, (1,2)], course[1:, (0,3)]) and joins.max() < .001, link.key
        start_width, end_width = course[:, 3]-course[:, 0], course[:, 2]-course[:, 1]
        heading = globe._unit(course[:, 1] + course[:, 2] - course[:, 0] - course[:, 3])
        transverse.extend(np.linalg.norm(np.cross(start_width,heading),axis=1))
        transverse.extend(np.linalg.norm(np.cross(end_width,heading),axis=1))
        taper = end_width-start_width
        middle = np.clip(-(start_width*taper).sum(1) / np.maximum((taper*taper).sum(1), 1e-15), 0, 1)
        interior.extend(np.linalg.norm(start_width + middle[:, None]*taper, axis=1))
        pavement.setdefault(link.level, []).append((radial(course), np.repeat(link.key, len(road)), np.arange(len(road))))
        sides, _, _ = lower_links._section(link)
        widths.extend(np.linalg.norm(sides[:, 0] - sides[:, 1], axis=1))
        h = np.linalg.norm(link.centre-globe.CENTRE, axis=1) - globe.RADIUS
        step = np.linalg.norm(np.diff(link.centre, axis=0), axis=1)
        slopes.extend(abs(np.diff(h))/step)
        lengths.append(float(step.sum()))
        pitches[link.level] += 1
        a = _bearing(link.ends[0], road[0], 0)
        b = _bearing(link.ends[1], road[-1], 1)
        for gap, depth, width in (a, b):
            lips.append(gap)
            depths.append(depth)
            assert width > 17.8

        point, tier = source.get(link.key, (lower_links._extension()[1], 2))
        assert tier == link.level
        assert np.linalg.norm(link.centre - point, axis=1).min() < .01
        verified.add(link.key)
        if link.level == 2:
            assert step.sum() > 706 and len(link.posts) >= 3
        support_indices = np.flatnonzero(np.isclose(
            np.linalg.norm(world[:, :4] - globe.CENTRE, axis=2).mean(1),
            globe.RADIUS + lower_links.FOUNDATION, atol=.008, rtol=0))
        assert len(support_indices) == len(link.posts)
        posts.append(len(support_indices))
        for i, (station, _foot) in zip(support_indices, link.posts):
            assert _intersects(world[i], world[i+1]), (link.key, "post head")
            assert any(_intersects(world[i+1], road[a]) for a in range(max(0, station-1), min(len(road), station+1))), link.key
        fixtures = np.flatnonzero(np.isin(finish, ("service", "amber", "cyan")))
        for i in fixtures:
            if finish[i-1] == "metal":
                assert finish[i-2]=="edge" and _intersects(world[i-1],world[i-2]),(link.key,"lamp post")
            else:
                assert finish[i-1]=="edge"
            assert _intersects(world[i], world[i-1]), (link.key, "kerb lamp")
        lamps += len(fixtures)
    assert [pitches[i] for i in range(3)] == [24, 18, 1]
    assert verified == centres.keys()
    assert not conflicts, conflicts[:10]
    assert min(widths) > 18.8 and max(widths) < 19.3 and max(slopes) < .11
    pairs, nearest = _clear_pavement(pavement)
    assert min(interior) > 18.995 and min(transverse) > 18.995
    return dict(checked_span_pairs=pairs, min_self_gap_chart_m=round(float(nearest["same"]),3),
                min_route_gap_chart_m=round(float(nearest["other"]),3), max_kerb_gap_m=round(float(max(joints)),5),
                min_transverse_width_m=round(float(min(transverse)),3), min_interior_width_m=round(float(min(interior)),3), links=len(links), levels=dict(pitches), shore_contacts=len(links)*2, piers=sum(posts),
                mounted_fixtures=lamps, faces=sum(len(shape.f) for shape in batch),
                min_clear_width_m=round(float(min(widths)), 3), max_gradient=round(float(max(slopes)), 5),
                min_seating_m=round(float(min(depths)), 4), max_lip_m=round(float(max(lips)), 4),
                lengths_m=[round(float(min(lengths)), 2), round(float(max(lengths)), 2)],
                checked_external_supports=len(support_names), third_level_span_m=round(float(next(length for link, length in zip(links, lengths)
                                                    if link.level == 2)), 2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=1979)
    p.add_argument("--width", type=int, default=4096)
    args = p.parse_args()
    print(json.dumps(check(atlas(args.seed, args.width), args.seed), indent=2))
