# Fisch auto-fishing macro

A Windows-only macro for the Roblox game Fisch. It reads the screen and sends normal mouse and
keyboard input. It doesn't inject anything into Roblox or read its memory.

> **Ban risk:** automation can break Roblox's or the game's rules. No macro removes that risk.
> Consider an alt account.

## Setup (once)

```powershell
cd fisch-macro
pip install -r requirements.txt
```

In Roblox / Fisch:
1. **Settings → UI Navigation Toggle: On**, and note its key (default `\`). If it's a different key,
   set `"nav_key"` in `config.json` to match.
2. Play in a window you won't resize; keep Windows display scaling the same after calibrating.
3. Equip your rod and stand somewhere you can fish.

## Calibrate (once, and again after changing rods/resolution)

```powershell
python calibrate.py
```
Switch to Roblox, cast, and be **in the reel minigame** when the countdown ends. Then in the window
that opens:
1. Drag a thin strip across the whole reel bar (through the middle of the bar and the fish).
2. Click the fish icon.
3. Click your white player bar.
4. (Optional) the shake area and a shake button, only needed for `"shake_mode": "click"`.

Check the result live while reeling:
```powershell
python calibrate.py --test
```

## Run

```powershell
python main.py
```
- **F6**: start / pause
- **F8**: emergency stop (releases the mouse, exits)
- `python main.py --debug` prints what it sees while reeling.

The macro pauses by itself when Roblox isn't the active window.

## Tuning (`config.json`)

| Setting | What it does |
|---|---|
| `cast_hold_s` | how long to hold the mouse when casting |
| `shake_mode` | `"navigation"` (UI-nav key + Enter, default) or `"click"` |
| `fish_tol` / `bar_tol` | raise if detection misses the fish/bar, lower if it sees things that aren't there |
| `kp`, `kd`, `fish_lead_s` | reel controller: raise `kd` if the bar overshoots the fish, lower it if the bar is too slow to catch up |
| `post_catch_delay_s` | pause after each catch |

`python sim_reel.py` runs the reel controller against a simulated minigame, to compare settings offline.

## Files
`main.py` loop and hotkeys · `winput.py` Win32 input/window · `vision.py` capture and detection ·
`reel.py` hold/release controller · `calibrate.py` setup GUI · `config.py` settings.
