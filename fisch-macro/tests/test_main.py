"""End-to-end test of main.Macro against a fake game: no real input is sent.

The fake game draws the reel strip with the configured colors, moves the player bar according to
the (patched) mouse state, and finishes the catch once enough time is spent with the fish in the bar.
"""
import math
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

import main  # noqa: E402
import winput  # noqa: E402
from config import Config  # noqa: E402

W, H = 400, 16


class FakeGame:
    def __init__(self, cfg: Config, reel_after_s: float = 0.3):
        self.cfg = cfg
        self.events: list[str] = []
        self.mouse = False
        self.t0 = time.perf_counter()
        self.reel_after_s = reel_after_s
        self.bar_x, self.bar_v, self.bar_w = 0.5, 0.0, 0.3
        self.progress = 0.3
        self.done = False
        self.last = None

    # patched winput functions
    def mouse_down(self): self.mouse = True; self.events.append("down")
    def mouse_up(self): self.mouse = False; self.events.append("up")
    def press_key(self, name, hold_s=0.03): self.events.append("key:" + name)
    def click(self, x=None, y=None, hold_s=0.03): self.events.append("click")
    def move_to(self, x, y): self.events.append("move")

    def grab(self, rect):
        img = np.full((H, W, 3), 30, np.uint8)
        t = time.perf_counter() - self.t0
        if self.done or t < self.reel_after_s:
            return img
        dt = 0.0 if self.last is None else t - self.last
        self.last = t
        # bar physics: hold accelerates right, release left; stop at edges
        self.bar_v += (2.5 if self.mouse else -2.5) * dt
        self.bar_v = max(-1.2, min(1.2, self.bar_v))
        self.bar_x += self.bar_v * dt
        half = self.bar_w / 2
        if self.bar_x < half or self.bar_x > 1 - half:
            self.bar_x = min(max(self.bar_x, half), 1 - half)
            self.bar_v = 0.0
        fish = 0.5 + 0.3 * math.sin(t * 1.7)
        inside = abs(fish - self.bar_x) <= half
        self.progress += (0.6 if inside else -0.3) * dt
        if self.progress >= 1.0:
            self.done = True
            return img
        l, r = int((self.bar_x - half) * W), int((self.bar_x + half) * W)
        img[:, l:r] = self.cfg.bar_color
        fx = int(fish * W)
        img[2:-2, max(fx - 3, 0):fx + 3] = self.cfg.fish_color
        return img


class TestMacroCycle(unittest.TestCase):
    def setUp(self):
        self.saved = {n: getattr(winput, n) for n in
                      ("mouse_down", "mouse_up", "press_key", "click", "move_to", "is_foreground")}

    def tearDown(self):
        for n, f in self.saved.items():
            setattr(winput, n, f)

    def make(self, **over):
        opts = dict(reel_region=[0, 0, W, H], cast_hold_s=0.05, after_cast_delay_s=0.01,
                    post_catch_delay_s=0.0, shake_timeout_s=3.0, reel_timeout_s=20.0)
        opts.update(over)
        cfg = Config(**opts)
        game = FakeGame(cfg)
        for n in ("mouse_down", "mouse_up", "press_key", "click", "move_to"):
            setattr(winput, n, getattr(game, n))
        winput.is_foreground = lambda hwnd: True
        m = main.Macro(cfg)
        m.grabber = game
        m.hwnd, m.client = 1, (0, 0, 800, 600)
        m.running.set()
        return m, game

    def test_full_cycle_catches_fish(self):
        m, game = self.make()
        start = time.perf_counter()
        m.cycle()
        self.assertTrue(game.done, "fake fish was not caught")
        self.assertEqual(m.stats["reels"], 1)
        self.assertEqual(m.stats["casts"], 1)
        self.assertFalse(game.mouse, "mouse left held down")
        keys = [e for e in game.events if e.startswith("key:")]
        self.assertEqual(keys[0], "key:\\")       # UI navigation on
        self.assertIn("key:enter", keys)           # shakes
        self.assertEqual(keys.count("key:\\"), 2)  # and off again
        print("cycle took %.1fs, events=%d" % (time.perf_counter() - start, len(game.events)))

    def test_pause_releases_mouse(self):
        m, game = self.make()
        game.reel_after_s = 0.0
        import threading
        threading.Timer(0.5, m.toggle).start()   # pause mid-reel
        with self.assertRaises(main.Stop):
            m.cycle()
        self.assertFalse(game.mouse)

    def test_no_bite_recasts(self):
        m, game = self.make(shake_timeout_s=0.3)
        game.reel_after_s = 999
        m.cycle()
        self.assertEqual(m.stats["no_bite"], 1)
        self.assertIn("click", game.events)
        self.assertFalse(game.mouse)


if __name__ == "__main__":
    unittest.main(verbosity=2)
