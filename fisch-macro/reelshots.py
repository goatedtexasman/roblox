"""Pictures of reels that went wrong, so it can be seen afterwards what the macro was reading.

A reel where the fish was almost never inside the bar usually means the fish got away, and that
resets the game's catch streak. The log alone can't say why it happened, so for such a reel the
macro saves, in the bad_reels folder next to macro.log:

    <time>_strip.png   what the macro read during the reel (the strip and the track's end
                       markers), one row every REEL_SHOT_EVERY_S seconds, top to bottom
    <time>_screen.jpg  the whole Roblox window, half size, taken early in that reel

Only the newest KEEP_REELS reels are kept.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np

BAD_REEL_PCT = 20.0         # fish in the bar less than this % of the reel's frames: a bad reel
BAD_REEL_MIN_FRAMES = 60    # ... over at least this many frames (not a reel that ended at once)
SCREEN_AFTER_FRAMES = 120   # take the window picture once this many frames read this badly
REEL_SHOT_EVERY_S = 0.2
MAX_ROWS = 60               # 12 s of rows; a longer reel keeps its first MAX_ROWS
KEEP_REELS = 20
KEEP_STALLS = 10
GAP_PX = 3                  # white line between rows


def is_bad(pct: float, frames: int) -> bool:
    return frames >= BAD_REEL_MIN_FRAMES and pct < BAD_REEL_PCT


class ReelRecorder:
    def __init__(self, every_s: float = REEL_SHOT_EVERY_S, max_rows: int = MAX_ROWS) -> None:
        self.every_s = every_s
        self.max_rows = max_rows
        self.reset()

    def reset(self) -> None:
        self.rows: list[np.ndarray] = []
        self.screen: np.ndarray | None = None
        self._last_t: float | None = None

    def add(self, t: float, img: np.ndarray | None) -> None:
        """Keep img (a capture made for this frame, not reused later) every every_s seconds."""
        if img is None or len(self.rows) >= self.max_rows:
            return
        if self._last_t is not None and t - self._last_t < self.every_s:
            return
        self._last_t = t
        self.rows.append(img)

    def wants_screen(self, frames: int, in_bar: int) -> bool:
        return (self.screen is None and frames >= SCREEN_AFTER_FRAMES
                and 100.0 * in_bar / frames < BAD_REEL_PCT)

    def save(self, folder: Path, stamp: str | None = None) -> list[Path]:
        """Write the pictures; returns the files written. Never raises: a picture that can't be
        made must not stop the macro."""
        stamp = stamp or time.strftime("%Y%m%d-%H%M%S")
        written: list[Path] = []
        try:
            # OpenCV, not PIL: FischMacro.exe leaves PIL out (build_exe.ps1).
            import cv2
            folder.mkdir(parents=True, exist_ok=True)
            if self.rows:
                w = max(r.shape[1] for r in self.rows)
                parts = []
                for r in self.rows:
                    if r.shape[1] < w:
                        r = np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0)))
                    parts += [r, np.full((GAP_PX, w, 3), 255, np.uint8)]
                p = folder / (stamp + "_strip.png")
                _write(cv2, p, np.concatenate(parts), ".png", [])
                written.append(p)
            if self.screen is not None:
                p = folder / (stamp + "_screen.jpg")
                h, w = self.screen.shape[:2]
                small = cv2.resize(self.screen, (max(1, w // 2), max(1, h // 2)),
                                   interpolation=cv2.INTER_AREA)
                _write(cv2, p, small, ".jpg", [cv2.IMWRITE_JPEG_QUALITY, 85])
                written.append(p)
            prune(folder, KEEP_REELS)
        except Exception:  # noqa: BLE001 - disk full, no OpenCV, odd frame...
            pass
        return written


def save_stall(folder: Path, screen: np.ndarray, stamp: str | None = None) -> Path | None:
    """Keep a full-size picture of the window from when the macro paused after casts that caught
    nothing; only the newest KEEP_STALLS are kept. None if it couldn't be written."""
    try:
        import cv2
        folder.mkdir(parents=True, exist_ok=True)
        p = folder / ((stamp or time.strftime("%Y%m%d-%H%M%S")) + ".png")
        _write(cv2, p, screen, ".png", [])
        for old in sorted(folder.glob("*.png"))[:-KEEP_STALLS]:
            old.unlink()
        return p
    except Exception:  # noqa: BLE001 - disk full, no OpenCV, odd frame...
        return None


def _write(cv2, path: Path, rgb: np.ndarray, ext: str, params: list) -> None:
    # imencode + write_bytes: cv2.imwrite can't open paths with non-ASCII characters.
    ok, buf = cv2.imencode(ext, np.ascontiguousarray(rgb[:, :, ::-1]), params)
    if not ok:
        raise OSError("could not encode " + path.name)
    path.write_bytes(buf.tobytes())


def prune(folder: Path, keep: int) -> None:
    """Delete all but the newest `keep` reels' pictures (files are named by time)."""
    stamps = sorted({p.name.split("_")[0] for p in folder.glob("*_strip.png")}
                    | {p.name.split("_")[0] for p in folder.glob("*_screen.jpg")})
    for old in stamps[:-keep] if keep > 0 else stamps:
        for p in folder.glob(old + "_*"):
            try:
                p.unlink()
            except OSError:
                pass
