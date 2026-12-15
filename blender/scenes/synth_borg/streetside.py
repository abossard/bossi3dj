"""Inhabited arcades along the open sides of the old outer decks."""

import numpy as np

from . import globe, precinct, terraces
from .layout import survey


# Cross sections start at the left foot and run around the facade.
ROOFS = np.array((
    ((0, 0), (1, 0), (1, .65), (.97, .72), (.51, 1), (.39, .99), (.035, .73), (0, .65)),
    ((0, 0), (1, 0), (1, .54), (.65, .58), (.65, 1), (.12, 1), (.12, .58), (0, .54)),
    ((0, 0), (1, 0), (1, .58), (.934, .79), (.712, 1), (.288, 1), (.066, .79), (0, .58)),
))
FRONT = np.array(((0, 1, 2, 7), (7, 2, 3, 6), (6, 3, 4, 5)), np.int32)
HALL = np.vstack((FRONT, 8 + FRONT[:, ::-1],
                  [(k, k+8, (k+1) % 8 + 8, (k+1) % 8) for k in range(8)])).astype(np.int32)
FACES = np.vstack((globe.SHELLS[5], HALL + 20, *(terraces.BOX + k for k in (36, 44, 52, 60))))


def _materials(wall, skin, roof, rail, lamp):
    return (
        "iron", wall, "iron", wall, "iron", "iron", "hull", "iron", "hull",
        wall, skin, wall, skin, rail, "hull", "iron", "hull", "deck",
        wall, rail, skin, wall, skin, wall, "iron", skin, roof, roof, roof, roof, roof, skin,
        "iron", skin, wall, wall, wall, roof,
        "black", rail, "iron", "hull", "iron", "deck",
        "black", lamp, "iron", "iron", "iron", "iron",
        "iron", "glass", rail, "industrial", rail, "deck",
    )


STYLES = (("industrial", "hull", "iron", "edge", "service"),
          ("tower", "panel", "roof", "brass", "cabin"),
          ("industrial", "tower", "roof", "brass", "amber"))
FINISH = tuple(_materials(*style[:-1], key) for style in STYLES for key in ("glass", style[-1]))

# Two cast ribs frame a recessed service duct. Both ribs taper away from the pier.
END = np.array(((0, 1, 2, 3), (4, 5, 6, 7), (9, 0, 3, 4), (9, 4, 7, 8)), np.int32)
SOFFIT = np.vstack((END[:, ::-1], END+10,
                    [(k, (k+1) % 10, (k+1) % 10+10, k+10) for k in range(10)],
                    terraces.BOX+20)).astype(np.int32)
LINING = tuple((wall, skin, wall, wall)*2 +
               (skin, "iron", "panel", "black", "hull", "iron", wall, wall, "iron", wall,
                vent, "iron", rail, "iron", rail, "black")
               for wall, skin, _, rail, lamp in STYLES for vent in ("black", lamp))


def _soffits(face, seed, ids, corners, neighbours, age, use, tier):
    n = len(tier)
    low, high = terraces._plate(neighbours, tier[:, None]+1, age)
    top = terraces.LEVELS[tier]
    exposed = neighbours[:, (2, 1, 3, 0)] <= tier[:, None]
    taper = np.where(exposed.all(1), .93, 1.)[:, None]
    slab = terraces._boxes(corners, low, high, top-terraces.SLAB+4*age, top, taper)
    grain = globe._random(face, ids, seed+813)
    cuts = globe._random(face, ids + tier*len(globe.FACES)*globe.CELLS**2, seed+971)
    edge = (exposed + cuts[:, :4]).argmax(1)
    base = slab[np.arange(n)[:, None], 0, (edge[:, None]+np.arange(4)) % 4]
    # Match the pier corner selected by terraces._batch, in the rotated frame.
    west, south = grain[:, 3] > .5, grain[:, 4] > .5
    pier = np.choose(edge, (west, south, ~west, ~south))
    deep = 68 + 24*age + 17*cuts[:, 4]
    depth = deep[:, None]*np.where(pier[:, None] == (np.arange(2) == 0), 1., .42+.25*cuts[:, 5:6])
    v = np.array((.012, .061, .239, .36, .64, .76, .93, .988, .988, .012))
    v = v + (cuts[:, 6:7]-.5)*np.array((0., .04, .11, .12, .12, .11, .04, 0., 0., 0.))
    u = np.array((.012, .988))[None, :, None]
    v = v[:, None, :]
    weights = np.stack(((1-u)*(1-v), u*(1-v), u*v, (1-u)*v), axis=-1)
    body = np.empty((n, 28, 3))
    shell = body[:, :20]
    shell[:] = weights.reshape(n, 20, 4) @ base
    drop = depth[:, :, None]*np.array((.32, 1., .93, .41, .41, .79, .87, .28, 0., 0.))
    drop[:, :, 8:] = -3.
    shell -= globe._unit(shell-globe.CENTRE)*drop.reshape(n, 20, 1)

    # Fit a vent or a small downward lens to the ceiling inside the duct.
    lit = cuts[:, 7] < .06+.19*age
    ceiling = shell[:, (3, 13, 14, 4)]
    scale = np.linalg.norm(ceiling[:, (1, 3)]-ceiling[:, :1], axis=2)
    span = np.where(lit[:, None], np.minimum((11., 2.4)/scale, .49), (.39, .53))
    centre = np.column_stack((.32+.36*cuts[:, 8], np.full(n, .5)))
    u, v = np.moveaxis(centre[:, None]+(globe.CORNERS-.5)*span[:, None], -1, 0)
    mount = np.stack(((1-u)*(1-v), u*(1-v), u*v, (1-u)*v), axis=-1) @ ceiling
    up = globe._unit(mount-globe.CENTRE)
    body[:, 20:24] = mount-up*np.where(lit, 2.6, 6.)[:, None, None]
    body[:, 24:] = mount+up*2.6
    facets = SOFFIT + np.arange(n, dtype=np.int32)[:, None, None]*body.shape[1]
    keys = tuple(k for style in 2*use + lit for k in LINING[style])
    return body, facets, keys


