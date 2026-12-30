"""Tests for the tkinter window (gui.py). No real mouse/keyboard input is sent: every winput
function that touches input is patched to a no-op, the Roblox window is never found, the hotkey
watcher is replaced, config.json and macro.log are never written.

    python tests/test_gui.py
"""
import contextlib
import io
import math
import os
import shutil
import sys
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gui  # noqa: E402
import main  # noqa: E402
import winput  # noqa: E402
from config import Config  # noqa: E402

INPUT_FUNCS = ("mouse_down", "mouse_up", "click", "move_to", "press_key", "focus",
               "key_down", "key_up")


class FakeWatcher:
    """Stands in for winput.HotkeyWatcher so a real F6/F8 press can't toggle the test macro."""
    instances: list = []

    def __init__(self, bindings, poll_s=0.02):
        self.bindings = bindings
        self.started = self.stopped = False
        FakeWatcher.instances.append(self)

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True


def widgets(root, cls):
    out, todo = [], [root]
    while todo:
        w = todo.pop()
        if isinstance(w, cls):
            out.append(w)
        todo.extend(w.winfo_children())
    return out


def widget_with_text(root, cls, prefix):
    found = [w for w in widgets(root, cls) if str(w.cget("text")).startswith(prefix)]
    assert len(found) == 1, (cls, prefix, found)
    return found[0]


class GuiTestBase(unittest.TestCase):
    start_thread = False
    built_in = ""                          # address in log_webhook.txt
    cfg_extra: dict = {}                   # extra Config fields for a test class

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fisch_gui_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.log_path = self.tmp / "macro.log"

        self.input_calls = []
        for name in INPUT_FUNCS:
            p = mock.patch.object(winput, name,
                                  lambda *a, _n=name, **k: self.input_calls.append(_n))
            p.start()
            self.addCleanup(p.stop)
        for target, attr, value in ((winput, "find_roblox_window", lambda: None),
                                    (winput, "HotkeyWatcher", FakeWatcher),
                                    (main, "_beep", lambda freq: None),
                                    (gui.logsend, "built_in", lambda: self.built_in),
                                    (gui, "LOG_FILE", self.log_path)):
            p = mock.patch.object(target, attr, value)
            p.start()
            self.addCleanup(p.stop)

        out = contextlib.redirect_stdout(io.StringIO())   # main.log() also prints
        out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)

        self.listeners_before = list(main.LOG_LISTENERS)
        self.cfg = Config(cast_hold_s=0.95, post_catch_delay_s=1.8, shake_mode="click",
                          debug=False, **self.cfg_extra)
        self.saves = 0

        def fake_save(*_a, **_k):
            self.saves += 1
        self.cfg.save = fake_save          # instance attribute: real config.json untouched
        self.macro = main.Macro(self.cfg)

        self.root = tk.Tk()
        self.root.withdraw()
        self.app = gui.App(self.root, self.macro, start_thread=self.start_thread)
        self.addCleanup(self._teardown_app)

    def _teardown_app(self):
        if not self.app._closed:
            self.app.close()
        try:
            self.root.destroy()
        except tk.TclError:
            pass                           # already destroyed by close()
        main.LOG_LISTENERS[:] = self.listeners_before

    def pump(self, seconds=0.0, until=None):
        """Run the Tk event loop for a while (or until until() is true)."""
        end = time.monotonic() + seconds
        while True:
            self.root.update()
            if until is not None and until():
                return True
            if time.monotonic() >= end:
                return until is None
            time.sleep(0.01)

    def log_text(self):
        return self.app.log.get("1.0", "end-1c")


