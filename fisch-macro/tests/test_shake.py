"""Tests for shake.py on synthetic frames that mimic Fisch's SHAKE buttons."""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import shake  # noqa: E402


def background(W=1700, H=1400, kind="sand", seed=0):
    rng = np.random.default_rng(seed)
    if kind == "sand":
        img = np.stack([rng.integers(165, 200, (H, W)), rng.integers(125, 160, (H, W)),
                        rng.integers(160, 195, (H, W))], axis=2)
    else:  # dark water / night
        img = rng.integers(8, 28, (H, W, 3))
    return np.ascontiguousarray(img.astype(np.uint8))


def draw_button(img, cx, cy, r, text=True, ring=230, body_alpha=0.75):
    """Dark see-through disk, thin white ring, white 'SHAKE' text."""
    disk = np.zeros(img.shape[:2], np.uint8)
    cv2.circle(disk, (cx, cy), r + 6, 1, -1)
    img[disk == 1] = (img[disk == 1] * (1 - body_alpha)).astype(np.uint8)
    cv2.circle(img, (cx, cy), r, (ring, ring, ring), 2, lineType=cv2.LINE_AA)
    if text:
        cv2.putText(img, "SHAKE", (cx - int(0.72 * r), cy + int(0.16 * r)),
                    cv2.FONT_HERSHEY_SIMPLEX, r / 75.0, (240, 240, 240), 2, cv2.LINE_AA)
    return img


class TestShake(unittest.TestCase):
    def test_roblox_logo_corner_ignored(self):
        img = draw_button(background(W=1000, H=900), 40, 45, 25)
        self.assertEqual(shake.find_shake_buttons(img), [])

    def assertFound(self, found, cx, cy, r):
        self.assertTrue(found, "no button found")
        x, y, rr = found[0]
        self.assertLessEqual(abs(x - cx), 4)
        self.assertLessEqual(abs(y - cy), 4)
        self.assertLessEqual(abs(rr - r), 6)

    def test_button_on_sand(self):
        img = draw_button(background(), 500, 900, 70)
        self.assertFound(shake.find_shake_buttons(img), 500, 900, 70)

    def test_button_on_dark(self):
        img = draw_button(background(kind="dark"), 530, 310, 70, body_alpha=0.6)
        self.assertFound(shake.find_shake_buttons(img), 530, 310, 70)

    def test_faint_ring_still_found(self):
        img = draw_button(background(kind="dark"), 800, 600, 65, ring=150)
        self.assertFound(shake.find_shake_buttons(img), 800, 600, 65)

    def test_fading_ring_without_text_ignored(self):
        img = draw_button(background(), 400, 500, 100, text=False, ring=200)
        self.assertEqual(shake.find_shake_buttons(img), [])

    def test_live_button_next_to_fading_ring(self):
        img = draw_button(background(), 400, 500, 100, text=False, ring=200)
        img = draw_button(img, 1100, 800, 70)
        self.assertFound(shake.find_shake_buttons(img), 1100, 800, 70)

    def test_no_button(self):
        img = background()
        # white things that are not buttons: chat text, a filled white disc, a bar
        cv2.putText(img, "[System] someone caught a fish!", (20, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        cv2.circle(img, (900, 300), 60, (250, 250, 250), -1)
        img[1200:1230, 500:1200] = 241
        self.assertEqual(shake.find_shake_buttons(img), [])

    def test_sizes(self):
        for H, r in ((800, 40), (1080, 55), (1400, 75)):
            img = draw_button(background(W=int(H * 1.3), H=H), H // 2, H // 3, r)
            self.assertFound(shake.find_shake_buttons(img), H // 2, H // 3, r)

    def test_quest_line_through_ring(self):
        """A white quest-list separator crossing the ring."""
        img = background(kind="dark")
        draw_button(img, 500, 600, 70)
        cv2.line(img, (300, 640), (560, 640), (235, 235, 235), 2)
        self.assertFound(shake.find_shake_buttons(img), 500, 600, 70)

    def test_sparkles_touching_ring(self):
        """Whitish particles or a name tag touching the ring."""
        img = background(kind="dark")
        draw_button(img, 700, 500, 70)
        rng = np.random.default_rng(1)
        for _ in range(250):
            a = rng.uniform(2.2, 4.0)
            d = rng.uniform(66, 105)
            x, y = int(700 + d * np.cos(a)), int(500 + d * np.sin(a))
            cv2.line(img, (x, y), (x + int(rng.integers(-6, 7)), y + int(rng.integers(-6, 7))),
                     (230, 230, 200), 1)
        self.assertFound(shake.find_shake_buttons(img), 700, 500, 70)

    def test_fading_ring_over_busy_background_ignored(self):
        """A grown, fading ring (left after a click) with strokes behind it is not a button."""
        img = background(kind="dark")
        cv2.circle(img, (800, 600), 130, (200, 200, 200), 2, cv2.LINE_AA)
        rng = np.random.default_rng(2)
        for _ in range(160):
            x, y = int(rng.integers(690, 910)), int(rng.integers(490, 710))
            cv2.line(img, (x, y), (x + 8, y + 3), (230, 230, 230), 1)
        self.assertEqual(shake.find_shake_buttons(img), [])

    def test_speed(self):
        img = draw_button(background(), 500, 900, 70)
        t = time.perf_counter()
        for _ in range(5):
            shake.find_shake_buttons(img)
        ms = (time.perf_counter() - t) * 200
        print("find_shake_buttons 1700x1400: %.1f ms" % ms)
        self.assertLess(ms, 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)