def _arcades(use, age, demand, tier, width, grain):
    # The same core lands in the rear of the same hall on successive decks.
    n = len(use)
    body = np.empty((n, 68, 3))
    left, right, front, back = (0, 3), (1, 2), (0, 1), (2, 3)

    def ring(k, a, b, c, d, height):
        p = body[:, k:k+4]
        p[:, left, 0] = np.broadcast_to(a, (n,))[:, None]
        p[:, right, 0] = np.broadcast_to(b, (n,))[:, None]
        p[:, front, 1] = np.broadcast_to(c, (n,))[:, None]
        p[:, back, 1] = np.broadcast_to(d, (n,))[:, None]
        p[:, :, 2] = np.broadcast_to(height, (n,))[:, None]

    drop = np.diff(np.r_[0., terraces.LEVELS])[tier]
    shoulder = 32 + grain[:, 2]*23
    reach = .27 + grain[:, 3]*.12
    ring(0, .073, reach, .62, .985, -drop-5.)
    ring(4, .09, reach, .44, .96, -shoulder-42-59*grain[:, 4])
    ring(8, .024, .92, .16, .96, -shoulder)
    ring(12, .018, .976, .122, .99, -13.)
    ring(16, 0, 1, 0, 1, .14)

    # Leave an open passage between the hall and the smaller shop.
    crown = (16 + 27*age + 11*demand + 25*grain[:, 5]) * np.choose(use, (1., .96, .75))
    shop = np.maximum(10., crown*(.42 + .45*grain[:, 6]))
    span = .43 + .18*grain[:, 7]
    gap = np.clip(3.2/width, .084 + .087*grain[:, 8], .19)
    x, z = np.moveaxis(ROOFS[use], -1, 0)
    hall = body[:, 20:36].reshape(n, 2, 8, 3)
    hall[:, :, :, 0] = (.025 + span[:, None]*x)[:, None]
    hall[:, 0, :, 1] = (.29 + .19*grain[:, 9])[:, None]
    hall[:, 1, :, 1] = .98
    hall[:, :, :, 2] = (z*(crown[:, None]+.7)-.7)[:, None]
    ring(36, .025+span+gap, .982, .39, .93, -.7)
    ring(40, .025+span+gap, .94, .39+.26*grain[:, 10], .93, shop)

    # The canopy bears on both buildings. Its inset lens has a dark metal case.
    sill = np.choose(use, (6.6, 4.1, 5.2)) + 1.2*grain[:, 11]
    ring(44, .047, .91, .072, .68, sill)
    ring(48, .047, .91, .072, .68, sill+1.45)
    sign = span + .025 + .5*gap
    half = np.minimum(.102, (2.5+3.7*grain[:, 12])/width)
    ring(52, sign-half, sign+half, .047, .12, sill+.34)
    ring(56, sign-half, sign+half, .047, .12, sill+1.08)

    # Project a glazed dispatch gallery from the flared bearing below the street.
    ring(60, .06, .71, .082, .33, -21.-.16*shoulder)
    ring(64, .06, .71+.19*grain[:, 13], .022, .33, -17.)
    return body


