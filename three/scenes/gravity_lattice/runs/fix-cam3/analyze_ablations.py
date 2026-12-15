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

def load_u8(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int32)

def ce_of(rgb):
    return np.maximum(0, rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]))

def edge_stats(rgb, x0=740, x1=1180, y0=400, y1=760):
    """Measure sharp glow-tail steps in central chasm excluding bright neutral rock (min(R,G)>=12)."""
    sub = rgb[y0:y1, x0:x1]
    ce = ce_of(sub)
    rock = np.minimum(sub[..., 0], sub[..., 1]) >= 12
    # Dilate rock by 2 px so we don't confuse bright lit rock silhouettes with pure glow edges
    near_rock = rock.copy()
    for _ in range(2):
        nr = near_rock.copy()
        nr[1:, :] |= near_rock[:-1, :]
        nr[:-1, :] |= near_rock[1:, :]
        nr[:, 1:] |= near_rock[:, :-1]
        nr[:, :-1] |= near_rock[:, 1:]
        near_rock = nr

    # Pure-glow outer vertical transitions (one side CE <= 5, other side CE >= 6, neither side lit rock)
    valid_v = (~near_rock[:-1, :]) & (~near_rock[1:, :])
    bot_v = valid_v & (ce[1:, :] <= 5) & (ce[:-1, :] >= 6)
    top_v = valid_v & (ce[:-1, :] <= 5) & (ce[1:, :] >= 6)
    d1_bot = (ce[:-1, :] - ce[1:, :])[bot_v]
    d1_top = (ce[1:, :] - ce[:-1, :])[top_v]

    # Pure-glow outer horizontal transitions
    valid_h = (~near_rock[:, :-1]) & (~near_rock[:, 1:])
    l_h = valid_h & (ce[:, :-1] <= 5) & (ce[:, 1:] >= 6)
    r_h = valid_h & (ce[:, 1:] <= 5) & (ce[:, :-1] >= 6)
    d1_l = (ce[:, 1:] - ce[:, :-1])[l_h]
    d1_r = (ce[:, :-1] - ce[:, 1:])[r_h]

    # Also measure 3-px vertical drop at bottom edge where lower pixel CE <= 5
    valid_v3 = (~near_rock[:-3, :]) & (~near_rock[3:, :])
    bot_v3 = valid_v3 & (ce[3:, :] <= 5) & (ce[:-3, :] >= 8)
    d3_bot = (ce[:-3, :] - ce[3:, :])[bot_v3]

    # Count how many pixels have CE>=6 with an abrupt 1px step >= 12 to <=5 (vertical or horizontal)
    hard_v = int((d1_bot >= 12).sum() + (d1_top >= 12).sum())
    hard_h = int((d1_l >= 12).sum() + (d1_r >= 12).sum())

    # Bounding box of CE >= 8 inside region
    ys, xs = np.where(ce >= 8)
    bbox = (int(xs.min()+x0), int(xs.max()+x0), int(ys.min()+y0), int(ys.max()+y0)) if len(ys) else None
    return {
        "ce8_px": int(len(ys)),
        "bbox": bbox,
        "max_d1_bot": int(d1_bot.max()) if len(d1_bot) else 0,
        "max_d3_bot": int(d3_bot.max()) if len(d3_bot) else 0,
        "max_d1_top": int(d1_top.max()) if len(d1_top) else 0,
        "max_d1_lr": max(int(d1_l.max()) if len(d1_l) else 0, int(d1_r.max()) if len(d1_r) else 0),
        "hard_v>=12": hard_v,
        "hard_h>=12": hard_h,
    }

print("=== ABLATION SUMMARY TABLE (chasm x=740..1180, y=400..760) ===")
for state in ["idle", "build", "breakdown", "drop", "drop4"]:
    base = load_u8(R2 / f"{state}_cam3.png")
    st_base = edge_stats(base)
    print(f"\n--- {state}_cam3 ---")
    print(f"  {'baseline (out-r2)':<22}: ce8={st_base['ce8_px']:6d} bbox={str(st_base['bbox']):<24} "
          f"d1Bot={st_base['max_d1_bot']:2d} d3Bot={st_base['max_d3_bot']:2d} d1Top={st_base['max_d1_top']:2d} "
          f"d1LR={st_base['max_d1_lr']:2d} hardV={st_base['hard_v>=12']:4d} hardH={st_base['hard_h>=12']:4d}")
    for p in sorted(ABL.glob(f"{state}_cam3__*.png")):
        tag = p.stem.split("__", 1)[1]
        arr = load_u8(p)
        st = edge_stats(arr)
        diff_ce = int(np.max(np.abs(ce_of(arr) - ce_of(base))))
        print(f"  {tag:<22}: ce8={st['ce8_px']:6d} bbox={str(st['bbox']):<24} "
              f"d1Bot={st['max_d1_bot']:2d} d3Bot={st['max_d3_bot']:2d} d1Top={st['max_d1_top']:2d} "
              f"d1LR={st['max_d1_lr']:2d} hardV={st['hard_v>=12']:4d} hardH={st['hard_h>=12']:4d} maxDiffCE={diff_ce:3d}")

