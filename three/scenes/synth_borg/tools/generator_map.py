"""Map the SYNTH-BORG generator modules with no Blender: builders, arrays, hashes, seconds and Blender needs.

    .venv/bin/python three/scenes/synth_borg/tools/generator_map.py [--label NAME]

1. Import each module of blender/scenes/synth_borg/ in plain Python, on the search path
   that the scene sets itself (build.py:12, runtime.py:25).
2. Run each builder that needs no Blender data. Time it and hash its arrays.
   A call that needs Blender data gets an inert stand-in object. Its first use stops the call.
3. Import the modules that failed on bpy or mathutils again, with inert stand-ins for
   those two modules, and run their builders the same way.

A stop is reported with the deepest frame in blender/scenes/synth_borg/: that line ties
the builder to Blender. Writes project/generator-map/traces/<label>.json and <label>.md.
Binds no port, starts no Blender and writes no bytecode into blender/.
"""
import argparse
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys
import time
import traceback
import types

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
SCENE = ROOT / "blender/scenes/synth_borg"
OUT = ROOT / "three/scenes/synth_borg/project/generator-map/traces"
sys.path[:0] = [str(ROOT / "blender/scenes"), str(ROOT / "blender")]
WIDTH = 4096
SIM_FRAMES = 3600
SIM_DT = 1 / 60


class BlenderNeed(Exception):
    pass


class Inert:
    """Stands in for Blender data. Any use raises at the line of the caller."""

    def __init__(self, name):
        object.__setattr__(self, "_name", name)

    def __getattr__(self, key):
        raise BlenderNeed(f"{self._name}.{key}")

    def __call__(self, *args, **kwargs):
        raise BlenderNeed(f"{self._name}(...)")

    def __getitem__(self, key):
        raise BlenderNeed(f"{self._name}[{key!r}]")

    def __iter__(self):
        raise BlenderNeed(f"iter({self._name})")

    def __bool__(self):
        raise BlenderNeed(f"bool({self._name})")


class InertModule(types.ModuleType):
    def __getattr__(self, key):
        if key.startswith("__"):
            raise AttributeError(key)
        return Inert(f"{self.__name__}.{key}")


def stop_of(error):
    frames = [f for f in traceback.extract_tb(error.__traceback__) if Path(f.filename).resolve().parent == SCENE]
    if not frames:
        return None
    f = frames[-1]
    return dict(file=f"blender/scenes/synth_borg/{Path(f.filename).name}", line=f.lineno, code=(f.line or "").strip(),
                error=f"{type(error).__name__}: {error}")


# Arrays and their hash

