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


i = Item("Sandwich", size=3.9)

# Toast outline seen from the front: square body, two bumps on top
half = [(0.0, 1.16), (0.4, 1.32), (0.85, 1.32), (1.24, 1.12), (1.38, 0.78), (1.26, 0.46), (1.14, 0.25), (1.14, -0.5), (1.14, -1.1), (0.95, -1.3), (0.4, -1.32)]
toast = half + [(0, -1.32)] + [(-x, z) for x, z in half[:0:-1]]


def soggy(x, y, z):
    """Everything sags: fat bottom, slumped to the side, one top corner flopped forward."""
    x *= 1 + 0.10 * max(0, -z) ** 1.5
    t = max(0, (-0.75 * x + z) - 1.1)
    y -= 0.42 * t * t + 0.10 * t
    z -= 0.42 * t * t
    y -= 0.05 * (z + 1.3) ** 2 * 0.6
    return x + 0.05 * (z + 1.3) ** 1.0, y, z


def layer(y, h, scale, color, wave=0, waves=8, dense=1, face=False, thin=False, z0=0, smooth=50, seed=0):
    pts = []
    for k in range(len(toast)):
        a, b = toast[k], toast[(k + 1) % len(toast)]
        for s in range(dense): pts.append((a[0] + (b[0] - a[0]) * s / dense, a[1] + (b[1] - a[1]) * s / dense))
    n = len(pts); bm = bmesh.new(); rings = []
    prof = ((0, -h / 2), (0.55, -h / 2), (0.92, -h / 2), (1, -h * 0.22), (1, h * 0.22), (0.92, h / 2), (0.55, h / 2), (0, h / 2)) if face else \
           ((0.8, -h / 2), (0.95, -h / 2), (1, 0), (0.95, h / 2), (0.8, h / 2))
    if thin: prof = ((0.82, -h / 2), (1, -h * 0.3), (1, h * 0.3), (0.82, h / 2))   # pressed between neighbours
    if color == "ham": prof = ((0.82, -h / 2), (1, 0), (0.82, h / 2))
    if face: prof = [(k, dy * face) for k, dy in prof[:4]]           # face: which way it looks, 1 front, -1 back
    for k, dy in prof:
        ring = []
        for j, (x, z) in enumerate(pts if k else [(0, 0)]):
            w = wave * k ** 3 * math.sin(2 * math.pi * waves * j / n + seed)
            q = k * scale * (1 + 0.35 * w)
            ring.append(bm.verts.new(soggy(x * q, y + dy + w, z * q + z0)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            bm.faces.new(list(dict.fromkeys([a[j % len(a)], a[(j + 1) % len(a)], b[(j + 1) % len(b)], b[j % len(b)]])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.dot(f.calc_center_median() - Vector((0, y, 0))) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    parts = [(color, None)]
    if face:   # water soaking up from the bottom, higher towards the sides
        lines = [(-0.42, -0.62), (0.3, -0.5)]
        for a, b in lines:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, b), plane_no=(-a, 0, 1), dist=1e-4)
        parts = [(color, False), ("tan", True)]
    for col, wet in parts:
        b2 = bm.copy()
        if wet is not None:
            bmesh.ops.delete(b2, geom=[f for f in b2.faces if any(f.calc_center_median().z < a * f.calc_center_median().x + b for a, b in lines) != wet], context="FACES")
        me = bpy.data.meshes.new("layer"); b2.to_mesh(me); b2.free()
        o = i.add(bpy.data.objects.new("layer", me), col, smooth=smooth)
    bm.free()
    return o


layer(-0.42, 0.42, 1.0, "wood")
layer(-0.48, 0.42, 0.87, "cream", face=1)
layer(-0.13, 0.17, 1.08, "cheese", thin=True)
layer(0.03, 0.17, 1.02, "ham", thin=True)
layer(0.18, 0.16, 1.10, "lettuce", wave=0.09, waves=7, thin=True)
layer(0.48, 0.42, 1.0, "wood")
layer(0.54, 0.42, 0.87, "cream", face=-1)

# Puddle
i.lathe([(0, 0.0), (1.72, 0.0), (1.82, 0.08), (1.66, 0.18), (0, 0.2)], (0.05, -0.12, -1.42), "sky", sides=18)

# Olives for eyes, too tired to care
for s in (-1, 1):
    x, y, z = 0.12 + s * 0.45, -0.88, 0.42
    i.lathe([(0.37 * math.sin(a), -0.37 * math.cos(a)) for a in (math.pi * k / 6 for k in range(7))], (x, y, z), "green", sides=10, smooth=80)
    i.lathe([(0.42 * math.sin(a), 0.42 * math.cos(a)) for a in (math.pi * k / 9 for k in range(5))] + [(0.33, 0.05)], (x, y, z), "darkgreen",
            rot=(6, s * 22, 0), sides=10, smooth=60)
    i.ball((0.46, 0.24, 0.48), (x, y - 0.29, z - 0.07), "red", detail=2)
    i.ball((0.27, 0.15, 0.31), (x - 0.01, y - 0.39, z - 0.1), "black", detail=2, shade=False)
    i.ball(0.1, (x - 0.06, y - 0.46, z - 0.03), "white", detail=1, shade=False)

# Mouth and a ham tongue hanging out of it
i.tube([(-0.38, -0.76, -0.24), (-0.1, -0.79, -0.13), (0.34, -0.79, -0.13), (0.62, -0.77, -0.24)], 0.075, color="darkbrown", sides=6, steps=1)
bm = bmesh.new(); rings = []
for y, z, w in ((-0.68, -0.16, 0.26), (-0.86, -0.17, 0.28), (-0.98, -0.32, 0.3), (-1.0, -0.6, 0.31), (-0.97, -0.82, 0.24), (-0.95, -0.93, 0.08)):
    k = min(len(rings) / 3, 1) * math.pi / 2
    rings.append([bm.verts.new((0.2 + w * math.cos(q), y - math.sin(k) * 0.1 * math.sin(q), z + math.cos(k) * 0.1 * math.sin(q)))
                  for q in (2 * math.pi * j / 8 for j in range(8))])
for a, b in zip(rings, rings[1:]):
    for j in range(8): bm.faces.new((a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]))
bm.faces.new(rings[0]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("tongue"); bm.to_mesh(me); bm.free()
i.add(bpy.data.objects.new("tongue", me), "ham", smooth=70)

# Drips
for x, y, z in ((-1.32, -0.35, 0.3), (1.42, -0.3, 0.12), (-0.62, -0.74, -0.5), (0.9, -0.76, -0.55)):
    i.lathe([(0, -0.24), (0.12, -0.16), (0.14, -0.04), (0.06, 0.18), (0, 0.32)], (x, y, z), "sky", sides=6, smooth=80)
cull(i)
i.finish()
