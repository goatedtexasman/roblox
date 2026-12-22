import math
import bpy, bmesh
from kit import Item

i = Item("Volcano", size=3.8)
TOP = 2.25


def wall(z, a):
    """Mountain radius at height z, angle a: wide skirt, narrow neck, six ridges."""
    t = min(max(z / TOP, 0), 1)
    return (0.62 + 1.06 * (1 - t) ** 1.45) * (1 + 0.05 * math.cos(a * 6 + 0.6) * (1 - t * 0.6))


def lip(a):
    return TOP + 0.09 * math.sin(a + 2.4) + 0.05 * math.sin(a * 3 + 1)


def skin(rows, cols, color, **kw):
    """rows(a) gives [(radius, z), ...] for every angle: a lathe that can change shape as it turns."""
    bm = bmesh.new()
    R = []
    for c in range(cols):
        a = 2 * math.pi * c / cols
        R.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in rows(a)])
    for c in range(cols):
        p, q = R[c], R[(c + 1) % cols]
        for k in range(len(p) - 1): bm.faces.new((p[k], q[k], q[k + 1], p[k + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("skin"); bm.to_mesh(me); bm.free()
    return i.add(bpy.data.objects.new("skin", me), color, **kw)


# Desk-toy stand: fat wooden plinth, gold trim, brass plate and a big red ERUPT button
i.lathe([(0, -0.62), (1.84, -0.62), (1.96, -0.5), (1.96, -0.2), (1.84, -0.1)], color="wood", sides=24, smooth=50)
i.lathe([(1.86, -0.14), (1.86, 0.0), (1.74, 0.07), (1.5, 0.07)], color="gold", sides=24, smooth=50)
i.box((1.35, 0.34, 0.62), (0, -1.88, -0.3), "gold", bevel=0.08, segments=1)
i.cyl(0.27, 0.2, (0, -2.06, -0.3), "charcoal", rot=(90, 0, 0), sides=12, bevel=0)
i.ball((0.44, 0.4, 0.44), (0, -2.16, -0.3), "red", detail=2)

# Grass skirt and mountain
skin(lambda a: [(1.76, 0.0), (1.76, 0.2), (1.62, 0.36 + 0.08 * math.sin(a * 5)), (1.2, 0.5 + 0.08 * math.sin(a * 5))], 24, "green", smooth=60)
skin(lambda a: [(wall(z, a), z) for z in (0.1, 0.5, 0.95, 1.5)] + [(wall(lip(a) - .1, a), lip(a) - 0.1)], 24, "brown", smooth=60)

# Lava poured over the lip like icing: every angle runs down a different length
DRIPS = [(-118, 1.85, 13), (-62, 1.0, 11), (-15, 1.45, 12), (38, 0.8, 11), (85, 1.75, 13), (135, 1.05, 11), (178, 1.4, 12)]


def run(a):
    d = 0.3
    for deg, length, w in DRIPS:
        off = (math.degrees(a) - deg + 180) % 360 - 180
        d = max(d, 0.3 + (length - 0.3) * math.exp(-(abs(off) / w) ** 3))
    return d


def lava(a):
    d, z0 = run(a), lip(a)
    out = [(0.4, z0 - 0.16), (0.5, z0 + 0.06), (0.64, z0 + 0.1)]
    fat = 0.1 + 0.06 * min(d, 1)
    for t in (0.12, 0.4, 0.7, 0.92):
        z = z0 - d * t
        out.append((wall(z, a) + fat * (0.85 if t < 0.8 else 1.1), z))
    z = z0 - d
    return out + [(wall(z, a) - 0.06, z)]


skin(lava, 44, "lava", glow=True, smooth=70)

# Eruption
i.lathe([(0.52, 2.08), (0.34, 2.3), (0.25, 2.55), (0.34, 2.8), (0.42, 3.02), (0.34, 3.26), (0.14, 3.4), (0, 3.42)], color="amber", sides=10, glow=True, smooth=80)
for deg, out, h, r in ((-150, 0.72, 2.98, 0.2), (-25, 0.78, 2.82, 0.18), (85, 0.7, 2.9, 0.18)):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    i.tube([(0.15 * c, 0.15 * s, 2.1), (0.42 * c, 0.42 * s, h - 0.22), (out * c, out * s, h), ((out + .2) * c, (out + .2) * s, h - 0.02)],
           [0.2, 0.13, r, 0.05], color="lava", glow=True, sides=7, steps=2)

# One tiny palm tree that is about to have a bad day
X, Y = -1.42, -0.72
i.tube([(X + .06, Y, 0.1), (X - .06, Y - .05, 0.6), (X, Y, 1.05)], [0.14, 0.11, 0.1], color="tan", sides=6, steps=2)
for k in range(5):
    a = math.radians(72 * k + 20); c, s = math.cos(a), math.sin(a)
    i.tube([(X, Y, 1.03), (X + .32 * c, Y + .32 * s, 1.2), (X + .62 * c, Y + .62 * s, 0.92)], [0.1, 0.15, 0.03], color="lime", sides=4, steps=2, smooth=30)
i.finish()
