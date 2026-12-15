"""Render the Lantern Run pixel stage and isolate three original depth planes.

From the project root, run
.venv/bin/python magic/showcase/edition6/review/world/review.py
"""
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "magic")]
from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import strict
from orchard_revision_review import sheet

OUT = Path(__file__).resolve().parent
SOURCE = ROOT / "magic/showcase/edition6/shaders/LanternRun.fs"
SOUND = dict(bass=.36, kick=.11, snare=.18, hats=.27, energy=.41, width=.5)

def pose(t, ep=0, face=0, **more):
    return {**SOUND, "motionClock":t, "episode":ep, "opposite":face, **more}

def enlarge(pixels):
    return np.asarray(Image.fromarray(pixels).resize((480,270), Image.Resampling.NEAREST))

def isolated(root, name, body):
    s=SOURCE.read_text()
    # Use the shipping registration, lenses, palette and helper implementations.
    start=s.index("    vec3 c=a.sky;backdrop",s.index("void main()"))
    dst=root/(name+".fs")
    dst.write_text(s[:start]+"    vec3 c=vec3(0.);\n"+body+"\n gl_FragColor=vec4(c,1.);\n}\n")
    return dst

def displacement(before, after, limit=60):
    # Work away from the image edges and compare only painted pixels.
    scores={}
    for shift in range(limit+1):
        x=before[:,limit+shift:before.shape[1]-limit+shift]
        y=after[:,limit:before.shape[1]-limit]
        valid=(np.any(x!=0,axis=-1)|np.any(y!=0,axis=-1))
        if valid.any():
            scores[shift]=float(np.mean(np.max(np.abs(x.astype(float)-y),axis=-1)[valid]))
    return min(scores,key=scores.get), round(min(scores.values()),4)

