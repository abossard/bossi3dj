"""Measure the Approach on the city package alone, with no GPU: light flux of each district at each detail level,
the screen track of `landmark:exchange`, and the places on the path where each pair of detail levels switches.

Inputs: the package (`project/city-package/artifacts/package`) and the path of `approach_path.py`.
Outputs: `<traces>/<label>-flux.json`, `<label>-track.json`, `<label>-switch.json`, and the tables on stdout.

Usage: .venv/bin/python three/scenes/synth_borg/tools/approach_measure.py --label run-1
"""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ITEM = ROOT / "three/scenes/synth_borg/project/approach"
PACKAGE = ROOT / "three/scenes/synth_borg/project/city-package/artifacts/package"
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True

import city_package  # noqa: E402  (nearest_cells, footprints: the cell rule of the emission table)

BAR_FLUX = .05                      # TODO.md, approach: equal within 5 %
BAR_STEP = 2.                       # px, TODO.md, approach
WIDTH, HEIGHT, SENSOR = 1920, 1080, 36.   # frame.js SENSOR; Blender sensor fit AUTO, landscape: the width
LUMA = np.array([.2126, .7152, .0722])    # linear Rec. 709 weights: one number for the flux of an RGB sum
# Streaming rule of the scene (stream.js:7-9, scene.js:21) and the horizon rule (scene.js:251-257).
FINE_SLOTS, FINE_REACH, FINE_KEEP, MOVE, ROOF, COARSE_SLOTS = 16, 2210., 2370., 80., .16, 420
# Height fades of the Blender materials, from (weight 0) and full (weight 1), in m over the surface:
# district_light adds the far lights to shells (materials.py:241-243, reach = sat(.000128 * (alt - 3280)));
# orbit_light blends ground and street into the far lights (materials.py:456-458, sat((alt - 8310) / 14200)).
FADES = {"far lights on shells (district_light)": (3280., 3280. + 1 / .000128),
         "ground and street to far lights (orbit_light)": (8310., 8310. + 14200.)}
DTYPE = {"f32": "<f4", "f64": "<f8", "i16": "<i2", "u8": "u1", "u32": "<u4", "i8": "i1"}


def read(entry, names=None):
    buf = (PACKAGE / entry["file"]).read_bytes()
    out = {}
    for a in entry["arrays"]:
        if names is None or a["name"] in names:
            shape = tuple(a["shape"])
            out[a["name"]] = np.frombuffer(buf, DTYPE[a["dtype"]], int(np.prod(shape)), a["offset"]).reshape(shape)
    return out


def polygons(entry):
    """World corner positions (f64), polygon areas and area-weighted centres (Newell's rule, as Blender)."""
    a = read(entry, {"position", "sides", "corners", "material"})
    pos = a["position"].astype(np.float64) + np.array(entry["origin"])
    sides = a["sides"].astype(np.int64)
    start = np.concatenate(([0], np.cumsum(sides)[:-1]))
    corner = a["corners"].astype(np.int64)
    poly = np.repeat(np.arange(len(sides)), sides)
    nxt = np.arange(len(corner)) + 1
    nxt[start + sides - 1] = start
    p, q = pos[corner], pos[corner[nxt]]
    cross = np.zeros((len(sides), 3))
    np.add.at(cross, poly, np.cross(p, q))
    area = np.linalg.norm(cross, axis=1) * .5
    centre = np.stack([np.bincount(poly, p[:, k]) for k in range(3)], 1) / sides[:, None]
    return a["material"], area, centre


# Flux

