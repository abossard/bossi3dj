"""Review the original pixel act at native resolution or rehearse it through Magic."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import wave

import numpy as np
from PIL import Image

from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import strict
from orchard_dune_long_take import Desk, capture, encoded_video_hash
from orchard_eclipse_review import TRACK
from orchard_instrument_atlas import production_render_hash
from orchard_instrument_rehearsal import open_publisher
from orchard_revision_review import sheet
from orchard_space_rehearsal import FPS, MUSIC, RATE, motion_summary, score_pcm
from showcase_rehearsal import audit_music, send, sync_stereo
import magicproj as mp
import night_orchard as show
import orchard_retro as retro

EDITION = show.EDITION6
OUTPUT = EDITION / "review"
LOCAL = EDITION.parent / "review/local/edition6"
PRODUCTION = EDITION / "Night Orchard VI MIDImix Audio Bridge.magic"
SOURCE = EDITION / "shaders/LanternRun.fs"
STEM = "Lantern Run"
WINDOW = 10
DURATION = 4 * WINDOW
SCORE = (STEM, TRACK[1], 194)
GROUP = len(show.banks_for_edition(6)) - 1
FIRST_ROUTE = 4 * GROUP
SIZE = (320, 180)


def rgb_delta(a, b):
    return np.abs(a.astype(np.int16) - b.astype(np.int16))


def thumbnail(frame):
    return np.asarray(Image.fromarray(frame).resize((480, 270), Image.Resampling.NEAREST))


def native(out):
    strict([SOURCE, EDITION / "shaders/RetroGridFinish.fs"])
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    rows, monotones = [], []
    with OffscreenRenderer(accelerated=True) as gpu:
        for episode, title in enumerate(retro.BANK[1]):
            base = dict(episode=episode, motionClock=12.5, detail=.55, shape=.5)
            states = [base, dict(base, opposite=1), dict(base, leap=.95),
                      dict(base, cameraZoom=.18), dict(base, motionClock=12.5+480),
                      dict(base, kick=.90), dict(base, hats=.90), base,
                      dict(base, motionClock=13.5)]
            images = gpu.render(SOURCE, states, size=SIZE)
            large = gpu.render(SOURCE, [base], size=(960, 540))[0]
            expected = images[0].repeat(3, axis=0).repeat(3, axis=1)
            grid_error = rgb_delta(large, expected)
            light_delta = [rgb_delta(images[0], images[i]).max(axis=2) for i in (5, 6)]
            measures = dict(
                grid_error=int(grid_error.max()),
                held_frame_error=int(rgb_delta(images[0], images[7]).max()),
                loop_error=int(rgb_delta(images[0], images[4]).max()),
                opposite=float(rgb_delta(images[0], images[1]).mean()),
                jump=float(rgb_delta(images[0], images[2]).mean()),
                wide=float(rgb_delta(images[0], images[3]).mean()),
                moved=float(rgb_delta(images[0], images[8]).mean()),
                audio=[int(np.count_nonzero(d > 6)) for d in light_delta],
            )
            checks = dict(
                raster=measures["grid_error"] == 0,
                held=measures["held_frame_error"] == 0,
                loop=measures["loop_error"] == 0,
                distinct=measures["opposite"] > 5.0,
                jump=measures["jump"] > .04,
                reveal=measures["wide"] > 5.0,
                travel=measures["moved"] > 3.0,
                localized_audio=all(6 < v < SIZE[0]*SIZE[1]*.42 for v in measures["audio"]),
                opaque_picture=all(frame.max() > 90 and frame.std() > 13 for frame in images[:4]),
            )
            results[title] = dict(checks=checks, **measures)
            rows.append([(thumbnail(im), f"{title} · {label}")
                         for im, label in zip(images, ("A", "B", "Leap", "Wide"))])
            monochrome = Image.fromarray(images[0]).convert("L").convert("RGB")
            monotones.append((thumbnail(np.asarray(monochrome)), title))
    sheet(out / "Four scenes.jpg", rows)
    sheet(out / "Silhouettes.jpg", [monotones])
    (out / "native.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2), flush=True)
    if not all(all(row["checks"].values()) for row in results.values()):
        raise RuntimeError("See the native scene checks")


class RetroDesk(Desk):
    meters = (
        *retro.METERS, "BankIndex", "RouteIndex", "RouteTarget", "TravelClock", "FaceMix",
        "Vol", "EnergyDrive", "KickDrive", "HatDrive",
    )

    def choose(self, slot, opposite=0.08):
        send(self.udp, Chapter=slot/3, Opposite=opposite, Zoom=.5)
        limit = time.monotonic() + 9
        while time.monotonic() < limit:
            self.wait(.07)
            if abs(self.last.get("RouteIndex", -1)-FIRST_ROUTE-slot) < .001:
                return
        raise RuntimeError(f"Could not reach Lantern Run slot {slot+1}: {self.last}")

    def prepare(self):
        send(self.udp, MotionSpeed=0, React=.90, Structure=.46)
        self.wait(.45)
        send(self.udp, **{"pad/BankLeft": 1})
        self.wait(.26)
        send(self.udp, **{"pad/BankLeft": 0})
        for slot in (*range(4), 0):
            self.choose(slot)
        self.wait(.5)


def conductor(desk_box):
    events = []
    for slot in range(4):
        base = WINDOW * slot
        events.extend(((base, dict(Chapter=slot/3, Opposite=.08, Zoom=.5)),
                       (base+5.25, dict(Opposite=.94))))
    events.extend((
        (32.7075, {"pad/HitSupernova": 1}), (32.88, {"pad/HitSupernova": 0}),
        (36.1, {"pad/HoldFreeze": 1}), (36.85, {"pad/HoldFreeze": 0}),
        (37.7, dict(Zoom=.22)), (39.25, dict(Zoom=.5)),
    ))
    events.sort(key=lambda event: event[0])
    queue = iter(events)
    current = next(queue, None)
    jumped = set()
    release = None

    def conduct(udp, origin):
        nonlocal current, release
        elapsed = time.monotonic()-origin
        while current and current[0] <= elapsed:
            send(udp, **current[1])
            current = next(queue, None)
        if release is not None and elapsed >= release:
            send(udp, **{"pad/HitBlast": 0})
            release = None
        slot = min(3, int(max(0, elapsed)//WINDOW))
        progress = elapsed-slot*WINDOW
        last = desk_box[0].last
        phase = last.get("RetroTokenPhase", -1)
        # Aim slightly ahead of the token using the actual Magic transport.
        if (slot not in jumped and last.get("RouteIndex") == FIRST_ROUTE+slot
                and 1.30 < progress < 4.90 and .29 < phase < .39
                and last.get("RetroLeap", 0) <= 0.001):
            send(udp, **{"pad/HitBlast": 1})
            release = elapsed + .14
            jumped.add(slot)

    return conduct


def shot_frames(movie, offset, trace):
    rows = []
    for slot, title in enumerate(retro.BANK[1]):
        row = []
        begin = slot*WINDOW+offset
        positions = [p for p in trace if begin+1.2 < p["sec"] < begin+5.4]
        apex = max(positions, key=lambda p: p.get("RetroLeap", 0))["sec"] + 1/FPS
        for position, label in ((begin+1.01, "Light"), (apex, "Jump apex"),
                                (begin+7.30, "Shadow"), (begin+8.55, "Travel")):
            rgb = subprocess.check_output([
                "ffmpeg", "-v", "error", "-ss", str(position),
                "-i", str(movie), "-frames:v", "1", "-vf", "scale=480:270:flags=neighbor",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
            ])
            row.append((np.frombuffer(rgb, np.uint8).reshape(270, 480, 3), f"{title} · {label}"))
        rows.append(row)
    return rows


def assess_live(movie, music_copy, stats, trace, ranges, offset):
    cues = {}
    for slot, title in enumerate(retro.BANK[1]):
        begin = slot*WINDOW + offset
        entries = [point for point in trace if begin+.8 <= point["sec"] <= begin+9.80]
        cues[title] = dict(
            route=bool(entries) and all(abs(p["RouteIndex"]-FIRST_ROUTE-slot) < .015 for p in entries),
            pixel_output=all(p.get("RetroMix", 0) >= .999 for p in entries),
            light=min(p.get("FaceMix", 1) for p in entries) < .14,
            shadow=max(p.get("FaceMix", 0) for p in entries) > .86,
            audible=max(p.get("EnergyDrive", 0) for p in entries) > .05,
            leaped=max(p.get("RetroLeap", 0) for p in entries) > .88,
            token=max(p.get("RetroPicked", 0) for p in entries) > .99,
            landed=any(p.get("RetroLeap", 1) < .01 for p in entries if p["sec"] >= begin+5.2),
        )
    anchor = audit_music(music_copy, MUSIC, DURATION, (SCORE,))[STEM]
    hold = [p["TravelClock"] for p in trace if 36.31 <= p["sec"]-offset <= 36.69]
    drop = [p.get("RetroLantern", 0) for p in trace if 32.70 <= p["sec"]-offset <= 33.04]
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(movie), "-vf", "scale=64:36:flags=neighbor",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    motion = motion_summary(np.frombuffer(raw, np.uint8).reshape((-1, 36, 64, 3)))
    checks = dict(
        captured_shape=stats["source_size"] == [960, 540] and stats["frames"] == DURATION*FPS,
        real_capture=abs(stats["acquisition_seconds"]-DURATION)<.25 and stats["buffer_overruns"] == 0,
        fresh_frames=stats["new_frames"] > .92*stats["frames"],
        healthy_audio=0 <= ranges["Vol"]["min"] <= ranges["Vol"]["max"] <= 1
        and all(any(p.get("Vol", 0) > .025 for p in trace if slot*WINDOW <= p["sec"]-offset < (slot+1)*WINDOW)
                for slot in range(len(retro.BANK[1]))),
        synchronized=all(p["correlation"] > .85 and abs(p["source_minus_video_ms"]+offset*1000)<40 for p in anchor),
        still_hold=len(hold) > 3 and max(hold)-min(hold) < .01,
        drop_flash=max(drop, default=0) > .75,
        visible=motion["black_frames"] == 0,
        matched_video=encoded_video_hash(movie) == encoded_video_hash(music_copy),
    )
    return dict(checks=checks, cues=cues, syphon=stats, motion=motion, audio_anchors=anchor,
                audio_minus_video=offset, source_start=SCORE[2], music=SCORE[1], ranges=ranges, trace=trace)


def live(out):
    out.mkdir(parents=True, exist_ok=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    render_sha = production_render_hash(PRODUCTION)
    with tempfile.TemporaryDirectory(prefix="orchard-lantern-") as tmp:
        folder = Path(tmp)
        probe = show.build(edition=6, probe=True, bridge=True)
        server = f"Night Orchard Lantern Run {os.getpid()}"
        probe = mp.set_syphon(probe, True, name=server, size=(960, 540))
        project = folder / "Lantern Run rehearsal.magic"
        issues = mp.check(probe, folder)
        if issues:
            raise ValueError(issues)
        mp.write(project, probe)
        open_publisher(project, server)
        try:
            pcm = score_pcm(folder, MUSIC, DURATION, (SCORE,), 1)
            box = []

            def desk_type(udp):
                box.append(RetroDesk(udp))
                return box[0]

            movie = folder / "program.mp4"
            start, audio_start, stats, trace, ranges = capture(
                pcm, folder, movie, server, desk_type=desk_type, seconds=DURATION, speed=.53,
                trace_interval=.025, on_audio=conductor(box), size=(960, 540), hardware_bitrate="3.5M",
            )
            wavfile = folder / "music.wav"
            with wave.open(str(wavfile), "wb") as wav:
                wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
                wav.writeframes(sync_stereo(pcm.read_bytes(), start, audio_start, DURATION))
            music_copy = folder / "with music.mp4"
            subprocess.run([
                "ffmpeg", "-v", "error", "-y", "-i", str(movie), "-i", str(wavfile),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                "-b:a", "256k", "-movflags", "+faststart", str(music_copy),
            ], check=True)
            report = assess_live(movie, music_copy, stats, trace, ranges, audio_start-start)
            report["render_sha256"] = render_sha
            (out / "live.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps({key: report[key] for key in ("checks", "cues", "syphon")}, indent=2),
                  flush=True)
            if not all(report["checks"].values()) or not all(all(cue.values()) for cue in report["cues"].values()):
                raise RuntimeError("See the Lantern Run rehearsal checks")
            if production_render_hash(PRODUCTION) != render_sha:
                raise RuntimeError("The project changed during the Lantern Run rehearsal")
            sheet(out / "Lantern Run live.jpg", shot_frames(movie, audio_start-start, trace))
            shutil.move(movie, out / f"{STEM}.mp4")
            shutil.move(music_copy, LOCAL / f"{STEM} with music.mp4")
        finally:
            open_publisher(PRODUCTION, mp.read(PRODUCTION).get("videoSharingName"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    (live if args.live else native)(args.out)
