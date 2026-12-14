"""Capture the real Blender output on the private rehearsal route."""
import argparse
import gzip
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from osc.lab import encode_message
from studio.build import check_movie, verify, blender_command
from studio.preview import check_motion
from studio.projects import mp,save,sha

PORT=19472
PAGE="http://127.0.0.1:19473"
SERVER="BORG_TEST"


def state():
    with urlopen(PAGE+"/api/state",timeout=2) as reply:
        d=json.load(reply)
    if d["scene"]!="SYNTH-BORG" or d["osc"]["port"]!=PORT:
        raise ValueError("The rehearsal ports belong to a different scene.")
    return d


def start(folder,show):
    try:
        d=state()
    except OSError:
        exe=blender_command()[0]
        proc=subprocess.Popen([exe,"--enable-autoexec",folder/show["blend"]],cwd=folder,
                              env=dict(os.environ,BOSSI3DJ_BORG_TEST="1"))
    else:
        if d["version"]!=show["version"]:raise ValueError("A different edition is using the rehearsal port.")
        proc=None
    try:
        end=time.monotonic()+100
        while time.monotonic()<end and (proc is None or proc.poll() is None):
            try:
                data=state()
                if data["version"]==show["version"] and data["playing"] and data["syphon"]["frames"]>10:
                    return proc
            except OSError:pass
            time.sleep(.2)
        raise RuntimeError("The rehearsal scene has no moving output.")
    except Exception:
        if proc and proc.poll() is None:proc.terminate()
        raise


def music():
    source=ROOT/"docs/port/osc/show__drowning.jsonl.gz"
    keys={"/vj/level","/vj/bass","/vj/beat","/vj/shock"}
    if not source.exists():
        print("No recorded input. Capturing independent circulation and manual cues.")
        return []
    with gzip.open(source,"rt") as fp:
        meta=json.loads(next(fp))
        print("Magic trace",meta["project"],meta["packets"],"packets",sha(source))
        return [(r["t"]-54,r["a"],r["v"][0]) for r in map(json.loads,fp)
                if 54<=r["t"]<108 and r["a"] in keys]


