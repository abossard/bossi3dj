"""Write the SYNTH-BORG city package from the generators, with no Blender.

    .venv/bin/python three/scenes/synth_borg/tools/city_package.py [--out FOLDER] [--label NAME]

The package definition is project/city-package/proof/PACKAGE.md. This command:
1. calls the generator modules of blender/scenes/synth_borg/ in plain Python (show seed, atlas width 4096);
2. applies the plain form of the rules that live only in Blender functions today (PACKAGE.md section 10);
3. runs those Blender functions against a recorder that stands in for bpy and mathutils, and compares
   their output with the plain form (the copy checks);
4. writes the package to FOLDER (default project/city-package/artifacts/package/) and the checks,
   the report and the sizes to project/city-package/traces/<label>-*.json.

Binds no port, starts no Blender, uses no GPU and writes no bytecode into blender/.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
from itertools import chain
import json
import math
from pathlib import Path
import shutil
import sys
import time
import types

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
SCENE = ROOT / "blender/scenes/synth_borg"
ITEM = ROOT / "three/scenes/synth_borg/project/city-package"
READOUT = ROOT / "three/scenes/synth_borg/project/scene-readout/artifacts/run-1/readout.json"
sys.path[:0] = [str(ROOT / "blender/scenes"), str(ROOT / "blender")]
WIDTH = 4096
ALIGN = 16
SNORM = 32767
WINDOW_WEIGHT = {"tower": .60, "industrial": .24, "mass": .41}   # beacons.py:65-66
SOCKET_LIGHT = {"colour": "(PEARL, ICE, SODIUM)[(kind - 1) % 3]",   # lighting.py:154-156
                "watts": "1970 if kind > 6 else 320 if kind > 3 else 8300"}


# Recorder: stands in for bpy and mathutils. It keeps what a Blender function sets.

class Track:
    """The result of Vector.to_track_quat: keeps the vector that the -Z axis points along."""
    def __init__(self, vector, axis, up):
        self.vector, self.axis, self.up = tuple(float(c) for c in vector), axis, up


class Vector(tuple):
    def __new__(cls, values):
        return super().__new__(cls, (float(c) for c in values))

    def __sub__(self, other):
        return Vector(a - b for a, b in zip(self, other))

    def to_track_quat(self, axis, up):
        return Track(self, axis, up)


class Layer:
    def __init__(self):
        self.values = None
        self.data = self
        self.active_render = False

    def foreach_set(self, attr, values):
        self.values = np.array(values)


class Layers(dict):
    def new(self, name="UVMap", do_init=True):
        self[name] = Layer()
        return self[name]


class Domain:
    def __init__(self, mesh, kind):
        self.mesh, self.kind = mesh, kind

    def __len__(self):
        return self.mesh.count[self.kind]

    def add(self, n):
        self.mesh.count[self.kind] += n

    def foreach_set(self, attr, values):
        self.mesh.sets[(self.kind, attr)] = np.array(values)

    def foreach_get(self, attr, out):
        out[...] = self.mesh.gets[(self.kind, attr)]


class Mesh(dict):
    """Stands in for bpy.types.Mesh in build.data and neighbourhood.fill."""
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.count = dict(vertices=0, loops=0, polygons=0)
        self.sets, self.gets = {}, {}
        self.vertices, self.loops, self.polygons = (Domain(self, k) for k in ("vertices", "loops", "polygons"))
        self.materials = []
        self.uv_layers = Layers()
        self.sharp_angle = None
        self.pydata = None

    def from_pydata(self, vertices, edges, faces):
        self.pydata = vertices
        sides = np.fromiter(map(len, faces), np.int32, len(faces))
        self.count.update(vertices=len(vertices), loops=int(sides.sum()), polygons=len(faces))
        start = np.zeros(len(faces), np.int32)
        np.cumsum(sides[:-1], out=start[1:])
        self.gets[("polygons", "loop_start")] = start
        self.gets[("loops", "vertex_index")] = np.fromiter(chain.from_iterable(faces), np.int32, int(sides.sum()))

    def clear_geometry(self):
        self.count = dict(vertices=0, loops=0, polygons=0)

    def update(self, **kwargs):
        pass

    def set_sharp_from_angle(self, angle):
        self.sharp_angle = angle


class Named:
    def __init__(self, name):
        self.name = name


class Collection:
    def __init__(self):
        self.objects = self
        self.linked = []

    def link(self, obj):
        self.linked.append(obj)


class Light:
    def __init__(self, name, kind):
        self.name, self.type = name, kind


class Thing(dict):
    def __init__(self, name, data):
        super().__init__()
        self.name, self.data = name, data
        self.location = None
        self.rotation_quaternion = None
        self.rotation_mode = None


def install_recorder():
    bpy = types.ModuleType("bpy")
    class Materials:
        def __getitem__(self, name):
            return Named(name)
    bpy.data = types.SimpleNamespace(meshes=types.SimpleNamespace(new=Mesh), materials=Materials(),
                                     lights=types.SimpleNamespace(new=Light), objects=types.SimpleNamespace(new=Thing))
    mathutils = types.ModuleType("mathutils")
    mathutils.Vector = Vector
    sys.modules["bpy"] = bpy
    sys.modules["mathutils"] = mathutils


install_recorder()
from synth_borg import (architecture, beacons, build, exchange, fabric, globe, irradiance, lighting, lower_links,  # noqa: E402
                        materials, midrise, motorway, neighbourhood, precinct, roofscape, seam, section, substrate,
                        supports, surface, terraces, vehicles)
from star_system import AXIS  # noqa: E402

WORLD = fabric.WORLD
RADIUS = fabric.RADIUS
CENTRE = np.array(fabric.CENTRE)
FACE = {label: i for i, (label, *_) in enumerate(globe.FACES)}
LAMP = materials.LAMP
SHELL = materials.SHELL
EMITTERS = tuple(LAMP) + tuple(WINDOW_WEIGHT)


# Plain form of the rules that live only in Blender functions (PACKAGE.md section 10)

def curve(points):
    """build.py:27-33: flat survey metres to the curved Planet."""
    v = np.array(points, dtype=np.float64)
    v[:, 0], v[:, 1] = fabric.plane(v[:, 0], v[:, 1])
    p = (RADIUS + v[:, 2].copy())
    v[:, 2] = RADIUS
    v *= np.expand_dims(p / np.linalg.norm(v, axis=1), 1)
    v[:, 2] -= RADIUS
    return v


def metres_uv(points, start, corners):
    """build.py:41-52: UV set Metres of a static batch, from the flat generator points."""
    points = np.asarray(points, dtype=np.float32)
    coords = points[corners]
    a, b, c = coords[start], coords[start + 1], coords[start + 2]
    axis = np.argmax(np.abs(np.cross(b - a, c - a)), axis=1)
    axis = np.repeat(axis, np.diff(start, append=len(coords)))
    return np.column_stack((np.where(axis == 0, coords[:, 1], coords[:, 0]),
                            np.where(axis == 2, coords[:, 1], coords[:, 2])))


def lens_uv(uv, start, keys):
    """build.py:53-60: UV set Lens of a static batch."""
    repeats = np.diff(start, append=len(uv))
    low = np.minimum.reduceat(uv, start, axis=0)
    span = np.maximum.reduceat(uv, start, axis=0) - low
    inset = (uv - np.repeat(low, repeats, axis=0)) / np.maximum(.0001, np.repeat(span, repeats, axis=0))
    lit = np.fromiter((k in LAMP for k in keys), dtype=bool)
    inset[~np.repeat(lit, repeats)] = 0
    return inset


def static_shading(name, keys, sides):
    """build.py:62-69: which faces are smooth and the angle that makes an edge sharp."""
    vehicle = name.split(".", 1)[0] in ("ground", "car", "transit", "freight")
    if vehicle or name.startswith("Traveller.") or name in (
            "Exchange", "Arcade", "Vaults", "High city", "Roof streets", "Upper city", "Rim", "Promenade",
            "Platforms", "Freight loop") or name.startswith("District."):
        smooth = np.fromiter((key in SHELL for key in keys), bool, len(keys)) & (sides == 4)
        return smooth, (48 if vehicle else 38)
    return None, None


def sockets(batch):
    """neighbourhood.py:60-78: lamp sockets of a streamed or Landings batch: point, aim, kind, polygon."""
    if batch.m is None or not batch.name.startswith(("Precinct.", "Streetside.", "Headland.", "Landings.")):
        return None
    if not any(name in batch.m for name in ("cabin", "service", "amber", "cyan", "route")):
        return None
    kind = {"cabin": 1, "service": 2, "amber": 3, "cyan": 2}
    types_ = np.fromiter((kind.get(key, 0) for key in batch.m), dtype=np.int8)
    lamps = batch.v[batch.f[types_ > 0]].astype(np.float64)
    if not len(lamps):
        return None
    centres = lamps.mean(1)
    outward = globe._unit(np.cross(lamps[:, 1] - lamps[:, 0], lamps[:, 2] - lamps[:, 0]))
    up = globe._unit(centres - CENTRE)
    points = centres + outward * .73
    axes = outward * .84 - up * 1.11
    keyed = types_[types_ > 0]
    if batch.name.startswith("Landings."):
        beds = np.flatnonzero(np.array(batch.m) == "express")
        index = beds[np.searchsorted(beds, np.flatnonzero(types_)) - 1]
        road = batch.v[batch.f[index]].mean(axis=1)
        points = centres + up * .24
        axes = road - points
        keyed = keyed + np.where(np.linalg.norm(axes, axis=1) > 10.5, 6, 3)
    return points, axes, keyed, np.flatnonzero(types_ > 0)


def horizon(v):
    """build.py:117-124: outward normal and horizon angle of a planet batch."""
    points = v - globe.CENTRE
    radii = np.linalg.norm(points, axis=1)
    unit = points / radii[:, None]
    normal = unit.mean(axis=0)
    normal /= np.linalg.norm(normal)
    half_angle = np.arccos(np.clip((unit @ normal).min(), -1, 1))
    return normal, float(half_angle + np.arccos(min(1., RADIUS / radii.max())) + .06)


def network_map(raw):
    """materials.py:41-44."""
    raw = raw.copy()
    raw[:, :, 0] = np.sqrt(raw[:, :, 0] / 10)
    raw[:, :, 1] = np.sqrt(raw[:, :, 1] / 4)
    return raw


def survey_chart():
    """materials.py:46-51."""
    xy = np.linspace(-3400, 3400, 768, dtype=np.float32)
    x, y = fabric.survey(*np.meshgrid(xy, xy))
    chart = np.ones((768, 768, 4), np.float32)
    chart[:, :, 0] = np.clip((x / 240 + 8.5) / 18, .03, .916)
    chart[:, :, 1] = np.clip((y / 240 + 8.5) / 18, .03, .916)
    chart[:, :, 2] = .5 + .27 * np.sin(x * .006 + y * .002) + .19 * np.sin(y * .012 - x * .004)
    return chart


def boarding():
    """build.py:261-279: the boarding bridge."""
    b = architecture.Batch()
    b.box("iron", 0, .024, -.10, 3.8, 2.73, .21)
    b.box("deck", 0, .38, .01, 2.47, 1.86, .051)
    b.box("panel", 0, 1.203, .015, 2.55, .15, 2.88)
    b.box("glass", 0, 1.104, .93, 1.95, .052, 1.22)
    b.box("bay", -.49, 1.063, 1.31, .86, .032, .74)
    b.box("bay", .49, 1.063, 1.31, .86, .032, .74)
    b.box("black", 0, .51, 2.72, 2.82, 1.63, .19)
    b.box("cabin", 0, .47, 2.67, 1.73, .79, .063)
    b.box("edge", 0, -.47, .03, 2.68, .28, .091)
    for k in range(7):
        b.box("black", 0, -.555 + .028 * k, .12, 2.42, .013, .013)
    for x in (-1, 1):
        b.box("panel", x * 1.27, .52, .01, .17, 1.52, 2.89)
        b.box("brass", x * 1.19, -.16, .05, .13, .29, 2.72)
        b.box("amber", x * 1.14, -.326, .24, .048, .079, 1.65)
        b.box("metal", x * .911, .77, .11, .079, .085, 2.49)
        b.box("cabin", x * .919, .695, 1.34, .068, .064, .14)
        b.box("amber", x * 1.29, -.84, .015, .082, .93, .084)
    return b


def shutter():
    """build.py:280-283: one shutter."""
    b = architecture.Batch()
    b.box("hull", 0, 0, 0, 1.21, .08, 2.87)
    b.box("glass", 0, -.05, 1.36, .93, .09, 1.13)
    b.box("cyan", 0, -.08, .8, .91, .09, .09)
    return b


def moon():
    """build.py:213-217: the moon, a sun light. Blender aims a sun along -Z of its XYZ Euler rotation."""
    x, y, z = .52, .75, -.61
    rx = np.array(((1, 0, 0), (0, math.cos(x), -math.sin(x)), (0, math.sin(x), math.cos(x))))
    ry = np.array(((math.cos(y), 0, math.sin(y)), (0, 1, 0), (-math.sin(y), 0, math.cos(y))))
    rz = np.array(((math.cos(z), -math.sin(z), 0), (math.sin(z), math.cos(z), 0), (0, 0, 1)))
    direction = rz @ ry @ rx @ np.array((0., 0., -1.))
    return dict(id="Borg.Moonlight", type="SUN", colour=[.52, .72, 1.], watts=1.42, angle=.145,
                direction=direction.tolist(), position=None, placed="fixed")


# Geometry of polygons and edges

def topology(sides):
    start = np.zeros(len(sides), np.int64)
    np.cumsum(sides[:-1], out=start[1:])
    count = int(sides.sum())
    last = start + sides - 1
    nxt = np.arange(1, count + 1)
    nxt[last] = start
    prv = np.arange(-1, count - 1)
    prv[start] = last
    poly = np.repeat(np.arange(len(sides)), sides)
    return start, nxt, prv, poly


def faces_geometry(points, start, nxt, corners, sides):
    """Newell normal, unit normal, area and centre of each polygon, as Blender computes them."""
    p = points[corners]
    rel = p - np.repeat(p[start], sides, axis=0)
    newell = np.add.reduceat(np.cross(rel, rel[nxt]), start)
    length = np.linalg.norm(newell, axis=1)
    unit = newell / np.where(length > 0, length, 1)[:, None]
    centre = np.add.reduceat(p, start) / sides[:, None]
    return unit, .5 * length, centre


def fans(count, x, y):
    """Join corners pairwise; return the smallest corner index of each joined set."""
    label = np.arange(count)
    while len(x):
        m = np.minimum(label[x], label[y])
        if np.array_equal(label[x], m) and np.array_equal(label[y], m):
            break
        np.minimum.at(label, x, m)
        np.minimum.at(label, y, m)
        while True:
            jumped = label[label]
            if np.array_equal(jumped, label):
                break
            label = jumped
    return label


def shade(points, corners, sides, smooth, angle):
    """PACKAGE.md section 5: face normals, corner normals and the edge counts.

    smooth: bool for each polygon, or None for all flat. angle: degrees, or None for no angle test."""
    start, nxt, prv, poly = topology(sides)
    unit, area, centre = faces_geometry(points, start, nxt, corners, sides)
    a = corners.astype(np.int64)
    b = a[nxt]
    key = np.minimum(a, b) * len(points) + np.maximum(a, b)
    order = np.argsort(key, kind="stable")
    sorted_key = key[order]
    first = np.flatnonzero(np.r_[True, sorted_key[1:] != sorted_key[:-1]])
    users = np.diff(np.r_[first, len(key)])
    pair = first[users == 2]
    c1, c2 = order[pair], order[pair + 1]
    flipped = a[c1] == a[c2]
    stats = dict(edges=len(first), flipped_edges=int(flipped.sum()), edges_over_2_faces=int((users > 2).sum()),
                 open_edges=int((users == 1).sum()), zero_area=int((area == 0).sum()),
                 under_1mm2=int((area < 1e-6).sum()))
    normal = None
    if smooth is not None:
        dot = np.einsum("ij,ij->i", unit[poly[c1]], unit[poly[c2]])
        both = smooth[poly[c1]] & smooth[poly[c2]] & ~flipped
        limit = math.cos(math.radians(angle)) if angle is not None else -2.
        stats["sharp_by_angle"] = int((both & (dot < limit)).sum())
        if angle is not None:
            # Edges whose angle is so near the limit that float32 face normals (Blender) can decide them otherwise.
            stats["near_angle"] = int((both & (np.abs(dot - limit) < 1e-4)).sum())
        join = both & (dot >= limit)
        j1, j2 = c1[join], c2[join]
        label = fans(len(corners), np.r_[j1, nxt[j1]], np.r_[nxt[j2], j2])
        e1 = points[corners[prv]] - points[corners]
        e2 = points[corners[nxt]] - points[corners]
        n1, n2 = np.linalg.norm(e1, axis=1), np.linalg.norm(e2, axis=1)
        cosine = np.einsum("ij,ij->i", e1, e2) / np.where((n1 > 0) & (n2 > 0), n1 * n2, 1)
        weight = np.where((n1 > 0) & (n2 > 0), np.arccos(np.clip(cosine, -1, 1)), 0.)
        weighted = unit[poly] * weight[:, None]
        total = np.stack([np.bincount(label, weighted[:, k], len(corners)) for k in range(3)], axis=1)[label]
        length = np.linalg.norm(total, axis=1)
        normal = np.where(((length > 0) & smooth[poly])[:, None], total / np.where(length > 0, length, 1)[:, None],
                          unit[poly])
    return dict(start=start, nxt=nxt, poly=poly, unit=unit, area=area, centre=centre, normal=normal, stats=stats)


def snorm(v):
    return np.clip(np.round(v * SNORM), -SNORM, SNORM).astype(np.int16)


def faces_arrays(f):
    if isinstance(f, np.ndarray):
        sides = np.full(len(f), f.shape[1], np.uint8)
        corners = np.ascontiguousarray(f, np.uint32).ravel()
    else:
        sides = np.fromiter(map(len, f), np.int64, len(f))
        corners = np.fromiter(chain.from_iterable(f), np.int64, int(sides.sum())).astype(np.uint32)
        if sides.max() > 255:
            raise ValueError("A polygon has more than 255 corners.")
        sides = sides.astype(np.uint8)
    if len(sides) and sides.min() < 3:
        raise ValueError("A polygon has fewer than 3 corners.")
    return sides, corners


def polygon_ids(ranges, count, fallback):
    """Entry 0 is the batch ID. ranges: ID to polygon range (start, end)."""
    table = [fallback, *ranges]
    ids = np.zeros(count, np.uint32)
    if ranges:
        bounds = np.asarray(list(ranges.values()), np.int64).reshape(-1, 2)
        lengths = bounds[:, 1] - bounds[:, 0]
        if (lengths < 0).any() or bounds.min() < 0 or bounds.max() > count:
            raise ValueError("An ID range is outside the batch.")
        offsets = np.repeat(bounds[:, 0] - np.r_[0, np.cumsum(lengths)[:-1]], lengths)
        index = np.arange(int(lengths.sum())) + offsets
        if np.bincount(index, minlength=count).max(initial=0) > 1:
            raise ValueError("Two ID ranges overlap.")
        ids[index] = np.repeat(np.arange(1, len(table), dtype=np.uint32), lengths)
    return table, ids


def concave(points, corners, sides, start, unit):
    """Count polygons with more than 4 corners that are not convex (a fan from corner 0 is wrong for them)."""
    many = np.flatnonzero(sides > 4)
    count = 0
    for k in many:
        p = points[corners[start[k]:start[k] + sides[k]]]
        turn = np.cross(np.roll(p, -1, 0) - p, np.roll(p, -2, 0) - np.roll(p, -1, 0)) @ unit[k]
        count += bool((turn < -1e-9).any())
    return count, len(many)


# Writer

class Writer:
    def __init__(self, out):
        self.out = out
        self.files = {}

    def bin(self, relative, arrays):
        """arrays: (name, array, unit). Returns the array entries."""
        path = self.out / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        entries, offset = [], 0
        digest = hashlib.sha256()
        with open(path, "wb") as handle:
            for name, array, unit in arrays:
                array = np.ascontiguousarray(array)
                if array.dtype.byteorder == ">":
                    raise ValueError("Big-endian array.")
                data = array.tobytes()
                pad = (-offset) % ALIGN
                handle.write(b"\0" * pad)
                digest.update(b"\0" * pad)
                offset += pad
                handle.write(data)
                digest.update(data)
                entries.append(dict(name=name, dtype={"float32": "f32", "float64": "f64", "int16": "i16", "int8": "i8",
                                                      "uint8": "u8", "uint32": "u32", "int32": "i32"}[array.dtype.name],
                                    shape=list(array.shape), offset=offset, bytes=len(data), unit=unit,
                                    sha256=hashlib.sha256(data).hexdigest()))
                offset += len(data)
        self.files[relative] = dict(bytes=offset, sha256=digest.hexdigest())
        return dict(file=relative, bytes=offset, sha256=digest.hexdigest(), arrays=entries)

    def json(self, relative, value):
        path = self.out / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        path.write_bytes(data)
        self.files[relative] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        return dict(file=relative, bytes=len(data), sha256=self.files[relative]["sha256"])


def text(table):
    return np.frombuffer("\n".join(table).encode(), np.uint8)


def ids_digest(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


# The package

class Package:
    def __init__(self, out):
        self.w = Writer(out)
        self.batches = {}
        self.levels = defaultdict(list)
        self.checks = []
        self.report = defaultdict(lambda: defaultdict(int))
        self.winding = defaultdict(lambda: defaultdict(int))
        self.far_items = []          # objects that beacons.collect reads, in Blender scene order
        self.emission = []           # (level, id, key, centre, area, flux)
        self.planet_keys = []
        self.ids = defaultdict(list)
        self.fill = [0, 0]
        self.patch_list = []
        self.extra = {}

    def check(self, rule, equal, items=1, note=None):
        row = dict(rule=rule, equal=bool(equal), items=items)
        if note:
            row["note"] = note
        self.checks.append(row)
        if not equal:
            print(f"CHECK FAILED {rule}", flush=True)

    def family(self, family, **counts):
        for k, v in counts.items():
            self.report[family][k] += int(v)

    def batch(self, level, key, name, world, faces, keys, uv=None, survey=None, ranges=None, fallback=None,
              shading="flat", smooth=None, angle=None, lens=None, extra=None, entry=None, far=None, emit=None):
        """Write one geometry batch. world: V x 3 f64 world (or object) metres."""
        sides, corners = faces_arrays(faces)
        slots = list(dict.fromkeys(keys)) if keys is not None else ["mass"]
        if keys is None:
            material = np.zeros(len(sides), np.uint8)
        else:
            index = {k: i for i, k in enumerate(slots)}
            material = np.fromiter((index[k] for k in keys), np.uint8, len(keys))
        table, polygon_id = polygon_ids(ranges or {}, len(sides), fallback or f"batch:{name}")
        geometry = shade(world, corners, sides, smooth, angle)
        origin = np.round((world.min(0) + world.max(0)) * .5)
        arrays = [("position", (world - origin).astype(np.float32), "m")]
        result = dict(level=level, name=name, origin=origin.tolist(), materials=slots, shading=shading, lens=None,
                      counts=dict(vertices=len(world), polygons=len(sides), corners=len(corners), ids=len(table) - 1))
        if survey is not None:
            survey_origin = np.round((survey.min(0) + survey.max(0)) * .5)
            arrays.append(("survey", (survey - survey_origin).astype(np.float32), "m"))
            result["survey_origin"] = survey_origin.tolist()
        arrays += [("sides", sides, "count"), ("corners", corners, "index")]
        if geometry["normal"] is None:
            arrays.append(("face_normal", snorm(geometry["unit"]), "unit vector x 32767"))
        else:
            arrays.append(("normal", snorm(geometry["normal"]), "unit vector x 32767"))
        if uv is not None:
            arrays.append(("uv", np.asarray(uv, np.float32).reshape(-1, 2), "m"))
        if isinstance(lens, np.ndarray):
            arrays.append(("lens", lens.astype(np.float32), "0..1"))
            result["lens"] = "array"
        elif lens == "quad":
            result["lens"] = "quad"
        arrays += [("material", material, "index"), ("polygon_id", polygon_id, "index"),
                   ("id_text", text(table), "UTF-8")]
        if extra:
            arrays += extra
            result["counts"]["sockets"] = int(next(len(a) for n, a, _ in extra if n == "socket_kind"))
        result.update(self.w.bin(f"batches/{level}/{key.replace(' ', '_')}.bin", arrays))
        result.update(entry or {})
        concave_count, many = concave(world, corners, sides, geometry["start"], geometry["unit"])
        stats = dict(geometry["stats"], polygons_over_4=many, concave_over_4=concave_count)
        result["winding"] = stats
        for k, v in stats.items():
            self.winding[level][k] += v
        self.batches[f"{level}/{key}"] = result
        self.levels[level].append(f"{level}/{key}")
        if far is not None:
            self.far_items.append(dict(name=far, keys=slots, index=material, centre=geometry["centre"].astype(np.float32),
                                       area=geometry["area"].astype(np.float32),
                                       normal=geometry["unit"].astype(np.float32), batch=f"{level}/{key}"))
        if emit is not None:
            self.emit(emit, table, polygon_id, slots, material, geometry)
        return result

    def emit(self, level, table, polygon_id, slots, material, geometry):
        emitting = np.array([k in EMITTERS for k in slots], bool)
        chosen = np.flatnonzero(emitting[material])
        if not len(chosen):
            return
        radiance = np.array([LAMP[k] if k in LAMP else (WINDOW_WEIGHT.get(k, 0.),) * 3 for k in slots], np.float64)
        pair = polygon_id[chosen].astype(np.int64) * 256 + material[chosen]
        groups, inverse = np.unique(pair, return_inverse=True)
        area = geometry["area"][chosen]
        total = np.bincount(inverse, area, len(groups))
        centre = np.stack([np.bincount(inverse, area * geometry["centre"][chosen, k], len(groups)) for k in range(3)], 1)
        plain = np.stack([np.bincount(inverse, geometry["centre"][chosen, k], len(groups)) for k in range(3)], 1)
        count = np.bincount(inverse, minlength=len(groups))
        centre = np.where((total > 0)[:, None], centre / np.where(total > 0, total, 1)[:, None], plain / count[:, None])
        for g, a, c in zip(groups, total, centre):
            key = slots[g % 256]
            self.emission.append((level, table[g // 256], key, c, a, a * radiance[g % 256]))


# Steps

def maps(pkg, raw):
    made = [("windows", "Windows", surface.windows(), "surface.windows"),
            ("lens", "Lens", surface.lens(), "surface.lens"),
            ("cloud", "Cloud", surface.cloud(), "surface.cloud"),
            ("rooms", "Rooms", surface.rooms(WORLD), "surface.rooms"),
            *((key.lower(), key, data, "surface.finishes") for key, data in surface.finishes(WORLD)),
            ("service", "District", substrate.service_map(WORLD), "substrate.service_map"),
            ("relief", "Relief", materials.roof_field(), "materials.roof_field"),
            ("network", "Network", network_map(raw), "materials.data_textures (materials.py:41-44)"),
            ("survey", "Survey", survey_chart(), "materials.data_textures (materials.py:46-51)"),
            ("guide", "Guide", atlas_guide(), "atlas.guide_distance"),
            ("night_blocks", None, substrate.night_blocks(WORLD), "substrate.night_blocks")]
    entries = {}
    for name, image, values, source in made:
        values = np.ascontiguousarray(values, np.float32)
        entry = pkg.w.bin(f"maps/{name}.bin", [("pixels", values, "linear, Non-Color")])
        entry.update(blender_image=f"Borg.{image}" if image else None, made_by=source,
                     interpolation="Linear", extension="EXTEND" if name == "guide" else "REPEAT",
                     blender_bits=8 if image else None)
        entries[name] = entry
        if image:
            pkg.check(f"map {name}: 8-bit Blender pixels equal scene-readout Borg.{image}",
                      readout_image(f"Borg.{image}") in (None, blender_pixels(values)),
                      note=None if readout_image(f"Borg.{image}") else "no readout")
    return entries


def atlas_guide():
    from synth_borg.atlas import guide_distance
    return guide_distance()


_READOUT = None


def readout_image(name):
    global _READOUT
    if _READOUT is None:
        _READOUT = json.loads(READOUT.read_text())["images"] if READOUT.exists() else {}
    image = _READOUT.get(name)
    return image["pixels_sha256"] if image else None


def blender_pixels(values):
    """The sha256 of the pixels that Blender reads back from an 8-bit image after foreach_set (materials.py:24)."""
    v = np.ascontiguousarray(values, np.float32).reshape(-1)
    byte = np.where(v <= 0, 0, np.where(v > np.float32(1 - .5 / 255), 255,
                                         (np.float32(255) * v + np.float32(.5)).astype(np.int64))).astype(np.uint8)
    return hashlib.sha256((byte.astype(np.float32) * np.float32(1 / 255)).tobytes()).hexdigest()


def material_slots():
    class Slots(dict):
        def __missing__(self, key):
            return Named("Borg." + key)
    return Slots()


def compare_data(pkg, label, batch, curved, smooth, angle, uv, lens, flat=True):
    """Run build.data against the recorder and compare it with the plain form."""
    mesh = build.data(label, batch, material_slots(), flat)
    equal = np.array_equal(np.asarray(mesh.pydata, np.float64), curved)
    layers = mesh.uv_layers
    equal &= ("Metres" in layers) == (uv is not None)
    if uv is not None:
        equal &= np.array_equal(layers["Metres"].values, uv.ravel())
    equal &= ("Lens" in layers) == isinstance(lens, np.ndarray)
    if isinstance(lens, np.ndarray):
        equal &= np.array_equal(layers["Lens"].values, lens.ravel())
    recorded = mesh.sets.get(("polygons", "use_smooth"))
    equal &= (recorded is None) == (smooth is None)
    if smooth is not None:
        equal &= np.array_equal(recorded, smooth) and math.isclose(mesh.sharp_angle, math.radians(angle))
    return bool(equal), dict(mesh)


def static(pkg):
    records = []
    original = architecture.build_block

    def recording(batch, lot):
        before = len(batch.f)
        original(batch, lot)
        records.append((batch, lot["id"], before, len(batch.f)))
    architecture.build_block = recording
    try:
        batches = architecture.static_batches()
    finally:
        architecture.build_block = original
    kept = {name: (len(b.f), list(b.f), list(b.m)) for name, b in batches.items()}
    report = supports.brace(batches)
    if report["failed"]:
        raise ValueError(f"Unattached structures: {report['failed'][:3]}")
    appended = all(len(b.f) >= kept[n][0] and b.f[:kept[n][0]] == kept[n][1] and b.m[:kept[n][0]] == kept[n][2]
                   for n, b in batches.items())
    pkg.check("supports.brace only appends polygons, so the lot ranges stay valid", appended, len(batches))
    owner = {id(b): name for name, b in batches.items()}
    ranges = defaultdict(dict)
    for b, lot, start, end in records:
        ranges[owner[id(b)]][lot] = (start, end)
    pkg.family("static", lots=len(records))
    order = [n for n in batches if n.startswith("District.")] + [n for n in batches if not n.startswith("District.")]
    for label in order:
        b = batches[label]
        name = "Night Exchange" if label == "Exchange" else label
        write_data(pkg, "local", label, name, b, ranges.get(label, {}), curved=True,
                   fallback="landmark:exchange" if label == "Exchange" else None, far="Borg." + name)
        pkg.family("static", batches=1, vertices=len(b.v), polygons=len(b.f), ids=len(ranges.get(label, {})))
        pkg.ids["static"] += ranges.get(label, {})
    return report


def write_data(pkg, level, label, name, b, ranges, curved, fallback=None, far=None, entry=None):
    """A batch that Blender builds with build.data (build.py:25-71)."""
    flat = np.asarray(b.v, np.float64).reshape(-1, 3)
    world = curve(flat) if curved else flat
    sides, corners = faces_arrays(b.f)
    start = np.zeros(len(sides), np.int64)
    np.cumsum(sides[:-1].astype(np.int64), out=start[1:])
    slots = list(dict.fromkeys(b.m))
    uv = lens = None
    if any(key in SHELL for key in slots) and label != "swarm":
        uv = metres_uv(b.v, start.astype(np.int32), corners.astype(np.int32))
        if any(key in LAMP for key in slots):
            lens = lens_uv(uv, start.astype(np.int32), b.m)
    smooth, angle = static_shading(label, b.m, sides)
    equal, props = compare_data(pkg, label, b, world, smooth, angle, uv, lens, curved)
    mounts = None
    if label.split(".", 1)[0] in ("ground", "car", "transit", "freight"):
        mounts = {k: list(v) for k, v in vehicles.lamp_mounts(b.v, b.f, b.m).items()}
        equal &= {k: tuple(v) for k, v in props.items()} == {k: tuple(v) for k, v in mounts.items()}
    pkg.check(f"build.data {label}: curve, Metres, Lens, smooth faces, angle, lamp mounts", equal)
    info = dict(entry or {})
    if mounts is not None:
        info["mounts"] = mounts
    # set_sharp_from_angle (build.py:69) sets every face smooth after the flags of build.py:67-68.
    shading = f"angle:{angle}" if smooth is not None else "flat"
    faces = np.ones(len(sides), bool) if smooth is not None else None
    return pkg.batch(level, label, name, world, b.f, b.m, uv=uv, survey=flat if curved else None, ranges=ranges,
                     fallback=fallback, shading=shading, smooth=faces, angle=angle, lens=lens, entry=info, far=far)


def compare_fill(pkg, batch, lens, found):
    mesh = Mesh("Borg." + batch.name)
    neighbourhood.fill(mesh, batch)
    keys = [m.name.removeprefix("Borg.") for m in mesh.materials]
    want = list(dict.fromkeys(batch.m)) if batch.m is not None else ["mass"]
    equal = keys == want
    equal &= ("Lens" in mesh.uv_layers) == (lens == "quad")
    if lens == "quad":
        tile = np.tile(np.array(((0., 0.), (1., 0.), (1., 1.), (0., 1.)), np.float32), (len(batch.f), 1))
        equal &= np.array_equal(mesh.uv_layers["Lens"].values, tile.ravel())
    if batch.m is not None:
        equal &= np.array_equal(mesh.uv_layers["Metres"].values, np.ascontiguousarray(batch.uv).ravel())
    if found is None:
        equal &= "sockets" not in mesh
    else:
        points, axes, keyed, _ = found
        equal &= "sockets" in mesh and mesh["sockets"] == np.column_stack((points, axes, keyed)).ravel().tolist()
    return bool(equal)


def write_globe(pkg, level, key, batch, entry, far=None, emit=None):
    """A GlobeBatch that Blender fills with neighbourhood.fill (neighbourhood.py:35-79)."""
    world = np.asarray(batch.v, np.float64)
    lens = "quad" if batch.m is not None and any(n in batch.m for n in ("cabin", "service", "amber", "cyan", "route")) \
        else None
    found = sockets(batch)
    extra = None
    if found is not None:
        points, axes, keyed, polygon = found
        origin = np.round((world.min(0) + world.max(0)) * .5)
        extra = [("socket_position", (points - origin).astype(np.float32), "m"),
                 ("socket_axis", axes.astype(np.float32), "m"),
                 ("socket_kind", keyed.astype(np.uint8), "code"),
                 ("socket_polygon", polygon.astype(np.uint32), "index")]
    pkg.fill[0] += 1
    pkg.fill[1] += compare_fill(pkg, batch, lens, found)
    # fill writes no sharp_face and no sharp_edge attribute: Blender shades every face smooth.
    return pkg.batch(level, key, batch.name, world, batch.f, batch.m, uv=batch.uv, ranges=batch.districts,
                     shading="smooth", smooth=np.ones(len(batch.f), bool), angle=None,
                     lens=lens, extra=extra, entry=entry, far=far, emit=emit)


def window_of(name):
    """The cell window [face, i0, j0, i1, j1] of a planet batch, from its name."""
    family, rest = name.split(".", 1)
    if family == "Landings":
        cell = rest.split(".", 1)[0]
        i, j = map(int, cell.split(","))
        return [0, i, j, i + 1, j + 1]
    label, x, y = rest.split(".")
    x, y = int(x), int(y)
    if family in ("Globe", "Motorway"):
        x, y = x * globe.BATCH_CELLS, y * globe.BATCH_CELLS
    return [FACE[label], x, y, min(globe.CELLS, x + globe.BATCH_CELLS), min(globe.CELLS, y + globe.BATCH_CELLS)]


def planet(pkg, raw):
    for batch in chain(globe.build(raw, WORLD), motorway.build(raw, WORLD), terraces.build(raw, WORLD),
                       lower_links.build(raw, WORLD)):
        normal, reach = horizon(batch.v)
        family = batch.name.split(".", 1)[0]
        entry = dict(address=window_of(batch.name), normal=normal.tolist(), horizon=reach)
        write_globe(pkg, "planet", batch.name, batch, entry, far="Borg." + batch.name, emit="planet")
        pkg.planet_keys.append(f"planet/{batch.name}")
        pkg.family(family.lower(), batches=1, vertices=len(batch.v), polygons=len(batch.f), ids=len(batch.districts))
        pkg.ids[family.lower()] += batch.districts


def patches(pkg, raw):
    fine_ids = coarse_ids = shared = 0
    for cell in precinct.patches():
        face, x, y = cell.address
        key = f"patch.{globe.FACES[face][0]}.{x}.{y}"
        entry = dict(address=[face, x * precinct.PATCH_CELLS, y * precinct.PATCH_CELLS,
                              (x + 1) * precinct.PATCH_CELLS, (y + 1) * precinct.PATCH_CELLS],
                     patch=list(cell.address), patch_centre=list(cell.centre), patch_radius=cell.radius)
        fine = neighbourhood.district(raw, cell.address)
        coarse = midrise.build(raw, cell.address, WORLD)
        pkg.patch_list.append(dict(key=key, address=list(cell.address), centre=list(cell.centre), radius=cell.radius,
                                   fine=fine is not None, coarse=coarse is not None))
        if fine is not None:
            write_globe(pkg, "fine", key, fine, entry, emit="fine")
            pkg.family("fine", batches=1, vertices=len(fine.v), polygons=len(fine.f), ids=len(fine.districts))
            pkg.ids["fine"] += fine.districts
            fine_ids += len(fine.districts)
        if coarse is not None:
            write_globe(pkg, "coarse", key, coarse, entry, far="Borg." + coarse.name, emit="coarse")
            pkg.family("coarse", batches=1, vertices=len(coarse.v), polygons=len(coarse.f), ids=len(coarse.districts))
            pkg.ids["coarse"] += coarse.districts
            coarse_ids += len(coarse.districts)
            known = set(fine.districts) if fine is not None else set()
            shared += sum(k in known for k in coarse.districts)
    pkg.extra["fine_coarse"] = dict(fine_ids=fine_ids, coarse_ids=coarse_ids, coarse_ids_in_fine_of_same_patch=shared)


def ground(pkg):
    points, quads, uv = substrate.skin()
    pkg.batch("ground", "Night", "Night", np.asarray(points, np.float64), quads, ["planet"] * len(quads),
              uv=uv.reshape(-1, 2), shading="smooth", smooth=np.ones(len(quads), bool), angle=None, far="Borg.Night")
    pkg.family("ground", batches=1, vertices=len(points), polygons=len(quads))


def rim(pkg):
    band = seam.build(WORLD)
    v = np.asarray(band.v, np.float64)
    sides, corners = faces_arrays(band.f)
    start = np.zeros(len(sides), np.int64)
    np.cumsum(sides[:-1].astype(np.int64), out=start[1:])
    first = corners[start].astype(np.int64)
    ranges = {}
    for lot, (a, b) in band.districts.items():
        inside = np.flatnonzero((first >= a) & (first < b))
        if len(inside) and not np.array_equal(inside, np.arange(inside[0], inside[-1] + 1)):
            raise ValueError("The polygons of a seam lot are not one range.")
        ranges[lot] = (int(inside[0]), int(inside[-1]) + 1) if len(inside) else (0, 0)
    write_data(pkg, "local", "Rim", "Rim", band, ranges, curved=False, far="Borg.Rim")
    pkg.family("rim", batches=1, vertices=len(v), polygons=len(band.f), ids=len(band.districts))
    pkg.ids["rim"] += band.districts


def instances(pkg):
    def mesh(points, faces, keys):
        b = architecture.Batch()
        b.mesh(points, faces, keys)
        return b
    made = [("Lift cage", mesh(*exchange.lift_cabin()), dict(objects={"Lift cage.0": "lift:0", "Lift cage.1": "lift:1"})),
            ("Traveller.transfer", mesh(*exchange.commuter(4)), dict(objects={"Visitor": "passenger:exchange"}))]
    made += [("Traveller.%d" % i, mesh(*exchange.commuter(i)), dict(objects={"Traveller.%d" % i: None}))
             for i in range(len(exchange.QUEUE))]
    made += [("Boarding", boarding(), dict(objects={"Boarding": None}))]
    made += [("Door.%d" % i, shutter(), dict(objects={"Shutter.%d" % i: None})) for i in (-1, 1)]
    made += [(f"{kind}.{level}", mesh(*vehicles.vehicle(kind, level)), dict(objects={}))
             for kind in ("car", "ground", "transit", "freight") for level in range(3)]
    for label, b, entry in made:
        write_data(pkg, "instance", label, label, b, {}, curved=False, entry=entry)
        family = "commuter" if label.startswith("Traveller.") and label != "Traveller.transfer" else \
            "vehicle" if label.split(".")[0] in ("car", "ground", "transit", "freight") else label.split(".")[0].lower()
        pkg.family("instance_" + family.replace(" ", "_"), batches=1, vertices=len(b.v), polygons=len(b.f))


def lights(pkg):
    out = {}
    runs = section.guides()
    keys = ["amber", "route"]
    centre = np.array([(*section.street_point(edge, across=offset), z) for edge, _, offset, z, *_ in runs], np.float64)
    world = curve(centre)
    direction = np.array([(1., 0.) if edge[0][1] == edge[1][1] else (0., 1.) for edge, *_ in runs], np.float32)
    ids = [f"run:{i},{j}:{u},{v}:{int(np.sign(offset))}" for ((i, j), (u, v)), _, offset, *_ in runs]
    if len(set(ids)) != len(ids):
        raise ValueError("Two lamp runs have one ID.")
    out["runs"] = pkg.w.bin("lights/runs.bin", [
        ("centre", centre, "survey m"), ("world", world, "m"), ("direction", direction, "survey unit vector"),
        ("size", np.array([(length, width) for _, _, _, _, length, width, _ in runs], np.float32), "m"),
        ("power", np.array([p for *_, p in runs], np.float32), "relative"),
        ("colour", np.array([LAMP[m] for _, m, *_ in runs], np.float32), "linear RGB"),
        ("material", np.array([keys.index(m) for _, m, *_ in runs], np.uint8), "index"),
        ("id_text", text(ids), "UTF-8")])
    out["runs"]["materials"] = keys
    points, devices = lighting.anchors()
    aim = np.array([d[0].vector for d in devices], np.float64)
    out["posts"] = pkg.w.bin("lights/posts.bin", [
        ("position", np.asarray(points, np.float64), "m"),
        ("direction", (aim / np.linalg.norm(aim, axis=1)[:, None]).astype(np.float32), "unit vector"),
        ("colour", np.array([d[1] for d in devices], np.float32), "linear RGB"),
        ("watts", np.array([d[2] for d in devices], np.float32), "W"),
        ("junction", np.array([d[3] for d in devices], np.int8), "node"),
        ("id_text", text([f"post:{n}" for n in range(len(devices))]), "UTF-8")])
    pkg.check("lighting.anchors: every lamp post aims -Z along aim - point with up Y", all(
        d[0].axis == "-Z" and d[0].up == "Y" for d in devices), len(devices))
    collection = Collection()
    lighting.install(collection)
    fixtures, seen = [moon()], {"Borg.Moonlight"}
    for obj in collection.linked:
        name = obj.name
        n = 0
        while name in seen:
            n += 1
            name = f"{obj.name}.{n:03d}"
        seen.add(name)
        lamp = obj.data
        row = dict(id=name, type=lamp.type, colour=list(lamp.color), watts=lamp.energy, reach=lamp.cutoff_distance,
                   shadow=lamp.use_shadow)
        for attr in ("shape", "size", "size_y", "spot_size", "spot_blend", "shadow_soft_size"):
            if hasattr(lamp, attr):
                row[attr] = getattr(lamp, attr)
        if "junction" in obj:
            row["junction"] = list(obj["junction"])
        if obj.location is not None and isinstance(obj.rotation_quaternion, Track):
            row["position"] = list(obj.location)
            vector = np.array(obj.rotation_quaternion.vector)
            row["direction"] = (vector / np.linalg.norm(vector)).tolist()
            row["placed"] = "fixed"
        else:
            row["position"] = row["direction"] = None
            row["placed"] = "runtime"
        fixtures.append(row)
    out["fixtures"] = pkg.w.json("lights/fixtures.json", fixtures)
    out["sockets"] = dict(SOCKET_LIGHT, colours=dict(PEARL=lighting.PEARL, ICE=lighting.ICE, SODIUM=lighting.SODIUM),
                          source="lighting.py:154-156")
    pkg.family("lights", runs=len(runs), posts=len(devices), fixtures=len(fixtures),
               runtime_fixtures=sum(f["placed"] == "runtime" for f in fixtures))
    readout_fixtures(pkg, fixtures)
    return out, points, devices


def readout_fixtures(pkg, fixtures):
    if not READOUT.exists():
        return
    lights_ = {v["object"]: v for v in json.loads(READOUT.read_text())["lights"]}
    mine = {f["id"]: f for f in fixtures}
    both = sorted(set(lights_) & set(mine))
    placed = [k for k in both if mine[k]["placed"] == "fixed" and mine[k]["position"] is not None]
    far = max((float(np.abs(np.subtract(lights_[k]["location"], mine[k]["position"])).max()) for k in placed), default=0.)
    same_type = all(lights_[k]["type"] == mine[k]["type"] for k in both)
    same_colour = all(np.allclose(lights_[k]["color"], mine[k]["colour"], atol=1e-5) for k in placed)
    pkg.check("fixtures: same names and types as the lights of scene-readout; fixed ones: colour, and position "
              "within 1 mm",
              set(lights_) == set(mine) and same_type and same_colour and far < 1e-3, len(fixtures),
              note=f"{len(lights_)} readout lights, {len(mine)} package fixtures, {len(both)} in both, "
                   f"largest position difference {far:.2e} m")


class FarObject:
    """Stands in for a Blender mesh object for beacons.collect, from package arrays."""
    def __init__(self, item):
        self.name, self.type = item["name"], "MESH"
        self.data = self
        self.materials = [Named("Borg." + k) for k in item["keys"]]
        self.polygons = self
        self.item = item

    def __len__(self):
        return len(self.item["index"])

    def foreach_get(self, attr, out):
        source = {"material_index": self.item["index"], "center": self.item["centre"], "area": self.item["area"],
                  "normal": self.item["normal"]}[attr]
        out[...] = np.asarray(source).reshape(out.shape)


def far_lights(pkg, items, raw, points, devices, limit=.018):
    """beacons.py:51-102 and build.py:236-242, over package batches instead of scene objects."""
    original = raw
    width = 2048
    grid = np.zeros((width // 2, width, 3), np.float32)
    bounce = irradiance.sources()
    for item in items:
        name = item["name"]
        if not name.startswith("Borg."):
            continue
        if name.startswith(("Borg.Local.", "Borg.Traveller.", "Borg.Craft.", "Borg.Lift cage", "Borg.Shutter.",
                            "Borg.Visitor", "Borg.Boarding", "Borg.car.", "Borg.transit.", "Borg.ground.",
                            "Borg.freight.", "Borg.swarm", "Borg.spark", "Borg.cyan")):
            continue
        if not len(item["index"]):
            continue
        lookup = np.zeros((len(item["keys"]), 4), np.float32)
        for i, key in enumerate(item["keys"]):
            if key in LAMP:
                hue = np.array(LAMP[key])
                lookup[i, :3] = hue / max(hue.max(), 1.e-5)
            elif key in ("tower", "industrial", "mass"):
                lookup[i, 3] = {"tower": .60, "industrial": .24, "mass": .41}[key]
        if not lookup.any():
            continue
        ids = item["index"].astype(np.int32)
        selected = (lookup.max(axis=1)[ids] > 0)
        if name.startswith("Borg.Midrise."):
            selected &= np.arange(len(ids)) % 5 == 4
        centre, area = item["centre"], item["area"]
        energy = lookup[ids[selected]]
        scale = np.where(energy[:, 3] > 0, 137., 8.)
        gain = np.minimum(1.14, area[selected] / scale ** 2)
        if not name.startswith(("Borg.Midrise.", "Borg.Upper.", "Borg.Motorway.", "Borg.Globe.", "Borg.Terraces.",
                                "Borg.Landings.", "Borg.Rim")):
            irradiance.emit(bounce, centre[selected], item["normal"][selected], energy, area[selected])
        beacons._splat(grid, centre[selected], energy * gain[:, None])
    h, w = grid.shape[:2]
    if raw.shape[1] < w:
        raw = raw.repeat(w // raw.shape[1], 0).repeat(w // raw.shape[1], 1)
    sample = raw.reshape(h, raw.shape[0] // h, w, raw.shape[1] // w, 4).mean((1, 3))
    supply = sample[..., 0] + sample[..., 1]
    trunk = beacons.blur(supply, 2)
    hubs = beacons.blur(supply, 4)
    peak = grid.max(2)
    light = np.minimum(1., grid / (peak[..., None] + .055))
    exposure = .015 + .38 * np.clip(hubs * 1.6, 0, 1) + .50 * np.clip(trunk * 1.7, 0, 1)
    exposure += .114 * np.sqrt(np.minimum(1., supply))
    scatter = beacons.blur(peak, 3)
    light *= np.clip(1.28 / (.72 + scatter[..., None]), .26, 1.25)
    lit = np.minimum(1., light * exposure[..., None])
    orbital = np.ones((*grid.shape[:2], 4), np.float32)
    orbital[:, :, :3] = beacons.expose(lit, limit) if limit is not None else lit
    watts = np.array([np.array(rgb) * energy for _, rgb, energy, _ in devices])
    check_grid = bounce.copy()
    solved = irradiance.solve(bounce, points, watts)
    # The copy check: beacons.collect itself, on the same objects in the same order.
    scene = types.SimpleNamespace(objects=[FarObject(item) for item in items])
    reference_bounce = irradiance.sources()
    reference = beacons.collect(scene, LAMP, width, original, bounce=reference_bounce)
    pkg.check("far lights: plain loop equals beacons.collect on the same batches (orbital image and bounce sources)",
              np.array_equal(reference, orbital) and np.array_equal(reference_bounce, check_grid), len(items))
    return orbital, solved


def footprints(orbital):
    """Sum of the orbital image over the pixels nearest to a cell of each planet batch window."""
    h, w = orbital.shape[:2]
    lat = ((np.arange(h) + .5) / h - .5) * np.pi
    lon = ((np.arange(w) + .5) / w - .5) * 2 * np.pi
    c = np.cos(lat[:, None])
    directions = np.stack((c * np.sin(lon), np.broadcast_to(np.sin(lat[:, None]), (h, w)), c * np.cos(lon)), -1)
    cells = nearest_cells(directions.reshape(-1, 3))
    return cells.reshape(h, w, 3)


_CELLS = None


def cell_directions():
    global _CELLS
    if _CELLS is None:
        centres = []
        for face in range(len(globe.FACES)):
            grid = globe._face_corners(face)
            centre = (grid[:-1, :-1] + grid[:-1, 1:] + grid[1:, 1:] + grid[1:, :-1]) * .25   # [j, i]
            centres.append(globe._unit(centre))
        _CELLS = np.stack(centres)   # face, j, i, 3
    return _CELLS


def nearest_cells(directions, chunk=8192):
    """(face, i, j) of the cell whose centre direction is nearest to each direction."""
    cells = cell_directions()
    patch = cells.reshape(6, 10, 10, 10, 10, 3).transpose(0, 1, 3, 2, 4, 5)   # face, pj, pi, j, i
    patch_dir = globe._unit(patch.mean((3, 4))).reshape(-1, 3)
    members = patch.reshape(600, 100, 3)
    result = np.empty((len(directions), 3), np.int16)
    for s in range(0, len(directions), chunk):
        d = directions[s:s + chunk]
        top = np.sort(np.argpartition(-(d @ patch_dir.T), 4, axis=1)[:, :4], axis=1)
        dots = np.einsum("nkcx,nx->nkc", members[top], d).reshape(len(d), -1)
        best = np.argmax(dots, axis=1)
        p = top[np.arange(len(d)), best // 100]
        local = best % 100
        face, pj, pi = p // 100, (p // 10) % 10, p % 10
        result[s:s + chunk] = np.column_stack((face, pi * 10 + local % 10, pj * 10 + local // 10))
    return result


def emission_file(pkg, orbital):
    rows = pkg.emission
    levels = ["fine", "coarse", "planet"]
    keys = list(EMITTERS)
    centre = np.array([r[3] for r in rows], np.float64)
    cells = nearest_cells(globe._unit(centre - CENTRE)).astype(np.int16)
    cell_key = cells[:, 0].astype(np.int64) * 10000 + cells[:, 1] * 100 + cells[:, 2]
    unique, inverse = np.unique(cell_key, return_inverse=True)
    level = np.array([levels.index(r[0]) for r in rows], np.uint8)
    area = np.array([r[4] for r in rows], np.float64)
    flux = np.array([r[5] for r in rows], np.float64)
    cell_area = np.zeros((len(unique), 3))
    cell_flux = np.zeros((len(unique), 3, 3))
    np.add.at(cell_area, (inverse, level), area)
    np.add.at(cell_flux, (inverse, level), flux)
    cell_xyz = np.column_stack((unique // 10000, (unique // 100) % 100, unique % 100)).astype(np.int16)
    pixel_cells = footprints(orbital)
    windows = np.array([pkg.batches[k]["address"] for k in pkg.planet_keys], np.int64)
    flat_cells = pixel_cells.reshape(-1, 3).astype(np.int64)
    rgb = orbital[:, :, :3].reshape(-1, 3).astype(np.float64)
    sums = np.zeros((len(windows), 3))
    count = np.zeros(len(windows), np.uint32)
    for n, (face, i0, j0, i1, j1) in enumerate(windows):
        inside = (flat_cells[:, 0] == face) & (flat_cells[:, 1] >= i0) & (flat_cells[:, 1] < i1) & \
                 (flat_cells[:, 2] >= j0) & (flat_cells[:, 2] < j1)
        sums[n] = rgb[inside].sum(0)
        count[n] = inside.sum()
    entry = pkg.w.bin("lights/emission.bin", [
        ("row_level", level, "index into levels"), ("row_key", np.array([keys.index(r[2]) for r in rows], np.uint8), "index"),
        ("row_centre", centre, "m"), ("row_area", area, "m2"), ("row_flux", flux, "m2 x radiance"),
        ("row_cell", cells, "face, i, j"), ("id_text", text([r[1] for r in rows]), "UTF-8"),
        ("cell", cell_xyz, "face, i, j"), ("cell_area", cell_area, "m2 for each level"),
        ("cell_flux", cell_flux, "m2 x radiance for each level and channel"),
        ("footprint_sum", sums, "sum of orbital RGB"), ("footprint_pixels", count, "pixels")])
    entry.update(levels=levels, keys=keys, footprint_batches=pkg.planet_keys,
                 radiance={k: list(LAMP[k]) if k in LAMP else [WINDOW_WEIGHT[k]] * 3 for k in keys})
    pkg.family("emission", rows=len(rows), cells=len(unique))
    pkg.extra["emission_rows"] = {name: int((level == levels.index(name)).sum()) for name in levels}
    return entry


def section_file(pkg):
    cells = section.sections()
    unique = list(dict.fromkeys(v for cell in cells.values() for v in cell))
    index = {v: n for n, v in enumerate(unique)}
    value = dict(volumes=dict(id=[v.id for v in unique],
                              box=[[v.x, v.y, v.bottom, v.width, v.depth, v.top] for v in unique]),
                 cells=[[list(k), [index[v] for v in cell]] for k, cell in cells.items()],
                 columns=["x", "y", "bottom", "width", "depth", "top"], unit="survey m", made_by="section.sections()")
    pkg.family("section", cells=len(cells), volumes=len(unique), distinct_ids=len({v.id for v in unique}))
    return pkg.w.json("section.json", value)


def controls_file(pkg):
    rows = json.loads((ROOT / "osc/contract.json").read_text())["controls"]
    borg = [r for r in rows if "borg" in (r.get("blender") or {}).get("scenes", [])]
    pkg.family("controls", rows=len(borg))
    return pkg.w.json("controls.json", dict(rows=borg, source="osc/contract.json", select="runtime.py:30-32"))


SCALES = [
    # name, value, unit, map, keys, line of materials.py
    ("window sheet", list(surface.WINDOW_SIZE), "m per sheet (x, y)", "windows", "tower, industrial", "566; surface.py:27"),
    ("room", [s / 64 for s in surface.WINDOW_SIZE[:2]], "m per room (x, y)", "rooms", "tower, industrial", "264, 271-272"),
    ("finish tile, road", 6.7, "m", "paving", "street, pavement, express", "311"),
    ("finish tile, plates", 4.8, "m", "plates", "deck, panel, industrial, roof, tower", "311"),
    ("finish tile, other", 2.4, "m", "alloy", "other shell keys", "311"),
    ("stain noise, road", [1 / .019, 1 / .011], "m (u, v)", "cloud", "street, pavement, express", "314"),
    ("stain noise, other", [1 / .051, 1 / .024], "m (u, v)", "cloud", "other shell keys", "314"),
    ("street block", 120, "m (PINGPONG)", None, "street", "321, 360"),
    ("street ruts", [6.47, 9.53], "m from the block edge", None, "street", "325"),
    ("street kerb pool", 27.3, "m from the block edge", None, "street", "326"),
    ("street joint", 4.93, "m (PINGPONG)", None, "street", "361"),
    ("relief bump distance", {"road": .068, "plates": .024, "glass": .00053, "other": .0038}, "m", None, "shell keys", "350"),
    ("service panel bump distance", .063, "m", None, "deck, roof, panel", "357"),
    ("service panels", 192, "m per tile", "service", "deck, roof, panel", "354"),
    ("rain water", {"road and plates": 1 / .31, "other": 1 / 1.81}, "m per tile", "water", "shell keys", "371"),
    ("facade bump distance", .218, "m", None, "tower, industrial", "386"),
    ("rain film bump distance", {"road and plates": .0039, "other": .0017}, "m", None, "shell keys", "388"),
    ("lens bump distance", {"headlamp, tail, service": .012, "other": .032}, "m", "lens", "lamp keys", "294"),
    ("ground service", 192, "m per box tile", "service", "planet, street", "429"),
    ("ground plates", 4.8, "m per box tile", "plates", "planet, street", "430"),
    ("ground noise", 65, "m per box tile", "cloud", "planet, street", "431"),
    ("ground bump distances", [.45, .024], "m", None, "planet, street", "435-436"),
    ("mass windows", 204, "m per box tile", "windows", "mass", "480"),
    ("mass service", 277, "m per box tile", "service", "mass", "481"),
    ("limb cloud", 26120, "m per box tile", "cloud", "limb", "529"),
    ("guide map", 4096, "m across the map", "guide", "street", "593"),
    ("guide footprint", 48, "m", "guide", "street", "598"),
    ("street fixtures", 17, "m period", None, "street", "601"),
    ("street dust", 1 / .017, "m per tile", "cloud", "street", "603"),
    ("ground blend", [1590, 390], "m start, m width", None, "street", "617"),
    ("survey chart", 6800, "m across the map at the surface", "survey", "lamp and shell keys", "175; 48"),
    ("bounce cell", irradiance.PITCH, "m", "bounce", "deck, express, tower, industrial, hull, panel, roof, street, "
     "pavement, iron", "193-198; irradiance.py:8"),
    ("glass noise", [1 / .009, 1 / .012, 1 / .024], "m (x, y, z)", "cloud", "cyan, service, magenta, blue, route", "584"),
]


def materials_file(pkg, map_entries):
    shell = {k: dict(albedo=list(v[0]), metallic=v[1], roughness=v[2]) for k, v in SHELL.items()}
    lamp = {k: list(v) for k, v in LAMP.items()}
    scales = [dict(name=n, value=v, unit=u, map=m, keys=k, line=f"materials.py:{l}" if not l[0].isalpha() else l)
              for n, v, u, m, k, l in SCALES]
    pkg.family("materials", shell=len(shell), lamp=len(lamp), maps=len(map_entries), scales=len(scales))
    return pkg.w.json("materials.json", dict(shell=shell, lamp=lamp, scales=scales, maps=sorted(map_entries),
                                             shell_source="surface.py:5-24", lamp_source="materials.py:13-17"))


def bodies():
    return {"Limb": dict(radius=RADIUS + 4820, resolution=384, material="limb", centre=[0., 0., -RADIUS],
                         source="build.py:223"),
            "Relay": dict(radius=5870, resolution=180, material="relay", orbit=[56300, 12345, 29400], rate=.00041,
                          spin="t * rate * 4", axis=list(AXIS), source="build.py:224, runtime.py:172-175"),
            "Ember": dict(radius=2790, resolution=128, material="ember", orbit=[-41000, -6380, 31500], rate=-.00066,
                          spin="t * rate * 4", axis=list(AXIS), source="build.py:225, runtime.py:172-175")}


def sources():
    names = sorted(p.name for p in SCENE.glob("*.py"))
    files = {n: hashlib.sha256((SCENE / n).read_bytes()).hexdigest() for n in names}
    files["osc/contract.json"] = hashlib.sha256((ROOT / "osc/contract.json").read_bytes()).hexdigest()
    return dict(files=files, digest=hashlib.sha256("".join(files[k] for k in sorted(files)).encode()).hexdigest())


def folder_sizes(out):
    sizes = defaultdict(int)
    for path in out.rglob("*"):
        if path.is_file():
            top = path.relative_to(out).parts[0]
            sizes[top if path.parent != out else path.name] += path.stat().st_size
    return dict(sorted(sizes.items()), total=sum(sizes.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=ITEM / "artifacts/package")
    parser.add_argument("--label", default=datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%SZ"))
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    started = time.perf_counter()
    pkg = Package(out)

    def step(name, function, *a):
        t = time.perf_counter()
        result = function(*a)
        print(f"{time.perf_counter() - t:8.1f}s {name}", flush=True)
        return result

    raw = step("network", neighbourhood.network, WIDTH)
    map_entries = step("maps", maps, pkg, raw)
    step("ground", ground, pkg)
    step("rim", rim, pkg)
    step("planet", planet, pkg, raw)
    step("patches", patches, pkg, raw)
    brace = step("static", static, pkg)
    step("instances", instances, pkg)
    light_entries, points, devices = step("lights", lights, pkg)
    # beacons.collect reads the objects of the Blender scene in collection order: Planet, then City, then Stations.
    planet_items = [i for i in pkg.far_items if not i["batch"].startswith("local/") or i["name"] == "Borg.Rim"]
    city = [i for i in pkg.far_items if i["batch"].startswith("local/District.")]
    stations = [i for i in pkg.far_items if i["batch"].startswith("local/") and not i["batch"].startswith("local/District.")
                and i["name"] != "Borg.Rim"]
    order = [i for i in planet_items if i["name"] == "Borg.Night"] + [i for i in planet_items if i["name"] == "Borg.Rim"] + \
            [i for i in planet_items if i["batch"].startswith("planet/")] + \
            [i for i in planet_items if i["batch"].startswith("coarse/")] + city + stations
    orbital, bounce = step("far lights", far_lights, pkg, order, raw, points, devices)
    far = dict(orbital=pkg.w.bin("far/orbital.bin", [("pixels", orbital, "linear, Non-Color")]),
               bounce=pkg.w.bin("far/bounce.bin", [("pixels", bounce, "linear, Non-Color")]))
    far["orbital"].update(blender_image="Borg.Beacons", blender_bits=8, made_by="beacons.collect rule over the package")
    far["bounce"].update(blender_image="Borg.Bounce", blender_bits=8, made_by="irradiance.solve")
    light_entries["emission"] = step("emission", emission_file, pkg, orbital)
    del pkg.far_items
    pkg.check("neighbourhood.fill: materials, Metres, Lens and sockets equal the plain form", pkg.fill[0] == pkg.fill[1],
              pkg.fill[0])
    manifest = dict(
        format="synth-borg-city/1", seed=WORLD, atlas_width=WIDTH, sources=sources(),
        frames=dict(world=dict(unit="m", up="z at the Exchange", planet_centre=CENTRE.tolist(), radius=RADIUS),
                    survey=dict(unit="m", curve=["layout.py:24-30", "build.py:27-33"]),
                    object=dict(unit="m")),
        faces=[label for label, *_ in globe.FACES], cells=globe.CELLS, patches=pkg.patch_list,
        levels=dict(pkg.levels), batches=pkg.batches, lights=light_entries, far=far, maps=map_entries,
        materials=materials_file(pkg, map_entries), section=section_file(pkg), controls=controls_file(pkg),
        bodies=bodies(), events=None, traffic=None, catalog=None,
        report=dict(families={k: dict(v) for k, v in pkg.report.items()},
                    ids_digest={k: ids_digest(v) for k, v in sorted(pkg.ids.items())},
                    ids_distinct={k: len(set(v)) for k, v in sorted(pkg.ids.items())}, **pkg.extra,
                    brace={k: v for k, v in brace.items() if k != "failed"},
                    winding={k: dict(v) for k, v in pkg.winding.items()}))
    pkg.w.json("manifest.json", manifest)
    sizes = folder_sizes(out)
    traces = ITEM / "traces"
    traces.mkdir(parents=True, exist_ok=True)
    summary = dict(label=args.label, out=str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
                   seconds=round(time.perf_counter() - started, 1), checks_failed=sum(not c["equal"] for c in pkg.checks),
                   checks=len(pkg.checks), files=len(pkg.w.files), sizes=sizes,
                   files_digest=hashlib.sha256("".join(f"{k}\0{v['sha256']}\n" for k, v in sorted(pkg.w.files.items()))
                                               .encode()).hexdigest(), sources_digest=manifest["sources"]["digest"])
    (traces / f"{args.label}-checks.json").write_text(json.dumps(pkg.checks, indent=1))
    (traces / f"{args.label}-files.json").write_text(json.dumps(pkg.w.files, indent=1, sort_keys=True))
    (traces / f"{args.label}-summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    return 1 if summary["checks_failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
