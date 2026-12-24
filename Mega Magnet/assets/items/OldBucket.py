"""The starter helicopter: a dented tin bucket with a lawn-mower engine, a road sign for a tail
and two skids that don't match."""
import math
from kit import Item

i = Item("OldBucket")
FLOOR = -1.55

# ---- the bucket (paint) --------------------------------------------------------------
i.begin("paint")
CY = -1.4   # middle of the bucket, front to back
tub = i.loft([(-1.95, 2.35, 3.0, CY), (-1.75, 2.55, 3.2, CY), (-0.75, 2.85, 3.5, CY), (-0.66, 3.0, 3.65, CY), (-0.42, 3.0, 3.65, CY),
        (-0.33, 2.93, 3.58, CY), (0.45, 3.14, 3.8, CY), (0.54, 3.28, 3.94, CY), (0.78, 3.28, 3.94, CY), (0.87, 3.22, 3.88, CY),
        (1.2, 3.3, 3.96, CY), (1.2, 3.05, 3.7, CY), (FLOOR, 2.5, 3.1, CY)], dent=0.28, sides=36)
# tin roof: a bent sheet with ridges
import bmesh
def sheet(x0, x1, y0, y1, z, thick, ridges, **kw):
    bm = bmesh.new(); n = ridges * 4; rows = []
    for y in (y0, (y0 + y1) / 2, y1):
        for dz in (0, thick):
            row = []
            for k in range(n + 1):
                x = x0 + (x1 - x0) * k / n
                wave = (0.13, 0.13, 0, 0)[k % 4]
                row.append(bm.verts.new((x, y, z + dz + wave - 0.045 * x * x - (0.16 if y == y0 else 0) + (0.05 * x if y == y1 else 0))))
            rows.append(row)
    b0, t0, b1, t1, b2, t2 = rows
    def skin(a, b):
        for k in range(n): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    skin(t0, t1); skin(t1, t2); skin(b0, b1); skin(b1, b2); skin(b0, t0); skin(b2, t2)
    for k in (0, n):
        for a, b, c, d in ((b0, b1, t1, t0), (b1, b2, t2, t1)): bm.faces.new((a[k], b[k], c[k], d[k]))
    return i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="steel", smooth=0, **kw)
sheet(-3.1, 3.1, -4.7, 2.3, 3.2, 0.14, 7)
# engine cowl and the skin that is left on the first bit of the tail
i.box((3.0, 1.1, 2.2), (0, 3.0, 0.1), rot=(0, 0, 0), bevel=0.22, segments=2)
i.cyl(1.0, 2.6, (0, 5.0, 0.95), rot=(-86, 0, 0), top=0.72, sides=14, bevel=0.08)
i.box((0.22, 1.7, 2.3), (0, 12.3, 1.75), rot=(-24, 0, 0), bevel=0.09, taper=0.75)   # tail fin

i.begin("body")
# rolled rim, handle folded down over the nose, and its ears
i.loft([(1.08, 3.42, 4.08, CY), (1.24, 3.5, 4.16, CY), (1.4, 3.42, 4.08, CY), (1.42, 3.2, 3.86, CY), (1.24, 3.1, 3.76, CY), (1.08, 3.2, 3.86, CY), (1.08, 3.42, 4.08, CY)],
       "lightsteel", closed=False, dent=0.28, sides=36, smooth=80)
i.tube([(-3.5, -1.4, 0.6), (-3.72, -3.2, 0.1), (-3.1, -5.3, -0.55), (-1.2, -6.1, -0.85), (1.2, -6.1, -0.85), (3.1, -5.3, -0.55), (3.72, -3.2, 0.1), (3.5, -1.4, 0.6)],
       0.13, color="lightsteel", sides=6, steps=3)
i.cyl(0.24, 1.7, (0, -6.13, -0.86), "wood", (0, 90, 0), sides=10, bevel=0.05)
for s in (-1, 1):
    i.cyl(0.52, 0.22, (s * 3.38, -1.4, 0.65), "steel", (0, 90, 0), sides=12)
    i.cyl(0.2, 0.4, (s * 3.45, -1.4, 0.65), "darkiron", (0, 90, 0), sides=6, bevel=0)
