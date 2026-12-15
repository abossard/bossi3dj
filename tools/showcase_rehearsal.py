"""Profile the four DJ excerpts or rehearse them through a running Magic test project.

.venv/bin/python tools/showcase_rehearsal.py profile
.venv/bin/python tools/showcase_rehearsal.py live --out /tmp/showcase-rehearsal
.venv/bin/python tools/showcase_rehearsal.py record --out /tmp/showcase-rehearsal --local-audio magic/showcase/review/local

Live playback addresses BlackHole explicitly. The default output device is untouched.
Use the project's dedicated rehearsal build for OSC routing and analysis telemetry.
"""
import argparse
from collections import defaultdict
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
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "osc"))
from lab import encode_message, parse_packet

MUSIC = Path.home() / "OneDrive/Music/ZZ_INCOMING"
# Section, track, excerpt start in seconds. The first half drives look A, the second look B.
CUES = (
    ("Starter", "2026-05hh/Richard Grey ft Lissat & Kamafro - Stayin Alive (Afro Disco Mix) (Extended Mix).mp3", 72),
    ("Build", "2026-09/Adam Beyer, Bart Skils, Massano, Doriann (IL) - Your Mind (Massano & Doriann Remix) 2025 [128 B Major].mp3", 100),
    ("Peak", "2026-09/Alex Stein - The Pull (Original Mix) 2026 [130 F Major].mp3", 112),
    ("Release", "2026-09/Maxim Lany - Renaissance (Extended Mix) 2019 [123 D Minor].mp3", 72),
)
SAMPLE_RATE = 44100
PRE_ROLL = 8
BANDS = (("20–80 Hz", 20, 80), ("80–320 Hz", 80, 320), ("320–1250 Hz", 320, 1250),
         ("1250–5000 Hz", 1250, 5000), ("5000–16000 Hz", 5000, 16000))


def excerpts(music, seconds):
    """Measured spectral energy distribution and RMS dBFS for the exact listening windows."""
    result = {}
    for cue, path, start in CUES:
        audio = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", str(music / path),
                                         "-t", str(seconds), "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE),
                                         "-f", "f32le", "-"])
        mono = np.frombuffer(audio, dtype="<f4").astype(float)
        if len(mono) < (seconds - 0.1) * SAMPLE_RATE:
            raise ValueError(f"{path}: excerpt ended early")
        length = 2048
        windows = np.lib.stride_tricks.sliding_window_view(mono, length)[::length // 2]
        freqs = np.fft.rfftfreq(length, d=1 / SAMPLE_RATE)
        power = np.square(abs(np.fft.rfft(windows * np.hanning(length), axis=1))).sum(axis=0)
        total = power[(freqs >= 20) & (freqs < 16000)].sum()
        result[cue] = {"track": path, "start_sec": start, "duration_sec": round(len(mono) / SAMPLE_RATE, 3),
                       "rms_dbfs": round(10 * np.log10(max(1e-15, np.mean(mono * mono))), 2),
                       "band_energy_percent": {name: round(float(100 * power[(freqs >= lo) & (freqs < hi)].sum()
                                                                    / max(1e-15, total)), 2) for name, lo, hi in BANDS}}
    return result


def blackhole_device():
    # Reuse the repo's exact CoreAudio output-name check and explicit device index.
    from live_rehearsal_capture import blackhole
    return blackhole()


def write_score(music, seconds, path):
    """A private stereo reference for testing Magic's file analysis with identical passages and quiet windows."""
    rate = 48000
    with wave.open(str(path), "wb") as score:
        score.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        for _, track, seek in CUES:
            score.writeframes(b"\0" * (PRE_ROLL * rate * 4))
            audio = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(seek),
                                             "-i", str(music / track), "-t", str(seconds), "-vn",
                                             "-ac", "2", "-ar", str(rate), "-f", "s16le", "-"])
            score.writeframes(audio)


