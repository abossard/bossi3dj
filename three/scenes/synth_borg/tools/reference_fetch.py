"""Download the night photographs of the four height bands from Wikimedia Commons.

    .venv/bin/python three/scenes/synth_borg/tools/reference_fetch.py

For each file the script reads source page, author, licence and camera data from the Commons API and saves the picture (the Commons thumbnail size for 2560 px: 2560 or 3840 px wide)
under project/references/artifacts/<source>/, next to a SOURCE.json with those facts. A file that exists is not fetched again.
"""
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1] / "project" / "references" / "artifacts"
API = "https://commons.wikimedia.org/w/api.php"
AGENT = "reference-collector/1.0"
CAMERA = ("Make", "Model", "ExposureTime", "FNumber", "ISOSpeedRatings", "PhotographicSensitivity", "FocalLength", "DateTimeOriginal")

SOURCES = {
    "commons-iss-night": ("orbit", [
        "ISS-30 City lights of Dubai, United Arab Emirates.jpg",
        "ISS-53 New York City, Night Lights.jpg",
        "ISS-67 City lights of Curitiba, Brazil.jpg",
        "ISS-67 City lights of Rio De Janeiro, Brazil.jpg",
        "Windy City of Lights (153622).jpg",
    ]),
    "commons-aerial-night": ("high flight", [
        "Drone shot of Akihabara Station at night.jpg",
        "Drone shot of Kanda River at night, facing east.jpg",
        "Tokyo Dome night.jpg",
        "Aerial view of Tokyo at night; 2017 (1).jpg",
        "Roppongi aerial at night.jpg",
        "Shinjuku station - aerial night.jpg",
    ]),
    "commons-rooftop-night": ("roof height", [
        "Marina City rooftop view (14103615149).jpg",
        "West Jordan viewed from West Kowloon Station at night.jpg",
        "Xiqu Centre viewed from West Kowloon Station at night.jpg",
        "SanLiTun 三里屯 at night from Migas rooftop - panoramio.jpg",
    ]),
    "commons-street-night": ("street", [
        "Kabukicho red gate and colorful neon street signs at night 01.jpg",
        "Yasukuni-dori Avenue at night with taxis and colorful neon street signs, Shinjuku, Tokyo, Japan.jpg",
        "Dotonbori, Osaka, at night, November 2016.jpg",
        "Colorful neon street signs in Kabukichō, Shinjuku, Tokyo.jpg",
        "Myeong-dong street by night.JPG",
        "Namdaemun-ro and Aloft Seoul Myeongdong by night.jpg",
    ]),
}


def get(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
                return r.read()
        except Exception as e:
            print(f"  retry {i + 1}: {e}", file=sys.stderr)
            time.sleep(5 * (i + 1))
    raise RuntimeError(url)


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def info(title):
    query = urllib.parse.urlencode({"action": "query", "format": "json", "titles": "File:" + title, "prop": "imageinfo",
                                    "iiprop": "url|size|extmetadata|metadata", "iiurlwidth": 2560})
    page = next(iter(json.loads(get(f"{API}?{query}"))["query"]["pages"].values()))
    ii = page["imageinfo"][0]
    meta = ii["extmetadata"]
    exif = {m["name"]: m["value"] for m in ii.get("metadata") or [] if m["name"] in CAMERA}
    return {
        "file": title,
        "page": ii["descriptionurl"],
        "download": ii.get("thumburl") or ii["url"],
        "original_size": [ii["width"], ii["height"]],
        "author": plain(meta.get("Artist", {}).get("value")),
        "licence": meta.get("LicenseShortName", {}).get("value", ""),
        "licence_url": meta.get("LicenseUrl", {}).get("value", ""),
        "camera": exif,
    }


for source, (band, titles) in SOURCES.items():
    folder = ROOT / source
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for title in titles:
        row = info(title)
        target = folder / title.replace(" ", "_")
        if not target.exists():
            target.write_bytes(get(row["download"]))
            time.sleep(2)
        rows.append({**row, "band": band, "saved": target.name})
        print(source, target.name, row["licence"], row["camera"])
    (folder / "SOURCE.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
