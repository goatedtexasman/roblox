"""Pinion's Aria: falling notes, Resonance, and steering between the notes and the fish.

tests/data/aria_resonance.png, aria_star.png: x 480.., y 1060.. of a 1712x1408 recording
(2026-12-26); the strip starts at (30, 127) in them. aria_note.png: one note.
"""
import os
import random
import sys
import unittest
from dataclasses import replace

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import aria
import main
import vision
from config import Config
from reel import ReelController
from vision import ReelState

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
REGION = [510, 1187, 692, 28]
CLIENT = (0, 0, 1712, 1408)
LAND = 1187 + 0.041 * 692


def load(name):
    data = np.fromfile(os.path.join(DATA, name), np.uint8)
    return cv2.cvtColor(cv2.imdecode(data, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


NOTE = load("aria_note.png")
RESONANCE = load("aria_resonance.png")
STAR = load("aria_star.png")


def screen(pic, notes=()):
    """A window with pic at its place and notes (x along the track 0..1, seconds left)."""
    img = np.full((1408, 1712, 3), (24, 18, 26), np.uint8)
    img[1060:1250, 480:1232] = pic
    for x, left in notes:
        up = float(np.interp(left, aria._ETA, aria._UP)) * 1408
        cx, cy = int(510 + x * 692), int(round(LAND - up))
        h, w = NOTE.shape[:2]
        part = img[cy - h // 2:cy - h // 2 + h, cx - w // 2:cx - w // 2 + w]
        np.maximum(part, NOTE[:part.shape[0]], out=part)
    return img


class TestReading(unittest.TestCase):
    def feed(self, tracker, img, t):
        area = tracker.area(REGION, CLIENT)
        x, y, w, h = area
        st = vision.analyze_aria(img[1187:1215, 510:1202].copy())
        return tracker.update(st, img[y:y + h, x:x + w].copy(), area, REGION, 1408, t)

    def test_note_is_followed_and_timed(self):
        tracker, known = aria.NoteTracker(), []
        for i in range(75):
            t = i / 50
            st = self.feed(tracker, screen(RESONANCE, [(0.8, 1.7 - t)]), t)
            if st.notes:
                known.append(t)
                self.assertEqual(len(st.notes), 1)
                x, eta = st.notes[0]
                self.assertAlmostEqual(x / 692, 0.8, delta=0.015)
                self.assertAlmostEqual(eta, 1.7 - t, delta=0.15)
        self.assertLess(known[0], 0.4)
        self.assertGreater(known[-1], 1.45)

    def test_notes_that_fall_at_another_speed(self):
        """Another window shape may change the fall: go by how fast the note is seen to fall."""
        for speed in (0.75, 1.35):
            tracker, whole = aria.NoteTracker(), 1.7 / speed
            for i in range(int((whole - 0.25) * 50)):
                t = i / 50
                st = self.feed(tracker, screen(RESONANCE, [(0.8, 1.7 - t * speed)]), t)
            self.assertAlmostEqual(st.notes[0][1], whole - t, delta=0.08, msg=speed)

    def test_two_notes_next_first(self):
        tracker = aria.NoteTracker()
        for i in range(30):
            t = i / 50
            st = self.feed(tracker, screen(RESONANCE, [(0.1, 1.6 - t), (0.7, 0.8 - t)]), t)
        self.assertEqual([round(x / 692, 1) for x, _ in st.notes], [0.7, 0.1])

    def test_still_things_are_not_notes(self):
        tracker = aria.NoteTracker()
        for i in range(60):
            st = self.feed(tracker, screen(RESONANCE, [(0.8, 1.0)]), i / 50)
        self.assertEqual(st.notes, ())

    def test_resonance(self):
        tracker = aria.NoteTracker()
        for i in range(20):
            st = self.feed(tracker, screen(RESONANCE), i / 50)
        self.assertTrue(st.follows)
        for i in range(20, 80):
            plain = RESONANCE.copy()
            plain[45:80] = plain[30:31]
            st = self.feed(tracker, screen(plain), i / 50)
        self.assertFalse(st.follows)

    def test_fish_under_a_shooting_star(self):
        """The star hides the stick's top; its lower end still shows. And it is no Resonance."""
        self.assertIsNone(vision.analyze_aria(STAR[127:155, 30:722].copy()).fish_x)
        tracker = aria.NoteTracker()
        for i in range(20):
            st = self.feed(tracker, screen(STAR), i / 50)
        self.assertAlmostEqual(st.fish_x, 458, delta=4)
        self.assertFalse(st.follows)

    def test_macro_reads_notes_while_reeling(self):
        m = main.Macro(Config(auto_detect=True, reel_style="aria", reel_region=list(REGION)))
        m.client = CLIENT
        img = screen(RESONANCE)
        grabs = []

        def grab(r):
            grabs.append(r)
            return img[r[1]:r[1] + r[3], r[0]:r[0] + r[2]].copy()
        m.grabber.grab = grab
        self.assertEqual(m.read_reel().notes, ())
        self.assertEqual(tuple(grabs[-1]), tuple(REGION))       # not reeling: just the strip
        m._notes_on = True
        self.assertIsNotNone(m.read_reel())
        self.assertGreater(grabs[-1][3], 800)
        self.assertEqual(m.last_capture.shape[:2], (28, 692))


class TestSteering(unittest.TestCase):
    def play(self, seed, follows=False, seconds=20):
        """(notes caught, notes, share of the time with the fish in the bar)."""
        r, ctrl = random.Random(seed), ReelController(Config())
        dt, w, acc = 1 / 240, 0.2 if follows else 0.3, r.choice((2.2, 3.0))
        x, v, hold, fish, target, turn = 0.35, 0.0, False, 0.5, 0.5, 1.0
        seen, queue, notes, spawn, look = [], [], [], 0.5, 0.0
        caught = total = inside = 0
        for k in range(int(seconds / dt)):
            t = k * dt
            if t >= spawn:
                notes.append((r.uniform(0.1, 0.92), t + 1.7))
                spawn = t + (1.0 if follows else 1.5)
            seen.append((fish, x))
            if t >= look:
                f, b = seen[max(0, k - 7)]
                st = ReelState(600, f * 600, b * 600, (b + w) * 600)
                st = replace(st, follows=follows, notes=tuple(
                    (n * 600, due - t + 0.03) for n, due in notes if due - t < 1.5))
                queue.append((t + 0.02, ctrl.update(st, t)))
                look = t + 0.015
            while queue and queue[0][0] <= t:
                hold = queue.pop(0)[1]
            v = min(max(v + (acc if hold else -acc) * dt, -1.2), 1.2)
            x += v * dt
            if not 0 < x < 1 - w:
                x, v = min(max(x, 0), 1 - w), 0.0
            if notes and notes[0][1] <= t:
                total += 1
                caught += x <= notes.pop(0)[0] <= x + w
            if follows:
                fish += (x + w / 2 - fish) * dt / 0.15
            else:
                if t >= turn:
                    target, turn = r.uniform(0.05, 0.95), t + r.uniform(0.8, 2)
                fish += min(max(target - fish, -0.35 * dt), 0.35 * dt)
            inside += x <= fish <= x + w
        return caught, total, inside * dt / seconds

    def test_catches_notes_and_keeps_the_fish(self):
        runs = [self.play(s) for s in range(8)]
        self.assertGreater(sum(c for c, _, _ in runs) / sum(n for _, n, _ in runs), 0.93)
        self.assertGreater(sum(i for _, _, i in runs) / len(runs), 0.6)

    def test_resonance_goes_from_note_to_note(self):
        runs = [self.play(s, follows=True) for s in range(8)]
        self.assertGreater(sum(c for c, _, _ in runs) / sum(n for _, n, _ in runs), 0.93)

    def test_stays_on_the_fish_until_it_must_leave(self):
        ctrl = ReelController(Config())
        for i in range(10):
            ctrl.update(ReelState(600, 150, 60, 240, notes=((520, 1.5 - i / 60),)), i / 60)
        self.assertIsNone(ctrl.note)
        ctrl.update(ReelState(600, 150, 60, 240, notes=((520, 0.7),)), 11 / 60)
        self.assertIsNotNone(ctrl.note)
        self.assertTrue(ctrl.hold)


if __name__ == "__main__":
    unittest.main()
