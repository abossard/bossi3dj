"""Measure decoded frames and the wrap between the last frame and the first."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np


def measure(movie):
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", movie]))
    stream = data["streams"][0]
    width, height = stream["width"], stream["height"]
    count = int(stream["nb_frames"])
    n, d = map(int, stream["avg_frame_rate"].split("/"))
    fps = n / d
    duration = float(stream["duration"])
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", movie,
                                   "-vf", "scale=160:90:flags=area", "-pix_fmt", "gray", "-f", "rawvideo", "-"])
    planes = np.frombuffer(raw, np.uint8).reshape((-1, 14400))
    if len(planes) != count or abs(duration * fps - count) > .01:
        raise ValueError("Frame count mismatch")
    brightness = planes.mean(axis=1)
    lit = np.sum(planes > 18, axis=1)
    delta = np.abs(planes.astype(np.int16) - np.roll(planes, 1, axis=0)).mean(axis=1)
    peak = int(np.argmax(delta))
    motion = np.percentile(delta, [5, 50, 95, 99, 100])
    report = dict(movie=movie.name, size=[width, height], fps=fps, seconds=duration, frames=count,
                  black=int((lit < 11).sum()), repeated=int((delta == 0).sum()),
                  brightness=np.round([brightness.min(), brightness.max()], 2).tolist(),
                  lightPeak=round(float(np.mean(planes > 244, axis=1).max()), 6),
                  darkMedian=round(float(np.median(np.mean(planes < 18, axis=1))), 4),
                  motion=np.round(motion, 4).tolist(), peakAt=round(peak/fps, 4),
                  seam=round(float(delta[0]), 4), start=round(float(np.median(delta[1:11])), 4))
    print(json.dumps(report), flush=True)
    if report["black"] or report["repeated"] or delta[0] > max(motion[2], 2.25 * report["start"]):
        raise ValueError("Check the black, repeated or discontinuous frames")
    return report


def publish(movie, report):
    name = movie.parent.parent.name
    entries = json.loads(Path("studio/films/entries.json").read_text())
    entry = next(row for row in entries if row["id"] == name)
    if report["size"] != [3840, 2160] or report["fps"] != 60 or report["seconds"] != entry["seconds"]:
        raise ValueError("Expected a complete 4K 60 fps master")
    rate = "10800k" if entry["seconds"] == 60 else "17000k"
    target = Path("studio/films/media") / name
    target.parent.mkdir(parents=True, exist_ok=True)
    preview = movie.parent / (name + ".mp4")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", movie, "-vf", "scale=1920:1080:flags=lanczos",
        "-c:v", "libx264", "-preset", "slow", "-threads", "5", "-crf", "16", "-maxrate", rate,
        "-bufsize", rate, "-g", "60", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", preview], check=True)
    encoded = measure(preview)
    if encoded["frames"] != report["frames"] or preview.stat().st_size >= 99_000_000:
        raise ValueError("Check preview length and file size")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(entry["poster"]), "-i", movie,
                    "-vf", "scale=1280:720:flags=lanczos", "-frames:v", "1", "-q:v", "2",
                    target.with_suffix(".jpg")], check=True)
    preview.replace(target.with_suffix(".mp4"))


def compare_swarm():
    folder = Path("studio/films/media")
    films = json.loads(Path("studio/films/entries.json").read_text())
    paths = [folder/(film["id"]+".mp4") for film in films if film["seconds"] == 15]
    if len(paths) != 4:
        raise ValueError("Expected four Swarm films")
    work = Path("studio/local/films/compare")
    work.mkdir(parents=True, exist_ok=True)
    target = work/"swarm-grid.mp4"
    sources = []
    filters = []
    for i, path in enumerate(paths):
        sources.extend(["-threads", "2", "-i", path])
        filters.append(f"[{i}:v]setpts=N/(60*TB),scale=960:540:flags=lanczos[t{i}]")
    filters.append("[t0][t1][t2][t3]xstack=inputs=4:layout=0_0|960_0|0_540|960_540:shortest=1[grid]")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", *sources, "-filter_complex_threads", "4",
        "-filter_complex", ";".join(filters), "-map", "[grid]", "-c:v", "libx264", "-threads", "5",
        "-preset", "slow", "-crf", "15", "-g", "60", "-maxrate", "22M", "-bufsize", "22M",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", target], check=True)
    report = measure(target)
    if report["frames"] != 900 or report["fps"] != 60:
        raise ValueError("Unexpected Swarm comparison duration")

    def pixels(path, factor):
        w, h = 128*factor, 72*factor
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-threads", "3", "-i", path,
                                       "-vf", f"scale={w}:{h}:flags=area", "-pix_fmt", "gray", "-f", "rawvideo", "-"])
        return np.frombuffer(raw, np.uint8).reshape(900, h, w)

    frames = pixels(target, 2)
    for i, path in enumerate(paths):
        x, y = (i % 2)*128, (i//2)*72
        tile = frames[:, y:y+72, x:x+128].astype(np.int16)
        source = pixels(path, 1)
        errors = [float(np.abs(tile-np.roll(source, shift, axis=0)).mean()) for shift in (-1, 0, 1)]
        print(path.stem, "mean pixel error at offsets -1, 0, +1", np.round(errors, 3), flush=True)
        if errors[1] >= min(errors[0], errors[2]):
            raise ValueError(f"{path.stem} does not line up with its source")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "7.79", "-i", target, "-frames:v", "1",
                    "-q:v", "2", folder/"swarm-grid.jpg"], check=True)
    target.replace(folder/target.name)


def check_host(show=None):
    import three_host as host
    from PIL import Image

    if not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
        raise ValueError("Run under tools/gpu_lock.py")
    output = Path("studio/local/films")/("set" if show else "host")
    output.mkdir(exist_ok=True, parents=True)
    host.CACHE_DIR = str(output.resolve())
    osc, port = 19483, 19484
    if host.get_status(port, osc)["running"]:
        raise ValueError("Film check port is busy")
    entries = json.loads(Path("studio/films/entries.json").read_text())
    entries = [item for item in entries if item["id"] != "crossing"]
    if show:
        show = show.resolve()
        subprocess.run([show/"Start Show.app/Contents/MacOS/Start Show", "--verify"], check=True)
        host.HOST_BIN = str(show/"Runtime/MacOS/three-host")
        a, b = show/"Scenes/dawn_carrier", show/"Scenes/swarm_variations"
    else:
        scenes = Path("three/scenes")
        for scene in ("dawn_carrier", "swarm_variations"):
            subprocess.run(["node", "three/kit/build.mjs", scenes/scene], check=True)
        a, b = scenes/"dawn_carrier/dist", scenes/"swarm_variations/dist"
    slot = host.parse_slot_arg(f"film={a},THREE_TEST_FILMS,{port}")
    session = host.start_or_attach([slot], osc_port=osc, page_query="seed=9")
    if not session["started"]:
        raise ValueError("Film check host is already running")
    stills = []
    try:
        for i, entry in enumerate(entries):
            key = entry["id"]
            if i and (not show or i==1):
                host.switch_scene("film", b, port=port, page_query="seed=9" if show else f"seed=9&formation={key}")
            shots = []
            for state, value in (("build", 1), ("drop", 0)):
                code, reply = host.http_json(port, "POST", "/api/set", {
                    "values": {"/vj/build": value, "/vj/cam": int(i == 0), "/vj/energy": 1}, "hold": True})
                if code != 200:
                    raise ValueError(reply)
                if not value:
                    code, reply = host.http_json(port, "POST", "/api/fire", {"address": "/vj/drop", "strength": 1})
                    if code != 200:
                        raise ValueError(reply)
                start = time.monotonic()
                while True:
                    live, data, error = host.probe_slot_state(port)
                    if not live or data["host"]["pid"] != session["pid"]:
                        raise ValueError(error or "The host changed")
                    rows = (data.get("kit") or {}).get("values", {})
                    elapsed = time.monotonic()-start
                    if (elapsed > (1 if value else 3.6 if not i else 1.22)
                            and rows.get("/vj/build", {}).get("value") == value
                            and (value or rows["/vj/drop"]["hits_total"] == (i if show and i else 1))):
                        break
                    if elapsed > 12:
                        raise ValueError(f"{key} did not respond to {state}")
                    time.sleep(.1)
                look = entries[i % 4 + 1]["id"] if show and i and not value else key
                target = output/f"{look}-{state}.png"
                host.grab_slot("film", str(target), port=port, osc_port=osc)
                with Image.open(target) as image:
                    shots.append(np.asarray(image.convert("L").resize((256, 144)), float))
                stills.append(target)
            delta = np.abs(shots[0] - shots[1]).mean()
            lit = [int(np.sum(frame > 18)) for frame in shots]
            print(key, "to", look, data.get("backend"), "lit pixels", lit, "change", round(delta, 2), flush=True)
            if min(lit) < 80 or delta < .2:
                raise ValueError(f"{key} has a black or stale Syphon output")
    finally:
        host.stop_host(port=port, osc_port=osc)
    subprocess.run(["magick", "montage", *stills, "-tile", "2x", "-geometry", "480x270+2+2",
                    "-background", "#18191b", "-quality", "97", output/"sheet.jpg"], check=True)


if sys.argv[1:] == ["--grid"]:
    compare_swarm()
    sys.exit()
if sys.argv[1:] == ["--host"]:
    check_host()
    sys.exit()
if sys.argv[1:2] == ["--set"]:
    check_host(Path(sys.argv[2]))
    sys.exit()
for name in sys.argv[1:]:
    if name == "--publish":
        continue
    source = Path(name)
    data = measure(source)
    if "studio/local" in str(source):
        source.with_suffix(".check.json").write_text(json.dumps(data, indent=2) + "\n")
    if "--publish" in sys.argv:
        publish(source, data)
