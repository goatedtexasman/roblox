# T.W.E.R.K.A: Fisch auto-fishing macro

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
1. **Recommended: Settings → "Allow Shake Button Misclicking": On.** By default, a click anywhere
   except a shake button cancels the cast. With this on, a rare wrong click costs nothing.
2. Play in a window you won't resize mid-session.
3. Equip your rod and stand somewhere you can fish.

## No calibration needed

Everything is found on screen automatically:

- **Shake buttons:** the macro looks for the round "SHAKE" button (dark circle, thin white ring,
  white text) anywhere in the window and clicks it, then the next one, and so on. Faded rings
  left behind after a click are ignored, and the same spot isn't clicked twice in a row.
- **Lullaby stalling:** for Lullaby with enchants that lower Control (such as Doomed or
  Fractured with Tryhard), tick **Lullaby stalling**. The macro hits the metronome, keeps the bar
  off the fish so the reel goes on, and reels only from a catch bar of 25% up to 50%. It can't stop a
  catch that happens by itself. No need to tick **Lullaby rod** too.
- **Lullaby rod:** tick **Lullaby rod: only hit the metronome**. The macro then clicks the
  metronome in time and leaves the bar and the fish alone. Untick it for every other rod.
  The pink star skin works too, but **Lullaby stalling** doesn't with it yet (it only hits the
  metronome).
- **Nukes:** when the "Balance The Nuke!" gauge comes up, the macro holds Q or E to keep the
  needle upright. Afterwards, if the view has turned, it drags the camera with the right button
  until it looks as it did before, then casts again. Not yet tried on a real nuke. Set
  `"nuke_minigame": false` in `config.json` to leave nukes alone.
- **Instant-catch rods:** if your rod starts reeling straight after the cast, tick
  **Instant-catch rod: don't look for shake**. The macro then clicks no shake buttons and
  watches for the reel as soon as it has cast. If none shows within 8 seconds, it casts again.
