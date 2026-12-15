"""Capture one uninterrupted 90-second Dune Freight performance from the loaded Edition V --dune-take probe.

    .venv/bin/python tools/orchard_dune_long_take.py
    .venv/bin/python tools/orchard_dune_long_take.py --compare-bend --project /tmp/Dune-Freight-Bend-Comparison.magic

The camera, face, seed, focus plane and aperture are set before the first frame.
The song plays once through BlackHole. The live graph owns the vehicle, landscape,
beat response and geographic transitions. No OSC performance cues are sent during the take.
"""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from orchard_echo_comparison import FF, launch
from orchard_revision_review import sheet
from orchard_space_rehearsal import CINEMA_TRACKS, EDITION5, FPS, RATE, score_pcm
from showcase_rehearsal import MUSIC, ROOT, audit_music, send, sync_stereo, telemetry
import magicproj


DURATION = 90
SONG = CINEMA_TRACKS[2]
SERVER = "Night Orchard Dune Long Take"
DEFAULT_PROJECT = Path("/tmp/Dune-Freight-Long-Take.magic")
PAIR_SERVER = "Night Orchard Dune Comparison"
PAIR_PROJECT = Path("/tmp/Dune-Freight-Bend-Comparison.magic")
OLD_SHA = "98093be328f0c13e9a897de2cdec2a1d94c709e0dc7fe11dfede21c37a267560"
SIZE = (1920,1080)
TITLE = "Dune Freight long take"
FIXED = {"RouteIndex":2., "RouteTarget":2., "Zoom":.18, "CenterX":.5, "CenterY":.5, "Rotation":.5,
         "FocusPlane":.50, "Aperture":.32, "FaceMix":.15, "WorldSeed":.37}
INPUTS = {k:v for k,v in FIXED.items() if k not in ("RouteIndex","RouteTarget","FaceMix")}
INPUTS.update(Chapter=2/3, Opposite=FIXED["FaceMix"], React=.90, Structure=.48, ArchiveMix=.12,
              LaserLevel=.38, ChromaticAberration=.20)
SPEED = .47
METERS = (*FIXED, "DuneClock", "DuneLap", "DuneMix", "DuneSeedA", "DuneSeedB", "Vol", "BassDrive", "KickDrive",
          "BeatSeconds", "aBPM", "TravelClock")


class Desk:
    meters = METERS

    def __init__(self, udp):
        self.udp = udp
        self.last = {}
        self.history = defaultdict(list)

    def poll(self):
        batch = defaultdict(list)
        telemetry(self.udp,batch)
        for name in self.meters:
            values = batch.get("/orchard/probe/"+name, ())
            if values:
                self.last[name] = values[-1]
                self.history[name].extend(values)

    def wait(self, seconds):
        until = time.monotonic()+seconds
        while time.monotonic()<until:
            self.poll()
            time.sleep(.008)
        self.poll()

    def prepare(self):
        # The rehearsal OSC senders transmit changes. Establish real readbacks
        # even if the previously loaded scene used exactly these camera settings.
        send(self.udp, Chapter=1/3, Zoom=.35, CenterX=.46, CenterY=.54, Rotation=.53,
             FocusPlane=.62, Aperture=.43, WorldSeed=.45, Opposite=.35, MotionSpeed=0)
        self.wait(1.1)
        send(self.udp, **INPUTS, MotionSpeed=0, **{"pad/HoldFreeze":0})
        deadline = time.monotonic()+14
        while time.monotonic()<deadline:
            self.wait(.11)
            if all(abs(self.last.get(k,-9)-v)<.012 for k,v in FIXED.items()):
                return
            if self.last.get("RouteTarget",0)>=4:
                send(self.udp, **{"pad/BankLeft":1})
                self.wait(.2)
                send(self.udp, **{"pad/BankLeft":0})
                self.wait(.3)
        raise RuntimeError("Dune route or lens did not settle: "+str({k:self.last.get(k) for k in FIXED}))


