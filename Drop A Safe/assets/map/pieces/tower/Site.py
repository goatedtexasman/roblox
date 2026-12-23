"""BUILDING SITE floor and the storey above it, plus the core of the bank lobby on the ground."""
import math
import bpy
from mathutils import Matrix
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


def eyes(p, X, x, y, z, size, look=(0, 0)):
    """House eyes with flat pupils (fewer triangles), centred on X."""
    out = []
    for s in (-1, 1):
        px, pz = X + s * x + look[0] * size * .18, z + look[1] * size * .2
        out += [p.ball((size, size * .5, size * 1.15), (X + s * x, y, z), "white", detail=2, shade=False),
                p.cyl(size * .29, size * .3, (px, y - size * .17, pz), "black", rot=(90, 0, 0), sides=10, bevel=0, shade=False),
                p.ball(size * .2, (px - size * .1, y - size * .32, pz + size * .13), "white", detail=1, shade=False)]
    return out


def side(k, *objs):
    """Moves pieces made on the front to side k of a core."""
    for o in objs: o.matrix_basis = Matrix.Rotation(k * math.pi / 2, 4, "Z") @ o.matrix_basis


def cull_core(p, wall):
    """Open ends, and the backs of everything stuck on the walls."""
    p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 19.95 or 18.95 < c.z < 19.05))
    p.cull(lambda c, n: (abs(c.y) > wall - .6 and abs(c.x) < 3.6 and n.y * c.y < 0 and abs(n.y) > .9) or
                        (abs(c.x) > wall - .6 and abs(c.y) < 3.6 and n.x * c.x < 0 and abs(n.x) > .9))


# ---- floor: steel deck plates on orange girders, one plate is wet cement somebody walked through
p = Piece("SiteSlab", budget=1800)
p.box((27.9, 27.9, 2), (13.95, -13.95, -1.15), "darkgrey", bevel=0)
CEMENT, PATCH = (1, 2), (3, 0)
for a in range(4):
    for b in range(4):
        x, y = 3.25 + a * 6.5, -3.25 - b * 6.5
        c = "cream" if (a, b) == CEMENT else "orange" if (a, b) == PATCH else "lightgrey" if (a + b) % 2 else "steel"
        p.box((6.3, 6.3, .5), (x, y, -.25), c, bevel=.14, segments=1, shade=False)
        if (a, b) == CEMENT:
            for k in range(4):                                                 # boot prints, sole and heel
                fx, fy = x + (.95 if k % 2 else -.95), y - 2.0 + k * 1.15
                p.plate([(-.4, 0), (.4, 0), (.62, .8), (.35, 1.25), (-.35, 1.25), (-.62, .8)], .06, (fx, fy, .025), "grey", rot=(-90, 0, 0), bevel=0, shade=False)
                p.box((.85, .55, .06), (fx, fy - .5, .025), "grey", bevel=0, shade=False)
        elif (a + b) % 2 == 0 and (a, b) != (0, 0):                            # tread plate
            for k, (i, j) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
                p.plate([(-1.1, 0), (0, -.36), (1.1, 0), (0, .36)], .08, (x + i * 1.45, y + j * 1.45, .02), "grey",
                        rot=(-90, 0, 45 if i * j > 0 else -45), bevel=0, shade=False)
hazard(p)
for turn in (0, 1):                                                            # edge girders
    def g(size, x, d, z, c, **kw):
        s, at = (size, (x, -d, z)) if not turn else ((size[1], size[0], size[2]), (d, -x, z))
        return p.box(s, at, c, **{"bevel": 0, **kw})
    L = 28 if not turn else 27.6
    g((L, .8, 2.4), L / 2, 27.3, -2, "darkorange")
    g((L + .3, 1.3, .55), L / 2 + .15, 27.7, -.95, "orange", bevel=.12, segments=1)
    g((L + .3, 1.3, .6), L / 2 + .15, 27.7, -3.1, "orange", bevel=.12, segments=1)
    for k in range(4): g((.5, .7, 1.9), 3.5 + k * 7, 27.85, -2.05, "orange")
