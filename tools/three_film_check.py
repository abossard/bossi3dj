"""Measure decoded frames and the wrap between the last frame and the first."""
import json
from pathlib import Path
import subprocess
import sys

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
    rate = "10500k" if name == "dawn_carrier" else "17000k"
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


for name in sys.argv[1:]:
    if name == "--publish":
        continue
    source = Path(name)
    data = measure(source)
    if "studio/local" in str(source):
        source.with_suffix(".check.json").write_text(json.dumps(data, indent=2) + "\n")
    if "--publish" in sys.argv:
        publish(source, data)
