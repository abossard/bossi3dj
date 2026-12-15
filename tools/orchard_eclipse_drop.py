"""Hold the Destroyer's eclipse across the breakdown in Goliath and release SOLO on the returning low end.

    .venv/bin/python tools/orchard_eclipse_drop.py --analyze
    .venv/bin/python tools/orchard_eclipse_drop.py --film PROBE.magic [--midi-pipe PATH]

The optional FIFO accepts 'note 27 127' and 'note 27 0' for a CoreMIDI sender.
Without it, the rehearsal drives the same named press/release through probe OSC.
The capture and source-audio copies share the measured sample-zero DAC timestamp.
"""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import subprocess
import tempfile
import time
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from orchard_art_review import OffscreenRenderer
from orchard_dune_long_take import capture, encoded_video_hash, frame_timing, media_info
from orchard_echo_comparison import FF
from orchard_eclipse_review import BASE, EDITION, EclipseDesk, LENS, TRACK
from orchard_space_rehearsal import FPS, RATE, score_pcm
from showcase_rehearsal import MUSIC, recording_metrics, send, sync_stereo
import magicproj


TITLE = "Destroyer eclipse drop"
SEEK, DURATION, BPM = 208, 38, 126
TRACK = (TRACK[0], TRACK[1], SEEK)
BUTTON = "HoldTotality"
MESSAGES = {"press": 127, "release": 0}
SHIP_SPEED = 0.51
CONJUNCTION = 44.0


