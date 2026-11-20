"""Replay the Orchard audio bridge and Magic tempo expressions on the four rehearsal tracks.

.venv/bin/python tools/orchard_tempo_check.py
Prints independent onset tempos and the modelled tempo during acquisition.
The 30-second diagnostic for the buildup starts at the same point as the short excerpt.
"""
import argparse
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "magic"))
from edm_analysis_magic import G, simulate
from night_orchard import analysis_bank
from orchard_audio_input import HOP, NAMES, RATE, StereoMeter, parse_message
from showcase_rehearsal import CUES, MUSIC


def excerpt(path, start, duration):
    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(path),
                                   "-t", str(duration), "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"])
    frames = np.frombuffer(pcm, dtype="<f4").reshape(-1, 2)
    meter = StereoMeter()
    return np.array([meter.measure(frames[i:i + HOP]) for i in range(0, len(frames) - HOP + 1, HOP)])


def onset_tempo(values):
    """Fit a periodic grid to the positive low-band log flux, independent of Magic."""
    lows = values[:, 0] + values[:, 1] + values[:, 5] + values[:, 6]
    flux = np.maximum(np.diff(np.log1p(20 * lows)), 0)
    candidates = np.arange(90, 180.001, 0.05)
    times = np.arange(len(flux)) * HOP / RATE
    magnitude = abs(np.exp(2j * np.pi * candidates[:, None] * times[None, :] / 60)
                    @ (flux * np.hanning(len(flux))))
    return round(candidates[np.argmax(magnitude)], 1)


def model(bank, values, fps):
    raw = {name: list(zip(np.arange(len(values)) * HOP / RATE, values[:, i])) for i, name in enumerate(NAMES)}
    out, _ = simulate(bank, raw, fps, ["aBPM", "TPer", "aConf"])
    return [(s, round(60 / out["TPer"][s * fps], 1), round(out["aBPM"][s * fps], 1),
             round(out["aConf"][s * fps], 2)) for s in (3, 7, 11, 17, 23, 29) if s * fps < len(out["aBPM"])]


def tempo_input(bank, upper_bass_weight):
    expression = f"log(1 + 10*(L0 + R0 + {upper_bass_weight}*(L1 + R1)))"
    return [G("TC", expression) if row[0] == "TC" else row for row in bank]


def live_excerpt(cue, music, seconds):
    """Feed one sustained musical passage into the rehearsal build and sample its actual clock."""
    _, track, start = next(row for row in CUES if row[0] == cue)
    path = music / track
    grid = float(onset_tempo(excerpt(path, start, seconds)))
    rows = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver:
        receiver.bind(("127.0.0.1", 19347))
        receiver.settimeout(0.15)
        command = [sys.executable, str(Path(__file__).with_name("orchard_audio_input.py")),
                   "--file", str(path), "--start", str(start), "--seconds", str(seconds), "--port", "19346"]
        begin = time.monotonic()
        with subprocess.Popen(command) as player:
            try:
                while player.poll() is None:
                    try:
                        packet, _ = receiver.recvfrom(65535)
                    except socket.timeout:
                        continue
                    address, _, values = parse_message(packet)
                    if address == "/orchard/probe/aBPM":
                        rows.append((time.monotonic() - begin, values[0]))
            finally:
                if player.poll() is None:
                    player.terminate()
            if player.wait():
                raise RuntimeError("The audio bridge did not finish the excerpt")
    if not rows:
        raise RuntimeError("No tempo readings from the Night Orchard rehearsal project")
    medians = {f"{s}-{s + 6}s": round(float(np.median(window)), 2)
               for s in range(0, seconds, 6) if (window := [v for t, v in rows if s <= t < s + 6])}
    print(json.dumps({"track": track, "independent_onset_bpm": grid, "magic_bpm": medians}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fps", type=int, default=240, help="Magic calculation rate, independent of 60 Hz audio updates")
    parser.add_argument("--music", type=Path, default=MUSIC)
    parser.add_argument("--live-cue", choices=[row[0] for row in CUES],
                        help="verify a sustained 36 s excerpt in the open --probe --bridge project; stop other senders first")
    args = parser.parse_args()
    if args.live_cue:
        live_excerpt(args.live_cue, args.music, 36)
        return
    bank = analysis_bank()
    for cue, track, start in CUES:
        for seconds in ((12, 30) if cue == "Build" else (12,)):
            data = excerpt(args.music / track, start, seconds)
            print(cue, seconds, "seconds | independent onset grid BPM", onset_tempo(data), flush=True)
            for weight in (1.0, 0.30):
                print(f"  upper bass ×{weight:.2f} | (seconds, bank BPM, PLL BPM, confidence)",
                      model(tempo_input(bank, weight), data, args.fps), flush=True)


if __name__ == "__main__":
    main()
