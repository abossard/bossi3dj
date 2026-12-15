"""Acceptance numbers of the Mocap Clips (#33), before and after the rebuild. Pure, stdlib.

Measures the dump of the re-baked Clips (mocap_rebake.py) with the motion audit's own rules (motion_audit.py through
bvh_audit.py) and sets them beside the old audit (robot/build/probe/motion_audit/audit.json):
- skate: contact frames whose stiller sole point slides more than 5 mm (bar: under 2 %)
- hips frames over 3 g, and those of them not at a frame where the capture itself is over 3 g (bar: none)
- elbow plane jumps over 20 deg per frame (bar: none)
- seams: an Idle Clip's loop, a Move Clip's first and last frame against the base Idle Clip's, in world position
  and in pose (joints relative to the hips), against the Clip's median frame step (bar: below)
- Hits: the frame of the fist's furthest reach from the shoulder minus the Hit frame (bar: 0); an elbow strike
  (mocap.SourceHit part "elbow"): the frame its elbow stops

    python3 robot/build/review/mocap_audit.py robot/build/probe/motion2
        (reads dump.json there and the captures' BVH in bvh/, writes audit.json and table.md)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import bvh_audit as BA  # noqa: E402
import library  # noqa: E402
import mocap  # noqa: E402
import moves  # noqa: E402

A = BA.A
OLD = os.path.join(HERE, "..", "probe", "motion_audit", "audit.json")
G3 = 3 * 9.81
POINTS = ("hips", "head", "neck", "chest", "wrist_l", "wrist_r", "elbow_l", "elbow_r", "knee_l", "knee_r",
          "ankle_l", "ankle_r", "shoulder_l", "shoulder_r")


def _bvh_name(fbx):
    return os.path.basename(fbx)[:-4].lower().replace(" ", "_").replace("-", "_") + ".bvh"


def _source_3g(bvh_dir, fbx, cache={}):
    """Source frames (1-based, as Blender counts) where the capture's hips, scaled to the Android, exceed 3 g."""
    if fbx not in cache:
        seq, _ = BA.load(os.path.join(bvh_dir, _bvh_name(fbx)))
        a = A["deriv"](A["series"](seq, "hips"), 2)
        cache[fbx] = {f + 2 for f, v in enumerate(a) if 1.074 * A["norm"](v) > G3}
    return cache[fbx]


def _pose_dist(a, b):
    return sum(A["norm"](A["sub"](A["sub"](a[p], a["hips"]), A["sub"](b[p], b["hips"]))) for p in POINTS) / len(POINTS)


def _world_dist(a, b):
    return sum(A["norm"](A["sub"](a[p], b[p])) for p in POINTS) / len(POINTS)


def _median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2]


def seams(seq, idle):
    """(world mm, pose mm) of each seam and the median world and pose step, mm."""
    steps_w = [_world_dist(a, b) for a, b in zip(seq, seq[1:])]
    steps_p = [_pose_dist(a, b) for a, b in zip(seq, seq[1:])]
    pairs = {"loop": (seq[-1], seq[0])} if idle is None else {"in": (idle[0], seq[0]), "out": (seq[-1], idle[0])}
    out = {k: [round(1000 * _world_dist(a, b), 2), round(1000 * _pose_dist(a, b), 2)] for k, (a, b) in pairs.items()}
    out["median_step"] = [round(1000 * _median(steps_w), 2), round(1000 * _median(steps_p), 2)]
    out["pass"] = all(v[0] < out["median_step"][0] and v[1] < out["median_step"][1]
                      for k, v in out.items() if k != "median_step")
    return out


def elbow_pops(seq):
    """Elbow plane jumps over 20 deg per frame (motion_audit.limbs' rule) that turn more than 10 deg beyond the
    shoulder-to-wrist line's own turn that frame: the pole, not the arm swing."""
    out, prev, axis = 0, {}, {}
    for e in seq:
        for s in ("_l", "_r"):
            sh, el, wr = e["shoulder" + s], e["elbow" + s], e["wrist" + s]
            flex = A["angle"](A["sub"](el, sh), A["sub"](wr, el))
            n, a = A["cross"](A["sub"](el, sh), A["sub"](wr, el)), A["sub"](wr, sh)
            if flex > 20.0 and s in prev:
                d = A["angle"](n, prev[s])
                out += d > 20.0 and d - A["angle"](a, axis[s]) > 10.0
            prev[s] = n if flex > 20.0 else prev.get(s, n)
            axis[s] = a
    return out


