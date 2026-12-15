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
                 "Freight loop", "Night Exchange", "Vaults", "Night", "Promenade"}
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


def _exchange_subjects(mesh):
    from synth_borg import exchange as station

    def keys(points, loops, starts):
        count = np.diff(starts, append=len(loops))
        means = np.add.reduceat(points[loops], starts, axis=0) / count[:, None]
        return map(tuple, np.column_stack((np.rint(means * 1000).astype(int), count)))

    reference = {}
    for name, build in (("decks", station._decks), ("tower", station._drum),
                        ("platform", station._platform), ("canopy", station._canopy)):
        model = station._Exchange()
        build(model)
        points = lift(np.array(model.vertices, dtype=float)).astype(np.float32).astype(float)
        starts = np.cumsum([0, *map(len, model.faces[:-1])])
        reference.update(dict.fromkeys(keys(points, np.concatenate(model.faces), starts), name))

    points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    loops = np.empty(len(mesh.loops), dtype=np.int32)
    starts = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.vertices.foreach_get("co", points)
    mesh.loops.foreach_get("vertex_index", loops)
    mesh.polygons.foreach_get("loop_start", starts)
    points = points.reshape(-1, 3).astype(float)
    labels = np.array([reference.get(k, "other") for k in keys(points, loops, starts)])
    mesh.calc_loop_triangles()
    triangles = np.empty(3 * len(mesh.loop_triangles), dtype=np.int32)
    polygons = np.empty(len(mesh.loop_triangles), dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles)
    mesh.loop_triangles.foreach_get("polygon_index", polygons)
    groups = {}
    counts = {}
    for name in ("tower", "decks", "platform", "canopy"):
        count = np.count_nonzero(labels == name)
        expected = sum(v == name for v in reference.values())
        if count < expected * .9:
            raise ValueError(f"Night Exchange {name} mesh matches only {count}/{expected} original faces")
        subset = triangles.reshape(-1, 3)[labels[polygons] == name]
        ids, remap = np.unique(subset, return_inverse=True)
        vertices = points[ids]
        tree = BVHTree.FromPolygons(vertices.tolist(), remap.reshape(-1, 3).tolist(), all_triangles=True)
        groups[name] = tree, vertices
        counts[name] = int(count)
    return labels, groups, counts


def _exchange_pose(name, t):
    from math import cos, radians, sin
    from synth_borg.camera import shot
    from synth_borg.exchange import CENTRE as centre
    from synth_borg.fabric import project
    from synth_borg.traffic import make_stops
    from synth_borg.wards import EXCHANGE, wards

    if name == "existing":
        return shot(3, t, None, {})
    market = wards()[EXCHANGE].lid
    platform = make_stops()["stop:night_exchange"]
    # Angle from the station front, sweep, radius in local blocks, height above berth, lens.
    angle, sweep, radius, rise, lens = {
        "west-street": (-71, 12, 1.28, .30, 22), "east-street": (69, 14, 1.24, .32, 22),
        "west-ring": (-89, 13, .74, .50, 15), "east-ring": (89, 13, .76, .47, 16),
        "platform-front": (0, 23, .72, .16, 14),
        "front-street": (-47, 16, 1.13, .15, 19),
        "west-bay": (-58,8,.68,.13,15), "east-bay": (58,8,.68,.13,15),
        "upper-west": (-67,9,.68,.33,15), "upper-east": (66,9,.68,.33,15),
        "northwest": (-42,8,.69,.14,15), "northeast": (42,8,.69,.14,15),
        "doors": (-23,6,.62,.12,14), "port": (28,7,.60,.09,14),
        "axis": (0,6,.575,.12,14),
        "corner": (-54,8,.76,.07,16),
        "cargo": (-113,9,.605,.31,14), "service": (125,8,.72,.28,15),
    }[name]
    cx, cy = centre
    scale = hypot(market.x - cx, market.y - cy)
    phase = t * .084
    azimuth = radians(angle + sweep * sin(phase))
    dist = scale * radius * (1 + .045 * cos(phase))
    eye = project(cx + dist * sin(azimuth), cy + dist * cos(azimuth),
                  platform.h + rise * (market.top - platform.h))
    aim = project(cx, cy + .19 * (platform.y - cy), .53 * market.top)
    return eye, aim, lens, 0.


