"""Check the indexed ground and the projected street apron without Blender."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1] / "scenes"))
from synth_borg.architecture import static_batches
from synth_borg.fabric import RADIUS
from synth_borg.layout import plane
from synth_borg.substrate import GRADE, skin


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def norm(p):
    return np.sqrt(dot(p, p))


def faces(f, diagonal):
    winding = ((0, 1, 2), (2, 3, 0)) if diagonal == 0 else ((0, 1, 3), (1, 2, 3))
    return f[:, winding].reshape(-1, 3)


def extrema(vertices, triangles):
    """Measure radial minima at interior projections and at the nearest point on each perimeter."""
    a, b, c = vertices[triangles].transpose(1, 0, 2)
    ab, ac = b - a, c - a
    normal = np.cross(ab, ac)
    determinant = dot(normal, a)
    assert determinant.min() > 0
    reciprocal = 1 / dot(normal, normal)
    u = (dot(ac, ab) * dot(a, ac) - dot(ac, ac) * dot(a, ab)) * reciprocal
    v = (dot(ab, ac) * dot(a, ab) - dot(ab, ab) * dot(a, ac)) * reciprocal
    closest = determinant * np.sqrt(reciprocal)
    outside = (u < 0) | (v < 0) | (u + v > 1)
    if outside.any():
        boundary = []
        for p, q in ((a, b), (b, c), (c, a)):
            x, d = p[outside], (q - p)[outside]
            boundary.append(norm(x + np.clip(-dot(x, d) / dot(d, d), 0, 1)[:, None] * d))
        closest[outside] = np.minimum.reduce(boundary)
    ra, rb, rc = norm(a), norm(b), norm(c)
    denominator = ra * rb * rc + dot(a, b) * rc + dot(a, c) * rb + dot(b, c) * ra
    angle = 2 * np.arctan2(determinant, denominator).sum()
    return float(closest.min() - RADIUS), float(max(ra.max(), rb.max(), rc.max()) - RADIUS), float(angle)


def unit(points):
    return points / norm(points)[:, None]


def edges(vertices, quads, closed):
    a = quads.ravel().astype(np.int64)
    b = np.roll(quads, -1, axis=1).ravel().astype(np.int64)
    code = np.minimum(a, b) * len(vertices) + np.maximum(a, b)
    _, first, count = np.unique(code, return_index=True, return_counts=True)
    assert (a != b).all() and count.max() == 2
    keys = code[first[count == 1]]
    shared = np.argsort(code)[np.repeat(count == 2, count)].reshape(-1, 2)
    assert np.array_equal(a[shared[:, 0]], b[shared[:, 1]])
    if not closed:
        return np.unique(np.r_[keys // len(vertices), keys % len(vertices)])
    assert not keys.size and len(vertices) - len(count) + len(quads) == 2
    centre = vertices[quads].mean(1)
    axis = np.argmax(abs(centre), axis=1)
    region = axis + 3 * (centre[np.arange(len(centre)), axis] < 0)
    pairs = region[shared // 4]
    seam = shared[pairs[:, 0] != pairs[:, 1], 0]
    return len(count), a[seam], b[seam]


class Rays:
    """Index triangle bounds near the nominal surface. Intersect the actual triangles in 3D."""

    def __init__(self, vertices, triangles, pitch):
        self.pitch = pitch
        self.mesh = vertices[triangles]
        low = np.floor((self.mesh.min(1) - 9) / pitch).astype(int)
        high = np.floor((self.mesh.max(1) + 9) / pitch).astype(int)
        cells, triangles = [], []
        for offset in np.ndindex(tuple((high - low).max(0) + 1)):
            tile = low + offset
            indices = np.flatnonzero((tile <= high).all(1))
            cells.append(self._key(tile[indices]))
            triangles.append(indices)
        codes = np.concatenate(cells)
        order = codes.argsort()
        self.codes = codes[order]
        self.index = np.concatenate(triangles)[order]

    @staticmethod
    def _key(tile):
        return (tile[:, 0] * 1024 + tile[:, 1]) * 1024 + tile[:, 2]

    def hit(self, origin, target):
        keys = self._key(np.floor(target / self.pitch).astype(int))
        first = np.searchsorted(self.codes, keys)
        size = np.searchsorted(self.codes, keys, "right") - first
        rays = np.repeat(np.arange(len(first)), size)
        offsets = np.arange(len(rays)) - (np.cumsum(size) - size)[rays]
        near = np.full(len(target), np.inf)
        far = np.full(len(target), -np.inf)
        direction = unit(target - origin)
        for start in range(0, len(rays), 65536):
            group = slice(start, start + 65536)
            sample = rays[group]
            slots = self.index[first[sample] + offsets[group]]
            a, b, c = self.mesh[slots].transpose(1, 0, 2)
            ab, ac = b - a, c - a
            delta, line = origin[sample] - a, direction[sample]
            edge, cross = np.cross(line, ac), np.cross(delta, ab)
            with np.errstate(divide="ignore", invalid="ignore"):
                det = dot(ab, edge)
                u = dot(delta, edge) / det
                v = dot(line, cross) / det
                t = dot(ac, cross) / det
                mask = (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1 + 1e-8) & (t > 0)
            np.minimum.at(near, sample[mask], t[mask])
            np.maximum.at(far, sample[mask], t[mask])
        valid = np.isfinite(near)
        assert np.all(far[valid] - near[valid] < 1e-4)
        height = np.full(len(target), -np.inf)
        height[valid] = norm(origin[valid] + near[valid, None] * direction[valid]) - RADIUS
        return height


def directions(vertices, first, second, seed):
    midpoint = (vertices[first] + vertices[second]) / 2
    side = unit(np.cross(midpoint, vertices[first] - vertices[second])) * .012
    lat = np.linspace(-np.pi / 2, np.pi / 2, 257)
    angles = np.arange(64) * (2 * np.pi / 64)
    return {
        "seams": unit(np.vstack((midpoint, midpoint - side, midpoint + side, vertices[np.union1d(first, second)]))),
        "axes": np.vstack((np.eye(3), -np.eye(3))),
        "poles": unit(np.vstack([np.column_stack((np.cos(angles) * distance, np.full(64, y * RADIUS),
                                                   np.sin(angles) * distance))
                                 for y in (-1, 1) for distance in (.01, 1, 50)])),
        "date_line": unit(np.vstack([np.column_stack((np.full(len(lat), x), RADIUS * np.sin(lat),
                                                       -RADIUS * np.cos(lat))) for x in (-.02, 0, .02)])),
        "random": unit(np.random.default_rng(seed).normal(size=(8192, 3))),
    }


def crossings(index, street, original):
    crossing = np.arange(1976., 2161., 2.)
    paths = []
    for side in (-1, 1):
        for along in (-1989, -1802, -1186, -453, 0, 373, 912, 1741, 1980):
            flat = np.full_like(crossing, along)
            paths.extend(((flat, side * crossing), (side * crossing, flat)))
        for sign in (-1, 1):
            paths.append((side * crossing, sign * crossing))
    x, y = np.array(paths).transpose(1, 0, 2)
    u, v = plane(x.ravel(), y.ravel())
    radial = unit(np.column_stack((u, v, np.full(len(u), RADIUS))))
    target = radial * RADIUS
    tangent = unit(np.cross(radial, [0., 1., 0.]))

    def fly(eye, aim):
        ground = index.hit(eye, aim)
        assert np.isfinite(ground).all()
        return np.maximum(ground, street.hit(eye, aim)).reshape(x.shape)

    eye = target + radial * 1.65 + tangent * 3.2
    heights = fly(eye, target)
    assert (heights[:, 0] > GRADE).all() and (heights[:, -1] < GRADE + .01).all()
    repeated = fly(eye[::-1], target[::-1]).ravel()[::-1]
    assert np.array_equal(heights.ravel(), repeated)
    step = np.abs(np.diff(heights, axis=1))
    old = np.maximum(index.hit(eye, target), original.hit(eye, target)).reshape(x.shape)
    old_step = np.abs(np.diff(old, axis=1))
    return dict(paths=len(paths), positions=heights.size, repeat_delta_m=float(np.max(abs(heights.ravel() - repeated))),
                max_step_per_2m=float(step.max()), ungraded_step_per_2m=float(old_step.max()),
                extent_m=[float(heights.min()), float(heights.max())])


def check(resolution, seed):
    world, quads, uv = skin(resolution)
    assert np.isfinite(world).all() and np.isfinite(uv).all()
    assert world.shape == (6 * resolution**2 + 2, 3) and quads.shape == (6 * resolution**2, 4)
    assert quads.min() == 0 and quads.max() == len(world) - 1 and len(np.unique(quads)) == len(world)
    assert uv.shape == (len(quads), 4, 2)
    duv = np.roll(uv, -1, axis=1) - uv
    pitch = norm(duv)
    assert pitch.min() > 0 and np.linalg.det(duv[:, :2]).min() > 0
    digest = sha256()
    for original, repeat in zip((world, quads, uv), skin(resolution)):
        assert np.array_equal(original, repeat)
        digest.update(original.tobytes())
    vertices = world.astype(float) + (0, 0, RADIUS)
    edge_count, first, second = edges(vertices, quads, True)
    assert len(first) == 12 * resolution
    probes = directions(vertices, first, second, seed)
    surface = static_batches()["Street"]
    points, remap = np.unique(np.asarray(surface.v), axis=0, return_inverse=True)
    pavement = remap.ravel()[np.asarray(surface.f)]
    border = edges(points, pavement, False)
    inside = np.max(abs(points[:, :2]), axis=1) <= 2016
    original = pavement[inside[pavement].all(1)]
    positions = points.copy()
    positions[:, 0], positions[:, 1] = plane(points[:, 0], points[:, 1])
    positions[:, 2] = RADIUS
    positions = unit(positions) * (RADIUS + points[:, 2:3])
    positions = (positions - (0, 0, RADIUS)).astype(np.float32).astype(float) + (0, 0, RADIUS)
    results = []
    for split in (0, 1):
        triangles = faces(quads, split)
        low, high, angle = extrema(vertices, triangles)
        assert abs(angle - 4 * np.pi) < 1e-9 and max(GRADE - low, high - GRADE) < 1, (angle, low, high)
        rays = Rays(vertices, triangles, 384)
        error = 0.
        for label, direction in probes.items():
            target = direction * RADIUS
            for height in (2., 24000.):
                hits = rays.hit(target + height * direction, target)
                assert np.isfinite(hits).all(), (label, height, np.count_nonzero(~np.isfinite(hits)))
                assert hits.min() >= low - 1e-5 and hits.max() <= high + 1e-5
                if height == 2:
                    near = hits
                else:
                    error = max(error, float(np.max(abs(hits - near))))
        assert error < 1e-5, error
        street = Rays(positions, faces(pavement, split), 96)
        transition = crossings(rays, street, Rays(positions, faces(original, split), 96))
        results.append(dict(height_m=[low, high], sag_m=GRADE-low, steradians=angle,
                            revisit_from_altitude_m=error, crossing=transition))
    assert points[border, 2].max() < min(item["height_m"][0] for item in results), "Street rim above the ground"
    assert all(item["crossing"]["max_step_per_2m"] < item["crossing"]["ungraded_step_per_2m"] for item in results)
    return dict(seed=seed, resolution=resolution, vertices=len(vertices), quads=len(quads), edges=edge_count,
                seam_edges=len(first), extent_m=np.ptp(vertices, axis=0).tolist(),
                uv_edge_m=[float(pitch.min()), float(pitch.max())], samples={k: len(v) for k, v in probes.items()},
                street_edge_sites=len(border), street_rim_high_m=float(points[border, 2].max()),
                sha256=digest.hexdigest(), diagonals=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resolution", type=int, default=128)
    parser.add_argument("--seed", type=int, default=9079)
    args = parser.parse_args()
    print(json.dumps(check(args.resolution, args.seed), indent=2))
