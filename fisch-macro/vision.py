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
# Smallest plausible bar width: max(MIN_BAR_PX, MIN_BAR_FRAC * width). Very negative Control
# (Tryhard Rod) shrinks the bar to about 1% of the track, ~7 px on a 711 px strip.
MIN_BAR_PX = 3
MIN_BAR_FRAC = 0.006
# A bar at least this fraction of the strip is only believed when the reel UI's end markers are
# on screen (analyze_reel's ui_present): bright ground showing through after a catch looks the same.
FULL_BAR_FRAC = 0.95
# The player bar is one solid block: at least this fraction of the columns between its ends must
# be bar (or fish line). Text drawn across the strip after a catch ("You just caught a ...",
# "Keep your catch streak going!") gets merged into a "bar" by the gap bridging but is mostly gaps
# (measured: real bars 0.74-1.0, median 0.99; catch text 0.03-0.22).
MIN_BAR_FILL = 0.5
# Smallest plausible fish width in px.
MIN_FISH_PX = 2
# ... except a single column that is fish colour over at least this share of the strip's height:
# a rod effect (a black/blue slash, seen with the Herculean rod) laid along the fish line can
# leave just a 1 px sliver of it, and the fish was lost for that moment.
SLIVER_MIN_HEIGHT = 0.7
# An auto-detected strip runs from marker to marker, so at each end it holds a narrow gap
# (~1-1.3% of the width: 9 of 712 px, 15 of 1420 px) where the game world shows through, not the
# track. Grey-blue stone there matches the fish line's colour (66,69,97 against 67,75,91) and
# was picked as the fish, so the bar was steered into the corner and the fish got away. A fish-
# colour run lying wholly inside this end zone is not the fish: the real line always reaches
# into the track. Same zone as autodetect's end zones for the bar.
FISH_END_ZONE_FRAC = 0.0155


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


# The fish line is nearly one exact colour: (65-71, 73-74, 86-93) on recordings. The see-through
# track over bright snow is (57-66, 67-76, 72-80), within a saved fish_tol of 18 of the line's
# (67,75,91), and its long patches at the track's ends were taken for the fish, so the bar was
# steered into a wall and the fish got away (tester's video, 2026-12-28). So a pixel within
# fish_tol must also keep most of the line's blue tint, which the track mostly lacks, and where
# some pixels are very close to the fish colour, only the columns around those count. (The line can
# be shaded, so closeness alone won't do: (73,69,85) after a screen freeze.)
FISH_CLOSE_TOL = 9
FISH_TINT_LOSS = 4          # blue minus green may be this much under the fish colour's
FISH_NEAR_PX = 3            # ... how far "around" is


def fish_colour_mask(img: np.ndarray, rgb: Sequence[int], tol: int,
                     img16: np.ndarray | None = None) -> np.ndarray:
    """bool (h, w): pixels of the fish line's colour (see FISH_CLOSE_TOL)."""
    img16 = _as_i16(img) if img16 is None else img16
    tint = img16[:, :, 2] - img16[:, :, 1]
    mask = _mask_i16(img16, rgb, tol) & (tint >= int(rgb[2]) - int(rgb[1]) - FISH_TINT_LOSS)
    close = mask & _mask_i16(img16, rgb, min(int(tol), FISH_CLOSE_TOL))
    cols = np.count_nonzero(close, axis=0) >= min(3, img.shape[0])
    if not cols.any():
        return mask
    near = cols.copy()
    for d in range(1, FISH_NEAR_PX + 1):
        near[d:] |= cols[:-d]
        near[:-d] |= cols[d:]
    return mask & near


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
    mark_x: float | None = None     # a spot the bar should cover too (Halibut Harpoon's "!")
    # Falling notes the bar should catch (Pinion's Aria): (x, seconds until it lands), next first.
    notes: tuple = ()
    follows: bool = False           # the fish goes where the bar goes: only the notes matter

    @property
    def bar_center(self) -> float | None:
        if self.bar_left is None or self.bar_right is None:
            return None
        return (self.bar_left + self.bar_right) / 2.0


