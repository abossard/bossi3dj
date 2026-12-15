"""Select the roof pose of /vj/cam 2 by numbers: lit share and edge share of a still of each candidate.

    .venv/bin/python three/scenes/synth_borg/tools/kit_scene_roof_pick.py --out DIR [--owner NAME]

One GPU job (tools/gpu_lock.py, it takes the lock itself). For each candidate (stored poses of
studio/local/synth-borg/flight), it writes the candidate into the roof row of frame.js, builds, and renders the roof
still with borg_page.mjs (?still=1&t=2&seed=7&sway=0) into DIR/<candidate>/. At the end it writes the roof row back
as it was and builds again.
Per candidate (luminance on 0..255, Rec. 709): lit = share over 12 (the black bar of docs/synth-borg.md), edges =
share of pixels with a step over 8 to the right or below, score = lit x edges. A flat face scores low on edges, an
unlit view low on lit. Writes DIR/roof_pick.json and prints it, best score first.
"""
import argparse
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
FRAME = os.path.join(ROOT, "three/scenes/synth_borg/frame.js")
ROW = re.compile(r'^  \{ name: "roof", .*\},$', re.M)
CANDIDATES = [  # file, name, lon, lat, height, yaw, pitch, lens: copied from studio/local/synth-borg/flight
    ("rise.json", "tower-roof", 1.943231, 4.972383, 535, 2, -54, 25),
    ("rise.json", "tower-rise", 1.943231, 4.972383, 1380, 2, -78, 25),
    ("route.json", "bridge-tower", 1.863707, 5.112335, 13, 359, 34, 24),
    ("route.json", "deck-outside", -2.916454, -7.912072, 30, 247, -54, 26),
    ("layers.json", "layers-low-level", -2.123984, -1.658752, 128, 34.84, 0, 26),
    ("layers.json", "layers-low-oblique", 2.93363, 4.863237, 205, 200.27, -26, 27),
    ("layers.json", "layers-middle-oblique", -5.719733, 1.381724, 530, 100.38, -37, 29),
]


def numbers(path):
    y = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) @ (0.2126, 0.7152, 0.0722)
    step = np.zeros(y.shape, bool)
    step[:, :-1] |= np.abs(np.diff(y, axis=1)) > 8
    step[:-1, :] |= np.abs(np.diff(y, axis=0)) > 8
    lit, edges = float((y > 12).mean()), float(step.mean())
    return {"lit": round(lit, 4), "edges": round(edges, 4), "score": round(lit * edges, 5)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--owner", default="borg-scene-2")
    a = ap.parse_args()
    if not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
        sys.exit(subprocess.call(["python3", os.path.join(ROOT, "tools/gpu_lock.py"), "run", "--owner", a.owner, "--",
                                  sys.executable] + sys.argv))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    original = open(FRAME).read()
    (row,) = ROW.findall(original)
    results = []
    try:
        for file, name, lon, lat, height, yaw, pitch, lens in CANDIDATES:
            cand = (f'  {{ name: "roof", from: "{file} {name}", lon: {lon}, lat: {lat}, height: {height}, '
                    f'yaw: {yaw}, pitch: {pitch}, lens: {lens} }},')
            open(FRAME, "w").write(original.replace(row, cand))
            subprocess.check_call(["node", "three/kit/build.mjs", "three/scenes/synth_borg"], cwd=ROOT,
                                  stdout=subprocess.DEVNULL)
            folder = os.path.join(out, name)
            with open(folder + ".txt", "w") as log:
                code = subprocess.call(["node", "three/scenes/synth_borg/tools/borg_page.mjs", "--out", folder,
                                        "--poses", "roof", "--query", "sway=0"], cwd=ROOT, stdout=log,
                                       stderr=subprocess.STDOUT)
            state = json.load(open(os.path.join(folder, "roof.json"))) if code == 0 else {}
            results.append({"from": f"{file} {name}", "exit": code,
                            "complete": state.get("state", {}).get("borg", {}).get("complete"),
                            **(numbers(os.path.join(folder, "roof.png")) if code == 0 else {})})
    finally:
        open(FRAME, "w").write(original)
        subprocess.check_call(["node", "three/kit/build.mjs", "three/scenes/synth_borg"], cwd=ROOT,
                              stdout=subprocess.DEVNULL)
    results.sort(key=lambda r: -r.get("score", -1))
    with open(os.path.join(out, "roof_pick.json"), "w") as f:
        json.dump(results, f, indent=1)
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    sys.exit(main())
