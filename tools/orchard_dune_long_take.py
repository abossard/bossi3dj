"""Capture one uninterrupted 90-second Dune Freight performance from the loaded Edition V --dune-take probe.

    .venv/bin/python tools/orchard_dune_long_take.py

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
from PIL import Image

from orchard_echo_comparison import FF, launch
from orchard_revision_review import sheet
from orchard_space_rehearsal import CINEMA_TRACKS, EDITION5, FPS, RATE, score_pcm
from showcase_rehearsal import MUSIC, ROOT, audit_music, send, sync_stereo, telemetry
import magicproj


DURATION = 90
SONG = CINEMA_TRACKS[2]
SERVER = "Night Orchard Dune Long Take"
DEFAULT_PROJECT = Path("/tmp/Dune-Freight-Long-Take.magic")
SIZE = (1920,1080)
TITLE = "Dune Freight long take"
FIXED = {"RouteIndex":2., "RouteTarget":2., "Zoom":.18, "CenterX":.5, "CenterY":.5, "Rotation":.5,
         "FocusPlane":.50, "Aperture":.32, "FaceMix":.15, "WorldSeed":.37}
INPUTS = {k:v for k,v in FIXED.items() if k not in ("RouteIndex","RouteTarget","FaceMix")}
INPUTS.update(Chapter=2/3, Opposite=FIXED["FaceMix"], React=.90, Structure=.48, ArchiveMix=.12,
              LaserLevel=.38, ChromaticAberration=.20)
SPEED = .47
METERS = (*FIXED, "DuneClock", "DuneMix", "DuneSeedA", "DuneSeedB", "Vol", "BassDrive", "KickDrive",
          "BeatSeconds", "aBPM", "TravelClock")


class Desk:
    def __init__(self, udp):
        self.udp = udp
        self.last = {}
        self.history = defaultdict(list)

    def poll(self):
        batch = defaultdict(list)
        telemetry(self.udp,batch)
        for name in METERS:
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


def capture(pcm, folder, video):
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
        desk = Desk(udp)
        bridge = launch(stack,[sys.executable,str(ROOT/"tools/orchard_audio_input.py"),"--port","19346"])
        recorder = launch(stack,[sys.executable,str(ROOT/"tools/syphon_record.py"),"--app","Magic","--server",SERVER,
                          "--ready",str(ready),"--flag",str(start_file),"--seconds",str(DURATION),"--fps",str(FPS),
                          "--size",f"{SIZE[0]}x{SIZE[1]}","--hardware-h264","--vflip","--wall-clock","--out",str(video)],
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
        send(udp,MotionSpeed=SPEED)
        desk.history = defaultdict(list,{k:[v] for k,v in desk.last.items()})
        start_file.touch()
        begin = time.monotonic()
        trace = []
        while recorder.poll() is None:
            desk.poll()
            now = time.monotonic()
            if not trace or now-trace[-1][0]>=.15:
                trace.append((now,desk.last.copy()))
            if bridge.poll() is not None or now-begin>DURATION+20:
                raise RuntimeError("Audio bridge or Syphon capture stopped responding")
            time.sleep(.008)
        raw,_ = recorder.communicate()
        if recorder.returncode or player.wait(timeout=8):
            raise RuntimeError("Capture or playback failed")
    syphon = json.loads(raw)
    start = syphon.pop("start_monotonic")
    syphon.pop("out",None)
    trace = [{"sec":round(t-start,3),**{k:round(v,5) for k,v in values.items()}}
             for t,values in trace if 0<=t-start<=DURATION]
    ranges = {k:{"min":round(min(v),6),"max":round(max(v),6),"observations":len(v)}
              for k,v in desk.history.items() if v}
    return start,audio_start,syphon,trace,ranges


def distance(a,b):
    return float(np.mean(np.abs(a.astype(np.float32)-b.astype(np.float32))))


def image_metrics(movie):
    """Stream one second at a time. Measure all frames, then retain one small geography view per second."""
    width,height = 160,90
    command = FF+["-i",str(movie),"-an","-vf",f"scale={width}:{height}:flags=area","-f","rawvideo","-pix_fmt","rgb24","-"]
    steps,lights,flanks = [],[],[]
    previous = None
    with subprocess.Popen(command,stdout=subprocess.PIPE) as process:
        while buf:=process.stdout.read(width*height*3*FPS):
            rgb = np.frombuffer(buf,np.uint8).reshape(-1,height,width,3)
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
    repeat = longest = 0
    for stagnant in steps<.05:
        repeat = repeat+1 if stagnant else 0
        longest = max(longest,repeat)
    return {"decoded_frames":len(lights),"dark_frames":int((lights<1.5).sum()),"luma_min":round(float(lights.min()),3),
            "luma_median":round(float(np.median(lights)),3),"longest_static_sec":round(longest/FPS,3),
            "frame_rgb_step_p50_p95_p100":np.quantile(steps,[.5,.95,1]).round(3).tolist()}, flanks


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


def project_identity(path):
    path = path.resolve()
    project = path.read_bytes()
    root = magicproj.parse(project)
    if root.get("videoSharingName") != SERVER:
        raise ValueError(f"{path} does not publish {SERVER}")
    scene = magicproj.find_scene(root,"Dune Freight")
    lenses = {(path.parent/node.get("isfFilename")).resolve() for node in magicproj.scene_nodes(scene)
              if node.get("isfFilename") and Path(node.get("isfFilename")).name=="DuneFreightLens.fs"}
    if len(lenses)!=1:
        raise ValueError(f"Expected one shared DuneFreightLens.fs in the probe; found {lenses}")
    lens = lenses.pop()
    return {"project":str(path),"project_sha256":hashlib.sha256(project).hexdigest(),
            "lens":str(lens),"lens_sha256":hashlib.sha256(lens.read_bytes()).hexdigest()}


def run(args):
    args.out.mkdir(parents=True,exist_ok=True)
    args.local_audio.mkdir(parents=True,exist_ok=True)
    public = args.out/(TITLE+".mp4")
    local = args.local_audio/(TITLE+" with music.mp4")
    dest = args.out/(TITLE+".json")
    if args.review_only:
        report = json.loads(dest.read_text())
        if args.project:
            current = project_identity(args.project)
            if not all(report.get("capture_identity",{}).get(k)==current[k] for k in ("project_sha256","lens_sha256")):
                raise ValueError("The supplied probe and lens differ from the recorded digests")
    else:
        project = args.project or (DEFAULT_PROJECT if DEFAULT_PROJECT.exists() else None)
        identity = project_identity(project) if project else None
        with tempfile.TemporaryDirectory(prefix="orchard-dune-take-") as tmp:
            folder = Path(tmp)
            raw = folder/"program.mp4"
            pcm = score_pcm(folder,args.music,DURATION,(SONG,),1)
            start,audio,stats,trace,ranges = capture(pcm,folder,raw)
            if identity:
                try:
                    identity["unchanged_during_capture"] = identity==project_identity(project)
                except (ValueError,OSError,KeyError) as error:
                    identity.update(unchanged_during_capture=False,end_check_error=str(error))
            shared = pcm.read_bytes()
            aligned = sync_stereo(shared,start,audio,DURATION)
            heard = folder/"heard.wav"
            with wave.open(str(heard),"wb") as w:
                w.setparams((2,2,RATE,0,"NONE","not compressed"))
                w.writeframes(aligned)
            paired = folder/"listening.mp4"
            subprocess.run(FF+["-y","-i",str(raw),"-i",str(heard),"-map","0:v:0","-map","1:a:0","-c:v","copy",
                              "-c:a","aac","-b:a","256k","-movflags","+faststart",str(paired)],check=True)
            shutil.move(raw,public)
            shutil.move(paired,local)
            report = {"scene":"Dune Freight","server":SERVER,"seconds":DURATION,"fps":FPS,"track":SONG[1],
                      "source_seek":SONG[2],"source_pcm_sha256":hashlib.sha256(shared).hexdigest(),
                      "audio_start_minus_capture_ms":round((audio-start)*1000,2),"requested_controls":INPUTS,
                      "motion_speed":SPEED,"syphon":stats,"received_meter_ranges":ranges,"trace":trace,
                      "capture_identity":identity,
                      "trace_method":"Changed-only Magic OSC values held between reports; samples share Syphon's monotonic clock."}
            dest.write_text(json.dumps(report,separators=(",",":"))+"\n")
    picture,flanks = image_metrics(public)
    events,strongest = landscapes(report["trace"],flanks)
    timing = evidence(public,events,strongest,args.out/(TITLE+".jpg"))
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
              "native_1080p":report["syphon"].get("source_size")==list(SIZE) and all(
                  [(s["width"],s["height"]) for s in group if s["codec_type"]=="video"]==[SIZE] for group in streams.values()),
              "identical_encoded_video":hashes[0]==hashes[1], "music_matches":min(v["correlation"] for v in sync)>.80 and
                     max(abs(v["source_minus_video_ms"]+report["audio_start_minus_capture_ms"]) for v in sync)<28}
    if report.get("capture_identity"):
        checks["project_and_lens_unchanged"] = report["capture_identity"]["unchanged_during_capture"]
    report.update(picture=picture,transitions=events,largest_background_changes=strongest,contact_sheet_seconds=timing,
                  music_sync=sync,streams=streams,frame_timestamps=presentation,picture_packet_sha256=hashes[0],checks=checks,
                  landscape_measurement="1s averages in the outer 30% on both sides between 10% and 71% height. RGB deltas use 8-bit codes. Gradient similarity compares normalized luminance derivatives on each flank, compensating for exposure changes. Landscape identities require inspection of the stills.")
    dest.write_text(json.dumps(report,separators=(",",":"))+"\n")
    print(json.dumps({"checks":checks,"picture":picture,"transitions":events,"music_sync":sync},indent=2),flush=True)
    if not all(checks.values()):
        raise SystemExit("Dune take did not pass all checks; see "+str(dest))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out",type=Path,default=EDITION5/"review")
    p.add_argument("--local-audio",type=Path,default=EDITION5.parent/"review/local"/EDITION5.name)
    p.add_argument("--music",type=Path,default=MUSIC)
    p.add_argument("--project",type=Path,help=f"verify the probe and its referenced Dune lens; live default when present: {DEFAULT_PROJECT}")
    p.add_argument("--review-only",action="store_true",help="remeasure saved film, telemetry and audio without opening live endpoints")
    run(p.parse_args())
