"""Tests for autodetect.py on synthetic frames laid out like the Fisch reel UI.

If calib_screenshot.png (a real capture, not committed) exists, it is checked too.
"""
import os
import sys
import time
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import autodetect  # noqa: E402
import vision  # noqa: E402
from config import Config  # noqa: E402

MARKER = autodetect.MARKER_COLOR
FISH = (67, 75, 91)
BAR = (241, 241, 241)


def make_frame(W=1200, H=900, bar_frac=(0.35, 0.65), fish_frac=0.5, bar_color=BAR,
               track_y=700, ui=True, seed=0, clutter=False, bar_px=None, fish_px=None,
               gap=2, gap_color=None):
    """A fake Roblox client area. Returns (img, info) with the true geometry.

    bar_px=(offset, width) / fish_px=offset place the bar / fish line in px from the track's left
    end instead of by fraction (bar width 0 = no bar); a bar that narrow gets no arrow icons.
    gap: px between each marker and the track (9 of 712 in the real game); gap_color paints the
    world showing through there."""
    rng = np.random.default_rng(seed)
    img = rng.integers(120, 200, size=(H, W, 3), dtype=np.int64)
    img[..., 1] -= 30                                   # pinkish textured ground
    info = {}
    if ui:
        cx = W // 2
        half = int(W * 0.2)
        tl, tr = cx - half, cx + half - 1
        th = 30
        y0, y1 = track_y, track_y + th
        # translucent textured track
        img[y0:y1, tl:tr + 1] = (img[y0:y1, tl:tr + 1] * 0.3).astype(np.int64)
        # mirrored end markers, just outside the track
        for x in (tl - gap - 8, tr + gap + 1):
            img[y0 + 10:y0 + 20, x:x + 8] = MARKER
        if gap_color is not None:
            img[y0 - 10:y1 + 10, tl - gap:tl] = gap_color
            img[y0 - 10:y1 + 10, tr + 1:tr + 1 + gap] = gap_color
        # flat player bar, slightly taller than the track
        tw = tr - tl + 1
        if bar_px is None:
            bl, br = tl + int(bar_frac[0] * tw), tl + int(bar_frac[1] * tw)
        else:
            bl, br = tl + bar_px[0], tl + bar_px[0] + bar_px[1]
        img[y0 - 2:y1 + 2, bl:br] = bar_color
        # grey arrow icons in the bar's middle rows
        if br - bl >= 60:
            img[y0 + 8:y0 + 22, bl + 15:bl + 35] = (133, 134, 136)
        # fish line crossing the whole bar height
        fx = tl + (int(fish_frac * tw) if fish_px is None else fish_px)
        img[y0 - 8:y1 + 8, fx - 3:fx + 3] = FISH
        # progress bar below
        img[y1 + 30:y1 + 38, tl + 40:tl + 200] = (255, 255, 255)
        info = dict(tl=tl, tr=tr, bl=bl, br=br - 1, fx=fx - 0.5, bar_top=y0 - 2, bar_bot=y1 + 1,
                    markers=[tl - gap - 8, tl - gap - 1, tr + gap + 1, tr + gap + 8,
                             y0 + 10, y0 + 19],
                    inner=(tl - gap, tr + gap),
                    y0=y0, y1=y1)
    if clutter:
        # marker-coloured junk in the world that is not a mirrored pair
        img[500:520, 100:140] = MARKER
        img[560:566, 900:906] = MARKER
    return np.clip(img, 0, 255).astype(np.uint8), info


def analyze(img, geom):
    cfg = Config()
    autodetect.apply(cfg, geom)
    x, y, w, h = geom.region
    return vision.analyze_reel(img[y:y + h, x:x + w], cfg)


