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


i = Item("Potato", size=4)


def lumpy(o, amount, seed):
    from mathutils import noise
    for v in o.data.vertices:
        n = v.co.normalized()
        v.co += n * amount * noise.noise(n * 1.7 + Vector((seed, 0, 0)))
    return o


# Dance floor: the only light it needs
i.box((2.7, 2.3, 0.26), (0, 0, -2.1), "darkpurple", bevel=0.06, segments=1)
for a in range(3):
    for b in range(3):
        c = [("hotpink", {"glow": True}), ("cyan", {"glow": True}), ("plum", {})][(a + b) % 3]
        i.box((0.76, 0.62, 0.1), ((a - 1) * 0.84, (b - 1) * 0.7, -1.96), c[0], bevel=0, **c[1])

# White flares and platform shoes, one knee out
for x, r in ((-0.42, 12), (0.5, -16)):
    i.cyl(0.46, 0.95, (x * 1.15, 0, -1.3), "white", rot=(0, r, 0), top=0.24, sides=12, bevel=0)
    i.ball((0.52, 0.85, 0.34), (x * 1.42, -0.22, -1.76), "magenta", detail=2)

# Potato
pot = lumpy(i.ball((2.05, 1.75, 2.3), (0, 0, -0.05), "potato", rot=(0, 8, 0)), 0.22, 3)
for x, z, dy in ((0.72, -0.5, 1), (-0.6, -0.62, 1), (-0.2, -0.4, -1), (0.45, 0.0, -1)):
    decal(i, pot, blob(0.13, 0.09, 8), (x, 0, z), "potatoshade", d=(0, dy, 0), lift=0.03, fine=False)

# Afro
lumpy(i.ball((2.55, 2.2, 1.6), (0.12, 0.2, 1.15), "purple", rot=(0, 8, 0)), 0.3, 8)
for p, s in (((-0.85, -0.3, 1.05), 0.95), ((1.05, -0.2, 0.9), 0.95), ((0.1, -0.45, 1.5), 1.05), ((0.75, 0.7, 1.0), 1.05)):
    i.ball(s, p, "purple", detail=2)

# Star shades
star = lambda r: [(math.sin(k * math.pi / 5) * r * (1 if k % 2 == 0 else 0.56), math.cos(k * math.pi / 5) * r * (1 if k % 2 == 0 else 0.56)) for k in range(10)]
for x, c, a in ((-0.42, "hotpink", 10), (0.44, "cyan", -10)):
    i.plate(star(0.52), 0.16, (x, -0.95, 0.3), "white", rot=(0, a, 0), bevel=0.04, segments=1)
    i.plate(star(0.36), 0.16, (x, -1.01, 0.3), c, rot=(0, a, 0), bevel=0, glow=True)
i.box((0.3, 0.12, 0.12), (0, -0.95, 0.32), "white", bevel=0)
i.tube([(-0.32, -0.86, -0.22), (0, -0.96, -0.36), (0.34, -0.88, -0.16)], 0.075, color="darkbrown", sides=6, steps=2)

# Arms: point at the sky, hand on hip
i.tube([(0.85, 0, 0.0), (1.35, -0.1, 0.5), (1.55, -0.15, 1.3)], [0.24, 0.22, 0.19], color="potato", sides=7, steps=2)
i.ball(0.5, (1.57, -0.15, 1.45), "potato", detail=2)
i.tube([(1.6, -0.15, 1.55), (1.67, -0.15, 2.0), (1.69, -0.15, 2.1), (1.7, -0.15, 2.13)], [0.14, 0.13, 0.09, 0.02], color="potato", sides=7, steps=1)
i.tube([(-0.85, 0, 0.0), (-1.45, -0.05, -0.2), (-0.95, -0.3, -0.72)], [0.24, 0.21, 0.19], color="potato", sides=7, steps=3)
# Medallion
bv = BVHTree.FromPolygons([pot.matrix_basis @ v.co for v in pot.data.vertices], [p.vertices[:] for p in pot.data.polygons])
def skin(x, z, y=-1.2):
    p, n, _, _ = bv.find_nearest(Vector((x, y, z)))
    return p + n * 0.045
i.tube([skin(*q) for q in ((-1.3, 0.75, -0.1), (-1.3, 0.3, -0.45), (-1.25, 0.05, -0.8), (-1.05, -0.25), (-0.75, -0.45), (-0.38, -0.72), (0, -0.85), (0.38, -0.72), (0.75, -0.45), (1.05, -0.25), (1.25, 0.05, -0.8), (1.3, 0.3, -0.45), (1.3, 0.75, -0.1))], 0.075, color="gold", sides=4, steps=1)
i.cyl(0.26, 0.2, skin(0, -0.9) - Vector((0, 0.06, 0)), "gold", rot=(90, 0, 0), sides=10, bevel=0.03, segments=1)
cull(i)
i.finish()
