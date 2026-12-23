"""Steel: the bank vault. Clean, heavy, round vault door. The reference for the other five."""
import math
from kit import Safe

i = Safe("Steel")
F = -2.3                                       # front face of the body

# body: steel box in a dark armoured frame
i.box((4.5, 4.4, 4.5), (0, 0.05, 0), "steel", bevel=0.2, segments=1)
for z in (-2.1, 2.2):
    i.box((5.1, 5.0, 0.75), (0, 0.05, z), "darkgrey", bevel=0.18, segments=1)
for x in (-1, 1):
    for y in (-2.05, 2.15):
        i.box((0.75, 0.75, 4), (x * 2.13, y, 0), "darkgrey", bevel=0.12, segments=1)
        i.cyl(0.55, 0.5, (x * 1.9, y * 0.9, -2.55), "charcoal", top=0.45, sides=12, bevel=0)
        for z in (-2.1, 2.2):
            i.ball(0.34, (x * 2.13, y + math.copysign(0.42, y), z), "lightgrey", detail=1)

# round vault door
i.cyl(1.92, 0.5, (0, F - 0.05, 0.05), "charcoal", rot=(90, 0, 0), sides=28, bevel=0)
i.cyl(1.68, 0.5, (0, F - 0.25, 0.05), "lightgrey", rot=(90, 0, 0), sides=28, bevel=0.14, segments=1)
i.cyl(1.2, 0.3, (0, F - 0.47, 0.05), "steel", rot=(90, 0, 0), sides=24, bevel=0)
for k in range(8):
    a = math.radians(45 * k + 22.5)
    i.ball(0.3, (1.42 * math.cos(a), F - 0.52, 0.05 + 1.42 * math.sin(a)), "darkgrey", detail=1)
for z in (-0.85, 0.95):                        # hinges
    i.cyl(0.24, 0.75, (-1.98, F - 0.32, z), "darkgrey", sides=10, bevel=0.05, segments=1)
    i.box((0.9, 0.22, 0.42), (-1.6, F - 0.42, z), "darkgrey", bevel=0.06, segments=1)

# ship's wheel, turned a little so it looks used
Y = F - 0.85
i.cyl(0.2, 0.6, (0, F - 0.65, 0.05), "charcoal", rot=(90, 0, 0), sides=10, bevel=0)
i.torus(0.72, 0.12, (0, Y, 0.05), "red", rot=(90, 0, 0), sides=16, ring=5)
for k in range(5):
    a = math.radians(72 * k + 12)
    c, s = math.cos(a), math.sin(a)
    i.cyl(0.09, 1.0, (0.55 * c, Y, 0.05 + 0.55 * s), "red", rot=(0, 90 - math.degrees(a), 0), sides=6, bevel=0)
    i.ball(0.32, (1.08 * c, Y, 0.05 + 1.08 * s), "red", detail=1, smooth=80)
i.ball((0.55, 0.4, 0.55), (0, Y - 0.05, 0.05), "lightgrey", detail=2)

# sides: pressed panel with bolts. Back: vents
for x in (-1, 1):
    i.box((0.3, 2.9, 2.7), (x * 2.2, 0.05, 0.05), "lightgrey", bevel=0.12, segments=1)
    i.box((0.3, 2.1, 1.9), (x * 2.28, 0.05, 0.05), "steel", bevel=0.1, segments=1)
    for y in (-1.15, 1.25):
        for z in (-1.05, 1.15):
            i.ball(0.24, (x * 2.35, y, z), "darkgrey", detail=1)
i.box((2.9, 0.3, 2.7), (0, 2.25, 0.05), "lightgrey", bevel=0.12, segments=1)
for z in (-0.75, -0.2, 0.35, 0.9):
    i.box((2.1, 0.3, 0.26), (0, 2.36, z), "darkgrey", rot=(20, 0, 0), bevel=0.06, segments=1)

# a carrying handle on top
i.tube([(-1.0, 0.05, 2.4), (-0.9, 0.05, 2.95), (0, 0.05, 3.05), (0.9, 0.05, 2.95), (1.0, 0.05, 2.4)], 0.17, color="charcoal", sides=8, steps=3)
for x in (-1, 1):
    i.box((0.7, 0.8, 0.25), (x * 1.0, 0.05, 2.62), "charcoal", bevel=0.08, segments=1)
i.finish()
