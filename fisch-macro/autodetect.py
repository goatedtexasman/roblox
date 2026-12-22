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

from vision import color_mask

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


def find_markers(img: np.ndarray, y0: int = 0) -> tuple[int, int, int, int] | None:
    """Mirrored marker pair -> (left_inner_x, right_inner_x, top_y, bottom_y) or None."""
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
        score = int(sym[a:b + 1].sum())
        if best is None or score > best[0]:
            best = (score, cand)
    return None if best is None else best[1]


def detect_reel_ui(img: np.ndarray, y0: int | None = None,
                   fish_hint=DEFAULT_FISH, fish_tol: int = 18,
                   bright_min: int = 170) -> ReelGeometry | None:
    """img: the Roblox client area (RGB). Returns None when the reel UI is not on screen."""
    H, W = img.shape[:2]
    if y0 is None:
        y0 = int(H * SEARCH_FROM)
    mk = find_markers(img, y0)
    if mk is None:
        return None
    tl, tr, my0, my1 = mk
    yc = (my0 + my1) // 2
    tw = tr - tl + 1

    # The bar is the bright part of the track's centre row (any colour: some rods recolour it);
    # the rest of the track is dark and see-through.
    row = img[yc, tl:tr + 1].max(axis=1)
    bright = row >= bright_min
    runs = _runs(np.nonzero(bright)[0], gap=max(3, int(0.08 * tw)))   # bridge fish / icons
    if not runs:
        return None
    s, e = max(runs, key=lambda r: r[1] - r[0])
    if e - s + 1 < 0.03 * tw:
        return None                                      # nothing bar-sized between the markers
    outside = np.ones(tw, bool)
    outside[s:e + 1] = False
    if outside.any() and (row[outside] < 110).mean() < 0.6:
        return None                                      # not a dark track around the bar
    cols = np.nonzero(bright[s:e + 1])[0] + s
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

    # Strip through the upper part of the bar: clear of the arrow icons in the middle and the
    # progress bar below, but still crossed by the fish line (which spans the whole bar height).
    sy = top + max(2, bh // 10)
    sh = max(4, bh // 5)
    region = [int(tl), int(sy), int(tw), int(sh)]
    strip = img[sy:sy + sh, tl:tr + 1]

    notes: list[str] = []
    fish = list(fish_hint)
    fish_found = bool(color_mask(strip, fish, fish_tol).any())
    if not fish_found:
        guess = _guess_fish_color(strip, bar)
        if guess is not None:
            fish, fish_found = guess, True
            notes.append("fish colour guessed from a thin full-height line")
        else:
            notes.append("fish line not visible in this frame; using the default fish colour")
    return ReelGeometry(region, bar, fish, (int(tl), int(tr)), (int(top), int(bot)),
                        fish_found, notes)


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


def apply(cfg, geom: ReelGeometry) -> bool:
    """Copy detected values onto cfg. Returns True if anything changed."""
    new = dict(reel_region=geom.region, bar_color=geom.bar_color, fish_color=geom.fish_color)
    changed = any(getattr(cfg, k) != v for k, v in new.items())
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