for k in range(3): p.box((26.8, 1.3, 1.1), (13.4, -5 - k * 8, -2.55), "orange", bevel=0)   # beams seen from below
for k in range(3): p.box((.9, 26.8, .7), (5 + k * 8, -13.4, -2.35), "yellow", bevel=0)
# what hangs off the edge: hook, slack cables, a paint bucket, work lamps
p.cyl(.16, 2.6, (7, -27.6, -4.4), "black", sides=5, bevel=0)
p.box((1.3, 1, 1.3), (7, -27.6, -5.9), "yellow", bevel=.2, segments=1)
p.tube([(7, -27.6, -6.3), (7, -27.6, -7), (7.85, -27.6, -7.6), (7.2, -27.6, -8.5), (6.2, -27.6, -8.1), (6.1, -27.6, -7.4)], [.28, .28, .32, .34, .26, .12], color="red", sides=6, steps=2)
p.tube([(13, -27.7, -3.1), (15.5, -27.7, -5.3), (18.5, -27.7, -5.5), (21.2, -27.7, -3.1)], .24, color="black", sides=5, steps=2)
p.tube([(27.7, -4, -3.1), (27.7, -6.6, -6.2), (27.7, -9.2, -6.4), (27.7, -11.6, -3.1)], .24, color="black", sides=5, steps=2)
p.cyl(.15, 1.8, (27.6, -18.5, -4.1), "black", sides=5, bevel=0)
p.torus(.95, .13, (27.6, -18.5, -5.7), "steel", rot=(0, 90, 0), sides=8, ring=4)
p.lathe([(.8, -7.9), (1.05, -5.9), (1.15, -5.85), (1.15, -5.6), (.95, -5.6)], (27.35, -18.5, 0), "sky", sides=9, smooth=30)
p.box((.12, .5, 1.3), (28.36, -18.2, -6.4), "hotpink", bevel=0)
for x, y, L in ((24.6, -27.6, 3), (27.6, -24.4, 2)):
    p.cyl(.15, L, (x, y, -3 - L / 2), "black", sides=5, bevel=0)
    p.cyl(.85, 1, (x, y, -3.2 - L), "orange", top=.35, sides=8, bevel=0)
    p.ball(1.15, (x, y, -3.85 - L), "lemon", glow=True, detail=1)
p.cull(lambda c, n: -1.2 < c.z < .1 and abs(n.z) < .1 and c.x < 25.9 and c.y > -25.9)
p.cull(lambda c, n: n.z < -.3 and c.z > -.7)
p.cull(lambda c, n: max(abs(c.x), abs(c.y)) < 4.6 and n.z > .5)
p.cull(lambda c, n: (c.x < .02 and n.x < -.9) or (c.y > -.02 and n.y > .9))
p.finish()

# ---- core: raw concrete with orange girders, one window per side, boarded up here and there
p = Piece("SiteCore", budget=900)
p.box((9.4, 9.4, 20), (0, 0, 10), "grey", bevel=0)
S = [p.box((6.9, .4, 10.9), (0, -4.65, 10), "yellow", bevel=.25, segments=1),
     p.box((5.5, .2, 9.5), (0, -4.81, 10), "lemon", glow=True, bevel=0),
     p.box((.5, .4, 9.6), (0, -4.83, 10), "yellow", bevel=0), p.box((5.6, .4, .5), (0, -4.83, 10.2), "yellow", bevel=0),
     p.box((8.6, .5, 1), (0, -4.75, 1.2), "darkorange", bevel=0), p.box((8.6, .5, 1), (0, -4.75, 18.8), "darkorange", bevel=0),
     p.box((1.5, 1.5, 20), (-4.3, -4.3, 10), "orange", bevel=0)]
p.spin(4, *S)
for k in range(4):
    if k % 2 == 0:
        side(k, p.box((6.6, .3, 1.15), (0, -4.95, 8.0), "tan", rot=(0, 9, 0), bevel=0), p.box((6.4, .3, 1.1), (.1, -4.95, 6.2), "wood", rot=(0, -7, 0), bevel=0))
    else:
        side(k, p.box((2.5, .25, 4.4), (-1.5, -4.845, 12.65), "navy", bevel=0), p.box((2.5, .25, 4.4), (1.5, -4.845, 7.6), "navy", bevel=0))
    for x, z in ((-2.4, 3.3), (-1.1, 2.4), (2.2, 17.4), (.9, 16.5)):               # bare bricks
        side(k, p.box((1.2, .3, .75), (x, -4.75, z), "terracotta", bevel=0))
cull_core(p, 4.7)
p.finish()

# ---- column: crane mast, four fat legs with zigzag braces round an orange pipe
p = Piece("SiteColumn", budget=300)
p.cyl(.62, 15, (0, 0, 7.5), "darkorange", sides=6, bevel=0)
S = [p.box((.85, .85, 15), (-1.33, -1.33, 7.5), "yellow", bevel=0)]
for z in (.55, 8.05): S.append(p.box((2.2, .6, .8), (0, -1.36, z), "yellow", bevel=0))
for z, s in ((4.3, 1), (11.8, -1)):
    S.append(p.box((.6, .42, 6.4), (0, -1.36, z), "amber", rot=(0, s * 19, 0), bevel=0))
