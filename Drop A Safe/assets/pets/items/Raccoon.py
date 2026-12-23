import math
import bpy, bmesh
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
from kit import Pet

i = Pet("Raccoon", size=3)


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
            if other is o or other.get("open"): continue
            deep = {v for v in bm.verts if inside(mat @ v.co, tree)}
            gone |= {f for f in bm.faces if all(v in deep for v in f.verts) and inside(mat @ f.calc_center_median(), tree)}
        bmesh.ops.delete(bm, geom=list(gone), context="FACES")
        out = bpy.data.meshes.new("piece"); bm.to_mesh(out); bm.free()
        o.modifiers.clear(); o.data = out
    # thin out the round pieces evenly until the whole pet fits the triangle limit
    def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
    soft = [o for o in item.pieces if o["smooth"] >= 60 and tris(o) > 44]
    total, room = sum(map(tris, item.pieces)), sum(map(tris, soft))
    print("TRIS", total, room, [(o["color"], tris(o)) for o in item.pieces])
    if total > 1980:
        for o in soft:
            m = o.modifiers.new("Thin", "DECIMATE"); m.ratio = 1 - (total - 1980) / room


# ---- Head: wide, with heavy cheeks. head(angle, z) is a point on its surface, angle 0 = front
HY, HZ, HA, HB, HC = -0.12, 2.02, 1.08, 0.86, 0.8


def head(deg, z, out=0.0):
    t = (z - HZ) / HC
    k, a = math.sqrt(max(1 - t * t, 0)), math.radians(deg)
    return Vector((math.sin(a) * (HA * (1 - 0.14 * t) * k + out), HY - math.cos(a) * (HB * k + out), z))


prof = [(math.sin(a) * 1.0, -math.cos(a) * HC) for a in (math.pi * k / 8 for k in range(9))]
skull = i.lathe([(0, prof[0][1])] + prof[1:-1] + [(0, prof[-1][1])], (0, HY, HZ), "grey", sides=18, smooth=80)
for v in skull.data.vertices: v.co.x *= HA * (1 - 0.14 * v.co.z / HC); v.co.y *= HB

# Burglar mask: a cloth band hugging the head, deep and drooping round the eyes, tied behind
bm, cols = bmesh.new(), []
N = 22
for n in range(N):
    d = 360 * n / N
    d = d - 360 if d > 180 else d
    a = abs(d)
    h = 0.17 + 0.2 * math.exp(-((a - 32) / 20) ** 2) + 0.03 * math.exp(-((a - 75) / 25) ** 2)
    mid = HZ + 0.1 - 0.13 * math.exp(-((a - 62) / 24) ** 2)
    cols.append([bm.verts.new(head(d, mid + s * h, o)) for s, o in ((-1, -0.04), (-0.84, 0.055), (0.84, 0.055), (1, -0.04))])
for n in range(N):
    p, q = cols[n], cols[(n + 1) % N]
    for k in range(3): bm.faces.new((p[k], q[k], q[k + 1], p[k + 1]))
mask = i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="black", smooth=70)
mask["open"] = 1
back = head(-158, HZ + 0.12, 0.06)
i.ball((0.34, 0.26, 0.32), back, "charcoal", detail=1, smooth=80)
for dx, dz in ((-0.34, -0.5), (0.1, -0.62)):
    i.tube([back, back + Vector((dx * 0.7, 0.16, dz * 0.35)), back + Vector((dx, 0.2, dz))], [0.08, 0.14, 0.17],
           color="charcoal", sides=6, steps=1, flat=0.5)

# Eyes: sidelong look under heavy lids, each turned a little outward with the head
EX, EZ, ES = 0.4, 2.13, 0.58
EY = head(27, EZ).y - 0.06


