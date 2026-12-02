"""Mocap Clips at capture speed (#33): Mixamo captures as Moves. Pure, no bpy; `retarget.py` does the Blender side.

The audit (docs/port/robot-motion-audit.md) found the old method at fault: travel removed afterwards, a binary foot
lock, the capture retimed to Anchors with hit-stop freezes, and a beat of each end blended into a static Key Pose.
This method keeps the capture's own timing and contacts:

- A Clip is a chain of Segments, each a run of source frames played at the capture's speed (never retimed). Beat
  sync comes from choosing where the chain starts: the `sync` Hit lands exactly on its beat.
- Before the first Segment and after the last, the Clip plays its Key Pose's Idle stream (the base Idle Clip,
  `IDLE`), so the first and last frames are the Key Pose and any Clip of the Key Pose may follow.
- Every join (Idle to Segment, Segment to Segment, Segment to Idle) is inertialized: the offset between the old and
  the new stream, with its velocity, decays to zero with a quintic (`decay`), so neither pose nor velocity jumps.
- The capture's travel stays in the Segments; what the chain moves away from the Key Pose spot is taken back over
  the frames where the feet are off the floor (`spread`), so a planted foot never slides for it.
- An Idle Clip is one Segment of an idle capture that loops: offsets spread over the Clip close the loop on the Key
  Pose in pose and in world position (`loop_weight`).

Feet (retarget.py): a foot whose sole is low is planted; the lowest sole point holds still, the swing between two
plants carries the difference, a plant that drifts too far takes a step. Arms and legs: the IK pole follows the
captured elbow or knee direction, smoothed where the limb is nearly straight (`smooth_dirs`). On top: breathing (`breath`).

    python3 -m unittest discover robot/build/tests
"""
import math
from collections import namedtuple

import moves

PACKS = "robot/assets/mixamo/packs"
FIGHT = "../fight/"         # relative to PACKS: the fight clips the user downloaded on 2026-11-17
FLIP = "free_test_pack/extracted/back flip to uppercut.fbx"
JOIN_FRAMES = 8             # an inertialized join settles over this many frames
TAIL_MIN = 10               # frames after the last Segment for the decay into the Key Pose
CONTACT_M = 0.035           # a sole point this low is on the floor (the audit counts contact below 0.03)
PLANT_SPEED_M = 0.02        # per frame (0.6 m/s): a faster foot is swinging
SKIM_M = 0.031              # a swinging foot's lowest sole point stays above the audit's contact height
STEP_DRIFT_M = 0.04         # a planted foot whose capture wanders this far from its spot steps there
STEP_FRAMES = 6
SETTLE_M = 0.004          # a captured foot slower than this per frame has settled
STEP_LIFT_M = 0.05
SWIVEL_MAX_DEG = 12.0       # per frame
ELBOW_MIN_DEG = 25.0        # soft elbows: a straight arm has no elbow plane, and locked arms read stiff
SOFT_REACH_M = 0.04         # the wrist eases into that reach over this distance
BREATH_DEG = (0.8, 1.2)     # spine, chest pitch at the top of a breath

Segment = namedtuple("Segment", "fbx start frames period", defaults=(0,))
SourceHit = namedtuple("SourceHit", "segment src limb strength part", defaults=(None,))   # part: "elbow" strikes
MocapClip = namedtuple("MocapClip", "name tier beats key_in key_out segments hits sync idle variant_of",
                       defaults=(False, None))

FIGHT_IDLE = FIGHT + "Fight Idle.fbx"       # 72 frames, the last equals the first: a loop of 71
IDLE_FRAMES = 57                            # an Idle Clip's frames 0 and 57 are the Key Pose, so 57 steps loop
LOOP = IDLE_FRAMES + 1