def flux_table(manifest, emission_entry):
    """Flux of each district at each level. Each emitting polygon counts in the district of its own nearest cell
    (`by polygon`): a row of the emission table can span several districts, and the table puts all of a row in the cell
    of its centre. The sums of the table rows are kept as `rows` for comparison."""
    e = read(emission_entry, {"cell", "cell_flux"})
    radiance = {k: np.array(v) for k, v in emission_entry["radiance"].items()}
    patches = manifest["patches"]
    index = {tuple(p["address"]): n for n, p in enumerate(patches)}
    for key in manifest["levels"]["coarse"] + manifest["levels"]["fine"]:   # the window rule, checked on the data
        b = manifest["batches"][key]
        face, x, y = b["patch"]
        assert b["address"] == [face, 10 * x, 10 * y, 10 * x + 10, 10 * y + 10], key
    P = len(patches)
    rgb = {name: np.zeros((P, 3)) for name in ("fine", "coarse", "planet", "local", "far")}
    rows = {name: np.zeros((P, 3)) for name in ("fine", "coarse", "planet")}
    cell = e["cell"].astype(np.int64)
    owner = np.array([index[(f, i // 10, j // 10)] for f, i, j in cell])
    for level, name in enumerate(("fine", "coarse", "planet")):
        np.add.at(rows[name], owner, e["cell_flux"][:, level, :])
    centre_of_planet = np.array(manifest["frames"]["world"]["planet_centre"])
    local_keys = {}
    for name in ("fine", "coarse", "planet", "local"):
        for key in manifest["levels"][name]:
            entry = manifest["batches"][key]
            slots = entry["materials"]
            emitting = [k in radiance for k in slots]
            if not any(emitting):
                continue
            material, area, centre = polygons(entry)
            chosen = np.flatnonzero(np.array(emitting)[material])
            if not len(chosen):
                continue
            light = area[chosen, None] * np.array([radiance[slots[m]] for m in material[chosen]])
            cells = city_package.nearest_cells(city_package.globe._unit(centre[chosen] - centre_of_planet))
            owners = np.array([index[(f, i // 10, j // 10)] for f, i, j in cells.astype(np.int64)])
            np.add.at(rgb[name], owners, light)
            if name == "local":
                local_keys[key] = light.sum(0).tolist()
    # Far lights: the orbital image over the pixels whose nearest cell is in the patch window. An image in mean
    # radiance (its manifest entry names the unit) counts each pixel x its area on the sphere: flux, as the geometry.
    entry = manifest["far"]["orbital"] if "orbital" in manifest["far"] else manifest["far"]["files"]["orbital"]
    image = next(iter(read(entry).values()))
    pixel = city_package.footprints(image).reshape(-1, 3).astype(np.int64)
    owner = np.array([index[(f, i // 10, j // 10)] for f, i, j in pixel])
    weight = np.ones(image.shape[:2])
    absolute = "mean radiance" in entry.get("unit", "")
    if absolute:
        weight = np.broadcast_to(city_package.beacons.pixel_area(image.shape)[:, None], image.shape[:2])
    np.add.at(rgb["far"], owner, (image[:, :, :3].astype(np.float64) * weight[..., None]).reshape(-1, 3))
    return patches, rgb, local_keys, rows, absolute


def families(emission_entry):
    """Luminance of the emission rows by level, ID family and kind (lamp or window), and the ratio coarse / fine
    for each precinct parcel ID that both levels hold."""
    e = read(emission_entry, {"row_level", "row_key", "row_flux", "id_text"})
    ids = np.array(e["id_text"].tobytes().decode().split("\n"))
    family = np.array([i.split(":", 1)[0] for i in ids])
    keys = emission_entry["keys"]
    window = np.isin(np.array(keys), ["tower", "industrial", "mass"])[e["row_key"]]
    lum = e["row_flux"] @ LUMA
    out = {}
    for level, name in enumerate(emission_entry["levels"]):
        s = e["row_level"] == level
        for f in np.unique(family[s]):
            for kind, k in (("window", window), ("lamp", ~window)):
                t = s & (family == f) & k
                if t.any():
                    out[f"{name} {f} {kind}"] = float(lum[t].sum())
    parcel = (family == "precinct") & window
    fine = parcel & (e["row_level"] == 0)
    coarse = parcel & (e["row_level"] == 1)
    uf, inv = np.unique(ids[fine], return_inverse=True)
    a = dict(zip(uf, np.bincount(inv, lum[fine])))
    uc, inv = np.unique(ids[coarse], return_inverse=True)
    b = dict(zip(uc, np.bincount(inv, lum[coarse])))
    both = sorted(set(a) & set(b))
    r = np.array([b[i] / a[i] for i in both if a[i] > 0])
    return dict(totals=out, parcels=dict(fine_only=len(set(a) - set(b)), coarse_only=len(set(b) - set(a)), both=len(both),
                                         over_bar=int((np.abs(r - 1) > BAR_FLUX).sum()), p05=float(np.percentile(r, 5)),
                                         median=float(np.median(r)), p95=float(np.percentile(r, 95))))


def ratio(a, b):
    return np.where(b > 0, a / np.where(b > 0, b, 1), np.where(a > 0, np.inf, 1.))


def flux_report(patches, rgb, local_keys, row_rgb, absolute):
    y = {k: v @ LUMA for k, v in rgb.items()}
    near = y["planet"] + y["fine"] + y["local"]
    mid = y["planet"] + y["coarse"] + y["local"]
    if absolute:
        far = ("far / mid (orbital image against planet + coarse + local, flux)", ratio(y["far"], mid))
    else:
        far = ("far share / mid share (orbital image against planet + coarse + local)",
               ratio(y["far"] / y["far"].sum(), mid / mid.sum()))
    by_row = {k: v @ LUMA for k, v in row_rgb.items()}
    row_near, row_mid = by_row["planet"] + by_row["fine"] + y["local"], by_row["planet"] + by_row["coarse"] + y["local"]
    pairs = {
        "coarse / fine": ratio(y["coarse"], y["fine"]),
        "mid / near (planet + coarse + local) / (planet + fine + local)": ratio(mid, near),
        far[0]: far[1],
        "rows: coarse / fine": ratio(by_row["coarse"], by_row["fine"]),
        "rows: mid / near": ratio(row_mid, row_near),
        "rows: far share / mid share": ratio(y["far"] / y["far"].sum(), row_mid / row_mid.sum()),
    }
    rows = []
    for n, p in enumerate(patches):
        rows.append(dict(key=p["key"], address=p["address"], **{k: rgb[k][n].tolist() for k in rgb},
                         luminance={k: float(y[k][n]) for k in y},
                         ratios={name: float(r[n]) for name, r in pairs.items()}))
    summary = {}
    for name, r in pairs.items():
        live = np.isfinite(r) & ~((r == 1.) & (near == 0) & (y["far"] == 0))
        over = np.abs(r - 1) > BAR_FLUX
        summary[name] = dict(districts=len(r), over_bar=int(over.sum()), infinite=int((~np.isfinite(r)).sum()),
                             zero=int((r == 0).sum()), median=float(np.median(r[live])) if live.any() else None,
                             p05=float(np.percentile(r[live], 5)), p95=float(np.percentile(r[live], 95)),
                             total=float(y[name.split(" / ")[0].split()[0]].sum()) if name == "coarse / fine" else None)
    totals = {k: float(v.sum()) for k, v in y.items()}
    return dict(bar=BAR_FLUX, unit="m2 x radiance, luminance of linear RGB (Rec. 709 weights), each polygon in the district "
                "of its nearest cell; far: sum of orbital RGB (x pixel area when the image is in mean radiance); "
                "rows: the cell sums of the emission table",
                totals=totals, total_ratio={"coarse / fine": totals["coarse"] / totals["fine"],
                                            "mid / near": float(mid.sum() / near.sum())},
                summary=summary, local_batches=local_keys, districts=rows)


# Screen track

def camera_basis(eye, aim, roll):
    """Blender: (aim - eye).to_track_quat('-Z', 'Y') @ Euler((0, 0, roll)) (runtime.py:178-179)."""
    f = aim - eye
    f /= np.linalg.norm(f)
    right = np.cross(f, (0., 0., 1.))
    right /= np.linalg.norm(right)
    up = np.cross(right, f)
    c, s = math.cos(roll), math.sin(roll)
    return c * right + s * up, -s * right + c * up, f


def project(point, eye, aim, lens, roll):
    x, y, f = camera_basis(eye, aim, roll)
    d = point - eye
    depth = d @ f
    scale = lens / SENSOR * WIDTH
    return WIDTH / 2 + scale * (d @ x) / depth, HEIGHT / 2 - scale * (d @ y) / depth, depth


def track_report(manifest, path):
    entry = manifest["batches"]["local/Exchange"]
    ids = read(entry, {"id_text"})["id_text"].tobytes().decode().split("\n")
    pos = read(entry, {"position"})["position"].astype(np.float64) + np.array(entry["origin"])
    point = (pos.min(0) + pos.max(0)) / 2
    c = {name: i for i, name in enumerate(path["columns"])}
    rows = []
    for r in path["rows"]:
        eye = np.array(r[c["eye_x"]:c["eye_z"] + 1])
        aim = np.array(r[c["aim_x"]:c["aim_z"] + 1])
        u, v, depth = project(point, eye, aim, r[c["lens"]], r[c["roll"]])
        inside = bool(depth > 0 and 0 <= u < WIDTH and 0 <= v < HEIGHT)
        rows.append([r[c["time"]], r[c["height"]], u, v, depth, inside])
    steps = []
    for n in range(1, len(rows)):
        a, b = rows[n - 1], rows[n]
        steps.append([n, math.hypot(b[2] - a[2], b[3] - a[3]), a[5] and b[5]])
    both = [s for s in steps if s[2]]
    over = [s for s in both if s[1] > BAR_STEP]
    worst = max(both, key=lambda s: s[1]) if both else None
    runs, start = [], None
    for s in steps + [[len(rows), 0., False]]:
        if s[2] and s[1] > BAR_STEP:
            start = s[0] if start is None else start
        elif start is not None:
            runs.append([start, s[0] - 1]); start = None
    return dict(id=ids[0], point=point.tolist(), point_rule="centre of the bounding box of batch local/Exchange, world m",
                bar=BAR_STEP, size=[WIDTH, HEIGHT], updates=len(rows), in_frame=sum(r[5] for r in rows),
                steps_in_frame=len(both), over_bar=len(over), worst=worst,
                over_runs=[[a, b, rows[a][0], rows[b][0], rows[a][1], rows[b][1]] for a, b in runs],
                columns=["time", "height", "u", "v", "depth", "in_frame"], rows=rows,
                step_columns=["update", "px", "both_in_frame"], steps=steps)


# Switches

def switch_report(manifest, path, flux):
    world = manifest["frames"]["world"]
    radius, centre = world["radius"], np.array(world["planet_centre"])
    patches = manifest["patches"]
    N = len(patches)
    pc = np.array([p["centre"] for p in patches]) - centre
    direction = pc / np.linalg.norm(pc, axis=1)[:, None]
    reach = np.array([p["radius"] for p in patches]) / radius + ROOF
    has = [np.array([p["coarse"] for p in patches]), np.array([p["fine"] for p in patches])]
    lo, hi = np.full((N, 3), np.inf), np.full((N, 3), -np.inf)
    keyed = {p["key"]: n for n, p in enumerate(patches)}
    for key in manifest["levels"]["coarse"]:
        entry = manifest["batches"][key]
        pos = read(entry, {"position"})["position"]
        n = keyed[key.split("/", 1)[1]]
        lo[n] = entry["origin"] + pos.min(0).astype(np.float64)
        hi[n] = entry["origin"] + pos.max(0).astype(np.float64)
    planet = [manifest["batches"][k] for k in manifest["levels"]["planet"]]
    pn = np.array([b["normal"] for b in planet])
    ph = np.array([b["horizon"] for b in planet])
    c = {name: i for i, name in enumerate(path["columns"])}
    near_ratio = {r["key"]: r["ratios"] for r in flux["districts"]}
    last = None
    fine_shown = np.zeros(N, bool)
    coarse_shown = np.zeros(N, bool)
    planet_shown = np.zeros(len(planet), bool)
    events, counts = [], []

    def keep_nearest(want, d, k):
        idx = np.flatnonzero(want)
        if len(idx) > k:
            drop = idx[np.argsort(d[idx], kind="stable")[k:]]
            want[drop] = False
        return want

    for n, r in enumerate(path["rows"]):
        eye = np.array(r[c["eye_x"]:c["eye_z"] + 1])
        rel = eye - centre
        rr = np.linalg.norm(rel)
        angle = math.acos(min(1., radius / max(1., rr)))
        if last is None or not np.sum((eye - last) ** 2) <= MOVE * MOVE:   # stream.js tick: plan after 80 m
            last = eye
            a = np.arccos(np.clip(direction @ rel / rr, -1, 1))
            want0 = keep_nearest(has[0] & (a <= angle + reach), a, COARSE_SLOTS)
            gap = np.maximum(0, np.maximum(lo - eye, eye - hi))
            d = np.sqrt((gap ** 2).sum(1))
            want1 = keep_nearest(has[1] & (d < np.where(fine_shown, FINE_KEEP, FINE_REACH)), d, FINE_SLOTS)
            dist_fine = d
        fine_now = want1.copy()                      # loads are instant here: a wanted form is ready
        coarse_now = want0 & ~fine_now
        planet_now = pn @ (rel / rr) >= np.cos(angle + ph)
        for p in np.flatnonzero(fine_now != fine_shown):
            on = bool(fine_now[p])
            events.append(dict(update=n, time=r[c["time"]], height=r[c["height"]], key=patches[p]["key"],
                               pair="coarse -> fine" if on else "fine -> coarse",
                               distance=float(dist_fine[p]), coarse_shown_after=bool(coarse_now[p]),
                               flux_coarse_over_fine=near_ratio[patches[p]["key"]]["coarse / fine"]))
        for p in np.flatnonzero((coarse_now != coarse_shown) & (fine_now == fine_shown)):
            events.append(dict(update=n, time=r[c["time"]], height=r[c["height"]], key=patches[p]["key"],
                               pair="coarse over horizon" if coarse_now[p] else "coarse under horizon",
                               angle=float(np.degrees(np.arccos(np.clip(direction[p] @ rel / rr, -1, 1))))))
        for b in np.flatnonzero(planet_now != planet_shown):
            events.append(dict(update=n, time=r[c["time"]], height=r[c["height"]], key=manifest["levels"]["planet"][b],
                               pair="planet over horizon" if planet_now[b] else "planet under horizon"))
        fine_shown, coarse_shown, planet_shown = fine_now, coarse_now, planet_now
        counts.append([n, int(fine_now.sum()), int(coarse_now.sum()), int(planet_now.sum())])
    heights = [r[c["height"]] for r in path["rows"]]
    fade = [dict(update=n, time=path["rows"][n][c["time"]], height=heights[n],
                 pair=f"Blender fade, {name}: height crosses {edge:.0f} m " + ("down" if h < edge else "up"))
            for name, edges in FADES.items() for edge in edges
            for n in range(1, len(heights)) for h in [heights[n]] if (heights[n - 1] - edge) * (h - edge) < 0]
    summary = {}
    for e in events + fade:
        s = summary.setdefault(e["pair"], dict(events=0, first=None, last=None, heights=[math.inf, -math.inf], distances=[]))
        s["events"] += 1
        s["first"] = e["time"] if s["first"] is None else s["first"]
        s["last"] = e["time"]
        s["heights"] = [min(s["heights"][0], e["height"]), max(s["heights"][1], e["height"])]
        if "distance" in e:
            s["distances"].append(e["distance"])
    for s in summary.values():
        d = s.pop("distances")
        s["distance"] = [min(d), max(d)] if d else None
    return dict(rule=dict(fine=f"box distance < {FINE_REACH} m to enter, < {FINE_KEEP} m to stay, {FINE_SLOTS} nearest (stream.js:8, 69)",
                          coarse=f"patch over the horizon: angle <= horizon angle + radius / R + {ROOF}, {COARSE_SLOTS} nearest (stream.js:61, scene.js:21)",
                          planet="normal . eye direction >= cos(horizon angle + horizon) (scene.js:251-257)",
                          plan=f"again after the eye moved {MOVE} m (stream.js tick)", loads="instant: no Worker time",
                          fades={k: list(v) for k, v in FADES.items()}, fades_in_scene="none (look.js)"),
                summary=summary, events=events + fade, count_columns=["update", "fine", "coarse", "planet"], counts=counts)


# Output

def table(rows, header):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(lines)


def main():
    global PACKAGE
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--path", type=Path, default=ITEM / "traces/path-run-1.json")
    parser.add_argument("--traces", type=Path, default=ITEM / "traces")
    parser.add_argument("--label", required=True)
    parser.add_argument("--package", type=Path, default=PACKAGE)
    args = parser.parse_args()
    PACKAGE = args.package
    manifest = json.loads((PACKAGE / "manifest.json").read_text())
    path = json.loads(args.path.read_text())
    patches, rgb, local_keys, rows, absolute = flux_table(manifest, manifest["lights"]["emission"])
    flux = flux_report(patches, rgb, local_keys, rows, absolute)
    flux["families"] = families(manifest["lights"]["emission"])
    track = track_report(manifest, path)
    switch = switch_report(manifest, path, flux)
    for name, data in (("flux", flux), ("track", track), ("switch", switch)):
        (args.traces / f"{args.label}-{name}.json").write_text(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")

    print("## Flux of each district (600 patches), bar", BAR_FLUX)
    print("totals (luminance):", {k: f"{v:.6g}" for k, v in flux["totals"].items()})
    print("total ratios:", {k: f"{v:.4f}" for k, v in flux["total_ratio"].items()})
    print(table([[k, s["districts"], s["over_bar"], s["infinite"], s["zero"], f"{s['p05']:.3f}", f"{s['median']:.3f}",
                  f"{s['p95']:.3f}"] for k, s in flux["summary"].items()],
                ["pair", "districts", "over bar", "infinite", "zero", "p05", "median", "p95"]))
    print("\nby level, ID family and kind (luminance):")
    print(table([[k, f"{v:.4g}"] for k, v in flux["families"]["totals"].items()], ["level family kind", "flux"]))
    print("precinct parcels, windows, coarse / fine:", flux["families"]["parcels"])
    print("\n## Screen track of", track["id"], "at", track["point"])
    print(f"updates {track['updates']}, in frame {track['in_frame']}, steps in frame {track['steps_in_frame']}, "
          f"over {BAR_STEP} px {track['over_bar']}, worst {track['worst']}")
    print(table([[a, b, f"{ta:.3f}", f"{tb:.3f}", f"{ha:.0f}", f"{hb:.0f}"] for a, b, ta, tb, ha, hb in track["over_runs"]],
                ["from update", "to update", "from s", "to s", "from height m", "to height m"]))
    print("\n## Switches on the path")
    print(table([[k, s["events"], f"{s['first']:.3f}", f"{s['last']:.3f}", f"{s['heights'][0]:.0f} .. {s['heights'][1]:.0f}",
                  "" if s["distance"] is None else f"{s['distance'][0]:.0f} .. {s['distance'][1]:.0f}"]
                 for k, s in sorted(switch["summary"].items())],
                ["pair", "events", "first s", "last s", "height m", "distance m"]))


if __name__ == "__main__":
    main()
