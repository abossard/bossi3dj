"""Compare the city package with the Blender scene that scene-readout built, with no Blender.

    .venv/bin/python three/scenes/synth_borg/tools/city_package_compare.py [--package DIR] [--label NAME]

Reads scene-readout/artifacts/run-1/synth_borg.blend (zstd) as data:
1. The packed images Borg.Beacons and Borg.Bounce (PNG). The extraction is right when the decoded pixels
   give the pixel hash of scene-readout/artifacts/run-1/readout.json. The command prints how many 8-bit
   pixels of far/orbital.bin and far/bounce.bin differ from them, and by how much.
2. For each package batch that has a mesh in the file: vertex, face and corner counts against readout.json;
   edge count; the attributes sharp_face and sharp_edge against the shading rule of the package
   (PACKAGE.md section 5). The verdict (exit code) covers the counts and the flat faces. The sharp edges are
   reported as numbers: Blender decides an edge at the angle limit with float32 arithmetic, which the package
   does not copy (tools/city_package_sharp_precision.py measures that sensitivity).
Writes project/city-package/traces/<label>-blend.json.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
ITEM = ROOT / "three/scenes/synth_borg/project/city-package"
BUILT = ROOT / "three/scenes/synth_borg/project/scene-readout/artifacts/run-1"


def blocks(data):
    """Blocks of a .blend with the 32-byte block header (BLENDER17-01): code, start, length."""
    if not data.startswith(b"BLENDER17-01"):
        raise ValueError("Not a .blend file of the large header format.")
    pos, out = 17, []
    while True:
        code = data[pos:pos + 4]
        length, = struct.unpack("<q", data[pos + 16:pos + 24])
        out.append((code, pos + 32, length))
        if code == b"ENDB":
            return out
        pos += 32 + length


def ids(data, table):
    """Index of each ID block by its name (code + name), and the block index of the next ID."""
    starts = [i for i, (code, _, _) in enumerate(table) if code[2:] == b"\0\0" and code[:2].isupper()]
    found = {}
    for n, i in enumerate(starts):
        code, start, length = table[i]
        name = re.match(rb"[A-Z]{2}[^\0]*", data[start:start + 300][data[start:start + 300].find(code[:2]):])
        if name:
            found.setdefault(name.group().decode(), (i, starts[n + 1] if n + 1 < len(starts) else len(table)))
    return found


def png(data, table, index, name):
    first, last = index["IM" + name]
    for code, start, length in table[first + 1:last]:
        if data[start:start + 8] == b"\x89PNG\r\n\x1a\n":
            return np.asarray(Image.open(io.BytesIO(data[start:start + length])))[::-1]
    raise ValueError(f"No packed PNG for {name}")


def attributes(data, table, first, last):
    """Mesh attributes: name -> (bytes, 'array' or 'single'). A name block is followed by its data block and
    by the storage struct: 32 bytes for an array, 16 bytes for a single value."""
    found = {}
    run = table[first + 1:last]
    for k in range(len(run) - 2):
        _, start, length = run[k]
        raw = data[start:start + length]
        if not (2 <= length <= 64 and raw.endswith(b"\0") and re.fullmatch(rb"[A-Za-z_.][A-Za-z0-9_. ]*\0", raw)):
            continue
        _, s2, l2 = run[k + 1]
        _, _, l3 = run[k + 2]
        if l3 in (16, 32):
            found[raw[:-1].decode()] = (data[s2:s2 + l2], "array" if l3 == 32 else "single")
    return found


def far(data, table, index, package, manifest, readout):
    result = {}
    for key, image in (("orbital", "Borg.Beacons"), ("bounce", "Borg.Bounce")):
        built = png(data, table, index, image).astype(np.int16)
        extracted = hashlib.sha256((built.astype(np.float32) * np.float32(1 / 255)).tobytes()).hexdigest()
        entry = manifest["far"][key]
        array = entry["arrays"][0]
        values = np.frombuffer((package / entry["file"]).read_bytes(), np.float32, offset=array["offset"],
                               count=int(np.prod(array["shape"]))).reshape(array["shape"])
        byte = np.where(values <= 0, 0, np.where(values > np.float32(1 - .5 / 255), 255,
                                                 (np.float32(255) * values + np.float32(.5)).astype(np.int64)))
        diff = np.abs(byte.astype(np.int16) - built)[..., :3].max(2)
        result[key] = dict(image=image, shape=list(built.shape),
                           extraction_equals_readout_hash=extracted == readout["images"][image]["pixels_sha256"],
                           pixels=int(diff.size), pixels_different=int((diff > 0).sum()), largest_step=int(diff.max()),
                           histogram=np.bincount(diff.ravel()).tolist(),
                           package_sum_rgb=byte[..., :3].sum((0, 1)).tolist(), blender_sum_rgb=built[..., :3].sum((0, 1)).tolist())
    return result


def meshes(data, table, index, manifest, readout):
    rows, problems = [], []
    for key, entry in manifest["batches"].items():
        level, label = key.split("/", 1)
        name = "Borg." + label
        if "ME" + name not in index:
            continue
        attrs = attributes(data, table, *index["ME" + name])
        counts = readout["meshes"].get(name)
        edges = len(attrs[".edge_verts"][0]) // 8
        face, kind = attrs.get("sharp_face", (None, None))
        faces = counts["faces"]
        flat = None if face is None else (int(np.frombuffer(face, np.uint8).astype(bool).sum()) if kind == "array"
                                          else faces * bool(face[0]))
        sharp, kind = attrs.get("sharp_edge", (None, None))
        sharp_edges = 0 if sharp is None else (int(np.frombuffer(sharp, np.uint8).astype(bool).sum()) if kind == "array"
                                               else edges * bool(sharp[0]))
        c, w = entry["counts"], entry["winding"]
        row = dict(batch=key, mesh=name, shading=entry["shading"],
                   blender=dict(vertices=counts["vertices"], faces=faces, corners=counts["loops"], edges=edges,
                                flat_faces=flat, sharp_edges=sharp_edges),
                   package=dict(vertices=c["vertices"], faces=c["polygons"], corners=c["corners"], edges=w["edges"],
                                flat_faces=faces if entry["shading"] == "flat" else 0,
                                sharp_edges=w.get("sharp_by_angle", 0)))
        b, p = row["blender"], row["package"]
        p["near_angle"] = w.get("near_angle", 0)
        row["equal"] = all(b[k] == p[k] for k in ("vertices", "faces", "corners", "edges")) and \
            (b["flat_faces"] or 0) == p["flat_faces"]
        row["sharp_edges_equal"] = b["sharp_edges"] == p["sharp_edges"]
        if not row["equal"]:
            problems.append(key)
        rows.append(row)
    return rows, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--package", type=Path, default=ITEM / "artifacts/package")
    parser.add_argument("--label", default="compare")
    args = parser.parse_args()
    data = subprocess.run(["zstd", "-dc", str(BUILT / "synth_borg.blend")], check=True, capture_output=True).stdout
    table = blocks(data)
    index = ids(data, table)
    readout = json.loads((BUILT / "readout.json").read_text())
    manifest = json.loads((args.package / "manifest.json").read_text())
    rows, problems = meshes(data, table, index, manifest, readout)
    by_shading = {}
    for r in rows:
        s = by_shading.setdefault(r["shading"], dict(meshes=0, equal=0, sharp_edges_equal=0, sharp_edges_blender=0,
                                                     sharp_edges_package=0, sharp_edges_different=0, near_angle=0))
        s["sharp_edges_equal"] += r["sharp_edges_equal"]
        s["sharp_edges_different"] += abs(r["blender"]["sharp_edges"] - r["package"]["sharp_edges"])
        s["near_angle"] += r["package"]["near_angle"]
        s["meshes"] += 1
        s["equal"] += r["equal"]
        s["sharp_edges_blender"] += r["blender"]["sharp_edges"]
        s["sharp_edges_package"] += r["package"]["sharp_edges"]
    result = dict(blend_sha256=hashlib.sha256((BUILT / "synth_borg.blend").read_bytes()).hexdigest(),
                  far=far(data, table, index, args.package, manifest, readout),
                  meshes=dict(compared=len(rows), equal=len(rows) - len(problems), different=problems,
                              by_shading=by_shading),
                  rows=rows)
    out = ITEM / "traces" / f"{args.label}-blend.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k != "rows"} | {"far": {k: {x: y for x, y in v.items()
                                                                                       if x != "histogram"}
                                                                                   for k, v in result["far"].items()}},
                     indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
