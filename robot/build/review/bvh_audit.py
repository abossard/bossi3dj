"""BVH audit for the GenMM test (docs/port/robot-motion-genmm-test.md). Pure, stdlib, no bpy.

Reads Mixamo BVH files (the sources from fbx_to_bvh.py and GenMM's outputs), runs forward kinematics in world space
(Z up, metres) and applies the motion audit's own measures (motion_audit.py: foot_slide, kinematics, loop_seam) plus
elbow-plane jumps per frame, a pose-only loop seam and variation diversity.

Sole points on the Mixamo skeleton: toe = LeftToe_End / RightToe_End; heel = a point fixed to the foot joint, at the
rest pose 3 cm behind the ankle on the rest floor (the toes' rest height). Both are raised by 1.8 cm, so a flat
foot sits at the Android's 1.8 cm and the audit's 3 cm contact threshold means the same thing. The floor is each
source's lowest sole point (Fight Idle's capture floats 1.7 cm); a source's outputs use the source's floor.

    python3 robot/build/review/bvh_audit.py robot/build/probe/genmm_test
        (reads bvh/*.bvh, and per set (cm, m) <set>/runs/*/syn*.bvh and <set>/times.tsv, writes results.json)
"""
import ast
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_audit():
    """motion_audit.py's measures without running its main() (it has no __main__ guard) or its Move imports."""
    path = os.path.join(HERE, "motion_audit.py")
    tree = ast.parse(open(path).read(), path)
    keep = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.Assign))
            or (isinstance(n, ast.Import) and all(a.name in ("json", "math", "os", "sys") for a in n.names))]
    ns = {"__name__": "motion_audit_measures", "__file__": path}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), ns)
    return ns


A = _load_audit()
FPS = A["FPS"]
SOLE_LIFT = 0.018           # a flat sole point sits here, as on the Android
HEEL_BACK = 0.03            # heel behind the ankle at rest
ELBOW_JUMP_DEG = 20.0
VERBATIM_CM = 1.0           # an output frame within this mean joint distance of a source frame is a copy
JOINTS = ['Hips', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'LeftToe_End', 'RightUpLeg', 'RightLeg',
          'RightFoot', 'RightToeBase', 'RightToe_End', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftShoulder',
          'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand']


# ---------- BVH ----------

def parse_bvh(path):
    toks = open(path).read().split()
    names, parents, offsets, chans, stack, i, end = [], [], [], [], [], 0, 0
    while toks[i] != "MOTION":
        t = toks[i]
        if t in ("ROOT", "JOINT"):
            names.append(toks[i + 1].split(":")[-1])
            parents.append(stack[-1] if stack else -1)
            i += 2
        elif t == "End":
            end += 1
            i += 2
        elif t == "{":
            stack.append(len(names) - 1) if not end else None
            i += 1
        elif t == "}":
            if end:
                end -= 1
            else:
                stack.pop()
            i += 1
        elif t == "OFFSET":
            if not end:
                offsets.append([float(x) for x in toks[i + 1:i + 4]])
            i += 4
        elif t == "CHANNELS":
            n = int(toks[i + 1])
            chans.append(toks[i + 2:i + 2 + n])
            i += 2 + n
        else:
            i += 1
    nf = int(toks[i + 2])
    vals = [float(x) for x in toks[i + 6:]]
    width = sum(len(c) for c in chans)
    frames = [vals[f * width:(f + 1) * width] for f in range(nf)]
    return {"names": names, "parents": parents, "offsets": offsets, "chans": chans, "frames": frames,
            "frame_time": float(toks[i + 5])}


def _mm(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(3)) for c in range(3)] for r in range(3)]


def _mv(m, v):
    return [sum(m[r][k] * v[k] for k in range(3)) for r in range(3)]


