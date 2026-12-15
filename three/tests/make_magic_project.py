#!/usr/bin/env python3
"""Generate three/tests/magic/three_test.magic using magic/magicproj.py."""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "magic"))
import magicproj as mp  # noqa: E402

DEFAULT_OUT = os.path.join(ROOT, "three", "tests", "magic", "three_test.magic")
DEFAULT_INPUT_SERVER = "THREE_TEST - three-host"
DEFAULT_OUTPUT_SERVER = "THREE_MAGIC_OUT"


def build_three_test(out_path=DEFAULT_OUT, input_server=DEFAULT_INPUT_SERVER, output_server=DEFAULT_OUTPUT_SERVER,
                     size=(1920, 1080), fps=60):
    b = mp.Builder(syphon=output_server, size=size, fps=fps)
    scene = b.scene("ThreeTest")
    sy = scene.node("SyphonClient", {"Server": input_server})
    scene.output(sy)
    root = b.build()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    mp.write(out_path, root)
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--server", default=DEFAULT_INPUT_SERVER, help="SyphonClient Server param (<name> - <app>)")
    ap.add_argument("--output-server", default=DEFAULT_OUTPUT_SERVER)
    ap.add_argument("--fps", type=int, default=60)
    a = ap.parse_args()
    out = build_three_test(a.out, input_server=a.server, output_server=a.output_server, fps=a.fps)
    print(f"wrote {out} (SyphonClient={a.server!r}, output={a.output_server!r}, 1920x1080@{a.fps})")


if __name__ == "__main__":
    main()
