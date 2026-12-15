"""Founded avenues between the local wards and the outer lower terraces."""

from dataclasses import dataclass
from functools import lru_cache
from heapq import heappop, heappush

import numpy as np

from . import globe, relief, roofscape, section, terraces, wards
from .architecture import Batch
from .fabric import RADIUS
from .layout import plane, survey


WIDTH = 19.
FOUNDATION = -7.
INSERT = 13.
BUFFER = 11.
NORMALS = np.array(((-1, 0), (1, 0), (0, -1), (0, 1)), dtype=float)
BOX = np.array(((3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5),
                (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)), dtype=np.int32)


@dataclass(slots=True)
class _Link:
    key: str
    level: int
    ward: tuple
    xy: np.ndarray
    centre: np.ndarray
    ends: tuple
    posts: tuple


def _chart(points):
    p = np.asarray(points) - globe.CENTRE
    return p[..., :2] * (RADIUS / p[..., 2, None])


def _survey(points):
    return np.stack(survey(*np.moveaxis(_chart(points), -1, 0)), axis=-1)


def _project(points, elevation):
    xy = np.stack(plane(*np.moveaxis(points, -1, 0)), axis=-1)
    rays = np.concatenate((xy, np.full((*xy.shape[:-1], 1), RADIUS)), axis=-1)
    return globe._unit(rays) * (RADIUS + np.asarray(elevation)[..., None]) + globe.CENTRE


@lru_cache(maxsize=None)
def _inner(key):
    model = Batch()
    roofscape.bank(model, wards.wards()[key])
    points = np.asarray(model.v)
    world = _project(points[:, :2], points[:, 2])
    deck = [face for face, mat in zip(model.f, model.m) if mat == "express"]
    return world[np.asarray(deck)]


@lru_cache(maxsize=None)
def _outer(key):
    _, cell, tier, edge = key.split(":")
    x, y = map(int, cell.split(","))
    height = terraces.LEVELS[int(tier)]
    edge = int(edge)
    corners, count, _, age, neighbours = terraces._cells(0, np.array([x]), np.array([y]))
    assert count[0] > int(tier)
    low, high = terraces._plate(neighbours, int(tier) + 1, age)
    slab = terraces._boxes(corners, low, high, np.array([height-terraces.SLAB]), np.array([height]), .93)
    top = slab[0, 1]
    points = _survey(top)
    tangent = globe._unit(points[(edge+1) % 4] - points[edge])
    normal = np.array((-tangent[1], tangent[0]))
    return top[None], normal


def _height(quads, xy):
    """Take the lower of the hits from Blender's two possible quad diagonals."""
    plane_xy = np.stack(plane(*xy.T), axis=1)
    rays = globe._unit(np.column_stack((plane_xy, np.full(len(xy), RADIUS))))
    both = []
    for triangles in (((0, 1, 2), (0, 2, 3)), ((0, 1, 3), (1, 2, 3))):
        frame = (quads[:, triangles] - globe.CENTRE).reshape(-1, 3, 3)
        a, b, c = frame.transpose(1, 0, 2)
        n = np.cross(b-a, c-a)
        denominator = rays @ n.T
        with np.errstate(invalid="ignore", divide="ignore"):
            span = np.einsum("ij,ij->i", a, n) / denominator
        point = rays[:, None] * span[:, :, None]
        da, db, dc = point - a, point - b, point - c
        valid = ((np.einsum("ijk,jk->ij", np.cross(b-a, da), n) >= -1e-3) &
                 (np.einsum("ijk,jk->ij", np.cross(c-b, db), n) >= -1e-3) &
                 (np.einsum("ijk,jk->ij", np.cross(a-c, dc), n) >= -1e-3) & (span > 0))
        both.append(np.where(valid, span - RADIUS, -np.inf).max(1))
    return np.minimum(*both)


