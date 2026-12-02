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
R2_BEAUTY = SCENE / "out-r2/beauty"
OUT_BEAUTY = SCENE / "out/beauty"
OUT_VALUE = SCENE / "out/value"
WORK = SCENE / "runs/fix-cam3"

LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

def load_u8(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int32)

# 1. Verify out/beauty vs out-r2/beauty
max_diff_r2 = 0
for p in sorted(R2_BEAUTY.glob("*.png")):
    a = load_u8(p)
    b = load_u8(OUT_BEAUTY / p.name)
    d = int(np.max(np.abs(a - b)))
    if d > max_diff_r2:
        max_diff_r2 = d
print(f"Max abs diff out/beauty vs out-r2/beauty: {max_diff_r2}")

# 2. Cam 3 detailed scanline & glow-edge analysis
print("\n=== CAM 3 GLOW BLOCK & EDGE ANALYSIS (out-r2/beauty + out/value) ===")
for state in ["idle", "build", "breakdown", "drop", "drop4"]:
    p = R2_BEAUTY / f"{state}_cam3.png"
    vp = OUT_VALUE / f"{state}_cam3.png"
    rgb_u8 = load_u8(p)
    rgb = rgb_u8.astype(np.float32) / 255.0
    y_luma = rgb @ LUMA_W
    ce_u8 = np.maximum(0, rgb_u8[..., 2] - np.maximum(rgb_u8[..., 0], rgb_u8[..., 1]))
    ce = ce_u8.astype(np.float32) / 255.0

    val_u8 = load_u8(vp)[..., 0] if vp.exists() else None

    # Find cobalt excess bounding box across full frame
    ys3, xs3 = np.where(ce_u8 >= 3)
    ys8, xs8 = np.where(ce_u8 >= 8)
    print(f"\n--- {state}_cam3 ---")
    print(f"  CE>=3 bbox: y=[{ys3.min() if len(ys3) else -1}, {ys3.max() if len(ys3) else -1}], "
          f"x=[{xs3.min() if len(xs3) else -1}, {xs3.max() if len(xs3) else -1}], px={len(ys3)}")
    print(f"  CE>=8 bbox: y=[{ys8.min() if len(ys8) else -1}, {ys8.max() if len(ys8) else -1}], "
          f"x=[{xs8.min() if len(xs8) else -1}, {xs8.max() if len(xs8) else -1}], px={len(ys8)}")

    # Compute 1px and 3px vertical & horizontal steps in CE inside central chasm (x in 550..1370)
    sub_ce = ce_u8[:, 550:1370]
    sub_r = rgb_u8[:, 550:1370, 0]
    sub_g = rgb_u8[:, 550:1370, 1]
    sub_b = rgb_u8[:, 550:1370, 2]
    # Opaque neutral rock/steel has R~G~B and CE small; pure chasm glow has R and G low relative to B.
    # Let's inspect top/bottom edges of CE>=4 per column across x in 600..1320 (step 20)
    bot_profile = []
    top_profile = []
    for x in range(600, 1321, 10):
        col = ce_u8[:, x]
        idx = np.where(col >= 4)[0]
        if len(idx):
            yb = int(idx[-1])
            yt = int(idx[0])
            # 1px and 3px drop at bottom edge
            drop1 = int(col[yb] - col[min(1079, yb + 1)])
            drop3 = int(col[max(0, yb - 2)] - col[min(1079, yb + 1)])
            # 1px and 3px rise at top edge
            rise1 = int(col[yt] - col[max(0, yt - 1)])
            rise3 = int(col[min(1079, yt + 2)] - col[max(0, yt - 1)])
            bot_profile.append((x, yb, int(col[yb]), drop1, drop3, int(rgb_u8[min(1079, yb+2), x, 0])))
            top_profile.append((x, yt, int(col[yt]), rise1, rise3))

    if bot_profile:
        print(f"  Bottom edge CE>=4 across x (every 40px):")
        for item in bot_profile[::4]:
            x, yb, val, d1, d3, r_below = item
            print(f"    x={x:4d}: y_bot={yb:4d} CE={val:3d} d1={d1:3d} d3={d3:3d} R(y+2)={r_below:3d}")
        # Check jaggedness: vertical jumps in y_bot between adjacent columns (step 1px)
        y_bot_all = []
        y_top_all = []
        for x in range(640, 1280):
            col = ce_u8[:, x]
            idx = np.where(col >= 4)[0]
            y_bot_all.append(int(idx[-1]) if len(idx) else -1)
            y_top_all.append(int(idx[0]) if len(idx) else -1)
        y_bot_arr = np.array(y_bot_all)
        y_top_arr = np.array(y_top_all)
        valid = y_bot_arr >= 0
        if valid.sum() > 10:
            dy_bot = np.abs(np.diff(y_bot_arr[valid]))
            dy_top = np.abs(np.diff(y_top_arr[valid]))
            print(f"  y_bot(x=640..1279): min={y_bot_arr[valid].min()} max={y_bot_arr[valid].max()} "
                  f"max|dy/dx|={dy_bot.max()} p95|dy/dx|={np.percentile(dy_bot,95):.1f} jumps>=3px={(dy_bot>=3).sum()}")
            print(f"  y_top(x=640..1279): min={y_top_arr[valid].min()} max={y_top_arr[valid].max()} "
                  f"max|dy/dx|={dy_top.max()} p95|dy/dx|={np.percentile(dy_top,95):.1f} jumps>=3px={(dy_top>=3).sum()}")

    # Scanline at x=960 (center of chasm): print every row near top, peak, bottom transitions
    col_ce = ce_u8[:, 960]
    col_y = y_luma[:, 960]
    nz = np.where(col_ce >= 1)[0]
    if len(nz):
        print(f"  Vertical scanline x=960 (CE>=1 in y=[{nz[0]}..{nz[-1]}]):")
        # Find where max vertical gradient occurs in CE below peak
        peak_y = int(np.argmax(col_ce))
        print(f"    peak at y={peak_y}: RGB={tuple(int(v) for v in rgb_u8[peak_y,960])} Y={col_y[peak_y]:.4f} CE={col_ce[peak_y]}")
        # Print 12 rows around top edge
        print("    TOP transition:")
        for y in range(max(0, int(nz[0]) - 2), min(1080, int(nz[0]) + 15)):
            r, g, b = rgb_u8[y, 960]
            vy = int(val_u8[y, 960]) if val_u8 is not None else -1
            print(f"      y={y:4d}: RGB=({r:3d},{g:3d},{b:3d}) Y={col_y[y]:.4f} CE={col_ce[y]:3d} val={vy:3d}")
        # Print 25 rows around bottom edge
        print("    BOTTOM transition:")
        for y in range(max(0, int(nz[-1]) - 20), min(1080, int(nz[-1]) + 5)):
            r, g, b = rgb_u8[y, 960]
            vy = int(val_u8[y, 960]) if val_u8 is not None else -1
            print(f"      y={y:4d}: RGB=({r:3d},{g:3d},{b:3d}) Y={col_y[y]:.4f} CE={col_ce[y]:3d} val={vy:3d}")

    # Also check vertical scanline at x=820 and x=1100 near bottom
    for xp in [780, 860, 1060, 1140]:
        c = ce_u8[:, xp]
        idx = np.where(c >= 2)[0]
        if len(idx):
            yb = int(idx[-1])
            vals = [int(c[y]) for y in range(max(0, yb - 6), min(1080, yb + 4))]
            rs = [int(rgb_u8[y, xp, 0]) for y in range(max(0, yb - 6), min(1080, yb + 4))]
            print(f"  x={xp} bot y={yb}: CE[y-6..y+3]={vals} R={rs}")

    # Horizontal scanline at y = mid-tail below peak (e.g. peak_y + 40 and peak_y)
    if len(nz):
        peak_y = int(np.argmax(col_ce))
        for yp in [peak_y, min(int(nz[-1]) - 10, peak_y + 50)]:
            row_ce = ce_u8[yp, :]
            nzx = np.where(row_ce >= 2)[0]
            if len(nzx):
                print(f"  Horizontal scanline y={yp} (CE>=2 in x=[{nzx[0]}..{nzx[-1]}]):")
                l_vals = [(x, int(row_ce[x]), int(rgb_u8[yp, x, 0])) for x in range(max(0, int(nzx[0]) - 3), min(1920, int(nzx[0]) + 10))]
                r_vals = [(x, int(row_ce[x]), int(rgb_u8[yp, x, 0])) for x in range(max(0, int(nzx[-1]) - 9), min(1920, int(nzx[-1]) + 4))]
                print(f"    LEFT (x,CE,R):  {l_vals}")
                print(f"    RIGHT (x,CE,R): {r_vals}")

