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
    skin: bool = False  # the pink star skin, see below


# The pink star skin: the ring is see-through (so it is not black), a star covers the needle and
# there is no moon. It is found by its fixed artwork instead, the five petals over the ring and
# the star inside it. Each entry is a place, in radii from the dial's centre, and the colour there.
ART = np.array([
    (0.0, -1.597, 255, 255, 255), (0.0, -1.52, 255, 255, 255), (0.0, -1.43, 254, 254, 255),
    (-0.339, -1.244, 255, 254, 255), (-0.294, -1.19, 255, 254, 253), (0.339, -1.244, 255, 254, 255),
    (0.294, -1.19, 255, 254, 255), (-0.837, -1.032, 255, 254, 255), (-0.769, -1.005, 255, 255, 255),
    (-0.701, -0.986, 255, 254, 255), (0.842, -1.032, 255, 254, 255), (0.769, -1.009, 255, 254, 255),
    (0.697, -0.986, 255, 254, 253), (0.005, -1.267, 250, 127, 80), (0.0, -1.213, 255, 105, 82),
    (-0.217, -1.145, 248, 119, 125), (-0.167, -0.285, 247, 82, 91), (0.167, -0.281, 222, 88, 94),
    (0.24, -0.371, 255, 97, 75), (-0.24, -0.357, 251, 81, 69), (0.344, -0.579, 252, 120, 120),
    (-0.348, -0.579, 250, 120, 120), (0.0, -0.697, 255, 253, 252), (0.005, -0.665, 254, 254, 255),
    (-0.09, -0.452, 247, 238, 242), (0.09, -0.452, 249, 238, 240), (-0.032, -0.507, 255, 254, 254),
    (0.041, -0.584, 254, 254, 253),
])
ART_AT, ART_RGB = ART[:, :2], ART[:, 2:]
ART_TOLERANCE = 60      # a place matches when no channel is further off than this
ART_MISS = 100
ART_FOUND, ART_STILL_THERE = 0.8, 0.6     # shares of the places that match
STAR_R_SHARE = (0.11, 0.19)
STAR_CY_SHARE = (0.65, 0.95)


def _art_places(cx: int, cys: np.ndarray, r: float, h: int, w: int):
    """Row and column of every place in ART for each centre height in cys."""
    xs = np.clip(np.rint(cx + ART_AT[:, 0] * r).astype(int), 0, w - 1)
    ys = np.clip(np.rint(cys[:, None] + ART_AT[:, 1] * r).astype(int), 0, h - 1)
    return ys, xs


def _art_match(colours: np.ndarray) -> np.ndarray:
    """The share of ART's places whose colour matches, along the last two axes (places, rgb)."""
    return (np.abs(colours - ART_RGB).max(axis=-1) <= ART_TOLERANCE).mean(axis=-1)


