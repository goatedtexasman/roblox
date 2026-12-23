"""Finds holes: spots where you would look at the back of a face, which Roblox does not draw.
  blender -b --factory-startup -P holes.py -- [Id ...]
Shoots rays at each piece from eye level, above and below, and prints the share that hit a back first."""
import glob, json, math, os, sys, random
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
ids = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ids = ids or sorted(os.path.basename(p)[:-6] for p in glob.glob(os.path.join(HERE, "blend", "*.blend")))
rnd = random.Random(1)
for id in ids:
    with bpy.data.libraries.load(os.path.join(HERE, "blend", id + ".blend")) as (s, d): d.objects = list(s.objects)
    V, F = [], []
    for o in d.objects:
        if o and o.type == "MESH":
            n = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [[n + i for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(V, F); a = np.array(V); lo, hi = a.min(0), a.max(0); mid = Vector((lo + hi) / 2); R = float(np.linalg.norm(hi - lo))
    out = []
    for name, low, high in (("side", -5, 25), ("above", 35, 80), ("below", -80, -30)):
        bad = hit = 0; where = []
        for _ in range(1500):
            yaw, pitch = rnd.uniform(0, 2 * math.pi), math.radians(rnd.uniform(low, high))
            way = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
            aim = V[rnd.randrange(len(V))].lerp(V[rnd.randrange(len(V))], rnd.random() * .3) + Vector([rnd.uniform(-.2, .2) for _ in range(3)])
            p, nrm, i, dist = tree.ray_cast(aim + way * R * 2, -way)
            if p is None: continue
            hit += 1
            if nrm.dot(-way) > .02: bad += 1; where.append(p)
        spot = [round(sum(p[k] for p in where) / len(where), 1) for k in range(3)] if where else ""
        out.append(f"{name} {100 * bad / max(hit, 1):.1f}% {spot}")
    if any(float(x.split()[1][:-1]) > .4 for x in out[:2]) or float(out[2].split()[1][:-1]) > 3: print("HOLES", id, " | ".join(out))
print("CHECKED", len(ids))
