"""Occupied upper canyon banks and the empty sites beside their streets."""

import numpy as np

from . import globe, precinct, terraces


BOX = terraces.BOX
LAMP = ("amber", "service", "cyan")


class _Batch:
    def __init__(self):
        self.points = []
        self.faces = []
        self.materials = []
        self.uv = []
        self.sites = {}
        self.offset = 0

    def block(self, bottom, top, sides, roof):
        world = np.vstack((bottom, top))
        self.points.append(world.astype(np.float32))
        self.faces.append(BOX + self.offset)
        self.offset += len(world)
        self.materials.extend(("iron", *sides, roof))
        self.uv.append(terraces._metres(world))

    def range(self, name, start):
        self.sites[name] = start, len(self.materials)

    def result(self, name):
        if not self.points:
            return None
        return globe.GlobeBatch(name, np.concatenate(self.points), np.concatenate(self.faces),
                                tuple(self.materials), np.concatenate(self.uv), self.sites)


def _level(points):
    return np.linalg.norm(points - globe.CENTRE, axis=-1) - globe.RADIUS


def _open_edges(polygon):
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        first, last = a[3], b[3]
        rim = (np.isclose(first, last, atol=1e-8, rtol=0) &
               ((first < 1e-8) | (first > 1 - 1e-8))).any()
        if not rim:
            yield a, b


def _frame(ends):
    middle = ends.mean(0)
    up = globe._unit(middle - globe.CENTRE)
    tangent = globe._unit(ends[1] - ends[0])
    outward = globe._unit(np.cross(tangent, up))
    return up, outward, tangent


def _clear_reach(edge, corners):
    # Leave neighbouring cells to their own motorway and building layout.
    a, b = (row[3] for row in edge)
    delta = b-a
    outward = globe._unit(np.array((delta[1], -delta[0])))
    ends = a + np.array((.12, .88))[:, None] * delta
    step = np.abs(outward) > 1e-9
    distance = np.where(outward > 0, 1-ends, ends)
    unit = np.where(step, distance / np.where(step, abs(outward), 1), np.inf).min()
    metres = np.linalg.norm(corners - np.roll(corners, -1, axis=0), axis=1).min() * globe.RADIUS
    return max(0, unit * metres - 2.4)


def _lip(ends, outward, inboard, reach):
    # Top order faces away from the Planet centre.
    a, b = ends
    return np.array((a + outward * reach, b + outward * reach,
                     b - outward * inboard, a - outward * inboard))


def _offset(plane, height):
    return plane + globe._unit(plane - globe.CENTRE) * height


def _seat(edge, t):
    return edge[:, 0] + (edge[:, 1] - edge[:, 0]) * np.asarray(t)[..., None, None]


def _flare(batch, edge, t, tangent, outward, upper_reach, length, lower_row, upper_row):
    base = _seat(edge, t)[lower_row]
    head = _seat(edge, t)[upper_row]
    low = np.array((base - tangent*length*.65 + outward*8, base + tangent*length*.65 + outward*8,
                    base + tangent*length*.65 - outward*17, base - tangent*length*.65 - outward*17))
    high = np.array((head - tangent*length*.35 + outward*upper_reach, head + tangent*length*.35 + outward*upper_reach,
                     head + tangent*length*.35 - outward*9, head - tangent*length*.35 - outward*9))
    batch.block(low, _offset(high, -7.1), ("industrial", "iron", "panel", "iron"), "hull")


def _arcade(batch, point, outward, tangent, reach, use, variation):
    # The opening crosses the length of the landing. No wall fills the arch.
    width = min(17., reach - 9)
    half = width * .5
    centre = point + outward * (4.2 + half)
    depth = 2.0 + 1.3 * variation
    spring = 4.2 + 3.4 * variation
    for sign in (-1, 1):
        c = centre + outward * sign * (half + .8)
        face = np.array((c - tangent*depth + outward*1.65, c + tangent*depth + outward*1.65,
                         c + tangent*depth - outward*1.65, c - tangent*depth - outward*1.65))
        batch.block(_offset(face, -.8), _offset(face, spring + .6),
                    ("industrial", "iron", "panel", "iron"), "edge")
    up = globe._unit(centre - globe.CENTRE)
    for a, b in zip(np.linspace(0, np.pi, 7), np.linspace(0, np.pi, 7)[1:]):
        inner = (centre + outward * (half * np.cos((a, b)))[:, None] +
                 up * (spring + half * .58 * np.sin((a, b)))[:, None])
        outer = (centre + outward * ((half+1.67) * np.cos((a, b)))[:, None] +
                 up * (spring + (half*.58 + 1.67) * np.sin((a, b)))[:, None])
        first = np.array((inner[0], inner[1], outer[1], outer[0])) - tangent*depth
        last = np.array((inner[0], inner[1], outer[1], outer[0])) + tangent*depth
        batch.block(first, last, ("iron", "panel", "edge", "panel"), ("brass", "roof", "iron")[use])


