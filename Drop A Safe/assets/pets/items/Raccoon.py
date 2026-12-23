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
        gone |= {f for f in bm.faces if f.material_index == 1}      # the skull under the mask
        bmesh.ops.delete(bm, geom=list(gone), context="FACES")
        out = bpy.data.meshes.new("piece"); bm.to_mesh(out); bm.free()
        o.modifiers.clear(); o.data = out


# ---- Head: wide, with heavy cheeks. head(angle, z) is a point on its surface, angle 0 = front
HY, HZ, HA, HB, HC = -0.12, 2.02, 1.08, 0.86, 0.8


def head(deg, z, out=0.0):
    t = (z - HZ) / HC
    k, a = math.sqrt(max(1 - t * t, 0)), math.radians(deg)
    return Vector((math.sin(a) * (HA * (1 - 0.14 * t) * k + out), HY - math.cos(a) * (HB * k + out), z))


def ellipsoid(size, at, color, rot=(0, 0, 0), sides=8, cuts=(45, 90, 135, 180), **kw):
    """A ball with fewer triangles than i.ball. Its pole points forward; cuts are the angles of the
    rings behind it, so (50, 100) is a dome whose flat back has to be buried in something."""
    prof = [(math.sin(math.radians(a)) / 2, -math.cos(math.radians(a)) / 2) for a in cuts]
    o = i.lathe([(0, -0.5)] + prof, at, color, rot=rot, sides=sides, **{"smooth": 100, **kw})
    for v in o.data.vertices: v.co = Vector((v.co.x * size[0], v.co.z * size[1], v.co.y * size[2]))
    o.data.flip_normals()
    return o


# Skull and burglar mask share their rings: the mask is a raised cloth band, deep and drooping round the eyes
N, bm, mb = 16, bmesh.new(), bmesh.new()
rows, band = [], []
for n in range(N):
    d = (360 * n / N + 180) % 360 - 180
    a = abs(d)
    h = 0.17 + 0.22 * math.exp(-((a - 36) / 24) ** 2)
    mid = HZ + 0.1 - 0.13 * math.exp(-((a - 62) / 24) ** 2)
    lo, hi, bot, top = mid - h, mid + h, HZ - HC, HZ + HC
    rows.append([bm.verts.new(head(d, z)) for z in (bot + (lo - bot) * 0.3, lo, hi, hi + (top - hi) * 0.52, hi + (top - hi) * 0.86)])
    band.append([mb.verts.new(head(d, z, o)) for z, o in ((lo - 0.03, -0.01), (lo + 0.05, 0.05), (hi - 0.05, 0.05), (hi + 0.03, -0.01))])
ends = [bm.verts.new((0, HY, HZ - HC)), bm.verts.new((0, HY, HZ + HC))]
for n in range(N):
    p, q = rows[n], rows[(n + 1) % N]
    bm.faces.new((p[0], q[0], ends[0])); bm.faces.new((p[4], q[4], ends[1]))
    for k in range(4): bm.faces.new((p[k], q[k], q[k + 1], p[k + 1])).material_index = int(k == 1)
    p, q = band[n], band[(n + 1) % N]
    for k in range(3): mb.faces.new((p[k], q[k], q[k + 1], p[k + 1]))
i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="grey", smooth=80)
i._mesh(mb, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="black", smooth=80)["open"] = 1
back = head(-158, HZ + 0.12, 0.06)
i.ball((0.34, 0.26, 0.32), back, "charcoal", detail=1, smooth=80)
for dx, dz in ((-0.34, -0.5), (0.1, -0.62)):
    i.tube([back, back + Vector((dx * 0.7, 0.16, dz * 0.35)), back + Vector((dx, 0.2, dz))], [0.08, 0.14, 0.17],
           color="charcoal", sides=6, steps=1, flat=0.5)

# Eyes: sidelong look under heavy lids, each turned a little outward with the head
EX, EZ, ES = 0.4, 2.13, 0.58
EY = head(27, EZ).y - 0.01