@lru_cache(maxsize=2)
def _exterior_shapes(seed):
    result = []
    for batch in terraces.upper_build(np.zeros((16, 32, 4), dtype=np.float32), seed):
        if not batch.name.startswith("Upper.zenith."):
            break
        points = batch.v.astype(float)
        starts = np.flatnonzero(abs(np.linalg.norm(points - globe.CENTRE, axis=1) - RADIUS - terraces.FOUNDATION) < .004)
        for group in np.split(starts, np.flatnonzero(np.diff(starts) > 1) + 1):
            if len(group) != 4 or group[-1] + 17 > len(points):
                continue
            shell = points[group[0]:group[0] + 20].reshape(5, 4, 3)
            xy = _survey(shell)
            distance = np.linalg.norm(xy[0].mean(0))
            if not 3450 < distance < 6100:
                continue
            z = np.linalg.norm(shell - globe.CENTRE, axis=2) - RADIUS
            for i in range(4):
                lo = xy[i:i+2].min((0, 1))
                hi = xy[i:i+2].max((0, 1))
                a, b = (lo + hi) / 2
                w, d = hi - lo
                name = f"exterior:{batch.name}:{group[0]}:{i}"
                volume = section.Volume(name, a, b, z[i].min(), w, d, z[i+1].max())
                result.append((volume, shell[i:i+2]))
    return tuple(result)


def _root_sections(height, seed):
    polygons = []
    for volume, shell in _exterior_shapes(seed):
        if volume.bottom > height + 3 or volume.top < height - 14:
            continue
        f = np.clip((height - volume.bottom) / (volume.top - volume.bottom), 0, 1)
        polygons.append(_survey(shell[0] * (1-f) + shell[1] * f))
    return np.asarray(polygons).reshape(-1, 4, 2)


@lru_cache(maxsize=2)
def _obstacles(seed=1979):
    volumes = (*wards.volumes(), *section.towers().values(), *section.spans(), *relief.volumes(),
               *(v for v, _ in _exterior_shapes(seed)))
    bounds = np.array([v.bounds for v in volumes])
    return volumes, bounds


def _outer_bounds(level):
    x, y = np.meshgrid(np.arange(globe.CELLS), np.arange(globe.CELLS))
    x, y = x.ravel(), y.ravel()
    corners, count, _, age, neighbours = terraces._cells(0, x, y)
    use = count > level
    low, high = terraces._plate(neighbours[use], level+1, age[use])
    h = np.full(len(low), terraces.LEVELS[level])
    slabs = terraces._boxes(corners[use], low, high, h-terraces.SLAB, h, .93)
    surveyed = _survey(slabs[:, 1])
    middle = surveyed.mean(1)
    useful = np.linalg.norm(middle, axis=1) < 6600
    return surveyed[useful], list(zip(x[use][useful], y[use][useful]))


def _avoid(points, rectangles, margin):
    if len(rectangles) == 0:
        return True
    low, high = rectangles[:, 0] - margin, rectangles[:, 1] + margin
    relevant = np.all((high >= points.min(0)) & (low <= points.max(0)), axis=1)
    low, high = low[relevant], high[relevant]
    if not len(low):
        return True
    start = points[:-1, None]
    direction = points[1:, None] - start
    no_step = abs(direction) < 1e-9
    outside = ((start < low) | (start > high)) & no_step
    direction = np.where(no_step, 1, direction)
    p, q = (low - start) / direction, (high - start) / direction
    first = np.where(no_step, -np.inf, np.minimum(p, q)).max(2)
    last = np.where(no_step, np.inf, np.maximum(p, q)).min(2)
    hits = (np.maximum(first, 0) <= np.minimum(last, 1)) & ~outside.any(2)
    return not hits.any()


def _avoid_shelves(points, polygons, margin=9.):
    if not len(polygons):
        return True
    lo, hi = polygons.min(1), polygons.max(1)
    near = ((hi + margin >= points.min(0)) & (lo - margin <= points.max(0))).all(1)
    polys = polygons[near]
    edge = np.roll(polys, -1, axis=1) - polys
    normals = globe._unit(np.stack((-edge[..., 1], edge[..., 0]), axis=-1))
    base = np.einsum("nfij,fij->nfi", points[:-1, None, None] - polys[None], normals) + margin
    step = np.einsum("nj,fij->nfi", np.diff(points, axis=0), normals)
    stationary = abs(step) < 1e-8
    t = -base / np.where(stationary, 1, step)
    enter = np.where(step > 1e-8, t, -np.inf).max(2)
    leave = np.where(step < -1e-8, t, np.inf).min(2)
    clear = (stationary & (base < 0)).any(2) | (np.maximum(enter, 0) > np.minimum(leave, 1))
    return bool(clear.all())