CLIPS = {c.name: c for c in [
    # the guard Idle family: windows of the fight idles that close best on themselves after 57 frames
    MocapClip("idle_guard", "calm", 4, "guard", "guard", (Segment(FIGHT_IDLE, 69, LOOP, 71),), (), 0, True),
    MocapClip("idle_guard_v2", "calm", 4, "guard", "guard", (Segment(FIGHT_IDLE, 54, LOOP, 71),), (), 0,
              True, "idle_guard"),
    MocapClip("idle_guard_v3", "calm", 4, "guard", "guard", (Segment(FIGHT + "Fight Idle-3.fbx", 61, LOOP),),
              (), 0, True, "idle_guard"),
    MocapClip("idle_guard_v4", "calm", 4, "guard", "guard", (Segment(FIGHT + "Fighting Idle.fbx", 15, LOOP),),
              (), 0, True, "idle_guard"),
    MocapClip("idle_guard_v5", "calm", 4, "guard", "guard", (Segment(FIGHT + "Fight Idle-3.fbx", 150, LOOP),),
              (), 0, True, "idle_guard"),
    # a step back, back flip, landing into the run; a jump cut over 20 frames (2 m) of the run, where both move at
    # 1.6 to 1.8 m/s; left and right uppercut, the turn on the feet after them and back to guard
    MocapClip("mocap_flip_uppercut", "drop", 8, "guard", "guard", (Segment(FLIP, 27, 54), Segment(FLIP, 100, 47)),
              (SourceHit(1, 104, "hand_l", 0.8), SourceHit(1, 119, "hand_r", 1.0)), (1, 5)),
    MocapClip("mocap_flip_uppercut_v2", "drop", 8, "guard", "guard", (Segment(FLIP, 28, 51), Segment(FLIP, 98, 49)),
              (SourceHit(1, 104, "hand_l", 0.8), SourceHit(1, 119, "hand_r", 1.0)), (0, 4), False,
              "mocap_flip_uppercut"),
    MocapClip("mocap_flip_uppercut_v3", "drop", 8, "guard", "guard", (Segment(FLIP, 29, 52), Segment(FLIP, 100, 47)),
              (SourceHit(1, 104, "hand_l", 0.8), SourceHit(1, 119, "hand_r", 1.0)), (1, 5), False,
              "mocap_flip_uppercut"),
    # the user's fight clips (robot/assets/mixamo/fight/): Hits on the frame the fist reaches furthest, an elbow
    # strike's on the frame its elbow stops
    MocapClip("mocap_fist_fight", "drop", 8, "guard", "guard", (Segment(FIGHT + "Fist Fight A.fbx", 31, 104),),
              (SourceHit(0, 47, "hand_l", 0.6), SourceHit(0, 65, "hand_r", 0.9), SourceHit(0, 93, "hand_l", 0.7),
               SourceHit(0, 133, "hand_l", 1.0)), (3, 7)),
    MocapClip("mocap_fist_fight_v2", "drop", 8, "guard", "guard", (Segment(FIGHT + "Fist Fight A.fbx", 36, 72),),
              (SourceHit(0, 47, "hand_l", 0.6), SourceHit(0, 65, "hand_r", 0.9), SourceHit(0, 93, "hand_l", 0.7)),
              (1, 4), False, "mocap_fist_fight"),
    MocapClip("mocap_jab_elbow", "build", 8, "guard", "guard", (Segment(FIGHT + "Jab To Elbow Punch.fbx", 4, 88),),
              (SourceHit(0, 32, "hand_l", 0.7), SourceHit(0, 49, "hand_r", 1.0, "elbow")), (1, 4)),
    MocapClip("mocap_jab_elbow_v2", "build", 8, "guard", "guard", (Segment(FIGHT + "Jab To Elbow Punch.fbx", 4, 88),),
              (SourceHit(0, 32, "hand_l", 0.7), SourceHit(0, 49, "hand_r", 1.0, "elbow")), (0, 2), False,
              "mocap_jab_elbow"),
    MocapClip("mocap_uppercut_jab", "drop", 8, "guard", "guard", (Segment(FIGHT + "Uppercut Jab.fbx", 4, 90),),
              (SourceHit(0, 24, "hand_l", 0.6), SourceHit(0, 43, "hand_r", 0.8), SourceHit(0, 54, "hand_l", 0.6),
               SourceHit(0, 62, "hand_r", 0.8), SourceHit(0, 70, "hand_l", 0.7), SourceHit(0, 77, "hand_r", 1.0)),
              (5, 6)),
    MocapClip("mocap_uppercut_jab_v2", "drop", 8, "guard", "guard", (Segment(FIGHT + "Uppercut Jab-2.fbx", 40, 96),),
              (SourceHit(0, 57, "hand_r", 0.8), SourceHit(0, 77, "hand_l", 0.7), SourceHit(0, 95, "hand_r", 0.8),
               SourceHit(0, 114, "hand_l", 0.8), SourceHit(0, 133, "hand_r", 1.0)), (4, 7), False,
              "mocap_uppercut_jab"),
    MocapClip("mocap_uppercut_jab_v3", "drop", 8, "guard", "guard", (Segment(FIGHT + "Uppercut Jab.fbx", 4, 96),),
              (SourceHit(0, 24, "hand_l", 0.6), SourceHit(0, 43, "hand_r", 0.8), SourceHit(0, 54, "hand_l", 0.6),
               SourceHit(0, 62, "hand_r", 0.8), SourceHit(0, 69, "hand_l", 0.7), SourceHit(0, 77, "hand_r", 1.0)),
              (1, 3), False, "mocap_uppercut_jab"),
]}
IDLE = {"guard": "idle_guard"}              # the Idle stream a Clip leaves and reaches its Key Pose through


