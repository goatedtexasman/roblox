"""Tests for winput.py. Never sends real mouse/keyboard input.

Run with `python -m pytest tests/test_winput.py` or `python tests/test_winput.py`.
"""
from __future__ import annotations

import ctypes
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import winput  # noqa: E402

CONTRACT_KEYS = (
    ["enter", "space", "esc", "tab", "backspace", "\\", "#", "shift", "ctrl", "alt"]
    + [chr(c) for c in range(ord("a"), ord("z") + 1)]
    + [str(d) for d in range(10)]
    + [f"f{i}" for i in range(1, 13)]
    + ["`", "[", "]", ";", "'", ",", ".", "/", "-", "="]
)


class _NoSend:
    """Context manager that replaces winput._send so nothing reaches the OS."""

    def __enter__(self):
        self.sent: list = []
        self._orig = winput._send
        winput._send = lambda *inputs: self.sent.extend(inputs) or len(inputs)
        return self

    def __exit__(self, *exc):
        winput._send = self._orig


def test_struct_sizes():
    if ctypes.sizeof(ctypes.c_void_p) == 8:
        assert ctypes.sizeof(winput.MOUSEINPUT) == 32
        assert ctypes.sizeof(winput.KEYBDINPUT) == 24
        assert ctypes.sizeof(winput.INPUT) == 40
    else:
        assert ctypes.sizeof(winput.INPUT) == 28
    assert ctypes.sizeof(winput.HARDWAREINPUT) == 8


def test_all_contract_keys_resolve():
    for name in CONTRACT_KEYS:
        vk, mods = winput._resolve(name)
        assert 0 < vk < 0xFF, name
        # every key must produce a non-empty down and up sequence with a real scancode
        downs = winput._key_inputs(name, up=False)
        ups = winput._key_inputs(name, up=True)
        assert len(downs) == len(ups) == 1 + len(mods), name
        for inp in downs + ups:
            assert inp.type == winput.INPUT_KEYBOARD
            assert inp.ki.wScan != 0, name
            assert inp.ki.dwFlags & winput.KEYEVENTF_SCANCODE, name
        assert not downs[-1].ki.dwFlags & winput.KEYEVENTF_KEYUP
        assert ups[0].ki.dwFlags & winput.KEYEVENTF_KEYUP


def test_known_vks():
    assert winput._resolve("enter") == (0x0D, ())
    assert winput._resolve("space") == (0x20, ())
    assert winput._resolve("esc") == (0x1B, ())
    assert winput._resolve("f1") == (0x70, ())
    assert winput._resolve("f12") == (0x7B, ())
    assert winput._resolve("F6") == (0x75, ())
    assert winput._resolve("a") == (ord("A"), ())
    assert winput._resolve("A")[0] == ord("A")
    assert winput._resolve("7") == (ord("7"), ())


def test_hash_wraps_shift():
    vk, mods = winput._resolve("#")
    assert winput.VK_SHIFT in mods or winput.VK_MENU in mods  # shift on US/UK-ish, AltGr elsewhere
    downs = winput._key_inputs("#", up=False)
    ups = winput._key_inputs("#", up=True)
    shift_sc = winput.user32.MapVirtualKeyW(winput.VK_SHIFT, winput.MAPVK_VK_TO_VSC)
    if mods == (winput.VK_SHIFT,):
        assert downs[0].ki.wScan == shift_sc and not downs[0].ki.dwFlags & winput.KEYEVENTF_KEYUP
        assert ups[-1].ki.wScan == shift_sc and ups[-1].ki.dwFlags & winput.KEYEVENTF_KEYUP


def test_extended_flag():
    (up_arrow,) = winput._key_inputs("up", up=False)
    assert up_arrow.ki.dwFlags & winput.KEYEVENTF_EXTENDEDKEY
    (a,) = winput._key_inputs("a", up=False)
    assert not a.ki.dwFlags & winput.KEYEVENTF_EXTENDEDKEY


def test_unknown_key_raises():
    for bad in ("", "notakey", "f99"):
        try:
            winput._resolve(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} should raise")


