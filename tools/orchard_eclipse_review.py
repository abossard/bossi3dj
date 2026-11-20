"""Measure the orbital transit offscreen, or record the opening Magic scene with Goliath."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import wave

import numpy as np

from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import show, strict
from orchard_dune_long_take import Desk, capture, frame_timing, media_info
from orchard_echo_comparison import FF
from orchard_revision_review import sheet
from orchard_space_rehearsal import CINEMA_TRACKS, FPS, RATE, score_pcm
from showcase_rehearsal import MUSIC, audit_music, send, sync_stereo

EDITION = show.EDITION5
LENS = EDITION/"optics/DestroyerPassageLens.fs"
TITLE = "Destroyer solar eclipse"
WIDE = .22
DURATION = 43
TRACK = CINEMA_TRACKS[0]
BASE = dict(lensZoom=WIDE,lensX=.5,lensY=.5,lensRoll=.5,opposite=.07,structure=.45,
            shape=.5,worldSeed=.37,laserGain=.40,instrumentMix=0,energy=.36,bass=.42,kick=.21)


def study(out):
    strict([LENS])
    out.mkdir(parents=True,exist_ok=True)
    clocks = list(range(0,97,2))
    settings = [{**BASE,"motionClock":t} for t in clocks]
    with OffscreenRenderer(accelerated=True) as gpu:
        diagnostic = gpu.render(LENS,[{**v,"depthView":2} for v in settings])
        records = []
        for t,img in zip(clocks,diagnostic):
            hull,visible,solar = img.transpose(2,0,1)
            y,x = np.where(hull>127)
            if len(x)==0 or solar.sum()==0:
                raise ValueError(f"Ship or stellar disc outside the wide frame at travel {t}")
            records.append(dict(travel=t,hull_area=len(x),hull_center=[round(float(x.mean()),2),round(float(y.mean()),2)],
                                hull_width=int(np.ptp(x))+1,solar_pixels=round(float(solar.sum()/255.)),
                                exposed=round(float(visible.sum()/solar.sum()),4)))
        # Evaluate both contacts and the interval of totality at the performance angle.
        darkest = [i for i,r in enumerate(records) if r["exposed"]<.005]
        if not darkest:
            raise ValueError(f"The visible sun never reaches totality: {records}")
        mid = darkest[len(darkest)//2]
        before = min(range(mid),key=lambda i:abs(records[i]["exposed"]-.33))
        after = min(range(mid+1,len(records)),key=lambda i:abs(records[i]["exposed"]-.33))
        poses = [0,before,max(before,darkest[0]-1),mid,after,len(records)-1]
        beauty = gpu.render(LENS,[settings[i] for i in poses])
        manual = gpu.render(LENS,[{**BASE,"motionClock":34.,"eclipsePhase":v,"depthView":2} for v in (0.,.5,1.)])
        manual_exposure=[float(f[:,:,1].sum()/max(1,f[:,:,2].sum())) for f in manual]
        horizontal=[row["hull_center"][0] for row in records]
        checks = dict(contacts_and_recovery=records[0]["exposed"]>.98 and records[-1]["exposed"]>.98,
                      manual_contacts=manual_exposure[0]>.98 and manual_exposure[1]<.005 and manual_exposure[2]>.98,
                      full_intervening_totality=len(darkest)>=2 and darkest==list(range(darkest[0],darkest[-1]+1)),
                      ship_stays_in_shot=min(r["hull_width"] for r in records)>48,
                      bow_overtakes_camera=horizontal[0]-horizontal[-1]>30 and all(b-a<1. for a,b in zip(horizontal,horizontal[1:])),
                      visible_solar_disc=min(r["solar_pixels"] for r in records)>400)
        report = dict(renderer=gpu.renderer_name,shader_sha256=gpu.shader_sha256,settings=BASE,checks=checks,
                      manual_exposed=manual_exposure,measurements=records,selected_travel=[clocks[i] for i in poses])
        tiles=[(frame,f"Travel {clocks[i]}   /   {records[i]['exposed']:.0%} exposed") for frame,i in zip(beauty,poses)]
        sheet(out/(TITLE+" geometry.jpg"),[tiles[:3],tiles[3:]])
        (out/(TITLE+" geometry.json")).write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps({k:report[k] for k in ("checks","manual_exposed","selected_travel")}),flush=True)
        if not all(checks.values()):
            raise ValueError("Failed eclipse checks")


class EclipseDesk(Desk):
    meters = ("RouteIndex","EncounterMix","Zoom","FaceMix","EclipsePhase","WorldClockA","WorldMix","Vol","BassDrive","KickDrive")

    def prepare(self):
        send(self.udp,Chapter=1/3,MotionSpeed=0,Opposite=.35,Zoom=.52,EclipsePhase=.60,Structure=.46)
        self.wait(1.5)
        send(self.udp,Chapter=0,MotionSpeed=0,Zoom=WIDE,Opposite=.07,Structure=.45,ArchiveMix=0,React=.88,
             EclipsePhase=-1.,FocusPlane=.50,Aperture=.24,LaserLevel=.40)
        end=time.monotonic()+11.
        while time.monotonic()<end:
            self.wait(.12)
            if all(abs(self.last.get(k,-10)-v)<.015 for k,v in dict(RouteIndex=0,Zoom=WIDE,FaceMix=.07,EclipsePhase=-1).items()):
                return
        raise ValueError(f"Wide eclipse controls did not settle: {self.last}")


def film(out,project):
    out.mkdir(parents=True,exist_ok=True)
    listening=EDITION.parent/"review/local/edition5"/(TITLE+" with music.mp4")
    listening.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="orchard-eclipse-") as tmp:
        folder = Path(tmp)
        pcm = score_pcm(folder,MUSIC,DURATION,(TRACK,),1)
        movie=folder/"take.mp4"
        start,dac,stats,trace,ranges=capture(pcm,folder,movie,"Night Orchard Rehearsal",desk_type=EclipseDesk,seconds=DURATION,speed=.51)
        with wave.open(str(folder/"music.wav"),"wb") as audio:
            audio.setparams((2,2,RATE,0,"NONE","not compressed"))
            audio.writeframes(sync_stereo(pcm.read_bytes(),start,dac,DURATION))
        subprocess.run(FF+["-y","-i",str(movie),"-i",str(folder/"music.wav"),"-map","0:v","-map","1:a","-c:v","copy",
                          "-c:a","aac","-b:a","256k","-movflags","+faststart",str(listening)],check=True)
        shutil.move(movie,out/(TITLE+".mp4"))
    geom=json.loads((out/(TITLE+" geometry.json")).read_text())
    labels=("Approach","Ingress","Last crescent","Totality","Egress","Departure")
    points=[]
    for pose,label in zip(geom["selected_travel"],labels):
        point=min(trace,key=lambda r:abs(r.get("WorldClockA",-999)-pose))
        at=point["sec"]
        raw=subprocess.check_output(FF+["-ss",str(at),"-i",str(listening),"-an","-frames:v","1","-vf","scale=480:270",
                                        "-pix_fmt","rgb24","-f","rawvideo","-"])
        points.append((np.frombuffer(raw,np.uint8).reshape(270,480,3),f"{label}   /   {at:.1f} s"))
    sheet(out/(TITLE+".jpg"),[points[:3],points[3:]])
    sync=audit_music(listening,MUSIC,DURATION,(TRACK,))[TRACK[0]]
    checks=dict(music_received=ranges.get("KickDrive",{}).get("max",0)>.08 and min(r["correlation"] for r in sync)>.9,
                automatic=ranges["EclipsePhase"]["min"]==ranges["EclipsePhase"]["max"]==-1,
                wide=abs(ranges["Zoom"]["min"]-WIDE)<.01 and abs(ranges["Zoom"]["max"]-WIDE)<.01,
                complete_transit=ranges["WorldClockA"]["max"]>=min(r["travel"] for r in geom["measurements"]
                    if r["travel"]>geom["selected_travel"][3] and r["exposed"]>=.99),
                continuous=stats["new_frames"]>DURATION*FPS*.65 and frame_timing(listening)["maximum_frame_period_error_ms"]<.05)
    report=dict(scene="Destroyer Passage",track=TRACK[1],source_seek=TRACK[2],seconds=DURATION,settings=BASE,
                project_sha256=hashlib.sha256(project.read_bytes()).hexdigest(),shader_sha256=hashlib.sha256(LENS.read_bytes()).hexdigest(),
                syphon=stats,ranges=ranges,checks=checks,contact_sheet=[label for _,label in points],music_sync=sync,
                streams=media_info(listening),trace=trace)
    (out/(TITLE+".json")).write_text(json.dumps(report,separators=(",",":"))+"\n")
    print(json.dumps({k:report[k] for k in ("syphon","checks","contact_sheet")}),flush=True)
    if not all(checks.values()):
        raise ValueError("Eclipse rehearsal did not pass")


def audit_film(out):
    """Measure light inside the solar disc in the actual recorded Magic frames."""
    movie=out/(TITLE+".mp4")
    report_path=out/(TITLE+".json")
    report=json.loads(report_path.read_text())
    geom=json.loads((out/(TITLE+" geometry.json")).read_text())
    if report["shader_sha256"]!=geom["shader_sha256"] or report["shader_sha256"]!=hashlib.sha256(LENS.read_bytes()).hexdigest():
        raise ValueError("The film, geometry study and installed lens must match")
    trace=[r for r in report["trace"] if "WorldClockA" in r]
    targets=(trace[0],min(trace,key=lambda r:abs(r["WorldClockA"]-geom["selected_travel"][3])),trace[-1])
    poses=[{**BASE,"motionClock":r["WorldClockA"],"depthView":2} for r in targets]
    with OffscreenRenderer(accelerated=True) as gpu:
        masks=gpu.render(LENS,poses)
    readings={}
    for name,r,mask in zip(("approach","totality","departure"),targets,masks):
        at=min(r["sec"],DURATION-1/FPS)
        rgb=subprocess.check_output(FF+["-ss",str(at),"-i",str(movie),"-frames:v","1","-an","-vf","scale=480:270",
                                         "-pix_fmt","rgb24","-f","rawvideo","-"])
        inside=mask[:,:,2]>240
        rgb=np.frombuffer(rgb,np.uint8).reshape(270,480,3)
        luma=rgb[inside] @ np.array([.2126,.7152,.0722])
        readings[name]=dict(sec=round(at,2),travel=r["WorldClockA"],pixels=int(inside.sum()),
                            median_luma=round(float(np.median(luma)),2))
    daylight=min(readings[k]["median_luma"] for k in ("approach","departure"))
    contact_end=min(r["travel"] for r in geom["measurements"] if r["travel"]>geom["selected_travel"][3] and r["exposed"]>=.99)
    report["recorded_solar_disc"]=readings
    report["checks"]["complete_transit"]=targets[-1]["WorldClockA"]>=contact_end
    report["checks"]["recorded_moon_blocks_and_clears_sun"]=daylight>80 and readings["totality"]["median_luma"]<.35*daylight
    report_path.write_text(json.dumps(report,separators=(",",":"))+"\n")
    print(json.dumps(readings),flush=True)
    if not all(report["checks"].values()):
        raise ValueError("Recorded eclipse did not pass")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=EDITION/"review")
    p.add_argument("--film",type=Path,metavar="LOADED_PROBE")
    p.add_argument("--audit-film",action="store_true",help="read the solar disc in the finished Syphon movie")
    args=p.parse_args()
    if args.film:
        film(args.out,args.film)
        audit_film(args.out)
    elif args.audit_film:
        audit_film(args.out)
    else:
        study(args.out)
