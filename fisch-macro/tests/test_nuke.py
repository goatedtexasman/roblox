"""The nuke gauge is found and read, the right key is picked, and the camera is turned back."""
import math
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

import camera  # noqa: E402
import nuke  # noqa: E402


def screen(angle=0.0, w=1920, h=1080, tint=0.0):
    """A window with the gauge drawn where the game has it, the needle at this angle."""
    cv2 = nuke.cv2
    img = np.full((h, w, 3), 120, np.uint8)
    cx, cy, r = w // 2, int(h * 0.915), int(h * 0.222)
    colours = [(143, 14, 9), (148, 113, 11), (17, 139, 2), (148, 113, 11), (143, 14, 9)]
    for i, colour in enumerate(colours):
        cv2.ellipse(img, (cx, cy), (r, r), 0, 180 + 36 * i + 1, 180 + 36 * (i + 1) - 1, colour, -1)
    cv2.ellipse(img, (cx, cy), (r // 2, r // 2), 0, 180, 360, (120, 120, 120), -1)
    a = math.radians(angle)
    tip = (int(cx + r * math.sin(a)), int(cy - r * math.cos(a)))
    cv2.line(img, (cx, cy), tip, (249, 243, 217), max(3, h // 100))
    if tint:
        img = (img * (1 - tint) + np.array([200, 0, 0]) * tint).astype(np.uint8)
    return img


def see_through(angle, alpha, behind, w=2560, h=1440):
    """The gauge as the game draws it: letting what is behind it through, the needle solid."""
    drawn = screen(angle, w, h).astype(float)
    gauge, white = (drawn != 120).any(axis=2), drawn.min(axis=2) > 200
    out = np.empty_like(drawn)
    out[:] = behind
    out[gauge] = alpha * drawn[gauge] + (1 - alpha) * np.array(behind, float)
    out[white] = drawn[white]
    return out.astype(np.uint8)


@unittest.skipIf(nuke.cv2 is None, "needs OpenCV")
class TestGauge(unittest.TestCase):
    def test_found_and_read(self):
        for w, h in ((1920, 1080), (1280, 720), (2560, 1440), (1712, 1408)):
            for angle in (-60, -20, 0, 35):
                img = screen(angle, w, h)
                gauge = nuke.find(img)
                self.assertIsNotNone(gauge, (w, h, angle))
                self.assertTrue(nuke.showing(img, gauge))
                self.assertAlmostEqual(nuke.needle(img, gauge), angle, delta=4)

    def test_read_under_the_red_tint(self):
        gauge = nuke.find(screen())
        img = screen(-40, tint=0.45)
        self.assertTrue(nuke.showing(img, gauge))
        self.assertAlmostEqual(nuke.needle(img, gauge), -40, delta=4)

    def test_found_when_the_macro_starts_on_a_reddened_screen(self):
        for tint in (0.1, 0.3, 0.5):
            img = screen(-55, tint=tint)
            gauge = nuke.find(img)
            self.assertIsNotNone(gauge, tint)
            self.assertTrue(nuke.showing(img, gauge), tint)
            self.assertAlmostEqual(nuke.needle(img, gauge), -55, delta=4)

    def test_found_against_red_scenery(self):
        img = screen(10)
        grey = (img == 120).all(axis=2)
        img[grey] = (140, 60, 45)                          # wood behind the gauge
        self.assertIsNotNone(nuke.find(img))

    def test_found_see_through_over_snow(self):
        for behind in ((215, 228, 248), (245, 248, 255), (170, 200, 240), (232, 232, 232)):
            for alpha in (0.8, 0.65, 0.55, 0.45):
                if behind == (170, 200, 240) and alpha < 0.5:
                    continue        # yellow that faint over blue is no longer yellow
                for angle in (-45, 0, 30):
                    img = see_through(angle, alpha, behind)
                    gauge = nuke.find(img)
                    self.assertIsNotNone(gauge, (behind, alpha, angle))
                    self.assertTrue(nuke.showing(img, gauge))
                    self.assertAlmostEqual(nuke.needle(img, gauge), angle, delta=4)
                    gone = np.full_like(img, behind)
                    self.assertFalse(nuke.showing(gone, gauge))

    def test_nothing_else_is_a_gauge(self):
        gauge = nuke.find(screen())
        for colour in (30, 120, 240):
            img = np.full((1080, 1920, 3), colour, np.uint8)
            self.assertIsNone(nuke.find(img))
            self.assertFalse(nuke.showing(img, gauge))


class TestBalancer(unittest.TestCase):
    def test_pushes_back_towards_the_middle(self):
        self.assertEqual(nuke.Balancer().update(-30, 0.0), "e")     # left of upright: push right
        self.assertEqual(nuke.Balancer().update(30, 0.0), "q")
        self.assertIsNone(nuke.Balancer().update(2, 0.0))

    def test_keeps_a_falling_needle_up(self):
        # an upside-down pendulum: it falls away from upright unless pushed
        angle, speed, t, b = 8.0, 0.0, 0.0, nuke.Balancer()
        for _ in range(600):
            key = b.update(angle, t)
            speed += (2.0 * angle + {"e": 90, "q": -90, None: 0}[key]) / 30
            speed *= 0.97
            angle += speed / 30
            t += 1 / 30
            self.assertLess(abs(angle), 45)


@unittest.skipIf(nuke.cv2 is None, "needs OpenCV")
class TestInTheMacro(unittest.TestCase):
    def test_balances_then_carries_on(self):
        import main
        import winput
        frames = [screen(-30)] * 3 + [screen(30)] * 3 + [screen(0)] * 2
        blank = np.full((1080, 1920, 3), 120, np.uint8)
        events = []
        m = main.Macro(main.Config())
        m.client = (0, 0, 1920, 1080)
        m.running.set()
        m.cfg.require_focus = False
        m.grabber = mock.Mock(grab=lambda rect: frames.pop(0) if frames else blank)
        with mock.patch.multiple(winput, mouse_up=lambda: None,
                                 key_down=lambda k: events.append("+" + k),
                                 key_up=lambda k: events.append("-" + k)), \
                mock.patch.object(main, "NUKE_SETTLE_S", 0.0):
            self.assertTrue(m.handle_nuke(screen()))
            self.assertFalse(m.handle_nuke(blank))
        self.assertEqual(events[:2], ["+e", "-e"])
        self.assertIn("+q", events)
        self.assertEqual(events.count("+q"), events.count("-q"))
        self.assertEqual(m.stats["nukes"], 1)


class TestTurnBack(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(1)
        ground = rng.integers(0, 255, (9, 90)).repeat(40, 0).repeat(20, 1)
        self.world = np.dstack([ground] * 3).astype(np.uint8)       # 1800 px all the way round
        self.at = 0

    def look(self):
        cols = (np.arange(640) + self.at * camera.STEP_PX) % self.world.shape[1]
        return camera.signature(self.world[:, cols])

    def turn(self, steps):
        self.at += steps

    def test_finds_the_old_view(self):
        home = self.look()
        for away in (0, 7, 45, 80):
            self.at = away
            matched, _ = camera.turn_back(home, self.look, self.turn)
            self.assertTrue(matched, away)
            self.assertEqual(self.at % 90, 0, away)

    def test_gives_up_after_one_turn(self):
        self.at = 30
        rng = np.random.default_rng(2)
        home = camera.signature(rng.integers(0, 255, (360, 640, 3)).repeat(1, 0).astype(np.uint8))
        steps = []
        matched, _ = camera.turn_back(home, self.look, lambda n: (steps.append(n), self.turn(n)))
        self.assertFalse(matched)
        self.assertLessEqual(sum(1 for n in steps if n == 1), 95)


if __name__ == "__main__":
    unittest.main()