def capture(pcm, folder, video, server=SERVER, *, desk_type=Desk, seconds=DURATION, speed=SPEED,
            on_audio=None, trace_interval=.15, size=SIZE, hardware_bitrate="8M"):
    binary = folder/"player"
    flags = subprocess.check_output(["pkg-config","--cflags","--libs","portaudio-2.0"],text=True).split()
    subprocess.run(["cc","-std=c11",str(ROOT/"tools/orchard_music_player.c"),*flags,"-o",str(binary)],check=True)
    env = dict(os.environ,PYTHONPATH=os.environ.get("SYPHON_PYTHONPATH",str(Path.home()/".local/lib/python3.13/site-packages")))
    ready, start_file = folder/"ready",folder/"start"
    with ExitStack() as stack:
        udp = stack.enter_context(socket.socket(socket.AF_INET,socket.SOCK_DGRAM))
        udp.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,524288)
        udp.bind(("127.0.0.1",19347))
        udp.setblocking(False)
        desk = desk_type(udp)
        bridge = launch(stack,[sys.executable,str(ROOT/"tools/orchard_audio_input.py"),"--port","19346"])
        recorder = launch(stack,[sys.executable,str(ROOT/"tools/syphon_record.py"),"--app","Magic","--server",server,
                          "--ready",str(ready),"--flag",str(start_file),"--seconds",str(seconds),"--fps",str(FPS),
                          "--size",f"{size[0]}x{size[1]}","--hardware-h264","--hardware-bitrate",hardware_bitrate,"--vflip","--wall-clock","--out",str(video)],
                          env=env,stdout=subprocess.PIPE,text=True)
        deadline = time.monotonic()+25
        while not ready.is_file():
            if recorder.poll() is not None or bridge.poll() is not None or time.monotonic()>deadline:
                raise RuntimeError("The Dune Syphon output or BlackHole input failed to arm")
            desk.wait(.055)
        desk.prepare()
        player = launch(stack,[str(binary),str(pcm)],stdout=subprocess.PIPE,text=True)
        if not select.select([player.stdout],[],[],12)[0]:
            raise RuntimeError("Missing BlackHole DAC timestamp")
        audio_start = float(player.stdout.readline().strip())
        send(udp,MotionSpeed=speed)
        desk.history = defaultdict(list,{k:[v] for k,v in desk.last.items()})
        start_file.touch()
        begin = time.monotonic()
        trace = []
        while recorder.poll() is None:
            if on_audio is not None:
                on_audio(desk.udp,audio_start)
            desk.poll()
            now = time.monotonic()
            if not trace or now-trace[-1][0]>=trace_interval:
                trace.append((now,desk.last.copy()))
            if bridge.poll() is not None or now-begin>seconds+20:
                raise RuntimeError("Audio bridge or Syphon capture stopped responding")
            time.sleep(.008)
        raw,_ = recorder.communicate()
        if recorder.returncode or player.wait(timeout=8):
            raise RuntimeError("Capture or playback failed")
    syphon = json.loads(raw)
    start = syphon.pop("start_monotonic")
    syphon.pop("out",None)
    trace = [{"sec":round(t-start,3),**{k:round(v,5) for k,v in values.items()}}
             for t,values in trace if 0<=t-start<=seconds]
    ranges = {k:{"min":round(min(v),6),"max":round(max(v),6),"observations":len(v)}
              for k,v in desk.history.items() if v}
    return start,audio_start,syphon,trace,ranges


def distance(a,b):
    return float(np.mean(np.abs(a.astype(np.float32)-b.astype(np.float32))))


def longest_static(steps):
    repeat = longest = 0
    for stagnant in steps<.05:
        repeat = repeat+1 if stagnant else 0
        longest = max(longest,repeat)
    return round(longest/FPS,3)


