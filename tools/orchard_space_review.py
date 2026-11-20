"""Render matched A/middle/B controls or extract the equivalent live Syphon pictures."""
import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from orchard_art_review import OffscreenRenderer, controls, measure
from orchard_revision_review import sheet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "magic"))
from night_orchard import BANKS, EDITION2, EDITION4, SPACE_SCENES


def distance(a, b):
    return round(float(np.abs(a.astype(float) - b).mean()), 3)


def render_bank(gpu, out, bank, scenes):
    rows = []
    report = {}
    for name in scenes:
        a, mid, b = [dict(controls(6.22, f), structure=0.5) for f in (0, 0.5, 1)]
        silence = dict(mid, **dict.fromkeys(("bass", "kick", "snare", "hats", "energy", "width"), 0))
        hit = dict(silence, bass=.82, kick=.94, snare=.73, hats=.84, energy=.67, width=.53)
        poses = [a, mid, b, dict(mid, motionClock=7.85, TIME=7.85), silence, hit,
                 dict(mid, structure=.05), dict(mid, structure=.95)]
        frames = gpu.render(SPACE_SCENES[name], poses, size=(768, 432), finish=EDITION2 / "shaders/OrchardStage.fs")
        rows.append([(f, name + "   /   " + label) for f, label in zip(frames[:3], ("A", "50%", "B"))])
        report[name] = {"silhouette": [measure(f) for f in frames[:3]], "A_to_B": distance(frames[0], frames[2]),
                        "A_to_middle": distance(frames[0], frames[1]), "middle_to_B": distance(frames[1], frames[2]),
                        "clock": distance(frames[1], frames[3]), "audio": distance(frames[4], frames[5]),
                        "structure": distance(frames[6], frames[7])}
    sheet(out / (bank + ".jpg"), rows)
    return report


def live_frames(movie, out, seconds):
    for bank_index, (bank, scenes) in enumerate(BANKS[:-1]):
        rows = []
        for slot, name in enumerate(scenes):
            row = []
            for offset, label in ((.19, "A"), (.64, "archive mix"), (.90, "archive")):
                timestamp = (4*bank_index + slot + offset) * seconds
                data = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(timestamp), "-i", str(movie),
                                               "-frames:v", "1", "-vf", "scale=480:270", "-pix_fmt", "rgb24",
                                               "-f", "rawvideo", "-"])
                row.append((np.frombuffer(data, np.uint8).reshape(270, 480, 3), name + "   /   " + label))
            rows.append(row)
        sheet(out / ("Live " + bank + ".jpg"), rows)
    player(out, seconds)


def player(out, seconds):
    groups = []
    for bank_index, (bank, names) in enumerate(BANKS[:-1]):
        buttons = []
        for slot, name in enumerate(names):
            at = (4*bank_index + slot)*seconds
            buttons.append(f'<button data-at="{at:g}" data-bank="{html.escape(bank)}"><small>{int(at)//60}:{int(at)%60:02}</small> '
                           f'{html.escape(name)}</button>')
        groups.append(f'<section><h2>{bank}</h2><div>{"".join(buttons)}</div></section>')
    content = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Night Orchard IV · Rehearsal</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:1.5rem;max-width:105rem;background:#0b0d10;color:#eef0ea;font:16px/1.45 system-ui,sans-serif}
h1{font-size:clamp(2rem,5vw,4rem);font-weight:500;letter-spacing:-.045em;margin:.4rem 0 1rem}main{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(20rem,1fr);gap:2rem}
video{width:100%;background:#020306;aspect-ratio:16/9}h2{font-size:1rem;margin:.65rem 0 .3rem;font-weight:600}section div{display:grid;grid-template-columns:1fr 1fr;gap:.2rem}
details{margin:1rem 0}summary{cursor:pointer;color:#eedab8}details img{display:block;width:100%;margin-top:.75rem}
button{background:#171a20;color:inherit;font:inherit;border:1px solid #373c44;padding:.43rem .55rem;border-radius:.18rem;cursor:pointer;text-align:left}
button:hover,button:focus-visible{border-color:#eab76d}button[aria-current=true]{color:#ffe0a5;border-color:#eab76d;background:#30281f}small{color:#a7b0b8;font-variant-numeric:tabular-nums}label{display:block;margin-top:.65rem}
@media(max-width:820px){body{padding:.8rem}main{grid-template-columns:1fr;gap:.8rem}}</style>
<h1>Night Orchard IV</h1><main><article><video controls playsinline preload="metadata" aria-label="Live Magic performance"></video>
<label><input type="checkbox" checked id="music"> Play with crate audio</label><p id="status" role="status" hidden></p>
<details open><summary>Compare original, 51% mix and full archive for this bank</summary><a id="proofLink"><img id="proof" alt="Four rows of matched Syphon captures at three Archive Mix positions"></a></details></article>
<nav aria-label="Jump to a performance cue">GROUPS</nav></main>
<script>
const video=document.querySelector('video'),music=document.querySelector('#music'),statusLine=document.querySelector('#status');
const silent='Space performance.mp4',sound='../../review/local/edition4/Space performance with music.mp4';
const cues=Array.from(document.querySelectorAll('button[data-at]'));
let resumeAt=0, resumePlaying=false;
function swap(){video.src=music.checked?sound:silent;video.load()}
video.addEventListener('loadedmetadata',()=>{video.currentTime=Math.min(resumeAt,video.duration);if(resumePlaying)video.play().catch(()=>{});resumePlaying=false});
video.addEventListener('error',()=>{statusLine.hidden=false;if(music.checked){music.checked=false;statusLine.textContent='The music copy is available on the rehearsal Mac. Playing the silent Syphon recording.';swap()}else{statusLine.textContent='The Syphon recording could not be loaded.'}});
music.onchange=()=>{statusLine.hidden=true;resumeAt=video.currentTime;resumePlaying=!video.paused;swap()};
for(const cue of cues)cue.onclick=()=>{resumeAt=Number(cue.dataset.at);if(video.readyState){video.currentTime=resumeAt;video.play().catch(()=>{})}else{resumePlaying=true}};
function mark(){let current=cues[0];for(const cue of cues)if(Number(cue.dataset.at)<=video.currentTime+.02)current=cue;for(const cue of cues)cue.setAttribute('aria-current',String(cue===current));
const proof=document.querySelector('#proof');if(proof.dataset.bank!==current.dataset.bank){proof.dataset.bank=current.dataset.bank;const url='Archive '+current.dataset.bank+'.jpg';proof.src=url;document.querySelector('#proofLink').href=url}}
video.addEventListener('timeupdate',mark);video.addEventListener('seeked',mark);mark();swap();
</script></html>"""
    (out / "index.html").write_text(content.replace("GROUPS", "".join(groups)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=EDITION4 / "review")
    p.add_argument("--bank", choices=[bank for bank, _ in BANKS[:-1]])
    p.add_argument("--movie", type=Path)
    p.add_argument("--seconds-per-cue", type=float, default=7)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.movie:
        live_frames(args.movie, args.out, args.seconds_per_cue)
        return
    with OffscreenRenderer(accelerated=True) as gpu:
        for bank, scenes in BANKS[:-1]:
            if args.bank is None or args.bank == bank:
                report = render_bank(gpu, args.out, bank, scenes)
                (args.out / (bank + ".json")).write_text(json.dumps(report, indent=2) + "\n")
                print(bank, {k: [v["A_to_B"], v["audio"], v["structure"]] for k,v in report.items()}, flush=True)


if __name__ == "__main__":
    main()
