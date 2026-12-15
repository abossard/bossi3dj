"""Reproduce like-for-like stills for the six Night Orchard finish studies."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

from orchard_art_review import OffscreenRenderer, measure
from orchard_cinema_review import strict
from orchard_instrument_atlas import difference, fixtures, production_render_hash
from orchard_revision_review import sheet
from isf_studio import source_metadata

ROOT = Path(__file__).resolve().parents[1]
EDITION = ROOT / "magic/showcase/edition5"
OUT = EDITION / "review/fidelity"
BASELINE = "517afd6"
TAKE = EDITION / "review/instrument"
LISTENING = EDITION.parent / "review/local/edition5"
FILMED_CUES = (
    "Reef Engine", "Spore Fleet", "Gravity Loom", "Clockwork Eclipse", "Disco Jungle", "Dark Buildup",
)
SHADERS = (
    "HeliconiaCut", "QuarryHall", "ReefEngine", "SporeFleet", "GravityLoom", "ClockworkEclipse",
)
FIXTURES = (
    ("a", "Face A"),
    ("b", "Face B quiet"),
    ("b_hit", "Face B on the hit"),
    ("b_later", "Face B at +1.8 s"),
)


def record_label(path):
    """Draw the original record's printed paper core."""
    size = 768
    image = Image.new("RGB", (size, size), (45, 53, 58))
    draw = ImageDraw.Draw(image)
    draw.ellipse((30, 30, 738, 738), fill=(69, 48, 50), outline=(216, 198, 145), width=9)
    draw.ellipse((58, 58, 710, 710), outline=(118, 112, 93), width=3)
    draw.ellipse((105, 105, 663, 663), fill=(165, 150, 112))
    draw.ellipse((113, 113, 655, 655), fill=(220, 208, 168))
    draw.polygon([(154, 178), (257, 178), (390, 627), (325, 627)], fill=(170, 83, 61))
    draw.polygon([(232, 150), (260, 145), (436, 618), (419, 628)], fill=(193, 119, 77))
    draw.arc((153, 153, 615, 615), 12, 203, fill=(111, 80, 59), width=4)
    draw.arc((153, 153, 615, 615), 223, 311, fill=(111, 80, 59), width=4)
    # Broad marks survive projection. Small printing gives wide/near different reads.
    fonts = Path("/System/Library/Fonts/Supplemental")
    name = ImageFont.truetype(str(fonts / "DIN Condensed Bold.ttf"), 95)
    details = ImageFont.truetype(str(fonts / "Courier New Bold.ttf"), 34)
    draw.rounded_rectangle((189, 244, 578, 344), radius=4, fill=(216, 205, 169))
    draw.text((384, 308), "ORCHARD", font=name, fill=(30, 35, 39), anchor="mm")
    draw.text((386, 493), "A / 33 RPM", font=details, fill=(49, 53, 51), anchor="mm")
    draw.text((386, 545), "NO 005", font=details, fill=(49, 53, 51), anchor="mm")
    draw.ellipse((352, 352, 416, 416), outline=(155, 112, 73), width=4)
    draw.polygon([(372, 48), (399, 48), (385, 138)], fill=(236, 221, 174))
    image.save(path, optimize=True)


def restore_asset(source, directory):
    relative = source.relative_to(ROOT)
    path = directory / relative.name
    with path.open("wb") as target:
        subprocess.run(["git", "show", f"{BASELINE}:{relative}"], cwd=ROOT, stdout=target, check=True)
    return path


def review(stems, out, candidates):
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    with tempfile.TemporaryDirectory(prefix="orchard-fidelity-") as folder, OffscreenRenderer(accelerated=True) as gpu:
        previous = Path(folder)
        for stem in stems:
            new = candidates / f"{stem}Lens.fs"
            old = restore_asset(EDITION / "optics" / new.name, previous)
            strict([new])
            _, _, header = source_metadata(new)
            inputs = fixtures(header)
            inputs["b"] = {**inputs["quiet"], "opposite": 1.0}
            inputs["b_hit"] = {**inputs["hit"], "opposite": 1.0}
            if "width" in inputs["b"]:
                inputs["b_hit"]["width"] = inputs["b"]["width"]
            inputs["b_later"] = {**inputs["later"], "opposite": 1.0}
            modes = dict(FIXTURES)
            if stem == "HeliconiaCut":
                inputs["b_cold"] = {**inputs["b"], "shape": 0.92}
                modes["b_cold"] = "Cold light"
                for t in (7.25, 7.70, 8.15, 8.60, 9.05):
                    key = f"rotation {t:.2f}"
                    inputs[key] = {**inputs["b"], "motionClock": t}
                    modes[key] = f"Record · {t:.2f} s"
            states = [inputs[key] for key in modes]
            old_frames, new_frames = [gpu.render(p, states, size=(480, 270)) for p in (old, new)]
            rows = []
            for label, images in (("Previous", old_frames), ("Revised", new_frames)):
                rows.append([(im, f"{label} · {name}") for im, name in zip(images, modes.values())][:4])
            sheet(out / f"{stem}.jpg", rows)
            if stem == "HeliconiaCut":
                sheet(out / "Record rotation.jpg", [
                    [(im, title) for im, title in zip(new_frames[5:], list(modes.values())[5:])],
                ])
                sheet(out / "Record lighting.jpg", [[
                    (new_frames[1], "Warm light"), (new_frames[4], "Cold light"),
                ]])
            repeated = gpu.render(new, [inputs["a"], inputs["b"]], size=(480, 270))
            report[stem] = {
                "before_after": {key: difference(a, b) for key, a, b in zip(modes, old_frames, new_frames)},
                "repeat": {key: difference(a, b) for key, a, b in zip(("a", "b"), new_frames, repeated)},
                "picture": {key: measure(im) for key, im in zip(modes, new_frames)},
                "b_musical_delta": difference(new_frames[1], new_frames[2]),
                "b_clock_delta": difference(new_frames[1], new_frames[3]),
            }
            if stem == "HeliconiaCut":
                standard = fixtures(header)
                repeated_wipes = []
                for _ in range(5):
                    poses = dict(zip(standard, gpu.render(new, list(standard.values()), size=(480, 270))))
                    repeated_wipes.append(difference(poses["quiet"], poses["repeat"]))
                report[stem]["held_wipe_repeats"] = repeated_wipes
                if any(pose["max"] for pose in repeated_wipes):
                    raise ValueError("The held foliage-to-record wipe changed at fixed inputs")
            print(stem, report[stem]["before_after"], flush=True)
        (out / "finish.json").write_text(json.dumps({"baseline": BASELINE, "renderer": gpu.renderer_name,
                                                     "scenes": report}, indent=2) + "\n")


