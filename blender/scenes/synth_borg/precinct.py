"""Nearby low stock in the unoccupied areas of the whole Planet."""

from dataclasses import dataclass
from functools import lru_cache
from operator import index

import numpy as np

from . import globe, terraces


PATCH_CELLS = 10
PATCHES_PER_FACE = globe.CELLS // PATCH_CELLS
FOUNDATION = -6.


@dataclass(frozen=True, slots=True)
class PrecinctPatch:
    address: tuple
    centre: tuple
    radius: float


@lru_cache(maxsize=len(globe.FACES))
def _face(face):
    grid = globe._face_corners(face)
    grid.setflags(write=False)
    return grid


def _address(key):
    face, x, y = map(index, key)
    if not (0 <= face < len(globe.FACES) and 0 <= x < PATCHES_PER_FACE and 0 <= y < PATCHES_PER_FACE):
        raise ValueError(f"Invalid precinct patch {key!r}")
    return face, x, y


def _patch_cells(key):
    face, x, y = _address(key)
    i, j = np.meshgrid(x * PATCH_CELLS + np.arange(PATCH_CELLS), y * PATCH_CELLS + np.arange(PATCH_CELLS))
    i, j = i.ravel(), j.ravel()
    corners = _face(face)[j[:, None] + globe.CORNERS[:, 1], i[:, None] + globe.CORNERS[:, 0]]
    return i, j, corners


@lru_cache(maxsize=1)
def _patch_index():
    patches = []
    directions = []
    limits = []
    for face in range(len(globe.FACES)):
        for y in range(PATCHES_PER_FACE):
            for x in range(PATCHES_PER_FACE):
                key = face, x, y
                i, j, corners = _patch_cells(key)
                direction = globe._unit(corners.mean(axis=(0, 1)))
                centre = direction * globe.RADIUS + globe.CENTRE
                extent = np.linalg.norm(corners - direction, axis=-1).max()
                _, layers, *_ = terraces._cells(face, i, j)
                height = terraces.LEVELS[layers.max() - 1] if layers.any() else 0
                _, skyline, land, _ = terraces.upper_data(face, i, j)
                if (land >= 0).any():
                    height = max(height, float(skyline.max()) + 420)
                patches.append(PrecinctPatch(key, tuple(map(float, centre)), float(extent * globe.RADIUS + height + 92)))
                directions.append(direction)
                limits.append(1 - (extent + 1e-7) ** 2 / 2)
    return tuple(patches), np.asarray(directions), np.asarray(limits)


def patches():
    """Return all patch addresses, world centres and conservative bounds in metres."""
    return _patch_index()[0]


def address(point):
    """Find the patch for a Blender world point by its direction from the Planet centre."""
    target = np.asarray(point, dtype=np.float64)
    if target.shape != (3,) or not np.isfinite(target).all() or np.array_equal(target, globe.CENTRE):
        raise ValueError("A precinct address needs a point outside the Planet centre.")
    direction = globe._unit(target - globe.CENTRE)
    entries, directions, limits = _patch_index()
    dots = directions @ direction
    for i in np.flatnonzero(dots >= limits):
        _, _, corners = _patch_cells(entries[i].address)
        edges = np.cross(corners, np.roll(corners, -1, axis=1))
        if np.any(np.all(edges @ direction >= -1e-10, axis=1)):
            return entries[i].address
    return entries[dots.argmax()].address


