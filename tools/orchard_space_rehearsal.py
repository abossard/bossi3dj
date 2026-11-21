"""Rehearse banked Magic scenes with music and a clock-matched listening copy.

Load `magic/night_orchard.py --edition 4 --bridge --probe` first. Only the
rehearsal OSC and Syphon endpoints are used. A short offline tour warms every
scene before the live score and observes the selected output deck.
Use --cinema with the Edition V probe for the four cinema scenes. It records
a different song per subject, both ends of the camera move, and a Syphon contact sheet.
"""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import time
import wave

import numpy as np

from showcase_rehearsal import CUES, MUSIC, ROOT, audit_music, recording_metrics, send, sync_stereo, telemetry

sys.path.insert(0, str(ROOT / "magic"))
from night_orchard import BANKS, CINEMA_BANK, EDITION4, EDITION5

TRACKS = (
    (BANKS[0][0], CUES[0][1], CUES[0][2]),
    (BANKS[1][0], "2026-09/Gregor Tresher - Goliath (Original Mix) 2016 [126 D Major].mp3", 74),
    (BANKS[2][0], CUES[3][1], CUES[3][2]),
    (BANKS[3][0], CUES[2][1], CUES[2][2]),
    (BANKS[4][0], CUES[1][1], CUES[1][2]),
)
CINEMA_SCENES = (*CINEMA_BANK[1], "Bathyal Engine")
CINEMA_TRACKS = tuple((name, track[1], track[2]) for name, track in zip(
    CINEMA_SCENES, (TRACKS[1], CUES[3], CUES[2], CUES[1], CUES[0])))
CINEMA_ZOOM = (.50, .73, .62, .82, .60)
RATE = 48000
FPS = 24


class Rehearsal:
    def __init__(self, udp):
        self.udp = udp
        self.last = {}
        self.peaks = defaultdict(float)
        self.zoom_readings = []

    def poll(self):
        seen = defaultdict(list)
        telemetry(self.udp, seen)
        for key, values in seen.items():
            name = key.rsplit("/", 1)[-1]
            self.last[name] = values[-1]
            self.peaks[name] = max(self.peaks[name], max(values))
            if name == "Zoom":
                self.zoom_readings.extend(values)

    def until(self, deadline):
        while time.monotonic() < deadline:
            self.poll()
            time.sleep(min(.012, max(0, deadline - time.monotonic())))
        self.poll()

    def hold(self, seconds):
        self.until(time.monotonic() + seconds)

    def press(self, name):
        send(self.udp, **{"pad/" + name: 1})
        self.hold(.20)
        send(self.udp, **{"pad/" + name: 0})
        self.hold(.12)

    def wait_route(self, target):
        end = time.monotonic() + 12
        while time.monotonic() < end:
            self.hold(.055)
            if abs(self.last.get("RouteIndex", -100) - target) < .001:
                return
        raise RuntimeError(f"Expected route {target}; last bank, target, output: "
                           f"{[self.last.get(k) for k in ('BankIndex', 'RouteTarget', 'RouteIndex')]}")

    def warm(self, cinema=False):
        send(self.udp, Chapter=1/3, Opposite=0, Structure=.5, React=1, MotionSpeed=.48, ArchiveMix=0)
        if cinema:
            send(self.udp, Aperture=.42, FocusPlane=.50, ChromaticAberration=.26, LaserLevel=.62, WorldSeed=.37)
        # The editor window can appear before the GPU has compiled the initial
        # bank. A fresh change is needed since OSCSender only reports changed values.
        for attempt in range(25):
            send(self.udp, Chapter=(1 + attempt % 2)/3)
            self.hold(.8)
            if "RouteTarget" in self.last:
                break
        if "RouteTarget" not in self.last:
            raise RuntimeError("No new RouteTarget telemetry from the loaded rehearsal project")
        for _ in range(int(self.last["RouteTarget"]) // 4):
            self.press("BankLeft")
        if cinema:
            for slot, _ in enumerate(CINEMA_BANK[1]):
                send(self.udp, Chapter=slot/3, Zoom=.62, Opposite=.55, ArchiveMix=0)
                self.wait_route(slot)
            send(self.udp, Chapter=0, Zoom=.64, Structure=1, Opposite=0)
            self.wait_route(0)
            self.hold(1.0)
            send(self.udp, Structure=.5)
            self.wait_route(0)
            self.hold(.15)
            if not self.zoom_readings or abs(self.last["Zoom"]-.64) > .015:
                raise RuntimeError("The loaded probe did not return the requested Cinema Zoom value")
            return
        for bank, (_, scenes) in enumerate(BANKS):
            if bank:
                self.press("BankRight")
            for slot, name in enumerate(scenes):
                send(self.udp, Chapter=slot/3)
                self.wait_route(4*bank+slot)
                if bank < len(BANKS)-1:
                    send(self.udp, ArchiveMix=.51)
                    self.hold(.26)
            print("Rehearsed routes:", ", ".join(scenes), flush=True)
        self.press("BankRight")
        send(self.udp, Chapter=0, ArchiveMix=0)
        self.wait_route(0)


def score_pcm(folder, music, length, tracks=TRACKS, cues_per_track=4):
    path = folder / "score.f32"
    with path.open("wb") as target:
        for _, track, start in tracks:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", str(music / track),
                            "-t", str(cues_per_track*length), "-vn", "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"],
                           stdout=target, check=True)
    if path.stat().st_size != len(tracks) * cues_per_track * length * RATE * 8:
        raise RuntimeError("A source excerpt ended early")
    return path