class TestAutodetect(unittest.TestCase):
    def check(self, img, info, geom):
        self.assertIsNotNone(geom)
        x, y, w, h = geom.region
        self.assertLessEqual(abs(x - info["tl"]), 3)
        self.assertLessEqual(abs(x + w - 1 - info["tr"]), 3)
        self.assertGreaterEqual(y, info["bar_top"])
        self.assertLessEqual(y + h - 1, info["bar_bot"])
        st = analyze(img, geom)
        self.assertIsNotNone(st)
        self.assertLessEqual(abs(st.fish_x + x - info["fx"]), 2)
        if info["bl"] >= x:
            self.assertLessEqual(abs(st.bar_left + x - info["bl"]), 2)
        if info["br"] <= x + w - 1:
            self.assertLessEqual(abs(st.bar_right + x - info["br"]), 2)

    def test_centered_bar(self):
        img, info = make_frame()
        geom = autodetect.detect_reel_ui(img)
        self.check(img, info, geom)
        self.assertEqual(geom.bar_color, list(BAR))
        self.assertEqual(geom.fish_color, list(FISH))
        self.assertTrue(geom.fish_found)

    def test_bar_at_edges(self):
        for bf in ((0.0, 0.3), (0.7, 1.0)):
            img, info = make_frame(bar_frac=bf, fish_frac=0.15 if bf[0] == 0 else 0.85)
            self.check(img, info, autodetect.detect_reel_ui(img))

    def test_fish_outside_bar(self):
        img, info = make_frame(bar_frac=(0.1, 0.4), fish_frac=0.8)
        self.check(img, info, autodetect.detect_reel_ui(img))

    def test_recoloured_bar(self):
        img, info = make_frame(bar_color=(90, 200, 120))
        geom = autodetect.detect_reel_ui(img)
        self.check(img, info, geom)
        self.assertEqual(geom.bar_color, [90, 200, 120])

    def test_other_resolutions(self):
        for W, H, ty in ((1920, 1080, 850), (800, 600, 470)):
            img, info = make_frame(W=W, H=H, track_y=ty)
            self.check(img, info, autodetect.detect_reel_ui(img))

    def test_no_ui(self):
        img, _ = make_frame(ui=False, clutter=True)
        self.assertIsNone(autodetect.detect_reel_ui(img))

    def test_clutter_with_ui(self):
        img, info = make_frame(clutter=True)
        self.check(img, info, autodetect.detect_reel_ui(img))

    def test_cropped_bottom_with_offset(self):
        img, info = make_frame()
        y_off = int(img.shape[0] * autodetect.SEARCH_FROM)
        geom = autodetect.detect_reel_ui(img[y_off:], y0=0)
        self.assertIsNotNone(geom)
        geom.region[1] += y_off
        self.check(img, info, geom)

    def check_region(self, info, geom):
        """Region and bar rows only (vision's bar finding is tested in test_vision.py)."""
        self.assertIsNotNone(geom)
        x, y, w, h = geom.region
        self.assertEqual((x, x + w - 1), info["inner"])     # marker to marker
        self.assertGreaterEqual(y, info["bar_top"])
        self.assertLessEqual(y + h - 1, info["bar_bot"])
        self.assertEqual(geom.bar_rows, (info["bar_top"], info["bar_bot"]))

    # Tiny bars (strongly negative Control, e.g. Tryhard Rod: ~1% of the track). With W=1920 the
    # track is 768 px, so 1% is 8 px and 2% is 15 px. The fish line is 6 px wide.
    def test_tiny_bar_with_fish_line_inside(self):
        for bar_px, fish_px in (((300, 8), 304),    # 1%: one bright px left either side
                                ((300, 15), 307),   # 2%: fish line in the middle
                                ((300, 15), 303),   # 2%: fish line near the left edge
                                ((500, 8), 200)):   # 1%: fish line elsewhere
            img, info = make_frame(W=1920, H=1080, track_y=850, bar_px=bar_px, fish_px=fish_px)
            with self.subTest(bar_px=bar_px, fish_px=fish_px):
                geom = autodetect.detect_reel_ui(img)
                self.check_region(info, geom)
                self.assertEqual(geom.bar_color, list(BAR))

    def test_tiny_bar_other_sizes(self):
        # 1% of the track at a smaller window (track 480 px -> 5 px bar), recoloured too.
        for color in (BAR, (90, 200, 120)):
            img, info = make_frame(bar_px=(150, 5), fish_px=400, bar_color=color)
            with self.subTest(color=color):
                geom = autodetect.detect_reel_ui(img)
                self.check_region(info, geom)
                self.assertEqual(geom.bar_color, list(color))

    def test_tiny_bar_at_track_ends(self):
        # Real layout: a 9 px gap between marker and track (712 px) where the world shows
        # through, here bright pink-white, right next to a 1% bar pushed to either end.
        for off in (0, 712 - 7):
            for gc in (None, (200, 185, 200), (245, 245, 245)):
                img, info = make_frame(W=1780, H=1400, track_y=1200, bar_px=(off, 7),
                                       fish_px=356, gap=9, gap_color=gc)
                with self.subTest(off=off, gap_color=gc):
                    geom = autodetect.detect_reel_ui(img)
                    self.check_region(info, geom)
                    self.assertEqual(geom.bar_color, list(BAR))

    def test_bright_gap_is_not_a_bar(self):
        # Same layout with a 1% bar in the middle of the track, or no bar at all: bright world
        # in the end gaps must not be taken for the bar.
        for gc in ((200, 185, 200), (245, 245, 245)):
            img, info = make_frame(W=1780, H=1400, track_y=1200, bar_px=(400, 7), fish_px=200,
                                   gap=9, gap_color=gc)
            with self.subTest(gap_color=gc):
                geom = autodetect.detect_reel_ui(img)
                self.check_region(info, geom)
                self.assertEqual(geom.bar_color, list(BAR))
            img, info = make_frame(W=1780, H=1400, track_y=1200, bar_px=(400, 0), fish_px=200,
                                   gap=9, gap_color=gc)
            with self.subTest(gap_color=gc, bar=False):
                self.assertIsNone(autodetect.detect_reel_ui(img))

    def test_full_width_bar_real_gap(self):
        img, info = make_frame(W=1780, H=1400, track_y=1200, bar_frac=(0.0, 1.0),
                               fish_frac=0.7, gap=9, gap_color=(200, 185, 200))
        geom = autodetect.detect_reel_ui(img)
        self.check_region(info, geom)
        self.assertEqual(geom.bar_color, list(BAR))

    def test_full_width_bar(self):
        # Control >= 0.7: the bar fills the track from end to end.
        for W, H, ty in ((1200, 900, 700), (1920, 1080, 850)):
            img, info = make_frame(W=W, H=H, track_y=ty, bar_frac=(0.0, 1.0), fish_frac=0.3)
            with self.subTest(W=W):
                geom = autodetect.detect_reel_ui(img)
                self.check_region(info, geom)
                self.assertEqual(geom.bar_color, list(BAR))
                self.assertTrue(geom.fish_found)

    def test_speck_is_not_a_bar(self):
        # Markers present but no bar: a few bright px on the dark track must not count.
        for w, h in ((3, 3), (3, 5), (5, 4)):
            img, info = make_frame(bar_px=(200, 0), fish_px=300)
            yc = (info["markers"][4] + info["markers"][5]) // 2
            img[yc - h // 2:yc - h // 2 + h, info["tl"] + 100:info["tl"] + 100 + w] = 255
            with self.subTest(w=w, h=h):
                self.assertIsNone(autodetect.detect_reel_ui(img))
        img, _ = make_frame(bar_px=(200, 0), fish_px=300)      # just the fish line
        self.assertIsNone(autodetect.detect_reel_ui(img))

    def test_markers(self):
        for kw in (dict(), dict(W=1920, H=1080, track_y=850), dict(bar_px=(100, 5))):
            img, info = make_frame(**kw)
            with self.subTest(**{k: str(v) for k, v in kw.items()}):
                geom = autodetect.detect_reel_ui(img)
                self.assertIsNotNone(geom)
                self.assertEqual(geom.markers, info["markers"])
                # the track lies between the markers' inner columns
                self.assertEqual(geom.markers[1] < geom.region[0], True)
                self.assertEqual(geom.markers[2] > geom.region[0] + geom.region[2] - 1, True)
        # find_markers keeps its 4-tuple for existing callers
        img, info = make_frame()
        self.assertEqual(len(autodetect.find_markers(img)), 4)
        mk = autodetect.find_markers(img, 400, with_boxes=True)
        self.assertEqual(mk[4], info["markers"])

    def test_markers_with_offset(self):
        img, info = make_frame()
        y_off = int(img.shape[0] * autodetect.SEARCH_FROM)
        geom = autodetect.detect_reel_ui(img[y_off:], y0=0)
        exp = list(info["markers"])
        exp[4] -= y_off
        exp[5] -= y_off
        self.assertEqual(geom.markers, exp)

    def test_apply_sets_markers(self):
        img, info = make_frame()
        geom = autodetect.detect_reel_ui(img)
        cfg = Config()
        self.assertIsNone(cfg.reel_markers)
        self.assertTrue(autodetect.apply(cfg, geom))
        self.assertEqual(cfg.reel_markers, info["markers"])
        self.assertEqual(cfg.reel_region, geom.region)
        self.assertFalse(autodetect.apply(cfg, geom))       # nothing new the second time
        geom.markers = [m + 1 for m in geom.markers]
        self.assertTrue(autodetect.apply(cfg, geom))       # markers alone count as a change
        self.assertEqual(cfg.reel_markers, geom.markers)
        self.assertIsNot(cfg.reel_markers, geom.markers)

    def test_speed(self):
        img, _ = make_frame(W=1920, H=1080, track_y=850)
        t = time.perf_counter()
        for _ in range(5):
            autodetect.detect_reel_ui(img)
        ms = (time.perf_counter() - t) * 200
        print("detect_reel_ui 1920x1080: %.1f ms" % ms)
        self.assertLess(ms, 120)

    @unittest.skipUnless(os.path.exists(os.path.join(HERE, "calib_screenshot.png")),
                         "no real screenshot")
    def test_real_screenshot(self):
        from PIL import Image
        img = np.asarray(Image.open(os.path.join(HERE, "calib_screenshot.png")).convert("RGB"))
        geom = autodetect.detect_reel_ui(img)
        self.assertIsNotNone(geom)
        self.assertEqual(geom.region, [503, 1200, 711, 7])
        self.assertEqual(geom.markers, [492, 502, 1214, 1226, 1209, 1221])
        lx0, lx1, rx0, rx1, my0, my1 = geom.markers
        self.assertTrue(lx0 <= lx1 < geom.region[0])
        self.assertTrue(geom.region[0] + geom.region[2] - 1 < rx0 <= rx1)
        self.assertTrue(geom.bar_rows[0] <= my0 <= my1 <= geom.bar_rows[1])
        st = analyze(img, geom)
        self.assertIsNotNone(st)
        self.assertIsNotNone(st.fish_x)
        self.assertIsNotNone(st.bar_left)
        print("real screenshot: region=%s markers=%s fish=%.0f bar=%.0f..%.0f"
              % (geom.region, geom.markers, st.fish_x, st.bar_left, st.bar_right))


def _load_rgb(name):
    import cv2
    data = np.fromfile(os.path.join(HERE, "tests", "data", name), np.uint8)
    return cv2.cvtColor(cv2.imdecode(data, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


# tests/data/red_ground_*.png: client x 940.., y 1150.. of a 3440x1417 client standing on red-brown
# ground (Luminescent Oath). The macro had found the reel there before at these marker boxes.
RED_MARKERS = [984 - 940, 1009 - 940, 2430 - 940, 2455 - 940, 1197 - 1150, 1221 - 1150]


class TestKnownPlace(unittest.TestCase):
    def test_reel_found_where_it_was_before(self):
        geom = autodetect.detect_reel_at(_load_rgb("red_ground_reel.png"), RED_MARKERS)
        self.assertIsNotNone(geom)
        x, y, w, h = geom.region
        self.assertEqual((x, w, h), (1010 - 940, 1420, 14))
        self.assertLessEqual(abs(y - (1180 - 1150)), 3)     # bar height read off red ground
        self.assertEqual(geom.markers, RED_MARKERS)
        self.assertEqual(geom.bar_color, [241, 241, 241])

    def test_no_reel_on_red_ground(self):
        self.assertIsNone(autodetect.detect_reel_at(_load_rgb("red_ground_no_reel.png"),
                                                    RED_MARKERS))

    def test_known_place_needs_a_really_dark_track(self):
        # A white bar on plain pinkish ground (brightest channel ~120-200, not a dark track).
        img, info = make_frame(ui=False)
        lx0 = 400
        img[690:710, 500:700] = BAR
        self.assertIsNone(autodetect.detect_reel_at(img, [lx0, lx0 + 9, 800, 809, 695, 705]))

    def test_known_place_synthetic(self):
        img, info = make_frame()
        geom = autodetect.detect_reel_ui(img)
        again = autodetect.detect_reel_at(img, geom.markers)
        self.assertIsNotNone(again)
        self.assertEqual(again.region, geom.region)

    def caught_fish(self, n):
        # Half-size captures (client x 940.., y 1080.. of a 3440x1440 client) taken while 1.0.6
        # "reeled" a caught fish's model shown over the reel's place, with SHAKE up.
        import cv2
        img = _load_rgb("caught_fish_over_reel_%d.png" % n)
        img = cv2.resize(img, (img.shape[1] * 2, img.shape[0] * 2),
                         interpolation=cv2.INTER_NEAREST)
        full = np.zeros((1440 - 648, 3440, 3), np.uint8)     # bottom of the client (y 648..)
        full[1080 - 648:1080 - 648 + img.shape[0], 940:940 + img.shape[1]] = img
        return full

    def test_reel_found_where_it_was_before_with_its_strip(self):
        geom = autodetect.detect_reel_at(_load_rgb("red_ground_reel.png"), RED_MARKERS,
                                         region=[1011 - 940, 1180 - 1150, 1419, 14])
        self.assertIsNotNone(geom)

    def held_fish(self, n):
        # Half-size captures (client x 960.., y 1120.. of a 3440x1417 client) taken while 1.0.8
        # "reeled" a caught fish held up over the reel's place, with SHAKE up.
        import cv2
        img = _load_rgb("fish_held_over_reel_%d.png" % n)
        img = cv2.resize(img, (img.shape[1] * 2, img.shape[0] * 2),
                         interpolation=cv2.INTER_NEAREST)
        full = np.zeros((1417, 3440, 3), np.uint8)
        full[1120:1120 + img.shape[0], 960:960 + img.shape[1]] = img
        return full

    def test_fish_held_over_the_reel_is_not_the_reel(self):
        markers = [984, 1010, 2430, 2455, 1196, 1222]     # the user's saved place
        region = [1011, 1180, 1419, 14]
        for n in (1, 2, 3):
            img = self.held_fish(n)
            # Without the saved strip these pass (that is what 1.0.8 did).
            self.assertIsNotNone(autodetect.detect_reel_at(img, markers), n)
            self.assertIsNone(autodetect.detect_reel_at(img, markers, region=region), n)

    def test_caught_fish_is_not_the_reel(self):
        good = [984, 1009, 2430, 2455, 1218 - 648, 1242 - 648]
        bad = [946, 1024, 2430, 2455, 1158 - 648, 1291 - 648]    # boxes 1.0.6 saved there
        for n in (1, 2, 3):
            img = self.caught_fish(n)
            self.assertIsNone(autodetect.detect_reel_ui(img, y0=0), n)
            for m in (good, bad):
                self.assertIsNone(autodetect.detect_reel_at(img, m), (n, m))

    def test_bad_saved_fish_colour_heals(self):
        img, info = make_frame()
        geom = autodetect.detect_reel_ui(img, fish_hint=(132, 133, 135))
        self.assertEqual(geom.fish_color, list(FISH))

    def test_bad_saved_fish_colour_heals_when_it_shows_too(self):
        # 1.0.6 saved the arrow icons' grey; arrow pixels also reach into the strip, so "is the
        # saved colour on screen?" said yes and 1.0.7 kept following the arrows.
        img, info = make_frame()
        geom = autodetect.detect_reel_ui(img)
        x, y, w, h = geom.region
        img[y:y + h, info["bl"] + 15:info["bl"] + 35] = (133, 134, 136)
        again = autodetect.detect_reel_ui(img, fish_hint=(132, 133, 135))
        self.assertEqual(again.fish_color, list(FISH))

    def test_arrow_grey_is_never_guessed_as_the_fish(self):
        img, info = make_frame()
        geom = autodetect.detect_reel_ui(img)
        x, y, w, h = geom.region
        fx = int(info["fx"])
        img[y - 20:y + h + 20, fx - 10:fx + 10] = BAR      # hide the fish line
        img[y:y + h, info["bl"] + 15:info["bl"] + 19] = (133, 134, 136)  # thin arrow sliver
        again = autodetect.detect_reel_ui(img, fish_hint=(10, 200, 10))
        self.assertNotEqual(again.fish_color, [133, 134, 136])

    def test_known_place_bad_boxes(self):
        img, _ = make_frame()
        for m in (None, [], [1, 2, 3], [10, 20, 15, 30, 5, 9], [0, 5, 10, 5000, 5, 9],
                  [0, 5, 100, 110, 5, 5000]):
            self.assertIsNone(autodetect.detect_reel_at(img, m))


# tests/data/aria_*.png: client x 400.., y 1140.. of a 1712x1408 client fishing with Pinion's Aria,
# which draws its own reel UI (light track, glowing bar, fish stick with a feather).
ARIA_STRIP = [510 - 400, 1187 - 1140, 691, 28]


class TestPinionsAria(unittest.TestCase):
    def strip(self, name):
        x, y, w, h = ARIA_STRIP
        return _load_rgb("aria_%s.png" % name)[y:y + h, x:x + w]

    def test_found(self):
        geom = autodetect.detect_aria_ui(_load_rgb("aria_in_bar.png"))
        self.assertIsNotNone(geom)
        self.assertEqual(geom.style, "aria")
        self.assertEqual(geom.markers, [])
        x, y, w, h = geom.region
        self.assertLessEqual(abs(x - ARIA_STRIP[0]), 2)
        self.assertLessEqual(abs(w - ARIA_STRIP[2]), 3)
        self.assertLessEqual(abs(y - ARIA_STRIP[1]), 2)
        self.assertLessEqual(abs(h - ARIA_STRIP[3]), 2)

    def test_usual_detector_does_not_see_it(self):
        self.assertIsNone(autodetect.detect_reel_ui(_load_rgb("aria_in_bar.png"), y0=0))

    def test_not_found_on_other_screens(self):
        self.assertIsNone(autodetect.detect_aria_ui(_load_rgb("aria_gone.png")))
        for name in ("red_ground_reel.png", "red_ground_no_reel.png", "caught_fish_over_reel_1.png"):
            self.assertIsNone(autodetect.detect_aria_ui(_load_rgb(name)), name)
        img, _ = make_frame()
        self.assertIsNone(autodetect.detect_aria_ui(img))

    def test_fish_in_the_bar(self):
        st = vision.analyze_aria(self.strip("in_bar"))
        self.assertIsNotNone(st)
        self.assertAlmostEqual(st.fish_x, 346, delta=3)
        self.assertAlmostEqual(st.bar_left, 242, delta=4)
        self.assertAlmostEqual(st.bar_right, 449, delta=4)

    def test_faded_bar_with_the_fish_outside(self):
        # The bar fades (blue ~210 against the track's 200) while the fish is outside it.
        st = vision.analyze_aria(self.strip("faded"))
        self.assertIsNotNone(st)
        self.assertAlmostEqual(st.fish_x, 432, delta=3)
        self.assertAlmostEqual(st.bar_left, 172, delta=10)
        self.assertAlmostEqual(st.bar_right, 414, delta=10)
        self.assertGreater(st.fish_x, st.bar_right)

    def test_dull_bar_with_the_fish_outside(self):
        # The bar turns grey and mauve, hardly brighter than the scenery: only its outline tells.
        # 685x28 strip of a 2026-12-27 recording.
        st = vision.analyze_aria(_load_rgb("aria_dull.png"))
        self.assertIsNotNone(st)
        self.assertAlmostEqual(st.fish_x, 597, delta=3)
        self.assertAlmostEqual(st.bar_left, 18, delta=4)
        self.assertAlmostEqual(st.bar_right, 231, delta=4)

    def test_glowing_bar(self):
        st = vision.analyze_aria(self.strip("glow"))
        self.assertIsNotNone(st)
        self.assertAlmostEqual(st.fish_x, 424, delta=3)
        self.assertLess(st.bar_left, 120)              # the bar is ~106..316, its glow wider
        self.assertGreater(st.bar_right, 300)
        self.assertGreater(st.fish_x, st.bar_right)

    def test_gone_after_the_catch(self):
        self.assertIsNone(vision.analyze_aria(self.strip("gone")))

    def test_apply_keeps_the_usual_colours(self):
        cfg = Config()
        fish, bar = list(cfg.fish_color), list(cfg.bar_color)
        geom = autodetect.detect_aria_ui(_load_rgb("aria_in_bar.png"))
        self.assertTrue(autodetect.apply(cfg, geom))
        self.assertEqual(cfg.reel_style, "aria")
        self.assertIsNone(cfg.reel_markers)
        self.assertEqual((cfg.fish_color, cfg.bar_color), (fish, bar))


class TestDimmedBar(unittest.TestCase):
    """tests/data/dim_bar_*.png: strips of a real Luminescent Oath reel with the fish outside the
    bar, which is then a dim block in a colour of its own. In the first the rod's bright slash
    crosses the fish line (it used to be read as a tiny bar)."""
    CASES = {363: (478, 836, 1391), 420: (304, 482, 1036), 460: None}

    def test_read_while_the_markers_show(self):
        for n, want in self.CASES.items():
            st = vision.analyze_reel(_load_rgb("dim_bar_%d.png" % n), Config(), ui_present=True)
            self.assertIsNotNone(st, n)
            self.assertAlmostEqual(st.bar_right - st.bar_left, 554, delta=6)
            if want:
                for got, exp in zip((st.fish_x, st.bar_left, st.bar_right), want):
                    self.assertAlmostEqual(got, exp, delta=4)

    def test_empty_track_has_no_bar(self):
        img = np.full((14, 1420, 3), (10, 2, 2), np.uint8)
        img[:, 700:712] = (67, 75, 91)                       # just the fish line
        self.assertIsNone(vision.analyze_reel(img, Config(), ui_present=True))

    def test_not_used_once_the_markers_are_gone(self):
        img = np.full((14, 1420, 3), (10, 2, 2), np.uint8)
        img[:, 300:800] = (90, 90, 40)
        self.assertIsNotNone(vision.analyze_reel(img, Config(), ui_present=True))
        self.assertIsNone(vision.analyze_reel(img, Config(), ui_present=False))


# tests/data/halibut_*.png: client x 480.., y 1130.. of a 1712x1408 client fishing with Halibut
# Harpoon (2026-12-25): purple track in a gold frame, black dagger for the fish, blue "!" bubble.
class TestHalibutHarpoon(unittest.TestCase):
    def read(self, name, shift=0):
        geom = autodetect.detect_halibut_ui(_load_rgb("halibut_plain.png"))
        x, y, w, h = geom.region
        img = np.pad(_load_rgb("halibut_%s.png" % name), ((20, 20), (0, 0), (0, 0)), mode="edge")
        y += 20 + shift
        st = vision.analyze_halibut(img[y:y + h, x:x + w])
        if st is not None:                    # back to columns of the picture
            for k in ("fish_x", "bar_left", "bar_right", "mark_x"):
                if getattr(st, k) is not None:
                    setattr(st, k, getattr(st, k) + x)
        return st

    def check(self, name, fish, left, right, mark, **kw):
        st = self.read(name, **kw)
        self.assertIsNotNone(st, name)
        self.assertAlmostEqual(st.fish_x, fish, delta=3)
        self.assertAlmostEqual(st.bar_left, left, delta=5)
        self.assertAlmostEqual(st.bar_right, right, delta=5)
        if mark is None:
            self.assertIsNone(st.mark_x)
        else:
            self.assertAlmostEqual(st.mark_x, mark, delta=8)

    def test_found(self):
        for name in ("plain", "bubble", "harpoons", "slash", "fish_left"):
            geom = autodetect.detect_halibut_ui(_load_rgb("halibut_%s.png" % name))
            self.assertIsNotNone(geom, name)
            self.assertEqual((geom.style, geom.markers), ("halibut", []))
            self.assertAlmostEqual(geom.region[0], 36, delta=3)
            self.assertAlmostEqual(geom.region[2], 678, delta=4)

    def test_others_do_not_see_it_and_it_sees_no_others(self):
        img = _load_rgb("halibut_plain.png")
        self.assertIsNone(autodetect.detect_reel_ui(img, y0=0))
        self.assertIsNone(autodetect.detect_aria_ui(img))
        for name in ("halibut_gone.png", "aria_in_bar.png", "aria_gone.png", "red_ground_reel.png",
                     "red_ground_no_reel.png", "caught_fish_over_reel_1.png"):
            self.assertIsNone(autodetect.detect_halibut_ui(_load_rgb(name)), name)
        img, _ = make_frame()
        self.assertIsNone(autodetect.detect_halibut_ui(img))

    def test_plain(self):
        self.check("plain", 375, 244, 509, None)

    def test_bubble(self):
        self.check("bubble", 375, 285, 550, 493)

    def test_bubble_half_behind_the_fish(self):
        self.check("bubble_behind_fish", 375, 236, 503, 380)

    def test_harpoons_are_not_the_fish(self):
        self.check("harpoons", 375, 268, 533, None)

    def test_slash_over_the_fish(self):
        st = self.read("slash")
        self.assertAlmostEqual(st.fish_x, 375, delta=3)

    def test_fish_away_from_the_middle(self):
        st = self.read("fish_left")
        self.assertAlmostEqual(st.fish_x, 267, delta=3)

    def test_track_a_little_off_its_place(self):
        # It overshoots as it slides in; the strip may have been set just then.
        for shift in (-9, 9):
            self.check("bubble", 375, 285, 550, 493, shift=shift)

    def test_gone(self):
        self.assertIsNone(self.read("gone"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
