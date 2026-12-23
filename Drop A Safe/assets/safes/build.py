"""Build safes:  blender -b --factory-startup -P build.py -- Rusty Steel     (no names = all of them)"""
import os, runpy, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
names = args or sorted(f[:-3] for f in os.listdir(os.path.join(HERE, "items")) if f.endswith(".py"))
for name in names:
    try:
        runpy.run_path(os.path.join(HERE, "items", name + ".py"))
    except Exception:
        print("FAILED", name); traceback.print_exc()
