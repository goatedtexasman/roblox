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
        opts = dict(auto_detect=False, reel_region=[0, 0, W, H], cast_hold_s=0.05,
                    after_cast_delay_s=0.01,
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
        m, game = self.make(shake_mode="navigation")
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

    def test_auto_detect_cycle(self):
        """No region given: the macro must find the bar on the full window by itself."""
        from test_autodetect import make_frame
        m, game = self.make(auto_detect=True, reel_region=None)
        m.cfg.save = lambda *a, **k: None          # don't write config.json from tests
        CW, CH = 1000, 760
        m.client = (0, 0, CW, CH)
        strip = FakeGame.grab

        def grab(rect):
            x, y, w, h = rect
            s = strip(game, None)                    # advance the physics, get a 400px strip
            t = time.perf_counter() - game.t0
            if game.done or t < game.reel_after_s:
                frame, _ = make_frame(W=CW, H=CH, track_y=600, ui=False)
            else:
                fish = 0.5 + 0.3 * math.sin(t * 1.7)
                half = game.bar_w / 2
                frame, _ = make_frame(W=CW, H=CH, track_y=600, fish_frac=fish,
                                      bar_frac=(game.bar_x - half, game.bar_x + half))
            del s
            return frame[y:y + h, x:x + w]

        game.grab = grab
        m.cycle()
        self.assertTrue(game.done, "fake fish was not caught with auto-detect")
        self.assertIsNotNone(m.cfg.reel_region)
        self.assertFalse(game.mouse)

    def test_click_shakes_then_reel(self):
        """Click mode: buttons jump after each click; the bite comes after 3 good clicks."""
        from test_autodetect import make_frame
        from test_shake import background, draw_button
        m, game = self.make(auto_detect=True, reel_region=None, shake_mode="click",
                            shake_interval_s=0.02)
        m.cfg.save = lambda *a, **k: None
        CW, CH = 1000, 760
        m.client = (100, 50, CW, CH)           # window not at the screen origin
        spots = [(300, 200), (700, 420), (250, 520)]
        state = {"i": 0, "clicks": [], "bad": 0}
        game.reel_after_s = 999                 # the reel starts only after the shakes

        def click(x=None, y=None, hold_s=0.03):
            game.events.append("click")
            if state["i"] < len(spots):
                bx, by = spots[state["i"]]
                if abs(x - (100 + bx)) <= 6 and abs(y - (50 + by)) <= 6:
                    state["i"] += 1
                    state["clicks"].append((x, y))
                    if state["i"] == len(spots):
                        game.reel_after_s = time.perf_counter() - game.t0 + 0.1
                    return
            state["bad"] += 1                   # in the game this would cancel the cast

        winput.click = click
        strip = FakeGame.grab

        def grab(rect):
            x, y, w, h = rect
            strip(game, None)
            t = time.perf_counter() - game.t0
            if state["i"] < len(spots) or t < game.reel_after_s:
                frame = background(W=CW, H=CH)            # smooth sand, like the real game
                if state["i"] < len(spots):
                    draw_button(frame, *spots[state["i"]], 40)
            elif game.done:
                frame, _ = make_frame(W=CW, H=CH, ui=False)
            else:
                fish = 0.5 + 0.3 * math.sin(t * 1.7)
                half = game.bar_w / 2
                frame, _ = make_frame(W=CW, H=CH, track_y=600, fish_frac=fish,
                                      bar_frac=(game.bar_x - half, game.bar_x + half))
            # rect is in screen coordinates; the client starts at (100, 50)
            return frame[y - 50:y - 50 + h, x - 100:x - 100 + w]

        game.grab = grab
        m.cycle()
        self.assertEqual(state["i"], 3, "not every shake button was clicked")
        self.assertEqual(state["bad"], 0, "clicked somewhere that was not a live button")
        self.assertEqual(m.stats["shakes"], 3)
        self.assertTrue(game.done, "fish not caught after shaking")
        self.assertFalse(game.mouse)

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