def measure(name, seq, idle, bvh_dir):
    clip = mocap.CLIPS[name]
    hits = moves.hit_frames(library.LIBRARY[name])
    fs = A["foot_slide"](seq)
    contact = fs["foot_l"]["contact_frames"] + fs["foot_r"]["contact_frames"]
    kin = A["kinematics"](seq, [h["f"] for h in hits])
    over = kin["hips"]["frames_over_3g"]
    tl = mocap.timeline(clip)
    unreal = []
    for f in over:
        k, i = tl[f]
        if 0 <= k < len(clip.segments):
            seg = clip.segments[k]
            src = mocap.source_frame(seg, i)
            if any(s in _source_3g(bvh_dir, seg.fbx) for s in (src - 1, src, src + 1)):
                continue
        unreal.append(f)
    ej = BA.elbow_jumps(seq)
    ej["beyond_arm_turn"] = elbow_pops(seq)
    timing = A["hit_timing"](seq, hits)
    for h, src in zip(timing, clip.hits):
        if src.part == "elbow":                     # an elbow strike lands where the elbow stops after its drive
            x = A["series"](seq, "elbow" + src.limb[-2:])
            sp = {k: A["norm"](A["sub"](x[k], x[k - 1])) for k in range(max(1, h["f"] - 6), min(len(x), h["f"] + 7))}
            h.update(kind="elbow stop", offset_frames=min(sp, key=sp.get) - h["f"])
    return {"frames": len(seq), "contact_frames": contact, "skate_frames": fs["skate_frames"],
            "skate_pct": round(100 * fs["skate_frames"] / max(contact, 1), 1), "slide_cm": fs["slide_cm"],
            "worst_cm_per_frame": fs["worst_cm_per_frame"], "hips_3g": over, "hips_3g_not_in_capture": unreal,
            "hips_a_max": kin["hips"]["a_max"], "elbow_jumps_over_20": ej["frames_over_20deg"],
            "elbow_jumps_beyond_arm_turn": ej["beyond_arm_turn"],
            "elbow_worst_deg": ej["worst_deg"], "seams": seams(seq, None if clip.idle else idle),
            "hits": [{"f": h["f"], "limb": h["limb"], "offset": h["offset_frames"], "kind": h["kind"]} for h in timing]}


def before(name, old):
    m = old["moves"].get(name)
    if not m:
        return None
    contact = m["feet"]["foot_l"]["contact_frames"] + m["feet"]["foot_r"]["contact_frames"]
    seam = m.get("loop_seam", {}).get("hips")
    return {"skate_frames": m["feet"]["skate_frames"], "contact_frames": contact,
            "skate_pct": round(100 * m["feet"]["skate_frames"] / max(contact, 1), 1),
            "hips_3g": len(m["kinematics"]["hips"]["frames_over_3g"]), "elbow_worst_deg": m["limbs"]["elbow_flip_deg"][0],
            "hit_offsets": [h["offset_frames"] for h in m["hits"]],
            "loop_seam_hips_mm": seam and [seam["seam_mm"], seam["median_step_mm"]]}


def table(rows):
    head = ("| Clip | Skate frames / contact (%) | Hips > 3 g (not in capture) | Elbow > 20°/frame (worst) | "
            "Seams world / pose mm (median step) | Hit offsets |\n|---|---|---|---|---|---|")
    lines = [head]
    for name, (b, a) in rows.items():
        s = a["seams"]
        seam = "; ".join("%s %.1f / %.1f" % (k, v[0], v[1]) for k, v in s.items() if k not in ("median_step", "pass"))
        lines.append("| %s | before %s / %s (%s %%) | before %s | before worst %s° | %s | before %s |" % (
            name, b["skate_frames"], b["contact_frames"], b["skate_pct"], b["hips_3g"], b["elbow_worst_deg"],
            "before" + (" loop hips %s / median %s" % tuple(b["loop_seam_hips_mm"]) if b["loop_seam_hips_mm"] else
                        ": Key Pose ends at rest"), b["hit_offsets"] or "-") if b else "| %s | - | - | - | - | - |" % name)
        lines.append("| | after %d / %d (%.1f %%) | after %d (%d) | after %d (%.1f°) | %s (%.1f / %.1f) %s | after %s |" % (
            a["skate_frames"], a["contact_frames"], a["skate_pct"], len(a["hips_3g"]), len(a["hips_3g_not_in_capture"]),
            a["elbow_jumps_over_20"], a["elbow_worst_deg"][0], seam, s["median_step"][0], s["median_step"][1],
            "ok" if s["pass"] else "FAIL", [h["offset"] for h in a["hits"]] or "-"))
    return "\n".join(lines) + "\n"


def main():
    d = sys.argv[1]
    with open(os.path.join(d, "dump.json")) as fh:
        dump = json.load(fh)["moves"]
    with open(OLD) as fh:
        old = json.load(fh)
    idle = {k: dump[v]["frames"] for k, v in mocap.IDLE.items() if v in dump}
    out, rows = {}, {}
    for name, mv in dump.items():
        clip = mocap.CLIPS[name]
        a = measure(name, mv["frames"], idle.get(clip.key_in), os.path.join(d, "bvh"))
        out[name] = {"after": a, "before": before(name, old)}
        rows[name] = (out[name]["before"], a)
    with open(os.path.join(d, "audit.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    with open(os.path.join(d, "table.md"), "w") as fh:
        fh.write(table(rows))
    for name, r in out.items():
        a = r["after"]
        ok = (a["skate_pct"] < 2 and not a["hips_3g_not_in_capture"] and not a["elbow_jumps_over_20"] and
              a["seams"]["pass"] and all(h["offset"] == 0 for h in a["hits"]))
        print("%-24s skate %5.1f%% (%d/%d) 3g %s unreal %s elbow %d/%d (%.0f) seams %s hits %s %s" % (
            name, a["skate_pct"], a["skate_frames"], a["contact_frames"], a["hips_3g"], a["hips_3g_not_in_capture"],
            a["elbow_jumps_over_20"], a["elbow_jumps_beyond_arm_turn"], a["elbow_worst_deg"][0],
            {k: v for k, v in a["seams"].items() if k != "pass"}, [h["offset"] for h in a["hits"]],
            "PASS" if ok else "fail"))


if __name__ == "__main__":
    main()