def _slots(occupied, left, right, route_x, route_y, variation):
    split = .50 + (variation[:, 8] - .5) * .25
    shape = (len(left), 6, 2)
    low, high = np.empty(shape), np.empty(shape)
    edges = [np.column_stack((np.full(len(left), .027), .325 + (variation[:, k] - .5) * .21,
                              .664 + (variation[:, k+1] - .5) * .24, np.full(len(left), .973)))
             for k in (2, 12)]
    for slot in range(6):
        column = slot % 3
        row = slot // 3
        low[:, slot] = np.column_stack((edges[row][:, column], split if row else np.full(len(left), .027)))
        high[:, slot] = np.column_stack((edges[row][:, column + 1], np.full(len(left), .973) if row else split))
    turn = variation[:, 6] > .48
    low[turn] = low[turn, :, ::-1]
    high[turn] = high[turn, :, ::-1]
    # The two side strips and the front and back strips partition the space
    # around each existing globe building. Keep a setback from the old walls.
    lo_x, lo_y = (left - .026).T
    hi_x, hi_y = (right + .026).T
    lots = (
        ((.027, .027), (lo_x, split)), ((.027, split), (lo_x, .973)),
        ((hi_x, .027), (.973, split)), ((hi_x, split), (.973, .973)),
        ((lo_x, .027), (hi_x, lo_y)), ((lo_x, hi_y), (hi_x, .973)),
    )
    for slot, (a, b) in enumerate(lots):
        low[:, slot] = np.where(occupied[:, None], np.column_stack(np.broadcast_arrays(*a, split)[:2]), low[:, slot])
        high[:, slot] = np.where(occupied[:, None], np.column_stack(np.broadcast_arrays(*b, split)[:2]), high[:, slot])

    for axis, route in enumerate((route_x, route_y)):
        line = route[:, None]
        licensed = np.isfinite(line)
        start, end = low[:, :, axis], high[:, :, axis]
        head = np.minimum(end, line - .074)
        tail = np.maximum(start, line + .074)
        before = head - start >= end - tail
        start[:] = np.where(licensed & ~before, tail, start)
        end[:] = np.where(licensed & before, head, end)
    for axis in range(2):
        margin = np.maximum(.007, np.maximum(0., high[:, :, axis] - low[:, :, axis]) *
                            (.015 + .023 * variation[:, 10 + axis, None]))
        low[:, :, axis] += margin
        high[:, :, axis] -= margin
    return low, high


def _outline(v, variant):
    # The chamfer runs around the plaza-facing corners, with several shoulder shapes.
    corner = .12 + v[:, 3] * .22
    rear = np.where(variant == 0, corner * .79, corner)
    nose = np.where(variant == 2, .43 - .04 * v[:, 5], corner)
    q = np.stack((-.5 + rear, .5 - nose, np.full(len(v), .5), np.full(len(v), .5),
                  .5 - corner, -.5 + nose, np.full(len(v), -.5), np.full(len(v), -.5)), axis=1)
    w = np.stack((np.full(len(v), -.5), np.full(len(v), -.5), -.5 + nose, .5 - corner,
                  np.full(len(v), .5), np.full(len(v), .5), .5 - nose, -.5 + rear), axis=1)
    slant = (v[:, 6] - .5) * .17
    c, s = np.cos(slant[:, None]), np.sin(slant[:, None])
    return np.stack((c * q - s * w, s * q + c * w), axis=-1) / (c + np.abs(s))[..., None]


def _prism_faces(rings):
    rim = 8
    centre_low, centre_high = rings * rim, rings * rim + 1
    bottom = [(centre_low, (a + 2) % rim, a + 1, a) for a in range(0, rim, 2)]
    walls = [(r * rim + a, r * rim + (a + 1) % rim, (r + 1) * rim + (a + 1) % rim, (r + 1) * rim + a)
             for r in range(rings - 1) for a in range(rim)]
    k = (rings - 1) * rim
    top = [(centre_high, k + a, k + a + 1, k + (a + 2) % rim) for a in range(0, rim, 2)]
    return np.asarray(bottom + walls + top, dtype=np.int32)


SHELL = {r: _prism_faces(r) for r in (3, 4)}