def _fronts(raw, face, seed, i, j, corners, neighbours, age, use, site, tier, edge):
    cells, index = np.unique(site, return_inverse=True)
    ids, _, _, _, _, rx, ry, demand, *_ = globe._plan(raw, face, i[cells], j[cells], corners[cells], seed)
    stride = globe.CELLS**2*len(globe.FACES)
    parcel = ids[index] + edge*stride
    grain = globe._random(face, parcel + tier*4*stride, seed+239)
    grain[:, (0, 1, 14)] = globe._random(face, parcel, seed+239)[:, (0, 1, 14)]
    age, use, demand = age[site], use[site], demand[index]
    low, high = terraces._plate(neighbours[site], tier[:, None]+1, age)
    order = (edge[:, None] + np.arange(4)) % 4
    rows = np.arange(len(site))[:, None]
    uv = terraces._rectangle(low, high)[rows, order]
    plate = globe._interpolate(corners[site], uv)
    # Work in the direction of the edge, with positive depth towards the street.
    # The larger side of a licensed crossing leaves both curbs and corners clear.
    lane = np.choose(edge, (rx[index], ry[index], 1-rx[index], 1-ry[index]))
    start = np.where(lane < .5, lane+.075, .18)
    end = np.where(lane >= .5, lane-.075, .82)
    length = (end-start)*(.66+.31*grain[:, 0])
    start += (end-start-length)*grain[:, 1]
    along = np.abs(uv[:, 1]-uv[:, 0]).sum(1)
    deep = np.abs(uv[:, 3]-uv[:, 0]).sum(1)
    offset = np.choose(edge, (low[:, 0], low[:, 1], 1-high[:, 0], 1-high[:, 1]))
    radius = globe.RADIUS + terraces.LEVELS[tier]
    width = length/along*np.linalg.norm(plate[:, 1]-plate[:, 0], axis=1)*radius
    body = _arcades(use, age, demand, tier, width, grain)
    mirrored = grain[:, 14] > .5
    body[mirrored, :, 0] = 1 - body[mirrored, :, 0]
    rim = .039 + .033*age
    u = ((start-offset)[:, None] + body[:, :, 0]*length[:, None])/along[:, None]
    v = (.027-rim[:, None] + body[:, :, 1]*.13)/deep[:, None]
    # Use the deck's actual corner chords, including their sag below the datum.
    weights = np.stack(((1-u)*(1-v), u*(1-v), u*v, (1-u)*v), axis=-1)
    world = weights @ plate
    world *= (radius[:, None] + body[:, :, 2])[..., None]
    world += globe.CENTRE
    faces = FACES + (np.arange(len(site), dtype=np.int32)*body.shape[1])[:, None, None]
    faces[mirrored] = faces[mirrored, :, ::-1]
    lit = grain[:, 15] < .36 + .35*age + .29*demand
    keys = tuple(k for style in 2*use + lit for k in FINISH[style])
    return world, faces, keys


def build(raw, address, seed=1979):
    """Return one streamed GlobeBatch for all old decks in a precinct patch."""
    face, x, y = precinct._address(address)
    i, j, corners = precinct._patch_cells(address)
    _, count, use, age, neighbours = terraces._cells(face, i, j)
    if face == 0:
        # Reserve the whole local landing band, including the outlying third-deck port.
        xy = globe.RADIUS*corners[..., :2]/corners[..., 2, None]
        clear = (np.hypot(*survey(xy[..., 0], xy[..., 1])) > 5500).all(1)
        count = count*clear
    tiers = np.arange(len(terraces.LEVELS))
    built = count[:, None] > tiers
    cell, level = np.nonzero(built)
    if not len(cell):
        return None
    site, tier, edge = np.nonzero(built[..., None] &
                                  (neighbours[:, None, (2, 1, 3, 0)] <= tiers[:, None]))
    label = globe.FACES[face][0]
    vertices, facets, materials, metres = [], [], [], []
    districts = {f"streetside:{label}:{i[s]},{j[s]}:{t}:{e}": (k*len(FACES), (k+1)*len(FACES))
                 for k, (s, t, e) in enumerate(zip(site, tier, edge))}
    if len(site):
        points, loops, keys = _fronts(raw, face, seed, i, j, corners, neighbours, age, use, site, tier, edge)
        terraces._push(vertices, facets, materials, metres, points.reshape(-1, 3), loops.reshape(-1, 4), keys)
    offset = len(materials)
    ids = j[cell]*globe.CELLS + i[cell]
    points, loops, keys = _soffits(face, seed, ids, corners[cell], neighbours[cell], age[cell], use[cell], level)
    terraces._push(vertices, facets, materials, metres, points.reshape(-1, 3), loops.reshape(-1, 4), keys)
    districts.update((f"soffit:{label}:{i[s]},{j[s]}:{t}", (offset+k*len(SOFFIT), offset+(k+1)*len(SOFFIT)))
                     for k, (s, t) in enumerate(zip(cell, level)))
    return globe.GlobeBatch(f"Streetside.{label}.{x}.{y}", np.concatenate(vertices), np.concatenate(facets),
                            tuple(materials), np.concatenate(metres), districts)
