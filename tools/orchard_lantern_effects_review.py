"""Capture the Edition VII voxel blast and electrical weather at fixed native cameras.

    .venv/bin/python tools/orchard_lantern_effects_review.py

Outputs are local diagnostic files. The production geometry pass is unmodified.
"""
import argparse
import json
from pathlib import Path
import tempfile
from time import monotonic

import numpy as np
from PIL import Image

from orchard_lantern_review import BASE, EDITION, WORLD_INDEX, OffscreenRenderer, digest, sheet, world_first_pass
from orchard_lantern import world_shader


SIZE = (480, 270)
PROGRAM_GEOMETRY = (960, 540)  # Fixed half-size target for a 1920×1080 Syphon publisher.
LOCAL = EDITION.parent / "review" / "local" / "edition7" / "effects"
AGES = (
    ("Incoming projectile", .23),
    ("Ignition", .69),
    ("Dust / 1 s after impact", 1.53),
    ("Smoke / 3 s after impact", 3.53),
    ("Smoke / 7 s after impact", 7.53),
    ("Cleared / 9 s after trigger", 9.),
)
VIEWS = (("Asteroid Foundry", 2), ("Briar Causeway", 3))
LUMA = np.array((.2126, .7152, .0722), dtype=np.float32)


def common(title, projection):
    return dict(BASE, sceneIndex=WORLD_INDEX[title], projection=projection,
                cameraZoom=.47, cameraY=.60, worldSeed=.37, motionClock=12.4,
                journeyClock=0., shotJourney=0., smoke=.83,
                fireAge=4., smokeAge=9., burst=.85, fracture=.76, storm=0., weather=.47)


def glsl_function(source, name):
    start = source.index("float " + name + "(")
    return source[start:source.index("\n}", start)+2]


def storm_times(gpu, folder, state, specialist):
    """Evaluate the shipping hash on the same driver, then aim at the first return strokes.

    A tiny independent shader encodes candidate event times in two bytes. The
    contact sheets themselves come only from the unaltered production shader.
    """
    source = specialist.read_text()
    uniforms = [{"NAME": key, "TYPE": "float", "DEFAULT": state[key]}
                for key in ("worldSeed", "sceneIndex")]
    head = {"ISFVSN": "2.0", "INPUTS": uniforms}
    timing = folder / "strike_schedule.fs"
    timing.write_text("/*"+json.dumps(head)+"*/\n"
        +glsl_function(source,"hash01")+"\n"+glsl_function(source,"stormRand")+"""
void main(){
    float seq=floor(gl_FragCoord.x)+1.;
    float period=8.35+2.80*stormRand(0.,0.,9.);
    float offset=period*stormRand(0.,0.,2.);
    float impact=.62+2.08*stormRand(0.,seq,4.);
    float time=period*seq-offset+impact+.235;
    float encoded=floor(time*256.+.5);
    float present=1.-step(.985,stormRand(0.,seq,6.));
    gl_FragColor=vec4(mod(encoded,256.)/255.,floor(encoded/256.)/255.,present,1.);
}
""")
    samples=gpu.render(timing,[{}],size=(6,1))[0,0]
    return [(int(a)+int(b)*256)/256 for a,b,active in samples if active>128][:3]


def difference(a,b):
    d=np.abs(a.astype(np.int16)-b).max(axis=2)
    return {"mean_max_channel_delta":round(float(d.mean()),4),
            "pixels_over_8":int((d>8).sum()), "pixels_over_24":int((d>24).sum()),
            "max_delta":int(d.max()), "rgb_clip_pixels":int((b.min(axis=2)>=250).sum())}


