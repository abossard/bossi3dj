"""Mocap Clips at capture speed: the sync Hit lands on its beat, Segments fit the Clip, joins decay to zero without
overshoot, travel spreads monotonically, planted feet are low and slow, poles turn smoothly, breathing vanishes at
the ends. No Blender.
Run: python3 -m unittest discover robot/build/tests"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mocap  # noqa: E402
import moves  # noqa: E402


class LayoutTests(unittest.TestCase):
    def test_sync_hit_on_its_beat(self):
        for clip in mocap.CLIPS.values():
            if clip.idle:
                continue
            hit, beat = clip.sync
            with self.subTest(clip=clip.name):
                self.assertEqual(mocap.hit_frame(clip, clip.hits[hit]), moves.beat_frame(beat))

    def test_segments_fit_with_room_to_settle(self):
        for clip in mocap.CLIPS.values():
            with self.subTest(clip=clip.name):
                self.assertGreaterEqual(mocap.layout(clip)[0], 0)
                if clip.idle:
                    self.assertEqual(clip.segments[0].frames, mocap.frames(clip))
                else:
                    self.assertGreaterEqual(mocap.tail(clip), mocap.TAIL_MIN)

    def test_hits_inside_their_segment(self):
        for clip in mocap.CLIPS.values():
            for h in clip.hits:
                seg = clip.segments[h.segment]
                with self.subTest(clip=clip.name, src=h.src):
                    self.assertTrue(seg.start <= h.src < seg.start + seg.frames)

    def test_timeline_covers_the_clip_once(self):
        for clip in mocap.CLIPS.values():
            tl = mocap.timeline(clip)
            with self.subTest(clip=clip.name):
                self.assertEqual(len(tl), mocap.frames(clip))
                self.assertEqual(sum(1 for k, _i in tl if 0 <= k < len(clip.segments)),
                                 sum(s.frames for s in clip.segments))

    def test_variants_share_their_base_way(self):
        for clip in mocap.CLIPS.values():
            if clip.variant_of:
                base = mocap.CLIPS[clip.variant_of]
                with self.subTest(clip=clip.name):
                    self.assertIsNone(base.variant_of)
                    self.assertEqual((clip.key_in, clip.key_out, clip.tier, clip.idle, clip.beats),
                                     (base.key_in, base.key_out, base.tier, base.idle, base.beats))

    def test_source_frame_wraps_a_loop(self):
        cases = [(mocap.Segment("x", 69, 58, 71), 0, 69), (mocap.Segment("x", 69, 58, 71), 3, 1),
                 (mocap.Segment("x", 10, 20), 5, 15)]
        for seg, i, want in cases:
            with self.subTest(seg=seg, i=i):
                self.assertEqual(mocap.source_frame(seg, i), want)


class CurveTests(unittest.TestCase):
    def test_decay_starts_at_offset_ends_at_zero(self):
        cases = [(0.1, 0.0, 8), (0.1, 0.02, 8), (-0.05, -0.01, 12), (0.0, 0.03, 10)]
        for x0, v0, T in cases:
            with self.subTest(x0=x0, v0=v0):
                self.assertAlmostEqual(mocap.decay(x0, v0, 0, T), x0)
                self.assertAlmostEqual(mocap.decay(x0, v0, 1e-4, T) - x0, v0 * 1e-4, places=6)
                self.assertEqual(mocap.decay(x0, v0, T, T), 0.0)

    def test_decay_toward_zero_never_overshoots(self):
        for x0, v0 in [(0.1, -0.05), (-0.2, 0.08)]:
            with self.subTest(x0=x0, v0=v0):
                vals = [mocap.decay(x0, v0, t / 4, 12) for t in range(49)]
                self.assertTrue(all(v * x0 >= -1e-12 for v in vals))

    def test_spread_rises_from_first_to_last(self):
        cases = [("even", [1.0] * 40, 5, 30), ("flight", [0.25] * 10 + [1.0] * 5 + [0.25] * 25, 2, 35)]
        for name, w, first, last in cases:
            s = mocap.spread(w, first, last)
            with self.subTest(case=name):
                self.assertEqual(s[first], 0.0)
                self.assertAlmostEqual(s[last], 1.0)
                self.assertTrue(all(b >= a for a, b in zip(s, s[1:])))

    def test_planted_is_low_and_slow(self):
        cases = [("standing", 0.018, 0.001, True), ("lifted", 0.06, 0.001, False),
                 ("skimming", 0.025, 0.08, False), ("shuffling", 0.02, 0.015, True)]
        for name, z, v, want in cases:
            with self.subTest(case=name):
                self.assertEqual(mocap.planted([z], [v]), [want])

    def test_step_lifts_before_it_travels(self):
        h, lift = mocap.step_curve(1 / 7)
        self.assertEqual(h, 0.0)
        self.assertGreater(lift, 0.4)
        self.assertAlmostEqual(mocap.step_curve(1.0)[0], 1.0)

    def test_breath_rests_at_the_ends(self):
        for n, cyc in [(58, 1), (116, 2)]:
            with self.subTest(n=n):
                self.assertAlmostEqual(mocap.breath(0, n, cyc), 0.0)
                self.assertAlmostEqual(mocap.breath(n - 1, n, cyc), 0.0)
                self.assertAlmostEqual(max(mocap.breath(f, n, cyc) for f in range(n)), 1.0, places=2)


class PoleTests(unittest.TestCase):
    def test_turns_smoothly_square_to_the_axis(self):
        n = 20
        axes = [(0.0, 0.0, 1.0)] * n
        dirs = [(1.0, 0.0, 0.0)] * 10 + [(-1.0, 0.0, 0.0)] * 10       # a pole pop
        out = mocap.smooth_dirs(dirs, [0.1] * n, axes, pinned=(0, n - 1))
        lim = mocap.SWIVEL_MAX_DEG + 1e-6
        self.assertEqual(out[0], dirs[0])
        self.assertEqual(out[-1], dirs[-1])
        for a, b in zip(out, out[1:]):
            with self.subTest(frame=out.index(b)):
                self.assertLessEqual(math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)))))),
                                     lim)
                self.assertAlmostEqual(b[2], 0.0)


if __name__ == "__main__":
    unittest.main()
