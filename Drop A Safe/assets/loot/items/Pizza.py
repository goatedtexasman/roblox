from kit import Item
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy, bmesh, math, random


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


from mathutils import Matrix
i = Item("Pizza", size=4)
M = Matrix.Rotation(math.radians(-14), 4, "X") @ Matrix.Rotation(math.radians(5), 4, "Y")   # leaning back, a bit crooked


def lean(o):
    o.matrix_basis = M @ o.matrix_basis
    return o


# A big slice, tip down: base, a line of sauce, melted cheese
A = -1.75
arc = lambda r, w: [(math.sin(math.radians(a)) * r, math.cos(math.radians(a)) * r + A) for a in (-w, -w / 2, 0, w / 2, w)]
lean(i.plate([(0.14, A), (-0.14, A)] + arc(3.2, 30), 0.42, color="bread", bevel=0.08, segments=1))
lean(i.plate([(0.1, A + 0.1), (-0.1, A + 0.1)] + arc(3.1, 28.6), 0.12, (0, -0.21, 0), "darkred", bevel=0))
ch = [(0, A + 0.1), (-0.36, -1.12), (-0.5, -0.82), (-0.74, -0.4), (-0.96, 0.0), (-1.16, 0.45), (-1.46, 1.08), (-0.75, 1.3), (0, 1.38),
      (0.75, 1.3), (1.46, 1.08), (1.26, 0.62), (1.06, 0.2), (0.86, -0.22), (0.62, -0.6), (0.36, -1.1)]
lean(i.plate(ch, 0.18, (0, -0.25, 0), "cheese", bevel=0.06, segments=1))

# Fat golden crust
ang = (-38, -37.5, -34.5, -24, -12, 0, 12, 24, 34.5, 37.5, 38)
lean(i.tube([(math.sin(math.radians(a)) * 3.2, 0, math.cos(math.radians(a)) * 3.2 + A) for a in ang],
            [0.05, 0.24, 0.41, 0.46, 0.47, 0.43, 0.46, 0.47, 0.41, 0.24, 0.05], color="bread", sides=12, steps=1))

# Cupped round pepperoni
def pep(x, z, r):
    lean(i.lathe([(0, 0.04), (r * 0.78, 0.05), (r * 0.88, 0.1), (r, 0.07), (r, -0.1)], (x, -0.36, z), "red", rot=(90, 0, 0), sides=14, smooth=50))
for p in ((0.12, 0.02, 0.5), (0.82, 0.72, 0.33), (-0.02, 0.92, 0.3), (0.02, -0.88, 0.27), (-0.62, -0.12, 0.22)): pep(*p)

# The big one glows with the warning sign
i_ = (0.12, -0.42, 0.02)
lean(i.cyl(0.085, 0.09, i_, "slime", rot=(90, 0, 0), sides=10, bevel=0, glow=True))
for m in (90, 210, 330):
    fan = [(math.cos(math.radians(m + a)) * r, math.sin(math.radians(m + a)) * r) for r, aa in ((0.14, (-30, 30)), (0.38, (30, 10, -10, -30))) for a in aa]
    lean(i.plate(fan, 0.09, i_, "slime", bevel=0, glow=True))

# Glowing slime slopped over one shoulder
sl = [(-1.36, 1.2), (-0.36, 1.36), (-0.3, 0.95), (-0.42, 0.62), (-0.52, 0.56), (-0.6, 0.7), (-0.7, 0.66), (-0.74, 0.35), (-0.86, 0.22), (-0.98, 0.36), (-1.05, 0.55), (-1.2, 0.62)]
lean(i.plate(sl, 0.16, (0, -0.36, 0), "slime", glow=True, bevel=0.05, segments=1))
for x, z, r in ((-0.86, 0.24, 0.17), (-0.46, 0.62, 0.13), (-1.2, 0.55, 0.15)):
    lean(i.lathe([(0, -2.3 * r), (0.8 * r, -1.8 * r), (r, -r), (0.7 * r, r), (0, 3 * r)], (x, -0.36, z), "slime", sides=8, smooth=80, glow=True))
lean(i.tube([(-0.85, -0.36, 1.0), (-0.85, -0.42, 1.36), (-0.85, 0, 1.66), (-0.85, 0.44, 1.36), (-0.85, 0.32, 0.9), (-0.82, 0.24, 0.3)],
            [0.34, 0.36, 0.38, 0.32, 0.2, 0.24], color="slime", sides=8, steps=2, glow=True))

# Scorched underside
for x, z, a in ((-0.1, 0.35, 0.18), (0.45, 0.6, 0.15), (0.25, -0.35, 0.13), (-0.2, -0.5, 0.1)):
    lean(i.cyl(a, 0.1, (x, 0.2, z), "crust", rot=(90, 0, 0), sides=9, bevel=0))

# Glowing puddle, bubbling
i.lathe([(0, 0), (1.25, 0.0), (1.36, 0.09), (1.2, 0.2), (0.5, 0.32), (0.32, 0.55), (0, 0.62)], (-0.12, -0.25, -1.98), "slime", sides=18, glow=True)
for x, y, d in ((-0.95, -0.7, 0.46), (0.62, -1.0, 0.34), (-0.5, -1.15, 0.22)):
    i.ball(d, (x, y, -1.76), "lime", detail=2 if d > 0.3 else 1)

# One small mutation
i.tube([(0.72, 0.3, 1.5), (0.85, 0.36, 2.0)], [0.17, 0.12], color="green", sides=7, steps=1)
i.ball(0.56, (0.86, 0.3, 2.12), "white", detail=2, shade=False)
i.ball((0.28, 0.18, 0.31), (0.8, 0.05, 2.12), "black", detail=2, shade=False)
cull(i)
i.finish()
