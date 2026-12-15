"""Night statistics of the reference pictures for each height band.

    .venv/bin/python three/scenes/synth_borg/tools/reference_stats.py

Reads every picture of the three sources (mood folder and city-references: files in the folder; artifacts: the files that a SOURCE.json lists).
Near-black share and percentiles come from the full-size picture. Spacing and colour come from the picture scaled to 1024 px wide.
Per picture and per band (mean of its pictures) it prints:
  near_black  share of pixels with luminance under 12 of 255 (Rec. 709 on code values, as pixel_check.py)
  p50..p99.9  luminance percentiles
  spacing     median distance of a bright blob to its nearest neighbour, in pixels of the 1024 px frame and as a share of the width
  hue         share of bright pixels in 12 hue bins of 30 degrees from red (exact hue of the RGB triple), and "white" (saturation under 0.15)
Bright pixels: brightest channel (max of R, G, B) at or above the 99th percentile of that channel, and at least 64. A coloured light
is bright when one channel is high, so pure red and blue lights count. A blob is a group of touching bright pixels.
Pictures that carry no band (film stills, mood pictures) form the group "none".
Night test: a photograph of a band must have a 25th percentile of the luminance of its top third (the sky floor) of at most NIGHT_SKY_MAX. A twilight frame fails
by this number, is printed under "not night" with its capture time, and counts in no band. The test does not tell dusk from night in a dark
sky; the camera height and dusk of each candidate are checked by eye (shot-reviewer, rubric in artifacts/screening-*) before it enters SOURCE.json.
Kind: photograph or film picture (film still or concept art), from the "kind" field of a SOURCE.json row (Commons rows have none: photograph),
and for the mood folder and city-references from LOCAL (kind "other": fan art, drawing, or a picture of unknown origin, in no band).
Each band prints separate rows for photographs and for film pictures. A film picture is not judged by the sky number: a film city can light
its sky. Its row prints the sky number, marked "over" when it is above NIGHT_SKY_MAX, and the eye check (its "night" field) decides:
a film picture with a band and a night other than DARK_NIGHT is printed under "not night", one that failed the eye check for another
cause (camera height, city share, obstruction; its "eye" field) under "failed eye check".
A picture that the user marked as a target on the mood board ("mark": "target", project/moodboard/direction-1.md) counts in the band of the
mark without these checks; it is printed first in its band, with its board id. LOCAL also holds two frames of the old Blender city (BLENDER).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageOps

HERE = pathlib.Path(__file__).resolve().parents[1]
ARTIFACTS = HERE / "project" / "references" / "artifacts"
MOOD = pathlib.Path("/Users/abossard/Downloads/mood")
CITY = pathlib.Path(__file__).resolve().parents[4] / "studio" / "local" / "synth-borg" / "city-references"
LOCAL = HERE / "project" / "references" / "local_pictures.json"
BLENDER = HERE / "project" / "specimen" / "artifacts"
FORMATS = {".jpeg", ".jpg", ".webp", ".avif", ".pic"}
BANDS = ["orbit", "high flight", "roof height", "street", "none", "not night", "failed eye check"]
KINDS = ["photograph", "film picture", "other"]
WIDTH = 1024
NEAR_BLACK = 12
NIGHT_SKY_MAX = 56
PERCENTILES = (50, 90, 99, 99.9)
BRIGHT_FLOOR = 64
WHITE_SATURATION = 0.15
HUE_BINS = 12


def bands():
    found = {}
    for source in ARTIFACTS.glob("*/SOURCE.json"):
        for row in json.loads(source.read_text()):
            found[source.parent / row["saved"]] = {"kind": "photograph", **row}
    local = json.loads(LOCAL.read_text())
    for root, folder in ((MOOD, "mood"), (CITY, "city-references"), (BLENDER, "blender")):
        for name, row in local[folder].items():
            found[root / name] = row
    return found


def pictures():
    found = bands()
    files = sorted({p for root in (MOOD, CITY) for p in root.iterdir() if p.suffix.lower() in FORMATS} | set(found))
    return sorted(files, key=lambda p: found.get(p, {}).get("mark") != "target")


def load(path):
    return ImageOps.exif_transpose(Image.open(path)).convert("RGB")


def hue_degrees(rgb):
    """Exact hue (0..360) and saturation of float RGB rows."""
    top, bottom = rgb.max(axis=1), rgb.min(axis=1)
    span = np.where(top > bottom, top - bottom, 1)
    r, g, b = rgb.T
    hue = np.where(top == r, (g - b) / span % 6, np.where(top == g, (b - r) / span + 2, (r - g) / span + 4)) * 60
    return hue, (top - bottom) / np.maximum(top, 1)


def blobs(mask):
    """Centroids of 8-connected groups of True pixels."""
    todo = set(zip(*np.nonzero(mask)))
    centroids = []
    while todo:
        stack = [todo.pop()]
        members = list(stack)
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    n = (y + dy, x + dx)
                    if n in todo:
                        todo.remove(n)
                        stack.append(n)
                        members.append(n)
        centroids.append(np.mean(members, axis=0))
    return np.array(centroids)


def nearest(points):
    if len(points) < 2:
        return np.array([])
    out = []
    for start in range(0, len(points), 1024):
        d = np.linalg.norm(points[start:start + 1024, None] - points[None], axis=2)
        d[np.arange(d.shape[0]), np.arange(start, start + d.shape[0])] = np.inf
        out.append(d.min(axis=1))
    return np.concatenate(out)


def measure(path):
    full = load(path)
    lum = np.asarray(full, dtype=np.float64) @ (0.2126, 0.7152, 0.0722)
    image = full.resize((WIDTH, round(full.height * WIDTH / full.width)), Image.LANCZOS)
    rgb = np.asarray(image, dtype=np.float64)
    peak = rgb.max(axis=2)
    bright = peak >= max(np.percentile(peak, 99), BRIGHT_FLOOR)
    hue, saturation = hue_degrees(rgb[bright])
    coloured = saturation >= WHITE_SATURATION
    histogram = np.histogram(hue[coloured], bins=HUE_BINS, range=(0, 360))[0]
    centroids = blobs(bright)
    gaps = nearest(centroids)
    return {
        "sky": float(np.percentile(lum[:lum.shape[0] // 3], 25)),
        "near_black": float((lum < NEAR_BLACK).mean()),
        "percentiles": [float(v) for v in np.percentile(lum, PERCENTILES)],
        "blobs": len(centroids),
        "spacing_px": float(np.median(gaps)) if len(gaps) else float("nan"),
        "spacing_share": float(np.median(gaps) / WIDTH) if len(gaps) else float("nan"),
        "hue": [float(v) / max(len(hue), 1) for v in [*histogram, len(hue) - coloured.sum()]],
    }


def row_text(name, m):
    hue = " ".join(f"{v:.2f}" for v in m["hue"])
    p = " ".join(f"{v:6.1f}" for v in m["percentiles"])
    return (f"{name:<48} sky {m['sky']:5.1f}  black {m['near_black']:.4f}  p50/90/99/99.9 {p}  blobs {m['blobs']:5d}  "
            f"spacing {m['spacing_px']:6.1f}px {m['spacing_share']:.4f}w  hue {hue}")


def mean(items):
    return {k: (np.nanmean([i[k] for i in items], axis=0) if k != "blobs" else int(np.mean([i["blobs"] for i in items])))
            for k in items[0]}


def group(row, m):
    """Band and kind under which a picture is printed."""
    band, kind = row.get("band", "none"), row.get("kind", "other")
    if band == "none" or row.get("mark") == "target":
        return band, kind
    if m["sky"] > NIGHT_SKY_MAX if kind == "photograph" else row.get("night") != "DARK_NIGHT":
        return "not night", kind
    if kind != "photograph" and row.get("eye") != "pass":
        return "failed eye check", kind
    return band, kind


if __name__ == "__main__":
    band_of = bands()
    results = {(b, k): {} for b in BANDS for k in KINDS}
    for path in pictures():
        m = measure(path)
        row = band_of.get(path, {})
        results[group(row, m)][str(path)] = m
    print(f"hue columns: 12 bins of 30 degrees from red, then white; width {WIDTH}px")
    for band in BANDS:
        for kind in KINDS:
            if not results[band, kind]:
                continue
            print(f"\n== {band} / {kind}: {len(results[band, kind])} pictures")
            for name, m in results[band, kind].items():
                row = band_of.get(pathlib.Path(name), {})
                taken = row.get("camera", {}).get("DateTimeOriginal", "")
                over = "  sky over limit, eye check decides" if kind != "photograph" and m["sky"] > NIGHT_SKY_MAX else ""
                target = f"  user target {row['board_id']}" if row.get("mark") == "target" else ""
                print(row_text(pathlib.Path(name).name, m) + (f"  taken {taken}" if taken else "") + over + target)
            if band not in ("not night", "failed eye check"):
                print(row_text(f"MEAN {band} / {kind}", mean(list(results[band, kind].values()))))