def eye(s, cut, tilt):
    turn = Euler((0, 0, math.radians(s * 16))).to_matrix()

    def put(size, x, y, z, color, detail):
        i.ball(size, Vector((s * EX, EY, EZ)) + turn @ Vector((x, y, z)), color, rot=(0, 0, s * 16), detail=detail, shade=False)
    look = 0.11 - s * 0.03
    put((ES, ES * 0.5, ES * 1.15), 0, 0, 0, "white", 2)
    put((ES * 0.52, ES * 0.3, ES * 0.62), look, -ES * 0.16, -0.03, "black", 2)
    put(0.1, look - 0.07, -ES * 0.29, 0.0, "white", 1)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    for v in bm.verts: v.co = Vector((v.co.x * ES * 1.16, v.co.y * ES * 0.84, v.co.z * ES * 1.3))
    nrm = Vector((math.sin(math.radians(tilt)), 0, math.cos(math.radians(tilt))))
    g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut * ES), plane_no=nrm, clear_inner=True)
    bmesh.ops.contextual_create(bm, geom=[e for e in g["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    i._mesh(bm, (s * EX, EY, EZ), (0, 0, s * 16), (1, 1, 1), color="darkgrey", smooth=50)


eye(-1, 0.22, -8)
eye(1, 0.12, 8)
# Pale brows, one cocked
i.tube([(-0.72, head(42, 2.5).y - 0.02, 2.5), (-0.42, head(24, 2.62).y - 0.06, 2.64), (-0.12, head(8, 2.52).y - 0.06, 2.55)],
       [0.07, 0.12, 0.09], color="cream", sides=6, steps=2)
i.tube([(0.74, head(42, 2.45).y - 0.02, 2.46), (0.42, head(24, 2.46).y - 0.06, 2.5), (0.12, head(8, 2.4).y - 0.06, 2.36)],
       [0.07, 0.12, 0.09], color="cream", sides=6, steps=2)

# Muzzle, nose, lopsided smirk with one tooth
MC, MS = Vector((0, -0.9, 1.68)), Vector((1.06, 0.8, 0.62))


def muz(x, z, out=0.0):
    return Vector((x, MC.y - MS.y / 2 * math.sqrt(max(1 - (2 * x / MS.x) ** 2 - (2 * (z - MC.z) / MS.z) ** 2, 0)) - out, z))


i.ball(MS, MC, "cream", detail=3)
i.ball((0.36, 0.28, 0.25), muz(0, 1.86, 0.02), "black", detail=2, shade=False)
i.ball(0.09, muz(-0.07, 1.93, 0.15), "white", detail=1, shade=False)
i.tube([muz(-0.2, 1.58), muz(0.02, 1.545), muz(0.22, 1.6), muz(0.38, 1.75)], [0.03, 0.045, 0.045, 0.035],
       color="darkbrown", sides=4, steps=2, shade=False)
t = muz(0.2, 1.53, 0.0)
i.cyl(0.01, 0.13, t, "white", top=0.07, sides=4, bevel=0, shade=False)

# Cheek fluff and ears
for s in (-1, 1):
    for z, up, out, r in ((1.76, 0.1, 0.3, 0.27), (1.56, -0.1, 0.2, 0.24)):
        p, q = head(s * 50, z, -0.12), head(s * 74, z, out)
        i.tube([p, p.lerp(q, 0.5) + Vector((0, 0, up * 0.2)), q + Vector((0, 0, up))], [r * 0.8, r, 0.02], color="cream", sides=7, steps=1)
    ear = [(-0.34, -0.2), (-0.27, 0.24), (0, 0.55), (0.27, 0.24), (0.34, -0.2)]
    i.plate(ear, 0.26, (s * 0.72, -0.05, 2.72), "grey", rot=(-6, s * 22, s * 12), bevel=0.09, segments=1, smooth=60)
    i.plate([(x * 0.6, z * 0.62) for x, z in ear], 0.1, (s * 0.72 + s * 0.03, -0.18, 2.75), "charcoal", rot=(-6, s * 22, s * 12), bevel=0, smooth=30)

# ---- Body
i.lathe([(0, 0.34), (0.5, 0.36), (0.74, 0.58), (0.76, 0.85), (0.62, 1.2), (0.42, 1.5)], (0, 0, 0), "grey", sides=14, smooth=70)
i.ball((1.0, 0.5, 0.88), (0, -0.56, 0.82), "lightgrey", detail=2)

# Sneakers: fat, bright, made for a getaway
for s in (-1, 1):
    r = (0, 0, s * 12)
    x = s * 0.44
    sole = i.lathe([(0.44, 0), (0.5, 0.05), (0.49, 0.18)], (x, -0.25, 0), "white", rot=r, sides=14)
    for v in sole.data.vertices: v.co.x *= 0.72; v.co.y *= 1.12
    up = i.ball((0.62, 1.0, 0.72), (x, -0.22, 0.2), "teal", rot=r, detail=2)
    for v in up.data.vertices: v.co.z *= 1 + 0.35 * v.co.y
    i.ball((0.5, 0.4, 0.3), (x + s * 0.09, -0.62, 0.22), "white", rot=r, detail=2)
    i.torus(0.22, 0.08, (x, -0.02, 0.5), "white", sides=10, ring=4)

# ---- Tail: up, bushy, striped
path = [Vector(p) for p in ((-0.25, 0.55, 0.62), (-0.7, 1.0, 0.7), (-1.1, 1.12, 1.15), (-1.2, 1.0, 1.7), (-1.05, 0.95, 2.15))]
rad = [0.2, 0.33, 0.41, 0.38, 0.05]


def along(t):
    n = min(int(t), len(path) - 2); f = t - n
    a, b, c, d = path[max(n - 1, 0)], path[n], path[n + 1], path[min(n + 2, len(path) - 1)]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)


def thick(t):
    n = min(int(t), len(path) - 2)
    return rad[n] + (rad[n + 1] - rad[n]) * (t - n) if t < 3 else 0.38 * math.sqrt(max(1 - ((t - 3) / 1.02) ** 2, 0))


cuts = [0, 0.75, 1.25, 1.75, 2.25, 2.75, 3.2, 4]
for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
    dark = n % 2 == 1
    k, a, b = 3 if n == 6 else 1, max(a - 0.03, 0), min(b + 0.03, 4)
    ts = [a + (b - a) * j / k for j in range(k + 1)]
    i.tube([along(t) for t in ts], [thick(t) + 0.03 * dark for t in ts], color="charcoal" if dark else "lightgrey", sides=10, steps=1)

# ---- Loot sack slung over the shoulder
SC = Vector((0.98, 0.98, 1.5))
sack = i.lathe([(0, -0.84), (0.5, -0.78), (0.84, -0.42), (0.9, 0), (0.72, 0.45), (0.4, 0.75), (0, 0.85)], SC, "tan", sides=15, smooth=80)
for v in sack.data.vertices:
    c = v.co
    k = 1 + 0.04 * math.sin(5 * math.atan2(c.y, c.x) + 2 * c.z); c.x *= k; c.y *= k
i.tube([SC + Vector((0.0, -0.3, 0.35)), (1.05, 0.2, 1.78), (1.04, -0.2, 1.6), (1.0, -0.55, 1.3)], [0.55, 0.32, 0.19, 0.15], color="tan", sides=9, steps=1, smooth=80)
i.tube([(1.0, -0.5, 1.3), (1.0, -0.72, 1.12), (1.0, -0.8, 0.98)], [0.12, 0.17, 0.22], color="tan", sides=7, steps=1)
i.torus(0.28, 0.07, (1.05, 0.12, 1.75), "brown", rot=(68, 0, 0), sides=10, ring=4)
# Arms: one grips the sack, one on the hip
i.tube([(0.45, -0.1, 1.2), (0.88, -0.25, 1.0), (1.0, -0.5, 1.22)], [0.2, 0.19, 0.17], color="grey", sides=8, steps=2)
i.ball((0.42, 0.42, 0.4), (1.0, -0.56, 1.28), "charcoal", detail=2)
i.tube([(-0.45, -0.1, 1.2), (-1.05, -0.12, 0.98), (-0.75, -0.42, 0.68)], [0.2, 0.18, 0.16], color="grey", sides=8, steps=2)
i.ball((0.38, 0.36, 0.34), (-0.7, -0.46, 0.68), "charcoal", detail=2)
# Loot poking out, and a big $ on the back
i.box((0.4, 0.8, 0.28), (1.6, 0.85, 2.15), "gold", rot=(55, 32, 10), bevel=0.05, segments=1)


def on_sack(x, z):
    """Point on the back of the sack: x to the right as seen from behind."""
    p = Vector((SC.x - x, 5, SC.z + z))
    hit = tree.ray_cast(p, Vector((0, -1, 0)))[0]
    return hit + Vector((0, 0.01, 0))


tree = BVHTree.FromPolygons([SC + v.co for v in sack.data.vertices], [p.vertices[:] for p in sack.data.polygons])
i.tube([on_sack(x, z) for x, z in ((0.24, 0.2), (0.02, 0.31), (-0.22, 0.17), (0, 0), (0.22, -0.17), (-0.02, -0.31), (-0.24, -0.2))],
       0.095, color="darkbrown", sides=5, steps=1, shade=False)
for s in (-1, 1):
    i.tube([on_sack(0, s * 0.3), on_sack(0, s * 0.46)], 0.075, color="darkbrown", sides=5, steps=1, shade=False)
trim(i)
i.finish()
