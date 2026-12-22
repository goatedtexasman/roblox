"""One-time setup for the Fisch macro: pick the reel strip and colors on a screenshot.

Usage:
    python calibrate.py                     # countdown, screenshot Roblox, walk through the steps
    python calibrate.py --delay 8           # longer countdown
    python calibrate.py --image shot.png    # calibrate from a saved screenshot (client offset 0,0)
    python calibrate.py --test [--seconds 15]   # live detection readout using config.json

Regions are saved as [x, y, w, h] relative to the Roblox client area; colors as [r, g, b].
Only the calibrated fields are changed in config.json; everything else is kept.
"""
from __future__ import annotations

import argparse
import dataclasses
import sys
import time
from pathlib import Path
from typing import Any, Sequence

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from config import CONFIG_PATH, Config  # noqa: E402

SCREENSHOT_PATH = HERE / "calib_screenshot.png"

# Fields this tool is allowed to write.
CALIBRATED_FIELDS = (
    "reel_region", "fish_color", "bar_color", "fish_tol", "bar_tol",
    "shake_region", "shake_color",
)


# ----------------------------------------------------------------------------
# Pure helpers (unit-tested in tests/test_calibrate.py, no GUI needed)
# ----------------------------------------------------------------------------

def fit_scale(img_w: int, img_h: int, max_w: int, max_h: int) -> float:
    """Scale factor (<= 1) that makes an img_w x img_h image fit inside max_w x max_h."""
    if img_w <= 0 or img_h <= 0:
        return 1.0
    return min(1.0, max(1, max_w) / img_w, max(1, max_h) / img_h)


def to_display(x: float, y: float, scale: float) -> tuple[float, float]:
    """Full-resolution image px -> displayed canvas px."""
    return x * scale, y * scale


def to_image(dx: float, dy: float, scale: float, img_w: int, img_h: int) -> tuple[int, int]:
    """Displayed canvas px -> full-resolution image px, clamped inside the image."""
    s = scale if scale > 0 else 1.0
    x = int(dx / s)
    y = int(dy / s)
    return clamp(x, 0, img_w - 1), clamp(y, 0, img_h - 1)


def clamp(v: int, lo: int, hi: int) -> int:
    return lo if v < lo else hi if v > hi else v


def normalize_rect(x0: int, y0: int, x1: int, y1: int,
                   img_w: int | None = None, img_h: int | None = None) -> list[int]:
    """Two corner points (any order, inclusive) -> [x, y, w, h] with w, h >= 1.

    If img_w/img_h are given the rect is clipped to the image.
    """
    left, right = sorted((int(x0), int(x1)))
    top, bottom = sorted((int(y0), int(y1)))
    if img_w is not None:
        left, right = clamp(left, 0, img_w - 1), clamp(right, 0, img_w - 1)
    if img_h is not None:
        top, bottom = clamp(top, 0, img_h - 1), clamp(bottom, 0, img_h - 1)
    return [left, top, right - left + 1, bottom - top + 1]


def sample_patch(img: np.ndarray, x: int, y: int, size: int = 3) -> list[int]:
    """Per-channel median of a size x size patch centred on (x, y), clipped at the borders."""
    h, w = img.shape[:2]
    r = size // 2
    x0, x1 = clamp(x - r, 0, w - 1), clamp(x + r, 0, w - 1)
    y0, y1 = clamp(y - r, 0, h - 1), clamp(y + r, 0, h - 1)
    patch = img[y0:y1 + 1, x0:x1 + 1, :3].reshape(-1, 3)
    return [int(v) for v in np.median(patch, axis=0).round()]


def crop(img: np.ndarray, rect: Sequence[int]) -> np.ndarray:
    """Crop [x, y, w, h] out of img (clipped to the image)."""
    x, y, w, h = (int(v) for v in rect)
    ih, iw = img.shape[:2]
    x0, y0 = clamp(x, 0, iw), clamp(y, 0, ih)
    x1, y1 = clamp(x + w, 0, iw), clamp(y + h, 0, ih)
    return img[y0:y1, x0:x1]


