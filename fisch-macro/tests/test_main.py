"""End-to-end test of main.Macro against a fake game: no real input is sent.

The fake game draws the reel strip with the configured colors, moves the player bar according to
the (patched) mouse state, and finishes the catch once enough time is spent with the fish in the bar.
"""
import math
import os
import sys
import time
import unittest
from unittest import mock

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
        self.addCleanup(setattr, main, "NAV_BLIND_S", main.NAV_BLIND_S)
        main.NAV_BLIND_S = 0.0                    # this fake game draws no shake buttons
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

    def test_skip_shake_only_watches_for_the_reel(self):
        """Instant-catch rod: no shake clicks or keys, and no wait after the cast."""
        for mode in ("click", "navigation"):
            m, game = self.make(skip_shake=True, shake_mode=mode, after_cast_delay_s=30.0)
            m.click_shake = lambda *a: self.fail("looked for shake buttons")
            states = []
            reel = m.reel
            m.reel = lambda: (states.append(before), reel())
            visible = m.reel_visible
            def look(frame=None):
                nonlocal before
                before = m.state
                return visible(frame)
            before = None
            m.reel_visible = look
            m.cycle()
            self.assertTrue(game.done, "fake fish was not caught")
            self.assertEqual(states[0], "biting")   # the window must not say "Shaking"
            self.assertEqual(m.stats["reels"], 1)
            self.assertEqual([e for e in game.events if e.startswith(("key:", "click"))], [])

    def test_skip_shake_waits_less_for_the_reel(self):
        m, _ = self.make(skip_shake=False)
        self.assertEqual(m.reel_wait_s(), 3.0)               # make()'s shake_timeout_s
        m.cfg.skip_shake = True
        self.assertEqual(m.reel_wait_s(), 8.0)
        m, game = self.make(skip_shake=True, instant_timeout_s=0.2)
        game.reel_after_s = 1e9                              # a dud cast
        start = time.perf_counter()
        m.cycle()
        self.assertLess(time.perf_counter() - start, 2.5)    # not the 3 s shake timeout
        self.assertEqual(m.stats["no_bite"], 1)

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

    def test_navigation_presses_enter_only_while_a_button_is_up(self):
        from test_shake import background, draw_button
        m, game = self.make(shake_mode="navigation")
        empty = background(W=1000, H=760)
        button = draw_button(background(W=1000, H=760), 500, 380, 40)
        self.assertFalse(m.nav_should_press(empty, 0.0))
        self.assertTrue(m.nav_should_press(empty, main.NAV_BLIND_S))   # never seen one: blind
        self.assertTrue(m.nav_should_press(button, 0.0))
        self.assertFalse(m.nav_should_press(empty, main.NAV_BLIND_S))  # seen one: never blind

    def test_new_button_is_pending_until_clicked(self):
        from test_shake import background, draw_button
        m, game = self.make(shake_mode="click")
        m.client = (0, 0, 1000, 760)
        winput.click = lambda x=None, y=None, hold_s=0.03: None
        frame = draw_button(background(W=1000, H=760), 450, 320, 40)
        clicked: list = []
        self.assertTrue(m.click_shake(frame, clicked))      # just seen: look again soon
        self.assertFalse(m.click_shake(frame, clicked))     # clicked
        self.assertFalse(m.click_shake(frame, clicked))     # on cooldown: nothing to wait for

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

    def test_flying_button_not_clicked_until_it_stops(self):
        """A new button flies in and grows; it is clicked only once two looks agree."""
        from test_shake import background, draw_button
        m, game = self.make(shake_mode="click")
        m.client = (0, 0, 1000, 760)
        clicks = []
        winput.click = lambda x=None, y=None, hold_s=0.03: clicks.append((x, y))
        clicked: list = []
        for (x, y, r) in [(300, 200, 30), (380, 260, 36), (450, 320, 40)]:   # flying in
            frame = draw_button(background(W=1000, H=760), x, y, r)
            m.click_shake(frame, clicked)
        self.assertEqual(clicks, [])
        frame = draw_button(background(W=1000, H=760), 450, 320, 40)       # stopped
        m.click_shake(frame, clicked)
        self.assertEqual(len(clicks), 1)
        self.assertLessEqual(abs(clicks[0][0] - 450), 6)
        self.assertLessEqual(abs(clicks[0][1] - 320), 6)

    def test_no_second_cast_when_shake_already_up(self):
        """A mouse hold at the end of the last reel already cast the line: don't cast again."""
        from test_shake import background, draw_button
        m, game = self.make(shake_mode="click", shake_timeout_s=0.3)
        m.client = (0, 0, 1000, 760)
        game.reel_after_s = 999
        game.grab = lambda rect: draw_button(background(W=1000, H=760), 500, 380, 40)
        winput.click = lambda x=None, y=None, hold_s=0.03: game.events.append("click")
        m.cycle()
        self.assertEqual(m.stats["casts"], 0)
        self.assertGreaterEqual(m.stats["shakes"], 1)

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


