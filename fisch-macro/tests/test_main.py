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
        self.saved_beep = main._beep
        main._beep = lambda freq: None

    def tearDown(self):
        for n, f in self.saved.items():
            setattr(winput, n, f)
        main._beep = self.saved_beep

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


# ----------------------------------------------------------------- control / GUI-facing API
WINPUT_PATCHED = ("mouse_down", "mouse_up", "click", "move_to", "press_key", "focus",
                  "find_roblox_window", "is_foreground", "client_rect", "HotkeyWatcher")


class FakeWatcher:
    """Stands in for winput.HotkeyWatcher: records the bindings, never reads the keyboard."""
    instances: list = []

    def __init__(self, bindings, poll_s=0.02):
        self.bindings = dict(bindings)
        self.started = self.stopped = False
        FakeWatcher.instances.append(self)

    def start(self): self.started = True
    def stop(self): self.stopped = True


def wait_until(pred, timeout=2.0) -> bool:
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        if pred():
            return True
        time.sleep(0.01)
    return bool(pred())


class ControlBase(unittest.TestCase):
    def setUp(self):
        self.saved = {n: getattr(winput, n) for n in WINPUT_PATCHED}
        self.saved_beep = main._beep
        self.saved_listeners = list(main.LOG_LISTENERS)
        self.calls: list = []
        self.lines: list[str] = []
        self.window = 1          # what find_roblox_window returns
        self.foreground = True
        winput.mouse_down = lambda: self.calls.append("down")
        winput.mouse_up = lambda: self.calls.append("up")
        winput.click = lambda x=None, y=None, hold_s=0.03: self.calls.append("click")
        winput.move_to = lambda x, y: self.calls.append("move")
        winput.press_key = lambda name, hold_s=0.03: self.calls.append("key:" + name)
        winput.focus = lambda hwnd: self.calls.append(("focus", hwnd))
        winput.find_roblox_window = lambda: self.window
        winput.is_foreground = lambda hwnd: self.foreground
        winput.client_rect = lambda hwnd: (0, 0, 800, 600)
        winput.HotkeyWatcher = FakeWatcher
        FakeWatcher.instances = []
        main._beep = lambda freq: self.calls.append(("beep", freq))
        main.LOG_LISTENERS.append(self.lines.append)
        self.thread = None
        self.macro = None

    def tearDown(self):
        if self.macro is not None:
            self.macro.quit()
        if self.thread is not None:
            self.thread.join(3.0)
        for n, f in self.saved.items():
            setattr(winput, n, f)
        main._beep = self.saved_beep
        main.LOG_LISTENERS[:] = self.saved_listeners

    def make(self, **over) -> main.Macro:
        cfg = Config(**over)
        cfg.save = lambda *a, **k: None       # never write the real config.json
        self.macro = main.Macro(cfg)
        return self.macro

    def start_run(self, m, **kw):
        import threading
        self.thread = threading.Thread(target=m.run, kwargs=kw, daemon=True)
        self.thread.start()
        self.assertTrue(wait_until(lambda: FakeWatcher.instances), "run() made no HotkeyWatcher")
        return FakeWatcher.instances[-1]

    def logged(self, text) -> int:
        return sum(text in line for line in self.lines)


class TestLog(ControlBase):
    def test_listener_gets_timestamped_line(self):
        main.log("hello there")
        self.assertEqual(len(self.lines), 1)
        self.assertRegex(self.lines[0], r"^\[\d\d:\d\d:\d\d\] hello there$")

    def test_raising_listener_does_not_break_log(self):
        def bad(line):
            raise RuntimeError("listener broke")
        main.LOG_LISTENERS.insert(0, bad)
        main.log("still works")              # must not raise
        self.assertEqual(self.logged("still works"), 1)   # later listeners still called

    def test_no_console_pythonw(self):
        saved = sys.stdout
        sys.stdout = None                    # what pythonw gives you
        try:
            main.log("no console")
        finally:
            sys.stdout = saved
        self.assertEqual(self.logged("no console"), 1)

    def test_broken_stdout(self):
        class Closed:
            def write(self, s): raise OSError("console gone")
            def flush(self): raise OSError("console gone")
        saved = sys.stdout
        sys.stdout = Closed()
        try:
            main.log("broken console")
        finally:
            sys.stdout = saved
        self.assertEqual(self.logged("broken console"), 1)


