"""Motion dump: the Android's joints in world space, per frame of every Move and Exchange in robot.blend, for
`motion_audit.py` (the motion audit, docs/port/robot-motion-audit.md). Joints are bone heads and tails of the posed
rig; heel and toe are the foot parts' rear and front sole vertices carried by the foot bone; in an Exchange the
giant's Clip Data points come along. One JSON file, metres, Z up.

    $B -b robot/build/robot.blend -P robot/build/review/motion_dump.py -- robot/build/probe/motion_audit/dump.json [move ...]
"""
import json
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import build_robot as br  # noqa: E402
import exchanges as X  # noqa: E402
import library  # noqa: E402
import moves  # noqa: E402

HEADS = {"hips": "hips", "chest": "chest", "neck": "neck", "head": "head"}
TAILS = {"head_top": "head"}
for s, side in (("_l", ".L"), ("_r", ".R")):
    HEADS.update({"shoulder" + s: "upperarm" + side, "elbow" + s: "forearm" + side, "hip" + s: "thigh" + side,
                  "knee" + s: "shin" + side, "hand_ik" + s: "hand_ik" + side, "foot_ik" + s: "foot_ik" + side})
    TAILS.update({"wrist" + s: "forearm" + side, "ankle" + s: "shin" + side, "hand_tip" + s: "hand" + side})
AXES = ("hips", "chest", "head", "foot.L", "foot.R")


def sole_points(arm):
    """Heel and toe of each foot in the foot bone's rest frame: the rearmost and frontmost of the lowest vertices."""
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    out = {}
    for s, side in (("_l", ".L"), ("_r", ".R")):
        verts = [o.matrix_world @ v.co for o in bpy.data.objects if o.get("robot_part") == "foot" + side
                 for v in o.data.vertices]
        low = min(v.z for v in verts)
        sole = [v for v in verts if v.z <= low + 0.02]
        rest = (arm.matrix_world @ arm.data.bones["foot" + side].matrix_local).inverted()
        out["heel" + s] = rest @ max(sole, key=lambda v: v.y)      # the Android faces -Y
        out["toe" + s] = rest @ min(sole, key=lambda v: v.y)
    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    return out


def r(v):
    return [round(c, 4) for c in v]


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out_path = args[0]
    names = args[1:] or list(library.LIBRARY) + list(X.EXCHANGES)
    dump = dump_moves(names)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as fh:
        json.dump(dump, fh, separators=(",", ":"))
    print("DONE", out_path)


def dump_moves(names):
    scene = bpy.context.scene
    arm = bpy.data.objects.get("Android") or br._arm()
    soles = sole_points(arm)
    dump = {"fps": scene.render.fps, "bone_length": {b.name: round(b.length, 4) for b in arm.data.bones}, "moves": {}}
    for name in names:
        br._use_move(scene, name)
        rig = bpy.data.objects.get(br.GIANT_RIG) if name in X.EXCHANGES else None
        seq = []
        for f in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(f)
            mw, pb = arm.matrix_world, arm.pose.bones
            e = {k: r(mw @ pb[b].head) for k, b in HEADS.items()}
            e.update({k: r(mw @ pb[b].tail) for k, b in TAILS.items()})
            for k, co in soles.items():
                e[k] = r(mw @ pb["foot" + k[-2:].replace("_l", ".L").replace("_r", ".R")].matrix @ co)
            for b in AXES:
                m = (mw @ pb[b].matrix).to_3x3()
                e["ax_" + b] = [r(m.col[1]), r(m.col[2])]       # bone y (along) and z
            if rig:
                e.update({p: r(co) for p, co in br.giant_points(rig).items()})
            seq.append(e)
        dump["moves"][name] = {"source": "exchange" if name in X.EXCHANGES else
                               ("mocap" if library.is_mocap(library.LIBRARY[name]) else "keys"), "frames": seq}
        print("dumped", name, len(seq), flush=True)
    return dump


if __name__ == "__main__":
    main()
