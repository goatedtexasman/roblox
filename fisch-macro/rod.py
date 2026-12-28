"""Is a hotbar item held? Fisch draws a thin white square round the hotbar slot that is equipped,
and nothing round the others, so no white square at the bottom of the window means nothing is held:
the rod has been put away."""
from __future__ import annotations

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover - reported by main.py
    cv2 = None

BAND = 0.11                     # the hotbar is within this much of the bottom of the window
MIN_SIDE, MAX_SIDE = 0.03, 0.065   # slot size as a fraction of the window height (~0.048)
MIN_HEIGHT = 200                # smaller pictures can't hold a hotbar
WHITE = 170                     # darkest channel of an outline pixel
CONTRAST = 40                   # ... how much darker it is just inside
LINE = 20                       # ... and just outside: a thin line, not the edge of bright ground
COVER = 0.85                    # share of each side that must be there


def equipped(img: np.ndarray) -> bool | None:
    """True/False: a slot is / isn't outlined in img (the whole window). None: can't tell."""
    H = img.shape[0]
    if cv2 is None or H < MIN_HEIGHT:
        return None
    band = img[H - int(H * BAND):]
    v = band.min(axis=2).astype(np.int16)
    lo, hi = int(H * MIN_SIDE), int(H * MAX_SIDE) + 1
    white = v >= WHITE
    d = 3
    pad = np.pad(v, d, mode="edge")
    # Outline pixels of each side: white, and much darker d pixels towards the slot's middle.

    def side(inner, outer):
        return white & (v - inner >= CONTRAST) & (v - outer >= LINE)

    # v seen d pixels below, above, right and left of each pixel
    below, above = pad[2 * d:, d:-d], pad[:-2 * d, d:-d]
    right_of, left_of = pad[d:-d, 2 * d:], pad[d:-d, :-2 * d]
    top, bottom = side(below, above), side(above, below)
    left, right = side(right_of, left_of), side(left_of, right_of)

    n, _, stats, _ = cv2.connectedComponentsWithStats(
        cv2.morphologyEx(top.astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, lo // 2), np.uint8)))
    for x, y, w, _h, _area in stats[1:n]:
        if not lo <= w <= hi:
            continue
        # Square: the bottom side is w pixels below the top one, give or take a pixel or two.
        for y2 in range(y + w - 3, min(y + w + 3, v.shape[0])):
            if bottom[y2, x:x + w].mean() < COVER:
                continue
            sides = (max(mask[y:y2 + 1, max(c - 1, 0):c + 2].any(axis=1).mean()
                         for c in range(cx - 1, cx + 2))
                     for mask, cx in ((left, x), (right, x + w - 1)))
            if all(s >= COVER for s in sides):
                return True
    return False
