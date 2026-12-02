"""Two-slot mix check: one Planet frame against one frame of the other slot, as Magic mixes them.

.venv/bin/python three/scenes/planet/tools/mix.py <planet.png> <other.png> <out.png>
Writes a sheet of 480x270 tiles: planet, other, 50/50 crossfade, additive.
Prints the clip share (luma > 0.98) of crossfade and additive, and the hue
overlap: share of saturated planet pixels whose hue lies within 20 degrees of
the other frame's dominant saturated hue.
"""
import json, sys
import numpy as np
from PIL import Image

a_path, b_path, out = sys.argv[1:4]
A = np.asarray(Image.open(a_path).convert("RGB")).astype(np.float32) / 255
B = np.asarray(Image.open(b_path).convert("RGB").resize((A.shape[1], A.shape[0]))).astype(np.float32) / 255
W = np.array([0.2126, 0.7152, 0.0722], np.float32)
fade = (A + B) / 2
add = np.clip(A + B, 0, 1)


def hue_sat(x):
    mx, mn = x.max(2), x.min(2)
    c = mx - mn
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    h = np.where(mx == r, (g - b) / (c + 1e-6) % 6, np.where(mx == g, (b - r) / (c + 1e-6) + 2, (r - g) / (c + 1e-6) + 4)) * 60
    return h, c


ha, ca = hue_sat(A)
hb, cb = hue_sat(B)
sat_a, sat_b = ca > 0.15, cb > 0.15
dom_b = float(np.median(hb[sat_b])) if sat_b.any() else None
overlap = None
if dom_b is not None and sat_a.any():
    d = np.abs((ha[sat_a] - dom_b + 180) % 360 - 180)
    overlap = round(float((d < 20).mean()), 3)
print(json.dumps({
    "fade_clip": round(float(((fade @ W) > 0.98).mean()), 4),
    "add_clip": round(float(((add @ W) > 0.98).mean()), 4),
    "other_dominant_hue": None if dom_b is None else round(dom_b),
    "hue_overlap": overlap,
}))
sheet = Image.new("RGB", (480 * 4, 270))
for i, img in enumerate([A, B, fade, add]):
    sheet.paste(Image.fromarray((img * 255).astype(np.uint8)).resize((480, 270), Image.LANCZOS), (i * 480, 0))
sheet.save(out)
