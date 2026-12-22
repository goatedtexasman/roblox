"""Tests for autodetect.py on synthetic frames laid out like the Fisch reel UI.

If calib_screenshot.png (a real capture, not committed) exists, it is checked too.
"""
import os
import sys
import time
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import autodetect  # noqa: E402
import vision  # noqa: E402
from config import Config  # noqa: E402

MARKER = autodetect.MARKER_COLOR
FISH = (67, 75, 91)
BAR = (241, 241, 241)


def make_frame(W=1200, H=900, bar_frac=(0.35, 0.65), fish_frac=0.5, bar_color=BAR,
               track_y=700, ui=True, seed=0, clutter=False):
    """A fake Roblox client area. Returns (img, info) with the true geometry."""
    rng = np.random.default_rng(seed)
    img = rng.integers(120, 200, size=(H, W, 3), dtype=np.int64)
    img[..., 1] -= 30                                   # pinkish textured ground
    info = {}
    if ui:
        cx = W // 2
        half = int(W * 0.2)
        tl, tr = cx - half, cx + half - 1
        th = 30
        y0, y1 = track_y, track_y + th
        # translucent textured track
        img[y0:y1, tl:tr + 1] = (img[y0:y1, tl:tr + 1] * 0.3).astype(np.int64)
        # mirrored end markers, just outside the track
        for x in (tl - 10, tr + 3):
            img[y0 + 10:y0 + 20, x:x + 8] = MARKER
        # flat player bar, slightly taller than the track
        tw = tr - tl + 1
        bl, br = tl + int(bar_frac[0] * tw), tl + int(bar_frac[1] * tw)
        img[y0 - 2:y1 + 2, bl:br] = bar_color
        # grey arrow icons in the bar's middle rows
        img[y0 + 8:y0 + 22, bl + 15:bl + 35] = (133, 134, 136)
        # fish line crossing the whole bar height
        fx = tl + int(fish_frac * tw)
        img[y0 - 8:y1 + 8, fx - 3:fx + 3] = FISH
        # progress bar below
        img[y1 + 30:y1 + 38, tl + 40:tl + 200] = (255, 255, 255)
        info = dict(tl=tl, tr=tr, bl=bl, br=br - 1, fx=fx - 0.5, bar_top=y0 - 2, bar_bot=y1 + 1)
    if clutter:
        # marker-coloured junk in the world that is not a mirrored pair
        img[500:520, 100:140] = MARKER
        img[560:566, 900:906] = MARKER
    return np.clip(img, 0, 255).astype(np.uint8), info


def analyze(img, geom):
    cfg = Config()
    autodetect.apply(cfg, geom)
    x, y, w, h = geom.region
    return vision.analyze_reel(img[y:y + h, x:x + w], cfg)


class TestAutodetect(unittest.TestCase):
    def check(self, img, info, geom):
        self.assertIsNotNone(geom)
        x, y, w, h = geom.region
        self.assertLessEqual(abs(x - info["tl"]), 3)
        self.assertLessEqual(abs(x + w - 1 - info["tr"]), 3)
        self.assertGreaterEqual(y, info["bar_top"])
        self.assertLessEqual(y + h - 1, info["bar_bot"])
        st = analyze(img, geom)
        self.assertIsNotNone(st)
        self.assertLessEqual(abs(st.fish_x + x - info["fx"]), 2)
        if info["bl"] >= x:
            self.assertLessEqual(abs(st.bar_left + x - info["bl"]), 2)
        if info["br"] <= x + w - 1:
            self.assertLessEqual(abs(st.bar_right + x - info["br"]), 2)

    def test_centered_bar(self):
        img, info = make_frame()
        geom = autodetect.detect_reel_ui(img)
        self.check(img, info, geom)
        self.assertEqual(geom.bar_color, list(BAR))
        self.assertEqual(geom.fish_color, list(FISH))
        self.assertTrue(geom.fish_found)

    def test_bar_at_edges(self):
        for bf in ((0.0, 0.3), (0.7, 1.0)):
            img, info = make_frame(bar_frac=bf, fish_frac=0.15 if bf[0] == 0 else 0.85)
            self.check(img, info, autodetect.detect_reel_ui(img))

    def test_fish_outside_bar(self):
        img, info = make_frame(bar_frac=(0.1, 0.4), fish_frac=0.8)
        self.check(img, info, autodetect.detect_reel_ui(img))

    def test_recoloured_bar(self):
        img, info = make_frame(bar_color=(90, 200, 120))
        geom = autodetect.detect_reel_ui(img)
        self.check(img, info, geom)
        self.assertEqual(geom.bar_color, [90, 200, 120])

    def test_other_resolutions(self):
        for W, H, ty in ((1920, 1080, 850), (800, 600, 470)):
            img, info = make_frame(W=W, H=H, track_y=ty)
            self.check(img, info, autodetect.detect_reel_ui(img))

    def test_no_ui(self):
        img, _ = make_frame(ui=False, clutter=True)
        self.assertIsNone(autodetect.detect_reel_ui(img))

    def test_clutter_with_ui(self):
        img, info = make_frame(clutter=True)
        self.check(img, info, autodetect.detect_reel_ui(img))

    def test_cropped_bottom_with_offset(self):
        img, info = make_frame()
        y_off = int(img.shape[0] * autodetect.SEARCH_FROM)
        geom = autodetect.detect_reel_ui(img[y_off:], y0=0)
        self.assertIsNotNone(geom)
        geom.region[1] += y_off
        self.check(img, info, geom)

    def test_speed(self):
        img, _ = make_frame(W=1920, H=1080, track_y=850)
        t = time.perf_counter()
        for _ in range(5):
            autodetect.detect_reel_ui(img)
        ms = (time.perf_counter() - t) * 200
        print("detect_reel_ui 1920x1080: %.1f ms" % ms)
        self.assertLess(ms, 120)

    @unittest.skipUnless(os.path.exists(os.path.join(HERE, "calib_screenshot.png")),
                         "no real screenshot")
    def test_real_screenshot(self):
        from PIL import Image
        img = np.asarray(Image.open(os.path.join(HERE, "calib_screenshot.png")).convert("RGB"))
        geom = autodetect.detect_reel_ui(img)
        self.assertIsNotNone(geom)
        st = analyze(img, geom)
        self.assertIsNotNone(st)
        self.assertIsNotNone(st.fish_x)
        self.assertIsNotNone(st.bar_left)
        print("real screenshot: region=%s fish=%.0f bar=%.0f..%.0f"
              % (geom.region, st.fish_x, st.bar_left, st.bar_right))


if __name__ == "__main__":
    unittest.main(verbosity=2)
