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


i = Item("Cheese", size=3.9)


def holed(outline, z0, z1, holes, color, hole_color, bevel=0.1):
    """Prism with round bites cut out of it; the inside of the bites gets its own colour."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in outline]; hi = [bm.verts.new((x, y, z1)) for x, y in outline]
    bm.faces.new(lo); bm.faces.new(hi)
    for k in range(len(lo)): bm.faces.new((lo[k], lo[k - 1], hi[k - 1], hi[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("w"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("w", me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("b", "BEVEL"); m.width, m.segments, m.angle_limit = bevel, 2, math.radians(40)
    cuts = []
    for p, r in holes:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        me = bpy.data.meshes.new("c"); bm.to_mesh(me); bm.free()
        c = bpy.data.objects.new("c", me); c.location = p; bpy.context.scene.collection.objects.link(c); cuts.append(c)
        m = o.modifiers.new("h", "BOOLEAN"); m.operation, m.object, m.solver = "DIFFERENCE", c, "EXACT"
    bpy.context.view_layer.update()
    full = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    inside = lambda f: any(all(r * 0.86 < (v.co - Vector(p)).length < r * 1.01 for v in f.verts) for p, r in holes)
    for want, col in ((False, color), (True, hole_color)):
        bm = bmesh.new(); bm.from_mesh(full)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f) != want], context="FACES")
        me = bpy.data.meshes.new("p"); bm.to_mesh(me); bm.free()
        i.add(bpy.data.objects.new("p", me), col, smooth=40)
    for c in cuts + [o]: bpy.data.objects.remove(c)


# VIP carpet
i.box((3.85, 2.65, 0.14), (-0.05, 0, -1.53), "gold", bevel=0.05, segments=1)
i.box((3.6, 2.4, 0.2), (-0.05, 0, -1.45), "red", bevel=0.06)

# Wedge: tip to the left, fat rind to the right-back
tip = (-1.8, -0.75)
rind = [(0.75, -1.0), (1.0, -0.5), (1.08, 0.1), (0.95, 0.7), (0.6, 1.15)]
holed([tip] + rind, -1.4, 0.5,
      [((-0.55, -1.02, -0.2), 0.36), ((-1.15, -0.95, -0.85), 0.24), ((0.2, -1.05, -0.85), 0.3), ((0.35, -1.0, 0.45), 0.3),
       ((-0.35, -0.1, 0.62), 0.3), ((-0.6, 0.35, -0.5), 0.36)], "cheese", "cheeseshade")

# The bodyguard: all shoulders, no neck
G = Vector((1.15, -0.85, 0))
def g(x, y, z): return (G.x + x, G.y + y, z)
for s in (-1, 1):
    i.box((0.42, 0.46, 0.7), g(s * 0.24, 0, -1.02), "charcoal", bevel=0.08, segments=1)
    i.ball((0.44, 0.7, 0.3), g(s * 0.25, -0.1, -1.24), "black", detail=2)
i.box((0.95, 0.72, 1.2), g(0, 0, -0.15), "charcoal", bevel=0.2, taper=1.38)
i.plate([(-0.24, 0.4), (0.24, 0.4), (0, -0.3)], 0.1, g(0, -0.44, 0.02), "white", rot=(7, 0, 0), bevel=0)
i.plate([(-0.09, 0.3), (0.09, 0.3), (0.12, -0.16), (0, -0.3), (-0.12, -0.16)], 0.1, g(0, -0.5, 0.02), "red", rot=(7, 0, 0), bevel=0)
i.box((0.86, 0.8, 0.86), g(0, -0.06, 0.82), "skinshade", bevel=0.24, taper=0.9)
for s in (-1, 1):
    i.plate([(-0.21, 0.15), (0.21, 0.15), (0.2, -0.05), (0.08, -0.17), (-0.08, -0.17), (-0.2, -0.05)], 0.16, g(s * 0.235, -0.49, 0.9), "black", bevel=0.04, segments=1)
    i.box((0.1, 0.5, 0.12), g(s * 0.43, -0.28, 0.99), "black", bevel=0)
    i.box((0.32, 0.14, 0.12), g(s * 0.22, -0.45, 1.13), "darkbrown", rot=(0, s * -14, 0), bevel=0.03, segments=1)
i.box((0.24, 0.12, 0.12), g(0, -0.49, 0.99), "black", bevel=0)
i.tube([g(-0.16, -0.48, 0.62), g(0.16, -0.48, 0.6)], 0.06, color="brown", sides=6, steps=1)
# finger on the earpiece
i.tube([g(0.6, 0, 0.25), g(0.98, -0.1, 0.0), g(0.72, -0.2, 0.62)], [0.27, 0.23, 0.18], color="charcoal", sides=8, steps=3)
i.ball(0.36, g(0.6, -0.18, 0.78), "skinshade", detail=2)
i.ball(0.24, g(0.45, -0.05, 0.86), "white", detail=1)
# the other hand: not one step closer
i.tube([g(-0.6, 0, 0.25), g(-0.92, -0.4, 0.05), g(-0.95, -0.9, 0.2)], [0.27, 0.24, 0.2], color="charcoal", sides=8, steps=3)
i.box((0.48, 0.2, 0.42), g(-0.95, -0.98, 0.36), "skinshade", rot=(-8, 0, 0), bevel=0.07, segments=1)
for x, a, h in ((-0.18, -14, 0.36), (0, 0, 0.42), (0.18, 14, 0.36)):
    i.box((0.15, 0.17, h), g(-0.95 + x * 1.15, -0.99, 0.68), "skinshade", rot=(-8, a, 0), bevel=0.05, segments=1)
i.box((0.15, 0.17, 0.34), g(-0.64, -0.98, 0.4), "skinshade", rot=(-8, 50, 0), bevel=0.05, segments=1)
cull(i)
i.finish()
