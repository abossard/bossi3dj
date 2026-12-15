"""A stand-in recording of three_show.magic until Magic records the real one: the offline Magic simulator of
magic/tests/test_three_show.py runs magic/projects/three_show_synthetic.magic (the 24-bar synthetic song, no audio) and
writes what its OSCSenders send, in the tools/magic_osc_record.py format, for the kit's ?replay=.

    python3 tools/three_show_sim_record.py [--seconds 138] [--out docs/port/osc/three_show__synthetic_sim.jsonl.gz]

It is a simulation of Magic, not Magic: the header says so. Replace it with a real recording when Magic is free.
"""
import argparse
import gzip
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "magic"))
sys.path.insert(0, os.path.join(ROOT, "magic", "tests"))
import magicproj as mp  # noqa: E402
import test_three_show as sim  # noqa: E402

PROJECT = os.path.join("magic", "projects", "three_show_synthetic.magic")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=138.0)   # three loops of the 24-bar song at 128 BPM (45 s each)
    ap.add_argument("--fps", type=float, default=60.0)
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "port", "osc", "three_show__synthetic_sim.jsonl.gz"))
    a = ap.parse_args()
    result = sim.simulate_xml(mp.read(os.path.join(ROOT, PROJECT)), seconds=a.seconds, fps=a.fps)
    if result["non_finite"]:
        sys.exit("non-finite values in the simulation: %s" % result["non_finite"][:5])
    lines = [{"project": PROJECT, "source": "offline simulation of Magic (tools/three_show_sim_record.py), not a Magic recording",
              "song": "synthetic 24-bar loop, 128 BPM", "song_s": a.seconds, "fps": a.fps, "pre_roll_s": 0.0,
              "clock": "simulated frame time"}]
    for frame in result["frames"]:
        for m in frame["messages"]:
            lines.append({"t": round(frame["t"], 4), "a": m["addr"], "v": m["args"]})
    with gzip.open(a.out, "wt") as f:
        for line in lines:
            f.write(json.dumps(line, separators=(",", ":")) + "\n")
    addrs = sorted({ln["a"] for ln in lines[1:]})
    print(json.dumps({"out": os.path.relpath(a.out, ROOT), "messages": len(lines) - 1, "addresses": len(addrs)}))


if __name__ == "__main__":
    main()