def exchange(scene):
    """Compare the projected, unobstructed area of four parts of Night Exchange."""
    from collections import Counter
    from mathutils import Euler, Vector
    from time import perf_counter

    start = perf_counter()
    graph = bpy.context.evaluated_depsgraph_get()
    station = scene.objects["Borg.Night Exchange"].evaluated_get(graph)
    if not np.allclose(station.matrix_world, np.eye(4)):
        raise ValueError("Expected baked world coordinates for Night Exchange")
    labels, groups, matched = _exchange_subjects(station.data)
    names = ("existing", "west-street", "east-street", "west-ring", "east-ring", "platform-front", "front-street",
             "west-bay","east-bay","upper-west","upper-east","northwest","northeast","doors","port","axis",
             "corner","cargo","service")
    times = np.linspace(0., 150., 32)
    poses = {name: [_exchange_pose(name, float(t)) for t in times] for name in names}
    corridor = np.vstack([*[p[0] for path in poses.values() for p in path],
                          *[verts for _, verts in groups.values()]])
    bounds = corridor.min(axis=0) - 1, corridor.max(axis=0) + 1
    fixed = {"Street", "High city", "Upper city", "Roof streets", "Access", "Platforms", "Arcade",
             "Freight loop", "Night Exchange", "Vaults", "Night", "Promenade"}
    obstacles = []
    for obj in scene.objects:
        label = obj.name.removeprefix("Borg.")
        if (obj.hide_render or obj.type != "MESH" or
                (label not in fixed and not label.startswith(("District.", "Promenade", "Lift")))):
            continue
        evaluated = obj.evaluated_get(graph)
        matrix = np.asarray(evaluated.matrix_world)
        box = np.asarray(evaluated.bound_box) @ matrix[:3, :3].T + matrix[:3, 3]
        low, high = box.min(axis=0), box.max(axis=0)
        if (high < bounds[0]).any() or (low > bounds[1]).any():
            continue
        if np.allclose(matrix, np.eye(4)):
            tree = BVHTree.FromObject(obj, graph)
        else:
            world = [evaluated.matrix_world @ v.co for v in evaluated.data.vertices]
            tree = BVHTree.FromPolygons(world, [p.vertices[:] for p in evaluated.data.polygons])
        obstacles.append((label, tree, low, high))

    camera = scene.camera.data
    frame = np.asarray(camera.view_frame(scene=scene))
    frame = frame[:, :2] / -frame[:, 2, None] * camera.lens
    cell = (np.arange(14) + .5) / 14
    grid = np.stack(np.meshgrid(cell, cell), axis=-1).reshape(-1, 2)
    result = {}
    for name, path in poses.items():
        rows = []
        for eye, aim, lens, roll in path:
            turn = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y") @ Euler((0., 0., roll)).to_quaternion()
            rotation = np.asarray(turn.to_matrix())
            eye = np.asarray(eye)
            view_low, view_high = frame.min(axis=0) / lens, frame.max(axis=0) / lens
            area = np.prod(view_high - view_low)
            metrics = {}
            for part, (subject, vertices) in groups.items():
                view = (vertices - eye) @ rotation
                if view[:, 2].max() >= -.01:
                    raise ValueError(f"{name} camera crosses the {part} projection")
                uv = view[:, :2] / -view[:, 2, None]
                lo, hi = uv.min(axis=0), uv.max(axis=0)
                uv = lo + grid * (hi - lo)
                rays = np.column_stack((uv, -np.ones(len(uv)))) @ rotation.T
                rays /= np.linalg.norm(rays, axis=1)[:, None]
                depth_scale = np.sqrt(1 + np.sum(uv**2, axis=1))
                # Match Display.frame, including when the on-air camera is currently in orbit.
                altitude = np.linalg.norm(eye - CENTRE) + CENTRE[2]
                near = max(.25, min(400., (altitude - 700) * .014)) * depth_scale
                far = camera.clip_end * depth_scale
                inside = ((uv >= view_low) & (uv <= view_high)).all(axis=1)
                distances = [subject.ray_cast(eye, ray)[3] for ray in rays]
                depth = np.array(distances, dtype=float)
                hits = np.isfinite(depth)
                active = hits & inside & (depth >= near) & (depth <= far)
                causes = Counter()
                if (hits & ~active).any():
                    causes["outside frame"] = int(np.count_nonzero(hits & ~active))
                ix = np.flatnonzero(active)
                origins = eye + near[ix, None] * rays[ix]
                limits = depth[ix] - near[ix] - .025
                first = ["visible"] * len(ix)
                for label, tree, lower, upper in obstacles:
                    ends = origins + rays[ix] * limits[:, None]
                    overlap = ((np.maximum(origins, ends) >= lower) & (np.minimum(origins, ends) <= upper)).all(axis=1)
                    for j in np.flatnonzero(overlap):
                        _, _, face, d = tree.ray_cast(origins[j], rays[ix[j]], limits[j])
                        if face is None:
                            continue
                        if label == "Night Exchange":
                            first[j] = "visible" if labels[face] == part else f"{label}/{labels[face]}"
                        else:
                            first[j] = label
                        limits[j] = d
                causes.update(first)
                total = sum(causes.values())
                if not total:
                    raise ValueError(f"No projected samples hit {name}/{part}")
                visible = causes.pop("visible", 0)
                metrics[part] = dict(visible_pct=round(100 * visible / total, 1),
                        frame_pct=round(100 * visible / len(grid) * np.prod(hi - lo) / area, 3),
                        blocked_pct={key:round(100 * count / total, 1) for key, count in causes.most_common()},
                        samples=total)
            rows.append(metrics)
        # Reward broad views. A canopy can identify the station while hiding the boarding edge.
        def score(row):
            def coverage(part, area):
                return row[part]["visible_pct"] * min(1., row[part]["frame_pct"] / area)
            building = min(coverage("tower", 3.), coverage("decks", 2.))
            station = .8 * coverage("platform", .1) + .2 * coverage("canopy", .2)
            return 2 * building * station / max(.01, building + station)

        blocked = []
        for i, (a, b) in enumerate(zip(path, path[1:])):
            p, q = np.array(a[0]), np.array(b[0])
            length = np.linalg.norm(q - p)
            for label, tree, lower, upper in obstacles:
                if (np.maximum(p, q) < lower).any() or (np.minimum(p, q) > upper).any():
                    continue
                if length > 0 and tree.ray_cast(p, (q - p) / length, length)[2] is not None:
                    blocked.append([i, label])
        scores = [score(row) for row in rows]
        clear_view = np.array([min(row[p]["visible_pct"] for p in ("tower", "decks")) >= 50
                               and row["platform"]["visible_pct"] >= 10 for row in rows])
        ends = np.flatnonzero(np.diff(clear_view.astype(int), prepend=0, append=0)).reshape(-1, 2)
        longest = max((times[b-1] - times[a] for a, b in ends), default=0.)
        blockers = {}
        for part in groups:
            causes = Counter()
            for row in rows:
                causes.update(row[part]["blocked_pct"])
            blockers[part] = {reason:round(total / len(rows), 1) for reason, total in causes.most_common(3)}
        result[name] = dict(p10_score=round(float(np.percentile(scores, 10)), 1),
                            min_score=round(min(scores), 1), median_score=round(float(np.median(scores)), 1),
                            p10_visible_pct={part:round(float(np.percentile([r[part]["visible_pct"]
                                for r in rows], 10)), 1) for part in groups},
                            longest_clear_s=round(float(longest), 1), blockers_pct=blockers,
                            camera_crossings=blocked, rows=rows)
    clear = [name for name in names[1:] if not result[name]["camera_crossings"] and result[name]["median_score"] > 0]
    best = max(clear, key=lambda n: (result[n]["p10_score"], result[n]["min_score"],
               result[n]["median_score"]), default=None)
    return dict(best=best, times_s=times.tolist(), arcs=result, matched_faces=matched,
                seconds=round(perf_counter() - start, 2))

