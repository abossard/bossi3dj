"""Render all 53 public generators in Night Orchard V and publish the offline player's atlas.

.venv/bin/python tools/orchard_instrument_atlas.py
.venv/bin/python tools/orchard_instrument_atlas.py --pages-only
"""

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from isf_studio import imported_images, source_metadata
from orchard_art_review import HEADER, OffscreenRenderer, measure

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "magic"))
import edm_analysis_magic as edm  # noqa: E402
import magicproj as mp  # noqa: E402
import night_orchard as show  # noqa: E402
import orchard_materials as materials  # noqa: E402
from orchard_lens import compile_lens  # noqa: E402

OUTPUT = show.EDITION5 / "review/instrument"
OPTICS = show.EDITION5 / "optics"
VERSION = 1
SIZE = (480, 270)
TIME = 7.25
OPPOSITE = 0.38
AUDIO = ("bass", "kick", "snare", "hats", "energy", "width")
HIT = dict(zip(AUDIO, (0.76, 0.94, 0.68, 0.58, 0.73, 0.54)))
BED = dict(zip(AUDIO, (0.32, 0.12, 0.14, 0.22, 0.40, 0.35)))
QUIET = dict.fromkeys(AUDIO, 0.0)
CHAPTERS = {
    "Disco Jungle": ("Heliconia", "Cutting Room", "Drosera"),
    "Dark Buildup": ("Sluice Hall", "Black Quarry", "Relief"),
    "Peak": ("Torsion", "Strike Press", "Fold"),
    "Release": ("Tidal Glass", "Night Bloom", "Aurelia"),
}
LANDSCAPE_REVISIONS = ("TwinSuns", "CloudCity")
ARCHIVE_REVISIONS = ("GravityLoomArchive", "PorcelainStormArchive")
REPEAT_REVISIONS = ("TrenchRun", "Hyperdrive")
MATERIAL_REVISIONS = ("QuarryHall", "AsteroidFoundry", "MyceliumRelay")
OTHER_REVISIONS = ("BathyalEngine", "DuneFreight", "CloudCityArchive", "Relief", "Aurelia")
BASELINE_SUBJECTS = (
    LANDSCAPE_REVISIONS + ARCHIVE_REVISIONS + REPEAT_REVISIONS + MATERIAL_REVISIONS + OTHER_REVISIONS
)
PRODUCTION = show.EDITION5 / "Night Orchard V.magic"
CINEMA = {
    "Destroyer Passage": ("Orbital passage", "Stern approach"),
    "Echo Sounding": ("Walking survey bridge", "Open fissure"),
    "Dune Freight": ("Roadside crossing", "Under the crane"),
    "Occultation Station": ("Docking wheel", "Stellar ring"),
    "Bathyal Engine": ("Bathyal survey", "Mantle and vents"),
}
TIPS = {
    "Destroyer Passage": "Establish the hull against the planet at wide zoom. Hold Solo through the breakdown and release on the downbeat to bring back the sun.",
    "Echo Sounding": "Hold the camera wide for the bridge’s crossing. Bring Opposite up as the fissure opens and ride the inspection laser through the ice dust.",
    "Dune Freight": "Let the front track pass a roadside marker. Bring Opposite up for the crane and use the thermal control for a short insert on its wheels.",
    "Occultation Station": "Hold the docking wheel in view while the star crosses it. Bring the spectral view in for the annulus and return to the wheel on release.",
    "Twin Suns": "Raise Opposite into the bazaar on a bass phrase. Keep the droids framed beneath the moving canvas.",
    "Trench Run": "Follow the tunnel’s vanishing point into the living canyon. Raise React for the kick-driven light at its mineral tips.",
    "Hyperdrive": "Ride the bass through the canopy and extend the jump with Structure. Pull Opposite up as the streaks turn to crystal.",
    "Cloud City": "Let the suspended platform establish the horizon. Move under it with Opposite, then catch a snare in the storm.",
    "Ring Shepherd": "Hold the ring crossing for the bass ripple and kick-brightened wake, then bring the cratered moon forward.",
    "Solar Sail": "Follow the bent spar through a bass phrase. Tighten Structure before the membrane folds into the kite.",
    "Singularity": "Leave the disk open through a kick. Ride Opposite toward the four images of the lensed galaxy during the release.",
    "Magnetar": "Give the low end room to lift the magnetic loops. Cross into the field reversal when the snare enters.",
    "Mycelium Relay": "Stay on the branching network through the bass phrase. Open the ember fruit for the kick.",
    "Reef Engine": "Leave room for the diver in the open reef. Raise Opposite for the midnight crevice and use a percussion accent to see small polyps fold along the rock.",
    "Glass Hive": "Let the amber comb fill the screen. Turn toward the ice nursery while hats catch the capsule lips.",
    "Spore Fleet": "Hold the wide valley while the seeds travel. Raise Opposite for the rain-dark seed case and watch the single wing peel free.",
    "Asteroid Foundry": "Accent the ore fissures with a kick. Open the furnace toward the cold cutting wheel after the strike.",
    "Gravity Loom": "Watch the mill feed cloth between the rollers. Bring Opposite up for the close inspection and watch the fold lean toward its hanging weight.",
    "Ion Choir": "Set the organ pipes wide apart before opening the arc gap. Use a strong kick to bend the electrical discharge.",
    "Clockwork Eclipse": "Hold on the meshing brass gears. Bring Opposite up for the dark shutter and watch the moving aperture cut across the rear light.",
    "Lava Ballet": "Follow a bass-lit fissure across the basalt. Bring up Opposite on a sustained phrase to lift the fabric.",
    "Paper Comet": "Fan the atlas open with Structure. Raise Opposite and let the snare brighten the torn, burning tail.",
    "Velvet Radar": "Give the curtain a quiet phrase first. Open the sweep and follow its snare-lit phosphor echoes.",
    "Porcelain Storm": "Establish the painted bowl before the drop. Open its gold seams with Structure and let the snare light the separated shards.",
    "Disco Jungle": "Start on the hanging bracts. Let a kick bend the stem, then ride Opposite into the turning record. Raise Shape for colder light and follow the white cue mark under the pickup.",
    "Dark Buildup": "Let bass move the sluice shutter. Open Opposite to follow the haul road into the open cut. Raise Structure at A to project across the relief.",
    "Peak": "Follow the twist down the copper braid. Move Opposite into the strike press on a kick and pull it back for the folded study.",
    "Release": "Start above the waterline. Use Opposite to descend, then raise Structure for the moon jellies and lower it to recover.",
}