# patch bolted on one side, tape on the other: laid on the dented surface
import bpy
from mathutils import Quaternion, Vector
bpy.context.view_layer.update()
def stick(obj, y, z, side, lift=0, twist=0):
    """Put obj on the bucket's side at (y, z), its thin X axis pointing out."""
    hit, at, normal, _ = tub.ray_cast(Vector((side * 9, y, z)), Vector((-side, 0, 0)))
    obj.location = at + normal * lift
    obj.rotation_euler = (normal.to_track_quat("X", "Z") @ Quaternion((1, 0, 0), math.radians(twist))).to_euler()
stick(i.box((0.3, 1.7, 1.15), (0, 0, 0), "steel", bevel=0.05), -2.6, -0.02, -1)
for y in (-3.2, -2.0):
    for z in (-0.4, 0.36): stick(i.ball(0.24, (0, 0, 0), "darkiron", detail=1), y, z, -1, 0.17)
for t in (40, -40): stick(i.box((0.16, 1.7, 0.42), (0, 0, 0), "tape" if t > 0 else "lightsteel", bevel=0.03), 0.8, 0.0, 1, 0.02 if t > 0 else 0.05, t)

# headlights: one good, one hanging off
i.cyl(0.62, 0.5, (-1.35, -5.25, 0.35), "darkiron", (90, 0, -8), top=0.5, sides=14, bevel=0.06)
i.ball((1.02, 0.4, 1.02), (-1.38, -5.5, 0.35), "cream", detail=2, shade=False)
i.torus(0.55, 0.09, (-1.38, -5.5, 0.35), "lightsteel", (90, 0, -8), sides=14, ring=5)
i.tube([(1.3, -5.15, 0.5), (1.4, -5.6, 0.55), (1.45, -5.75, 0.1), (1.4, -5.6, -0.2)], 0.06, color="red", sides=5, steps=3)
i.cyl(0.52, 0.45, (1.4, -5.5, -0.5), "darkiron", (128, 0, 12), top=0.4, sides=12, bevel=0.05)
i.ball((0.8, 0.8, 0.3), (1.34, -5.68, -0.64), "cream", (128, 0, 12), detail=2, shade=False)

# ---- inside --------------------------------------------------------------------------
i.box((1.9, 1.9, 0.9), (0, -0.3, FLOOR + 0.45), "blue", bevel=0.1)                 # milk crate
for s in (-1, 1): i.box((0.5, 0.1, 0.3), (s * 0.45, -1.27, FLOOR + 0.5), "darkiron", bevel=0)
i.box((2.0, 2.0, 0.4), (0, -0.3, FLOOR + 1.1), "red", bevel=0.16, segments=2)       # cushions
i.box((2.0, 0.42, 1.9), (0, 0.72, FLOOR + 2.1), "red", (-10, 0, 0), bevel=0.16, segments=2)
i.box((0.9, 0.06, 0.28), (0.3, 0.45, FLOOR + 2.3), "tape", (-10, 25, 0), bevel=0)
i.box((2.5, 0.5, 0.95), (0, -3.95, 0.95), "darkwood", (20, 0, 0), bevel=0.1)         # dashboard
for x, r in ((-0.75, 0.32), (0.05, 0.26), (0.7, 0.2)):
    i.cyl(r, 0.12, (x, -3.66, 1.06), "cream", (-70, 0, 0), sides=10, bevel=0)
    i.box((0.06, 0.05, r), (x + 0.04, -3.59, 1.1), "red", (20, 30, 0), bevel=0)
i.tube([(0, -2.6, FLOOR), (0, -2.5, -0.4), (0, -1.9, 0.5)], 0.09, color="darkiron", sides=6, steps=2)
i.ball(0.42, (0, -1.88, 0.6), "yellow", detail=2)

# ---- frame, windshield edge ----------------------------------------------------------
for s in (-1, 1):
    i.bar((s * 2.55, -3.95, 1.1), (s * 2.35, -3.9, 2.68), 0.13, "iron")
    i.bar((s * 2.75, 1.3, 1.1), (s * 2.4, 1.6, 2.95), 0.13, "iron")
i.bar((-2.75, 1.3, 1.2), (-0.7, 1.7, 3.1), 0.1, "darkrust")
i.box((1.5, 1.9, 0.12), (1.45, -2.4, 3.42), "darkwood", (0, -8, 12), bevel=0.04)        # board over a hole in the roof
for x, y in ((0.95, -3.1), (2.1, -2.85), (0.8, -1.9), (1.95, -1.65)): i.ball(0.2, (x, y, 3.56 - 0.04 * (x > 1.5)), "lightsteel", detail=1)
i.box((0.42, 2.2, 0.1), (-1.75, -1.2, 3.37), "tape", (0, -9, 25), bevel=0.03)