def _bezier(a, ta, b, tb, distance, bend, steps):
    t = np.linspace(0, 1, steps)[:, None]
    u = 1 - t
    p, q = a + ta * distance * bend, b - tb * distance * bend
    return (u ** 3) * a + (3*u*u*t) * p + (3*u*t*t) * q + t**3 * b


def _road_sides(centre):
    up = globe._unit(centre - globe.CENTRE)
    steps = np.diff(centre, axis=0)
    start = globe._unit(np.cross(up[:-1], steps))
    end = globe._unit(np.cross(up[1:], steps))
    across = globe._unit(np.vstack((start[0], end[:-1] + start[1:], end[-1])))
    # A miter keeps each kerb a half road width from both adjoining centre lines.
    cosine = np.r_[1., np.einsum("ij,ij->i", end[:-1], across[1:-1]), 1.]
    half = (WIDTH / 2) / np.maximum(.001, cosine)
    h = np.linalg.norm(centre - globe.CENTRE, axis=1) - RADIUS
    sides = _radial(centre[:, None] + across[:, None] * half[:, None, None] * np.array((-1., 1.))[None, :, None], h[:, None])
    return sides, up, across


def _footprint(sides):
    sides = _chart(sides)
    return np.stack((sides[:-1, 0], sides[1:, 0], sides[1:, 1], sides[:-1, 1]), axis=1)


def _separate(road, other, same=False):
    """Test convex pavement panels on all separating axes in the projected chart."""
    if not len(other):
        return True
    lo, hi = road.min(1), road.max(1)
    low, high = other.min(1), other.max(1)
    candidates = ((hi[:, None] + .15 >= low) & (lo[:, None] - .15 <= high)).all(2)
    if same:
        candidates = np.triu(candidates, k=2)
    a, b = np.where(candidates)
    if not len(a):
        return True
    first, second = road[a], other[b]
    edges = np.concatenate((np.roll(first,-1,axis=1)-first, np.roll(second,-1,axis=1)-second),axis=1)
    normals = globe._unit(np.stack((-edges[...,1], edges[...,0]), axis=-1))
    p = np.einsum('pij,pkj->pik',first,normals)
    q = np.einsum('pij,pkj->pik',second,normals)
    return ((p.max(1) + .15 < q.min(1)) | (q.max(1) + .15 < p.min(1))).any(1).all()


def _clear_road(centre, routes, roots, local):
    sides, _, across = _road_sides(centre)
    for i, sign in enumerate((-1, 1)):
        line = _survey(sides[:, i] + sign * across * .6)
        if not _avoid_shelves(line, roots, .8) or not _avoid(line, local, .7):
            return False
    if np.linalg.norm(sides[:, 1] - sides[:, 0], axis=1).max() > WIDTH + .22:
        return False
    road = _footprint(sides)
    edges = np.roll(road,-1,axis=1)-road
    following = np.roll(edges,-1,axis=1)
    turns = edges[...,0]*following[...,1] - edges[...,1]*following[...,0]
    return (turns > .0001).all() and _separate(road,road,True) and _separate(road,routes)


def _resample(samples):
    length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(samples, axis=0), axis=1))]
    grid = np.linspace(0, length[-1], max(8, int(length[-1] / 17) + 1))
    pins = length[[1, -2]]
    grid = np.sort(np.r_[grid[(abs(grid[:, None] - pins) > 3.5).all(1)], pins])
    path = np.column_stack([np.interp(grid, length, axis) for axis in samples.T])
    chart = np.stack(plane(*path.T),axis=1)
    chord = np.diff(chart,axis=0)
    span = np.linalg.norm(chord,axis=1)
    unit = chord/span[:,None]
    tangent = globe._unit(np.vstack((unit[0],unit[:-1]+unit[1:],unit[-1])))
    bends = (np.arccos(np.clip((tangent[:-1]*unit).sum(1),-1,1)) +
             np.arccos(np.clip((tangent[1:]*unit).sum(1),-1,1)))
    if bends.max()<.24:
        return path
    pieces = []
    for i, count in enumerate(np.maximum(1,np.ceil(bends/.15).astype(int))):
        if count==1:
            pieces.append(chart[i:i+1])
        else:
            pieces.append(_bezier(chart[i],tangent[i],chart[i+1],tangent[i+1],span[i],1/3,count+1)[:-1])
    return np.stack(survey(*np.vstack([*pieces,chart[-1:]]).T),axis=1)


