"""Record a simultaneous Old / New performance from the already-loaded paired Magic probe.

    .venv/bin/python tools/orchard_echo_comparison.py --scene echo
    .venv/bin/python tools/orchard_echo_comparison.py --scene destroyer

Each frame contains both versions of one subject. The probe feeds them the same
Globals. A single stereo playback through BlackHole supplies the live analyzer
and the DAC-timestamped local listening copy. Controls use the rehearsal ports.
"""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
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
from PIL import Image, ImageDraw, ImageFont

from orchard_space_rehearsal import CINEMA_TRACKS, EDITION5, FPS, RATE, score_pcm
from showcase_rehearsal import MUSIC, ROOT, send, sync_stereo, telemetry


SHOTS = {"echo": CINEMA_TRACKS[1], "destroyer": CINEMA_TRACKS[0]}
MOMENTS = (1., 5.5, 10., 16.5, 20., 25.5)
SECONDS = 28
METERS = ("Zoom", "FaceMix", "LaserLevel", "TravelClock", "Vol", "BassDrive", "KickDrive")
FF = ["ffmpeg", "-nostdin", "-v", "error"]


def score(pcm):
    """Locate bass attacks near editorial cue points using the exact stereo samples to be played."""
    stereo = np.memmap(pcm, dtype="<f4", mode="r").reshape(-1, 2)
    hop, window = 480, 2048
    frames = np.lib.stride_tricks.sliding_window_view(stereo.mean(axis=1), window)[::hop]
    bands = np.abs(np.fft.rfft(frames * np.hanning(window), axis=1))[:, 2:8]
    attacks = np.maximum(0, np.diff(np.log1p(bands), axis=0)).mean(axis=1)
    times = (np.arange(len(attacks))*hop + hop + window/2)/RATE

    def hit(near):
        indices = np.flatnonzero(abs(times-near) < .35)
        return round(float(times[indices[np.argmax(attacks[indices])]]), 3)

    # Time, Zoom, Opposite, LaserLevel. MotionSpeed is constant: the first
    # 11 seconds let a viewer follow the subject with the lens held still.
    return [(0., .38, .12, .42), (hit(11.5), .38, .12, .42),
            (hit(16), .60, .35, .48), (hit(19), .60, .85, .86),
            (hit(21), .60, .85, .86), (hit(25.5), .36, .24, .28), (SECONDS, .36, .24, .28)]


def controls_at(t, cues):
    for a, b in zip(cues, cues[1:]):
        if t <= b[0]:
            p = np.clip((t-a[0])/(b[0]-a[0]), 0, 1)
            eased = p*p*(3-2*p)
            return dict(zip(("Zoom", "Opposite", "LaserLevel"),
                            (round(float(x+eased*(y-x)), 5) for x, y in zip(a[1:], b[1:]))))
    return dict(zip(("Zoom", "Opposite", "LaserLevel"), cues[-1][1:]))


def launch(stack, argv, **kwargs):
    process = subprocess.Popen(argv, **kwargs)

    def stop():
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    stack.callback(stop)
    return process


def receive(udp, last, history):
    batch = defaultdict(list)
    telemetry(udp, batch)
    now = time.monotonic()
    for name in METERS:
        values = batch.get("/orchard/probe/"+name, ())
        if values:
            last[name] = values[-1]
            history[name].extend((now, v) for v in values)