def eye(s, cut, tilt):
    turn = Euler((0, 0, math.radians(s * 16))).to_matrix()

    def put(size, x, y, z, color, detail, cuts=(50, 98)):
        ellipsoid(size, Vector((s * EX, EY, EZ)) + turn @ Vector((x, y, z)), color, rot=(0, 0, s * 16), sides=detail, cuts=cuts, shade=False)
    look = 0.11 - s * 0.03
    put((ES, ES * 0.5, ES * 1.15), 0, 0, 0, "white", 12)
    put((ES * 0.52, ES * 0.3, ES * 0.62), look, -ES * 0.16, -0.03, "black", 10)
    put((0.11, 0.08, 0.11), look - 0.035, -ES * 0.295, 0.0, "white", 6, (90,))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=9, v_segments=6, radius=0.5)
    for v in bm.verts: v.co = Vector((v.co.x * ES * 1.16, v.co.y * ES * 0.92, v.co.z * ES * 1.3))
    nrm = Vector((math.sin(math.radians(tilt)), 0, math.cos(math.radians(tilt))))
    g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut * ES), plane_no=nrm, clear_inner=True)
    bmesh.ops.contextual_create(bm, geom=[e for e in g["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    i._mesh(bm, (s * EX, EY, EZ), (0, 0, s * 16), (1, 1, 1), color="darkgrey", smooth=50)


eye(-1, 0.22, -8)
eye(1, 0.12, 8)
# Pale brows, one cocked
i.tube([(-0.72, head(42, 2.5).y - 0.02, 2.5), (-0.42, head(24, 2.62).y - 0.06, 2.64), (-0.12, head(8, 2.52).y - 0.06, 2.55)],
       [0.05, 0.12, 0.08], color="cream", sides=6, steps=1)
i.tube([(0.74, head(42, 2.45).y - 0.02, 2.46), (0.42, head(24, 2.46).y - 0.06, 2.5), (0.12, head(8, 2.4).y - 0.06, 2.36)],
       [0.05, 0.12, 0.08], color="cream", sides=6, steps=1)

# Muzzle, nose, lopsided smirk with one tooth
MC, MS = Vector((0, -0.9, 1.68)), Vector((1.06, 0.8, 0.62))


def muz(x, z, out=0.0):
    return Vector((x, MC.y - MS.y / 2 * math.sqrt(max(1 - (2 * x / MS.x) ** 2 - (2 * (z - MC.z) / MS.z) ** 2, 0)) - out, z))


ellipsoid(MS, MC, "cream", sides=11, cuts=(35, 70, 108))
ellipsoid((0.38, 0.3, 0.27), muz(0, 1.86, 0.02), "black", sides=8, shade=False)
i.ball(0.09, muz(-0.07, 1.93, 0.15), "white", detail=1, shade=False)
i.tube([muz(-0.2, 1.58), muz(0.02, 1.545), muz(0.22, 1.6), muz(0.38, 1.75)], [0.03, 0.045, 0.045, 0.035],
       color="darkbrown", sides=3, steps=2, shade=False)
t = muz(0.2, 1.53, 0.0)
i.cyl(0.01, 0.13, t, "white", top=0.07, sides=4, bevel=0, shade=False)

# Cheek fluff and ears
for s in (-1, 1):
    for z, up, out, r in ((1.76, 0.1, 0.27, 0.24), (1.53, -0.06, 0.21, 0.21)):
        i.tube([head(s * 58, z, -0.1), head(s * 70, z, out) + Vector((0, -0.05, up))], [r, 0.05], color="cream", sides=6, steps=1, smooth=80)
    ear = [(-0.34, -0.2), (-0.27, 0.24), (0, 0.55), (0.27, 0.24), (0.34, -0.2)]
    i.plate(ear, 0.26, (s * 0.72, -0.05, 2.72), "grey", rot=(-6, s * 22, s * 12), bevel=0.09, segments=1, smooth=60)
    i.plate([(x * 0.6, z * 0.62) for x, z in ear], 0.1, (s * 0.72 + s * 0.03, -0.18, 2.75), "charcoal", rot=(-6, s * 22, s * 12), bevel=0, smooth=30)

# ---- Body
i.lathe([(0, 0.34), (0.5, 0.36), (0.77, 0.66), (0.66, 1.1), (0.42, 1.5)], (0, 0, 0), "grey", sides=11, smooth=70)
ellipsoid((1.02, 0.66, 0.92), (0, -0.57, 0.82), "lightgrey", sides=12, cuts=(50, 98))

# Sneakers: fat, bright, made for a getaway
for s in (-1, 1):
    r = (0, 0, s * 12)
    x = s * 0.44
    sole = i.lathe([(0.48, 0), (0.5, 0.18)], (x, -0.25, 0), "white", rot=r, sides=11, smooth=50)
    for v in sole.data.vertices: v.co.x *= 0.72; v.co.y *= 1.12
    up = ellipsoid((0.66, 1.04, 0.76), (x, -0.22, 0.2), "teal", rot=r)
    for v in up.data.vertices: v.co.z = max(v.co.z * (1 + 0.35 * v.co.y), -0.12)     # stays above the sole's underside
    for ly, tilt in ((-0.27, 30), (-0.4, 44)):      # laces
        lz = 0.38 * math.sqrt(1 - (ly / 0.52) ** 2) * (1 + 0.35 * ly)
        a = math.radians(s * 12)
        i.box((0.32, 0.09, 0.12), (x - math.sin(a) * ly, -0.22 + math.cos(a) * ly, 0.165 + lz), "white", rot=(tilt, 0, s * 12), bevel=0)

# ---- Tail: up, bushy, striped
path = [Vector(p) for p in ((-0.2, 0.5, 0.6), (-0.66, 0.92, 0.62), (-1.12, 1.14, 1.0), (-1.24, 1.05, 1.62), (-1.05, 0.95, 2.16))]
rad = [0.2, 0.33, 0.41, 0.38, 0.05]


def along(t):
    n = min(int(t), len(path) - 2); f = t - n
    a, b, c, d = path[max(n - 1, 0)], path[n], path[n + 1], path[min(n + 2, len(path) - 1)]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)


def thick(t):
    n = min(int(t), len(path) - 2)
    return rad[n] + (rad[n + 1] - rad[n]) * (t - n) if t < 3 else 0.38 * math.sqrt(max(1 - ((t - 3) / 1.0) ** 2, 0))


cuts = [0, 0.75, 1.25, 1.75, 2.25, 2.75, 3.2, 4]
for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
    dark = n % 2 == 1
    k, b = 3 if n == 6 else 1, min(b, 4)
    ts = [a + (b - a) * (j / k) ** 0.6 for j in range(k + 1)]
    # every ring sits on the same cross-section, so the stripes meet edge to edge
    rings = []
    bm = bmesh.new()
    for t in ts:
        d = (along(min(t + 0.02, 4)) - along(max(t - 0.02, 0))).normalized()
        side = Vector((0.35, 0.94, 0)).cross(d).normalized(); up = d.cross(side)
        rings.append([bm.verts.new(along(t) + (side * math.cos(w) + up * math.sin(w)) * max(thick(t), 0.01))
                      for w in (2 * math.pi * j / 10 for j in range(10))])
    for p, q in zip(rings, rings[1:]):
        for j in range(10): bm.faces.new((p[j], p[(j + 1) % 10], q[(j + 1) % 10], q[j]))
    if n == 6: bmesh.ops.remove_doubles(bm, verts=rings[-1], dist=0.05)
    i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="charcoal" if dark else "lightgrey", smooth=80)["open"] = 1

# ---- Loot sack slung over the shoulder
SC = Vector((0.98, 0.98, 1.5))
sack = i.lathe([(0, -0.84), (0.5, -0.78), (0.84, -0.42), (0.9, 0), (0.72, 0.45), (0.4, 0.75), (0, 0.85)], SC, "tan", sides=13, smooth=80)
for v in sack.data.vertices:
    c = v.co
    k = 1 + 0.04 * math.sin(5 * math.atan2(c.y, c.x) + 2 * c.z); c.x *= k; c.y *= k
i.tube([SC + Vector((0.0, -0.3, 0.35)), (1.05, 0.2, 1.78), (1.04, -0.2, 1.6), (1.0, -0.55, 1.3)], [0.55, 0.32, 0.2, 0.16], color="tan", sides=8, steps=1, smooth=80)
i.torus(0.33, 0.075, (1.05, 0.12, 1.75), "brown", rot=(68, 0, 0), sides=10, ring=4)
# Arms: one grips the sack, one on the hip
i.tube([(0.45, -0.1, 1.2), (0.88, -0.25, 1.0), (1.0, -0.5, 1.22)], [0.2, 0.19, 0.17], color="grey", sides=6, steps=2, smooth=80)
ellipsoid((0.5, 0.46, 0.48), (1.0, -0.56, 1.3), "charcoal", sides=7)
i.tube([(-0.45, -0.1, 1.2), (-1.05, -0.12, 0.98), (-0.75, -0.42, 0.68)], [0.2, 0.18, 0.16], color="grey", sides=6, steps=2, smooth=80)
ellipsoid((0.42, 0.4, 0.38), (-0.7, -0.46, 0.68), "charcoal", sides=7)
# Loot poking out, and a big $ on the back
i.box((0.4, 0.8, 0.28), (1.6, 0.85, 2.15), "gold", rot=(55, 32, 10), bevel=0.05, segments=1)


def on_sack(x, z):
    """Point on the back of the sack: x to the right as seen from behind."""
    p = Vector((SC.x - x, 5, SC.z + z))
    hit = tree.ray_cast(p, Vector((0, -1, 0)))[0]
    return hit + Vector((0, 0.035, 0))


tree = BVHTree.FromPolygons([SC + v.co for v in sack.data.vertices], [p.vertices[:] for p in sack.data.polygons])
i.tube([on_sack(x, z) for x, z in ((0.28, 0.2), (0.14, 0.36), (-0.14, 0.36), (-0.27, 0.16), (0, 0), (0.27, -0.16), (0.14, -0.36), (-0.14, -0.36), (-0.28, -0.2))],
       0.1, color="darkbrown", sides=4, steps=1, shade=False)
for s in (-1, 1):
    i.tube([on_sack(0, s * 0.36), on_sack(0, s * 0.56)], 0.1, color="darkbrown", sides=4, steps=1, shade=False)
trim(i)
i.finish()
