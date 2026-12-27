"""Tests for fisch_update.py. No network: GitHub is faked with in-memory responses."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fisch_update as fu  # noqa: E402
import paths  # noqa: E402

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


def release(tag, asset="FischMacro.exe", draft=False, prerelease=False, size=None):
    assets = [{"name": "notes.txt", "browser_download_url": "https://example.invalid/notes"}]
    if asset:
        assets.append({"name": asset, "size": size,
                       "browser_download_url": "https://example.invalid/%s/%s" % (tag, asset)})
    return {"tag_name": tag, "draft": draft, "prerelease": prerelease, "assets": assets}


FAKE_EXE = b"MZ" + b"\0" * 2_000_000


class DownloadSizeTest(unittest.TestCase):
    """Source copies update from a zip of the whole repository, so .gitattributes keeps the other
    projects out of it."""

    def test_only_the_macro_is_in_the_zip(self):
        repo = Path(__file__).resolve().parents[2]
        if not (repo / ".git").exists() or shutil.which("git") is None:
            self.skipTest("not a git clone")
        names = [n for n in subprocess.run(["git", "ls-tree", "-z", "--name-only", "HEAD"], cwd=repo,
                 capture_output=True, check=True).stdout.decode("utf-8").split("\0") if n]
        out = subprocess.run(["git", "check-attr", "-z", "export-ignore", "--"] + names, cwd=repo,
                             capture_output=True, check=True).stdout.decode("utf-8").split("\0")
        left_out = dict(zip(out[0::3], out[2::3]))
        self.assertEqual([n for n in names if left_out[n] != "set"], ["fisch-macro"])


class FrozenTest(unittest.TestCase):
    """FischMacro.exe mode: GitHub releases, faked."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        for target, attr, value in ((paths, "FROZEN", True),
                                    (paths, "APP_DIR", Path(self.dir)),
                                    (fu, "VERSION", "1.0.0"),
                                    (fu, "_get", self.fake_get),
                                    (fu, "_download", self.fake_download),
                                    (fu, "is_git_checkout", lambda path=None: True)):
            p = mock.patch.object(target, attr, value)
            p.start()
            self.addCleanup(p.stop)
        self.releases = []
        self.requests = []
        self.downloads = []
        self.payload = FAKE_EXE

    def fake_get(self, url, timeout):
        self.requests.append(url)
        if isinstance(self.releases, Exception):
            raise self.releases
        return json.dumps(self.releases).encode()

    def fake_download(self, url, dest, timeout):
        self.downloads.append((url, dest))
        if isinstance(self.payload, Exception):
            raise self.payload
        with open(dest, "wb") as f:
            f.write(self.payload)

    def test_parse_version(self):
        self.assertEqual(fu.parse_version("fisch-macro-v1.2.3"), (1, 2, 3))
        self.assertEqual(fu.parse_version("1.0.0"), (1, 0, 0))
        self.assertEqual(fu.parse_version("fisch-macro-v1.2"), (1, 2, 0))
        self.assertEqual(fu.parse_version("fisch-macro-v1.10.0") > (1, 9, 9), True)
        for bad in ("fisch-macro-vx", "v1.2.3", "fisch-macro-v1.2.3-beta", "", "1..2"):
            self.assertIsNone(fu.parse_version(bad), bad)

    def test_no_releases_is_current(self):
        info = fu.check()
        self.assertEqual(info["status"], "current")
        self.assertIn("No releases yet", info["message"])
        self.assertIn("/repos/goatedtexasman/roblox/releases", self.requests[0])
        self.assertNotIn("/commits/", self.requests[0])    # the git-commit check isn't used

    def test_git_checkout_check_skipped_when_frozen(self):
        self.releases = [release("fisch-macro-v1.1.0")]
        self.assertEqual(fu.check()["status"], "available")     # not "git"

    def test_newer_release_available(self):
        self.releases = [release("fisch-macro-v1.0.0"), release("fisch-macro-v1.1.0"),
                         release("fisch-macro-v1.0.5")]
        info = fu.check()
        self.assertEqual(info["status"], "available")
        self.assertEqual(info["message"], "Update available: v1.1.0")
        self.assertEqual(info["url"], "https://example.invalid/fisch-macro-v1.1.0/FischMacro.exe")

    def test_equal_or_older_is_current(self):
        for tags in (["fisch-macro-v1.0.0"], ["fisch-macro-v0.9.0", "fisch-macro-v1.0"]):
            self.releases = [release(t) for t in tags]
            info = fu.check()
            self.assertEqual(info["status"], "current", tags)
            self.assertIn("Up to date (v1.0.0)", info["message"])

    def test_other_projects_drafts_prereleases_and_missing_asset_ignored(self):
        self.releases = [release("v9.0.0"), release("fragile-express-v5.0.0"),
                         release("fisch-macro-v3.0.0", draft=True),
                         release("fisch-macro-v2.5.0", prerelease=True),
                         release("fisch-macro-v2.0.0", asset=None),
                         release("fisch-macro-v1.9.0", asset="FischMacro.zip"),
                         release("fisch-macro-vnext"),
                         release("fisch-macro-v1.0.0")]
        self.assertEqual(fu.check()["status"], "current")
        self.releases.append(release("fisch-macro-v1.0.1"))
        info = fu.check()
        self.assertEqual(info["status"], "available")
        self.assertIn("v1.0.1", info["message"])

    def test_network_error_is_offline(self):
        self.releases = OSError("no network")
        info = fu.check()
        self.assertEqual(info["status"], "offline")
        self.assertEqual(fu.update()["status"], "offline")
        self.assertEqual(self.downloads, [])

    def test_bad_json_is_offline(self):
        self.releases = {"message": "API rate limit exceeded"}   # not a list: no releases
        self.assertEqual(fu.check()["status"], "current")

    def test_update_downloads_pending_exe(self):
        self.releases = [release("fisch-macro-v1.2.0", size=len(FAKE_EXE))]
        res = fu.update()
        self.assertEqual(res["status"], "updated", res)
        self.assertEqual(res["changed"], ["FischMacro.exe"])
        self.assertTrue(res["restart_required"])
        self.assertIn("v1.2.0", res["message"])
        pending = os.path.join(self.dir, "FischMacro.exe.new")
        self.assertTrue(fu.pending_update())
        self.assertEqual(fu.pending_path(), pending)
        with open(pending, "rb") as f:
            self.assertEqual(f.read(), FAKE_EXE)
        self.assertEqual(self.downloads[0][0],
                         "https://example.invalid/fisch-macro-v1.2.0/FischMacro.exe")
        self.assertNotEqual(self.downloads[0][1], pending)          # written under a temp name
        self.assertEqual(sorted(os.listdir(self.dir)), ["FischMacro.exe.new"])

    def check_rejected(self, payload, size=None):
        self.releases = [release("fisch-macro-v1.2.0", size=size)]
        self.payload = payload
        res = fu.update()
        self.assertEqual(res["status"], "failed")
        self.assertFalse(fu.pending_update())
        self.assertEqual(os.listdir(self.dir), [])                  # nothing left behind
        return res

    def test_rejects_non_exe(self):
        self.check_rejected(b"<html>" + b"x" * 2_000_000)

    def test_rejects_tiny_download(self):
        self.check_rejected(b"MZ" + b"\0" * 1000)

    def test_rejects_cut_off_download(self):
        res = self.check_rejected(FAKE_EXE, size=len(FAKE_EXE) + 10)
        self.assertIn("cut off", res["message"])

    def test_download_error_fails_cleanly(self):
        self.check_rejected(OSError("connection reset"))

    def test_failed_download_keeps_earlier_pending(self):
        pending = os.path.join(self.dir, "FischMacro.exe.new")
        with open(pending, "wb") as f:
            f.write(FAKE_EXE)
        self.releases = [release("fisch-macro-v1.2.0")]
        self.payload = b"nope"
        self.assertEqual(fu.update()["status"], "failed")
        with open(pending, "rb") as f:
            self.assertEqual(f.read(), FAKE_EXE)

    # ----- swap_on_exit ---------------------------------------------------------------------
    def test_swap_does_nothing_without_pending_or_when_not_frozen(self):
        launched = []
        with mock.patch.object(fu, "_launch_swap", lambda *a, **k: launched.append(a)):
            self.assertFalse(fu.swap_on_exit(relaunch=True))
            with open(fu.pending_path(), "wb") as f:
                f.write(FAKE_EXE)
            with mock.patch.object(paths, "FROZEN", False):
                self.assertFalse(fu.swap_on_exit(relaunch=True))
        self.assertEqual(launched, [])

    def test_swap_launch_arguments(self):
        with open(fu.pending_path(), "wb") as f:
            f.write(FAKE_EXE)
        exe = os.path.join(self.dir, "FischMacro.exe")
        calls = []

        def fake_popen(cmdline, **kw):
            calls.append((cmdline, kw))
        with mock.patch.object(fu.sys, "executable", exe), \
                mock.patch.object(fu.subprocess, "Popen", fake_popen), \
                mock.patch.dict(os.environ, {"_PYI_ARCHIVE_FILE": "x", "_MEIPASS2": "y"}):
            for relaunch in (True, False):
                self.assertTrue(fu.swap_on_exit(relaunch=relaunch))
        self.assertEqual(len(calls), 2)
        for (cmdline, kw), flag in zip(calls, ('"1"', '"0"')):
            script = cmdline.split('/c ""', 1)[1].split('"', 1)[0]
            self.assertTrue(script.endswith(".cmd"))
            self.addCleanup(lambda s=script: os.path.exists(s) and os.remove(s))
            with open(script, encoding="ascii") as f:
                self.assertIn('move /y "%NEW%" "%EXE%"', f.read())
            self.assertIn('"%s" "%s" "FischMacro.exe" %s "%d" "%d"'
                          % (fu.pending_path(), exe, flag, os.getpid(), os.getppid()), cmdline)
            self.assertTrue(kw["creationflags"] & subprocess.CREATE_NO_WINDOW)
            self.assertTrue(kw["close_fds"])
            self.assertEqual(kw["cwd"], self.dir)
            env = kw["env"]
            self.assertEqual(env["PYINSTALLER_RESET_ENVIRONMENT"], "1")
            self.assertNotIn("_PYI_ARCHIVE_FILE", env)
            self.assertNotIn("_MEIPASS2", env)

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_swap_script_really_swaps_after_exit(self):
        # A real run of the script against dummy files, in a folder with awkward characters,
        # waiting on a short-lived dummy process (python sleeping 2 s) instead of the app.
        folder = os.path.join(self.dir, "Fisch Macro (test) & co")
        os.makedirs(folder)
        exe = os.path.join(folder, "FischMacro.exe")
        new = exe + ".new"
        with open(exe, "w") as f:
            f.write("old")
        with open(new, "w") as f:
            f.write("new")
        dummy = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(2)"],
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        self.addCleanup(dummy.kill)
        # its real image name (the Microsoft Store python.exe is an alias of python3.X.exe)
        row = subprocess.run(["tasklist", "/NH", "/FO", "CSV", "/FI", "PID eq %d" % dummy.pid],
                             capture_output=True, text=True,
                             creationflags=subprocess.CREATE_NO_WINDOW).stdout
        image = row.strip().split('","')[0].strip('"')
        self.assertTrue(image.lower().endswith(".exe"), row)
        script = fu._write_swap_script()
        self.addCleanup(lambda: os.path.exists(script) and os.remove(script))
        start = time.monotonic()
        proc = fu._launch_swap(script, new, exe, image,
                               relaunch=False, pids=[dummy.pid, 4], cwd=folder)
        time.sleep(1.0)
        self.assertIsNone(dummy.poll())                       # still running...
        with open(exe) as f:
            self.assertEqual(f.read(), "old")                 # ...so nothing swapped yet
        dummy.wait(5)
        proc.wait(8)
        self.assertLess(time.monotonic() - start, 10)
        with open(exe) as f:
            self.assertEqual(f.read(), "new")
        self.assertFalse(os.path.exists(new))
        self.assertFalse(os.path.exists(script))              # the script deleted itself