def _find_fish(fish_cols: np.ndarray, width: int, end_zones: bool = False,
               tall_cols: np.ndarray | None = None
               ) -> tuple[float | None, tuple[int, int] | None]:
    """end_zones: the strip spans marker to marker (auto-detect), with world-showing gaps at
    its ends (see FISH_END_ZONE_FRAC). tall_cols: columns that are fish colour over most of the
    strip's height (see SLIVER_MIN_HEIGHT); such a column counts even alone."""
    runs = _runs(fish_cols)
    if len(runs) == 0:
        return None, None
    lens = runs[:, 1] - runs[:, 0] + 1
    wide = lens >= MIN_FISH_PX
    if tall_cols is not None:
        wide |= np.array([bool(tall_cols[s:e + 1].any()) for s, e in runs], bool)
    ok = wide & (lens <= MAX_FISH_FRAC * width)
    if end_zones:
        edge = max(2, int(round(FISH_END_ZONE_FRAC * width)))
        ok &= (runs[:, 1] >= edge) & (runs[:, 0] < width - edge)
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
    min_w = max(MIN_BAR_PX, MIN_BAR_FRAC * width)
    if best[1] - best[0] + 1 < min_w and fish_run is not None:
        # A tiny bar (very negative Control) can be almost hidden by the fish line drawn over it,
        # leaving a sliver on one side only: the bar continues under the fish.
        if best[0] - 2 <= fe and best[1] + 2 >= fs:
            best = [min(best[0], fs), max(best[1], fe)]
    if best[1] - best[0] + 1 < min_w:
        return None, None
    return float(best[0]), float(best[1])


def bar_mask(img: np.ndarray, cfg: Config, img16: np.ndarray | None = None,
             extra: bool = True) -> np.ndarray:
    """Pixels that belong to the player bar.

    "bright" mode (default): any pixel whose brightest channel is at least cfg.bar_min_bright.
    The track is dark and see-through, while the bar is bright in every rod's colours seen so far
    (white, lavender, blue), and some rods change the colour during the reel (Luminescent Oath
    goes from white to deep blue). "white" mode: only the regular white bar - every channel at
    least cfg.white_min and the channels close together (so pink sand, blue bars and coloured
    effects don't count). "color" mode: within cfg.bar_tol of cfg.bar_color.

    In every mode (unless extra=False), cfg.extra_bar_colors (within cfg.extra_bar_tolerance)
    count too: the bar turns dark
    red (82,40,38) while the fish is outside it, which is neither bright nor white.
    """
    mode = getattr(cfg, "bar_mode", "bright")
    if mode == "color":
        img16 = _as_i16(img) if img16 is None else img16
        mask = _mask_i16(img16, cfg.bar_color, cfg.bar_tol)
    elif mode == "white":
        # Per-channel minimum/maximum: ~10x faster than img.min(axis=2) on a thin strip.
        r, g, b = img[:, :, 0], img[:, :, 1], img[:, :, 2]
        lo = np.minimum(np.minimum(r, g), b)
        hi = np.maximum(np.maximum(r, g), b)
        mask = (lo >= int(cfg.white_min)) & ((hi - lo) <= int(cfg.white_spread))
    else:
        lim = int(cfg.bar_min_bright)
        mask = (img[:, :, 0] >= lim) | (img[:, :, 1] >= lim) | (img[:, :, 2] >= lim)
    colors = getattr(cfg, "extra_bar_colors", None) if extra else None
    if colors:
        img16 = _as_i16(img) if img16 is None else img16
        for rgb in colors:
            mask |= _mask_i16(img16, rgb, int(cfg.extra_bar_tolerance))
    return mask


# While the fish is outside it the bar turns into a dim see-through block whose colour depends on
# the rod and changes during the reel (Luminescent Oath, measured: 77,50,45 -> 76,39,38; olive
# too), over a nearly black track (~10).
DIM_BAR_CONTRAST = 25        # brightest channel, above the empty track's
DIM_BAR_SAME = 14            # columns this close to the block's own colour belong to it
DIM_BAR_MIN_FRAC = 0.03


def _find_dim_bar(img: np.ndarray, cfg: Config, fish_run: tuple[int, int] | None
                  ) -> tuple[float | None, float | None]:
    """The dimmed bar, whatever its colour: the widest flat block clearly lighter than the track.
    Only for a strip whose end markers are on screen: without the UI, ground looks like this."""
    w = img.shape[1]
    col = np.median(img, axis=0)                     # typical colour of each column
    top = col.max(axis=1)
    base = float(np.percentile(top, 20))             # the empty track
    if base > 60:
        return None, None                            # no dark track to stand out from
    edge = max(2, int(round(FISH_END_ZONE_FRAC * w)))
    lit = (top >= base + DIM_BAR_CONTRAST) & (top < int(cfg.bar_min_bright))
    lit[:edge] = lit[w - edge:] = False              # the world shows through at the ends
    if fish_run is not None:
        lit[max(0, fish_run[0] - 2):fish_run[1] + 3] = False
    if np.count_nonzero(lit) < DIM_BAR_MIN_FRAC * w:
        return None, None
    main = np.median(col[lit], axis=0)
    same = lit & (np.abs(col - main).max(axis=1) <= DIM_BAR_SAME)
    left, right = _find_bar(same, w, fish_run)
    if left is None or right - left + 1 < DIM_BAR_MIN_FRAC * w:
        return None, None
    if same[int(left):int(right) + 1].mean() < 0.7:
        return None, None
    return left, right


