from functools import lru_cache
from importlib import import_module
from itertools import permutations
from pathlib import Path
import hashlib
import json
import os
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ("studio/local/check/work" if os.environ.get("BOSSI3DJ_STUDIO_TEST") == "1" else "studio/local")
MAGIC = ROOT / "magic"
ROBOT = ROOT / "robot/package/v1"
THREE = ROOT / "three"
BLENDER = ROOT / "blender"
BORG = BLENDER / "scenes/synth_borg"
BORG_BLEND = "blender/scenes/synth_borg.blend"
ARCHIVE = LOCAL / "shows"
sys.path.insert(0, str(MAGIC))
mp = import_module("magicproj")
SLOTS = import_module("three_show_magic").SLOTS if (MAGIC/"three_show_magic.py").is_file() else ()

SWARM = "three/scenes/swarm/tests/out/shots/drop.png"
GRAVITY = "three/scenes/gravity_lattice/out/beauty/drop_cam1.png"
PLANET = "docs/images/readme/planet-valley-day.jpg"
COLOSSUS = "docs/images/readme/colossus-approach-low-hero.jpg"
CINEMA = "docs/video/rehearsal-robot-cinema-v2"
REEL = "docs/video/rehearsal-live"
ORCHARD = "magic/showcase/edition7/review/previews"
MACHINES = json.loads((ROOT/"studio/machines/entries.json").read_text())
RUNTIME = ["Magic 3", "BlackHole 2ch"]
PROJECTS = {}


def project(key, group, title, variant, file, art, recipe, needs, limit="", reference=""):
    PROJECTS[key] = dict(id=key, group=group, title=title, variant=variant, file=file, art=art,
                         recipe=recipe, needs=needs, limit=limit, reference=reference)


project("three", "three", "Three Show", "Live audio", "magic/projects/three_show.magic", SWARM,
        ["magic/three_show_magic.py"], RUNTIME + ["Apple silicon", "WebGPU"])
project("synthetic", "three", "Three Show", "Synthetic audio", "magic/projects/three_show_synthetic.magic",
        SWARM, ["magic/three_show_magic.py", "--synthetic"], ["Magic 3", "Apple silicon", "WebGPU"])
if SLOTS:
    for first, second in permutations(MACHINES, 2):
        pair = first["key"] + "-" + second["key"]
        title = first["title"] + " + " + second["title"]
        project(pair, "three", "Three Show", title, f"magic/projects/{pair}.magic",
                f"studio/machines/media/{first['id']}-2-wide.jpg", ["magic/three_show_magic.py"],
                RUNTIME + ["Apple silicon", "WebGPU"])
        PROJECTS[pair]["machines"] = (first, second)
project("robot", "robot", "Robot Scene", "Render Package v1", "robot/package/v1/robot.magic",
        CINEMA + "/build-on-air.png", ["robot/magic/robot_magic.py", "robot/package/v1/manifest.json"],
        RUNTIME + ["Backdrop playback"], reference="docs/video/robot-backdrops.mp4")
for number, roman in reversed(list(enumerate(["I", "II", "III", "IV", "V", "VI", "VII"], 1))):
    folder = "magic/showcase" + (f"/edition{number}" if number > 1 else "")
    name = "Night Orchard" + (" " + roman if number > 1 else "")
    for suffix, label, ext, flags in [
        ("", "MIDImix", " MIDImix", ["--midimix"]), ("learn", "MIDI Learn", "", []),
        ("bridge", "Audio Bridge", " MIDImix Audio Bridge", ["--midimix", "--bridge"])
    ]:
        project(f"orchard{number}{suffix}", "orchard", "Night Orchard", f"{roman} · {label}",
                f"{folder}/{name}{ext}.magic", ORCHARD + "/media/destroyer-passage/signature-opening.jpg",
                ["magic/night_orchard.py", "--edition", str(number), *flags],
                RUNTIME + (["MIDI Mix"] if flags else []),
                "The external audio bridge needs a separate setup. Select the MIDImix edition for a portable show."
                if suffix == "bridge" else "", [
                    "", "Night Orchard", "Night Orchard II", "Night Orchard III", "Space performance",
                    "Cinema performance", "Control performance", ""
                ][number])
        if number != 7:
            item = PROJECTS[f"orchard{number}{suffix}"]
            item["reference"] = f"{folder}/review/{item['reference']}.mp4"

