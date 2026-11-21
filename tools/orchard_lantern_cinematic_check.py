"""Record the shipping two-pass Lantern world program on a 1920×1080 Magic publisher.

    .venv/bin/python tools/orchard_lantern_cinematic_check.py --direct-world
    .venv/bin/python tools/orchard_lantern_cinematic_check.py --direct-world --previous PATH_TO_PRIVATE_TAKE

The default captures the shipping master output after a silent Briar route and
camera check. Goliath then plays for 32 seconds across three cameras. Optional
target-size instrumentation inserts a private calibration selector before capture.
"""
import argparse
from collections import defaultdict
from contextlib import ExitStack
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
from isf_studio import source_metadata
from orchard_echo_comparison import FF, launch
from orchard_instrument_atlas import production_render_hash
from orchard_instrument_rehearsal import open_publisher
from orchard_lantern_compare import DISTANCE, ROUTE, TITLE, prior_publisher
from orchard_lantern import world_shader
from orchard_lantern_soundcheck import LOCAL, PRODUCTION, SCORE, Meters, bound_udp, guard_processes, make_probe, put_json
from orchard_space_rehearsal import FPS, RATE, score_pcm
from showcase_rehearsal import MUSIC, ROOT, audit_music, sync_stereo, telemetry
import magicproj as mp

SECONDS=32
VIEWS=((0,1,"Bird's-eye"),(8,2,"Isometric"),(18,3,"Low perspective"))
AUDIO=("Vol","BassDrive","KickDrive","HatDrive","EnergyDrive")
METERS=(*AUDIO,"LanternProjection","RouteIndex","BankIndex","RouteTarget","HoldFreeze","MotionSpeed","TargetMeasure",
        "LanternJourney","LanternRenderScale",DISTANCE,"TravelClock","LanternJourneyClock","FireBlast")
NATIVE=(1920,1080)