def analyze_reel(img: np.ndarray, cfg: Config,
                 ui_present: bool | None = None) -> ReelState | None:
    """Detect fish and player bar in a reel_region capture. None if neither is visible.

    ui_present: whether the reel UI's end markers are on screen (markers_present), or None when
    that is unknown. With True, a bar spanning (nearly) the whole strip is a real bar (Control
    0.65 and up: Cinder Block Rod, Dave Rod, Control enchantments); otherwise such a bar is taken
    for bright ground showing through after the UI has gone.
    """
    h, w = img.shape[:2]
    if h == 0 or w == 0:
        return None
    min_px = max(1, min(int(cfg.min_pixels), h))
    img16 = _as_i16(img)
    fish_mask = fish_colour_mask(img, cfg.fish_color, cfg.fish_tol, img16)
    fish_count = np.count_nonzero(fish_mask, axis=0)
    fish_cols = fish_count >= min_px
    tall_cols = fish_count >= max(min_px, int(np.ceil(SLIVER_MIN_HEIGHT * h)))
    # Once the end markers are known to be gone, the extra (dark red) colours no longer count:
    # brown ground behind a faded UI is close to them.
    bar_count = np.count_nonzero(bar_mask(img, cfg, img16, extra=ui_present is not False)
                                 & ~fish_mask, axis=0)
    bar_cols = bar_count >= min_px
    if ui_present is not None:
        # Bright ground in the end zones' gaps (see FISH_END_ZONE_FRAC) is not bar: bridged to a
        # bar near the wall, it moved the bar's read edge out to the wall. A real bar against the
        # wall reaches past the zone and is kept.
        edge = max(2, int(round(FISH_END_ZONE_FRAC * w)))
        for s, e in _runs(bar_cols):
            if e < edge or s >= w - edge:
                bar_cols[s:e + 1] = False

    # ui_present is given only for an auto-detected (marker to marker) strip.
    fish_x, fish_run = _find_fish(fish_cols, w, end_zones=ui_present is not None,
                                  tall_cols=tall_cols)
    if fish_run is not None:
        # The fish icon is drawn over the bar and hides most of those columns:
        # any bar pixel peeking out above/below the fish counts there.
        s, e = fish_run
        bar_cols[s:e + 1] |= bar_count[s:e + 1] > 0
    bar_left, bar_right = _find_bar(bar_cols, w, fish_run)
    if bar_left is not None:
        span = slice(int(bar_left), int(bar_right) + 1)
        filled = bar_cols[span] | fish_cols[span]
        if filled.mean() < MIN_BAR_FILL:
            bar_left = bar_right = None          # scattered bright bits (text), not a bar
    if ui_present and (bar_left is None or bar_right - bar_left + 1 < 0.1 * w):
        # No bar, or only something small: a rod's bright slash beside the fish line passes for
        # a tiny bar just when the real one is dimmed.
        dim_left, dim_right = _find_dim_bar(img, cfg, fish_run)
        if dim_left is not None and (bar_left is None
                                     or dim_right - dim_left > 2 * (bar_right - bar_left)):
            bar_left, bar_right = dim_left, dim_right
    if fish_x is None and bar_left is None:
        return None
    if getattr(cfg, "bar_mode", "bright") != "color":
        # In bright mode the reel only counts as on screen when there is a bar AND the rest of
        # the track is dark. When the UI fades out after a catch, bright ground shows through
        # the strip and would otherwise look like a bar spanning the whole track.
        if bar_left is None:
            return None
        if bar_right - bar_left + 1 >= FULL_BAR_FRAC * w:
            if ui_present:
                return ReelState(width=w, fish_x=fish_x, bar_left=bar_left, bar_right=bar_right)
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