def plain(value):
    if is_dataclass(value):
        return plain(asdict(value))
    if isinstance(value, dict):
        return {(k if isinstance(k, str) else repr(k)): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [plain(v) for v in (sorted(value) if isinstance(value, (set, frozenset)) else value)]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


class Record:
    def __init__(self, value):
        self.text = json.dumps(plain(value), separators=(",", ":"))
        self.size = len(value) if hasattr(value, "__len__") else 1


def mesh(v, f, m, districts=None):
    if isinstance(f, np.ndarray):
        sides = np.full(len(f), f.shape[1], np.int32)
        corners = f.ravel().astype(np.int32)
    else:
        sides = np.fromiter((len(p) for p in f), np.int32, len(f))
        corners = np.fromiter((i for p in f for i in p), np.int64, int(sides.sum())).astype(np.int32)
    result = dict(vertices=np.asarray(v) if isinstance(v, np.ndarray) else np.asarray(v, np.float64).reshape(-1, 3),
                  sides=sides, corners=corners)
    if m is not None:
        result["materials"] = np.asarray(m, dtype=str)
    if districts is not None:
        result["ids"] = np.asarray(list(districts), dtype=str)
        result["ranges"] = np.asarray(list(districts.values()), np.int64).reshape(-1, 2)
    return result


def batch(b):
    if getattr(b, "uv", None) is not None:
        result = mesh(b.v, b.f, b.m, b.districts)
        result["uv"] = np.asarray(b.uv)
        return result
    return mesh(b.v, b.f, b.m, getattr(b, "districts", None))


def stack(named):
    """Join many batches. 'batches' holds each name and its face count."""
    parts = [(name, batch(b)) for name, b in named if b is not None]
    keys = sorted({k for _, p in parts for k in p})
    result = {k: np.concatenate([p[k] for _, p in parts if k in p]) for k in keys}
    result["batches"] = np.asarray([name for name, _ in parts], dtype=str)
    result["batch_faces"] = np.asarray([len(p["sides"]) for _, p in parts], np.int64)
    return result


def volumes(items):
    items = list(items)
    return dict(ids=np.asarray([v.id for v in items], dtype=str),
                boxes=np.asarray([(v.x, v.y, v.bottom, v.width, v.depth, v.top) for v in items], np.float64).reshape(-1, 6))


def short(dtype):
    return {"f": "f", "i": "i", "u": "u", "b": "bool", "U": "str"}.get(dtype.kind, dtype.kind) + (
        str(dtype.itemsize * 8) if dtype.kind in "fiu" else "")


def describe(arrays):
    h = hashlib.sha256()
    shapes = []
    for key in sorted(arrays):
        a = arrays[key]
        h.update(key.encode() + b"\0")
        if isinstance(a, Record):
            h.update(a.text.encode())
            shapes.append(f"{key} {a.size} entries")
            continue
        a = np.asarray(a)
        h.update(f"{a.dtype.str}{a.shape}".encode())
        h.update("\0".join(a.ravel().tolist()).encode() if a.dtype.kind == "U" else np.ascontiguousarray(a).tobytes())
        shapes.append(f"{key} {'x'.join(map(str, a.shape)) or 'scalar'} {short(a.dtype)}")
    return shapes, h.hexdigest()


# One row per call

ROWS = []


def run(module, function, make, phase="plain"):
    row = dict(module=module, function=function, phase=phase)
    start = time.perf_counter()
    try:
        arrays = make()
    except Exception as error:
        row["seconds"] = round(time.perf_counter() - start, 3)
        row["stop"] = stop_of(error)
        row["status"] = "stopped" if row["stop"] else "error"
        if not row["stop"]:
            row["error"] = traceback.format_exc()
    else:
        row["seconds"] = round(time.perf_counter() - start, 3)
        row["status"] = "ran"
        if arrays is not None:
            row["arrays"], row["hash"] = describe(arrays)
    ROWS.append(row)
    print(f"{row['status']:8} {row['seconds']:8.2f}s {module}.{function}", flush=True)
    return arrays if row["status"] == "ran" else None


def skip(module, function, reason):
    ROWS.append(dict(module=module, function=function, phase="plain", status="not run", reason=reason, seconds=0.))


def show_controls():
    """The control defaults of the Blender scene, as runtime.controls reads them (runtime.py:30-32)."""
    rows = json.loads((ROOT / "osc/contract.json").read_text())["controls"]
    return {r["address"][4:]: r["default"] for r in rows if "borg" in (r.get("blender") or {}).get("scenes", [])}


def directions(width=1024):
    lat = ((np.arange(width // 2) + .5) * 2 / width - .5) * np.pi
    lon = ((np.arange(width) + .5) / width - .5) * 2 * np.pi
    c = np.cos(lat[:, None])
    return np.stack((c * np.sin(lon), np.broadcast_to(np.sin(lat[:, None]), (width // 2, width)), c * np.cos(lon)), axis=-1)


def imports(names):
    failed = {}
    for name in names:
        row = dict(module=name, function="(import)", phase="plain")
        start = time.perf_counter()
        try:
            importlib.import_module("synth_borg." + name)
        except Exception as error:
            row.update(status="stopped", stop=stop_of(error))
            failed[name] = error
        else:
            row["status"] = "ran"
        row["seconds"] = round(time.perf_counter() - start, 3)
        ROWS.append(row)
        print(f"{row['status']:8} {row['seconds']:8.2f}s {name} (import)", flush=True)
    return failed


def pure_builders():
    from synth_borg import (architecture, atlas, beacons, camera, catalog, exchange, fabric, frontage, globe, headland,
                            high_city, irradiance, layout, lower_links, midrise, motorway, neighbourhood, precinct,
                            relief, roofline, roofscape, seam, section, server, strata, streetside, substrate, supports,
                            surface, surface_city, terraces, traffic, transfer, vehicles, wards)
    WORLD = fabric.WORLD

    grid = directions()
    run("strata", "history(directions 512x1024)", lambda: dict(zip(("count", "use", "age"), strata.history(grid))))
    run("strata", "surface(directions 512x1024)", lambda: dict(zip(("relief", "trench", "prominence"), strata.surface(grid))))

    def charts():
        xy = np.linspace(-3400, 3400, 769)
        x, y = np.meshgrid(xy, xy)
        u, v = layout.plane(x, y)
        a, b = layout.survey(u, v)
        return dict(plane=np.stack((u, v), -1), round_trip_error=np.array(np.hypot(a - x, b - y).max()))
    run("layout", "plane, survey (769x769 grid)", charts)

    run("traffic", "make_stops()", lambda: dict(stops=Record(traffic.make_stops())))
    run("traffic", "NODES, OPEN_LINKS", lambda: dict(nodes=Record(traffic.NODES), links=np.asarray(sorted(traffic.OPEN_LINKS))))
    run("section", "trunk()", lambda: dict(path=np.asarray(section.trunk())))

    def guides():
        rows = section.guides()
        return dict(edges=np.asarray([g[0] for g in rows]), materials=np.asarray([g[1] for g in rows], dtype=str),
                    values=np.asarray([g[2:] for g in rows], np.float64))
    run("section", "guides() lamp runs", guides)
    run("section", "vaults()", lambda: volumes(section.vaults().values()))
    run("section", "vents()", lambda: dict(vents=Record(section.vents())))
    run("transfer", "journey(t), t in 0..DURATION step 1/30", lambda: (lambda samples: dict(
        phase=np.asarray([s[0] for s in samples], dtype=str), position=np.asarray([s[1] for s in samples]),
        yaw=np.asarray([s[2] for s in samples]), lifts=np.asarray([s[5] for s in samples])))(
        [transfer.journey(t) for t in np.arange(0, transfer.DURATION, 1 / 30)]))
    run("transfer", "build()", lambda: batch(transfer.build()))

    def ward_arrays():
        items = wards.wards()
        return dict(keys=np.asarray(list(items)), use=np.asarray([w.use for w in items.values()]),
                    hall=np.asarray([w.hall for w in items.values()]),
                    base=volumes(w.base for w in items.values())["boxes"],
                    lid=volumes(w.lid for w in items.values())["boxes"])
    run("wards", "wards()", ward_arrays)
    run("wards", "crossings()", lambda: volumes(wards.crossings().values()))
    run("wards", "neighbours()", lambda: dict(graph=Record(wards.neighbours())))
    run("wards", "forums()", lambda: dict(forums=Record(wards.forums())))
    run("wards", "plots()", lambda: dict(plots=Record(wards.plots())))
    run("wards", "volumes()", lambda: volumes(wards.volumes()))

    def site_arrays():
        items = relief.sites()
        return dict(cells=np.asarray(list(items)), pads=volumes(s.pad for s in items.values())["boxes"],
                    use=np.asarray([s.use for s in items.values()]), prominence=np.asarray([s.prominence for s in items.values()]))
    run("relief", "sites()", site_arrays)
    run("relief", "crowns()", lambda: volumes(relief.crowns().values()))
    run("relief", "corners()", lambda: dict(points=np.asarray(list(relief.corners())), grade=np.asarray(list(relief.corners().values()))))
    run("relief", "arcade()", lambda: volumes(v for pile in relief.arcade().values() for v in pile))
    run("relief", "galleries()", lambda: dict(galleries=Record(relief.galleries())))
    run("relief", "volumes()", lambda: volumes(relief.volumes()))
    run("section", "towers()", lambda: volumes(section.towers().values()))
    run("section", "spans()", lambda: volumes(section.spans()))

    def city_section():
        cells = section.sections()
        unique = list(dict.fromkeys(v for cell in cells.values() for v in cell))
        result = volumes(unique)
        result["cells"] = np.asarray(list(cells))
        result["per_cell"] = np.asarray([len(v) for v in cells.values()])
        return result
    run("section", "sections() city section", city_section)

    run("exchange", "exchange()", lambda: mesh(*exchange.exchange()))
    run("exchange", "lift_cabin()", lambda: mesh(*exchange.lift_cabin()))
    run("exchange", "commuter(0..6)", lambda: stack((f"commuter {i}", architecture_batch(*exchange.commuter(i)))
                                                   for i in range(len(exchange.QUEUE))))

    def fronts():
        b = architecture.Batch()
        lots = [lot for row in wards.plots().values() for lot in row if "facing" in lot]
        for lot in lots:
            x, y, z = lot["position"]
            w, d, h = lot["size"]
            frontage.build(b, section.Volume(lot["id"], x, y, z, w, d, z + h), wards.USES.index(lot["use"]),
                           lot["facing"], lot["seed"], lot["detail"])
        return dict(batch(b), lots=np.array(len(lots)))
    run("frontage", "build() on every roof lot of wards.plots (as architecture.py:143-147)", fronts)

    def compounds():
        b = architecture.Batch()
        cells = [c for c in relief.sites() if c not in relief.crowns()]
        for cell in cells:
            site = relief.sites()[cell]
            p = site.pad
            near = np.hypot(p.x, p.y)
            roofline.build(b, relief.stock(cell), site.use, site.seed, 2 if near < 960 else 1 if near < 2150 else 0)
        return dict(batch(b), lots=np.array(len(cells)))
    run("roofline", "build() on every stock lot (as surface_city.py:59-60)", compounds)

    run("architecture", "districts()", lambda: dict(lots=Record(list(architecture.districts()))))
    for name in ("avenues", "platforms", "corner", "old_quarter", "tunnels"):
        run("architecture", f"{name}()", lambda name=name: batch(getattr(architecture, name)()))
    run("high_city", "build()", lambda: batch(high_city.build()))
    run("high_city", "stacks()", lambda: dict(stacks=Record(list(high_city.stacks()))))
    run("roofscape", "build()", lambda: batch(roofscape.build()))

    def lamp_rows():
        rows = list(roofscape.lamps())
        return dict(points=np.asarray([r[0] for r in rows]), facing=np.asarray([r[1] for r in rows], np.float64),
                    use=np.asarray([r[2] for r in rows]), rise=np.asarray([r[3] for r in rows]),
                    watts=np.asarray([r[4] for r in rows]))
    run("roofscape", "lamps()", lamp_rows)
    run("surface_city", "build()", lambda: batch(surface_city.build()))

    city = {}

    def static():
        city.update(architecture.static_batches())
        return stack(city.items())
    run("architecture", "static_batches()", static)

    def braced():
        report = supports.brace(city)
        return dict(stack(city.items()), report=Record(report))
    run("supports", "brace(static_batches()) as build.py:228", braced)

    run("vehicles", "vehicle(kind, detail) x12", lambda: stack(
        (f"{kind}.{level}", architecture_batch(*vehicles.vehicle(kind, level)))
        for kind in vehicles.VEHICLE_SIZE for level in range(3)))
    run("vehicles", "lamp_mounts() x12", lambda: dict(mounts=Record({
        f"{kind}.{level}": vehicles.lamp_mounts(*vehicles.vehicle(kind, level))
        for kind in vehicles.VEHICLE_SIZE for level in range(3)})))

    run("surface", "SHELL, WINDOW_SIZE", lambda: dict(shell=Record(surface.SHELL), window=np.asarray(surface.WINDOW_SIZE)))
    for name in ("windows", "lens", "cloud", "rooms"):
        run("surface", f"{name}()", lambda name=name: dict(image=getattr(surface, name)()))
    run("surface", "finishes()", lambda: {key: data for key, data in surface.finishes(WORLD)})
    run("substrate", "skin()", lambda: dict(zip(("vertices", "quads", "uv"), substrate.skin())))
    run("substrate", "service_map()", lambda: dict(image=substrate.service_map(WORLD)))
    run("substrate", "night_blocks()", lambda: dict(image=substrate.night_blocks(WORLD)))
    run("atlas", f"atlas(WORLD, {WIDTH})", lambda: dict(image=atlas.atlas(WORLD, WIDTH)))
    run("atlas", "guide_distance()", lambda: dict(image=atlas.guide_distance()))
    raw = run("neighbourhood", f"network({WIDTH}) as build.py:209", lambda: dict(image=neighbourhood.network(WIDTH)))["image"]

    run("globe", "build(raw)", lambda: stack((b.name, b) for b in globe.build(raw, WORLD)))
    run("terraces", "build(raw) with upper_build", lambda: stack((b.name, b) for b in terraces.build(raw, WORLD)))
    run("terraces", "boundary(raw) landing ports", lambda: dict(ports=Record(list(terraces.boundary(raw, WORLD)))))
    run("motorway", "build(raw)", lambda: stack((b.name, b) for b in motorway.build(raw, WORLD)))
    run("lower_links", "build(raw)", lambda: stack((b.name, b) for b in lower_links.build(raw, WORLD)))
    run("seam", "shores()", lambda: dict(zip(("world", "triangles", "inner"), map(np.asarray, seam.shores()))))
    run("seam", "build(WORLD)", lambda: batch(seam.build(WORLD)))

    def patch_index():
        patches = precinct.patches()
        return dict(addresses=np.asarray([p.address for p in patches]), centres=np.asarray([p.centre for p in patches]),
                    radius=np.asarray([p.radius for p in patches]))
    run("precinct", "patches()", patch_index)
    patches = precinct.patches()
    for module, build in ((precinct, precinct.build), (midrise, midrise.build), (streetside, streetside.build),
                          (headland, headland.build)):
        name = module.__name__.split(".")[-1]
        run(name, f"build(raw, address) x{len(patches)}", lambda build=build: stack(
            (str(p.address), build(raw, p.address, WORLD)) for p in patches))
    run("neighbourhood", f"district(raw, address) x{len(patches)}", lambda: stack(
        (str(p.address), neighbourhood.district(raw, p.address)) for p in patches))

    run("irradiance", "occupied()", lambda: dict(mask=irradiance.occupied()))
    run("irradiance", "sources()", lambda: dict(grid=irradiance.sources()))
    skip("irradiance", "solve(grid, points, watts)",
         "inputs come from beacons.collect (a built scene) and lighting.anchors (mathutils): build.py:237-242")
    run("beacons", "collect(scene, LAMP, 2048, raw) far lights", lambda: beacons.collect(Inert("scene"), {}, 2048, raw))
    run("neighbourhood", "fill(mesh, batch)", lambda: neighbourhood.fill(Inert("mesh"), None))
    run("neighbourhood", "Neighbourhood(scene)", lambda: neighbourhood.Neighbourhood(Inert("scene")))

    controls = show_controls()
    sim = {}

    def simulate():
        # Same order as runtime.Display.__init__ (runtime.py:55-58).
        f = fabric.Fabric(WORLD)
        sim["catalog"] = catalog.Catalog(f)
        director = camera.Director(f.seed)
        events = []
        f.subscribe("*", events.append)
        poses, shots, aiming = [], [], 0.
        for _ in range(SIM_FRAMES):
            f.advance(SIM_DT, controls)
            start = time.perf_counter()
            pos, aim, lens, roll = director.frame(SIM_DT, f, controls)
            aiming += time.perf_counter() - start
            poses.append((*pos, *aim, lens, roll))
            shots.append(director.name)
        sim.update(fabric=f, poses=np.asarray(poses, np.float64), shots=np.asarray(shots, dtype=str), aiming=aiming)
        fleet = f.traffic.vehicles
        return dict(vehicles=np.asarray([(v.x, v.y, v.h, v.heading, v.speed, v.load, v.bank, v.pitch, v.acceleration)
                                         for v in fleet], np.float64),
                    states=np.asarray([v.state for v in fleet], dtype=str), field=f.field, current=f.current,
                    swarm=f.swarm, wake=f.wake,
                    event_kinds=np.asarray([e["kind"] for e in events], dtype=str),
                    event_times=np.asarray([e["time"] for e in events], np.float64),
                    event_sources=np.asarray([e["source"] for e in events], dtype=str),
                    event_locations=np.asarray([e["location"] for e in events], np.float64).reshape(-1, 3),
                    event_payloads=Record([e["payload"] for e in events]))
    run("fabric", f"Fabric(WORLD).advance(1/60) x{SIM_FRAMES} with contract defaults", simulate)
    run("camera", f"Director(WORLD).frame(1/60) x{SIM_FRAMES}", lambda: dict(poses=sim["poses"], shots=sim["shots"]))
    # The Director ran inside the fabric loop. Move its time from that row to this one.
    ROWS[-2]["seconds"] = round(ROWS[-2]["seconds"] - sim["aiming"], 3)
    ROWS[-1]["seconds"] = round(sim["aiming"], 3)

    def entities():
        c = sim["catalog"]
        keys = (catalog.ROOT, catalog.LANDMARK, fabric.EXCHANGE, "vehicle:0000", "junction:0,0", "district:0,0")
        return dict(summary=Record(c.summary()), records=Record({k: c.get(k) for k in keys}),
                    near=Record([r["id"] for r in c.near(120, -40, 75.75)]))
    run("catalog", "Catalog(fabric).summary(), get(), near()", entities)

    stops = [(s.id, s.name, s.x, s.y, s.h, s.kind) for s in traffic.make_stops().values()]
    run("server", "_street_map(stops) control page map", lambda: dict(map=Record(server._street_map(stops))))
    skip("server", "Server(fabric, catalog)", "binds udp 9201 and page 9210 (server.py:91, server.py:94), show ports")
    return raw, sim, controls


def architecture_batch(v, f, m):
    from synth_borg.architecture import Batch
    b = Batch()
    b.mesh(v, f, m)
    return b


def inert_builders(failed, raw, sim, controls):
    for name in ("bpy", "mathutils"):
        sys.modules[name] = InertModule(name)
    retry = imports(sorted(failed))
    for row in ROWS[-len(failed):]:
        row["phase"] = "inert bpy"
    from synth_borg.architecture import Batch
    if "materials" not in retry:
        from synth_borg import materials
        run("materials", "LAMP", lambda: dict(lamp=Record(materials.LAMP)), "inert bpy")
        run("materials", "roof_field()", lambda: dict(image=materials.roof_field()), "inert bpy")
        run("materials", "data_textures(raw)", lambda: materials.data_textures(raw), "inert bpy")
        run("materials", "material(key, images)", lambda: materials.material("tower", Inert("images")), "inert bpy")
        run("materials", "sky(scene, images)", lambda: materials.sky(Inert("scene"), Inert("images")), "inert bpy")
    if "lighting" not in retry:
        from synth_borg import lighting
        run("lighting", "install(collection)", lambda: lighting.install(Inert("collection")), "inert bpy")
        run("lighting", "anchors() lamp devices", lambda: lighting.anchors(), "inert bpy")
        run("lighting", "active_lamps(display)", lambda: lighting.active_lamps(Inert("display")), "inert bpy")
    if "runtime" not in retry:
        from synth_borg import runtime
        run("runtime", "controls()", lambda: dict(controls=Record(runtime.controls()),
                                                 same_as_tool=np.array(runtime.controls() == controls)), "inert bpy")
        run("runtime", "lift(swarm)", lambda: dict(points=runtime.lift(sim["fabric"].swarm.reshape(-1, 3).astype(np.float64))),
            "inert bpy")
        run("runtime", "Display(scene)", lambda: runtime.Display(Inert("scene"), seed=1979), "inert bpy")
        skip("runtime", "start(scene)", "binds udp 9201 and page 9210 through Server (runtime.py:325)")
    if "build" not in retry:
        from synth_borg import build
        run("build", "make()", lambda: build.make(), "inert bpy")
        run("build", "data(name, batch, mats)", lambda: build.data("Promenade", Batch(), {}), "inert bpy")
        run("build", "urban_shell(collection, mats, raw)", lambda: build.urban_shell(Inert("collection"), {}, raw),
            "inert bpy")


def need(row):
    if row["status"] == "not run":
        return "not run: " + row["reason"]
    if row["status"] == "error":
        return "ERROR: " + row["error"].strip().splitlines()[-1]
    stop = row.get("stop")
    if stop:
        return f"`{stop['file'].rsplit('/', 1)[-1]}:{stop['line']}` `{stop['code']}`"
    if row["phase"] == "inert bpy":
        return "none in the call; the import needs bpy (row above)"
    return "none"


def table(rows):
    lines = ["| Module | Function | Array shapes | Hash | Seconds | Blender need |", "|---|---|---|---|---:|---|"]
    for r in rows:
        shapes = "<br>".join(r.get("arrays", ())) or "-"
        lines.append(f"| {r['module']} | {r['function']} | {shapes} | {r.get('hash', '-')[:16]} | "
                     f"{r['seconds']:.2f} | {need(r)} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--label", default=datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%SZ"))
    label = parser.parse_args().label
    names = sorted(p.stem for p in SCENE.glob("*.py"))
    sources = {n: hashlib.sha256((SCENE / f"{n}.py").read_bytes()).hexdigest() for n in names}
    started = time.perf_counter()
    failed = imports(names)
    raw, sim, controls = pure_builders()
    inert_builders(failed, raw, sim, controls)
    total = round(time.perf_counter() - started, 1)
    covered = sorted({r["module"] for r in ROWS})
    source_digest = hashlib.sha256("".join(sources[n] for n in names).encode()).hexdigest()
    output_digest = hashlib.sha256("".join(r.get("hash", r["status"]) for r in ROWS).encode()).hexdigest()
    summary = dict(label=label, modules=len(names), modules_with_rows=len(covered), rows=len(ROWS),
                   ran=sum(r["status"] == "ran" for r in ROWS), stopped=sum(r["status"] == "stopped" for r in ROWS),
                   errors=sum(r["status"] == "error" for r in ROWS), not_run=sum(r["status"] == "not run" for r in ROWS),
                   seconds=total, source_digest=source_digest, output_digest=output_digest,
                   python=sys.version.split()[0], numpy=np.__version__, machine=platform.platform(), atlas_width=WIDTH)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{label}.json").write_text(json.dumps(dict(summary=summary, sources=sources, rows=ROWS), indent=1))
    head = "\n".join(f"- {k}: {v}" for k, v in summary.items())
    (OUT / f"{label}.md").write_text(f"# Generator map, {label}\n\n{head}\n\n{table(ROWS)}\n")
    print(json.dumps(summary, indent=1))
    return 1 if summary["errors"] or len(covered) != len(names) else 0


if __name__ == "__main__":
    sys.exit(main())
