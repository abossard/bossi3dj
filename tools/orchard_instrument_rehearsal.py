"""Perform the complete routed instrument in Magic on one continuous stereo excerpt.

.venv/bin/python tools/orchard_instrument_rehearsal.py
"""

from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import wave

import numpy as np

from orchard_dune_long_take import Desk, capture, encoded_video_hash
from orchard_eclipse_review import EDITION, TRACK
from orchard_instrument_atlas import production_render_hash
from orchard_space_rehearsal import motion_summary, FPS, MUSIC, RATE, score_pcm
from orchard_revision_review import sheet
from showcase_rehearsal import audit_music, send, sync_stereo
import magicproj as mp
import night_orchard as show

OUT = EDITION / "review/instrument"
LOCAL = EDITION.parent / "review/local/edition5"
TITLE = "Play the seven banks"
LENGTH = 6
BANKS = show.banks_for_edition(5)
ROUTES = [
    (i, slot, name)
    for i, (_, names) in enumerate(BANKS)
    for slot, name in enumerate(names)
]
ROUTES.insert(4, (0, 0, "Bathyal Engine"))
DURATION = LENGTH * len(ROUTES)
TAKE = ("Instrument", TRACK[1], 126)
PRODUCTION = EDITION / "Night Orchard V MIDImix Audio Bridge.magic"


class TourDesk(Desk):
    meters = (
        "RouteIndex",
        "RouteTarget",
        "Crossfade",
        "TravelClock",
        "WorldClockA",
        "FaceMix",
        "EncounterMix",
        "ArchivePrintMix",
        "MacroFocus",
        "ImmersionFocus",
        "MaterialPressure",
        "MaterialRelease",
        "EclipseEffectivePhase",
        "HoldTotality",
        "Vol",
        "KickDrive",
        "BassDrive",
        "HatDrive",
        "EnergyDrive",
        "Zoom",
    )

    def settled(self, name, value, timeout=12):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.wait(0.06)
            if abs(self.last.get(name, -99) - value) < 0.001:
                return
        raise RuntimeError(
            f"Warm-up timed out waiting for {name}={value}; received {self.last.get(name)}"
        )

    def next_bank(self):
        send(self.udp, **{"pad/BankRight": 1})
        self.wait(0.24)
        send(self.udp, **{"pad/BankRight": 0})
        self.wait(0.12)

    def warm_slot(self, bank, slot):
        send(self.udp, Chapter=slot / 3, ArchiveMix=0, Structure=0.46, Opposite=0.08)
        self.settled("RouteTarget", 4 * bank + slot)
        self.settled("RouteIndex", 4 * bank + slot)
        self.wait(0.22)
        side = self.last.get("Crossfade")
        if side is None or min(abs(side), abs(1 - side)) > 0.001:
            raise RuntimeError(
                f"Route {4 * bank + slot} settled without a stable deck: {side}"
            )
        return round(side)

    def warm(self):
        warmed = set()
        for lap, order in enumerate(((0, 1, 2, 3), (1, 2, 3, 0))):
            for bank, _ in enumerate(BANKS):
                print(
                    f"Preparing live shaders, pass {lap + 1}/2, bank {bank + 1}/{len(BANKS)}",
                    flush=True,
                )
                for slot in order:
                    side = self.warm_slot(bank, slot)
                    if (bank, slot, side) in warmed:
                        # Three real switches flip deck parity while returning to the same title.
                        for step in ((slot + 1) % 4, (slot + 2) % 4, slot):
                            side = self.warm_slot(bank, step)
                        if (bank, slot, side) in warmed:
                            raise RuntimeError(
                                f"Could not warm both decks for bank {bank + 1}, slot {slot + 1}"
                            )
                    warmed.add((bank, slot, side))
                    if bank == 0 and slot == 0:
                        send(self.udp, Structure=1)
                        self.settled("EncounterMix", 1)
                    elif 1 <= bank <= 5:
                        send(self.udp, ArchiveMix=1)
                        self.settled("ArchivePrintMix", 1)
                    elif bank == 6:
                        send(self.udp, Structure=1, Opposite=1 if slot == 3 else 0)
                        self.settled("ImmersionFocus" if slot == 3 else "MacroFocus", 1)
                    self.wait(0.22)
                self.next_bank()
        if len(warmed) != 2 * 4 * len(BANKS):
            raise RuntimeError(f"Only {len(warmed)} deck instances warmed")
        send(
            self.udp,
            Chapter=0,
            Opposite=0.08,
            Structure=0.46,
            ArchiveMix=0,
            Zoom=0.29,
            StudyFader=-1,
            EclipsePhase=-1,
        )
        self.settled("RouteIndex", 0)
        self.wait(0.65)

    def prepare(self):
        send(
            self.udp,
            Chapter=1 / 3,
            React=0.90,
            MotionSpeed=0,
            Opposite=0,
            Structure=0.43,
            ArchiveMix=0,
            StudyFader=-1,
            EclipsePhase=-1,
        )
        for slot in (1, 2) * 12:
            send(self.udp, Chapter=slot / 3)
            self.wait(0.5)
            if "RouteTarget" in self.last:
                break
        if "RouteTarget" not in self.last:
            raise RuntimeError("No route feedback from the new Magic project")
        send(self.udp, Chapter=0, Zoom=0.29)
        self.wait(1.4)
        if self.last.get("RouteIndex") != 0:
            raise RuntimeError(f"Opening route did not settle: {self.last}")
        self.warm()


