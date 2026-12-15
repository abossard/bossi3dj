"""Build the mood board folder that is published as the artifact.

    .venv/bin/python three/scenes/synth_borg/tools/moodboard_build.py

Writes project/moodboard/artifacts/board/ (ignored by Git): img/<id>.jpg (longest side 1280 px),
pictures.json (the rows below) and index.html (a copy of project/moodboard/page/index.html).
The originals are only read.
"""
import json
import pathlib
import shutil

from reference_stats import load

ROOT = pathlib.Path(__file__).resolve().parents[4]
SCENE = ROOT / "three/scenes/synth_borg"
OUT = SCENE / "project/moodboard/artifacts/board"
MOOD = pathlib.Path("/Users/abossard/Downloads/mood")
FILM = SCENE / "project/references/artifacts/film-pool"
CITY = ROOT / "studio/local/synth-borg/city-references"
FLIGHT = ROOT / "studio/local/synth-borg/flight"
COMMONS = SCENE / "project/references/artifacts"
NOT_CLEARED = "rights not cleared, private study only"

GROUPS = [
    ("mood", "Mood folder"),
    ("film", "Film stills"),
    ("coruscant", "Coruscant references"),
    ("blender", "Old Blender city"),
    ("three", "Three.js now"),
    ("photo", "Night photographs"),
]

