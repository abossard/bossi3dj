"""Measure the already-open short-world rehearsal graph on its private OSC and Syphon outputs.

    .venv/bin/python tools/orchard_world_rehearsal.py --server "Night Orchard Rehearsal"

The capture holds the wide Dune Freight camera and seed, pauses the transport
during a terrain transition, and measures both directions against the Syphon pictures.
"""
import argparse
from collections import defaultdict
from contextlib import ExitStack, closing
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import numpy as np

from orchard_echo_comparison import launch
from orchard_revision_review import sheet
from orchard_space_rehearsal import CINEMA_BANK, EDITION5
from showcase_rehearsal import ROOT, send, telemetry


FPS = 18
METERS = ("WorldClockA", "WorldClockB", "WorldSeedA", "WorldSeedB", "WorldMix",
          "WorldPowerA", "WorldPowerB", "HoldFreeze", "WorldSeed", "RouteIndex", "RouteTarget", "Zoom", "FaceMix")
CAMERA = dict(Chapter=CINEMA_BANK[1].index("Dune Freight")/3, Opposite=0, Zoom=0,
              CenterX=.5, CenterY=.5, Rotation=.5, MotionSwing=0, WorldSeed=.37,
              React=0, Structure=.48, Aperture=.32, FocusPlane=.5, ChromaticAberration=.20,
              ArchiveMix=0, LaserLevel=.38)


class Probe:
    def __init__(self, udp):
        self.udp = udp
        self.last = {}
        self.trace = []

    def poll(self):
        incoming = defaultdict(list)
        telemetry(self.udp, incoming)
        for name in METERS:
            batch = incoming.get("/orchard/probe/"+name)
            if batch:
                self.last[name] = batch[-1]
        now = time.monotonic()
        if not self.trace or now-self.trace[-1][0] >= .023:
            self.trace.append((now, self.last.copy()))

    def hold(self, seconds):
        stop = time.monotonic()+seconds
        while time.monotonic() < stop:
            self.poll()
            time.sleep(.007)

    def select_dune(self, speed):
        # Magic telemetry transmits changes. Exercise a second value first to
        # obtain an observed fixed seed and wide-camera reading after settling.
        send(self.udp, Chapter=1/3, Zoom=.23, Opposite=.28, WorldSeed=.49, MotionSpeed=speed)
        self.hold(.65)
        send(self.udp, **CAMERA, MotionSpeed=speed, **{"pad/HoldFreeze":0})
        deadline = time.monotonic()+8
        target = CINEMA_BANK[1].index("Dune Freight")
        while time.monotonic() < deadline:
            self.hold(.10)
            if self.last.get("RouteIndex") == target and abs(self.last.get("Zoom",-1)) < .012:
                if abs(self.last.get("WorldSeed",-1)-CAMERA["WorldSeed"]) < .012:
                    return
            if self.last.get("RouteTarget",0) >= 4:
                send(self.udp, **{"pad/BankLeft":1})
                self.hold(.19)
                send(self.udp, **{"pad/BankLeft":0})
                self.hold(.25)
        raise RuntimeError(f"Dune route, fixed seed or wide lens did not settle: {self.last}")


def record(folder, args):
    movie = folder/"program.mp4"
    flag, ready = folder/"start", folder/"ready"
    env = dict(os.environ, PYTHONPATH=os.environ.get("SYPHON_PYTHONPATH", str(Path.home()/".local/lib/python3.13/site-packages")))
    with ExitStack() as stack:
        udp = stack.enter_context(closing(socket.socket(socket.AF_INET,socket.SOCK_DGRAM)))
        udp.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,524288)
        udp.bind(("127.0.0.1",19347))
        udp.setblocking(False)
        desk = Probe(udp)
        recorder = launch(stack,[sys.executable,str(ROOT/"tools/syphon_record.py"),
            "--app","Magic","--server",args.server,"--seconds",str(args.seconds),"--fps",str(FPS),
            "--size","480x270","--vflip","--wall-clock","--crf","14","--ready",str(ready),
            "--flag",str(flag),"--out",str(movie)],stdout=subprocess.PIPE, text=True, env=env)
        deadline = time.monotonic()+22
        while not ready.is_file():
            if recorder.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError("The world rehearsal Syphon server did not arm")
            desk.hold(.03)
        desk.select_dune(args.speed)
        start_request = time.monotonic()
        flag.touch()
        press = release = None
        try:
            while time.monotonic()-start_request < args.seconds:
                desk.poll()
                now = time.monotonic()
                elapsed = now-start_request
                mix = desk.last.get("WorldMix",-1)
                if press is None and elapsed>2 and (.13<mix<.87 or elapsed>args.seconds*.46):
                    send(udp, **{"pad/HoldFreeze":1})
                    press = now
                if press is not None and release is None and now-press>1.75:
                    send(udp, **{"pad/HoldFreeze":0})
                    release = now
                time.sleep(.007)
        finally:
            send(udp, **{"pad/HoldFreeze":0})
        raw, _ = recorder.communicate(timeout=12)
        if recorder.returncode:
            raise RuntimeError("Syphon recording failed")
    stats = json.loads(raw)
    start = stats.pop("start_monotonic")
    stats.pop("out",None)
    trace = [{"sec":round(t-start,4), **v} for t,v in desk.trace if -.1 <= t-start <= args.seconds+.1]
    return movie, stats, trace, (press-start,release-start)