def _model(corners, low, high, density, v, upper, grade, clearance):
    variant = np.minimum(2, (v[:, 1] * 3).astype(np.int32))
    width = high - low
    centre = (high + low) * .5
    shape = _outline(v, variant)
    lifted = grade > 1500
    old = np.minimum(8 + 19 * v[:, 0] + 31 * density + 27 * v[:, 2] ** 3, clearance - 16)
    height = np.where(lifted, terraces.crown_height(corners, width, density, v), old)
    knee = np.maximum(2.5, height * (.18 + .19 * v[:, 1]))
    if upper:
        heights = np.column_stack((np.full(len(v), FOUNDATION), knee, height, height + 4 + 12 * v[:, 4]))
        scales = np.column_stack((np.ones(len(v)), .96 + .03 * v[:, 2], .82 + .12 * v[:, 5], .41 + .24 * v[:, 4]))
    else:
        heights = np.column_stack((np.full(len(v), FOUNDATION), knee, height))
        scales = np.column_stack((np.ones(len(v)), .94 + .055 * v[:, 2], .76 + .21 * v[:, 5]))
    drift = (v[:, 8:10] - .5) * width * .18
    room = width[:, None, :] * (1 - scales[..., None]) / 2
    step = np.clip(drift[:, None, :] * np.linspace(0, 1, scales.shape[1])[None, :, None], -room, room)
    uvs = centre[:, None, None, :] + step[:, :, None, :] + (
        width[:, None, None, :] * scales[..., None, None] * shape[:, None, :, :])
    normals = globe._interpolate(corners, uvs)
    heights[lifted, 0] = terraces.UPPER_FOOT
    datum = np.where(lifted[:, None, None], terraces.relief_at(corners, uvs, lifted), grade[:, None, None])
    altitude = heights[..., None] + np.broadcast_to(datum, uvs.shape[:-1])
    rings = normals * (globe.RADIUS + altitude[..., None]) + globe.CENTRE
    return rings, altitude, variant


def _uvs(rings, caps, height):
    rows, levels = rings.shape[:2]
    rim = rings.shape[2]
    uv = np.zeros((rows, len(SHELL[levels]), 4, 2), dtype=np.float32)
    lengths = np.linalg.norm(np.roll(rings, -1, axis=2) - rings, axis=-1)
    beginning = np.cumsum(lengths[:, 0], axis=1) - lengths[:, 0]
    metres = beginning[:, None] + lengths
    for level in range(levels - 1):
        first = rim // 2 + rim * level
        band = uv[:, first:first + rim]
        band[..., 0] = np.stack((beginning, metres[:, level], metres[:, level + 1], beginning), axis=-1)
        band[..., 1] = np.stack((height[:, level], np.roll(height[:, level], -1, axis=1),
                                np.roll(height[:, level+1], -1, axis=1), height[:, level+1]), axis=-1)
    for layer, faces in ((0, slice(0, 4)), (-1, slice(-4, None))):
        points = rings[:, layer]
        tangent = globe._unit(points[:, 1] - points[:, 0])
        across = globe._unit(np.cross(caps[:, 0 if layer == 0 else 1] - globe.CENTRE, tangent))
        chart = np.stack((np.einsum("nkj,nj->nk", points-caps[:, 0 if layer == 0 else 1, None], tangent),
                          np.einsum("nkj,nj->nk", points-caps[:, 0 if layer == 0 else 1, None], across)), axis=-1)
        foot = np.zeros((rows, 1, 2))
        chart = np.concatenate((chart, foot), axis=1)
        indices = SHELL[levels][faces]
        indices = np.where(indices >= levels * rim, rim, indices % rim)
        uv[:, faces] = chart[:, indices]
    return uv.reshape(-1, 2)


def _lamp(rings, variant):
    # Small glazed fixtures straddle the actual façade surface and share its support.
    rows = np.arange(len(rings))
    j = 1 + 2 * variant
    k = (j + 1) % 8
    a, b = rings[rows, 0, j], rings[rows, 0, k]
    c, d = rings[rows, 1, k], rings[rows, 1, j]
    bezels = []
    for u, v in ((.41, .64), (.59, .64), (.59, .73), (.41, .73)):
        bezels.append((a * (1-u) + b * u) * (1-v) + (d * (1-u) + c * u) * v)
    points = np.stack(bezels, axis=1)
    normal = globe._unit(np.cross(points[:, 1] - points[:, 0], points[:, 3] - points[:, 0]))
    return np.concatenate((points - normal[:, None] * .34, points + normal[:, None] * .17), axis=1)


LAMP_FACES = np.array(((3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5),
                       (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)), dtype=np.int32)


