"""Tests for paths.py (where config.json and macro.log go). Run with pytest or
`python tests/test_paths.py`."""
from __future__ import annotations

import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import paths  # noqa: E402


class PathsTests(unittest.TestCase):
    def tearDown(self):
        importlib.reload(paths)   # back to the real (source) values for other tests

    def test_source_mode_uses_the_fisch_macro_folder(self):
        importlib.reload(paths)
        self.assertFalse(paths.FROZEN)
        self.assertEqual(paths.APP_DIR, ROOT)
        self.assertEqual(paths.CONFIG_PATH, ROOT / "config.json")
        self.assertEqual(paths.LOG_FILE, ROOT / "macro.log")

    def test_frozen_exe_uses_the_folder_next_to_the_exe(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "Friend's Stuff" / "FischMacro.exe"
            with mock.patch.object(sys, "frozen", True, create=True), \
                    mock.patch.object(sys, "executable", str(exe)):
                importlib.reload(paths)
                self.assertTrue(paths.FROZEN)
                folder = exe.resolve().parent
                self.assertEqual(paths.APP_DIR, folder)
                self.assertEqual(paths.CONFIG_PATH, folder / "config.json")
                self.assertEqual(paths.LOG_FILE, folder / "macro.log")
                self.assertNotEqual(paths.APP_DIR, ROOT)

    def test_config_follows_paths(self):
        import config
        self.assertEqual(Path(config.CONFIG_PATH), paths.CONFIG_PATH)

    def test_version_is_dotted_numbers(self):
        import version
        parts = version.VERSION.split(".")
        self.assertGreaterEqual(len(parts), 2)
        self.assertTrue(all(p.isdigit() for p in parts), version.VERSION)


if __name__ == "__main__":
    unittest.main(verbosity=2)