def _rot(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return {"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
            "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]


def fk(bvh):
    """Per frame {joint: (position, global rotation)} in the file's own axes and units."""
    out = []
    for vals in bvh["frames"]:
        k, pose = 0, []
        for j, ch in enumerate(bvh["chans"]):
            v = vals[k:k + len(ch)]
            k += len(ch)
            loc, rot = None, [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
            for c, x in zip(ch, v):
                if c.endswith("position"):
                    loc = loc or [0.0, 0.0, 0.0]
                    loc["XYZ".index(c[0])] = x
                else:
                    rot = _mm(rot, _rot(c[0], x))
            p = bvh["parents"][j]
            if p < 0:
                pose.append((loc or bvh["offsets"][j], rot))
            else:
                pp, pr = pose[p]
                pose.append(([a + b for a, b in zip(pp, _mv(pr, bvh["offsets"][j]))], _mm(pr, rot)))
        out.append({n: pose[j] for j, n in enumerate(bvh["names"])})
    return out


def rest(bvh):
    pos = []
    for j, p in enumerate(bvh["parents"]):
        pos.append(list(bvh["offsets"][j]) if p < 0 else [a + b for a, b in zip(pos[p], bvh["offsets"][j])])
    return {n: pos[j] for j, n in enumerate(bvh["names"])}


def load(path):
    """A BVH as a motion_audit-style sequence of named world points (Z up, metres) plus all 24 joints."""
    bvh = parse_bvh(path)
    rp = rest(bvh)
    shin = bvh["offsets"][bvh["names"].index("LeftFoot")]
    unit = 0.01 if math.sqrt(sum(x * x for x in shin)) > 5 else 1.0    # Mixamo centimetres or metres
    heel = {}
    for s in ("Left", "Right"):
        foot, toe, tip = rp[s + "Foot"], rp[s + "ToeBase"], rp[s + "Toe_End"]
        fwd = [toe[0] - foot[0], 0.0, toe[2] - foot[2]]
        n = math.hypot(fwd[0], fwd[2])
        back = HEEL_BACK / unit
        heel[s] = [-fwd[0] / n * back, tip[1] - foot[1], -fwd[2] / n * back]  # foot-local = rest-global offset
    zup = lambda p: [unit * p[0], -unit * p[2], unit * p[1]]             # noqa: E731  Y up -> Z up
    seq = []
    for fr in fk(bvh):
        e = {"joints": {n: zup(fr[n][0]) for n in JOINTS}}
        J = e["joints"]
        e.update(hips=J["Hips"], head=J["Head"], neck=J["Neck"])
        for s, t in (("Left", "_l"), ("Right", "_r")):
            e["shoulder" + t], e["elbow" + t], e["wrist" + t] = J[s + "Arm"], J[s + "ForeArm"], J[s + "Hand"]
            e["hip" + t], e["knee" + t], e["ankle" + t] = J[s + "UpLeg"], J[s + "Leg"], J[s + "Foot"]
            fp, fr_ = fr[s + "Foot"]
            h = zup([a + b for a, b in zip(fp, _mv(fr_, heel[s]))])
            toe = J[s + "Toe_End"]
            e["heel" + t] = [h[0], h[1], h[2] + SOLE_LIFT]
            e["toe" + t] = [toe[0], toe[1], toe[2] + SOLE_LIFT]
        seq.append(e)
    return seq, {"frame_time_in_file": bvh["frame_time"], "joints_in_file": len(bvh["names"]), "unit": unit}


# ---------- measures ----------

def shift(seq, dz):
    """The sequence with every point lowered by dz (new lists: named points alias the joint lists)."""
    out = []
    for e in seq:
        d = {k: [v[0], v[1], v[2] - dz] for k, v in e.items() if k != "joints"}
        d["joints"] = {k: [v[0], v[1], v[2] - dz] for k, v in e["joints"].items()}
        out.append(d)
    return out


def floor_of(seq):
    return min(e[p][2] for e in seq for p in ("heel_l", "heel_r", "toe_l", "toe_r")) - SOLE_LIFT


def elbow_jumps(seq):
    """Frames where an elbow's plane turns more than 20 deg from the frame before (motion_audit.limbs' rule)."""
    n_over, worst, prev = 0, [0.0, 0], {}
    for f, e in enumerate(seq):
        for s in ("_l", "_r"):
            sh, el, wr = e["shoulder" + s], e["elbow" + s], e["wrist" + s]
            eflex = A["angle"](A["sub"](el, sh), A["sub"](wr, el))
            n = A["unit"](A["cross"](A["sub"](el, sh), A["sub"](wr, el)))
            if eflex > 20.0 and s in prev:
                d = A["angle"](n, prev[s])
                n_over += d > ELBOW_JUMP_DEG
                worst = max(worst, [round(d, 1), f])
            prev[s] = n if eflex > 20.0 else prev.get(s, n)
    return {"frames_over_20deg": n_over, "worst_deg": worst}


def pose(e):
    h = e["joints"]["Hips"]
    return [A["sub"](p, h) for n, p in e["joints"].items() if n != "Hips"]


def mean_dist(a, b):
    return sum(A["norm"](A["sub"](p, q)) for p, q in zip(a, b)) / len(a)


def seam(seq):
    ls = A["loop_seam"](seq)
    v = A["deriv"](A["series"](seq, "hips"))
    dv = sorted(A["norm"](A["sub"](b, a)) for a, b in zip(v, v[1:]))
    first, last = pose(seq[0]), pose(seq[-1])
    steps = sorted(mean_dist(pose(a), pose(b)) for a, b in zip(seq, seq[1:]))
    return {"world": ls, "hips_median_vel_change_ms": round(dv[len(dv) // 2], 3),
            "pose_seam_mm": round(1000 * mean_dist(last, first), 2),
            "pose_median_step_mm": round(1000 * steps[len(steps) // 2], 2)}


def measure(seq):
    fs = A["foot_slide"](seq)
    contact = fs["foot_l"]["contact_frames"] + fs["foot_r"]["contact_frames"]
    kin = A["kinematics"](seq, [])
    hips = A["series"](seq, "hips")
    soles = [min(e[p][2] for p in ("heel_l", "heel_r", "toe_l", "toe_r")) for e in seq]
    return {"frames": len(seq),
            "skate": {"contact_frames": contact, "skate_frames": fs["skate_frames"],
                      "skate_pct": round(100 * fs["skate_frames"] / contact, 1) if contact else None,
                      "slide_cm": fs["slide_cm"], "worst_cm_per_frame": fs["worst_cm_per_frame"],
                      "low_glide_cm": fs["low_glide_cm"]},
            "hips_over_3g": len(kin["hips"]["frames_over_3g"]), "hips_a_max": kin["hips"]["a_max"],
            "head_accel_reversals": kin["head"]["accel_reversals"],
            "elbow": elbow_jumps(seq), "loop": seam(seq),
            "below_floor_frames": sum(z < SOLE_LIFT - 0.01 for z in soles),
            "max_below_floor_cm": round(max(0.0, 100 * (SOLE_LIFT - min(soles))), 1),
            "hips_path_m": round(sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(hips, hips[1:])), 2),
            "hips_net_m": round(math.hypot(hips[-1][0] - hips[0][0], hips[-1][1] - hips[0][1]), 2)}


def diversity(out, src):
    """Against the source: frame-aligned mean joint distance (world and pose-only), the nearest source pose per
    output frame, and the longest run of output frames that copy consecutive source frames (within 1 cm)."""
    n = min(len(out), len(src))
    sp = [pose(e) for e in src]
    nn = []
    for e in out:
        p = pose(e)
        d = [mean_dist(p, q) for q in sp]
        k = min(range(len(d)), key=d.__getitem__)
        nn.append((k, d[k]))
    best = run = 0
    for f in range(len(nn)):
        ok = nn[f][1] < VERBATIM_CM / 100
        run = run + 1 if ok and f and nn[f - 1][1] < VERBATIM_CM / 100 and nn[f][0] == nn[f - 1][0] + 1 else int(ok)
        best = max(best, run)
    return {"aligned_world_cm": round(100 * sum(mean_dist(list(out[f]["joints"].values()),
                                                          list(src[f]["joints"].values())) for f in range(n)) / n, 1),
            "aligned_pose_cm": round(100 * sum(mean_dist(pose(out[f]), pose(src[f])) for f in range(n)) / n, 1),
            "nearest_source_pose_cm_mean": round(100 * sum(d for _, d in nn) / len(nn), 2),
            "frames_within_1cm_of_a_source_pose": sum(d < VERBATIM_CM / 100 for _, d in nn),
            "longest_verbatim_run_frames": best, "source_frames_used": len({k for k, _ in nn})}


def between(a, b):
    n = min(len(a), len(b))
    return {"aligned_world_cm": round(100 * sum(mean_dist(list(a[f]["joints"].values()),
                                                          list(b[f]["joints"].values())) for f in range(n)) / n, 1),
            "aligned_pose_cm": round(100 * sum(mean_dist(pose(a[f]), pose(b[f])) for f in range(n)) / n, 1)}


# ---------- layout ----------

RUNS = {  # run dir: source, kind
    "ffa_control": ("fist_fight_a", "control"), "ffa_var_s1": ("fist_fight_a", "variation"),
    "ffa_var_s2": ("fist_fight_a", "variation"), "ffa_var_s3": ("fist_fight_a", "variation"),
    "idle_control": ("fight_idle", "control"), "idle_loop_s1": ("fight_idle", "loop"),
    "idle_loop_s2": ("fight_idle", "loop"),
}


def main():
    root = sys.argv[1]
    res = {"sources": {}, "sets": {}}
    rp = os.path.join(root, "results.json")
    if os.path.exists(rp):                       # keep the run notes (commit, versions, load) written beside it
        res = dict(meta=json.load(open(rp)).get("meta", {}), **res)
    srcs, floors = {}, {}
    for name in ("fist_fight_a", "fight_idle", "uppercut_jab"):
        for sub, unit in (("bvh", "cm"), ("bvh_m", "m")):
            p = os.path.join(root, sub, name + ".bvh")
            if not os.path.exists(p):
                continue
            seq, meta = load(p)
            floors[(unit, name)] = floor_of(seq)
            srcs[(unit, name)] = shift(seq, floors[(unit, name)])
            res["sources"][name + "/" + unit] = dict(measure(srcs[(unit, name)]), file=meta,
                                                    floor_cm=round(100 * floors[(unit, name)], 2))
    for unit in ("cm", "m"):
        times = {}
        tp = os.path.join(root, unit, "times.tsv")
        if not os.path.exists(tp):
            continue
        for line in open(tp):
            run, step, sec = line.rstrip("\n").split("\t")
            times.setdefault(run, {})[step] = float(sec)
        runs, outs = {}, {}
        for run, (src, kind) in RUNS.items():
            for out in ("syn", "syn_fixed"):
                p = os.path.join(root, unit, "runs", run, out + ".bvh")
                if not os.path.exists(p):
                    continue
                seq, meta = load(p)
                seq = shift(seq, floors[(unit, src)])
                outs[(run, out)] = seq
                r = dict(measure(seq), file=meta, source=src, kind=kind)
                r["vs_source"] = diversity(seq, srcs[(unit, src)])
                runs[run + "/" + out] = r
            runs[run + "/syn"]["runtime_s"] = times.get(run, {})
        betw = {}
        for prefix in ("ffa_var_s", "idle_loop_s"):
            for out in ("syn", "syn_fixed"):
                keys = sorted(k for k in outs if k[0].startswith(prefix) and k[1] == out)
                for i, a in enumerate(keys):
                    for b in keys[i + 1:]:
                        betw[a[0] + " vs " + b[0] + " (" + out + ")"] = between(outs[a], outs[b])
        res["sets"][unit] = {"runs": runs, "between_variations": betw}
    with open(os.path.join(root, "results.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    print("WROTE", os.path.join(root, "results.json"))


if __name__ == "__main__":
    main()
