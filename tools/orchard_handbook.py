"""Generate the offline Night Orchard VI performance handbook and all embedded excerpts."""

import argparse
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from urllib.parse import unquote

import orchard_handbook_capture as capture
from orchard_handbook_controls import inventory
from orchard_handbook_page import render
import orchard_handbook_scenes as scenes
from orchard_instrument_atlas import production_render_hash, relative_link

DEFAULT = capture.PRODUCTION.parent / "handbook"


def write_text(path, value):
    if path.is_file() and path.read_text() == value:
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        file.write(value)
    Path(file.name).replace(path)


def timing_note(result):
    begin = result["reference"]["median"]
    end = result["effect"]["median"]
    if begin is None or end is None:
        return None
    if result["meter"] == "RateFactor":
        return f"Measured travel multiplier moved from {begin:g}× to {end:g}×."
    if result["meter"] == "BeatSeconds" and begin > 0 and end > 0:
        return f"Measured tempo moved from {60/begin:.0f} to {60/end:.0f} BPM."
    return None


def material_load_is_visible(report):
    row = report["controls"].get("MaterialDepth", {})
    return (row.get("effect", {}).get("maximum") or 0) >= .7


def check_control_tape(info, video, render_hash):
    if info["render_sha256"] != render_hash or scenes.digest(video) != info["video_sha256"]:
        raise ValueError("The control capture no longer matches its project and video. Run with --recapture.")
    return scenes.Movie("Edition VI control demonstration", video, info["video_sha256"],
                        False, info["syphon"]["frames"])


def control_clips(out, banks, render_hash, *, force=False):
    report = scenes.read(capture.RECEIPT)
    specs = {demo.name: demo for demo in capture.demos()}
    movie = check_control_tape(report, capture.TAKE, render_hash)
    if report["controls"].keys() != specs.keys():
        raise ValueError("The recorded control list is incomplete. Run with --recapture.")
    cases = {name: (item, movie, capture.RECEIPT) for name, item in report["controls"].items()}
    if not material_load_is_visible(report):
        retake = scenes.read(capture.RETAKE_RECEIPT)
        retake_movie = check_control_tape(retake, capture.RETAKE, render_hash)
        if not material_load_is_visible(retake):
            raise ValueError("Material Depth was recorded without a successful loaded gesture.")
        cases["MaterialDepth"] = (retake["controls"]["MaterialDepth"], retake_movie, capture.RETAKE_RECEIPT)
    slides, cuts = [], []
    for row in inventory():
        name = row["id"]
        measurement = cases.get(name)
        result, selected_movie, receipt = measurement if measurement else (None, None, None)
        if result is not None:
            row["context"] = [row["context"], f"Filmed in {result['scene']}."]
            if name == "AutoDirector":
                row["context"].append("This lesson sends a test drop cue into the phrase detector’s output.")
            if note := timing_note(result):
                row["context"].append(note)
            row["source"] = {"label": "Magic Syphon capture · control readback",
                             "url": relative_link(out, receipt)}
            states = []
            for index, state in enumerate(result["states"]):
                start = round(capture.FPS*state["start"])
                stop = start + round(capture.FPS*state["seconds"])
                poster = start + (stop-start)//2
                if index == 1 and name.startswith("Hit"):
                    poster = min(stop-1, start+round(.34*capture.FPS))
                if not 0 <= start <= poster < stop <= selected_movie.frames:
                    raise ValueError(f"Invalid picture range for {name}")
                cut = scenes.Cut(f"{name} example {index+1}", selected_movie, start, stop, poster,
                                 "", "", name, selected_movie.label)
                cuts.append(cut)
                slug = cut.filename()
                states.append({"label": specs[name].labels[index], "video": f"controls/{slug}.mp4",
                               "poster": f"controls/{slug}.jpg"})
            row["states"] = states
        else:
            subject = next((s for b in banks for s in b["scenes"]
                            if s["title"].replace(" ", "")+"Fader" == name), None)
            if subject is None:
                raise ValueError(f"No capture for {name}")
            example = next(v for v in subject["variants"] if v["role"] == "Main")
            row["states"] = [{"label": "Full Opposite sweep", "video": example["video"],
                              "poster": example["poster"]}]
            row["context"] = [row["context"], "The clip shows the face range shared by this override and strip 2."]
            row["source"] = example["source"]
        slides.append(row)
    rebuilt = scenes.parallel_clips(cuts, out / "controls", force)
    print(f"{len(slides)} controls · {len(cuts)} recorded states · {rebuilt} rebuilt", flush=True)
    return slides


