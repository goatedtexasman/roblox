"""Where the macro's own files live.

Run from source, that's this folder. Run as FischMacro.exe (built with PyInstaller), the program
files are unpacked to a temporary folder on every start, so settings (config.json) and the log
(macro.log) go next to the .exe instead, where they survive.
"""
from __future__ import annotations

import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
if FROZEN:
    APP_DIR = Path(sys.executable).resolve().parent      # the folder holding FischMacro.exe
else:
    APP_DIR = Path(__file__).resolve().parent            # the fisch-macro source folder

DATA_DIR = APP_DIR
CONFIG_PATH = DATA_DIR / "config.json"
LOG_FILE = DATA_DIR / "macro.log"
