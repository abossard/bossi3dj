"""Render the 22-beat Night Orchard II button performance from the shipped project, off air.

    .venv/bin/python tools/orchard_button_solo.py

Requires macOS GPU access. The signed audio samples for metering and soundtrack
come from one decode. The show file owns all tempo, effect, and motion expressions.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import wave

import numpy as np

from orchard_art_review import OffscreenRenderer
from orchard_audio_input import HOP, NAMES, RATE, StereoMeter
from showcase_rehearsal import CUES, MUSIC

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "magic"))
import magicproj
import night_orchard
from edm_analysis_magic import simulate
from orchard_instrument import STAGE_PINS

EDITION = ROOT / "magic/showcase/edition2"
PROJECT = EDITION / "Night Orchard II MIDImix Audio Bridge.magic"
DELIVERY = ROOT / "magic/showcase/review/local/Night Orchard II - Button Solo.mp4"
MODEL_HZ, FPS = 120, 24
SIZE = (960, 540)
PREROLL = 22


def project_program(raw, project=PROJECT):
    """Return the shipped bridge project's executable Globals and fill any missing manual inputs in raw."""
    root = magicproj.read(project)
    program = []
    for iv in magicproj.global_ivs(root):
        name, source_kind = iv.get("name"), magicproj.describe_source(iv, root)
        if source_kind == "manual":
            raw.setdefault(name, [(0, float(iv.get("value")))])
        mods = [(kind, expr if kind == "Expression" else value)
                for kind, value, expr, bypassed in magicproj.modifiers(iv) if not bypassed]
        program.append((name, source_kind, mods))
    return program


def performance(source):
    _, _, cue = next(item for item in CUES if item[0] == "Peak")
    seek = cue - PREROLL
    audio = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(seek), "-i", str(source),
                                     "-t", str(PREROLL + 15), "-vn", "-ac", "2", "-ar", str(RATE),
                                     "-f", "f32le", "-"])
    pcm = np.frombuffer(audio, dtype="<f4").reshape(-1, 2)
    meter = StereoMeter()
    measured = np.array([meter.measure(pcm[i:i + HOP]) for i in range(0, len(pcm)-HOP+1, HOP)])
    stamps = np.arange(len(measured)) * HOP / RATE
    raw = {name: list(zip(stamps, measured[:, i])) for i, name in enumerate(NAMES)}
    raw["CCChapter"] = [(0, 2/3)]
    raw["CCOpposite"] = [(0, 0.14)]
    program = project_program(raw)
    first, times = simulate(program, raw, MODEL_HZ, ["StageTick", "AudioLocked"])
    ticks = [t for t, tick, lock in zip(times, first["StageTick"], first["AudioLocked"])
             if t >= PREROLL and tick > 0.5 and lock > 0.5]
    if len(ticks) < 23 or max(np.diff(ticks[:23])) > 0.65:
        raise ValueError("The audio clock did not supply 23 consecutive locked beats")

    def button(name, start_beat, duration=None, *, through=None):
        end = ticks[through] if through is not None else ticks[start_beat] + duration
        raw.setdefault(name, [(0, 0)]).extend([(ticks[start_beat], 1), (end, 0)])

    button("HitBlast", 2, 0.1)
    button("HitBlast", 4, 0.1)
    button("HitShards", 6, 0.1)
    button("HoldRoll", 7, through=12)
    button("HitSupernova", 14, 0.1)
    button("HitSupernova", 18, 0.1)
    button("ClearHits", 19, 0.13)
    # Travel from the torsion rig to the strike press as the half-beat roll lifts.
    ramp = np.linspace(ticks[7], ticks[13], 72)
    raw["CCOpposite"].extend((t, 0.14 + 0.72*(0.5 - 0.5*np.cos(np.pi*x)))
                             for t, x in zip(ramp, np.linspace(0, 1, len(ramp))))
    family = night_orchard.FAMILY_PINS
    finish = {**night_orchard.BUS_PINS, **STAGE_PINS}
    keep = set(family.values()) | set(finish.values()) | {
        "BeatSeconds", "AudioLocked", "FireBlast", "FireShards", "FireSupernova", "RouteIndex"}
    out, _ = simulate(program, raw, MODEL_HZ, keep)
    start = ticks[0]
    n = round((ticks[22] - start)*FPS)
    indices = np.rint((start + np.arange(n)/FPS)*MODEL_HZ).astype(int)
    for key in out:
        out[key] = np.array(out[key])
    region = slice(indices[0], indices[-1]+1)
    hits = {k: np.flatnonzero(out["Fire" + k][region] > 0.5)/MODEL_HZ
            for k in ("Blast", "Shards", "Supernova")}
    clear = round((ticks[19]+0.08)*MODEL_HZ)
    voices = ["Blast", "Shards", "Echo", "IrisHit", "OrbitHit", "Flare"]
    if ([len(hits[key]) for key in hits] != [2, 11, 2]
            or any(out[name][clear] > 0.001 for name in voices)
            or max(abs(out["RouteIndex"][region]-2)) > 0.001):
        raise RuntimeError(f"Score validation failed: {hits}")
    stages = [(0, "Torsion"), (hits["Blast"][0], "Blast"), (hits["Shards"][0], "Shards"),
              (ticks[7]-start, "Hold Roll"), (hits["Supernova"][0], "Supernova"),
              (ticks[19]-start, "Clear")]
    def uniforms(pins):
        return [{k: float(out[v][i]) for k, v in pins.items()} for i in indices]
    sample = round(start*RATE)
    report = {"source_seconds": round(seek + start, 4), "frames": n, "size": SIZE, "fps": FPS,
              "graph_median_bpm": round(60/float(np.median(out["BeatSeconds"][region])), 2),
              "clock_lock": round(float(np.mean(out["AudioLocked"][region])), 3),
              "fire_seconds": {name: vals.round(3).tolist() for name, vals in hits.items()},
              "clear_seconds": round(ticks[19]-start, 3)}
    return uniforms(family), uniforms(finish), pcm[sample:sample+n*RATE//FPS], stages, report


def check_picture_and_sound(movie, expected, stages):
    frames = np.frombuffer(subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(movie), "-an", "-vf", "scale=128:72", "-pix_fmt", "gray",
        "-f", "rawvideo", "-"]), dtype=np.uint8).reshape(-1, 72, 128)
    changes = np.mean(abs(np.diff(frames.astype(np.int16), axis=0)), axis=(1, 2))
    intervals = stages[1:] + [(len(frames)/FPS, "")]
    motion = {name: round(float(np.mean(changes[round(start*FPS):round(end*FPS)-1])), 2)
              for (start, name), (end, _) in zip(stages, intervals)}
    decoded = np.frombuffer(subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(movie), "-vn", "-map", "0:a:0", "-ar", str(RATE),
        "-ac", "2", "-f", "f32le", "-"]), dtype="<f4").reshape(-1, 2)
    if len(decoded) < len(expected):
        raise RuntimeError("The encoded soundtrack is truncated")
    corr = [round(float(np.corrcoef(expected[:, c], decoded[:len(expected), c])[0, 1]), 5) for c in range(2)]
    if min(motion.values()) < 0.5 or min(corr) < 0.96:
        raise RuntimeError(f"Playback check failed: motion={motion}, audio correlation={corr}")
    return {"motion_mean_luma_difference_0_to_255": motion, "soundtrack_correlation_lr": corr}


