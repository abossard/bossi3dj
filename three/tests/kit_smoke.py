"""Kit smoke check: the kit's smoke scene runs in three-host and answers OSC on real Syphon pixels.

Builds three/kit/smoke, attaches to the running three-host (or starts one via tools/three_host.py)
on test port 19201, switches the slot to smoke/dist, sends /vj/level 0 and 1, and reads the centre
luma from Syphon. Never launches a second three-host. Pass: dark at 0, bright at 1.

    python3 three/tests/kit_smoke.py [--capture-mode ipc]
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gate0b_measure as g  # noqa: E402
import three_host as th  # noqa: E402

PORT = 19201
PAGE_PORT = 19210
NAME = "THREE_TEST_KIT"
SMOKE = os.path.join(g.ROOT, "three", "kit", "smoke")
SMOKE_DIST = os.path.join(SMOKE, "dist")


def centre_after(syphon_name, level):
    g.send_osc_float(PORT, "/vj/level", level)
    time.sleep(0.5)
    return g.run_probe("grab", "--server", syphon_name, "--timeout", "5")["center_luma"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture-mode", default="ipc", choices=("ipc", "sck"))
    ap.add_argument("--slot", default=None, help="Existing slot name to attach to when host is already running")
    ap.add_argument("--port", type=int, default=None, help="Existing slot HTTP port")
    ap.add_argument("--keep-alive", action="store_true", help="Keep a newly started host running after exit")
    args = ap.parse_args()

    subprocess.run(["node", os.path.join(g.ROOT, "three", "kit", "build.mjs"), SMOKE], check=True)
    if not os.path.exists(g.PROBE_BIN):
        g.ensure_binaries()

    existing = th.get_status(port=args.port, osc_port=PORT)
    started_here = False
    if existing["running"]:
        slots = existing["slots"]
        slot_name = args.slot if (args.slot and args.slot in slots) else next(iter(slots.keys()))
        slot_state = slots[slot_name]
        slot_port = int(slot_state["host"]["slots"][slot_name]["page_port"])
        syphon_name = slot_state["syphon_name"]
        host_pid = int(slot_state["host"]["pid"])
        st = th.switch_scene(
            slot_name,
            scene_dir=SMOKE_DIST,
            port=slot_port,
            osc_port=PORT,
            capture_mode=args.capture_mode,
        )
    else:
        slot_name = args.slot or "a"
        slot_port = args.port or PAGE_PORT
        syphon_name = NAME
        res = th.start_or_attach(
            slots=[{
                "name": slot_name,
                "scene_dir": os.path.realpath(SMOKE_DIST),
                "syphon_name": syphon_name,
                "page_port": slot_port,
            }],
            osc_port=PORT,
            capture_mode=args.capture_mode,
        )
        started_here = bool(res["started"])
        host_pid = int(res["pid"])
        st = res["slots"][slot_name]

    try:
        time.sleep(0.6)
        dark = centre_after(syphon_name, 0.0)
        bright = centre_after(syphon_name, 1.0)
        dark2 = centre_after(syphon_name, 0.0)
        _, final_st, _ = th.probe_slot_state(slot_port)
    finally:
        if started_here and not args.keep_alive:
            th.stop_host(port=slot_port, osc_port=PORT)

    ok = dark < 0.2 and dark2 < 0.2 and bright > 0.6
    print(json.dumps({
        "pass": ok,
        "host_pid": host_pid,
        "attached": not started_here,
        "slot": slot_name,
        "syphon_name": syphon_name,
        "backend": (final_st or st).get("backend"),
        "generation": (final_st or st).get("generation"),
        "centre_luma": {"level_0": dark, "level_1": bright, "level_0_again": dark2},
        "capture_mode": args.capture_mode,
    }))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
