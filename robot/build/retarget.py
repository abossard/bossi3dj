"""Retarget Mixamo captures onto the Android's rig at capture speed, one baked Action per Mocap Clip (`move.<name>`,
like the key-table Moves), for the build (#33). Timing, joins and the curves are `mocap.py`'s; this file is the
Blender side.

Every body bone follows its capture bone (MAP): it takes the capture bone's world rotation, corrected by the
rest-pose difference, and forward kinematics on the Android's own bone lengths gives the joints (`Retarget.fk`); hips
travel scales with the leg length. A pose here is the hips position plus each bone's rotation relative to its parent
(`to_pose`), so two poses blend bone by bone.

A Clip (`bake`):
1. Streams: the Key Pose's Idle stream before and after, the Segments at capture speed in between, each Segment
   turned and moved on the floor so it starts where the Clip is (`_align`).
2. Joins: the offset from the old stream to the new one, with its velocity, decays (mocap.decay); the last join
   decays exactly into the Key Pose on the last frame.
3. Travel: where the Segments end away from the Key Pose spot, a turn and shift on the floor makes up the
   difference over the frames with feet off the floor (mocap.spread).
4. Breathing on spine and chest; then the feet (`_feet`): a planted foot keeps its lowest sole point still, swings
   carry the difference, a drifting plant steps; the hips drop where a leg could not reach (`_drop`).
5. Arms and legs keep their IK: targets on the wrist and ankle, poles on the captured elbow and knee
   direction, smoothed (mocap.smooth_dirs). Hands take the captured rotation relative to the solved forearm.

An Idle Clip is its Segment turned onto the Key Pose, with offsets that make its first and last frames the Key Pose
(mocap.loop_weight).
"""
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

import mocap
import moves

PACKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "mixamo", "packs")
SIDES = ((".L", "Left"), (".R", "Right"))
TORSO = {"hips": "Hips", "spine": "Spine", "chest": "Spine2", "neck": "Neck", "head": "Head"}
LIMBS = {"upperarm": "Arm", "forearm": "ForeArm", "hand": "Hand", "thigh": "UpLeg", "shin": "Leg", "foot": "Foot"}
MAP = {b: "mixamorig:" + m for b, m in TORSO.items()}
MAP.update({b + s: "mixamorig:" + side + m for b, m in LIMBS.items() for s, side in SIDES})
FK_ORDER = ["hips", "spine", "chest", "neck", "head"] + [b + s for s, _ in SIDES for b in ("upperarm", "forearm",
                                                                                           "hand", "thigh", "shin")]
POLE_M = 0.5
# bones a Mocap Clip keys beyond moves.py's channels; the key-table Actions key them at rest, so switching Actions
# never leaves one posed
EXTRA_BONES = ("neck", "hand.L", "hand.R", "elbow_pole.L", "elbow_pole.R", "knee_pole.L", "knee_pole.R")
Z = Vector((0.0, 0.0, 1.0))
SOLE_Z = 0.018              # heel and toe height of a flat foot (motion audit)


def _rot(m):
    return m.to_3x3().normalized().to_quaternion()


class Source:
    """An imported Mixamo armature: rest data and world pose per whole frame."""

    def __init__(self, path):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path)
        self.objects = [o for o in bpy.data.objects if o not in before]
        self.rig = next(o for o in self.objects if o.type == "ARMATURE")
        self.action = self.rig.animation_data.action
        self.first, self.last = (int(round(x)) for x in self.action.frame_range)
        mw = self.rig.matrix_world
        self.rest_rot = {b: _rot(mw @ self.rig.data.bones[s].matrix_local) for b, s in MAP.items()}
        self.rest_dir = {b: (mw @ self.rig.data.bones[s].tail_local - mw @ self.rig.data.bones[s].head_local)
                         .normalized() for b, s in MAP.items()}
        self.rest_head = {b: mw @ self.rig.data.bones[s].head_local for b, s in MAP.items()}

    def pose(self, frame):
        """{our bone: (world head, world rotation)} at a whole source frame."""
        bpy.context.scene.frame_set(frame)
        mw = self.rig.matrix_world
        return {b: ((mw @ self.rig.pose.bones[s].matrix).translation.copy(), _rot(mw @ self.rig.pose.bones[s].matrix))
                for b, s in MAP.items()}

    def remove(self):
        arm_data = self.rig.data
        for o in self.objects:
            bpy.data.objects.remove(o)
        bpy.data.armatures.remove(arm_data)
        if self.action:
            bpy.data.actions.remove(self.action)