# Detailed check 1: Role 0 vs Role 0.5 vs Role 1 vs no_datum_mesh
print("\n=== DETAILED CHECK 1: ROLE ISOLATION & DATUM_MESH vs SLAB BOUNCE ===")
for state in ["idle", "build", "breakdown", "drop"]:
    r0 = load_u8(ABL / f"{state}_cam3__solo_role0.png")
    r1 = load_u8(ABL / f"{state}_cam3__solo_role1.png")
    nodm = load_u8(ABL / f"{state}_cam3__no_datum_mesh.png") if (ABL / f"{state}_cam3__no_datum_mesh.png").exists() else None
    if nodm is not None:
        # Subtract no_datum_mesh CE to isolate pure sheet contribution!
        ce_r0_pure = np.maximum(0, ce_of(r0) - ce_of(nodm))
        ce_r1_pure = np.maximum(0, ce_of(r1) - ce_of(nodm))
        ys0, xs0 = np.where(ce_r0_pure >= 3)
        ys1, xs1 = np.where(ce_r1_pure >= 3)
        print(f"{state}_cam3:")
        print(f"  role0 pure (CE>=3): px={len(ys0)}, maxCE={ce_r0_pure.max()}, "
              f"y=[{ys0.min() if len(ys0) else -1}..{ys0.max() if len(ys0) else -1}], "
              f"x=[{xs0.min() if len(xs0) else -1}..{xs0.max() if len(xs0) else -1}]")
        print(f"  role1 pure (CE>=3): px={len(ys1)}, maxCE={ce_r1_pure.max()}, "
              f"y=[{ys1.min() if len(ys1) else -1}..{ys1.max() if len(ys1) else -1}], "
              f"x=[{xs1.min() if len(xs1) else -1}..{xs1.max() if len(xs1) else -1}]")
        # Also check no_datum_mesh (slabs + datum bounce + dust ONLY!)
        ce_nodm = ce_of(nodm[400:760, 740:1180])
        ysn, xsn = np.where(ce_nodm >= 8)
        print(f"  no_datum_mesh (slab bounce + dust, CE>=8 in chasm): px={len(ysn)}, maxCE={ce_nodm.max()}")

# Role 0.5 check on idle
r05 = load_u8(ABL / "idle_cam3__solo_role05.png")
nodm_i = load_u8(ABL / "idle_cam3__no_datum_mesh.png")
print(f"idle_cam3 role0.5 vs no_datum_mesh max abs RGB diff: {np.max(np.abs(r05 - nodm_i))}")

# Detailed check 2: depthTest = false vs baseline (proves slab depth-occlusion cutting!)
print("\n=== DETAILED CHECK 2: DEPTH TEST OFF (nodepth) vs BASELINE ===")
for state in ["idle", "build", "breakdown", "drop"]:
    base = load_u8(R2 / f"{state}_cam3.png")
    nd = load_u8(ABL / f"{state}_cam3__nodepth.png")
    ce_b = ce_of(base)
    ce_nd = ce_of(nd)
    # Pixels where nodepth has bright glow (CE>=15) that was OCCLUDED to black (RGB_max<=5) in baseline!
    occl_by_black = (ce_nd >= 15) & (base.max(axis=-1) <= 5)
    occl_by_lit = (ce_nd >= 15) & (base.max(axis=-1) > 5) & (ce_b < 5)
    ys_blk, xs_blk = np.where(occl_by_black)
    ys_lit, xs_lit = np.where(occl_by_lit)
    print(f"{state}_cam3:")
    print(f"  Glow (CE>=15) occluded by PURE-BLACK slabs (RGB<=5): {len(ys_blk)} px "
          f"(x=[{xs_blk.min() if len(xs_blk) else -1}..{xs_blk.max() if len(xs_blk) else -1}], "
          f"y=[{ys_blk.min() if len(ys_blk) else -1}..{ys_blk.max() if len(ys_blk) else -1}])")
    print(f"  Glow (CE>=15) occluded by LIT slabs (RGB>5):         {len(ys_lit)} px "
          f"(x=[{xs_lit.min() if len(xs_lit) else -1}..{xs_lit.max() if len(xs_lit) else -1}], "
          f"y=[{ys_lit.min() if len(ys_lit) else -1}..{ys_lit.max() if len(ys_lit) else -1}])")

# Detailed check 3: Bloom ON vs Bloom OFF (both full scene and datum_only)
print("\n=== DETAILED CHECK 3: PRE-BLOOM vs POST-BLOOM & QUAD BORDER GAIN32 ===")
for state in ["idle", "build", "breakdown"]:
    base = load_u8(R2 / f"{state}_cam3.png")
    nb = load_u8(ABL / f"{state}_cam3__nobloom.png")
    diff_b = base[..., 2] - nb[..., 2]
    print(f"{state}_cam3 bloom delta in Blue channel: max={diff_b.max()}, p99={np.percentile(diff_b,99):.1f}, "
          f"at x=960 y=500..610 max={diff_b[500:610, 960].max()}")
    # Compare vertical scanline at x=960 near tail (y=570..632)
    print(f"  x=960 Blue tail (y=580..626 step 4) bloomON vs bloomOFF:")
    b_on = [int(base[y, 960, 2]) for y in range(580, 628, 4)]
    b_off = [int(nb[y, 960, 2]) for y in range(580, 628, 4)]
    print(f"    ON : {b_on}")
    print(f"    OFF: {b_off}")

