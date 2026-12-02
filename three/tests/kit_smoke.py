"""Kit smoke check: the kit's smoke scene runs in three-host and answers OSC on real Syphon pixels.

Builds three/kit/smoke, starts three-host on test port 19201 publishing THREE_TEST_KIT, sends /vj/level 0 and 1 and
reads the centre luma from Syphon. Pass: dark at 0, bright at 1. Prints one JSON line.

    python3 three/tests/kit_smoke.py [--capture-mode sck]
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate0b_measure as g  # noqa: E402

PORT = 19201
NAME = "THREE_TEST_KIT"
SMOKE = os.path.join(g.ROOT, "three", "kit", "smoke")


def centre_after(level):
    g.send_osc_float(PORT, "/vj/level", level)
    time.sleep(0.5)
    return g.run_probe("grab", "--server", NAME, "--timeout", "5")["center_luma"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture-mode", default="sck")
    args = ap.parse_args()
    subprocess.run(["node", os.path.join(g.ROOT, "three", "kit", "build.mjs"), SMOKE], check=True)
    host = subprocess.Popen(
        [os.path.join(g.ROOT, "three", "host", "target", "release", "three-host"),
         "--scene", os.path.join(SMOKE, "dist"), "--osc-port", str(PORT), "--syphon-name", NAME,
         "--capture-mode", args.capture_mode, "--duration-s", "40"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(6)
        dark = centre_after(0.0)
        bright = centre_after(1.0)
        dark2 = centre_after(0.0)
    finally:
        host.terminate()
        host.wait(10)
    ok = dark < 0.2 and dark2 < 0.2 and bright > 0.6
    print(json.dumps({"pass": ok, "centre_luma": {"level_0": dark, "level_1": bright, "level_0_again": dark2},
                      "capture_mode": args.capture_mode}))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