def image_metrics(movie, panel=None):
    """Stream one second at a time. Measure all frames, then retain one small geography view per second."""
    width,height = 160,90
    crop = "" if panel is None else f"crop=960:540:{panel*960}:0,"
    command = FF+["-i",str(movie),"-an","-vf",crop+f"scale={width}:{height}:flags=area","-f","rawvideo","-pix_fmt","rgb24","-"]
    steps,lights,flanks = [],[],[]
    previous = None
    with subprocess.Popen(command,stdout=subprocess.PIPE) as process:
        while buf:=process.stdout.read(width*height*3*FPS):
            rgb = np.frombuffer(buf,np.uint8).reshape(-1,height,width,3)
            if panel is not None:
                rgb = rgb.copy()
                rgb[:,:9,:26] = 0  # Exclude the label and its margin from all picture tests.
            if previous is not None:
                steps.append(distance(previous,rgb[0]))
            steps.extend(np.abs(np.diff(rgb.astype(np.int16),axis=0)).mean(axis=(1,2,3)))
            previous = rgb[-1].copy()
            y = rgb @ np.array([.2126,.7152,.0722],np.float32)
            lights.extend(y.mean(axis=(1,2)))
            # Outer flanks and horizon: omit the centered vehicle, high sky and
            # extreme foreground. A one-second mean suppresses beat-lamp flicker.
            one = rgb.mean(axis=0)[9:64]
            flanks.append(np.concatenate((one[:,:48],one[:,112:]),axis=1))
        if process.wait():
            raise RuntimeError("Cannot decode Syphon recording")
    if len(lights)!=DURATION*FPS:
        raise RuntimeError(f"Decoded {len(lights)} frames instead of {DURATION*FPS}")
    steps = np.array(steps)
    lights = np.array(lights)
    metrics = {"decoded_frames":len(lights),"dark_frames":int((lights<1.5).sum()),"luma_min":round(float(lights.min()),3),
               "luma_median":round(float(np.median(lights)),3),"longest_static_sec":longest_static(steps),
               "frame_rgb_step_p50_p95_p100":np.quantile(steps,[.5,.95,1]).round(3).tolist()}
    if panel is not None:
        metrics["bend_53_78_longest_static_sec"] = longest_static(steps[53*FPS:78*FPS-1])
    return metrics, flanks


def landscapes(trace,flanks):
    """Locate transitions in Dune's actual terrain mix. Rank them by recorded background change."""
    terrain = [r for r in trace if "DuneMix" in r]
    groups = []
    for row in terrain:
        value,t = row["DuneMix"],row["sec"]
        if .015<value<.985:
            if not groups or t-groups[-1][-1]["sec"]>.60:
                groups.append([])
            groups[-1].append(row)
    events = []
    for group in groups:
        if max(r["DuneMix"] for r in group)-min(r["DuneMix"] for r in group)<.80:
            continue
        a,b=group[0],group[-1]
        before = max(.4,a["sec"]-1.5)
        after = min(DURATION-.5,b["sec"]+1.5)
        middle = min(group,key=lambda r:abs(r["DuneMix"]-.5))["sec"]
        left,right = flanks[int(before)],flanks[int(after)]
        def gradients(image):
            parts = []
            # Separate the physical sides before differentiating across columns.
            for side in np.split(image,2,axis=1):
                luminance = side @ np.array([.2126,.7152,.0722])
                parts.extend(v.ravel() for v in np.gradient(luminance))
            edge = np.concatenate(parts)
            return edge/np.maximum(np.linalg.norm(edge),1e-9)
        nearest = min(group,key=lambda r:abs(r["sec"]-middle))
        events.append({"start":a["sec"],"midpoint":middle,"end":b["sec"],
                       "direction":"A to B" if b["DuneMix"]>a["DuneMix"] else "B to A",
                       "before":round(before,2),"after":round(after,2),
                       "midpoint_meters":{k:nearest[k] for k in ("DuneMix","DuneClock","DuneSeedA","DuneSeedB") if k in nearest},
                       "outer_terrain_rgb_delta":round(distance(left,right),3),
                       "outer_terrain_gradient_similarity":round(float(np.dot(gradients(left),gradients(right))),5)})
    # Independent second check: the largest 8-second changes in the recorded
    # terrain bands. This does not assume that any two world seeds are different
    # biomes, or that every large skyline change necessarily came from a dissolve.
    ranked = sorted(((distance(flanks[a],flanks[a+8]),a) for a in range(len(flanks)-8)), reverse=True)
    strongest = []
    for change,a in ranked:
        if all(abs(x["start"]-a)>=12 for x in strongest):
            strongest.append({"start":a,"end":a+8,"outer_terrain_rgb_delta":round(change,3)})
            if len(strongest)==3:
                break
    return events,strongest


