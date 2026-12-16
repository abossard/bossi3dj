"""The verdict of tools/geometry_coverage.py fails on each planted fault. No GPU.

    GEOMETRY_COVERAGE_RUN=<run dir> .venv/bin/python three/scenes/synth_borg/tests/geometry_coverage_gates_test.py -v

GEOMETRY_COVERAGE_RUN (default project/geometry-coverage/artifacts/run-1) is a passing run of the command. Each case copies
the numbers of its geometry_coverage.json, plants one fault, and asks `verdicts` for the result: the passing copy must be met,
each fault must name the line that it breaks.
"""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

SCENE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(SCENE, "tools"))
import geometry_coverage as gc  # noqa: E402

RUN = os.environ.get("GEOMETRY_COVERAGE_RUN", os.path.join(SCENE, "project/geometry-coverage/artifacts/run-1"))


def first(report):
    return next(iter(report["poses"].values()))


FAULTS = {
    "a level draws one triangle less": ("counts_equal", lambda r: first(r)["counts"]["local"].update(equal=False, drawn=first(r)["counts"]["local"]["package"] - 1)),
    "the page shows another batch": ("counts_equal", lambda r: first(r)["counts"]["coarse"].update(equal=False, same_keys=False)),
    "a family changes no pixel": ("families_show", lambda r: [v["sets"]["family:globe"].update(shows=False) for v in r["poses"].values()]),
    "a hole in a flat frame": ("no_hole_below_horizon", lambda r: first(r)["holes"].update(flat1_holes=3)),
    "a pixel below the horizon with no front face": ("no_hole_below_horizon", lambda r: first(r)["holes"].update(front_holes=1)),
    "an all-black flat frame": ("no_hole_below_horizon", lambda r: first(r)["holes"].update(flat1_dark_px=first(r)["holes"]["below_horizon_px"])),
    "a hole in the coverage frame": ("no_hole_below_horizon", lambda r: first(r)["holes"].update(cover_holes=1)),
    "frustum culling hides pixels": ("no_hole_below_horizon", lambda r: first(r).update(culling_changed_px=7)),
    "a black area without verdict": ("no_hole_below_horizon", lambda r: first(r)["areas"].append({"area": "planted"})),
    "a batch that the camera sees is left out": ("rule_leaves_out_no_seen_batch", lambda r: first(r)["rule_oracle"]["coarse"].update(missing=1)),
    "a row without a crop": ("rows_shown", lambda r: [v["sets"][next(k for k in v["sets"] if k.startswith("row:"))].pop("crop", None) for v in r["poses"].values()]),
}


class Gates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(RUN, "geometry_coverage.json")) as f:
            cls.report = json.load(f)
        cls.package = gc.Package(gc.PACKAGE)
        cls.rows = gc.feature_rows()

    def verdict(self, change=None):
        report = copy.deepcopy(self.report)
        if change:
            change(report)
        return gc.verdicts(self.package, self.rows, [], [], report["poses"], report["aimed"])

    def test_passing_run_is_met(self):
        self.assertTrue(self.verdict()["met"])

    def test_each_fault_breaks_its_line(self):
        for name, (line, change) in FAULTS.items():
            with self.subTest(name):
                verdict = self.verdict(change)
                self.assertFalse(verdict["met"])
                self.assertFalse(verdict["lines"][line], f"{name}: line {line} still met")

    def numbers_with(self, plant):
        """pose_numbers on the frames of the pose `roof` of the run, with `plant(folder)` changing the copies of some of them."""
        pose = "roof"
        with tempfile.TemporaryDirectory() as tmp:
            for part in ("look", "flat", "first"):
                os.makedirs(os.path.join(tmp, part, pose))
                for name in os.listdir(os.path.join(RUN, part, pose)):
                    os.symlink(os.path.join(RUN, part, pose, name), os.path.join(tmp, part, pose, name))
            plant(tmp, pose)
            named, unique = gc.sets_of(self.package, self.rows)
            with open(os.path.join(RUN, "selected.json")) as f:
                selected = json.load(f)[pose]
            return gc.pose_numbers(gc.Path(tmp), self.package, selected, pose, named, unique)

    @staticmethod
    def paint(tmp, pose, part, name, box=None):
        """Replace a symlinked frame by a copy with `box` (x0, y0, x1, y1), or the whole frame, black."""
        path = os.path.join(tmp, part, pose, name)
        image = np.array(Image.open(path).convert("RGB"))
        os.remove(path)
        if box:
            image[box[1]:box[3], box[0]:box[2]] = 0
        else:
            image[:] = 0
        Image.fromarray(image).save(path)

    def test_planted_frames(self):
        """The same faults in the frames: the numbers come out of pose_numbers and the verdict breaks."""
        cases = {
            "the clean frames": (lambda tmp, pose: None, True),
            "an all-black flat frame": (lambda tmp, pose: self.paint(tmp, pose, "flat", "flat1.png"), False),
            "a one-sided back-face hole below the horizon": (lambda tmp, pose: [
                self.paint(tmp, pose, "look", "cover_front.png", (900, 500, 925, 525)), self.paint(tmp, pose, "flat", "flat1.png", (900, 500, 925, 525))], False),
            "a pixel block that no triangle covers": (lambda tmp, pose: [
                self.paint(tmp, pose, "flat", "cover_both.png", (900, 500, 925, 525))], False),
        }
        for name, (plant, met) in cases.items():
            with self.subTest(name):
                numbers = self.numbers_with(plant)
                verdict = gc.verdicts(self.package, self.rows, [], [], {"roof": numbers}, [])
                h = numbers["holes"]
                print(f"  {name}: dark {h['flat1_dark_px']} of {h['below_horizon_px']}, dark with no front face {h['flat1_holes']}, "
                      f"no front face {h['front_holes']}, no triangle {h['cover_holes']}, back faces only below the horizon {h['back_only_below_horizon_px']}"
                      f" -> line met {verdict['lines']['no_hole_below_horizon']}")
                self.assertEqual(verdict["lines"]["no_hole_below_horizon"], met, numbers["holes"])

    def test_row_without_selector_or_selector_without_row(self):
        for missing, stale in ((["a row"], []), ([], ["a selector"])):
            with self.subTest(missing=missing, stale=stale):
                report = copy.deepcopy(self.report)
                verdict = gc.verdicts(self.package, self.rows, missing, stale, report["poses"], report["aimed"])
                self.assertFalse(verdict["lines"]["rows_shown"])


if __name__ == "__main__":
    unittest.main()