def check_files(data, out):
    links = {data["project"], data["guide"]["url"], *(v[k] for b in data["banks"] for s in b["scenes"]
                                for v in s["variants"] for k in ("video", "poster")),
             *(v[k] for c in data["controls"] for v in c["states"] for k in ("video", "poster"))}
    for item in [*data["controls"], *(v for b in data["banks"] for s in b["scenes"] for v in s["variants"])]:
        sources = item.get("source", [])
        if not isinstance(sources, list):
            sources = [sources]
        links.update(s["url"] for s in sources if isinstance(s, dict) and "url" in s)
    missing = [link for link in links if not (out / unquote(link)).is_file()]
    if missing:
        raise ValueError(f"Missing handbook files: {missing}")
    if len(data["banks"]) != 8 or sum(len(b["scenes"]) for b in data["banks"]) != 32:
        raise ValueError("The handbook must cover all 32 routes")
    if len({c["id"] for c in data["controls"]}) != 88:
        raise ValueError("The handbook must cover all 88 mapped and learnable controls")
    print(f"{len(links)} project, video and poster links verified.", flush=True)


def build(args):
    out = args.out.resolve()
    if args.recapture_scenes:
        folder = Path(__file__).resolve().parent
        for script, options in (
            ("orchard_instrument_rehearsal.py", ()),
            ("orchard_instrument_atlas.py", ("--verify",)),
            ("orchard_show_acceptance.py", ()),
            ("orchard_retro_review.py", ("--live",)),
        ):
            subprocess.run([sys.executable, str(folder / script), *options], check=True)
    if args.recapture:
        subprocess.run([sys.executable, str(Path(capture.__file__))], check=True)
        if not material_load_is_visible(scenes.read(capture.RECEIPT)):
            subprocess.run([sys.executable, str(Path(capture.__file__)), "--only", "MaterialDepth",
                            "--movie", str(capture.RETAKE), "--receipt", str(capture.RETAKE_RECEIPT)], check=True)
    render_hash = production_render_hash(capture.PRODUCTION)
    project = relative_link(out, capture.PRODUCTION)
    banks = scenes.build(out, force=args.force, silent=args.silent)
    controls = control_clips(out, banks, render_hash, force=args.force)
    guide = {"label": "Setup and regeneration", "url": relative_link(out, capture.PRODUCTION.parent / "README.md")}
    data = dict(banks=banks, controls=controls, project=project, guide=guide, revision=render_hash[:12])
    check_files(data, out)
    write_text(out / "manifest.json", json.dumps(data, indent=2, ensure_ascii=False)+"\n")
    write_text(out / "index.html", render(data))
    print(out / "index.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT, help="Generated page and media directory.")
    parser.add_argument("--force", action="store_true", help="Re-encode excerpts from existing verified captures.")
    parser.add_argument("--silent", action="store_true", help="Use the tracked silent films even when a local listening copy exists.")
    parser.add_argument("--recapture", action="store_true",
                        help="Record the control performance again in Magic before generating the page.")
    parser.add_argument("--recapture-scenes", action="store_true",
                        help="Re-record the two scene tours and verify them before generating the page.")
    build(parser.parse_args())


if __name__ == "__main__":
    main()
