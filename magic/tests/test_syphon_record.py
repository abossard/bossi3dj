"""Regression for a stalled H.264 input pipe while Syphon continues to publish."""
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import syphon_record


class RecorderTiming(unittest.TestCase):
    def test_slow_encoder_cannot_delay_capture_or_backfill_future_frames(self):
        published = []
        recorded = []
        writer_blocked = threading.Event()
        sampled_during_stall = threading.Event()
        fps, count = 40, 36

        class SlowEncoder:
            def write(self, picture):
                recorded.append(picture)
                if len(recorded) == 3:
                    writer_blocked.set()
                    if not sampled_during_stall.wait(2):
                        raise AssertionError("Sampling blocked behind the encoder")

        def read_frame():
            timestamp = time.perf_counter()
            if writer_blocked.is_set() and not sampled_during_stall.is_set():
                published.append(timestamp)
                if len(published) == 5:
                    sampled_during_stall.set()
            # The sender itself stops for 180 ms following the encoder stall.
            if sampled_during_stall.is_set() and timestamp - published[-1] < .18:
                return None
            return timestamp

        initial = time.perf_counter() - .1
        with patch.object(syphon_record, "pump", time.sleep):
            start, seconds, fresh, timings, stats = syphon_record.wall_capture(
                read_frame, SlowEncoder(), initial, initial, fps, count)
        self.assertTrue(sampled_during_stall.is_set())
        self.assertAlmostEqual(seconds, count / fps, delta=.25)
        self.assertEqual(len(recorded), count)
        self.assertEqual(len(timings["frame_age_ms"]), count)
        self.assertEqual(len(timings["fresh_slots"]), fresh)
        self.assertGreaterEqual(stats["max_writer_lag_ms"], 45)
        self.assertGreaterEqual(max(timings["frame_age_ms"]), 150)
        for i, (picture, age) in enumerate(zip(recorded, timings["frame_age_ms"])):
            slot = start + i / fps
            self.assertLessEqual(picture, slot)
            self.assertAlmostEqual(age, (slot - picture) * 1000, delta=2)


if __name__ == "__main__":
    unittest.main()
