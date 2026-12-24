"""The starter magnet: a dented drum lid wound with copper wire, run off a car battery,
with bits of junk already stuck to it."""
import math
from kit import Item

i = Item("TrashMagnet", 4500)
i.loft([(-1.5, 2.55, 2.55, 0), (-1.5, 2.9, 2.9, 0), (-1.38, 3.0, 3.0, 0), (-0.85, 3.0, 3.0, 0), (-0.75, 2.6, 2.6, 0), (0.35, 2.6, 2.6, 0),
        (0.45, 2.9, 2.9, 0), (0.8, 2.85, 2.85, 0), (0.95, 2.6, 2.6, 0), (1.05, 1.2, 1.2, 0)], "A0522F", power=2, dent=0.22, sides=24)
i.cyl(3.02, 0.42, (0, 0, -1.2), "steel", sides=24, bevel=0.08)                       # worn steel lip
i.cyl(2.45, 0.2, (0, 0, -1.46), "iron", sides=20, bevel=0)                         # the face that grabs
i.cyl(1.0, 0.3, (0, 0, -1.48), "red", sides=16, bevel=0)
for k in range(5):                                                                   # wobbly copper winding
    i.torus(2.66 + 0.05 * (k % 2), 0.15, (0.03 * (-1) ** k, 0.02 * k, -0.62 + k * 0.23), "copper", ((-1) ** k * 1.6, 1.2 * (k % 3 - 1), k * 40), sides=20, ring=5)
i.tube([(2.6, -0.6, 0.3), (3.1, -0.9, 0.5), (2.7, -1.0, 1.2), (1.5, -0.6, 1.35)], 0.1, color="copper", sides=6, steps=3)
# plate and tape patch on the rim
i.box((1.5, 0.14, 0.75), (-1.2, -2.72, -1.08), "steel", (0, 4, -24), bevel=0.04)
for x, y in ((-1.7, -2.6), (-0.72, -2.98)): i.ball(0.18, (x, y, -1.08), "darkiron", detail=1)
i.box((1.2, 0.9, 0.12), (-1.75, 1.2, 1.03), "tape", (0, 0, 35), bevel=0.03)

# car battery held on with a strap
i.box((2.2, 1.35, 1.15), (0.1, 0.1, 1.55), "darkiron", (0, 0, 12), bevel=0.09)
i.box((2.3, 1.45, 0.25), (0.1, 0.1, 2.1), "blue", (0, 0, 12), bevel=0.07)
i.box((0.42, 1.55, 1.36), (0.1, 0.1, 1.6), "yellow", (0, 0, 12), bevel=0.05)
for x, y, c in ((-0.62, -0.05, "red"), (0.82, 0.25, "black")):
    i.cyl(0.17, 0.3, (x, y, 2.35), "lightsteel", sides=8, bevel=0)
    i.box((0.42, 0.3, 0.24), (x, y, 2.46), c, bevel=0.05)
i.tube([(-0.62, -0.1, 2.46), (-1.5, -0.6, 2.5), (-2.0, -1.0, 1.7), (-1.9, -1.1, 0.95)], 0.11, color="red", sides=6, steps=3)
i.tube([(0.82, 0.3, 2.46), (1.7, 0.9, 2.45), (2.0, 1.3, 1.6), (1.8, 1.4, 0.9)], 0.11, color="black", sides=6, steps=3)

# three odd hangers up to one ring. The rope ends at the ring, z = 4.1
TOP = (0, 0, 3.75)
i.torus(0.42, 0.13, (0, 0, 4.05), "steel", (90, 0, 20), sides=14, ring=6)
def hang(a): return (2.35 * math.cos(math.radians(a)), 2.35 * math.sin(math.radians(a)), 0.95)
def chain(a, b, n):
    from mathutils import Vector
    a, b = Vector(a), Vector(b); d = b - a
    for k in range(n):
        o = i.torus(0.2, 0.075, a + d * (k + 0.5) / n, "steel", sides=6, ring=4)
        o.scale = (1.0, 1.55, 1.0)
        o.rotation_euler = (d.to_track_quat("Y", "Z") @ __import__("mathutils").Quaternion((0, 1, 0), math.radians(90 * (k % 2)))).to_euler()
chain(hang(-150), TOP, 8)
chain(hang(-30), TOP, 8)
i.tube([hang(90), (0, 1.3, 2.4), TOP], 0.14, color="rope", sides=7, steps=2)
for a in (-150, -30, 90): i.cyl(0.32, 0.3, (hang(a)[0], hang(a)[1], 1.0), "iron", sides=8, bevel=0)
i.torus(0.24, 0.1, (0, 0.1, 3.68), "rope", sides=8, ring=5)

# junk that is already stuck
i.cyl(0.48, 1.05, (2.85, -1.75, -0.35), "lightsteel", (78, 0, 40), sides=12, bevel=0.05)    # tin can
i.cyl(0.5, 0.55, (2.85, -1.75, -0.35), "red", (78, 0, 40), sides=12, bevel=0)
i.tube([(-3.0, -0.9, -0.5), (-3.15, -0.2, -0.1), (-3.0, 0.5, 0.3)], 0.09, color="lightsteel", sides=5, steps=2)     # spoon
i.ball((0.22, 0.75, 0.5), (-2.95, 0.8, 0.45), "lightsteel", (28, 0, -8), detail=2)
i.cyl(0.4, 0.24, (0.4, -2.95, -0.1), "yellow", (90, 0, 5), sides=6, bevel=0.04)              # nut
i.cyl(0.18, 0.3, (0.4, -2.97, -0.1), "black", (90, 0, 5), sides=8, bevel=0)
i.torus(0.55, 0.14, (0.6, 2.95, -0.2), "teal", (80, 20, 0), sides=10, ring=5)                 # small gear
for k in range(6):
    a = math.radians(60 * k)
    x, z = 0.72 * math.cos(a), 0.72 * math.sin(a)
    i.box((0.24, 0.26, 0.24), (0.6 + x, 2.97, -0.2 + z), "teal", (0, -math.degrees(a), 0), bevel=0)
i.finish()