def capture(args, folder, pcm, cues):
    flags = subprocess.check_output(["pkg-config", "--cflags", "--libs", "portaudio-2.0"], text=True).split()
    player = folder/"player"
    subprocess.run(["cc", "-std=c11", str(ROOT/"tools/orchard_music_player.c"), *flags, "-o", str(player)], check=True)
    data = defaultdict(list)
    latest = {}
    timeline = []
    raw = folder/"capture.mp4"
    flag, ready = folder/"go", folder/"ready"
    with ExitStack() as stack:
        udp = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
        udp.bind(("127.0.0.1", 19347))
        udp.setblocking(False)
        bridge = launch(stack, [sys.executable, str(ROOT/"tools/orchard_audio_input.py"), "--port", "19346"])
        env = dict(os.environ, PYTHONPATH=os.environ.get("SYPHON_PYTHONPATH", str(Path.home()/".local/lib/python3.13/site-packages")))
        recorder = launch(stack, [sys.executable, str(ROOT/"tools/syphon_record.py"), "--app", "Magic", "--server", args.server,
                                  "--ready", str(ready), "--flag", str(flag), "--fps", str(FPS), "--seconds", str(SECONDS),
                                  "--size", "1920x1080", "--vflip", "--wall-clock", "--crf", "17", "--out", str(raw)],
                          stdout=subprocess.PIPE, text=True, env=env)
        deadline = time.monotonic()+24
        lens_defaults = dict(Aperture=.42, FocusPlane=.50, ChromaticAberration=.26, WorldSeed=.37)
        # Initialize linked OSC inputs and force a changed-only response from the zoom sender.
        while not ready.exists():
            send(udp, Zoom=.44, Opposite=.32, LaserLevel=.3, React=1, MotionSpeed=.54, Structure=.5, ArchiveMix=0, **lens_defaults)
            receive(udp, latest, data)
            if recorder.poll() is not None or bridge.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("The named comparison Syphon server or BlackHole bridge did not arm")
            time.sleep(.09)
        send(udp, **controls_at(0, cues), **lens_defaults)
        deadline = time.monotonic()+3
        while time.monotonic() < deadline:
            receive(udp, latest, data)
            if (abs(latest.get("Zoom", -1)-.38) < .01 and abs(latest.get("FaceMix", -1)-.12) < .02
                    and abs(latest.get("LaserLevel", -1)-.42) < .02):
                break
            time.sleep(.015)
        else:
            raise RuntimeError(f"Shared comparison controls did not settle: {latest}")
        source = launch(stack, [str(player), str(pcm)], stdout=subprocess.PIPE, text=True)
        if not select.select([source.stdout], [], [], 12)[0]:
            raise RuntimeError("BlackHole supplied no DAC timestamp")
        audio_start = float(source.stdout.readline().strip())
        flag.touch()
        next_score = next_sample = 0.
        previous = {}
        while (t := time.monotonic()-audio_start) < SECONDS:
            receive(udp, latest, data)
            if t >= next_score:
                values = controls_at(t, cues)
                if values != previous:
                    send(udp, **values)
                    previous = values
                next_score = t+1/30
            if t >= next_sample:
                timeline.append((time.monotonic(), dict(latest)))
                next_sample = t+.1
            time.sleep(.007)
        result, _ = recorder.communicate(timeout=18)
        if recorder.returncode or source.wait(timeout=8) or bridge.poll() is not None:
            raise RuntimeError("Live playback, capture, or audio analysis ended unexpectedly")
    stats = json.loads(result)
    start = stats.pop("start_monotonic")
    stats.pop("out", None)
    stats["audio_start_minus_capture_ms"] = round((audio_start-start)*1000, 2)
    meters = {}
    for name in METERS:
        heard = [v for t, v in data[name] if start <= t < start+SECONDS]
        meters[name] = {"count": len(heard), "min": round(min(heard), 4) if heard else None,
                        "max": round(max(heard), 4) if heard else None}
    trace = [{"video_sec": round(t-start, 3), **{k:round(v, 4) for k, v in values.items()}}
             for t, values in timeline if start <= t < start+SECONDS]
    return raw, stats, meters, trace, start, audio_start


