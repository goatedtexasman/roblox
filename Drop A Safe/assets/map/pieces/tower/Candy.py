"""CANDY LAND floor and the storey above it. The reference for the other themes."""
import math
from kit import Piece

R = math.radians


def hazard(p, black="black", yellow="yellow"):
    """Hazard edge along both outer sides of a slab quarter: yellow rim with slanted black stripes."""
    p.box((28.2, 2, .6), (14.1, -27, -.28), yellow, bevel=.12, segments=1, shade=False)
    p.box((2, 26, .6), (27, -13, -.28), yellow, bevel=.12, segments=1, shade=False)
    for k in range(5):
        x = 3 + k * 5.6
        if x < 26: p.plate([(-1.9, -.97), (.5, -.97), (1.9, .97), (-.5, .97)], .06, (x, -27, .035), black, rot=(-90, 0, 0), bevel=0, shade=False)
        y = -2.8 - k * 5.6
        if y > -25: p.plate([(-1.9, -.97), (.5, -.97), (1.9, .97), (-.5, .97)], .06, (27, y, .035), black, rot=(-90, 0, 90), bevel=0, shade=False)


# ---- floor: pink wafer squares under white icing that drips over the edge
p = Piece("CandySlab", budget=1600)
p.box((27.9, 27.9, 1.6), (13.95, -13.95, -.95), "rose", bevel=0)
for a in range(4):
    for b in range(4):
        c = "pink" if (a + b) % 2 else "blush"
        p.box((6.3, 6.3, .5), (3.25 + a * 6.5, -3.25 - b * 6.5, -.25), c, bevel=.14, segments=1, shade=False)
hazard(p)
p.box((28, 28, 1.5), (14, -14, -2.4), "cream", bevel=.3, segments=1)     # cake layer
p.box((28.3, 1.2, 1.5), (14.15, -27.7, -1.3), "white", bevel=.45, segments=2)
p.box((1.2, 28.3, 1.5), (27.7, -14.15, -1.3), "white", bevel=.45, segments=2)
for k, (length, r) in enumerate([(3.4, 1.0), (6.2, 1.3), (2.4, .9), (4.6, 1.2), (7, 1.1)]):
    for side in (0, 1):
        t = 3.2 + k * 5.4
        at = (t, -27.4) if side == 0 else (27.4, -t)
        L = length if side == 0 else [4.8, 2.6, 6.4, 3.2, 5.2][k]
        p.lathe([(0, -L - r), (r * .8, -L - r * .55), (r, -L), (r * .8, -L * .5), (r * .95, 0)], (*at, -1.2), "white", sides=9)
for k in range(3):                                                            # wafer ribs seen from below
    p.box((24, 1.4, .8), (13, -5 - k * 8, -3.3), "pink", bevel=.2, segments=1)
p.cull(lambda c, n: c.z > -1.2 and c.z < -.2 and abs(n.z) < .1 and c.x < 25 and c.y > -25)
p.cull(lambda c, n: max(abs(c.x), abs(c.y)) < 4.6 and n.z > .5)
p.cull(lambda c, n: (c.x < .02 and n.x < -.9) or (c.y > -.02 and n.y > .9))
p.finish()

# ---- core: gingerbread with icing round lit sugar windows
p = Piece("CandyCore", budget=700)
p.box((9.6, 9.6, 20), (0, 0, 10), "bread", bevel=0)
sides = []
sides += [p.box((6.6, .5, 10.8), (0, -4.8, 10), "white", bevel=.4, segments=1),
          p.box((5.3, .3, 9.5), (0, -4.97, 10), "lemon", glow=True, bevel=0),
          p.box((.6, .4, 9.8), (0, -5.0, 10), "white", bevel=0), p.box((5.6, .4, .6), (0, -5.0, 10.5), "white", bevel=0)]
for x, z, c in ((-3.6, 2.2, "hotpink"), (0, 2.2, "lime"), (3.6, 2.2, "sky"), (-3.6, 17.8, "sky"), (0, 17.8, "hotpink"), (3.6, 17.8, "lime")):
    sides.append(p.ball((1.5, .9, 1.5), (x, -4.75, z), c, detail=1, smooth=80))
sides.append(p.cyl(.75, 20, (-4.6, -4.6, 10), "white", sides=8, bevel=0))
p.spin(4, *sides)
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 19.95))
p.finish()

# ---- column: fat candy cane pole, stripes climb one turn per piece
p = Piece("CandyColumn", budget=300)
p.cyl(1.5, 15, (0, 0, 7.5), "white", sides=12, bevel=0)
p.tube([(1.12 * math.cos(R(a)), 1.12 * math.sin(R(a)), a / 360 * 15) for a in range(0, 361, 30)], .62, color="hotpink", sides=5, steps=1)
p.tube([(-1.12 * math.cos(R(a)), -1.12 * math.sin(R(a)), a / 360 * 15) for a in range(0, 361, 30)], .62, color="hotpink", sides=5, steps=1)
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 14.95))
p.finish()

