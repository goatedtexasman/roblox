"""SPACE floor, the top of the tower: a moon-base deck that hovers on little thrusters."""
import math
import bmesh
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


def buried(c, balls):
    """Is the point well inside one of the balls [(x, y, z, diameter)]?"""
    return any((c.x - x) ** 2 + (c.y - y) ** 2 + (c.z - z) ** 2 < (d * .44) ** 2 for x, y, z, d in balls)


def star(r, inner=.45, turn=0):
    return [((r if k % 2 == 0 else r * inner) * math.sin(R(turn + k * 36)), (r if k % 2 == 0 else r * inner) * math.cos(R(turn + k * 36))) for k in range(10)]


# ---- floor: deck plates with stars and lamps, thrusters and lanterns below the edge
p = Piece("SpaceSlab", budget=1800)
p.box((27.9, 27.9, 1.4), (13.95, -13.95, -.84), "lavender", bevel=0, shade=False)
for a in range(4):
    for b in range(4):
        c = "indigo" if (a + b) % 2 else "purple"
        o = p.box((6.2, 6.2, .5), (3.25 + a * 6.5, -3.25 - b * 6.5, -.25), c, bevel=.14, segments=1, shade=False)
for x, y, r, t, c in ((16.2, -3.3, 2.0, 10, "yellow"), (3.2, -16.3, 2.0, -14, "yellow"), (9.8, -9.7, 1.5, 24, "lemon"), (22.7, -9.8, 1.5, -8, "lemon"), (9.7, -22.7, 1.5, 5, "lemon"), (22.8, -22.8, 2.2, 18, "yellow")):
    p.plate(star(r, .5, t), .3, (x, y, -.09), c, rot=(-90, 0, 0), bevel=0, shade=False)
for x, y in ((6.5, -6.5), (13, -6.5), (19.5, -6.5), (6.5, -13), (13, -13), (19.5, -13), (6.5, -19.5), (13, -19.5), (19.5, -19.5)):
    p.cyl(.75, .3, (x, y, -.13), "white", sides=8, bevel=0, shade=False); p.cyl(.5, .3, (x, y, -.09), "cyan", sides=8, bevel=0, glow=True)
hazard(p)
p.box((28.3, 1.2, 1.3), (14.15, -27.75, -1.25), "moon", bevel=.4, segments=1)
p.box((1.2, 28.3, 1.3), (27.75, -14.15, -1.25), "moon", bevel=.4, segments=1)
p.box((28, 28, 1.6), (14, -14, -2.45), "indigo", bevel=.35, segments=1)
for k in range(3): p.box((1.3, 24, .7), (4.6 + k * 8.4, -12.5, -3.4), "darkpurple", bevel=.2, segments=1)      # ribs seen from below
for x, y in ((8.8, -8.8), (17.2, -8.8), (8.8, -17.2), (17.2, -17.2)):
    p.cyl(1.7, .4, (x, y, -3.35), "lavender", sides=12, bevel=0); p.cyl(1.2, .4, (x, y, -3.45), "cyan", sides=12, bevel=0, glow=True)
