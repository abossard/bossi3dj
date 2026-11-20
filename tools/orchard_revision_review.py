"""Compare two shipped Night Orchard II scenes on identical music, entirely off air.

.venv/bin/python tools/orchard_revision_review.py --study /tmp/orchard-revision-review
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from orchard_art_review import OffscreenRenderer, controls
from orchard_audio_input import HOP, NAMES, RATE, StereoMeter
from orchard_button_solo import (
    CUES,
    EDITION,
    FPS,
    MODEL_HZ,
    MUSIC,
    PROJECT,
    ROOT,
    STAGE_PINS,
    check_picture_and_sound,
    night_orchard,
    project_program,
    simulate,
)

BASE = "09d7527"
OUT = ROOT / "magic/showcase/review/local/Night Orchard II - Motion Comparison.mp4"
SIZE = (768, 432)
SECONDS, WARMUP = 6, 20
FAMILY = night_orchard.FAMILY_PINS
SPRINGS = night_orchard.BOTANICAL_PINS
FINISH = {**night_orchard.BUS_PINS, **STAGE_PINS}


def sheet(path, rows):
    image = Image.new("RGB", (480 * len(rows[0]), 303 * len(rows)), "#151615")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=18)
    for j, row in enumerate(rows):
        for i, (frame, label) in enumerate(row):
            x, y = i * 480, j * 303
            image.paste(Image.fromarray(frame).resize((480, 270), Image.Resampling.LANCZOS), (x, y))
            draw.text((x + 12, y + 275), label, fill="#eee9db", font=font)
    image.save(path, quality=95)


def controlled_kick(gpu, study, shader, finish, old_shader, old_finish):
    kick_at = 0.30
    raw = {
        "KickDrive": [(0, 0), (kick_at, 0.8), (kick_at + 0.05, 0), (2, 0)],
        "Dt": [(0, 1 / MODEL_HZ)],
        "HoldFreeze": [(0, 0)],
        "Blast": [(0, 0)],
        "BassDrive": [(0, 0)],
    }
    program = [(name, "manual", []) for name in raw] + night_orchard.botanical_springs()
    out, t = simulate(program, raw, MODEL_HZ, SPRINGS.values())
    offsets = [0, 0.13, 0.25, 0.50, 1.5]
    sample = [int(np.argmin(abs(np.asarray(t) - (kick_at + dt)))) for dt in offsets]
    neutral = {
        "motionClock": 6.22,
        "opposite": 0,
        "bass": 0,
        "kick": 0,
        "snare": 0,
        "hats": 0,
        "energy": 0,
        "width": 0.47,
        "shape": 0.5,
        "detail": 0.55,
    }
    values = [{pin: round(out[g][i], 6) for pin, g in SPRINGS.items()} for i in sample]
    old = gpu.render(old_shader, [neutral], finish=old_finish)[0]
    new = gpu.render(shader, [{**neutral, **s} for s in values], finish=finish)
    sheet(
        study / "spring.jpg",
        [
            [(old, f"Previous    +{dt:.2f} s") for dt in offsets],
            [(frame, f"Revised    +{dt:.2f} s") for dt, frame in zip(offsets, new)],
        ],
    )
    change = abs(new.astype(np.int16) - new[0]).mean(axis=(1, 2, 3))
    if max(change[:4]) < 1 or change[-1] >= max(change[1:4]) * 0.4:
        raise RuntimeError(f"Frozen-clock response or settling failed: {change.tolist()}")
    return {
        "seconds_after_impulse": offsets,
        "signed_pins": values,
        "rgb_difference_from_rest": change.round(3).tolist(),
    }


def audio_and_inputs(cue):
    _, track, seek = next(row for row in CUES if row[0] == cue)
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            str(seek - WARMUP),
            "-i",
            str(MUSIC / track),
            "-t",
            str(WARMUP + SECONDS + 0.1),
            "-vn",
            "-ac",
            "2",
            "-ar",
            str(RATE),
            "-f",
            "f32le",
            "-",
        ]
    )
    pcm = np.frombuffer(data, dtype="<f4").reshape(-1, 2)
    meter = StereoMeter()
    features = np.array([meter.measure(pcm[i : i + HOP]) for i in range(0, len(pcm) - HOP + 1, HOP)])
    time = np.arange(len(features)) * HOP / RATE
    raw = {name: list(zip(time, features[:, i])) for i, name in enumerate(NAMES)}
    raw["CCChapter"] = [(0, 0 if cue == "Starter" else 1)]
    if cue == "Release":
        # Surface, dive, then remain with the swimming bells for the last two seconds.
        x = np.clip((time - WARMUP - 0.5) / 3.4, 0, 1)
        raw["CCOpposite"] = list(zip(time, x * x * (3 - 2 * x)))
    return pcm[WARMUP * RATE : (WARMUP + SECONDS) * RATE], raw, {"track": track, "seek_sec": seek}


def uniforms(project, raw, pins):
    raw = dict(raw)
    program = project_program(raw, project)
    keep = set(pins.values()) | set(FINISH.values()) | {"BeatSeconds", "AudioLocked"}
    out, _ = simulate(program, raw, MODEL_HZ, keep)
    ids = np.rint((WARMUP + np.arange(FPS * SECONDS) / FPS) * MODEL_HZ).astype(int)

    def samples(mapping):
        return [{pin: float(out[name][i]) for pin, name in mapping.items()} for i in ids]

    rate = round(60 / float(np.median(np.asarray(out["BeatSeconds"])[ids])), 2)
    return samples(pins), samples(FINISH), rate


def film_layer(gpu, output, shader, keys, finish, stage):
    command = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-video_size",
        f"{SIZE[0]}x{SIZE[1]}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-vf",
        "vflip",
        "-an",
        "-c:v",
        "libx264rgb",
        "-pix_fmt",
        "rgb24",
        "-crf",
        "0",
        "-preset",
        "ultrafast",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as child:
        try:
            gpu.write_rgba(shader, keys, size=SIZE, finish=finish, finish_values=stage, output=child.stdin)
        finally:
            child.stdin.close()
        if child.wait():
            raise RuntimeError(f"Failed to encode {output.name}")


def strip(path, labels):
    w = SIZE[0]
    canvas = Image.new("RGB", (w * 2, 40), "#111310")
    draw = ImageDraw.Draw(canvas)
    for i, text in enumerate(labels):
        draw.text((w * i + 17, 7), text, fill="#ecebe6", font=ImageFont.load_default(size=20))
    canvas.save(path)


def baseline(temp, path):
    blob = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{BASE}:{path.relative_to(ROOT)}"])
    result = temp / ("before-" + path.name)
    result.write_bytes(blob)
    return result


def sunset_identity(gpu, previous, revised):
    """Compare generator RGB bytes at the surface stop before any finish or video compression."""
    cases = []
    frames = []
    for clock in (0.0, 4.25, 7.6):
        for active in (False, True):
            state = controls(clock, 0) if active else {"motionClock": clock, "opposite": 0}
            if active:
                state.update(bodyHue=0.12, accentHue=0.24)
            cases.append({"clock": clock, "controls": "audio fixture + hue" if active else "ISF defaults"})
            frames.append(state)
    before = gpu.render(previous, frames)
    after = gpu.render(revised, frames)
    for case, a, b in zip(cases, before, after):
        case["changed_rgb_bytes"] = int(np.count_nonzero(a != b))
        if case["changed_rgb_bytes"]:
            raise RuntimeError(f"The sunset changed: {case}")
    return {"size": [480, 270], "opposite": 0, "finish": None, "cases": cases}


def compare(study, output):
    study.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    sh = EDITION / "shaders"
    finish = sh / "OrchardStage.fs"
    frames = [0, round(0.75 * FPS), round(1.5 * FPS), round(2.7 * FPS), round(5.75 * FPS)]
    report = {
        "baseline": BASE,
        "render": "offscreen",
        "seconds_per_chapter": SECONDS,
        "fps": FPS,
        "chapters": {},
    }
    with tempfile.TemporaryDirectory(dir=output.parent) as folder, OffscreenRenderer(accelerated=True) as gpu:
        temp = Path(folder)
        old_project = baseline(temp, PROJECT)
        old_finish = baseline(temp, finish)
        old_open = baseline(temp, sh / "HeliconiaCut.fs")
        old_water = baseline(temp, ROOT / "magic/showcase/shaders/ReleaseTides.fs")
        report["sunset_equality"] = sunset_identity(gpu, old_water, sh / "PelagicTides.fs")
        report["spring"] = controlled_kick(gpu, study, sh / "HeliconiaCut.fs", finish, old_open, old_finish)
        print(study / "spring.jpg", flush=True)
        tracks, images = [], []
        for cue, current, previous in [
            ("Starter", sh / "HeliconiaCut.fs", old_open),
            ("Release", sh / "PelagicTides.fs", old_water),
        ]:
            audio, raw, stats = audio_and_inputs(cue)
            tracks.append(audio)
            title = "Heliconia" if cue == "Starter" else "Underwater descent"
            newer = {**FAMILY, **SPRINGS} if cue == "Starter" else FAMILY
            old_keys, old_stage, old_bpm = uniforms(old_project, raw, FAMILY)
            keys, stage, bpm = uniforms(PROJECT, raw, newer)
            # Values on shared controls must match before attributing differences to the art.
            for name in FAMILY:
                if not np.allclose([f[name] for f in keys], [f[name] for f in old_keys], atol=1e-8, rtol=0):
                    raise RuntimeError(f"Controller or detector disagreement on {cue} / {name}")
            if stage != old_stage:
                raise RuntimeError("Stage controls changed between the two renders")
            if cue == "Release":
                bells = [{**keys[i], "opposite": 1} for i in frames]
                shots = gpu.render(current, bells, finish=finish, finish_values=[stage[i] for i in frames])
                sheet(
                    study / "jelly.jpg",
                    [[(im, f"Night Bloom    {i / FPS:.2f} s") for im, i in zip(shots, frames)]],
                )
                print(study / "jelly.jpg", flush=True)
            pair = []
            for source, control, post, post_values, version in [
                (previous, old_keys, old_finish, old_stage, "Previous"),
                (current, keys, finish, stage, "Revised"),
            ]:
                shots = gpu.render(
                    source,
                    [control[i] for i in frames],
                    finish=post,
                    finish_values=[post_values[i] for i in frames],
                )
                pair.append([(im, f"{version}    {i / FPS:.2f} s") for im, i in zip(shots, frames)])
                film_layer(gpu, temp / f"{cue}-{version}.mkv", source, control, post, post_values)
            sheet(study / (cue.lower() + ".jpg"), pair)
            images.extend(pair)
            strip(temp / (cue + ".png"), [f"Previous   /   {title}", f"Revised   /   {title}"])
            report["chapters"][cue] = {
                **stats,
                "baseline_bpm": old_bpm,
                "revised_bpm": bpm,
                "baseline_shader_sha256": hashlib.sha256(previous.read_bytes()).hexdigest(),
                "revised_shader_sha256": hashlib.sha256(current.read_bytes()).hexdigest(),
            }
        sheet(study / "comparison.jpg", images)
        pcm = np.concatenate(tracks)
        with wave.open(str(temp / "songs.wav"), "wb") as wav:
            wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(np.rint(np.clip(pcm, -1, 1) * 32767).astype("<i2").tobytes())
        command = ["ffmpeg", "-nostdin", "-v", "error"]
        for cue in ("Starter", "Release"):
            command += [
                "-i",
                str(temp / f"{cue}-Previous.mkv"),
                "-i",
                str(temp / f"{cue}-Revised.mkv"),
                "-loop",
                "1",
                "-framerate",
                str(FPS),
                "-i",
                str(temp / (cue + ".png")),
            ]
        # The lossless Matroska intermediates have millisecond packet time bases.
        # Normalize before stacking the PNG strip (24 Hz), keeping exactly one film
        # frame per input frame on both sides of the scene change.
        normalize = f"fps={FPS},trim=end_frame={FPS * SECONDS},setpts=N/({FPS}*TB)"
        filters = (
            f"[0:v]{normalize}[ol];[1:v]{normalize}[or];[ol][or]hstack[op];"
            f"[op][2:v]vstack=shortest=1[a];[3:v]{normalize}[wl];[4:v]{normalize}[wr];"
            "[wl][wr]hstack[wat];[wat][5:v]vstack=shortest=1[b];[a][b]concat=n=2:v=1:a=0[v]"
        )
        subprocess.run(
            command
            + [
                "-i",
                str(temp / "songs.wav"),
                "-filter_complex",
                filters,
                "-map",
                "[v]",
                "-map",
                "6:a",
                "-c:v",
                "libx264",
                "-crf",
                "17",
                "-preset",
                "fast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-r",
                str(FPS),
                "-t",
                str(2 * SECONDS),
                "-movflags",
                "+faststart",
                str(temp / "final.mp4"),
            ],
            check=True,
        )
        report.update(
            check_picture_and_sound(temp / "final.mp4", pcm, [(0, "Stayin Alive"), (SECONDS, "Renaissance")])
        )
        streams = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(temp / "final.mp4")]
            )
        )["streams"]
        video = next(s for s in streams if s["codec_type"] == "video")
        sound = next(s for s in streams if s["codec_type"] == "audio")
        if (
            int(video["nb_frames"]) != FPS * SECONDS * 2
            or abs(float(video["duration"]) - float(sound["duration"])) > 0.005
        ):
            raise RuntimeError(
                f"Encoded lengths differ: {video['nb_frames']} frames / {video['duration']} s video / {sound['duration']} s audio"
            )
        report["renderer"] = gpu.renderer_name
        report["encoded_size"] = [video["width"], video["height"]]
        os.replace(temp / "final.mp4", output)
    (study / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(output, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    compare(args.study, args.out)
