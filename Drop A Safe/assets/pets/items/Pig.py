"""A piggy bank that came alive: coin stuck in the slot on its back, plaster on a crack, very smug."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from kit import Pet

i = Pet("Pig", size=3)

HEAD = (Vector((0, -0.62, 2.0)), Vector((1.32, 1.02, 1.18)))      # centre, radii
BODY = (Vector((0, 0.42, 1.3)), Vector((1.28, 1.2, 1.06)))


def sticker(shell, toward, cols, color, lift=0.04, roll=0, deep=0.12, rows=2, **kw):
    """A patch that hugs a round shell. cols = [(u, v low, v high), ...] on the flat, left to right as you look at it."""
    c, r = shell
    n = Vector(toward).normalized()
    right = Vector((0, 0, 1)).cross(n).normalized(); up = n.cross(right)
    a = math.radians(roll); right, up = right * math.cos(a) + up * math.sin(a), up * math.cos(a) - right * math.sin(a)
    n0 = n / math.sqrt(sum((n[k] / r[k]) ** 2 for k in range(3)))

    def at(u, v, out):
        d = n0 + right * u + up * v
        d /= math.sqrt(sum((d[k] / r[k]) ** 2 for k in range(3)))
        return c + d + Vector([d[k] / r[k] ** 2 for k in range(3)]).normalized() * out

    bm = bmesh.new()
    top = [[bm.verts.new(at(u, lo + (hi - lo) * j / rows, lift)) for j in range(rows + 1)] for u, lo, hi in cols]
    low = [[bm.verts.new(at(u, lo + (hi - lo) * j / rows, -deep)) for j in (0, rows)] for u, lo, hi in cols]
    for k in range(len(cols) - 1):
        for j in range(rows):
            bm.faces.new((top[k][j], top[k + 1][j], top[k + 1][j + 1], top[k][j + 1]))
        bm.faces.new((low[k][0], low[k + 1][0], top[k + 1][0], top[k][0]))
        bm.faces.new((low[k][1], low[k + 1][1], top[k + 1][rows], top[k][rows]))
    for k in (0, -1):
        bm.faces.new([low[k][0], *top[k], low[k][1]])
    return i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, **{"smooth": 45, **kw})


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


# Body and head: two fat glazed eggs
# (the body is a lathe with its pole under the tail: fewer triangles than a ball)
b = i.lathe([(math.sin(math.radians(d)), math.cos(math.radians(d))) for d in (0, 22, 44, 66, 88, 112, 142, 180)],
            BODY[0], "pink", rot=(-90, 0, 0), sides=16, smooth=80)
b.data.transform(Matrix.Diagonal((BODY[1].x, BODY[1].z, BODY[1].y, 1)))
i.ball(tuple(HEAD[1] * 2), HEAD[0], "pink")

# Stub legs with darker trotters, all flat on the ground
for x, y in ((-0.64, -0.5), (0.64, -0.5), (-0.66, 1.0), (0.66, 1.0)):
    i.lathe([(0, 0), (0.38, 0), (0.44, 0.1), (0.36, 0.38)], (x, y, 0), "rose", sides=10, smooth=50)
    i.lathe([(0.35, 0.28), (0.37, 0.65), (0.2, 1.0)], (x, y, 0), "pink", sides=10, smooth=70)

# Snout
i.lathe([(0.5, 0), (0.5, 0.34), (0.43, 0.42), (0, 0.44)], (0, -1.42, 1.86), "blush", rot=(86, 0, 0), sides=16, smooth=50).scale = (1, 0.7, 1)
for s in (-1, 1):
    i.lathe([(0.09, -0.05), (0.075, 0.03), (0, 0.045)], (s * 0.18, -1.858, 1.89), "darkred", rot=(86, 0, 0), sides=9, smooth=80).scale = (1, 1.5, 1)

# Eyes: lazy lids, looking down at you sideways, one brow cocked
i.eyes(0.5, -1.42, 2.3, 0.64, look=(0.55, -0.05))
for s, z, tilt in ((-1, 0.07, 8), (1, 0.15, 6)):
    lid = i.lathe([(0.38, 0), (0.33, 0.19), (0.19, 0.33), (0, 0.38)], (s * 0.5, -1.41, 2.3 + z), "pink",
                  rot=(10, tilt, 0), sides=12, smooth=60)
    lid.scale = (1, 0.68, 0.95)


def on_head(x, z, out):
    c, r = HEAD
    return x, c.y - r.y * math.sqrt(max(0, 1 - (x / r.x) ** 2 - ((z - c.z) / r.z) ** 2)) - out, z


i.tube([on_head(-0.96, 2.58, 0.05), on_head(-0.55, 2.73, 0.16), on_head(-0.14, 2.7, 0.1)], [0.08, 0.13, 0.1], color="darkred", sides=5, steps=2)
i.tube([on_head(0.2, 2.78, 0.08), on_head(0.58, 2.97, 0.1), on_head(0.94, 2.76, 0.05)], [0.1, 0.13, 0.08], color="darkred", sides=5, steps=2)

# Lopsided grin with a gold tooth
grin = [(-0.62, 0.0, 0.05), (-0.45, -0.12, 0.02), (-0.2, -0.22, -0.02), (0.1, -0.27, -0.02), (0.38, -0.23, 0.05),
        (0.64, -0.06, 0.2), (0.86, 0.2, 0.38), (0.94, 0.38, 0.45)]
grin = [(-u, lo, hi) for u, lo, hi in reversed(grin)]      # the high corner is on its right cheek
MOUTH = (0, -1, -0.42)
sticker(HEAD, MOUTH, grin, "plum", 0.04, rows=1)
sticker(HEAD, MOUTH, [(u, hi - 0.13, hi - 0.02) for u, lo, hi in grin[1:7]], "white", 0.06, rows=1, shade=False)
sticker(HEAD, MOUTH, [(-0.6, 0.03, 0.17), (-0.4, -0.09, 0.05)], "gold", 0.1, rows=1)

# Ears: one up, one flopped over
for s, flop in ((-1, 0.1), (1, 1.0)):
    for size, off, color in (((0.8, 0.32, 1.05), 0, "pink"), ((0.5, 0.2, 0.7), -0.1, "rose")):
        e = i.ball(size, (s * 0.82, -0.5 + off, 3.0), color, detail=2, rot=(0, s * 28, 0))
        for v in e.data.vertices:
            t = max(0, v.co.z + 0.3)
            v.co.x *= 1 - 0.55 * t
            v.co.y -= flop * t * t
            v.co.z -= flop * 0.62 * t * t

# Coin slot and the coin that never went in
i.box((1.5, 0.5, 0.3), (0, 0.82, 2.32), "rose", rot=(-6, 0, 12), bevel=0.1, segments=1)
i.box((1.22, 0.24, 0.3), (0, 0.82, 2.3), "plum", rot=(-6, 0, 12), bevel=0.03, segments=1)
R = (90 - 6, 0, 12)
i.cyl(0.74, 0.22, (0, 0.84, 3.0), "gold", rot=R, sides=17, bevel=0.05, segments=1)
i.cyl(0.54, 0.29, (0, 0.84, 3.0), "darkgold", rot=R, sides=14, bevel=0)
star = [(0.42 * (1 if k % 2 == 0 else 0.48) * math.sin(k * math.pi / 5), 0.42 * (1 if k % 2 == 0 else 0.48) * math.cos(k * math.pi / 5)) for k in range(10)]
i.plate(star, 0.38, (0, 0.84, 3.0), "palegold", rot=(-6, 0, 12), bevel=0)

# Curly tail
P = [(0, 1.45, 1.42), (0, 1.68, 1.45)]
P += [(0.24 * math.sin(a), 1.76 + 0.04 * k, 1.68 - 0.24 * math.cos(a)) for k, a in enumerate(math.radians(d) for d in range(0, 451, 45))]
i.tube(P, [0.14] * (len(P) - 3) + [0.13, 0.11, 0.06], color="rose", sides=5, steps=1, smooth=80)

# Cracked rump, patched with a plaster
crack = [(-0.62, 0, 0.02), (-0.45, 0.06, 0.16), (-0.25, -0.1, 0.02), (0, 0.02, 0.16), (0.25, -0.12, 0), (0.45, 0.02, 0.14), (0.66, -0.06, -0.04)]
sticker(BODY, (0.75, 0.8, 0.35), crack, "darkred", 0.05, roll=65, rows=1)
W = 0.17
ends = [(-0.46, 0.09), (-0.41, 0.15), (-0.3, W), (-0.14, W), (0.14, W), (0.3, W), (0.41, 0.15), (0.46, 0.09)]
sticker(BODY, (0.75, 0.8, 0.35), [(u, -w, w) for u, w in ends], "bread", 0.09, roll=-15, rows=1)
sticker(BODY, (0.75, 0.8, 0.35), [(u, -0.12, 0.12) for u in (-0.13, 0, 0.13)], "cream", 0.12, roll=-15, rows=1)

trim(i)
for o in i.pieces: print('PIECE', o['color'], sum(len(p.vertices) - 2 for p in o.data.polygons))
i.finish()
