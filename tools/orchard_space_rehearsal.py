"""Rehearse twenty banked Magic scenes with five real tracks and a clock-matched listening copy.

Load `magic/night_orchard.py --edition 4 --bridge --probe` first. Only the
rehearsal OSC and Syphon endpoints are used. A short offline tour warms every
scene before the live score and observes the selected output deck.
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
from night_orchard import BANKS, EDITION4

TRACKS = (
    (BANKS[0][0], CUES[0][1], CUES[0][2]),
    (BANKS[1][0], "2026-09/Gregor Tresher - Goliath (Original Mix) 2016 [126 D Major].mp3", 74),
    (BANKS[2][0], CUES[3][1], CUES[3][2]),
    (BANKS[3][0], CUES[2][1], CUES[2][2]),
    (BANKS[4][0], CUES[1][1], CUES[1][2]),
)
RATE = 48000
FPS = 24


class Rehearsal:
    def __init__(self, udp):
        self.udp = udp
        self.last = {}
        self.peaks = defaultdict(float)

    def poll(self):
        seen = defaultdict(list)
        telemetry(self.udp, seen)
        for key, values in seen.items():
            name = key.rsplit("/", 1)[-1]
            self.last[name] = values[-1]
            self.peaks[name] = max(self.peaks[name], max(values))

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

    def warm(self):
        send(self.udp, Chapter=1/3, Opposite=0, Structure=.5, React=1, MotionSpeed=.48, ArchiveMix=0)
        # The editor window can appear before the GPU has compiled the initial
        # bank. A fresh change is needed since OSCSender only reports changed values.
        for attempt in range(25):
            send(self.udp, Chapter=(1 + attempt % 2)/3)
            self.hold(.8)
            if "RouteTarget" in self.last:
                break
        if "RouteTarget" not in self.last:
            raise RuntimeError("No new RouteTarget telemetry from the loaded Edition IV rehearsal project")
        for _ in range(int(self.last["RouteTarget"]) // 4):
            self.press("BankLeft")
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


def score_pcm(folder, music, length):
    path = folder / "score.f32"
    with path.open("wb") as target:
        for _, track, start in TRACKS:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", str(music / track),
                            "-t", str(4*length), "-vn", "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"],
                           stdout=target, check=True)
    if path.stat().st_size != len(TRACKS) * 4 * length * RATE * 8:
        raise RuntimeError("A source excerpt ended early")
    return path


def cue_visibility(movie, seconds):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(movie), "-vf", "scale=64:36",
                                   "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 36, 64, 3)
    chunk = seconds * FPS
    names = [name for _, cues in BANKS[:-1] for name in cues]
    if len(frames) != len(names) * chunk:
        raise RuntimeError(f"Decoded {len(frames)} frames for {len(names)} cues")
    result = {}
    for i, name in enumerate(names):
        frame = frames[i*chunk:(i+1)*chunk]
        level = frame.mean(axis=(1, 2, 3))
        dark = np.flatnonzero(level < 1.5)
        runs = np.split(dark, np.flatnonzero(np.diff(dark) > 1) + 1)
        result[name] = {"min_mean_rgb": round(float(level.min()), 2), "black_frames": len(dark),
                        "longest_black_sec": round(max(map(len, runs)) / FPS, 3)}
    return result


def run(args):
    length = args.seconds_per_cue
    total = len(TRACKS) * 4 * length
    env = dict(os.environ, PYTHONPATH=os.environ.get("SYPHON_PYTHONPATH", str(Path.home()/".local/lib/python3.13/site-packages")))
    args.out.mkdir(parents=True, exist_ok=True)
    args.local_audio.mkdir(parents=True, exist_ok=True)
    silent = args.out / "Space performance.mp4"
    with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        folder = Path(temp)
        pcm = score_pcm(folder, args.music, length)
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
        desk.warm()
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
        for bank, (_, names) in enumerate(BANKS[:-1]):
            for slot, name in enumerate(names):
                index = bank*4 + slot
                begin = start + length*index
                desk.until(begin)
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
            print("Recorded:", BANKS[bank][0], flush=True)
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
        movie = args.local_audio/"Space performance with music.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(silent),"-i",str(folder/"heard.wav"),
                        "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","256k",
                        "-movflags","+faststart",str(movie)], check=True)
    report = {"seconds_per_cue": length, "routed": cues, "syphon": stats,
              "picture": recording_metrics(silent, FPS), "visibility": cue_visibility(silent, length),
              "audio": audit_music(movie, args.music, 4*length, TRACKS)}
    (args.out / "Performance.json").write_text(json.dumps(report, indent=2)+"\n")
    problems = [c["scene"] for c in cues if abs(c["expected"]-c["settled_route"])>.01 or
                min(c["face_at_end"] or 0,c["archive_at_end"] or 0)<.99 or c["volume_peak"]<.001]
    black = [name for name, pixels in report["visibility"].items() if pixels["longest_black_sec"] > 0.30]
    if problems or black:
        raise RuntimeError(f"Route/audio failures: {problems}; black pictures: {black}")
    print("Verified all twenty live routes with music.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=EDITION4/"review")
    p.add_argument("--local-audio", type=Path, default=EDITION4.parent/"review/local/edition4")
    p.add_argument("--music", type=Path, default=MUSIC)
    p.add_argument("--seconds-per-cue", type=int, default=7, choices=range(5, 31))
    run(p.parse_args())