def _find_star(img: np.ndarray) -> Dial | None:
    """The star skin's metronome in a picture of the whole window, or None."""
    h, w = img.shape[:2]
    cx = w // 2

    def search(cys, radii):
        """The height and radius whose colours are closest: (share matched, cy, r)."""
        best, least = (0.0, 0.0, 0.0), float("inf")
        for r in radii:
            ys, xs = _art_places(cx, cys, r, h, w)
            off = np.abs(img[ys, xs].astype(float) - ART_RGB).max(axis=-1)
            # A place far off counts no more than ART_MISS: something may be in front of it.
            error = np.minimum(off, ART_MISS).mean(axis=1)
            i = int(np.argmin(error))
            if error[i] < least:
                least = error[i]
                best = float((off[i] <= ART_TOLERANCE).mean()), float(cys[i]), float(r)
        return best

    lo, hi = STAR_R_SHARE
    score, cy, r = search(np.arange(int(h * STAR_CY_SHARE[0]), int(h * STAR_CY_SHARE[1]), 3),
                          np.geomspace(h * lo, h * hi, 45))
    if score < ART_FOUND - 0.2:
        return None
    score, cy, r = search(np.arange(int(cy) - 5, int(cy) + 6), r * np.linspace(0.96, 1.04, 17))
    return Dial(cx, int(round(cy)), r, True) if score >= ART_FOUND else None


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
    dial = None if best is None else _fit(img, Dial(w // 2, *best))
    return dial or _find_star(img)


def _fit(img: np.ndarray, dial: Dial) -> Dial | None:
    """Put the circle exactly on the middle of the black ring near the rough dial."""
    h, w = img.shape[:2]
    a = np.radians(ANGLES)[:, None]
    cx, cy, r = dial[:3]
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
    top = int(dial.r * 1.66) + 1 if dial.skin else reach      # the petals are higher up
    return dial.cx - reach, dial.cy - top, 2 * reach, top


def sample(img: np.ndarray, dial: Dial) -> np.ndarray:
    """The ring's colour at each of ANGLES, from a capture of rect(dial): (len(ANGLES), 3).

    For the star skin the colours at ART's places follow, to tell whether it is still there."""
    ox, oy = rect(dial)[:2]
    rows = []
    for scale in (0.97, 1.0, 1.03):
        dx, dy = _ring(dial.r, scale)
        rows.append(img[np.clip(dial.cy + dy - oy, 0, img.shape[0] - 1),
                        np.clip(dial.cx + dx - ox, 0, img.shape[1] - 1)])
    ring = np.median(np.stack(rows), axis=0)
    if not dial.skin:
        return ring
    xs = np.clip(np.rint(dial.cx + ART_AT[:, 0] * dial.r).astype(int) - ox, 0, img.shape[1] - 1)
    ys = np.clip(np.rint(dial.cy + ART_AT[:, 1] * dial.r).astype(int) - oy, 0, img.shape[0] - 1)
    return np.concatenate([ring, img[ys, xs]])


def showing(colours: np.ndarray) -> bool:
    """Is the ring still there?"""
    if len(colours) > len(ANGLES):            # the star skin
        return bool(_art_match(colours[len(ANGLES):]) >= ART_STILL_THERE)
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
# The star skin. A part is pale at rest, and lighting adds about the same to red, green and blue,
# which the star passing over it does not.
STAR_PART_MIN = 110
STAR_RISE = (25, 85)    # the least and the most that lighting adds to a channel
STAR_EVEN = 30          # ... and the channels rise within this of each other
STAR_ON_COUNT = 3       # this many angles of one part brightened: the needle has reached it
STAR_AT_REST = 15       # it is over when most of the part is back within this of its rest colour


class Metronome:
    """Fed one sample() per look; says when to click."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._seen: deque = deque(maxlen=HISTORY)
        self.lit = 0                 # angles lit at the last look
        self._on = False
        self._reached = np.zeros(len(ANGLES), bool)     # star skin: angles of parts lit now
        self._last = float("-inf")

    def update(self, colours: np.ndarray, t: float) -> bool:
        """True if a lit part has just been reached: click now."""
        if len(colours) > len(ANGLES):
            return self._update_star(colours[:len(ANGLES)], t)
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
        return self._click(t)

    def _click(self, t: float) -> bool:
        if t - self._last < MIN_GAP_S:
            return False
        self._last = t
        return True

    def _update_star(self, ring: np.ndarray, t: float) -> bool:
        """Like update(), part by part: the star covers much of the part it is on, so a part
        stays reached until it is seen at rest again, however it flickers meanwhile."""
        self._seen.append(ring)
        if len(self._seen) < MIN_HISTORY:
            return False
        rest = np.percentile(np.stack(self._seen), USUAL_PCT, axis=0)
        rise = ring - rest
        parts = rest.min(axis=1) > STAR_PART_MIN
        lit = (parts & (rise.min(axis=1) > STAR_RISE[0]) & (rise.max(axis=1) < STAR_RISE[1])
               & (np.ptp(rise, axis=1) < STAR_EVEN))
        still = np.abs(rise).max(axis=1) < STAR_AT_REST
        self.lit = int(lit.sum())
        click = False
        for start, end in _runs(parts, 2):
            part = slice(start, end)
            if self._reached[part].any():
                if still[part].mean() >= 0.8:
                    self._reached[part] = False
            elif lit[part].sum() >= STAR_ON_COUNT:
                self._reached[part] = True
                click = True
        return click and self._click(t)


# The reel under the dial, placed by the dial's radius (measured on a recording).
TRACK_HALF = 2.6                 # the track reaches this far either side of the middle
BAR_ROWS = (-0.02, 0.06, 0.13)   # rows through the track, below the dial's centre
FISH_ROWS = (0.205, 0.22, 0.235) # just under the track, where only the fish's line is dark
PROGRESS_HALF = 1.43
PROGRESS_ROWS = (0.38, 0.39, 0.40)


class Reel(NamedTuple):
    """What stalling needs, as shares of the track (0..1); progress is the catch bar's fill."""
    width: float                 # always 1.0, so that reel.ReelController takes this as it is
    fish_x: float | None
    bar_left: float | None
    bar_right: float | None
    progress: float | None


def reel_rect(dial: Dial) -> tuple[int, int, int, int]:
    """The part of the window that read_reel() needs: (x, y, w, h)."""
    half = int(dial.r * TRACK_HALF) + 1
    top = dial.cy + int(dial.r * BAR_ROWS[0]) - 2
    bottom = dial.cy + int(dial.r * PROGRESS_ROWS[-1]) + 3
    return dial.cx - half, top, 2 * half, bottom - top


def _strip(img: np.ndarray, dial: Dial, rows, half: float) -> np.ndarray:
    ox, oy = reel_rect(dial)[:2]
    x0 = max(0, int(round(dial.cx - dial.r * half)) - ox)
    x1 = int(round(dial.cx + dial.r * half)) - ox
    ys = [min(max(dial.cy + int(round(dial.r * s)) - oy, 0), img.shape[0] - 1) for s in rows]
    return np.median(img[ys, x0:x1], axis=0)


def _runs(mask: np.ndarray, gap: int = 0) -> list[tuple[int, int]]:
    """[start, end) of each run of True, joining runs no more than gap apart."""
    edges = np.flatnonzero(np.diff(np.r_[0, mask.view(np.int8), 0]))
    runs: list[tuple[int, int]] = []
    for start, end in zip(edges[::2], edges[1::2]):
        if runs and start - runs[-1][1] <= gap:
            runs[-1] = (runs[-1][0], int(end))
        else:
            runs.append((int(start), int(end)))
    return runs


# Stalling: how far ahead the catch bar is predicted when deciding to stop reeling (it goes on
# filling while the bar slides off the fish), and the level from which not even the metronome is
# hit until it has drained again (each hit adds a little, and a beat left out is no miss).
STOP_LEAD_S = 0.3
SKIP_ABOVE = 0.72
SKIP_UNTIL = 0.62


class Staller:
    """Where the mouse should be to stall: keep the fish on the line without catching it.

    The bar stays off the fish, resting at an end of the track, until the catch bar is at start or
    lower, then goes over the fish until the catch bar is at stop."""

    def __init__(self, start: float = 0.25, stop: float = 0.50) -> None:
        self.start, self.stop = start, stop
        self.catching = False
        self.skip = False             # the catch bar is so full that beats are best left out
        self.progress: float | None = None
        self.width: float | None = None      # the bar's usual width
        self.fish: float | None = None
        self.stuck = False            # the bar covers the fish at whichever end it rests
        self._readings: deque = deque(maxlen=5)      # an effect can spoil a reading or two
        self._history: deque = deque()               # (time, progress) of the last 0.5 s
        self._side_right = False
        self._last: tuple[float, float] | None = None    # bar centre, time
        self._widths: deque = deque(maxlen=90)

    def _progress_now(self, reading: float | None, t: float) -> float:
        """Take in a reading; return how fast the catch bar is filling (never below 0)."""
        if reading is not None:
            self._readings.append(reading)
        if not self._readings:
            return 0.0
        self.progress = float(np.median(self._readings))
        self._history.append((t, self.progress))
        while t - self._history[0][0] > 0.5:
            self._history.popleft()
        then, before = self._history[0]
        return max(0.0, (self.progress - before) / (t - then)) if t - then > 0.15 else 0.0

    def update(self, reel: "Reel", t: float) -> bool:
        """True if the mouse should be down (bar going right), False if up (going left)."""
        rate = self._progress_now(reel.progress, t)
        if self.progress is not None:
            if self.progress <= self.start:
                self.catching = True
            elif self.progress + rate * STOP_LEAD_S >= self.stop:
                self.catching = False
            if self.progress >= SKIP_ABOVE:
                self.skip = True
            elif self.progress <= SKIP_UNTIL:
                self.skip = False
        if reel.fish_x is not None:
            self.fish = reel.fish_x
        speed = 0.0
        if reel.bar_left is not None:
            # A flash of light beside the bar can read as more bar: keep to its usual width.
            self._widths.append(reel.bar_right - reel.bar_left)
            self.width = float(np.median(self._widths))
            width = min(self._widths[-1], 1.1 * self.width)
            centre = reel.bar_left + width / 2
            if self._last is not None and 0 < t - self._last[1] < 0.2:
                speed = (centre - self._last[0]) / (t - self._last[1])
            self._last = centre, t
        if self.catching:
            if reel.fish_x is None or reel.bar_left is None:
                return False
            # Only just over the fish, so that the bar is soon off it again. Where the bar will
            # be shortly is what counts.
            return reel.fish_x > reel.bar_left + width + 0.2 * speed - 0.1 * width
        # Change ends only for one that is clear of the fish when this one isn't: crossing over
        # takes the bar right across the fish. Losing sight of fish or bar changes nothing.
        if self.fish is not None and self.width is not None:
            left_clear = self.fish > self.width + 0.02
            right_clear = self.fish < 1 - self.width - 0.02
            self.stuck = not left_clear and not right_clear
            if self._side_right and not right_clear and left_clear:
                self._side_right = False
            elif not self._side_right and not left_clear and right_clear:
                self._side_right = True
        return self._side_right


def read_reel(img: np.ndarray, dial: Dial) -> Reel:
    """The bar, the fish and the progress, from a capture of reel_rect(dial)."""
    r = dial.r
    # The bar is pale with the fish in it and brown or olive without; the empty track is a
    # dark blue-grey, and so (more blue than red) are its end caps.
    row = _strip(img, dial, BAR_ROWS, TRACK_HALF)
    red, green, blue = row[:, 0], row[:, 1], row[:, 2]
    solid = (np.maximum(red, green) - blue >= 8) | (row.min(axis=1) >= 150)
    n = len(row)
    bar = max(_runs(solid, int(r * 0.35)), key=lambda s: s[1] - s[0], default=None)
    if bar is not None and bar[1] - bar[0] < 0.08 * n:
        bar = None
    under = _strip(img, dial, FISH_ROWS, TRACK_HALF).max(axis=1)
    lines = [s for s in _runs(under < 120) if 0.02 * r <= s[1] - s[0] <= 0.12 * r]
    fish = min(lines, key=lambda s: under[s[0]:s[1]].mean(), default=None)
    fill = _strip(img, dial, PROGRESS_ROWS, PROGRESS_HALF).max(axis=1)
    # The fill runs from the left up to the first dark stretch; light falling further along
    # (the rod's moonlight rays) is not part of it.
    dark = [a for a, b in _runs(fill < 100) if b - a >= max(3, int(r * 0.03))]
    progress = None
    if dark:
        progress = dark[0] / len(fill)
    elif (fill > 150).all():
        progress = 1.0
    return Reel(1.0,
                None if fish is None else (fish[0] + fish[1]) / 2 / n,
                None if bar is None else bar[0] / n,
                None if bar is None else bar[1] / n,
                progress)
