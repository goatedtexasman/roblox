import math
import bpy, bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from kit import Pet

i = Pet("Bulldog", size=3)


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
        mat, rest, seen = o.matrix_basis, [t for other, _, t in solid if other is not o], {}

        def hidden(co):
            k = co.to_tuple(5)
            if k not in seen: seen[k] = any(inside(mat @ co, t) for t in rest)
            return seen[k]
        gone = [f for f in bm.faces if all(hidden(v.co) for v in f.verts) and hidden(f.calc_center_median())
                and all(hidden((e.verts[0].co + e.verts[1].co) / 2) for e in f.edges)]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        out = bpy.data.meshes.new("piece"); bm.to_mesh(out); bm.free()
        o.modifiers.clear(); o.data = out


def trim_unseen(item):
    """Then drop faces that no camera from 35 degrees below the pet to right above it can see."""
    V, F = [], []
    for o in item.pieces:
        n = len(V); V += [o.matrix_basis @ v.co for v in o.data.vertices]
        F += [[n + k for k in p.vertices] for p in o.data.polygons]
    tree, dirs = BVHTree.FromPolygons(V, F), []
    for k in range(160):
        z = -0.57 + 1.57 * (k + 0.5) / 160; a = k * 2.39996; w = math.sqrt(1 - z * z)
        dirs.append(Vector((w * math.cos(a), w * math.sin(a), z)))
    for o in item.pieces:
        m, bm = o.matrix_basis, bmesh.new()
        bm.from_mesh(o.data)
        flip = m.determinant() < 0

        def unseen(f):
            P = [m @ v.co for v in f.verts]; c = sum(P, Vector()) / len(P)
            n = (P[1] - P[0]).cross(P[2] - P[0]).normalized() * (-1 if flip else 1)
            pts = [c] + [c.lerp(q, 0.93) for q in P] + [c.lerp((q + P[k - 1]) / 2, 0.93) for k, q in enumerate(P)] + [c.lerp(q, 0.5) for q in P]
            return not any(d.dot(n) > 0.02 and tree.ray_cast(q + n * 1e-3, d)[0] is None for q in pts for d in dirs)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if unseen(f)], context="FACES")
        bm.to_mesh(o.data); bm.free()


def shape(o, f):
    """Push the vertices of a piece around: f(co) edits co in place."""
    for v in o.data.vertices: f(v.co)
    return o


later = []


def cull(o, f):
    """Note faces nobody can see: f(centre) is True for those. They go after trim(), which needs closed pieces."""
    later.append((o, f))
    return o


def cut():
    for o, f in later:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[q for q in bm.faces if f(q.calc_center_median())], context="FACES")
        bm.to_mesh(o.data); bm.free()


