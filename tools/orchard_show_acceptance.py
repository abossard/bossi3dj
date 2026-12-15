"""Verify the current playable graph against the shared visual and rehearsal evidence."""

import hashlib
import json

import numpy as np
from PIL import Image
from orchard_revision_review import sheet

from orchard_cinema_review import strict
from orchard_instrument_atlas import OUTPUT, production_render_hash, verify_artifacts
from orchard_space_rehearsal import EDITION5
import magicproj as mp
import night_orchard as show

PRODUCTION = EDITION5 / "Night Orchard V MIDImix Audio Bridge.magic"


def read(path):
    return json.loads(path.read_text())


def preset_matches_project(project, preset):
    """Check the saved hardware readback against the current project's input and bindings."""
    knobs_and_faders = {
        "CC" + name: (name, "Control Change", number)
        for name, _, number in show.SURFACE
    }
    buttons = {
        name: (f"{'Mute' if index < 8 else 'Rec Arm'} {index % 8 + 1}", "Note Velocity", number)
        for index, (name, number) in enumerate(show.instrument.NOTES.items())
    }
    expected = {**knobs_and_faders, **buttons}
    controls = preset.get("controls", [])
    if (preset.get("endpoint") != "MIDI Mix"
            or preset.get("continuous") != 33 or len(knobs_and_faders) != 33
            or preset.get("programmable_buttons") != 16 or len(buttons) != 16):
        return False
    if (preset.get("matched") != 49 or len(controls) != 49
            or {row.get("global_name") for row in controls} != expected.keys()):
        return False
    layer = project.find(".//Layer[@name='MIDImix']")
    if layer is None:
        return False
    track = project.find(f".//Track[@id='{layer.get('trackID')}']")
    if (track is None or track.get("name") != preset["endpoint"]
            or track.get("channel") != "1" or track.get("isMidi") != "1" or track.get("isInput") != "1"):
        return False
    globals_by_name = {iv.get("name"): iv for iv in mp.global_ivs(project)}
    for row in controls:
        name = row["global_name"]
        control, kind, number = expected[name]
        wire = f"midi:MIDImix:{kind}:{number}"
        if (row.get("matched") is not True or row.get("channel") != 1 or row.get("control") != control
                or row.get("number") != number or row.get("project_binding") != wire
                or name not in globals_by_name or mp.describe_source(globals_by_name[name], project) != wire):
            return False
    return True


def run():
    project = mp.read(PRODUCTION)
    issues = mp.check(project, PRODUCTION.parent)
    if issues:
        raise ValueError(issues)
    shaders = sorted(
        {
            (PRODUCTION.parent / node.get("isfFilename")).resolve()
            for node in project.findall(".//Node[@isfFilename]")
        }
    )
    strict(shaders)
    verify_artifacts(OUTPUT)
    native = read(OUTPUT / "audit.json")["generators"]
    take = read(OUTPUT / "performance.json")
    eclipse = read(EDITION5 / "review/Destroyer eclipse drop.json")
    shadow = read(EDITION5 / "review/Eclipse shadow crossing.json")
    spring = read(OUTPUT / "Material gesture.json")
    preset = read(OUTPUT / "MIDImix preset.json")
    expected = {n for _, branch in show.banks_for_edition(5) for n in branch} | {
        "Bathyal Engine"
    }
    checks = {
        "physical_midimix_preset_matches_current_project": preset_matches_project(project, preset),
        "all_current_generators": len(native) == 53,
        "all_music_routes": expected == set(take.get("cues", {})),
        "verified_route_gesture_motion_and_alternate": all(
            all(row["checks"].values()) for row in take["cues"].values()
        ),
        "same_project": take["production_sha256"]
        == hashlib.sha256(PRODUCTION.read_bytes()).hexdigest(),
        "same_render_assets": take.get("render_sha256") == production_render_hash(PRODUCTION),
        "matching_tour_listening_copy": take["same_video"],
        "measured_source_timing_and_sound": bool(take.get("capture_checks"))
        and all(take["capture_checks"].values()),
        "real_time_recording": abs(
            take["syphon"]["acquisition_seconds"] - (take["syphon"]["frames"] - 1) / 24
        )
        < 0.6,
        "bit_exact_fixed_inputs": all(
            row["delta"]["repeat"]["max"] == 0 for row in native.values()
        ),
        "musical_eclipse": all(eclipse["checks"].values()),
        "moving_ground_shadow": all(shadow["checks"].values()),
        "local_material_gesture": spring["passed"],
    }
    result = dict(
        checks=checks,
        renderer="Magic routed output and matched native generator studies",
        glsl_programs=len(shaders),
        generators=len(native),
        routes=len(take["cues"]),
        midimix_preset={k: preset[k] for k in ("endpoint", "matched", "continuous", "programmable_buttons")},
        verification_sha256=take["production_sha256"],
        render_sha256=take.get("render_sha256"),
        syphon=take["syphon"],
        quiet_motion_notes={
            name: r["flags"] for name, r in native.items() if r["flags"]
        },
    )
    (OUTPUT / "acceptance.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if not all(checks.values()):
        raise SystemExit("The current tour has outstanding evidence")
    banks = show.banks_for_edition(5)
    selection = [
        ("Disco Jungle", 0, "Disco Jungle · holding SOLO"),
        ("Dune Freight", 0, "Dune Freight · the travelling crawler"),
        ("Peak", 1, "Peak · the opposed jaws"),
        ("Release", 2, "Release · the jellyfish study"),
    ]
    tiles = []
    for name, column, caption in selection:
        bank = next(i for i, (_, scenes) in enumerate(banks) if name in scenes)
        slot = banks[bank][1].index(name)
        with Image.open(OUTPUT / f"Live bank {bank + 1}.jpg") as picture:
            left, top = column * 480, slot * 303
            tile = picture.crop((left, top, left + 480, top + 270))
            tiles.append((np.asarray(tile), caption))
    sheet(OUTPUT / "The instrument on stage.jpg", [tiles[:2], tiles[2:]])


if __name__ == "__main__":
    run()
