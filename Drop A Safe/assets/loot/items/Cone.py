import math
from kit import Item

i = Item("Cone", size=3.7)

# Everything on the cone follows one bent, sagging axis.
def R(z): return 1.18 - 0.245 * (z - 0.4)
def lean(z): return 0.085 * max(z - 1.3, 0) ** 2
def on(u, z, d=0.0):
    """Point on the cone: u studs round from the front, d studs off the surface."""
    a = u / R(z)
    return ((R(z) + d) * math.sin(a) + lean(z), -(R(z) + d) * math.cos(a), z)
def bent(o):
    for v in o.data.vertices: v.co.x += lean(v.co.z)
    return o

# Base slab and cone
i.box((3.0, 3.0, 0.46), (0, 0, 0.23), "darkorange", bevel=0.16, taper=0.93, smooth=50)
i.lathe([(1.42, 0.4), (1.4, 0.54), (1.24, 0.64), (R(0.8), 0.8), (R(1.6), 1.6), (R(2.3), 2.3), (R(3.0), 3.0),
         (R(3.6), 3.6), (0.33, 3.78), (0.22, 3.78), (0.16, 3.55), (0, 3.55)], color="orange", sides=20, smooth=50)
bent(i.pieces[-1])
for lo, hi in ((0.88, 1.5), (2.78, 3.3)):
    bent(i.lathe([(R(lo) - 0.04, lo - 0.03), (R(lo) + 0.05, lo), (R((lo + hi) / 2) + 0.05, (lo + hi) / 2), (R(hi) + 0.05, hi),
                  (R(hi) - 0.04, hi + 0.03)], color="white", sides=20, smooth=50))

# Guilty face, looking away from whoever is asking
n = len(i.pieces)
i.eyes(0.32, -0.6, 2.36, 0.6, look=(0.85, 0.25))
for o in i.pieces[n:]: o.location.x += lean(2.36)
i.tube([on(-0.62, 2.72, 0.1), on(-0.4, 2.86, 0.12), on(-0.14, 2.9, 0.1)], 0.075, color="darkbrown", sides=6, steps=2)
i.tube([on(0.14, 2.9, 0.1), on(0.4, 2.86, 0.12), on(0.62, 2.72, 0.1)], 0.075, color="darkbrown", sides=6, steps=2)
i.tube([on(-0.24, 1.84, 0.02), on(-0.1, 1.92, 0.03), on(0.05, 1.83, 0.03), on(0.2, 1.93, 0.03), on(0.32, 1.86, 0.02)],
       0.06, color="darkbrown", sides=6, steps=2)

# The IOU left behind, taped on and curling at the corner
import bpy, bmesh
def paper(u0, u1, z0, z1, d, thick, color, curl=0, tilt=0, cols=6, rows=3):
    bm = bmesh.new(); g = {}
    for s in (0, 1):
        for a in range(cols + 1):
            for b in range(rows + 1):
                fu, fz = a / cols, b / rows
                u, z = u0 + (u1 - u0) * fu, z0 + (z1 - z0) * fz
                cu, cz = (u0 + u1) / 2, (z0 + z1) / 2
                u, z = u - (z - cz) * tilt, z + (u - cu) * tilt
                c = curl * (max(1 - fu * 2.2, 0) * max(1 - fz * 1.6, 0)) ** 1.3
                g[s, a, b] = bm.verts.new(on(u, z + c * 0.4, d + s * thick + c))
    for a in range(cols):
        for b in range(rows):
            bm.faces.new([g[0, a, b], g[0, a, b + 1], g[0, a + 1, b + 1], g[0, a + 1, b]])
            bm.faces.new([g[1, a, b], g[1, a + 1, b], g[1, a + 1, b + 1], g[1, a, b + 1]])
    rim = [(a, 0) for a in range(cols)] + [(cols, b) for b in range(rows)] + [(a, rows) for a in range(cols, 0, -1)] + [(0, b) for b in range(rows, 0, -1)]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new([g[0, *p], g[0, *q], g[1, *q], g[1, *p]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("paper"); bm.to_mesh(me); bm.free()
    return i.add(bpy.data.objects.new("paper", me), color, shade=False, smooth=40)
T = 0.08
paper(-0.72, 0.72, 0.72, 1.62, 0.08, 0.07, "lemon", curl=0.3, tilt=T)
paper(-0.26, 0.26, 1.5, 1.72, 0.12, 0.08, "sky", tilt=-0.1, cols=3, rows=1)
def pen(*pts, steps=2, d=0.17):
    i.tube([on(u - (z - 1.17) * T, z + u * T, d) for u, z in pts], 0.062, color="darkblue", sides=5, steps=steps, shade=False)
pen((-0.44, 0.96), (-0.44, 1.42), steps=1, d=0.2)
pen((-0.02, 1.42), (-0.2, 1.3), (-0.2, 1.06), (-0.02, 0.94), (0.16, 1.06), (0.16, 1.3), (-0.02, 1.42))
pen((0.34, 1.42), (0.35, 1.08), (0.47, 0.94), (0.59, 1.08), (0.6, 1.42))
i.finish()
