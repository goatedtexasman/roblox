"""Find Fisch's SHAKE buttons on screen.

A shake button is a dark, see-through circle with a thin white ring and white "SHAKE" text in the
middle. After a click it fades out as a larger, fainter ring with no text, which must not be
clicked again (clicking anywhere but a live button cancels the cast, unless the in-game setting
"Allow Shake Button Misclicking" is on).

The ring is only 1-2 px wide and anti-aliased, and on bright sand the background can be nearly as
bright as the ring, so this looks for thin bright lines that stand out from their surroundings
(a white top-hat filter), then for closed circles among them with text inside.

find_shake_buttons(img) -> list of (x, y, r) in image pixels, best first.

    python shake.py --image shot.png     test on a screenshot (writes shake_result.png)
"""
from __future__ import annotations

import argparse
import sys

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover - reported by main.py
    cv2 = None

MIN_DIAM = 0.035      # ring diameter limits, as a fraction of the image height
MAX_DIAM = 0.22
TOPHAT_MIN = 35       # how much brighter than its surroundings a line must be
WHITE_MIN = 60        # and its darkest channel at least this (whitish, not coloured)
TEXT_MIN = 0.10       # share of the middle band covered by "SHAKE" strokes (live: 0.15-0.27,
                      # fading ring over busy background: <= 0.07)
# The top-left corner holds Roblox's own buttons; its logo (a dark circle with a white square) looks
# like a shake button, and clicking it opens the Roblox menu. Sizes as fractions of the height.
TOPBAR_H = 0.07
TOPBAR_W = 0.12
STRAIGHT_MIN = 0.05   # straight lines at least this long (fraction of the height) are UI, not ring


def _min_channel(img: np.ndarray) -> np.ndarray:
    # cv2 is ~15x faster than img.min(axis=2) on a full window
    return cv2.min(cv2.min(img[:, :, 0], img[:, :, 1]), img[:, :, 2])


def _max_channel(img: np.ndarray) -> np.ndarray:
    return cv2.max(cv2.max(img[:, :, 0], img[:, :, 1]), img[:, :, 2])


def line_mask(img: np.ndarray) -> np.ndarray:
    """Thin, bright, whitish strokes (ring and text), as uint8 0/1."""
    minch = _min_channel(img)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
    tophat = cv2.morphologyEx(minch, cv2.MORPH_TOPHAT, k)
    return ((tophat >= TOPHAT_MIN) & (minch >= WHITE_MIN)).astype(np.uint8)


def clean_lines(lines: np.ndarray, H: int) -> np.ndarray:
    """Drop long straight horizontal/vertical strokes (quest-list separators, menu edges): one
    touching a ring would merge with it and spoil the circle test. A ring's straightest run is
    far shorter. Where such a line crossed a ring, the ring is joined up again."""
    L = max(15, int(STRAIGHT_MIN * H))
    straight = cv2.bitwise_or(cv2.morphologyEx(lines, cv2.MORPH_OPEN, np.ones((1, L), np.uint8)),
                              cv2.morphologyEx(lines, cv2.MORPH_OPEN, np.ones((L, 1), np.uint8)))
    pts = cv2.findNonZero(straight)
    if pts is None:
        return lines
    # work only around the straight strokes
    x, y, w, h = cv2.boundingRect(pts)
    x0, y0 = max(0, x - 8), max(0, y - 8)
    x1, y1 = min(lines.shape[1], x + w + 8), min(lines.shape[0], y + h + 8)
    lines = lines.copy()
    roi = lines[y0:y1, x0:x1]
    st = cv2.dilate(straight[y0:y1, x0:x1], np.ones((3, 3), np.uint8))
    kept = cv2.subtract(roi, st)                       # 0/1 masks: roi and not st
    # where a removed line crossed a ring, put back the bit of line next to the ring
    near = cv2.dilate(kept, np.ones((7, 7), np.uint8))
    roi[:] = cv2.bitwise_or(kept, cv2.bitwise_and(cv2.bitwise_and(roi, st), near))
    return lines


