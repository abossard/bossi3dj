"""Render Edition VII route and camera checks from the actual shipping ISFs."""
import argparse
import hashlib
from itertools import combinations
import json
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

from isf_studio import imported_images, source_metadata
from orchard_art_review import OffscreenRenderer, measure
from orchard_cinema_review import strict
from orchard_revision_review import sheet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "magic"))
import night_orchard as show
import orchard_retro as original
from orchard_lantern import EDITION, ROUTES, WORLD_INDEX, world_shader

WORLD = EDITION / "shaders" / "LanternWorldViews.fs"
MINIATURE = EDITION / "shaders" / "LanternMiniature.fs"
ORIGINAL = show.EDITION6 / "shaders" / "LanternRun.fs"
SIZE = (320, 180)
CAMERAS = ("Bird’s-eye", "Isometric", "Low perspective")
BASE = dict(motionClock=12.25, energy=.36, bass=.18, width=.54)
AUDIO = dict(bass=.88, kick=.9, snare=.76, hats=.78, energy=.9, width=.84)


def delta(a, b):
    return round(float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean()), 3)


def changed(a, b):
    return round(float((np.abs(a.astype(np.int16)-b).max(axis=2) > 12).mean()), 4)


def tile(frame):
    return np.asarray(Image.fromarray(frame).resize((480, 270), Image.Resampling.NEAREST))


def pairs(images, title, labels):
    return [(tile(frame), f"{title} / {label}") for frame, label in zip(images, labels, strict=True)]


def signature(gpu, title):
    path, vignette = ROUTES[title]
    base = dict(BASE, vignette=vignette)
    states = [base, dict(base, opposite=1), dict(base, cameraZoom=.05),
              dict(base, motionClock=base["motionClock"]+1.1), dict(base, **AUDIO),
              base]
    cue = dict(base, burst=1., fracture=.91)
    if path.stem in ("LanternPassage", "LanternQuarry"):
        cue["shotClock"] = base["motionClock"]
    states.extend(dict(cue, fireAge=age) for age in (.08,.24,.51,.73,1.11))
    frames = gpu.render(path, states, size=SIZE)
    large = gpu.render(path, [base], size=(640, 360))[0]
    still, opposite, wide, moved, audio, held, *fire = frames
    evidence = dict(
        **measure(still), opposite=delta(still, opposite), zoom=delta(still, wide),
        travel=delta(still, moved), audio=delta(still, audio),
        burst_share=max(changed(still, frame) for frame in fire),
        exact_hold=bool(np.array_equal(still, held)),
        exact_grid=bool(np.array_equal(large, still.repeat(2, axis=0).repeat(2, axis=1))),
    )
    checks = dict(
        contrast=evidence["p95_minus_p05"]>20 and evidence["lit_share"]>.12,
        opposite=evidence["opposite"]>3,
        wide=evidence["zoom"]>2,
        moving=evidence["travel"]>.5,
        audio=evidence["audio"]>.10,
        localized_burst=0<evidence["burst_share"]<.62,
        stable=evidence["exact_hold"] and evidence["exact_grid"],
    )
    return {"checks": checks, "measures": evidence}, still


