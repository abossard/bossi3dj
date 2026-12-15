"""Measure the closed solids, lamp apertures and silhouettes of all fleet meshes."""

from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scenes"))
from synth_borg.vehicles import VEHICLE_SIZE, vehicle
from synth_borg.exchange import QUEUE,commuter,commuter_pose


def silhouettes(vertices, faces, size):
    for dx, dy, dz in ((0,-1,0), (1,0,0), (0,0,1), (1,-1,.49), (-1,1,.25), (.27,-1,.72)):
        right = np.array((-dy, dx, 0)) if dx or dy else np.array((1, 0, 0))
        up = np.cross(right, (dx, dy, dz))
        axes = np.array((right, up), dtype=float).T
        axes /= np.linalg.norm(axes, axis=0)
        scale = 640 / (size @ abs(axes)).max()
        extent = np.ceil(size @ abs(axes) * scale + 4).astype(int)
        points = np.rint(vertices @ axes * scale + extent / 2).astype(int).tolist()
        image = Image.new("1", tuple(extent))
        draw = ImageDraw.Draw(image)
        for face in faces:
            draw.polygon([tuple(points[i]) for i in face], 1)
        yield np.asarray(image)


def lamp_faces(vertices, faces, materials, triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    dx, dy, dz = (b-a).T
    ex, ey, ez = (c-a).T
    area = dx * ez - ex * dz
    apertures = Counter()
    for face, key in zip(faces, materials):
        if key not in ("tail", "headlamp"):
            continue
        sign = -1 if key == "tail" else 1
        points = vertices[list(face)]
        normal = np.cross(points[1] - points[0], points[2] - points[0])
        assert sign * normal[1] > 0 and np.ptp(points[:,1]) < 1e-8
        x, y, z = points.mean(0)
        width, _, height = np.ptp(points, axis=0)
        for u, v in ((0, 0), (.25, 0), (-.25, 0), (0, .25), (0, -.25)):
            rx, rz = x + u * width - a[:, 0], z + v * height - a[:, 2]
            with np.errstate(divide="ignore", invalid="ignore"):
                s = (rx * ez - ex * rz) / area
                t = (dx * rz - rx * dz) / area
                mask = (abs(area) > 1e-10) & (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1 + 1e-8)
            front = sign * (a[mask, 1] + s[mask] * dy[mask] + t[mask] * ey[mask])
            assert abs(max(front) - sign * y) < 1e-6, (key, (x, y, z), u, v, max(front))
        apertures[key] += 1
    return apertures


def attached(triangles, starts):
    solids = np.split(triangles, starts[1:])
    points = [np.unique(t.reshape(-1, 3), axis=0) for t in solids]
    bounds = [(v.min(0), v.max(0)) for v in points]
    ray = np.array((.013, 1., .052))

    def inside(i, j):
        lo, hi = bounds[j]
        p = points[i]
        tests = p[((p >= lo) & (p <= hi)).all(axis=1)]
        if not len(tests):
            return False
        a, b, c = solids[j].transpose(1, 0, 2)
        h = np.cross(ray, c - a)
        denominator = np.einsum("ij,ij->i", b - a, h)
        s = tests[::1 + len(tests) // 64, None] - a
        q = np.cross(s, b - a)
        with np.errstate(divide="ignore", invalid="ignore"):
            u = np.einsum("ijk,jk->ij", s, h) / denominator
            v = np.einsum("ijk,k->ij", q, ray) / denominator
            t = np.einsum("ijk,jk->ij", q, c - a) / denominator
            hits = (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= -1e-6)
        return (hits.sum(1) % 2).any()

    queue = [0]
    loose = set(range(1, len(solids)))
    while queue:
        i = queue.pop()
        for j in list(loose):
            if (bounds[i][1] < bounds[j][0]).any() or (bounds[i][0] > bounds[j][1]).any():
                continue
            if inside(i, j) or inside(j, i):
                loose.remove(j)
                queue.append(j)
    assert not loose, loose


def measure(kind, detail):
    points, faces, materials = vehicle(kind, detail)
    vertices = np.asarray(points)
    size = np.asarray(VEHICLE_SIZE[kind])
    radius = np.linalg.norm(vertices, axis=1).max()
    assert np.isfinite(vertices).all() and len(faces) == len(materials)
    assert np.allclose(vertices.max(0), size/2) and np.allclose(vertices.min(0), -size/2)
    assert radius < {"ground": 4.68, "car": 4.68, "transit": 11.75, "freight": 16.14}[kind]
    edges = Counter()
    indices, starts = [], []
    last = -1
    for face in faces:
        assert len(set(face)) == len(face)
        if min(face) > last:
            starts.append(len(indices))
        last = max(last, max(face))
        edges.update(zip(face, face[1:] + face[:1]))
        indices.extend((face[0], i, j) for i, j in zip(face[1:], face[2:]))
    assert all(count == edges[j, i] == 1 for (i, j), count in edges.items())
    triangles = vertices[indices]
    a, b, c = triangles.transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    areas = np.linalg.norm(normals, axis=1) / 2
    assert areas.min() > 1e-10
    volumes = np.add.reduceat(np.einsum("ij,ij->i", a, normals), starts) / 6
    assert volumes.min() > 1e-10, (kind, detail, volumes)
    attached(triangles, starts)
    lamps = lamp_faces(vertices, faces, materials, triangles)
    assert lamps["tail"] >= 2 and lamps["headlamp"] == 2
    from synth_borg.vehicles import lamp_mounts
    mounts=lamp_mounts(vertices,faces,materials)
    for side,sgn in (("left",-1),("right",1)):
        for label,direction in (("tail",-1),("headlamp",1)):
            x,y,z=mounts[label+"_"+side]
            assert x*sgn>0 and abs(y-direction*size[1]*.5)<.04 and abs(z)<size[2]*.5
    return dict(vertices=len(points), faces=len(faces), triangles=len(indices), radius_m=round(float(radius), 4),
                solids=len(starts), min_area_mm2=round(float(areas.min())*1e6, 6), lamps=lamps), tuple(silhouettes(vertices, faces, size))


if __name__ == "__main__":
    for i in range(len(QUEUE)):
        points,faces,materials=commuter(i)
        assert len(faces)==len(materials) and np.allclose(points,commuter_pose(i,0,0))
        for distance in np.linspace(0,2.9,65):
            posed=commuter_pose(i,distance)
            assert len(posed)==len(points) and np.isfinite(posed).all()
            assert abs(float(posed[:,2].min()))<.005,(i,distance,posed[:,2].min())
    for kind in VEHICLE_SIZE:
        close, masks = measure(kind, 2)
        rows = []
        for level in (0, 1):
            result, sample = measure(kind, level)
            result["overlap"] = [round(float((a & b).sum() / (a | b).sum()), 4) for a, b in zip(masks, sample)]
            assert min(result["overlap"]) >= (.90, .95)[level], (kind, level, result)
            rows.append(result)
        print(json.dumps({kind: rows + [close]}))