class PythonCannotConnectTest(unittest.TestCase):
    """On some PCs only Python can't reach GitHub (missing root certificate, antivirus)."""

    def setUp(self):
        import ssl
        import urllib.error
        err = ssl.SSLCertVerificationError(1, "certificate verify failed")
        err.verify_message = "unable to get local issuer certificate"
        self.error = urllib.error.URLError(err)

        def refuse(*a, **k):
            raise self.error
        self.ran = []
        self.code = 0

        def run(cmd, **k):
            self.ran.append(cmd)
            if "--output" in cmd and not self.code:
                with open(cmd[cmd.index("--output") + 1], "wb") as f:
                    f.write(b"MZdata")
            return fu.subprocess.CompletedProcess(cmd, self.code, b"[]")
        for obj, name, new in ((fu.urllib.request, "urlopen", refuse), (fu.subprocess, "run", run),
                               (fu.os.path, "isfile", lambda p: True)):
            self.addCleanup(setattr, obj, name, getattr(obj, name))
            setattr(obj, name, new)

    def test_windows_curl_takes_over(self):
        self.assertEqual(fu._get("https://api.github.com/x", 5), b"[]")
        self.assertTrue(self.ran[0][0].lower().endswith("system32\\curl.exe"))
        self.assertFalse({"-k", "--insecure"} & set(self.ran[0]))    # certificates are checked

    def test_download(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "x.part")
            fu._download("https://github.com/x", dest, 60)
            with open(dest, "rb") as f:
                self.assertEqual(f.read(), b"MZdata")

    def test_says_why_when_both_fail(self):
        self.code = 60
        info = fu._check_release(5)
        self.assertEqual(info["status"], "offline")
        self.assertIn("unable to get local issuer certificate", info["message"])

    def test_error_answer_is_not_asked_again(self):
        import urllib.error
        self.error = urllib.error.HTTPError("https://x", 403, "rate limit", {}, None)
        self.assertIn("error 403", fu._check_release(5)["message"])
        self.assertEqual(self.ran, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
