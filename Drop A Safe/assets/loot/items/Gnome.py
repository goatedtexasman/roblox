import math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Item

i = Item("Gnome", size=3.9)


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

# Boots and round blue body
for s in (-1, 1):
    i.ball((0.72, 1.05, 0.62), (s * 0.46, -0.28, -1.72), "darkbrown", rot=(0, 0, s * 14), detail=2)
i.lathe([(0, -1.68), (0.75, -1.66), (1.0, -1.42), (1.04, -1.05), (0.88, -0.45), (0.6, 0.0), (0, 0.05)],
        color="blue", sides=15, smooth=60)
i.lathe([(1.0, -1.18), (1.1, -1.14), (1.1, -0.9), (0.99, -0.86)], color="darkbrown", sides=15)
i.box((0.52, 0.2, 0.42), (0, -1.08, -1.02), "gold", bevel=0.07, segments=1)

# Head, flushed with rage
i.ball((1.65, 1.5, 1.35), (0, -0.05, 0.35), "skin")
ear = i.ball((0.3, 0.38, 0.5), (0.84, 0, 0.38), "skin", detail=1, smooth=80, rot=(0, 20, 0))
i.mirror(ear)
i.ball((0.62, 0.62, 0.52), (0, -0.92, 0.22), "coral", detail=2)
for s in (-1, 1):
    i.lathe([(0.2, -0.12), (0.18, 0.03), (0, 0.1)], (s * 0.57, -0.64, 0.24), "coral", rot=(90, 0, s * 32), sides=10, smooth=80)
i.eyes(0.33, -0.72, 0.55, 0.42, look=(0, -0.3), shine=False)
for s in (-1, 1):
    i.box((0.72, 0.34, 0.25), (s * 0.36, -0.86, 0.8), "white", rot=(0, s * -27, s * 14), bevel=0.1, segments=1)

# Beard: one wide slab with chunky points, moustache on top
beard = i.plate([(-0.86, 0.32), (-0.92, -0.2), (-0.72, -0.62), (-0.52, -0.5), (-0.36, -0.95), (-0.17, -0.78), (0.02, -1.18),
         (0.2, -0.78), (0.4, -0.93), (0.52, -0.48), (0.74, -0.6), (0.92, -0.2), (0.86, 0.32), (0.4, 0.05), (-0.4, 0.05)],
        0.55, (0, -0.78, 0.02), "white", rot=(6, 0, 0), bevel=0.1, segments=1)
for v in beard.data.vertices: v.co.y += 0.75 * v.co.x ** 2      # wrap it round the jaw
for s in (-1, 1):
    i.tube([(s * 0.04, -1.12, 0.02), (s * 0.4, -1.12, -0.02), (s * 0.84, -0.72, 0.22)], [0.2, 0.19, 0.05],
           color="cream", sides=6, steps=2)
i.ball((0.62, 0.34, 0.46), (0, -1.06, -0.26), "darkred", detail=1, smooth=80)
i.box((0.36, 0.12, 0.14), (0, -1.22, -0.17), "white", bevel=0, shade=False)

# Hat: huge, bent, with a rolled brim
i.torus(0.82, 0.17, (0, 0.05, 0.92), "darkred", rot=(-7, 0, 0), sides=12, ring=5)
i.tube([(0, 0.05, 0.85), (0.0, 0.1, 1.4), (0.12, 0.16, 1.95), (0.45, 0.2, 2.3), (0.95, 0.2, 2.2)],
       [0.86, 0.66, 0.4, 0.24, 0.05], color="red", sides=11, steps=2)

# Arms: one fist shaken at the world, one on the hip
i.tube([(-0.68, 0, -0.35), (-1.2, -0.05, -0.35), (-1.42, -0.2, 0.35)], [0.3, 0.29, 0.25], color="blue", sides=7, steps=2)
i.torus(0.22, 0.1, (-1.42, -0.2, 0.36), "darkblue", rot=(8, -12, 0), sides=8, ring=4)
i.box((0.6, 0.56, 0.54), (-1.46, -0.24, 0.72), "skin", rot=(8, -10, 0), bevel=0.16, segments=1)
for k in range(3):
    i.ball((0.2, 0.26, 0.36), (-1.64 + k * 0.18, -0.52, 0.82 + k * 0.03), "skin", detail=1, smooth=80)
i.box((0.46, 0.2, 0.18), (-1.38, -0.55, 0.62), "skin", rot=(0, 14, 0), bevel=0.04, segments=1)
i.tube([(0.68, 0, -0.35), (1.3, 0.02, -0.55), (1.0, -0.35, -0.98)], [0.3, 0.28, 0.23], color="blue", sides=7, steps=2)
i.ball((0.52, 0.52, 0.48), (0.93, -0.5, -1.02), "skin", detail=1)
trim(i)
i.finish()
