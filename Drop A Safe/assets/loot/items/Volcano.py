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
i.lathe([(0, -0.62), (1.84, -0.62), (1.96, -0.5), (1.96, -0.2), (1.84, -0.1)], color="wood", sides=22, smooth=50)
i.lathe([(1.86, -0.14), (1.86, 0.0), (1.74, 0.07), (1.5, 0.07)], color="gold", sides=22, smooth=50)
i.box((1.35, 0.34, 0.62), (0, -1.88, -0.3), "gold", bevel=0.08, segments=1)
i.cyl(0.27, 0.2, (0, -2.06, -0.3), "charcoal", rot=(90, 0, 0), sides=12, bevel=0)
i.ball((0.44, 0.4, 0.44), (0, -2.16, -0.3), "red", detail=2)

# Grass skirt and mountain
skin(lambda a: [(1.76, 0.0), (1.76, 0.2), (1.62, 0.36 + 0.08 * math.sin(a * 5)), (1.2, 0.5 + 0.08 * math.sin(a * 5))], 24, "green", smooth=60)
skin(lambda a: [(wall(z, a), z) for z in (0.3, 0.8, 1.45)] + [(wall(lip(a), a) - 0.08, lip(a) - 0.12)], 24, "brown", smooth=60)

# Lava poured over the lip like icing: fat streams with round ends, columns packed where they are needed
DRIPS = [(-122, 1.86, 15), (-66, 1.05, 14), (-12, 1.5, 14), (48, 0.95, 15), (100, 1.75, 14), (168, 1.3, 15)]
SHAPE = [(-1.4, 0), (-1, 0.62), (-0.5, 0.97), (0.5, 0.97), (1, 0.62), (1.4, 0)]
COLS = [(math.radians(deg + o * w), 0.32 + (length - 0.32) * k) for deg, length, w in DRIPS for o, k in SHAPE]


def lava(c):
    a, d = COLS[c]
    z0 = lip(a)
    out = [(0.42, z0 - 0.14), (0.56, z0 + 0.09)]
    for t, fat in ((0.1, 0.12), (0.5, 0.13), (0.88, 0.17)):
        out.append((wall(z0 - d * t, a) + fat, z0 - d * t))
    return out + [(wall(z0 - d, a) - 0.05, z0 - d - 0.03)]


skin(lambda a: lava(round(a * len(COLS) / (2 * math.pi)) % len(COLS)), len(COLS), "lava", glow=True, smooth=75)

# Eruption
i.lathe([(0.54, 2.06), (0.32, 2.35), (0.24, 2.6), (0.28, 2.85), (0, 2.95)], color="amber", sides=10, glow=True, smooth=80)
for x, y, z, d in ((0, 0, 3.0, 0.92), (0.4, 0.05, 2.86, 0.6), (-0.36, 0.12, 2.92, 0.58)):
    i.ball(d, (x, y, z), "amber", glow=True, detail=2)
for deg, out, h, r in ((-150, 0.72, 2.98, 0.2), (-25, 0.78, 2.82, 0.18), (85, 0.7, 2.9, 0.18)):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    i.tube([(0.15 * c, 0.15 * s, 2.1), (0.42 * c, 0.42 * s, h - 0.22), (out * c, out * s, h), ((out + .2) * c, (out + .2) * s, h - 0.02)],
           [0.2, 0.13, r, 0.05], color="lava", glow=True, sides=6, steps=2)

# One tiny palm tree that is about to have a bad day
X, Y = -1.42, -0.72
i.tube([(X + .06, Y, 0.1), (X - .06, Y - .05, 0.6), (X, Y, 1.05)], [0.14, 0.11, 0.1], color="tan", sides=6, steps=2)
for k in range(5):
    a = math.radians(72 * k + 20); c, s = math.cos(a), math.sin(a)
    i.tube([(X, Y, 1.03), (X + .32 * c, Y + .32 * s, 1.2), (X + .62 * c, Y + .62 * s, 0.92)], [0.1, 0.15, 0.03], color="lime", sides=4, steps=2, smooth=30)
i.finish()