for bridge in (False, True):
    suffix = " Audio Bridge" if bridge else ""
    project("swiftbridge" if bridge else "swift", "swift", "Swift Shader Library",
            "Audio Bridge" if bridge else "MIDImix", f"magic/swift_library/Swift Shader Library{suffix}.magic",
            "magic/swift_library/handbook/previews/groovyflower.jpg",
            ["magic/swift_shader_magic.py"] + (["--bridge"] if bridge else []), RUNTIME + ["MIDI Mix"],
            "The external audio bridge needs a separate setup. Select MIDImix to prepare a show." if bridge else "")
for key, label, art in [("synth", "Planet", PLANET), ("island", "Island", "docs/images/readme/osc/cam-island-0.jpg")]:
    project(key, "synth", "Synthwave", label, "magic/projects/synthwave_pyramids.magic",
            art, ["magic/synthwave_magic.py"], RUNTIME + ["Blender 5.3", "syphon-python", "PyObjC"],
            reference="docs/video/full-test-magic.mp4" if key == "synth" else "")
project("borg", "synth", "SYNTH-BORG", "SYNTH-BORG", "magic/projects/synth_borg.magic", "",
        ["magic/synth_borg_magic.py"], RUNTIME + ["Blender 5.3", "syphon-python", "PyObjC"])
project("godot", "godot", "Colossus", "Planet and Colossus", "magic/projects/show.magic", COLOSSUS,
        ["magic/show_magic.py"], RUNTIME + ["Blender or Godot"],
        "The Godot scene is parked. It needs imported models and a separate live renderer.")
project("reel", "reel", "Live rehearsal", "Planet and Robot Scene", REEL + "/capture.magic",
        PLANET, [], ["Magic 3", "Blender", "Show dashboard"],
        "Reference only. The dashboard and the live Blender session must run together.",
        REEL + "/bossi3dj-live-showreel.mp4")
project("cinema", "cinema", "Chrome Foundry", "Cinema rehearsal", CINEMA + "/chrome-foundry.magic",
        CINEMA + "/peak-on-air.png", [], ["Magic 3", "Blender", "Show dashboard"],
        "Reference only. The recorded edit uses live Blender layers.", CINEMA + "/chrome-foundry-live.mp4")
project("edm", "edm", "EDM analysis", "Audio test", "magic/projects/edm_analysis.magic", "",
        ["magic/edm_analysis_magic.py"], RUNTIME, "This test measures music signals. It has no show output.")

MAP = [
    ("Music and control", "OSC contract", "osc/contract.json", "Magic sends controls to the scene."),
    ("Music and control", "OSC lab", "osc/lab.py", "Optional debug relay. Keep it off the show path."),
    ("Music and control", "Show dashboard", "osc/show_dashboard.py", "Controls the Planet and Robot rehearsal."),
    ("Music and control", "Art-Net and QLC+", "qlc", "Optional lighting desk input for Blender."),
    ("Music and control", "Magic projects", "magic/projects", "Generators, analysis and saved projects."),
    ("Music and control", "Audio bridge", "tools/orchard_audio_input.py", "External audio input for bridge editions."),
    ("Scenes", "Scene kit", "three/kit", "Controls, post processing and preview pages."),
    ("Scenes", "Tauri renderer", "three/host", "One OSC receiver for the Swarm and Gravity Lattice slots."),
    ("Scenes", "Proof scene", "three/scenes/proof", "Test for the Syphon path."),
    ("Scenes", "Planet and island", "blender/scenes", "Blender scenes and bridge."),
    ("Scenes", "Colossus", "godot/colossus", "Parked. Requires models and the Godot import."),
    ("Robot Scene", "Move sources", "robot/build", "Rig, glTF and Clip Data."),
    ("Robot Scene", "vork", "robot/vork", "Renders one solo Clip at a time."),
    ("Robot Scene", "Render Packages", "robot/package", "v1 is the working set. Other folders are studies."),
    ("Robot Scene", "Live World", "robot/live", "Optional Blender layer. The three.js port is a concept."),
    ("Robot Scene", "Backdrop plates", "robot/backdrop", "Plates for playback without the Live World."),
    ("Robot Scene", "Concept", "robot/concept/robot-scene.html", "Original look studies."),
    ("References", "Handbook", "docs/handbook.md", "Blender controls and rehearsal steps."),
    ("References", "Recordings", "docs/video", "Previous rehearsals and motion studies."),
    ("References", "OSC recordings", "docs/port/osc", "The Three Show recording is a simulation."),
    ("References", "Checks and builds", "tools", "Project tools and probes."),
]