def cameras(gpu, title, world, selected=False):
    base = dict(BASE)
    views = [dict(base, projection=x) for x in (1,2,3)]
    shot = dict(views[1], fireAge=.24, burst=1, fracture=.9)
    hit = dict(shot, fireAge=.72)
    fall = dict(shot, fireAge=1.28)
    wide = dict(views[1], cameraZoom=.05)
    tele = dict(views[1], cameraZoom=.95)
    states = [*views, shot, hit, fall, wide, tele, views[1],
              dict(views[1], motionClock=base["motionClock"]+1.1), dict(views[1], **AUDIO)]
    frames = gpu.render(world, states, size=SIZE)
    bird, iso, low, shot_image, burst, debris, far, near, held, moved, audio = frames
    shot_age = shot["fireAge"]
    # Foreground architecture can hide the projectile in a single still.
    # Check the same camera along the arc before testing contact and debris.
    if delta(iso, shot_image) <= .002:
        flight_ages = (.07, .15, .34, .45, .51)
        flight = gpu.render(world, [dict(shot, fireAge=age) for age in flight_ages], size=SIZE)
        best = max(range(len(flight)), key=lambda index: delta(iso,flight[index]))
        shot_age, shot_image = flight_ages[best], flight[best]
    style = [measure(f) for f in (bird, iso, low)]
    evidence = dict(camera_spread=[delta(bird,iso),delta(iso,low),delta(low,bird)],
                    image_metrics=style, wide=delta(far,near), projectile=changed(iso,shot_image),
                    projectile_age=shot_age,
                    burst=changed(iso,burst), debris=changed(burst,debris), travel=delta(iso,moved),
                    audio=delta(iso,audio), exact_hold=bool(np.array_equal(iso,held)))
    checks = dict(
        camera_contrast=all(m["p95_minus_p05"]>17 and m["lit_share"]>.24 for m in style),
        projection_spread=min(evidence["camera_spread"])>4,
        wide=evidence["wide"]>3,
        projectile=delta(iso,shot_image)>.002,
        world_burst=.002<evidence["burst"]<.55,
        flying_debris=evidence["debris"]>.002,
        live_signals=evidence["travel"]>.5 and evidence["audio"]>.1 and evidence["exact_hold"],
    )
    view_extras = None
    if selected:
        large = gpu.render(world, [views[1]], size=(640,360))[0]
        simple = gpu.render(world, [views[1]], size=SIZE, finish=MINIATURE,
                            finish_values={"amount":0, "worldView":1})[0]
        diorama = gpu.render(world, [views[1]], size=SIZE, finish=MINIATURE,
                             finish_values={"amount":1, "worldView":1})[0]
        evidence["subpixel_detail"] = delta(large,iso.repeat(2,axis=0).repeat(2,axis=1))
        evidence["focus"] = delta(simple,diorama)
        checks["higher_resolution_detail"] = evidence["subpixel_detail"] > .2
        checks["miniature_focus"] = 0.1<evidence["focus"]<18
        view_extras = (simple, diorama)
    travel = [dict(views[1], journeyClock=t) for t in (28.,68.,94.,4095.99,4096.01)]
    new_worlds = gpu.render(world, travel, size=SIZE)
    far_metrics = [measure(frame) for frame in new_worlds]
    evidence["new_world_distances"] = [delta(a,b) for a,b in zip(new_worlds[:3],new_worlds[1:4])]
    evidence["late_continuity"] = delta(new_worlds[-2],new_worlds[-1])
    checks["new_worlds"] = all(m["p95_minus_p05"]>12 for m in far_metrics) and min(evidence["new_world_distances"])>3
    checks["no_clock_reset"] = evidence["late_continuity"]<5
    extras = (view_extras, new_worlds[[0,2,3]]) if selected else None
    return {"checks":checks,"measures":evidence}, frames[:3], (shot_image,burst,debris), extras


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review_sources(world_only):
    shaders = {MINIATURE, *(world_shader(title) for title in WORLD_INDEX)}
    if not world_only:
        shaders.update(path for path, _ in ROUTES.values())
        shaders.add(ORIGINAL)
    assets = shaders | {image for path in shaders
                        for image in imported_images(path, source_metadata(path)[2]).values()}
    return shaders, {src.name: digest(src) for src in sorted(assets)}


def world_first_pass(source, out):
    """Run the shipping geometry pass at the requested offscreen resolution."""
    text, header, meta = source_metadata(source)
    passes = meta.pop("PASSES", None)
    if passes != [{"TARGET":"lanternRadiance", "WIDTH":"$WIDTH/2.0", "HEIGHT":"$HEIGHT/2.0"}, {}]:
        raise ValueError("Expected the Lantern geometry pass followed by the presentation pass")
    for texture in imported_images(source, meta).values():
        shutil.copyfile(texture, out / texture.name)
    target = out / source.name
    target.write_text("/*" + json.dumps(meta) + "*/\n#define LANTERN_FIRST_PASS 1\n" + text[header.end():])
    return target


def edge_mask(tile):
    pixels = np.asarray(tile.resize((160, 90), Image.Resampling.BOX), dtype=np.int32)
    across = np.square(pixels[1:, 1:] - pixels[1:, :-1]).sum(axis=2)
    down = np.square(pixels[1:, 1:] - pixels[:-1, 1:]).sum(axis=2)
    strength = np.maximum(across, down)
    # RGB distance preserves edge locations under channel permutations. Rank
    # within each still so palette contrast has less influence than placement.
    return strength >= max(144, np.quantile(strength, .80))


