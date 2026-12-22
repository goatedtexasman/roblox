"""Shared settings for the Fisch macro.

Every module reads its tunables from a `Config` instance. Values are saved to
config.json next to this file; calibrate.py fills in the screen regions and
colors, everything else has a working default.

All regions are [x, y, w, h] in pixels relative to the top-left of the Roblox
window's *client area* (the game image, without the title bar).
All colors are [r, g, b], 0-255.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.json")


@dataclass
class Config:
    # --- hotkeys (names understood by winput: "f1".."f12", letters, digits) ---
    toggle_key: str = "f6"          # start / pause fishing
    quit_key: str = "f8"            # emergency stop: release mouse and exit

    # --- casting ---
    cast_hold_s: float = 0.95       # how long to hold left mouse to cast
    after_cast_delay_s: float = 0.6 # wait after releasing before looking for shakes

    # --- shaking ---
    shake_mode: str = "navigation"  # "navigation" (UI nav key + Enter) or "click"
    nav_key: str = "\\"             # Roblox "UI Navigation Toggle" key (must match in-game)
    shake_interval_s: float = 0.08  # time between Enter presses / click attempts
    shake_timeout_s: float = 25.0   # give up and recast if no reel shows up
    shake_region: list[int] | None = None   # click mode: where shake buttons can appear
    shake_color: list[int] = field(default_factory=lambda: [255, 255, 255])
    shake_tol: int = 18
    shake_min_pixels: int = 40

    # --- reeling (filled in by calibrate.py) ---
    reel_region: list[int] | None = None    # thin strip covering the reel bar
    fish_color: list[int] = field(default_factory=lambda: [67, 75, 91])
    fish_tol: int = 18
    bar_color: list[int] = field(default_factory=lambda: [240, 240, 240])
    bar_tol: int = 22
    min_pixels: int = 3             # per-column hits needed to count a color as present
    reel_lost_frames: int = 20      # consecutive frames with no reel UI => catch finished
    reel_timeout_s: float = 120.0
    reel_fps: int = 90              # target capture/decision rate while reeling

    # --- reel controller tuning (see reel.py) ---
    kp: float = 1.0                 # weight of position error (fraction of region width)
    kd: float = 0.30                # weight of bar velocity (region widths per second)
    fish_lead_s: float = 0.20       # predict fish position this far ahead
    deadzone: float = 0.0           # |signal| below this keeps the previous decision
    edge_margin: float = 0.06       # fish this close to an edge => hard hold / release

    # --- loop ---
    post_catch_delay_s: float = 1.8
    require_focus: bool = True      # pause automatically when Roblox is not the foreground window
    debug: bool = False

    @classmethod
    def load(cls, path: Path = CONFIG_PATH) -> "Config":
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def save(self, path: Path = CONFIG_PATH) -> None:
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    @property
    def calibrated(self) -> bool:
        return self.reel_region is not None
