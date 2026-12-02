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

# 1. Where did far2000 differ from baseline?
base_i = load_u8(R2 / "idle_cam3.png")
far_i = load_u8(ABL / "idle_cam3__far2000.png")
diff_far = np.abs(base_i - far_i).max(axis=-1)
ys, xs = np.where(diff_far >= 5)
print(f"far2000 diff>=5 count={len(ys)} (total pixels={1920*1080}), maxDiff={diff_far.max()}")
if len(ys):
    print(f"  far2000 diff>=5 bbox: x=[{xs.min()}..{xs.max()}], y=[{ys.min()}..{ys.max()}]")
    # sample 5 points
    for k in np.argsort(-diff_far[ys, xs])[:5]:
        yy, xx = int(ys[k]), int(xs[k])
        print(f"    ({xx},{yy}): base={tuple(int(v) for v in base_i[yy,xx])} far2000={tuple(int(v) for v in far_i[yy,xx])}")

# 2. Inspect exact shape of Role 1.0 in idle_cam3__datum_only_nobloom AND idle_cam3__solo_role0!
print("\n=== IDLE_CAM3: ROLE 1 ONLY (datum_only_nobloom) vs ROLE 0 vs NO_DATUM_MESH ===")
donb = load_u8(ABL / "idle_cam3__datum_only_nobloom.png")
r0_i = load_u8(ABL / "idle_cam3__solo_role0.png")
r1_i = load_u8(ABL / "idle_cam3__solo_role1.png")
ndm_i = load_u8(ABL / "idle_cam3__no_datum_mesh.png")

# Inspect Role 1 horizontal profile at y = 510, 530, 550, 570, 590 (x=825..860 and x=1060..1095)
print("idle_cam3__datum_only_nobloom LEFT edge (x=828..850) Blue values:")
for y in [505, 520, 540, 550, 565, 580, 595, 628]:
    row = [int(donb[y, x, 2]) for x in range(828, 851)]
    print(f"  y={y:3d}: {row}")
print("idle_cam3__datum_only_nobloom RIGHT edge (x=1068..1090) Blue values:")
for y in [505, 520, 540, 550, 565, 580, 595, 628]:
    row = [int(donb[y, x, 2]) for x in range(1068, 1091)]
    print(f"  y={y:3d}: {row}")

# Inspect vertical profile at x=850, 900, 960, 1020, 1070 in idle_cam3__solo_role1 vs idle_cam3 (baseline)
print("\nidle_cam3__solo_role1 vs baseline vertical tail (y=580..636 step 2) at x=850, 960, 1070:")
for xp in [850, 960, 1070]:
    b_base = [int(ce_of(base_i)[y, xp]) for y in range(580, 638, 2)]
    b_r1   = [int(ce_of(r1_i)[y, xp]) for y in range(580, 638, 2)]
    b_r0   = [int(ce_of(r0_i)[y, xp]) for y in range(580, 638, 2)]
    print(f"  x={xp} base : {b_base}")
    print(f"  x={xp} role1: {b_r1}")
    print(f"  x={xp} role0: {b_r0}")

# 3. Inspect exact 2D ASCII map of CE in build_cam3: baseline vs nodepth vs datum_only_nobloom
CHARS = " .:-=+*#%@"
def small_map(rgb, x0=820, x1=1100, y0=480, y1=640, sx=4, sy=4):
    ce = ce_of(rgb)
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

print("\n=== BUILD_CAM3 CE 4x4 MAP (x=820..1100, y=480..640): BASELINE ===")
print(small_map(load_u8(R2 / "build_cam3.png")))
print("\n=== BUILD_CAM3 CE 4x4 MAP (x=820..1100, y=480..640): NODEPTH ===")
print(small_map(load_u8(ABL / "build_cam3__nodepth.png")))

print("\n=== BREAKDOWN_CAM3 CE 4x4 MAP (x=836..1084, y=492..636): BASELINE ===")
print(small_map(load_u8(R2 / "breakdown_cam3.png"), 836, 1084, 492, 636))
print("\n=== BREAKDOWN_CAM3 CE 4x4 MAP (x=836..1084, y=492..636): NODEPTH ===")
print(small_map(load_u8(ABL / "breakdown_cam3__nodepth.png"), 836, 1084, 492, 636))

print("\n=== IDLE_CAM3 CE 4x4 MAP (x=816..1104, y=480..640): BASELINE ===")
print(small_map(base_i, 816, 1104, 480, 640))
print("\n=== IDLE_CAM3 CE 4x4 MAP (x=816..1104, y=480..640): SOLO_ROLE1 ===")
print(small_map(r1_i, 816, 1104, 480, 640))
print("\n=== IDLE_CAM3 CE 4x4 MAP (x=816..1104, y=480..640): NO_DATUM_MESH (slab bounce only) ===")
print(small_map(ndm_i, 816, 1104, 480, 640))