class TestStartStop(ControlBase):
    def test_start_stop_toggle(self):
        m = self.make()
        self.assertFalse(m.running.is_set())
        self.assertEqual(m.state, "stopped")
        m.start()
        self.assertTrue(m.running.is_set())
        self.assertEqual(self.logged("RUNNING"), 1)
        m.start()                            # already running: nothing happens
        self.assertEqual(self.logged("RUNNING"), 1)
        m.holding, m.state = True, "reeling"
        m.stop()
        self.assertFalse(m.running.is_set())
        self.assertEqual(m.state, "stopped")
        self.assertIn("up", self.calls, "mouse not released on stop")
        self.assertFalse(m.holding)
        self.assertEqual(self.logged("PAUSED"), 1)
        m.toggle()
        self.assertTrue(m.running.is_set())
        m.toggle()
        self.assertFalse(m.running.is_set())
        self.assertEqual(self.logged("RUNNING"), 2)
        self.assertEqual(self.logged("PAUSED"), 2)

    def test_stop_when_stopped_logs_nothing(self):
        m = self.make()
        m.start()
        m.stop()
        m.stop()
        m.stop()
        self.assertEqual(self.logged("PAUSED"), 1)
        self.assertEqual(m.state, "stopped")
        self.assertEqual(self.calls.count("up"), 3)      # still releases every time

    def test_focus_only_when_asked(self):
        m = self.make()
        m.start()
        self.assertNotIn(("focus", 1), self.calls)       # focus_on_start defaults to False
        m.stop()
        m.focus_on_start = True
        m.start()
        self.assertIn(("focus", 1), self.calls)
        m.stop()
        self.calls.clear()
        self.window = None                               # no Roblox window: nothing to focus
        m.start()
        self.assertFalse([c for c in self.calls if c[0] == "focus"])
        self.assertTrue(m.running.is_set())              # still starts (run() will wait)