# ---- truss: two crossed candy sticks with a sweet in the middle
p = Piece("CandyTruss", budget=600)
ang = math.degrees(math.atan2(29, 47)); L = math.hypot(47, 29)
p.box((47.4, 1.7, 1.7), (0, 0, .85), "hotpink", bevel=.4, segments=1)
for s, y in ((1, -.12), (-1, .12)):
    p.cyl(.95, L, (0, y, 15.5), "white", rot=(0, 90 - s * ang, 0), sides=8, bevel=0)
    for k in range(-4, 5):
        if k: p.cyl(1.05, 2.4, (k * 5.4 * math.cos(R(ang)), y, 15.5 + s * k * 5.4 * math.sin(R(ang))), "pink", rot=(0, 90 - s * ang, 0), sides=8, bevel=0)
p.cyl(3.1, 1.5, (0, 0, 15.5), "yellow", rot=(90, 0, 0), sides=14, bevel=.35, segments=1)
p.cyl(1.7, 1.8, (0, 0, 15.5), "white", rot=(90, 0, 0), sides=10, bevel=.2, segments=1)
p.finish()

# ---- A: swirly lollipop with a face, gumdrops at its feet
p = Piece("CandyDecorA", budget=1300)
p.cyl(.5, 7, (0, .1, 3), "white", sides=10, bevel=0)
p.cyl(3.1, 1.3, (0, 0, 8.6), "hotpink", rot=(90, 0, 0), sides=22, bevel=.4)
swirl = [((.35 + a / 720 * 2.25) * math.cos(R(a)), -.62, 8.6 + (.35 + a / 720 * 2.25) * math.sin(R(a))) for a in range(0, 721, 40)]
p.tube(swirl, .3, color="white", sides=5, steps=1)
p.mirror(p.tube([(x, -y, z) for x, y, z in swirl], .3, color="white", sides=5, steps=1)); p.pieces.pop(-2)
p.eyes(.95, -.85, 9.2, size=1.35, look=(.3, -.4))
p.tube([(-.7, -.95, 7.7), (0, -1.0, 7.35), (.7, -.95, 7.7)], .16, color="darkred", sides=6, steps=3, shade=False)
bow = [p.ball((1.7, .8, 1.2), (.9, -.35, 5.3), "yellow", rot=(0, -18, 0), detail=2)]
p.mirror(*bow); p.ball(.75, (0, -.55, 5.3), "orange", detail=2)
for x, y, d, c in ((1.9, -1.1, 2.6, "green"), (-1.9, -.6, 2.2, "amber"), (.4, 1.8, 2.4, "purple")):
    p.lathe([(d * .52, 0), (d * .5, d * .3), (d * .36, d * .7), (d * .16, d * .88), (0, d * .92)], (x, y, 0), c, sides=12, smooth=70)
p.hull("cyl", (1.6, 8), (0, 0, 4), color="white"); p.hull("box", (6, 1.4, 6), (0, 0, 8.6), color="hotpink")
p.hull("ball", 2.6, (1.9, -1.1, .4), color="green")
p.finish()

# ---- B: cupcake with a cherry, a candy cane stuck in it
p = Piece("CandyDecorB", budget=1300)
p.lathe([(2.1, 0), (2.9, 3), (2.6, 3.2), (0, 3.2)], color="teal", sides=16, smooth=20)
for k in range(8):
    a = k * math.pi / 4
    p.box((.5, .5, 3), (2.45 * math.cos(a), 2.45 * math.sin(a), 1.5), "mint", rot=(0, math.degrees(.26), math.degrees(a)), bevel=0)
for r, z, h in ((3.1, 3.5, 1.7), (2.4, 4.7, 1.6), (1.6, 5.8, 1.4)):
    p.torus(r - h / 2, h / 2, (0, 0, z), "pink", rot=(4, 3, 0), sides=14, ring=6)
p.lathe([(1.6, 5.4), (1.1, 6.6), (0, 7.4)], color="pink", sides=12)
p.ball(1.9, (-.2, -.1, 7.8), "red", detail=2); p.tube([(-.2, -.1, 8.5), (0, 0, 9.4), (.5, 0, 10)], .13, color="forest", sides=5, steps=2)
for a, z, r, c in ((20, 4.2, 3.0, "yellow"), (80, 5.1, 2.4, "sky"), (150, 4.1, 3.05, "lime"), (220, 5.2, 2.4, "yellow"), (265, 4.0, 3.0, "sky"), (310, 5.3, 2.35, "white"), (340, 4.0, 3.0, "lime")):
    p.box((.9, .32, .32), (r * math.cos(R(a)), r * math.sin(R(a)), z), c, rot=(20, 15, a + 60), bevel=0, shade=False)
cane = [(1.3, .8, 4.5), (1.75, 1.0, 7.5), (2.1, 1.2, 9.8), (1.7, 1.1, 10.9), (.8, .9, 10.8), (.5, .8, 10)]
p.tube(cane, .42, color="white", sides=8, steps=3)
for k in range(5):
    q = [cane[0][j] + (cane[2][j] - cane[0][j]) * (.35 + k * .15) for j in range(3)]
    p.torus(.36, .16, q, "red", rot=(-3, 9, 0), sides=8, ring=4)
p.hull("cyl", (5.4, 3.4), (0, 0, 1.7), color="teal"); p.hull("cyl", (4.4, 3), (0, 0, 4.9), color="pink")
p.finish()
