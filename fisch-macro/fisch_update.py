#!/usr/bin/env python3
"""
Auto update
===========

Checks GitHub for a newer version of the Fisch macro and, if there is one, downloads it and
replaces this folder's program files. Your own files (config.json with your settings, macro.log,
screenshots) are never touched.

The window app runs this every time it opens (unless "Update automatically" is off), and has a
"Check for updates" button. You can also run it yourself:

    python fisch_update.py          # update now if there's something new
    python fisch_update.py --check  # only say whether there is

A folder that is part of a git clone is left alone: update that with  git pull .
Only the Python standard library is used.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import urllib.request
import zipfile

OWNER = "goatedtexasman"
REPO = "roblox"
BRANCH = "feature/fisch-macro"          # the branch on GitHub that updates come from
FOLDER = "fisch-macro/"                 # the macro's folder inside the repository

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION_FILE = os.path.join(HERE, ".fisch_version")
# Never overwritten, even if the repository had them.
KEEP = {"config.json", "macro.log", ".fisch_version", "calib_screenshot.png",
        "autodetect_result.png", "shake_result.png"}
# A download must contain these, or it isn't the macro and nothing is changed.
MUST_HAVE = ("gui.py", "main.py", "Fisch Macro.pyw")


def _get(url: str, timeout: float) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "fisch-macro-updater",
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def installed_version() -> str:
    try:
        with open(VERSION_FILE, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def is_git_checkout(path: str = HERE) -> bool:
    """A developer's clone: leave it to git, don't overwrite files."""
    p = os.path.abspath(path)
    while True:
        if os.path.exists(os.path.join(p, ".git")):
            return True
        parent = os.path.dirname(p)
        if parent == p:
            return False
        p = parent


def latest_version(timeout: float = 5) -> tuple[str, str]:
    """(commit id, first line of its message) of the newest version on GitHub."""
    data = json.loads(_get("https://api.github.com/repos/%s/%s/commits/%s"
                           % (OWNER, REPO, BRANCH), timeout))
    return data["sha"], data["commit"]["message"].splitlines()[0]


def check(timeout: float = 5) -> dict:
    """What an update would do, without doing it."""
    if is_git_checkout():
        return {"status": "git", "message": "This folder is a git clone: update it with 'git pull'."}
    try:
        sha, msg = latest_version(timeout)
    except Exception as e:  # noqa: BLE001 - offline, rate-limited, branch missing...
        return {"status": "offline",
                "message": "Couldn't check for updates (%s)." % e.__class__.__name__}
    if sha == installed_version():
        return {"status": "current", "sha": sha, "message": "Up to date (%s)." % sha[:7]}
    return {"status": "available", "sha": sha, "message": "Update available: %s" % msg}


def _pip_python() -> str:
    """python.exe for pip, even when running under pythonw.exe (which has no output)."""
    exe = sys.executable
    if os.path.basename(exe).lower().startswith("pythonw"):
        cand = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.exists(cand):
            return cand
    return exe


def apply(sha: str, timeout: float = 30) -> list[str]:
    """Download that version and write its files here. Returns the files that changed."""
    data = _get("https://codeload.github.com/%s/%s/zip/%s" % (OWNER, REPO, sha), timeout)
    zf = zipfile.ZipFile(io.BytesIO(data))
    root = zf.namelist()[0].split("/")[0] + "/"            # e.g. "roblox-<sha>/"
    prefix = root + FOLDER
    files = [n for n in zf.namelist() if n.startswith(prefix) and not n.endswith("/")]
    rels = {n[len(prefix):] for n in files}
    if not all(m in rels for m in MUST_HAVE):
        raise RuntimeError("the download doesn't look like the Fisch macro; nothing changed")
    changed = []
    for name in files:
        rel = name[len(prefix):]
        if os.path.basename(rel) in KEEP or "/__pycache__/" in "/" + rel:
            continue
        dest = os.path.join(HERE, *rel.split("/"))
        new = zf.read(name)
        try:
            with open(dest, "rb") as f:
                if f.read() == new:
                    continue
        except OSError:
            pass
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        tmp = dest + ".new"
        with open(tmp, "wb") as f:
            f.write(new)
        os.replace(tmp, dest)                                # never leaves a half-written file
        changed.append(rel)
    with open(VERSION_FILE, "w", encoding="utf-8") as f:
        f.write(sha)
    if "requirements.txt" in changed:
        subprocess.call([_pip_python(), "-m", "pip", "install", "-q", "-r",
                         os.path.join(HERE, "requirements.txt")],
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return changed


def update(timeout: float = 5) -> dict:
    """Check, and apply if there's something new."""
    info = check(timeout)
    if info["status"] != "available":
        return info
    try:
        changed = apply(info["sha"])
    except Exception as e:  # noqa: BLE001
        return {"status": "failed", "message": "Update failed: %s" % e}
    return {"status": "updated", "sha": info["sha"], "changed": changed,
            "message": "Updated to %s: %s" % (info["sha"][:7],
                                              ", ".join(changed) or "no file changes")}


if __name__ == "__main__":
    print((check() if "--check" in sys.argv else update())["message"])