def picture_metrics(movie, crop):
    """Read unlabelled frames. Compare two panels in the same GPU texture and consecutive frames within each."""
    rgb = subprocess.check_output(FF+["-i", str(movie), "-an", "-vf", crop+",scale=192:54:flags=area",
                                      "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    frames = np.frombuffer(rgb, np.uint8).reshape(-1, 54, 192, 3).astype(np.float32)
    if len(frames) != SECONDS*FPS:
        raise RuntimeError(f"Expected {SECONDS*FPS} frames, got {len(frames)}")
    left, right = np.split(frames, 2, axis=2)
    delta = np.abs(left-right).mean(axis=(1, 2, 3))
    result = {"frames": len(frames), "median_delta_between_sides": round(float(np.median(delta)), 3),
              "p05_delta_between_sides": round(float(np.quantile(delta, .05)), 3)}

    def longest(mask):
        idx = np.flatnonzero(mask)
        return round(max(map(len, np.split(idx, np.flatnonzero(np.diff(idx)>1)+1)))/FPS, 3)

    for name, side in (("Old", left), ("New", right)):
        luma = side @ np.array([.2126, .7152, .0722], np.float32)
        brightness = luma.mean(axis=(1, 2))
        changes = np.abs(np.diff(side, axis=0)).mean(axis=(1, 2, 3))
        held = np.abs(side[:10*FPS:FPS]-side[0]).mean(axis=(1, 2, 3))
        result[name] = {"median_luma": round(float(np.median(brightness)), 2), "min_luma": round(float(brightness.min()), 2),
                        "longest_black_sec": longest(brightness < 1.5), "longest_static_sec": longest(changes < .05),
                        "median_frame_change": round(float(np.median(changes)), 3),
                        "held_camera_delta_from_first_frame_at_each_second": held.round(3).astype(float).tolist()}
    return result


def labels(title, destination):
    image = Image.new("RGBA", (1920, 540))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=21)
    for x, version in ((32, "Old"), (992, "New")):
        draw.text((x, 507), version+"   /   "+title, fill="#eeeee9", font=font)
    image.save(destination)


def export(raw, crop, seconds, audio, name, folder, public, local):
    overlay = folder/"labels.png"
    labels(name, overlay)
    # Center each full 16:9 picture in a 960 px column with a 36 px label margin.
    graph = ("[0:v]"+crop+",scale=1792:504:flags=lanczos,setsar=1,split[a][b];"
             "[a]crop=896:504:0:0,pad=960:540:32:0:#111319[l];"
             "[b]crop=896:504:896:0,pad=960:540:32:0:#111319[r];"
             "[l][r]hstack[pair];[pair][1:v]overlay[video]")
    subprocess.run(FF+["-y","-i",str(raw),"-i",str(overlay),"-filter_complex",graph,"-map","[video]","-an",
                       "-c:v","libx264","-threads","4","-preset","fast","-crf","18","-pix_fmt","yuv420p",
                       "-movflags","+faststart",str(public)],check=True)
    heard = folder/"heard.wav"
    with wave.open(str(heard), "wb") as out:
        out.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        out.writeframes(audio)
    subprocess.run(FF+["-y","-i",str(public),"-i",str(heard),"-map","0:v:0","-map","1:a:0",
                       "-c:v","copy","-c:a","aac","-b:a","256k","-t",str(seconds),"-movflags","+faststart",str(local)],check=True)


def audio_audit(movie, aligned):
    """Check AAC sync against the PCM that actually went to the interface, without opening the song again."""
    rated = np.frombuffer(aligned, "<i2").reshape(-1, 2).mean(axis=1)
    source = rated.reshape(-1, 8).mean(axis=1)
    decoded = subprocess.check_output(FF+["-i",str(movie),"-vn","-ac","1","-ar","6000","-f","f32le","-"])
    samples = np.frombuffer(decoded, "<f4").astype(float)
    points = []
    for at in (2, SECONDS/2, SECONDS-2):
        i = int(at*6000)
        ear = samples[i:i+3000]
        reference = source[i-600:i+3600]
        sums = np.r_[0., np.cumsum(reference**2)]
        norms = (sums[3000:]-sums[:-3000]).clip(min=1e-9)**.5 * np.linalg.norm(ear)
        similarity = np.correlate(reference, ear, mode="valid")/np.maximum(norms, 1e-9)
        p = int(np.argmax(similarity))
        points.append({"at_sec": at, "lag_ms": round((p-600)/6, 2), "correlation": round(float(similarity[p]), 4)})
    return points


def motion_sheet(raw, crop, title, trace, out):
    sheet = Image.new("RGB", (960, 306*len(MOMENTS)), "#111319")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16)
    for row, t in enumerate(MOMENTS):
        sample = min(trace, key=lambda r: abs(r["video_sec"]-t))
        buf = subprocess.check_output(FF+["-ss",str(t),"-i",str(raw),"-an","-frames:v","1","-vf",crop+",scale=960:270",
                                           "-pix_fmt","rgb24","-f","rawvideo","-"])
        sheet.paste(Image.frombytes("RGB",(960,270),buf), (0, row*306))
        for column, version in enumerate(("Old", "New")):
            caption = f"{version} / {title}    {t:04.1f} s    Zoom {sample['Zoom']:.2f}"
            draw.text((column*480+10, row*306+277), caption, font=font, fill="#eeeee9")
    sheet.save(out, quality=94)


