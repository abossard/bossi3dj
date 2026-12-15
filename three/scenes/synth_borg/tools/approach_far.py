"""Compare two designs of the far image on one city package, by the flux of each district (item approach, stage 1c).

- Design A: the look image of `beacons.collect`, scaled in each district (the footprint rule of the emission table)
  so that its flux equals the geometry flux of the district (planet + coarse + local, luminance).
- Design B: `beacons.radiance`, the emission rule of `lights/emission.bin` as mean radiance of the ground.

Both are made here from the batches of the package (levels planet, coarse, local and ground), not from Blender.
Flux of a pixel = value x its area on the sphere (`beacons.pixel_area`). Outputs `<traces>/<label>-far.json` and a
table on stdout:
- flux of each district against the geometry flux, for A, B and the image of the package; the geometry flux by the
  rows of the emission table (a row in the cell of its centre) and by polygon (each polygon in the cell of its centre);
- design A: the step of the scale factor across each district border, and the districts it cannot scale;
- both: the flux of blocks of 8 x 8 pixels against B (B is the geometry at the pixel size);
- the network exposure (`beacons.network`) against the flux of B, by district.

Usage: .venv/bin/python three/scenes/synth_borg/tools/approach_far.py --package <folder> --label <label>
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True

import approach_measure as measure  # noqa: E402
import city_package  # noqa: E402
from synth_borg import beacons, neighbourhood  # noqa: E402
from synth_borg.materials import LAMP  # noqa: E402

BLOCK = 8


def scene(manifest):
    """Stand-ins for the Blender objects that the far lights read, from the batch files of the package."""
    objects = []
    for level in ("ground", "planet", "coarse", "local"):
        for key in manifest["levels"].get(level, []):
            entry = manifest["batches"][key]
            material, area, centre = measure.polygons(entry)
            objects.append(city_package.FarObject(dict(name="Borg." + entry["name"], keys=entry["materials"],
                                                       index=material.astype(np.int32), centre=centre.astype(np.float32),
                                                       area=area.astype(np.float32), normal=np.zeros_like(centre))))
    return objects


def polygon_flux(objects, owner_of, count):
    """Geometry flux of each district by the emission rule, each polygon in the district of its own nearest cell."""
    total = np.zeros(count)
    for obj in objects:
        item = obj.item
        light = np.array([LAMP[k] if k in LAMP else (beacons.WINDOW.get(k, 0.),) * 3 for k in item["keys"]]) @ measure.LUMA
        y = light[item["index"]] * item["area"].astype(np.float64)
        chosen = np.flatnonzero(y > 0)
        if not len(chosen):
            continue
        cells = city_package.nearest_cells(city_package.globe._unit(item["centre"][chosen].astype(np.float64)
                                                                    - city_package.CENTRE)).astype(np.int64)
        np.add.at(total, [owner_of[(f, i // 10, j // 10)] for f, i, j in cells], y[chosen])
    return total


def stats(r):
    r = r[np.isfinite(r)]
    return dict(count=int(len(r)), over_bar=int((np.abs(r - 1) > measure.BAR_FLUX).sum()),
                p05=float(np.percentile(r, 5)), median=float(np.median(r)), p95=float(np.percentile(r, 95)),
                low=float(r.min()), high=float(r.max()))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--traces", type=Path, default=measure.ITEM / "traces")
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    measure.PACKAGE = args.package
    manifest = json.loads((args.package / "manifest.json").read_text())
    patches, rgb, *_ = measure.flux_table(manifest, manifest["lights"]["emission"])
    geometry = (rgb["planet"] + rgb["coarse"] + rgb["local"]) @ measure.LUMA
    raw = neighbourhood.network(city_package.WIDTH)
    objects = type("Scene", (), {"objects": scene(manifest)})
    look = beacons.collect(objects, LAMP, 2048, raw)[:, :, :3]
    b = beacons.radiance(objects, LAMP, 2048)
    package = next(iter(measure.read(manifest["far"]["orbital"]).values()))[:, :, :3]
    h, w = b.shape[:2]
    area = np.broadcast_to(beacons.pixel_area(b.shape)[:, None], (h, w))
    index = {tuple(p["address"]): n for n, p in enumerate(patches)}
    cells = city_package.footprints(b).reshape(-1, 3).astype(np.int64)
    owner = np.array([index[(f, i // 10, j // 10)] for f, i, j in cells]).reshape(h, w)
    P = len(patches)
    by_polygon = polygon_flux(objects.objects, index, P)

    def flux(image):
        return np.bincount(owner.ravel(), (image.astype(np.float64) @ measure.LUMA * area).ravel(), P)

    # Design A: the look, scaled in each district to the geometry flux.
    look_flux = flux(look)
    scale = np.where(look_flux > 0, geometry / np.where(look_flux > 0, look_flux, 1), np.nan)
    a = look * np.nan_to_num(scale)[owner][..., None]
    pairs = {}
    for da, db in ((owner, np.roll(owner, -1, 1)), (owner[:-1], owner[1:])):
        cut = da != db
        for x, y in zip(da[cut].tolist(), db[cut].tolist()):
            pairs[(min(x, y), max(x, y))] = None
    borders = np.array(list(pairs))
    sa, sb = scale[borders[:, 0]], scale[borders[:, 1]]
    live = np.isfinite(sa) & np.isfinite(sb) & (sa > 0) & (sb > 0)
    step = np.maximum(sa[live] / sb[live], sb[live] / sa[live])
    design_a = dict(
        cannot_scale=dict(geometry_without_look=int(((look_flux == 0) & (geometry > 0)).sum()),
                          look_without_geometry=int(((look_flux > 0) & (geometry == 0)).sum())),
        scale=dict(p05=float(np.nanpercentile(scale, 5)), median=float(np.nanmedian(scale)),
                   p95=float(np.nanpercentile(scale, 95))),
        borders=dict(pairs=int(len(borders)), both_scaled=int(live.sum()),
                     step_over_5_percent=int((step > 1.05).sum()), step_over_25_percent=int((step > 1.25).sum()),
                     step_over_2=int((step > 2).sum()), median=float(np.median(step)),
                     p95=float(np.percentile(step, 95)), largest=float(step.max())))

    def blocks(image):
        y = image.astype(np.float64) @ measure.LUMA * area
        return y.reshape(h // BLOCK, BLOCK, w // BLOCK, BLOCK).sum((1, 3)).ravel()

    reference = blocks(b)
    lit = reference > 0
    block_stats = {name: stats(blocks(image)[lit] / reference[lit]) for name, image in (("A", a), ("package", package))}
    block_stats["blocks_with_light"] = int(lit.sum())
    exposure = beacons.network(raw, (h, w))
    mean_exposure = np.bincount(owner.ravel(), (exposure * area).ravel(), P) / np.bincount(owner.ravel(), area.ravel(), P)
    b_flux = flux(b)
    density = b_flux / np.bincount(owner.ravel(), area.ravel(), P)
    both = (density > 0) & (mean_exposure > 0)
    pix = (b @ measure.LUMA > 0)
    result = dict(
        label=args.label, package=str(args.package), block_px=BLOCK,
        totals=dict(geometry=float(geometry.sum()), A=float(flux(a).sum()), B=float(b_flux.sum()),
                    package=float(flux(package).sum())),
        district_flux_over_geometry={"A": stats(flux(a)[geometry > 0] / geometry[geometry > 0]),
                                     "B": stats(b_flux[geometry > 0] / geometry[geometry > 0]),
                                     "package": stats(flux(package)[geometry > 0] / geometry[geometry > 0]),
                                     "geometry by polygon": stats(by_polygon[geometry > 0] / geometry[geometry > 0])},
        district_flux_over_geometry_by_polygon={"A": stats(flux(a)[by_polygon > 0] / by_polygon[by_polygon > 0]),
                                                "B": stats(b_flux[by_polygon > 0] / by_polygon[by_polygon > 0])},
        package_equals_B=dict(bit_equal=bool(np.array_equal(package, b)),
                              largest_relative=float(np.max(np.abs(package - b)) / max(float(np.abs(b).max()), 1e-30))),
        design_A=design_a, blocks_over_B=block_stats,
        exposure=dict(range=[float(exposure.min()), float(exposure.max())],
                      district_log_correlation_with_B=float(np.corrcoef(np.log(mean_exposure[both]),
                                                                        np.log(density[both]))[0, 1]),
                      pixel_log_correlation_with_B=float(np.corrcoef(np.log(exposure[pix]),
                                                                     np.log(b[pix] @ measure.LUMA))[0, 1])))
    (args.traces / f"{args.label}-far.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
