"""Render the Edition V registered material with its actual source and partner images.

    .venv/bin/python tools/orchard_archive_material_review.py --accelerated --out /tmp/orchard-archive-materials

Each 480 px strip uses one fixed exposure, camera and musical clock. Archived
generators are recompiled from their credited source ports. Endpoint identity is
checked against the actual bytes rendered by the two native GLSL generators.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "magic"))
from orchard_lens import compile_lens
from orchard_art_review import OffscreenRenderer, controls

FOUR = ROOT / "magic/showcase/edition4"
FIVE = ROOT / "magic/showcase/edition5"
MIXER = FIVE / "shaders/ArchiveMaterial.fs"
SIZE = (480, 270)
ROUTES = ("CloudCity", "PaperComet", "IonChoir", "SolarSail", "MyceliumRelay", "RingShepherd")
LEVELS = (0, .50, .80, 1)
MATERIAL_PINS = ("motionClock", "opposite", "shape", "structure", "bass", "kick", "snare", "width")
BIAS = {"CloudCity": -.55, "IonChoir": .60}


def write_fixture(directory, left, right):
    """Bind the real image inputs as immutable samplers in the native test framebuffer."""
    header, body = MIXER.read_text().split("*/", 1)
    meta = json.loads(header[2:])
    meta["INPUTS"] = [item for item in meta["INPUTS"] if item["TYPE"] != "image"]
    imports = {key: {"PATH": str((MIXER.parent / spec["PATH"]).resolve())}
               for key, spec in meta.get("IMPORTED", {}).items()}
    for key, pixels in (("sceneImage", left), ("archiveImage", right)):
        name = key + ".png"
        Image.fromarray(pixels).save(directory / name)
        imports[key] = {"PATH": name}
    meta["IMPORTED"] = imports
    fixture = directory / "ArchiveMaterialFixture.fs"
    fixture.write_text("/*" + json.dumps(meta) + "*/" + body)
    return fixture


def study(gpu, stem, work, shot, lens, levels):
    source = FOUR / "shaders" / (stem + ".fs")
    edition_source = FIVE / "shaders" / (stem + ".fs")
    if edition_source.exists():
        source = edition_source
    partner = FIVE / "archive" / (stem + "Archive.fs")
    if not partner.exists():
        partner = FOUR / "archive" / (stem + "Archive.fs")
    frames = []
    for file in (source, partner):
        compiled = compile_lens(file, work / "compiled")
        frames.append(gpu.render(compiled, [{**shot, **lens}], size=SIZE)[0])
    fixture = write_fixture(work, *frames)
    state = {key: shot[key] for key in MATERIAL_PINS}
    state.update(lens, routeMaterial=ROUTES.index(stem) + 1, archiveBias=BIAS.get(stem, 0))
    values = (*levels, .98, .99, .999)
    output = gpu.render(fixture, [dict(state, archiveMix=level) for level in values], size=SIZE)
    if not np.array_equal(frames[0], output[0]) or not np.array_equal(frames[1], output[levels.index(1)]):
        raise RuntimeError(f"{stem}: endpoints differ from the input frame")
    end = frames[1].astype(float)
    errors = [round(float(np.abs(output[i].astype(float) - end).mean()), 4) for i in (levels.index(.8), len(levels), len(levels) + 1, len(levels) + 2)]
    if errors[-1] > .6:
        raise RuntimeError(f"{stem}: near-end discontinuity {errors[-1]} levels")
    stats = {"endpoints_byte_identical": True, "distance_to_archive_80_98_99_999": errors,
             "midpoint_difference_from_original": round(float(np.abs(output[1].astype(float) - frames[0]).mean()), 3)}
    stats["scene"] = str(source.relative_to(ROOT))
    stats["scene_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    stats["partner"] = str(partner.relative_to(ROOT))
    stats["partner_sha256"] = hashlib.sha256(partner.read_bytes()).hexdigest()
    stats["difference_between_levels"] = [
        round(float(np.abs(b.astype(float)-a).mean()), 3)
        for a, b in zip(output[:len(levels)-1], output[1:len(levels)])]
    return output[:len(levels)], stats


def compare_previous(directory, prior, stem, current, levels):
    """Match the new crop to the same four archived stills in an earlier study."""
    previous = json.loads((prior / "Archive materials.json").read_text())
    if stem not in previous["routes"]:
        raise ValueError(f"{stem} missing from {prior}")
    route = list(previous["routes"]).index(stem)
    old_levels = previous["archive_mix"]
    with Image.open(prior / f"Archive materials {route // 3 + 1}.jpg") as original:
        output = Image.new("RGB", (SIZE[0] * len(LEVELS), 588), "#171a1c")
        draw = ImageDraw.Draw(output)
        for col, value in enumerate(LEVELS):
            x0 = old_levels.index(value) * SIZE[0]
            y0 = (route % 3) * 294
            x = col * SIZE[0]
            old = original.crop((x0, y0, x0 + SIZE[0], y0 + SIZE[1]))
            output.paste(old, (x, 0))
            output.paste(Image.fromarray(current[levels.index(value)]), (x, 294))
            for row, label in enumerate(("Previous", "Revised")):
                draw.text((x + 8, row * 294 + 274), f"{stem}  {label}  {value:.0%}", fill="#f2f0ec")
        output.save(directory / (stem + " comparison.jpg"), quality=94)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--clock", type=float, default=7.6)
    parser.add_argument("--face", type=float, default=.73)
    parser.add_argument("--moved-camera", action="store_true", help="zoom out, pan and roll both native sources")
    parser.add_argument("--accelerated", action="store_true")
    parser.add_argument("--scene", choices=ROUTES, action="append")
    parser.add_argument("--handoff", action="store_true", help="also render archive levels 90% and 95%")
    parser.add_argument("--previous-study", type=Path, help="compare the same four held images from an earlier review folder")
    args = parser.parse_args()
    levels = (0, .50, .80, .90, .95, 1) if args.handoff else LEVELS
    if not 0 <= args.face <= 1:
        parser.error("--face must be between 0 and 1")
    args.out.mkdir(parents=True, exist_ok=True)
    lens = dict(zip(("lensZoom", "lensX", "lensY", "lensRoll"),
                    (.28, .57, .44, .535) if args.moved_camera else (.5,) * 4))
    shot = {**controls(args.clock, args.face), "structure": .57}
    if args.previous_study:
        baseline = json.loads((args.previous_study / "Archive materials.json").read_text())
        if baseline["camera"] != lens or baseline["controls"] != shot:
            parser.error("the previous study must have the same lens, clock, face and audio values")
    names = args.scene or ROUTES
    page = Image.new("RGB", (480 * len(levels), 294 * len(names)), "#171a1c")
    draw = ImageDraw.Draw(page)
    report = {"camera": lens, "controls": shot, "render_size": SIZE, "archive_mix": levels,
              "compositor_sha256": hashlib.sha256(MIXER.read_bytes()).hexdigest(), "routes": {}}
    with OffscreenRenderer(accelerated=args.accelerated) as gpu, tempfile.TemporaryDirectory() as folder:
        for row, name in enumerate(names):
            work = Path(folder) / name
            work.mkdir()
            images, report["routes"][name] = study(gpu, name, work, shot, lens, levels)
            if args.previous_study:
                compare_previous(args.out, args.previous_study, name, images, levels)
            for j, pixels in enumerate(images):
                page.paste(Image.fromarray(pixels), (480 * j, 294 * row))
                draw.text((480 * j + 8, 294 * row + 274), f"{name}    Archive {levels[j]:.0%}", fill="#f2f0ec")
            print(name, report["routes"][name], flush=True)
        report["renderer"] = gpu.renderer_name
    for start in range(0, len(names), 3):
        page.crop((0, 294 * start, page.width, 294 * min(start + 3, len(names)))).save(
            args.out / f"Archive materials {1 + start // 3}.jpg", quality=94)
    (args.out / "Archive materials.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