def handoffs(trace):
    lane = None
    last_solid = None
    transfers = []
    interior = False
    for row in trace:
        mix = row.get("WorldMix")
        if mix is None:
            continue
        solid = "A" if mix<.02 else ("B" if mix>.98 else None)
        if solid is None:
            interior = True
        else:
            if lane is not None and lane!=solid:
                transfers.append({"from":lane,"to":solid,"start":last_solid,"end":row["sec"],
                                  "intermediate_mix_observed":interior})
            interior = False
            lane, last_solid = solid, row["sec"]
    return transfers


def spread(rows, key):
    values = [r[key] for r in rows if key in r]
    return round(max(values)-min(values),5) if values else None


def read_video(movie, seconds):
    raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(movie),"-an",
                                   "-pix_fmt","rgb24","-f","rawvideo","-"])
    frames = np.frombuffer(raw,np.uint8).reshape(-1,270,480,3)
    if len(frames)!=FPS*seconds:
        raise RuntimeError(f"Syphon movie has {len(frames)} frames")
    # Area averaging before the temporal comparison suppresses codec grain.
    small = frames.reshape(-1,54,5,96,5,3).mean(axis=(2,4),dtype=np.float32)
    means = small.mean(axis=(1,2,3))
    steps = np.abs(np.diff(small,axis=0)).mean(axis=(1,2,3))
    return frames, means, steps


