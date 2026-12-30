"""Win32 input, window and hotkey helpers for the Fisch macro (ctypes only).

Keyboard input is sent as hardware scancodes (KEYEVENTF_SCANCODE) because Roblox
reads scancodes, not virtual-key codes. Mouse moves use absolute coordinates
normalised against the whole virtual desktop, so multi-monitor setups work.

Importing this module only loads user32 and sets up function prototypes; it
sends no input and changes no process state. Call init_dpi() once at startup.
"""
from __future__ import annotations

import ctypes
import threading
import time
import traceback
from ctypes import wintypes
from typing import Callable

__all__ = [
    "init_dpi",
    "find_roblox_window",
    "client_rect",
    "is_foreground",
    "focus",
    "move_to",
    "move_by",
    "mouse_down",
    "mouse_up",
    "click",
    "key_down",
    "key_up",
    "press_key",
    "is_key_down",
    "HotkeyWatcher",
]

user32 = ctypes.WinDLL("user32", use_last_error=True)

# ---------------------------------------------------------------- structures
ULONG_PTR = ctypes.c_size_t

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_ABSOLUTE = 0x8000

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

MAPVK_VK_TO_VSC = 0
MAPVK_VK_TO_VSC_EX = 4

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

SW_RESTORE = 9


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


# ---------------------------------------------------------------- prototypes
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT
user32.MapVirtualKeyW.argtypes = (wintypes.UINT, wintypes.UINT)
user32.MapVirtualKeyW.restype = wintypes.UINT
user32.VkKeyScanW.argtypes = (wintypes.WCHAR,)
user32.VkKeyScanW.restype = ctypes.c_short
user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetSystemMetrics.argtypes = (ctypes.c_int,)
user32.GetSystemMetrics.restype = ctypes.c_int
user32.SetCursorPos.argtypes = (ctypes.c_int, ctypes.c_int)
user32.SetCursorPos.restype = wintypes.BOOL
user32.GetCursorPos.argtypes = (ctypes.POINTER(wintypes.POINT),)
user32.GetCursorPos.restype = wintypes.BOOL
user32.EnumWindows.argtypes = (WNDENUMPROC, wintypes.LPARAM)
user32.EnumWindows.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = (wintypes.HWND,)
user32.IsWindowVisible.restype = wintypes.BOOL
user32.IsWindow.argtypes = (wintypes.HWND,)
user32.IsWindow.restype = wintypes.BOOL
user32.IsIconic.argtypes = (wintypes.HWND,)
user32.IsIconic.restype = wintypes.BOOL
user32.GetWindowTextLengthW.argtypes = (wintypes.HWND,)
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
user32.GetClassNameW.restype = ctypes.c_int
user32.GetClientRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
user32.GetClientRect.restype = wintypes.BOOL
user32.ClientToScreen.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.POINT))
user32.ClientToScreen.restype = wintypes.BOOL
user32.GetForegroundWindow.argtypes = ()
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = (wintypes.HWND,)
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.BringWindowToTop.argtypes = (wintypes.HWND,)
user32.BringWindowToTop.restype = wintypes.BOOL
user32.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
user32.ShowWindow.restype = wintypes.BOOL


def _send(*inputs: INPUT) -> int:
    n = len(inputs)
    if n == 0:
        return 0
    arr = (INPUT * n)(*inputs)
    return user32.SendInput(n, arr, ctypes.sizeof(INPUT))


# ---------------------------------------------------------------- DPI
def init_dpi() -> None:
    """Make the process DPI aware so window/screen coordinates are physical pixels."""
    try:
        # Per-monitor v2 (Windows 10 1703+).
        fn = user32.SetProcessDpiAwarenessContext
        fn.argtypes = (ctypes.c_void_p,)
        fn.restype = wintypes.BOOL
        if fn(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)  # per-monitor
        return
    except Exception:
        pass
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