def paired_performance(out):
    """Put both recorded Magic revisions on the same six musical excerpts."""
    out.mkdir(parents=True, exist_ok=True)
    LISTENING.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="orchard-fidelity-video-") as folder:
        folder = Path(folder)
        movie = "Play the seven banks.mp4"
        old = restore_asset(TAKE / movie, folder)
        old_score = json.loads(restore_asset(TAKE / "performance.json", folder).read_text())
        new_score = json.loads((TAKE / "performance.json").read_text())
        if new_score["failures"] or not all(new_score["capture_checks"].values()):
            raise ValueError("The current seven-bank take has outstanding capture or cue checks")
        project = EDITION / "Night Orchard V MIDImix Audio Bridge.magic"
        if new_score.get("render_sha256") != production_render_hash(project):
            raise ValueError("The new take must match the current routed shaders and textures")
        after = LISTENING / "Play the seven banks with music.mp4"
        current_clip = TAKE / movie
        from orchard_dune_long_take import encoded_video_hash

        if encoded_video_hash(after) != encoded_video_hash(current_clip):
            raise ValueError("The comparison needs the listening copy of the current take")
        old_delay = old_score["audio_minus_video"]
        new_delay = new_score["audio_minus_video"]
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf", 23)
        cut_length = int(new_score["seconds_per_scene"])
        concat = folder / "sequence.txt"
        names = []
        receipts = []
        for i, title in enumerate(FILMED_CUES):
            a = old_score["cues"][title]["begin_sec"]
            b = new_score["cues"][title]["begin_sec"]
            old_in = a + old_delay
            new_in = b + new_delay
            clip = folder / f"cue-{i}.mp4"
            graphic = folder / f"label-{i}.png"
            captions = Image.new("RGBA", (1536, 432))
            pen = ImageDraw.Draw(captions)
            for x, name in ((17, "Previous"), (785, f"Revised · {title}")):
                advance = round(pen.textlength(name, font=font))
                pen.rounded_rectangle((x-6, 10, x+advance+6, 43), radius=3, fill=(0, 0, 0, 179))
                pen.text((x, 15), name, font=font, fill=(255, 255, 255, 255))
            captions.save(graphic)
            filter_graph = (
                "[0:v]fps=24,scale=768:432,setsar=1[left];"
                "[1:v]fps=24,scale=768:432,setsar=1[right];"
                "[left][right]hstack=inputs=2[picture];[picture][2:v]overlay=eof_action=repeat[v]"
            )
            subprocess.run([
                "ffmpeg", "-v", "error", "-y", "-ss", f"{old_in:.5f}", "-i", str(old),
                "-ss", f"{new_in:.5f}", "-i", str(after), "-i", str(graphic), "-filter_complex", filter_graph,
                "-map", "[v]", "-map", "1:a:0", "-t", str(cut_length), "-c:v", "libx264",
                "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "fast", "-c:a", "aac",
                "-b:a", "256k", str(clip),
            ], check=True)
            names.append(f"file '{clip.name}'")
            receipts.append(dict(cue=title, clip_sec=i*cut_length,
                                 previous_source_read_sec=round(old_in, 5),
                                 revised_source_read_sec=round(new_in, 5)))
        concat.write_text("\n".join(names) + "\n")
        result = LISTENING / "Six scenes with Goliath.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", str(concat), "-c", "copy", "-movflags", "+faststart", str(result)], check=True)
        (out / "film.json").write_text(json.dumps(dict(music="Goliath", baseline=BASELINE,
            render_sha256=new_score["render_sha256"], cues=receipts), indent=2) + "\n")
        print(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=SHADERS, nargs="+", default=SHADERS)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--optics", type=Path, default=EDITION / "optics")
    parser.add_argument("--label", action="store_true")
    parser.add_argument("--performance", action="store_true")
    args = parser.parse_args()
    if args.label:
        record_label(EDITION / "shaders/NightOrchardLabel.png")
        return
    if args.performance:
        paired_performance(args.out)
        return
    review(args.only, args.out, args.optics)


if __name__ == "__main__":
    main()
