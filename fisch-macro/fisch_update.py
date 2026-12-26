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

FischMacro.exe (the single-file build) updates differently: its program files are packed inside
the .exe, so instead it looks at the GitHub releases tagged fisch-macro-v<version> that have a
FischMacro.exe attached. A newer one is downloaded next to the running .exe as
"FischMacro.exe.new"; Windows won't let a running .exe be replaced, so when the app closes a
small script waits for it to exit, moves the new file over the old one and (for a restart)
opens it again.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile

import paths
from version import VERSION

OWNER = "goatedtexasman"
REPO = "roblox"
BRANCH = "feature/fisch-macro"          # the branch on GitHub that updates come from
FOLDER = "fisch-macro/"                 # the macro's folder inside the repository

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION_FILE = os.path.join(HERE, ".fisch_version")
# Never overwritten, even if the repository had them.
KEEP = {"config.json", "macro.log", "log_webhook.txt", ".fisch_version", "calib_screenshot.png",
        "autodetect_result.png", "shake_result.png"}
# A download must contain these, or it isn't the macro and nothing is changed.
MUST_HAVE = ("gui.py", "main.py", "Fisch Macro.pyw")

# FischMacro.exe updates (GitHub releases). The repository holds other projects too, so only
# releases tagged TAG_PREFIX + "<version>" with an EXE_ASSET attached count.
TAG_PREFIX = "fisch-macro-v"
EXE_ASSET = "FischMacro.exe"
PENDING_NAME = EXE_ASSET + ".new"      # downloaded update, swapped in when the app closes
MIN_EXE_BYTES = 1_000_000              # a real build is tens of MB; less is an error page