def reel_in_view(img: np.ndarray, st: ReelState | None, cfg: Config) -> bool:
    """Is the reel plainly on this strip, whatever the end markers say? True when st has a bar and
    a fish line that runs (nearly) the strip's full height. What shows through after a catch (text,
    the caught fish's model, ground) has no such line for more than a few frames."""
    if st is None or st.fish_x is None or st.bar_left is None:
        return False
    x = int(st.fish_x)
    near = fish_colour_mask(img[:, max(0, x - 1):x + 2], cfg.fish_color, cfg.fish_tol)
    return bool(near.mean(axis=0).max() >= SLIVER_MIN_HEIGHT)


def find_color_blob(img: np.ndarray, rgb, tol: int, min_pixels: int) -> tuple[int, int] | None:
    """Centroid (x, y) of pixels matching rgb within tol; None if fewer than min_pixels."""
    mask = color_mask(img, rgb, tol)
    n = int(np.count_nonzero(mask))
    if n == 0 or n < min_pixels:
        return None
    ys, xs = np.nonzero(mask)
    return int(round(float(xs.mean()))), int(round(float(ys.mean())))


# --------------------------------------------------------------------------- reel UI end markers
#
# Two small triangles sit just outside the ends of the reel track, mirror images of each other.
# They are the most reliable sign that the reel UI is still on screen: the bar itself can cover
# the whole track (high Control), and once the UI has gone, bright ground looks just like that.
# Their colour is not reliable (Luminescent Oath turns them green mid-reel) and neither is the
# ground behind them, so markers_present() checks their shape instead: a flat-coloured blob of
# the shape seen while they were brown, standing out from the background above and below it, the
# same colour on both sides.

MARKER_COLOR = (97, 59, 51)   # as autodetect.MARKER_COLOR (autodetect imports this module)
MARKER_TOL = 30               # looser than autodetect's: scaling and compression soften edges
MARKER_PAD = 2                # px of background kept around each marker box
MARKER_MIN_PX = 6             # a usable reference shape has at least this many marker pixels
MARKER_MIN_CONTRAST = 30      # marker vs. background above and below it (max channel difference)
# ... once their shape is known. Fading from brown to green (Luminescent Oath) the markers pass
# through an olive that hardly stands out from grey-blue stone: measured 28-29 in the middle of
# reels, which ended them with the fish still on the line. After a catch it is about 20 or less.
MARKER_KNOWN_CONTRAST = 24
MARKER_SAME_TOL = 28          # marker pixels within this of their mean colour ...
MARKER_MIN_SAME = 0.75        # ... at least this fraction of them: one flat colour
MARKER_MAX_SIDE_DIFF = 45     # left and right markers are always the same colour
MARKER_MIN_MIRROR = 0.6       # overlap of the left marker with the mirrored right one
MARKER_MIN_RELEARN = 0.8      # MarkerWatch: a fresh shape needs this much of the old one's pixels


@dataclass
class MarkerShape:
    """Where a marker is within its crop: flat pixel indices into a crop of `size`."""
    size: tuple[int, int]     # (h, w) of the crop
    inside: np.ndarray        # marker pixels, edges trimmed
    above: np.ndarray         # background pixels above the marker's middle row
    below: np.ndarray         # ... and below it

    def __post_init__(self) -> None:
        # All three in one index array: one gather per frame.
        self.all = np.concatenate((self.inside, self.above, self.below))


def marker_boxes(markers: Sequence[int], pad: int = MARKER_PAD
                 ) -> tuple[tuple[int, int, int, int], tuple[int, int, int, int]]:
    """cfg.reel_markers [lx0, lx1, rx0, rx1, y0, y1] (inclusive) -> the (x, y, w, h) rects of the
    left and right marker crops, each grown by pad px of background."""
    lx0, lx1, rx0, rx1, y0, y1 = (int(v) for v in markers)
    h = y1 - y0 + 1 + 2 * pad
    return ((lx0 - pad, y0 - pad, lx1 - lx0 + 1 + 2 * pad, h),
            (rx0 - pad, y0 - pad, rx1 - rx0 + 1 + 2 * pad, h))


def _erode(m: np.ndarray) -> np.ndarray:
    """4-neighbourhood erosion (beyond the edge counts as set)."""
    out = m.copy()
    out[1:] &= m[:-1]
    out[:-1] &= m[1:]
    out[:, 1:] &= m[:, :-1]
    out[:, :-1] &= m[:, 1:]
    return out


def _dilate(m: np.ndarray) -> np.ndarray:
    out = m.copy()
    out[1:] |= m[:-1]
    out[:-1] |= m[1:]
    out[:, 1:] |= m[:, :-1]
    out[:, :-1] |= m[:, 1:]
    return out


