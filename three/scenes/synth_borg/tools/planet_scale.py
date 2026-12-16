"""The one proof command of the item planet-scale: each "Done when" line of TODO.md, with its evidence in OUT.

    .venv/bin/python three/scenes/synth_borg/tools/planet_scale.py --out DIR [--owner NAME]

One GPU job: the command takes the GPU lock (tools/gpu_lock.py) for all steps and gives it back at the end.
Steps, each with its raw output in DIR:
  1. build.txt, unit.txt   node three/kit/build.mjs three/scenes/synth_borg; node --test of the frame rule tests (FRAME_TESTS)
  2. shots.json            tools/planet_scale_shots.mjs: the wall on the far side seen from 1 m and from orbit, the 20 stops of
                           the descent and the street reference, the same 7 frames each (a stopped camera)
  3. production/           tools/planet_scale_page.mjs, the scene as it is: reversed depth buffer on
  4. fault-classic-depth/  the same shots with ?reversed=0 (the usual depth buffer): planted fault of line 2
  5. fault-jitter/         the wall shots with a camera that jumps by 1 mm in the second frame: planted fault of line 1
  6. air-on/               three equal frames of the reference and the two wall shots with the clouds on (no ?air=0): the numbers
                           that say why the other runs hold ?air=0. The clouds of air.js move with the time, so a stopped
                           camera sees changing frames. Not a gate.
Writes DIR/planet_scale.json and prints it. Exit 0 only when every step exited 0, both lines are met in `production`,
both planted faults are found (the check fails on them) and the other gates hold: no console error, every shot complete,
the depth range 0.18 m to 180 km in every shot, the float depth textures.

The numbers, for frames of the headless Chrome page (1920 x 1080, 8-bit):
  frames 0, 1, 2     the camera and the render inputs are the same. Consecutive frames must differ by no more than the
                     limit: LIMIT_FACTOR times the noise floor, the largest difference of the same pairs at the reference
                     (the street pose).
  frames 2, 3, 4, 5, 6   only the near plane changes (x 1.01, back, x 1.01, back), the camera stays. Depth values are then
                     quantised in another way: a pixel that changes is a depth-fight pixel, a pixel whose colour depends on the
                     depth resolution alone. The count may not pass the limit: LIMIT_FACTOR times the count at the reference.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
SCENE = "three/scenes/synth_borg"
LIT = (12, 0.05)         # a shot shows something: at least this share of pixels over this luminance (the bar of kit_scene_grab.py)
VISIBLE = 6              # max-channel difference of a visible change: the dither step of three/tests/kit_cdp.py IGN_DITHER_THRESH
QUERY = "air=0"          # the clouds move with the time (air.js): off, so that a stopped camera sees one picture
LOCKED = [(0, 1), (1, 2)]
STEPPED = [(2, 3), (3, 4), (4, 5), (5, 6)]
LIMIT_FACTOR = 2.0       # the limits are this many times the floors (the factor of three/tests/kit_cdp.py evaluate_against_floor); two page loads of the
                         # same pose differ by a few pixels, so a limit equal to the floor would fail by chance
WALLS = ["wall-far-side", "wall-far-side-orbit"]
# The tests of the frame rule (poses, camera-relative offsets, depth range, field of view) and of the poses of this item.
# The other tests of kit_scene.test.mjs (streaming, shaping) belong to the items that change those files.
FRAME_TESTS = "poses:|Exchange stays|camera-relative|depth range|vertical field|poseToward|the wall|the descent"


def run(cmd, log):
    with open(log, "w") as f:
        return subprocess.call(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)


def frame(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def pair(a, b):
    """Numbers of two frames: pixels that changed at all, pixels that changed by more than VISIBLE, mean and largest change,
    and the box [x0, y0, x1, y1] around the changed pixels."""
    d = np.abs(a - b)
    m = d.max(axis=2)
    ys, xs = np.nonzero(m)
    return {"changed": int(len(xs)), "visible": int((m > VISIBLE).sum()), "mad": round(float(d.mean()), 4), "max": int(m.max()),
            "where": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None}


def shot_numbers(run_dir, name):
    """The pairs of one shot: LOCKED and STEPPED, by the index of the frames (the layout of planet_scale_shots.mjs)."""
    meta = json.load(open(f"{run_dir}/{name}/shot.json"))
    frames = [frame(f"{run_dir}/{name}/{f['index']}.png") for f in meta["frames"]]
    pairs = lambda idx: [pair(frames[a], frames[b]) for a, b in idx if b < len(frames)]
    first = meta["frames"][0]
    lum = frames[0] @ np.array([0.2126, 0.7152, 0.0722])
    return {"complete": meta["complete"], "mean": round(float(frames[0].mean()), 2), "lit": round(float((lum > LIT[0]).mean()), 4), "locked": pairs(LOCKED), "stepped": pairs(STEPPED),
            "near": first["depth"]["near"], "far": first["depth"]["far"], "reversed_depth": first["reversedDepth"],
            "exposure": first["exposure"], "msaa_samples": (first.get("msaa") or {}).get("samples"), "depth_textures": first.get("depthTextures"), "eye": first["eye"], "pose": first["pose"]}


def peak(pairs, key):
    return max((p[key] for p in pairs), default=0)


def judge(run_dir, names, floor=None):
    """Both lines of one run. The floors come from the reference shot of the production run (a run with a planted fault
    is judged against them, not against its own reference). The limits are LIMIT_FACTOR times the floors."""
    shots = {n: shot_numbers(run_dir, n) for n in names if os.path.exists(f"{run_dir}/{n}/shot.json")}
    ref = shots["reference-street"]
    floor = floor or {"locked": {k: peak(ref["locked"], k) for k in ("changed", "visible", "mad", "max")},
                      "fight": {k: peak(ref["stepped"], k) for k in ("changed", "visible")}}
    limit = {"locked": {k: LIMIT_FACTOR * v for k, v in floor["locked"].items()}, "fight": {k: LIMIT_FACTOR * v for k, v in floor["fight"].items()}}
    line1 = {n: {"locked": shots[n]["locked"], "met": all(peak(shots[n]["locked"], k) <= limit["locked"][k]
                                                          for k in ("changed", "visible", "mad", "max"))}
             for n in WALLS if n in shots}
    stops = sorted(n for n in shots if n.startswith("descent-"))
    line2 = {n: {"fight": {k: peak(shots[n]["stepped"], k) for k in ("changed", "visible")},
                 "met": all(peak(shots[n]["stepped"], k) <= limit["fight"][k] for k in ("changed", "visible"))} for n in stops}
    return {"shots": shots, "floor": floor, "limit": limit,
            "line1": {"shots": line1, "met": bool(line1) and all(v["met"] for v in line1.values())},
            "line2": {"stops": line2, "stops_over_floor": sorted(n for n, v in line2.items() if not v["met"]),
                      "met": len(stops) > 0 and all(v["met"] for v in line2.values())}}


def machine():
    s = json.loads(subprocess.run(["python3", "tools/vj_status.py"], cwd=ROOT, capture_output=True, text=True).stdout or "{}")
    return {"load_1m": s.get("load_1m"), "fps_trustworthy": s.get("fps_trustworthy")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--judge-only", action="store_true", help="read the frames already in OUT, run no step (a check of the numbers; not a proof run)")
    ap.add_argument("--owner", default="borg-scale")
    a = ap.parse_args()
    if not a.judge_only and not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
        # One GPU job: the lock is held from the build to the last page run, so no other pane waits between the steps.
        sys.exit(subprocess.call(["python3", os.path.join(ROOT, "tools/gpu_lock.py"), "run", "--owner", a.owner, "--", sys.executable] + sys.argv))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    node = ["node", f"{SCENE}/tools/planet_scale_page.mjs"]
    exits = json.load(open(f"{out}/planet_scale.json"))["exits"] if a.judge_only else {
        "build": run(["node", "three/kit/build.mjs", SCENE], f"{out}/build.txt"),
        "unit": run(["node", "--test", f"--test-name-pattern={FRAME_TESTS}", f"{SCENE}/tests/kit_scene.test.mjs",
                     f"{SCENE}/tests/planet_scale.test.mjs"], f"{out}/unit.txt"),
        "shots": run(["node", f"{SCENE}/tools/planet_scale_shots.mjs", "--out", f"{out}/shots.json", "--control-out", f"{out}/shots-jitter.json",
                                                      "--locked-out", f"{out}/shots-locked.json"],
                     f"{out}/shots.txt"),
    }
    before = machine()
    if exits["shots"] == 0 and not a.judge_only:
        exits["production"] = run(node + ["--shots", f"{out}/shots.json", "--out", f"{out}/production", "--query", QUERY], f"{out}/production.txt")
        exits["fault-classic-depth"] = run(node + ["--shots", f"{out}/shots.json", "--out", f"{out}/fault-classic-depth", "--query", f"{QUERY}&reversed=0"],
                                           f"{out}/fault-classic-depth.txt")
        exits["fault-jitter"] = run(node + ["--shots", f"{out}/shots-jitter.json", "--out", f"{out}/fault-jitter", "--query", QUERY],
                                    f"{out}/fault-jitter.txt")
        exits["air-on"] = run(node + ["--shots", f"{out}/shots-locked.json", "--out", f"{out}/air-on"], f"{out}/air-on.txt")
    wall = json.load(open(f"{out}/shots.json"))["wall"] if exits["shots"] == 0 else None
    names = [s["name"] for s in json.load(open(f"{out}/shots.json"))["shots"]] if wall else []
    done = lambda r: os.path.exists(f"{out}/{r}/reference-street/shot.json")
    prod = judge(f"{out}/production", names) if done("production") else None
    classic = judge(f"{out}/fault-classic-depth", names, prod["floor"]) if prod and done("fault-classic-depth") else None
    jitter = judge(f"{out}/fault-jitter", ["reference-street"] + WALLS, prod["floor"]) if prod and done("fault-jitter") else None
    air = judge(f"{out}/air-on", ["reference-street"] + WALLS, prod["floor"]) if prod and done("air-on") else None
    # The same shot on the two depth buffers: the first frame of each. Equal where depth is fine, different where the usual buffer fights.
    compare = {n: pair(frame(f"{out}/production/{n}/0.png"), frame(f"{out}/fault-classic-depth/{n}/0.png"))
               for n in names if classic and os.path.exists(f"{out}/fault-classic-depth/{n}/0.png")}
    errors = {r: len(json.load(open(f"{out}/{r}/errors.json"))) for r in ("production", "fault-classic-depth", "fault-jitter", "air-on")
              if os.path.exists(f"{out}/{r}/errors.json")}
    every = [r for r in (prod, classic, jitter, air) if r]
    gates = {
        "no console error or warning in any run": bool(errors) and all(n == 0 for n in errors.values()),
        "every shot of every run is complete": len(every) == 4 and all(s["complete"] is True for r in every for s in r["shots"].values()),
        "every shot of every run has near 0.18 and far 180000": len(every) == 4 and all(
            (s["near"], s["far"]) == (0.18, 180000) for r in every for s in r["shots"].values()),
        "production holds all shots": bool(prod) and sorted(prod["shots"]) == sorted(names),
        "every production shot is lit": bool(prod) and all(s["lit"] >= LIT[1] for s in prod["shots"].values()),
        "classic depth fails line 2": bool(classic) and not classic["line2"]["met"],
        "jitter fails line 1": bool(jitter) and not jitter["line1"]["met"],
        "production: reversed depth buffer, 4x MSAA, depth textures float32 only": bool(prod) and all(
            s["reversed_depth"] is True and s["msaa_samples"] == 4 and s["depth_textures"] and
            all(k.startswith("depth32float") for k in s["depth_textures"]) for s in prod["shots"].values()),
        "the classic run: not reversed, no float32 depth texture": bool(classic) and all(
            s["reversed_depth"] is False and s["depth_textures"] and not any(k.startswith("depth32float") for k in s["depth_textures"])
            for s in classic["shots"].values()),
    }
    report = {
        "head": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "console_errors": errors, "exits": exits, "machine_before": before, "machine_after": machine(), "query": QUERY,
        "wall": wall, "production": prod, "fault_classic_depth": classic, "fault_jitter": jitter, "air_on": air, "production_against_classic_depth": compare, "gates": gates,
        "line1_met": bool(prod) and prod["line1"]["met"], "line2_met": bool(prod) and prod["line2"]["met"],
    }
    report["met"] = (report["line1_met"] and report["line2_met"] and all(gates.values())
                     and all(code == 0 for code in exits.values()))
    with open(f"{out}/planet_scale.json", "w") as f:
        json.dump(report, f, indent=1)
    summary = {k: report[k] for k in ("exits", "line1_met", "line2_met", "gates", "met")}
    summary["floor"] = prod and prod["floor"]
    summary["limit"] = prod and prod["limit"]
    summary["air_on_locked"] = air and {n: s["locked"] for n, s in air["shots"].items()}
    summary["production_line2"] = prod and {n: v["fight"] for n, v in prod["line2"]["stops"].items()}
    summary["classic_line2"] = classic and {n: v["fight"] for n, v in classic["line2"]["stops"].items()}
    print(json.dumps(summary, indent=1))
    return 0 if report["met"] else 1


if __name__ == "__main__":
    sys.exit(main())