def program():
    events = [(0, dict(StudyFader=-1, EclipsePhase=-1))]
    for i, (bank, slot, name) in enumerate(ROUTES):
        begin = i * LENGTH
        if i and bank != ROUTES[i - 1][0]:
            events.extend(
                [(begin, {"pad/BankRight": 1}), (begin + 0.24, {"pad/BankRight": 0})]
            )
        animal = name == "Bathyal Engine"
        wide = 0.29 if bank == 0 else 0.45
        events.append(
            (
                begin,
                dict(
                    Chapter=slot / 3,
                    Structure=1 if animal else 0.46,
                    Opposite=0.08,
                    ArchiveMix=0,
                    Zoom=wide,
                ),
            )
        )
        events.extend(
            [
                (begin + 1.0, {"pad/HoldTotality": 1}),
                (begin + 2.25, {"pad/HoldTotality": 0}),
                (begin + 2.65, dict(Opposite=0.91)),
            ]
        )
        if 1 <= bank <= 5:
            events.extend(
                [
                    (begin + 3.6, dict(ArchiveMix=0.51)),
                    (begin + 4.68, dict(ArchiveMix=1)),
                ]
            )
        elif bank == 6:
            events.append(
                (
                    begin + 4.05,
                    dict(Structure=1, Opposite=1 if name == "Release" else 0),
                )
            )
        else:
            events.append((begin + 4.05, dict(ArchiveMix=0.83)))
    return sorted(events, key=lambda event: event[0])


def open_publisher(project, server):
    """Verify the newly loaded document from its own pixels, even with the editor hidden."""
    subprocess.run(["open", "-a", mp.MAGIC_APP, str(project)], check=True)
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        grab = subprocess.run(
            [
                "python3",
                str(Path(mp.__file__)),
                "grab",
                "--app",
                "Magic",
                "--server",
                server,
                "--timeout",
                "12",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if grab.returncode == 0:
            frame = json.loads(grab.stdout)
            if max(frame["mean_rgb"]) >= 2 and frame["lit"] >= 0.01:
                return {
                    "server": frame["server"],
                    "size": frame["size"],
                    "mean_rgb": frame["mean_rgb"],
                }
        time.sleep(0.25)
    raise RuntimeError(f"{server} did not publish a lit frame after shader preparation")


def capture_tour():
    render_sha = production_render_hash(PRODUCTION)
    OUT.mkdir(parents=True, exist_ok=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="orchard-tour-") as tmp:
        folder = Path(tmp)
        probe = show.build(
            edition=5,
            probe=True,
            bridge=True,
            probe_outputs=(*show.PROBE_OUTPUTS, "Crossfade"),
        )
        server = f"Night Orchard Tour {os.getpid()}"
        probe = mp.set_syphon(probe, True, name=server, size=(960, 540))
        project = folder / "Play the seven banks.magic"
        if issues := mp.check(probe, folder):
            raise RuntimeError(issues)
        mp.write(project, probe)
        opening = open_publisher(project, server)
        try:
            pcm = score_pcm(folder, MUSIC, DURATION, (TAKE,), 1)
            events = iter(program())
            current = next(events, None)

            def conduct(udp, origin):
                nonlocal current
                elapsed = time.monotonic() - origin
                while current and current[0] <= elapsed:
                    send(udp, **current[1])
                    current = next(events, None)

            silent = folder / "program.mp4"
            timing_path = folder / "syphon-arrivals.json"
            last_timing = os.environ.get("SYPHON_FRAME_TIMES")
            os.environ["SYPHON_FRAME_TIMES"] = str(timing_path)
            try:
                start, dac, stats, trace, ranges = capture(
                    pcm,
                    folder,
                    silent,
                    server,
                    desk_type=TourDesk,
                    seconds=DURATION,
                    speed=0.53,
                    trace_interval=0.040,
                    on_audio=conduct,
                    size=(960, 540),
                    hardware_bitrate="3.5M",
                )
            finally:
                if last_timing is None:
                    os.environ.pop("SYPHON_FRAME_TIMES", None)
                else:
                    os.environ["SYPHON_FRAME_TIMES"] = last_timing
            frame_times = json.loads(timing_path.read_text())
            with wave.open(str(folder / "heard.wav"), "wb") as wavefile:
                wavefile.setparams((2, 2, RATE, 0, "NONE", ""))
                wavefile.writeframes(
                    sync_stereo(pcm.read_bytes(), start, dac, DURATION)
                )
            listening = folder / (TITLE + " with music.mp4")
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    str(silent),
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
                    str(listening),
                ],
                check=True,
            )
            if production_render_hash(PRODUCTION) != render_sha:
                raise RuntimeError("The production project or its shader sources changed during capture")
            same_video = encoded_video_hash(listening) == encoded_video_hash(silent)
            if not same_video:
                raise RuntimeError("The silent take and listening copy contain different pictures")
            public = OUT / (TITLE + ".mp4")
            shutil.move(silent, public)
            shutil.move(listening, LOCAL / listening.name)
            return dict(
                syphon=stats,
                opening=opening,
                frame_times=frame_times,
                trace=trace,
                ranges=ranges,
                source=TAKE[1],
                source_start_sec=TAKE[2],
                audio_minus_video=round(dac - start, 5),
                seconds_per_scene=LENGTH,
                same_video=same_video,
                production_sha256=hashlib.sha256(PRODUCTION.read_bytes()).hexdigest(),
                render_sha256=render_sha,
            )
        finally:
            open_publisher(PRODUCTION, mp.read(PRODUCTION).get("videoSharingName"))