class TestInitialState(GuiTestBase):
    def test_name_and_picture(self):
        self.assertEqual(self.root.title(), "T.W.E.R.K.A")
        self.assertTrue(gui.BACKGROUND.is_file())
        self.assertIsNotNone(self.app.background)

    def test_rare_picture(self):
        usual = self.app.background
        with mock.patch.object(gui.random, "randrange", return_value=1):
            self.app._roll_rare(self.app._next_roll)
        self.assertIs(self.app.background, usual)
        with mock.patch.object(gui.random, "randrange", return_value=0) as roll:
            self.app._roll_rare(self.app._next_roll - 0.5)     # not a second yet
            roll.assert_not_called()
            self.app._roll_rare(self.app._next_roll)
            self.app._roll_rare(self.app._next_roll + 5)       # stays: no more rolls
            roll.assert_called_once_with(gui.RARE_ODDS)
        self.assertTrue(self.app.rare)
        self.assertEqual(self.root.title(), "GRAPE GOD")
        self.assertEqual(self.app.canvas.itemcget(self.app._title, "text"), "GRAPE GOD")
        self.assertEqual(self.app.canvas.itemcget(self.app._picture, "image"),
                         str(self.app.background))
        self.assertIsNot(self.app.background, usual)

    def test_stopped_and_start_button(self):
        for _ in range(5):
            self.root.update()
        self.assertEqual(self.app.status.cget("text"), "Stopped")
        self.assertTrue(str(self.app.start_btn.cget("text")).startswith("Start"))
        self.assertIn("F6", str(self.app.start_btn.cget("text")))
        self.assertEqual(self.app.dot.itemcget(self.app.dot_id, "fill"), gui.STATES["stopped"][1])
        self.assertEqual(self.app.stat_vars["time"].get(), "0:00")
        self.assertIsNone(self.app.thread)

    def test_no_save_and_no_input_during_construction(self):
        self.pump(0.15)
        self.assertEqual(self.saves, 0, "building the window must not write config.json")
        self.assertEqual(self.input_calls, [])

    def test_listener_registered_once(self):
        self.assertEqual(main.LOG_LISTENERS.count(self.app._on_log), 1)


class TestTabs(GuiTestBase):
    def state(self, tab):
        items = self.app.canvas.find_withtag("tab:" + tab)
        self.assertTrue(items)
        return {self.app.canvas.itemcget(i, "state") for i in items}

    def test_one_tab_shows_at_a_time(self):
        self.assertEqual(self.app.tab, "log")
        for open_tab, _label in gui.TABS:
            self.app.show_tab(open_tab)
            for tab, _label in gui.TABS:
                self.assertEqual(self.state(tab), {"normal" if tab == open_tab else "hidden"})
        self.assertEqual(self.saves, 0)

    def test_latest_line_shows_off_the_log_tab(self):
        main.log("hello " + "x" * 300)
        self.app._refresh()
        item = self.app._latest
        self.assertEqual(self.app.canvas.itemcget(item, "state"), "hidden")
        self.app.show_tab("options")
        self.assertEqual(self.app.canvas.itemcget(item, "state"), "normal")
        self.assertIn("hello", self.app.canvas.itemcget(item, "text"))
        self.assertEqual(len(self.app.canvas.itemcget(item, "text")), 160)


class TestLog(GuiTestBase):
    def test_lines_appear_after_poll(self):
        main.log("hello from the macro")
        self.assertNotIn("hello from the macro", self.log_text())   # not before _poll runs
        self.assertTrue(self.pump(1.0, until=lambda: "hello from the macro" in self.log_text()))
        self.assertEqual(str(self.app.log.cget("state")), "disabled")

    def test_log_from_other_thread(self):
        import threading
        t = threading.Thread(target=lambda: [main.log("bg %d" % i) for i in range(50)])
        t.start()
        t.join()
        self.assertTrue(self.pump(1.0, until=lambda: "bg 49" in self.log_text()))
        self.assertEqual(sum(1 for ln in self.log_text().splitlines() if " bg " in ln), 50)

    def test_trimmed_to_max_lines(self):
        n = gui.MAX_LOG_LINES + 50
        for i in range(n):
            main.log("line %d" % i)
        self.assertTrue(self.pump(1.0, until=lambda: "line %d" % (n - 1) in self.log_text()))
        lines = self.log_text().splitlines()
        self.assertEqual(len(lines), gui.MAX_LOG_LINES)
        self.assertTrue(lines[0].endswith("line 50"), lines[0])
        self.assertTrue(lines[-1].endswith("line %d" % (n - 1)), lines[-1])

        # still trimmed after more batches
        for i in range(n, n + 30):
            main.log("line %d" % i)
        self.assertTrue(self.pump(1.0, until=lambda: "line %d" % (n + 29) in self.log_text()))
        self.assertEqual(len(self.log_text().splitlines()), gui.MAX_LOG_LINES)


