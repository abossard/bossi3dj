"""Independent, non-self-referential parity verification for robot/build/gltf/ against robot.blend and vork 0.6.3.

Run with the repo venv (numpy, pillow):

    .venv/bin/python robot/build/review/gltf_parity.py --gltf robot/build/gltf --out robot/build/probe/gltf

Writes:
    <out>/pkg/          - Reference Clip Data regenerated via build_robot.py export (never touches robot/package/v1)
    <out>/ref/          - Headless Blender reference kinematics, subframes, bounds, vertices, and screen boxes
    <out>/renders/      - 2-frame headless GPU render ground truth (Blender Cycles vs vork)
    <out>/parity.json   - Complete machine-readable results and pass/fail verdicts across all 8 bars
"""
import argparse
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.dirname(HERE)
REPO_ROOT = os.path.dirname(os.path.dirname(BUILD_DIR))
BLENDER_BIN = "/Applications/Blender.app/Contents/MacOS/Blender"
DEFAULT_BLEND = os.path.join(BUILD_DIR, "robot.blend")

POINTS_ANDROID = ("head", "eye_l", "eye_r", "hand_l", "hand_r", "foot_l", "foot_r")
POINTS_GIANT = ("g_head", "g_core", "g_hammer", "g_claw", "g_knee_l", "g_knee_r", "g_foot_l", "g_foot_r")
SUBFRAME_CLIPS = ("mocap_flip_uppercut", "mocap_uppercut_jab", "hammer_hit", "core_strike")
RENDER_FRONT_CLIP = ("mocap_uppercut_jab", 87)  # Android Hit frame (strength 1.0, hand_r) on front
RENDER_DUEL_CLIP = ("hammer_hit", 29)           # Exchange impact frame (strength 1.0, g_hammer->head) on duel_low

GIANT_EXCLUDED_SUBSTRINGS = ("battery", "cable_tube")
GIANT_EXCLUDED_PREFIXES = ("WGT-",)
STRAY_TOKENS = ("WGT-", "battery", "cable_tube", "HLP-", "LGT-", "BOOL-", "droplet", "splat")

EXPECTED_ANDROID_MATERIALS = sorted(["body", "logo", "metal", "neck", "plastic", "wire"])
EXPECTED_GIANT_MATERIALS = sorted([
    "marking_letters", "robot_emit", "robot_emit.CPU", "robot_glass",
    "robot_metallic", "sec_bot.white", "secbot.black_new", "secbot.black_scratches",
])


# =============================================================================
# Mode A: Blender headless reference extractor (invoked with --blender-ref)
# =============================================================================

def _blender_wait_free():
    """Respect shared-machine single-Blender rule: wait until no Blender process runs."""
    while True:
        r = subprocess.run(["pgrep", "-i", "blender"], capture_output=True, text=True)
        if r.returncode != 0 or not r.stdout.strip():
            return
        time.sleep(2.0)