def still(movie,t):
    raw = subprocess.check_output(FF+["-ss",str(t),"-i",str(movie),"-an","-frames:v","1","-vf","scale=480:270",
                                      "-f","rawvideo","-pix_fmt","rgb24","-"])
    return np.asarray(Image.frombytes("RGB",(480,270),raw))


def evidence(movie,events,strongest,output):
    timing = [[(2.,"Departure"),(45.,"Midpoint"),(87.,"Approach")]]
    for i,e in enumerate(sorted(sorted(events,key=lambda e:-e["outer_terrain_rgb_delta"])[:2],key=lambda e:e["start"]),1):
        timing.append([(e["before"],f"Pass {i} / before"),(e["midpoint"],f"Pass {i} / crossing"),(e["after"],f"Pass {i} / after")])
    if strongest:
        a = strongest[0]["start"]
        timing.append([(a+.5,"Largest terrain change / start"),(a+4.5,"Through the pass"),(a+8.5,"Eight seconds later")])
    rows = [[(still(movie,t),f"{label}   {t:05.1f} s") for t,label in row] for row in timing]
    sheet(output,rows)
    return [[round(t,3) for t,_ in row] for row in timing]


def media_info(video):
    raw = subprocess.check_output(["ffprobe","-v","error","-show_entries",
      "stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,duration","-of","json",str(video)])
    return json.loads(raw)["streams"]


def frame_timing(video):
    raw = subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
                                  "frame=best_effort_timestamp_time","-of","json",str(video)])
    stamps = np.array([float(r["best_effort_timestamp_time"]) for r in json.loads(raw)["frames"]])
    return {"first_sec":float(stamps[0]),"last_sec":float(stamps[-1]),
            "maximum_frame_period_error_ms":round(float(np.max(abs(np.diff(stamps)-1/FPS)))*1000,4)}


def encoded_video_hash(path):
    return subprocess.check_output(FF+["-i",str(path),"-map","0:v:0","-c","copy","-f","hash","-hash","sha256","-"],text=True).strip().split("=")[-1]


