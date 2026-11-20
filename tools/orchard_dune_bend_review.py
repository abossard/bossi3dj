"""Verify the Dune reveal from the production camera and the shader's rock/heading readouts."""
import argparse
import json
from pathlib import Path

import numpy as np

from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import show, strict
from orchard_revision_review import sheet


def count(mask):
    return int(np.count_nonzero(mask))


def mad(a,b):
    return round(float(np.abs(a.astype(float)-b).mean()),4)


def run(out):
    source = show.EDITION5/"optics/DuneFreightLens.fs"
    earlier = show.EDITION5/"optics/DuneFreightValleyLens.fs"
    strict([source,earlier])
    out.mkdir(exist_ok=True,parents=True)
    wide = dict(lensZoom=.18, lensX=.5, lensY=.5, lensRoll=.5, opposite=.15,
                structure=.48, instrumentMix=.12, worldSeed=.84214, worldSeedB=.39393)
    road = dict(routeSeed=.37,routeLap=0.)
    clocks = list(range(96,149))
    study = []
    frozen = []
    with OffscreenRenderer(accelerated=True) as gpu:
        # Faithfully traverse the performance's second B-to-A weather transition.
        settings = []
        for t in clocks:
            w = min(1., max(0.,(t-114.)/14.))
            settings.append({**wide,**road,"motionClock":t,"worldMix":1.-w*w*(3.-2.*w)})
        flags = gpu.render(source,[{**s,"depthView":3} for s in settings])
        angles = gpu.render(source,[{**s,"depthView":4} for s in settings],size=(8,8))
        for t,frame,angle in zip(clocks,flags,angles):
            visible,full,spur = (frame[:,:,i]>127 for i in range(3))
            # The two height-field marches can sample grazing edges at slightly
            # different ranges. Keep both the raw mismatch and its pixel extent.
            neighbors = np.lib.stride_tricks.sliding_window_view(np.pad(full,1),(3,3))
            farther_than_one_pixel = visible & ~neighbors.any(axis=(2,3))
            bearing,camera = (round((float(v)/255.-.5)*360,2) for v in angle[4,4,:2])
            study.append(dict(travel=t,visible=count(visible),full=count(full),
                              masked_by_spur=count(full & spur & ~visible),
                              outside_full=count(visible & ~full),outside_one_pixel=count(farther_than_one_pixel),
                              vehicle_yaw_deg=bearing,camera_yaw_deg=camera))

        # Map both versions at identical travel while the old location keys move.
        # Only inverse depth measures changes in the surface itself; the beauty
        # can change even when every solid is stationary, e.g. through dust.
        for t in (105.,114.,121.,128.,140.):
            poses = [{**wide,"motionClock":t,"worldMix":w,"depthView":1}
                     for w in (0.,.25,.5,.75,1.)]
            old = gpu.render(earlier,poses)
            new = gpu.render(source,[{**s,**road} for s in poses])
            old_delta = np.abs(old[-1].astype(int)-old[0].astype(int))[:,:,0]
            new_delta = max(int(np.abs(frame.astype(int)-new[0].astype(int)).max()) for frame in new[1:])
            frozen.append(dict(travel=t,old_changed_depth_pixels=count(old_delta),
                               new_max_depth_channel_difference=new_delta))
        seam = []
        for lap in (0,4194303):
            poses = [{**wide,**road,"routeLap":n,"motionClock":t,"worldMix":.5}
                     for n,t in ((lap,4095.99),((lap+1)%4194304,0.),((lap+1)%4194304,.01))]
            frames = gpu.render(source,poses)
            seam.append(dict(lap=lap,in_step=mad(frames[0],frames[1]),out_step=mad(frames[1],frames[2])))

        # Use the actual overlap of the isolated mesa and the nearer rock to
        # choose the first panel; at the final panel the audience sees its face.
        before = max(range(len(study)),key=lambda i:study[i]["masked_by_spur"])
        after = max(range(before,len(study)),key=lambda i:study[i]["visible"])
        chosen = [before,(before+after)//2,after]
        beauty = gpu.render(source,[settings[i] for i in chosen])
        rows = [[(frame, f"Wide shot   travel {clocks[i]}") for frame,i in zip(beauty,chosen)],
                [(flags[i], f"Visibility readout   travel {clocks[i]}") for i in chosen]]
        angles_body = [r["vehicle_yaw_deg"] for r in study]
        checks = {
            "solid_range_unchanged_during_weather_transitions":all(r["new_max_depth_channel_difference"]==0 for r in frozen),
            "earlier_solid_changed_at_fixed_camera":max(r["old_changed_depth_pixels"] for r in frozen)>100,
            "vehicle_heading_changes":max(angles_body)-min(angles_body)>20,
            "mesa_hidden_behind_nearer_rock":study[before]["masked_by_spur"]>100,
            "visible_mesa_after_occlusion":after>before and study[after]["visible"]>study[before]["visible"]+100,
            "visibility_within_one_pixel_of_full_silhouette":max(r["outside_one_pixel"] for r in study)==0,
            "continuous_lap_carry":all(r["in_step"]<max(2.,3*r["out_step"]) for r in seam)}
        proof = dict(renderer=gpu.renderer_name, lens_sha256=gpu.shader_sha256, size=[480,270], samples=study,
                     legend="R visible target mesa, G same mesa with foreground removed, B visible near spur. Yellow is visible target; cyan is target blocked by spur.",
                     selected_travel=[clocks[i] for i in chosen], frozen=frozen, rollover=seam, checks=checks)
    sheet(out/"Dune bend sightline.jpg",rows)
    (out/"Dune bend sightline.json").write_text(json.dumps(proof,indent=2)+"\n")
    print(json.dumps({k:proof[k] for k in ("selected_travel","frozen","rollover","checks")},indent=2))
    if not all(checks.values()):
        raise SystemExit("The bend failed a sightline or continuity check")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=show.EDITION5/"review")
    run(parser.parse_args().out)