# 3. Inspect build_cam3.png slab face dimensions, within-face contrast, and inter-slab variance
print("\n=== BUILD_CAM3 SLAB FACE MEASUREMENTS ===")
bc3 = load_u8(R2_BEAUTY / "build_cam3.png")
bc3_f = bc3.astype(np.float32) / 255.0
bc3_y = bc3_f @ LUMA_W
bc3_ce = np.maximum(0.0, bc3_f[..., 2] - np.maximum(bc3_f[..., 0], bc3_f[..., 1]))

# Neutral lit slab pixels: Y > 0.03 and CE < 0.03 (not cobalt glow)
slab_mask = (bc3_y > 0.03) & (bc3_ce < 0.03)
print(f"Neutral lit slab pixels (Y>0.03, CE<0.03): {slab_mask.sum()} ({slab_mask.mean()*100:.2f}%)")
print(f"  Overall slab Y: mean={bc3_y[slab_mask].mean():.4f} std={bc3_y[slab_mask].std():.4f} "
      f"p10={np.percentile(bc3_y[slab_mask],10):.4f} p50={np.percentile(bc3_y[slab_mask],50):.4f} p90={np.percentile(bc3_y[slab_mask],90):.4f}")

# Find connected components of bright neutral slab faces (Y > 0.08, CE < 0.03) using simple flood fill on 2x downsampled mask
small_y = bc3_y[::2, ::2]
small_ce = bc3_ce[::2, ::2]
bright = (small_y > 0.08) & (small_ce < 0.03)
H2, W2 = bright.shape
visited = np.zeros_like(bright, dtype=bool)
comps = []
for r in range(H2):
    for c in range(W2):
        if bright[r, c] and not visited[r, c]:
            stack = [(r, c)]
            visited[r, c] = True
            pts = []
            while stack:
                rr, cc = stack.pop()
                pts.append((rr, cc))
                for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                    nr, nc = rr + dr, cc + dc
                    if 0 <= nr < H2 and 0 <= nc < W2 and bright[nr, nc] and not visited[nr, nc]:
                        visited[nr, nc] = True
                        stack.append((nr, nc))
            if len(pts) >= 40: # >= 160 full-res pixels
                rs = [p[0]*2 for p in pts]
                cs = [p[1]*2 for p in pts]
                r0, r1, c0, c1 = min(rs), max(rs)+1, min(cs), max(cs)+1
                patch_y = bc3_y[r0:r1+1, c0:c1+1]
                patch_m = (bc3_y[r0:r1+1, c0:c1+1] > 0.08) & (bc3_ce[r0:r1+1, c0:c1+1] < 0.03)
                vals = patch_y[patch_m]
                # Interior mask (eroded by 3 px) to measure within-face contrast excluding silhouette edges
                if (r1 - r0) >= 12 and (c1 - c0) >= 12:
                    er = patch_m.copy()
                    for _ in range(3):
                        er[1:-1, 1:-1] = er[1:-1, 1:-1] & er[:-2, 1:-1] & er[2:, 1:-1] & er[1:-1, :-2] & er[1:-1, 2:]
                        er[0,:] = False; er[-1,:] = False; er[:,0] = False; er[:,-1] = False
                    int_vals = patch_y[er]
                else:
                    int_vals = np.array([], dtype=np.float32)
                comps.append({
                    "bbox": [c0, r0, c1 - c0 + 1, r1 - r0 + 1],
                    "areaPx": int(patch_m.sum()),
                    "meanY": float(vals.mean()),
                    "stdY": float(vals.std()),
                    "intPx": int(len(int_vals)),
                    "intMeanY": float(int_vals.mean()) if len(int_vals) else 0.0,
                    "intStdY": float(int_vals.std()) if len(int_vals) else 0.0,
                    "intP90_P10": float(np.percentile(int_vals, 90) - np.percentile(int_vals, 10)) if len(int_vals) >= 10 else 0.0,
                })