class TestStatus(GuiTestBase):
    def test_every_state(self):
        self.macro.running.set()
        for state, (label, colour) in gui.STATES.items():
            self.macro.state = state
            self.app._refresh()
            if state == "stopped":
                # running but the loop hasn't moved on yet: still shows "Stopped"
                self.assertEqual(self.app.status.cget("text"), "Stopped")
            else:
                self.assertEqual(self.app.status.cget("text"), label)
            self.assertEqual(self.app.dot.itemcget(self.app.dot_id, "fill"), colour)
            self.assertTrue(str(self.app.start_btn.cget("text")).startswith("Pause"))

        self.macro.state = "something_new"
        self.app._refresh()
        self.assertEqual(self.app.status.cget("text"), "Something_New")

        self.macro.running.clear()
        self.macro.state = "reeling"          # not running => always shown as stopped
        self.app._refresh()
        self.assertEqual(self.app.status.cget("text"), "Stopped")
        self.assertEqual(self.app.dot.itemcget(self.app.dot_id, "fill"), gui.STATES["stopped"][1])
        self.assertTrue(str(self.app.start_btn.cget("text")).startswith("Start"))

    def test_poll_updates_without_direct_call(self):
        self.macro.running.set()
        self.macro.state = "reeling"
        self.assertTrue(self.pump(1.0, until=lambda: self.app.status.cget("text") == "Reeling"))

    def test_stats(self):
        self.macro.stats.update(casts=7, reels=3, bad_reels=1, shakes=12, no_bite=2)
        self.app._refresh()
        got = {k: self.app.stat_vars[k].get()
               for k in ("casts", "caught", "bad_reels", "shakes", "no_bite")}
        # Catches leaves out the reels where the fish got away
        self.assertEqual(got, {"casts": "7", "caught": "2", "bad_reels": "1", "shakes": "12",
                               "no_bite": "2"})

    def test_timer_counts_only_while_running(self):
        self.app._refresh()
        self.assertEqual(self.app.stat_vars["time"].get(), "0:00")
        self.macro.running.set()
        self.app._refresh()
        self.app.run_since -= 65          # pretend it has been running 65 s
        self.app._refresh()
        self.assertEqual(self.app.stat_vars["time"].get(), "1:05")
        self.macro.running.clear()
        self.app._refresh()
        frozen = self.app.stat_vars["time"].get()
        self.assertEqual(frozen, "1:05")
        time.sleep(1.1)
        self.app._refresh()
        self.assertEqual(self.app.stat_vars["time"].get(), frozen)   # paused: no counting
        self.macro.running.set()
        self.app._refresh()
        time.sleep(1.1)
        self.app._refresh()
        self.assertEqual(self.app.stat_vars["time"].get(), "1:06")

    def test_poll_survives_an_error(self):
        errors = []
        self.root.report_callback_exception = lambda *exc: errors.append(exc[1])
        stats = self.macro.stats
        self.macro.stats = None              # makes one refresh raise
        self.assertTrue(self.pump(1.0, until=lambda: errors))
        self.macro.stats = stats
        self.macro.running.set()
        self.macro.state = "casting"
        self.assertTrue(self.pump(1.0, until=lambda: self.app.status.cget("text") == "Casting"),
                        "polling must keep going after an error")

    def test_unknown_or_missing_state(self):
        self.macro.running.set()
        self.macro.state = None
        self.app._refresh()
        self.assertEqual(self.app.status.cget("text"), "None")


