from kit import Item
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy, bmesh, math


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


i = Item("Sock", size=3.8)

# One fat L: leg, heel, foot kicked out to the right
sock = i.tube([(-0.62, 0, 1.75), (-0.5, 0, 0.8), (-0.52, 0, -0.35), (-0.05, 0, -1.2), (0.85, 0, -1.38), (1.35, 0, -1.33)],
              [0.72, 0.78, 0.8, 0.82, 0.74, 0.7], color="white", sides=16, steps=3)
i.tube([(1.0, 0, -1.37), (1.1, 0, -1.36), (1.4, 0, -1.32), (1.68, 0, -1.28), (1.92, 0, -1.23), (2.07, 0, -1.2), (2.13, 0, -1.18)],
       [0.70, 0.79, 0.79, 0.71, 0.5, 0.25, 0.03], color="red", sides=16, steps=1)                                   # toe
i.ball((1.36, 1.4, 1.36), (-0.6, 0, -1.06), "red")   # heel, bulging out

# Fat ribbed cuff, open at the top and slumped to one side
i.lathe([(0.74, -0.42), (0.92, -0.34), (0.94, -0.05), (0.86, 0.02), (0.96, 0.09), (0.96, 0.36), (0.84, 0.46),
         (0.68, 0.38), (0.64, 0.05), (0, 0.0)], (-0.66, 0, 1.95), "red", rot=(4, -9, 0), sides=15, smooth=50)
i.cyl(0.67, 0.1, (-0.655, 0, 2.05), "darkred", rot=(4, -9, 0), bevel=0, sides=18, shade=False)

# Abandoned face
i.eyes(0.36, -0.66, 0, 0.56, look=(0.0, 0.5))
for o in i.pieces[-6:]: o.location += Vector((-0.55, 0, 0.98))
for s in (-1, 1):
    i.box((0.5, 0.16, 0.15), (-0.55 + s * 0.36, -0.74, 1.42), "darkred", rot=(0, s * 24, 0), bevel=0.05, segments=1)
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
           0.065, color="wood", sides=5, steps=2)
cull(i)
i.finish()
