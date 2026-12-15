"""The built SYNTH-BORG scene as data: materials with nodes and links, lights with type and power, meshes with counts.

    python3 tools/gpu_lock.py run --owner borg-blender -- \\
        .venv/bin/python three/scenes/synth_borg/tools/borg_readout.py [--runs 2]

Each run builds the scene from blender/scenes/synth_borg/build.py in a headless Blender (no window), saves the .blend
to scene-readout/artifacts/run-N/, writes readout.json beside it and the build log to scene-readout/traces/run-N.log.
The run compares the JSON totals with the totals of the same build log: the object count that build.py prints, and
the visible objects and faces of Blender's own scene statistics (which count a mesh shared by several objects once). The last line compares the JSON hashes of all runs.
Blender must not run (one instance on the machine)."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
ITEM = ROOT / "three/scenes/synth_borg/project/scene-readout"
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")


def value(v):
    if isinstance(v, float):
        return round(v, 6)
    if isinstance(v, (bool, int, str)) or v is None:
        return v
    if isinstance(v, (set, frozenset)):
        return sorted(v)
    if hasattr(v, "rna_type") and not hasattr(v, "__len__"):
        return getattr(v, "name", type(v).__name__)
    try:
        return [value(x) for x in v]
    except TypeError:
        return type(v).__name__


def node_record(node):
    props = {}
    for p in node.bl_rna.properties:
        k = p.identifier
        if k in ("rna_type", "name", "label", "location", "location_absolute", "width", "height", "dimensions",
                 "select", "show_options", "show_preview", "hide", "mute", "show_texture", "color", "use_custom_color",
                 "parent", "internal_links", "inputs", "outputs", "bl_idname", "bl_label", "bl_description",
                 "bl_icon", "bl_static_type", "bl_width_default", "bl_width_min", "bl_width_max",
                 "bl_height_default", "bl_height_min", "bl_height_max", "type", "warning_propagation", "color_tag"):
            continue
        if p.type in ("POINTER", "COLLECTION") and k not in ("image", "node_tree", "object"):
            continue
        props[k] = value(getattr(node, k))
    inputs = {}
    for s in node.inputs:
        if s.is_linked or not hasattr(s, "default_value"):
            continue
        inputs[s.identifier] = value(s.default_value)
    return dict(name=node.name, type=node.bl_idname, label=node.label, mute=node.mute, props=props, inputs=inputs)


def tree_record(tree):
    if tree is None:
        return None
    return dict(nodes=sorted((node_record(n) for n in tree.nodes), key=lambda n: n["name"]),
                links=sorted([l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier,
                              l.is_muted] for l in tree.links))


def readout(scene):
    import bpy
    import numpy as np
    objects, meshes, lights = [], {}, []
    for ob in sorted(scene.objects, key=lambda o: o.name):
        row = dict(name=ob.name, type=ob.type, data=ob.data.name if ob.data else None, visible=ob.visible_get(),
                   hide_render=ob.hide_render, collection=ob.users_collection[0].name)
        objects.append(row)
        if ob.type == "MESH" and ob.data.name not in meshes:
            m = ob.data
            meshes[m.name] = dict(vertices=len(m.vertices), faces=len(m.polygons), loops=len(m.loops),
                                  materials=[s.name if s else None for s in m.materials],
                                  uv_layers=[u.name for u in m.uv_layers])
        if ob.type == "LIGHT":
            d = ob.data
            light = dict(object=ob.name, type=d.type, power_w=value(d.energy), color=value(d.color),
                         use_shadow=d.use_shadow, hide_render=ob.hide_render, location=value(ob.location))
            for k in ("shadow_soft_size", "spot_size", "spot_blend", "angle", "size", "size_y", "shape"):
                if hasattr(d, k):
                    light[k] = value(getattr(d, k))
            lights.append(light)
    used = sorted({s for m in meshes.values() for s in m["materials"] if s} |
                  {s.material.name for ob in scene.objects for s in ob.material_slots if s.material})
    materials = {name: dict(blend=bpy.data.materials[name].surface_render_method,
                            tree=tree_record(bpy.data.materials[name].node_tree)) for name in used}
    groups = {g.name: tree_record(g) for g in sorted(bpy.data.node_groups, key=lambda g: g.name)}
    images = {}
    for im in sorted(bpy.data.images, key=lambda i: i.name):
        if im.type in ("RENDER_RESULT", "COMPOSITING"):
            continue
        pixels = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
        im.pixels.foreach_get(pixels)
        images[im.name] = dict(size=list(im.size), source=im.source, colorspace=im.colorspace_settings.name,
                               float=im.is_float, packed=bool(im.packed_file),
                               pixels_sha256=hashlib.sha256(pixels.tobytes()).hexdigest())
    world = scene.world
    eevee = {p.identifier: value(getattr(scene.eevee, p.identifier)) for p in scene.eevee.bl_rna.properties
             if p.type not in ("POINTER", "COLLECTION") and p.identifier != "rna_type"}
    return dict(scene=scene.name, blender=bpy.app.version_string, engine=scene.render.engine,
                resolution=[scene.render.resolution_x, scene.render.resolution_y],
                view=[scene.view_settings.view_transform, scene.view_settings.look], eevee=eevee,
                world=dict(name=world.name, tree=tree_record(world.node_tree)) if world else None,
                compositor=tree_record(scene.compositing_node_group),
                totals=dict(objects=len(objects), visible_objects=sum(o["visible"] for o in objects), meshes=sum(o["type"] == "MESH" for o in objects),
                            lights=len(lights), materials=len(materials),
                            faces=sum(meshes[o["data"]]["faces"] for o in objects if o["type"] == "MESH"),
                            visible_faces=sum(meshes[o["data"]]["faces"] for o in objects
                                              if o["type"] == "MESH" and o["visible"]),
                            visible_unique_mesh_faces=sum(meshes[m]["faces"] for m in {
                                o["data"] for o in objects if o["type"] == "MESH" and o["visible"]})),
                objects=objects, meshes=meshes, lights=lights, materials=materials, node_groups=groups, images=images)


def inside(args):
    import bpy
    sys.path[:0] = [str(ROOT / "blender/scenes"), str(ROOT / "blender")]
    from synth_borg.build import build
    blend, target = Path(args[0]), Path(args[1])
    build(blend)
    scene = bpy.data.scenes["SYNTH-BORG"]
    print("BLENDER STATISTICS", scene.statistics(bpy.context.view_layer), flush=True)
    data = readout(scene)
    target.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    print("READOUT WRITTEN", target, flush=True)


def check(run):
    folder = ITEM / "artifacts" / f"run-{run}"
    folder.mkdir(parents=True, exist_ok=True)
    (ITEM / "traces").mkdir(parents=True, exist_ok=True)
    log = ITEM / "traces" / f"run-{run}.log"
    blend, target = folder / "synth_borg.blend", folder / "readout.json"
    target.unlink(missing_ok=True)
    with open(log, "w") as out:
        code = subprocess.run([BLENDER, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
                               "--python", __file__, "--", str(blend), str(target)],
                              stdout=out, stderr=subprocess.STDOUT, cwd=ROOT / "blender/scenes/synth_borg").returncode
    text = log.read_text()
    if code:
        raise SystemExit(f"Blender exit {code}, see {log}")
    built = int(re.search(r"^SYNTH-BORG (\d+) objects", text, re.M).group(1))
    stats = re.search(r"^BLENDER STATISTICS .*", text, re.M).group(0)
    faces = int(re.search(r"Faces:([\d,]+)", stats).group(1).replace(",", ""))
    shown = int(re.search(r"Objects:\d+/([\d,]+)", stats).group(1).replace(",", ""))
    data = json.loads(target.read_text())
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    t = data["totals"]
    row = dict(run=run, json=str(target.relative_to(ROOT)), json_sha256=digest, log=str(log.relative_to(ROOT)),
               log_objects=built, json_objects=t["objects"], log_visible_objects=shown,
               json_visible_objects=t["visible_objects"], log_visible_faces=faces,
               json_visible_unique_mesh_faces=t["visible_unique_mesh_faces"], json_visible_faces=t["visible_faces"], json_faces=t["faces"], meshes=t["meshes"], lights=t["lights"],
               materials=t["materials"], node_groups=len(data["node_groups"]), images=len(data["images"]),
               objects_equal=built == t["objects"] and shown == t["visible_objects"], faces_equal=faces == t["visible_unique_mesh_faces"])
    print(json.dumps(row), flush=True)
    return row


if __name__ == "__main__":
    if "--" in sys.argv:
        inside(sys.argv[sys.argv.index("--") + 1:])
    else:
        runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 2
        rows = [check(i + 1) for i in range(runs)]
        print(json.dumps(dict(same_hash=len({r["json_sha256"] for r in rows}) == 1,
                              totals_equal=all(r["objects_equal"] and r["faces_equal"] for r in rows))))