class TestSettings(GuiTestBase):
    def spinbox(self, var):
        name = str(var)
        found = [w for w in widgets(self.root, ttk.Spinbox) if str(w.cget("textvariable")) == name]
        self.assertEqual(len(found), 1)
        return found[0]

    def type_into(self, box, text):
        box.delete(0, "end")
        box.insert(0, text)

    def test_shake_radio(self):
        widget_with_text(self.root, ttk.Radiobutton, "Keyboard").invoke()
        self.assertEqual(self.cfg.shake_mode, "navigation")
        widget_with_text(self.root, ttk.Radiobutton, "Click").invoke()
        self.assertEqual(self.cfg.shake_mode, "click")
        self.assertGreaterEqual(self.saves, 2)

    def test_stall_checkbox(self):
        box = widget_with_text(self.root, ttk.Checkbutton, "Lullaby stalling")
        self.assertIs(self.cfg.lullaby_stall, False)
        box.invoke()
        self.assertIs(self.cfg.lullaby_stall, True)
        box.invoke()
        self.assertIs(self.cfg.lullaby_stall, False)

    def test_lullaby_checkbox(self):
        box = widget_with_text(self.root, ttk.Checkbutton, "Lullaby rod")
        self.assertIs(self.cfg.lullaby, False)
        box.invoke()
        self.assertIs(self.cfg.lullaby, True)
        box.invoke()
        self.assertIs(self.cfg.lullaby, False)

    def test_skip_shake_checkbox(self):
        box = widget_with_text(self.root, ttk.Checkbutton, "Instant-catch rod")
        self.assertIs(self.cfg.skip_shake, False)
        box.invoke()
        self.assertIs(self.cfg.skip_shake, True)
        box.invoke()
        self.assertIs(self.cfg.skip_shake, False)

    def test_debug_checkbox(self):
        box = widget_with_text(self.root, ttk.Checkbutton, "Detailed log")
        box.invoke()
        self.assertIs(self.cfg.debug, True)
        box.invoke()
        self.assertIs(self.cfg.debug, False)

    def test_topmost_checkbox(self):
        box = widget_with_text(self.root, ttk.Checkbutton, "Keep this window on top")
        box.invoke()
        self.assertTrue(bool(self.root.attributes("-topmost")))
        box.invoke()
        self.assertFalse(bool(self.root.attributes("-topmost")))
        self.assertEqual(self.saves, 0)

    def test_cast_and_pause_values(self):
        cast, pause = self.spinbox(self.app.cast_var), self.spinbox(self.app.pause_var)
        self.type_into(cast, "1.25")
        self.assertEqual(self.cfg.cast_hold_s, 1.25)
        self.type_into(pause, "3.5")
        self.assertEqual(self.cfg.post_catch_delay_s, 3.5)
        self.assertGreater(self.saves, 0)

    def test_spin_arrows(self):
        self.app.cast_var.set("1.0")
        saves = self.saves
        self.spinbox(self.app.cast_var).event_generate("<<Increment>>")
        self.root.update()
        self.assertAlmostEqual(self.cfg.cast_hold_s, 1.05)
        self.assertEqual(self.saves, saves + 1, "one click should save once")

    def test_invalid_text_keeps_old_value(self):
        self.app.cast_var.set("1.5")
        self.app.pause_var.set("2.0")
        for bad in ("abc", "", "-", ".", "1.2.3", "nan", "inf", "-inf"):
            with self.subTest(bad=bad):
                self.app.cast_var.set(bad)
                self.app.pause_var.set(bad)
                self.assertEqual(self.cfg.cast_hold_s, 1.5)
                self.assertEqual(self.cfg.post_catch_delay_s, 2.0)
                self.assertTrue(math.isfinite(self.cfg.cast_hold_s))

    def test_clamped(self):
        for text, cast, pause in (("99", 3.0, 10.0), ("-5", 0.1, 0.0), ("0", 0.1, 0.0),
                                  ("1e9", 3.0, 10.0)):
            with self.subTest(text=text):
                self.app.cast_var.set(text)
                self.app.pause_var.set(text)
                self.assertEqual(self.cfg.cast_hold_s, cast)
                self.assertEqual(self.cfg.post_catch_delay_s, pause)

    def test_bad_number_does_not_block_other_fields(self):
        self.app.pause_var.set("abc")
        self.app.cast_var.set("2.0")
        self.assertEqual(self.cfg.cast_hold_s, 2.0)

    def test_save_error_is_logged_not_raised(self):
        def broken(*_a, **_k):
            raise OSError("disk full")
        self.cfg.save = broken
        self.app.cast_var.set("1.1")
        self.assertEqual(self.cfg.cast_hold_s, 1.1)
        self.assertTrue(self.pump(1.0, until=lambda: "could not save settings" in self.log_text()))


class TestWebhook(GuiTestBase):
    URL = "https://discord.com/api/webhooks/123456789012345678/" + "x" * 68

    def setUp(self):
        super().setUp()
        self.sent = []
        self.app.reporter.send = lambda *a, **k: self.sent.append((a, k))

    def test_paste_saves_and_is_hidden(self):
        self.app.webhook_var.set(" " + self.URL + " ")
        self.assertEqual(self.app.cfg.webhook_url, self.URL)
        self.assertEqual(self.app.reporter.url, self.URL)
        shown = [w for w in widgets(self.root, ttk.Entry) if str(w.cget("show"))]
        self.assertEqual(len(shown), 2)                    # and the log webhook
        self.app.webhook_var.set(self.URL[:50])
        self.assertEqual((self.app.cfg.webhook_url, self.app.reporter.url), ("", ""))

    def test_button(self):
        button = widget_with_text(self.root, ttk.Button, "Send stats now")
        button.invoke()
        self.assertEqual(self.sent, [])
        self.pump(0.3)
        self.assertIn("paste a webhook address first", self.log_text())
        self.app.webhook_var.set(self.URL)
        self.app.macro.stats["casts"] = 5
        self.app._refresh()
        button.invoke()
        args, kwargs = self.sent[-1]
        self.assertEqual((args[0]["casts"], args[1], args[2]), ("5", "Stopped", False))
        self.assertTrue(kwargs["tell"])
        self.assertNotIn("x" * 20, self.log_text())


