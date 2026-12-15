"""Measure visible runs along the physical streets in the local city survey."""

from math import ceil, hypot

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from synth_borg.fabric import CENTRE
from synth_borg.runtime import lift
from synth_borg.section import BLOCK, DECK, STREETS, street_point
from synth_borg.strata import HEIGHTS
from synth_borg.wards import crossings
from synth_borg.relief import galleries, sites, corners


def _routes():
    for edge in STREETS:
        x, y = street_point(edge)
        yield str(edge), 0, x, y, edge[0][0] == edge[1][0], BLOCK, 8., DECK
    for (a, b), body in crossings().items():
        north = a[0] == b[0]
        length, width = (body.depth, body.width) if north else (body.width, body.depth)
        yield body.id, int(body.top), body.x, body.y, north, length, width * .24, body.top
    for row in galleries().values():
        for floor,_,(dx,dy),_ in row:
            edge=(floor.width if dx else floor.depth)/2-10
            yield floor.id,"galleries",floor.x+edge*dx,floor.y+edge*dy,bool(dx),132.,2.,floor.top
    for i,j in sites():
        for dx,dy in ((0,1),(1,0)):
            if (i+dx,j+dy) not in sites():continue
            a,b=(i+dx,j+dy),(i+1,j+1)
            x,y=(i+.5+.5*dx)*BLOCK,(j+.5+.5*dy)*BLOCK
            yield f"street:{a}:{b}","upper",x,y,bool(dx),BLOCK,5.,(corners()[a],corners()[b])


def _samples():
    points, routes, lengths = [], [], []
    start = 0
    for name, level, x, y, north, length, offset, h in _routes():
        spacing = 1. if hypot(x, y) < 650 else 4.
        n = ceil(length / spacing)
        along = np.linspace(-length / 2, length / 2, n + 1)
        across = np.array([-offset, 0., offset])
        p = np.empty((n + 1, 3, 3))
        p[:, :, int(not north)] = (x if north else y) + across
        p[:, :, int(north)] = (y if north else x) + along[:, None]
        p[:, :, 2] = np.linspace(*h,n+1)[:,None] if isinstance(h,tuple) else h
        ends = lift(p.reshape(-1, 3)).reshape(p.shape)
        lengths.append(np.linalg.norm(np.diff(ends, axis=0), axis=2))
        points.append(lift(((p[1:] + p[:-1]) * .5).reshape(-1, 3)))
        routes.append((name, level, slice(start, start + n)))
        start += n
    return routes, np.concatenate(points), np.concatenate(lengths)


def _summary(routes, visible, lengths, screen):
    result = {str(h): dict(visible_m=0., longest_m=0., longest_px=0., crossings=0, longest_id=None)
              for h in (0,*map(int,HEIGHTS),"galleries","upper")}
    for name, h, segment in routes:
        mask = visible[segment]
        if not mask.any():
            continue
        row = result[str(h)]
        steps = lengths[segment]
        row["crossings"] += 1
        row["visible_m"] += steps[mask.any(axis=1), 1].sum()
        for track in range(3):
            changes = np.flatnonzero(np.diff(mask[:, track].astype(int), prepend=0, append=0))
            for a, b in changes.reshape(-1, 2):
                distance = steps[a:b, track].sum()
                if distance > row["longest_m"]:
                    row["longest_m"] = float(distance)
                    row["longest_id"] = name
                pixels = np.linalg.norm(np.diff(screen[segment][a:b, track], axis=0), axis=1).sum()
                row["longest_px"] = max(row["longest_px"], float(pixels))
    for row in result.values():
        for key in ("visible_m", "longest_m", "longest_px"):
            row[key] = round(float(row[key]), 1)
    return result


