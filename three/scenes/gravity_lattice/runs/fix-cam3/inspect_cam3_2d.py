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
OUT_VALUE = SCENE / "out/value"
LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

def load_u8(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int32)

CHARS = " .:-=+*#%@"

def ascii_map(arr2d, x0, x1, y0, y1, step_x=8, step_y=8, vmax=80.0):
    lines = []
    hdr = f"      x={x0}..{x1} (step {step_x})"
    lines.append(hdr)
    for y in range(y0, y1, step_y):
        row = []
        for x in range(x0, x1, step_x):
            v = float(arr2d[y:y+step_y, x:x+step_x].max())
            idx = int(min(len(CHARS) - 1, max(0, round((v / vmax) * (len(CHARS) - 1)))))
            if v >= 2 and idx == 0:
                idx = 1
            row.append(CHARS[idx])
        lines.append(f"y={y:4d}|" + "".join(row) + "|")
    return "\n".join(lines)

for state in ["idle", "build", "breakdown", "drop", "drop4"]:
    rgb = load_u8(R2_BEAUTY / f"{state}_cam3.png")
    val = load_u8(OUT_VALUE / f"{state}_cam3.png")[..., 0]
    ce = np.maximum(0, rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]))
    y_luma = (rgb.astype(np.float32) / 255.0) @ LUMA_W

    print(f"\n==================== {state}_cam3 ====================")
    # Print ASCII heatmap of CE in central region x=700..1220, y=420..760
    print("CE max-pooled 8x8 heatmap (vmax=80, '.'>=2):")
    print(ascii_map(ce, 700, 1220, 420, 760, step_x=8, step_y=8, vmax=80.0))

    # Print ASCII heatmap of neutral rock/steel (min(R,G) > 8) in same box to see slab silhouettes!
    rock = np.minimum(rgb[..., 0], rgb[..., 1])
    print("Neutral rock min(R,G) max-pooled 8x8 heatmap (vmax=80):")
    print(ascii_map(rock, 700, 1220, 420, 760, step_x=8, step_y=8, vmax=80.0))

    # Detailed vertical scanlines across chasm at x = 820, 880, 960, 1040, 1100 from y=460 to y=660 (step 4, plus 1px where |dCE|>=5)
    print(f"\nVertical scanline x=960 (y=470..640, step 2):")
    for y in range(470, 642, 2):
        r, g, b = rgb[y, 960]
        c = ce[y, 960]
        v = val[y, 960]
        if c > 0 or r > 0 or g > 0 or b > 0 or (500 <= y <= 630):
            print(f"  y={y:4d}: RGB=({r:3d},{g:3d},{b:3d}) CE={c:3d} Y={y_luma[y,960]:.4f} val={v:3d}")

    # Find top 15 sharpest vertical CE transitions (|CE[y+1]-CE[y]| or |CE[y+2]-CE[y]|) in chasm where R < 10 and G < 30 (pure glow, not rock)
    chasm_pure = (rgb[:, 740:1180, 0] < 12) & (ce[:, 740:1180] >= 4)
    d1y = np.abs(ce[1:, 740:1180] - ce[:-1, 740:1180])
    d3y = np.abs(ce[3:, 740:1180] - ce[:-3, 740:1180])
    # Mask where either side is pure glow (not bright neutral rock)
    rock_mask = np.minimum(rgb[:, 740:1180, 0], rgb[:, 740:1180, 1]) >= 12
    # Exclude pixels adjacent to neutral rock
    near_rock = rock_mask.copy()
    near_rock[1:, :] |= rock_mask[:-1, :]
    near_rock[:-1, :] |= rock_mask[1:, :]
    near_rock[2:, :] |= rock_mask[:-2, :]
    near_rock[:-2, :] |= rock_mask[2:, :]

    # Look at lower tail: CE on one side < 30 and drops rapidly
    tail_d1y = d1y * (~near_rock[:-1, :]) * (~near_rock[1:, :])
    tail_d3y = d3y * (~near_rock[:-3, :]) * (~near_rock[3:, :])
    print(f"Pure-glow vertical gradients (x in 740..1180, excluding neutral rock):")
    print(f"  max |d1y CE| = {tail_d1y.max()}, max |d3y CE| = {tail_d3y.max()}")
    # Find locations of largest d1y where lower pixel CE <= 5 (outer boundary!)
    outer_bot_mask = (ce[1:, 740:1180] <= 5) & (ce[:-1, 740:1180] >= 4) & (~near_rock[:-1, :]) & (~near_rock[1:, :])
    ob_ys, ob_xs = np.where(outer_bot_mask)
    if len(ob_ys):
        jumps = ce[ob_ys, ob_xs + 740] - ce[ob_ys + 1, ob_xs + 740]
        order = np.argsort(-jumps)[:12]
        print(f"  Sharpest bottom-outer glow drops (CE_upper -> CE_lower<=5, count={len(ob_ys)}):")
        for k in order:
            yy, xx = int(ob_ys[k]), int(ob_xs[k] + 740)
            print(f"    (x={xx:4d}, y={yy:4d}->{yy+1}): CE {ce[yy,xx]:3d}->{ce[yy+1,xx]:3d} "
                  f"(y-2..y+2 CE={[int(ce[t,xx]) for t in range(yy-2, yy+3)]}, "
                  f"RGB(y)={tuple(int(v) for v in rgb[yy,xx])}, RGB(y+1)={tuple(int(v) for v in rgb[yy+1,xx])})")
    else:
        print("  No outer bottom transitions found with those criteria.")

    # Also check outer_top_mask (upper boundary)
    outer_top_mask = (ce[:-1, 740:1180] <= 5) & (ce[1:, 740:1180] >= 4) & (~near_rock[:-1, :]) & (~near_rock[1:, :])
    ot_ys, ot_xs = np.where(outer_top_mask)
    if len(ot_ys):
        jumps = ce[ot_ys + 1, ot_xs + 740] - ce[ot_ys, ot_xs + 740]
        order = np.argsort(-jumps)[:8]
        print(f"  Sharpest top-outer glow rises (CE_upper<=5 -> CE_lower, count={len(ot_ys)}):")
        for k in order:
            yy, xx = int(ot_ys[k]), int(ot_xs[k] + 740)
            print(f"    (x={xx:4d}, y={yy:4d}->{yy+1}): CE {ce[yy,xx]:3d}->{ce[yy+1,xx]:3d} "
                  f"(y-1..y+3 CE={[int(ce[t,xx]) for t in range(yy-1, yy+4)]})")

    # Also check horizontal outer boundaries (left/right edges of glow block)
    outer_l_mask = (ce[:, 740:1179] <= 5) & (ce[:, 741:1180] >= 4) & (~near_rock[:, :-1]) & (~near_rock[:, 1:])
    ol_ys, ol_xs = np.where(outer_l_mask)
    if len(ol_ys):
        jumps = ce[ol_ys, ol_xs + 741] - ce[ol_ys, ol_xs + 740]
        order = np.argsort(-jumps)[:8]
        print(f"  Sharpest left-outer glow steps (count={len(ol_ys)}):")
        for k in order:
            yy, xx = int(ol_ys[k]), int(ol_xs[k] + 740)
            print(f"    (x={xx:4d}->{xx+1}, y={yy:4d}): CE {ce[yy,xx]:3d}->{ce[yy,xx+1]:3d}")

    outer_r_mask = (ce[:, 741:1180] <= 5) & (ce[:, 740:1179] >= 4) & (~near_rock[:, :-1]) & (~near_rock[:, 1:])
    or_ys, or_xs = np.where(outer_r_mask)
    if len(or_ys):
        jumps = ce[or_ys, or_xs + 740] - ce[or_ys, or_xs + 741]
        order = np.argsort(-jumps)[:8]
        print(f"  Sharpest right-outer glow steps (count={len(or_ys)}):")
        for k in order:
            yy, xx = int(or_ys[k]), int(or_xs[k] + 740)
            print(f"    (x={xx:4d}->{xx+1}, y={yy:4d}): CE {ce[yy,xx]:3d}->{ce[yy,xx+1]:3d}")
