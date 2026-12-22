"""Tests for fisch_update.py. No network: GitHub is faked with in-memory responses."""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fisch_update as fu  # noqa: E402

SHA = "a" * 40


def make_zip(files: dict, root: str = "roblox-" + SHA) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(root + "/", "")
        z.writestr(root + "/README.md", "repo readme")
        for rel, data in files.items():
            z.writestr("%s/fisch-macro/%s" % (root, rel), data)
        z.writestr(root + "/Fragile Express/game.lua", "not ours")
    return buf.getvalue()


GOOD = {"gui.py": "gui v2", "main.py": "main v2", "Fisch Macro.pyw": "launcher v2",
        "vision.py": "vision v2", "tests/test_new.py": "new test",
        "config.json": '{"from": "repo"}', "macro.log": "repo log"}


class UpdaterTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.saved = (fu.HERE, fu.VERSION_FILE, fu._get, fu.is_git_checkout, fu.subprocess.call)
        fu.HERE = self.dir
        fu.VERSION_FILE = os.path.join(self.dir, ".fisch_version")
        fu.is_git_checkout = lambda path=None: False
        self.pip_calls = []
        fu.subprocess.call = lambda *a, **k: self.pip_calls.append(a) or 0
        self.zip = make_zip(GOOD)
        self.requests = []

        def fake_get(url, timeout):
            self.requests.append(url)
            if "api.github.com" in url:
                return json.dumps({"sha": SHA, "commit": {"message": "Newer macro\n\nbody"}}).encode()
            return self.zip
        fu._get = fake_get
        # the user's own files
        self.write("config.json", '{"mine": true}')
        self.write("macro.log", "my log")
        self.write("main.py", "main v2")            # already the same as the new version
        self.write("gui.py", "gui v1")

    def tearDown(self):
        fu.HERE, fu.VERSION_FILE, fu._get, fu.is_git_checkout, fu.subprocess.call = self.saved
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, rel, text):
        p = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, rel):
        with open(os.path.join(self.dir, rel), encoding="utf-8") as f:
            return f.read()

    def test_check_available_then_current(self):
        info = fu.check()
        self.assertEqual(info["status"], "available")
        self.assertIn("Newer macro", info["message"])
        self.assertIn("/repos/goatedtexasman/roblox/commits/feature/fisch-macro", self.requests[0])
        fu.update()
        self.assertEqual(fu.check()["status"], "current")

    def test_update_replaces_program_files_only(self):
        res = fu.update()
        self.assertEqual(res["status"], "updated")
        self.assertEqual(self.read("gui.py"), "gui v2")
        self.assertEqual(self.read("vision.py"), "vision v2")
        self.assertEqual(self.read("tests/test_new.py"), "new test")
        self.assertEqual(self.read("config.json"), '{"mine": true}')   # settings kept
        self.assertEqual(self.read("macro.log"), "my log")
        self.assertNotIn("main.py", res["changed"])                    # unchanged file skipped
        self.assertNotIn("README.md", res["changed"])                  # repo root not copied
        self.assertFalse(os.path.exists(os.path.join(self.dir, "game.lua")))
        self.assertEqual(fu.installed_version(), SHA)
        self.assertFalse([n for n in os.listdir(self.dir) if n.endswith(".new")])
        self.assertEqual(self.pip_calls, [])

    def test_requirements_change_runs_pip(self):
        self.zip = make_zip(dict(GOOD, **{"requirements.txt": "mss\nnumpy\n"}))
        res = fu.update()
        self.assertIn("requirements.txt", res["changed"])
        self.assertEqual(len(self.pip_calls), 1)
        self.assertIn("pip", self.pip_calls[0][0])

    def test_wrong_download_changes_nothing(self):
        self.zip = make_zip({"something.py": "x"})
        res = fu.update()
        self.assertEqual(res["status"], "failed")
        self.assertEqual(self.read("gui.py"), "gui v1")
        self.assertEqual(fu.installed_version(), "")

    def test_offline(self):
        def boom(url, timeout):
            raise OSError("no network")
        fu._get = boom
        self.assertEqual(fu.check()["status"], "offline")
        self.assertEqual(fu.update()["status"], "offline")
        self.assertEqual(self.read("gui.py"), "gui v1")

    def test_git_checkout_left_alone(self):
        fu.is_git_checkout = lambda path=None: True
        res = fu.update()
        self.assertEqual(res["status"], "git")
        self.assertEqual(self.requests, [])
        self.assertEqual(self.read("gui.py"), "gui v1")

    def test_real_git_detection(self):
        # the real function, on a temp tree with and without a .git folder above it
        real = self.saved[3]
        sub = os.path.join(self.dir, "repo", "fisch-macro")
        os.makedirs(sub)
        self.assertFalse(real(sub))
        os.makedirs(os.path.join(self.dir, "repo", ".git"))
        self.assertTrue(real(sub))


if __name__ == "__main__":
    unittest.main(verbosity=2)
