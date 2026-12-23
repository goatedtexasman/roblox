"""Contact sheet of renders:  blender -b --factory-startup -P sheet.py -- out.png Id Id ..."""
import os, sys, bpy, numpy as np
out, *ids = sys.argv[sys.argv.index("--") + 1:]
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders"); A = []
for n in ids:
    i = bpy.data.images.load(os.path.join(R, n + ".png")); w, h = i.size
    A.append(np.array(i.pixels[:], np.float32).reshape(h, w, 4)[::2, ::2])
while len(A) % 2: A.append(np.ones_like(A[0]))
s = np.vstack([np.hstack(A[k:k + 2]) for k in range(len(A) - 2, -1, -2)])
o = bpy.data.images.new("o", s.shape[1], s.shape[0]); o.pixels.foreach_set(s.ravel())
o.filepath_raw = os.path.abspath(out); o.file_format = "PNG"; o.save()
