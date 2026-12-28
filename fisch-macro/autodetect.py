"""Find the Fisch reel minigame on screen automatically, no calibration needed.

The reel UI has a fixed layout:
  * a horizontal track centred on the screen, with two small brown end markers (one at each end,
    mirror images of each other around the screen's centre line),
  * a flat-coloured player bar (light grey by default, other colours for some rods),
  * a thin dark fish line that crosses the bar from top to bottom.

detect_reel_ui() finds the two markers by looking for that mirrored pair, takes the track between
them, finds the bar's colour and height, and returns the region and colours main.py needs.

    python autodetect.py                     detect live from the Roblox window (be in a reel)
    python autodetect.py --image shot.png    detect from a saved screenshot
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

try:
    import blackfairy
except ImportError:             # needs OpenCV; every other rod works without it
    blackfairy = None

from vision import (ARIA_CAP_FRAC, _hal_rows, aria_bar_mask, aria_track_mask, color_mask,
                    fish_colour_mask,
                    halibut_gold_mask, halibut_mask)

MARKER_COLOR = (97, 59, 51)       # the brown end markers of the reel track
MARKER_TOL = 12
SEARCH_FROM = 0.45                # only search the bottom part of the window (fraction of height)
DEFAULT_FISH = (67, 75, 91)


@dataclass
class ReelGeometry:
    region: list[int]             # [x, y, w, h] relative to the image (client area) top-left
    bar_color: list[int]
    fish_color: list[int]
    track: tuple[int, int]        # inner x of the left and right markers
    bar_rows: tuple[int, int]     # top and bottom y of the player bar
    fish_found: bool = False
    notes: list[str] = field(default_factory=list)
    # [lx0, lx1, rx0, rx1, y0, y1]: inclusive boxes of the left and right end markers (image
    # coords; columns are per marker, rows are shared). Empty if unknown. Rows are at index 4, 5.
    markers: list[int] = field(default_factory=list)
    style: str = ""               # "" for the usual reel UI, else the rod's own UI (vision.STYLE_READERS)


def _pack(px: np.ndarray) -> np.ndarray:
    px = px.reshape(-1, 3).astype(np.int32)
    return (px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2]


def _unpack(v: int) -> list[int]:
    return [int(v >> 16) & 255, int(v >> 8) & 255, int(v) & 255]


def _runs(idx: np.ndarray, gap: int = 1) -> list[tuple[int, int]]:
    """Group sorted indices into (start, end) runs, allowing gaps up to `gap`."""
    if idx.size == 0:
        return []
    cuts = np.nonzero(np.diff(idx) > gap)[0]
    starts = np.r_[idx[0], idx[cuts + 1]]
    ends = np.r_[idx[cuts], idx[-1]]
    return list(zip(starts.tolist(), ends.tolist()))


def _run_containing(mask1d: np.ndarray, lo: int, hi: int, gap: int = 1) -> tuple[int, int]:
    """The run of True entries (gaps up to `gap`) that overlaps [lo, hi]; [lo, hi] if none."""
    best = None
    for a, b in _runs(np.nonzero(mask1d)[0], gap):
        if a <= hi and b >= lo:
            best = (min(a, best[0]), max(b, best[1])) if best else (a, b)
    return best if best is not None else (lo, hi)


def _marker_box(m: np.ndarray, x0: int, x1: int, a: int, b: int) -> tuple[int, int, int, int]:
    """Full extent (x0, x1, y0, y1) of the raw marker blob around the mirrored core
    columns x0..x1, rows a..b. The mirror test trims the blob's ragged edges (anti-aliased
    tips etc.), so grow back over the plain marker-colour mask, staying near the core."""
    W = m.shape[1]
    pad = (x1 - x0 + 1) + (b - a + 1)
    cx0, cx1 = max(0, x0 - pad), min(W - 1, x1 + pad)
    ry0, ry1 = max(0, a - pad), min(m.shape[0] - 1, b + pad)
    c0, c1 = _run_containing(m[a:b + 1, cx0:cx1 + 1].any(axis=0), x0 - cx0, x1 - cx0)
    bx0, bx1 = c0 + cx0, c1 + cx0
    r0, r1 = _run_containing(m[ry0:ry1 + 1, bx0:bx1 + 1].any(axis=1), a - ry0, b - ry0)
    return bx0, bx1, r0 + ry0, r1 + ry0


def find_markers(img: np.ndarray, y0: int = 0, with_boxes: bool = False):
    """Mirrored marker pair -> (left_inner_x, right_inner_x, top_y, bottom_y) or None.

    with_boxes=True returns (left_inner_x, right_inner_x, top_y, bottom_y, boxes) instead, where
    boxes = [lx0, lx1, rx0, rx1, y0, y1] are the inclusive extents of the two marker blobs
    (image coords)."""
    H, W = img.shape[:2]
    m = color_mask(img[y0:], MARKER_COLOR, MARKER_TOL)
    # A marker pixel counts if its mirror image (around the centre line) is also a marker
    # pixel, allowing a few px of slack for rounding of the UI layout.
    slack = max(2, W // 400)
    md = m.copy()
    for s in range(1, slack + 1):
        md[:, s:] |= m[:, :-s]
        md[:, :-s] |= m[:, s:]
    sym = m & md[:, ::-1]
    xs = np.arange(W)
    sym &= np.abs(xs - (W - 1) / 2.0) >= 0.08 * W        # ends are well away from the centre
    rows = np.nonzero(sym.sum(axis=1) >= 2)[0]
    best = None
    for a, b in _runs(rows, gap=2):
        cols = np.nonzero(sym[a:b + 1].any(axis=0))[0]
        left = cols[cols < W / 2]
        right = cols[cols >= W / 2]
        if left.size == 0 or right.size == 0:
            continue
        # Markers are small blobs: take the run of columns closest to each side's inner edge.
        lrun = _runs(left, gap=2)[-1]
        rrun = _runs(right, gap=2)[0]
        blob_w = max(lrun[1] - lrun[0], rrun[1] - rrun[0]) + 1
        cand = (lrun[1] + 1, rrun[0] - 1, a + y0, b + y0)
        track_w = cand[1] - cand[0] + 1
        if track_w < 0.15 * W:
            continue                                     # track too short
        # Sizes are judged against the track, not the image, so a cropped search area or a
        # small window doesn't change the answer.
        if blob_w > 0.08 * track_w or (b - a + 1) > 0.15 * track_w:
            continue                                     # too big to be a marker
        # Real markers are ~1.4% of the track wide (10 of 712 px); 1-2 px slivers of
        # marker-ish colour (seen in the pause menu) are not markers.
        if min(lrun[1] - lrun[0], rrun[1] - rrun[0]) + 1 < max(3.0, 0.005 * track_w):
            continue                                     # too small to be a marker
        score = int(sym[a:b + 1].sum())
        if best is None or score > best[0]:
            best = (score, cand, lrun, rrun, a, b)
    if best is None:
        return None
    if not with_boxes:
        return best[1]
    _, cand, lrun, rrun, a, b = best
    lx0, lx1, ly0, ly1 = _marker_box(m, lrun[0], lrun[1], a, b)
    rx0, rx1, ry0, ry1 = _marker_box(m, rrun[0], rrun[1], a, b)
    boxes = [int(lx0), int(lx1), int(rx0), int(rx1), int(min(ly0, ry0) + y0),
             int(max(ly1, ry1) + y0)]
    return cand + (boxes,)


def detect_reel_ui(img: np.ndarray, y0: int | None = None,
                   fish_hint=DEFAULT_FISH, fish_tol: int = 18,
                   bright_min: int = 170) -> ReelGeometry | None:
    """img: the Roblox client area (RGB). Returns None when the reel UI is not on screen."""
    H, W = img.shape[:2]
    if y0 is None:
        y0 = int(H * SEARCH_FROM)
    mk = find_markers(img, y0, with_boxes=True)
    if mk is None:
        return None
    tl, tr, my0, my1, boxes = mk
    return _reel_between(img, tl, tr, my0, my1, boxes, fish_hint, fish_tol, bright_min)


# Where the end markers can't be told from the ground (red-brown ground is within a few levels of
# their brown), detect_reel_at() looks for the reel where it was last found. Without the markers to
# vouch for it the track must be really dark: red-brown ground passes the usual < 110 test (73% of
# a row of it, measured), the reel's track is mostly < 40.
KNOWN_PLACE_DARK = 70
BAR_MIN_HEIGHT_FRAC = 0.035
MARKER_MAX_BOX_FRAC = 0.035


def detect_reel_at(img: np.ndarray, markers, fish_hint=DEFAULT_FISH, fish_tol: int = 18,
                   bright_min: int = 170, region=None) -> ReelGeometry | None:
    """The reel UI at a place it was found before. markers: its marker boxes [lx0, lx1, rx0, rx1,
    y0, y1] (ReelGeometry.markers, cfg.reel_markers) in img's coordinates; region: the strip
    [x, y, w, h] found with them (cfg.reel_region), if known. None unless the bar and a dark track
    are there, and the bar is as high and at the same height as before."""
    if not markers or len(markers) != 6:
        return None
    lx0, lx1, rx0, rx1, my0, my1 = (int(v) for v in markers)
    H, W = img.shape[:2]
    tl, tr = lx1 + 1, rx0 - 1
    if not (0 <= lx0 and tl < tr and rx1 < W and 0 <= my0 <= my1 < H):
        return None
    if tr - tl + 1 < 0.15 * W:
        return None
    geom = _reel_between(img, tl, tr, my0, my1, [lx0, lx1, rx0, rx1, my0, my1], fish_hint,
                         fish_tol, bright_min, known_place=True)
    if geom is not None and region is not None and len(region) == 4:
        # The bar never moves or changes height. A caught fish held over the reel's place during
        # SHAKE (purple, red, white stripes) passed every other test, its "bar" 10-35 px lower
        # than the real one's 14 px strip at y 1180, 10-23 px high (2026-12-23 log).
        ry, rh = int(region[1]), int(region[3])
        y, h = geom.region[1], geom.region[3]
        if abs(y - ry) > max(3, 0.25 * rh) or abs(h - rh) > max(2, 0.25 * rh):
            return None
    return geom


def _reel_between(img: np.ndarray, tl: int, tr: int, my0: int, my1: int, boxes,
                  fish_hint, fish_tol: int, bright_min: int,
                  known_place: bool = False) -> ReelGeometry | None:
    """The reel UI on the track between inner x tl..tr, its markers on rows my0..my1.
    known_place: the markers were not seen (detect_reel_at), so be stricter about the track."""
    dark_max = KNOWN_PLACE_DARK if known_place else 110
    H, W = img.shape[:2]
    yc = (my0 + my1) // 2
    tw = tr - tl + 1

    # The bar is the bright part of the track's centre row (any colour: some rods recolour it);
    # the rest of the track is dark and see-through.
    row = img[yc, tl:tr + 1].max(axis=1)
    bright = row >= bright_min
    # Between each marker and the dark track there is a narrow gap (9 px of a 712 px track,
    # ~1.3%) where the game world shows through. Bright world pixels there are not the bar: drop
    # runs lying wholly inside these end zones (slightly wider than the gap), and leave the zones
    # out of the dark-track test. A bar at the very end of the track, even a 1% one, still
    # reaches past the zone, so it is kept.
    edge = max(2, int(round(0.0155 * tw)))
    runs = [r for r in _runs(np.nonzero(bright)[0], gap=max(3, int(0.08 * tw)))  # bridge fish
            if r[1] >= edge and r[0] < tw - edge]
    if not runs:
        return None
    s, e = max(runs, key=lambda r: r[1] - r[0])
    # The bar is 30% of the track at Control 0 but only ~1% with strongly negative Control
    # (Tryhard Rod): ~7 px of a 711 px track, of which the fish line can hide most. Accept a
    # few px here; specks that are not a bar fail the dark-track and bar-height tests below.
    if e - s + 1 < max(3.0, 0.005 * tw):
        return None                                      # nothing bar-sized between the markers
    outside = np.ones(tw, bool)
    outside[s:e + 1] = False
    outside[:edge] = False
    outside[tw - edge:] = False
    # With Control >= 0.7 the bar fills the whole track, leaving nothing outside it to test. At a
    # known place (no markers seen) some dark track must show: bright ground passes for a bar too.
    if known_place and outside.sum() < max(3.0, 0.02 * tw):
        return None
    if outside.sum() >= max(3.0, 0.02 * tw) and (row[outside] < dark_max).mean() < 0.6:
        return None                                      # not a dark track around the bar
    # Bar colour and height come from the bright columns of the run outside the end zones, so
    # world pixels next to a bar at the end of the track don't count (they matter for tiny bars).
    cols = np.nonzero(bright[s:e + 1])[0] + s
    cols = cols[(cols >= edge) & (cols < tw - edge)]
    if cols.size == 0:
        return None
    bar = [int(v) for v in np.median(img[yc, tl + cols], axis=0)]

    # Bar height: grow up/down from the centre row while most bar columns stay bright AND the
    # same colour as the bar (so bright ground just above or below doesn't count).
    bar16 = np.asarray(bar, np.int16)

    def is_bar_row(y: int) -> bool:
        if y < 0 or y >= H:
            return False
        px = img[y, tl + cols].astype(np.int16)
        ok = (px.max(axis=1) >= bright_min) & (np.abs(px - bar16).max(axis=1) <= 40)
        return ok.mean() >= 0.6

    top = yc
    while is_bar_row(top - 1):
        top -= 1
    bot = yc
    while is_bar_row(bot + 1):
        bot += 1
    bh = bot - top + 1
    if bh < 6 or bh > 0.25 * tw:
        return None
    # The bar is ~5% of the track wide in height at every window size (72 of 1420 px, 37 of 711).
    # A caught fish's model shown over the reel's place (bright stripes on dark ground) passed
    # every other test, at 1-3%.
    if bh < BAR_MIN_HEIGHT_FRAC * tw:
        return None
    # Marker boxes are ~1.8% of the track in size (25 of 1420, 13 of 711). Boxes grown over
    # red-brown ground, which is nearly the markers' colour, came out 6-9%.
    if boxes and len(boxes) == 6:
        bw = max(boxes[1] - boxes[0], boxes[3] - boxes[2]) + 1
        if max(bw, boxes[5] - boxes[4] + 1) > MARKER_MAX_BOX_FRAC * tw:
            return None

    # Strip through the upper part of the bar: clear of the arrow icons in the middle and the
    # progress bar below, but still crossed by the fish line (which spans the whole bar height).
    sy = top + max(2, bh // 10)
    sh = max(4, bh // 5)
    region = [int(tl), int(sy), int(tw), int(sh)]
    strip = img[sy:sy + sh, tl:tr + 1]

    notes: list[str] = []
    fish = list(fish_hint)
    if tuple(fish) != DEFAULT_FISH and _has_line(strip, DEFAULT_FISH, fish_tol, edge):
        # The usual fish line is right here, so a different saved colour is a stale guess: 1.0.6
        # saved the bar's grey arrow icons (which also show in the strip) and then followed them.
        fish = list(DEFAULT_FISH)
        notes.append("usual fish line seen; saved fish colour replaced")
    fish_found = bool(fish_colour_mask(strip, fish, fish_tol).any())
    if not fish_found:
        guess = _guess_fish_color(strip, bar)
        if guess is not None:
            fish, fish_found = guess, True
            notes.append("fish colour guessed from a thin full-height line")
        else:
            notes.append("fish line not visible in this frame; using the default fish colour")
    return ReelGeometry(region, bar, fish, (int(tl), int(tr)), (int(top), int(bot)),
                        fish_found, notes, list(boxes))


ARROW_GREY = (133, 134, 136)      # the grey arrow icons drawn in the bar's middle rows


def _has_line(strip: np.ndarray, rgb, tol: int, edge: int) -> bool:
    """A fish line of colour rgb: a run of columns, clear of the end zones, each of that colour in
    at least 70% of the strip's rows."""
    h, w = strip.shape[:2]
    cols = fish_colour_mask(strip, rgb, tol).sum(axis=0) >= max(1, int(np.ceil(0.7 * h)))
    cols[:edge] = False
    cols[w - edge:] = False
    return bool(cols.any())


