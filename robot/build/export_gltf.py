"""Export the Android, Giant (Security Bot), and Shot Cameras from robot.blend to glTF/GLB and JSON for vork.

Runs headless without modifying robot.blend:

    B=/Applications/Blender.app/Contents/MacOS/Blender
    $B -b robot/build/robot.blend -P robot/build/export_gltf.py -- --out robot/build/gltf

Outputs under --out:
    android.glb   - 18 rigid m2000.* meshes, 20-bone baked FK skeleton, 7 point.* empties, 50 animations
    giant.glb     - 116 renderable Security Bot meshes, 98-bone pruned baked FK skeleton, 8 point.g_* empties, 10 animations
    cameras.json  - 4 Shot Cameras (front, side, duel_wide, duel_low) in glTF Y-up axes for vork std/camera
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_robot as br  # noqa: E402
import exchanges as X  # noqa: E402
import library  # noqa: E402
import moves  # noqa: E402

# Blender Z-up -> glTF/vork Y-up: (x, y, z) -> (x, z, -y), right-handed det = +1.
BLENDER_TO_GLTF = Matrix((
    (1.0, 0.0, 0.0, 0.0),
    (0.0, 0.0, 1.0, 0.0),
    (0.0, -1.0, 0.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
))

# Dead Android leaf IK/pole controls pruned after IK evaluation; foot_ik.L/.R stay as parents of foot.L/.R.
ANDROID_PRUNED_BONES = frozenset({
    "hand_ik.L", "hand_ik.R", "elbow_pole.L", "elbow_pole.R", "knee_pole.L", "knee_pole.R",
})

GIANT_EXCLUDED_SUBSTRINGS = ("battery", "cable_tube")
GIANT_EXCLUDED_PREFIXES = ("WGT-",)


def _col_major_list(mat):
    return [float(mat[row][col]) for col in range(4) for row in range(4)]


def _quat_xyzw(q):
    qn = q.normalized()
    return [float(qn.x), float(qn.y), float(qn.z), float(qn.w)]


def _export_cameras(out_dir):
    """Write Shot Camera optics and glTF-axis transforms to cameras.json."""
    scene = bpy.context.scene
    res = [int(scene.render.resolution_x), int(scene.render.resolution_y)]
    fps = int(scene.render.fps)
    cameras = {}
    for angle_id, cam_name, *_ in br.ANGLES + br.DUEL_ANGLES:
        obj = bpy.data.objects[cam_name]
        cam = obj.data
        # Blender camera local space (+X right, +Y up, -Z forward) matches glTF/vork camera local space:
        # left-multiply only by BLENDER_TO_GLTF to map world space from Z-up to Y-up.
        m_gltf = BLENDER_TO_GLTF @ obj.matrix_world
        loc, rot, _ = m_gltf.decompose()
        m_clean = Matrix.LocRotScale(loc, rot.normalized(), Vector((1.0, 1.0, 1.0)))
        cameras[angle_id] = {
            "angle": angle_id,
            "camera": cam_name,
            "matrix": _col_major_list(m_clean),
            "translation": [float(loc.x), float(loc.y), float(loc.z)],
            "rotation": _quat_xyzw(rot),
            "scale": [1.0, 1.0, 1.0],
            "lens": float(cam.lens),
            "sensor_width": float(cam.sensor_width),
            "sensor_height": float(cam.sensor_height),
            "fit": cam.sensor_fit.lower(),
            "shift": [float(cam.shift_x), float(cam.shift_y)],
            "clip_start": float(cam.clip_start),
            "clip_end": float(cam.clip_end),
            "resolution": res,
        }
    path = os.path.join(out_dir, "cameras.json")
    with open(path, "w") as f:
        json.dump({"resolution": res, "fps": fps, "cameras": cameras}, f, indent=2)
        f.write("\n")
    return path


def _reset_pose(arm):
    ident = Matrix.Identity(4)
    for pb in arm.pose.bones:
        pb.matrix_basis = ident


def _assign_action(obj, action):
    """Assign an Action and its matching Blender 5.x slot cleanly."""
    if not obj.animation_data:
        obj.animation_data_create()
    obj.animation_data.action = action
    if action is not None and hasattr(obj.animation_data, "action_slot") and hasattr(action, "slots"):
        for slot in action.slots:
            if slot.target_id_type == "OBJECT":
                obj.animation_data.action_slot = slot
                break


def _sample_armature_actions(src_arm, kept_bones, action_specs):
    """Evaluate src_arm with all constraints/drivers intact and record armature-space bone matrices per frame.

    action_specs: list of (export_name, blender_action_name, frame_count)
    Returns {export_name: [{bone_name: Matrix}, ...]}
    """
    scene = bpy.context.scene
    src_arm.data.pose_position = "POSE"
    sampled = {}
    for export_name, act_name, n_frames in action_specs:
        act = bpy.data.actions[act_name]
        _reset_pose(src_arm)
        _assign_action(src_arm, act)
        frames = []
        for f in range(n_frames):
            scene.frame_set(f)
            frames.append({bn: src_arm.pose.bones[bn].matrix.copy() for bn in kept_bones})
        sampled[export_name] = frames
    _assign_action(src_arm, None)
    _reset_pose(src_arm)
    return sampled


def _ordered_kept_bones(arm, kept_set):
    """Return kept bone names in topological parent-before-child order."""
    order = []
    seen = set()

    def visit(b):
        if b.name in seen or b.name not in kept_set:
            return
        if b.parent and b.parent.name in kept_set:
            visit(b.parent)
        seen.add(b.name)
        order.append(b.name)

    for b in arm.data.bones:
        visit(b)
    return order


def _build_pruned_armature(src_arm, kept_order, coll):
    """Create a constraint-free, driver-free armature with only kept_order bones and exact rest pose."""
    src_name = src_arm.name
    src_arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # Read rest geometry from source armature in Edit Mode to preserve exact head, tail, roll, connect.
    bpy.ops.object.select_all(action="DESELECT")
    src_arm.hide_viewport = False
    src_arm.select_set(True)
    bpy.context.view_layer.objects.active = src_arm
    bpy.ops.object.mode_set(mode="EDIT")
    bone_defs = []
    for bname in kept_order:
        eb = src_arm.data.edit_bones[bname]
        parent_name = eb.parent.name if eb.parent and eb.parent.name in kept_order else None
        bone_defs.append((
            bname,
            eb.head.copy(),
            eb.tail.copy(),
            eb.roll,
            parent_name,
            eb.use_connect if parent_name else False,
            eb.use_deform,
        ))
    bpy.ops.object.mode_set(mode="OBJECT")

    # Rename source armature so the clean export armature takes the canonical name.
    src_arm.name = src_name + "__src"
    src_arm.data.name = src_name + "__src"

    arm_data = bpy.data.armatures.new(src_name)
    arm = bpy.data.objects.new(src_name, arm_data)
    arm.location = src_arm.location.copy()
    arm.rotation_mode = src_arm.rotation_mode
    arm.rotation_euler = src_arm.rotation_euler.copy()
    arm.rotation_quaternion = src_arm.rotation_quaternion.copy()
    arm.scale = src_arm.scale.copy()
    coll.objects.link(arm)

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for bname, head, tail, roll, parent_name, use_connect, use_deform in bone_defs:
        eb = arm_data.edit_bones.new(bname)
        eb.head = head
        eb.tail = tail
        eb.roll = roll
        eb.use_deform = use_deform
        if parent_name:
            eb.parent = arm_data.edit_bones[parent_name]
            eb.use_connect = use_connect
    bpy.ops.object.mode_set(mode="OBJECT")

    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    return arm


def _bake_fk_actions(dst_arm, kept_order, sampled):
    """Write clean quaternion FK Actions (LINEAR, hemisphere-continuous, exact frame count) onto dst_arm."""
    rest_mat = {b.name: b.matrix_local.copy() for b in dst_arm.data.bones}
    rest_inv = {k: v.inverted() for k, v in rest_mat.items()}
    parent_of = {b.name: b.parent.name if b.parent else None for b in dst_arm.data.bones}
    linear_enum = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value

    # Remove all pre-existing actions so export_animation_mode='ACTIONS' emits only these actions.
    _assign_action(dst_arm, None)
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)

    dst_arm.animation_data_create()
    for export_name, frames in sampled.items():
        n = len(frames)
        act = bpy.data.actions.new(export_name)
        act.use_fake_user = True
        slot = act.slots.new(id_type="OBJECT", name=dst_arm.name)
        lay = act.layers.new("Layer")
        strip = lay.strips.new(type="KEYFRAME")
        bag = strip.channelbag(slot, ensure=True)

        # Precompute per-bone TRS arrays with quaternion hemisphere continuity across frames.
        bone_loc = {bn: ([], [], []) for bn in kept_order}
        bone_rot = {bn: ([], [], [], []) for bn in kept_order}
        bone_scl = {bn: ([], [], []) for bn in kept_order}
        prev_q = {}
        for pose_mats in frames:
            for bn in kept_order:
                mb = pose_mats[bn]
                pn = parent_of[bn]
                if pn is None:
                    ml = rest_inv[bn] @ mb
                else:
                    mp = pose_mats[pn]
                    ml = (mp @ rest_inv[pn] @ rest_mat[bn]).inverted() @ mb
                loc, rot, scl = ml.decompose()
                rot.normalize()
                if bn in prev_q and prev_q[bn].dot(rot) < 0.0:
                    rot = -rot
                prev_q[bn] = rot.copy()
                bl = bone_loc[bn]
                bl[0].append(loc.x); bl[1].append(loc.y); bl[2].append(loc.z)
                br_q = bone_rot[bn]
                br_q[0].append(rot.w); br_q[1].append(rot.x); br_q[2].append(rot.y); br_q[3].append(rot.z)
                bs = bone_scl[bn]
                bs[0].append(scl.x); bs[1].append(scl.y); bs[2].append(scl.z)

        interps = [linear_enum] * n
        for bn in kept_order:
            for prop, channels in (
                ("location", bone_loc[bn]),
                ("rotation_quaternion", bone_rot[bn]),
                ("scale", bone_scl[bn]),
            ):
                dp = 'pose.bones["%s"].%s' % (bn, prop)
                for idx, vals in enumerate(channels):
                    fc = bag.fcurves.new(dp, index=idx)
                    fc.keyframe_points.add(n)
                    coords = [0.0] * (2 * n)
                    coords[0::2] = (float(f) for f in range(n))
                    coords[1::2] = vals
                    fc.keyframe_points.foreach_set("co", coords)
                    fc.keyframe_points.foreach_set("interpolation", interps)
                    fc.update()

    _reset_pose(dst_arm)
    if bpy.data.actions:
        _assign_action(dst_arm, bpy.data.actions[0])


def _parent_to_bone_world(obj, arm, bone_name, world_mat):
    db = arm.data.bones[bone_name]
    parent_m = arm.matrix_world @ db.matrix_local @ Matrix.Translation((0.0, db.length, 0.0))
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = parent_m.inverted()
    obj.matrix_basis = world_mat


def _ensure_data_linked_materials(obj):
    for i, slot in enumerate(obj.material_slots):
        if slot.link != "DATA":
            mat = slot.material
            slot.link = "DATA"
            if i < len(obj.data.materials):
                obj.data.materials[i] = mat
            else:
                obj.data.materials.append(mat)


def _export_glb(filepath, objects, active_obj, image_format):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = active_obj
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_image_format=image_format,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_frame_range=False,
        export_frame_step=1,
        export_force_sampling=True,
        export_optimize_animation_size=False,
        export_optimize_animation_keep_anim_armature=True,
        export_reset_pose_bones=True,
        export_rest_position_armature=True,
        export_skins=False,
        export_all_influences=True,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
    )


def export_android(out_dir):
    android_coll = bpy.data.collections["Android"]
    src_arm = bpy.data.objects["Android"]
    meshes = sorted((o for o in android_coll.objects if o.type == "MESH"), key=lambda o: o.name)
    points = sorted((o for o in android_coll.objects if "robot_point" in o), key=lambda o: o.name)

    kept_set = {b.name for b in src_arm.data.bones if b.name not in ANDROID_PRUNED_BONES}
    kept_order = _ordered_kept_bones(src_arm, kept_set)

    action_specs = (
        [(name, "move." + name, moves.move_frames(m)) for name, m in library.LIBRARY.items()]
        + [(name, "exchange." + name, moves.move_frames(ex.android)) for name, ex in X.EXCHANGES.items()]
    )
    sampled = _sample_armature_actions(src_arm, kept_order, action_specs)

    # Record exact rest-pose world matrices of all 18 meshes and 7 point empties before reparenting.
    src_arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    rest_attachments = [(o, o.parent_bone, o.matrix_world.copy()) for o in meshes + points]

    dst_arm = _build_pruned_armature(src_arm, kept_order, android_coll)
    for o, bname, world_m in rest_attachments:
        if o.type == "MESH":
            _ensure_data_linked_materials(o)
        _parent_to_bone_world(o, dst_arm, bname, world_m)

    _bake_fk_actions(dst_arm, kept_order, sampled)
    out_path = os.path.join(out_dir, "android.glb")
    _export_glb(out_path, [dst_arm] + meshes + points, dst_arm, image_format="AUTO")
    return {
        "file": out_path,
        "bytes": os.path.getsize(out_path),
        "meshes": len(meshes),
        "points": len(points),
        "joints": len(kept_order),
        "animations": len(action_specs),
    }


def _collect_renderable_giant_meshes(giant_coll):
    """Return renderable Security Bot MESH objects honoring sub-collection hide_render and explicit exclusions."""
    obj_colls = {}

    def walk(coll, hr_path=False):
        is_root = coll == giant_coll
        hr = False if is_root else (hr_path or coll.hide_render)
        for o in coll.objects:
            obj_colls.setdefault(o.name, []).append(hr)
        for ch in coll.children:
            walk(ch, hr)

    walk(giant_coll)
    meshes = []
    for o in giant_coll.all_objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if any(o.name.startswith(p) for p in GIANT_EXCLUDED_PREFIXES):
            continue
        if any(sub in o.name for sub in GIANT_EXCLUDED_SUBSTRINGS):
            continue
        if not any(not hr for hr in obj_colls.get(o.name, [])):
            continue
        meshes.append(o)
    meshes.sort(key=lambda o: o.name)
    return meshes


def _driving_bone(obj):
    cur = obj
    while cur is not None:
        for c in cur.constraints:
            if c.type == "ARMATURE" and not c.mute and c.targets:
                return c.targets[0].subtarget
        cur = cur.parent
    return None


def export_giant(out_dir, subsurf_policy):
    giant_coll = next(c for c in bpy.data.collections if c.get("robot_giant"))
    giant_coll.hide_render = False
    giant_coll.hide_viewport = False
    src_rig = bpy.data.objects[br.GIANT_RIG]

    eff_meshes = _collect_renderable_giant_meshes(giant_coll)
    bone_of = {}
    for o in eff_meshes:
        bn = _driving_bone(o)
        if bn is None:
            raise RuntimeError("Security Bot mesh %s has no ARMATURE driving bone" % o.name)
        bone_of[o.name] = bn

    # Align viewport modifiers to render state: mute viewport-quality drivers first so levels stick.
    subsurf_cap = None if subsurf_policy == "full" else int(subsurf_policy)
    for o in eff_meshes:
        if o.animation_data and o.animation_data.drivers:
            for dr in o.animation_data.drivers:
                if "modifiers" in dr.data_path:
                    dr.mute = True
        for m in o.modifiers:
            m.show_viewport = m.show_render
            if m.type == "SUBSURF":
                m.levels = m.render_levels if subsurf_cap is None else min(m.render_levels, subsurf_cap)

    # Keep all 65 attached mesh bones, all 8 GIANT_POINTS target bones, and all their ancestors.
    kept_set = set()
    for bname in set(bone_of.values()) | set(br.GIANT_POINTS.values()):
        b = src_rig.data.bones[bname]
        while b is not None:
            kept_set.add(b.name)
            b = b.parent
    kept_order = _ordered_kept_bones(src_rig, kept_set)

    action_specs = [(name, "giant." + name, moves.move_frames(ex.android)) for name, ex in X.EXCHANGES.items()]
    sampled = _sample_armature_actions(src_rig, kept_order, action_specs)

    # Evaluate and bake every Security Bot mesh in REST pose into its driving bone's frame (positive det).
    src_rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    baked_specs = []
    neg_flipped = 0
    for o in eff_meshes:
        bname = bone_of[o.name]
        db = src_rig.data.bones[bname]
        ev = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        me.validate(verbose=False, clean_customdata=False)
        m_bone_world = src_rig.matrix_world @ db.matrix_local
        m_to_bone = m_bone_world.inverted() @ ev.matrix_world
        me.transform(m_to_bone)
        if m_to_bone.to_3x3().determinant() < 0.0:
            me.flip_normals()
            neg_flipped += 1
        me.name = o.name + ".mesh"
        orig_name = o.name
        o.name = orig_name + "__orig"
        o.hide_viewport = True
        o.hide_render = True
        baked_specs.append((orig_name, me, bname, m_bone_world.copy()))

    export_coll = bpy.data.collections.new("GiantExport")
    bpy.context.scene.collection.children.link(export_coll)
    dst_rig = _build_pruned_armature(src_rig, kept_order, export_coll)

    baked_objs = []
    for orig_name, me, bname, m_bone_world in baked_specs:
        no = bpy.data.objects.new(orig_name, me)
        export_coll.objects.link(no)
        _ensure_data_linked_materials(no)
        _parent_to_bone_world(no, dst_rig, bname, m_bone_world)
        baked_objs.append(no)

    # Synthesize the 8 GIANT_POINTS empties matching build_robot.py:giant_points (g_core at Chest midpoint).
    point_objs = []
    for pname, bname in br.GIANT_POINTS.items():
        db = dst_rig.data.bones[bname]
        co_local = (db.head_local + db.tail_local) / 2.0 if pname == "g_core" else db.head_local
        world_pos = dst_rig.matrix_world @ co_local
        bone_world_rot = (dst_rig.matrix_world @ db.matrix_local).to_3x3().normalized().to_quaternion()
        world_m = Matrix.LocRotScale(world_pos, bone_world_rot, Vector((1.0, 1.0, 1.0)))
        e = bpy.data.objects.new("point." + pname, None)
        e.empty_display_size = 0.05
        export_coll.objects.link(e)
        _parent_to_bone_world(e, dst_rig, bname, world_m)
        point_objs.append(e)

    _bake_fk_actions(dst_rig, kept_order, sampled)
    out_path = os.path.join(out_dir, "giant.glb")
    _export_glb(out_path, [dst_rig] + baked_objs + point_objs, dst_rig, image_format="NONE")
    return {
        "file": out_path,
        "bytes": os.path.getsize(out_path),
        "meshes": len(baked_objs),
        "neg_flipped": neg_flipped,
        "points": len(point_objs),
        "joints": len(kept_order),
        "pruned_joints": len(src_rig.data.bones) - len(kept_order),
        "animations": len(action_specs),
        "subsurf_policy": subsurf_policy,
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="export_gltf.py")
    ap.add_argument("--out", default=os.path.join(HERE, "gltf"))
    ap.add_argument(
        "--giant-subsurf",
        default=str(br.GIANT_SUBSURF_LOW),
        help="Security Bot Subsurf cap: integer level (default GIANT_SUBSURF_LOW=1) or 'full'",
    )
    args = ap.parse_args(argv)

    blend_path = bpy.data.filepath
    if not blend_path:
        raise RuntimeError("Open robot.blend on the Blender command line before running export_gltf.py")
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)

    cam_path = _export_cameras(out_dir)
    android_summary = export_android(out_dir)

    # Reopen robot.blend cleanly in memory so Android mutations never touch Giant export.
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    giant_summary = export_giant(out_dir, args.giant_subsurf)

    print("EXPORT_SUMMARY:" + json.dumps({
        "cameras": cam_path,
        "android": android_summary,
        "giant": giant_summary,
    }, indent=2))


if __name__ == "__main__":
    main()