ALTERNATE_TIPS = {
    "BathyalEngine": "Follow the warm signal inside the mantle past a fixed seabed vent. Give the outer fin a quiet phrase before the next accent.",
    "Drosera": "Follow a single droplet through the focus plane and catch the next kick on its returning stalk.",
    "Relief": "Hold a bright line as it wraps around the stepped face. Ride the opposite control to trade the continuous projection for smaller interrupted drawings.",
    "Fold": "Open the folded strips slowly enough to follow a single crease. Let a drum strike catch a raised edge.",
    "Aurelia": "Find the bright edge of one bell against the dark water. Hold it across a bass phrase before crossing toward the overlapping bells.",
    "TwinSunsArchive": "Open a gap in the mountain ridge with Opposite. Let the drums pick out the relief around that opening.",
    "TrenchRunArchive": "Give the tiled tunnel a fixed vanishing point first. Move Opposite slowly through the reflections while the colored cells travel.",
    "HyperdriveArchive": "Begin with enough space to see individual stars. Lengthen the jump until their colored traces connect.",
    "CloudCityArchive": "Watch the warm plume pass against the cool air. Hold a beat so its backlit edge clears the darker fold.",
    "RingShepherdArchive": "Keep one bright torus fold in view before changing Opposite. The surrounding bands show how the fold turns.",
    "SolarSailArchive": "Follow one copper circuit contour. Cross toward the indigo field during a sustained note so the bends stay legible.",
    "SingularityArchive": "Take the orthographic slices slowly. Park Opposite on a recognizable cavity before traversing the next fold.",
    "MagnetarArchive": "Leave some space around the sphere. Let percussion catch the spike tips as the field expands.",
    "MyceliumRelayArchive": "Find a tile where two colored paths cross. Raise Structure for more space and let a drum accent shear the moving layers.",
    "ReefEngineArchive": "Hold the folded flower silhouette for a phrase. Bring the camera toward one overlapping petal as the repeated spheres grow.",
    "GlassHiveArchive": "Hold one glass ridge through a quiet entrance. Widen its oscillation with Structure before the kick bends the flight.",
    "SporeFleetArchive": "Keep the off-center star visible. Let bass raise the wave toward it and use Structure to break up the edge.",
    "AsteroidFoundryArchive": "Settle on a reflected ridge. The kick catches the glow beneath the carbon and the snare distorts its outline.",
    "GravityLoomArchive": "Bring bass into the woven crossing and watch the overlapping threads. Increase density with Structure while their bright edges remain separate.",
    "IonChoirArchive": "Hold the rotor behind a crossed ring. A kick brings the shafts of light out of its shadow.",
    "ClockworkEclipseArchive": "Start edge-on to the chain, then sweep Opposite until you can look through the links. Pause while the reflections pass.",
    "LavaBalletArchive": "Keep one column visible while bass lifts it. Add Structure to bend it and Opposite to open the curtain of flame.",
    "PaperCometArchive": "Begin far enough back to see the fireball surface. Ride Opposite into the close-up and let bass swell the turbulent edge.",
    "VelvetRadarArchive": "Follow one string of beads. Pull the tunnel off-axis until the three phosphor directions separate.",
    "PorcelainStormArchive": "Use the quieter phrase to establish a nested green or amber facet. Let a hit reach its color and transmitted highlight, then open the fisheye.",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def route_inventory():
    table = {}
    for line in (show.EDITION4 / "README.md").read_text().splitlines():
        if " → " in line and line.startswith("|") and "Opposite down" not in line:
            title, ends, structure, _ = (c.strip() for c in line.strip("|").split("|"))
            table[title] = (*ends.split(" → "), structure)
    credit = {}
    for manifest in sorted((show.EDITION4 / "archive").glob("*-sources.json")):
        for stem, source in json.loads(manifest.read_text()).items():
            credit[stem] = {**source, "manifest": manifest.name}
    routes = []
    for bank, (bank_name, titles) in enumerate(show.banks_for_edition(5)):
        for slot, title in enumerate(titles):
            stem = title.replace(" ", "")
            if bank == 0:
                primary = show.CINEMA_SCENES[title].stem
                sources = [("Main", primary, title)]
                a, b = CINEMA[title]
                if slot == 0:
                    sources.append(("Encounter", "BathyalEngine", "Bathyal Engine"))
            elif title in CHAPTERS:
                a, b, macro = CHAPTERS[title]
                sources = [("Main", show.EDITION3_SHADERS[title].stem, title), ("Macro", macro, macro)]
            else:
                a, b, _ = table[title]
                sources = [("Main", stem, title), ("Archive", stem + "Archive", credit[stem]["title"])]
            route = dict(
                bank=bank,
                bank_name=bank_name,
                slot=slot,
                title=title,
                a=a,
                b=b,
                tip=TIPS[title],
                structure=table[title][2] if title in table else "",
                generators=[],
            )
            for role, subject, label in sources:
                fs = OPTICS / (subject + "Lens.fs")
                header = json.loads(HEADER.match(fs.read_text())[1])
                route["generators"].append(
                    dict(
                        stem=subject,
                        title=label,
                        role=role,
                        description=header.get("DESCRIPTION", ""),
                        credit=header.get("CREDIT", ""),
                        source=credit.get(stem) if role == "Archive" else None,
                    )
                )
            routes.append(route)
    names = [g["stem"] for r in routes for g in r["generators"]]
    if len(routes) != 28 or len(set(names)) != 53 or len(names) != 53:
        raise ValueError(f"Expected 28 routes and 53 unique generators, got {len(routes)}, {len(names)}")
    project = show.mp.read(PRODUCTION)
    for route in routes:
        for generator in route["generators"]:
            owner = generator["title"] if generator["role"] == "Encounter" else route["title"]
            scene = show.mp.find_scene(project, owner)
            paths = [Path(node.get("isfFilename", "")) for node in show.mp.scene_nodes(scene)]
            required = OPTICS / (generator["stem"] + "Lens.fs")
            if required not in paths:
                raise ValueError(f"{owner} in {PRODUCTION.name} does not reference {required.name}")
    return routes


def spring_snapshot():
    """The same two-mass equations and prior-frame reads used by the Magic graph."""
    programs = {k: edm.py_code(m[0][1]) for k, _, m in show.botanical_springs()}
    state = dict.fromkeys(programs, 0.0)
    for i in range(14):
        env = {
            **edm.FUNCS,
            **state,
            "Dt": 1 / 120,
            "HoldFreeze": 0,
            "Blast": 0,
            "KickDrive": HIT["kick"] if i < 6 else 0.15,
            "BassDrive": HIT["bass"],
        }
        updated = {}
        for name, program in programs.items():
            env["y"] = state[name]
            exec(program, env)
            updated[name] = env["__r"]
        state = updated
    return {k: state[v] for k, v in show.BOTANICAL_PINS.items()}


def fixtures(header):
    names = {p["NAME"] for p in header["INPUTS"]}
    fixed = dict(
        structure=0.5,
        shape=0.5,
        detail=0.55,
        worldSeed=0.37,
        routeSeed=0.37,
        worldSeedB=0.68,
        worldMix=0.0,
        lensZoom=0.5,
        eclipsePhase=-1.0,
        laserGain=0.55,
    )

    def frame(t, face, sound, extra=None):
        return {
            k: v
            for k, v in {**fixed, "motionClock": t, "opposite": face, **sound, **(extra or {})}.items()
            if k in names
        }

    samples = {
        "a": frame(TIME, 0.0, BED),
        "b": frame(TIME, 1.0, BED),
        "middle": frame(TIME, OPPOSITE, BED),
        "quiet": frame(TIME, OPPOSITE, QUIET),
        "hit": frame(TIME, OPPOSITE, HIT, spring_snapshot()),
        "raw_hit": frame(TIME, OPPOSITE, HIT),
    }
    for i in range(1, 7):
        samples[f"next_{i}"] = frame(TIME + i / 30, OPPOSITE, QUIET)
    samples["later"] = frame(TIME + 1.8, OPPOSITE, QUIET)
    samples["repeat"] = samples["quiet"].copy()
    return samples


def difference(a, b):
    delta = np.abs(a.astype(np.int16) - b.astype(np.int16))
    return {
        "rgb": round(float(delta.mean()), 4),
        "share_over_8": round(float((np.max(delta, axis=2) > 8).mean()), 5),
        "max": int(delta.max()),
    }


def audit(gpu, source, directory):
    header = json.loads(HEADER.match(source.read_text())[1])
    samples = fixtures(header)
    frames = dict(zip(samples, gpu.render(source, list(samples.values()), size=SIZE)))
    visible = ("a", "b", "middle", "quiet", "hit", "later")
    for label in visible:
        Image.fromarray(frames[label]).save(
            directory / (source.stem + "-" + label + ".jpg"), quality=93, subsampling=0
        )
    adjacent = [
        difference(frames["quiet" if i == 0 else f"next_{i}"], frames[f"next_{i + 1}"])["rgb"]
        for i in range(6)
    ]
    measures = {}
    for label in visible:
        pixel = frames[label]
        measures[label] = {
            **measure(pixel),
            "near_white_all": round(float((pixel.min(axis=2) >= 250).mean()), 5),
            "near_black_all": round(float((pixel.max(axis=2) <= 4).mean()), 5),
        }
    deltas = {
        name: difference(frames[a], frames[b])
        for name, a, b in (
            ("opposite", "a", "b"),
            ("music", "quiet", "hit"),
            ("raw_audio", "quiet", "raw_hit"),
            ("clock", "quiet", "later"),
            ("repeat", "quiet", "repeat"),
        )
    }
    flags = []
    if deltas["repeat"]["max"] != 0:
        flags.append("Fixed input changed")
    if deltas["opposite"]["rgb"] < 1:
        flags.append("Inspect Opposite range")
    if deltas["music"]["rgb"] < 0.35:
        flags.append("Inspect audio response")
    if deltas["clock"]["rgb"] < 0.4 or max(adjacent) < 0.045:
        flags.append("Inspect slow or stalled motion")
    if max(adjacent) > max(12, 3.5 * np.median(adjacent)):
        flags.append("Inspect abrupt frame change")
    if max(m["near_white_all"] for m in measures.values()) > 0.075:
        flags.append("Inspect white clipping")
    if max(m["near_black_all"] for m in measures.values()) > 0.90:
        flags.append("Inspect dark exposure")
    return dict(
        fixtures=samples,
        statistics=measures,
        delta=deltas,
        adjacent_rgb=adjacent,
        flags=flags,
        renderer=gpu.renderer_name,
        quiet_pixel_sha256=hashlib.sha256(frames["quiet"].tobytes()).hexdigest(),
    )


def proof_sheets(routes, out):
    from orchard_revision_review import sheet

    for bank in range(7):
        rows = []
        for route in routes:
            if route["bank"] != bank:
                continue
            for gen in route["generators"]:
                subjects = []
                for key, caption in (("a", "A"), ("b", "B"), ("quiet", "Quiet"), ("hit", "Hit")):
                    path = out / "frames" / (gen["stem"] + "Lens-" + key + ".jpg")
                    with Image.open(path) as im:
                        subjects.append((np.array(im), gen["title"] + " / " + caption))
                rows.append(subjects)
        sheet(out / f"Bank {bank + 1}.jpg", rows)


def retain_first_pass(out):
    report = out / "audit.json"
    snapshot = out / "first-pass.json"
    if not report.is_file():
        return
    if len(json.loads(report.read_text())["generators"]) != 53:
        return
    if not snapshot.exists():
        shutil.copyfile(report, snapshot)
    destination = out / "first-pass"
    destination.mkdir(exist_ok=True)
    for bank in range(1, 8):
        name = f"Bank {bank}.jpg"
        if (out / name).exists() and not (destination / name).exists():
            shutil.copyfile(out / name, destination / name)
    for stem in BASELINE_SUBJECTS:
        for key in ("quiet", "hit", "later", "a", "b"):
            name = f"{stem}Lens-{key}.jpg"
            if not (destination / name).exists():
                shutil.copyfile(out / "frames" / name, destination / name)


def changed_material_sheet(out):
    """Show the reviewer the two matched frames that bear on each repair."""
    from orchard_revision_review import sheet

    frames = [
        ("BathyalEngine", "Bathyal Engine", "a", "b"),
        ("DuneFreight", "Dune Freight", "a", "b"),
        ("CloudCityArchive", "Brown Smoke", "a", "b"),
        ("Relief", "Relief", "a", "b"),
        ("Aurelia", "Aurelia", "a", "b"),
        ("QuarryHall", "Dark Buildup", "a", "b"),
        ("AsteroidFoundry", "Asteroid Foundry", "quiet", "hit"),
        ("MyceliumRelay", "Mycelium Relay", "quiet", "hit"),
    ]
    rows = []
    for stem, title, first, second in frames:
        row = []
        for directory, edition in (("first-pass", "First"), ("frames", "Current")):
            for key in (first, second):
                with Image.open(out / directory / f"{stem}Lens-{key}.jpg") as image:
                    row.append((np.array(image), f"{title} / {edition} / {key.capitalize()}"))
        rows.append(row)
    sheet(out / "Material revisions.jpg", rows)


def compare_revisions(out, subjects):
    """Compile both editions to isolated paths, then draw the same native fixtures."""
    from orchard_revision_review import sheet

    out.mkdir(parents=True, exist_ok=True)
    rows = []
    findings = {}
    with tempfile.TemporaryDirectory() as workspace, OffscreenRenderer(accelerated=True) as gpu:
        for stem in subjects:
            folder = "archive" if stem in ARCHIVE_REVISIONS else "shaders"
            old = compile_lens(show.EDITION4 / folder / (stem + ".fs"), Path(workspace) / "first")
            new = compile_lens(show.EDITION5 / folder / (stem + ".fs"), Path(workspace) / "current")
            states = fixtures(json.loads(HEADER.match(new.read_text())[1]))
            sequence = ["quiet", "hit", "later", "quiet", "a", "b", "quiet", "quiet", "next_1"]
            findings[stem] = {}
            pair = []
            for label, source in (("First", old), ("Current", new)):
                frames = gpu.render(source, [states[key] for key in sequence], size=SIZE)
                findings[stem][label] = {
                    "shader_sha256": digest(source),
                    "repeat": [difference(frames[0], frames[j]) for j in (3, 6, 7)],
                    "hit": difference(frames[0], frames[1]),
                    "clock": difference(frames[0], frames[2]),
                    "next": difference(frames[0], frames[-1]),
                    "white_max": round(max(float((frame.min(axis=2) >= 250).mean()) for frame in frames), 5),
                }
                pair.append(frames)
            findings[stem]["revision_at_rest"] = difference(pair[0][0], pair[1][0])
            display = 2 if stem in LANDSCAPE_REVISIONS else 1
            tag = "Quiet +1.8s" if display == 2 else "Hit"
            rows.append(
                [
                    (pair[0][0], f"{stem} / first quiet"),
                    (pair[0][display], f"First / {tag}"),
                    (pair[1][0], f"{stem} / current quiet"),
                    (pair[1][display], f"Current / {tag}"),
                ]
            )
            print(stem, findings[stem], flush=True)
    sheet(out / "Revision comparison.jpg", rows)
    (out / "revision-comparison.json").write_text(json.dumps(findings, indent=2) + "\n")


def freight_framing(out):
    """Measure both neutral compositions in the native vehicle-ID buffer."""
    from orchard_revision_review import sheet

    times = (0.0, 2.0, 4.0, 7.25, 9.05, 11.0, 14.0, 19.0, 23.0, 32.0, 41.0, 59.0, 77.0)
    out.mkdir(parents=True, exist_ok=True)
    reports = []
    with tempfile.TemporaryDirectory() as temp, OffscreenRenderer(accelerated=True) as gpu:
        current = compile_lens(show.EDITION5 / "shaders/DuneFreight.fs", Path(temp) / "current")
        first = Path(temp) / "first.fs"
        source = current.read_text()
        before = source.replace(
            "#define lensX freightHorizontalCenter()", "// Original centered crossing camera"
        )
        if before == source:
            raise ValueError("Missing Dune framing control")
        first.write_text(before)
        # Dune shares local surface plates with the compiled baseline.
        for item in (Path(temp) / "current").glob("*.png"):
            shutil.copyfile(item, Path(temp) / item.name)
        material = fixtures(json.loads(HEADER.match(source)[1]))
        states = [
            {**material["a" if face == 0 else "b"], "motionClock": t, "depthView": 2}
            for face in (0, 1)
            for t in times
        ]
        unchanged = [{**material["a"], "depthView": 2, "lensZoom": z} for z in (0.0, 0.18, 1.0)]
        for name, shader in (("First", first), ("Current", current)):
            frames = gpu.render(shader, states + unchanged, size=SIZE)
            poses = []
            for state, frame in zip(states, frames):
                y, x = np.where(frame[:, :, 0] > 127)
                limits = [int(x.min()), int(y.min()), int(x.max()), int(y.max())]
                margin = min(limits[0], limits[1], SIZE[0] - 1 - limits[2], SIZE[1] - 1 - limits[3])
                poses.append(
                    dict(face=state["opposite"], clock=state["motionClock"], bounds=limits, margin=margin)
                )
            unchanged_hashes = [
                hashlib.sha256(frame.tobytes()).hexdigest() for frame in frames[len(states) :]
            ]
            reports.append(dict(variant=name, poses=poses, endstop_hashes=unchanged_hashes))
        if reports[0]["endstop_hashes"] != reports[1]["endstop_hashes"]:
            raise ValueError("The zero, surveyed road camera or close end stop changed")
        pose_frames = [{**material[k], "motionClock": 7.25} for k in ("a", "b")]
        rows = []
        for name, shader in (("First", first), ("Current", current)):
            colors = gpu.render(shader, pose_frames, size=SIZE)
            rows.append(
                [(frame, f"Dune Freight / {name} / {pose}") for frame, pose in zip(colors, ("A", "B"))]
            )
        sheet(out / "Dune neutral framing.jpg", rows)
    (out / "freight-framing.json").write_text(json.dumps(reports, indent=2) + "\n")
    for result in reports:
        atlas = [x for x in result["poses"] if x["clock"] == 7.25]
        print(
            result["variant"],
            "minimum margin",
            min(p["margin"] for p in result["poses"]),
            "atlas poses",
            atlas,
        )
    if min(p["margin"] for p in reports[-1]["poses"]) < 8:
        raise ValueError("A neutral vehicle pose falls inside the eight-pixel margin")


def verify_artifacts(out):
    """Validate all evidence against the freshly compiled production graph, textures and image dimensions."""
    report = json.loads((out / "audit.json").read_text())
    if report.get("project_sha256") != digest(PRODUCTION):
        raise ValueError("The show has been rebuilt since this audit. Run the cached native sweep.")
    for stem, result in report["generators"].items():
        shader = ROOT / result["shader"]
        if digest(shader) != result["sha256"]:
            raise ValueError(f"{stem} changed since its native capture")
        header = json.loads(HEADER.match(shader.read_text())[1])
        assets = {v["PATH"]: digest(shader.parent / v["PATH"]) for v in header.get("IMPORTED", {}).values()}
        if assets != result["assets"]:
            raise ValueError(f"{stem} imported assets changed since capture")
        for label in ("a", "b", "middle", "quiet", "hit", "later"):
            frame = out / "frames" / f"{shader.stem}-{label}.jpg"
            with Image.open(frame) as image:
                if image.size != SIZE:
                    raise ValueError(f"Wrong frame dimensions in {frame.name}")
    print(
        f"Production SHA, compiled generators, imported assets and {len(report['generators']) * 6} frames verified."
    )


def measured(routes, out, force, only=()):
    out.mkdir(parents=True, exist_ok=True)
    images = out / "frames"
    images.mkdir(exist_ok=True)
    report = out / "audit.json"
    retain_first_pass(out)
    prior = json.loads(report.read_text()) if report.exists() else {}
    index = prior.get("generators", {}) if prior.get("fixture_version") == VERSION else {}
    production_sha = digest(PRODUCTION)
    wanted = set(only)
    valid = {g["stem"] for route in routes for g in route["generators"]}
    if wanted - valid:
        raise ValueError(f"Unknown generator names: {sorted(wanted - valid)}")
    if wanted and valid - wanted - set(index):
        raise ValueError("Render a complete atlas before using --only")
    results = {}

    def save(items):
        data = dict(
            fixture_version=VERSION,
            project_sha256=production_sha,
            size=SIZE,
            clock=TIME,
            opposite=OPPOSITE,
            adjacent_hz=30,
            thresholds={
                "opposite_min_rgb": 1,
                "music_min_rgb": 0.35,
                "clock_min_rgb": 0.4,
                "consecutive_min_max_rgb": 0.045,
                "jump_rgb": 12,
                "jump_over_median": 3.5,
                "near_white_share": 0.075,
                "near_black_share": 0.9,
            },
            generators=items,
        )
        temp = report.with_suffix(".tmp")
        temp.write_text(json.dumps(data, indent=2) + "\n")
        temp.replace(report)

    with OffscreenRenderer(accelerated=True) as gpu:
        for route in routes:
            for g in route["generators"]:
                stem = g["stem"]
                fs = OPTICS / (stem + "Lens.fs")
                header = json.loads(HEADER.match(fs.read_text())[1])
                assets = {
                    v["PATH"]: digest(fs.parent / v["PATH"]) for v in header.get("IMPORTED", {}).values()
                }
                sha = digest(fs)
                cached = index.get(stem, {})
                complete = all(
                    (images / (fs.stem + "-" + key + ".jpg")).is_file()
                    for key in ("a", "b", "middle", "quiet", "hit", "later")
                )
                if wanted and stem not in wanted:
                    if not complete or cached.get("sha256") != sha or cached.get("assets") != assets:
                        raise ValueError(
                            f"Unselected generator {stem} has stale or missing evidence. Include it or run without --only."
                        )
                    result = cached
                elif (
                    not force
                    and not wanted
                    and cached.get("sha256") == sha
                    and cached.get("assets") == assets
                    and complete
                ):
                    result = cached
                else:
                    result = dict(
                        shader=fs.relative_to(ROOT).as_posix(),
                        sha256=sha,
                        assets=assets,
                        bank=route["bank_name"],
                        route=route["title"],
                        role=g["role"],
                        **audit(gpu, fs, images),
                    )
                results[stem] = result
                print(f"{len(results):02}/53 {stem}: {result['flags']}", flush=True)
                # Retain unvisited cached entries if interrupted during a small repair.
                if len(results) % 5 == 0:
                    save({**index, **results})
    save(results)
    proof_sheets(routes, out)
    retain_first_pass(out)
    changed_material_sheet(out)
    return results


def relative_link(out, destination):
    from os.path import relpath
    from urllib.parse import quote

    return quote(relpath(destination, out), safe="/")


def production_render_hash(project):
    """Tie filmed cue receipts to the actual shaders and their imported images."""
    root = mp.read(project)
    shaders = {
        (project.parent / node.get("isfFilename")).resolve()
        for node in root.findall(".//Node[@isfFilename]")
    }
    files = {project, *shaders}
    for shader in shaders:
        _, _, header = source_metadata(shader)
        files.update(imported_images(shader, header).values())
    manifest = {str(p.relative_to(ROOT)): digest(p) for p in files}
    return hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()


def recorded_cues(out):
    path = out / "performance.json"
    if not path.is_file():
        return {}
    report = json.loads(path.read_text())
    bridge = show.EDITION5 / "Night Orchard V MIDImix Audio Bridge.magic"
    if (not report.get("same_video") or report.get("production_sha256") != digest(bridge)
            or report.get("render_sha256") != production_render_hash(bridge)):
        return {}
    return report.get("cues", {})


def films(route, out, subject, live):
    bank = route["bank"]
    title = route["title"]
    music = show.SHOW / "review/local"
    if bank == 0:
        edition = music / "edition5"
        candidates = {
            "Destroyer Passage": [
                ("Solo eclipse drop", edition / "Destroyer eclipse drop with music.mp4"),
                ("Automatic eclipse", edition / "Destroyer solar eclipse with music.mp4"),
            ],
            "Echo Sounding": [("Walker comparison", edition / "Echo Sounding comparison with music.mp4")],
            "Dune Freight": [
                ("Road bend comparison", edition / "Dune Freight bend comparison with music.mp4")
            ],
        }.get(title, [])
        candidates += [
            ("Five-subject music rehearsal", edition / "Cinema performance with music.mp4"),
            ("Tracked silent take", show.EDITION5 / "review/Cinema performance.mp4"),
        ]
    elif bank < 6:
        candidates = [
            ("Edition IV cue player", show.EDITION4 / "review/index.html"),
            ("Edition IV with music", music / "edition4/Space performance with music.mp4"),
        ]
    else:
        candidates = [
            ("Edition III chapter rehearsal", music / "edition3/Night Orchard with music.mp4"),
            ("Edition III macro rehearsal", show.EDITION3 / "review/Performance studies.mp4"),
        ]
    links = [
        {"label": label, "url": relative_link(out, path)} for label, path in candidates if path.is_file()
    ]
    cue = live.get("Bathyal Engine" if subject == "BathyalEngine" else title)
    checks = cue.get("checks", {}) if cue else {}
    # Seek links identify the recorded gesture as well as the selected picture.
    # The first live pass could report a route selection before its old frame cleared.
    if checks and all(checks.values()):
        start = cue["begin_sec"]
        for label, path in (
            ("Live bank cue", out / "Play the seven banks.mp4"),
            ("Live bank cue with music", music / "edition5/Play the seven banks with music.mp4"),
        ):
            if path.is_file():
                links.insert(0, {"label": label, "url": relative_link(out, path) + f"#t={start}"})
    return links


def playing_note(role, route):
    if role == "Archive":
        return (
            "Turn the bottom knob on strip 8 up to bring in the archive picture. "
            "Move fader 2 inside that picture. Return strip 8 to zero for the original."
        )
    if role == "Encounter":
        return (
            "On Destroyer Passage turn strip 1’s bottom knob past 70%. At 96% Bathyal Engine fills the frame. "
            "Hold the mantle in a quiet passage, then let the gills answer the next accent. Return below 70% for the ship."
        )
    if role == "Macro":
        latch = " Set the StudyFader global to 1 to hold the study while fader 2 plays both faces. Set it to −1 to restore automatic selection."
        if route["title"] == "Release":
            return (
                "Put fader 2 at B and turn Structure on strip 1 from 58% to 92% for the moon jellies. "
                "Below 52% Opposite the stage uses the wide subject. Lower Structure to return." + latch
            )
        return (
            "Put fader 2 at A and turn Structure on strip 1 from 58% to 92% for this study. "
            "The study fades as Opposite rises and the stage uses the wide subject above 52%. Lower Structure to return."
            + latch
        )
    if route["bank"] == 0:
        return (
            "Strip 8’s bottom knob brings in the science view. Return it to zero for the natural materials. "
            "Fader 3 controls the strength of the musical response."
        )
    if route["bank"] < 6:
        return route["structure"] + " Keep strip 8’s bottom knob down for the original."
    return "Center Structure for the wide scene and ride fader 2 through its two faces."


def solo_note(generator, route):
    title = generator["title"] if generator["role"] == "Encounter" else route["title"]
    if title == "Destroyer Passage":
        return "Solo holds totality. Release to uncover the sun in half a second as the ship keeps moving."
    sustained, release = materials.VOICES[title]
    return (
        f"Hold Solo to load the {sustained} input and release it to accent {release}. "
        "MaterialDepth sets the strength. Release the button before changing the route."
    )


def held_phrase_sheet(routes, metrics, out):
    from orchard_revision_review import sheet

    rows = []
    for route in routes:
        for generator in route["generators"]:
            measure = metrics[generator["stem"]]
            if "Inspect slow or stalled motion" not in measure["flags"]:
                continue
            label = generator["title"]
            row = []
            for key, state in (("quiet", "Quiet"), ("later", "Quiet +1.8 s"), ("hit", "Accent at 7.25 s")):
                with Image.open(out / "frames" / f"{generator['stem']}Lens-{key}.jpg") as frame:
                    row.append((np.array(frame), f"{label} / {state}"))
            rows.append(row)
    if rows:
        sheet(out / "Held phrases.jpg", rows)


def write_pages(routes, metrics, out):
    held_phrase_sheet(routes, metrics, out)
    live = recorded_cues(out)
    baseline = out / "first-pass.json"
    previous = json.loads(baseline.read_text())["generators"] if baseline.is_file() else {}
    data = []
    for r in routes:
        route = {**r, "generators": []}
        for source in r["generators"]:
            s = {**source}
            measured = metrics[s["stem"]]
            asset = ROOT / measured["shader"]
            s.update(
                tip=ALTERNATE_TIPS.get(s["stem"], r["tip"]),
                films=films(r, out, s["stem"], live),
                notes=playing_note(s["role"], r),
                solo=solo_note(s, r),
                shader=relative_link(out, asset),
                measures=measured["delta"],
                adjacent=measured["adjacent_rgb"],
                statistics=measured["statistics"],
                flags=measured["flags"],
                prefix="frames/" + asset.stem + "-",
            )
            old = previous.get(s["stem"], {})
            if old.get("flags") and old.get("sha256") != measured["sha256"]:
                s["firstFlags"] = old["flags"]
            if s["role"] == "Archive":
                s["credit"] = s["source"]["credit"]
                s["credits_url"] = relative_link(out, show.EDITION4 / "archive" / s["source"]["manifest"])
            route["generators"].append(s)
        data.append(route)
    summary = {
        "count": len(metrics),
        "repeat": sum(m["delta"]["repeat"]["max"] == 0 for m in metrics.values()),
        "flags": sum(bool(m["flags"]) for m in metrics.values()),
    }
    content = TEMPLATE.replace("/*ATLAS_DATA*/", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    content = content.replace("/*SUMMARY*/", json.dumps(summary)).replace(
        "%%GUIDE%%", relative_link(out, show.EDITION5 / "INSTRUMENT.md")
    )
    evidence = (
        ("Independent review", "REVIEW.md"),
        ("Held phrases", "Held phrases.jpg"),
        ("First measurements", "first-pass.json"),
        ("Motion and optics revisions", "Revision comparison.jpg"),
        ("Material revisions", "Material revisions.jpg"),
        ("Dune neutral framing", "Dune neutral framing.jpg"),
        ("Vehicle extents", "freight-framing.json"),
        ("Revision measurements", "revision-comparison.json"),
    )
    from urllib.parse import quote

    anchors = [f'<a href="{quote(file)}">{label}</a>' for label, file in evidence if (out / file).is_file()]
    content = content.replace("%%EVIDENCE%%", " · ".join(anchors))
    (out / "index.html").write_text(content)


TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Night Orchard V · Player’s atlas</title><style>
:root{color-scheme:dark;--black:#111513;--section:#191e1a;--text:#eeeee6;--ink:#aeb7ac;--line:#384139;--citrus:#d0de91;--max:1350px}
*{box-sizing:border-box}body{margin:0;background:var(--black);color:var(--text);font-family:Inter,"Helvetica Neue",Arial,sans-serif;line-height:1.45}
header,main,footer{max-width:var(--max);margin:auto;padding:22px clamp(16px,4vw,56px)}header{display:flex;justify-content:space-between;align-items:center;gap:15px;border-bottom:1px solid var(--line)}
header a,.resources a,footer a,details a{color:var(--citrus);text-underline-offset:4px}header strong{letter-spacing:.035em;font-size:17px}header span,small,.count{color:var(--ink)}h1,h2,h3,p{margin:0}
.mast{margin:12px 0 24px}.mast h1{font:normal clamp(40px,6vw,76px)/1 "Baskervville",Georgia,serif;letter-spacing:-.047em}.mast p{margin-top:9px;color:var(--ink)}
.banks,.variants,.views{display:flex;flex-wrap:wrap;gap:5px}button,select{font:inherit;color:var(--text);cursor:pointer}button{background:transparent;border:1px solid var(--line);border-radius:4px;padding:7px 11px;font-size:14px}
button:hover,button:focus-visible,a:focus-visible,summary:focus-visible{outline:2px solid var(--citrus);outline-offset:2px}button[aria-pressed="true"]{background:var(--citrus);border-color:var(--citrus);color:#152116}
.banks{padding:13px 0 15px;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.route-list{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:16px 0 21px}.route-list button{padding:0;border:1px solid var(--line);overflow:hidden;text-align:left;display:grid;background:var(--section)}
.route-list button img{width:100%;height:clamp(63px,8.7vw,114px);object-fit:cover}.route-list button span{padding:7px 10px;font-size:14px;font-weight:600}.route-list button[aria-pressed="true"]{border-color:var(--citrus);color:var(--citrus)}.route-list button small{font-weight:normal;float:right;padding-left:4px}
.titlebar,.viewbar,.resources{display:flex;justify-content:space-between;align-items:baseline;gap:15px;flex-wrap:wrap}.titlebar h2{font:normal clamp(28px,4.4vw,55px)/1.08 "Baskervville",Georgia,serif;letter-spacing:-.03em}
.titlebar{margin-bottom:10px}.viewbar{margin:18px 0 8px}.caption{font-size:13px;color:var(--ink)}.frames{display:grid;grid-template-columns:1fr 1fr;gap:10px}
figure{margin:0;min-width:0}figure img{display:block;width:100%;aspect-ratio:16/9;object-fit:contain;background:#080b09}
figcaption{display:flex;justify-content:space-between;gap:10px;align-items:baseline;margin:5px 0 0;font-size:14px}.notes{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:24px 0}
h3{font-size:16px;margin-bottom:4px}.notes p,.resources,details{font-size:14px}.notes p{max-width:62ch}.notes p+p{margin-top:8px}
dl{display:flex;flex-wrap:wrap;gap:10px 28px;border-block:1px solid var(--line);padding:12px 0;margin:0}.metric{display:flex;flex-direction:column}dt{font-size:12px;color:var(--ink)}dd{margin:0;font:500 20px ui-monospace,monospace}
details{border-bottom:1px solid var(--line);padding:12px 0}summary{cursor:pointer;font-weight:600}details p{color:var(--ink);margin-top:7px;max-width:94ch}.resources{justify-content:flex-start;margin:13px 0 22px}.resources a{margin-right:11px}
footer{border-top:1px solid var(--line);font-size:13px;color:var(--ink)}.notice{color:#ebc88e}code{overflow-wrap:anywhere}
@media(max-width:720px){header,main,footer{padding:15px}.route-list{grid-template-columns:1fr 1fr;gap:6px}.route-list button img{height:65px}.notes{grid-template-columns:1fr;gap:13px}.frames{gap:4px}.titlebar{align-items:flex-start}.banks button,.views button,.variants button{padding:5px 7px;font-size:12px}figcaption{display:block;font-size:12px}figcaption small{display:block}}
</style></head><body><header><strong>Night Orchard V</strong><span>Magic Music Visuals / AKAI MIDImix</span></header><main>
<section class="mast"><h1>Player’s atlas</h1><p id="summary"></p></section>
<nav id="banks" class="banks" aria-label="Banks"></nav><nav id="routes" class="route-list" aria-label="Routes"></nav>
<section aria-label="Selected route"><div class="titlebar"><h2 id="heading"></h2><nav id="variants" class="variants" aria-label="Generator"></nav></div>
<p id="position" class="caption"></p><div class="viewbar"><nav class="views" id="views" aria-label="Frame comparison"></nav><div class="caption">Native generator frames · 480 × 270</div></div>
<div class="frames"><figure><img id="first"><figcaption><strong id="firstTitle"></strong><small id="firstTag"></small></figcaption></figure><figure><img id="second"><figcaption><strong id="secondTitle"></strong><small id="secondTag"></small></figcaption></figure></div>
<div class="notes"><div><h3>Play the phrase</h3><p id="tip"></p><p id="control"></p><p id="solo"></p></div><div><h3 id="sourceName"></h3><p id="desc"></p></div></div>
<dl id="metrics"></dl><p id="flag" class="caption notice"></p>
<details id="creditDetail"><summary>Artwork and source</summary><p id="credit"></p><div id="sourceLinks" class="resources"></div></details>
<details><summary>How the checks work</summary><p>Both faces use the same clock at 7.25 s and the same six audio values. Midpoint samples 38% Opposite. Quiet and Hit hold the camera, clock and Opposite fixed. The botanical hit includes 14 steps of the project’s two-mass spring equations at 120 Hz. The raw-audio measurement holds the springs still.</p><p>Motion compares six consecutive quiet frames at 30 Hz and a frame 1.8 s later. Repeat compares identical quiet inputs after all other fixtures. RGB values are mean absolute differences on a 0–255 scale. Each shader’s input values, source and texture hashes, clipping fractions and flag thresholds are in the audit. The images show each generator directly before focus, bloom, master grading and route blends. Archive and macro frames isolate their generators at both ends; their live selection controls are given above.</p><p id="priorFlags"></p><p id="auditSummary"></p></details>
<div id="film" class="resources"></div></section></main><footer><a href="%%GUIDE%%">Playing guide</a> · <a href="audit.json">Full measurements</a> · <a id="bankSheet">Bank contact sheet</a> · %%EVIDENCE%%</footer>
<script>
const routes=/*ATLAS_DATA*/;const totals=/*SUMMARY*/;
const banks=[...new Set(routes.map(r=>r.bank_name))];const positions=['0%','33%','67%','100%'];
const choices=[['Faces','a','b'],['To 38%','a','middle'],['Music','quiet','hit'],['Motion','quiet','later']];
const names={a:'Opposite 0%',b:'Opposite 100%',middle:'Opposite 38%',quiet:'Quiet',hit:'Musical accent',later:'Quiet +1.8 s'};
const tags={a:'7.25 s · bed',b:'7.25 s · bed',middle:'7.25 s · bed',quiet:'7.25 s · fixed sound',hit:'7.25 s · fixed clock',later:'9.05 s · fixed sound'};
const byId=id=>document.getElementById(id);
let selected=0,variant=0,view=0;
function button(label,active,fn){const el=document.createElement('button');el.type='button';el.textContent=label;el.setAttribute('aria-pressed',String(active));el.addEventListener('click',fn);return el}
function links(id,items){const box=byId(id);box.replaceChildren();for(const item of items){const a=document.createElement('a');a.href=item.url;a.textContent=item.label;box.append(a)}}
function select(route,source=0,comparison=0){selected=route;variant=source;view=comparison;history.replaceState(null,'','#'+[route+1,source+1,comparison+1].join('.'));render()}
function fromHash(){const hit=location.hash.slice(1).split('.').map(Number);if(hit[0]>=1&&hit[0]<=routes.length){
 selected=hit[0]-1;variant=(hit[1]>=1&&hit[1]<=routes[selected].generators.length)?hit[1]-1:0;view=(hit[2]>=1&&hit[2]<=choices.length)?hit[2]-1:0;}render()}
function render(){
 const route=routes[selected], gen=route.generators[variant];
 byId('summary').textContent=banks.length+' banks · '+routes.length+' routes · '+totals.count+' picture generators';
 byId('banks').replaceChildren(...banks.map((bank,i)=>button(bank,i===route.bank,()=>select(i*4))));
 const cards=routes.slice(route.bank*4,route.bank*4+4).map((r,i)=>{const card=button('',r===route,()=>select(r.bank*4+i));const img=document.createElement('img');img.src=r.generators[0].prefix+'a.jpg';img.alt='';const name=document.createElement('span');name.textContent=r.title;const pos=document.createElement('small');pos.textContent=positions[i];name.append(pos);card.append(img,name);return card});
 byId('routes').replaceChildren(...cards);
 byId('heading').textContent=gen.role==='Main'?route.title:gen.title;
 const bankAction=route.bank===0?'Opening bank':route.bank===6?'Bank Left once from opening':'Bank Right × '+route.bank+' from opening';
 byId('position').textContent=bankAction+' · '+route.bank_name+' · Fader 1 at '+positions[route.slot]+' · AutoDirector below halfway';
 byId('variants').replaceChildren(...route.generators.map((g,i)=>button(g.role==='Main'?'Main picture':g.role+' · '+g.title,i===variant,()=>select(selected,i,view))));
 byId('views').replaceChildren(...choices.map((c,i)=>button(c[0],i===view,()=>select(selected,variant,i))));
 for(const [index,id] of ['first','second'].entries()){const key=choices[view][index+1];let title=names[key];
 if(gen.role==='Main'&&key==='a')title=route.a;if(gen.role==='Main'&&key==='b')title=route.b;
 byId(id).src=gen.prefix+key+'.jpg';byId(id).alt=gen.title+', '+title;byId(id+'Title').textContent=title;byId(id+'Tag').textContent=tags[key];}
 byId('tip').textContent=gen.tip;
 byId('control').textContent=gen.notes;byId('solo').textContent=gen.solo;byId('sourceName').textContent=gen.title;byId('desc').textContent=gen.description;
 const values=[['A → B',gen.measures.opposite.rgb],['Quiet → hit',gen.measures.music.rgb],['Quiet +1.8 s',gen.measures.clock.rgb],['Peak repeat error',gen.measures.repeat.max]];
 byId('metrics').replaceChildren(...values.map(([label,value])=>{const box=document.createElement('div');box.className='metric';const t=document.createElement('dt'),v=document.createElement('dd');t.textContent=label;v.textContent=Number.isInteger(value)?value:value.toFixed(2);box.append(t,v);return box}));
 byId('flag').textContent=gen.flags.length?'Review markers · '+gen.flags.join(' · '):'';
 byId('credit').textContent=(gen.credit||'Original artwork for Night Orchard.')+(gen.source?' '+gen.source.adaptation+' '+(gen.source.notice||''):'');
 const sources=[{label:'Compiled Magic shader',url:gen.shader}];if(gen.credits_url)sources.push({label:'Archive source record',url:gen.credits_url});links('sourceLinks',sources);
 byId('priorFlags').textContent=gen.firstFlags?'First-pass review markers · '+gen.firstFlags.join(' · '):'';
 byId('auditSummary').textContent=totals.repeat+' of '+totals.count+' generators repeated exactly in this capture. '+totals.flags+' have a numeric review marker.';
 links('film',gen.films);byId('bankSheet').href='Bank%20'+(route.bank+1)+'.jpg';
}
window.addEventListener('hashchange',fromHash);fromHash();
</script></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rerender even when the compiled shader and imported assets match",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        metavar="GENERATOR",
        help="Rerender these generator stems and preserve the other measured frames",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Check the audit against every production source, image, and texture",
    )
    parser.add_argument(
        "--pages-only", action="store_true", help="Rebuild the offline page from the completed audit"
    )
    parser.add_argument(
        "--check-browser",
        metavar="CHROMIUM",
        type=Path,
        help="Check the generated page in offline Chromium with Playwright installed",
    )
    parser.add_argument(
        "--compare-revisions",
        nargs="+",
        choices=LANDSCAPE_REVISIONS + ARCHIVE_REVISIONS + REPEAT_REVISIONS,
        help="Compare Edition IV and V source variants with exact native fixtures; no production rebuild required",
    )
    parser.add_argument(
        "--freight-framing",
        action="store_true",
        help="Verify the complete vehicle silhouette on Dune Freight at neutral zoom",
    )
    args = parser.parse_args()
    if args.freight_framing:
        freight_framing(args.out)
        return
    if args.compare_revisions:
        compare_revisions(args.out, args.compare_revisions)
        return
    routes = route_inventory()
    if args.pages_only:
        metrics = json.loads((args.out / "audit.json").read_text())["generators"]
    else:
        metrics = measured(routes, args.out, args.force, args.only or ())
    if args.verify or not args.pages_only:
        verify_artifacts(args.out)
    write_pages(routes, metrics, args.out)
    if args.verify or args.check_browser:
        verify_links(args.out)
    if args.check_browser:
        check_browser(args.out, routes, args.check_browser)
    print(args.out / "index.html")


def verify_links(out):
    """Check rendered local link targets and seek fragments against the recorded cue receipts."""
    from urllib.parse import unquote, urlparse
    import re

    html = (out / "index.html").read_text()
    data = json.loads(re.search(r"const routes=(.*?);const totals=", html, re.S)[1])
    cues = recorded_cues(out)
    route_times = set()
    for route in data:
        for generator in route["generators"]:
            name = "Bathyal Engine" if generator["stem"] == "BathyalEngine" else route["title"]
            for link in generator["films"]:
                target = urlparse(link["url"])
                if not (out / unquote(target.path)).is_file():
                    raise ValueError(f"{name} links to a missing film: {target.path}")
                if target.fragment:
                    cue = cues[name]
                    if target.fragment != f"t={cue['begin_sec']}":
                        raise ValueError(f"{name} links to the wrong live moment")
                    if not all(cue["checks"].values()):
                        raise ValueError(f"{name} links to an unverified live cue")
                    route_times.add((name, target.fragment))
    print(f"Local film links verified, including {len(route_times)} distinct recorded cue times.")


def check_browser(out, routes, executable):
    """Exercise file:// navigation without network or GPU; verify pixels from all seven banks."""
    import io
    from urllib.parse import unquote, urlparse
    from playwright.sync_api import sync_playwright

    errors = []
    counts = dict(generators=0, comparisons=0, pixel_checks=0)
    with sync_playwright() as driver:
        browser = driver.chromium.launch(
            executable_path=str(executable),
            headless=True,
            args=["--disable-gpu", "--allow-file-access-from-files"],
        )
        context = browser.new_context(offline=True, viewport={"width": 1440, "height": 960})
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((out / "index.html").resolve().as_uri())
        for href in page.locator("footer a[href]").evaluate_all("links=>links.map(link=>link.href)"):
            if not Path(unquote(urlparse(href).path)).is_file():
                raise AssertionError(f"Missing audit evidence: {href}")
        for route in routes:
            if route["slot"] == 0:
                page.locator("#banks button").nth(route["bank"]).click()
            page.locator("#routes button").nth(route["slot"]).click()
            for index, generator in enumerate(route["generators"]):
                page.locator("#variants button").nth(index).click()
                if page.locator("#heading").inner_text() != generator["title"]:
                    raise AssertionError(f"Wrong selected generator: {generator['title']}")
                counts["generators"] += 1
                for view in range(4):
                    page.locator("#views button").nth(view).click()
                    page.wait_for_function("""() => ['first','second'].every(id => {
                        const image=document.getElementById(id);
                        return image.complete && image.naturalWidth===480 && image.naturalHeight===270;
                    })""")
                    counts["comparisons"] += 1
                for href in page.locator("#film a,#sourceLinks a,#bankSheet").evaluate_all(
                    "links=>links.map(link=>link.href)"
                ):
                    if not Path(unquote(urlparse(href).path)).is_file():
                        raise AssertionError(f"Missing linked evidence: {href}")
                if route["slot"] == 0 and index == 0:
                    shot = Image.open(io.BytesIO(page.locator("#first").screenshot())).convert("RGB")
                    url = page.locator("#first").evaluate("image=>image.src")
                    with Image.open(unquote(urlparse(url).path)) as source:
                        a = np.asarray(shot.resize((60, 34), Image.Resampling.BOX)).astype(float)
                        b = np.asarray(source.resize((60, 34), Image.Resampling.BOX)).astype(float)
                    if np.abs(a - b).mean() > 4 or a.std() < 2:
                        raise AssertionError(
                            f"Displayed pixels differ from the selected frame: {route['title']}"
                        )
                    counts["pixel_checks"] += 1
        context.close()
        browser.close()
    if errors:
        raise AssertionError(errors)
    print("Offline Chromium passed", counts)


if __name__ == "__main__":
    main()
