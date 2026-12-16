"""The verdict of tools/geometry_coverage.py fails on each planted fault. No GPU.

    GEOMETRY_COVERAGE_RUN=<run dir> .venv/bin/python three/scenes/synth_borg/tests/geometry_coverage_gates_test.py -v

GEOMETRY_COVERAGE_RUN (default project/geometry-coverage/artifacts/run-1) is a passing run of the command. Each case copies
the numbers of its geometry_coverage.json, plants one fault, and asks `verdicts` for the result: the passing copy must be met,
each fault must name the line that it breaks.
"""
import copy
import json
import os
import sys
import unittest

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

    def test_row_without_selector_or_selector_without_row(self):
        for missing, stale in ((["a row"], []), ([], ["a selector"])):
            with self.subTest(missing=missing, stale=stale):
                report = copy.deepcopy(self.report)
                verdict = gc.verdicts(self.package, self.rows, missing, stale, report["poses"], report["aimed"])
                self.assertFalse(verdict["lines"]["rows_shown"])


if __name__ == "__main__":
    unittest.main()