# ---------------------------------------------------------------- windows
def _window_text(hwnd) -> str:
    n = user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def _class_name(hwnd) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def find_roblox_window() -> int | None:
    """hwnd of the visible Roblox player window, or None. Prefers the largest one."""
    found: list[tuple[int, int, int]] = []  # (not_minimised, area, hwnd)

    def cb(hwnd, _lparam):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            if _window_text(hwnd) != "Roblox" and _class_name(hwnd) != "WINDOWSCLIENT":
                return True
            rc = wintypes.RECT()
            user32.GetClientRect(hwnd, ctypes.byref(rc))
            area = max(0, rc.right - rc.left) * max(0, rc.bottom - rc.top)
            found.append((0 if user32.IsIconic(hwnd) else 1, area, int(hwnd)))
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    if not found:
        return None
    found.sort(reverse=True)
    return found[0][2]


def client_rect(hwnd: int) -> tuple[int, int, int, int]:
    """(left, top, width, height) of the client area in screen px; zeros if hwnd is invalid."""
    if not hwnd or not user32.IsWindow(hwnd):
        return (0, 0, 0, 0)
    rc = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rc)):
        return (0, 0, 0, 0)
    pt = wintypes.POINT(0, 0)
    if not user32.ClientToScreen(hwnd, ctypes.byref(pt)):
        return (0, 0, 0, 0)
    return (pt.x, pt.y, rc.right - rc.left, rc.bottom - rc.top)


def is_foreground(hwnd: int) -> bool:
    fg = user32.GetForegroundWindow()
    return bool(hwnd) and fg is not None and int(fg) == int(hwnd)


def focus(hwnd: int) -> None:
    """Best-effort: restore and bring the window to the foreground."""
    try:
        if not hwnd or not user32.IsWindow(hwnd):
            return
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        if user32.SetForegroundWindow(hwnd) and is_foreground(hwnd):
            return
        # Alt-key trick: a process that just "received input" may steal focus.
        _send(_key_input(VK_MENU, up=False))
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            _send(_key_input(VK_MENU, up=True))
    except Exception:
        pass


# ---------------------------------------------------------------- mouse
def _virtual_screen() -> tuple[int, int, int, int]:
    return (
        user32.GetSystemMetrics(SM_XVIRTUALSCREEN),
        user32.GetSystemMetrics(SM_YVIRTUALSCREEN),
        max(1, user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)),
        max(1, user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)),
    )


def _normalize(x: int, y: int, vs: tuple[int, int, int, int] | None = None) -> tuple[int, int]:
    """Screen px -> 0..65535 virtual-desktop coordinates that land exactly on (x, y).

    Windows maps a normalised value n back to pixel floor(n * size / 65536), so we
    take the ceiling of the inverse.
    """
    vx, vy, vw, vh = vs if vs is not None else _virtual_screen()
    nx = ((x - vx) * 65536 + vw - 1) // vw
    ny = ((y - vy) * 65536 + vh - 1) // vh
    return (min(65535, max(0, nx)), min(65535, max(0, ny)))


def _mouse_input(flags: int, dx: int = 0, dy: int = 0) -> INPUT:
    inp = INPUT(type=INPUT_MOUSE)
    inp.mi = MOUSEINPUT(dx, dy, 0, flags, 0, 0)
    return inp


def _cursor_pos() -> tuple[int, int]:
    pt = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return (pt.x, pt.y)


def move_to(x: int, y: int) -> None:
    """Move the cursor to absolute screen px (x, y)."""
    x, y = int(x), int(y)
    nx, ny = _normalize(x, y)
    _send(_mouse_input(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK, nx, ny))
    cx, cy = _cursor_pos()
    if abs(cx - x) > 1 or abs(cy - y) > 1:
        user32.SetCursorPos(x, y)


def _move_rel(dx: int, dy: int) -> None:
    _send(_mouse_input(MOUSEEVENTF_MOVE, dx, dy))


def move_by(dx: int, dy: int) -> None:
    """Move the mouse by this much (this is what turns the camera with the right button held)."""
    _move_rel(int(dx), int(dy))


