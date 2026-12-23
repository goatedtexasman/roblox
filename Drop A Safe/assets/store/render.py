"""Render scenes:  blender -b --factory-startup -P render.py -- icon_b [more names] [--draft]
At most two run at once on this computer; others wait their turn."""
import os, runpy, sys, tempfile, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True


def take_slot():
    while True:
        for k in range(2):
            path = os.path.join(tempfile.gettempdir(), f"drop_a_safe_render_{k}.lock")
            try:
                if time.time() - os.path.getmtime(path) > 600: os.remove(path)   # left by a crash
            except OSError: pass
            try: os.close(os.open(path, os.O_CREAT | os.O_EXCL)); return path
            except OSError: pass
        time.sleep(1)


slot = take_slot()
try:
    for name in [a for a in sys.argv[sys.argv.index("--") + 1:] if not a.startswith("--")]:
        try: runpy.run_path(os.path.join(HERE, "scenes", name + ".py"))
        except Exception: print("FAILED", name); traceback.print_exc()
finally: os.remove(slot)