def read(path, default=None):
    return json.loads(path.read_text()) if path.is_file() else default


def decks(p):
    if "machines" not in p:
        return [dict(slot, label=name, art=art) for slot, name, art in
                zip(SLOTS, ["Swarm", "Gravity Lattice"], [SWARM, GRAVITY])]
    return [dict(slot, scene=m["id"], label=m["title"], art=f"studio/machines/media/{m['id']}-2-wide.jpg")
            for slot, m in zip(SLOTS, p["machines"])]


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@lru_cache(maxsize=12000)
def cached_sha(path, size, changed):
    return sha(path)


def stamp(path):
    st = path.stat()
    return cached_sha(path, st.st_size, st.st_ctime_ns)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def inside(folder, name):
    path = (folder / name).resolve()
    if not path.is_relative_to(folder.resolve()):
        raise ValueError(f"File outside {folder.name}: {name}")
    return path


def shader_files(path, base=MAGIC):
    header = re.search(r"/\*(.*?)\*/", path.read_text(), re.S)
    if not header:
        raise ValueError(f"Missing ISF header in {path.name}")
    info = json.loads(re.sub(r",(\s*[}\]])", r"\1", header[1]), strict=False)
    yield path
    for sampler in info.get("IMPORTED", {}).values():
        yield inside(base, path.parent / sampler["PATH"])


def files(folder, pattern="*"):
    return [p for p in folder.rglob(pattern) if p.is_file() and not p.name.startswith(".")
            and "__pycache__" not in p.parts]


def robot_source(rel):
    path = inside(ROBOT, rel)
    if path.parts[-2] in ("beauty", "shadow", "depth", "clip_data", "quality"):
        override = LOCAL / "renders" / path.stem / rel
        if override.is_file():
            return override
    return path


def render_inputs(clip):
    paths = [ROOT/"robot/build/gltf/android.glb", ROOT/"robot/build/gltf/cameras.json",
             ROOT/"robot/build/probe/gltf/pkg"/clip["clip_data"]]
    paths += files(ROOT/"robot/vork/textures") + list((ROOT/"robot/vork").glob("*.py"))
    return digest([clip["id"], clip["frames"], {str(p.relative_to(ROOT)): stamp(p) for p in paths}])


def shader_project(p):
    args = p["recipe"]
    if p["group"] == "orchard":
        import night_orchard
        return night_orchard.build(edition=int(args[2]), midimix="MIDI Mix" if "--midimix" in args else None,
                                   bridge="--bridge" in args)
    import swift_shader_magic as swift
    catalog = read(swift.LIB/"catalog.json")
    perf = swift.performance(catalog)
    root = swift.build(catalog, perf, bridge_port=swift.BRIDGE_PORT if "--bridge" in args else None)
    swift.verify(root, catalog, perf)
    return root


def borg_files():
    return sorted({BORG/"build.py", BORG/"runtime.py", BORG/"server.py", BORG/"control.html", *BORG.glob("*.py"),
                   BLENDER/"scenes/syphon_out.py", BLENDER/"scenes/star_system.py",
                   BLENDER/"blender_osc_bridge.py", BLENDER/"artnet_input.py", ROOT/"osc/contract.json"})