def _lantern(batch, ends, outward, offset, color):
    rail = _lip(ends, outward, -offset + .78, offset)
    batch.block(_offset(rail, -.54), _offset(rail, 1.09),
                ("panel", "iron", "panel", "iron"), "edge")
    inset = _lip(ends.mean(0) + (ends - ends.mean(0)) * .43, outward, -offset + .54, offset - .24)
    batch.block(_offset(inset, .94), _offset(inset, 1.49), ("iron",)*4, color)


def _bank(batch, edge, use, v, key, available):
    width = np.linalg.norm(edge[0, 1] - edge[0, 0])
    if width < 26 or available < 10:
        return False
    mount = _seat(edge, (.12, .88))
    lip = mount[:, 0]
    _, out, tangent = _frame(lip)
    reach = min(available, 39., 18. + width * (.16 + .067 * v[2]))
    start = len(batch.materials)
    upper = _lip(lip, out, 9., reach)
    batch.block(_offset(upper, -10.5), _offset(upper, -.085),
                ("tower", "iron", "hull", "panel"), "deck")
    _flare(batch, edge, .32, tangent, out, reach*.79, min(15.,width*.19), 2, 0)
    _flare(batch, edge, .71, tangent, out, reach*.75, min(17.,width*.18), 2, 0)
    for t in (.27, .53, .77):
        rail = _seat(edge, (t-.055, t+.055))[:, 0]
        _lantern(batch, rail, out, reach-.79, LAMP[use])
    if width >= 39 and reach > 16.5:
        lantern = _seat(edge, .40 + v[3]*.20)[0]
        _arcade(batch, lantern, out, tangent, reach, use, v[4])
    if width >= 48:
        lower = _seat(edge, (.19, .80))[:, 2]
        _, normal, along = _frame(lower)
        # A deeper street backed by the real second rung of the bank wall.
        extension = reach * (1.11 + .16 * v[5])
        slab = _lip(lower, normal, 10.5, extension)
        batch.block(_offset(slab, -16.), _offset(slab, -.12),
                    ("industrial", "hull", "tower", "iron"), "deck")
        _flare(batch, edge, .51, along, normal, extension*.86, min(23., width*.26), 3, 2)
        low = _seat(edge, (.42, .60))[:, 2]
        _lantern(batch, low, normal, extension-1.0, LAMP[use])
    batch.range(key, start)
    return True


def _candidate_plots(raw, face, i, j, corners, margin, seed):
    ids, grain, occupied, left, right, rx, ry, demand, _, _ = globe._plan(raw, face, i, j, corners, seed)
    low, high = precinct._slots(occupied, left, right, rx, ry, grain)
    span = high - low
    usable = (span.min(axis=2) > .052) & (span.prod(axis=2) > .011)
    cell, slot = np.nonzero(usable)
    variation = globe._random(face, ids[cell] * 6 + slot, seed + 49127 + 97 * face)
    grade, _ = terraces.occupy(face, i[cell], j[cell], low[cell, slot], high[cell, slot], variation[:, 6])
    stock = np.zeros_like(usable)
    stock[cell, slot] = grade > 1500
    coarse, _ = terraces.occupy(face, i, j, left, right, grain[:, 9])
    live = np.column_stack((occupied & (coarse > 1500), stock))
    a = np.concatenate((left[:, None], low), axis=1)
    b = np.concatenate((right[:, None], high), axis=1)
    inset = np.array((-.065, -.082))
    pick = np.linspace(.17, .83, 6)
    centres = np.column_stack([axis.ravel() for axis in np.meshgrid(pick, pick)])
    centres = centres[None] + (grain[:, None, :2] - .5) * .044
    lo, hi = centres + inset, centres - inset
    ring = lo[:, :, None] + ((hi-lo)[:, :, None] * globe.CORNERS)
    clear = (terraces._interpolate(margin, ring) > .015).all(2)
    overlap = (np.minimum(hi[:, :, None], b[:, None]) - np.maximum(lo[:, :, None], a[:, None]) > -.014).all(3)
    clear &= ~(overlap & live[:, None]).any(2)
    for axis, lane in enumerate((rx, ry)):
        line = lane[:, None]
        clear &= ~np.isfinite(line) | (hi[..., axis] < line - .083) | (lo[..., axis] > line + .083)
    score = clear * (1 + .35 * demand[:, None] + .4 * terraces._interpolate(margin, centres))
    order = np.argsort(-score, axis=1, kind="stable")
    return clear, lo, hi, order, grain