# Check datum_only_bloom vs datum_only_nobloom and datum_only_gain32!
for state in ["idle", "breakdown"]:
    g32 = load_u8(ABL / f"{state}_cam3__datum_only_gain32.png")
    ce32 = ce_of(g32)
    ys, xs = np.where(ce32 >= 2)
    print(f"\n{state}_cam3 datum_only_gain32 (32x linear radiance probe, NO bloom, NO slabs):")
    print(f"  CE>=2 bbox: x=[{xs.min()}..{xs.max()}], y=[{ys.min()}..{ys.max()}], px={len(ys)}")
    # Print vertical scanline at x=960 across full y extent of Role 1 mesh (y=340..715, step 10 + edges)
    print("  Vertical x=960 Blue(gain32) around mesh boundaries (y=345..445 and y=590..715):")
    for y in list(range(345, 430, 5)) + list(range(590, 715, 5)):
        b = int(g32[y, 960, 2])
        if b > 0 or y in (345, 350, 415, 420, 620, 630, 690, 695, 705, 710):
            print(f"    y={y:4d}: RGB={tuple(int(v) for v in g32[y,960])}")
    # Print horizontal scanline at y=545 across x=790..1130
    y_mid = 545 if state == "idle" else 565
    print(f"  Horizontal y={y_mid} Blue(gain32) around mesh X boundaries (x=795..875 and x=1045..1125):")
    for x in list(range(795, 875, 4)) + list(range(1045, 1125, 4)):
        b = int(g32[y_mid, x, 2])
        if b > 0 or x in (803, 807, 831, 835, 1085, 1089, 1113, 1117):
            print(f"    x={x:4d}: RGB={tuple(int(v) for v in g32[y_mid,x])}")

# Check datum_only_bloom vs datum_only_nobloom on idle
dob = load_u8(ABL / "idle_cam3__datum_only_bloom.png")
donb = load_u8(ABL / "idle_cam3__datum_only_nobloom.png")
print("\nidle_cam3 datum_only (NO SLABS) edge stats:")
print("  bloom ON :", edge_stats(dob))
print("  bloom OFF:", edge_stats(donb))
# Check horizontal & vertical gradients of datum_only_bloom vs datum_only_nobloom!
print("  datum_only_bloom horizontal y=548 (x=820..880 step 3) Blue:", [int(dob[548, x, 2]) for x in range(820, 881, 3)])
print("  datum_only_nobloom horiz y=548 (x=820..880 step 3) Blue:   ", [int(donb[548, x, 2]) for x in range(820, 881, 3)])

# Check far2000 vs baseline
far2000 = load_u8(ABL / "idle_cam3__far2000.png")
base_i = load_u8(R2 / "idle_cam3.png")
print(f"\nidle_cam3 far=2000 vs baseline(far=620) max abs RGB diff: {np.max(np.abs(far2000 - base_i))}")

# Check viz_fwidth on idle_cam3 (R=pxZ, G=pxY, B=zEdgeFeather)
vfw = load_u8(ABL / "idle_cam3__viz_fwidth.png")
print("\nidle_cam3 viz_fwidth (R=fwidth(vLocalZ), G=fwidth(vLocalY), B=zEdgeFeather) at x=960:")
for y in range(340, 720, 20):
    r, g, b = vfw[y, 960]
    if r + g + b > 0:
        print(f"  y={y:4d}: R(pxZ)={r:3d} ({r/255:.3f}) G(pxY)={g:3d} B(zFeather)={b:3d} ({b/255:.3f})")

# Check drop_cam3 and drop4_cam3 with debris hidden (nodebris)!
print("\n=== DETAILED CHECK 4: UNOCCLUDED DROP & DROP4 (nodebris) ===")
for state in ["drop", "drop4"]:
    ndb = load_u8(ABL / f"{state}_cam3__nodebris.png")
    base = load_u8(R2 / f"{state}_cam3.png")
    print(f"\n{state}_cam3__nodebris vs baseline:")
    print("  baseline:", edge_stats(base))
    print("  nodebris:", edge_stats(ndb))
    # Print vertical scanline at x=960 around y=560..640
    ce_ndb = ce_of(ndb)
    print(f"  nodebris x=960 CE (y=560..636 step 4): {[int(ce_ndb[y, 960]) for y in range(560, 640, 4)]}")
    # Print horizontal scanline at y=535 (x=800..1120 step 8)
    print(f"  nodebris y=535 CE (x=800..1120 step 8): {[int(ce_ndb[535, x]) for x in range(800, 1121, 8)]}")
