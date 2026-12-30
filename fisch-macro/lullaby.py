"""The Lullaby rod's metronome: click while the needle is on a lit part of the dial.

Above the reel is half a black ring round a moon, with a needle swinging over it. Parts of the ring
are coloured (where they are depends on the rod's mode, which changes after every catch). The game
brightens a coloured part while the needle is on it, so there is no needle to track: a click is due
each time a part brightens. A click anywhere else is a miss, and not clicking costs nothing, so
this only clicks when it is sure. The reel bar and the fish are ignored.

Images are RGB arrays; pure logic, no screen or mouse access.
"""
from __future__ import annotations

from collections import deque
from typing import NamedTuple

import numpy as np

# Degrees round the ring that are looked at (0 = right end, 90 = top); the very ends are hidden
# behind the reel bar.
ANGLES = np.arange(8, 173, 2)
BLACK_MAX = 30          # the empty ring is black: every channel below this
COLOUR_MIN = 110        # a coloured part is pale: every channel above this
MOON_MIN = 150          # ... and so is the moon inside the ring
# Size and place of the ring's middle line, as shares of the window's height (measured on a
# recording: 0.14 and 0.845), searched widely round that.
R_SHARE = (0.10, 0.19)
CY_SHARE = (0.62, 0.95)


class Dial(NamedTuple):
    cx: int             # centre of the ring
    cy: int
    r: float            # radius of the ring's middle line


def _ring(dial_r: float, scale: float) -> tuple[np.ndarray, np.ndarray]:
    a = np.radians(ANGLES)
    return (np.rint(dial_r * scale * np.cos(a)).astype(int),
            np.rint(-dial_r * scale * np.sin(a)).astype(int))


