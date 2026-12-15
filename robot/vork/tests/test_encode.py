"""Pure parts of the vork encode step: Manifest quality, sheet frames, Depth and Shadow Pass values. No vork, no GPU.
Run: .venv/bin/python -m unittest discover robot/vork/tests"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from robot.vork import encode, magic_composite as mc  # noqa: E402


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


class MaskCompensationTests(unittest.TestCase):
    def test_solid_pixels_within_one_code(self):
        cases = [
            ("pure black", (0.0, 0.0, 0.0)),
            ("deep shadow 1/255", (1.0 / 255.0, 2.0 / 255.0, 0.5 / 255.0)),
            ("dark metal", (0.06, 0.08, 0.11)),
            ("midtone", (0.42, 0.35, 0.28)),
            ("highlight midpoint t254", (0.996086, 0.996087, 0.99217)),
            ("pure white", (1.0, 1.0, 1.0)),
            ("saturated amber visor", (0.98, 0.45, 0.04)),
            ("cyan rim", (0.12, 0.78, 0.94)),
        ]
        bd = np.full((1, 1, 3), 0.37, dtype=np.float32)
        sh = np.ones((1, 1), dtype=np.float32)
        for name, rgb in cases:
            for fbo_8bit, limit in ((False, 1.0), (True, 1.5)):
                with self.subTest(case=name, fbo_8bit=fbo_8bit):
                    rgb_t = np.array([[rgb]], dtype=np.float32)
                    a_t = np.ones((1, 1), dtype=np.float32)
                    rgba8 = encode.compensate_mask_rgba8(rgb_t, a_t)
                    self.assertEqual(int(rgba8[0, 0, 3]), 255)
                    got = mc.composite_robot_magic(bd, sh, rgba8.astype(np.float32) / 255.0, fbo_8bit=fbo_8bit)[0, 0, :3]
                    err_255 = float(np.abs(got - rgb_t[0, 0]).max() * 255.0)
                    # Ideal float <= 0.998/255 (< 1/255); 8-bit UNORM FBO adds <= 0.43/255 rounding on Mask output
                    self.assertLessEqual(err_255, limit)

    def test_dense_solid_sweep_exact_bound(self):
        vals = np.linspace(0.0, 1.0, 2049, dtype=np.float32)
        rgb_t = np.stack([vals, vals, vals], axis=-1)[None, :, :]
        a_t = np.ones((1, len(vals)), dtype=np.float32)
        rgba8 = encode.compensate_mask_rgba8(rgb_t, a_t)
        bd = np.zeros_like(rgb_t)
        sh = np.ones((1, len(vals)), dtype=np.float32)
        for fbo_8bit, limit in ((False, 1.0), (True, 1.5)):
            with self.subTest(fbo_8bit=fbo_8bit):
                got = mc.composite_robot_magic(bd, sh, rgba8.astype(np.float32) / 255.0, fbo_8bit=fbo_8bit)[..., :3]
                max_err = float(np.abs(got - rgb_t).max() * 255.0)
                self.assertLessEqual(max_err, limit)

    def test_zero_alpha_and_subthreshold_leakage(self):
        cases = [
            ("exact zero", 0.0, (0.9, 0.4, 0.2)),
            ("denoiser 1/512 noise", 1.0 / 512.0, (1.0, 0.5, 0.1)),
            ("just below 0.5/255", 0.49 / 255.0, (0.8, 0.8, 0.8)),
        ]
        bd = np.array([[[0.2, 0.4, 0.6]]], dtype=np.float32)
        sh = np.ones((1, 1), dtype=np.float32)
        for name, a_val, rgb in cases:
            with self.subTest(case=name):
                rgba8 = encode.compensate_mask_rgba8(
                    np.array([[rgb]], dtype=np.float32),
                    np.array([[a_val]], dtype=np.float32),
                )
                self.assertEqual(tuple(int(x) for x in rgba8[0, 0]), (0, 0, 0, 0))
                for fbo_8bit in (False, True):
                    got = mc.composite_robot_magic(bd, sh, rgba8.astype(np.float32) / 255.0, fbo_8bit=fbo_8bit)[0, 0, :3]
                    want = np.round(bd[0, 0] * 255.0) / 255.0 if fbo_8bit else bd[0, 0]
                    self.assertLessEqual(float(np.abs(got - want).max()), 1e-6)

    def test_semi_transparent_edges_over_backgrounds(self):
        alphas = np.array([0.005, 0.02, 0.08, 0.25, 0.5, 0.75, 0.92, 0.99], dtype=np.float32)
        colors = np.array([
            [0.05, 0.06, 0.08],
            [0.35, 0.40, 0.45],
            [0.95, 0.45, 0.05],
            [0.15, 0.82, 0.95],
            [0.98, 0.98, 0.98],
        ], dtype=np.float32)
        aa, cc_idx = np.meshgrid(alphas, np.arange(len(colors)), indexing="ij")
        rgb_t = colors[cc_idx]
        rgba8 = encode.compensate_mask_rgba8(rgb_t, aa)
        bt = rgba8.astype(np.float32) / 255.0
        sh = np.ones_like(aa)
        backgrounds = [
            ("black", np.zeros_like(rgb_t)),
            ("white", np.ones_like(rgb_t)),
            ("greeble_mid", np.broadcast_to(np.array([0.15, 0.13, 0.11], dtype=np.float32), rgb_t.shape).copy()),
            ("greeble_floor_lit", np.broadcast_to(np.array([0.52, 0.45, 0.38], dtype=np.float32), rgb_t.shape).copy()),
        ]
        for bg_name, bd in backgrounds:
            intended = rgb_t * aa[..., None] + bd * (1.0 - aa[..., None])
            for fbo_8bit, limit_255 in ((False, 1.65), (True, 1.75)):
                with self.subTest(bg=bg_name, fbo_8bit=fbo_8bit):
                    got = mc.composite_robot_magic(bd, sh, bt, fbo_8bit=fbo_8bit)[..., :3]
                    max_err = float(np.abs(got - intended).max() * 255.0)
                    p95_err = float(np.percentile(np.abs(got - intended) * 255.0, 95))
                    self.assertLessEqual(max_err, limit_255)
                    self.assertLessEqual(p95_err, 1.0)

    def test_fbo8_premult_roundtrip_differs_from_float_on_low_alpha(self):
        # Verify fbo_8bit=True genuinely models Transparency(0)->Null 8-bit premult rounding
        beauty = np.array([[[200.0 / 255.0, 100.0 / 255.0, 50.0 / 255.0, 15.0 / 255.0]]], dtype=np.float32)
        m_float = mc.mask_self_use_alpha(beauty, fbo_8bit=False)
        m_fbo8 = mc.mask_self_use_alpha(beauty, fbo_8bit=True)
        # p_rgb = round([200, 100, 50] * 15 / 255) = round([11.76, 5.88, 2.94]) = [12, 6, 3]
        # out_rgb_p = round([12^2, 6^2, 3^2] / 255) = round([0.565, 0.141, 0.035]) = [1, 0, 0] / 255
        # out_a = round(15^2 / 255) = round(0.882) = 1 / 255
        self.assertAlmostEqual(float(m_fbo8[0, 0, 0]), 1.0 / 255.0, places=6)
        self.assertAlmostEqual(float(m_fbo8[0, 0, 1]), 0.0, places=6)
        self.assertAlmostEqual(float(m_fbo8[0, 0, 3]), 1.0 / 255.0, places=6)
        self.assertGreater(float(np.abs(m_fbo8 - m_float).max()), 1e-4)


if __name__ == "__main__":
    unittest.main()