def _guess_fish_color(strip: np.ndarray, bar) -> list[int] | None:
    """A colour that fills a narrow run of columns across every row of the strip."""
    h, w = strip.shape[:2]
    packed = _pack(strip).reshape(h, w)
    not_bar = ~color_mask(strip, bar, 25)
    vals, counts = np.unique(packed[not_bar], return_counts=True)
    best = None
    for v, c in zip(vals.tolist(), counts.tolist()):
        if c < 2 * h:
            continue
        if max(abs(x - y) for x, y in zip(_unpack(v), ARROW_GREY)) <= 16:
            continue                     # the bar's arrow icons, never the fish
        full = (packed == v).all(axis=0)
        n = int(full.sum())
        if 2 <= n <= max(3, int(0.05 * w)):
            idx = np.nonzero(full)[0]
            if idx[-1] - idx[0] + 1 <= n + 2 and (best is None or n > best[0]):
                best = (n, v)
    return None if best is None else _unpack(best[1])


class StableFinder:
    """The reel UI slides up from the bottom of the screen when it appears (and the game ignores
    input for its first 1.2 s anyway), so only trust a position once it has been found in the
    same place `need` times in a row."""

    def __init__(self, need: int = 3, slack: int = 3):
        self.need, self.slack = need, slack
        self.last: ReelGeometry | None = None
        self.count = 0

    def reset(self) -> None:
        self.last, self.count = None, 0

    def update(self, geom: ReelGeometry | None) -> ReelGeometry | None:
        if geom is None:
            self.reset()
            return None
        same = self.last is not None and all(
            abs(a - b) <= self.slack for a, b in zip(geom.region, self.last.region))
        self.count = self.count + 1 if same else 1
        self.last = geom
        return geom if self.count >= self.need else None