class Retarget:
    """The Android's rest data and the rotation offsets from a Source's rest pose to it."""

    def __init__(self, arm, src):
        self.arm = arm
        bones = arm.data.bones
        self.A = {b.name: b.matrix_local.copy() for b in bones}
        self.parent = {b.name: b.parent.name if b.parent else None for b in bones}
        self.length = {b.name: b.length for b in bones}
        self.offset = {}
        for b in MAP:
            tgt_dir = (bones[b].tail_local - bones[b].head_local).normalized()
            c = src.rest_dir[b].rotation_difference(tgt_dir)
            self.offset[b] = src.rest_rot[b].inverted() @ c.inverted() @ _rot(self.A[b])
        hip = bones["thigh.L"].head_local
        ankle = bones["shin.L"].tail_local
        src_leg = (src.rest_head["thigh.L"] - src.rest_head["foot.L"]).length
        self.scale = (hip - ankle).length / src_leg
        self.lift = bones["hips"].head_local.z - self.scale * src.rest_head["hips"].z
        self.sole = {s: _sole(arm, "foot" + s, self.A["foot" + s]) for s, _ in SIDES}
        # heel and toe as motion_dump.py takes them: the rearmost and frontmost low sole point (the Android faces -Y)
        self.heel_toe = {s: (max(v, key=lambda p: (self.A["foot" + s] @ p).y),
                             min(v, key=lambda p: (self.A["foot" + s] @ p).y)) for s, v in self.sole.items()}

    def fk(self, pose):
        """World matrices of the FK bones and the foot rotations for one source pose."""
        P = {"root": self.A["root"]}
        for b in FK_ORDER:
            rot = (pose[b][1] @ self.offset[b]).to_matrix().to_4x4()
            if b == "hips":
                h = pose[b][0] * self.scale
                head = Vector((h.x, h.y, h.z + self.lift))
            else:
                head = self.head(P, b)
            P[b] = Matrix.Translation(head) @ rot
        feet = {s: pose["foot" + s][1] @ self.offset["foot" + s] for s, _ in SIDES}
        return P, feet

    def head(self, P, b):
        p = self.parent[b]
        return (P[p] @ self.A[p].inverted() @ self.A[b]).translation

    def tail(self, P, b):
        return P[b] @ Vector((0.0, self.length[b], 0.0))

    def local(self, P, b):
        p = self.parent[b]
        return (P[p] @ self.A[p].inverted() @ self.A[b]).inverted() @ P[b]

    def at(self, b, world):
        """Location of a root-parented control bone that puts its head at `world`."""
        return self.A[b].to_3x3().inverted() @ (world - self.A[b].translation)


def _sole(arm, bone, rest):
    """The foot parts' lowest vertices at rest, in the foot bone's rest frame."""
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    verts = [o.matrix_world @ v.co for o in bpy.data.objects if o.get("robot_part") == bone for v in o.data.vertices]
    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    low = min(v.z for v in verts)
    return [rest.inverted() @ v for v in verts if v.z <= low + 0.02]


# ---------- poses ----------
# A pose: "pos" hips (world), ankles (world), wrists and elbows (in the chest's frame), knees (in the hips' frame);
# "q" hips (world), spine to head (to their parent), hands (to the chest), feet (world). Limbs are their end points
# plus the middle joint as a pole hint, so an offset added to a pose keeps a planted foot planted.