def frames(clip):
    return moves.clip_frames(clip.beats)


def source_frame(seg, i, first=1):
    """The source frame of the Segment's i-th frame; a looping capture (period > 0) wraps around its first frame."""
    k = seg.start + i
    return first + (k - first) % seg.period if seg.period else k


def layout(clip):
    """[clip frame where each Segment starts]: the Segments one after another, placed so the sync Hit lands on its
    beat. An Idle Clip's one Segment starts at 0."""
    if clip.idle:
        return [0]
    hit, beat = clip.sync
    h = clip.hits[hit]
    before = sum(s.frames for s in clip.segments[:h.segment])
    head = moves.beat_frame(beat) - before - (h.src - clip.segments[h.segment].start)
    return [head + sum(s.frames for s in clip.segments[:i]) for i in range(len(clip.segments))]


def tail(clip):
    """Frames after the last Segment (the decay into the Key Pose)."""
    return frames(clip) - layout(clip)[-1] - clip.segments[-1].frames


def timeline(clip):
    """Per Clip frame (stream, i): stream -1 is the Idle stream before the first Segment, len(segments) the one after
    the last, else the Segment and its frame index."""
    out, starts = [], layout(clip)
    for t in range(frames(clip)):
        k = next((j for j, s in enumerate(starts) if s <= t < s + clip.segments[j].frames), None)
        out.append((k, t - starts[k]) if k is not None else (-1 if t < starts[0] else len(starts), t))
    return out


def joins(clip):
    """Clip frames where a new stream starts (the inertialized joins)."""
    tl = timeline(clip)
    return [t for t in range(len(tl)) if t == 0 and tl[0][0] >= 0 or t > 0 and tl[t][0] != tl[t - 1][0]]


def hit_frame(clip, h):
    return layout(clip)[h.segment] + h.src - clip.segments[h.segment].start


def hits(clip):
    """moves.Hit list (a Hit's beat is its frame in beats), so Clip Data treats a Mocap Clip like a Move."""
    return [moves.Hit(hit_frame(clip, h) / moves.frames_per_beat(), h.limb, h.strength) for h in clip.hits]


# ---------- curves ----------

def decay(x0, v0, t, length):
    """Inertialization (Bollo 2018): the offset x0 with velocity v0 (per frame) at the join, `t` frames later; a
    quintic that reaches 0 with zero velocity and acceleration at `length`, shortened so it never overshoots."""
    if length <= 0 or t >= length:
        return 0.0
    if x0 * v0 < 0.0:
        length = min(length, -5.0 * x0 / v0)
        if t >= length:
            return 0.0
    T = length
    a0 = (-8.0 * v0 * T - 20.0 * x0) / (T * T)
    A = -(a0 * T * T + 6.0 * v0 * T + 12.0 * x0) / (2.0 * T ** 5)
    B = (3.0 * a0 * T * T + 16.0 * v0 * T + 30.0 * x0) / (2.0 * T ** 4)
    C = -(3.0 * a0 * T * T + 12.0 * v0 * T + 20.0 * x0) / (2.0 * T ** 3)
    return A * t ** 5 + B * t ** 4 + C * t ** 3 + a0 / 2.0 * t * t + v0 * t + x0


def _smooth(xs, sigma):
    r = int(3 * sigma)
    w = [math.exp(-0.5 * (k / sigma) ** 2) for k in range(-r, r + 1)]
    out = []
    for f in range(len(xs)):
        acc = tot = 0.0
        for k, wk in zip(range(-r, r + 1), w):
            g = min(max(f + k, 0), len(xs) - 1)
            acc, tot = acc + wk * xs[g], tot + wk
        out.append(acc / tot)
    return out


