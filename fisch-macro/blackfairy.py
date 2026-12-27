"""Black Fairy's own reel UI, and its Soul Judgement minigame.

The reel is a black guitar: dark strings for a track, a slightly lighter framed block with a cross
in its middle for the bar, and a dagger under a black crystal for the fish. Nearly everything is
dark grey, so colours do not tell the parts apart; they are matched by shape against small grey
pictures (blackfairy_art.py) at a fixed size, the "small picture": the track is TRACK_W px wide.

Soul Judgement: every 5-8 s a big knife shows in the middle of the screen and a line sweeps along
it from either end in ~1.2 s. A right click with the line on the hole in the blade's middle gives
+55% progress and stuns the fish for 4 s; elsewhere it gives little, or stops the bar for a while.
"""
from __future__ import annotations

import base64
import zlib

import cv2
import numpy as np

import blackfairy_art as art
from vision import ReelState

TRACK_W = 253                   # track width in the small picture
TRACK_OF_CLIENT = 0.396         # track width / window width (same for the usual reel UI)
TRACK_X = 26                    # track's left end inside GUITAR
TRACK_Y = 44                    # STRINGS' top row inside GUITAR
FISH_MID = 7                    # the dagger's middle column inside DAGGER
SLACK_Y = 14                    # the UI is looked for this far above and below its place
SLACK_X = 2
UI_MIN = 0.6                    # match needed to say the guitar is there
FISH_MIN = 0.55                 # ... and the dagger
SHAKEN_MIN = 0.4                # match needed during a Soul Judgement hit (analyze_shaken)
SHAKEN_WIDTH = 0.06             # ... where the bar's width must be this close to what it was
BARE_MAX = 6.0                  # columns of bare strings differ from STRINGS by less than this


def _load(item) -> np.ndarray:
    h, w, data = item
    return np.frombuffer(zlib.decompress(base64.b85decode(data)), np.uint8).reshape(h, w)


GUITAR = _load(art.GUITAR).astype(np.float32)
DAGGER = _load(art.DAGGER).astype(np.float32)
KNIFE = _load(art.KNIFE).astype(np.float32)
STRINGS = _load(art.STRINGS).astype(np.float32)
GUITAR_MASK = (GUITAR > 0).astype(np.float32)
# Without the outermost px: they let the scenery through, and with white sky behind it the guitar
# was no longer recognised.
GUITAR_MASK = cv2.erode(GUITAR_MASK, np.ones((3, 3), np.uint8), borderType=cv2.BORDER_CONSTANT,
                        borderValue=0)
GUITAR_MASK[TRACK_Y:TRACK_Y + STRINGS.shape[0], TRACK_X - 4:TRACK_X + TRACK_W + 4] = 0
DAGGER_MASK = (DAGGER > 0).astype(np.float32)
KNIFE_MASK = (KNIFE > 0).astype(np.float32)


