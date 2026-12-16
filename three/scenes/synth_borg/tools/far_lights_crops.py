"""Crops of the bright cluster of far-lights frames for the judge: a native 480 x 480 crop round the median of the
brightest 10 % of pixels, and the 240 x 240 middle of it at 2 x (nearest).

    .venv/bin/python three/scenes/synth_borg/tools/far_lights_crops.py OUT FRAME.png ...
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for p in map(Path, sys.argv[2:]):
        im = Image.open(p).convert("RGB")
        lum = np.asarray(im, float).mean(2)
        ys, xs = np.nonzero(lum > np.percentile(lum, 90))
        cy = int(np.clip(np.median(ys), 240, im.height - 240))
        cx = int(np.clip(np.median(xs), 240, im.width - 240))
        crop = im.crop((cx - 240, cy - 240, cx + 240, cy + 240))
        crop.save(out / f"{p.stem}-crop.png")
        crop.crop((120, 120, 360, 360)).resize((480, 480), Image.NEAREST).save(out / f"{p.stem}-crop2x.png")
        print(p.stem, "centre", cx, cy)


if __name__ == "__main__":
    main()
