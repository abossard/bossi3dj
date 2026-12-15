"""Pixel numbers of frames: mean luminance, share of near-black pixels, and the mean difference of each pair in order.

    .venv/bin/python three/scenes/synth_borg/tools/pixel_check.py FRAME [FRAME ...]

Luminance is Rec. 709 on the 0..255 code values. Near-black is luminance under 12, the bar of docs/synth-borg.md.
"""
import json
import sys

import numpy as np
from PIL import Image

NEAR_BLACK = 12


def luminance(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) @ (0.2126, 0.7152, 0.0722)


def report(paths):
    frames = [luminance(p) for p in paths]
    return {
        "frames": [{"frame": p, "mean": round(float(f.mean()), 3), "near_black": round(float((f < NEAR_BLACK).mean()), 4)}
                   for p, f in zip(paths, frames)],
        "pairs": [{"a": a, "b": b, "mean_difference": round(float(np.abs(x - y).mean()), 3)}
                  for a, b, x, y in zip(paths, paths[1:], frames, frames[1:])],
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(json.dumps(report(sys.argv[1:]), indent=1))
