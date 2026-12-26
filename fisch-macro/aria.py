"""Pinion's Aria: the falling notes and Resonance (the bar and fish are read by
vision.analyze_aria).

Every 2 s, later every second, a note (one of a few symbols) appears high above the reel and falls
straight down onto it, faster and faster, in ~1.7 s. Caught with the bar it raises Control and
progress; a miss costs 15% Control and 10% progress. Seven in a row start Resonance: the fish then
goes where the bar goes, so only the notes matter, and the bar shrinks until one is missed. A
little group of notes stands above the fish's feather while it lasts.

Sizes across are in track widths, heights of the fall in window heights: measured on a 1712x1408
recording (2026-12-26, 20 notes), where every note fell the same way.
"""
from __future__ import annotations

from dataclasses import replace

import cv2
import numpy as np

from vision import ReelState

FALL = 0.62                     # look this far (window heights) above the strip for notes
BELOW = 0.082                   # ... and this far (track widths) below the strip's top: fish tip
# How far above the bar (window heights) a note is this many seconds before it is caught.
_ETA = np.array([0.0, 0.225, 0.425, 0.625, 0.825, 1.025, 1.225, 1.425, 1.625, 1.8])
_UP = np.array([0.0, 75, 139, 198, 253, 302, 344, 376, 398, 406]) * 2 / 1408
# A note's size in track widths (one with a single head is narrower), with its glow.
NOTE_W = (0.030, 0.125)
NOTE_H = (0.055, 0.125)
SAME_X = 0.015                  # a note falls straight: its x stays within this
CONFIRM = 3                     # sightings, moving down, before it counts
LOST_S = 0.25                   # a note not seen for this long (and not due yet) was not one
DUE_S = 0.06                    # keep a note this long after it should have landed
ICON_ON_S, ICON_OFF_S = 0.12, 0.7   # Resonance: icon seen / not seen this long


def eta_from_height(up: float) -> float:
    return float(np.interp(up, _UP, _ETA))


def _note_mask(img: np.ndarray) -> np.ndarray:
    """White-lavender to light blue, as notes are; the scenery is dimmed during a reel."""
    i = img.astype(np.int16)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return ((b >= 150) & (b >= r - 5) & (b >= g - 5) & (np.minimum(r, g) >= 90)).astype(np.uint8)


def find_notes(img: np.ndarray, track_w: float) -> list[tuple[float, float]]:
    """(x, y) of the middle of everything that could be a note in img, in px."""
    s = max(1, int(round(track_w / 230)))
    m = _note_mask(img[::s, ::s])
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))     # joins the thin stems to the heads
    n, _, stats, _ = cv2.connectedComponentsWithStats(m)
    out = []
    for x, y, w, h, _ in stats[1:n]:
        if (NOTE_W[0] <= w * s / track_w <= NOTE_W[1] and NOTE_H[0] <= h * s / track_w <= NOTE_H[1]
                and y > 0 and y + h < m.shape[0]):
            out.append(((x + w / 2 - 0.5) * s, (y + h / 2 - 0.5) * s))
    return out


def fish_tip(img: np.ndarray) -> float | None:
    """x of the fish stick's purple lower end in the rows just under the bar: seen even when a
    shooting star covers the rest."""
    line = img.astype(np.float32).mean(axis=0)
    c = line[:, 2] + 0.5 * line[:, 0] - 0.5 * line[:, 1]
    w = len(c)
    k = max(3, int(round(0.0095 * w)))               # the stick's width, ~6.5 of 692 px
    if w < 8 * k:
        return None
    mid = np.convolve(c, np.ones(k) / k, "same")
    side = np.maximum(np.roll(mid, 2 * k), np.roll(mid, -2 * k))
    d = mid - side
    d[:2 * k] = mid[:2 * k] - mid[2 * k:4 * k]
    d[-2 * k:] = mid[-2 * k:] - mid[-4 * k:-2 * k]
    x = int(np.argmax(d))
    if d[x] < 25:
        return None
    near = d[max(0, x - k):x + k + 1]
    cols = np.flatnonzero(near >= 0.8 * d[x]) + max(0, x - k)
    return float(cols.mean())