# ---- engine, bolted on the back in the open -------------------------------------------
i.box((2.4, 1.7, 1.5), (0, 3.2, 1.45), "iron", bevel=0.14)
for k in range(4): i.box((2.7, 1.45, 0.13), (0, 3.2, 1.0 + k * 0.34), "steel", bevel=0.03)
i.cyl(0.62, 0.5, (0, 3.2, 2.4), "red", sides=14, bevel=0.1)                            # pull-start cap
i.cyl(0.2, 0.3, (0, 3.2, 2.72), "darkiron", sides=8, bevel=0)
for s, up in ((-1, 0), (1, 0.35)):                                                       # exhausts
    i.tube([(s * 1.2, 3.4, 1.5), (s * 2.0, 3.6, 1.45), (s * 2.25, 4.3, 1.7 + up), (s * 2.35, 5.2, 2.3 + up)], [0.24, 0.26, 0.28, 0.36], color="darkrust", sides=9, steps=3)
    i.cyl(0.26, 0.06, (s * 2.355, 5.22, 2.33 + up), "black", (-55, 0, 0), sides=9, bevel=0)
i.box((0.95, 1.5, 1.7), (-2.05, 2.9, 0.0), "red", (0, 0, 4), bevel=0.14)                  # jerry can
i.box((0.06, 1.15, 0.2), (-2.54, 2.9, 0.0), "cream", (45, 0, 4), bevel=0)
i.box((0.06, 1.15, 0.2), (-2.55, 2.9, 0.0), "cream", (-45, 0, 4), bevel=0)
i.cyl(0.2, 0.3, (-2.05, 3.35, 0.95), "darkiron", sides=8, bevel=0)
i.box((1.06, 0.26, 1.8), (-2.05, 2.5, 0.0), "rope", (0, 0, 4), bevel=0.04)
# mast
i.cyl(0.3, 2.7, (0, 0.9, 2.75), "steel", sides=10, bevel=0)
i.cyl(0.62, 0.4, (0, 0.9, 3.5), "darkiron", sides=10, bevel=0.08)
i.box((0.6, 2.4, 0.3), (0, 2.0, 2.75), "darkiron", (0, 0, 0), bevel=0.06)                 # drive belt

# ---- lattice tail --------------------------------------------------------------------
A, B = 5.6, 12.6
def corner(k, y):
    t = (y - A) / (B - A); w = 0.62 * (1 - t) + 0.24 * t
    return [(-w, y, 0.72 + 0.35 * t), (w, y, 0.72 + 0.35 * t), (0, y, 1.75 - 0.15 * t)][k]
for k in range(3): i.bar(corner(k, A), corner(k, B), 0.13, "iron", sides=6)
N = 5
for n in range(N):
    y0, y1 = A + (B - A) * n / N, A + (B - A) * (n + 1) / N
    for k in range(3): i.bar(corner(k, y0), corner((k + 1) % 3, y1), 0.085, "darkrust" if (n + k) % 4 == 0 else "steel", sides=5)
    for k in range(3): i.bar(corner(k, y1), corner((k + 1) % 3, y1), 0.085, "steel", sides=5)
i.box((1.05, 0.7, 1.2), (0, 8.3, 1.15), "tape", (0, 0, 6), bevel=0.16, segments=2)           # a tape-wrapped break
# plank stabiliser, tied on
i.box((4.6, 1.05, 0.2), (0.2, 10.9, 1.75), "wood", (3, 5, 4), bevel=0.05)
i.box((4.6, 0.06, 0.03), (0.2, 10.75, 1.865), "darkwood", (3, 5, 4), bevel=0)
for x in (-0.28, 0.28): i.torus(0.55, 0.09, (x, 10.9, 1.5), "rope", (0, 90, 0), sides=10, ring=5)
# road sign on the fin
sx = 0.3
i.box((0.12, 1.85, 1.85), (sx, 12.75, 2.75), "black", (45, 0, 0), bevel=0.05)
i.box((0.12, 1.62, 1.62), (sx + 0.05, 12.75, 2.75), "yellow", (45, 0, 0), bevel=0.04)
i.box((0.1, 0.26, 0.75), (sx + 0.1, 12.75, 2.95), "black", bevel=0.03)
i.box((0.1, 0.26, 0.26), (sx + 0.1, 12.75, 2.3), "black", bevel=0.03)
i.cyl(0.24, 0.6, (-0.35, 12.7, 1.35), "darkiron", (0, 90, 0), sides=8, bevel=0)              # tail rotor axle

