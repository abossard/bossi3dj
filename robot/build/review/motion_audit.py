"""Motion audit: why the Android's motion reads unnatural, in numbers (docs/port/robot-motion-audit.md). Pure, no bpy.

Reads the world-space joints of every Move and Exchange (`motion_dump.py`), the retarget numbers
(`motion_retarget.py`), the Clip Data (Hits) and the Move sources (moves.py, mocap.py, library.py), and writes one
JSON report: per Move foot slide, joint limits and interpenetration, seams and dead stops, velocity and jerk spikes,
jitter, hit timing, idle breathing, plus each Mocap Clip's time map.

    python3 robot/build/review/motion_audit.py robot/build/probe/motion_audit
        (reads dump.json and retarget.json there, writes audit.json)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import exchanges as X  # noqa: E402
import library  # noqa: E402
import mocap  # noqa: E402
import moves  # noqa: E402

PACKAGE = os.path.join(HERE, "..", "..", "package", "v1")
FPS = 30
CONTACT_Z = 0.03           # a sole point this low touches the floor (heel and toe sit at 0.018 and 0.019 flat)
SKATE_M = 0.005            # slide per frame that reads (0.15 m/s)
STOP_MS = 0.12             # every tracked point slower than this: a dead stop
TRACKED = ("hips", "head", "wrist_l", "wrist_r", "ankle_l", "ankle_r")
END_BEAT = 15              # frames of a Clip's first and last beat (where a Mocap Clip blends into its Key Pose)
TORSO_R = 0.13             # torso capsule radius (M2000 chest about 0.26 m wide)


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def add(a, b):
    return [x + y for x, y in zip(a, b)]


def mul(a, k):
    return [x * k for x in a]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    return math.sqrt(dot(a, a))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(a):
    n = norm(a)
    return [x / n for x in a] if n > 1e-9 else [0.0, 0.0, 0.0]


def angle(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(unit(a), unit(b))))))


def mid(a, b):
    return mul(add(a, b), 0.5)


def seg_dist(p, a, b):
    ab, ap = sub(b, a), sub(p, a)
    t = max(0.0, min(1.0, dot(ap, ab) / max(dot(ab, ab), 1e-12)))
    return norm(sub(p, add(a, mul(ab, t))))


def point(e, name):
    """A named body point of one dump frame (Clip Data names and a few more)."""
    if name in e:
        return e[name]
    if name == "head":
        return mid(e["head"], e["head_top"])
    if name == "chest":
        return mid(e["chest"], e["neck"])
    if name in ("hand_l", "hand_r"):
        return mid(e["wrist" + name[-2:]], e["hand_tip" + name[-2:]])
    if name in ("foot_l", "foot_r"):
        return mid(e["heel" + name[-2:]], e["toe" + name[-2:]])
    raise KeyError(name)


def series(seq, name):
    return [point(e, name) for e in seq]


def deriv(xs, k=1):
    for _ in range(k):
        xs = [mul(sub(b, a), FPS) for a, b in zip(xs, xs[1:])]
    return xs


def r(x, n=3):
    return round(x, n)


# ---------- Q1 foot slide ----------

def foot_slide(seq):
    out = {}
    for s in ("_l", "_r"):
        slide, skate, contact, worst, skate_ends, spin = 0.0, 0, 0, (0.0, 0), 0, 0
        for f in range(1, len(seq)):
            moved = []
            for p in ("heel" + s, "toe" + s):
                a, b = seq[f - 1][p], seq[f][p]
                if a[2] < CONTACT_Z and b[2] < CONTACT_Z:
                    moved.append(math.hypot(b[0] - a[0], b[1] - a[1]))
            if not moved:
                continue
            contact += 1
            m = min(moved)          # a pivot on the heel or toe keeps one point still: only the smaller counts
            slide += m
            skate += m > SKATE_M
            if m > SKATE_M and (f <= END_BEAT or f >= len(seq) - 1 - END_BEAT):
                skate_ends += 1
            a, b = seq[f - 1]["ankle" + s], seq[f]["ankle" + s]
            if m > SKATE_M and math.hypot(b[0] - a[0], b[1] - a[1]) < 0.002:
                spin += 1           # the ankle holds, the sole turns about it: a pivot on the wrong point
            worst = max(worst, (m, f))
        out["foot" + s] = {"contact_frames": contact, "slide_cm": r(100 * slide, 1), "skate_frames": skate,
                           "skate_frames_in_end_beats": skate_ends, "skate_frames_ankle_still": spin,
                           "worst_cm_per_frame": [r(100 * worst[0], 2), worst[1]]}
    out["slide_cm"] = r(out["foot_l"]["slide_cm"] + out["foot_r"]["slide_cm"], 1)
    out["skate_frames"] = out["foot_l"]["skate_frames"] + out["foot_r"]["skate_frames"]
    for k in ("skate_frames_in_end_beats", "skate_frames_ankle_still"):
        out[k] = out["foot_l"][k] + out["foot_r"][k]
    out["worst_cm_per_frame"] = max(out["foot_l"]["worst_cm_per_frame"], out["foot_r"]["worst_cm_per_frame"])
    # glide: a foot that travels while it barely leaves the floor (sole lower than 5 cm), a shuffle not a step
    glide = 0.0
    for s in ("_l", "_r"):
        for f in range(1, len(seq)):
            a, b = mid(seq[f - 1]["heel" + s], seq[f - 1]["toe" + s]), mid(seq[f]["heel" + s], seq[f]["toe" + s])
            low = min(seq[f]["heel" + s][2], seq[f]["toe" + s][2])
            if CONTACT_Z <= low < 0.05:
                glide += math.hypot(b[0] - a[0], b[1] - a[1])
    out["low_glide_cm"] = r(100 * glide, 1)
    return out


# ---------- Q4 joint limits, interpenetration ----------

def limbs(seq):
    out = {"knee_straight_frames": 0, "knee_backward_frames": 0, "elbow_straight_frames": 0,
           "elbow_flip_deg": [0.0, 0], "wrist_in_torso_frames": 0, "elbow_in_torso_frames": 0,
           "knees_touch_frames": 0, "feet_cross_frames": 0, "head_twist_deg": [0.0, 0], "knee_flex_max_deg": 0.0,
           "ik_overreach_cm": [0.0, 0, ""]}
    prev_n = {}
    for f, e in enumerate(seq):
        for s in ("_l", "_r"):
            hip, knee, ankle = e["hip" + s], e["knee" + s], e["ankle" + s]
            flex = angle(sub(knee, hip), sub(ankle, knee))
            out["knee_flex_max_deg"] = max(out["knee_flex_max_deg"], r(flex, 1))
            out["knee_straight_frames"] += flex < 3.0
            line = unit(sub(ankle, hip))
            off = sub(sub(knee, hip), mul(line, dot(sub(knee, hip), line)))
            fwd = sub(e["toe" + s], e["heel" + s])
            fwd[2] = 0.0
            if flex > 10.0 and dot(unit(off), unit(fwd)) < -0.3:
                out["knee_backward_frames"] += 1
            sh, el, wr = e["shoulder" + s], e["elbow" + s], e["wrist" + s]
            eflex = angle(sub(el, sh), sub(wr, el))
            out["elbow_straight_frames"] += eflex < 3.0
            n = unit(cross(sub(el, sh), sub(wr, el)))
            if eflex > 20.0 and s in prev_n:
                d = angle(n, prev_n[s])
                if d > out["elbow_flip_deg"][0]:
                    out["elbow_flip_deg"] = [r(d, 1), f]
            prev_n[s] = n if eflex > 20.0 else prev_n.get(s, n)
            if seg_dist(wr, e["hips"], e["neck"]) < TORSO_R:
                out["wrist_in_torso_frames"] += 1
            if seg_dist(el, e["hips"], e["neck"]) < TORSO_R * 0.8:
                out["elbow_in_torso_frames"] += 1
            for tip, tgt, chain in (("wrist", "hand_ik", "arm"), ("ankle", "foot_ik", "leg")):
                gap = norm(sub(e[tgt + s], e[tip + s]))
                if gap > out["ik_overreach_cm"][0] / 100:
                    out["ik_overreach_cm"] = [r(100 * gap, 1), f, chain + s]
        out["knees_touch_frames"] += norm(sub(e["knee_l"], e["knee_r"])) < 0.14
        side = unit(sub(e["hip_l"], e["hip_r"]))
        if dot(sub(e["ankle_l"], e["ankle_r"]), side) < 0.02:
            out["feet_cross_frames"] += 1
        hf, cf = e["ax_head"][1], e["ax_chest"][1]       # bone z: the face side (-Y at rest, bones point up)
        tw = angle([hf[0], hf[1], 0.0], [cf[0], cf[1], 0.0])
        if tw > out["head_twist_deg"][0]:
            out["head_twist_deg"] = [r(tw, 1), f]
    return out


# ---------- Q5 seams, stops, spikes, jitter ----------

def body_speed(seq):
    """Per frame (from 1) the speed in m/s of each tracked point."""
    sp = {p: [norm(v) for v in deriv(series(seq, p))] for p in TRACKED}
    return [{p: sp[p][f] for p in TRACKED} for f in range(len(seq) - 1)]


def dead_stops(sp, skip=()):
    """Runs of frames where every tracked point is slower than STOP_MS, not counting the ends or `skip` frames
    (hit-stop holds)."""
    still = [max(s.values()) < STOP_MS for s in sp]
    runs, f = [], 0
    while f < len(still):
        if still[f]:
            g = f
            while g < len(still) and still[g]:
                g += 1
            if f > 0 and g < len(still) and not any(f <= k <= g for k in skip):
                runs.append((f, g - f))
            f = g
        else:
            f += 1
    return runs


def kinematics(seq, hit_frames):
    out = {}
    for p in ("hips", "head", "wrist_l", "wrist_r", "ankle_l", "ankle_r"):
        x = series(seq, p)
        v, a, j = deriv(x), deriv(x, 2), deriv(x, 3)
        am = max(range(len(a)), key=lambda f: norm(a[f]))
        jm = max(range(len(j)), key=lambda f: norm(j[f]))
        # jitter: what a 5-frame moving average takes away, RMS in mm
        sm = [mul([sum(x[k][i] for k in range(f - 2, f + 3)) for i in range(3)], 0.2) for f in range(2, len(x) - 2)]
        res = [norm(sub(x[f + 2], sm[f])) for f in range(len(sm))]
        zig = sum(1 for f in range(1, len(a)) if dot(a[f], a[f - 1]) < 0 and norm(a[f]) > 5 and norm(a[f - 1]) > 5)
        out[p] = {"v_max": r(max(norm(q) for q in v), 2), "a_max": [r(norm(a[am]), 1), am + 1],
                  "frames_over_3g": [f + 1 for f in range(len(a)) if norm(a[f]) > 3 * 9.81],
                  "jerk_max": [r(norm(j[jm]), 0), jm + 2], "jitter_mm": r(1000 * math.sqrt(sum(q * q for q in res) /
                                                                                         len(res)), 2),
                  "accel_reversals": zig}
    sp = body_speed(seq)
    skip = set()
    for h in hit_frames:
        skip.update(range(h - 1, h + 6))
    stops = dead_stops(sp, skip)
    total = [sum(s.values()) / len(s) for s in sp]
    head = next((f for f, t in enumerate(total) if t > STOP_MS), len(total))
    tail = next((f for f, t in enumerate(reversed(total)) if t > STOP_MS), len(total))
    out["dead_stops"] = {"count": len(stops), "frames": sum(n for _, n in stops),
                         "per_10s": r(10 * len(stops) / (len(seq) / FPS), 1), "at": [f for f, _ in stops][:12]}
    out["end_freeze_frames"] = {"head": head, "tail": tail}
    out["boundary_speed_ms"] = {"first": r(total[0], 3), "last": r(total[-1], 3)}
    return out


def synchrony(seq):
    """Lag in frames at which the wrist speed best follows the hips speed (0: they start and stop together)."""
    hs = [norm(v) for v in deriv(series(seq, "hips"))]
    out = {}
    for s in ("_l", "_r"):
        ws = [norm(v) for v in deriv(series(seq, "wrist" + s))]
        best = max(range(-6, 7), key=lambda L: _corr(hs, ws, L))
        out["wrist" + s] = {"lag": best, "corr_at_0": r(_corr(hs, ws, 0), 2)}
    return out


def _corr(a, b, lag):
    pairs = [(a[f], b[f + lag]) for f in range(len(a)) if 0 <= f + lag < len(b)]
    if len(pairs) < 5:
        return -1.0
    ma, mb = sum(p for p, _ in pairs) / len(pairs), sum(q for _, q in pairs) / len(pairs)
    sa = math.sqrt(sum((p - ma) ** 2 for p, _ in pairs))
    sb = math.sqrt(sum((q - mb) ** 2 for _, q in pairs))
    return sum((p - ma) * (q - mb) for p, q in pairs) / (sa * sb) if sa and sb else 0.0


def loop_seam(seq):
    """An Idle Clip loops last frame -> first: the step there against the median step, per point (mm)."""
    out = {}
    for p in ("head", "hips", "wrist_l", "wrist_r"):
        x = series(seq, p)
        steps = sorted(norm(sub(b, a)) for a, b in zip(x, x[1:]))
        out[p] = {"seam_mm": r(1000 * norm(sub(x[0], x[-1])), 2), "median_step_mm": r(1000 * steps[len(steps) // 2], 2),
                  "vel_jump_ms": r(norm(sub(mul(sub(x[1], x[0]), FPS), mul(sub(x[-1], x[-2]), FPS))), 3)}
    return out


# ---------- Q6 hits ----------

def hit_timing(seq, hits):
    out = []
    for h in hits:
        limb, f = h["limb"], h["f"]
        if limb == "head" and not h.get("target"):
            continue                                      # the Android taking a hit: a reaction, not a strike
        tgt = h.get("target")
        x = series(seq, limb)
        sp = [0.0] + [norm(v) for v in deriv(x)]
        lo, hi = max(0, f - 12), min(len(seq) - 1, f + 12)
        if tgt == "floor":
            meas = [x[k][2] for k in range(len(seq))]
            kind = "lowest"
        elif tgt:
            meas = [norm(sub(x[k], point(seq[k], tgt))) for k in range(len(seq))]
            kind = "closest"
        else:
            base = "shoulder" + limb[-2:] if limb.startswith("hand") else "hip" + limb[-2:] if \
                limb.startswith("foot") else None
            if base and not (limb.startswith("foot") and x[f][2] < 0.1):
                meas = [-norm(sub(x[k], seq[k][base])) for k in range(len(seq))]     # most extended
                kind = "extended"
            else:
                meas = None                                                         # a stomp: touch-down
                kind = "touchdown"
        if meas is None or (tgt == "floor" and limb.startswith("foot")):
            kind = "touchdown"
            down = [k for k in range(lo + 1, hi + 1) if x[k - 1][2] > 0.05 and x[k][2] <= 0.05] or [f]
            best = min(down, key=lambda k: abs(k - f))
        else:
            best = min(range(lo, hi + 1), key=lambda k: meas[k])
        # the build's own contact rule for a solo punch (mocap.py): the fist furthest forward (-Y) from the hips
        fwd_best = min(range(lo, hi + 1), key=lambda k: x[k][1] - seq[k]["hips"][1]) if (
            not tgt and limb.startswith("hand")) else None
        peak = max(range(lo, f + 1), key=lambda k: sp[k])
        onset = peak
        while onset > lo and sp[onset - 1] > 0.25 * sp[peak]:
            onset -= 1
        hold = 0
        while f + hold + 1 < len(seq) and sp[f + hold + 1] < 0.05:
            hold += 1
        settle = f + hold + 1
        while settle < hi and sp[settle] > 0.25 * sp[peak]:
            settle += 1
        d = sub(x[f], x[onset])
        wind = 0.0
        for k in range(max(0, onset - 15), onset + 1):
            wind = max(wind, -dot(sub(x[k], x[max(0, onset - 15)]), unit(d)))
        gap = None
        if tgt and tgt != "floor":
            gap = r(meas[f] - X.RADIUS.get(limb, 0.08) - X.RADIUS.get(tgt, 0.1), 3)
        out.append({"f": f, "limb": limb, "target": tgt, "kind": kind, "best_f": best, "offset_frames": best - f,
                    "forward_offset_frames": None if fwd_best is None else fwd_best - f,
                    "contact_gap_m": gap, "speed_at_hit_ms": r(sp[f], 2), "peak_speed_ms": r(sp[peak], 2),
                    "peak_before_hit_frames": f - peak, "strike_frames": f - onset, "windup_cm": r(100 * wind, 1),
                    "hold_frames": hold, "settle_frames": settle - f - hold - 1})
    return out


# ---------- Q7 idle ----------

def breathing(seq):
    """Harmonics of the loop (1 = one cycle per Clip) for the neck height and the head, mm."""
    n = len(seq) - 1                                   # the last frame repeats the first
    out = {}
    for p, axis in (("neck", 2), ("head", 2), ("wrist_l", 2), ("hips", 2), ("head", 0)):
        x = [e[p][axis] for e in seq[:n]]
        m = sum(x) / n
        amps = []
        for k in range(1, 7):
            c = sum((v - m) * math.cos(2 * math.pi * k * i / n) for i, v in enumerate(x))
            s_ = sum((v - m) * math.sin(2 * math.pi * k * i / n) for i, v in enumerate(x))
            amps.append(r(2000 * math.hypot(c, s_) / n, 2))
        out["%s_%s" % (p, "xyz"[axis])] = {"range_mm": r(1000 * (max(x) - min(x)), 1), "harmonic_amp_mm": amps}
    out["cycle_s"] = r(n / FPS, 2)
    return out


# ---------- Q3 sources, time maps ----------

def composition():
    out = {}
    fpb = moves.frames_per_beat()
    for name, m in library.LIBRARY.items():
        n = moves.move_frames(m)
        if library.is_mocap(m):
            clip = mocap.CLIPS[name]
            w = [mocap.key_weight(clip, f) for f in range(n)]
            cap = [max(0.0, 1.0 - a - b) for a, b in w]
            warp = mocap.warp(clip)
            rate = [b - a for a, b in zip(warp, warp[1:])]
            seg = []
            for (b0, s0), (b1, s1) in zip(clip.anchors, clip.anchors[1:]):
                seg.append(r((s1 - s0) / ((b1 - b0) * fpb), 2))
            jumps = [r(b / a, 2) for a, b in zip(seg, seg[1:]) if a]
            out[name] = {"source": "mocap", "fbx": os.path.basename(clip.fbx),
                         "capture_weight_mean": r(sum(cap) / n, 2),
                         "frames_pure_capture": sum(1 for c in cap if c >= 0.999),
                         "frames_blended_to_key_pose": sum(1 for c in cap if c < 0.999), "frames": n,
                         "anchor_speed_x": seg, "speed_ratio_at_anchors": jumps,
                         "playback_speed_x": {"min": r(min(rate), 2), "max": r(max(rate), 2),
                                              "mean": r(sum(rate) / len(rate), 2)},
                         "source_frames_used": [r(warp[0], 1), r(warp[-1], 1)]}
        else:
            kind = "track_on_key_pose" if m.track else "waves_on_key_pose" if m.waves else "key_table"
            keys = len(m.keys)
            out[name] = {"source": kind, "keys": keys, "keys_per_beat": r(keys / m.beats, 2), "frames": n,
                         "track": m.track[0] if m.track else None,
                         "weight_layers": "hit-stop, recoil, dip, ballistic, fall limit" +
                         ("" if m.idle else ", spring (6 cm / 10 deg cap)") + (", seeded" if m.seed else "")}
    for name, ex in X.EXCHANGES.items():
        out[name] = {"source": "key_table (exchange)", "keys": len(ex.android.keys),
                     "keys_per_beat": r(len(ex.android.keys) / ex.android.beats, 2),
                     "frames": moves.move_frames(ex.android), "giant_keys": len(ex.giant.keys)}
    return out


def speed_at_keys(dump):
    """Key-table Moves (solo, not idle): mean speed of the tracked points on the key frames against the Clip's mean
    (hit-stop holds left out). 1 means keys pass at average speed; near 0 means the whole body stops on every key."""
    out = {}
    for name, m in list(moves.MOVES.items()) + [(n, e.android) for n, e in X.EXCHANGES.items()]:
        if m.idle or not m.keys:
            continue
        sp = body_speed(dump["moves"][name]["frames"])
        mean = [sum(s.values()) / len(s) for s in sp]
        hits = {h["f"] for h in moves.hit_frames(m)}
        kf = [int(round(k)) for k in moves._key_frames(m, moves.BPM, moves.FPS)]
        inner = [f for f in kf if 0 < f < len(mean) and not any(h <= f <= h + 5 for h in hits)]
        if not inner:
            continue
        avg = sum(mean) / len(mean)
        out[name] = {"keys_inner": len(inner), "speed_ratio_at_keys": r(sum(mean[f - 1] for f in inner) /
                                                                         len(inner) / avg, 2)}
    vals = [v["speed_ratio_at_keys"] for v in out.values()]
    out["_median"] = sorted(vals)[len(vals) // 2]
    return out


def key_stops():
    """Key-table Moves: every key is a zero-velocity point under smoothstep (ease 'in' and 'out' keep speed on
    one side). Share of keys that stop every channel."""
    out = {}
    for name, m in list(moves.MOVES.items()) + [(n, e.android) for n, e in X.EXCHANGES.items()]:
        if not m.keys:
            continue
        smooth = sum(1 for k in m.keys if k.ease == "smooth")
        out[name] = {"keys": len(m.keys), "smooth_keys": smooth, "eased_in_or_out": len(m.keys) - smooth}
    return out


# ---------- Clip Data ----------

def clip_hits(move):
    angle = "duel_wide" if move in X.EXCHANGES else "side"
    with open(os.path.join(PACKAGE, "clip_data", "%s__%s.json" % (move, angle))) as fh:
        return json.load(fh)["hits"]


def unproject(cam, pt):
    """World point of a Clip Data [x, y, depth] (x, y from the top left, depth planar in metres)."""
    w, x, y, z = cam["rotation"]
    tw = cam["sensor_width"] / 2 / cam["focal_length"]
    th = tw * 1080 / 1920
    d = pt[2]
    lx, ly, lz = (pt[0] - 0.5) * 2 * tw * d, (0.5 - pt[1]) * 2 * th * d, -d
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
         [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
         [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]
    loc = cam["location"]
    return [loc[i] + R[i][0] * lx + R[i][1] * ly + R[i][2] * lz for i in range(3)]


def clip_data_check(dump):
    """The Clip Data unprojected to world against the dump, over all solo Moves: front vs side agreement of the head
    point (mm), and the spread of the distance between each Clip Data point and the dump's point on the same rigid
    part (head, left hand; mm). The points sit a few cm apart on the part, so a constant distance (spread near 0)
    means the dump moves exactly as the renders."""
    cams = {}
    for a in ("front", "side"):
        with open(os.path.join(PACKAGE, "camera", a + ".json")) as fh:
            cams[a] = json.load(fh)["frames"]
    worst_ang, dist = 0.0, {"head": [], "hand_l": []}
    for name in library.LIBRARY:
        cd = {}
        for a in ("front", "side"):
            with open(os.path.join(PACKAGE, "clip_data", "%s__%s.json" % (name, a))) as fh:
                cd[a] = json.load(fh)["frames"]
        seq = dump["moves"][name]["frames"]
        for f, (fa, fb) in enumerate(zip(cd["front"], cd["side"])):
            pa, pb = unproject(cams["front"][f], fa["head"]), unproject(cams["side"][f], fb["head"])
            worst_ang = max(worst_ang, norm(sub(pa, pb)))
            for p in dist:
                dist[p].append(norm(sub(unproject(cams["front"][f], fa[p]), point(seq[f], p))))
    out = {"head_front_vs_side_mm": r(1000 * worst_ang, 1)}
    for p, ds in dist.items():
        out[p + "_offset_mm"] = [r(1000 * min(ds), 1), r(1000 * max(ds), 1)]
    return out


def main():
    d = sys.argv[1]
    with open(os.path.join(d, "dump.json")) as fh:
        dump = json.load(fh)
    rt_path = os.path.join(d, "retarget.json")
    report = {"composition": composition(), "key_eases": key_stops(), "moves": {}}
    if os.path.isfile(rt_path):
        with open(rt_path) as fh:
            report["retarget"] = json.load(fh)
    report["clip_data_check"] = clip_data_check(dump)
    report["speed_at_keys"] = speed_at_keys(dump)
    for name, mv in dump["moves"].items():
        seq = mv["frames"]
        hits = clip_hits(name)
        idle = (X.EXCHANGES[name].idle if name in X.EXCHANGES else library.LIBRARY[name].idle)
        entry = {"source": mv["source"], "frames": len(seq), "feet": foot_slide(seq), "limbs": limbs(seq),
                 "kinematics": kinematics(seq, sorted({h["f"] for h in hits})), "synchrony": synchrony(seq),
                 "hits": hit_timing(seq, hits)}
        if idle:
            entry["loop_seam"] = loop_seam(seq)
            entry["breathing"] = breathing(seq)
        report["moves"][name] = entry
    with open(os.path.join(d, "audit.json"), "w") as fh:
        json.dump(report, fh, indent=1)
    print("wrote", os.path.join(d, "audit.json"))


main()
