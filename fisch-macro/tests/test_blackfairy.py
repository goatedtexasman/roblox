"""Black Fairy: the guitar reel UI and the Soul Judgement timing.

tests/data/blackfairy_*.png: x 310.., y 480.. of a 1280x720 recording (2026-12-26). The knife is
drawn from blackfairy_art.py with a line painted on it. blackfairy_hits.png: seven real blades after
a click, one above the other (smoke over the first five).
"""
import os
import sys
import unittest

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import autodetect
import blackfairy as bf
import main
from config import Config
from reel import ReelController
from vision import ReelState

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load(name):
    data = np.fromfile(os.path.join(DATA, name), np.uint8)
    return cv2.cvtColor(cv2.imdecode(data, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


def screen(name, w=1280):
    """The picture back in its place on a window w wide."""
    img = np.full((720, 1280, 3), (150, 160, 200), np.uint8)
    pic = load("blackfairy_%s.png" % name)
    img[480:650, 310:950] = pic
    return img if w == 1280 else cv2.resize(img, (w, 720 * w // 1280))


class TestShaken(unittest.TestCase):
    """A Soul Judgement hit from a 1280x720 recording: the guitar shakes under a ring and smoke."""

    def test_reads_the_bar_the_normal_reader_loses(self):
        img = load("blackfairy_shaken.png")
        self.assertIsNone(bf.analyze(img))
        st = bf.analyze_shaken(img, 112, 118)
        self.assertAlmostEqual(st.bar_left, 54, delta=4)
        self.assertAlmostEqual(st.bar_right, 165, delta=4)

    def test_only_a_bar_of_the_known_width(self):
        self.assertIsNone(bf.analyze_shaken(load("blackfairy_shaken.png"), 160, 118))
        self.assertIsNone(bf.analyze_shaken(load("blackfairy_covered.png"), 112, 118))


class TestGuitar(unittest.TestCase):
    def read(self, name, w=1280):
        img = screen(name, w)
        region = bf.find_guitar(screen("in_bar", w))
        x, y, rw, rh = region
        return bf.analyze(img[y:y + rh, x:x + rw].copy())

    def test_found_at_other_window_sizes(self):
        for w in (1280, 1712, 1920, 2560):
            geom = autodetect.detect_blackfairy_ui(screen("in_bar", w))
            self.assertIsNotNone(geom, w)
            self.assertEqual((geom.style, geom.markers), ("blackfairy", []))
            self.assertAlmostEqual(geom.region[2] / w, 0.482, delta=0.012)

    def test_reads_fish_and_bar(self):
        for name, fish, left, right in (("in_bar", 161.5, 80, 183), ("right", 214.5, 150, 252),
                                        ("outside", 42, 45, 147)):
            for w in (1280, 1920):
                st = self.read(name, w)
                self.assertIsNotNone(st, name)
                self.assertAlmostEqual(st.fish_x, fish, delta=4, msg=name)
                self.assertAlmostEqual(st.bar_left, left, delta=6, msg=name)
                self.assertAlmostEqual(st.bar_right, right, delta=6, msg=name)

    def test_found_whatever_is_behind_it(self):
        """With white behind it the guitar was not found (1.0.14): its see-through rim counted."""
        solid = cv2.resize(bf.GUITAR, None, fx=2, fy=2) > 0
        for level in (0, 120, 255):
            img = screen("in_bar")
            pic = img[492:492 + solid.shape[0], 330:330 + solid.shape[1]]
            part = solid[:pic.shape[0]].copy()
            part[88:124, 52:558] = True              # the track with the bar
            x = 52 + 323 - 14                        # the dagger
            part[:, x:x + 28] = True
            back = np.full((720, 1280, 3), level, np.uint8)
            back[492:492 + part.shape[0], 330:330 + part.shape[1]][part] = pic[part]
            self.assertIsNotNone(autodetect.detect_blackfairy_ui(back), level)

    def test_gone(self):
        self.assertIsNone(self.read("gone"))
        self.assertIsNone(autodetect.detect_blackfairy_ui(screen("gone")))

    def test_not_on_other_screens(self):
        for name in ("halibut_plain.png", "aria_in_bar.png", "red_ground_reel.png"):
            pic = load(name)
            img = np.full((720, 1712, 3), 60, np.uint8)
            img[400:400 + pic.shape[0], 76:76 + pic.shape[1]] = pic
            self.assertIsNone(autodetect.detect_blackfairy_ui(img), name)
        self.assertIsNone(autodetect.detect_blackfairy_ui(np.zeros((700, 1712, 3), np.uint8)))
        self.assertIsNone(autodetect.detect_aria_ui(screen("in_bar")))
        self.assertIsNone(autodetect.detect_halibut_ui(screen("in_bar")))
        self.assertIsNone(autodetect.detect_reel_ui(screen("in_bar"), y0=0))


W, H, TRACK = 1712, 1408, 678
SPEED = 180.0                       # units / s, as in the video


def knife_screen(line, scale=1.0, back=(150, 140, 120)):
    """A window with the knife (the hole in the middle) and the line at that unit, or no knife."""
    img = np.full((H, W, 3), back, np.uint8)
    img[:, ::7] = 90
    if line is None:
        return img
    k = bf.KNIFE.copy()
    a = int(round(line))
    if 0 <= a < k.shape[1]:
        k[:, max(0, a - 4):a + 4] = np.where(k[:, max(0, a - 4):a + 4] > 0, 8, 0)
    s = TRACK / bf.KNIFE_TRACK_W * scale
    pic = cv2.resize(k, None, fx=s, fy=s)
    mask = cv2.resize(bf.KNIFE_MASK, None, fx=s, fy=s) > 0.5
    y, x = 800, int(round(W / 2 - bf.KNIFE_HOLE * s))
    part = img[y:y + pic.shape[0], x:x + pic.shape[1]]
    part[mask] = pic[mask][:, None].astype(np.uint8)
    return img


class TestSoulJudgement(unittest.TestCase):
    def attempt(self, soul, delay, start=200.0, speed=-SPEED, scale=1.0, fps=60, t0=0.0):
        """One knife from t0+0.1 on; the game acts `delay` s after what is seen. Returns where the
        line was hit (units from the hole), or None if nothing was clicked."""
        hit = None
        for i in range(int(2.6 * fps)):
            t = t0 + i / fps
            line = start + speed * (t - t0 - 0.1)
            if hit is not None and t > hit[0]:
                line = hit[1]
            up = t0 + 0.1 <= t <= (t0 + 1.9 if hit is None else hit[0] + 0.6)
            img = knife_screen(line if up else None, scale)
            if soul.place is None:
                if soul.wants_look(t):
                    rect = soul.search_rect(W, H, TRACK, 1130)
                    x, y, w, h = rect
                    soul.look(img[y:y + h, x:x + w].copy(), rect, TRACK, t)
                continue
            x, y, w, h = soul.place
            when = soul.update(img[y:y + h, x:x + w].copy(), t)
            if when is not None and hit is None and when - t <= 1 / fps:
                click = max(when, t)
                soul.fired(click)
                hit = (click + delay, start + speed * (click + delay - t0 - 0.1))
        return None if hit is None else hit[1] - bf.KNIFE_HOLE

    def test_hits_the_hole_from_either_end(self):
        for start, speed in ((215.0, -SPEED), (5.0, SPEED)):
            for scale in (0.88, 1.0, 1.12):
                off = self.attempt(bf.SoulJudgement(), bf.CLICK_LAG_S, start, speed, scale)
                self.assertIsNotNone(off)
                self.assertLess(abs(off), 5.5, (start, scale))     # hole: 6 units each way

    def test_learns_the_lag(self):
        soul = bf.SoulJudgement()
        offs = [self.attempt(soul, 0.11, t0=10.0 * n) for n in range(4)]
        self.assertGreater(abs(offs[0]), 8)
        self.assertLess(abs(offs[-1]), 3)
        self.assertAlmostEqual(soul.lag, 0.11, delta=0.02)

    def test_reads_the_stopped_line_through_smoke(self):
        pics = load("blackfairy_hits.png")[:, :, 0].astype(np.float32)
        got = [bf.stopped_line(p) for p in np.split(pics, 7)]
        for i, want in enumerate((123, 123, 123, 132, 132, 99)):
            if got[i] is not None:                 # not every frame can be read
                self.assertAlmostEqual(got[i], want, delta=5, msg=i)
        self.assertGreaterEqual(sum(g is not None for g in got[:6]), 5)
        self.assertIsNone(got[6])                  # the line has gone, the hole is no line

    def test_one_odd_click_changes_the_lag_a_little(self):
        soul = bf.SoulJudgement()
        soul.clicked, soul.after = (0.0, 180.0), [(i / 50, 169.0) for i in range(5)]
        soul._learn()
        self.assertAlmostEqual(soul.lag, bf.CLICK_LAG_S + bf.MAX_STEP_S)

    def test_no_knife_no_click(self):
        soul = bf.SoulJudgement()
        for i in range(20):
            rect = soul.search_rect(W, H, TRACK, 1130)
            x, y, w, h = rect
            self.assertFalse(soul.look(knife_screen(None)[y:y + h, x:x + w].copy(), rect, TRACK,
                                       i * 0.1))

    def test_standing_line_is_not_clicked(self):
        self.assertIsNone(self.attempt(bf.SoulJudgement(), 0.045, start=150.0, speed=0.0))


class TestHitHidesTheReel(unittest.TestCase):
    """A hit shakes the reel and covers it: for a moment nothing can be read."""

    def strays(self, blind_s, accel, fish=0.5, width=0.25):
        ctrl = ReelController(Config())
        x, v, dt, worst = 0.5, 0.0, 1 / 50, 0.0
        on_the_way = [False] * 3
        for i in range(200):
            t = i * dt
            if 2.0 <= t < 2.0 + blind_s:
                hold = ctrl.coast(t)
            else:
                hold = ctrl.update(ReelState(width=1000, fish_x=1000 * fish,
                                             bar_left=1000 * (x - width / 2),
                                             bar_right=1000 * (x + width / 2)), t)
            on_the_way.append(hold)
            v += (accel if on_the_way.pop(0) else -accel) * dt
            x += v * dt
            if t >= 2.0:
                worst = max(worst, abs(x - fish))
        return worst

    def test_bar_stays_on_the_fish(self):
        for accel in (1.3, 1.8, 2.3):
            for fish in (0.3, 0.5, 0.7):
                self.assertLess(self.strays(0.4, accel, fish), 0.125, (accel, fish))

    def test_coast_without_a_reel_lets_go(self):
        self.assertFalse(ReelController(Config()).coast(1.0))

    def test_misread_bar_end_and_hidden_fish(self):
        ctrl = ReelController(Config())
        for i in range(10):
            ctrl.update(ReelState(width=1000, fish_x=300 + 10 * i, bar_left=300, bar_right=600), i / 50)
        self.assertGreater(ctrl.v_fish, 0.1)
        ctrl.doubt = True
        ctrl.update(ReelState(width=1000, fish_x=None, bar_left=300, bar_right=480), 0.2)
        self.assertAlmostEqual(ctrl.bar, 0.45, places=3)
        self.assertAlmostEqual(ctrl.bar_w, 0.3, places=3)
        self.assertEqual(ctrl.v_fish, 0.0)


class TestMacroClicks(unittest.TestCase):
    """main.Macro presses the right button once per knife and lets it go again."""

    def test_clicks_and_releases(self):
        import time
        m = main.Macro(Config(auto_detect=True, reel_style="blackfairy",
                              reel_region=[430, 1130, int(TRACK * bf.STRIP_TRACKS), 260]))
        m.client = (0, 0, W, H)
        events = []
        orig = {n: getattr(main.winput, n) for n in ("right_down", "right_up", "mouse_up")}
        main.winput.right_down = lambda: events.append(("down", time.perf_counter()))
        main.winput.right_up = lambda: events.append(("up", time.perf_counter()))
        main.winput.mouse_up = lambda: None
        try:
            t0 = time.perf_counter()
            pos = lambda: 215.0 - SPEED * (time.perf_counter() - t0)

            def grab(r):
                line = pos() if not events else 127.0
                return knife_screen(line)[r[1]:r[1] + r[3], r[0]:r[0] + r[2]].copy()
            m.grabber.grab = grab
            m._soul_start()
            while time.perf_counter() - t0 < 1.2:
                m.read_reel()
                m.soul_judgement()
                time.sleep(0.002)
            m.release()
        finally:
            for n, f in orig.items():
                setattr(main.winput, n, f)
        self.assertEqual([e[0] for e in events], ["down", "up"])
        self.assertEqual(m.stats["souls"], 1)
        self.assertGreater(events[1][1] - events[0][1], 0.03)
        at = 215.0 - SPEED * (events[0][1] + bf.CLICK_LAG_S - t0)
        self.assertLess(abs(at - bf.KNIFE_HOLE), 9)


if __name__ == "__main__":
    unittest.main()