class TestSendLog(GuiTestBase):
    URL = TestWebhook.URL

    def setUp(self):
        super().setUp()
        self.sent = []
        self.app.log_sender.send = lambda path, cfg, url: self.sent.append((path, url))

    def test_box_is_separate_from_the_stats_one(self):
        self.app.log_webhook_var.set(" " + self.URL + " ")
        self.assertEqual((self.cfg.log_webhook_url, self.cfg.webhook_url), (self.URL, ""))
        self.assertEqual(self.app.reporter.url, "")
        self.app.log_webhook_var.set(self.URL[:50])
        self.assertEqual(self.cfg.log_webhook_url, "")

    def test_only_the_button_sends(self):
        button = widget_with_text(self.root, ttk.Button, "Send log")
        button.invoke()
        self.assertEqual(self.sent, [])
        self.pump(0.3)
        self.assertIn("paste the log webhook address", self.log_text())
        self.app.log_webhook_var.set(self.URL)
        self.pump(0.3)
        self.assertEqual(self.sent, [])
        button.invoke()
        self.assertEqual(self.sent, [(self.log_path, self.URL)])
        self.assertNotIn("x" * 20, self.log_text())


class TestSendLogBuiltIn(GuiTestBase):
    built_in = TestWebhook.URL

    def test_just_a_button(self):
        self.assertEqual(len([w for w in widgets(self.root, ttk.Entry) if str(w.cget("show"))]), 1)
        sent = []
        self.app.log_sender.send = lambda path, cfg, url: sent.append((path, url))
        widget_with_text(self.root, ttk.Button, "Send log").invoke()
        self.assertEqual(sent, [(self.log_path, self.built_in)])
        self.assertEqual(self.cfg.log_webhook_url, "")          # not copied to config.json


class BarRadioMixin:
    WHITE_TEXT = "White only"
    BRIGHT_TEXT = "Any colour"

    def radios(self):
        return (widget_with_text(self.root, ttk.Radiobutton, self.WHITE_TEXT),
                widget_with_text(self.root, ttk.Radiobutton, self.BRIGHT_TEXT))

    def selected(self):
        self.root.update()
        white, bright = self.radios()
        return [name for name, w in (("white", white), ("bright", bright))
                if w.instate(["selected"])]


class TestBarRadioDefault(BarRadioMixin, GuiTestBase):
    # Config() default is "bright".

    def test_reflects_config_at_startup(self):
        self.assertEqual(self.cfg.bar_mode, "bright")
        self.assertEqual(self.app.bar_var.get(), "bright")
        self.assertEqual(self.selected(), ["bright"])
        self.assertEqual(self.saves, 0)

    def test_values(self):
        white, bright = self.radios()
        self.assertEqual(str(white.cget("value")), "white")
        self.assertEqual(str(bright.cget("value")), "bright")
        self.assertEqual(str(white.cget("variable")), str(self.app.bar_var))
        self.assertEqual(str(bright.cget("variable")), str(self.app.bar_var))

    def test_select_each_saves_once(self):
        white, bright = self.radios()
        for widget, mode in ((white, "white"), (bright, "bright"), (white, "white")):
            with self.subTest(mode=mode):
                saves = self.saves
                widget.invoke()
                self.root.update()
                self.assertEqual(self.cfg.bar_mode, mode)
                self.assertEqual(self.saves, saves + 1, "one click should save once")
                self.assertEqual(self.selected(), [mode])

    def test_other_settings_keep_bar_mode(self):
        self.radios()[0].invoke()
        widget_with_text(self.root, ttk.Radiobutton, "Keyboard").invoke()
        self.app.cast_var.set("1.3")
        self.assertEqual(self.cfg.bar_mode, "white")
        self.assertEqual(self.cfg.shake_mode, "navigation")


class TestBarRadioWhiteAtStartup(BarRadioMixin, GuiTestBase):
    cfg_extra = {"bar_mode": "white"}

    def test_reflects_config_at_startup(self):
        self.assertEqual(self.app.bar_var.get(), "white")
        self.assertEqual(self.selected(), ["white"])
        self.pump(0.1)
        self.assertEqual(self.saves, 0)
        self.assertEqual(self.cfg.bar_mode, "white")

    def test_switch_to_bright(self):
        self.radios()[1].invoke()
        self.assertEqual(self.cfg.bar_mode, "bright")
        self.assertEqual(self.saves, 1)