def edge_neighbors(edges):
    h, w = edges.shape
    padded = np.pad(edges, 1)
    return np.logical_or.reduce([padded[y:y+h, x:x+w] for y in range(3) for x in range(3)])


def displaced_edges(a, b):
    edges_a, neighbors_a = a
    edges_b, neighbors_b = b
    missing = np.count_nonzero(edges_a & ~neighbors_b) + np.count_nonzero(edges_b & ~neighbors_a)
    return round(float(missing / (np.count_nonzero(edges_a) + np.count_nonzero(edges_b))), 4)


def review_tiles(out):
    modes = ("Signature", "Bird’s-eye", "Isometric", "Low perspective")
    views = {mode: {} for mode in modes}
    original_pairs = {}
    for bank, titles in (*show.banks_for_edition(7), ("Encounter", ("Bathyal Engine",))):
        with Image.open(out / f"{bank}.jpg") as board:
            keep = bank == "Lantern Run"
            cols = (0, 2, 3, 4) if keep else (0, 1, 2, 3)
            if board.size != ((5 if keep else 4)*480, 303*len(titles)):
                raise ValueError(f"Generate the full, labeled camera board before checking {bank}")
            for row, title in enumerate(titles):
                def cell(column):
                    return board.crop((480*column, 303*row, 480*(column+1), 303*row+270)).convert("RGB")
                for mode, column in zip(modes, cols, strict=True):
                    views[mode][title] = cell(column)
                if keep:
                    original_pairs[title] = (cell(0), cell(1))
    return views, original_pairs


def transition_check(out):
    _, current = review_sources(False)
    receipt = json.loads((out / "Render checks.json").read_text())
    if receipt.get("assets") != current:
        raise ValueError("Regenerate the full route boards for the current shaders and textures")
    views, original_pairs = review_tiles(out)

    def structural(tile):
        edges = edge_mask(tile)
        if not np.any(edges):
            raise ValueError("A scene board contains an empty picture")
        return edges, edge_neighbors(edges)

    table = {mode: {name: structural(tile) for name, tile in entries.items()}
             for mode, entries in views.items()}
    routes = {}
    for mode, entries in table.items():
        ranked = sorted((displaced_edges(entries[a], entries[b]), a, b)
                        for a, b in combinations(entries, 2))
        routes[mode] = {"pairs": len(ranked), "closest": ranked[:8]}
    alternate = tuple(table)[1:]
    cameras = {title: min(displaced_edges(table[a][title], table[b][title])
                          for a,b in combinations(alternate, 2)) for title in table[alternate[0]]}
    old_new = {title: displaced_edges(*map(structural, tiles)) for title, tiles in original_pairs.items()}
    cue = views["Signature"]["Lantern Fair"]
    recolor = Image.fromarray(np.asarray(cue)[:, :, [2, 0, 1]])
    control = displaced_edges(structural(cue), structural(recolor))
    minimum = min(row["closest"][0][0] for row in routes.values())
    if control != 0 or min(minimum, min(cameras.values()), min(old_new.values())) < .12:
        raise ValueError(f"Review weak structural changes: route={minimum}, camera={min(cameras.values())}, "
                         f"original/new={min(old_new.values())}, recolor control={control}")
    report = dict(pure_recolor_control=control, route_matrix=routes, camera_minima=cameras, original_new=old_new)
    (out/"Transition checks.json").write_text(json.dumps(report,indent=2)+"\n")
    pair = ("Singularity", "Magnetar")
    sheet(out/"Singularity to Magnetar.jpg", [
        [(np.asarray(views[mode][title].convert("L").convert("RGB")), f"{title} / {mode}") for title in pair]
        for mode in alternate
    ])
    print(f"{sum(row['pairs'] for row in routes.values())} route pairs checked · "
          f"weakest edge displacement {minimum:.1%} · pure recolor {control:.1%}", flush=True)


