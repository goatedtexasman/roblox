"""ICE floor and the storey above it: ice blocks, snow, an igloo tower and two cold characters."""
import math
import bmesh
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


def flat(p, outline, x, y, color, top=.05, turn=0):
    """Paint-thin shape lying on the floor."""
    return p.plate(outline, .06, (x, y, top - .03), color, rot=(-90, 0, turn), bevel=0, shade=False)


def icicle(p, x, y, z, length, r, color="white", sides=6, **kw):
    """Hangs down from z."""
    return p.lathe([(0, -length), (r * .66, -length * .5), (r, 0)], (x, y, z), color, sides=sides, smooth=0, **kw)


def spike(p, x, y, z, length, r, color, rot=(0, 0, 0), sides=6):
    """Crystal standing up from z."""
    return p.lathe([(r * .8, 0), (r, length * .7), (0, length)], (x, y, z), color, rot=rot, sides=sides, smooth=0)


def arch(w, z0, z1, n=6):
    """Outline of an arched window: half width w, straight from z0 to z1, then a half circle."""
    return [(-w, z0)] + [(-w * math.cos(math.pi * k / n), z1 + w * math.sin(math.pi * k / n)) for k in range(n + 1)] + [(w, z0)]


def ring(p, inner, outer, y0, y1, color):
    """Frame between two outlines with the same number of points, front at y0."""
    bm = bmesh.new()
    a, b, c, d = ([bm.verts.new((x, y, z)) for x, z in o] for o, y in ((inner, y1), (inner, y0), (outer, y0), (outer, y1)))
    n = len(inner)
    for i in range(n):
        j = (i + 1) % n
        for u, v in ((a, b), (b, c), (c, d), (d, a)): bm.faces.new((u[i], u[j], v[j], v[i]))
    return p._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, smooth=30)


def move(p, start, at, rot):
    """Turn and move every piece made since `start` as one."""
    m = Matrix.Translation(at)
    for a, ax in zip(rot, "XYZ"): m = m @ Matrix.Rotation(R(a), 4, ax)
    for o in p.pieces[start:]: o.matrix_basis = m @ o.matrix_basis


# ---- floor: big ice blocks under snow, a fish frozen into one of them
p = Piece("IceSlab", budget=1800)
p.box((27.9, 27.9, 1.6), (13.95, -13.95, -.95), "blue", bevel=0, shade=False)
rows = [(0, 6.5, (0, 8.5, 17.5, 26)), (6.5, 13, (0, 5, 14.5, 26)), (13, 19.5, (0, 10, 18.5, 26)), (19.5, 26, (0, 6.5, 15.5, 26))]
cols = ["white", "sky", "moon", "moon", "sky", "white", "sky", "white", "moon", "white", "moon", "sky"]
k = 0
for y0, y1, xs in rows:
    for x0, x1 in zip(xs, xs[1:]):
        p.box((x1 - x0 - .2, y1 - y0 - .2, .5), ((x0 + x1) / 2, -(y0 + y1) / 2, -.25), cols[k], bevel=.14, segments=1, shade=False); k += 1
hazard(p)
fish = [(-2.6, 0), (-1.8, .9), (-.5, 1.3), (.8, 1), (1.7, .3), (2.9, 1.2), (2.6, 0), (2.9, -1.2), (1.7, -.3), (.8, -1), (-.5, -1.3), (-1.8, -.9)]
flat(p, [(x * 1.45, z * 1.7) for x, z in fish], 9.6, -9.75, "blue", .04, 12)
flat(p, [(x * 1.2, z * 1.3) for x, z in fish], 9.6, -9.75, "orange", .06, 12)
flat(p, [(.42 * math.cos(R(a)), .42 * math.sin(R(a))) for a in range(0, 360, 60)], 7.75, -9.8, "white", .075)
blob = [(1, 0), (.8, .55), (.35, .75), (-.1, .95), (-.6, .7), (-1, .3), (-.85, -.3), (-.4, -.6), (.1, -.95), (.7, -.7)]
for x, y, s, t in ((21.5, -21.8, 3.7, 20), (4.4, -16.4, 2.6, 130), (22, -3.6, 2.6, 70)):
    flat(p, [(a * s, b * s) for a, b in blob], x, y, "white", .07, t)
