"""Five-quad distance proxies for the occupied precinct plots."""

import numpy as np

from . import globe, precinct, terraces
from .beacons import WINDOW
from .neighbourhood import district


# Side keys of a proxy, darkest first, and the key of its roof: the fine roofs do not emit.
SIDES = ("panel", "industrial", "mass", "tower")
ROOF = "roof"


SHELL = np.array(((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                  (3, 0, 4, 7), (4, 5, 6, 7)), dtype=np.int32)


def _corners(rings, height, grain, style):
    """Fit four corners to each chamfered ring and retain the centre of its projected outline."""
    corner = .12 + grain[:, 3] * .22
    rear = np.where(style == 0, corner * .79, corner)
    nose = np.where(style == 2, .43 - .04 * grain[:, 5], corner)
    cuts = np.column_stack((rear, nose, corner, nose))
    extent = np.minimum(.977, 1.025 * np.sqrt(1 - .5 * (cuts * cuts).sum(1, keepdims=True)))
    ends = rings[:, (0, -1)]
    centres = (ends[:, :, 1:2] + ends[:, :, 5:6]) * .5
    mid = (ends[:, :, (7, 1, 3, 5)] + ends[:, :, ::2]) * .5
    points = centres + (mid - centres) * (extent / (1 - cuts))[:, None, :, None]
    if rings.shape[1] == 4:
        widths = np.linalg.norm(rings[:, 2:, 1] - rings[:, 2:, 5], axis=-1)
        points[:, 1] += (points[:, 1] - centres[:, 1]) * (.6 * (widths[:, 0] / widths[:, 1] - 1))[:, None, None]
    points += ends.mean(axis=2, keepdims=True) - points.mean(axis=2, keepdims=True)
    centre_height = height[:, (0, -1)].mean(axis=2)
    radial = np.linalg.norm(points - globe.CENTRE, axis=3)
    offset = np.where(centre_height[:, :, None] > 1500, radial - radial.mean(axis=2, keepdims=True), 0.)
    radii = globe.RADIUS + centre_height[:, :, None] + offset
    return globe._unit(points - globe.CENTRE) * radii[..., None] + globe.CENTRE


def build(raw, address, seed=1979):
    face, x, y = precinct._address(address)
    i, j, corners = precinct._patch_cells(address)
    ids, v, occupied, left, right, rx, ry, demand, _, _ = globe._plan(raw, face, i, j, corners, seed)
    low, high = precinct._slots(occupied, left, right, rx, ry, v)
    span = high - low
    eligible = (span.min(2) > .052) & (span.prod(2) > .011)
    if face == 0:
        parcel = low[:, :, None] + span[:, :, None] * globe.CORNERS
        eligible &= ~globe._near_local(globe._interpolate(corners, parcel)).any(2)
    cell, slot = np.nonzero(eligible)
    if not len(cell):
        return None
    grain = globe._random(face, ids[cell] * 6 + slot, seed + 49127 + 97 * face)
    upper = (slot == 0) & ((demand[cell] > .17) | (grain[:, 1] < .39))
    vertices = np.empty((len(cell), 8, 3), dtype=np.float32)
    order = np.argsort(upper, kind="stable")
    cell, slot, grain = cell[order], slot[order], grain[order]
    split = len(cell) - upper.sum()
    for group, tall in ((slice(None, split), False), (slice(split, None), True)):
        lot, positions = cell[group], slot[group]
        if not len(lot):
            continue
        grade, clearance = terraces.occupy(face, i[lot], j[lot], low[lot, positions], high[lot, positions], grain[group, 6])
        rings, heights, style = precinct._model(corners[lot], low[lot, positions], high[lot, positions],
                                                 demand[lot], grain[group], tall, grade, clearance)
        vertices[group] = _corners(rings, heights, grain[group], style).reshape(-1, 8, 3)
    faces = SHELL + np.arange(len(cell), dtype=np.int32)[:, None, None] * 8
    label = globe.FACES[face][0]
    parcels = zip(i[cell].tolist(), j[cell].tolist(), slot.tolist())
    districts = {f"precinct:{label}:{a},{b}:{s}": (5*n, 5*n+5) for n, (a, b, s) in enumerate(parcels)}
    quads = vertices[:, SHELL].astype(np.float64)
    area = _area(quads)
    keys = _keys(area[:, :4].sum(1), area[:, 4], list(districts), district(raw, address))
    side = np.linalg.norm(quads[:, :, 1] - quads[:, :, 0], axis=-1)
    rise = np.linalg.norm(quads[:, :, 3] - quads[:, :, 0], axis=-1)
    uv = np.zeros((len(cell), 5, 4, 2), dtype=np.float32)
    uv[:, :, (1, 2), 0] = side[..., None]
    uv[:, :, (2, 3), 1] = rise[..., None]
    return globe.GlobeBatch(f"Midrise.{label}.{x}.{y}", vertices.reshape(-1, 3),
                            faces.reshape(-1, 4), keys, uv.reshape(-1, 2), districts)


def _area(quads):
    """Area of each quad: half the cross product of its diagonals."""
    return .5 * np.linalg.norm(np.cross(quads[..., 2, :] - quads[..., 0, :], quads[..., 3, :] - quads[..., 1, :]), axis=-1)


def _keys(sides, roofs, ids, fine):
    """Keys of the proxies, so that the window flux of the patch equals the fine one (area x WINDOW weight).

    Each proxy takes the flux of its fine parcel, scaled so that the parcels carry the whole fine patch (streetside
    and headland included). A side key is chosen for each proxy in turn, the largest proxy first; the rest of the
    flux goes on to the next, so the smallest proxy takes the last step. The roof emits only when the brightest sides
    cannot carry the flux.
    """
    weight = np.array([WINDOW.get(k, 0.) for k in fine.m]) if fine is not None else np.zeros(0)
    flux = _area(fine.v[fine.f].astype(np.float64)) * weight if fine is not None else np.zeros(0)
    parcel = np.array([flux[slice(*fine.districts[k])].sum() if fine is not None and k in fine.districts else 0.
                       for k in ids])
    total = flux.sum()
    want = parcel * total / parcel.sum() if parcel.sum() > 0 else sides * total / max(sides.sum(), 1e-9)
    levels = np.array([WINDOW.get(k, 0.) for k in SIDES])
    keys, carry = [None] * len(sides), 0.
    for n in np.argsort(-sides, kind="stable"):
        area, roof, target = sides[n], roofs[n], want[n] + carry
        k = int(np.argmin(np.abs(area * levels - target)))
        carry = target - area * levels[k]
        top = ROOF
        if k == len(SIDES) - 1 and carry > 0:
            r = int(np.argmin(np.abs(roof * levels - carry)))
            top = SIDES[r] if levels[r] > 0 else ROOF
            carry -= roof * levels[r]
        keys[n] = (SIDES[k],) * 4 + (top,)
    return tuple(k for proxy in keys for k in proxy)
