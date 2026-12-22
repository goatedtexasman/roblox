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


def cull(i):
    """Throw away triangles buried inside other solid pieces, so the budget goes to what shows."""
    from kit import Matrix
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); solid = []
    new = [bpy.data.meshes.new_from_object(o.evaluated_get(dg)) for o in i.pieces]
    for o, me in zip(i.pieces, new):
        o.modifiers.clear(); o.data = me
        bm = bmesh.new(); bm.from_mesh(me)
        closed = all(e.is_manifold for e in bm.edges); bm.free()
        solid.append(BVHTree.FromPolygons([o.matrix_basis @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons]) if closed else None)

    def inside(t, p):
        d = Vector((0.31, 0.22, 0.92)).normalized(); q, n = p, 0
        while True:
            hit = t.ray_cast(q, d)
            if hit[0] is None: break
            n += 1; q = hit[0] + d * 1e-4
        return n % 2 == 1 and t.find_nearest(p)[3] > 0.012

    for a, o in enumerate(i.pieces):
        bm = bmesh.new(); bm.from_mesh(o.data); gone = set()
        for b, t in enumerate(solid):
            if a == b or t is None: continue
            deep = {v for v in bm.verts if inside(t, o.matrix_basis @ v.co)}
            gone |= {f for f in bm.faces if all(v in deep for v in f.verts) and inside(t, o.matrix_basis @ f.calc_center_median())}
        if gone and len(gone) < len(bm.faces):
            bmesh.ops.delete(bm, geom=list(gone), context="FACES"); bm.to_mesh(o.data)
        bm.free()


i = Item("Banana", size=3.8)

# Upright C, like it is holding its ribs
ban = i.tube([(0.5, 0, -1.55), (0.1, 0, -1.1), (-0.3, 0, -0.4), (-0.38, 0, 0.4), (-0.1, 0, 1.15), (0.4, 0, 1.75), (0.72, 0, 2.0)],
             [0.3, 0.62, 0.8, 0.82, 0.68, 0.36, 0.2], color="yellow", sides=12, steps=3)
i.tube([(0.6, 0, 1.9), (0.9, 0, 2.15), (1.02, 0, 2.5)], [0.22, 0.17, 0.25], color="brown", sides=8, steps=3)

# Bruises all round
for x, z, a, b, sd, dy in ((-0.78, -0.3, .2, .26, 1, 1), (0.42, -1.05, .15, .19, 2, 1), (0.0, 1.35, .2, .14, 5, 1),
                           (-0.4, 0.5, .34, .26, 3, -1), (-0.1, -0.6, .22, .3, 4, -1), (0.1, 1.2, .16, .2, 6, -1)):
    decal(i, ban, blob(a, b, 11, 0.14, sd), (x, 0, z), "crust", d=(0, dy, 0), fine=False)
decal(i, ban, blob(.3, .2, 11, 0.14, 9), (0, 0, 0.15), "crust", d=(1, 0, 0))

# The shiner
decal(i, ban, blob(0.38, 0.45, 14, 0.06, 7), (-0.06, -0.8, 0.48), "purple", d=(-0.22, 1, 0), lift=0.05)
i.eyes(0.35, -0.76, 0.5, 0.54, look=(-0.2, -0.2))
for o in i.pieces[-6:]: o.location.x -= 0.42
i.ball((0.6, 0.4, 0.42), (-0.07, -0.79, 0.68), "darkpurple", rot=(0, 14, 0), detail=2)   # swollen lid
i.box((0.52, 0.18, 0.16), (-0.78, -0.74, 0.96), "brown", rot=(0, -22, 0), bevel=0.05)
i.tube([(-0.62, -0.8, -0.06), (-0.42, -0.86, 0.02), (-0.2, -0.86, -0.06), (0.02, -0.76, 0.0)], 0.065, color="darkbrown", sides=6, steps=3)

# Crossed plasters
rect = lambda w, h: [(-w, -h * .6), (-w * .85, -h), (0, -h), (w * .85, -h), (w, -h * .6), (w, h * .6), (w * .85, h), (0, h), (-w * .85, h), (-w, h * .6)]
decal(i, ban, rect(0.42, 0.13), (-0.12, 0, -0.62), "blush", spin=40, lift=0.05)
decal(i, ban, rect(0.42, 0.13), (-0.12, 0, -0.62), "blush", spin=-50, lift=0.09)

# Head bandage
i.lathe([(0.60, -0.2), (0.70, -0.16), (0.71, 0), (0.70, 0.13), (0.56, 0.17)], (0.02, 0, 1.33), "white", rot=(0, 38, 0), sides=14, smooth=60)

# Little shoes keep it standing
for s in (-1, 1):
    i.tube([(0.3 + s * 0.2, 0, -1.2), (0.36 + s * 0.36, 0, -1.8)], 0.17, color="yellow", sides=8, steps=1)
    i.ball((0.6, 0.95, 0.45), (0.36 + s * 0.4, -0.16, -1.9), "brown", detail=2)
cull(i)
i.finish()
