"""Grounded levels of settlement above the outer Planet's old streets."""

from collections import defaultdict
from functools import lru_cache

import numpy as np

from . import globe
from .layout import survey
from .strata import HEIGHTS, history, surface


LEVELS = np.asarray(HEIGHTS, dtype=np.float64)
FOUNDATION = -6.
SLAB = 12.
QUARTERS = 4
GAP = .080
UPPER_BASE = 1225.
UPPER_FOOT = -18.
UPPER_MASK = 4560.
BOX = np.array(((3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5),
                (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)), dtype=np.int32)


@lru_cache(maxsize=1)
def _layout():
    n = globe.CELLS
    x, y = np.meshgrid(np.arange(n), np.arange(n))
    quadrants = ((x % QUARTERS) >= 2) + 2 * ((y % QUARTERS) >= 2)
    grids, counts, uses, ages = [], [], [], []
    for face in range(len(globe.FACES)):
        grid = globe._face_corners(face)
        centre = globe._unit(grid[2:n:QUARTERS, 2:n:QUARTERS])
        count, use, age = history(centre.reshape(-1, 3))

        def spread(value):
            return value.reshape(n // QUARTERS, n // QUARTERS).repeat(QUARTERS, 0).repeat(QUARTERS, 1)

        count, use, age = map(spread, (count, use, age))
        omitted = (np.floor(age * 31).astype(np.int32) + use + (x // QUARTERS) * 3 + y // QUARTERS) % 4
        stepped = (omitted + np.where(use == 0, 1, 2)) % 4
        count = np.where(quadrants == omitted, 0, np.where(quadrants == stepped, np.minimum(count, 2), count))
        corners = grid[y[..., None] + globe.CORNERS[:, 1], x[..., None] + globe.CORNERS[:, 0]]
        count[globe._near_local(corners).any(2)] = 0
        grids.append(grid)
        counts.append(count)
        uses.append(use)
        ages.append(age)

    counts = np.asarray(counts)
    # Side order is west, east, south, north. A shared side has two owners.
    adjacent = np.zeros((*counts.shape, 4), dtype=np.int8)
    adjacent[:, :, 1:, 0] = counts[:, :, :-1]
    adjacent[:, :, :-1, 1] = counts[:, :, 1:]
    adjacent[:, 1:, :, 2] = counts[:, :-1, :]
    adjacent[:, :-1, :, 3] = counts[:, 1:, :]
    seam = defaultdict(list)
    for face, grid in enumerate(grids):
        for i in range(n):
            for j, k, side, ends in (
                (0, i, 0, grid[i:i + 2, 0]), (n - 1, i, 1, grid[i:i + 2, -1]),
                (i, 0, 2, grid[0, i:i + 2]), (i, n - 1, 3, grid[-1, i:i + 2]),
            ):
                seam[tuple(sorted(map(tuple, ends.round(12))))].append((face, k, j, side))
    for a, b in seam.values():
        adjacent[a] = counts[b[:3]]
        adjacent[b] = counts[a[:3]]
    return tuple(grids), counts, np.asarray(uses), np.asarray(ages), adjacent


def _cells(face, i, j):
    grids, count, use, age, neighbours = _layout()
    grid = grids[face]
    corners = grid[j[:, None] + globe.CORNERS[:, 1], i[:, None] + globe.CORNERS[:, 0]]
    return corners, count[face, j, i], use[face, j, i], age[face, j, i], neighbours[face, j, i]


def _plate(neighbours, level, age):
    outer = neighbours < level
    inset = .039 + age * .033
    low = outer[:, (0, 2)] * inset[:, None]
    high = 1 - outer[:, (1, 3)] * inset[:, None]
    return low, high


def occupy(face, i, j, low, high, variation):
    """Return the supported grade and clear height for each footprint."""
    _, count, _, age, neighbours = _cells(face, i, j)
    grade = np.zeros(len(i))
    level_ids = np.zeros(len(i), dtype=np.int8)
    target = np.ceil(np.clip((variation - .47) / .53, 0, 1) * count).astype(np.int8)
    for level, height in enumerate(LEVELS, 1):
        a, b = _plate(neighbours, level, age)
        fits = ((low >= a + .004) & (high <= b - .004)).all(axis=1)
        install = fits & (target >= level)
        grade[install] = height
        level_ids[install] = level
    ceiling = np.full(len(i), np.inf)
    sheltered = count > level_ids
    ceiling[sheltered] = LEVELS[level_ids[sheltered]] - grade[sheltered] - SLAB - 3
    corners, heights, margin, _ = upper_data(face, i, j)
    footprint = _rectangle(low, high)
    signed = _interpolate(margin, footprint)
    supported = (signed > .003).all(1)
    upper = supported & (variation > .11)
    covered = (signed > 0).any(1) & ~upper
    ceiling[covered] = np.minimum(ceiling[covered], UPPER_BASE - grade[covered] - 9)
    grade[upper] = heights[upper].mean(1)
    ceiling[upper] = np.inf
    return grade, ceiling


def road_levels(face, i, j):
    """Return the nested deck levels and side insets for an outer road cell."""
    _, count, _, age, neighbours = _cells(face, np.array([i]), np.array([j]))
    for level in range(1, count[0] + 1):
        low, high = _plate(neighbours, level, age)
        yield level - 1, low[0], high[0]


def _rectangle(low, high):
    return low[:, None, :] + (high - low)[:, None, :] * globe.CORNERS


def _boxes(corners, low, high, base, top, taper=1.):
    middle = (low + high) * .5
    width = (high - low) * .5
    bottom = _rectangle(middle - width * taper, middle + width * taper)
    upper = _rectangle(low, high)
    curves = globe._interpolate(corners, np.stack((bottom, upper), axis=1))
    altitude = np.stack((base, top), axis=1)
    return curves * (globe.RADIUS + altitude[..., None, None]) + globe.CENTRE


def _metres(world):
    quads = world.reshape(-1, 8, 3)[:, BOX]
    u = globe._unit(quads[:, :, 1] - quads[:, :, 0])
    v = globe._unit(np.cross(np.cross(u, quads[:, :, 3] - quads[:, :, 0]), u))
    delta = quads - quads[:, :, :1]
    return np.stack((np.einsum("nfkj,nfj->nfk", delta, u), np.einsum("nfkj,nfj->nfk", delta, v)),
                    axis=-1).reshape(-1, 2).astype(np.float32)


def _batch(raw, face, i, j, seed, label):
    corners, count, use, age, neighbours = _cells(face, i, j)
    if not count.any():
        return None
    ids = j * globe.CELLS + i
    grain = globe._random(face, ids, seed + 813)
    colours = globe._light(raw, globe._interpolate(corners, np.full((len(i), 1, 2), .5)))[:, 0]
    parts, material, labels = [], [], {}
    face_base = 0
    for level, top in enumerate(LEVELS, 1):
        selected = np.flatnonzero(count >= level)
        if not len(selected):
            continue
        local = corners[selected]
        style = use[selected]
        low, high = _plate(neighbours[selected], level, age[selected])
        surface = np.full(len(selected), top)
        depth = SLAB - 4 * age[selected]
        exposed = neighbours[selected] < level
        taper = np.where(exposed.all(1), .93, 1.)[:, None]
        slab = _boxes(local, low, high, surface - depth, surface, taper)
        parts.append(slab)
        sides = ("industrial", "panel", "iron")
        for k, site in enumerate(selected):
            finish = sides[style[k]]
            material.extend(("iron", finish, finish, finish, finish, "deck"))
            key = f"terrace:{globe.FACES[face][0]}:{i[site]},{j[site]}:{level-1}"
            labels[key] = face_base + k * 6, face_base + (k + 1) * 6
        face_base += len(selected) * 6

        # Corners of the grade cells are clear of the light-licensed road courses.
        side = np.where(grain[selected, 3] > .5, .136, .864)
        shift = np.where(grain[selected, 4] > .5, .136, .864)
        pier = np.column_stack((side, shift))
        width = .031 + .009 * grain[selected, 6]
        internal = np.column_stack((i[selected] > 0, i[selected] < globe.CELLS - 1,
                                    j[selected] > 0, j[selected] < globe.CELLS - 1))
        continuous = (~exposed & internal).any(1)
        bearing = (level == 1) | ((i[selected] + j[selected]) % 2 == 0) | ~continuous
        base = np.full(np.count_nonzero(bearing), FOUNDATION if level == 1 else LEVELS[level - 2] - 8)
        parts.append(_boxes(local[bearing], (pier - width[:, None])[bearing], (pier + width[:, None])[bearing], base,
                            (surface - depth * .56)[bearing], 1.22))
        for stock in style[bearing]:
            finish = "industrial" if stock == 0 else "hull"
            material.extend(("iron", finish, finish, finish, finish, "iron"))
        face_base += len(base) * 6

        lit = exposed.any(1) & ((grain[selected, 9] < .27) | (colours[selected, 0] > .62))
        if lit.any():
            edge = exposed[lit].argmax(1)
            low_lamp = np.full((len(edge), 2), (.34, .38))
            high_lamp = low_lamp + (.22, .08)
            for side_index in range(4):
                mask = edge == side_index
                coordinate = side_index // 2
                edge_value = (high if side_index % 2 else low)[lit, coordinate][mask]
                inset = -.018 if side_index % 2 else .018
                centre = edge_value + inset
                low_lamp[mask, coordinate] = centre - .009
                high_lamp[mask, coordinate] = centre + .009
            parts.append(_boxes(local[lit], low_lamp, high_lamp, surface[lit] - 2., surface[lit] + 1.3))
            for k in selected[lit]:
                color = "cyan" if use[k] == 2 else "amber" if use[k] == 0 else "service"
                material.extend(("iron", "panel", "panel", "panel", "panel", color))
            face_base += np.count_nonzero(lit) * 6
    world = np.concatenate(parts).reshape(-1, 8, 3)
    faces = BOX[None] + np.arange(len(world), dtype=np.int32)[:, None, None] * 8
    return globe.GlobeBatch(label, world.reshape(-1, 3).astype(np.float32), faces.reshape(-1, 4),
                            tuple(material), _metres(world), labels)


def build(raw, seed=1979):
    """Yield permanent batches for the old city roofs, supports and landing lights."""
    for face, (label, *_axes) in enumerate(globe.FACES):
        for y in range(0, globe.CELLS, globe.BATCH_CELLS):
            for x in range(0, globe.CELLS, globe.BATCH_CELLS):
                i, j = np.meshgrid(np.arange(x, x + globe.BATCH_CELLS), np.arange(y, y + globe.BATCH_CELLS))
                batch = _batch(raw, face, i.ravel(), j.ravel(), seed, f"Terraces.{label}.{x}.{y}")
                if batch is not None:
                    yield batch
    yield from upper_build(raw, seed)


def boundary(raw, seed=1979):
    """Yield surveyed landing edges that can be reached from the local city."""
    face = 0
    i, j = np.meshgrid(np.arange(globe.CELLS), np.arange(globe.CELLS))
    i, j = i.ravel(), j.ravel()
    corners, count, _, age, neighbours = _cells(face, i, j)
    results = {}
    for level, height in enumerate(LEVELS, 1):
        low, high = _plate(neighbours, level, age)
        world = _boxes(corners, low, high, np.full(len(i), height-SLAB), np.full(len(i), height), .93)
        edges = (world[:, 1] + np.roll(world[:, 1], -1, axis=1)) * .5
        normal = globe._unit(edges - globe.CENTRE)
        xy = globe.RADIUS * normal[..., :2] / np.maximum(normal[..., 2, None], .1)
        x, y = survey(xy[..., 0], xy[..., 1])
        distance = np.hypot(x, y)
        facing = (x - x.mean(1, keepdims=True)) * x + (y - y.mean(1, keepdims=True)) * y < 0
        radiance = globe._light(raw, normal)[..., :2].sum(axis=-1)
        exposed = neighbours[:, (2, 1, 3, 0)] < level
        available = (count[:, None] >= level) & exposed & facing & (distance > globe.LOCAL_RADIUS + 26) & (distance < 5150)
        for a, side in zip(*np.nonzero(available)):
            sector = int((np.arctan2(y[a, side], x[a, side]) + np.pi) * 24 / (2 * np.pi)) % 24
            key = level, sector
            score = distance[a, side] - radiance[a, side] * 18
            if key not in results or score < results[key][0]:
                name = f"terrace-port:{i[a]},{j[a]}:{level-1}:{side}"
                results[key] = score, name, tuple(map(float, edges[a, side])), level - 1
    for _score, key, point, level in results.values():
        yield key, point, level


def _surface_mask(directions):
    z = directions[..., 2]
    k = globe.RADIUS / np.maximum(z, .91)
    x, y = survey(k * directions[..., 0], k * directions[..., 1])
    distance = np.hypot(x, y)
    relief, trench, prominence = surface(directions)
    near = z > .91
    local = np.where(near, (distance - UPPER_MASK) / 420, 1.)
    collar = np.where(near, np.maximum(0, 1 - np.abs(distance - UPPER_MASK) / 360), 0)
    land = trench - .032 + .62 * collar ** 2
    return relief, np.minimum(local, land), prominence, local, land


@lru_cache(maxsize=6)
def _roof_field(face):
    grid = _layout()[0][face]
    relief, margin, prominence, local, land = _surface_mask(grid)
    return grid, relief, margin, prominence, local, land


def upper_data(face, i, j):
    grid, relief, margin, prominence, _local, _land = _roof_field(face)
    index = (j[:, None] + globe.CORNERS[:, 1], i[:, None] + globe.CORNERS[:, 0])
    return grid[index], relief[index], margin[index], prominence[index]


def _interpolate(values, uv):
    u, v = np.moveaxis(uv, -1, 0)
    w = np.stack(((1-u)*(1-v), u*(1-v), u*v, (1-u)*v), axis=-1)
    return np.einsum("n...k,nk->n...", w, values)


def relief_at(corners, uv, upper):
    """Sample the upper datum at the actual footprint vertices."""
    values = np.zeros(uv.shape[:-1])
    if np.any(upper):
        values[upper] = roof_height(corners[upper], uv[upper])
    return values


def roof_height(corners, uv):
    """Ray and plane intersection in the actual graded street cell."""
    heights = surface(corners)[0]
    world = corners * (globe.RADIUS + heights[..., None])
    ray = globe._interpolate(corners, uv)
    axes = tuple(range(1, uv.ndim - 1))
    expand = (slice(None),) + (None,) * len(axes) + (slice(None),)
    a, b, c, d = (world[:, i][expand] for i in range(4))

    def floor(first, second, third):
        normal = np.cross(second-first, third-first)
        return (normal * first).sum(-1) / (normal * ray).sum(-1) - globe.RADIUS

    u, v = np.moveaxis(uv, -1, 0)
    main = np.where(u >= v, floor(a, b, c), floor(a, c, d))
    alt = np.where(u + v <= 1, floor(a, b, d), floor(b, c, d))
    return np.maximum(main, alt)


def crown_height(corners, width, demand, random):
    spans = np.linalg.norm(np.roll(corners, -1, axis=1) - corners, axis=2) * globe.RADIUS
    metres = np.minimum(width[:, 0] * (spans[:, 0] + spans[:, 2]) * .5,
                        width[:, 1] * (spans[:, 1] + spans[:, 3]) * .5)
    prominence = surface(globe._unit(corners.mean(axis=1)))[2]
    ratio = .96 + 1.38 * prominence + .41 * demand + .26 * random[:, 5]
    cluster = (prominence > .66) & (demand > .30) & (random[:, 8] < .14)
    ratio += np.where(cluster, 2.75 + 2.4 * random[:, 2], 0)
    return metres * ratio


def _clip(rows, column):
    contour = []
    for a, b in zip(rows, rows[1:] + rows[:1]):
        if a[column] >= 0:
            contour.append(a)
        if (a[column] >= 0) == (b[column] >= 0):
            continue
        # Canonical endpoint order gives identical physical seam points.
        first, last = (a, b) if tuple(a[0]) < tuple(b[0]) else (b, a)
        t = first[column] / (first[column] - last[column])
        p, height, uv, local, land = [a * (1 - t) + b * t for a, b in zip(first, last)]
        if column == 3:
            local, land = 0., max(.01, land)
        else:
            land = 0.
        contour.append((globe._unit(p), height, uv, local, land))
    return contour


def _cut(corners, relief, land, local):
    grid = list(zip(corners, relief, globe.CORNERS, local, land))
    return [(p, h, l == 0, uv) for p, h, uv, l, _ in _clip(_clip(grid, 3), 4)]


def _cap(ring, inward=False):
    count = len(ring)
    if count == 4:
        points = ring
        faces = np.array(((0, 1, 2, 3),), dtype=np.int32)
    else:
        points = np.vstack((ring, (ring + np.roll(ring, -1, axis=0)) * .5, ring.mean(0)))
        faces = np.array([(i, count + i, count * 2, count + (i - 1) % count) for i in range(count)], dtype=np.int32)
    return points, faces[:, ::-1] if inward else faces


def _polygons(corners, height, land, local):
    poly = _cut(corners, height, land, local)
    margin = np.minimum(land, local)
    positive = margin >= 0
    if (len(poly) == 6 and np.all(local >= 0) and positive.sum() == 2
            and positive[0] == positive[2] and margin.mean() < 0):
        return [[poly[k - 1], row, poly[(k + 1) % 6]] for k, row in enumerate(poly)
                if np.any((globe.CORNERS == row[3]).all(1))]
    return [poly] if len(poly) >= 3 else []


def _piece(polygon, use):
    points = np.array([row[0] for row in polygon])
    height = np.array([row[1] for row in polygon])
    head = points * (globe.RADIUS + height[:, None]) + globe.CENTRE
    foot = points * (globe.RADIUS + UPPER_BASE) + globe.CENTRE
    top, top_faces = _cap(head)
    bottom, bottom_faces = _cap(foot, True)
    edge = []
    for i, (a, b) in enumerate(zip(polygon, polygon[1:] + polygon[:1])):
        au, bu = a[3], b[3]
        same_side = ((abs(au - bu) < 1e-9) & ((au < 1e-9) | (au > 1 - 1e-9))).any()
        if not same_side:
            edge.append((i, (i + 1) % len(polygon)))
    mass = ("industrial", "tower", "panel")[use]
    finish = ("iron", "panel", "industrial")[use]
    vertices = [top, bottom]
    faces = [top_faces, bottom_faces + len(top)]
    materials = [*(("deck",) * len(top_faces)), *(("hull",) * len(bottom_faces))]
    offset = len(top) + len(bottom)
    centre = globe._unit(points.mean(0))
    for a, b in edge:
        # Bank ribs step back from the upper rim, exposing old façades in the cut.
        support = points[[a, b]]
        near = globe._unit(support * .955 + centre * .045)
        shoulder = globe._unit(support * .891 + centre * .109)
        h = height[[a, b]]
        course = (
            head[[a, b]],
            support * (globe.RADIUS + (h - 87)[:, None]) + globe.CENTRE,
            near * (globe.RADIUS + (h - 101)[:, None]) + globe.CENTRE,
            near * (globe.RADIUS + (UPPER_BASE + .45 * (h - UPPER_BASE))[:, None]) + globe.CENTRE,
            shoulder * (globe.RADIUS + (UPPER_BASE + .42 * (h - UPPER_BASE))[:, None]) + globe.CENTRE,
            foot[[a, b]],
        )
        start = offset + (len(vertices) - 2) * 12
        vertices.append(np.concatenate(course))
        faces.append(start + np.array([(i + 1, i, i + 2, i + 3) for i in range(0, 10, 2)], dtype=np.int32))
        materials.extend((finish, "edge", mass, "panel", mass))
    return np.concatenate(vertices), np.concatenate(faces), materials


def _push(vertices, faces, keys, metre_uv, points, facets, materials):
    vertex_base = sum(len(v) for v in vertices)
    vertices.append(points.astype(np.float32))
    faces.append(facets + vertex_base)
    keys.extend(materials)
    quads = points[facets]
    origin = quads[:, :1]
    along = globe._unit(quads[:, 1] - quads[:, 0])
    across = globe._unit(np.cross(np.cross(along, quads[:, 3] - quads[:, 0]), along))
    uv = np.stack((np.einsum("nki,ni->nk", quads-origin, along),
                   np.einsum("nki,ni->nk", quads-origin, across)), axis=-1)
    metre_uv.append(uv.reshape(-1, 2).astype(np.float32))


def _core(corners, upper, grain, centre):
    radii = np.column_stack((.063 + .018 * grain[:, 3], .062 + .016 * grain[:, 4]))
    height = np.broadcast_to(np.array((FOUNDATION, 143., 491., 1123., UPPER_BASE + 11)), (len(corners), 5))
    contours = []
    for layer, taper in enumerate((.82, .96, 1., 1., 1.)):
        width = radii * taper
        uv = _rectangle(centre - width, centre + width)
        if layer == 4:
            uv = upper
        contours.append(uv)
    p = globe._interpolate(corners, np.stack(contours, axis=1))
    return (p * (globe.RADIUS + height[..., None, None]) + globe.CENTRE).reshape(-1, 20, 3)


def upper_build(raw, seed=1979):
    """Build the continuous upper land, occupied canyon banks and their supports."""
    for face, (label, *_basis) in enumerate(globe.FACES):
        grid, highs, field, prominence, local, land = _roof_field(face)
        _, _, uses, ages, _ = _layout()
        good = field >= 0
        intact = good[:-1, :-1] & good[:-1, 1:] & good[1:, :-1] & good[1:, 1:]
        adjacent = np.zeros_like(intact)
        adjacent[1:] |= intact[:-1]
        adjacent[:-1] |= intact[1:]
        adjacent[:, 1:] |= intact[:, :-1]
        adjacent[:, :-1] |= intact[:, 1:]
        for y in range(0, globe.CELLS, globe.BATCH_CELLS):
            for x in range(0, globe.CELLS, globe.BATCH_CELLS):
                i, j = np.meshgrid(np.arange(x, x + globe.BATCH_CELLS), np.arange(y, y + globe.BATCH_CELLS))
                i, j = i.ravel(), j.ravel()
                index = (j[:, None] + globe.CORNERS[:, 1], i[:, None] + globe.CORNERS[:, 0])
                corners, highs_, signs, near, turf = grid[index], highs[index], field[index], local[index], land[index]
                occupied = signs >= 0
                full = occupied.all(1)
                rim_cell = (near.min(1) < 0) & (near.max(1) >= 0)
                partial = (occupied.any(1) | rim_cell) & ~full
                if not (full | partial).any():
                    continue
                vertices, faces, materials, metre_uv, districts = [], [], [], [], {}
                fid = 0
                roots, shoulders, bearings = [], [], []
                if full.any():
                    a = corners[full]
                    top = a * (globe.RADIUS + highs_[full, :, None]) + globe.CENTRE
                    bottom = a * (globe.RADIUS + UPPER_BASE) + globe.CENTRE
                    world = np.concatenate((bottom, top), axis=1)
                    roof = np.array(((3,2,1,0),(4,5,6,7)))
                    _push(vertices, faces, materials, metre_uv, world.reshape(-1, 3),
                          (roof[None] + np.arange(len(a))[:, None, None] * 8).reshape(-1, 4),
                          ("hull", "deck") * len(a))
                    for k in np.flatnonzero(full):
                        districts[f"surface:{label}:{i[k]},{j[k]}"] = fid, fid + 2
                        fid += 2
                for k in np.flatnonzero(partial):
                    islands = _polygons(corners[k], highs_[k], turf[k], near[k])
                    for arm, poly in enumerate(islands):
                        p, f, m = _piece(poly, uses[face, j[k], i[k]])
                        _push(vertices, faces, materials, metre_uv, p, f, m)
                        districts[f"surface:{label}:{i[k]},{j[k]}:{arm}"] = fid, fid + len(f)
                        fid += len(f)
                        if not adjacent[j[k], i[k]] or len(islands) > 1:
                            uv = np.asarray([row[3] for row in poly])
                            centre = uv.mean(0)
                            corner = globe.CORNERS[np.argmin(np.linalg.norm(globe.CORNERS-centre, axis=1))]
                            roots.append(k)
                            bearings.append(corner * .80 + .10)
                            shoulders.append(centre + (globe.CORNERS - .5) * np.maximum(.04, np.ptp(uv, axis=0) * .47))
                # Alternating buttresses leave the old roads visible. Cut banks
                # acquire a root wherever a surviving corner can carry it.
                chosen = full & (((i + j) % 2 == 0) | ~adjacent[j, i])
                root = np.r_[np.flatnonzero(chosen), np.asarray(roots, dtype=np.intp)]
                if len(root):
                    variety = globe._random(face, j[root] * globe.CELLS + i[root], seed + 19731)
                    dense = np.count_nonzero(chosen)
                    uv = np.broadcast_to(globe.CORNERS * .90 + .05, (dense, 4, 2))
                    upper = np.concatenate((uv, np.asarray(shoulders).reshape(-1, 4, 2)))
                    centre = np.where(variety[:dense, 1:3] > .5, .10, .90)
                    base = np.concatenate((centre, np.asarray(bearings).reshape(-1, 2)))
                    world = _core(corners[root], upper, variety, base)
                    shell = np.vstack((BOX[:1], np.concatenate([BOX[1:5] + 4*k for k in range(4)]), BOX[-1:] + 12))
                    _push(vertices, faces, materials, metre_uv, world.reshape(-1, 3),
                          (shell[None] + np.arange(len(world))[:, None, None] * 20).reshape(-1, 4),
                          ("iron", *(("industrial", "panel", "industrial", "iron") * 4), "hull") * len(world))
                if full.any():
                    a = corners[full]
                    rng = globe._random(face, j[full] * globe.CELLS + i[full], seed + 8729)
                    sample = globe._interpolate(a, np.full((len(a), 1, 2), .5))
                    light = globe._light(raw, sample)[:, 0, :2]
                    lit = (light.sum(1) > .041) & (rng[:, 4] < .39)
                    if lit.any():
                        anchor = np.where(rng[lit, :2] > .5, .022, .978)
                        street = roof_height(a[lit], anchor[:, None])[:, 0]
                        world = _boxes(a[lit], anchor - .010, anchor + .010, street - 4, street + 2.1)
                        color = np.where(light[lit, 1] > light[lit, 0] * .45, "cyan", "amber")
                        housing = [("iron", "panel", "panel", "panel", "panel", k) for k in color]
                        _push(vertices, faces, materials, metre_uv, world.reshape(-1, 3),
                              (BOX[None] + np.arange(len(world))[:, None, None] * 8).reshape(-1, 4),
                              tuple(k for row in housing for k in row))
                yield globe.GlobeBatch(f"Upper.{label}.{x}.{y}", np.concatenate(vertices), np.concatenate(faces),
                                       tuple(materials), np.concatenate(metre_uv), districts)
