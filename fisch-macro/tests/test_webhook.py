"""Tests for webhook.py. Everything goes to a small server on this PC; Discord is never called."""
import json
import os
import sys
import threading
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import webhook  # noqa: E402

TOKEN = "aB3_-" * 13
REAL = "https://discord.com/api/webhooks/123456789012345678/" + TOKEN
STATS = {"casts": "12", "caught": "9", "bad_reels": "1", "shakes": "40", "no_bite": "2",
         "time": "10:05"}


class CleanUrlTest(unittest.TestCase):
    def test_accepts_discord_webhooks(self):
        for url in (REAL, " %s\n" % REAL, REAL + "/", REAL + "?wait=true",
                    REAL.replace("discord.com", "discordapp.com"),
                    REAL.replace("discord.com", "ptb.discord.com"),
                    REAL.replace("/api/", "/api/v10/")):
            self.assertEqual(webhook.clean_url(url), REAL, url)

    def test_refuses_anything_else(self):
        for url in ("", "hello", REAL[:60], REAL.replace("https", "http"),
                    REAL.replace("discord.com", "discord.com.evil.net"),
                    REAL.replace("discord.com", "evil.net"), REAL.replace("//", "//me@"),
                    REAL + "/slack", REAL + "\n" + REAL):
            self.assertIsNone(webhook.clean_url(url), url)


class ReporterTest(unittest.TestCase):
    def setUp(self):
        test = self
        self.calls, self.answers, self.lines = [], {}, []

        class Handler(BaseHTTPRequestHandler):
            def answer(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                test.calls.append((self.command, self.path, body))
                code, data = test.answers.get(self.command, (200, {"id": "777"}))
                data = json.dumps(data).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            do_POST = do_PATCH = answer

            def log_message(self, *a):
                pass
        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = "http://127.0.0.1:%d/%s" % (self.server.server_port, TOKEN)
        self.rep = webhook.Reporter(self.lines.append)
        self.rep.set_url(self.url)

    def tick(self, now, running=True, status="Reeling"):
        self.rep.tick(STATS, status, running, now)
        if self.rep.thread:
            self.rep.thread.join(10)

    def methods(self):
        return [c[0] for c in self.calls]

    def test_one_message_that_is_edited(self):
        for now in (0, 1, 30, 59, 60, 90, 121):
            self.tick(now)
        self.assertEqual(self.methods(), ["POST", "PATCH", "PATCH"])
        self.assertTrue(self.calls[1][1].endswith("/messages/777"))
        embed = self.calls[0][2]["embeds"][0]
        self.assertEqual({f["name"]: f["value"] for f in embed["fields"]},
                         {"Casts": "12", "Catches": "9", "Got away": "1", "Shakes": "40",
                          "No bite": "2", "Time": "10:05"})
        self.assertEqual(self.lines, [])

    def test_stopping_is_shown_soon_and_then_quiet(self):
        self.tick(0)
        self.tick(10, running=False, status="Stopped")
        self.tick(500, running=False, status="Stopped")
        self.assertEqual(self.methods(), ["POST", "PATCH"])
        self.assertEqual(self.calls[1][2]["embeds"][0]["description"], "Stopped")

    def test_nothing_before_the_first_start_or_without_a_webhook(self):
        self.tick(0, running=False)
        self.rep.set_url("")
        self.tick(10)
        self.assertEqual(self.calls, [])

    def test_deleted_message_is_posted_again(self):
        self.tick(0)
        self.answers["PATCH"] = (404, {"code": webhook.UNKNOWN_MESSAGE})
        self.tick(60)
        self.assertEqual(self.methods(), ["POST", "PATCH", "POST"])
        self.assertEqual(self.lines, [])

    def test_deleted_webhook_stops_and_says_so_once(self):
        self.answers["POST"] = (404, {"code": 10015})
        for now in (0, 60, 120):
            self.tick(now)
        self.assertEqual(self.methods(), ["POST"])
        self.assertEqual(len(self.lines), 1)
        self.assertIn("refused", self.lines[0])

    def test_rate_limit_waits_and_goes_on(self):
        self.answers["POST"] = (429, {"retry_after": 3})
        self.tick(0)
        self.tick(60)
        del self.answers["POST"]
        self.tick(120)
        self.assertEqual(self.methods(), ["POST"] * 3)
        self.assertEqual(len(self.lines), 1)

    def test_button_and_close(self):
        self.rep.send(STATS, "Stopped", False, 0, tell=True)
        self.rep.thread.join(10)
        self.assertEqual(self.lines, ["Discord: stats sent"])
        self.rep.close(STATS, 100)
        self.assertEqual(self.methods(), ["POST", "PATCH"])
        self.assertEqual(self.calls[1][2]["embeds"][0]["description"], "Closed")

    def test_offline_never_shows_the_address(self):
        err = urllib.error.URLError("refused " + self.url)
        with mock.patch.object(webhook.urllib.request, "urlopen", side_effect=err), \
                mock.patch.object(webhook, "_curl", return_value=None):
            self.tick(0)
            self.tick(60)
        self.assertEqual(self.lines, ["Discord: couldn't reach Discord"])

    def test_curl_gets_the_address_through_stdin(self):
        done = webhook.subprocess.CompletedProcess([], 0, b'{"id": "5"}\n200')
        with mock.patch.object(webhook.subprocess, "run", return_value=done) as run, \
                mock.patch.object(webhook.os.path, "isfile", return_value=True):
            self.assertEqual(webhook._curl("POST", REAL, b'{"a": "x\\"y"}'), (200, {"id": "5"}))
        self.assertNotIn(TOKEN, " ".join(run.call_args.args[0]))
        self.assertIn(TOKEN.encode(), run.call_args.kwargs["input"])


if __name__ == "__main__":
    unittest.main()
