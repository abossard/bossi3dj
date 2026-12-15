"""Measure the upper city's area, shared rim, supports and roof-level roads."""

import argparse
from collections import Counter
import json

import numpy as np

from borg_globe import cube_check
from synth_borg import globe, motorway, terraces, seam, relief, surface_city
from synth_borg.architecture import Batch
from borg_supports import _project
from synth_borg.atlas import atlas


def _area(quads):
    return sum(np.linalg.norm(np.cross(quads[:, a] - quads[:, 0], quads[:, b] - quads[:, 0]), axis=-1).sum()
               for a, b in ((1, 2), (2, 3))) * .5


def _seams():
    corners = Counter()
    for face in range(6):
        grid, heights, _, _, _, _ = terraces._roof_field(face)
        surface = grid * (globe.RADIUS + heights[..., None]) + globe.CENTRE
        boundary = np.concatenate((surface[0], surface[-1], surface[1:-1, 0], surface[1:-1, -1]))
        corners.update(map(tuple, boundary.round(8)))
    assert set(corners.values()) == {2, 3}
    assert sum(k == 3 for k in corners.values()) == 8
    return len(corners)


def _join(seed):
    band=seam.build(seed)
    world,triangles,split=seam.shores()
    size=len(world)
    assert np.isfinite(band.v).all() and np.array_equal(np.array(band.v[:size]),world)
    segment=Counter()
    for face in band.f[:2*len(triangles)+size]:
        segment.update(zip(face,(*face[1:],face[0])))
    assert all(n==1 and segment[b,a]==1 for (a,b),n in segment.items())
    chart=seam._chart(world)[triangles]
    x,y=(chart[:,1:]-chart[:,:1]).transpose(1,0,2)
    area=x[:,0]*y[:,1]-x[:,1]*y[:,0]
    assert area.min()>0
    from_mesh=set()
    for cell in relief.sites():
        m=Batch()
        surface_city.street(m,cell)
        baked=_project(m.v).astype(np.float32)
        for face,material in zip(m.f,m.m):
            if material=="express":
                from_mesh.add(tuple(map(tuple,baked[list(face[:2])])))
    def chain(ring):
        return set(zip(map(tuple,ring),map(tuple,np.roll(ring,-1,axis=0))))
    inner=chain(world[:split].astype(np.float32))
    outer=chain(world[split:].astype(np.float32))
    assert inner<=from_mesh,len(inner-from_mesh)
    foot=np.stack([band.v[a:a+16] for a,_ in band.districts.values()])
    chart=seam._chart(foot.reshape(-1,3))
    depth=seam._floor(chart)+globe.RADIUS-np.linalg.norm(foot.reshape(-1,3)-globe.CENTRE,axis=1)
    assert depth.min()>0,depth.min()
    aprons=seam._chart(np.stack([band.v[a+32:a+44] for a,_ in band.districts.values()]))
    v=np.roll(aprons,-1,axis=1)
    sites=np.sum(aprons[:,:,0]*v[:,:,1]-aprons[:,:,1]*v[:,:,0],axis=1)
    assert sites.min()>0 and 0<sites.sum()<area.sum()
    return outer,dict(local=len(inner),sphere=len(outer),plots=len(foot),apron_share=round(float(sites.sum()/area.sum()),4),
                      faces=len(band.f),seat=round(float(depth.min()),3),coverage_km2=round(area.sum()/2e6,3))


def _check(raw, seed):
    cube_check()
    corners = _seams()
    outside,join = _join(seed)
    points = seam._outer()
    assert len(points) > 96
    # The ordered joins are neighbouring edges, not distant disjoint ports.
    largest_edge = np.linalg.norm(points - np.roll(points, 1, axis=0), axis=1).max()
    assert largest_edge < 550
    hits = np.full(len(points), np.inf)
    faces = roots = lamps = 0
    area = 0.
    for batch in terraces.upper_build(raw, seed):
        assert np.isfinite(batch.v).all() and np.isfinite(batch.uv).all()
        assert batch.f.min() == 0 and batch.f.max() < len(batch.v)
        assert len(batch.f) == len(batch.m) and len(batch.uv) == 4 * len(batch.f)
        faces += len(batch.f)
        vertices = batch.v.astype(np.float64) - globe.CENTRE
        radius = np.linalg.norm(vertices, axis=1)
        assert radius.min() > globe.RADIUS - 7
        roots += np.count_nonzero(np.isclose(radius, globe.RADIUS + terraces.FOUNDATION, atol=.003, rtol=0))
        lamps += batch.m.count("amber") + batch.m.count("cyan")
        roof = np.asarray(batch.m) == "deck"
        deck_indices = np.unique(batch.f[roof])
        area += _area(globe._unit(vertices[batch.f[roof]]))
        if batch.name.startswith("Upper.zenith."):
            for face in batch.f[roof]:
                contour=list(map(tuple,batch.v[face]))
                outside.difference_update(zip(contour[1:]+contour[:1],contour))
            deck = batch.v[deck_indices]
            nearest = np.linalg.norm(points[:, None] - deck[None, ...], axis=2).min(1)
            hits = np.minimum(hits, nearest)
    fraction = area / (4 * np.pi)
    assert .80 <= fraction <= .90, fraction
    assert hits.max() < .003, hits.max()
    assert not outside, (len(outside),list(outside)[:2])
    assert roots > 25000 and lamps > 1000
    upper_roads = 0
    for batch in motorway.build(raw, seed):
        upper_roads += sum(end - start for key, (start, end) in batch.districts.items() if key.endswith(":upper"))
    assert upper_roads > 25000 and faces + upper_roads < 1_000_000
    exposed = []
    for batch in globe.build(raw, seed):
        first, last = np.asarray(list(batch.districts.values())).T
        foot = batch.v[batch.f[first]].astype(float)
        crown = batch.v[batch.f[last - 1]].astype(float)
        inside = np.linalg.norm(foot - globe.CENTRE, axis=2).mean(1) - globe.RADIUS > 1500
        widths = np.linalg.norm(foot - np.roll(foot, -1, axis=1), axis=2).min(1)
        datum = np.linalg.norm(foot - globe.CENTRE, axis=2).mean(1) - terraces.UPPER_FOOT
        length = np.linalg.norm(crown - globe.CENTRE, axis=2).mean(1) - datum
        exposed.extend((length[inside] / widths[inside]).tolist())
    typical = float(np.median(exposed))
    assert 1 < typical < 3
    assert 0 < np.count_nonzero(np.asarray(exposed) > 5) < len(exposed) * .08
    return dict(join=join,shared_grade_corners=corners, coverage=round(fraction, 5), rim_vertices=len(points),
                largest_rim_edge_m=round(float(largest_edge), 3), rim_vertex_error_m=round(float(hits.max()), 6),
                root_corners=int(roots), lamps=lamps, roof_faces=faces, roof_road_faces=upper_roads,
                upper_added_faces=faces + upper_roads, median_crown_widths=round(typical, 2),
                upper_crowns=len(exposed))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width", type=int, default=4096)
    p.add_argument("--seed", type=int, default=1979)
    args = p.parse_args()
    raw = atlas(args.seed, args.width)
    print(json.dumps(_check(raw, args.seed), indent=2))
