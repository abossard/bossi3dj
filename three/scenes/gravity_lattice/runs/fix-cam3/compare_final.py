import json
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

R2 = SCENE / "out-r2/beauty"
NEW = SCENE / "out/beauty"
LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

def load_rgb(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0

print("=== 15 NON-CAM-3 FRAME DIFFS (FINAL vs OUT-R2 BASELINE) ===")
max_mae = 0.0
max_rmse = 0.0
min_ssim = 1.0
for cam in [0, 1, 2]:
    for st in ["idle", "build", "drop", "drop4", "breakdown"]:
        k = f"{st}_cam{cam}"
        a = load_rgb(R2 / f"{k}.png")
        b = load_rgb(NEW / f"{k}.png")
        diff = np.abs(a - b)
        mae = float(diff.mean())
        rmse = float(np.sqrt(np.mean((a - b) ** 2)))
        max_px = float(diff.max()) * 255.0
        pct_gt2 = float((diff.max(axis=-1) * 255.0 > 2.0).mean()) * 100.0
        ya = chk.downsample_y(a @ LUMA_W, (480, 270))
        yb = chk.downsample_y(b @ LUMA_W, (480, 270))
        ssim = chk.ssim_score(ya, yb)
        max_mae = max(max_mae, mae)
        max_rmse = max(max_rmse, rmse)
        min_ssim = min(min_ssim, ssim)
        print(f"  {k:<16}: MAE={mae:.5f} RMSE={rmse:.5f} maxDiff={max_px:5.1f}/255 px>2={pct_gt2:5.2f}% SSIM={ssim:.5f}")
print(f"Summary across 15 frames: maxMAE={max_mae:.5f}, maxRMSE={max_rmse:.5f}, minSSIM={min_ssim:.5f}")

print("\n=== CAM 3 GLOW-EDGE BEFORE (OUT-R2) vs AFTER (FINAL) ===")
for st in ["idle", "build", "drop", "drop4", "breakdown"]:
    k = f"{st}_cam3"
    r_old = chk.audit_cam3_glow_edges_frame(load_rgb(R2 / f"{k}.png"))
    r_new = chk.audit_cam3_glow_edges_frame(load_rgb(NEW / f"{k}.png"))
    print(f"  {k:<16}: "
          f"d1CE {r_old['maxD1CE']:4.1f}->{r_new['maxD1CE']:4.1f} | "
          f"d3CE {r_old['maxD3CE']:4.1f}->{r_new['maxD3CE']:4.1f} | "
          f"d1Y {r_old['maxD1Y']:5.1f}->{r_new['maxD1Y']:4.1f} | "
          f"hardPx {r_old['hardStepPx']:4d}->{r_new['hardStepPx']:2d} | "
          f"jump(B/T) {r_old['botContourJump']:3d}/{r_old['topContourJump']:3d}->{r_new['botContourJump']}/{r_new['topContourJump']} | "
          f"kinks {r_old['curvKinks']:3d}->{r_new['curvKinks']:2d}")

print("\n=== BUILD_CAM3 SLAB CONTRAST & INTER-SLAB VARIANCE: BEFORE vs AFTER ===")
def slab_stats(rgb):
    y = rgb @ LUMA_W
    ce = np.maximum(0.0, rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]))
    # Measure the 4 primary cantilevered deck top faces + overall neutral slabs
    decks = [
        ("LeftTop_#8",   670,   0,  886, 146),
        ("RightTop_#6", 1054,   0, 1290, 180),
        ("LeftMid_#4",   570, 214,  870, 556),
        ("RightMid_#3", 1040, 210, 1330, 710),
    ]
    out = {}
    deck_means = []
    for name, x0, y0, x1, y1 in decks:
        sub_y = y[y0:y1, x0:x1]
        sub_ce = ce[y0:y1, x0:x1]
        m = (sub_y > 0.05) & (sub_ce < 0.03)
        blks = []
        for yy in range(y0, y1 - 16, 16):
            for xx in range(x0, x1 - 16, 16):
                p16 = y[yy:yy+16, xx:xx+16]
                if (p16 > 0.05).mean() > 0.9:
                    blks.append(float(p16.mean()))
        mean_y = float(sub_y[m].mean())
        deck_means.append(mean_y)
        out[name] = {
            "meanY": round(mean_y, 4),
            "stdY": round(float(sub_y[m].std()), 4),
            "p90_p10": round(float(np.percentile(sub_y[m], 90) - np.percentile(sub_y[m], 10)), 4),
            "blk16_std": round(float(np.std(blks)) if blks else 0.0, 4),
        }
    # Also compute inter-slab variance across 8 distinct slab patches (4 inner cantilevers + 4 outer decks)
    extra = [
        ("LeftOuterTop",   120,  20,  480, 180),
        ("RightOuterTop", 1420,  20, 1780, 180),
        ("LeftOuterMid",   100, 220,  480, 520),
        ("RightOuterMid", 1420, 220, 1800, 520),
    ]
    all_means = list(deck_means)
    for _, x0, y0, x1, y1 in extra:
        sub_y = y[y0:y1, x0:x1]
        m = sub_y > 0.05
        if m.any():
            all_means.append(float(sub_y[m].mean()))
    out["interDeckStd4"] = round(float(np.std(deck_means)), 4)
    out["interSlabStd8"] = round(float(np.std(all_means)), 4)
    return out

s_old = slab_stats(load_rgb(R2 / "build_cam3.png"))
s_new = slab_stats(load_rgb(NEW / "build_cam3.png"))
for k in ["LeftTop_#8", "RightTop_#6", "LeftMid_#4", "RightMid_#3"]:
    o, n = s_old[k], s_new[k]
    print(f"  {k:<12}: meanY {o['meanY']:.4f}->{n['meanY']:.4f} | std {o['stdY']:.4f}->{n['stdY']:.4f} | "
          f"p90-p10 {o['p90_p10']:.4f}->{n['p90_p10']:.4f} | 16x16_std {o['blk16_std']:.4f}->{n['blk16_std']:.4f}")
print(f"  inter-deck std (4 inner decks): {s_old['interDeckStd4']:.4f} -> {s_new['interDeckStd4']:.4f}")
print(f"  inter-slab std (8 slab faces) : {s_old['interSlabStd8']:.4f} -> {s_new['interSlabStd8']:.4f}")