for line, w, top in (([(-4, .4), (-2.5, -.5), (-1.1, .4), (.4, -.4), (1.7, .5), (3.9, -.3)], .24, .05), ([(.4, -.3), (1.3, -1.4), (.6, -2.5)], .2, .065)):
    flat(p, [(x, z + w * min(1, 4 - abs(x))) for x, z in line] + [(x, z - w * min(1, 4 - abs(x))) for x, z in line[::-1]][0 if w < .24 else 1:None if w < .24 else -1], 14.2, -15.7, "blue", top, 8)
p.box((27.4, 27.4, 1.7), (13.7, -13.7, -2.3), "sky", bevel=0)
for k, (a, b) in enumerate(((0, 6), (6, 13.5), (13.5, 20), (20, 28.1))):                     # ice blocks under the snow
    for side in (0, 1):
        t, w, c = (a + b) / 2, b - a - .15, "cyan" if (k + side) % 2 else "sky"
        if side and k == 3: t, w = 23.3, 6.4
        p.box((w, 1.6, 1.9) if side == 0 else (1.6, w, 1.9), (t, -27.4, -2.4) if side == 0 else (27.4, -t, -2.4), c, bevel=.25, segments=1)
p.box((28.4, 1.3, 1.3), (14.2, -27.75, -1.15), "white", bevel=.4, segments=1)               # snow lip
p.box((1.3, 28.4, 1.3), (27.75, -14.2, -1.15), "white", bevel=.4, segments=1)
for side, row in enumerate((((1.6, 3.4, .6), (3.4, 5.6, .85), (5, 2.6, .5), (9.4, 3.2, .6), (11.4, 7.2, 1.0), (13.4, 4.4, .7), (18.3, 2.6, .55), (20.2, 5.2, .8), (24.6, 3.6, .65), (26.6, 6.4, .9)),
                            ((2, 4.6, .8), (3.8, 2.8, .55), (8, 6.6, .95), (9.9, 3.6, .65), (14.8, 2.8, .55), (16.8, 5.6, .85), (18.6, 3.4, .6), (22.6, 7, 1.0), (24.4, 4, .65)))):
    for t, L, r in row: icicle(p, *((t, -27.65) if side == 0 else (27.65, -t)), -1.3, L * 1.02, .5 + r * .32, "white" if L > 3 else "sky", 5)
S = 3.15                                                                                      # snowflake seen from below
for a in (0, 60, 120): p.box((25, 1.7, .6), (13.2, -13.2, -S), "white", rot=(0, 0, a + 15), bevel=0)
for a in range(0, 360, 60):
    for s in (-1, 1):
        q = R(a + 15); d = 7.2
        x, y = 13.2 + d * math.cos(q) + 1.4 * math.cos(q + s * .8), -13.2 + d * math.sin(q) + 1.4 * math.sin(q + s * .8)
        p.box((5, 1.4, .5), (x, y, -S), "white", rot=(0, 0, a + 15 + s * 46), bevel=0)
p.cull(lambda c, n: -1.2 < c.z < -.2 and abs(n.z) < .1 and c.x < 25 and c.y > -25)
p.cull(lambda c, n: n.z < -.9 and c.z > -1.75)
p.cull(lambda c, n: n.z > .9 and c.z < -1.4)
p.cull(lambda c, n: (c.x < .02 and n.x < -.9) or (c.y > -.02 and n.y > .9))
p.finish()

# ---- core: igloo tower of snow blocks, somebody is home
p = Piece("IceCore", budget=900)
p.box((9.3, 9.3, 20), (0, 0, 10), "blue", bevel=0, shade=False)
H = 20 / 6; sides = []
for k in range(6):
    a, b = (2.3, 1.45) if k % 2 else (1.45, 2.3)
    sides.append(p.box((a, b, H - .22), (-4.98 + a / 2, -4.98 + b / 2, (k + .5) * H), "white" if k % 2 else "sky", bevel=0))