def motion_summary(frames):
    level=frames.mean(axis=(1,2,3))
    dark=np.flatnonzero(level<1.5)
    wide=frames.astype(np.int16)
    changes=np.abs(np.diff(wide,axis=0)).mean(axis=3)
    steps=changes.mean(axis=(1,2))
    # Count an isolated wrong frame when a large patch changes twice and returns to its old pixels.
    back=np.abs(wide[2:]-wide[:-2]).mean(axis=3)
    reversal=((changes[:-1]>32)&(changes[1:]>32)&(back<4)).mean(axis=(1,2))
    def longest(indices):
        runs=np.split(indices,np.flatnonzero(np.diff(indices)>1)+1)
        return round(max(map(len,runs))/FPS,3)
    return dict(min_mean_rgb=round(float(level.min()),2),black_frames=len(dark),longest_black_sec=longest(dark),
                longest_static_sec=longest(np.flatnonzero(steps<.05)),rgb_step_p95=round(float(np.quantile(steps,.95)),3),
                max_single_frame_reversal_share=round(float(reversal.max()),4),
                single_frame_reversals_sec=((np.flatnonzero(reversal>.15)+1)/FPS).round(4).tolist())


def cue_visibility(movie, seconds, names=None):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(movie), "-vf", "scale=64:36",
                                   "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 36, 64, 3)
    chunk = seconds * FPS
    if names is None:
        names = [name for _, cues in BANKS[:-1] for name in cues]
    if len(frames) != len(names) * chunk:
        raise RuntimeError(f"Decoded {len(frames)} frames for {len(names)} cues")
    result = {}
    for i, name in enumerate(names):
        frame = frames[i*chunk:(i+1)*chunk]
        result[name] = motion_summary(frame)
    return result


def cinema_cue(desk, slot, begin, seconds):
    """Hold the wide first face, travel through the composition, then hold the opposite face."""
    desk.poll()
    desk.peaks.clear()
    desk.zoom_readings.clear()
    creature = CINEMA_SCENES[slot] == "Bathyal Engine"
    route = 0 if creature else slot
    send(desk.udp, Chapter=route/3, Zoom=0, Opposite=0, ArchiveMix=0,
         Structure=1 if creature else .46+.08*(slot%2))
    desk.until(begin + seconds*.25)
    route_wide = desk.last.get("RouteIndex", -1)
    wide_zoom = desk.last.get("Zoom")
    wide_face = desk.last.get("FaceMix")
    for step in range(31):
        p = step / 30
        eased = p*p*(3-2*p)
        desk.until(begin + seconds*(.35+.39*p))
        send(desk.udp, Zoom=CINEMA_ZOOM[slot]*eased, Opposite=eased, ArchiveMix=.74*eased)
    if slot == 2:
        desk.press("HitSupernova")
    desk.until(begin + seconds*.90)
    return {"scene": CINEMA_SCENES[slot], "expected": route, "zoom_target": CINEMA_ZOOM[slot],
            "encounter": desk.last.get("EncounterMix"), "settled_route": route_wide,
            "route_at_end": desk.last.get("RouteIndex"), "zoom_at_wide": wide_zoom,
            "zoom_min": min(desk.zoom_readings, default=None), "zoom_max": max(desk.zoom_readings, default=None),
            "zoom_at_end": desk.last.get("Zoom"), "face_at_wide": wide_face, "face_at_end": desk.last.get("FaceMix"),
            "archive_at_end": desk.last.get("ArchivePrintMix"), "volume_peak": desk.peaks["Vol"],
            "kick_peak": desk.peaks["KickDrive"], "bass_peak": desk.peaks["BassDrive"]}


