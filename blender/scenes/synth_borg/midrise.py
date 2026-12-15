"""Five-quad distance proxies for the occupied precinct plots."""

import numpy as np

from . import globe, precinct, terraces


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
    return globe.GlobeBatch(f"Midrise.{label}.{x}.{y}", vertices.reshape(-1, 3),
                            faces.reshape(-1, 4), None, None, districts)