def _detour(start, finish, clear, local, shelves, prior):
    corners = np.array((start, finish))
    low, high = corners.min(0) - 215, corners.max(0) + 215
    step = 24.
    axes = tuple(np.arange(begin, end + .5 * step, step) for begin, end in zip(low, high))
    xx, yy = np.meshgrid(*axes, indexing="ij")
    positions = np.stack((xx, yy), axis=-1)
    points = positions.reshape(-1, 2)
    rectangles = np.concatenate((local + ((-BUFFER, -BUFFER), (BUFFER, BUFFER)),
                                 prior + ((-5, -5), (5, 5))))
    active = ((rectangles[:, 1] >= low) & (rectangles[:, 0] <= high)).all(1)
    rectangles = rectangles[active]
    occupied = ((points[:, None] >= rectangles[:, 0]) & (points[:, None] <= rectangles[:, 1])).all(2).any(1)
    clip = ((shelves.max(1) >= low) & (shelves.min(1) <= high)).all(1)
    polygons = shelves[clip]
    if len(polygons):
        edge = np.roll(polygons, -1, axis=1) - polygons
        normal = globe._unit(np.stack((-edge[..., 1], edge[..., 0]), axis=-1))
        rays = points[:, None, None, :] - polygons
        occupied |= (np.einsum("pfij,fij->pfi", rays, normal) >= -9).all(2).any(1)
    valid = ~occupied.reshape(xx.shape)

    def terminals(point):
        order = np.argsort(np.linalg.norm(points - point, axis=1))
        return next((np.unravel_index(i, valid.shape) for i in order[:40]
                     if not occupied[i] and clear(np.array((point, points[i])))), None)

    first, last = terminals(start), terminals(finish)
    if first is None or last is None:
        return None
    queue = [(0., first)]
    cost = {first: 0.}
    previous = {}
    while queue:
        _, here = heappop(queue)
        if here == last:
            break
        i, j = here
        for dx, dy in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
            x, y = i + dx, j + dy
            other = x, y
            if not (0 <= x < xx.shape[0] and 0 <= y < xx.shape[1] and valid[other]):
                continue
            if not (valid[x, j] and valid[i, y]):
                continue
            now = cost[here] + np.hypot(dx, dy)
            if now >= cost.get(other, np.inf):
                continue
            cost[other], previous[other] = now, here
            heappush(queue, (now + np.hypot(x-last[0], y-last[1]), other))
    if last not in cost:
        return None
    route = [finish, positions[last]]
    while last != first:
        last = previous[last]
        route.append(positions[last])
    route.append(start)
    route = np.asarray(route[::-1])
    path = [route[0]]
    i = 0
    while i < len(route)-1:
        next_point = next((j for j in range(len(route)-1, i, -1) if clear(route[[i, j]])), None)
        if next_point is None:
            return None
        path.append(route[next_point])
        i = next_point
    return np.asarray(path)


def _local_candidates(port, inward, level):
    stock = wards.wards()
    rows = []
    for key, ward in stock.items():
        if key[2] != level or ward.hall:
            continue
        centre = np.array((ward.lid.x, ward.lid.y))
        if np.linalg.norm(centre - port) > 1710:
            continue
        half = np.array((ward.lid.width, ward.lid.depth)) / 2
        for edge, normal in enumerate(NORMALS):
            if (port - centre) @ normal < 12:
                continue
            tangent = np.array((-normal[1], normal[0]))
            offset = np.sum(abs(tangent) * half)
            for u in (0., -.34, .34):
                point = centre + half * normal + tangent * offset * u
                distance = np.linalg.norm(port - point)
                bias = 32 * abs(u) + 65 * max(0, -((port - point) @ inward) / distance)
                rows.append((distance + bias, key, edge, u, point))
    return sorted(rows, key=lambda row: row[:4])


