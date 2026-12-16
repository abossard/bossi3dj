"""Negative controls of the one command of far-lights (review-1 finding 5): the command on faulted copies of a run.

    .venv/bin/python three/scenes/synth_borg/tools/far_lights_negative.py RUN OUT

RUN is a run of tools/far_lights.py (frames/ and measure/). For each case, OUT/<case> gets hard links of the frames
and measures of RUN; a faulted file is a new copy, so RUN does not change. Then far_lights.py runs with --skip-frames
--skip-measure. Cases: `clean` (no fault, exits as RUN), `swapped_switch_19k` (geometry and far frames of the switch at
19 km swapped), `zero_glow_district` (base-street is the glow-off frame, base-roof is the district-off frame),
`orbit_far0_eq_orbit` (the far-off control frame is the frame with far on: review-2 negative control 7). Every
faulted case must exit 1. Prints the exit code of each case and exits 1 if one is wrong.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CASES = {
    "clean": {},
    "swapped_switch_19k": {"w0-h19000.lin.f32": "w1-h19000.lin.f32", "w1-h19000.lin.f32": "w0-h19000.lin.f32"},
    "zero_glow_district": {"base-street.lin.f32": "glow0-street.lin.f32", "base-street.png": "glow0-street.png",
                           "base-roof.lin.f32": "district0-roof.lin.f32", "base-roof.png": "district0-roof.png"},
    "orbit_far0_eq_orbit": {"orbit-far0.png": "orbit.png"},
}


def copy_run(run, case, faults):
    if case.exists():
        shutil.rmtree(case)
    for sub in ("frames", "measure"):
        for src in (run / sub).rglob("*"):
            dst = case / src.relative_to(run)
            if src.is_dir():
                dst.mkdir(parents=True, exist_ok=True)
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.name in faults:
                shutil.copyfile(run / sub / faults[src.name], dst)
            else:
                os.link(src, dst)


def main():
    run, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    result = {}
    for name, faults in CASES.items():
        case = out / name
        copy_run(run, case, faults)
        with open(out / f"{name}.txt", "w") as log:
            code = subprocess.run([sys.executable, str(ROOT / "three/scenes/synth_borg/tools/far_lights.py"), "--out", str(case),
                                   "--skip-frames", "--skip-measure"], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
        lines = json.loads((case / "far_lights.json").read_text())["lines"]
        result[name] = {"exit": code, "lines_not_met": sorted(k for k, v in lines.items() if not v["met"])}
    ok = all(v["exit"] == 1 for k, v in result.items() if k != "clean")
    result["faulted_cases_exit_1"] = ok
    print(json.dumps(result, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
