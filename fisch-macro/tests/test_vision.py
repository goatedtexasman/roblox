"""Synthetic-image tests for vision.py.

Run with either:
    python -m pytest fisch-macro/tests/test_vision.py
    python fisch-macro/tests/test_vision.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402

from config import Config  # noqa: E402
from vision import ReelState, analyze_reel, color_mask, find_color_blob  # noqa: E402

W, H = 600, 20
BG = (30, 60, 110)          # dark blue water-ish background
FISH = (67, 75, 91)
BAR = (240, 240, 240)


def make_cfg() -> Config:
    # These tests cover exact-colour matching; bright mode has its own tests below.
    return Config(fish_color=list(FISH), bar_color=list(BAR), fish_tol=18, bar_tol=22, min_pixels=3,
                  bar_mode="color")


def blank(w: int = W, h: int = H, color=BG) -> np.ndarray:
    img = np.empty((h, w, 3), dtype=np.uint8)
    img[:] = color
    return img


def draw_bar(img, left, right, top=2, bottom=18, color=BAR):
    img[top:bottom, left:right + 1] = color


def draw_fish(img, cx, half=8, top=3, bottom=17, color=FISH):
    img[top:bottom, max(cx - half, 0):min(cx + half, img.shape[1] - 1) + 1] = color


# ----------------------------------------------------------------------------- tests

def test_empty_frame_is_none():
    assert analyze_reel(blank(), make_cfg()) is None


def test_bar_only():
    img = blank()
    draw_bar(img, 200, 319)
    st = analyze_reel(img, make_cfg())
    assert st is not None and st.width == W
    assert st.fish_x is None
    assert st.bar_left == 200 and st.bar_right == 319
    assert abs(st.bar_center - 259.5) < 1e-9


def test_fish_only():
    img = blank()
    draw_fish(img, 410)
    st = analyze_reel(img, make_cfg())
    assert st is not None
    assert st.bar_left is None and st.bar_right is None and st.bar_center is None
    assert abs(st.fish_x - 410) <= 1


def test_fish_overlapping_bar_middle():
    img = blank()
    draw_bar(img, 150, 300)
    draw_fish(img, 225)       # fish drawn on top, hides the middle of the bar
    st = analyze_reel(img, make_cfg())
    assert st is not None
    assert abs(st.bar_left - 150) <= 2 and abs(st.bar_right - 300) <= 2, st
    assert abs(st.fish_x - 225) <= 1


def test_fish_overlapping_bar_full_height():
    # Fish taller than bar -> bar columns fully hidden; must still bridge.
    img = blank()
    draw_bar(img, 100, 260, top=4, bottom=16)
    draw_fish(img, 180, half=12, top=0, bottom=20)
    st = analyze_reel(img, make_cfg())
    assert abs(st.bar_left - 100) <= 2 and abs(st.bar_right - 260) <= 2, st
    assert abs(st.fish_x - 180) <= 1


def test_wide_fish_gap_beyond_8_percent_bridged():
    # Fish run (61 px) is wider than 8% of width (48 px) but the gap is the fish.
    img = blank()
    draw_bar(img, 50, 400)
    draw_fish(img, 200, half=30, top=0, bottom=20)
    st = analyze_reel(img, make_cfg())
    assert abs(st.bar_left - 50) <= 2 and abs(st.bar_right - 400) <= 2, st
    assert abs(st.fish_x - 200) <= 1


def test_two_separate_bars_not_merged_without_fish():
    # A large gap (> 8%) with no fish in it must not be bridged; largest run wins.
    img = blank()
    draw_bar(img, 20, 80)
    draw_bar(img, 300, 450)
    st = analyze_reel(img, make_cfg())
    assert st.bar_left == 300 and st.bar_right == 450


def test_fish_at_far_left():
    img = blank()
    draw_bar(img, 0, 120)
    draw_fish(img, 0, half=8)
    st = analyze_reel(img, make_cfg())
    assert st.fish_x is not None and st.fish_x <= 5
    assert st.bar_left <= 2 and abs(st.bar_right - 120) <= 2


def test_fish_at_far_right():
    img = blank()
    draw_bar(img, 470, W - 1)
    draw_fish(img, W - 1, half=8)
    st = analyze_reel(img, make_cfg())
    assert st.fish_x is not None and st.fish_x >= W - 6
    assert abs(st.bar_left - 470) <= 2 and st.bar_right >= W - 3


def test_noise_pixels_ignored():
    rng = np.random.default_rng(1)
    img = blank()
    img += rng.integers(0, 12, img.shape, dtype=np.uint8)  # sensor-ish noise
    draw_bar(img, 220, 340)
    draw_fish(img, 90)
    # Sprinkle isolated fish- and bar-coloured pixels (no column gets >= 3 hits).
    for color in (FISH, BAR):
        xs = rng.choice(W, size=40, replace=False)
        ys = rng.integers(0, H, size=40)
        keep = (xs < 210) | (xs > 350)
        keep &= np.abs(xs - 90) > 15
        img[ys[keep], xs[keep]] = color
    st = analyze_reel(img, make_cfg())
    assert abs(st.bar_left - 220) <= 2 and abs(st.bar_right - 340) <= 2, st
    assert abs(st.fish_x - 90) <= 1


def test_implausibly_wide_fish_ignored():
    img = blank()
    img[5:15, 0:300] = FISH       # 50% of width: not a fish
    draw_bar(img, 400, 500)
    st = analyze_reel(img, make_cfg())
    assert st.fish_x is None
    assert st.bar_left == 400 and st.bar_right == 500


def test_translucent_bar_within_tolerance():
    # Bar ~92% white over a varying background: colour shifts a few units per column.
    rng = np.random.default_rng(7)
    img = blank()
    bg = rng.integers(0, 255, (H, W, 3)).astype(np.float32)
    img[:] = bg.astype(np.uint8)
    alpha = 0.92
    l, r = 260, 380
    region = alpha * np.array(BAR, np.float32) + (1 - alpha) * bg[2:18, l:r + 1]
    img[2:18, l:r + 1] = np.clip(region, 0, 255).astype(np.uint8)
    draw_fish(img, 300)
    st = analyze_reel(img, make_cfg())
    assert st is not None
    assert abs(st.bar_left - l) <= 2 and abs(st.bar_right - r) <= 2, st
    assert abs(st.fish_x - 300) <= 1


def test_color_mask_tolerance():
    img = np.array([[[100, 100, 100], [118, 100, 82], [119, 100, 100]]], dtype=np.uint8)
    m = color_mask(img, (100, 100, 100), 18)
    assert m.dtype == bool and m.shape == (1, 3)
    assert m.tolist() == [[True, True, False]]
    # no uint8 wraparound
    img2 = np.array([[[0, 0, 0], [255, 255, 255]]], dtype=np.uint8)
    assert color_mask(img2, (250, 250, 250), 10).tolist() == [[False, True]]


def test_find_color_blob():
    img = blank(200, 100)
    assert find_color_blob(img, (255, 255, 255), 10, 5) is None
    img[40:50, 60:80] = (255, 255, 255)
    assert find_color_blob(img, (255, 255, 255), 10, 5) == (70, 44)  # mean (69.5, 44.5), Python round-half-even
    assert find_color_blob(img, (255, 255, 255), 10, 1000) is None


def test_reelstate_bar_center():
    assert ReelState(100, None, 10.0, 30.0).bar_center == 20.0
    assert ReelState(100, 5.0, None, None).bar_center is None


def test_timing():
    cfg = make_cfg()
    img = blank()
    draw_bar(img, 150, 300)
    draw_fish(img, 225)
    for _ in range(50):
        analyze_reel(img, cfg)
    n = 2000
    t0 = time.perf_counter()
    for _ in range(n):
        analyze_reel(img, cfg)
    ms = (time.perf_counter() - t0) * 1000 / n
    print(f"\nanalyze_reel 600x20: {ms:.3f} ms/call")
    assert ms < 5.0  # generous ceiling for slow CI; target is < 1 ms


# ----------------------------------------------------------------------------- bright mode
# The default mode: the bar is any bright pixel on a dark track. Colours below are the ones
# measured from a real Luminescent Oath reel (white -> lavender -> blue -> deep blue) and its
# navy slash effect.

TRACK = (46, 37, 45)
BAR_COLORS = [(241, 241, 241), (211, 207, 241), (157, 151, 242), (104, 92, 243), (31, 15, 241)]
SLASH = (0, 0, 127)


def bright_cfg() -> Config:
    return Config(fish_color=list(FISH), fish_tol=18, min_pixels=3)


def track_strip(w: int = W, h: int = 8) -> np.ndarray:
    return blank(w, h, TRACK)


def test_bright_bar_any_colour():
    for color in BAR_COLORS:
        img = track_strip()
        draw_bar(img, 200, 330, top=0, bottom=8, color=color)
        draw_fish(img, 265, half=3, top=0, bottom=8)
        st = analyze_reel(img, bright_cfg())
        assert st is not None, color
        assert abs(st.bar_left - 200) <= 1 and abs(st.bar_right - 330) <= 1, (color, st)
        assert abs(st.fish_x - 265) <= 1, (color, st)


def test_bright_bar_shrunk_with_slash_across():
    img = track_strip()
    draw_bar(img, 300, 390, top=0, bottom=8, color=BAR_COLORS[-1])     # 15% of the track
    for y in range(8):                                                 # diagonal navy slash
        img[y, 330 + 2 * y:336 + 2 * y] = SLASH
    draw_fish(img, 352, half=3, top=0, bottom=8)
    st = analyze_reel(img, bright_cfg())
    assert st is not None
    assert abs(st.bar_left - 300) <= 1 and abs(st.bar_right - 390) <= 1, st


def test_bright_ui_gone_is_none():
    # After a catch the UI fades out and bright ground fills the strip.
    rng = np.random.default_rng(1)
    img = rng.integers(160, 200, size=(8, W, 3)).astype(np.uint8)
    assert analyze_reel(img, bright_cfg()) is None


def test_bright_half_faded_is_none():
    # Fading: bar still drawn, but the track around it is no longer dark.
    img = blank(W, 8, (175, 135, 170))
    draw_bar(img, 200, 330, top=0, bottom=8)
    assert analyze_reel(img, bright_cfg()) is None


def test_bright_no_bar_is_none():
    # A fish-coloured speck on an empty track doesn't keep the reel "alive".
    img = track_strip()
    draw_fish(img, 50, half=3, top=0, bottom=8)
    assert analyze_reel(img, bright_cfg()) is None


# ----------------------------------------------------------------------------- white mode
# Only the regular white bar counts: every channel >= white_min and the channels close together.
# Colours are measured from real reels.

WHITE = (241, 241, 241)
WHITE_EDGES = [(220, 224, 231), (206, 213, 224)]     # anti-aliased bar edge next to the fish line
DARK_TRACK = (17, 11, 17)                            # track over dark ground
ARROW = (133, 134, 136)                              # grey arrow icons drawn on the bar
REAL_SHOT = Path(__file__).resolve().parent.parent / "calib_screenshot.png"
RW, RH = 711, 7                                      # real reel strip size


def white_cfg() -> Config:
    return Config(fish_color=list(FISH), fish_tol=18, min_pixels=3, bar_mode="white")


def pink_sand(w: int = RW, h: int = RH, seed: int = 3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = np.empty((h, w, 3), np.uint8)
    img[..., 0] = rng.integers(175, 201, (h, w))
    img[..., 1] = rng.integers(127, 161, (h, w))
    img[..., 2] = rng.integers(168, 201, (h, w))
    return img


def test_white_bar_on_dark_track():
    for track in (TRACK, DARK_TRACK):
        img = blank(RW, RH, track)
        draw_bar(img, 148, 563, top=0, bottom=RH, color=WHITE)
        draw_fish(img, 420, half=3, top=0, bottom=RH)
        st = analyze_reel(img, white_cfg())
        assert st is not None, track
        assert abs(st.bar_left - 148) <= 1 and abs(st.bar_right - 563) <= 1, (track, st)
        assert abs(st.fish_x - 420) <= 1, (track, st)
        assert st.width == RW


def test_white_bar_only_no_fish():
    img = blank(RW, RH, TRACK)
    draw_bar(img, 30, 200, top=0, bottom=RH, color=WHITE)
    st = analyze_reel(img, white_cfg())
    assert st is not None and st.fish_x is None
    assert abs(st.bar_left - 30) <= 1 and abs(st.bar_right - 200) <= 1, st


def test_white_fish_overlapping_bar():
    # Fish line drawn across the full height of the bar: hides those columns completely.
    img = blank(RW, RH, TRACK)
    draw_bar(img, 148, 563, top=0, bottom=RH, color=WHITE)
    draw_fish(img, 356, half=3, top=0, bottom=RH)
    st = analyze_reel(img, white_cfg())
    assert st is not None
    assert abs(st.bar_left - 148) <= 1 and abs(st.bar_right - 563) <= 1, st
    assert abs(st.fish_x - 356) <= 1, st
    # Fish wider than 8% of the strip, sitting inside the bar: still bridged.
    img = blank(RW, RH, TRACK)
    draw_bar(img, 100, 600, top=0, bottom=RH, color=WHITE)
    draw_fish(img, 350, half=35, top=0, bottom=RH)
    st = analyze_reel(img, white_cfg())
    assert abs(st.bar_left - 100) <= 1 and abs(st.bar_right - 600) <= 1, st
    assert abs(st.fish_x - 350) <= 1, st


def test_white_antialiased_edges_kept():
    # The bar columns right next to the fish line are blended toward it; they must still count,
    # otherwise the bar splits around the fish.
    img = blank(RW, RH, TRACK)
    draw_bar(img, 148, 563, top=0, bottom=RH, color=WHITE)
    draw_fish(img, 356, half=3, top=0, bottom=RH)
    for i, c in enumerate(WHITE_EDGES):
        img[:, 356 - 4 - i] = c
        img[:, 356 + 4 + i] = c
    # ... and the bar's own outer edges are anti-aliased too
    img[:, 148] = WHITE_EDGES[1]
    img[:, 563] = WHITE_EDGES[1]
    from vision import bar_mask
    m = bar_mask(img, white_cfg())
    for c in WHITE_EDGES:
        px = np.array([[c]], np.uint8)
        assert bar_mask(px, white_cfg())[0, 0], c
    assert m[:, 148].all() and m[:, 563].all()
    st = analyze_reel(img, white_cfg())
    assert st is not None
    assert abs(st.bar_left - 148) <= 1 and abs(st.bar_right - 563) <= 1, st
    assert abs(st.fish_x - 356) <= 1, st


def test_white_pink_sand_not_bar():
    # Pink sand showing through (or filling the strip as the UI fades) is bright but not white.
    img = pink_sand()
    assert analyze_reel(img, white_cfg()) is None
    from vision import bar_mask
    assert not bar_mask(img, white_cfg()).any()
    # Bright mode would call the whole strip bar-coloured (then reject it by the 95% rule).
    assert bar_mask(img, bright_cfg()).mean() > 0.9


def test_white_bar_over_sand_track():
    # Track over pink sand: translucent dark track lets the sand tint through.
    img = blank(RW, RH, TRACK)
    img[:, :60] = pink_sand(60, RH)            # sand-coloured specks at one end: not the bar
    draw_bar(img, 300, 450, top=0, bottom=RH, color=WHITE)
    draw_fish(img, 380, half=3, top=0, bottom=RH)
    st = analyze_reel(img, white_cfg())
    assert st is not None
    assert abs(st.bar_left - 300) <= 1 and abs(st.bar_right - 450) <= 1, st


def test_white_coloured_bar_not_detected():
    # Lavender / blue bars (Luminescent Oath) are ignored in white mode, found in bright mode.
    for color in BAR_COLORS[1:]:
        img = blank(RW, RH, TRACK)
        draw_bar(img, 200, 400, top=0, bottom=RH, color=color)
        assert analyze_reel(img, white_cfg()) is None, color
        st = analyze_reel(img, bright_cfg())
        assert st is not None, color
        assert abs(st.bar_left - 200) <= 1 and abs(st.bar_right - 400) <= 1, (color, st)
    # The navy slash isn't white either.
    img = blank(RW, RH, TRACK)
    img[:, 200:260] = SLASH
    assert analyze_reel(img, white_cfg()) is None


def test_white_arrow_icon_gap_bridged():
    img = blank(RW, RH, TRACK)
    draw_bar(img, 148, 563, top=0, bottom=RH, color=WHITE)
    img[:, 170:190] = ARROW                   # grey arrows cover the full strip height
    img[:, 520:540] = ARROW
    draw_fish(img, 356, half=3, top=0, bottom=RH)
    st = analyze_reel(img, white_cfg())
    assert st is not None
    assert abs(st.bar_left - 148) <= 1 and abs(st.bar_right - 563) <= 1, st
    assert abs(st.fish_x - 356) <= 1, st


def test_white_snowy_background_is_none():
    # Very bright, near-white ground right across the strip (e.g. snow once the UI fades).
    rng = np.random.default_rng(5)
    img = rng.integers(228, 256, size=(RH, RW, 3)).astype(np.uint8)
    img[..., 2] = np.maximum(img[..., 0], img[..., 1])     # keep it grey-white
    assert analyze_reel(img, white_cfg()) is None
    img = blank(RW, RH, WHITE)
    assert analyze_reel(img, white_cfg()) is None
    draw_fish(img, 356, half=3, top=0, bottom=RH)          # even with something fish-coloured
    assert analyze_reel(img, white_cfg()) is None


def test_white_no_bar_is_none():
    img = blank(RW, RH, TRACK)
    draw_fish(img, 50, half=3, top=0, bottom=RH)
    assert analyze_reel(img, white_cfg()) is None
    assert analyze_reel(blank(RW, RH, TRACK), white_cfg()) is None


def test_white_thresholds_from_config():
    img = blank(RW, RH, TRACK)
    draw_bar(img, 200, 400, top=0, bottom=RH, color=(190, 190, 190))   # dim grey-white bar
    assert analyze_reel(img, white_cfg()) is None
    cfg = white_cfg()
    cfg.white_min = 180
    st = analyze_reel(img, cfg)
    assert st is not None and abs(st.bar_left - 200) <= 1 and abs(st.bar_right - 400) <= 1
    img = blank(RW, RH, TRACK)
    draw_bar(img, 200, 400, top=0, bottom=RH, color=(211, 207, 241))  # spread 34
    cfg = white_cfg()
    cfg.white_spread = 40
    assert analyze_reel(img, cfg) is not None
    cfg.white_spread = 30
    assert analyze_reel(img, cfg) is None


def test_white_mask_matches_definition():
    # Every channel >= white_min and max - min <= white_spread, on random pixels.
    from vision import bar_mask
    rng = np.random.default_rng(11)
    img = rng.integers(150, 256, size=(40, 300, 3)).astype(np.uint8)
    cfg = white_cfg()
    lo, hi = img.min(axis=2).astype(int), img.max(axis=2).astype(int)
    want = (lo >= cfg.white_min) & (hi - lo <= cfg.white_spread)
    got = bar_mask(img, cfg)
    assert got.dtype == bool and got.shape == (40, 300)
    assert want.any() and not want.all()
    assert np.array_equal(got, want)
    # boundaries
    px = np.array([[[200, 200, 200], [199, 230, 230], [200, 230, 230], [200, 231, 215]]], np.uint8)
    assert bar_mask(px, cfg).tolist() == [[True, False, True, False]]


def test_white_real_screenshot():
    if not REAL_SHOT.exists():
        print("SKIP test_white_real_screenshot: calib_screenshot.png missing")
        return
    import autodetect
    from PIL import Image
    img = np.asarray(Image.open(REAL_SHOT).convert("RGB"))
    geom = autodetect.detect_reel_ui(img)
    assert geom is not None
    cfg = white_cfg()
    autodetect.apply(cfg, geom)
    x, y, w, h = geom.region
    st = analyze_reel(img[y:y + h, x:x + w], cfg)
    assert st is not None
    assert abs(st.bar_left - 148) <= 2 and abs(st.bar_right - 563) <= 2, st
    assert st.fish_x is not None and abs(st.fish_x - 356) <= 2, st
    print(f"\nreal screenshot (white mode): fish={st.fish_x:.1f} bar={st.bar_left:.0f}..{st.bar_right:.0f}")


def test_white_timing():
    cfg = white_cfg()
    img = blank(RW, RH, TRACK)
    draw_bar(img, 148, 563, top=0, bottom=RH, color=WHITE)
    img[:, 170:190] = ARROW
    draw_fish(img, 356, half=3, top=0, bottom=RH)
    for _ in range(50):
        analyze_reel(img, cfg)
    n = 2000
    t0 = time.perf_counter()
    for _ in range(n):
        analyze_reel(img, cfg)
    ms = (time.perf_counter() - t0) * 1000 / n
    print(f"\nanalyze_reel white mode 711x7: {ms:.3f} ms/call")
    assert ms < 1.0


# ----------------------------------------------------------------------------- extreme bars
# Control sets the bar's size: 30% of the track at Control 0, the whole track from Control 0.7,
# about 1% at very negative Control (Tryhard Rod).

def test_one_percent_bar_with_fish_inside():
    # 8 px bar (~1% of 711), the 6 px fish line inside it leaves one bright px each side.
    img = blank(RW, RH, TRACK)
    draw_bar(img, 350, 357, top=0, bottom=RH, color=WHITE)
    img[:, 351:357] = FISH
    for cfg in (bright_cfg(), white_cfg()):
        st = analyze_reel(img, cfg)
        assert st is not None, cfg.bar_mode
        assert st.bar_left == 350 and st.bar_right == 357, st
        assert abs(st.fish_x - 353.5) <= 0.5, st


def test_one_percent_bar_with_fish_halo():
    # As drawn in the game: the fish line's anti-aliased edges are bright over the bar.
    img = blank(RW, RH, TRACK)
    draw_bar(img, 400, 406, top=0, bottom=RH, color=WHITE)
    img[:, 400], img[:, 406] = WHITE_EDGES[0], WHITE_EDGES[0]
    img[:, 401:406] = FISH
    st = analyze_reel(img, bright_cfg())
    assert st is not None and st.bar_left == 400 and st.bar_right == 406, st


def test_tiny_bar_mostly_hidden_by_fish():
    # Only a 1 px sliver shows on one side of the fish line: the bar continues under the fish.
    img = blank(RW, RH, TRACK)
    img[:, 300] = WHITE
    img[:, 301:307] = FISH
    st = analyze_reel(img, bright_cfg())
    assert st is not None, "tiny bar behind the fish line lost"
    assert st.bar_left == 300 and st.bar_right == 306, st
    # ... but a lone 1 px speck away from the fish is not a bar
    img = blank(RW, RH, TRACK)
    img[:, 300] = WHITE
    img[:, 501:507] = FISH
    assert analyze_reel(img, bright_cfg()) is None


def test_one_percent_bar_without_fish():
    img = blank(RW, RH, TRACK)
    draw_bar(img, 100, 106, top=0, bottom=RH, color=WHITE)        # 7 px = 1% of 711
    st = analyze_reel(img, bright_cfg())
    assert st is not None and st.bar_left == 100 and st.bar_right == 106, st


# ---------------------------------------------------------------- the track over bright snow

def snow_strip(fish: int, bar=(100, 491), w: int = 1060) -> np.ndarray:
    """Colours measured on a tester's video (2026-12-28): the see-through track is lighter over
    snow, most of all near its ends, where it is within 18 of the fish line on every channel."""
    img = np.full((10, w, 3), (44, 54, 57), np.uint8)
    img[:, :60] = img[:, -60:] = (62, 72, 75)
    img[:, :12] = img[:, -12:] = (185, 213, 220)      # the world, through the end gaps
    img[:, bar[0]:bar[1] + 1] = (241, 241, 241)
    img[:, fish - 4:fish + 5] = (66, 74, 92)
    return img


def test_track_over_snow_is_not_the_fish():
    for fish in (80, 300, 1000):
        st = analyze_reel(snow_strip(fish), Config(), ui_present=True)
        assert abs(st.fish_x - fish) <= 1


def test_bright_end_gap_is_not_part_of_the_bar():
    st = analyze_reel(snow_strip(60), Config(), ui_present=True)
    assert (st.bar_left, st.bar_right) == (100, 491)


def full_bar_strip(fish_at: int | None = 330) -> np.ndarray:
    img = blank(RW, RH, WHITE)
    if fish_at is not None:
        img[:, fish_at - 3:fish_at + 3] = FISH
    return img


def test_full_width_bar_needs_ui_present():
    for cfg in (bright_cfg(), white_cfg()):
        img = full_bar_strip()
        st = analyze_reel(img, cfg, ui_present=True)
        assert st is not None, cfg.bar_mode
        assert st.bar_left == 0 and st.bar_right == RW - 1, st
        assert abs(st.fish_x - 329.5) <= 0.5, st
        # Without the markers it looks just like bright ground after a catch: as before.
        assert analyze_reel(img, cfg) is None
        assert analyze_reel(img, cfg, ui_present=None) is None
        assert analyze_reel(img, cfg, ui_present=False) is None


def test_nearly_full_bar_needs_ui_present():
    # Control 0.65+: the bar covers 95-100% of the track (plus a few px of world at the ends).
    img = blank(RW, RH, TRACK)
    draw_bar(img, 3, RW - 4, top=0, bottom=RH, color=WHITE)
    img[:, 600:606] = FISH
    st = analyze_reel(img, bright_cfg(), ui_present=True)
    assert st is not None and st.bar_left == 3 and st.bar_right == RW - 4, st
    assert analyze_reel(img, bright_cfg(), ui_present=False) is None


def test_full_bar_without_fish_line():
    st = analyze_reel(full_bar_strip(None), bright_cfg(), ui_present=True)
    assert st is not None and st.fish_x is None and st.bar_right - st.bar_left == RW - 1


def test_ui_present_does_not_change_normal_bars():
    img = blank(RW, RH, TRACK)
    draw_bar(img, 148, 363, top=0, bottom=RH, color=WHITE)
    img[:, 250:256] = FISH
    for ui in (None, True, False):
        st = analyze_reel(img, bright_cfg(), ui_present=ui)
        assert st is not None and st.bar_left == 148 and st.bar_right == 363, (ui, st)
    gone = pink_sand()
    assert analyze_reel(gone, white_cfg(), ui_present=True) is None   # no white bar at all
    assert analyze_reel(blank(), make_cfg(), ui_present=True) is None


# ----------------------------------------------------------------------------- end markers
# Crops of the two end markers (vision.marker_boxes) decide whether the reel UI is on screen.
# Colours measured on a real reel video: brown markers at the start, green after Luminescent Oath
# recolours them; pink sand behind them; pink sand / dark ground once the UI has gone.

BROWN = (97, 59, 51)
GREEN = (90, 124, 87)
SAND_L, SAND_R = (156, 120, 152), (165, 128, 160)
DARK_GROUND = (83, 63, 82)
MK_BOX = (2, 13, 22, 33, 2, 14)          # [lx0, lx1, rx0, rx1, y0, y1] in a 36 x 17 test image


def marker_scene(color=BROWN, left_bg=SAND_L, right_bg=SAND_R, left=True, right=True,
                 noise=6, seed=0):
    """A 17 x 36 image with a left marker (pointing right) at x 2..13 and its mirror image
    (pointing left) at x 22..33, rows 2..14, on textured ground."""
    rng = np.random.default_rng(seed)
    img = np.zeros((17, 36, 3), np.int16)
    img[:, :18] = left_bg
    img[:, 18:] = right_bg
    img += rng.integers(-noise, noise + 1, img.shape).astype(np.int16)
    h, w, cy = 13, 12, 8
    for i in range(w):                      # column i from the base: half-height shrinks
        half = (h / 2.0) * (1 - i / w)
        ys = [y for y in range(2, 15) if abs(y - cy) <= half]
        if left:
            img[ys, 2 + i] = color
        if right:
            img[ys, 33 - i] = color
    return np.clip(img, 0, 255).astype(np.uint8)


def marker_crops(img, box=MK_BOX):
    from vision import marker_boxes
    (lx, ly, lw, lh), (rx, ry, rw, rh) = marker_boxes(box, pad=2)
    return img[ly:ly + lh, lx:lx + lw], img[ry:ry + rh, rx:rx + rw]


def test_marker_boxes():
    from vision import marker_boxes
    assert marker_boxes([490, 499, 1212, 1221, 1211, 1221], pad=2) == (
        (488, 1209, 14, 15), (1210, 1209, 14, 15))


def test_markers_present_brown_on_sand():
    from vision import markers_present
    assert markers_present(*marker_crops(marker_scene()))
    assert markers_present(*marker_crops(marker_scene(left_bg=DARK_GROUND, right_bg=SAND_R)))


def test_markers_absent_on_plain_ground():
    from vision import markers_present
    for bgs in ((SAND_L, SAND_R), ((169, 134, 174), (216, 197, 226)), (DARK_GROUND, (108, 94, 109))):
        img = marker_scene(left=False, right=False, left_bg=bgs[0], right_bg=bgs[1], noise=12)
        assert not markers_present(*marker_crops(img)), bgs


def test_markers_need_both_sides():
    from vision import markers_present
    assert not markers_present(*marker_crops(marker_scene(right=False)))
    assert not markers_present(*marker_crops(marker_scene(left=False)))


def test_brown_ground_is_not_markers():
    # Ground the colour of the markers: nothing stands out.
    from vision import markers_present
    img = marker_scene(left=False, right=False, left_bg=BROWN, right_bg=BROWN)
    assert not markers_present(*marker_crops(img))


def test_marker_shapes_must_mirror():
    from vision import marker_shapes
    img = marker_scene(right=False)
    img[2:5, 22:34] = BROWN                  # a brown streak on the right instead of a triangle
    assert marker_shapes(*marker_crops(img)) is None
    assert marker_shapes(*marker_crops(marker_scene())) is not None


def test_recoloured_markers_need_learnt_shapes():
    from vision import marker_shapes, markers_present
    shapes = marker_shapes(*marker_crops(marker_scene()))
    green = marker_crops(marker_scene(color=GREEN, seed=1))
    assert not markers_present(*green)                 # not brown: nothing to learn from
    assert markers_present(*green, shapes)             # same shape, new colour
    gone = marker_crops(marker_scene(left=False, right=False, seed=2))
    assert not markers_present(*gone, shapes)


def test_markers_different_colours_not_present():
    from vision import marker_shapes, markers_present
    shapes = marker_shapes(*marker_crops(marker_scene()))
    img = marker_scene(color=GREEN)
    img[:, :18] = marker_scene(color=BROWN)[:, :18]
    assert not markers_present(*marker_crops(img), shapes)


def test_marker_watch_follows_a_reel():
    from vision import MarkerWatch
    w = MarkerWatch()
    seq = ([(marker_scene(left=False, right=False, seed=s), False) for s in range(3)]      # slide-in
           + [(marker_scene(seed=s), True) for s in range(20)]                             # brown
           + [(marker_scene(color=GREEN, seed=s), True) for s in range(40)]                # recoloured
           + [(marker_scene(left=False, right=False, left_bg=(160, 123, 160),
                            right_bg=(200, 175, 205), noise=15, seed=s), False) for s in range(10)]
           + [(marker_scene(left=False, right=False, left_bg=DARK_GROUND,
                            right_bg=(108, 94, 109), seed=s), False) for s in range(10)])
    for i, (img, want) in enumerate(seq):
        assert w.update(*marker_crops(img)) == want, i


def test_marker_watch_relearns_after_ui_moved():
    # Shapes learnt while the UI was still sliding in (2 px low) are replaced once it settles.
    from vision import MarkerWatch
    w = MarkerWatch()
    low = marker_scene()
    low = np.roll(low, 2, axis=0)
    assert w.update(*marker_crops(low))
    for s in range(3):
        assert w.update(*marker_crops(marker_scene(seed=s)))
    assert w.update(*marker_crops(marker_scene(color=GREEN)))


def test_marker_watch_keeps_shape_while_markers_fade():
    # Real Luminescent Oath marker crops (3440x1440 full screen), left | right (30 and 28 px
    # wide), one row per frame: brown at the reel's start, half-way to green (only part of each
    # marker still within MARKER_TOL of brown), green, and gone after the catch. A shape relearnt
    # from the half-faded frame is a fragment that never matches again.
    from PIL import Image
    from vision import MarkerWatch
    img = np.asarray(Image.open(Path(__file__).with_name("data") / "oath_markers.png")
                     .convert("RGB"))
    h = img.shape[0] // 4
    brown, fading, green, gone = ((img[k * h:(k + 1) * h, :30], img[k * h:(k + 1) * h, 30:])
                                  for k in range(4))
    w = MarkerWatch()
    assert w.update(*brown)
    for i in range(3 * w.relearn):              # past several relearn points
        assert w.update(*fading), i
    for i in range(5):
        assert w.update(*green), i
    assert not w.update(*gone)


def test_marker_watch_resets_on_new_box_size():
    from vision import MarkerWatch
    w = MarkerWatch()
    assert w.update(*marker_crops(marker_scene()))
    l, r = marker_crops(marker_scene(color=GREEN))
    assert not w.update(l[1:], r[1:])                  # other size: old shapes don't apply
    assert w.shapes is None


def test_markers_real_screenshot():
    if not REAL_SHOT.exists():
        print("SKIP test_markers_real_screenshot: calib_screenshot.png missing")
        return
    from PIL import Image
    from vision import MarkerWatch, marker_boxes, markers_present
    img = np.asarray(Image.open(REAL_SHOT).convert("RGB"))
    box = [492, 502, 1214, 1225, 1209, 1221]           # measured on this screenshot
    try:
        import autodetect
        got = autodetect.find_markers(img, int(img.shape[0] * 0.45), with_boxes=True)
        if got is not None:
            box = got[4]
    except TypeError:
        pass                                           # older autodetect without boxes
    (lx, ly, lw, lh), (rx, ry, rw, rh) = marker_boxes(box)
    left, right = img[ly:ly + lh, lx:lx + lw], img[ry:ry + rh, rx:rx + rw]
    assert markers_present(left, right), box
    assert MarkerWatch().update(left, right)
    # the same boxes 100 px higher: just sand
    up = img[ly - 100:ly - 100 + lh, lx:lx + lw], img[ry - 100:ry - 100 + rh, rx:rx + rw]
    assert not markers_present(*up)


def test_marker_timing():
    from vision import MarkerWatch
    w = MarkerWatch()
    brown, green = marker_crops(marker_scene()), marker_crops(marker_scene(color=GREEN))
    w.update(*brown)
    n = 2000
    t0 = time.perf_counter()
    for i in range(n):
        w.update(*(brown if i % 2 else green))
    ms = (time.perf_counter() - t0) * 1000 / n
    print(f"\nMarkerWatch.update: {ms:.3f} ms/call")
    assert ms < 0.5


# ----------------------------------------------------------------------------- runner

# ----- the bar turns dark red while the fish is outside it (seen in game) -----------------------
RED_BAR = (82, 40, 38)


def test_red_bar_counts_in_every_mode():
    for track in (TRACK, DARK_TRACK, (2, 5, 3)):
        img = blank(RW, RH, track)
        draw_bar(img, 0, 158, top=0, bottom=RH, color=RED_BAR)
        draw_fish(img, 245, half=3, top=0, bottom=RH)
        for cfg in (white_cfg(), Config(fish_color=list(FISH), bar_mode="bright"),
                    Config(fish_color=list(FISH), bar_mode="color", bar_color=[241, 241, 241])):
            st = analyze_reel(img, cfg)
            assert st is not None, (track, cfg.bar_mode)
            assert abs(st.bar_left - 0) <= 1 and abs(st.bar_right - 158) <= 1, (track, st)
            assert abs(st.fish_x - 245) <= 1, st


def test_red_bar_switched_off():
    img = blank(RW, RH, DARK_TRACK)
    draw_bar(img, 0, 158, top=0, bottom=RH, color=RED_BAR)
    cfg = white_cfg()
    cfg.extra_bar_colors = []
    assert analyze_reel(img, cfg) is None


def test_brown_marker_colour_is_not_red_bar():
    img = blank(RW, RH, DARK_TRACK)
    draw_bar(img, 100, 300, top=0, bottom=RH, color=(97, 59, 51))
    assert analyze_reel(img, white_cfg()) is None


def test_red_bar_real_screenshot():
    from pathlib import Path
    from PIL import Image
    shot = Path(__file__).resolve().parent / "data" / "red_bar.png"
    if not shot.exists():
        print("  SKIP red_bar.png missing")
        return
    im = np.asarray(Image.open(shot).convert("RGB"))
    strip = im[111:118, 0:445]
    for cfg in (white_cfg(), Config(bar_mode="bright")):
        st = analyze_reel(strip, cfg)
        assert st is not None and st.bar_left == 0 and abs(st.bar_right - 158) <= 1, st
        assert abs(st.fish_x - 245) <= 1, st


def test_wood_ground_is_not_red_bar():
    # After the catch the UI fades and brown wood / dirt shows through the strip. Measured from
    # the user's screenshot: (72,52,38), (72,38,24), (69,35,21) - close to the red bar colour.
    rng = np.random.default_rng(5)
    base = np.array([[72, 52, 38], [72, 38, 24], [69, 35, 21], [58, 30, 20], [56, 41, 31]])
    img = base[rng.integers(0, len(base), size=(RH, RW))] + rng.integers(-3, 4, size=(RH, RW, 3))
    img = np.clip(img, 0, 255).astype(np.uint8)
    for cfg in (white_cfg(), Config(fish_color=list(FISH), bar_mode="bright")):
        assert analyze_reel(img, cfg) is None, cfg.bar_mode
        assert analyze_reel(img, cfg, ui_present=None) is None


def test_wood_in_real_screenshot_is_not_red_bar():
    from pathlib import Path
    from PIL import Image
    shot = Path(__file__).resolve().parent / "data" / "red_bar.png"
    if not shot.exists():
        print("  SKIP red_bar.png missing")
        return
    im = np.asarray(Image.open(shot).convert("RGB"))
    for y in list(range(0, 97)) + list(range(146, 236)):     # wood/dirt, above and below the UI
        for mode in ("white", "bright"):
            with_red = analyze_reel(im[y:y + 7, 0:445], Config(bar_mode=mode))
            without = analyze_reel(im[y:y + 7, 0:445], Config(bar_mode=mode, extra_bar_colors=[]))
            assert with_red == without, (y, mode, with_red)


def test_red_ignored_once_markers_gone():
    img = blank(RW, RH, DARK_TRACK)
    draw_bar(img, 0, 158, top=0, bottom=RH, color=RED_BAR)
    draw_fish(img, 245, half=3, top=0, bottom=RH)
    assert analyze_reel(img, white_cfg(), ui_present=True) is not None
    assert analyze_reel(img, white_cfg(), ui_present=None) is not None
    assert analyze_reel(img, white_cfg(), ui_present=False) is None


def test_catch_text_across_strip_is_not_a_bar():
    """After a catch, "You just caught a ..." / "Keep your catch streak going!" can cross the
    strip: bright glyph strokes with gaps between them, over dark ground. The gap bridging joins
    them into one wide run, but it is mostly empty, so it is not a bar (the reel is over)."""
    w, h = 1422, 14
    img = blank(w, h, (60, 12, 12))                       # dark red rock
    for x in range(520, 950, 11):                         # glyph strokes, 3 px wide
        img[4:h, x:x + 3] = (250, 210, 160)
    for mode in ("bright", "white"):
        cfg = Config(bar_mode=mode)
        for ui in (None, False):
            assert analyze_reel(img, cfg, ui_present=ui) is None, (mode, ui)


def test_solid_bar_with_fish_still_found_after_fill_check():
    w, h = 1422, 14
    img = blank(w, h, DARK_TRACK)
    img[:, 500:900] = (241, 241, 241)
    img[:, 700:704] = (67, 75, 91)
    st = analyze_reel(img, Config(bar_mode="bright"), ui_present=None)
    assert st is not None and st.bar_left == 500 and st.bar_right == 899 and st.fish_x is not None


def test_stone_in_end_gap_is_not_the_fish():
    """Real strip (12:37, 22 Dec): grey-blue stone shows through the gap between the left marker
    and the track (columns 0-14) and matches the fish colour; it was taken for the fish (x=7)
    while the real fish line sat at 703-716, and the macro steered the bar away from it."""
    from pathlib import Path
    from PIL import Image
    shot = Path(__file__).resolve().parent / "data" / "stone_gap.png"
    im = np.asarray(Image.open(shot).convert("RGB"))
    assert im.shape == (14, 1420, 3)
    cfg = Config(bar_mode="bright")
    st = analyze_reel(im, cfg, ui_present=True)
    assert st is not None and abs(st.fish_x - 709.5) <= 1, st
    assert st.bar_left <= st.fish_x <= st.bar_right


def test_fish_colour_in_end_zones_ignored_only_for_detected_strip():
    w, h = 1420, 14
    img = blank(w, h, DARK_TRACK)
    img[:, 300:900] = (241, 241, 241)
    img[:, 0:15] = FISH                      # world in the left gap
    img[:, w - 12:] = FISH                   # and in the right gap
    img[:, 600:610] = FISH                   # the real fish line (narrower than the left patch)
    cfg = Config(bar_mode="bright")
    assert analyze_reel(img, cfg, ui_present=True).fish_x == 604.5
    # Manual calibration (no markers): the strip may be exactly the track, nothing is dropped.
    assert analyze_reel(img, cfg).fish_x == 7.0


def test_fish_at_end_of_track_still_found():
    w, h = 1420, 14
    img = blank(w, h, DARK_TRACK)
    img[:, 15:400] = (241, 241, 241)
    img[:, 15:29] = FISH                     # fish against the track's left end, past the gap
    st = analyze_reel(img, Config(bar_mode="bright"), ui_present=True)
    assert st is not None and st.fish_x == 21.5, st
    img2 = blank(w, h, DARK_TRACK)
    img2[:, 1000:1405] = (241, 241, 241)
    img2[:, 1391:1405] = FISH                # and against the right end
    st = analyze_reel(img2, Config(bar_mode="bright"), ui_present=True)
    assert st is not None and st.fish_x == 1397.5, st

def test_slash_leaving_one_column_of_fish_line():
    """A rod's slash effect drawn along the fish line can leave a 1 px sliver of it (real strip,
    12:37:53 on 22 Dec: column 710, 13 of 14 rows). That still counts as the fish; a 1 px
    speck a few rows tall does not."""
    w, h = 1420, 14
    img = blank(w, h, DARK_TRACK)
    img[:, 500:900] = (200, 200, 245)
    img[:, 702:710] = (0, 0, 60)                 # dark blue slash over most of the line
    img[1:, 710] = FISH                          # 13 of 14 rows of the line still show
    cfg = Config(bar_mode="bright")
    st = analyze_reel(img, cfg, ui_present=True)
    assert st is not None and st.fish_x == 710.0, st
    img[1:, 710] = (200, 200, 245)
    img[4:8, 710] = FISH                         # 4 rows: noise, not the line
    assert analyze_reel(img, cfg, ui_present=True).fish_x is None

def test_old_saved_red_tolerance_is_ignored():
    import json, tempfile
    from pathlib import Path
    d = Path(tempfile.mkdtemp())
    p = d / "config.json"
    p.write_text(json.dumps({"bar_mode": "white", "extra_bar_tol": 16}), encoding="utf-8")
    cfg = Config.load(p)
    assert cfg.extra_bar_tolerance == 8 and cfg.bar_mode == "white"


def _real_frames(name):
    """Real captures (22 Dec, 3440 px window) stacked top to bottom, 45 rows each: the strip and
    both end markers. Yields (strip, left marker crop, right marker crop)."""
    from PIL import Image
    im = np.asarray(Image.open(Path(__file__).resolve().parent / "data" / name).convert("RGB"))
    for y in range(0, im.shape[0], 45):
        f = np.ascontiguousarray(im[y:y + 45])
        yield f[2:16, 28:1448], f[15:48, 0:30], f[15:48, 1446:1478]


def test_fading_markers_over_stone_are_not_the_end():
    """The rod fades the markers brown -> olive -> green; olive over grey-blue stone has a contrast
    of 28-29. That read as "markers gone" and ended the reel with the fish still in the bar."""
    import vision
    w, cfg = vision.MarkerWatch(), Config(bar_mode="bright")
    for i, (strip, left, right) in enumerate(_real_frames("olive_markers.png")):
        assert w.update(left, right), i
        if i >= 3:      # (in the frames before, the rod's slash lies across the fish line)
            assert vision.reel_in_view(strip, analyze_reel(strip, cfg, ui_present=False), cfg), i


def test_real_catch_still_ends():
    import vision
    w, cfg = vision.MarkerWatch(), Config(bar_mode="bright")
    got = []
    for strip, left, right in _real_frames("real_catch.png"):
        ui = w.update(left, right)
        got.append((ui, vision.reel_in_view(strip, analyze_reel(strip, cfg, ui_present=ui), cfg)))
    assert got == [(True, True), (True, True), (False, False)], got


def test_reel_in_view_needs_full_height_fish_line_and_bar():
    import vision
    cfg = Config(bar_mode="bright")
    img = blank(1422, 14, DARK_TRACK)
    img[:, 500:900] = (241, 241, 241)
    assert not vision.reel_in_view(img, analyze_reel(img, cfg), cfg)      # no fish
    img[:6, 700:710] = FISH                                               # part of a shape
    assert not vision.reel_in_view(img, analyze_reel(img, cfg), cfg)
    img[:, 700:710] = FISH
    assert vision.reel_in_view(img, analyze_reel(img, cfg), cfg)
    assert not vision.reel_in_view(img, None, cfg)


if __name__ == "__main__":
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS {name}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
