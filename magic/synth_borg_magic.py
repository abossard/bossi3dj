"""Build the SYNTH-BORG Magic project from the live control table."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.live import input_project


def project():
    rows = json.loads((ROOT/"osc/contract.json").read_text())["controls"]
    return input_project([r for r in rows if "borg" in (r["blender"] or {}).get("scenes", [])], city=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT/"magic/projects/synth_borg.magic")
    path = parser.parse_args().out
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(project())
    print(path)