def resonance_icon(img: np.ndarray, x: float, strip_y: int, track_w: float) -> bool:
    """Is the little group of notes above the fish's feather? x in img; strip_y: the strip's top."""
    y0, y1 = int(strip_y - 0.112 * track_w), int(strip_y - 0.072 * track_w)
    x0, x1 = int(x - 0.030 * track_w), int(x + 0.036 * track_w)
    if y0 < 0:
        return False
    box = img[y0:y1, max(0, x0):x1]
    if box.size == 0 or box.shape[1] < 0.03 * track_w:
        return False
    low = box.min(axis=2).astype(np.int16)
    # Bluish white: a shooting star that hits the fish is yellow.
    lit = (low >= np.median(low) + 40) & (box[:, :, 2] >= box[:, :, 0].astype(np.int16) + 15)
    return 0.06 <= lit.mean() <= 0.4


class NoteTracker:
    """Follows the falling notes over the frames of a reel."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.notes: list[dict] = []
        self.resonance = False
        self._icon_since: float | None = None
        self._icon_last = -1e9

    def area(self, region, client) -> tuple[int, int, int, int]:
        """Client-relative rect to capture: the strip, all of the fall, and the fish's tip."""
        x, y, w, h = region
        side = int(0.05 * w)
        x0, x1 = max(0, x - side), min(client[2], x + w + side)
        y0 = max(0, y - int(FALL * client[3]))
        y1 = min(client[3], max(y + h, y + int(np.ceil(BELOW * w))))
        return x0, y0, x1 - x0, y1 - y0

    def update(self, st: ReelState, img: np.ndarray, area, region, client_h: int,
               t: float) -> ReelState:
        """st with the notes on their way (and Resonance) added; img: area, captured at t."""
        rx, ry, rw = region[0] - area[0], region[1] - area[1], region[2]
        if st.fish_x is None:
            tip = fish_tip(img[ry + int(0.0745 * rw):ry + int(0.078 * rw) + 1, rx:rx + rw])
            if tip is not None:
                st = replace(st, fish_x=tip)
        land = ry + 0.041 * rw                       # the bar's middle row
        self._follow(find_notes(img[:max(1, int(ry + 0.02 * rw))], rw), rx, rw, land, client_h, t)
        self._check_icon(st, img, rx, ry, rw, land, client_h, t)
        notes = tuple(sorted(((n["x"] * rw, n["due"] - t) for n in self.notes
                              if n["seen"] >= CONFIRM), key=lambda n: n[1]))
        return replace(st, notes=notes, follows=self.resonance)

    def _follow(self, found, rx, rw, land, client_h, t) -> None:
        for px, py in found:
            x, up = (px - rx) / rw, (land - py) / client_h
            if not -0.02 <= x <= 1.02:
                continue
            for n in self.notes:
                fallen = n["up"] - up
                if abs(n["x"] - x) <= SAME_X and -0.004 <= fallen <= 0.6 * (t - n["t"]) + 0.03:
                    break
            else:
                self.notes.append({"x": x, "up": up, "t": t, "t0": t, "up0": up, "seen": 1,
                                   "due": t + eta_from_height(up)})
                continue
            if n["t"] == t:
                continue
            n["x"] += (x - n["x"]) * 0.3
            n["up"], n["t"] = up, t
            left = eta_from_height(up)
            # Should notes fall faster or slower than measured (another window shape, an update),
            # go by how fast this one does.
            took, usual = t - n["t0"], eta_from_height(n["up0"]) - left
            if took >= 0.25 and usual > 0.05:
                left *= min(1.6, max(0.6, took / usual))
            n["due"] += (t + left - n["due"]) * 0.5
            if n["up0"] - up >= 0.004:
                n["seen"] += 1
            elif took > 0.4:
                n["seen"] = 0                        # stands still: not a note
        self.notes = [n for n in self.notes if n["due"] + DUE_S >= t
                      and (t - n["t"] <= LOST_S or n["seen"] >= CONFIRM and n["due"] - t <= 0.35)]

    def _check_icon(self, st, img, rx, ry, rw, land, client_h, t) -> None:
        if st.fish_x is None:
            return
        for n in self.notes:                         # a note falling past looks much the same
            up = n["up"] * client_h
            if abs(n["x"] * rw - st.fish_x) < 0.1 * rw and up < 0.27 * rw:
                return
        if resonance_icon(img, rx + st.fish_x, ry, rw):
            if self._icon_since is None:
                self._icon_since = t
            self._icon_last = t
            if t - self._icon_since >= ICON_ON_S:
                self.resonance = True
        else:
            self._icon_since = None
            if t - self._icon_last > ICON_OFF_S:
                self.resonance = False
