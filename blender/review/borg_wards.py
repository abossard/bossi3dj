"""Check elevated street connections on the projected production geometry without Blender."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1] / "scenes"))
from synth_borg import roofscape, wards, supports
from synth_borg.architecture import Batch, build_block
from synth_borg.fabric import RADIUS
from borg_supports import _project, _intersects, _skin


def radial(points):
    p = points + (0, 0, RADIUS)
    return p[..., :2] * (RADIUS / p[..., 2:])


def hit(triangles, samples):
    """Cast radial rays through samples on the tangent chart. Return hit heights in metres."""
    vertices = triangles + (0, 0, RADIUS)
    chart = radial(triangles)
    a, b, c = chart.transpose(1, 0, 2)
    ab, ac = b - a, c - a
    q = samples[:, None] - a
    determinant = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = (q[:, :, 0] * ac[:, 1] - q[:, :, 1] * ac[:, 0]) / determinant
        v = (ab[:, 0] * q[:, :, 1] - ab[:, 1] * q[:, :, 0]) / determinant
        z = vertices[:, :, 2]
        reciprocal = (1-u-v) / z[:, 0] + u / z[:, 1] + v / z[:, 2]
        length = np.sqrt(1 + (samples**2).sum(1) / RADIUS**2)
        height = length[:, None] / reciprocal - RADIUS
        valid = (u >= -1e-7) & (v >= -1e-7) & (u+v <= 1+1e-7)
    return np.where(valid, height, -np.inf).max(axis=1)


def surface(quads, samples, bottom=False):
    primary = quads[:, ((0,1,2), (0,2,3))].reshape(-1, 3, 3)
    second = quads[:, ((0,1,3), (1,2,3))].reshape(-1, 3, 3)
    a, b = hit(primary, samples), hit(second, samples)
    if bottom:
        return np.where(np.isfinite(a) & np.isfinite(b), np.maximum(a, b), np.inf)
    return np.minimum(a, b)


def geometry(label, batch):
    points = _project(batch.v)
    return [(p, points[p.key:p.key+len(p.v)]) for p in supports._parts(label, batch)]


def decks():
    result, cores = {}, {}
    for key, ward in wards.wards().items():
        batch = Batch()
        roofscape.bank(batch, ward)
        solids = geometry("bank", batch)
        tiles = [v for p,v in solids if p.material == "deck" and abs(p.bounds[5]-ward.lid.top) < 1e-4]
        assert len(tiles) >= 9, (key, len(tiles))
        result[key] = np.asarray(tiles)
        ties = [v for p,v in solids[2:] if p.material == "hull" and p.bounds[5] >= ward.lid.top-5
                and p.bounds[2] < ward.lid.top-1.7]
        cores[key] = (solids[0][1], solids[1][1], ties)
    return result, cores


def bearings(lids):
    failed, contacts, steps, spreads = [], [], [], []
    seams = 0
    for edge, span in wards.crossings().items():
        batch = Batch()
        roofscape.walk(batch, edge, span)
        parts = geometry("walk", batch)
        axis = int(edge[0][0] == edge[1][0])
        arch = [(p,v) for p,v in parts if p.material in ("tower", "industrial", "hull")]
        for (_,first), (_,second) in zip(arch, arch[1:]):
            seams += 1
            if not _intersects(first, second):
                failed.append(("seam", span.id))
        for side, (p, v) in enumerate((arch[0], arch[-1])):
            key = edge[side]
            xy = p.v[:4, :2]
            far = (xy[:,axis] == xy[:,axis].max()) == bool(side)
            order = np.argsort(xy[:,1-axis])
            outer, inner = order[far[order]], order[~far[order]]
            ends = radial(v[outer+4]) * .95 + radial(v[inner+4]) * .05
            samples = np.linspace(ends[0], ends[1], 11)[1:-1]
            lid = lids[key]
            top = surface(lid[:, 4:], samples)
            floor = surface(lid[:, :4], samples, True)
            upper = surface(v[None, 4:], samples)
            lower = surface(v[None, :4], samples, True)
            depth = np.minimum(top, upper) - np.maximum(floor, lower)
            loading = np.flatnonzero(depth > .1)
            if not len(loading) or loading[-1] - loading[0] < 4:
                failed.append((span.id, side, loading.tolist()))
            if len(loading):
                sites = np.column_stack((samples[loading], np.full(len(loading), RADIUS)))
                sites *= ((RADIUS + top[loading]) / np.linalg.norm(sites, axis=1))[:, None]
                spreads.append(np.linalg.norm(sites[-1] - sites[0]))
                steps.extend(abs(top[loading] - upper[loading]))
            contacts.append(depth)
    measured = np.asarray(contacts)
    valid = measured[np.isfinite(measured)]
    return dict(walks=len(contacts)//2, ends=len(contacts), samples=measured.size,
                missed=int((measured < .1).sum()), seams=seams, min_span_m=float(min(spreads)),
                min_overlap_m=float(valid.min()), max_overlap_m=float(valid.max()), max_lip_m=float(max(steps)),
                failures=len(failed), examples=failed[:6])


def tile_bearings(tiles, lip):
    """Compare the two cap fans at nine separated points per tile."""
    u, v = np.meshgrid((.08, .5, .92), (.08, .5, .92))
    weight = np.column_stack((((1-u)*(1-v)).ravel(), (u*(1-v)).ravel(), (u*v).ravel(), ((1-u)*v).ravel()))
    chart = (weight @ radial(tiles[:, :4])).reshape(-1, 2)
    top = []
    for reverse in (False, True):
        indices = _skin(len(lip), reverse)
        cap = indices[(indices >= len(lip)//2).all(1)]
        top.append(hit(lip[cap], chart))
    low = surface(tiles[:, :4], chart, True)
    return (np.minimum(*top) - low).reshape(len(tiles), -1)


def support_paths(lids, cores):
    failed, side_only, samples = [], [], []
    tied = 0
    for key, (base, lip, ties) in cores.items():
        i, j, k = key
        if not _intersects(base, lip):
            failed.append(("core", key))
        if k:
            if not any(_intersects(base, tile) for tile in lids[i,j,k-1]):
                failed.append(("storey", key))
        else:
            radii = np.linalg.norm(base + (0,0,RADIUS), axis=1) - RADIUS
            if not (radii.min() < -9 and radii.max() > 0):
                failed.append(("ground", key))
        tiles = lids[key]
        depths = tile_bearings(tiles, lip)
        samples.extend(depths.max(axis=1))
        loose = {i for i in range(len(tiles)) if depths[i].max() <= 0 and not _intersects(lip, tiles[i])}
        for i in list(loose):
            if any(_intersects(tie, tiles[i]) and (_intersects(tie, lip) or _intersects(tie, base)) for tie in ties):
                tied += 1
                loose.remove(i)
        while loose:
            n = len(loose)
            for i in list(loose):
                for j in range(len(tiles)):
                    if j in loose:
                        continue
                    shared = np.abs(tiles[i][:, None] - tiles[j]).max(2) < .001
                    if shared.any(axis=1).sum() >= 4:
                        gap = -float(depths[i].max())
                        side_only.append((key, i, round(gap, 4) if np.isfinite(gap) else None))
                        loose.remove(i)
                        break
            if n == len(loose):
                failed.append(("floating tiles", key, sorted(loose)))
                break
    side_only.sort(key=lambda row: -(row[2] if row[2] is not None else 1e6))
    finite = np.asarray(samples)[np.isfinite(samples)]
    return dict(cores=len(cores), tiles=len(samples), tied=tied, side_only=len(side_only), gaps=side_only[:8],
                outside_chart=len(samples)-len(finite), min_bearing_m=float(finite.min()),
                failures=len(failed), examples=failed[:6])


def frontages(lids):
    unsupported, loose, one_sided = [], [], []
    depths = []
    plots = 0
    for cell, lots in wards.plots().items():
        for lot in lots:
            key = (*cell, wards.HEIGHTS.index(lot["position"][2]))
            host = lids[key]
            batch = Batch()
            build_block(batch, lot)
            supports._footings({"District.ward":batch})
            solids = geometry("frontage", batch)
            plots += 1
            roots = []
            bases = []
            for i,(part, points) in enumerate(solids):
                if part.bounds[2] < lot["position"][2] - .28:
                    roots.append(i)
                    bases.append(points[:len(points)//2])
            vertices = np.vstack(bases)
            h = np.linalg.norm(vertices + (0,0,RADIUS), axis=1) - RADIUS
            gap = surface(host[:, 4:], radial(vertices)) - h
            start = 0
            good = []
            for i, points in zip(roots, bases):
                depths.append(float(gap[start:start+len(points)].max()))
                start += len(points)
                if depths[-1] > 0 or any(_intersects(tile, solids[i][1]) for tile in host):
                    good.append(i)
                else:
                    unsupported.append((lot["id"], i, depths[-1]))
            open_set = set(range(len(solids))) - set(good)
            while good:
                i = good.pop()
                for j in list(open_set):
                    if _intersects(solids[i][1], solids[j][1]):
                        open_set.remove(j)
                        good.append(j)
            if open_set:
                loose.append((lot["id"], sorted(open_set)))
            for n in (1, 2):
                if not _intersects(solids[n][1], solids[3][1]):
                    one_sided.append((lot["id"], n))
    return dict(plots=plots, feet=len(depths), arch_ends=plots*2, min_bite_m=min(depths), max_bite_m=max(depths),
                failed=len(unsupported), isolated=len(loose), missing_cheek=len(one_sided),
                unsupported=unsupported[:8], loose=loose[:8], one_sided=one_sided[:8])


def reachability():
    bank = wards.wards()
    expected = defaultdict(set)
    for a, b in wards.crossings():
        assert a[2] == b[2] and bank[a].lid.top == bank[b].lid.top
        expected[a].add(b)
        expected[b].add(a)
    heights = Counter()
    for (i, j, k), item in bank.items():
        assert item.lid.top == wards.HEIGHTS[k] and item.base.top > item.lid.bottom
        heights[item.lid.top] += 1
        if k:
            down = i, j, k-1
            assert down in bank and bank[down].lid.top > item.base.bottom
            expected[item.key].add(down)
            expected[down].add(item.key)
    assert len(heights) == len(wards.HEIGHTS)
    graph = wards.neighbours()
    assert all(set(graph[k]) == expected[k] for k in bank)
    pending = [wards.EXCHANGE]
    visited = set(pending)
    while pending:
        for q in graph[pending.pop()]:
            if q not in visited:
                visited.add(q)
                pending.append(q)
    assert visited == bank.keys()
    return dict(connected=len(visited), levels=heights, vertical=sum(k > 0 for _, _, k in bank))


def check():
    graph = reachability()
    lids, cores = decks()
    walks = bearings(lids)
    banks = support_paths(lids, cores)
    plots = frontages(lids)
    ok = not (walks["failures"] or banks["failures"] or banks["side_only"] or
              plots["failed"] or plots["isolated"] or plots["missing_cheek"])
    return dict(graph=graph, walks=walks, banks=banks, frontages=plots, passed=ok)


if __name__ == "__main__":
    report = check()
    print(json.dumps(report, indent=2, allow_nan=False))
    sys.exit(0 if report["passed"] else 1)
