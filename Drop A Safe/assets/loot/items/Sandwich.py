from kit import Item
from mathutils import Vector
import bpy, bmesh, math


i = Item("Sandwich", size=3.9)


def loaf(a, r=1.45):
    """Bread slice seen from above: square with round corners and two humps at the back."""
    c, s = math.cos(a), math.sin(a)
    q = r / (abs(c) ** 5 + abs(s) ** 5) ** 0.2
    return q * (1 + 0.05 * max(0, s) * abs(c) * 2)


def droop(x, y):
    return -0.10 * (x * x + y * y) - 0.16 * max(0, -x - 0.4) ** 2 - 0.10 * max(0, x) * max(0, y)


def slab(z, h, scale, color, wave=0, waves=9, sag=1.0, n=28, turn=0.0, rim=True, **kw):
    # rim: middle layers are only a ring, nobody sees their inside
    prof = ((0, h / 2), (0.55, h / 2), (0.9, h / 2), (1, h * 0.2), (1, -h * 0.2), (0.85, -h / 2))
    if rim: prof = ((0.7, h / 2), (0.93, h / 2), (1, 0), (0.93, -h / 2), (0.7, -h / 2))
    bm = bmesh.new(); rings = []
    for k, dz in prof:
        ring = []
        for j in range(n if k else 1):
            a = 2 * math.pi * j / n
            r = loaf(a + turn) * scale * k
            x, y = r * math.cos(a), r * math.sin(a)
            w = wave * k ** 3 * math.sin(waves * a)
            ring.append(bm.verts.new((x, y, z + dz + sag * droop(x, y) + w)))
        rings.append(ring)
    if rim: rings.append(rings[0])
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            bm.faces.new(list(dict.fromkeys([a[j % len(a)], a[(j + 1) % len(a)], b[(j + 1) % len(b)], b[j % len(b)]])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("slab"); bm.to_mesh(me); bm.free()
    return i.add(bpy.data.objects.new("slab", me), color, **{"smooth": 50, **kw})


# It has given up: puddle, drips, saggy layers
i.lathe([(0, 0.0), (1.9, 0.0), (2.0, 0.07), (1.85, 0.16), (0, 0.17)], (0, 0, -1.02), "sky", sides=22)
slab(-0.45, 0.52, 0.98, "wood", sag=0.55, n=24)
slab(-0.10, 0.16, 1.14, "lettuce", wave=0.13, waves=9, n=36)
slab(0.10, 0.16, 1.04, "red", n=20)
slab(0.28, 0.13, 1.08, "cheese", turn=math.pi / 4, n=24)
slab(0.62, 0.56, 1.0, "wood", rim=False, n=24)
slab(0.68, 0.56, 0.84, "tan", rim=False, n=20)

# Ham tongue flopping out of the front
i.tube([(0.1, -0.7, 0.3), (0.1, -1.4, 0.16), (0.12, -1.78, -0.12), (0.16, -1.86, -0.55), (0.16, -1.8, -0.8)], [0.42, 0.44, 0.46, 0.44, 0.24],
       color="ham", sides=10, steps=2, flat=0.28)

# Olives on sticks make sad eyes
for s in (-1, 1):
    x = s * 0.55
    i.tube([(x, -0.45, 0.6), (x * 1.08, -0.5, 1.5)], 0.07, color="tan", sides=6, steps=1)
    i.lathe([(0.41 * math.sin(a), -0.41 * math.cos(a)) for a in (math.pi * k / 7 for k in range(8))], (x * 1.06, -0.5, 1.45), "darkgreen", sides=12, smooth=80)
    i.lathe([(0.47 * math.sin(a), 0.47 * math.cos(a)) for a in (math.pi * k / 9 for k in range(5))] + [(0.36, 0.06)], (x * 1.06, -0.5, 1.45), "forest",
            rot=(8, s * 20, 0), sides=12, smooth=60)   # heavy lid
    i.ball((0.44, 0.24, 0.46), (x * 1.0, -0.83, 1.38), "red", detail=2)
    i.ball((0.2, 0.14, 0.22), (x * 0.98, -0.94, 1.36), "black", detail=1, shade=False)

# Water running off
for x, y, z in ((-1.3, -1.22, -0.3), (1.42, -0.85, -0.2), (-0.7, 1.45, -0.2)):
    i.lathe([(0, -0.28), (0.14, -0.18), (0.16, -0.05), (0.07, 0.2), (0, 0.36)], (x, y, z), "sky", sides=8, smooth=80)
i.finish()
