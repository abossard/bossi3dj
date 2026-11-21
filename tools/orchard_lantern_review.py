"""Render Edition VII route and camera checks from the actual shipping ISFs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from isf_studio import imported_images, source_metadata
from orchard_art_review import OffscreenRenderer, measure
from orchard_cinema_review import strict
from orchard_revision_review import sheet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "magic"))
import night_orchard as show
import orchard_retro as original
from orchard_lantern import EDITION, ROUTES, WORLD_INDEX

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


def cameras(gpu, title, selected=False):
    base = dict(BASE, sceneIndex=WORLD_INDEX[title])
    views = [dict(base, projection=x) for x in (1,2,3)]
    shot = dict(views[1], fireAge=.24, burst=1, fracture=.9)
    hit = dict(shot, fireAge=.72)
    fall = dict(shot, fireAge=1.28)
    wide = dict(views[1], cameraZoom=.05)
    tele = dict(views[1], cameraZoom=.95)
    states = [*views, shot, hit, fall, wide, tele, views[1],
              dict(views[1], motionClock=base["motionClock"]+1.1), dict(views[1], **AUDIO)]
    frames = gpu.render(WORLD, states, size=SIZE)
    bird, iso, low, shot_image, burst, debris, far, near, held, moved, audio = frames
    style = [measure(f) for f in (bird, iso, low)]
    evidence = dict(camera_spread=[delta(bird,iso),delta(iso,low),delta(low,bird)],
                    image_metrics=style, wide=delta(far,near), projectile=changed(iso,shot_image),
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
        large = gpu.render(WORLD, [views[1]], size=(640,360))[0]
        simple = gpu.render(WORLD, [views[1]], size=SIZE, finish=MINIATURE, finish_values={"amount":0})[0]
        diorama = gpu.render(WORLD, [views[1]], size=SIZE, finish=MINIATURE, finish_values={"amount":1})[0]
        evidence["grid"] = bool(np.array_equal(large,iso.repeat(2,axis=0).repeat(2,axis=1)))
        evidence["focus"] = delta(simple,diorama)
        checks["pixel_miniature"] = evidence["grid"] and 0.1<evidence["focus"]<18
        view_extras = (simple, diorama)
    travel = [dict(views[1], journeyClock=t) for t in (28.,68.,94.,4095.99,4096.01)]
    new_worlds = gpu.render(WORLD, travel, size=SIZE)
    far_metrics = [measure(frame) for frame in new_worlds]
    evidence["new_world_distances"] = [delta(a,b) for a,b in zip(new_worlds[:3],new_worlds[1:4])]
    evidence["late_continuity"] = delta(new_worlds[-2],new_worlds[-1])
    checks["new_worlds"] = all(m["p95_minus_p05"]>12 for m in far_metrics) and min(evidence["new_world_distances"])>3
    checks["no_clock_reset"] = evidence["late_continuity"]<5
    extras = (view_extras, new_worlds[[0,2,3]]) if selected else None
    return {"checks":checks,"measures":evidence}, frames[:3], frames[3:6], extras


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(out, world_only):
    out.mkdir(parents=True, exist_ok=True)
    shaders = {WORLD, MINIATURE}
    if not world_only:
        shaders.update(path for path,_ in ROUTES.values())
        shaders.add(ORIGINAL)
    strict(sorted(shaders))
    sources = shaders | {image for path in shaders
                         for image in imported_images(path, source_metadata(path)[2]).values()}
    results = {}
    action = []
    voyages = []
    miniatures = []
    with OffscreenRenderer(accelerated=True) as gpu:
        for bank, titles in (*show.banks_for_edition(7), ("Encounter", ("Bathyal Engine",))):
            rows = []
            for index,title in enumerate(titles):
                camera, images, effects, extras = cameras(gpu, title, selected=index == 0)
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
    report = dict(renderer=gpu.renderer_name, resolution=SIZE, routes=results,
                  assets={src.name:digest(src) for src in sorted(sources)})
    (out/"Render checks.json").write_text(json.dumps(report,indent=2)+"\n")
    failures = [(title,name,check) for title,row in results.items() for name,part in row.items()
                for check,ok in part["checks"].items() if not ok]
    if failures:
        raise SystemExit(f"See Render checks.json: {failures}")
    print(f"{len(results)} route reviews complete",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=EDITION/"review")
    parser.add_argument("--world-only", action="store_true", help="Check the three shared world cameras.")
    args = parser.parse_args()
    run(args.out,args.world_only)
