"""Static contact paths in survey metres, before the street warp."""

from collections import Counter, defaultdict
from math import ceil, copysign, dist, floor, hypot

import numpy as np

from .fabric import project, unproject
from .traffic import BLOCK
from .section import DECK


CELL = 48
EPS = 1e-6
BASIS = np.eye(3)
SHELL = -7.


def _ground(x, y):
    return DECK if max(abs(x), abs(y)) <= 2016 else SHELL


class _Part:
    __slots__ = "label", "key", "material", "v", "box", "bounds", "geometry"

    def __init__(self, label, key, material, points):
        self.label, self.key, self.material = label, key, material
        self.v = points
        low, high = points.min(axis=0), points.max(axis=0)
        self.bounds = (*low.tolist(), *high.tolist())
        self.box = len(points) == 8 and ((points == low) | (points == high)).all()
        self.geometry = None

    def axes(self):
        if self.box:
            return BASIS, BASIS
        if self.geometry is None:
            if len(self.v) == 4:
                edges = np.roll(self.v, -1, axis=0) - self.v
                normal = np.cross(edges[0], edges[1])
                self.geometry = np.vstack((normal, np.cross(edges, normal))), edges
                return self.geometry
            n = len(self.v) // 2
            bottom, top = self.v[:n], self.v[n:]
            e = np.roll(bottom, -1, axis=0) - bottom
            up = top - bottom
            caps = np.cross((e[0], top[1] - top[0]), (e[1], top[2] - top[1]))
            normals = np.concatenate((caps, np.cross(e, up)))
            edges = np.concatenate((e, up, np.roll(top, -1, axis=0) - top))
            self.geometry = normals, edges
        return self.geometry


def _parts(label, batch):
    points = np.asarray(batch.v, dtype=np.float64)
    start = stop = face = 0
    for i, polygon in enumerate(batch.f):
        if i and min(polygon) >= stop:
            yield from _pieces(label, start, batch.m[face], points[start:stop])
            start, face = stop, i
        stop = max(stop, max(polygon) + 1)
    if stop:
        yield from _pieces(label, start, batch.m[face], points[start:stop])


def _pieces(label, key, material, v):
    """Split the non-convex Exchange rings and canopy along their profile seams."""
    if len(v) > 40 and label == "Exchange":
        for i in range(0, len(v) - 6, 6):
            yield _Part(label, key, material, v[i:i + 12])
    elif label == "Exchange" and len(v) == 16 and (v[:8, 0] == v[0, 0]).all():
        for i in range(3):
            face = [i, i + 1, 6 - i, 7 - i]
            yield _Part(label, key, material, v[face + [j + 8 for j in face]])
    else:
        yield _Part(label, key, material, v)


def _overlap(a, b):
    return (a[0] <= b[3] + EPS and b[0] <= a[3] + EPS and a[1] <= b[4] + EPS and b[1] <= a[4] + EPS
            and a[2] <= b[5] + EPS and b[2] <= a[5] + EPS)


def _contact(a, b):
    if a.box and b.box:
        return True
    av, bv = a.v, b.v
    n, m = len(av) // 2, len(bv) // 2
    if (np.array_equal(av[:n, :2], av[n:, :2]) and np.array_equal(bv[:m, :2], bv[m:, :2])
            and np.ptp(av[:n, 2]) == np.ptp(av[n:, 2]) == np.ptp(bv[:m, 2]) == np.ptp(bv[m:, 2]) == 0):
        for obj, ring in ((a, av[:n, :2]), (b, bv[:m, :2])):
            if obj.box:
                continue
            edges = np.roll(ring, -1, axis=0) - ring
            axes = np.stack((-edges[:, 1], edges[:, 0]))
            p, q = av[:n, :2] @ axes, bv[:m, :2] @ axes
            if (p.min(0) > q.max(0) + EPS).any() or (q.min(0) > p.max(0) + EPS).any():
                return False
        return True
    an, ae = a.axes()
    bn, be = b.axes()
    axes = np.concatenate((an, bn, np.cross(ae[:, None], be).reshape(-1, 3))).T
    p, q = av @ axes, bv @ axes
    return not ((p.min(0) > q.max(0) + EPS).any() or (q.min(0) > p.max(0) + EPS).any())


def _cells(bounds, extra=0):
    x, y, _, u, v, _ = bounds
    for i in range(floor((x - extra - EPS) / CELL), floor((u + extra + EPS) / CELL) + 1):
        for j in range(floor((y - extra - EPS) / CELL), floor((v + extra + EPS) / CELL) + 1):
            yield i, j