p.spin(4, *S)
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 14.95))
p.finish()

# ---- truss: two crossed crane booms, with a sign that warns of falling safes
p = Piece("SiteTruss", budget=800)
p.box((47.4, 1.5, 1.5), (0, 0, .75), "orange", bevel=.2, segments=1)
ANG, H = 30.2, 26
for s, y in ((1, -.38), (-1, .38)):
    ca, sa = math.cos(R(ANG)), math.sin(R(ANG))
    def at(u, w): return (s * (u * ca - w * sa), y, 15.4 + u * sa + w * ca)
    for w in (-1.2, 1.2): p.box((2 * H, .8, .9), at(0, w), "yellow", rot=(0, -s * ANG, 0), bevel=0)
    for k in range(12):
        u = -H + 2.2 + k * (2 * H - 4.4) / 11
        if abs(u) > 5: p.box((.6, .5, 2.9), at(u, 0), "amber", rot=(0, (-s * ANG) + (38 if k % 2 else -38) * s, 0), bevel=0)
for x in (-1, 1):
    for z in (2.2, 28.6): p.box((2.4, 1.7, 2.6), (x * 22.4, 0, z), "orange", bevel=.25, segments=1)
tri = lambda r, c: [(r * math.cos(R(a + d)), r * math.sin(R(a + d)) - c) for a in (90, 210, 330) for d in (-12, 12)]
p.plate(tri(7.4, 1.2), 1.5, (0, 0, 15.4), "red", bevel=.15, segments=1, shade=False)
p.plate(tri(5.8, 1.2), 1.64, (0, 0, 15.4), "white", bevel=0, shade=False)
p.box((3, 1.74, 2.8), (.1, 0, 16.6), "black", rot=(0, 14, 0), bevel=0, shade=False)          # the safe
p.cyl(.85, 1.8, (.1, 0, 16.6), "white", rot=(90, 0, 0), sides=8, bevel=0, shade=False)
p.cyl(.62, 1.74, (0, 0, 13.55), "black", rot=(90, 0, 0), sides=8, bevel=0, shade=False)        # the unlucky one
p.plate([(-.55, 11.55), (.55, 11.55), (.6, 12.5), (1.9, 13.7), (1.5, 14.15), (.5, 13.2), (-.5, 13.2), (-1.5, 14.15), (-1.9, 13.7), (-.6, 12.5)], 1.74, (0, 0, 0), "black", bevel=0, shade=False)
p.finish()

# ---- A: digger that behaves like a hungry long-necked beast and has caught a traffic cone
p = Piece("SiteDecorA", budget=1600)
for s in (-1, 1):
    p.plate([(-2.9, 0), (2.7, 0), (3.35, .9), (3.1, 1.75), (-3.0, 1.75), (-3.35, .9)], 1.5, (s * 2.25, 0, 0), "charcoal", rot=(0, 0, 90), bevel=.2, segments=1)
    for y in (-1.9, 0, 1.9): p.cyl(.6, 1.8, (s * 2.25, y, .88), "lightgrey", rot=(0, 90, 0), sides=6, bevel=0)
    for k in range(5): p.box((1.6, .4, .3), (s * 2.25, -2.4 + k * 1.2, 1.8), "darkgrey", bevel=0)