def weather_measure(ref0, wet0, ref1, wet1):
    # Each pair shares the camera and motion clock. Subtract the pre-stroke
    # wet/dry delta to separate steady wet-surface color from the return light.
    prior=(wet0.astype(np.float32)-ref0)@LUMA
    peak=(wet1.astype(np.float32)-ref1)@LUMA
    light=peak-prior
    ground=light[int(.52*light.shape[0]):]
    # Count a connected broad response at 4x4 scale; isolated rain is rejected.
    h,w=ground.shape
    cells=ground[:h//4*4,:w//4*4].reshape(h//4,4,w//4,4).mean(axis=(1,3))
    return dict(
        peak_illuminated_pixels=int((light>28).sum()), peak_core_pixels=int((light>85).sum()),
        lower_frame_lit_patches=int((cells>6).sum()), lower_frame_patch_size=[4,4],
        lower_frame_p98_lift=round(float(np.percentile(ground,98)),3),
        clipped_fraction=round(float((wet1.min(axis=2)>=250).mean()),6),
    )


def crop_at_light(frames, off, on):
    difference_map=np.maximum(0,(on.astype(float)-off)@LUMA)
    # Sum local luminance lift to retain the reacting surroundings in the crop.
    window=(172,108)
    candidates=[(difference_map[y:y+window[1],x:x+window[0]].sum(),x,y)
                for y in range(0,SIZE[1]-window[1]+1,9)
                for x in range(0,SIZE[0]-window[0]+1,12)]
    _,x,y=max(candidates)
    return [np.asarray(Image.fromarray(f[y:y+window[1],x:x+window[0]]).resize(SIZE,Image.Resampling.NEAREST))
            for f in frames], [x,y,*window]


def native_detail(reference, effect):
    """Find a 1:1 detail tile with the most changed energy, keeping full context."""
    changes=np.abs(effect.astype(np.int16)-reference).max(axis=2)
    integral=np.pad(changes,((1,0),(1,0))).cumsum(0).cumsum(1)
    w,h=SIZE
    sums=integral[h:,w:]-integral[:-h,w:]-integral[h:,:-w]+integral[:-h,:-w]
    y,x=np.unravel_index(sums.argmax(),sums.shape)
    return [int(x),int(y),w,h], reference[y:y+h,x:x+w], effect[y:y+h,x:x+w]


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    source_hash={title:digest(world_shader(title)) for title,_ in VIEWS}
    atlas=world_shader("Briar Causeway").with_name("LanternVolumes.png")
    atlas_hash=digest(atlas)
    fixture=[]
    def add(pins):
        fixture.append(pins)
        return len(fixture)-1
    blasts={}
    strikes=[]
    smoke_controls={}
    render_seconds={}
    with tempfile.TemporaryDirectory(prefix="orchard-effect-review-") as tmp, OffscreenRenderer(accelerated=True) as gpu:
        folder=Path(tmp)
        for title,projection in VIEWS:
            base=common(title,projection)
            if title=="Asteroid Foundry":
                # The opening atlas target is hidden inside the furnace.
                # This exposed roof retains a clear view of the early pressure front.
                base.update(journeyClock=61.,shotJourney=61.)
            before=add(base)
            ages=[add(dict(base,fireAge=min(4.,age),smokeAge=age)) for _,age in AGES]
            blasts[title]=(before,ages)
            smoke_controls[title]={index:add(dict(fixture[ages[index]],smoke=0.)) for index in (2,3,4)}
        front_frames=[add(dict(fixture[blasts["Asteroid Foundry"][0]], fireAge=age,smokeAge=age))
                      for age in (.61,.79,.93)]
        title="Briar Causeway"
        weather=common(title,2)
        for t in storm_times(gpu,folder,weather,world_shader(title)):
            for projection in (2,3):
                refs=[]
                for clock in (t-.49,t):
                    light=dict(weather,projection=projection,motionClock=clock,
                               storm=0.,weather=1.,fireAge=4.,smokeAge=9.)
                    refs.extend((add(light),add(dict(light,storm=1.))))
                both=add(dict(light,storm=1.,fireAge=1.53,smokeAge=1.53))
                strikes.append((t,projection,refs,both))
        if not strikes:
            raise ValueError("No active launch-district electrical cell found")
        full_frames=[None]*len(fixture)
        for subject,_ in VIEWS:
            geometry=world_first_pass(world_shader(subject),folder)
            slots=[i for i,pins in enumerate(fixture) if pins["sceneIndex"]==WORLD_INDEX[subject]]
            pins=[{key:value for key,value in fixture[i].items() if key!="sceneIndex"} for i in slots]
            print(f"Rendering {subject}, {len(slots)} native {PROGRAM_GEOMETRY[0]}×{PROGRAM_GEOMETRY[1]} frames",flush=True)
            started=monotonic()
            values=gpu.render(geometry,pins,size=PROGRAM_GEOMETRY)
            render_seconds[subject]=round(monotonic()-started,2)
            print(f"{subject} delivered {len(values)} frames in {render_seconds[subject]:.2f} s, including compile",flush=True)
            for i,picture in zip(slots,values,strict=True):
                full_frames[i]=picture
        renderer=gpu.renderer_name

    frames=[np.asarray(Image.fromarray(f).resize(SIZE,Image.Resampling.BOX)) for f in full_frames]
    checks={}
    report=dict(shader_sha256=source_hash,atlas_sha256=atlas_hash,renderer=renderer,
                size=SIZE,native_geometry_size=PROGRAM_GEOMETRY,fixture_pins=fixture,render_seconds_including_compile=render_seconds,
                shot="native production geometry before the optical finish",
                lightning_comparison="matched dry-storm vs wet-storm input at peak, less its pre-strike delta; lower-frame patches may include precipitation",
                blast={},lightning_candidates=[])
    board=[]
    for title,(before,ages) in blasts.items():
        control=frames[before]
        metrics=[difference(control,frames[i]) for i in ages]
        report["blast"][title]={label:m for (label,_),m in zip(AGES,metrics,strict=True)}
        for offsets in ((None,0,1,2),(None,3,4,5)):
            row=[]
            for idx in offsets:
                im=control if idx is None else frames[ages[idx]]
                stage="Trigger off" if idx is None else AGES[idx][0]
                row.append((im,f"{title} / {stage}"))
            board.append(row)
        checks[title+" fully cleared at 9 s"]=metrics[-1]["max_delta"]<=1
    for label,_ in AGES[:-1]:
        checks[label+" visible"]=max(report["blast"][title][label]["pixels_over_8"] for title,_ in VIEWS)>=30
    sheet(out/"Blast and smoke.jpg",board)
    foundry_reference=frames[blasts["Asteroid Foundry"][0]]
    front_evidence=[]
    for i in front_frames:
        increase=(frames[i].astype(float)-foundry_reference)@LUMA
        y,x=np.where(increase>25)
        radius=0.
        if len(x):
            radius=float(np.percentile(np.hypot(x-x.mean(),y-y.mean()),90))
        front_evidence.append(dict(fire_age=fixture[i]["fireAge"],lit_pixels_over_25=len(x),radius_p90=round(radius,3)))
    report["foundry_pressure_and_sparks"]=front_evidence
    checks["exposed Foundry pressure and spark field expands"]=(
        front_evidence[-1]["lit_pixels_over_25"]>1.5*front_evidence[0]["lit_pixels_over_25"]
        and front_evidence[-1]["radius_p90"]>front_evidence[0]["radius_p90"]+2.)
    sheet(out/"Exposed Foundry impact.jpg",[[(foundry_reference,"Exposed roof / before hit")]+[
        (frames[i],f'{fixture[i]["fireAge"]-.53:.2f} s after impact') for i in front_frames]])
    isolation=[]
    report["smoke_isolation"]={}
    for index in (2,3,4):
        row=[]
        label=AGES[index][0]
        measurements={}
        for title,_ in VIEWS:
            off=frames[smoke_controls[title][index]]
            on=frames[blasts[title][1][index]]
            measurements[title]=difference(off,on)
            row.extend(((off,title+" / smoke off"),(on,label+" / smoke on")))
        isolation.append(row)
        report["smoke_isolation"][label]=measurements
        checks[label+" isolated from other effects"]=max(s["pixels_over_8"] for s in measurements.values())>=30
    sheet(out/"Smoke isolation.jpg",isolation)

    for clock,projection,refs,both in strikes:
        control0,wet0,control1,wet1=(frames[i] for i in refs)
        metrics=weather_measure(control0,wet0,control1,wet1)
        report["lightning_candidates"].append(dict(clock=clock,projection=projection,indices=refs,
                                                  combined_index=both,**metrics))
    best=max(report["lightning_candidates"],key=lambda s:
             s["lower_frame_lit_patches"]+s["peak_illuminated_pixels"]*.050)
    clear,wet,at,lit=(frames[i] for i in best["indices"])
    combined=frames[best["combined_index"]]
    crops,region=crop_at_light([at,lit,combined],at,lit)
    report["selected_lightning"]=dict(best,crop_xywh=region)
    report["combined_blast_difference"]=difference(lit,combined)
    checks["return stroke visible"]=best["peak_illuminated_pixels"]>=35
    checks["lower-frame light response"]=best["lower_frame_lit_patches"]>=3
    checks["combined blast visible"]=report["combined_blast_difference"]["pixels_over_8"]>=30
    report["largest_native_near_white_fraction"]=round(max(float((f.min(axis=2)>=250).mean()) for f in full_frames),7)
    checks["highlight clipping under one percent"]=report["largest_native_near_white_fraction"]<.01
    checks["unchanged shaders and atlas"]=all(
        digest(world_shader(title))==fingerprint for title,fingerprint in source_hash.items()
    ) and atlas_hash==digest(atlas)
    sheet(out/"Weather and lightning.jpg",[
        [(clear,"Rain, storm off / before"),(wet,"Full storm / before return stroke"),(at,"Rain, storm off / time of strike")],
        [(lit,"Full storm / return stroke"),(combined,"Return stroke and blast"),(crops[0],"Local detail / storm off")],
        [(crops[1],"Local detail / bolt and surface"),(crops[2],"Local detail / combined"),(at,"Whole camera / framing reference")],
    ])
    native=[]
    report["native_crops_xywh"]={}
    for label,base_i,effect_i in (
        ("Foundry / ignition",blasts["Asteroid Foundry"][0],blasts["Asteroid Foundry"][1][1]),
        ("Foundry / expanding front",blasts["Asteroid Foundry"][0],front_frames[2]),
        ("Briar / 3 s smoke",smoke_controls["Briar Causeway"][3],blasts["Briar Causeway"][1][3]),
        ("Briar / lightning",best["indices"][2],best["indices"][3]),
    ):
        region,off,on=native_detail(full_frames[base_i],full_frames[effect_i])
        native.append([(frames[effect_i],label+" / whole view"),(off,"Matched control / native detail"),(on,"Effect / native detail")])
        report["native_crops_xywh"][label]=region
    sheet(out/"Full resolution details.jpg",native)
    report["checks"]=checks
    report["passed"]=all(checks.values())
    (out/"Effects checks.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(checks),flush=True)
    print(out.resolve(),flush=True)
    return report["passed"]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=LOCAL)
    args=parser.parse_args()
    raise SystemExit(0 if run(args.out) else 1)