def _marker_mask(crop: np.ndarray) -> np.ndarray:
    return color_mask(crop, MARKER_COLOR, MARKER_TOL)


def _marker_shape(m: np.ndarray) -> MarkerShape | None:
    """m: marker-coloured pixels of a crop."""
    if int(np.count_nonzero(m)) < MARKER_MIN_PX:
        return None
    inside = _erode(m)
    if int(np.count_nonzero(inside)) < 4:
        inside = m                                   # thin marker (small window): keep it all
    bg = ~_dilate(m)                                 # background, one px clear of the marker
    counts = np.count_nonzero(m, axis=1)
    rows = np.arange(m.shape[0])
    mid = float((rows * counts).sum()) / float(counts.sum())
    above, below = bg & (rows < mid)[:, None], bg & (rows > mid)[:, None]
    if np.count_nonzero(above) < 3 or np.count_nonzero(below) < 3:
        return None                                  # no room to compare with the background
    return MarkerShape(m.shape, np.flatnonzero(inside), np.flatnonzero(above),
                       np.flatnonzero(below))


def marker_shapes(left: np.ndarray, right: np.ndarray
                  ) -> tuple[MarkerShape, MarkerShape] | None:
    """Learn the markers' shapes from crops (see marker_boxes) taken while they are their usual
    brown, as when the reel starts. None unless both are visible and mirror images of each other."""
    lm = _marker_mask(left)
    sl = _marker_shape(lm)
    if sl is None:
        return None
    rm = _marker_mask(right)
    sr = _marker_shape(rm)
    if sr is None:
        return None
    rf = rm[:, ::-1]                                 # mirrored: outer edge at column 0 on both
    h, w = min(lm.shape[0], rf.shape[0]), min(lm.shape[1], rf.shape[1])
    a, b = lm[:h, :w], rf[:h, :w]
    na, nb = int(np.count_nonzero(a)), int(np.count_nonzero(b))
    if not na or not nb:
        return None
    if (np.count_nonzero(a & _dilate(b)) < MARKER_MIN_MIRROR * na
            or np.count_nonzero(b & _dilate(a)) < MARKER_MIN_MIRROR * nb):
        return None
    return sl, sr


def _marker_colour(crop: np.ndarray, shape: MarkerShape,
                   contrast: int = MARKER_MIN_CONTRAST) -> np.ndarray | None:
    """Mean colour of the marker if it is there: flat, and unlike the background around it."""
    if crop.shape[:2] != shape.size:
        return None
    px = crop.reshape(-1, 3).take(shape.all, axis=0).astype(np.float32)
    n_in, n_up = shape.inside.size, shape.above.size
    inner = px[:n_in]
    c = inner.mean(axis=0)
    if (np.abs(inner - c).max(axis=1) <= MARKER_SAME_TOL).mean() < MARKER_MIN_SAME:
        return None
    if (np.abs(px[n_in:n_in + n_up].mean(axis=0) - c).max() < contrast
            or np.abs(px[n_in + n_up:].mean(axis=0) - c).max() < contrast):
        return None
    return c


def markers_present(left: np.ndarray, right: np.ndarray,
                    shapes: tuple[MarkerShape, MarkerShape] | None = None,
                    contrast: int = MARKER_MIN_CONTRAST) -> bool:
    """Are the reel UI's end markers on screen? left/right: crops of the marker boxes (see
    marker_boxes). shapes: from marker_shapes() on earlier crops; None learns them from these
    crops, so the markers must then be brown."""
    if shapes is None:
        shapes = marker_shapes(left, right)
        if shapes is None:
            return False
    cl = _marker_colour(left, shapes[0], contrast)
    if cl is None:
        return False
    cr = _marker_colour(right, shapes[1], contrast)
    return cr is not None and float(np.abs(cl - cr).max()) <= MARKER_MAX_SIDE_DIFF


