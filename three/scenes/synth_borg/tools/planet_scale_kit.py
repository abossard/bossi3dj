"""The kit part of the item planet-scale: the kit change (reversed depth buffer on request) leaves the other scenes as they were.

    .venv/bin/python three/scenes/synth_borg/tools/planet_scale_kit.py --out DIR

Steps, each with its raw output in DIR (a GPU step runs through tools/gpu_lock.py, owner borg-scale):
  1. kit-unit.txt              node --test of three/kit/tests/*.test.mjs and three/tests/capture.test.mjs
  2. <scene>/build.txt         a copy of each scene (swarm, gravity_lattice) in .work/planet-scale/<scene>, built there with
                               the current kit runtime: the conformance staging overlays kit.js, controls.js and capture.js
                               only, so a scene's own dist would not hold the new post.js, and three/scenes/** stays as it is
  3. <scene>/page.json         the page in the shared headless Chrome: `__kit.reversedDepth` (must be false), backend, error
                               and the 4x MSAA probe of post.js
  4. <scene>/conformance.json  python3 three/tests/kit_conformance.py --scene .work/planet-scale/<scene>
  5. post_check.txt            node three/tests/kit_post_check.mjs (post.js on the kit's own test page); the file
                               docs/port/kit-post.json that it writes is restored afterwards, DIR/kit-post.json keeps the run
Prints and writes DIR/kit.json. Exit 0 only when every step passes.
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
OWNER = "borg-scale"
SCENES = ["swarm", "gravity_lattice"]
NOT_RUNTIME = {"dist", "node_modules", "out", "runs", "concepts", "briefs", "review", "tests", "tools", "project"}   # three/kit/build.mjs
WORK = os.path.join(ROOT, ".work/planet-scale")
CHECK = "({reversedDepth: window.__kit?.reversedDepth, backend: window.__kit?.backend, error: window.__kit?.error, frames: window.__kit?.frames, msaa: window.__kit?.post?.gpu?.msaa?.samples})"


def run(cmd, log, locked=False):
    cmd = ["python3", "tools/gpu_lock.py", "run", "--owner", OWNER, "--"] + cmd if locked else cmd
    with open(log, "w") as f:
        return subprocess.call(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)


def copy_scene(name):
    src, dst = os.path.join(ROOT, "three/scenes", name), os.path.join(WORK, name)
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    for entry in os.listdir(src):
        if entry.startswith(".") or entry in NOT_RUNTIME:
            continue
        (shutil.copytree if os.path.isdir(os.path.join(src, entry)) else shutil.copy2)(os.path.join(src, entry), os.path.join(dst, entry))
    return dst


def page_check(dist, log):
    """Serve dist on a free port, read the kit state in the shared headless Chrome once frames run."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen([sys.executable, "-m", "http.server", "-b", "127.0.0.1", "-d", dist, str(port)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        code = run(["node", "tools/chrome_page.mjs", f"http://127.0.0.1:{port}/?fixed=1&seed=7", "--eval", CHECK, "--timeout", "120"], log, locked=True)
    finally:
        server.terminate()
    text = open(log).read().strip().splitlines()
    return code, json.loads(text[-1]).get("value") if text else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    out = os.path.abspath(ap.parse_args().out)
    os.makedirs(out, exist_ok=True)
    report = {"unit": {"exit": run(["node", "--test"] + [f"three/kit/tests/{f}" for f in sorted(os.listdir(os.path.join(ROOT, "three/kit/tests")))
                                                       if f.endswith(".test.mjs")] + ["three/tests/capture.test.mjs"], f"{out}/kit-unit.txt")},
              "scenes": {}}
    for name in SCENES:
        os.makedirs(f"{out}/{name}", exist_ok=True)
        copy = copy_scene(name)
        built = run(["node", "three/kit/build.mjs", copy], f"{out}/{name}/build.txt")
        page_exit, page = page_check(os.path.join(copy, "dist"), f"{out}/{name}/page.txt") if built == 0 else (None, None)
        conf_exit = run(["python3", "three/tests/kit_conformance.py", "--scene", copy, "--out", f"{out}/{name}/conformance.json"],
                        f"{out}/{name}/conformance.txt", locked=True) if built == 0 else None
        conf = json.load(open(f"{out}/{name}/conformance.json")) if os.path.exists(f"{out}/{name}/conformance.json") else {}
        rows = conf.get("syphon_sweep", {}).get("rows", [])
        report["scenes"][name] = {
            "build_exit": built, "page_exit": page_exit, "page": page, "conformance_exit": conf_exit, "conformance_pass": conf.get("pass"),
            "rows": len(rows), "rows_without_effect": sorted(r["address"] for r in rows if r.get("verdict") not in ("effect", "kit_control")),
            "met": built == 0 and page_exit == 0 and bool(page) and page.get("reversedDepth") is False and page.get("error") is None
                   and conf_exit == 0 and conf.get("pass") is True}
    tracked = os.path.join(ROOT, "docs/port/kit-post.json")
    written = ["docs/port/kit-post.json", "three/tests/post_scene/sheet.png"]
    clean = not subprocess.run(["git", "status", "--porcelain", "--"] + written, cwd=ROOT, capture_output=True, text=True).stdout.strip()
    report["post_check"] = {"exit": run(["node", "three/tests/kit_post_check.mjs"], f"{out}/post_check.txt", locked=True)}
    if os.path.exists(tracked):
        shutil.copy2(tracked, f"{out}/kit-post.json")
    if clean:   # the check overwrites two tracked files: put them back when nobody else had changed them
        subprocess.call(["git", "checkout", "--"] + written, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report["met"] = (report["unit"]["exit"] == 0 and report["post_check"]["exit"] == 0
                     and all(s["met"] for s in report["scenes"].values()))
    with open(f"{out}/kit.json", "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))
    return 0 if report["met"] else 1


if __name__ == "__main__":
    sys.exit(main())