for k, x0, x1, c in ((0, -3.35, .3, "white"), (0, .5, 2.5, "sky"), (5, -2.5, -.6, "white"), (5, -.4, 3.35, "sky")):
    sides.append(p.box((x1 - x0, .5, H - .22), ((x0 + x1) / 2, -4.7, (k + .5) * H), c, bevel=0))
sides.append(p.plate(arch(2.75, 4.4, 12.4), .2, (0, -4.68, 0), "amber", glow=True, bevel=0))
sides.append(ring(p, arch(2.65, 4.4, 12.4), arch(3.35, 3.6, 12.4), -5.08, -4.6, "cyan"))
sides.append(p.box((.45, .25, 11), (0, -4.8, 9.8), "cyan", bevel=0)); sides.append(p.box((5.4, .25, .45), (0, -4.8, 10.6), "cyan", bevel=0))
sides.append(p.box((6.9, .55, .8), (0, -4.82, 3.75), "white", bevel=0))
for x, L in ((-1.7, 1.7), (-.8, 2.6), (1.5, 2)):
    sides.append(p.lathe([(0, -L), (.3, 0)], (x, -4.76, 12.4 + math.sqrt(2.7 ** 2 - x * x) + .1), "white", sides=4, smooth=0))
p.spin(4, *sides)
guest = [(-1.3, 4.3), (-1.25, 6), (-1.75, 5.7), (-1.35, 7), (-1, 7.6), (-1, 8.6), (-.5, 9.3), (.3, 9.3), (.75, 8.7), (1.6, 8.3), (.8, 8), (.9, 7.4), (1.35, 6.4), (1.3, 4.3)]
for turn in (0, 180):
    c = p.plate([(x * .74, 4.3 + (z - 4.3) * .9) for x, z in guest], .1, (0, 0, 0), "navy", bevel=0, shade=False)
    c.matrix_basis = Matrix.Rotation(R(turn), 4, "Z") @ Matrix.Translation((-1.4, -4.8, .1))
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .15 or c.z > 19.85))
p.cull(lambda c, n: max(abs(c.x), abs(c.y)) < 4.64)
p.finish()

# ---- column: frozen waterfall, icicles from the top nearly meet the spikes from below
p = Piece("IceColumn", budget=300)
p.lathe([(1.2, 0), (.95, 5), (1.05, 10), (1.2, 15)], color="cyan", sides=8, smooth=0)
p.lathe([(1.2, 11.9), (1.78, 12.4), (1.85, 13.7), (1.6, 15)], color="white", sides=8, smooth=60)
p.lathe([(1.6, 0), (1.8, .7), (1.45, 1.5), (.8, 1.9)], color="white", sides=8, smooth=60)
for a, L, r in ((20, 7.5, .72), (95, 4.2, .6), (165, 8.6, .75), (235, 5.4, .62), (300, 6.6, .7)):
    icicle(p, .92 * math.cos(R(a)), .92 * math.sin(R(a)), 12.6, L, r + .06, "white" if L > 6 else "sky", sides=5)
for a, L, r in ((60, 6, .62), (130, 3.6, .55), (270, 5.2, .6), (345, 3.8, .55)):
    p.lathe([(r, 0), (0, L)], (.88 * math.cos(R(a)), .88 * math.sin(R(a)), .7), "sky", sides=5, smooth=0)
p.cull(lambda c, n: abs(n.z) > .95)
p.finish()

# ---- truss: crossed ice beams with a giant snowflake
p = Piece("IceTruss", budget=800)
ang = math.degrees(math.atan2(27.6, 46)); L = math.hypot(46, 27.6)
p.box((47.4, 1.6, 1.5), (0, 0, .75), "cyan", bevel=.3, segments=1)
p.box((47, 1.78, .7), (0, 0, 1.6), "white", bevel=.3, segments=1)
for s, y in ((1, -.1), (-1, .1)):
    p.box((L - .7, 1.3, 2.3), (0, y, 15.4), "sky", rot=(0, -s * ang, 0), bevel=.35, segments=1)
    for k in (-1, 1): p.box((3.4, 1.56, 2.8), (k * 14.5, y, 15.4 + s * k * 14.5 * math.tan(R(ang))), "cyan", rot=(0, -s * ang, 0), bevel=.3, segments=1)