class MarkerWatch:
    """markers_present() frame after frame, remembering the markers' shapes from frames where
    they are brown (the reel's start), so they are still recognised after a rod recolours them
    (Luminescent Oath turns them green).

    The shapes are learnt again every `relearn` frames while the markers are brown (the UI may
    still have been sliding into place the first time) and whenever the check fails, but a fresh
    shape only replaces a working one if it is about as big: while Luminescent Oath fades the
    markers from brown to green, only part of each marker is still within MARKER_TOL of brown for
    a few seconds, and a shape learnt from that part (whose "background" is the rest of the
    marker) never matches again, so the reel UI looked gone half-way through every reel."""

    def __init__(self, relearn: int = 15) -> None:
        self.relearn = relearn
        self.shapes: tuple[MarkerShape, MarkerShape] | None = None
        self._age = 0

    def reset(self) -> None:
        self.shapes = None
        self._age = 0

    def update(self, left: np.ndarray, right: np.ndarray) -> bool:
        sh = self.shapes
        if sh is not None and (sh[0].size != left.shape[:2] or sh[1].size != right.shape[:2]):
            sh = self.shapes = None                  # the boxes changed size: start again
        self._age += 1
        ok = sh is not None and markers_present(left, right, sh, MARKER_KNOWN_CONTRAST)
        if ok and self._age < self.relearn:
            return True
        fresh = marker_shapes(left, right)
        if fresh is not None and markers_present(left, right, fresh) and (
                not ok or (fresh[0].inside.size >= MARKER_MIN_RELEARN * sh[0].inside.size
                           and fresh[1].inside.size >= MARKER_MIN_RELEARN * sh[1].inside.size)):
            self.shapes, self._age = fresh, 0
            return True
        if ok:
            self._age = 0                            # keep the shapes; look again later
        return ok


# --------------------------------------------------------------------------- Pinion's Aria UI
# Pinion's Aria draws its own reel: a light, see-through track (grey-green at the left fading to
# lavender, ~(168,165,200)), a glowing bar (cyan at its ends, pink in the middle, always blue
# >= 245) that stands a little taller than the track, and the fish as a stick (cyan at the top,
# lavender lower down) with a feather icon above it. There are no brown end markers, and the
# track is as bright as a normal bar, so the usual reading takes the whole track for the bar.
# Its strip (autodetect.detect_aria_ui) starts one cap (ARIA_CAP_FRAC of the track's width, 7 of
# 690 px) above the bar's top and runs 4 caps down:
#   rows [0, c): above the bar, where only the stick's cyan top shows: the fish;
#   rows [c, 2c): the bar's part above the track, over the dark game world. With the fish outside
#     it the bar turns a dull grey and mauve, no brighter than the scenery can be, but its pale
#     outline stays: the top edge runs the whole width of the bar;
#   rows [2c+2, 4c): inside the track, to tell when the reel has gone.
ARIA_CAP_FRAC = 0.0095          # cap zone height as a fraction of the track width (7 of 690 px)


ARIA_GAP = 0.06                 # the outline may be hidden over this much (track widths)
ARIA_GOLD_GAP = 0.25            # ... or this much behind a shooting star


def aria_track_mask(img: np.ndarray) -> np.ndarray:
    """The empty Pinion's Aria track (grey-green to lavender)."""
    i = _as_i16(img)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return ((b >= 170) & (b <= 220) & (r >= 125) & (r <= 195) & (g >= 125) & (g <= 205)
            & (b >= r - 5))


def aria_bar_mask(img: np.ndarray) -> np.ndarray:
    """The Pinion's Aria bar: strongly blue, not white (text, the progress bar)."""
    i = _as_i16(img)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return (b >= 235) & (r >= 140) & (r <= 225) & (g >= 140) & (g <= 235)


def aria_edge_mask(img: np.ndarray) -> np.ndarray:
    """The Pinion's Aria bar above the track: its pale outline, and all of it while it glows."""
    i = _as_i16(img)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return (b >= 225) & (g >= 180) & (r >= 140)


def aria_gold_mask(img: np.ndarray) -> np.ndarray:
    """The glow of a shooting star."""
    i = _as_i16(img)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return (r >= 150) & (g >= 130) & (r >= b + 10)


def aria_fish_mask(img: np.ndarray) -> np.ndarray:
    """The cyan top of the Pinion's Aria fish stick."""
    i = _as_i16(img)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return (g >= 190) & (b >= 215) & (r <= 185) & (g - r >= 30)