def spread(freedom, first, last):
    """0 up to `first`, 1 from `last`, rising in between in proportion to `freedom` (how free the body is to move
    without a planted foot sliding), smoothed so the rise has no kinks."""
    n = len(freedom)
    w = [freedom[f] if first < f <= last else 0.0 for f in range(n)]
    w = _smooth(w, 4.0)
    w = [x if first < f <= last else 0.0 for f, x in enumerate(w)]
    tot = sum(w) or 1.0
    out, acc = [], 0.0
    for x in w:
        acc += x
        out.append(acc / tot)
    return out


def freedom(low_l, low_r):
    """Per frame: 1 with both feet off the floor, 0.6 with one, 0.25 with both planted (the legs take that up)."""
    return [1.0 if not a and not b else 0.25 if a and b else 0.6 for a, b in zip(low_l, low_r)]


def loop_weight(clip, frame):
    """An Idle Clip's share of the end offset (the rest is the start offset): 0 at frame 0, 1 at the last."""
    return frame / (frames(clip) - 1)


def planted(lows, speeds):
    """Per frame whether a foot is planted: its lowest sole point below CONTACT_M and slower than PLANT_SPEED_M per
    frame (a running foot skims the floor without standing on it)."""
    return [z < CONTACT_M and v < PLANT_SPEED_M for z, v in zip(lows, speeds)]


def runs(flags):
    """[(first, last)] of each run of True."""
    out, f = [], 0
    while f < len(flags):
        if flags[f]:
            g = f
            while g + 1 < len(flags) and flags[g + 1]:
                g += 1
            out.append((f, g))
            f = g + 1
        else:
            f += 1
    return out


def step_curve(u):
    """(horizontal share, lift share) at progress u of a step: the foot rises before it travels (the sole leaves
    the floor before it moves), then sets down."""
    return moves._smoothstep(max(0.0, min(1.0, (u - 0.15) / 0.85))), math.sin(math.pi * u)


def _unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return tuple(x / n for x in v) if n > 1e-9 else None


def _perp(v, axis):
    d = sum(x * a for x, a in zip(v, axis))
    return _unit(tuple(x - d * a for x, a in zip(v, axis)))


def _turn_toward(a, b, max_rad):
    """Unit vector a turned toward b by at most max_rad."""
    c = max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))
    ang = math.acos(c)
    if ang <= max_rad:
        return b
    o = _unit(tuple(y - c * x for x, y in zip(a, b)))
    if o is None:                                   # b opposite a: turn in any plane through a
        o = _unit((a[1], -a[0], 0.0)) or (1.0, 0.0, 0.0)
    return tuple(math.cos(max_rad) * x + math.sin(max_rad) * y for x, y in zip(a, o))


def smooth_dirs(dirs, weights, axes, pinned=()):
    """Directions of a limb's middle joint off its root-to-tip axis (unit 3-tuples, per frame), averaged over
    neighbours by `weights` (how bent the limb is: a straight limb's direction means nothing), kept square to each
    frame's axis, then turned at most SWIVEL_MAX_DEG per frame. Frames in `pinned` keep theirs."""
    r, sig, n = 4, 1.5, len(dirs)
    out = []
    for f in range(n):
        acc = [0.0, 0.0, 0.0]
        for k in range(-r, r + 1):
            g = min(max(f + k, 0), n - 1)
            w = math.exp(-0.5 * (k / sig) ** 2) * max(weights[g], 1e-4)
            acc = [x + w * y for x, y in zip(acc, dirs[g])]
        out.append(_perp(acc, axes[f]) or dirs[f])
    lim = math.radians(SWIVEL_MAX_DEG)
    for f in pinned:
        out[f] = dirs[f]
    for order in (range(1, n), range(n - 2, -1, -1)) * 3:     # alternate, so pinned frames hold both ways
        for f in order:
            if f not in pinned:
                prev = out[f - 1] if order.step > 0 else out[f + 1]
                out[f] = _perp(_turn_toward(prev, out[f], lim), axes[f]) or out[f]
    return out


def breath(frame, n, cycles):
    """Breath depth 0..1: zero with zero speed at the first and last frame, `cycles` whole breaths in between."""
    return 0.5 * (1.0 - math.cos(2.0 * math.pi * cycles * frame / (n - 1)))


def breath_cycles(clip):
    """Whole breaths per Clip, about one per 57 frames (1.9 s), so an Idle Clip breathes once per loop."""
    return max(1, round((frames(clip) - 1) / IDLE_FRAMES))
