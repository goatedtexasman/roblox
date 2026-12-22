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


def find_shake_buttons(img: np.ndarray) -> list[tuple[int, int, int]]:
    if cv2 is None:
        raise RuntimeError("opencv is needed: pip install opencv-python-headless")
    H, W = img.shape[:2]
    lines = line_mask(img)
    joined = cv2.dilate(lines, np.ones((3, 3), np.uint8))     # close 1-px gaps in the ring
    n, labels, stats, _ = cv2.connectedComponentsWithStats(joined, connectivity=8)
    if n <= 1:
        return []
    x, y, w, h, area = (stats[1:, i] for i in range(5))
    d = np.maximum(w, h)
    keep = ((d >= MIN_DIAM * H) & (d <= MAX_DIAM * H) & (np.abs(w - h) <= 0.15 * d)
            & (area <= 0.35 * w * h))
    out = []
    keep_idx = np.nonzero(keep)[0]
    lum = _max_channel(img) if keep_idx.size else None
    for j in keep_idx:
        i = j + 1
        bx, by, bw, bh = int(x[j]), int(y[j]), int(w[j]), int(h[j])
        r = max(bw, bh) / 2.0
        cx, cy = bx + bw / 2.0, by + bh / 2.0
        lab = labels[by:by + bh, bx:bx + bw]
        ys, xs = np.nonzero(lab == i)
        dist = np.hypot(xs + bx - cx, ys + by - cy)
        if dist.std() > 0.1 * r or abs(dist.mean() - r) > 0.18 * r:
            continue                                   # not a single circle
        ang = np.arctan2(ys + by - cy, xs + bx - cx)
        if np.unique(((ang + np.pi) / (2 * np.pi) * 36).astype(int) % 36).size < 30:
            continue                                   # ring not closed
        # "SHAKE" text: strokes across the middle that are not part of the ring.
        x0, x1 = int(cx - 0.6 * r), int(cx + 0.6 * r)
        y0, y1 = int(cy - 0.25 * r), int(cy + 0.25 * r)
        inner = lines[y0:y1, x0:x1].astype(bool) & (labels[y0:y1, x0:x1] != i)
        text = float(inner.mean()) if inner.size else 0.0
        if text < 0.03:
            continue                                   # fading ring left after a click
        # The button body (inside the ring, apart from the text) is dark.
        rr = int(0.8 * r)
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
