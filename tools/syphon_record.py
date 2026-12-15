#!/usr/bin/env python3.13
"""Records a Syphon server to an H.264 file, as a viewer gets it: the newest frame every 1/fps s of wall time (a slow
sender shows as repeated frames), raw BGRA piped into ffmpeg, scaled and encoded there.

    PYTHONPATH=~/.local/lib/python3.13/site-packages python3.13 tools/syphon_record.py \\
        --app Blender --server CAM_OUT --seconds 90 --fps 30 --size 960x540 --out docs/video/x.mp4 [--flag FILE] [--vflip]

--flag waits until FILE exists and starts recording then (a scene job writes it when its flight starts). The client
reads with the same calls as magicproj.py grab. Prints one JSON line: frames written, new frames seen, repeats."""
import argparse
from collections import deque
import ctypes
import json
import os
import subprocess
import sys
import threading
import time

FFMPEG = "/opt/homebrew/bin/ffmpeg"


def pump(s):
    import objc
    from Foundation import NSDate, NSRunLoop
    with objc.autorelease_pool():
        NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(s))


def find(app, server, timeout=15.0):
    import syphon
    d = syphon.SyphonServerDirectory()
    end = time.time() + timeout
    while time.time() < end:
        pump(0.2)
        for desc in d.servers:
            if desc.app_name == app and (not server or desc.name == server):
                return desc
    raise SystemExit("no Syphon server %s / %s" % (app, server))