def sole(o):
    """One flat face under a paw instead of a fan of small ones."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.dissolve_faces(bm, faces=[q for q in bm.faces if q.calc_center_median().z < -0.199])
    bm.to_mesh(o.data); bm.free()


def egg(size, at, sides, rings, f, rot=(0, 0, 0)):
    """An ellipsoid with few triangles, its poles along Z before rot."""
    prof = [(math.sin(math.pi * k / rings) / 2 if 0 < k < rings else 0, -math.cos(math.pi * k / rings) / 2) for k in range(rings + 1)]
    o = i.lathe(prof, at, COAT, rot, sides, smooth=80)
    def fit(c):
        for n in range(3): c[n] *= size[n]
        f(c)
    return shape(o, fit)


COAT, DARK, PALE = "storm", "darkstorm", "moon"

# Body: barrel chest, narrow hips
def barrel(c):
    k = 1 - 0.2 * max(0, -c.z)
    c.x *= k; c.y *= k
body = egg((2.0, 1.35, 2.2), (0, 0.3, 0.98), 13, 7, barrel, rot=(90, 0, 0))
i.ball((1.2, 0.9, 1.0), (0, -0.66, 0.84), PALE, detail=2)

# Legs: short, bowed, planted wide. Paws are cut flat on the ground.
for s in (-1, 1):
    i.tube([(s * 0.72, -0.35, 1.15), (s * 0.88, -0.42, 0.6), (s * 0.8, -0.45, 0.2)], [0.42, 0.36, 0.3], color=COAT, sides=7, steps=2)
    i.ball((0.72, 0.9, 0.6), (s * 0.6, 0.98, 0.55), COAT, detail=2)
    for x, y, w in ((0.84, -0.6, 0.78), (0.64, 0.95, 0.66)):
        if y < 0: paw = i.ball((w, w * 1.1, 0.56), (s * x, y, 0.2), PALE, detail=2)
        else: paw = i.lathe([(0.28, -0.2), (0.34, -0.02), (0.26, 0.2), (0.1, 0.28)], (s * x, y, 0.2), PALE, sides=9, smooth=80)
        shape(paw, lambda c: setattr(c, "z", max(c.z, -0.2)))
        sole(paw)
    for k in (-1, 1):
        i.box((0.07, 0.24, 0.2), (s * 0.84 + k * 0.13, -0.9, 0.24), DARK, rot=(24, 0, 0), bevel=0)

# Head: wide and low, heavy cheeks
def skull(c):
    c.x *= 1 - 0.22 * c.z
egg((2.24, 1.74, 1.5), (0, -0.4, 2.02), 15, 7, skull)

# Underbite: the jaw sticks out past the lips and two teeth stand up in front of them
cull(i.ball((1.38, 0.98, 0.66), (0, -1.12, 1.45), PALE, detail=2), lambda c: c.y > 0.2)
for s in (-1, 1):
    cull(i.ball((0.86, 0.72, 0.66), (s * 0.34, -1.12, 1.78), "lightgrey", rot=(0, s * 22, 0), detail=2), lambda c: c.y > 0.12)
    i.lathe([(0.15, -0.2), (0.12, 0.02), (0.07, 0.15), (0, 0.2)], (s * 0.38, -1.44, 1.67), "white", rot=(4, s * 8, 0), sides=6, smooth=80, shade=False)
cull(i.ball((0.52, 0.4, 0.34), (0, -1.4, 2.02), "black", detail=2), lambda c: c.y > 0.08)

i.eyes(0.42, -1.1, 2.24, 0.42, look=(0, -0.1))
for o in i.pieces:
    if max(o.dimensions) < 0.1: cull(o, lambda c: c.y > 0.01)       # backs of the eye shines
i.box((0.72, 0.36, 0.26), (-0.42, -1.16, 2.5), DARK, rot=(0, 24, -12), bevel=0.09, segments=1)
i.box((0.72, 0.36, 0.26), (0.42, -1.16, 2.52), DARK, rot=(0, -18, 12), bevel=0.09, segments=1)

# Ears: folded over, sticking out under the cap
for s in (-1, 1):
    i.plate([(0, 0.2), (s * 0.42, 0.26), (s * 0.62, -0.02), (s * 0.48, -0.42), (0, -0.16)], 0.3,
            (s * 0.78, -0.3, 2.42), DARK, rot=(0, 0, s * 14), bevel=0.08, segments=1)

# Guard cap, tipped to one side
visor = i.box((1.56, 0.86, 0.13), (0, -0.96, -0.04), "black", rot=(20, 0, 0), bevel=0)
bm = bmesh.new(); bm.from_mesh(visor.data)       # a curved peak instead of a board
bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1], cuts=3)
bm.to_mesh(visor.data); bm.free()
def curve(c):
    if c.y < 0: c.y += 1.0 * c.x ** 2
    c.z -= 0.25 * c.x ** 2
shape(visor, curve)
def peak(c):
    if c.z > 0.3: c.z += 0.16 * max(0, -c.y)     # taller at the front
cap = [
    visor,
    i.lathe([(0.75, -0.24), (0.75, 0.16)], color="black", sides=13),
    shape(i.lathe([(0.73, 0.1), (1.06, 0.46), (1.05, 0.58), (0.9, 0.66), (0, 0.66)], color="navy", sides=13, smooth=50), peak),
    i.plate([(-0.26, 0.26), (0.26, 0.26), (0.23, -0.08), (0, -0.32), (-0.23, -0.08)], 0.2, (0, -0.93, 0.34), "gold", rot=(35, 0, 0), bevel=0.05, segments=1),
]
tip = Matrix.Translation((0.06, -0.32, 2.78)) @ Matrix.Rotation(math.radians(7), 4, "Y") @ Matrix.Rotation(math.radians(-6), 4, "X")
bpy.context.view_layer.update()
for o in cap: o.matrix_basis = tip @ o.matrix_basis

# Spiked collar
C, R, T = Vector((0, -0.28, 1.36)), 0.94, math.radians(16)
i.lathe([(R - 0.16, -0.2), (R + 0.1, -0.17), (R + 0.17, 0), (R + 0.1, 0.17), (R - 0.16, 0.2)], C, "red", rot=(16, 0, 0), sides=13, smooth=80)
for a in (-20, 20, 60, 90, 120, 160, 200):
    a = math.radians(a)
    d = Vector((math.cos(a), math.sin(a) * math.cos(T), math.sin(a) * math.sin(T)))
    o = cull(i.cyl(0.15, 0.38, C + d * (R + 0.27), "steel", top=0, sides=5, bevel=0, smooth=0), lambda c: c.z < -0.18)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

# Padlock tag
i.tube([(-0.17, -1.24, 0.8), (-0.15, -1.25, 1.03), (0.15, -1.25, 1.03), (0.17, -1.24, 0.8)], 0.075, color="steel", sides=5, steps=1)
i.box((0.62, 0.3, 0.52), (0, -1.24, 0.62), "gold", bevel=0.09, segments=1)
cull(i.cyl(0.1, 0.1, (0, -1.4, 0.7), "black", rot=(90, 0, 0), sides=7, bevel=0), lambda c: c.z < -0.04)
i.box((0.09, 0.1, 0.2), (0, -1.4, 0.58), "black", bevel=0)

# The key to that padlock, hung on its flank where nobody dares to take it
bpy.context.view_layer.update()
me = body.data
tree = BVHTree.FromPolygons([body.matrix_basis @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
aim = Vector((0.75, 0.5, 0.42)).normalized()
hit, up = tree.ray_cast(Vector((0, 0.3, 0.98)) + aim * 4, -aim)[:2]
down = (Vector((0, 0.25, -1)) - up * up.dot(Vector((0, 0.25, -1)))).normalized()
lie = Matrix((down.cross(up), down, up)).transposed().to_4x4(); lie.translation = hit + up * 0.13
lie = lie @ Matrix.Rotation(math.radians(-12), 4, "X")      # ring end lifted over the collar
def key(o):
    o.matrix_basis = lie @ o.matrix_basis
parts = [i.torus(0.22, 0.09, (0, -0.3, 0), "gold", sides=8, ring=4),
         i.box((0.17, 0.62, 0.17), (0, 0.2, 0), "gold", bevel=0),
         i.box((0.26, 0.14, 0.14), (0.17, 0.43, 0), "gold", bevel=0),
         i.box((0.2, 0.14, 0.14), (0.14, 0.2, 0), "gold", bevel=0)]
bpy.context.view_layer.update()
for o in parts: key(o)

# Stub tail
i.tube([(0, 1.2, 1.1), (0, 1.5, 1.35), (0.05, 1.42, 1.68)], [0.27, 0.21, 0.1], color=COAT, sides=6, steps=2)
trim(i)
cut()
trim_unseen(i)
i.finish()
