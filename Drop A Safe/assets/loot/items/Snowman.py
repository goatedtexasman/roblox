import math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Item

i = Item("Snowman", size=3.9)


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

# He is melting, and does not care
i.lathe([(0, -1.92), (1.5, -1.92), (1.62, -1.84), (1.4, -1.76), (0, -1.74)], (0.05, 0, 0), "sky", sides=16, smooth=60)
i.ball((2.5, 2.4, 2.1), (0, 0, -0.9), "white")
i.ball((1.85, 1.8, 1.7), (0, 0, 0.72), "white")

# Swim ring with fat stripes
R, r, n = 1.2, 0.33, 20
i.torus(R, r, (0, 0, -0.62), "hotpink", rot=(5, -6, 0), sides=n, ring=8)
for k in range(5):
    a = math.radians(72 * k + 18)
    i.tube([(R * math.cos(a + d) * 1.0, R * math.sin(a + d) * 1.0, 0) for d in (-0.2, 0, 0.2)], r + 0.035,
           (0, 0, -0.62), "yellow", rot=(5, -6, 0), sides=8, steps=1)

# Face
g = -0.9
for s in (-1, 1):
    i.plate([(-0.36, 0.24), (0.36, 0.24), (0.36, -0.02), (0.2, -0.26), (-0.2, -0.26), (-0.36, -0.02)], 0.26,
            (s * 0.41, g + 0.05, 0.92), "black", bevel=0.08, segments=1, rot=(0, 0, s * 12))
    i.box((0.3, 0.05, 0.09), (s * 0.41 - 0.1, g - 0.095, 1.03), "sky", rot=(0, -30, s * 12), bevel=0, shade=False)
    i.box((0.13, 0.95, 0.15), (s * 0.81, -0.4, 1.08), "black", rot=(0, 0, s * -4), bevel=0)
i.box((0.4, 0.22, 0.15), (0, g, 1.08), "black", bevel=0.05, segments=1)
i.cyl(0.2, 1.0, (0.06, -1.25, 0.64), "orange", rot=(94, 0, 6), top=0.05, sides=10, bevel=0)
for x, z in ((-0.5, 0.52), (-0.3, 0.3), (0, 0.2), (0.3, 0.3), (0.5, 0.52)):
    y = -0.9 * math.sqrt(1 - (x / 0.92) ** 2 - ((z - 0.72) / 0.85) ** 2)
    i.ball((0.19, 0.16, 0.18), (x, y, z), "charcoal", detail=1, smooth=0)

# Straw hat, tipped back at a holiday angle
hat = dict(rot=(-10, 9, 0), at=(0.05, 0.08, 1.38))
i.lathe([(0, 0.0), (0.85, -0.02), (1.38, -0.1), (1.5, 0.02), (1.38, 0.08), (0.8, 0.14), (0.74, 0.55), (0.5, 0.74), (0, 0.76)],
        color="amber", sides=20, smooth=45, **hat)
i.lathe([(0.7, 0.1), (0.87, 0.1), (0.84, 0.36), (0.7, 0.38)], color="coral", sides=20, **hat)

# Stick arms. The left one carries a coconut drink.
i.tube([(0.85, 0, -0.05), (1.4, -0.1, 0.15), (1.65, -0.2, 0.75)], [0.11, 0.1, 0.09], color="brown", sides=6, steps=2)
i.tube([(1.62, -0.18, 0.62), (1.9, -0.2, 0.85)], [0.08, 0.06], color="brown", sides=6, steps=1)
i.tube([(1.55, -0.16, 0.5), (1.4, -0.25, 0.85)], [0.08, 0.06], color="brown", sides=6, steps=1)
i.tube([(-0.85, 0, -0.05), (-1.35, -0.25, -0.15), (-1.5, -0.6, 0.1)], [0.11, 0.1, 0.09], color="brown", sides=6, steps=2)
c = Vector((-1.5, -0.7, 0.35))
i.ball((0.8, 0.8, 0.7), c, "brown", detail=2)
i.cyl(0.32, 0.12, c + Vector((0, 0, 0.3)), "cream", sides=12, bevel=0.03, segments=1)
i.tube([c + Vector((0.1, 0, 0.2)), c + Vector((0.16, -0.02, 0.75)), c + Vector((0.38, -0.05, 0.85))], 0.065, color="hotpink", sides=6, steps=2)
i.cyl(0.42, 0.25, c + Vector((-0.24, 0.05, 0.8)), "teal", top=0, sides=8, rot=(0, -22, 0), bevel=0, smooth=0)
i.tube([c + Vector((-0.1, 0.03, 0.2)), c + Vector((-0.24, 0.05, 0.8))], 0.06, color="cream", sides=5, steps=1)
trim(i)
i.finish()
