"""Render matched lenses and clock-only motion. Compile the exact shipping ISFs under strict desktop GLSL."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

from orchard_art_review import OffscreenRenderer, controls, measure
from isf_studio import shader, source_metadata
from orchard_revision_review import sheet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "magic"))
import night_orchard as show
from orchard_lens import compile_lens


ART = {**show.CINEMA_SCENES, "Bathyal Engine": show.EDITION5 / "shaders/BathyalEngine.fs"}
SIZE = (640, 360)


def strict(paths):
    compiler = shutil.which("glslangValidator")
    if not compiler:
        raise RuntimeError("glslangValidator is needed for the strict GLSL check")
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "scene.frag"
        for path in paths:
            _, _, header = source_metadata(path)
            images = sum(i["TYPE"] == "image" for i in header["INPUTS"])
            source = shader(path, "", expected_images=images)["source"]
            # Desktop 1.30 reserves 'flat'. The older software driver accepts it.
            body = "\n".join(line for line in source.splitlines()
                             if not line.startswith(("#extension", "precision ")))
            target.write_text("#version 130\n"+body)
            run = subprocess.run([compiler, str(target)], capture_output=True, text=True)
            if run.returncode:
                raise ValueError(f"{path.name}\n{run.stdout}{run.stderr}")


def distance(a, b):
    return round(float(np.abs(a.astype(float)-b).mean()), 3)


def mirror_error(wide, neutral):
    # Reconstruct the old master-bus filter on exactly this neutral frame.
    h, w = wide.shape[:2]
    x, y = np.meshgrid((np.arange(w)+.5)/w, (np.arange(h)+.5)/h)
    u, v = (x-.5)*2**1.2+.5, (y-.5)*2**1.2+.5
    def sample(coord, size):
        mirror = 1-np.abs(np.mod(coord, 2)-1)
        return np.clip((mirror*size).astype(int), 0, size-1)
    imitate = neutral[sample(v,h), sample(u,w)]
    outside = (u<0)|(u>1)|(v<0)|(v>1)
    return distance(wide[outside], imitate[outside])


def score_frames(output):
    """Sample the held-camera passages while the real sound and scene clocks run."""
    movie = output/"Cinema performance.mp4"
    info = json.loads((output/"Performance.json").read_text())
    seconds = info["seconds_per_cue"]
    rows = []
    for index, cue in enumerate(info["routed"]):
        row = []
        for fraction in (.12,.18,.24,.32):
            offset = fraction*seconds
            frame = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-ss",
                                            str(index*seconds+offset), "-i", str(movie), "-frames:v", "1",
                                            "-vf", "scale=480:270", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
            row.append((np.frombuffer(frame,np.uint8).reshape(270,480,3), f"{cue['scene']}  /  {offset:.1f} s"))
        rows.append(row)
    sheet(output/"Live motion.jpg",rows)
    # Three larger performance moments for the listening room and chat preview.
    names = ("Destroyer Passage", "Echo Sounding", "Bathyal Engine")
    cover = []
    for name in names:
        idx = next(i for i,cue in enumerate(info["routed"]) if cue["scene"]==name)
        pos = (idx + (.86 if name != "Echo Sounding" else .52))*seconds
        frame = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(pos), "-i", str(movie),
                                        "-frames:v", "1", "-vf", "scale=480:270", "-pix_fmt", "rgb24",
                                        "-f", "rawvideo", "-"])
        cover.append((np.frombuffer(frame, np.uint8).reshape(270,480,3), name))
    sheet(output/"On stage.jpg",[cover])


def travel_comparison(output, previous):
    rows = []
    with Image.open(previous) as before, Image.open(output/"Live motion.jpg") as after:
        for index, name in enumerate(("Destroyer Passage","Echo Sounding","Dune Freight")):
            row = []
            for label, image in (("first",before),("revised",after)):
                for column, seconds in ((0,1.2),(3,3.2)):
                    x,y = 480*column,303*index
                    frame = image.crop((x,y,x+480,y+270))
                    row.append((np.asarray(frame), f"{name}  /  {label} {seconds:.1f}s"))
            rows.append(row)
    sheet(output/"Travel revision.jpg",rows)


def check_player(output):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                                     headless=True, args=["--mute-audio"])
        page = browser.new_page()
        page.goto((output/"index.html").resolve().as_uri(),wait_until="domcontentloaded")
        page.wait_for_function("document.querySelector('video').duration>0")
        page.wait_for_function("document.querySelector('figure img').naturalWidth>0")
        for index, button in enumerate(page.get_by_role("button").all()):
            button.click()
            page.wait_for_function("""i => {
                const v=document.querySelector('video');
                const expected=i*v.duration/5+.6;
                return !v.seeking && !v.paused && v.currentTime>=expected-.15 && v.currentTime<expected+1.5;
            }""",arg=index)
        print("Reference image loaded and all five local video cues played.")
        browser.close()


def run(output):
    output.mkdir(exist_ok=True, parents=True)
    paths = {name: compile_lens(path,show.EDITION5/"optics") for name,path in ART.items()}
    all_shaders = sorted((show.EDITION5/"optics").glob("*.fs"))
    for name in ("PracticalBloom", "CinemaFocus", "SpectralGlass", "ComparisonPair"):
        all_shaders.append(show.EDITION5/"shaders"/(name+".fs"))
    all_shaders.extend([show.EDITION4/"shaders/ArchivePrint.fs", show.EDITION2/"shaders/OrchardStage.fs"])
    strict(all_shaders)
    lenses, movement, result = [], [], {}
    with OffscreenRenderer(accelerated=True) as gpu:
        for name,path in paths.items():
            start = dict(controls(8.0,.14), structure=.48, instrumentMix=0)
            silent = {**start, **dict.fromkeys(("bass","kick","snare","hats","energy","width"),0.0)}
            scenarios = [dict(start,lensZoom=z) for z in (0,.5,.8)]
            scenarios += [silent, dict(silent,motionClock=10.2),dict(start,opposite=.91,instrumentMix=.90)]
            frames = gpu.render(path, scenarios, size=SIZE, finish=show.EDITION5/"shaders/PracticalBloom.fs")
            lenses.append([(f,name+"  /  "+label) for f,label in zip(frames,("wide","neutral","close"))])
            movement.append([(f,name+"  /  "+label) for f,label in zip(frames[3:],("quiet","quiet +2.2 s","survey"))])
            result[name]={"wide":measure(frames[0]),"outside_vs_old_mirrored_zoom_rgb":mirror_error(*frames[:2]),
                          "silent_2s_motion_rgb":distance(frames[3],frames[4]),
                          "audio_response_rgb":distance(frames[1],frames[3]),
                          "survey_change_rgb":distance(frames[1],frames[5])}
            print(name, result[name],flush=True)
    sheet(output/"Lens comparison.jpg", lenses)
    sheet(output/"Motion and light.jpg", movement)
    (output/"Lens and motion.json").write_text(json.dumps({"size":SIZE,"strict_shaders":len(all_shaders),
          "renderer":gpu.renderer_name,"scenes":result},indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=show.EDITION5/"review")
    parser.add_argument("--live", action="store_true", help="extract motion and highlights from the measured rehearsal")
    parser.add_argument("--compare-first-pass", type=Path, help="compare the first and final ten-second live motion sheets")
    parser.add_argument("--check-player", action="store_true", help="check the reference and five review cues in Chrome")
    args = parser.parse_args()
    if args.check_player:
        check_player(args.out)
    elif args.compare_first_pass:
        travel_comparison(args.out,args.compare_first_pass)
    elif args.live:
        score_frames(args.out)
    else:
        run(args.out)
