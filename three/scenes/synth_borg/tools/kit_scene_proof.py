"""The one proof command of the item kit-scene: each "Done when" line of TODO.md, with its evidence in OUT.

    .venv/bin/python three/scenes/synth_borg/tools/kit_scene_proof.py --out DIR [--owner NAME]

One GPU job (tools/gpu_lock.py, it takes the lock itself). In order, each step's raw output in DIR:
  0.                   tools/package_server.py start (the page in three-host reads the package there); stopped at
                       the end when this run started it
  1. build.txt         node three/kit/build.mjs three/scenes/synth_borg
  2. unit.txt          node --test three/scenes/synth_borg/tests/kit_scene.test.mjs
  3. conformance.json  python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg --out ...
                       (its own host, Syphon THREE_TEST_CONF; it stops any running three-host first)
  4. stills/           node three/scenes/synth_borg/tools/borg_page.mjs --out DIR/stills --query sway=0
                       (headless Chrome, ?still=1&t=2&seed=7; <pose>.json holds __borg.complete and the batch counts)
  5. grab/             kit_scene_grab.py --out DIR/grab --reference DIR/stills (three-host, Syphon THREE_TEST_BORG)
Prints and writes DIR/proof.json: per "Done when" line, met or not, and the numbers. Exit 0 only when both are met: line 1 needs build, unit
tests and conformance to exit 0, conformance "pass", /vj/takeover verified and an effect for every scene row; line 2
needs the four Chrome stills complete without console errors and the grab check to pass.
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
SCENE = "three/scenes/synth_borg"
POSES = ["orbit", "high", "roof", "street"]


def run(cmd, log):
    with open(log, "w") as f:
        return subprocess.call(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)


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
    py = os.path.join(ROOT, ".venv/bin/python")
    # The page inside three-host reads the package from tools/package_server.py (scene.js packageBase): start it
    # before conformance, and stop it at the end if this run started it.
    server = [sys.executable, os.path.join(ROOT, SCENE, "tools/package_server.py")]
    server_started = not json.loads(subprocess.run(server + ["status"], capture_output=True, text=True).stdout or "{}").get("alive")
    subprocess.check_call(server + ["start"], stdout=subprocess.DEVNULL)
    try:
        exits = steps(out, py)
    finally:
        if server_started:
            subprocess.call(server + ["stop"], stdout=subprocess.DEVNULL)
    return verdict(out, exits, server_started)


def steps(out, py):
    return {
        "build": run(["node", "three/kit/build.mjs", SCENE], f"{out}/build.txt"),
        "unit": run(["node", "--test", f"{SCENE}/tests/kit_scene.test.mjs"], f"{out}/unit.txt"),
        "conformance": run(["python3", "three/tests/kit_conformance.py", "--scene", SCENE, "--out",
                            f"{out}/conformance.json"], f"{out}/conformance.txt"),
        "stills": run(["node", f"{SCENE}/tools/borg_page.mjs", "--out", f"{out}/stills", "--query", "sway=0"],
                      f"{out}/stills.txt"),
        "grab": run([py, f"{SCENE}/tools/kit_scene_grab.py", "--out", f"{out}/grab", "--reference", f"{out}/stills"],
                    f"{out}/grab.txt"),
    }


def verdict(out, exits, server_started):
    conf = json.load(open(f"{out}/conformance.json")) if os.path.exists(f"{out}/conformance.json") else {}
    rows = conf.get("syphon_sweep", {}).get("rows", [])
    verdicts = {r["address"]: r["verdict"] for r in rows}
    scene_rows = {k: v for k, v in verdicts.items() if v != "kit_control"}
    line1 = {
        "line": "node three/kit/build.mjs three/scenes/synth_borg builds, and kit_conformance.py reports an effect "
                "for every row of the scene.",
        "build_exit": exits["build"], "conformance_exit": exits["conformance"], "conformance_pass": conf.get("pass"),
        "rows": len(verdicts), "verdicts": verdicts,
        "rows_without_effect": sorted(k for k, v in scene_rows.items() if v != "effect"),
        "takeover_verified": next((r.get("verified") for r in rows if r["address"] == "/vj/takeover"), None),
        "unit_exit": exits["unit"],
    }
    line1["met"] = (exits["build"] == 0 and exits["unit"] == 0 and exits["conformance"] == 0 and conf.get("pass") is True
                    and line1["takeover_verified"] is True and bool(scene_rows) and not line1["rows_without_effect"])

    grab = json.load(open(f"{out}/grab/grab.json")) if os.path.exists(f"{out}/grab/grab.json") else {}
    stills = {p: json.load(open(f"{out}/stills/{p}.json")) for p in POSES if os.path.exists(f"{out}/stills/{p}.json")}
    line2 = {
        "line": "A Syphon grab on the test name shows the city, by a pixel check.",
        "syphon_name": grab.get("syphon_name"), "grab_exit": exits["grab"], "bar": grab.get("bar"),
        "poses": {p: {k: grab.get("poses", {}).get(p, {}).get(k) for k in
                      ("settled", "mean", "edges", "lit", "control_difference", "reference_difference", "city")}
                  for p in POSES},
        "control": {k: grab.get("control", {}).get(k) for k in ("mean", "edges", "lit", "reference_difference", "city")},
        "chrome_still": {p: {"complete": s["state"]["borg"]["complete"], "shown": s["state"]["borg"]["shown"],
                              "errors": len(s["errors"])} for p, s in stills.items()},
    }
    line2["met"] = (exits["stills"] == 0 and exits["grab"] == 0 and grab.get("pass") is True
                    and len(stills) == len(POSES) and all(s["state"]["borg"]["complete"] and not s["errors"]
                                                          for s in stills.values()))
    report = {"exits": exits, "package_server_started_here": server_started, "load_1m": os.getloadavg()[0], "done_when": [line1, line2],
              "met": line1["met"] and line2["met"]}
    with open(f"{out}/proof.json", "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))
    return 0 if report["met"] else 1


if __name__ == "__main__":
    sys.exit(main())
