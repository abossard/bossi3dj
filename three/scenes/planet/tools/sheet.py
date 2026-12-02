"""Contact sheet and luma numbers for one concept's captured states.

.venv/bin/python three/scenes/planet/tools/sheet.py <capture dir> <state,...> <out.png>
Row 1: the states in colour, row 2: the same in luma (Rec. 709), 480x270 tiles.
Prints one JSON line per state: luma mean, p5, p50, p95, share of pixels under
0.02 (black floor) and over 0.98 (clipped), and the additive-mix clip share
(pixels over 0.98 after adding a mid-grey 0.35 second source).
"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw

src, states, out = sys.argv[1], sys.argv[2].split(","), sys.argv[3]
TW, TH = 480, 270
sheet = Image.new("RGB", (TW * len(states), TH * 2), "black")
draw = ImageDraw.Draw(sheet)
for i, s in enumerate(states):
    img = Image.open(f"{src}/{s}.png").convert("RGB")
    rgb = np.asarray(img).astype(np.float32) / 255
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    print(json.dumps({
        "state": s, "mean": round(float(luma.mean()), 3),
        "p5": round(float(np.percentile(luma, 5)), 3), "p50": round(float(np.percentile(luma, 50)), 3),
        "p95": round(float(np.percentile(luma, 95)), 3),
        "black": round(float((luma < 0.02).mean()), 3), "clip": round(float((luma > 0.98).mean()), 4),
        "add_clip": round(float((luma + 0.35 > 0.98).mean()), 3),
    }))
    sheet.paste(img.resize((TW, TH), Image.LANCZOS), (i * TW, 0))
    grey = Image.fromarray((luma * 255).clip(0, 255).astype(np.uint8)).convert("RGB")
    sheet.paste(grey.resize((TW, TH), Image.LANCZOS), (i * TW, TH))
    draw.text((i * TW + 6, 4), s, fill=(255, 255, 0))
sheet.save(out)
