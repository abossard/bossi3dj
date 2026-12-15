"""Black areas of the kit scene: missing geometry, culled faces, or unlit geometry. Numbers only.

    .venv/bin/python three/scenes/synth_borg/tools/kit_scene_coverage.py --out DIR [--owner NAME]

One GPU job (tools/gpu_lock.py, it takes the lock itself). Three stills of each pose with borg_page.mjs
(headless Chrome, ?still=1&t=2&seed=7&sway=0), each into its own folder of DIR:
  lit/    the scene as it is (the moon is its only light);
  flat1/  ?flat=1: every shell pixel a flat grey (emission 0.5), front faces only, as the scene draws them;
  flat2/  ?flat=2: the same with both faces drawn.
Per pose, shares of the frame (luminance on 0..255, Rec. 709; black is under 12, the bar of docs/synth-borg.md):
  black          black in lit;
  no_geometry    black in flat2: no triangle covers the pixel (sky, space, or a hole in the form);
  culled         black in flat1, covered in flat2: only back faces cover the pixel (a cut-out by winding);
  unlit          black in lit, covered in flat1: geometry is drawn, the moon does not light it.
Writes DIR/coverage.json and prints it.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
POSES = ["orbit", "high", "roof", "street"]
MODES = {"lit": "sway=0", "flat1": "sway=0&flat=1", "flat2": "sway=0&flat=2"}
BLACK = 12


def luminance(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) @ (0.2126, 0.7152, 0.0722)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--owner", default="borg-scene-2")
    a = ap.parse_args()
    if not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
        sys.exit(subprocess.call(["python3", os.path.join(ROOT, "tools/gpu_lock.py"), "run", "--owner", a.owner, "--",
                                  sys.executable] + sys.argv))
    out = os.path.abspath(a.out)
    for mode, query in MODES.items():
        os.makedirs(os.path.join(out, mode), exist_ok=True)
        with open(os.path.join(out, f"{mode}.txt"), "w") as log:
            code = subprocess.call(["node", "three/scenes/synth_borg/tools/borg_page.mjs", "--out",
                                    os.path.join(out, mode), "--query", query], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        if code:
            raise SystemExit(f"borg_page.mjs {query}: exit {code}, see {out}/{mode}.txt")
    report = {"black_bar": BLACK, "poses": {}}
    for pose in POSES:
        lit, f1, f2 = (luminance(os.path.join(out, m, f"{pose}.png")) < BLACK for m in MODES)
        state = {m: json.load(open(os.path.join(out, m, f"{pose}.json"))) for m in MODES}
        report["poses"][pose] = {
            "black": round(float(lit.mean()), 4),
            "no_geometry": round(float(f2.mean()), 4),
            "culled": round(float((f1 & ~f2).mean()), 4),
            "unlit": round(float((lit & ~f1).mean()), 4),
            "complete": {m: s["state"]["borg"]["complete"] for m, s in state.items()},
            "errors": {m: len(s["errors"]) for m, s in state.items()},
        }
    with open(os.path.join(out, "coverage.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    sys.exit(main())
