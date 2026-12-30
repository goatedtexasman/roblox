"""Window app for T.W.E.R.K.A, the Fisch macro: start/stop, live status, stats, settings and a log.

Open it by double-clicking "Fisch Macro.pyw" (no terminal), or run  python gui.py .
F6 / F8 still work while Roblox is in front.
"""
from __future__ import annotations

import math
import os
import queue
import random
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import fisch_update
import logsend
import main
import paths
import shake
import webhook
import winput
from config import Config

LOG_FILE = paths.LOG_FILE      # next to FischMacro.exe when built as an .exe
MAX_LOG_LINES = 1000
NAME = "T.W.E.R.K.A"           # what people see; files, folders and releases keep the Fisch names
# The window's picture. FischMacro.exe carries it inside (build_exe.ps1).
BACKGROUND = Path(__file__).resolve().parent / "assets" / "background.png"
# Every second the window is open, a 1 in RARE_ODDS chance swaps in this picture until it closes.
RARE_BACKGROUND = BACKGROUND.with_name("background_rare.png")
RARE_ODDS = 1000
RARE_NAME = "GRAPE GOD"         # what the window is called while the rare picture shows
INK, FAINT, BACK = "#ffffff", "#c3cbe0", "#10142a"    # text and fill that read on the picture
# The tabs under Start / Stop and the stats: (key, label). The first one shows when the app opens.
TABS = (("log", "Log"), ("fishing", "Fishing"), ("discord", "Discord"), ("options", "Options"))

STATES = {
    # state: (label, dot colour)
    "stopped": ("Stopped", "#9aa0a6"),
    "waiting": ("Waiting for Roblox", "#f4b400"),
    "casting": ("Casting", "#34a853"),
    "shaking": ("Shaking", "#34a853"),
    "biting": ("Waiting for the reel", "#34a853"),
    "reeling": ("Reeling", "#1a73e8"),
    "cooldown": ("Caught! Getting ready", "#34a853"),
}