def pair_identity(root, path):
    """Follow both actual compositor inputs, including cross-scene nodes, back to their RGB/depth generators."""
    scene_roots = {s.get("id"):magicproj.scene_nodes(s)[0] for s in magicproj.scenes(root)}
    nodes = {node.get("id"):node for s in magicproj.scenes(root) for node in magicproj.scene_nodes(s)}

    def children(n):
        wires = [nodes[ref.get("id")] for ref in n.findall("Children/Child")]
        if n.get("sceneID"):
            wires.append(scene_roots[n.get("sceneID")])
        return wires

    def upstream(start):
        pending,visited,found = [start],set(),[]
        while pending:
            n = pending.pop()
            if n.get("id") in visited:
                continue
            if n.get("disabled")=="1" or n.get("bypassed")=="1":
                raise ValueError(f"Disabled/bypassed node in comparison path: {n.get('pluginName')}")
            visited.add(n.get("id"))
            found.append(n)
            pending.extend(reversed(children(n)))
        return found

    def params(n):
        return {p.get("name"):p for p in magicproj.params(n)}

    def source(p):
        link = magicproj.describe_source(p,root)
        return [link,magicproj.modifiers(p)] if link!="manual" else ["manual",float(p.get("value","0"))]

    def asset(node):
        return (path.parent/node.get("isfFilename")).resolve()

    master = magicproj.scene_nodes(magicproj.scenes(root)[0])[0]
    pair, = [n for n in children(master) if n.get("pluginName")=="ComparisonPair"]
    branches = children(pair)
    if len(branches)!=2:
        raise ValueError("ComparisonPair must have exactly two program images")
    required = {"MotionClock":"DuneClock","WorldSeed":"DuneSeedA","WorldSeedB":"DuneSeedB","WorldMix":"DuneMix",
                "Bass":"BassDrive","Kick":"KickDrive","Snare":"SnareDrive","Hats":"HatDrive","Energy":"EnergyDrive",
                "Width":"WidthDrive","LensZoom":"Zoom","LensX":"CenterX","LensY":"CenterY","LensRoll":"Rotation"}
    finish_names = ["OrchardStage","SpectralGlass","PracticalBloom","CinemaFocus"]
    result = {}
    optical_controls = []
    all_controls = []
    for name,branch,expected_lens in zip(("old","new"),branches,("DuneFreightValleyLens.fs","DuneFreightLens.fs")):
        dimensions = [params(branch)[k].get("value") for k in ("Width","Height","Scale")]
        if branch.get("pluginName")!="Resolution" or dimensions!=["960","540","1"]:
            raise ValueError(f"{name}: expected native 960×540 branch, got {dimensions}")
        graph = upstream(branch)
        finishes = [n for n in graph if n.get("pluginName") in finish_names]
        if [n.get("pluginName") for n in finishes]!=finish_names:
            raise ValueError(f"{name}: mismatched optical path")
        optical_controls.append([(str(asset(n)),{k:source(p) for k,p in params(n).items()}) for n in finishes])
        focus = finishes[-1]
        focus_pins = params(focus)
        if source(focus_pins["FocusPlane"])!=["global:FocusPlane",[]] or source(focus_pins["Aperture"])!=["global:Aperture",[]]:
            raise ValueError(f"{name}: focus/iris are not controlled by the common lens")
        images = children(focus)
        if len(images)!=2:
            raise ValueError(f"{name}: focus requires beauty and depth")
        lens = None
        common = None
        for depth_view,image in enumerate(images):
            generator, = [n for n in upstream(image) if n.get("isfFilename")]
            lens = asset(generator)
            pins = {k:source(v) for k,v in params(generator).items()}
            if lens.name!=expected_lens or pins.get("DepthView")!=["manual",depth_view]:
                raise ValueError(f"{name}: incorrect {expected_lens} RGB/depth registration: {lens}, {pins.get('DepthView')}")
            if not all(pins.get(k)==["global:"+v,[]] for k,v in required.items()):
                raise ValueError(f"{name}: shared motion, location, sound or camera bindings do not match: {pins}")
            pins.pop("DepthView")
            if common is not None and common!=pins:
                raise ValueError(f"{name}: beauty and depth controls differ")
            common = pins
        all_controls.append(common)
        code = lens.read_bytes()
        meta = json.loads(code.split(b"*/",1)[0].strip()[2:])
        result[name] = {"lens":str(lens),"lens_sha256":hashlib.sha256(code).hexdigest(),"controls":common,
                        "textures":{k:hashlib.sha256((lens.parent/v["PATH"]).read_bytes()).hexdigest()
                                    for k,v in meta.get("IMPORTED",{}).items()}}
    if result["old"]["lens_sha256"]!=OLD_SHA or result["new"]["lens_sha256"]==OLD_SHA:
        raise ValueError("The old branch must match the previous long take and the new branch must differ")
    if optical_controls[0]!=optical_controls[1]:
        raise ValueError("Old and New use different post-processing or lens controls")
    for k in all_controls[0].keys() & all_controls[1].keys():
        if all_controls[0][k]!=all_controls[1][k]:
            raise ValueError(f"Old and New do not share {k}")
    for name,target in (("RouteSeed","WorldSeed"),("RouteLap","DuneLap")):
        if all_controls[1].get(name)!=["global:"+target,[]]:
            raise ValueError(f"New generator input {name} must bind to {target}")
    result["common_finish_sha256"] = {Path(f).name:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f,_ in optical_controls[0]}
    result["pair_sha256"] = hashlib.sha256(asset(pair).read_bytes()).hexdigest()
    return result


