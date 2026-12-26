"""Sends the stats in the window to a Discord channel through a webhook the player pasted in.

One message per session: posted when the macro starts, then edited after every fish (caught or got
away) and when the macro stops, so the channel doesn't fill up. Only the numbers shown in the window are sent.

Whoever has a webhook's address can post to the channel, so it is treated like a password: it is
saved in config.json only and never written to the log.
"""
from __future__ import annotations

import json
import os
import re
import ssl
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Callable

from version import VERSION

MIN_GAP_S = 2.0                 # at least this long between two edits (Discord limits them)
TIMEOUT_S = 8.0
JSON = "application/json"
CLOSE_WAIT_S = 3.0              # closing the window waits this long for the last edit
FIELDS = (("casts", "Casts"), ("caught", "Catches"), ("bad_reels", "Got away"),
          ("shakes", "Shakes"), ("no_bite", "No bite"), ("time", "Time"))
_URL = re.compile(r"https://(?:(?:canary|ptb)\.)?discord(?:app)?\.com/api/(?:v\d+/)?"
                  r"webhooks/(\d{5,25})/([\w-]{20,200})/?(?:\?.*)?", re.ASCII)
UNKNOWN_MESSAGE = 10008         # Discord's code: the message was deleted


def clean_url(text: str) -> str | None:
    """The webhook's address in its plain form, or None if text isn't a Discord webhook."""
    m = _URL.fullmatch(text.strip())
    return "https://discord.com/api/webhooks/%s/%s" % m.groups() if m else None


def message(stats: dict, status: str, running: bool) -> dict:
    return {"username": "Fisch Macro",
            "allowed_mentions": {"parse": []},
            "embeds": [{"title": "Fisch Macro", "description": status,
                        "color": 0x34A853 if running else 0x9AA0A6,
                        "fields": [{"name": label, "value": str(stats.get(key, 0)), "inline": True}
                                   for key, label in FIELDS],
                        "footer": {"text": "v%s" % VERSION},
                        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}]}


def _request(method: str, url: str, payload: dict) -> tuple[int, dict]:
    return request(method, url, json.dumps(payload).encode("ascii"))


def request(method: str, url: str, data: bytes, kind: str = JSON,
            timeout: float = TIMEOUT_S) -> tuple[int, dict]:
    """(HTTP status, answer). kind: data's content type. Raises OSError if Discord can't be
    reached."""
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Content-Type": kind, "User-Agent": "FischMacro (webhook, %s)" % VERSION})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, _json(r.read())
    except urllib.error.HTTPError as e:
        with e:
            return e.code, _json(e.read())
    except (OSError, ssl.SSLError) as e:
        # On some PCs only Python can't connect (see fisch_update._curl).
        got = _curl(method, url, data, kind, timeout)
        if got is None:
            raise OSError("no connection to Discord") from e
        return got