def mouse_down() -> None:
    _send(_mouse_input(MOUSEEVENTF_LEFTDOWN))


def mouse_up() -> None:
    _send(_mouse_input(MOUSEEVENTF_LEFTUP))


def right_down() -> None:
    _send(_mouse_input(MOUSEEVENTF_RIGHTDOWN))


def right_up() -> None:
    _send(_mouse_input(MOUSEEVENTF_RIGHTUP))


def click(x: int | None = None, y: int | None = None, hold_s: float = 0.03) -> None:
    """Left click, optionally after moving to (x, y)."""
    if x is not None and y is not None:
        move_to(x, y)
        time.sleep(0.01)
        # Roblox sometimes ignores a click unless it saw the mouse move over it.
        _move_rel(1, 0)
        time.sleep(0.01)
        _move_rel(-1, 0)
        time.sleep(0.01)
    mouse_down()
    try:
        time.sleep(max(0.0, hold_s))
    finally:
        mouse_up()


# ---------------------------------------------------------------- keyboard
VK_BACK = 0x08
VK_TAB = 0x09
VK_RETURN = 0x0D
VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_ESCAPE = 0x1B
VK_SPACE = 0x20

_NAMED_VK: dict[str, int] = {
    "enter": VK_RETURN, "return": VK_RETURN,
    "space": VK_SPACE,
    "esc": VK_ESCAPE, "escape": VK_ESCAPE,
    "tab": VK_TAB,
    "backspace": VK_BACK,
    "shift": VK_SHIFT, "lshift": 0xA0, "rshift": 0xA1,
    "ctrl": VK_CONTROL, "control": VK_CONTROL, "lctrl": 0xA2, "rctrl": 0xA3,
    "alt": VK_MENU, "lalt": 0xA4, "ralt": 0xA5,
    "capslock": 0x14,
    "pageup": 0x21, "pagedown": 0x22, "end": 0x23, "home": 0x24,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "insert": 0x2D, "delete": 0x2E,
}
for _i in range(1, 25):
    _NAMED_VK[f"f{_i}"] = 0x70 + _i - 1

# Keys that need KEYEVENTF_EXTENDEDKEY even if MapVirtualKey doesn't report an E0 prefix.
_EXTENDED_VKS = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0xA3, 0xA5, 0x6F, 0x90}

# US-layout fallback when VkKeyScanW can't map a character: char -> (vk, shift).
_US_OEM: dict[str, tuple[int, bool]] = {
    "`": (0xC0, False), "~": (0xC0, True),
    "-": (0xBD, False), "_": (0xBD, True),
    "=": (0xBB, False), "+": (0xBB, True),
    "[": (0xDB, False), "{": (0xDB, True),
    "]": (0xDD, False), "}": (0xDD, True),
    "\\": (0xDC, False), "|": (0xDC, True),
    ";": (0xBA, False), ":": (0xBA, True),
    "'": (0xDE, False), '"': (0xDE, True),
    ",": (0xBC, False), "<": (0xBC, True),
    ".": (0xBE, False), ">": (0xBE, True),
    "/": (0xBF, False), "?": (0xBF, True),
}
_US_OEM.update({c: (ord(d), True) for c, d in zip(")!@#$%^&*(", "0123456789")})

# Modifier bits returned in VkKeyScanW's high byte.
_MOD_VKS = ((1, VK_SHIFT), (2, VK_CONTROL), (4, VK_MENU))