def preview_structure(gallery, out):
    """Compare opening and travelled compositions with the color removed."""
    scenes = json.loads((gallery/"manifest.json").read_text())
    if {scene["title"] for scene in scenes} != set(WORLD_INDEX):
        raise ValueError("Generate the complete preview gallery first")
    keys = ("signature", "overhead", "isometric", "low")
    phases = ("opening", "after-travel")
    report, boards = {}, []
    for key in keys:
        report[key] = {}
        for phase in phases:
            images, edges = {}, {}
            for scene in scenes:
                route = scene["views"][key]
                path = gallery/route[phase]
                if digest(path) != route["hashes"][phase]:
                    raise ValueError(f"Preview is stale or incomplete at {path}")
                with Image.open(path) as frame:
                    grey = frame.convert("L").convert("RGB")
                name = scene["title"]
                images[name] = grey
                mask = edge_mask(grey)
                edges[name] = (mask, edge_neighbors(mask))
            ranked = sorted((displaced_edges(edges[a], edges[b]), a, b)
                            for a, b in combinations(edges, 2))
            report[key][phase] = dict(pairs=len(ranked), closest=ranked[:5])
            if phase=="after-travel":
                score, a, b = ranked[0]
                boards.append([(np.asarray(images[title]), f"{title} / {key} / {score:.0%}")
                               for title in (a, b)])
    out.mkdir(parents=True, exist_ok=True)
    sheet(out/"Closest travelled worlds in grayscale.jpg", boards)
    (out/"Preview structure checks.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"{sum(row['pairs'] for view in report.values() for row in view.values())} "
          "opening and travelled compositions compared in grayscale")


def run(out, world_only):
    out.mkdir(parents=True, exist_ok=True)
    shaders, assets = review_sources(world_only)
    results = {}
    action = []
    voyages = []
    miniatures = []
    with tempfile.TemporaryDirectory(prefix="lantern-first-pass-") as work, OffscreenRenderer(accelerated=True) as gpu:
        snapshots = {title: world_first_pass(world_shader(title), Path(work)) for title in WORLD_INDEX}
        strict(sorted((shaders-{world_shader(title) for title in WORLD_INDEX})|set(snapshots.values())))
        for bank, titles in (*show.banks_for_edition(7), ("Encounter", ("Bathyal Engine",))):
            rows = []
            for index,title in enumerate(titles):
                camera, images, effects, extras = cameras(gpu, title, snapshots[title], selected=index == 0)
                result = {"camera":camera}
                row = pairs(images,title,CAMERAS)
                if not world_only:
                    result["signature"], still = signature(gpu,title)
                    if title in original.BANK[1]:
                        prior = gpu.render(ORIGINAL, [dict(BASE, episode=original.BANK[1].index(title))], size=SIZE)[0]
                        row = pairs([prior,still],title,["Original signature","New signature"])+row
                    else:
                        row = pairs([still],title,["Signature"])+row
                rows.append(row)
                results[title] = result
                if index == 0:
                    action.append(pairs(effects,title,("Projectile","Voxel burst","Falling fragments")))
                    focus, travel = extras
                    voyages.append(pairs(travel,title,("District 1","District 5","Beyond clock 4,000")))
                    miniatures.append(pairs(focus,title,("Clear","Miniature")))
            sheet(out/f"{bank}.jpg",rows)
            print(f"{bank}: {len(titles)} routes rendered",flush=True)
    sheet(out/"Projectile and burst.jpg",action)
    sheet(out/"Generated districts.jpg",voyages)
    sheet(out/"Miniature focus.jpg",miniatures)
    report = dict(renderer=gpu.renderer_name, resolution=SIZE, routes=results, assets=assets)
    (out/"Render checks.json").write_text(json.dumps(report,indent=2)+"\n")
    failures = [(title,name,check) for title,row in results.items() for name,part in row.items()
                for check,ok in part["checks"].items() if not ok]
    if failures:
        raise SystemExit(f"See Render checks.json: {failures}")
    print(f"{len(results)} route reviews complete",flush=True)
    if not world_only:
        transition_check(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=EDITION/"review")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--world-only", action="store_true", help="Check the three cameras in each scene's world.")
    mode.add_argument("--transition-check", action="store_true", help="Check structural differences on existing full review boards.")
    mode.add_argument("--preview-structure", type=Path, metavar="GALLERY",
                      help="Compare every scene pair using grayscale previews.")
    args = parser.parse_args()
    if args.transition_check:
        transition_check(args.out)
    elif args.preview_structure:
        preview_structure(args.preview_structure,args.out)
    else:
        run(args.out,args.world_only)
