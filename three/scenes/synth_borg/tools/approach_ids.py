"""Compare the stable IDs of two city packages: the batch keys, and for each batch the ID table (`id_text`) and the
ID of each polygon (`polygon_id`), by the SHA-256 of each array in the manifests. Also the ID tables of the lights.

Usage: .venv/bin/python three/scenes/synth_borg/tools/approach_ids.py <package A> <package B>
"""
import json
from pathlib import Path
import sys


def arrays(entry):
    return {a["name"]: a["sha256"] for a in entry.get("arrays", [])}


def main():
    a, b = (json.loads((Path(p) / "manifest.json").read_text()) for p in sys.argv[1:3])
    keys_a, keys_b = set(a["batches"]), set(b["batches"])
    changed = {}
    for key in sorted(keys_a & keys_b):
        x, y = arrays(a["batches"][key]), arrays(b["batches"][key])
        diff = [n for n in ("id_text", "polygon_id") if x.get(n) != y.get(n)]
        if diff:
            changed[key] = diff
    lights = [k for k in ("runs", "posts") if arrays(a["lights"][k]).get("id_text") != arrays(b["lights"][k]).get("id_text")]
    print(f"batches: {len(keys_a)} and {len(keys_b)}, only in A {len(keys_a - keys_b)}, only in B {len(keys_b - keys_a)}")
    print(f"batches with changed id_text or polygon_id: {len(changed)}")
    for key, diff in changed.items():
        print(f"  {key}: {', '.join(diff)}")
    print(f"light ID tables changed: {lights or 'none'}")
    return 1 if changed or lights or keys_a != keys_b else 0


if __name__ == "__main__":
    sys.exit(main())