class TestBarRadioColorAtStartup(BarRadioMixin, GuiTestBase):
    # calibrate.py can leave bar_mode = "color": neither radio is selected and saving other
    # settings must not quietly switch the macro to another mode.
    cfg_extra = {"bar_mode": "color"}

    def test_nothing_selected(self):
        self.assertEqual(self.selected(), [])
        self.assertEqual(self.cfg.bar_mode, "color")
        white, bright = self.radios()
        for w in (white, bright):
            self.assertFalse(w.instate(["alternate"]), "should look unselected, not tri-state")

    def test_other_controls_keep_color(self):
        widget_with_text(self.root, ttk.Radiobutton, "Keyboard").invoke()
        widget_with_text(self.root, ttk.Checkbutton, "Detailed log").invoke()
        self.app.cast_var.set("1.4")
        self.app.pause_var.set("2.5")
        self.root.update()
        self.assertGreaterEqual(self.saves, 4)
        self.assertEqual(self.cfg.bar_mode, "color")
        self.assertEqual(self.selected(), [])

    def test_picking_one_replaces_color(self):
        self.radios()[0].invoke()
        self.assertEqual(self.cfg.bar_mode, "white")
        self.assertEqual(self.saves, 1)
        self.assertEqual(self.selected(), ["white"])


class TestMacroThread(GuiTestBase):
    start_thread = True

    def test_start_wait_stop_close(self):
        self.assertTrue(self.app.thread.is_alive())
        self.assertTrue(self.pump(2.0, until=lambda: "ready." in self.log_text()))
        self.assertTrue(FakeWatcher.instances[-1].started)

        self.app.start_btn.invoke()
        self.assertTrue(self.macro.running.is_set())
        self.assertTrue(self.macro.focus_on_start)
        self.assertTrue(self.pump(3.0, until=lambda: "Roblox window not found" in self.log_text()))
        self.assertTrue(self.pump(2.0, until=lambda: self.macro.state == "waiting"))
        self.assertTrue(self.pump(1.0, until=lambda: self.app.status.cget("text")
                                  == gui.STATES["waiting"][0]))
        self.assertTrue(str(self.app.start_btn.cget("text")).startswith("Pause"))

        widget_with_text(self.root, ttk.Button, "Stop").invoke()
        self.assertFalse(self.macro.running.is_set())
        self.assertTrue(self.pump(1.0, until=lambda: "PAUSED" in self.log_text()))
        self.assertTrue(self.pump(1.0, until=lambda: self.app.status.cget("text") == "Stopped"))
        self.assertTrue(str(self.app.start_btn.cget("text")).startswith("Start"))
        self.assertTrue(self.pump(1.0, until=lambda: self.macro.state == "stopped"))
        self.assertTrue(self.app.thread.is_alive(), "Stop pauses; the loop keeps running")

        # Start button again (toggle) then the button as Pause
        self.app.start_btn.invoke()
        self.assertTrue(self.macro.running.is_set())
        self.app.start_btn.invoke()
        self.assertFalse(self.macro.running.is_set())

        thread = self.app.thread
        t0 = time.monotonic()
        self.app.close()
        self.assertLess(time.monotonic() - t0, 2.5)
        self.assertFalse(thread.is_alive())
        self.assertNotIn(self.app._on_log, main.LOG_LISTENERS)
        self.assertTrue(FakeWatcher.instances[-1].stopped)
        self.app.close()                       # second close is harmless

        # nothing but mouse_up (release) and no focus (no window) was "sent"
        self.assertEqual(set(self.input_calls) - {"mouse_up"}, set())

    def test_window_close_button(self):
        thread = self.app.thread
        self.root.protocol("WM_DELETE_WINDOW")   # the handler is wired
        self.app.close()
        thread.join(2.0)
        self.assertFalse(thread.is_alive())
        with self.assertRaises(tk.TclError):
            self.root.winfo_exists()