class TestRodAndEmptyCasts(unittest.TestCase):
    """The hotbar check and the pause after casts that catch nothing."""
    setUp, tearDown, make = TestMacroCycle.setUp, TestMacroCycle.tearDown, TestMacroCycle.make

    def run_equip(self, looks):
        m, game = self.make()
        seen = iter(looks)
        with mock.patch.object(main.rod, "equipped", lambda img: next(seen)), \
                mock.patch.object(main, "EQUIP_WAIT_S", 0.0):
            m.equip_rod()
        return [e for e in game.events if e.startswith("key:")]

    def test_held_rod_is_left_alone(self):
        self.assertEqual(self.run_equip([True]), [])
        self.assertEqual(self.run_equip([None]), [])

    def test_put_away_rod_is_equipped(self):
        self.assertEqual(self.run_equip([False, True]), ["key:1"])

    def test_unconfirmed_press_is_undone(self):
        self.assertEqual(self.run_equip([False, False]), ["key:1", "key:1"])

    def test_pauses_after_too_many_empty_casts(self):
        m, game = self.make(max_empty_casts=3, shake_timeout_s=0.05)
        game.reel_after_s = 999
        with mock.patch.object(main.reelshots, "save_stall", return_value=None) as save:
            for _ in range(2):
                m.cycle()
            self.assertTrue(m.running.is_set())
            m.cycle()
        self.assertFalse(m.running.is_set())
        save.assert_called_once()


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
        # The cooldown is many short sleeps: it watches for a reel that is still there.
        self.assertEqual(list(dict.fromkeys(seen)),
                         ["casting", "shaking", "reeling", "sleep:cooldown"])

    def test_no_bite_never_reels(self):
        m, seen = self.make_recording(bite=False)
        m.cycle()
        self.assertEqual(seen[:2], ["casting", "shaking"])
        self.assertNotIn("reeling", seen)
        self.assertNotIn("sleep:cooldown", seen)
        self.assertIn("click", self.calls)               # reels the line back in


class RecordingGrabber:
    """Fake grabber over a picture of the client area at screen position `origin`."""

    def __init__(self, screen: np.ndarray, origin=(0, 0)):
        self.screen, self.origin, self.rects = screen, origin, []

    def grab(self, rect):
        self.rects.append(tuple(rect))
        x, y, w, h = rect
        x -= self.origin[0]
        y -= self.origin[1]
        return np.ascontiguousarray(self.screen[y:y + h, x:x + w])


def reel_scene(markers=True, bar=(0, 599), fish=300, marker_color=(97, 59, 51)):
    """800x100 client area: a 600 px track at x 100..699, rows 40..59, the reel strip at rows
    42..47, triangle end markers just outside the track at rows 44..56."""
    rng = np.random.default_rng(0)
    img = np.empty((100, 800, 3), np.int16)
    img[:] = (160, 125, 158)                                  # pink sand
    img += rng.integers(-6, 7, img.shape).astype(np.int16)
    img[40:60, 100:700] = (46, 37, 45)                        # dark track
    if bar is not None:
        img[40:60, 100 + bar[0]:100 + bar[1] + 1] = (241, 241, 241)
    if fish is not None:
        img[36:64, 100 + fish - 3:100 + fish + 3] = (67, 75, 91)
    if markers:
        for i in range(12):
            half = 6.5 * (1 - i / 12)
            ys = [y for y in range(44, 57) if abs(y - 50) <= half]
            img[ys, 86 + i] = marker_color                    # left, pointing right
            img[ys, 713 - i] = marker_color                   # right, pointing left
    return np.clip(img, 0, 255).astype(np.uint8)


REGION = [100, 42, 600, 6]
MARKERS = [86, 97, 702, 713, 44, 56]


