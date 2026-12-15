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

def inspect_spot(name, p, cx, cy, rad=5):
    rgb = load_u8(p)
    print(f"\n--- {name} around ({cx}, {cy}) ---")
    for y in range(cy - rad, cy + rad + 1):
        cells = []
        for x in range(cx - rad, cx + rad + 1):
            r, g, b = rgb[y, x]
            ce = max(0, b - max(r, g))
            cells.append(f"{r:3d},{g:3d},{b:3d}({ce:2d})")
        print(f"y={y:3d}: " + " | ".join(cells))

# 1. idle_cam3 (822, 392) and (1102, 617) -> from no_datum_mesh (wall cobaltSlice)
inspect_spot("idle_cam3 wall slice (822,392)", R2 / "idle_cam3.png", 822, 392, 3)
inspect_spot("idle_cam3 wall slice (1102,617)", R2 / "idle_cam3.png", 1102, 617, 3)
# 2. idle_cam3 Role 1 right edge (1085, 540) and Role 0 bottom bar (850, 628)
inspect_spot("idle_cam3 Role1 right edge (1085,540)", R2 / "idle_cam3.png", 1085, 540, 3)
inspect_spot("idle_cam3 Role0 bar (850,628)", R2 / "idle_cam3.png", 850, 628, 3)
# 3. build_cam3 jagged edge (880, 588) and (1041, 550) and (899, 520) and (777, 709)
inspect_spot("build_cam3 jagged bot (880,588)", R2 / "build_cam3.png", 880, 588, 3)
inspect_spot("build_cam3 step (1041,550)", R2 / "build_cam3.png", 1041, 550, 3)
inspect_spot("build_cam3 left cut (899,520)", R2 / "build_cam3.png", 899, 520, 3)
inspect_spot("build_cam3 lower sliver (777,709)", R2 / "build_cam3.png", 777, 709, 3)
# 4. breakdown_cam3 corner (866, 601) and right edge (1048, 538)
inspect_spot("breakdown_cam3 corner (866,601)", R2 / "breakdown_cam3.png", 866, 601, 3)
inspect_spot("breakdown_cam3 right cut (1048,538)", R2 / "breakdown_cam3.png", 1048, 538, 3)
# 5. drop_cam3 (932, 491) -> is that a falling cluster?
inspect_spot("drop_cam3 (932,491)", R2 / "drop_cam3.png", 932, 491, 3)
inspect_spot("drop_cam3_nodebris (932,491)", ABL / "drop_cam3__nodebris.png", 932, 491, 3)
inspect_spot("drop_cam3_nodebris Role0 bar (960,618)", ABL / "drop_cam3__nodebris.png", 960, 618, 4)