class TestLogFile(GuiTestBase):
    def test_lines_written_to_patched_file(self):
        self.assertEqual(Path(self.app.logfile.name), self.log_path)
        main.log("written to file")
        content = self.log_path.read_text(encoding="utf-8")
        self.assertIn("written to file", content)
        self.app.close()
        self.assertIsNone(self.app.logfile)
        main.log("after close")                  # no listener, no error
        self.assertNotIn("after close", self.log_path.read_text(encoding="utf-8"))

    def test_real_log_untouched(self):
        self.assertNotEqual(Path(self.app.logfile.name).resolve(),
                            Path(gui.__file__).with_name("macro.log").resolve())

    def test_on_log_after_close_is_safe(self):
        self.app.close()
        self.app._on_log("late line from a slow thread")   # must not raise

    def test_big_log_is_started_fresh(self):
        self.app.close()
        self.log_path.write_bytes(b"x" * 1_000_001)
        f = gui._open_log()
        try:
            self.assertEqual(self.log_path.stat().st_size, 0)
        finally:
            f.close()

    def test_unwritable_log_is_ignored(self):
        self.app.close()
        with mock.patch.object(gui, "LOG_FILE", self.tmp / "missing_dir" / "macro.log"):
            self.assertIsNone(gui._open_log())
            root = tk.Tk()
            root.withdraw()
            try:
                app = gui.App(root, main.Macro(self.cfg), start_thread=False)
                self.assertIsNone(app.logfile)
                main.log("still works")
                root.update()
                app._refresh()
                app.close()
            finally:
                try:
                    root.destroy()
                except tk.TclError:
                    pass