def detect_aria_ui(img: np.ndarray) -> ReelGeometry | None:
    """Pinion's Aria's own reel UI (see vision.analyze_aria) in img, or None. The track is a long
    light band (grey-green to lavender) with the bar, strongly blue, somewhere on it."""
    H, W = img.shape[:2]
    if H < 20 or W < 200:
        return None
    # Cheap look first (this runs on every check while shaking, whatever the rod): a quarter-size
    # copy must have a row that is mostly track.
    small = img[::4, ::4]
    if not ((aria_track_mask(small) | aria_bar_mask(small)).sum(axis=1)
            >= 0.2 * small.shape[1]).any():
        return None
    track = aria_track_mask(img)
    bar = aria_bar_mask(img)
    either = track | bar
    min_run = 0.2 * W
    rows = []                                     # (y, x0, x1) of rows that are mostly track
    for y in np.nonzero(either.sum(axis=1) >= min_run)[0].tolist():
        cols = np.nonzero(either[y])[0]
        if cols.size < min_run:
            continue
        best = None
        for s, e in _runs(cols, gap=4):
            if e - s + 1 >= min_run and (best is None or e - s > best[1] - best[0]):
                best = (s, e)
        if best is None:
            continue
        s, e = best
        if track[y, s:e + 1].mean() < 0.4:
            continue                              # not the light track (a bright wall, sky)
        rows.append((y, s, e))
    if not rows:
        return None
    # The biggest block of consecutive rows.
    blocks, cur = [], [rows[0]]
    for r in rows[1:]:
        if r[0] == cur[-1][0] + 1:
            cur.append(r)
        else:
            blocks.append(cur)
            cur = [r]
    blocks.append(cur)
    blk = max(blocks, key=len)
    x0 = int(np.median([r[1] for r in blk]))
    x1 = int(np.median([r[2] for r in blk]))
    tw = x1 - x0 + 1
    ty0, ty1 = blk[0][0], blk[-1][0]
    if not (0.015 * tw <= ty1 - ty0 + 1 <= 0.12 * tw):
        return None                               # not a track's proportions (~4% of its width)
    if x0 < 0.01 * W or x1 > 0.99 * W:
        return None                               # runs off the screen: lavender ground, not a track
    # The track floats over the game world: just above and below it, it is mostly dark
    # (~55-110 brightest channel; a lavender world after a catch is ~200).
    gap = max(3, int(0.02 * tw))
    for y in (ty0 - gap, ty1 + gap):
        if y < 0 or y >= H:
            return None
        if np.median(img[y, x0:x1 + 1].max(axis=1)) >= 140:
            return None
    yc = (ty0 + ty1) // 2
    # The bar: strongly blue columns across the track's middle rows.
    mid = bar[yc - (ty1 - ty0) // 4:yc + (ty1 - ty0) // 4 + 1, x0:x1 + 1]
    bar_cols = mid.mean(axis=0) >= 0.5
    runs = [r for r in _runs(np.nonzero(bar_cols)[0], gap=max(3, int(0.02 * tw)))]
    if not runs:
        return None
    s, e = max(runs, key=lambda r: r[1] - r[0])
    if e - s + 1 < 0.02 * tw or e - s + 1 >= 0.98 * tw:
        return None
    # Its top: it stands a little taller than the track.
    cols = slice(x0 + s, x0 + e + 1)
    top = ty0
    while top > 0 and bar[top - 1, cols].mean() >= 0.5:
        top -= 1
    if top > ty0 - max(3, int(0.008 * tw)):
        return None             # the bar stands ~8 of 690 px above the track; not while fading in
    cap = max(3, int(round(ARIA_CAP_FRAC * tw)))
    y = top - cap
    if y < 0:
        return None
    h = 4 * cap
    if y + h > ty1 + 1:
        h = ty1 + 1 - y
    region = [int(x0), int(y), int(tw), int(h)]
    barc = [int(v) for v in np.median(img[yc, x0 + s:x0 + e + 1], axis=0)]
    return ReelGeometry(region, barc, [150, 222, 252], (int(x0), int(x1)), (int(top), int(ty1)),
                        True, ["Pinion's Aria reel UI"], [], style="aria")


def detect_halibut_ui(img: np.ndarray) -> ReelGeometry | None:
    """Halibut Harpoon's own reel UI (see vision.analyze_halibut) in img, or None: a long purple
    band in a gold frame."""
    H, W = img.shape[:2]
    if H < 20 or W < 200:
        return None
    # Cheap look first, as in detect_aria_ui.
    small = halibut_mask(img[::4, ::4])
    near = np.flatnonzero(small.sum(axis=1) >= 0.2 * small.shape[1])
    if not near.size:
        return None
    r0 = max(0, int(near[0]) * 4 - 8)
    part = halibut_mask(img[r0:min(H, int(near[-1]) * 4 + 9)])
    rows = []                                     # (y, x0, x1) of rows that are mostly purple
    for y in np.flatnonzero(part.sum(axis=1) >= 0.2 * W).tolist():
        # Gaps: the dagger, the bar's edges, a slash.
        s, e = max(_runs(np.flatnonzero(part[y]), gap=max(12, int(0.02 * W))),
                   key=lambda r: r[1] - r[0])
        if e - s + 1 >= 0.2 * W and part[y, s:e + 1].mean() >= 0.7:
            rows.append((y + r0, s, e))
    blocks: list[list[tuple[int, int, int]]] = []
    for r in rows:
        if blocks and r[0] <= blocks[-1][-1][0] + 2:
            blocks[-1].append(r)
        else:
            blocks.append([r])
    for blk in sorted(blocks, key=len, reverse=True):
        x0 = int(np.median([r[1] for r in blk]))
        x1 = int(np.median([r[2] for r in blk]))
        tw = x1 - x0 + 1
        ty0, ty1 = blk[0][0], blk[-1][0]
        if not 0.02 * tw <= ty1 - ty0 + 1 <= 0.05 * tw:
            continue                              # ~3.2% of its width
        # The gold frame runs all along both sides.
        reach = max(3, int(round(0.016 * tw)))
        a, b = img[max(0, ty0 - reach):ty0, x0:x1 + 1], img[ty1 + 1:ty1 + 1 + reach, x0:x1 + 1]
        if not a.shape[0] or not b.shape[0] or min(
                halibut_gold_mask(a).any(axis=0).mean(),
                halibut_gold_mask(b).any(axis=0).mean()) < 0.6:
            continue
        yc = (ty0 + ty1) // 2
        above, below = _hal_rows(tw)
        if yc - above < 0 or yc + below >= H:
            continue
        region = [int(x0), int(yc - above), int(tw), int(above + below + 1)]
        return ReelGeometry(region, [82, 63, 156], [12, 10, 14], (int(x0), int(x1)),
                            (int(ty0), int(ty1)), True, ["Halibut Harpoon reel UI"], [],
                            style="halibut")
    return None


def detect_blackfairy_ui(img: np.ndarray) -> ReelGeometry | None:
    """Black Fairy's guitar (see blackfairy.py) in img, or None."""
    region = blackfairy.find_guitar(img) if blackfairy else None
    if region is None:
        return None
    x, y, w, h = region
    return ReelGeometry(region, [45, 38, 36], [120, 118, 118], (x, x + w - 1), (y, y + h - 1), True,
                        ["Black Fairy reel UI"], [], style="blackfairy")


def apply(cfg, geom: ReelGeometry) -> bool:
    """Copy detected values onto cfg. Returns True if anything changed."""
    new = dict(reel_region=geom.region, reel_style=geom.style,
               reel_markers=list(geom.markers) if geom.markers else None)
    if not geom.style:
        # A rod's own reader has its own colours: keep the usual ones for the next rod.
        new.update(bar_color=geom.bar_color, fish_color=geom.fish_color)
    changed = any(getattr(cfg, k, None) != v for k, v in new.items())
    for k, v in new.items():
        setattr(cfg, k, v)
    return changed


# --------------------------------------------------------------------------- CLI

def _annotate(img: np.ndarray, geom: ReelGeometry, out: Path) -> None:
    from PIL import Image, ImageDraw
    x, y, w, h = geom.region
    pad = 40
    crop = Image.fromarray(img).crop((max(x - pad, 0), max(geom.bar_rows[0] - pad, 0),
                                      x + w + pad, geom.bar_rows[1] + pad))
    ox, oy = max(x - pad, 0), max(geom.bar_rows[0] - pad, 0)
    d = ImageDraw.Draw(crop)
    d.rectangle((x - ox, y - oy, x - ox + w - 1, y - oy + h - 1), outline=(0, 200, 255))
    if geom.markers:
        lx0, lx1, rx0, rx1, my0, my1 = geom.markers
        for a, b in ((lx0, lx1), (rx0, rx1)):
            d.rectangle((a - ox - 1, my0 - oy - 1, b - ox + 1, my1 - oy + 1),
                        outline=(255, 220, 0))
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.NEAREST)
    crop.save(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Find the Fisch reel bar automatically.")
    ap.add_argument("--image", help="detect from a saved screenshot of the Roblox window")
    ap.add_argument("--save", action="store_true", help="also write the result to config.json")
    args = ap.parse_args(argv)

    if args.image:
        from PIL import Image
        img = np.asarray(Image.open(args.image).convert("RGB"))
    else:
        import vision
        import winput
        winput.init_dpi()
        hwnd = winput.find_roblox_window()
        if not hwnd:
            print("Roblox window not found.")
            return 1
        img = vision.Grabber().grab(winput.client_rect(hwnd))

    import time
    t = time.perf_counter()
    geom = detect_reel_ui(img)
    ms = (time.perf_counter() - t) * 1000
    if geom is None:
        print("Reel bar not found (%.0f ms). Be in the reel minigame when this runs." % ms)
        return 1
    import vision
    from config import Config
    cfg = Config.load()
    apply(cfg, geom)
    st = vision.analyze_reel(img[geom.region[1]:geom.region[1] + geom.region[3],
                                 geom.region[0]:geom.region[0] + geom.region[2]], cfg)
    print("Found the reel bar in %.0f ms" % ms)
    print("  region     %s" % geom.region)
    print("  markers    %s" % geom.markers)
    print("  bar colour %s   fish colour %s%s" % (geom.bar_color, geom.fish_color,
                                                  "" if geom.fish_found else " (not seen)"))
    if st is not None:
        print("  now: fish_x=%s bar=%s..%s (of %d px)" % (st.fish_x, st.bar_left, st.bar_right,
                                                         st.width))
    for n in geom.notes:
        print("  note: " + n)
    out = Path(__file__).with_name("autodetect_result.png")
    _annotate(img, geom, out)
    print("  picture of what was found: %s" % out)
    if args.save:
        cfg.save()
        print("  saved to config.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