def main():
    sch=SOURCE.read_text()
    strict([SOURCE])
    base=[("Lantern Fair","fair after closing"),("Briar Causeway","winter ossuary"),
          ("Puppet Mill","flooded machinery"),("Shadow Parade","the White Usher")]
    with tempfile.TemporaryDirectory() as tmp, OffscreenRenderer(accelerated=True) as gpu:
        temp=Path(tmp)
        (temp/"LanternSprites.png").symlink_to(SOURCE.parent/"LanternSprites.png")
        def render(shader, states):
            return gpu.render(shader,states,size=(320,180))
        rows=[]
        for ep,names in enumerate(base):
            v=[pose(6.5,ep,0),pose(6.5,ep,1),pose(6.5,ep,0,cameraZoom=.14),pose(6.5,ep,1,cameraZoom=.14)]
            rows.append([(enlarge(im),names[i%2]+(" / wide" if i>=2 else " / normal")) for i,im in enumerate(render(SOURCE,v))])
        sheet(OUT/"Four storybook stages.jpg",rows)
        t=8.
        states=[pose(t,0,1),pose(t+1.,0,1)]
        probes={
            "far skyline": "backdrop(c,p,t,0.,1.,a); if(p.y>90.||p.y<76.)c=vec3(0.);",
            "frozen wheel":"float x=mod(p.x+floor(t*19.2),9216.); wheel(c,vec2(lane(x,256.)-83.,p.y),t,site(x,256.,9216.),a);",
            "front rail":"frontRail(c,p,t,0.,a);",
            "road": "road(c,p,floor(t*28.8),0.,a);",
        }
        probe_rows=[]; distances={}
        for name, text in probes.items():
            shader=isolated(temp,name,text)
            imgs=render(shader,states)
            dx,err=displacement(*imgs)
            distances[name]={"leftward_logical_pixels":dx,"aligned_mean_error":err}
            probe_rows.append([(enlarge(im),f"{name} / travel {states[i]['motionClock']:g} / {dx} px left") for i,im in enumerate(imgs)])
        sheet(OUT/"Parallax planes.jpg",probe_rows)
        samples=np.arange(0.,9.,.075).tolist()
        states=[pose(z) for z in samples]
        runner=isolated(temp,"runnerMask","stamp(c,p,vec2(104,38),1.+mod(floor(t*4.8),6.),0.,1.,1.);")
        rail=isolated(temp,"frontMask","frontRail(c,p,t,0.,a);")
        rm=render(runner,states)
        fm=render(rail,states)
        crossings=[(int((np.any(r!=0,axis=-1)&np.any(f!=0,axis=-1)).sum()),i)
                   for i,(r,f) in enumerate(zip(rm,fm))]
        overlap,idx=max(crossings)
        if not 0<overlap<140:raise AssertionError(("rail overlap",overlap))
        cut=[max(0,idx-5),idx,min(len(states)-1,idx+5)]
        shots=render(SOURCE,[states[i] for i in cut])
        row=[];maskrow=[]
        for i,shot in zip(cut,shots):
            # Pixel-replicated lens on the original contact, for an unambiguous foot overlap.
            crop=shot[180-64:180-28,78:142]
            row.append((enlarge(crop),f"courier's feet / travel {samples[i]:.3f}"))
            r=np.any(rm[i]!=0,axis=-1); f=np.any(fm[i]!=0,axis=-1)
            m=np.zeros_like(rm[i]);m[r]=[111,195,192];m[f]=[135,115,151];m[r&f]=[244,185,84]
            maskrow.append((enlarge(m[180-64:180-28,78:142]),f"amber marks overlap / {int((r&f).sum())} pixels"))
        sheet(OUT/"Rail crossing.jpg",[row,maskrow])
        normalized=render(SOURCE,[pose(0),pose(480),pose(479.99),pose(0,cameraZoom=0),pose(0,cameraZoom=1)])
        n,wrap,tail,wide,close=normalized
        clocks=[479.98,480.,480.02,4.98,5.,5.02,9.98,10.,10.02,14.98,15.,15.02]
        edge=render(SOURCE,[pose(z) for z in clocks])
        def rgb(a,b):
            return round(float(np.abs(a.astype(float)-b).mean()),4)
        boundary={str(clocks[i+1]):[rgb(edge[i],edge[i+1]),rgb(edge[i+1],edge[i+2])]
                  for i in range(0,len(clocks),3)}
        # When all floor-snapped layers advance on the same carrier step,
        # compare a small rollover with ordinary, equally phased steps.
        if boundary["480.0"][0]>max(boundary[str(float(z))][0] for z in (5,10,15))*1.45:
            raise AssertionError(boundary)
        large=gpu.render(SOURCE,[pose(0)],size=(640,360))[0]
        checks={"parallax":distances,"rail_overlap_pixels":overlap,"rail_overlap_clock":samples[idx],
                "static_pixel":{"transport_0_equals_480":bool(np.array_equal(n,wrap)),
                   "640x360_equals_exact_2x":bool(np.array_equal(large,np.repeat(np.repeat(n,2,0),2,1)))},
                "loop_boundary":{"matched_minus_and_plus_point02":boundary,"rgb_near_boundary":round(float(np.abs(n.astype(float)-tail).mean()),4)},
                "source_lens":{"wide_world_width_pixels":round(320*2**.825,2),"neutral_width":320,
                    "close_world_width_pixels":round(320/2**.825,2),
                    "wide_mean_image_change":round(float(np.abs(n.astype(float)-wide).mean()),3),
                    "close_mean_image_change":round(float(np.abs(n.astype(float)-close).mean()),3)}}
        if not all(checks["static_pixel"].values()):raise AssertionError(checks)
        if distances['front rail']['leftward_logical_pixels'] != 32:raise AssertionError(distances)
        if not 18<=distances["frozen wheel"]["leftward_logical_pixels"]<=20:raise AssertionError(distances)
        (OUT/"World checks.json").write_text(json.dumps(checks,indent=2)+"\n")
        print(json.dumps(checks,indent=2))

if __name__=="__main__":
    main()