class App:
    def __init__(self, root: tk.Tk, macro: main.Macro, start_thread: bool = True):
        self.root, self.macro, self.cfg = root, macro, macro.cfg
        self.lines: queue.Queue[str] = queue.Queue()
        self.run_time = 0.0
        self.run_since: float | None = None
        self.thread: threading.Thread | None = None
        self._closed = False
        self._after_id: str | None = None
        self._log_lock = threading.Lock()     # log lines arrive from the macro/hotkey threads
        self._updates: queue.Queue[dict] = queue.Queue()   # results from the update thread
        self.update_thread: threading.Thread | None = None
        self.reporter = webhook.Reporter(main.log)
        self.reporter.set_url(webhook.clean_url(str(self.cfg.webhook_url or "")) or "")
        self.log_sender = logsend.LogSender(main.log)
        self._swap_scheduled = False          # FischMacro.exe: new .exe swapped in on exit
        self.rare = False                     # the rare picture is showing
        self.name = NAME
        self._next_roll = time.monotonic() + 1.0

        root.title(NAME)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._build()
        # Only listen once the window exists, so a failed build doesn't leave a dead listener.
        self.logfile = _open_log()
        main.LOG_LISTENERS.append(self._on_log)
        self._poll()

        if start_thread:
            self.thread = threading.Thread(target=macro.run, kwargs={"quit_key_exits": False},
                                           daemon=True, name="macro")
            self.thread.start()

    # ----- layout ---------------------------------------------------------------------
    def _build(self) -> None:
        """Everything sits on one canvas so the picture shows behind it. Labels are drawn as
        canvas text (which has no box around it); only the controls are widgets."""
        cfg = self.cfg
        root = self.root
        self.scale = max(1.0, root.winfo_fpixels("1i") / 96.0)    # Windows display scaling
        px = self._px
        width, edge = px(560), px(16)
        c = self.canvas = tk.Canvas(root, width=width, highlightthickness=0, background=BACK)
        c.pack(fill="both", expand=True)
        self.background = self._load_background(BACKGROUND)
        self._picture = c.create_image(width // 2, 0, anchor="n", image=self.background or "")
        self._blend: list[tuple[ttk.Widget, int, int]] = []     # widgets to colour-match

        def text(x, y, value, size=9, bold=False, colour=INK, anchor="nw"):
            font = ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)
            return c.create_text(x, y, text=value, font=font, fill=colour, anchor=anchor)

        def row(tab, y, cells):
            """Put (x, widget or text) cells on one line of a tab; return where the next starts."""
            made = []
            for x, cell in cells:
                if isinstance(cell, str):
                    made.append((x, None, text(x, 0, cell, anchor="w")))
                else:
                    made.append((x, cell, c.create_window(x, 0, window=cell, anchor="w")))
                c.addtag_withtag("tab:" + tab, made[-1][2])
            root.update_idletasks()
            height = max(w.winfo_reqheight() if w else c.bbox(i)[3] - c.bbox(i)[1]
                         for _x, w, i in made)
            mid = y + height // 2
            for x, w, i in made:
                c.coords(i, x, mid)
                if isinstance(w, (ttk.Radiobutton, ttk.Checkbutton)):
                    self._blend.append((w, x + w.winfo_reqwidth() // 2, mid))
            return y + height + px(6)

        y = px(10)
        title = text(width // 2, y, NAME, 20, True, anchor="n")
        self._title = title
        y = c.bbox(title)[3] + px(8)

        self.dot = c
        status = text(edge + px(24), y, "Stopped", 14, True)
        top, bottom = c.bbox(status)[1], c.bbox(status)[3]
        mid = (top + bottom) // 2
        self.dot_id = c.create_oval(edge, mid - px(7), edge + px(14), mid + px(7),
                                    fill="#9aa0a6", outline="")
        self.status = _CanvasLabel(c, status)
        y = bottom + px(8)

        self.start_btn = ttk.Button(c, text="Start  (%s)" % cfg.toggle_key.upper(),
                                    command=self.toggle)
        stop = ttk.Button(c, text="Stop  (%s)" % cfg.quit_key.upper(), command=self.macro.stop)
        half = (width - 2 * edge - px(8)) // 2
        for x, button in ((edge, self.start_btn), (edge + half + px(8), stop)):
            c.create_window(x, y, window=button, anchor="nw", width=half, height=px(42))
        y += px(42) + px(10)

        self.stat_vars = {}
        # "Catches": reels where the fish stayed in the bar. "Got away": reels where it hardly
        # ever was (main.py's bad_reels); the game's catch streak starts over at those.
        column = (width - 2 * edge) // 6
        for i, (key, label) in enumerate((("casts", "Casts"), ("caught", "Catches"),
                                          ("bad_reels", "Got away"), ("shakes", "Shakes"),
                                          ("no_bite", "No bite"), ("time", "Time"))):
            x = edge + column * i + column // 2
            var = tk.StringVar(root, value="0")
            number = text(x, y, "0", 13, True, anchor="n")
            caption = text(x, c.bbox(number)[3], label, colour=FAINT, anchor="n")
            var.trace_add("write", lambda *_, n=number, v=var: c.itemconfigure(n, text=v.get()))
            self.stat_vars[key] = var
        y = c.bbox(caption)[3] + px(12)

        # The tab names, with a line under the one that is open.
        x = edge
        for key, label in TABS:
            item = text(x, y, label, 11, True, colour=FAINT)
            c.addtag_withtag("tabname:" + key, item)
            c.tag_bind(item, "<Button-1>", lambda _e, k=key: self.show_tab(k))
            c.tag_bind(item, "<Enter>", lambda _e: c.configure(cursor="hand2"))
            c.tag_bind(item, "<Leave>", lambda _e: c.configure(cursor=""))
            x = c.bbox(item)[2] + px(28)
        line = c.bbox("tabname:" + TABS[0][0])[3] + px(3)
        c.create_line(edge, line, width - edge, line, fill=FAINT)
        self._underline = c.create_rectangle(0, line - px(1), 0, line + px(2), fill=INK,
                                             outline="")
        panel = line + px(12)          # every tab's contents start here

        second, third = edge + px(130), edge + px(330)
        self.shake_var = tk.StringVar(root, value=cfg.shake_mode)
        y = row("fishing", panel, [
            (edge, "Shake:"),
            (second, ttk.Radiobutton(c, text="Click the buttons", value="click",
                                     variable=self.shake_var, command=self._save)),
            (third, ttk.Radiobutton(c, text="Keyboard (UI navigation)", value="navigation",
                                    variable=self.shake_var, command=self._save))])
        self.skip_shake_var = tk.BooleanVar(root, value=cfg.skip_shake)
        y = row("fishing", y, [
            (second, ttk.Checkbutton(c, text="Instant-catch rod: don't look for shake",
                                     variable=self.skip_shake_var, command=self._save))])
        self.lullaby_var = tk.BooleanVar(root, value=cfg.lullaby)
        self.stall_var = tk.BooleanVar(root, value=cfg.lullaby_stall)
        y = row("fishing", y, [
            (second, ttk.Checkbutton(c, text="Lullaby rod: only hit the metronome",
                                     variable=self.lullaby_var, command=self._save))])
        y = row("fishing", y, [
            (second, ttk.Checkbutton(c, text="Lullaby stalling (low-control enchants)",
                                     variable=self.stall_var, command=self._save))])
        # Bar: "white" only counts the regular white bar (regular rods); "bright" counts a bar of
        # any colour (rods like Luminescent Oath that recolour it). "color" (set by calibrate.py)
        # shows neither option selected until one is picked.
        self.bar_var = tk.StringVar(root, value=cfg.bar_mode)
        y = row("fishing", y, [
            (edge, "Reel bar:"),
            (second, ttk.Radiobutton(c, text="White only (regular rods)", value="white",
                                     variable=self.bar_var, command=self._save)),
            (third, ttk.Radiobutton(c, text="Any colour (special rods)", value="bright",
                                    variable=self.bar_var, command=self._save))])
        self.cast_var = tk.StringVar(root, value=str(cfg.cast_hold_s))
        self.pause_var = tk.StringVar(root, value=str(cfg.post_catch_delay_s))
        y = row("fishing", y, [
            (edge, "Cast hold (s):"),
            (second, ttk.Spinbox(c, from_=0.1, to=3.0, increment=0.05, width=6,
                                 textvariable=self.cast_var))])
        fishing_end = row("fishing", y, [
            (edge, "Pause after catch (s):"),
            (second + px(20), ttk.Spinbox(c, from_=0.0, to=10.0, increment=0.1, width=6,
                                          textvariable=self.pause_var))])

        self.webhook_var = tk.StringVar(root, value=cfg.webhook_url)
        send = third + px(60)
        # Hidden like a password: whoever sees the address can post to the channel.
        y = row("discord", panel, [
            (edge, "Discord webhook:"),
            (second, ttk.Entry(c, textvariable=self.webhook_var, show="•", width=24)),
            (send, ttk.Button(c, text="Send stats now", command=self.send_stats))])
        discord_end = row("discord", y, [(edge, "Posts your stats to your own Discord channel.")])

        self.debug_var = tk.BooleanVar(root, value=cfg.debug)
        self.top_var = tk.BooleanVar(root, value=False)
        y = row("options", panel, [
            (edge, ttk.Checkbutton(c, text="Detailed log", variable=self.debug_var,
                                   command=self._save))])
        y = row("options", y, [
            (edge, ttk.Checkbutton(
                c, text="Keep this window on top", variable=self.top_var,
                command=lambda: root.attributes("-topmost", self.top_var.get())))])
        self.auto_update_var = tk.BooleanVar(root, value=cfg.auto_update)
        self.update_btn = ttk.Button(c, text="Check for updates",
                                     command=lambda: self.start_update(auto=False))
        options_end = row("options", y, [
            (edge, ttk.Checkbutton(c, text="Update automatically when it opens",
                                   variable=self.auto_update_var, command=self._save)),
            (third, self.update_btn)])

        self.log_webhook_var = tk.StringVar(root, value=cfg.log_webhook_url)
        self.built_in_log_webhook = logsend.built_in()
        send_log = ttk.Button(c, text="Send log", command=self.send_log)
        if self.built_in_log_webhook:            # nothing to fill in: just the button
            y = row("log", panel, [(edge, "Something wrong? Send the log to the developer:"),
                                   (send, send_log)])
        else:
            y = row("log", panel, [
                (edge, "Log webhook:"),
                (second, ttk.Entry(c, textvariable=self.log_webhook_var, show="•", width=24)),
                (send, send_log)])
        # Traces go on last: _save() reads every variable, so one firing earlier (while the
        # widgets above are created) would hit a missing attribute.
        for var in (self.cast_var, self.pause_var, self.webhook_var, self.log_webhook_var):
            var.trace_add("write", lambda *_: self._save())

        logf = ttk.Frame(c)
        self.log = tk.Text(logf, height=9, width=20, wrap="word", font=("Consolas", 9),
                           state="disabled", relief="flat", background=BACK, foreground=INK,
                           highlightthickness=0)
        sb = ttk.Scrollbar(logf, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(fill="both", expand=True, padx=(6, 0), pady=6)
        log_top = y
        log_item = c.create_window(edge, log_top, window=logf, anchor="nw",
                                   width=width - 2 * edge, tags="tab:log")

        foot = c.create_text(width // 2, 0, anchor="s", fill=FAINT, font=("Segoe UI", 8),
                             width=width - 2 * edge, justify="center",
                             text="%s start/pause · %s emergency stop · pauses itself when "
                                  "Roblox isn't the active window"
                                  % (cfg.toggle_key.upper(), cfg.quit_key.upper()))
        # The newest log line, so a button's answer is seen on the tabs without the log.
        self._latest = c.create_text(edge, 0, anchor="sw", fill=FAINT, font=("Segoe UI", 8),
                                     width=width - 2 * edge)
        root.update_idletasks()
        below = c.bbox(foot)[3] - c.bbox(foot)[1] + px(14)
        settings_end = max(fishing_end, discord_end, options_end) + px(40)   # + the newest line
        height = max(log_top + logf.winfo_reqheight(), settings_end) + below
        c.configure(height=height)

        def place_bottom(h):                     # a taller window gives the log more room
            c.coords(foot, width // 2, h - px(6))
            c.coords(self._latest, edge, h - below)
            c.itemconfigure(log_item, height=max(px(60), h - log_top - below))

        c.bind("<Configure>", lambda event: place_bottom(event.height))
        place_bottom(height)
        self._match_colours()
        self.show_tab(TABS[0][0])
        root.minsize(width, height)
        root.resizable(False, True)

    def show_tab(self, key: str) -> None:
        """Show one tab's contents and hide the others'."""
        c = self.canvas
        self.tab = key
        for name, _label in TABS:
            c.itemconfigure("tab:" + name, state="normal" if name == key else "hidden")
            c.itemconfigure("tabname:" + name, fill=INK if name == key else FAINT)
        c.itemconfigure(self._latest, state="hidden" if key == "log" else "normal")
        left, _top, right, _bottom = c.bbox("tabname:" + key)
        _x1, y1, _x2, y2 = c.coords(self._underline)
        c.coords(self._underline, left, y1, right, y2)

    def _px(self, value: float) -> int:
        return int(round(value * self.scale))

    def _load_background(self, path: Path) -> tk.PhotoImage | None:
        try:
            image = tk.PhotoImage(master=self.root, file=str(path))
            quarters = int(round(self.scale * 4))
            return image if quarters == 4 else image.zoom(quarters).subsample(4)
        except tk.TclError:
            return None                          # no picture: the plain dark window still works

    def _roll_rare(self, now: float) -> None:
        if self.rare or now < self._next_roll:
            return
        self._next_roll = now + 1.0
        if random.randrange(RARE_ODDS):
            return
        picture = self._load_background(RARE_BACKGROUND)
        if picture:
            self.rare, self.background = True, picture
            self.canvas.itemconfigure(self._picture, image=picture)
            self.name = RARE_NAME
            self.root.title(RARE_NAME)
            self.canvas.itemconfigure(self._title, text=RARE_NAME)
            self._match_colours()

    def _match_colours(self) -> None:
        """Widgets can't be see-through, so give each tick box the picture's colour behind it."""
        style = ttk.Style(self.root)
        for i, (widget, x, y) in enumerate(self._blend):
            colour = BACK
            if self.background:
                left = int(self.canvas.cget("width")) // 2 - self.background.width() // 2
                ix, iy = x - left, y
                if 0 <= ix < self.background.width() and 0 <= iy < self.background.height():
                    value = self.background.get(ix, iy)
                    if isinstance(value, str):
                        value = [int(v) for v in value.split()]
                    colour = "#%02x%02x%02x" % tuple(value[:3])
            name = "Spot%d.%s" % (i, widget.winfo_class())
            style.configure(name, background=colour, foreground=INK)
            style.map(name, background=[("active", colour)], foreground=[("active", INK)])
            widget.configure(style=name)

    # ----- actions --------------------------------------------------------------------
    def toggle(self) -> None:
        # Pressing Start puts the macro's focus on Roblox for you.
        self.macro.focus_on_start = True
        self.macro.toggle()

    def _save(self) -> None:
        cfg = self.cfg
        cfg.shake_mode = self.shake_var.get()
        cfg.skip_shake = bool(self.skip_shake_var.get())
        cfg.lullaby = bool(self.lullaby_var.get())
        cfg.lullaby_stall = bool(self.stall_var.get())
        if self.bar_var.get() in ("white", "bright"):
            cfg.bar_mode = self.bar_var.get()
        cfg.debug = bool(self.debug_var.get())
        cfg.auto_update = bool(self.auto_update_var.get())
        cfg.webhook_url = webhook.clean_url(self.webhook_var.get()) or ""   # half-pasted: off
        self.reporter.set_url(cfg.webhook_url)
        cfg.log_webhook_url = webhook.clean_url(self.log_webhook_var.get()) or ""
        for var, name, lo, hi in ((self.cast_var, "cast_hold_s", 0.1, 3.0),
                                  (self.pause_var, "post_catch_delay_s", 0.0, 10.0)):
            try:
                value = float(var.get())
            except (ValueError, tk.TclError):
                continue                   # half-typed number: keep the old value
            if not math.isfinite(value):
                continue                   # "nan" would reach time.sleep() and crash the macro
            setattr(cfg, name, min(max(value, lo), hi))
        try:
            cfg.save()
        except OSError as e:
            self._on_log("could not save settings: %s" % e)

    # ----- Discord ----------------------------------------------------------------------
    def send_stats(self) -> None:
        """The button: post the stats now, also to try the webhook out."""
        if not self.cfg.webhook_url:
            main.log("Discord: paste a webhook address first. In Discord: channel settings > "
                     "Integrations > Webhooks > New Webhook > Copy Webhook URL")
            return
        self.reporter.send(self._stats(), self.status.cget("text"), self.macro.running.is_set(),
                           time.monotonic(), tell=True)

    def send_log(self) -> None:
        """The button: post the end of macro.log. Nothing is sent without a click."""
        # From the box, not the settings: a hand-edited config.json isn't checked on loading.
        self.cfg.log_webhook_url = webhook.clean_url(self.log_webhook_var.get()) or ""
        url = self.built_in_log_webhook or self.cfg.log_webhook_url
        if not url:
            main.log("Send log: paste the log webhook address you were given first")
            return
        self.log_sender.send(LOG_FILE, self.cfg, url)

    def _stats(self) -> dict:
        return {key: var.get() for key, var in self.stat_vars.items()}

    # ----- updates ----------------------------------------------------------------------
    def start_update(self, auto: bool = False) -> None:
        """Check GitHub (and download a newer version) without freezing the window."""
        if self.update_thread is not None and self.update_thread.is_alive():
            return
        self.update_btn.configure(state="disabled", text="Checking…")

        def work():
            try:
                res = fisch_update.update(timeout=4 if auto else 8)
            except Exception as e:  # noqa: BLE001 - never let the check kill the app
                res = {"status": "failed", "message": "Update failed: %s" % e}
            res["auto"] = auto
            self._updates.put(res)

        self.update_thread = threading.Thread(target=work, daemon=True, name="update")
        self.update_thread.start()

    def _handle_update(self, res: dict) -> None:
        self.update_btn.configure(state="normal", text="Check for updates")
        status = res.get("status")
        if res.get("auto") and status in ("git", "current"):
            return                         # nothing to say on every opening
        main.log(res.get("message", "update: %s" % status))
        if status != "updated" or not res.get("changed"):
            return
        if self.macro.running.is_set():
            main.log("The update is used the next time the app opens.")
        elif messagebox.askyesno(self.name, "Updated to a newer version.\n\n"
                                 "Restart the app now to use it?", parent=self.root):
            self.restart()
        else:
            main.log("The update is used the next time the app opens.")

    def restart(self) -> None:
        """Open a fresh copy of the app (running the new files), then close this one."""
        if paths.FROZEN:
            # FischMacro.exe: a script swaps in FischMacro.exe.new once this has exited, then
            # opens it.
            try:
                self._swap_scheduled = fisch_update.swap_on_exit(relaunch=True)
            except Exception as e:  # noqa: BLE001
                main.log("Couldn't restart: %s. Open the app again yourself." % e)
            self.close()
            return
        script = os.path.abspath(sys.argv[0]) if sys.argv and sys.argv[0] else \
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "Fisch Macro.pyw")
        subprocess.Popen([sys.executable, script], cwd=os.path.dirname(script))
        self.close()

    def _on_log(self, line: str) -> None:
        # Called from any thread: only queue the line (tkinter is not thread-safe) and write the
        # log file under a lock so lines from different threads don't interleave.
        self.lines.put(line)
        with self._log_lock:
            if self.logfile:
                try:
                    self.logfile.write(line + "\n")
                    self.logfile.flush()
                except (OSError, ValueError):
                    pass

    def _poll(self) -> None:
        if self._closed:
            return
        try:
            self._refresh()
        finally:
            # Always reschedule: one bad update must not freeze the window for good.
            if not self._closed:
                self._after_id = self.root.after(100, self._poll)

    def _refresh(self) -> None:
        # update results (from the update thread)
        while True:
            try:
                self._handle_update(self._updates.get_nowait())
            except queue.Empty:
                break
            if self._closed:
                return
        # log lines (from any thread) -> text box
        new = []
        while True:
            try:
                new.append(self.lines.get_nowait())
            except queue.Empty:
                break
        if new:
            self.log.configure(state="normal")
            self.log.insert("end", "\n".join(new) + "\n")
            # The text always ends with "\n", so the last line number is one past the content.
            extra = int(self.log.index("end-1c").split(".")[0]) - 1 - MAX_LOG_LINES
            if extra > 0:
                self.log.delete("1.0", "%d.0" % (extra + 1))
            self.log.see("end")
            self.log.configure(state="disabled")
            # Cut short so it stays a line or two.
            latest = new[-1] if len(new[-1]) <= 160 else new[-1][:159] + "…"
            self.canvas.itemconfigure(self._latest, text=latest)

        # status, button and stats
        running = self.macro.running.is_set()
        now = time.monotonic()
        if running and self.run_since is None:
            self.run_since = now
        elif not running and self.run_since is not None:
            self.run_time += now - self.run_since
            self.run_since = None
        state = self.macro.state if running else "stopped"
        label, colour = STATES.get(state) or (str(state).title(), "#34a853")
        self.status.configure(text=label)
        self.dot.itemconfigure(self.dot_id, fill=colour)
        self.start_btn.configure(text=("Pause  (%s)" if running else "Start  (%s)")
                                 % self.cfg.toggle_key.upper())
        st = self.macro.stats
        for key in ("casts", "bad_reels", "shakes", "no_bite"):
            self.stat_vars[key].set(str(st.get(key, 0)))
        self.stat_vars["caught"].set(str(st.get("reels", 0) - st.get("bad_reels", 0)))
        total = self.run_time + ((now - self.run_since) if self.run_since is not None else 0.0)
        self.stat_vars["time"].set("%d:%02d" % (total // 60, total % 60))
        self.reporter.tick(self._stats(), label, running, now)
        self._roll_rare(now)

    def close(self) -> None:
        if self._closed:                   # e.g. the X clicked twice while joining
            return
        self._closed = True
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except tk.TclError:
                pass
        self.macro.quit()
        if self.thread is not None:
            self.thread.join(timeout=2.0)
        self.reporter.close(self._stats(), time.monotonic())
        self.log_sender.close()
        if paths.FROZEN and not self._swap_scheduled and fisch_update.pending_update():
            # A downloaded FischMacro.exe that wasn't restarted into: swap it in once this
            # has exited, so the next start is the new version.
            try:
                self._swap_scheduled = fisch_update.swap_on_exit(relaunch=False)
            except Exception as e:  # noqa: BLE001
                main.log("Couldn't install the update: %s" % e)
        if self._on_log in main.LOG_LISTENERS:
            main.LOG_LISTENERS.remove(self._on_log)
        with self._log_lock:
            if self.logfile:
                self.logfile.close()
                self.logfile = None
        try:
            self.root.destroy()
        except tk.TclError:
            pass


class _CanvasLabel:
    """A line of text on the canvas that is read and changed like a label."""

    def __init__(self, canvas: tk.Canvas, item: int):
        self.canvas, self.item = canvas, item

    def cget(self, _key: str) -> str:
        return self.canvas.itemcget(self.item, "text")

    def configure(self, text: str) -> None:
        self.canvas.itemconfigure(self.item, text=text)


def _open_log():
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 1_000_000:
            LOG_FILE.unlink()
        return LOG_FILE.open("a", encoding="utf-8")
    except OSError:
        return None


def main_gui() -> int:
    winput.init_dpi()
    root = tk.Tk()
    root.withdraw()                        # no empty window behind the message boxes
    try:
        cfg = Config.load()
    except Exception as e:  # noqa: BLE001
        messagebox.showerror(NAME, "config.json could not be read:\n%s" % e)
        root.destroy()
        return 1
    if cfg.shake_mode == "click" and shake.cv2 is None:
        messagebox.showwarning(NAME, "OpenCV is not installed, so shake buttons can't be "
                               "clicked. Using keyboard shaking instead.\n\nTo fix: "
                               "pip install opencv-python-headless")
        cfg.shake_mode = "navigation"
    if not cfg.calibrated:
        cfg.auto_detect = True
    style = ttk.Style(root)
    if "vista" in style.theme_names():
        style.theme_use("vista")
    app = App(root, main.Macro(cfg))
    if paths.FROZEN:
        main.log("version %s" % fisch_update.VERSION)
    else:
        ver = fisch_update.installed_version()
        if ver:
            main.log("version %s" % ver[:7])
    if cfg.auto_update:
        app.start_update(auto=True)
    root.deiconify()
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main_gui())
