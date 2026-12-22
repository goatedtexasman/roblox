"""Screen capture and reel-minigame detection for the Fisch macro.

All images are numpy uint8 arrays shaped (h, w, 3) in RGB order.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Sequence

import numpy as np

from config import Config

# Fish runs wider than this fraction of the region are treated as false positives.
MAX_FISH_FRAC = 0.35
# Gaps in the bar up to this fraction of the region width are always bridged.
BAR_GAP_FRAC = 0.08
# Extra px allowed on top of the fish run width when bridging a gap the fish hides.
FISH_GAP_PAD = 4
# Smallest plausible bar width: max(MIN_BAR_PX, MIN_BAR_FRAC * width).
MIN_BAR_PX = 3
MIN_BAR_FRAC = 0.015
# Smallest plausible fish width in px.
MIN_FISH_PX = 2


# --------------------------------------------------------------------------- capture

class Grabber:
    """Screen grabber backed by mss. One mss instance is created lazily per thread,
    so a single Grabber may be shared between threads (or create one per thread)."""

    def __init__(self) -> None:
        self._local = threading.local()

    def _sct(self):
        sct = getattr(self._local, "sct", None)
        if sct is None:
            import mss  # imported lazily so detection code works without a display
            factory = getattr(mss, "MSS", None) or mss.mss  # mss.mss deprecated in 10.x
            sct = factory()
            self._local.sct = sct
        return sct

    def grab(self, rect: tuple[int, int, int, int]) -> np.ndarray:
        """Capture absolute screen rect (left, top, w, h) -> contiguous RGB uint8 (h, w, 3)."""
        left, top, w, h = (int(v) for v in rect)
        shot = self._sct().grab({"left": left, "top": top, "width": w, "height": h})
        bgra = np.frombuffer(shot.bgra, dtype=np.uint8).reshape(shot.height, shot.width, 4)
        return np.ascontiguousarray(bgra[:, :, 2::-1])

    def close(self) -> None:
        """Close this thread's mss instance (others close when their threads end)."""
        sct = getattr(self._local, "sct", None)
        if sct is not None:
            try:
                sct.close()
            finally:
                self._local.sct = None


# --------------------------------------------------------------------------- masks

def _as_i16(img: np.ndarray) -> np.ndarray:
    return img.astype(np.int16, copy=False)


def _mask_i16(img16: np.ndarray, rgb: Sequence[int], tol: int) -> np.ndarray:
    target = np.asarray(rgb[:3], dtype=np.int16)
    diff = np.abs(img16 - target)
    tol = int(tol)
    # Per-channel slices beat diff.max(axis=2) by ~2x on small images.
    return (diff[:, :, 0] <= tol) & (diff[:, :, 1] <= tol) & (diff[:, :, 2] <= tol)


def color_mask(img: np.ndarray, rgb: Sequence[int], tol: int) -> np.ndarray:
    """bool (h, w): True where max |channel - rgb| <= tol."""
    return _mask_i16(_as_i16(img), rgb, tol)


# --------------------------------------------------------------------------- runs

def _runs(cols: np.ndarray) -> np.ndarray:
    """Contiguous True runs of a 1-D bool array as an (n, 2) int array of
    inclusive [start, end] column indices."""
    if not cols.any():
        return np.empty((0, 2), dtype=np.intp)
    padded = np.concatenate(([False], cols, [False])).view(np.int8)
    edges = np.flatnonzero(np.diff(padded))
    return np.column_stack((edges[0::2], edges[1::2] - 1))


@dataclass
class ReelState:
    width: int                      # region width in px
    fish_x: float | None            # px from region left
    bar_left: float | None          # leftmost bar column (inclusive)
    bar_right: float | None         # rightmost bar column (inclusive)

    @property
    def bar_center(self) -> float | None:
        if self.bar_left is None or self.bar_right is None:
            return None
        return (self.bar_left + self.bar_right) / 2.0


def _find_fish(fish_cols: np.ndarray, width: int) -> tuple[float | None, tuple[int, int] | None]:
    runs = _runs(fish_cols)
    if len(runs) == 0:
        return None, None
    lens = runs[:, 1] - runs[:, 0] + 1
    ok = (lens >= MIN_FISH_PX) & (lens <= MAX_FISH_FRAC * width)
    if not ok.any():
        return None, None
    runs, lens = runs[ok], lens[ok]
    s, e = runs[int(np.argmax(lens))]
    return (s + e) / 2.0, (int(s), int(e))


