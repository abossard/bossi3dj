"""Grounded arterial beds on the outer Planet's licensed light corridors."""

from collections import defaultdict
from dataclasses import dataclass, replace

import numpy as np

from . import globe, terraces


FOUNDATION = -3.6
SURFACE = .06
CURB = .30
EDGE_SETBACK = .025
PROFILE = np.array((-1., 1., 1., .87, .83, -.83, -.87, -1.))
CALIBRE = np.array((FOUNDATION, FOUNDATION, CURB, CURB, SURFACE, SURFACE, CURB, CURB))
BELT = ("iron", "iron", "edge", "iron", "express", "iron", "edge", "iron")
PORTS = (((0, 3), (1, 2)), ((1, 0), (2, 3)))
CAP = np.array(((8, 2, 1, 0), (8, 4, 3, 2), (8, 6, 5, 4), (8, 0, 7, 6)))
BOX = np.array(((3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5),
                (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)))
CROSSING_MATERIALS = ("iron", "iron", "iron", "iron", "iron", "express")
LAYER_MATERIALS = ("iron", "edge", "edge", "edge", "edge")


@dataclass(slots=True)
class _Road:
    face: int
    x: int
    y: int
    axis: int
    lane: float
    width: float
    corners: np.ndarray
    colour: tuple
    ports: list

    @property
    def id(self):
        return self.face, self.x, self.y, self.axis


def _uv(axis, along, across):
    return np.stack((along, across) if axis == 0 else (1 - across, along), axis=-1)


def _observe(raw, seed):
    roads = []
    for face in range(len(globe.FACES)):
        grid = globe._face_corners(face)
        x, y = np.meshgrid(np.arange(globe.CELLS), np.arange(globe.CELLS))
        x, y = x.ravel(), y.ravel()
        corners = grid[y[:, None] + globe.CORNERS[:, 1], x[:, None] + globe.CORNERS[:, 0]]
        _, _, _, _, _, rx, ry, _, _, _ = globe._plan(raw, face, x, y, corners, seed)
        clear = ~globe._near_local(corners).any(axis=1)
        for axis, lane in enumerate((ry, 1 - rx)):
            chosen = clear & np.isfinite(lane)
            selected = corners[chosen]
            lanes = lane[chosen]
            uvs = _uv(axis, np.broadcast_to(np.linspace(.11, .89, 9), (len(lanes), 9)),
                      np.broadcast_to(lanes[:, None], (len(lanes), 9)))
            lamps = globe._light(raw, globe._interpolate(selected, uvs))[..., :2].mean(axis=1)
            cross = PORTS[axis][0]
            span = np.linalg.norm(selected[:, cross[1]] - selected[:, cross[0]], axis=1) * globe.RADIUS
            strength = np.log1p(lamps.sum(axis=1))
            widths = np.clip((5.7 + np.minimum(strength * 5.2, 6.2)) / span, .021, .061)
            for i, j, c, t, w, light in zip(x[chosen], y[chosen], selected, lanes, widths, lamps):
                roads.append(_Road(face, int(i), int(j), axis, float(t), float(w), c, tuple(light), [None, None]))
    return roads


def _network(raw, seed):
    roads = _observe(raw, seed)
    if not roads:
        return [], [], []
    neighbours = defaultdict(list)
    parent = list(range(len(roads)))

    def head(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i, j):
        a, b = head(i), head(j)
        parent[max(a, b)] = min(a, b)

    junctions = {}
    for i, road in enumerate(roads):
        same_tile = road.id[:3]
        if same_tile in junctions:
            join(i, junctions[same_tile])
        junctions[same_tile] = i
        for side, pair in enumerate(PORTS[road.axis]):
            a, b = map(tuple, road.corners[list(pair)].round(12))
            neighbours[tuple(sorted((a, b)))].append((i, side, a < b))
    links = []
    for matches in neighbours.values():
        if len(matches) != 2:
            continue
        (a, side_a, forward_a), (b, side_b, forward_b) = matches
        ra, rb = roads[a], roads[b]
        ca = ra.lane if forward_a else 1 - ra.lane
        cb = rb.lane if forward_b else 1 - rb.lane
        if abs(ca - cb) > .251:
            continue
        target = (ca + cb) * .5
        width = min(ra.width, rb.width)
        ra.ports[side_a] = (target if forward_a else 1 - target, width)
        rb.ports[side_b] = (target if forward_b else 1 - target, width)
        join(a, b)
        links.append((a, side_a, b, side_b))
    families = np.zeros((len(roads), 2))
    roots = [head(i) for i in range(len(roads))]
    np.add.at(families, roots, np.asarray([road.colour for road in roads]))
    population = np.bincount(roots, minlength=len(roads))
    warm, cool = (families / np.maximum(population[:, None], 1)).T
    colour = np.where(cool > .56 * warm, "cyan", np.where((warm > .235) & (warm > 3.2 * cool), "amber", "service"))
    return roads, links, [colour[r] for r in roots]