SHOT_TIMES = ((1.75, "Holding SOLO"), (3.45, "Opposite"), (5.54, "Alternate"))


def decode_tour(movie, offset):
    """One decode produces all presentation frames for motion QA and the three full-color stills per cue."""
    positions = [
        math.ceil((i * LENGTH + offset + at) * FPS)
        for i in range(len(ROUTES))
        for at, _ in SHOT_TIMES
    ]
    selector = "+".join(f"eq(n,{frame})" for frame in positions)
    with tempfile.TemporaryDirectory(prefix="orchard-tour-decode-") as tmp:
        low = Path(tmp) / "motion.rgb"
        high = Path(tmp) / "stills.rgb"
        graph = f"[0:v]split[full][thumb];[full]scale=64:36[qa];[thumb]select='{selector}',scale=480:270[tiles]"
        args = ["ffmpeg", "-v", "error", "-i", str(movie), "-filter_complex", graph]
        for label, path in (("qa", low), ("tiles", high)):
            args.extend(
                [
                    "-map",
                    f"[{label}]",
                    "-fps_mode",
                    "passthrough",
                    "-pix_fmt",
                    "rgb24",
                    "-f",
                    "rawvideo",
                    str(path),
                ]
            )
        subprocess.run(args, check=True)
        frames = np.fromfile(low, np.uint8).reshape(-1, 36, 64, 3)
        tiles = np.fromfile(high, np.uint8).reshape(-1, 270, 480, 3)
    if len(frames) != DURATION * FPS or len(tiles) != len(positions):
        raise ValueError(f"Decoded {len(frames)} frames, {len(tiles)} thumbnails")
    return frames, dict(zip(positions, tiles))