def _route(key, point, level, nearby=(), slabs=None, seed=1979):
    port = _survey(np.array([point]))[0]
    quad, normal = _outer(key)
    volumes, bounds = _obstacles(seed)
    height = terraces.LEVELS[level]
    block = (bounds[:, 0, 2] < height + 3) & (bounds[:, 1, 2] > height - 14)
    relative = np.array([v.id for v in volumes])
    boxes, outer_ids = _outer_bounds(level) if slabs is None else slabs
    source = tuple(map(int, key.split(":")[1].split(",")))
    roots = _root_sections(height, seed)
    outside = np.concatenate((boxes[np.array([cell != source for cell in outer_ids], dtype=bool)], roots))
    if len(nearby):
        routes = np.concatenate([_footprint(_road_sides(link.centre)[0]) for link in nearby])
        previous = np.concatenate([np.stack((link.xy[:-1], link.xy[1:]), axis=1) for link in nearby])
        prior = np.stack((previous.min(1)-5, previous.max(1)+5), axis=1)
    else:
        routes = ()
        prior = np.empty((0, 2, 2))

    def clear(xy, local):
        return _avoid(xy, local, BUFFER) and _avoid_shelves(xy, outside) and _avoid(xy, prior, 5)

    def finish(host, samples, local):
        xy = _resample(samples)
        if not clear(xy, local):
            return None
        ends = _inner(host), quad
        base, crest = _height(ends[0], xy[:1])[0], _height(ends[1], xy[-1:])[0]
        if not np.isfinite((base, crest)).all():
            return None
        length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
        edge = np.argmin(np.linalg.norm(xy - port, axis=1))
        portal_height = np.linalg.norm(np.asarray(point) - globe.CENTRE) - RADIUS
        approach = length[edge]
        grade = height + (base-height) * np.maximum(0, 1 - length/38)**2 + (
            portal_height-height) * np.maximum(0, 1 - (approach-length)/38)**2
        grade[edge:] = np.interp(length[edge:], (approach, length[-1]), (portal_height, crest))
        centre = _project(xy, grade)
        if not _clear_road(centre, routes, roots, local):
            return None
        posts = _posts(xy, height, seed)
        if posts is not None:
            return _Link(key, level, host, xy, centre, ends, posts)
        return None

    detours = []
    block &= ~np.char.startswith(relative, "exterior:")
    for _, host, edge, _u, boundary in _local_candidates(port, normal, level):
        lid = wards.wards()[host].lid
        bank = wards.wards()[host].base
        direction = NORMALS[edge]
        a = boundary + direction * 12
        eligible = block & (relative != lid.id) & (relative != bank.id)
        local = bounds[eligible, :, :2]
        before = np.array((boundary - direction * INSERT, boundary, a))

        if not clear(before, local):
            continue
        tangent = np.array((-normal[1], normal[0]))
        for tilt, insertion in ((0., 22.), (0., 13.), (.35, 19.), (-.35, 19.), (.62, 17.), (-.62, 17.), (.88, 15.), (-.88, 15.)):
            approach = normal * np.cos(tilt) + tangent * np.sin(tilt)
            b = port - approach * 12
            distance = np.linalg.norm(a - b)
            if distance < 8:
                continue
            after = np.array((b, port, port + approach * insertion))
            if not clear(after, local):
                continue
            if len(detours) < 14:
                detours.append((host, before, after, local))
            for bend in (.21, .35, .53, .13, .72, .91):
                steps = max(8, int(distance / 12) + 1)
                xy = np.vstack((before[:-1], _bezier(a, direction, b, approach, distance, bend, steps), after[1:]))
                if clear(xy, local):
                    link = finish(host, xy, local)
                    if link is not None:
                        return link
    for host, before, after, local in detours:
        route = _detour(before[-1], after[0], lambda xy: clear(xy, local), local, outside, prior)
        if route is not None:
            link = finish(host, np.vstack((before[:-1], route, after[1:])), local)
            if link is not None:
                return link
    return None


def _extension():
    """One real, exposed third-level port just beyond the normal join band."""
    i, j = 50, 72
    key = f"terrace-port:{i},{j}:2:0"
    corners, count, _, age, neighbours = terraces._cells(0, np.array([i]), np.array([j]))
    if count[0] < 3 or neighbours[0, 2] >= 3:
        return None
    low, high = terraces._plate(neighbours, 3, age)
    h = terraces.LEVELS[2]
    slab = terraces._boxes(corners, low, high, np.array([h-terraces.SLAB]), np.array([h]), .93)
    point = slab[0, 1, :2].mean(0)
    if 5150 < np.linalg.norm(_survey(point[None])[0]) < 5500:
        return key, point, 2
    return None