comps.sort(key=lambda d: d["areaPx"], reverse=True)
print(f"Found {len(comps)} bright neutral slab regions (Y>0.08, area>=160px). Top 20:")
for i, cp in enumerate(comps[:20]):
    x0, y0, w, h = cp["bbox"]
    print(f"  #{i:2d}: x={x0:4d} y={y0:4d} w={w:3d} h={h:3d} area={cp['areaPx']:6d} "
          f"meanY={cp['meanY']:.4f} intPx={cp['intPx']:5d} intMean={cp['intMeanY']:.4f} "
          f"intStd={cp['intStdY']:.4f} intP90-10={cp['intP90_P10']:.4f}")
if len(comps) >= 2:
    means = [c["intMeanY"] for c in comps if c["intPx"] >= 100]
    stds = [c["intStdY"] for c in comps if c["intPx"] >= 100]
    p9010s = [c["intP90_P10"] for c in comps if c["intPx"] >= 100]
    print(f"  Across {len(means)} slabs with >=100 interior px: "
          f"inter-slab meanY std={np.std(means):.4f} (min={min(means):.4f}, max={max(means):.4f}), "
          f"median within-face std={np.median(stds):.4f}, median within-face p90-p10={np.median(p9010s):.4f}")

# Also check darker slabs (Y in 0.03..0.08) on left and right sides in build_cam3
left_slab = (bc3_y[:, :700] > 0.02) & (bc3_ce[:, :700] < 0.03)
right_slab = (bc3_y[:, 1220:] > 0.02) & (bc3_ce[:, 1220:] < 0.03)
print(f"  Left flank (x<700, Y>0.02): px={left_slab.sum()} meanY={bc3_y[:,:700][left_slab].mean():.4f} std={bc3_y[:,:700][left_slab].std():.4f}")
print(f"  Right flank (x>1220, Y>0.02): px={right_slab.sum()} meanY={bc3_y[:,1220:][right_slab].mean():.4f} std={bc3_y[:,1220:][right_slab].std():.4f}")

# 4. Baseline numeric stats for all 15 non-cam-3 frames
baseline = {}
for cam in [0, 1, 2]:
    for state in ["idle", "build", "drop", "drop4", "breakdown"]:
        key = f"{state}_cam{cam}"
        rgb = load_u8(R2_BEAUTY / f"{key}.png").astype(np.float32) / 255.0
        y = rgb @ LUMA_W
        ce = np.maximum(0.0, rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]))
        baseline[key] = {
            "meanY": round(float(y.mean()), 6),
            "stdY": round(float(y.std()), 6),
            "p50Y": round(float(np.percentile(y, 50)), 6),
            "p95Y": round(float(np.percentile(y, 95)), 6),
            "p99Y": round(float(np.percentile(y, 99)), 6),
            "dark05": round(float((y < 0.05).mean()), 6),
            "meanCE": round(float(ce.mean()), 6),
            "p99CE": round(float(np.percentile(ce, 99)), 6),
            "maxCE": round(float(ce.max()), 6),
        }

(WORK / "baseline_r2.json").write_text(json.dumps(baseline, indent=2) + "\n")
print(f"\nSaved 15 non-cam-3 frame baselines to {WORK / 'baseline_r2.json'}")