def build(path,server,ingress,egress):
    make_probe(PRODUCTION,path,server,ingress,egress,fresh=True)
    root=mp.read(path)
    root=mp.add_global(root,DISTANCE,0,"calc",[("Expression","max(0,LanternJourneyClock-LanternEntryBriarCauseway)")])
    root=mp.add_global(root,"TargetMeasure",0,"osc:/orchard/TargetMeasure")
    available=set(mp.global_names(root).values())
    for name,addr in (("HoldFreeze","pad/HoldFreeze"),("LanternJourney","LanternJourney"),
                      ("CCMotionSpeed","MotionSpeed"),("LanternRenderScale","LanternRenderScale")):
        if name in available:
            mp.set_source(root,mp.find_global(root,name),"osc:/orchard/"+addr)
    master=mp.scenes(root)[0]
    children=master.find("./Root/Node/Children")
    builder=mp.Builder()
    builder._id=mp.next_id(root)
    staging=builder.scene("Cinematic telemetry")
    existing={row["message"] for row in mp.osc_senders(root)}
    for name in METERS:
        address="/orchard/probe/"+name
        if address in existing or name not in available:
            continue
        spec=staging.node("OSCSender",{"IP Addr.":"127.0.0.1","Port":str(egress),"Message":address,"Value":("global:"+name,)})
        pending=[]
        node=spec.element(root,pending)
        for iv,source,mods in pending:
            mp.set_source(root,iv,source)
            mp.set_modifiers(iv,mods)
        master.find("Nodes").append(node)
        ET.SubElement(children,"Child",id=node.get("id"))
        ET.SubElement(root.find("./Tabs/Tab"),"Node",id=node.get("id"),x="915",y=str(1400+120*len(children)),expanded="0")
    briar=mp.find_scene(root,TITLE)
    node=next(n for n in mp.scene_nodes(briar) if n.get("pluginName","").startswith("LanternWorldViews"))
    module=Path(node.get("isfFilename"))
    _,_,header=source_metadata(module)
    passes=header.get("PASSES",[])
    if len(passes)!=2 or passes[0].get("TARGET")!="lanternRadiance":
        raise ValueError("The program does not use the two-pass lanternRadiance world renderer")
    has_knob=mp.param(node,"RasterScale") is not None and "LanternRenderScale" in available
    if has_knob and mp.describe_source(mp.param(node,"RasterScale"),root)!="global:LanternRenderScale":
        raise ValueError("Unexpected world raster source")
    # A temporary calibration source reports RENDERSIZE while rendering into
    # the exact target from the shipping shader. Binary stripes avoid any
    # dependence on transfer functions, rounding or compressed video.
    variable=any("$rasterScale" in str(v) for v in passes[0].values())
    meter=path.parent/"MeasureTargetSize.fs"
    header={"ISFVSN":"2.0","PASSES":passes,"INPUTS":(
        [{"NAME":"rasterScale","TYPE":"float","DEFAULT":.5,"MIN":.25,"MAX":.75}] if variable else [])}
    meter.write_text("/*"+json.dumps(header)+"*/\nvoid main(){vec2 uv=isf_FragNormCoord;"
            "if(PASSINDEX>0){gl_FragColor=IMG_NORM_PIXEL(lanternRadiance,uv);return;}"
            "float dimension=mix(RENDERSIZE.y,RENDERSIZE.x,step(.5,uv.y));"
            "float bit=mod(floor(dimension/exp2(floor(uv.x*12.))),2.);"
            "gl_FragColor=vec4(vec3(bit),1.);}")
    calibration=staging.node(meter.stem,{"RasterScale":("global:LanternRenderScale",)} if variable else {},isf=meter)
    image_id=children[0].get("id")
    selector=staging.node("InputSelector",{"Input #":("global:TargetMeasure",)},
                          inputs=[SimpleNamespace(id=image_id),calibration])
    for spec in (calibration,selector):
        pending=[]
        master.find("Nodes").append(spec.element(root,pending))
        for iv,src,mods in pending:
            mp.set_source(root,iv,src)
            mp.set_modifiers(iv,mods)
        ET.SubElement(root.find("./Tabs/Tab"),"Node",id=str(spec.id),x="1300",y=str(1400+len(master.find("Nodes"))*100),expanded="0")
    children[0].set("id",str(selector.id))
    problems=mp.check(root,path.parent)
    if problems:
        raise ValueError(str(problems))
    mp.write(path,root)
    return dict(world_shader_sha256=hashlib.sha256(module.read_bytes()).hexdigest(),passes=passes,has_knob=has_knob,variable_target=variable,
                native_size=[int(root.get("videoSharingWidth")),int(root.get("videoSharingHeight"))])