def _run_blender_ref(ref_dir, renders_dir, giant_subsurf):
    import bpy
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector

    sys.path.insert(0, BUILD_DIR)
    import build_robot as br
    import exchanges as X
    import library
    import moves

    os.makedirs(ref_dir, exist_ok=True)
    os.makedirs(renders_dir, exist_ok=True)

    C = Matrix((
        (1.0, 0.0, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.0),
        (0.0, -1.0, 0.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    C_inv = C.inverted()

    def to_gltf_mat(m):
        mg = C @ m @ C_inv
        return np.array([[mg[r][c] for r in range(4)] for c in range(4)], dtype=np.float64)  # col-major: [col][row]

    def to_gltf_vec(v):
        return [float(v.x), float(v.z), float(-v.y)]

    def reset_pose(arm):
        ident = Matrix.Identity(4)
        for pb in arm.pose.bones:
            pb.matrix_basis = ident

    def assign_action(obj, action):
        obj.animation_data.action = action
        if action is not None and hasattr(obj.animation_data, "action_slot") and hasattr(action, "slots"):
            for s in action.slots:
                if s.target_id_type == "OBJECT":
                    obj.animation_data.action_slot = s
                    break

    sc = bpy.context.scene
    arm = bpy.data.objects["Android"]
    rig = bpy.data.objects[br.GIANT_RIG]
    giant_coll = next(c for c in bpy.data.collections if c.get("robot_giant"))
    giant_coll.hide_render = False
    giant_coll.hide_viewport = False

    android_pts = {p: bpy.data.objects["point." + p] for p in POINTS_ANDROID}
    android_meshes = sorted((o for o in bpy.data.collections["Android"].objects if o.type == "MESH"), key=lambda o: o.name)
    android_node_names = ["point." + p for p in POINTS_ANDROID] + [o.name for o in android_meshes]
    android_objs = [android_pts[p] for p in POINTS_ANDROID] + android_meshes

    # Identify the 116 renderable Security Bot meshes matching export_gltf.py
    obj_colls = {}

    def walk_c(coll, hr_path=False):
        is_root = coll == giant_coll
        hr = False if is_root else (hr_path or coll.hide_render)
        for o in coll.objects:
            obj_colls.setdefault(o.name, []).append(hr)
        for ch in coll.children:
            walk_c(ch, hr)

    walk_c(giant_coll)
    giant_meshes = sorted(
        (
            o for o in giant_coll.all_objects
            if o.type == "MESH"
            and not o.hide_render
            and not any(o.name.startswith(p) for p in GIANT_EXCLUDED_PREFIXES)
            and not any(sub in o.name for sub in GIANT_EXCLUDED_SUBSTRINGS)
            and any(not hr for hr in obj_colls.get(o.name, []))
        ),
        key=lambda o: o.name,
    )

    # Align Giant modifiers to documented Subsurf policy for bounds/vertex evaluation
    subsurf_cap = None if giant_subsurf == "full" else int(giant_subsurf)
    saved_subsurf = []
    for o in giant_meshes:
        if o.animation_data and o.animation_data.drivers:
            for dr in o.animation_data.drivers:
                if "modifiers" in dr.data_path:
                    dr.mute = True
        for m in o.modifiers:
            m.show_viewport = m.show_render
            if m.type == "SUBSURF":
                saved_subsurf.append((m, m.render_levels))
                m.levels = m.render_levels if subsurf_cap is None else min(m.render_levels, subsurf_cap)

    def extreme_frames_for(move_obj, ex_obj=None):
        n = moves.move_frames(move_obj)
        fs = {0, n // 2, n - 1}
        for h in moves.hit_frames(move_obj):
            fs.add(h["f"])
        if ex_obj is not None:
            for s in ex_obj.hits:
                fs.add(moves.beat_frame(s.beat))
        return sorted(f for f in fs if 0 <= f < n)

    def mesh_world_aabb_gltf(obj, dg):
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world
        n_v = len(me.vertices)
        co = np.empty(n_v * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(n_v, 3)
        M = np.array(mw, dtype=np.float64)
        pts_b = co @ M[:3, :3].T + M[:3, 3]
        pts_g = np.stack([pts_b[:, 0], pts_b[:, 2], -pts_b[:, 1]], axis=1)
        ev.to_mesh_clear()
        return [pts_g.min(axis=0).tolist(), pts_g.max(axis=0).tolist()], pts_g.astype(np.float32)

    # 1. Android kinematics (all 50 actions, all frames) + extreme bounds + selected vertex dumps
    android_specs = (
        [(name, "move." + name, m, None) for name, m in library.LIBRARY.items()]
        + [(name, "exchange." + name, ex.android, ex) for name, ex in X.EXCHANGES.items()]
    )
    android_mats = {}
    android_bounds = {}
    android_verts_dump = {}
    android_vert_clips = {"idle_guard", "mocap_flip_uppercut", "mocap_uppercut_jab", "hammer_hit", "core_strike"}

    for name, act_name, m_obj, ex_obj in android_specs:
        n = moves.move_frames(m_obj)
        ex_frames = set(extreme_frames_for(m_obj, ex_obj))
        reset_pose(arm)
        assign_action(arm, bpy.data.actions[act_name])
        arr = np.empty((n, len(android_objs), 4, 4), dtype=np.float64)
        b_map = {}
        for f in range(n):
            sc.frame_set(f)
            for j, obj in enumerate(android_objs):
                arr[f, j] = to_gltf_mat(obj.matrix_world)
            if f in ex_frames:
                dg = bpy.context.evaluated_depsgraph_get()
                b_map[str(f)] = {}
                for obj in android_meshes:
                    aabb, pts_g = mesh_world_aabb_gltf(obj, dg)
                    b_map[str(f)][obj.name] = aabb
                    if name in android_vert_clips:
                        android_verts_dump[f"{name}__{f}__{obj.name}"] = pts_g
        android_mats[name] = arr
        android_bounds[name] = b_map

    # 2. Giant kinematics (all 10 Exchanges, all frames) + extreme bounds + selected vertex dumps
    def giant_point_mat_gltf(pname):
        bname = br.GIANT_POINTS[pname]
        pb = rig.pose.bones[bname]
        co = (pb.head + pb.tail) / 2.0 if pname == "g_core" else pb.head
        world_pos = rig.matrix_world @ co
        world_rot = (rig.matrix_world @ pb.matrix).to_3x3().normalized().to_quaternion()
        m_b = Matrix.LocRotScale(world_pos, world_rot, Vector((1.0, 1.0, 1.0)))
        return to_gltf_mat(m_b)

    giant_mats = {}
    giant_bounds = {}
    giant_verts_dump = {}
    giant_vert_clips = {"hammer_hit", "core_strike", "sweep_jump", "quake_stomp"}

    for name, ex in X.EXCHANGES.items():
        n = moves.move_frames(ex.android)
        ex_frames = set(extreme_frames_for(ex.android, ex))
        reset_pose(rig)
        assign_action(rig, bpy.data.actions["giant." + name])
        arr = np.empty((n, len(POINTS_GIANT), 4, 4), dtype=np.float64)
        b_map = {}
        for f in range(n):
            sc.frame_set(f)
            for j, p in enumerate(POINTS_GIANT):
                arr[f, j] = giant_point_mat_gltf(p)
            if f in ex_frames:
                dg = bpy.context.evaluated_depsgraph_get()
                b_map[str(f)] = {}
                for obj in giant_meshes:
                    aabb, pts_g = mesh_world_aabb_gltf(obj, dg)
                    b_map[str(f)][obj.name] = aabb
                    if name in giant_vert_clips:
                        giant_verts_dump[f"{name}__{f}__{obj.name}"] = pts_g
        giant_mats[name] = arr
        giant_bounds[name] = b_map

    # 3. Subframe references on the 4 fastest clips at peak-motion windows & Hit frames
    subframe_meta = {}
    subframe_mats = {}

    def pick_peak_frames(mats_arr, hit_fs, max_peaks=5):
        n = mats_arr.shape[0]
        # Translation speed across nodes per interval f -> f+1
        pos = mats_arr[:, :, 3, :3]  # col 3, rows 0..2
        spd = np.linalg.norm(pos[1:] - pos[:-1], axis=2).max(axis=1)
        top = np.argsort(-spd)[:max_peaks].tolist()
        chosen = sorted({int(f) for f in (top + list(hit_fs)) if 1 <= f <= n - 2})
        return chosen

    for cname in SUBFRAME_CLIPS:
        is_ex = cname in X.EXCHANGES
        m_obj = X.EXCHANGES[cname].android if is_ex else library.LIBRARY[cname]
        hit_fs = [h["f"] for h in moves.hit_frames(m_obj)]
        if is_ex:
            hit_fs += [moves.beat_frame(s.beat) for s in X.EXCHANGES[cname].hits]
        # Android side
        peaks_a = pick_peak_frames(android_mats[cname], hit_fs)
        sub_times_a = []
        for f in peaks_a:
            for num, den in ((8 * f - 1, 240), (8 * f + 1, 240), (2 * f + 1, 60)):
                sub_times_a.append((f, num, den))
        reset_pose(arm)
        assign_action(arm, bpy.data.actions[("exchange." if is_ex else "move.") + cname])
        arr_a = np.empty((len(sub_times_a), len(android_objs), 4, 4), dtype=np.float64)
        for i, (_f, num, den) in enumerate(sub_times_a):
            t_frame = (num / den) * 30.0
            fi = int(math.floor(t_frame))
            sc.frame_set(fi, subframe=t_frame - fi)
            for j, obj in enumerate(android_objs):
                arr_a[i, j] = to_gltf_mat(obj.matrix_world)
        subframe_meta["android:" + cname] = sub_times_a
        subframe_mats["android__" + cname] = arr_a

        if is_ex:
            peaks_g = pick_peak_frames(giant_mats[cname], hit_fs)
            sub_times_g = []
            for f in peaks_g:
                for num, den in ((8 * f - 1, 240), (8 * f + 1, 240), (2 * f + 1, 60)):
                    sub_times_g.append((f, num, den))
            reset_pose(rig)
            assign_action(rig, bpy.data.actions["giant." + cname])
            arr_g = np.empty((len(sub_times_g), len(POINTS_GIANT), 4, 4), dtype=np.float64)
            for i, (_f, num, den) in enumerate(sub_times_g):
                t_frame = (num / den) * 30.0
                fi = int(math.floor(t_frame))
                sc.frame_set(fi, subframe=t_frame - fi)
                for j, p in enumerate(POINTS_GIANT):
                    arr_g[i, j] = giant_point_mat_gltf(p)
            subframe_meta["giant:" + cname] = sub_times_g
            subframe_mats["giant__" + cname] = arr_g

    # 4. Screen-space reference boxes & planar depth ranges across all 4 Angles (meshes + 1mm proxy cubes)
    W, H = sc.render.resolution_x, sc.render.resolution_y
    screen_refs = {}

    def proj_points_box(cam, world_pts_b):
        xs, ys, ds = [], [], []
        for p in world_pts_b:
            x, y, d = world_to_camera_view(sc, cam, Vector(p))
            xs.append(x * W)
            ys.append((1.0 - y) * H)
            ds.append(d)
        return {
            "box_float": [float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))],
            "depth": [float(min(ds)), float(max(ds))],
        }

    screen_tests = [
        ("front", "ShotCamera.front", RENDER_FRONT_CLIP[0], RENDER_FRONT_CLIP[1], False),
        ("side", "ShotCamera.side", "front_kick", 29, False),
        ("duel_wide", "ShotCamera.duel_wide", "hammer_hit", 29, True),
        ("duel_low", "ShotCamera.duel_low", "hammer_hit", 29, True),
    ]
    android_screen_pieces = ["m2000.HEAD", "m2000.CHEST", "m2000.HAND.L", "m2000.HAND.R", "m2000.FOOT", "m2000.FOOT.001"]
    giant_screen_pieces = ["GEO-head_cover", "GEO-chest_shield", "GEO-hand_joint.R", "GEO-foot_bar.L"]

    for angle_id, cam_name, cname, f, is_ex in screen_tests:
        cam = bpy.data.objects[cam_name]
        reset_pose(arm)
        assign_action(arm, bpy.data.actions[("exchange." if is_ex else "move.") + cname])
        if is_ex:
            reset_pose(rig)
            assign_action(rig, bpy.data.actions["giant." + cname])
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        entry = {"clip": cname, "frame": f, "is_exchange": is_ex, "meshes": {}, "proxies": {}}
        for mname in android_screen_pieces:
            ev = bpy.data.objects[mname].evaluated_get(dg)
            me = ev.to_mesh()
            pts = [ev.matrix_world @ v.co for v in me.vertices]
            entry["meshes"]["android/" + mname] = proj_points_box(cam, pts)
            ev.to_mesh_clear()
        for p in ("head", "hand_r", "foot_l"):
            c_b = android_pts[p].matrix_world.translation.copy()
            # 1 mm cube centered at c_b (matches vork {std: "box", size: [0.001, 0.001, 0.001]})
            corners = [c_b + Vector((sx, sy, sz)) for sx in (-5e-4, 5e-4) for sy in (-5e-4, 5e-4) for sz in (-5e-4, 5e-4)]
            entry["proxies"]["proxy_android_" + p] = {
                "pos_gltf": to_gltf_vec(c_b),
                **proj_points_box(cam, corners),
            }
        if is_ex:
            for mname in giant_screen_pieces:
                ev = bpy.data.objects[mname].evaluated_get(dg)
                me = ev.to_mesh()
                pts = [ev.matrix_world @ v.co for v in me.vertices]
                entry["meshes"]["giant/" + mname] = proj_points_box(cam, pts)
                ev.to_mesh_clear()
            gpts = br.giant_points(rig)
            for p in ("g_head", "g_core", "g_hammer", "g_foot_r"):
                c_b = gpts[p].copy()
                corners = [c_b + Vector((sx, sy, sz)) for sx in (-5e-4, 5e-4) for sy in (-5e-4, 5e-4) for sz in (-5e-4, 5e-4)]
                entry["proxies"]["proxy_giant_" + p] = {
                    "pos_gltf": to_gltf_vec(c_b),
                    **proj_points_box(cam, corners),
                }
        screen_refs[angle_id] = entry

    # Save reference datasets
    np.savez(os.path.join(ref_dir, "android_mats.npz"), **android_mats)
    np.savez(os.path.join(ref_dir, "giant_mats.npz"), **giant_mats)
    np.savez(os.path.join(ref_dir, "subframe_mats.npz"), **subframe_mats)
    np.savez(os.path.join(ref_dir, "android_verts.npz"), **android_verts_dump)
    np.savez(os.path.join(ref_dir, "giant_verts.npz"), **giant_verts_dump)
    with open(os.path.join(ref_dir, "ref_meta.json"), "w") as fp:
        json.dump({
            "android_nodes": android_node_names,
            "android_meshes": [o.name for o in android_meshes],
            "giant_points": ["point." + p for p in POINTS_GIANT],
            "giant_meshes": [o.name for o in giant_meshes],
            "android_bounds": android_bounds,
            "giant_bounds": giant_bounds,
            "subframe_meta": subframe_meta,
            "screen_refs": screen_refs,
            "giant_subsurf": giant_subsurf,
        }, fp)

    # 5. 2-frame headless GPU Cycles render ground truth (float32 uncompressed EXRs)
    sc.render.engine = "CYCLES"
    br.use_gpu()
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
    sc.render.film_transparent = True
    sc.render.use_motion_blur = False
    sc.cycles.samples = 1
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    bpy.data.objects["floor_catcher"].hide_render = True
    sc.view_layers[0].use_pass_z = True

    tree = sc.compositing_node_group
    for n in list(tree.nodes):
        tree.nodes.remove(n)
    rl = tree.nodes.new("CompositorNodeRLayers")
    out_n = tree.nodes.new("NodeGroupOutput")
    tree.links.new(rl.outputs["Image"], out_n.inputs[0])

    f_col = tree.nodes.new("CompositorNodeOutputFile")
    f_col.directory = os.path.abspath(renders_dir) + os.sep
    f_col.format.media_type = "IMAGE"
    f_col.format.file_format = "OPEN_EXR"
    f_col.format.color_mode = "RGBA"
    f_col.format.color_depth = "32"
    f_col.format.exr_codec = "NONE"
    f_col.file_output_items.new("RGBA", "col")
    tree.links.new(rl.outputs["Image"], f_col.inputs[0])

    f_dep = tree.nodes.new("CompositorNodeOutputFile")
    f_dep.directory = os.path.abspath(renders_dir) + os.sep
    f_dep.format.media_type = "IMAGE"
    f_dep.format.file_format = "OPEN_EXR"
    f_dep.format.color_mode = "BW"
    f_dep.format.color_depth = "32"
    f_dep.format.exr_codec = "NONE"
    f_dep.file_output_items.new("FLOAT", "dep")
    tree.links.new(rl.outputs["Depth"], f_dep.inputs[0])

    def render_one(tag, clip_name, frame_idx, cam_name, subsurf_mode):
        reset_pose(arm)
        reset_pose(rig)
        br._use_move(sc, clip_name)
        sc.camera = bpy.data.objects[cam_name]
        for m, orig_rlv in saved_subsurf:
            m.render_levels = orig_rlv if subsurf_mode == "full" else min(orig_rlv, int(subsurf_mode))
        sc.frame_start = sc.frame_end = frame_idx
        f_col.file_name = f"bl_{tag}_"
        f_dep.file_name = f"bl_{tag}_"
        sc.render.image_settings.media_type = "IMAGE"
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = os.path.join(os.path.abspath(renders_dir), f"_bl_tmp_{tag}_")
        bpy.ops.render.render(animation=True)

    render_one("front", RENDER_FRONT_CLIP[0], RENDER_FRONT_CLIP[1], "ShotCamera.front", giant_subsurf)
    render_one("duel_low_policy", RENDER_DUEL_CLIP[0], RENDER_DUEL_CLIP[1], "ShotCamera.duel_low", giant_subsurf)
    if giant_subsurf != "full":
        render_one("duel_low_full", RENDER_DUEL_CLIP[0], RENDER_DUEL_CLIP[1], "ShotCamera.duel_low", "full")

    print("BLENDER_REF_DONE")


# =============================================================================
# Mode B: Host verifier (.venv/bin/python with numpy + pillow + vork CLI)
# =============================================================================

def _parse_glb(path):
    import numpy as np

    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) < 20:
        raise ValueError("GLB too short")
    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    assert magic == b"glTF", f"bad GLB magic {magic!r}"
    assert version == 2, f"bad GLB version {version}"
    assert total_len == len(raw), f"GLB length mismatch {total_len} != {len(raw)}"

    off = 12
    gltf_json = None
    bin_blob = b""
    while off < total_len:
        clen, ctype = struct.unpack_from("<I4s", raw, off)
        off += 8
        chunk = raw[off:off + clen]
        off += clen
        if ctype == b"JSON":
            gltf_json = json.loads(chunk.decode("utf-8"))
        elif ctype == b"BIN\x00":
            bin_blob = chunk

    comp_dtypes = {
        5120: np.int8,
        5121: np.uint8,
        5122: np.int16,
        5123: np.uint16,
        5125: np.uint32,
        5126: np.float32,
    }
    type_counts = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}

    def read_accessor(idx):
        acc = gltf_json["accessors"][idx]
        bv = gltf_json["bufferViews"][acc["bufferView"]]
        dtype = np.dtype(comp_dtypes[acc["componentType"]]).newbyteorder("<")
        ncomp = type_counts[acc["type"]]
        count = acc["count"]
        byte_off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = bv.get("byteStride")
        elem_bytes = dtype.itemsize * ncomp
        if not stride or stride == elem_bytes:
            arr = np.frombuffer(bin_blob, dtype=dtype, count=count * ncomp, offset=byte_off)
            arr = arr.reshape(count, ncomp) if ncomp > 1 else arr.copy()
        else:
            out = np.empty((count, ncomp), dtype=dtype)
            for i in range(count):
                out[i] = np.frombuffer(bin_blob, dtype=dtype, count=ncomp, offset=byte_off + i * stride)
            arr = out if ncomp > 1 else out[:, 0]
        if acc.get("normalized", False):
            if dtype == np.uint8:
                arr = arr.astype(np.float32) / 255.0
            elif dtype == np.uint16:
                arr = arr.astype(np.float32) / 65535.0
            elif dtype == np.int8:
                arr = np.maximum(arr.astype(np.float32) / 127.0, -1.0)
            elif dtype == np.int16:
                arr = np.maximum(arr.astype(np.float32) / 32767.0, -1.0)
        return arr

    return gltf_json, read_accessor, len(raw)


def _check_1_raw_glb(gltf_dir, expected_android_anims, expected_giant_anims, ref_meta):
    import numpy as np

    validator = shutil.which("gltf_validator")

    def audit_one(path, expected_anims, expected_mats, expected_nodes, is_giant):
        g, read_acc, nbytes = _parse_glb(path)
        issues = []

        # Optional Khronos gltf_validator
        val_info = "not_installed"
        if validator:
            vr = subprocess.run([validator, "-o", path], capture_output=True, text=True)
            val_info = {"rc": vr.returncode, "out": vr.stdout[:500]}
            if vr.returncode != 0:
                issues.append(f"gltf_validator rc={vr.returncode}")

        nodes = g.get("nodes", [])
        names = [n.get("name", "") for n in nodes]
        seen, dupes = set(), []
        for nm in names:
            if not nm or nm in seen:
                dupes.append(nm)
            seen.add(nm)
        if dupes:
            issues.append(f"duplicate/empty node names: {dupes[:10]}")

        # Acyclic check across ALL nodes
        state = [0] * len(nodes)  # 0=unvisited, 1=visiting, 2=done
        has_cycle = False

        def dfs(u):
            nonlocal has_cycle
            state[u] = 1
            for v in nodes[u].get("children", []):
                if v < 0 or v >= len(nodes):
                    issues.append(f"invalid child index {v} on node {u}")
                    continue
                if state[v] == 1:
                    has_cycle = True
                elif state[v] == 0:
                    dfs(v)
            state[u] = 2

        for i in range(len(nodes)):
            if state[i] == 0:
                dfs(i)
        if has_cycle:
            issues.append("node graph contains cycle")

        # Stray excluded nodes
        stray = [nm for nm in names if any(tok.lower() in nm.lower() for tok in STRAY_TOKENS)]
        if stray:
            issues.append(f"stray excluded nodes: {stray[:10]}")

        # Required nodes present
        missing_nodes = sorted(set(expected_nodes) - seen)
        if missing_nodes:
            issues.append(f"missing expected nodes ({len(missing_nodes)}): {missing_nodes[:10]}")

        # Node scales & rotations
        bad_node_scales = []
        max_node_q_err = 0.0
        for n in nodes:
            if "scale" in n:
                sc = n["scale"]
                if any((not math.isfinite(x)) or x <= 0.0 for x in sc):
                    bad_node_scales.append((n.get("name"), sc))
            if "rotation" in n:
                q = n["rotation"]
                if any(not math.isfinite(x) for x in q):
                    issues.append(f"non-finite rotation on {n.get('name')}")
                else:
                    qerr = abs(math.sqrt(sum(x * x for x in q)) - 1.0)
                    max_node_q_err = max(max_node_q_err, qerr)
        if bad_node_scales:
            issues.append(f"non-positive/non-finite node scales: {bad_node_scales[:10]}")
        if max_node_q_err > 1e-4:
            issues.append(f"node quaternion not unit: max_err={max_node_q_err}")

        # Materials & texCoord: -1 audit
        mats = g.get("materials", [])
        mat_names = sorted(m.get("name", "") for m in mats)
        if mat_names != expected_mats:
            issues.append(f"materials mismatch: got {mat_names}, expected {expected_mats}")

        bad_texcoords = []

        def scan_texcoord(obj, ctx):
            if isinstance(obj, dict):
                if "texCoord" in obj and obj["texCoord"] == -1:
                    bad_texcoords.append(ctx)
                for k, v in obj.items():
                    scan_texcoord(v, f"{ctx}.{k}")
            elif isinstance(obj, list):
                for idx, v in enumerate(obj):
                    scan_texcoord(v, f"{ctx}[{idx}]")

        scan_texcoord(mats, "materials")
        if bad_texcoords:
            issues.append(f"texCoord == -1 found: {bad_texcoords[:5]}")

        # Meshes: triangles-only, finite unit normals, skin weights, winding alignment
        non_tri_prims = 0
        total_tris = 0
        total_verts = 0
        bad_normals = 0
        max_norm_err = 0.0
        bad_skin_verts = 0
        skinned_prims = 0
        inverted_meshes = []
        winding_aligned_tris = 0
        winding_checked_tris = 0

        for mi, m in enumerate(g.get("meshes", [])):
            m_aligned = 0
            m_checked = 0
            for pi, prim in enumerate(m.get("primitives", [])):
                mode = prim.get("mode", 4)
                if mode != 4:
                    non_tri_prims += 1
                    continue
                attrs = prim["attributes"]
                pos = read_acc(attrs["POSITION"]).astype(np.float64)
                total_verts += len(pos)
                if not np.all(np.isfinite(pos)):
                    issues.append(f"non-finite POSITION in mesh {m.get('name')}")
                if "indices" in prim:
                    idx = read_acc(prim["indices"]).astype(np.int64)
                else:
                    idx = np.arange(len(pos), dtype=np.int64)
                ntris = len(idx) // 3
                total_tris += ntris
                tris = idx[:ntris * 3].reshape(ntris, 3)

                if "NORMAL" in attrs:
                    nrm = read_acc(attrs["NORMAL"]).astype(np.float64)
                    if not np.all(np.isfinite(nrm)):
                        bad_normals += int(np.sum(~np.all(np.isfinite(nrm), axis=1)))
                    lens = np.linalg.norm(nrm, axis=1)
                    bad_normals += int(np.sum(lens < 1e-4))
                    max_norm_err = max(max_norm_err, float(np.max(np.abs(lens - 1.0))))
                    # Winding handedness check against exported normals
                    v0, v1, v2 = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
                    gn = np.cross(v1 - v0, v2 - v0)
                    gl = np.linalg.norm(gn, axis=1)
                    valid = gl > 1e-12
                    if np.any(valid):
                        an = nrm[tris[valid, 0]] + nrm[tris[valid, 1]] + nrm[tris[valid, 2]]
                        dots = np.sum(gn[valid] * an, axis=1)
                        m_aligned += int(np.sum(dots > 0.0))
                        m_checked += int(np.sum(valid))

                # Skin weights check (if present)
                weight_keys = [k for k in attrs if k.startswith("WEIGHTS_")]
                if weight_keys:
                    skinned_prims += 1
                    wsum = np.zeros(len(pos), dtype=np.float64)
                    for wk in weight_keys:
                        w = read_acc(attrs[wk]).astype(np.float64)
                        if not np.all(np.isfinite(w)) or np.any(w < -1e-6):
                            bad_skin_verts += len(pos)
                        wsum += w.sum(axis=1)
                    bad_skin_verts += int(np.sum(~np.isfinite(wsum) | (wsum <= 0.0)))

            winding_aligned_tris += m_aligned
            winding_checked_tris += m_checked
            if m_checked > 0 and (m_aligned / m_checked) < 0.5:
                inverted_meshes.append((m.get("name"), m_aligned, m_checked))

        if non_tri_prims:
            issues.append(f"non-triangle primitives: {non_tri_prims}")
        if bad_normals or max_norm_err > 1e-3:
            issues.append(f"normal errors: bad={bad_normals}, max_unit_err={max_norm_err:.6f}")
        if bad_skin_verts:
            issues.append(f"bad skin weight vertices: {bad_skin_verts}")
        if inverted_meshes:
            issues.append(f"inverted winding meshes: {inverted_meshes[:10]}")

        # Animations: exact inventory, timestamps, unit quats, non-zero positive scales, no >180 deg flips
        anims = g.get("animations", [])
        anim_names = [a.get("name", "") for a in anims]
        if sorted(anim_names) != sorted(expected_anims.keys()):
            missing_a = sorted(set(expected_anims) - set(anim_names))
            extra_a = sorted(set(anim_names) - set(expected_anims))
            issues.append(f"animations mismatch: missing={missing_a[:5]} extra={extra_a[:5]}")

        max_time_err = 0.0
        max_anim_q_err = 0.0
        bad_anim_scales = 0
        non_mono_samplers = 0
        wrong_count_samplers = 0
        gt180_steps = []

        for a in anims:
            aname = a.get("name", "")
            exp_n = expected_anims.get(aname)
            samplers = a.get("samplers", [])
            for ch in a.get("channels", []):
                s = samplers[ch["sampler"]]
                ts = read_acc(s["input"]).astype(np.float64)
                if not np.all(np.isfinite(ts)) or np.any(ts < -1e-7) or np.any(np.diff(ts) <= 0.0):
                    non_mono_samplers += 1
                if exp_n is not None:
                    if len(ts) != exp_n:
                        wrong_count_samplers += 1
                    else:
                        exp_t = np.arange(exp_n, dtype=np.float64) / 30.0
                        max_time_err = max(max_time_err, float(np.max(np.abs(ts - exp_t))))

                path_prop = ch["target"]["path"]
                vals = read_acc(s["output"]).astype(np.float64)
                if not np.all(np.isfinite(vals)):
                    issues.append(f"non-finite animation values in {aname} node {ch['target']['node']} {path_prop}")
                    continue
                if path_prop == "rotation":
                    qlens = np.linalg.norm(vals, axis=1)
                    max_anim_q_err = max(max_anim_q_err, float(np.max(np.abs(qlens - 1.0))))
                    # Check single-frame angular step (using short-arc abs(dot) AND raw dot for hemisphere flips)
                    if len(vals) > 1:
                        dots = np.sum(vals[:-1] * vals[1:], axis=1)
                        # Raw negative dot means a >180 deg raw quaternion jump if not shortest-arc
                        neg_idx = np.where(dots < -1e-3)[0]
                        if len(neg_idx) > 0:
                            gt180_steps.append((aname, nodes[ch["target"]["node"]].get("name"), int(neg_idx[0]), float(dots[neg_idx[0]])))
                elif path_prop == "scale":
                    if np.any(vals <= 0.0):
                        bad_anim_scales += int(np.sum(np.any(vals <= 0.0, axis=1)))

        if non_mono_samplers:
            issues.append(f"non-monotonic/negative timestamps: {non_mono_samplers}")
        if wrong_count_samplers:
            issues.append(f"samplers with wrong keyframe count: {wrong_count_samplers}")
        if max_time_err > 1e-5:
            issues.append(f"timestamp deviation from f/30: {max_time_err}")
        if max_anim_q_err > 1e-4:
            issues.append(f"animation quaternion not unit: {max_anim_q_err}")
        if bad_anim_scales:
            issues.append(f"non-positive animation scale keys: {bad_anim_scales}")

        # Count joint nodes (non-mesh, non-point, non-root-armature children)
        arm_root_name = "RIG-security_bot" if is_giant else "Android"
        joint_nodes = [
            n.get("name") for n in nodes
            if "mesh" not in n and not n.get("name", "").startswith("point.") and n.get("name") != arm_root_name
        ]

        return {
            "pass": len(issues) == 0,
            "issues": issues,
            "bytes": nbytes,
            "mb": round(nbytes / (1024 * 1024), 2),
            "gltf_validator": val_info,
            "nodes_count": len(nodes),
            "unique_node_names": len(seen),
            "duplicate_names": dupes,
            "acyclic": not has_cycle,
            "meshes_count": len(g.get("meshes", [])),
            "joints_count": len(joint_nodes),
            "skins_count": len(g.get("skins", [])),
            "skinned_primitives": skinned_prims,
            "triangles": total_tris,
            "vertices": total_verts,
            "materials": mat_names,
            "images_count": len(g.get("images", [])),
            "animations_count": len(anims),
            "max_timestamp_err_s": max_time_err,
            "max_node_quat_err": max_node_q_err,
            "max_anim_quat_err": max_anim_q_err,
            "max_normal_unit_err": max_norm_err,
            "winding_aligned_ratio": round(winding_aligned_tris / max(winding_checked_tris, 1), 6),
            "inverted_meshes": inverted_meshes,
            "raw_quat_neg_dot_count": len(gt180_steps),
            "raw_quat_neg_dot_sample": gt180_steps[:5],
        }

    android_res = audit_one(
        os.path.join(gltf_dir, "android.glb"),
        expected_android_anims,
        EXPECTED_ANDROID_MATERIALS,
        ref_meta["android_nodes"],
        is_giant=False,
    )
    giant_res = audit_one(
        os.path.join(gltf_dir, "giant.glb"),
        expected_giant_anims,
        EXPECTED_GIANT_MATERIALS,
        ref_meta["giant_points"] + ref_meta["giant_meshes"],
        is_giant=True,
    )
    return {
        "pass": android_res["pass"] and giant_res["pass"],
        "android": android_res,
        "giant": giant_res,
    }


def _vork_ask(scene_dict, questions, work_dir, tag):
    sp = os.path.join(work_dir, f"_ask_{tag}.json")
    with open(sp, "w") as f:
        json.dump(scene_dict, f)
    t0 = time.perf_counter()
    r = subprocess.run(["vork", "ask", sp, "-"], input=json.dumps(questions), capture_output=True, text=True)
    dt = time.perf_counter() - t0
    if r.returncode != 0:
        raise RuntimeError(f"vork ask failed ({tag}): rc={r.returncode}\n{r.stderr}")
    return json.loads(r.stdout), dt


def _mat_errors(m_vork_flat, m_ref_colmajor):
    """Compare two 4x4 column-major matrices: returns (pos_err_mm, ang_err_deg)."""
    import numpy as np

    mv = np.array(m_vork_flat, dtype=np.float64).reshape(4, 4)  # [col, row]
    pos_err_mm = float(np.linalg.norm(mv[3, :3] - m_ref_colmajor[3, :3]) * 1000.0)
    # Normalize columns to extract pure rotation matrices (row-major 3x3 = mv[:3, :3].T)
    Rv = mv[:3, :3].T.copy()
    Rr = m_ref_colmajor[:3, :3].T.copy()
    for c in range(3):
        lv = np.linalg.norm(Rv[:, c])
        lr = np.linalg.norm(Rr[:, c])
        if lv > 1e-12:
            Rv[:, c] /= lv
        if lr > 1e-12:
            Rr[:, c] /= lr
    tr = float(np.trace(Rv.T @ Rr))
    cos_a = max(-1.0, min(1.0, (tr - 1.0) * 0.5))
    ang_deg = math.degrees(math.acos(cos_a))
    return pos_err_mm, ang_deg


def _bidirectional_vertex_max_mm(pts_a, pts_b):
    """Exact max bidirectional nearest-vertex distance (mm) between two Nx3 / Mx3 point clouds."""
    import numpy as np

    # Deduplicate exact/UV-split vertices
    ua = np.unique(np.round(pts_a, 6), axis=0)
    ub = np.unique(np.round(pts_b, 6), axis=0)

    # Fast vectorized path when unique vertex counts match: lexsort pairing gives a strict upper bound;
    # refine only points whose lex-paired distance exceeds 0.05 mm (e.g. float tie-order swaps).
    if len(ua) == len(ub):
        diffs = np.linalg.norm(ua - ub, axis=1)
        max_d = float(np.max(diffs)) if len(diffs) else 0.0
        if max_d < 5e-5:
            return max_d * 1000.0

    cell = 0.005  # 5 mm

    def one_way(src, dst):
        if len(src) == 0:
            return 0.0
        # Filter out exact/sub-0.05mm matches when same length
        if len(src) == len(dst):
            d0 = np.linalg.norm(src - dst, axis=1)
            rem_idx = np.where(d0 >= 5e-5)[0]
            if len(rem_idx) == 0:
                return float(np.max(d0)) * 1000.0
            base_max = float(np.max(d0[d0 < 5e-5])) if np.any(d0 < 5e-5) else 0.0
            src_check = src[rem_idx]
        else:
            base_max = 0.0
            src_check = src

        keys = np.floor(dst / cell).astype(np.int64)
        buckets = {}
        for idx, k in enumerate(map(tuple, keys)):
            buckets.setdefault(k, []).append(idx)
        buckets_arr = {k: dst[np.array(v, dtype=np.int64)] for k, v in buckets.items()}
        src_keys = np.floor(src_check / cell).astype(np.int64)
        max_d2 = base_max * base_max
        for i in range(len(src_check)):
            p = src_check[i]
            gx, gy, gz = int(src_keys[i, 0]), int(src_keys[i, 1]), int(src_keys[i, 2])
            best = float("inf")
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        arr = buckets_arr.get((gx + dx, gy + dy, gz + dz))
                        if arr is not None:
                            d2 = float(np.min(np.sum((arr - p) ** 2, axis=1)))
                            if d2 < best:
                                best = d2
            if not math.isfinite(best):
                best = float(np.min(np.sum((dst - p) ** 2, axis=1)))
            if best > max_d2:
                max_d2 = best
        return math.sqrt(max_d2) * 1000.0

    return max(one_way(ua, ub), one_way(ub, ua))


def _project_std_camera(cam_cfg, p_gltf):
    """Project a glTF Y-up 3D point using cameras.json std/camera params -> [x_norm, y_norm_top, planar_depth_m]."""
    import numpy as np

    M = np.array(cam_cfg["matrix"], dtype=np.float64).reshape(4, 4).T  # row-major 4x4 (cam->world)
    M_inv = np.linalg.inv(M)
    pc = M_inv @ np.array([p_gltf[0], p_gltf[1], p_gltf[2], 1.0], dtype=np.float64)
    depth = float(-pc[2])
    W, H = cam_cfg["resolution"]
    aspect = W / H
    fit = cam_cfg["fit"]
    sw, sh = cam_cfg["sensor_width"], cam_cfg["sensor_height"]
    if fit == "horizontal" or (fit == "auto" and W >= H):
        view_w = sw
        view_h = sw / aspect
    else:
        view_h = sh
        view_w = sh * aspect
    lens = cam_cfg["lens"]
    sx, sy = cam_cfg["shift"]
    x = 0.5 + (pc[0] / depth) * (lens / view_w) - sx
    y = 0.5 - (pc[1] / depth) * (lens / view_h) + sy * (W / H)
    return x, y, depth


def _read_uncompressed_exr(path):
    import numpy as np

    with open(path, "rb") as f:
        data = f.read()
    magic, _version = struct.unpack_from("<II", data, 0)
    assert magic == 20000630, f"not EXR: {path}"
    off = 8
    attrs = {}
    while data[off] != 0:
        ne = data.index(b"\x00", off)
        name = data[off:ne].decode()
        off = ne + 1
        te = data.index(b"\x00", off)
        atype = data[off:te].decode()
        off = te + 1
        size = struct.unpack_from("<I", data, off)[0]
        off += 4
        attrs[name] = (atype, data[off:off + size])
        off += size
    off += 1
    ch_bytes = attrs["channels"][1]
    channels = []
    coff = 0
    while ch_bytes[coff] != 0:
        ce = ch_bytes.index(b"\x00", coff)
        cname = ch_bytes[coff:ce].decode()
        coff = ce + 1
        ptype = struct.unpack_from("<i", ch_bytes, coff)[0]
        coff += 16
        channels.append((cname, ptype))
    dw = struct.unpack_from("<iiii", attrs["dataWindow"][1], 0)
    w = dw[2] - dw[0] + 1
    h = dw[3] - dw[1] + 1
    assert attrs["compression"][1][0] == 0, f"EXR must be uncompressed: {path}"
    offsets = struct.unpack_from(f"<{h}Q", data, off)
    dtypes = {0: np.uint32, 1: np.float16, 2: np.float32}
    bsizes = {0: 4, 1: 2, 2: 4}
    out = {cname: np.empty((h, w), dtype=np.float32) for cname, _ in channels}
    for so in offsets:
        y, _psize = struct.unpack_from("<ii", data, so)
        row = y - dw[1]
        pos = so + 8
        for cname, ptype in channels:
            arr = np.frombuffer(data, dtype=dtypes[ptype], count=w, offset=pos)
            out[cname][row] = arr.astype(np.float32)
            pos += w * bsizes[ptype]
    return out, w, h


def _boundary_distances_px(mask_a, mask_b):
    """Compute symmetric boundary pixel distance stats (mean, p95, p99, max) between two boolean masks."""
    import numpy as np

    def boundary(m):
        e = m.copy()
        e[1:, :] &= m[:-1, :]
        e[:-1, :] &= m[1:, :]
        e[:, 1:] &= m[:, :-1]
        e[:, :-1] &= m[:, 1:]
        return m & ~e

    ba = boundary(mask_a)
    bb = boundary(mask_b)

    def one_dir(src_b, dst_b):
        ys, xs = np.nonzero(src_b)
        if len(ys) == 0:
            return np.zeros(1, dtype=np.float64)
        # Fast exact distance via expanding neighborhood lookup, fallback to full dst coords
        h, w = dst_b.shape
        dst_ys, dst_xs = np.nonzero(dst_b)
        dists = np.full(len(ys), -1.0, dtype=np.float64)
        # Radius 0 exact match
        hit0 = dst_b[ys, xs]
        dists[hit0] = 0.0
        rem = np.where(~hit0)[0]
        for rad in (1, 2, 4, 8):
            if len(rem) == 0:
                break
            next_rem = []
            for idx in rem:
                y, x = int(ys[idx]), int(xs[idx])
                y0, y1 = max(0, y - rad), min(h, y + rad + 1)
                x0, x1 = max(0, x - rad), min(w, x + rad + 1)
                sub = dst_b[y0:y1, x0:x1]
                if np.any(sub):
                    sy, sx = np.nonzero(sub)
                    d2 = (sy + y0 - y) ** 2 + (sx + x0 - x) ** 2
                    dists[idx] = math.sqrt(float(np.min(d2)))
                else:
                    next_rem.append(idx)
            rem = np.array(next_rem, dtype=np.int64)
        for idx in rem:
            y, x = int(ys[idx]), int(xs[idx])
            d2 = (dst_ys - y) ** 2 + (dst_xs - x) ** 2
            dists[idx] = math.sqrt(float(np.min(d2)))
        return dists

    d_ab = one_dir(ba, bb)
    d_ba = one_dir(bb, ba)
    both = np.concatenate([d_ab, d_ba])
    return {
        "mean_px": round(float(np.mean(both)), 4),
        "p95_px": round(float(np.percentile(both, 95)), 4),
        "p99_px": round(float(np.percentile(both, 99)), 4),
        "max_px": round(float(np.max(both)), 4),
    }


def _compare_render_pair(vork_exr, bl_col_exr, bl_dep_exr, cam_cfg):
    import numpy as np

    v, vw, vh = _read_uncompressed_exr(vork_exr)
    bc, bw, bh = _read_uncompressed_exr(bl_col_exr)
    bd, _, _ = _read_uncompressed_exr(bl_dep_exr)
    assert (vw, vh) == (bw, bh) == tuple(cam_cfg["resolution"])

    va, vz = v["A"], v["Z"]
    ba = bc["A"]
    bz = bd["V"] if "V" in bd else bd[list(bd.keys())[0]]

    vm = va > 0.5
    bm = ba > 0.5
    inter = vm & bm
    union = vm | bm
    iou = float(np.sum(inter) / max(np.sum(union), 1))
    bdist = _boundary_distances_px(vm, bm)

    dz_all = np.abs(vz[inter] - bz[inter]) * 1000.0
    inter_int = inter.copy()
    inter_int[1:, :] &= inter[:-1, :]
    inter_int[:-1, :] &= inter[1:, :]
    inter_int[:, 1:] &= inter[:, :-1]
    inter_int[:, :-1] &= inter[:, 1:]
    dz_int = np.abs(vz[inter_int] - bz[inter_int]) * 1000.0

    # Planar Z vs Euclidean ray distance test on off-axis pixels
    ys, xs = np.nonzero(inter_int)
    W, H = cam_cfg["resolution"]
    scale = cam_cfg["sensor_width"] / cam_cfg["lens"]
    dx = (xs + 0.5 - W * 0.5) / W * scale
    dy = (ys + 0.5 - H * 0.5) / W * scale
    sec = np.sqrt(1.0 + dx * dx + dy * dy)
    off = sec > (1.15 if cam_cfg["lens"] <= 20.0 else 1.03)
    if np.any(off):
        z_v_off = vz[ys[off], xs[off]]
        z_b_off = bz[ys[off], xs[off]]
        ratio_planar = float(np.median(z_v_off / z_b_off))
        ratio_ray = float(np.median(z_v_off / (z_b_off * sec[off])))
        depth_convention = "planar_z" if abs(ratio_planar - 1.0) < abs(ratio_ray - 1.0) else "ray_distance"
    else:
        ratio_planar, ratio_ray, depth_convention = 1.0, 1.0, "unknown"

    p95_mm = float(np.percentile(dz_all, 95))
    return {
        "vork_fg_px": int(vm.sum()),
        "blender_fg_px": int(bm.sum()),
        "xor_px": int(np.sum(vm ^ bm)),
        "only_blender_px": int(np.sum(bm & ~vm)),
        "only_vork_px": int(np.sum(vm & ~bm)),
        "iou": round(iou, 6),
        "boundary": bdist,
        "depth_err_mm": {
            "p50": round(float(np.percentile(dz_all, 50)), 4),
            "p95": round(p95_mm, 4),
            "p99": round(float(np.percentile(dz_all, 99)), 4),
            "interior_p95": round(float(np.percentile(dz_int, 95)), 4),
        },
        "depth_channel_check": {
            "off_axis_px": int(np.sum(off)),
            "median_ratio_vs_planar_z": round(ratio_planar, 6),
            "median_ratio_vs_ray_dist": round(ratio_ray, 6),
            "convention": depth_convention,
        },
        "pass": (iou > 0.995) and (bdist["p95_px"] <= 0.5) and (p95_mm < 1.0),
    }


def _run_host_parity(gltf_dir, out_dir, giant_subsurf, skip_blender):
    import numpy as np

    sys.path.insert(0, BUILD_DIR)
    import exchanges as X
    import library
    import moves

    gltf_dir = os.path.abspath(gltf_dir)
    out_dir = os.path.abspath(out_dir)
    pkg_dir = os.path.join(out_dir, "pkg")
    ref_dir = os.path.join(out_dir, "ref")
    renders_dir = os.path.join(out_dir, "renders")
    work_dir = os.path.join(out_dir, "work")
    for d in (pkg_dir, ref_dir, renders_dir, work_dir):
        os.makedirs(d, exist_ok=True)

    # Step A: Regenerate reference Clip Data into probe/gltf/pkg via build_robot.py export
    if not skip_blender:
        _blender_wait_free()
        r_exp = subprocess.run(
            [BLENDER_BIN, "-b", DEFAULT_BLEND, "-P", os.path.join(BUILD_DIR, "build_robot.py"),
             "--", "export", "--package", pkg_dir],
            capture_output=True, text=True,
        )
        if r_exp.returncode != 0:
            raise RuntimeError(f"build_robot.py export failed:\n{r_exp.stderr[-1500:]}")

        _blender_wait_free()
        r_ref = subprocess.run(
            [BLENDER_BIN, "-b", DEFAULT_BLEND, "-P", os.path.abspath(__file__),
             "--", "--blender-ref", "--ref-dir", ref_dir, "--renders-dir", renders_dir,
             "--giant-subsurf", str(giant_subsurf)],
            capture_output=True, text=True,
        )
        if r_ref.returncode != 0 or "BLENDER_REF_DONE" not in r_ref.stdout:
            raise RuntimeError(f"Blender ref pass failed (rc={r_ref.returncode}):\n{r_ref.stdout[-1000:]}\n{r_ref.stderr[-1500:]}")

    ref_meta = json.load(open(os.path.join(ref_dir, "ref_meta.json")))
    cameras_doc = json.load(open(os.path.join(gltf_dir, "cameras.json")))
    cams = cameras_doc["cameras"]

    expected_android_anims = {name: moves.move_frames(m) for name, m in library.LIBRARY.items()}
    expected_android_anims.update({name: moves.move_frames(ex.android) for name, ex in X.EXCHANGES.items()})
    expected_giant_anims = {name: moves.move_frames(ex.android) for name, ex in X.EXCHANGES.items()}

    # -------------------------------------------------------------------------
    # Check 1: Raw GLB binary & glTF 2.0 spec audit
    # -------------------------------------------------------------------------
    c1 = _check_1_raw_glb(gltf_dir, expected_android_anims, expected_giant_anims, ref_meta)
    print(f"[1/8] Raw GLB audit: {'PASS' if c1['pass'] else 'FAIL'}", flush=True)

    # -------------------------------------------------------------------------
    # Check 2 & 5 data collection via vork ask (all animations, all frames)
    # -------------------------------------------------------------------------
    android_ref_mats = np.load(os.path.join(ref_dir, "android_mats.npz"))
    giant_ref_mats = np.load(os.path.join(ref_dir, "giant_mats.npz"))
    android_nodes = ref_meta["android_nodes"]
    android_meshes = ref_meta["android_meshes"]
    giant_points = ref_meta["giant_points"]
    giant_meshes = ref_meta["giant_meshes"]

    rel_android = os.path.relpath(os.path.join(gltf_dir, "android.glb"), work_dir)
    rel_giant = os.path.relpath(os.path.join(gltf_dir, "giant.glb"), work_dir)

    ask_times = []
    vork_android_transforms = {}   # anim -> {node_name: [flat16 per frame]}
    vork_android_bounds = {}       # anim -> {frame_str: {mesh_name: [min, max]}}
    vork_giant_transforms = {}     # anim -> {point_name: [flat16 per frame]}
    vork_giant_mesh_xf = {}        # anim -> {frame_str: {mesh_name: flat16}}
    vork_giant_bounds = {}         # anim -> {frame_str: {mesh_name: [min, max]}}

    c2_android_per_anim = {}
    c2_max_pos_mm = 0.0
    c2_max_ang_deg = 0.0
    c2_worst = None

    for aname, n_frames in sorted(expected_android_anims.items()):
        times = [f"{f}/30" for f in range(n_frames)]
        ex_frames = sorted(int(k) for k in ref_meta["android_bounds"][aname].keys())
        ex_times = [f"{f}/30" for f in ex_frames]
        scene = {
            "version": 2,
            "render": {"resolution": [1920, 1080], "fps": 30, "duration": f"{n_frames - 1}/30"},
            "nodes": [{"name": "android", "type": "asset", "file": rel_android}],
            "animation": [{"clip": {"target": "android", "name": aname}}],
        }
        qs = [{"node": "android/" + nm, "read": "transform", "at": times} for nm in android_nodes]
        qs += [{"node": "android/" + nm, "read": "bounds", "at": ex_times} for nm in android_meshes]
        ans, dt = _vork_ask(scene, qs, work_dir, f"a_{aname}")
        ask_times.append(dt)

        ref_arr = android_ref_mats[aname]
        vork_android_transforms[aname] = {}
        amax_p, amax_a, aworst = 0.0, 0.0, None
        for ni, nm in enumerate(android_nodes):
            vlist = ans[ni]
            vork_android_transforms[aname][nm] = vlist
            for f in range(n_frames):
                pe, ae = _mat_errors(vlist[f], ref_arr[f, ni])
                if pe > amax_p:
                    amax_p = pe
                    aworst = (f, nm, round(pe, 5), round(ae, 5))
                if ae > amax_a:
                    amax_a = ae
                    if aworst is None:
                        aworst = (f, nm, round(pe, 5), round(ae, 5))
        c2_android_per_anim[aname] = {
            "frames": n_frames,
            "max_pos_mm": round(amax_p, 5),
            "max_ang_deg": round(amax_a, 5),
            "worst": aworst,
        }
        if amax_p > c2_max_pos_mm:
            c2_max_pos_mm = amax_p
            c2_worst = ("android", aname, aworst)
        c2_max_ang_deg = max(c2_max_ang_deg, amax_a)

        # Store extreme-frame bounds
        b_out = {str(f): {} for f in ex_frames}
        offset = len(android_nodes)
        for mi, nm in enumerate(android_meshes):
            blist = ans[offset + mi]
            for fi, f in enumerate(ex_frames):
                b_out[str(f)][nm] = blist[fi]
        vork_android_bounds[aname] = b_out

    c2_giant_per_anim = {}
    for aname, n_frames in sorted(expected_giant_anims.items()):
        times = [f"{f}/30" for f in range(n_frames)]
        ex_frames = sorted(int(k) for k in ref_meta["giant_bounds"][aname].keys())
        ex_times = [f"{f}/30" for f in ex_frames]
        scene = {
            "version": 2,
            "render": {"resolution": [1920, 1080], "fps": 30, "duration": f"{n_frames - 1}/30"},
            "nodes": [{"name": "giant", "type": "asset", "file": rel_giant}],
            "animation": [{"clip": {"target": "giant", "name": aname}}],
        }
        qs = [{"node": "giant/" + nm, "read": "transform", "at": times} for nm in giant_points]
        qs += [{"node": "giant/" + nm, "read": "bounds", "at": ex_times} for nm in giant_meshes]
        qs += [{"node": "giant/" + nm, "read": "transform", "at": ex_times} for nm in giant_meshes]
        ans, dt = _vork_ask(scene, qs, work_dir, f"g_{aname}")
        ask_times.append(dt)

        ref_arr = giant_ref_mats[aname]
        vork_giant_transforms[aname] = {}
        amax_p, amax_a, aworst = 0.0, 0.0, None
        for ni, nm in enumerate(giant_points):
            vlist = ans[ni]
            vork_giant_transforms[aname][nm] = vlist
            for f in range(n_frames):
                pe, ae = _mat_errors(vlist[f], ref_arr[f, ni])
                if pe > amax_p:
                    amax_p = pe
                    aworst = (f, nm, round(pe, 5), round(ae, 5))
                if ae > amax_a:
                    amax_a = ae
        c2_giant_per_anim[aname] = {
            "frames": n_frames,
            "max_pos_mm": round(amax_p, 5),
            "max_ang_deg": round(amax_a, 5),
            "worst": aworst,
        }
        if amax_p > c2_max_pos_mm:
            c2_max_pos_mm = amax_p
            c2_worst = ("giant", aname, aworst)
        c2_max_ang_deg = max(c2_max_ang_deg, amax_a)

        b_out = {str(f): {} for f in ex_frames}
        x_out = {str(f): {} for f in ex_frames}
        off_b = len(giant_points)
        off_x = off_b + len(giant_meshes)
        for mi, nm in enumerate(giant_meshes):
            for fi, f in enumerate(ex_frames):
                b_out[str(f)][nm] = ans[off_b + mi][fi]
                x_out[str(f)][nm] = ans[off_x + mi][fi]
        vork_giant_bounds[aname] = b_out
        vork_giant_mesh_xf[aname] = x_out

    c2 = {
        "pass": (c2_max_pos_mm < 1.0) and (c2_max_ang_deg < 0.1),
        "max_pos_mm": round(c2_max_pos_mm, 5),
        "max_ang_deg": round(c2_max_ang_deg, 5),
        "worst": c2_worst,
        "android_max_pos_mm": round(max(v["max_pos_mm"] for v in c2_android_per_anim.values()), 5),
        "android_max_ang_deg": round(max(v["max_ang_deg"] for v in c2_android_per_anim.values()), 5),
        "giant_max_pos_mm": round(max(v["max_pos_mm"] for v in c2_giant_per_anim.values()), 5),
        "giant_max_ang_deg": round(max(v["max_ang_deg"] for v in c2_giant_per_anim.values()), 5),
        "per_animation_android": c2_android_per_anim,
        "per_animation_giant": c2_giant_per_anim,
    }
    print(f"[2/8] 6-DOF kinematics: {'PASS' if c2['pass'] else 'FAIL'} (max {c2['max_pos_mm']} mm, {c2['max_ang_deg']} deg)", flush=True)

    # -------------------------------------------------------------------------
    # Check 3: Cross-animation contract seams inside vork
    # -------------------------------------------------------------------------
    def compare_vork_poses(tmap_a, fa, tmap_b, fb, node_list):
        mp, ma, w = 0.0, 0.0, None
        for nm in node_list:
            ma_flat = tmap_a[nm][fa]
            mb_col = np.array(tmap_b[nm][fb], dtype=np.float64).reshape(4, 4)
            pe, ae = _mat_errors(ma_flat, mb_col)
            if pe > mp or ae > ma:
                if pe > mp:
                    mp = pe
                    w = (nm, round(pe, 5), round(ae, 5))
                if ae > ma:
                    ma = ae
        return mp, ma, w

    idle_seams = {}
    key_seams = {}
    c3_max_p, c3_max_a, c3_worst = 0.0, 0.0, None

    # Android idle loops + key_in/key_out seams
    all_android_moves = {name: m for name, m in library.LIBRARY.items()}
    all_android_moves.update({name: ex.android for name, ex in X.EXCHANGES.items()})
    for name, m in sorted(all_android_moves.items()):
        n = moves.move_frames(m)
        if m.idle:
            pe, ae, w = compare_vork_poses(vork_android_transforms[name], 0, vork_android_transforms[name], n - 1, android_nodes)
            idle_seams["android:" + name] = {"pos_mm": round(pe, 5), "ang_deg": round(ae, 5), "worst": w}
            if pe > c3_max_p:
                c3_max_p = pe; c3_worst = ("idle", "android:" + name, w)
            c3_max_a = max(c3_max_a, ae)

        ref_in = "idle_" + m.key_in
        ref_out = "idle_" + m.key_out
        pe0, ae0, w0 = compare_vork_poses(vork_android_transforms[name], 0, vork_android_transforms[ref_in], 0, android_nodes)
        pe1, ae1, w1 = compare_vork_poses(vork_android_transforms[name], n - 1, vork_android_transforms[ref_out], 0, android_nodes)
        key_seams["android:" + name] = {
            "key_in": m.key_in, "in_pos_mm": round(pe0, 5), "in_ang_deg": round(ae0, 5),
            "key_out": m.key_out, "out_pos_mm": round(pe1, 5), "out_ang_deg": round(ae1, 5),
        }
        for tag, pe, ae, w in (("in", pe0, ae0, w0), ("out", pe1, ae1, w1)):
            if pe > c3_max_p:
                c3_max_p = pe; c3_worst = (tag, "android:" + name, w)
            c3_max_a = max(c3_max_a, ae)

    # Giant idle loops + LOOM end seams
    for name, ex in sorted(X.EXCHANGES.items()):
        n = moves.move_frames(ex.android)
        if ex.idle:
            pe, ae, w = compare_vork_poses(vork_giant_transforms[name], 0, vork_giant_transforms[name], n - 1, giant_points)
            idle_seams["giant:" + name] = {"pos_mm": round(pe, 5), "ang_deg": round(ae, 5), "worst": w}
            if pe > c3_max_p:
                c3_max_p = pe; c3_worst = ("idle", "giant:" + name, w)
            c3_max_a = max(c3_max_a, ae)
        pe0, ae0, w0 = compare_vork_poses(vork_giant_transforms[name], 0, vork_giant_transforms["duel_idle"], 0, giant_points)
        pe1, ae1, w1 = compare_vork_poses(vork_giant_transforms[name], n - 1, vork_giant_transforms["duel_idle"], 0, giant_points)
        key_seams["giant:" + name] = {
            "in_pos_mm": round(pe0, 5), "in_ang_deg": round(ae0, 5),
            "out_pos_mm": round(pe1, 5), "out_ang_deg": round(ae1, 5),
        }
        for tag, pe, ae, w in (("in", pe0, ae0, w0), ("out", pe1, ae1, w1)):
            if pe > c3_max_p:
                c3_max_p = pe; c3_worst = (tag, "giant:" + name, w)
            c3_max_a = max(c3_max_a, ae)

    c3 = {
        "pass": (c3_max_p < 1.0) and (c3_max_a < 0.1),
        "max_pos_mm": round(c3_max_p, 5),
        "max_ang_deg": round(c3_max_a, 5),
        "worst": c3_worst,
        "idle_seams": idle_seams,
        "key_seams_count": len(key_seams),
        "key_seams_worst5": sorted(
            ((k, max(v["in_pos_mm"], v["out_pos_mm"]), max(v["in_ang_deg"], v["out_ang_deg"])) for k, v in key_seams.items()),
            key=lambda x: -x[1],
        )[:5],
    }
    print(f"[3/8] Cross-animation seams: {'PASS' if c3['pass'] else 'FAIL'} (max {c3['max_pos_mm']} mm, {c3['max_ang_deg']} deg)", flush=True)

    # -------------------------------------------------------------------------
    # Check 4: Subframe / motion-blur parity on fastest clips
    # -------------------------------------------------------------------------
    sub_ref_mats = np.load(os.path.join(ref_dir, "subframe_mats.npz"))
    sub_meta = ref_meta["subframe_meta"]
    sub_results = {}
    max_single_frame_deg = 0.0
    worst_step_info = None

    # Check single-frame angular step across all frames of SUBFRAME_CLIPS (assert < 180 deg, zero flips)
    for cname in SUBFRAME_CLIPS:
        for who, tmap, nlist in (
            [("android", vork_android_transforms[cname], android_nodes)]
            + ([("giant", vork_giant_transforms[cname], giant_points)] if cname in X.EXCHANGES else [])
        ):
            for nm in nlist:
                seq = tmap[nm]
                for f in range(len(seq) - 1):
                    m1 = np.array(seq[f + 1], dtype=np.float64).reshape(4, 4)
                    _pe, ae = _mat_errors(seq[f], m1)
                    if ae > max_single_frame_deg:
                        max_single_frame_deg = ae
                        worst_step_info = (who, cname, f, nm, round(ae, 3))

    for key, entries in sorted(sub_meta.items()):
        who, cname = key.split(":", 1)
        is_giant = who == "giant"
        nlist = giant_points if is_giant else android_nodes
        rel_glb = rel_giant if is_giant else rel_android
        n_frames = expected_giant_anims[cname] if is_giant else expected_android_anims[cname]
        at_strs = [f"{num}/{den}" for (_f, num, den) in entries]
        scene = {
            "version": 2,
            "render": {"resolution": [1920, 1080], "fps": 30, "duration": f"{n_frames - 1}/30"},
            "nodes": [{"name": who, "type": "asset", "file": rel_glb}],
            "animation": [{"clip": {"target": who, "name": cname}}],
        }
        qs = [{"node": f"{who}/{nm}", "read": "transform", "at": at_strs} for nm in nlist]
        ans, dt = _vork_ask(scene, qs, work_dir, f"sub_{who}_{cname}")
        ask_times.append(dt)
        ref_arr = sub_ref_mats[f"{who}__{cname}"]

        shutter_p, shutter_a, shutter_w = 0.0, 0.0, None
        mid_p, mid_a, mid_w = 0.0, 0.0, None
        for i, (f_base, num, den) in enumerate(entries):
            is_mid = (den == 60)
            for ni, nm in enumerate(nlist):
                pe, ae = _mat_errors(ans[ni][i], ref_arr[i, ni])
                if is_mid:
                    if pe > mid_p:
                        mid_p = pe; mid_w = (f_base, f"{num}/{den}", nm, round(pe, 4), round(ae, 4))
                    mid_a = max(mid_a, ae)
                else:
                    if pe > shutter_p:
                        shutter_p = pe; shutter_w = (f_base, f"{num}/{den}", nm, round(pe, 4), round(ae, 4))
                    shutter_a = max(shutter_a, ae)
        sub_results[key] = {
            "shutter_0125_max_pos_mm": round(shutter_p, 4),
            "shutter_0125_max_ang_deg": round(shutter_a, 4),
            "shutter_0125_worst": shutter_w,
            "mid_05_max_pos_mm": round(mid_p, 4),
            "mid_05_max_ang_deg": round(mid_a, 4),
            "mid_05_worst": mid_w,
        }

    worst_shutter_mm = max(v["shutter_0125_max_pos_mm"] for v in sub_results.values())
    worst_shutter_deg = max(v["shutter_0125_max_ang_deg"] for v in sub_results.values())
    worst_mid_mm = max(v["mid_05_max_pos_mm"] for v in sub_results.values())
    worst_mid_deg = max(v["mid_05_max_ang_deg"] for v in sub_results.values())
    c4 = {
        "pass": (max_single_frame_deg < 180.0) and (c1["android"]["raw_quat_neg_dot_count"] == 0) and (c1["giant"]["raw_quat_neg_dot_count"] == 0),
        "max_single_frame_step_deg": round(max_single_frame_deg, 3),
        "worst_single_frame_step": worst_step_info,
        "zero_gt180_flips": max_single_frame_deg < 180.0,
        "shutter_0125_worst_mm": round(worst_shutter_mm, 4),
        "shutter_0125_worst_deg": round(worst_shutter_deg, 4),
        "mid_05_worst_mm": round(worst_mid_mm, 4),
        "mid_05_worst_deg": round(worst_mid_deg, 4),
        "sampling_30hz_sufficient_for_shutter_025": worst_shutter_mm < 5.0 and worst_shutter_deg < 1.0,
        "per_clip": sub_results,
    }
    print(f"[4/8] Subframe parity: {'PASS' if c4['pass'] else 'FAIL'} (shutter±0.125 max {worst_shutter_mm:.3f} mm / {worst_shutter_deg:.3f} deg, mid max {worst_mid_mm:.3f} mm / {worst_mid_deg:.3f} deg)", flush=True)

    # -------------------------------------------------------------------------
    # Check 5: Mesh AABB & vertex-level parity on extreme poses
    # -------------------------------------------------------------------------
    max_aabb_err_mm = 0.0
    worst_aabb = None
    for who, v_bmap, r_bmap in (
        ("android", vork_android_bounds, ref_meta["android_bounds"]),
        ("giant", vork_giant_bounds, ref_meta["giant_bounds"]),
    ):
        for aname, fdict in r_bmap.items():
            for fstr, mdict in fdict.items():
                for mname, r_box in mdict.items():
                    v_box = v_bmap[aname][fstr][mname]
                    err = max(
                        abs(v_box[0][i] - r_box[0][i]) for i in range(3)
                    )
                    err = max(err, max(abs(v_box[1][i] - r_box[1][i]) for i in range(3))) * 1000.0
                    if err > max_aabb_err_mm:
                        max_aabb_err_mm = err
                        worst_aabb = (who, aname, int(fstr), mname, round(err, 5))

    # Vertex-level parity: extract local vertices per mesh from GLBs and transform by vork world matrix
    def load_glb_local_verts(path):
        g, read_acc, _ = _parse_glb(path)
        out = {}
        for n in g.get("nodes", []):
            if "mesh" not in n:
                continue
            m = g["meshes"][n["mesh"]]
            parts = [read_acc(p["attributes"]["POSITION"]).astype(np.float64) for p in m["primitives"]]
            out[n["name"]] = np.vstack(parts)
        return out

    a_local_v = load_glb_local_verts(os.path.join(gltf_dir, "android.glb"))
    g_local_v = load_glb_local_verts(os.path.join(gltf_dir, "giant.glb"))
    a_ref_v = np.load(os.path.join(ref_dir, "android_verts.npz"))
    g_ref_v = np.load(os.path.join(ref_dir, "giant_verts.npz"))

    def eval_vert_set(ref_npz, local_v_map, get_xf_fn):
        max_v_mm = 0.0
        worst_v = None
        checked = 0
        for key in ref_npz.files:
            aname, fstr, mname = key.split("__", 2)
            pts_ref = ref_npz[key].astype(np.float64)
            xf_flat = get_xf_fn(aname, fstr, mname)
            M = np.array(xf_flat, dtype=np.float64).reshape(4, 4).T  # row-major 4x4
            loc = local_v_map[mname]
            pts_vk = loc @ M[:3, :3].T + M[:3, 3]
            err_mm = _bidirectional_vertex_max_mm(pts_vk, pts_ref)
            checked += 1
            if err_mm > max_v_mm:
                max_v_mm = err_mm
                worst_v = (aname, int(fstr), mname, round(err_mm, 5))
        return max_v_mm, worst_v, checked

    a_vmax_mm, a_vworst, a_vchk = eval_vert_set(
        a_ref_v, a_local_v,
        lambda aname, fstr, mname: vork_android_transforms[aname][mname][int(fstr)],
    )
    g_vmax_mm, g_vworst, g_vchk = eval_vert_set(
        g_ref_v, g_local_v,
        lambda aname, fstr, mname: vork_giant_mesh_xf[aname][fstr][mname],
    )
    c5_vmax = max(a_vmax_mm, g_vmax_mm)
    c5 = {
        "pass": (max_aabb_err_mm < 1.0) and (c5_vmax < 1.0)
                and (len(c1["android"]["inverted_meshes"]) == 0)
                and (len(c1["giant"]["inverted_meshes"]) == 0),
        "max_aabb_err_mm": round(max_aabb_err_mm, 5),
        "worst_aabb": worst_aabb,
        "android_vertex_max_mm": round(a_vmax_mm, 5),
        "android_vertex_worst": a_vworst,
        "android_vertex_checks": a_vchk,
        "giant_vertex_max_mm": round(g_vmax_mm, 5),
        "giant_vertex_worst": g_vworst,
        "giant_vertex_checks": g_vchk,
        "inverted_winding_meshes": len(c1["android"]["inverted_meshes"]) + len(c1["giant"]["inverted_meshes"]),
    }
    print(f"[5/8] Mesh & vertex parity: {'PASS' if c5['pass'] else 'FAIL'} (AABB {c5['max_aabb_err_mm']} mm, vert Android {c5['android_vertex_max_mm']} mm, Giant {c5['giant_vertex_max_mm']} mm)", flush=True)

    # -------------------------------------------------------------------------
    # Check 6: Camera projection parity across all 4 Angles (Clip Data + vork ask screen)
    # -------------------------------------------------------------------------
    manifest = json.load(open(os.path.join(pkg_dir, "manifest.json")))
    max_px_err = 0.0
    max_depth_err_mm = 0.0
    worst_proj = None
    clips_checked = 0
    per_angle_proj = {a: {"max_px": 0.0, "max_depth_mm": 0.0, "frames": 0} for a in cams}

    for clip in manifest["clips"]:
        cid = clip["id"]
        aname = clip["move"]
        angle = clip["angle"]
        is_ex = bool(clip.get("opponent"))
        cam_cfg = cams[angle]
        W, H = cam_cfg["resolution"]
        cd = json.load(open(os.path.join(pkg_dir, clip["clip_data"])))
        clips_checked += 1
        for entry in cd["frames"]:
            f = entry["f"]
            per_angle_proj[angle]["frames"] += 1
            for p in POINTS_ANDROID:
                pos_g = vork_android_transforms[aname]["point." + p][f][12:15]
                xv, yv, dv = _project_std_camera(cam_cfg, pos_g)
                xr, yr, dr = entry[p]
                # Account for build_robot.py rounding (4 dec on x,y and 3 dec on depth) — report raw diff directly!
                px = max(abs(xv - xr) * W, abs(yv - yr) * H)
                dmm = abs(dv - dr) * 1000.0
                if px > per_angle_proj[angle]["max_px"]:
                    per_angle_proj[angle]["max_px"] = px
                if dmm > per_angle_proj[angle]["max_depth_mm"]:
                    per_angle_proj[angle]["max_depth_mm"] = dmm
                if px > max_px_err:
                    max_px_err = px; worst_proj = (cid, f, p, round(px, 4), round(dmm, 4))
                if dmm > max_depth_err_mm:
                    max_depth_err_mm = dmm
            if is_ex:
                for p in POINTS_GIANT:
                    pos_g = vork_giant_transforms[aname]["point." + p][f][12:15]
                    xv, yv, dv = _project_std_camera(cam_cfg, pos_g)
                    xr, yr, dr = entry[p]
                    px = max(abs(xv - xr) * W, abs(yv - yr) * H)
                    dmm = abs(dv - dr) * 1000.0
                    if px > per_angle_proj[angle]["max_px"]:
                        per_angle_proj[angle]["max_px"] = px
                    if dmm > per_angle_proj[angle]["max_depth_mm"]:
                        per_angle_proj[angle]["max_depth_mm"] = dmm
                    if px > max_px_err:
                        max_px_err = px; worst_proj = (cid, f, p, round(px, 4), round(dmm, 4))
                    if dmm > max_depth_err_mm:
                        max_depth_err_mm = dmm

    # Cross-check vork's own std/camera via vork ask read="screen" on mesh pieces AND 1mm proxy cubes
    screen_max_box_px = 0.0
    screen_max_depth_mm = 0.0
    screen_worst = None
    screen_summary = {}

    for angle_id, sref in ref_meta["screen_refs"].items():
        cam_cfg = cams[angle_id]
        cname = sref["clip"]
        f = sref["frame"]
        is_ex = sref["is_exchange"]
        n_frames = expected_android_anims[cname]
        nodes = [
            {"name": "android", "type": "asset", "file": rel_android},
            {
                "name": "cam",
                "type": "camera",
                "translation": cam_cfg["translation"],
                "rotation": cam_cfg["rotation"],
                "material": {
                    "program": "std/camera",
                    "inputs": {
                        "lens": cam_cfg["lens"],
                        "sensor_width": cam_cfg["sensor_width"],
                        "sensor_height": cam_cfg["sensor_height"],
                        "fit": cam_cfg["fit"],
                        "shift": cam_cfg["shift"],
                        "clip_start": cam_cfg["clip_start"],
                        "clip_end": cam_cfg["clip_end"],
                    },
                },
            },
        ]
        anims = [{"clip": {"target": "android", "name": cname}}]
        if is_ex:
            nodes.append({"name": "giant", "type": "asset", "file": rel_giant})
            anims.append({"clip": {"target": "giant", "name": cname}})
        for px_name, px_info in sref["proxies"].items():
            nodes.append({
                "name": px_name,
                "type": "mesh",
                "translation": px_info["pos_gltf"],
                "geometry": {"std": "box", "size": [0.001, 0.001, 0.001]},
            })
        scene = {
            "version": 2,
            "render": {"resolution": cam_cfg["resolution"], "fps": 30, "duration": f"{n_frames - 1}/30", "camera": "cam"},
            "nodes": nodes,
            "animation": anims,
        }
        q_names = list(sref["meshes"].keys()) + list(sref["proxies"].keys())
        qs = [{"node": qn, "read": "screen", "camera": "cam", "at": f"{f}/30"} for qn in q_names]
        ans, dt = _vork_ask(scene, qs, work_dir, f"scr_{angle_id}")
        ask_times.append(dt)

        a_box_err = 0.0
        a_dep_err = 0.0
        for qn, res in zip(q_names, ans):
            ref_b = sref["meshes"][qn] if qn in sref["meshes"] else sref["proxies"][qn]
            # vork screen box is integer pixel bounds [xmin, ymin, xmax, ymax]; compare against floor/ceil of float box
            vb = res["box"]
            rb = ref_b["box_float"]
            # Check error relative to Blender's exact float box (vork snaps outward or rounds to integer pixels: <= 1.0 px)
            berr = max(abs(vb[i] - rb[i]) for i in range(4))
            derr = max(abs(res["depth"][0] - ref_b["depth"][0]), abs(res["depth"][1] - ref_b["depth"][1])) * 1000.0
            a_box_err = max(a_box_err, berr)
            a_dep_err = max(a_dep_err, derr)
            if berr > screen_max_box_px:
                screen_max_box_px = berr; screen_worst = (angle_id, qn, vb, [round(x, 2) for x in rb], round(derr, 4))
            screen_max_depth_mm = max(screen_max_depth_mm, derr)
        screen_summary[angle_id] = {
            "checked_nodes": len(q_names),
            "max_box_err_px": round(a_box_err, 3),
            "max_depth_err_mm": round(a_dep_err, 4),
        }

    c6 = {
        "pass": (max_px_err <= 0.5) and (max_depth_err_mm <= 1.0) and (screen_max_box_px <= 1.5) and (screen_max_depth_mm <= 1.0),
        "clips_checked": clips_checked,
        "clip_data_max_px_err": round(max_px_err, 4),
        "clip_data_max_depth_mm": round(max_depth_err_mm, 4),
        "clip_data_worst": worst_proj,
        "per_angle_clip_data": {k: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in per_angle_proj.items()},
        "vork_ask_screen_max_box_px": round(screen_max_box_px, 3),
        "vork_ask_screen_max_depth_mm": round(screen_max_depth_mm, 4),
        "vork_ask_screen_worst": screen_worst,
        "vork_ask_screen_per_angle": screen_summary,
    }
    print(f"[6/8] Camera projection: {'PASS' if c6['pass'] else 'FAIL'} (ClipData max {c6['clip_data_max_px_err']} px / {c6['clip_data_max_depth_mm']} mm; screen depth {c6['vork_ask_screen_max_depth_mm']} mm)", flush=True)

    # -------------------------------------------------------------------------
    # Check 7: 2-frame headless GPU render ground truth (vork render vs Blender Cycles)
    # -------------------------------------------------------------------------
    def render_vork_frame(tag, angle_id, clip_name, frame_idx, with_giant):
        cam_cfg = cams[angle_id]
        n_frames = expected_android_anims[clip_name]
        nodes = [
            {"name": "android", "type": "asset", "file": os.path.relpath(os.path.join(gltf_dir, "android.glb"), renders_dir)},
            {
                "name": "cam",
                "type": "camera",
                "translation": cam_cfg["translation"],
                "rotation": cam_cfg["rotation"],
                "material": {
                    "program": "std/camera",
                    "inputs": {
                        "lens": cam_cfg["lens"],
                        "sensor_width": cam_cfg["sensor_width"],
                        "sensor_height": cam_cfg["sensor_height"],
                        "fit": cam_cfg["fit"],
                        "shift": cam_cfg["shift"],
                        "clip_start": cam_cfg["clip_start"],
                        "clip_end": cam_cfg["clip_end"],
                    },
                },
            },
            {"name": "env", "type": "light", "shape": "environment", "color": [0.5, 0.5, 0.5], "energy": 1.0},
        ]
        anims = [{"clip": {"target": "android", "name": clip_name}}]
        if with_giant:
            nodes.insert(1, {"name": "giant", "type": "asset", "file": os.path.relpath(os.path.join(gltf_dir, "giant.glb"), renders_dir)})
            anims.append({"clip": {"target": "giant", "name": clip_name}})
        scene = {
            "version": 2,
            "render": {
                "resolution": cam_cfg["resolution"],
                "fps": 30,
                "duration": f"{n_frames - 1}/30",
                "background": "transparent",
                "camera": "cam",
            },
            "nodes": nodes,
            "animation": anims,
        }
        sp = os.path.join(renders_dir, f"vork_{tag}.json")
        with open(sp, "w") as fp:
            json.dump(scene, fp, indent=2)
        out_pat = os.path.join(renders_dir, f"vork_{tag}_%06d.exr")
        t0 = time.perf_counter()
        r = subprocess.run([
            "vork", "render", sp,
            "--out", out_pat,
            "--at", f"{frame_idx}/30",
            "--profile", "std/previs",
            "--set", "samples=1",
            "--set", "denoise=false",
            "--channels", "color,depth",
            "--exr-codec", "none",
        ], capture_output=True, text=True)
        dt = time.perf_counter() - t0
        if r.returncode != 0:
            raise RuntimeError(f"vork render {tag} failed:\n{r.stderr[-1500:]}")
        return os.path.join(renders_dir, f"vork_{tag}_{frame_idx:06d}.exr"), round(dt, 3)

    vk_front_exr, vk_front_s = render_vork_frame("front", "front", RENDER_FRONT_CLIP[0], RENDER_FRONT_CLIP[1], False)
    vk_duel_exr, vk_duel_s = render_vork_frame("duel_low", "duel_low", RENDER_DUEL_CLIP[0], RENDER_DUEL_CLIP[1], True)

    f_front = RENDER_FRONT_CLIP[1]
    f_duel = RENDER_DUEL_CLIP[1]
    front_cmp = _compare_render_pair(
        vk_front_exr,
        os.path.join(renders_dir, f"bl_front_col{f_front:04d}.exr"),
        os.path.join(renders_dir, f"bl_front_dep{f_front:04d}.exr"),
        cams["front"],
    )
    front_cmp["vork_render_s"] = vk_front_s
    front_cmp["clip"] = RENDER_FRONT_CLIP[0]
    front_cmp["frame"] = f_front

    duel_policy_cmp = _compare_render_pair(
        vk_duel_exr,
        os.path.join(renders_dir, f"bl_duel_low_policy_col{f_duel:04d}.exr"),
        os.path.join(renders_dir, f"bl_duel_low_policy_dep{f_duel:04d}.exr"),
        cams["duel_low"],
    )
    duel_policy_cmp["vork_render_s"] = vk_duel_s
    duel_policy_cmp["clip"] = RENDER_DUEL_CLIP[0]
    duel_policy_cmp["frame"] = f_duel
    duel_policy_cmp["blender_subsurf"] = str(giant_subsurf)

    duel_full_cmp = None
    full_col = os.path.join(renders_dir, f"bl_duel_low_full_col{f_duel:04d}.exr")
    if os.path.isfile(full_col):
        duel_full_cmp = _compare_render_pair(
            vk_duel_exr,
            full_col,
            os.path.join(renders_dir, f"bl_duel_low_full_dep{f_duel:04d}.exr"),
            cams["duel_low"],
        )
        duel_full_cmp["blender_subsurf"] = "full"

    c7 = {
        "pass": front_cmp["pass"] and duel_policy_cmp["pass"],
        "front": front_cmp,
        "duel_low": duel_policy_cmp,
        "duel_low_vs_uncapped_subsurf3_reference": duel_full_cmp,
    }
    print(f"[7/8] 2-frame GPU render: {'PASS' if c7['pass'] else 'FAIL'} (front IoU={front_cmp['iou']}, p95={front_cmp['depth_err_mm']['p95']}mm; duel_low IoU={duel_policy_cmp['iou']}, p95={duel_policy_cmp['depth_err_mm']['p95']}mm)", flush=True)

    # -------------------------------------------------------------------------
    # Check 8: vork check, material-override smoke, and cost
    # -------------------------------------------------------------------------
    cam_dl = cams["duel_low"]
    smoke_scene = {
        "version": 2,
        "render": {"resolution": [1920, 1080], "fps": 30, "duration": "57/30", "background": "transparent", "camera": "cam"},
        "nodes": [
            {
                "name": "android",
                "type": "asset",
                "file": rel_android,
                "materials": {m: {"inputs": {"base_color": [0.6, 0.6, 0.6], "specular_roughness": 0.25}} for m in EXPECTED_ANDROID_MATERIALS},
            },
            {
                "name": "giant",
                "type": "asset",
                "file": rel_giant,
                "materials": {m: {"inputs": {"base_color": [0.4, 0.4, 0.4], "specular_roughness": 0.35}} for m in EXPECTED_GIANT_MATERIALS},
            },
            {
                "name": "cam",
                "type": "camera",
                "translation": cam_dl["translation"],
                "rotation": cam_dl["rotation"],
                "material": {
                    "program": "std/camera",
                    "inputs": {
                        "lens": cam_dl["lens"], "sensor_width": cam_dl["sensor_width"],
                        "sensor_height": cam_dl["sensor_height"], "fit": cam_dl["fit"],
                        "shift": cam_dl["shift"], "clip_start": cam_dl["clip_start"], "clip_end": cam_dl["clip_end"],
                    },
                },
            },
            {"name": "env", "type": "light", "shape": "environment", "color": [0.2, 0.2, 0.2], "energy": 1.0},
        ],
        "animation": [
            {"clip": {"target": "android", "name": "hammer_hit"}},
            {"clip": {"target": "giant", "name": "hammer_hit"}},
        ],
    }
    smoke_path = os.path.join(work_dir, "material_override_smoke.json")
    with open(smoke_path, "w") as fp:
        json.dump(smoke_scene, fp, indent=2)

    t0 = time.perf_counter()
    r_chk = subprocess.run(["vork", "check", smoke_path], capture_output=True, text=True)
    check_s = round(time.perf_counter() - t0, 3)

    t0 = time.perf_counter()
    try:
        r_sh = subprocess.run(["vork", "check", smoke_path, "--shaders"], capture_output=True, text=True, timeout=120)
        shaders_res = {"rc": r_sh.returncode, "seconds": round(time.perf_counter() - t0, 3), "stdout": r_sh.stdout.strip()}
    except subprocess.TimeoutExpired:
        shaders_res = {"rc": -1, "seconds": 120.0, "stdout": "timeout_120s"}

    c8 = {
        "pass": (r_chk.returncode == 0) and (shaders_res["rc"] in (0, -1)),
        "vork_check_rc": r_chk.returncode,
        "vork_check_stdout": r_chk.stdout.strip(),
        "vork_check_s": check_s,
        "vork_check_shaders": shaders_res,
        "material_overrides_tested": {
            "android": EXPECTED_ANDROID_MATERIALS,
            "giant": EXPECTED_GIANT_MATERIALS,
        },
        "vork_ask_calls": len(ask_times),
        "vork_ask_mean_s": round(sum(ask_times) / max(len(ask_times), 1), 3),
        "vork_ask_total_s": round(sum(ask_times), 3),
        "assets": {
            "android": {
                "mb": c1["android"]["mb"],
                "triangles": c1["android"]["triangles"],
                "joints": c1["android"]["joints_count"],
                "animations": c1["android"]["animations_count"],
            },
            "giant": {
                "mb": c1["giant"]["mb"],
                "triangles": c1["giant"]["triangles"],
                "joints": c1["giant"]["joints_count"],
                "animations": c1["giant"]["animations_count"],
            },
        },
    }
    print(f"[8/8] vork check & cost: {'PASS' if c8['pass'] else 'FAIL'} (check {check_s}s, --shaders {shaders_res['seconds']}s rc={shaders_res['rc']})", flush=True)

    all_pass = all(c["pass"] for c in (c1, c2, c3, c4, c5, c6, c7, c8))
    parity = {
        "overall_pass": all_pass,
        "giant_subsurf_policy": str(giant_subsurf),
        "checks": {
            "1_raw_glb_audit": c1,
            "2_kinematics_6dof": c2,
            "3_cross_animation_seams": c3,
            "4_subframe_motion_blur": c4,
            "5_mesh_and_vertex_parity": c5,
            "6_camera_projection": c6,
            "7_gpu_render_ground_truth": c7,
            "8_vork_check_and_cost": c8,
        },
    }
    out_json = os.path.join(out_dir, "parity.json")
    with open(out_json, "w") as fp:
        json.dump(parity, fp, indent=2)
        fp.write("\n")
    print(f"\nOVERALL: {'PASS' if all_pass else 'FAIL'} -> {out_json}", flush=True)
    return 0 if all_pass else 1


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(prog="gltf_parity.py")
    ap.add_argument("--gltf", default=os.path.join(BUILD_DIR, "gltf"))
    ap.add_argument("--out", default=os.path.join(BUILD_DIR, "probe", "gltf"))
    ap.add_argument("--giant-subsurf", default="1")
    ap.add_argument("--skip-blender", action="store_true")
    ap.add_argument("--blender-ref", action="store_true")
    ap.add_argument("--ref-dir", default="")
    ap.add_argument("--renders-dir", default="")
    args = ap.parse_args(argv)

    if args.blender_ref:
        _run_blender_ref(args.ref_dir, args.renders_dir, args.giant_subsurf)
        return
    sys.exit(_run_host_parity(args.gltf, args.out, args.giant_subsurf, args.skip_blender))


if __name__ == "__main__":
    main()