class TestReadReel(ControlBase):
    def build(self, screen, markers=MARKERS, origin=(30, 20), auto_detect=True):
        m = self.make(reel_region=list(REGION), auto_detect=auto_detect)
        m.cfg.reel_markers = list(markers) if markers else None
        m.client = (origin[0], origin[1], 800, 100)
        m.grabber = RecordingGrabber(screen, origin)
        return m

    def test_one_grab_covers_strip_and_markers(self):
        import vision
        m = self.build(reel_scene())
        st = m.read_reel()
        self.assertEqual(len(m.grabber.rects), 1, "one grab per frame")
        # strip x 100..699 y 42..47, markers (2 px pad) x 84..715 y 42..58
        self.assertEqual(m.grabber.rects[0], (30 + 84, 20 + 42, 632, 17))
        # the crops are exactly the strip and the padded marker boxes
        rect, strip, left, right = m._reel_layout(REGION, MARKERS)
        img = m.grabber.grab(m.abs_rect(rect))
        screen = reel_scene()
        np.testing.assert_array_equal(img[strip], screen[42:48, 100:700])
        np.testing.assert_array_equal(img[left], screen[42:59, 84:100])
        np.testing.assert_array_equal(img[right], screen[42:59, 700:716])
        # full-width bar believed because the markers are on screen
        self.assertIsNotNone(st)
        self.assertEqual((st.bar_left, st.bar_right), (0, 599))
        self.assertAlmostEqual(st.fish_x, 299.5)
        self.assertIsNotNone(m.marker_watch.shapes)
        self.assertEqual(st, vision.analyze_reel(screen[42:48, 100:700], m.cfg, ui_present=True))

    def test_full_bar_without_markers_is_reel_over(self):
        m = self.build(reel_scene(markers=False))
        self.assertIsNone(m.read_reel())
        self.assertEqual(len(m.grabber.rects), 1)

    def test_recoloured_markers_still_count(self):
        m = self.build(reel_scene())
        self.assertIsNotNone(m.read_reel())                       # learns the brown markers
        m.grabber.screen = reel_scene(marker_color=(90, 124, 87))   # turned green mid-reel
        self.assertIsNotNone(m.read_reel())
        m.grabber.screen = reel_scene(markers=False)                # UI gone
        self.assertIsNone(m.read_reel())

    def test_normal_bar_same_with_or_without_markers(self):
        screen = reel_scene(bar=(150, 330), fish=240)
        a = self.build(screen).read_reel()
        b = self.build(screen, markers=None).read_reel()
        self.assertIsNotNone(a)
        self.assertEqual(a, b)

    def test_manual_calibration_ignores_saved_markers(self):
        # After a manual calibration (auto-detect off) the saved marker boxes may be stale.
        m = self.build(reel_scene(bar=(150, 330)), auto_detect=False)
        st = m.read_reel()
        self.assertEqual(m.grabber.rects, [(30 + 100, 20 + 42, 600, 6)])
        self.assertIsNotNone(st)

    def test_no_markers_path_unchanged(self):
        import vision
        m = self.build(reel_scene(bar=(150, 330)), markers=None)
        calls = []
        real = vision.analyze_reel
        try:
            vision.analyze_reel = lambda *a, **k: (calls.append((a, k)), real(*a, **k))[1]
            st = m.read_reel()
        finally:
            vision.analyze_reel = real
        self.assertEqual(m.grabber.rects, [(30 + 100, 20 + 42, 600, 6)])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][1], {})                         # no ui_present argument
        self.assertEqual(calls[0][0][0].shape, (6, 600, 3))
        self.assertIsNotNone(st)
        # a full-width bar is still taken for the UI having gone
        m = self.build(reel_scene(), markers=None)
        self.assertIsNone(m.read_reel())

    def test_layout_cache_follows_config(self):
        m = self.build(reel_scene())
        m.read_reel()
        m.cfg.reel_markers = [86, 97, 702, 713, 43, 55]            # moved up 1 px
        m.read_reel()
        self.assertEqual(m.grabber.rects[1], (30 + 84, 20 + 41, 632, 17))

    def test_reel_timing(self):
        m = self.build(reel_scene(bar=(150, 330), fish=240))
        m.read_reel()
        rect, strip, left, right = m._reel_layout(REGION, MARKERS)
        img = m.grabber.grab(m.abs_rect(rect))
        import vision
        n = 500
        t0 = time.perf_counter()
        for _ in range(n):
            ui = m.marker_watch.update(img[left], img[right])
            vision.analyze_reel(img[strip], m.cfg, ui_present=ui)
        ms = (time.perf_counter() - t0) * 1000 / n
        print("\nanalyze + markers on the combined crop: %.3f ms/frame" % ms)
        self.assertLess(ms, 2.0)


