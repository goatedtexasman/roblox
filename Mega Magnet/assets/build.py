"""python build.py OldBucket TrashMagnet   (Python with the `bpy` package, or: blender -b -P build.py -- OldBucket)"""
import importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
for name in args: importlib.import_module("items." + name)