def analyze(library):
    """Scan the full recording for the strongest sustained eight-bar low-band return after eight quiet bars."""
    sr, hop = 4000, 20
    raw = subprocess.check_output(
        FF
        + [
            "-i",
            str(library / TRACK[1]),
            "-vn",
            "-af",
            "highpass=f=28,lowpass=f=100",
            "-ac",
            "1",
            "-ar",
            str(sr),
            "-f",
            "f32le",
            "-",
        ]
    )
    waveform = np.frombuffer(raw, "<f4")
    envelope = np.sqrt(
        (waveform[: len(waveform) // hop * hop].reshape(-1, hop) ** 2).mean(axis=1)
    )
    hz = sr / hop
    beat = 60 / BPM
    window = round(32 * beat * hz)
    arrivals = np.flatnonzero((envelope[1:] >= 0.13) & (envelope[:-1] < 0.13)) + 1
    candidates = []
    for i in arrivals:
        if (
            i < window
            or i + window >= len(envelope)
            or np.max(envelope[i - round(hz * 0.65) : i - 2]) > 0.12
        ):
            continue
        before = np.array_split(envelope[i - window : i], 8)
        after = np.array_split(envelope[i : i + window], 8)
        levels = [float(np.mean(bar)) for bar in after]
        previous = [float(np.mean(bar)) for bar in before]
        if min(levels) < 0.15 or max(previous) > 0.12:
            continue
        gain = float(np.mean(levels) / max(0.001, np.mean(previous)))
        loud_beats = sum(
            float(np.max(block)) > 0.23
            for block in np.array_split(envelope[i : i + window], 32)
        )
        if loud_beats == 32:
            candidates.append((gain, i, previous, levels))
    if not candidates:
        raise ValueError("No clean, sustained breakdown return in the full track")
    gain, i, before, after = max(candidates)
    hit = (i + 0.5) / hz
    first = hit - SEEK
    if not 12 < first < DURATION - 10:
        raise ValueError(
            f"The strongest qualifying attack at {hit:.3f}s no longer fits the authored excerpt"
        )
    prompt = first - 24 * beat
    result = {
        "file": TRACK[1],
        "decoded_seconds": round(len(waveform) / sr, 3),
        "bpm": BPM,
        "analysis": "First 5ms low-band RMS bin crossing 0.13 after a quiet 0.65s; bin-center time. Strongest qualifying 8-bar before/after mean ratio. FFmpeg 28Hz high-pass and 100Hz low-pass.",
        "all_candidates": [
            {"attack_sec": round((v[1] + 0.5) / hz, 4), "gain": round(v[0], 3)}
            for v in sorted(candidates, reverse=True)
        ],
        "source_onset_sec": round(hit, 4),
        "bin_seconds": 1 / hz,
        "eight_bars_before": np.round(before, 4).tolist(),
        "eight_bars_after": np.round(after, 4).tolist(),
        "low_band_gain": round(gain, 3),
        "strong_beats_after": 32,
        "excerpt_start": SEEK,
        "excerpt_duration": DURATION,
        "press_audio_sec": round(prompt, 5),
        "release_audio_sec": round(first, 5),
        "hold_beats": 24,
    }
    return result, envelope[round(SEEK * hz) : round((SEEK + DURATION) * hz)]


@contextmanager
def midi_output(path):
    if path is None:
        yield None
        return
    if not stat.S_ISFIFO(path.stat().st_mode):
        raise ValueError(
            f"--midi-pipe expects an existing named pipe with a CoreMIDI reader: {path}"
        )
    fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "w", buffering=1) as target:
        yield target


class Performance:
    def __init__(self, plan, pipe):
        self.plan = plan
        self.pipe = pipe
        self.events = []
        self.down = False

    def button(self, udp, value):
        if self.pipe is None:
            send(udp, **{"pad/" + BUTTON: value / 127})
        else:
            self.pipe.write(f"note 27 {value}\n")
            self.pipe.flush()
        self.down = value > 0

    def play(self, udp, audio_start):
        for label in list(MESSAGES)[len(self.events) :]:
            target = self.plan[label + "_audio_sec"]
            if time.monotonic() < audio_start + target:
                break
            self.button(udp, MESSAGES[label])
            actual = time.monotonic() - audio_start
            self.events.append(
                {
                    "button": label,
                    "value": MESSAGES[label],
                    "target_audio_sec": target,
                    "target_audio_sample": round(target * RATE),
                    "sent_audio_sec": round(actual, 6),
                    "dispatch_error_ms": round((actual - target) * 1000, 3),
                }
            )

    def cleanup(self):
        if self.down:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
                self.button(udp, 0)


def preroll(desk, press):
    """Measure this probe's uncapped real-time travel, then stage the sun just before natural contact."""
    send(desk.udp, MotionSpeed=SHIP_SPEED)
    desk.wait(0.35)
    first = desk.last.get("WorldClockA")
    wall = time.monotonic()
    desk.wait(1.25)
    last = desk.last.get("WorldClockA")
    if first is None or last is None or last <= first:
        raise RuntimeError(
            "Cannot measure the advancing ship clock for the solar approach"
        )
    measured = (last - first) / (time.monotonic() - wall)
    target = float(np.clip(CONJUNCTION - press * measured, 31.3, 32.4))
    if last > target + 0.4:
        send(desk.udp, MotionSpeed=0)
        raise RuntimeError(
            f"This probe has already passed pre-roll travel {target:.2f}; reload the fresh probe before playback"
        )
    send(desk.udp, MotionSpeed=0.87)
    deadline = time.monotonic() + 32
    speed = 0.87
    while time.monotonic() < deadline:
        desk.wait(0.014)
        travel = desk.last["WorldClockA"]
        if speed != SHIP_SPEED and travel > target - 2.0:
            speed = SHIP_SPEED
            send(desk.udp, MotionSpeed=speed)
        if travel >= target - 0.10:
            break
    send(desk.udp, MotionSpeed=0)
    desk.wait(0.28)
    settled = desk.last["WorldClockA"]
    if abs(settled - target) > 0.65:
        raise RuntimeError(
            f"Ship clock failed to settle at the start mark: {settled:.3f} vs {target:.3f}"
        )
    return {
        "natural_conjunction": CONJUNCTION,
        "measured_travel_per_second": round(measured, 4),
        "target_initial_travel": round(target, 4),
        "settled_initial_travel": round(settled, 4),
    }


def identity(project, pipe):
    data = project.read_bytes()
    root = magicproj.parse(data)
    binding = magicproj.find_global(root, BUTTON)
    button = magicproj.describe_source(binding, root)
    if pipe:
        if not button.startswith("midi:") or not button.lower().endswith(
            "note velocity:27"
        ):
            raise ValueError(
                f"Expected the probe's SOLO note 27 MIDI mapping; found {button}"
            )
        layer = next(
            n for n in root.iter("Layer") if n.get("id") == binding.get("layerID")
        )
        track = next(
            n for n in root.iter("Track") if n.get("id") == layer.get("trackID")
        )
        if track.get("channel") != "1":
            raise ValueError(
                f"Expected MIDI channel 1 for SOLO; found {track.get('channel')}"
            )
    elif "/orchard/pad/HoldTotality" not in button:
        raise ValueError(f"Expected the probe's HoldTotality OSC input; found {button}")
    name = root.get("videoSharingName", "")
    if "Rehearsal" not in name and "Eclipse" not in name:
        raise ValueError(f"Unexpected rehearsal Syphon server {name}")
    scene = magicproj.find_scene(root, "Destroyer Passage")
    generators = [
        n for n in magicproj.scene_nodes(scene) if n.get("pluginName") == LENS.stem
    ]
    if not generators or any(
        (project.parent / Path(n.get("isfFilename"))).resolve() != LENS.resolve()
        or magicproj.describe_source(magicproj.param(n, "EclipsePhase"), root)
        != "global:EclipseEffectivePhase"
        for n in generators
    ):
        raise ValueError("Destroyer is not using the probe's effective eclipse phase")
    return {
        "probe": str(project.resolve()),
        "probe_sha256": hashlib.sha256(data).hexdigest(),
        "shader_sha256": hashlib.sha256(LENS.read_bytes()).hexdigest(),
        "button_binding": button,
        "server": name,
        "input_track": track.get("name") if pipe else None,
    }


def film(args, plan):
    out = args.out
    local = args.local_audio / (TITLE + " with music.mp4")
    local.parent.mkdir(parents=True, exist_ok=True)
    original = identity(args.film, args.midi_pipe)
    with (
        tempfile.TemporaryDirectory(prefix="orchard-eclipse-drop-") as tmp,
        midi_output(args.midi_pipe) as pipe,
    ):
        folder = Path(tmp)
        performer = Performance(plan, pipe)
        approach = {}

        class DropDesk(EclipseDesk):
            meters = (
                *EclipseDesk.meters,
                BUTTON,
                "EclipseEffectivePhase",
                "TravelClock",
                "WorldSeed",
                "WorldSeedA",
            )

            def prepare(self):
                performer.button(self.udp, 0)
                # Check both host-observed edges on a different route before
                # staging the eclipse, so preflight cannot latch its egress.
                send(self.udp, Chapter=1 / 3, MotionSpeed=0)
                self.wait(1.1)
                for value in (127, 0):
                    performer.button(self.udp, value)
                    self.wait(0.45)
                    if self.last.get(BUTTON, -1) != (1 if value else 0):
                        performer.button(self.udp, 0)
                        raise RuntimeError(
                            f"Magic did not report the MIDI preflight edge {value}"
                        )
                super().prepare()
                approach.update(preroll(self, plan["press_audio_sec"]))

        pcm = score_pcm(folder, args.music, DURATION, (TRACK,), 1)
        video = folder / "take.mp4"
        try:
            start, dac, stats, trace, ranges = capture(
                pcm,
                folder,
                video,
                original["server"],
                desk_type=DropDesk,
                seconds=DURATION,
                speed=SHIP_SPEED,
                on_audio=performer.play,
                trace_interval=0.012,
            )
        finally:
            performer.cleanup()
        original["unchanged_during_capture"] = original == identity(
            args.film, args.midi_pipe
        )
        with wave.open(str(folder / "heard.wav"), "wb") as w:
            w.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            w.writeframes(sync_stereo(pcm.read_bytes(), start, dac, DURATION))
        audio = folder / "sound.mp4"
        subprocess.run(
            FF
            + [
                "-y",
                "-i",
                str(video),
                "-i",
                str(folder / "heard.wav"),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-movflags",
                "+faststart",
                str(audio),
            ],
            check=True,
        )
        shutil.move(video, out / (TITLE + ".mp4"))
        shutil.move(audio, local)
        events = performer.events
        for event in events:
            event["sent_video_sec"] = round(event["sent_audio_sec"] + dac - start, 6)
        report = {
            "project": original,
            "music": plan,
            "transport": "CoreMIDI FIFO" if pipe else "OSC named rehearsal pad",
            "midi_note_on_channel_1": 27 if pipe else None,
            "source_pcm_sha256": hashlib.sha256(pcm.read_bytes()).hexdigest(),
            "audio_start_minus_capture_ms": round((dac - start) * 1000, 3),
            "events": events,
            "preroll": approach,
            "syphon": stats,
            "ranges": ranges,
            "trace": trace,
        }
        (out / (TITLE + ".json")).write_text(
            json.dumps(report, separators=(",", ":")) + "\n"
        )


def extract(video, indices):
    width, height = 480, 270
    wanted = set(indices)
    images = {}
    cmd = FF + [
        "-i",
        str(video),
        "-an",
        "-vf",
        "scale=480:270:flags=area",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for i in range(DURATION * FPS):
            raw = proc.stdout.read(width * height * 3)
            if len(raw) != width * height * 3:
                raise RuntimeError(f"Recording ended at frame {i}")
            if i in wanted:
                images[i] = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
        if proc.stdout.read(1) or proc.wait():
            raise RuntimeError("Recording duration or frame decode failed")
    return images


def contact_sheet(dest, tiles, envelope, press, release, offset):
    sheet = Image.new("RGB", (1440, 3 * 308 + 124), "#12151b")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=17)
    for i, (t, caption, img) in enumerate(tiles):
        x, y = (i % 3) * 480, (i // 3) * 308
        sheet.paste(Image.fromarray(img), (x, y))
        draw.text(
            (x + 12, y + 279), f"{t:05.2f} s   {caption}", font=font, fill="#f0ece4"
        )
    baseline = sheet.height - 32
    peak = max(0.01, float(np.max(envelope)))
    for x, part in enumerate(np.array_split(envelope, 1408)):
        px = x + 16
        h = round(64 * np.max(part) / peak)
        draw.line((px, baseline, px, baseline - h), fill="#93b4bd")
    for t, label, tint in (
        (press, "SOLO down", "#d9a869"),
        (release, "SOLO up / bass returns", "#f17651"),
    ):
        x = 16 + round((t - offset) * 1408 / DURATION)
        draw.line((x, baseline - 78, x, baseline + 3), fill=tint, width=2)
        draw.text((x + 6, baseline + 5), label, fill=tint, font=font)
    draw.text(
        (16, 3 * 308 + 3),
        "Goliath  /  low-frequency envelope",
        fill="#e8e2d5",
        font=font,
    )
    sheet.save(dest, quality=94)


def compare_heard_score(movie, library, fingerprint):
    """Correlate the AAC with the exact auditioned PCM, including MP3 decoder priming."""
    with tempfile.TemporaryDirectory() as folder:
        original = score_pcm(Path(folder), library, DURATION, (TRACK,), 1).read_bytes()
    if hashlib.sha256(original).hexdigest() != fingerprint:
        raise ValueError("Music source no longer matches the PCM sent to the DAC")
    heard = subprocess.check_output(
        FF + ["-i", str(movie), "-vn", "-ar", str(RATE), "-ac", "2", "-f", "f32le", "-"]
    )

    # Comparing band-limited block averages at 6 kHz resolves alignment to
    # 0.17 ms. Decode the AAC continuously so its negative priming packet is kept.
    def mono(audio):
        stereo = np.frombuffer(audio, "<f4").reshape(-1, 2)
        return (
            stereo[: len(stereo) // 8 * 8]
            .reshape(-1, 8, 2)
            .mean(axis=(1, 2), dtype=float)
        )

    source, film = mono(original), mono(heard)
    hz = RATE // 8
    result = []
    for seconds in (1.25, DURATION / 2, DURATION - 1.25):
        begin = round(seconds * hz)
        clip = film[begin : begin + hz // 2]
        margin = hz // 5
        search = source[begin - margin : begin + len(clip) + margin]
        dots = np.correlate(search, clip, mode="valid")
        sums = np.r_[0, np.cumsum(search**2)]
        norm = np.linalg.norm(clip) * np.sqrt(
            np.maximum(1e-12, sums[len(clip) :] - sums[: -len(clip)])
        )
        score = dots / np.maximum(norm, 1e-12)
        i = int(np.argmax(score))
        # One coarse bin still spans eight source samples. Refine against
        # both channels at the native rate, particularly for airy breakdowns.
        reference = np.frombuffer(original, "<f4").reshape(-1, 2)
        recording = np.frombuffer(heard, "<f4").reshape(-1, 2)
        at = round(seconds * RATE)
        clip_stereo = recording[at : at + RATE // 2].astype(float)
        best_score, lag = -1.0, 0
        for shift in range((i - margin) * 8 - 8, (i - margin) * 8 + 9):
            ref = reference[at + shift : at + shift + len(clip_stereo)].astype(float)
            similarity = float(
                (ref * clip_stereo).sum()
                / np.sqrt((ref * ref).sum() * (clip_stereo * clip_stereo).sum())
            )
            if similarity > best_score:
                best_score, lag = similarity, shift
        result.append(
            dict(
                at_sec=seconds,
                source_minus_video_ms=round(lag / RATE * 1000, 2),
                correlation=round(best_score, 5),
            )
        )
    return result


def audit(args, envelope):
    out = args.out
    path = out / (TITLE + ".json")
    r = json.loads(path.read_text())
    movie = out / (TITLE + ".mp4")
    local = args.local_audio / (TITLE + " with music.mp4")
    if r["project"]["shader_sha256"] != hashlib.sha256(LENS.read_bytes()).hexdigest():
        raise ValueError(
            "The installed lens differs from the recorded shader; the solar masks would be invalid"
        )
    plan = r["music"]
    offset = r["audio_start_minus_capture_ms"] / 1000
    press, release = [plan[k + "_audio_sec"] + offset for k in MESSAGES]
    trace = r["trace"]
    valid = [p for p in trace if "WorldClockA" in p and "EclipseEffectivePhase" in p]
    if not valid:
        raise ValueError(
            "The probe did not report both ship travel and actual rendered eclipse phase"
        )

    def idx(t):
        return min(DURATION * FPS - 1, max(0, round(t * FPS)))

    def nearest(t):
        return min(valid, key=lambda p: abs(p["sec"] - t))

    keyframes = [
        (2.0, "Approach"),
        (press - 0.25, "Before SOLO"),
        (press + 2.0, "SOLO held"),
        (press + 4.5, "Held / ship travelling"),
        (release - 0.40, "Last held beat"),
        (release + 0.04, "SOLO released"),
        (release + 0.25, "Egress"),
        (release + 0.65, "Returning light"),
        (release + 3.2, "After the drop"),
    ]
    held_secs = (press + 2.0, press + 4.5, release - 2, release - 0.40)
    frames = sorted(
        {idx(t) for t, _ in keyframes}
        | {idx(t) for t in held_secs}
        | {idx(press)}
        | set(range(idx(release - 0.35), idx(release + 1.85) + 1))
    )
    pictures = extract(movie, frames)
    poses = []
    for i in frames:
        row = nearest(i / FPS)
        poses.append(
            {
                **BASE,
                "motionClock": row["WorldClockA"],
                "eclipsePhase": row["EclipseEffectivePhase"],
                "bass": row.get("BassDrive", 0),
                "kick": row.get("KickDrive", 0),
                "worldSeed": row.get("WorldSeedA", 0.37),
                "depthView": 2,
            }
        )
    contacts = {idx(t) for t in held_secs}
    aux_indices = [
        j for j, i in enumerate(frames) if i in contacts or i == idx(release + 3.2)
    ]
    extra = [dict(poses[j], depthView=view) for j in aux_indices for view in (3, 4)]
    with OffscreenRenderer(accelerated=True) as gpu:
        contact_pose = poses[frames.index(idx(press))]
        all_masks = gpu.render(
            LENS,
            [
                *poses,
                *extra,
                dict(contact_pose, eclipsePhase=-1.0),
                dict(contact_pose, eclipsePhase=0.5),
            ],
            size=(480, 270),
        )
    masks = all_masks[: len(poses)]
    surface_masks = {
        frames[j]: pair
        for j, pair in zip(
            aux_indices, all_masks[len(poses) : -2].reshape(-1, 2, 270, 480, 3)
        )
    }
    contact_exposure = [
        round(float(m[:, :, 1].sum() / max(1, m[:, :, 2].sum())), 5)
        for m in all_masks[-2:]
    ]
    yy, xx = np.mgrid[:270, :480]
    readings = []
    for i, mask in zip(frames, masks):
        hull, _, sun = mask.transpose(2, 0, 1)
        core = (sun > 240) & (hull < 127)
        y, x = np.where(sun > 127)
        if not len(x) or core.sum() < 20:
            raise RuntimeError(
                f"Solar disc missing in the diagnostic mask at frame {i}"
            )
        radial = np.hypot(
            (xx - x.mean()) / max(1, np.ptp(x) * 0.5),
            (yy - y.mean()) / max(1, np.ptp(y) * 0.5),
        )
        luma = pictures[i] @ np.array([0.2126, 0.7152, 0.0722])
        ring = (radial > 1.10) & (radial < 1.70) & (hull < 127)
        sky = (radial > 2.1) & (radial < 2.8) & (hull < 127)
        hull_x = np.where(hull > 127)[1]
        reading = {
            "frame": i,
            "sec": round(i / FPS, 4),
            "solar_median": round(float(np.median(luma[core])), 2),
            "solar_lit_fraction": round(float((luma[core] > 100).mean()), 4),
            "ring_p75": round(float(np.percentile(luma[ring], 75)), 2),
            "sky_p75": round(float(np.percentile(luma[sky], 75)), 2),
            "hull_x": round(float(np.mean(hull_x)), 2) if len(hull_x) else None,
            "travel": nearest(i / FPS)["WorldClockA"],
            "phase": nearest(i / FPS)["EclipseEffectivePhase"],
        }
        if i in surface_masks:
            land, corona = surface_masks[i]
            shade = (land[:, :, 1] > 240) & (land[:, :, 0] > 216)
            lit = (land[:, :, 1] > 240) & (land[:, :, 0] < 32)
            streamer = (corona[:, :, 1] > 32) & (hull < 127)
            reading["visible_planet_shadow_pixels"] = int(shade.sum())
            reading["registered_planet_shadow_median"] = (
                round(float(np.median(luma[shade])), 2) if shade.any() else None
            )
            reading["registered_open_planet_median"] = (
                round(float(np.median(luma[lit])), 2) if lit.any() else None
            )
            reading["visible_streamer_pixels"] = int(streamer.sum())
            reading["registered_streamer_median"] = (
                round(float(np.median(luma[streamer])), 2) if streamer.any() else None
            )
        readings.append(reading)
    contact_sheet(
        out / (TITLE + ".jpg"),
        [(idx(t) / FPS, label, pictures[idx(t)]) for t, label in keyframes],
        envelope,
        press,
        release,
        offset,
    )
    eclipse = [v for v in readings if v["frame"] in [idx(t) for t in held_secs]]
    baseline = max(v["solar_lit_fraction"] for v in eclipse)
    appearance = next(
        (
            p["sec"]
            for p in readings
            if p["sec"] >= release and p["solar_lit_fraction"] > baseline + 0.035
        ),
        None,
    )
    first_up = next(
        (
            p["sec"]
            for p in valid
            if p["sec"] >= release - 0.03 and p.get(BUTTON, -1) == 0
        ),
        None,
    )
    first_phase = next(
        (
            p["sec"]
            for p in valid
            if p["sec"] >= release - 0.03 and p["EclipseEffectivePhase"] > 0.505
        ),
        None,
    )
    held = [p for p in valid if press + 2.0 <= p["sec"] < release - 0.08]
    clocks = [p["WorldClockA"] for p in held]

    def travel_rate(begin, end):
        window = [p for p in valid if begin <= p["sec"] <= end]
        if len(window) < 2:
            return 0.0
        return round(
            (window[-1]["WorldClockA"] - window[0]["WorldClockA"])
            / (window[-1]["sec"] - window[0]["sec"]),
            4,
        )

    contact_travel = nearest(press)["WorldClockA"]
    rates = [
        travel_rate(press - 0.9, press - 0.15),
        travel_rate(press + 0.15, press + 0.90),
    ]

    def delay(t):
        return None if t is None else round((t - release) * 1000, 2)

    sync = compare_heard_score(local, args.music, r["source_pcm_sha256"])
    # Independently locate the same attack in the muxed AAC, tightly around
    # the predicted timestamp to avoid mistaking the following beat for the cue.
    decoded = subprocess.check_output(
        FF
        + [
            "-i",
            str(local),
            "-vn",
            "-af",
            "highpass=f=28,lowpass=f=100",
            "-ac",
            "1",
            "-ar",
            "4000",
            "-f",
            "f32le",
            "-",
        ]
    )
    mono = np.frombuffer(decoded, "<f4")
    attack_bins = np.sqrt(
        (mono[: len(mono) // 20 * 20].reshape(-1, 20) ** 2).mean(axis=1)
    )
    first_bin = round((release - 0.10) * 200)
    onsets = np.flatnonzero(
        attack_bins[first_bin : round((release + 0.10) * 200)] >= 0.13
    )
    heard = (first_bin + onsets[0] + 0.5) / 200 if len(onsets) else None
    motion = recording_metrics(movie, FPS)
    exposure = max(
        (
            p["solar_median"]
            for p in readings
            if release + 0.4 <= p["sec"] <= release + 3.3
        ),
        default=0,
    )
    stats = r["syphon"]
    checks = {
        "shared_clock_music": all(
            p["correlation"] > 0.88
            and abs(p["source_minus_video_ms"] + r["audio_start_minus_capture_ms"]) < 30
            for p in sync
        ),
        "heard_attack_on_the_cue": heard is not None and abs(heard - release) < 0.025,
        "two_note_edges_on_score": len(r["events"]) == 2
        and max(abs(p["dispatch_error_ms"]) for p in r["events"]) < 35,
        "natural_conjunction_acquired": abs(contact_travel - CONJUNCTION) < 3
        and contact_exposure[0] < 0.075
        and contact_exposure[1] < 0.008,
        "forward_transport_at_contact": min(rates) > 0.25
        and abs(
            nearest(press + 0.16)["WorldClockA"] - nearest(press - 0.16)["WorldClockA"]
        )
        < 1.5,
        "raw_note_held_and_released": bool(held)
        and all(p.get(BUTTON, 0) > 0.5 for p in held)
        and first_up is not None
        and -0.03 < first_up - release < 0.40,
        "actual_phase_stayed_total": bool(held)
        and all(abs(p["EclipseEffectivePhase"] - 0.5) < 0.008 for p in held),
        "ship_moved_through_hold": bool(clocks)
        and max(clocks) - min(clocks) > 2
        and min(np.diff(clocks), default=0) >= -0.002,
        "phase_started_egress": first_phase is not None
        and -0.03 < first_phase - release < 0.45,
        "recorded_shadow_and_egress": max(p["solar_median"] for p in eclipse) < 35
        and exposure > 110
        and appearance is not None,
        "recorded_corona_contrast": all(
            p["visible_streamer_pixels"] > 15
            and p["registered_streamer_median"] > p["sky_p75"] + 4
            for p in eclipse
        ),
        "project_identity_stable": r["project"]["unchanged_during_capture"],
        "real_audio_at_magic": r["ranges"].get("KickDrive", {}).get("max", 0) > 0.08,
        "moving_native_frames": stats.get("source_size") == [1920, 1080]
        and stats["new_frames"] > DURATION * FPS * 0.65
        and motion["longest_static_sec"] < 1,
        "matching_video_copies": encoded_video_hash(movie) == encoded_video_hash(local),
        "wall_clock": frame_timing(local)["maximum_frame_period_error_ms"] < 0.05
        and abs(stats["acquisition_seconds"] - (DURATION - 1 / FPS)) < 0.25,
    }
    checks = {name: bool(value) for name, value in checks.items()}
    r.update(
        checks=checks,
        pixel_samples=readings,
        picture=motion,
        waveform_correlation=sync,
        contact={
            "travel_at_press": contact_travel,
            "travel_per_second_before_after": rates,
            "solar_exposed_fraction_natural_and_held_at_same_travel": contact_exposure,
        },
        audio_drop_video_sec={
            "source_plus_DAC_offset": round(release, 5),
            "observed_AAC_attack": heard,
            "difference_ms": delay(heard),
        },
        delay_from_source_onset_ms={
            "raw_note_up_first_observed": delay(first_up),
            "first_egress_phase_observed": delay(first_phase),
            "first_recorded_frame_gaining_3_5_percent_solar_area": delay(appearance),
        },
        first_open_solar_frame=appearance,
        solar_core_held_median_max=max(p["solar_median"] for p in eclipse),
        bright_egress_median_max=exposure,
        hold_ship_travel=max(clocks) - min(clocks) if clocks else 0,
        sheet=[{"sec": idx(t) / FPS, "label": label} for t, label in keyframes],
        streams=media_info(local),
    )
    path.write_text(json.dumps(r, separators=(",", ":")) + "\n")
    print(
        json.dumps(
            {
                k: r[k]
                for k in (
                    "checks",
                    "delay_from_source_onset_ms",
                    "solar_core_held_median_max",
                    "bright_egress_median_max",
                )
            },
            indent=2,
        )
    )
    if not all(checks.values()):
        raise ValueError(
            "Eclipse drop evidence did not pass all checks: "
            + str([k for k, v in checks.items() if not v])
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument(
        "--analyze",
        action="store_true",
        help="find the structural return in the full track without using Magic",
    )
    modes.add_argument("--film", type=Path, metavar="PROBE.magic")
    modes.add_argument(
        "--review-only",
        action="store_true",
        help="analyze the existing capture without playing any sound",
    )
    parser.add_argument(
        "--midi-pipe",
        type=Path,
        help="named pipe connected to a channel-1 CoreMIDI sender",
    )
    parser.add_argument("--out", type=Path, default=EDITION / "review")
    parser.add_argument(
        "--local-audio",
        type=Path,
        default=EDITION.parent / "review/local" / EDITION.name,
    )
    parser.add_argument("--music", type=Path, default=MUSIC)
    args = parser.parse_args()
    plan, envelope = analyze(args.music)
    if args.analyze:
        print(json.dumps(plan, indent=2))
    else:
        args.out.mkdir(parents=True, exist_ok=True)
        if args.film:
            film(args, plan)
        audit(args, envelope)