def analyze_aria(img: np.ndarray) -> ReelState | None:
    """Fish and bar in a Pinion's Aria strip (see above). None once the track is gone."""
    h, w = img.shape[:2]
    c = h // 4
    if c < 2 or w < 50:
        return None
    body = img[2 * c + 2:]
    if body.shape[0] < 2:
        return None
    # The track (or the bar on it) is light all along: the game world behind it is not.
    light = np.median(body.min(axis=2), axis=0) >= 110
    if light.mean() < 0.6:
        return None                                  # no track here: the reel has gone
    above = img[c:2 * c]
    bar_cols = aria_edge_mask(above).any(axis=0)
    fish_x = None
    fish_cols = np.count_nonzero(aria_fish_mask(img[:c]), axis=0) >= 1
    runs = _runs(fish_cols)
    if len(runs):
        lens = runs[:, 1] - runs[:, 0] + 1
        ok = lens <= max(4, 0.03 * w)                # the stick is ~6 of 690 px
        if ok.any():
            s, e = runs[ok][int(np.argmax(lens[ok]))]
            fish_x = (s + e) / 2.0
            # The stick shows in the band too: away from the bar it is not bar (inside the bar
            # it is, with bar on both sides).
            pad = max(3, int(0.006 * w))
            a, b = max(0, int(s) - pad), min(w - 1, int(e) + pad)
            inside = (a > 0 and bar_cols[a - 1]) and (b < w - 1 and bar_cols[b + 1])
            bar_cols[a:b + 1] = bool(inside)
    # A shooting star's gold glow, or a note passing, can hide a piece of the outline: bar on
    # both sides of a short gap (or of a longer gold one) is one bar.
    gold = aria_gold_mask(above).any(axis=0)
    lit = _runs(bar_cols)
    for (_, a), (b, _) in zip(lit, lit[1:]):
        gap = b - a - 1
        if gap <= ARIA_GAP * w or (gap <= ARIA_GOLD_GAP * w and gold[a + 1:b].mean() > 0.5):
            bar_cols[a + 1:b] = True
    bar_left, bar_right = _find_bar(bar_cols, w, None)
    if bar_left is None:
        return None
    return ReelState(width=w, fish_x=fish_x, bar_left=bar_left, bar_right=bar_right)


# --------------------------------------------------------------------------- Halibut Harpoon UI
# Halibut Harpoon draws its own reel: a purple track (42,30,111) with a wavy line along its middle
# in a gold frame, a lighter purple bar (82,63,156), and the fish as a black dagger with a white
# fish above it. Before each volley of harpoons a flashing blue "!" bubble stands above the track
# for a second where they will land; they only count with both the fish and that spot in the bar.
# All sizes are fractions of the track's width (690 px in the recording they were measured on).
HAL_ABOVE = 58 / 690            # the bubble's rows start this far above the track's middle row
# The strip reaches this much further up, and this far below the middle row, so the track can be
# found in it on every frame: it slides in and overshoots a little before it settles.
HAL_PAD = 14 / 690
HAL_BELOW = 28 / 690
HAL_BUBBLE_D = 38 / 690         # the bubble's diameter


def _hal_rows(w: int) -> tuple[int, int]:
    """(rows above, rows below) the track's middle row in a strip w wide."""
    return int(round((HAL_ABOVE + HAL_PAD) * w)), int(round(HAL_BELOW * w))


def halibut_mask(img: np.ndarray) -> np.ndarray:
    """The purple Halibut Harpoon track, its wavy line and the bar."""
    i = _as_i16(img)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return ((b >= 95) & (b - r >= 50) & (b - g >= 65) & (r - g >= 4) & (r - g <= 32)
            & (r >= 30) & (r <= 115))


def halibut_gold_mask(img: np.ndarray) -> np.ndarray:
    """The gold frame around the Halibut Harpoon track."""
    i = _as_i16(img)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return (r >= 125) & (r - b >= 50) & (g - b >= 20) & (r - g >= 10)


def halibut_bubble_mask(img: np.ndarray) -> np.ndarray:
    """The "!" bubble's blue, in all the shades it flashes through."""
    i = _as_i16(img)
    r, g, b = i[:, :, 0], i[:, :, 1], i[:, :, 2]
    return ((b >= 95) & (r >= 28) & (r <= 90) & (abs(r - g) <= 20)
            & (2 * b >= 5 * np.maximum(r, g)))


