"""Re-bake only the Mocap Clips (mocap.py, retarget.py) into a copy of robot.blend and dump their joints for
mocap_audit.py, without the full build (#33). Headless Blender.

    $B -b robot/build/robot.blend -P robot/build/review/mocap_rebake.py -- robot/build/probe/motion2 [clip ...]
        (writes robot_mocap.blend and dump.json there)
"""
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import build_robot as br  # noqa: E402
import mocap  # noqa: E402
import motion_dump  # noqa: E402
import retarget  # noqa: E402


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out, names = args[0], args[1:] or list(mocap.CLIPS)
    os.makedirs(out, exist_ok=True)
    arm = br._arm()
    for clip in sorted(mocap.CLIPS.values(), key=lambda c: c.name != mocap.IDLE.get(c.key_in)):
        if clip.name in names or clip.name == mocap.IDLE.get(clip.key_in):
            retarget.bake(arm, clip)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "robot_mocap.blend")))
    dump = motion_dump.dump_moves(names)
    with open(os.path.join(out, "dump.json"), "w") as fh:
        json.dump(dump, fh, separators=(",", ":"))
    print("DONE", out)


main()
