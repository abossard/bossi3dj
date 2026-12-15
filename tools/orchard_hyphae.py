"""Bake the three joined fungal networks for the Night Orchard mycelium study.

    .venv/bin/python tools/orchard_hyphae.py

Each tile is an independent depth plane. R stores strand coverage, G stores
the grazing light on a rounded strand, B is the travelled path divided by
eight world units, and A represents the displaced contact shadow.
"""
from pathlib import Path

import numpy as np
from PIL import Image


WIDTH, HEIGHT = 1360, 820
EXTENT = np.array([4.90, 2.96])
SIZE = np.array([WIDTH, HEIGHT])
ROOTS = [(1.47, .83), (-1.22, -.43), (.20, -.46)]
OUTPUT = Path(__file__).resolve().parents[1] / 'magic/showcase/edition5/shaders/MyceliumHyphae.png'


def tree(layer):
    rng = np.random.default_rng(26020 + layer)
    root = np.array(ROOTS[layer])
    points = [root]
    parents = [-1]
    distances = [0.0]
    # A handful of pressure-bearing rhizomorphs, expressed as bent continuous
    # paths. Real growth below chooses its own forks from resource direction.
    targets = [[(-2.5, -.7), (2.45, -1.2), (-.2, 1.53)],
               [[2.48, .84], [-2.49, .70], [.14, -1.52], [.88, 1.52]],
               [[-2.50, -.92], [-1.81, .61], [2.47, .84], [.64, -1.52]]][layer]
    for index, destination in enumerate(targets):
        destination = np.array(destination)
        vec = destination - root
        length = np.linalg.norm(vec)
        perp = np.array([-vec[1], vec[0]]) / length
        count = int(length / .046)
        prev = 0
        for step in range(1, count + 1):
            t = step / count
            bend = np.sin(3.14159*t) * (.21*np.sin(t*6.5+index) + .15*np.cos(t*9.1-index))
            pos = root + t*vec + perp*bend
            points.append(pos)
            parents.append(prev)
            distances.append(distances[prev] + np.linalg.norm(pos-points[prev]))
            prev = len(points)-1

    proposals = rng.uniform(-.50, .50, (1750, 2)) * EXTENT
    x, y = proposals.T
    strength = (.43 + .34*np.sin(3.15*x + 2.17*y + .75*layer)
                + .24*np.cos(4.63*y - 1.91*x + 1.16*layer))
    resources = proposals[rng.random(len(proposals)) < np.clip(strength, .055, .92)]
    delta = resources[:, None, :] - np.array(points)[None, :, :]
    squared = np.einsum('ijk,ijk->ij', delta, delta)
    owner = squared.argmin(axis=1)
    nearest = squared.min(axis=1)
    for _ in range(92):
        live = (nearest > .039**2) & (nearest < .63**2)
        if not np.any(live):
            break
        old_count = len(points)
        for parent in np.unique(owner[live]):
            attracts = resources[live & (owner == parent)] - points[parent]
            attracts /= np.maximum(1.e-8, np.linalg.norm(attracts, axis=1))[:, None]
            toward = attracts.sum(axis=0)
            if np.linalg.norm(toward) < 1.e-4:
                continue
            d = toward/np.linalg.norm(toward)
            if parents[parent] >= 0:
                tangent = points[parent]-points[parents[parent]]
                d += .34*tangent/np.linalg.norm(tangent)
            d += rng.normal(0, .12, 2)
            pos = points[parent] + .044*d/np.linalg.norm(d)
            parents.append(parent)
            distances.append(distances[parent] + np.linalg.norm(pos - points[parent]))
            points.append(pos)
        if len(points) == old_count:
            break
        delta = resources[:, None, :] - np.array(points[old_count:])[None, :, :]
        squared = np.einsum('ijk,ijk->ij', delta, delta)
        better = squared.min(axis=1) < nearest
        owner[better] = squared[better].argmin(axis=1) + old_count
        nearest[better] = squared[better].min(axis=1)
    return np.array(points), parents, distances


def bake_tile(layer):
    points, parents, path = tree(layer)
    loads = np.ones(len(points))
    for i in range(len(points)-1, 0, -1):
        loads[parents[i]] += loads[i]
    image = np.zeros((HEIGHT, WIDTH, 4), np.float32)
    coords = (.5 + points/EXTENT) * SIZE - .5
    root_radii = (.62,.83,1.13)
    radius = root_radii[layer] * (.41 + .62*np.power(loads, .48))
    # Sweep the cones per pixel, retaining the brightest normal of overlapping
    # parent/child end caps and the correct geodesic distance at that join.
    for i in range(1, len(points)):
        parent = parents[i]
        a, b = coords[parent], coords[i]
        axis = b-a
        margin = radius[i] + 4.5
        lo = np.maximum(0, np.floor(np.minimum(a,b) - margin).astype(int))
        hi = np.minimum(SIZE, np.ceil(np.maximum(a,b) + margin).astype(int)+1)
        if np.any(hi<=lo):
            continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1]))
        t=np.clip(((x-a[0])*axis[0]+(y-a[1])*axis[1])/max(.001,np.dot(axis,axis)),0,1)
        dx=x-a[0]-t*axis[0]; dy=y-a[1]-t*axis[1]
        r=radius[i]; distance=np.hypot(dx,dy)
        coverage=np.clip(.65+r-distance,0,1)
        normal=np.sqrt(np.maximum(0,1-(distance/r)**2))
        light=np.clip(.33+.48*normal+(-.65*dx+.72*dy)*.36/max(.7,r),0,1)
        weave=.91+.09*np.cos((dx*.8+dy*.2)*2.21 + t*np.linalg.norm(axis)*.20 + .11*path[i])
        tile=image[lo[1]:hi[1],lo[0]:hi[0]]
        visible=coverage*light >= tile[:,:,0]*tile[:,:,1]
        tile[:,:,1]=np.where(visible,light*weave,tile[:,:,1])
        tile[:,:,2]=np.where(visible,(path[parent]+t*(path[i]-path[parent]))/8.,tile[:,:,2])
        tile[:,:,0]=np.maximum(tile[:,:,0],coverage)
        shade=np.hypot(dx-1.35,dy+1.9); shadow=np.clip(.65+(r+1.4)-shade,0,1)
        tile[:,:,3]=np.maximum(tile[:,:,3],shadow)
    return (np.clip(image[::-1],0,1)*255+.5).astype('uint8'), len(points)-1


def main():
    tiles=[]
    for layer in range(3):
        tile,edges=bake_tile(layer)
        tiles.append(tile)
        print(f'Layer {layer + 1}: {edges} joined segments',flush=True)
    Image.fromarray(np.concatenate(tiles,axis=1)).save(OUTPUT,optimize=True)


if __name__=='__main__':
    main()
