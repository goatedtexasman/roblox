"""Tests for logsend.py. Uploads go to a small server on this PC; Discord is never called."""
import email
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logsend  # noqa: E402
import webhook  # noqa: E402
from config import Config  # noqa: E402
from version import VERSION  # noqa: E402

TOKEN = "aB3_-" * 13
REAL = "https://discord.com/api/webhooks/123456789012345678/" + TOKEN


class ScrubTest(unittest.TestCase):
    def scrub(self, text, home=r"C:\Users\Jo Smith", **cfg):
        return logsend.scrub(text, Config(**cfg), Path(home))

    def test_webhook_addresses(self):
        for url in (REAL, REAL.upper(), REAL.replace("/api/", "/api/v10/"), REAL + "?wait=true",
                    REAL.replace("https://discord.com", "ptb.discordapp.com"), REAL[:80]):
            got = self.scrub("before '%s' after" % url)
            self.assertEqual(got, "before '[webhook hidden]' after", url)

    def test_saved_tokens_alone(self):
        self.assertEqual(self.scrub("x %s y" % TOKEN, webhook_url=REAL), "x [hidden] y")
        self.assertEqual(self.scrub("x %s y" % TOKEN, log_webhook_url=REAL), "x [hidden] y")

    def test_user_name_in_paths(self):
        for path in (r"C:\Users\Jo Smith\Documents\a.py", r"c:\users\JOSMI~1\Documents\a.py",
                     "C:/Users/Jo O'Smith/Documents/a.py", r"C:\\Users\\Jörg\\Documents\\a.py"):
            got = self.scrub('File "%s", line 3' % path)
            self.assertIn("[user]", got)
            self.assertNotRegex(got, r"(?i)jo|jörg|smi")
            self.assertTrue(got.endswith('a.py", line 3'), got)

    def test_user_folder_somewhere_else(self):
        self.assertEqual(self.scrub(r"D:\\Jo\\x.py d:/jo/x.py", home=r"D:\Jo"),
                         r"[home]\\x.py [home]/x.py")
        self.assertEqual(self.scrub(r"D:\Joking\x.py", home=r"D:\Jo"), r"D:\Joking\x.py")

    def test_ordinary_lines_are_left_alone(self):
        text = "[10:00:01] reel done in 5.1s (fish in bar 90% of 400 frames) | casts=3\n"
        self.assertEqual(self.scrub(text), text)


class BuiltInTest(unittest.TestCase):
    def test_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log_webhook.txt"
            self.assertEqual(logsend.built_in(path), "")
            for text, url in (("\ufeff%s\r\n" % REAL, REAL), ("hello", ""), ("", "")):
                path.write_bytes(text.encode("utf-8"))
                self.assertEqual(logsend.built_in(path), url)
            path.write_text(REAL, encoding="utf-8")
            with mock.patch.object(logsend, "BUILT_IN_FILE", path):
                self.assertEqual(logsend.scrub("x %s y" % TOKEN, Config()), "x [hidden] y")


class SendTest(unittest.TestCase):
    def setUp(self):
        test = self
        self.calls, self.code, self.lines = [], 200, []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                test.calls.append((self.path, self.headers["Content-Type"], body))
                self.send_response(test.code)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *a):
                pass
        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        tmp = Path(tempfile.mkdtemp(prefix="fisch_log_test_"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        self.path = tmp / "macro.log"
        self.cfg = Config(webhook_url=REAL, cast_hold_s=1.25, log_webhook_url="http://127.0.0.1:%d/%s"
                          % (self.server.server_port, TOKEN))
        self.sender = logsend.LogSender(self.lines.append)

    def send(self):
        self.sender.send(self.path, self.cfg, self.cfg.log_webhook_url)
        if self.sender.thread:
            self.sender.thread.join(10)

    def parts(self):
        path, kind, body = self.calls[-1]
        self.assertTrue(path.endswith("?wait=true"))
        msg = email.message_from_bytes(b"Content-Type: " + kind.encode() + b"\r\n\r\n" + body)
        return {p.get_param("name", header="Content-Disposition"): p for p in msg.get_payload()}

    def test_uploads_the_log_as_a_file(self):
        self.path.write_text("[10:00:00] café %s\nC:\\Users\\Jo\\x\n" % REAL, encoding="utf-8")
        self.send()
        parts = self.parts()
        self.assertEqual(json.loads(parts["payload_json"].get_payload())["allowed_mentions"],
                         {"parse": []})
        self.assertTrue(parts["files[0]"].get_filename().endswith(".txt"))
        text = parts["files[0]"].get_payload(decode=True).decode("utf-8")
        self.assertIn("Fisch Macro " + VERSION, text)
        self.assertIn('"cast_hold_s": 1.25', text)
        self.assertIn("[10:00:00] café [webhook hidden]\nC:\\Users\\[user]\\x", text)
        self.assertNotIn(TOKEN, text)
        self.assertNotIn("webhook_url", text)
        self.assertEqual(self.lines, ["Send log: sending...", "Send log: sent, thank you!"])

    def test_only_the_newest_part_from_a_whole_line(self):
        self.path.write_text("".join("line %06d\n" % i for i in range(40_000)), encoding="utf-8")
        text = logsend.read_tail(self.path)
        self.assertLessEqual(len(text), logsend.MAX_LOG_BYTES)
        self.assertGreater(len(text), logsend.MAX_LOG_BYTES - 20)
        self.assertRegex(text.splitlines()[0], r"^line \d{6}$")
        self.assertTrue(text.endswith("line 039999\n"))

    def test_problems_are_explained_without_the_address(self):
        self.path.write_text("x\n", encoding="utf-8")
        for code, words in ((404, "refused"), (429, "try again"), (500, "error 500")):
            self.code = code
            self.send()
            self.assertIn(words, self.lines[-1])
        with mock.patch.object(webhook, "request", side_effect=OSError(self.cfg.log_webhook_url)):
            self.send()
        self.assertEqual(self.lines[-1], "Send log: couldn't reach Discord")
        self.assertNotIn(TOKEN, "\n".join(self.lines))

    def test_no_log_file(self):
        self.send()
        self.assertEqual(self.calls, [])
        self.assertIn("can't be read", self.lines[-1])


if __name__ == "__main__":
    unittest.main()
