"""Reproduce both mechanical scene studies with an offscreen Apple GPU.

Run .venv/bin/python magic/showcase/edition5/review/Workshop/compare.py.
The two edition 4 shaders are the unmodified production baselines.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "magic")]
from night_orchard import FAMILY_PINS
from orchard_art_review import OffscreenRenderer, controls, measure
from orchard_cinema_review import strict
from orchard_lens import compile_lens
from orchard_revision_review import sheet


def change(a, b):
    return round(float(np.abs(a.astype(float) - b).mean()), 4)


def header(path):
    return json.loads(path.read_text().split("*/", 1)[0][2:])


def photograph(seconds, face, zoom=.5):
    return dict(controls(6.22, face), motionClock=seconds, lensZoom=zoom)


def make(out):
    out.mkdir(parents=True, exist_ok=True)
    comparisons, contact, controls_record = [], [], {}
    with tempfile.TemporaryDirectory() as temp, OffscreenRenderer(accelerated=True) as gpu:
        for name, faces in (("GravityLoom", ("Mill", "Silk")),
                            ("ClockworkEclipse", ("Orrery", "Observatory"))):
            paths = [ROOT / f"magic/showcase/edition{v}/shaders/{name}.fs" for v in (4, 5)]
            assert header(paths[0])["INPUTS"] == header(paths[1])["INPUTS"]
            assert [item["NAME"] for item in header(paths[1])["INPUTS"]] == [*FAMILY_PINS, "structure"]
            strict(paths)
            for version, path in zip((4, 5), paths):
                optic = compile_lens(path, Path(temp) / str(version))
                frames = gpu.render(optic, [photograph(6.22, f) for f in (0, .5, 1)])
                comparisons.append([(image, f"Edition {version}  /  {name}  /  {label}")
                                    for image, label in zip(frames, (faces[0], "Handoff", faces[1]))])
            studies = [(photograph(6.22, 0, .18), "wide mill" if name == "GravityLoom" else "wide orrery"),
                       (photograph(8.22, 0), "two seconds later"),
                       (photograph(6.22, 1) | {"structure": .05}, "low structure"),
                       (photograph(6.22, 1) | {"structure": .95}, "high structure")]
            frames = gpu.render(optic, [state for state, _ in studies])
            contact.append([(image, f"{name}  /  {label}") for image, (_, label) in zip(frames, studies)])
            base = photograph(6.22, .5)
            names = [*FAMILY_PINS, "structure"]
            variations = [base | {pin: value} for pin in names for value in
                          ((6.22, 8.22) if pin == "motionClock" else (.10, .90))]
            changes = gpu.render(optic, variations)
            quiet = dict.fromkeys(("bass", "kick", "snare", "hats", "energy"), .02)
            hit = dict.fromkeys(quiet, .92)
            checks = [photograph(6.22, f) | delta for f in (0, 1) for delta in
                      ({}, {"TIME": 999.}, {"motionClock": 8.22}, quiet, hit)]
            native = gpu.render(optic, checks)
            around = {}
            for offset, key in ((0, "A"), (5, "B")):
                a, repeat, travel, hush, accent = native[offset:offset+5]
                around[key] = {"still": measure(a), "independent_host_time": change(a, repeat),
                               "two_seconds": change(a, travel), "quiet_to_hit": change(hush, accent)}
                assert np.array_equal(a, repeat)
            controls_record[name] = {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "shader": str(path.relative_to(ROOT)), "checks": around,
                "renderer": gpu.renderer_name,
                "midpoint_rgb_mean_control_delta": {pin: change(changes[2*i], changes[2*i+1])
                                                    for i, pin in enumerate(names)},
            }
    sheet(out / "Workshop editions.jpg", comparisons)
    sheet(out / "Workshop controls.jpg", contact)
    (out / "measurements.json").write_text(json.dumps(controls_record, indent=2) + "\n")
    print(out / "measurements.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=Path(__file__).resolve().parent, type=Path)
    make(parser.parse_args().out)