p.cyl(1.7, 1, (0, .2, 1.9), "darkgrey", sides=12, bevel=0)
p.box((4.6, 4.4, 2.3), (0, 1.0, 3.3), "yellow", bevel=.45, segments=1)
p.box((4.7, 1.3, 1.5), (0, 2.7, 3.1), "charcoal", bevel=.3, segments=1)
p.box((2.2, 2.5, 2.9), (-1.2, .9, 5.5), "yellow", bevel=.3, segments=1, taper=.88)
p.box((1.75, .3, 1.7), (-1.2, -.32, 5.75), "sky", rot=(-4, 0, 0), bevel=0)
p.box((2.36, 1.6, 1.6), (-1.2, .9, 5.75), "sky", bevel=0)
p.cyl(.3, 2.3, (-1.6, 2.6, 5.2), "darkgrey", sides=7, bevel=0)
for s in (-1, 1): p.cyl(.42, .3, (s * 1.65, -1.25, 3.4), "white", rot=(90, 0, 0), sides=7, bevel=0, shade=False)
arm = lambda pts, w, c: p.plate(pts, w, (.95, 0, 0), c, rot=(0, 0, 90), bevel=.18, segments=1)
arm([(-.6, 3.9), (.7, 3.9), (2.9, 8.2), (2.6, 9.4), (1.7, 9.4), (1.2, 8.6)], 1.3, "orange")
arm([(2.9, 8.3), (3.1, 9.5), (.0, 11.9), (-1.0, 11.6), (-.9, 10.6)], 1.0, "yellow")
for y, z in ((2.2, 8.9), (-.35, 11.2), (.1, 4.5)): p.cyl(.5, 1.7, (.95, y, z), "charcoal", rot=(0, 90, 0), sides=8, bevel=0)
p.tube([(.95, -.5, 6.2), (.95, 1.0, 8.6)], .3, color="lightgrey", sides=6, steps=1)
HX = .5                                                                       # bucket head
p.plate([(-.1, 7.6), (.5, 8.6), (.3, 10.6), (-.6, 11.4), (-2.6, 11.2), (-3.0, 10.5), (-1.0, 10.2), (-.7, 9.0), (-1.3, 8.4), (-2.9, 8.2), (-2.7, 7.4)], 3.8, (HX, 0, 0), "orange", rot=(0, 0, 90), bevel=.15, segments=1)
p.box((3.3, .5, 1.9), (HX, -.75, 9.4), "darkred", bevel=0)
for k in range(4):
    x = HX - 1.38 + k * .92
    p.cyl(.36, .8, (x, -2.75, 8.4), "white", top=.12, sides=5, bevel=0, shade=False)
    p.cyl(.12, .8, (x, -2.75, 10.35), "white", top=.36, sides=5, bevel=0, shade=False)
eyes(p, HX, .85, -1.7, 11.8, 1.5, (.2, -.6))
p.box((1.5, .6, .4), (HX - .9, -2.0, 12.45), "charcoal", rot=(0, 18, 0), bevel=0); p.box((1.5, .6, .4), (HX + .9, -2.0, 12.45), "charcoal", rot=(0, -18, 0), bevel=0)
# the cone, sideways between the teeth
p.lathe([(.95, -1.3), (.74, -.5), (.5, .4), (.22, 1.5), (0, 1.5)], (HX + .2, -2.1, 9.3), "red", rot=(0, 78, 0), sides=10)
p.lathe([(.8, -.55), (.56, .4)], (HX + .2, -2.1, 9.3), "white", rot=(0, 78, 0), sides=10, shade=False)
p.box((2.1, 2.1, .3), (HX - 1.05, -2.1, 9.02), "red", rot=(0, 78, 0), bevel=0)
p.hull("box", (6, 6.6, 4.4), (0, 0, 2.2), color="yellow"); p.hull("box", (2.2, 2.5, 2.9), (-1.2, .9, 5.7), color="yellow")
p.hull("box", (1.4, 2.6, 5), (.95, 1.4, 6.8), color="orange"); p.hull("box", (3.8, 3.5, 4.6), (HX, -1.2, 9.8), color="orange")
p.finish()

# ---- B: hard hat asleep on a pile of pipes, its owner asleep in one of them
p = Piece("SiteDecorB", budget=1600)
for x, z, c in ((-1.72, 1.7, "lightgrey"), (1.72, 1.7, "lightgrey"), (0, 4.65, "steel")):
    p.lathe([(1.18, 2.3), (1.18, -3.1), (1.68, -3.1), (1.68, 2.3), (1.18, 2.3)], (x, 0, z), c, rot=(90, 0, 0), sides=14, smooth=35)
    p.cyl(1.2, .3, (x, .6, z), "black", rot=(90, 0, 0), sides=14, bevel=0, shade=False)
for s in (-1, 1): p.plate([(0, 0), (1.3, 0), (.3, 1.1)], 4.6, (s * 3.42, 0, .0), "wood", bevel=0) if s < 0 else p.plate([(0, 0), (-1.3, 0), (-.3, 1.1)], 4.6, (s * 3.42, 0, .0), "wood", bevel=0)
for x, rz in ((1.12, -16), (2.32, 16)):                                         # boots
    t = R(rz); up = lambda h: (x + h * math.sin(t), 1.0 + h * math.cos(t))
    p.box((.95, .8, 1.9), (up(.75)[0], -2.75, up(.75)[1]), "orange", rot=(0, rz, 0), bevel=.2, segments=1)
    p.plate([(-.42, .75), (.42, .75), (.58, 1.5), (.35, 2), (-.35, 2), (-.58, 1.5)], .3, (x, -3.25, 1.0), "darkbrown", rot=(0, rz, 0), bevel=0)
    p.box((.95, .3, .75), (up(.12)[0], -3.25, up(.12)[1]), "darkbrown", rot=(0, rz, 0), bevel=0)
    p.cyl(.48, 2.4, (x, -1.5, 1.15), "blue", rot=(90, 0, 0), sides=7, bevel=0)
