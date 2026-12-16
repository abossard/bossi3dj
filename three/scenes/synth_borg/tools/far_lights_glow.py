"""The street glow of far.js (materials.py:591-608) in numbers.

    .venv/bin/python three/scenes/synth_borg/tools/far_lights_glow.py DIR
DIR holds glow0-<pose>.lin.f32 and glow100-<pose>.lin.f32 (tools/far_lights_page.mjs, ?glow=0 and ?glow=100, ?far_probe=1)
for the poses street and roof. Prints for each pose the pixels where the glow (x 100) adds more than 0.01 and more than 1
linear radiance, and its largest value at scale 1.
"""
import json
import sys
from pathlib import Path

import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722])


def main():
    d = Path(sys.argv[1])
    out = {}
    for p in ("street", "roof"):
        a, b = (np.fromfile(d / f"{t}-{p}.lin.f32", np.float32).reshape(1080, 1920, 4)[..., :3] @ LUMA for t in ("glow100", "glow0"))
        g = a - b
        out[p] = {"pixels_over_0.01": int((g > 0.01).sum()), "pixels_over_1": int((g > 1).sum()), "largest_at_scale_1": round(float(g.max()) / 100, 4),
                  "frame_median": round(float(np.median(b)), 4)}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
