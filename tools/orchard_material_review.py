"""Render matched predecessor/candidate proofs for Night Orchard III on this Mac.

    .venv/bin/python tools/orchard_material_review.py magic/showcase/edition3/review
    .venv/bin/python tools/orchard_material_review.py /tmp/peak --only Peak
"""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
import time

import numpy as np
from PIL import Image

from orchard_art_review import OffscreenRenderer, controls
from orchard_button_solo import ROOT
from orchard_revision_review import sheet, sunset_identity


SHOW = ROOT / "magic/showcase"
PREVIOUS, CURRENT = SHOW / "edition2", SHOW / "edition3"
FINISH = PREVIOUS / "shaders/OrchardStage.fs"
FAMILIES = {
    "Starter": ("HeliconiaCut", "Heliconia", "Lacquer"),
    "Build": ("QuarryHall", "Sluice Hall", "Quarry"),
    "Peak": ("TorsionPress", "Torsion", "Strike Press"),
    "Release": ("PelagicTides", "Sunset", "Night Bloom"),
}


def compare(out, family=None, timing=False):
    out.mkdir(parents=True, exist_ok=True)
    report = {"fixture": "matched ISF controls and stage finish; no video compression", "scenes": {}}
    with OffscreenRenderer(accelerated=True) as gpu:
        rows = []
        for name, (stem, left, right) in FAMILIES.items():
            if family and name != family:
                continue
            paths = [folder / "shaders" / (stem + ".fs") for folder in (PREVIOUS, CURRENT)]
            clock = 7.6
            states = [controls(clock, face) for face in (0, 0.5, 1)]
            states += [controls(12.32, face) for face in (0, 1)]
            pair = []
            for edition, path in zip(("II", "III"), paths):
                frames = gpu.render(path, states, size=(960, 540), finish=FINISH)
                pair.append([(frame, f"{edition} · {look} · {v['motionClock']:.1f}s")
                             for frame, look, v in zip(frames, (left, "Transition", right, left, right), states)])
                if edition == "III":
                    for frame, label in zip(frames[:3:2], (left, right)):
                        Image.fromarray(frame).save(out / (label + ".jpg"), quality=95)
            sheet(out / (name + ".jpg"), pair)
            rows += [[pair[0][idx], pair[1][idx]] for idx in (0, 2)]
            metrics = {"paths_sha256": [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]}
            if timing:
                # Difference of medians removes most per-process setup and compilation overhead.
                # glReadPixels syncs the GPU; includes full-frame readback, excludes video encoding.
                times = {}
                with open(os.devnull, "wb") as sink:
                    for face in (0, 0.5, 1):
                        state = controls(clock, face)
                        keys = [dict(state, motionClock=clock+i/60) for i in range(36)]
                        by_length = {}
                        for count in (4, 36, 36, 4, 4, 36):
                            start = time.perf_counter()
                            gpu.write_rgba(paths[1], keys[:count], size=(1920, 1080), finish=FINISH, output=sink)
                            by_length.setdefault(count, []).append(time.perf_counter()-start)
                        times[str(face)] = round(1000*(np.median(by_length[36])-np.median(by_length[4]))/32, 2)
                metrics["1080p_incremental_draw_plus_readback_ms"] = times
            if name == "Release":
                metrics["sunset_identity"] = sunset_identity(gpu, *paths)
            report["scenes"][name] = metrics
            print(name, metrics.get("1080p_incremental_draw_plus_readback_ms", "rendered"), flush=True)
        sheet(out / "Edition comparison.jpg", rows)
        report["renderer"] = gpu.renderer_name
    (out / "render.json").write_text(json.dumps(report, indent=2) + "\n")


def studies(out):
    """Compare the two new performances to the normal Structure knob position."""
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    report = {}
    with OffscreenRenderer(accelerated=True) as gpu:
        for wide, closeup, face in (("HeliconiaCut", "Drosera", 0), ("QuarryHall", "Relief", 0),
                                    ("TorsionPress", "FoldStage", 0), ("PelagicTides", "Aurelia", 1)):
            pair = []
            for shader in (wide, closeup):
                frames = gpu.render(CURRENT / "shaders" / (shader+".fs"),
                                    [controls(t, face) for t in (1.43, 7.60, 12.32)],
                                    size=(960, 540), finish=FINISH)
                pair.append([(im, f"{shader} · {t:.2f} s") for im, t in zip(frames, (1.43, 7.60, 12.32))])
                if shader == closeup:
                    Image.fromarray(frames[1]).save(out / (("Fold" if closeup == "FoldStage" else closeup)+".jpg"), quality=96)
                    report[shader] = {"mean_absolute_delta_between_poses": [
                        round(float(np.abs(b.astype(float)-a).mean()), 2) for a, b in zip(frames, frames[1:])]}
            rows.extend(pair)
        sheet(out / "Macro studies.jpg", rows)
    (out / "studies.json").write_text(json.dumps(report, indent=2)+"\n")


def live_gallery(out, movie):
    """Two-by-two front-of-house views at the same beat offset in each performed macro."""
    samples = []
    for i, label in enumerate(("Drosera", "Relief", "Fold", "Aurelia")):
        at = 12*i + 2.25
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(movie),
                                       "-frames:v", "1", "-vf", "scale=480:270", "-f", "rawvideo",
                                       "-pix_fmt", "rgb24", "-"])
        samples.append((np.frombuffer(raw, np.uint8).reshape(270, 480, 3), label))
    sheet(out / "Live studies.jpg", [samples[:2], samples[2:]])


def motion_sheets(out, show, holds):
    """Sample the unbroken Syphon recording at known offsets with no optical flow."""
    out.mkdir(parents=True, exist_ok=True)

    def capture(movie, seconds):
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(seconds), "-i", str(movie),
                                       "-an", "-frames:v", "1", "-vf", "scale=480:270",
                                       "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
        return np.frombuffer(raw, np.uint8).reshape(270, 480, 3)

    rows = []
    for i, name in enumerate(FAMILIES):
        row = [(capture(show, 9*i+t), f"{name} · {t:.2f} s") for t in (0.5, 2.0, 4.25, 5.50, 8.25)]
        rows.append(row)
    sheet(out / "Music performance.jpg", rows)
    rows = []
    for i, name in enumerate(("Strike Press", "Night Bloom")):
        row = [(capture(holds, 12*i+t), f"{name} · {t:.2f} s") for t in (0.5, 2.25, 4.0, 6.0, 8.75, 11.5)]
        rows.append(row)
    sheet(out / "Continuous motion.jpg", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--only", choices=FAMILIES)
    parser.add_argument("--timing", action="store_true")
    parser.add_argument("--recordings", type=Path, metavar=("SHOW", "HOLDS"), nargs=2,
                        help="make still sequences from the 36-second show and two 12-second holds")
    parser.add_argument("--studies", action="store_true", help="compare the stage and macro at the same clock")
    parser.add_argument("--live-gallery", type=Path, help="four twelve-second macros in chapter order")
    args = parser.parse_args()
    if args.live_gallery:
        live_gallery(args.out, args.live_gallery)
    elif args.studies:
        studies(args.out)
    elif args.recordings:
        motion_sheets(args.out, *args.recordings)
    else:
        compare(args.out, args.only, args.timing)