def paving(scene,folder,display):
    """Locate the real meshes under the grey patches at the district boundary."""
    import json
    from collections import Counter
    from mathutils import Vector
    from synth_borg.materials import LAMP

    poses=json.loads((folder/"poses.json").read_text())
    result={}
    fixed={}
    for i in (1,2,4,10,11,13,16):
        pose=poses[i]
        eye=Vector(pose["eye"])
        q=(Vector(pose["aim"])-eye).to_track_quat("-Z","Y")
        display.frame(0.,(eye,q,pose["lens"]))
        graph=bpy.context.evaluated_depsgraph_get()
        grid=np.mgrid[-.5:.5:36j,-.28125:.28125:20j].reshape(2,-1).T*scene.camera.data.sensor_width
        directions=np.array([q@Vector((x,y,-pose["lens"])).normalized() for x,y in grid])
        source=np.asarray(eye)
        distance=np.full(len(grid),1780.)
        observed=["distant"]*len(grid)
        for obj in scene.objects:
            if obj.hide_render or obj.type!="MESH":continue
            label=obj.name.removeprefix("Borg.").split(".")[0]
            if label not in ("Rim","Upper city","High city","Upper","Globe","Local","Midrise","Terraces","Motorway"):continue
            box=np.asarray(obj.bound_box)
            low,high=box.min(0),box.max(0)
            if np.linalg.norm(np.maximum(0,np.maximum(source-high,low-source)))>1780:continue
            with np.errstate(divide="ignore"):
                a,b=(low-source)/directions,(high-source)/directions
            near=np.maximum(0,np.minimum(a,b).max(1))
            far=np.minimum(distance,np.maximum(a,b).min(1))
            active=np.flatnonzero(near<=far)
            if not len(active):continue
            if label=="Local":tree=BVHTree.FromObject(obj,graph)
            else:
                if obj.name not in fixed:fixed[obj.name]=BVHTree.FromObject(obj,graph)
                tree=fixed[obj.name]
            mesh=obj.data
            for k in active:
                p,n,index,d=tree.ray_cast(eye,directions[k],distance[k])
                if index is None:continue
                distance[k]=d
                key=mesh.materials[mesh.polygons[index].material_index].name.removeprefix("Borg.")
                upward=n.dot((p-Vector(CENTRE)).normalized())>.72
                observed[k]=label+("/lamp" if key in LAMP else "/"+key if upward else "/wall")
        result[pose["name"]]=Counter(observed)
    (folder/"paving.json").write_text(json.dumps(result,indent=2)+"\n")
    return result
