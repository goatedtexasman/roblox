import math
from mathutils import Matrix, Vector
from kit import Item

i = Item("Universe", size=3.95)

# Gold pocket-watch case, face to the front, star engraved on the back
i.lathe([(1.4, 0.42), (1.6, 0.34), (1.68, 0.05), (1.6, -0.28), (1.2, -0.6), (0, -0.74)], color="gold", rot=(90, 0, 0), sides=24, smooth=60)
i.torus(1.36, 0.14, (0, -0.42, 0), "palegold", rot=(90, 0, 0), sides=24, ring=4)
star = [((0.62 if k % 2 == 0 else 0.27) * math.sin(k * math.pi / 5), (0.62 if k % 2 == 0 else 0.27) * math.cos(k * math.pi / 5)) for k in range(10)]
i.plate(star, 0.2, (0, 0.71, 0), "darkpurple", bevel=0)
# Winding crown and a bow that flopped over
i.cyl(0.2, 0.4, (0, 0, 1.78), "darkgold", sides=10, bevel=0)
i.cyl(0.36, 0.32, (0, 0, 2.0), "gold", sides=12, bevel=0)
i.torus(0.42, 0.12, (0.1, 0, 2.44), "gold", rot=(90, 14, 0), sides=12, ring=5)

# The orb: deep space bulging out of the bezel
DOME = 0.62


def on(x, z, up=0.0):
    r = min(math.hypot(x, z) / 1.3, 0.99)
    return (x, -0.4 - DOME * math.sqrt(1 - r * r) - up, z)


i.lathe([(1.3 * math.sin(a), 0.4 + DOME * math.cos(a)) for a in (math.radians(d) for d in (90, 70, 48, 25, 0))],
        color="plum", rot=(90, 0, 0), sides=22, smooth=80)
for arm in range(3):
    pts = []
    for k in range(6):
        a = math.radians(arm * 120 + k * 40 + 20); r = 0.16 + k * 0.19
        pts.append(on(r * math.cos(a), r * math.sin(a) * 0.92, 0.0))
    i.tube(pts, [0.2, 0.21, 0.19, 0.15, 0.1, 0.04], color="magenta", glow=True, sides=4, steps=2)
i.ball((0.6, 0.42, 0.56), on(0, 0, 0.05), "lemon", detail=2, shade=False)
SPARK = [((1 if k % 2 == 0 else 0.36) * math.sin(k * math.pi / 4), (1 if k % 2 == 0 else 0.36) * math.cos(k * math.pi / 4)) for k in range(8)]
for x, z, s in ((-0.6, 0.72, .25), (-0.9, -0.36, .18), (0.55, 0.85, .17)):
    n = Vector((x * 0.6, -1, z * 0.6)).normalized()
    p = i.plate([(a * s, b * s) for a, b in SPARK], 0.08, color="white", bevel=0, shade=False)
    p.data.transform(Matrix.Translation(on(x, z, 0.02)) @ (-n).to_track_quat("Y", "Z").to_matrix().to_4x4())

# Shine, so the orb reads as glass
i.tube([on(1.1 * math.cos(math.radians(d)), 1.1 * math.sin(math.radians(d)), -0.02) for d in (152, 166, 180, 194)], [0.03, 0.08, 0.08, 0.03], color="white", sides=4, steps=1, shade=False)

# An orbit that got out: glowing ring on two gold pivots, with its planets
T = Matrix.Rotation(math.radians(24), 4, "Y") @ Matrix.Rotation(math.radians(26), 4, "X")
o = i.torus(2.12, 0.125, (0, 0, 0), "cyan", sides=27, ring=5, glow=True); o.data.transform(T)
for deg, s, c in ((-112, 0.6, "orange"), (0, 0.5, "sky"), (180, 0.4, "mint")):
    a = math.radians(deg)
    i.ball(s, T @ Vector((2.12 * math.cos(a), 2.12 * math.sin(a), 0)), c, detail=2)
for s in (-1, 1):
    i.tube([T @ Vector((s * 1.5, 0, 0)), T @ Vector((s * 2.1, 0, 0))], 0.11, color="darkgold", sides=6, steps=1)

# Stand
i.lathe([(0, -2.1), (1.0, -2.1), (1.08, -1.98), (0.95, -1.84), (0.42, -1.7), (0.36, -1.45)], color="gold", sides=16, smooth=50)
i.finish()
