import math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Item

i = Item("Cactus", size=3.8)


def trim(item):
    """Drop faces buried inside other pieces: nobody sees them, and they cost triangles."""
    bpy.context.view_layer.update()
    dg, solid = bpy.context.evaluated_depsgraph_get(), []
    for o in item.pieces:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        solid.append((o, me, BVHTree.FromPolygons([o.matrix_basis @ v.co for v in me.vertices],
                                                  [p.vertices[:] for p in me.polygons])))
    ray = Vector((0.31, 0.52, 0.795)).normalized()

    def inside(p, tree):
        n, q = 0, p
        while n < 40:
            hit = tree.ray_cast(q, ray)[0]
            if hit is None: break
            n, q = n + 1, hit + ray * 1e-4
        return n % 2 == 1

    for o, me, _ in solid:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        mat, gone = o.matrix_basis, set()
        for other, _, tree in solid:
            if other is o or other["kind"] == "glass": continue
            deep = {v for v in bm.verts if inside(mat @ v.co, tree)}
            gone |= {f for f in bm.faces if all(v in deep for v in f.verts) and inside(mat @ f.calc_center_median(), tree)}
        bmesh.ops.delete(bm, geom=list(gone), context="FACES")
        out = bpy.data.meshes.new("piece"); bm.to_mesh(out); bm.free()
        o.modifiers.clear(); o.data = out

# Pot
i.lathe([(0, -1.95), (0.78, -1.95), (0.86, -1.88), (1.05, -1.1), (0, -1.1)], color="terracotta", sides=20)
i.lathe([(0.9, -1.2), (1.18, -1.2), (1.22, -1.12), (1.22, -0.86), (1.15, -0.8), (0.95, -0.82), (0.92, -0.95), (0, -0.95)],
        color="darkorange", sides=20)
i.lathe([(0, -0.84), (0.6, -0.84), (0.98, -0.98)], color="darkbrown", sides=16)

# Body: fat, ribbed, round on top
def ribbed(prof, ribs, depth, at, color):
    bm = bmesh.new(); n = ribs * 3; rings = []
    for r, z in prof:
        rings.append([bm.verts.new(((r * (1 + (depth if k % 3 else -depth))) * math.cos(2 * math.pi * k / n),
                                    (r * (1 + (depth if k % 3 else -depth))) * math.sin(2 * math.pi * k / n), z)) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    v = bm.verts.new((0, 0, prof[-1][1] + 0.04))
    for k in range(n): bm.faces.new((v, rings[-1][k], rings[-1][(k + 1) % n]))
    bm.faces.new(rings[0])
    return i._mesh(bm, at, (0, 0, 0), (1, 1, 1), color=color, smooth=45)

ribbed([(0.72, -1.0), (0.86, -0.4), (0.92, 0.3), (0.88, 0.85), (0.7, 1.25), (0.38, 1.5), (0.12, 1.56)], 9, 0.045, (0, 0, 0), "green")

# Arms thrown wide open
for s in (-1, 1):
    up = 0.15 if s > 0 else 0
    i.tube([(s * 0.6, 0, 0.0), (s * 1.3, -0.3, 0.0 + up), (s * 1.8, -0.72, 0.32 + up), (s * 1.98, -0.95, 0.85 + up), (s * 2.02, -1.0, 1.1 + up)],
           [0.36, 0.36, 0.35, 0.31, 0.1], color="green", sides=10, steps=2)
    i.tube([(s * 1.8, -0.75, 0.45 + up), (s * 1.5, -0.98, 0.72 + up), (s * 1.44, -1.02, 0.88 + up)], [0.2, 0.17, 0.05], color="green", sides=7, steps=2)
    # spines, so you know what the hug costs
    for x, y, z, rx, ry in ((1.2, -0.2, 0.4, 0, 0), (1.45, -0.72, 0.08, 80, 0), (2.18, -0.72, 0.42, 0, 90), (1.95, -0.42, 0.7, -80, 0)):
        i.cyl(0.12, 0.32, (s * x, y, z + up), "cream", rot=(rx, s * ry, 0), top=0.02, sides=5, bevel=0, smooth=0)
for az, z, r in ((-160, 0.75, 0.93), (-20, 0.75, 0.93), (-140, -0.45, 0.9), (-40, -0.45, 0.9), (60, 0.9, 0.9), (120, 0.9, 0.9), (90, 0.3, 0.97), (50, -0.35, 0.9), (130, -0.35, 0.9)):
    a = math.radians(az)
    i.cyl(0.12, 0.32, (r * math.cos(a), r * math.sin(a), z), "cream", rot=(0, 90, az), top=0.02, sides=5, bevel=0, smooth=0)

# Face: hopeful
i.eyes(0.4, -0.84, 0.62, 0.5, look=(0, 0.25))
for s in (-1, 1):
    i.ball((0.32, 0.16, 0.22), (s * 0.62, -0.7, 0.2), "pink", detail=2, rot=(0, 0, s * 38))
i.plate([(-0.34, 0.12), (0.34, 0.12), (0.27, -0.14), (0.1, -0.3), (-0.1, -0.3), (-0.27, -0.14)], 0.2, (0, -0.9, 0.18), "forest", bevel=0.05, segments=1)
i.ball((0.34, 0.16, 0.2), (0, -0.96, -0.02), "coral", detail=2)

# Flower on top, heart on the pot
f = Vector((0.2, -0.05, 1.62))
for k in range(5):
    a = math.radians(72 * k)
    i.ball((0.46, 0.34, 0.2), f + Vector((0.27 * math.cos(a), 0.27 * math.sin(a), 0.04)), "hotpink", rot=(0, -25, 72 * k), detail=2)
i.ball((0.3, 0.3, 0.26), f + Vector((0, 0, 0.12)), "yellow", detail=2)
h = [(0, -0.3), (-0.3, 0.0), (-0.33, 0.17), (-0.2, 0.29), (-0.06, 0.26), (0, 0.16), (0.06, 0.26), (0.2, 0.29), (0.33, 0.17), (0.3, 0.0)]
i.plate(h, 0.16, (0, -0.99, -1.5), "hotpink", rot=(12, 0, 0), bevel=0.04, segments=1)
trim(i)
i.finish()
