import math
from mathutils import Matrix, Vector
from kit import Item

i = Item("Plunger", size=3.9)

# Rubber cup, fat and squashy, hollow underneath
i.lathe([(0, 0.35), (1.2, 0.0), (1.52, 0.0), (1.6, 0.11), (1.46, 0.25), (1.18, 0.4), (1.2, 0.72), (1.1, 1.0),
         (0.9, 1.24), (0.55, 1.42), (0.3, 1.5)], color="red", sides=20, smooth=50)
i.torus(1.2, 0.1, (0, 0, 0.48), "gold", sides=20, ring=5)

# Everything above the cup leans a little, like it has been bowed to
n = len(i.pieces)

# Ermine collar
i.torus(0.52, 0.25, (0, 0, 1.52), "white", sides=14, ring=6)
for k in range(8):
    a = math.radians(k * 45 + 22)
    i.lathe([(0, -0.17), (0.13, -0.04), (0, 0.16)], (0.7 * math.sin(a), -0.7 * math.cos(a), 1.5 + 0.06 * (-1) ** k), "black", rot=(0, 0, math.degrees(a) + 45), sides=4, smooth=0, shade=False)

# Turned gold handle
i.lathe([(0.3, 1.4), (0.3, 1.9), (0.27, 2.08), (0.34, 2.25), (0.38, 2.38), (0.34, 2.5), (0.27, 2.66), (0.31, 3.5),
         (0.4, 3.62), (0.4, 3.76), (0.3, 3.85), (0.3, 4.0)], color="gold", sides=12, smooth=45)
i.torus(0.4, 0.09, (0, 0, 3.69), "darkgold", sides=12, ring=5)

# Purple ceremonial bow
bow = i.ball((0.85, 0.36, 0.56), (-0.45, -0.38, 2.42), "purple", rot=(0, 18, 12), detail=2)
tail = i.plate([(-0.16, 0), (0.16, 0), (0.24, -0.95), (0.02, -0.76), (-0.22, -0.9)], 0.13, (-0.2, -0.46, 2.36), "darkpurple", rot=(-20, 14, 0), bevel=0.04, segments=1)
i.mirror(bow, tail)
i.ball((0.36, 0.34, 0.4), (0, -0.46, 2.42), "gold", detail=2)

# Crown setting and one ridiculous gem
i.lathe([(0.2, 3.85), (0.46, 3.98), (0.5, 4.12), (0.4, 4.14), (0, 4.05)], color="gold", sides=12, smooth=45)
for k in range(5):
    a = math.radians(k * 72)
    s, c = math.sin(a), -math.cos(a)
    i.tube([(0.42 * s, 0.42 * c, 4.0), (0.62 * s, 0.62 * c, 4.22), (0.6 * s, 0.6 * c, 4.52)], [0.13, 0.12, 0.05], color="gold", sides=6, steps=1, smooth=75)
    i.ball(0.2, (0.6 * s, 0.6 * c, 4.56), "palegold", detail=1)
i.lathe([(0, 3.95), (0.62, 4.62), (0.62, 4.74), (0.36, 5.05), (0, 5.05)], color="cyan", sides=8, smooth=0)
M = Matrix.Translation((0, 0, 1.3)) @ Matrix.Rotation(math.radians(6), 4, "Y") @ Matrix.Translation((0, 0, -1.3))
for o in i.pieces[n:]: o.matrix_basis = M @ o.matrix_basis
i.finish()