def _find_bar(bar_cols: np.ndarray, width: int,
              fish_run: tuple[int, int] | None) -> tuple[float | None, float | None]:
    runs = _runs(bar_cols)
    if len(runs) == 0:
        return None, None
    base_gap = BAR_GAP_FRAC * width
    if fish_run is not None:
        fs, fe = fish_run
        fish_gap = (fe - fs + 1) + FISH_GAP_PAD
    merged: list[list[int]] = [[int(runs[0, 0]), int(runs[0, 1])]]
    for s, e in runs[1:]:
        prev = merged[-1]
        gap = int(s) - prev[1] - 1
        bridge = gap <= base_gap
        if not bridge and fish_run is not None:
            # A larger gap is fine if the fish is what is hiding the bar there.
            g0, g1 = prev[1] + 1, int(s) - 1
            bridge = gap <= fish_gap and fs <= g1 + 2 and fe >= g0 - 2
        if bridge:
            prev[1] = int(e)
        else:
            merged.append([int(s), int(e)])
    best = max(merged, key=lambda r: r[1] - r[0])
    if best[1] - best[0] + 1 < max(MIN_BAR_PX, MIN_BAR_FRAC * width):
        return None, None
    return float(best[0]), float(best[1])


def bar_mask(img: np.ndarray, cfg: Config, img16: np.ndarray | None = None) -> np.ndarray:
    """Pixels that belong to the player bar.

    "bright" mode (default): any pixel whose brightest channel is at least cfg.bar_min_bright.
    The track is dark and see-through, while the bar is bright in every rod's colours seen so far
    (white, lavender, blue), and some rods change the colour during the reel (Luminescent Oath
    goes from white to deep blue). "white" mode: only the regular white bar - every channel at
    least cfg.white_min and the channels close together (so pink sand, blue bars and coloured
    effects don't count). "color" mode: within cfg.bar_tol of cfg.bar_color.
    """
    mode = getattr(cfg, "bar_mode", "bright")
    if mode == "color":
        return _mask_i16(_as_i16(img) if img16 is None else img16, cfg.bar_color, cfg.bar_tol)
    if mode == "white":
        # Per-channel minimum/maximum: ~10x faster than img.min(axis=2) on a thin strip.
        r, g, b = img[:, :, 0], img[:, :, 1], img[:, :, 2]
        lo = np.minimum(np.minimum(r, g), b)
        hi = np.maximum(np.maximum(r, g), b)
        return (lo >= int(cfg.white_min)) & ((hi - lo) <= int(cfg.white_spread))
    lim = int(cfg.bar_min_bright)
    return (img[:, :, 0] >= lim) | (img[:, :, 1] >= lim) | (img[:, :, 2] >= lim)


def analyze_reel(img: np.ndarray, cfg: Config) -> ReelState | None:
    """Detect fish and player bar in a reel_region capture. None if neither is visible."""
    h, w = img.shape[:2]
    if h == 0 or w == 0:
        return None
    min_px = max(1, min(int(cfg.min_pixels), h))
    img16 = _as_i16(img)
    fish_mask = _mask_i16(img16, cfg.fish_color, cfg.fish_tol)
    fish_cols = np.count_nonzero(fish_mask, axis=0) >= min_px
    bar_count = np.count_nonzero(bar_mask(img, cfg, img16) & ~fish_mask, axis=0)
    bar_cols = bar_count >= min_px

    fish_x, fish_run = _find_fish(fish_cols, w)
    if fish_run is not None:
        # The fish icon is drawn over the bar and hides most of those columns:
        # any bar pixel peeking out above/below the fish counts there.
        s, e = fish_run
        bar_cols[s:e + 1] |= bar_count[s:e + 1] > 0
    bar_left, bar_right = _find_bar(bar_cols, w, fish_run)
    if fish_x is None and bar_left is None:
        return None
    if getattr(cfg, "bar_mode", "bright") != "color":
        # In bright mode the reel only counts as on screen when there is a bar AND the rest of
        # the track is dark. When the UI fades out after a catch, bright ground shows through
        # the strip and would otherwise look like a bar spanning the whole track.
        if bar_left is None:
            return None
        if bar_right - bar_left + 1 >= 0.95 * w:
            return None          # bright ground right across the strip: the UI has gone
        # Typical brightness of each column (median over the rows, so the track's light top
        # edge or a passing effect in one row doesn't count).
        colmax = np.median(img.max(axis=2), axis=0)
        outside = np.ones(w, bool)
        outside[int(bar_left):int(bar_right) + 1] = False
        if fish_run is not None:
            outside[fish_run[0]:fish_run[1] + 1] = False
        if outside.sum() >= 0.1 * w and (colmax[outside] < cfg.track_max_bright).mean() < 0.6:
            return None
    return ReelState(width=w, fish_x=fish_x, bar_left=bar_left, bar_right=bar_right)


def find_color_blob(img: np.ndarray, rgb, tol: int, min_pixels: int) -> tuple[int, int] | None:
    """Centroid (x, y) of pixels matching rgb within tol; None if fewer than min_pixels."""
    mask = color_mask(img, rgb, tol)
    n = int(np.count_nonzero(mask))
    if n == 0 or n < min_pixels:
        return None
    ys, xs = np.nonzero(mask)
    return int(round(float(xs.mean()))), int(round(float(ys.mean())))
