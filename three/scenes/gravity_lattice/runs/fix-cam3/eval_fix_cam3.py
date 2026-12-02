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
sys.path.insert(0, str(SCENE / "tools"))
import check as chk

TEST_DIR = SCENE / "runs/fix-cam3/test_fix"
R2_DIR = SCENE / "out-r2/beauty"
LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

def load_rgb(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0

print("=== GLOW-EDGE GATE ON FIXED CAM 3 FRAMES & UNOCCLUDED DROP/DROP4 ===")
for name in [
    "idle_cam3__beauty",
    "build_cam3__beauty",
    "breakdown_cam3__beauty",
    "drop_cam3__beauty",
    "drop4_cam3__beauty",
    "drop_cam3__nodebris",
    "drop4_cam3__nodebris",
    "drop_cam3__datum_only",
    "drop4_cam3__datum_only",
]:
    rgb = load_rgb(TEST_DIR / f"{name}.png")
    v = chk.audit_cam3_glow_edges_frame(rgb)
    # Also check chromFrac and peak CE/B
    y = rgb @ LUMA_W
    ce = np.maximum(0.0, rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]))
    oklch = chk.oklch_audit(rgb, y)
    print(
        f"  {name:<26}: d1CE={v['maxD1CE']:4.1f} (V={v['maxD1VCE']:4.1f}@{v['d1VLoc'][0]},{v['d1VLoc'][1]} "
        f"H={v['maxD1HCE']:4.1f}@{v['d1HLoc'][0]},{v['d1HLoc'][1]}) "
        f"d3CE={v['maxD3CE']:4.1f} d1Y={v['maxD1Y']:4.1f} hardPx={v['hardStepPx']:3d} "
        f"jump(B/T)={v['botContourJump']:2d}/{v['topContourJump']:2d} kinks={v['curvKinks']:2d} "
        f"chrom={oklch['chromFrac']*100:4.2f}% hue={oklch['meanHueDeg']:5.1f} "
        f"-> {'PASS' if v['pass'] else 'FAIL(' + ','.join(v['fails']) + ')'}"
    )

# Check idle vs breakdown datumActivity diff
ci = load_rgb(TEST_DIR / "idle_cam3__beauty.png")[:, int(1920*0.35):int(1920*0.65)]
cb = load_rgb(TEST_DIR / "breakdown_cam3__beauty.png")[:, int(1920*0.35):int(1920*0.65)]
bi = np.maximum(0.0, ci[..., 2] - 0.5 * (ci[..., 0] + ci[..., 1]))
bb = np.maximum(0.0, cb[..., 2] - 0.5 * (cb[..., 0] + cb[..., 1]))
print(f"\n  idle vs breakdown central chasm seam_diff = {float(np.mean(np.abs(bi - bb))):.5f} (need >= 0.002)")

# Check gain32 mesh borders: verify strictly 0 before mesh borders!
print("\n=== GAIN32 LINEAR-RADIANCE BORDER PROOF (32x gain, NO bloom, NO slabs) ===")
for st in ["idle", "drop", "breakdown"]:
    g32 = np.asarray(Image.open(TEST_DIR / f"{st}_cam3__datum_gain32.png").convert("RGB"), dtype=np.int32)
    b = g32[..., 2]
    ys, xs = np.where(b >= 2)
    print(f"  {st}_cam3__datum_gain32: B>=2 bbox x=[{xs.min()}..{xs.max()}], y=[{ys.min()}..{ys.max()}], px={len(ys)}")
    # Mesh borders in screen space: x in [786..1134], y in [307..706]
    # Check pixel values right at Role 1 mesh borders y=350, y=700, x=805, x=1115
    print(f"    at y=355 (far mesh edge): maxB={b[350:360, :].max()}, at y=698 (near mesh edge): maxB={b[693:705, :].max()}")
    print(f"    at x=805 (left mesh edge): maxB={b[:, 800:812].max()}, at x=1115 (right mesh edge): maxB={b[:, 1108:1120].max()}")

# Compare build_cam3 slab patches BEFORE (out-r2) vs AFTER (test_fix)
print("\n=== BUILD_CAM3 SLAB FACE CONTRAST: BEFORE (out-r2) vs AFTER (test_fix) ===")
boxes = [
    ("RightMid_#3", 1040, 210, 1330, 710),
    ("LeftMid_#4",   570, 214,  870, 556),
    ("RightTop_#6", 1054,   0, 1290, 180),
    ("LeftTop_#8",   670,   0,  886, 146),
    ("RightOuter",  1400, 200, 1800, 600),
    ("LeftOuter",    100, 200,  500, 600),
]
b_old = load_rgb(R2_DIR / "build_cam3.png") @ LUMA_W
b_new = load_rgb(TEST_DIR / "build_cam3__beauty.png") @ LUMA_W
for name, x0, y0, x1, y1 in boxes:
    for tag, arr in [("OLD", b_old), ("NEW", b_new)]:
        sub = arr[y0:y1, x0:x1]
        m = sub > 0.05
        # 16x16 block variance inside fully lit slab interior
        blks = []
        for yy in range(y0, y1 - 16, 16):
            for xx in range(x0, x1 - 16, 16):
                p16 = arr[yy:yy+16, xx:xx+16]
                if (p16 > 0.05).mean() > 0.9:
                    blks.append(float(p16.mean()))
        p90_10 = float(np.percentile(sub[m], 90) - np.percentile(sub[m], 10)) if m.any() else 0.0
        print(f"  {name:<12} {tag}: meanY={sub[m].mean() if m.any() else 0:.4f} std={sub[m].std() if m.any() else 0:.4f} "
              f"p90-p10={p90_10:.4f} 16x16_std={np.std(blks) if blks else 0:.4f} (n={len(blks)})")

# Also print 4x4 ASCII CE maps of idle, build, breakdown!
CHARS = " .:-=+*#%@"
def small_map(p, x0=820, x1=1100, y0=480, y1=640, sx=4, sy=4):
    rgb = np.asarray(Image.open(p).convert("RGB"), dtype=np.int32)
    ce = np.maximum(0, rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]))
    out = []
    for y in range(y0, y1, sy):
        row = []
        for x in range(x0, x1, sx):
            v = float(ce[y:y+sy, x:x+sx].max())
            idx = int(min(len(CHARS)-1, max(0, round((v / 80.0) * (len(CHARS)-1)))))
            if v >= 3 and idx == 0: idx = 1
            row.append(CHARS[idx])
        out.append(f"y={y:3d}|{''.join(row)}|")
    return "\n".join(out)

for st in ["idle", "build", "breakdown"]:
    print(f"\n=== FIXED {st}_cam3 CE 4x4 MAP ===")
    print(small_map(TEST_DIR / f"{st}_cam3__beauty.png"))