def wall_capture(read, output, initial, initial_time, fps, frames, *, queue_frames=None):
    """Sample on the Cocoa thread while an independent CFR writer handles encoder backpressure."""
    start = time.perf_counter()
    end = start + frames / fps
    # Preserve timestamped startup frames while VideoToolbox opens its encoder.
    # Storage grows on demand. The native caller also imposes a byte ceiling.
    pending = deque(maxlen=queue_frames or max(8, round(3 * fps)))
    lock = threading.Lock()
    errors = []
    dropped = 0
    ages = []
    fresh_slots = []
    write_lag = 0.

    def present():
        nonlocal write_lag
        source_time, picture = initial_time, initial
        try:
            for slot in range(frames):
                due = start + slot / fps
                delay = due - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
                with lock:
                    previous = source_time
                    while pending and pending[0][0] <= due:
                        source_time, picture = pending.popleft()
                if source_time != previous:
                    fresh_slots.append(slot)
                ages.append(round(1000 * (due - source_time)))
                write_lag = max(write_lag, time.perf_counter() - due)
                output.write(picture)
        except Exception as error:
            errors.append(error)

    writer = threading.Thread(target=present, name="CFR encoder")
    writer.start()
    next_read = start
    readbacks = 0
    try:
        while time.perf_counter() < end and not errors:
            until = min(end, next_read) - time.perf_counter()
            if until > 0:
                pump(min(.004, until))
                continue
            picture = read()
            arrived = time.perf_counter()
            if picture is not None and arrived < end:
                with lock:
                    dropped += len(pending) == pending.maxlen
                    pending.append((arrived, picture))
                readbacks += 1
            next_read = start + (int((arrived - start) * fps) + 1) / fps
    finally:
        acquisition = time.perf_counter() - start
        writer.join()
    if errors:
        raise errors[0]
    diagnostics = dict(frame_age_ms=ages, fresh_slots=fresh_slots)
    stats = dict(readbacks=readbacks, buffer_overruns=dropped, max_writer_lag_ms=round(1000*write_lag, 1))
    return start, acquisition, len(fresh_slots), diagnostics, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", default="Blender")
    ap.add_argument("--server", default="CAM_OUT")
    ap.add_argument("--seconds", type=float, default=90.0)
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--size", default="960x540")
    ap.add_argument("--out", required=True)
    ap.add_argument("--wall-clock", action="store_true", help="hold the last picture across missed capture deadlines")
    ap.add_argument("--flag")
    ap.add_argument("--frame-times", default=os.environ.get("SYPHON_FRAME_TIMES"), help="optional per-slot capture age and arrival JSON")
    ap.add_argument("--ready", help="touch this file once the live texture is available")
    ap.add_argument("--vflip", action="store_true")
    ap.add_argument("--crf", default="23")
    ap.add_argument("--hardware-bitrate", default="8M", help="target bitrate for the hardware H.264 encoder")
    ap.add_argument("--hardware-h264", action="store_true", help="use the Mac's hardware encoder for native 1080p captures")
    a = ap.parse_args()
    import objc
    import syphon
    from syphon.utils.raw import copy_mtl_texture_to_bytes
    c = syphon.SyphonMetalClient(find(a.app, a.server))
    t = time.time()
    while not c.has_new_frame and time.time() - t < 5.0:
        pump(0.01)
    tex = c.new_frame_image
    w, h = tex.width(), tex.height()
    scratch = ctypes.create_string_buffer(w * h * 4)
    raw = copy_mtl_texture_to_bytes(tex, scratch)
    raw_at = time.perf_counter()
    stride = len(raw) // h

    def read_new():
        with objc.autorelease_pool():
            if c.has_new_frame:
                return copy_mtl_texture_to_bytes(c.new_frame_image, scratch)
        return None

    vf = ("crop=%d:%d:0:0," % (w, h) if stride // 4 != w else "") + ("vflip," if a.vflip else "") \
        + "scale=%s:flags=bicubic" % a.size.replace("x", ":")      # rows may carry padding: cropped first
    encoder = (["-c:v", "h264_videotoolbox", "-profile:v", "high", "-b:v", a.hardware_bitrate, "-realtime", "1"]
               if a.hardware_h264 else ["-c:v", "libx264", "-preset", "medium", "-crf", a.crf])
    ff = subprocess.Popen([FFMPEG, "-y", "-loglevel", "error", "-probesize", "32", "-analyzeduration", "0", "-fpsprobesize", "0", "-f", "rawvideo", "-pix_fmt", "bgra",
                           "-s", "%dx%d" % (stride // 4, h), "-r", "%g" % a.fps, "-i", "-", "-vf", vf,
                           *encoder, "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                           a.out], stdin=subprocess.PIPE)
    n = int(round(a.seconds * a.fps))
    if a.ready:
        with open(a.ready, "w"):
            pass
    if a.flag:
        while not os.path.exists(a.flag):
            pump(.006)
            if time.perf_counter() - raw_at >= .18:
                fresh = read_new()
                if fresh is not None:
                    raw = fresh
                    raw_at = time.perf_counter()
    stats = {}
    if a.wall_clock:
        limit = max(2, min(round(3 * a.fps), (256 * 1024 * 1024) // len(raw)))
        start, acquisition_seconds, new, details, stats = wall_capture(
            read_new, ff.stdin, raw, raw_at, a.fps, n, queue_frames=limit)
        rep = n - new
        if a.frame_times:
            with open(a.frame_times, "w") as f:
                json.dump(details, f, separators=(",", ":"))
    else:
        start = time.perf_counter()
        new = rep = 0
        for i in range(n):
            due = start + i / a.fps
            while time.perf_counter() < due:
                pump(min(.004, max(due - time.perf_counter(), 0.)))
            fresh = read_new()
            if fresh is not None:
                raw = fresh
                new += 1
            else:
                rep += 1
            ff.stdin.write(raw)
        acquisition_seconds = time.perf_counter() - start
    ff.stdin.close()
    status = ff.wait()
    c.stop()
    if status:
        raise RuntimeError(f"ffmpeg could not finish the Syphon movie (exit {status})")
    print(json.dumps({"out": a.out, "frames": n, "new_frames": new, "repeats": rep, "size": a.size, "source_size": [w,h],
                      "start_monotonic": start, "acquisition_seconds": round(acquisition_seconds, 4),
                      "seconds_wall": round(time.perf_counter() - start, 2),
                      "bytes": os.path.getsize(a.out), **stats}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