def summarize(movie, stats, trace, freeze, args):
    frames, means, steps = read_video(movie,args.seconds)
    numbers = np.arange(len(steps))/FPS
    press, release = freeze
    events = handoffs([r for r in trace if r["sec"]>=0])
    held = [r for r in trace if press+.36<r["sec"]<release-.12]
    moved = [r for r in trace if release+.18<r["sec"]<release+1.25]
    controls = {key:spread(held,key) for key in ("WorldClockA","WorldClockB","WorldMix")}
    active = (numbers>1)&((numbers<press-.15)|(numbers>release+.35))
    baseline = float(np.quantile(steps[active],.95))
    for event in events:
        chunk = steps[(numbers>=event["start"]-.12)&(numbers<=event["end"]+.12)]
        event["rgb_step_max"] = round(float(chunk.max()),3) if len(chunk) else None
    held_picture = steps[(numbers>press+.36)&(numbers<release-.12)]
    held_picture_p90 = float(np.quantile(held_picture,.90)) if len(held_picture) else 255.
    resumed_clock_spans = [spread(moved,k) for k in ("WorldClockA","WorldClockB")]
    minimum_clock_motion = max((s for s in resumed_clock_spans if s is not None),default=0)
    captured = [r for r in trace if r["sec"]>=0]
    fixed = {"RouteIndex":2.,"Zoom":0.,"FaceMix":0.,"WorldSeed":.37}
    fixed_ok = all(all(k in r and abs(r[k]-v)<.015 for k,v in fixed.items()) for r in captured)
    transport_held = all(v is not None and v<.018 for v in controls.values())
    state_held = bool(held) and all(r.get("HoldFreeze",0)>.8 for r in held)
    directions = {(e["from"],e["to"]) for e in events if e["intermediate_mix_observed"]}
    overlap = [r for r in captured if .08<r.get("WorldMix",-1)<.92 and
               all(k in r for k in ("WorldPowerA","WorldPowerB","WorldSeedA","WorldSeedB"))]
    both_powered = sum(r["WorldPowerA"]>.5 and r["WorldPowerB"]>.5 for r in overlap)
    independent_seeds = max((abs(r["WorldSeedA"]-r["WorldSeedB"]) for r in overlap),default=0)
    resets = []
    for a,b in zip(captured,captured[1:]):
        for lane in ("A","B"):
            key = "WorldClock"+lane
            if key in a and key in b and a[key]-b[key] > 4 and "WorldMix" in b:
                weight = b["WorldMix"] if lane=="B" else 1-b["WorldMix"]
                resets.append({"sec":b["sec"],"lane":lane,"visible_weight":round(weight,4)})
    peak_handoff = max((e["rgb_step_max"] for e in events if e["rgb_step_max"] is not None),default=0)
    rows = []
    for e in events[:2]:
        first, end = e["start"],e["end"]
        entries = []
        for frac, label in ((0,"outgoing"),(.5,"dissolve"),(1,"incoming")):
            t = first+(end-first)*frac
            sample = min(captured,key=lambda r:abs(r["sec"]-t))
            entries.append((frames[int(np.clip(round(t*FPS),0,len(frames)-1))],
                f"{e['from']} to {e['to']} / {label}   {t:.2f}s   mix {sample.get('WorldMix',0):.2f}"))
        rows.append(entries)
    rows.append([(frames[int(np.clip(round(t*FPS),0,len(frames)-1))],f"{label}   {t:.2f}s")
                 for t,label in ((press+.4,"Freeze engaged"),(release-.15,"Still held"),(release+.8,"Resumed"))])
    sheet(args.out/"Dune terrain handoffs.jpg",rows)
    checks = {"both_deck_directions":directions=={("A","B"),("B","A")},
              "wide_camera_seed_and_route_observed":fixed_ok,
              "hidden_resets_observed":bool(resets) and max(x["visible_weight"] for x in resets)<.035,
              "both_lanes_powered_in_dissolve":bool(overlap) and both_powered>=.9*len(overlap),
              "independent_location_seeds":independent_seeds>.002,
              "hold_and_resume":state_held and transport_held and minimum_clock_motion>.12,
              "picture_settles_during_freeze":held_picture_p90<max(.55,baseline*.27),
              "no_black_frames":bool(np.all(means>1.5)),
              "moving_picture":bool(np.percentile(steps[active],75)>.18),
              "no_abrupt_handoff":peak_handoff<max(18,baseline*4.2)}
    report = {"server":args.server,"scene":"Dune Freight","fps":FPS,"syphon":stats,"checks":checks,
              "fixed_inputs":CAMERA,"motion_speed":args.speed,"transfers":events,"clock_resets":resets,
              "dissolve_telemetry":{"samples_with_both_powers_and_seeds":len(overlap),
              "samples_both_powered":both_powered,"largest_seed_separation":round(independent_seeds,5)},"freeze":{"press_sec":press,
              "release_sec":release,"held_range":controls,"held_picture_rgb_step_p90":round(held_picture_p90,4),
              "held_picture_rgb_step_max":round(float(max(held_picture,default=0)),4),
              "resumed_clock_ranges":resumed_clock_spans},
              "picture":{"min_mean_rgb":round(float(means.min()),2),"black_frames":int((means<=1.5).sum()),
              "moving_step_p95":round(baseline,3),"handoff_step_max":round(peak_handoff,3)},
              "telemetry_poll":"Values received from Magic, held between changed-only OSC packets.",
              "trace":captured}
    (args.out/"Dune terrain handoffs.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"checks":checks,"transfers":len(events),"freeze":report["freeze"],"picture":report["picture"]},indent=2))
    if not all(checks.values()):
        raise SystemExit("World handoff rehearsal did not pass all checks; inspect Dune terrain handoffs.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out",type=Path,default=EDITION5/"review")
    p.add_argument("--seconds",type=int,choices=range(12,31),default=24)
    p.add_argument("--speed",type=float,default=.66)
    p.add_argument("--server",default="Night Orchard Rehearsal")
    args = p.parse_args()
    if not any(word in args.server.lower() for word in ("probe","rehearsal","handoff")):
        p.error("Use the Syphon server advertised by the rehearsal project.")
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        summarize(*record(Path(tmp),args),args)