def _half(img: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    h, w = img.shape[0] // 2 * 2, img.shape[1] // 2 * 2
    m = cv2.resize(mask[:h, :w], (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    i = cv2.resize(img[:h, :w] * mask[:h, :w], (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    return i / np.maximum(m, 1e-3) * (m > 0.5), (m > 0.5).astype(np.float32)


GUITAR_HALF = _half(GUITAR, GUITAR_MASK)
KNIFE_HALF = _half(KNIFE, KNIFE_MASK)


def _grey(img: np.ndarray, w: int, h: int) -> np.ndarray:
    small = cv2.resize(img, (max(1, w), max(1, h)), interpolation=cv2.INTER_AREA
                       if img.shape[1] >= w else cv2.INTER_LINEAR)
    return cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.float32)


def _shrink(img: np.ndarray, scale: float) -> np.ndarray:
    """Grey copy at the given scale, quickly: whole rows and columns are skipped first when far
    more px are there than needed."""
    step = max(1, int(0.5 / scale))
    if step > 1:
        img = np.ascontiguousarray(img[::step, ::step])
    return _grey(img, int(round(img.shape[1] * step * scale)), int(round(img.shape[0] * step * scale)))


def _match(img: np.ndarray, pic: np.ndarray, mask: np.ndarray) -> tuple[float, int, int]:
    """(score, x, y) of the best place for pic in img, judged on its own pixels only."""
    if img.shape[0] < pic.shape[0] or img.shape[1] < pic.shape[1]:
        return -1.0, 0, 0
    r = cv2.matchTemplate(img, pic, cv2.TM_CCOEFF_NORMED, mask=mask)
    r[~np.isfinite(r) | (r > 1.001)] = -1.0
    y, x = np.unravel_index(int(r.argmax()), r.shape)
    return float(r[y, x]), int(x), int(y)


def _guitar_is_dark(small: np.ndarray, x: int, y: int) -> bool:
    h, w = GUITAR.shape
    part = small[y:y + h, x:x + w][GUITAR_MASK > 0]
    return float(np.mean(part)) < 75.0


STRIP_TRACKS = (GUITAR.shape[1] + 2 * SLACK_X) / TRACK_W     # strip width / track width


def strip_size(track_w: float) -> tuple[int, int, float]:
    """(width, height, scale) of the strip read while reeling, in screen px."""
    s = track_w / TRACK_W
    return (int(round((GUITAR.shape[1] + 2 * SLACK_X) * s)),
            int(round((GUITAR.shape[0] + 2 * SLACK_Y) * s)), s)


def find_guitar(img: np.ndarray, client_w: int | None = None) -> list[int] | None:
    """[x, y, w, h] of the strip analyze() wants, if the guitar is in img (the full width of the
    window, any part of its height that holds the reel)."""
    H, W = img.shape[:2]
    if H < 60 or W < 300:
        return None
    base = TRACK_W / (TRACK_OF_CLIENT * (client_w or W))      # small px per screen px
    gh, gw = GUITAR.shape
    # A quick look at half size, only around the middle (the reel is always centred).
    half_w = int(round((gw / 2 + 14) / base))
    x0 = max(0, W // 2 - half_w)
    crop = img[:, x0:min(W, W // 2 + half_w)]
    best = (-1.0, 1.0, 0)
    first = _shrink(crop, base * 1.04 / 2)
    for k in (0.96, 1.0, 1.04):
        s = base * k / 2
        g = first if k == 1.04 else cv2.resize(
            first, (int(round(crop.shape[1] * s)), int(round(H * s))),
            interpolation=cv2.INTER_LINEAR)
        score, _, y = _match(g, *GUITAR_HALF)
        if score > best[0]:
            best = (score, k, int(y / s))
    if best[0] < UI_MIN - 0.1:
        return None
    # A closer look around there.
    top = max(0, int(best[2] - 8 / base))
    crop = crop[top:min(H, int(best[2] + (gh + 10) / base))]
    fine = None
    for k in np.arange(best[1] - 0.03, best[1] + 0.031, 0.01):
        s = base * k
        g = _grey(crop, int(round(crop.shape[1] * s)), int(round(crop.shape[0] * s)))
        score, x, y = _match(g, GUITAR, GUITAR_MASK)
        if fine is None or score > fine[0]:
            fine = (score, s, x, y, g)
    score, s, x, y, g = fine
    if score < UI_MIN + 0.05 or not _guitar_is_dark(g, x, y):
        return None
    w, h, _ = strip_size(TRACK_W / s)
    rx = int(round(x0 + (x - SLACK_X) / s))
    ry = int(round(top + (y - SLACK_Y) / s))
    if rx < 0 or rx + w > W or ry < 0:
        return None
    region = [rx, ry, w, min(h, H - ry)]
    # Dark menus can look a little like the guitar's body, but have no dagger and bar on it.
    st = analyze(np.ascontiguousarray(img[ry:ry + region[3], rx:rx + w]))
    if st is None or st.fish_x is None or st.bar_left is None:
        return None
    return region


_STRINGS_SOFT = cv2.GaussianBlur(STRINGS, (1, 3), 0.7)


def _unlike_strings(small: np.ndarray, x: int, y: int) -> tuple[np.ndarray, np.ndarray]:
    """(track, how unlike the bare strings each of its columns is), with the track's top left at
    about (x, y) of the small picture. The strings are 1 px thick here, so the two are lined up to
    a fraction of a px first: the best fit is the one where the bare part of the track vanishes."""
    h, w = STRINGS.shape
    best = None
    for dy in np.arange(-1.25, 1.26, 0.25):
        m = np.array([[1, 0, x], [0, 1, y + dy]], np.float32)
        track = cv2.warpAffine(small, m, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                               borderMode=cv2.BORDER_REPLICATE)
        soft = cv2.GaussianBlur(track, (1, 3), 0.7)
        differs = np.abs(soft[3:15] - _STRINGS_SOFT[3:15]).mean(axis=0)
        bare = float(np.sort(differs)[:w // 4].mean())
        if best is None or bare < best[0]:
            best = (bare, track, differs)
    return best[1], best[2]


def _bar(track: np.ndarray, differs: np.ndarray, fish: float | None) -> tuple[float | None, float | None]:
    """The framed block on the strings: a thin light upright line at both ends, and between them
    something else than the bare strings."""
    n = track.shape[1]
    rows = slice(3, 15)
    level = np.median(track[rows], axis=0)
    pad = np.pad(level, 2, mode="edge")
    edge = np.clip(level - np.maximum(pad[:-4], pad[4:]), 0, 25)
    known = np.ones(n)
    if fish is not None:                      # the dagger's blade is upright and light as well
        a, b = max(0, int(fish) - 5), min(n, int(fish) + 6)
        edge[a:b] *= 0.3
        known[a:b] = 0
    inside = np.concatenate(([0.0], np.cumsum(np.where(known > 0, np.clip(differs, 0, 18) - BARE_MAX, 0))))
    left = np.arange(n)
    # score[l, r]: both edges, plus how much of the stretch is bar and how little of the rest is.
    score = edge[:, None] + edge[None, :] + 0.35 * (inside[1:][None, :] - inside[:-1][:, None])
    width = left[None, :] - left[:, None]
    score[width < 0.04 * n] = -1e9
    l, r = np.unravel_index(int(score.argmax()), score.shape)
    part = differs[l:r + 1][known[l:r + 1] > 0]
    if score[l, r] < 14 or not part.size or (part >= BARE_MAX).mean() < 0.5:
        return None, None
    return float(l), float(r)


def analyze(img: np.ndarray) -> ReelState | None:
    """Fish and bar in a strip placed by find_guitar. None once the guitar has gone. Positions
    are in small-picture px along the track."""
    gh, gw = GUITAR.shape
    if img.shape[0] < 40 or img.shape[1] < 200:
        return None
    s = (gw + 2 * SLACK_X) / img.shape[1]
    small = _grey(img, gw + 2 * SLACK_X, int(round(img.shape[0] * s)))
    # Where the guitar is now: it slides in from below and settles.
    hs = cv2.resize(small, (small.shape[1] // 2, small.shape[0] // 2),
                    interpolation=cv2.INTER_AREA)
    score, x, y = _match(hs, *GUITAR_HALF)
    if score < UI_MIN - 0.1:
        return None
    x0, y0 = max(0, 2 * x - 2), max(0, 2 * y - 2)
    score, x, y = _match(small[y0:y0 + gh + 5, x0:x0 + gw + 5], GUITAR, GUITAR_MASK)
    if score < UI_MIN or not _guitar_is_dark(small, x0 + x, y0 + y):
        return None
    gx, gy = x0 + x, y0 + y
    tx = gx + TRACK_X
    band = small[gy:gy + DAGGER.shape[0] + 1, max(0, tx - FISH_MID):tx + TRACK_W + FISH_MID]
    score, fx, _ = _match(band, DAGGER, DAGGER_MASK)
    fish = float(min(max(fx + max(0, tx - FISH_MID) + FISH_MID - tx, 0), TRACK_W - 1))
    if score < FISH_MIN:
        fish = None
    left, right = _bar(*_unlike_strings(small, tx, gy + TRACK_Y), fish)
    if fish is None and left is None:
        # The guitar is there, but an effect hides the rest: say so without inventing anything.
        return ReelState(width=TRACK_W, fish_x=None, bar_left=None, bar_right=None)
    return ReelState(width=TRACK_W, fish_x=fish, bar_left=left, bar_right=right)


def analyze_shaken(img: np.ndarray, bar_w: float, fish: float | None) -> ReelState | None:
    """The bar alone, for the moment a Soul Judgement hit shakes the guitar and puts a ring and
    smoke over it: analyze() no longer knows the guitar then, but the bar can often be read, and
    steering it blind for that long lets it slide off. A weaker match is taken, so only a bar as
    wide as it was before (bar_w) counts. fish: where the stunned fish is, to tell its blade from
    the bar's ends. Both in small-picture px."""
    gh, gw = GUITAR.shape
    if img.shape[0] < 40 or img.shape[1] < 200:
        return None
    s = (gw + 2 * SLACK_X) / img.shape[1]
    small = _grey(img, gw + 2 * SLACK_X, int(round(img.shape[0] * s)))
    score, x, y = _match(small, GUITAR, GUITAR_MASK)
    if score < SHAKEN_MIN or not _guitar_is_dark(small, x, y):
        return None
    left, right = _bar(*_unlike_strings(small, x + TRACK_X, y + TRACK_Y), fish)
    if left is None or abs(right - left - bar_w) > SHAKEN_WIDTH * bar_w:
        return None
    return ReelState(width=TRACK_W, fish_x=None, bar_left=left, bar_right=right)


# --------------------------------------------------------------------------- Soul Judgement
KNIFE_TRACK_W = 430.7           # track width at the size KNIFE was cut at (its "units")
KNIFE_HOLE = 127.0              # the hole's middle column inside KNIFE
KNIFE_MIN = 0.78                # match when it is really found: ~0.9, or ~0.7 at a wrong size
PAD = 6                         # units around the blade in SoulJudgement.place
LOOK_EVERY_S = 0.1              # how often to look for the knife
# From a screen capture to the game acting on the click it leads to. Corrected after each hit: the
# line stays where the game says it was hit.
CLICK_LAG_S = 0.045
MAX_LAG_S = 0.15
MAX_STEP_S = 0.04               # one click changes the lag by no more than this
LATE_S = 0.03                   # further past the hole than this: too late, don't click
_BRIGHT = KNIFE > 105           # the line is black: seen best over the blade's light parts
_BRIGHT_N = np.count_nonzero(_BRIGHT, axis=0)
_BRIGHT_SUM = np.where(_BRIGHT, KNIFE, 0).sum(axis=0)


def light_ratio(knife: np.ndarray) -> np.ndarray:
    """How bright each column's light parts are in a grey picture of the blade (KNIFE's size),
    1 being as usual."""
    ratio = np.ones(KNIFE.shape[1], np.float32)
    ok = _BRIGHT_N >= 4
    ratio[ok] = np.where(_BRIGHT, knife, 0).sum(axis=0)[ok] / _BRIGHT_SUM[ok]
    return ratio / max(0.2, float(np.median(ratio[ok])))      # screen tint or brightness


# After a click the line stands still, but a hit makes the knife ~11% larger, shakes it and puts
# smoke over it. The line is then looked for as a thin dark stripe across the light strip along
# the blade's top, which the hole does not reach.
GROWN = (1.0, 0.95, 0.9)        # sizes to try, as a change of units per px
GROWN_FINE = 0.02               # ... and then this much to either side of the best one
PAD_AFTER = 24
AFTER_EVERY_S = 0.04
AFTER_MIN = 0.78                # match needed to read the line
_TOP = slice(1, 11)


def _stripes(pic: np.ndarray) -> np.ndarray:
    """How much darker each px of the blade's top is than the px on both sides of it."""
    p = np.pad(cv2.GaussianBlur(pic, (3, 1), 0)[_TOP], ((0, 0), (9, 9)), mode="edge")
    n = pic.shape[1]
    left = np.maximum(p[:, 1:1 + n], p[:, 3:3 + n])
    right = np.maximum(p[:, 15:15 + n], p[:, 17:17 + n])
    return np.minimum(left, right) - p[:, 9:9 + n]


_USUAL_STRIPES = np.maximum(_stripes(KNIFE), 0)


def stopped_line(knife: np.ndarray) -> float | None:
    """Middle column of the line standing somewhere near the hole in a grey picture of the blade
    (KNIFE's size), or None if it can't be told."""
    a = int(KNIFE_HOLE) - 45
    part = ((_stripes(knife) - _USUAL_STRIPES) > 12).mean(axis=0)[a:a + 91]
    if part.max() < 0.7:
        return None
    cols = np.flatnonzero(part >= part.max() - 0.12)
    if cols[-1] - cols[0] > 8:
        return None                               # two of them: which is it?
    return float(a + (cols * part[cols]).sum() / part[cols].sum())


def find_line(ratio: np.ndarray, usual: np.ndarray) -> float | None:
    """The sweeping line's middle column: where the blade is much darker than it was before
    (usual: the brightest each column has been, at most 1)."""
    dark = np.clip(0.85 * np.minimum(usual, 1.0) - ratio, 0, None)
    dark[_BRIGHT_N < 4] = 0
    cols = np.flatnonzero(dark > 0.15)
    if not cols.size or cols.size > 40:
        return None
    groups = np.split(cols, np.flatnonzero(np.diff(cols) > 3) + 1)
    g = max(groups, key=lambda c: float(dark[c].sum()))
    if not 3 <= g[-1] - g[0] + 1 <= 16 or dark[g].max() < 0.3:
        return None
    return float((g * dark[g]).sum() / dark[g].sum())


class SoulJudgement:
    """Watches for the knife during a reel and says when to click. All times in seconds."""

    def __init__(self) -> None:
        self.lag = CLICK_LAG_S
        self.scale: float | None = None      # units per screen px, once a knife has been seen
        self.reset()

    def reset(self) -> None:
        """Call at the start of each reel (keeps what was learned about the click's lag)."""
        self.place: tuple[int, int, int, int] | None = None   # the blade on screen
        self.usual: np.ndarray | None = None  # brightest each blade column has been
        self.points: list[tuple[float, float]] = []
        self.clicked: tuple[float, float] | None = None   # time, the line's speed
        self.after: list[tuple[float, float]] = []   # where the line stands after the click
        self.after_look: float | None = None
        self.grown = 1.0
        self.gone_since: float | None = None
        self.last_look = -1.0
        self.report: str | None = None       # how the last click went, for the log

    def search_rect(self, client_w: int, client_h: int, track_w: float, reel_top: int
                    ) -> tuple[int, int, int, int]:
        """The part of the window the knife can show in."""
        w = int(round(1.0 * track_w))
        top = int(0.38 * client_h)
        return (client_w // 2 - w // 2, top, w, max(1, reel_top - top))

    def wants_look(self, t: float) -> bool:
        return self.place is None and t - self.last_look >= LOOK_EVERY_S

    def look(self, img: np.ndarray, rect: tuple[int, int, int, int], track_w: float,
             t: float) -> bool:
        """Search rect's capture for the knife. True if it is there."""
        self.last_look = t
        base = KNIFE_TRACK_W / track_w
        scales = [self.scale] if self.scale else [base * k for k in
                                                  (0.8, 0.86, 0.93, 1.0, 1.07, 1.15, 1.23)]
        best = None
        first = _shrink(img, scales[-1] / 2)
        for s in scales:
            g = first if s == scales[-1] else cv2.resize(
                first, (int(round(img.shape[1] * s / 2)), int(round(img.shape[0] * s / 2))),
                interpolation=cv2.INTER_LINEAR)
            score, x, y = _match(g, *KNIFE_HALF)
            if best is None or score > best[0]:
                best = (score, s, 2 * x, 2 * y)
        if best is None or best[0] < KNIFE_MIN - 0.2:
            return False
        fine = None
        _, s0, x, y = best
        for s in (s0 * k for k in ((0.985, 1.0, 1.015) if self.scale else
                                   (0.96, 0.97, 0.98, 0.99, 1.0, 1.01, 1.02, 1.03, 1.04))):
            # Same corner of the screen, at this scale.
            px, py = int(x / s0), int(y / s0)
            a, b = max(0, px - int(12 / s)), max(0, py - int(8 / s))
            part = img[b:b + int((KNIFE.shape[0] + 16) / s), a:a + int((KNIFE.shape[1] + 24) / s)]
            g = _grey(part, int(round(part.shape[1] * s)), int(round(part.shape[0] * s)))
            score, fx, fy = _match(g, KNIFE, KNIFE_MASK)
            if fine is None or score > fine[0]:
                fine = (score, s, a + fx / s, b + fy / s)
        score, s, fx, fy = fine
        # The hole is in the middle of the window (the knife pops in, growing, then settles).
        if score < KNIFE_MIN or abs(fx + KNIFE_HOLE / s - img.shape[1] / 2) > 10 / s:
            return False
        self._put(rect[0] + fx, rect[1] + fy, s)
        self.points, self.after, self.clicked, self.gone_since = [], [], None, None
        self.usual = None
        return True

    def _put(self, x: float, y: float, s: float) -> None:
        """The blade's top left corner is at (x, y) on screen, at s units per px. place is a
        little larger, to follow it while it pops in."""
        self._now = (x, y, s)
        self.place = (int(round(x - PAD / s)), int(round(y - PAD / s)),
                      int(round((KNIFE.shape[1] + 2 * PAD) / s)),
                      int(round((KNIFE.shape[0] + 2 * PAD) / s)))

    def update(self, img: np.ndarray, t: float) -> float | None:
        """Feed a capture of self.place taken at time t. Returns when to click (a time on the same
        clock, maybe already past) once that is known, else None. After clicking call fired()."""
        if self.clicked is not None:
            self._watch_result(img, t)
            return None
        s0 = self._now[2]
        best = None
        for s in (s0, s0 * 0.985, s0 * 1.015):
            grey = _grey(img, int(round(img.shape[1] * s)), int(round(img.shape[0] * s)))
            found = (*_match(grey, KNIFE, KNIFE_MASK), s, grey)
            if best is None or found[0] > best[0] + 0.01:
                best = found
        score, x, y, s, grey = best
        if 0.4 <= score < KNIFE_MIN and not self.points:
            # Taken for a smaller one while it was still growing: search again.
            self.place, self.last_look = None, -1.0
            return None
        if score < 0.4:
            if self.gone_since is None:
                self.gone_since = t
            if t - self.gone_since > 0.12:
                self.place = None
            return None
        self.gone_since = None
        ratio = light_ratio(grey[y:y + KNIFE.shape[0], x:x + KNIFE.shape[1]])
        if (s != s0 or abs(x - PAD) > 2 or abs(y - PAD) > 2):
            # Still growing or settling: follow it, and look at the blade afresh.
            self._put(self.place[0] + x / s, self.place[1] + y / s, s)
            self.usual, self.points = None, []
            return None
        if self.usual is None:
            self.usual = ratio
            return None
        x = find_line(ratio, self.usual)
        self.usual = np.maximum(self.usual, ratio)
        if x is None:
            return None
        if self.points and (t - self.points[-1][0] > 0.12 or abs(x - self.points[-1][1]) > 40):
            self.points = []
        self.points.append((t, x))
        self.points = [p for p in self.points if t - p[0] <= 0.2]
        if len(self.points) < 4 or t - self.points[0][0] < 0.05:
            return None
        ts, xs = np.array(self.points).T
        v, at = np.polyfit(ts - t, xs, 1)
        if np.abs(at + v * (ts - t) - xs).max() > 5 or not 60 <= abs(v) <= 900:
            if len(self.points) > 6:
                self.points = self.points[-3:]
            return None
        left = (KNIFE_HOLE - at) / v              # seconds until the line is on the hole
        if left < self.lag - LATE_S:
            return None                           # past it, or too late to make it
        self.scale = self._now[2]
        self._speed = float(v)
        return t + left - self.lag

    def fired(self, t: float) -> None:
        self.clicked = (t, self._speed)
        self.after = []
        self.gone_since = None
        self.grown = 1.0
        self.size: float | None = None           # the size it was last seen at, as in GROWN
        x, y, s = self._now                      # room for the knife to grow and shake
        self.place = (int(round(x - PAD_AFTER / s)), int(round(y - PAD_AFTER / s)),
                      int(round((KNIFE.shape[1] + 2 * PAD_AFTER) / s)),
                      int(round((KNIFE.shape[0] + 2 * PAD_AFTER) / s)))

    def _watch_result(self, img: np.ndarray, t: float) -> None:
        """After the click: collect where the line stands, until the knife has gone."""
        since = t - self.clicked[0]
        if since < 0.05 or self.after_look is not None and 0 <= t - self.after_look < AFTER_EVERY_S:
            return
        self.after_look = t
        s0 = self._now[2]
        best = None
        sizes = GROWN if self.size is None else (self.size - GROWN_FINE, self.size,
                                                 self.size + GROWN_FINE)
        for k in sizes:
            s = s0 * k
            grey = _grey(img, int(round(img.shape[1] * s)), int(round(img.shape[0] * s)))
            score, x, y = _match(grey, KNIFE, KNIFE_MASK)
            if best is None or score > best[0]:
                best = (score, k, grey[y:y + KNIFE.shape[0], x:x + KNIFE.shape[1]])
        score, k, blade = best
        self.size = k if score >= 0.6 else None
        if score >= 0.6:
            self.gone_since = None
            if score >= AFTER_MIN:
                x = stopped_line(blade)
                if x is not None:
                    self.after.append((t, x))
                    self.grown = max(self.grown, 1 / k)
        elif self.gone_since is None:
            self.gone_since = t
        # The hit's burst covers the blade for a moment.
        if self.gone_since is not None and t - self.gone_since > 0.3 or since > 2.0:
            self._learn()
            self.place, self.clicked, self.gone_since = None, None, None

    def _learn(self) -> None:
        """Compare where the line stopped with the hole, and correct the lag for the next one."""
        if self.clicked is None:
            return
        self.report = "clicked, could not see where the line stopped"
        if len(self.after) < 3:
            return
        xs = np.array([x for _, x in self.after])
        mid = float(np.median(xs))
        near = np.abs(xs - mid) <= 4.0
        if near.sum() < 3 or near.mean() < 0.6:
            return                                # not standing still
        late = (mid - KNIFE_HOLE) / self.clicked[1]    # > 0: it was hit past the hole
        step = min(MAX_STEP_S, max(-MAX_STEP_S, 0.6 * late))
        self.lag = min(MAX_LAG_S, max(0.0, self.lag + step))
        self.report = "%s, %.0f ms %s the middle, lag now %.0f ms" % (
            "hit" if self.grown > 1.05 else "clicked", abs(late) * 1000,
            "after" if late > 0 else "before", self.lag * 1000)
