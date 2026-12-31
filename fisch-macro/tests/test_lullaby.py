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

def draw_star(parts=((82, 98),), lit=None, needle=None) -> np.ndarray:
    """A window with the star skin: the fixed artwork round a see-through ring with parts."""
    w, h = 1280, 720
    cx, cy, r = w // 2, int(h * 0.817), h * 0.153
    img = np.full((h, w, 3), (90, 80, 190), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    dist, angle = np.hypot(xx - cx, cy - yy), np.degrees(np.arctan2(cy - yy, xx - cx))
    ring = (angle >= 0) & (dist > r * 0.89) & (dist <= r * 1.12)
    img[ring] = (80, 60, 70)
    for lo, hi in parts:
        img[ring & (angle >= lo) & (angle <= hi)] = (236, 240, 196) if lit == (lo, hi) else (
            184, 187, 153)
    for x, y, *rgb in lullaby.ART:
        img[np.hypot(xx - cx - x * r, yy - cy - y * r) <= 3] = rgb
    if needle is not None:        # the star: cream with a dark red edge, much wider than a needle
        img[ring & (abs(angle - needle) < 9)] = (140, 30, 40)
        img[ring & (abs(angle - needle) < 6)] = (237, 217, 165)
    return img


class TestStarSkin(unittest.TestCase):
    PARTS = ((8, 16), (82, 98), (164, 172))

    def setUp(self):
        self.dial = lullaby.find(draw_star(self.PARTS))

    def test_finds_the_skin(self):
        self.assertTrue(self.dial.skin)
        self.assertLess(abs(self.dial.cy - int(720 * 0.817)), 5)
        self.assertLess(abs(self.dial.r - 720 * 0.153), 4)
        self.assertFalse(lullaby.find(draw()).skin)      # the plain dial is still the plain one

    def test_there_and_gone(self):
        self.assertTrue(lullaby.showing(look(draw_star(needle=90), self.dial)))
        gone = np.full((720, 1280, 3), (90, 80, 190), np.uint8)
        self.assertFalse(lullaby.showing(look(gone, self.dial)))

    def test_one_click_each_time_the_star_reaches_a_part(self):
        metronome = lullaby.Metronome()
        clicks, t = [], 0.0
        for swing in range(4):
            angles = range(30, 161, 3) if swing % 2 == 0 else range(160, 29, -3)
            for a in angles:
                lit = next((p for p in self.PARTS if p[0] - 4 <= a <= p[1] + 4), None)
                if metronome.update(look(draw_star(self.PARTS, lit, a), self.dial), t):
                    clicks.append((lit, a))
                t += 1 / 60
        self.assertEqual([lit for lit, _ in clicks], [(82, 98)] * 4, clicks)

    def test_the_star_alone_is_not_a_click(self):
        metronome = lullaby.Metronome()
        for i, a in enumerate(range(20, 160, 3)):
            self.assertFalse(metronome.update(look(draw_star(self.PARTS, needle=a), self.dial),
                                              i / 60), a)


def draw_reel(dial, bar=(0.0, 0.45), fish=0.5, progress=0.4, needle_lit=None):
    """draw() with the reel under the dial, placed as in the game."""
    img = draw(((80, 100),), needle_lit)
    half = dial.r * lullaby.TRACK_HALF

    def box(y0, y1, x0, x1, colour):
        img[dial.cy + int(dial.r * y0):dial.cy + int(dial.r * y1), int(x0):int(x1)] = colour

    def at(share):
        return dial.cx - half + share * 2 * half

    box(-0.06, 0.17, at(0), at(1), (62, 58, 73))              # the empty track
    inside = bar[0] <= fish <= bar[1]
    box(-0.08, 0.19, at(bar[0]), at(bar[1]), (235, 235, 220) if inside else (85, 70, 56))
    box(0.19, 0.27, at(0), at(1), (200, 200, 205))            # glow under it
    w = max(2, int(dial.r * 0.03))
    box(-0.15, 0.25, at(fish) - w, at(fish) + w, (40, 30, 55))
    ph = dial.r * lullaby.PROGRESS_HALF
    box(0.36, 0.43, dial.cx - ph, dial.cx + ph, (57, 47, 73))
    box(0.36, 0.43, dial.cx - ph, dial.cx - ph + progress * 2 * ph, (235, 225, 200))
    return img


def read(img, dial):
    x, y, w, h = lullaby.reel_rect(dial)
    return lullaby.read_reel(img[y:y + h, x:x + w], dial)


class TestStalling(unittest.TestCase):
    def setUp(self):
        self.dial = lullaby.find(draw())

    def test_reads_bar_fish_and_progress(self):
        for bar, progress in (((0.0, 0.45), 0.2), ((0.3, 0.75), 0.6), ((0.55, 1.0), 0.95)):
            st = read(draw_reel(self.dial, bar, 0.5, progress), self.dial)
            self.assertAlmostEqual(st.fish_x, 0.5, delta=0.02)
            self.assertAlmostEqual(st.bar_left, bar[0], delta=0.03)
            self.assertAlmostEqual(st.bar_right, bar[1], delta=0.03)
            self.assertAlmostEqual(st.progress, progress, delta=0.03)

    def test_reels_only_while_the_catch_bar_is_low(self):
        steer = lullaby.Staller()

        def want(progress, bar=(0.0, 0.45), t=0.0):
            steer._readings.clear()
            steer._history.clear()
            steer._last = None
            return steer.update(lullaby.Reel(1.0, 0.5, *bar, progress), t)

        self.assertFalse(want(0.4))                    # off the fish
        self.assertTrue(want(0.2))                     # low: go and get it
        self.assertTrue(want(0.4))                     # ... and carry on
        self.assertFalse(want(0.4, (0.15, 0.6)))       # over the fish: no further
        self.assertFalse(want(0.5))                    # back up: let it be

    def test_stops_early_while_the_catch_bar_is_filling(self):
        steer = lullaby.Staller()
        for i in range(16):                            # 25% filling at 40% a second
            steer.update(lullaby.Reel(1.0, 0.5, 0.0, 0.45, 0.25 + 0.4 * i / 60), i / 60)
        self.assertTrue(steer.catching)
        for i in range(16, 30):
            steer.update(lullaby.Reel(1.0, 0.5, 0.0, 0.45, 0.25 + 0.4 * i / 60), i / 60)
        self.assertFalse(steer.catching)               # before it reads 50%

    def test_leaves_beats_out_when_nearly_caught(self):
        steer = lullaby.Staller()
        for progress, skip in ((0.6, False), (0.8, True), (0.66, True), (0.55, False)):
            steer._readings.clear()
            steer._history.clear()
            steer.update(lullaby.Reel(1.0, 0.5, 0.0, 0.45, progress), 0.0)
            self.assertIs(steer.skip, skip, progress)

    def test_does_not_cross_the_fish_for_nothing(self):
        steer = lullaby.Staller()

        def look(fish, width, t):
            return steer.update(lullaby.Reel(1.0, fish, 0.0, width, 0.4), t)

        self.assertFalse(look(0.5, 0.3, 0.0))
        self.assertFalse(look(0.4, 0.3, 0.1))          # still clear on the left
        self.assertFalse(look(None, 0.3, 0.2))
        wide = lullaby.Staller()
        self.assertFalse(wide.update(lullaby.Reel(1.0, 0.45, 0.0, 0.6, 0.4), 0.0))
        self.assertTrue(wide.stuck)

    def test_light_further_along_is_not_catch_bar(self):
        img = draw_reel(self.dial, progress=0.3)
        y = self.dial.cy + int(self.dial.r * 0.39)
        img[y - 4:y + 5, W // 2:W // 2 + 30] = (230, 235, 255)
        self.assertAlmostEqual(read(img, self.dial).progress, 0.3, delta=0.03)

    def test_fish_on_the_left_is_stalled_from_the_right(self):
        steer = lullaby.Staller()
        self.assertTrue(steer.update(lullaby.Reel(1.0, 0.2, 0.0, 0.45, 0.6), 0.0))

    def test_macro_presses_only_on_the_beat(self):
        macro = main.Macro(Config(lullaby_stall=True, require_focus=False))
        macro.client = (0, 0, W, H)
        macro.running.set()
        macro.dial = self.dial
        n, lit, presses = [0], [False], []

        def grab(rect):
            x, y, w, h = rect
            n[0] += 1
            if n[0] > 150:
                img = np.full((H, W, 3), 60, np.uint8)
            else:
                lit[0] = n[0] % 40 >= 30                # the part lights now and then
                img = draw_reel(self.dial, progress=0.15, needle_lit=(80, 100) if lit[0] else None)
            return img[y:y + h, x:x + w]

        macro.grabber = mock.Mock(grab=grab)
        with mock.patch.object(winput, "move_to"), \
                mock.patch.object(winput, "mouse_up"), \
                mock.patch.object(winput, "mouse_down", lambda: presses.append(lit[0])):
            macro.reel()
        self.assertGreaterEqual(len(presses), 3)
        self.assertTrue(all(presses), presses)
        self.assertFalse(macro.holding)


if __name__ == "__main__":
    unittest.main()
