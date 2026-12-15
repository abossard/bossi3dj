"""Screening candidates of the film pool: dark frames with many lights, one frame per shot.

    .venv/bin/python three/scenes/synth_borg/tools/reference_pool_pick.py SERIES... > LIST

Keeps a pool frame when its median luminance is under 70 of 255 and it has 10 or more bright blobs (as reference_stats.measure, at 320 px),
and its 64 px grey copy correlates under 0.9 with the frame kept before it in the same series. Prints the paths, one per line.
"""
import sys

import numpy as np
from PIL import Image

import reference_stats as stats

for name in sys.argv[1:]:
    last = None
    for path in sorted((stats.ARTIFACTS / "film-pool" / name).glob("*.jpg")):
        image = Image.open(path).convert("RGB")
        rgb = np.asarray(image, dtype=np.float64)
        peak = rgb.max(axis=2)
        lum = rgb @ (0.2126, 0.7152, 0.0722)
        if np.percentile(lum, 50) >= 70 or len(stats.blobs(peak >= max(np.percentile(peak, 99), stats.BRIGHT_FLOOR))) < 10:
            continue
        small = np.asarray(image.convert("L").resize((64, 27)), dtype=np.float64).ravel()
        if last is not None and np.corrcoef(small, last)[0, 1] >= 0.9:
            continue
        last = small
        print(path)
