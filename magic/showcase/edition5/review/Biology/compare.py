"""Render both organism scenes in matched camera and sound conditions.

Run .venv/bin/python magic/showcase/edition5/review/Biology/compare.py
from the project root. Optional --out redirects both sheets and metrics.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "magic")]
from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import strict
from orchard_lens import compile_lens
from orchard_revision_review import sheet

SOUND = dict(bass=.32, kick=.12, snare=.14, hats=.22, energy=.40, width=.35)
STUDIES = {
    "ReefEngine": ("Reef", (8., 12., 14.5, 17.), ("day dive", "crevice")),
    "SporeFleet": ("Spore", (3., 8., 11., 15.), ("migration", "release")),
}

def state(t, opposite, zoom=.5, sound=SOUND):
    return dict(motionClock=t, opposite=opposite, detail=.55, structure=.5, shape=.5,
                lensZoom=zoom, **sound)

def camera_cases():
    for name, zoom, x, y, roll in (
        ("normal", .50, .50, .50, .50),
        ("wide", .18, .50, .50, .50),
        ("full wide", .0, .50, .50, .50),
        ("pan wide", .0, 1., 0., .50),
        ("roll and pan", .0, 1., 0., .67),
        ("close pan", 1., 0., 1., .37),
    ):
        yield name, dict(lensZoom=zoom, lensX=x, lensY=y, lensRoll=roll)

def optical_bounds(shader, gpu, states):
    # Keep the production preamble, uniforms, exact source camera calculation
    # and clocked drift. Read the actual addressed U and V out of RG channels.
    body = shader.read_text().rsplit("void main()", 1)
    before_px = body[1].split("float px=", 1)[0]
    if len(body) != 2 or "vec2 p=" not in before_px:
        raise ValueError(f"Unknown plate addressing for {shader}")
    bounds_shader=shader.with_name(shader.stem+"Coordinates.fs")
    bounds_shader.write_text(body[0]+"void main()"+before_px+"gl_FragColor=vec4(p,0.,1.); }")
    frames=gpu.render(bounds_shader, states)
    bounds=[]
    for image in frames:
        lo=image[:, :, :2].min(axis=(0,1))
        hi=image[:, :, :2].max(axis=(0,1))
        if int(lo.min())<2 or int(hi.max())>253:
            raise AssertionError(f"Source border sampled: {lo} {hi}")
        bounds.append([lo.tolist(),hi.tolist()])
    return bounds

def check_envelope():
    # Standard source lens with projected basis columns |dU/dx,dV/dx| and
    # |dU/dy,dV/dy|. This sweep exercises every degree of roll, both ends
    # of the pan range and the larger of the two authored drifts.
    minimum,maximum=1.,0.
    for aspect in (4/3,16/9,21/9):
        for zoom in np.linspace(0,1,21):
            for roll in np.linspace(-math.pi,math.pi,361):
                z=2**((.5-zoom)*2.4)
                c,s=abs(math.cos(roll)),abs(math.sin(roll))
                extent=z*np.array([c+s/aspect,c+aspect*s])
                fp=max(extent)
                scale=min(.948,.72*fp/(1.+.60*max(0.,fp-1.)))/fp
                half=extent*.5*scale
                available=np.maximum(0.,.482-half)
                maximum_offset=np.minimum(.42*scale,available)
                edge=half+maximum_offset+np.array([.017,.009])*scale
                minimum=min(minimum, .5-max(edge))
                maximum=max(maximum, .5+max(edge))
    assert minimum>.001 and maximum<.999, (minimum,maximum)
    return dict(minimum=round(minimum,6),maximum=round(maximum,6),
                aspect_ratios=["4:3","16:9","21:9"],roll_steps=361,zoom_steps=21)

def make(out):
    out.mkdir(parents=True, exist_ok=True)
    records = {"plate_envelope": check_envelope()}
    with tempfile.TemporaryDirectory() as temp, OffscreenRenderer(accelerated=True) as gpu:
        for module, (short, times, names) in STUDIES.items():
            paths = [ROOT / f"magic/showcase/edition{edition}/shaders/{module}.fs" for edition in (4, 5)]
            strict(paths)
            rows = []
            endpoints = [state(7.25, 0), state(7.25, 1), state(7.25, 0, .18), state(7.25, 1, .18)]
            for edition, source in zip((4, 5), paths):
                optic = compile_lens(source, Path(temp) / f"edition{edition}")
                frames = gpu.render(optic, endpoints, size=(480, 270))
                rows.append([(im, f"Ed {edition}  /  {names[i % 2]}  /  {'wide' if i > 1 else 'normal'}")
                             for i, im in enumerate(frames)])
            sheet(out / f"{short} old and new.jpg", rows)
            sequence = []
            for face in (0, 1):
                frames = gpu.render(optic, [state(t, face) for t in times], size=(480, 270))
                sequence.append([(im, f"{names[face]}  /  travel {t:g}") for im, t in zip(frames, times)])
            sheet(out / f"{short} movement.jpg", sequence)
            checks = [state(7.25, 0), state(7.25, 0), state(7.25+.5, 0),
                      state(7.25, 1), state(7.25, 1), state(7.25+.5, 1)]
            hits = {k: .95 for k in SOUND}
            checks.extend([state(7.25, f, sound=hits) for f in (0, 1)])
            a, af, am, b, bf, bm, ah, bh = gpu.render(optic, checks)
            def delta(x, y):
                return round(float(np.abs(x.astype(float)-y).mean()), 4)
            records[module] = dict(freeze_a=delta(a, af), freeze_b=delta(b, bf),
                                   half_unit_a=delta(a, am), half_unit_b=delta(b, bm),
                                   sound_a=delta(a, ah), sound_b=delta(b, bh))
            cameras=list(camera_cases())
            pos=[dict(state(7.25, 0), **k) for _,k in cameras]
            records[module]["readback_uv_bounds_0_to_255"]=dict(zip(
                [n for n,_ in cameras],optical_bounds(optic,gpu,pos)))
            camera_rows=[]
            for face in (0,1):
                states=[dict(state(7.25, face),**cameras[i][1]) for i in (0,1,4)]
                images=gpu.render(optic,states)
                camera_rows.append([(im, names[face]+"  /  "+cameras[i][0])
                                    for im,i in zip(images,(0,1,4))])
            sheet(out / f"{short} lens travel.jpg",camera_rows)
    (out / "measurements.json").write_text(json.dumps(records, indent=2)+"\n")
    print(json.dumps(records, indent=2))

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    make(parser.parse_args().out)