def _world(corners, points, altitude, roof=False):
    normals = globe._interpolate(corners[None, ...], points[None, ...])[0]
    if roof:
        datum = terraces.roof_height(corners[None], points[None])[0]
        altitude = datum + np.where(np.asarray(altitude) < -.1, altitude - 7., altitude + .17)
    return normals * (globe.RADIUS + np.asarray(altitude)[..., None]) + globe.CENTRE


def _shape(road, crossing, minimum=0., maximum=1.):
    start = minimum if road.ports[0] else max(minimum + .004, EDGE_SETBACK)
    finish = maximum if road.ports[1] else min(maximum - .004, 1 - EDGE_SETBACK)
    if crossing is None:
        return ((start, finish, False, False),)
    along = 1 - crossing.lane if road.axis == 0 else crossing.lane
    return ((start, along - crossing.width, False, True),
            (along + crossing.width, finish, True, False))


def _sections(road, span):
    a, b, plaza_a, plaza_b = span
    stations = [a]
    turns = []
    if a == 0 and abs(road.ports[0][0] - road.lane) > 1e-6:
        turns.append(EDGE_SETBACK)
    if b == 1 and abs(road.ports[1][0] - road.lane) > 1e-6:
        turns.append(1 - EDGE_SETBACK)
    if b - a > .33:
        turns.append((a + b) / 2)
    stations.extend(sorted(t for t in turns if a < t < b))
    stations.append(b)
    t = np.asarray(stations)
    across = np.full_like(t, road.lane)
    width = np.full_like(t, road.width)
    altitude = np.broadcast_to(CALIBRE, (len(t), len(CALIBRE))).copy()
    for k, boundary, port, flush in ((0, a, road.ports[0], plaza_a), (-1, b, road.ports[1], plaza_b)):
        if port and boundary in (0, 1):
            across[k], width[k] = port
        if flush:
            altitude[k, 2:8] = SURFACE
    points = _uv(road.axis, np.broadcast_to(t[:, None], altitude.shape), across[:, None] + width[:, None] * PROFILE)
    return points, altitude


def _bed(corners, points, height, roof=False):
    world = _world(corners, points, height, roof)
    size = len(points)
    n = size * len(PROFILE)
    end = CAP + n - len(PROFILE)
    end = np.where(end == n, n + 1, end)
    walls = np.array([(r * 8 + k, r * 8 + (k + 1) % 8, (r + 1) * 8 + (k + 1) % 8, (r + 1) * 8 + k)
                      for r in range(size - 1) for k in range(8)])
    faces = np.vstack((CAP + np.where(CAP == 8, n - 8, 0), walls, end[:, ::-1]))
    flattened = world.reshape(-1, 3)
    caps = world[(0, -1), :, :].mean(axis=1)
    return np.vstack((flattened, caps)), faces.astype(np.int32), (*(("iron",) * 4), *(BELT * (size - 1)), *(("iron",) * 4))


def _plaza(road, crossing, roof=False):
    x = 1 - crossing.lane
    y = road.lane
    half = np.array((crossing.width, road.width))
    uv = np.array((x, y)) + (globe.CORNERS * 2 - 1) * half
    world = _world(road.corners, np.tile(uv, (2, 1)), np.repeat((FOUNDATION, SURFACE), 4), roof)
    return world, BOX, CROSSING_MATERIALS