def offset_rect(region: Sequence[int], client: Sequence[int]) -> tuple[int, int, int, int]:
    """Client-relative [x, y, w, h] + client rect (left, top, w, h) -> absolute screen rect."""
    return (int(client[0]) + int(region[0]), int(client[1]) + int(region[1]),
            int(region[2]), int(region[3]))


def fmt_rgb(rgb: Sequence[int] | None) -> str:
    if rgb is None:
        return "-"
    r, g, b = (int(v) for v in rgb[:3])
    return f"({r:3d},{g:3d},{b:3d}) #{r:02x}{g:02x}{b:02x}"


def _fmt_num(v: float | None) -> str:
    return "   -  " if v is None else f"{v:6.1f}"


def format_state(state: Any) -> str:
    """One compact line for --test output. state is a vision.ReelState or None."""
    if state is None:
        return "no reel UI"
    fish = getattr(state, "fish_x", None)
    bl = getattr(state, "bar_left", None)
    br = getattr(state, "bar_right", None)
    if fish is None or bl is None or br is None:
        inside = "?"
    else:
        inside = "yes" if bl <= fish <= br else "no "
    return (f"fish_x={_fmt_num(fish)}  bar=[{_fmt_num(bl)},{_fmt_num(br)}]  "
            f"in_bar={inside}  w={getattr(state, 'width', '?')}")


def apply_calibration(cfg: Config, values: dict[str, Any]) -> list[str]:
    """Copy calibrated values onto cfg. Only CALIBRATED_FIELDS, only non-None values.

    Returns the list of field names that were set.
    """
    changed = []
    for name in CALIBRATED_FIELDS:
        if name in values and values[name] is not None:
            v = values[name]
            if isinstance(v, (tuple, np.ndarray)):
                v = [int(i) for i in v]
            elif isinstance(v, list):
                v = [int(i) for i in v]
            elif isinstance(v, (np.integer,)):
                v = int(v)
            setattr(cfg, name, v)
            changed.append(name)
    return changed


def to_rgb_array(shot_bgra: Any) -> np.ndarray:
    """mss screenshot (BGRA) -> contiguous RGB uint8 array."""
    arr = np.asarray(shot_bgra, dtype=np.uint8)
    return np.ascontiguousarray(arr[:, :, [2, 1, 0]])


# ----------------------------------------------------------------------------
# Platform glue: prefer winput / vision, fall back to ctypes + mss
# ----------------------------------------------------------------------------

def _winput():
    try:
        import winput  # type: ignore
        return winput
    except Exception:
        return None


def _vision():
    try:
        import vision  # type: ignore
        return vision
    except Exception:
        return None


def init_dpi() -> None:
    w = _winput()
    if w is not None and hasattr(w, "init_dpi"):
        try:
            w.init_dpi()
            return
        except Exception:
            pass
    if sys.platform != "win32":
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _fallback_find_roblox() -> int | None:
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    found: list[int] = []
    proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n <= 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if buf.value == "Roblox":
            found.append(int(hwnd))
            return False
        return True

    user32.EnumWindows(proc_type(cb), 0)
    return found[0] if found else None


def _fallback_client_rect(hwnd: int) -> tuple[int, int, int, int]:
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    rc = wintypes.RECT()
    user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rc))
    pt = wintypes.POINT(0, 0)
    user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(pt))
    return int(pt.x), int(pt.y), int(rc.right - rc.left), int(rc.bottom - rc.top)


def find_roblox_window() -> int | None:
    w = _winput()
    if w is not None and hasattr(w, "find_roblox_window"):
        try:
            return w.find_roblox_window()
        except Exception:
            pass
    return _fallback_find_roblox()


def client_rect(hwnd: int) -> tuple[int, int, int, int]:
    w = _winput()
    if w is not None and hasattr(w, "client_rect"):
        try:
            return tuple(int(v) for v in w.client_rect(hwnd))  # type: ignore[return-value]
        except Exception:
            pass
    return _fallback_client_rect(hwnd)


def focus_window(hwnd: int) -> None:
    w = _winput()
    if w is not None and hasattr(w, "focus"):
        try:
            w.focus(hwnd)
        except Exception:
            pass