def cover(folder):
    image = Image.new("RGB", (960, 612))
    for row, (name, t) in enumerate((("Echo Sounding", 20.), ("Destroyer Passage", 1.))):
        with Image.open(folder/(name+" comparison.jpg")) as sheet:
            top = MOMENTS.index(t)*306
            image.paste(sheet.crop((0, top, 960, top+306)), (0, row*306))
    image.save(folder/"Ice and orbit.jpg", quality=95)


def check_player(folder):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                                     headless=True, args=["--mute-audio"])
        page = browser.new_page()
        page.goto((folder/"comparisons.html").resolve().as_uri(), wait_until="domcontentloaded")
        videos = page.locator("video")
        for video in videos.all():
            duration = int(video.get_attribute("data-seconds"))
            video.evaluate("v => v.play()")
            page.wait_for_function("v => !v.paused && v.currentTime > 0", arg=video.element_handle())
            info = video.evaluate("v => [v.duration, v.videoWidth, v.videoHeight, v.currentSrc, v.paused]")
            if info[:3] != [duration, 1920, 540] or "with%20music.mp4" not in info[3] or info[4]:
                raise ValueError(f"Paired music player failed: {info}")
        assert videos.count() == 3 and videos.first.evaluate("v => v.paused")
        page.locator("#replay-bend").click()
        page.wait_for_function("() => { const v = document.querySelector('#bend'); return !v.paused && v.currentTime >= 53 && v.currentTime < 55; }")
        assert videos.last.evaluate("v => v.paused")
        browser.close()


def project_identity(project, scene):
    """Check the two program branches actually share their camera, clock and sound."""
    import magicproj as mp
    import night_orchard as show
    graph = mp.read(project)
    old = show.COMPARISONS[scene][1].stem+"Lens"
    new = show.CINEMA_SCENES[SHOTS[scene][0]].stem+"Lens"
    nodes = graph.findall(".//Node[@isfFilename]")
    branches = {}
    names = ("MotionClock", "LensZoom", "Opposite", "Bass", "Kick", "Snare", "Hats", "Energy", "Width")
    for prefix, stem in (("old",old),("new",new)):
        node = next(n for n in nodes if Path(n.get("isfFilename")).stem==stem)
        path = Path(node.get("isfFilename"))
        branches[prefix]={"source":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                          "inputs":{key:mp.describe_source(mp.param(node,key),graph) for key in names}}
    if branches["old"]["inputs"] != branches["new"]["inputs"]:
        raise ValueError("Paired shader camera, sound or clock bindings differ")
    return {"project_sha256":hashlib.sha256(project.read_bytes()).hexdigest(), **branches}