def project_identity(path, compare=False):
    path = path.resolve()
    project = path.read_bytes()
    root = magicproj.parse(project)
    server = PAIR_SERVER if compare else SERVER
    if root.get("videoSharingName") != server:
        raise ValueError(f"{path} does not publish {server}")
    if compare:
        if (root.get("videoSharingWidth"),root.get("videoSharingHeight"))!=("1920","1080"):
            raise ValueError("Expected a 1920×1080 paired Syphon server")
        return {"project":str(path),"project_sha256":hashlib.sha256(project).hexdigest(),"panels":pair_identity(root,path)}
    scene = magicproj.find_scene(root,"Dune Freight")
    lenses = {(path.parent/node.get("isfFilename")).resolve() for node in magicproj.scene_nodes(scene)
              if node.get("isfFilename") and Path(node.get("isfFilename")).name=="DuneFreightLens.fs"}
    if len(lenses)!=1:
        raise ValueError(f"Expected one shared DuneFreightLens.fs in the probe; found {lenses}")
    lens = lenses.pop()
    return {"project":str(path),"project_sha256":hashlib.sha256(project).hexdigest(),
            "lens":str(lens),"lens_sha256":hashlib.sha256(lens.read_bytes()).hexdigest()}


def publish_pair(raw, folder):
    """Remove just the letterbox rows, preserving both 960×540 shots at native size."""
    overlay = Image.new("RGBA",(1920,540))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.load_default(size=22)
    for x,name in ((14,"Old"),(974,"New")):
        width = draw.textlength(name,font=font)
        draw.rounded_rectangle((x,10,x+width+24,45),radius=6,fill=(13,16,22,205))
        draw.text((x+12,15),name,font=font,fill="#f6f4ef")
    overlay.save(folder/"labels.png")
    picture = folder/"bend.mp4"
    subprocess.run(FF+["-y","-i",str(raw),"-i",str(folder/"labels.png"),"-filter_complex",
                   "[0:v]crop=1920:540:0:270[art];[art][1:v]overlay=0:0[out]","-map","[out]","-an",
                   "-c:v","libx264","-threads","4","-preset","fast","-crf","18","-pix_fmt","yuv420p",
                   "-movflags","+faststart",str(picture)],check=True)
    return picture


def bend_evidence(movie,trace,output):
    times = (53.,57.,61.,65.,69.,77.)
    rows = []
    for t in times:
        buf = subprocess.check_output(FF+["-ss",str(t),"-i",str(movie),"-frames:v","1","-an","-vf","scale=960:270",
                                           "-pix_fmt","rgb24","-f","rawvideo","-"])
        frame = np.frombuffer(buf,np.uint8).reshape(270,960,3)
        sample = min(trace,key=lambda r:abs(r["sec"]-t))
        rows.append([(frame[:,x:x+480],f"{version} / {t:.0f} s   ·   travel {sample['DuneClock']:.1f}")
                     for x,version in ((0,"Old"),(480,"New"))])
    sheet(output,rows)
    return times


def bend_excerpt(listening, music):
    """Cut the approach out of the verified performance without another playback."""
    start, duration = 53, 25
    preview = listening.with_name("Dune Freight bend 0m53s-1m18s with music.mp4")
    subprocess.run(FF+["-y","-ss",str(start),"-i",str(listening),"-t",str(duration),
                       "-map","0:v:0","-map","0:a:0","-c:v","libx264","-threads","3","-preset","veryfast",
                       "-crf","17","-c:a","aac","-b:a","256k","-movflags","+faststart",str(preview)],check=True)
    streams = media_info(preview)
    video, audio = streams
    excerpt_cue = (SONG[0], SONG[1], SONG[2]+start)
    anchors = audit_music(preview,music,duration,(excerpt_cue,))[SONG[0]]
    if (video["codec_type"]!="video" or int(video["nb_frames"])!=duration*FPS
            or audio["codec_type"]!="audio" or abs(float(audio["duration"])-duration)>.02
            or min(row["correlation"] for row in anchors)<.80):
        raise ValueError(f"Incomplete bend excerpt: {streams}, {anchors}")
    return preview


def paired_difference(movie):
    rgb = subprocess.check_output(FF+["-i",str(movie),"-an","-vf","fps=2,scale=320:90:flags=area",
                                       "-pix_fmt","rgb24","-f","rawvideo","-"])
    frames = np.frombuffer(rgb,np.uint8).reshape(-1,90,320,3)
    old,new = np.split(frames,2,axis=2)
    differences = np.abs(old.astype(np.int16)-new.astype(np.int16))
    differences[:,:9,:26] = 0  # No difference can be attributed to the Old/New text.
    change = differences.mean(axis=(1,2,3))
    bend = change[53*2:74*2+1]
    return {"samples":len(change),"whole_take_p50":round(float(np.median(change)),3),
            "bend_53_74_p10_p50_p90":np.quantile(bend,[.1,.5,.9]).round(3).tolist(),
            "per_half_second":change.round(3).tolist()}


