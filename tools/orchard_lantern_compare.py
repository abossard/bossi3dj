"""Capture the original and revised Briar Causeway simultaneously, with Goliath.

    .venv/bin/python tools/orchard_lantern_compare.py --prepare-only
    .venv/bin/python tools/orchard_lantern_compare.py
    .venv/bin/python tools/orchard_lantern_compare.py --previous PATH_TO_OUR_PRIVATE_TAKE

The two complete 960x540 pictures occupy x=0/960, y=270..809 in a
1920x1080 program. Both programs read the same Magic globals in the same
render. Camera cuts and journey distance affect the right branch only.
"""
import argparse
from collections import defaultdict
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

from orchard_echo_comparison import FF, launch
from orchard_instrument_atlas import production_render_hash
from orchard_instrument_rehearsal import open_publisher
from orchard_lantern_soundcheck import (LOCAL, PRODUCTION, SCORE, Meters, bound_udp, guard_processes,
                                       make_probe, opened_take, put_json)
from orchard_space_rehearsal import FPS, RATE, score_pcm
from showcase_rehearsal import MUSIC, ROOT, audit_music, sync_stereo, telemetry
import magicproj as mp
import night_orchard as show
from isf_studio import imported_images, source_metadata
from orchard_lantern import WORLD_INDEX

TITLE = "Briar Causeway"
VI = show.EDITION6/"Night Orchard VI MIDImix Audio Bridge.magic"
PAIR = show.EDITION5/"shaders/ComparisonPair.fs"
ROUTE = [name for _, bank in show.banks_for_edition(7) for name in bank].index(TITLE)
DURATION = 96
CAMERAS = ((0, "Signature"), (12, "Bird's-eye"), (36, "Isometric"), (62, "Low perspective"))
JUMPS = (6.0, 28.0, 52.0, 83.0)
DISTANCE = "CompareBriarDistance"
METERS = ("BankIndex", "RouteIndex", "RouteTarget", "LanternUseOriginal", "LanternProjection",
          "TravelClock", "LanternJourney", "LanternJourneyClock", DISTANCE, "HoldFreeze",
          "Vol", "BassDrive", "KickDrive", "HatDrive", "EnergyDrive", "RetroLeap", "FireBlast")


