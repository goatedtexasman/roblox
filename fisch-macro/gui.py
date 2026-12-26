"""Window app for the Fisch macro: start/stop, live status, stats, settings and a log.

Open it by double-clicking "Fisch Macro.pyw" (no terminal), or run  python gui.py .
F6 / F8 still work while Roblox is in front.
"""
from __future__ import annotations

import math
import os
import queue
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

STATES = {
    # state: (label, dot colour)
    "stopped": ("Stopped", "#9aa0a6"),
    "waiting": ("Waiting for Roblox", "#f4b400"),
    "casting": ("Casting", "#34a853"),
    "shaking": ("Shaking", "#34a853"),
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

        root.title("Fisch Macro")
        root.minsize(460, 520)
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
        cfg = self.cfg
        pad = {"padx": 12, "pady": 6}
        top = ttk.Frame(self.root)
        top.pack(fill="x", **pad)

        self.dot = tk.Canvas(top, width=18, height=18, highlightthickness=0)
        self.dot.pack(side="left")
        self.dot_id = self.dot.create_oval(2, 2, 16, 16, fill="#9aa0a6", outline="")
        self.status = ttk.Label(top, text="Stopped", font=("Segoe UI", 14, "bold"))
        self.status.pack(side="left", padx=8)

        btns = ttk.Frame(self.root)
        btns.pack(fill="x", **pad)
        self.start_btn = ttk.Button(btns, text="Start  (%s)" % cfg.toggle_key.upper(),
                                    command=self.toggle)
        self.start_btn.pack(side="left", expand=True, fill="x", ipady=8)
        ttk.Button(btns, text="Stop  (%s)" % cfg.quit_key.upper(),
                   command=self.macro.stop).pack(side="left", expand=True, fill="x",
                                                 padx=(8, 0), ipady=8)

        stats = ttk.Frame(self.root)
        stats.pack(fill="x", **pad)
        self.stat_vars = {}
        # "Catches": reels where the fish stayed in the bar. "Got away": reels where it hardly
        # ever was (main.py's bad_reels); the game's catch streak starts over at those.
        for i, (key, label) in enumerate((("casts", "Casts"), ("caught", "Catches"),
                                          ("bad_reels", "Got away"), ("shakes", "Shakes"),
                                          ("no_bite", "No bite"), ("time", "Time"))):
            box = ttk.Frame(stats)
            box.grid(row=0, column=i, sticky="nsew", padx=4)
            stats.columnconfigure(i, weight=1)
            var = tk.StringVar(self.root, value="0")
            ttk.Label(box, textvariable=var, font=("Segoe UI", 13, "bold")).pack()
            ttk.Label(box, text=label, foreground="#5f6368").pack()
            self.stat_vars[key] = var

        sets = ttk.LabelFrame(self.root, text="Settings")
        sets.pack(fill="x", **pad)
        self.shake_var = tk.StringVar(self.root, value=cfg.shake_mode)
        ttk.Label(sets, text="Shake:").grid(row=0, column=0, sticky="w", padx=8, pady=4)
        ttk.Radiobutton(sets, text="Click the buttons", value="click", variable=self.shake_var,
                        command=self._save).grid(row=0, column=1, sticky="w")
        ttk.Radiobutton(sets, text="Keyboard (UI navigation)", value="navigation",
                        variable=self.shake_var, command=self._save).grid(row=0, column=2,
                                                                          sticky="w")
        # Bar: "white" only counts the regular white bar (regular rods); "bright" counts a bar of
        # any colour (rods like Luminescent Oath that recolour it). "color" (set by calibrate.py)
        # shows neither option selected until one is picked.
        self.bar_var = tk.StringVar(self.root, value=cfg.bar_mode)
        ttk.Label(sets, text="Reel bar:").grid(row=1, column=0, sticky="w", padx=8, pady=4)
        ttk.Radiobutton(sets, text="White only (regular rods)", value="white",
                        variable=self.bar_var, command=self._save).grid(row=1, column=1,
                                                                        sticky="w")
        ttk.Radiobutton(sets, text="Any colour (special rods)", value="bright",
                        variable=self.bar_var, command=self._save).grid(row=1, column=2,
                                                                        sticky="w")
        self.cast_var = tk.StringVar(self.root, value=str(cfg.cast_hold_s))
        self.pause_var = tk.StringVar(self.root, value=str(cfg.post_catch_delay_s))
        ttk.Label(sets, text="Cast hold (s):").grid(row=2, column=0, sticky="w", padx=8, pady=4)
        ttk.Spinbox(sets, from_=0.1, to=3.0, increment=0.05, width=6, textvariable=self.cast_var
                    ).grid(row=2, column=1, sticky="w")
        ttk.Label(sets, text="Pause after catch (s):").grid(row=3, column=0, sticky="w", padx=8,
                                                            pady=4)
        ttk.Spinbox(sets, from_=0.0, to=10.0, increment=0.1, width=6,
                    textvariable=self.pause_var).grid(row=3, column=1, sticky="w")
        self.debug_var = tk.BooleanVar(self.root, value=cfg.debug)
        ttk.Checkbutton(sets, text="Detailed log", variable=self.debug_var,
                        command=self._save).grid(row=4, column=0, columnspan=2, sticky="w",
                                                 padx=8, pady=4)
        # Traces go on last: _save() reads every variable, so one firing earlier (while the
        # widgets above are created) would hit a missing attribute.
        self.webhook_var = tk.StringVar(self.root, value=cfg.webhook_url)
        ttk.Label(sets, text="Discord webhook:").grid(row=6, column=0, sticky="w", padx=8, pady=4)
        # Hidden like a password: whoever sees the address can post to the channel.
        ttk.Entry(sets, textvariable=self.webhook_var, show="•", width=24
                  ).grid(row=6, column=1, sticky="we", padx=(0, 8))
        ttk.Button(sets, text="Send stats now", command=self.send_stats
                   ).grid(row=6, column=2, sticky="w")
        self.log_webhook_var = tk.StringVar(self.root, value=cfg.log_webhook_url)
        self.built_in_log_webhook = logsend.built_in()
        if self.built_in_log_webhook:            # nothing to fill in: just the button
            ttk.Label(sets, text="Something wrong? Send the log to the developer:"
                      ).grid(row=7, column=0, columnspan=2, sticky="w", padx=8, pady=4)
        else:
            ttk.Label(sets, text="Log webhook:").grid(row=7, column=0, sticky="w", padx=8, pady=4)
            ttk.Entry(sets, textvariable=self.log_webhook_var, show="•", width=24
                      ).grid(row=7, column=1, sticky="we", padx=(0, 8))
        ttk.Button(sets, text="Send log", command=self.send_log
                   ).grid(row=7, column=2, sticky="w")
        for var in (self.cast_var, self.pause_var, self.webhook_var, self.log_webhook_var):
            var.trace_add("write", lambda *_: self._save())
        self.top_var = tk.BooleanVar(self.root, value=False)
        ttk.Checkbutton(sets, text="Keep this window on top", variable=self.top_var,
                        command=lambda: self.root.attributes("-topmost", self.top_var.get())
                        ).grid(row=4, column=2, sticky="w")
        self.auto_update_var = tk.BooleanVar(self.root, value=cfg.auto_update)
        ttk.Checkbutton(sets, text="Update automatically when it opens",
                        variable=self.auto_update_var, command=self._save
                        ).grid(row=5, column=0, columnspan=2, sticky="w", padx=8, pady=4)
        self.update_btn = ttk.Button(sets, text="Check for updates",
                                     command=lambda: self.start_update(auto=False))
        self.update_btn.grid(row=5, column=2, sticky="w")

        logf = ttk.LabelFrame(self.root, text="Log")
        logf.pack(fill="both", expand=True, **pad)
        self.log = tk.Text(logf, height=12, wrap="word", font=("Consolas", 9), state="disabled",
                           relief="flat", background="#f8f9fa")
        sb = ttk.Scrollbar(logf, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(fill="both", expand=True, padx=(6, 0), pady=6)

        ttk.Label(self.root, foreground="#5f6368",
                  text="%s start/pause · %s emergency stop · pauses itself when Roblox isn't "
                       "the active window" % (cfg.toggle_key.upper(), cfg.quit_key.upper())
                  ).pack(fill="x", padx=12, pady=(0, 8))

    # ----- actions --------------------------------------------------------------------
    def toggle(self) -> None:
        # Pressing Start puts the macro's focus on Roblox for you.
        self.macro.focus_on_start = True
        self.macro.toggle()

    def _save(self) -> None:
        cfg = self.cfg
        cfg.shake_mode = self.shake_var.get()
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
        elif messagebox.askyesno("Fisch Macro", "Updated to a newer version.\n\n"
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
        messagebox.showerror("Fisch Macro", "config.json could not be read:\n%s" % e)
        root.destroy()
        return 1
    if cfg.shake_mode == "click" and shake.cv2 is None:
        messagebox.showwarning("Fisch Macro", "OpenCV is not installed, so shake buttons can't be "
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
