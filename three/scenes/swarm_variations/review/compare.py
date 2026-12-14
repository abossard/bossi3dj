"""Compare the same cues and check the edges before a Swarm export."""
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


root = Path("studio/local/films")
label = sys.argv[1]
target = root/"compare"/label
target.mkdir(parents=True, exist_ok=True)
scenes = ["armillary", "magnetar", "roche", "superbloom"]
full = []
details = []
for scene in scenes:
    base = root/scene/label
    for image in sorted(base.glob("frame-*.png")):
        number = int(image.stem.split("-")[1])
        with Image.open(image) as source:
            samples = np.asarray(source.convert("L"))
        height, width = samples.shape
        edge = np.concatenate((samples[:height//100], samples[-height//100:]))
        profile = (edge > 60).reshape((len(edge), 48, width//48)).mean(axis=(0, 2))
        if profile.max() > .024:
            print(scene, number/60, "border", round(float(profile.max()), 4))
        if number in [0, 405, 503, 614]:
            full.append(image)
        if width != 3840:
            continue
        if number not in [0, 405, 467, 503, 614]:
            continue
        x, y = {
            "armillary": [(.48,.49),(.32,.45),(.4,.38),(.5,.51),(.47,.54)],
            "magnetar": [(.36,.36),(.526,.224),(.56,.41),(.69,.254),(.614,.39)],
            "roche": [(.37,.52),(.572,.45),(.576,.48),(.557,.48),(.689,.44)],
            "superbloom": [(.368,.4),(.5,.52),(.426,.367),(.5,0),(.5,0)]
        }[scene][[0,405,467,503,614].index(number)]
        left = round(x*width) - 240
        top = max(0, round(y*height)-135)
        if y == 0:
            left = int(samples[:165].reshape((165,48,80)).mean(axis=(0,2)).argmax())*80-200
        details.append(f"{image}[480x270+{left}+{top}]")
    print(scene, len(list(base.glob("frame-*.png"))), "samples")

for images, name, columns in ((full, "sheet", 4), (details, "native", 5)):
    if images:
        subprocess.run(["magick", "montage", *images, "-tile", f"{columns}x", "-geometry", "480x270+2+2",
                        "-background", "#171a20", "-sampling-factor", "4:4:4", "-quality", "97",
                        target/(name + ".jpg")], check=True)
if full:
    subprocess.run(["magick", target/"sheet.jpg", "-colorspace", "Gray", "-depth", "8",
                    target/"value.png"], check=True)