# ---- skids: a bent pipe and an old plank ----------------------------------------------
i.tube([(-3, -5.4, -1.9), (-3, -4.9, -2.45), (-3, -3.9, -2.68), (-3, 1, -2.7), (-3, 4.2, -2.68)], 0.22, color="iron", sides=8, steps=3)
i.plate([(-5.7, -1.95), (-5.45, -1.85), (-4.8, -2.42), (-3.9, -2.62), (4.3, -2.62), (4.3, -2.9), (-4.0, -2.9), (-5.0, -2.72)], 0.85, (3, 0, 0), "wood", (0, 0, 90), bevel=0.05)
i.box((0.95, 0.5, 0.36), (3, 3.4, -2.74), "tape", bevel=0.05)
for y in (-3.2, 1.4):
    for s in (-1, 1): i.tube([(s * 1.6, y, -1.6), (s * 2.5, y, -1.85), (s * 3, y, -2.65)], 0.17, color="iron", sides=7, steps=2)
    i.box((1.0, 0.45, 0.2), (3, y, -2.58), "darkiron", bevel=0.05)
# winch the magnet hangs from
i.box((1.3, 1.1, 0.5), (0, 0, -2.0), "darkiron", bevel=0.1)
i.cyl(0.42, 0.9, (0, 0, -2.3), "copper", (0, 90, 0), sides=12, bevel=0.05)

# ---- windshield: cracked, held with tape ----------------------------------------------
i.begin("glass")
bm = bmesh.new(); rows = []
for d in (0, 0.1):
    for z, push in ((1.3, 0), (2.2, 0.28), (3.05, 0.1)):
        rows.append([bm.verts.new((x * 2.4, -4.0 - (1 - abs(x) ** 2.4) * 1.0 - push * (1 - x * x) + d, z)) for x in (-1, -.75, -.4, 0, .4, .75, 1)])
for a, b in ((0, 1), (1, 2), (3, 4), (4, 5), (0, 3), (2, 5)):
    for k in range(6): bm.faces.new((rows[a][k], rows[a][k + 1], rows[b][k + 1], rows[b][k]))
for k in (0, 6):
    for a in (0, 1): bm.faces.new((rows[a][k], rows[a + 1][k], rows[a + 4][k], rows[a + 3][k]))
i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="glass", smooth=60)
i.begin("body")
for r in (38, -30): i.box((1.7, 0.07, 0.24), (1.0, -5.12, 2.2), "tape", (0, r, 11), bevel=0)

# ---- rotor: one real blade, one plank --------------------------------------------------
P = (0, 0.9, 4.15)
i.begin("rotor", P)
def at(x, y=0, z=0): return (P[0] + x, P[1] + y, P[2] + z)
i.cyl(0.75, 0.5, at(0), "darkiron", sides=12, bevel=0.1)
i.cyl(0.36, 0.4, at(0, 0, 0.4), "copper", sides=6, bevel=0.05)
i.box((3.2, 0.7, 0.24), at(0), "iron", bevel=0.05)
i.box((8.6, 1.45, 0.17), at(5.6), "steel", (5, 0, 0), bevel=0.06)
i.box((1.0, 1.5, 0.19), at(9.45), "yellow", (5, 0, 0), bevel=0.06)
i.box((1.1, 1.56, 0.27), at(5.2), "tape", (5, 0, 9), bevel=0.06)
i.box((8.8, 1.3, 0.22), at(-5.6), "wood", (-5, 0, 1.5), bevel=0.05)
for y in (-0.22, 0.25): i.box((8.4, 0.05, 0.03), at(-5.6, y, 0.115 - y * 0.087), "darkwood", (-5, 0, 1.5), bevel=0)
for x in (-1.25, 1.25):
    for y in (-0.18, 0.18): i.ball(0.24, at(x, y, 0.14), "lightsteel", detail=1)

# ---- tail rotor: a desk fan -----------------------------------------------------------
P = (-0.72, 12.7, 1.35)
i.begin("tailrotor", P)
i.ball((0.45, 0.62, 0.62), P, "copper", detail=2)
for k in range(3):
    a = math.radians(120 * k + 20)
    o = i.box((0.1, 0.72, 1.35), (P[0], P[1] - math.sin(a) * 0.85, P[2] + math.cos(a) * 0.85), "teal", bevel=0.045, taper=1.0)
    o.rotation_euler = (a, 0, 0)

i.finish()