def _find_bubble(band: np.ndarray, w: int) -> float | None:
    """Middle column of the "!" bubble in the rows it stands in, or None."""
    d = max(6, int(round(HAL_BUBBLE_D * w)))
    cols = np.count_nonzero(halibut_bubble_mask(band), axis=0)
    total = int(cols.sum())
    if total < 0.12 * d * band.shape[0]:
        return None
    # The window one bubble wide that holds the most of it. The fish can hide a side of the bubble:
    # several windows then hold all that shows, and the middle one is the best guess.
    csum = np.concatenate(([0], np.cumsum(np.pad(cols, d // 2))))
    sums = csum[d:] - csum[:-d]
    top = int(sums.max())
    if top < 0.7 * total:
        return None                                  # spread out: text or an effect
    best = np.flatnonzero(sums == top)
    x = (best[0] + best[-1]) / 2.0 + (d - 1) / 2.0 - d // 2
    return float(min(max(x, 0.0), w - 1.0))


def analyze_halibut(img: np.ndarray) -> ReelState | None:
    """Fish, bar and "!" bubble in a Halibut Harpoon strip. None once the track is gone."""
    h, w = img.shape[:2]
    if w < 200 or h < sum(_hal_rows(w)):
        return None
    # Where the track is now: its rows are purple from end to end.
    y0 = int(round(HAL_ABOVE * w)) - int(round(0.017 * w))
    on = np.flatnonzero(np.count_nonzero(halibut_mask(img[y0:, ::4]), axis=1) >= 0.12 * w)
    if on.size < 0.02 * w:
        return None
    above = y0 + int(on[0] + on[-1]) // 2
    img = img[max(0, above - int(round(HAL_ABOVE * w))):]
    above = min(above, int(round(HAL_ABOVE * w)))
    # Rows of plain track and bar, clear of the wavy line in the middle and the frame.
    u = w / 690.0
    up = img[above - int(round(8 * u)):above - int(round(3 * u))]
    low = img[above + int(round(4 * u)):above + int(round(8 * u))]
    if not up.shape[0] or not low.shape[0]:
        return None
    rows = np.concatenate((up, low))
    purple = np.count_nonzero(halibut_mask(rows), axis=0) >= 0.6 * rows.shape[0]
    if purple.mean() < 0.5:
        return None                                  # no track here: the reel has gone
    col = np.median(rows, axis=0)
    track = np.abs(col - (42, 30, 111)).max(axis=1) <= 16
    # The fish: black from top to bottom. Falling harpoons are black too, but slant, and have no
    # white fish above them.
    dark = np.count_nonzero(up.max(axis=2) <= 45, axis=0) >= 0.6 * up.shape[0]
    runs = _runs(dark)
    fish_x = None
    fish_run = None
    if len(runs):
        lens = runs[:, 1] - runs[:, 0] + 1
        runs = runs[(lens >= max(1, 2 * u)) & (lens <= max(4, 0.03 * w))]
    icon = np.count_nonzero(img[:above - int(round(30 * u))].min(axis=2) >= 170, axis=0)
    if len(runs):
        pad = max(3, int(round(14 * u)))
        ldark = np.count_nonzero(low.max(axis=2) <= 60, axis=0) >= 0.6 * low.shape[0]
        best = None
        for s, e in runs.tolist():
            white = int(icon[max(0, s - pad):e + pad + 1].sum())
            score = (bool(ldark[s:e + 1].any()), white)
            if best is None or score > best[0]:
                best = (score, s, e)
        fish_run = (best[1], best[2])
        fish_x = (best[1] + best[2]) / 2.0
    else:
        # A slash can cover the dagger for over half a second: go by the white fish above it. Its
        # part in these rows is 23 of 690 px wide with its middle 5 px left of the dagger.
        # "CRIT!" and other text is wider, or broken into thinner letters.
        cols = np.flatnonzero(icon >= max(1, 3 * u))
        if cols.size:
            for part in np.split(cols, np.flatnonzero(np.diff(cols) > 3) + 1):
                if 0.026 * w <= part[-1] - part[0] + 1 <= 0.042 * w:
                    fish_x = min((int(part[0]) + int(part[-1])) / 2.0 + 5 * u, w - 1.0)
                    break
    # The bar: whatever on the track is not track. It may change colour with the fish outside it.
    bar_cols = ~track & (col.max(axis=1) >= 70)
    end = max(2, int(round(8 * u)))                  # the frame's rounded ends
    bar_like = np.abs(col - (82, 63, 156)).max(axis=1) <= 24
    bar_cols[:end] &= bar_like[:end]
    bar_cols[w - end:] &= bar_like[w - end:]
    # Slivers that are not bar: slashes, a harpoon's shaft.
    for s, e in _runs(bar_cols).tolist():
        if e - s + 1 < 0.03 * w and not bar_like[s:e + 1].any():
            bar_cols[s:e + 1] = False
    bar_left, bar_right = _find_bar(bar_cols, w, fish_run)
    if bar_left is None and fish_x is None:
        return None
    mark = _find_bubble(img[:above - int(round(34 * u))], w)
    return ReelState(width=w, fish_x=fish_x, bar_left=bar_left, bar_right=bar_right, mark_x=mark)


# Reel UIs with their own reader, by config.reel_style.
STYLE_READERS = {"aria": analyze_aria, "halibut": analyze_halibut}
