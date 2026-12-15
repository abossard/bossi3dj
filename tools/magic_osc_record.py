#!/usr/bin/env python3
"""Record the OSC that Magic sends for one song, with timestamps.

    python3 tools/magic_osc_record.py record PROJECT OUT.jsonl.gz [--song MP3] [--port 19201]
    python3 tools/magic_osc_record.py summary OUT.jsonl.gz
    python3 tools/magic_osc_record.py restore            load magic/projects/show.magic

`record` writes a copy beside PROJECT (removed after) whose OSCSenders target 127.0.0.1:PORT (a test port,
never the scene port 9201), loads it in Magic (replacing the open project), plays the
song with afplay to the default output (BlackHole 2ch, Magic's input) and records every
packet until the song ends. Time 0 is the afplay start; 3 s before it are kept as the
pre-roll. With --need ADDR it stops after 15 s when ADDR never came (no audio
in Magic). Line 1 of OUT is a header object, then one object per message:
{"t": seconds, "a": address, "v": [args]}. Run `restore` afterwards.
"""
import argparse
import gzip
import hashlib
import json
import os
import socket
import subprocess
import sys
import threading
import time
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "osc"))
sys.path.insert(0, os.path.join(ROOT, "magic"))
from lab import parse_packet  # noqa: E402
import magicproj  # noqa: E402

SHOW_PORTS = {9201, 9202, 6454}
SHOW = os.path.join(ROOT, "magic", "projects", "show.magic")
SONG = os.path.expanduser("~/Music/Tapes/drowning.mp3")
PRE_ROLL_S = 3.0
TAIL_S = 2.0
NEED_S = 15


def retarget(project, port):
    """Copy beside PROJECT, so its relative media paths still resolve."""
    copy = os.path.abspath(project).replace(".magic", "_rec%d.magic" % port)
    subprocess.run([sys.executable, os.path.join(ROOT, "magic", "magicproj.py"), "set", project,
                    "-o", copy, "--osc-target", "127.0.0.1:%d" % port], check=True, capture_output=True)
    return copy


def listen(port, packets, stop):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", port))
    sock.settimeout(0.2)
    while not stop.is_set():
        try:
            data = sock.recv(65536)
        except socket.timeout:
            continue
        packets.append((time.monotonic(), data))
    sock.close()


def song_info(song):
    out = subprocess.run(["afinfo", song], capture_output=True, text=True).stdout
    seconds = next((float(l.split()[-2]) for l in out.splitlines() if "estimated duration" in l), None)
    with open(song, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()[:16]
    return seconds, digest


def record(a):
    if a.port in SHOW_PORTS:
        sys.exit("port %d belongs to the show; use a test port" % a.port)
    seconds, digest = song_info(a.song)
    copy = retarget(a.project, a.port)
    try:
        ok, wins = magicproj.load(copy, timeout=60)
        if not ok:
            sys.exit("Magic did not open %s: %s" % (copy, wins))
        packets, stop = [], threading.Event()
        thread = threading.Thread(target=listen, args=(a.port, packets, stop), daemon=True)
        thread.start()
        time.sleep(PRE_ROLL_S)
        t0, wall0 = time.monotonic(), time.time()
        player = subprocess.Popen(["afplay", a.song])
        if a.need:
            time.sleep(NEED_S)
            heard = {m[0] for t, data in list(packets) if t > t0 for m in parse_packet(data)}
            if a.need not in heard:
                player.terminate()
                stop.set()
                sys.exit("no %s in the first %d s of the song: Magic hears no audio (check its input is BlackHole 2ch)"
                         % (a.need, NEED_S))
        player.wait()
        time.sleep(TAIL_S)
        stop.set()
        thread.join()
    finally:
        os.remove(copy)
    lines = [json.dumps({
        "project": os.path.relpath(os.path.abspath(a.project), ROOT), "song": os.path.basename(a.song),
        "song_sha256_16": digest, "song_s": seconds, "osc_target": "127.0.0.1:%d" % a.port,
        "t0_unix": round(wall0, 3), "pre_roll_s": PRE_ROLL_S, "tail_s": TAIL_S, "packets": len(packets),
        "clock": "time.monotonic at receive, minus the afplay start"})]
    for t, data in packets:
        for addr, _tags, args, _bundled in parse_packet(data):
            lines.append(json.dumps({"t": round(t - t0, 4), "a": addr, "v": args}, separators=(",", ":")))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with gzip.open(a.out, "wt") as f:
        f.write("\n".join(lines) + "\n")
    summary(argparse.Namespace(file=a.out))


def summary(a):
    with gzip.open(a.file, "rt") as f:
        header = json.loads(f.readline())
        rows = [json.loads(l) for l in f]
    by = defaultdict(list)
    for r in rows:
        by[r["a"]].append(r)
    song_s = header["song_s"] or 1
    print(json.dumps({k: header[k] for k in ("project", "song", "song_s", "packets")}))
    print("%-22s %7s %7s %9s %9s %8s" % ("address", "count", "hz", "min", "max", "changes"))
    for addr in sorted(by):
        vals = [r["v"][0] if r["v"] else None for r in by[addr] if 0 <= r["t"] <= song_s]
        nums = [v for v in vals if isinstance(v, (int, float))]
        changes = sum(1 for x, y in zip(vals, vals[1:]) if x != y)
        print("%-22s %7d %7.1f %9.3f %9.3f %8d" % (addr, len(vals), len(vals) / song_s,
              min(nums) if nums else float("nan"), max(nums) if nums else float("nan"), changes))


def restore(_a):
    ok, wins = magicproj.load(SHOW, timeout=60)
    print("show.magic loaded" if ok else "restore failed: %s" % wins)
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("project")
    r.add_argument("out")
    r.add_argument("--song", default=SONG)
    r.add_argument("--port", type=int, default=19201)
    r.add_argument("--need", help="address that must arrive in the first 15 s of the song (audio check), e.g. /vj/level")
    r.set_defaults(func=record)
    s = sub.add_parser("summary")
    s.add_argument("file")
    s.set_defaults(func=summary)
    sub.add_parser("restore").set_defaults(func=restore)
    a = p.parse_args()
    sys.exit(a.func(a) or 0)


if __name__ == "__main__":
    main()