TORSO_BONES = ("hips", "spine", "chest", "neck", "head")


def to_pose(P, feet):
    """A pose from world matrices of the FK bones (with arms and legs) and the foot rotations."""
    q = {"hips": _rot(P["hips"])}
    for b in TORSO_BONES[1:]:
        q[b] = _rot(P[RT.parent[b]]).inverted() @ _rot(P[b])
    chest, hips = P["chest"].inverted(), P["hips"].inverted()
    pos = {"hips": P["hips"].translation.copy()}
    for s, _ in SIDES:
        q["hand" + s] = _rot(P["chest"]).inverted() @ _rot(P["hand" + s])
        q["foot" + s] = feet[s].copy()
        pos["wrist" + s] = chest @ RT.tail(P, "forearm" + s)
        pos["elbow" + s] = chest @ P["forearm" + s].translation
        pos["ankle" + s] = RT.tail(P, "shin" + s)
        pos["knee" + s] = hips @ P["shin" + s].translation
    return {"pos": pos, "q": q}


def world(pose):
    """A frame in world space: torso matrices "P"; per side the "shoulder", "hip", "wrist", "elbow", "knee" and
    "ankle" points and the "foot" and "hand" rotations."""
    P, R = {"root": RT.A["root"]}, {}
    for b in TORSO_BONES:
        R[b] = pose["q"][b] if b == "hips" else R[RT.parent[b]] @ pose["q"][b]
        head = pose["pos"]["hips"] if b == "hips" else RT.head(P, b)
        P[b] = Matrix.Translation(head) @ R[b].to_matrix().to_4x4()
    F = {"P": P}
    for k in ("shoulder", "hip", "wrist", "elbow", "knee", "ankle", "foot", "hand"):
        F[k] = {}
    for s, _ in SIDES:
        F["shoulder"][s] = RT.head(P, "upperarm" + s)
        F["hip"][s] = RT.head(P, "thigh" + s)
        F["wrist"][s] = P["chest"] @ pose["pos"]["wrist" + s]
        F["elbow"][s] = P["chest"] @ pose["pos"]["elbow" + s]
        F["knee"][s] = P["hips"] @ pose["pos"]["knee" + s]
        F["ankle"][s] = pose["pos"]["ankle" + s]
        F["foot"][s] = pose["q"]["foot" + s]
        F["hand"][s] = R["chest"] @ pose["q"]["hand" + s]
    return F


def _rv(q):
    if q.w < 0.0:
        q = -q
    axis, ang = q.to_axis_angle()
    return Vector(axis) * ang


def _qv(v):
    return Quaternion(v.normalized(), v.length) if v.length > 1e-9 else Quaternion()


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def offset(a, b):
    """a relative to b, every channel a Vector: positions and rotation vectors."""
    out = {"p" + k: a["pos"][k] - b["pos"][k] for k in a["pos"]}
    out.update({"q" + k: _rv(a["q"][k] @ b["q"][k].inverted()) for k in a["q"]})
    return out


def apply(off, pose):
    return {"pos": {k: v + off["p" + k] for k, v in pose["pos"].items()},
            "q": {k: _qv(off["q" + k]) @ v for k, v in pose["q"].items()}}


def heading(pose):
    """Floor angle of the stance: both feet's forward axes summed (the hips twist far in a strike, the feet don't)."""
    f = sum((pose["q"]["foot" + s] @ Vector((0.0, 1.0, 0.0)) for s, _ in SIDES), Vector())
    return math.atan2(f.y, f.x)


def center(pose):
    """The point on the floor between the ankles."""
    return ((pose["pos"]["ankle.L"] + pose["pos"]["ankle.R"]) / 2).to_2d().to_3d()


