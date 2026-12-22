import math
from kit import Item

i = Item("Trophy", size=3.8)

# Cheap wooden base with the brutal truth on it
i.box((2.3, 1.7, 0.8), (0, 0, 0.4), "brown", bevel=0.12, taper=0.93, segments=1, smooth=50)
i.box((1.7, 1.25, 0.3), (0, 0, 0.9), "wood", bevel=0.1, segments=1, smooth=50)
i.box((1.75, 0.14, 0.58), (0, -0.84, 0.4), "palegold", rot=(-4, 0, 0), bevel=0.05, segments=1, shade=False)
def pen(x, *pts, steps=1):
    i.tube([(x + px, -0.93 + (z - 0.4) * 0.07, z) for px, z in pts], 0.06, color="darkbrown", sides=5, steps=steps, shade=False)
pen(-0.62, (0.06, 0.6), (-0.13, 0.36), (0.17, 0.36)); pen(-0.62, (0.08, 0.48), (0.08, 0.2))
pen(-0.2, (-0.14, 0.58), (0.14, 0.58), (-0.02, 0.2))
pen(0.2, (-0.15, 0.58), (0.15, 0.58)); pen(0.2, (0, 0.58), (0, 0.2))
pen(0.6, (-0.12, 0.6), (-0.12, 0.2)); pen(0.6, (0.13, 0.6), (0.13, 0.2)); pen(0.6, (-0.12, 0.4), (0.13, 0.4))

# Bent stem, tilted cup
i.lathe([(0.62, 1.0), (0.58, 1.14), (0.3, 1.24), (0.22, 1.4), (0.36, 1.5), (0.36, 1.6), (0.24, 1.7), (0.3, 1.95)], color="darkgold", sides=10, smooth=45)
cup = i.lathe([(0, 1.72), (0.42, 1.76), (0.82, 2.0), (1.05, 2.45), (1.12, 2.95), (1.16, 3.35), (1.3, 3.42), (1.34, 3.52), (1.28, 3.62), (1.1, 3.6),
               (1.0, 3.2), (0, 3.0)], color="gold", sides=19, smooth=50)
def tilt(x, z): return x + (z - 1.8) * 0.09
for v in cup.data.vertices:
    v.co.x = tilt(v.co.x, v.co.z)

# Proud face
n = len(i.pieces)
i.eyes(0.4, -0.98, 2.88, 0.56, look=(-0.2, 0.5))
i.tube([(-0.4, -0.98, 2.42), (-0.2, -1.02, 2.28), (0.08, -1.03, 2.26), (0.4, -0.96, 2.46)], 0.075, color="darkbrown", sides=5, steps=2)
i.tube([(-0.66, -0.98, 3.24), (-0.42, -1.12, 3.34), (-0.18, -1.14, 3.26)], 0.08, color="crust", sides=5, steps=2)
i.tube([(0.18, -1.14, 3.24), (0.42, -1.1, 3.22), (0.66, -0.98, 3.1)], 0.08, color="crust", sides=5, steps=2)
for o in i.pieces[n:]: o.location.x += 0.08

# Arm on hip (a proper trophy handle) and a thumbs up
i.tube([(1.15, 0, 3.1), (1.75, 0, 3.15), (1.95, 0, 2.7), (1.6, -0.02, 2.25), (0.95, 0, 2.1)], [0.17, 0.17, 0.17, 0.16, 0.14], color="gold", sides=7, steps=2, smooth=70)
i.tube([(-0.85, 0, 2.3), (-1.45, -0.05, 2.1), (-1.8, -0.15, 2.45), (-1.8, -0.2, 2.75)], [0.15, 0.17, 0.17, 0.17], color="gold", sides=7, steps=2, smooth=70)
i.torus(0.2, 0.09, (-1.8, -0.2, 2.76), "white", sides=9, ring=4)
i.box((0.6, 0.46, 0.62), (-1.8, -0.22, 3.12), "white", bevel=0.16, segments=1, smooth=50)
for k in range(3):
    i.box((0.56, 0.26, 0.2), (-1.78, -0.47, 2.93 + 0.19 * k), "white", rot=(0, 0, 6), bevel=0.085, segments=1, smooth=60)
i.tube([(-1.92, -0.22, 3.3), (-1.97, -0.22, 3.56), (-2.03, -0.22, 3.78), (-2.05, -0.22, 3.9)], [0.17, 0.17, 0.15, 0.06], color="white", sides=8, steps=1, smooth=80)

# Sticking plaster
def C(deg, z):
    r = 1.05 + 0.13 * (z - 2.45)
    a = math.radians(deg)
    return (tilt(r * math.sin(a), z), -r * math.cos(a), z)
i.box((0.62, 0.12, 0.22), (-0.66, -0.7, 2.3), "blush", rot=(24, 32, -42), bevel=0.04, segments=1)
i.box((0.2, 0.15, 0.2), (-0.665, -0.71, 2.3), "white", rot=(24, 32, -42), bevel=0.03, segments=1)
# ...which is not quite holding this crack together
i.tube([C(-63, 3.4), C(-50, 3.12), C(-60, 2.92), C(-45, 2.66), C(-50, 2.4)], [0.085, 0.08, 0.07, 0.065, 0.05], color="crust", sides=5, steps=1)
i.finish()
