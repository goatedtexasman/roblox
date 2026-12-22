from kit import Item
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy, bmesh, math, random


def decal(i, obj, outline, at, color, d=(0, 1, 0), up=(0, 0, 1), lift=0.045, spin=0, fine=True, **kw):
    """Sticker that hugs obj: shoot the outline along d, starting from the point `at`."""
    bv = BVHTree.FromPolygons([obj.matrix_basis @ v.co for v in obj.data.vertices],
                              [p.vertices[:] for p in obj.data.polygons])
    d = Vector(d).normalized(); side = d.cross(Vector(up)).normalized(); up = side.cross(d)
    c, s = math.cos(math.radians(spin)), math.sin(math.radians(spin))
    bm = bmesh.new(); rings = []
    n = len(outline)
    for k, l in ((0, lift * 1.25), (0.55, lift * 1.2), (0.92, lift), (1, -0.05)):
        if k == 0.55 and not fine: continue
        ring = []
        for u, v in (outline if k else [(0, 0)]):
            u, v = (u * c - v * s) * k, (u * s + v * c) * k
            o = Vector(at) + side * u + up * v - d * 6
            p, nor, _, _ = bv.ray_cast(o, d)
            if p is None: p, nor, _, _ = bv.find_nearest(Vector(at) + side * u + up * v)
            ring.append(bm.verts.new(p + nor * l))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for q in range(n):
            f = list(dict.fromkeys([a[q % len(a)], a[(q + 1) % len(a)], b[(q + 1) % n], b[q]]))
            bm.faces.new(f)
    bm.normal_update()
    if sum((f.normal.dot(-d) * f.calc_area() for f in bm.faces)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new("decal"); bm.to_mesh(me); bm.free()
    return i.add(bpy.data.objects.new("decal", me), color, **{"smooth": 60, **kw})


def blob(rx, ry, n=12, wob=0.0, seed=1):
    r = random.Random(seed)
    return [((1 + r.uniform(-wob, wob)) * rx * math.cos(a), (1 + r.uniform(-wob, wob)) * ry * math.sin(a))
            for a in (2 * math.pi * k / n for k in range(n))]


i = Item("Sock", size=3.8)

# One fat L: leg, heel, foot kicked out to the right
sock = i.tube([(-0.62, 0, 1.75), (-0.5, 0, 0.8), (-0.52, 0, -0.35), (-0.05, 0, -1.2), (0.85, 0, -1.38), (1.35, 0, -1.33)],
              [0.72, 0.78, 0.8, 0.82, 0.74, 0.7], color="white", sides=16, steps=3)
i.tube([(1.0, 0, -1.37), (1.12, 0, -1.36), (1.5, 0, -1.31), (1.84, 0, -1.25), (2.05, 0, -1.2), (2.12, 0, -1.18)],
       [0.70, 0.79, 0.77, 0.6, 0.32, 0.05], color="red", sides=16, steps=2)                                   # toe
decal(i, sock, blob(0.62, 0.62, 16), (-0.55, 0, -1.1), "red", d=(0.8, 0, 0.6), lift=0.05)                     # heel

# Fat ribbed cuff, open at the top and slumped to one side
i.lathe([(0.74, -0.42), (0.92, -0.34), (0.94, -0.05), (0.86, 0.02), (0.96, 0.09), (0.96, 0.36), (0.84, 0.46),
         (0.68, 0.38), (0.64, 0.05), (0, 0.0)], (-0.66, 0, 1.95), "red", rot=(4, -9, 0), sides=16, smooth=50)
i.cyl(0.67, 0.1, (-0.655, 0, 2.05), "darkred", rot=(4, -9, 0), bevel=0, sides=18, shade=False)

# Abandoned face
i.eyes(0.36, -0.66, 0, 0.56, look=(0.0, 0.5))
for o in i.pieces[-6:]: o.location += Vector((-0.55, 0, 0.98))
for s in (-1, 1):
    i.box((0.5, 0.16, 0.15), (-0.55 + s * 0.4, -0.77, 1.42), "darkred", rot=(0, s * 24, 0), bevel=0.05)
i.tube([(-0.8, -0.74, 0.36), (-0.55, -0.8, 0.5), (-0.3, -0.74, 0.36)], 0.07, color="black", sides=6, steps=3)
i.lathe([(0, -0.17), (0.12, -0.1), (0.14, 0), (0.07, 0.15), (0, 0.27)], (-1.02, -0.72, 0.5), "sky", rot=(0, 0, 0), sides=8, smooth=80)

# LOST sign round its neck
S = Vector((-0.42, -0.98, -0.3))
i.box((1.95, 0.14, 0.8), S, "tan", rot=(-6, 5, 0), bevel=0.05)
L = [(-.5, .5), (-.5, -.5), (.5, -.5), (.5, -.15), (-.1, -.15), (-.1, .5)]
O = [(-.5, .5), (-.5, -.5), (.5, -.5), (.5, .5), (-.02, .5), (-.02, .2), (.15, .2), (.15, -.2), (-.15, -.2), (-.15, .2), (-.03, .2), (-.03, .5)]
Z = [(-.5, .5), (-.5, -.15), (.13, -.15), (.13, -.23), (-.5, -.23), (-.5, -.5), (.5, -.5), (.5, .13), (-.13, .13), (-.13, .22), (.5, .22), (.5, .5)]
T = [(-.5, .5), (-.5, .16), (-.18, .16), (-.18, -.5), (.18, -.5), (.18, .16), (.5, .16), (.5, .5)]
for k, g in enumerate((L, O, Z, T)):
    u = (k - 1.5) * 0.44
    i.plate([(x * 0.36, z * 0.52) for x, z in g], 0.1, S + Vector((u, -0.075, -u * 0.087)), "black", rot=(-6, 5, 0), bevel=0, shade=False)
for s in (-1, 1):
    i.tube([(-0.42 + s * 0.8, -0.93, -s * 0.07 + 0.03), (-0.5 + s * 0.84, -0.4, 0.3), (-0.5 + s * 0.8, 0.1, 0.5), (-0.5 + s * 0.52, 0.62, 0.55), (-0.5, 0.82, 0.56)],
           0.065, color="wood", sides=6, steps=3)
i.finish()
