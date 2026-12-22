"""Fisch auto-fishing macro.

    python main.py            start (press the toggle key, default F6, to begin/pause)
    python main.py --debug    print reel detection values while reeling

Run calibrate.py once first. The quit key (default F8) releases the mouse and exits.
"""
from __future__ import annotations

import argparse
import sys
import threading
import time
import winsound

import vision
import winput
from config import Config
from reel import ReelController


class Stop(Exception):
    """Raised inside a cycle when the user paused, quit, or Roblox lost focus."""


def log(msg: str) -> None:
    print(time.strftime("[%H:%M:%S] ") + msg, flush=True)


class Macro:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.running = threading.Event()
        self.quitting = threading.Event()
        self.grabber = vision.Grabber()
        self.ctrl = ReelController(cfg)
        self.hwnd: int | None = None
        self.client = (0, 0, 0, 0)
        self.holding = False
        self.stats = {"casts": 0, "reels": 0, "no_bite": 0}

    # ----- hotkeys -----------------------------------------------------------------
    def toggle(self) -> None:
        if self.running.is_set():
            self.running.clear()
            self.release()
            log("PAUSED  (press %s to resume)" % self.cfg.toggle_key.upper())
            _beep(500)
        else:
            self.running.set()
            log("RUNNING (press %s to pause, %s to quit)"
                % (self.cfg.toggle_key.upper(), self.cfg.quit_key.upper()))
            _beep(900)

    def quit(self) -> None:
        self.quitting.set()
        self.running.clear()
        self.release()

    # ----- helpers -----------------------------------------------------------------
    def check(self) -> None:
        """Abort the current cycle if we should not be sending input right now."""
        if self.quitting.is_set() or not self.running.is_set():
            raise Stop
        if self.cfg.require_focus and not winput.is_foreground(self.hwnd):
            raise Stop

    def sleep(self, seconds: float) -> None:
        end = time.perf_counter() + seconds
        while True:
            self.check()
            left = end - time.perf_counter()
            if left <= 0:
                return
            time.sleep(min(left, 0.02))

    def hold(self, on: bool) -> None:
        if on and not self.holding:
            winput.mouse_down()
        elif not on and self.holding:
            winput.mouse_up()
        self.holding = on

    def release(self) -> None:
        winput.mouse_up()
        self.holding = False

    def abs_rect(self, region) -> tuple[int, int, int, int]:
        x, y, w, h = region
        return (self.client[0] + x, self.client[1] + y, w, h)

    def read_reel(self):
        img = self.grabber.grab(self.abs_rect(self.cfg.reel_region))
        return vision.analyze_reel(img, self.cfg)

    def reel_visible(self) -> bool:
        st = self.read_reel()
        return st is not None and st.bar_left is not None

    # ----- one fishing cycle --------------------------------------------------------
    def cycle(self) -> None:
        self.cast()
        if self.shake():
            self.reel()
            self.sleep(self.cfg.post_catch_delay_s)
        else:
            self.stats["no_bite"] += 1
            log("no reel within %.0fs, recasting" % self.cfg.shake_timeout_s)
            # A cast that never bit: click once to reel the line back in.
            self.sleep(0.3)
            winput.click()
            self.sleep(1.0)

    def cast(self) -> None:
        cl, ct, cw, ch = self.client
        winput.move_to(cl + cw // 2, ct + ch // 2)
        self.sleep(0.05)
        self.stats["casts"] += 1
        log("cast #%d" % self.stats["casts"])
        self.hold(True)
        try:
            self.sleep(self.cfg.cast_hold_s)
        finally:
            self.hold(False)
        self.sleep(self.cfg.after_cast_delay_s)

    def shake(self) -> bool:
        """Clear shake prompts until the reel minigame appears. True if it did."""
        cfg = self.cfg
        nav = cfg.shake_mode == "navigation"
        if nav:
            winput.press_key(cfg.nav_key)
            self.sleep(0.05)
        try:
            deadline = time.perf_counter() + cfg.shake_timeout_s
            while time.perf_counter() < deadline:
                self.check()
                if self.reel_visible():
                    return True
                if nav:
                    winput.press_key("enter")
                elif cfg.shake_region:
                    img = self.grabber.grab(self.abs_rect(cfg.shake_region))
                    hit = vision.find_color_blob(img, cfg.shake_color, cfg.shake_tol,
                                                 cfg.shake_min_pixels)
                    if hit:
                        sx, sy = self.abs_rect(cfg.shake_region)[:2]
                        winput.click(sx + hit[0], sy + hit[1])
                self.sleep(cfg.shake_interval_s)
            return False
        finally:
            if nav:
                winput.press_key(cfg.nav_key)   # turn UI navigation back off

    def reel(self) -> None:
        cfg = self.cfg
        self.ctrl.reset()
        frame_s = 1.0 / max(cfg.reel_fps, 1)
        start = last_dbg = time.perf_counter()
        lost = frames = in_bar = 0
        log("reeling")
        try:
            while True:
                self.check()
                t = time.perf_counter()
                if t - start > cfg.reel_timeout_s:
                    log("reel timeout")
                    break
                st = self.read_reel()
                if st is None:
                    lost += 1
                    if lost >= cfg.reel_lost_frames:
                        break
                    self.hold(False)
                else:
                    lost = 0
                    frames += 1
                    self.hold(self.ctrl.update(st, t))
                    if (st.fish_x is not None and st.bar_left is not None
                            and st.bar_left <= st.fish_x <= st.bar_right):
                        in_bar += 1
                    if cfg.debug and t - last_dbg > 0.25:
                        last_dbg = t
                        log("  fish=%s bar=%s..%s hold=%s" % (
                            _f(st.fish_x), _f(st.bar_left), _f(st.bar_right), self.holding))
                spare = frame_s - (time.perf_counter() - t)
                if spare > 0:
                    time.sleep(spare)
        finally:
            self.release()
        self.stats["reels"] += 1
        dur = time.perf_counter() - start
        pct = 100.0 * in_bar / frames if frames else 0.0
        log("reel done in %.1fs (fish in bar %.0f%% of %d frames) | casts=%d reels=%d no-bite=%d"
            % (dur, pct, frames, self.stats["casts"], self.stats["reels"], self.stats["no_bite"]))

    # ----- main loop ----------------------------------------------------------------
    def run(self) -> None:
        watcher = winput.HotkeyWatcher({self.cfg.toggle_key: self.toggle,
                                        self.cfg.quit_key: self.quit})
        watcher.start()
        log("ready. Focus Roblox, equip your rod, then press %s. %s quits."
            % (self.cfg.toggle_key.upper(), self.cfg.quit_key.upper()))
        waiting_msg = ""
        try:
            while not self.quitting.is_set():
                if not self.running.is_set():
                    time.sleep(0.05)
                    continue
                self.hwnd = winput.find_roblox_window()
                msg = ""
                if not self.hwnd:
                    msg = "Roblox window not found"
                elif self.cfg.require_focus and not winput.is_foreground(self.hwnd):
                    msg = "waiting for Roblox to be the active window"
                if msg:
                    if msg != waiting_msg:
                        log(msg)
                    waiting_msg = msg
                    self.release()
                    time.sleep(0.25)
                    continue
                waiting_msg = ""
                self.client = winput.client_rect(self.hwnd)
                try:
                    self.cycle()
                except Stop:
                    self.release()
        except KeyboardInterrupt:
            pass
        finally:
            self.release()
            watcher.stop()
            log("stopped | casts=%d reels=%d no-bite=%d"
                % (self.stats["casts"], self.stats["reels"], self.stats["no_bite"]))


def _f(v) -> str:
    return "-" if v is None else "%.0f" % v


def _beep(freq: int) -> None:
    threading.Thread(target=winsound.Beep, args=(freq, 120), daemon=True).start()


def main() -> int:
    ap = argparse.ArgumentParser(description="Fisch auto-fishing macro")
    ap.add_argument("--debug", action="store_true", help="print reel detection while reeling")
    args = ap.parse_args()

    winput.init_dpi()
    cfg = Config.load()
    if args.debug:
        cfg.debug = True
    if not cfg.calibrated:
        print("Not calibrated yet: run  python calibrate.py  first.")
        return 1
    if cfg.shake_mode == "click" and not cfg.shake_region:
        print("shake_mode is 'click' but no shake_region is set: re-run calibrate.py "
              "and do the shake step, or set shake_mode to 'navigation' in config.json.")
        return 1
    Macro(cfg).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