for x, L in ((-19, 2.6), (-17.6, 4), (-9, 2.4), (9.5, 3.4), (10.8, 2.2), (18.5, 3.6)):
    z = 15.4 + abs(x) * math.tan(R(ang)) - .9
    icicle(p, x, 0, z, L * 1.2, .64, "white", sides=5)
for a in (0, 60, 120): p.box((15, 1.74, 1.5), (0, 0, 15.4), "white", rot=(0, a, 0), bevel=0)
for a in range(0, 360, 60):
    for s in (-1, 1):
        q = R(a); x, z = 4.9 * math.cos(q) + 1.3 * math.cos(q + s * .85), 4.9 * math.sin(q) + 1.3 * math.sin(q + s * .85)
        p.box((3.2, 1.5, 1.2), (x, 0, 15.4 + z), "white", rot=(0, -a - s * 49, 0), bevel=0)
p.cyl(2, 1.8, (0, 0, 15.4), "cyan", rot=(90, 0, 0), sides=6, bevel=.2, segments=1)
p.finish()

# ---- A: a yeti who feels the cold
p = Piece("IceDecorA", budget=1600)
p.lathe([(1.7, .5), (2.6, 1.8), (2.6, 3.6), (1.95, 6.6), (1.9, 8.6), (1.3, 10.2)], color="white", sides=12, smooth=70)
for k in range(12):
    a = k * math.pi / 6 + .2
    p.lathe([(0, -1.1), (.82, .05), (0, 3)], (2.12 * math.cos(a), 2.12 * math.sin(a), 1.6), "white", rot=(0, 0, math.degrees(a)), sides=4, smooth=0)
for x in (-1.25, 1.25):
    p.ball((2.1, 3, 1.5), (x, -.9, .74), "sky", detail=2)
    for t in (-.6, 0, .6): p.ball(.62, (x + t, -2.25 + abs(t) * .3, .5), "blue", detail=1)
p.ball((3, 1.3, 2.9), (0, -1.45, 8.1), "sky", detail=2)
p.eyes(.62, -2.0, 8.6, size=1.15, look=(.5, -.3))
p.ball((.7, .5, .45), (0, -2.15, 7.95), "darkblue", detail=1)
p.box((1.6, .35, .75), (0, -2.0, 7.15), "navy", bevel=.12, segments=1, shade=False)
for x in (-.4, .4): p.box((.42, .3, .42), (x, -2.12, 7.36), "white", bevel=0, shade=False)
p.torus(1.95, .52, (0, -.05, 6.25), "purple", sides=10, ring=4, rot=(4, 3, 0))
p.box((1.1, .45, 2.6), (-1.1, -2.35, 5), "purple", rot=(-8, 8, 0), bevel=0)
p.box((1.16, .52, .5), (-1.24, -2.42, 4.4), "yellow", rot=(-8, 8, 0), bevel=0)
p.tube([(-1.7, 0, 6), (-2.5, -.2, 6.4), (-2.75, -.4, 7.8), (-2.55, -.5, 9.3)], [.8, .8, .7, .7], color="white", sides=6, steps=2)
p.ball((1.75, 1.4, 2.1), (-2.55, -.5, 9.9), "purple", detail=2)
p.tube([(1.7, 0, 5.8), (2.65, -.5, 5.2), (2.6, -1.6, 4.5), (1.7, -2.3, 4.5)], [.8, .8, .7, .6], color="white", sides=6, steps=2)
p.cyl(.8, 1.6, (1.0, -2.6, 4.9), "red", sides=8, bevel=0); p.cyl(.64, .1, (1.0, -2.6, 5.72), "brown", sides=6, bevel=0)
p.ball(1.4, (1.9, -2.55, 4.7), "purple", detail=1)
p.box((.5, .5, .45), (.85, -2.75, 5.85), "white", rot=(15, 20, 10), bevel=0)
n = len(p.pieces)
p.lathe([(1.8, 0), (1.75, .9), (1.2, 1.9), (0, 2.45)], color="purple", sides=10, smooth=70)
p.torus(1.75, .45, (0, 0, .1), "yellow", sides=10, ring=4); p.ball(1.3, (0, 0, 2.7), "yellow", detail=2)
move(p, n, (.1, .15, 9.7), (-6, 9, 0))
p.cull(lambda c, n: math.hypot(c.x, c.y) < 1.72 and 1.5 < c.z < 9 and n.y > -.5 and abs(n.z) < .9)
p.cull(lambda c, n: n.z < -.75 and c.z < .28)
p.hull("cyl", (4.8, 10), (0, 0, 5), color="white"); p.hull("cyl", (3.4, 2.6), (0, 0, 11), color="purple")
p.finish()