def run(args):
    args.out.mkdir(parents=True,exist_ok=True)
    args.local_audio.mkdir(parents=True,exist_ok=True)
    compare = args.compare_bend
    title = "Dune Freight bend comparison" if compare else TITLE
    server = PAIR_SERVER if compare else SERVER
    public = args.out/(title+".mp4")
    local = args.local_audio/(title+" with music.mp4")
    dest = args.out/(title+".json")
    if args.review_only:
        report = json.loads(dest.read_text())
        if args.project:
            current = project_identity(args.project,compare)
            keys = ("project_sha256","panels") if compare else ("project_sha256","lens_sha256")
            if not all(report.get("capture_identity",{}).get(k)==current[k] for k in keys):
                raise ValueError("The supplied probe and lens differ from the recorded digests")
    else:
        project = args.project or (PAIR_PROJECT if compare else DEFAULT_PROJECT if DEFAULT_PROJECT.exists() else None)
        identity = project_identity(project,compare) if project else None
        with tempfile.TemporaryDirectory(prefix="orchard-dune-take-") as tmp:
            folder = Path(tmp)
            raw = folder/"program.mp4"
            pcm = score_pcm(folder,args.music,DURATION,(SONG,),1)
            start,audio,stats,trace,ranges = capture(pcm,folder,raw,server)
            if identity:
                try:
                    identity["unchanged_during_capture"] = identity==project_identity(project,compare)
                except (ValueError,OSError,KeyError) as error:
                    identity.update(unchanged_during_capture=False,end_check_error=str(error))
            shared = pcm.read_bytes()
            aligned = sync_stereo(shared,start,audio,DURATION)
            heard = folder/"heard.wav"
            with wave.open(str(heard),"wb") as w:
                w.setparams((2,2,RATE,0,"NONE","not compressed"))
                w.writeframes(aligned)
            paired = folder/"listening.mp4"
            picture = publish_pair(raw,folder) if compare else raw
            subprocess.run(FF+["-y","-i",str(picture),"-i",str(heard),"-map","0:v:0","-map","1:a:0","-c:v","copy",
                              "-c:a","aac","-b:a","256k","-movflags","+faststart",str(paired)],check=True)
            shutil.move(picture,public)
            shutil.move(paired,local)
            report = {"scene":"Dune Freight","server":server,"seconds":DURATION,"fps":FPS,"track":SONG[1],
                      "source_seek":SONG[2],"source_pcm_sha256":hashlib.sha256(shared).hexdigest(),
                      "audio_start_minus_capture_ms":round((audio-start)*1000,2),"requested_controls":INPUTS,
                      "motion_speed":SPEED,"syphon":stats,"received_meter_ranges":ranges,"trace":trace,
                      "capture_identity":identity,
                      "trace_method":"Changed-only Magic OSC values held between reports; samples share Syphon's monotonic clock."}
            dest.write_text(json.dumps(report,separators=(",",":"))+"\n")
    if compare:
        old, _ = image_metrics(public,0)
        picture,flanks = image_metrics(public,1)
        differences = paired_difference(public)
        report["panels"] = {"old":old,"new":picture,"rgb_difference":differences}
        report["comparison_layout"] = {"syphon_size":[1920,1080],"active_crop_xywh":[0,270,1920,540],
                                       "panel_size":[960,540],"left":"previous valley","right":"revised road bend",
                                       "presentation":"One simultaneous capture; crop removes only the two 270px letterbox bands."}
    else:
        picture,flanks = image_metrics(public)
    events,strongest = landscapes(report["trace"],flanks)
    timing = (bend_evidence(public,report["trace"],args.out/(title+".jpg")) if compare else
              evidence(public,events,strongest,args.out/(title+".jpg")))
    sync = audit_music(local,args.music,DURATION,(SONG,))[SONG[0]]
    streams = {"silent":media_info(public),"listening":media_info(local)}
    presentation = frame_timing(public)
    hashes = [encoded_video_hash(p) for p in (public,local)]
    meters = report["received_meter_ranges"]
    tol = .015
    camera = all(k in meters and abs(meters[k]["min"]-v)<tol and abs(meters[k]["max"]-v)<tol for k,v in FIXED.items())
    clock = [r["DuneClock"] for r in report["trace"] if "DuneClock" in r]
    audio_input = all(k in meters and meters[k]["max"]>.03 for k in ("Vol","KickDrive","BassDrive"))
    checks = {"held_route_camera_and_focus":camera, "blackhole_music_received":audio_input,
              "two_complete_geographic_transitions":len(events)>=2,
              "background_changed_within_transition":any(e["outer_terrain_rgb_delta"]>2 and e["outer_terrain_gradient_similarity"]<.99 for e in events),
              "DuneClock_advanced":bool(clock) and max(clock)-min(clock)>10,
              "no_black_frames":picture["dark_frames"]==0,"no_one_second_freeze":picture["longest_static_sec"]<1.,
              "fresh_syphon_frames":report["syphon"]["new_frames"]>=DURATION*FPS*.65,
              "continuous_wallclock":abs(report["syphon"]["acquisition_seconds"]-(DURATION-1/FPS))<.25 and
                    picture["decoded_frames"]==DURATION*FPS and presentation["maximum_frame_period_error_ms"]<.05,
              "correct_streams":len(streams["silent"])==1 and len(streams["listening"])==2 and
                        all(abs(float(stream["duration"])-DURATION)<.05 for group in streams.values() for stream in group),
              "identical_encoded_video":hashes[0]==hashes[1], "music_matches":min(v["correlation"] for v in sync)>.80 and
                     max(abs(v["source_minus_video_ms"]+report["audio_start_minus_capture_ms"]) for v in sync)<28}
    dimensions = (1920,540) if compare else SIZE
    checks["native_paired_960x540" if compare else "native_1080p"] = (report["syphon"].get("source_size")==list(SIZE) and all(
        [(s["width"],s["height"]) for s in group if s["codec_type"]=="video"]==[dimensions] for group in streams.values()))
    if compare:
        checks["old_panel_live_and_lit"] = old["dark_frames"]==0 and old["longest_static_sec"]<1.
        checks["new_panel_live_and_lit"] = picture["dark_frames"]==0 and picture["longest_static_sec"]<1.
        checks["bend_images_differ"] = differences["bend_53_74_p10_p50_p90"][1] > 1.
    if report.get("capture_identity"):
        checks["project_and_lens_unchanged"] = report["capture_identity"]["unchanged_during_capture"]
    report.update(picture=picture,transitions=events,largest_background_changes=strongest,contact_sheet_seconds=timing,
                  music_sync=sync,streams=streams,frame_timestamps=presentation,picture_packet_sha256=hashes[0],checks=checks,
                  landscape_measurement="1s averages in the outer 30% on both sides between 10% and 71% height. RGB deltas use 8-bit codes. Gradient similarity compares normalized luminance derivatives on each flank, compensating for exposure changes. Landscape identities require inspection of the stills.")
    dest.write_text(json.dumps(report,separators=(",",":"))+"\n")
    print(json.dumps({"checks":checks,"picture":picture,"transitions":events,"music_sync":sync},indent=2),flush=True)
    if not all(checks.values()):
        raise SystemExit("Dune take did not pass all checks; see "+str(dest))
    if compare:
        bend_excerpt(local,args.music)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out",type=Path,default=EDITION5/"review")
    p.add_argument("--local-audio",type=Path,default=EDITION5.parent/"review/local"/EDITION5.name)
    p.add_argument("--music",type=Path,default=MUSIC)
    p.add_argument("--project",type=Path,help=f"verify the probe and its referenced Dune lens; live default when present: {DEFAULT_PROJECT}")
    p.add_argument("--review-only",action="store_true",help="remeasure saved film, telemetry and audio without opening live endpoints")
    p.add_argument("--compare-bend",action="store_true",help=f"record both road versions from {PAIR_SERVER}; default --project {PAIR_PROJECT}")
    run(p.parse_args())