def capture(folder):
    show=verify(folder)
    if show["id"]!="borg":raise ValueError("Select a SYNTH-BORG build.")
    output=folder.parents[1]/"borg"
    output.mkdir(exist_ok=True,parents=True)
    track=music()
    shots=[(0,1,"Orbit"),(4,2,"Approach"),(12,3,"Night Exchange"),(16,4,"Ride"),
           (22,6,"Platform"),(29,5,"Street"),(32.5,7,"Swarm"),(40,9,"Power grid"),
           (44,8,"Skyline"),(48,1,"Return")]
    cues=[(t,"city_view",v) for t,v,_ in shots]+[(0,"cam_speed",.3),(0,"traffic",.48),
          (1.6,"signal",1),(14,"signal",1),(23,"signal",1),(34,"disrupt",1),
          (40.2,"signal",1),(41.2,"signal",1),(45.6,"city_glow",.61)]
    cues.sort()
    proc=start(folder,show)
    try:
        with TemporaryDirectory(dir=output) as tmp,socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            path=Path(tmp)
            def send(key,v):
                sock.sendto(encode_message(key,[v]),("127.0.0.1",PORT))
            send("/vj/city_view",1)
            send("/vj/height",1.)
            seconds=53
            ready=path/"ready"
            movie=path/"rehearsal.mp4"
            rec=ROOT/"tools/syphon_record.py"
            extra=["--wall-clock","--hardware-h264","--hardware-bitrate","20M"] if "--wall-clock" in rec.read_text() else []
            cmd=[mp.SYPHON_PYTHON,rec,"--app","Blender","--server",SERVER,"--seconds",str(seconds),
                 "--fps","24","--size","1920x1080","--vflip","--ready",ready,"--out",movie,*extra]
            recorder=subprocess.Popen(cmd,env=dict(os.environ,PYTHONPATH=mp.SYPHON_PATH))
            try:
                start_wait=time.monotonic()
                while not ready.exists():
                    if recorder.poll() is not None or time.monotonic()-start_wait>30:raise RuntimeError("No Syphon texture.")
                    time.sleep(.04)
                first=state()
                clock=time.monotonic()
                i=k=0
                samples=[]
                for step in range(seconds*30):
                    time.sleep(max(0,clock+step/30-time.monotonic()))
                    t=step/30
                    while k<len(cues) and t>=cues[k][0]:
                        at,key,v=cues[k]
                        print(at,key,v,flush=True)
                        send("/vj/"+key,v)
                        if key in ("signal","disrupt"):send("/vj/"+key,0)
                        k+=1
                    if 4<=t<=12:send("/vj/height",1-.88*(t-4)/8)
                    while i<len(track) and track[i][0]<=t:
                        _,address,value=track[i]
                        send(address,value)
                        i+=1
                    if step%15==0:
                        d=state()
                        samples.append(dict(time=t,view=d["camera"],frames=d["syphon"]["frames"],
                                            rider=d["city"]["rider"],lit=d["city"]["lit"],closed=d["city"]["closures"]))
                if recorder.wait(timeout=30)!=0:raise RuntimeError("Recording failed.")
                last=state()
            finally:
                if recorder.poll() is None:
                    recorder.terminate()
                    recorder.wait(timeout=8)
                send("/vj/city_view",0)
            check_movie(movie,seconds*24,[1920,1080],24)
            values=check_motion(movie)
            def delta(section,key):
                return last[section].get(key,0)-first[section].get(key,0)
            def total(key):
                return last["city"]["totals"].get(key,0)-first["city"]["totals"].get(key,0)
            stats=dict(frames=values["frames"],width=1920,height=1080,seconds=seconds,
                       osc_packets=delta("osc","received"),vehicles=last["city"]["vehicles"],
                       arrivals=total("arrival"),waves=total("signal"),closures=total("closure"),
                       reroutes=total("reroute"),dropped=delta("osc","errors"),seed=last["city"]["seed"])
            print("Output",stats)
            if not all(stats[k] for k in ("arrivals","waves","closures","osc_packets")) or stats["dropped"]:
                raise RuntimeError("Review the recorded OSC, traffic and wave counts.")
            views=sorted(set(s["view"] for s in samples))
            stalled=[(a["time"],a["view"]) for a,b in zip(samples,samples[1:]) if b["frames"]<=a["frames"]]
            if len(views)<9 or stalled:
                save(output/"failed-trace.json",dict(samples=samples,stats=stats))
                raise RuntimeError(f"Camera views {views}. Stalls {stalled}.")
            names=[]
            posters=[]
            for j,(at,view,title) in enumerate(shots):
                photo=path/f"camera-{j}.jpg"
                subprocess.run(["ffmpeg","-v","error","-ss",str(at+2.36),"-i",movie,"-frames:v","1","-q:v","2",photo],check=True)
                names.append(photo)
                posters.append(dict(view=title,file=photo.name,sha256=sha(photo)))
            from blender.review.borg_frames import review
            review(names,output/"angles.jpg")
            subprocess.run(["ffmpeg","-y","-loglevel","error","-i",movie,"-vf",
                "fps=0.56,scale=480:270,tile=5x6:margin=3:padding=3","-frames:v","1","-q:v","2",output/"motion.jpg"],check=True)
            save(output/"trace.json",dict(samples=samples,stats=stats))
            meta=dict(schema=1,version=show["version"],passed=True,captured=datetime.now(timezone.utc).isoformat(),
                      video=dict(file=movie.name,sha256=sha(movie)),posters=posters,stats=stats)
            for file in [movie,*names]:file.replace(output/file.name)
            save(output/"review.json",meta)
            print("Verified SYNTH-BORG rehearsal",show["version"])
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--capture",type=Path,required=True)
    capture(parser.parse_args().capture.resolve())