def _get(url: str, timeout: float) -> bytes:
    accept = "application/vnd.github+json"
    req = urllib.request.Request(url, headers={"User-Agent": "fisch-macro-updater",
                                               "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError:
        raise                                # GitHub answered: asking another way won't help
    except (OSError, ssl.SSLError) as e:
        data = _curl(url, accept, ["--max-time", str(max(10, int(2 * timeout)))])
        if data is None:
            raise e
        return data


def _curl(url: str, accept: str, extra: list[str]) -> bytes | None:
    """The same request made by Windows' own curl.exe, or None if that fails too.

    Python only knows the root certificates already in Windows' store, but Windows fetches the
    missing ones when a program of its own needs them; and Python 3.13 turns down certificates
    some antivirus programs put in between. So on some PCs only Python can't reach GitHub.
    Certificates are still checked, by Windows."""
    exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
    if not os.path.isfile(exe):              # Windows 10 before 2018
        return None
    try:
        r = subprocess.run([exe, "-q", "--silent", "--fail", "--location", "--proto", "=https",
                            "--ssl-revoke-best-effort", "--connect-timeout", "8",
                            "-A", "fisch-macro-updater", "-H", "Accept: " + accept, *extra, url],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=900,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _why(e: BaseException) -> str:
    """What went wrong, in words that help to fix it."""
    if isinstance(e, urllib.error.HTTPError):
        return "GitHub answered with error %d" % e.code
    cause = e.reason if isinstance(e, urllib.error.URLError) else e
    if isinstance(cause, ssl.SSLError):
        return "secure connection refused, maybe by an antivirus: %s" % (
            getattr(cause, "verify_message", "") or cause.reason or cause)
    if isinstance(cause, socket.gaierror):
        return "github.com not found: no internet, or it is blocked"
    if isinstance(cause, TimeoutError):
        return "GitHub did not answer in time"
    if isinstance(cause, OSError):
        return "no connection to GitHub, maybe a firewall: %s" % (cause.strerror or cause)
    return "%s: %s" % (type(e).__name__, cause)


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


def parse_version(text: str) -> tuple[int, ...] | None:
    """"fisch-macro-v1.2.3" or "1.2.3" -> (1, 2, 3); None if it isn't a version."""
    text = text.strip()
    if text.startswith(TAG_PREFIX):
        text = text[len(TAG_PREFIX):]
    parts = text.split(".")
    if not 1 <= len(parts) <= 4 or not all(p.isdigit() for p in parts):
        return None
    nums = tuple(int(p) for p in parts)
    return nums + (0,) * (3 - len(nums))           # "1.2" == "1.2.0"


def latest_release(timeout: float = 5) -> dict | None:
    """The newest published FischMacro.exe release: {"version", "tag", "url", "size"}."""
    data = json.loads(_get("https://api.github.com/repos/%s/%s/releases?per_page=100"
                           % (OWNER, REPO), timeout))
    best = None
    for rel in data if isinstance(data, list) else []:
        if not isinstance(rel, dict) or rel.get("draft") or rel.get("prerelease"):
            continue
        tag = str(rel.get("tag_name") or "")
        ver = parse_version(tag) if tag.startswith(TAG_PREFIX) else None
        asset = next((a for a in rel.get("assets") or []
                      if isinstance(a, dict) and a.get("name") == EXE_ASSET
                      and a.get("browser_download_url")), None)
        if ver is None or asset is None:
            continue
        if best is None or ver > best["version"]:
            best = {"version": ver, "tag": tag, "url": asset["browser_download_url"],
                    "size": asset.get("size")}
    return best


def _vstr(ver: tuple[int, ...]) -> str:
    return "v" + ".".join(str(n) for n in ver)


def _check_release(timeout: float) -> dict:
    try:
        rel = latest_release(timeout)
    except Exception as e:  # noqa: BLE001 - offline, rate-limited...
        return {"status": "offline",
                "message": "Couldn't check for updates (%s)." % _why(e)}
    mine = parse_version(VERSION) or (0, 0, 0)
    if rel is None:
        return {"status": "current", "message": "No releases yet (this is v%s)." % VERSION}
    if rel["version"] <= mine:
        return {"status": "current", "message": "Up to date (v%s)." % VERSION}
    return {"status": "available", "version": _vstr(rel["version"]), "url": rel["url"],
            "size": rel["size"], "message": "Update available: %s" % _vstr(rel["version"])}


def check(timeout: float = 5) -> dict:
    """What an update would do, without doing it."""
    if paths.FROZEN:
        return _check_release(timeout)
    if is_git_checkout():
        return {"status": "git", "message": "This folder is a git clone: update it with 'git pull'."}
    try:
        sha, msg = latest_version(timeout)
    except Exception as e:  # noqa: BLE001 - offline, rate-limited, branch missing...
        return {"status": "offline",
                "message": "Couldn't check for updates (%s)." % _why(e)}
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


# ----- FischMacro.exe -----------------------------------------------------------------------
def pending_path() -> str:
    """Where a downloaded, not yet swapped-in FischMacro.exe waits."""
    return os.path.join(str(paths.APP_DIR), PENDING_NAME)


def pending_update() -> bool:
    return os.path.isfile(pending_path())


def _download(url: str, dest: str, timeout: float) -> None:
    """Save url to dest (GitHub sends release files via a redirect, which urllib follows)."""
    accept = "application/octet-stream"
    req = urllib.request.Request(url, headers={"User-Agent": "fisch-macro-updater",
                                               "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
    except urllib.error.HTTPError:
        raise
    except (OSError, ssl.SSLError) as e:
        # Give up when nearly nothing has come for a while, however long the whole takes.
        if _curl(url, accept, ["--speed-limit", "1000", "--speed-time", str(int(timeout)),
                               "--output", dest]) is None:
            raise e


def apply_release(url: str, size: int | None = None, timeout: float = 60) -> list[str]:
    """Download a FischMacro.exe release next to the running one, as FischMacro.exe.new."""
    dest = pending_path()
    part = dest + ".part"
    try:
        _download(url, part, timeout)
        got = os.path.getsize(part)
        with open(part, "rb") as f:
            head = f.read(2)
        if head != b"MZ" or got <= MIN_EXE_BYTES:
            raise RuntimeError("the download isn't a FischMacro.exe; nothing changed")
        if size and got != size:
            raise RuntimeError("the download was cut off (%d of %d bytes); nothing changed"
                               % (got, size))
        os.replace(part, dest)
    finally:
        if os.path.exists(part):
            try:
                os.remove(part)
            except OSError:
                pass
    return [EXE_ASSET]


# Runs after the app has closed (FischMacro.exe can't be replaced while it runs). Arguments:
# new file, exe, exe's image name, relaunch (1/0), then the PIDs to wait for. The paths come in
# as arguments, not written into the script, so any characters in them survive.
SWAP_SCRIPT = r"""@echo off
setlocal
set "NEW=%~1"
set "EXE=%~2"
set "IMAGE=%~3"
set "RELAUNCH=%~4"
set "PIDS=%~5 %~6"
rem Full paths: another find.exe/timeout.exe (Git's, say) may come first on PATH.
set "SYS=%SystemRoot%\System32"
set /a TRIES=0
:wait
set /a TRIES+=1
if %TRIES% gtr 60 goto swap
set BUSY=
for %%P in (%PIDS%) do (
  "%SYS%\tasklist.exe" /NH /FI "PID eq %%P" /FI "IMAGENAME eq %IMAGE%" 2>nul | "%SYS%\find.exe" "%%P" >nul && set BUSY=1
)
if not defined BUSY goto swap
call :sleep
goto wait
:swap
set /a TRIES=0
:move
move /y "%NEW%" "%EXE%" >nul 2>&1 && goto moved
set /a TRIES+=1
if %TRIES% geq 15 goto done
call :sleep
goto move
:moved
if "%RELAUNCH%"=="1" start "" "%EXE%"
:done
(goto) 2>nul & del "%~f0"
:sleep
"%SYS%\timeout.exe" /t 1 /nobreak >nul 2>&1 || "%SYS%\PING.EXE" -n 2 127.0.0.1 >nul
exit /b
"""


def _child_env() -> dict:
    """The environment for the swap script and the new .exe: without the running .exe's
    PyInstaller variables, or the new one would try to use this one's (deleted) temp folder."""
    env = dict(os.environ)
    meipass = getattr(sys, "_MEIPASS", None)
    for key in list(env):
        if key.upper().startswith("_PYI_") or key.upper() == "_MEIPASS2":
            del env[key]
        elif meipass and key.upper() in ("TCL_LIBRARY", "TK_LIBRARY", "TKPATH") \
                and env[key].startswith(meipass):
            del env[key]
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def _write_swap_script() -> str:
    fd, script = tempfile.mkstemp(prefix="fisch_update_", suffix=".cmd")
    with os.fdopen(fd, "w", encoding="ascii", newline="\r\n") as f:
        f.write(SWAP_SCRIPT)
    return script


def _launch_swap(script: str, new: str, exe: str, image: str, relaunch: bool,
                 pids: list[int], cwd: str) -> subprocess.Popen:
    """Start the script detached and windowless; it outlives this process."""
    args = " ".join('"%s"' % a for a in (script, new, exe, image, "1" if relaunch else "0",
                                         *(str(p) for p in pids)))
    # /s: cmd strips just the outer quotes, so every quoted argument stays as it is.
    cmdline = '"%s" /d /s /c "%s"' % (os.environ.get("ComSpec", "cmd.exe"), args)
    # CREATE_NO_WINDOW gives cmd a hidden console that tasklist/find/move share (with
    # DETACHED_PROCESS each of them would pop up its own window). Breaking away from a job
    # object keeps the script alive if whatever started us kills its job on exit.
    flags = (getattr(subprocess, "CREATE_NO_WINDOW", 0)
             | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    kw = dict(cwd=cwd, env=_child_env(), close_fds=True, stdin=subprocess.DEVNULL,
              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        return subprocess.Popen(cmdline, creationflags=flags
                                | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0), **kw)
    except OSError:                          # in a job that doesn't allow breaking away
        return subprocess.Popen(cmdline, creationflags=flags, **kw)


def swap_on_exit(relaunch: bool) -> bool:
    """FischMacro.exe only: once this app has exited, replace it with the downloaded
    FischMacro.exe.new, and if relaunch, open the new one. Call it right before closing.
    Returns whether the swap was scheduled."""
    if not paths.FROZEN or not pending_update():
        return False
    exe = os.path.abspath(sys.executable)
    # A one-file .exe runs as two processes (a small unpacker, which holds the .exe open, and
    # Python): wait for both. The parent only counts if it is the same .exe (IMAGENAME filter).
    pids = [os.getpid(), os.getppid()]
    _launch_swap(_write_swap_script(), pending_path(), exe, os.path.basename(exe), relaunch,
                 pids, cwd=os.path.dirname(exe))
    return True


def update(timeout: float = 5) -> dict:
    """Check, and apply if there's something new."""
    info = check(timeout)
    if info["status"] != "available":
        return info
    if paths.FROZEN:
        try:
            changed = apply_release(info["url"], info.get("size"))
        except Exception as e:  # noqa: BLE001
            return {"status": "failed", "message": "Update failed: %s" % e}
        return {"status": "updated", "version": info["version"], "changed": changed,
                "restart_required": True,
                "message": "Downloaded the new version (%s)." % info["version"]}
    try:
        changed = apply(info["sha"])
    except Exception as e:  # noqa: BLE001
        return {"status": "failed", "message": "Update failed: %s" % e}
    return {"status": "updated", "sha": info["sha"], "changed": changed,
            "message": "Updated to %s: %s" % (info["sha"][:7],
                                              ", ".join(changed) or "no file changes")}


if __name__ == "__main__":
    print((check() if "--check" in sys.argv else update())["message"])
