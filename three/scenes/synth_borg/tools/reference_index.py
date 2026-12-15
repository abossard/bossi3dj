"""Write project/references/proof/INDEX.md: one row for each file of the three reference sources.

    .venv/bin/python three/scenes/synth_borg/tools/reference_index.py
"""
import json
import pathlib
import re

from PIL import Image

import reference_stats as stats

OUT = stats.HERE / "project" / "references" / "proof" / "INDEX.md"
MOOD, CITY, ARTIFACTS = stats.MOOD, stats.CITY, stats.ARTIFACTS
LOCAL = json.loads(stats.LOCAL.read_text())
NOT_CLEARED = "not cleared; rights stay with the rights holder; local study only"
PAGES = {"city": "https://www.starwars.com/news/star-wars-inside-intel-coruscant",
         "history": "https://www.starwars.com/coruscant-history-gallery",
         "production": "https://image-engine.com/case-studies/mandalorian-s3/",
         "tang": "https://starwarsconceptart.substack.com/p/entering-the-trenches-of-coruscant"}


def size(path):
    try:
        with Image.open(path) as image:
            return f"{image.width}x{image.height}"
    except OSError:
        return "-"


def camera(path):
    try:
        with Image.open(path) as image:
            exif = image.getexif()
            return " ".join(str(v) for v in (exif.get(271), exif.get(272)) if v)
    except OSError:
        return ""


def camera_from_text(text):
    found = re.search(r"with an? (.+?) digital camera using a focal length of (\d+) millimeters", text)
    return f"{found[1]}, focal length {found[2]} mm (from the author text of the source)" if found else ""


def cell(text):
    return str(text).replace("|", "/").replace("\n", " ")


def local(folder, name):
    row = LOCAL[folder].get(name, {})
    note = f" ; {row['note']}" if row.get("note") else ""
    if row.get("mark"):
        note += f" ; user {row['mark']} {row['board_id']} (project/moodboard/direction-1.md)"
    if row.get("eye"):
        note += f" ; eye check {row['eye']}"
    return row.get("kind", "-"), row.get("band", "-"), note


def rows():
    for path in sorted(MOOD.iterdir()):
        kind, band, note = local("mood", path.name)
        yield path.name, "mood folder (downloaded by the user 2026-12-14, page unknown)", "unknown, " + NOT_CLEARED, kind, band, f"{size(path)} {camera(path)}{note}".strip()
    lists = {name: (CITY / f"{name}.list").read_text().split("\n") for name in PAGES}
    for path in sorted(CITY.iterdir()):
        name = path.name
        kind = name.split("-")[0].split(".")[0]
        match = re.fullmatch(r"(city|history|production|tang)-(\d+)\.pic", name)
        if match:
            source = f"{PAGES[kind]} ; picture URL not recorded"
            if name == "city-02.pic":
                source = f"{PAGES[kind]} ; picture URL {lists[kind][2]} (og:image of the page, same size 1536x864)"
            sort, band, note = local("city-references", name)
            yield name, source, NOT_CLEARED, sort, band, f"{size(path)} {camera(path)}{note}".strip()
        elif name.endswith(".html"):
            yield name, f"{PAGES[kind]} (saved page)", NOT_CLEARED, "-", "-", "-"
        elif name.endswith(".list"):
            yield name, f"picture URLs found in {kind}.html", "-", "-", "-", "-"
        elif name == "section.jpg":
            sort, band, note = local("city-references", name)
            yield name, "unknown (city section picture; no source recorded)", "unknown", sort, band, f"{size(path)}{note}"
        else:
            yield name, "pixel statistics (mean, spread, near-black, hue counts) of the 36 .pic files, from an earlier session; no entry for section.jpg", "-", "-", "-", "-"
    for name in sorted(LOCAL["blender"]):
        kind, band, note = local("blender", name)
        yield f"specimen/artifacts/{name}", "old Blender city, frame of item specimen", "own render", kind, band, f"{size(stats.BLENDER / name)}{note}"
    for source in sorted(ARTIFACTS.glob("*/SOURCE.json")):
        for r in json.loads(source.read_text()):
            cam = ", ".join(f"{k} {v}" for k, v in r["camera"].items()) or camera_from_text(r["author"]) or "none in the source"
            picture = f" ; picture {r['picture']}" if r.get("picture") else ""
            picture += f" ; user target {r['board_id']} (project/moodboard/direction-1.md)" if r.get("mark") else ""
            yield (f"{source.parent.name}/{r['saved']}", f"{r['page']}{picture} ; {r['author'] if r.get('kind') else 'author ' + r['author']}",
                   f"{r['licence']} {r['licence_url']}".strip(), r.get("kind", "photograph"), r["band"],
                   f"original {r['original_size'][0]}x{r['original_size'][1]}; {cam}")
        writer = "tools/reference_film_fetch.py from the film still pages" if source.parent.name.startswith("film-") else "tools/reference_fetch.py from the Commons API"
        yield f"{source.parent.name}/SOURCE.json", f"written by {writer}", "-", "-", "-", "-"


lines = ["# Reference index", "",
         "One row for each file of the mood folder, `studio/local/synth-borg/city-references` and `project/references/artifacts`.",
         "Kind: photograph, film picture (film still or concept art), or other (fan art, drawing, unknown origin; in no band). Kind and band of the mood folder and city-references files come from `project/references/local_pictures.json`.",
         "Height band `none`: no camera height is clear, or the picture is a duplicate or not a city view.",
         "User target: the user marked the picture as a target on the mood board (`project/moodboard/direction-1.md`); its band is the band of the mark, and it is the first reference of its band.",
         "Camera data: size in pixels, then the camera of the file when it has one. For the photographs it is the EXIF data that the Commons API gives (size is that of the original).", "",
         "| File | Source | Licence | Kind | Height band | Camera data |", "|---|---|---|---|---|---|"]
table = ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows()]
OUT.write_text("\n".join(lines + table) + "\n")
print(f"{len(table)} rows -> {OUT}")
