"""Reproduce the fixed-pose terrain-morph study from the earlier Dune valley run."""
import argparse
import json
from pathlib import Path

import numpy as np

from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import show, strict
from orchard_revision_review import sheet


def run(folder):
    folder.mkdir(exist_ok=True, parents=True)
    source = show.EDITION5/"optics/DuneFreightValleyLens.fs"
    strict([source])
    base = dict(lensZoom=.18, lensX=.5, lensY=.5, lensRoll=.5, worldSeed=.37,
                worldSeedB=.81, opposite=.15, structure=.48, instrumentMix=.12)
    rows, samples, failures = [], [], []
    weights = (0., .25, .5, .75, 1.)
    with OffscreenRenderer(accelerated=True) as gpu:
        for clock in (8., 57., 121., 2033.):
            setup = [{**base, "motionClock":clock, "worldMix":w} for w in weights]
            rgb, mask = (gpu.render(source,[{**s,"depthView":mode} for s in setup])
                         for mode in (0.,2.))
            silhouettes = mask[...,0] > 127
            ref = silhouettes[0]
            count = int(ref.sum())
            mismatches = [int(np.count_nonzero(m != ref)) for m in silhouettes]
            y, x = np.nonzero(ref)
            delta = np.abs(rgb[0].astype(int)-rgb[-1].astype(int)).max(axis=2)
            changed = float((delta[~ref] > 8).mean())
            sample = {"clock":clock,"geometry_weights":weights,"crawler_pixels":count,
                      "crawler_frame_width":round(float(np.ptp(x)+1)/ref.shape[1],4) if count else 0,
                      "crawler_frame_height":round(float(np.ptp(y)+1)/ref.shape[0],4) if count else 0,
                      "changed_silhouette_pixels":mismatches,
                      "landscape_changed_fraction_gt8":round(changed,4)}
            if count < .033*ref.size or max(mismatches)>0 or changed < .012:
                failures.append(f"fixed-pose geometry at {clock}: {sample}")
            samples.append(sample)
            if clock in (8.,57.):
                rows.append([(rgb[i],f"Travel {clock:.0f}   terrain {weights[i]:.2f}") for i in (0,2,4)])
        # On each sector boundary the newly hidden seed is replaced. Neither
        # colour nor focus range should flicker, even far from the crawler.
        resets = []
        for weight, hidden in ((0.,"worldSeedB"), (1.,"worldSeed")):
            for mode in (0,1):
                pair = [{**base,"motionClock":64.,"worldMix":weight,"depthView":mode,hidden:seed}
                        for seed in (0.,1.)]
                a,b = gpu.render(source,pair)
                err = int(np.abs(a.astype(int)-b.astype(int)).max())
                resets.append({"weight":weight,"depth_view":mode,"max_channel_error":err})
                if err>1:
                    failures.append(f"hidden geography changed visible frame: {resets[-1]}")
        seam = []
        for mode in (0,2):
            after, before, same, step = gpu.render(source, [{**base,"motionClock":t,"worldMix":.61,"depthView":mode}
                                                           for t in (0.,4095.99,4096.,.01)])
            error = np.abs(after.astype(float)-same).mean()
            incoming = np.abs(after.astype(float)-before).mean()
            outgoing = np.abs(after.astype(float)-step).mean()
            seam.append({"pass":("beauty" if mode==0 else "crawler matte"),
                         "at_period_mean_rgb_error":round(float(error),4),
                         "before_wrap_step":round(float(incoming),4),"after_wrap_step":round(float(outgoing),4)})
            if error > 1. or incoming > max(2.,outgoing*3.):
                failures.append(f"clock wrap: {seam[-1]}")
        proof = {"shader":source.name,"sha256":gpu.shader_sha256,"renderer":gpu.renderer_name,
                 "size":[480,270],"frozen_poses":samples,"hidden_seed_resets":resets,"clock_wrap":seam,"failures":failures}
    sheet(folder/"Dune landscape geometry.jpg",rows)
    (folder/"Dune landscape geometry.json").write_text(json.dumps(proof,indent=2)+"\n")
    print(json.dumps(proof,indent=2))
    if failures:
        raise SystemExit(1)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=show.EDITION5/"review")
    run(parser.parse_args().out)
