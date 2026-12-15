"""Does the feature list of the Three.js city hold every source entry, and does each feature have an item?

    .venv/bin/python three/scenes/synth_borg/tools/feature_check.py [--features FILE] [--complete]

Source entries, each as a key `kind:name`:
  control   each row of osc/contract.json for the Blender scene `borg`, and for `synth_borg` or `core` under three
  event     each kind of catalog.EVENTS
  material  each material of the scene readout (without `Borg.`)
  map       each map of the city package
  light     each light file of the package (runs, posts, sockets, emission, orbital, bounce) and each fixture group
            of lights/fixtures.json (the fixture name without `Borg.` and without its numbers)
  module    each .py file of blender/scenes/synth_borg/ (the modules of the generator map)
  shot      each entry of camera.SHOTS
  plan      each numbered item of the old root plan (git show OLD_PLAN)

A feature is a table row of FEATURES.md: feature, source (with keys in backticks), state, item.
The command fails (exit 1) when
  - a source entry has no feature row,
  - a row holds a key that is no source entry,
  - a row names no item, or an item that is not in TODO.md or TODO.DONE.md,
  - a state is not `none`, `partial` or `done`, or `done` and "item is in TODO.DONE.md" disagree,
  - two rows have the same feature text.
With --complete it also fails unless every feature is `done`. Exit 2: a source file is missing.
It reads files and git only. It writes nothing.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
PROJECT = ROOT / "three/scenes/synth_borg/project"
GENERATORS = ROOT / "blender/scenes/synth_borg"
READOUT = PROJECT / "scene-readout/artifacts/run-1/readout.json"
PACKAGE = PROJECT / "city-package/artifacts/package"
OLD_PLAN = "3a80cbe4b93995ee42f5b7fff6c6900dfc3bdf10:PLAN.md"
MADE_BY = {
    READOUT: "three/scenes/synth_borg/tools/borg_readout.py",
    PACKAGE / "manifest.json": "three/scenes/synth_borg/tools/city_package.py",
    PACKAGE / "lights/fixtures.json": "three/scenes/synth_borg/tools/city_package.py",
}
KINDS = ("control", "event", "material", "map", "light", "module", "shot", "plan")
STATES = ("none", "partial", "done")
HEADER = ["Feature", "Source", "State in Three.js", "Item"]


def load(path):
    if not path.exists():
        hint = f": make it with {MADE_BY[path]}" if path in MADE_BY else ""
        print(f"MISSING SOURCE {path.relative_to(ROOT)}{hint}")
        sys.exit(2)
    return json.loads(path.read_text())


def controls():
    rows = load(ROOT / "osc/contract.json")["controls"]
    return [r["address"] for r in rows
            if "borg" in (r.get("blender") or {}).get("scenes", [])
            or {"synth_borg", "core"} & set((r.get("three") or {}).get("scenes", []))]


def generators():
    sys.path[:0] = [str(ROOT / "blender/scenes"), str(ROOT / "blender")]
    from synth_borg import camera, catalog
    return list(catalog.EVENTS), list(camera.SHOTS)


def fixture_group(name):
    return re.sub(r"[ .]-?\d.*$", "", name.removeprefix("Borg."))


def lights():
    manifest = load(PACKAGE / "manifest.json")
    files = [k for k in (*manifest["lights"], *manifest["far"]) if k != "fixtures"]
    groups = sorted({fixture_group(f["id"]) for f in load(PACKAGE / "lights/fixtures.json")})
    return files + ["fixtures/" + g for g in groups], list(manifest["maps"])


def old_plan():
    text = subprocess.run(["git", "-C", str(ROOT), "show", OLD_PLAN], capture_output=True, text=True, check=True).stdout
    return re.findall(r"^\s*- \[[ x]\] ([0-9][0-9a-z.]*)\. ", text, re.M)


def sources():
    events, shots = generators()
    light, maps = lights()
    return {
        "control": controls(),
        "event": events,
        "material": [k.removeprefix("Borg.") for k in load(READOUT)["materials"]],
        "map": maps,
        "light": light,
        "module": sorted(p.stem for p in GENERATORS.glob("*.py")),
        "shot": shots,
        "plan": old_plan(),
    }


def features(path):
    rows = []
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells == HEADER or set(cells[0]) <= set("-: "):
            continue
        if len(cells) != len(HEADER):
            rows.append(dict(line=number, error=f"{len(cells)} cells, not {len(HEADER)}"))
            continue
        name, source, state, item = cells
        keys = [k for k in re.findall(r"`([^`]+)`", source) if k.split(":", 1)[0] in KINDS and ":" in k]
        rows.append(dict(line=number, name=name, source=source, keys=keys, state=state.split(":", 1)[0].strip(),
                         items=re.findall(r"`([^`]+)`", item)))
    return rows


def items(path, start=None, end=None):
    text = path.read_text()
    if start:
        text = text.split(start, 1)[1].split(end, 1)[0]
    return re.findall(r"^### (\S+)\s*$", text, re.M)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", type=Path, default=PROJECT / "FEATURES.md")
    ap.add_argument("--complete", action="store_true", help="fail unless every feature is done")
    args = ap.parse_args()

    entries = sources()
    rows = features(args.features)
    open_items = items(PROJECT / "TODO.md", "## Open items", "## Dropped items")
    done_items = items(PROJECT / "TODO.DONE.md")
    faults = []

    for row in rows:
        if "error" in row:
            faults.append(f"line {row['line']}: {row['error']}")
    rows = [r for r in rows if "error" not in r]
    known = {f"{kind}:{name}" for kind, names in entries.items() for name in names}
    covered = Counter(k for r in rows for k in r["keys"])
    for kind, names in entries.items():
        for name in names:
            if f"{kind}:{name}" not in covered:
                faults.append(f"source entry with no feature row: {kind}:{name}")
    for r in rows:
        where = f"line {r['line']} ({r['name'][:50]})"
        for k in r["keys"]:
            if k not in known:
                faults.append(f"{where}: key is no source entry: {k}")
        if not r["source"]:
            faults.append(f"{where}: no source")
        if r["state"] not in STATES:
            faults.append(f"{where}: state is not none, partial or done: {r['state']!r}")
        if len(r["items"]) != 1:
            faults.append(f"{where}: names {len(r['items'])} items, not 1")
            continue
        item = r["items"][0]
        if item not in open_items and item not in done_items:
            faults.append(f"{where}: item is not in TODO.md or TODO.DONE.md: {item}")
        elif (r["state"] == "done") != (item in done_items):
            faults.append(f"{where}: state {r['state']}, but item {item} is {'accepted' if item in done_items else 'open'}")
    for name, n in Counter(r["name"] for r in rows).items():
        if n > 1:
            faults.append(f"feature text is in {n} rows: {name[:60]}")
    for name, n in Counter(open_items + done_items).items():
        if n > 1:
            faults.append(f"item is in the lists {n} times: {name}")

    print("source entries (with a feature row / all):")
    for kind, names in entries.items():
        print(f"  {kind:9}{sum(f'{kind}:{n}' in covered for n in names):4} / {len(names)}")
    total = sum(len(n) for n in entries.values())
    print(f"  {'all':9}{sum(k in covered for k in known):4} / {total}")
    states = Counter(r["state"] for r in rows)
    print(f"features: {len(rows)}  none {states['none']}  partial {states['partial']}  done {states['done']}")
    by_item = Counter(r["items"][0] for r in rows if len(r["items"]) == 1)
    print("features for each item:")
    for item in open_items + done_items:
        if by_item[item]:
            print(f"  {item:20}{by_item[item]:4}  {'accepted' if item in done_items else 'open'}")
    print(f"items: {len(open_items)} open, {len(done_items)} accepted, {sum(1 for i in open_items if not by_item[i])} open with no feature row")
    share = 100 * states["done"] / len(rows) if rows else 0
    print(f"complete: {states['done']} of {len(rows)} features ({share:.1f} %)")
    for fault in faults:
        print("FAULT " + fault)
    ok = not faults and (not args.complete or states["done"] == len(rows))
    print("RESULT " + ("OK" if ok else "FAILED") + (f": {len(faults)} faults" if faults else "")
          + ("" if not args.complete or states["done"] == len(rows) else ": not complete"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
