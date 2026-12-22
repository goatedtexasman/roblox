"""Tests for calibrate.py's pure helpers (no windows opened).

Run: python tests/test_calibrate.py   or   python -m pytest tests/test_calibrate.py
"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import calibrate as cal  # noqa: E402
from config import Config  # noqa: E402


class TestScale(unittest.TestCase):
    def test_fit_scale_no_upscale(self):
        self.assertEqual(cal.fit_scale(800, 600, 1920, 1080), 1.0)

    def test_fit_scale_limits_by_tighter_axis(self):
        self.assertAlmostEqual(cal.fit_scale(2000, 1000, 1000, 1000), 0.5)
        self.assertAlmostEqual(cal.fit_scale(1000, 2000, 1000, 1000), 0.5)

    def test_fit_scale_degenerate(self):
        self.assertEqual(cal.fit_scale(0, 0, 100, 100), 1.0)

    def test_roundtrip(self):
        s = 0.5
        dx, dy = cal.to_display(300, 200, s)
        self.assertEqual((dx, dy), (150, 100))
        self.assertEqual(cal.to_image(dx, dy, s, 1000, 1000), (300, 200))

    def test_to_image_clamps(self):
        self.assertEqual(cal.to_image(-5, 9999, 0.5, 100, 50), (0, 49))


class TestRect(unittest.TestCase):
    def test_normalize_any_corner_order(self):
        self.assertEqual(cal.normalize_rect(10, 20, 4, 5), [4, 5, 7, 16])
        self.assertEqual(cal.normalize_rect(4, 5, 10, 20), [4, 5, 7, 16])

    def test_normalize_min_size(self):
        self.assertEqual(cal.normalize_rect(3, 3, 3, 3), [3, 3, 1, 1])

    def test_normalize_clips(self):
        self.assertEqual(cal.normalize_rect(-10, -10, 500, 5, 100, 50), [0, 0, 100, 6])

    def test_crop_and_offset(self):
        img = np.arange(10 * 20 * 3, dtype=np.uint8).reshape(10, 20, 3)
        c = cal.crop(img, [2, 3, 5, 4])
        self.assertEqual(c.shape, (4, 5, 3))
        self.assertTrue((c == img[3:7, 2:7]).all())
        self.assertEqual(cal.crop(img, [15, 8, 10, 10]).shape, (2, 5, 3))
        self.assertEqual(cal.offset_rect([5, 6, 7, 8], (100, 200, 800, 600)), (105, 206, 7, 8))


class TestSample(unittest.TestCase):
    def test_median_ignores_outlier(self):
        img = np.full((10, 10, 3), (10, 20, 30), dtype=np.uint8)
        img[5, 5] = (255, 255, 255)
        self.assertEqual(cal.sample_patch(img, 5, 5), [10, 20, 30])

    def test_border_clip(self):
        img = np.zeros((4, 4, 3), dtype=np.uint8)
        img[0, 0] = img[0, 1] = img[1, 0] = (200, 100, 50)
        # patch at (0,0) is 2x2: three colored + one black -> median = colored
        self.assertEqual(cal.sample_patch(img, 0, 0), [200, 100, 50])

    def test_returns_python_ints(self):
        img = np.full((3, 3, 3), 7, dtype=np.uint8)
        v = cal.sample_patch(img, 1, 1)
        self.assertTrue(all(type(i) is int for i in v))

    def test_rgb_from_bgra(self):
        bgra = np.zeros((2, 2, 4), dtype=np.uint8)
        bgra[..., 0], bgra[..., 1], bgra[..., 2], bgra[..., 3] = 1, 2, 3, 255
        rgb = cal.to_rgb_array(bgra)
        self.assertEqual(rgb.shape, (2, 2, 3))
        self.assertEqual(rgb[0, 0].tolist(), [3, 2, 1])


class TestApply(unittest.TestCase):
    def test_only_calibrated_fields_and_save(self):
        cfg = Config(kp=2.5, reel_lost_frames=7)
        changed = cal.apply_calibration(cfg, {
            "reel_region": (1, 2, 3, 4),
            "fish_color": np.array([5, 6, 7]),
            "fish_tol": np.int64(30),
            "kp": 99.0,                 # not a calibrated field -> ignored
            "shake_region": None,       # None -> ignored
        })
        self.assertEqual(sorted(changed), ["fish_color", "fish_tol", "reel_region"])
        self.assertEqual(cfg.reel_region, [1, 2, 3, 4])
        self.assertEqual(cfg.fish_color, [5, 6, 7])
        self.assertEqual(cfg.kp, 2.5)
        self.assertIsNone(cfg.shake_region)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.json"
            cfg.save(p)  # must be JSON-serialisable (no numpy types)
            back = Config.load(p)
            self.assertEqual(back.reel_region, [1, 2, 3, 4])
            self.assertEqual(back.fish_tol, 30)
            self.assertEqual(back.reel_lost_frames, 7)


class TestFormat(unittest.TestCase):
    class S:
        def __init__(self, fish, bl, br, width=200):
            self.fish_x, self.bar_left, self.bar_right, self.width = fish, bl, br, width

    def test_none(self):
        self.assertEqual(cal.format_state(None), "no reel UI")

    def test_in_bar(self):
        self.assertIn("in_bar=yes", cal.format_state(self.S(50, 40, 60)))
        self.assertIn("in_bar=no", cal.format_state(self.S(10, 40, 60)))
        self.assertIn("in_bar=?", cal.format_state(self.S(None, 40, 60)))

    def test_fmt_rgb(self):
        self.assertEqual(cal.fmt_rgb([255, 0, 16]), "(255,  0, 16) #ff0010")


class TestCli(unittest.TestCase):
    def test_parser(self):
        a = cal.build_parser().parse_args(["--test", "--seconds", "3"])
        self.assertTrue(a.test)
        self.assertEqual(a.seconds, 3.0)
        a = cal.build_parser().parse_args([])
        self.assertEqual(a.delay, 5.0)
        self.assertIsNone(a.image)


if __name__ == "__main__":
    unittest.main(verbosity=2)