def _posts(points, height, seed):
    intervals = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    if intervals[-1] < 155:
        return ()
    _volumes, bounds = _obstacles(seed)
    zones = bounds[(bounds[:, 0, 2] < height - 30) & (bounds[:, 1, 2] > -3), :, :2]
    shoulders = bounds[(bounds[:, 0, 2] < height - 6) & (bounds[:, 1, 2] > height - 44), :, :2]
    across = np.stack((-np.gradient(points, axis=0)[:, 1], np.gradient(points, axis=0)[:, 0]), axis=1)
    across = globe._unit(across)
    choice = []
    for i in range(2, len(points) - 2):
        if intervals[i] < 44 or intervals[-1] - intervals[i] < 44:
            continue
        for lateral in (0., 21., -21., 36., -36., 54., -54., 72., -72., 91., -91.):
            foot = points[i] + across[i] * lateral
            outside = ((foot < zones[:, 0] - 11) | (foot > zones[:, 1] + 11)).any(1)
            if outside.all() and _avoid(np.array((foot, points[i])), shoulders, 8):
                choice.append((i, foot))
                break
    result = []
    last = 0
    while intervals[-1] - intervals[last] > 248:
        available = [(i, foot) for i, foot in choice if 56 < intervals[i] - intervals[last] < 254]
        if not available:
            return None
        i, foot = max(available, key=lambda branch: intervals[branch[0]])
        result.append((i, foot))
        last = i
    if not result and choice:
        result.append(min(choice, key=lambda branch: abs(intervals[branch[0]] - intervals[-1] / 2)))
    return tuple(result) if result else None


@lru_cache(maxsize=2)
def _plan(ports, seed):
    rooms = {}
    slabs = {level: _outer_bounds(level) for level in range(len(terraces.LEVELS))}
    links = []
    further = _extension()
    for key, point, level in (*ports, *([further] if further else [])):
        before = rooms.get(level, ())
        match = _route(key, point, level, before, slabs[level], seed)
        optional = level == 2 and (key, point, level) not in ports
        if match is None:
            if optional:
                continue
            raise ValueError(f"No clear landing approach for {key}")
        links.append(match)
        rooms.setdefault(level, []).append(match)
    return tuple(links)


def _links(raw, seed):
    ports = tuple((key, tuple(map(float, point)), level) for key, point, level in terraces.boundary(raw, seed))
    return _plan(ports, seed)


def centrelines(raw, seed=1979):
    """Yield the port key, level and world-space centreline samples."""
    for link in _links(raw, seed):
        yield link.key, link.level, tuple(tuple(map(float, xyz)) for xyz in link.centre)


def _radial(points, height):
    return globe._unit(points - globe.CENTRE) * (RADIUS + np.asarray(height)[..., None]) + globe.CENTRE


def _section(link):
    sides, up, across = _road_sides(link.centre)
    for indices, host in ((slice(0, 4), link.ends[0]), (slice(-4, None), link.ends[1])):
        group = sides[indices]
        sample = _height(host, _survey(group.reshape(-1, 3))).reshape(group.shape[:2])
        prior = np.linalg.norm(group - globe.CENTRE, axis=-1) - RADIUS
        roof = np.where(np.isfinite(sample), sample-.055, prior)
        sides[indices] = _radial(group, roof)
    return sides, up, across


def _volume(a, b, side, width, depth, end_side=None):
    end_side = side if end_side is None else end_side
    p = np.array((a - side * width, b - end_side * width, b + end_side * width, a + side * width))
    return np.vstack((p - globe._unit(p - globe.CENTRE) * depth, p))


def _post(link, index, foot, across):
    low = _project(foot, FOUNDATION)
    high = link.centre[index] - globe._unit(link.centre[index] - globe.CENTRE) * 6.5
    shoulder = _project(foot, np.linalg.norm(high-globe.CENTRE) - RADIUS - 30)
    side = across[index]
    up = globe._unit(high - globe.CENTRE)
    forward = np.cross(side, up)
    outline = np.array((-forward-side, forward-side, forward+side, -forward+side))
    base = low + outline * 10.5
    cap = shoulder + outline * 7.7
    heel = shoulder + outline * 6.1 - up * 1.5
    head = high + outline * 6.9
    return np.vstack((base, cap)), np.vstack((heel, head))


