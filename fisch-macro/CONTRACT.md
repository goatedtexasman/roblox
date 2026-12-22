# Module contract (for the people/agents building each file)

Python 3.13, Windows only. Allowed third-party deps: `mss`, `numpy`, `pillow`. Nothing else
(no pyautogui, no keyboard, no opencv). Use `ctypes` for Win32. Settings come from
`config.Config` (see config.py) — never hard-code tunables that exist there.

Coordinate rule: regions in the config are `[x, y, w, h]` relative to the Roblox window's
client area. `winput.client_rect(hwnd)` gives that client area's absolute screen position, so
the absolute screen rect of a region is `(cl + x, ct + y, w, h)`.

Images are numpy `uint8` arrays shaped `(h, w, 3)` in **RGB** order.

## winput.py — Win32 input, window, hotkeys
```python
def init_dpi() -> None                       # SetProcessDpiAwareness(2) w/ fallbacks; call once at startup
def find_roblox_window() -> int | None        # hwnd of the visible Roblox player window (title "Roblox", class may vary)
def client_rect(hwnd: int) -> tuple[int, int, int, int]   # (left, top, width, height) in screen px
def is_foreground(hwnd: int) -> bool
def focus(hwnd: int) -> None                  # best-effort bring to front
def move_to(x: int, y: int) -> None           # absolute screen px, via SendInput (MOUSEEVENTF_ABSOLUTE|VIRTUALDESK)
def mouse_down() -> None                      # left button
def mouse_up() -> None
def click(x: int | None = None, y: int | None = None, hold_s: float = 0.03) -> None
def key_down(name: str) -> None               # SendInput with KEYEVENTF_SCANCODE (Roblox reads scancodes)
def key_up(name: str) -> None
def press_key(name: str, hold_s: float = 0.03) -> None
# key names: "enter", "space", "esc", "tab", "backspace", "\\", "#" is NOT a key (shift+3) -> support
# "shift", "ctrl", "alt", "a".."z", "0".."9", "f1".."f12", "`", "[", "]", ";", "'", ",", ".", "/", "-", "="
def is_key_down(name: str) -> bool            # GetAsyncKeyState
class HotkeyWatcher:
    def __init__(self, bindings: dict[str, Callable[[], None]], poll_s: float = 0.02): ...
    def start(self) -> None                   # daemon thread; calls callback once per press (edge-triggered)
    def stop(self) -> None
```

## vision.py — capture + detection
```python
class Grabber:                                # wraps mss; safe to create one per thread
    def grab(self, rect: tuple[int, int, int, int]) -> np.ndarray   # absolute (left, top, w, h) -> RGB
def color_mask(img: np.ndarray, rgb: Sequence[int], tol: int) -> np.ndarray  # bool (h, w); max |channel diff| <= tol
@dataclass
class ReelState:
    width: int                                # region width in px
    fish_x: float | None                      # px from region left
    bar_left: float | None
    bar_right: float | None
    @property
    def bar_center(self) -> float | None
def analyze_reel(img: np.ndarray, cfg: Config) -> ReelState | None
    # img is the reel_region capture. Returns None when the reel UI is not on screen
    # (neither fish nor bar present). Column-wise: a column "has" a color if >= cfg.min_pixels
    # rows match. fish_x = mean of fish columns (or of the largest contiguous run); bar = min/max of
    # the largest contiguous run of bar columns, allowing small gaps (the fish icon sits on top of the bar
    # and hides some of it). Must handle the fish overlapping the bar.
def find_color_blob(img: np.ndarray, rgb, tol: int, min_pixels: int) -> tuple[int, int] | None
    # centroid (x, y) of matching pixels, None if fewer than min_pixels. Used for shake click mode.
```

## reel.py — hold/release controller (pure logic, no I/O)
```python
class ReelController:
    def __init__(self, cfg: Config): ...
    def reset(self) -> None                   # call at the start of each reel
    def update(self, state: ReelState, t: float) -> bool   # t = time.perf_counter(); True = hold mouse
```
Game physics to assume: holding the mouse accelerates the player bar to the right, releasing
lets it accelerate to the left; the bar stops at the edges. The fish moves on its own, sometimes
jerkily. Goal: keep `bar_center` on `fish_x`. Normalise by `state.width`, estimate velocities with
smoothing, use cfg.kp / kd / fish_lead_s / deadzone / edge_margin. Missing values (None) → reuse last
known. Must be cheap (called ~90×/s).

## calibrate.py — one-time setup GUI (tkinter + pillow)
Run `python calibrate.py`. Finds the Roblox window, counts down so the user can start a reel,
screenshots the client area, shows it, and walks the user through: drag the reel strip region,
click the fish color, click the player-bar color, optionally drag the shake region and click the
shake-button color. Saves into config.json via `Config.load()` / `cfg.save()` (keep other fields).
`python calibrate.py --test` runs live detection for 15 s and prints ReelState values.

## main.py — state machine (written by the lead)
IDLE ⇄ (toggle) → CAST → SHAKE → REEL → COOLDOWN → CAST …; quit key always releases the mouse.