def diagnostic_project(out, file_audio):
    """A scoped transport and raw-channel test, independent of the show's audio analysis."""
    sys.path.insert(0, str(ROOT / "magic"))
    import magicproj as mp
    b = mp.Builder(syphon="Night Orchard Diagnostic", size=(480, 270), audio_device="BlackHole 2ch", osc_in=19346)
    b.glob("Clock", 0, "calc", [("Increase", 1)])
    scene = b.scene("Diagnostic")
    for name, source in (("Time", "internal:Playback Time"), ("Playing", "internal:Audio/MIDI Playing"),
                         ("Left", "audio:Source 0:Volume"), ("Right", "audio:Source 1:Volume"),
                         ("Clock", "global:Clock")):
        # Magic emits changed values only. A small clock ramp makes even zero observable.
        scene.output(scene.node("OSCSender", {"IP Addr.": "127.0.0.1", "Port": "19347",
            "Message": "/orchard/probe/" + name, "Value": (source, [("Expression", "x + 0.001*frac(Clock)")])}))
    root = b.build()
    suffix = "live"
    if file_audio:
        suffix = "file"
        root = mp.add_audio(root, str(out / "audition.wav"), loop=True)
    path = out / f"transport-{suffix}.magic"
    problems = mp.check(root, out)
    if problems:
        raise ValueError(problems)
    mp.write(path, root)
    print(path)


def first_sound(udp, pump):
    print("Waiting for the first music in Magic's audition file; start file playback at the beginning.", flush=True)
    end = time.monotonic() + 100
    while time.monotonic() < end:
        pump(0.02)
        samples = defaultdict(list)
        telemetry(udp, samples)
        if max(samples["/orchard/probe/Vol"], default=0) > 0.025:
            return time.monotonic()
    raise RuntimeError("No volume onset from Magic's file playback during 100 seconds")


def telemetry(udp, samples):
    while True:
        try:
            packet, _ = udp.recvfrom(65535)
        except BlockingIOError:
            return
        for address, _, values, _ in parse_packet(packet):
            if values and isinstance(values[0], (int, float)):
                samples[address].append(float(values[0]))