def cinema_sheet(movie, seconds, cues, destination):
    """Two frames per shot from the actual recorded program after each control settles."""
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGB", (960, 309*len(cues)), "#10131a")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=17)
    for index, cue in enumerate(cues):
        for column, (fraction, label, zoom) in enumerate((
                (.29, "Wide", cue["zoom_at_wide"]), (.86, "Opposite", cue["zoom_at_end"]))):
            at = (index+fraction)*seconds
            rgb = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(movie), "-an",
                                           "-frames:v", "1", "-vf", "scale=480:270", "-pix_fmt", "rgb24",
                                           "-f", "rawvideo", "-"])
            frame = Image.frombytes("RGB", (480, 270), rgb)
            x, y = column*480, index*309
            canvas.paste(frame, (x, y))
            reading = "?" if zoom is None else f"{zoom:.2f}"
            draw.text((x+12, y+277), f"{cue['scene']}  ·  {label}  ·  Zoom {reading}", fill="#f2eee8", font=font)
    canvas.save(destination, quality=94)


def ion_proof(out):
    """Hold Edition V's original Ion Choir and read one fresh frame from the rehearsal output."""
    from PIL import Image

    bank, slot = 4, 2
    target = 4*bank + slot
    out.mkdir(parents=True, exist_ok=True)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp, tempfile.TemporaryDirectory() as temp:
        udp.bind(("127.0.0.1", 19347))
        udp.setblocking(False)
        desk = Rehearsal(udp)
        # Changed-only OSC senders need a deliberate transition, including when
        # the operator last used this exact route or left the archive at zero.
        send(udp, ArchiveMix=.4, Opposite=.3, Zoom=.42, React=0, MotionSpeed=0, Structure=.5)
        for attempt in range(12):
            send(udp, Chapter=(attempt % 2)/3)
            desk.hold(.45)
            if "RouteTarget" in desk.last:
                break
        if "RouteTarget" not in desk.last:
            raise RuntimeError("The rehearsal project did not report its starting route")
        start_bank = int(round(desk.last["RouteTarget"])) // 4
        step = 1 if start_bank < bank else -1
        send(udp, Chapter=slot/3)
        desk.wait_route(start_bank*4 + slot)
        for next_bank in range(start_bank + step, bank + step, step):
            desk.press("BankRight" if step > 0 else "BankLeft")
            desk.wait_route(next_bank*4 + slot)
        send(udp, ArchiveMix=0, Opposite=0, Zoom=.5)
        desk.hold(1)
        expected = {"RouteTarget": target, "RouteIndex": target, "Zoom": .5, "FaceMix": 0, "ArchivePrintMix": 0}

        def observed_controls():
            observed = {key: desk.last.get(key) for key in expected}
            if any(v is None or abs(v - expected[k]) > .01 for k, v in observed.items()):
                raise RuntimeError(f"Edition V original Ion Choir did not settle: {observed}")
            return observed

        before = observed_controls()
        source = Path(temp)/"frame.png"
        capture = subprocess.check_output([sys.executable, str(ROOT/"magic/magicproj.py"), "grab",
                                           "--app", "Magic", "--server", "Night Orchard Rehearsal",
                                           "--out", str(source)], text=True, timeout=25)
        pixels = json.loads(capture)
        pixels.pop("png", None)
        desk.poll()
        after = observed_controls()
        with Image.open(source) as frame:
            thumbnail = frame.convert("RGB").resize((480, round(480*frame.height/frame.width)), Image.Resampling.LANCZOS)
            luma = np.asarray(thumbnail) @ np.array([.2126, .7152, .0722])
            pixels["luma_p05_p50_p95"] = np.quantile(luma, [.05, .50, .95]).round(2).tolist()
            thumbnail.save(out/"Ion Choir.png")
    low, _, high = pixels["luma_p05_p50_p95"]
    passed = pixels["lit"] > .02 and high-low > 5
    proof = {"scene": "Ion Choir", "edition": 5, "bank": bank, "slot": slot,
             "route_before_frame": before, "route_after_frame": after, "syphon": pixels,
             "frame": "Ion Choir.png", "passed": passed}
    (out/"Ion Choir.json").write_text(json.dumps(proof, indent=2)+"\n")
    if not passed:
        raise RuntimeError(f"Ion Choir frame is dark or flat: {pixels}")
    print(f"Ion Choir held at route {target}; {pixels['lit']:.1%} lit. Saved {out/'Ion Choir.png'}")