def _lamp(road, t, side, color, roof=False):
    across = road.lane + side * road.width * .94
    span = np.linalg.norm(road.corners[(1, 3), :] - road.corners[(0, 2), :], axis=1).mean() * globe.RADIUS
    length = .62 / span
    width = .30 / span
    along = t + (globe.CORNERS[:, 0] - .5) * length
    a = across + (globe.CORNERS[:, 1] - .5) * width
    points = _uv(road.axis, along, a)
    # Lamp foot penetrates the curb. Only the diffuser above it emits.
    h = np.repeat((-.09, .83), 4)
    return _world(road.corners, np.tile(points, (2, 1)), h, roof), BOX, (*LAYER_MATERIALS, color)


def _metres(points, faces, materials):
    quads = points[faces]
    lengths = np.linalg.norm(quads[:, 1] - quads[:, 0], axis=-1)
    high = np.linalg.norm(quads[:, 3] - quads[:, 0], axis=-1)
    uv = np.zeros((len(quads), 4, 2), dtype=np.float32)
    uv[:, (1, 2), 0] = lengths[:, None]
    uv[:, (2, 3), 1] = high[:, None]
    # Driving faces use a repeatable chart in physical metres, including curved sections.
    drive = np.asarray(materials) == "express"
    q = quads[drive]
    along = globe._unit(q[:, 1] - q[:, 0])
    across = globe._unit(np.cross(q.mean(axis=1) - globe.CENTRE, along))
    uv[drive, :, 0] = np.einsum("nkj,nj->nk", q, along)
    uv[drive, :, 1] = np.einsum("nkj,nj->nk", q, across)
    return uv.reshape(-1, 2)


def build(raw, seed=1979):
    """Yield spatial batches containing only beds on licensed outer corridors."""
    roads, links, families = _network(raw, seed)
    crossing = {(*road.id, -1): road for road in roads}
    decks = [dict((level, (low, high)) for level, low, high in terraces.road_levels(r.face, r.x, r.y)) for r in roads]
    upper = len(terraces.LEVELS)
    for road, levels in zip(roads, decks):
        _, _, margin, _ = terraces.upper_data(road.face, np.array([road.x]), np.array([road.y]))
        if (margin >= 0).all():
            levels[upper] = np.zeros(2), np.ones(2)
    supported = {(a, sa, level) for a, sa, b, _sb in links for level in decks[a].keys() & decks[b].keys()}
    supported.update((b, sb, level) for a, _sa, b, sb in links for level in decks[a].keys() & decks[b].keys())
    sectors = defaultdict(list)
    for index, (road, color) in enumerate(zip(roads, families)):
        sector = road.face, road.x // globe.BATCH_CELLS, road.y // globe.BATCH_CELLS
        sectors[sector].append((road, color, -1, 0., 1.))
        for level, (low, high) in decks[index].items():
            ports = [port if (index, side, level) in supported else None for side, port in enumerate(road.ports)]
            lifted = replace(road, ports=ports)
            sectors[sector].append((lifted, color, level, low[road.axis], high[road.axis]))
            crossing[(*road.id, level)] = lifted
    for (face, x, y), section in sorted(sectors.items()):
        vertices, faces, materials, metres, addresses = [], [], [], [], {}
        vertex_base = face_base = 0
        for road, color, level, low, high in section:
            other = crossing.get((*road.id[:3], 1 - road.axis, level))
            roof = level == upper
            footprints = []
            for span in _shape(road, other, low, high):
                points, height = _sections(road, span)
                footprints.append(_bed(road.corners, points, height, roof))
                if span[1] - span[0] > .22:
                    t = (span[0] + span[1]) * .5
                    footprints.append(_lamp(road, t, -1 if (road.x + road.y) % 2 else 1, color, roof))
            if other is not None and road.axis == 0:
                footprints.append(_plaza(road, other, roof))
            first = face_base
            for p, q, m in footprints:
                if 0 <= level < upper:
                    p = p + globe._unit(p - globe.CENTRE) * terraces.LEVELS[level]
                vertices.append(p.astype(np.float32))
                faces.append(q + vertex_base)
                materials.extend(m)
                metres.append(_metres(p, q, m))
                vertex_base += len(p)
                face_base += len(q)
            suffix = ":upper" if roof else f":deck{level}" if level >= 0 else ""
            addresses[f"motorway:{globe.FACES[face][0]}:{road.x},{road.y}:{road.axis}{suffix}"] = first, face_base
        yield globe.GlobeBatch(f"Motorway.{globe.FACES[face][0]}.{x}.{y}", np.concatenate(vertices),
                               np.concatenate(faces), tuple(materials), np.concatenate(metres), addresses)