def _ring_candidates(joined, labels, stats, H):
    """(cx, cy, r, label) for each closed thin circle: label is the ring's component, or 0 when
    the circle was found from the hole inside it (its ring touches other strokes, e.g. a name tag
    or quest text, so the component as a whole is not round)."""
    x, y, w, h, area = (stats[1:, i] for i in range(5))
    d = np.maximum(w, h)
    keep = ((d >= MIN_DIAM * H) & (d <= MAX_DIAM * H) & (np.abs(w - h) <= 0.15 * d)
            & (area <= 0.35 * w * h))
    found = []
    for j in np.nonzero(keep)[0]:
        i = j + 1
        bx, by, bw, bh = int(x[j]), int(y[j]), int(w[j]), int(h[j])
        r = max(bw, bh) / 2.0
        cx, cy = bx + bw / 2.0, by + bh / 2.0
        ys, xs = np.nonzero(labels[by:by + bh, bx:bx + bw] == i)
        dist = np.hypot(xs + bx - cx, ys + by - cy)
        if dist.std() > 0.1 * r or abs(dist.mean() - r) > 0.18 * r:
            continue                                   # not a single circle
        ang = np.arctan2(ys + by - cy, xs + bx - cx)
        if np.unique(((ang + np.pi) / (2 * np.pi) * 36).astype(int) % 36).size < 30:
            continue                                   # ring not closed
        found.append((cx, cy, r, i))
    # Holes: the dark disk enclosed by a ring stays round even when the ring touches other strokes.
    big = (d >= MIN_DIAM * H) & (np.minimum(w, h) >= MIN_DIAM * H)
    if not big.any():
        return found
    contours, hier = cv2.findContours(joined, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hier is None:
        return found
    for c, hh in zip(contours, hier[0]):
        if hh[3] < 0:
            continue                                   # an outer edge, not a hole
        _, _, cw, ch = cv2.boundingRect(c)
        if not (MIN_DIAM * H - 6 <= max(cw, ch) <= MAX_DIAM * H) or abs(cw - ch) > 0.15 * max(cw, ch):
            continue
        (hx, hy), hr = cv2.minEnclosingCircle(c)
        if cv2.contourArea(c) < 0.85 * np.pi * hr * hr:
            continue                                   # not a round hole
        r = hr + 2.0                                   # the ring's middle, outside the hole edge
        if any(abs(hx - fx) < 0.3 * fr and abs(hy - fy) < 0.3 * fr for fx, fy, fr, _ in found):
            continue                                   # already found as a whole ring
        found.append((hx, hy, r, 0))
    return found


def find_shake_buttons(img: np.ndarray) -> list[tuple[int, int, int]]:
    if cv2 is None:
        raise RuntimeError("opencv is needed: pip install opencv-python-headless")
    H, W = img.shape[:2]
    lines = clean_lines(line_mask(img), H)
    joined = cv2.dilate(lines, np.ones((3, 3), np.uint8))     # close 1-px gaps in the ring
    n, labels, stats, _ = cv2.connectedComponentsWithStats(joined, connectivity=8)
    if n <= 1:
        return []
    out = []
    cands = _ring_candidates(joined, labels, stats, H)
    lum = _max_channel(img) if cands else None
    for cx, cy, r, i in cands:
        if cy < TOPBAR_H * H and cx < TOPBAR_W * H:
            continue
        # "SHAKE" text: strokes across the middle that are not part of the ring.
        x0, x1 = max(0, int(cx - 0.6 * r)), int(cx + 0.6 * r)
        y0, y1 = max(0, int(cy - 0.25 * r)), int(cy + 0.25 * r)
        inner = lines[y0:y1, x0:x1].astype(bool)
        if i:
            inner &= labels[y0:y1, x0:x1] != i
        text = float(inner.mean()) if inner.size else 0.0
        if text < TEXT_MIN:
            continue                                   # fading ring left after a click
        # The button body (inside the ring, apart from the text) is dark.
        rr = int(0.8 * r)
        if int(cy) - rr < 0 or int(cx) - rr < 0:
            continue
        crop = lum[int(cy) - rr:int(cy) + rr, int(cx) - rr:int(cx) + rr]
        cl = lines[int(cy) - rr:int(cy) + rr, int(cx) - rr:int(cx) + rr]
        if crop.size == 0:
            continue
        yy, xx = np.ogrid[-rr:rr, -rr:rr]
        disk = (xx * xx + yy * yy <= rr * rr)[:crop.shape[0], :crop.shape[1]]
        body = crop[disk & (cl[:disk.shape[0], :disk.shape[1]] == 0)]
        if body.size == 0 or np.median(body) > 140:
            continue
        out.append((int(round(cx)), int(round(cy)), int(round(r)), text))
    out.sort(key=lambda b: -b[3])
    return [b[:3] for b in out]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Find SHAKE buttons in a screenshot.")
    ap.add_argument("--image", required=True)
    args = ap.parse_args(argv)
    from PIL import Image, ImageDraw
    im = Image.open(args.image).convert("RGB")
    found = find_shake_buttons(np.asarray(im))
    print("found %d shake button(s): %s" % (len(found), found))
    d = ImageDraw.Draw(im)
    for x, y, r in found:
        d.ellipse((x - r, y - r, x + r, y + r), outline=(0, 255, 0), width=4)
    im.save("shake_result.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