class Desk(Meters):
    def __init__(self,udp,port):
        super().__init__(udp,port)
        self.trace=[]
        self.series=defaultdict(list)

    def poll(self):
        batch=defaultdict(list)
        telemetry(self.udp,batch)
        now=time.monotonic()
        for key in METERS:
            values=batch.get("/orchard/probe/"+key)
            if values:
                self.last[key]=values[-1]
                self.series[key].extend((now,value) for value in values)
        if not self.trace or now-self.trace[-1][0]>.09:
            self.trace.append((now,self.last.copy()))

    def pause(self,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            self.poll()
            time.sleep(.012)

    def warm_canal(self,has_knob):
        if has_knob:
            self.send("LanternRenderScale",.5)
        self.send("LanternJourney",1.)
        self.send("MotionSpeed",1.)
        self.send("pad/HoldFreeze",0.)
        self.send("LanternView",.83)
        self.send("pad/BankLeft",1.)
        self.wait_for({"BankIndex":ROUTE//4})
        self.send("pad/BankLeft",0.)
        self.send("Chapter",(ROUTE%4)/3)
        self.wait_for({"RouteIndex":ROUTE,"LanternProjection":3})
        limit=time.monotonic()+150
        announce=time.monotonic()+15
        while self.last.get(DISTANCE,0)<64:
            if time.monotonic()>limit:
                raise RuntimeError(f"Briar canal pre-roll stopped at {self.last.get(DISTANCE)}")
            if time.monotonic()>announce:
                print(f"Canal pre-roll distance {self.last.get(DISTANCE)}; transport {self.last.get('TravelClock')}; speed {self.last.get('MotionSpeed')}",flush=True)
                announce=time.monotonic()+15
            self.pause(.05)
        self.send("pad/HoldFreeze",1.)
        self.wait_for({"HoldFreeze":1})
        self.send("LanternJourney",.64)
        self.send("MotionSpeed",.5)
        self.wait_for({"LanternJourney":.64,"MotionSpeed":.5})
        self.pause(.3)


def grab_native(server):
    sys.path.append(os.getenv("SYPHON_PYTHONPATH",str(Path.home()/".local/lib/python3.13/site-packages")))
    import objc
    import syphon
    from syphon.utils.raw import copy_mtl_texture_to_bytes
    from syphon_record import find,pump
    client=syphon.SyphonMetalClient(find("Magic",server))
    try:
        for _ in range(3):
            limit=time.monotonic()+10.
            while not client.has_new_frame:
                if time.monotonic()>limit:
                    raise RuntimeError("No new native frames for raster proof")
                pump(.015)
            with objc.autorelease_pool():
                tex=client.new_frame_image
                w,h=tex.width(),tex.height()
                raw=copy_mtl_texture_to_bytes(tex)
        if (w,h)!=NATIVE:
            raise ValueError(f"Native publisher changed size to {(w,h)}")
        return np.array(Image.frombytes("RGBA",(w,h),raw,"raw","BGRA",len(raw)//h,-1).convert("RGB"))
    finally:
        client.stop()


def scale_check(out,server,desk,graph):
    states=[]
    images=[]
    if graph["has_knob"]:
        desk.send("LanternRenderScale",.41)
        desk.pause(.2)
        desk.send("LanternRenderScale",.5)
        desk.wait_for({"LanternRenderScale":.5})
    desk.send("TargetMeasure",1)
    desk.wait_for({"TargetMeasure":1})
    desk.pause(.3)
    code=grab_native(server)
    dimensions=[]
    for row in (code.shape[0]//4,3*code.shape[0]//4):
        bits=code[row,((np.arange(12)+.5)*code.shape[1]/12).astype(int)].mean(axis=1)>127
        dimensions.append(int(np.dot(bits,2**np.arange(12))))
    Image.fromarray(code).resize((480,270),Image.Resampling.NEAREST).save(out/"Target size readback.png")
    desk.send("TargetMeasure",0)
    desk.wait_for({"TargetMeasure":0})
    targets=(.25,.5,.5) if graph["has_knob"] else (None,None)
    for scale in targets:
        if graph["has_knob"]:
            desk.send("LanternRenderScale",scale)
            desk.wait_for({"LanternRenderScale":scale,"HoldFreeze":1})
        desk.pause(.32)
        images.append(grab_native(server))
        desk.poll()
        states.append({k:desk.last.get(k) for k in ("LanternRenderScale","HoldFreeze","TravelClock",DISTANCE,"Vol")})
    diff=lambda a,b:float(np.abs(a.astype(np.int16)-b).mean())
    contrast=[]
    board=Image.new("RGB",(960,292),"#111317")
    draw=ImageDraw.Draw(board)
    for i,(frame,scale) in enumerate(zip(images[:2],targets)):
        full=Image.fromarray(frame)
        filename=f"Held scale {scale}.png" if scale is not None else ("Held world.png" if i==0 else "Held world repeat.png")
        full.save(out/filename)
        board.paste(full.resize((480,270), Image.Resampling.LANCZOS),(480*i,0))
        text=f"Live world / sampling control {scale}" if scale is not None else ("Held world" if i==0 else "Held world / repeated frame")
        draw.text((480*i+8,274),text,fill="#eee8db")
        contrast.append(round(float(frame.std()),4))
    board.save(out/("Render scale comparison.jpg" if graph["has_knob"] else "Held frame repeat.jpg"),quality=94)
    proof=dict(telemetry=states,measured_half_target=dimensions,variable_target=graph["variable_target"],
               has_knob=graph["has_knob"],half_repeat_rgb_mae=round(diff(*images[-2:]),5),rgb_std=contrast)
    if graph["has_knob"]:
        proof["quarter_half_rgb_mae"]=round(diff(*images[:2]),5)
    return proof


def direct_check(out,server,desk):
    """Read the actual world through the unmodified master image connection."""
    desk.send("pad/BankLeft",1)
    desk.wait_for({"BankIndex":ROUTE//4})
    desk.send("pad/BankLeft",0)
    # Finish selecting the route in Signature before the first world compile.
    # Magic processes OSC and compiles on the same app during a cold start.
    desk.pause(.35)
    until=time.monotonic()+45
    while desk.last.get("RouteTarget")!=ROUTE and time.monotonic()<until:
        desk.send("Chapter",(ROUTE%4)/3)
        desk.pause(.45)
    desk.wait_for({"RouteIndex":ROUTE,"RouteTarget":ROUTE})
    desk.send("LanternView",.83)
    desk.wait_for({"RouteIndex":ROUTE,"RouteTarget":ROUTE,"LanternProjection":3},timeout=60)
    desk.pause(1.5)
    frame=grab_native(server)
    spread=float(frame.std())
    Image.fromarray(frame).save(out/"Shipping world.png")
    if spread<8:
        raise RuntimeError(f"Actual shipping low camera has RGB standard deviation {spread:.2f}")
    print(f"Actual Briar low world published from shipping image connection; RGB SD {spread:.2f}",flush=True)
    return {"direct_shipping_output":True,"rgb_std":[round(spread,4)],"has_knob":False,
            "variable_target":False,"telemetry":dict(desk.last)}


def capture(out,tmp,pcm,server,desk,graph):
    binary=tmp/"player"
    flags=subprocess.check_output(["pkg-config","--cflags","--libs","portaudio-2.0"],text=True).split()
    subprocess.run(["cc","-std=c11",str(ROOT/"tools/orchard_music_player.c"),*flags,"-o",str(binary)],check=True)
    env=dict(os.environ,PYTHONPATH=os.getenv("SYPHON_PYTHONPATH",str(Path.home()/".local/lib/python3.13/site-packages")))
    silent,flag,ready=out/"Native Syphon.mp4",tmp/"start",tmp/"ready"
    with ExitStack() as stack:
        bridge=launch(stack,[sys.executable,str(ROOT/"tools/orchard_audio_input.py"),"--port",str(desk.target[1])])
        recorder=launch(stack,[sys.executable,str(ROOT/"tools/syphon_record.py"),"--app","Magic","--server",server,
                 "--ready",str(ready),"--flag",str(flag),"--seconds",str(SECONDS),"--fps",str(FPS),
                 "--size","1920x1080","--wall-clock","--vflip","--hardware-h264","--hardware-bitrate","14M",
                 "--out",str(silent)],env=env,stdout=subprocess.PIPE,text=True)
        limit=time.monotonic()+45
        while not ready.is_file():
            if recorder.poll() is not None or bridge.poll() is not None or time.monotonic()>limit:
                raise RuntimeError("The camera recorder or audio bridge failed to arm")
            desk.pause(.05)
        if graph.get("direct_shipping_output"):
            scales=direct_check(out,server,desk)
        else:
            desk.warm_canal(graph["has_knob"])
            print("On the canal; measuring the native target and the held world",flush=True)
            scales=scale_check(out,server,desk,graph)
            print(f"Measured target {scales['measured_half_target']}; held-frame repeat {scales['half_repeat_rgb_mae']:.3f}/255; "
                  f"frame RGB standard deviations {scales['rgb_std']}",flush=True)
        put_json(out/"raster proof.json",scales)
        desk.send("LanternView",.30)
        desk.wait_for({"LanternProjection":1})
        desk.pause(.3)
        desk.trace.clear()
        desk.series.clear()
        player=launch(stack,[str(binary),str(pcm)],stdout=subprocess.PIPE,text=True)
        if not select.select([player.stdout],[],[],12)[0]:
            raise RuntimeError("No BlackHole DAC timestamp")
        dac=float(player.stdout.readline().strip())
        events=[(8.,"LanternView",.58),(18.,"LanternView",.82),
                (13.5,"pad/HitBlast",1.),(13.8,"pad/HitBlast",0.),(24.,"pad/HitBlast",1.),(24.3,"pad/HitBlast",0.)]
        if not graph.get("direct_shipping_output"):
            events.append((0.,"pad/HoldFreeze",0.))
        sent=[]
        stop=threading.Event()
        def cues():
            for sec,key,value in sorted(events):
                if stop.wait(max(0.,sec+dac-time.monotonic())):
                    return
                desk.send(key,value)
                sent.append((time.monotonic(),key,value))
        thread=threading.Thread(target=cues,daemon=True)
        thread.start()
        try:
            flag.touch()
            while recorder.poll() is None:
                desk.poll()
                if bridge.poll() is not None or time.monotonic()-dac>SECONDS+30:
                    raise RuntimeError("Bridge or recorder stopped responding")
                time.sleep(.007)
        finally:
            stop.set()
            thread.join()
        stdout,_=recorder.communicate()
        if recorder.returncode or player.wait(timeout=10):
            raise RuntimeError("Recorder or BlackHole player failed")
    info=json.loads(stdout)
    start=info["start_monotonic"]
    film=out/"Cinematic Briar Canal - Goliath.mp4"
    sound=sync_stereo(pcm.read_bytes(),start,dac,SECONDS)
    subprocess.run(FF+["-i",str(silent),"-f","s16le","-ar",str(RATE),"-ac","2","-i","pipe:0","-map","0:v",
                   "-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(film)],input=sound,check=True)
    trace=[{"s":round(t-start,4),**{k:round(v,6) for k,v in vals.items()}} for t,vals in desk.trace if -.1<=t-start<=SECONDS+.1]
    put_json(out/"clock trace.json",trace)
    return film,info,trace,scales,[(round(t-start,4),k,v) for t,k,v in sent],start


def audit(out,film,desk,trace,scales,start,music):
    raw=subprocess.check_output(FF+["-i",str(film),"-an","-vf","scale=160:90:flags=area","-pix_fmt","rgb24","-f","rawvideo","-"])
    frames=np.frombuffer(raw,np.uint8).reshape(-1,90,160,3).astype(np.int16)
    checks={"all frames":len(frames)==FPS*SECONDS,"full-size pictures":min(scales["rgb_std"])>8.}
    if "measured_half_target" in scales:
        checks["measured internal 960 by 540 target"]=scales["measured_half_target"]==[960,540]
    if scales["variable_target"]:
        checks["variable target changes a held image"]=scales["quarter_half_rgb_mae"]>max(.15,1.4*scales["half_repeat_rgb_mae"])
    receipt=[]
    board=Image.new("RGB",(1440,294),"#111317")
    draw=ImageDraw.Draw(board)
    for i,(lo,mode,name) in enumerate(VIEWS):
        hi=VIEWS[i+1][0] if i+1<len(VIEWS) else SECONDS
        values=[r for r in trace if lo+.55<r["s"]<hi-.25]
        part=frames[lo*FPS:hi*FPS]
        steps=np.abs(np.diff(part[::6],axis=0)).mean(axis=(1,2,3))
        low=float(part.mean(axis=(1,2,3)).min())
        checks[name+" visible and moving"]=bool(low>2 and np.median(steps)>.15)
        checks[name+" confirmed"]=bool(values and all(round(r.get("LanternProjection",-1))==mode and (not scales["has_knob"] or r.get("LanternRenderScale")==.5)
             and r.get("RouteIndex")==ROUTE for r in values))
        clock_key="TravelClock" if scales.get("direct_shipping_output") else DISTANCE
        dist=[r[clock_key] for r in values if clock_key in r]
        checks[name+" advances on "+clock_key]=bool(dist and dist[-1]-dist[0]>1 and (clock_key=="TravelClock" or dist[0]>=63))
        receipt.append(dict(name=name,second=lo,min_rgb=round(low,2),quarter_second_rgb_step=round(float(np.median(steps)),3),
                            clock=clock_key,clock_range=[dist[0],dist[-1]] if dist else []))
        mid=lo+(hi-lo)/2
        buf=subprocess.check_output(FF+["-ss",str(mid),"-i",str(film),"-frames:v","1","-vf","scale=480:270",
                                    "-pix_fmt","rgb24","-f","rawvideo","-"])
        board.paste(Image.frombytes("RGB",(480,270),buf),(i*480,0))
        draw.text((i*480+7,274),f"{name} / {mid:g}s",fill="#eee8db")
    board.save(out/"Three live cameras.jpg",quality=95)
    fingerprints=audit_music(film,music,SECONDS,(SCORE,))[SCORE[0]]
    checks["source audio"]=min(v["correlation"] for v in fingerprints)>.85
    meters={}
    for key in AUDIO:
        vals=[v for t,v in desk.series[key] if 0<=t-start<=SECONDS]
        meters[key]=[min(vals,default=0),max(vals,default=0),len(vals)]
        checks[key+" varied"]=len(set(vals))>7 and max(vals,default=0)-min(vals,default=0)>.025
    checks["Blast measured in music"]=any(v>.9 for t,v in desk.series["FireBlast"] if 13<t-start<25)
    return dict(checks=checks,cameras=receipt,audio=meters,source_fingerprints=fingerprints)


def check_previous(folder):
    if folder.parent.resolve()!=LOCAL.resolve() or not folder.name.startswith("cinema-canal-"):
        return prior_publisher(folder)
    folder=folder.resolve()
    old=json.loads((folder/"validation.json").read_text())
    expected="Lantern cinema "+folder.name.removeprefix("cinema-canal-")
    p=folder/"Cinematic canal.magic"
    if (old.get("server")!=expected or old.get("publisher",{}).get("server")!=expected+" - Magic"
            or old.get("probe_sha256")!=hashlib.sha256(p.read_bytes()).hexdigest() or mp.read(p).get("videoSharingName")!=expected):
        raise ValueError("Previous cinematic rehearsal is not traceable to this tool")
    subprocess.run(["python3",str(Path(mp.__file__)),"grab","--app","Magic","--server",expected,"--timeout","8"],
                   check=True,stdout=subprocess.DEVNULL)
    return old


def diagnostic(previous):
    """One Magic canvas separates target-size parsing, target sampling and native world compilation."""
    import shutil
    import night_orchard as show
    old=previous.resolve()
    if old.parent!=LOCAL.resolve():
        raise ValueError("Diagnostic must refer to a local captured source")
    frozen=next((old/"modules/shaders").glob(world_shader(TITLE).stem+"_*.fs"), None)
    if frozen is None:
        frozen=next((old/"modules/shaders").glob("LanternWorldViews_*.fs"))
    source,header,metadata=source_metadata(frozen)
    original=source[header.end():]
    out=Path(tempfile.mkdtemp(prefix="cinema-canal-",dir=LOCAL))
    print(out,flush=True)
    server="Lantern cinema "+out.name.removeprefix("cinema-canal-")
    doc=out/"Cinematic canal.magic"
    report={"server":server,"source":str(frozen),"source_sha256":hashlib.sha256(frozen.read_bytes()).hexdigest(),"status":"building"}
    try:
        shader_dir=out/"diagnostic modules"
        shader_dir.mkdir()
        shutil.copyfile(frozen.parent/"LanternVolumes.png",shader_dir/"LanternVolumes.png")
        builder=mp.Builder(syphon=server,size=NATIVE)
        stage=builder.scene("ISF target fixtures")
        programs=[]
        cases=[]
        body_and_marker=("void main(){vec2 uv=isf_FragNormCoord;\n"
                         "#ifndef LANTERN_FIRST_PASS\n"
                         "if(PASSINDEX>0){gl_FragColor=IMG_NORM_PIXEL(lanternRadiance,uv);return;}\n"
                         "#endif\n"
                         "gl_FragColor=vec4(.10+.75*uv.x,.08+.68*uv.y,.16+.47*step(.5,fract(uv.x*9.)),1.);}")
        for family in ("World","Marker"):
            for mode in ("Variable","FixedExpression","FixedLiteral","Direct"):
                info=json.loads(json.dumps(metadata)) if family=="World" else {
                    "ISFVSN":"2.0","INPUTS":[{"NAME":"rasterScale","TYPE":"float","DEFAULT":.5,"MIN":.25,"MAX":.75}],
                    "PASSES":json.loads(json.dumps(metadata["PASSES"]))}
                # Permit an older snapshot from a 2-pass show even after production changes.
                fn=original if family=="World" else body_and_marker
                if mode=="Direct":
                    info.pop("PASSES")
                    fn="\n#define LANTERN_FIRST_PASS 1\n"+fn
                elif mode=="FixedExpression":
                    info["PASSES"][0].update(WIDTH="$WIDTH/2.0",HEIGHT="$HEIGHT/2.0")
                elif mode=="FixedLiteral":
                    info["PASSES"][0].update(WIDTH="960",HEIGHT="540")
                path=shader_dir/(family+mode+out.name[-6:]+".fs")
                path.write_text("/*"+json.dumps(info)+"*/\n"+fn)
                knobs={pin["NAME"]:pin.get("DEFAULT",0.) for pin in info["INPUTS"] if pin["TYPE"]=="float"}
                if "rasterScale" in knobs:
                    knobs["rasterScale"]=.5
                if family=="World":
                    knobs.update(projection=3,motionClock=80,journeyClock=65,opposite=.1,weather=.52)
                    if "sceneIndex" in knobs:
                        knobs["sceneIndex"]=31
                node=show.shader(stage,path,knobs)
                programs.append(stage.node("Resolution",{"Width":480,"Height":270,"Scale":1},inputs=[node]))
                cases.append(family+" "+mode)
        panel=shader_dir/("TargetCompare"+out.name[-6:]+".fs")
        samplers=[{"NAME":"image"+str(i),"TYPE":"image"} for i in range(8)]
        pixels="".join("if(cell==%d.){gl_FragColor=IMG_NORM_PIXEL(image%d,p);return;}"%(i,i) for i in range(8))
        panel.write_text("/*"+json.dumps({"ISFVSN":"2.0","INPUTS":samplers})+"*/\n"
                         "void main(){vec2 uv=isf_FragNormCoord;float cell=floor(uv.x*4.)+4.*(1.-floor(uv.y*2.));"
                         "vec2 p=fract(uv*vec2(4.,2.));if(p.y<.06){gl_FragColor=vec4(.85,.28,.05,1.);return;}"
                         "if(p.y<.25||p.y>.75){gl_FragColor=vec4(.025,.025,.025,1.);return;}p.y=(p.y-.25)*2.;"
                         +pixels+"gl_FragColor=vec4(0.,0.,0.,1.);}")
        stage.output(show.shader(stage,panel,{},programs))
        root=builder.build()
        errors=mp.check(root,out)
        if errors:raise ValueError(str(errors))
        mp.write(doc,root)
        report["probe_sha256"]=hashlib.sha256(doc.read_bytes()).hexdigest()
        before=guard_processes(owned=True)
        if before["magic_pids"]:report["replaced_private_publisher"]=check_previous(previous)["server"]
        report["publisher"]=open_publisher(doc,server)
        put_json(out/"validation.json",report)
        image=grab_native(server)
        Image.fromarray(image).save(out/"Native fixtures.png")
        measures={}
        for i,name in enumerate(cases):
            x=(i%4)*480;y=(i//4)*540+135
            data=image[y+10:y+260,x+12:x+468]
            measures[name]={"mean_rgb":np.round(data.mean(axis=(0,1)),2).tolist(),
                            "std":round(float(data.std()),3),"lit_share":round(float((data.max(axis=2)>9).mean()),4)}
        report.update(status="measured",fixtures=measures)
        print(json.dumps(measures),flush=True)
        return 0
    except (OSError,RuntimeError,subprocess.SubprocessError,ValueError) as error:
        report.update(status="blocked",reason=str(error))
        print(error,file=sys.stderr)
        return 2
    finally:
        put_json(out/"validation.json",report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--previous",type=Path)
    parser.add_argument("--music",type=Path,default=MUSIC)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--direct-world",dest="direct_world",action="store_true",default=True,
                       help="Capture the exact shipping master image connection (default)")
    modes.add_argument("--measure-target",dest="direct_world",action="store_false",
                       help="Add a private target-dimension calibration fixture and frozen-scene pre-roll")
    parser.add_argument("--diagnose-private",type=Path,metavar="CAPTURE",help="compare static, variable and direct ISF targets from an exact private capture")
    args=parser.parse_args()
    LOCAL.mkdir(parents=True,exist_ok=True)
    if args.diagnose_private:
        return diagnostic(args.diagnose_private)
    out=Path(tempfile.mkdtemp(prefix="cinema-canal-",dir=LOCAL))
    print(out,flush=True)
    report=dict(status="preparing",duration=SECONDS,production=str(PRODUCTION),route=TITLE,source_score=SCORE)
    try:
        with bound_udp() as udp,tempfile.TemporaryDirectory(dir=out) as work:
            tmp=Path(work)
            server="Lantern cinema "+out.name.removeprefix("cinema-canal-")
            project=out/"Cinematic canal.magic"
            with bound_udp() as reserve:
                port=reserve.getsockname()[1]
                if args.direct_world:
                    make_probe(PRODUCTION,project,server,port,udp.getsockname()[1],fresh=True)
                    world=next((out/"modules/shaders").glob(world_shader(TITLE).stem+"_*.fs"))
                    header=source_metadata(world)[2]
                    graph=dict(direct_shipping_output=True,has_knob=False,passes=header["PASSES"],
                               world_shader_sha256=hashlib.sha256(world.read_bytes()).hexdigest())
                else:
                    graph=build(project,server,port,udp.getsockname()[1])
                fp=production_render_hash(PRODUCTION)
                report.update(graph,server=server,render_sha256=fp,probe_sha256=hashlib.sha256(project.read_bytes()).hexdigest())
                pcm=score_pcm(tmp,args.music,SECONDS+1,(SCORE,),cues_per_track=1)
                if args.prepare_only:
                    report["status"]="prepared"
                    return 0
                before=guard_processes(owned=bool(args.previous))
                report["before"]=before
                if before["magic_pids"]:
                    report["replaced_private_publisher"]=check_previous(args.previous)["server"]
            report["publisher"]=open_publisher(project,server)
            report["status"]="recording"
            put_json(out/"validation.json",report)
            desk=Desk(udp,port)
            film,rec,trace,scales,events,start=capture(out,tmp,pcm,server,desk,graph)
            report.update(film=film.name,acquisition=rec,events=events,raster=scales,status="auditing")
            put_json(out/"validation.json",report)
            report.update(audit(out,film,desk,trace,scales,start,args.music))
            report["checks"]["shipping project and art unchanged"]=production_render_hash(PRODUCTION)==fp
            passed=all(report["checks"].values())
            report.update(passed=passed,status="passed" if passed else "failed")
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