def find(img: np.ndarray) -> Dial | None:
    """The metronome in a picture of the whole window, or None."""
    h, w = img.shape[:2]
    if h < 200 or w < 200:
        return None
    # A rough search on a smaller picture of the lower part, then an exact fit.
    k = max(1, h // 450)
    top = int(h * 0.4)
    small = img[top::k, ::k]
    mx, mn = small.max(axis=2), small.min(axis=2)
    sh, sw = mx.shape
    cx = (w // 2) // k                               # the game centres it
    cys = np.arange(int((h * CY_SHARE[0] - top) / k), int((h * CY_SHARE[1] - top) / k), 2)
    best_score, best = 0.0, None
    for r in np.geomspace(h * R_SHARE[0] / k, h * R_SHARE[1] / k, 30):
        def sample(channel, scale):
            dx, dy = _ring(r, scale)
            return channel[np.clip(cys[:, None] + dy, 0, sh - 1), np.clip(cx + dx, 0, sw - 1)]

        score, ok = np.zeros(len(cys)), np.ones(len(cys), bool)
        # On the ring (and a little to each side of its middle) all is black or pale.
        for scale in (0.95, 1.0, 1.05):
            black = (sample(mx, scale) < BLACK_MAX).mean(axis=1)
            ring = black + (sample(mn, scale) > COLOUR_MIN).mean(axis=1)
            ok &= (ring >= 0.8) & (black >= 0.25)
            score += ring
        moon = (sample(mn, 0.83) > MOON_MIN).mean(axis=1)
        ok &= moon >= 0.65
        # Outside the ring there is scenery and glow, not more black.
        ok &= (sample(mx, 1.16) < BLACK_MAX).mean(axis=1) <= 0.2
        score += moon
        if ok.any():
            i = int(np.argmax(np.where(ok, score, -1)))
            if score[i] > best_score:
                best_score, best = score[i], (int(cys[i]) * k + top, float(r) * k)
    return None if best is None else _fit(img, Dial(w // 2, *best))


def _fit(img: np.ndarray, dial: Dial) -> Dial | None:
    """Put the circle exactly on the middle of the black ring near the rough dial."""
    h, w = img.shape[:2]
    a = np.radians(ANGLES)[:, None]
    cx, cy, r = dial
    for _ in range(3):
        radii = np.arange(int(r * 0.75), int(r * 1.25) + 1)
        xs = np.clip(np.rint(cx + radii * np.cos(a)).astype(int), 0, w - 1)
        ys = np.clip(np.rint(cy - radii * np.sin(a)).astype(int), 0, h - 1)
        black = img[ys, xs].max(axis=2) < BLACK_MAX
        px, py = [], []
        for i, row in enumerate(black):
            edges = np.flatnonzero(np.diff(np.r_[0, row.view(np.int8), 0]))
            for start, end in zip(edges[::2], edges[1::2]):
                # A whole cut through the ring: about as wide as the ring is, both ends seen.
                if start > 0 and end < len(radii) and 0.11 * r <= end - start <= 0.26 * r:
                    mid = radii[0] + (start + end - 1) / 2
                    px.append(cx + mid * np.cos(a[i, 0]))
                    py.append(cy - mid * np.sin(a[i, 0]))
                    break
        if len(px) < 12:
            return None
        # (x - cx)^2 + (y - cy)^2 = r^2 with cx known is linear in cy and r^2 - cy^2.
        px, py = np.array(px), np.array(py)
        A = np.c_[2 * py, np.ones(len(py))]
        new_cy, c = np.linalg.lstsq(A, (px - cx) ** 2 + py ** 2, rcond=None)[0]
        if c + new_cy ** 2 <= 0:
            return None
        cy, r = float(new_cy), float(np.sqrt(c + new_cy ** 2))
    if not h * R_SHARE[0] <= r <= h * R_SHARE[1]:
        return None
    return Dial(cx, int(round(cy)), r)


def rect(dial: Dial) -> tuple[int, int, int, int]:
    """The part of the window that sample() needs: (x, y, w, h)."""
    reach = int(dial.r * 1.08) + 1
    return dial.cx - reach, dial.cy - reach, 2 * reach, reach


def sample(img: np.ndarray, dial: Dial) -> np.ndarray:
    """The ring's colour at each of ANGLES, from a capture of rect(dial): (len(ANGLES), 3)."""
    ox, oy = rect(dial)[:2]
    rows = []
    for scale in (0.97, 1.0, 1.03):
        dx, dy = _ring(dial.r, scale)
        rows.append(img[np.clip(dial.cy + dy - oy, 0, img.shape[0] - 1),
                        np.clip(dial.cx + dx - ox, 0, img.shape[1] - 1)])
    return np.median(np.stack(rows), axis=0)


def showing(colours: np.ndarray) -> bool:
    """Is the ring still there?"""
    black = colours.max(axis=1) < BLACK_MAX
    return bool((black | (colours.min(axis=1) > COLOUR_MIN)).mean() >= 0.75
                and black.mean() >= 0.25)


# A part has brightened when its darkest channel is this far above its usual value ...
LIT_RISE = 22
# ... on this many of ANGLES at once; it is over when no more than OFF_COUNT are.
ON_COUNT, OFF_COUNT = 5, 2
HISTORY = 90            # looks kept to know a part's usual colour
USUAL_PCT = 25          # a part is lit at most half the time
MIN_HISTORY = 6
MIN_GAP_S = 0.12        # the needle never reaches the next part sooner than this


class Metronome:
    """Fed one sample() per look; says when to click."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._seen: deque = deque(maxlen=HISTORY)
        self.lit = 0                 # angles lit at the last look
        self._on = False
        self._last = float("-inf")

    def update(self, colours: np.ndarray, t: float) -> bool:
        """True if a lit part has just been reached: click now."""
        low, high = colours.min(axis=1), colours.max(axis=1)
        self._seen.append(np.stack([low, high]))
        if len(self._seen) < MIN_HISTORY:
            return False
        usual_low, usual_high = np.percentile(np.stack(self._seen), USUAL_PCT, axis=0)
        parts = usual_high >= 2 * BLACK_MAX              # not the black of the ring
        self.lit = int((parts & (low - usual_low > LIT_RISE)).sum())
        if self._on:
            self._on = self.lit > OFF_COUNT
            return False
        if self.lit < ON_COUNT:
            return False
        self._on = True
        if t - self._last < MIN_GAP_S:
            return False
        self._last = t
        return True
