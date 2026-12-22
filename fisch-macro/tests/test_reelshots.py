"""Pictures saved for reels where the fish was hardly ever in the bar."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import main  # noqa: E402
import paths  # noqa: E402
import reelshots  # noqa: E402
import vision  # noqa: E402
from config import Config  # noqa: E402


def strip(v: int) -> np.ndarray:
    return np.full((20, 300, 3), v, np.uint8)


class TestRecorder(unittest.TestCase):
    def test_is_bad(self):
        self.assertTrue(reelshots.is_bad(0.0, 400))
        self.assertTrue(reelshots.is_bad(19.0, 60))
        self.assertFalse(reelshots.is_bad(20.0, 400))
        self.assertFalse(reelshots.is_bad(0.0, 59))      # ended at once: not judged

    def test_rows_every_interval_and_capped(self):
        r = reelshots.ReelRecorder(every_s=0.2, max_rows=3)
        for i in range(20):
            r.add(i * 0.05, strip(i))                    # 20 frames over 1 s
        self.assertEqual([int(x[0, 0, 0]) for x in r.rows], [0, 4, 8])
        r.add(5.0, None)                                 # no capture: ignored
        self.assertEqual(len(r.rows), 3)

    def test_wants_screen_once_when_bad(self):
        r = reelshots.ReelRecorder()
        self.assertFalse(r.wants_screen(50, 0))          # too early to tell
        self.assertFalse(r.wants_screen(200, 150))       # fish mostly in the bar
        self.assertTrue(r.wants_screen(200, 10))
        r.screen = np.zeros((4, 4, 3), np.uint8)
        self.assertFalse(r.wants_screen(200, 10))        # already have one

    def test_save_and_prune(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "bad_reels"
            r = reelshots.ReelRecorder(every_s=0.0)
            r.add(0.0, strip(10))
            red = np.zeros((20, 280, 3), np.uint8)
            red[:, :, 0] = 200
            r.add(0.1, red)                                      # narrower: padded
            r.screen = np.zeros((100, 160, 3), np.uint8)
            files = r.save(folder, stamp="20260101-000000")
            self.assertEqual(sorted(p.name for p in files),
                             ["20260101-000000_screen.jpg", "20260101-000000_strip.png"])
            with Image.open(folder / "20260101-000000_strip.png") as im:
                self.assertEqual(im.size, (300, 2 * (20 + reelshots.GAP_PX)))
                self.assertEqual(im.convert("RGB").getpixel((5, 20 + reelshots.GAP_PX + 5)),
                                 (200, 0, 0))                    # colours not swapped
            with Image.open(folder / "20260101-000000_screen.jpg") as im:
                self.assertEqual(im.size, (80, 50))
            for i in range(1, reelshots.KEEP_REELS + 3):
                r.save(folder, stamp="20260101-%06d" % i)
            stamps = {p.name.split("_")[0] for p in folder.iterdir()}
            self.assertEqual(len(stamps), reelshots.KEEP_REELS)
            self.assertNotIn("20260101-000000", stamps)          # the oldest went first

    def test_no_pil(self):
        # FischMacro.exe is built without PIL (build_exe.ps1 EXCLUDE)
        src = Path(reelshots.__file__).read_text(encoding="utf-8")
        self.assertNotIn("import PIL", src)
        self.assertNotIn("from PIL", src)

    def test_save_into_unwritable_place_does_not_raise(self):
        with tempfile.TemporaryDirectory() as d:
            blocker = Path(d) / "bad_reels"
            blocker.write_text("a file, not a folder")
            r = reelshots.ReelRecorder()
            r.add(0.0, strip(1))
            self.assertEqual(r.save(blocker), [])


class TestMacroSavesBadReel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved_dir = paths.DATA_DIR
        paths.DATA_DIR = Path(self.tmp.name)
        self.lines = []
        main.LOG_LISTENERS.append(self.lines.append)

    def tearDown(self):
        main.LOG_LISTENERS.remove(self.lines.append)
        paths.DATA_DIR = self.saved_dir
        self.tmp.cleanup()

    def run_reel(self, fish_x: float, n: int = 150):
        m = main.Macro(Config(reel_fps=500, reel_lost_frames=3, reel_lost_ui_s=0.0,
                              reel_timeout_s=5))
        m.check = lambda: None
        m.release = lambda: None
        m.hold = lambda on: None
        m.client = (0, 0, 64, 48)
        m.grabber = type("G", (), {"grab": lambda self, rect: np.zeros((48, 64, 3), np.uint8)})()
        st = vision.ReelState(width=600, fish_x=fish_x, bar_left=200.0, bar_right=400.0)
        script = iter([st] * n)

        def fake_read():
            m.ui_present = True
            m.last_capture = np.full((14, 600, 3), 99, np.uint8)
            return next(script, None)
        m.read_reel = fake_read
        start = time.perf_counter()
        m.reel()
        self.assertLess(time.perf_counter() - start, 5)
        return m

    def test_fish_outside_bar_saves_pictures_and_counts(self):
        m = self.run_reel(fish_x=50.0)
        self.assertEqual(m.stats["reels"], 1)
        self.assertEqual(m.stats["bad_reels"], 1)
        names = sorted(p.name for p in (Path(self.tmp.name) / "bad_reels").iterdir())
        self.assertEqual(len(names), 2, names)
        self.assertTrue(names[0].endswith("_screen.jpg") and names[1].endswith("_strip.png"))
        self.assertTrue(any("reels=1 bad=1" in ln for ln in self.lines))
        self.assertTrue(any("saved bad_reels/" in ln for ln in self.lines))

    def test_good_reel_saves_nothing(self):
        m = self.run_reel(fish_x=300.0)
        self.assertEqual(m.stats["bad_reels"], 0)
        self.assertFalse((Path(self.tmp.name) / "bad_reels").exists())


if __name__ == "__main__":
    unittest.main()