class TestUpdates(GuiTestBase):
    """The update checkbox and button. GitHub, the restart and the dialog are all faked."""

    def run_update(self, result, auto=False, answer=False, running=False):
        calls = {"update": 0, "ask": 0, "popen": []}

        def fake_update(timeout=5):
            calls["update"] += 1
            if isinstance(result, Exception):
                raise result
            return dict(result)

        def fake_ask(*a, **k):
            calls["ask"] += 1
            return answer

        if running:
            self.macro.running.set()
        with mock.patch.object(gui.fisch_update, "update", fake_update), \
                mock.patch.object(gui.messagebox, "askyesno", fake_ask), \
                mock.patch.object(gui.subprocess, "Popen",
                                  lambda *a, **k: calls["popen"].append(a)):
            self.app.start_update(auto=auto)
            self.assertEqual(str(self.app.update_btn.cget("state")), "disabled")
            self.app.update_thread.join(5)
            self.pump(0.3, until=lambda: self.app._closed or
                      str(self.app.update_btn.cget("state")) == "normal")
        self.macro.running.clear()
        return calls

    def log_text(self):
        if self.app._closed:
            return ""
        self.app._refresh()
        return self.app.log.get("1.0", "end")

    def test_checkbox_saves(self):
        self.assertTrue(self.app.auto_update_var.get())
        self.app.auto_update_var.set(False)
        self.app._save()
        self.assertFalse(self.cfg.auto_update)

    def test_manual_check_current_is_logged(self):
        calls = self.run_update({"status": "current", "message": "Up to date (abc1234)."})
        self.assertEqual(calls["update"], 1)
        self.assertIn("Up to date", self.log_text())
        self.assertEqual(str(self.app.update_btn.cget("state")), "normal")

    def test_auto_check_quiet_when_nothing_new(self):
        for status in ("current", "git"):
            self.run_update({"status": status, "message": "msg-" + status}, auto=True)
            self.assertNotIn("msg-" + status, self.log_text())

    def test_auto_check_reports_offline(self):
        self.run_update({"status": "offline", "message": "Couldn't check for updates (URLError)."},
                        auto=True)
        self.assertIn("Couldn't check", self.log_text())

    def test_exception_in_update_does_not_break_app(self):
        self.run_update(RuntimeError("boom"))
        self.assertIn("Update failed: boom", self.log_text())
        self.assertFalse(self.app._closed)

    def test_updated_restart_yes(self):
        calls = self.run_update({"status": "updated", "changed": ["gui.py"],
                                 "message": "Updated to abc1234: gui.py"}, answer=True)
        self.assertEqual(calls["ask"], 1)
        self.assertEqual(len(calls["popen"]), 1)
        self.assertTrue(self.app._closed)

    def test_updated_restart_no(self):
        calls = self.run_update({"status": "updated", "changed": ["gui.py"],
                                 "message": "Updated to abc1234: gui.py"}, answer=False)
        self.assertEqual(calls["popen"], [])
        self.assertFalse(self.app._closed)
        self.assertIn("next time the app opens", self.log_text())

    def test_updated_while_running_does_not_ask(self):
        calls = self.run_update({"status": "updated", "changed": ["gui.py"],
                                 "message": "Updated to abc1234: gui.py"}, running=True)
        self.assertEqual(calls["ask"], 0)
        self.assertEqual(calls["popen"], [])
        self.assertIn("next time the app opens", self.log_text())

    def test_second_click_while_checking_is_ignored(self):
        import threading
        gate = threading.Event()
        n = []

        def slow_update(timeout=5):
            n.append(1)
            gate.wait(5)
            return {"status": "current", "message": "ok"}

        with mock.patch.object(gui.fisch_update, "update", slow_update):
            self.app.start_update()
            self.app.start_update()
            gate.set()
            self.app.update_thread.join(5)
        self.assertEqual(len(n), 1)

    # ----- FischMacro.exe (frozen): the new .exe is swapped in by a script on exit ---------
    EXE_UPDATED = {"status": "updated", "changed": ["FischMacro.exe"], "restart_required": True,
                   "message": "Downloaded the new version (v1.1.0)."}

    @contextlib.contextmanager
    def frozen(self, pending=True, frozen=True):
        swaps = []

        def fake_swap(relaunch):
            swaps.append(relaunch)
            return True
        with mock.patch.object(gui.paths, "FROZEN", frozen), \
                mock.patch.object(gui.fisch_update, "swap_on_exit", fake_swap), \
                mock.patch.object(gui.fisch_update, "pending_update", lambda: pending):
            yield swaps

    def test_frozen_restart_yes_swaps_and_relaunches(self):
        with self.frozen() as swaps:
            calls = self.run_update(self.EXE_UPDATED, answer=True)
        self.assertEqual(calls["ask"], 1)
        self.assertEqual(swaps, [True])                 # once: close() doesn't swap again
        self.assertEqual(calls["popen"], [])            # no python/script relaunch
        self.assertTrue(self.app._closed)

    def test_frozen_restart_no_swaps_on_close(self):
        with self.frozen() as swaps:
            calls = self.run_update(self.EXE_UPDATED, answer=False)
            self.assertEqual(swaps, [])
            self.assertFalse(self.app._closed)
            self.assertIn("next time the app opens", self.log_text())
            self.app.close()
        self.assertEqual(swaps, [False])                # swapped in, not reopened
        self.assertEqual(calls["popen"], [])

    def test_frozen_running_swaps_on_close(self):
        with self.frozen() as swaps:
            calls = self.run_update(self.EXE_UPDATED, running=True)
            self.assertIn("next time the app opens", self.log_text())
            self.app.close()
        self.assertEqual(calls["ask"], 0)
        self.assertEqual(swaps, [False])

    def test_frozen_close_without_pending_update(self):
        with self.frozen(pending=False) as swaps:
            self.app.close()
        self.assertEqual(swaps, [])

    def test_source_close_never_swaps(self):
        with self.frozen(frozen=False) as swaps:
            self.app.close()
        self.assertEqual(swaps, [])

    def test_frozen_swap_error_still_closes(self):
        def boom(relaunch):
            raise OSError("no temp folder")
        with mock.patch.object(gui.paths, "FROZEN", True), \
                mock.patch.object(gui.fisch_update, "swap_on_exit", boom), \
                mock.patch.object(gui.fisch_update, "pending_update", lambda: True):
            self.app.restart()
        self.assertTrue(self.app._closed)

    def startup_log(self, frozen):
        """main_gui()'s first log lines, with the window, settings and update check faked."""
        lines, updates = [], []

        class FakeApp:
            def __init__(self, root, macro):
                pass

            def start_update(self, auto=False):
                updates.append(auto)
        main.LOG_LISTENERS.append(lines.append)
        try:
            with mock.patch.object(gui.paths, "FROZEN", frozen), \
                    mock.patch.object(gui.fisch_update, "installed_version", lambda: "b" * 40), \
                    mock.patch.object(gui.Config, "load", lambda *a, **k: self.cfg), \
                    mock.patch.object(gui, "App", FakeApp), \
                    mock.patch.object(gui.winput, "init_dpi", lambda: None), \
                    mock.patch.object(tk.Tk, "deiconify", lambda self: None), \
                    mock.patch.object(tk.Tk, "mainloop", lambda self, n=0: self.destroy()):
                self.assertEqual(gui.main_gui(), 0)
        finally:
            main.LOG_LISTENERS.remove(lines.append)
        self.assertEqual(updates, [True])
        return lines

    def test_startup_logs_exe_version_when_frozen(self):
        lines = self.startup_log(frozen=True)
        self.assertTrue(any(ln.endswith("version %s" % gui.fisch_update.VERSION)
                            for ln in lines), lines)
        self.assertFalse(any("bbbbbbb" in ln for ln in lines))

    def test_startup_logs_commit_from_source(self):
        lines = self.startup_log(frozen=False)
        self.assertTrue(any(ln.endswith("version bbbbbbb") for ln in lines), lines)


if __name__ == "__main__":
    unittest.main(verbosity=2)
