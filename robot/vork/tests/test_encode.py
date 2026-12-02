"""Pure parts of the vork encode step: Manifest quality, sheet frames, Depth and Shadow Pass values. No vork, no GPU.
Run: .venv/bin/python -m unittest discover robot/vork/tests"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from robot.vork import encode  # noqa: E402


def manifest(*qualities):
    return {"quality": "low", "clips": [{"id": "c%d" % i, "quality": q} for i, q in enumerate(qualities)]}


class ManifestQualityTests(unittest.TestCase):
    def test_update(self):
        cases = [("one of two", manifest("low", "low"), ["c0"], ["high", "low"], "mixed"),
                 ("all", manifest("low", "low"), ["c0", "c1"], ["high", "high"], "high"),
                 ("missing means high", {"clips": [{"id": "c0"}, {"id": "c1", "quality": "low"}]}, ["c1"], [None, "high"], "high")]
        for name, before, ids, clips, top in cases:
            with self.subTest(case=name):
                after = encode.update_manifest_quality(before, ids)
                self.assertEqual([c.get("quality") for c in after["clips"]], clips)
                self.assertEqual(after["quality"], top)

    def test_unknown_clip(self):
        with self.assertRaises(ValueError):
            encode.update_manifest_quality(manifest("low"), ["nope"])


class SheetFrameTests(unittest.TestCase):
    def test_select(self):
        cases = [("no hits", 116, [], 4, [0, 23, 46, 69, 92, 115]),
                 ("hit near end", 10, [8], 0, [0, 8, 9]),
                 ("hit plus 2 inside", 10, [3], 0, [0, 3, 5, 9]),
                 ("empty", 0, [1], 4, [])]
        for name, n, hits, steps, want in cases:
            with self.subTest(case=name):
                self.assertEqual(encode.select_sheet_frames(n, hits, even_steps=steps), want)


class PassValueTests(unittest.TestCase):
    def test_depth(self):
        cases = [("metres over 20", 5.0, 255, 0.25), ("clamped far", 30.0, 255, 1.0),
                 ("absent Android", 5.0, 0, 1.0), ("background inf", np.inf, 255, 1.0)]
        for name, z, alpha, want in cases:
            with self.subTest(case=name):
                got = encode.encode_depth_normalized(np.array([[z]]), np.array([[alpha]], np.uint8))
                self.assertAlmostEqual(float(got[0, 0]), want, places=6)

    def test_shadow(self):
        cases = [("unshadowed", 1.0, 1.0), ("noise above 1", 1.3, 1.0), ("inside noise floor", 0.996, 1.0),
                 ("full shadow", 0.0, 0.0), ("half", 0.5, 0.5 / 0.995)]
        for name, ratio, want in cases:
            with self.subTest(case=name):
                c = np.array([[ratio]], np.float32)
                self.assertAlmostEqual(float(encode.process_shadow_catcher(c, c, c)[0, 0]), want, places=5)


if __name__ == "__main__":
    unittest.main()
