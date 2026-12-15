"""Audit the static city at survey scale and follow major loads on the projected geometry."""

from collections import defaultdict
from functools import lru_cache
import json
from math import remainder
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scenes"))
from synth_borg.architecture import static_batches
from synth_borg.fabric import RADIUS
from synth_borg.layout import plane
from synth_borg import supports
from synth_borg.traffic import BLOCK


def _project(vertices):
    v = np.asarray(vertices, dtype=np.float64).copy()
    v[:, 0], v[:, 1] = plane(v[:, 0], v[:, 1])
    radii = RADIUS + v[:, 2].copy()
    v[:, 2] = RADIUS
    v *= (radii / np.linalg.norm(v, axis=1))[:, None]
    v[:, 2] -= RADIUS
    return v.astype(np.float32).astype(np.float64)


@lru_cache(maxsize=None)
def _skin(count, reverse):
    n = count // 2
    faces = []
    if count == 4:
        faces = [(0, 1, 2), (0, 2, 3)]
    else:
        for i in range(n):
            j = (i + 1) % n
            faces.extend(((i, j, j+n), (i, j+n, i+n)))
        for base in (0, n):
            faces.extend((base, base+i, base+i+1) for i in range(1, n-1))
    indices = np.asarray(faces)
    if reverse:
        n = 4 if count == 4 else count // 2
        indices = (indices // n + 1) * n - 1 - indices % n
    return indices


def _intersects(p, q):
    if np.any(p.max(0) < q.min(0)) or np.any(q.max(0) < p.min(0)):
        return False
    if (np.abs(p[:, None] - q).max(2) < 1e-5).sum() >= 3:
        return True
    return _crossing(p, q, False) and _crossing(p, q, True)


def _crossing(p, q, reverse):
    """Use edge crossings in both directions and a final containment ray for nested solids."""
    for source, target in ((p, q), (q, p)):
        triangles = target[_skin(len(target), reverse)]
        a, b, c = triangles.transpose(1, 0, 2)
        edges = source[_skin(len(source), reverse)]
        start = edges.reshape(-1, 3)
        rays = np.roll(edges, -1, axis=1).reshape(-1, 3) - start
        start = np.vstack((start, source[0]))
        rays = np.vstack((rays, (1, .271, .613)))
        normal = np.cross(rays[:, None], c-a)
        det = np.einsum("ijk,jk->ij", normal, b-a)
        relative = start[:, None] - a
        cross = np.cross(relative, b-a)
        with np.errstate(invalid="ignore", divide="ignore"):
            u = np.einsum("ijk,ijk->ij", relative, normal) / det
            v = np.einsum("ijk,ik->ij", cross, rays) / det
            distance = np.einsum("ijk,jk->ij", cross, c-a) / det
            hits = (u >= 0) & (v >= 0) & (u + v <= 1) & (distance >= 0)
        if (hits[:-1] & (distance[:-1] <= 1)).any() or (len(target) > 4 and hits[-1].sum() % 2):
            return True
    return False


def projected(batches, originals):
    """Check each bearing, its shaft and its downward path independently of the survey contact graph."""
    street, buildings = defaultdict(list), defaultdict(list)
    for label, batch in batches.items():
        if label == "Street" or label.startswith("District."):
            grid = street if label == "Street" else buildings
            for part in supports._parts(label, batch):
                if grid is buildings and part.bounds[2] > 220:
                    continue
                for cell in supports._cells(part.bounds):
                    grid[cell].append(part)

    @lru_cache(maxsize=None)
    def mesh(part):
        return _project(part.v)

    @lru_cache(maxsize=None)
    def seated(part):
        vertices = mesh(part)
        radial = np.linalg.norm(vertices + (0, 0, RADIUS), axis=1) - RADIUS
        if radial.min() < -9 and radial.max() > -7:
            return True
        grid = street if radial.min() < -.08 else buildings
        hosts = {other for cell in supports._cells(part.bounds, 18) for other in grid[cell]
                 if other.bounds[2] < part.bounds[2] or grid is street}
        for host in sorted(hosts, key=lambda candidate: candidate.bounds[2]):
            if _intersects(vertices, mesh(host)) and (grid is street or seated(host)):
                return True
        return False

    failed = []
    counts = defaultdict(int)
    for label in ("Access", "Freight loop"):
        parts = list(supports._parts(label, batches[label]))
        added = [p for p in parts if p.key >= len(originals[label])]
        decks, spans, cables, rails, lower = [], [], [], [], []
        for i, p in enumerate(parts):
            if p.key >= len(originals[label]):
                break
            x, y, z, u, v, h = p.bounds
            if label == "Access":
                if p.material == "hull" and abs(v-y-16) < 1e-5 and abs(h-z-6) < 1e-5:
                    decks.append(p)
                if p.material == "hull" and abs(v-y-5.5) < 1e-5 and abs(z-54.4) < 1e-5:
                    rails.append(p)
                if p.material == "black" and abs(v-y-3.7) < 1e-5 and abs(z-53.1) < 1e-5:
                    lower.append(p)
                if p.material == "iron" and abs(u-x-3.42) < 1e-5 and abs(h-54) < 1e-5:
                    counts["rail_posts"] += 1
                    brace = parts[i-1]
                    links = [beam for beam in lower if _intersects(mesh(brace), mesh(beam))]
                    if not (seated(p) and _intersects(mesh(p), mesh(brace)) and
                            any(_intersects(mesh(link), mesh(rail)) for link in links for rail in rails)):
                        failed.append(("rail", p.bounds))
                if p.material == "iron" and abs(u-x-.46) < 1e-5 and abs(v-y-.46) < 1e-5 and z < 0:
                    counts["light_posts"] += 1
                    if not (seated(p) and _intersects(mesh(p), mesh(parts[i+1]))):
                        failed.append(("lamp", p.bounds))
            elif p.material == "hull":
                spans.append(p)
            elif u-x > 220 and h > 210:
                cables.append(p)
        if label == "Access":
            for left, right in zip(decks, decks[1:]):
                if abs(left.bounds[3] - right.bounds[0]) < 1e-5:
                    counts["bridge_seams"] += 1
                    if not _intersects(mesh(left), mesh(right)):
                        failed.append(("seam", left.bounds))
        else:
            for left, right in zip(spans, spans[1:]):
                if np.linalg.norm(left.v[4:].mean(0) - right.v[:4].mean(0)) < 1e-5:
                    counts["ring_seams"] += 1
                    if not _intersects(mesh(left), mesh(right)):
                        failed.append(("ring seam", left.bounds))
            assert len(cables) == 3
        for i, stem in enumerate(added):
            if stem.material != "industrial":
                continue
            k = i + (2 if added[i+1].material == "hull" else 1)
            cap, seat = added[k:k+2]
            counts["shafts"] += 1
            if not seated(stem):
                failed.append(("base", stem.bounds))
            if not _intersects(mesh(cap), mesh(stem)) or not _intersects(mesh(cap), mesh(seat)):
                failed.append(("cap", cap.bounds))
            if label == "Access":
                counts["bridge_ends"] += 1
                if not any(_intersects(mesh(seat), mesh(deck)) for deck in decks):
                    failed.append(("deck", seat.bounds))
            elif seat.material == "hull":
                counts["ring_posts"] += 1
                if not any(_intersects(mesh(seat), mesh(span)) for span in spans):
                    failed.append(("ring", seat.bounds))
            else:
                grip = added[k+2]
                counts["cable_posts"] += 1
                if not _intersects(mesh(seat), mesh(grip)) or not all(
                        _intersects(mesh(grip), mesh(cable)) for cable in cables):
                    failed.append(("cable", grip.bounds))
    assert counts["bridge_ends"] == 48 and counts["bridge_seams"] == 168
    assert counts["ring_posts"] == 23 and counts["ring_seams"] == 144 and counts["cable_posts"] == 4
    assert counts["rail_posts"] == 60 and counts["light_posts"] == 1488
    assert not failed, failed[:10]
    return dict(counts, failed=failed)


def check(batches):
    before = supports.audit(batches)
    before = {key: before[key] for key in ("pieces", "grounded", "unsupported", "clusters")}
    originals = {name: np.asarray(batch.v) for name, batch in batches.items()}
    faces = {name: len(batch.f) for name, batch in batches.items()}
    start = perf_counter()
    result = supports.brace(batches)
    seconds = perf_counter() - start
    after = supports.audit(batches)
    tightest, lowest = float("inf"), float("inf")
    vertices = polygons = 0
    bearings = set()
    for name, batch in batches.items():
        original = originals[name]
        new = np.asarray(batch.v)
        n = len(original)
        assert len(batch.f) == len(batch.m) >= faces[name] and np.isfinite(new).all()
        assert np.array_equal(new[:n, :2], original[:, :2])
        moved = new[:n, 2] != original[:, 2]
        assert np.all(new[:n, 2][moved] < original[:, 2][moved])
        elevated = moved & (original[:, 2] > .62)
        if elevated.any():
            assert name.startswith("District.")
            assert np.allclose(original[elevated, 2] - new[:n, 2][elevated], .5)
        vertices += len(new) - n
        polygons += len(batch.f) - faces[name]
        if len(new) == n:
            continue
        for part in supports._parts(name, batch):
            if part.key < n:
                continue
            x, y, z, u, v, h = part.bounds
            dx = abs(remainder((x + u) / 2, BLOCK)) - (u - x) / 2
            dy = abs(remainder((y + v) / 2, BLOCK)) - (v - y) / 2
            if min(dx, dy) < 38:
                lowest = min(lowest, z)
                assert z > 175, (name, part.bounds)
            if z <= 175:
                tightest = min(tightest, dx, dy)
            if name == "Access" and part.material == "black" and abs(u - x - 21) < 1e-6:
                bearings.add(((x + u) / 2, (y + v) / 2, z))
    assert result["bridges"] == 24 and len(bearings) == 48
    assert all((x - 2 * remainder(x, BLOCK), y, z) in bearings for x, y, z in bearings)
    assert not result["failed"] and after["unsupported"] == 0, (result, after)
    return dict(before=before, after=after, added_vertices=vertices, added_faces=polygons,
                min_support_offset_m=tightest, lowest_crossing_m=lowest, bearings=len(bearings),
                build_supports_s=round(seconds, 3), projected=projected(batches, originals), **result)


if __name__ == "__main__":
    print(json.dumps(check(static_batches()), indent=2))