def test_normalize_roundtrip():
    for vs in [(0, 0, 1920, 1080), (-1920, 0, 3840, 1080), (0, -300, 2560, 1740), (0, 0, 3000, 2000)]:
        vx, vy, vw, vh = vs
        for x in (vx, vx + 1, vx + vw // 2, vx + vw - 1):
            for y in (vy, vy + 7, vy + vh - 1):
                nx, ny = winput._normalize(x, y, vs)
                assert 0 <= nx <= 65535 and 0 <= ny <= 65535
                # Windows maps normalised -> pixel as floor(n * size / 65536)
                assert vx + nx * vw // 65536 == x, (vs, x, nx)
                assert vy + ny * vh // 65536 == y, (vs, y, ny)


def test_mouse_inputs_built_without_sending():
    with _NoSend() as ns:
        winput.mouse_down()
        winput.mouse_up()
    assert [i.mi.dwFlags for i in ns.sent] == [winput.MOUSEEVENTF_LEFTDOWN, winput.MOUSEEVENTF_LEFTUP]
    with _NoSend() as ns:
        winput.click(hold_s=0)
    assert len(ns.sent) == 2


def test_press_key_without_sending():
    with _NoSend() as ns:
        winput.press_key("e", hold_s=0)
    assert len(ns.sent) == 2
    assert ns.sent[1].ki.dwFlags & winput.KEYEVENTF_KEYUP


def test_windows_dont_crash():
    hwnd = winput.find_roblox_window()
    assert hwnd is None or isinstance(hwnd, int)
    if hwnd is not None:
        l, t, w, h = winput.client_rect(hwnd)
        assert w >= 0 and h >= 0
        assert isinstance(winput.is_foreground(hwnd), bool)
    assert winput.client_rect(0) == (0, 0, 0, 0)
    assert winput.client_rect(0x7FFFFFF0) == (0, 0, 0, 0)  # not a window
    assert winput.is_foreground(0) is False
    winput.focus(0)  # no-op, no exception


def test_init_dpi_never_raises():
    winput.init_dpi()
    winput.init_dpi()


def test_is_key_down_returns_bool():
    assert isinstance(winput.is_key_down("f8"), bool)


def test_hotkey_watcher_edge_triggered():
    state = {"f6": False}
    vk_f6 = winput._resolve("f6")[0]
    orig = winput._async_down
    winput._async_down = lambda vk: state["f6"] if vk == vk_f6 else False
    hits: list[str] = []
    try:
        w = winput.HotkeyWatcher(
            {"f6": lambda: hits.append("f6"), "f7": lambda: 1 / 0},
            poll_s=0.005,
        )
        w.start()
        time.sleep(0.03)
        state["f6"] = True
        time.sleep(0.05)  # held for many polls -> still one hit
        assert hits == ["f6"], hits
        state["f6"] = False
        time.sleep(0.03)
        state["f6"] = True
        time.sleep(0.03)
        assert hits == ["f6", "f6"], hits
        thread = w._thread
        w.stop()
        assert thread is not None and not thread.is_alive()
        assert thread.daemon
    finally:
        winput._async_down = orig


def test_hotkey_watcher_callback_exception_is_caught():
    vk_f7 = winput._resolve("f7")[0]
    state = {"down": False}
    orig = winput._async_down
    winput._async_down = lambda vk: state["down"] if vk == vk_f7 else False
    ok: list[int] = []
    try:
        w = winput.HotkeyWatcher({"f7": lambda: (ok.append(1), 1 / 0)}, poll_s=0.005)
        w.start()
        time.sleep(0.02)
        state["down"] = True
        time.sleep(0.03)
        state["down"] = False
        time.sleep(0.02)
        state["down"] = True
        time.sleep(0.03)
        assert w._thread is not None and w._thread.is_alive()
        assert len(ok) == 2
        w.stop()
    finally:
        winput._async_down = orig


def test_hotkey_watcher_stop_from_callback():
    vk = winput._resolve("f8")[0]
    state = {"down": False}
    orig = winput._async_down
    winput._async_down = lambda v: state["down"] if v == vk else False
    done = threading.Event()
    try:
        holder: dict = {}

        def quit_cb():
            holder["w"].stop()  # must not deadlock / raise when called from the watcher thread
            done.set()

        holder["w"] = winput.HotkeyWatcher({"f8": quit_cb}, poll_s=0.005)
        holder["w"].start()
        time.sleep(0.02)
        state["down"] = True
        assert done.wait(1.0)
    finally:
        winput._async_down = orig


def test_hotkey_watcher_rejects_unknown_key():
    try:
        winput.HotkeyWatcher({"nope": lambda: None})
    except ValueError:
        return
    raise AssertionError("unknown key should raise")


if __name__ == "__main__":
    failures = 0
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        try:
            fn()
            print(f"PASS {name}")
        except Exception as e:  # noqa: BLE001
            failures += 1
            print(f"FAIL {name}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    sys.exit(1 if failures else 0)
