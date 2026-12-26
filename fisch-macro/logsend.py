"""The "Send log" button: posts the end of macro.log to a Discord channel, as a text file, through
the log webhook: the one in log_webhook.txt, which build_exe.ps1 packs into FischMacro.exe, or else
the one pasted in the window. Only when the button is clicked, and no pictures.

log_webhook.txt is never committed: the repository is public. Its address can still be dug out of
the .exe, so use a webhook made only for this, in a channel of its own, that can be replaced.

Webhook addresses and the Windows user name in folder paths are taken out before anything is sent.
"""
from __future__ import annotations

import json
import platform
import re
import threading
import time
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Callable

import paths
import webhook
from config import Config
from version import VERSION

MAX_LOG_BYTES = 200_000         # only the newest part of the log is sent
TIMEOUT_S = 30.0                # uploading takes longer than the stats do
# Next to the code: in the .exe that is the folder it unpacks itself to.
BUILT_IN_FILE = Path(__file__).resolve().with_name("log_webhook.txt")
_WEBHOOK = re.compile(r"[\w.:/-]*api/(?:v\d+/)?webhooks/[^\s\"'<>]*", re.IGNORECASE)
# Up to the next character a Windows user name can't have. It can have spaces, so a path that ends
# at the name takes the rest of its line with it: better too much than half a name.
_USER = re.compile(r"([\\/]Users[\\/]+)[^\\/:*?\"<>|\r\n]+", re.IGNORECASE)


def built_in(path: Path | None = None) -> str:
    """The address in log_webhook.txt, or "" if there is none."""
    try:
        text = (path or BUILT_IN_FILE).read_text(encoding="utf-8-sig")   # Notepad can add a BOM
    except (OSError, ValueError):
        return ""
    return webhook.clean_url(text) or ""


def scrub(text: str, cfg: Config, home: Path | None = None) -> str:
    """text without webhook addresses and without the user name in paths."""
    for url in (cfg.webhook_url, cfg.log_webhook_url, built_in()):
        token = str(url or "").rstrip("/").rpartition("/")[2]
        if len(token) >= 20:
            text = text.replace(token, "[hidden]")
    text = _WEBHOOK.sub("[webhook hidden]", text)
    text = _USER.sub(r"\1[user]", text)
    # A user folder that isn't under "Users", with either slash, single or doubled.
    parts = [p for p in re.split(r"[\\/]+", str(home or Path.home())) if p]
    if len(parts) >= 2:
        text = re.sub(r"[\\/]+".join(map(re.escape, parts)) + r"(?![^\\/\s\"':])",
                      "[home]", text, flags=re.IGNORECASE)
    return text


def read_tail(path: Path, limit: int = MAX_LOG_BYTES) -> str:
    """The newest `limit` bytes of the log, from the start of a line. Raises OSError."""
    with path.open("rb") as f:
        size = f.seek(0, 2)
        f.seek(max(0, size - limit))
        data = f.read(limit)
    if size > limit:
        data = data.partition(b"\n")[2]     # half a line could hold half a webhook address
    return data.decode("utf-8", errors="replace").replace("\r\n", "\n")


def report(path: Path, cfg: Config) -> str:
    """What is sent: version and settings, then the end of the log."""
    settings = {k: v for k, v in asdict(cfg).items() if "webhook" not in k}
    head = "Fisch Macro %s (%s) on %s\nSent %s\nSettings: %s\n\n--- log ---\n" % (
        VERSION, "exe" if paths.FROZEN else "source", platform.platform(),
        time.strftime("%Y-%m-%d %H:%M:%S"), json.dumps(settings))
    return scrub(head + read_tail(path), cfg)


def form(text: str) -> tuple[bytes, str]:
    """(body, content type) of the message with text attached as a file."""
    edge = "fisch" + uuid.uuid4().hex
    payload = {"username": "Fisch Macro", "allowed_mentions": {"parse": []},
               "content": "Macro log, v%s" % VERSION}
    name = "fisch-log-%s.txt" % time.strftime("%Y%m%d-%H%M%S")
    body = ('--%s\r\nContent-Disposition: form-data; name="payload_json"\r\n'
            "Content-Type: application/json\r\n\r\n%s\r\n"
            '--%s\r\nContent-Disposition: form-data; name="files[0]"; filename="%s"\r\n'
            "Content-Type: text/plain; charset=utf-8\r\n\r\n"
            % (edge, json.dumps(payload), edge, name)).encode("ascii")
    return (body + text.encode("utf-8") + ("\r\n--%s--\r\n" % edge).encode("ascii"),
            "multipart/form-data; boundary=" + edge)


class LogSender:
    """Sends the log on a thread of its own; says how it went through log()."""

    def __init__(self, log: Callable[[str], None]) -> None:
        self.log = log
        self.thread: threading.Thread | None = None

    def busy(self) -> bool:
        return self.thread is not None and self.thread.is_alive()

    def send(self, path: Path, cfg: Config, url: str) -> None:
        if self.busy():
            self.log("Send log: still sending the last one")
            return
        try:
            text = report(path, cfg)
        except OSError as e:
            self.log("Send log: macro.log can't be read (%s)" % type(e).__name__)
            return
        self.log("Send log: sending...")
        self.thread = threading.Thread(target=self._send, daemon=True, name="logsend",
                                       args=(url, text))
        self.thread.start()

    def close(self) -> None:
        """The window closes: give a log on its way a moment to arrive."""
        if self.thread is not None:
            self.thread.join(webhook.CLOSE_WAIT_S)

    def _send(self, url: str, text: str) -> None:
        try:
            body, kind = form(text)
            code, _ = webhook.request("POST", url + "?wait=true", body, kind, TIMEOUT_S)
        except Exception as e:  # noqa: BLE001 - offline...; never show the address
            self.log("Send log: " + ("couldn't reach Discord" if isinstance(e, OSError)
                                     else "sending failed (%s)" % type(e).__name__))
            return
        if code in (200, 204):
            self.log("Send log: sent, thank you!")
        elif code in (401, 403, 404):
            self.log("Send log: the log webhook was refused (error %d). Is there a newer version?" % code)
        elif code == 429:
            self.log("Send log: Discord is busy, try again in a minute")
        else:
            self.log("Send log: sending failed (error %d)" % code)
