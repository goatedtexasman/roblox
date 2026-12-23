import math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Pet

i = Pet("Hamster", size=3.4)


def tree_of(o):
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    return BVHTree.FromPolygons([o.matrix_basis @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])


def trim(item):
    """Drop faces buried inside other pieces: nobody sees them, and they cost triangles."""
    solid = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())), tree_of(o))
             for o in item.pieces]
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
        others = [tree for other, _, tree in solid if other is not o]
        hidden = lambda p: any(inside(mat @ p, t) for t in others)
        deep = {v for v in bm.verts if hidden(v.co)}
        for f in bm.faces:
            if all(v in deep for v in f.verts):
                c = f.calc_center_median()
                if all(hidden(q) for v in f.verts for q in (c, (v.co + c) / 2)) and \
                   all(hidden((e.verts[0].co + e.verts[1].co) / 2) for e in f.edges): gone.add(f)
        bmesh.ops.delete(bm, geom=list(gone), context="FACES")
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts[:], edges=bm.edges[:])
        out = bpy.data.meshes.new("piece"); bm.to_mesh(out); bm.free()
        o.modifiers.clear(); o.data = out


def strap(target, z, half, out, color, sides=12, tilt=(0, 0), centre=(0, 0)):
    """A band that hugs `target` at height z. half(angle) = half its height, tilt = rise per stud in x, y."""
    tree, bm, rings = tree_of(target), bmesh.new(), []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        d = Vector((math.cos(a), math.sin(a), 0))
        h, ring = half(a), []
        for dz, push in ((-h, -0.12), (-h, out * 0.7), (0, out * 1.15), (h, out * 0.7), (h, -0.12)):
            zz = z + dz + tilt[0] * d.x + tilt[1] * d.y
            hit = tree.ray_cast(Vector((centre[0], centre[1], zz)) + d * 4, -d)[0]
            ring.append(bm.verts.new(hit + d * push))
        rings.append(ring)
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(5):
            bm.faces.new((a[k], b[k], b[(k + 1) % 5], a[(k + 1) % 5]))
    return i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, smooth=50)


FUR = "orange"


# Tiny legs, big flat feet
for s in (-1, 1):
    i.cyl(0.25, 0.4, (s * 0.38, -0.06, 0.36), FUR, sides=7, bevel=0)
    i.box((0.6, 0.88, 0.42), (s * 0.41, -0.14, 0.21), "ham", rot=(0, 0, s * 14), bevel=0.15, segments=1, taper=0.86, smooth=80)

# Torso: a wedge, all chest, with a cream bib
body = i.lathe([(0, 0.26), (0.62, 0.36), (0.74, 0.85), (0.88, 1.2), (0.84, 1.5), (0.5, 1.75)],
               color=FUR, sides=12, smooth=70)
for v in body.data.vertices: v.co.y *= 0.86
i.ball((1.16, 0.56, 0.96), (0, -0.56, 1.04), "cream", detail=2)

# Weight belt: wide at the back, gold buckle in front
strap(body, 0.68, lambda a: 0.17 + 0.14 * max(math.sin(a), 0), 0.12, "darkbrown")
i.box((0.56, 0.2, 0.42), (0, -0.8, 0.68), "gold", bevel=0.06, segments=1)
i.box((0.26, 0.1, 0.16), (0, -0.89, 0.68), "darkbrown", bevel=0)
star = [((0.24 if k % 2 == 0 else 0.12) * math.sin(k * math.pi / 5), (0.24 if k % 2 == 0 else 0.12) * math.cos(k * math.pi / 5)) for k in range(10)]
i.plate(star, 0.14, (0, 0.77, 0.83), "gold", rot=(-11, 0, 0), bevel=0)

# Head: wide pear with stuffed cheeks
head = i.lathe([(0, -0.8), (0.42, -0.71), (0.74, -0.47), (0.93, -0.1), (0.9, 0.26), (0.68, 0.57), (0.36, 0.74), (0, 0.8)],
               (0, -0.08, 2.24), FUR, sides=14, smooth=80)