def render(source, output):
    started = time.monotonic()
    frames, finish, audio, stages, report = performance(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        temp = Path(folder)
        with wave.open(str(temp / "excerpt.wav"), "wb") as wav:
            wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(np.rint(np.clip(audio, -1, 1)*32767).astype("<i2").tobytes())
        # Chapters identify the gestures in players without burning labels on the art.
        chapters = ";FFMETADATA1\n"
        for (start, label), (end, _) in zip(stages, stages[1:] + [(len(frames)/FPS, "")]):
            chapters += f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(start*1000)}\nEND={round(end*1000)}\ntitle={label}\n"
        (temp / "score.ffmeta").write_text(chapters)
        encoder = ["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                   "-video_size", f"{SIZE[0]}x{SIZE[1]}", "-framerate", str(FPS), "-i", "pipe:0",
                   "-i", str(temp / "excerpt.wav"), "-i", str(temp / "score.ffmeta"),
                   "-map", "0:v", "-map", "1:a", "-map_chapters", "2", "-vf", "vflip",
                   "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(temp / "clip.mp4")]
        render_started = time.monotonic()
        with OffscreenRenderer(accelerated=True) as gpu, subprocess.Popen(encoder, stdin=subprocess.PIPE) as ff:
            try:
                gpu.write_rgba(EDITION/"shaders/TorsionPress.fs", frames, size=SIZE,
                               finish=EDITION/"shaders/OrchardStage.fs", finish_values=finish, output=ff.stdin)
            finally:
                ff.stdin.close()
            if ff.wait():
                raise RuntimeError("ffmpeg did not complete")
            report.update(renderer=gpu.renderer_name, shaders=[gpu.shader_sha256, gpu.finish_sha256])
        report["render_and_encode_seconds"] = round(time.monotonic()-render_started, 3)
        info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_chapters",
                                                  "-of", "json", str(temp / "clip.mp4")]))
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        sound = next(s for s in info["streams"] if s["codec_type"] == "audio")
        if (int(video["nb_frames"]) != len(frames) or int(sound["sample_rate"]) != RATE or
                abs(float(video["duration"])-float(sound["duration"])) > 0.005 or
                len(info["chapters"]) != len(stages)):
            raise RuntimeError("Encoded duration, frame count, audio, or chapter check failed")
        report.update(check_picture_and_sound(temp/"clip.mp4", audio, stages))
        os.replace(temp/"clip.mp4", output)
    print(json.dumps({**report, "total_seconds": round(time.monotonic()-started, 3), "file": str(output)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=MUSIC / next(path for cue, path, _ in CUES if cue == "Peak"))
    parser.add_argument("--out", type=Path, default=DELIVERY)
    args = parser.parse_args()
    render(args.source, args.out)
