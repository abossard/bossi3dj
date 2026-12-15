"""Render matched source comparisons for the three Edition V material repairs.

    .venv/bin/python tools/orchard_material_repairs.py /tmp/orchard-v-materials
"""
import argparse
import json
from pathlib import Path

import numpy as np

from orchard_art_review import OffscreenRenderer, controls, measure
from orchard_revision_review import sheet


SHOW = Path(__file__).resolve().parents[1] / 'magic/showcase'
CASES = {
    'AsteroidFoundry': [(0, 1.1, 'Crucible'), (1, .6, 'Intact charge'), (1, 4.92, 'Contact'),
                        (1, 7.2, 'Deep cut'), (1, 10.46, 'Opening jaws'), (1, 12.32, 'Blade withdrawn')],
    'MyceliumRelay': [(0, 1.8, 'Ghost Veins'), (.5, 3.5, 'Transmitted light'),
                      (1, 4.16, 'Attached tissue'), (1, 5.30, 'Pulse advance')],
    'QuarryHall': [(0, 1.1, 'Sluice'), (.50, 1.1, 'Half turn'), (1, 1.1, 'Open cut'),
                   (1, 10.4, 'Tracked lip')],
}


def idle_landmarks(gpu, out):
    """Check that the visual anchor survives zero audio during a quiet passage."""
    expected = {
        'CloudCity': ('Floating refinery', 'Suspended storm keel'),
        'TwinSuns': ('Two suns and farm', 'Awning and droids'),
        'Singularity': ('Shadow and hot disk', 'Four source images'),
    }
    rows = []
    results = {}
    for stem, looks in expected.items():
        states = [dict(motionClock=t, opposite=face, structure=.5)
                  for t, face in ((0.,0.),(8.,0.),(0.,1.),(8.,1.))]
        frames = gpu.render(SHOW/'edition4/shaders'/(stem+'.fs'), states, size=(480,270),
                            finish=SHOW/'edition2/shaders/OrchardStage.fs')
        rows.append([(im, f'{label} · {time:g}s') for im,label,time in
                     zip(frames,(looks[0],looks[0],looks[1],looks[1]),(0.,8.,0.,8.))])
        results[stem] = {'landmarks': looks, 'quiet_frame_statistics':[measure(im) for im in frames],
                         'idle_motion_mean_rgb_delta':[round(float(np.abs(b.astype(float)-a).mean()),3)
                                                       for a,b in ((frames[0],frames[1]),(frames[2],frames[3]))]}
    sheet(out/'Idle landmarks.jpg',rows)
    (out/'idle-landmarks.json').write_text(json.dumps(results,indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--idle',action='store_true',help='only audit the quiet anchor scenes')
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    review={}
    with OffscreenRenderer(accelerated=True) as gpu:
        if args.idle:
            return idle_landmarks(gpu, args.out)
        for stem, poses in CASES.items():
            base=3 if stem=='QuarryHall' else 4
            frames=[]
            rows=[]
            for edition in (base,5):
                inputs=[controls(t,face) for face,t,label in poses]
                if base==4:
                    for state in inputs:
                        state['structure']=.5
                ims=gpu.render(SHOW/f'edition{edition}/shaders'/(stem+'.fs'),inputs,
                               size=(480,270),finish=SHOW/'edition2/shaders/OrchardStage.fs')
                frames.append(ims)
                rows.append([(im,f'Edition {edition}: {pose[2]}') for im,pose in zip(ims,poses)])
            sheet(args.out/(stem+'.jpg'),rows)
            delta=[round(float(np.abs(a.astype(float)-b).mean()),3) for a,b in zip(*frames)]
            review[stem]={'poses':[label for face,t,label in poses],
                          'before_after_mean_rgb_delta':delta,
                          'new_frame_statistics':[measure(im) for im in frames[1]]}
            print(stem,delta,flush=True)
        review['renderer']=gpu.renderer_name
    (args.out/'materials.json').write_text(json.dumps(review,indent=2)+'\n')


if __name__=='__main__':
    main()