def rigid(pose, yaw, pivot, shift):
    """The pose turned by `yaw` about the vertical through `pivot` and moved by `shift` on the floor."""
    r = Quaternion(Z, yaw)

    def move(p):
        h = p - pivot
        return r @ Vector((h.x, h.y, 0.0)) + Vector((pivot.x + shift.x, pivot.y + shift.y, p.z))
    pos, q = dict(pose["pos"]), dict(pose["q"])
    for k in ("hips", "ankle.L", "ankle.R"):
        pos[k] = move(pos[k])
    for k in ("hips", "foot.L", "foot.R"):
        q[k] = r @ q[k]
    return {"pos": pos, "q": q}


def _align(pose, ref):
    """(yaw, pivot, shift) that put `pose`'s stance (center, heading) on `ref`'s."""
    return _wrap(heading(ref) - heading(pose)), center(pose), center(ref) - center(pose)


# ---------- streams ----------

RT = None                   # the Retarget of the bake in progress (rest data is the same for every Mixamo source)
_CAPTURES = {}              # fbx -> (first frame, {frame: pose})
_IDLE = {}                  # Key Pose -> poses of its Idle stream (frame 0 and 57 are the Key Pose)


def _capture(arm, fbx):
    global RT
    if fbx not in _CAPTURES:
        src = Source(os.path.join(PACKS, fbx))
        RT = Retarget(arm, src)
        poses = {f: to_pose(*RT.fk(src.pose(f))) for f in range(src.first, src.last + 1)}
        lift = {}                   # each foot's floor in the capture onto ours (hip joints differ by a few cm)
        for s, _ in SIDES:
            lows = sorted(min(v.z for v in _soles(world(p), s)[2]) for p in poses.values())
            lift[s] = SOLE_Z - lows[len(lows) // 20]
        for p in poses.values():
            for s, _ in SIDES:
                p["pos"]["ankle" + s] = p["pos"]["ankle" + s] + Vector((0.0, 0.0, lift[s]))
            p["pos"]["hips"] = p["pos"]["hips"] + Vector((0.0, 0.0, min(lift.values())))
        _CAPTURES[fbx] = (src.first, poses)
        src.remove()
    return _CAPTURES[fbx]


def segment_pose(arm, seg, i):
    first, poses = _capture(arm, seg.fbx)
    return poses[mocap.source_frame(seg, i, first)]


def key_pose(arm, key):
    """The Key Pose as a pose: apply_pose on the rig, read back."""
    import build_robot as br
    act, arm.animation_data.action = arm.animation_data.action, None
    br.apply_pose(arm, moves.KEY_POSES[key])
    for bone in EXTRA_BONES:
        arm.pose.bones[bone].location, arm.pose.bones[bone].rotation_euler = (0, 0, 0), (0, 0, 0)
    bpy.context.view_layer.update()
    P = {b: arm.pose.bones[b].matrix.copy() for b in FK_ORDER}
    P["root"] = RT.A["root"]
    pose = to_pose(P, {s: _rot(arm.pose.bones["foot" + s].matrix) for s, _ in SIDES})
    arm.animation_data.action = act
    return pose


def idle_stream(arm, clip):
    """An Idle Clip's poses: its Segment turned onto the Key Pose, offsets spread so frames 0 and 57 are the Key
    Pose."""
    seg = clip.segments[0]
    raw = [segment_pose(arm, seg, i) for i in range(seg.frames)]
    key = key_pose(arm, clip.key_in)
    yaw, pivot, shift = _align(raw[0], key)
    raw = [rigid(p, yaw, pivot, shift) for p in raw]
    o0, o1 = offset(key, raw[0]), offset(key, raw[-1])
    out = []
    for t, p in enumerate(raw):
        w = mocap.loop_weight(clip, t)
        out.append(apply({k: o0[k].lerp(o1[k], w) for k in o0}, p))
    out[0] = out[-1] = key
    return out


def _sampler(arm, clip, k, align, correct):
    """Pose of stream k at Clip frame t (see mocap.timeline)."""
    n, idle = mocap.frames(clip), _IDLE[clip.key_in]
    loop = len(idle) - 1
    if k < 0:
        return lambda t: idle[t % loop]
    if k >= len(clip.segments):
        return lambda t: idle[(t - (n - 1)) % loop]
    seg, start = clip.segments[k], mocap.layout(clip)[k]

    def sample(t):
        p = rigid(segment_pose(arm, seg, t - start), *align[k])
        return correct(t, p) if correct else p
    return sample


def compose(arm, clip, align=None, correct=None):
    """Poses per Clip frame with inertialized joins; returns (poses, align). Without `align`, each Segment is
    aligned to the Clip where it joins."""
    n = mocap.frames(clip)
    tl = mocap.timeline(clip)
    joins = mocap.joins(clip)
    align = dict(align or {})
    out = []
    cur, off0, t0, length = _sampler(arm, clip, -1, align, correct), None, 0, 0
    for t in range(n):
        if t in joins:
            k = tl[t][0]
            cont = apply(_off(off0, t - t0, length), cur(t)) if off0 else cur(t)
            if 0 <= k < len(clip.segments) and k not in align:
                align[k] = _align(segment_pose(arm, clip.segments[k], 0), cont)
            new = _sampler(arm, clip, k, align, correct)
            before = out[t - 1] if t else _IDLE[clip.key_in][-2]
            x0, x1 = offset(cont, new(t)), offset(before, new(t - 1))
            off0 = {c: (x0[c], x0[c] - x1[c]) for c in x0}
            t0, length = t, (n - 1 - t if k >= len(clip.segments) else mocap.JOIN_FRAMES)
            cur = new
        out.append(apply(_off(off0, t - t0, length), cur(t)) if off0 else cur(t))
    return out, align


def _off(off0, t, length):
    return {c: Vector([mocap.decay(x, v, t, length) for x, v in zip(x0, v0)]) for c, (x0, v0) in off0.items()}


# ---------- layers ----------

def _soles(F, s):
    ankle, q = F["ankle"][s], F["foot"][s]
    return ankle, q, [ankle + q @ v for v in RT.heel_toe[s]]


def _travel(arm, clip, poses, align):
    """Turn and shift (mocap.spread over the feet's freedom) that bring the last Segment onto the Idle stream where
    it joins; returns the `correct` function for compose."""
    t_out = mocap.joins(clip)[-1]
    end = _IDLE[clip.key_in][(t_out - (mocap.frames(clip) - 1)) % (len(_IDLE[clip.key_in]) - 1)]
    yaw, pivot, shift = _align(poses[t_out - 1], end)
    low = {s: [] for s, _ in SIDES}
    frames = [world(p) for p in poses]
    for s, _ in SIDES:
        ankles = [F["ankle"][s] for F in frames]
        speeds = [0.0] + [(b - a).to_2d().length for a, b in zip(ankles, ankles[1:])]
        low[s] = mocap.planted([min(v.z for v in _soles(F, s)[2]) for F in frames], speeds)
    S = mocap.spread(mocap.freedom(low[".L"], low[".R"]), max(mocap.layout(clip)[0], 0), t_out - 1)
    at = lambda t: S[min(max(t, 0), len(S) - 1)]      # noqa: E731  the frame before the Clip is frame 0's
    return lambda t, p: rigid(p, yaw * at(t), pivot, shift * at(t)), {"yaw_deg": round(math.degrees(yaw), 1),
                                                                     "shift_m": round(shift.length, 3)}


def _breathe(clip, poses):
    n, cyc = len(poses), mocap.breath_cycles(clip)
    out = []
    for t, p in enumerate(poses):
        b = mocap.breath(t, n, cyc)
        q = dict(p["q"])
        for bone, deg in zip(("spine", "chest"), mocap.BREATH_DEG):
            q[bone] = q[bone] @ Quaternion((1.0, 0.0, 0.0), -math.radians(deg) * b)
        out.append({"pos": p["pos"], "q": q})
    return out


def _plant(fk, local, a, b, ref, corr, kind, pending):
    """Hold run [a, b] from frame `ref` outwards: the lowest sole point stays where it is at `ref` (when the lowest
    point changes between heel and toe, the new one holds where it is then). Where the capture's foot drifts more
    than STEP_DRIFT_M from the held spot, the foot steps: STEP_FRAMES frames, then a new run held from where the
    captured foot settles. Returns the number of steps."""
    n, steps = len(fk), 0
    for d in (1, -1):
        anchor = pin = None
        f = ref
        while a <= f <= b:
            ankle, q, pts = fk[f]
            k = 0 if pts[0].z <= pts[1].z else 1
            if anchor is None:
                anchor, pin = k, pts[k].copy()
                pin.z = SOLE_Z                                   # a planted sole is on the floor
            elif k != anchor:
                held = pin - q @ local[anchor]
                anchor, pin = k, held + q @ local[k]
            cur = pin - q @ local[anchor]
            room = b - f if d > 0 else f - a
            if f != ref and (cur - ankle).to_2d().length > mocap.STEP_DRIFT_M and room > mocap.STEP_FRAMES + 1:
                for i in range(mocap.STEP_FRAMES):
                    kind[f + d * i] = "step"
                nxt = f + d * mocap.STEP_FRAMES
                sub = (nxt, b) if d > 0 else (a, nxt)
                if sub[1] == n - 1 or sub[0] == 0:
                    r = n - 1 if sub[1] == n - 1 else 0
                else:
                    r = nxt
                    while sub[0] < r < sub[1] and (fk[r + d][0] - fk[r][0]).to_2d().length > mocap.SETTLE_M:
                        r += d
                pending.append((sub[0], sub[1], r))
                steps += 1
                break
            corr[f], kind[f] = cur, "plant"
            f += d
    return steps


def _feet(frames):
    """Per side, per frame (ankle target, foot rotation): planted runs (`_plant`), steps that lift the sole before
    they travel, swings that carry the horizontal difference from one plant to the next. Runs touching the first or
    last frame hold from there (the Key Pose)."""
    n = len(frames)
    out, info = {}, {"steps": 0}
    for s, _ in SIDES:
        fk = [_soles(F, s) for F in frames]
        ankle_fk = [a for a, _q, _p in fk]
        corr, kind = [None] * n, ["swing"] * n
        lows = [min(p.z for p in pts) for _a, _q, pts in fk]
        speeds = [0.0] + [(b - a).to_2d().length for a, b in zip(ankle_fk, ankle_fk[1:])]
        pending = [(a, b, n - 1 if b == n - 1 and a != 0 else a) for a, b in mocap.runs(mocap.planted(lows, speeds))]
        while pending:
            info["steps"] += _plant(fk, RT.heel_toe[s], *pending.pop(), corr, kind, pending)
        for f in range(n):                                       # steps: lift, travel, set down
            if kind[f] == "step" and kind[f - 1] != "step":
                g = f
                while g < n and kind[g] == "step":
                    g += 1
                a0, a1 = corr[f - 1], corr[g]
                for h in range(f, g):
                    u = (h - f + 1) / (g - f + 1)
                    hs, lift = mocap.step_curve(u)
                    p = a0.lerp(a1, hs)
                    p.z = a0.z + (a1.z - a0.z) * u
                    q = fk[h][1]
                    low = min((p + q @ v).z for v in RT.heel_toe[s])
                    p.z += max(0.0, SOLE_Z + mocap.STEP_LIFT_M * lift - low)
                    corr[h] = p
        for f in range(n):                                       # swings: the floor offset glides plant to plant
            if corr[f] is None:
                g = f
                while g < n and corr[g] is None:
                    g += 1
                o0 = corr[f - 1] - ankle_fk[f - 1] if f > 0 else None
                o1 = corr[g] - ankle_fk[g] if g < n else None
                o0 = o0 if o0 is not None else o1 if o1 is not None else Vector()
                o1 = o1 if o1 is not None else o0
                for h in range(f, g):
                    w = moves._smoothstep((h - f + 1) / (g - f + 1))
                    p = ankle_fk[h] + o0.lerp(o1, w)
                    q = fk[h][1]
                    low, low_fk = (min((a + q @ v).z for v in RT.heel_toe[s]) for a in (p, ankle_fk[h]))
                    floor = max(min(low_fk, mocap.CONTACT_M), mocap.SKIM_M)   # a swing never touches the floor
                    p.z += max(0.0, floor - low)
                    corr[h] = p
        corr[0], corr[-1] = ankle_fk[0].copy(), ankle_fk[-1].copy()      # the Key Pose, exactly
        for f in range(n):                                       # no sole point under the floor
            sink = min((corr[f] + fk[f][1] @ v).z for v in RT.sole[s])
            if sink < 0.0:
                corr[f] = corr[f] + Vector((0.0, 0.0, -sink))
        out[s] = [(corr[f], fk[f][1]) for f in range(n)]
    return out, info


def _drop(frames, feet):
    """Per frame how far the hips go down so each leg reaches its ankle target, dilated and smoothed."""
    raw = []
    for f, F in enumerate(frames):
        d = 0.0
        for s, _ in SIDES:
            hip, ankle = F["hip"][s], feet[s][f][0]
            reach = RT.length["thigh" + s] + RT.length["shin" + s] - 0.003
            horiz = (hip - ankle).to_2d().length
            if horiz < reach:
                d = max(d, (hip.z - ankle.z) - math.sqrt(reach * reach - horiz * horiz))
        raw.append(max(0.0, d))
    n = len(raw)
    dil = [max(raw[max(0, f - 3):f + 4]) for f in range(n)]
    sm = [max(r, x) for r, x in zip(raw, mocap._smooth(dil, 2.0))]
    sm[0], sm[-1] = raw[0], raw[-1]          # the first and last frame are the Key Pose
    return sm


def _bend(root, tip, l1, l2):
    """Distance along root->tip of the middle joint of a two-bone limb."""
    d = max((tip - root).length, 1e-6)
    return max(0.0, min(l1, (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)))


def _poles(frames, feet):
    """Per limb, per frame the pole point: the captured middle joint's direction off the root-to-tip line, smoothed
    (mocap.smooth_dirs); the first and last frame keep theirs."""
    n, out = len(frames), {}
    for limb, root, mid, bones in (("arm", "shoulder", "elbow", ("upperarm", "forearm")),
                                   ("leg", "hip", "knee", ("thigh", "shin"))):
        for s, _ in SIDES:
            l1, l2 = RT.length[bones[0] + s], RT.length[bones[1] + s]
            geo = [(F[root][s], F[mid][s], F["wrist"][s] if limb == "arm" else feet[s][f][0])
                   for f, F in enumerate(frames)]
            axes, dirs, wts = [], [], []
            for r0, m, tip in geo:
                a = (tip - r0).normalized()
                e = (m - r0) - a * (m - r0).dot(a)
                axes.append(tuple(a))
                dirs.append(tuple(e.normalized()))
                wts.append(e.length)
            sm = mocap.smooth_dirs(dirs, wts, axes, pinned=(0, n - 1))
            out[limb + s] = [r0 + Vector(a) * _bend(r0, tip, l1, l2) + Vector(d) * POLE_M
                             for (r0, _m, tip), a, d in zip(geo, axes, sm)]
    return out


def _controls(poses):
    """Per frame {bone: (location, rotation)} for the control bones, the world hand rotations and a report."""
    frames = [world(p) for p in poses]
    feet, info = _feet(frames)
    drop = _drop(frames, feet)
    info["drop_max_cm"] = round(100 * max(drop), 1)
    for p, d in zip(poses, drop):
        p["pos"] = dict(p["pos"], hips=p["pos"]["hips"] - Vector((0.0, 0.0, d)))
    frames = [world(p) for p in poses]
    for F in frames:                                             # soft elbows: never straighter than ELBOW_MIN_DEG
        for s, _ in SIDES:
            l1, l2 = RT.length["upperarm" + s], RT.length["forearm" + s]
            reach = math.sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * math.cos(math.radians(mocap.ELBOW_MIN_DEG)))
            v, knee = F["wrist"][s] - F["shoulder"][s], reach - mocap.SOFT_REACH_M
            if v.length > knee:                                  # saturates: the furthest frame stays furthest
                d = knee + mocap.SOFT_REACH_M * math.tanh((v.length - knee) / mocap.SOFT_REACH_M)
                F["wrist"][s] = F["shoulder"][s] + v.normalized() * d
    poles = _poles(frames, feet)
    out, hands = [], []
    for f, F in enumerate(frames):
        P, c = F["P"], {}
        L = RT.local(P, "hips")
        c["hips"] = (L.translation, L.to_quaternion())
        for b in ("spine", "chest", "neck", "head"):
            c[b] = (Vector(), RT.local(P, b).to_quaternion())
        for s, _ in SIDES:
            c["hand_ik" + s] = (RT.at("hand_ik" + s, F["wrist"][s]), Quaternion())
            c["elbow_pole" + s] = (RT.at("elbow_pole" + s, poles["arm" + s][f]), Quaternion())
            c["knee_pole" + s] = (RT.at("knee_pole" + s, poles["leg" + s][f]), Quaternion())
            ankle, q = feet[s][f]
            foot = Matrix.Translation(ankle) @ q.to_matrix().to_4x4()
            ik = foot @ (RT.A["foot_ik" + s].inverted() @ RT.A["foot" + s]).inverted()
            L = RT.A["foot_ik" + s].inverted() @ ik
            c["foot_ik" + s] = (L.translation, L.to_quaternion())
        out.append(c)
        hands.append(F["hand"])
    return out, hands, info