class TestRunLoop(ControlBase):
    def fake_cycle(self, m):
        """A cycle that just waits (and so notices stop/quit like the real one)."""
        def cycle():
            m.state = "casting"
            m.sleep(0.05)
        m.cycle = cycle

    def test_quit_key_stops_but_keeps_running_with_gui(self):
        m = self.make()
        self.fake_cycle(m)
        w = self.start_run(m, quit_key_exits=False)
        self.assertTrue(w.started)
        self.assertEqual(set(w.bindings), {m.cfg.toggle_key, m.cfg.quit_key})
        w.bindings[m.cfg.toggle_key]()                   # F6
        self.assertTrue(wait_until(lambda: m.state == "casting"))
        w.bindings[m.cfg.quit_key]()                     # F8: emergency stop
        self.assertFalse(m.running.is_set())
        self.assertFalse(m.quitting.is_set())
        self.assertTrue(wait_until(lambda: m.state == "stopped"))
        time.sleep(0.2)
        self.assertTrue(self.thread.is_alive(), "quit key ended run() with quit_key_exits=False")
        self.assertEqual(m.state, "stopped")
        self.assertIn("up", self.calls)
        w.bindings[m.cfg.toggle_key]()                   # can start again afterwards
        self.assertTrue(wait_until(lambda: m.state == "casting"))
        m.quit()
        self.thread.join(2.0)
        self.assertFalse(self.thread.is_alive(), "quit() did not end run() within 2 s")
        self.assertTrue(w.stopped, "hotkey watcher not stopped")
        self.assertEqual(m.state, "stopped")
        self.assertEqual(self.logged("stopped | casts="), 1)

    def test_quit_key_exits_by_default(self):
        m = self.make()
        self.fake_cycle(m)
        w = self.start_run(m)                            # quit_key_exits=True
        w.bindings[m.cfg.toggle_key]()
        self.assertTrue(wait_until(lambda: m.state == "casting"))
        w.bindings[m.cfg.quit_key]()
        self.thread.join(2.0)
        self.assertFalse(self.thread.is_alive(), "quit key did not end run()")
        self.assertTrue(m.quitting.is_set())
        self.assertEqual(m.state, "stopped")
        self.assertIn("up", self.calls)

    def test_waiting_without_window(self):
        m = self.make()
        self.fake_cycle(m)
        self.window = None
        self.start_run(m, quit_key_exits=False)
        m.start()
        self.assertTrue(wait_until(lambda: m.state == "waiting"))
        time.sleep(0.6)                                  # a few more 0.25 s polls
        self.assertEqual(m.state, "waiting")
        self.assertEqual(self.logged("Roblox window not found"), 1, "waiting message repeated")
        self.assertIn("up", self.calls)
        # the window appears but isn't focused
        self.window = 7
        self.foreground = False
        self.assertTrue(wait_until(
            lambda: self.logged("waiting for Roblox to be the active window") == 1))
        self.assertEqual(m.state, "waiting")
        # focused: the macro fishes
        self.foreground = True
        self.assertTrue(wait_until(lambda: m.state == "casting"))
        self.assertEqual(m.hwnd, 7)
        self.assertEqual(m.client, (0, 0, 800, 600))

    def test_waiting_message_repeats_after_restart(self):
        m = self.make()
        self.window = None
        self.start_run(m, quit_key_exits=False)
        m.start()
        self.assertTrue(wait_until(lambda: self.logged("Roblox window not found") == 1))
        m.stop()
        self.assertTrue(wait_until(lambda: m.state == "stopped"))
        time.sleep(0.4)                                  # let run() see the pause (it polls every 0.25 s while waiting)
        m.start()
        self.assertTrue(wait_until(lambda: self.logged("Roblox window not found") == 2),
                        "no reason given for waiting after a restart")

    def test_not_focused_ignored_without_require_focus(self):
        m = self.make(require_focus=False)
        self.fake_cycle(m)
        self.foreground = False
        self.start_run(m, quit_key_exits=False)
        m.start()
        self.assertTrue(wait_until(lambda: m.state == "casting"))

    def test_exception_in_cycle_pauses_and_keeps_running(self):
        m = self.make()
        n = {"calls": 0}

        def cycle():
            n["calls"] += 1
            m.holding = True
            raise RuntimeError("boom in cycle")
        m.cycle = cycle
        self.start_run(m, quit_key_exits=False)
        m.start()
        self.assertTrue(wait_until(lambda: self.logged("ERROR, macro paused") == 1))
        self.assertTrue(wait_until(lambda: m.state == "stopped"))
        self.assertFalse(m.running.is_set(), "macro not paused after an error")
        self.assertFalse(m.holding)
        self.assertIn("up", self.calls)
        err = next(line for line in self.lines if "ERROR, macro paused" in line)
        self.assertIn("RuntimeError: boom in cycle", err)
        self.assertIn("Traceback", err)
        self.assertEqual(self.logged("PAUSED"), 1)
        time.sleep(0.2)
        self.assertEqual(n["calls"], 1, "cycle retried while paused")
        self.assertTrue(self.thread.is_alive(), "run() died on an exception")
        m.start()                                        # the user can try again
        self.assertTrue(wait_until(lambda: self.logged("ERROR, macro paused") == 2))
        m.quit()
        self.thread.join(2.0)
        self.assertFalse(self.thread.is_alive())

    def test_quit_mid_cycle_leaves_state_stopped(self):
        m = self.make()

        def cycle():
            m.state = "reeling"
            m.sleep(10)
        m.cycle = cycle
        self.start_run(m)
        m.start()
        self.assertTrue(wait_until(lambda: m.state == "reeling"))
        m.quit()
        self.thread.join(2.0)
        self.assertFalse(self.thread.is_alive())
        self.assertEqual(m.state, "stopped")


class TestCycleStates(ControlBase):
    def make_recording(self, bite: bool):
        m = self.make()
        m.running.set()
        m.hwnd = 1
        seen: list[str] = []
        m.cast = lambda: seen.append(m.state)
        m.shake = lambda: (seen.append(m.state), bite)[1]
        m.reel = lambda: seen.append(m.state)
        real_sleep = m.sleep
        m.sleep = lambda s: (seen.append("sleep:" + m.state), real_sleep(min(s, 0.01)))
        return m, seen

    def test_states_in_order(self):
        m, seen = self.make_recording(bite=True)
        m.cycle()
        self.assertEqual(seen, ["casting", "shaking", "reeling", "sleep:cooldown"])

    def test_no_bite_never_reels(self):
        m, seen = self.make_recording(bite=False)
        m.cycle()
        self.assertEqual(seen[:2], ["casting", "shaking"])
        self.assertNotIn("reeling", seen)
        self.assertNotIn("sleep:cooldown", seen)
        self.assertIn("click", self.calls)               # reels the line back in


if __name__ == "__main__":
    unittest.main(verbosity=2)
