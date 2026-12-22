import math
from kit import Item

i = Item("Toilet", size=3.9)

# Bowl (stretched front to back)
def oval(o, y=-0.45, k=1.18):
    o.scale = (1, k, 1); o.location.y = y; return o
oval(i.lathe([(0.95, 0.12), (1.0, 0.22), (0.92, 0.34), (0.68, 0.5), (0.56, 0.78), (0.66, 1.05), (1.0, 1.32), (1.2, 1.62), (1.2, 1.78), (0.86, 1.78),
              (0.7, 1.5)], color="gold", sides=22, smooth=50))
oval(i.torus(0.62, 0.09, (0, 0, 0.62), "palegold", sides=16, ring=4))
oval(i.lathe([(0.8, 1.76), (1.24, 1.76), (1.33, 1.86), (1.24, 1.98), (0.92, 1.98), (0.8, 1.86), (0.8, 1.76)], color="palegold", sides=22, smooth=50))
oval(i.cyl(0.84, 0.12, (0, 0, 1.66), "cyan", sides=16, bevel=0, glow=True))
i.box((1.1, 1.1, 1.1), (0, 0.8, 1.0), "gold", bevel=0.14, segments=1, smooth=50)
# lion feet
for x, y in ((-0.75, -1.15), (0.75, -1.15), (-0.7, 0.4), (0.7, 0.4)):
    i.lathe([(0.27, 0), (0.33, 0.12), (0.26, 0.32), (0, 0.42)], (x, y, 0), "darkgold", sides=8, smooth=80)

# Tank
i.box((2.5, 0.95, 2.0), (0, 1.15, 2.62), "gold", bevel=0.16, taper=1.06, segments=1, smooth=50)
i.box((1.7, 0.14, 1.2), (0, 1.62, 2.65), "darkgold", rot=(-1.5, 0, 0), bevel=0.05, segments=1)
i.box((2.9, 1.25, 0.32), (0, 1.13, 3.68), "palegold", bevel=0.13, segments=1, smooth=50)

# Seat lid, up, with a crest
i.cyl(0.98, 0.2, (0, 0.5, 2.7), "darkgold", rot=(84, 0, 0), sides=18, bevel=0.07, segments=1, smooth=50).scale = (1, 0.82, 1)
i.plate([(-0.5, -0.3), (0.5, -0.3), (0.62, 0.4), (0.27, 0.1), (0, 0.5), (-0.27, 0.1), (-0.62, 0.4)], 0.16, (0, 0.37, 2.68), "palegold", rot=(-6, 0, 0), bevel=0.05, segments=1)
for x, z in ((-0.62, 3.1), (0, 3.2), (0.62, 3.1)): i.ball(0.2, (x, 0.32, z), "hotpink", detail=1)

# Ruby finial and flush lever
i.lathe([(0.5, 3.78), (0.5, 3.9), (0.25, 3.96), (0.3, 4.08), (0, 4.08)], (0, 1.13, 0), "gold", sides=10)
i.lathe([(0, 3.95), (0.4, 4.25), (0.4, 4.35), (0.22, 4.54), (0, 4.54)], (0, 1.13, 0), "hotpink", sides=8, smooth=0)
i.tube([(1.05, 0.62, 3.1), (1.12, 0.42, 3.1), (1.45, 0.38, 2.95)], 0.09, color="darkgold", sides=8, steps=2)
i.ball(0.36, (1.52, 0.38, 2.93), "hotpink", detail=1, smooth=0)

# Loo roll
i.cyl(0.1, 0.8, (-1.55, 1.0, 2.45), "darkgold", rot=(0, 90, 0), sides=8, bevel=0)
i.cyl(0.4, 0.55, (-1.62, 1.0, 2.45), "white", rot=(0, 90, 0), sides=14, bevel=0.07, segments=1, smooth=50)
i.box((0.5, 0.12, 0.85), (-1.62, 0.63, 2.05), "white", rot=(4, 0, 0), bevel=0.04, segments=1)
i.ball(0.28, (-1.98, 1.0, 2.45), "gold", detail=1)
i.finish()
