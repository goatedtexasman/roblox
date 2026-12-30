"""Fisch's "Balance The Nuke!" minigame.

A caught nuke has to be balanced: a half-circle gauge (red, yellow, green, yellow, red) with a
white needle. Q pushes the needle left and E pushes it right. find() spots the gauge, needle()
reads it and Balancer picks the key that brings the needle back to the middle.

All pictures are RGB, as vision.Grabber returns them.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

try:
    import cv2
except ImportError:          # without OpenCV the nuke is left alone
    cv2 = None

SEARCH_X = (0.2, 0.8)        # the gauge sits in the lower middle of the window
SEARCH_Y = 0.55
SCAN_H = 540                 # pictures are searched at this window height

RED_SATS = (140, 190, 215, 235)    # how strong a red counts, tried in turn
TINTS = (0.2, 0.35, 0.5, 0.65)     # red washes tried on a reddened screen
DEAD_DEG = 6.0               # a needle this close to upright is left alone
LEAD_S = 0.25                # act on where the needle will be this far ahead


@dataclass
class Gauge:
    """The gauge's pivot and radius, in pixels of the picture find() was given."""
    x: float
    y: float
    r: float


def _hsv(rgb, red_sat: int = 140):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    vivid = (s > 140) & (v > 60)
    return (vivid & (s > red_sat) & ((h <= 8) | (h >= 172)),       # red
            vivid & (h >= 16) & (h <= 32),         # yellow
            vivid & (h >= 42) & (h <= 80))         # green


def find(img: np.ndarray) -> Gauge | None:
    """The gauge in a picture of the whole window, or None."""
    if cv2 is None:
        return None
    full_h, full_w = img.shape[:2]
    x0, x1, y0 = int(full_w * SEARCH_X[0]), int(full_w * SEARCH_X[1]), int(full_h * SEARCH_Y)
    scale = min(1.0, SCAN_H / full_h)
    small = cv2.resize(img[y0:, x0:x1], None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    # Scenery as red as the gauge's ends (wood, or the screen reddening as the nuke tips) runs
    # into them, so look again keeping only ever stronger reds.
    mean = small.reshape(-1, 3).mean(axis=0)
    reddened = mean[0] > 1.25 * max(mean[1], 1.0)
    for tint in (0.0,) + (TINTS if reddened else ()):
        clear = small if not tint else _untint(small, tint)
        for red_sat in RED_SATS:
            gauge = _find_in(*_hsv(clear, red_sat), full_h * scale)
            if gauge is not None:
                return Gauge(x0 + gauge.x / scale, y0 + gauge.y / scale, gauge.r / scale)
    return None


def _untint(rgb, tint: float):
    """The picture with this much of a red wash taken off it."""
    wash = np.array([200.0, 0.0, 0.0]) * tint
    return np.clip((rgb - wash) / (1.0 - tint), 0, 255).astype(np.uint8)


def _find_in(red, yellow, green, h: float) -> Gauge | None:
    n, _, stats, centres = cv2.connectedComponentsWithStats(red.astype(np.uint8), 8)
    blobs = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > (0.02 * h) ** 2]
    for a in blobs:
        for b in blobs:
            apart = centres[b][0] - centres[a][0]
            area_a, area_b = stats[a, cv2.CC_STAT_AREA], stats[b, cv2.CC_STAT_AREA]
            if (not 0.2 * h < apart < 0.6 * h or abs(centres[a][1] - centres[b][1]) > 0.04 * h
                    or not 0.5 < area_a / area_b < 2.0):
                continue
            left = stats[a, cv2.CC_STAT_LEFT]
            right = stats[b, cv2.CC_STAT_LEFT] + stats[b, cv2.CC_STAT_WIDTH]
            r = (right - left) / 2
            px = left + r
            py = max(stats[i, cv2.CC_STAT_TOP] + stats[i, cv2.CC_STAT_HEIGHT] for i in (a, b))
            gauge = Gauge(px, py, r)
            if (_ring_share(green, gauge, -20, 20) > 0.6
                    and _ring_share(yellow, gauge, -52, -40) > 0.5
                    and _ring_share(yellow, gauge, 40, 52) > 0.5):
                return gauge
    return None


def _ring_points(gauge: Gauge, shape, lo: float, hi: float, radii=(0.68, 0.76, 0.84)):
    deg = np.radians(np.arange(lo, hi + 1, 2.0))
    r = np.asarray(radii)[:, None] * gauge.r
    xs = np.clip(np.rint(gauge.x + r * np.sin(deg)).astype(int), 0, shape[1] - 1)
    ys = np.clip(np.rint(gauge.y - r * np.cos(deg)).astype(int), 0, shape[0] - 1)
    return ys, xs


def _ring_share(mask, gauge: Gauge, lo: float, hi: float) -> float:
    return float(mask[_ring_points(gauge, mask.shape, lo, hi)].mean())


def _crop(img, gauge: Gauge):
    x0, y0 = max(int(gauge.x - gauge.r), 0), max(int(gauge.y - gauge.r), 0)
    crop = img[y0:int(gauge.y) + 1, x0:int(gauge.x + gauge.r) + 1]
    return crop, Gauge(gauge.x - x0, gauge.y - y0, gauge.r)


def showing(img: np.ndarray, gauge: Gauge) -> bool:
    """Is the gauge found earlier still there? Holds up under the red tint of a bad balance."""
    crop, g = _crop(img, gauge)
    # Any vivid colour from red to green: a red wash turns the yellow orange and the green olive.
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    colour = (s > 140) & (v > 60) & ((h <= 80) | (h >= 172))
    return (_ring_share(colour, g, -80, -65) > 0.6 and _ring_share(colour, g, 65, 80) > 0.6
            and _ring_share(colour, g, -20, 20) > 0.5)


def needle(img: np.ndarray, gauge: Gauge) -> float | None:
    """The needle's angle in degrees from upright (negative is left), or None if not seen."""
    crop, g = _crop(img, gauge)
    ys, xs = np.nonzero((crop.min(axis=2) > 80) & (crop.max(axis=2) > 200))
    dx, dy = xs - g.x, g.y - ys
    dist = np.hypot(dx, dy)
    on_ring = (dist > 0.56 * g.r) & (dist < 0.95 * g.r) & (dy > 0)
    if on_ring.sum() < max(4, (0.02 * g.r) ** 2):
        return None
    angles = np.degrees(np.arctan2(dx[on_ring], dy[on_ring]))
    counts, edges = np.histogram(angles, bins=45, range=(-90, 90))
    best = edges[counts.argmax()] + 2
    return float(angles[np.abs(angles - best) <= 6].mean())


class Balancer:
    """Which key to hold ("q", "e" or None), given the needle's angle over time."""

    def __init__(self) -> None:
        self.last: tuple[float, float] | None = None     # angle, time
        self.rate = 0.0                                  # degrees per second, smoothed

    def update(self, angle: float, t: float) -> str | None:
        if self.last is not None and t > self.last[1]:
            self.rate += 0.5 * ((angle - self.last[0]) / (t - self.last[1]) - self.rate)
        self.last = (angle, t)
        ahead = angle + LEAD_S * self.rate
        if not math.isfinite(ahead) or abs(ahead) <= DEAD_DEG:
            return None
        return "e" if ahead < 0 else "q"
