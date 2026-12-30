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

from paths import CONFIG_PATH  # noqa: E402  (next to FischMacro.exe when built as an .exe)


@dataclass
class Config:
    # --- hotkeys (names understood by winput: "f1".."f12", letters, digits) ---
    toggle_key: str = "f6"          # start / pause fishing
    quit_key: str = "f8"            # emergency stop: release mouse and exit

    # --- casting ---
    cast_hold_s: float = 0.95       # how long to hold left mouse to cast
    after_cast_delay_s: float = 0.6 # wait after releasing before looking for shakes

    rod_key: str = "1"              # the rod's hotbar key, pressed if it isn't held ("" = never)
    max_empty_casts: int = 10       # pause after this many casts in a row with no reel (0 = never)

    # --- the nuke ---
    nuke_minigame: bool = True      # balance a caught nuke with Q and E, then turn the camera back

    # --- shaking ---
    # "click": find the SHAKE buttons on screen (shake.py) and click them (default).
    # "navigation": toggle Roblox UI navigation with nav_key and press Enter repeatedly.
    shake_mode: str = "click"
    nav_key: str = "\\"             # Roblox "UI Navigation Toggle" key (must match in-game)
    shake_interval_s: float = 0.08  # time between Enter presses / click attempts
    shake_click_cooldown_s: float = 0.5   # don't click the same spot twice within this time
    shake_timeout_s: float = 25.0   # give up and recast if no reel shows up
    shake_region: list[int] | None = None   # optional: only look for buttons in this area
    # For instant-catching rods: don't look for SHAKE at all, watch for the reel right after casting.
    skip_shake: bool = False
    instant_timeout_s: float = 8.0 # ... and recast after this long with no reel (it comes in ~3 s)
    # (shake_color / shake_tol / shake_min_pixels are only used by the old calibrate.py flow)
    shake_color: list[int] = field(default_factory=lambda: [255, 255, 255])
    shake_tol: int = 18
    shake_min_pixels: int = 40

    # --- reeling ---
    # The Lullaby rod: only click its metronome (lullaby.py); the bar and fish are left alone.
    lullaby: bool = False
    # Lullaby "stalling", for enchants that lower Control: hit the metronome and keep the fish on
    # the line without catching it. The bar stays off the fish until the catch bar falls below
    # stall_start, then covers it until the catch bar is up to stall_stop (both 0..1).
    lullaby_stall: bool = False
    stall_start: float = 0.25
    stall_stop: float = 0.50
    # auto_detect finds the reel bar and its colours on screen at the start of every reel
    # (autodetect.py), so no calibration is needed. Set False to use the values below as
    # saved by calibrate.py instead.
    auto_detect: bool = True
    reel_region: list[int] | None = None    # thin strip covering the reel bar
    # [lx0, lx1, rx0, rx1, y0, y1] client-relative inclusive boxes of the left and right track
    # end markers, set by auto-detect; None = unknown
    reel_markers: list[int] | None = None
    # Which reel UI reel_region is on, set by auto-detect: "" the usual one, else a rod's
    # own UI: "aria" (Pinion's Aria), "halibut" (Halibut Harpoon),
    # "blackfairy" (Black Fairy). See main.STYLE_READERS.
    reel_style: str = ""
    fish_color: list[int] = field(default_factory=lambda: [67, 75, 91])
    fish_tol: int = 18
    # How the player bar is recognised (bar_mode):
    #   "bright" (default): any bright shape on the dark track (bar_min_bright). Pick this for rods
    #            that recolour or shrink the bar, e.g. Luminescent Oath. Also works for regular rods.
    #   "white":  only the regular white bar (white_min / white_spread). Pick this for regular rods:
    #            fewer false positives from coloured effects and bright ground.
    #   "color":  bar_color / bar_tol, as saved by calibrate.py (manual fallback).
    bar_mode: str = "bright"
    white_min: int = 200            # white mode: every channel at least this ...
    white_spread: int = 30          # ... and channels within this of each other (grey/white)
    bar_min_bright: int = 170       # brightest channel at least this => bar pixel
    track_max_bright: int = 110     # the empty track is darker than this (checked in bright mode)
    bar_color: list[int] = field(default_factory=lambda: [240, 240, 240])
    bar_tol: int = 22
    # The bar turns dark red while the fish is outside it; these colours count as bar in every mode.
    extra_bar_colors: list[list[int]] = field(default_factory=lambda: [[82, 40, 38]])
    # Tight: brown wood and dirt behind the track sit ~12-17 away and must not count once the
    # reel UI has gone. (Renamed from extra_bar_tol so an old saved 16 is ignored.)
    extra_bar_tolerance: int = 8
    min_pixels: int = 3             # per-column hits needed to count a color as present
    reel_lost_frames: int = 20      # consecutive frames with no reel UI => catch finished
    # ... but while the track's end markers are still on screen, wait this long before giving up
    # (ending early would cast again in the middle of a reel).
    reel_lost_ui_s: float = 3.0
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
    webhook_url: str = ""           # Discord webhook the stats go to ("" = off); keep it secret
    log_webhook_url: str = ""       # Discord webhook "Send log" posts to; keep it secret too
    auto_update: bool = True        # the window app checks GitHub for a newer version on opening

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
        return self.auto_detect or self.reel_region is not None
