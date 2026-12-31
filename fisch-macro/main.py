"""Fisch auto-fishing macro.

    python main.py            start (press the toggle key, default F6, to begin/pause)
    python main.py --debug    print reel detection values while reeling

The reel bar is found automatically (autodetect.py); calibrate.py is only a fallback.
The quit key (default F8) releases the mouse and exits.
"""
from __future__ import annotations

import argparse
import sys
import threading
from concurrent.futures import Future, ThreadPoolExecutor
import time
import winsound

import numpy as np

import autodetect
import camera
import lullaby
import nuke
import paths
import reelshots
import rod
import shake
import vision
import winput
from config import Config
from reel import ReelController

try:                            # these need OpenCV; every other rod works without it
    import aria
    import blackfairy
except ImportError:
    aria = blackfairy = None


# Reel UIs with their own reader, by config.reel_style.
STYLE_READERS = dict(vision.STYLE_READERS)
if blackfairy:
    STYLE_READERS["blackfairy"] = blackfairy.analyze
# How long the right button is held for a Soul Judgement click, and how long the fish is stunned
# after it: effects can hide the fish then, but it stays where it was.
RIGHT_HOLD_S = 0.04
STUN_S = 4.0
# The hit's effects can also hide the whole reel for a moment: not the end of it before this long.
SOUL_HIDE_S = 1.0
# When effects hide the bar (slashes, a Soul Judgement hit) while the reel is still there, the bar is
# kept by the fish blindly for this long: letting go slides it to the left wall and loses the fish.
# The reel is known to be there by its end markers, or on Black Fairy's UI, which has none, by the
# loop not having given up yet.
EFFECT_COAST_S = 0.6
# While reeling, a frame with a bar but no fish line keeps the last hold/release decision. After
# this long without the fish, release instead: what is being read is probably not the reel any
# more (e.g. catch text after the UI has gone), and holding the mouse then charges a cast that
# gets thrown, at a random power, as soon as the reel loop lets go.
NO_FISH_RELEASE_S = 0.5


class Stop(Exception):
    """Raised inside a cycle when the user paused, quit, or Roblox lost focus."""


# Functions called with every log line (the GUI adds one). Console printing is skipped when
# there is no console (pythonw).
LOG_LISTENERS: list = []


def log(msg: str) -> None:
    line = time.strftime("[%H:%M:%S] ") + msg
    if sys.stdout is not None:
        try:
            print(line, flush=True)
        except (OSError, ValueError):
            pass
    for fn in list(LOG_LISTENERS):
        try:
            fn(line)
        except Exception:  # noqa: BLE001 - a broken listener must not stop the macro
            pass


