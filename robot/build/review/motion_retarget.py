"""Retarget audit (motion audit, docs/port/robot-motion-audit.md): per Mixamo FBX the rest proportions of the mapped
skeleton against the Android's, and per Mocap Clip what retarget.py does to the capture: the hips travel scale, the
net travel it takes out, how far the foot-lock moves the captured ankle and how far the Android's wrist lands from
the scaled capture's wrist (both relative to the hips, so travel does not count).

    $B -b robot/build/robot.blend -P robot/build/review/motion_retarget.py -- robot/build/probe/motion_audit/retarget.json
"""
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import build_robot as br  # noqa: E402
import mocap  # noqa: E402
import retarget as RT  # noqa: E402

FIGHT_DIR = os.path.join(RT.PACKS, mocap.FIGHT)
EXTRA = [os.path.join(FIGHT_DIR, f) for f in ("Fighting Idle.fbx", "Fight Idle.fbx", "Fight Idle-3.fbx")]


def proportions(head, tail_z=None):
    """Lengths in metres from world rest heads {our bone: Vector}."""
    d = lambda a, b: round((head[a] - head[b]).length, 4)  # noqa: E731
    out = {"hips_z": round(head["hips"].z, 4), "thigh": d("thigh.L", "shin.L"), "shin": d("shin.L", "foot.L"),
           "leg_hip_to_ankle": d("thigh.L", "foot.L"), "upperarm": d("upperarm.L", "forearm.L"),
           "forearm": d("forearm.L", "hand.L"), "arm_shoulder_to_wrist": None,
           "shoulder_span": d("upperarm.L", "upperarm.R"), "hip_span": d("thigh.L", "thigh.R"),
           "hips_to_neck": d("hips", "neck"), "neck_to_head": d("neck", "head")}
    out["arm_shoulder_to_wrist"] = round(out["upperarm"] + out["forearm"], 4)
    out["thigh_over_shin"] = round(out["thigh"] / out["shin"], 3)
    out["arm_over_leg"] = round(out["arm_shoulder_to_wrist"] / out["leg_hip_to_ankle"], 3)
    out["torso_over_leg"] = round(out["hips_to_neck"] / out["leg_hip_to_ankle"], 3)
    out["shoulder_span_over_leg"] = round(out["shoulder_span"] / out["leg_hip_to_ankle"], 3)
    return out


def android(arm):
    bones = arm.data.bones
    head = {b: arm.matrix_world @ bones[b].head_local for b in RT.MAP}
    head["foot.L"] = arm.matrix_world @ bones["shin.L"].tail_local
    head["hand.L"] = arm.matrix_world @ bones["forearm.L"].tail_local
    return proportions(head)


def clip_audit(rt, src, clip):
    warp = mocap.warp(clip)
    frames = [rt.fk(src.pose(s)) for s in warp]
    src_poses = [src.pose(s) for s in warp]
    hips_xy = [(P["hips"].translation.x, P["hips"].translation.y) for P, _ in frames]
    travel = mocap.travel_offsets(hips_xy)
    ankles = {s: [tuple(rt.tail(P, "shin" + s)[i] + (t[i] if i < 2 else 0.0) for i in range(3))
                  for (P, _), t in zip(frames, travel)] for s, _ in RT.SIDES}
    lock = {}
    for s, _ in RT.SIDES:
        locked, w = mocap.lock_feet(ankles[s])
        moved = [math.dist(a, b) for a, b in zip(ankles[s], locked)]
        lock[s] = {"planted_frac": round(sum(1 for x in w if x >= 1.0) / len(w), 3),
                   "max_ankle_move_m": round(max(moved), 4),
                   "mean_ankle_move_planted_m": round(sum(m for m, x in zip(moved, w) if x >= 1.0) /
                                                      max(1, sum(1 for x in w if x >= 1.0)), 4)}
    # what keeps a low foot from locking: the time map's speed-up and the travel removal push its ankle past
    # mocap.PLANT_SPEED_M; planted share of the low frames as built, without the travel removal, and at the
    # capture's own rate without either
    raw = [rt.fk(src.pose(float(s))) for s in range(int(warp[0]), int(warp[-1]) + 1)]
    for s, _ in RT.SIDES:
        variants = {"as_built": ankles[s],
                    "no_travel_removal": [tuple(rt.tail(P, "shin" + s)) for P, _ in frames],
                    "capture_rate_no_travel": [tuple(rt.tail(P, "shin" + s)) for P, _ in raw]}
        share = {}
        for k, a in variants.items():
            low = [x[2] <= mocap.moves.ANKLE_Z + mocap.PLANT_HEIGHT_M for x in a]
            planted = mocap.plants(a)
            share[k] = round(sum(planted) / max(1, sum(low)), 3)
        lock[s]["planted_share_of_low_frames"] = share
    steps = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(travel, travel[1:])]
    wrist_dev, ankle_dev = [], []
    for (P, _), sp in zip(frames, src_poses):
        hips_a, hips_s = P["hips"].translation, sp["hips"][0]
        for s, _ in RT.SIDES:
            a = rt.tail(P, "forearm" + s) - hips_a
            b = (sp["hand" + s][0] - hips_s) * rt.scale
            wrist_dev.append((a - b).length)
            a = rt.tail(P, "shin" + s) - hips_a
            b = (sp["foot" + s][0] - hips_s) * rt.scale
            ankle_dev.append((a - b).length)
    rate = [b - a for a, b in zip(warp, warp[1:])]
    return {"fbx": clip.fbx, "travel_scale": round(rt.scale, 4),
            "net_travel_removed_m": round(math.dist(hips_xy[0], hips_xy[-1]), 3),
            "max_travel_offset_m": round(max(math.hypot(*t) for t in travel), 3),
            "travel_step_max_cm": round(100 * max(steps), 2),
            "travel_step_mean_cm": round(100 * sum(steps) / len(steps), 2),
            "foot_lock": lock,
            "wrist_vs_scaled_capture_m": {"max": round(max(wrist_dev), 3),
                                          "mean": round(sum(wrist_dev) / len(wrist_dev), 3)},
            "ankle_vs_scaled_capture_m": {"max": round(max(ankle_dev), 3),
                                          "mean": round(sum(ankle_dev) / len(ankle_dev), 3)},
            "src_frames_per_clip_frame": {"min": round(min(rate), 3), "max": round(max(rate), 3),
                                          "mean": round(sum(rate) / len(rate), 3)}}


def main():
    out_path = sys.argv[sys.argv.index("--") + 1]
    arm = bpy.data.objects.get("Android") or br._arm()
    report = {"android": android(arm), "sources": {}, "clips": {}}
    by_fbx = {}
    for clip in mocap.CLIPS.values():
        by_fbx.setdefault(os.path.join(RT.PACKS, clip.fbx), []).append(clip)
    for path in list(by_fbx) + EXTRA:
        src = RT.Source(path)
        act = src.action
        rt = RT.Retarget(arm, src)
        head = dict(src.rest_head)
        report["sources"][os.path.basename(path)] = dict(
            proportions(head), scene_fps=bpy.context.scene.render.fps,
            frames=[int(x) for x in act.frame_range], travel_scale=round(rt.scale, 4))
        for clip in by_fbx.get(path, ()):
            report["clips"][clip.name] = clip_audit(rt, src, clip)
            print("clip", clip.name, flush=True)
        src.remove()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as fh:
        json.dump(report, fh, indent=1)
    print("DONE", out_path)


main()
