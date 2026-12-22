import math
import bpy, bmesh
from kit import Item

i = Item("Crown", size=3.8)
rad = math.radians

def at(deg, r, z):
    return (r * math.sin(rad(deg)), -r * math.cos(rad(deg)), z)
def raw(bm, color, **kw):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("raw"); bm.to_mesh(me); bm.free()
    return i.add(bpy.data.objects.new("raw", me), color, **kw)

# One-piece gold wall with eight swooping points, flaring outwards
def wall(z): return 1.36 + 0.1 * max(z - 0.3, 0) ** 1.5
N, bm, rings = 32, bmesh.new(), []
for k in range(N):
    a = k * 360 / N
    tall = (2.75 if k == 0 else 2.35) if k % 8 == 0 else 2.0
    top = {0: tall, 1: 1.55, 2: 1.3, 3: 1.55}[k % 4]
    rings.append([bm.verts.new(at(a, r, z)) for r, z in (
        (1.36, 0.2), (wall(1.2), 1.2 if top > 1.3 else 1.15), (wall(top - 0.04), top - 0.04), (wall(top) - 0.06, top),
        (wall(top) - 0.18, top - 0.04), (1.16, 1.0))])
for a, b in zip(rings, rings[1:] + rings[:1]):
    for j in range(5):
        bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
raw(bm, "gold", smooth=50)
for k in range(8):
    top = 2.75 if k == 0 else 2.35 if k % 2 == 0 else 2.0
    p = at(k * 45, wall(top) - 0.08, top + 0.08)
    if k % 2: i.lathe([(0, -0.16), (0.14, -0.08), (0.14, 0.08), (0, 0.16)], p, "white", sides=7, smooth=80)
    else: i.lathe([(0, -0.2), (0.14, -0.14), (0.2, 0), (0.14, 0.14), (0, 0.2)], p, "palegold", sides=8, smooth=80)

# Velvet, ermine and trim
i.lathe([(1.2, 0.75), (1.22, 1.15), (0.95, 1.6), (0.5, 1.85), (0, 1.92)], color="purple", sides=14, smooth=80)
i.torus(1.4, 0.24, (0, 0, 0.24), "white", sides=20, ring=5)
for k in range(9):
    i.lathe([(0, -0.17), (0.13, -0.04), (0, 0.16)], at(k * 40 + 20, 1.58, 0.27), "black", rot=(0, 0, k * 40 + 65), sides=4, smooth=0, shade=False)

# Jewels on the points
def gem(deg, z, size, color, sides=8):
    if sides == 8: i.lathe([(size * 0.62, 0), (size * 0.62, 0.1)], at(deg, wall(z) - 0.02, z), "darkgold", rot=(90 - 8, 0, deg), sides=8, smooth=30)
    i.lathe([(size * 0.5, 0), (size * 0.5, 0.12), (size * 0.28, 0.24), (0, 0.24)], at(deg, wall(z), z), color, rot=(90 - 8, 0, deg), sides=sides, smooth=0)
gem(0, 1.75, 0.72, "hotpink")
for d, c in ((45, "cyan"), (90, "green"), (135, "cyan"), (180, "hotpink"), (225, "cyan"), (315, "cyan")):
    gem(d, 1.4, 0.46, c, 6)

# Bandit mask: the crown is in on it
def mask():
    bm = bmesh.new(); cols = 12; g = []
    for k in range(cols + 1):
        t = k / cols * 2 - 1; d = t * 52
        h = 0.36 * (1 - abs(t) ** 4) + 0.1 - 0.1 * math.exp(-(t / 0.14) ** 2)
        mid = 0.84 + 0.12 * t * t
        g.append([bm.verts.new(at(d, r, z)) for r, z in ((1.3, mid - h), (1.47, mid - h), (1.5, mid), (1.47, mid + h), (1.3, mid + h))])
    for a, b in zip(g, g[1:]):
        for j in range(4): bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bm.faces.new(g[0]); bm.faces.new(g[-1])
    raw(bm, "black", smooth=50)
mask()
i.eyes(0.5, -1.4, 0.86, 0.52, look=(-0.9, 0.1))

# Price tag still on it
from mathutils import Euler, Vector
turn = Euler((rad(-6), rad(9), rad(-58)))
C = Vector(at(-74, 1.98, 0.82))
def on(x, z, d=0.0): return C + turn.to_matrix() @ Vector((x, -d, z))
i.tube([at(-90, 1.52, 2.1), at(-88, 1.75, 1.95), on(0, 0.62, 0.02), on(0, 0.36, 0.05)], 0.055, color="red", sides=5, steps=1)
i.plate([(-0.46, -0.55), (0.46, -0.55), (0.46, 0.28), (0.2, 0.55), (-0.2, 0.55), (-0.46, 0.28)], 0.13, C, "cream", rot=(-6, 9, -58), bevel=0.04, segments=1, shade=False)
def pen(x, *pts):
    i.tube([on(x + px, z - 0.13, 0.09) for px, z in pts], 0.055, color="red", sides=4, steps=1, shade=False)
pen(-0.2, (0.15, 0.17), (0, 0.24), (-0.14, 0.15), (-0.08, 0.05), (0.1, -0.02), (0.14, -0.12), (0, -0.21), (-0.16, -0.14))
pen(-0.2, (0, 0.36), (0, 0.22)); pen(-0.2, (0, -0.18), (0, -0.33))
pen(0.2, (0, 0.27), (-0.14, 0.12), (-0.14, -0.06), (0, -0.2), (0.14, -0.06), (0.14, 0.12), (0, 0.27))
i.finish()
