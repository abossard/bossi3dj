"""Check near and mid-distance mesh selection on actual generated precincts without Blender."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scenes"))
from synth_borg import globe, midrise, neighbourhood, precinct


class Objects(dict):
    def __iter__(self):
        return iter(self.values())


class Object(dict):
    pass


class Vertices(np.ndarray):
    def foreach_get(self, name, out):
        assert name == "co"
        out[:] = self.ravel()


def check(width):
    scene = Object(atlas_width=width)
    scene.objects = Objects()
    patches = precinct.patches()
    atlas = neighbourhood.network(width)
    misses = neighbourhood.network.cache_info().misses
    highest = []
    for i, cell in enumerate(patches):
        mesh = midrise.build(atlas, cell.address)
        if mesh is None:
            continue
        obj = Object(precinct=i)
        obj.hide_render = obj.hide_viewport = True
        obj.data = SimpleNamespace(vertices=mesh.v.view(Vertices))
        scene.objects[mesh.name] = obj
        radial = mesh.v - globe.CENTRE
        radii = np.linalg.norm(radial, axis=1)
        k = radii.argmax()
        highest.append((radii[k]-globe.RADIUS, i, radial[k]/radii[k]))
    for i in range(neighbourhood.SLOTS):
        obj = Object()
        obj.hide_render = obj.hide_viewport = True
        obj.data = SimpleNamespace(vertices=())
        scene.objects[f"Borg.Local.{i}"] = obj

    viewer = neighbourhood.Neighbourhood(scene)
    fills = []
    fallback = 0

    def fill(data, batch):
        fills.append(batch.name if batch else None)
        data.vertices = batch.v if batch else ()

    def visit(direction, height, complete=False):
        nonlocal fallback
        point = direction * (globe.RADIUS + height) + globe.CENTRE
        before = len(fills)
        viewer.visit(point, height, complete)
        assert len(fills)-before <= (neighbourhood.SLOTS if complete else 1)
        detail = [o["parcel"] for o in viewer.slots if not o.hide_render]
        assert len(detail) == len(set(detail)) <= neighbourhood.SLOTS
        assert all(i in viewer.visible and viewer.middle[i].hide_render for i in detail)
        waiting = viewer.visible - set(detail)
        assert all(not viewer.middle[i].hide_render for i in waiting), waiting
        fallback += bool(waiting)
        return set(detail)

    with patch.object(neighbourhood, "fill", fill):
        peak, tallest, up = max(highest, key=lambda row:row[0])
        low, lowest, low_up = min(highest, key=lambda row:row[0])
        assert peak > 2744 and low < peak, (peak, low)
        assert tallest in visit(up, peak+3, True)
        assert tallest in visit(up, 2744, True)
        assert tallest not in visit(up, peak+3200, True)
        side = globe._unit(np.cross(up, (0., 1., 0.)))
        beyond = up*np.cos(.42) + side*np.sin(.42)
        assert tallest not in visit(beyond, 2, True) and tallest in viewer.shown
        visit(-up, 2, True)
        assert tallest not in viewer.shown
        assert lowest in visit(low_up, low+2, True)
        assert lowest not in visit(low_up, low+3200, True)
        for pole in (-1, 1):
            direction = np.array((0., pole, 0.))
            index = next(i for i,p in enumerate(patches)
                         if p.address == precinct.address(direction*globe.RADIUS + globe.CENTRE))
            visit(direction, 24)
            count = len(viewer.pending)
            assert 0 < count < neighbourhood.SLOTS
            for _ in range(count):
                active = visit(direction, 24)
            assert index in active and not viewer.pending
            before = len(fills)
            for change in (0., .2, -.2, .4, -.3):
                assert visit(direction, 24+change) == active
            assert len(fills) == before
        for face in range(len(globe.FACES)):
            grid = globe._face_corners(face)
            seam = grid[globe.CELLS//2, 0]
            inward = globe._unit(grid[globe.CELLS//2, 1] - seam)
            near = [globe._unit(seam + sign*.014*inward) for sign in (-1, 1)]
            ids = [precinct.address(u*globe.RADIUS + globe.CENTRE) for u in near]
            assert ids[0][0] != ids[1][0]
            for u, key in zip(near, ids):
                seen = visit(u, 80, True)
                assert key in {patches[i].address for i in seen}, (key, seen)
        assert tallest in visit(up, peak+3, True)
        assert fallback and neighbourhood.network.cache_info().misses == misses

        # A low district with no raised plots must keep its original switching distances.
        proxy = viewer.middle[lowest]
        plots = proxy.data.vertices.reshape(-1, 8, 3)
        heights = np.linalg.norm(plots-globe.CENTRE, axis=2) - globe.RADIUS
        ground = plots[heights.max(1) < 96].reshape(-1, 3)
        assert len(ground)
        proxy.data.vertices = ground.view(Vertices)
        scene.objects = Objects({f"Borg.Local.{i}":o for i,o in enumerate(viewer.slots)})
        scene.objects["Midrise"] = proxy
        viewer = neighbourhood.Neighbourhood(scene)
        r = np.linalg.norm(ground-globe.CENTRE, axis=1)
        up = (ground[r.argmax()]-globe.CENTRE)/r.max()
        grade = r.max()-globe.RADIUS
        for distance, expected in ((10,True),(2300,True),(2490,False),(2300,False),(2100,True)):
            assert (lowest in visit(up, grade+distance, True)) == expected, (distance, expected)
    return dict(patches=len(highest), highest_m=round(float(peak),1), lowest_patch_roof_m=round(float(low),1),
                poles=2, seam_crossings=6, fills=len(fills), frames_with_mid_fallback=fallback)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=512)
    print(json.dumps(check(parser.parse_args().width), indent=2))
