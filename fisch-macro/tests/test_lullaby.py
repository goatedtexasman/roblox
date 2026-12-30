"""The Lullaby rod's metronome, on pictures drawn like the game's dial."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

import lullaby  # noqa: E402
import main  # noqa: E402
import winput  # noqa: E402
from config import Config  # noqa: E402

W, H = 1280, 720
CX, CY, R = W // 2, int(H * 0.845), H * 0.14
PART, LIT = (187, 192, 198), (240, 248, 252)


def draw(parts=((80, 100),), lit=None, needle=None) -> np.ndarray:
    """A window with the dial: black half ring round a moon; parts are (from, to) degrees."""
    img = np.full((H, W, 3), (40, 50, 70), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.hypot(xx - CX, CY - yy)
    angle = np.degrees(np.arctan2(CY - yy, xx - CX))
    top = angle >= 0
    img[top & (dist <= R * 0.91)] = (220, 220, 222)
    ring = top & (dist > R * 0.91) & (dist <= R * 1.09)
    img[ring] = 0
    for lo, hi in parts:
        img[ring & (angle >= lo) & (angle <= hi)] = LIT if lit == (lo, hi) else PART
    if needle is not None:
        img[top & (dist < R * 1.2) & (abs(angle - needle) < 3)] = (250, 250, 250)
    return img


def look(img, dial):
    x, y, w, h = lullaby.rect(dial)
    return lullaby.sample(img[y:y + h, x:x + w], dial)


class TestLullaby(unittest.TestCase):
    def setUp(self):
        self.dial = lullaby.find(draw())

    def test_finds_the_dial(self):
        self.assertIsNotNone(self.dial)
        self.assertLess(abs(self.dial.cy - CY), 4)
        self.assertLess(abs(self.dial.r - R), 4)

    def test_no_dial_in_other_pictures(self):
        for value in (0, 40, 230):
            self.assertIsNone(lullaby.find(np.full((H, W, 3), value, np.uint8)))

    def test_clicks_once_each_time_a_part_lights(self):
        parts = ((8, 24), (80, 100), (156, 172))
        metronome = lullaby.Metronome()
        clicks = []
        t = 0.0
        for swing in range(4):
            angles = range(2, 179, 4) if swing % 2 == 0 else range(178, 1, -4)
            for a in angles:
                lit = next((p for p in parts if p[0] <= a <= p[1]), None)
                colours = look(draw(parts, lit, a), self.dial)
                self.assertTrue(lullaby.showing(colours))
                if metronome.update(colours, t):
                    clicks.append(a)
                    self.assertIsNotNone(lit, "clicked outside a part at %d" % a)
                t += 1 / 60
        self.assertGreaterEqual(len(clicks), 8)
        self.assertLessEqual(len(clicks), 12)

    def test_needle_over_the_black_is_not_a_click(self):
        metronome = lullaby.Metronome()
        for i, a in enumerate(range(10, 75, 2)):
            self.assertFalse(metronome.update(look(draw(needle=a), self.dial), i / 60))

    def test_dial_gone(self):
        self.assertFalse(lullaby.showing(look(np.full((H, W, 3), 60, np.uint8), self.dial)))

    def test_macro_reels_by_clicking_and_never_holds(self):
        macro = main.Macro(Config(lullaby=True, require_focus=False))
        macro.client = (0, 0, W, H)
        macro.running.set()
        n = [0]

        def grab(rect):
            x, y, w, h = rect
            n[0] += 1
            if n[0] > 150:                       # the reel has gone
                img = np.full((H, W, 3), 60, np.uint8)
            else:
                a = 8 + abs(n[0] * 4 % 328 - 164)
                img = draw(((80, 100),), (80, 100) if 80 <= a <= 100 else None, a)
            return img[y:y + h, x:x + w]

        macro.grabber = mock.Mock(grab=grab)
        with mock.patch.object(winput, "click") as click, \
                mock.patch.object(winput, "move_to"), \
                mock.patch.object(winput, "mouse_up"), \
                mock.patch.object(winput, "mouse_down") as down:
            for _ in range(main.DIAL_STILL_LOOKS):
                found = macro.reel_visible(grab((0, 0, W, H)))
            self.assertTrue(found)
            self.assertTrue(macro.reel_at_known_place())
            macro.reel()
        self.assertGreaterEqual(click.call_count, 3)
        down.assert_not_called()
        self.assertEqual(macro.stats["reels"], 1)


if __name__ == "__main__":
    unittest.main()
