import json
import math
import os
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image
except ImportError:
    _venv_py = Path(__file__).resolve().parents[5] / ".venv/bin/python"
    if _venv_py.exists() and Path(sys.executable).resolve() != _venv_py.resolve():
        os.execv(str(_venv_py), [str(_venv_py), *sys.argv])
    raise

SCENE = Path("three/scenes/gravity_lattice")
R2_BEAUTY = SCENE / "out-r2/beauty"
LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

def load_rgb(p):
    arr = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0
    return arr, arr @ LUMA_W

b_rgb, b_y = load_rgb(R2_BEAUTY / "build_cam3.png")
i_rgb, i_y = load_rgb(R2_BEAUTY / "idle_cam3.png")

# Inspect the 4 big flat grey regions we saw in build_cam3:
# #3: x=1038..1338, y=206..714
# #4: x=570..874, y=214..556
# #6: x=1054..1290, y=0..180
# #8: x=670..886, y=0..146
boxes = [
    ("RightMid_#3", 1040, 210, 1330, 710),
    ("LeftMid_#4",   570, 214,  870, 556),
    ("RightTop_#6", 1054,   0, 1290, 180),
    ("LeftTop_#8",   670,   0,  886, 146),
    ("RightOuter",  1400, 200, 1800, 600),
    ("LeftOuter",    100, 200,  500, 600),
]

print("=== BUILD_CAM3 vs IDLE_CAM3 SLAB PATCH STATS ===")
for name, x0, y0, x1, y1 in boxes:
    by = b_y[y0:y1, x0:x1]
    iy = i_y[y0:y1, x0:x1]
    bm = by > 0.08
    # Horizontal & vertical local gradients inside lit pixels
    gx = np.abs(by[:, 1:] - by[:, :-1])
    gy = np.abs(by[1:, :] - by[:-1, :])
    # Interior lit pixels (both neighbors lit and diff < 0.08 to exclude silhouette edges)
    g_int_x = gx[(bm[:, 1:] & bm[:, :-1] & (gx < 0.06))]
    g_int_y = gy[(bm[1:, :] & bm[:-1, :] & (gy < 0.06))]
    # Also sample 8x8 block means inside the patch to see low-frequency modulation vs flat uniform fill
    blk_means = []
    for yy in range(y0, y1 - 16, 16):
        for xx in range(x0, x1 - 16, 16):
            sub = b_y[yy:yy+16, xx:xx+16]
            if (sub > 0.08).mean() > 0.9:
                blk_means.append(float(sub.mean()))
    print(f"\n{name} [{x0}..{x1}, {y0}..{y1}] ({x1-x0}x{y1-y0}):")
    print(f"  build litPx={bm.sum()} ({bm.mean()*100:.1f}%) meanY={by[bm].mean() if bm.any() else 0:.4f} "
          f"std={by[bm].std() if bm.any() else 0:.4f} p10={np.percentile(by[bm],10) if bm.any() else 0:.4f} "
          f"p50={np.percentile(by[bm],50) if bm.any() else 0:.4f} p90={np.percentile(by[bm],90) if bm.any() else 0:.4f}")
    print(f"  idle  litPx={(iy>0.08).sum()} ({(iy>0.08).mean()*100:.1f}%) meanY={iy[iy>0.08].mean() if (iy>0.08).any() else 0:.4f}")
    print(f"  interior 1px grad median X={np.median(g_int_x) if len(g_int_x) else 0:.5f}, Y={np.median(g_int_y) if len(g_int_y) else 0:.5f}, "
          f"p90 X={np.percentile(g_int_x,90) if len(g_int_x) else 0:.5f}, Y={np.percentile(g_int_y,90) if len(g_int_y) else 0:.5f}")
    if blk_means:
        print(f"  16x16 full-lit blocks (n={len(blk_means)}): mean={np.mean(blk_means):.4f} std={np.std(blk_means):.4f} "
              f"min={min(blk_means):.4f} max={max(blk_means):.4f} range={max(blk_means)-min(blk_means):.4f}")

# Print a 1D horizontal scanline across LeftMid_#4 (y=360, x=560..880) and RightMid_#3 (y=360, x=1030..1340)
print("\nHorizontal scanline y=360 across LeftMid_#4 (x=580..860 step 8):")
vals_l = [round(float(b_y[360, x]), 3) for x in range(580, 861, 8)]
print(" ", vals_l)
print("Horizontal scanline y=360 across RightMid_#3 (x=1040..1320 step 8):")
vals_r = [round(float(b_y[360, x]), 3) for x in range(1040, 1321, 8)]
print(" ", vals_r)
print("Horizontal scanline y=80 across LeftTop_#8 (x=670..880 step 8):")
vals_lt = [round(float(b_y[80, x]), 3) for x in range(670, 881, 8)]
print(" ", vals_lt)
print("Horizontal scanline y=80 across RightTop_#6 (x=1060..1280 step 8):")
vals_rt = [round(float(b_y[80, x]), 3) for x in range(1060, 1281, 8)]
print(" ", vals_rt)

# Also inspect build_cam3 full-frame 16x16 brightness ASCII map to see exact layout of all slab faces!
CHARS = " .:-=+*#%@"
print("\nbuild_cam3 neutral Y (CE<0.03) 32x32 ASCII overview (full 1920x1080, vmax=0.35):")
ce = np.maximum(0.0, b_rgb[..., 2] - np.maximum(b_rgb[..., 0], b_rgb[..., 1]))
y_neut = np.where(ce < 0.03, b_y, 0.0)
for y in range(0, 1080, 32):
    row = []
    for x in range(0, 1920, 32):
        v = float(y_neut[y:y+32, x:x+32].mean())
        idx = int(min(len(CHARS)-1, max(0, round((v / 0.35) * (len(CHARS)-1)))))
        row.append(CHARS[idx])
    print(f"y={y:4d}|" + "".join(row) + "|")