def _inside(poly, points):
    a = np.asarray([row[3] for row in poly])
    side = np.roll(a, -1, axis=0) - a
    delta = points[None] - a[:, None]
    return (side[:, 0, None] * delta[..., 1] - side[:, 1, None] * delta[..., 0] > 1e-6).all()


def _porches(batch, raw, face, i, j, corners, margin, local, shapes, seed):
    valid, low, high, order, grain = _candidate_plots(raw, face, i, j, corners, margin, seed)
    # The lower office stays off the local ring and never takes an occupied frontage.
    frontier = (margin.min(1) < .19) & (margin.max(1) > .01) & (local.min(1) > .20)
    for cell in np.flatnonzero(frontier & valid.any(1)):
        uv = None
        for key in order[cell]:
            if not valid[cell, key]:
                break
            ring = low[cell, key] + (high[cell, key]-low[cell, key]) * globe.CORNERS
            if cell not in shapes or any(_inside(poly, ring) for poly in shapes[cell]):
                uv = ring
                break
        if uv is None:
            continue
        c = corners[cell, None]
        height = terraces.roof_height(c, uv[None])[0]
        normals = globe._interpolate(c, uv[None])[0]
        world = normals * (globe.RADIUS + height[:, None]) + globe.CENTRE
        start = len(batch.materials)
        h = 16 + 11 * grain[cell, 4]
        cap = world.mean(0) + (world - world.mean(0)) * .91
        batch.block(_offset(world, -18), _offset(cap, h), ("tower", "panel", "industrial", "tower"), "roof")
        top = cap.mean(0) + (cap-cap.mean(0)) * (.61 + .15 * grain[cell, 9])
        batch.block(_offset(top, h-.7), _offset(top, h+8), ("hull", "iron", "panel", "tower"), "deck")
        a, b = cap[:2]
        out = _frame(np.array((a, b)))[1]
        middle = (a + b) * .5
        lintel = middle + (np.array((a, b)) - middle) * .57
        porch = _lip(lintel, out, .8, 1.1)
        batch.block(_offset(porch, 8.2), _offset(porch, 9.4), ("edge",)*4, "service")
        batch.range(f"headland-plot:{i[cell]},{j[cell]}", start)


def build(raw, address, seed=1979):
    """Return one attached upper detail batch at a precinct address."""
    face, x, y = precinct._address(address)
    i, j, corners = precinct._patch_cells(address)
    _, heights, margin, _, local, land = terraces._roof_field(face)
    indexes = (j[:, None] + globe.CORNERS[:, 1], i[:, None] + globe.CORNERS[:, 0])
    h, signs, local_field, land_field = heights[indexes], margin[indexes], local[indexes], land[indexes]
    if not ((signs.min(1) < .19) & (signs.max(1) > .01) & (local_field.min(1) > .20)).any():
        return None
    fields = terraces._layout()
    stock = fields[2][face, j, i]
    v = globe._random(face, i+j*globe.CELLS, seed + 32_405)
    batch = _Batch()
    near = local_field.min(1) > .20
    edge = (signs.min(1) < 0) & (signs.max(1) > 0) & near
    shapes = {}
    for cell in np.flatnonzero(edge):
        shapes[cell] = terraces._polygons(corners[cell], h[cell], land_field[cell], local_field[cell])
        for island, poly in enumerate(shapes[cell]):
            opening = list(_open_edges(poly))
            if not opening:
                continue
            projected, _, _ = terraces._piece(poly, stock[cell])
            sections = projected[-12*len(opening):].reshape(-1, 6, 2, 3)
            for side, section in enumerate(sections):
                name = f"headland:{i[cell]},{j[cell]}:{island}:{side}"
                _bank(batch, section, stock[cell], v[cell], name, _clear_reach(opening[side], corners[cell]))
    _porches(batch, raw, face, i, j, corners, signs, local_field, shapes, seed)
    return batch.result(f"Headland.{globe.FACES[face][0]}.{x}.{y}")