def run(args):
    identity = project_identity(args.project, args.scene) if args.project else None
    track = SHOTS[args.scene]
    title = track[0]
    public = args.out/(title+" comparison.mp4")
    local = args.local_audio/(title+" comparison with music.mp4")
    args.out.mkdir(parents=True, exist_ok=True)
    args.local_audio.mkdir(parents=True, exist_ok=True)
    crop = "crop=iw:ih/2:0:ih/4" if args.layout == "letterbox" else "null"
    with tempfile.TemporaryDirectory(prefix="night-orchard-pair-") as tmp:
        folder = Path(tmp)
        pcm = score_pcm(folder, args.music, SECONDS, (track,), 1)
        cues = score(pcm)
        raw, stats, meters, trace, start, audio_start = capture(args, folder, pcm, cues)
        picture = picture_metrics(raw, crop)
        audio = sync_stereo(pcm.read_bytes(), start, audio_start, SECONDS)
        export(raw, crop, SECONDS, audio, title, folder, public, local)
        sync = audio_audit(local, audio)
        motion_sheet(raw, crop, title, trace, args.out/(title+" comparison.jpg"))
        report = {"scene": title, "track": track[1], "source_start_seconds": track[2], "duration_seconds": SECONDS,
                  "source_pcm_sha256": hashlib.sha256(pcm.read_bytes()).hexdigest(), "layout": args.layout,
                  "capture_server": args.server, "old": "left", "new": "right", "syphon": stats, "picture": picture,
                  "score_columns": ["source_sec", "Zoom", "Opposite", "LaserLevel"], "score": cues,
                  "source_to_export_sync": sync, "shared_magic_meters": meters, "shared_magic_trace": trace}
    failed = []
    if stats["new_frames"] < SECONDS*FPS*.65:
        failed.append("fewer than 65% fresh Syphon frames")
    if picture["p05_delta_between_sides"] < .8:
        failed.append("panels too similar")
    for name in ("Old", "New"):
        if picture[name]["longest_black_sec"] > .3 or picture[name]["longest_static_sec"] > 1.:
            failed.append(name+" dark or held")
    for name in METERS:
        values = meters[name]
        if not values["count"] or values["max"]-values["min"] < .015:
            failed.append(name+" range")
    if not trace or any(abs(r.get("Zoom", -1)-.38) > .012 for r in trace if .25 < r["video_sec"] < 10.75):
        failed.append("establishing camera hold")
    if min(s["correlation"] for s in sync) < .80 or max(abs(s["lag_ms"]) for s in sync) > 25:
        failed.append("listening copy sync")
    if identity:
        report["paired_project"] = identity
        if identity != project_identity(args.project,args.scene):
            failed.append("project sources changed during take")
    report["failures"] = failed
    (args.out/(title+" comparison.json")).write_text(json.dumps(report, indent=2)+"\n")
    if failed:
        raise RuntimeError(", ".join(failed))
    print(f"{title}: {stats['new_frames']} fresh frames; {public}; {local}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project",type=Path,help="check shared input bindings and record shader hashes for the loaded probe")
    parser.add_argument("--scene", choices=tuple(SHOTS), default="echo")
    parser.add_argument("--server", default="Night Orchard Echo Comparison")
    parser.add_argument("--layout", choices=("letterbox", "full"), default="letterbox",
                        help="center half-height of a 16:9 program or full active height, before extracting the 32:9 pair")
    parser.add_argument("--music", type=Path, default=MUSIC)
    parser.add_argument("--out", type=Path, default=EDITION5/"review")
    parser.add_argument("--local-audio", type=Path, default=EDITION5.parent/"review/local"/EDITION5.name)
    parser.add_argument("--cover", action="store_true", help="extract both reviewed Old/New frames into one sheet")
    parser.add_argument("--check-player", action="store_true", help="verify both local music films in the browser")
    args = parser.parse_args()
    if args.cover:
        cover(args.out)
    elif args.check_player:
        check_player(args.out)
    else:
        run(args)