- **Reel bar:** when the reel starts, it finds the two small markers at the ends of the track and
  waits for the bar to stop sliding in. Then it watches a thin strip across the bar. The bar
  counts as "any bright shape on the dark track", so rods that recolor or shrink the bar work
  too. For regular rods you can make it stricter with "White only" (see [Rods](#rods)).

To check reel detection yourself, get into a reel and run `python autodetect.py`. It saves
`autodetect_result.png` with the watched strip outlined. For a screenshot of shake buttons, run
`python shake.py --image shot.png`.

**Fallbacks** in `config.json`:
- `"shake_mode": "navigation"` presses the UI-navigation key (`nav_key`, default `\`) and Enter
  instead of clicking. UI Navigation must be on in Roblox settings. Enter is only pressed while a
  shake button is on screen (if the macro has never seen one, it presses anyway after 3 seconds).
- `"auto_detect": false` uses a manually calibrated region instead (`python calibrate.py`).

## Run

### Open the app (no terminal)

Double-click **`Fisch Macro.pyw`**. A window opens.

For a Desktop shortcut, right-click `make_shortcut.ps1` → **Run with PowerShell** once. It adds
a "T.W.E.R.K.A" shortcut to your Desktop.

The window has a picture background. Each second it is open there is a 1 in 1,000 chance of a rare
second picture and the name GRAPE GOD, which stay until you close the app.

Status, Start / Stop and the stats stay at the top. Under them are four tabs: **Log** (the log
and **Send log**), **Fishing** (shake, rod and timing settings), **Discord** (your webhook) and
**Options** (detailed log, keep on top, updates). Outside the Log tab, the newest log line shows
at the bottom.

The window shows:
- **Status**: stopped, waiting for Roblox, casting, shaking, reeling.
- **Start / Stop** buttons. Start switches to Roblox for you.
- **Stats**: casts, catches, fish that got away, shakes, no bites and run time. A reel where
  the fish was in your bar less than 20% of the time counts as **Got away** (that also
  restarts the game's catch streak), every other reel as a catch. For each one that got away,
  pictures of what the macro saw go in the `bad_reels` folder next to `macro.log` (the newest
  20 are kept): send those if something keeps going wrong.
- **Casts that catch nothing**: if the hotbar shows nothing equipped, the macro presses **1** (the
  rod's slot) and checks that it worked. After 10 casts in a row with no reel it pauses and saves
  a screenshot in the `stalls` folder next to `macro.log`.
- **Settings**: shake mode, instant-catch rod, reel bar ("White only" or "Any colour", see [Rods](#rods)), cast
  hold, pause after catch, detailed log, keep window on top.
  Changes are saved to `config.json`.
- **Discord webhook** (optional): posts the stats above to a Discord channel. In Discord, open the
  channel's settings → Integrations → Webhooks → New Webhook → **Copy Webhook URL**, and paste it
  in. Starting the macro posts one message, which is then updated after every fish (caught or got away) and when
  you stop.
  **Send stats now** tries it out. Keep the address to yourself: anyone who has it can post to your
  channel. It is saved in `config.json`, so don't share that file.
- **Send log**: for reporting a problem. It posts the log to the developer's Discord channel. In
  `FischMacro.exe` there is nothing to set up; from source, paste a webhook address into **Log
  webhook** first (it is separate from the stats one). A click sends the
  newest 200 KB of `macro.log` as a file, with the macro's version, the Windows version and your settings.
  Nothing is sent without a click, and never any pictures. Webhook addresses and the Windows user
  name in folder paths are taken out first.
- **Log**: what the macro is doing. It is also written to `macro.log`.

F6 and F8 still work while the window is open. F8 stops the macro; close the window to quit.

If the window doesn't open, look in `macro.log`: startup problems are written there. A missing
package also shows a message with the exact `pip install` command to run.

The app uses Python 3.13, because that's where the packages are installed (see the first line
of `Fisch Macro.pyw`). If you install the packages under another version, change that line, and
run `make_shortcut.ps1 -PythonVersion 3.x` again.

### Or run it in a terminal

```powershell
python main.py
```
- **F6**: start / pause
- **F8**: emergency stop (releases the mouse, exits)
- `python main.py --debug` prints what it sees while reeling and where it clicks shakes.

The macro pauses by itself when Roblox isn't the active window.

## Share with a friend (FischMacro.exe)

`FischMacro.exe` is the whole app in one file. Your friend doesn't need Python or any other file.

**What your friend does:**
1. Download `FischMacro.exe` (from the GitHub release, or however you send it). On the release
   page it is under **Assets**. Don't download **Source code (zip)**: that is the code, not the
   program.
2. Put it in its own folder, for example `Documents\Fisch Macro`. Its settings (`config.json`)
   and log (`macro.log`) are created next to it.
3. Double-click it. It takes a few seconds to open the first time.
   - Windows may show **"Windows protected your PC"**, because the file isn't signed. Click
     **More info** → **Run anyway**. Some antivirus programs also flag one-file apps like this;
     allow it if you trust where it came from.
4. In Roblox, equip a rod, then press **F6** (or Start). **F8** stops.

Ban risk: automation can break Roblox's or the game's rules; consider an alt account.

**Building it (you):** once, `py -3.13 -m pip install --user pyinstaller -r requirements.txt`.
Then in this folder:

```powershell
./build_exe.ps1
```

For a **Send log** button that needs no setup, first make a webhook in a Discord channel used only
for logs, and save its address as `log_webhook.txt` in this folder. The build packs it into the
.exe. Git ignores the file: never commit it, as this repository is public. Someone determined can
still dig the address out of the .exe and post to that channel or delete the webhook. If that
happens, make a new webhook and release a new version.

It makes `dist\FischMacro.exe` (about 53 MB) and prints the size. `build\` and `dist\` are not
committed.

**Publishing a release** (this is what the .exe's auto update looks for):
1. Bump `VERSION` in `version.py` (for example `1.0.0` → `1.0.1`).
2. Run `./build_exe.ps1`.
3. On GitHub: **Releases** → **Draft a new release** → tag `fisch-macro-v<version>` (for example
   `fisch-macro-v1.0.1`) → attach `dist\FischMacro.exe` → **Publish release**.

**Without your PC:** `.github/workflows/fisch-macro-build.yml` tests and builds the .exe on
GitHub when `fisch-macro/` is pushed to a `claude/` branch, taking the log webhook from the latest
release. Put the notes in `release_notes.md` and `[release-draft]` in the commit message to get a
draft release with the .exe attached, then publish it.

## Updates
When the app opens it checks GitHub (the `fisch-macro` folder of the `goatedtexasman/roblox`
repository, branch `feature/fisch-macro`) for a newer version, downloads it and offers to
restart. Your settings (`config.json`) and log are kept. Turn it off with **Update
automatically when it opens**, or check any time with **Check for updates**. From a terminal:
`python fisch_update.py` (update now) or `python fisch_update.py --check`.

A folder that is part of a git clone is never overwritten: update it with `git pull`.

**FischMacro.exe** updates from GitHub *releases* instead: it looks for the newest release tagged
`fisch-macro-v<version>` with a `FischMacro.exe` attached, downloads it next to itself as
`FischMacro.exe.new`, and swaps it in when the app closes (or right away if you pick Restart).

## Rods

**Which "Reel bar" setting?** For regular rods pick **White only**: it is stricter and ignores
coloured effects and bright ground. For rods that recolour the bar (Luminescent Oath, Ruinous
Oath) pick **Any colour**. If unsure, leave **Any colour**; it works for both.

For every rod in the game (291), see [RODS.md](RODS.md).

Checked against a real reel with the **Luminescent Oath** and the Fisch wiki:

| Rod / effect | Handled? |
|---|---|
| Normal white bar, any Control (bar width) | yes; very wide (full-track) and very narrow (~1%) bars are handled but not yet tested on a real rod |
| **Luminescent Oath**: bar shrinks to 15% and turns from white to deep blue; navy slash effects | yes, tested on a real recording |
| **Ruinous Oath**: same shrinking bar plus slashes | should work (same mechanics); not tested on a recording |
| Rods with a differently colored bar | yes, as long as the bar is brighter than the dark track |
| **MiguRod**: slashes cut the bar | probably; the cut-off piece disappears and the rest is tracked |
| **Tranquility Rod**: replaces the reel with a 4-lane rhythm game | **no**, use another rod |

When the fish line is hidden for a moment (for example behind a slash), the controller keeps
using its last known position.

## Tuning (`config.json`)

| Setting | What it does |
|---|---|
| `cast_hold_s` | how long to hold the mouse when casting |
| `shake_mode` | `"click"` (default) or `"navigation"` |
| `skip_shake` | `true` for instant-catch rods: don't look for shake, only for the reel (default `false`) |
| `instant_timeout_s` | with `skip_shake`: cast again if no reel shows within this many seconds (default 8) |
| `rod_key` | the rod's hotbar key, pressed when the rod isn't equipped (default `"1"`, `""` = never) |
| `max_empty_casts` | pause after this many casts in a row with no reel (default 10, `0` = never) |
| `bar_mode` | how the bar is found: `"bright"` (default, any colour), `"white"` (regular white bar only) or `"color"` (`bar_color` from `calibrate.py`) |
| `bar_min_bright` | bright mode: a pixel at least this bright on any channel is part of the bar (default 170) |
| `white_min` | white mode: every channel must be at least this (default 200) |
| `white_spread` | white mode: channels must be within this of each other, so only white/grey counts (default 30) |
| `track_max_bright` | the empty track is darker than this (default 110); used to tell when the reel UI is gone |
| `kp`, `kd`, `fish_lead_s` | reel controller: raise `kd` if the bar overshoots the fish, lower it if the bar is too slow to catch up |
| `post_catch_delay_s` | pause after each catch |

`python sim_reel.py` runs the reel controller against a simulated minigame, to compare settings
offline.

## Files
`Fisch Macro.pyw` opens the app · `gui.py` the window · `make_shortcut.ps1` Desktop shortcut ·
`main.py` loop and hotkeys · `shake.py` finds shake buttons · `autodetect.py` finds the reel bar ·
`vision.py` tracks fish and bar · `reelshots.py` pictures of reels that went wrong · `rod.py` checks the hotbar · `nuke.py` plays the nuke minigame · `camera.py` turns the view back · `webhook.py` stats to Discord · `logsend.py` the Send log button · `reel.py` hold/release controller · `winput.py` Win32
input/window · `calibrate.py` manual setup (fallback) · `config.py` settings · `fisch_update.py` auto update ·
`paths.py` where settings and log go · `version.py` version number · `build_exe.ps1` builds
`FischMacro.exe` · `assets/fisch.ico` its icon (`assets/make_icon.py` draws it).
