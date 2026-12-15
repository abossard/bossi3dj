"""Window flux of the coarse proxies against the fine patch, for each patch of the Planet, from the generators.

For each patch: the fine window flux (area x WINDOW weight) by family, the side and roof area of the proxies,
the flux that the proxies carry with their keys, and the most they can carry (all sides and roofs at the brightest
key). For each precinct parcel in both levels: the wall area of the proxy against the wall area of the fine parcel
(a wall is a polygon whose normal is less than 60 degrees from horizontal).

Usage: .venv/bin/python three/scenes/synth_borg/tools/approach_proxy.py --out <trace.json> [patch keys]
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "blender/scenes"), str(ROOT / "blender")]

from synth_borg import globe, midrise, neighbourhood, precinct  # noqa: E402
from synth_borg.beacons import WINDOW  # noqa: E402
from synth_borg.fabric import CENTRE, WORLD  # noqa: E402


def polygons(batch):
    quads = batch.v[batch.f].astype(np.float64)
    area = midrise._area(quads)
    centre = quads.mean(1)
    normal = globe._unit(np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1]))
    wall = np.abs((normal * globe._unit(centre - CENTRE)).sum(1)) < .5
    weight = np.array([WINDOW.get(k, 0.) for k in batch.m])
    return area, area * weight, wall


def patch(raw, cell):
    face, x, y = cell.address
    key = f"patch.{globe.FACES[face][0]}.{x}.{y}"
    fine = neighbourhood.district(raw, cell.address)
    coarse = midrise.build(raw, cell.address, WORLD)
    if fine is None or coarse is None:
        return key, None
    area, flux, wall = polygons(fine)
    family = {}
    for k, (a, b) in fine.districts.items():
        f = k.split(":", 1)[0]
        family[f] = family.get(f, 0.) + float(flux[a:b].sum())
    c_area, c_flux, _ = polygons(coarse)
    sides, roofs = c_area.reshape(-1, 5)[:, :4].sum(1), c_area.reshape(-1, 5)[:, 4]
    top = max(WINDOW.values())
    walls = []
    for k, (a, b) in coarse.districts.items():
        if k in fine.districts:
            s, e = fine.districts[k]
            walls.append((float(c_area[a:a + 4].sum()), float(area[s:e][wall[s:e]].sum())))
    walls = np.array(walls) if walls else np.zeros((0, 2))
    return key, dict(fine=float(flux.sum()), families=family, coarse=float(c_flux.sum()),
                     ratio=float(c_flux.sum() / flux.sum()) if flux.sum() > 0 else None,
                     capacity=float(top * (sides.sum() + roofs.sum())), side_area=float(sides.sum()),
                     roof_area=float(roofs.sum()), proxies=len(sides),
                     wall_ratio_median=float(np.median(walls[:, 0] / walls[:, 1])) if len(walls) else None,
                     wall_area=[float(walls[:, 0].sum()), float(walls[:, 1].sum())])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("keys", nargs="*")
    args = parser.parse_args()
    raw = neighbourhood.network(4096)
    rows = {}
    for cell in precinct.patches():
        face, x, y = cell.address
        if args.keys and f"patch.{globe.FACES[face][0]}.{x}.{y}" not in args.keys:
            continue
        key, row = patch(raw, cell)
        if row is not None:
            rows[key] = row
    live = {k: r for k, r in rows.items() if r["ratio"] is not None}
    short = {k: r for k, r in live.items() if r["capacity"] < r["fine"]}
    over = {k: round(r["ratio"], 4) for k, r in live.items() if abs(r["ratio"] - 1) > .05}
    walls = np.array([r["wall_area"] for r in live.values()])
    summary = dict(patches=len(live), over_bar=over, capacity_short={k: round(r["capacity"] / r["fine"], 4) for k, r in short.items()},
                   wall_area_proxy_over_fine=float(walls[:, 0].sum() / walls[:, 1].sum()) if len(walls) else None)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dict(summary=summary, patches=rows), indent=1))
    print(json.dumps(summary, indent=1))
    for k in sorted(over):
        print(k, json.dumps(rows[k]))


if __name__ == "__main__":
    main()