def _inspect(batches):
    """Group solids that touch. Root zero is ground. One ring may have many convex sectors."""
    parts = []
    grid = defaultdict(list)
    parent = [0]

    def root(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    for label, batch in batches.items():
        previous = -1
        for item in _parts(label, batch):
            n = len(parent)
            parts.append(item)
            x, y, z, u, v, _ = item.bounds
            parent.append(0 if z <= _ground((x + u) / 2, (y + v) / 2) + EPS else n)
            if previous == item.key:
                parent[n] = root(n - 1)
            previous = item.key
            if item.material == "street" and len(item.v) == 4 and parent[n] == 0:
                continue
            picked = set()
            for cell in _cells(item.bounds):
                for p in grid[cell]:
                    if p in picked or not _overlap(parts[p - 1].bounds, item.bounds):
                        continue
                    picked.add(p)
                    a, b = root(n), root(p)
                    if a != b and _contact(parts[p - 1], item):
                        parent[max(a, b)] = min(a, b)
                grid[cell].append(n)
    groups = defaultdict(list)
    for n, item in enumerate(parts, 1):
        groups[root(n)].append(item)
    grounded = groups.pop(0, [])
    return grounded, list(groups.values())


def audit(batches):
    """Report static pieces without a contact path to grade, grouped by owner."""
    grounded, groups = _inspect(batches)
    orphaned = sum(map(len, groups))
    return dict(pieces=len(grounded) + orphaned, grounded=len(grounded), unsupported=orphaned,
                clusters=len(groups), labels=dict(Counter(g[0].label for g in groups)),
                examples=[(g[0].label, g[0].material, g[0].bounds) for g in groups[:12]])


def _footings(batches):
    towers = defaultdict(list)
    count = 0
    for label, batch in batches.items():
        if label == "Street":
            continue
        for item in _parts(label, batch):
            x, y, z, u, v, h = item.bounds
            ground = _ground(max(abs(x), abs(u)), max(abs(y), abs(v)))
            post = label == "Access" and item.material == "iron" and z == .62
            tier = label.startswith("District") and item.material in ("tower", "industrial", "roof") and z > .2
            if ground < z and (z <= .2 or post or tier) and len(item.v) >= 8:
                n = len(item.v) // 2
                if (item.v[:n, 2] == z).all() and (item.v[n:, 2] == h).all():
                    bottom = z - .5 if tier else ground - (2.5 if ground == SHELL else .28)
                    for i in range(item.key, item.key + n):
                        batch.v[i] = (*batch.v[i][:2], bottom)
                    count += 1
            if label.startswith("District") and min(u - x, v - y) > 11 and h - z > 7:
                for cell in _cells(item.bounds):
                    towers[cell].append(item)
    return count, towers


def _bearing(towers, x, y, level):
    support = -.6
    for part in towers.get((floor(x / CELL), floor(y / CELL)), ()):
        a, b, z, c, d, top = part.bounds
        if z >= level or top <= support or not (a < x < c and b < y < d):
            continue
        poly = part.v[len(part.v)//2:, :2]
        edges = np.roll(poly, -1, axis=0) - poly
        if (edges[:, 0] * (y - poly[:, 1]) - edges[:, 1] * (x - poly[:, 0]) >= 0).all():
            support = max(support, min(top, level) - 2)
    return support


def _pier(b, towers, x, y, level, width):
    bottom = _bearing(towers, x, y, level)
    span = level - bottom
    b.box("industrial", x, y, bottom, width * 1.15, width, span, cut=.24, taper=.79)
    if span > 9:
        b.box("hull", x, y, bottom, width * 1.35, width * 1.2, 3.2, cut=.27)
    b.box("iron", x, y, level - 1, width * 1.3, width * 1.21, 2.4, cut=.21)


def _bridges(b, towers):
    decks = set()
    for part in _parts("Access", b):
        x, y, z, u, v, h = part.bounds
        if part.material == "hull" and abs(v - y - 16) < EPS and abs(h - z - 6) < EPS:
            decks.add((round((x + u) / (2 * BLOCK)) * BLOCK, (y + v) / 2, z))
    for x, y, h in sorted(decks):
        for side in (-1, 1):
            anchor = x + 66 * side
            _pier(b, towers, anchor, y, h - 1, 12)
            b.box("black", anchor, y, h - 1.5, 21, 16, 2.4, cut=.15)
            for offset in (-5, 5):
                b.beam("iron", (anchor, y + offset, h - 18), (x + side * 46, y + offset, h), 2.1)
                b.box("hull", x + side * 65, y + offset, h + 5, 8, 2.4, 2.6)
            for facing in (-1, 1):
                b.box("edge", anchor, y + 8*facing, h - 1.1, 14, .72, 1.4, cut=.17)
                for dx in (-5, 0, 5):
                    b.box("amber", anchor+dx, y + 8.37*facing, h - .74, .88, .11, .48)
    return len(decks)


def _inset(value):
    delta = value - BLOCK * round(value / BLOCK)
    return value + copysign(max(0, 55 - abs(delta)), delta)


def _freight(b, towers):
    spans = defaultdict(list)
    for part in _parts("Freight loop", b):
        if part.material == "hull":
            p, q = part.v[:4].mean(0), part.v[4:].mean(0)
            radius = round(hypot(p[0]-120, p[1]+120))
            spans[radius].append((tuple(p.tolist()), tuple(q.tolist())))
    for points in spans.values():
        count = ceil(len(points) / 8)
        supports = {round(k * len(points) / count) for k in range(count + 1)}
        for i, (x, y, z) in enumerate([pair[0] for pair in points] + [points[-1][1]]):
            if i % 4 == 0:
                dx, dy = (x - 120), (y + 120)
                scale = 1 - 4.8 / hypot(dx, dy)
                b.beam("iron", (x, y, z), (120 + dx * scale, -120 + dy * scale, z), 1.4)
            if i not in supports:
                continue
            a, c = _inset(x), _inset(y)
            _pier(b, towers, a, c, z - 12, 10)
            b.beam("hull", (a, c, z-12), (x, y, z-2.8), 4.4)
            b.beam("iron", (a, c, z-17), (x, y, z-3.8), 1.75)
    for x in (-180, -63):
        b.box("iron", x, -44.65, 18.7, 1.65, 8.5, 4.4)
    start = np.array(project(-105, -138, 215))
    end = np.array(project(124, 113, 215))
    for t in (0, .28, .72, 1):
        x, y, z = unproject(start + t * (end - start))
        a, c = _inset(x), _inset(y)
        _pier(b, towers, a, c, 205, 8)
        b.beam("iron", (a, c, 205), (x, y, z), 3.2)
        b.box("hull", x, y, z - 3, 5.6, 5.6, 6.2, cut=.28)


def _exchange(b):
    b.drum("industrial", 131, -139, -.6, 25.4, 73, sides=12, taper=.82)
    for x in (88.1, 151.9):
        b.box("industrial", x, -64.9, -.6, 13, 15, 3.8, cut=.3)
        b.beam("hull", (x, -65, 48), (x, -41, 74.9), 3.2)
        b.box("iron", x, -52, 72, 7.25, 24, 3.04, cut=.3)


def _inside(item, target):
    x, y, z, u, v, h = item.bounds
    p = np.clip(target, (x, y, z), (u, v, h))
    centre = item.v.mean(axis=0)
    delta = p - centre
    t = 1.
    if not item.box:
        axes = item.axes()[0].T
        speed = delta @ axes
        with np.errstate(divide="ignore", invalid="ignore"):
            projected = (item.v - centre) @ axes
            distance = np.where(speed > 0, projected.max(0), projected.min(0))
            t = min(t, np.where(abs(speed) > EPS, distance / speed, 1).min())
    return centre + delta * t * .965


def _mount(batch, point, hosts, width, span):
    x, y, z = point
    nearest = None
    for key in _cells((x, y, z, x, y, z), span):
        for part in hosts.get(key, ()):
            a, b, c, d, e, f = part.bounds
            if max(a - x, x - d, b - y, y - e, c - z, z - f) >= span:
                continue
            if width > .45 and min(d-a, e-b) < 2:
                continue
            hit = _inside(part, point)
            length = dist(point, hit)
            if length < span:
                span, nearest = length, hit
    if nearest is None:
        return False
    batch.beam("iron", tuple(point), tuple(nearest), width)
    return True


def _mounts(batches, grounded, groups):
    hosts = defaultdict(list)
    for item in grounded:
        if item.label != "Street":
            for cell in _cells(item.bounds):
                hosts[cell].append(item)
    failed = []
    for group in groups:
        item = group[0]
        x, y, z, u, v, h = item.bounds
        cx, cy = (x + u) / 2, (y + v) / 2
        b = batches[item.label]
        if item.material == "black" and h - z > 12:
            for offset in (0.21, 0.79):
                point = (cx, cy, z + (h - z) * offset)
                if not _mount(b, point, hosts, .8, 28):
                    failed.append(item.bounds)
        elif item.label == "Exchange" and len(group) > 5:
            for wedge in group[::4]:
                if not _mount(b, wedge.v.mean(0), hosts, .14, 3):
                    failed.append(wedge.bounds)
        elif item.material == "glass":
            for offset in (0.24, 0.76):
                if not _mount(b, (x + offset * (u-x), cy, (z+h)/2), hosts, .55, 6):
                    failed.append(item.bounds)
        else:
            width = .68 if item.material == "roof" else .09
            if not _mount(b, item.v.mean(0), hosts, width, 15):
                failed.append(item.bounds)
    return failed


def brace(batches):
    """Lower unseated bases and add bearings and mounts to the raw static batches in place."""
    count, towers = _footings(batches)
    decks = _bridges(batches["Access"], towers) if "Access" in batches else 0
    if "Freight loop" in batches:
        _freight(batches["Freight loop"], towers)
    if "Exchange" in batches:
        _exchange(batches["Exchange"])
    grounded, groups = _inspect(batches)
    failed = _mounts(batches, grounded, groups)
    return dict(footings=count, bridges=decks, groups=len(groups), failed=failed)
