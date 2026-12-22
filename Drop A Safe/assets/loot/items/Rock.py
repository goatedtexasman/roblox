import math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Item

i = Item("Rock", size=3.3)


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


def boulder(cuts, size, at, color, bevel=0.1, rot=(0, 0, 0)):
    """A block chiselled by planes (normal x, y, z, distance)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=6)
    for x, y, z, d in cuts:
        n = Vector((x, y, z)).normalized()
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                   plane_co=n * d, plane_no=n, clear_outer=True)
        edges = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if len(edges) > 2: bmesh.ops.contextual_create(bm, geom=edges)
    return i._mesh(bm, at, rot, size, color=color, bevel=bevel, segments=2, smooth=50)


def lid(size, at, color, rot):
    """Top half of a ball: a heavy eyelid."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                               plane_co=(0, 0, 0), plane_no=(0, 0, -1), clear_outer=True)
    bmesh.ops.contextual_create(bm, geom=[e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    return i._mesh(bm, at, rot, size, color=color, smooth=60)


# Body: lopsided boulder, wide at the bottom, with a flat front for the face
boulder([(0, -1, 0.12, 1.12), (0, 1, 0.25, 1.15), (0, 0, -1, 1.1), (0.2, 0.05, 1, 1.24),
         (1, -0.05, 0.38, 1.45), (-1, 0.05, 0.2, 1.55),
         (1, -1, 0.1, 1.55), (-1, -1, 0.15, 1.6), (1, 1, 0.3, 1.5), (-1, 1, 0.2, 1.5),
         (1, 0, 1, 1.5), (-1, -0.1, 1, 1.62), (0.1, -1, 1.2, 1.42), (0, 1, 1, 1.4),
         (1, -0.3, -1, 1.62), (-1, 0, -1, 1.65), (0, -1, -1, 1.42), (0, 1, -1, 1.45),
         (0.8, -1, 1, 1.52), (-0.8, 1, 1, 1.5)], (1, 1, 1), (0, 0, 0), "rock", bevel=0.13)
# a chip broken off, and two stubby feet
boulder([(1, 0.2, 0.2, 0.5), (-1, 0, 0.3, 0.5), (0, -1, 0.3, 0.45), (0, 1, 0.2, 0.5), (0, 0, 1, 0.42), (0, 0, -1, 0.4),
         (1, -1, 1, 0.6), (-1, -1, 1, 0.6)], (1, 1, 1), (1.5, 0.35, -0.72), "darkrock", bevel=0.08, rot=(0, 0, 20))
for s in (-1, 1):
    i.ball((0.78, 0.8, 0.5), (s * 0.62, -0.95, -0.86), "darkrock", detail=2, rot=(0, 0, s * -12))

# Face: heavy brow, half-shut eyes, huge pout
i.eyes(0.5, -1.13, 0.2, 0.68, look=(0.25, -0.35))
for s in (-1, 1):
    lid((0.8, 0.5, 0.86), (s * 0.5, -1.13, 0.24), "rock", (0, s * -14, 0))
    i.box((1.1, 0.5, 0.34), (s * 0.52, -1.15, 0.63), "darkrock", rot=(8, s * -22, s * -6), bevel=0.1, segments=1)
i.tube([(-0.62, -1.2, -0.72), (-0.35, -1.28, -0.46), (0.05, -1.3, -0.38), (0.42, -1.28, -0.5), (0.62, -1.18, -0.78)],
       [0.07, 0.11, 0.12, 0.11, 0.07], color="charcoal", sides=8, steps=3)
i.ball((0.72, 0.36, 0.26), (0.02, -1.14, -0.68), "grey", detail=2)

# Moss hair and one annoyingly cheerful flower
i.ball((1.75, 1.6, 0.85), (-0.25, 0.08, 1.12), "green", rot=(0, 11, 0), detail=3)
i.ball((0.8, 0.75, 0.5), (-1.08, 0.0, 0.88), "green", rot=(0, -40, 0), detail=2)
i.ball((0.6, 0.65, 0.5), (-0.35, -0.72, 1.0), "green", rot=(35, 0, 0), detail=2)
i.ball((0.7, 0.9, 0.5), (0.0, 0.85, 0.85), "green", rot=(-35, 0, 0), detail=2)
i.tube([(0.2, 0.05, 1.25), (0.26, 0, 1.6), (0.4, -0.08, 1.85)], 0.075, color="darkgreen", sides=6, steps=2)
f = Vector((0.42, -0.14, 1.95))
for k in range(5):
    a = math.radians(90 + 72 * k)
    i.ball((0.32, 0.16, 0.32), f + Vector((0.23 * math.cos(a), 0, 0.23 * math.sin(a))), "pink", detail=1, smooth=80)
i.ball((0.28, 0.26, 0.28), f, "yellow", detail=2)
trim(i)
i.finish()
