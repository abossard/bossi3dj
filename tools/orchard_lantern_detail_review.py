"""Compare the exact previous and current Lantern worlds at matching cameras."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from isf_studio import source_metadata
from orchard_lantern_review import (
    BASE, EDITION, MINIATURE, WORLD, WORLD_INDEX, OffscreenRenderer, delta, digest,
    measure, pairs, sheet, world_first_pass, world_shader,
)

SIZE = (960, 540)
SCENES = (
    ("Briar Causeway", 3, 91., (.41, .44), .52),
    ("Spore Fleet", 2, 38., (.56, .57), .60),
    ("Reef Engine", 3, 51., (.53, .48), .60),
    ("Magnetar", 2, 4., (.54, .50), .59),
    ("Trench Run", 3, 3., (.56, .52), .59),
)


def staged_baseline(ref, directory):
    for name in (WORLD.name, MINIATURE.name, "LanternVolumes.png"):
        path = WORLD.with_name(name)
        tracked = path.relative_to(EDITION.parents[2])
        (directory / name).write_bytes(subprocess.check_output(
            ["git", "show", f"{ref}:{tracked.as_posix()}"], cwd=EDITION.parents[2]
        ))
    source = directory / WORLD.name
    if source_metadata(source)[2].get("PASSES"):
        geometry = directory / "geometry"
        geometry.mkdir()
        return world_first_pass(source, geometry)
    return source


def detail(frame, center):
    x, y = round(center[0] * SIZE[0]), round(center[1] * SIZE[1])
    return frame[y-135:y+135, x-240:x+240]


def run(out, ref):
    out.mkdir(parents=True, exist_ok=True)
    full, movement, results = [], [], {}
    with tempfile.TemporaryDirectory(prefix="lantern-detail-") as tmp, OffscreenRenderer(accelerated=True) as gpu:
        work = Path(tmp)
        prior = work / "prior"
        current = work / "current"
        prior.mkdir()
        current.mkdir()
        before = staged_baseline(ref, prior)
        for name, view, journey, center, zoom in SCENES:
            after = world_first_pass(world_shader(name), current)
            controls = dict(BASE, projection=view,
                            journeyClock=journey, motionClock=journey*1.42+8,
                            cameraZoom=zoom, worldSeed=.37, bass=.36, kick=.34, flare=.48)
            earlier = gpu.render(before, [dict(controls, sceneIndex=WORLD_INDEX[name])], size=SIZE)[0]
            # Compare the raw lighting pass. Optical bloom gets its own third tile.
            current_frame, advanced, held = gpu.render(after, [
                controls, dict(controls, motionClock=controls["motionClock"]+.58), controls
            ], size=SIZE)
            finished = gpu.render(after, [controls], size=SIZE, finish=MINIATURE,
                                  finish_values={"worldView":1, "amount":.30, "bloom":.48})[0]
            full.append(pairs([earlier, current_frame, finished], name,
                              ("Previous", "Cinematic", "Cinematic with lens")))
            movement.append(pairs([detail(frame, center) for frame in (earlier,current_frame,advanced)],
                                  name, ("Previous crop", "Cinematic crop", "0.58 clock later")))
            results[name] = dict(
                held=bool(np.array_equal(current_frame, held)),
                visual_change=delta(earlier,current_frame),
                motion_crop=delta(detail(current_frame,center),detail(advanced,center)),
                before=measure(earlier), after=measure(current_frame),
            )
            print(f"{name}: {results[name]['visual_change']:.2f} mean RGB change", flush=True)
        report = dict(before_ref=ref, shader_sha256={name:digest(world_shader(name)) for name, *_ in SCENES},
                      finish_sha256=digest(MINIATURE),
                      terrain_sha256=digest(WORLD.with_name("LanternVolumes.png")),
                      pass_resolution=SIZE, renderer=gpu.renderer_name, scenes=results)
    sheet(out/"Cinematic worlds.jpg",full)
    sheet(out/"Surface and motion details.jpg",movement)
    (out/"Cinematic detail checks.json").write_text(json.dumps(report,indent=2)+"\n")
    if not all(row["held"] and row["visual_change"]>3. and row["motion_crop"]>.15
               and row["after"]["p95_minus_p05"]>18 and row["after"]["white_share"]<.02
               for row in results.values()):
        raise SystemExit("Review the cinematic picture and motion checks.")


def replay(source, output, ref):
    """Replay the same recorded transport and audio through both shader versions."""
    start, length, fps = 72., 10., 24
    receipt = json.loads(source.with_name("validation.json").read_text())
    if not receipt.get("passed") or receipt.get("film") != source.name or receipt.get("route") != "Briar Causeway":
        raise ValueError("Choose a validated Briar Causeway comparison capture")
    trace = json.loads(source.with_name("clock trace.json").read_text())
    if not all(row.get("LanternProjection") == 3 for row in trace if start <= row["second"] < start+length):
        raise ValueError("The replay window must stay in the low perspective")
    time = start + np.arange(round(length*fps))/fps
    signals = {"motionClock":"TravelClock", "journeyClock":"CompareBriarDistance",
               "bass":"BassDrive", "kick":"KickDrive", "hats":"HatDrive", "energy":"EnergyDrive"}
    sampled = {}
    for pin, name in signals.items():
        rows = [(row["second"], row[name]) for row in trace if name in row]
        points, values = zip(*rows, strict=True)
        if points[0] > time[0] or points[-1] < time[-1]:
            raise ValueError(f"Incomplete recorded {name}")
        sampled[pin] = np.interp(time, points, values)
    frames = [{**BASE, "projection": 3, "worldSeed": .37,
               **{pin: float(values[index]) for pin, values in sampled.items()}}
              for index in range(len(time))]
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lantern-motion-") as tmp, OffscreenRenderer(accelerated=True) as gpu:
        work = Path(tmp)
        prior, current = work/"prior", work/"current"
        prior.mkdir()
        current.mkdir()
        before = staged_baseline(ref, prior)
        after = world_first_pass(world_shader("Briar Causeway"), current)
        raw = [work/"before.rgba", work/"after.rgba"]
        for path, shader, finish, pins in zip(raw, (before,after), (prior/MINIATURE.name,MINIATURE),
                                             ({"amount":.3}, {"amount":.3,"worldView":1}), strict=True):
            print(f"Rendering {path.stem} at {SIZE[0]}×{SIZE[1]}", flush=True)
            with path.open("wb") as stream:
                values = ([dict(frame, sceneIndex=WORLD_INDEX["Briar Causeway"]) for frame in frames]
                          if shader == before else frames)
                gpu.write_rgba(shader, values, size=SIZE, finish=finish, finish_values=pins, output=stream)
        bar = Image.new("RGB", (1920,68), "#101719")
        labels = ImageDraw.Draw(bar)
        font = ImageFont.load_default(size=30)
        labels.text((28,17),"BRIAR CAUSEWAY / Previous",font=font,fill="#e5e9e4")
        labels.text((988,17),"BRIAR CAUSEWAY / Cinematic",font=font,fill="#e5e9e4")
        banner = work/"banner.png"
        bar.save(banner)
        pix = ["-f","rawvideo","-pixel_format","rgba","-video_size","960x540","-framerate",str(fps)]
        subprocess.run([
            "ffmpeg","-nostdin","-v","error","-n", *pix,"-i",str(raw[0]),*pix,"-i",str(raw[1]),
            "-loop","1","-framerate",str(fps),"-i",str(banner),"-ss",str(start),"-i",str(source),
            "-filter_complex","[0:v]vflip[a];[1:v]vflip[b];[a][b]hstack=shortest=1[p];[2:v][p]vstack=shortest=1[v]",
            "-map","[v]","-map","3:a:0","-t",str(length),"-c:v","libx264","-preset","veryfast",
            "-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",str(output)
        ],check=True)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=EDITION/"review")
    parser.add_argument("--before", default="68687b25", help="Commit containing the previous shipping renderer.")
    parser.add_argument("--replay", type=Path, metavar="VALIDATED_TAKE", help="Replay ten seconds of the matched canal travel.")
    args = parser.parse_args()
    if args.replay:
        if args.out.suffix.lower() != ".mp4":
            parser.error("--replay needs a local MP4 path for --out")
        replay(args.replay,args.out,args.before)
    else:
        run(args.out,args.before)