def run(args):
    length = args.seconds_per_cue
    cinema = args.cinema
    tracks = CINEMA_TRACKS if cinema else TRACKS
    cues_per_track = 1 if cinema else 4
    total = len(tracks) * cues_per_track * length
    banks = ((CINEMA_BANK[0], CINEMA_SCENES),) if cinema else BANKS[:-1]
    title = "Cinema performance" if cinema else "Space performance"
    env = dict(os.environ, PYTHONPATH=os.environ.get("SYPHON_PYTHONPATH", str(Path.home()/".local/lib/python3.13/site-packages")))
    args.out.mkdir(parents=True, exist_ok=True)
    args.local_audio.mkdir(parents=True, exist_ok=True)
    silent = args.out / (title+".mp4")
    with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        folder = Path(temp)
        pcm = score_pcm(folder, args.music, length, tracks, cues_per_track)
        binary = folder / "play"
        flags = subprocess.check_output(["pkg-config", "--libs", "--cflags", "portaudio-2.0"], text=True).split()
        subprocess.run(["cc", "-std=c11", str(ROOT/"tools/orchard_music_player.c"), *flags, "-o", str(binary)], check=True)
        udp = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
        udp.bind(("127.0.0.1", 19347))
        udp.setblocking(False)
        desk = Rehearsal(udp)

        def launch(argv, **kwargs):
            process = subprocess.Popen(argv, **kwargs)
            def stop():
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=5)
            stack.callback(stop)
            return process

        bridge = launch([sys.executable, str(ROOT/"tools/orchard_audio_input.py"), "--port", "19346"])
        desk.warm(cinema)
        flag, ready = folder/"start", folder/"ready"
        recorder = launch([sys.executable, str(ROOT/"tools/syphon_record.py"), "--app", "Magic",
                           "--server", "Night Orchard Rehearsal", "--ready", str(ready), "--flag", str(flag),
                           "--seconds", str(total), "--fps", str(FPS), "--size", "960x540", "--vflip",
                           "--wall-clock", "--crf", "21", "--out", str(silent)], stdout=subprocess.PIPE, text=True, env=env)
        deadline = time.monotonic() + 22
        while not ready.exists():
            if recorder.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("Syphon recorder did not arm")
            desk.hold(.04)
        player = launch([str(binary), str(pcm)], stdout=subprocess.PIPE, text=True)
        if not select.select([player.stdout], [], [], 12)[0]:
            raise RuntimeError("No CoreAudio start timestamp")
        audio_start = float(player.stdout.readline().strip())
        flag.touch()
        start = time.monotonic()
        cues = []
        for bank, (bank_name, names) in enumerate(banks):
            for slot, name in enumerate(names):
                index = bank*4 + slot
                begin = start + length*index
                desk.until(begin)
                if cinema:
                    cues.append(cinema_cue(desk, slot, begin, length))
                    continue
                send(udp, Chapter=slot/3, Opposite=0, ArchiveMix=0, Structure=.46+.08*(slot%2))
                if bank and slot == 0:
                    desk.press("BankRight")
                desk.until(begin + length*.20)
                route = desk.last.get("RouteIndex", -1)
                desk.peaks.clear()
                for step in range(38):
                    t = .20 + step*.016
                    desk.until(begin + length*t)
                    opposite = min(1, max(0, (t-.21)/.25))
                    archive = min(1, max(0, (t-.46)/.32))
                    send(udp, Opposite=opposite**2*(3-2*opposite), ArchiveMix=archive**2*(3-2*archive))
                if slot == 2 and bank in (0, 3):
                    desk.press("HitSupernova")
                desk.until(begin + length*.89)
                cues.append({"scene": name, "expected": index, "settled_route": route,
                             "face_at_end": desk.last.get("FaceMix"), "archive_at_end":desk.last.get("ArchivePrintMix"),
                             "kick_peak": desk.peaks["KickDrive"],
                             "bass_peak": desk.peaks["BassDrive"], "volume_peak": desk.peaks["Vol"]})
            print("Recorded:", bank_name, flush=True)
        raw, _ = recorder.communicate(timeout=15)
        if recorder.returncode or player.wait(timeout=8) or bridge.poll() is not None:
            raise RuntimeError("Capture, playback or the live audio bridge failed")
        stats = json.loads(raw)
        stats.pop("out", None)
        aligned = sync_stereo(pcm.read_bytes(), stats["start_monotonic"], audio_start, total)
        stats["audio_start_minus_capture_ms"] = round((audio_start-stats.pop("start_monotonic"))*1000, 2)
        with wave.open(str(folder/"heard.wav"), "wb") as wav:
            wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(aligned)
        movie = args.local_audio/(title+" with music.mp4")
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(silent),"-i",str(folder/"heard.wav"),
                        "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","256k",
                        "-movflags","+faststart",str(movie)], check=True)
    report = {"seconds_per_cue": length, "routed": cues, "syphon": stats,
              "picture": recording_metrics(silent, FPS), "visibility": cue_visibility(silent, length, [c["scene"] for c in cues]),
              "audio": audit_music(movie, args.music, cues_per_track*length, tracks)}
    if cinema:
        report["music"] = [{"scene": name, "source": track, "seek_seconds": seek} for name, track, seek in tracks]
        cinema_sheet(silent, length, cues, args.out/"Cinema music.jpg")
    (args.out / "Performance.json").write_text(json.dumps(report, indent=2)+"\n")
    problems = [c["scene"] for c in cues if abs(c["expected"]-c["settled_route"])>.01 or
                (c["face_at_end"] or 0)<.99 or c["volume_peak"]<.001]
    if cinema:
        for c in cues:
            if (c["zoom_min"] is None or c["zoom_min"] > .01 or c["zoom_at_wide"] is None or c["zoom_at_wide"] > .01
                    or abs((c["zoom_at_end"] or 0)-c["zoom_target"]) > .02
                    or (c["scene"] == "Bathyal Engine" and (c["encounter"] or 0)<.99)
                    or c["face_at_wide"] is None or c["face_at_wide"] > .02 or c["route_at_end"] != c["expected"]
                    or max(c["kick_peak"], c["bass_peak"]) < .001
                    or report["visibility"][c["scene"]]["longest_static_sec"] > 1.0
                    or min(a["correlation"] for a in report["audio"][c["scene"]]) < .70):
                problems.append(c["scene"])
    else:
        problems.extend(c["scene"] for c in cues if (c["archive_at_end"] or 0)<.99)
    black = [name for name, pixels in report["visibility"].items() if pixels["longest_black_sec"] > 0.30]
    if problems or black:
        raise RuntimeError(f"Route/audio failures: {problems}; black pictures: {black}")
    print(f"Verified {len(cues)} live routes with music.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--cinema", action="store_true", help="rehearse Edition V bank 0 and its creature study on five real music excerpts")
    mode.add_argument("--ion-proof", action="store_true", help="capture original Ion Choir at Edition V route 18 on the rehearsal output")
    p.add_argument("--out", type=Path)
    p.add_argument("--local-audio", type=Path)
    p.add_argument("--music", type=Path, default=MUSIC)
    p.add_argument("--seconds-per-cue", type=int, default=7, choices=range(5, 31))
    args = p.parse_args()
    edition = EDITION5 if args.cinema or args.ion_proof else EDITION4
    args.out = args.out or edition/"review"
    args.local_audio = args.local_audio or edition.parent/"review/local"/edition.name
    if args.ion_proof:
        ion_proof(args.out)
    else:
        run(args)
