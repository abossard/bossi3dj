"""Render matched source and revised controls for the three stage studies.

    .venv/bin/python tools/orchard_aquarium_relief.py magic/showcase/edition5/review/materials/art
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from orchard_art_review import OffscreenRenderer, measure
from orchard_revision_review import sheet


ROOT = Path(__file__).resolve().parents[1]
SHOW = ROOT / 'magic/showcase'
ORIGINAL_BATHYAL = '1c192df61ec89fbe10a26ea1d230bbb7bdb33c97'
FAMILIES = {
    'Aurelia': ('Edge-on swim', 'Bell underside', 1.),
    'Relief': ('Front projector', 'Balcony shutters', 1.),
    'BathyalEngine': ('Survey drift', 'Mantle-first escape', 1.),
}


def source_variant(stem, temp):
    if stem != 'BathyalEngine':
        return SHOW / 'edition3/shaders' / (stem+'.fs')
    current = SHOW / 'edition5/shaders/BathyalEngine.fs'
    baseline = temp / current.name
    baseline.write_bytes(subprocess.check_output([
        'git', 'show', f'{ORIGINAL_BATHYAL}:{current.relative_to(ROOT)}'], cwd=ROOT))
    (temp/'BathyalMantle.png').symlink_to(current.with_name('BathyalMantle.png'))
    return baseline


def controls(face, clock, **bands):
    return dict(motionClock=clock, opposite=face, shape=.5, detail=.55, width=.5, **bands)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('scenes', nargs='*', help='Aurelia, Relief or BathyalEngine')
    args = parser.parse_args()
    if any(stem not in FAMILIES for stem in args.scenes):
        parser.error('Unknown scene')
    args.out.mkdir(parents=True, exist_ok=True)
    with OffscreenRenderer(accelerated=True) as gpu, tempfile.TemporaryDirectory() as folder:
        for stem in args.scenes or FAMILIES:
            a, b, side = FAMILIES[stem]
            t = 3.20
            cases = [(a, controls(0., t)), ('Half travel', controls(.5, t)), (b, controls(1., t)),
                     ('Kick + bass', controls(side, t, kick=.95, bass=.9)),
                     ('Hat alone', controls(side, t, hats=.98)),
                     ('Travel +4s', controls(side, t+4., hats=.65))]
            previous = source_variant(stem, Path(folder))
            current = SHOW/'edition5/shaders'/(stem+'.fs')
            versions = [('Existing', previous), ('Revised', current)]
            sets = []
            rows = []
            for label, filename in versions:
                images = gpu.render(filename, [state for _, state in cases], size=(480,270),
                                    finish=SHOW/'edition2/shaders/OrchardStage.fs')
                sets.append(images)
                rows.append([(im, f'{label} · {pose}') for im,(pose,_) in zip(images,cases)])
            sheet(args.out/(stem+'.jpg'), rows)
            latest = sets[1].astype(float)
            stats = {'renderer':gpu.renderer_name, 'cases':cases,
                     'baseline':ORIGINAL_BATHYAL if stem=='BathyalEngine' else 'edition3',
                     'before_after_mean_rgb_delta':np.abs(sets[0].astype(float)-latest).mean(axis=(1,2,3)).round(3).tolist(),
                     'quiet_a_b_mean_rgb_delta':round(float(np.abs(latest[0]-latest[2]).mean()),3),
                     'held_pose_hit_mean_rgb_delta':round(float(np.abs(latest[3]-latest[2]).mean()),3),
                     'revised_frame_statistics':[measure(im) for im in sets[1]]}
            (args.out/(stem+'.json')).write_text(json.dumps(stats,indent=2)+'\n')
            print(stem,stats['quiet_a_b_mean_rgb_delta'],stats['held_pose_hit_mean_rgb_delta'],flush=True)


if __name__ == '__main__':
    main()