def build(raw, key, seed=1979):
    """Build one patch as a globe batch, with stable parcel IDs and metre UVs."""
    face, x, y = _address(key)
    i, j, corners = _patch_cells(key)
    ids, variation, occupied, left, right, rx, ry, demand, _, _ = globe._plan(raw, face, i, j, corners, seed)
    low, high = _slots(occupied, left, right, rx, ry, variation)
    parcel_uv = low[:, :, None, :] + (high - low)[:, :, None, :] * globe.CORNERS
    local = globe._near_local(globe._interpolate(corners, parcel_uv)).any(axis=2)
    span = high - low
    eligible = (span.min(axis=2) > .052) & (np.prod(span, axis=2) > .011) & ~local
    cell, slot = np.nonzero(eligible)
    if cell.size == 0:
        return None
    grains = globe._random(face, ids[cell] * 6 + slot, seed + 49127 + 97 * face)
    grade, clearance = terraces.occupy(face, i[cell], j[cell], low[cell, slot], high[cell, slot], grains[:, 6])
    upper = (slot == 0) & ((demand[cell] > .17) | (grains[:, 1] < .39))
    light = (slot == 2 + 3 * (ids[cell] % 2)) & (grains[:, 2] < .71)
    parts, polygons, uv, mats, districts = [], [], [], [], {}
    vertex_base = face_base = 0
    name = f"Precinct.{globe.FACES[face][0]}.{x}.{y}"
    prefix = "precinct:" + globe.FACES[face][0]
    for tall in (False, True):
        selected = upper == tall
        if not selected.any():
            continue
        lot, pier = cell[selected], slot[selected]
        rings, height, variant = _model(corners[lot], low[lot, pier], high[lot, pier],
                                        demand[lot], grains[selected], tall, grade[selected], clearance[selected])
        caps = rings[:, (0, -1)].mean(axis=2)
        world = np.concatenate((rings.reshape(len(lot), -1, 3), caps), axis=1)
        levels = rings.shape[1]
        plan = SHELL[levels]
        indices = vertex_base + np.arange(len(lot), dtype=np.int32) * world.shape[1]
        parts.append(world.reshape(-1, 3).astype(np.float32))
        polygons.append((plan[None] + indices[:, None, None]).reshape(-1, 4))
        uv.append(_uvs(rings, caps, height))
        for n, (c, s, style) in enumerate(zip(lot, pier, variant)):
            walls = ("industrial", "tower", "panel")[style]
            roof = ("deck", "roof", "iron")[style]
            mats.extend((*(("iron",) * 4), *(("industrial",) * 8), *((walls,) * 8),
                         *((("hull",) * 8) if tall else ()), *((roof,) * 4)))
            districts[f"{prefix}:{i[c]},{j[c]}:{s}"] = (face_base + n * len(plan), face_base + (n + 1) * len(plan))
        vertex_base += world.shape[0] * world.shape[1]
        face_base += len(lot) * len(plan)
        fixtures = light[selected]
        if fixtures.any():
            lamps = _lamp(rings[fixtures], variant[fixtures])
            lamp_indices = vertex_base + np.arange(len(lamps), dtype=np.int32) * 8
            parts.append(lamps.reshape(-1, 3).astype(np.float32))
            polygons.append((LAMP_FACES[None] + lamp_indices[:, None, None]).reshape(-1, 4))
            loops = lamps[:, LAMP_FACES]
            width = np.linalg.norm(loops[:, :, 1] - loops[:, :, 0], axis=-1)
            rise = np.linalg.norm(loops[:, :, 3] - loops[:, :, 0], axis=-1)
            chart = np.zeros((len(lamps), 6, 4, 2), dtype=np.float32)
            chart[:, :, (1, 2), 0] = width[..., None]
            chart[:, :, (2, 3), 1] = rise[..., None]
            uv.append(chart.reshape(-1, 2))
            mats.extend(("black", "iron", "iron", "iron", "iron", "cabin") * len(lamps))
            vertex_base += len(lamps) * 8
            face_base += len(lamps) * len(LAMP_FACES)
    return globe.GlobeBatch(name, np.concatenate(parts), np.concatenate(polygons),
                            tuple(mats), np.concatenate(uv), districts)