class Survey:
    """Cache street surfaces and fixed opaque local architecture for a series of poses."""

    def __init__(self, scene):
        self.scene = scene
        self.routes, self.points, self.lengths = _samples()
        self.valid = np.zeros(len(self.points), dtype=bool)
        self.normals = np.zeros_like(self.points)
        graph = bpy.context.evaluated_depsgraph_get()
        self.obstacles = []
        fixed = {"Street", "High city", "Upper city", "Roof streets", "Access", "Platforms", "Arcade",
                 "Freight loop", "Night Exchange", "Vaults", "Night"}
        surfaces = {}
        for obj in scene.objects:
            label = obj.name.removeprefix("Borg.")
            if obj.hide_render or (label not in fixed and not label.startswith("District.")):
                continue
            mesh = obj.evaluated_get(graph)
            if not np.allclose(mesh.matrix_world, np.eye(4)):
                raise ValueError(f"Expected baked world coordinates for {obj.name}")
            box = np.asarray(mesh.bound_box)
            tree = BVHTree.FromObject(obj, graph)
            self.obstacles.append((label, tree, box.min(axis=0), box.max(axis=0)))
            if label in ("Street", "Roof streets", "Upper city"):
                indices = np.empty(len(mesh.data.polygons), dtype=np.int32)
                mesh.data.polygons.foreach_get("material_index", indices)
                surface = "Borg.street" if label == "Street" else "Borg.express"
                slot = mesh.data.materials.find(surface)
                if slot < 0:
                    raise ValueError(f"{obj.name} has no {surface} faces")
                surfaces[label] = tree, indices == slot
        self.obstacles.sort(key=lambda obj: obj[0] not in ("Roof streets", "High city", "Vaults"))
        up = self.points - CENTRE
        up /= np.linalg.norm(up, axis=1)[:, None]
        starts = self.points + 3 * up
        for _, h, span in self.routes:
            tree, faces = surfaces["Upper city" if isinstance(h,str) else "Roof streets" if h else "Street"]
            for i in range(span.start * 3, span.stop * 3):
                hit, normal, face, _ = tree.ray_cast(starts[i], -up[i], 6.)
                if face is not None and faces[face] and np.dot(normal, up[i]) > .2:
                    self.points[i] = hit
                    self.normals[i] = normal
                    self.valid[i] = True

    def visible(self, eye, q, lens):
        """Return sampled length and longest continuous run at each street elevation."""
        eye = np.asarray(eye, dtype=float)
        delta = self.points - eye
        local = delta @ np.asarray(q.to_matrix())
        depth = -local[:, 2]
        camera = self.scene.camera.data
        frame = np.asarray(camera.view_frame(scene=self.scene))
        slopes = frame[:, :2] / -frame[:, 2, None] * (camera.lens / lens)
        low, high = slopes.min(axis=0), slopes.max(axis=0)
        inside = ((depth > camera.clip_start) & (depth < camera.clip_end) & self.valid &
                  (np.einsum("ij,ij->i", delta, self.normals) < 0))
        inside &= ((depth[:, None] * low < local[:, :2]) & (local[:, :2] < depth[:, None] * high)).all(axis=1)
        render = self.scene.render
        size = np.array((render.resolution_x, render.resolution_y)) * render.resolution_percentage / 100
        screen = np.zeros_like(local[:, :2])
        screen[inside] = (local[inside, :2] / depth[inside, None] - low) * size / (high - low)
        selected = np.flatnonzero(inside)
        direction = delta[selected]
        distance = np.linalg.norm(direction, axis=1)
        direction /= distance[:, None]
        clip = camera.clip_start * distance / depth[selected]
        open_ray = np.ones(len(selected), dtype=bool)
        with np.errstate(divide="ignore"):
            inverse = 1. / direction
        for _, tree, lower, upper in self.obstacles:
            active = np.flatnonzero(open_ray)
            if not len(active):
                break
            # An axis-parallel ray already inside a slab can use its full length there.
            with np.errstate(invalid="ignore"):
                first, last = (lower - eye) * inverse[active], (upper - eye) * inverse[active]
            lo = np.nan_to_num(np.minimum(first, last), nan=-np.inf)
            hi = np.nan_to_num(np.maximum(first, last), nan=np.inf)
            near = np.maximum(lo.max(axis=1), clip[active])
            far = np.minimum(hi.min(axis=1), distance[active] - .02)
            for i in active[near <= far]:
                hit = tree.ray_cast(eye + clip[i] * direction[i], direction[i], distance[i] - clip[i] - .02)
                if hit[2] is not None:
                    open_ray[i] = False
        inside[selected] = open_ray
        return _summary(self.routes, inside.reshape(-1, 3), self.lengths, screen.reshape(-1, 3, 2))

def highlights(scene, folder):
    """Identify the fixed surfaces under large, bright reflections in the ridge study."""
    from collections import Counter
    import json
    from mathutils import Vector

    poses=json.loads((folder/"poses.json").read_text())
    survey=Survey(scene)
    result={}
    for i in (0,1,2,9,10,11):
        pose=poses[i]
        name=pose["name"]
        image=bpy.data.images.load(str(folder/f"{i:02d}-{name}.png"),check_existing=False)
        try:
            image.colorspace_settings.name="Non-Color"
            width,height=image.size
            pixels=np.empty(width*height*4,dtype=np.float32)
            image.pixels.foreach_get(pixels)
            rgb=pixels.reshape(height,width,4)[:,:,:3]
            n=10
            bright=rgb[:height//n*n,:width//n*n].reshape(height//n,n,width//n,n,3)
            neutral=bright.mean(axis=(1,3)).min(axis=2)
            rows,columns=np.nonzero(neutral>112/255)
        finally:
            bpy.data.images.remove(image)
        eye=Vector(pose["eye"])
        q=(Vector(pose["aim"])-eye).to_track_quat("-Z","Y")
        scale=scene.camera.data.sensor_width/(width*pose["lens"])
        ids=Counter()
        angles=Counter()
        stride=max(1,len(rows)//750)
        for r,c in zip(rows[::stride],columns[::stride]):
            dx,dy=(c+.5)*n-width/2,(r+.5)*n-height/2
            ray=q@Vector((scale*dx,scale*dy,-1)).normalized()
            found="sky"
            point=None
            limit=scene.camera.data.clip_end
            for label,tree,*_ in survey.obstacles:
                coords,normal,index,distance=tree.ray_cast(eye,ray,limit)
                if index is not None:
                    mesh=scene.objects["Borg."+label].data
                    key=mesh.materials[mesh.polygons[index].material_index].name
                    found=label+"/"+key
                    limit=distance
                    point,plane=coords-Vector(CENTRE),normal
            ids[found]+=1
            if point is not None and found.endswith("Borg.deck"):
                angles[str((round((point.length+CENTRE[2])/100)*100,round(plane.dot(point.normalized()),1)))]+=1
        result[name]=dict(area=round(len(rows)/neutral.size,5),surfaces=ids.most_common(6),deck=angles.most_common(4))
    (folder/"highlights.json").write_text(json.dumps(result,indent=2)+"\n")
    return result
