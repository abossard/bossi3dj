"""Export a standalone, silent GitHub Pages build of the Night Orchard VI handbook."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import takewhile
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
from urllib.parse import unquote

import orchard_handbook as handbook
from orchard_handbook_page import render
from orchard_handbook_scenes import read, video_info

ARCHIVE = handbook.DEFAULT.parents[1] / "edition4" / "archive"
PUBLIC_ARCHIVE = {
    "twin-suns": "TwinSuns",
    "trench-run": "TrenchRun",
    "hyperdrive": "Hyperdrive",
    "ring-shepherd": "RingShepherd",
    "singularity": "Singularity",
}
ARCHIVE_CONTROLS = {"InkLift", "ArchiveMix"}
LOCAL_ONLY = "Play this excerpt in the local handbook."

SETUP = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Night Orchard VI setup</title>
<style>
:root{color-scheme:dark}body{background:#0a0b0e;color:#ece9e3;font:1.05rem/1.6 system-ui;
max-width:44rem;margin:4rem auto;padding:0 1.25rem}a{color:#ffa082}code{font-size:.95em}
</style>
<nav><a href="./">Back to the handbook</a></nav>
<h1>Setup and regeneration</h1>
<p>Open the Night Orchard VI MIDImix Audio Bridge project in Magic Music Visuals.
In Input Sources, choose the physical MIDI Mix on channel 1 and assign the two audio
sources to the left and right channels of your audio feed. The Controls tab lists
each MIDI assignment and the Globals available for MIDI Learn.</p>
<p>In the project checkout, run <code>make venv</code> once to install the Python
dependencies, then <code>make orchard-handbook</code>. Open
<code>magic/showcase/edition6/handbook/index.html</code> for the full local edition.</p>
<p>To rebuild the web edition with FFmpeg available, run
<code>.venv/bin/python tools/orchard_handbook_pages.py --out /path/to/empty-directory</code>.
It uses the saved Magic captures. All web clips are silent. The full local edition
includes the additional archive recordings and any available local listening copies.</p>
<p><a href="https://github.com/abossard/bossi3dj">bossi3dj repository</a></p>
</html>
"""


def omit_media(item):
    for key in ("video", "poster"):
        item.pop(key)
    item["availability"] = LOCAL_ONLY


def archive_credit(scene, item, records, out):
    key = PUBLIC_ARCHIVE.get(scene["id"])
    credit = item["source"][-1]["label"]
    if key is None:
        omit_media(item)
        item["source"] = credit
        return

    record = records[key]
    if record["title"] != item["title"]:
        raise ValueError(f"The archive credit no longer matches {item['title']}")
    notes = [record["title"], record["credit"], record["adaptation"], record["notice"]]
    if record["notice"].startswith("The source shader carries the MIT License"):
        shader = (ARCHIVE / f"{key}Archive.fs").read_text().splitlines()
        start = shader.index("// MIT License")
        license_lines = takewhile(lambda line: line.startswith("//"), shader[start:])
        license_text = "\n".join(line[2:].lstrip() for line in license_lines)
        if "SOFTWARE." not in license_text or "ADDITIONAL ATTRIBUTION REQUIREMENT" not in license_text:
            raise ValueError(f"Incomplete MIT notice for {key}")
        notes.append(license_text)
    elif key != "Hyperdrive" or "full Interstellar shader under CC0 1.0" not in record["notice"]:
        raise ValueError(f"Check the archive license for {key} before publishing")
    path = Path("credits") / f"{scene['id']}.txt"
    (out / path).write_text("\n\n".join(notes) + "\n", encoding="utf-8")
    item["source"][-1] = {"label": credit, "url": path.as_posix()}


def public_catalogue(cache, out):
    data = read(cache / "manifest.json")
    data.pop("project")
    data["guide"] = {"label": "Setup and regeneration", "url": "setup.html"}
    data["edition_note"] = "Silent web edition · additional archive recordings in the local handbook"
    (out / "credits").mkdir()
    records = read(ARCHIVE / "space-sources.json")
    for bank in data["banks"]:
        for scene in bank["scenes"]:
            for item in scene["variants"]:
                if item["role"] == "Archive":
                    archive_credit(scene, item, records, out)
    for control in data["controls"]:
        if isinstance(control["source"], dict):
            control["source"] = control["source"]["label"]
        if control["id"] in ARCHIVE_CONTROLS:
            for item in control["states"]:
                omit_media(item)
    return data


def copy_media(data, cache, out):
    entries = [item for group in data["banks"] for scene in group["scenes"] for item in scene["variants"]]
    entries.extend(item for control in data["controls"] for item in control["states"])
    paths = {Path(unquote(item[k])) for item in entries for k in ("video", "poster") if k in item}
    videos = {path for path in paths if path.suffix == ".mp4"}

    def check_video(path):
        streams = video_info(cache / path)
        if len(streams) != 1 or streams[0]["codec_type"] != "video":
            raise ValueError(f"Non-silent or invalid Pages clip: {path}")

    for path in paths:
        if len(path.parts) != 2 or path.parts[0] not in {"scenes", "controls"}:
            raise ValueError(f"Invalid Pages media path: {path}")
    with ThreadPoolExecutor(max_workers=4) as executor:
        tuple(executor.map(check_video, sorted(videos)))
    for folder in ("scenes", "controls"):
        (out / folder).mkdir()
    for path in sorted(paths):
        shutil.copyfile(cache / path, out / path)
    print(f"Exported {len(videos)} silent videos and {len(paths) - len(videos)} posters.")


def export(out, force):
    out = out.resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("Choose a new or empty output directory for the public site.")
    cache = handbook.DEFAULT / "pages-cache"
    if out == cache or out.is_relative_to(cache):
        raise ValueError("Choose an output directory outside the silent capture cache.")
    handbook.build(SimpleNamespace(out=cache, force=force, silent=True, recapture=False, recapture_scenes=False))
    out.mkdir(parents=True, exist_ok=True)
    data = public_catalogue(cache, out)
    copy_media(data, cache, out)
    (out / "setup.html").write_text(SETUP, encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "index.html").write_text(render(data), encoding="utf-8")
    (out / ".nojekyll").touch()
    print(out / "index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New or empty deployment directory.")
    parser.add_argument("--force", action="store_true", help="Re-encode the silent capture cache.")
    args = parser.parse_args()
    export(args.out, args.force)
