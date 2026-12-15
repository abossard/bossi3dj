"""Contact sheets of BVH clips for a shot-reviewer round (GenMM test, docs/port/robot-motion-genmm-test.md).

One PNG per clip: 12 evenly spaced frames as 480 px tiles (4 x 3), a stick figure of the 24 Mixamo joints in a fixed
3/4 view (yaw 30 deg) with the clip's own fixed framing, the floor line, and heel and toe points drawn red on frames
where that foot skates (the audit's rule: sole below 3 cm sliding more than 5 mm).
Needs matplotlib (GenMM's venv has it):

    robot/build/probe/genmm/.venv/bin/python robot/build/review/bvh_sheet.py <out_dir> <name>=<clip.bvh>=<source.bvh> ...
(the floor is the source's lowest sole point, as in bvh_audit.py)
"""
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bvh_audit as B  # noqa: E402

BONES = [("Hips", "Spine"), ("Spine", "Spine1"), ("Spine1", "Spine2"), ("Spine2", "Neck"), ("Neck", "Head")] + [
    (s + a, s + b) for s in ("Left", "Right") for a, b in (
        ("Shoulder", "Arm"), ("Arm", "ForeArm"), ("ForeArm", "Hand"), ("UpLeg", "Leg"), ("Leg", "Foot"),
        ("Foot", "ToeBase"), ("ToeBase", "Toe_End"))] + [("Spine2", "LeftShoulder"), ("Spine2", "RightShoulder"),
                                                       ("Hips", "LeftUpLeg"), ("Hips", "RightUpLeg")]
YAW = math.radians(30)


def proj(p):
    return p[0] * math.cos(YAW) - p[1] * math.sin(YAW), p[2]


def skates(seq):
    out = set()
    for f in range(1, len(seq)):
        for s in ("_l", "_r"):
            moved = [math.hypot(seq[f][p + s][0] - seq[f - 1][p + s][0], seq[f][p + s][1] - seq[f - 1][p + s][1])
                     for p in ("heel", "toe") if seq[f - 1][p + s][2] < B.A["CONTACT_Z"] and seq[f][p + s][2] <
                     B.A["CONTACT_Z"]]
            if moved and min(moved) > B.A["SKATE_M"]:
                out.add((f, s))
    return out


def sheet(path, title, seq):
    sk = skates(seq)
    us = [proj(p)[0] for e in seq for p in e["joints"].values()]
    vs = [proj(p)[1] for e in seq for p in e["joints"].values()]
    cu, span = (min(us) + max(us)) / 2, max(max(us) - min(us), max(vs) - min(vs) + 0.1) / 2 + 0.1
    frames = [round(i * (len(seq) - 1) / 11) for i in range(12)]
    fig, axes = plt.subplots(3, 4, figsize=(19.2, 14.4), dpi=100)
    for ax, f in zip(axes.flat, frames):
        e = seq[f]
        for a, b in BONES:
            (x0, y0), (x1, y1) = proj(e["joints"][a]), proj(e["joints"][b])
            ax.plot([x0, x1], [y0, y1], color="#222222", lw=2.5)
        for s in ("_l", "_r"):
            for p in ("heel", "toe"):
                x, y = proj(e[p + s])
                ax.plot(x, y, "o", ms=6, color="#d01010" if (f, s) in sk else "#2060c0")
        ax.axhline(0.0, color="#888888", lw=1)
        ax.set_xlim(cu - span, cu + span)
        ax.set_ylim(-0.1, 2 * span - 0.1)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"{title}  f{f}", fontsize=13)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for arg in sys.argv[2:]:
        name, path, src = arg.split("=")
        seq = B.shift(B.load(path)[0], B.floor_of(B.load(src)[0]))
        sheet(os.path.join(out, name + ".png"), name, seq)
        print(os.path.join(out, name + ".png"))


if __name__ == "__main__":
    main()
