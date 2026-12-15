"""Write the reference state trace of the Python Fabric (project/simulation-core/proof/TRACE.md).

    .venv/bin/python three/scenes/synth_borg/tools/sim_trace.py OUT [--seed 1] [--seconds 180]

Calls Fabric(seed).advance(1/30, controls) once for each step, with the contract defaults.
Writes header.json, events.jsonl, vehicles.f64, flocks.f64 and swarm.f32 into OUT.
Changes nothing in blender/, binds no port and starts no Blender.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "blender/scenes"), str(ROOT / "blender")]

from synth_borg import fabric  # noqa: E402

STEPS_PER_SECOND = 30


def controls():
    """The defaults of the borg rows, as runtime.controls reads them (runtime.py:30-32)."""
    rows = json.loads((ROOT / "osc/contract.json").read_text())["controls"]
    return {r["address"][4:]: r["default"] for r in rows if "borg" in (r.get("blender") or {}).get("scenes", [])}


def plain(value):
    """Tuples become lists, numpy scalars become Python numbers."""
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, np.generic):
        return value.item()
    return value


def line(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n"


def trace(out, seed, seconds):
    out.mkdir(parents=True, exist_ok=True)
    c = controls()
    f = fabric.Fabric(seed)
    steps = seconds * STEPS_PER_SECOND
    fleet = f.traffic.vehicles
    lines = []

    def record(event):
        lines.append(line(dict(kind=event["kind"], location=plain(event["location"]), payload=plain(event["payload"]),
                               source=event["source"], tick=f.ticks, time=event["time"])))

    f.subscribe("*", record)
    vehicles = np.zeros((steps + 1, len(fleet), 3), np.float64)
    flocks = np.zeros((steps + 1, len(f.flocks), 3), np.float64)
    swarm = np.zeros((seconds + 1, *f.swarm.shape), np.float32)

    def sample(row):
        vehicles[row] = [(v.x, v.y, v.h) for v in fleet]
        flocks[row] = f.wake[:, f.head]
        if row % STEPS_PER_SECOND == 0:
            swarm[row // STEPS_PER_SECOND] = f.swarm

    sample(0)
    for row in range(1, steps + 1):
        f.advance(fabric.STEP, c)
        assert f.ticks == row, (f.ticks, row)
        sample(row)
    header = dict(format=1, writer="python", seed=seed, step=fabric.STEP, steps=steps, seconds=seconds,
                  vehicles=len(fleet), flocks=len(f.flocks), controls=c, events=len(lines),
                  files={"vehicles.f64": list(vehicles.shape), "flocks.f64": list(flocks.shape),
                         "swarm.f32": list(swarm.shape)})
    (out / "header.json").write_text(line(header))
    (out / "events.jsonl").write_text("".join(lines))
    (out / "vehicles.f64").write_bytes(vehicles.astype("<f8").tobytes())
    (out / "flocks.f64").write_bytes(flocks.astype("<f8").tobytes())
    (out / "swarm.f32").write_bytes(swarm.astype("<f4").tobytes())
    return header


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--seconds", type=int, default=180)
    args = parser.parse_args()
    header = trace(args.out, args.seed, args.seconds)
    print(json.dumps(dict(out=str(args.out), steps=header["steps"], events=header["events"])))


if __name__ == "__main__":
    main()
