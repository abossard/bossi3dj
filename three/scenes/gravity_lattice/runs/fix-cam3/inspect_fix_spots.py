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

T = Path("three/scenes/gravity_lattice/runs/fix-cam3/test_fix")

def load_u8(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int32)

def spot(name, fname, cx, cy, rad=4):
    rgb = load_u8(T / fname)
    print(f"\n--- {name} ({cx},{cy}) ---")
    for y in range(cy - rad, cy + rad + 1):
        row = []
        for x in range(cx - rad, cx + rad + 1):
            r, g, b = rgb[y, x]
            ce = max(0, b - max(r, g))
            row.append(f"{r:3d},{g:3d},{b:3d}({ce:2d})")
        print(f"y={y:3d}: " + " | ".join(row))

spot("drop_cam3 (945,491)", "drop_cam3__beauty.png", 945, 491, 4)
spot("drop4_cam3 (930,673)", "drop4_cam3__beauty.png", 930, 673, 4)
spot("drop4_cam3_nodebris (804,418)", "drop4_cam3__nodebris.png", 804, 418, 4)
spot("drop4_cam3_nodebris (1124,558)", "drop4_cam3__nodebris.png", 1124, 558, 4)

# Inspect LeftTop_#8 [670..886, 0..146] in build_cam3__beauty.png
bc = load_u8(T / "build_cam3__beauty.png")
print("\nbuild_cam3__beauty LeftTop_#8 (x=670..880 step 12, y=20..140 step 20) R values:")
for y in range(20, 141, 20):
    print(f"  y={y:3d}: {[int(bc[y, x, 0]) for x in range(670, 881, 12)]}")
print("\nbuild_cam3__beauty LeftMid_#4 (x=580..860 step 16, y=240..500 step 30) R values:")
for y in range(240, 501, 30):
    print(f"  y={y:3d}: {[int(bc[y, x, 0]) for x in range(580, 861, 16)]}")
