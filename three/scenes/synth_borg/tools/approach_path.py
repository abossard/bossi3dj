"""Write the frozen path of the Approach, from orbit to Night Exchange and back, as data.

The path is the shot `Approach` of the camera generator (blender/scenes/synth_borg/camera.py):
- down: the Director plays the shot after Orbit for 23 s with q = 1 - ease(age / 23) (camera.py:138, 141, 149-150);
- back: the generator has no way back. The path plays the same rule mirrored, q = ease(age / 23).
Each picture update gives `camera.descent(q, t)`: eye and aim in 64-bit world metres, lens in mm, roll in rad.
The Director time t runs at 1 s per second: dt is scaled by .45 + 2.2 * cam_speed (camera.py:122), 1.0 at the
default 0.25. The output holds no time of day and no path of this machine, so two runs give the same bytes.

Usage: .venv/bin/python three/scenes/synth_borg/tools/approach_path.py [--out FILE]
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
ITEM = ROOT / "three/scenes/synth_borg/project/approach"
PACKAGE = ROOT / "three/scenes/synth_borg/project/city-package/artifacts/package"
sys.path[:0] = [str(ROOT / "blender/scenes"), str(ROOT / "blender")]

from synth_borg import camera  # noqa: E402
from synth_borg.fabric import CENTRE, RADIUS  # noqa: E402

RATE = 60            # picture updates each second
LENGTH = 23.         # s, camera.py:141: `self.length=23 if self.which==2`
START = 0.           # s, Director time at the start of the shot (frozen input)
COLUMNS = ["time", "q", "height", "eye_x", "eye_y", "eye_z", "aim_x", "aim_y", "aim_z", "lens", "roll"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_controls():
    rows = json.loads((PACKAGE / "controls.json").read_text())["rows"]
    return {r["address"]: r["default"] for r in rows}


def path_rows(speed):
    scale = .45 + 2.2 * speed                          # camera.py:122
    steps = round(LENGTH * RATE)
    rows = []
    for n in range(2 * steps + 1):
        age = min(n, steps) / RATE * scale if n <= steps else (n - steps) / RATE * scale
        q = 1 - camera.ease(age / LENGTH) if n <= steps else camera.ease(age / LENGTH)
        t = START + n / RATE * scale
        eye, aim, lens, roll = camera.descent(q, t)
        height = math.dist(eye, CENTRE) - RADIUS
        rows.append([n / RATE, q, height, *eye, *aim, lens, roll])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=ITEM / "traces/path.json")
    args = parser.parse_args()
    controls = frozen_controls()
    speed = controls["/vj/cam_speed"]
    rows = path_rows(speed)
    sources = {name: digest(ROOT / name) for name in (
        "blender/scenes/synth_borg/camera.py", "blender/scenes/synth_borg/fabric.py",
        "three/scenes/synth_borg/project/city-package/artifacts/package/controls.json")}
    data = {
        "format": "synth-borg-approach-path/1",
        "made_by": "three/scenes/synth_borg/tools/approach_path.py",
        "rule": {"shot": "camera.descent (camera.py:20-29)", "down": "q = 1 - ease(age / 23), camera.py:149-150",
                 "back": "q = ease(age / 23), the down rule mirrored (no generator rule)",
                 "camera": "eye looks at aim along -Z, Y up towards world z, then roll about the view axis (runtime.py:177-179)",
                 "lens": "mm on a 36 mm sensor, fit to the width (frame.js SENSOR)"},
        "frozen": {"seed": json.loads((PACKAGE / "manifest.json").read_text())["seed"], "controls": controls,
                   "rate": RATE, "length": LENGTH, "director_time_start": START, "time_scale": .45 + 2.2 * speed},
        "frames": {"world": "metres, planet centre (0, 0, -16000), radius 16000"},
        "sources": sources,
        "columns": COLUMNS,
        "turn": round(LENGTH * RATE),
        "rows": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, sort_keys=True, separators=(",", ":"))
    args.out.write_text(text + "\n")
    low = min(range(len(rows)), key=lambda i: rows[i][2])
    print(f"{args.out}: {len(rows)} picture updates, {rows[-1][0]:.3f} s, height {rows[0][2]:.1f} m -> "
          f"{rows[low][2]:.1f} m (update {low}) -> {rows[-1][2]:.1f} m, sha256 {hashlib.sha256((text + chr(10)).encode()).hexdigest()}")


if __name__ == "__main__":
    main()
