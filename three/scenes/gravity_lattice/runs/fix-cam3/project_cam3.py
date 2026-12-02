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
META = json.loads((SCENE / "out-r2/capture_meta.json").read_text())

def project_point(pt, cam_pos, cam_target, fov_deg=50.0, w=1920, h=1080):
    p = np.array(pt, dtype=np.float64)
    c = np.array(cam_pos, dtype=np.float64)
    t = np.array(cam_target, dtype=np.float64)
    fwd = t - c
    fwd /= np.linalg.norm(fwd)
    ref_up = np.array([0.0, 0.0, -1.0]) if abs(fwd[1]) > 0.96 else np.array([0.0, 1.0, 0.0])
    right = np.cross(fwd, ref_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    d = p - c
    zc = float(np.dot(d, fwd))
    xc = float(np.dot(d, right))
    yc = float(np.dot(d, up))
    if zc <= 0.1:
        return None
    f = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
    aspect = w / h
    ndc_x = (xc / zc) * (f / aspect)
    ndc_y = (yc / zc) * f
    sx = (ndc_x * 0.5 + 0.5) * w
    sy = (0.5 - ndc_y * 0.5) * h
    return (round(sx, 1), round(sy, 1), round(zc, 1))

# Extract cam3 state from capture_meta.json
cam3_recs = {r["state"]: r for r in META["stillRecords"] if r["cam"] == 3}

print("=== 3D PROJECTION OF DATUM SHEETS IN CAM 3 ===")
for state in ["idle", "build", "breakdown", "drop", "drop4"]:
    rec = cam3_recs[state]
    dy = rec["datumY"]
    dTrack = max(-15.0, min(80.0, dy))
    # Nominal cam3 position/target (ignoring small drift amplitude)
    cam_pos = [0.0, 228.0, 26.0]
    cam_target = [0.0, -58.0 + dTrack * 0.32, -72.0 - dTrack * 0.22]
    print(f"\n--- {state}_cam3 (datumY={dy:.2f}, camPos={cam_pos}, camTarget={[round(v,1) for v in cam_target]}) ---")
    pts = [
        ("Role1_z=-86(mesh_far)",    [0, dy, -86]),
        ("Role1_z=-72(vLocZ=-26)",   [0, dy, -72]),
        ("Role1_z=-46(vLocZ=0)",     [0, dy, -46]),
        ("Role1_z=-20(vLocZ=+26)",   [0, dy, -20]),
        ("Role1_z=-18(mesh_near)",   [0, dy, -18]),
        ("Role1_x=-22.2_z=-46",      [-22.2, dy, -46]),
        ("Role1_x=+22.2_z=-46",      [+22.2, dy, -46]),
        ("Role1_x=-27_z=-46",        [-27.0, dy, -46]),
        ("Role1_x=+27_z=-46",        [+27.0, dy, -46]),
        ("Role1_x=-15.2_z=-46",      [-15.2, dy, -46]),
        ("Role1_x=+15.2_z=-46",      [+15.2, dy, -46]),
        ("Role0_z=-30_top(dy+5)",    [0, dy + 5, -30]),
        ("Role0_z=-30_mid(dy)",      [0, dy, -30]),
        ("Role0_z=-30_bot(dy-5)",    [0, dy - 5, -30]),
        ("Wall_inner_x=-21.5_y=200_z=-50", [-21.5, 200, -50]),
        ("Wall_inner_x=-21.5_y=120_z=-50", [-21.5, 120, -50]),
        ("Wall_inner_x=-21.5_y=dy_z=-50",  [-21.5, dy, -50]),
        ("Wall_inner_x=+21.5_y=dy_z=-50",  [+21.5, dy, -50]),
        ("Wall_inner_x=-21.5_y=dy_z=-20",  [-21.5, dy, -20]),
        ("Wall_inner_x=-21.5_y=dy_z=-72",  [-21.5, dy, -72]),
    ]
    for name, p in pts:
        pr = project_point(p, cam_pos, cam_target)
        # Also compute vDir.y
        to_cam = np.array(cam_pos) - np.array(p)
        vdir_y = to_cam[1] / np.linalg.norm(to_cam)
        print(f"  {name:<32}: screen={pr}  vDir.y={vdir_y:.4f}")

# Check exact horizontal extent of the glow block in idle, build, breakdown at several y rows!
print("\n=== EXACT HORIZONTAL & VERTICAL PROFILE IN BEAUTY vs VALUE (pre-bloom) ===")
for state in ["idle", "build", "breakdown"]:
    rgb = np.asarray(Image.open(R2_BEAUTY / f"{state}_cam3.png").convert("RGB"), dtype=np.int32)
    val = np.asarray(Image.open(OUT_VALUE / f"{state}_cam3.png").convert("RGB"), dtype=np.int32)[..., 0]
    ce = np.maximum(0, rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]))
    print(f"\n--- {state}_cam3 ---")
    # Scan horizontal slice at peak_y across x = 800..1120 (step 4, plus 1px around edges)
    peak_y = int(np.argmax(ce[:, 960]))
    print(f"  Horizontal at y={peak_y} (x=800..1120):")
    # Find transitions
    for x in range(815, 1105):
        if abs(int(ce[peak_y, x]) - int(ce[peak_y, x-1])) >= 8 or x in (820, 830, 850, 860, 870, 880, 900, 960, 1020, 1040, 1050, 1070, 1085, 1090):
            r, g, b = rgb[peak_y, x]
            print(f"    x={x:4d}: RGB=({r:3d},{g:3d},{b:3d}) CE={ce[peak_y,x]:3d} val={val[peak_y,x]:3d}")

    # Now trace the lower boundary of the glow across x = 820..1100!
    # For each x, find y where CE drops from >=15 to <=5, AND also look at val[y, x]
    print(f"  Lower edge trace (y in 540..640) every 10px for x=820..1100:")
    for x in range(820, 1101, 10):
        col_ce = ce[520:640, x]
        col_val = val[520:640, x]
        col_r = rgb[520:640, x, 0]
        # last y with CE >= 10
        idx10 = np.where(col_ce >= 10)[0]
        idx3 = np.where(col_ce >= 3)[0]
        if len(idx10):
            y10 = 520 + int(idx10[-1])
            y3 = 520 + int(idx3[-1]) if len(idx3) else y10
            # check 1px drop at y10
            c_seq = [int(ce[y, x]) for y in range(y10 - 2, min(1080, y10 + 5))]
            v_seq = [int(val[y, x]) for y in range(y10 - 2, min(1080, y10 + 5))]
            r_seq = [int(rgb[y, x, 0]) for y in range(y10 - 2, min(1080, y10 + 5))]
            print(f"    x={x:4d}: y(CE>=10)={y10} y(CE>=3)={y3} gap={y3-y10:2d}px  CE={c_seq}  val={v_seq}  R={r_seq}")
        else:
            print(f"    x={x:4d}: (no CE>=10 in 520..640) maxCE={col_ce.max()} maxR={col_r.max()}")
PY