class _MssGrabber:
    def __init__(self) -> None:
        import mss
        self._sct = mss.mss()

    def grab(self, rect: Sequence[int]) -> np.ndarray:
        left, top, w, h = (int(v) for v in rect)
        shot = self._sct.grab({"left": left, "top": top, "width": w, "height": h})
        return to_rgb_array(shot)


def make_grabber():
    v = _vision()
    if v is not None and hasattr(v, "Grabber"):
        try:
            return v.Grabber()
        except Exception:
            pass
    return _MssGrabber()


def get_analyzer():
    """vision.analyze_reel or None if vision.py is not ready."""
    v = _vision()
    fn = getattr(v, "analyze_reel", None) if v is not None else None
    return fn if callable(fn) else None


# ----------------------------------------------------------------------------
# Screenshot acquisition
# ----------------------------------------------------------------------------

def countdown_and_capture(hwnd: int, delay: float) -> np.ndarray:
    import tkinter as tk

    msg = ("Switch to Roblox, cast, and get into the reel minigame.\n"
           "Screenshot in {n} seconds")
    print(msg.format(n=int(round(delay))).replace("\n", " "))
    root = tk.Tk()
    root.title("Fisch calibrate")
    root.attributes("-topmost", True)
    label = tk.Label(root, text="", font=("Segoe UI", 12), padx=20, pady=14, justify="center")
    label.pack()
    root.geometry("+30+30")
    end = time.perf_counter() + delay

    def tick():
        left = end - time.perf_counter()
        if left <= 0:
            root.quit()
            return
        label.config(text=msg.format(n=int(left) + 1))
        root.after(100, tick)

    tick()
    root.mainloop()
    root.withdraw()
    root.update()
    root.destroy()
    time.sleep(0.15)  # let the window disappear before grabbing
    rect = client_rect(hwnd)
    if rect[2] <= 0 or rect[3] <= 0:
        raise RuntimeError(f"Roblox client area is empty {rect} (minimized?)")
    img = make_grabber().grab(rect)
    print(f"Captured client area {rect[2]}x{rect[3]} at screen ({rect[0]}, {rect[1]})")
    return img


def load_image(path: str | Path) -> np.ndarray:
    from PIL import Image
    with Image.open(path) as im:
        return np.ascontiguousarray(np.asarray(im.convert("RGB"), dtype=np.uint8))


def save_image(img: np.ndarray, path: Path) -> None:
    from PIL import Image
    Image.fromarray(img).save(path)


# ----------------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------------

STEP_REEL = "reel_region"
STEP_FISH = "fish_color"
STEP_BAR = "bar_color"
STEP_CHECK = "check"
STEP_SHAKE_REGION = "shake_region"
STEP_SHAKE_COLOR = "shake_color"
STEP_DONE = "done"

STEPS: list[tuple[str, str, str, bool]] = [
    # (key, kind, instruction, optional)
    (STEP_REEL, "rect",
     "Step 1: drag a THIN strip across the whole reel bar track, through the middle of the "
     "white player bar and the fish icon. Make it span the full track width, ~4-10 px tall.",
     False),
    (STEP_FISH, "point", "Step 2: click the FISH icon (its main body color).", False),
    (STEP_BAR, "point", "Step 3: click the WHITE player bar (away from the fish).", False),
    (STEP_CHECK, "check",
     "Step 4: check detection. Red = fish, green = bar edges. Adjust tolerances if needed.",
     False),
    (STEP_SHAKE_REGION, "rect",
     "Optional: drag the area where shake buttons appear (only for shake_mode='click'). "
     "Skip if you use navigation mode.", True),
    (STEP_SHAKE_COLOR, "point", "Optional: click a shake button's color.", True),
    (STEP_DONE, "done", "All set. Press Save to write config.json.", False),
]

MAG_SRC = 15      # magnifier samples MAG_SRC x MAG_SRC full-res pixels
MAG_ZOOM = 8


