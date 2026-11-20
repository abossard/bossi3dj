"""Feed raw stereo measurements to the Night Orchard OSC-audio project.

.venv/bin/python tools/orchard_audio_input.py
.venv/bin/python tools/orchard_audio_input.py --file song.mp3 --start 60
.venv/bin/python tools/orchard_audio_input.py --check song.mp3 --start 60

The file route decodes in real time and sends measurements only. For audible
playback, route the DJ player's output to BlackHole and use the device route.
"""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "osc"))
from lab import encode_message, parse_message

RATE = 48000
HOP = RATE // 60
WINDOW = 2048
BANDS = ((20, 80), (80, 320), (320, 1200), (1200, 5000), (5000, 20000))
PREFIX = "/orchard/input/"
NAMES = tuple(f"{channel}{i}" for channel in "LR" for i in range(5)) + ("LV", "RV", "Tone")
SHOW_PORT = 19345


class StereoMeter:
    def __init__(self):
        self.samples = np.zeros((WINDOW, 2))
        self.window = np.hanning(WINDOW)
        # Parseval normalisation of a one-sided Hann-windowed power spectrum.
        self.power_scale = 2 / (WINDOW * np.sum(self.window ** 2))
        frequencies = np.fft.rfftfreq(WINDOW, 1 / RATE)
        self.bands = [slice(*np.searchsorted(frequencies, (lo, hi))) for lo, hi in BANDS]
        self.tone_bins = slice(*np.searchsorted(frequencies, (40, 20480)))
        self.tone_octaves = np.log2(frequencies[self.tone_bins] / 40) / 9

    def measure(self, hop):
        self.samples[:-HOP] = self.samples[HOP:]
        self.samples[-HOP:] = hop
        magnitude = np.abs(np.fft.rfft(self.samples * self.window[:, None], axis=0))
        power = magnitude ** 2 * self.power_scale
        bands = np.sqrt([np.sum(power[b], axis=0) for b in self.bands])
        volume = np.sqrt(np.mean(hop ** 2, axis=0))
        # Magic documents Tone on the left input as brightness over nine octaves.
        # This approximation weights the log-frequency bins by their magnitudes.
        weights = magnitude[self.tone_bins, 0]
        tone = np.average(self.tone_octaves, weights=weights) if volume[0] > 1e-5 and weights.sum() else 0
        return np.clip(np.r_[bands[:, 0], bands[:, 1], volume, tone], 0, 1)


def send_values(udp, port, values):
    for name, value in zip(NAMES, values, strict=True):
        udp.sendto(encode_message(PREFIX + name, [float(value)]), ("127.0.0.1", port))


def run_bridge(port, file, device, start, seconds):
    command = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error"]
    if file:
        command += ["-re", "-readrate_initial_burst", "0", "-ss", str(start), "-i", str(file)]
    else:
        command += ["-f", "avfoundation", "-i", ":" + device]
    if seconds is not None:
        command += ["-t", str(seconds)]
    command += ["-map", "0:a:0", "-ac", "2", "-ar", str(RATE), "-f", "f32le", "pipe:1"]
    meter = StereoMeter()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        decoder = subprocess.Popen(command, stdout=subprocess.PIPE)
        try:
            stride = HOP * 2 * 4
            frames = 0
            first_sample = None
            while data := decoder.stdout.read(stride):
                hop = np.frombuffer(data, dtype="<f4").reshape(-1, 2)
                if len(hop) < HOP:
                    hop = np.pad(hop, ((0, HOP - len(hop)), (0, 0)))
                # ffmpeg can release several decoded hops together. Distribute the
                # OSC updates so Magic observes individual onsets between frames.
                if first_sample is None:
                    first_sample = time.monotonic()
                due = first_sample + frames * HOP / RATE
                if due > time.monotonic():
                    time.sleep(max(0, due - time.monotonic()))
                send_values(udp, port, meter.measure(hop))
                frames += 1
            if decoder.wait():
                raise RuntimeError("ffmpeg could not read the selected audio input")
            if not frames:
                raise RuntimeError("ffmpeg produced no samples")
        finally:
            decoder.stdout.close()
            if decoder.poll() is None:
                decoder.terminate()
                try:
                    decoder.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    decoder.kill()
                    decoder.wait()
            send_values(udp, port, [0] * len(NAMES))


def check(file, start, seconds):
    """Receive and validate the same datagrams Magic reads, including the final silence."""
    samples = defaultdict(list)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver:
        receiver.bind(("127.0.0.1", 0))
        port = receiver.getsockname()[1]
        if port == SHOW_PORT:
            raise RuntimeError("OS assigned the show port to the temporary receiver")
        receiver.settimeout(0.2)
        child = subprocess.Popen([sys.executable, __file__, "--file", str(file), "--start", str(start),
                                  "--seconds", str(seconds), "--port", str(port)])
        deadline = time.monotonic() + seconds + 12
        try:
            while True:
                try:
                    address, tag, values = parse_message(receiver.recv(2048))
                    if not address.startswith(PREFIX) or tag != "f" or not 0 <= values[0] <= 1:
                        raise ValueError(f"Malformed measurement {address} {tag} {values}")
                    samples[address[len(PREFIX):]].append(values[0])
                except socket.timeout:
                    if child.poll() is not None:
                        break
                if time.monotonic() > deadline:
                    raise RuntimeError("Audio input check timed out")
            if child.wait():
                raise RuntimeError("File measurement process failed")
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait()
    counts = {len(series) for series in samples.values()}
    if set(samples) != set(NAMES) or len(counts) != 1 or counts.pop() < 0.9 * seconds * 60:
        raise RuntimeError("Missing OSC measurements or too few update frames")
    if any(series[-1] != 0 for series in samples.values()):
        raise RuntimeError("Receiver did not return to silence")
    if max(samples["LV"]) < 0.03 or np.ptp(samples["L0"][:-1]) < 0.01:
        raise RuntimeError("Excerpt was silent or had no measurable bass dynamics")
    print(json.dumps({"file": str(file), "start": start, "seconds": seconds, "receiver_port": port,
                      "frames": len(samples["LV"]) - 1,
                      "peak": {name: round(max(samples[name]), 3) for name in NAMES}}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--device", default="BlackHole 2ch", help="exact AVFoundation audio device name")
    source.add_argument("--file", type=Path, help="read an audio file at its playback rate")
    source.add_argument("--check", type=Path, metavar="FILE", help="test a musical excerpt on an ephemeral UDP port")
    parser.add_argument("--port", type=int, default=SHOW_PORT, help="local Magic OSC input port")
    parser.add_argument("--start", type=float, default=0, help="start time within the file, seconds")
    parser.add_argument("--seconds", type=float, help="duration to measure (default 3 for --check)")
    args = parser.parse_args()
    if not (0 < args.port < 65536 and math.isfinite(args.start) and args.start >= 0):
        parser.error("port must be 1–65535 and start must be finite and nonnegative")
    if args.seconds is not None and not (math.isfinite(args.seconds) and args.seconds > 0):
        parser.error("seconds must be positive and finite")
    if args.start and not (args.file or args.check):
        parser.error("--start needs --file or --check")
    if args.check:
        check(args.check, args.start, args.seconds or 3)
    else:
        run_bridge(args.port, args.file, args.device, args.start, args.seconds)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        main()
    except KeyboardInterrupt:
        pass
