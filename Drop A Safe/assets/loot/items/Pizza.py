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


i = Item("Pizza", size=4)
T = -14   # leaning back, melting forward
from mathutils import Matrix
M = Matrix.Rotation(math.radians(T), 4, "X")


def lean(o):
    o.matrix_basis = M @ o.matrix_basis
    return o


# Slice, tip down, crust on top
side = lambda r: [(math.sin(math.radians(a)) * r, math.cos(math.radians(a)) * r - 1.75) for a in (-27, -14, 0, 14, 27)]
lean(i.plate([(-0.12, -1.72), (0.12, -1.72)][::-1] + side(3.25), 0.4, (0, 0, 0), "bread", bevel=0.08, segments=1))
# Slime cheese with drips over the edge
sl = [(0.0, -1.62), (-0.35, -1.0), (-0.52, -0.95), (-0.6, -0.5), (-0.95, 0.05), (-1.15, 0.0), (-1.22, 0.6), (-1.4, 1.1), (-0.7, 1.32),
      (0, 1.4), (0.7, 1.32), (1.4, 1.1), (1.2, 0.45), (1.12, 0.0), (0.92, 0.0), (0.72, -0.35), (0.5, -0.75), (0.3, -1.1)]
lean(i.plate(sl, 0.2, (0, -0.24, 0), "slime", glow=True, bevel=0.06, segments=1))
R = 3.22
pts = [(math.sin(math.radians(a)) * R, 0, math.cos(math.radians(a)) * R - 1.75) for a in (-37.5, -37, -34, -16, 0, 16, 34, 37, 37.5)]
crust = lean(i.tube(pts, [0.05, 0.22, 0.38, 0.42, 0.4, 0.43, 0.38, 0.22, 0.05], color="bread", sides=12, steps=2))
# It climbs over the crust and runs down the back
for x, e, r in ((-0.72, 0.5, 0.17), (0.42, 0.05, 0.2)):
    lean(i.tube([(x, -0.3, 1.0), (x, -0.5, 1.45), (x, 0, 1.85), (x, 0.47, 1.45), (x, 0.3, 0.95), (x, 0.24, e)], [r, r, r * 1.1, r, r * 0.8, r * 1.25],
                color="slime", sides=8, steps=2, glow=True))
for x, z, r in ((-1.27, 0.5, 0.15), (-0.98, -0.05, 0.18), (-0.6, -0.72, 0.15), (1.22, 0.4, 0.18), (0.86, -0.28, 0.14), (0.52, -0.9, 0.17)):
    lean(i.lathe([(0, -2.3 * r), (0.8 * r, -1.8 * r), (r, -r), (0.7 * r, r), (0, 3 * r)], (x, -0.24, z), "slime", sides=8, smooth=80, glow=True))
for x, z, a in ((-0.1, 0.35, 0.16), (0.3, -0.35, 0.13), (-0.25, -0.35, 0.1)):
    lean(i.cyl(a, 0.1, (x, 0.19, z), "crust", rot=(90, 0, 0), sides=9, bevel=0))

# Pepperoni laid out as the hazard sign
C = 0.42
lean(i.cyl(0.2, 0.16, (0, -0.38, C), "darkred", rot=(90, 0, 0), sides=14, bevel=0.04, segments=1))
for m in (90, 210, 330):
    fan = [(math.cos(math.radians(m + a)) * r, math.sin(math.radians(m + a)) * r) for r, aa in ((0.3, (-30, 0, 30)), (0.82, (30, 15, 0, -15, -30))) for a in aa]
    lean(i.plate(fan, 0.18, (0, -0.38, C), "darkred", bevel=0.05, segments=1))

# Puddle it is standing in, with bubbles
i.lathe([(0, 0), (1.25, 0.0), (1.36, 0.09), (1.2, 0.2), (0.5, 0.3), (0.3, 0.5), (0, 0.6)], (0, -0.2, -1.95), "slime", sides=20, glow=True)

# Three eyes. It used to have none
for x, h, s, l in ((-0.75, 2.3, 0.62, -0.3), (0.05, 2.75, 0.8, 0.0), (0.8, 2.25, 0.55, 0.3)):
    i.tube([(x * 0.9, 0.35, 1.45), (x, 0.32, h - 0.3), (x, 0.3, h)], [0.17, 0.12, 0.14], color="green", sides=8, steps=2)
    i.ball(s, (x, 0.25, h), "white", detail=2, shade=False)
    i.ball((s * 0.5, s * 0.3, s * 0.55), (x + l * 0.2, 0.25 - s * 0.42, h), "black", detail=2, shade=False)
i.finish()
