"""Mixamo FBX to BVH for the GenMM test (docs/port/robot-motion-genmm-test.md). Headless Blender, empty scene.

Writes the BVH at the capture's own 30 fps and frame range, root translation only, rotation order ZXY. Unit `cm`
(default) keeps Mixamo's own centimetres. Unit `m` writes metres and sets the root OFFSET to 0 (the root position
channels are absolute, so the motion does not change): then GenMM's auto scale is 1, the only case in which its
contact labels use the right bone lengths (see the test note).

    $B -b --factory-startup -P robot/build/review/fbx_to_bvh.py -- <in.fbx> <out.bvh> [cm|m]
"""
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[:2]
unit = args[2] if len(args) > 2 else "cm"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
act = rig.animation_data.action
scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = 30, 1.0
f0, f1 = (int(round(x)) for x in act.frame_range)
scene.frame_start, scene.frame_end = f0, f1
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_anim.bvh(filepath=dst, frame_start=f0, frame_end=f1, global_scale=1.0 if unit == "cm" else 0.01, rotate_mode="ZXY",
                        root_transform_only=True)
if unit == "m":
    lines = open(dst).read().split("\n")
    k = next(i for i, ln in enumerate(lines) if ln.strip().startswith("OFFSET"))
    lines[k] = "\tOFFSET 0.000000 0.000000 0.000000"
    open(dst, "w").write("\n".join(lines))
print("WROTE", dst, f0, f1, unit)