# ---- B: penguin in a snow cannon, having second thoughts
p = Piece("IceDecorB", budget=1600)
T = 24
p.lathe([(0, -1.9), (.9, -1.7), (1.55, -.9), (1.6, 1), (1.45, 3.6), (1.85, 3.8), (1.85, 4.6), (1.4, 4.6), (1.35, 3.9)], color="blue", sides=12, smooth=40)
for z, r in ((.2, 1.62), (2.6, 1.52)): p.cyl(r + .12, .5, (0, 0, z), "yellow", sides=12, bevel=0)
p.ball(.8, (0, 0, -2), "yellow", detail=1)
p.lathe([(1.38, 3.7), (1.36, 5.6), (1.25, 7.4), (.75, 8.3)], color="navy", sides=12, smooth=70)
p.ball((2.1, .9, 3), (0, -1.05, 5), "white", detail=2)
p.eyes(.52, -1.2, 7.1, size=1.1, look=(0, -.35))
p.lathe([(.42, 0), (.3, .5), (0, .95)], (0, -1.15, 6.35), "orange", rot=(95, 0, 0), sides=6, smooth=0)
for s in (-1, 1): p.tube([(s * 1.0, 0, 6), (s * 1.9, -.1, 6.5), (s * 2.7, -.1, 7.5)], [.5, .55, .2], color="navy", sides=6, steps=1, flat=.45)
p.lathe([(1.42, 7.75), (1.4, 8.2), (.95, 8.95), (0, 9.2)], color="yellow", sides=12, smooth=70)
p.cyl(1.55, .4, (0, 0, 7.8), "red", sides=12, bevel=0)
p.box((.6, 2.2, .3), (0, -.05, 9.12), "red", bevel=0)
move(p, 0, (0, 1.5, 3.2), (T, 0, 0))
for s in (-1, 1):
    p.cyl(1.75, .7, (s * 2.05, 1.5, 1.75), "red", rot=(0, 90, 0), sides=12, bevel=.15, segments=1)
    p.cyl(.95, .3, (s * 2.42, 1.5, 1.75), "yellow", rot=(0, 90, 0), sides=8, bevel=0)
p.box((3.6, 1.5, 1.2), (0, 1.5, 2), "darkblue", bevel=.2, segments=1)
p.box((2.2, 3.2, .9), (0, -.6, .75), "darkblue", rot=(12, 0, 0), bevel=.2, segments=1)
for x, y, d in ((-1.9, -2.1, 1.9), (.1, -2.45, 1.8), (-.9, -2.3, 1.7)): p.ball(d, (x, y, d * .45 + (1.45 if x == -.9 else 0)), "white", detail=2)
p.cull(lambda c, n: n.z < -.7 and c.z < .28)
p.hull("box", (4.8, 4, 4), (0, 1, 2), color="blue"); p.hull("cyl", (3, 6), (0, -1, 7), color="navy")
p.finish()
