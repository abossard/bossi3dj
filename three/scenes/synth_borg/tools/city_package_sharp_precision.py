"""How many sharp edges of the angle rule depend on float precision, with no Blender.

    .venv/bin/python three/scenes/synth_borg/tools/city_package_sharp_precision.py

For each static batch with an angle rule (build.py:66-69) and the Rim, count the sharp edges of the package rule
(PACKAGE.md section 5) twice: with float64 world positions (the package) and with the positions rounded to
float32 (as Blender stores them). Compare both with the sharp_edge count of the built scene in
project/city-package/traces/run-1-blend.json (tools/city_package_compare.py). Writes
project/city-package/traces/sharp-precision.json.
"""
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import city_package as cp  # noqa: E402

TRACES = cp.ITEM / "traces"


def main():
    blend = {r["batch"]: r["blender"]["sharp_edges"] for r in json.loads((TRACES / "run-1-blend.json").read_text())["rows"]}
    batches = cp.architecture.static_batches()
    cp.supports.brace(batches)
    rows = {}
    for label, b, bend in [(label, b, True) for label, b in batches.items()] + [("Rim", cp.seam.build(cp.WORLD), False)]:
        sides, corners = cp.faces_arrays(b.f)
        smooth, angle = cp.static_shading(label, b.m, sides)
        if smooth is None:
            continue
        flat = np.asarray(b.v, np.float64).reshape(-1, 3)
        world = cp.curve(flat) if bend else flat
        every = np.ones(len(sides), bool)
        rows[label] = dict(blender=blend.get("local/" + label),
                           float64=cp.shade(world, corners, sides, every, angle)["stats"]["sharp_by_angle"],
                           float32=cp.shade(world.astype(np.float32).astype(np.float64), corners, sides, every,
                                            angle)["stats"]["sharp_by_angle"])
    summary = dict(batches=len(rows),
                   float64_equal=sum(r["blender"] == r["float64"] for r in rows.values()),
                   float32_equal=sum(r["blender"] == r["float32"] for r in rows.values()),
                   float64_vs_float32_different=sum(r["float64"] != r["float32"] for r in rows.values()),
                   different={k: r for k, r in rows.items() if len({r["blender"], r["float64"], r["float32"]}) > 1})
    (TRACES / "sharp-precision.json").write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