class CalibrateApp:
    def __init__(self, img: np.ndarray, cfg: Config, config_path: Path,
                 autoclose_ms: int | None = None) -> None:
        import tkinter as tk
        from PIL import Image, ImageTk

        self.tk = tk
        self.Image = Image
        self.ImageTk = ImageTk
        self.img = img
        self.img_h, self.img_w = img.shape[:2]
        self.cfg = cfg
        self.config_path = config_path
        self.analyze = get_analyzer()
        self.values: dict[str, Any] = {}
        self.saved = False
        self.step_i = 0
        self.drag_start: tuple[int, int] | None = None
        self.last_state: Any = None

        root = self.root = tk.Tk()
        root.title("Fisch macro calibration")
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        self.scale = fit_scale(self.img_w, self.img_h, sw - 80, sh - 260)
        dw = max(1, int(self.img_w * self.scale))
        dh = max(1, int(self.img_h * self.scale))

        pil = Image.fromarray(img)
        self.pil_full = pil
        disp = pil if self.scale == 1.0 else pil.resize((dw, dh), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(disp)

        top = tk.Frame(root)
        top.pack(fill="x", padx=8, pady=6)
        self.instr = tk.Label(top, text="", font=("Segoe UI", 11), anchor="w", justify="left",
                              wraplength=max(400, dw - 360))
        self.instr.pack(side="left", fill="x", expand=True)
        self.swatch = tk.Label(top, text="      ", bg="#000000", relief="sunken", width=4)
        self.swatch.pack(side="right", padx=(6, 0))
        self.rgb_label = tk.Label(top, text="", font=("Consolas", 10), width=34, anchor="e")
        self.rgb_label.pack(side="right")

        self.canvas = tk.Canvas(root, width=dw, height=dh, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(padx=8)
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        self.mag_photo = None
        self.mag_item = self.canvas.create_image(-500, -500, anchor="nw")
        self.mag_box = self.canvas.create_rectangle(-500, -500, -500, -500, outline="#ffff00")

        # check-step controls
        self.check_frame = tk.Frame(root)
        self.fish_tol_var = tk.IntVar(value=int(cfg.fish_tol))
        self.bar_tol_var = tk.IntVar(value=int(cfg.bar_tol))
        tk.Label(self.check_frame, text="fish_tol").pack(side="left")
        tk.Spinbox(self.check_frame, from_=0, to=255, width=5, textvariable=self.fish_tol_var).pack(side="left", padx=(2, 12))
        tk.Label(self.check_frame, text="bar_tol").pack(side="left")
        tk.Spinbox(self.check_frame, from_=0, to=255, width=5, textvariable=self.bar_tol_var).pack(side="left", padx=(2, 12))
        self.fish_tol_var.trace_add("write", lambda *_: self.run_detection())
        self.bar_tol_var.trace_add("write", lambda *_: self.run_detection())
        self.det_label = tk.Label(self.check_frame, text="", font=("Consolas", 10), anchor="w")
        self.det_label.pack(side="left", padx=8)
        self.strip_canvas = tk.Canvas(root, height=60, highlightthickness=0, bg="#202020")

        btns = tk.Frame(root)
        btns.pack(fill="x", padx=8, pady=8)
        self.btn_back = tk.Button(btns, text="< Back", width=10, command=self.back)
        self.btn_back.pack(side="left")
        self.btn_redo = tk.Button(btns, text="Redo reel", width=10, command=self.redo)
        self.btn_skip = tk.Button(btns, text="Skip", width=10, command=self.skip)
        self.btn_skip.pack(side="left", padx=6)
        self.btn_next = tk.Button(btns, text="Next >", width=12, command=self.next)
        self.btn_next.pack(side="right")
        self.btn_cancel = tk.Button(btns, text="Cancel", width=10, command=self.cancel)
        self.btn_cancel.pack(side="right", padx=6)
        self.btn_row = btns

        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", lambda e: self._hide_mag())
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        root.bind("<Escape>", lambda e: self.cancel())
        root.bind("<Return>", lambda e: self.next())
        root.protocol("WM_DELETE_WINDOW", self.cancel)

        if autoclose_ms:
            root.after(autoclose_ms, self.cancel)
        self.show_step()

    # ---- step bookkeeping ------------------------------------------------
    @property
    def step(self) -> tuple[str, str, str, bool]:
        return STEPS[self.step_i]

    def show_step(self) -> None:
        key, kind, text, optional = self.step
        if key == STEP_CHECK and self.analyze is None:
            # vision.py not available: nothing to check, move on in the same direction
            self.step_i += 1 if self._last_dir >= 0 else -1
            return self.show_step()
        if key == STEP_SHAKE_COLOR and "shake_region" not in self.values and optional:
            pass  # still allowed: color can be picked without a region
        self.instr.config(text=text)
        self.btn_skip.config(state="normal" if optional else "disabled")
        self.btn_back.config(state="normal" if self.step_i > 0 else "disabled")
        self.btn_next.config(text="Save" if key == STEP_DONE else
                             ("Looks right >" if key == STEP_CHECK else "Next >"))
        if key == STEP_CHECK:
            self.check_frame.pack(fill="x", padx=8, before=self.btn_row)
            self.strip_canvas.pack(fill="x", padx=8, pady=(4, 0), before=self.btn_row)
            self.btn_redo.pack(side="left", padx=6, before=self.btn_skip)
            self.run_detection()
        else:
            self.check_frame.pack_forget()
            self.strip_canvas.pack_forget()
            self.btn_redo.pack_forget()
            self.canvas.delete("det")
        if key == STEP_DONE:
            self.instr.config(text=text + "\n" + self.summary())
        self.redraw()

    _last_dir = 1

    def _current_ok(self) -> bool:
        key, kind, _, optional = self.step
        if kind in ("rect", "point"):
            return key in self.values
        return True

    def next(self) -> None:
        key = self.step[0]
        if key == STEP_DONE:
            self.save()
            return
        if not self._current_ok():
            self.instr.config(text=self.step[2] + "\n(Nothing selected yet.)")
            return
        if key == STEP_CHECK:
            self.values["fish_tol"] = self._tol(self.fish_tol_var, self.cfg.fish_tol)
            self.values["bar_tol"] = self._tol(self.bar_tol_var, self.cfg.bar_tol)
        self._last_dir = 1
        self.step_i = min(self.step_i + 1, len(STEPS) - 1)
        self.show_step()

    def back(self) -> None:
        if self.step_i == 0:
            return
        self._last_dir = -1
        self.step_i -= 1
        self.show_step()

    def skip(self) -> None:
        key, _, _, optional = self.step
        if not optional:
            return
        self.values.pop(key, None)
        if key == STEP_SHAKE_REGION:
            # skipping the region also skips its color
            self.values.pop(STEP_SHAKE_COLOR, None)
            self.step_i = next(i for i, s in enumerate(STEPS) if s[0] == STEP_DONE)
        else:
            self.step_i += 1
        self._last_dir = 1
        self.show_step()

    def redo(self) -> None:
        for k in (STEP_REEL, STEP_FISH, STEP_BAR):
            self.values.pop(k, None)
        self.step_i = 0
        self._last_dir = 1
        self.show_step()

    def cancel(self) -> None:
        try:
            self.root.destroy()
        except Exception:
            pass

    def save(self) -> None:
        changed = apply_calibration(self.cfg, self.values)
        self.cfg.save(self.config_path)
        self.saved = True
        print(f"Saved {len(changed)} field(s) to {self.config_path}:")
        for name in changed:
            print(f"  {name:13s} = {getattr(self.cfg, name)}")
        self.cancel()

    def summary(self) -> str:
        parts = []
        for name in CALIBRATED_FIELDS:
            if name in self.values:
                v = self.values[name]
                parts.append(f"{name}={fmt_rgb(v) if name.endswith('color') else v}")
        return "  ".join(parts) if parts else "(nothing selected)"

    # ---- mouse -----------------------------------------------------------
    def _img_xy(self, event) -> tuple[int, int]:
        return to_image(self.canvas.canvasx(event.x), self.canvas.canvasy(event.y),
                        self.scale, self.img_w, self.img_h)

    def on_motion(self, event) -> None:
        x, y = self._img_xy(event)
        rgb = sample_patch(self.img, x, y, 3)
        self.rgb_label.config(text=f"x={x:4d} y={y:4d}  {fmt_rgb(rgb)}")
        self.swatch.config(bg="#%02x%02x%02x" % tuple(rgb))
        self._show_mag(event.x, event.y, x, y)

    def _show_mag(self, cx: int, cy: int, x: int, y: int) -> None:
        r = MAG_SRC // 2
        box = (x - r, y - r, x + r + 1, y + r + 1)
        src = self.pil_full.crop(box)  # pads with black outside the image
        size = MAG_SRC * MAG_ZOOM
        zoom = src.resize((size, size), self.Image.NEAREST)
        # outline the centre (sampled) pixel
        from PIL import ImageDraw
        c0 = r * MAG_ZOOM
        ImageDraw.Draw(zoom).rectangle((c0 - 1, c0 - 1, c0 + MAG_ZOOM, c0 + MAG_ZOOM),
                                       outline=(255, 0, 0))
        self.mag_photo = self.ImageTk.PhotoImage(zoom)
        cw, ch = int(self.canvas["width"]), int(self.canvas["height"])
        mx = cx + 24 if cx + 24 + size < cw else cx - 24 - size
        my = cy + 24 if cy + 24 + size < ch else cy - 24 - size
        self.canvas.itemconfig(self.mag_item, image=self.mag_photo)
        self.canvas.coords(self.mag_item, mx, my)
        self.canvas.coords(self.mag_box, mx - 1, my - 1, mx + size, my + size)
        self.canvas.tag_raise(self.mag_item)
        self.canvas.tag_raise(self.mag_box)

    def _hide_mag(self) -> None:
        self.canvas.coords(self.mag_item, -500, -500)
        self.canvas.coords(self.mag_box, -500, -500, -500, -500)

    def on_press(self, event) -> None:
        key, kind, _, _ = self.step
        x, y = self._img_xy(event)
        if kind == "rect":
            self.drag_start = (x, y)
        elif kind == "point":
            self.pick_point(x, y)

    def on_drag(self, event) -> None:
        self.on_motion(event)
        if self.step[1] != "rect" or self.drag_start is None:
            return
        x, y = self._img_xy(event)
        self.values[self.step[0]] = normalize_rect(*self.drag_start, x, y, self.img_w, self.img_h)
        self.redraw()

    def on_release(self, event) -> None:
        if self.step[1] != "rect" or self.drag_start is None:
            return
        x, y = self._img_xy(event)
        self.pick_rect(*self.drag_start, x, y)
        self.drag_start = None

    def pick_rect(self, x0: int, y0: int, x1: int, y1: int) -> list[int]:
        rect = normalize_rect(x0, y0, x1, y1, self.img_w, self.img_h)
        self.values[self.step[0]] = rect
        self.instr.config(text=f"{self.step[2]}\nSelected [x, y, w, h] = {rect}")
        self.redraw()
        return rect

    def pick_point(self, x: int, y: int) -> list[int]:
        rgb = sample_patch(self.img, x, y, 3)
        self.values[self.step[0]] = rgb
        self.instr.config(text=f"{self.step[2]}\nPicked {fmt_rgb(rgb)} at ({x}, {y})")
        self.swatch.config(bg="#%02x%02x%02x" % tuple(rgb))
        self.redraw()
        return rgb

    # ---- drawing ---------------------------------------------------------
    def redraw(self) -> None:
        c = self.canvas
        c.delete("sel")
        colors = {STEP_REEL: "#00ff66", STEP_SHAKE_REGION: "#33aaff"}
        for key, col in colors.items():
            rect = self.values.get(key)
            if rect:
                x, y, w, h = rect
                x0, y0 = to_display(x, y, self.scale)
                x1, y1 = to_display(x + w, y + h, self.scale)
                c.create_rectangle(x0, y0, x1, y1, outline=col, width=2, tags="sel")
                c.create_text(x0 + 2, y0 - 2, text=key, anchor="sw", fill=col,
                              font=("Segoe UI", 9, "bold"), tags="sel")
        c.tag_raise(self.mag_item)
        c.tag_raise(self.mag_box)

    # ---- detection check -------------------------------------------------
    @staticmethod
    def _tol(var, default: int) -> int:
        try:
            return clamp(int(var.get()), 0, 255)
        except Exception:
            return int(default)

    def detection_config(self) -> Config:
        cfg = dataclasses.replace(self.cfg)
        apply_calibration(cfg, {k: v for k, v in self.values.items()
                                if k in (STEP_REEL, STEP_FISH, STEP_BAR)})
        cfg.fish_tol = self._tol(self.fish_tol_var, self.cfg.fish_tol)
        cfg.bar_tol = self._tol(self.bar_tol_var, self.cfg.bar_tol)
        return cfg

    def run_detection(self) -> Any:
        if self.analyze is None or self.step[0] != STEP_CHECK:
            return None
        rect = self.values.get(STEP_REEL)
        if not rect:
            return None
        cfg = self.detection_config()
        strip = crop(self.img, rect)
        try:
            state = self.analyze(strip, cfg)
            err = None
        except Exception as e:  # vision.py may still be in progress
            state, err = None, e
        self.last_state = state
        self._draw_detection(rect, strip, state)
        if err is not None:
            self.det_label.config(text=f"analyze_reel error: {err!r}", fg="#cc0000")
        elif state is None:
            self.det_label.config(text="Nothing detected - raise fish_tol / bar_tol, "
                                       "or redo the region/colors.", fg="#cc0000")
        else:
            self.det_label.config(text=format_state(state), fg="#006600")
        return state

    def _draw_detection(self, rect: Sequence[int], strip: np.ndarray, state: Any) -> None:
        c = self.canvas
        c.delete("det")
        x, y, w, h = rect
        sc = self.strip_canvas
        sc.delete("all")
        lines = []
        if state is not None:
            if getattr(state, "fish_x", None) is not None:
                lines.append((state.fish_x, "#ff3030"))
            for attr in ("bar_left", "bar_right"):
                v = getattr(state, attr, None)
                if v is not None:
                    lines.append((v, "#30ff30"))
        pad = 6
        for px, col in lines:
            dx0, dy0 = to_display(x + px, y - pad, self.scale)
            _, dy1 = to_display(x + px, y + h + pad, self.scale)
            c.create_line(dx0, dy0 - 6, dx0, dy1 + 6, fill=col, width=2, tags="det")
        # enlarged strip so the user can actually see it
        sc.update_idletasks()
        cw = max(200, sc.winfo_width() or int(self.canvas["width"]))
        if strip.size:
            sw = cw
            sh = 40
            im = self.Image.fromarray(strip).resize((sw, sh), self.Image.NEAREST)
            self._strip_photo = self.ImageTk.PhotoImage(im)
            sc.create_image(0, 10, image=self._strip_photo, anchor="nw")
            k = sw / max(1, strip.shape[1])
            for px, col in lines:
                sc.create_line(px * k, 0, px * k, 60, fill=col, width=2)

    def run(self) -> bool:
        self.root.mainloop()
        return self.saved


# ----------------------------------------------------------------------------
# Modes
# ----------------------------------------------------------------------------

def run_calibration(args) -> int:
    config_path = Path(args.config) if args.config else CONFIG_PATH
    cfg = Config.load(config_path)
    init_dpi()

    if args.image:
        img = load_image(args.image)
        print(f"Loaded {args.image} ({img.shape[1]}x{img.shape[0]}); client offset is 0,0")
    else:
        hwnd = find_roblox_window()
        if not hwnd:
            print("ERROR: Roblox window not found. Start Roblox (window title 'Roblox') and retry,"
                  " or use --image screenshot.png.", file=sys.stderr)
            return 1
        img = countdown_and_capture(hwnd, args.delay)

    shot_path = Path(args.screenshot) if args.screenshot else SCREENSHOT_PATH
    try:
        save_image(img, shot_path)
        print(f"Screenshot saved to {shot_path}")
    except Exception as e:
        print(f"WARNING: could not save screenshot: {e}", file=sys.stderr)

    if get_analyzer() is None:
        print("Note: vision.analyze_reel not available, the detection check step is skipped.")

    app = CalibrateApp(img, cfg, config_path, autoclose_ms=args.autoclose_ms)
    if args.selftest:
        _drive_selftest(app)
    saved = app.run()
    if not saved:
        print("Calibration cancelled; config.json not changed.")
        return 0
    print("Done. Run `python calibrate.py --test` while reeling to verify detection.")
    return 0


def _drive_selftest(app: CalibrateApp) -> None:
    """Programmatically walk through all steps (used with --image on a synthetic picture)."""
    def go():
        h, w = app.img_h, app.img_w

        class _Ev:  # fake mouse event to exercise the magnifier
            x, y = 40, 40
        app.on_motion(_Ev)
        # reel strip across the middle third of the image
        app.pick_rect(w // 10, h // 2 - 3, w - w // 10, h // 2 + 3); app.next()
        app.pick_point(w // 2, h // 2); app.next()          # fish (centre)
        app.pick_point(w // 2 - w // 8, h // 2); app.next()  # bar (left of fish)
        if app.step[0] == STEP_CHECK:
            print("selftest detection:", format_state(app.last_state))
            app.next()
        app.skip()                                           # shake region -> done
        print("selftest values:", app.values)
        app.save()
    app.root.after(300, go)


def run_test(args) -> int:
    config_path = Path(args.config) if args.config else CONFIG_PATH
    cfg = Config.load(config_path)
    if cfg.reel_region is None:
        print("ERROR: reel_region not set. Run `python calibrate.py` first.", file=sys.stderr)
        return 1
    analyze = get_analyzer()
    if analyze is None:
        print("ERROR: vision.analyze_reel is not available (vision.py missing or broken).",
              file=sys.stderr)
        return 1
    init_dpi()
    hwnd = find_roblox_window()
    if not hwnd:
        print("ERROR: Roblox window not found.", file=sys.stderr)
        return 1
    grabber = make_grabber()
    print(f"Live reel detection for {args.seconds:.0f}s, region {cfg.reel_region} "
          f"(fish {cfg.fish_color} tol {cfg.fish_tol}, bar {cfg.bar_color} tol {cfg.bar_tol}). Ctrl+C stops.")
    t_end = time.perf_counter() + args.seconds
    next_print = 0.0
    frames = detected = 0
    period = 1.0 / 30
    try:
        while (now := time.perf_counter()) < t_end:
            rect = offset_rect(cfg.reel_region, client_rect(hwnd))
            img = grabber.grab(rect)
            state = analyze(img, cfg)
            frames += 1
            detected += state is not None
            if now >= next_print:
                print(f"{args.seconds - (t_end - now):5.1f}s  {format_state(state)}", flush=True)
                next_print = now + 0.2
            sleep = period - (time.perf_counter() - now)
            if sleep > 0:
                time.sleep(sleep)
    except KeyboardInterrupt:
        pass
    print(f"{frames} frames, reel UI detected in {detected} ({100 * detected / max(1, frames):.0f}%)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Calibrate the Fisch macro (reel region and colors).")
    p.add_argument("--delay", type=float, default=5.0,
                   help="seconds to wait before the screenshot (default 5)")
    p.add_argument("--image", help="calibrate from a saved screenshot of the Roblox client area")
    p.add_argument("--test", action="store_true",
                   help="live detection readout using the saved config")
    p.add_argument("--seconds", type=float, default=15.0, help="duration of --test (default 15)")
    p.add_argument("--config", help=argparse.SUPPRESS)          # alternate config.json (tests)
    p.add_argument("--screenshot", help=argparse.SUPPRESS)      # alternate screenshot path
    p.add_argument("--autoclose-ms", type=int, default=None, help=argparse.SUPPRESS)
    p.add_argument("--selftest", action="store_true", help=argparse.SUPPRESS)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.test:
        return run_test(args)
    return run_calibration(args)


if __name__ == "__main__":
    sys.exit(main())
