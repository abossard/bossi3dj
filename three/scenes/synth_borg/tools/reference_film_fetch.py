"""Film pictures of the two themes (Coruscant at night, the Blade Runner city) for project/references.

    .venv/bin/python three/scenes/synth_borg/tools/reference_film_fetch.py pool [SERIES...]   screening thumbnails into artifacts/film-pool/<series>/
    .venv/bin/python three/scenes/synth_borg/tools/reference_film_fetch.py get SERIES:FRAME...  originals for the eye rounds into artifacts/film-candidates/
    .venv/bin/python three/scenes/synth_borg/tools/reference_film_fetch.py fetch   chosen originals and SOURCE.json into artifacts/film-<theme>/

Rights are not cleared: the pictures stay in artifacts/ (ignored by Git), for local study only.
It skips files that exist and waits 0.2 s between downloads. User-Agent reference-collector/1.0.
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

ARTIFACTS = pathlib.Path(__file__).resolve().parents[1] / "project" / "references" / "artifacts"
LICENCE = "rights not cleared, local study only"
CAPS = "https://imgs.screencaps.us"
MUSINGS = "https://screenmusings.org/movie/blu-ray"
GRAB = "https://film-grab.com/wp-content/uploads/photo-gallery/{}"
# series: theme, page, rights holder, original URL of frame n, screening sample (first, last, step)
SERIES = {
    "sith": ("coruscant", "https://starwarsscreencaps.com/star-wars-episode-iii-revenge-of-the-sith-2005/", "Lucasfilm Ltd.",
             CAPS + "/200/5-starwars3/full/starwars3-movie-screencaps.com-{}.jpg", (1, 15000, 25)),
    "clones": ("coruscant", "https://starwarsscreencaps.com/star-wars-episode-ii-attack-of-the-clones-2002/", "Lucasfilm Ltd.",
               CAPS + "/200/2-starwars2/full/starwars2-movie-screencaps.com-{}.jpg", (1, 14000, 25)),
    "menace": ("coruscant", "https://starwarsscreencaps.com/star-wars-episode-i-the-phantom-menace-1999/", "Lucasfilm Ltd.",
               CAPS + "/199/9-starwars1/full/starwars1-movie-screencaps.com-{}.jpg", (1, 16000, 40)),
    "andor-s01e04": ("coruscant", "https://starwarsscreencaps.com/andor-s01e04-aldhani-4k/", "Lucasfilm Ltd.",
                     CAPS + "/sw/andor/andor-s01e04/full/andor-s01e04-starwarsscreencaps.com-{}.jpg", (1, 4800, 40)),
    "andor-s01e07": ("coruscant", "https://starwarsscreencaps.com/andor-s01e07-announcement-4k/", "Lucasfilm Ltd.",
                     CAPS + "/sw/andor/andor-s01e07/full/andor-s01e07-starwarsscreencaps.com-{}.jpg", (1, 5350, 40)),
    "musings-blade-runner": ("blade-runner", "https://screenmusings.org/movie/blu-ray/Blade-Runner/",
                     "The Blade Runner Partnership, Warner Bros.", MUSINGS + "/Blade-Runner/images/Blade-Runner-{:03d}.jpg", (1, 182, 1)),
    "musings-2049": ("blade-runner", "https://screenmusings.org/movie/blu-ray/Blade-Runner-2049/",
                          "Alcon Entertainment, Columbia Pictures, Warner Bros.",
                          MUSINGS + "/Blade-Runner-2049/images/Blade-Runner-2049-{:04d}.jpg", (1, 1766, 2)),
    # film-grab galleries: a frame is the file name; no screening sample
    "grab-blade-runner": ("blade-runner", "https://film-grab.com/2010/06/23/blade-runner/",
                          "The Blade Runner Partnership, Warner Bros.", GRAB, None),
    "grab-2049": ("blade-runner", "https://film-grab.com/2019/05/24/blade-runner-2049/",
                  "Alcon Entertainment, Columbia Pictures, Warner Bros.", GRAB, None),
    "grab-clones": ("coruscant", "https://film-grab.com/2020/07/06/star-wars-episode-ii-attack-of-the-clones/", "Lucasfilm Ltd.", GRAB, None),
}
# the user's target marks on the mood board (project/moodboard/direction-1.md, 2026-12-15): counted in their band without an eye check
MARKED = {
    "coruscant": [("grab-clones", "Star_Wars_Attack_of_the_Clones_008.jpg", "high flight", "film-04"),
                  ("grab-clones", "Star_Wars_Attack_of_the_Clones_009.jpg", "street", "film-05")],
    "blade-runner": [("grab-blade-runner", "01 (155).jpg", "high flight", "film-01"),
                     ("grab-2049", "bladerunner009.jpg", "street", "film-02"),
                     ("grab-2049", "bladerunner014.jpg", "street", "film-03")],
}
# film-<theme> folder: (series, frame, band). Each passed the frozen rubric artifacts/screening-13/rubric.md in two rounds in sequence
# (rounds 13 and 14, sheets in artifacts/screening-13).
CHOSEN = {
    "coruscant": [("andor-s01e04", 521, "orbit"),
                  ("menace", 10961, "high flight"), ("sith", 9301, "high flight"),
                  ("menace", 4641, "roof height"), ("sith", 3326, "roof height"), ("sith", 10551, "roof height"),
                  ("clones", 1226, "roof height"), ("clones", 1651, "roof height")],
    "blade-runner": [("musings-blade-runner", 1, "high flight"), ("musings-blade-runner", 2, "high flight"),
                     ("musings-blade-runner", 17, "high flight"), ("musings-2049", 651, "high flight"),
                     ("musings-2049", 223, "roof height"), ("musings-blade-runner", 166, "roof height"),
                     ("musings-blade-runner", 167, "roof height"),
                     ("musings-blade-runner", 40, "street"), ("musings-blade-runner", 42, "street"),
                     ("musings-blade-runner", 52, "street"), ("musings-blade-runner", 53, "street"), ("musings-2049", 469, "street")],
}


def get(url, path):
    if path.exists() and path.stat().st_size:
        return True
    for wait in (5, 20, 60):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "reference-collector/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                path.write_bytes(response.read())
            time.sleep(0.2)
            return True
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return False
            time.sleep(wait)
    return False


def pool(*names):
    """Screening copies, 320 px wide (the resize service of the caps site answers 429, so originals are scaled here)."""
    for name in names or [n for n in SERIES if SERIES[n][4]]:
        _, _, _, pattern, (first, last, step) = SERIES[name]
        folder = ARTIFACTS / "film-pool" / name
        folder.mkdir(parents=True, exist_ok=True)
        for n in range(first, last + 1, step):
            path = folder / f"{n:05d}.jpg"
            if path.exists():
                continue
            if not get(pattern.format(n), path):
                break
            with Image.open(path) as image:
                image.convert("RGB").resize((320, round(image.height * 320 / image.width)), Image.LANCZOS).save(path, quality=90)


def candidates(*items):
    folder = ARTIFACTS / "film-candidates"
    folder.mkdir(parents=True, exist_ok=True)
    for item in items:
        name, frame = item.split(":")
        if not get(SERIES[name][3].format(int(frame)), folder / f"{name}-{int(frame):05d}.jpg"):
            sys.exit(f"missing {item}")
        print(folder / f"{name}-{int(frame):05d}.jpg")


def fetch():
    for theme in CHOSEN:
        folder = ARTIFACTS / f"film-{theme}"
        folder.mkdir(parents=True, exist_ok=True)
        rows = []
        for name, frame, band, *mark in MARKED[theme] + CHOSEN[theme]:
            _, page, holder, pattern, _ = SERIES[name]
            url = pattern.format(urllib.parse.quote(frame) if isinstance(frame, str) else frame)
            saved = f"{name}-{frame.replace(' ', '_').replace('(', '').replace(')', '')}" if isinstance(frame, str) else f"{name}-{frame:05d}.jpg"
            if not get(url, folder / saved):
                sys.exit(f"missing {name} {frame}")
            with Image.open(folder / saved) as image:
                size = [image.width, image.height]
            check = {"mark": "target", "board_id": mark[0]} if mark else {"night": "DARK_NIGHT", "eye": "pass"}
            rows.append({"saved": saved, "page": page, "picture": url, "author": f"rights holder {holder}",
                         "licence": LICENCE, "licence_url": "", "kind": "film picture", "band": band, **check, "camera": {},
                         "original_size": size})
        (folder / "SOURCE.json").write_text(json.dumps(rows, indent=1) + "\n")
        print(f"{len(rows)} pictures -> {folder}")


if __name__ == "__main__":
    {"pool": pool, "get": candidates, "fetch": fetch}[sys.argv[1]](*sys.argv[2:])
