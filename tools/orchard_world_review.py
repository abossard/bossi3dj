"""Exercise seeded Outer Rim sectors on the native GPU across short and long transport intervals."""
import argparse
import json
from pathlib import Path

import numpy as np

from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import strict
from orchard_revision_review import sheet


SHOW = Path(__file__).resolve().parents[1] / "magic/showcase/edition5"
# Each clock sits at an actual sector transition in the shader. Dune's camera
# also oscillates relative to the road, so find a nearby absolute road crossing.
def dune_boundary():
    def rate(radians):
        return 2*np.pi*np.floor(4096*radians/(2*np.pi)+.5)/4096
    def coordinate(t):
        freight = -1.35*np.sin(rate(.36)*t-.83)-.62*np.sin(rate(.15)*t+.24)
        return -(3672/4096)*t-freight+9.
    lo, hi = 4., 16.
    for _ in range(32):
        mid = (lo+hi)/2
        if coordinate(mid) > 0.:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


SCENES = (
    ("Echo Sounding","EchoCrossing",10.5/.102),
    ("Destroyer Passage","DestroyerPassage",1/.052),
    ("Dune Freight","DuneFreight",dune_boundary()),
    ("Occultation Station","OccultationStation",1/(.47*.13)),
    ("Bathyal Engine","BathyalEngine",1/.049),
)


def run(out):
    out.mkdir(exist_ok=True,parents=True)
    paths = [SHOW/"shaders"/(stem+".fs") for _,stem,_ in SCENES]
    strict(paths)
    rows, proof = [], {}
    with OffscreenRenderer(accelerated=True) as gpu:
        for (title,_,boundary), path in zip(SCENES,paths):
            base = dict(motionClock=6.2, opposite=.23, structure=.57, instrumentMix=.06, worldSeed=.37,
                        bass=.40, kick=.26, snare=.10, hats=.17, energy=.39, width=.47)
            times = (6.2, 6.2, 6.2, 1803., 999990., boundary-.012, boundary+.012, 999990.25, 6.2, 6.2)
            seeds = (.37, .81, .37, .37, .37, .37, .37, .37, 23/61.-.00001, 23/61.+.00001)
            settings = [{**base,"motionClock":t,"worldSeed":seed} for t,seed in zip(times,seeds)]
            if title == "Dune Freight":
                for sample,t,seed in zip(settings,times,seeds):
                    sample.update(routeSeed=seed,routeLap=int(t)//4096,motionClock=t%4096)
            frames = gpu.render(path,settings,size=(480,270))
            def delta(a,b):
                return np.abs(frames[a].astype(np.int16)-frames[b].astype(np.int16))
            def mad(a,b):
                return round(float(delta(a,b).mean()),4)
            values = {
                "shader_sha256":gpu.shader_sha256,
                "long_clock_quarter_step_rgb":mad(4,7),"seed_lattice_boundary_rgb":mad(8,9),
                "fresh_seed_rgb":mad(0,1),"seed_changed_pixel_share_gt8":round(float((delta(0,1).max(axis=2)>8).mean()),5),
                "same_seed_and_clock_identical":bool(np.array_equal(frames[0],frames[2])),
                "same_seed_rgb":mad(0,2),"repeat_max_channel_error":int(delta(0,2).max()),
                "to_1803_rgb":mad(0,3),"to_999990_rgb":mad(0,4),
                "boundary_clock":round(boundary,4),"boundary_step_rgb":mad(5,6),
                "long_clock_lit_share":round(float((frames[4].mean(axis=2)>4.).mean()),5),
            }
            proof[title] = values
            if (values["repeat_max_channel_error"]>1 or values["seed_changed_pixel_share_gt8"]<.002
                    or values["boundary_step_rgb"]>10 or values["long_clock_lit_share"]<.03
                    or values["seed_lattice_boundary_rgb"]>3 or values["long_clock_quarter_step_rgb"]<.03):
                raise ValueError(f"{title}: {values}")
            rows.append([(frames[i],title+"  /  "+label) for i,label in (
                (0,"seed .37"),(1,"seed .81"),(3,"travel 1,803"),(4,"travel 999,990"))])
            print(title,values,flush=True)
    sheet(out/"Generative worlds.jpg",rows)
    (out/"Generative worlds.json").write_text(json.dumps({"renderer":gpu.renderer_name,
        "frame_size":[480,270],"seed_check_clock":6.2,"boundary_delta_clock":.024,
        "scope":"Geometry and materials before the program lens; all audio and performer controls held.",
        "scenes":proof},indent=2)+"\n")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=SHOW/"review")
    run(parser.parse_args().out)