def _geometry(link):
    sides, up, across = _section(link)
    points, quads, keys, uv = [], [], [], []
    level = link.level
    lamp = ("service", "amber", "cyan")[level]
    n = 0

    def append(world, material):
        nonlocal n
        points.append(world.astype(np.float32))
        quads.append(BOX + n)
        keys.extend(material)
        corners = world[BOX]
        along = globe._unit(corners[:, 1] - corners[:, 0])
        cross = globe._unit(np.cross(np.cross(along, corners[:, 3] - corners[:, 0]), along))
        delta = corners - corners[:, :1]
        uv.append(np.stack((np.einsum("nkj,nj->nk", delta, along),
                            np.einsum("nkj,nj->nk", delta, cross)), axis=-1).reshape(-1, 2).astype(np.float32))
        n += len(world)

    for j in range(len(sides) - 1):
        a, b = sides[j], sides[j+1]
        face = np.array((a[0], b[0], b[1], a[1]))
        bed = 8.2 + (2.85 if level > 0 else 1.1) * np.sin(np.pi * (j + .5) / (len(sides)-1)) ** 2
        append(np.vstack((face - globe._unit(face - globe.CENTRE) * bed, face)),
               ("iron", "hull", "panel", "industrial", "panel", "express"))
        for side in (0, 1):
            sign = side * 2 - 1
            kerb_a = a[side] - across[j] * sign * .64 + up[j] * .78
            kerb_b = b[side] - across[j+1] * sign * .64 + up[j+1] * .78
            append(_volume(kerb_a, kerb_b, across[j], .49, 1.15, across[j+1]),
                   ("hull", "edge", "iron", "panel", "iron", "edge"))
            terminal = j == 0 or j == len(sides)-2
            if terminal or j % 3 == side:
                centre = (kerb_a + kerb_b) * .5
                tangent = globe._unit(kerb_b - kerb_a)
                height = globe._unit(up[j] + up[j+1])
                reach = min(1.15, .32*np.linalg.norm(kerb_b-kerb_a))
                if terminal:
                    reach = min(.76, reach)
                    crown = centre + height * 3.89
                    append(_volume(crown-tangent*.73*reach, crown+tangent*.73*reach, across[j], .31, 4.47),
                           ("iron", "hull", "panel", "hull", "panel", "metal"))
                    centre += height * 4.25
                else:
                    centre += height * .43
                append(_volume(centre-tangent*reach, centre+tangent*reach, across[j], .28, .74),
                       ("iron", "panel", "panel", "edge", "panel", lamp))
    for station, foot in link.posts:
        column, neck = _post(link, station, foot, across)
        append(column, ("iron", "hull", "industrial", "panel", "industrial", "iron"))
        append(neck, ("iron", "industrial", "edge", "panel", "edge", "iron"))
    # Arch springs are on the founded piers. The crown intersects the road bed.
    for (start, _), (end, _) in zip(link.posts, link.posts[1:]):
        candidate = link.centre[start:end+1]
        span = np.linalg.norm(candidate[-1] - candidate[0])
        t = np.linspace(0., 1., len(candidate))
        drop = 7.2 + min(108., span*.52) * (2*t-1) ** 2
        beam = candidate - up[start:end+1] * drop[:, None]
        for j, (a, b) in enumerate(zip(beam, beam[1:])):
            side = globe._unit(across[j+start]+across[j+1+start])
            append(_volume(a, b, side, 4.35, 12.4), ("iron", "hull", "industrial", "edge", "industrial", "iron"))
    return np.concatenate(points), np.concatenate(quads), tuple(keys), np.concatenate(uv)


def build(raw, seed=1979):
    """Yield world-space pavement, kerbs, lights and founded bridge structures."""
    for link in _links(raw, seed):
        p, f, m, uv = _geometry(link)
        yield globe.GlobeBatch("Landings." + link.key.removeprefix("terrace-port:").replace(":", "."),
                                p, f, m, uv, {link.key: (0, len(f))})
