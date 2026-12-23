"""Build pieces:  blender -b --factory-startup -P build.py -- Tree Props/Car     (no names = all files in pieces/)
Set NORENDER=1 to skip the pictures."""
import os, runpy, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import kit
names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not names:
    for folder, _, files in sorted(os.walk(os.path.join(HERE, "pieces"))):
        names += [os.path.relpath(os.path.join(folder, f), os.path.join(HERE, "pieces"))[:-3] for f in sorted(files) if f.endswith(".py")]
for name in names:
    try: runpy.run_path(os.path.join(HERE, "pieces", name + ".py"))
    except Exception: print("FAILED", name); traceback.print_exc()