class TestAutoFindShift(ControlBase):
    def test_markers_shifted_with_region(self):
        import dataclasses
        import autodetect
        if "markers" not in {f.name for f in dataclasses.fields(autodetect.ReelGeometry)}:
            self.skipTest("autodetect.ReelGeometry has no markers field yet")
        m = self.make(auto_detect=True)
        m.client = (0, 0, 1000, 800)
        y_off = int(800 * autodetect.SEARCH_FROM)
        real = autodetect.detect_reel_ui
        autodetect.detect_reel_ui = lambda img, **kw: autodetect.ReelGeometry(
            region=[300, 50, 400, 6], bar_color=[241, 241, 241], fish_color=[67, 75, 91],
            track=(300, 699), bar_rows=(45, 80), markers=[288, 297, 703, 712, 60, 70])
        try:
            m.marker_watch.shapes = "stale"
            frame = np.zeros((800, 1000, 3), np.uint8)
            found = [m.auto_find_reel(frame) for _ in range(3)]
        finally:
            autodetect.detect_reel_ui = real
        self.assertEqual(found[-1], True)
        self.assertEqual(m.cfg.reel_region, [300, 50 + y_off, 400, 6])
        self.assertEqual(m.cfg.reel_markers, [288, 297, 703, 712, 60 + y_off, 70 + y_off])
        self.assertIsNone(m.marker_watch.shapes)                 # relearnt at the new place

    def test_geometry_without_markers(self):
        import autodetect
        m = self.make(auto_detect=True)
        m.client = (0, 0, 1000, 800)
        y_off = int(800 * autodetect.SEARCH_FROM)
        real = autodetect.detect_reel_ui
        autodetect.detect_reel_ui = lambda img, **kw: autodetect.ReelGeometry(
            region=[300, 50, 400, 6], bar_color=[241, 241, 241], fish_color=[67, 75, 91],
            track=(300, 699), bar_rows=(45, 80))
        try:
            frame = np.zeros((800, 1000, 3), np.uint8)
            for _ in range(3):
                m.auto_find_reel(frame)
        finally:
            autodetect.detect_reel_ui = real
        self.assertEqual(m.cfg.reel_region, [300, 50 + y_off, 400, 6])
        self.assertFalse(getattr(m.cfg, "reel_markers", None))


