"""Control for the GenMM test (docs/port/robot-motion-genmm-test.md): pass an unmodified source BVH through GenMM's
own reader and writer, with no synthesis. Writes <out_dir>/syn.bvh (the source on GenMM's 24-joint Mixamo skeleton)
and syn.bvh.contact.npy (GenMM's contact labels, computed as a generation run computes them), so that GenMM's
fix_contact.py can run on the raw source exactly as --post_precess runs it on a generated clip.

Run with GenMM's venv python from the GenMM checkout (it imports GenMM's dataset package):
    cd robot/build/probe/genmm && .venv/bin/python <repo>/robot/build/review/genmm_source.py <in.bvh> <out_dir>
"""
import os
import sys

sys.path.insert(0, os.getcwd())
from dataset.bvh_motion import BVHMotion  # noqa: E402

src, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
m = BVHMotion(src, skeleton_name="mixamo", repr="repr6d", use_velo=True, keep_up_pos=True, up_axis="Y_UP",
              padding_last=False, requires_contact=True, joint_reduction=False)
m.write(os.path.join(out, "syn.bvh"), m.sample())
print("WROTE", out)