# A reel seen again within this long of "reel done" is the same one; a new one takes ~1 s to come.
SAME_REEL_S = 0.7
# Click mode: the pause between looks for shake buttons. A button that has just shown up is looked
# at again after QUICK_LOOK_S, up to QUICK_LOOKS times, so it is clicked as soon as it stops.
CLICK_LOOK_S = 0.02
QUICK_LOOK_S = 0.02
QUICK_LOOKS = 4
# Navigation mode: Enter is pressed only while a shake button is up, or it lands on whatever else
# is selected (it opened the emote wheel). If no button has ever been seen, the finder may not work
# on this screen, so Enter is pressed anyway after this long.
NAV_BLIND_S = 3.0
# Looks in a row that must show a reel at the last one's place.
REEL_BACK_LOOKS = 3
# Wait after pressing the rod's key for the rod and its outline in the hotbar to appear.
EQUIP_WAIT_S = 0.8
# The nuke minigame: how often the gauge is read, how long it may be out of sight before it counts
# as over, the longest it can take, and how long its ending (and the explosion) is left to play.
NUKE_LOOK_S = 0.03
NUKE_GONE_S = 0.4
NUKE_TIMEOUT_S = 45.0
NUKE_SETTLE_S = 2.5
# Mouse travel is sent in pieces while turning the camera, then the view is given time to follow.
TURN_SETTLE_S = 0.12
# Lullaby: its dial slides up into place, so it must be seen still this many looks in a row; and
# the reel is over once it has been gone this long.
DIAL_STILL_LOOKS = 3
DIAL_GONE_S = 0.4
# Lullaby stalling is meant to go on and on: give up on a reel only after this long.
STALL_TIMEOUT_S = 3600.0
# A beat while the mouse is already held: let go this long, so that pressing again counts.
REPRESS_S = 0.02
# Lullaby stalling is meant to go on and on: give up on a reel only after this long.
STALL_TIMEOUT_S = 3600.0
# A beat while the mouse is already held: let go this long, so that pressing again counts.
REPRESS_S = 0.02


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
        self.finder = autodetect.StableFinder()
        self.marker_watch = vision.MarkerWatch()   # are the reel UI's end markers on screen?
        self.ui_present: bool | None = None          # last answer (None: markers unknown)
        self.reel_clear = False      # last frame: fish line and bar plainly there (reel_in_view)
        self._reel_layout_cache: tuple | None = None
        self.last_capture = None                     # what read_reel grabbed last
        self.recorder = reelshots.ReelRecorder()     # pictures of a reel that goes wrong
        self.stats = {"casts": 0, "reels": 0, "no_bite": 0, "shakes": 0, "bad_reels": 0,
                      "souls": 0, "nukes": 0}
        self.state = "stopped"     # stopped / waiting / casting / shaking / biting / reeling / cooldown
        self.focus_on_start = False
        self.empty_casts = 0         # casts in a row that no reel came from
        self._check_rod = True       # look at the hotbar before the next cast
        self._view = None            # the camera's view just before the last cast
        self._home = None            # ... before the last cast that a reel came from
        # Pinion's Aria's falling notes; looked for only while reeling.
        self.notes = aria.NoteTracker() if aria else None
        self._notes_on = False
        # Black Fairy's minigame during the reel.
        self.soul = blackfairy.SoulJudgement() if blackfairy else None
        self._guitar_wait = 0
        self._soul_on = False                        # look for the knife while reading the reel?
        self._soul_shot: tuple | None = None         # (time, kind, rect, picture) for it
        self._soul_look: Future | None = None        # search for the knife under way
        self._soul_pool: ThreadPoolExecutor | None = None
        self._soul_click: threading.Thread | None = None
        self._soul_cancel = False
        self._soul_last = 0.0                        # time of the last call of soul_judgement
        self._shake_seen: list[tuple[int, int, int]] = []   # buttons found in the last look
        self._shake_found = False    # navigation mode: has a button ever been seen?
        # The Lullaby rod: its metronome's place, and the looks in a row it has been still.
        self.dial: lullaby.Dial | None = None
        self.metronome = lullaby.Metronome()
        self._dial_last: lullaby.Dial | None = None
        self._dial_count = 0

    # ----- hotkeys -----------------------------------------------------------------
    def toggle(self) -> None:
        if self.running.is_set():
            self.stop()
        else:
            self.start()

    def start(self) -> None:
        if self.running.is_set():
            return
        if self.focus_on_start:
            hwnd = winput.find_roblox_window()
            if hwnd:
                winput.focus(hwnd)
        self.empty_casts = 0
        self._check_rod = True
        self._shake_found = False
        self._view = self._home = None    # the player may have moved the camera
        self.running.set()
        log("RUNNING (press %s to pause, %s to stop)"
            % (self.cfg.toggle_key.upper(), self.cfg.quit_key.upper()))
        _beep(900)

    def stop(self) -> None:
        was = self.running.is_set()
        self.running.clear()
        self.release()
        self.state = "stopped"
        if was:
            log("PAUSED  (press %s to resume)" % self.cfg.toggle_key.upper())
            _beep(500)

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
        self._soul_cancel = True
        if self._soul_click is not None:             # lets go of the right button by itself
            self._soul_click.join(1.0)
            self._soul_click = None

    def _read_with_notes(self, region):
        """Pinion's Aria: the reel and the notes falling onto it, from one grab."""
        t = time.perf_counter()
        area = self.notes.area(region, self.client)
        img = self.grabber.grab(self.abs_rect(area))
        x, y = region[0] - area[0], region[1] - area[1]
        strip = img[y:y + region[3], x:x + region[2]].copy()
        self.last_capture = strip
        st = STYLE_READERS["aria"](strip)
        if st is None:
            return None
        before = self.notes.resonance
        st = self.notes.update(st, img, area, region, self.client[3], t)
        if self.notes.resonance and not before:
            log("  resonance: the fish follows the bar now")
        return st

    # Every screen grab waits for the display (10-20 ms, whatever its size), so while Black Fairy
    # is reeled one grab covers both the reel and the knife, and finding the knife (~15 ms) and
    # timing the click happen beside the loop: the bar must be steered on every frame.
    def _grab_with_knife(self, region) -> np.ndarray:
        """The reel's strip, keeping the knife's part of the same grab for soul_judgement()."""
        soul, now = self.soul, time.perf_counter()
        kind = rect = None
        if self._soul_look is not None:
            pass                                     # still searching the last one
        elif soul.place is not None:
            kind, rect = "track", soul.place
        elif soul.wants_look(now):
            # In a wide, low window the knife may reach a little into the reel's strip.
            kind, rect = "look", soul.search_rect(
                self.client[2], self.client[3], region[2] / blackfairy.STRIP_TRACKS,
                region[1] + region[3] // 3)
        self._soul_shot = None
        if rect is None:
            return self.grabber.grab(self.abs_rect(region))
        x0, y0 = min(region[0], rect[0]), min(region[1], rect[1])
        x1 = max(region[0] + region[2], rect[0] + rect[2])
        y1 = max(region[1] + region[3], rect[1] + rect[3])
        img = self.grabber.grab(self.abs_rect((x0, y0, x1 - x0, y1 - y0)))

        def part(r):
            return img[r[1] - y0:r[1] - y0 + r[3], r[0] - x0:r[0] - x0 + r[2]].copy()
        self._soul_shot = (now, kind, rect, part(rect))
        return part(region)

    def soul_judgement(self) -> bool:
        """Black Fairy: watch for the knife and right click with the line on its hole. Called once
        per reel frame, after the bar has been steered. True if a click is on its way."""
        soul, shot = self.soul, self._soul_shot
        self._soul_shot = None
        now = time.perf_counter()
        frame_s = min(0.04, max(now - self._soul_last, 1.0 / max(self.cfg.reel_fps, 1)))
        self._soul_last = now
        if self._soul_look is not None:
            if self._soul_look.done():
                look, self._soul_look = self._soul_look, None
                look.result()                        # show what went wrong, if anything did
            return False
        if shot is None:
            return False
        t, kind, rect, img = shot
        if kind == "look":
            if self._soul_pool is None:
                self._soul_pool = ThreadPoolExecutor(1, "knife")
            self._soul_look = self._soul_pool.submit(
                soul.look, img, rect, self.cfg.reel_region[2] / blackfairy.STRIP_TRACKS, t)
            return False
        when = soul.update(img, t)
        if soul.report is not None:
            log("  soul judgement: %s" % soul.report)
            soul.report = None
        # Another look first if there is time for it: the aim gets better.
        if when is None or when - time.perf_counter() > frame_s + 0.004:
            return False
        when = max(when, time.perf_counter())
        soul.fired(when)
        self.stats["souls"] += 1
        self._soul_cancel = False
        self._soul_click = threading.Thread(target=self._right_click_at, args=(when,), daemon=True)
        self._soul_click.start()
        return True

    def _right_click_at(self, when: float) -> None:
        time.sleep(max(0.0, when - time.perf_counter()))
        if self._soul_cancel:
            return
        winput.right_down()
        try:
            time.sleep(RIGHT_HOLD_S)
        finally:
            winput.right_up()

    def _soul_start(self) -> None:
        """A new reel begins."""
        if self._soul_look is not None:
            self._soul_look.exception()              # wait for the last search (~15 ms)
            self._soul_look = None
        self._soul_shot = None
        self.soul.reset()
        self._soul_on = True

    def abs_rect(self, region) -> tuple[int, int, int, int]:
        x, y, w, h = region
        return (self.client[0] + x, self.client[1] + y, w, h)

    def read_reel(self):
        cfg = self.cfg
        self.reel_clear = False
        # Marker boxes come from auto-detect; after a manual calibration they may be stale.
        reader = STYLE_READERS.get(getattr(cfg, "reel_style", ""))
        if cfg.auto_detect and reader is not None:
            self.ui_present = None
            if self._soul_on and cfg.reel_style == "blackfairy":
                img = self._grab_with_knife(cfg.reel_region)
            elif self._notes_on and cfg.reel_style == "aria":
                return self._read_with_notes(cfg.reel_region)
            else:
                img = self.grabber.grab(self.abs_rect(cfg.reel_region))
            self.last_capture = img
            return reader(img)
        markers = getattr(cfg, "reel_markers", None) if cfg.auto_detect else None
        if not markers:
            self.ui_present = None
            img = self.grabber.grab(self.abs_rect(cfg.reel_region))
            self.last_capture = img
            return vision.analyze_reel(img, cfg)
        # One grab covering the strip and both end markers, then crop the three out of it.
        rect, strip, left, right = self._reel_layout(cfg.reel_region, markers)
        img = self.grabber.grab(self.abs_rect(rect))
        self.last_capture = img
        ui = self.marker_watch.update(img[left], img[right])
        self.ui_present = ui
        st = vision.analyze_reel(img[strip], cfg, ui_present=ui)
        self.reel_clear = not ui and vision.reel_in_view(img[strip], st, cfg)
        return st

    def _reel_layout(self, region, markers):
        """(rect, strip, left, right): the client-relative [x, y, w, h] rect covering reel_region
        and both marker boxes (see vision.marker_boxes), and the slices of a capture of that rect
        holding the strip and each marker box. Cached until the region or markers change."""
        key = (tuple(region), tuple(markers))
        cache = self._reel_layout_cache
        if cache is not None and cache[0] == key:
            return cache[1]
        boxes = [tuple(int(v) for v in region), *vision.marker_boxes(markers)]
        x0 = min(b[0] for b in boxes)
        y0 = min(b[1] for b in boxes)
        x1 = max(b[0] + b[2] for b in boxes)
        y1 = max(b[1] + b[3] for b in boxes)
        sl = [(slice(y - y0, y - y0 + h), slice(x - x0, x - x0 + w)) for x, y, w, h in boxes]
        layout = ((x0, y0, x1 - x0, y1 - y0), *sl)
        self._reel_layout_cache = (key, layout)
        return layout

    def reel_visible(self, frame=None) -> bool:
        """frame: an optional capture of the whole client area, reused to save a grab."""
        if self.cfg.lullaby or self.cfg.lullaby_stall:
            return self.find_dial(frame)
        if self.cfg.auto_detect:
            return self.auto_find_reel(frame)
        st = self.read_reel()
        return st is not None and st.bar_left is not None

    def auto_find_reel(self, frame=None) -> bool:
        """Look for the reel UI in the bottom of the window; once it has settled in one place
        (it slides in from the bottom), point the config at it."""
        cl, ct, cw, ch = self.client
        y_off = int(ch * autodetect.SEARCH_FROM)
        if frame is not None:
            img = frame[y_off:]
        else:
            img = self.grabber.grab((cl, ct + y_off, cw, ch - y_off))
        cfg = self.cfg
        found = autodetect.detect_reel_ui(img, y0=0, fish_hint=cfg.fish_color,
                                          fish_tol=cfg.fish_tol, bright_min=cfg.bar_min_bright)
        if found is None and cfg.reel_markers:
            # The markers can blend into red-brown ground: look where the reel was last time.
            known = list(cfg.reel_markers)
            known[4] -= y_off
            known[5] -= y_off
            region = None
            if cfg.reel_region and len(cfg.reel_region) == 4:
                region = list(cfg.reel_region)
                region[1] -= y_off
            found = autodetect.detect_reel_at(img, known, fish_hint=cfg.fish_color,
                                              fish_tol=cfg.fish_tol,
                                              bright_min=cfg.bar_min_bright, region=region)
        if found is None:
            # Rods with their own reel UI: Pinion's Aria, Halibut Harpoon, Black Fairy.
            found = autodetect.detect_aria_ui(img) or autodetect.detect_halibut_ui(img)
            # The last one takes ~15 ms: only now and then, until it has seen something.
            self._guitar_wait -= 1
            if found is None and self._guitar_wait <= 0:
                found = autodetect.detect_blackfairy_ui(img)
                self._guitar_wait = 0 if found or cfg.reel_style == "blackfairy" else 3
        geom = self.finder.update(found)
        if geom is None:
            return False
        self.finder.reset()
        geom.region[1] += y_off
        markers = getattr(geom, "markers", None)
        if markers:
            markers = list(markers)
            markers[4] += y_off
            markers[5] += y_off
            geom.markers = markers
        self.marker_watch.reset()        # learn the markers' shapes again at the new place
        if autodetect.apply(self.cfg, geom):
            log("found reel bar at %s (bar %s, fish %s)"
                % (geom.region, geom.bar_color, geom.fish_color))
            try:
                self.cfg.save()          # so calibrate.py --test can reuse it
            except OSError:
                pass
        return True

    # ----- the Lullaby rod -----------------------------------------------------------
    def find_dial(self, frame=None) -> bool:
        """Look for the metronome; True once it has settled in one place."""
        if frame is None:
            frame = self.grabber.grab(self.client)
        found, last = lullaby.find(frame), self._dial_last
        self._dial_last = found
        if found is None:
            self._dial_count = 0
            return False
        still = last is not None and abs(found.cy - last.cy) <= 4 and abs(found.r - last.r) <= 5
        self._dial_count = self._dial_count + 1 if still else 1
        if self._dial_count < DIAL_STILL_LOOKS:
            return False
        self.dial = found
        return True

    def _read_dial(self):
        return lullaby.sample(self.grabber.grab(self.abs_rect(lullaby.rect(self.dial))), self.dial)

    def _read_dial_and_reel(self):
        """Stalling: the dial's colours and the reel under it, from one grab."""
        a, b = lullaby.rect(self.dial), lullaby.reel_rect(self.dial)
        x, y = min(a[0], b[0]), min(a[1], b[1])
        w = max(a[0] + a[2], b[0] + b[2]) - x
        h = max(a[1] + a[3], b[1] + b[3]) - y
        img = self.grabber.grab(self.abs_rect((x, y, w, h)))

        def part(r):
            return img[r[1] - y:r[1] - y + r[3], r[0] - x:r[0] - x + r[2]]
        return lullaby.sample(part(a), self.dial), lullaby.read_reel(part(b), self.dial)

    def _beat(self, want: bool) -> None:
        """A press on the beat. It hits the metronome; the mouse then stays down if want."""
        if self.holding:
            self.hold(False)
            time.sleep(REPRESS_S)
        self.hold(True)
        if not want:
            time.sleep(0.03)
            self.hold(False)

    def reel_lullaby(self) -> None:
        """A reel with the Lullaby rod: click when the needle reaches a coloured part.

        Without stalling the bar and the fish are left alone. With it, the bar stays off the fish
        so the reel goes on and on, and covers it only while the catch bar is low. Every press of
        the mouse counts for the metronome, so it is only ever pressed on a beat; letting go is
        free."""
        cfg = self.cfg
        # The star skin's reel is drawn differently and isn't read yet: only its beat is hit.
        stall = cfg.lullaby_stall and not self.dial.skin
        if cfg.lullaby_stall and not stall:
            log("can't stall with this Lullaby skin yet: only hitting the metronome")
        self.metronome.reset()
        steer = lullaby.Staller(cfg.stall_start, cfg.stall_stop)
        frame_s = 1.0 / max(cfg.reel_fps, 1)
        start = seen = last_dbg = told = time.perf_counter()
        peak = 0.0
        warned = False
        limit = STALL_TIMEOUT_S if stall else cfg.reel_timeout_s
        clicks = 0
        log("reeling: hitting the metronome" + (", and stalling" if stall else ""))
        cl, ct, cw, ch = self.client
        winput.move_to(cl + cw // 2, ct + ch // 2)
        try:
            while True:
                self.check()
                t = time.perf_counter()
                if t - start > limit:
                    log("reel timeout")
                    break
                if stall:
                    colours, reel = self._read_dial_and_reel()
                else:
                    colours = self._read_dial()
                if lullaby.showing(colours):
                    seen = t
                    beat = self.metronome.update(colours, t)
                    if stall:
                        was = steer.catching
                        want = steer.update(reel, t)
                        peak = max(peak, steer.progress or 0.0)
                        if steer.catching != was:
                            log("  catch bar %s: %s" % (_pc(steer.progress), "reeling the fish in"
                                                        if steer.catching else "off the fish"))
                        if steer.stuck and not warned:
                            warned = True
                            log("  the bar (%s of the track) covers the fish even at the end: "
                                "can't keep off it" % _pc(steer.width))
                        if beat and steer.skip:
                            beat = False              # leave it: a hit would fill the bar more
                        if beat:
                            self._beat(want)
                        elif not want:
                            self.hold(False)
                        if t - told >= 2.0:           # for "Send log": what stalling sees
                            told = t
                            log("  stalling: catch bar %s, bar %s..%s, fish %s%s" % (
                                _pc(steer.progress), _pc(reel.bar_left), _pc(reel.bar_right),
                                _pc(reel.fish_x), ", leaving beats out" if steer.skip else ""))
                        if cfg.debug and t - last_dbg > 0.25:
                            last_dbg = t
                            log("  fish=%s bar=%s..%s progress=%s hold=%s" % (
                                _pc(reel.fish_x), _pc(reel.bar_left), _pc(reel.bar_right),
                                _pc(reel.progress), self.holding))
                    elif beat:
                        winput.click()
                    if beat:
                        clicks += 1
                        if cfg.debug:
                            log("  metronome click (%d parts lit)" % self.metronome.lit)
                else:
                    self.hold(False)
                    if t - seen > DIAL_GONE_S:
                        break
                spare = frame_s - (time.perf_counter() - t)
                if spare > 0:
                    time.sleep(spare)
        finally:
            self.release()
        if stall:
            log("  catch bar was at most %s before the end, last %s" % (_pc(peak),
                                                                     _pc(steer.progress)))
        self.stats["reels"] += 1
        log("reel done in %.1fs (%d metronome clicks) | casts=%d reels=%d no-bite=%d"
            % (time.perf_counter() - start, clicks, self.stats["casts"], self.stats["reels"],
               self.stats["no_bite"]))

    # ----- the rod and casts that catch nothing -------------------------------------
    def equip_rod(self) -> None:
        """Press the rod's hotbar key if nothing in the hotbar is held.

        The key also puts a held rod away, so if no outline shows up after it, it is pressed
        again: a misread picture then leaves things as they were."""
        if (not self.cfg.rod_key or self.client[3] < rod.MIN_HEIGHT
                or rod.equipped(self.grabber.grab(self.client)) is not False):
            return
        log("the rod doesn't look equipped, pressing %s" % self.cfg.rod_key)
        for again in (False, True):
            self.check()
            winput.press_key(self.cfg.rod_key)
            self.sleep(EQUIP_WAIT_S)
            if again:
                log("  still can't see it: pressed %s again to undo that" % self.cfg.rod_key)
            elif rod.equipped(self.grabber.grab(self.client)):
                log("  rod equipped")
                return

    def empty_cast(self) -> None:
        """Count a cast that no reel came from; after too many in a row, save what is on screen
        and pause, rather than cast at nothing for hours."""
        self.empty_casts += 1
        self._check_rod = True
        limit = self.cfg.max_empty_casts
        if not limit or self.empty_casts < limit:
            return
        log("%d casts in a row caught nothing, pausing. Look at the game, then press %s."
            % (self.empty_casts, self.cfg.toggle_key.upper()))
        try:
            saved = reelshots.save_stall(paths.DATA_DIR / "stalls",
                                         self.grabber.grab(self.client))
        except Exception:  # noqa: BLE001 - a failed picture must not stop the pause
            saved = None
        if saved:
            log("  saved a screenshot: stalls/%s" % saved.name)
        self.stop()

    # ----- the nuke -----------------------------------------------------------------
    def handle_nuke(self, frame=None) -> bool:
        """If the "Balance The Nuke!" gauge is up, balance it with Q and E, then turn the camera
        back to where it was. True if there was one. frame: a capture of the client area."""
        if not (self.cfg.nuke_minigame and self.client[2] and self.client[3]):
            return False
        if frame is None:
            frame = self.grabber.grab(self.client)
        gauge = nuke.find(frame)
        if gauge is None:
            return False
        self.release()
        before, self.state = self.state, "balancing the nuke"
        log("nuke! balancing it with Q and E")
        self.balance_nuke(gauge)
        self.stats["nukes"] += 1
        self.sleep(NUKE_SETTLE_S)
        self.turn_camera_back()
        self._check_rod = True       # the rod may have been put away for the nuke
        self.state = before
        return True

    def balance_nuke(self, gauge) -> None:
        balancer = nuke.Balancer()
        held = None
        start = seen = time.perf_counter()
        told = 0.0
        try:
            while (t := time.perf_counter()) - start < NUKE_TIMEOUT_S:
                self.check()
                frame = self.grabber.grab(self.client)
                if nuke.showing(frame, gauge):
                    seen = t
                elif t - seen > NUKE_GONE_S:
                    break
                angle = nuke.needle(frame, gauge) if seen == t else None
                key = None if angle is None else balancer.update(angle, t)
                if key != held:
                    if held:
                        winput.key_up(held)
                    held = key
                    if key:
                        winput.key_down(key)
                if self.cfg.debug or t - told >= 1.0:     # in the log for "Send log"
                    told = t
                    log("  nuke needle=%s key=%s" % (_f(angle), key or "-"))
                time.sleep(NUKE_LOOK_S)
        finally:
            if held:
                winput.key_up(held)
        log("  the nuke minigame is over (%.1fs)" % (time.perf_counter() - start))

    def turn_camera_back(self) -> None:
        """Drag with the right button until the view is the one the last good cast was made from."""
        if self._home is None:
            return
        cl, ct, cw, ch = self.client

        def look():
            self.check()
            return camera.signature(self.grabber.grab(self.client))

        def turn(steps: int) -> None:
            winput.right_down()
            try:
                for _ in range(abs(steps)):
                    self.check()
                    winput.move_by(camera.STEP_PX if steps > 0 else -camera.STEP_PX, 0)
                    time.sleep(0.01)
            finally:
                winput.right_up()
            self.sleep(TURN_SETTLE_S)

        winput.move_to(cl + cw // 2, ct + ch // 2)
        matched, score = camera.turn_back(self._home, look, turn)
        if matched:
            log("  camera is facing the water again (%.2f)" % score)
        else:
            log("  couldn't find the old camera view (best %.2f): check which way it faces" % score)

    # ----- one fishing cycle --------------------------------------------------------
    def cycle(self) -> None:
        self.state = "casting"
        if self.cfg.nuke_minigame and self.client[2] and self.client[3]:
            frame = self.grabber.grab(self.client)
            if self.handle_nuke(frame):
                return
            self._view = camera.signature(frame)
        if self._check_rod:
            self._check_rod = False
            self.equip_rod()
        if not self.already_shaking():
            self.cast()
        if self.cfg.skip_shake:
            self.state = "biting"
            log("instant-catch rod: not looking for shake, waiting for the reel")
        else:
            self.state = "shaking"
        bit = self.shake()
        if bit is None:              # a nuke came up instead: cast afresh
            return
        if bit:
            self._home = self._view
            self.empty_casts = 0
            self.state = "reeling"
            self.reel()
            self.state = "cooldown"
            while (waited := self.cooldown()) is not None:
                if waited < SAME_REEL_S:
                    log("the reel is still going, carrying on")
                    self.stats["reels"] -= 1         # one reel, not two
                else:
                    log("another reel started by itself")
                self.state = "reeling"
                self.reel()
                self.state = "cooldown"
        else:
            self.stats["no_bite"] += 1
            log("no reel within %.0fs, recasting" % self.reel_wait_s())
            # A cast that never bit: click once to reel the line back in.
            self.sleep(0.3)
            winput.click()
            self.sleep(1.0)
            self.empty_cast()

    def cooldown(self) -> float | None:
        """Wait post_catch_delay_s, watching the reel's place. If a reel is on screen there, return
        how long it took to show (reel it, don't cast); None once the wait is over.

        An effect over the bar and a marker ("FROZEN!") looks like the end of the reel for a
        moment, and some catches start a second reel about a second later without a cast."""
        start = time.perf_counter()
        seen = 0
        while (waited := time.perf_counter() - start) < self.cfg.post_catch_delay_s:
            if self.handle_nuke():
                return None
            seen = seen + 1 if self.reel_at_known_place() else 0
            if seen >= REEL_BACK_LOOKS:
                return waited
            self.sleep(min(0.05, max(0.0, self.cfg.post_catch_delay_s - waited)))
        return None

    def reel_at_known_place(self) -> bool:
        """Is a reel plainly on screen where the last one was, even with its bar dimmed (which
        auto-detect does not see)? Needs the end markers, a bar and a full-height fish line."""
        cfg = self.cfg
        if cfg.lullaby or cfg.lullaby_stall:
            return self.dial is not None and lullaby.showing(self._read_dial())
        if not (cfg.auto_detect and cfg.reel_region):
            return False
        if cfg.reel_style in STYLE_READERS:
            st = self.read_reel()                    # its own UI has no end markers
            return st is not None and st.fish_x is not None
        if not cfg.reel_markers:
            return False
        rect, strip, left, right = self._reel_layout(cfg.reel_region, cfg.reel_markers)
        img = self.grabber.grab(self.abs_rect(rect))
        if not self.marker_watch.update(img[left], img[right]):
            return False
        st = vision.analyze_reel(img[strip], cfg, ui_present=True)
        return vision.reel_in_view(img[strip], st, cfg)

    def already_shaking(self) -> bool:
        """True if SHAKE buttons are already up, e.g. because a mouse hold at the end of the last
        reel cast the line. Casting again would hold the mouse over the shake phase and waste it."""
        if self.cfg.skip_shake or self.cfg.shake_mode != "click" or not (self.client[2] and self.client[3]):
            return False
        if not shake.find_shake_buttons(self.grabber.grab(self.client)):
            return False
        log("shake buttons already up, not casting again")
        return True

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
        if not self.cfg.skip_shake:    # an instant rod's reel is up at once: watch right away
            self.sleep(self.cfg.after_cast_delay_s)

    def reel_wait_s(self) -> float:
        """How long after a cast to wait for the reel before casting again."""
        return self.cfg.instant_timeout_s if self.cfg.skip_shake else self.cfg.shake_timeout_s

    def shake(self) -> bool | None:
        """Clear shake prompts until the reel minigame appears. True if it did, None if the nuke
        minigame came up (and was played).
        With cfg.skip_shake, only wait for the reel: nothing is clicked or pressed."""
        cfg = self.cfg
        nav = cfg.shake_mode == "navigation" and not cfg.skip_shake
        self.finder.reset()
        self._dial_last, self._dial_count = None, 0
        clicked: list[tuple[int, int, int, float]] = []   # recent clicks: x, y, r, time
        self._shake_seen = []
        known = 0                    # looks in a row with a reel at the last one's place
        if nav:
            winput.press_key(cfg.nav_key)
            self.sleep(0.05)
        try:
            began = time.perf_counter()
            deadline = began + self.reel_wait_s()
            while time.perf_counter() < deadline:
                self.check()
                frame = self.grabber.grab(self.client)
                if self.handle_nuke(frame):
                    return None
                if self.reel_visible(frame):
                    return True
                known = known + 1 if self.reel_at_known_place() else 0
                if known >= REEL_BACK_LOOKS:
                    return True
                if nav:
                    if self.nav_should_press(frame, time.perf_counter() - began):
                        winput.press_key("enter")
                elif not cfg.skip_shake and not ((cfg.lullaby or cfg.lullaby_stall) and self._dial_count):
                    # (Lullaby's moon, sliding in, must not be clicked as a button.)
                    pending = self.click_shake(frame, clicked)
                    for _ in range(QUICK_LOOKS):
                        if not pending:
                            break
                        self.sleep(QUICK_LOOK_S)
                        pending = self.click_shake(self.grabber.grab(self.client), clicked)
                clicking = not (nav or cfg.skip_shake)
                self.sleep(min(cfg.shake_interval_s, CLICK_LOOK_S) if clicking
                           else cfg.shake_interval_s)
            return False
        finally:
            if nav:
                winput.press_key(cfg.nav_key)   # turn UI navigation back off

    def nav_should_press(self, frame, waited: float) -> bool:
        """Navigation mode: press Enter now? waited: seconds since shaking began."""
        if shake.cv2 is None:
            return True
        if self.cfg.shake_region:
            x, y, w, h = self.cfg.shake_region
            frame = frame[y:y + h, x:x + w]
        if shake.find_shake_buttons(frame):
            self._shake_found = True
            return True
        return not self._shake_found and waited >= NAV_BLIND_S

    def click_shake(self, frame, clicked: list) -> bool:
        """Click the best SHAKE button in frame (a capture of the client area), if any.

        A click anywhere but a live button cancels the cast, so a spot that was just clicked is
        left alone for shake_click_cooldown_s (the game may not have moved the button yet).
        True if there is a button that was not clicked because it may still be moving."""
        cfg = self.cfg
        ox, oy = 0, 0
        if cfg.shake_region:
            x, y, w, h = cfg.shake_region
            frame, ox, oy = frame[y:y + h, x:x + w], x, y
        now = time.perf_counter()
        clicked[:] = [c for c in clicked if now - c[3] < cfg.shake_click_cooldown_s]
        found = shake.find_shake_buttons(frame)
        seen, self._shake_seen = self._shake_seen, found
        pending = False
        for bx, by, r in found:
            new = not any((bx + ox - cx) ** 2 + (by + oy - cy) ** 2 < max(r, cr) ** 2
                          for cx, cy, cr, _ in clicked)
            # A new button flies in from the last one, growing as it comes; a click on it then
            # lands where it was a moment ago. Click only a button that has stopped: same place
            # and size as in the previous look.
            if not any(abs(bx - sx) <= 0.15 * r and abs(by - sy) <= 0.15 * r
                       and abs(r - sr) <= 0.1 * r for sx, sy, sr in seen):
                pending = pending or new
                continue
            if not new:
                continue
            bx, by = bx + ox, by + oy
            cl, ct = self.client[:2]
            winput.click(cl + bx, ct + by)
            clicked.append((bx, by, r, now))
            self.stats["shakes"] += 1
            if cfg.debug:
                log("  shake at %d,%d" % (bx, by))
            return False
        return pending

    def _read_shaken(self):
        """Black Fairy: the bar while a hit or an effect hides the rest of the reel, or None."""
        c = self.ctrl
        if self.cfg.reel_style != "blackfairy" or self.last_capture is None or c.bar_w is None:
            return None
        fish = None if c.fish is None else c.fish * blackfairy.TRACK_W
        return blackfairy.analyze_shaken(self.last_capture, c.bar_w * blackfairy.TRACK_W, fish)

    def reel(self) -> None:
        cfg = self.cfg
        if cfg.lullaby or cfg.lullaby_stall:
            self.reel_lullaby()
            return
        self.ctrl.reset()
        frame_s = 1.0 / max(cfg.reel_fps, 1)
        start = last_dbg = time.perf_counter()
        lost = frames = in_bar = 0
        lost_since: float | None = None
        fish_seen = start
        self.recorder.reset()
        self.last_capture = None
        if self.soul:
            self._soul_start()
        if self.notes:
            self.notes.reset()
            self._notes_on = True
        stunned_until = 0.0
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
                    st = self._read_shaken()         # Black Fairy only
                self.recorder.add(t, self.last_capture)
                if frames and self.recorder.wants_screen(frames, in_bar):
                    self._grab_screen()
                # The end markers were seen in this reel and are gone now: the reel UI has slid
                # away even if something on the strip still looks like a bar. In full screen the
                # "You just caught ..." text and the caught fish's model sit right on the strip
                # and kept the reel (and the mouse held down) going for up to 8 s after a catch.
                # But the markers can also just be hard to see (a rod recolours them, an effect
                # covers them): with the fish line and the bar plainly there the reel goes on.
                ui_gone = (self.ui_present is False and self.marker_watch.shapes is not None
                           and not self.reel_clear)
                if st is None or ui_gone:
                    lost += 1
                    if lost_since is None:
                        lost_since = t
                    if lost >= cfg.reel_lost_frames:
                        # The bar can't be read, but if the track's end markers are still on
                        # screen the reel isn't over: wait a little before giving up.
                        hidden = t < stunned_until and t - lost_since < SOUL_HIDE_S
                        if not (hidden or self.ui_present
                                and t - lost_since < cfg.reel_lost_ui_s):
                            break
                self.ctrl.doubt = t < stunned_until
                if st is None:
                    blind = t - lost_since
                    there = self.ui_present or cfg.reel_style == "blackfairy"
                    self.hold(there and blind < EFFECT_COAST_S and self.ctrl.coast(t))
                else:
                    if not ui_gone:      # a marker hidden for a moment (glow) is not the end
                        lost = 0
                        lost_since = None
                    frames += 1
                    want = self.ctrl.update(st, t)
                    if st.fish_x is not None or t < stunned_until or st.notes or st.follows:
                        fish_seen = t
                    elif t - fish_seen > NO_FISH_RELEASE_S:
                        want = False
                    self.hold(want)
                    if (st.fish_x is not None and st.bar_left is not None
                            and st.bar_left <= st.fish_x <= st.bar_right):
                        in_bar += 1
                    if cfg.debug and t - last_dbg > 0.25:
                        last_dbg = t
                        log("  fish=%s bar=%s..%s hold=%s%s" % (
                            _f(st.fish_x), _f(st.bar_left), _f(st.bar_right), self.holding,
                            "" if st.mark_x is None else " mark=%s" % _f(st.mark_x)))
                if (self.soul and st is not None and cfg.auto_detect
                        and cfg.reel_style == "blackfairy"):
                    if self.soul_judgement():
                        stunned_until = t + STUN_S
                spare = frame_s - (time.perf_counter() - t)
                if spare > 0:
                    time.sleep(spare)
        finally:
            self._soul_on = self._notes_on = False
            self.release()
        self.stats["reels"] += 1
        dur = time.perf_counter() - start
        pct = 100.0 * in_bar / frames if frames else 0.0
        bad = reelshots.is_bad(pct, frames)
        if bad:
            self.stats["bad_reels"] += 1
        # reels counts every reel, caught or not; bad = the fish was hardly ever in the bar
        # (most likely it got away, which resets the game's catch streak).
        log("reel done in %.1fs (fish in bar %.0f%% of %d frames) | casts=%d reels=%d bad=%d "
            "no-bite=%d" % (dur, pct, frames, self.stats["casts"], self.stats["reels"],
                            self.stats["bad_reels"], self.stats["no_bite"]))
        if bad:
            saved = self.recorder.save(paths.DATA_DIR / "bad_reels")
            if saved:
                log("  fish hardly in the bar: saved %s" % ", ".join(
                    "bad_reels/" + p.name for p in saved))
        self.recorder.reset()

    def _grab_screen(self) -> None:
        """One picture of the whole window for the bad-reel record (~30 ms, once a reel)."""
        try:
            self.recorder.screen = self.grabber.grab(self.client)
        except Exception:  # noqa: BLE001 - a failed picture must not stop the reel
            self.recorder.screen = np.zeros((1, 1, 3), np.uint8)

    # ----- main loop ----------------------------------------------------------------
    def run(self, quit_key_exits: bool = True) -> None:
        """Main loop; returns after quit(). With quit_key_exits=False (the GUI) the quit key
        is an emergency stop that pauses and releases the mouse but keeps the app open."""
        watcher = winput.HotkeyWatcher({
            self.cfg.toggle_key: self.toggle,
            self.cfg.quit_key: self.quit if quit_key_exits else self.stop})
        watcher.start()
        log("ready. Equip your rod, then press %s (or Start). %s %s."
            % (self.cfg.toggle_key.upper(), self.cfg.quit_key.upper(),
               "quits" if quit_key_exits else "stops"))
        waiting_msg = ""
        try:
            while not self.quitting.is_set():
                if not self.running.is_set():
                    self.state = "stopped"
                    waiting_msg = ""      # say again why we're waiting after the next start
                    time.sleep(0.05)
                    continue
                self.hwnd = winput.find_roblox_window()
                msg = ""
                if not self.hwnd:
                    msg = "Roblox window not found"
                elif self.cfg.require_focus and not winput.is_foreground(self.hwnd):
                    msg = "waiting for Roblox to be the active window"
                if msg:
                    self.state = "waiting"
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
                except Exception:  # noqa: BLE001 - keep the app alive, show what went wrong
                    import traceback
                    self.release()
                    log("ERROR, macro paused:\n" + traceback.format_exc().rstrip())
                    self.stop()
        except KeyboardInterrupt:
            pass
        finally:
            self.release()
            self.state = "stopped"    # quit() mid-cycle would otherwise leave e.g. "reeling"
            watcher.stop()
            log("stopped | casts=%d reels=%d bad=%d no-bite=%d"
                % (self.stats["casts"], self.stats["reels"], self.stats["bad_reels"],
                   self.stats["no_bite"]))


def _f(v) -> str:
    return "-" if v is None else "%.0f" % v


def _pc(v) -> str:
    return "-" if v is None else "%.0f%%" % (100 * v)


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
        print("auto_detect is off and there is no saved reel region: run  python calibrate.py  "
              "or set auto_detect to true in config.json.")
        return 1
    if cfg.shake_mode == "click" and shake.cv2 is None:
        print("Clicking shake buttons needs OpenCV:  pip install opencv-python-headless\n"
              "(or set shake_mode to 'navigation' in config.json).")
        return 1
    Macro(cfg).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
