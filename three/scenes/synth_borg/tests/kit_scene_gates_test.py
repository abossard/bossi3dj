"""The gates of the kit-scene proof fail on each planted fault (review-1, finding 3). No GPU.

    KIT_SCENE_RUN=<run dir> .venv/bin/python three/scenes/synth_borg/tests/kit_scene_gates_test.py -v

KIT_SCENE_RUN (default project/kit-scene/artifacts/run-1) is a passing run of tools/kit_scene_proof.py. Each case copies its
JSON files to a temporary folder, plants one fault, and asks kit_scene_proof.verdict for the result: the passing copy
must give 0, each fault 1. A missing reference still must stop kit_scene_grab.numbers.
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

SCENE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(SCENE, "tools"))
import kit_scene_grab  # noqa: E402
import kit_scene_proof  # noqa: E402

RUN = os.environ.get("KIT_SCENE_RUN", os.path.join(SCENE, "project/kit-scene/artifacts/run-1"))
EXITS = {"build": 0, "unit": 0, "conformance": 0, "stills": 0, "grab": 0}


def edit(path, change):
    with open(path) as f:
        data = json.load(f)
    change(data)
    with open(path, "w") as f:
        json.dump(data, f)


def row(address):
    def change(conf):
        for r in conf["syphon_sweep"]["rows"]:
            if r["address"] == address:
                return r
    return change


def set_row(address, key, value):
    return lambda conf: row(address)(conf).__setitem__(key, value)


FAULTS = {
    "unit tests fail": ({"unit": 1}, None, None),
    "conformance exits 1": ({"conformance": 1}, None, None),
    "conformance pass false": ({}, "conformance.json", lambda c: c.__setitem__("pass", False)),
    "takeover not verified": ({}, "conformance.json", set_row("/vj/takeover", "verified", False)),
    "a row without effect": ({}, "conformance.json", set_row("/vj/hue", "verdict", "no_effect")),
    "stills exit 1": ({"stills": 1}, None, None),
    "a still not complete": ({}, "stills/orbit.json", lambda s: s["state"]["borg"].__setitem__("complete", False)),
    "a still with a console error": ({}, "stills/street.json", lambda s: s["errors"].append("planted")),
    "grab check fails": ({}, "grab/grab.json", lambda g: g.__setitem__("pass", False)),
}


class Gates(unittest.TestCase):
    def verdict(self, exits_change, file, change, remove=None):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ["conformance.json", "grab/grab.json"] + [f"stills/{p}.json" for p in kit_scene_proof.POSES]:
                os.makedirs(os.path.dirname(os.path.join(tmp, name)), exist_ok=True)
                shutil.copy(os.path.join(RUN, name), os.path.join(tmp, name))
            if file:
                edit(os.path.join(tmp, file), change)
            if remove:
                os.remove(os.path.join(tmp, remove))
            with contextlib.redirect_stdout(io.StringIO()):
                return kit_scene_proof.verdict(tmp, {**EXITS, **exits_change}, False)

    def test_passing_copy(self):
        self.assertEqual(self.verdict({}, None, None), 0)

    def test_faults(self):
        for name, (exits_change, file, change) in FAULTS.items():
            with self.subTest(name):
                self.assertEqual(self.verdict(exits_change, file, change), 1)
        with self.subTest("a still missing"):
            self.assertEqual(self.verdict({}, None, None, remove="stills/roof.json"), 1)

    def test_missing_reference_stops_the_grab_check(self):
        with self.assertRaises(SystemExit):
            kit_scene_grab.numbers(os.path.join(RUN, "grab/street.png"), None, os.path.join(RUN, "no-such-still.png"))


if __name__ == "__main__":
    unittest.main()