# id, group, source file, height band ("" when not known), label, credit
PICTURES = [
    ("mood-01", "mood", MOOD / "197c22235e0f32931fdfce1f7df90b9f83729172.jpeg", "roof height", "Blue fog city, flying car", NOT_CLEARED),
    ("mood-02", "mood", MOOD / "Blade-runner-fanart-wallpaper-scaled.jpg", "street", "Blade Runner fan art, wet street", NOT_CLEARED),
    ("mood-03", "mood", MOOD / "GalaxiesOperaHouse.webp", "high flight", "Coruscant, Galaxies Opera House", NOT_CLEARED),
    ("mood-04", "mood", MOOD / "Star-Wars-Coruscant.avif", "high flight", "Coruscant by day", NOT_CLEARED),
    ("mood-05", "mood", MOOD / "blade-runner-1982.jpg.webp", "roof height", "Blade Runner, sign tower", NOT_CLEARED),
    ("mood-06", "mood", MOOD / "dddd.jpeg", "", "Interior concept art", NOT_CLEARED),
    ("mood-07", "mood", MOOD / "ddddss.jpeg", "", "Flying police car", NOT_CLEARED),
    ("mood-08", "mood", MOOD / "ima22ges.jpeg", "roof height", "Coruscant towers at dusk", NOT_CLEARED),
    ("mood-09", "mood", MOOD / "images.jpeg", "orbit", "Coruscant from orbit", NOT_CLEARED),
    ("mood-10", "mood", MOOD / "imssssages.jpeg", "", "Car concept art", NOT_CLEARED),
    ("mood-11", "mood", MOOD / "sdsdsd.jpg", "street", "Blade Runner 2049, orange haze", NOT_CLEARED),
    ("film-01", "film", FILM / "blade-runner/01_-155-.jpg", "high flight", "Blade Runner, city overview", NOT_CLEARED),
    ("film-02", "film", FILM / "blade-runner-2049/bladerunner009.jpg", "street", "Blade Runner 2049, street in fog", NOT_CLEARED),
    ("film-03", "film", FILM / "blade-runner-2049/bladerunner014.jpg", "street", "Blade Runner 2049, signs", NOT_CLEARED),
    ("film-04", "film", FILM / "star-wars-episode-ii-attack-of-the-clones/Star_Wars_Attack_of_the_Clones_008.jpg", "high flight", "Coruscant, night chase", NOT_CLEARED),
    ("film-05", "film", FILM / "star-wars-episode-ii-attack-of-the-clones/Star_Wars_Attack_of_the_Clones_009.jpg", "street", "Coruscant, night street", NOT_CLEARED),
    ("coruscant-01", "coruscant", CITY / "city-11.pic", "high flight", "Coruscant towers at night", NOT_CLEARED),
    ("coruscant-02", "coruscant", CITY / "tang-01.pic", "roof height", "Coruscant concept art", NOT_CLEARED),
    ("blender-a", "blender", SCENE / "project/specimen/artifacts/frame-a.png", "orbit", "Blender, planet with traffic", "own render"),
    ("blender-b", "blender", SCENE / "project/specimen/artifacts/frame-b.png", "street", "Blender, platform in rain", "own render"),
    ("blender-c", "blender", SCENE / "project/specimen/artifacts/frame-c.png", "high flight", "Blender, towers from above", "own render"),
    ("blender-street", "blender", FLIGHT / "layers-final/00-layers-low-level.png", "street", "Blender, low level", "own render"),
    ("blender-roof", "blender", FLIGHT / "layers-final/05-layers-middle-level.png", "roof height", "Blender, middle level", "own render"),
    ("blender-high", "blender", FLIGHT / "layers-final/08-layers-upper-down.png", "high flight", "Blender, upper level, look down", "own render"),
    ("three-orbit", "three", SCENE / "project/kit-scene/artifacts/dev/orbit.png", "orbit", "Three.js, orbit", "own render"),
    ("three-high", "three", SCENE / "project/kit-scene/artifacts/dev/high.png", "high flight", "Three.js, high flight", "own render"),
    ("three-roof", "three", SCENE / "project/kit-scene/artifacts/dev/roof.png", "roof height", "Three.js, roof height", "own render"),
    ("three-street", "three", SCENE / "project/kit-scene/artifacts/dev/street.png", "street", "Three.js, street", "own render"),
    ("photo-orbit-1", "photo", COMMONS / "commons-iss-night/ISS-53_New_York_City,_Night_Lights.jpg", "orbit", "New York from the space station", "NASA, public domain"),
    ("photo-orbit-2", "photo", COMMONS / "commons-iss-night/Windy_City_of_Lights_(153622).jpg", "orbit", "Chicago from the space station", "NASA, public domain"),
    ("photo-high-1", "photo", COMMONS / "commons-aerial-night/Aerial_view_of_Tokyo_at_night;_2017_(1).jpg", "high flight", "Tokyo from the air", "MIKI Yoshihito, CC BY 2.0"),
    ("photo-high-2", "photo", COMMONS / "commons-aerial-night/Shinjuku_station_-_aerial_night.jpg", "high flight", "Shinjuku station from the air", "Lukas, CC BY 2.0"),
    ("photo-roof-1", "photo", COMMONS / "commons-rooftop-night/West_Jordan_viewed_from_West_Kowloon_Station_at_night.jpg", "roof height", "Jordan, Hong Kong, from a roof", "Ceeseven, CC BY-SA 4.0"),
    ("photo-roof-2", "photo", COMMONS / "commons-rooftop-night/Marina_City_rooftop_view_(14103615149).jpg", "roof height", "Chicago from Marina City", "John Leszczynski, CC BY-SA 2.0"),
    ("photo-street-1", "photo", COMMONS / "commons-street-night/Yasukuni-dori_Avenue_at_night_with_taxis_and_colorful_neon_street_signs,_Shinjuku,_Tokyo,_Japan.jpg", "street", "Yasukuni-dori, Shinjuku", "Basile Morin, CC BY-SA 4.0"),
    ("photo-street-2", "photo", COMMONS / "commons-street-night/Kabukicho_red_gate_and_colorful_neon_street_signs_at_night_01.jpg", "street", "Kabukicho gate", "ノボホショコロトソ, CC BY 4.0"),
]


def copy(source, target):
    image = load(source)
    image.thumbnail((1280, 1280))
    image.save(target, "JPEG", quality=84, optimize=True)
    return image.size


(OUT / "img").mkdir(parents=True, exist_ok=True)
rows = []
for id_, group, source, band, label, credit in PICTURES:
    w, h = copy(source, OUT / "img" / f"{id_}.jpg")
    rows.append({"id": id_, "group": group, "band": band, "label": label, "credit": credit, "src": f"img/{id_}.jpg", "w": w, "h": h})
    print(id_, w, h)
(OUT / "pictures.json").write_text(json.dumps({"groups": [{"id": g, "name": n} for g, n in GROUPS], "pictures": rows}, ensure_ascii=False, indent=1))
shutil.copy(SCENE / "project/moodboard/page/index.html", OUT / "index.html")
print(len(rows), "pictures in", OUT)
