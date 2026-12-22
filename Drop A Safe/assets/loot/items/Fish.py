import math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Item

i = Item("Fish", size=3.8)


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


def lid(size, at, color, rot):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                               plane_co=(0, 0, 0), plane_no=(0, 0, -1), clear_outer=True)
    bmesh.ops.contextual_create(bm, geom=[e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    return i._mesh(bm, at, rot, size, color=color, smooth=60)


# Body: fat upright fish, tail swinging out behind
i.ball((2.0, 1.9, 2.75), (0, 0, 0.1), "orange", rot=(-10, 0, 0))
i.tube([(0, 0.35, -0.55), (0, 1.0, -0.5), (0, 1.45, -0.1)], [0.72, 0.42, 0.24], color="orange", sides=10, steps=2)
fin = [(-0.28, 0), (-0.95, 0.75), (-0.85, 1.2), (-0.35, 1.1), (0, 0.78), (0.35, 1.1), (0.85, 1.2), (0.95, 0.75), (0.28, 0)]
i.plate(fin, 0.24, (0, 1.38, -0.12), "amber", rot=(-28, 0, 0), bevel=0.09, segments=1)
# Dorsal fin, combed back like office hair (a plate turned to run front to back)
i.plate([(-0.75, 0), (-0.55, 0.62), (-0.2, 0.42), (0.1, 0.7), (0.4, 0.4), (0.8, 0.45), (1.15, -0.55), (0.6, -0.6)],
        0.24, (0, 0.18, 1.25), "amber", rot=(0, 0, 90), bevel=0.08, segments=1)

# Face: tired eyes, big fish lips
i.eyes(0.52, -0.62, 0.88, 0.66, look=(0, -0.25))
for s in (-1, 1):
    lid((0.78, 0.5, 0.86), (s * 0.52, -0.62, 0.93), "darkorange", (0, s * 11, 0))
i.torus(0.27, 0.13, (0, -1.0, 0.32), "coral", rot=(84, 0, 0), sides=14, ring=6)
i.ball((0.5, 0.2, 0.42), (0, -0.96, 0.32), "darkred", detail=2)

# Collar and tie
i.lathe([(0.86, -0.12), (1.06, -0.16), (1.1, 0.02), (0.98, 0.14), (0.86, 0.12)], (0, 0.02, -0.28), "white", sides=20, rot=(4, 0, 0))
for s in (-1, 1):
    i.plate([(0, 0.16), (s * 0.72, 0.2), (s * 0.55, -0.32), (s * 0.12, -0.18)], 0.16, (s * 0.04, -1.07, -0.3), "white",
            rot=(-6, 0, s * 14), bevel=0.05, segments=1)
i.box((0.36, 0.26, 0.32), (0, -1.16, -0.38), "darkblue", bevel=0.07, segments=1, taper=1.25)
i.plate([(-0.15, 0), (-0.32, -0.68), (0, -0.96), (0.32, -0.68), (0.15, 0)], 0.2, (0, -1.1, -0.48), "blue", rot=(9, 0, 5), bevel=0.06, segments=1)

# Work shoes
for s in (-1, 1):
    i.tube([(s * 0.45, 0, -1.0), (s * 0.48, -0.02, -1.55)], 0.2, color="orange", sides=8, steps=1)
    i.ball((0.6, 0.95, 0.46), (s * 0.5, -0.18, -1.62), "charcoal", detail=2, rot=(0, 0, s * 10))

# Fin arms: one on the briefcase, one waving at the boss
i.tube([(0.85, 0, -0.1), (1.35, -0.05, -0.2), (1.55, -0.08, -0.62)], [0.24, 0.22, 0.2], color="amber", sides=8, steps=2)
i.plate([(0, -0.22), (0.62, -0.1), (0.95, 0.3), (0.72, 0.42), (0.7, 0.72), (0.42, 0.62), (0.2, 0.78), (-0.05, 0.3)],
        0.26, (-0.8, 0, -0.1), "amber", rot=(0, 0, 180), bevel=0.09, segments=1)
i.torus(0.24, 0.085, (1.55, -0.08, -0.78), "darkbrown", rot=(90, 0, 90), sides=12, ring=6)
i.box((0.5, 1.5, 1.0), (1.55, -0.08, -1.36), "brown", bevel=0.1, segments=1)
i.box((0.56, 1.56, 0.14), (1.55, -0.08, -1.18), "darkbrown", bevel=0)
for y in (-0.48, 0.32):
    i.box((0.64, 0.24, 0.26), (1.55, y, -1.18), "gold", bevel=0.05, segments=1)
trim(i)
i.finish()