def ranges(samples):
    return {name: {"messages": len(values), "min": round(min(values), 4), "max": round(max(values), 4),
                   "tail_median": round(float(np.median(values[-max(1, len(values) // 3):])), 4)}
            for name, values in sorted(samples.items())}


def receive(client, udp, seconds, out=None):
    """Sample actual new frames and telemetry on a common wall clock. Ignore the cue's settle interval."""
    from syphon.utils.raw import copy_mtl_texture_to_bytes
    from syphon_record import pump

    start = time.monotonic()
    previous = None
    saved = False
    measurements, changes = [], []
    samples = defaultdict(list)
    received = 0
    last = start
    longest_gap = 0
    deadline = start
    while time.monotonic() - start < seconds:
        pump(0.008)
        telemetry(udp, samples)
        now = time.monotonic()
        if now < deadline or not client.has_new_frame:
            continue
        deadline = now + 0.085
        texture = client.new_frame_image
        width, height = texture.width(), texture.height()
        raw = copy_mtl_texture_to_bytes(texture)
        pixels = np.frombuffer(raw, dtype=np.uint8).reshape(height, -1, 4)[:, :width, :]
        image = Image.fromarray(pixels[::-1, :, 2::-1])
        if out is not None and not saved and now - start >= seconds * 0.5:
            image.thumbnail((960, 540), Image.Resampling.LANCZOS)
            image.save(out)
            saved = True
        rgb = np.asarray(image.resize((96, 54), Image.Resampling.BOX)).astype(float)
        luma = rgb @ np.array([0.2126, 0.7152, 0.0722])
        measurements.append([luma.mean(), np.quantile(luma, 0.95) - np.quantile(luma, 0.05),
                             (luma > 9).mean(), (luma > 240).mean()])
        if previous is not None:
            changes.append(float(np.abs(previous - rgb).mean()))
        longest_gap = max(longest_gap, now - last)
        last = now
        received += 1
        previous = rgb
    if not received:
        raise RuntimeError("Magic's named Syphon server supplied zero fresh frames")
    longest_gap = max(longest_gap, time.monotonic() - last)
    mean, contrast, lit, white = np.median(measurements, axis=0)
    return {"samples": received, "size": [width, height], "luma": round(float(mean), 2),
            "p95_minus_p05": round(float(contrast), 2), "lit_share": round(float(lit), 4),
            "white_share": round(float(white), 4), "max_sample_gap_sec": round(longest_gap, 3),
            "mean_abs_rgb_step": round(float(np.mean(changes)), 3) if changes else None,
            "osc": ranges(samples)}


def sheet(looks, out):
    canvas = Image.new("RGB", (960, len(looks) // 2 * 302), "#11141a")
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(looks):
        with Image.open(out / f"{name}.png") as frame:
            frame.thumbnail((480, 270), Image.Resampling.LANCZOS)
            x, y = i % 2 * 480, i // 2 * 302
            canvas.paste(frame, (x + (480 - frame.width) // 2, y + (270 - frame.height) // 2))
            draw.text((x + 10, y + 277), name, fill="white")
    canvas.save(out / "contact-sheet.jpg", quality=92)


def send(udp, **controls):
    for name, value in controls.items():
        udp.sendto(encode_message("/orchard/" + name, [float(value)]), ("127.0.0.1", 19346))


def play_gestures(udp, cue, length, pump):
    """Perform one short scored passage on the same input Globals as the controller."""
    score = {
        "Starter": [(0.18, "HitFlare"), (0.73, "HitEcho")],
        "Build": [(0.19, "HitIris"), (0.68, "HitShards")],
        "Peak": [(0.09, "HitBlast"), (0.24, "HitShards"), (0.65, "HitSupernova"), (0.93, "ClearHits")],
        "Release": [(0.22, "HitOrbit"), (0.43, "ClearHits")],
    }
    # Give the flower-to-lathe transition and the descent enough time on screen
    # to show intermediate postures as an operator would on the physical fader.
    if cue in ("Starter", "Release"):
        events = []
        for i in range(61):
            progress = i / 60
            eased = progress * progress * (3 - 2 * progress)
            events.append((length * (0.18 + 0.46 * progress), "Opposite", eased))
    else:
        events = [(length / 2, "Opposite", 1)]
    for position, button in score[cue]:
        events.extend([(position*length, "pad/" + button, 1), (position*length + 0.095, "pad/" + button, 0)])
    start = time.monotonic()
    performed = []
    for seconds, control, value in sorted(events):
        pump(max(0, start + seconds - time.monotonic()))
        send(udp, **{control: value})
        if value and (control != "Opposite" or value == 1):
            performed.append({"seconds": round(time.monotonic()-start, 3), "control": control})
    return performed


def difference(first, second):
    def thumbnail(path):
        with Image.open(path) as image:
            return np.asarray(image.convert("RGB").resize((96, 54), Image.Resampling.BOX), dtype=float)
    return round(float(np.abs(thumbnail(first) - thumbnail(second)).mean()), 3)


def recording_metrics(movie, samples_per_second):
    """Inspect decoded output pixels inside each continuous excerpt, before the four editorial cuts."""
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(movie), "-vf", "scale=96:54",
                                   "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 54, 96, 3).astype(np.int16)
    if len(frames) < 2:
        raise RuntimeError(f"Too few decoded frames in {movie.name}")
    step = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2, 3))
    luma = frames @ np.array([0.2126, 0.7152, 0.0722])
    stasis = longest = 0
    for distance in step:
        stasis = stasis + 1 if distance < 0.05 else 0
        longest = max(stasis, longest)
    return {"decoded_frames": len(frames), "longest_static_sec": round(longest / samples_per_second, 3),
            "rgb_step_p95": round(float(np.quantile(step, 0.95)), 3),
            "max_mean_luma_jump": round(float(np.abs(np.diff(luma.mean(axis=(1, 2)))).max()), 3)}


def sync_stereo(pcm, video_start, audio_start, seconds):
    """Align the exact samples sent to BlackHole with the first recorded Syphon frame."""
    offset = int(round((video_start - audio_start) * 48000))
    frames = int(round(seconds * 48000))
    samples = np.zeros((frames, 2), dtype="<i2")
    source = np.frombuffer(pcm, dtype="<f4").reshape(-1, 2)
    skip = max(0, offset)
    pad = max(0, -offset)
    count = min(len(source) - skip, frames - pad)
    if count < frames * 0.9:
        raise RuntimeError(f"Only {count} of {frames} requested audio samples fall within the video interval")
    samples[pad:pad + count] = np.rint(np.clip(source[skip:skip + count], -1, 1) * 32767).astype("<i2")
    return samples.tobytes()


def audit_music(movie, library, seconds, cues=CUES):
    """Check the recorded audio against the original at three points per cue. Offset includes player startup latency."""
    rate = 6000

    def decode(path, start, duration):
        cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(path), "-t", str(duration), "-vn",
               "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"]
        return np.frombuffer(subprocess.check_output(cmd), dtype="<f4").astype(float)

    result = {}
    for index, (cue, track, seek) in enumerate(cues):
        recording = decode(movie, index * seconds, seconds)
        original = decode(library / track, seek - 1, seconds + 2)
        anchors = []
        for at in (1.25, seconds / 2, seconds - 1.25):
            begin = int(at * rate)
            heard = recording[begin:begin + rate // 2]
            # Original begins one second before the requested seek, giving +/- one second of search.
            source = original[begin:begin + 2 * rate + len(heard)]
            correlation = np.correlate(source, heard, mode="valid")
            sums = np.r_[0, np.cumsum(source * source)]
            norms = np.sqrt(np.maximum(sums[len(heard):] - sums[:-len(heard)], 1e-12)) * np.linalg.norm(heard)
            correlation /= np.maximum(norms, 1e-12)
            peak = int(np.argmax(correlation))
            anchors.append({"at_sec": at, "source_minus_video_ms": round((peak / rate - 1) * 1000),
                            "correlation": round(float(correlation[peak]), 3)})
        result[cue] = anchors
    return result


def record_motion(args, udp, device, first_onset):
    """Record four real-time Syphon excerpts without an audio stream. No music is copied to the project."""
    from syphon_record import pump

    macro = args.macro_studies
    holds = args.hold_b or ([row[0] for row in CUES] if macro else [])
    cues = [row for row in CUES if not holds or row[0] in holds]
    length = args.seconds if holds else min(args.seconds - 1, 9)
    cycle = (args.seconds + PRE_ROLL) * len(CUES)
    first = first_onset + cycle if first_onset is not None else None
    environment = dict(os.environ, PYTHONPATH=os.environ.get("SYPHON_PYTHONPATH", str(Path.home() / ".local/lib/python3.13/site-packages")))
    segments = []
    music = []
    target = args.out / "Night Orchard.mp4"
    with tempfile.TemporaryDirectory(prefix="orchard-video-") as temp:
        folder = Path(temp)
        player_binary = folder / "orchard-player"
        if args.local_audio:
            flags = subprocess.check_output(["pkg-config", "--cflags", "--libs", "portaudio-2.0"], text=True).split()
            subprocess.run(["cc", "-std=c11", str(ROOT / "tools/orchard_music_player.c"),
                            *flags, "-o", str(player_binary)], check=True)
        for index, (cue, path, seek) in enumerate(cues):
            chapter = CUES.index((cue, path, seek))
            face = float(cue == "Release") if macro else float(bool(holds))
            send(udp, Chapter=chapter / 3, Opposite=face, MotionSpeed=0.55, React=1,
                 Structure=1.0 if macro else 0.5)
            if holds:
                pump(0.8)
            armed, flag = folder / f"{index}.ready", folder / f"{index}.start"
            movie = folder / f"{index}.mp4"
            recorder = subprocess.Popen([sys.executable, str(ROOT / "tools/syphon_record.py"), "--app", "Magic",
                                         "--server", "Night Orchard Rehearsal", "--ready", str(armed), "--flag", str(flag),
                                         "--seconds", str(length), "--fps", "24", "--size", "960x540",
                                         "--vflip", "--wall-clock", "--crf", "20", "--out", str(movie)], env=environment,
                                        stdout=subprocess.PIPE, text=True)
            player = None
            try:
                expiry = time.monotonic() + 18
                while not armed.exists():
                    if recorder.poll() is not None or time.monotonic() >= expiry:
                        raise RuntimeError(f"{cue}: could not arm the Syphon recorder")
                    pump(0.05)
                if args.local_audio:
                    raw_audio = folder / f"{index}.f32"
                    subprocess.run(["ffmpeg", "-v", "error", "-ss", str(seek), "-i", str(args.music / path),
                                    "-t", str(length + 1), "-vn", "-ac", "2", "-ar", "48000", "-f", "f32le",
                                    str(raw_audio)], check=True)
                if device is None:
                    if index == 0:
                        while first < time.monotonic() - 0.1:
                            first += cycle
                    pump(max(0, first + index * (PRE_ROLL + args.seconds) - time.monotonic()))
                elif args.local_audio:
                    player = subprocess.Popen([str(player_binary), str(raw_audio)], stdout=subprocess.PIPE, text=True)
                    # Core Audio device startup can take over a second on a busy machine.
                    # Arm the picture on the first DAC timestamp, not the process launch.
                    if not select.select([player.stdout], [], [], 12)[0]:
                        raise RuntimeError(f"{cue}: BlackHole supplied no start timestamp")
                    timestamp = player.stdout.readline().strip()
                    if not timestamp:
                        raise RuntimeError(f"{cue}: BlackHole closed before sample zero")
                    audio_start = float(timestamp)
                else:
                    player = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(seek), "-re",
                                               "-i", str(args.music / path), "-t", str(length), "-vn", "-ac", "2",
                                               "-ar", "48000", "-f", "audiotoolbox", "-audio_device_index", device, "-"])
                flag.touch()
                if args.play_buttons:
                    gestures = play_gestures(udp, cue, length, pump)
                elif not holds:
                    pump(length / 2)
                    send(udp, Opposite=1)
                raw, _ = recorder.communicate(timeout=length + 12)
                if recorder.returncode or not movie.exists():
                    raise RuntimeError(f"{cue}: Syphon recording failed")
                stats = json.loads(raw)
                if args.local_audio:
                    if player is None:
                        raise RuntimeError("A clock-matched listening copy requires the live BlackHole playback path")
                    if player.wait(timeout=8):
                        raise RuntimeError(f"{cue}: clocked audio playback failed")
                    music.append(sync_stereo(raw_audio.read_bytes(), stats["start_monotonic"], audio_start, length))
                elif player is not None and player.wait(timeout=8):
                    raise RuntimeError(f"{cue}: audio playback failed")
                if stats["new_frames"] < length:
                    raise RuntimeError(f"{cue}: too few fresh Syphon frames to publish the recording")
                pixels = recording_metrics(movie, 24)
                if pixels["longest_static_sec"] > 1.0:
                    raise RuntimeError(f"{cue}: captured picture held for {pixels['longest_static_sec']} seconds")
                if args.local_audio:
                    pixels["audio_start_minus_video_ms"] = round((audio_start - stats["start_monotonic"]) * 1000, 2)
                segments.append({"cue": cue, **pixels, **{key: stats[key] for key in ("new_frames", "repeats", "frames", "seconds_wall")}})
                if args.play_buttons:
                    segments[-1]["gestures"] = gestures
                print(f"Recorded {cue} from Syphon", flush=True)
            finally:
                for process in (player, recorder):
                    if process is not None and process.poll() is None:
                        process.terminate()
                        process.wait(timeout=6)
        concat = folder / "segments.txt"
        concat.write_text("".join(f"file '{i}.mp4'\n" for i in range(len(segments))))
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "1",
                        "-i", str(concat), "-map", "0:v:0", "-an", "-c:v", "copy", "-movflags", "+faststart",
                        str(target)], check=True)
        if args.local_audio:
            args.local_audio.mkdir(parents=True, exist_ok=True)
            with wave.open(str(folder / "performance.wav"), "wb") as stereo:
                stereo.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
                for pcm in music:
                    stereo.writeframes(pcm)
            local = args.local_audio / "Night Orchard with music.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(target), "-i",
                            str(folder / "performance.wav"), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                            "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(local)], check=True)
    report = {"file": target.name, "audio_streams": 0, "segments": segments}
    if args.local_audio:
        report["local_audio_match"] = audit_music(local, args.music, length, cues)
    return report


def audio_peak(block, name):
    return block["osc"].get("/orchard/probe/" + name, {}).get("max")


def live(args, profile):
    # Use the repo's Syphon wheel and the verify venv's NumPy and Pillow together.
    sys.path.append(os.environ.get("SYPHON_PYTHONPATH", str(Path.home() / ".local/lib/python3.13/site-packages")))
    import syphon
    from syphon_record import find, pump

    server = "Night Orchard Rehearsal"
    device = None if args.file_playback else blackhole_device()
    report = {"server": server + " - Magic", "audio_source": "Magic stereo audition file" if args.file_playback else "BlackHole 2ch", "excerpt_analysis": profile,
              "silence": {}, "music": {}, "failures": []}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.bind(("127.0.0.1", 19347))
        udp.setblocking(False)
        client = syphon.SyphonMetalClient(find("Magic", server))
        player, onset = None, None
        try:
            for index, (cue, path, start) in enumerate(CUES):
                send(udp, Chapter=index / 3, MotionSpeed=0, React=1, Opposite=0)
                # Allow previous sound and the manual face crossfade to settle.
                pump(1.5)
                telemetry(udp, defaultdict(list))
                for face in range(2):
                    name = f"{cue}-{'AB'[face]}"
                    send(udp, Opposite=face)
                    pump(0.65)
                    telemetry(udp, defaultdict(list))
                    report["silence"][name] = receive(client, udp, 1.4, args.out / f"{name}-silent.png")

                send(udp, Opposite=0)
                pump(0.65)
                if args.file_playback:
                    if index == 0:
                        onset = first_sound(udp, pump)
                    else:
                        pump(max(0, onset + index * (args.seconds + PRE_ROLL) - time.monotonic()))
                else:
                    player = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-re", "-ss", str(start),
                                               "-i", str(args.music / path), "-t", str(args.seconds), "-vn", "-ac", "2",
                                               "-ar", "48000", "-f", "audiotoolbox", "-audio_device_index", device, "-"])
                for face in range(2):
                    name = f"{cue}-{'AB'[face]}"
                    send(udp, Opposite=face)
                    pump(0.65)
                    # Exclude the preceding face's messages from this sample.
                    telemetry(udp, defaultdict(list))
                    block = receive(client, udp, args.seconds / 2 - 0.75, args.out / f"{name}.png")
                    block["silent_to_music_rgb_delta"] = difference(args.out / f"{name}-silent.png", args.out / f"{name}.png")
                    report["music"][name] = block
                    if block["lit_share"] < 0.015 or block["p95_minus_p05"] < 5:
                        report["failures"].append(f"{name}: program frame too dark or flat")
                    if block["silent_to_music_rgb_delta"] < 0.5:
                        report["failures"].append(f"{name}: fixed-clock music frame resembles silence")
                    if (block["mean_abs_rgb_step"] or 0) < 0.1:
                        report["failures"].append(f"{name}: no visible motion with music")
                    drives = [audio_peak(block, n) for n in ("Vol", "BassDrive", "KickDrive", "SnareDrive", "HatDrive")]
                    if not any(v is not None and v > 0.03 for v in drives):
                        report["failures"].append(f"{name}: no changing Magic audio telemetry")
                    clock = block["osc"].get("/orchard/probe/TravelClock")
                    if clock and clock["max"] - clock["min"] > 0.02:
                        report["failures"].append(f"{name}: travel clock moved during the fixed-clock comparison")
                    print(f"{name}: {block['samples']} frames sampled; silence/music RGB delta "
                          f"{block['silent_to_music_rgb_delta']}; Magic audio peaks {drives}", flush=True)
                if player is not None and player.wait(timeout=8):
                    raise RuntimeError(f"BlackHole playback failed on {path}")
                player = None
                report["music"][f"{cue}-B"]["opposite_rgb_delta"] = delta = difference(
                    args.out / f"{cue}-A.png", args.out / f"{cue}-B.png")
                if delta < 4:
                    report["failures"].append(f"{cue}: A and B program frames resemble one another")
                (args.out / "live.json").write_text(json.dumps(report, indent=2) + "\n")
            names = list(report["music"])
            # Each branch must have its own signature even while all motion clocks are held.
            report["closest_silent_look"] = {}
            for name in names:
                delta, other = min((difference(args.out / f"{name}-silent.png", args.out / f"{other}-silent.png"), other)
                                   for other in names if name != other)
                report["closest_silent_look"][name] = {"look": other, "mean_abs_rgb_delta": delta}
                if delta < 2:
                    report["failures"].append(f"{name}: silent frame duplicates {other}")
            sheet(names, args.out)
            if args.record and not report["failures"]:
                report["motion_recording"] = record_motion(args, udp, device, onset)
        finally:
            if player is not None and player.poll() is None:
                player.terminate()
                player.wait(timeout=8)
            send(udp, Chapter=0, Opposite=0, Structure=0.5, MotionSpeed=0.5, React=1)
            client.stop()
    return report


def macro_check(out):
    """Hold the clock and audio still. Check both MacroFocus routes and return to the B look."""
    sys.path.append(os.environ.get("SYPHON_PYTHONPATH", str(Path.home()/".local/lib/python3.13/site-packages")))
    import syphon
    from syphon_record import find, pump

    result = {"looks": {}, "failures": []}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.bind(("127.0.0.1", 19347))
        udp.setblocking(False)
        client = syphon.SyphonMetalClient(find("Magic", "Night Orchard Rehearsal"))
        try:
            for cue, chapter, face in (("Drosera", 0, 0), ("Relief", 1/3, 0), ("Fold", 2/3, 0), ("Aurelia", 1, 1)):
                send(udp, Chapter=chapter, React=0, MotionSpeed=0, Opposite=face, Structure=0.5)
                pump(1.6)
                for name, structure, stop in (("wide", .5, face), ("macro", 1, face),
                                              ("return", 1, 1-face), ("opposite", .5, 1-face)):
                    send(udp, Opposite=stop, Structure=structure)
                    pump(1.25)
                    key = cue+"-"+name
                    block = receive(client, udp, 2.0, out/(key+".png"))
                    result["looks"][key] = block
                    if block["lit_share"] < 0.015 or block["p95_minus_p05"] < 5:
                        result["failures"].append(key+" has no readable program picture")
                wide_delta = difference(out/(cue+"-wide.png"), out/(cue+"-macro.png"))
                return_delta = difference(out/(cue+"-return.png"), out/(cue+"-opposite.png"))
                result[cue] = {"macro_delta": wide_delta, "opposite_return_delta": return_delta}
                if wide_delta < 4 or return_delta > 2:
                    result["failures"].append(cue+" macro selection or return differs from expected")
        finally:
            send(udp, Chapter=0, Opposite=0, Structure=0.5, MotionSpeed=0.5, React=1)
            client.stop()
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("profile", "score", "diagnostic", "live", "record", "macro-check"))
    p.add_argument("--music", type=Path, default=MUSIC)
    p.add_argument("--seconds", type=float, default=12, help="audition seconds per excerpt, split between paired looks")
    p.add_argument("--out", type=Path, help="directory for JSON and captured frames")
    p.add_argument("--file-playback", action="store_true", help="synchronize to the audition WAV playing inside Magic")
    p.add_argument("--record", action="store_true", help="after a passing test, capture four moving Syphon excerpts without audio")
    p.add_argument("--local-audio", type=Path, help="save a second local-only MP4 with clock-matched BlackHole stereo")
    p.add_argument("--play-buttons", action="store_true", help="perform the edition II button score in the recording")
    p.add_argument("--hold-b", choices=[row[0] for row in CUES], nargs="+",
                   help="record these opposite looks continuously for --seconds on their own music")
    p.add_argument("--macro-studies", action="store_true", help="record all four material studies with Structure fully up")
    args = p.parse_args()
    if args.macro_studies and (args.command != "record" or args.hold_b or args.play_buttons):
        p.error("--macro-studies requires a continuous record run")
    if args.hold_b and (args.command != "record" or args.play_buttons):
        p.error("--hold-b requires record with a continuous look")
    if args.seconds < 6:
        p.error("--seconds must be at least 6")
    if args.local_audio and (args.file_playback or (args.command != "record" and not args.record)):
        p.error("--local-audio needs live BlackHole playback with record or --record")
    if args.play_buttons and args.command != "record" and not args.record:
        p.error("--play-buttons needs record or --record")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    if args.command == "diagnostic":
        if not args.out:
            p.error("diagnostic requires the score's local --out directory")
        diagnostic_project(args.out, args.file_playback)
        return 0
    if args.command == "macro-check":
        if not args.out:
            p.error("macro-check requires --out")
        result = macro_check(args.out)
        (args.out/"macro-check.json").write_text(json.dumps(result, indent=2)+"\n")
        print(json.dumps({k: v for k, v in result.items() if k != "looks"}, indent=2))
        return int(bool(result["failures"]))
    profile = excerpts(args.music, args.seconds)
    if args.command == "record":
        if not args.out or args.file_playback:
            p.error("record requires --out and live BlackHole playback")
        sys.path.append(os.environ.get("SYPHON_PYTHONPATH", str(Path.home() / ".local/lib/python3.13/site-packages")))
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            try:
                report = record_motion(args, udp, blackhole_device(), None)
            finally:
                send(udp, Chapter=0, Opposite=0, Structure=0.5, MotionSpeed=0.5, React=1)
        (args.out / "motion.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
        return 0
    if args.command == "score":
        if not args.out:
            p.error("score requires a local scratch --out directory for the private rehearsal audio")
        wavefile = args.out / "audition.wav"
        write_score(args.music, args.seconds, wavefile)
        print(wavefile)
        return 0
    if args.command == "profile":
        report = {"excerpt_analysis": profile}
    else:
        if not args.out:
            p.error("live requires --out")
        report = live(args, profile)
    print(json.dumps(report, indent=2))
    if args.out:
        (args.out / (args.command + ".json")).write_text(json.dumps(report, indent=2) + "\n")
    return 1 if report.get("failures") else 0


if __name__ == "__main__":
    raise SystemExit(main())