hat = [p.lathe([(2.75, 0), (2.75, 1.0), (2.45, 2.0), (1.7, 2.85), (.8, 3.2), (0, 3.25)], color="yellow", sides=18),
       p.lathe([(3.25, -.15), (3.35, .1), (3.2, .35), (2.6, .45)], color="amber", sides=18)]
for x in (-1.1, 0, 1.1): hat.append(p.tube([(x, -2.5 + abs(x) * .3, 1.9), (x, -1.4, 3.0 - abs(x) * .2), (x, 0, 3.35 - abs(x) * .25), (x, 1.4, 3.0 - abs(x) * .2), (x, 2.5 - abs(x) * .3, 1.7)], .32, color="amber", sides=5, steps=1))
for s in (-1, 1):
    hat.append(p.tube([(s * 1.8, -2.1, 1.2), (s * 1.2, -2.5, .85), (s * .55, -2.72, 1.4)], .22, color="black", sides=5, steps=2, shade=False))
hat.append(p.ball((.75, .5, .85), (0, -2.8, .75), "darkred", detail=2, shade=False))
M = Matrix.Translation((0, 0, 6.15)) @ Matrix.Rotation(R(-9), 4, "Y") @ Matrix.Rotation(R(4), 4, "X")
for o in hat: o.matrix_basis = M @ o.matrix_basis
Z = [(-.5, .5), (.5, .5), (.5, .2), (-.08, -.22), (.5, -.22), (.5, -.5), (-.5, -.5), (-.5, -.2), (.08, .22), (-.5, .22)]
p.tube([(.9, 0, 9.0), (1.35, 0, 9.7), (1.7, 0, 10.6), (2.4, 0, 11.4)], .13, color="white", sides=5, steps=2)
for x, z, k, r in ((1.15, 9.95, 1.3, 14), (2.35, 11.65, 1.9, -8)): p.plate([(a * k, b * k) for a, b in Z], .5, (x, -.1, z), "sky", rot=(0, r, 0), bevel=0, shade=False)
p.hull("box", (6.8, 5.8, 3.4), (0, 0, 1.7), color="lightgrey"); p.hull("box", (3.4, 5.8, 3), (0, 0, 4.8), color="steel")
p.hull("cyl", (6.2, 3), (0, 0, 7.7), color="yellow")
p.finish()

# ---- lobby core: a proud little bank with fat pillars, arched windows and coins
p = Piece("LobbyCore", budget=900)
p.box((8.8, 8.8, 20), (0, 0, 10), "mint", bevel=0)
p.box((10.1, 10.1, 1.7), (0, 0, .85), "darkgreen", bevel=0)
p.box((10.1, 10.1, 1.1), (0, 0, 19.45), "gold", bevel=0); p.box((9.6, 9.6, .8), (0, 0, 18.6), "white", bevel=0)
arch = lambda w, h: [(-w, 0), (w, 0)] + [(w * math.cos(R(a)), h - w + w * math.sin(R(a))) for a in range(0, 181, 30)]
S = [p.plate(arch(3.1, 11.2), .6, (0, -4.5, 2.6), "gold", bevel=0), p.plate(arch(2.5, 9.9), .3, (0, -4.75, 3.2), "lemon", glow=True, bevel=0),
     p.box((.45, .4, 9.7), (0, -4.8, 8), "gold", bevel=0), p.box((5, .4, .45), (0, -4.8, 7.4), "gold", bevel=0),
     p.cyl(1.75, .6, (0, -4.65, 15.7), "gold", rot=(90, 0, 0), sides=11, bevel=0),
     p.cyl(.85, 15.6, (-4.1, -4.1, 9.9), "white", sides=8, bevel=0),
     p.box((2, 2, .8), (-4.05, -4.05, 2.0), "gold", bevel=0), p.box((2, 2, .9), (-4.05, -4.05, 17.9), "gold", bevel=0)]
for x, z, w, h in ((0, .75, 1.5, .4), (0, 0, 1.5, .4), (0, -.75, 1.5, .4), (-.55, .4, .4, .5), (.55, -.4, .4, .5), (0, 0, .36, 2.5)):
    S.append(p.box((w, .2 if h < 2 else .16, h), (0 + x, -4.98 if h < 2 else -4.96, 15.7 + z), "darkgreen", bevel=0, shade=False))
p.spin(4, *S)
cull_core(p, 4.4)
p.finish()
