"""Inhabited blocks on the shared city light field, in world and façade metres."""

from dataclasses import dataclass

import numpy as np

from .layout import survey


RADIUS = 16000.
CENTRE = np.array((0., 0., -RADIUS))
LOCAL_RADIUS = 4560.
FOUNDATION = -6.
CELLS = 100
BATCH_CELLS = 20
FACES = (
    ("zenith", (0, 0, 1), (1, 0, 0), (0, 1, 0)),
    ("nadir", (0, 0, -1), (-1, 0, 0), (0, 1, 0)),
    ("east", (1, 0, 0), (0, 0, -1), (0, 1, 0)),
    ("west", (-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    ("north", (0, 1, 0), (1, 0, 0), (0, 0, -1)),
    ("south", (0, -1, 0), (1, 0, 0), (0, 0, 1)),
)
CORNERS = np.array(((0, 0), (1, 0), (1, 1), (0, 1)))
SHELLS = {levels: np.array(((3, 2, 1, 0), *(
    (4 * r + a, 4 * r + (a + 1) % 4, 4 * (r + 1) + (a + 1) % 4, 4 * (r + 1) + a)
    for r in range(levels - 1) for a in range(4)), tuple(range(4 * (levels - 1), 4 * levels))), dtype=np.int32)
    for levels in (4, 5)}


@dataclass(slots=True)
class GlobeBatch:
    name: str
    v: np.ndarray
    f: np.ndarray
    m: tuple
    uv: np.ndarray
    districts: dict


def _unit(array):
    return array / np.linalg.norm(array, axis=-1, keepdims=True)


def _warp(cube):
    # Integer cube coordinates agree on both sides of each seam.
    p = cube / CELLS
    q = p ** 2
    a = np.roll(q, 1, axis=-1)
    b = np.roll(q, -1, axis=-1)
    sphere = p * np.sqrt(1 - (a + b) / 2 + a * b / 3)
    x, y, z = sphere.T
    flow = np.array((np.sin(y * 9 + z * 13) + .37 * np.sin(z * 51 + x * 34),
                     np.sin(z * 11 - x * 15) + .39 * np.sin(x * 53 - y * 61),
                     np.sin(x * 14 + y * 8) + .35 * np.sin(y * 57 + z * 36))).T
    return _unit(sphere + flow * .017)


def _face_corners(face):
    _, normal, east, north = FACES[face]
    ticks = 2 * np.arange(CELLS + 1) - CELLS
    cube = (CELLS * np.asarray(normal) + ticks[None, :, None] * np.asarray(east)
            + ticks[:, None, None] * np.asarray(north))
    return _warp(cube.reshape(-1, 3)).reshape(cube.shape)


def _interpolate(corners, uv):
    u, v = np.moveaxis(uv, -1, 0)
    weights = np.stack(((1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v), axis=-1)
    return _unit(np.einsum("n...k,nkj->n...j", weights, corners))


def _light(raw, directions):
    height, width = raw.shape[:2]
    x, y, z = np.moveaxis(directions, -1, 0)
    u = (np.arctan2(x, z) / (2 * np.pi) + .5) * width - .5
    v = np.clip((np.arcsin(np.clip(y, -1, 1)) / np.pi + .5) * height - .5, 0, height - 1)
    i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    a, b = (u - i)[..., None], (v - j)[..., None]
    nxt = np.minimum(j + 1, height - 1)
    left, right = i % width, (i + 1) % width
    return ((raw[j, left] * (1 - a) + raw[j, right] * a) * (1 - b)
            + (raw[nxt, left] * (1 - a) + raw[nxt, right] * a) * b)


def _random(face, ids, seed):
    # Each parcel gets independent streams. Batching or excluding a lot preserves its neighbours.
    value = ids.astype(np.uint64)[:, None] + np.uint64(face * CELLS ** 2 + 1)
    salt = (np.arange(16, dtype=np.uint64)[None, :] + 1) * np.uint64(0x9E3779B97F4A7C15)
    value = value ^ salt ^ np.uint64(int(seed) & 0xFFFFFFFFFFFFFFFF)
    value = ((value ^ (value >> 30)) * np.uint64(0xBF58476D1CE4E5B9))
    value = ((value ^ (value >> 27)) * np.uint64(0x94D049BB133111EB))
    return ((value ^ (value >> 31)) >> 11).astype(np.float64) / 2 ** 53


def _route(gain, axis):
    # A licensed road must be bright for several samples along one course and
    # brighter than the two parallel samples. Isolated lit windows cannot license it.
    track = gain if axis == 0 else gain.swapaxes(1, 2)
    bands = track.mean(axis=2)
    centre = bands[:, 1:-1]
    flanks = (bands[:, :-2] + bands[:, 2:]) * .5
    contiguous = (track[:, 1:-1] > .086).sum(axis=2) >= 4
    licensed = contiguous & (centre > .106) & (centre > flanks * 1.34 + .029)
    score = np.where(licensed, centre - flanks, -1)
    index = score.argmax(axis=1)
    valid = np.take_along_axis(licensed, index[:, None], axis=1)[:, 0]
    return np.where(valid, .25 + index * .125, np.nan)


def _lot_bounds(route_x, route_y, variation):
    routes = np.column_stack((route_x, route_y))
    width = .44 + .42 * variation[:, :2]
    left = .07 + (.86 - width) * variation[:, 2:4]
    right = left + width
    for axis in (0, 1):
        lane = routes[:, axis]
        active = np.isfinite(lane)
        before = (lane >= .5) ^ ((variation[:, 7 + axis] > .83) & (np.abs(lane - .5) < .14))
        low = np.where(before, .075, lane + .074)
        high = np.where(before, lane - .074, .925)
        span = (high - low) * (.75 + .21 * variation[:, axis])
        pad = (high - low - span) * variation[:, axis + 2]
        left[:, axis] = np.where(active, low + pad, left[:, axis])
        right[:, axis] = np.where(active, low + pad + span, right[:, axis])
    return left, right


def _near_local(directions):
    # The built centre uses tangent coordinates before the shared street warp.
    local = directions[..., 2] > .91
    z = np.maximum(directions[..., 2], .91)
    x, y = survey(RADIUS * directions[..., 0] / z, RADIUS * directions[..., 1] / z)
    return local & (np.hypot(x, y) <= LOCAL_RADIUS + 34)


def _plan(raw, face, x, y, corners, seed):
    ids = y * CELLS + x
    variation = _random(face, ids, seed)
    fractions = np.linspace(.125, .875, 7)
    probes = np.stack(np.meshgrid(fractions, fractions), axis=-1)
    probes = np.broadcast_to(probes, (len(ids), 7, 7, 2))
    light = _light(raw, _interpolate(corners, probes))
    gain = light[..., 0] + .8 * light[..., 1]
    route_y, route_x = _route(gain, 0), _route(gain, 1)
    left, right = _lot_bounds(route_x, route_y, variation)
    lot = left[:, None, :] + (right - left)[:, None, :] * CORNERS
    local = _near_local(_interpolate(corners, lot)).any(axis=1)
    power = light[..., 3].mean(axis=(1, 2))
    influx = np.log1p(gain.mean(axis=(1, 2)))
    reflectance = light[..., 2].mean(axis=(1, 2))
    demand = np.clip(power * .63 + reflectance * 1.12 + influx * .9, 0, 1)
    occupied = (variation[:, 4] < (.434 + .40 * demand)) & ~local
    # Keep low mixed-use stock between the bright centres, plus a few taller service cores.
    height = 16 + 32 * variation[:, 5] + 159 * demand ** 1.37 + 36 * variation[:, 6] ** 2
    height += (115 + 280 * demand) * variation[:, 9] ** 9
    spires = (variation[:, 10] < .019 + demand * .036) & (demand > .28)
    height += np.where(spires, 198 + 385 * demand, 0)
    ridge = np.clip((demand-.43)*1.94,0,1)
    height += ridge**2 * (196 + 1357*variation[:,8]**2)
    return ids, variation, occupied, left, right, route_x, route_y, demand, height, spires


def _dimensions(corners, left, right, height, demand, v, spires, stepped, grade):
    from .terraces import UPPER_FOOT, relief_at

    broad = right - left
    midpoint = (right + left) * .5
    style = np.minimum(3, (v[:, 11] * 4).astype(np.int32))
    near_factory = (demand < .24) & (v[:, 12] < .63)
    style[near_factory] = 0
    style[spires] = 3
    plinth = 3 + 9 * v[:, 12]
    shoulder = np.maximum(plinth + 2, height * (.48 + .33 * v[:, 13]))
    z = np.column_stack((np.full(len(height), FOUNDATION), plinth, shoulder, height))
    scale = np.array(((1., .97, .89, .86), (1., .93, .72, .69),
                      (1., .98, .64, .57), (1., .92, .59, .23)))[style]
    scale[spires, 3] *= .67
    shift = (v[:, 14:16] - .5) * broad * .43
    retreated = np.array((0., 0., .46, .82))
    if stepped:
        shelf = z[:, 2] + np.minimum(2.5, (z[:, 3] - z[:, 2]) * .2)
        z = np.column_stack((z[:, :3], shelf, z[:, 3]))
        ledge = scale[:, 2] * .79
        scale[:, 3] = np.minimum(scale[:, 3], ledge)
        scale = np.column_stack((scale[:, :3], ledge, scale[:, 3]))
        retreated = np.array((0., 0., .46, .50, .82))
    room = broad[:, None, :] * (1 - scale[..., None]) * .5
    drift = np.clip(shift[:, None, :] * retreated[None, :, None], -room, room)
    centres = midpoint[:, None, :] + drift
    angle = (v[:, 8] - .5) * (.35 + .46 * v[:, 7])
    c, s = np.cos(angle)[:, None], np.sin(angle)[:, None]
    a, b = (CORNERS - .5).T
    outline = np.stack((a * c - b * s, a * s + b * c), axis=-1)
    outline /= (np.abs(c) + np.abs(s))[..., None]
    uv = centres[:, :, None, :] + broad[:, None, None, :] * scale[..., None, None] * outline[:, None, :, :]
    normal = _interpolate(corners, uv)
    upper = grade > 1500
    z[upper, 0] = UPPER_FOOT
    datum = np.where(upper[:, None, None], relief_at(corners, uv, upper), grade[:, None, None])
    altitude = z[..., None] + np.broadcast_to(datum, uv.shape[:-1])
    return normal * (RADIUS + altitude)[..., None] + CENTRE, altitude, style


def _metres(world, altitude):
    count = len(world)
    levels = world.shape[1]
    loops = np.zeros((count, len(SHELLS[levels]), 4, 2), dtype=np.float32)
    widths = np.linalg.norm(np.roll(world, -1, axis=2) - world, axis=-1)
    start = np.cumsum(widths[:, :1], axis=2) - widths[:, :1]
    ends = start + widths
    for r in range(levels - 1):
        first = 1 + 4 * r
        rounds = loops[:, first:first + 4]
        rounds[..., 0] = np.stack((start[:, 0], ends[:, r], ends[:, r+1], start[:, 0]), axis=-1)
        rounds[..., 1] = np.stack((altitude[:, r], np.roll(altitude[:, r], -1, axis=1),
                                   np.roll(altitude[:, r+1], -1, axis=1), altitude[:, r+1]), axis=-1)
    for index, layer in ((0, 0), (-1, levels - 1)):
        ring = world[:, layer]
        along = _unit(ring[:, 1] - ring[:, 0])
        across = _unit(np.cross(_unit(ring.mean(axis=1) - CENTRE), along))
        delta = ring - ring[:, :1]
        cap = np.stack((np.einsum("nkj,nj->nk", delta, along),
                        np.einsum("nkj,nj->nk", delta, across)), axis=-1)
        loops[:, index] = cap[:, ::-1] if index == 0 else cap
    return loops.reshape(-1, 2)


def _batch(raw, face, x, y, corners, seed, name):
    from .terraces import crown_height, occupy

    ids, variation, chosen, left, right, _, _, demand, height, spires = _plan(raw, face, x, y, corners, seed)
    if not chosen.any():
        return None
    plan = (
        ("industrial", ("iron", "panel", "iron", "panel"), "industrial", "roof"),
        ("hull", ("deck", "panel", "deck", "panel"), "tower", "roof"),
        ("iron", ("edge", "hull", "iron", "hull"), "tower", "deck"),
        ("iron", ("brass", "panel", "iron", "panel"), "tower", "iron"),
    )
    terrace = (demand > .24) & ((variation[:, 6] > .60) | spires)
    grade, clearance = occupy(face, x, y, left, right, variation[:, 9])
    upper = grade > 1500
    old = np.minimum(height, 108 + 280 * demand + 56 * variation[:, 8])
    height = np.where(upper, crown_height(corners, right-left, demand, variation), np.minimum(old, clearance))
    vertices, faces, metres, materials, ranges = [], [], [], [], {}
    vertex_base = face_base = 0
    for stepped in (False, True):
        use = chosen & (terrace == stepped)
        if not use.any():
            continue
        world, altitude, style = _dimensions(corners[use], left[use], right[use], height[use], demand[use],
                                            variation[use], spires[use], stepped, grade[use])
        levels = world.shape[1]
        shell_faces = SHELLS[levels]
        count = len(world)
        for n, (i, k) in enumerate(zip(ids[use], style)):
            plinth, base, shell, roof = plan[k]
            rim = ("iron", "edge", "iron", "edge") if stepped else ()
            materials.extend((plinth, *base, *((shell,) * 4), *rim, *((shell,) * 4), roof))
            ranges[f"district:globe:{FACES[face][0]}:{i % CELLS},{i // CELLS}"] = (
                face_base + n * len(shell_faces), face_base + (n + 1) * len(shell_faces))
        vertices.append(world.reshape(-1, 3).astype(np.float32))
        indices = vertex_base + np.arange(count, dtype=np.int32) * levels * 4
        faces.append((shell_faces[None, :, :] + indices[:, None, None]).reshape(-1, 4))
        metres.append(_metres(world, altitude))
        vertex_base += count * levels * 4
        face_base += count * len(shell_faces)
    return GlobeBatch(name, np.concatenate(vertices), np.concatenate(faces), tuple(materials),
                      np.concatenate(metres), ranges)


def build(raw, seed=1979):
    """Yield spatial batches with world vertices and loop-ordered metre UVs."""
    raw = np.asarray(raw)
    if raw.ndim != 3 or raw.shape[2] != 4 or min(raw.shape[:2]) < 2:
        raise ValueError("Globe geometry needs a linear H × W × 4 city light atlas.")
    for face, (label, *_basis) in enumerate(FACES):
        world = _face_corners(face)
        for y0 in range(0, CELLS, BATCH_CELLS):
            for x0 in range(0, CELLS, BATCH_CELLS):
                x, y = np.meshgrid(np.arange(x0, min(x0 + BATCH_CELLS, CELLS)),
                                   np.arange(y0, min(y0 + BATCH_CELLS, CELLS)))
                x, y = x.ravel(), y.ravel()
                corners = world[y[:, None] + CORNERS[None, :, 1], x[:, None] + CORNERS[None, :, 0]]
                name = f"Globe.{label}.{x0 // BATCH_CELLS}.{y0 // BATCH_CELLS}"
                batch = _batch(raw, face, x, y, corners, seed, name)
                if batch is not None:
                    yield batch