def _resolve(name: str) -> tuple[int, tuple[int, ...]]:
    """Key name -> (vk, modifier vks that must be held). Raises ValueError if unknown."""
    if not isinstance(name, str) or not name:
        raise ValueError(f"invalid key name: {name!r}")
    if len(name) > 1:
        key = name.strip().lower()
        if key in _NAMED_VK:
            return _NAMED_VK[key], ()
        if len(key) == 1:
            name = key
        else:
            raise ValueError(f"unknown key name: {name!r}")
    ch = name
    if ch.isascii() and ch.isalpha():
        return ord(ch.upper()), ()
    if ch.isascii() and ch.isdigit():
        return ord(ch), ()
    if ch == " ":
        return VK_SPACE, ()
    res = user32.VkKeyScanW(ch)
    if res != -1:
        vk = res & 0xFF
        state = (res >> 8) & 0xFF
        if vk not in (0, 0xFF) and not (state & ~0x07):
            mods = tuple(mvk for bit, mvk in _MOD_VKS if state & bit)
            return vk, mods
    if ch in _US_OEM:
        vk, shift = _US_OEM[ch]
        return vk, ((VK_SHIFT,) if shift else ())
    raise ValueError(f"unknown key name: {name!r}")


def _key_input(vk: int, up: bool) -> INPUT:
    sc_ex = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC_EX)
    if not sc_ex:
        sc_ex = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)
    scan = sc_ex & 0xFF
    extended = ((sc_ex >> 8) & 0xFF) in (0xE0, 0xE1) or vk in _EXTENDED_VKS
    inp = INPUT(type=INPUT_KEYBOARD)
    if scan:
        flags = KEYEVENTF_SCANCODE
        if extended:
            flags |= KEYEVENTF_EXTENDEDKEY
        if up:
            flags |= KEYEVENTF_KEYUP
        inp.ki = KEYBDINPUT(0, scan, flags, 0, 0)
    else:  # no scancode for this VK on this layout: fall back to a VK event
        flags = (KEYEVENTF_EXTENDEDKEY if extended else 0) | (KEYEVENTF_KEYUP if up else 0)
        inp.ki = KEYBDINPUT(vk, 0, flags, 0, 0)
    return inp


def _key_inputs(name: str, up: bool) -> list[INPUT]:
    vk, mods = _resolve(name)
    if up:
        return [_key_input(vk, True)] + [_key_input(m, True) for m in reversed(mods)]
    return [_key_input(m, False) for m in mods] + [_key_input(vk, False)]


def key_down(name: str) -> None:
    _send(*_key_inputs(name, up=False))


def key_up(name: str) -> None:
    _send(*_key_inputs(name, up=True))


def press_key(name: str, hold_s: float = 0.03) -> None:
    downs = _key_inputs(name, up=False)
    ups = _key_inputs(name, up=True)
    _send(*downs)
    try:
        time.sleep(max(0.0, hold_s))
    finally:
        _send(*ups)


def _async_down(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


def is_key_down(name: str) -> bool:
    """True if the key is physically down right now (modifiers like shift for '#' are ignored)."""
    vk, _mods = _resolve(name)
    return _async_down(vk)


# ---------------------------------------------------------------- hotkeys
class HotkeyWatcher:
    """Polls GetAsyncKeyState on a daemon thread; fires each callback once per press."""

    def __init__(self, bindings: dict[str, Callable[[], None]], poll_s: float = 0.02):
        self._bindings = [(name, _resolve(name)[0], cb) for name, cb in bindings.items()]
        self._poll_s = max(0.001, float(poll_s))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="HotkeyWatcher", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        t = self._thread
        if t is not None and t is not threading.current_thread():
            t.join(timeout=2.0)
        self._thread = None

    def _run(self) -> None:
        # Seed with the current state so a key already held at start doesn't fire.
        prev = [_safe_down(vk) for _, vk, _ in self._bindings]
        while not self._stop.is_set():
            for i, (name, vk, cb) in enumerate(self._bindings):
                down = _safe_down(vk)
                if down and not prev[i]:
                    try:
                        cb()
                    except Exception:
                        print(f"[winput] hotkey {name!r} callback raised:")
                        traceback.print_exc()
                prev[i] = down
            self._stop.wait(self._poll_s)


def _safe_down(vk: int) -> bool:
    try:
        return _async_down(vk)
    except Exception:
        return False
