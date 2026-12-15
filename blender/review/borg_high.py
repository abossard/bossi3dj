"""Check the built cores, bridge bearings and low clearance without Blender."""

import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender/scenes"))

from synth_borg.architecture import Batch
from synth_borg.high_city import _core, _ends, _guard_levels, _profile, _span_geometry, build
from synth_borg.layout import plane
from synth_borg.high_city import stacks
from synth_borg.supports import audit
from synth_borg.camera import descent,shot,unproject
from synth_borg.section import clear
from synth_borg.section import spans, towers


def bounds(unit, volume):
    points = np.asarray(unit.v)
    low, high = map(np.asarray, volume.bounds)
    assert ((points >= low - 1e-7) & (points <= high + 1e-7)).all(), volume.id
    assert np.isclose(points[:, 2].min(), volume.bottom), volume.id
    assert np.isclose(points[:, 2].max(), volume.top), volume.id


def bearings(parts, elevations, points):
    for z in elevations:
        for bottom, top in parts:
            if bottom[0, 2] <= z <= top[0, 2]:
                t = (z - bottom[0, 2]) / (top[0, 2] - bottom[0, 2])
                ring = bottom[:, :2] * (1 - t) + top[:, :2] * t
                edges = np.roll(ring, -1, axis=0) - ring
                for point in points:
                    delta = point - ring
                    cross = edges[:, 0] * delta[:, 1] - edges[:, 1] * delta[:, 0]
                    assert (cross > np.linalg.norm(edges, axis=1)).all(), (point, z)
                    projected = np.column_stack(plane(ring[:, 0], ring[:, 1]))
                    rays = np.roll(projected, -1, axis=0) - projected
                    offset = plane(*point) - projected
                    assert (rays[:, 0] * offset[:, 1] - rays[:, 1] * offset[:, 0] > 0).all(), (point, z)
                break
        else:
            raise AssertionError(f"No solid at {z:.2f} m")


def check(audit):
    guards = _guard_levels()
    tower_parts = {}
    body_faces = 0
    for cell, core in towers().items():
        unit = Batch()
        level, outline, _, _ = _profile(cell, core, guards[cell])
        _core(unit, cell, core, guards[cell])
        bounds(unit, core)
        points = np.asarray(unit.v)
        width = len(outline)
        tower_parts[cell] = points[:(len(level)-1)*2*width].reshape(-1, 2, width, 3)
        body_faces += len(unit.f)

    for span in spans():
        unit = Batch()
        a, b, axis = _ends(span)
        _span_geometry(unit, span, axis)
        bounds(unit, span)
        assert span.bottom > 300, span.id
        points = np.asarray(unit.v)
        for cell, end in zip((a, b), (span.bounds[0][axis], span.bounds[1][axis])):
            ends = np.unique(points[np.isclose(points[:, axis], end, atol=1e-7, rtol=0), :2], axis=0)
            assert len(ends) >= 2, span.id
            bearings(tower_parts[cell], (span.bottom, span.top), ends)

    for q in np.linspace(0,1,256):
        p = unproject(descent(q)[0])
        assert clear(p,p,8), (q,p)
    for i in range(400):
        for view in (8,9):
            eye,aim,_,_=shot(view,i*.5,None,{})
            points=[unproject(np.array(eye)*(1-t)+np.array(aim)*t) for t in np.linspace(0,.9,13)]
            assert all(clear(a,b,5) for a,b in zip(points,points[1:])),(view,i)
    chimneys=list(stacks())
    assert chimneys and all(pos[2]<max(o.top for o in towers().values()) for _,pos,_,_ in chimneys)
    city = build()
    assert len(city.f) == len(city.m) < 150_000
    assert body_faces < len(city.f)
    assert np.isfinite(city.v).all()
    result = audit({"High city": city})
    assert result["unsupported"] == 0, result
    return dict(cores=len(towers()), stacks=len(chimneys), crossings=len(spans()), faces=len(city.f),
                vertices=len(city.v), core_faces=body_faces, bridge_faces=len(city.f)-body_faces,
                loft_materials=sorted(set(city.m)), height=max(core.top for core in towers().values()), **result)


if __name__ == "__main__":
    print(json.dumps(check(audit), indent=2))
