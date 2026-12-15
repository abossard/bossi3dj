"""Syphon grabs of the kit scene in the shared three-host on the test name, and the pixel check "the city is there".

    .venv/bin/python three/scenes/synth_borg/tools/kit_scene_grab.py --out DIR [--owner NAME] [--reference DIR]

One GPU job (tools/gpu_lock.py, it takes the lock itself): starts the package file server (tools/package_server.py),
starts or attaches to three-host with the slot borg (dist/, Syphon THREE_TEST_BORG, page 19210, OSC 19201), and grabs:
  - each pose (street, roof, high, orbit) with ?seed=7&fixed=1&sway=0&c=cam:N and the host page report
    DIR/page-<pose>.json, which the scene writes once a second (scene.js: __borg complete, pose, shown, errors).
    When the report says complete for that pose, a grab every second until two grabs in a row differ by under 0.2 in
    mean luminance, at most 300 s in all, into DIR/<pose>.png. The kit publishes no Syphon frame in still mode
    (three/kit/runtime/kit.js:172), so the page runs with a fixed step;
  - the control: the kit smoke scene (three/kit/smoke/dist) in the same slot, same query and Syphon name, one grab
    3 s after load into DIR/control.png (the smoke scene moves all the time). It is a frame of the same path without the city. (A page without the package fails in init and
    publishes no frame, three/kit/runtime/kit.js:225.)
Stops three-host only if this run started it (a running host belongs to someone else).

The check, per pose, from the pixels only (Rec. 709 luminance on 0..255):
  - edges: share of pixels whose luminance step to the right or below is over 8;
  - lit: share of pixels with luminance over 12 (the near-black bar of docs/synth-borg.md);
  - control_difference: mean absolute luminance difference to the control;
  - reference_difference (with --reference): the same to DIR/<pose>.png of borg_page.mjs (headless Chrome).
A pose shows the city when edges >= 0.01, lit >= 0.05, control_difference >= 2 and (with --reference)
reference_difference <= 1 (review-1: Chrome and Syphon differ by 0.0000 on a correct scene). With --reference,
every DIR/<pose>.png must exist. The control must fail the same bar without control_difference (its reference is street).
Writes DIR/grab.json and prints it; exit 0 only when every pose is complete, settled and passes, and the control fails.
Runs in the repo venv (numpy, PIL).
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
SCENE = os.path.join(ROOT, "three/scenes/synth_borg")
DIST = os.path.join(SCENE, "dist")
CONTROL = os.path.join(ROOT, "three/kit/smoke/dist")
HOST = [sys.executable, os.path.join(ROOT, "tools/three_host.py")]
SLOT, NAME, PAGE = "borg", "THREE_TEST_BORG", 19210
POSES = ["street", "roof", "high", "orbit"]  # the order of frame.js POSES: the index is the /vj/cam value
QUERY = "seed=7&fixed=1&sway=0&c=cam:{}"
EDGE_STEP, NEAR_BLACK, STEADY = 8, 12, 0.2
BAR = {"edges": 0.01, "lit": 0.05, "control_difference": 2.0}
REFERENCE_MAX = 1.0


def call(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"{' '.join(cmd)}: exit {r.returncode}: {r.stderr.strip()[:1500]}")
    return r.stdout


def grab(path):
    call(HOST + ["grab", SLOT, "--out", path])
    return luminance(path)


def settle(query, path, report, pose, timeout_s=300):
    """Switch the slot to the query with a page report; wait for __borg.complete at the pose, then for a still frame."""
    call(HOST + ["scene", SLOT, DIST, "--query", query, "--page-report", report, "--wait-timeout", "180"])
    t0, state, last, steps = time.time(), None, None, []
    while time.time() - t0 < timeout_s:
        time.sleep(1)
        try:
            state = json.load(open(report))["borg"]
        except (OSError, ValueError, KeyError):
            continue
        if not (state["complete"] and state["pose"] == pose):
            continue
        y = grab(path)
        if last is not None:
            steps.append(round(float(abs(y - last).mean()), 3))
            if steps[-1] < STEADY:
                break
        last = y
    return {"query": query, "page": state, "complete": bool(state and state["complete"] and state["pose"] == pose),
            "grab_steps": steps, "settled_s": round(time.time() - t0, 1), "settled": bool(steps) and steps[-1] < STEADY}


def luminance(path):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) @ (0.2126, 0.7152, 0.0722)


def numbers(path, control, reference):
    import numpy as np
    y = luminance(path)
    step = np.zeros(y.shape, bool)
    step[:, :-1] |= np.abs(np.diff(y, axis=1)) > EDGE_STEP
    step[:-1, :] |= np.abs(np.diff(y, axis=0)) > EDGE_STEP
    out = {"size": [y.shape[1], y.shape[0]], "mean": round(float(y.mean()), 3), "edges": round(float(step.mean()), 4),
           "lit": round(float((y > NEAR_BLACK).mean()), 4),
           "control_difference": round(float(np.abs(y - control).mean()), 3) if control is not None else 0.0}
    if reference:
        if not os.path.exists(reference):
            raise SystemExit(f"reference still missing: {reference}")
        out["reference_difference"] = round(float(np.abs(y - luminance(reference)).mean()), 3)
    out["city"] = all(out[k] >= v for k, v in BAR.items()) and out.get("reference_difference", 0) <= REFERENCE_MAX
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--owner", default="borg-scene-2")
    ap.add_argument("--reference", help="folder with <pose>.png of borg_page.mjs")
    a = ap.parse_args()
    if not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
        sys.exit(subprocess.call(["python3", os.path.join(ROOT, "tools/gpu_lock.py"), "run", "--owner", a.owner, "--",
                                  sys.executable] + sys.argv))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    server = json.loads(call([sys.executable, os.path.join(SCENE, "tools/package_server.py"), "start"]))
    started = not json.loads(subprocess.run(HOST + ["status"], capture_output=True, text=True).stdout)["running"]
    runs = {}
    try:
        call(HOST + ["start", "--slot", f"{SLOT}={DIST},{NAME},{PAGE}", "--query", QUERY.format(0),
                     "--wait-timeout", "180"])
        for i, pose in enumerate(POSES):
            report = os.path.join(out, f"page-{pose}.json")
            if os.path.exists(report):
                os.remove(report)
            runs[pose] = settle(QUERY.format(i), os.path.join(out, f"{pose}.png"), report, pose)
        call(HOST + ["scene", SLOT, CONTROL, "--query", QUERY.format(0), "--page-report", "", "--wait-timeout", "180"])
        time.sleep(3)
        grab(os.path.join(out, "control.png"))
        runs["control"] = {"query": QUERY.format(0)}
        state = json.loads(call(HOST + ["status"]))["slots"][SLOT]
    finally:
        if started:
            call(HOST + ["stop"])
    control = luminance(os.path.join(out, "control.png"))
    report = {"syphon_name": NAME, "host_started_here": started, "package_server": server,
              "bar": {**BAR, "reference_difference_max": REFERENCE_MAX},
              "slot_errors": state.get("errors"), "frames_published": state.get("total_frames_published"),
              "load_1m": os.getloadavg()[0], "poses": {}}
    for pose in POSES:
        ref = os.path.join(a.reference, f"{pose}.png") if a.reference else None
        report["poses"][pose] = {**runs[pose], **numbers(os.path.join(out, f"{pose}.png"), control, ref)}
    report["control"] = {**runs["control"], **numbers(os.path.join(out, "control.png"), None,
                                                        os.path.join(a.reference, "street.png") if a.reference else None)}
    c = report["control"]
    c["city"] = (all(c[k] >= v for k, v in BAR.items() if k != "control_difference")
                 and c.get("reference_difference", 0) <= REFERENCE_MAX)
    report["pass"] = all(p["city"] and p["settled"] and p["complete"] for p in report["poses"].values()) and not report["control"]["city"]
    with open(os.path.join(out, "grab.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