def _json(data: bytes) -> dict:
    try:
        got = json.loads(data)
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def _curl(method: str, url: str, data: bytes, kind: str = JSON,
          timeout: float = TIMEOUT_S) -> tuple[int, dict] | None:
    """The same request by Windows' own curl.exe, or None if that can't connect either."""
    exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
    if not os.path.isfile(exe):
        return None

    def quoted(text: str) -> str:
        return '"%s"' % text.replace("\\", "\\\\").replace('"', '\\"')
    # Through its standard input: other programs can see a command line, and the address is secret.
    # The data goes through a file instead, as a log is too long for an option. curl runs in the
    # file's folder, so that folder's name (it can have any letters) isn't in the options.
    options = "\n".join("%s = %s" % (k, quoted(v)) for k, v in (
        ("url", url), ("request", method), ("header", "Content-Type: " + kind),
        ("user-agent", "FischMacro (webhook, %s)" % VERSION), ("data-binary", "@body"),
        ("write-out", r"\n%{http_code}")))
    try:
        with tempfile.TemporaryDirectory(prefix="fisch_", ignore_cleanup_errors=True) as tmp:
            with open(os.path.join(tmp, "body"), "wb") as f:
                f.write(data)
            r = subprocess.run([exe, "-q", "--silent", "--proto", "=https",
                                "--ssl-revoke-best-effort", "--max-time", str(int(timeout)),
                                "--config", "-"],
                               input=options.encode("ascii"), stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, timeout=timeout + 5, cwd=tmp,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    body, _, code = r.stdout.rpartition(b"\n")
    if r.returncode != 0 or not code.strip().isdigit():
        return None
    return int(code), _json(body)


class Reporter:
    """Keeps one Discord message up to date. Call tick() often from the window's thread; the
    sending itself happens on threads of its own."""

    def __init__(self, log: Callable[[str], None]) -> None:
        self.log = log
        self.url = ""
        self.message_id: str | None = None
        self.thread: threading.Thread | None = None
        self.last_sent: float | None = None
        self.last_running = False
        self.last_fish: tuple | None = None    # (catches, got away) as last sent
        self.last_result = ""                  # how the last fish went
        self.refused = False            # Discord doesn't know this webhook: don't keep asking
        self.problem = ""               # last problem logged, so it isn't repeated every minute

    def set_url(self, url: str) -> None:
        if url != self.url:
            self.url = url
            self.message_id, self.last_sent, self.last_running = None, None, False
            self.refused, self.problem = False, ""

    def busy(self) -> bool:
        return self.thread is not None and self.thread.is_alive()

    def tick(self, stats: dict, status: str, running: bool, now: float) -> None:
        if not self.url or self.refused or self.busy():
            return
        if self.last_sent is not None and now - self.last_sent < MIN_GAP_S:
            return
        if running != self.last_running or (self.last_fish is not None
                                            and self._fish(stats) != self.last_fish):
            self.send(stats, status, running, now)

    @staticmethod
    def _fish(stats: dict) -> tuple[int, int]:
        return int(stats.get("caught", 0)), int(stats.get("bad_reels", 0))

    def send(self, stats: dict, status: str, running: bool, now: float,
             tell: bool = False) -> None:
        """Send now. tell: also log that it worked (the button)."""
        if not self.url or self.busy():
            return
        fish = self._fish(stats)
        if self.last_fish is not None and fish != self.last_fish:
            self.last_result = "got away" if fish[1] > self.last_fish[1] else "caught"
        self.last_sent, self.last_running, self.last_fish = now, running, fish
        if running:
            status = "Fishing"           # the state itself changes all the time
        if self.last_result:
            status += "\nLast fish: **%s**" % self.last_result
        if tell:
            self.refused, self.problem = False, ""
        self.thread = threading.Thread(target=self._send, daemon=True, name="webhook",
                                       args=(self.url, message(stats, status, running), tell))
        self.thread.start()

    def close(self, stats: dict, now: float) -> None:
        """The window closes: leave the message saying so, without waiting long."""
        if self.thread is not None:
            self.thread.join(CLOSE_WAIT_S)
        if self.message_id is None or self.refused:
            return
        self.send(stats, "Closed", False, now)
        self.thread.join(CLOSE_WAIT_S)

    def _send(self, url: str, payload: dict, tell: bool) -> None:
        try:
            code, answer = 0, {}
            mid = self.message_id
            if mid is not None:
                code, answer = _request("PATCH", "%s/messages/%s" % (url, mid), payload)
            if mid is None or code == 404 and answer.get("code") == UNKNOWN_MESSAGE:
                code, answer = _request("POST", url + "?wait=true", payload)
                if code == 200 and url == self.url:
                    self.message_id = str(answer.get("id") or "") or None
        except Exception as e:  # noqa: BLE001 - offline...; never show the address
            self._problem("couldn't reach Discord" if isinstance(e, OSError)
                          else "sending failed (%s)" % type(e).__name__)
            return
        if url != self.url:
            return                              # changed meanwhile
        if code in (200, 204):
            self.problem = ""
            if tell:
                self.log("Discord: stats sent")
        elif code in (401, 403, 404):
            self.refused = True
            self._problem("the webhook was refused (error %d). Was it deleted? Paste a new one" % code)
        else:
            self._problem("sending failed (error %d), trying again later" % code)

    def _problem(self, text: str) -> None:
        if text != self.problem:
            self.problem = text
            self.log("Discord: " + text)
