#! python3.13
"""Double-click this file to open the Fisch macro window (no terminal).

The line above tells the Windows "py" launcher to use Python 3.13, which is the one with the
packages from requirements.txt installed. Change it if you move the packages to another version.
"""
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "macro.log")
sys.path.insert(0, HERE)
os.chdir(HERE)


class _AppendToLog:
    """pythonw has no console. Send stray error output to macro.log instead of dropping it."""

    def write(self, text):
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(text)
        except OSError:
            pass
        return len(text)

    def flush(self):
        pass


if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = _AppendToLog()


def _show_startup_error(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s startup error (Python %s, %s):\n%s"
                    % (time.strftime("%Y-%m-%d %H:%M:%S"), sys.version.split()[0],
                       sys.executable, msg))
    except OSError:
        pass
    hint = ""
    if "ModuleNotFoundError" in msg or "ImportError" in msg:
        exe = sys.executable  # pythonw.exe prints nothing, so suggest python.exe for pip
        if os.path.basename(exe).lower().startswith("pythonw"):
            exe = os.path.join(os.path.dirname(exe), "python.exe")
        hint = ("\n\nA package is missing for this Python (%s).\nTo fix, run in %s:\n"
                '"%s" -m pip install -r requirements.txt'
                % (sys.version.split()[0], HERE, exe))
    try:
        import tkinter
        from tkinter import messagebox
        r = tkinter.Tk()
        r.withdraw()
        messagebox.showerror("Fisch Macro could not start", msg[-1500:] + hint)
        r.destroy()
    except Exception:
        pass


try:
    import gui
    sys.exit(gui.main_gui())
except SystemExit:
    raise
except BaseException:  # pythonw has no console, so show startup errors in a box
    _show_startup_error(traceback.format_exc())
    sys.exit(1)