def paired_assets():
    paths={PAIR}
    for project in (VI,PRODUCTION):
        doc=mp.read(project)
        for scene in (mp.scenes(doc)[0],mp.find_scene(doc,TITLE)):
            for node in scene.findall(".//Node[@isfFilename]"):
                src=(project.parent/node.get("isfFilename")).resolve(strict=True)
                paths.add(src)
                _,_,info=source_metadata(src)
                paths.update(imported_images(src,info).values())
    files={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
    atlas=show.EDITION7/"shaders/LanternVolumes.png"
    n=WORLD_INDEX[TITLE]
    with Image.open(atlas) as image:
        x=(n%6)*384
        y=image.height-(n//6+1)*192
        tile=image.crop((x,y,x+384,y+192))
    return {"files":files,"atlas_subject_index":n,"atlas_png_crop_xywh":[x,y,384,192],
            "atlas_subject_pixels_sha256":hashlib.sha256(tile.tobytes()).hexdigest()}


def make_comparison(out, server, ingress, egress):
    # A repeat may open inside the previous private Magic process. Identical
    # source bytes retain their identity; changed ISFs/PNGs get a new module
    # name so the graphics server cannot reuse last take's compiled shader.
    make_probe(PRODUCTION, out, server, ingress, egress, fresh=True)
    source, root = mp.read(VI), mp.read(out)
    root = mp.add_global(root, DISTANCE, 0, "calc", [("Expression",
                         "max(0,LanternJourneyClock-LanternEntryBriarCauseway)")])
    for name, path in (("HoldFreeze", "pad/HoldFreeze"), ("LanternJourney", "LanternJourney")):
        mp.set_source(root, mp.find_global(root,name),"osc:/orchard/"+path)
    master = mp.scenes(root)[0]
    children = master.find("./Root/Node/Children")
    current = children[0]
    builder = mp.Builder()
    builder._id = mp.next_id(root)
    scene = builder.scene("Comparison nodes")

    def append(node):
        master.find("Nodes").append(node)
        ET.SubElement(root.find("./Tabs/Tab"),"Node",x="900",y=str(900+100*len(master.find("Nodes"))),
                      id=node.get("id"),expanded="0")
        return node.get("id")

    def clone(node, child=None):
        # Preserve every original input value and modifier. The target global IDs
        # differ between the VI and VII binaries, so relink by their actual names.
        copy = deepcopy(node)
        copy.set("id",str(builder.new_id()))
        edges = copy.find("Children")
        edges.clear()
        if child is not None:
            ET.SubElement(edges,"Child",id=child)
        for old, new in zip(mp.params(node),mp.params(copy)):
            new.set("id",str(builder.new_id()))
            binding = mp.describe_source(old,source)
            if binding.startswith("global:"):
                mp.set_source(root,new,binding)
            elif binding!="manual":
                raise ValueError(f"Unrecognised source on original program: {binding}")
        return append(copy)

    def add(plugin,values,inputs=(),shader=None):
        spec = scene.node(plugin,values,inputs=[SimpleNamespace(id=child) for child in inputs],isf=shader)
        pending = []
        node = spec.element(root,pending)
        for iv, binding, mods in pending:
            mp.set_source(root,iv,binding)
            mp.set_modifiers(iv,mods)
        return append(node)

    original = mp.find_scene(source,TITLE)
    left_node = next(n for n in mp.scene_nodes(original) if n.get("isfFilename"))
    left = clone(left_node)
    chain = [left_node.get("pluginName")]
    original_master = mp.scenes(source)[0]
    for n in mp.scene_nodes(original_master):
        if n.get("isfFilename"):
            left = clone(n,left)
            chain.append(n.get("pluginName"))
    if chain != ["LanternRun","PracticalBloom","SpectralGlass","OrchardStage","RetroGridFinish"]:
        raise ValueError(f"Unexpected VI finishing chain: {chain}")
    # Right is the original output of the complete VII master and route graph.
    size = {"Width":960,"Height":540,"Scale":1}
    pics=[add("Resolution",size,[child]) for child in (left,current.get("id"))]
    current.set("id",add(PAIR.stem,{},pics,str(PAIR)))
    existing = {row["message"] for row in mp.osc_senders(root)}
    for name in METERS:
        address="/orchard/probe/"+name
        if address not in existing:
            node=add("OSCSender",{"IP Addr.":"127.0.0.1","Port":str(egress),"Message":address,"Value":("global:"+name,)})
            ET.SubElement(children,"Child",id=node)
    problems=mp.check(root,out.parent)
    if problems:
        raise ValueError(str(problems))
    mp.write(out,root)
    return chain


class Desk(Meters):
    def __init__(self, udp, port):
        super().__init__(udp,port)
        self.series=defaultdict(list)
        self.trace=[]

    def poll(self):
        batch=defaultdict(list)
        telemetry(self.udp,batch)
        now=time.monotonic()
        for name in METERS:
            vs=batch.get("/orchard/probe/"+name)
            if vs:
                self.last[name]=vs[-1]
                self.series[name].extend((now,v) for v in vs)
        if not self.trace or now-self.trace[-1][0]>.075:
            self.trace.append((now,self.last.copy()))

    def pause(self, sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            self.poll()
            time.sleep(.008)

    def prepare(self):
        self.send("LanternJourney",0)
        self.send("pad/HoldFreeze",1)
        self.wait_for({"HoldFreeze":1})
        self.send("LanternOriginal",1)
        self.pause(.25)
        self.send("LanternOriginal",0)
        self.send("pad/BankLeft",1)
        self.wait_for({"BankIndex":ROUTE//4})
        self.send("pad/BankLeft",0)
        self.send("Chapter",(ROUTE%4)/3)
        self.wait_for({"RouteIndex":ROUTE,"RouteTarget":ROUTE,"LanternUseOriginal":0})
        # Warm both selection paths while the journey is stationary.
        self.send("LanternView",.82)
        self.wait_for({"LanternProjection":3})
        self.pause(.45)
        self.send("LanternView",.02)
        self.wait_for({"LanternProjection":0})
        # Re-enter the actual route so its shipped entry expression samples the
        # current JourneyClock. Measure the first subsequent sample in the film.
        self.send("Chapter",0)
        self.wait_for({"RouteIndex":ROUTE-1})
        self.send("Chapter",(ROUTE%4)/3)
        self.wait_for({"RouteIndex":ROUTE,"RouteTarget":ROUTE})
        self.pause(.35)
        if self.last.get(DISTANCE,0)>.025:
            raise RuntimeError("Briar journey moved during frozen scene-entry preparation")
        self.send("LanternJourney",.64)
        self.wait_for({"LanternJourney":.64})
        self.series.clear()
        self.trace.clear()


def capture(out,tmp,pcm,server,desk):
    playerbin=tmp/"player"
    flags=subprocess.check_output(["pkg-config","--cflags","--libs","portaudio-2.0"],text=True).split()
    subprocess.run(["cc","-std=c11",str(ROOT/"tools/orchard_music_player.c"),*flags,"-o",str(playerbin)],check=True)
    ready, flag=tmp/"ready",tmp/"start"
    raw_movie=out/"Paired Syphon.mp4"
    env=dict(os.environ,PYTHONPATH=os.environ.get("SYPHON_PYTHONPATH",str(Path.home()/".local/lib/python3.13/site-packages")))
    with ExitStack() as stack:
        bridge=launch(stack,[sys.executable,str(ROOT/"tools/orchard_audio_input.py"),"--port",str(desk.target[1])])
        rec=launch(stack,[sys.executable,str(ROOT/"tools/syphon_record.py"),"--app","Magic","--server",server,
                   "--ready",str(ready),"--flag",str(flag),"--seconds",str(DURATION),"--fps",str(FPS),
                   "--hardware-h264","--hardware-bitrate","12M","--vflip","--wall-clock","--size","1920x1080",
                   "--out",str(raw_movie)],env=env,stdout=subprocess.PIPE,text=True)
        limit=time.monotonic()+40
        while not ready.is_file():
            if rec.poll() is not None or bridge.poll() is not None or time.monotonic()>limit:
                raise RuntimeError("Syphon recorder or BlackHole bridge failed to arm")
            desk.pause(.05)
        desk.prepare()
        print("Ready on Briar Causeway, journey held at origin",flush=True)
        player=launch(stack,[str(playerbin),str(pcm)],stdout=subprocess.PIPE,text=True)
        if not select.select([player.stdout],[],[],12)[0]:
            raise RuntimeError("Missing BlackHole stereo DAC timestamp")
        dac=float(player.stdout.readline().strip())
        events=[(0.,"pad/HoldFreeze",0.)]
        events.extend((sec,"LanternView",(i+.16)/4) for i,(sec,_) in enumerate(CAMERAS) if i)
        for onset in JUMPS:
            events.extend(((onset,"pad/HitBlast",1.),(onset+.28,"pad/HitBlast",0.)))
        sent=[]
        stopped=threading.Event()
        def play_cues():
            for sec,path,value in sorted(events):
                if stopped.wait(max(0.,dac+sec-time.monotonic())):
                    return
                desk.send(path,value)
                sent.append((time.monotonic(),path,value))
        conductor=threading.Thread(target=play_cues,daemon=True)
        conductor.start()
        try:
            flag.touch()
            while rec.poll() is None:
                desk.poll()
                if bridge.poll() is not None or time.monotonic()-dac>DURATION+25:
                    raise RuntimeError("Audio input or Syphon capture failed")
                time.sleep(.006)
        finally:
            stopped.set()
            conductor.join()
        stdout,_=rec.communicate()
        if rec.returncode or player.wait(timeout=8):
            raise RuntimeError("Media capture did not finish")
    stats=json.loads(stdout)
    start=stats["start_monotonic"]
    film=out/"Briar Causeway - Goliath.mp4"
    stereo=sync_stereo(pcm.read_bytes(),start,dac,DURATION)
    subprocess.run(FF+["-i",str(raw_movie),"-f","s16le","-ar",str(RATE),"-ac","2","-i","pipe:0",
                   "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(film)],
                   input=stereo,check=True)
    trace=[dict(second=round(t-start,4),**{k:round(v,6) for k,v in row.items()})
           for t,row in desk.trace if -.10<=t-start<=DURATION+.1]
    put_json(out/"clock trace.json",trace)
    gestures=[dict(second=round(t-start,4),input=path,value=v) for t,path,v in sent]
    return film,stats,trace,gestures,start


def audit(out,film,stats,trace,gestures,desk,start,music):
    raw=subprocess.check_output(FF+["-i",str(film),"-an","-vf","crop=1920:540:0:270,scale=192:54:flags=area",
                                   "-f","rawvideo","-pix_fmt","rgb24","-"])
    rgb=np.frombuffer(raw,np.uint8).reshape(-1,54,192,3).astype(np.int16)
    music_proof=audit_music(film,music,DURATION,(SCORE,))[SCORE[0]]
    checks={"full 96 seconds":len(rgb)==DURATION*FPS,"source audio at three anchors":min(v["correlation"] for v in music_proof)>.85}
    receipts=[]
    board=Image.new("RGB",(960,4*294),"#111317")
    draw=ImageDraw.Draw(board)
    for i,(lo,name) in enumerate(CAMERAS):
        hi=CAMERAS[i+1][0] if i+1<len(CAMERAS) else DURATION
        snap=next((r for r in trace if r["second"]>=lo-.2 and r.get("LanternProjection")==i and r.get("HoldFreeze")==0),None)
        held=[row for row in trace if lo+.7<row["second"]<hi-.3]
        left,right=np.split(rgb[lo*FPS:hi*FPS],2,axis=2)
        values={}
        for label,frames in (("original",left),("revision",right)):
            levels=frames.mean(axis=(1,2,3))
            steps=np.abs(np.diff(frames[::6],axis=0)).mean(axis=(1,2,3))
            values[label]={"min_mean":round(float(levels.min()),3),"quarter_second_motion":round(float(np.median(steps)),3)}
            checks[f"{name}: {label} live"]=bool(levels.min()>2 and np.median(steps)>.15)
        checks[name+" measured camera"]=bool(snap and held and all(row.get("LanternProjection")==i for row in held))
        checks[name+" same Briar route"]=bool(held and all(row.get("RouteIndex")==ROUTE and row.get("LanternUseOriginal")==0 for row in held))
        delta=float(np.abs(left[::12]-right[::12]).mean())
        checks[name+" distinct branches"]=delta>3
        from_distance=held[0].get(DISTANCE,0) if held else 0
        to_distance=held[-1].get(DISTANCE,0) if held else 0
        checks[name+" advances"]=to_distance-from_distance>1.
        receipts.append({"camera":name,"planned":lo,"observed":None if not snap else snap["second"],
                         "journey_clock_at_switch":None if not snap else snap.get("LanternJourneyClock",0),
                         "distance_at_switch":None if not snap else snap.get(DISTANCE,0),
                         "distance_interval":[from_distance,to_distance],"mean_difference":round(delta,3),**values})
        sec=(lo+hi)/2
        frame=subprocess.check_output(FF+["-ss",str(sec),"-i",str(film),"-frames:v","1",
                          "-vf","crop=1920:540:0:270,scale=960:270","-pix_fmt","rgb24","-f","rawvideo","-"])
        board.paste(Image.frombytes("RGB",(960,270),frame),(0,i*294))
        draw.text((8,i*294+274),f"Original VI  /  Briar Causeway                             VII  /  {name} at {sec:g}s",fill="#eee8db")
    board.save(out/"Briar camera pairs.jpg",quality=94)
    distances=[r[DISTANCE] for r in trace if r.get(DISTANCE) is not None and 0<=r["second"]<DURATION]
    checks["distance never retreats"]=bool(distances and min(np.diff(distances),default=0)>=-.001)
    checks["begins at entry"]=bool(distances and distances[0]<.5)
    audio={}
    for name in ("Vol","BassDrive","KickDrive","HatDrive","EnergyDrive"):
        values=[v for t,v in desk.series[name] if 0<=t-start<DURATION]
        audio[name]={"count":len(values),"minimum":min(values,default=0),"maximum":max(values,default=0)}
        checks[name+" varied"]=len(set(values))>=8 and max(values,default=0)-min(values,default=0)>.025
    return dict(checks=checks,camera_cues=receipts,music=music_proof,audio=audio,gestures=gestures,
                journey_start=distances[0] if distances else None,journey_end=distances[-1] if distances else None)


def prior_publisher(path, *, connect=True):
    path=path.resolve()
    if path.parent!=LOCAL.resolve():
        raise ValueError("Previous take must be a local private Edition VII rehearsal")
    if path.name.startswith("soundcheck-"):
        return opened_take(path,PRODUCTION,current=False,connect=connect)
    if not path.name.startswith("briar-pair-"):
        raise ValueError("Unknown private rehearsal directory")
    data=json.loads((path/"validation.json").read_text())
    project=path/"Briar Comparison.magic"
    server="Briar comparison "+path.name.removeprefix("briar-pair-")
    if (Path(data.get("private_project","")).resolve()!=project or data.get("server")!=server
            or data.get("publisher",{}).get("server")!=server+" - Magic"
            or data.get("route")!=TITLE or hashlib.sha256(project.read_bytes()).hexdigest()!=data.get("probe_sha256")
            or mp.read(project).get("videoSharingName")!=server):
        raise ValueError("The private project and prior publisher receipt do not match")
    if connect:
        raw=subprocess.check_output(["python3",str(Path(mp.__file__)),"grab","--app","Magic",
                                     "--server",server,"--timeout","8"],text=True)
        live=json.loads(raw)
        if live.get("server")!=server+" - Magic" or live.get("lit",0)<.01:
            raise RuntimeError("The previous private comparison is no longer publishing its pictures")
    return data


def low_camera_study(previous,current,out):
    times=(65,70,75,79,85,91)
    sheet=Image.new("RGB",(960,294*len(times)),"#111317")
    draw=ImageDraw.Draw(sheet)
    for row,sec in enumerate(times):
        for side,(title,film) in enumerate((("First capture",previous),("Revised camera",current))):
            raw=subprocess.check_output(FF+["-ss",str(sec),"-i",str(film),"-frames:v","1",
                    "-vf","crop=960:540:960:270,scale=480:270:flags=area","-pix_fmt","rgb24","-f","rawvideo","-"])
            x,y=side*480,row*294
            sheet.paste(Image.frombytes("RGB",(480,270),raw),(x,y))
            draw.text((x+7,y+274),f"{title}  /  low perspective at {sec}s",fill="#eee8db")
    sheet.save(out/"Low camera revisions.jpg",quality=94)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--previous",type=Path,help="the exact private soundcheck or previous Briar pair to replace, if Magic is active")
    parser.add_argument("--music",type=Path,default=MUSIC)
    args=parser.parse_args()
    LOCAL.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix="briar-pair-",dir=LOCAL))
    report={"status":"preparing","duration":DURATION,"route":TITLE,"route_index":ROUTE,"source_song":SCORE,
            "frame_layout":"1920x1080; left and right 960x540 at (0,270), (960,270)"}
    print(out,flush=True)
    try:
        with bound_udp() as udp,tempfile.TemporaryDirectory(dir=out) as temp:
            work=Path(temp)
            server="Briar comparison "+out.name.removeprefix("briar-pair-")
            project=out/"Briar Comparison.magic"
            with bound_udp() as incoming:
                port=incoming.getsockname()[1]
                chain=make_comparison(project,server,port,udp.getsockname()[1])
                report.update(server=server,private_project=str(project),left_chain=chain,input_port=port,meter_port=udp.getsockname()[1],
                              original_hash=production_render_hash(VI),revision_hash=production_render_hash(PRODUCTION),
                              probe_sha256=hashlib.sha256(project.read_bytes()).hexdigest(),paired_assets=paired_assets())
                pcm=score_pcm(work,args.music,DURATION+1,(SCORE,),cues_per_track=1)
                if args.prepare_only:
                    report["status"]="prepared"
                    return 0
                state=guard_processes(owned=bool(args.previous))
                report["before_open"]=state
                if state["magic_pids"]:
                    old=prior_publisher(args.previous)
                    report["replaced_private_publisher"]=old["server"]
            report["publisher"]=open_publisher(project,server)
            report["status"]="recording"
            put_json(out/"validation.json",report)
            desk=Desk(udp,port)
            movie,stats,trace,gestures,start=capture(out,work,pcm,server,desk)
            report.update(film=movie.name,acquisition=stats,status="auditing")
            put_json(out/"validation.json",report)
            result=audit(out,movie,stats,trace,gestures,desk,start,args.music)
            report.update(result)
            if args.previous and args.previous.name.startswith("briar-pair-"):
                old=prior_publisher(args.previous,connect=False)
                if old.get("passed") and (args.previous/old["film"]).is_file():
                    low_camera_study(args.previous/old["film"],movie,out)
                    report["low_camera_study"]="Low camera revisions.jpg"
            report["checks"]["both shipping programs unchanged"]=report["original_hash"]==production_render_hash(VI) and report["revision_hash"]==production_render_hash(PRODUCTION)
            passed=all(report["checks"].values())
            report.update(status="passed" if passed else "failed",passed=passed)
            return 0 if passed else 1
    except (RuntimeError,ValueError,OSError,subprocess.SubprocessError) as exc:
        report.update(status="blocked",reason=str(exc))
        print(exc,file=sys.stderr)
        return 2
    finally:
        put_json(out/"validation.json",report)
        print(f"{report['status']}: {out/'validation.json'}",flush=True)


if __name__=="__main__":
    raise SystemExit(main())