for side in (0, 1):
    for k, t in enumerate((3.4, 8.7, 14.0, 19.3, 24.6)):
        at = (t, -26.6) if side == 0 else (26.6, -t)
        if k % 2:                                                          # thruster
            p.lathe([(.8, -4.6), (1.5, -5.1), (1.3, -4.1), (.8, -3)], (*at, 0), "storm", sides=8, smooth=60)
            p.lathe([(0, -8.7), (.55, -7.3), (.95, -5.9), (.8, -4.5)], (*at, 0), "cyan", glow=True, sides=7)
        else:                                                              # lantern on a cable
            L = ((4.6, 6.0, 5.2), (5.6, 4.4, 6.2))[side][k // 2]
            p.cyl(.16, L - 2.8, (*at, -(L + 2.8) / 2), "navy", sides=5, bevel=0)
            p.lathe([(0, .7), (.75, .2), (.65, -.2)], (*at, -L), "gold", sides=6)
            p.ball(1.4, (*at, -L - .55), "cyan", glow=True, detail=1, smooth=80)
p.cull(lambda c, n: -1.6 < c.z < .07 and abs(n.z) < .3 and c.x < 25.9 and c.y > -25.9)
p.cull(lambda c, n: -1.7 < c.z < -.2 and n.z < -.5 and c.x < 27 and c.y > -27)
p.cull(lambda c, n: -3.4 < c.z < -1.6 and n.z > .9)
p.cull(lambda c, n: max(abs(c.x), abs(c.y)) < 4.6 and n.z > .5)
p.cull(lambda c, n: (c.x < .02 and n.x < -.9) or (c.y > -.02 and n.y > .9))
p.finish()

# ---- A: fat wind-up rocket with a nervous pilot
p = Piece("SpaceDecorA", budget=1600)
p.lathe([(1.45, 2.3), (2.25, 3.8), (2.5, 5.8), (2.3, 7.8), (1.75, 9.5)], color="white", sides=16, smooth=50)
p.lathe([(1.95, 9.2), (1.95, 9.55), (1.45, 10.6), (.75, 11.6), (0, 12.1)], color="red", sides=16, smooth=50)
p.lathe([(1.8, 3.0), (2.45, 3.05), (2.66, 4.1), (2.1, 4.15)], color="red", sides=14)
p.ball(1.0, (0, 0, 12.3), "yellow", detail=2)
p.lathe([(1.0, 2.6), (1.5, 1.7), (1.3, 1.7), (.9, 2.1)], color="darkgrey", sides=12)
p.lathe([(0, .1), (.6, .7), (1.05, 1.5), (.9, 2.2)], color="orange", glow=True, sides=9)
fin = [(1.6, 4.9), (2.4, 4.9), (3.2, 3.6), (3.45, 1.2), (3.3, 0), (2.5, 0), (2.3, 1.6), (1.5, 2.6)]
for a in (-28, 90, 208): p.plate(fin, .8, color="red", rot=(0, 0, a), bevel=.18, segments=1)
p.torus(1.35, .33, (0, -2.25, 6.9), "gold", rot=(86, 0, 0), sides=14, ring=6)
p.cyl(1.35, .5, (0, -2.25, 6.9), "navy", rot=(86, 0, 0), sides=14, bevel=0, shade=False)
p.ball((1.9, .9, 1.7), (0, -2.3, 6.6), "lime", detail=2)
for s in (1, -1): p.ball((.75, .45, .85), (s * .42, -2.68, 6.95), "white", detail=2, shade=False); p.ball((.32, .25, .36), (s * .4, -2.87, 6.88), "black", detail=1, shade=False)
p.tube([(-.35, -2.72, 6.2), (0, -2.75, 6.32), (.35, -2.72, 6.2)], .09, color="forest", sides=5, steps=2, shade=False)
p.cyl(.35, 1.2, (0, 2.7, 6.3), "darkgold", rot=(90, 0, 0), sides=6, bevel=0)                  # wind-up key
for s in (1, -1): p.torus(.72, .3, (s * .95, 3.12, 6.3), "gold", rot=(90, 0, 0), sides=10, ring=6)
p.box((1.5, .3, .6), (-1.35, -1.95, 4.75), "skin", rot=(-8, 28, -34), bevel=.1, segments=1)
p.box((1.5, .34, .6), (-1.35, -1.95, 4.75), "skinshade", rot=(-8, -40, -34), bevel=.1, segments=1)
p.cull(lambda c, n: 3.7 < c.z < 9.1 and math.hypot(c.x, c.y) < 1.85)
p.cull(lambda c, n: math.hypot(c.x, c.z - 6.9) < 1.3 and -2.4 < c.y < 0)
p.hull("cyl", (4.8, 9.6), (0, 0, 4.8), color="white"); p.hull("cyl", (2.8, 2.6), (0, 0, 10.9), color="red")
p.finish()

# ---- B: a planet that keeps fit with its own ring
p = Piece("SpaceDecorB", budget=1600)
Q = 2.2
def zone(lats, color, lift=0):                                              # striped planet, one zone at a time
    o = p.lathe([((Q + lift) * math.cos(R(a)) if abs(a) < 90 else 0, (Q + lift) * math.sin(R(a))) for a in lats], (0, 0, 6.6), color, sides=16, smooth=80)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if len(q.verts) > 4], context="FACES"); bm.to_mesh(o.data); bm.free()
    if sum(q.normal.dot(q.center) for q in o.data.polygons) < 0: o.data.flip_normals()
zone((-90, -58, -40), "coral"); zone((-40, -18), "amber"); zone((-18, 6, 30), "coral"); zone((30, 58, 90), "orange")
p.lathe([(Q * math.cos(R(a)) + d, Q * math.sin(R(a)) + d * .5) for a, d in ((26, -.1), (28, .15), (40, .15), (52, .15), (55, -.1))], (0, 0, 6.6), "cyan", sides=16, smooth=50)                                             # sweatband
ringat = dict(at=(0, 0, 5.6), rot=(9, 14, 0), sides=20, smooth=30)
p.lathe([(2.45, -.16), (3.48, -.2), (3.48, .2), (2.45, .16), (2.45, -.16)], color="yellow", **ringat)
p.lathe([(2.75, -.24), (3.1, -.24), (3.1, .24), (2.75, .24), (2.75, -.24)], color="purple", **ringat)
for a, b, r in ((-52, 2, .5), (62, 14, .42), (165, 4, .62)):      # craters
    x, y, z = math.cos(R(b)) * math.sin(R(a)), -math.cos(R(b)) * math.cos(R(a)), math.sin(R(b))
    p.cyl(r, .16, (x * 2.18, y * 2.18, 6.6 + z * 2.18), "rose", rot=(90 - b, 0, a), sides=8, bevel=0)
p.eyes(.72, -1.98, 7.1, size=1.15, look=(.5, .3))
p.tube([(-.7, -2.1, 6.3), (0, -2.25, 5.98), (.75, -2.08, 6.4)], .15, color="darkred", sides=5, steps=2, shade=False)
for s, k in ((1, 0), (-1, .5)):
    p.tube([(s * 1.6, 0, 7.3), (s * 2.7, -.1, 8.0), (s * 2.6, -.2, 9.7 + k)], .36, color="coral", sides=6, steps=2)
    p.lathe([(.38, -.3), (.55, -.3), (.55, .3), (.38, .3)], (s * 2.65, -.18, 9.0 + k), "cyan", sides=7)
    p.ball(1.25, (s * 2.58, -.2, 10.0 + k), "white", detail=2)
    p.tube([(s * .8, 0, 4.9), (s * 1.3, .1, 2.8), (s * 1.15, 0, .9)], .42, color="coral", sides=6, steps=2)
    p.ball((1.5, 2.4, 1.4), (s * 1.25, -.35, .72), "white", detail=2); p.box((1.45, 2.3, .4), (s * 1.25, -.35, .2), "purple", bevel=0)
p.cull(lambda c, n: buried(c, [(0, 0, 6.6, 4.4)]) or c.z < .39 and n.z < -.05)
p.cull(lambda c, n: n.y > .3 and buried(c, [(s * .72, -1.98, 7.1, 1.5) for s in (1, -1)]))
p.hull("cyl", (3.6, 4.2), (0, 0, 2.1), color="coral"); p.hull("ball", 4.4, (0, 0, 6.6), color="coral")
p.finish()
