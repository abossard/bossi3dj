"""Check that `beacons.collect` (the far image of the Blender scene) gives the same bytes as in a Git revision, on the
batches of a city package.

Usage: .venv/bin/python three/scenes/synth_borg/tools/approach_collect_check.py --package <folder> [--revision HEAD]
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True

import approach_far  # noqa: E402
import approach_measure as measure  # noqa: E402
import city_package  # noqa: E402
from synth_borg import beacons, neighbourhood  # noqa: E402
from synth_borg.materials import LAMP  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--revision", default="HEAD")
    args = parser.parse_args()
    measure.PACKAGE = args.package
    source = subprocess.run(["git", "show", f"{args.revision}:blender/scenes/synth_borg/beacons.py"], check=True,
                            capture_output=True, text=True, cwd=city_package.ROOT).stdout
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "beacons.py"
        path.write_text(source)
        spec = importlib.util.spec_from_file_location("synth_borg.beacons_before", path)
        before = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(before)
    manifest = json.loads((args.package / "manifest.json").read_text())
    objects = type("Scene", (), {"objects": approach_far.scene(manifest)})
    raw = neighbourhood.network(city_package.WIDTH)
    old, new = (module.collect(objects, LAMP, 2048, raw) for module in (before, beacons))
    report = dict(revision=args.revision, objects=len(objects.objects), image_bit_equal=bool(np.array_equal(old, new)))
    print(json.dumps(report))
    return 0 if report["image_bit_equal"] else 1

if __name__ == "__main__":
    sys.exit(main())
