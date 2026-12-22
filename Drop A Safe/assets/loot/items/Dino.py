import math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import Item

i = Item("Dino", size=3.8)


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


def shell(rx, rz, at, top, zig, color, rot=(0, 0, 0), sides=18, thick=0.13):
    """Bottom of an egg with a zigzag rim: outside, over the rim, then the inside."""
    bm = bmesh.new(); rings = []
    lv = [0.3, 0.64, 1.0]                      # 0 = bottom, 1 = rim
    def ring(scale, t):
        out = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            z = top + zig[k % len(zig)]
            z = -1 + (z + 1) * t
            r = math.sqrt(max(1 - z * z, 0)) if z < 0 else math.sqrt(1 - 0.75 * z * z)
            out.append(bm.verts.new((rx * scale * r * math.cos(a), rx * scale * r * math.sin(a), rz * z * (scale if t < 1 else 1))))
        return out
    s2 = 1 - thick / rx
    rings = [ring(1, t) for t in lv] + [ring(s2, t) for t in (1.0, 0.6)]
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    for r, z in ((rings[0], -rz), (rings[-1], sum(v.co.z for v in rings[-1]) / sides)):
        v = bm.verts.new((0, 0, z))
        for k in range(sides): bm.faces.new((v, r[k], r[(k + 1) % sides]))
    return i._mesh(bm, at, rot, (1, 1, 1), color=color, smooth=50)


# Golden egg he is still sitting in
E, ex, ez = Vector((0, 0.12, -0.72)), 1.32, 1.2
shell(ex, ez, E, 0.22, [0.16, -0.14, 0.1, -0.18, 0.2, -0.1], "gold")
i.lathe([(0, -0.1), (0.9, -0.1), (0.98, 0), (0.8, 0.14)], E + Vector((0, 0, -1.12)), "darkgold", sides=18)
for az, el, s in ((-62, -8, 0.42), (-118, -30, 0.5), (-20, -34, 0.36), (35, -8, 0.46), (100, -20, 0.44), (178, -26, 0.5)):
    a, e = math.radians(az), math.radians(el)
    p = E + Vector((ex * math.cos(e) * math.cos(a), ex * math.cos(e) * math.sin(a), ez * math.sin(e)))
    i.ball((s, 0.16, s), p, "lemon", rot=(-el, 0, az + 90), detail=1, smooth=0, glow=True)

# Body and tail
i.ball((1.8, 1.65, 1.9), (0, 0.1, -0.35), "green", detail=2)
i.tube([(0, 0.7, -0.1), (-0.35, 1.45, -0.05), (-1.05, 1.6, 0.3), (-1.5, 1.4, 0.95)], [0.46, 0.38, 0.23, 0.05], color="green", sides=7, steps=2)

# Big baby head with a round snout
i.ball((2.15, 1.85, 1.75), (0, -0.05, 0.95), "green")
i.ball((1.25, 0.95, 0.78), (0, -0.85, 0.56), "mint", rot=(6, 0, 0), detail=3)
i.ball((1.2, 0.5, 1.4), (0, -0.62, -0.3), "cream", detail=2, rot=(-8, 0, 0))
for s in (-1, 1):
    i.ball((0.13, 0.12, 0.13), (s * 0.17, -1.27, 0.76), "forest", detail=1)
    i.lathe([(0.19, -0.12), (0.17, 0.03), (0, 0.1)], (s * 0.8, -0.63, 0.62), "pink", rot=(90, 0, s * 45), sides=10, smooth=80)
i.tube([(-0.38, -1.17, 0.54), (-0.14, -1.31, 0.42), (0.14, -1.31, 0.42), (0.38, -1.17, 0.54)], 0.06, color="forest", sides=6, steps=2)
i.box((0.17, 0.12, 0.17), (0.15, -1.31, 0.35), "white", bevel=0, shade=False)
i.eyes(0.48, -0.84, 1.12, 0.68, look=(-0.1, 0.1))

# Hands on the rim
for s in (-1, 1):
    i.tube([(s * 0.6, -0.5, -0.15), (s * 0.72, -1.05, 0.0), (s * 0.72, -1.27, -0.18)], [0.22, 0.2, 0.2], color="green", sides=7, steps=1)
    i.ball((0.54, 0.5, 0.48), (s * 0.72, -1.27, -0.26), "green", detail=2)

# Soft spikes down the back
for y, z, h, a in ((-0.12, 1.93, 0.66, -5), (0.55, 1.68, 0.62, -42), (0.88, 0.95, 0.55, -88), (0.82, 0.3, 0.5, -95)):
    i.cyl(0.27, h, (-0.06, y + 0.08, z), "orange", rot=(a, 0, 0), top=0.05, sides=8, bevel=0)

# The other half of the egg is a hat
shell(0.8, 0.76, (0.62, 0.0, 1.47), 0.0, [0.12, -0.16, 0.2, -0.1, 0.16, -0.2], "gold", rot=(178, 38, 0), sides=12, thick=0.12)
trim(i)
i.finish()
