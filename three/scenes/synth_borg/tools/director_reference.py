"""Write the reference camera poses of the Python Director (project/director/proof/PROOF.md).

    .venv/bin/python three/scenes/synth_borg/tools/director_reference.py OUT [--seed 1] [--seconds 180] [--rate 30]
        [--inputs FILE] [--wake-float64]

Runs Fabric(seed) and Director(seed) as Display.frame does (runtime.py:169-177): at each picture update
`fabric.advance(1 / rate, c)`, then `director.frame(1 / rate, fabric, c)`. The controls are the contract defaults
(sim_trace.controls); --inputs changes them at fixed picture updates (JSON: {"changes": [[update, {name: value}]]}).
At rate 30 with no inputs, the run is the trace of simulation-core: one advance(1/30) for each step.
Writes into OUT:
- poses.json: the record form of tools/approach_path.py (frozen inputs, sources, columns, rows). One row for each
  picture update: time, step, view, eye x y z and aim x y z in 64-bit world metres, lens in mm, roll in rad.
- vehicles.f64, flocks.f64: the trace rows of project/simulation-core/proof/TRACE.md, row k after step k.
- flock0.f64: the centre of flock 0, the mean of its 128 swarm points (fabric.py:218-229) in float64, row k after step k.
--wake-float64 is a probe of the noise floor: the Director reads the flock wake as float64, not float32 (a wrapper
around the Fabric; camera.py is not changed).
Changes nothing in blender/, binds no port and starts no Blender.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE)]

from sim_trace import controls  # noqa: E402  (also puts blender/scenes on the path)
from synth_borg import camera, fabric  # noqa: E402

COLUMNS = ["time", "step", "view", "eye_x", "eye_y", "eye_z", "aim_x", "aim_y", "aim_z", "lens", "roll"]
SOURCES = ("blender/scenes/synth_borg/camera.py", "blender/scenes/synth_borg/fabric.py",
           "blender/scenes/synth_borg/traffic.py", "blender/scenes/synth_borg/layout.py", "osc/contract.json")


def digest(data):
    return hashlib.sha256(data).hexdigest()


class WideWake:
    """The Fabric, seen by the Director with the wake as float64 (probe of the noise floor)."""
    def __init__(self, f):
        self._f = f

    def __getattr__(self, name):
        value = getattr(self._f, name)
        return value.astype(np.float64) if name == "wake" else value


def run(seed, seconds, rate, changes, wide=False):
    c = controls()
    f = fabric.Fabric(seed)
    d = camera.Director(f.seed)
    fleet = f.traffic.vehicles
    steps = seconds * 30
    vehicles = np.zeros((steps + 1, len(fleet), 3), np.float64)
    flocks = np.zeros((steps + 1, len(f.flocks), 3), np.float64)
    centre = np.zeros((steps + 1, 3), np.float64)

    def sample(row):
        vehicles[row] = [(v.x, v.y, v.h) for v in fleet]
        flocks[row] = f.wake[:, f.head]
        centre[row] = f.swarm[0].astype(np.float64).mean(axis=0)

    sample(0)
    pending = dict((n, values) for n, values in changes)
    rows = []
    for n in range(1, seconds * rate + 1):
        c.update(pending.get(n, {}))
        before = f.ticks
        f.advance(1 / rate, c)
        for row in range(before + 1, f.ticks + 1):
            assert row == f.ticks, "one step at most for each picture update"
            sample(row)
        eye, aim, lens, roll = d.frame(1 / rate, WideWake(f) if wide else f, c)
        rows.append([n / rate, f.ticks, d.which, *map(float, eye), *map(float, aim), float(lens), float(roll)])
    assert f.ticks == steps, (f.ticks, steps)
    return c, rows, vehicles, flocks, centre


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--seconds", type=int, default=180)
    parser.add_argument("--rate", type=int, default=30)
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--wake-float64", action="store_true")
    args = parser.parse_args()
    changes = json.loads(args.inputs.read_text())["changes"] if args.inputs else []
    defaults = controls()
    _, rows, vehicles, flocks, centre = run(args.seed, args.seconds, args.rate, changes, args.wake_float64)
    args.out.mkdir(parents=True, exist_ok=True)
    trace = {"vehicles.f64": vehicles.astype("<f8").tobytes(), "flocks.f64": flocks.astype("<f8").tobytes(),
             "flock0.f64": centre.astype("<f8").tobytes()}
    for name, data in trace.items():
        (args.out / name).write_bytes(data)
    data = {
        "format": "synth-borg-director-poses/1",
        "made_by": "three/scenes/synth_borg/tools/director_reference.py",
        "rule": {"shot": "camera.Director.frame (camera.py:121-152) after fabric.advance, as runtime.py:169-177",
                 "camera": "eye looks at aim along -Z, Y up towards world z, then roll about the view axis (runtime.py:177-179)",
                 "lens": "mm on a 36 mm sensor, fit to the width (frame.js SENSOR)",
                 "view": "index into camera.SHOTS"},
        "frozen": {"seed": args.seed, "controls": defaults, "changes": changes, "rate": args.rate,
                   "seconds": args.seconds, "wake_float64": args.wake_float64, "director_time_start": 0., "time_scale": .45 + 2.2 * defaults["cam_speed"]},
        "frames": {"world": "metres, planet centre (0, 0, -16000), radius 16000",
                   "trace": "vehicles.f64 and flocks.f64, project/simulation-core/proof/TRACE.md; flock0.f64, the mean of the swarm points of flock 0; `step` is the row"},
        "sources": {name: digest((ROOT / name).read_bytes()) for name in SOURCES},
        "trace": {name: digest(data) for name, data in trace.items()},
        "shots": list(camera.SHOTS),
        "columns": COLUMNS,
        "rows": rows,
    }
    text = json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"
    (args.out / "poses.json").write_text(text)
    print(json.dumps({"out": str(args.out), "updates": len(rows), "poses_sha256": digest(text.encode()),
                      **{f"{k}_sha256": v for k, v in data["trace"].items()}}))


if __name__ == "__main__":
    main()
