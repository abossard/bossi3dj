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
R2 = SCENE / "out-r2/beauty"
ABL = SCENE / "runs/fix-cam3/ablations"
LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

def load_rgb(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0

def analyze_glow_edges(rgb, label):
    """Prototype metrics for cam 3 glow-edge gate:
    - Cobalt excess CE = max(0, B - max(R, G)) in [0, 1] (and sRGB counts * 255)
    - Rec. 709 luma Y
    - Exclude opaque LIT occluder edges: neutral/lit rock where min(R, G) >= 12/255 (~0.047)
      (note: dark/black slab occluders cutting glow into black void ARE the defect we MUST catch!)
    - Restrict to the central chasm glow region (x in 38%..62% W -> 730..1190, y in 32%..72% H -> 345..778)
    """
    H, W = rgb.shape[:2]
    x0, x1 = int(W * 0.38), int(W * 0.62)
    y0, y1 = int(H * 0.32), int(H * 0.72)
    sub = rgb[y0:y1, x0:x1]
    y_luma = sub @ LUMA_W
    ce = np.maximum(0.0, sub[..., 2] - np.maximum(sub[..., 0], sub[..., 1]))

    # Opaque lit occluder mask: pixels with neutral rock/steel radiance (min(R,G) >= 0.045 AND CE < 0.08),
    # dilated by 3 px so genuine lit slab silhouettes touching the glow are excluded.
    # (Notice: pure glow beam cores have high R and G too, e.g. R=180, G=205, B=243 -> CE=38/255=0.149!
    #  Only neutral rock has low CE (<0.05) AND lit min(R,G) >= 0.045!)
    lit_rock = (np.minimum(sub[..., 0], sub[..., 1]) >= 0.045) & (ce < 0.06)
    occ = lit_rock.copy()
    for _ in range(3):
        o = occ.copy()
        o[1:, :] |= occ[:-1, :]
        o[:-1, :] |= occ[1:, :]
        o[:, 1:] |= occ[:, :-1]
        o[:, :-1] |= occ[:, 1:]
        occ = o

    # 1. Glow-tail region boundary steps (1-px and 3-px vertical & horizontal gradients)
    # A "glow-tail boundary" is where one side is in the dark floor / faint tail (CE <= 8/255 = 0.0314)
    # and the other side jumps abruptly (in 1 px or 3 px) while NEITHER side is a lit rock occluder.
    # Also check luma gradient alongside CE gradient!
    ce_255 = ce * 255.0
    y_255 = y_luma * 255.0

    def step_metrics(dist):
        valid_v = (~occ[:-dist, :]) & (~occ[dist:, :])
        # Outer boundary transitions (entering or leaving the glow tail: min(a, b) <= 8/255)
        ce_a, ce_b = ce_255[:-dist, :], ce_255[dist:, :]
        y_a, y_b = y_255[:-dist, :], y_255[dist:, :]
        tail_v = valid_v & (np.minimum(ce_a, ce_b) <= 8.0) & (np.maximum(ce_a, ce_b) >= 10.0)
        dv_ce = np.abs(ce_a - ce_b) * tail_v
        dv_y = np.abs(y_a - y_b) * tail_v

        valid_h = (~occ[:, :-dist]) & (~occ[:, dist:])
        ce_l, ce_r = ce_255[:, :-dist], ce_255[:, dist:]
        y_l, y_r = y_255[:, :-dist], y_255[:, dist:]
        tail_h = valid_h & (np.minimum(ce_l, ce_r) <= 8.0) & (np.maximum(ce_l, ce_r) >= 10.0)
        dh_ce = np.abs(ce_l - ce_r) * tail_h
        dh_y = np.abs(y_l - y_r) * tail_h

        # Find worst coordinates for reporting
        vy, vx = np.unravel_index(np.argmax(dv_ce), dv_ce.shape)
        hy, hx = np.unravel_index(np.argmax(dh_ce), dh_ce.shape)
        return {
            "maxDvCE": float(dv_ce[vy, vx]),
            "maxDvY": float(dv_y.max()),
            "maxDvLoc": (int(vx + x0), int(vy + y0)),
            "cntDv>=12": int((dv_ce >= 12.0).sum()),
            "cntDv>=20": int((dv_ce >= 20.0).sum()),
            "maxDhCE": float(dh_ce[hy, hx]),
            "maxDhY": float(dh_y.max()),
            "maxDhLoc": (int(hx + x0), int(hy + y0)),
            "cntDh>=12": int((dh_ce >= 12.0).sum()),
            "cntDh>=20": int((dh_ce >= 20.0).sum()),
        }

    s1 = step_metrics(1)
    s3 = step_metrics(3)

    # 2. Lower and upper contour jaggedness / curvature kinks (2nd difference |y[x-1] - 2*y[x] + y[x+1]|
    #    and step jumps |y[x+1] - y[x]|) of the main glow envelope iso-contour CE >= 8/255!
    # Exclude columns where the contour terminates directly on a lit rock occluder.
    glow_mask = (ce_255 >= 8.0) & (~occ)
    # Find largest connected component or main beam band around median y of glow pixels
    ys_all, xs_all = np.where(glow_mask)
    bot_kinks = 0
    max_bot_jump = 0
    max_bot_curv = 0
    bot_span = 0
    detached_lower_px = 0
    if len(ys_all) > 100:
        # Per-column lower contour (only columns that have glow and aren't terminated on lit rock)
        col_bot = []
        col_x = []
        for c in range(sub.shape[1]):
            col_g = np.where(glow_mask[:, c])[0]
            if len(col_g) >= 3:
                yb = int(col_g[-1])
                # Check if pixel immediately below yb is lit rock; if so, skip (legitimate lit-slab occlusion)
                if yb + 2 < sub.shape[0] and occ[yb + 2, c]:
                    continue
                col_x.append(c)
                col_bot.append(yb)
        if len(col_bot) >= 10:
            col_x = np.array(col_x)
            col_bot = np.array(col_bot)
            bot_span = len(col_bot)
            # Only compare adjacent columns (dx == 1)
            adj = np.diff(col_x) == 1
            dy = np.abs(np.diff(col_bot))[adj]
            if len(dy):
                max_bot_jump = int(dy.max())
            # Curvature (2nd derivative over 3 consecutive adjacent columns, and over 5-px chord)
            adj2 = (col_x[2:] - col_x[:-2]) == 2
            curv2 = np.abs(col_bot[2:] - 2 * col_bot[1:-1] + col_bot[:-2])[adj2]
            if len(curv2):
                max_bot_curv = int(curv2.max())
                bot_kinks = int((curv2 >= 4).sum())
            # Also check 5-px window curvature (catches stepped corners & jagged overhangs)
            if len(col_x) >= 11:
                adj5 = (col_x[10:] - col_x[:-10]) == 10
                curv5 = np.abs(col_bot[10:] - 2 * col_bot[5:-5] + col_bot[:-10])[adj5]
                if len(curv5):
                    max_bot_curv = max(max_bot_curv, int(curv5.max()))
                    bot_kinks += int((curv5 >= 8).sum())

        # Check for detached secondary glow band (e.g. Role 0 leaking below Role 1 with a dark gap!)
        # For each column, check if there is a dark gap (>= 5 px of CE <= 2) between two glow bands (CE >= 10)
        # where the lower band is NOT a lit rock pixel
        # (Note: breakdown has twin strands with a gap of CE ~ 12 between them, NOT CE <= 2!)
        for c in range(sub.shape[1]):
            col_hi = np.where((ce_255[:, c] >= 10.0) & (~occ[:, c]))[0]
            if len(col_hi) >= 2:
                gaps = np.where(np.diff(col_hi) >= 6)[0]
                for g in gaps:
                    y_lo_band = col_hi[g]
                    y_hi_band = col_hi[g + 1]
                    mid_ce = ce_255[y_lo_band + 1 : y_hi_band, c]
                    mid_occ = occ[y_lo_band + 1 : y_hi_band, c]
                    # Pure dark gap (no lit rock in between, and min CE in gap <= 2)
                    if (not mid_occ.any()) and (mid_ce.min() <= 2.0):
                        detached_lower_px += 1

    print(f"{label:<28}: "
          f"d1V={s1['maxDvCE']:4.1f}@{s1['maxDvLoc']} (n12={s1['cntDv>=12']:3d}) "
          f"d1H={s1['maxDhCE']:4.1f}@{s1['maxDhLoc']} (n12={s1['cntDh>=12']:3d}) "
          f"d3V={s3['maxDvCE']:4.1f} d3H={s3['maxDhCE']:4.1f} "
          f"d1Y={max(s1['maxDvY'],s1['maxDhY']):4.1f} "
          f"botJump={max_bot_jump:3d} botCurv={max_bot_curv:3d} kinks={bot_kinks:3d} detach={detached_lower_px:3d}")

print("=== PROTOTYPE GLOW-EDGE GATE ON OUT-R2 CAM 3 & ABLATIONS ===")
for st in ["idle", "build", "breakdown", "drop", "drop4"]:
    analyze_glow_edges(load_rgb(R2 / f"{st}_cam3.png"), f"r2:{st}_cam3")

print("\n--- Ablations for reference ---")
for name in [
    "idle_cam3__solo_role1",
    "idle_cam3__datum_only_nobloom",
    "build_cam3__nodepth",
    "build_cam3__datum_only_nobloom",
    "breakdown_cam3__nodepth",
    "drop_cam3__nodebris",
    "drop4_cam3__nodebris",
]:
    analyze_glow_edges(load_rgb(ABL / f"{name}.png"), f"abl:{name}")