class TestAutoFindKnownPlace(ControlBase):
    """On red-brown ground the brown end markers can't be picked out (every cast there ran out
    of time); the reel is then looked for where it was found before."""
    MARKERS = [984, 1009, 2430, 2455, 1197, 1221]       # client coords, 3440x1417 client

    def frame(self, name):
        import cv2
        data = np.fromfile(os.path.join(os.path.dirname(__file__), "data", name), np.uint8)
        crop = cv2.cvtColor(cv2.imdecode(data, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        img = np.full((1417, 3440, 3), (95, 44, 47), np.uint8)       # red-brown ground
        img[1150:1150 + crop.shape[0], 940:940 + crop.shape[1]] = crop
        return img

    def find(self, name, markers, region=None):
        m = self.make(auto_detect=True)
        m.client = (0, 0, 3440, 1417)
        m.cfg.reel_markers = markers
        m.cfg.reel_region = region
        frame = self.frame(name)
        return m, [m.auto_find_reel(frame) for _ in range(3)]

    def test_found_where_it_was_before_with_its_strip(self):
        m, found = self.find("red_ground_reel.png", list(self.MARKERS), [1010, 1180, 1420, 14])
        self.assertTrue(found[-1])

    def test_not_found_where_the_strip_was_elsewhere(self):
        # The saved strip says the bar was 20 px higher: whatever is there now is not the reel.
        _, found = self.find("red_ground_reel.png", list(self.MARKERS), [1010, 1160, 1420, 14])
        self.assertFalse(any(found))

    def test_found_where_it_was_before(self):
        m, found = self.find("red_ground_reel.png", list(self.MARKERS))
        self.assertTrue(found[-1])
        x, y, w, h = m.cfg.reel_region
        self.assertEqual((x, w, h), (1010, 1420, 14))
        self.assertLessEqual(abs(y - 1180), 3)
        self.assertEqual(m.cfg.reel_markers, self.MARKERS)

    def test_not_found_without_the_reel(self):
        _, found = self.find("red_ground_no_reel.png", list(self.MARKERS))
        self.assertFalse(any(found))

    def test_not_found_with_no_known_place(self):
        _, found = self.find("red_ground_reel.png", None)
        self.assertFalse(any(found))


class TestAutoFindAria(ControlBase):
    """Pinion's Aria draws its own reel UI: found, saved as style "aria" and read by its reader."""

    def frame(self, name):
        import cv2
        data = np.fromfile(os.path.join(os.path.dirname(__file__), "data", name), np.uint8)
        crop = cv2.cvtColor(cv2.imdecode(data, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        img = np.full((1408, 1712, 3), (60, 50, 45), np.uint8)
        img[1140:1140 + crop.shape[0], 400:400 + crop.shape[1]] = crop
        return img

    def test_found_and_read(self):
        m = self.make(auto_detect=True)
        m.client = (0, 0, 1712, 1408)
        frame = self.frame("aria_in_bar.png")
        found = [m.auto_find_reel(frame) for _ in range(3)]
        self.assertTrue(found[-1])
        self.assertEqual(m.cfg.reel_style, "aria")
        x, y, w, h = m.cfg.reel_region
        self.assertLessEqual(abs(y - 1187), 2)
        m.grabber.grab = lambda rect: frame[rect[1]:rect[1] + rect[3], rect[0]:rect[0] + rect[2]]
        st = m.read_reel()
        self.assertIsNotNone(st)
        self.assertTrue(st.bar_left <= st.fish_x <= st.bar_right)
        gone = self.frame("aria_gone.png")
        m.grabber.grab = lambda rect: gone[rect[1]:rect[1] + rect[3], rect[0]:rect[0] + rect[2]]
        self.assertIsNone(m.read_reel())

    def test_back_to_a_usual_rod(self):
        m = self.make(auto_detect=True)
        m.client = (0, 0, 1712, 1408)
        frame = self.frame("aria_in_bar.png")
        for _ in range(3):
            m.auto_find_reel(frame)
        self.assertEqual(m.cfg.reel_style, "aria")
        geom = autodetect_usual_geometry()
        import autodetect
        autodetect.apply(m.cfg, geom)
        self.assertEqual(m.cfg.reel_style, "")


class TestAutoFindHalibut(TestAutoFindAria):
    """The same for Halibut Harpoon's own reel UI."""

    def frame(self, name):
        name = {"aria_in_bar.png": "halibut_bubble.png",
                "aria_gone.png": "halibut_gone.png"}.get(name, name)
        img = super().frame(name)
        out = np.full_like(img, (60, 50, 45))
        out[1130:1250, 480:1230] = img[1140:1260, 400:1150]
        return out

    def test_found_and_read(self):
        m = self.make(auto_detect=True)
        m.client = (0, 0, 1712, 1408)
        frame = self.frame("aria_in_bar.png")
        m.grabber.grab = lambda rect: frame[rect[1]:rect[1] + rect[3], rect[0]:rect[0] + rect[2]]
        self.assertTrue([m.auto_find_reel(frame) for _ in range(3)][-1])
        self.assertEqual(m.cfg.reel_style, "halibut")
        st = m.read_reel()
        self.assertTrue(st.bar_left <= st.fish_x <= st.bar_right)
        self.assertTrue(st.bar_left <= st.mark_x <= st.bar_right)
        self.assertTrue(m.reel_at_known_place())
        frame = self.frame("aria_gone.png")
        self.assertIsNone(m.read_reel())
        self.assertFalse(m.reel_at_known_place())

    def test_back_to_a_usual_rod(self):
        m = self.make(auto_detect=True)
        m.client = (0, 0, 1712, 1408)
        frame = self.frame("aria_in_bar.png")
        for _ in range(3):
            m.auto_find_reel(frame)
        self.assertEqual(m.cfg.reel_style, "halibut")
        import autodetect
        autodetect.apply(m.cfg, autodetect_usual_geometry())
        self.assertEqual(m.cfg.reel_style, "")


def autodetect_usual_geometry():
    import autodetect
    return autodetect.ReelGeometry([10, 20, 300, 6], [241, 241, 241], [67, 75, 91], (9, 310),
                                   (15, 30), True, [], [5, 8, 311, 314, 18, 28])


class TestReelAfterTheReel(ControlBase):
    """2026-12-24: a "FROZEN!" effect ended the reel for the macro while it went on, and a catch
    started a second reel by itself; both were cast over and lost."""

    def run_cycle(self, shows_after, delay=1.2):
        """shows_after: per reel, seconds after it until a reel is on screen again (None: never)."""
        m = self.make(auto_detect=True, post_catch_delay_s=delay)
        m.check = lambda: None
        self.reels, self.casts, ended = 0, 0, [0.0]

        def reel():
            m.stats["reels"] += 1
            self.reels += 1
            ended[0] = time.perf_counter()

        def known():
            after = shows_after[self.reels - 1] if self.reels <= len(shows_after) else None
            return after is not None and time.perf_counter() - ended[0] >= after

        def cast():
            self.casts += 1
        m.reel, m.reel_at_known_place, m.cast = reel, known, cast
        m.already_shaking, m.shake = (lambda: False), (lambda: True)
        m.cycle()
        return m

    def test_usual_catch_casts_once_and_reels_once(self):
        m = self.run_cycle([None], delay=0.3)
        self.assertEqual((self.casts, self.reels, m.stats["reels"]), (1, 1, 1))

    def test_hidden_for_a_moment_is_the_same_reel(self):
        m = self.run_cycle([0.1])
        self.assertEqual((self.casts, self.reels, m.stats["reels"]), (1, 2, 1))

    def test_second_reel_by_itself_is_reeled_without_casting(self):
        m = self.run_cycle([0.8])
        self.assertEqual((self.casts, self.reels, m.stats["reels"]), (1, 2, 2))

    def test_one_look_is_not_enough(self):
        m = self.make(auto_detect=True, post_catch_delay_s=0.4)
        m.check = lambda: None
        looks = iter([True, True, False] * 100)
        m.reel_at_known_place = lambda: next(looks)
        self.assertIsNone(m.cooldown())

    def test_known_place_on_real_screens(self):
        import cv2
        # One macro throughout: it learns the markers while they are brown (the first screen)
        # and then knows them after the rod has turned them green (the second).
        m = self.make(auto_detect=True, reel_region=[1010, 1201, 1420, 14],
                      reel_markers=[984, 1009, 2430, 2455, 1217, 1242])
        m.client = (0, 0, 3440, 1440)
        for name, want in (("second_reel", True), ("reel_dim_after_freeze", True),
                           ("after_catch", False)):
            data = np.fromfile(os.path.join(os.path.dirname(__file__), "data", name + ".png"),
                               np.uint8)
            crop = cv2.cvtColor(cv2.imdecode(data, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
            full = np.zeros((1440, 3440, 3), np.uint8)
            full[1160:1300, 940:2500] = cv2.resize(crop, (1560, 140))
            m.grabber.grab = lambda r: full[r[1]:r[1] + r[3], r[0]:r[0] + r[2]]
            self.assertEqual(m.reel_at_known_place(), want, name)


class TestReelLostWithMarkers(ControlBase):
    """No bar for a moment while the track's end markers are on screen must not end the reel
    (the macro would cast again in the middle of it)."""

    def run_reel(self, script, shapes=False, **over):
        m = self.make(reel_fps=200, reel_lost_frames=3, reel_lost_ui_s=0.3, reel_timeout_s=5, **over)
        if shapes:
            m.marker_watch.shapes = object()        # markers were seen earlier in this reel
        m.check = lambda: None
        m.release = lambda: None
        holds = []
        m.hold = holds.append
        it = iter(script)

        def fake_read():
            st, ui = next(it, (None, False))
            m.ui_present = ui
            return st
        m.read_reel = fake_read
        t0 = time.perf_counter()
        m.reel()
        return time.perf_counter() - t0, holds

    def test_short_gap_with_markers_keeps_reeling(self):
        import vision
        good = vision.ReelState(width=600, fish_x=300.0, bar_left=200.0, bar_right=400.0)
        script = [(good, True)] * 5 + [(None, True)] * 20 + [(good, True)] * 5
        dur, holds = self.run_reel(script)
        # all 30 scripted frames were read before the (None, False) tail ended it
        self.assertGreaterEqual(len(holds), 30)

    def test_bar_hidden_by_effects_keeps_steering(self):
        import vision
        # fish far right, so the controller holds; then slashes hide the bar for a few frames
        good = vision.ReelState(width=600, fish_x=590.0, bar_left=100.0, bar_right=300.0)
        _, holds = self.run_reel([(good, True)] * 5 + [(None, True)] * 10)
        self.assertTrue(all(holds[5:15]))
        _, holds = self.run_reel([(good, True)] * 5 + [(None, False)] * 10)
        self.assertFalse(any(holds[5:]))          # no markers: the reel is gone, let go

    def test_black_fairy_hidden_without_a_soul_judgement_keeps_steering(self):
        import vision
        good = vision.ReelState(width=600, fish_x=590.0, bar_left=100.0, bar_right=300.0)
        _, holds = self.run_reel([(good, None)] * 5 + [(None, None)] * 10,
                                 reel_style="blackfairy")
        self.assertTrue(all(holds[5:7]))          # 3 lost frames end this test's reel

    def test_markers_gone_ends_quickly(self):
        dur, holds = self.run_reel([(None, False)] * 50)
        self.assertLess(len(holds), 5)

    def test_markers_stuck_on_still_ends_after_grace(self):
        dur, holds = self.run_reel([(None, True)] * 100000)
        self.assertGreater(dur, 0.25)
        self.assertLess(dur, 2.0)

    def test_bar_read_after_markers_gone_ends_reel(self):
        # Full screen: after a catch the "You just caught ..." text and the fish's model sit on
        # the strip and read as a bar; the markers (learnt earlier in the reel) are gone.
        import vision
        junk = vision.ReelState(width=600, fish_x=None, bar_left=250.0, bar_right=330.0)
        dur, holds = self.run_reel([(junk, False)] * 400, shapes=True)
        self.assertLess(len(holds), 10)

    def test_markers_unreadable_but_reel_clear_keeps_reeling(self):
        # 23 Dec log: a reel "done" after 0.3 s with the fish in the bar in every frame.
        import vision
        good = vision.ReelState(width=600, fish_x=300.0, bar_left=200.0, bar_right=400.0)
        m = self.make(reel_fps=200, reel_lost_frames=3, reel_lost_ui_s=0.3, reel_timeout_s=5)
        m.marker_watch.shapes = object()
        m.check = m.release = lambda: None
        holds = []
        m.hold = holds.append
        # clear for 40 frames, then the same reading without a clear fish line: over
        it = iter([True] * 40 + [False] * 400)

        def fake_read():
            m.ui_present, m.reel_clear = False, next(it)
            return good
        m.read_reel = fake_read
        m.reel()
        self.assertGreaterEqual(len(holds), 40)
        self.assertLess(len(holds), 50)

    def test_marker_glow_for_a_moment_keeps_reeling(self):
        import vision
        good = vision.ReelState(width=600, fish_x=300.0, bar_left=200.0, bar_right=400.0)
        script = ([(good, True)] * 5 + [(good, False)] * 2 + [(good, True)] * 5) * 3
        dur, holds = self.run_reel(script, shapes=True)
        self.assertGreaterEqual(len(holds), 36)

    def test_bar_read_without_learnt_markers_unchanged(self):
        import vision
        good = vision.ReelState(width=600, fish_x=300.0, bar_left=200.0, bar_right=400.0)
        dur, holds = self.run_reel([(good, False)] * 30)
        self.assertGreaterEqual(len(holds), 30)

    def test_bar_without_fish_releases_mouse(self):
        import vision
        # fish far right: the controller holds; then only a "bar" (catch text) for 1 s
        good = vision.ReelState(width=600, fish_x=590.0, bar_left=200.0, bar_right=400.0)
        nofish = vision.ReelState(width=600, fish_x=None, bar_left=200.0, bar_right=400.0)
        it = iter([(good, True)] * 5 + [(nofish, True)] * 100000)
        m = self.make(reel_fps=200, reel_lost_frames=3, reel_lost_ui_s=0.3, reel_timeout_s=1.0)
        m.check = lambda: None
        m.release = lambda: None
        holds = []
        m.hold = holds.append

        def fake_read():
            st, ui = next(it)
            m.ui_present = ui
            return st
        m.read_reel = fake_read
        m.reel()
        self.assertTrue(holds[4])
        self.assertFalse(holds[-1])

    def test_without_markers_unchanged(self):
        dur, holds = self.run_reel([(None, None)] * 50)
        self.assertLess(len(holds), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
