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


# ----------------------------------------------------------------------------- runner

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