def assess(report):
    movie = OUT / (TITLE + ".mp4")
    frames, stills = decode_tour(movie, report["audio_minus_video"])
    times = report.get("frame_times", {})
    ages = times.get("frame_age_ms", [])
    fresh = set(times.get("fresh_slots", []))
    syphon = report["syphon"]
    anchors = audit_music(
        LOCAL / (TITLE + " with music.mp4"), MUSIC, DURATION, (TAKE,)
    )[TAKE[0]]
    report["audio_anchors"] = anchors
    capture_checks = dict(
        capture_duration=abs(syphon["acquisition_seconds"] - DURATION) < 0.25,
        native_capture_size=syphon["source_size"] == [960, 540],
        same_video=report["same_video"],
        volume_is_valid=bool(report["ranges"].get("Vol"))
        and 0 <= report["ranges"]["Vol"]["min"] <= report["ranges"]["Vol"]["max"] <= 1,
        frame_timestamps=len(ages) == len(frames)
        and len(fresh) == syphon["new_frames"],
        music_timing=all(
            p["correlation"] > 0.85
            and abs(p["source_minus_video_ms"] + 1000 * report["audio_minus_video"])
            < 28
            for p in anchors
        ),
    )
    report["capture_checks"] = capture_checks
    trace = report["trace"]
    banks = defaultdict(list)
    bad = {}
    cues = {}
    for i, (bank, slot, name) in enumerate(ROUTES):
        start = i * LENGTH + report["audio_minus_video"]
        entries = [p for p in trace if start + 0.78 <= p["sec"] <= start + 5.9]
        first = max(0, math.ceil(start * FPS))
        end = min(len(frames), math.ceil((start + LENGTH) * FPS))
        motion = motion_summary(frames[first:end])
        cue_ages = ages[first:end]
        arrivals = dict(
            fresh_slots=sum(k in fresh for k in range(first, end)),
            max_age_ms=max(cue_ages, default=None),
            p95_age_ms=round(float(np.quantile(cue_ages, 0.95)), 1)
            if cue_ages
            else None,
        )
        target = 4 * bank + slot
        clocks = [p.get("TravelClock", 0) for p in entries]
        release = max((p.get("MaterialRelease", 0) for p in entries), default=0)
        pressure = max((p.get("MaterialPressure", 0) for p in entries), default=0)
        last = entries[-1]
        checks = dict(
            route=all(abs(p.get("RouteIndex", -1) - target) < 0.01 for p in entries),
            music=max(p.get("EnergyDrive", 0) for p in entries) > 0.02,
            moving=clocks[-1] > clocks[0] and motion["longest_static_sec"] < 1.0,
            visible=motion["black_frames"] == 0,
            capture_fresh=bool(cue_ages) and max(cue_ages) < 1000,
            gesture=pressure > 0.70 and release > 0.45
            if name != "Destroyer Passage"
            else any(p.get("EclipseEffectivePhase", -1) == 0.5 for p in entries),
            alternate=last.get("ArchivePrintMix", 0) > 0.97
            if 1 <= bank <= 5
            else last.get("ImmersionFocus" if name == "Release" else "MacroFocus", 0)
            > 0.95
            if bank == 6
            else last.get("EncounterMix", 0) > 0.95
            if name == "Bathyal Engine"
            else True,
        )
        if not all(checks.values()):
            bad[name] = [k for k, v in checks.items() if not v]
        cues[name] = dict(
            bank=BANKS[bank][0],
            slot=slot,
            begin_sec=i * LENGTH,
            checks=checks,
            material_pressure=pressure,
            material_release=release,
            motion=motion,
            syphon_arrivals=arrivals,
        )
        row = []
        sampled = []
        for sec, label in SHOT_TIMES:
            frame = math.ceil((start + sec) * FPS)
            row.append((stills[frame], name + " · " + label))
            age = ages[frame] if ages else None
            picture_time = frame / FPS - age / 1000 if age is not None else None
            observed = (
                min(trace, key=lambda p: abs(p["sec"] - picture_time))
                if picture_time is not None
                else {}
            )
            sampled.append(
                dict(
                    label=label,
                    frame=frame,
                    age_ms=age,
                    route_at_readback=observed.get("RouteIndex"),
                    scene_time_sec=round(frame / FPS - start, 3),
                )
            )
        cues[name]["sampled_frames"] = sampled
        if any(p["route_at_readback"] != target for p in sampled):
            checks["sampled_route"] = False
            bad[name] = [k for k, v in checks.items() if not v]
        else:
            checks["sampled_route"] = True
        banks[bank].append(row)
    for bank, rows in banks.items():
        sheet(OUT / f"Live bank {bank + 1}.jpg", rows)
    if not all(capture_checks.values()):
        bad["Capture"] = [k for k, v in capture_checks.items() if not v]
    report["cues"] = cues
    report["failures"] = bad
    (OUT / "performance.json").write_text(
        json.dumps(report, separators=(",", ":")) + "\n"
    )
    print(
        json.dumps(
            dict(
                cues=len(cues),
                failures=bad,
                syphon=report["syphon"],
                same_video=report["same_video"],
            )
        ),
        flush=True,
    )
    if bad or not report["same_video"]:
        raise RuntimeError("See the instrument rehearsal's per-route diagnostics")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-only", action="store_true")
    args = parser.parse_args()
    path = OUT / "performance.json"
    result = json.loads(path.read_text()) if args.review_only else capture_tour()
    if not args.review_only:
        path.write_text(json.dumps(result, separators=(",", ":")) + "\n")
    assess(result)