def _set(arm, controls):
    for bone, (loc, rot) in controls.items():
        pb = arm.pose.bones[bone]
        pb.location = loc
        pb.rotation_euler = rot.to_euler("XYZ", pb.rotation_euler)


def clip_poses(arm, clip):
    """The Clip's poses before the feet and IK, and a report of its joins and travel."""
    if clip.idle:
        poses = idle_stream(arm, clip)
        if clip.name == mocap.IDLE.get(clip.key_in):
            _IDLE[clip.key_in] = poses
        return poses, {}
    if clip.key_in not in _IDLE:
        bake_idle = mocap.CLIPS[mocap.IDLE[clip.key_in]]
        _IDLE[clip.key_in] = idle_stream(arm, bake_idle)
    poses, align = compose(arm, clip)
    correct, info = _travel(arm, clip, poses, align)
    poses, _ = compose(arm, clip, align, correct)
    return poses, info


def bake(arm, clip):
    """One Action `move.<name>`, a key per frame; replaces an Action of that name."""
    poses, info = clip_poses(arm, clip)
    controls, hands, more = _controls(_breathe(clip, poses))
    info.update(more)
    name = "move." + clip.name
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    for f, c in enumerate(controls):
        _set(arm, c)
        bpy.context.view_layer.update()
        for s, _ in SIDES:
            fa = arm.pose.bones["forearm" + s].matrix
            parent = _rot(fa @ RT.A["forearm" + s].inverted() @ RT.A["hand" + s])
            pb = arm.pose.bones["hand" + s]
            pb.rotation_euler = (parent.inverted() @ hands[f][s]).to_euler("XYZ", pb.rotation_euler)
            pb.keyframe_insert("rotation_euler", frame=f)
        for bone in c:
            pb = arm.pose.bones[bone]
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_euler", frame=f)
    print("baked", clip.name, info, flush=True)
    return act


def bake_all(arm):
    order = sorted(mocap.CLIPS.values(), key=lambda c: c.name != mocap.IDLE.get(c.key_in))
    for clip in order:
        if clip.key_in:
            bake(arm, clip)