for v in head.data.vertices:
    v.co.y *= 0.86
    v.co.x *= 1.04 - 0.18 * v.co.z
for s in (-1, 1):
    i.ball((0.8, 0.8, 0.66), (s * 0.6, -0.42, 1.86), "cream", detail=2)
    i.lathe([(0, -0.18), (0.18, -0.11), (0.23, 0.02), (0.16, 0.13), (0, 0.18)], (s * 0.18, -0.92, 1.93), "cream", sides=9, smooth=80)
    i.lathe([(0, -0.15), (0.27, -0.03), (0.25, 0.12)], (s * 0.66, 0.05, 3.0), FUR,
            rot=(90, s * 25, s * -12), sides=9, smooth=60)
    i.lathe([(0.18, -0.02), (0.13, 0.05), (0, 0.07)], (s * 0.64, -0.08, 3.0), "ham", rot=(90, s * 25, s * -12), sides=8, smooth=80)
i.ball((0.28, 0.2, 0.19), (0, -1.1, 2.07), "rose", detail=1)
i.box((0.28, 0.12, 0.26), (0, -1.0, 1.72), "white", bevel=0, taper=1.15, shade=False)
i.ball((0.56, 0.4, 0.44), (0, -0.78, 1.74), "darkred", detail=1)
i.eyes(0.36, -0.8, 2.32, 0.46, look=(0, -0.15), shine=False)
for s in (-1, 1):
    i.box((0.62, 0.3, 0.21), (s * 0.35, -0.9, 2.53), "darkbrown", rot=(0, s * -24, s * 12), bevel=0.07, segments=1)

# Headband, knotted at the back with two tails
strap(head, 2.74, lambda a: 0.13, 0.08, "red", tilt=(0.06, 0.0), centre=(0, -0.08))
i.ball((0.32, 0.28, 0.3), (0.05, 0.7, 2.72), "darkred", detail=1)
i.tube([(0.05, 0.7, 2.72), (0.32, 0.95, 2.72), (0.56, 1.05, 2.46)], [0.09, 0.16, 0.19], color="red", sides=6, steps=1, flat=0.45)
i.tube([(0.05, 0.7, 2.7), (-0.12, 0.95, 2.5), (-0.18, 1.0, 2.1)], [0.09, 0.16, 0.19], color="red", sides=6, steps=1, flat=0.45)

# Huge flexed arms, one pumped a little higher
for s, up in ((-1, 0.14), (1, 0)):
    i.ball((0.78, 0.78, 0.74), (s * 0.9, 0, 1.32), FUR, detail=2)
    i.ball((0.58, 0.62, 0.72), (s * 1.24, -0.06, 1.52), FUR, detail=2)
    i.tube([(s * 0.95, 0, 1.18), (s * 1.5, 0, 1.08), (s * 1.72, -0.06, 1.42), (s * 1.6, -0.16, 1.98 + up)],
           [0.28, 0.32, 0.33, 0.2], color=FUR, sides=7, steps=2, smooth=80)
    i.lathe([(0.27, -0.12), (0.32, 0), (0.27, 0.12)], (s * 1.61, -0.15, 1.92 + up), "red", rot=(10, s * -12, 0), sides=8, smooth=60)
    i.box((0.56, 0.54, 0.52), (s * 1.56, -0.19, 2.24 + up), "ham", rot=(8, s * -12, 0), bevel=0.14, segments=1, smooth=80)
    i.ball((0.42, 0.2, 0.2), (s * 1.5, -0.46, 2.2 + up), "ham", rot=(0, s * 14, 0), detail=1)

# Stub tail
i.ball((0.32, 0.46, 0.32), (0, 0.76, 0.42), "ham", rot=(35, 0, 0), detail=1)
trim(i)
i.finish()