def sources(p):
    group = p["group"]
    inputs = {"Magic project": [MAGIC/"magicproj.py", MAGIC/"magic_modules_v3.json"]}
    if (ROOT/p["file"]).is_file() or not p["recipe"]:
        inputs["Magic project"].append(ROOT/p["file"])
    if p["recipe"]:
        inputs["Magic project"].append(ROOT/p["recipe"][0])
    if group in ("three", "synth", "godot"):
        inputs["Magic project"] += [MAGIC/"synthwave_magic.py", ROOT/"osc/contract.json"]
    if group == "three":
        inputs["Magic project"].append(ROOT/"osc/contract.py")
        inputs["Scene kit"] = [THREE/"kit/build.mjs", *files(THREE/"kit/runtime"), THREE/"package-lock.json",
                               THREE/"node_modules/three/package.json"]
        for slot in decks(p):
            base = THREE / "scenes" / slot["scene"]
            inputs[slot["label"]] = [base/"scene.js", *base.glob("*.js")]
        host = THREE/"host"
        inputs["Scene host"] = [host/n for n in ("Cargo.lock", "Cargo.toml", "tauri.conf.json", "build.rs")]
        for folder in (host/"src", host/"native", host/"frameworks", host/"capabilities", THREE/"kit/page"):
            inputs["Scene host"] += files(folder)
    if group == "robot":
        data = read(ROBOT/"manifest.json")
        inputs["Magic project"] += [ROOT/"robot/magic"/name for name in ("manifest.py", "clip_graph.py", "xray.py")]
        inputs["Clip Library"] = [ROBOT/"manifest.json"]
        for clip in data["clips"]:
            receipt = LOCAL/"renders"/clip["id"]/"render.json"
            if receipt.exists():
                if read(receipt)["inputs"] != render_inputs(clip):
                    raise ValueError(f"Render {clip['id']} again. Its source changed.")
                for rel in (clip["clip_data"], *clip["passes"].values()):
                    if not inside(receipt.parent, rel).is_file():
                        raise ValueError(f"Render {clip['id']} again. Its {rel} file is missing.")
            for rel in (clip["clip_data"], clip["camera_track"], clip["passes"]["beauty"], clip["passes"]["shadow"]):
                inputs["Clip Library"].append(robot_source(rel))
        inputs["Backdrop plates"] = [robot_source(rel) for b in data["backdrops"] for rel in b["angles"].values()]
    if group in ("orchard", "swift"):
        inputs["Magic project"] += [MAGIC/"edm_analysis_magic.py", MAGIC/"night_orchard.py", *MAGIC.glob("orchard_*.py")]
        if group == "swift":
            inputs["Magic project"].append(MAGIC/"swift_library/catalog.json")
        inputs["Shader files"] = []
        if (ROOT/p["recipe"][0]).is_file():
            root = shader_project(p)
            for node in root.iter("Node"):
                if node.get("isfFilename"):
                    shader = shader_path(node.get("isfFilename"))
                    inputs["Shader files"].extend(shader_files(shader) if shader.is_file() else [shader])
    if p["id"] == "borg":
        inputs["Magic project"] += [ROOT/"studio/live.py", ROOT/"osc/lab.py", ROOT/"osc/contract.py"]
        inputs["Blender scene"] = [*borg_files(), ROOT/"tools/blend_paths.py"]
        inputs["BlackHole meter"] = [ROOT/"studio/BorgMeter.swift"]
    elif group == "synth":
        base = BLENDER/"scenes"
        inputs["Blender scene"] = [base/"synthwave_pyramids.blend", base/"synthwave_control.html",
                                 BLENDER/"review/prepare_scene.py", BLENDER/"review/health.py",
                                 BLENDER/"artnet_input.py", BLENDER/"blender_osc_bridge.py",
                                 ROOT/"osc/contract.py", ROOT/"tools/blend_paths.py",
                                 *base.glob("*.py"), *(base/"planet_proto").glob("*.py")]
        inputs["Moon textures"] = [base/"textures"/name for name in ("moon_lola_ldem_4ppd.png", "moon_lroc_color_8k.jpg")]
        if p["id"] == "synth":
            maps = base/"planet_proto/starmaps"
            inputs["Star maps"] = [maps/"starmap_2020_8k.exr", *maps.glob("starmap_2020_8k_*.exr"),
                                   *maps.glob("*_filtered_r9*.exr")]
    if group == "godot":
        inputs["Godot scene"] = [ROOT/"godot/colossus/project.godot"]
    if not p["limit"]:
        inputs["Launcher"] = [ROOT/"studio/Show.swift", ROOT/"studio/build.py", ROOT/"studio/projects.py"]
    return inputs


def shader_path(name):
    relative = name.replace("\\", "/").split("/magic/")[-1]
    return inside(MAGIC, relative)


def snapshot(p):
    rows, missing = {}, []
    for title, paths in sources(p).items():
        group = {}
        for path in sorted(set(paths)):
            rel = str(path.relative_to(ROOT))
            if not path.is_file():
                missing.append(rel)
            else:
                group[rel] = stamp(path)
        rows[title] = dict(hash=digest(group), count=len(group))
    return rows, missing
